"""The knots the scene ties (web/tut/knots.js): nothing passes through anything, and what comes out is the knot it is called."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
KNOTS = [("bow", "tie-shoelaces", "shoe"), ("tie", "tie-a-tie", "tie"), ("bowline", "tie-a-bowline", "rope"), ("windsor", "tie-a-windsor", "tie"), ("bowtie", "tie-a-bow-tie", "tie")]          # the knot, its tutorial, the thing with the knot in it
NODE = pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")


def node(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["node", *args], capture_output=True, text=True, timeout=300, check=False)


@NODE
@pytest.mark.parametrize("name", [k[0] for k in KNOTS])
def test_knots_are_tied_without_passing_through_themselves(name):
    r = node(str(ROOT / "tools/check_knots.mjs"), "8", name)          # a quick pass; `node tools/check_knots.mjs 200` looks at every moment
    assert r.returncode == 0, r.stdout + r.stderr
    assert "all fine" in r.stdout


@NODE
def test_tutorials_tie_the_knot_in_order():
    r = node("--input-type=module", "-e", f"import {{ KNOTS }} from '{(ROOT / 'web/tut/knots.js').as_uri()}'; console.log(JSON.stringify(Object.fromEntries(Object.entries(KNOTS).map(([n, k]) => [n, k.states]))))")
    stages = json.loads(r.stdout)
    assert set(stages) == {k[0] for k in KNOTS}
    for name, file, thing in KNOTS:
        steps = json.loads((ROOT / f"tutorials/{file}.json").read_text())["steps"]
        assert [s["after"][f"{thing}.knot"] for s in steps if f"{thing}.knot" in s.get("after", {})] == stages[name][1:]
