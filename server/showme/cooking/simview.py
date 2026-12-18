"""Video of a simulated cook, and a stand-in perception that reads it.

``render`` draws a world frame (worktop, labelled objects, a hand) with the
frame number written into a strip of black and white cells in the corner.
``SimPerception`` reads that number back from whatever frame the browser
sends and answers with the simulator's (noisy) detections and hand for
that exact moment, and the simulator's clock. That lets the whole app
(camera, WebSocket, tracker, planner, rendering) run end to end in a
headless browser, before there is real kitchen footage.
"""
from __future__ import annotations

import colorsys
import hashlib

import cv2
import numpy as np

from ..scene.objects import Detection
from .observe import Hand
from .sim import HAND, H, W, Run

BITS = 20
CELL = 16


def _colour(name: str) -> tuple[int, int, int]:
    hue = int(hashlib.md5(name.encode()).hexdigest()[:4], 16) / 65535
    r, g, b = colorsys.hsv_to_rgb(hue, 0.45, 0.85)
    return int(b * 255), int(g * 255), int(r * 255)


def render(world: tuple, index: int) -> np.ndarray:
    t, boxes, palm, grip, held = world
    img = np.full((H, W, 3), (120, 160, 196), np.uint8)       # wooden worktop
    img[:250] = (205, 212, 215)                                # wall
    surfaces = ("stove", "board", "plate")
    for name, b in sorted(boxes.items(), key=lambda kv: (kv[0] not in surfaces, kv[0] == held, kv[1][3])):
        x0, y0, x1, y1 = (int(v) for v in b)
        cv2.rectangle(img, (x0, y0), (x1, y1), _colour(name), -1)
        cv2.rectangle(img, (x0, y0), (x1, y1), (60, 60, 60), 2)
        cv2.putText(img, name, (x0 + 6, y0 + 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (30, 30, 30), 2, cv2.LINE_AA)
    px, py = int(palm[0]), int(palm[1])
    skin = (140, 170, 225)
    cv2.ellipse(img, (px, py + 20), (int(HAND * 0.42), int(HAND * 0.5)), 0, 0, 360, skin, -1)
    for k in range(4):   # fingers: short when gripping
        fx = px - 30 + 20 * k
        cv2.line(img, (fx, py), (fx, py - (25 if grip else 60)), skin, 15, cv2.LINE_AA)
    for k in range(BITS):   # frame number, most significant bit first
        on = (index >> (BITS - 1 - k)) & 1
        cv2.rectangle(img, (k * CELL, 0), (k * CELL + CELL - 1, CELL - 1), (255, 255, 255) if on else (0, 0, 0), -1)
    return img


def read_index(frame: np.ndarray) -> int:
    s = frame.shape[1] / W
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    v = 0
    for k in range(BITS):
        x, y = int((k * CELL + CELL / 2) * s), int(CELL / 2 * s)
        v = (v << 1) | int(gray[y, x] > 127)
    return v


class SimPerception:
    """Detector, hand tracker and clock for a simulated run (see module doc)."""

    def __init__(self, run: Run):
        self.run = run
        self.i = 0

    def see(self, frame: np.ndarray) -> None:
        self.i = min(read_index(frame), len(self.run.scenes) - 1)

    def clock(self) -> float:
        return self.run.scenes[self.i].t

    def _scale(self, frame):
        return frame.shape[1] / W, frame.shape[0] / H

    def detect(self, frame: np.ndarray) -> list[Detection]:
        sx, sy = self._scale(frame)
        sc = self.run.scenes[min(read_index(frame), len(self.run.scenes) - 1)]
        return [Detection(o.name, (o.box[0] * sx, o.box[1] * sy, o.box[2] * sx, o.box[3] * sy), max(o.score, 0.6))
                for o in sc.objects if o.track != 999 or o.score >= 0.3]

    def hands_at(self, frame: np.ndarray, t: float):
        sx, sy = self._scale(frame)
        sc = self.run.scenes[self.i]
        return [Hand((h.palm[0] * sx, h.palm[1] * sy), h.size * sx, h.grip) for h in sc.hands], []


class SimHands:
    def __init__(self, sim: SimPerception):
        self.sim = sim

    def detect(self, frame, t):
        return self.sim.hands_at(frame, t)
