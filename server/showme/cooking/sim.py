"""A simulated cook, for testing and benchmarking the step tracker.

It lays the recipe's objects out on a worktop (1280x720 image space),
then performs the recipe with one hand: reaching, gripping, carrying,
pouring, sawing back and forth, stirring in circles, waiting. Perception
is corrupted the way a real detector and hand tracker are: missed
detections, jittery boxes, a hand that drops out, a grip that flickers,
and the odd false object.

Mistakes can be planted, each with the event ShowMe should raise:

  order    do a step before one it depends on            -> order
  skip     never do a step                                -> order or skipped
  early    pick up a later step's object, put it back     -> early
  missing  one object is never in view                    -> missing
  overdue  wait far too long on a timed step              -> overdue

This is a test of the reasoning layer, not of perception: the noise
model is simple, and real footage is the real test.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

import numpy as np

from .engine import Recipe, Step
from .observe import Hand, Obj, Scene

W, H = 1280, 720
SIZES = {  # (w, h) in px
    "stove": (420, 170), "board": (300, 150), "plate": (240, 110), "pan": (210, 120),
    "jug": (90, 140), "cup": (80, 85), "milk": (80, 160), "tea": (80, 100), "sugar": (85, 100),
    "knife": (180, 40), "bread": (140, 70), "tomato": (75, 70), "cheese": (110, 50),
}
HAND = 95.0
HZ = 10


@dataclass
class Noise:
    drop: float = 0.12        # object missed in a frame
    jitter: float = 6.0       # box px
    hand_drop: float = 0.08
    hand_jitter: float = 5.0
    grip_flip: float = 0.04
    false_obj: float = 0.02   # a spurious detection per frame


@dataclass
class Plan:
    kind: str = "none"
    step: str | None = None
    obj: str | None = None


@dataclass
class Run:
    scenes: list[Scene]
    world: list[tuple]
    truth_done: dict[str, tuple[float, float]]   # step -> (start, end) of the action
    plan: Plan
    expect: list[tuple[str, str]] = field(default_factory=list)  # (event kind, step or object)


class _World:
    def __init__(self, recipe: Recipe, rng: random.Random, absent: str | None):
        self.rng = rng
        self.boxes: dict[str, list[float]] = {}
        self.home: dict[str, list[float]] = {}
        self.held: str | None = None
        names = [n for n in recipe.objects if n != absent]
        # Big surfaces along the back, small things in front of them.
        big = [n for n in names if n in ("stove", "board", "plate")]
        small = [n for n in names if n not in big]
        x = 40.0
        for n in big:
            w, h = SIZES.get(n, (200, 120))
            self.boxes[n] = [x, 300, x + w, 300 + h]
            x += w + rng.uniform(30, 70)
        x = 60.0
        for n in small:
            w, h = SIZES.get(n, (90, 90))
            y1 = rng.uniform(640, 700)
            self.boxes[n] = [x, y1 - h, x + w, y1]
            x += w + rng.uniform(25, 60)
        if x > W - 20:   # squeeze if crowded
            k = (W - 40) / x
            for n in small:
                b = self.boxes[n]
                self.boxes[n] = [b[0] * k, b[1], b[0] * k + (b[2] - b[0]), b[3]]
        self.home = {n: list(b) for n, b in self.boxes.items()}

    def centre(self, n):
        b = self.boxes[n]
        return ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)

    def move_to(self, n, cx, cy):
        b = self.boxes[n]
        w, h = b[2] - b[0], b[3] - b[1]
        self.boxes[n] = [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2]


class Cook:
    def __init__(self, recipe: Recipe, seed: int = 0, noise: Noise | None = None, absent: str | None = None):
        self.recipe = recipe
        self.rng = random.Random(seed)
        self.noise = noise or Noise()
        self.world = _World(recipe, self.rng, absent)
        self.t = 0.0
        self.palm = [W * 0.5, H * 0.95]
        self.grip = False
        self.scenes: list[Scene] = []
        self.world_frames: list[tuple] = []   # what really happened, for rendering video
        self.truth: dict[str, tuple[float, float]] = {}

    # -- recording ---------------------------------------------------------
    def frame(self, hz: float = HZ) -> None:
        n, r = self.noise, self.rng
        objs, tid = [], 0
        for name, b in self.world.boxes.items():
            tid += 1
            if r.random() < n.drop:
                continue
            jb = tuple(v + r.gauss(0, n.jitter) for v in b)
            objs.append(Obj(tid, name, jb, 0.8, held=(self.world.held == name)))
        if r.random() < n.false_obj:
            name = r.choice(list(self.recipe.objects))
            w, h = SIZES.get(name, (90, 90))
            x, y = r.uniform(0, W - w), r.uniform(0, H - h)
            objs.append(Obj(999, name, (x, y, x + w, y + h), 0.3))
        hands = []
        if r.random() >= n.hand_drop:
            grip = self.grip if r.random() >= n.grip_flip else not self.grip
            hands.append(Hand((self.palm[0] + r.gauss(0, n.hand_jitter), self.palm[1] + r.gauss(0, n.hand_jitter)),
                              HAND * r.uniform(0.95, 1.05), grip))
        # Held flags are what perception would infer: a gripping hand on the object.
        if hands and self.world.held:
            for o in objs:
                o.held = o.name == self.world.held and hands[0].grip
        else:
            for o in objs:
                o.held = False
        self.scenes.append(Scene(self.t, objs, hands))
        self.world_frames.append((self.t, {k: list(v) for k, v in self.world.boxes.items()}, tuple(self.palm),
                                  self.grip, self.world.held))
        self.t += 1.0 / hz

    def idle(self, seconds: float, hz: float = HZ) -> None:
        for _ in range(int(seconds * hz)):
            self.frame(hz)

    def _path(self, to, seconds: float, wobble: float = 4.0) -> None:
        start = list(self.palm)
        n = max(2, int(seconds * HZ))
        for i in range(1, n + 1):
            a = i / n
            a = a * a * (3 - 2 * a)
            self.palm = [start[0] + (to[0] - start[0]) * a + self.rng.gauss(0, wobble),
                         start[1] + (to[1] - start[1]) * a + self.rng.gauss(0, wobble)]
            if self.world.held:
                self.world.move_to(self.world.held, self.palm[0], self.palm[1])
            self.frame()

    # -- primitives ----------------------------------------------------------
    def reach(self, name):
        self._path(self.world.centre(name), self.rng.uniform(0.6, 1.0))

    def grab(self, name):
        self.reach(name)
        self.grip = True
        self.world.held = name
        self.idle(0.3)

    def release(self):
        self.grip = False
        self.world.held = None
        self.idle(0.3)

    def put_back(self, name):
        hx, hy = ((self.world.home[name][0] + self.world.home[name][2]) / 2,
                  (self.world.home[name][1] + self.world.home[name][3]) / 2)
        self._path((hx, hy), 0.8)
        self.release()
        self._path((W * 0.5, H * 0.95), 0.6)

    def place(self, a, b):
        self.grab(a)
        bb = self.world.boxes[b]
        ah = self.world.boxes[a][3] - self.world.boxes[a][1]
        self._path(((bb[0] + bb[2]) / 2, bb[1] + 0.55 * (bb[3] - bb[1]) - ah / 2 + 10), 1.0)
        self.release()
        self.world.home[a] = list(self.world.boxes[a])
        self._path((W * 0.5, H * 0.95), 0.6)
        self.idle(1.6)

    def pour(self, a, b, hold=2.6):
        self.grab(a)
        bb = self.world.boxes[b]
        ah = self.world.boxes[a][3] - self.world.boxes[a][1]
        self._path(((bb[0] + bb[2]) / 2 + 20, bb[1] - ah / 2 - 15), 0.9)
        for i in range(int(hold * HZ)):  # gentle tilt wobble while pouring
            self.palm[0] += math.sin(i / 3) * 1.5
            self.world.move_to(a, self.palm[0], self.palm[1])
            self.frame()
        self.put_back(a)

    def transfer(self, a, b):
        self.reach(a)
        self.grip = True
        self.idle(0.8)
        bb = self.world.boxes[b]
        self._path(((bb[0] + bb[2]) / 2, bb[1] - 25), 0.8)
        self.idle(1.4)
        self.grip = False
        self._path((W * 0.5, H * 0.95), 0.6)

    def saw(self, tool, b, seconds=3.6):
        self.grab(tool)
        cx, cy = self.world.centre(b)
        self._path((cx, cy), 0.6)
        amp, f = 0.6 * HAND, self.rng.uniform(1.3, 2.0)
        for i in range(int(seconds * HZ)):
            self.palm = [cx + amp * math.sin(2 * math.pi * f * i / HZ) + self.rng.gauss(0, 3), cy + self.rng.gauss(0, 3)]
            self.world.move_to(tool, *self.palm)
            self.frame()
        self.put_back(tool)

    def stir(self, b, seconds=4.5):
        cx, cy = self.world.centre(b)
        self.grip = True
        r, f = 0.5 * HAND, self.rng.uniform(0.7, 1.1)
        for i in range(int(seconds * HZ)):
            a = 2 * math.pi * f * i / HZ
            self.palm = [cx + r * math.cos(a) + self.rng.gauss(0, 3), cy - 20 + 0.5 * r * math.sin(a) + self.rng.gauss(0, 3)]
            self.frame()
        self.grip = False
        self._path((W * 0.5, H * 0.95), 0.6)

    def do(self, s: Step, wait_scale: float = 1.0) -> None:
        a = s.action
        start = self.t
        if a == "place":
            self.place(s.uses[0], s.target)
        elif a == "pour":
            self.pour(s.uses[0], s.target)
        elif a == "transfer":
            self.transfer(s.uses[0], s.target)
        elif a == "saw":
            self.saw(s.uses[0], s.target)
        elif a == "stir":
            self.stir(s.target)
        elif a == "wait":
            # Waiting is boring: sample at 2 Hz.
            secs = s.done_when.get("timer", 30)
            if wait_scale > 1 and s.max_s:
                secs = s.max_s * wait_scale
            self.idle(secs + 2, hz=2)
        self.truth[s.id] = (start, self.t)
        self.idle(0.8)


def perform(recipe: Recipe, plan: Plan, seed: int = 0, noise: Noise | None = None) -> Run:
    """Cook ``recipe`` in recipe order, with ``plan``'s mistake planted."""
    rng = random.Random(seed + 7)
    order = list(recipe.steps)
    expect: list[tuple[str, str]] = []
    cook = Cook(recipe, seed, noise, absent=plan.obj if plan.kind == "missing" else None)
    cook.idle(1.0)
    if plan.kind == "order":
        s = recipe.step(plan.step)
        i, j = order.index(s), min(order.index(recipe.step(r)) for r in s.requires)
        order.insert(j, order.pop(i))
        expect.append(("order", s.id))
    elif plan.kind == "skip":
        order = [s for s in order if s.id != plan.step]
        expect.append(("order|skipped", plan.step))
    elif plan.kind == "missing":
        expect.append(("missing", plan.obj))
    elif plan.kind == "overdue":
        expect.append(("overdue", plan.step))
    early_at = 0 if plan.kind == "early" else None   # at the start, when only first steps are possible
    if plan.kind == "early":
        expect.append(("early", plan.obj))
    for k, s in enumerate(order):
        if plan.kind == "missing" and plan.obj in s.uses + [s.target]:
            cook.idle(7.0)        # looks around for it, then carries on without
            continue
        if early_at == k:
            cook.grab(plan.obj)
            cook.idle(2.0)
            cook.put_back(plan.obj)
        scale = 1.3 if (plan.kind == "overdue" and s.id == plan.step) else 1.0   # x max_s
        cook.do(s, scale)
    cook.idle(2.0)
    return Run(cook.scenes, cook.world_frames, cook.truth, plan, expect)


