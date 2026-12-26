"""Check a student's working line by line and work out the next step.

The checker is deliberately symbolic (SymPy), not a language model: it is
exact, explainable and free. A language model can later phrase the hints,
but whether a step is right is decided here.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import sympy as sp

from .mathparse import Line, ParseError, parse_line


# ---------------------------------------------------------------- formatting

def fmt(expr: sp.Expr) -> str:
    """Print like a student writes: 2x + 3, x^2, (x - 2)(x - 3)."""
    s = sp.sstr(expr, order="grlex")
    s = s.replace("**", "^")
    s = re.sub(r"(\d)\*(?=[a-z(])", r"\1", s)
    s = re.sub(r"\)\*\(", ")(", s)
    s = re.sub(r"([a-z])\*(?=[a-z(])", r"\1", s)
    s = re.sub(r"(?<=[\w)])([+\-])(?=[\w(])", r" \1 ", s)
    return s


def fmt_eq(lhs: sp.Expr, rhs: sp.Expr) -> str:
    return f"{fmt(lhs)} = {fmt(rhs)}"


def fmt_solutions(var: sp.Symbol, values) -> str:
    vals = sorted(values, key=lambda v: float(sp.re(v)))
    return " or ".join(f"{var} = {fmt(v)}" for v in vals)


# ---------------------------------------------------------------- semantics

def _free(line: Line) -> set[sp.Symbol]:
    if line.kind == "solutions":
        return {line.var}
    if line.kind == "equation":
        return (line.lhs - line.rhs).free_symbols
    return line.expr.free_symbols


def solution_set(line: Line, var: sp.Symbol):
    if line.kind == "solutions":
        return frozenset(line.values)
    sols = sp.solveset(sp.Eq(line.lhs, line.rhs), var, domain=sp.S.Reals)
    if isinstance(sols, sp.FiniteSet):
        return frozenset(sp.nsimplify(s) for s in sols)
    return sols  # e.g. Reals or EmptySet; compared structurally


def equivalent(a: Line, b: Line) -> bool:
    if a.kind == "expression" or b.kind == "expression":
        if a.kind != b.kind:
            return False
        return sp.simplify(a.expr - b.expr) == 0
    variables = _free(a) | _free(b)
    if len(variables) == 1:
        (var,) = variables
        return solution_set(a, var) == solution_set(b, var)
    if a.kind == "equation" and b.kind == "equation":
        # Several variables: equivalent if one side-difference is a non-zero
        # constant multiple of the other (true for linear equations).
        ratio = sp.simplify((a.lhs - a.rhs) / (b.lhs - b.rhs))
        return ratio.is_number and ratio != 0
    return False


def one_of(whole: Line, part: Line) -> frozenset | None:
    """The solutions of ``part`` when it gives some of those ``whole`` has, but not all: x = 2 after (x - 2)(x - 3) = 0.
    People write the solutions under each other, one to a line."""
    if "expression" in (whole.kind, part.kind) or len(_free(whole) | _free(part)) != 1:
        return None
    (var,) = _free(whole) | _free(part)
    every, some = solution_set(whole, var), solution_set(part, var)
    return some if isinstance(every, frozenset) and isinstance(some, frozenset) and some and some < every else None


def is_solved(line: Line) -> bool:
    if line.kind == "solutions":
        return True
    if line.kind == "equation":
        for side, other in ((line.lhs, line.rhs), (line.rhs, line.lhs)):
            if isinstance(side, sp.Symbol) and other.is_number:
                return True
    return False


# ---------------------------------------------------------------- next step

@dataclass
class Step:
    say: str            # the nudge, e.g. "Subtract 3 from both sides"
    write: str          # the line the student should write next
    done: bool = False


def _num(n: sp.Expr) -> str:
    return fmt(n)


def next_step(line: Line) -> Step | None:
    """Return the canonical next step for an equation or expression, or None
    if we do not know how to continue this kind of problem."""
    if line.kind == "solutions":
        return Step("Solved. Substitute back to check.", fmt_solutions(line.var, line.values), done=True)

    if line.kind == "expression":
        # Goal for an expression: brackets multiplied out and like terms collected.
        simp = sp.expand(line.expr)
        terms = len(sp.Add.make_args(line.expr))
        if needs_expanding(line.expr) or len(sp.Add.make_args(simp)) < terms:
            return Step("Expand and collect like terms", fmt(simp))
        return Step("Fully simplified.", fmt(simp), done=True)

    variables = _free(line)
    if len(variables) != 1:
        return None
    (x,) = variables
    lhs, rhs = line.lhs, line.rhs
    try:
        degree = sp.Poly(sp.expand(lhs - rhs), x).degree()
    except sp.PolynomialError:
        return None

    if is_solved(line):
        return Step("Solved. Substitute back to check.", fmt_eq(lhs, rhs), done=True)

    if degree == 1:
        return _linear_step(lhs, rhs, x)
    if degree == 2:
        return _quadratic_step(lhs, rhs, x)
    return None


def needs_expanding(e: sp.Expr) -> bool:
    """True if the student wrote brackets that multiply out, e.g. 3(x - 2)."""
    for node in sp.preorder_traversal(e):
        if isinstance(node, sp.Mul) and any(isinstance(a, sp.Add) for a in node.args):
            return True
        if isinstance(node, sp.Pow) and isinstance(node.base, sp.Add) and node.exp.is_Integer and node.exp > 0:
            return True
    return False


def _factored(expr: sp.Expr) -> str:
    """Factor with brackets ordered by root, so (x - 2)(x - 3) not (x - 3)(x - 2)."""
    coeff, factors = sp.factor_list(expr)
    def root_key(f):
        r = sp.solve(f[0])
        return float(r[0]) if r and r[0].is_real else 0.0
    out = "" if coeff == 1 else ("-" if coeff == -1 else fmt(coeff))
    for f, k in sorted(factors, key=root_key):
        body = fmt(f)
        piece = body if (isinstance(f, sp.Symbol) and not out and k == 1) else f"({body})"
        out += piece + (f"^{k}" if k > 1 else "")
    return out


def _linear_step(lhs, rhs, x) -> Step:
    if needs_expanding(lhs) or needs_expanding(rhs):
        el, er = sp.expand(lhs), sp.expand(rhs)
        return Step("Expand the brackets", fmt_eq(el, er))
    el, er = sp.expand(lhs), sp.expand(rhs)
    la, lb = el.coeff(x, 1), el.coeff(x, 0)
    ra, rb = er.coeff(x, 1), er.coeff(x, 0)
    if ra != 0:
        if la == 0:  # unknown only on the right: swap sides
            return Step("Swap the two sides", fmt_eq(er, el))
        term = fmt(ra * x)
        verb = f"Subtract {term} from" if ra > 0 else f"Add {fmt(-ra * x)} to"
        return Step(f"{verb} both sides", fmt_eq((la - ra) * x + lb, rb))
    if lb != 0:
        verb = f"Subtract {_num(lb)} from" if lb > 0 else f"Add {_num(-lb)} to"
        return Step(f"{verb} both sides", fmt_eq(la * x, rb - lb))
    if la != 1:
        return Step(f"Divide both sides by {_num(la)}", fmt_eq(x, sp.nsimplify(rb / la)))
    return Step("Solved. Substitute back to check.", fmt_eq(x, rb), done=True)


def _quadratic_step(lhs, rhs, x) -> Step:
    if rhs != 0:
        return Step("Move everything to one side", fmt_eq(sp.expand(lhs - rhs), 0))
    factored = sp.factor(lhs)
    if needs_expanding(lhs) and isinstance(lhs, sp.Mul) or (isinstance(lhs, sp.Pow) and lhs.exp == 2):
        sols = sp.solveset(lhs, x, sp.S.Reals)
        return Step("Set each bracket equal to zero", fmt_solutions(x, sols))
    if isinstance(factored, (sp.Mul, sp.Pow)):
        return Step("Factor the left side", f"{_factored(lhs)} = 0")
    sols = sp.solveset(lhs, x, sp.S.Reals)
    if isinstance(sols, sp.FiniteSet) and sols:
        return Step("Use the quadratic formula", fmt_solutions(x, sols))
    return Step("No real solutions: check the discriminant b^2 - 4ac", fmt_eq(lhs, rhs), done=True)


# ---------------------------------------------------------------- whole page

@dataclass
class LineResult:
    index: int
    text: str
    status: str  # "ok" | "error" | "unreadable" | "start"
    note: str = ""


@dataclass
class Review:
    lines: list[LineResult] = field(default_factory=list)
    first_error: int | None = None
    solved: bool = False
    next: Step | None = None          # what comes after the last correct line
    fix: Step | None = None           # what the wrong line should have been

    def to_dict(self) -> dict:
        def step(s):
            return None if s is None else {"say": s.say, "write": s.write, "done": s.done}
        return {
            "lines": [vars(l) for l in self.lines],
            "first_error": self.first_error,
            "solved": self.solved,
            "next": step(self.next),
            "fix": step(self.fix),
        }


def review(texts: list[str]) -> Review:
    """Check a list of working lines, top to bottom."""
    out = Review()
    parsed: list[Line | None] = []
    for t in texts:
        try:
            parsed.append(parse_line(t))
        except ParseError:
            parsed.append(None)

    last_good: Line | None = None
    parts: list[tuple[Line, frozenset]] = []      # since last_good: lines that each give some of its solutions
    for i, (text, line) in enumerate(zip(texts, parsed)):
        if line is None:
            out.lines.append(LineResult(i, text, "unreadable", "I could not read this line"))
            continue
        if last_good is None:
            out.lines.append(LineResult(i, text, "start"))
            last_good = line
            continue
        try:
            ok = equivalent(last_good, line)
        except Exception:
            ok = False
        some = None
        if not ok:
            try:
                some = one_of(last_good, line)
            except Exception:
                some = None
        if ok:
            out.lines.append(LineResult(i, text, "ok"))
            last_good, parts = line, []
        elif some:
            out.lines.append(LineResult(i, text, "ok"))
            parts.append((line, some))
        else:
            out.lines.append(LineResult(i, text, "error", "This line does not follow from the one before"))
            if out.first_error is None:
                out.first_error = i
                out.fix = next_step(last_good)
            # Stop checking after the first mistake: later lines build on it.
            for j in range(i + 1, len(texts)):
                out.lines.append(LineResult(j, texts[j], "unchecked"))
            break

    if out.first_error is None and parts:
        (var,), every = _free(parts[0][0]), frozenset().union(solution_set(last_good, *_free(parts[0][0])))
        done = frozenset().union(*(s for line, s in parts if is_solved(line)))
        open_ = next((line for line, s in parts if not s <= done), None)
        out.solved = done == every
        if out.solved:
            out.next = Step("Solved. Substitute back to check.", fmt_solutions(var, every), done=True)
        elif open_ is not None:
            out.next = next_step(open_)
        else:
            left = every - done
            out.next = Step("Find the other solution" if len(left) == 1 else "Find the other solutions", fmt_solutions(var, left))
    elif out.first_error is None and last_good is not None:
        out.solved = is_solved(last_good) or (
            last_good.kind == "expression" and (s := next_step(last_good)) is not None and s.done
        )
        out.next = next_step(last_good)
    return out
