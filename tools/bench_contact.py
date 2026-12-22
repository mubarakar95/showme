"""Which recipe object is this hand holding? Scored on hand crops labelled by eye.

    python tools/bench_contact.py <crops dir> <videos dir> [--recipe salad] [--weights yoloe-11m-seg.pt]
        [--conf 0.15] [--state models/hand-state.pt] [--out docs/CONTACT_BENCHMARK.json]

Crops come from ``tools/hand_crops.py`` (``meta.jsonl``) with labels in
``labels.json``: one letter per crop (see LETTERS; ``u`` = can't tell, not
scored). Detections for each frame are cached next to the crops.

Methods (each answers one recipe object, or none):
  palm      what ShowMe did: a gripping hand holds the smallest box under its palm
  fingers   the box the fingers are in, with large boxes (a platter the hand
            rests over) counted only if the fingers wrap its edge; none if no
            box touches the fingers
  +state    either of the above, but only when the hand-state classifier says
            "holding" (``--state``)
  +crop     detections also from a zoomed crop around the hand
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "server"))
from showme.cooking.engine import load_recipe  # noqa: E402
from showme.scene import contact  # noqa: E402
from showme.scene.hands import hand_from_points  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
LETTERS = {"k": "knife", "m": "tomato", "p": "plate", "o": "oil", "s": "salt", "e": "pepper", "g": "seasoning",
           "c": "cheese", "w": "towel", "b": "board", "x": None, "f": None, "t": None}


def file_hash(path) -> str:
    return hashlib.md5(Path(path).read_bytes()).hexdigest()[:8]


def frames(video: Path, times: list[float]):
    cap = cv2.VideoCapture(str(video))
    for t in sorted(times):
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, f = cap.read()
        if ok:
            yield t, f


def detect_all(meta, videos: Path, det, cache: Path, zoom: int) -> dict:
    if cache.exists():
        return json.load(open(cache))
    out: dict = {}
    by = collections.defaultdict(list)
    for m in meta:
        by[m["video"]].append(m)
    for v, ms in by.items():
        times = sorted({m["t"] for m in ms})
        for t, f in frames(videos / f"{v}_360p.mp4", times):
            key = f"{v}@{t}"
            out[key] = [[d.name, list(d.box), d.score] for d in det.detect(f)]
            for m in ms:
                if m["t"] != t:
                    continue
                x0, y0, x1, y1 = m["box"]
                crop = contact.cut(f, m["box"], zoom)
                s = (x1 - x0) / zoom
                out[f"{m['file']}#crop"] = [[d.name, [x0 + d.box[0] * s, y0 + d.box[1] * s, x0 + d.box[2] * s,
                                                      y0 + d.box[3] * s], d.score] for d in det.detect(crop)]
    json.dump(out, open(cache, "w"))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("crops")
    ap.add_argument("videos")
    ap.add_argument("--recipe", default="salad")
    ap.add_argument("--weights", default=str(ROOT / "models" / "yoloe-11m-seg.pt"))
    ap.add_argument("--conf", type=float, default=0.15)
    ap.add_argument("--kitchen", help="tuned class head to merge (e.g. models/ego-yoloe-11m.pt)")
    ap.add_argument("--crop-kitchen", help="another head for the zoomed hand crops only (run_video.py --crop-kitchen); "
                                           "the whole frame keeps --kitchen")
    ap.add_argument("--decoys", action="store_true", help="keep the head's non-recipe classes as decoys")
    ap.add_argument("--by-id", action="store_true", help="the head's classes are role ids (the egocentric head)")
    ap.add_argument("--zoom", type=int, default=320)
    ap.add_argument("--state", help="hand-state classifier weights")
    ap.add_argument("--class-conf", nargs="+", default=[], metavar="NAME=CONF",
                    help="per-class thresholds, e.g. oil=0.1 (the egocentric head's: EGO_CLASS_CONF)")
    ap.add_argument("--prompt-too", nargs="+", default=[], metavar="OBJECT",
                    help="keep the text-prompt rows for these objects next to the head's (run_video.py --prompt-too)")
    ap.add_argument("--out")
    a = ap.parse_args()
    class_conf = {k: float(v) for k, v in (x.split("=") for x in a.class_conf)}
    src = Path(a.crops)
    meta = [json.loads(line) for line in open(src / "meta.jsonl")]
    labels = json.load(open(src / "labels.json"))
    recipe = load_recipe(a.recipe)
    fixed = recipe.fixed()
    def run(kitchen):
        # the cache is named after the head file and a hash of it: one file name has held several heads
        head = f"-{Path(kitchen).stem}-{file_hash(kitchen)}{'-decoys' if a.decoys else ''}" if kitchen else ""
        head += "".join(f"-{k}{v:g}" for k, v in sorted(class_conf.items()))
        head += "".join(f"-prompt-{o}" for o in sorted(a.prompt_too))
        cache = src / f"dets-{Path(a.weights).stem}{head}-{a.conf}.json"
        det = None
        if not cache.exists():
            from showme.scene.objects import ObjectDetector
            det = ObjectDetector(recipe, weights=a.weights, conf=a.conf, kitchen=kitchen, decoys=a.decoys,
                                 by_id=a.by_id, class_conf=class_conf, union=set(a.prompt_too) or False)
        return detect_all(meta, Path(a.videos), det, cache, a.zoom)

    dets = run(a.kitchen)
    if a.crop_kitchen:
        crops = run(a.crop_kitchen)
        dets = {k: (crops[k] if k.endswith("#crop") else v) for k, v in dets.items()}

    state = {}
    if a.state:
        clf = contact.HandState(a.state)
        t0 = time.perf_counter()
        for m in meta:
            state[m["file"]] = clf.predict(cv2.imread(str(src / m["file"])))
        state_ms = (time.perf_counter() - t0) * 1000 / len(meta)

    def objs(m, crop: bool):
        ds = dets.get(f"{m['video']}@{m['t']}", []) + (dets.get(f"{m['file']}#crop", []) if crop else [])
        return [(n, tuple(b), s) for n, b, s in ds if n not in fixed]

    methods = {}
    for crop in (False, True):
        for gate in ("grip", "state", None) if a.state else ("grip", None):
            for how in ("palm", "fingers"):
                name = how + ("+crop" if crop else "") + {"grip": "", "state": "+state", None: " (no gate)"}[gate]
                methods[name] = (how, crop, gate)

    rows = []
    for m in meta:
        y = labels.get(m["file"], "u")
        if y == "u":
            continue
        pts = np.array(m["points"], np.float32)
        hand = hand_from_points(pts)
        r = {"file": m["file"], "video": m["video"], "label": LETTERS[y], "letter": y}
        for name, (how, crop, gate) in methods.items():
            if gate == "grip" and not hand.grip:
                r[name] = None
            elif gate == "state" and state[m["file"]] != "hold":
                r[name] = None
            elif how == "palm":
                r[name] = contact.palm_choice(objs(m, crop), hand)
            else:
                r[name] = contact.finger_choice(objs(m, crop), pts)
            if r[name] not in recipe.objects:   # a decoy (spoon, bowl): no role, so nothing recipe-wise in hand
                r[name] = None
        rows.append(r)

    res = {"n": len(rows), "methods": {}}
    held = [r for r in rows if r["label"] is not None]
    empty = [r for r in rows if r["label"] is None]
    print(f"{len(rows)} crops: {len(held)} holding a recipe object, {len(empty)} not (free, touching, other thing)")
    print(f"{'method':28s} {'all':>6s} {'object right':>13s} {'none right':>11s}")
    for name in methods:
        acc = np.mean([r[name] == r["label"] for r in rows])
        obj = np.mean([r[name] == r["label"] for r in held])
        non = np.mean([r[name] is None for r in empty])
        per = {o: round(float(np.mean([r[name] == o for r in held if r["label"] == o])), 3)
               for o in sorted({r["label"] for r in held})}
        per_none = {k: round(float(np.mean([r[name] is None for r in empty if r["letter"] == k])), 3) for k in "xft"}
        res["methods"][name] = {"all": round(float(acc), 3), "object": round(float(obj), 3),
                                "none": round(float(non), 3), "per_object": per, "per_none": per_none}
        print(f"{name:28s} {acc:6.3f} {obj:13.3f} {non:11.3f}")
    # holding or not, whatever the object (x = some other thing in hand counts as holding)
    truth = {r["file"]: {"f": "free", "t": "touch"}.get(r["letter"], "hold") for r in rows}
    grip = {m["file"]: "hold" if hand_from_points(np.array(m["points"])).grip else "free" for m in meta}
    preds = {"finger curl (old)": grip} | ({"hand-state classifier": state} if a.state else {})
    res["state"] = {}
    print(f"\n{'holding or not':28s} {'hold':>6s} {'free':>6s} {'touch':>6s} {'bal.acc':>8s} {'not-hold right':>15s}")
    for name, p in preds.items():
        rec = {c: float(np.mean([p[f] == c for f in truth if truth[f] == c])) for c in contact.STATES}
        bin_ = {c: float(np.mean([(p[f] == "hold") == (c == "hold") for f in truth if (truth[f] == "hold") == (c == "hold")]))
                for c in ("hold", "free")}
        res["state"][name] = {"recall": {c: round(v, 3) for c, v in rec.items()},
                              "balanced_accuracy": round(float(np.mean(list(rec.values()))), 3),
                              "hold_vs_not": {"hold": round(bin_["hold"], 3), "not_hold": round(bin_["free"], 3)}}
        print(f"{name:28s} {rec['hold']:6.3f} {rec['free']:6.3f} {rec['touch']:6.3f} {np.mean(list(rec.values())):8.3f}"
              f" {bin_['free']:15.3f}")
    res["state_counts"] = dict(collections.Counter(truth.values()))
    if a.state:
        res["state_ms_per_crop"] = round(state_ms, 2)
    if a.out:
        json.dump(res, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
