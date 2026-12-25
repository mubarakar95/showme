"""Derivatives, integrals, limits, series and differential equations, one step at a time."""
from __future__ import annotations

import sympy as sp

from .algebra import unknown
from .parse import MathsError
from .work import N, Work, either, eq, nice, same, tex

RULE_NAMES = {sp.sin: r"\sin", sp.cos: r"\cos", sp.tan: r"\tan", sp.log: r"\ln", sp.exp: "e"}


def _d(e, x) -> str:
    return f"\\frac{{d}}{{d{x}}}\\left[{tex(e)}\\right]"


def _walk(w: Work, e: sp.Expr, x: sp.Symbol, depth: int = 0) -> None:
    """The rules used, outermost first."""
    if not e.has(x) or e == x or depth > 4:
        return
    r = sp.diff(e, x)
    if isinstance(e, sp.Add):
        w.step("Differentiate term by term", " + ".join(_d(t, x) for t in e.as_ordered_terms()))
        for t in e.as_ordered_terms():
            _walk(w, t, x, depth + 1)
        return
    c, g = e.as_independent(x, as_Add=False)
    if c != 1 and isinstance(e, sp.Mul):
        if isinstance(g, sp.Pow) and g.base == x and not g.exp.has(x) or g == x:
            w.step("Power rule: bring the power down in front, then take one off it", eq(_d(e, x), r))
            return
        w.step("A number in front stays in front", eq(_d(e, x), f"{tex(c)} \\cdot {_d(g, x)}"))
        _walk(w, g, x, depth + 1)
        return
    top, bottom = sp.fraction(e)
    if isinstance(e, sp.Mul) and bottom.has(x) and top.has(x):
        w.step("Quotient rule: (bottom times derivative of top, minus top times derivative of bottom) over bottom squared",
               eq(_d(e, x), f"\\frac{{\\left({tex(bottom)}\\right)\\left({tex(sp.diff(top, x))}\\right) - \\left({tex(top)}\\right)\\left({tex(sp.diff(bottom, x))}\\right)}}{{\\left({tex(bottom)}\\right)^2}}"))
        _walk(w, top, x, depth + 1)
        _walk(w, bottom, x, depth + 1)
        return
    if isinstance(e, sp.Mul):
        u, v = e.args[0], sp.Mul(*e.args[1:])
        w.step("Product rule: first times derivative of second, plus second times derivative of first",
               eq(_d(e, x), f"\\left({tex(u)}\\right)\\left({tex(sp.diff(v, x))}\\right) + \\left({tex(v)}\\right)\\left({tex(sp.diff(u, x))}\\right)"))
        _walk(w, u, x, depth + 1)
        _walk(w, v, x, depth + 1)
        return
    if isinstance(e, sp.Pow) and e.base.has(x) and e.exp.has(x):
        w.step("The unknown is in the base and in the power, so take logarithms first", f"\\ln y = {tex(e.exp * sp.log(e.base))}")
        w.step("Differentiate both sides, then multiply by y", eq(_d(e, x), r))
        return
    if isinstance(e, sp.Pow) and not e.exp.has(x):
        if e.base == x:
            w.step("Power rule: bring the power down in front, then take one off it", eq(_d(e, x), r))
            return
        inner = e.base
    elif isinstance(e, sp.Pow):
        inner = e.exp
    else:
        inner = e.args[0] if len(e.args) == 1 else None
    if inner is None or inner == x:
        w.step("This is one of the standard derivatives", eq(_d(e, x), r))
        return
    u = sp.Symbol("u")
    outer = e.subs(inner, u)
    w.step("Chain rule: derivative of the outside, times derivative of the inside", f"u = {tex(inner)}: \\quad {_d(e, x)} = {_d(outer, u)} \\cdot {_d(inner, x)}")
    w.step("Put the inside back", eq(_d(e, x), r))
    _walk(w, inner, x, depth + 1)


