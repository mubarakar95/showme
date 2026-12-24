"""How much of what a language model really answered can be drawn: python tools/bench_writer.py [--json docs/WRITER_BENCHMARK.json]

Puts the saved answers in evals/answers/ through today's planner. No model is asked, so it is free, takes seconds and always gives the same
result: a change to the planner that loses a picture shows up here. The planner was improved while looking at these very questions, so this
guards against going backwards; it doesn't say how the next new question will go (docs/GUIDE.md has that, from questions never seen before).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
from showme import ready  # noqa: E402


def measure(answers: dict[str, dict]) -> dict:
    steps = drawn = whole = things = made = 0
    words = {}
    for name, a in answers.items():
        t = ready.replay(a)["tutorial"]
        lost = [s["say"] for s in t["steps"] if s.get("words")]
        steps, drawn, whole = steps + len(t["steps"]), drawn + len(t["steps"]) - len(lost), whole + (not lost)
        things, made = things + len(t["objects"]), made + sum(o["shape"] != "custom" or bool(o.get("made")) for o in t["objects"])
        if lost:
            words[name] = lost
    return {"answers": len(answers), "steps": steps, "steps_drawn": drawn, "answers_drawn_throughout": whole, "things": things, "things_ready_made": made, "in_words": words}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    r = measure(ready.answers())
    print(f"{r['answers']} answers: {r['steps_drawn']} of {r['steps']} steps drawn ({r['steps_drawn'] / r['steps']:.1%}), {r['answers_drawn_throughout']} answers drawn throughout, "
          f"{r['things_ready_made']} of {r['things']} things ready-made")
    for n, lost in r["in_words"].items():
        print(f"  {n}: {len(lost)} in words: {lost[0]}")
    if a.json:
        a.json.write_text(json.dumps(r, indent=1) + "\n")
