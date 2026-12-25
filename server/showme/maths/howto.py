"""A typed question about maths -> worked steps, or the topic that explains it.

  answer("solve x^2 - 5x + 6 = 0")      steps, each with a sentence and a line of maths, and the answer
  answer("how do I complete the square") the topic: method, equations, worked examples

Everything is worked out exactly by SymPy and checked before it is shown. No language model is asked.
"""
from __future__ import annotations

import re
from functools import lru_cache

import sympy as sp

from . import algebra as al
from . import calculus as ca
from . import linear as li
from . import number as nu
from .parse import _WORDS, MathsError, expression, lower, matrices, numbers, plain, split_top, symbol, vectors
from .work import Work

_NUM = r"(-?[\d.,]*\d)"
_REL = re.compile(r"<=|>=|<|>")
_LEAD = re.compile(r"^(please|can you|could you|show me|tell me|how (do|to|can|would|should) (i|you|we)?|what('s| is| are)|work out|calculate|compute|find|evaluate|the|a|an|value of|answer to)\s+")
_NOT_MATHS = re.compile(r"[a-z]{4,}|\b(?:sum|and|the|for|how|why|who|can|get|was|not|are|of|to|is|or|if|at|by)\b")


def _n(t: str) -> sp.Expr:
    return expression(t.replace(",", ""), variables=False)


def _sides(text: str) -> tuple[sp.Expr, sp.Expr]:
    parts = text.split("=")
    if len(parts) != 2:
        raise MathsError("I need one equals sign in each equation.")
    return expression(parts[0]), expression(parts[1])


def _var(m: str | None) -> sp.Symbol | None:
    return symbol(m) if m else None


def _function(text: str) -> sp.Expr:
    """What stands after y = or f(x) =."""
    return expression(re.sub(r"^\s*(y|[fgh]\s*\(\s*[a-z]\s*\))\s*=", "", text))


def _solve(text: str) -> Work:
    text = re.sub(r"\bfor all\b|\bwhere\b.*$", "", text)
    m = re.search(r"\s+for\s+([a-z])$", text)
    x, text = _var(m and m[1]), text[: m.start()] if m else text
    if re.search(r"y\s*'|dy\s*/\s*dx|d\^?2\s*y", text):
        return _ode(text)
    if m := re.fullmatch(r"(\d*)\s*x\s*(?:=|≡|congruent to)\s*(-?\d+)\s*\(?\s*mod(?:ulo)?\s*(\d+)\s*\)?", text):
        return nu.congruence(_n(m[1] or "1"), _n(m[2]), _n(m[3]))
    parts = [p for q in split_top(text) for p in re.split(r"\band\b|;|&", q) if p.strip()]
    if len(parts) > 1 and all("=" in p for p in parts):
        return al.system([_sides(p) for p in parts])
    if r := _REL.search(text):
        ends = _REL.split(text)
        if len(ends) == 3 and (signs := _REL.findall(text)) and signs[0][0] == signs[1][0]:
            return al.between(*[expression(e) for e in ends], *signs)
        if len(ends) != 2:
            raise MathsError("I solve one inequality at a time, or two like 2 < x + 1 < 5.")
        return al.inequality(expression(ends[0]), r[0], expression(ends[1]))
    if "=" not in text:
        e = expression(text)
        return al.equation(e, sp.S.Zero, x)
    lhs, rhs = _sides(text)
    if not (lhs - rhs).free_symbols and re.search(r"[a-z]", text):              # 0x = 5, x = x
        w = Work("Solve an equation", "linear-equations").step("Start with the equation", f"{sp.latex(lhs)} = {sp.latex(rhs)}")
        return w.step("The unknown drops out").done(r"\text{true for every value}" if sp.simplify(lhs - rhs) == 0 else r"\text{no solution}", [])
    return al.equation(lhs, rhs, x)


