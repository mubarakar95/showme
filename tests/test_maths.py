"""How to do maths (server/showme/maths): every topic, known answers, random problems whose answer was chosen first, and what can go wrong."""
from __future__ import annotations

import json
import random
import re
import time
from pathlib import Path
from xml.etree import ElementTree

import pytest
import sympy as sp

from showme.maths import lectures, serve
from showme.maths.howto import answer, work
from showme.maths.chalk import CHALKS, ChalkError, Picture
from showme.maths.parse import MathsError, expression
from showme.maths.tex import mathml
from showme.maths.topics import LEVELS, by_id, search
from showme.maths.words import sentence, spoken

TOPICS = by_id()
x = sp.Symbol("x")


def drawn(html: str) -> None:
    ElementTree.fromstring(f"<p>{html}</p>")


@pytest.mark.parametrize("name", TOPICS)
def test_topic(name):
    """Its equations can be drawn, and every example comes out: by the solver, or by the check written beside it."""
    t = TOPICS[name]
    assert t.level in LEVELS and len(t.how) >= 2 and t.equations and (t.asks or t.examples)
    for q in t.asks:
        w = work(q)
        assert w is not None and w.topic in TOPICS and w.steps, q
        w.to_dict()
    for e in t.examples:
        assert e.check(), e.problem
    d = t.to_dict()
    for html in [*d["equations"], *(p for e in d["examples"] for p in [e["problem"], e["answer"], *(s["maths"] for s in e["steps"])])]:
        drawn(html)


def test_library_is_todays():
    """python -m showme.maths writes it; the page shows it."""
    kept = json.loads((Path(serve.__file__).with_name("library.json")).read_text())
    assert [t["id"] for t in kept["topics"]] == list(TOPICS)
    for k in kept["topics"]:
        t = TOPICS[k["id"]].to_dict()
        assert {f: k[f] for f in t} == t, k["id"]
        assert len(k["solved"]) == len(t["asks"]) and all(s and s["answer"] for s in k["solved"])


KNOWN = {
    "2x + 3 = 11": [4], "solve x^2 - 5x + 6 = 0": [2, 3], "solve x^3 - 6x^2 + 11x - 6 = 0": [1, 2, 3], "solve 1/x + 1/(x + 1) = 3/2": [sp.Rational(-2, 3), 1],
    "solve sqrt(x + 3) = x - 3": [6], "solve |2x - 1| = 5": [-2, 3], "solve ln(x) + ln(x - 3) = ln(10)": [5], "solve 4^x - 6*2^x + 8 = 0": [1, 2], "solve sin(x) = 2": [],
    "15% of 80": 12, "20% off 50": 40, "3 + 4 * 2": 11, "-2^2": -4, "5!": 120, "3 1/2 + 1/4": sp.Rational(15, 4), "2 1/3 * 1 1/2": sp.Rational(7, 2), "7 divided by 2": sp.Rational(7, 2),
    "hcf of 48 and 36": 12, "lcm(4, 6, 10)": 60, "cube root of -8": -2, "square root of 144": 12, "sin(30°)": sp.Rational(1, 2), "tan(45 degrees)": 1, "10C3": 120, "e^(i*pi)": -1,
    "differentiate x^2 sin(x)": x * (x * sp.cos(x) + 2 * sp.sin(x)), "differentiate x^2 at x = 3": 6, "integrate x^2 from 0 to 3": 9, "integrate sin(x) from 0 to pi": 2,
    "limit of sin(x)/x as x -> 0": 1, "limit of (1 + 1/n)^n as n -> infinity": sp.E, "sum of k for k = 1 to 100": 5050, "sum of 1/k^2 for k = 1 to infinity": sp.pi**2 / 6,
    "determinant of [[1, 2], [3, 4]]": -2, "mean of 2, 4, 6": 4, "standard deviation of 2, 4, 4, 4, 5, 5, 7, 9": 2, "area of a circle with diameter 10": 25 * sp.pi, "0.75 as a fraction": sp.Rational(3, 4),
    "solve 3x = 1 mod 7": (5, 7), "hypotenuse 3 and 4": 5, "45 in binary": "101101", "(2 + 3i)(1 - i)": 5 + sp.I, "is 91 prime?": {7: 1, 13: 1}, "nth term of 2, 5, 10, 17": sp.Symbol("n")**2 + 1}


@pytest.mark.parametrize("q", KNOWN)
def test_known_answer(q):
    got = work(q).value
    assert (sorted(got, key=lambda v: float(sp.N(v))) if isinstance(got, list) else got) == KNOWN[q]


