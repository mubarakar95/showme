"""Benchmark role binding: does the step tracker survive a detector that
mixes up look-alike objects?

  python tools/bench_roles.py --seeds 10 --out docs/ROLES_BENCHMARK.md

Simulated cooks (showme/cooking/sim.py, standard noise) are turned into
detections every 0.8 s, as in the live session, and each detection is given
the wrong name with probability p. Wrong names are not random: each object
has one look-alike from its family (pan/jug/cup, tea/milk/sugar,
bread/cheese, plate/board), as the real benchmark showed (kettles read as
jugs). Detections then go through the real path: ObjectTracker, optionally
RoleBinder, then the step tracker. Between detections boxes are moved by the
true motion (a stand-in for optical flow).

Modes:
  per-detection  each name tracked separately (ShowMe before role binding)
  votes          one track per object, named by its votes over time
  votes+roles    plus one role per object, best evidence first
  full           plus "found_on" context (whatever rests on the stove is the pan)

Scores, on clean cooks: naming accuracy (shown objects whose name is right),
objects shown twice under one role, steps recognised, false alarms per cook.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
from showme.cooking.engine import MISTAKES, StepTracker, load_recipe  # noqa: E402
from showme.cooking.observe import History, Scene, Holds  # noqa: E402
from showme.cooking.sim import Noise, Plan, perform  # noqa: E402
from showme.scene.objects import Detection, ObjectTracker, iou  # noqa: E402
from showme.scene.roles import RoleBinder  # noqa: E402

FAMILIES = [{"pan", "jug", "cup", "kettle", "teapot", "bowl"}, {"tea", "milk", "sugar"}, {"bread", "cheese"},
            {"plate", "board"}]
MODES = ["per-detection", "votes", "votes+roles", "full"]
DETECT_EVERY = 0.8   # s, as in the live session


def lookalikes(recipe, rng) -> dict[str, str]:
    out = {}
    for oid in recipe.objects:
        fam = next((f for f in FAMILIES if oid in f), set())
        others = sorted(fam & set(recipe.objects) - {oid})
        if others:
            out[oid] = rng.choice(others)
    return out


def cook(recipe, seed: int, p: float, mode: str) -> dict:
    run = perform(recipe, Plan(), seed=seed, noise=Noise())
    rng = random.Random(seed * 31 + int(p * 100))
    alike = lookalikes(recipe, rng)
    tracker = ObjectTracker(vote=mode != "per-detection")
    binder = None
    if mode in ("votes+roles", "full"):
        binder = RoleBinder(recipe, tracker, context=0.5 if mode == "full" else 0.0)
    st, hist = StepTracker(recipe), History()
    shown = right = dup = frames = 0
    held: set[int] = set()
    holds = Holds(fixed=recipe.fixed())
    last_det = -1e9
    for i, sc in enumerate(run.scenes):
        world = run.world[i][1]
        if i:
            prev = run.world[i - 1][1]
            for tr in tracker.tracks:   # stand-in for optical flow: follow the true object under the box
                best = max(prev, key=lambda n: iou(tr.box, prev[n]))
                if iou(tr.box, prev[best]) > 0.3:
                    d = [a - b for a, b in zip(world[best], prev[best])]
                    tr.box = tuple(a + m for a, m in zip(tr.box, d))
        if sc.t - last_det >= DETECT_EVERY - 1e-6:   # as live: flow first, then match this frame's detections
            last_det = sc.t
            dets = []
            for o in sc.objects:
                name = alike[o.name] if o.name in alike and rng.random() < p else o.name
                dets.append(Detection(name, o.box, max(o.score, 0.6) if o.track != 999 else o.score))
            tracker.update(dets, sc.t, None)
            if binder:
                binder.observe(held)
        objs = tracker.objects()
        held = holds.update(objs, sc.hands, sc.t)
        if binder:
            objs = binder.apply(objs)
        scene = Scene(sc.t, objs, sc.hands)
        hist.add(scene)
        st.update(hist)
        frames += 1
        names = [o.name for o in objs]
        dup += len(names) - len(set(names))
        for o in objs:
            shown += 1
            true = max(world, key=lambda n: iou(o.box, world[n]))
            right += iou(o.box, world[true]) > 0.3 and true == o.name
    found = sum(sid in st.done for sid in run.truth_done)
    return {"shown": shown, "right": right, "dup": dup, "frames": frames, "steps": len(run.truth_done),
            "found": found, "alarms": sum(e.kind in MISTAKES or e.kind == "missing" for e in st.events)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--levels", type=float, nargs="+", default=[0.0, 0.2, 0.35, 0.5, 0.65])
    ap.add_argument("--out", default=str(ROOT / "docs" / "ROLES_BENCHMARK.md"))
    a = ap.parse_args()
    res = {}
    for rid in ["chai", "sandwich"]:
        r = load_recipe(rid)
        for p in a.levels:
            for mode in MODES:
                tot: dict[str, int] = {}
                for seed in range(a.seeds):
                    for k, v in cook(r, 2000 + seed, p, mode).items():
                        tot[k] = tot.get(k, 0) + v
                row = {"naming": tot["right"] / max(1, tot["shown"]), "dup_per_frame": tot["dup"] / tot["frames"],
                       "steps": tot["found"] / tot["steps"], "alarms": tot["alarms"] / a.seeds}
                res[f"{rid}/{p}/{mode}"] = row
                print(rid, p, f"{mode:14s}", {k: round(v, 3) for k, v in row.items()}, flush=True)
    md = ["# Role binding: simulated cooks with a detector that mixes up look-alikes", "",
          "Generated by `tools/bench_roles.py` (method in the script's docstring). Standard perception noise, "
          f"{a.seeds} clean cooks per recipe and level; each detection gets its object's look-alike name with "
          "probability p. Detection every 0.8 s, as live.", "",
          "| Recipe | p (wrong name) | Mode | Shown objects named right | Duplicate roles per frame | Steps recognised | False alarms per cook |",
          "|---|---|---|---|---|---|---|"]
    for key, row in res.items():
        rid, p, mode = key.split("/")
        md.append(f"| {rid} | {float(p):.0%} | {mode} | {row['naming']:.1%} | {row['dup_per_frame']:.2f} | "
                  f"{row['steps']:.1%} | {row['alarms']:.1f} |")
    Path(a.out).write_text("\n".join(md) + "\n")
    Path(a.out).with_suffix(".json").write_text(json.dumps(res, indent=1))
    print("wrote", a.out)


if __name__ == "__main__":
    main()
