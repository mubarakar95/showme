"""How often each step's spatial fact holds during that step, on saved scenes.

    python tools/fact_rates.py out/m_12_2.scenes.json.gz [...] [--out rates.json]

For each recipe step whose ``done_when`` is ``over`` or ``transfer``, and for
each recording, counts the frames inside the labelled step where

- ``seen``:  both objects are in view (and, for ``over``, the first is held),
  the most the geometry could ever see;
- ``fact``:  the fact itself holds (``is_over``; for a transfer, a hand over
  the target).

and the same share in the frames *outside* that step (how often the fact fires
when it should not). Replays through ``History``, so remembered holds count, as
they do in the app. Run it from two checkouts to compare two geometries.
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
from showme.cooking.engine import _hand_over, load_recipe  # noqa: E402
from showme.cooking.observe import History, is_over  # noqa: E402
from showme.cooking.session import scene_from_record  # noqa: E402


def frame_facts(s, kind: str, a: str, b: str) -> tuple[bool, bool]:
    A, B = s.named(a), s.named(b)
    if kind == "over":
        seen = any(o.held for o in A) and bool(B)
        return seen, any(is_over(x, y, s.hands) for x in A for y in B)
    seen = bool(s.hands) and bool(B)
    return seen, any(_hand_over(h, y) for h in s.hands for y in B)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scenes", nargs="+")
    ap.add_argument("--truth-dir", default=str(ROOT / "samples" / "cc4d"))
    ap.add_argument("--out")
    a = ap.parse_args()
    # step -> counters summed over recordings
    tot: dict = defaultdict(lambda: defaultdict(int))
    for p in a.scenes:
        d = json.load(gzip.open(p, "rt"))
        rid = Path(p).name.split(".")[0].split("_", 1)[1]
        truth = json.load(open(Path(a.truth_dir) / f"{rid}.json"))["steps"]
        steps = [(s.id, k, *s.done_when[k]) for s in load_recipe(d["recipe"]).steps
                 for k in ("over", "transfer") if k in s.done_when]
        hist = History()
        for r in d["scenes"]:
            sc = scene_from_record(r)
            hist.add(sc)
            s = hist.scenes[-1]
            for sid, kind, x, y in steps:
                span = truth.get(sid)
                inside = span is not None and span[0] <= s.t <= span[1]
                seen, fact = frame_facts(s, kind, x, y)
                c = tot[sid]
                c["kind"] = kind
                c["in" if inside else "out"] += 1
                if inside:
                    c["in_seen"] += seen
                    c["in_fact"] += fact
                else:
                    c["out_fact"] += fact
    res = {}
    print(f"{'step':8s} {'kind':9s} {'frames':>6s} {'seen':>6s} {'fact':>6s} {'fact outside':>13s}")
    for sid, c in tot.items():
        kind = c.pop("kind")
        r = {"kind": kind, "frames": c["in"], "seen": c["in_seen"] / max(c["in"], 1),
             "fact": c["in_fact"] / max(c["in"], 1), "fact_outside": c["out_fact"] / max(c["out"], 1)}
        res[sid] = r
        print(f"{sid:8s} {kind:9s} {c['in']:6d} {r['seen']:6.0%} {r['fact']:6.0%} {r['fact_outside']:13.1%}")
    if a.out:
        json.dump(res, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
