import numpy as np
import pytest

from showme.synth import make_scene
from showme.vision.lines import find_lines, ink_changed, ink_fingerprint
from showme.vision.page import PageTracker, detect_page, rectify

LINES = ["2x + 3 = 11", "2x = 14", "x = 7"]


@pytest.mark.parametrize("tilt, shift", [(0.0, (0, 0)), (0.12, (0.1, 0)), (-0.1, (-0.12, 0.0)), (0.05, (0.2, 0))])
def test_page_corners_are_found_accurately(tilt, shift):
    sc = make_scene(LINES, seed=1, tilt=tilt, shift=shift)
    corners = detect_page(sc.frame)
    assert corners is not None
    assert np.abs(corners - sc.corners).max() < 8  # pixels, in a 1280x720 frame


def test_no_page_no_detection():
    rng = np.random.default_rng(0)
    desk = rng.integers(40, 120, (720, 1280, 3), dtype=np.uint8)
    assert detect_page(desk) is None


def test_lines_are_found_on_the_flattened_page():
    sc = make_scene(LINES, seed=2)
    boxes = find_lines(rectify(sc.frame, detect_page(sc.frame)))
    assert len(boxes) == len(LINES)
    for found, truth in zip(boxes, sc.boxes):
        # vertical centre within a third of a line of the truth
        fy, ty = (found.y0 + found.y1) / 2, (truth[1] + truth[3]) / 2
        assert abs(fy - ty) < 0.33 * (truth[3] - truth[1])


def test_new_writing_is_noticed_but_noise_is_not():
    def fp(n, noise_seed):
        sc = make_scene(LINES[:n], seed=4)
        rng = np.random.default_rng(noise_seed)
        f = np.clip(sc.frame.astype(int) + rng.normal(0, 3, sc.frame.shape), 0, 255).astype(np.uint8)
        return ink_fingerprint(rectify(f, detect_page(f)))
    a = fp(2, 0)
    assert not ink_changed(a, fp(2, 1))
    assert ink_changed(a, fp(3, 1))


def test_tracker_reports_stable_only_after_the_page_stops():
    tracker = PageTracker()
    sc = make_scene(LINES, seed=5)
    states = [tracker.update(sc.frame, now=i / 15) for i in range(8)]
    assert not states[0].stable and states[-1].stable
    moved = make_scene(LINES, seed=5, shift=(0.15, 0))
    assert not tracker.update(moved.frame, now=1.0).stable


def test_tracker_holds_page_through_a_short_dropout():
    tracker = PageTracker(hold_seconds=0.5)
    sc = make_scene(LINES, seed=6)
    tracker.update(sc.frame, now=0.0)
    blank = np.zeros_like(sc.frame)
    assert tracker.update(blank, now=0.3).corners is not None
    assert tracker.update(blank, now=0.9).corners is None


def test_close_up_is_recognised_as_whole_frame_and_kept_undistorted():
    from showme.vision.page import PAGE_H, PAGE_W, fit_page, is_whole_frame
    h, w = 900, 1600
    assert is_whole_frame(np.array([[2, 3], [w - 4, 1], [w - 2, h - 3], [1, h - 1]], np.float32), (h, w))
    sc = make_scene(LINES, seed=1)
    assert not is_whole_frame(sc.corners, sc.frame.shape)
    img = np.zeros((h, w, 3), np.uint8)
    page = fit_page(img)
    assert page.shape == (PAGE_H, PAGE_W, 3)
    content = np.where(page.sum(axis=2) < 765)  # the original (black) area
    ch, cw = content[0].max() + 1, content[1].max() + 1
    assert abs(cw / ch - w / h) < 0.02  # aspect ratio preserved


def _page_with(lines_y, tails=(), strike=False):
    import cv2
    page = np.full((1414, 1000, 3), 255, np.uint8)
    for y in lines_y:
        cv2.putText(page, "y + 7 = 10", (100, y), cv2.FONT_HERSHEY_SIMPLEX, 2.4, (20, 20, 20), 5)
    for x, y0, y1 in tails:       # long descender reaching the next line
        cv2.line(page, (x, y0), (x - 10, y1), (20, 20, 20), 5)
    if strike:
        cv2.line(page, (90, lines_y[0] - 70), (600, lines_y[-1] + 30), (20, 20, 20), 5)
    return page


def test_lines_joined_by_descenders_are_split():
    from showme.vision.lines import line_ink
    page = _page_with([300, 420, 540], tails=[(130, 300, 360), (130, 420, 480)])
    found = line_ink(page)
    assert len(found) == 3
    # The tail stays with its own line: each mask holds ink only near its line.
    for (box, mask), y in zip(found, [300, 420, 540]):
        assert box.y0 > y - 90 and box.y1 < y + 120


def test_crossed_out_lines_are_still_separate_lines():
    assert len(find_lines(_page_with([300, 420, 540], strike=True))) == 3


def test_exponent_and_descender_stay_one_line():
    import cv2
    page = np.full((1414, 1000, 3), 255, np.uint8)
    cv2.putText(page, "y + 7y = 0", (100, 300), cv2.FONT_HERSHEY_SIMPLEX, 2.4, (20, 20, 20), 5)
    cv2.putText(page, "2", (140, 248), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (20, 20, 20), 4)
    cv2.line(page, (130, 300), (120, 380), (20, 20, 20), 5)
    assert len(find_lines(page)) == 1
