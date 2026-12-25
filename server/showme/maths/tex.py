"""TeX -> MathML, for the part of TeX that SymPy prints and the topics use. Browsers draw MathML themselves, so a page needs no
library for it, and it works without the internet."""
from __future__ import annotations

import re
from html import escape

_SYMBOLS = {
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε", "varepsilon": "ε", "zeta": "ζ", "eta": "η", "theta": "θ", "kappa": "κ",
    "lambda": "λ", "mu": "μ", "nu": "ν", "xi": "ξ", "pi": "π", "rho": "ρ", "sigma": "σ", "tau": "τ", "phi": "φ", "varphi": "φ", "chi": "χ", "psi": "ψ",
    "omega": "ω", "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ", "Sigma": "Σ", "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω", "Pi": "Π", "infty": "∞",
    "ell": "ℓ", "emptyset": "∅", "hbar": "ħ", "aleph": "ℵ", "dots": "…", "ldots": "…", "cdots": "⋯", "vdots": "⋮", "ddots": "⋱"}
_OPERATORS = {
    "cdot": "·", "times": "×", "div": "÷", "pm": "±", "mp": "∓", "le": "≤", "leq": "≤", "ge": "≥", "geq": "≥", "ne": "≠", "neq": "≠", "approx": "≈",
    "equiv": "≡", "sim": "∼", "cong": "≅", "propto": "∝", "to": "→", "rightarrow": "→", "mapsto": "↦", "leftarrow": "←", "leftrightarrow": "↔", "ll": "≪", "supset": "⊃", "rightleftarrows": "⇄", "Rightarrow": "⇒", "implies": "⇒", "iff": "⇔",
    "Leftrightarrow": "⇔", "in": "∈", "notin": "∉", "subset": "⊂", "subseteq": "⊆", "cup": "∪", "cap": "∩", "setminus": "∖", "wedge": "∧", "land": "∧",
    "vee": "∨", "lor": "∨", "neg": "¬", "forall": "∀", "exists": "∃", "partial": "∂", "nabla": "∇", "mid": "|", "vert": "|", "lvert": "|", "rvert": "|",
    "|": "‖", "Vert": "‖", "circ": "∘", "oplus": "⊕", "otimes": "⊗", "perp": "⊥", "parallel": "∥", "angle": "∠", "langle": "⟨", "rangle": "⟩",
    "lfloor": "⌊", "rfloor": "⌋", "lceil": "⌈", "rceil": "⌉", "{": "{", "}": "}", "colon": ":", "triangle": "△", "therefore": "∴", "prime": "′", "ast": "∗", "%": "%", "#": "#", "&": "&", "$": "$"}
_BIG = {"sum": "∑", "prod": "∏", "int": "∫", "iint": "∬", "iiint": "∭", "oint": "∮", "bigcup": "⋃", "bigcap": "⋂"}
_NAMES = set("sin cos tan sec csc cot sinh cosh tanh coth arcsin arccos arctan log ln exp det dim ker gcd lcm max min sup inf deg arg mod Pr".split())
_ACCENTS = {"vec": "→", "hat": "^", "bar": "¯", "overline": "¯", "dot": "˙", "ddot": "¨", "tilde": "~"}
_SPACES = {",": ".17em", ";": ".28em", ":": ".22em", " ": ".33em", "quad": "1em", "qquad": "2em", "!": "0"}
_BOARD = dict(zip("RNZQCPEF", "ℝℕℤℚℂℙ𝔼𝔽"))
_IGNORED = {"displaystyle", "textstyle", "limits", "nolimits", "big", "Big", "bigg", "Bigg", "bigl", "bigr", "Bigl", "Bigr"}
_TOKEN = re.compile(r"\\[a-zA-Z]+|\\.|\d+(?:\.\d+)?|\S| +")


class TexError(ValueError):
    pass


