"""MathML -> how a teacher says it, for the voice at the board. Not every reading is unique; the formula is on the board beside it."""
from __future__ import annotations

import re
from xml.etree import ElementTree

_GREEK = dict(zip("αβγδεζηθκλμνξπρστφχψωΓΔΘΛΣΦΨΩΠ", "alpha beta gamma delta epsilon zeta eta theta kappa lambda mu nu xi pi rho sigma tau phi chi psi omega gamma delta theta lambda sigma phi psi omega pi".split()))
_SAY = _GREEK | {
    "+": "plus", "−": "minus", "=": "equals", "·": "times", "×": "times", "÷": "divided by", "/": "over", "±": "plus or minus", "∓": "minus or plus", "≤": "is at most", "≥": "is at least",
    "<": "is less than", ">": "is more than", "≠": "is not", "≈": "is about", "≡": "is congruent to", "∼": "is like", "≅": "is the same shape as", "∝": "is proportional to", "→": "goes to",
    "↦": "goes to", "←": "comes from", "↔": "swaps with", "≪": "is far less than", "⊃": "contains", "⇒": "so", "⇔": "exactly when", "∈": "in", "∉": "not in", "⊂": "inside", "⊆": "inside", "∪": "union", "∩": "and also", "∖": "without", "∧": "and", "∨": "or",
    "¬": "not", "∀": "for every", "∃": "there is", "∂": "partial", "∇": "del", "|": ",", "‖": ",", "∘": "after", "⊕": "plus", "⊗": "tensor", "⊥": "at right angles to", "∥": "parallel to", "∠": "angle",
    "∞": "infinity", "∅": "the empty set", "…": "and so on", "⋯": "and so on", "⋮": "", "⋱": "", "∴": "so", "ℝ": "the reals", "ℕ": "the natural numbers", "ℤ": "the whole numbers", "ℚ": "the fractions",
    "ℂ": "the complex numbers", "𝔼": "E", "𝔽": "F", "ℵ": "aleph", "ℓ": "L", "!": "factorial", "%": "percent", ":": "to", ",": ",", ";": ",", "∑": "the sum", "∏": "the product", "∫": "the integral",
    "∬": "the double integral", "∭": "the triple integral", "∮": "the integral round", "⋃": "the union", "⋂": "the intersection", "′": "prime", "″": "double prime", "°": "degrees", "△": "triangle",
    "sin": "sine", "cos": "cosine", "tan": "tangent", "sec": "secant", "csc": "cosecant", "cot": "cotangent", "sinh": "shine", "cosh": "cosh", "tanh": "than", "arcsin": "arc sine", "arccos": "arc cosine",
    "arctan": "arc tangent", "ln": "log", "lim": "the limit", "det": "the determinant of", "gcd": "the G C D of", "lcm": "the L C M of", "dx": "d x", "deg": "the degree of", "ker": "the kernel of", "dim": "the dimension of",
    "max": "the largest", "min": "the smallest", "sup": "the supremum", "inf": "the infimum", "exp": "e to the", "mod": "mod", "⟨": ",", "⟩": ",", "⌊": "the floor of", "⌋": "", "⌈": "the ceiling of", "⌉": "", "{": ",", "}": ",", "*": "star", "∗": "star"}
_POWER = {"2": "squared", "3": "cubed", "′": "prime", "″": "double prime", "′′": "double prime", "′′′": "triple prime", "‴": "triple prime", "−1": "inverse", "T": "transposed", "∗": "star", "*": "star", "°": "degrees", "∘": "degrees", "c": "complement"}
_OF = set("fghFGHPEN")


def _text(e) -> str:
    return "".join(e.itertext()).strip()


def _kids(es: list) -> str:
    out: list[str] = []
    inside = False                                                              # | |
    for i, e in enumerate(es):
        t, before = _text(e), _text(es[i - 1]) if i else ""
        if e.tag == "mo" and t in "([":
            single = [_text(x) for x in es[i + 1:i + 3]][1:] == [")"] and len(_text(es[i + 1])) == 1        # y(0)
            called = before and es[i - 1].tag in ("mi", "msup", "msub") and (before[0] in _OF or before.endswith("′") or single and es[i - 1].tag == "mi")
            factor = before and (es[i - 1].tag in ("mn", "mi", "mfrac", "msup", "msub") or before in ")]") and not called
            out.append("of" if called else "times," if factor else ",")
        elif e.tag == "mo" and t in ")]":
            out.append(",")
        elif e.tag == "mo" and t == "|":
            if e.get("lspace") is None:
                out.append("given")                                             # \\mid
            else:
                out.append("," if (inside := not inside) is False else "the size of")
        elif e.tag == "mspace":
            out.append("," if float(e.get("width", "0").removesuffix("em") or 0) >= 1 else "")
        else:
            out.append(_say(e))
    return " ".join(o for o in out if o)


