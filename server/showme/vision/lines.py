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
        rules = cv2.morphologyEx(ink, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, kernel))
        ink = cv2.subtract(ink, rules)
    # Trim the border, where the page edge and the background leak in.
    m = int(0.03 * min(ink.shape))
    ink[:m] = 0; ink[-m:] = 0; ink[:, :m] = 0; ink[:, -m:] = 0
    return cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))


def find_lines(page_bgr: np.ndarray, min_height: int = 18) -> list[Box]:
    ink = ink_mask(page_bgr)
    rows = (ink > 0).sum(axis=1)
    on = rows > max(3, 0.004 * ink.shape[1])
    bands, start = [], None
    for y, v in enumerate(on):
        if v and start is None:
            start = y
        elif not v and start is not None:
            bands.append([start, y]); start = None
    if start is not None:
        bands.append([start, len(on)])

    # Merge bands separated by small gaps (exponents, dots, descenders).
    merged: list[list[int]] = []
    for b in bands:
        if merged and b[0] - merged[-1][1] < 14:
            merged[-1][1] = b[1]
        else:
            merged.append(b)

    boxes = []
    for y0, y1 in merged:
        if y1 - y0 < min_height:
            continue
        cols = np.where((ink[y0:y1] > 0).sum(axis=0) > 0)[0]
        if len(cols) < 10:
            continue
        boxes.append(Box(int(cols[0]), y0, int(cols[-1]) + 1, y1))
    return boxes


def ink_fingerprint(page_bgr: np.ndarray) -> np.ndarray:
    """Tiny ink map, compared between readings to detect new writing."""
    ink = ink_mask(page_bgr)[:1400, :1000]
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
