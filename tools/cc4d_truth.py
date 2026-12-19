"""Turn CaptainCook4D step labels into a truth file for tools/run_video.py.

  python tools/cc4d_truth.py /path/to/annotations 12_17 --out samples/cc4d/12_17.json

CaptainCook4D (github.com/CaptainCook4D/annotations, MIT) labels each
recording's steps with start and end times; a step the cook left out has
time -1. Steps are matched to recipes/salad.json by their description.
Mistakes recorded: skipped steps, and steps started before a step the task
graph puts first.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

# CaptainCook4D step (verb before the dash, plus a word to tell the two seasonings apart) -> salad.json step
STEPS = {"rinse": "rinse", "dry": "dry", "slice": "slice", "place": "place", "add": "oil",
         "season:salt": "salt", "season:pepper": "pepper", "sprinkle": "cheese", "garnish": "garnish"}


def step_id(desc: str) -> str:
    verb = desc.split("-")[0].strip().lower()
    if verb == "season":
        verb += ":salt" if "salt" in desc.lower() else ":pepper"
    return STEPS[verb]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("annotations")
    ap.add_argument("recording")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    root = Path(a.annotations)
    rec = json.loads((root / "annotation_json" / "step_annotations.json").read_text())[a.recording]
    graph = json.loads((root / "task_graphs" / "tomatomozzarellasalad.json").read_text())
    local = {int(k): v for k, v in graph["steps"].items()}
    before: dict[str, set[str]] = {}
    for u, v in graph["edges"]:
        if local[u] not in ("START", "END") and local[v] not in ("START", "END"):
            before.setdefault(step_id(local[v]), set()).add(step_id(local[u]))
    steps, mistakes = {}, []
    for s in rec["steps"]:
        sid = step_id(s["description"])
        if s["start_time"] < 0:
            mistakes.append(["skip", sid])
        else:
            steps[sid] = [round(s["start_time"], 2), round(s["end_time"], 2)]
    for sid, (t, _) in steps.items():
        if any(p in steps and steps[p][0] > t for p in before.get(sid, ())):
            mistakes.append(["order", sid])
    out = {"recipe": "salad", "source": f"CaptainCook4D recording {a.recording} (GoPro 360p)",
           "steps": dict(sorted(steps.items(), key=lambda kv: kv[1][0])), "mistakes": mistakes,
           "labelled_errors": sum(s["has_errors"] for s in rec["steps"])}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=1))
    print(a.recording, len(steps), "steps", mistakes)


if __name__ == "__main__":
    main()