def _big(e) -> bool:
    return _text(e) in "∑∏∫∬∭∮⋃⋂" or _text(e) == "lim"


def _under(what: str, low: str, high: str | None = None) -> str:
    if what == "the limit":
        return f"the limit, as {low}, of"
    return f"{what} from {low} to {high} of" if high else f"{what} over {low} of"


def _say(e) -> str:
    k = list(e)
    match e.tag:
        case "mn":
            return _text(e)
        case "mi" | "mo":
            t = _text(e)
            return _SAY.get(t, t)
        case "mtext":
            return _text(e).replace("\u00a0", " ")
        case "mspace":
            return ""
        case "mfrac":
            a, b = _text(k[0]), _text(k[1])
            if e.get("linethickness") == "0":
                return f"{_say(k[0])} choose {_say(k[1])}"
            if a.startswith(("d", "∂")) and b.startswith(("d", "∂")) and len(b) > 1:
                return f"{_say(k[0])} by {_say(k[1])}"
            if (a, b) in (("1", "2"), ("1", "3"), ("1", "4"), ("3", "4"), ("2", "3")):
                return {"12": "a half", "13": "a third", "14": "a quarter", "34": "three quarters", "23": "two thirds"}[a + b]
            both = f"{_say(k[0])} over {_say(k[1])}"
            return f"{both}," if max(len(a), len(b)) > 3 else both
        case "msqrt":
            return f"the square root of {_kids(k)}" + ("," if len(_text(e)) > 2 else "")
        case "mroot":
            n = _text(k[1])
            return f"the {'cube' if n == '3' else n + 'th'} root of {_say(k[0])}"
        case "msup" | "mover":
            t = _text(k[1])
            if e.tag == "mover" and e.get("accent"):
                return _say(k[0]) + {"→": "", "^": " hat", "¯": " bar", "˙": " dot", "¨": " double dot", "~": " tilde"}.get(t, "")
            base = "" if _text(k[0]) in (")", "]", "|") else _say(k[0])
            closing = ", all" if not base else ""
            return f"{base}{closing} " + (_POWER.get(t) or f"to the {_say(k[1])}")
        case "msub" | "munder":
            if _big(k[0]):
                return _under(_say(k[0]), _say(k[1]))
            return f"log base {_say(k[1])} of" if _text(k[0]) == "log" else f"{_say(k[0])} {_say(k[1])}"
        case "msubsup" | "munderover":
            if _big(k[0]):
                return _under(_say(k[0]), _say(k[1]), _say(k[2]))
            if _text(k[0])[-1:] in (")", "]", "|"):
                return f"{_say(k[0]) if len(_text(k[0])) > 1 else ''}, from {_say(k[1])} to {_say(k[2])}"
            t = _text(k[2])
            return f"{_say(k[0])} {_say(k[1])} " + (_POWER.get(t) or f"to the {_say(k[2])}")
        case "mtable":
            return "the rows " + "; ".join(", ".join(_say(c) for c in row) for row in k) + ";"
    return _kids(k)


def spoken(mathml: str) -> str:
    s = _say(ElementTree.fromstring(mathml))
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"\s*,(?:\s*,)+", ",", s)
    return re.sub(r"\s+([,;])", r"\1", s).strip(" ,;")


def sentence(text: str) -> str:
    """A written sentence for the voice: the few signs in it as words."""
    text = re.sub(r"[ε-ωα-δΔΣ]", lambda m: _GREEK.get(m[0], m[0]), text)
    text = re.sub(r"\|([^|]+)\|", r"the size of \1", text)
    text = re.sub(r"\[\[.*?\]\]", "this matrix", text)
    text = re.sub(r"log_(\w+)", r"log base \1 of", text)
    text = re.sub(r"\^(?:\{([^}]*)\}|\(([^)]*)\)|(-?\w+))", lambda m: {"2": " squared", "3": " cubed"}.get(p := m[1] or m[2] or m[3], f" to the {p}"), text)
    text = re.sub(r"[{}_]|^(?=<)", " ", text).replace("  ", " ")
    for a, b in ((" * ", " times "), (" -> ", " goes to "), (" = ", " equals "), (" + ", " plus "), (" - ", " minus "), (" < ", " is less than "), (" > ", " is more than "), ("²", " squared"), ("³", " cubed"), ("√", "root "), ("∞", "infinity")):
        text = text.replace(a, b)
    return text.strip()
