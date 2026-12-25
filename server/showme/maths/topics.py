"""The topics: how to do each one, its equations, and examples. What they say is in topics_school.py, topics_more.py and
topics_advanced.py.

An example is a question that howto.answer() works out, or, where a computer algebra system has no say (a proof, a group), one
that is written out here with a check: a function that works the result out again. tests/test_maths.py runs every one of them.
"""
from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import lru_cache

from .tex import mathml

LEVELS = ("school", "college", "university")


@dataclass
class Example:
    problem: str                                    # words, with TeX between $ $
    steps: list[tuple[str, str]]
    answer: str
    check: Callable[[], bool]


@dataclass
class Topic:
    id: str
    title: str
    level: str
    how: list[str]
    equations: list[str]
    asks: list[str] = field(default_factory=list)
    examples: list[Example] = field(default_factory=list)
    words: str = ""                                 # other names people give it
    area: str = ""

    def card(self) -> dict:
        return {"id": self.id, "title": self.title, "level": self.level, "area": self.area}

    def to_dict(self) -> dict:
        return {**self.card(), "how": self.how, "equations": [mathml(e) for e in self.equations], "asks": self.asks,
                "examples": [{"problem": inline(e.problem), "steps": [{"say": s, "maths": mathml(t) if t else ""} for s, t in e.steps],
                              "answer": mathml(e.answer)} for e in self.examples]}


def inline(text: str) -> str:
    """HTML of a sentence with TeX between $ $."""
    from html import escape
    parts = text.split("$")
    return "".join(escape(p) if i % 2 == 0 else mathml(p).replace(' display="block"', "") for i, p in enumerate(parts))


def T(id: str, title: str, level: str, how: str, equations: list[str], asks=(), examples=(), words: str = "") -> Topic:
    return Topic(id, title, level, [h.strip() for h in how.split("|")], list(equations), list(asks), [Example(*e) for e in examples], words)


@lru_cache(1)
def areas() -> dict[str, list[Topic]]:
    from .topics_advanced import ADVANCED
    from .topics_more import MORE
    from .topics_school import SCHOOL
    out: dict[str, list[Topic]] = {}
    for part in (SCHOOL, MORE, ADVANCED):
        for name, ts in part.items():
            out[name] = out.get(name, []) + ts
    for name, ts in out.items():
        for t in ts:
            t.area = name
    return out


@lru_cache(1)
def by_id() -> dict[str, Topic]:
    return {t.id: t for ts in areas().values() for t in ts}


_STOP = set("how do to i the a an of in on for with and or is are what solve find work out calculate you we my me please show can does it this that explain teach learn about use using maths math".split())


def _stems(text: str) -> set[str]:
    out = set()
    for w in re.findall(r"[a-zà-ÿ]+", text.lower().replace("'s", "")):
        if w in _STOP or len(w) < 2:
            continue
        for a, b in (("isation", "is"), ("ization", "is"), ("ising", "is"), ("izing", "is"), ("ise", "is"), ("ize", "is"), ("ations", "at"), ("ation", "at"), ("ating", "at"), ("ate", "at"),
                     ("ies", "y"), ("ing", ""), ("es", ""), ("ed", ""), ("s", ""), ("e", "")):
            if w.endswith(a) and len(w) - len(a) > 2:
                w = w[: -len(a)] + b
                break
        out.add(w)
    return out


@lru_cache(1)
def _index() -> tuple[list[tuple[Topic, set[str], set[str], set[str]]], Counter]:
    rows = [(t, _stems(t.title), _stems(f"{t.title} {t.words} {t.id.replace('-', ' ')}"), _stems(t.area)) for ts in areas().values() for t in ts]
    return rows, Counter(w for _, _, known, _ in rows for w in known)


def search(text: str, most: int = 6) -> list[str]:
    """Ids of the topics a question is about, the best first. A word that few topics have counts for more."""
    rows, common = _index()
    asked = {w for w in _stems(text) if common[w] or any(w in area for *_, area in rows)}
    if not asked:
        return []
    scored = []
    for n, (t, title, known, area) in enumerate(rows):
        hit = sum(1 / common[w] ** 0.5 for w in asked & known)
        score = hit + 0.5 * hit * len(asked & title) / max(1, len(title)) + (title <= asked) + (2 if asked <= area else 0.3 * len(asked & area))
        if score:
            scored.append((-score, n, t.id))
    scored.sort()
    return [i for s, _, i in scored if s <= scored[0][0] * 0.5][:most]


def library() -> dict:
    """Everything the page needs, with the examples worked out. python -m showme.maths keeps it in library.json."""
    from .howto import answer
    return {"areas": list(areas()), "topics": [{**t.to_dict(), "solved": [answer(q)["work"] for q in t.asks]} for t in by_id().values()]}
