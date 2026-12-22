"""Thin a dense held pass before labelling: every other non-empty region per recording, at most N boxes each.

    python tools/ego_thin.py samples/ego/proposals-held2.jsonl [--max-boxes 6]     # rewrites the file in place

The held2 pass (ego_proposals.py --held --every 1.5) gives 553 hand regions and 2,051 boxes, about twice what is
worth labelling by eye. Neighbouring regions 1.5 s apart mostly show the same thing, so every other one is kept, and
in each the small things come first: boxes whose prompt is a surface (plate, platter, sink, board) go last, then by
score. That turned 553 regions into 191 and 2,051 boxes into 836 (18 contact sheets).
"""
from __future__ import annotations

import argparse
import collections
import json

SURFACES = {"plate", "platter", "kitchen sink", "cutting board"}


def thin(records: list[dict], max_boxes: int = 6) -> list[dict]:
    out, seen = [], collections.Counter()
    for x in sorted(records, key=lambda x: (x["recording"], x["t"])):
        if not x["boxes"]:
            continue
        seen[x["recording"]] += 1
        if seen[x["recording"]] % 2 == 0:
            continue
        keep = sorted(x["boxes"], key=lambda b: (b["prompt"] in SURFACES, -b["score"]))[:max_boxes]
        out.append({**x, "boxes": sorted(keep, key=lambda b: -b["score"])})
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("proposals")
    ap.add_argument("--max-boxes", type=int, default=6)
    ap.add_argument("--out", default=None, help="default: rewrite the input")
    a = ap.parse_args()
    out = thin([json.loads(l) for l in open(a.proposals)], a.max_boxes)
    with open(a.out or a.proposals, "w") as f:
        for x in out:
            f.write(json.dumps(x) + "\n")
    print(len(out), "regions,", sum(len(x["boxes"]) for x in out), "boxes",
          dict(collections.Counter(x["step"] for x in out)))


if __name__ == "__main__":
    main()