class _Tex:
    def __init__(self, src: str):
        self.t = _TOKEN.findall(src.replace("\n", " "))
        self.i = 0

    def skip(self):
        while self.i < len(self.t) and self.t[self.i].isspace():
            self.i += 1

    def peek(self) -> str:
        self.skip()
        return self.t[self.i] if self.i < len(self.t) else ""

    def next(self) -> str:
        t = self.peek()
        if not t:
            raise TexError("ends too soon")
        self.i += 1
        return t

    def raw(self) -> str:
        """The text in { }, as it is."""
        if self.next() != "{":
            raise TexError("{ expected")
        out, depth = "", 1
        while self.i < len(self.t):
            t = self.t[self.i]
            self.i += 1
            depth += (t == "{") - (t == "}")
            if not depth:
                return out
            out += t
        raise TexError("} expected")

    def row(self, *ends: str) -> str:
        out, last = [], ""
        while (t := self.peek()) and t not in ends:
            item = self.scripts()
            if t in ("-", "\\pm", "\\mp") and (not last or last in "=+-<>(,[|" or last[1:] in _OPERATORS or last[1:] in _SPACES or last in ("\\pm", "\\text")):
                item = item.replace("<mo", '<mo form="prefix"', 1)            # a sign, not a subtraction
            out.append(item)
            after = self.peek()
            if t[1:] in _NAMES and (after.isalnum() or after[1:] in _SYMBOLS or after in ("\\frac", "\\sqrt")):
                out.append('<mspace width="0.17em"/>')
            last = t
        return out[0] if len(out) == 1 else f"<mrow>{''.join(out)}</mrow>"

    def arg(self) -> str:
        if self.peek() == "{":
            self.next()
            r = self.row("}")
            self.next()
            return r
        return self.atom()[0]

    def scripts(self) -> str:
        base, over = self.atom()
        sub = sup = None
        while (t := self.peek()) in ("_", "^", "'", "\\limits"):
            self.next()
            if t == "_":
                sub = self.arg()
            elif t == "^":
                sup = self.arg()
            elif t == "'":
                n = 1
                while self.peek() == "'":
                    self.next()
                    n += 1
                sup = f"<mo>{'′' * n}</mo>"
        if sub is None and sup is None:
            return base
        kind = ("munderover", "munder", "mover") if over else ("msubsup", "msub", "msup")
        if sub is not None and sup is not None:
            return f"<{kind[0]}>{base}{sub}{sup}</{kind[0]}>"
        k = kind[1] if sub is not None else kind[2]
        return f"<{k}>{base}{sub if sub is not None else sup}</{k}>"

    def fence(self) -> str:
        t = self.next()
        return "" if t == "." else escape(_OPERATORS.get(t[1:], t[1:]) if t.startswith("\\") else t)

    def atom(self) -> tuple[str, bool]:
        """(MathML, whether its limits go above and below)."""
        t = self.next()
        if t == "{":
            r = self.row("}")
            self.next()
            return r, False
        if not t.startswith("\\"):
            if t[0].isdigit():
                return f"<mn>{t}</mn>", False
            if t.isalpha() or t in "∞":
                return f"<mi>{t}</mi>", False
            if t in "}&":
                raise TexError(f"stray {t}")
            stretch = ' stretchy="false" lspace="0" rspace="0"' if t == "|" else ' stretchy="false"' if t in "()[]" else ""
            return f"<mo{stretch}>{escape('−' if t == '-' else t)}</mo>", False
        c = t[1:]
        if c in _SYMBOLS:
            return f"<mi>{_SYMBOLS[c]}</mi>", False
        if c in _OPERATORS:
            still = ' stretchy="false"' if c in ("mid", "{", "}", "|") else ""
            return f"<mo{still}>{escape(_OPERATORS[c])}</mo>", False
        if c in _BIG:
            return f'<mo largeop="true">{_BIG[c]}</mo>', "int" not in c
        if c == "lim":
            return "<mo>lim</mo>", True
        if c in _NAMES:
            return f"<mi>{c}</mi>", c in ("max", "min", "sup", "inf")
        if c in _SPACES:
            return f'<mspace width="{_SPACES[c]}"/>', False
        if c in ("frac", "dfrac", "tfrac"):
            a, b = self.arg(), self.arg()
            return f"<mfrac>{a}{b}</mfrac>", False
        if c == "binom":
            a, b = self.arg(), self.arg()
            return f'<mrow><mo>(</mo><mfrac linethickness="0">{a}{b}</mfrac><mo>)</mo></mrow>', False
        if c == "sqrt":
            if self.peek() == "[":
                self.next()
                n = self.row("]")
                self.next()
                return f"<mroot>{self.arg()}{n}</mroot>", False
            return f"<msqrt>{self.arg()}</msqrt>", False
        if c in ("text", "textrm", "mbox"):
            return f"<mtext>{escape(self.raw()).replace(' ', chr(160))}</mtext>", False
        if c in ("operatorname", "mathrm"):
            return f'<mi mathvariant="normal">{escape(self.raw())}</mi>', False
        if c == "mathbb":
            return f"<mi>{''.join(_BOARD.get(x, x) for x in self.raw())}</mi>", False
        if c in ("mathbf", "boldsymbol"):
            return f'<mi style="font-weight:bold">{escape(self.raw())}</mi>', False
        if c == "mathcal":
            return f'<mi style="font-family:cursive">{escape(self.raw())}</mi>', False
        if c in _ACCENTS:
            return f'<mover accent="true">{self.arg()}<mo>{_ACCENTS[c]}</mo></mover>', False
        if c == "left":
            a = self.fence()
            body = self.row("\\right")
            self.next()
            b = self.fence()
            return f'<mrow>{f"<mo>{a}</mo>" if a else ""}{body}{f"<mo>{b}</mo>" if b else ""}</mrow>', False
        if c == "begin":
            return self.table(self.raw()), False
        if c in _IGNORED:
            return "<mrow></mrow>", False
        raise TexError(f"\\{c} is not known")

    def table(self, kind: str) -> str:
        if kind == "array":
            self.raw()
        rows, cells = [], []
        while True:
            cells.append(f"<mtd>{self.row('&', chr(92) * 2, chr(92) + 'end')}</mtd>")
            t = self.next()
            if t == "&":
                continue
            rows.append(f"<mtr>{''.join(cells)}</mtr>")
            cells = []
            if t == "\\end" or (self.peek() == "\\end" and self.next()):
                self.raw()
                break
        a, b = {"pmatrix": "()", "bmatrix": "[]", "vmatrix": "||", "cases": "{."}.get(kind, "..")
        align = ' columnalign="left"' if kind == "cases" else ""
        body = f"<mtable{align}>{''.join(rows)}</mtable>"
        return f'<mrow>{f"<mo>{a}</mo>" if a != "." else ""}{body}{f"<mo>{b}</mo>" if b != "." else ""}</mrow>'


def mathml(tex: str) -> str:
    p = _Tex(tex)
    body = p.row()
    if p.peek():
        raise TexError(f"stray {p.peek()}")
    return f'<math display="block">{body}</math>'
