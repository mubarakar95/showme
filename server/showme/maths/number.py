"""Arithmetic, number theory, sequences, complex numbers, geometry, statistics and probability, one step at a time."""
from __future__ import annotations

import re
from collections import Counter

import sympy as sp

from .parse import MathsError, plain
from .work import Work, eq, nice, tex


TIMES, SIGMA = r" \cdot ", r"\sigma"


def _whole(values, most: int = 10**12) -> list[int]:
    if not all(v.is_Integer and abs(v) <= most for v in values):
        raise MathsError("That needs whole numbers, not too big.")
    return [int(v) for v in values]


def num(v) -> str:
    """As people write it: 2.5 stays a decimal when it ends."""
    v = sp.sympify(v)
    if v.is_Rational and v.q != 1:
        q = v.q
        for p in (2, 5):
            while q % p == 0:
                q //= p
        if q == 1 and len(str(v.q)) < 7:
            return f"{sp.N(v, 15):f}".rstrip("0").rstrip(".") if "e" in f"{float(v)}" else repr(float(v))
    return tex(v)


# ---------------------------------------------------------------- arithmetic

def arithmetic(text: str) -> Work | None:
    """Sums with + - * / ^ and brackets, one operation at a time. None when there is anything else in it."""
    s = plain(text).replace(" ", "")
    if not re.fullmatch(r"[\d.+\-*/^()]+", s) or not re.search(r"\d[+\-*/^)(]+[\d(]", s):
        return None
    toks: list = []
    for m in re.finditer(r"\d+\.\d+|\.\d+|\d+|.", s):
        t = m[0]
        if t[0].isdigit() or (t[0] == "." and len(t) > 1):
            toks.append(sp.Rational(t))
        else:
            if t == "(" and toks and (toks[-1] == ")" or isinstance(toks[-1], sp.Rational)):
                toks.append("*")
            toks.append(t)
    fraction = re.fullmatch(r"(\d+)/(\d+)([+\-*/])(\d+)/(\d+)", s)
    if fraction and (fraction[3] != "/" or "÷" in text or " / " in text):      # 3/4/2/5 goes from left to right
        return _fractions(*[int(fraction[i]) for i in (1, 2)], fraction[3], *[int(fraction[i]) for i in (4, 5)])
    w = Work("Work out a calculation", "order-of-operations")

    def show(ts):
        out = []
        for i, t in enumerate(ts):
            if isinstance(t, str):
                out.append({"*": r"\times", "/": r"\div", "^": "^"}.get(t, t))
            else:
                v = num(t)
                v = f"{{({v})}}" if t < 0 and i and ts[i - 1] not in ("(",) else f"{{{v}}}"
                if i + 1 < len(ts) and ts[i + 1] == "^" and (t < 0 or not t.is_Integer):
                    v = f"\\left({num(t)}\\right)"
                out.append(v)
        return " ".join(out)

    def signs(ts):                                             # a minus that isn't a subtraction belongs to its number
        out = []
        for t in ts:
            if isinstance(t, sp.Rational) and out and out[-1] in ("-", "+") and (len(out) == 1 or (isinstance(out[-2], str) and out[-2] != ")")):
                out[-1] = -t if out[-1] == "-" else t
            else:
                out.append(t)
        return out
    toks = [t for t in toks]
    if any(toks[i:i + 1] == ["-"] and i + 2 < len(toks) and toks[i + 2] == "^" and (i == 0 or (isinstance(toks[i - 1], str) and toks[i - 1] != ")")) for i in range(len(toks))):
        return None                                            # -2^2: the power comes before the sign
    toks = signs(toks)
    w.step("Start with the calculation", show(toks))
    for _ in range(60):
        if len(toks) == 1:
            break
        close = next((i for i, t in enumerate(toks) if t == ")"), None)
        a, b = (0, len(toks)) if close is None else (max((i for i in range(close) if toks[i] == "("), default=-1) + 1, close)
        if a == 0 and close is not None:
            raise MathsError("The brackets don't match.")
        part = toks[a:b]
        if len(part) == 1 and isinstance(part[0], sp.Rational):
            toks = signs(toks[:a - 1] + part + toks[b + 1:])
            continue
        at = None
        for ops, say in (("^", "Powers first"), ("*/", "Then multiply and divide, from left to right"), ("+-", "Then add and subtract, from left to right")):
            hits = [i for i, t in enumerate(part) if isinstance(t, str) and t in ops]
            if hits:
                at = hits[-1] if ops == "^" else hits[0]
                break
        if at in (None, 0) or at + 1 >= len(part) or isinstance(part[at - 1], str) or isinstance(part[at + 1], str):
            raise MathsError("I can't read that calculation.")
        p, q = part[at - 1], part[at + 1]
        if part[at] == "/" and q == 0:
            raise MathsError("That divides by zero, which has no value.")
        if part[at] == "^" and (not q.is_Integer or abs(q) > 200 or (p == 0 and q < 0)):
            return None
        r = {"^": lambda p=p, q=q: p**q, "*": lambda p=p, q=q: p * q, "/": lambda p=p, q=q: p / q, "+": lambda p=p, q=q: p + q, "-": lambda p=p, q=q: p - q}[part[at]]()
        toks = signs(toks[:a] + part[:at - 1] + [r] + part[at + 2:] + toks[b:])
        w.step("Brackets first" if close is not None else say, show(toks))
    v = toks[0]
    return w.done(num(v) if num(v) == tex(v) else f"{num(v)} = {tex(v)}", v)