def plans_for(recipe: Recipe, rng: random.Random) -> list[Plan]:
    """Every kind of mistake this recipe allows, one plan each."""
    ids = {s.id for s in recipe.steps}
    out = [Plan("none")]
    can_order = [s for s in recipe.steps if s.requires and "timer" not in s.done_when
                 and all("timer" not in recipe.step(r).done_when or True for r in s.requires)]
    if can_order:
        out.append(Plan("order", rng.choice(can_order).id))
    can_skip = [s for s in recipe.steps[:-1] if "timer" not in s.done_when and any(s.id in x.requires for x in recipe.steps)]
    if can_skip:
        out.append(Plan("skip", rng.choice(can_skip).id))
    first = {o for x in recipe.steps if not x.requires for o in x.uses + ([x.target] if x.target else [])}
    later = [(s, o) for s in recipe.steps if s.requires for o in s.uses if o not in first]
    if later:
        s, o = rng.choice(later)
        out.append(Plan("early", s.id, o))
    used = sorted({o for s in recipe.steps for o in s.uses + ([s.target] if s.target else [])})
    out.append(Plan("missing", None, rng.choice(used)))
    timed = [s for s in recipe.steps if s.max_s]
    if timed:
        out.append(Plan("overdue", rng.choice(timed).id))
    assert all(p.step is None or p.step in ids for p in out)
    return out