def differentiate(e, x=None, times: int = 1) -> Work:
    x = x or (unknown(e) if e.free_symbols else sp.Symbol("x"))
    if times > 6:
        raise MathsError("I differentiate up to six times.")
    w = Work("Differentiate", "differentiation").step("Start with the function", f"f({x}) = {tex(e)}")
    others = e.free_symbols - {x}
    if others:
        w.title, w.topic = "Partial derivative", "partial-derivatives"
        w.step(f"Treat every letter except {x} as a number")
    for k in range(times):
        if k:
            w.step("Differentiate again", e)
        _walk(w, e, x)
        r = sp.diff(e, x)
        if r.has(sp.re, sp.im):                                 # |x|: the variable is a real number
            real = sp.Symbol(x.name, real=True)
            r = sp.diff(e.subs(x, real), real).replace(sp.sign, lambda g: g / sp.Abs(g)).subs(real, x)
        s = min((r, sp.simplify(r), sp.factor(r)), key=sp.count_ops)
        w.step("Tidy up", s)
        e = s
    prime = "'" * times if times < 4 else f"^{{({times})}}"
    left = f"f{prime}({x})" if not others else f"\\frac{{\\partial{'^' + str(times) if times > 1 else ''} f}}{{\\partial {x}{'^' + str(times) if times > 1 else ''}}}"
    return w.done(eq(left, e), e)


def implicit(lhs, rhs) -> Work:
    x, y = sp.symbols("x y")
    f = lhs - rhs
    if not (f.has(x) and f.has(y)):
        raise MathsError("Implicit differentiation needs an equation in x and y.")
    r = sp.simplify(-sp.diff(f, x) / sp.diff(f, y))
    w = Work("Implicit differentiation", "implicit-differentiation").step("Start with the equation", eq(lhs, rhs))
    dy = r"\frac{dy}{dx}"
    w.step("Differentiate both sides with respect to x. Each time y is differentiated, multiply by dy/dx",
           f"\\left({tex(sp.diff(f, x))}\\right) + \\left({tex(sp.diff(f, y))}\\right) {dy} = 0")
    w.step("Make dy/dx the subject", eq(dy, r))
    return w.done(eq(dy, r), r)


# ---------------------------------------------------------------- integrals

_SAY = {
    "ConstantRule": "The integral of a number is that number times the variable", "PowerRule": "Power rule: add one to the power, then divide by the new power",
    "ReciprocalRule": "One over something integrates to its logarithm", "ExpRule": "An exponential integrates to itself, divided by the logarithm of its base",
    "SinRule": "Sine integrates to minus cosine", "CosRule": "Cosine integrates to sine", "ArctanRule": "This is the pattern of an inverse tangent",
    "ArcsinRule": "This is the pattern of an inverse sine", "Sec2Rule": "Secant squared integrates to tangent", "NestedPowRule": "Power rule: add one to the power, then divide by the new power"}


def _integral_walk(w: Work, r, back: dict) -> None:
    name = type(r).__name__

    def show(e):
        return sp.sympify(e).subs(back)

    def integral(e, v=None):
        v = v or r.variable
        return f"\\int {tex(e)} \\, d{tex(v)}"
    if name == "AlternativeRule":
        return _integral_walk(w, r.alternatives[0], back)
    if name == "AddRule":
        w.step("Integrate term by term", " + ".join(integral(s.integrand) for s in r.substeps))
        for s in r.substeps:
            _integral_walk(w, s, back)
        return
    if name == "ConstantTimesRule":
        if type(r.substep).__name__ in ("ConstantTimesRule", "PowerRule") or r.constant == 1:
            return _integral_walk(w, r.substep, back)
        w.step("A number in front stays in front", f"{tex(r.constant)} {integral(r.other)}")
        return _integral_walk(w, r.substep, back)
    if name == "RewriteRule":
        w.step("Write it another way", eq(integral(r.integrand), integral(r.rewritten)))
        return _integral_walk(w, r.substep, back)
    if name == "CompleteSquareRule":
        w.step("Complete the square", integral(r.rewritten))
        return _integral_walk(w, r.substep, back)
    if name == "URule":
        u = sp.Symbol("u")
        inner = r.substep.integrand.subs(r.u_var, u)
        w.step("Substitute for the inside part", f"u = {tex(show(r.u_func))}, \\quad du = {tex(sp.diff(r.u_func, r.variable))} \\, d{tex(r.variable)}")
        w.step("The integral becomes", f"\\int {tex(inner)} \\, du")
        s = r.substep
        if type(s).__name__ not in ("ConstantTimesRule", "PowerRule", "ExpRule", "SinRule", "CosRule", "ReciprocalRule"):
            _integral_walk(w, s, back)
        w.step("Integrate, and put the inside back", eq(integral(r.integrand), r.eval()))
        return
    if name in ("PartsRule", "CyclicPartsRule"):
        rules = r.parts_rules if name == "CyclicPartsRule" else [r]
        for p in rules:
            v = p.v_step.eval()
            w.step("Integrate by parts: one part gets simpler when differentiated, the other can be integrated",
                   f"u = {tex(p.u)}, \\quad dv = {tex(p.dv)} \\, d{tex(r.variable)}, \\quad du = {tex(sp.diff(p.u, r.variable))} \\, d{tex(r.variable)}, \\quad v = {tex(v)}")
            w.step("Use u times v, minus the integral of v du", f"{tex(p.u * v)} - {integral(v * sp.diff(p.u, r.variable))}")
        if name == "CyclicPartsRule":
            w.step("The first integral has come back. Collect it on one side and divide")
        elif r.second_step is not None:
            _integral_walk(w, r.second_step, back)
        return
    if name == "TrigSubstitutionRule":
        w.step("Substitute a trigonometric function, so that the root disappears", eq(r.variable, r.func))
        w.step("The integral becomes", f"\\int {tex(r.rewritten)} \\, d{tex(r.theta)}")
        return
    if name == "DontKnowRule":
        return
    w.step(_SAY.get(name, "This is one of the standard integrals"), eq(integral(r.integrand), r.eval()))


