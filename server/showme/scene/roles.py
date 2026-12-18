"""Bind tracked objects to the recipe's roles.

The detector's names are noisy: in the benchmark it boxes 87% of kettles but
calls many of them a jug, a cup or a teapot. The step tracker reasons about
*roles* (the pan, the jug, the cups), so a wrong name on one frame is a wrong
fact. Three kinds of evidence decide which tracked thing plays which role:

1. **Votes over time.** Each track keeps a decayed, score-weighted vote per
   name (``Track.vote``, in ``objects.py``) and survives name flips; one
   misreading no longer makes a new object.
2. **Exclusivity.** A recipe has one pan and one jug (``"count"`` in the
   recipe, default 1). Roles are handed out best-evidence first, so a jug
   misread as "pan" now and then loses "pan" to the real pan, and falls back
   to its next-best role. A track that wins no role is left out of the scene
   rather than shown as a duplicate.
3. **Where things are.** A recipe object can say where it is usually found
   (``"found_on": "stove"``): a thing resting on the stove, not held, collects
   votes for "pan" at each detection. "Whatever is sitting on the stove is the
   pan", which holds even when the detector calls it a jug most of the time.

Hysteresis: the role a track holds counts extra (``keep``), so roles do not
swap back and forth between two look-alikes. A track the detector has not
confirmed for over a second counts half: when a fast carry outruns optical
flow, the object is found again as a new track and the old box is a ghost.
"""
from __future__ import annotations

from ..cooking.engine import Recipe
from ..cooking.observe import Obj, is_on
from .objects import ObjectTracker, Track


class RoleBinder:
    def __init__(self, recipe: Recipe, tracker: ObjectTracker, keep: float = 0.15, min_share: float = 0.3,
                 context: float = 0.5):
        self.recipe, self.tracker = recipe, tracker
        self.count = {oid: int(o.get("count", 1)) for oid, o in recipe.objects.items()}
        self.found_on = {oid: o["found_on"] for oid, o in recipe.objects.items() if o.get("found_on")}
        self.keep, self.min_share, self.context = keep, min_share, context
        self.bound: dict[int, str] = {}   # track id -> role

    def observe(self, held: set[int] = frozenset()) -> None:
        """After each detection: add context votes (things resting where a
        role is usually found). ``held``: ids of tracks a hand holds now."""
        if not self.found_on:
            return
        hosts = {role: [tr for tr in self.tracker.tracks if self.bound.get(tr.id) == role]
                 for role in set(self.found_on.values())}
        for role, host_role in self.found_on.items():
            for host in hosts.get(host_role, []):
                h = Obj(host.id, host_role, host.box)
                for tr in self.tracker.tracks:
                    if tr is host or tr.id in held or self.bound.get(tr.id) == host_role:
                        continue
                    if is_on(Obj(tr.id, tr.name, tr.box), h):
                        tr.vote(role, self.context)

    def _score(self, tr: Track, role: str, now: float) -> float:
        total = sum(tr.votes.values())
        conf = total / (total + 1.0)   # a track seen once is less sure than one seen twenty times
        fresh = 1.0 if now - tr.last_seen <= 1.0 else 0.5   # a box the detector stopped confirming may be a ghost
        return tr.share(role) * conf * fresh + (self.keep if self.bound.get(tr.id) == role else 0.0)

    def assign(self, tracks: list[Track] | None = None) -> dict[int, str]:
        tracks = self.tracker.tracks if tracks is None else tracks
        now = max((tr.last_seen for tr in self.tracker.tracks), default=0.0)
        cands = sorted(((self._score(tr, r, now), tr.id, r) for tr in tracks for r in tr.votes
                        if r in self.count and (tr.share(r) >= self.min_share or self.bound.get(tr.id) == r)),
                       reverse=True)
        left = dict(self.count)
        out: dict[int, str] = {}
        for _, tid, r in cands:
            if tid in out or left[r] <= 0:
                continue
            out[tid] = r
            left[r] -= 1
        self.bound = out
        return out

    def apply(self, objs: list[Obj]) -> list[Obj]:
        """The tracker's objects, named by role; tracks without a role dropped."""
        shown = {o.track for o in objs}
        roles = self.assign([tr for tr in self.tracker.tracks if tr.id in shown])
        res = []
        for o in objs:
            if o.track in roles:
                o.name = roles[o.track]
                res.append(o)
        return res
