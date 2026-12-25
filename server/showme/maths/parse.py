"""Typed maths -> SymPy, for the how-to pages.

What people type is untrusted, so nothing is evaluated as Python: a small recursive-descent parser builds the expression
itself, and refuses what would take for ever (9^9^9, 5000!). Wider than reasoning/mathparse.py, which reads what the
handwriting reader can write.
"""
from __future__ import annotations

import re

import sympy as sp


class MathsError(ValueError):
    """Said to the person who asked."""


FUNCTIONS = {
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan, "sec": sp.sec, "cosec": sp.csc, "csc": sp.csc, "cot": sp.cot,
    "arcsin": sp.asin, "arccos": sp.acos, "arctan": sp.atan, "asin": sp.asin, "acos": sp.acos, "atan": sp.atan,
    "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh, "arsinh": sp.asinh, "arcosh": sp.acosh, "artanh": sp.atanh,
    "ln": sp.log, "log": lambda x: sp.log(x, 10), "exp": sp.exp, "sqrt": sp.sqrt, "cbrt": lambda x: -sp.cbrt(-x) if x.is_negative else sp.cbrt(x), "abs": sp.Abs,
    "conj": sp.conjugate, "re": sp.re, "im": sp.im, "gamma": sp.gamma, "floor": sp.floor, "ceil": sp.ceiling, "heaviside": sp.Heaviside,
}
CONSTANTS = {"pi": sp.pi, "e": sp.E, "i": sp.I, "inf": sp.oo, "infinity": sp.oo}
GREEK = ["alpha", "beta", "delta", "epsilon", "theta", "lambda", "mu", "sigma", "phi", "omega", "rho", "tau"]
_WORDS = sorted([*FUNCTIONS, *CONSTANTS, *GREEK], key=len, reverse=True)
_PLAIN = {"−": "-", "–": "-", "—": "-", "×": "*", "·": "*", "⋅": "*", "÷": "/", "√": "sqrt", "π": "pi", "∞": "inf", "≤": "<=", "≥": ">=", "≠": "!=",
          "θ": "theta", "λ": "lambda", "°": " deg", "**": "^", "’": "'", "′": "'", "²": "^2", "³": "^3", "½": "(1/2)", "¼": "(1/4)", "¾": "(3/4)"}
_TOKEN = re.compile(r"\s*(?:(\d+\.\d+|\.\d+|\d+)|([a-z]+|E)|(.))")
MAX_LENGTH = 300


def plain(text: str) -> str:
    for a, b in _PLAIN.items():
        text = text.replace(a, b)
    return re.sub(r"\s+", " ", text).strip()


def lower(text: str) -> str:
    """Small letters, but E stays when it is a quantity (E = mc^2) and not the number e."""
    return re.sub(r"\bE\b(?=\s*=)|(?<==)\s*E\b(?!\s*\^)", "\x01", text).lower().replace("\x01", " E")


def symbol(name: str) -> sp.Symbol:
    return sp.Symbol(name)


def _tokens(text: str) -> list[tuple[str, str]]:
    out = []
    for num, word, other in _TOKEN.findall(text):
        if num:
            out.append(("num", num))
        while word:
            if word.startswith("deg"):
                out.append(("deg", "deg"))
                word = word[3:]
                continue
            w = next((k for k in _WORDS if word.startswith(k)), word[0])
            out.append(("fn" if w in FUNCTIONS else "name", w))
            word = word[len(w):]
        if other.strip():
            out.append(("op", other))
    return out


def small_power(base: sp.Expr, power: sp.Expr) -> sp.Expr:
    if base.is_number and power.is_number:
        size, up = abs(sp.N(base)), abs(sp.N(power))
        if not (up.is_finite and size.is_finite) or (size > 1 and up * sp.log(size, 10) > 2000) or up > 10**6:
            raise MathsError("That power is too big to write out.")
    elif power.is_number and abs(sp.N(power)) > 60 or power.has(sp.oo):
        raise MathsError("That power is too big for me to work with.")
    return base ** power