@pytest.mark.parametrize("q, shown", [
    ("2 < 3x - 1 < 8", "1 < x < 3"), ("solve x^2 - x - 6 > 0", r"x < -2 \text{ or } x > 3"), ("solve -3x <= 9", r"x \ge -3"), ("solve 0x = 5", r"\text{no solution}"), ("solve x = x", r"\text{true for every value}"),
    ("integrate 1/x from -1 to 1", r"\text{the integral diverges}"), ("sum of 1/k for k = 1 to infinity", r"\text{the series diverges}"), ("limit of |x|/x as x -> 0", r"\text{no limit: the two sides differ}"),
    ("limit of sin(1/x) as x -> 0", r"\text{no limit}"), ("inverse of [[1, 2], [2, 4]]", r"\text{there is no inverse}"), ("solve x + y = 1, x + y = 2", r"\text{no solution}"), ("solve for y: 2y + 3 = 7", "y = 2")])
def test_said(q, shown):
    assert work(q).answer == shown


def test_a_root_the_rules_miss_is_never_called_no_solution():
    for q, r in (("solve x^x = 27", 3), ("solve x e^x = 3", 1.0499089), ("solve ln(x) = x - 2", 3.1461932), ("solve x = cos(x)", 0.7390851)):
        assert any(abs(float(v) - r) < 1e-6 for v in work(q).value), q


def test_problems_made_from_their_answers():
    rng = random.Random(7)
    n = lambda lo=-9, hi=9: rng.choice([k for k in range(lo, hi + 1) if k])
    for _ in range(25):
        a, b, c, r, s = n(), n(), n(), n(), n()
        assert work(f"solve {a}x + {b} = {c}x + {(a - c) * r + b}".replace("+ -", "- ")).value == [r] or a == c
        assert set(work(f"solve x^2 + {-(r + s)}x + {r * s} = 0".replace("+ -", "- ")).value) == {r, s}
        got = work(f"solve {a}x + {b}y = {a * r + b * s}, {c}x + {a}y = {c * r + a * s}".replace("+ -", "- "))
        assert a * a == b * c or got.value == [{x: r, sp.Symbol("y"): s}]


def test_integrals_undo_derivatives():
    for q in ("3x^2 + 1", "x e^x", "x cos(x^2)", "1/(x^2 - 1)", "sin(x)^2", "ln(x)", "1/(x^2 + 4)", "e^x sin(x)", "x^2 ln(x)", "tan(x)", "x/(x^2 + 1)", "sqrt(1 - x^2)"):
        f, F = expression(q), work(f"integrate {q}").value
        for at in (0.31, 0.62):
            assert abs(complex(sp.N((sp.diff(F, x) - f).subs(x, at)))) < 1e-9, q


@pytest.mark.parametrize("f", ["x/ln(x)", "cos(x)/ln(x)", "e^x/ln(x)", "x^2/cos(x)", "1/(x - 1)^2", "1/(2x - 3)", "tan(x)"])
def test_no_number_for_an_area_without_end(f):
    """SymPy's own numerical answer to the second is 128.0."""
    assert work(f"integrate {f} from 1 to 2").answer == r"\text{the integral diverges}"


@pytest.mark.parametrize("q, value", [("ln(x)/(x + 3) from 1 to 2", 0.0833560839), ("1/sqrt(x) from 0 to 1", 2), ("ln(x) from 0 to 1", -1), ("e^(-x^2) from -infinity to infinity", 1.7724538509),
                                      ("sin(x)/x from 0 to 1", 0.9460830704), ("sqrt(1 + x^4) from 0 to 1", 1.0894294132), ("|x - 1| from 0 to 3", 2.5), ("x^2 from 3 to 0", -9), ("sin(x)/x from 0 to infinity", 1.5707963268)])
def test_area(q, value):
    assert abs(float(work("integrate " + q).value) - value) < 1e-8


@pytest.mark.parametrize("q", ["((((", "=", "x + = 3", "1/0", "0/0", "9^9^9", "5000!", "solve", "[[1,2],[3]]", "triangle with sides 1, 2, 10", "binomial n = 5, p = 1.5, x = 2",
                               "__import__('os').system('ls')", "solve " + "(" * 200, "x^100000", "round 3.7 to 99 dp", "solve sin(x) > 0", "[[1,2],[3,4]]", "🙂", "\x00", "a" * 5000, "sum of 2^k for k = 1 to"])
def test_trouble_is_said_in_words(q):
    r = answer(q)
    assert r["work"] is None and (r["say"] or r["topics"]) and "Error" not in r["say"]


def test_what_people_type_is_never_markup():
    for q in ("<img src=x onerror=alert(1)>", "solve <b>x</b> = 2", "x + <script>alert(1)</script>", "simplify a<b"):
        r = answer(q)
        assert not re.search(r"<(?!/?(m[a-z]+)\b)", json.dumps(r["work"]["steps"]) + r["work"]["answer"]) if r["work"] else True
    assert mathml(r"\text{<b>}") == '<math display="block"><mtext>&lt;b&gt;</mtext></math>'


@pytest.mark.parametrize("q, first", [("how do I add fractions", "fractions"), ("pythagoras theorem", "pythagoras"), ("quadratic formula", "quadratic-equations"), ("galois theory", "galois-theory"),
                                      ("group theory", "groups"), ("how to integrate by parts", "integration"), ("bodmas", "order-of-operations"), ("statistics", "averages"), ("venn diagram", "sets")])