def _fractions(a, b, op, c, d) -> Work:
    if 0 in (b, d) or (op == "/" and c == 0):
        raise MathsError("That divides by zero, which has no value.")
    w = Work("Calculate with fractions", "fractions")

    def f(p, q):
        return f"\\frac{{{p}}}{{{q}}}"
    sign = {"*": r"\times", "/": r"\div"}.get(op, op)
    w.step("Start with the fractions", f"{f(a, b)} {sign} {f(c, d)}")
    if op in "+-":
        m = int(sp.ilcm(b, d))
        p, q = a * m // b, c * m // d
        if b != d:
            w.step(f"Give both the same bottom number. The smallest that works is {m}", f"{f(p, m)} {op} {f(q, m)}")
        t, u = (p + q if op == "+" else p - q), m
        w.step("Add the tops and keep the bottom" if op == "+" else "Subtract the tops and keep the bottom", f(t, u))
    else:
        if op == "/":
            w.step("Dividing by a fraction is multiplying by it upside down", f"{f(a, b)} \\times {f(d, c)}")
            c, d = d, c
        t, u = a * c, b * d
        w.step("Multiply the tops, and multiply the bottoms", f(t, u))
    v = sp.Rational(t, u)
    if v.q != u:
        w.step(f"Divide top and bottom by {sp.igcd(t, u)}", v)
    return w.done(v, v)


def percentage(kind: str, p, of) -> Work:
    w = Work("Percentages", "percentages")
    if kind == "of":
        v = p * of / 100
        w.step("Per cent means out of a hundred", f"{num(p)}\\% = \\frac{{{num(p)}}}{{100}}").step("Multiply", f"\\frac{{{num(p)}}}{{100}} \\times {num(of)}")
        return w.done(num(v), v)
    if kind == "change":
        if p == 0:
            raise MathsError("A percentage change needs a start that isn't zero.")
        v = (of - p) / p * 100
        w.step("Find how much it changed", f"{num(of)} - {num(p)} = {num(of - p)}").step("Divide by where it started, and multiply by 100", f"\\frac{{{num(of - p)}}}{{{num(p)}}} \\times 100")
        return w.done(f"{nice(v) if len(num(v)) > 12 else num(v)}\\%" + (f" \\approx {float(v):.4g}\\%" if "frac" in num(v) else ""), v)
    if kind == "what":
        if of == 0:
            raise MathsError("Nothing is a percentage of zero.")
        v = p / of * 100
        w.step("Write it as a fraction, and multiply by 100", f"\\frac{{{num(p)}}}{{{num(of)}}} \\times 100")
        return w.done(num(v) + r"\%", v)
    k = 1 + p / 100 if kind == "increase" else 1 - p / 100
    v = of * k
    w.step(f"The new amount is 100% {'plus' if kind == 'increase' else 'minus'} {num(p)}% of the old one", f"1 {'+' if kind == 'increase' else '-'} \\frac{{{num(p)}}}{{100}} = {num(k)}")
    return w.step("Multiply", f"{num(of)} \\times {num(k)}").done(num(v), v)


def share(total, parts) -> Work:
    if any(p <= 0 for p in parts):
        raise MathsError("The parts of a ratio are positive.")
    s = sum(parts)
    w = Work("Share in a ratio", "ratio").step("Add the parts", f"{' + '.join(map(num, parts))} = {num(s)}").step("Find what one part is worth", f"{num(total)} \\div {num(s)} = {num(total / s)}")
    v = [total / s * p for p in parts]
    w.step("Multiply it by each part", r",\quad ".join(f"{num(p)} \\times {num(total / s)} = {num(x)}" for p, x in zip(parts, v)))
    return w.done(" : ".join(map(num, v)), v, "The shares add up to the total.")


