"""ShowMe's own handwriting reader (ONNX, CPU) and the router that falls
back to a large vision model only when the local read is unsure.
"""
from __future__ import annotations

import re
import time
from pathlib import Path

import numpy as np

from ..ocr.data import HEIGHT, decode_ids, greedy_decode, prepare_crop
from ..reasoning.mathparse import ParseError, parse_line
from ..vision.lines import line_ink
from .base import ReadLine, Recognizer

DEFAULT_MODEL = Path(__file__).resolve().parents[3] / "models" / "ocr.onnx"


def to_maths(raw: str) -> str:
    """Model output -> maths line. Rebuilds 'x=2 or x=3' from 'x=2orx=3' or
    'x=2x=3' (solution lists), drops a trailing full stop, and spaces nothing else."""
    s = re.sub(r"\.+$", "", raw)  # a full stop after a line is punctuation, not maths
    starts = [m.start() for m in re.finditer(r"[a-zA-Z]=", s)]
    if len(starts) >= 2 and len({s[i].lower() for i in starts}) == 1:
        parts = [s[a:b] for a, b in zip(starts, starts[1:] + [len(s)])]
        parts = [p[:-2] if p.endswith("or") else p for p in parts]
        s = " or ".join(parts)
    return s


class LocalRecognizer:
    name = "local"

    def __init__(self, model_path: str | Path = DEFAULT_MODEL, threads: int = 2):
        import onnxruntime as ort

        opts = ort.SessionOptions()
        opts.intra_op_num_threads = threads
        self.session = ort.InferenceSession(str(model_path), opts, providers=["CPUExecutionProvider"])
        self.last_ms = 0.0

    @staticmethod
    def batch(crops: list[np.ndarray]) -> np.ndarray:
        """Prepared line images as one model input, padded to the widest."""
        w = max(c.shape[1] for c in crops)
        w = int(np.ceil(w / 4) * 4)
        x = np.zeros((len(crops), 1, HEIGHT, w), np.float32)
        for i, c in enumerate(crops):
            x[i, 0, :, : c.shape[1]] = c / 255.0
        return x

    @staticmethod
    def decode(logp: np.ndarray) -> list[tuple[str, float]]:
        return [(decode_ids(ids), float(min(conf)) if conf else 0.0) for ids, conf in greedy_decode(logp)]

    def read_crops(self, crops: list[np.ndarray]) -> list[tuple[str, float]]:
        """Read prepared line images. Returns (text, confidence) per crop."""
        return self.decode(self.session.run(None, {"image": self.batch(crops)})[0]) if crops else []

    @staticmethod
    def crops(page_bgr: np.ndarray, ink: np.ndarray | None = None) -> tuple[list[list[int]], list[np.ndarray]]:
        """The lines on a page: their boxes, and their prepared images."""
        found = line_ink(page_bgr, ink=ink)
        return [b.as_list() for b, _ in found], [prepare_crop(m[b.y0:b.y1, b.x0:b.x1]) for b, m in found]

    @classmethod
    def lines(cls, boxes: list[list[int]], logp: np.ndarray | None) -> list[ReadLine]:
        """The network's output (lines x time x characters) as lines of maths."""
        return [] if logp is None else [ReadLine(to_maths(raw), b, conf, lp) for b, (raw, conf), lp in zip(boxes, cls.decode(logp), logp)]

    def read(self, page_bgr: np.ndarray) -> list[ReadLine]:
        t0 = time.perf_counter()
        boxes, crops = self.crops(page_bgr)
        lines = self.lines(boxes, self.session.run(None, {"image": self.batch(crops)})[0] if crops else None)
        self.last_ms = (time.perf_counter() - t0) * 1000
        return lines


def _parses(text: str) -> bool:
    try:
        parse_line(text)
        return True
    except ParseError:
        return False


class RoutedRecognizer:
    """Local first; the teacher (e.g. Gemini) only when a line is unsure or
    does not parse. Counts how often each path is taken."""

    name = "routed"

    def __init__(self, local: Recognizer, teacher: Recognizer | None, threshold: float = 0.6):
        self.local, self.teacher, self.threshold = local, teacher, threshold
        self.stats = {"local": 0, "teacher": 0}
        self.last_route = "local"

    def unsure(self, lines: list[ReadLine]) -> bool:
        return not lines or any((l.confidence or 0) < self.threshold or not _parses(l.text) for l in lines)

    def read(self, page_bgr: np.ndarray) -> list[ReadLine]:
        lines = self.local.read(page_bgr)
        if self.teacher is not None and self.unsure(lines):
            self.stats["teacher"] += 1
            self.last_route = "teacher"
            return self.teacher.read(page_bgr)
        self.stats["local"] += 1
        self.last_route = "local"
        return lines
