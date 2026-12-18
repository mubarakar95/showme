"""Kitchen objects: open-vocabulary detection plus tracking between detections.

Detection uses YOLOE (Ultralytics), prompted with the recipe's object
names. Its text encoder is large (~570 MB), so prompts are embedded once
per recipe (``tools/embed_prompts.py``) and the embeddings are cached in
``recipes/cache/``; at run time only the 28 MB detector is loaded.

Detection runs about once a second (~150 ms on CPU). In between, the
``ObjectTracker`` moves each box with the optical flow of the points inside
it, so overlays stay on the pan while it moves.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from ..cooking.engine import Recipe
from ..cooking.observe import Obj

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DETECTOR = ROOT / "models" / "yoloe-11s-seg.pt"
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
    def __init__(self, recipe: Recipe, weights: str | Path = DEFAULT_DETECTOR, conf: float = 0.2, imgsz: int = 640):
        import torch
        from ultralytics import YOLOE
        self.pairs = recipe.prompts()
        self.model = YOLOE(str(weights))
        cache = CACHE / f"{recipe.id}.pt"
        if cache.exists():
            pe = torch.load(cache)
        else:
            pe = self.model.get_text_pe([p for p, _ in self.pairs])   # needs the text encoder
            CACHE.mkdir(parents=True, exist_ok=True)
            torch.save(pe, cache)
        self.model.set_classes([p for p, _ in self.pairs], pe)
        self.conf, self.imgsz = conf, imgsz

    def detect(self, frame_bgr: np.ndarray) -> list[Detection]:
        r = self.model.predict(frame_bgr, conf=self.conf, imgsz=self.imgsz, verbose=False)[0]
        dets = [Detection(self.pairs[int(c)][1], tuple(float(v) for v in b), float(s))
                for b, c, s in zip(r.boxes.xyxy.tolist(), r.boxes.cls.tolist(), r.boxes.conf.tolist())]
        return merge_same(dets)


@dataclass
class Track:
    id: int
    name: str
    box: tuple[float, float, float, float]
    score: float
    hits: int = 1
    last_seen: float = 0.0


class ObjectTracker:
    """Keeps object identities across detections; moves boxes with optical
    flow between them; forgets an object not re-detected for ``forget`` s."""

    def __init__(self, forget: float = 3.0, confirm_hits: int = 2):
        self.tracks: list[Track] = []
        self.forget, self.confirm = forget, confirm_hits
        self._next = 1
        self._prev: np.ndarray | None = None

    def flow(self, gray: np.ndarray) -> None:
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
        pairs = sorted(((iou(then[tr.id], d.box), i, j) for i, tr in enumerate(self.tracks)
                        for j, d in enumerate(dets) if tr.name == d.name), reverse=True)
        used_t: set[int] = set()
        for v, i, j in pairs:
            if v < 0.2 or i in used_t or j not in unmatched:
                continue
            tr, d = self.tracks[i], dets[j]
            moved = [a - b for a, b in zip(tr.box, then[tr.id])]
            tr.box = tuple(a + m for a, m in zip(d.box, moved))
            tr.score, tr.hits, tr.last_seen = d.score, tr.hits + 1, t
            used_t.add(i)
            unmatched.remove(j)
        for j in unmatched:
            d = dets[j]
            self.tracks.append(Track(self._next, d.name, d.box, d.score, 1, t))
            self._next += 1
        self.tracks = [tr for tr in self.tracks if t - tr.last_seen <= self.forget]

    def objects(self) -> list[Obj]:
        return [Obj(tr.id, tr.name, tr.box, tr.score) for tr in self.tracks
                if tr.hits >= self.confirm or tr.score >= 0.5]
