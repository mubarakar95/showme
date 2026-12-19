"""Hand landmarks (MediaPipe Hand Landmarker, CPU, ~20 ms per 640 px frame).

Turns 21 landmarks into what the cooking engine needs: palm centre, hand
size, and whether the fingers are curled round something (grip).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from ..cooking.observe import Hand

DEFAULT_MODEL = Path(__file__).resolve().parents[3] / "models" / "hand_landmarker.task"
PALM = [0, 5, 9, 13, 17]
TIPS = [8, 12, 16, 20]
GRIP_RATIO = 1.25   # mean fingertip-to-palm distance / hand size below this = curled


def hand_from_points(pts: np.ndarray, side: str = "") -> Hand:
    """pts: (21, 2) pixels."""
    palm = pts[PALM].mean(0)
    size = float(np.linalg.norm(pts[9] - pts[0])) or 1.0
    curl = float(np.mean(np.linalg.norm(pts[TIPS] - palm, axis=1))) / size
    return Hand((float(palm[0]), float(palm[1])), size, curl < GRIP_RATIO, side, points=pts)


class HandTracker:
    def __init__(self, model_path: str | Path = DEFAULT_MODEL, max_hands: int = 2):
        from mediapipe.tasks import python as mpt
        from mediapipe.tasks.python import vision
        opts = vision.HandLandmarkerOptions(
            base_options=mpt.BaseOptions(model_asset_path=str(model_path), delegate=mpt.BaseOptions.Delegate.CPU),
            num_hands=max_hands, running_mode=vision.RunningMode.VIDEO,
            min_hand_detection_confidence=0.4, min_tracking_confidence=0.4)
        self._lm = vision.HandLandmarker.create_from_options(opts)
        self._last_ms = -1

    def detect(self, frame_bgr: np.ndarray, t: float) -> tuple[list[Hand], list[np.ndarray]]:
        import cv2
        import mediapipe as mp
        ms = max(int(t * 1000), self._last_ms + 1)   # VIDEO mode needs increasing timestamps
        self._last_ms = ms
        rgb = np.ascontiguousarray(cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB))
        r = self._lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), ms)
        h, w = frame_bgr.shape[:2]
        hands, points = [], []
        for i, lms in enumerate(r.hand_landmarks):
            pts = np.array([[p.x * w, p.y * h] for p in lms], np.float32)
            side = r.handedness[i][0].category_name if r.handedness else ""
            hands.append(hand_from_points(pts, side))
            points.append(pts)
        return hands, points

    def close(self) -> None:
        self._lm.close()
