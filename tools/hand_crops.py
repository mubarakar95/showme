"""Cut hand crops out of a video, for labelling and for training the contact model.

    python tools/hand_crops.py video.mp4 out_dir [--every 1.0] [--fps 6] [--start 0 --end 1e9]

The hand tracker runs at ``--fps`` (MediaPipe's video mode tracks between
frames); a crop of every visible hand is saved every ``--every`` seconds.
Each crop is a square around the hand, grown so that what the hand holds
fits in it (see ``showme.scene.contact.crop_box``). ``meta.jsonl`` gets one
line per crop: file, video, t, side, crop box, landmarks (frame pixels).

    python tools/hand_crops.py --from samples/contact/test.jsonl <videos dir> out_dir

rebuilds the labelled crops this repo was scored on (meta.jsonl + labels.json)
from the CaptainCook4D videos.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "server"))
from showme.scene.contact import CROP, crop_box, cut  # noqa: E402
from showme.scene.hands import HandTracker  # noqa: E402


def rebuild(listing: str, videos: str, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(line) for line in open(listing)]
    with open(out / "meta.jsonl", "w") as meta:
        for v in sorted({r["video"] for r in rows}):
            cap = cv2.VideoCapture(str(Path(videos) / f"{v}_360p.mp4"))
            for r in (r for r in rows if r["video"] == v):
                cap.set(cv2.CAP_PROP_POS_MSEC, r["t"] * 1000)
                ok, frame = cap.read()
                if ok:
                    cv2.imwrite(str(out / r["file"]), cut(frame, r["box"], CROP), [cv2.IMWRITE_JPEG_QUALITY, 92])
                    meta.write(json.dumps({k: r[k] for k in r if k != "label"}) + "\n")
    json.dump({r["file"]: r["label"] for r in rows}, open(out / "labels.json", "w"), indent=0)
    print(f"{len(rows)} crops")


def main() -> None:
    if len(sys.argv) == 5 and sys.argv[1] == "--from":
        return rebuild(sys.argv[2], sys.argv[3], Path(sys.argv[4]))
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("out")
    ap.add_argument("--every", type=float, default=1.0)
    ap.add_argument("--fps", type=float, default=6.0)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=1e9)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(a.video)
    vfps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    step = max(1, round(vfps / a.fps))
    tracker = HandTracker()
    name = Path(a.video).stem.replace("_360p", "")
    meta = open(out / "meta.jsonl", "a")
    i, next_save, n = 0, a.start, 0
    cap.set(cv2.CAP_PROP_POS_MSEC, a.start * 1000)
    i = int(a.start * vfps)
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        t = i / vfps
        i += 1
        if t > a.end:
            break
        if (i - 1) % step:
            continue
        hands, pts = tracker.detect(frame, t)
        if t < next_save:
            continue
        next_save += a.every
        for h, p in zip(hands, pts):
            box = crop_box(p, frame.shape)
            f = f"{name}_{t:07.2f}_{h.side[:1] or 'x'}.jpg"
            if (out / f).exists():   # both hands read as the same side
                f = f.replace(".jpg", "2.jpg")
            cv2.imwrite(str(out / f), cut(frame, box, CROP), [cv2.IMWRITE_JPEG_QUALITY, 92])
            meta.write(json.dumps({"file": f, "video": name, "t": round(t, 2), "side": h.side, "grip": h.grip,
                                   "box": [round(v, 1) for v in box], "points": p.round(1).tolist()}) + "\n")
            n += 1
    tracker.close()
    print(f"{name}: {n} crops")


if __name__ == "__main__":
    main()
