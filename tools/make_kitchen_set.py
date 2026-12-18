"""Build the kitchen training set for tools/train_kitchen.py from Open Images V7.

  python tools/make_kitchen_set.py /path/to/out --per-class 260

Uses the *train* split only; tools/bench_kitchen_vision.py measures on
validation + test, so no photo is in both. Steps:

1. stream the train box CSV (2.3 GB, not kept) and keep the kitchen classes;
2. drop photos with group-of or depiction boxes (a box round "many cups",
   a drawing of a kettle): their labels would teach the wrong thing;
3. pick photos rarest object first, until each object has --per-class photos
   (spatula has only 33);
4. download them, longest side 640, and write a YOLO dataset (300 held out
   for validation) named by ShowMe object.
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures as cf
import csv
import io
import os
import random
import sys
import urllib.request
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bench_kitchen_vision import VOCAB  # noqa: E402

BOXES = "https://storage.googleapis.com/openimages/v6/oidv6-train-annotations-bbox.csv"
CLASSES = "https://storage.googleapis.com/openimages/v7/oidv7-class-descriptions-boxable.csv"
IMAGE = "https://open-images-dataset.s3.amazonaws.com/train/{}.jpg"
NAMES = ["knife", "board", "kettle", "teapot", "pan", "cup", "bowl", "plate", "jug", "spoon", "tomato", "bread",
         "cheese", "egg", "bottle", "spatula", "stove", "saucer"]


def kitchen_boxes() -> dict[str, list]:
    mids = {}
    with urllib.request.urlopen(CLASSES) as f:
        for mid, name in csv.reader(io.TextIOWrapper(f, "utf-8")):
            if name in VOCAB:
                mids[mid] = VOCAB[name]
    images, bad = collections.defaultdict(list), set()
    with urllib.request.urlopen(BOXES) as f:
        rows = csv.reader(io.TextIOWrapper(f, "utf-8"))
        next(rows)
        for r in rows:
            if r[2] not in mids:
                continue
            iid, x0, x1, y0, y1, group, depiction = r[0], *map(float, r[4:8]), r[10], r[11]
            if group == "1" or depiction == "1":
                bad.add(iid)
                continue
            images[iid].append([mids[r[2]], x0, y0, x1, y1])
    for b in bad:
        images.pop(b, None)
    return images


def pick(images: dict[str, list], per_class: int, seed: int = 0) -> list[str]:
    by = collections.defaultdict(list)
    for iid, boxes in images.items():
        for c in {b[0] for b in boxes}:
            by[c].append(iid)
    rng, chosen, count = random.Random(seed), set(), collections.Counter()
    for c, ids in sorted(by.items(), key=lambda kv: len(kv[1])):
        rng.shuffle(ids)
        for iid in ids:
            if count[c] >= per_class:
                break
            if iid not in chosen:
                chosen.add(iid)
                count.update({b[0] for b in images[iid]})
    print("photos per object:", dict(count))
    return sorted(chosen)


def fetch(iid: str, path: Path) -> bool:
    if path.exists():
        return True
    for _ in range(3):
        try:
            data = urllib.request.urlopen(IMAGE.format(iid), timeout=30).read()
            img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
            s = 640 / max(img.shape[:2])
            if s < 1:
                img = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
            return cv2.imwrite(str(path), img, [cv2.IMWRITE_JPEG_QUALITY, 90])
        except Exception:   # noqa: BLE001 - retry, then give up on this photo
            continue
    return False


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--per-class", type=int, default=260)
    ap.add_argument("--val", type=int, default=300)
    a = ap.parse_args()
    out = Path(a.out)
    images = kitchen_boxes()
    ids = pick(images, a.per_class)
    random.Random(1).shuffle(ids)
    split = {"val": ids[:a.val], "train": ids[a.val:]}
    for s, part in split.items():
        (out / "images" / s).mkdir(parents=True, exist_ok=True)
        (out / "labels" / s).mkdir(parents=True, exist_ok=True)
        with cf.ThreadPoolExecutor(32) as ex:
            ok = list(ex.map(lambda i: fetch(i, out / "images" / s / f"{i}.jpg"), part))
        for iid, good in zip(part, ok):
            if not good:
                continue
            lines = [f"{NAMES.index(c)} {(x0 + x1) / 2:.6f} {(y0 + y1) / 2:.6f} {x1 - x0:.6f} {y1 - y0:.6f}"
                     for c, x0, y0, x1, y1 in images[iid]]
            (out / "labels" / s / f"{iid}.txt").write_text("\n".join(lines) + "\n")
        print(s, sum(ok), "photos")
    (out / "kitchen.yaml").write_text(f"path: {out.resolve()}\ntrain: images/train\nval: images/val\nnames:\n"
                                      + "".join(f"  {i}: {n}\n" for i, n in enumerate(NAMES)))
    print("wrote", out / "kitchen.yaml")


if __name__ == "__main__":
    main()
