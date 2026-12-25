"""More real handwriting for training: the inks the reader's own alphabet cannot express.

ShowMe reads 72 characters, and only 3% of MathWriting's human inks use nothing else. A fifth of them are still a single
line, with a subscript, a comma or a Greek letter in it, and in many of the rest a fraction bar separates two single
lines. This module turns those into training lines too, in a wider alphabet. The reader learns strokes and writers from all
of them; the extra characters are dropped again before the model is saved (``narrow``), so what ships is unchanged in shape.

Training only: nothing here runs in the server or the browser.
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

from .data import _NS, CHARS

# LaTeX that puts things above one another, or that is not a symbol at all.
_STACKED = set(r"""\frac \sqrt \begin \end \overline \underline \hat \widehat \tilde \widetilde \vec \dot \ddot \bar \binom \check \acute
\grave \breve \substack \overbrace \underbrace \overrightarrow \stackrel \overset \underset \\ \hline \atop \not""".split())
_LIMITS = set(r"\sum \prod \lim \bigcup \bigcap \int \oint \iint \iiint \bigoplus \bigvee \bigwedge \coprod \max \min \sup \inf".split())
_ALIAS = {r"\times": "*", r"\cdot": "*", r"\div": "/", r"\{": "{", r"\}": "}", r"\lbrace": "{", r"\rbrace": "}",
          r"\backslash": "\\", r"\|": "‖", r"\%": "%", r"\#": "#", r"\&": "&", r"\$": "$", r"\_": "ˍ"}
_SPACES = {r"\ ", r"\,", r"\!", r"\;", r"\:", r"\quad", r"\qquad"}
_TOKEN = re.compile(r"\\[a-zA-Z]+|\\.|\S")

MAX_TOKENS = 30


class NotALine(ValueError):
    pass


def _tree(tokens: list[str], i: int = 0, closing: bool = False) -> tuple[list, int]:
    """Nested lists for { } groups."""
    out: list = []
    while i < len(tokens):
        t = tokens[i]
        if t == "{":
            sub, i = _tree(tokens, i + 1, True)
            out.append(sub)
            continue
        if t == "}":
            if not closing:
                raise NotALine
            return out, i + 1
        out.append(t)
        i += 1
    if closing:
        raise NotALine
    return out, i


def _flat(node: list, depth: int = 0) -> list[str]:
    """The tokens of a one-line expression, left to right. ShowMe's format: x^2, x^(2n)."""
    out: list[str] = []
    i = 0
    while i < len(node):
        t = node[i]
        if isinstance(t, list):
            out += _flat(t, depth)
        elif t in _SPACES:
            pass
        elif t in _STACKED or (t in _LIMITS and i + 1 < len(node) and node[i + 1] in ("_", "^")):
            raise NotALine
        elif t in ("^", "_"):
            if i + 1 >= len(node) or depth >= 2:
                raise NotALine
            nxt = node[i + 1]
            body = _flat(nxt if isinstance(nxt, list) else [nxt], depth + 1)
            if not body:
                raise NotALine
            if t == "^" and set(body) == {r"\prime"}:
                out += body
            else:
                out += [t, *body] if len(body) == 1 else [t, "(", *body, ")"]
            i += 1
        elif t == r"\mathbb":
            if i + 1 >= len(node):
                raise NotALine
            out.append(r"\mathbb" + "".join(_flat([node[i + 1]])))
            i += 1
        else:
            out.append(_ALIAS.get(t, t))
        i += 1
    return out


def line_tokens(latex: str) -> list[str] | None:
    """Tokens of a one-line expression, or None. Lines in the reader's own alphabet come out as its own characters."""
    try:
        out = _flat(_tree(_TOKEN.findall(latex))[0])
    except NotALine:
        return None
    return out if 0 < len(out) <= MAX_TOKENS else None


