"""Safe parsing of handwritten-style maths lines into SymPy objects.

Text arrives from a recogniser (a vision model or our own OCR), so it is
untrusted. SymPy's parse_expr evaluates Python, so we whitelist characters,
allow only single-letter variables, and insert implicit multiplication
ourselves before handing a fully explicit string to SymPy.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

import sympy as sp
from sympy.parsing.sympy_parser import convert_xor, parse_expr, standard_transformations

_ALLOWED = re.compile(r"^[0-9a-z+\-*/^().=\s]+$")
_TRANSFORMS = standard_transformations + (convert_xor,)
_SYMBOLS = {c: sp.Symbol(c) for c in "abcdefghijklmnopqrstuvwxyz"}

_NORMALISE = {
    "−": "-", "–": "-", "—": "-", "×": "*", "·": "*", "÷": "/", "²": "^2", "³": "^3",
    "X": "x", "Y": "y", "[": "(", "]": ")", "{": "(", "}": ")",
}


class ParseError(ValueError):
    pass


@dataclass(frozen=True)
class Line:
    """One parsed line: either an equation (lhs = rhs), a set of solutions
    (``x = 2 or x = 3``) or a bare expression."""

    raw: str
    kind: str  # "equation" | "solutions" | "expression"
    lhs: sp.Expr | None = None
    rhs: sp.Expr | None = None
    expr: sp.Expr | None = None
    var: sp.Symbol | None = None
    values: frozenset | None = None


def _normalise(text: str) -> str:
    for k, v in _NORMALISE.items():
        text = text.replace(k, v)
    text = text.strip().rstrip(".").lower()
    text = re.sub(r"\*\*", "^", text)
    return text


def _explicit_mul(text: str) -> str:
    # 2x -> 2*x, x(y) -> x*(y), )( -> )*(, xy -> x*y, )x -> )*x, 2( -> 2*(
    out = []
    prev = ""
    for ch in text.replace(" ", ""):
        if prev and (
            (prev.isdigit() or prev == "." or prev.isalpha() or prev == ")")
            and (ch.isalpha() or ch == "(")
            and not (prev == "." and ch == "(")
        ):
            out.append("*")
        elif prev == ")" and ch.isdigit():
            out.append("*")
        out.append(ch)
        prev = ch
    return "".join(out)


def parse_expr_safe(text: str) -> sp.Expr:
    text = _normalise(text)
    if not text or not _ALLOWED.match(text) or "=" in text:
        raise ParseError(f"unsupported characters in {text!r}")
    if re.search(r"[a-z]{3,}", text):
        raise ParseError("words are not maths")
    explicit = _explicit_mul(text)
    if len(explicit) > 200:
        raise ParseError("line too long")
    try:
        expr = parse_expr(explicit, local_dict=dict(_SYMBOLS), global_dict={
            "__builtins__": {}, "Integer": sp.Integer, "Float": sp.Float, "Rational": sp.Rational,
            "Symbol": sp.Symbol, "Add": sp.Add, "Mul": sp.Mul, "Pow": sp.Pow,
        }, transformations=_TRANSFORMS, evaluate=False)
    except Exception as exc:  # SymPy raises many types
        raise ParseError(f"cannot parse {text!r}: {exc}") from exc
    if not isinstance(expr, sp.Expr):
        raise ParseError(f"not an expression: {text!r}")
    return sp.nsimplify(expr, rational=True) if expr.has(sp.Float) else expr


_SPLIT_OR = re.compile(r"\s+or\s+|,|;")


def parse_line(text: str) -> Line:
    norm = _normalise(text)
    if norm.count("=") == 0:
        return Line(raw=text, kind="expression", expr=parse_expr_safe(norm))

    parts = [p for p in _SPLIT_OR.split(norm) if p.strip()]
    if len(parts) > 1:
        var, values = None, set()
        for part in parts:
            if part.count("=") == 1:
                left, right = part.split("=")
                lhs = parse_expr_safe(left)
                if var is None and isinstance(lhs, sp.Symbol):
                    var = lhs
                if lhs != var:
                    raise ParseError(f"mixed solution line {text!r}")
                values.add(sp.nsimplify(parse_expr_safe(right)))
            elif var is not None and "=" not in part:  # "x = 2, 3"
                values.add(sp.nsimplify(parse_expr_safe(part)))
            else:
                raise ParseError(f"cannot read solutions in {text!r}")
        return Line(raw=text, kind="solutions", var=var, values=frozenset(values))

    if norm.count("=") != 1:
        raise ParseError(f"chained equalities are not supported yet: {text!r}")
    left, right = norm.split("=")
    return Line(raw=text, kind="equation", lhs=parse_expr_safe(left), rhs=parse_expr_safe(right))