def rounded(x, places: int) -> Work:
    if not 0 <= places <= 12:
        raise MathsError("I round to between 0 and 12 decimal places.")
    k = 10**places
    v = sp.Rational(sp.floor(abs(x) * k + sp.Rational(1, 2)), k) * (1 if x >= 0 else -1)
    nxt = int(sp.floor(abs(x) * k * 10)) % 10
    w = Work("Round a number", "rounding").step(f"Look at the digit after place {places}" if places else "Look at the first digit after the point", str(nxt))
    w.step("It is 5 or more, so round up" if nxt >= 5 else "It is less than 5, so leave the rest off")
    return w.done(f"{float(v):.{places}f}", v)


def standard_form(x) -> Work:
    if x == 0:
        raise MathsError("Zero has no standard form.")
    k = int(sp.floor(sp.log(abs(x), 10)))
    m = x / sp.Integer(10)**k
    w = Work("Standard form", "standard-form").step("Move the point until one digit, not zero, is before it", num(m)).step(f"Count the places it moved: {abs(k)}", f"10^{{{k}}}")
    return w.done(f"{num(m)} \\times 10^{{{k}}}", (m, k))


def to_fraction(text: str) -> Work:
    v = sp.Rational(text)
    k = len(text.split(".")[1])
    top, bottom = int(v * 10**k), 10**k
    w = Work("Turn a decimal into a fraction", "decimals").step(f"There {'is one digit' if k == 1 else f'are {k} digits'} after the point, so write it over {bottom}", f"\\frac{{{top}}}{{{bottom}}}")
    if v.q != bottom:
        w.step(f"Divide top and bottom by {sp.igcd(top, bottom)}", v)
    return w.done(v, v)


def surd(n) -> Work:
    (n,) = _whole([n], 10**9)
    if n < 0:
        raise MathsError("The square root of a negative number is imaginary. Try: simplify sqrt(-9).")
    k = max((d for d in range(1, int(n**0.5) + 1) if n % (d * d) == 0), default=1)
    w = Work("Simplify a surd", "surds").step("Start with the root", f"\\sqrt{{{n}}}")
    if k == 1:
        return w.step("No square number bigger than 1 divides it").done(sp.sqrt(n), sp.sqrt(n))
    w.step("Find the biggest square number that divides it", f"\\sqrt{{{k * k} \\times {n // (k * k)}}}").step("Take that square out of the root", sp.sqrt(n))
    return w.done(nice(sp.sqrt(n)), sp.sqrt(n))


# ---------------------------------------------------------------- whole numbers

def primes(n) -> Work:
    (n,) = _whole([n])
    if n < 2:
        raise MathsError("Prime factors are for whole numbers from 2 up.")
    f = sp.factorint(n)
    w, m = Work("Prime factors", "primes").step("Divide by the smallest prime that goes in, again and again", str(n)), n
    for p, k in sorted(f.items()):
        for _ in range(k):
            if m != p:
                w.step(f"{p} goes into it", f"{m} \\div {p} = {m // p}")
            m //= p
    if f == {n: 1}:
        w.step("No smaller prime goes in, so it is a prime itself")
        return w.done(f"{n} \\text{{ is prime}}", f)
    return w.done(f"{n} = " + r" \times ".join(f"{p}^{{{k}}}" if k > 1 else str(p) for p, k in sorted(f.items())), f)


def hcf(values, what: str) -> Work:
    v = [abs(x) for x in _whole(values)]
    if len(v) < 2 or 0 in v:
        raise MathsError("That needs two or more whole numbers.")
    w = Work("Highest common factor" if what == "hcf" else "Lowest common multiple", "hcf-lcm")
    g = v[0]
    for b in v[1:]:
        a = g
        l = sp.ilcm(a, b)
        w.step("Euclid: divide the bigger by the smaller, then the smaller by what is left over" if what == "hcf" else "First find the highest common factor")
        while b:
            w.step("Keep the remainder" if a % b else "Nothing is left over, so this divisor is the highest common factor", f"{a} = {a // b} \\times {b} + {a % b}")
            a, b = b, a % b
        if what == "hcf":
            g = a
        else:
            w.step("Multiply the two numbers, and divide by that", f"\\frac{{{g} \\times {l * a // g}}}{{{a}}} = {l}")
            g = int(l)
    return w.done(sp.Integer(g), sp.Integer(g))


