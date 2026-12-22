"""Run a recorded cooking video through the live pipeline, and score it.

  python tools/run_video.py samples/real-cooking/sandwich-1.mp4 --recipe sandwich \
      --truth samples/real-cooking/sandwich-1.json --out samples/real-cooking/out/sandwich-1

The same CookingSession the app uses (YOLOE detection about every 0.8 s,
MediaPipe hands every frame, optical flow, roles, holds, step tracker), with
the video's own timestamps as the clock. Detection runs in line rather than
in a background thread, so results are reproducible; live, they arrive about
0.1 s later (the tracker shifts them by the motion since), which this run
does not model.

Writes <out>.mp4 (what ShowMe saw: role boxes, held objects, hands, the
current step, alerts) and <out>.json (every event with its time; with
--truth, the score).

Truth file (times in seconds of the video; write it by watching the video):
  {"recipe": "sandwich",
   "steps": {"bread": [3.0, 7.5], "tomato_board": [9.0, 12.0], ...},   # when the action was done
   "mistakes": [["early", "cheese"]],                                    # what you did wrong on purpose
   "notes": "phone on a stack of books, kitchen light on"}
A step counts as recognised if ShowMe marks it done between its start and
5 s after its end. Alerts that are not a planted mistake (or one of its
consequences: a skipped step is also reported as order/skipped) count as
false alarms.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
from showme.cooking.engine import MISTAKES, load_recipe  # noqa: E402
from showme.cooking.session import CookingSession  # noqa: E402

LATE = 5.0   # s after the action's end that still counts as recognised
COLOURS = [(66, 135, 245), (60, 180, 75), (245, 130, 48), (145, 30, 180), (70, 240, 240), (240, 50, 230),
           (210, 245, 60), (250, 190, 212), (0, 128, 128), (170, 110, 40)]


def draw(frame: np.ndarray, reply: dict, session: CookingSession, t: float, alerts: list) -> np.ndarray:
    out = frame.copy()
    h, w = out.shape[:2]
    names = list(session.recipe.objects)
    for tr in reply["tracks"]:
        x0, y0, x1, y1 = (int(v * s) for v, s in zip(tr["box"], (w, h, w, h)))
        c = COLOURS[names.index(tr["name"]) % len(COLOURS)] if tr["name"] in names else (200, 200, 200)
        cv2.rectangle(out, (x0, y0), (x1, y1), c, 4 if tr["held"] else 2)
        label = tr["name"] + (" (held)" if tr["held"] else "")
        cv2.putText(out, label, (x0 + 3, max(14, y0 - 5)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, c, 2)
    for hd in reply["hands"]:
        px, py = int(hd["palm"][0] * w), int(hd["palm"][1] * h)
        for x, y in hd.get("points", []):
            cv2.circle(out, (int(x * w), int(y * h)), 2, (255, 255, 255), -1)
        cv2.circle(out, (px, py), 9, (0, 0, 255) if hd["grip"] else (255, 255, 255), 2)
    cur = session.tracker.current()
    bar = [f"t={t:5.1f}s  step: {cur.say if cur else 'finished'}",
           f"done: {', '.join(session.tracker.done) or '-'}"]
    cv2.rectangle(out, (0, 0), (w, 48), (0, 0, 0), -1)
    for i, line in enumerate(bar):
        cv2.putText(out, line[:110], (8, 18 + 22 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    recent = [a for a in alerts if t - a[0] < 3.0]
    if recent:
        cv2.rectangle(out, (0, h - 34), (w, h), (0, 0, 160), -1)
        cv2.putText(out, recent[-1][1][:110], (8, h - 11), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    return out


def score(truth: dict, done: dict[str, float], events: list[dict]) -> dict:
    steps = truth.get("steps", {})
    rec = {}
    for sid, (a, b) in steps.items():
        t = done.get(sid)
        rec[sid] = {"done_at": t, "action": [a, b], "recognised": t is not None and a - 1.0 <= t <= b + LATE,
                    "delay_from_start": None if t is None else round(t - a, 2)}
    planted = [tuple(m) for m in truth.get("mistakes", [])]
    alerts = [e for e in events if e["kind"] in MISTAKES or e["kind"] == "missing"]

    def explains(e, m):   # an alert is accounted for by a planted mistake, or is one of its consequences
        kind, key = m
        if key == e["step"] or key in e["objects"]:
            return True
        if kind in ("skip", "order"):   # a skipped/out-of-order step makes later steps look out of order
            return e["kind"] in ("order", "skipped", "early")
        return False

    caught = {f"{k}:{v}": any(e["kind"] in {"skip": ("order", "skipped")}.get(k, (k,)) and
                              (v == e["step"] or v in e["objects"]) for e in alerts) for k, v in planted}
    false = [e for e in alerts if not any(explains(e, m) for m in planted)]
    n = len(steps)
    return {"steps_recognised": sum(r["recognised"] for r in rec.values()), "steps": n, "per_step": rec,
            "mistakes_caught": caught, "false_alarms": false}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--recipe", required=True)
    ap.add_argument("--truth")
    ap.add_argument("--out", help="output path without extension (default: next to the video)")
    ap.add_argument("--width", type=int, default=960, help="frames are resized to this width, as a phone stream would be")
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--prompts-only", action="store_true", help="text prompts only, no kitchen-tuned class head")
    ap.add_argument("--conf", type=float, default=0.2, help="detector score threshold")
    ap.add_argument("--weights", default=None, help="detector weights (default: the app's, models/yoloe-11s-seg.pt)")
    ap.add_argument("--kitchen", default=None,
                    help="tuned class head to merge (default: models/kitchen-yoloe-11s.pt; must share --weights' features)")
    ap.add_argument("--ego", action="store_true",
                    help="the egocentric class head (models/ego-yoloe-11m.pt) on YOLOE-11m, by role id, with decoys")
    ap.add_argument("--class-conf", nargs="*", default=None, metavar="NAME=CONF",
                    help="per-class thresholds (default with --ego: EGO_CLASS_CONF, oil=0.1); the first egocentric "
                         "head, commit 0b9a4a2, given with --kitchen, needs none (--class-conf with no values)")
    ap.add_argument("--prompt-too", nargs="+", default=None,
                    help="with a tuned head: these objects keep their text-prompt rows too (e.g. knife plate)")
    ap.add_argument("--decoys", action="store_true",
                    help="keep the tuned head's non-recipe classes (spoon, bowl) as names no role binds to")
    ap.add_argument("--trace", action="store_true", help="also save, per frame, the roles seen and held")
    ap.add_argument("--contact", nargs="?", const="", default=None,
                    help="hand-object contact: finger contact picks the held object; with a path, the hand-state "
                         "classifier (models/hand-state.pt) decides holding instead of finger curl")
    ap.add_argument("--zoom", type=int, default=0, help="also detect in a crop of this size around each hand")
    ap.add_argument("--scenes", action="store_true",
                    help="also save every scene as perception gave it (<out>.scenes.json.gz) for tools/replay_scenes.py")
    a = ap.parse_args()

    from showme.scene.contact import Contact
    from showme.scene.hands import HandTracker
    from showme.scene.objects import EGO_CLASS_CONF, EGO_DETECTOR, ObjectDetector
    recipe = load_recipe(a.recipe)
    if a.ego:
        a.kitchen, a.decoys = a.kitchen or str(EGO_DETECTOR), True
        a.weights = a.weights or str(EGO_DETECTOR.parent / "yoloe-11m-seg.pt")
    class_conf = ({k: float(v) for k, v in (x.split("=") for x in a.class_conf)} if a.class_conf is not None else
                  EGO_CLASS_CONF if a.ego else None)
    cap = cv2.VideoCapture(a.video)
    if not cap.isOpened():
        sys.exit(f"cannot open {a.video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    clock = {"t": 0.0}
    session = CookingSession(recipe, ObjectDetector(recipe, conf=a.conf, **({"kitchen": a.kitchen} if a.kitchen else
                                                       {"kitchen": None} if a.prompts_only else {}),
                                                    **({"weights": a.weights} if a.weights else {}), decoys=a.decoys,
                                                    by_id=a.ego, union=set(a.prompt_too or ()),
                                                    class_conf=class_conf),
                             HandTracker(), clock=lambda: clock["t"], background=False,
                             contact=None if a.contact is None and not a.zoom else Contact(a.contact or None, a.zoom))
    if a.scenes:
        session.record = []
    out = Path(a.out) if a.out else Path(a.video).with_suffix("")
    out.parent.mkdir(parents=True, exist_ok=True)
    writer = None
    alerts: list[tuple[float, str]] = []
    trace: list = []
    seen = 0
    fast, detect = [], []
    t0 = time.perf_counter()
    i = -1
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        i += 1
        t = i / fps
        if t < a.start:
            continue
        if a.end is not None and t > a.end:
            break
        s = a.width / frame.shape[1]
        if s < 1:
            frame = cv2.resize(frame, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        clock["t"] = t - a.start
        reply = session.on_frame(frame)
        if a.trace:
            sc = session.history.scenes[-1]
            trace.append([round(clock["t"], 2), len(sc.hands), sum(h.grip for h in sc.hands),
                          sorted({o.name for o in sc.objects}), sorted({o.name for o in sc.objects if o.held})])
        fast.append(session.timings.get("fast", 0.0) - (session.timings.get("detect", 0.0) if session._last_detect == clock["t"] else 0.0))
        if session._last_detect == clock["t"]:
            detect.append(session.timings.get("detect", 0.0))
        for e in session.tracker.events[seen:]:
            if e.kind != "done":
                alerts.append((e.t, f"{e.kind.upper()}: {e.text}"))
        seen = len(session.tracker.events)
        if writer is None:
            writer = cv2.VideoWriter(str(out.with_suffix(".mp4")), cv2.VideoWriter_fourcc(*"mp4v"), fps,
                                     (frame.shape[1], frame.shape[0]))
        writer.write(draw(frame, reply, session, clock["t"], alerts))
        if session.error:
            print("error:", session.error, file=sys.stderr)
            session.error = None
    if writer is not None:
        writer.release()
    session.hands.close()
    events = [e.as_dict() for e in session.tracker.events]
    res = {"video": a.video, "recipe": a.recipe, "frames": i + 1, "fps": fps,
           "seconds": round((i + 1) / fps, 1), "done": {k: round(v, 2) for k, v in session.tracker.done.items()},
           "events": events, "finished": session.tracker.finished,
           "ms": {"fast_median": round(float(np.median(fast)), 1) if fast else None,
                  "detect_median": round(float(np.median(detect)), 1) if detect else None},
           "wall_seconds": round(time.perf_counter() - t0, 1)}
    if a.trace:
        res["trace"] = trace
    if a.truth:
        res["score"] = score(json.loads(Path(a.truth).read_text()), session.tracker.done, events)
    out.with_suffix(".json").write_text(json.dumps(res, indent=1))
    if a.scenes:
        import gzip
        with gzip.open(str(out) + ".scenes.json.gz", "wt") as f:
            json.dump({"recipe": a.recipe, "start": a.start, "scenes": session.record}, f)
    print(json.dumps({k: v for k, v in res.items() if k != "events"} | {"alerts": [x for x in alerts]}, indent=1))
    print("wrote", out.with_suffix(".mp4"), "and", out.with_suffix(".json"))


if __name__ == "__main__":
    main()
