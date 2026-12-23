"""The knots the scene ties (web/tut/knots.js): nothing passes through anything, and what comes out is the knot it is called."""
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
STAGES = {name: re.search(rf"const {name.upper()} = \{{.*?states: \[(.*?)\]", (ROOT / "web/tut/knots.js").read_text(), re.DOTALL)[1].replace('"', "").split(", ")
          for name in ("bow", "tie")}


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
def test_knots_are_tied_without_passing_through_themselves():
    for name in STAGES:          # a quick pass; `node tools/check_knots.mjs 200` looks at every moment
        r = subprocess.run(["node", str(ROOT / "tools/check_knots.mjs"), "8", name], capture_output=True, text=True, timeout=300, check=False)
        assert r.returncode == 0, r.stdout + r.stderr
        assert "all fine" in r.stdout


def test_tutorials_tie_the_knot_in_order():
    import json
    for name, file, thing in [("bow", "tie-shoelaces", "shoe"), ("tie", "tie-a-tie", "tie")]:
        steps = json.loads((ROOT / f"tutorials/{file}.json").read_text())["steps"]
        assert [s["after"][f"{thing}.knot"] for s in steps if f"{thing}.knot" in s.get("after", {})] == STAGES[name][1:]
