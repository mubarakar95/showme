"""Synthetic homework scenes: handwritten-style working on a sheet of paper,
photographed at an angle on a desk.

Used for tests, for the fake-camera demo, and later as extra training data
for our own handwriting recogniser. Every scene comes with ground truth:
the text of each line, its box in page coordinates, and the page corners in
the camera frame.
"""
from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from .vision.page import PAGE_H, PAGE_W, order_corners

FONT = cv2.FONT_HERSHEY_SCRIPT_SIMPLEX
INK = (120, 40, 20)  # dark blue ballpoint (BGR)


@dataclass
class Scene:
    frame: np.ndarray          # camera image (BGR)
    page: np.ndarray           # flat page (BGR), PAGE_W x PAGE_H
    corners: np.ndarray        # page corners in frame pixels (TL, TR, BR, BL)
    lines: list[str]
    boxes: list[list[int]]     # [x0, y0, x1, y1] per line, page coordinates


def blank_page(rng: np.random.Generator, ruled: bool = True) -> np.ndarray:
    page = np.full((PAGE_H, PAGE_W, 3), 245, np.uint8)
    page = (page.astype(np.int16) + rng.normal(0, 3, page.shape)).clip(0, 255).astype(np.uint8)
    if ruled:
        for y in range(180, PAGE_H - 60, 70):
            cv2.line(page, (0, y), (PAGE_W, y), (235, 205, 170), 2)  # light blue rule
        cv2.line(page, (110, 0), (110, PAGE_H), (190, 190, 245), 2)  # red margin
    return page


def write_line(page: np.ndarray, text: str, x: int, baseline: int, rng: np.random.Generator,
               scale: float = 1.6, color=INK, thickness: int = 3) -> list[int]:
    """Draw text with per-glyph jitter. '^' raises the following digits/letters.
    Returns the inked box [x0, y0, x1, y1]."""
    cx = x
    x0, y0, x1, y1 = x, baseline, x, baseline
    sup = False
    for ch in text:
        if ch == "^":
            sup = True
            continue
        if sup and not ch.isalnum():
            sup = False
        s = scale * (0.6 if sup else 1.0) * rng.uniform(0.93, 1.07)
        dy = (-int(26 * scale) if sup else 0) + int(rng.normal(0, 1.5))
        (tw, th), _ = cv2.getTextSize(ch, FONT, s, thickness)
        if ch != " ":
            cv2.putText(page, ch, (cx, baseline + dy), FONT, s, color, thickness, cv2.LINE_AA)
            x0, x1 = min(x0, cx), max(x1, cx + tw)
            y0, y1 = min(y0, baseline + dy - th), max(y1, baseline + dy + int(0.3 * th))
        cx += tw + int(rng.normal(2, 1))
    return [x0, y0, x1, y1]


def render_page(lines: list[str], seed: int = 0, ruled: bool = True) -> tuple[np.ndarray, list[list[int]]]:
    rng = np.random.default_rng(seed)
    page = blank_page(rng, ruled)
    boxes = []
    for i, text in enumerate(lines):
        baseline = 240 + i * 140
        boxes.append(write_line(page, text, 170 + int(rng.normal(0, 6)), baseline, rng))
    return page, boxes


def place_on_desk(page: np.ndarray, corners: np.ndarray, size=(1280, 720), seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed + 1)
    w, h = size
    # Wood-ish desk: warm colour, horizontal grain, noise.
    desk = np.zeros((h, w, 3), np.float32)
    desk[:] = (60, 95, 140)
    grain = np.sin(np.linspace(0, 60, h))[:, None] * 12 + rng.normal(0, 6, (h, w))
    desk += grain[..., None]
    desk = desk.clip(0, 255).astype(np.uint8)
    src = np.array([[0, 0], [PAGE_W, 0], [PAGE_W, PAGE_H], [0, PAGE_H]], np.float32)
    H = cv2.getPerspectiveTransform(src, corners.astype(np.float32))
    warped = cv2.warpPerspective(page, H, (w, h))
    mask = cv2.warpPerspective(np.full(page.shape[:2], 255, np.uint8), H, (w, h))
    frame = np.where(mask[..., None] > 0, warped, desk)
    # Soft lighting falloff and sensor noise.
    yy, xx = np.mgrid[0:h, 0:w]
    light = 1.0 - 0.18 * (((xx - w * 0.4) / w) ** 2 + ((yy - h * 0.3) / h) ** 2)
    frame = (frame * light[..., None] + rng.normal(0, 2.5, frame.shape)).clip(0, 255).astype(np.uint8)
    return frame


def default_corners(size=(1280, 720), tilt: float = 0.0, shift=(0.0, 0.0)) -> np.ndarray:
    """A page seen slightly from above and in front, about 85% of frame height."""
    w, h = size
    ph = 0.9 * h
    pw = ph * PAGE_W / PAGE_H
    cx, cy = w / 2 + shift[0] * w, h / 2 + shift[1] * h
    top_squeeze = 0.08 * pw  # perspective: the far edge looks narrower
    pts = np.array([
        [cx - pw / 2 + top_squeeze, cy - ph / 2],
        [cx + pw / 2 - top_squeeze, cy - ph / 2],
        [cx + pw / 2, cy + ph / 2],
        [cx - pw / 2, cy + ph / 2],
    ], np.float32)
    c, s = np.cos(tilt), np.sin(tilt)
    pts = (pts - [cx, cy]) @ np.array([[c, -s], [s, c]], np.float32).T + [cx, cy]
    return order_corners(pts)


def make_scene(lines: list[str], seed: int = 0, size=(1280, 720), tilt: float = 0.05,
               shift=(0.0, 0.0)) -> Scene:
    page, boxes = render_page(lines, seed)
    corners = default_corners(size, tilt, shift)
    frame = place_on_desk(page, corners, size, seed)
    return Scene(frame, page, corners, list(lines), boxes)
