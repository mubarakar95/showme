"""ShowMe benchmark.

Two suites:

  lines   MathWriting *test* split (human writers never seen in training),
          filtered to expressions ShowMe can read. Line-level CER and exact match.
          This is the honest measure of handwriting generalisation.

  pages   Homework pages: generated worked solutions (some with planted
          mistakes), written with real handwritten glyphs, placed on a desk and
          photographed at an angle. Each page goes through the *whole* camera
          pipeline: detect page, flatten, find lines, read, check. Scored on
          what the student experiences: did ShowMe give the right verdict
          (which line is wrong, or solved/next step)?

The glyph bank comes from MathWriting's training writers, so the pages suite
measures the pipeline and the domain, not new-writer generalisation; the
lines suite covers that.
"""
from __future__ import annotations

import random
import time
from dataclasses import dataclass, field

import cv2
import numpy as np

from .ocr.compose import compose
from .ocr.data import render_strokes
from .ocr.metrics import cer, norm
from .ocr.problems import to_plain, worked
from .reasoning.steps import review
from .recognize.base import ReadLine
from .synth import INK, blank_page, default_corners, place_on_desk
from .vision.page import detect_page, rectify


# ---------------------------------------------------------------- pages

@dataclass
class PageCase:
    frame: np.ndarray
    lines: list[str]
    first_error: int | None
    solved: bool


def draw_strokes_on_page(page: np.ndarray, strokes: list[np.ndarray], x: int, baseline: int,
                         cap_px: float, rng: random.Random) -> None:
    """Strokes are in units where cap height = 100 and y grows downward."""
    pts = np.concatenate(strokes)
    lo = pts.min(0)
    hi = pts.max(0)
    k = cap_px / 100.0
    # Place so the bottom of normal-height glyphs sits near the baseline.
    y_shift = baseline - (hi[1] - lo[1]) * k * 0.85
    thick = rng.choice([2, 3, 3, 4])
    for s in strokes:
        p = (s - lo) * k + [x, y_shift]
        cv2.polylines(page, [np.round(p * 4).astype(np.int32)], False, INK, thick, cv2.LINE_AA, shift=2)


def make_page(glyphs: dict, seed: int) -> PageCase | None:
    rng = random.Random(seed)
    nrng = np.random.default_rng(seed)
    w = worked(rng, p_mistake=0.5)
    page = blank_page(nrng)
    cap = rng.uniform(34, 48)
    for i, line in enumerate(w.lines):
        text = to_plain(line).replace(";", "or")
        strokes = compose(text, glyphs, rng)
        if strokes is None:
            return None
        draw_strokes_on_page(page, strokes, 160 + rng.randint(-8, 8), 250 + i * 140, cap, rng)
    tilt = rng.uniform(-0.12, 0.12)
    shift = (rng.uniform(-0.12, 0.12), rng.uniform(-0.02, 0.02))
    frame = place_on_desk(page, default_corners((1280, 720), tilt, shift), (1280, 720), seed)
    rv = review(w.lines)
    return PageCase(frame, w.lines, w.first_error, rv.solved)


@dataclass
class PageResult:
    n: int = 0
    page_found: int = 0
    line_count_ok: int = 0
    lines_total: int = 0
    lines_exact: int = 0
    verdict_ok: int = 0
    teacher_calls: int = 0
    read_ms: list = field(default_factory=list)

    def summary(self) -> dict:
        n = max(1, self.n)
        return {
            "pages": self.n,
            "page_found": round(self.page_found / n, 3),
            "line_count_correct": round(self.line_count_ok / n, 3),
            "line_exact": round(self.lines_exact / max(1, self.lines_total), 3),
            "verdict_correct": round(self.verdict_ok / n, 3),
            "teacher_call_rate": round(self.teacher_calls / n, 3),
            "read_ms_median": round(float(np.median(self.read_ms)), 1) if self.read_ms else None,
        }


def run_pages(recognizer, cases: list[PageCase], on_page=None) -> PageResult:
    res = PageResult()
    for case in cases:
        res.n += 1
        corners = detect_page(case.frame)
        if corners is None:
            continue
        res.page_found += 1
        flat = rectify(case.frame, corners)
        t0 = time.perf_counter()
        read: list[ReadLine] = recognizer.read(flat)
        res.read_ms.append((time.perf_counter() - t0) * 1000)
        if getattr(recognizer, "last_route", "") == "teacher":
            res.teacher_calls += 1
        texts = [l.text for l in read]
        res.line_count_ok += len(texts) == len(case.lines)
        res.lines_total += len(case.lines)
        res.lines_exact += sum(norm(a) == norm(b) for a, b in zip(texts, case.lines))
        try:
            rv = review(texts)
            ok = rv.first_error == case.first_error and (case.first_error is not None or rv.solved == case.solved)
        except Exception:
            ok = False
        res.verdict_ok += ok
        if on_page:
            on_page(case, texts, ok)
    return res


# ---------------------------------------------------------------- lines

def run_lines(local, rows: list, limit: int | None = None) -> dict:
    """rows: cached MathWriting test rows (strokes, text)."""
    rows = rows[:limit] if limit else rows
    preds, truths = [], []
    t0 = time.perf_counter()
    for i in range(0, len(rows), 64):
        chunk = rows[i:i + 64]
        crops = [render_strokes([s.astype(np.float32) for s in r[0]]) for r in chunk]
        preds += [t for t, _ in local.read_crops(crops)]
        truths += [r[1] for r in chunk]
    ms = (time.perf_counter() - t0) * 1000 / max(1, len(rows))
    return {
        "lines": len(rows),
        "cer": round(float(np.mean([cer(p, t) for p, t in zip(preds, truths)])), 4),
        "exact": round(float(np.mean([p == t for p, t in zip(preds, truths)])), 3),
        "ms_per_line": round(ms, 2),
        "examples": [{"truth": t, "read": p} for p, t in list(zip(preds, truths))[:8]],
    }


class TruthRecognizer:
    """Upper bound: returns the true lines (checks the pipeline, not reading)."""

    name = "truth"

    def __init__(self):
        self.lines: list[str] = []

    def read(self, page_bgr):
        from .vision.lines import find_lines
        boxes = find_lines(page_bgr)
        return [ReadLine(t, b.as_list()) for t, b in zip(self.lines, boxes)]