def _ode(text: str) -> Work:
    text = re.sub(r"d\^?2\s*y\s*/\s*dx\^?2", "y''", re.sub(r"dy\s*/\s*dx", "y'", text))
    eqn, *rest = [p for q in split_top(text) for p in re.split(r"\bwith\b|\band\b|;", q) if p.strip()]
    start = []
    for p in rest:
        m = re.fullmatch(r"\s*y\s*('?)\s*\(([^)]*)\)\s*=\s*(.+)", p)
        if not m:
            raise MathsError("Write starting values like y(0) = 1.")
        start.append((len(m[1]), expression(m[2]), expression(m[3])))
    if "'''" in eqn or eqn.count("=") != 1:
        raise MathsError("I solve first- and second-order differential equations, with one equals sign.")
    y2, y1 = symbol("sigma"), symbol("tau")                     # names nobody types, for y'' and y'
    lhs, rhs = _sides(eqn.replace("y''", " sigma ").replace("y'", " tau "))
    x = symbol("t") if (lhs - rhs).has(symbol("t")) else symbol("x")
    if (lhs - rhs).free_symbols - {x, symbol("y"), y1, y2}:
        raise MathsError("Use y for the function, and x or t for the variable.")
    return ca.ode(lhs, rhs, x, symbol("y"), y1, y2, start)


def _derive(m) -> Work:
    text, times = m["f"], {"second": 2, "third": 3, "fourth": 4, "2nd": 2, "3rd": 3}.get(m["nth"] or "", 1)
    x = None
    if v := re.search(r"\s+(?:with respect to|wrt)\s+([a-z])$", text):
        x, text = _var(v[1]), text[: v.start()]
    if v := re.search(r"\s+at\s+([a-z])\s*=\s*(.+)$", text):
        f, x, at = _function(text[: v.start()]), _var(v[1]), expression(v[2])
        w = ca.differentiate(f, x, times)
        r = sp.simplify(w.value.subs(x, at))
        return w.step("Put the value in", f"{sp.latex(x)} = {sp.latex(at)}").done(r, r)
    if "=" in text and not re.match(r"\s*(y|[fgh]\s*\(\s*[a-z]\s*\))\s*=", text):
        return ca.implicit(*_sides(text))
    return ca.differentiate(_function(text), x, times)


def _integral(m) -> Work:
    text = m["f"].strip()
    lim = re.search(r"\s+(?:from|between)\s+(.+?)\s+(?:to|and)\s+(.+)$", text)
    a = b = x = None
    if lim:
        a, b, text = expression(lim[1]), expression(lim[2]), text[: lim.start()]
    if v := re.search(r"\s+(?:with respect to|wrt)\s+([a-z])$|\s*\bd\s?([a-z])$", text):
        x, text = _var(v[1] or v[2]), text[: v.start()]
    elif v := re.search(r"(?<=[\s)\d])d([a-z])$", text):
        x, text = _var(v[1]), text[: v.start()]
    return ca.integrate(_function(text), x, a, b)


def _limit(m) -> Work:
    side = "+" if re.search(r"\+$|from (above|the right)", m["to"]) else "-" if re.search(r"-$|from (below|the left)", m["to"]) else ""
    to = expression(re.sub(r"[+-]$|from (above|below|the (right|left))", "", m["to"].strip()))
    return ca.limit(expression(m["f"]), _var(m["x"]), to, side)


def _matrix(text: str) -> Work | None:
    ms = matrices(text)
    if not ms:
        return None
    if len(ms) == 2:
        between = re.sub(r"\s", "", re.split(r"\]\s*\]", text)[1].split("[")[0])
        return li.combine(*ms, 1 if between == "+" else -1) if between in ("+", "-") else li.multiply(*ms)
    a = ms[0]
    if re.search(r"\]\s*\]\s*\^\s*2|squared?", text):
        return li.multiply(a, a)
    for words, f in ((r"\bdet", li.determinant), (r"inver|\^\s*-\s*1", li.inverse), (r"eigen", li.eigen), (r"rank", li.rank), (r"transpose", li.transpose),
                     (r"reduc|echelon|rref|gauss", lambda m: li.rank(m, "rows"))):
        if re.search(words, text):
            return f(a)
    raise MathsError("Say what to do with the matrix: determinant, inverse, eigenvalues, rank, row reduce or transpose.")


