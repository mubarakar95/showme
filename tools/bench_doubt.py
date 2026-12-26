"""False alarms of the maths checker: how often is right working called wrong, and are real mistakes still found?

  python tools/bench_doubt.py data/ocr_cache.pkl --pages 300 [--model models/ocr.onnx] [--seed 700000] [--tune]

Generated pages (showme/bench.py) whose writing is bent more and more, so that the reader misreads some of it as it does a new
person's hand. Every page is judged twice: told outright what looks wrong, and asked first (showme/doubt.py). The student here
answers truthfully: what they are asked about is replaced by what they wrote.
"""
from __future__ import annotations

import argparse
import json
import pickle
import random
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
from showme.bench import draw_strokes_on_page  # noqa: E402
from showme.doubt import NEAR, SURE, doubt  # noqa: E402
from showme.homework import UNCLEAR_TEXT, checkable_texts  # noqa: E402
from showme.ocr.compose import compose  # noqa: E402
from showme.ocr.metrics import norm  # noqa: E402
from showme.ocr.problems import to_plain, worked  # noqa: E402
from showme.reasoning.steps import review  # noqa: E402
from showme.recognize.base import ReadLine  # noqa: E402
from showme.recognize.local import LocalRecognizer  # noqa: E402
from showme.synth import blank_page  # noqa: E402

BENDS = [0.0, 3.0, 5.0, 8.0]          # how far strokes are bent, in hundredths of a capital's height


def bent(strokes: list[np.ndarray], by: float, rng: np.random.Generator) -> list[np.ndarray]:
    """The same strokes in an unsteadier hand: every one is moved along smooth waves of its own."""
    out = []
    for s in strokes:
        a, f, ph = rng.normal(0, by, (2, 2)), rng.uniform(0.02, 0.06, 2), rng.uniform(0, 6.3, (2, 2))
        out.append((s + np.stack([sum(a[d, k] * np.sin(f[k] * s[:, 1 - d] + ph[d, k]) for k in range(2)) for d in range(2)], 1)).astype(np.float32))
    return out


def pages(glyphs: dict, n: int, seed: int):
    """(true lines, page) for ``n`` pages, the bends taking turns."""
    while n:
        rng, nrng = random.Random(seed), np.random.default_rng(seed)
        seed += 1
        w, page, cap = worked(rng, p_mistake=0.5), blank_page(nrng), rng.uniform(34, 48)
        if len(w.lines) < 2:
            continue
        inks = [compose(to_plain(line).replace(";", "or"), glyphs, rng) for line in w.lines]
        if any(i is None for i in inks):
            continue
        for i, ink in enumerate(inks):
            draw_strokes_on_page(page, bent(ink, BENDS[n % len(BENDS)], nrng), 160 + rng.randint(-8, 8), 250 + i * 140, cap, rng)
        n -= 1
        yield w.lines, page


def judge(lines: list[ReadLine], truth: list[str], ask: bool, near: float = NEAR, low: float = SURE) -> tuple[str, int]:
    """What the student is told in the end, and after how many questions."""
    texts, sure, asked = checkable_texts(lines), set(), 0
    while True:
        rv = review(texts)
        d = doubt(lines, texts, rv, sure, near, low) if ask and len(lines) == len(truth) else None
        if d is None:
            break
        asked += 1
        texts[d.line] = truth[d.line]
        sure.add(d.line)
    if rv.first_error is not None:
        return ("mistake" if rv.first_error == review(truth).first_error else "false alarm"), asked
    return ("can't read" if UNCLEAR_TEXT in texts or any(l.status == "unreadable" for l in rv.lines) else "fine"), asked


def score(cases: list, ask: bool, near: float = NEAR, low: float = SURE) -> dict:
    out = {"right working": 0, "called wrong": 0, "asked, right working": 0, "with a mistake": 0, "mistake found": 0, "asked, with a mistake": 0, "wrong line blamed": 0, "mistake missed": 0}
    for truth, lines in cases:
        said, asked = judge(lines, truth, ask, near, low)
        if review(truth).first_error is None:
            out["right working"] += 1
            out["called wrong"] += said == "false alarm"
            out["asked, right working"] += asked > 0
        else:
            out["with a mistake"] += 1
            out["mistake found"] += said == "mistake"
            out["wrong line blamed"] += said == "false alarm"
            out["mistake missed"] += said == "fine"
            out["asked, with a mistake"] += asked > 0
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cache")
    ap.add_argument("--pages", type=int, default=300)
    ap.add_argument("--seed", type=int, default=700_000)
    ap.add_argument("--model")
    ap.add_argument("--tune", action="store_true", help="try other limits instead of the ones in showme/doubt.py")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    glyphs = pickle.loads(Path(a.cache).read_bytes())["glyphs"]          # our own file, made by tools/build_ocr_cache.py
    rec = LocalRecognizer(a.model) if a.model else LocalRecognizer()
    cases = [(truth, rec.read(page)) for truth, page in pages(glyphs, a.pages, a.seed)]
    right = [norm(x.text) == norm(y) for truth, lines in cases if len(lines) == len(truth) for x, y in zip(lines, truth)]
    res = {"pages": len(cases), "lines read exactly": round(float(np.mean(right)), 3), "told outright": score(cases, False)}
    print(json.dumps(res))
    if a.tune:
        for near in (0.0, 3.0, 5.0, 7.0, 9.0):
            for low in (0.0, 0.7, 0.8, 0.9, 0.95):
                print(near, low, json.dumps(list(score(cases, True, near, low).values())), flush=True)
        return
    res["asked first"] = score(cases, True)
    print(json.dumps(res["asked first"]))
    if a.json:
        a.json.write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main()
