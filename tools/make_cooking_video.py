"""Video (MJPEG) of a simulated cook, for driving the cooking page with
Chromium's fake camera; the server must run with the same recipe, plan and
seed (SHOWME_COOK=sim SHOWME_SIM_PLAN=... SHOWME_SIM_SEED=...):

  python tools/make_cooking_video.py chai cook.mjpeg --plan early:milk --seed 3
"""
import argparse
import sys
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "server"))
from showme.cooking.engine import load_recipe  # noqa: E402
from showme.cooking.sim import Plan, perform  # noqa: E402
from showme.cooking.simview import render  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("recipe")
    ap.add_argument("out")
    ap.add_argument("--plan", default="none")
    ap.add_argument("--seed", type=int, default=3)
    args = ap.parse_args()
    kind, _, arg = args.plan.partition(":")
    run = perform(load_recipe(args.recipe), Plan(kind, arg or None, arg or None), seed=args.seed)
    with open(args.out, "wb") as f:
        for i, w in enumerate(run.world):
            ok, jpg = cv2.imencode(".jpg", render(w, i), [cv2.IMWRITE_JPEG_QUALITY, 85])
            f.write(jpg.tobytes())
    print(f"wrote {len(run.world)} frames ({run.world[-1][0]:.0f} s of cooking) to {args.out}")


if __name__ == "__main__":
    main()