def _vector(m, text: str) -> Work:
    v, w = vectors(text), m[0]
    f = li.dot if "dot" in w or "scalar" in w else li.cross if "cross" in w else li.angle if "angle" in w else li.projection if "proj" in w else li.length
    if not v:
        raise MathsError("Write vectors like (1, 2, 3).")
    return f(v)


def _shape(m, text: str) -> Work:
    what = {"surface area": "surface", "perimeter": "circumference"}.get(m["what"], m["what"])
    name = {"trapezoid": "trapezium", "square": "rectangle", "box": "cuboid"}.get(m["shape"], m["shape"])
    if (name, what) not in nu.SHAPES:
        raise MathsError(f"I don't have a formula for the {m['what']} of a {m['shape']}.")
    vals = [_n(v) for v in re.findall(r"\d+(?:\.\d+)?", text[m.end():])]
    if m["shape"] == "square" and len(vals) == 1:
        vals *= 2
    if "diameter" in text and vals:
        vals[0] /= 2
    return nu.shape(name, what, vals)


def _binomial(m, text: str) -> Work:
    n, p = re.search(r"\bn\s*=\s*(\d+)", text), re.search(r"\bp\s*=\s*([\d./]+)", text)
    k = re.search(r"\b[xk]\s*(<=|>=|<|>|=)\s*(\d+)", text)
    if not (n and p and k):
        raise MathsError("Write it like: binomial n = 10, p = 0.3, x = 4.")
    return nu.binomial(_n(n[1]), _n(p[1]), _n(k[2]), k[1])


def _normal(m, text: str) -> Work:
    mu, sd = re.search(r"mean\s*(?:=|of)?\s*(-?[\d.]+)", text), re.search(r"(?:sd|standard deviation|sigma)\s*(?:=|of)?\s*([\d.]+)", text)
    if not (mu and sd):
        raise MathsError("Write it like: normal mean 100, sd 15, x < 120.")
    if r := re.search(r"(-?[\d.]+)\s*<=?\s*x\s*<=?\s*(-?[\d.]+)|between\s*(-?[\d.]+)\s*and\s*(-?[\d.]+)", text):
        a, b = _n(r[1] or r[3]), _n(r[2] or r[4])
    elif r := re.search(r"x\s*(<|>)=?\s*(-?[\d.]+)", text):
        a, b = (None, _n(r[2])) if r[1] == "<" else (_n(r[2]), None)
    else:
        raise MathsError("Say which part you want, like x < 120.")
    return nu.normal(_n(mu[1]), _n(sd[1]), a, b)


def _sum(m) -> Work:
    k, a = _var(m["k"]), expression(m["a"])
    b = expression(m["b"])
    return ca.summation(expression(m["f"]), k, a, b)


def _taylor(m) -> Work:
    text, at, order, x = m["f"], sp.S.Zero, 5, None
    if v := re.search(r"\s+(?:to|up to)\s+(?:order|degree|power)?\s*(?:x\^)?(\d+)(?:\s*terms?)?$", text):
        order, text = int(v[1]), text[: v.start()]
    if v := re.search(r"\s+(?:at|about|around)\s+(?:([a-z])\s*=\s*)?(.+)$", text):
        x, at, text = _var(v[1]), expression(v[2]), text[: v.start()]
    return ca.taylor(expression(text), x, at, order)


def _triangle(m) -> Work:
    v = [_n(t) for t in re.findall(r"\d+(?:\.\d+)?", m[0])]
    if "hypotenuse" in m[0] and re.search(r"hypotenuse\s*(?:is|=|of)?\s*\d", m[0]) and re.search(r"side|leg", m[0]):
        return nu.right_triangle(a=v[1], c=v[0])
    if len(v) == 3:
        return nu.triangle(*v)
    if len(v) != 2:
        raise MathsError("Give two sides of a right-angled triangle, or all three sides of any triangle.")
    return nu.right_triangle(*v)


