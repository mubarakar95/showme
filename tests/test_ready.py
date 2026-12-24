"""Tutorials a model wrote that are kept (evals/, showme/ready.py)."""
import json
import sys
from pathlib import Path

import pytest

from showme import ready, tutor

ROOT = Path(__file__).resolve().parents[1]
ALL = [*tutor.library(), *ready.ready()]


def test_every_kept_tutorial_is_drawn_from_start_to_end():
    for t in ready.ready():
        assert t["source"] == "model" and "language model wrote it" in t["reply"] and not t.get("plain"), t["title"]
        assert not [s["say"] for s in t["steps"] if s.get("words")], t["title"]
        assert tutor.hazard(t["title"]) is None and tutor.match(t["title"], ALL, strict=True) == t


def test_kept_tutorials_only_answer_what_they_are_about():
    chosen = lambda q: (tutor.match(q, ALL, strict=True) or {}).get("title")
    for q, title in {"my ac is not cooling": "Clean the filters of an AC that isn't cooling", "clean my AC": "Clean the filters of an AC that isn't cooling", "water is dripping from my split ac": "Stop an AC dripping water indoors",
                     "AC won't turn on": "Get an AC to turn on again", "ac remote not working": "Change the batteries in an AC remote", "add more ram": "Add memory to a desktop computer", "make a paper plane": "Fold a paper aeroplane",
                     "clean my kitchen chimney": "Clean a kitchen chimney filter", "how do I open wine": "Open a wine bottle with a corkscrew"}.items():
        assert chosen(q) == title, q
    for q in ["refill the gas in my ac", "install a new ac", "clean the filter", "open a bottle", "french braid", "paint a car", "clean the mouse cage", "change my watch strap", "make a paper boat", "put oil in my car", "my laptop is hot",
              "remove a wine stain", "unclog a sink", "clean a cast iron pan"]:
        t = chosen(q)
        assert t is None or t not in {r["title"] for r in ready.ready()}, (q, t)


def test_a_common_question_needs_no_model():
    def model(message):
        raise AssertionError("asked")
    r = tutor.reply("my ac is not cooling", ask=model)
    assert r["tutorial"]["objects"][0]["name"] and "in 7 steps" in r["reply"] and "an AC that isn't" in r["reply"]


def test_a_saved_answer_that_was_never_given_is_said_in_words():
    plan = {"title": "Fix it", "objects": [{"name": "gizmo", "shape": "custom"}], "steps": [{"say": "Open the gizmo.", "action": "open", "uses": [], "target": "gizmo"}]}
    r = ready.replay({"question": "fix my gizmo", "asks": [{"ask": "plan", "text": "sorry"}, {"ask": "plan", "text": json.dumps(plan)}]})
    assert r["tutorial"]["plain"] and r["tutorial"]["steps"][0]["words"]


@pytest.mark.parametrize("name", list(ready.answers()))
def test_every_saved_answer_still_gives_a_tutorial(name):
    assert ready.replay(ready.answers()[name])["tutorial"]["steps"]


def test_no_more_steps_are_lost_than_when_it_was_last_measured():
    """After a change that is meant to draw more or fewer: python tools/bench_writer.py --json docs/WRITER_BENCHMARK.json"""
    sys.path.insert(0, str(ROOT / "tools"))
    import bench_writer
    was, now = json.loads((ROOT / "docs/WRITER_BENCHMARK.json").read_text()), bench_writer.measure(ready.answers())
    for k in ("answers", "steps_drawn", "answers_drawn_throughout", "things_ready_made"):
        assert now[k] >= was[k], (k, now["in_words"])
