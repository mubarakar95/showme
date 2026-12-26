import json
import time

import cv2
import pytest
from fastapi.testclient import TestClient

from showme.homework import MARKS, NUDGE, SHOW, HomeworkSession, plan_overlay
from showme.recognize.base import ReadLine
from showme.recognize.gemini import parse_response
from showme.synth import default_corners, make_scene, place_on_desk, render_page

WRONG = ["2x + 3 = 11", "2x = 14", "x = 7"]


def types(ov):
    return [i["type"] for i in ov["items"]]


def test_hint_levels_give_away_progressively_more():
    _, boxes = render_page(WRONG)
    marks, _ = plan_overlay(WRONG, boxes, MARKS)
    nudge, _ = plan_overlay(WRONG, boxes, NUDGE)
    show, _ = plan_overlay(WRONG, boxes, SHOW)
    assert types(marks) == ["circle"]
    assert types(nudge) == ["circle", "note"]
    assert types(show) == ["circle", "note", "ghost_ink"]
    assert show["items"][2]["text"] == "2x = 8"
    assert all(o["state"] == "error" for o in (marks, nudge, show))


def test_error_circle_surrounds_the_wrong_line_and_ghost_ink_avoids_later_lines():
    _, boxes = render_page(WRONG)
    ov, _ = plan_overlay(WRONG, boxes, SHOW)
    circle = ov["items"][0]["box"]
    bad = boxes[1]
    assert circle[0] <= bad[0] and circle[1] <= bad[1] and circle[2] >= bad[2] and circle[3] >= bad[3]
    ghost = ov["items"][2]
    later = boxes[2]
    assert not (later[1] <= ghost["at"][1] <= later[3] and ghost["at"][0] <= later[2])


def test_next_step_is_written_below_the_last_line():
    lines = ["2x + 3 = 11"]
    _, boxes = render_page(lines)
    ov, _ = plan_overlay(lines, boxes, SHOW)
    ghost = next(i for i in ov["items"] if i["type"] == "ghost_ink")
    assert ghost["text"] == "2x = 8"
    assert ghost["at"][1] > boxes[0][3]
    assert ov["state"] == "next"


def test_solved_gets_a_tick():
    lines = ["2x + 3 = 11", "2x = 8", "x = 4"]
    _, boxes = render_page(lines)
    ov, _ = plan_overlay(lines, boxes, NUDGE)
    assert ov["state"] == "solved" and types(ov) == ["check"]


def test_gemini_response_parsing():
    payload = {"candidates": [{"content": {"parts": [{"text": json.dumps([
        {"text": "2x = 14", "box_2d": [240, 150, 280, 330]},
        {"text": "2x + 3 = 11", "box_2d": [140, 150, 180, 420]},
        {"text": "  "},
    ])}]}}]}
    lines = parse_response(payload)
    assert [l.text for l in lines] == ["2x + 3 = 11", "2x = 14"]  # sorted top to bottom, blanks dropped
    assert lines[0].box == [150, 197, 420, 254]


def test_gemini_bad_response_is_empty_not_a_crash():
    assert parse_response({}) == []
    assert parse_response({"candidates": [{"content": {"parts": [{"text": "not json"}]}}]}) == []


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("SHOWME_RECOGNIZER", "oracle")
    monkeypatch.setenv("SHOWME_ORACLE", "|".join(WRONG))
    from showme.app import app
    return TestClient(app)


def test_websocket_end_to_end(client):
    """Small frames -> corners every frame -> server asks for a keyframe once
    the page is steady -> full-resolution keyframe is read -> overlay."""
    frame = make_scene(WRONG[:2], seed=9).frame
    small = cv2.resize(frame, (640, 360))
    tracking = b"\x00" + cv2.imencode(".jpg", small)[1].tobytes()
    key = b"\x01" + cv2.imencode(".jpg", frame)[1].tobytes()
    with client.websocket_connect("/ws") as ws:
        hello = json.loads(ws.receive_text())
        assert hello["recognizer"] == "oracle"
        ws.send_text(json.dumps({"hint": SHOW}))
        overlay, asked = None, False
        deadline = time.time() + 10
        while overlay is None and time.time() < deadline:
            ws.send_bytes(tracking)
            reply = json.loads(ws.receive_text())
            assert reply["page"] is not None and len(reply["page"]["corners"]) == 4
            overlay = reply.get("overlay")
            if reply.get("want_keyframe"):
                asked = True
                ws.send_bytes(key)
                overlay = json.loads(ws.receive_text()).get("overlay") or overlay
            time.sleep(0.03)
        assert asked, "server never asked for a keyframe"
        assert overlay is not None, "no guidance within 10 s"
        assert overlay["state"] == "error"
        assert [i["type"] for i in overlay["items"]] == ["circle", "note", "ghost_ink"]


def test_low_confidence_lines_are_asked_to_be_rewritten_not_judged():
    from showme.homework import checkable_texts
    from showme.recognize.base import ReadLine
    read = [ReadLine("2x + 3 = 11", None, 0.97), ReadLine("(n)ma^z", None, 0.15)]
    texts = checkable_texts(read)
    _, boxes = render_page(["2x + 3 = 11", "2x = 8"])
    ov, _ = plan_overlay(texts, boxes, SHOW)
    assert ov["state"] == "unclear"
    assert "line 2" in ov["say"]
    assert types(ov) == ["highlight"]  # no guidance built on an unreadable line


