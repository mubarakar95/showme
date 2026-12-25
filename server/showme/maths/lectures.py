"""Lectures at the board: every topic explained step by step, as a teacher would write it up and say it.

What only a person can write is in lectures/*.txt: the idea, why it works, and where people go wrong. The method, the worked
examples, a question to try and the formulas to remember come from the topic itself (library.json), so a lecture never shows an
answer that the solver or a check hasn't worked out.

  # fractions                                       the topic
  @idea                                             @idea, @why and @watch; a title of its own may follow
  The bottom says how big the parts are. || \\frac{3}{4}         what is said || what is written, in TeX
  Cut a bar in four. !! poly 0 0 4 0 4 1 0 1; …     … !! a drawing (chalk.py);  !+ adds to the last one
  Not a formula. || "Words on the board
  x Adding the bottoms is wrong. || …               in @watch: x is crossed out, v is ticked
  Ends in a colon:                                  the voice reads the formula out as well
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from html import unescape
from pathlib import Path

from .chalk import Picture
from .tex import mathml
from .words import sentence, spoken

HERE = Path(__file__).parent
TITLES = {"idea": "The idea", "why": "Why it works", "watch": "Watch out"}
PACE = 2.4                                          # words a second, for how long a lecture takes


class LectureError(ValueError):
    pass


@lru_cache(1)
def texts() -> dict[str, list[tuple[str, str, list[str]]]]:
    """Topic -> its parts: (kind, title, lines)."""
    out: dict[str, list] = {}
    for f in sorted((HERE / "lectures").glob("*.txt")):
        parts = None
        for n, line in enumerate(f.read_text().splitlines(), 1):
            line = line.strip()
            if line.startswith("# "):
                if line[2:] in out:
                    raise LectureError(f"{f.name}:{n}: {line[2:]} again")
                parts = out[line[2:]] = []
            elif line.startswith("@"):
                kind, _, title = line[1:].partition(" ")
                if kind not in TITLES:
                    raise LectureError(f"{f.name}:{n}: {line}")
                parts.append((kind, title or TITLES[kind], []))
            elif line:
                parts[-1][2].append(line)
    return out


@lru_cache(1)
def topics() -> dict[str, dict]:
    return {t["id"]: t for t in json.loads((HERE / "library.json").read_text())["topics"]}


def _step(say: str, maths: str = "", read: bool = False, **more) -> dict:
    voice = sentence(say)
    if maths and read and len((words := spoken(maths)).split()) < 40:
        voice = f"{voice.rstrip('.:')}: {words}."
    return {"say": say, **({"maths": maths} if maths else {}), **({"voice": voice} if voice != say else {}), **more}


def _written(lines: list[str]) -> list[dict]:
    steps: list[dict] = []
    picture, drawn = None, []

    def frame():
        if picture:
            w, h, marks = picture.marks()
            for s, m in zip(drawn, marks):
                s["draw"] = {"marks": m} | ({"w": w, "h": h} if s is drawn[0] else {})

    for line in lines:
        mark = {"x ": "wrong", "v ": "right"}.get(line[:2])
        say, sign, board = (p.strip() for p in (re.split(r"(?:^|\s)(\|\||!!|!\+)(?:\s|$)", line[2:] if mark else line, maxsplit=1) + ["", ""])[:3])
        say = say or {"wrong": "This is wrong:", "right": "This is right:"}.get(mark, "Written out:")
        more = {"mark": mark} if mark else {}
        if sign == "||" and board.startswith('"'):
            steps.append(_step(say, words=board[1:].strip(), **more))
        elif sign == "||":
            steps.append(_step(say, mathml(board), say.endswith(":"), **more))
        elif sign:
            steps.append(_step(say, **more))
            if sign == "!!":
                frame()
                picture, drawn = Picture(), []
            picture.add(board)
            drawn.append(steps[-1])
        else:
            steps.append(_step(say, **more))
    frame()
    return steps


def _plain(html: str) -> str:
    return unescape(re.sub(r"<[^>]+>", "", re.sub(r"<math.*?</math>", lambda m: spoken(m[0]), html)))


def _solved(problem: dict, work: dict, wait: bool = False) -> list[dict]:
    first = {**problem, **({"wait": True} if wait else {})}
    return [first, *(_step(s["say"], s["maths"], True) for s in work["steps"]), _step("So the answer is", work["answer"], True, answer=True)]


def lecture(id: str) -> dict:
    t = topics()[id]
    kinds: dict[str, list] = {}
    for kind, title, lines in texts()[id]:
        kinds.setdefault(kind, []).append({"title": title, "steps": _written(lines)})
    examples = [({"say": f"Let's work one out: {q}.", "voice": f"Let's work one out: {sentence(q)}.", "words": q}, w) for q, w in zip(t["asks"], t["solved"])]
    examples += [({"say": (said := _plain(e["problem"])), "voice": sentence(said), "problem": e["problem"]}, e) for e in t["examples"]]
    own = None
    if len(examples) > 1:                           # the last one the solver did is for the student
        own = examples.pop(len(t["asks"]) - 1 if len(t["asks"]) > 1 else -1)
    parts = [*kinds.get("idea", []), *kinds.get("why", []),
             {"title": "How to do it", "steps": [_step(h, words=h) for h in t["how"]]},
             *({"title": "An example" if i == 0 else "Another example", "steps": _solved(p, w)} for i, (p, w) in enumerate(examples[:2])),
             *kinds.get("watch", [])]
    if own:
        p, w = own
        parts.append({"title": "Your turn", "steps": _solved(p | {"say": "Now you. Stop here and try it on paper.", "voice": "Now you. Stop here and try it on paper."}, w, wait=True)})
    parts.append({"title": "Remember this", "steps": [_step("Keep this one." if i else "This is what to take away.", e, True) for i, e in enumerate(t["equations"])]})
    words = sum(len(s.get("voice", s["say"]).split()) + 2 for p in parts for s in p["steps"])
    return {"id": id, "title": t["title"], "area": t["area"], "level": t["level"], "minutes": max(1, round(words / PACE / 60)), "parts": parts}


@lru_cache(1)
def index() -> dict:
    """The library of lectures: courses in the order of the areas, each with its lectures in order."""
    courses: dict[str, list] = {}
    for id in topics():
        k = lecture(id)
        courses.setdefault(k["area"], []).append({f: k[f] for f in ("id", "title", "level", "minutes")})
    return {"courses": [{"title": a, "lectures": ls} for a, ls in courses.items()]}
