"""Hand-object contact: is this hand holding something, and what.

ShowMe used to infer holding from geometry alone (a gripping hand on the
smallest box under the palm). On real head-camera video that fails both
ways: a spoon in the hand makes the platter under it "held", and a hand
wrapped round a bottle hides the bottle from the detector. This module
looks at the hand itself: a small image classifier on a crop around the
hand says whether it holds something, and the holding hand is then matched
to recipe objects by what touches the fingers, not what lies under the palm.
"""
from __future__ import annotations

import numpy as np

CROP = 128           # classifier input, px
GROW = 2.2           # crop side / landmark extent: room for what the hand holds


def crop_box(points: np.ndarray, shape) -> tuple[float, float, float, float]:
    """Square around the hand's landmarks, centred a little towards the
    fingers (a held thing sits in the fingers, not at the wrist)."""
    pts = np.asarray(points, np.float32)
    lo, hi = pts.min(0), pts.max(0)
    centre = (lo + hi) / 2 * 0.6 + pts[[8, 12, 16]].mean(0) * 0.4
    side = max(float((hi - lo).max()) * GROW, 32.0)
    return (float(centre[0] - side / 2), float(centre[1] - side / 2),
            float(centre[0] + side / 2), float(centre[1] + side / 2))


def cut(frame: np.ndarray, box, size: int = CROP) -> np.ndarray:
    """The crop resized to ``size``; parts outside the frame are grey."""
    import cv2
    x0, y0, x1, y1 = box
    s = size / max(x1 - x0, 1e-3)
    m = np.array([[s, 0, -x0 * s], [0, s, -y0 * s]], np.float32)
    return cv2.warpAffine(frame, m, (size, size), flags=cv2.INTER_LINEAR,
                          borderMode=cv2.BORDER_CONSTANT, borderValue=(114, 114, 114))


# ---- which object: geometry ------------------------------------------------

FINGERS = [4, 8, 12, 16, 20, 3, 7, 11, 15, 19]   # tips and the joints below them


def _area(b) -> float:
    return max(b[2] - b[0], 0.0) * max(b[3] - b[1], 0.0)


def _inside(p, b, m: float = 0.0) -> bool:
    return b[0] - m <= p[0] <= b[2] + m and b[1] - m <= p[1] <= b[3] + m


def palm_choice(objs, hand):
    """The old rule: the smallest box with the palm in it (grown by 20%)."""
    under = []
    for name, b, s in objs:
        w, h = b[2] - b[0], b[3] - b[1]
        if _inside(hand.palm, (b[0] - 0.2 * w, b[1] - 0.2 * h, b[2] + 0.2 * w, b[3] + 0.2 * h)):
            under.append((_area(b), name))
    return min(under)[1] if under else None


def finger_choice(objs, points: np.ndarray):
    """The box the fingers are in. A box much bigger than the hand that the
    whole hand lies inside is a surface the hand is over (a platter, the
    board) and counts only when the fingers reach its edge, as when lifting
    a plate. Returns a recipe object id, or None if no box touches the fingers."""
    pts = np.asarray(points, np.float32)
    size = float(np.linalg.norm(pts[9] - pts[0])) or 1.0
    fingers = pts[FINGERS]
    best, best_score = None, 0.0
    for name, b, s in objs:
        n_in = sum(_inside(p, b, 0.1 * size) for p in fingers)
        if n_in == 0:
            continue
        big = _area(b) > (2.5 * size) ** 2
        if big and all(_inside(p, b, -0.25 * size) for p in pts):   # hand well inside: resting over it
            continue
        score = n_in / len(fingers) + 0.5 * s - (0.3 if big else 0.0)
        if score > best_score:
            best, best_score = name, score
    return best


# ---- holding or not: a small image classifier ------------------------------

STATES = ("free", "hold", "touch")


class HandState:
    """free / hold / touch from a hand crop (``crop_box`` + ``cut``)."""

    def __init__(self, weights):
        from ultralytics import YOLO
        self.model = YOLO(str(weights), task="classify")
        self.names = self.model.names

    def probs(self, crop_bgr: np.ndarray) -> dict[str, float]:
        r = self.model.predict(crop_bgr, imgsz=CROP, verbose=False)[0]
        p = r.probs.data.tolist()
        return {self.names[i]: float(v) for i, v in enumerate(p)}

    def predict(self, crop_bgr: np.ndarray) -> str:
        return decide(self.probs(crop_bgr))


HOLD_AT = 0.15   # P(hold) above this is holding: set on the validation recordings for >= 90% hold recall


def decide(p: dict[str, float]) -> str:
    if p.get("hold", 0.0) >= HOLD_AT:
        return "hold"
    return "free" if p.get("free", 0.0) >= p.get("touch", 0.0) else "touch"


# ---- in the live session ---------------------------------------------------

class Contact:
    """What the session uses: the hand-state classifier sets each hand's
    grip (instead of finger curl), and detection also looks at a zoomed crop
    around each hand, where held things are small and half covered."""

    def __init__(self, state_weights=None, zoom: int = 0):
        self.state = HandState(state_weights) if state_weights else None
        self.zoom = zoom

    def classify(self, frame: np.ndarray, hands) -> None:
        if self.state is None:
            return
        for h in hands:
            if h.points is None:
                continue
            h.state = decide(self.state.probs(cut(frame, crop_box(h.points, frame.shape))))
            h.grip = h.state == "hold"

    def zoomed(self, detector, frame: np.ndarray, hands) -> list:
        """Detections in a crop around each hand, in frame coordinates."""
        from .objects import Detection
        out = []
        if not self.zoom:
            return out
        for h in hands:
            if h.points is None:
                continue
            box = crop_box(h.points, frame.shape)
            s = (box[2] - box[0]) / self.zoom
            for d in detector.detect(cut(frame, box, self.zoom)):
                b = d.box
                out.append(Detection(d.name, (box[0] + b[0] * s, box[1] + b[1] * s, box[0] + b[2] * s,
                                              box[1] + b[3] * s), d.score))
        return out
