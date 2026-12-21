"""Hard examples for the egocentric head: where it, or the text prompts, name a knife, plate, oil or shaker.

    python tools/ego_mine.py /data/cc4d/video --recordings 12_9 12_10 ... --every 10 \
        --steps slice place cheese salt pepper garnish oil --frames /data/ego/frames --out samples/ego/proposals-mine.jsonl

The first head (models/ego-yoloe-11m.pt as of commit 0b9a4a2) found knives and plates less often than the text
prompts, and in the hand a pepper or seasoning shaker held over the plate was often called oil. This samples
frames inside the steps where that happens and runs both detectors the way the live path does: on the frame, and
on the 320 px zoomed crop round each hand (scene/contact.py). A region is kept when either names one of TARGETS in it:

  hand    the hand's zoom square (clipped to the frame), when a detection in it has a target name
  object  a knife, plate or oil in the frame that only one of the two detectors names there (padded 0.8x, at
          least 120 px), and that no hand square covers

Overlapping regions are merged; each offers at most 12 boxes, highest score first.
Every candidate box mostly inside a region (the broad-prompt proposer of tools/ego_proposals.py, plus both
detectors' boxes) is offered for labelling, so the region is labelled whole; ``crop`` is stored with each record and
training uses that region alone (as for the --held pass). One record per region: a frame can give several.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
sys.path.insert(0, str(ROOT / "tools"))
from ego_proposals import Proposer, iou, step_at  # noqa: E402

TARGETS = {"knife", "plate", "oil", "salt", "pepper", "seasoning"}   # in a hand square
OBJECTS = {"knife", "plate", "oil"}                                   # in the frame, where the detectors disagree
MAX_BOXES = 12


def merge(regs: list[dict], area: float) -> list[dict]:
    """Overlapping regions become one (so no box is labelled twice), unless the union would be most of the frame."""
    regs = [dict(r) for r in regs]
    changed = True
    while changed:
        changed = False
        for i in range(len(regs)):
            for j in range(i + 1, len(regs)):
                a, b = regs[i]["crop"], regs[j]["crop"]
                if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                    u = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]
                    if (u[2] - u[0]) * (u[3] - u[1]) <= 0.6 * area:
                        kind = "hand" if "hand" in (regs[i]["kind"], regs[j]["kind"]) else "object"
                        regs[i] = {"kind": kind, "crop": u}
                        del regs[j]
                        changed = True
                        break
            if changed:
                break
    return regs


def inside(b, r, frac: float = 0.6) -> bool:
    ix = max(0.0, min(b[2], r[2]) - max(b[0], r[0]))
    iy = max(0.0, min(b[3], r[3]) - max(b[1], r[1]))
    return ix * iy >= frac * (b[2] - b[0]) * (b[3] - b[1])


def clip(r, W, H):
    return [max(0.0, r[0]), max(0.0, r[1]), min(float(W), r[2]), min(float(H), r[3])]


def pad(b, W, H, k: float = 0.8, least: float = 120.0):
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    w, h = max((b[2] - b[0]) * (1 + k), least), max((b[3] - b[1]) * (1 + k), least)
    return clip([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], W, H)


class Miner:
    def __init__(self, conf: float = 0.1):
        from showme.cooking.engine import load_recipe
        from showme.scene.objects import EGO_DETECTOR, ObjectDetector
        recipe = load_recipe("salad")
        w = str(ROOT / "models" / "yoloe-11m-seg.pt")
        self.dets = {"ego": ObjectDetector(recipe, weights=w, conf=conf, kitchen=EGO_DETECTOR, decoys=True, by_id=True),
                     "prompts": ObjectDetector(recipe, weights=w, conf=conf, kitchen=None)}
        self.prop = Proposer()

    def regions(self, frame, hands) -> list[dict]:
        from showme.scene.contact import crop_box, cut
        H, W = frame.shape[:2]
        found = []                                   # (box, name, score, detector, where)
        for k, det in self.dets.items():
            found += [(tuple(d.box), d.name, d.score, k, "frame") for d in det.detect(frame)]
        squares = []
        for h in hands:
            if h.points is None:
                continue
            sq = crop_box(h.points, frame.shape)
            s = (sq[2] - sq[0]) / 320
            img = cut(frame, sq, 320)
            here = []
            for k, det in self.dets.items():
                for d in det.detect(img):
                    b = d.box
                    here.append(((sq[0] + b[0] * s, sq[1] + b[1] * s, sq[0] + b[2] * s, sq[1] + b[3] * s),
                                 d.name, d.score, k, "hand"))
            found += here
            if any(n in TARGETS for _, n, _, _, _ in here):
                squares.append(clip(list(sq), W, H))
        regs = [{"kind": "hand", "crop": r} for r in squares if r[2] - r[0] > 40 and r[3] - r[1] > 40]
        frame_dets = [x for x in found if x[4] == "frame"]
        for b, n, s, k, _ in sorted(frame_dets, key=lambda x: -x[2]):
            other = "prompts" if k == "ego" else "ego"
            agreed = any(n2 == n and k2 == other and iou(b, b2) >= 0.5 for b2, n2, _, k2, _ in frame_dets)
            if n in OBJECTS and not agreed and not any(inside(b, r["crop"], 0.5) for r in regs):
                regs.append({"kind": "object", "crop": pad(b, W, H)})
        regs = merge(regs, W * H)
        if not regs:
            return []
        cands = [(tuple(p["box"]), p["prompt"], p["score"]) for p in self.prop.propose(frame, hands)]
        cands += [(b, f"{k}:{n}", s) for b, n, s, k, _ in found]
        out = []
        for r in regs:
            keep: list[tuple] = []
            for b, hint, s in sorted(cands, key=lambda x: -x[2]):
                b = tuple(clip(list(b), W, H))
                if b[2] - b[0] < 6 or b[3] - b[1] < 6 or not inside(b, r["crop"]):
                    continue
                if all(iou(b, k2[0]) < 0.6 for k2 in keep):
                    keep.append((b, hint, s))
            if keep:
                out.append({"kind": r["kind"], "crop": [round(v, 1) for v in r["crop"]],
                            "boxes": [{"box": [round(v, 1) for v in b], "prompt": hint, "score": round(s, 3)}
                                      for b, hint, s in keep[:MAX_BOXES]]})
        return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("videos", help="folder with <recording>_360p.mp4")
    ap.add_argument("--recordings", nargs="+", required=True)
    ap.add_argument("--every", type=float, default=5.0)
    ap.add_argument("--steps", nargs="+", required=True)
    ap.add_argument("--frames", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--truth-dir", default=str(ROOT / "samples" / "cc4d"))
    a = ap.parse_args()
    from showme.scene.hands import HandTracker
    miner = Miner()
    Path(a.frames).mkdir(parents=True, exist_ok=True)
    with open(a.out, "w") as f:
        for rid in a.recordings:
            cap = cv2.VideoCapture(str(Path(a.videos) / f"{rid}_360p.mp4"))
            fps, n = cap.get(cv2.CAP_PROP_FPS), int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            truth = json.loads((Path(a.truth_dir) / f"{rid}.json").read_text())
            hands = HandTracker()
            t, kept = random.Random(rid + "mine").uniform(0, a.every), 0
            while t < n / fps:
                step = step_at(truth, t)
                if step not in a.steps:
                    t += a.every
                    continue
                cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(t * fps)))
                ok, frame = cap.read()
                if not ok:
                    break
                hs, _ = hands.detect(frame, t)
                regs = miner.regions(frame, hs)
                if regs:
                    name = f"{rid}_{t:07.2f}.jpg"
                    cv2.imwrite(str(Path(a.frames) / name), frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
                    for r in regs:
                        f.write(json.dumps({"frame": name, "recording": rid, "t": round(t, 2), "step": step,
                                            "size": [frame.shape[1], frame.shape[0]], **r}) + "\n")
                    kept += len(regs)
                t += a.every
            hands.close()
            print(rid, kept, "regions", flush=True)


if __name__ == "__main__":
    main()
