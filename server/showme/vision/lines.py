"""Find lines of handwriting on a flattened page.

Used to place guidance (circle a line, write the next line below it) and as
a fallback when the recogniser does not return positions. Also produces a
cheap fingerprint of the ink, so the slow loop only re-reads the page when
the student has written something new.
"""
from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass(frozen=True)
class Box:
    x0: int
    y0: int
    x1: int
    y1: int

    @property
    def h(self) -> int:
        return self.y1 - self.y0

    def as_list(self) -> list[int]:
        return [self.x0, self.y0, self.x1, self.y1]


def _long_runs(ink: np.ndarray, kw: int, kh: int) -> np.ndarray:
    """What a kw x kh rectangle fits into: cv2.morphologyEx(ink, MORPH_OPEN, rectangle), pixel for pixel, but from running
    sums, so a long rectangle costs no more than a short one. In a browser, where OpenCV has no fast path for it, that is
    30 ms instead of 220."""
    h, w = ink.shape

    def total(on: np.ndarray, outside: int) -> np.ndarray:
        s = cv2.integral(cv2.copyMakeBorder(on, kh // 2, kh - 1 - kh // 2, kw // 2, kw - 1 - kw // 2, cv2.BORDER_CONSTANT, value=outside))
        return s[kh:kh + h, kw:kw + w] - s[:h, kw:kw + w] - s[kh:kh + h, :w] + s[:h, :w]

    fits = (total((ink > 0).astype(np.uint8), 1) == kw * kh).astype(np.uint8)
    return (total(fits, 0) > 0).astype(np.uint8) * 255


def ink_mask(page_bgr: np.ndarray) -> np.ndarray:
    """Binary mask of pen ink, with printed ruling and paper texture removed."""
    hsv = cv2.cvtColor(page_bgr, cv2.COLOR_BGR2HSV)
    gray = cv2.cvtColor(page_bgr, cv2.COLOR_BGR2GRAY)
    ink = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 41, 18)
    # Faint coloured ruling (light blue/red lines) is low-saturation-and-light; pen is dark.
    faint = (hsv[..., 2] > 150) & (gray > 140)
    ink[faint] = 0
    # Remove long thin horizontal / vertical rules (notebook lines, margins).
    for kernel in ((page_bgr.shape[1] // 6, 1), (1, page_bgr.shape[0] // 6)):
        ink = cv2.subtract(ink, _long_runs(ink, *kernel))
    # Trim the border, where the page edge and the background leak in.
    m = int(0.03 * min(ink.shape))
    ink[:m] = 0; ink[-m:] = 0; ink[:, :m] = 0; ink[:, -m:] = 0
    return cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))


def _runs(on: np.ndarray) -> list[list[int]]:
    """[start, end) of each run of True."""
    d = np.diff(np.concatenate([[0], on.astype(np.int8), [0]]))
    return [[int(a), int(b)] for a, b in zip(np.where(d == 1)[0], np.where(d == -1)[0])]


def _char_height(ink: np.ndarray) -> float:
    """Typical handwritten character height: median height of the
    character-sized connected components."""
    n, _, stats, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)
    hs = stats[1:, cv2.CC_STAT_HEIGHT]
    hs = hs[(hs >= 10) & (stats[1:, cv2.CC_STAT_AREA] >= 30)]
    return float(np.percentile(hs, 75)) if len(hs) else 30.0


def _split_band(prof: np.ndarray, y0: int, y1: int, ch: float) -> list[list[int]]:
    """Split a band that holds several lines (joined by descenders such as a
    long 'y' tail) at its deepest valleys, while it is too tall for one line."""
    h = y1 - y0
    if h < 1.8 * ch:
        return [[y0, y1]]
    seg = prof[y0:y1]
    margin = int(0.6 * ch)
    if h - 2 * margin < 3:
        return [[y0, y1]]
    inner = seg[margin:h - margin]
    p90 = np.percentile(seg, 90)
    # A real gap is a deep valley with a full line of ink on both sides,
    # not the dip under an exponent or above a descender. Cut in the middle
    # of the valley, trying the deepest valleys first.
    low = inner <= inner.min() + 0.05 * p90
    cands = sorted(_runs(low), key=lambda r: inner[r[0]:r[1]].mean())
    k = None
    for a, b in cands:
        c = margin + (a + b) // 2
        if seg[c] <= 0.25 * p90 and seg[:c].max() >= 0.6 * p90 and seg[c:].max() >= 0.6 * p90:
            k = c
            break
    if k is None:
        return [[y0, y1]]
    cut = y0 + k
    return _split_band(prof, y0, cut, ch) + _split_band(prof, cut, y1, ch)


