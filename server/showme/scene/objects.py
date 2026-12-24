"""Kitchen objects: open-vocabulary detection plus tracking between detections.

Detection uses YOLOE (Ultralytics), prompted with the recipe's object
names. Its text encoder is large (~570 MB), so prompts are embedded once
per recipe (``tools/embed_prompts.py``) and the embeddings are cached in
``recipes/cache/``; at run time only the 28 MB detector is loaded.

With ``models/kitchen-yoloe-11s.pt`` present (``tools/train_kitchen.py``),
objects it was tuned on (knife, board, kettle, pan, cup, ...) are named by
its tuned class branch instead; the recipe's other objects keep their text
prompts. Both branches share one backbone pass.

Detection runs about once a second (~150 ms on CPU). In between, the
``ObjectTracker`` moves each box with the optical flow of the points inside
it, so overlays stay on the pan while it moves.
"""
from __future__ import annotations

import warnings
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np

from ..cooking.engine import Recipe
from ..cooking.observe import Obj

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DETECTOR = ROOT / "models" / "yoloe-11s-seg.pt"
KITCHEN_DETECTOR = ROOT / "models" / "kitchen-yoloe-11s.pt"
EGO_DETECTOR = ROOT / "models" / "ego-yoloe-11m.pt"      # class head for head-camera frames (YOLOE-11m features)
# Per-class thresholds for this (fourth) head (ObjectDetector(class_conf=...)), chosen one class at a time on the
# validation frames (docs/EGO_DETECTOR.md): it names these correctly at scores below the general threshold of 0.15.
# Earlier heads: the first (commit 0b9a4a2) needs none, the second (3ac898e) and the third (529b830) oil=0.1.
EGO_CLASS_CONF: dict[str, float] = {"board": 0.10, "knife": 0.05, "oil": 0.10, "plate": 0.05, "tomato": 0.07}
CACHE = ROOT / "recipes" / "cache"


@dataclass
class Detection:
    name: str
    box: tuple[float, float, float, float]
    score: float


def iou(a, b) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / u if u > 0 else 0.0


def merge_same(dets: list[Detection], thr: float = 0.6) -> list[Detection]:
    """Several prompts for one object ("cup", "mug") can fire on the same thing."""
    out: list[Detection] = []
    for d in sorted(dets, key=lambda d: -d.score):
        if all(not (o.name == d.name and iou(o.box, d.box) > thr) for o in out):
            out.append(d)
    return out


class ObjectDetector:
    def __init__(self, recipe: Recipe, weights: str | Path = DEFAULT_DETECTOR, conf: float = 0.2, imgsz: int = 640,
                 kitchen: str | Path | None = KITCHEN_DETECTOR, decoys: bool = False, by_id: bool = False,
                 union: bool | Iterable[str] = False, class_conf: dict[str, float] | None = None):
        import torch
        from ultralytics import YOLOE
        self.pairs = recipe.prompts()
        self.model = YOLOE(str(weights))
        stem = Path(weights).stem   # embeddings depend on the detector (its text projection)
        cache = CACHE / (f"{recipe.id}.pt" if Path(weights) == DEFAULT_DETECTOR else f"{recipe.id}-{stem}.pt")
        if cache.exists():
            pe = torch.load(cache)
        else:
            import os
            here = os.getcwd()
            os.chdir(Path(weights).resolve().parent)   # the text encoder is looked up next to the weights
            try:
                pe = self.model.get_text_pe([p for p, _ in self.pairs])
            finally:
                os.chdir(here)
            CACHE.mkdir(parents=True, exist_ok=True)
            torch.save(pe, cache)
        self.model.set_classes([p for p, _ in self.pairs], pe)
        self.conf, self.imgsz = conf, imgsz
        self.class_conf = dict(class_conf or {})   # per-name thresholds, for a head whose scores are shifted
        self.tuned: list[str] = []
        if kitchen is not None and Path(kitchen).exists():
            try:
                self.tuned = merge_tuned(self.model, self.pairs, recipe, kitchen, decoys, by_id, union)
            except ValueError as e:
                warnings.warn(f"{e}; using text prompts only", stacklevel=2)
            taken = {n for n in self.tuned if n in recipe.objects and not keeps_prompt(union, n)}
            self.pairs = [(p, oid) for p, oid in self.pairs if oid not in taken] + [(o, o) for o in self.tuned]

    def detect(self, frame_bgr: np.ndarray) -> list[Detection]:
        low = min([self.conf, *self.class_conf.values()])
        r = self.model.predict(frame_bgr, conf=low, imgsz=self.imgsz, verbose=False)[0]
        dets = [Detection(self.pairs[int(c)][1], tuple(float(v) for v in b), float(s))
                for b, c, s in zip(r.boxes.xyxy.tolist(), r.boxes.cls.tolist(), r.boxes.conf.tolist())]
        return merge_same([d for d in dets if d.score >= self.class_conf.get(d.name, self.conf)])


