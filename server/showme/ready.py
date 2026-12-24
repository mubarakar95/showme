"""Tutorials a language model wrote, kept so that common questions need no model: they play at once, and also on a day when its free
allowance is used up.

evals/answers/ holds what the model really answered, word for word; evals/ready.json names the ones that were looked at step by step and
found right, with the words people ask for them by. They are put through the planner as it is today, so they get every improvement to it.
tools/bench_writer.py measures all the answers, the good and the bad.
"""
from __future__ import annotations

import functools
import json
from pathlib import Path

from . import planner, tutor

EVALS = Path(__file__).resolve().parents[2] / "evals"


def replay(answer: dict) -> dict:
    """The chat turn for a saved answer: {"question": ..., "asks": [{"ask": "plan", "text": ...}, ...]}."""
    said = {}
    for a in answer["asks"]:
        try:
            said.setdefault(a["ask"], []).append((a, planner.read(a["text"])))
        except ValueError:                                    # not JSON: it was asked again
            continue

    def call(prompt: str, schema: dict) -> dict:
        has = schema["properties"]
        kind = "plan" if "steps" in has else "describe" if "same_as" in has else "build" if "parts" in has else "change" if "change" in has else "fold"
        rows = said.get(kind, [])
        if kind == "plan":
            return rows[-1][1]
        if kind in ("build", "describe"):
            start = "Build: " if kind == "build" else "The thing: "
            return next(r for a, r in rows if f"{start}{a['name']} (" in prompt)      # none: the model was never asked, so it can't be drawn
        return max(((prompt.rfind(a["say"][:40]), i, r) for i, (a, r) in enumerate(rows) if a["say"][:40] in prompt), key=lambda x: x[:2])[2]
    return tutor.written(planner.write(answer["question"], call), [])


def answers() -> dict[str, dict]:
    return {p.stem: json.loads(p.read_text()) for p in sorted((EVALS / "answers").glob("*.json"))}


@functools.cache
def ready() -> list[dict]:
    """More for tutor.library(), each with the ``reply`` it comes with, and ``needs``: a request has to have one of these words. Empty when evals/ isn't there."""
    f = EVALS / "ready.json"
    out = []
    for r in json.loads(f.read_text()) if f.exists() else []:
        turn = replay(json.loads((EVALS / "answers" / f"{r['answer']}.json").read_text()))
        t = tutor.validate({**turn["tutorial"], "title": r["title"], "tags": r["tags"], "not_for": r.get("not_for"), "source": "model"})
        if turn["tutorial"].get("plain"):
            raise ValueError(f"{r['answer']} can't be drawn")
        out.append({**t, "needs": r.get("needs", []), "reply": tutor.written(t, [])["reply"]})
    return out
