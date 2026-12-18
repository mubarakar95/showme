"""Generate realistic worked solutions, with and without mistakes.

Used for (a) text for composed handwriting and (b) synthetic benchmark pages
whose correct verdict is known.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

from ..reasoning.mathparse import parse_line
from ..reasoning.steps import next_step, review


@dataclass
class Worked:
    lines: list[str]
    first_error: int | None  # index of the planted mistake, if any


def _nz(rng: random.Random, lo: int, hi: int) -> int:
    v = 0
    while v == 0:
        v = rng.randint(lo, hi)
    return v


def _term(coef: int, x: str) -> str:
    return x if coef == 1 else f"-{x}" if coef == -1 else f"{coef}{x}"


def problem(rng: random.Random) -> str:
    kind = rng.random()
    x = rng.choice("xxxxxyab")
    if kind < 0.4:  # ax + b = c, with an integer answer
        a, sol, b = _nz(rng, -9, 12), rng.randint(-9, 15), _nz(rng, -20, 20)
        return f"{_term(a, x)} {'+' if b > 0 else '-'} {abs(b)} = {a * sol + b}"
    if kind < 0.6:  # k(x + b) = cx + d
        k, b, c, sol = rng.randint(2, 6), _nz(rng, -9, 9), rng.randint(1, 4), rng.randint(-6, 10)
        if c == k:
            c += 1
        d = k * (sol + b) - c * sol
        cx = _term(c, x)
        return f"{k}({x} {'+' if b > 0 else '-'} {abs(b)}) = {cx} {'+' if d >= 0 else '-'} {abs(d)}"
    if kind < 0.85:  # monic quadratic with integer roots
        r1, r2 = rng.randint(-7, 7), rng.randint(-7, 7)
        b, c = -(r1 + r2), r1 * r2
        bx = "" if b == 0 else (f" + {x}" if b == 1 else f" - {x}" if b == -1 else f" {'+' if b > 0 else '-'} {abs(b)}{x}")
        cc = "" if c == 0 else f" {'+' if c > 0 else '-'} {abs(c)}"
        return f"{x}^2{bx}{cc} = 0"
    a, b, c = rng.randint(2, 5), _nz(rng, -6, 6), rng.randint(1, 6)  # expression
    return f"{a}({x} {'+' if b > 0 else '-'} {abs(b)}) + {_term(c, x)}"


def _corrupt(line: str, rng: random.Random) -> str:
    """A typical slip: wrong sign, wrong arithmetic, or a dropped term."""
    digits = [i for i, ch in enumerate(line) if ch.isdigit()]
    signs = [i for i, ch in enumerate(line) if ch in "+-"]
    r = rng.random()
    if r < 0.5 and digits:
        i = rng.choice(digits)
        new = str((int(line[i]) + rng.choice([1, 2, 3, 6, 9])) % 10)
        return line[:i] + new + line[i + 1:]
    if r < 0.85 and signs:
        i = rng.choice(signs)
        return line[:i] + ("-" if line[i] == "+" else "+") + line[i + 1:]
    if digits:
        i = rng.choice(digits)
        return line[:i] + str(int(line[i]) + 1)[-1] + line[i + 1:]
    return line + "1"


def worked(rng: random.Random, p_mistake: float = 0.5, max_lines: int = 6) -> Worked:
    lines = [problem(rng)]
    cur = parse_line(lines[0])
    for _ in range(max_lines - 1):
        s = next_step(cur)
        if s is None or s.done:
            break
        lines.append(s.write)
        cur = parse_line(s.write)
    stop = rng.randint(1, len(lines))  # students are often mid-way through
    lines = lines[:stop]
    first_error = None
    if len(lines) > 1 and rng.random() < p_mistake:
        i = rng.randint(1, len(lines) - 1)
        for _ in range(6):
            bad = _corrupt(lines[i], rng)
            try:
                if review(lines[:i] + [bad]).first_error == i:
                    lines = lines[:i] + [bad]  # work after a slip would build on it; cut there
                    first_error = i
                    break
            except Exception:
                continue
    return Worked(lines, first_error)


def to_plain(line: str) -> str:
    """The recogniser's target format: no spaces (spacing in handwriting is
    unreliable), but word 'or' keeps a separator."""
    return line.replace(" or ", ";").replace(" ", "")