def _two_branch(base, tuned, keep: list[int], take: list[int]):
    import torch

    class TwoBranch(torch.nn.Module):
        """Class branch = rows ``keep`` of the base branch (text prompts) and
        rows ``take`` of the tuned branch, side by side."""

        def __init__(self):
            super().__init__()
            self.base, self.tuned = base, tuned
            self.register_buffer("keep", torch.tensor(keep, dtype=torch.long), persistent=False)
            self.register_buffer("take", torch.tensor(take, dtype=torch.long), persistent=False)

        def forward(self, x):
            return torch.cat([self.base(x).index_select(1, self.keep), self.tuned(x).index_select(1, self.take)], 1)

    return TwoBranch()


def keeps_prompt(union, oid: str) -> bool:
    """Whether an object named by the tuned head keeps its text-prompt rows as well."""
    return union is True or (not isinstance(union, bool) and oid in union)


def merge_tuned(model, pairs: list[tuple[str, str]], recipe: Recipe, kitchen: str | Path,
                decoys: bool = False, by_id: bool = False, union: bool | Iterable[str] = False) -> list[str]:
    """Name the recipe objects the kitchen model was tuned on with its class
    branch, and the rest with the base branch and their text prompts.

    The kitchen model keeps the base detector's backbone, neck and box branch
    (frozen in training), so only the class branches differ: both run on the
    same features and their outputs are concatenated, one forward pass in
    all. Returns the objects now named by tuned rows (class order: remaining
    prompts, then those).

    With ``decoys`` the tuned classes no recipe object uses (a spoon, a bowl)
    are kept too, under their own names. No role binds to them, so they only
    compete: a spoon scored as "spoon" is no longer the best match for
    "cheese".

    Recipe objects are matched to tuned classes through their ``kitchen`` name
    (default: their id). A head trained on role names (the egocentric head,
    tools/make_ego_set.py) is matched ``by_id``: the ``kitchen`` overrides,
    which belong to the kitchen head, are ignored.

    With ``union`` the text-prompt rows are kept as well: an object can then be
    found by either branch (both name the same role), and the decoys still
    compete with the prompts for things like spoons. ``union`` can also be a set
    of object ids: only those keep their prompt rows (for objects the text
    prompts find better than the tuned head)."""
    import torch
    from ultralytics import YOLOE
    tuned = YOLOE(str(kitchen)).model
    names = {n: i for i, n in tuned.names.items()}
    key = (lambda oid, o: oid) if by_id else (lambda oid, o: o.get("kitchen", oid))
    take = [(oid, names[key(oid, o)]) for oid, o in recipe.objects.items() if key(oid, o) in names]
    if not take:
        return []
    if decoys:
        used = {i for _, i in take}
        take += [(n, i) for i, n in sorted(tuned.names.items()) if i not in used and n not in recipe.objects]
    net = model.model
    head, thead = net.model[-1], tuned.model[-1]
    if not thead.is_fused:
        raise ValueError(f"{kitchen} has no fixed classes")
    base_sd, tuned_sd = net.state_dict(), tuned.state_dict()
    for k, v in base_sd.items():   # everything outside the class branch must be shared
        if ".cv3." in k or ".cv4." in k or "reprta" in k or "savpe" in k or k not in tuned_sd:
            continue
        if v.shape != tuned_sd[k].shape or not torch.allclose(v.float(), tuned_sd[k].float(), atol=1e-5):
            raise ValueError(f"{kitchen} does not share the base detector's features ({k})")
    head.fuse(net.pe)
    taken = {o for o, _ in take if not keeps_prompt(union, o)}
    keep = [j for j, (_, oid) in enumerate(pairs) if oid not in taken]
    idx = [i for _, i in take]
    for attr in ("cv3", "one2one_cv3"):
        mine, theirs = getattr(head, attr, None), getattr(thead, attr, None)
        if mine is None or theirs is None:
            continue
        for s in range(len(mine)):
            mine[s] = _two_branch(mine[s], theirs[s], keep, idx)
    head.nc = len(keep) + len(take)
    head.no = head.nc + head.reg_max * 4
    net.pe = net.pe.new_zeros(1, head.nc, net.pe.shape[-1])   # fused: only its size (the class count) is read
    net.names = {i: n for i, n in enumerate([pairs[j][0] for j in keep] + [o for o, _ in take])}
    return [o for o, _ in take]


