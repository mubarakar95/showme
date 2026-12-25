"""python -m showme.maths                 writes library.json: every topic, with its examples worked out
python -m showme.maths "2x + 3 = 11"     answers one question in the terminal"""
import json
import sys
from pathlib import Path

from .howto import work
from .topics import library

if len(sys.argv) > 1:
    if (w := work(" ".join(sys.argv[1:]))) is None:
        raise SystemExit("That isn't something I can work out.")
    for say, maths in w.steps:
        print(f"{say}\n    {maths}")
    print(f"Answer: {w.answer}")
else:
    to = Path(__file__).with_name("library.json")
    to.write_text(json.dumps(library(), ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"{to}: {to.stat().st_size / 1e3:.0f} kB")
