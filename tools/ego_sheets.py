"""Contact sheets of candidate boxes, and turning the codes typed for them into labels.

    python tools/ego_sheets.py sheets samples/ego/proposals-train.jsonl /data/ego/frames /data/ego/sheets-train
    python tools/ego_sheets.py labels samples/ego/proposals-train.jsonl samples/ego/codes-train.txt \
        --out samples/ego/labels-train.jsonl

Each sheet has 48 numbered cells, in frame order: the candidate box drawn on a square crop around it (1.8x the box,
at least 72 px), with the labelled step at that moment underneath. The codes file has one line per sheet,
``<sheet number>: <48 codes>``, one character per cell:

    t tomato (whole, cut or slices)   w towel (paper or cloth)   b cutting board   k knife   p plate / platter
    o oil bottle   s salt   e pepper   c cheese (bag or shredded)   g seasoning jar   n sink or tap
    x spoon (measuring spoons too)   l bowl   h other bottle, jar or container
    - nothing, something else, or a box that does not fit its object   ? cannot tell (left out)

Only boxes that fit their object get a class; a loose or partial box is "-". When two boxes of one frame get the
same class and overlap (IoU > 0.4), the higher-scoring one is kept.

For a ``--held`` pass (tools/ego_proposals.py) only the boxes round the hands were offered, so ``labels --held``
also stores ``crop``, the padded region they cover: training uses that region alone, since anything else in the
frame was never labelled. Records mined by tools/ego_mine.py carry their own ``crop``, kept as it is.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np

CODES = {"t": "tomato", "w": "towel", "b": "board", "k": "knife", "p": "plate", "o": "oil", "s": "salt",
         "e": "pepper", "c": "cheese", "g": "seasoning", "n": "sink", "x": "spoon", "l": "bowl", "h": "container"}
CELL, CAP, COLS, ROWS = 150, 16, 8, 6


def cells(props: list[dict]) -> list[tuple[int, int]]:
    return [(i, j) for i, p in enumerate(props) for j in range(len(p["boxes"]))]


def crop(frame: np.ndarray, box) -> np.ndarray:
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    side = max(x1 - x0, y1 - y0, 40) * 1.8
    side = max(side, 72)
    a = (int(cx - side / 2), int(cy - side / 2))
    s = int(side)
    pad = cv2.copyMakeBorder(frame, s, s, s, s, cv2.BORDER_CONSTANT, value=(60, 60, 60))
    c = pad[a[1] + s:a[1] + 2 * s, a[0] + s:a[0] + 2 * s].copy()
    k = CELL / s
    cv2.rectangle(c, (int((x0 - a[0])), int((y0 - a[1]))), (int((x1 - a[0])), int((y1 - a[1]))), (0, 255, 255),
                  max(1, int(1.5 / k)))
    return cv2.resize(c, (CELL, CELL), interpolation=cv2.INTER_CUBIC if k > 1 else cv2.INTER_AREA)


def make_sheets(props: list[dict], frames: Path, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    cs = cells(props)
    per = COLS * ROWS
    cache: dict[str, np.ndarray] = {}
    for n in range(0, len(cs), per):
        sheet = np.full((ROWS * (CELL + CAP), COLS * CELL, 3), 30, np.uint8)
        for k, (i, j) in enumerate(cs[n:n + per]):
            p = props[i]
            if p["frame"] not in cache:
                cache = {p["frame"]: cv2.imread(str(frames / p["frame"]))}
            img = crop(cache[p["frame"]], p["boxes"][j]["box"])
            r, c = divmod(k, COLS)
            y, x = r * (CELL + CAP), c * CELL
            sheet[y:y + CELL, x:x + CELL] = img
            cv2.putText(sheet, f"{k} {p['step'] or ''}", (x + 3, y + CELL + 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4,
                        (255, 255, 255), 1)
            cv2.rectangle(sheet, (x, y), (x + CELL - 1, y + CELL + CAP - 1), (90, 90, 90), 1)
        cv2.imwrite(str(out / f"sheet_{n // per:03d}.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(f"{len(cs)} boxes on {(len(cs) + per - 1) // per} sheets in {out}")


def iou(a, b) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / u if u > 0 else 0.0


def region(boxes: list[dict], size, pad: float = 0.15) -> list[float]:
    """The part of a frame its candidate boxes cover, padded: for a --held pass, where only the boxes round the hands
    were offered, this is the part whose labels can be trusted (the rest of the frame was never looked at)."""
    x0, y0 = min(b["box"][0] for b in boxes), min(b["box"][1] for b in boxes)
    x1, y1 = max(b["box"][2] for b in boxes), max(b["box"][3] for b in boxes)
    px, py = (x1 - x0) * pad, (y1 - y0) * pad
    return [round(max(0.0, x0 - px), 1), round(max(0.0, y0 - py), 1), round(min(size[0], x1 + px), 1),
            round(min(size[1], y1 + py), 1)]


def make_labels(props: list[dict], codes_path: Path, out: Path, held: bool = False) -> None:
    cs = cells(props)
    per = COLS * ROWS
    code_of: dict[tuple[int, int], str] = {}
    for line in codes_path.read_text().splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        num, codes = line.split(":", 1)
        codes = codes.replace(" ", "")
        n = int(num) * per
        want = min(per, len(cs) - n)
        if len(codes) != want:
            raise ValueError(f"sheet {num}: {len(codes)} codes for {want} cells")
        for k, ch in enumerate(codes):
            if ch not in CODES and ch not in "-?":
                raise ValueError(f"sheet {num}: unknown code {ch!r}")
            code_of[cs[n + k]] = ch
    done = {i for i, _ in code_of}
    counts: dict[str, int] = {}
    with open(out, "w") as f:
        for i, p in enumerate(props):
            if i not in done or any((i, j) not in code_of for j in range(len(p["boxes"]))):
                continue          # frame not (fully) labelled yet
            boxes, unsure = [], 0
            for j, b in enumerate(p["boxes"]):
                ch = code_of[(i, j)]
                if ch == "?":
                    unsure += 1
                elif ch in CODES:
                    boxes.append({"box": b["box"], "label": CODES[ch], "score": b["score"]})
            kept: list[dict] = []
            for b in sorted(boxes, key=lambda b: -b["score"]):
                if all(not (k["label"] == b["label"] and iou(k["box"], b["box"]) > 0.4) for k in kept):
                    kept.append(b)
            for b in kept:
                counts[b["label"]] = counts.get(b["label"], 0) + 1
            rec = {"frame": p["frame"], "recording": p["recording"], "t": p["t"], "size": p["size"],
                   "boxes": [{"box": b["box"], "label": b["label"]} for b in kept], "unsure": unsure}
            if "crop" in p:       # a mined region (tools/ego_mine.py): labelled whole, kept even if all background
                rec["crop"] = p["crop"]
            elif held:
                if not p["boxes"]:
                    continue
                rec["crop"] = region(p["boxes"], p["size"])
            f.write(json.dumps(rec) + "\n")
    print(json.dumps(dict(sorted(counts.items(), key=lambda x: -x[1]))))


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sheets")
    s.add_argument("proposals"); s.add_argument("frames"); s.add_argument("out")
    l = sub.add_parser("labels")
    l.add_argument("proposals"); l.add_argument("codes"); l.add_argument("--out", required=True)
    l.add_argument("--held", action="store_true", help="proposals from a --held pass: also store the region looked at")
    a = ap.parse_args()
    props = [json.loads(x) for x in open(a.proposals)]
    if a.cmd == "sheets":
        make_sheets(props, Path(a.frames), Path(a.out))
    else:
        make_labels(props, Path(a.codes), Path(a.out), a.held)


if __name__ == "__main__":
    main()