def _strips(e, x, a, b):
    """The integral as a number, added up twice over different strips. None unless both agree."""
    import mpmath
    from .algebra import crossings
    f = sp.lambdify(x, e, "mpmath")
    lo, hi = (mpmath.inf if v == sp.oo else -mpmath.inf if v == -sp.oo else mpmath.mpmathify(sp.N(v, 20)) for v in (a, b))
    bends = [mpmath.mpmathify(v) for g in e.atoms(sp.Abs) for v in crossings(g.args[0], x, 20)]            # |x - 1| has a corner at 1
    if mpmath.isinf(lo) or mpmath.isinf(hi):
        cuts = [[lo, 0, hi], [lo, -7, -1, 2, 11, hi]] if mpmath.isinf(lo) and mpmath.isinf(hi) else [[lo, hi - 1, hi], [lo, hi - 9, hi - 2, hi]] if mpmath.isinf(lo) \
            else [[lo, lo + 1, hi], [lo, lo + 2, lo + 9, hi]]
    else:
        cuts = [[lo + (hi - lo) * k / n for k in range(n + 1)] for n in (4, 7)]
        cuts = [sorted({*c, *(v for v in bends if min(lo, hi) < v < max(lo, hi))}, reverse=bool(lo > hi)) for c in cuts]
    try:
        one, two = (mpmath.quad(f, c) for c in cuts)
    except (ValueError, ZeroDivisionError, OverflowError, TypeError, mpmath.libmp.NoConvergence):
        return None
    return sp.Float(str(mpmath.re(one)), 15) if abs(one - two) < 1e-7 * (1 + abs(one)) and abs(mpmath.im(one)) < 1e-9 else None


def _blows_up(e, x, a, b) -> list:
    """Points from a to b beside which the area has no end: where e grows at least as fast as 1/(x - p)."""
    import mpmath
    from .algebra import crossings
    f, lo, hi = sp.lambdify(x, e, "mpmath"), float(sp.N(a)), float(sp.N(b))
    e = e.replace(sp.tan, lambda g: sp.sin(g) / sp.cos(g)).replace(sp.sec, lambda g: 1 / sp.cos(g)).replace(sp.cot, lambda g: sp.cos(g) / sp.sin(g)).replace(sp.csc, lambda g: 1 / sp.sin(g))
    lo, hi = min(lo, hi), max(lo, hi)
    spots = [p for p in (sp.nsimplify(v, [sp.pi], tolerance=1e-12) for v in crossings(sp.fraction(sp.together(e))[1], x, 20)) if lo <= float(p) <= hi]
    out = []
    for p in dict.fromkeys([v for v in (a, b) if v.is_finite] + spots):
        for side in (1, -1):
            if lo < float(p) + side * 1e-4 < hi:
                try:
                    with mpmath.workdps(40):
                        near = [abs(f(mpmath.mpmathify(sp.N(p, 40)) + side * h) * h) for h in (mpmath.mpf(10)**-5, mpmath.mpf(10)**-10)]
                except (ValueError, ZeroDivisionError, OverflowError, TypeError):
                    continue
                if near[1] > 0.5 * near[0] > 0 and near[1] > 1e-6 and p not in out:
                    out.append(p)
    return out


