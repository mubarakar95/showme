import random

import numpy as np
import pytest

from showme.ocr.compose import compose
from showme.ocr.data import CHAR_TO_ID, HEIGHT, decode_ids, encode, latex_to_plain, prepare_crop, render_strokes
from showme.ocr.metrics import cer, norm
from showme.ocr.problems import to_plain, worked
from showme.ocr.wide import alphabet, cut_at_bar, fraction_parts, line_tokens
from showme.reasoning.steps import review
from showme.recognize.base import ReadLine
from showme.recognize.local import DEFAULT_MODEL, RoutedRecognizer, to_maths


@pytest.mark.parametrize("latex, plain", [
    ("x^{2}+3x=0", "x^2+3x=0"), ("2\\times 3", "2*3"), ("x^{2n}", "x^(2n)"), ("a \\cdot b", "a*b"),
    ("\\left(x+1\\right)", "(x+1)"),
    ("\\frac{1}{2}", None), ("a_{1}", None), ("\\sqrt{x}", None), ("x^{y^{2}}", None), ("\\alpha", None),
])
def test_latex_to_plain(latex, plain):
    assert latex_to_plain(latex) == plain


@pytest.mark.parametrize("latex, tokens", [
    ("x^{2}+3x=0", "x ^ 2 + 3 x = 0"), ("x^{2n}", "x ^ ( 2 n )"), ("a_{1},b", "a _ 1 , b"),
    (r"\alpha^{\prime}\le\{0\}", r"\alpha \prime \le { 0 }"), (r"\mathbb{R}\times 2", r"\mathbbR * 2"),
    (r"\frac{1}{2}", None), (r"\sum_{i}x", None), (r"\sqrt{x}", None), ("x^{2", None), ("x^{}", None), ("", None),
])
def test_one_line_maths_in_the_wider_alphabet(latex, tokens):
    assert line_tokens(latex) == (tokens.split() if tokens else None)


def test_wider_labels_agree_with_the_readers_own_format():
    for latex in ("x^{2}+3x=0", "x^{2n}", "2\\times 3", "a \\cdot b"):
        assert "".join(line_tokens(latex)) == latex_to_plain(latex)


def test_a_fraction_is_cut_into_lines_at_its_bar():
    assert fraction_parts(r"x=\frac{a+1}{2b}y") == [["x", "="], ["a", "+", "1"], ["2", "b"], ["y"]]
    assert fraction_parts(r"\frac{1}{\frac{2}{3}}") is None and fraction_parts(r"\frac{1}{2}+\frac{1}{3}") is None

    def tick(x, y):
        return np.array([[x, y], [x + 8, y + 10]], np.float32)
    bar = np.array([[40, 50], [100, 51]], np.float32)
    before, top, bottom, after = tick(10, 45), tick(60, 20), tick(70, 70), tick(120, 45)
    cut = cut_at_bar([before, bar, bottom, top, after])
    assert [len(c) for c in cut] == [1, 1, 1, 1]
    assert all(c[0] is s for c, s in zip(cut, (before, top, bottom, after)))
    assert cut_at_bar([before, bar, top]) is None                                     # nothing under it: a minus
    assert cut_at_bar([bar, top, bottom, np.array([[70, 20], [70, 90]], np.float32)]) is None   # ink across the bar


def test_the_wide_alphabet_starts_with_the_readers_own():
    a = alphabet([["x", r"\alpha"]] * 40 + [["y", r"\beta"]])
    assert a[: len(CHAR_TO_ID)] == list(CHAR_TO_ID) and a[len(CHAR_TO_ID):] == [r"\alpha"]


def test_encode_decode_round_trip():
    s = "x^2-5x+6=0"
    assert decode_ids(encode(s)) == s


@pytest.mark.parametrize("raw, maths", [
    ("x=2orx=3", "x=2 or x=3"), ("x=2x=3", "x=2 or x=3"), ("y=-4ory=5", "y=-4 or y=5"),
    ("2x+3=11", "2x+3=11"), ("x=4", "x=4"), ("x=3.", "x=3"), ("x=2.5", "x=2.5"),
])
def test_model_output_becomes_maths(raw, maths):
    assert to_maths(raw) == maths


