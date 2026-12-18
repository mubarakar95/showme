"""Adapting the reader to a writer's own style.

Three ingredients, all used only for training:

* ``extract_lines``: line ink masks cut from a writer's labelled photos.
* ``cut_glyphs``: those lines cut into characters (strokes that overlap
  horizontally form one character), kept only when the number of cuts
  matches the label, so every glyph is labelled correctly.
* ``compose_bitmap``: new homework lines drawn with the writer's glyphs,
  falling back to other writers' glyphs for characters they have not
  written yet.

``style_glyphs`` adds procedural variants of two common school styles the
public datasets barely cover: an x written as two back-to-back arcs (")(",
often read as 'n' or 'a') and a 2 with a loop at the bottom.
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path

import cv2
import numpy as np

from .compose import _box_for

GLYPH_CHARS = set("0123456789abcdefghijklmnopqrstuvwxyz+-=()/.")


def extract_lines(photos: Path, names: list[str]) -> list[tuple[np.ndarray, str]]:
    """(ink mask crop, label) for every line of the named photos whose line
    count matches the labels."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
    from eval_real import flatten, load  # noqa: PLC0415
    from ..vision.lines import line_ink

    labels = json.loads((photos / "labels.json").read_text())
    out = []
    for name in names:
        page, _ = flatten(load(photos / name))
        found = line_ink(page)
        truth = [t.replace(" ", "") for t in labels[name]]
        if len(found) != len(truth):
            continue
        for (b, m), t in zip(found, truth):
            out.append((m[b.y0:b.y1, b.x0:b.x1].copy(), t))
    return out


def _groups(mask: np.ndarray) -> list[tuple[int, int]]:
    """x-ranges of characters: connected components merged while they overlap
    horizontally by more than a third of the narrower one."""
    n, _, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    spans = sorted([stats[i, 0], stats[i, 0] + stats[i, 2]] for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] >= 8)
    merged: list[list[int]] = []
    for a, b in spans:
        if merged:
            pa, pb = merged[-1]
            overlap = min(b, pb) - max(a, pa)
            if overlap > min(b - a, pb - pa) / 3:
                merged[-1] = [min(a, pa), max(b, pb)]
                continue
        merged.append([a, b])
    return [(a, b) for a, b in merged]


def _plausible(ch: str, g: np.ndarray, line_h: int) -> bool:
    """Shape sanity checks that catch a cut assigned to the wrong character."""
    h, w = g.shape
    a = w / max(h, 1)
    if ch == "-":
        return a > 1.8 and h < 0.35 * line_h
    if ch in "()1/":
        return a < 0.6
    if ch in "=":
        return a > 0.7 and h < 0.6 * line_h
    if ch == ".":
        return h < 0.25 * line_h
    if ch.isalnum():
        return 0.25 < a < 1.6 and h > 0.3 * line_h
    return 0.4 < a < 2.0


def cut_glyphs(lines: list[tuple[np.ndarray, str]]) -> dict[str, list[np.ndarray]]:
    bank: dict[str, list[np.ndarray]] = {}
    for mask, text in lines:
        chars = [c for c in text.replace("or", "") if c != "^"]
        if "or" in text:
            continue
        spans = _groups(mask)
        if len(spans) != len(chars):
            continue
        cut = []
        for (a, b), ch in zip(spans, chars):
            g = mask[:, a:b]
            ys = np.where(g.any(1))[0]
            cut.append((ch, g[ys.min():ys.max() + 1].copy()))
        if all(_plausible(ch, g, mask.shape[0]) for ch, g in cut):  # else the cut is misaligned
            for ch, g in cut:
                bank.setdefault(ch, []).append(g)
    return bank


def _draw(strokes: list[np.ndarray], size: int = 64, thick: int = 3) -> np.ndarray:
    pts = np.concatenate(strokes)
    lo, hi = pts.min(0), pts.max(0)
    s = (size - 2 * thick) / max(float((hi - lo).max()), 1e-3)
    w = int((hi - lo)[0] * s) + 2 * thick + 1
    h = int((hi - lo)[1] * s) + 2 * thick + 1
    img = np.zeros((h, w), np.uint8)
    for st in strokes:
        p = (st - lo) * s + thick
        cv2.polylines(img, [np.round(p * 4).astype(np.int32)], False, 255, thick, cv2.LINE_AA, shift=2)
    return img


def _curly_x(rng: random.Random) -> list[np.ndarray]:
    t = np.linspace(0, 1, 24)
    b1 = rng.uniform(0.38, 0.55)
    b2 = rng.uniform(0.72, 0.92) - b1          # arcs just touch in the middle
    left = np.stack([b1 * np.sin(np.pi * t), t], 1)
    right = np.stack([1.0 - b2 * np.sin(np.pi * t), t], 1)
    if rng.random() < 0.5:   # little hooks at the ends, as in a quick ')(' x
        left = np.vstack([[[-0.08, 0.08]], left])
        right = np.vstack([right, [[1.08, 0.92]]])
    k = [rng.uniform(0.8, 1.2), 1]
    return [left * k, right * k]


