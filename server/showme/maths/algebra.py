"""Equations, inequalities, systems and rearranging, one step at a time."""
from __future__ import annotations

import itertools

import sympy as sp

from .parse import MathsError
from .work import N, Work, either, eq, nice, same, tex

REL = {"<": sp.Lt, "<=": sp.Le, ">": sp.Gt, ">=": sp.Ge}
LE, GE = r"\le", r"\ge"
SIGN = {"<": "<", "<=": r"\le", ">": ">", ">=": r"\ge"}


def unknown(*exprs) -> sp.Symbol:
    free = set().union(*(sp.sympify(e).free_symbols for e in exprs))
    if not free:
        raise MathsError("There is no unknown to find in that.")
    return min(free, key=lambda s: ("xyztnuvwabc".find(s.name) % 99, s.name))


def _poly(e: sp.Expr, x: sp.Symbol) -> sp.Poly | None:
    try:
        p = sp.Poly(sp.expand(e), x)
    except sp.PolynomialError:
        return None
    return p if not any(c.has(x) for c in p.all_coeffs()) else None


def _real_first(values) -> list:
    return sorted(values, key=lambda v: (not v.is_real, float(sp.re(sp.N(v))), float(sp.im(sp.N(v)))))


def _holds(lhs, rhs, x, v) -> bool:
    try:
        a, b = (complex(sp.N(s.subs(x, v), 20)) for s in (lhs, rhs))
        return abs(a - b) < 1e-7 * (1 + abs(a))
    except (TypeError, ValueError):
        return False


def _finish(w: Work, lhs, rhs, x, values: list, numeric: bool = False) -> Work:
    good = [v for v in values if v.has(N) or _holds(lhs, rhs, x, v)]
    lost = [v for v in values if v not in good]
    if lost:
        w.step("Put each value back in the first equation. This one doesn't fit, so it is left out", either([eq(x, v) for v in lost], "and"))
    if not good:
        return w.done(r"\text{no solution}", [])
    show = [f"{x} \\approx {tex(sp.N(v, 6))}" if numeric else f"{x} = {tex(v)}" if v.has(N) else f"{x} = {nice(v)}" for v in good]
    tail = r" \quad (n = 0, \pm 1, \pm 2, \dots)" if any(v.has(N) for v in good) else ""
    return w.done(either(show) + tail, good, "" if tail else "Each answer was put back into the equation, and both sides agree.")


def crossings(f: sp.Expr, x: sp.Symbol, most: int = 6) -> list:
    """Where f changes sign between -20 and 20, found by looking: no algebra, so it can check the algebra."""
    fn, found, last = sp.lambdify(x, f, "math"), [], None
    for k in range(-400, 401):
        a = k / 20 + 0.0123
        try:
            v = float(fn(a))
        except (ValueError, ZeroDivisionError, OverflowError, TypeError):
            last = None
            continue
        if last and last[1] * v < 0:
            try:
                r = sp.nsolve(f, x, (last[0], a), solver="bisect", tol=1e-18, maxsteps=200)
                if abs(sp.N(f.subs(x, r))) < 1e-6:
                    found.append(r)
            except (ValueError, ZeroDivisionError, TypeError):
                pass
            if len(found) == most:
                break
        last = (a, v)
    return found


def _complete(f, x, values: list) -> bool:
    """Whether every real root that can be seen is among the answers."""
    known = [complex(sp.N(v.subs(N, k))) for v in values for k in (range(-25, 26) if v.has(N) else (0,))]
    return all(any(abs(complex(r) - v) < 1e-6 for v in known) for r in crossings(f, x))


def equation(lhs: sp.Expr, rhs: sp.Expr, x: sp.Symbol | None = None) -> Work:
    """Solved by rule where there is one. What the rules give is compared with what looking finds, so a lost root is never
    called no solution."""
    x = x or unknown(lhs, rhs)
    w = _by_rule(lhs, rhs, x)
    if isinstance(w.value, list) and (lhs - rhs).free_symbols == {x} and w.topic != "numerical-methods" and not _complete(lhs - rhs, x, w.value):
        return _search(Work("Solve an equation", "linear-equations").step("Start with the equation", eq(lhs, rhs)), lhs, rhs, x)
    return w