def test_metrics():
    assert cer("2x+3=11", "2x+3=11") == 0
    assert cer("2x+3=12", "2x+3=11") == pytest.approx(1 / 7)
    assert norm("x = 2 or x = 3") == norm("x=2;x=3")


def test_generated_working_has_the_verdict_it_claims():
    rng = random.Random(0)
    for _ in range(300):
        w = worked(rng)
        assert review(w.lines).first_error == w.first_error
        assert all(c in CHAR_TO_ID or c in " ;" for line in w.lines for c in to_plain(line))


def _fake_bank():
    # One square-ish glyph per character: enough to test layout, not looks.
    box = [np.array([[0, 0], [60, 0], [60, 100], [0, 100], [0, 0]], np.float32)]
    return {c: [box] for c in CHAR_TO_ID}


def test_compose_lays_glyphs_left_to_right_and_raises_superscripts():
    strokes = compose("x^2", _fake_bank(), random.Random(0))
    assert strokes is not None and len(strokes) == 2
    x_glyph, sup = strokes
    assert sup[:, 0].min() > x_glyph[:, 0].max() - 5          # to the right
    assert sup[:, 1].mean() < x_glyph[:, 1].mean()             # higher (y grows down)
    assert np.ptp(sup[:, 1]) < np.ptp(x_glyph[:, 1]) * 1.2     # not bigger


def test_compose_reports_missing_glyphs():
    assert compose("x+1", {"x": _fake_bank()["x"]}, random.Random(0)) is None


def test_render_and_prepare_match_model_input():
    strokes = compose("2x+3=11", _fake_bank(), random.Random(1))
    img = render_strokes(strokes, np.random.default_rng(0))
    assert img.shape[0] == HEIGHT and img.dtype == np.uint8 and img.max() > 200
    page_crop = np.zeros((60, 400), np.uint8)
    page_crop[20:40, 30:300] = 255
    prepared = prepare_crop(page_crop)
    assert prepared.shape[0] == HEIGHT and prepared.max() > 200


class _Fixed:
    def __init__(self, lines, name):
        self.lines, self.name, self.calls = lines, name, 0

    def read(self, page):
        self.calls += 1
        return self.lines


def test_router_keeps_confident_parseable_reads_local():
    local = _Fixed([ReadLine("2x+3=11", None, 0.95), ReadLine("2x=8", None, 0.9)], "local")
    teacher = _Fixed([ReadLine("teacher", None)], "teacher")
    r = RoutedRecognizer(local, teacher, threshold=0.6)
    assert [l.text for l in r.read(None)] == ["2x+3=11", "2x=8"]
    assert teacher.calls == 0 and r.last_route == "local"


@pytest.mark.parametrize("lines", [
    [ReadLine("2x+3=11", None, 0.3)],          # unsure
    [ReadLine("2x+=11=", None, 0.99)],         # confident but not maths
    [],                                        # nothing read
])
def test_router_falls_back_to_teacher(lines):
    teacher = _Fixed([ReadLine("2x+3=11", None)], "teacher")
    r = RoutedRecognizer(_Fixed(lines, "local"), teacher)
    assert r.read(None)[0].text == "2x+3=11" and r.last_route == "teacher"


def test_router_without_teacher_returns_local():
    r = RoutedRecognizer(_Fixed([ReadLine("2x", None, 0.1)], "local"), None)
    assert r.read(None)[0].text == "2x"


@pytest.mark.skipif(not DEFAULT_MODEL.exists(), reason="trained model not present")
def test_local_model_reads_a_rendered_line():
    from showme.recognize.local import LocalRecognizer
    rec = LocalRecognizer()
    (text, conf), = rec.read_crops([render_strokes(compose("2x", _fake_bank(), random.Random(0)))])
    assert isinstance(text, str) and 0.0 <= conf <= 1.0