def modulo(a, m) -> Work:
    a, m = _whole([a, m])
    if m < 2:
        raise MathsError("The modulus has to be 2 or more.")
    w = Work("Remainders", "modular-arithmetic").step("Take out as many whole lots as fit", f"{a} = {a // m} \\times {m} + {a % m}")
    return w.done(f"{a} \\equiv {a % m} \\pmod{{{m}}}".replace(r"\pmod", r"\;\text{mod }"), sp.Integer(a % m))


def congruence(a, b, m) -> Work:
    """a x = b (mod m)"""
    a, b, m = _whole([a, b, m], 10**9)
    if m < 2:
        raise MathsError("The modulus has to be 2 or more.")
    w = Work("Solve a congruence", "modular-arithmetic").step("Start with", f"{a}x \\equiv {b} \\;\\text{{mod }} {m}")
    g = int(sp.igcd(a, m))
    w.step("Find the highest common factor of the number in front and the modulus", str(g))
    if b % g:
        return w.step(f"{g} doesn't divide {b}, so nothing works").done(r"\text{no solution}", [])
    if g > 1:
        w.step(f"Divide everything by {g}", f"{a // g}x \\equiv {b // g} \\;\\text{{mod }} {m // g}")
    a2, b2, m2 = a // g, b // g, m // g
    inv = pow(a2, -1, m2) if m2 > 1 else 0
    w.step("Find the number that undoes the multiplying, with Euclid's algorithm backwards", f"{a2} \\times {inv} \\equiv 1 \\;\\text{{mod }} {m2}")
    x = inv * b2 % m2
    w.step("Multiply both sides by it", f"x \\equiv {inv} \\times {b2} \\equiv {x} \\;\\text{{mod }} {m2}")
    return w.done(f"x \\equiv {x} \\;\\text{{mod }} {m2}", (x, m2), "Put back in, it leaves the right remainder.")


def base(n, to: int, frm: int = 10) -> Work:
    if not 2 <= to <= 16 or not 2 <= frm <= 16:
        raise MathsError("I use bases from 2 to 16.")
    w = Work("Change the base of a number", "number-bases")
    digits = "0123456789ABCDEF"
    try:
        v = int(str(n), frm)
    except ValueError as exc:
        raise MathsError(f"{n} isn't a number in base {frm}.") from exc
    if v > 10**12:
        raise MathsError("That number is too big to show.")
    if frm != 10:
        s = str(n).upper()
        w.step("Each place is worth the base times the one to its right", " + ".join(f"{digits.index(c)} \\times {frm}^{{{len(s) - 1 - i}}}" for i, c in enumerate(s)) + f" = {v}")
    if to == 10:
        return w.done(str(v), str(v))
    out, k = "", v
    while k:
        w.step(f"Divide by {to} and keep the remainder", f"{k} = {k // to} \\times {to} + {k % to}")
        out, k = digits[k % to] + out, k // to
    out = out or "0"
    return w.step("Read the remainders from the last to the first").done(f"\\text{{{out}}}_{{{to}}}", out)


# ---------------------------------------------------------------- sequences

def sequence(v) -> Work:
    if len(v) < 3:
        raise MathsError("I need at least three terms.")
    w = Work("Find the nth term", "sequences").step("Start with the terms", ", ".join(map(num, v)) + ", ...".replace("...", r"\dots"))
    d = [b - a for a, b in zip(v, v[1:])]
    n = sp.Symbol("n")
    if len(set(d)) == 1:
        w.step("Each term goes up by the same amount, so it is arithmetic", f"d = {num(d[0])}").step("Use the formula", r"a_n = a_1 + (n - 1) d")
        r = sp.expand(v[0] + (n - 1) * d[0])
    elif 0 not in v and len({b / a for a, b in zip(v, v[1:])}) == 1:
        q = v[1] / v[0]
        w.topic = "geometric-sequences"
        w.step("Each term is the last one times the same number, so it is geometric", f"r = {num(q)}").step("Use the formula", r"a_n = a_1 r^{n-1}")
        return w.done(f"a_n = {'' if v[0] == 1 else num(v[0]) + TIMES}{f'({tex(q)})' if q < 0 or not q.is_Integer else tex(q)}^{{n-1}}", v[0] * q ** (n - 1), "It gives every term in the list.")
    else:
        dd = [b - a for a, b in zip(d, d[1:])]
        if len(v) < 4 or len(set(dd)) != 1:
            if len(v) > 4 and all(c == a + b for a, b, c in zip(v, v[1:], v[2:])):
                return w.step("Each term is the sum of the two before it").done(r"a_n = a_{n-1} + a_{n-2}", "sum of two")
            raise MathsError("I look for a constant difference, a constant ratio or a constant second difference, and found none.")
        w.step("The differences change", ", ".join(map(num, d))).step("Their differences are all the same, so it is quadratic. Half of that goes in front of n squared", num(dd[0]))
        a = dd[0] / 2
        rest = [t - a * (i + 1)**2 for i, t in enumerate(v)]
        w.step(f"Take {tex(a * n**2)} from each term. What is left is arithmetic", ", ".join(map(num, rest)))
        r = sp.expand(a * n**2 + (rest[1] - rest[0]) * n + 2 * rest[0] - rest[1])
    if any(r.subs(n, i + 1) != t for i, t in enumerate(v)):
        raise MathsError("I couldn't find the rule.")
    return w.done(f"a_n = {tex(r)}", r, "It gives every term in the list.")


