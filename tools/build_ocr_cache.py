"""Parse MathWriting once into a compact cache for training.

  python tools/build_ocr_cache.py /path/to/mathwriting-2024 data/ocr_cache.pkl

Keeps only expressions that ShowMe's line reader can express (see
showme.ocr.data.latex_to_plain), normalises strokes to a cap height of 100
and stores them as float16. Also builds the glyph bank from ``symbols/``.
"""
from __future__ import annotations

import pickle
import sys
import time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "server"))
from showme.ocr.compose import load_glyphs  # noqa: E402
from showme.ocr.data import read_inkml  # noqa: E402


def _one(path: str):
    try:
        s = read_inkml(Path(path))
    except Exception:
        return None
    if s is None:
        return None
    pts = np.concatenate(s.strokes)
    lo = pts.min(0)
    h = max(float(pts[:, 1].max() - lo[1]), 1e-3)
    strokes = [((st - lo) * (100.0 / h)).astype(np.float16) for st in s.strokes]
    return strokes, s.text


def main(root: str, out: str) -> None:
    root_p = Path(root)
    cache = {}
    t0 = time.time()
    with Pool(4) as pool:
        for split in ("train", "synthetic", "valid", "test"):
            files = [str(p) for p in sorted((root_p / split).glob("*.inkml"))]
            rows = [r for r in pool.imap(_one, files, chunksize=256) if r is not None]
            cache[split] = rows
            print(f"{split}: kept {len(rows)} / {len(files)}  ({time.time() - t0:.0f}s)", flush=True)
    cache["glyphs"] = load_glyphs(root_p / "symbols")
    print("glyph classes:", len(cache["glyphs"]), sorted(cache["glyphs"]))
    lengths = Counter(len(t) for _, t in cache["train"])
    print("train label length histogram:", sorted(lengths.items())[:20])
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    with open(out, "wb") as f:
        pickle.dump(cache, f, protocol=pickle.HIGHEST_PROTOCOL)
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
