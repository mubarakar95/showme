"""False alarms on a real student's photos, each read by a model that never saw it: told outright, and asked first (showme/doubt.py).

  python tools/eval_doubt.py samples/real-handwriting --model READER.onnx=01.jpg,04.jpg --model OTHER.onnx=... [--json out.json]
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from bench_doubt import judge
from eval_real import flatten, load
from showme.reasoning.steps import review
from showme.recognize.local import LocalRecognizer


def verdict(said: str, wrong: bool) -> str:
    return {"mistake": "mistake found", "false alarm": "wrong line blamed" if wrong else "called wrong", "fine": "mistake missed" if wrong else "said to be right"}.get(said, said)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("photos", type=Path)
    ap.add_argument("--model", action="append", required=True, help="READER.onnx=photo,photo: who reads what")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    labels, rows = json.loads((a.photos / "labels.json").read_text()), []
    for m in a.model:
        path, names = m.split("=")
        rec = LocalRecognizer(path)
        for name in names.split(","):
            truth, lines = labels[name], rec.read(flatten(load(a.photos / name))[0])
            wrong = review(truth).first_error is not None
            told, (said, asked) = judge(lines, truth, False)[0], judge(lines, truth, True)
            rows.append({"photo": name, "truth": truth, "read": [x.text for x in lines], "has a mistake": wrong,
                         "told outright": verdict(told, wrong), "asked first": verdict(said, wrong), "questions": asked})
            print(json.dumps(rows[-1]))
    for how in ("told outright", "asked first"):
        for wrong in (False, True):
            print(how, "| a mistake in it:" if wrong else "| right working:", dict(Counter(r[how] for r in rows if r["has a mistake"] == wrong)))
    if a.json:
        a.json.write_text(json.dumps(rows, indent=1) + "\n")


if __name__ == "__main__":
    main()