# ---------------------------------------------------------------- complex numbers

def modulus_argument(z) -> Work:
    if z == 0 or not z.is_number:
        raise MathsError("That needs a complex number that isn't zero, like 3 + 4i.")
    a, b = sp.re(z), sp.im(z)
    r, t = sp.sqrt(a**2 + b**2), sp.arg(z)
    w = Work("Modulus and argument", "polar-form").step("Read off the real and the imaginary part", f"a = {tex(a)}, \\quad b = {tex(b)}")
    w.step("The modulus is the distance from zero", f"r = \\sqrt{{a^2 + b^2}} = {tex(r)}").step("The argument is the angle. Draw the point first, to see which quarter it is in", f"\\theta = {nice(t)}")
    return w.done(f"{tex(r)}\\left(\\cos {tex(t)} + i \\sin {tex(t)}\\right) = {tex(r) if r != 1 else ''} e^{{{tex(sp.I * t)}}}", (r, t))


def complex_value(z, z0=None) -> Work:
    v = sp.simplify(sp.expand_complex(z))
    w = Work("Calculate with complex numbers", "complex-numbers").step("Start with", z0 or z)
    w.step("Multiply out as usual, and use this wherever i is squared", "i^2 = -1")
    if z0 and "/" in z0:
        w.step("To divide, multiply top and bottom by the conjugate of the bottom", r"(a + bi)(a - bi) = a^2 + b^2")
    return w.done(v, v)


def complex_roots(z, n: int) -> Work:
    if not 2 <= n <= 8 or z == 0:
        raise MathsError("I find between two and eight roots of a number that isn't zero.")
    r, t = sp.Abs(z), sp.arg(z)
    w = Work("Roots of a complex number", "de-moivre").step("Write the number in polar form", f"{tex(z)} = {tex(r)} e^{{i({tex(t)})}}")
    w.step(f"Take the root of the modulus, divide the angle by {n}, and go round in equal turns", f"z_k = {tex(sp.root(r, n))} \\, e^{{i({tex(t)} + 2\\pi k)/{n}}}, \\quad k = 0, \\dots, {n - 1}")
    out = [sp.simplify(sp.expand_complex(sp.root(r, n) * sp.exp(sp.I * (t + 2 * sp.pi * k) / n))) for k in range(n)]
    if any(abs(complex(sp.N(v**n - z))) > 1e-9 * (1 + abs(complex(sp.N(z)))) for v in out):
        raise MathsError("I couldn't find those roots.")
    return w.done(r",\; ".join(tex(v) for v in out), out, f"Each one to the power {n} gives the number back.")


# ---------------------------------------------------------------- coordinates and shapes

