"""Build the YOLO dataset for the egocentric class head from the labels typed on contact sheets.

    python tools/make_ego_set.py --train samples/ego/labels-train.jsonl samples/ego/labels-held.jsonl \
        --val samples/ego/labels-val.jsonl --frames /data/ego/frames --out /data/ego/set

Frames come from CaptainCook4D recordings (tools/ego_proposals.py saved them; they are not in this repository).
A record with ``crop`` (a --held pass: only the boxes round the hands were labelled) becomes the image of that
region alone, so that the unlabelled rest of the frame does not teach the head that a plate is background. Boxes
are clipped to the image; boxes left under 4 px are dropped. ``--repeat-frames N`` writes each whole frame N times
(augmentation differs each time): the region passes outnumber the whole frames, and a head trained mostly on
regions names things in the whole frame less well (EGO_DETECTOR.md, fourth head).

The classes are the salad recipe's object ids, so that the trained head names roles directly (merge_tuned with
by_id), and three things that are often mistaken for them: a spoon (for the cheese or a spice), a bowl and any
other container (for the oil, salt or pepper).
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import cv2

CLASSES = ["tomato", "towel", "board", "knife", "plate", "oil", "salt", "pepper", "cheese", "seasoning", "sink",
           "spoon", "bowl", "container"]


def write(records: list[dict], frames: Path, out: Path, split: str, repeat: int = 1) -> dict[str, int]:
    img_dir, lab_dir = out / "images" / split, out / "labels" / split
    img_dir.mkdir(parents=True, exist_ok=True)
    lab_dir.mkdir(parents=True, exist_ok=True)
    counts = {c: 0 for c in CLASSES}
    for i, r in enumerate(records):
        src = frames / r["frame"]
        if "crop" in r:
            x0, y0, x1, y1 = (int(round(v)) for v in r["crop"])
            img = cv2.imread(str(src))[y0:y1, x0:x1]
            name = f"{Path(r['frame']).stem}_h{i}.jpg"
            cv2.imwrite(str(img_dir / name), img, [cv2.IMWRITE_JPEG_QUALITY, 95])
            W, H, ox, oy = x1 - x0, y1 - y0, x0, y0
        else:
            name = r["frame"]
            shutil.copy(src, img_dir / name)
            for k in range(1, repeat):
                shutil.copy(src, img_dir / f"{Path(name).stem}_r{k}.jpg")
            (W, H), ox, oy = r["size"], 0, 0
        lines = []
        for b in r["boxes"]:
            bx0, by0 = max(0.0, b["box"][0] - ox), max(0.0, b["box"][1] - oy)
            bx1, by1 = min(float(W), b["box"][2] - ox), min(float(H), b["box"][3] - oy)
            if bx1 - bx0 < 4 or by1 - by0 < 4:
                continue
            counts[b["label"]] += 1
            lines.append(f"{CLASSES.index(b['label'])} {(bx0 + bx1) / 2 / W:.6f} {(by0 + by1) / 2 / H:.6f} "
                         f"{(bx1 - bx0) / W:.6f} {(by1 - by0) / H:.6f}")
        text = "\n".join(lines) + ("\n" if lines else "")
        (lab_dir / (Path(name).stem + ".txt")).write_text(text)
        if "crop" not in r:
            for k in range(1, repeat):
                (lab_dir / f"{Path(name).stem}_r{k}.txt").write_text(text)
                for b in lines:
                    counts[CLASSES[int(b.split()[0])]] += 1
    return counts


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", nargs="+", required=True)
    ap.add_argument("--val", nargs="+", required=True)
    ap.add_argument("--frames", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--repeat-frames", type=int, default=1, help="write each whole training frame this many times")
    a = ap.parse_args()
    out = Path(a.out)
    if out.exists():
        shutil.rmtree(out)
    load = lambda paths: [json.loads(x) for p in paths for x in open(p)]
    tr, va = load(a.train), load(a.val)
    ct = write(tr, Path(a.frames), out, "train", a.repeat_frames)
    cv = write(va, Path(a.frames), out, "val")
    (out / "data.yaml").write_text(f"path: {out.resolve()}\ntrain: images/train\nval: images/val\nnames:\n"
                                   + "".join(f"  {i}: {c}\n" for i, c in enumerate(CLASSES)))
    n = len(tr) + (a.repeat_frames - 1) * sum("crop" not in r for r in tr)
    print(f"train: {n} images {ct}\nval: {len(va)} images {cv}")


if __name__ == "__main__":
    main()
