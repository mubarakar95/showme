"""Build the hand-state training set (free / hold / touch) from labelled crops.

    python tools/contact_data.py <labelled crops dir> <videos dir> <out dir> [--val 12_17,7_32,22_40]
        [--window 1.0] [--fps 6]

Labelled crops (``tools/hand_crops.py`` + ``labels.json``) are a few seconds
apart. Frames within ``--window`` s of one, where the tracker finds the same
hand (same side, palm within half a hand), get its label too: the same
grasp, seen a moment earlier or later, with other blur and pose. Recordings
in ``--val`` go to the validation split. Writes ``out/{train,val}/{free,hold,touch}/*.jpg``.
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "server"))
from showme.scene.contact import CROP, crop_box, cut  # noqa: E402
from showme.scene.hands import PALM, HandTracker  # noqa: E402

STATE = {"f": "free", "t": "touch", "u": None}   # every other letter is a held object


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("crops")
    ap.add_argument("videos")
    ap.add_argument("out")
    ap.add_argument("--val", default="12_17,7_32,22_40")
    ap.add_argument("--window", type=float, default=1.0)
    ap.add_argument("--fps", type=float, default=6.0)
    a = ap.parse_args()
    src, out = Path(a.crops), Path(a.out)
    val = set(a.val.split(","))
    labels = json.load(open(src / "labels.json"))
    by = collections.defaultdict(list)
    for line in open(src / "meta.jsonl"):
        m = json.loads(line)
        st = STATE.get(labels.get(m["file"], "u"), "hold")
        if st is not None:
            m["state"] = st
            by[m["video"]].append(m)
    counts = collections.Counter()
    for v, ms in sorted(by.items()):
        split = "val" if v in val else "train"
        for m in ms:   # the labelled crop itself
            d = out / split / m["state"]
            d.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(d / m["file"]), cv2.imread(str(src / m["file"])))
            counts[(split, m["state"])] += 1
        if split == "val":
            continue   # validation: only frames labelled by eye
        cap = cv2.VideoCapture(str(Path(a.videos) / f"{v}_360p.mp4"))
        vfps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        step = max(1, round(vfps / a.fps))
        tracker = HandTracker()
        i = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            t = i / vfps
            i += 1
            if (i - 1) % step:
                continue
            near = [m for m in ms if 0.05 < abs(m["t"] - t) <= a.window]
            hands, pts = tracker.detect(frame, t)
            if not near:
                continue
            for h, p in zip(hands, pts):
                for m in near:
                    ref = np.array(m["points"], np.float32)
                    size = float(np.linalg.norm(ref[9] - ref[0])) or 1.0
                    if m["side"] == h.side and np.linalg.norm(ref[PALM].mean(0) - p[PALM].mean(0)) < 0.5 * size:
                        d = out / split / m["state"]
                        cv2.imwrite(str(d / f"{v}_{t:07.2f}_{h.side[:1]}_n.jpg"), cut(frame, crop_box(p, frame.shape), CROP))
                        counts[(split, m["state"])] += 1
                        break
        tracker.close()
        print(v, dict(counts), flush=True)
    print(dict(counts))


if __name__ == "__main__":
    main()