def points(kind: str, v: list) -> Work:
    if len(v) != 2 or any(len(p) != 2 for p in v):
        raise MathsError("That needs two points, like (1, 2) and (4, 6).")
    (a, b), (c, d) = v
    p, q = f"({tex(a)}, {tex(b)})", f"({tex(c)}, {tex(d)})"
    w = Work({"distance": "Distance between points", "midpoint": "Midpoint", "line": "Line through two points"}[kind], "straight-lines").step("Start with the points", f"{p}, \\quad {q}")
    if kind == "distance":
        r = sp.sqrt((c - a)**2 + (d - b)**2)
        w.step("Pythagoras: square how far they are apart each way, add, take the root", f"\\sqrt{{({tex(c - a)})^2 + ({tex(d - b)})^2}}")
        return w.done(nice(r), r)
    if kind == "midpoint":
        r = ((a + c) / 2, (b + d) / 2)
        w.step("Take the average each way", f"\\left(\\frac{{{tex(a)} + {tex(c)}}}{{2}}, \\frac{{{tex(b)} + {tex(d)}}}{{2}}\\right)")
        return w.done(f"\\left({tex(r[0])}, {tex(r[1])}\\right)", r)
    if a == c:
        if b == d:
            raise MathsError("Those are the same point.")
        return w.step("Both have the same x, so the line goes straight up").done(eq("x", a), a)
    m, x = (d - b) / (c - a), sp.Symbol("x")
    w.step("The slope is how far it goes up for each one across", f"m = \\frac{{{tex(d)} - {tex(b)}}}{{{tex(c)} - {tex(a)}}} = {tex(m)}").step("Put one point in to find where it crosses", f"y - {tex(b)} = {tex(m)}(x - {tex(a)})")
    r = sp.expand(m * (x - a) + b)
    return w.done(eq("y", r), r, "Both points are on it.")


def right_triangle(a=None, b=None, c=None) -> Work:
    w = Work("Pythagoras' theorem", "pythagoras").step("In a right-angled triangle, c is the side opposite the right angle", "a^2 + b^2 = c^2")
    if any(v is not None and not v > 0 for v in (a, b, c)):
        raise MathsError("Sides are longer than zero.")
    if c is None:
        r = sp.sqrt(a**2 + b**2)
        w.step("Put the two sides in", f"c^2 = {num(a)}^2 + {num(b)}^2 = {num(a**2 + b**2)}")
        return w.step("Take the square root").done(f"c = {nice(r)}", r)
    if a >= c:
        raise MathsError("The hypotenuse has to be the longest side.")
    r = sp.sqrt(c**2 - a**2)
    w.step("Put the sides in, and take the known one away", f"b^2 = {num(c)}^2 - {num(a)}^2 = {num(c**2 - a**2)}")
    return w.step("Take the square root").done(f"b = {nice(r)}", r)


def triangle(a, b, c) -> Work:
    if not (a > 0 and b > 0 and c > 0 and a + b > c and b + c > a and a + c > b):
        raise MathsError("Those three sides don't make a triangle: any two have to be longer than the third.")
    w = Work("Solve a triangle from its sides", "sine-cosine-rule").step("Cosine rule, turned round to give an angle", r"\cos A = \frac{b^2 + c^2 - a^2}{2bc}")
    ang = []
    for n, (p, q, r) in zip("ABC", ((a, b, c), (b, a, c), (c, a, b))):
        k = (q**2 + r**2 - p**2) / (2 * q * r)
        ang.append(float(sp.deg(sp.acos(k))))
        w.step(f"Angle {n}, opposite the side {num(p)}", f"\\cos {n} = {tex(k)}, \\quad {n} \\approx {ang[-1]:.2f}°")
    s = (a + b + c) / 2
    area = sp.sqrt(s * (s - a) * (s - b) * (s - c))
    w.step("Heron's formula gives the area, with s half of the way round", f"s = {num(s)}, \\quad \\sqrt{{s(s-a)(s-b)(s-c)}} = {nice(area)}")
    return w.done(f"A \\approx {ang[0]:.2f}°,\\; B \\approx {ang[1]:.2f}°,\\; C \\approx {ang[2]:.2f}°,\\; \\text{{area }} {nice(area)}", (ang, area), "The angles add up to 180°.")


SHAPES = {   # name: (what is asked, letters, formula, how it reads, topic)
    ("circle", "area"): (("radius",), lambda r: sp.pi * r**2, r"A = \pi r^2", "area"),
    ("circle", "circumference"): (("radius",), lambda r: 2 * sp.pi * r, r"C = 2 \pi r", "area"),
    ("sphere", "volume"): (("radius",), lambda r: sp.Rational(4, 3) * sp.pi * r**3, r"V = \frac{4}{3} \pi r^3", "volume"),
    ("sphere", "surface"): (("radius",), lambda r: 4 * sp.pi * r**2, r"A = 4 \pi r^2", "volume"),
    ("cylinder", "volume"): (("radius", "height"), lambda r, h: sp.pi * r**2 * h, r"V = \pi r^2 h", "volume"),
    ("cylinder", "surface"): (("radius", "height"), lambda r, h: 2 * sp.pi * r * (r + h), r"A = 2 \pi r (r + h)", "volume"),
    ("cone", "volume"): (("radius", "height"), lambda r, h: sp.pi * r**2 * h / 3, r"V = \frac{1}{3} \pi r^2 h", "volume"),
    ("triangle", "area"): (("base", "height"), lambda b, h: b * h / 2, r"A = \frac{1}{2} b h", "area"),
    ("rectangle", "area"): (("length", "width"), lambda a, b: a * b, r"A = l w", "area"),
    ("trapezium", "area"): (("a", "b", "height"), lambda a, b, h: (a + b) * h / 2, r"A = \frac{1}{2}(a + b) h", "area"),
    ("cube", "volume"): (("side",), lambda a: a**3, r"V = a^3", "volume"),
    ("cuboid", "volume"): (("length", "width", "height"), lambda a, b, c: a * b * c, r"V = l w h", "volume"),
    ("pyramid", "volume"): (("base", "height"), lambda a, h: a * h / 3, r"V = \frac{1}{3} A h", "volume"),
}