class _Parser:
    def __init__(self, text: str, variables: bool):
        if len(text) > MAX_LENGTH:
            raise MathsError("That's too long for me. Try one part of it.")
        self.t, self.i, self.depth, self.bars, self.variables = _tokens(text), 0, 0, 0, variables

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else ("end", "")

    def take(self, op: str) -> bool:
        if self.peek() == ("op", op):
            self.i += 1
            return True
        return False

    def sum(self) -> sp.Expr:
        self.depth += 1
        if self.depth > 40:
            raise MathsError("There are too many brackets inside one another.")
        out = self.product()
        while self.peek() in (("op", "+"), ("op", "-")):
            up = self.t[self.i][1] == "+"
            self.i += 1
            nxt = self.product()
            out = out + nxt if up else out - nxt
        self.depth -= 1
        return out

    def product(self) -> sp.Expr:
        out = self.signed()
        while True:
            if self.take("*"):
                out = out * self.signed()
            elif self.take("/"):
                by = self.signed()
                if by == 0:
                    raise MathsError("That divides by zero, which has no value.")
                out = out / by
            elif self.starts():
                out = out * self.power()
            else:
                return out

    def starts(self) -> bool:
        kind, v = self.peek()
        return kind in ("num", "fn", "name") or v == "(" or (v == "|" and not self.bars)

    def signed(self) -> sp.Expr:
        if self.take("-"):
            return -self.signed()
        if self.take("+"):
            return self.signed()
        return self.power()

    def power(self) -> sp.Expr:
        base = self.after(self.atom())
        return self.after(small_power(base, self.signed())) if self.take("^") else base

    def after(self, x: sp.Expr) -> sp.Expr:
        while True:
            if self.peek()[0] == "deg":
                self.i += 1
                x = x * sp.pi / 180
            elif self.take("!"):
                if x.is_number and not (x.is_Integer and 0 <= x <= 500):
                    raise MathsError("I work out factorials of whole numbers from 0 to 500.")
                x = sp.factorial(x)
            else:
                return x

    def atom(self) -> sp.Expr:
        kind, v = self.peek()
        self.i += 1
        if kind == "num":
            return sp.Rational(v)
        if kind == "name":
            if v in CONSTANTS:
                return CONSTANTS[v]
            if not self.variables:
                raise MathsError(f"I expected only numbers here, not {v!r}.")
            return symbol(v)
        if kind == "fn":
            return self.function(v)
        if v == "(":
            x = self.sum()
            if not self.take(")"):
                raise MathsError("A bracket isn't closed.")
            return x
        if v == "|":
            self.bars += 1
            x = self.sum()
            self.bars -= 1
            if not self.take("|"):
                raise MathsError("A | isn't closed.")
            return sp.Abs(x)
        raise MathsError(f"I can't read {v!r} there." if v else "Something is missing at the end.")

    def function(self, name: str) -> sp.Expr:
        f, base, power = FUNCTIONS[name], None, None
        if name == "log" and self.take("_"):
            base = self.atom()
        if self.take("^"):                                  # sin^2 x
            power = self.signed()
        if self.peek() == ("op", "("):
            x = self.atom()
        else:                                               # sin 2x
            x = self.after(self.atom())
            if self.take("^"):
                x = small_power(x, self.signed())
            while self.peek()[0] in ("num", "name"):
                x = x * self.power()
        if name in ("exp",):
            small_power(sp.E, x)
        y = sp.log(x, base) if base is not None else f(x)
        if y.has(sp.zoo, sp.nan):
            raise MathsError(f"{name} has no value there.")
        if power == -1 and name in ("sin", "cos", "tan"):
            return FUNCTIONS["a" + name](x)
        return y if power is None else small_power(y, power)


def expression(text: str, variables: bool = True) -> sp.Expr:
    p = _Parser(re.sub(r"[A-DF-Z]", lambda m: m[0].lower(), plain(text)), variables)
    if not p.t:
        raise MathsError("Something is missing.")
    x = p.sum()
    if p.peek()[0] != "end":
        raise MathsError(f"I can't read {p.peek()[1]!r} there.")
    if x.has(sp.zoo, sp.nan):
        raise MathsError("That divides by zero, which has no value.")
    return x


def numbers(text: str) -> list[sp.Expr]:
    out = [expression(p, variables=False) for p in re.split(r"[,;]|\band\b", text) if p.strip()]
    if not out:
        raise MathsError("I need some numbers for that.")
    if len(out) > 60:
        raise MathsError("That's more numbers than I can show steps for.")
    return out


def split_top(text: str, by: str = ",") -> list[str]:
    """Split at commas that are not inside brackets."""
    out, depth, cur = [], 0, ""
    for ch in text:
        depth += (ch in "([{") - (ch in ")]}")
        if ch == by and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    return [p for p in [*out, cur] if p.strip()]


def matrices(text: str) -> list[sp.Matrix]:
    """Every [[1, 2], [3, 4]] in the text."""
    out = []
    for m in re.finditer(r"\[\s*(\[[^\[\]]*\]\s*,?\s*)+\]", text):
        rows = [[expression(c) for c in split_top(r)] for r in re.findall(r"\[([^\[\]]*)\]", m[0])]
        if len({len(r) for r in rows}) != 1 or not rows[0]:
            raise MathsError("Every row of a matrix needs the same number of entries.")
        if len(rows) > 6 or len(rows[0]) > 7:
            raise MathsError("I show the steps for matrices up to 6 by 7.")
        out.append(sp.Matrix(rows))
    return out


def vectors(text: str) -> list[sp.Matrix]:
    """Every (1, 2, 3) in the text."""
    out = [sp.Matrix([expression(c) for c in split_top(m)]) for m in re.findall(r"\(([^()]*,[^()]*)\)", text)]
    if any(len(v) > 6 for v in out):
        raise MathsError("I show the steps for vectors with up to 6 parts.")
    return out