def _by_rule(lhs: sp.Expr, rhs: sp.Expr, x: sp.Symbol) -> Work:
    if not (lhs - rhs).has(x):
        raise MathsError(f"There is no {x} in that equation.")
    if sp.simplify(lhs - rhs) != 0 and (lhs - rhs).free_symbols != {x}:
        return rearrange(lhs, rhs, x)
    w = Work("Solve an equation", "linear-equations").step("Start with the equation", eq(lhs, rhs))
    if sp.simplify(lhs - rhs) == 0:
        return w.done(r"\text{true for every value of } " + str(x), sp.S.Complexes)
    p = _poly(lhs - rhs, x)
    if p is not None:
        return _polynomial(w, lhs, rhs, x, p)
    den = sp.lcm([sp.fraction(sp.together(t))[1] for t in (lhs, rhs)])
    if den.has(x) and (_poly(den, x) is not None):
        return _rational(w, lhs, rhs, x, den)
    for a, b in ((lhs, rhs), (rhs, lhs)):
        if a.count(x) == 1 and not b.has(x):
            values = peel(w, a, b, x)
            if values is not None:
                w.title, w.topic = _kind(a, x)
                return _finish(w, lhs, rhs, x, values)
    return _hidden(w, lhs, rhs, x) or _root(w, lhs, rhs, x) or _logs(w, lhs, rhs, x) or _search(w, lhs, rhs, x)


def _kind(e: sp.Expr, x: sp.Symbol) -> tuple[str, str]:
    if e.has(sp.sin, sp.cos, sp.tan):
        return "Solve a trigonometric equation", "trig-equations"
    if e.has(sp.log):
        return "Solve a logarithmic equation", "logarithms"
    if e.has(sp.exp) or any(p.exp.has(x) for p in e.atoms(sp.Pow)):
        return "Solve an exponential equation", "exponential-equations"
    if e.has(sp.Abs):
        return "Solve a modulus equation", "modulus"
    return "Solve an equation", "radical-equations"


def _polynomial(w: Work, lhs, rhs, x, p: sp.Poly) -> Work:
    d = p.degree()
    if d == 1:
        a, b = sp.expand(lhs), sp.expand(rhs)
        if (a, b) != (lhs, rhs):
            w.step("Multiply out the brackets and tidy each side", eq(a, b))
        (la, lb), (ra, rb) = ((s.coeff(x, 1), s.coeff(x, 0)) for s in (a, b))
        if ra != 0:
            w.step(f"Bring the {x} terms to one side", eq((la - ra) * x + lb, rb))
        if lb != 0:
            w.step(("Subtract the number" if lb > 0 else "Add the number") + " to leave the unknown term alone", eq((la - ra) * x, rb - lb))
        k = la - ra
        if k != 1:
            w.step("Divide both sides by the number in front", eq(x, (rb - lb) / k))
        return _finish(w, lhs, rhs, x, [(rb - lb) / k])
    e = p.as_expr()
    if p.LC() < 0:
        e, p = sp.expand(-e), -p
    w.title, w.topic = ("Solve a quadratic equation", "quadratic-equations") if d == 2 else ("Solve a polynomial equation", "polynomials")
    if eq(e, 0) != eq(lhs, rhs):
        w.step("Move everything to one side, so that it equals zero", eq(e, 0))
    f = sp.factor(e)
    if d == 2:
        a, b, c = p.all_coeffs()
        disc = b**2 - 4 * a * c
        if b == 0:
            w.step("Get the square alone", eq(x**2, -c / a))
            w.step("Take the square root of both sides, plus and minus", f"{x} = \\pm {tex(sp.sqrt(-c / a))}")
        elif isinstance(f, (sp.Mul, sp.Pow)) and len(sp.factor_list(e)[1]) + (sp.factor_list(e)[1][0][1] > 1) > 1:
            w.step("Factorise: find two numbers that multiply to the last term and add to the middle one", eq(f, 0))
            w.step("A product is zero only when one of its factors is zero", either([eq(g, 0) for g, _ in sp.factor_list(e)[1]]))
        else:
            w.step("It doesn't factorise, so use the quadratic formula", f"{x} = \\frac{{-b \\pm \\sqrt{{b^2 - 4ac}}}}{{2a}}")
            w.step("Work out the discriminant", f"b^2 - 4ac = ({tex(b)})^2 - 4({tex(a)})({tex(c)}) = {tex(disc)}")
            if disc < 0:
                w.step("It is negative, so there are no real solutions: the two roots are complex", f"\\sqrt{{{tex(disc)}}} = {tex(sp.sqrt(disc))}")
            w.step("Put the numbers in", f"{x} = \\frac{{{tex(-b)} \\pm {tex(sp.sqrt(disc))}}}{{{tex(2 * a)}}}")
        return _finish(w, lhs, rhs, x, _real_first(sp.roots(p)))
    factors = [(g, k) for g, k in sp.factor_list(e)[1]]
    if len(factors) > 1 or factors[0][1] > 1:
        w.step("Factorise. Try small whole numbers: each one that gives zero is a root, and gives a factor", eq(f, 0))
        w.step("A product is zero only when one of its factors is zero", either([eq(g, 0) for g, _ in factors]))
    exact = sp.roots(p)
    if sum(exact.values()) == d and all(len(str(v)) < 60 for v in exact):
        if len(factors) == 1 and factors[0][1] == 1:
            w.step("Take roots. A polynomial has as many roots as its degree, some of them complex", f"\\text{{degree }} {d}")
        return _finish(w, lhs, rhs, x, _real_first(exact))
    w.step("There is no tidy formula for these roots, so find them with Newton's method", r"x_{k+1} = x_k - \frac{f(x_k)}{f'(x_k)}")
    return _finish(w, lhs, rhs, x, _real_first([r for r in p.nroots(n=20)]), numeric=True)