def integrate(e, x=None, a=None, b=None) -> Work:
    from sympy.integrals.manualintegrate import integral_steps
    x = x or (unknown(e) if e.free_symbols else sp.Symbol("x"))
    w = Work("Integrate", "integration")
    whole = f"\\int{f'_{{{tex(a)}}}^{{{tex(b)}}}' if a is not None else ''} {tex(e)} \\, d{x}"
    w.step("Start with the integral", whole)
    F = sp.integrate(e, x)
    if not F.has(sp.Integral):
        try:
            _integral_walk(w, integral_steps(e, x), {})
            hand = integral_steps(e, x).eval()
            if not hand.has(sp.Integral, sp.Piecewise):
                F = hand
        except (AttributeError, NotImplementedError, TypeError, ValueError):
            w.step("Look for a function whose derivative is this one")
        if F.has(sp.Piecewise):
            F = sp.piecewise_fold(F).args[0][0] if isinstance(F, sp.Piecewise) else F
        F = min((F, sp.simplify(F), sp.expand(F)), key=lambda v: (sp.count_ops(v), len(str(v))))
        if not same(sp.diff(F, x), e):
            if a is None:
                raise MathsError("I couldn't integrate that.")
            F, w.steps = sp.Integral(e, x), w.steps[:1]          # the limits still give a number
    if a is None:
        if F.has(sp.Integral):
            raise MathsError("That one has no formula in ordinary functions, or I can't find it. Give limits, and I'll work out a number.")
        shown = F if e.has(sp.log) else F.replace(sp.log, lambda g: sp.log(sp.Abs(g) if not g.is_positive else g))
        if shown.has(sp.erf, sp.Ei, sp.Si, sp.Ci, sp.li, sp.fresnels, sp.fresnelc):
            w.step("No formula in ordinary functions gives this one, so it has a function named after it")
        return w.done(f"{tex(shown)} + C", F, "Differentiated again, it gives the function you started with.")
    w.topic, w.title = "definite-integrals", "Definite integral"
    fixed = not (e.free_symbols - {x} or a.free_symbols or b.free_symbols)
    if fixed and (gaps := _blows_up(e, x, a, b)):
        w.steps = w.steps[:1]
        w.step("The function has a gap here, and the area beside it grows without end", either([eq(x, g) for g in gaps], "and"))
        return w.done(r"\text{the integral diverges}", sp.oo)
    num = _strips(e, x, a, b) if fixed else None
    exact = sp.integrate(e, (x, a, b))
    if exact in (sp.oo, -sp.oo) and num is None:
        w.step("The area grows without end, so the integral has no value")
        return w.done(r"\text{the integral diverges}", exact)
    found = not exact.has(sp.Integral, sp.nan, sp.zoo, sp.oo)
    if fixed and (not found or num is not None and abs(complex(num) - complex(sp.N(exact))) > 1e-6 * (1 + abs(complex(num)))):
        if num is None:
            raise MathsError("I couldn't work out that integral.")
        w.steps = w.steps[:1]
        w.step("I have no formula for this one, so add up many thin strips under the curve")
        return w.done(f"{whole} \\approx {tex(sp.N(num, 6))}", num)
    if not found or fixed and num is None and a.is_finite and b.is_finite:
        raise MathsError("I couldn't work out that integral reliably.")
    if not F.has(sp.Integral):
        w.step("Put in the two limits, and take the lower from the upper", f"\\left[{tex(F)}\\right]_{{{tex(a)}}}^{{{tex(b)}}}")
        ends = [sp.limit(F, x, p, d) for p, d in ((b, "-"), (a, "+"))]
        if all(v.is_finite for v in ends) and same(ends[0] - ends[1], exact):
            w.step("Work out each end", f"\\left({tex(ends[0])}\\right) - \\left({tex(ends[1])}\\right)")
    exact = sp.simplify(exact)
    return w.done(f"{whole} = {nice(exact)}", exact, "Adding up thin strips gives the same number." if num is not None else "")


