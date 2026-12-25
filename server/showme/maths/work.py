"""One worked answer: steps a person can follow, each with a sentence and a line of maths."""
from __future__ import annotations

from dataclasses import dataclass, field

import sympy as sp

from .parse import MathsError
from .tex import mathml

N = sp.Symbol("n", integer=True)
MOST_STEPS = 24


def tex(x) -> str:
    return x if isinstance(x, str) else sp.latex(x, ln_notation=True, inv_trig_style="full", root_notation=True)


def eq(a, b) -> str:
    return f"{tex(a)} = {tex(b)}"


def nice(x: sp.Expr) -> str:
    """The value, and what it is roughly when that isn't plain to see."""
    x = sp.sympify(x)
    if x.is_number and x.is_finite and not x.is_Rational and not x.has(sp.I):
        return f"{tex(x)} \\approx {float(sp.N(x)):.4g}"
    return tex(x)


def either(items: list[str], word: str = "or") -> str:
    return f" \\text{{ {word} }} ".join(items)


def same(a, b) -> bool:
    """Equal as formulas, or as numbers at a few points when SymPy can't show it."""
    d = sp.sympify(a) - sp.sympify(b)
    if d == 0:
        return True
    free = sorted(d.free_symbols, key=str)
    hits = 0
    for k in range(8):
        at = {s: sp.Rational(7 * k + 3 + 5 * i, 11) for i, s in enumerate(free)}
        try:
            v = complex(sp.N(d.subs(at), 20))
            size = 1 + abs(complex(sp.N(sp.sympify(b).subs(at), 20)))
        except (TypeError, ValueError, ZeroDivisionError):
            continue
        if v != v:
            continue
        if abs(v) > 1e-7 * size:
            return False
        hits += 1
    return hits > 0 or sp.simplify(d) == 0


@dataclass
class Work:
    title: str
    topic: str                       # id in topics.py
    steps: list[tuple[str, str]] = field(default_factory=list)
    answer: str = ""                 # TeX
    value: object = None             # the answer as SymPy, for tests
    check: str = ""

    def step(self, say: str, maths="") -> "Work":
        line = tex(maths) if maths != "" else ""
        if not self.steps or self.steps[-1] != (say, line):
            self.steps.append((say, line))
        return self

    def done(self, answer, value=None, check: str = "") -> "Work":
        self.answer, self.value, self.check = tex(answer), answer if value is None else value, check
        return self

    def to_dict(self) -> dict:
        if not self.answer:
            raise MathsError("I couldn't finish that one.")
        steps = self.steps
        if len(steps) > MOST_STEPS:
            steps = [*steps[:MOST_STEPS - 1], ("The remaining steps go the same way.", "")]
        return {"title": self.title, "topic": self.topic, "steps": [{"say": s, "maths": mathml(t) if t else ""} for s, t in steps],
                "answer": mathml(self.answer), "check": self.check}