def _rational(w: Work, lhs, rhs, x, den) -> Work:
    w.title, w.topic = "Solve an equation with fractions", "algebraic-fractions"
    w.step("The bottom of a fraction can't be zero, so note what is not allowed", f"{tex(sp.factor(den))} \\ne 0")
    a, b = (sp.expand(sp.cancel(s * den)) for s in (lhs, rhs))
    w.step("Multiply both sides by the common denominator", eq(a, b))
    if sp.expand(a - b) == 0:
        return w.done(r"\text{true wherever both sides have a value}", sp.S.Complexes)
    if not (a - b).has(x):
        return w.done(r"\text{no solution}", [])
    inner = equation(a, b, x)
    w.steps += inner.steps[1:]
    values = inner.value if isinstance(inner.value, list) else []
    return _finish(w, lhs, rhs, x, [v for v in values])


def peel(w: Work, e: sp.Expr, r: sp.Expr, x: sp.Symbol) -> list | None:
    """The unknown stands in one place: undo what was done to it, from the outside in. None when something can't be undone."""
    if e == x:
        return [r]

    def go(say, inner, values):
        w.step(say, either([eq(inner, v) for v in values]))
        out = []
        for v in values:
            got = peel(w, inner, v, x)
            if got is None:
                return None
            out += [g for g in got if g not in out]
        return out
    number = r.is_number
    if isinstance(e, sp.Add):
        c, rest = e.as_independent(x, as_Add=True)
        neg = c.could_extract_minus_sign()
        return go(f"{'Add' if neg else 'Subtract'} the part without {x} {'to' if neg else 'from'} both sides", rest, [sp.simplify(r - c)])
    if isinstance(e, sp.Mul):
        c, rest = e.as_independent(x, as_Add=False)
        if c != 1:
            return go(f"Divide both sides by what multiplies the part with {x}", rest, [sp.simplify(r / c)])
        return None
    if isinstance(e, sp.Pow) and e.base.has(x) and e.exp.has(x):                # x^x
        return None
    if isinstance(e, sp.exp) or (isinstance(e, sp.Pow) and e.exp.has(x)):
        base, g = (sp.E, e.exp) if isinstance(e, sp.exp) else (e.base, e.exp)
        if number and not r.is_positive:
            w.step("A positive number to any power is positive, so this can't happen", eq(e, r))
            return []
        return go("Take logarithms of both sides: the power comes down in front", g, [sp.simplify(sp.log(r) / sp.log(base))])
    if isinstance(e, sp.Pow):
        g, k = e.base, e.exp
        if k == -1:
            return [] if r == 0 else go("Turn both sides upside down", g, [1 / r])
        if k.is_Integer:
            if k < 0:
                return go("Turn both sides upside down", g ** -k, [1 / r])
            if k % 2 == 0:
                if number and r.is_negative:
                    w.step("The square of a real number is never negative, so there is no real solution", eq(e, r))
                    return []
                root = sp.root(r, k)
                return go("Take the root of both sides, plus and minus", g, [root] if root == 0 else [-root, root])
            return go("Take the root of both sides", g, [sp.real_root(r, k) if number else sp.root(r, k)])
        if k.is_Rational:
            if number and r.is_negative and k.q % 2 == 0:
                w.step("A square root is never negative, so this can't happen", eq(e, r))
                return []
            return go("Square both sides" if k == sp.Rational(1, 2) else f"Raise both sides to the power {1 / k}", g, [sp.simplify(r ** (1 / k))])
        return None
    f, g = e.func, e.args[0] if e.args else None
    if f is sp.log:
        return go("Undo the logarithm: raise e to both sides", g, [sp.simplify(sp.exp(r))])
    if f is sp.Abs:
        if number and r.is_negative:
            w.step("A modulus is never negative, so this can't happen", eq(e, r))
            return []
        return go("What is inside can be that far from zero on either side", g, [r] if r == 0 else [-r, r])
    if f in (sp.sin, sp.cos, sp.tan):
        if number and f is not sp.tan and abs(sp.N(r)) > 1:
            w.step(f"{f.__name__} stays between -1 and 1, so this can't happen", eq(e, r))
            return []
        a = {sp.sin: sp.asin, sp.cos: sp.acos, sp.tan: sp.atan}[f](r)
        if f is sp.tan:
            return go("Tangent repeats every half turn", g, [a + sp.pi * N])
        two = [a, sp.pi - a] if f is sp.sin else [a, -a]
        why = "Sine is the same at an angle and at a half turn minus it" if f is sp.sin else "Cosine is the same at an angle and at its opposite"
        values = list(dict.fromkeys(sp.expand(v + 2 * sp.pi * N) for v in two))
        return go(why + ", and repeats every full turn", g, values if two[0] != two[1] else values[:1])
    back = {sp.asin: sp.sin, sp.acos: sp.cos, sp.atan: sp.tan, sp.sinh: sp.asinh, sp.tanh: sp.atanh}
    if f in back:
        return go("Apply the opposite function to both sides", g, [back[f](r)])
    if f is sp.cosh:
        return go("Apply the opposite function, plus and minus", g, [-sp.acosh(r), sp.acosh(r)])
    return None