def limit(e, x, to, side: str = "") -> Work:
    w = Work("Find a limit", "limits")
    arrow = f"\\lim_{{{x} \\to {tex(to)}{'^' + side if side else ''}}}"
    w.step("Start with the limit", f"{arrow} {tex(e)}")
    r = sp.limit(e, x, to, side or "+")
    if not side and to.is_finite and (left := sp.limit(e, x, to, "-")) != r:
        w.step("Come from the left, then from the right", f"{tex(left)} \\text{{ and }} {tex(r)}")
        return w.done(r"\text{no limit: the two sides differ}", None)
    if isinstance(r, sp.AccumBounds) or r is sp.nan:
        return w.step("It keeps swinging and never settles on one value").done(r"\text{no limit}", None)
    a, b = sp.fraction(sp.together(e))
    ta, tb = (sp.limit(p, x, to) for p in (a, b))
    if to.is_finite and b.subs(x, to) != 0 and r.is_finite:
        w.step("Nothing goes wrong there, so put the value in", f"{tex(r)}")
    elif (ta == 0 and tb == 0) or (ta in (sp.oo, -sp.oo) and tb in (sp.oo, -sp.oo)):
        c = sp.cancel(e)
        if ta == 0 and c != e and sp.fraction(c)[1].subs(x, to) != 0 and a.is_polynomial(x):
            w.step("Putting the value in gives 0 over 0, so factorise and cancel", f"\\frac{{{tex(sp.factor(a))}}}{{{tex(sp.factor(b))}}} = {tex(c)}")
            w.step("Now put the value in", tex(r))
        elif to in (sp.oo, -sp.oo) and a.is_polynomial(x) and b.is_polynomial(x):
            n = sp.degree(b, x)
            w.step(f"Divide the top and the bottom by the highest power of {x} below", f"\\frac{{{tex(sp.expand(a / x**n))}}}{{{tex(sp.expand(b / x**n))}}}")
            w.step(f"Every number over a power of {x} goes to zero", tex(r))
        else:
            for _ in range(4):
                w.step(f"It has the form {'0 over 0' if ta == 0 else 'infinity over infinity'}. L'Hôpital: differentiate the top and the bottom",
                       f"{arrow} \\frac{{{tex(sp.diff(a, x))}}}{{{tex(sp.diff(b, x))}}}")
                a, b = sp.fraction(sp.together(sp.diff(a, x) / sp.diff(b, x)))
                ta, tb = (sp.limit(p, x, to) for p in (a, b))
                if not ((ta == 0 and tb == 0) or (ta in (sp.oo, -sp.oo) and tb in (sp.oo, -sp.oo))):
                    break
            w.step("Now the value can be read off", tex(r))
    else:
        w.step("Compare how fast each part grows or shrinks", tex(r))
    return w.done(f"{arrow} {tex(e)} = {tex(r)}", r)


def stationary(e, x=None) -> Work:
    from .algebra import _real_first, peel
    x = x or unknown(e)
    d, dd = sp.simplify(sp.diff(e, x)), sp.simplify(sp.diff(e, x, 2))
    w = Work("Find the turning points", "stationary-points").step("Start with the function", f"f({x}) = {tex(e)}")
    w.step("Differentiate", f"f'({x}) = {tex(d)}")
    w.step("At a turning point the slope is zero", eq(sp.factor(d), 0))
    from .algebra import _complete, crossings
    s = None
    try:
        s = sp.solveset(d, x, sp.S.Reals)
        at = _real_first(list(s)) if isinstance(s, sp.FiniteSet) else None
    except (TypeError, NotImplementedError):
        at = None
    if s is sp.S.EmptySet and not crossings(d, x):
        return w.done(r"\text{no turning points}", [])
    if at is None:
        got = peel(Work("", ""), d, sp.S.Zero, x) if d.count(x) == 1 else None
        if got and any(v.has(N) for v in got):
            w.step("It repeats, so there are endlessly many. n stands for any whole number", either([eq(x, v) for v in got]))
            return w.done(either([eq(x, v) for v in got]) + r" \quad (n = 0, \pm 1, \pm 2, \dots)", got)
        raise MathsError("I couldn't find where the slope is zero.")
    if not _complete(d, x, at):
        raise MathsError("I couldn't find every place where the slope is zero.")
    w.step("Solve", either([eq(x, v) for v in at]))
    w.step("Differentiate again: positive means a minimum, negative a maximum", f"f''({x}) = {tex(dd)}")
    out, val = [], []
    for v in at[:6]:
        c, y = dd.subs(x, v), sp.simplify(e.subs(x, v))
        if c == 0:
            h = sp.Rational(1, 1000)
            l, r = (sp.sign(sp.N(d.subs(x, v + k))) for k in (-h, h))
            kind = "minimum" if l < r else "maximum" if l > r else "point of inflection"
        else:
            kind = "minimum" if c > 0 else "maximum"
        w.step(f"Here it is a {kind}", f"f''({tex(v)}) = {tex(sp.simplify(c))}, \\quad f({tex(v)}) = {tex(y)}")
        out.append(f"\\text{{{kind} at }} \\left({tex(v)}, {tex(y)}\\right)")
        val.append((v, y, kind))
    return w.done(either(out, "and"), val)


