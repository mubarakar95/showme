"""Recipe step graph and the tracker that follows a cook through it.

A recipe (``recipes/*.json``) lists objects and steps. Each step says what
to do (``action``: place, pour, transfer, saw, stir, wait), which objects
it uses, which steps must come first (``requires``, so steps can run in
parallel: chop the ginger while the water heats), and when it is done
(``done_when``), written in the facts of ``observe.py``:

  {"on": [a, b], "for": s}          a rests on b for s seconds
  {"over": [a, b], "for": s}        a held above b (pouring, tipping in)
  {"transfer": [a, b]}              a hand goes from a to just over b
  {"motion": "stir"|"saw", "near": b, "holding": a?, "for": s}
  {"timer": s}                      s seconds after the step became possible

The tracker marks steps done as their condition is seen, and raises
mistakes a cook would want to hear about at once:

  order    a step done before one it depends on (milk before the boil)
  early    picking up something only a later step needs
  missing  something the current step needs is not in view
  overdue  a timed step running much too long (boiling over)
  skipped  the recipe finished with a step never done
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from .observe import History, Obj, Scene, hand_near, is_on, is_over, saw_strokes, stir_turns

RECIPES = Path(__file__).resolve().parents[3] / "recipes"


@dataclass
class Step:
    id: str
    say: str
    action: str
    uses: list[str]
    target: str | None
    requires: list[str]
    done_when: dict
    max_s: float | None = None


@dataclass
class Recipe:
    id: str
    name: str
    objects: dict[str, dict]
    steps: list[Step]

    def step(self, sid: str) -> Step:
        return next(s for s in self.steps if s.id == sid)

    def say(self, obj: str) -> str:
        return self.objects.get(obj, {}).get("say", f"the {obj}")

    def fixed(self) -> set[str]:
        """Objects that are never picked up (``"fixed": true``: the stove)."""
        return {oid for oid, o in self.objects.items() if o.get("fixed")}

    def prompts(self) -> list[tuple[str, str]]:
        """(detector prompt, object id) pairs."""
        return [(p, oid) for oid, o in self.objects.items() for p in o.get("prompts", [oid])]


def load_recipe(name_or_path: str | Path) -> Recipe:
    p = Path(name_or_path)
    if not p.exists():
        p = RECIPES / f"{name_or_path}.json"
    d = json.loads(p.read_text())
    steps = [Step(s["id"], s["say"], s["action"], s.get("uses", []), s.get("target"),
                  s.get("requires", []), s["done_when"], s.get("max_s")) for s in d["steps"]]
    ids = {s.id for s in steps}
    for s in steps:
        bad = [r for r in s.requires if r not in ids]
        if bad:
            raise ValueError(f"step {s.id} requires unknown {bad}")
        for o in s.uses + ([s.target] if s.target else []):
            if o not in d["objects"]:
                raise ValueError(f"step {s.id} uses unknown object {o!r}")
    return Recipe(d["id"], d["name"], d["objects"], steps)


@dataclass
class Event:
    t: float
    kind: str          # done | order | early | missing | overdue | skipped
    step: str
    text: str
    objects: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"t": round(self.t, 2), "kind": self.kind, "step": self.step, "text": self.text, "objects": self.objects}


MISTAKES = {"order", "early", "overdue", "skipped"}


def _pairs(scene: Scene, a: str, b: str):
    return ((x, y) for x in scene.named(a) for y in scene.named(b) if x.track != y.track)


def _fact(test, a: str, b: str, need_hand: bool = False, with_hands: bool = False):
    """A per-scene fact that is None (unknown) when a, b or the hand are not seen."""
    def f(s: Scene):
        if not s.named(a) or not s.named(b) or (need_hand and not s.hands):
            return None
        if with_hands:
            return any(test(x, y, s.hands) for x, y in _pairs(s, a, b))
        return any(test(x, y) for x, y in _pairs(s, a, b))
    return f


def satisfied(cond: dict, hist: History, ready_since: float | None) -> bool:
    if "timer" in cond:
        return ready_since is not None and hist.now - ready_since >= cond["timer"]
    secs = cond.get("for", 1.0)
    if "on" in cond:
        a, b = cond["on"]
        return hist.held_for(_fact(is_on, a, b), secs)
    if "over" in cond:
        a, b = cond["over"]
        return hist.held_for(_fact(is_over, a, b, need_hand=True, with_hands=True), secs)
    if "transfer" in cond:
        return _transfer(hist, *cond["transfer"])
    if "motion" in cond:
        near = cond["near"]

        def at(s: Scene, h) -> bool:
            return any(hand_near(h, o, 0.15) for o in s.named(near))

        if cond.get("holding"):
            held = cond["holding"]
            if not hist.held_for(lambda s: any(o.held for o in s.named(held)) if s.named(held) and s.hands else None,
                                 secs, share=0.5):
                return False
        pts, size = hist.hand_path(secs, at)
        w = hist.window(secs)
        if len(pts) < max(6, 0.5 * len(w)):
            return False
        if cond["motion"] == "stir":
            return abs(stir_turns(pts, size)) >= 1.5
        if cond["motion"] == "saw":
            return saw_strokes(pts, size) >= 3
    raise ValueError(f"unknown condition {cond}")


def _transfer(hist: History, a: str, b: str, window: float = 8.0, dwell: float = 0.6) -> bool:
    """A hand was at a, then dwelt over b (the last frames), without picking
    up anything else on the way: holding the cheese over the plate after
    using the board is not moving the tomato from the board. Holding what
    lay on a (the tomato on the board) is the transfer itself."""
    scenes = hist.window(window)
    # The last time a hand stayed at a (passing over it on the way is not taking from it).
    left, run_start = None, None
    for i, s in enumerate(scenes):
        if not s.hands or not s.named(a):
            continue          # can't tell: not evidence either way
        if any(hand_near(h, o, 0.1) for h in s.hands for o in s.named(a)):
            run_start = i if run_start is None else run_start
            if s.t - scenes[run_start].t >= 0.4:
                left = i
        else:
            run_start = None
    if left is None:
        return False
    after = scenes[left + 1:]
    # what lay on a is what is being moved (slices taken off the board): holding it is fine
    src = scenes[left]
    allowed = {a, b} | {o.name for o in src.objects for x in src.named(a)
                         if o.track != x.track and is_on(Obj(o.track, o.name, o.box), x)}
    if any(o.held and o.name not in allowed for s in after for o in s.objects):
        return False
    over = [s for s in after if any(_hand_over(h, o) for h in s.hands for o in s.named(b))]
    return len(over) >= 3 and over[-1] is scenes[-1] and over[-1].t - over[0].t >= dwell


def _hand_over(h, o) -> bool:
    x0, y0, x1, y1 = o.box
    w, hgt = x1 - x0, y1 - y0
    return x0 - 0.1 * w <= h.palm[0] <= x1 + 0.1 * w and y0 - 1.2 * hgt <= h.palm[1] <= y0 + 0.5 * hgt


class StepTracker:
    def __init__(self, recipe: Recipe):
        self.recipe = recipe
        self.done: dict[str, float] = {}
        self.ready_since: dict[str, float] = {}
        self.events: list[Event] = []
        self._said: set[tuple] = set()
        self._held_since: dict[str, tuple[float, bool]] = {}   # name -> (hold start, legitimate then)
        self._last_held: dict[str, float] = {}
        self._last_seen: dict[str, float] = {}
        self._started: float | None = None

    # -- state ---------------------------------------------------------
    def is_ready(self, s: Step) -> bool:
        return s.id not in self.done and all(r in self.done for r in s.requires)

    def ready(self) -> list[Step]:
        return [s for s in self.recipe.steps if self.is_ready(s)]

    def current(self) -> Step | None:
        r = self.ready()
        return r[0] if r else None

    @property
    def finished(self) -> bool:
        return len(self.done) == len(self.recipe.steps)

    def status(self) -> list[dict]:
        out = []
        for s in self.recipe.steps:
            st = "done" if s.id in self.done else ("ready" if self.is_ready(s) else "locked")
            out.append({"id": s.id, "say": s.say, "status": st})
        return out

    # -- update ----------------------------------------------------------
    def _emit(self, t, kind, step, text, objects=(), key=None) -> Event | None:
        key = key or (kind, step)
        if key in self._said:
            return None
        self._said.add(key)
        e = Event(t, kind, step, text, list(objects))
        self.events.append(e)
        return e

    def update(self, hist: History) -> list[Event]:
        now = hist.now
        scene = hist.scenes[-1]
        if self._started is None:
            self._started = now
        new: list[Event] = []
        for o in scene.objects:
            self._last_seen[o.name] = now
        for s in self.ready():
            self.ready_since.setdefault(s.id, now)

        # Steps completed (in order, or out of order = mistake).
        for s in self.recipe.steps:
            if s.id in self.done:
                continue
            ready = self.is_ready(s)
            if "timer" in s.done_when and not ready:
                continue
            if not satisfied(s.done_when, hist, self.ready_since.get(s.id)):
                continue
            self.done[s.id] = now
            new.append(Event(now, "done", s.id, s.say))
            self.events.append(new[-1])
            if not ready:
                missing = next(self.recipe.step(r) for r in s.requires if r not in self.done)
                e = self._emit(now, "order", s.id, f"That was early: first, {missing.say[0].lower()}{missing.say[1:]}",
                               s.uses + ([s.target] if s.target else []))
                if e:
                    new.append(e)
        for s in self.ready():
            self.ready_since.setdefault(s.id, now)

        # Picking up something only a later step needs. Judged when the hold
        # starts: still holding the knife after the slicing step is fine.
        ready_uses = {o for s in self.ready() for o in s.uses + ([s.target] if s.target else [])}
        recent = {o for sid, t in self.done.items() if now - t < 10.0 for o in self.recipe.step(sid).uses}
        later_uses = {o: s for s in reversed(self.recipe.steps) if s.id not in self.done and not self.is_ready(s) for o in s.uses}
        for o in scene.objects:
            if not o.held:
                continue
            if o.name not in self._held_since or now - self._last_held.get(o.name, -1e9) > 1.5:
                self._held_since[o.name] = (now, o.name in ready_uses or o.name in recent)
            self._last_held[o.name] = now
            since, legit = self._held_since[o.name]
            if not legit and now - since >= 1.0 and o.name not in ready_uses and o.name in later_uses:
                e = self._emit(now, "early", later_uses[o.name].id,
                               f"Not {self.recipe.say(o.name)} yet.", [o.name], key=("early", o.name, len(self.done)))
                if e:
                    new.append(e)

        # The current step needs something that is not in view.
        cur = self.current()
        if cur and now - self.ready_since.get(cur.id, now) >= 5.0:
            for name in cur.uses + ([cur.target] if cur.target else []):
                if now - self._last_seen.get(name, -1e9) > 5.0:
                    e = self._emit(now, "missing", cur.id, f"I can't see {self.recipe.say(name)}. Bring it into view.",
                                   [name], key=("missing", cur.id, name))
                    if e:
                        new.append(e)

        # Timed steps running far too long: the timer has gone, but the cook
        # has not moved on (the milk is boiling over).
        for s in self.recipe.steps:
            if not s.max_s or s.id not in self.ready_since:
                continue
            nxt = [x for x in self.recipe.steps if s.id in x.requires]
            if s.id in self.done and all(x.id in self.done for x in nxt):
                continue
            if now - self.ready_since[s.id] > s.max_s:
                n = nxt[0] if nxt else None
                mins = (now - self.ready_since[s.id]) / 60
                text = f"That's been {mins:.0f} minutes." + (f" Time to: {n.say[0].lower()}{n.say[1:]}" if n else "")
                e = self._emit(now, "overdue", s.id, text, [s.target] if s.target else [])
                if e:
                    new.append(e)

        if self.recipe.steps[-1].id in self.done and not self.finished:
            left = [s for s in self.recipe.steps if s.id not in self.done]
            e = self._emit(now, "skipped", left[0].id, f"Did you skip: {left[0].say[0].lower()}{left[0].say[1:]}")
            if e:
                new.append(e)
        return new
