"""The homework track without a server: the same code, running in the visitor's own browser.

tools/build_site.py packs this package for the web; web/site/worker.js runs it there with Python compiled to WebAssembly
(Pyodide). Only the reader's neural network runs outside Python, in ONNX Runtime Web, and that can't be waited for from
here. So one picture takes two calls: ``begin`` looks at it and hands over the lines to be read, ``finish`` takes what
the network made of them. The messages are the ones app.py sends over its WebSocket.
"""
from __future__ import annotations

import json
import time

import cv2
import numpy as np

from .homework import KINDS, HomeworkSession
from .recognize.local import LocalRecognizer


class BrowserSession:
    def __init__(self) -> None:
        self.session = HomeworkSession(recognizer=None)
        self.sent = -1
        self._waiting: tuple | None = None

    def hint(self, level: int) -> str | None:
        self.session.set_hint(level)
        return self._same_page()

    def answer(self, line: int, text: str | None) -> str | None:
        self.session.answer(line, text)
        return self._same_page()

    def _same_page(self) -> str | None:
        reply = {"hint": self.session.hint, "version": self.session.version}
        return self._out(reply) if self.session.version != self.sent and self.session.overlay else None

    def begin(self, data) -> tuple[str | None, np.ndarray | None]:
        """(the answer, None), or (None, lines for the network: n x 1 x 32 x width) when there is something to read."""
        data = np.frombuffer(data.to_py() if hasattr(data, "to_py") else data, np.uint8)
        image = cv2.imdecode(data[1:], cv2.IMREAD_COLOR)
        if image is None:
            return json.dumps({"error": "that picture can't be opened"}), None
        reply, flat = self.session.look(image, KINDS[int(data[0])])
        if flat is None:
            return self._out(reply), None
        t0 = time.perf_counter()
        boxes, crops = LocalRecognizer.crops(flat, self.session.ink)
        self._waiting = (reply, flat, boxes, t0)
        if not crops:
            return self.finish(None), None
        return None, LocalRecognizer.batch(crops)

    def finish(self, logp, shape=None) -> str:
        """``logp``: the network's output (lines x time x characters), flat with its ``shape``."""
        (reply, flat, boxes, t0), self._waiting = self._waiting, None
        s = self.session
        if hasattr(logp, "to_py"):               # a JavaScript array
            logp, shape = logp.to_py(), shape.to_py()
        logp = None if logp is None else np.asarray(logp, np.float32).reshape(tuple(shape))
        s.timings.update(read_ms=round((time.perf_counter() - t0) * 1000), reader="in your browser")
        s.take(LocalRecognizer.lines(boxes, logp), flat)
        s.busy = False
        return self._out({**reply, "busy": False, "version": s.version})

    def fail(self, why: str) -> None:
        """The network gave nothing: the same page may be tried again."""
        self._waiting, self.session.busy, self.session.error, self.session._fingerprint = None, False, why, None

    def _out(self, reply: dict) -> str:
        s = self.session
        if s.version != self.sent and s.overlay is not None:
            reply["overlay"], self.sent = s.overlay, s.version
        reply["timings"] = s.timings
        return json.dumps(reply)