def fraction_parts(latex: str) -> list[list[str] | None] | None:
    """[before, numerator, denominator, after] of an expression with one fraction at the top level and no other."""
    try:
        tree = _tree(_TOKEN.findall(latex))[0]
        at = [i for i, t in enumerate(tree) if t == r"\frac"]
        if len(at) != 1 or at[0] + 2 >= len(tree):
            return None
        k = at[0]
        if k + 3 < len(tree) and tree[k + 3] in ("^", "_"):
            return None
        return [_flat([p] if isinstance(p, str) else p) for p in (tree[:k], tree[k + 1], tree[k + 2], tree[k + 3:])]
    except NotALine:
        return None


def cut_at_bar(strokes: list[np.ndarray]) -> list[list[np.ndarray]] | None:
    """[before, above, below, after] the fraction bar: the widest flat stroke with ink over and under it."""
    lo, hi = (np.array([f(s, axis=0) for s in strokes]) for f in (np.min, np.max))
    mid, size = (lo + hi) / 2, hi - lo
    best = None
    for i in np.argsort(-size[:, 0]):
        if size[i, 0] <= 0 or size[i, 1] > 0.25 * size[i, 0]:
            continue
        slack = 0.08 * size[i, 0]
        inside = (mid[:, 0] > lo[i, 0] - slack) & (mid[:, 0] < hi[i, 0] + slack)
        inside[i] = False
        above, below = inside & (mid[:, 1] < mid[i, 1]), inside & (mid[:, 1] > mid[i, 1])
        if above.any() and below.any():
            # A clean cut: nothing crosses the bar's height by much.
            deep = 0.35 * max(np.ptp(np.r_[lo[above, 1], hi[above, 1]]), np.ptp(np.r_[lo[below, 1], hi[below, 1]]))
            if (hi[above, 1] - mid[i, 1]).max() < deep and (mid[i, 1] - lo[below, 1]).max() < deep:
                best = i, above, below
            break
    if best is None:
        return None
    i, above, below = best
    rest = ~(above | below)
    rest[i] = False
    left = rest & (mid[:, 0] < mid[i, 0])
    return [[s for s, k in zip(strokes, m) if k] for m in (left, above, below, rest & ~left)]


def read_wide(path: Path) -> list[tuple[list[np.ndarray], list[str], str]]:
    """Training lines from one InkML file: (strokes, tokens, "line" or "fraction")."""
    root = ET.parse(path).getroot()
    notes = {a.get("type"): a.text or "" for a in root.findall(f"{_NS}annotation")}
    latex = notes.get("normalizedLabel") or notes.get("label")
    if not latex:
        return []
    whole = line_tokens(latex)
    parts = fraction_parts(latex) if whole is None else None
    if whole is None and parts is None:
        return []
    strokes = []
    for tr in root.findall(f"{_NS}trace"):
        pts = [p.split() for p in (tr.text or "").strip().strip(",").split(",") if p.strip()]
        if pts:
            strokes.append(np.array([[float(p[0]), float(p[1])] for p in pts], np.float32))
    if not strokes:
        return []
    if whole is not None:
        return [(strokes, whole, "line")]
    cut = cut_at_bar(strokes)
    # Ink where the label has none, or the reverse: the cut is wrong somewhere, so none of it is used.
    if cut is None or any(bool(ink) != bool(text) for ink, text in zip(cut, parts)):
        return []
    return [(ink, text, "fraction") for ink, text in zip(cut, parts) if 1 < len(text) <= MAX_TOKENS]


def alphabet(token_lists, least: int = 30) -> list[str]:
    """The reader's characters in their own order, then every other token seen at least ``least`` times."""
    from collections import Counter
    count = Counter(t for ts in token_lists for t in ts)
    return list(CHARS) + sorted(t for t, n in count.items() if n >= least and (len(t) > 1 or t not in CHARS))


def narrow(state: dict) -> dict:
    """The shipped model from a wide one: the output layer keeps the blank and the reader's characters."""
    n = len(CHARS) + 1
    return {k: v[:n].clone() if k.startswith("head.") else v.clone() for k, v in state.items()}