def line_ink(page_bgr: np.ndarray, min_height: int = 18, ink: np.ndarray | None = None) -> list[tuple[Box, np.ndarray]]:
    """Lines of handwriting, top to bottom: each line's box and an ink mask
    (page sized) holding only that line's strokes.

    Rows with ink form bands; bands too tall for one line are split at their
    valleys. Each stroke (connected component) then goes to the band holding
    its centre, so a descender that dips into the next line stays with its
    own line, and a stroke much taller than a line (a crossing-out) is cut to
    the band. ``ink``: the page's ink mask, if it is known already."""
    ink = ink_mask(page_bgr) if ink is None else ink
    rows = (ink > 0).sum(axis=1).astype(np.float32)
    on = rows > max(3, 0.004 * ink.shape[1])
    bands: list[list[int]] = []
    for b in _runs(on):  # merge bands separated by small gaps (exponents, dots)
        if bands and b[0] - bands[-1][1] < 14:
            bands[-1][1] = b[1]
        else:
            bands.append(b)
    ch = _char_height(ink)
    prof = np.convolve(rows, np.ones(max(3, int(ch * 0.15)) | 1) / (max(3, int(ch * 0.15)) | 1), "same")
    split = [s for y0, y1 in bands for s in _split_band(prof, y0, y1, ch)]
    split = [b for b in split if b[1] - b[0] >= min_height]
    if not split:
        return []

    centres = np.array([(a + b) / 2 for a, b in split])
    masks = [np.zeros_like(ink) for _ in split]
    n, lab, stats, cents = cv2.connectedComponentsWithStats(ink, connectivity=8)
    for i in range(1, n):
        x, y, w, h = stats[i, :4]
        cy = cents[i][1]
        k = next((j for j, (a, b) in enumerate(split) if a <= cy < b), None)
        if k is None:
            k = int(np.argmin(np.abs(centres - cy)))
            a, b = split[k]
            if min(abs(cy - a), abs(cy - b)) > ch:   # stray mark far from any line
                continue
        sub = lab[y:y + h, x:x + w] == i
        a, b = split[k]
        if h > 1.6 * (b - a):                       # crossing-out etc.: keep only this band's part
            rows_idx = np.arange(y, y + h)[:, None]
            sub &= (rows_idx >= a) & (rows_idx < b)
        masks[k][y:y + h, x:x + w][sub] = 255

    out = []
    for m in masks:
        ys, xs = np.where(m > 0)
        if len(xs) < 10 or ys.max() - ys.min() + 1 < min_height // 2:
            continue
        out.append((Box(int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1), m))
    return out


def find_lines(page_bgr: np.ndarray, min_height: int = 18) -> list[Box]:
    return [b for b, _ in line_ink(page_bgr, min_height)]


def ink_fingerprint(page_bgr: np.ndarray, ink: np.ndarray | None = None) -> np.ndarray:
    """Tiny ink map, compared between readings to detect new writing."""
    ink = (ink_mask(page_bgr) if ink is None else ink)[:1400, :1000]
    # Max-pool 20x20 cells: a cell is 'inked' if any stroke passes through it,
    # so even a short new line flips several cells.
    cells = ink.reshape(70, 20, 50, 20).max(axis=(1, 3))
    return (cells > 0).astype(np.float32)


def ink_changed(a: np.ndarray | None, b: np.ndarray, min_cells: int = 6) -> bool:
    """New writing flips a cluster of cells; noise flips the odd cell at a
    stroke edge. Count flipped cells that have a flipped neighbour."""
    if a is None:
        return True
    flipped = (a != b).astype(np.uint8)
    neighbours = cv2.filter2D(flipped, -1, np.ones((3, 3), np.float32)) - flipped
    return int(((flipped > 0) & (neighbours > 0)).sum()) >= min_cells