# Tried in this order. (what the question looks like, what works it out)
_F = r"(?P<f>.+)"
_RULES = [
    (r"(?:differentiate|(?:the )?(?P<nth>second|third|fourth|2nd|3rd)?\s*(?:partial )?derivative of|d\s*/\s*d[a-z]\b(?: of)?|slope of)\s+" + _F, lambda m, t: _derive(m)),
    (r"(?:implicit(?:ly)?(?: differentiat\w+)?(?: of)?)\s+(?P<f>.+=.+)", lambda m, t: ca.implicit(*_sides(m["f"]))),
    (r"(?:integrate|(?:the )?(?:definite |indefinite )?integral of|antiderivative of|area under|∫)\s*" + _F, lambda m, t: _integral(m)),
    (r"(?:lim(?:it)?(?: of)?)\s+" + _F + r"\s+as\s+(?P<x>[a-z])\s*(?:->|→|goes to|tends to|approaches|to)\s*(?P<to>.+)", lambda m, t: _limit(m)),
    (r"(?:gradient of|grad)\s+" + _F, lambda m, t: ca.gradient(expression(m["f"])) if len(expression(m["f"]).free_symbols) > 1 else ca.differentiate(expression(m["f"]))),
    (r"(?:turning|stationary|critical) points?(?: of)?\s+" + _F + r"|(?:maximum|minimum|max|min|vertex)(?: point)?(?: and minimum)?(?: of)\s+(?P<g>.+)", lambda m, t: ca.stationary(_function(m["f"] or m["g"]))),
    (r"tangent(?: line)?(?: to| of)?\s+" + _F + r"\s+at\s+(?P<x>[a-z])\s*=\s*(?P<at>.+)", lambda m, t: ca.tangent(_function(m["f"]), _var(m["x"]), expression(m["at"]))),
    (r"(?:taylor|maclaurin)(?: series| expansion| polynomial)?(?: of| for)?\s+" + _F, lambda m, t: _taylor(m)),
    (r"laplace(?: transform)?(?: of)?\s+" + _F, lambda m, t: ca.laplace(expression(m["f"]))),
    (r"newton(?:'?s)?(?: method)?(?: on| for)?\s+" + _F + r"\s+(?:from|starting at|start)\s+(?:[a-z]\s*=\s*)?(?P<at>.+)", lambda m, t: ca.newton(al.sp.expand(expression(m["f"].split("=")[0])), al.unknown(expression(m["f"].split("=")[0])), _n(m["at"]))),
    (r"(?:sum|add up)(?: of)?\s+" + _F + r"\s+(?:for|from)\s+(?P<k>[a-z])\s*=\s*(?P<a>\S+)\s+to\s+(?P<b>.+)", lambda m, t: _sum(m)),
    (r"(?:dot|scalar|cross|vector) product.*|angle between.*|(?:length|magnitude|norm) of.*\(.*|project.*\(.*", _vector),
    (r"(?:line of best fit|linear regression|regression|correlation)\b.*", lambda m, t: nu.regression(vectors(t))),
    (r"(?:distance|midpoint|mid-point|line|slope|equation of the line)\b.*\(.*\).*\(.*\).*", lambda m, t: nu.points("distance" if "distance" in t else "midpoint" if "mid" in t else "line", vectors(t))),
    (r"complete the square(?: of| for| on|:)?\s+" + _F, lambda m, t: al.complete_square(expression(m["f"].split("=")[0]))),
    (r"(?:split )?" + r"(?P<g>.*?)\s*(?:in|into)\s*partial fractions$|partial fractions?(?: of| for)?\s+" + _F, lambda m, t: al.partial_fractions(expression(m["f"] or m["g"]))),
    (r"(?:divide|long division(?: of)?|polynomial division(?: of)?)\s+(?P<a>.*[a-z].*)\s+by\s+(?P<b>.+)|(?P<c>.*[a-z].*)\s+divided by\s+(?P<d>.+)", lambda m, t: al.divide_polynomials(expression(m["a"] or m["c"]), expression(m["b"] or m["d"]))),
    (r"(?:make|rearrange)\s+(?P<x>[a-z])\s+the subject(?: of| in)?\s+(?P<f>.+=.+)", lambda m, t: al.rearrange(*_sides(m["f"]), _var(m["x"]))),
    (r"rearrange\s+(?P<f>.+=.+?)\s+(?:for|to)\s+(?P<x>[a-z])", lambda m, t: al.rearrange(*_sides(m["f"]), _var(m["x"]))),
    (r"(?:prime factors?(?: of)?|prime factori[sz]ation(?: of)?|factori[sz]e|factor)\s+(?P<n>\d+)", lambda m, t: nu.primes(_n(m["n"]))),
    (r"(?:is\s+)?(?P<n>\d+)\s+(?:a\s+)?prime(?: number)?", lambda m, t: nu.primes(_n(m["n"]))),
    (r"(?:factori[sz]e|factor)\s+" + _F, lambda m, t: al.factorise(expression(m["f"]))),
    (r"(?:expand|multiply out)(?: the brackets)?\s+" + _F, lambda m, t: al.expand(expression(m["f"]))),
    (r"simplify\s+(?:sqrt\s*\(?|√\s*\(?)(?P<n>\d+)\)?", lambda m, t: nu.surd(_n(m["n"]))),
    (r"simplify\s+" + _F, lambda m, t: nu.complex_value(expression(m["f"]), m["f"].replace("*", "")) if expression(m["f"]).has(sp.I) else al.simplify(expression(m["f"]))),
    (r"(?:hcf|gcd|gcf|highest common factor|greatest common (?:divisor|factor))(?: of)?\s+(?P<v>.+)", lambda m, t: nu.hcf(numbers(m["v"]), "hcf")),
    (r"(?:lcm|lowest common multiple|least common multiple)(?: of)?\s+(?P<v>.+)", lambda m, t: nu.hcf(numbers(m["v"]), "lcm")),
    (r"(?P<p>[\d.]+)\s*(?:%|per ?cent) of\s+(?P<n>[\d.,]+)", lambda m, t: nu.percentage("of", _n(m["p"]), _n(m["n"]))),
    (r"(?P<p>[\d.]+)\s*(?:%|per ?cent) off\s+(?P<n>[\d.,]+)", lambda m, t: nu.percentage("decrease", _n(m["p"]), _n(m["n"]))),
    (r"(?:convert |write |turn )?(?P<n>\d*\.\d+)\s+(?:to|as|into|in)\s+a fraction", lambda m, t: nu.to_fraction(m["n"])),
    (r"(?P<k>increase|decrease)\s+(?P<n>[\d.,]+)\s+by\s+(?P<p>[\d.]+)\s*(?:%|per ?cent)", lambda m, t: nu.percentage(m["k"], _n(m["p"]), _n(m["n"]))),
    (r"(?:percentage|percent|%) (?:change|increase|decrease)(?: from)?\s+(?P<a>[\d.,]+)\s+to\s+(?P<b>[\d.,]+)", lambda m, t: nu.percentage("change", _n(m["a"]), _n(m["b"]))),
    (r"(?P<a>[\d.]+)\s+as a (?:percentage|percent|%) of\s+(?P<b>[\d.]+)", lambda m, t: nu.percentage("what", _n(m["a"]), _n(m["b"]))),
    (r"(?:share|split|divide)\s+(?P<n>[\d.,]+)\s+in(?:to)?\s+(?:the )?ratio\s+(?P<r>[\d.: ]+)", lambda m, t: nu.share(_n(m["n"]), [_n(v) for v in m["r"].split(":")])),
    (r"round\s+(?P<n>-?[\d.]+)\s+to\s+(?P<k>\d+)\s*(?:dp|d\.p\.|decimal places?|places?)", lambda m, t: nu.rounded(_n(m["n"]), int(m["k"]))),
    (r"(?P<n>-?[\d.]+)\s+in (?:standard form|scientific notation)|(?:standard form|scientific notation)(?: of)?\s+(?P<k>-?[\d.]+)", lambda m, t: nu.standard_form(_n(m["n"] or m["k"]))),
    (r"(?:convert\s+)?(?P<n>\d+)\s+(?:in|to|into)\s+(?P<b>binary|hexadecimal|hex|octal|base \d+)", lambda m, t: nu.base(m["n"], {"binary": 2, "hexadecimal": 16, "hex": 16, "octal": 8}.get(m["b"]) or int(m["b"][5:]))),
    (r"(?:convert\s+)?(?P<b>binary|hexadecimal|hex|octal)\s+(?P<n>[\da-f]+)(?:\s+to decimal)?", lambda m, t: nu.base(m["n"], 10, {"binary": 2, "hexadecimal": 16, "hex": 16, "octal": 8}[m["b"]])),
    (r"(?:inverse of\s+)(?P<a>\d+)\s+(?:mod|modulo)\s+(?P<m>\d+)", lambda m, t: nu.congruence(_n(m["a"]), sp.S.One, _n(m["m"]))),
    (r"(?:remainder (?:of|when)\s+)?(?P<a>-?\d+)\s*(?:mod|modulo|(?:is )?divided by)\s*(?P<m>\d+)", lambda m, t: nu.modulo(_n(m["a"]), _n(m["m"])) if "mod" in t or "remainder" in t else nu.arithmetic(f"{m['a']}/{m['m']}")),
    (r"(?:nth term|rule|formula|next term)(?: of| for)?(?: the sequence)?\s+(?P<v>-?[\d., /-]+?)[., ]*", lambda m, t: nu.sequence(numbers(m["v"]))),
    (r"(?P<n>\d+)\s*(?:choose|c)\s*(?P<k>\d+)", lambda m, t: nu.choose(_n(m["n"]), _n(m["k"]))),
    (r"(?P<n>\d+)\s*(?:permute|p)\s*(?P<k>\d+)", lambda m, t: nu.choose(_n(m["n"]), _n(m["k"]), True)),
    (r"binomial\b.*=.*", _binomial),
    (r"normal\b.*\d.*", _normal),
    (r"(?P<k>mean|average|median|mode|range|sample standard deviation|standard deviation|variance|sd)(?: of)?\s+(?P<v>-?[\d.].*)",
     lambda m, t: nu.average({"average": "mean", "standard deviation": "sd", "variance": "sd", "sample standard deviation": "sample"}.get(m["k"], m["k"]), numbers(m["v"]))),
    (r"(?:modulus and argument|modulus|argument|polar form)(?: of)?\s+(?P<z>.*(?:i|\d).*)", lambda m, t: nu.modulus_argument(expression(m["z"]))),
    (r"(?P<n>square|cube|\d+(?:th|rd|nd)) roots of\s+" + _F, lambda m, t: nu.complex_roots(expression(m["f"], False), {"square": 2, "cube": 3}.get(m["n"]) or int(re.sub(r"\D", "", m["n"])))),
    (r"(?P<what>area|circumference|perimeter|volume|surface area) of (?:a |an |the )?(?P<shape>circle|sphere|cylinder|cone|triangle|rectangle|square|trapezium|trapezoid|cube|cuboid|box|pyramid)\b.*\d.*", _shape),
    (r"(?:hypotenuse|pythagoras|right(?:-| )angled triangle|triangle)\b.*\d.*", lambda m, t: _triangle(m)),
]


