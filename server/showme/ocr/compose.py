"""Compose handwritten homework lines from real handwritten glyphs.

MathWriting's ``symbols`` split holds single glyphs cut from human inks.
We place them left to right with per-class sizes (x-height letters, digits,
descenders, operators, superscripts), random spacing and baseline drift, so
the result looks like a person wrote our kind of line: "2x+3=11",
"(x-2)(x-3)=0", "x=2 or x=3".

The text comes from ``problems.py``: real worked solutions, including
typical mistakes, generated with the same step engine ShowMe uses.
"""
from __future__ import annotations

import random
from collections import defaultdict
from pathlib import Path

import numpy as np

from .data import _NS, CHAR_TO_ID

# Which MathWriting symbol labels stand for which of our characters.
_LABEL_MAP = {r"\times": "*", r"\cdot": "*", r"\div": "/", "\\{": "(", "\\}": ")", "[": "(", "]": ")"}

X_HEIGHT = set("acemnorsuvwxz")
DESCENDERS = set("gjpqy")
OPERATORS = {"+": 0.55, "-": 0.5, "=": 0.5, "*": 0.3}


def load_glyphs(symbols_dir: Path, limit_per_char: int = 400) -> dict[str, list[list[np.ndarray]]]:
    import xml.etree.ElementTree as ET

    bank: dict[str, list] = defaultdict(list)
    for p in sorted(symbols_dir.glob("*.inkml")):
        root = ET.parse(p).getroot()
        label = next((a.text for a in root.findall(f"{_NS}annotation") if a.get("type") == "label"), None)
        if label is None:
            continue
        ch = _LABEL_MAP.get(label, label)
        if len(ch) != 1 or ch not in CHAR_TO_ID or len(bank[ch]) >= limit_per_char:
            continue
        strokes = []
        for tr in root.findall(f"{_NS}trace"):
            pts = [q.split() for q in (tr.text or "").strip().strip(",").split(",") if q.strip()]
            if pts:
                strokes.append(np.array([[float(a[0]), float(a[1])] for a in pts], np.float32))
        if strokes:
            bank[ch].append(strokes)
    return dict(bank)


def _normalise(glyph: list[np.ndarray]) -> tuple[list[np.ndarray], float, float]:
    pts = np.concatenate(glyph)
    lo, hi = pts.min(0), pts.max(0)
    size = hi - lo
    return [s - lo for s in glyph], float(size[0]), float(size[1])


def _box_for(ch: str) -> tuple[float, float]:
    """(height, baseline offset) of a glyph in units of the line's cap height.
    Offset is the glyph's bottom relative to the baseline (positive = below)."""
    if ch in OPERATORS:
        return OPERATORS[ch], -(1.0 - OPERATORS[ch]) / 2 - 0.05
    if ch == ".":
        return 0.12, 0.0
    if ch in "()":
        return 1.25, 0.15
    if ch in X_HEIGHT:
        return 0.62, 0.0
    if ch in DESCENDERS:
        return 0.95, 0.33
    if ch == "/":
        return 1.15, 0.1
    return 1.0, 0.0


def compose(text: str, bank: dict, rng: random.Random) -> list[np.ndarray] | None:
    """Ink strokes for ``text`` (cap height = 100 units), or None if a glyph is missing.
    '^' raises the next character (or a parenthesised group) as a superscript."""
    cap = 100.0
    x = 0.0
    slant = rng.gauss(0, 0.08)
    drift = rng.gauss(0, 0.03)
    gap = rng.uniform(0.12, 0.32)
    out: list[np.ndarray] = []
    sup_depth = 0
    sup_next = False
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "^":
            sup_next = True
            i += 1
            continue
        if ch == " ":
            x += cap * rng.uniform(0.35, 0.6)
            i += 1
            continue
        if sup_next:
            sup_depth = 1 if ch != "(" else 2  # 2 = inside a ( ) group
            sup_next = False
        glyphs = bank.get(ch)
        if not glyphs:
            return None
        g, gw, gh = _normalise(rng.choice(glyphs))
        h, below = _box_for(ch)
        k = 0.6 if sup_depth else 1.0
        target_h = cap * h * k * rng.uniform(0.9, 1.1)
        s = target_h / max(gh, 1e-3)
        if ch in "-.*" or gh < 1e-3:
            s = (cap * (0.55 if ch == "-" else 0.12) * k) / max(gw, 1e-3)
        baseline = x * drift + rng.gauss(0, 2.5)
        if sup_depth:
            baseline -= cap * 0.62
        bottom = baseline + cap * below * k
        for st in g:
            p = st * s
            p[:, 0] += x - slant * (bottom - p[:, 1])
            p[:, 1] += bottom - gh * s
            out.append(p)
        x += gw * s + cap * gap * k * rng.uniform(0.7, 1.4)
        if sup_depth == 1:
            sup_depth = 0
        elif sup_depth == 2 and ch == ")":
            sup_depth = 0
        i += 1
    return out