def _looped_two(rng: random.Random) -> list[np.ndarray]:
    a = np.linspace(np.pi, 2.15 * np.pi, 20)
    top = np.stack([0.5 + 0.4 * np.cos(a), 0.32 + 0.3 * np.sin(a)], 1)
    diag = np.linspace(top[-1], [0.12, 0.85], 10)
    r = rng.uniform(0.12, 0.2)
    c = [0.12 + r * 0.8, 0.85 - r * 0.3]
    loop_a = np.linspace(np.pi * 0.9, np.pi * 2.9, 18)
    loop = np.stack([c[0] + r * np.cos(loop_a), c[1] + r * np.sin(loop_a)], 1)
    tail = np.linspace(loop[-1], [rng.uniform(0.85, 1.05), rng.uniform(0.85, 1.0)], 10)
    return [np.vstack([top, diag, loop, tail])]


def style_strokes(n: int = 150, seed: int = 0) -> dict[str, list[list[np.ndarray]]]:
    """Procedural stroke glyphs, in MathWriting's format, to add to the glyph bank."""
    rng = random.Random(seed)
    y_down = lambda g: [s * [100, 100] for s in g]  # noqa: E731
    return {"x": [y_down(_curly_x(rng)) for _ in range(n)], "2": [y_down(_looped_two(rng)) for _ in range(n)]}


def _glyph_aug(g: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    h, w = g.shape
    pad = max(h, w) // 4 + 2
    g = cv2.copyMakeBorder(g, pad, pad, pad, pad, cv2.BORDER_CONSTANT, 0)
    M = cv2.getRotationMatrix2D((g.shape[1] / 2, g.shape[0] / 2), rng.normal(0, 4), 1.0)
    M[0, 1] += rng.normal(0, 0.12)
    M[0, 0] *= rng.uniform(0.85, 1.15)
    g = cv2.warpAffine(g, M, (g.shape[1], g.shape[0]))
    ys, xs = np.where(g > 0)
    return g[ys.min():ys.max() + 1, xs.min():xs.max() + 1] if len(xs) else g


def compose_bitmap(text: str, user: dict[str, list[np.ndarray]], strokes_bank: dict,
                   rng: random.Random, nrng: np.random.Generator, p_user: float = 0.85) -> np.ndarray | None:
    """An ink mask of ``text`` in the writer's hand (cap height 60 px)."""
    cap = 60.0
    pieces = []
    x, sup, sup_group, i = 0.0, False, False, 0
    gap = rng.uniform(0.15, 0.4)
    drift = rng.gauss(0, 0.03)
    while i < len(text):
        ch = text[i]
        i += 1
        if ch == "^":
            sup = True
            sup_group = i < len(text) and text[i] == "("
            continue
        if ch == " ":
            x += cap * rng.uniform(0.3, 0.6)
            continue
        if ch in user and user[ch] and rng.random() < p_user:
            g = _glyph_aug(user[ch][rng.randrange(len(user[ch]))], nrng)
        elif ch in strokes_bank:
            g = _glyph_aug(_draw(strokes_bank[ch][rng.randrange(len(strokes_bank[ch]))],
                                 thick=int(nrng.integers(2, 5))), nrng)
        else:
            return None
        hgt, below = _box_for(ch)
        k = 0.6 if sup else 1.0
        if ch in "-.":
            tw = cap * (0.5 if ch == "-" else 0.1) * k * rng.uniform(0.8, 1.2)
            s = tw / max(g.shape[1], 1)
        else:
            s = cap * hgt * k * rng.uniform(0.88, 1.12) / max(g.shape[0], 1)
        gw, gh = max(1, int(g.shape[1] * s)), max(1, int(g.shape[0] * s))
        if ch == ".":
            gh = gw
        g = cv2.resize(g, (gw, gh), interpolation=cv2.INTER_AREA)
        base = 3 * cap + x * drift + rng.gauss(0, 2)
        if sup:
            base -= cap * 0.62
        bottom = base + cap * below * k
        pieces.append((int(x), int(bottom - gh), g))
        x += gw + cap * gap * k * rng.uniform(0.6, 1.4)
        if sup and (not sup_group or ch == ")"):
            sup = False
    if not pieces:
        return None
    canvas = np.zeros((int(6 * cap), int(x + cap)), np.uint8)
    for px, py, g in pieces:
        py = max(0, py)
        h, w = g.shape
        canvas[py:py + h, px:px + w] = np.maximum(canvas[py:py + h, px:px + w], g[: canvas.shape[0] - py])
    canvas = (canvas > 100).astype(np.uint8) * 255
    ys, xs = np.where(canvas > 0)
    return canvas[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
