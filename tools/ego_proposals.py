"""Candidate boxes on head-camera frames, for labelling an egocentric training set by eye.

    python tools/ego_proposals.py /data/cc4d/video --recordings 12_10 12_38 ... --every 15 \
        --frames /data/ego/frames --out samples/ego/proposals-train.jsonl

For every ``--every`` seconds of each recording (offset by a fixed per-recording jitter), the frame is saved
(the frames are not in this repository) and YOLOE-11m with broad kitchen prompts proposes boxes at a low
threshold: on the whole frame, and on a 320 px crop round each hand (MediaPipe), where held things are larger.
Boxes from both are merged across prompts (IoU 0.6, keep the higher score). The prompt that proposed a box is
kept only as a hint; the label is decided by eye (tools/ego_sheets.py). The step being done at that moment,
from the CaptainCook4D labels, is stored too: it is shown on the sheets as context.

With ``--steps salt pepper ... --held`` only frames inside those steps are sampled, and only hand-crop boxes that
overlap the hand's outline are kept: a second, denser pass for what is in the hand, where the names go wrong.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))

PROMPTS = ["tomato", "tomato slice", "paper towel", "tea towel", "cutting board", "kitchen knife", "plate", "platter",
           "olive oil bottle", "bottle", "salt shaker", "pepper grinder", "spice jar", "shredded cheese bag", "bag",
           "spoon", "measuring spoon", "bowl", "cup", "jar", "lid", "container", "kitchen sink", "faucet"]


def iou(a, b) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / u if u > 0 else 0.0


class Proposer:
    def __init__(self, weights: str = str(ROOT / "models" / "yoloe-11m-seg.pt"), conf: float = 0.05):
        from ultralytics import YOLOE
        self.model = YOLOE(weights)
        here = os.getcwd()
        os.chdir(Path(weights).resolve().parent)
        try:
            pe = self.model.get_text_pe(PROMPTS)
        finally:
            os.chdir(here)
        self.model.set_classes(PROMPTS, pe)
        self.conf = conf

    def _run(self, img):
        r = self.model.predict(img, conf=self.conf, imgsz=640, verbose=False, agnostic_nms=True, iou=0.6)[0]
        return [(b, PROMPTS[int(c)], s) for b, c, s in zip(r.boxes.xyxy.tolist(), r.boxes.cls.tolist(), r.boxes.conf.tolist())]

    def propose(self, frame: np.ndarray, hands, held: bool = False) -> list[dict]:
        from showme.scene.contact import crop_box, cut
        found = [] if held else [(tuple(b), p, s, "frame") for b, p, s in self._run(frame)]
        reach = []
        for h in hands:
            if h.points is None:
                continue
            box = crop_box(h.points, frame.shape)
            xs, ys = h.points[:, 0], h.points[:, 1]
            reach.append((xs.min(), ys.min(), xs.max(), ys.max()))
            k = (box[2] - box[0]) / 320
            for b, p, s in self._run(cut(frame, box, 320)):
                fb = (box[0] + b[0] * k, box[1] + b[1] * k, box[0] + b[2] * k, box[1] + b[3] * k)
                found.append((fb, p, s, "hand"))
        H, W = frame.shape[:2]
        keep: list[tuple] = []
        for b, p, s, src in sorted(found, key=lambda x: -x[2]):
            b = (max(0.0, b[0]), max(0.0, b[1]), min(float(W), b[2]), min(float(H), b[3]))
            if b[2] - b[0] < 6 or b[3] - b[1] < 6:
                continue
            if held and not any(b[0] < r[2] and r[0] < b[2] and b[1] < r[3] and r[1] < b[3] for r in reach):
                continue      # only things the hand's own outline overlaps
            if all(iou(b, k2[0]) < 0.6 for k2 in keep):
                keep.append((b, p, s, src))
        return [{"box": [round(v, 1) for v in b], "prompt": p, "score": round(s, 3), "from": src}
                for b, p, s, src in keep]


def step_at(truth: dict, t: float) -> str | None:
    for sid, (a, b) in truth.get("steps", {}).items():
        if a <= t <= b:
            return sid
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("videos", help="folder with <recording>_360p.mp4")
    ap.add_argument("--recordings", nargs="+", required=True)
    ap.add_argument("--every", type=float, default=15.0)
    ap.add_argument("--frames", required=True, help="where to save the sampled frames")
    ap.add_argument("--out", required=True)
    ap.add_argument("--steps", nargs="+", help="sample only inside these labelled steps")
    ap.add_argument("--held", action="store_true",
                    help="only boxes from the hand crops that overlap the hand itself (candidates for what it holds)")
    ap.add_argument("--truth-dir", default=str(ROOT / "samples" / "cc4d"))
    a = ap.parse_args()
    from showme.scene.hands import HandTracker
    prop = Proposer()
    Path(a.frames).mkdir(parents=True, exist_ok=True)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w") as f:
        for rid in a.recordings:
            cap = cv2.VideoCapture(str(Path(a.videos) / f"{rid}_360p.mp4"))
            fps = cap.get(cv2.CAP_PROP_FPS)
            n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            truth = json.loads((Path(a.truth_dir) / f"{rid}.json").read_text())
            hands = HandTracker()
            t = random.Random(rid).uniform(0, a.every)
            while t < n / fps:
                cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(t * fps)))
                ok, frame = cap.read()
                if not ok:
                    break
                if a.steps and step_at(truth, t) not in a.steps:
                    t += a.every
                    continue
                hs, _ = hands.detect(frame, t)
                name = f"{rid}_{t:07.2f}.jpg"
                cv2.imwrite(str(Path(a.frames) / name), frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
                f.write(json.dumps({"frame": name, "recording": rid, "t": round(t, 2), "step": step_at(truth, t),
                                    "size": [frame.shape[1], frame.shape[0]],
                                    "boxes": prop.propose(frame, hs, a.held)}) + "\n")
                t += a.every
            hands.close()
            print(rid, "done", flush=True)


if __name__ == "__main__":
    main()
