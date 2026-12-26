"""Training data for the handwriting recogniser.

Sources
  * MathWriting (Google, 2024): ~230k human-written and ~400k synthetic
    handwritten maths expressions as pen strokes (InkML) with LaTeX labels.
  * ShowMe synthetic pages: our own page renderer, photographed on a desk.

Labels are converted to ShowMe's plain maths format (2x+3=11, x^2-5x+6=0).
Only expressions that read left to right are kept: no stacked fractions,
subscripts, matrices or roots, because the recogniser is a CTC line reader.

The recogniser sees the *ink mask* of a line (white strokes on black), the
same representation ShowMe extracts from a camera frame. Training on ink
masks rather than raw pixels keeps the camera's lighting and paper out of the
domain gap.
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

# Output alphabet. Index 0 is the CTC blank.
CHARS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ+-*/^()=."
BLANK = 0
CHAR_TO_ID = {c: i + 1 for i, c in enumerate(CHARS)}
HEIGHT = 32          # model input height
MAX_WIDTH = 480      # model input width cap

_NS = "{http://www.w3.org/2003/InkML}"

_SIMPLE_CMDS = {
    r"\times": "*", r"\cdot": "*", r"\div": "/", r"\left(": "(", r"\right)": ")",
    r"\left[": "(", r"\right]": ")", r"\lbrace": "(", r"\rbrace": ")",
}


def latex_to_plain(latex: str) -> str | None:
    """Convert simple LaTeX to plain maths, or None if it does not read left to right."""
    s = latex.strip()
    for k, v in _SIMPLE_CMDS.items():
        s = s.replace(k, v)
    s = s.replace("\\ ", "").replace("\\,", "").replace("\\!", "").replace("\\;", "")
    if "\\" in s or "_" in s or "&" in s:
        return None
    # Superscripts: ^{2} -> ^2, ^{2n} -> ^(2n). Nested braces are rejected.
    def sup(m: re.Match) -> str:
        body = m.group(1)
        if "{" in body or "^" in body or not body:
            raise ValueError
        return "^" + body if len(body) == 1 else f"^({body})"
    try:
        s = re.sub(r"\^\{([^{}]*)\}", sup, s)
    except ValueError:
        return None
    if "{" in s or "}" in s:
        return None
    s = s.replace(" ", "")
    if not s or any(c not in CHAR_TO_ID for c in s):
        return None
    if s.count("(") != s.count(")") or len(s) > 40:
        return None
    return s


def encode(text: str) -> list[int]:
    return [CHAR_TO_ID[c] for c in text]


def decode_ids(ids) -> str:
    return "".join(CHARS[i - 1] for i in ids if i > 0)


def greedy_decode(logp) -> list[tuple[list[int], list[float]]]:
    """Best path: collapse repeats, drop blanks. Returns ids and the
    probability of each emitted character (for confidence)."""
    lp = logp if isinstance(logp, np.ndarray) else logp.detach().cpu().numpy()
    out = []
    for seq in lp:
        best = seq.argmax(-1)
        probs = np.exp(seq.max(-1))
        ids, conf, prev = [], [], 0
        for t, k in enumerate(best):
            if k != prev and k != 0:
                ids.append(int(k))
                conf.append(float(probs[t]))
            prev = k
        out.append((ids, conf))
    return out


def other_readings(logp: np.ndarray, width: int = 16, keep: float = 9.0) -> list[tuple[str, float]]:
    """What else a line (time x characters) may say, likeliest first: (text, how much less likely than the likeliest, in nats).
    CTC prefix beam search; a reading more than ``keep`` nats behind is dropped."""
    beams = {(): (0.0, -np.inf)}                     # prefix -> log p of ending in a blank, and of ending in its last character
    for frame in logp:
        near = [int(k) for k in np.flatnonzero(frame > max(-keep, frame.max() - keep)) if k]
        new: dict = {}

        def add(prefix, blank, p):
            b, c = new.get(prefix, (-np.inf, -np.inf))
            new[prefix] = (np.logaddexp(b, p), c) if blank else (b, np.logaddexp(c, p))

        for prefix, (b, c) in beams.items():
            add(prefix, True, np.logaddexp(b, c) + frame[0])
            if prefix:
                add(prefix, False, c + frame[prefix[-1]])
            for k in near:
                add((*prefix, k), False, (b if prefix and prefix[-1] == k else np.logaddexp(b, c)) + frame[k])
        beams = dict(sorted(new.items(), key=lambda x: -np.logaddexp(*x[1]))[:width])
    scored = sorted(((decode_ids(p), float(np.logaddexp(*v))) for p, v in beams.items()), key=lambda x: -x[1])
    return [(t, scored[0][1] - s) for t, s in scored if scored[0][1] - s <= keep]


@dataclass
class InkSample:
    strokes: list[np.ndarray]  # each (n, 2) float32, x/y in ink units (y down)
    text: str
    source: str


def read_inkml(path: Path) -> InkSample | None:
    root = ET.parse(path).getroot()
    label = None
    split = ""
    for ann in root.findall(f"{_NS}annotation"):
        if ann.get("type") == "normalizedLabel":
            label = ann.text or ""
        elif ann.get("type") == "label" and label is None:
            label = ann.text or ""
        elif ann.get("type") == "splitTagOriginal":
            split = ann.text or ""
    if label is None:
        return None
    text = latex_to_plain(label)
    if text is None:
        return None
    strokes = []
    for tr in root.findall(f"{_NS}trace"):
        pts = [p.split() for p in (tr.text or "").strip().strip(",").split(",") if p.strip()]
        if pts:
            strokes.append(np.array([[float(p[0]), float(p[1])] for p in pts], np.float32))
    if not strokes:
        return None
    return InkSample(strokes, text, split)


def render_strokes(strokes: list[np.ndarray], rng: np.random.Generator | None = None,
                   height: int = HEIGHT) -> np.ndarray:
    """Draw strokes as white ink on black, scaled to ``height`` with a margin.
    With ``rng``, applies writing-style and camera-style augmentation."""
    if rng is not None:
        strokes = jitter_strokes(strokes, rng)
    pts = np.concatenate(strokes)
    x0, y0 = pts.min(0)
    x1, y1 = pts.max(0)
    ink_h = max(y1 - y0, 1e-3)
    ink_w = max(x1 - x0, 1e-3)
    # Expressions span roughly 70% of the image height (room for exponents/descenders).
    fill = 0.72 if rng is None else rng.uniform(0.6, 0.85)
    scale = fill * height / ink_h
    if ink_w * scale > MAX_WIDTH - 8:
        scale = (MAX_WIDTH - 8) / ink_w
    shear = 0.0 if rng is None else rng.normal(0, 0.12)
    sx = 1.0 if rng is None else rng.uniform(0.85, 1.2)
    w = int(min(MAX_WIDTH, ink_w * scale * sx + 8 + abs(shear) * height))
    img = np.zeros((height, max(w, 16)), np.uint8)
    off_y = (height - ink_h * scale) / 2 + (0 if rng is None else rng.normal(0, 2))
    thick = 2 if rng is None else int(rng.integers(1, 4))
    for s in strokes:
        p = (s - [x0, y0]) * scale
        p[:, 0] = p[:, 0] * sx + 4 - shear * (p[:, 1] - ink_h * scale / 2)
        p[:, 1] += off_y
        cv2.polylines(img, [np.round(p * 4).astype(np.int32)], False, 255, thick, cv2.LINE_AA, shift=2)
    if rng is not None:
        img = augment(img, rng)
    return img


def jitter_strokes(strokes: list[np.ndarray], rng: np.random.Generator) -> list[np.ndarray]:
    """Writer-style variation: each stroke shifted, rescaled and given a
    smooth wobble, so one human ink stands in for many writers."""
    pts = np.concatenate(strokes)
    h = max(float(np.ptp(pts[:, 1])), 1e-3)
    out = []
    for s in strokes:
        s = s.astype(np.float32).copy()
        c = s.mean(0)
        k = rng.uniform(0.9, 1.1, 2)                      # per-stroke size
        s = (s - c) * k + c + rng.normal(0, 0.025 * h, 2)  # per-stroke offset
        if len(s) > 3 and rng.random() < 0.7:               # smooth wobble along the stroke
            n = len(s)
            for axis in (0, 1):
                noise = rng.normal(0, 0.02 * h, n)
                kern = np.ones(min(n, 7)) / min(n, 7)
                s[:, axis] += np.convolve(noise, kern, mode="same")
        out.append(s)
    return out


def elastic(img: np.ndarray, rng: np.random.Generator, alpha: float = 2.5, sigma: float = 4.0) -> np.ndarray:
    """Smooth random displacement of the whole image (handwriting wobble)."""
    h, w = img.shape
    dx = cv2.GaussianBlur(rng.uniform(-1, 1, (h, w)).astype(np.float32), (0, 0), sigma) * alpha * sigma
    dy = cv2.GaussianBlur(rng.uniform(-1, 1, (h, w)).astype(np.float32), (0, 0), sigma) * alpha * sigma
    xs, ys = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    return cv2.remap(img, xs + dx, ys + dy, cv2.INTER_LINEAR, borderValue=0)


def augment(img: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Make clean strokes look like an ink mask cut from a camera frame."""
    if rng.random() < 0.4:
        img = elastic(img, rng)
    if rng.random() < 0.3:
        img = cv2.GaussianBlur(img, (3, 3), rng.uniform(0.3, 1.0))
        img = np.where(img > rng.integers(60, 160), 255, 0).astype(np.uint8)
    if rng.random() < 0.3:
        k = np.ones((2, 2), np.uint8)
        img = cv2.dilate(img, k) if rng.random() < 0.5 else cv2.erode(cv2.dilate(img, k), k)
    if rng.random() < 0.25:  # specks of noise the ink mask let through
        n = int(rng.integers(1, 8))
        ys, xs = rng.integers(0, img.shape[0], n), rng.integers(0, img.shape[1], n)
        img[ys, xs] = 255
    if rng.random() < 0.2:  # small rotation
        h, w = img.shape
        M = cv2.getRotationMatrix2D((w / 2, h / 2), rng.normal(0, 2.0), 1.0)
        img = cv2.warpAffine(img, M, (w, h))
    return img


