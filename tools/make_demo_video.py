"""Write a synthetic camera clip (MJPEG) of a student working on a page that
moves around, for driving the web app with Chromium's fake camera:

  python tools/make_demo_video.py demo.mjpeg
  chromium --use-fake-device-for-media-stream --use-file-for-fake-video-capture=demo.mjpeg

Timeline (15 fps): line 1 is written, then line 2 (with a mistake), the page is
held still, then slid and rotated across the desk, then held still again.
"""
from __future__ import annotations

import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "server"))
from showme.synth import default_corners, place_on_desk, render_page  # noqa: E402

SCRIPT = ["2x + 3 = 11", "2x = 14", "x = 7"]
FPS = 15
SIZE = (1280, 720)


def main(out: str, script=SCRIPT, seconds: float = 14.0) -> None:
    pages = {n: render_page(script[:n], seed=7)[0] for n in range(1, len(script) + 1)}
    n_frames = int(seconds * FPS)
    with open(out, "wb") as f:
        for i in range(n_frames):
            t = i / FPS
            lines = 1 if t < 3 else 2
            # Motion: still until 7s, slide + rotate 7-10s, still after.
            m = np.clip((t - 7) / 3, 0, 1)
            m = m * m * (3 - 2 * m)  # ease in-out
            corners = default_corners(SIZE, tilt=0.05 - 0.17 * m, shift=(0.16 * m, 0.02 * m))
            frame = place_on_desk(pages[lines], corners, SIZE, seed=7)
            ok, jpg = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 88])
            f.write(jpg.tobytes())
    print(f"wrote {n_frames} frames to {out}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "demo.mjpeg")
