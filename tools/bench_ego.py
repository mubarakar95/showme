"""Object naming on head-camera test frames: text prompts alone vs the egocentric class head.

    python tools/bench_ego.py samples/ego/labels-test.jsonl /data/ego/frames [--out docs/EGO_DETECTOR.json]

The labels are boxes proposed by a third model (YOLOE-11m with broad kitchen prompts, tools/ego_proposals.py) and
named by eye on contact sheets (tools/ego_sheets.py), so neither detector under test chose which boxes are scored.
Objects the proposer missed are not labelled; a detection that lands on no labelled box is therefore not counted
either way (it may be a real object or a false alarm), and is reported separately.

For each labelled box and each detector, at the detector's own threshold:
  found      a detection of the right name overlaps it (IoU >= 0.5)
  misnamed   no right one, but a detection of another recipe object does (the error that fires wrong steps)
Decoy labels (spoon, bowl, container) have no right recipe name: any recipe name on one is a misnaming.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
from showme.cooking.engine import load_recipe  # noqa: E402
from showme.scene.objects import EGO_DETECTOR, ObjectDetector, iou  # noqa: E402

DECOYS = {"spoon", "bowl", "container"}


def detectors(recipe, conf: float) -> dict:
    m = str(ROOT / "models" / "yoloe-11m-seg.pt")
    return {"prompts (11m)": lambda: ObjectDetector(recipe, weights=m, conf=conf, kitchen=None),
            "ego head (11m)": lambda: ObjectDetector(recipe, weights=m, conf=conf, kitchen=EGO_DETECTOR, decoys=True,
                                                     by_id=True),
            "union (11m)": lambda: ObjectDetector(recipe, weights=m, conf=conf, kitchen=EGO_DETECTOR, decoys=True,
                                                  by_id=True, union=True)}


def score(records: list[dict], dets: dict[str, list], recipe_ids: set[str]) -> dict:
    per: dict[str, dict] = {}
    stray = 0
    for r in records:
        ds = [d for d in dets[r["frame"]] if d[0] in recipe_ids]
        for b in r["boxes"]:
            lab = b["label"]
            hit = [d for d in ds if iou(d[1], b["box"]) >= 0.5]
            p = per.setdefault(lab, {"n": 0, "found": 0, "misnamed": 0})
            p["n"] += 1
            if lab not in DECOYS and any(d[0] == lab for d in hit):
                p["found"] += 1
            elif hit:
                p["misnamed"] += 1
        stray += sum(1 for d in ds if all(iou(d[1], b["box"]) < 0.5 for b in r["boxes"]))
    obj = [k for k in per if k not in DECOYS]
    n = sum(per[k]["n"] for k in obj)
    return {"objects": {"n": n, "found": round(sum(per[k]["found"] for k in obj) / n, 3),
                        "misnamed": round(sum(per[k]["misnamed"] for k in obj) / n, 3)},
            "decoys": {"n": sum(per[k]["n"] for k in DECOYS if k in per),
                       "misnamed": round(sum(per[k]["misnamed"] for k in DECOYS if k in per)
                                         / max(1, sum(per[k]["n"] for k in DECOYS if k in per)), 3)},
            "per_label": {k: {**v, "found_rate": round(v["found"] / v["n"], 3),
                              "misnamed_rate": round(v["misnamed"] / v["n"], 3)} for k, v in sorted(per.items())},
            "unlabelled_detections": stray}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("labels")
    ap.add_argument("frames")
    ap.add_argument("--recipe", default="salad")
    ap.add_argument("--conf", type=float, default=0.15)
    ap.add_argument("--out")
    a = ap.parse_args()
    recipe = load_recipe(a.recipe)
    ids = set(recipe.objects)
    records = [json.loads(x) for x in open(a.labels)]
    res = {"frames": len(records), "conf": a.conf, "detectors": {}}
    for name, make in detectors(recipe, a.conf).items():
        det = make()
        dets = {r["frame"]: [(d.name, d.box, d.score) for d in det.detect(cv2.imread(str(Path(a.frames) / r["frame"])))]
                for r in records}
        res["detectors"][name] = s = score(records, dets, ids)
        print(f"{name:16s} objects n={s['objects']['n']} found {s['objects']['found']:.3f} "
              f"misnamed {s['objects']['misnamed']:.3f} | decoys n={s['decoys']['n']} misnamed "
              f"{s['decoys']['misnamed']:.3f} | unlabelled detections {s['unlabelled_detections']}")
    names = sorted({k for s in res["detectors"].values() for k in s["per_label"]})
    print(f"\n{'label':10s} {'n':>4s}" + "".join(f" {n[:14]:>14s} found/misnamed" for n in res["detectors"]))
    for k in names:
        row = [res["detectors"][n]["per_label"].get(k) for n in res["detectors"]]
        print(f"{k:10s} {row[0]['n']:4d}" + "".join(f" {r['found_rate']:>14.2f} / {r['misnamed_rate']:.2f}       "
                                                     for r in row))
    if a.out:
        json.dump(res, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