def _hidden(w: Work, lhs, rhs, x) -> Work | None:
    """A polynomial in something else, such as e^x or sin x."""
    e = sp.expand(lhs - rhs)
    for old, new in ((sp.cos(x)**2, 1 - sp.sin(x)**2), (sp.sin(x)**2, 1 - sp.cos(x)**2), (sp.cos(2 * x), 1 - 2 * sp.sin(x)**2),
                     (sp.sin(2 * x), 2 * sp.sin(x) * sp.cos(x)), (None, None)):
        t = sp.expand(e.subs(old, new)) if old is not None else e
        inner = [g for g in (sp.sin(x), sp.cos(x), sp.tan(x), sp.exp(x), sp.log(x), sp.sqrt(x), sp.Abs(x), *(p for p in t.atoms(sp.Pow) if p.exp == x)) if t.has(g)]
        for g in inner:
            u = sp.Symbol("u")
            s = t.subs(g, u)
            if g.is_Pow and g.exp == x:                       # 4^x as (2^x)^2
                s = sp.expand(t.replace(lambda q: q.is_Pow and q.exp.has(x), lambda q, g=g: u ** sp.simplify(sp.log(q.base) * q.exp / (x * sp.log(g.base)))))
            p = _poly(s, u) if not s.has(x) else None
            if p is None or p.degree() < 1:
                continue
            w.title, w.topic = _kind(e, x)
            if t != e:
                w.step("Use an identity, so that only one function is left", eq(t, 0))
            w.step("It is a polynomial in disguise. Call the repeated part u", f"u = {tex(g)}, \\quad {tex(p.as_expr())} = 0")
            roots = [r for r in sp.roots(p) if r.is_real]
            if not roots:
                return w.done(r"\text{no real solution}", [])
            w.step("Solve that for u", either([eq(u, r) for r in _real_first(roots)]))
            values = []
            for r in _real_first(roots):
                w.step("Go back to the unknown", eq(g, r))
                values += [v for v in (peel(w, g, r, x) or []) if v not in values]
            return _finish(w, lhs, rhs, x, values)
    if e.has(sp.sin, sp.cos):                                  # sin x (2 cos x - 1) = 0
        f = sp.factor(sp.expand_trig(e))
        parts = [a for a in sp.Mul.make_args(f) if a.has(x)]
        if len(parts) > 1 and all(a.count(x) == 1 for a in parts):
            w.title, w.topic = _kind(e, x)
            w.step("Move everything to one side and factorise", eq(f, 0))
            values = []
            for a in parts:
                w.step("One factor can be zero", eq(a, 0))
                values += [v for v in (peel(w, a.base if a.is_Pow else a, sp.S.Zero, x) or []) if v not in values]
            return _finish(w, lhs, rhs, x, values)
    return None