def shape(name: str, what: str, values: list) -> Work:
    names, f, formula, topic = SHAPES[name, what]
    if len(values) != len(names) or any(not v > 0 for v in values):
        raise MathsError(f"For the {what} of a {name} I need: {', '.join(names)}.")
    w = Work(f"{what.capitalize()} of a {name}", topic).step("Use the formula", formula)
    w.step("Put the numbers in", r",\quad ".join(f"\\text{{{n}}} = {num(v)}" for n, v in zip(names, values)))
    r = f(*values)
    return w.done(nice(r) if r.has(sp.pi) else num(r), r)


# ---------------------------------------------------------------- statistics and probability

def average(kind: str, v: list) -> Work:
    if not all(x.is_real for x in v):
        raise MathsError("That needs real numbers.")
    s, n = sorted(v), len(v)
    w = Work({"mean": "Mean", "median": "Median", "mode": "Mode", "range": "Range"}.get(kind, "Standard deviation"), "averages" if kind in ("mean", "median", "mode", "range") else "standard-deviation")
    if kind == "median":
        w.step("Put the numbers in order", ", ".join(map(num, s)))
        r = s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2
        w.step("Take the middle one" if n % 2 else "There are two in the middle, so take the number halfway between them", num(r))
        return w.done(num(r), r)
    if kind == "mode":
        c = Counter(v)
        m = max(c.values())
        w.step("Count how often each number comes up", r",\; ".join(f"{num(k)}: {q}" for k, q in sorted(c.items())))
        r = sorted(k for k, q in c.items() if q == m)
        return w.done(r"\text{every number comes up once, so there is no mode}" if m == 1 else ", ".join(map(num, r)), r)
    if kind == "range":
        return w.step("Take the smallest from the biggest", f"{num(s[-1])} - {num(s[0])}").done(num(s[-1] - s[0]), s[-1] - s[0])
    mean = sum(v) / n
    w.step("Add the numbers", num(sum(v))).step(f"Divide by how many there are, {n}", f"\\bar{{x}} = {num(mean)}")
    if kind == "mean":
        return w.done(nice(mean) if len(num(mean)) < 9 else f"{num(mean)} \\approx {float(mean):.4g}", mean)
    sample = kind == "sample"
    if sample and n < 2:
        raise MathsError("A sample needs at least two numbers.")
    q = [(x - mean)**2 for x in v]
    w.step("Square how far each one is from the mean, and add them up", num(sum(q)))
    var = sum(q) / (n - 1 if sample else n)
    w.step(f"Divide by {'one less than ' if sample else ''}how many there are. That is the variance", f"{num(sum(q))} \\div {n - 1 if sample else n} = {num(var)}").step("Take the square root")
    r = sp.sqrt(var)
    return w.done(f"{'s' if sample else SIGMA} = {nice(r)}", r)


def regression(pts: list) -> Work:
    n = len(pts)
    if n < 2 or any(len(p) != 2 for p in pts) or len({p[0] for p in pts}) < 2:
        raise MathsError("That needs at least two points with different x, like (1, 2), (2, 3), (3, 5).")
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    mx, my = sum(xs) / n, sum(ys) / n
    sxy, sxx, syy = sum((a - mx) * (b - my) for a, b in pts), sum((a - mx)**2 for a in xs), sum((b - my)**2 for b in ys)
    b = sxy / sxx
    w = Work("Line of best fit", "regression").step("Find the two means", f"\\bar{{x}} = {num(mx)}, \\quad \\bar{{y}} = {num(my)}")
    w.step("Multiply how far each point is from the means, and add up", f"S_{{xy}} = {num(sxy)}, \\quad S_{{xx}} = {num(sxx)}").step("Their ratio is the slope", f"b = \\frac{{S_{{xy}}}}{{S_{{xx}}}} = {nice(b)}")
    a = my - b * mx
    w.step("The line goes through the point of the two means", f"a = \\bar{{y}} - b\\bar{{x}} = {nice(a)}")
    if syy != 0:
        w.step("How well it fits, from -1 to 1", f"r = \\frac{{S_{{xy}}}}{{\\sqrt{{S_{{xx}} S_{{yy}}}}}} \\approx {float(sxy / sp.sqrt(sxx * syy)):.4f}")
    return w.done(f"y = {tex(b * sp.Symbol('x') + a)}", (a, b))


