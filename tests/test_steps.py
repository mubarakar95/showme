import pytest

from showme.reasoning.mathparse import ParseError, parse_line
from showme.reasoning.steps import next_step, review


@pytest.mark.parametrize("text", ["2x + 3 = 11", "3(x - 2) = 2x + 5", "x^2 - 5x + 6 = 0", "x = 2 or x = 3",
                                  "x/2 + 1 = 4", "2(x+1) + 3x", "(x-2)(x-3)=0", "2x − 3 = 5", "4 × x = 8"])
def test_parses_common_working(text):
    parse_line(text)


@pytest.mark.parametrize("text", ["import os = 1", "__import__('os')", "x = = 2", "lambda: 1", "", "abc + 1"])
def test_rejects_non_maths(text):
    with pytest.raises(ParseError):
        parse_line(text)


def test_correct_linear_working_is_solved():
    r = review(["2x + 3 = 11", "2x = 8", "x = 4"])
    assert [l.status for l in r.lines] == ["start", "ok", "ok"]
    assert r.solved and r.first_error is None


def test_finds_first_mistake_and_the_fix():
    r = review(["2x + 3 = 11", "2x = 14", "x = 7"])
    assert r.first_error == 1
    assert [l.status for l in r.lines] == ["start", "error", "unchecked"]
    assert r.fix.say == "Subtract 3 from both sides" and r.fix.write == "2x = 8"


def test_a_step_that_skips_ahead_correctly_is_fine():
    r = review(["2x + 3 = 11", "x = 4"])
    assert r.first_error is None and r.solved


@pytest.mark.parametrize("line, say, write", [
    ("3(x - 2) = 2x + 5", "Expand the brackets", "3x - 6 = 2x + 5"),
    ("3x - 6 = 2x + 5", "Subtract 2x from both sides", "x - 6 = 5"),
    ("x - 6 = 5", "Add 6 to both sides", "x = 11"),
    ("4x = 10", "Divide both sides by 4", "x = 5/2"),
    ("5 = x - 2", "Swap the two sides", "x - 2 = 5"),
    ("x^2 - 5x + 6 = 0", "Factor the left side", "(x - 2)(x - 3) = 0"),
    ("(x - 2)(x - 3) = 0", "Set each bracket equal to zero", "x = 2 or x = 3"),
    ("x^2 = 9", "Move everything to one side", "x^2 - 9 = 0"),
    ("2(x + 1) + 3x", "Expand and collect like terms", "5x + 2"),
])
def test_next_step(line, say, write):
    s = next_step(parse_line(line))
    assert (s.say, s.write) == (say, write)


def test_quadratic_chain():
    r = review(["x^2 - 5x + 6 = 0", "(x-2)(x-3)=0", "x = 2 or x = 3"])
    assert r.solved and r.first_error is None


def test_wrong_root_is_caught():
    r = review(["x^2 - 5x + 6 = 0", "x = 2 or x = 4"])
    assert r.first_error == 1


def test_unreadable_line_is_skipped_not_fatal():
    r = review(["2x + 3 = 11", "2x = 8 =", "x = 4"])
    assert [l.status for l in r.lines] == ["start", "unreadable", "ok"]
    assert r.solved