def test_search(q, first):
    assert answer(q)["topics"][0] == first


def test_search_finds_every_topic_by_its_title():
    assert not [t.id for t in TOPICS.values() if t.id not in search(t.title)[:2]]
    assert search("what is the capital of france") == []


def test_e_is_a_number_and_E_a_quantity():
    assert work("solve e^x = 1").value == [0]
    assert work("make m the subject of E = m c^2").value == [sp.Symbol("E") / sp.Symbol("c")**2]


def test_a_long_calculation_is_stopped_and_the_next_one_answered():
    w = serve.Worker()
    try:
        assert w.ask("2x = 4", 20)["work"]
        old = w.process.pid
        t = time.time()
        assert w.ask("integrate 1/(x^4 + 1)", 0.001) is None and time.time() - t < 5
        assert w.ask("2x = 6", 20)["work"] and w.process.pid != old
    finally:
        w.stop()
    with pytest.raises(MathsError):
        expression("2 +")


# ---------------------------------------------------------------- lectures at the board

@pytest.mark.parametrize("name", TOPICS)
def test_lecture(name):
    """Every topic has one, with all its parts; what is written can be drawn and stays on the board, and what is said is words."""
    k = lectures.lecture(name)
    json.dumps(k, allow_nan=False)
    titles = [p["title"] for p in k["parts"]]
    assert {kind for kind, _, _ in lectures.texts()[name]} == {"idea", "why", "watch"}
    assert "How to do it" in titles and "An example" in titles and titles[-1] == "Remember this" and 2 <= k["minutes"] <= 9
    steps = [s for p in k["parts"] for s in p["steps"]]
    assert all(p["steps"] for p in k["parts"]) and {s.get("mark") for s in steps} == {None, "wrong", "right"}
    frame = None
    for s in steps:
        drawn(s.get("maths", "") + s.get("problem", ""))
        voice = s.get("voice", s["say"])
        assert voice.strip() and not re.search(r"[\\<>{}|=^_]|!!|!\+", voice), voice
        for m in s.get("draw", {}).get("marks", []):
            frame = (s["draw"]["w"], s["draw"]["h"]) if "w" in s["draw"] else frame
            at = [(m["x"], m["y"])] if "x" in m else [tuple(map(float, p.split())) for p in re.split("[ML]", m["d"]) if p]
            assert m["c"] in CHALKS and all(-12 <= a <= frame[0] + 12 and -12 <= b <= frame[1] + 12 for a, b in at), (name, m)


def test_lectures_are_about_topics_and_listed_once():
    assert set(lectures.texts()) == set(TOPICS)
    listed = [k["id"] for c in lectures.index()["courses"] for k in c["lectures"]]
    assert sorted(listed) == sorted(TOPICS)


def test_the_answer_waits_for_the_student():
    turns = [p for name in TOPICS for p in lectures.lecture(name)["parts"] if p["title"] == "Your turn"]
    assert len(turns) > 60
    for p in turns:
        assert [bool(s.get("wait")) for s in p["steps"]] == [True] + [False] * (len(p["steps"]) - 1) and "answer" not in p["steps"][0] and p["steps"][-1]["answer"]


@pytest.mark.parametrize("tex, words", [(r"x^2 + 3", "x squared plus 3"), (r"\frac{a}{b}", "a over b"), (r"\sqrt{2}", "the square root of 2")])
def test_formulas_are_read_aloud(tex, words):
    assert spoken(mathml(tex)) == words


def test_signs_in_a_sentence_are_words():
    assert "=" not in sentence("so x = 3") and "3" in sentence("so x = 3")


def test_a_drawing_keeps_its_shape_unless_it_has_axes():
    def size(src):
        p = Picture()
        p.add(src)
        xy = [tuple(map(float, q.split())) for q in re.split("[ML]", next(m for m in p.marks()[2][0] if m["c"] == "blue")["d"]) if q]
        return [max(v) - min(v) for v in zip(*xy)]
    for src in ("blue; circle 0 0 1", "map -4 4 -1 1; blue; circle 0 0 1"):
        a, b = size(src)
        assert abs(a - b) < 1
    a, b = size("axes -4 4 -1 1; blue; circle 0 0 1")
    assert b > a * 1.5
    for bad in ("squiggle 1 2", "line 1 2 3", "plot __import__(x) 0 1"):
        with pytest.raises(ChalkError):
            Picture().add(bad)


def test_lectures_over_the_web():
    from fastapi.testclient import TestClient

    from showme.app import app
    web = TestClient(app)
    assert web.get("/lectures").status_code == 200 and web.get("/api/maths/lectures").json() == lectures.index()
    assert web.get("/api/maths/lectures/fractions").json() == lectures.lecture("fractions")
    assert web.get("/api/maths/lectures/nonsense").status_code == 404
