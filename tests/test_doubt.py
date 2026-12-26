"""Right working is not called wrong: solutions under each other, and lines that ShowMe may have misread."""
import json
from itertools import pairwise

import numpy as np
import pytest

from showme.browser import BrowserSession
from showme.doubt import doubt
from showme.homework import SHOW, UNCLEAR_TEXT, HomeworkSession
from showme.ocr.data import CHAR_TO_ID, decode_ids, greedy_decode, other_readings
from showme.reasoning.steps import review
from showme.recognize.base import ReadLine
from showme.recognize.local import LocalRecognizer


def said(text: str, instead: dict[int, tuple[str, float]] | None = None, p: float = 0.99) -> np.ndarray:
    """What a network says that reads ``text``; ``instead``: at a place, another character and how likely it is."""
    n = max(CHAR_TO_ID.values()) + 1
    out = np.full((2 * len(text) + 1, n), 1e-6, np.float32)
    out[::2, 0] = 1
    for i, ch in enumerate(text):
        other, q = (instead or {}).get(i, (None, 0.0))
        out[2 * i + 1, CHAR_TO_ID[ch]] = p - q
        if other:
            out[2 * i + 1, CHAR_TO_ID[other]] = q
        out[2 * i + 1, 0] = 1 - p
    return np.log(out)


def page(*lines) -> list[ReadLine]:
    logps = [line if isinstance(line, np.ndarray) else said(line) for line in lines]
    return [x for i, lp in enumerate(logps) for x in LocalRecognizer.lines([[100, 100 + 140 * i, 500, 150 + 140 * i]], lp[None])]


class Reads:
    name = "a page"

    def __init__(self, lines):
        self.lines = lines

    def read(self, _):
        return self.lines


def session(lines) -> HomeworkSession:
    s = HomeworkSession(Reads(lines), hint=SHOW)
    s.take(lines, np.full((1414, 1000, 3), 255, np.uint8))
    return s


@pytest.mark.parametrize(("lines", "solved"), [
    (["x^2-5x+6=0", "x=2", "x=3"], True), (["x^2-9=0", "(x-3)(x+3)=0", "x=3", "x=-3"], True), (["y^2+7y+10=0", "(y+2)(y+5)=0", "y=-5", "y=-2"], True),
    (["x^2-5x+6=0", "x=2"], False), (["(x-2)(x-3)=0", "x-2=0", "x=2", "x-3=0", "x=3"], True), (["(x-2)(x-3)=0", "x-2=0", "x-3=0"], False)])
def test_solutions_under_each_other_are_right(lines, solved):
    r = review(lines)
    assert r.first_error is None and r.solved is solved


def test_what_comes_after_one_of_two_solutions():
    r = review(["x^2-5x+6=0", "x=2"])
    assert (r.next.say, r.next.write) == ("Find the other solution", "x = 3")
    assert review(["(x-2)(x-3)=0", "x-2=0", "x-3=0"]).next.write == "x = 2"


@pytest.mark.parametrize("lines", [["x^2-5x+6=0", "x=2", "x=4"], ["x^2-5x+6=0", "x=-2"], ["2x=8", "x=3"], ["x^2+5x+6=0", "(x-2)(x-3)=0", "x=2"], ["x^2-5x+6=0", "y=2"]])
def test_a_wrong_solution_is_still_wrong(lines):
    assert review(lines).first_error is not None


def test_other_readings_come_in_order_and_agree_with_the_best_path():
    lp = said("3x=15", {4: ("6", 0.2), 0: ("8", 0.05)})
    got = other_readings(lp)
    assert [t for t, _ in got[:3]] == ["3x=15", "3x=16", "8x=15"] and got[0][1] == 0 and got[1][1] == pytest.approx(np.log(0.79 / 0.2), abs=0.05)
    assert got[0][0] == decode_ids(greedy_decode(lp[None])[0][0]) and all(a[1] <= b[1] for a, b in pairwise(got))
    assert other_readings(said("x=11"))[0][0] == "x=11"                 # the same character twice


def test_a_misread_line_is_asked_about_and_not_called_wrong():
    s = session(page("2x+3=11", said("2x=9", {3: ("8", 0.3)}), "x=4"))
    o = s.overlay
    assert o["state"] == "unsure" and o["ask"] == {"line": 1, "options": ["2x=9", "2x=8"]} and "Did you write 2x=9 or 2x=8?" in o["say"]
    assert [i["type"] for i in o["items"]] == ["highlight"] and not any(x["status"] == "error" for x in o["lines"])
    s.answer(1, "2x=8")
    assert s.overlay["state"] == "solved"


def test_a_real_mistake_is_still_found():
    assert session(page("2x+3=11", "2x=9")).overlay["state"] == "error"                                    # read clearly: said at once
    s = session(page("2x+3=11", said("2x=9", {3: ("8", 0.3)})))
    s.answer(1, "2x=9")
    assert s.overlay["state"] == "error" and s.overlay["say"].endswith("It should be 2x = 8.")


def test_the_line_above_may_be_the_misread_one():
    lines = page(said("2x+3=17", {6: ("1", 0.3)}), "2x=8", "x=4")
    texts = [x.text for x in lines]
    d = doubt(lines, texts, review(texts))
    assert d.line == 0 and d.options == ["2x+3=17", "2x+3=11"]


def test_an_unsure_line_with_no_better_reading_gets_yes_or_no():
    s = session(page("2x+3=11", said("2x=9", p=0.6)))
    assert s.overlay["ask"]["options"] == ["2x=9"]
    s.answer(1, None)
    assert s.overlay["state"] == "unclear" and s.reading.texts[1] == UNCLEAR_TEXT and "rewrite" in s.overlay["say"]


def test_an_answer_is_kept_while_the_line_stays_as_it_is():
    lines = page("2x+3=11", said("2x=9", {3: ("8", 0.3)}))
    s, blank = session(lines), np.full((1414, 1000, 3), 255, np.uint8)
    s.answer(1, "2x=8")
    s.take(page("2x+3=11", said("2x=9", {3: ("8", 0.3)}), "x=4"), blank)                                   # the next line was written
    assert s.overlay["state"] == "solved"
    s.take(page("2x+3=11", said("2x=6", {3: ("8", 0.3)})), blank)                                          # that line was written again
    assert s.overlay["state"] == "unsure"


def test_only_a_question_that_was_asked_can_be_answered():
    s = session(page("2x+3=11", said("2x=9", {3: ("8", 0.3)})))
    v = s.version
    s.answer(0, "2x=8")
    s.answer(1, "x=1")
    assert s.version == v and s.reading.texts == ["2x+3=11", "2x=9"]


def test_the_browser_answers_the_same_way():
    b = BrowserSession()
    b.session.take(page("2x+3=11", said("2x=9", {3: ("8", 0.3)}), "x=4"), np.full((1414, 1000, 3), 255, np.uint8))
    r = json.loads(b.answer(1, "2x=8"))
    assert r["overlay"]["state"] == "solved" and "hint" in r and "page" not in r