def tangent(e, x, at) -> Work:
    y0, m = sp.simplify(e.subs(x, at)), sp.simplify(sp.diff(e, x).subs(x, at))
    w = Work("Tangent to a curve", "tangents").step("Start with the curve", f"y = {tex(e)}")
    w.step("Find the point on the curve", f"\\left({tex(at)}, {tex(y0)}\\right)")
    w.step("The slope there is the derivative", f"\\frac{{dy}}{{d{x}}} = {tex(sp.diff(e, x))} = {tex(m)}")
    w.step("Use the line through a point with that slope", f"y - {tex(y0)} = {tex(m)}\\left({x} - {tex(at)}\\right)")
    line = sp.expand(m * (x - at) + y0)
    return w.done(f"y = {tex(line)}", line)


def taylor(e, x=None, at=sp.S.Zero, order: int = 5) -> Work:
    x = x or unknown(e)
    if not 1 <= order <= 10:
        raise MathsError("I write out series up to the tenth power.")
    w = Work("Taylor series" if at != 0 else "Maclaurin series", "taylor-series").step("Start with the function", f"f({x}) = {tex(e)}")
    w.step("Each term uses a derivative at the centre", f"f({x}) = \\sum_{{k=0}}^{{\\infty}} \\frac{{f^{{(k)}}({tex(at)})}}{{k!}} ({tex(x - at)})^k")
    d, out = e, sp.S.Zero
    for k in range(order + 1):
        c = sp.simplify(d.subs(x, at))
        if not c.is_finite:
            raise MathsError("The function has no value at the centre, so there is no series there.")
        if c != 0 or k < 2:
            w.step("Differentiate, put the centre in, divide by the factorial" if k else "Put the centre in", f"f^{{({k})}}({tex(at)}) = {tex(c)}, \\quad \\frac{{{tex(c)}}}{{{k}!}} = {tex(c / sp.factorial(k))}")
        out += c / sp.factorial(k) * (x - at)**k
        d = sp.diff(d, x)
    terms = [tex(out.coeff(x - at, k) * (x - at)**k) if at != 0 else tex(out.coeff(x, k) * x**k) for k in range(order + 1)] if at == 0 else [tex(t) for t in sp.Add.make_args(out)]
    body = " + ".join(t for t in terms if t != "0").replace("+ -", "- ")
    return w.done(f"f({x}) = {body} + \\dots", out)


def summation(e, k, a, b) -> Work:
    w = Work("Add up a series", "series").step("Start with the sum", f"\\sum_{{{k}={tex(a)}}}^{{{tex(b)}}} {tex(e)}")
    r = sp.summation(e, (k, a, b))
    if isinstance(r, sp.AccumBounds) or r is sp.nan:
        return w.step("The total keeps swinging and never settles").done(r"\text{the series diverges}", None)
    if r in (sp.oo, -sp.oo, sp.zoo):
        w.step("The terms don't shrink fast enough, so the total grows without end")
        return w.done(r"\text{the series diverges}", sp.oo)
    if r.has(sp.Sum):
        conv = sp.Sum(e, (k, a, b)).is_convergent()
        if conv == sp.false:
            return w.done(r"\text{the series diverges}", sp.oo)
        r = sp.Sum(e, (k, a, b)).evalf(12)
        if r.has(sp.Sum):
            raise MathsError("I couldn't add that up.")
        w.step("There is no simple formula, so add terms until the total settles")
        return w.done(f"\\approx {tex(sp.N(r, 6))}", r)
    first = [e.subs(k, a + i) for i in range(4)]
    if not (b.is_Integer and b - a < 3):
        w.step("Write out the first few terms", " + ".join(tex(t) for t in first) + r" + \dots")
    ratio = sp.simplify(e.subs(k, k + 1) / e) if e != 0 else sp.S.One
    if e.is_polynomial(k) and e.has(k):
        w.step("Use the formulas for sums of powers", r"\sum k = \tfrac{n(n+1)}{2}, \quad \sum k^2 = \tfrac{n(n+1)(2n+1)}{6}, \quad \sum k^3 = \tfrac{n^2(n+1)^2}{4}")
    elif not ratio.has(k):
        w.step("Each term is the last one times the same number, so it is geometric", f"r = {tex(ratio)}, \\quad S = " + (r"\frac{a}{1 - r}" if b == sp.oo else r"\frac{a(1 - r^n)}{1 - r}"))
    r = sp.factor(sp.simplify(r))
    if not r.free_symbols and b == sp.oo and a.is_Integer:                      # add up a good many, and compare
        fn = sp.lambdify(k, e, "mpmath")
        near = sum(complex(fn(int(a) + i)) for i in range(400))
        if abs(near - complex(sp.N(r))) > 0.02 * (1 + abs(near)) + 3 * abs(complex(fn(int(a) + 400))) * 400:
            raise MathsError("I couldn't add that up reliably.")
    return w.done(f"\\sum_{{{k}={tex(a)}}}^{{{tex(b)}}} {tex(e)} = {nice(r)}", r)