def test_a_written_page_and_a_photo_are_answered_at_once(client):
    """The writing pad and a photo: one message, one answer; and more help without sending the page again."""
    scene = make_scene(WRONG[:2], seed=9)
    with client.websocket_connect("/ws") as ws:
        ws.receive_text()
        ws.send_bytes(b"\x02" + cv2.imencode(".jpg", scene.page)[1].tobytes())
        reply = json.loads(ws.receive_text())
        assert reply["overlay"]["state"] == "error" and reply["page"] is None
        ws.send_text(json.dumps({"hint": SHOW}))
        reply = json.loads(ws.receive_text())
        assert reply["hint"] == SHOW and "ghost_ink" in [i["type"] for i in reply["overlay"]["items"]]
        ws.send_bytes(b"\x03" + cv2.imencode(".jpg", scene.frame)[1].tobytes())
        reply = json.loads(ws.receive_text())
        assert reply["overlay"]["state"] == "error" and len(reply["page"]["corners"]) == 4
        ws.send_bytes(b"\x03" + cv2.imencode(".jpg", scene.page[:, :900])[1].tobytes())      # a close-up without the page's edges
        x1, y1 = json.loads(ws.receive_text())["page"]["corners"][2]
        assert x1 > 0.99 and y1 > 0.99


def test_the_hint_covers_no_writing():
    boxes = [[100, 80, 460, 150], [100, 190, 340, 260], [100, 300, 220, 370]]
    ov, _ = plan_overlay(["3x+5=20", "3x=25", "x=5"], boxes, SHOW)
    note = next(i for i in ov["items"] if i["type"] == "note")
    (x, y), w = note["at"], 19 * len(note["text"]) + 30
    assert x + w < 1000 and not any(x < b[2] and x + w > b[0] and y - 30 < b[3] and y + 30 > b[1] for b in boxes)


@pytest.mark.parametrize("texts,right", [(["2x+3=11"], 420), (["2x+3=11"], 760), (["5x-4=2x+8"], 900), (["2x+3=11", "2x=8"], 700)])
def test_the_next_step_stays_on_the_page(texts, right):
    boxes = [[100, 80 + 110 * i, right, 150 + 110 * i] for i in range(len(texts))]
    note = next(i for i in plan_overlay(texts, boxes, SHOW)[0]["items"] if i["type"] == "note")
    (x, y), w = note["at"], 19 * len(note["text"]) + 30
    assert x > 0 and x + w < 1000 and not any(x < b[2] and x + w > b[0] and y - 30 < b[3] and y + 30 > b[1] for b in boxes)


@pytest.mark.parametrize("hint", [NUDGE, SHOW])
@pytest.mark.parametrize("right,later", [(420, 0), (660, 0), (660, 1), (800, 2)])
def test_a_correction_covers_no_writing(hint, right, later):
    texts = ["3x+5=20", "3x=25", "x=5", "x=5"][:2 + later]
    boxes = [[165, 130 + 150 * i, right, 222 + 150 * i] for i in range(len(texts))]
    items = {i["type"]: i for i in plan_overlay(texts, boxes, hint)[0]["items"]}
    note, spots = items["note"], []
    x, y = note["at"]
    spots.append([x, y - 30, x + 19 * len(note["text"]) + 30, y + 30])
    if hint == SHOW:
        ink = items["ghost_ink"]
        x, y = ink["at"]
        spots.append([x, y - int(0.65 * ink["size"]), x + int(0.45 * ink["size"] * len(ink["text"])), y])
    for i, s in enumerate(spots):
        assert s[0] > 0 and s[2] < 1000
        assert not any(s[0] < o[2] and s[2] > o[0] and s[1] < o[3] and s[3] > o[1] for o in boxes + spots[:i])


def test_a_line_is_read_once_it_is_finished():
    lines = ["2x + 3 = 11", "2x = 14"]
    session = HomeworkSession(recognizer=None)
    frames = [place_on_desk(render_page(lines[:n], seed=3)[0], default_corners((1280, 1280)), (1280, 1280)) for n in (1, 2, 2)]
    looks = [session.look(f, "keyframe") for f in frames]
    assert [r["writing"] for r, _ in looks] == [True, True, False]
    assert [flat is not None for _, flat in looks] == [False, False, True]


def test_reading_the_same_page_again_keeps_the_drawing():
    session, box = HomeworkSession(recognizer=None), [170, 200, 420, 240]
    flat = render_page(["2x + 3 = 11"], seed=3)[0]
    session.take([ReadLine("2x+3=11", box, 0.9)], flat)
    before = session.version, session.overlay
    session.take([ReadLine("2x+3=11", [b + 4 for b in box], 0.9)], flat)
    assert (session.version, session.overlay) == before
    session.take([ReadLine("2x+3=11", [b + 60 for b in box], 0.9)], flat)
    assert session.version == before[0] + 1
