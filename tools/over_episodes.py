"""Runs where "over" holds only by overlap (camera looking down), inside vs outside the step.

    python tools/over_episodes.py out/c_12_*.scenes.json.gz [--truth-dir samples/cc4d] > episodes.json

For each "over" step (a, b) of the recipe and each recording: runs of frames (gaps up to 0.3 s, at least 0.5 s
long) where a is held, b is seen, the boxes overlap by OVERLAP or more and the front-view test fails. A run is
"in" if it overlaps the labelled step (from 1 s before to 5 s after it). Per run, candidate cues for a stricter test:
palm-to-object gap (hand sizes), object and palm speed (hand sizes per s), spread of the object's centre, change of
its box shape (log aspect range), hand roll range (knuckle line over hand size, from landmarks), overlap, duration.
Prints the runs as JSON; docs/VIEW_GEOMETRY.md summarises them.
"""
import argparse, gzip, json, sys, math
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
import numpy as np
from showme.cooking.engine import load_recipe
from showme.cooking.observe import History, overlap, OVERLAP
from showme.cooking.session import scene_from_record


def front(a, b):
    ax = a.centre[0]; lo, hi = b.box[0] - 0.2 * b.w, b.box[2] + 0.2 * b.w
    return lo <= ax <= hi and a.centre[1] < b.centre[1] and a.box[3] <= b.box[1] + 0.6 * b.h

def inside(p, box, m=0.0):
    w, h = box[2] - box[0], box[3] - box[1]
    return box[0] - m * w <= p[0] <= box[2] + m * w and box[1] - m * h <= p[1] <= box[3] + m * h

ap = argparse.ArgumentParser()
ap.add_argument('scenes', nargs='+')
ap.add_argument('--truth-dir', default=str(ROOT / 'samples' / 'cc4d'))
args = ap.parse_args()
rows = []
for p in args.scenes:
    d = json.load(gzip.open(p, 'rt'))
    rid = Path(p).name.split('.')[0].split('_', 1)[1]
    truth = json.load(open(Path(args.truth_dir) / f'{rid}.json'))['steps']
    steps = [(s.id, *s.done_when['over']) for s in load_recipe(d['recipe']).steps if 'over' in s.done_when]
    h = History()
    runs = {sid: [] for sid, _, _ in steps}
    cur = {sid: None for sid, _, _ in steps}
    for r in d['scenes']:
        h.add(scene_from_record(r)); s = h.scenes[-1]
        for sid, a, b in steps:
            best = None
            for x in s.named(a):
                for y in s.named(b):
                    if x.track == y.track or not x.held: continue
                    if front(x, y): continue
                    ov = overlap(x.box, y.box)
                    if ov >= OVERLAP and (best is None or ov > best[0]): best = (ov, x, y)
            if best is None:
                if cur[sid] and s.t - cur[sid]['t'][-1] > 0.3:
                    runs[sid].append(cur[sid]); cur[sid] = None
                continue
            ov, x, y = best
            hs = s.hands
            # nearest hand to the held object
            hd = min(hs, key=lambda q: math.dist(q.palm, x.centre)) if hs else None
            e = cur[sid] or {'t': [], 'ov': [], 'c': [], 'wh': [], 'palm_in': [], 'size': [], 'tw': [], 'th': [],
                             'xin': [], 'state': [], 'roll': [], 'palm': [], 'gap': []}
            e['t'].append(s.t); e['ov'].append(ov); e['c'].append(x.centre); e['wh'].append((x.w, x.h))
            e['palm_in'].append(None if hd is None else inside(hd.palm, y.box))
            e['size'].append(None if hd is None else hd.size)
            e['tw'].append(y.w); e['th'].append(y.h)
            e['xin'].append(inside(x.centre, y.box))
            e['state'].append(None if hd is None else hd.state)
            e['palm'].append(None if hd is None else hd.palm)
            if hs:
                def gap(q):
                    dx = max(x.box[0] - q.palm[0], 0, q.palm[0] - x.box[2]); dy = max(x.box[1] - q.palm[1], 0, q.palm[1] - x.box[3])
                    return math.hypot(dx, dy) / max(q.size, 1.0)
                e['gap'].append(min(gap(q) for q in hs))
            else:
                e['gap'].append(None)
            e['roll'].append(None if hd is None or hd.points is None else
                             float(np.linalg.norm(hd.points[5] - hd.points[17])) / max(hd.size, 1.0))
            cur[sid] = e
    for sid, a, b in steps:
        if cur[sid]: runs[sid].append(cur[sid])
        span = truth.get(sid)
        for e in runs[sid]:
            t0, t1 = e['t'][0], e['t'][-1]
            dur = t1 - t0
            if dur < 0.5: continue
            ins = span is not None and t1 >= span[0] - 1 and t0 <= span[1] + 5
            sizes = [v for v in e['size'] if v] or [40.0]
            hsz = float(np.median(sizes))
            c = np.array(e['c']); t = np.array(e['t'])
            path = float(np.sum(np.linalg.norm(np.diff(c, axis=0), axis=1))) / hsz / max(dur, 1e-6)   # hand sizes per s
            spread = float(np.linalg.norm(c.std(axis=0))) / hsz
            wh = np.array(e['wh']); ar = wh[:, 0] / np.maximum(wh[:, 1], 1)
            pin = [v for v in e['palm_in'] if v is not None]
            rel = float(np.median(np.array(e['wh']).prod(axis=1) / (np.array(e['tw']) * np.array(e['th']))))
            rows.append({'rid': rid, 'step': sid, 'in': ins, 't0': round(t0, 1), 'dur': round(dur, 1),
                         'ov': round(float(np.median(e['ov'])), 2), 'xin': round(float(np.mean(e['xin'])), 2),
                         'palm_in': round(float(np.mean(pin)), 2) if pin else None,
                         'speed': round(path, 2), 'spread': round(spread, 2),
                         'ar_range': round(float(np.log(ar.max() / ar.min())), 2), 'rel_area': round(rel, 3),
                         'gap': (lambda v: round(float(np.median(v)), 2) if v else None)([g for g in e['gap'] if g is not None]),
                         'no_hand': round(sum(g is None for g in e['gap']) / len(e['gap']), 2),
                         'roll_range': (lambda v: round(max(v) - min(v), 2) if len(v) > 2 else None)([x for x in e['roll'] if x is not None]),
                         'hold_share': (lambda v: round(sum(x == 'hold' for x in v) / len(v), 2) if v else None)([x for x in e['state'] if x]),
                         'palm_speed': (lambda v: round(float(np.sum(np.linalg.norm(np.diff(np.array(v), axis=0), axis=1))) / hsz / max(dur, 1e-6), 2) if len(v) > 2 else None)([x for x in e['palm'] if x is not None])})
json.dump(rows, sys.stdout, indent=0)
