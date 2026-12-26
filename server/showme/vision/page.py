"""Find a sheet of paper in a camera frame and keep it locked between frames.

All guidance for the homework track is drawn in *page coordinates*: a flat,
fixed-size image of the sheet. The homography from page to camera is
re-estimated on every frame (the fast loop), so drawings stay glued to the
paper while the camera or the page moves, even though the reasoning that
produced them (the slow loop) ran seconds ago.
"""
from __future__ import annotations

import time
from dataclasses import dataclass

import cv2
import numpy as np

PAGE_W, PAGE_H = 1000, 1414  # A4 proportions; page coordinates are in this space


def order_corners(pts: np.ndarray) -> np.ndarray:
    """Return corners as top-left, top-right, bottom-right, bottom-left."""
    pts = np.asarray(pts, dtype=np.float32).reshape(4, 2)
    s = pts.sum(axis=1)
    d = np.diff(pts, axis=1).ravel()
    return np.array([pts[np.argmin(s)], pts[np.argmin(d)], pts[np.argmax(s)], pts[np.argmax(d)]], dtype=np.float32)


def _quad_ok(quad: np.ndarray, frame_area: float) -> bool:
    area = cv2.contourArea(quad.astype(np.float32))
    if area < 0.12 * frame_area or not cv2.isContourConvex(quad.astype(np.int32)):
        return False
    sides = [np.linalg.norm(quad[i] - quad[(i + 1) % 4]) for i in range(4)]
    return min(sides) > 0.15 * max(sides)


def _looks_like_paper(gray: np.ndarray, quad: np.ndarray) -> bool:
    """Paper is bright and mostly one shade (ink is a small fraction)."""
    mask = np.zeros_like(gray)
    cv2.fillConvexPoly(mask, quad.astype(np.int32), 255)
    inside = gray[mask > 0]
    if inside.size == 0:
        return False
    med = float(np.median(inside))
    uniform = float(np.mean(np.abs(inside.astype(np.float32) - med) < 25))
    ring = cv2.dilate(mask, np.ones((25, 25), np.uint8)) & ~mask
    outside = gray[ring > 0]
    brighter = outside.size == 0 or med > float(np.median(outside)) + 15
    return med > 120 and uniform > 0.75 and brighter


def detect_page(frame_bgr: np.ndarray) -> np.ndarray | None:
    """Detect the largest bright quadrilateral (the paper). Returns 4 ordered
    corners in frame pixels, or None."""
    h, w = frame_bgr.shape[:2]
    scale = 480.0 / max(h, w)
    small = cv2.resize(frame_bgr, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (5, 5), 0)
    area = gray.shape[0] * gray.shape[1]

    candidates = []
    # 1) Paper is usually the brightest large region.
    _, bright = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    bright = cv2.morphologyEx(bright, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    # 2) Edges, for when the background is also light.
    edges = cv2.dilate(cv2.Canny(gray, 40, 120), np.ones((3, 3), np.uint8))
    for mask in (bright, edges):
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for c in sorted(contours, key=cv2.contourArea, reverse=True)[:5]:
            peri = cv2.arcLength(c, True)
            for eps in (0.02, 0.03, 0.05):
                approx = cv2.approxPolyDP(c, eps * peri, True)
                if len(approx) == 4:
                    quad = order_corners(approx)
                    if _quad_ok(quad, area) and _looks_like_paper(gray, quad):
                        candidates.append(quad)
                    break
    if not candidates:
        return None
    best = max(candidates, key=lambda q: cv2.contourArea(q))
    return best / scale


def is_whole_frame(corners: np.ndarray, shape, tol: float = 0.03) -> bool:
    """True when the 'page' found is just the photo's own border, i.e. a
    close-up where the paper fills the frame and its edges are not visible."""
    h, w = shape[:2]
    frame = np.array([[0, 0], [w, 0], [w, h], [0, h]], np.float32)
    return bool(np.all(np.abs(corners - frame) <= tol * np.array([w, h])))


def fit_page(frame_bgr: np.ndarray) -> np.ndarray:
    """Use the whole image as the page, scaled into page coordinates without
    distortion and padded with white."""
    h, w = frame_bgr.shape[:2]
    s = min(PAGE_W / w, PAGE_H / h)
    small = cv2.resize(frame_bgr, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
    out = np.full((PAGE_H, PAGE_W, 3), 255, np.uint8)
    out[: small.shape[0], : small.shape[1]] = small
    return out


def page_homography(corners: np.ndarray) -> np.ndarray:
    """Homography mapping page coordinates -> frame pixels."""
    dst = np.asarray(corners, dtype=np.float32)
    src = np.array([[0, 0], [PAGE_W, 0], [PAGE_W, PAGE_H], [0, PAGE_H]], dtype=np.float32)
    return cv2.getPerspectiveTransform(src, dst)


def rectify(frame_bgr: np.ndarray, corners: np.ndarray) -> np.ndarray:
    """Warp the page to a flat PAGE_W x PAGE_H image."""
    H = page_homography(corners)
    return cv2.warpPerspective(frame_bgr, np.linalg.inv(H), (PAGE_W, PAGE_H), flags=cv2.INTER_LINEAR)


@dataclass
class TrackState:
    corners: np.ndarray | None  # frame pixels, ordered
    found: bool                  # detected in this frame (vs. held from earlier)
    stable: bool                 # the page has stopped moving: safe to read
    motion: float                # mean corner motion, as a fraction of frame size


class PageTracker:
    """Smooths detections over time, holds the page through brief dropouts,
    and reports when the page is steady enough to read."""

    def __init__(self, smoothing: float = 0.5, hold_seconds: float = 0.6,
                 stable_motion: float = 0.004, stable_frames: int = 4):
        self.smoothing = smoothing
        self.hold_seconds = hold_seconds
        self.stable_motion = stable_motion
        self.stable_frames = stable_frames
        self._corners: np.ndarray | None = None
        self._last_seen = 0.0
        self._still = 0

    def update(self, frame_bgr: np.ndarray, now: float | None = None) -> TrackState:
        now = time.monotonic() if now is None else now
        h, w = frame_bgr.shape[:2]
        found = detect_page(frame_bgr)
        if found is None:
            if self._corners is not None and now - self._last_seen <= self.hold_seconds:
                return TrackState(self._corners, False, False, 1.0)
            self._corners, self._still = None, 0
            return TrackState(None, False, False, 1.0)

        if self._corners is None:
            motion = 1.0
            self._corners = found
        else:
            motion = float(np.mean(np.linalg.norm(found - self._corners, axis=1)) / max(h, w))
            # Jump straight to big moves; smooth small jitter.
            a = 1.0 if motion > 0.05 else self.smoothing
            self._corners = a * found + (1 - a) * self._corners
        self._last_seen = now
        self._still = self._still + 1 if motion < self.stable_motion else 0
        return TrackState(self._corners.copy(), True, self._still >= self.stable_frames, motion)
