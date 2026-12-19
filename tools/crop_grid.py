"""Lay hand crops out in numbered contact sheets, for labelling by eye.

    python tools/crop_grid.py crops_dir sheets_dir [--cols 8 --rows 6 --size 128]

Sheet k holds crops k*cols*rows ... in meta.jsonl order; each cell is
numbered with its index in that order. Labels go in ``labels.json`` next to
meta.jsonl: {"file.jpg": "free" | "hold" | "touch" | "unsure"}.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("crops")
    ap.add_argument("out")
    ap.add_argument("--cols", type=int, default=8)
    ap.add_argument("--rows", type=int, default=6)
    ap.add_argument("--size", type=int, default=128)
    ap.add_argument("--mark", action="store_true", help="draw the crop's own hand (which hand a label is for)")
    ap.add_argument("--only", help="json list of crop indices to show")
    a = ap.parse_args()
    src, out = Path(a.crops), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    meta = [json.loads(line) for line in open(src / "meta.jsonl")]
    idx = json.load(open(a.only)) if a.only else list(range(len(meta)))
    per, s = a.cols * a.rows, a.size
    for k in range(0, len(idx), per):
        sheet = np.full((a.rows * (s + 4), a.cols * (s + 4), 3), 255, np.uint8)
        for j, n in enumerate(idx[k:k + per]):
            m = meta[n]
            im = cv2.resize(cv2.imread(str(src / m["file"])), (s, s))
            if a.mark:
                x0, y0, x1, _ = m["box"]
                pts = (np.array(m["points"]) - (x0, y0)) * s / (x1 - x0)
                for q in pts[[0, 5, 9, 13, 17, 8, 12]]:
                    cv2.circle(im, (int(q[0]), int(q[1])), 2, (255, 255, 0), -1)
            r, c = divmod(j, a.cols)
            y, x = r * (s + 4), c * (s + 4)
            sheet[y:y + s, x:x + s] = im
            cv2.putText(sheet, str(n), (x + 2, y + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 3)
            cv2.putText(sheet, str(n), (x + 2, y + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
        cv2.imwrite(str(out / f"sheet_{k // per:03d}.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(f"{(len(idx) + per - 1) // per} sheets")


if __name__ == "__main__":
    main()
