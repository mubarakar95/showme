"""Benchmark kitchen perception on real photos (Open Images V7).

  python tools/bench_kitchen_vision.py /path/to/openimages --out docs/KITCHEN_VISION.md

The folder holds kitchen_eval.json / hands_eval.json ({image: [[class, x0, y0, x1, y1], ...]},
normalised boxes) and img/ (see docs/COOKING.md for how they were picked).

Objects: YOLOE prompted with ShowMe's kitchen vocabulary. Per class, recall at
the operating threshold (0.2) and AP50. Open Images labels are not
exhaustive (an unlabelled mug may really be there), so precision and AP are
lower bounds.
Hands: MediaPipe Hand Landmarker; a labelled hand counts as found when a
detected hand's palm centre falls inside its box. Images with at most two
hands (the model tracks two).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
from showme.scene.objects import iou  # noqa: E402

# Open Images class -> (ShowMe object, detector prompts)
VOCAB = {
    "Kitchen knife": "knife", "Knife": "knife", "Cutting board": "board", "Kettle": "kettle", "Teapot": "teapot",
    "Frying pan": "pan", "Wok": "pan", "Mug": "cup", "Coffee cup": "cup", "Bowl": "bowl", "Mixing bowl": "bowl",
    "Plate": "plate", "Jug": "jug", "Spoon": "spoon", "Tomato": "tomato", "Bread": "bread", "Cheese": "cheese",
    "Egg": "egg", "Bottle": "bottle", "Spatula": "spatula", "Gas stove": "stove", "Saucer": "saucer",
}
PROMPTS = {
    "knife": ["kitchen knife", "knife"], "board": ["cutting board"], "kettle": ["kettle"], "teapot": ["teapot"],
    "pan": ["frying pan", "saucepan", "wok"], "cup": ["cup", "mug"], "bowl": ["bowl"], "plate": ["plate"],
    "jug": ["jug"], "spoon": ["spoon"], "tomato": ["tomato"], "bread": ["bread"], "cheese": ["cheese"],
    "egg": ["egg"], "bottle": ["bottle"], "spatula": ["spatula"], "stove": ["gas stove", "stove"], "saucer": ["saucer"],
}


def ap50(scores_hits: list[tuple[float, bool]], n_true: int) -> float:
    if n_true == 0:
        return float("nan")
    s = sorted(scores_hits, key=lambda x: -x[0])
    tp = np.cumsum([h for _, h in s])
    fp = np.cumsum([not h for _, h in s])
    rec = tp / n_true
    prec = tp / np.maximum(tp + fp, 1)
    ap = 0.0
    for r in np.linspace(0, 1, 11):
        p = prec[rec >= r].max() if (rec >= r).any() else 0.0
        ap += p / 11
    return float(ap)


def bench_objects(data: Path, weights: Path, pe_cache: Path):
    import torch
    from ultralytics import YOLOE
    pairs = [(p, oid) for oid, ps in PROMPTS.items() for p in ps]
    model = YOLOE(str(weights))
    if model.model.model[-1].is_fused:   # fine-tuned: fixed classes, named by ShowMe object
        pairs = [(n, n) for n in model.names.values()]
    else:
        if pe_cache.exists():
            pe = torch.load(pe_cache)
        else:
            pe = model.get_text_pe([p for p, _ in pairs])
            torch.save(pe, pe_cache)
        model.set_classes([p for p, _ in pairs], pe)
    items = json.loads((data / "kitchen_eval.json").read_text())
    per = defaultdict(list)
    n_true = defaultdict(int)
    found = defaultdict(int)
    located = defaultdict(int)   # some box (any name) at IoU >= 0.5
    times = []
    for key, gts in items.items():
        img = cv2.imread(str(data / "img" / (key.replace("/", "_") + ".jpg")))
        h, w = img.shape[:2]
        s = 640 / max(h, w)
        img = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        h, w = img.shape[:2]
        t0 = time.perf_counter()
        r = model.predict(img, conf=0.05, imgsz=640, verbose=False)[0]
        times.append((time.perf_counter() - t0) * 1000)
        dets = defaultdict(list)
        for b, c, sc in zip(r.boxes.xyxy.tolist(), r.boxes.cls.tolist(), r.boxes.conf.tolist()):
            dets[pairs[int(c)][1]].append((sc, b))
        truth = defaultdict(list)
        for cls, x0, y0, x1, y1 in gts:
            if cls in VOCAB:
                truth[VOCAB[cls]].append([x0 * w, y0 * h, x1 * w, y1 * h])
        anyb = [b for b, sc in zip(r.boxes.xyxy.tolist(), r.boxes.conf.tolist()) if sc >= 0.2]
        for obj, gt in truth.items():
            located[obj] += sum(any(iou(b, g) >= 0.5 for b in anyb) for g in gt)
        for obj in PROMPTS:
            gt = truth.get(obj, [])
            n_true[obj] += len(gt)
            used = set()
            for sc, b in sorted(dets.get(obj, []), key=lambda x: -x[0]):
                best, j = 0.0, -1
                for k, g in enumerate(gt):
                    v = iou(b, g)
                    if k not in used and v > best:
                        best, j = v, k
                hit = best >= 0.5
                if hit:
                    used.add(j)
                    if sc >= 0.2:
                        found[obj] += 1
                if obj in truth or hit:   # only score classes labelled in this image
                    per[obj].append((sc, hit))
    rows = []
    for obj in PROMPTS:
        if n_true[obj] < 5:
            continue
        rows.append((obj, n_true[obj], found[obj] / n_true[obj], ap50(per[obj], n_true[obj]), located[obj] / n_true[obj]))
    return rows, float(np.median(times)), len(items)


def bench_hands(data: Path, model_path: Path):
    from showme.scene.hands import HandTracker
    items = json.loads((data / "hands_eval.json").read_text())
    ht = HandTracker(model_path)
    hit = tot = imgs = 0
    times = []
    for i, (key, gts) in enumerate(items.items()):
        if len(gts) > 2:
            continue
        img = cv2.imread(str(data / "img" / (key.replace("/", "_") + ".jpg")))
        h, w = img.shape[:2]
        s = 640 / max(h, w)
        img = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        h, w = img.shape[:2]
        t0 = time.perf_counter()
        ht._last_ms = -1
        hands, _ = ht.detect(img, i * 10.0)   # far-apart timestamps: each photo is a fresh scene
        times.append((time.perf_counter() - t0) * 1000)
        imgs += 1
        for _, x0, y0, x1, y1 in gts:
            tot += 1
            hit += any(x0 * w <= hd.palm[0] <= x1 * w and y0 * h <= hd.palm[1] <= y1 * h for hd in hands)
    ht.close()
    return hit, tot, imgs, float(np.median(times))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("--out", default=str(ROOT / "docs" / "KITCHEN_VISION.md"))
    ap.add_argument("--weights", nargs="+", default=[str(ROOT / "models" / "yoloe-11s-seg.pt")])
    args = ap.parse_args()
    data = Path(args.data)
    md = ["# Kitchen perception on real photos", "",
          "Generated by `tools/bench_kitchen_vision.py` on Open Images V7 (validation + test) photos. "
          "Open Images labels are not exhaustive, so AP50 is a lower bound.", ""]
    out = {}
    for wts in args.weights:
        name = Path(wts).stem
        rows, ms, n = bench_objects(data, Path(wts), data / f"pe_{name}.pt")
        out[name] = {"ms": ms, "rows": rows}
        print(name, f"{ms:.0f} ms", [(o, n_, round(r, 2), round(a, 2), round(l, 2)) for o, n_, r, a, l in rows], flush=True)
        md += [f"## Objects: {name} ({n} photos, {ms:.0f} ms per 640 px photo on CPU)", "",
               "| Object | Labelled | Recall @ 0.2 (right name) | Located, any name | AP50 (lower bound) |", "|---|---|---|---|---|"]
        md += [f"| {o} | {n_} | {r:.0%} | {l:.0%} | {a:.2f} |" for o, n_, r, a, l in rows]
        mean_r = np.mean([r[2] for r in rows])
        mean_l = np.mean([r[4] for r in rows])
        mean_a = np.nanmean([r[3] for r in rows])
        md += [f"| **mean** | | **{mean_r:.0%}** | **{mean_l:.0%}** | **{mean_a:.2f}** |", ""]
        out[name]["rows"] = [list(r) for r in rows]
        out[name]["mean_recall"], out[name]["mean_located"], out[name]["mean_ap50"] = float(mean_r), float(mean_l), float(mean_a)
    hit, tot, imgs, ms = bench_hands(data, ROOT / "models" / "hand_landmarker.task")
    print("hands", hit, tot, imgs, ms, flush=True)
    md += ["## Hands: MediaPipe Hand Landmarker", "",
           f"{imgs} photos with one or two labelled hands: **{hit}/{tot} hands found ({hit / max(tot, 1):.0%})**, "
           f"{ms:.0f} ms per 640 px photo on CPU.", "",
           "These are general web photos (hands small, partly hidden, gloved, far away). Hands in a cook's own "
           "view are large and close, which is the case the model is built for; that still needs measuring on real footage.", ""]
    out["hands"] = {"found": hit, "labelled": tot, "photos": imgs, "ms": ms}
    Path(args.out).write_text("\n".join(md))
    Path(args.out).with_suffix(".json").write_text(json.dumps(out, indent=1))
    print("wrote", args.out)


if __name__ == "__main__":
    main()