@dataclass
class Track:
    id: int
    name: str
    box: tuple[float, float, float, float]
    score: float
    hits: int = 1
    last_seen: float = 0.0
    votes: dict[str, float] = field(default_factory=dict)   # name -> decayed sum of detection scores

    def vote(self, name: str, weight: float, decay: float = 1.0) -> None:
        for k in self.votes:
            self.votes[k] *= decay
        self.votes[name] = self.votes.get(name, 0.0) + weight
        self.name = max(self.votes, key=self.votes.get)

    def share(self, name: str) -> float:
        total = sum(self.votes.values())
        return self.votes.get(name, 0.0) / total if total > 0 else 0.0


class ObjectTracker:
    """Keeps object identities across detections; moves boxes with optical
    flow between them; forgets an object not re-detected for ``forget`` s.

    The detector's name for one object can change from one detection to the
    next (a kettle read as "jug", then "kettle"). With ``vote=True`` a
    detection that lands squarely on a track (IoU >= ``cross_iou``) under
    another name still updates that track, and the track's name is the one
    with the most (decayed, score-weighted) votes. A track left unmatched while
    a box of its name turns up elsewhere is re-identified there (the object
    moved faster than optical flow follows). With ``vote=False`` each name is
    tracked separately, as before."""

    def __init__(self, forget: float = 3.0, confirm_hits: int = 2, vote: bool = True,
                 cross_iou: float = 0.5, decay: float = 0.95, reid_score: float = 0.35):
        self.tracks: list[Track] = []
        self.forget, self.confirm = forget, confirm_hits
        self.vote, self.cross_iou, self.decay, self.reid_score = vote, cross_iou, decay, reid_score
        self._next = 1
        self._prev: np.ndarray | None = None

    def flow(self, gray: np.ndarray, hands: list | None = None, held: set[int] = frozenset()) -> None:
        """Move boxes by the optical flow of the points inside them. Points on
        a hand (``hands``: last known, with ``palm`` and ``size``) are left out
        unless the object is held: a hand reaching past or into a jar would
        drag the jar's box with it."""
        prev, self._prev = self._prev, gray
        if prev is None or prev.shape != gray.shape:
            return
        for t in self.tracks:
            x0, y0, x1, y1 = (int(round(v)) for v in t.box)
            x0, y0 = max(0, x0), max(0, y0)
            x1, y1 = min(gray.shape[1], x1), min(gray.shape[0], y1)
            if x1 - x0 < 8 or y1 - y0 < 8:
                continue
            pts = cv2.goodFeaturesToTrack(prev[y0:y1, x0:x1], 30, 0.01, 4)
            if pts is None or len(pts) < 4:
                continue
            pts = pts.reshape(-1, 2) + [x0, y0]
            if hands and t.id not in held:
                keep = np.ones(len(pts), bool)
                for h in hands:
                    keep &= np.hypot(pts[:, 0] - h.palm[0], pts[:, 1] - h.palm[1]) > 1.2 * h.size
                pts = pts[keep]
                if len(pts) < 4:
                    continue
            nxt, st, _ = cv2.calcOpticalFlowPyrLK(prev, gray, pts.astype(np.float32).reshape(-1, 1, 2), None,
                                                  winSize=(15, 15), maxLevel=2)
            ok = st.reshape(-1) == 1
            if ok.sum() < 4:
                continue
            d = np.median(nxt.reshape(-1, 2)[ok] - pts[ok], axis=0)
            t.box = (t.box[0] + d[0], t.box[1] + d[1], t.box[2] + d[0], t.box[3] + d[1])

    def snapshot(self) -> dict[int, tuple]:
        """Boxes now, to hand to ``update`` with detections of this frame."""
        return {tr.id: tr.box for tr in self.tracks}

    def update(self, dets: list[Detection], t: float, snapshot: dict[int, tuple] | None = None) -> None:
        """Detections of the frame ``snapshot`` was taken on. Detection takes
        a while; matched boxes are moved on by the flow since that frame."""
        snap = snapshot or {}
        then = {tr.id: snap.get(tr.id, tr.box) for tr in self.tracks}
        unmatched = list(range(len(dets)))
        # same-name matches first (a pan on the stove overlaps the stove's box),
        # then a different name only where the boxes nearly coincide
        pairs = sorted(((tr.name == d.name, iou(then[tr.id], d.box), i, j) for i, tr in enumerate(self.tracks)
                        for j, d in enumerate(dets) if self.vote or tr.name == d.name), reverse=True)
        used_t: set[int] = set()
        for same, v, i, j in pairs:
            if v < (0.2 if same else self.cross_iou) or i in used_t or j not in unmatched:
                continue
            tr, d = self.tracks[i], dets[j]
            moved = [a - b for a, b in zip(tr.box, then[tr.id])]
            tr.box = tuple(a + m for a, m in zip(d.box, moved))
            tr.score, tr.hits, tr.last_seen = d.score, tr.hits + 1, t
            tr.vote(d.name, d.score, self.decay)
            used_t.add(i)
            unmatched.remove(j)
        # re-identify: a track no box matched and a box of its name elsewhere are
        # one object that moved faster than optical flow could follow (a jug
        # lifted to pour); the track jumps there and keeps its votes
        if self.vote:
            for j in sorted(unmatched, key=lambda j: -dets[j].score):
                d = dets[j]
                if d.score < self.reid_score:
                    continue
                lost = [i for i, tr in enumerate(self.tracks) if i not in used_t and tr.name == d.name]
                if not lost:
                    continue
                dc = ((d.box[0] + d.box[2]) / 2, (d.box[1] + d.box[3]) / 2)
                i = min(lost, key=lambda i: (lambda b: ((b[0] + b[2]) / 2 - dc[0]) ** 2 + ((b[1] + b[3]) / 2 - dc[1]) ** 2)(self.tracks[i].box))
                tr = self.tracks[i]
                tr.box, tr.score, tr.hits, tr.last_seen = d.box, d.score, tr.hits + 1, t
                tr.vote(d.name, d.score, self.decay)
                used_t.add(i)
                unmatched.remove(j)
        for j in unmatched:
            d = dets[j]
            self.tracks.append(Track(self._next, d.name, d.box, d.score, 1, t, {d.name: d.score}))
            self._next += 1
        self.tracks = [tr for tr in self.tracks if t - tr.last_seen <= self.forget]

    def objects(self) -> list[Obj]:
        return [Obj(tr.id, tr.name, tr.box, tr.score) for tr in self.tracks
                if tr.hits >= self.confirm or tr.score >= 0.5]
