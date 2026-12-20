"""One cooking session: frames in, tracks + overlay out.

Fast loop (every frame): hands, optical-flow update of object boxes, role
binding (scene/roles.py), holds, step tracking and planning. Slow loop
(about once a second, in a thread): open-vocabulary object detection.
"""
from __future__ import annotations

import json
import threading
import time
from typing import Protocol

import cv2
import numpy as np

from ..scene.objects import Detection, ObjectTracker
from ..scene.roles import RoleBinder
from .engine import Recipe, StepTracker
from .observe import Hand, History, Scene, Holds
from .plan import plan

DETECT_EVERY = 0.8   # seconds between detections


class Detector(Protocol):
    def detect(self, frame_bgr: np.ndarray) -> list[Detection]: ...


class Hands(Protocol):
    def detect(self, frame_bgr: np.ndarray, t: float) -> tuple[list[Hand], list[np.ndarray]]: ...


class CookingSession:
    def __init__(self, recipe: Recipe, detector: Detector, hands: Hands | None, clock=time.monotonic,
                 background: bool = True, contact=None):
        self.recipe = recipe
        self.detector, self.hands = detector, hands
        self.clock = clock
        self.background = background
        self.objects = ObjectTracker()
        self.roles = RoleBinder(recipe, self.objects)
        self.tracker = StepTracker(recipe)
        self.history = History()
        self.overlay: dict | None = None
        self.version = 0
        self.timings: dict[str, float] = {}
        self.error: str | None = None
        self._busy = False
        self._last_detect = -1e9
        self._last_plan = ""
        self._lock = threading.Lock()
        self._hand_pts: list[np.ndarray] = []
        self.contact = contact   # scene.contact.Contact: hand-state classifier, finger contact, zoomed detection
        self.holds = Holds(fixed=recipe.fixed(), fingers=contact is not None)
        self._held: set[int] = set()
        self._last_hands: list[Hand] = []
        self.record: list | None = None   # set to [] to keep every scene as perception gave it (tools/replay_scenes.py)

    def _detect(self, frame: np.ndarray, t: float, snap: dict, hands: list[Hand] = ()) -> None:
        try:
            t0 = time.perf_counter()
            dets = self.detector.detect(frame)
            if self.contact is not None and hands:
                from ..scene.objects import merge_same
                dets = merge_same(dets + self.contact.zoomed(self.detector, frame, hands))
            self.timings["detect"] = round((time.perf_counter() - t0) * 1000, 1)
            with self._lock:
                self.objects.update(dets, t, snap)
                self.roles.observe(self._held)
        except Exception as e:  # keep the session alive; report it
            self.error = f"detector: {e}"
        finally:
            self._busy = False

    def on_frame(self, frame_bgr: np.ndarray, keyframe: bool = False) -> dict:
        t = self.clock()
        t0 = time.perf_counter()
        h, w = frame_bgr.shape[:2]
        gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
        with self._lock:
            self.objects.flow(gray, self._last_hands, self._held)
        if not self._busy and t - self._last_detect >= DETECT_EVERY:
            self._busy, self._last_detect = True, t
            with self._lock:
                snap = self.objects.snapshot()
            if self.background:
                threading.Thread(target=self._detect, args=(frame_bgr.copy(), t, snap, list(self._last_hands)),
                                 daemon=True).start()
            else:
                self._detect(frame_bgr, t, snap, list(self._last_hands))
        hands: list[Hand] = []
        if self.hands is not None:
            th = time.perf_counter()
            hands, self._hand_pts = self.hands.detect(frame_bgr, t)
            self.timings["hands"] = round((time.perf_counter() - th) * 1000, 1)
            if self.contact is not None:
                tc = time.perf_counter()
                self.contact.classify(frame_bgr, hands)
                self.timings["contact"] = round((time.perf_counter() - tc) * 1000, 1)
        with self._lock:
            objs = self.roles.apply(self.objects.objects())   # named by recipe role, one object per role
        self._held = self.holds.update(objs, hands, t)
        if hands:
            self._last_hands = hands
        scene = Scene(t, objs, hands)
        if self.record is not None:
            self.record.append(scene_record(scene))
        self.history.add(scene)
        self.tracker.update(self.history)
        ov = plan(self.tracker, scene, self.tracker.events)
        key = json.dumps(ov, sort_keys=True)
        if key != self._last_plan:
            self._last_plan = key
            self.overlay = ov
            self.version += 1
        self.timings["fast"] = round((time.perf_counter() - t0) * 1000, 1)
        return {
            "w": w, "h": h,
            "tracks": [{"id": o.track, "name": o.name, "box": [round(o.box[0] / w, 4), round(o.box[1] / h, 4),
                                                               round(o.box[2] / w, 4), round(o.box[3] / h, 4)],
                        "held": o.held} for o in objs],
            "hands": [dict({"palm": [round(hd.palm[0] / w, 4), round(hd.palm[1] / h, 4)], "grip": hd.grip},
                           **({"points": [[round(float(x) / w, 4), round(float(y) / h, 4)] for x, y in self._hand_pts[i]]}
                              if i < len(self._hand_pts) else {}))
                      for i, hd in enumerate(hands)],
            "events": [e.as_dict() for e in self.tracker.events[-5:]],
        }


def scene_record(s: Scene) -> list:
    """A scene as plain numbers (before History adds remembered holds), for replaying the step tracker.
    Full precision: the facts have hard edges, and a box rounded to 0.1 px can tip one. Hands keep their
    21 landmarks (1 decimal; no fact reads them yet) and the hand-state classifier's verdict."""
    return [float(s.t),
            [[o.track, o.name, [float(v) for v in o.box], float(o.score), int(o.held)] for o in s.objects],
            [[float(h.palm[0]), float(h.palm[1]), float(h.size), int(h.grip), h.side,
              None if h.points is None else [[round(float(x), 1), round(float(y), 1)] for x, y in h.points], h.state]
             for h in s.hands]]


def scene_from_record(r: list) -> Scene:
    from .observe import Obj
    t, objs, hands = r
    return Scene(t, [Obj(i, n, tuple(b), s, bool(held)) for i, n, b, s, held in objs],
                 [Hand((h[0], h[1]), h[2], bool(h[3]), h[4],
                       points=np.array(h[5], dtype=float) if len(h) > 5 and h[5] is not None else None,
                       state=h[6] if len(h) > 6 else "") for h in hands])

