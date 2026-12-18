"""Evaluate ShowMe on real photos of handwritten working.

  python tools/eval_real.py photos/ --out reports/real/

photos/ holds JPG/PNG files and, optionally, labels.json:

  {"IMG_0412.jpg": ["2x + 3 = 11", "2x = 14", "x = 7"], ...}

For every photo it writes an annotated image (page found, lines found, what
was read with confidence, the verdict) and, when labels exist, scores line
reading and verdicts against them. Without labels it writes
labels_template.json pre-filled with what the model read, ready to correct.

Uses the local model; with GEMINI_API_KEY set it also scores Gemini and the
routed reader on the same photos.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
from showme.homework import UNCLEAR_TEXT, checkable_texts  # noqa: E402
from showme.ocr.metrics import cer, norm  # noqa: E402
from showme.reasoning.steps import review  # noqa: E402
from showme.recognize.local import LocalRecognizer, RoutedRecognizer  # noqa: E402
from showme.vision.page import PAGE_H, PAGE_W, detect_page, fit_page, is_whole_frame, rectify  # noqa: E402

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def load(path: Path) -> np.ndarray | None:
    img = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if img is None:
        return None
    # Respect phone orientation: OpenCV ignores EXIF, so try Pillow when available.
    try:
        from PIL import Image, ImageOps
        with Image.open(path) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            img = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)
    except Exception:
        pass
    return img


def flatten(img: np.ndarray) -> tuple[np.ndarray, np.ndarray | None]:
    """Flatten the page; for close-ups (no page edges visible) use the photo as is."""
    corners = detect_page(img)
    if corners is None or is_whole_frame(corners, img.shape):
        return fit_page(img), None
    return rectify(img, corners), corners


def verdict(lines: list[str]) -> tuple:
    try:
        r = review(lines)
        return (r.first_error, r.solved)
    except Exception:
        return ("unparseable", False)


def annotate(img, corners, flat, read, verdict_text, path: Path) -> None:
    left = img.copy()
    if corners is not None:
        cv2.polylines(left, [corners.astype(np.int32)], True, (60, 200, 60), max(2, img.shape[1] // 300))
    lh = 900
    left = cv2.resize(left, (int(left.shape[1] * lh / left.shape[0]), lh))
    right = flat.copy()
    for l in read:
        if l.box:
            x0, y0, x1, y1 = l.box
            colour = (40, 160, 40) if (l.confidence or 0) >= 0.6 else (30, 120, 230)
            cv2.rectangle(right, (x0, y0), (x1, y1), colour, 2)
            label = f"{l.text}  ({(l.confidence or 0):.2f})"
            cv2.putText(right, label, (x0, max(20, y0 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.8, colour, 2, cv2.LINE_AA)
    cv2.putText(right, verdict_text, (20, PAGE_H - 30), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 200), 2, cv2.LINE_AA)
    right = cv2.resize(right, (int(PAGE_W * lh / PAGE_H), lh))
    cv2.imwrite(str(path), np.hstack([left, right]))


def describe(lines: list[str]) -> str:
    fe, solved = verdict(lines)
    if fe == "unparseable":
        return "verdict: could not check"
    if any(t == UNCLEAR_TEXT for t in lines):
        return f"verdict: line {lines.index(UNCLEAR_TEXT) + 1} unclear, asks to rewrite"
    if fe is not None:
        return f"verdict: mistake on line {fe + 1}"
    return "verdict: solved" if solved else "verdict: correct so far"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("photos")
    ap.add_argument("--out", default=str(ROOT / "reports" / "real"))
    ap.add_argument("--model", help="ONNX reader to test (default: models/ocr.onnx)")
    ap.add_argument("--only", help="comma-separated photo names, e.g. the held-out ones")
    args = ap.parse_args()
    src, out = Path(args.photos), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    labels_path = src / "labels.json"
    labels = json.loads(labels_path.read_text()) if labels_path.exists() else {}

    readers = {"local": LocalRecognizer(args.model) if args.model else LocalRecognizer()}
    if os.environ.get("GEMINI_API_KEY"):
        from showme.recognize.gemini import GeminiRecognizer
        gem = GeminiRecognizer()
        readers["gemini"] = gem
        readers["routed"] = RoutedRecognizer(readers["local"], gem)

    photos = sorted(p for p in src.iterdir() if p.suffix.lower() in IMAGE_EXT)
    if args.only:
        keep = set(args.only.split(","))
        photos = [p for p in photos if p.name in keep]
    rows, template = [], {}
    totals = {k: {"lines": 0, "exact": 0, "cer": [], "verdict": 0, "pages": 0, "ms": []} for k in readers}
    for p in photos:
        img = load(p)
        if img is None:
            print(f"{p.name}: cannot open (HEIC? export as JPG)")
            continue
        flat, corners = flatten(img)
        truth = labels.get(p.name)
        row = {"photo": p.name, "page_found": corners is not None}
        for name, rec in readers.items():
            t0 = time.perf_counter()
            read = rec.read(flat)
            ms = (time.perf_counter() - t0) * 1000
            texts = [l.text for l in read]
            checked = checkable_texts(read)
            row[name] = {"read": texts, "conf": [round(l.confidence, 2) if l.confidence is not None else None for l in read],
                         "ms": round(ms)}
            if name == "local":
                template[p.name] = texts
                annotate(img, corners, flat, read, describe(checked), out / f"{p.stem}_annotated.jpg")
            if truth:
                t = totals[name]
                t["pages"] += 1
                t["ms"].append(ms)
                t["lines"] += len(truth)
                t["exact"] += sum(norm(a) == norm(b) for a, b in zip(texts, truth))
                t["cer"] += [cer(norm(a), norm(b)) for a, b in zip(texts + [""] * len(truth), truth)]
                ok = verdict(checked) == verdict(truth)
                t["verdict"] += ok
                row[name]["verdict_ok"] = ok
        if truth:
            row["truth"] = truth
        rows.append(row)
        print(f"{p.name}: page {'found' if corners is not None else 'NOT found (used whole photo)'}; "
              f"read {row['local']['read']}" + (f"; truth {truth}" if truth else ""))

    (out / "results.json").write_text(json.dumps(rows, indent=1))
    if not labels:
        (src / "labels_template.json").write_text(json.dumps(template, indent=1))
        print(f"\nNo labels.json: wrote {src / 'labels_template.json'} (correct it, save as labels.json, rerun)")
    write_report(rows, totals, out, bool(labels))


def write_report(rows, totals, out: Path, scored: bool) -> None:
    md = ["# ShowMe on real photos", "", f"{len(rows)} photos. Annotated images are next to this file.", ""]
    if scored:
        md += ["| Reader | Pages | Lines exact | CER | Verdict correct | ms / page |", "|---|---|---|---|---|---|"]
        for name, t in totals.items():
            if not t["pages"]:
                continue
            md.append(f"| {name} | {t['pages']} | {t['exact'] / max(1, t['lines']):.1%} | {np.mean(t['cer']):.3f} | "
                      f"{t['verdict'] / t['pages']:.1%} | {np.median(t['ms']):.0f} |")
        md += [""]
    md += ["| Photo | Page found | Truth | Local read |", "|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['photo']} | {'yes' if r['page_found'] else 'no'} | {' · '.join(r.get('truth', []))} | "
                  f"{' · '.join(r['local']['read'])} |")
    (out / "REPORT.md").write_text("\n".join(md) + "\n")
    print("wrote", out / "REPORT.md")
    for name, t in totals.items():
        if t["pages"]:
            print(f"{name}: lines exact {t['exact'] / max(1, t['lines']):.1%}, CER {np.mean(t['cer']):.3f}, "
                  f"verdict {t['verdict'] / t['pages']:.1%} over {t['pages']} pages")


if __name__ == "__main__":
    main()