def laplace(e) -> Work:
    t, s = sp.Symbol("t", positive=True), sp.Symbol("s", positive=True)
    f = e.subs(sp.Symbol("t"), t)
    if f.free_symbols - {t}:
        raise MathsError("Write the function in t, like t e^(2t).")
    F = sp.laplace_transform(f, t, s, noconds=True)
    if F.has(sp.LaplaceTransform):
        raise MathsError("I couldn't transform that.")
    w = Work("Laplace transform", "laplace-transforms").step("The transform is an integral", r"F(s) = \int_0^\infty e^{-st} f(t) \, dt")
    for p in sp.Add.make_args(sp.expand(f)):
        w.step("Take it one term at a time, from the table", eq(f"\\mathcal{{L}}\\left\\{{{tex(p)}\\right\\}}", sp.laplace_transform(p, t, s, noconds=True)))
    F = sp.factor(sp.simplify(F))
    return w.done(eq("F(s)", F), F)


def gradient(e) -> Work:
    names = sorted(e.free_symbols, key=str)
    if not 1 < len(names) < 5:
        raise MathsError("A gradient needs a function of two to four variables, like x^2 y + z.")
    w = Work("Gradient of a function", "partial-derivatives").step("Start with the function", f"f = {tex(e)}")
    for v in names:
        w.step(f"Differentiate with respect to {v}, treating the rest as numbers", eq(f"\\frac{{\\partial f}}{{\\partial {v}}}", sp.diff(e, v)))
    g = sp.Matrix([sp.diff(e, v) for v in names])
    return w.done(eq(r"\nabla f", g), g)


# ---------------------------------------------------------------- differential equations