def _root(w: Work, lhs, rhs, x) -> Work | None:
    roots = [p for p in (lhs - rhs).atoms(sp.Pow) if p.exp == sp.Rational(1, 2) and p.has(x)]
    if len(roots) != 1:
        return None
    r, e = roots[0], sp.expand(lhs - rhs)
    c = e.coeff(r)
    rest = sp.expand(-(e - c * r) / c) if c != 0 and not c.has(x) else None
    if rest is None or rest.has(r) or _poly(rest, x) is None:
        return None
    w.title, w.topic = "Solve an equation with a root", "radical-equations"
    w.step("Get the root alone on one side", eq(r, rest))
    w.step("Square both sides. This can add false answers, so they are checked at the end", eq(r.base, sp.expand(rest**2)))
    inner = equation(r.base, sp.expand(rest**2), x)
    w.steps += inner.steps[1:]
    return _finish(w, lhs, rhs, x, list(inner.value) if isinstance(inner.value, list) else [])


def _logs(w: Work, lhs, rhs, x) -> Work | None:
    e = sp.expand(lhs - rhs)
    logs = [t for t in sp.Add.make_args(e) if t.has(sp.log) and t.has(x)]
    if len(logs) < 2:
        return None
    y = sp.logcombine(sum(logs), force=True)
    c, g = y.as_independent(x, as_Add=False)
    if not isinstance(g, sp.log):
        return None
    w.title, w.topic = "Solve a logarithmic equation", "logarithms"
    r = -sp.expand(e - sum(logs))
    w.step("Join the logarithms into one: adding multiplies, subtracting divides", eq(y, r))
    r = sp.simplify(sp.exp(r / c))
    w.step("Undo the logarithm: raise e to both sides", eq(g.args[0], r))
    inner = equation(g.args[0], r, x)
    w.steps += inner.steps[1:]
    return _finish(w, lhs, rhs, x, list(inner.value) if isinstance(inner.value, list) else [])


def _search(w: Work, lhs, rhs, x) -> Work:
    f = lhs - rhs
    w.title, w.topic = "Solve an equation numerically", "numerical-methods"
    w.step("No rule gives this one exactly, so look for where the difference changes sign", f"f({x}) = {tex(f)} = 0")
    found = crossings(f, x)
    if not found:
        raise MathsError("I couldn't find a solution of that between -20 and 20.")
    w.step("Then close in on each place, halving the gap every time", either([f"{x} \\approx {tex(sp.N(r, 6))}" for r in found], "and"))
    w = _finish(w, lhs, rhs, x, found, numeric=True)
    w.check = "These are the solutions between -20 and 20. Each was put back into the equation."
    return w


def rearrange(lhs, rhs, x) -> Work:
    w = Work(f"Make {x} the subject", "rearranging").step("Start with the formula", eq(lhs, rhs))
    for a, b in ((lhs, rhs), (rhs, lhs)):
        if a.count(x) == 1 and not b.has(x):
            got = peel(w, a, b, x)
            if got:
                return w.done(either([eq(x, v) for v in got]), got)
    p = _poly(sp.numer(sp.together(lhs - rhs)), x)
    if p is None or p.degree() > 2:
        raise MathsError(f"I can't get {x} alone in that formula.")
    w.step(f"Clear fractions and collect the terms with {x}", eq(sp.collect(p.as_expr(), x), 0))
    if p.degree() == 1:
        a, b = p.all_coeffs()
        w.step(f"Take {x} out as a factor, then divide by what is left", eq(x, sp.factor(-b / a)))
        return w.done(eq(x, sp.factor(-b / a)), [sp.factor(-b / a)])
    w.step("It is a quadratic, so use the quadratic formula", f"{x} = \\frac{{-b \\pm \\sqrt{{b^2 - 4ac}}}}{{2a}}")
    got = list(sp.roots(p))
    return w.done(either([eq(x, v) for v in got]), got)


def _interval(s: sp.Set, x: sp.Symbol) -> str:
    if s is sp.S.EmptySet:
        return r"\text{no solution}"
    if s == sp.S.Reals:
        return f"\\text{{every real }} {x}"
    out = []
    for p in s.args if isinstance(s, sp.Union) else [s]:
        if isinstance(p, sp.FiniteSet):
            out += [eq(x, v) for v in p]
        elif p.start == -sp.oo:
            out.append(f"{x} {'<' if p.right_open else LE} {tex(p.end)}")
        elif p.end == sp.oo:
            out.append(f"{x} {'>' if p.left_open else GE} {tex(p.start)}")
        else:
            out.append(f"{tex(p.start)} {'<' if p.left_open else LE} {x} {'<' if p.right_open else LE} {tex(p.end)}")
    return either(out)