def prepare_crop(ink_crop: np.ndarray, height: int = HEIGHT) -> np.ndarray:
    """Scale an ink-mask crop (from a page) into model input, same layout as training."""
    ys, xs = np.where(ink_crop > 0)
    if len(xs) == 0:
        return np.zeros((height, 16), np.uint8)
    crop = ink_crop[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = crop.shape
    scale = 0.72 * height / max(h, 1)
    if w * scale > MAX_WIDTH - 8:
        scale = (MAX_WIDTH - 8) / w
    nh, nw = max(1, int(round(h * scale))), max(1, int(round(w * scale)))
    # Area resampling turns the binary mask into soft anti-aliased strokes,
    # matching the anti-aliased rendering used in training.
    small = cv2.resize(crop, (nw, nh), interpolation=cv2.INTER_AREA)
    out = np.zeros((height, min(MAX_WIDTH, nw + 8)), np.uint8)
    y = (height - nh) // 2
    out[y:y + nh, 4:4 + nw] = small[:, : out.shape[1] - 4]
    return out


def load_mathwriting(root: Path, splits: list[str], limit: int | None = None) -> list[InkSample]:
    out = []
    for split in splits:
        for p in sorted((root / split).glob("*.inkml")):
            s = read_inkml(p)
            if s is not None:
                s.source = split
                out.append(s)
                if limit and len(out) >= limit:
                    return out
    return out
