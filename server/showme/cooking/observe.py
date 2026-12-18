"""What ShowMe sees in the kitchen, and the spatial and motion facts recipes
are written in.

A ``Scene`` is one moment: tracked objects (named by the recipe's object
ids) and hands, in pixels. ``History`` keeps the last few seconds, so a
condition can require a fact to hold for a while ("the pan stays on the
stove for 1 s"), or a hand to move in a pattern ("stirring over the pan").

All geometry is image-space and deliberately simple: it is meant for a
phone propped up or held over a worktop, looking down at about 30-70 deg.
"""
from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass, field

import numpy as np

Box = tuple[float, float, float, float]


@dataclass
class Obj:
    track: int
    name: str
    box: Box
    score: float = 1.0
    held: bool = False

    @property
    def w(self) -> float:
        return self.box[2] - self.box[0]

    @property
    def h(self) -> float:
        return self.box[3] - self.box[1]

    @property
    def centre(self) -> tuple[float, float]:
        return (self.box[0] + self.box[2]) / 2, (self.box[1] + self.box[3]) / 2


@dataclass
class Hand:
    palm: tuple[float, float]
    size: float              # wrist to middle-finger base, px
    grip: bool = False       # fingers curled round something
    side: str = ""


@dataclass
class Scene:
    t: float
    objects: list[Obj] = field(default_factory=list)
    hands: list[Hand] = field(default_factory=list)

    def named(self, name: str) -> list[Obj]:
        return [o for o in self.objects if o.name == name]


def _expand(b: Box, fx: float, fy: float | None = None) -> Box:
    fy = fx if fy is None else fy
    w, h = b[2] - b[0], b[3] - b[1]
    return (b[0] - w * fx, b[1] - h * fy, b[2] + w * fx, b[3] + h * fy)


def _inside(p, b: Box) -> bool:
    return b[0] <= p[0] <= b[2] and b[1] <= p[1] <= b[3]


# ---- facts about one moment -------------------------------------------------

def is_on(a: Obj, b: Obj) -> bool:
    """a rests on b: a is not held and its bottom centre lies on b's surface."""
    if a.held:
        return False
    foot = ((a.box[0] + a.box[2]) / 2, a.box[3])
    return _inside(foot, _expand(b.box, 0.1, 0.15)) and a.centre[1] < b.box[3]


def is_over(a: Obj, b: Obj) -> bool:
    """a is held above b, as when pouring or tipping something in."""
    if not a.held:
        return False
    ax = a.centre[0]
    lo, hi = b.box[0] - 0.2 * b.w, b.box[2] + 0.2 * b.w
    return lo <= ax <= hi and a.centre[1] < b.centre[1] and a.box[3] <= b.box[1] + 0.6 * b.h


def hand_near(hand: Hand, b: Obj, margin: float = 0.3) -> bool:
    return _inside(hand.palm, _expand(b.box, margin))


def held_by(o: Obj, hands: list[Hand]) -> bool:
    """Holding: a gripping hand on the object (palm inside its slightly grown box)."""
    return any(h.grip and _inside(h.palm, _expand(o.box, 0.2)) for h in hands)


# ---- motion ---------------------------------------------------------------

FLAT = 0.25  # path width / length below which a motion is a line (saw), above a loop (stir)


def _track(points: np.ndarray, size: float) -> np.ndarray:
    """Centred, in hand sizes, lightly smoothed (tracker jitter would make a
    straight sawing line look wide)."""
    p = np.asarray(points, np.float32)
    if len(p) >= 5:
        k = np.ones(3) / 3
        p = np.stack([np.convolve(p[:, i], k, mode="valid") for i in range(2)], 1)
    return (p - p.mean(0)) / max(size, 1e-3)


def stir_turns(points: np.ndarray, size: float) -> float:
    """Signed turns swept round the path's centre (stirring is >= ~1.5 turns
    at a radius of at least a fifth of the hand)."""
    p = _track(points, size)
    if len(p) < 6:
        return 0.0
    r = np.linalg.norm(p, axis=1)
    if np.median(r) < 0.2:
        return 0.0
    sv = np.linalg.svd(p, compute_uv=False)
    if sv[0] < 1e-6 or sv[1] / sv[0] < FLAT:  # a line, not a loop: sawing, not stirring
        return 0.0
    ang = np.unwrap(np.arctan2(p[:, 1], p[:, 0]))
    return float((ang[-1] - ang[0]) / (2 * math.pi))


def saw_strokes(points: np.ndarray, size: float) -> int:
    """Back-and-forth strokes along one axis (cutting, spreading)."""
    p = _track(points, size)
    if len(p) < 6:
        return 0
    u, s, vt = np.linalg.svd(p - p.mean(0), full_matrices=False)
    if s[0] < 1e-6 or (s[1] / s[0]) > FLAT:  # not mostly along one line
        return 0
    x = p @ vt[0]
    if np.ptp(x) < 0.25:                      # too small to be a stroke
        return 0
    k = max(1, len(x) // 20)
    x = np.convolve(x, np.ones(k) / k, mode="valid") if len(x) > k else x
    dx = np.diff(x)
    dead = 0.02 * np.ptp(x)
    signs = np.sign(dx[np.abs(dx) > dead])
    return int((np.diff(signs) != 0).sum()) if len(signs) else 0


def _stick_holds(prev: Scene, cur: Scene) -> None:
    """Holding persists: grip readings flicker, hands drop out for a frame.
    An object held a moment ago stays held while a hand is still on it (even
    if the grip reads open), or while no hand is seen at all."""
    was = {o.name for o in prev.objects if o.held}
    for o in cur.objects:
        if o.held or o.name not in was or cur.t - prev.t > 0.6:
            continue
        if not cur.hands or any(_inside(h.palm, _expand(o.box, 0.2)) for h in cur.hands):
            o.held = True


class History:
    """The last ``keep`` seconds of scenes."""

    def __init__(self, keep: float = 12.0):
        self.keep = keep
        self.scenes: deque[Scene] = deque()

    def add(self, s: Scene) -> None:
        if self.scenes:
            _stick_holds(self.scenes[-1], s)
        self.scenes.append(s)
        while self.scenes and s.t - self.scenes[0].t > self.keep:
            self.scenes.popleft()

    @property
    def now(self) -> float:
        return self.scenes[-1].t if self.scenes else 0.0

    def window(self, seconds: float) -> list[Scene]:
        t0 = self.now - seconds
        return [s for s in self.scenes if s.t >= t0]

    def held_for(self, fact, seconds: float, share: float = 0.75) -> bool:
        """``fact(scene)`` true in at least ``share`` of the scenes of the last
        ``seconds`` where it could be judged, and the window really covers that
        long. ``fact`` returns None when it can't tell (an object or the hand
        not detected in that frame): a missed detection is not evidence."""
        w = self.window(seconds)
        if len(w) < 3 or w[-1].t - w[0].t < 0.8 * seconds:
            return False
        judged = [v for v in (fact(s) for s in w) if v is not None]
        return len(judged) >= 0.5 * len(w) and sum(judged) >= share * len(judged)

    def hand_path(self, seconds: float, where=None) -> tuple[np.ndarray, float]:
        """Palm positions of the hand that is in ``where`` (most of the time), and its size."""
        pts, sizes = [], []
        for s in self.window(seconds):
            hs = [h for h in s.hands if where is None or where(s, h)]
            if hs:
                pts.append(hs[0].palm)
                sizes.append(hs[0].size)
        return np.array(pts, np.float32).reshape(-1, 2), float(np.median(sizes)) if sizes else 1.0