def inequality(lhs, op: str, rhs) -> Work:
    x = unknown(lhs, rhs)
    if len((lhs - rhs).free_symbols) > 1:
        raise MathsError("I solve inequalities with one unknown.")
    if (lhs - rhs).has(sp.sin, sp.cos, sp.tan):
        raise MathsError("That one repeats for ever. Solve it with an equals sign first, then test a number in each gap.")
    w = Work("Solve an inequality", "inequalities").step("Start with the inequality", f"{tex(lhs)} {SIGN[op]} {tex(rhs)}")
    answer = sp.solveset(REL[op](lhs, rhs), x, sp.S.Reals)
    if not isinstance(answer, (sp.Interval, sp.Union, sp.FiniteSet)) and answer not in (sp.S.EmptySet, sp.S.Reals):
        raise MathsError("I can't solve that inequality.")
    p = _poly(lhs - rhs, x)
    if p is not None and p.degree() == 1:
        a, b = p.all_coeffs()
        w.step(f"Collect the {x} terms on one side and the numbers on the other", f"{tex(a * x)} {SIGN[op]} {tex(-b)}")
        if a != 1:
            flip = {"<": ">", ">": "<", "<=": ">=", ">=": "<="}[op] if a < 0 else op
            w.step("Divide both sides" + (". Dividing by a negative number turns the sign round" if a < 0 else ""), f"{x} {SIGN[flip]} {tex(-b / a)}")
    else:
        f = sp.factor(sp.together(lhs - rhs))
        w.step("Move everything to one side and factorise", f"{tex(f)} {SIGN[op]} 0")
        marks = sorted({v for side in sp.fraction(sp.together(f)) for v in sp.solveset(side, x, sp.S.Reals) if side.has(x)}, key=float) \
            if not f.has(sp.Abs, sp.exp, sp.log) else []
        if marks:
            w.step("Find where it can change sign", either([eq(x, m) for m in marks], "and"))
            at = [marks[0] - 1, *[(a + b) / 2 for a, b in itertools.pairwise(marks)], marks[-1] + 1]
            signs = " ,\\; ".join(f"f({tex(sp.nsimplify(sp.N(t, 3), rational=True))}) {'>' if f.subs(x, t) > 0 else '<'} 0" for t in at)
            w.step("Test one number in each gap between them", signs)
        w.step("Keep the parts where the sign is right")
    test = sp.lambdify(x, lhs - rhs, "math")
    for k in range(-40, 41):
        t = sp.Rational(k, 4) + sp.Rational(1, 97)
        try:
            v = float(test(float(t)))
        except (ValueError, ZeroDivisionError, OverflowError, TypeError):
            continue
        if abs(v) > 1e-9 and (v < 0) == op.startswith("<") and answer.contains(t) == sp.false or abs(v) > 1e-9 and (v < 0) != op.startswith("<") and answer.contains(t) == sp.true:
            raise MathsError("I couldn't solve that inequality reliably.")
    return w.done(_interval(answer, x), answer, "Numbers in each part were put back, and the sign is right.")


def between(a, mid, b, op1: str, op2: str) -> Work:
    """a < mid < b: two inequalities that hold at once."""
    x = unknown(mid)
    if (a - b).free_symbols or mid.free_symbols != {x}:
        raise MathsError("Put the unknown in the middle, like 2 < 3x - 1 < 8.")
    w = Work("Solve a double inequality", "inequalities").step("Start with", f"{tex(a)} {SIGN[op1]} {tex(mid)} {SIGN[op2]} {tex(b)}")
    parts = [inequality(a, op1, mid), inequality(mid, op2, b)]
    for say, q in zip(("Solve the left one", "Solve the right one"), parts):
        w.step(say, q.answer)
    both = sp.Intersection(parts[0].value, parts[1].value)
    return w.step("Keep what fits both").done(_interval(both, x), both)