def choose(n, k, order: bool = False) -> Work:
    n, k = _whole([n, k], 1000)
    if not 0 <= k <= n:
        raise MathsError("You can't choose more than there are.")
    v = sp.ff(n, k) if order else sp.binomial(n, k)
    w = Work("Count arrangements" if order else "Count selections", "counting").step("The order matters" if order else "The order doesn't matter, so divide by the ways to arrange what was chosen",
             r"\frac{n!}{(n - k)!}" if order else r"\binom{n}{k} = \frac{n!}{k!(n - k)!}")
    w.step("Put the numbers in", f"\\frac{{{n}!}}{{{'' if order else f'{k}!' + TIMES}{n - k}!}}")
    return w.done(v, v)


def binomial(n, p, k, tail: str = "=") -> Work:
    n, k = _whole([n, k], 1000)
    if not 0 <= p <= 1 or not 0 <= k <= n:
        raise MathsError("That needs a probability from 0 to 1, and no more successes than tries.")
    w = Work("Binomial probability", "binomial-distribution").step("The chance of exactly k successes in n tries", r"P(X = k) = \binom{n}{k} p^k (1 - p)^{n - k}")

    def one(i):
        return sp.binomial(n, i) * p**i * (1 - p)**(n - i)
    rng = {"=": range(k, k + 1), "<=": range(k + 1), ">=": range(k, n + 1), "<": range(k), ">": range(k + 1, n + 1)}[tail]
    if tail == "=":
        w.step("Put the numbers in", f"\\binom{{{n}}}{{{k}}} \\times {num(p)}^{{{k}}} \\times {num(1 - p)}^{{{n - k}}}")
    else:
        w.step("Add the chances of every number that counts", f"\\sum_{{i={min(rng, default=0)}}}^{{{max(rng, default=0)}}} P(X = i)")
    v = sum((one(i) for i in rng), sp.S.Zero)
    sign = {"<=": r"\le", ">=": r"\ge"}.get(tail, tail)
    return w.done(f"P(X {sign} {k}) \\approx {float(v):.4g}", v)


def normal(mu, sd, a=None, b=None) -> Work:
    if not sd > 0:
        raise MathsError("A standard deviation is more than zero.")
    w = Work("Normal probability", "normal-distribution").step("Count how many standard deviations it is from the mean", r"z = \frac{x - \mu}{\sigma}")

    def phi(z):
        return (1 + sp.erf(z / sp.sqrt(2))) / 2
    zs = {}
    for n, v in (("a", a), ("b", b)):
        if v is not None:
            zs[n] = (v - mu) / sd
            w.step("Put the numbers in", f"z = \\frac{{{num(v)} - {num(mu)}}}{{{num(sd)}}} = {float(zs[n]):.4g}")
    hi, lo = phi(zs["b"]) if "b" in zs else sp.S.One, phi(zs["a"]) if "a" in zs else sp.S.Zero
    w.step("Look the values up in the table of the normal curve", f"{float(hi):.4f} - {float(lo):.4f}")
    left, right = (f"{num(a)} < " if a is not None else ""), (f" < {num(b)}" if b is not None else "")
    return w.done(f"P({left}X{right}) \\approx {float(hi - lo):.4f}", hi - lo)


def evaluate(x: sp.Expr, shown: str) -> Work:
    w = Work("Work out a value", "order-of-operations").step("Start with", shown)
    if x.has(sp.I):
        return complex_value(x, shown)
    if re.search(r"(?<![a-z\\])(sin|cos|tan)(?!h)", shown) and not re.search(r"deg|pi", shown):
        w.step("Angles are in radians here. For degrees, write sin(30°)")
    if x.has(sp.sin, sp.cos, sp.tan) or "sin" in shown or "cos" in shown or "tan" in shown:
        w.topic = "trig-ratios"
    v = sp.simplify(x)
    return w.step("Work it out exactly", v).done(nice(v), v)
