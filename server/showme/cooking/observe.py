"""What ShowMe sees in the kitchen, and the spatial and motion facts recipes
are written in.

A ``Scene`` is one moment: tracked objects (named by the recipe's object
ids) and hands, in pixels. ``History`` keeps the last few seconds, so a
condition can require a fact to hold for a while ("the pan stays on the
stove for 1 s"), or a hand to move in a pattern ("stirring over the pan").

All geometry is image-space and deliberately simple. It works for a phone
propped up in front of the worktop (looking down at about 30-70 deg, where
"over" means above in the image) and for a camera looking straight down (a
head camera, a phone held over the worktop), where a thing held over another
is in front of it: its box overlaps the other's. Both readings are accepted.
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
    points: np.ndarray | None = None   # 21 landmarks, px (when the hand tracker gives them)
    state: str = ""          # free / hold / touch, from the hand-state classifier (scene/contact.py)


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


def overlap(a: Box, b: Box) -> float:
    """Intersection over the smaller box's area."""
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    small = min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1]))
    return ix * iy / small if small > 0 else 0.0


OVERLAP = 0.3   # seen from above, a held thing over a target covers at least this much of the smaller box


IN_HAND = 1.0   # seen from above, a held thing is in the hand: a palm within a hand size of its box (the palm point
                # lies outside a gripped bottle's box, about 0.7 hand sizes off it)


def palm_gap(h: Hand, b: Box) -> float:
    """Distance from the palm to box b (0 inside it), in hand sizes."""
    dx = max(b[0] - h.palm[0], 0.0, h.palm[0] - b[2])
    dy = max(b[1] - h.palm[1], 0.0, h.palm[1] - b[3])
    return math.hypot(dx, dy) / max(h.size, 1.0)


def is_over(a: Obj, b: Obj, hands: list[Hand] | None = None) -> bool:
    """a is held over b, as when pouring or tipping something in: above b in
    the image (camera in front), or in front of it (camera looking down).

    Seen from above, overlap alone is weak evidence: anything held near a big
    platter overlaps it, and a remembered hold can sit on a stale box far from
    any hand. So, given the hands, overlap counts only while a hand is at a."""
    if not a.held:
        return False
    ax = a.centre[0]
    lo, hi = b.box[0] - 0.2 * b.w, b.box[2] + 0.2 * b.w
    if lo <= ax <= hi and a.centre[1] < b.centre[1] and a.box[3] <= b.box[1] + 0.6 * b.h:
        return True
    if overlap(a.box, b.box) < OVERLAP:
        return False
    return hands is None or any(palm_gap(h, a.box) <= IN_HAND for h in hands)


def hand_near(hand: Hand, b: Obj, margin: float = 0.3) -> bool:
    return _inside(hand.palm, _expand(b.box, margin))


def held_by(o: Obj, hands: list[Hand]) -> bool:
    """Holding: a gripping hand on the object (palm inside its slightly grown box)."""
    return any(h.grip and _inside(h.palm, _expand(o.box, 0.2)) for h in hands)


class Holds:
    """Decides which object each hand holds: at most one per hand.

    Several boxes can lie under one palm (the pan, and the stove under it),
    and a gripping hand moving across the worktop passes over things it does
    not take (carrying a pinch of sugar over the milk). So:
      - a hand keeps what it holds until it opens: a box that lags behind a
        fast-moving hand (the knife while sawing) is still in the hand, and an
        open reading on a single frame is not a release (``release`` s);
      - it takes something new only while nearly still (a grab is reach,
        stop, close; a grip that flickers mid-carry is not a grab), or when it
        first comes into view gripping, and then the smallest box under the
        palm: the thing in a hand is in front of what it is over.
    Fixtures (``fixed``: the stove) are never held.

    With ``fingers`` (and hands that carry landmarks), a grab takes the box
    the fingers are in instead (``scene.contact.finger_choice``): a platter
    under a hand holding a spoon is not taken, and a hand holding something
    that is not a recipe object holds nothing.
    """

    def __init__(self, still: float = 1.5, release: float = 0.25, fixed: set[str] = frozenset(),
                 fingers: bool = False):
        self.still, self.release = still, release   # hand sizes per second; seconds open
        self.fixed = set(fixed)
        self.fingers = fingers
        self._prev: list[tuple[Hand, int | None, float | None]] = []   # hand, held track, open since
        self._t: float | None = None

    def update(self, objs: list[Obj], hands: list[Hand], t: float) -> set[int]:
        dt = (t - self._t) if self._t is not None else 0.0
        if hands or self._t is None:
            self._t = t
        if dt > 0.5:            # out of sight too long: any hand now is a fresh one
            self._prev = []
        for o in objs:
            o.held = False
        by_id = {o.track: o for o in objs}
        held: set[int] = set()
        now: list[tuple[Hand, int | None, float | None]] = []
        for h in hands:
            prev = min(self._prev, key=lambda ph: math.dist(ph[0].palm, h.palm), default=None)
            had = prev[1] if prev is not None and prev[1] in by_id and prev[1] not in held else None
            open_since = None if h.grip else (prev[2] if prev is not None and prev[2] is not None else t)
            took = None
            if had is not None and (h.grip or t - open_since < self.release):
                took = by_id[had]
            elif h.grip:
                under = [o for o in objs if _inside(h.palm, _expand(o.box, 0.2)) and o.track not in held
                         and o.name not in self.fixed]
                fresh = prev is None
                slow = prev is not None and dt > 0 and math.dist(prev[0].palm, h.palm) / dt < self.still * h.size
                if self.fingers and h.points is not None:
                    from ..scene.contact import finger_choice
                    free = [o for o in objs if o.track not in held and o.name not in self.fixed]
                    pick = finger_choice([(o.track, o.box, o.score) for o in free], h.points)
                    under = [o for o in free if o.track == pick]
                if under and (fresh or slow):
                    took = min(under, key=lambda o: o.w * o.h)
            if took is not None:
                took.held = True
                held.add(took.track)
            now.append((h, took.track if took is not None else None, open_since))
        if hands:               # a hand missed for a frame or two keeps its state
            self._prev = now
        return held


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


def _stick_holds(prev: Scene, cur: Scene, seen: dict[str, float], bridge: float = 0.6) -> None:
    """Holding persists over short gaps: grip readings flicker, hands drop out
    for a frame. An object held a moment ago (a real reading within
    ``bridge`` s) stays held while a hand is still on it, even if the grip
    reads open, or while no hand is seen at all. Longer than that, an open
    hand resting on something is not holding it."""
    for o in cur.objects:
        if o.held:
            seen[o.name] = cur.t
    was = {o.name for o in prev.objects if o.held}
    for o in cur.objects:
        if o.held or o.name not in was or cur.t - prev.t > 0.6 or cur.t - seen.get(o.name, -1e9) > bridge:
            continue
        if not cur.hands or any(_inside(h.palm, _expand(o.box, 0.2)) for h in cur.hands):
            o.held = True


class History:
    """The last ``keep`` seconds of scenes."""

    def __init__(self, keep: float = 12.0):
        self.keep = keep
        self.scenes: deque[Scene] = deque()
        self._held_seen: dict[str, float] = {}

    def add(self, s: Scene) -> None:
        if self.scenes:
            _stick_holds(self.scenes[-1], s, self._held_seen)
        else:
            self._held_seen.update({o.name: s.t for o in s.objects if o.held})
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