def system(eqs: list[tuple[sp.Expr, sp.Expr]]) -> Work:
    names = sorted(set().union(*((a - b).free_symbols for a, b in eqs)), key=str)
    if len(names) > 5 or len(eqs) > 6:
        raise MathsError("I solve up to five unknowns at once.")
    w = Work("Solve simultaneous equations", "simultaneous-equations")
    w.step("Start with the equations", r"\begin{cases}" + r" \\ ".join(eq(a, b) for a, b in eqs) + r"\end{cases}")
    ex = [a - b for a, b in eqs]
    try:
        linear = all(sp.Poly(e, *names).total_degree() <= 1 for e in ex)
    except sp.PolynomialError:
        linear = False
    if linear and len(names) == 2 and len(eqs) == 2:
        x, y = names
        (a, b, c), (d, e, f) = ((s.coeff(x), s.coeff(y), -s.subs({x: 0, y: 0})) for s in (sp.expand(v) for v in ex))
        det = a * e - b * d
        if det != 0:
            if b != 0 and e != 0:
                m = sp.ilcm(b, e) if b.is_Integer and e.is_Integer else b * e
                p, q = m / b, m / e
                w.step(f"Multiply so that both have the same amount of {y}", r"\begin{cases}" + eq(p * (a * x + b * y), p * c) + r" \\ " + eq(q * (d * x + e * y), q * f) + r"\end{cases}")
                w.step(f"Subtract one from the other: {y} disappears", eq(sp.expand((p * a - q * d) * x), p * c - q * f))
            vx, vy = (c * e - b * f) / det, (a * f - c * d) / det
            w.step(f"Solve for {x}", eq(x, vx))
            w.step(f"Put it into one of the equations to find {y}", eq(y, vy))
    elif linear:
        from .linear import reduce_rows
        m = sp.Matrix([[sp.expand(e).coeff(n) for n in names] + [-e.subs({n: 0 for n in names})] for e in ex])
        w.step("Write the numbers as a matrix, one row for each equation", m)
        reduce_rows(w, m)
    else:
        w.step("They aren't all linear, so get one unknown alone in one equation and put it into the other")
    sols = sp.solve(ex, names, dict=True)
    if not sols and not linear:
        raise MathsError("I found no solution of those equations, but I can't prove that there is none.")
    if not sols:
        return w.step("The equations contradict each other").done(r"\text{no solution}", [])
    if any(len(s) < len(names) for s in sols):
        w.step("There are fewer independent equations than unknowns, so some can be chosen freely")
    for s in sols[:4]:
        if not linear:
            w.step("This pair fits", r",\; ".join(eq(k, s[k]) for k in s))
        if any(not same(e.subs(s), 0) for e in ex):
            raise MathsError("I couldn't solve those equations.")
    return w.done(either([r",\; ".join(eq(k, s[k]) for k in names if k in s) for s in sols]), sols, "The values were put back into every equation.")


# ---------------------------------------------------------------- changing how an expression is written

def factorise(e) -> Work:
    w = Work("Factorise", "factorising").step("Start with the expression", e)
    ex = sp.expand(e)
    c, prim = sp.factor_terms(ex).as_coeff_Mul()
    f = sp.factor(e)
    first = sp.factor_terms(ex)
    if first != ex:
        w.step("Take out what every term has in common", first)
    x = min(ex.free_symbols, key=str, default=None)
    p = _poly(ex, x) if x is not None and len(ex.free_symbols) == 1 else None
    if p is not None and p.degree() == 2 and f != first:
        a, b, cc = p.primitive()[1].all_coeffs()
        r = sp.roots(sp.Poly([1, b, a * cc], x))
        two = [-k for k, m in r.items() for _ in range(m)]
        if len(two) == 2 and all(v.is_Integer for v in two):
            w.step(f"Find two numbers that multiply to {a * cc} and add to {b}", f"{tex(two[0])} \\text{{ and }} {tex(two[1])}")
    if f == ex:
        w.step("Nothing divides every term, and no two simpler factors multiply to this")
        return w.done(ex, ex)
    w.step("Write it as a product", f)
    return w.done(f, f, "Multiplied out again, it gives the first expression.")


def expand(e) -> Work:
    w = Work("Expand the brackets", "expanding").step("Start with the expression", e)
    w.step("Multiply every term in one bracket by every term in the other, then collect terms that are alike", sp.expand(e))
    return w.done(sp.expand(e), sp.expand(e))


