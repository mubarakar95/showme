"""ShowMe's own handwriting reader (ONNX, CPU) and the router that falls
back to a large vision model only when the local read is unsure.
"""
from __future__ import annotations

import re
import time
from pathlib import Path

import numpy as np

from ..ocr.data import HEIGHT, decode_ids, prepare_crop
from ..ocr.model import greedy_decode
from ..reasoning.mathparse import ParseError, parse_line
from ..vision.lines import find_lines, ink_mask
from .base import ReadLine, Recognizer

DEFAULT_MODEL = Path(__file__).resolve().parents[3] / "models" / "ocr.onnx"


def to_maths(raw: str) -> str:
    """Model output -> maths line. Rebuilds 'x=2 or x=3' from 'x=2orx=3' or
    'x=2x=3' (solution lists), and spaces nothing else."""
    s = raw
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

    def read_crops(self, crops: list[np.ndarray]) -> list[tuple[str, float]]:
        """Read prepared line images. Returns (text, confidence) per crop."""
        if not crops:
            return []
        w = max(c.shape[1] for c in crops)
        w = int(np.ceil(w / 4) * 4)
        x = np.zeros((len(crops), 1, HEIGHT, w), np.float32)
        for i, c in enumerate(crops):
            x[i, 0, :, : c.shape[1]] = c / 255.0
        (logp,) = self.session.run(None, {"image": x})
        out = []
        for ids, conf in greedy_decode(logp):
            out.append((decode_ids(ids), float(min(conf)) if conf else 0.0))
        return out

    def read(self, page_bgr: np.ndarray) -> list[ReadLine]:
        t0 = time.perf_counter()
        ink = ink_mask(page_bgr)
        boxes = find_lines(page_bgr)
        crops = []
        for b in boxes:
            pad = max(4, b.h // 4)
            crop = ink[max(0, b.y0 - pad): b.y1 + pad, max(0, b.x0 - pad): b.x1 + pad]
            crops.append(prepare_crop(crop))
        lines = []
        for b, (raw, conf) in zip(boxes, self.read_crops(crops)):
            lines.append(ReadLine(to_maths(raw), b.as_list(), conf))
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
