"""Parse MathWriting once into a compact cache for training.

  python tools/build_ocr_cache.py /path/to/mathwriting-2024 data/ocr_cache.pkl

Keeps only expressions that ShowMe's line reader can express (see
showme.ocr.data.latex_to_plain), normalises strokes to a cap height of 100
and stores them as float16. Also builds the glyph bank from ``symbols/``.

``cache["wide"]`` holds many more human and synthetic lines, in a wider alphabet
(see showme.ocr.wide). The cache is derived from MathWriting: keep it out of git.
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
from showme.ocr.wide import alphabet, read_wide  # noqa: E402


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


def _wide(path: str) -> list:
    out = []
    try:
        lines = read_wide(Path(path))
    except Exception:
        return []
    for strokes, tokens, kind in lines:
        pts = np.concatenate(strokes)
        lo = pts.min(0)
        size = np.ptp(pts, 0)
        k = 100.0 / max(float(size[1]), float(size[0]) / 20, 1e-3)   # a lone minus has no height
        out.append((((pts - lo) * k).astype(np.float16), [len(s) for s in strokes], tokens, kind))
    return out


def wide_rows(root: Path, split: str, limit: int | None = None) -> dict:
    """Every line of a split in one block of points: worker processes can then share it without copying."""
    files = [str(p) for p in sorted((root / split).glob("*.inkml"))]
    if limit and len(files) > limit:
        files = files[:: len(files) // limit]
    with Pool(4) as pool:
        rows = [r for rs in pool.imap(_wide, files, chunksize=256) for r in rs]
    return {"points": np.concatenate([r[0] for r in rows]),
            "strokes": np.concatenate([np.asarray(r[1], np.int32) for r in rows]),
            "n_points": np.array([len(r[0]) for r in rows]), "n_strokes": np.array([len(r[1]) for r in rows]),
            "tokens": [r[2] for r in rows], "fraction": np.array([r[3] == "fraction" for r in rows])}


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
    cache["wide"] = {"train": wide_rows(root_p, "train"), "synthetic": wide_rows(root_p, "synthetic", 200_000)}
    human = cache["wide"]["train"]
    cache["alphabet"] = alphabet(human["tokens"])
    print(f"wide: {len(human['tokens'])} human lines ({int(human['fraction'].sum())} cut at a fraction bar), "
          f"{len(cache['wide']['synthetic']['tokens'])} synthetic; {len(cache['alphabet'])} characters")
    lengths = Counter(len(t) for _, t in cache["train"])
    print("train label length histogram:", sorted(lengths.items())[:20])
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    with open(out, "wb") as f:
        pickle.dump(cache, f, protocol=pickle.HIGHEST_PROTOCOL)
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