@lru_cache(1)
def _compiled() -> list:
    return [(re.compile(p), f) for p, f in _RULES]


def _trim(text: str) -> str:
    text = plain(text)
    low = re.sub(r"(?<=[a-z]{3})!+$", "", lower(text).rstrip("?. "))              # 5! keeps its sign, thanks! doesn't
    while (cut := _LEAD.sub("", low)) != low:
        low = cut
    low = re.sub(r"(?<=[a-z]):", " ", low)
    low = re.sub(r"^solve for ([a-z])[, ]\s*(.+)$", r"solve \2 for \1", low)
    low = re.sub(r"\bsquare root of\s+(-?[\d.]+)$", r"sqrt(\1)", low)
    low = re.sub(r"\bcube root of\s+(-?[\d.]+)$", r"cbrt(\1)", low)
    low = re.sub(r"\b(gcd|hcf|gcf|lcm|mean|median|mode|range|det)\s*\(([^()]+)\)$", r"\1 \2", low)
    low = re.sub(r"\bdegrees?\b", "deg", low)
    return re.sub(r"(?<![\d.^/*,(\w]) *(?<!\d )\b(\d+) (\d+)/(\d+)\b", r"(\1+\2/\3)", low)            # 3 1/2 is three and a half


def work(question: str) -> Work | None:
    """The worked answer. None when it isn't something to be worked out; MathsError when it is, and can't be."""
    q = _trim(question)
    if not q or len(q) > 400:
        return None
    if "[[" in q.replace(" ", ""):
        return _matrix(q)
    for pattern, f in _compiled():
        if m := pattern.fullmatch(q):
            # The end of the rule's start: shapes read their numbers after it.
            if f is _shape:
                m = re.match(r"(?P<what>area|circumference|perimeter|volume|surface area) of (?:a |an |the )?(?P<shape>\w+)", q)
            return f(m, q)
    if m := re.match(r"solve(?: the)?(?: \w+)*?(?: equations?| inequality| inequalities| system)?:?\s+(?=[-\d(|a-z√])(?=.*[=<>])", q):
        rest = q[m.end():]
        first = re.match(r"solve\s+(?:the )?(?:simultaneous |quadratic |linear |cubic |differential )*(?:equations?|inequality|inequalities|system)?:?\s*", q)
        return _solve(q[first.end():] if first else rest)
    if _wordy(q):
        return None
    if re.search(r"[=<>]", q):
        return _solve(q)
    if not re.search(r"\d|[-+*/^()|]|sqrt", q):
        return None
    if (w := nu.arithmetic(q)) is not None:
        return w
    e = expression(q)
    if e.free_symbols:
        return al.simplify(e)
    return nu.evaluate(e, re.sub(r"\bsqrt\s*\(?(\d+)\)?", r"\\sqrt{\1}", q).replace("*", r" \\times ".replace("\\\\", "\\")).replace("pi", r"\pi ") if "/" not in q else sp.latex(e))


def _wordy(q: str) -> bool:
    known = {*_WORDS, "mod"}
    return any(w not in known and not any(w.startswith(k) or w.endswith(k) for k in known if len(k) > 2) for w in _NOT_MATHS.findall(q))


def answer(question: str) -> dict:
    """{"work": …} when there was something to work out, else {"topics": …}, the best first. ``say`` is a sentence for the page."""
    from .topics import search
    question = str(question or "").strip()[:500]
    if not question:
        return {"say": "Type a question, such as: solve x^2 - 5x + 6 = 0", "work": None, "topics": []}
    trouble = ""
    try:
        w = work(question)
        if w is not None:
            return {"say": "", "work": w.to_dict(), "topics": [w.topic]}
    except MathsError as exc:
        trouble = str(exc)
    except (RecursionError, ArithmeticError, ValueError, TypeError, AttributeError, NotImplementedError, IndexError, KeyError):
        trouble = "I couldn't work that one out."
    found = search(question)
    if trouble:
        return {"say": trouble, "work": None, "topics": found}
    return {"say": "" if found else "I don't know that one. Try other words, or pick a topic.", "work": None, "topics": found}