def simplify(e) -> Work:
    w = Work("Simplify", "expanding").step("Start with the expression", e)
    if e.has(sp.sin, sp.cos, sp.tan):
        w.topic = "trig-identities"
        s = sp.trigsimp(e)
        w.step("Use the identities, first of all", r"\sin^2 \theta + \cos^2 \theta = 1")
    elif sp.fraction(sp.together(e))[1].free_symbols:
        w.topic = "algebraic-fractions"
        a, b = sp.fraction(sp.together(e))
        w.step("Write it as one fraction, with top and bottom factorised", f"\\frac{{{tex(sp.factor(a))}}}{{{tex(sp.factor(b))}}}")
        s = sp.cancel(e)
        w.step("Cancel what the top and the bottom share", s)
        s = sp.factor(s)
    else:
        s = sp.simplify(e)
        other = sp.expand(e)
        s = min((s, other), key=lambda v: (sp.count_ops(v), len(str(v))))
    w.step("Collect what is alike", s)
    if not same(s, e):
        raise MathsError("I couldn't simplify that.")
    return w.done(s, s)


def complete_square(e) -> Work:
    x = unknown(e)
    p = _poly(e, x)
    if p is None or p.degree() != 2:
        raise MathsError("Completing the square needs a quadratic, like x^2 + 6x + 2.")
    a, b, c = p.all_coeffs()
    h, k = b / (2 * a), c - b**2 / (4 * a)
    w = Work("Complete the square", "completing-the-square").step("Start with the quadratic", p.as_expr())
    if a != 1:
        w.step("Take the number in front out of the first two terms", f"{tex(a)}\\left({tex(x**2 + b / a * x)}\\right) + {tex(c)}".replace("+ -", "- "))
    w.step(f"Halve the number in front of {x}, and square it", f"\\left({tex(h)}\\right)^2 = {tex(h**2)}")
    square = (tex(a) if a not in (1, -1) else "-" if a == -1 else "") + f"\\left({tex(x + h)}\\right)^2"
    out = square + (f" {'+' if k > 0 else '-'} {tex(abs(k))}" if k != 0 else "")
    w.step("Write it as a square, and take off what the square added", out)
    w.step("So the lowest or highest point of the graph is at", f"\\left({tex(-h)}, {tex(k)}\\right)")
    return w.done(out, a * (x + h)**2 + k)


def partial_fractions(e) -> Work:
    x = unknown(e)
    a, b = sp.fraction(sp.together(e))
    out = sp.apart(e, x)
    w = Work("Split into partial fractions", "partial-fractions").step("Start with the fraction", e)
    if _poly(a, x) is None or _poly(b, x) is None or not b.has(x):
        raise MathsError("Partial fractions need a polynomial over a polynomial.")
    if _poly(a, x).degree() >= _poly(b, x).degree():
        q, r = sp.div(a, b, x)
        w.step("The top isn't of lower degree than the bottom, so divide first", tex(q) + " + " + tex(r / b))
    w.step("Factorise the bottom", sp.factor(b))
    names, parts = iter("ABCDEFGH"), []
    for g, k in sp.factor_list(b)[1]:
        for j in range(1, k + 1):
            top = next(names, "K") if sp.degree(g, x) == 1 else f"{next(names, 'K')}{x} + {next(names, 'L')}"
            parts.append(f"\\frac{{{top}}}{{{tex(g**j)}}}")
    w.step("Give each factor its own fraction, with letters on top", " + ".join(parts))
    w.step("Multiply by the bottom and choose values that make factors zero, to find the letters", out)
    return w.done(out, out, "Added together again, the parts give the first fraction.")


def divide_polynomials(a, b) -> Work:
    x = unknown(a, b)
    pa, pb = _poly(a, x), _poly(b, x)
    if pa is None or pb is None or pb.is_zero:
        raise MathsError("I can divide one polynomial by another.")
    w = Work("Divide polynomials", "polynomial-division").step("Set it out as a long division", f"({tex(a)}) \\div ({tex(b)})")
    r, q = pa, sp.Poly(0, x)
    while not r.is_zero and r.degree() >= pb.degree():
        t = sp.Poly(r.LC() / pb.LC() * x ** (r.degree() - pb.degree()), x)
        q, r = q + t, r - t * pb
        w.step("Divide the first terms, multiply back, and subtract", f"{tex(t.as_expr())}: \\quad \\text{{left over }} {tex(r.as_expr())}")
    if sp.expand(q.as_expr() * b + r.as_expr() - a) != 0:
        raise MathsError("I couldn't divide those.")
    return w.done(f"{tex(q.as_expr())}" + ("" if r.is_zero else f" \\text{{ remainder }} {tex(r.as_expr())}"), (q.as_expr(), r.as_expr()), "Quotient times divisor plus remainder gives the first polynomial.")