def ode(lhs, rhs, x, y0, y1, y2, start: list) -> Work:
    """``y0``, ``y1`` and ``y2`` stand for y, y' and y''; ``start`` holds (order, x, value)."""
    f, r = sp.Function("y"), sp.Symbol("r")
    e = sp.expand(lhs - rhs)
    top = 2 if e.has(y2) else 1
    w = Work("Solve a differential equation", "first-order-odes" if top == 1 else "second-order-odes")
    prime = {y2: sp.Symbol("y''"), y1: sp.Symbol("y'")}
    w.step("Start with the equation", eq(lhs.subs(prime), rhs.subs(prime)))
    if top == 1:
        got = sp.solve(e, y1)
        if len(got) != 1:
            raise MathsError("I solve first-order equations that are linear in y'.")
        g = sp.factor(got[0])
        c, sx = g.as_independent(y0, as_Add=False)
        p = sp.Poly(sp.expand(g), y0) if sp.expand(g).is_polynomial(y0) else None
        if not g.has(y0):
            w.step("The right side has no y in it, so integrate both sides", f"y = \\int {tex(g)} \\, d{x}")
        elif not sx.has(x):
            w.step("Separate: everything with y on one side, everything else on the other", f"\\int {tex(1 / sx)} \\, dy = \\int {tex(c)} \\, d{x}")
            w.step("Integrate both sides", f"{tex(sp.integrate(1 / sx, y0))} = {tex(sp.integrate(c, x))} + C")
        elif p is not None and p.degree() == 1:
            P, Q = -p.nth(1), p.nth(0)
            mu = sp.simplify(sp.exp(sp.integrate(P, x)))
            w.step("It is linear, so write it in the standard form", f"y' + \\left({tex(P)}\\right) y = {tex(Q)}")
            w.step("Multiply by the integrating factor", f"\\mu = e^{{\\int {tex(P)} \\, d{x}}} = {tex(mu)}")
            w.step("The left side is now the derivative of a product. Integrate both sides", f"{tex(mu)} \\, y = \\int {tex(sp.simplify(mu * Q))} \\, d{x} = {tex(sp.integrate(sp.simplify(mu * Q), x))} + C")
        else:
            w.step("Look for a substitution that makes it separable or linear")
    else:
        a, b, c = (sp.simplify(e.coeff(v)) for v in (y2, y1, y0))
        g = sp.simplify(-(e - a * y2 - b * y1 - c * y0))
        if g.has(y0, y1, y2) or any(v.has(x) for v in (a, b, c)):
            raise MathsError("I solve second-order equations with constant coefficients.")
        aux = a * r**2 + b * r + c
        w.step("Try y = e^(rx). That gives the auxiliary equation", eq(aux, 0))
        roots = sp.roots(sp.Poly(aux, r))
        w.step("Solve it", either([eq(r, v) for v in roots]))
        kind = ("One repeated root: use e^(rx) and x e^(rx)" if len(roots) == 1 else "Two real roots: one exponential for each" if all(v.is_real for v in roots)
                else "Complex roots: an exponential times sine and cosine")
        F = f(x)
        w.step(kind, sp.dsolve(a * F.diff(x, 2) + b * F.diff(x) + c * F, F).rhs)
        if g != 0:
            w.step("The right side isn't zero, so add one particular solution of the same shape as it", eq("y'' \\text{ side}", g))
    full = e.subs({y2: f(x).diff(x, 2), y1: f(x).diff(x), y0: f(x)}, simultaneous=True)
    ics = {(f(x).diff(x, k).subs(x, at) if k else f(at)): v for k, at, v in start}
    try:
        sol = sp.dsolve(full, f(x), ics=ics or None)
    except (NotImplementedError, ValueError, TypeError) as exc:
        raise MathsError("I couldn't solve that differential equation.") from exc
    sols = sol if isinstance(sol, list) else [sol]
    shown = sols
    if not start and any(s.rhs.has(sp.log) for s in sols):      # ln|…| is ln … plus a constant. Show it if any constant would do
        K = sp.Symbol("K")
        moved = [full.subs(f(x), s.rhs.replace(sp.log, lambda g: sp.log(g) + K)).doit() for s in sols if s.lhs == f(x)]
        if len(moved) == len(sols) and all(same(m, 0) for m in moved):
            shown = [s.replace(sp.log, lambda g: sp.log(sp.Abs(g))) for s in sols]
    if not all(sp.checkodesol(full, s)[0] for s in sols):
        raise MathsError("I couldn't solve that differential equation reliably.")
    if start:
        w.topic = "initial-value-problems"
        w.step("Use the starting values to find the constants", r",\; ".join(f"y{chr(39) * k}({tex(a)}) = {tex(v)}" for k, a, v in start))
    show = [eq(s.lhs.subs(f(x), sp.Symbol("y")), s.rhs) for s in shown]
    return w.done(either(show), [s.rhs for s in sols], "Put back into the equation, it fits.")


def newton(e, x, start) -> Work:
    d = sp.diff(e, x)
    w = Work("Newton's method", "numerical-methods").step("Start with the function and a first guess", f"f({x}) = {tex(e)}, \\quad {x}_0 = {tex(start)}")
    w.step("Each better guess follows the tangent down to zero", f"{x}_{{k+1}} = {x}_k - \\frac{{f({x}_k)}}{{f'({x}_k)}}, \\quad f'({x}) = {tex(d)}")
    v = sp.N(start, 20)
    for k in range(1, 30):
        s = sp.N(d.subs(x, v), 20)
        if s == 0:
            raise MathsError("The tangent is flat there. Try another first guess.")
        n = sp.N(v - e.subs(x, v) / s, 20)
        if not n.is_real:
            raise MathsError("That guess leads nowhere. Try another one.")
        if k < 7:
            w.step("Put the last guess in", f"{x}_{{{k}}} = {tex(sp.N(n, 9))}")
        if abs(n - v) < 1e-13 * (1 + abs(n)):
            return w.done(f"{x} \\approx {tex(sp.N(n, 9))}", n)
        v = n
    raise MathsError("It doesn't settle from that guess. Try another one.")
