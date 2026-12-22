import math
import random
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

from showme.cooking.engine import load_recipe, StepTracker
from showme.cooking.observe import History, Hand, Obj, Scene, is_on, is_over, saw_strokes, stir_turns
from showme.cooking.plan import plan
from showme.cooking.sim import Plan, perform, plans_for
from showme.scene.objects import Detection, ObjectTracker, merge_same

RECIPES = ["chai", "sandwich"]


def run_tracker(recipe, run):
    tr, h = StepTracker(recipe), History()
    for sc in run.scenes:
        h.add(sc)
        tr.update(h)
    return tr


def caught(tr, expect):
    kinds, key = expect
    for e in tr.events:
        if e.kind in kinds.split("|") and (key == e.step or key in e.objects):
            return True
    return False


@pytest.mark.parametrize("rid", RECIPES)
def test_recipes_load_and_are_acyclic(rid):
    r = load_recipe(rid)
    done = set()
    for _ in r.steps:   # recipe order must respect requirements
        nxt = [s for s in r.steps if s.id not in done and all(q in done for q in s.requires)]
        assert nxt
        done.add(nxt[0].id)
    assert r.prompts()


@pytest.mark.parametrize("rid", RECIPES)
@pytest.mark.parametrize("seed", [3, 11])
def test_clean_cook_completes_every_step_without_alarms(rid, seed):
    r = load_recipe(rid)
    tr = run_tracker(r, perform(r, Plan("none"), seed=seed))
    assert tr.finished
    assert [e for e in tr.events if e.kind != "done"] == []


@pytest.mark.parametrize("rid", RECIPES)
def test_every_planted_mistake_is_caught(rid):
    r = load_recipe(rid)
    for p in plans_for(r, random.Random(1)):
        if p.kind == "none":
            continue
        run = perform(r, p, seed=5)
        tr = run_tracker(r, run)
        for exp in run.expect:
            assert caught(tr, exp), (p, exp, [(e.kind, e.step, e.objects) for e in tr.events])


def test_stir_and_saw_are_told_apart():
    size = 90.0
    t = np.arange(40) / 10
    circle = np.stack([45 * np.cos(2 * math.pi * 0.9 * t), 25 * np.sin(2 * math.pi * 0.9 * t)], 1) + 300
    saw = np.stack([55 * np.sin(2 * math.pi * 1.5 * t), np.random.default_rng(0).normal(0, 3, len(t))], 1) + 300
    still = np.random.default_rng(1).normal(300, 4, (40, 2))
    assert abs(stir_turns(circle, size)) >= 1.5 and saw_strokes(circle, size) < 3
    assert saw_strokes(saw, size) >= 4 and abs(stir_turns(saw, size)) < 1.5
    assert saw_strokes(still, size) < 3 and abs(stir_turns(still, size)) < 1.5


def test_spatial_facts():
    stove = Obj(1, "stove", (0, 300, 400, 470))
    pan = Obj(2, "pan", (100, 310, 300, 420))
    milk = Obj(3, "milk", (170, 120, 250, 280), held=True)
    assert is_on(pan, stove) and not is_on(stove, pan)
    assert is_over(milk, pan)
    milk.held = False
    assert not is_over(milk, pan)


def test_over_seen_from_above():
    """A head camera looks straight down: a thing held over the platter is in front of it, not above it."""
    plate = Obj(1, "plate", (100, 100, 300, 260))
    oil = Obj(2, "oil", (150, 170, 200, 250), held=True)        # lower half of the platter, overlapping it
    beside = Obj(3, "salt", (330, 150, 370, 220), held=True)    # held next to the platter
    assert is_over(oil, plate) and not is_over(beside, plate)
    sink = Obj(4, "sink", (0, 0, 400, 300))
    tomato = Obj(5, "tomato", (180, 200, 220, 240), held=True)   # under the tap, inside the sink
    assert is_over(tomato, sink)
    tomato.held = False
    assert not is_over(tomato, sink)
    # given the hands, overlap counts only while a hand is at the held thing (not a remembered hold on a stale box)
    at_oil = Hand((205, 240), 40.0, True)        # palm just off the bottle's box, as when gripping it from outside
    far = Hand((380, 60), 40.0, True)
    assert is_over(oil, plate, [at_oil]) and not is_over(oil, plate, [far])
    high = Obj(6, "oil", (180, 20, 220, 90), held=True)   # above the platter in the image: front view, no hand needed
    assert is_over(high, plate, [far])


def test_scene_record_round_trip():
    """Saved scenes replay exactly: nothing is rounded, holds are saved as perception gave them."""
    from showme.cooking.session import scene_from_record, scene_record
    s = Scene(12.345678, [Obj(3, "oil", (10.123456, 20.5, 30.25, 40.0), 0.8123, held=True)],
              [Hand((15.987654, 25.5), 42.25, True, "Right")])
    r = scene_from_record(scene_record(s))
    assert r.t == s.t and r.objects == s.objects
    assert (r.hands[0].palm, r.hands[0].size, r.hands[0].grip, r.hands[0].side) == ((15.987654, 25.5), 42.25, True, "Right")


def test_unseen_frames_do_not_count_against_a_fact():
    r = load_recipe("chai")
    h, tr = History(), StepTracker(r)
    stove = Obj(1, "stove", (0, 300, 400, 470))
    pan = Obj(2, "pan", (100, 310, 300, 420))
    for i in range(25):   # pan on stove, but the pan is missed in every other frame
        h.add(Scene(i * 0.1, [stove, pan] if i % 2 else [stove], []))
        tr.update(h)
    assert "pan" in tr.done


def test_tracker_keeps_ids_and_corrects_for_detection_delay():
    tr = ObjectTracker(confirm_hits=1)
    tr.update([Detection("pan", (100, 100, 200, 180), 0.9)], 0.0)
    tid = tr.tracks[0].id
    snap = tr.snapshot()
    # The pan moves 30 px while detection runs (flow already moved the track) ...
    tr.tracks[0].box = (130, 100, 230, 180)
    # ... and the detection, of the earlier frame, arrives late.
    tr.update([Detection("pan", (102, 101, 202, 181), 0.9)], 0.8, snap)
    assert tr.tracks[0].id == tid and abs(tr.tracks[0].box[0] - 132) < 1e-6
    tr.update([], 5.0)
    assert tr.tracks == []


def test_optical_flow_moves_boxes():
    rng = np.random.default_rng(0)
    a = (rng.random((240, 320)) * 255).astype(np.uint8)
    a = cv2.GaussianBlur(a, (5, 5), 0)
    b = np.roll(a, 7, axis=1)
    tr = ObjectTracker(confirm_hits=1)
    tr.update([Detection("pan", (100, 80, 180, 160), 0.9)], 0.0)
    tr.flow(a)
    tr.flow(b)
    assert abs(tr.tracks[0].box[0] - 107) < 1.5


def test_duplicate_prompts_merge():
    d = merge_same([Detection("cup", (0, 0, 10, 10), 0.9), Detection("cup", (1, 0, 11, 10), 0.8),
                    Detection("milk", (1, 0, 11, 10), 0.7)])
    assert [x.name for x in d] == ["cup", "milk"]


def test_plan_points_at_the_right_objects():
    r = load_recipe("chai")
    tr = StepTracker(r)
    stove, pan = Obj(1, "stove", (0, 300, 400, 470)), Obj(2, "pan", (500, 560, 700, 680))
    sc = Scene(0.0, [stove, pan], [Hand((640, 700), 90)])
    h = History()
    h.add(sc)
    tr.update(h)
    ov = plan(tr, sc, tr.events)
    kinds = {i["type"] for i in ov["items"]}
    assert ov["current"] == "pan" and {"outline", "arrow", "ghost_hand", "label"} <= kinds
    arrow = next(i for i in ov["items"] if i["type"] == "arrow")
    assert arrow["from"]["obj"] == 2 and arrow["to"]["obj"] == 1


def test_cooking_websocket_end_to_end(monkeypatch):
    """Rendered frames of a simulated cook through the real WebSocket: steps get
    done, and an early pick-up is called out."""
    from fastapi.testclient import TestClient
    from showme import app as appmod
    from showme.cooking.simview import render
    monkeypatch.setenv("SHOWME_COOK", "sim")
    monkeypatch.setenv("SHOWME_SIM_PLAN", "early:milk")
    monkeypatch.setenv("SHOWME_SIM_SEED", "3")
    run = perform(load_recipe("chai"), Plan("early", None, "milk"), seed=3)
    client = TestClient(appmod.app)
    banners, current = [], set()
    with client.websocket_connect("/ws/cook?recipe=chai") as ws:
        assert ws.receive_json()["hello"]
        for i in range(0, 320, 2):
            img = cv2.resize(render(run.world[i], i), (640, 360))
            ws.send_bytes(b"\x00" + cv2.imencode(".jpg", img)[1].tobytes())
            r = ws.receive_json()
            assert "tracks" in r
            if "overlay" in r:
                current.add(r["overlay"]["current"])
                banners += [it["text"] for it in r["overlay"]["items"] if it["type"] == "banner"]
    assert any(b.startswith("Not the milk yet") for b in banners)
    assert {"pan", "water"} <= current


def test_cook_socket_takes_video_time(monkeypatch):
    """A played video sends each frame's own time (byte 1, float64); the reply echoes it and the steps done."""
    import struct
    import showme.app as appmod
    from fastapi.testclient import TestClient
    from showme.cooking.simview import render
    monkeypatch.setenv("SHOWME_COOK", "sim")
    monkeypatch.setenv("SHOWME_SIM_PLAN", "none")
    run = perform(load_recipe("chai"), Plan("none", None, None), seed=3)
    with TestClient(appmod.app).websocket_connect("/ws/cook?recipe=chai&clock=video") as ws:
        hello = ws.receive_json()
        assert [s["id"] for s in hello["steps"]] == [s.id for s in load_recipe("chai").steps]
        for i, t in enumerate((0.0, 0.5, 1.0)):
            img = cv2.resize(render(run.world[i], i), (640, 360))
            ws.send_bytes(b"\x01" + struct.pack("<d", t) + cv2.imencode(".jpg", img)[1].tobytes())
            r = ws.receive_json()
            assert r["t"] == t and "done" in r and "tracks" in r


def test_tuned_merge_keeps_open_vocabulary():
    """Objects the kitchen model knows use its branch; the rest keep prompts."""
    from showme.scene.objects import DEFAULT_DETECTOR, KITCHEN_DETECTOR, ObjectDetector
    if not (DEFAULT_DETECTOR.exists() and KITCHEN_DETECTOR.exists()):
        pytest.skip("detector weights not downloaded")
    d = ObjectDetector(load_recipe("chai"))
    assert set(d.tuned) == {"stove", "jug", "board", "knife", "cup"}   # pan opts out ("kitchen": null)
    assert {"tea", "milk", "sugar", "pan"} <= {oid for _, oid in d.pairs}
    assert len(d.model.model.names) == len(d.pairs)
    assert d.detect(np.zeros((480, 640, 3), np.uint8)) == []


def test_ego_head_names_roles_by_id_and_keeps_decoys():
    """The egocentric head is trained on role ids plus things mistaken for them (spoon, bowl, container)."""
    from showme.scene.objects import EGO_DETECTOR, ROOT, ObjectDetector
    base = ROOT / "models" / "yoloe-11m-seg.pt"
    if not (base.exists() and EGO_DETECTOR.exists()):
        pytest.skip("detector weights not downloaded")
    recipe = load_recipe("salad")
    d = ObjectDetector(recipe, weights=base, kitchen=EGO_DETECTOR, decoys=True, by_id=True)
    assert set(recipe.objects) <= set(d.tuned)                  # by id: oil and cheese too, despite "kitchen" names
    assert {"spoon", "bowl", "container"} <= set(d.tuned) - set(recipe.objects)
    assert not {oid for _, oid in d.pairs} - set(d.tuned)       # every prompt row replaced
    assert len(d.model.model.names) == len(d.pairs)
    assert d.detect(np.zeros((480, 640, 3), np.uint8)) == []
    plain = ObjectDetector(recipe, weights=base, kitchen=EGO_DETECTOR, by_id=True)
    assert set(plain.tuned) == set(recipe.objects)              # no decoys unless asked
    some = ObjectDetector(recipe, weights=base, kitchen=EGO_DETECTOR, decoys=True, by_id=True, union={"knife"})
    prompted = [oid for _, oid in some.pairs[:len(some.pairs) - len(some.tuned)]]
    assert set(prompted) == {"knife"}                           # only the knife keeps its text-prompt rows
    assert len(some.model.model.names) == len(some.pairs)


def test_keeps_prompt():
    from showme.scene.objects import keeps_prompt
    assert keeps_prompt(True, "knife") and not keeps_prompt(False, "knife")
    assert keeps_prompt({"knife", "plate"}, "plate") and not keeps_prompt({"knife"}, "oil")


# ---- role binding and holds ------------------------------------------------

def _det(name, box, score=0.8):
    return Detection(name, box, score)


def test_track_survives_a_name_flip_and_is_named_by_votes():
    tr = ObjectTracker()
    box = (100, 100, 200, 200)
    for i, name in enumerate(["kettle", "jug", "kettle", "kettle", "jug"]):
        tr.update([_det(name, box)], i * 0.8)
    assert len(tr.tracks) == 1 and tr.tracks[0].name == "kettle"
    old = ObjectTracker(vote=False)
    for i, name in enumerate(["kettle", "jug", "kettle"]):
        old.update([_det(name, box)], i * 0.8)
    assert len(old.tracks) == 2   # before: a misreading made a second object


def test_roles_are_exclusive_and_the_loser_falls_back():
    from showme.scene.roles import RoleBinder
    r = load_recipe("chai")
    tr = ObjectTracker()
    pan, jug = (100, 300, 300, 400), (600, 300, 680, 440)
    for i in range(6):   # the jug is called "pan" 2 times in 6
        tr.update([_det("pan", pan), _det("pan" if i in (1, 4) else "jug", jug)], i * 0.8)
    rb = RoleBinder(r, tr)
    objs = rb.apply(tr.objects())
    assert sorted(o.name for o in objs) == ["jug", "pan"]


def test_whatever_rests_on_the_stove_is_the_pan():
    from showme.scene.roles import RoleBinder
    r = load_recipe("chai")
    tr = ObjectTracker()
    rb = RoleBinder(r, tr)
    stove, pan, jug = (50, 300, 450, 520), (150, 260, 350, 380), (600, 300, 680, 440)
    for i in range(12):   # the pan is read as "jug" 2 times in 3; the real jug is always "jug"
        tr.update([_det("stove", stove), _det("jug" if i % 3 else "pan", pan), _det("jug", jug)], i * 0.8)
        rb.observe()
        objs = rb.apply(tr.objects())
    named = {o.name: o.box for o in objs}
    assert named["pan"] == pan and named["jug"] == jug


def test_one_object_per_gripping_hand():
    from showme.cooking.observe import Holds
    stove, pan, milk = Obj(1, "stove", (50, 300, 450, 520)), Obj(2, "pan", (150, 260, 350, 380)), Obj(3, "milk", (600, 300, 680, 460))
    holds = Holds(fixed={"stove"})
    hand = Hand((250, 330), 90, grip=True)
    assert holds.update([stove, pan, milk], [hand], 0.0) == {2}      # the pan, not the stove under it
    assert not stove.held and pan.held
    # a gripping hand sweeping fast across the milk does not pick it up
    holds = Holds(fixed={"stove"})
    holds.update([stove, pan, milk], [Hand((500, 600), 90, grip=True)], 0.0)
    assert holds.update([stove, pan, milk], [Hand((640, 380), 90, grip=True)], 0.1) == set()
    # stopping there and gripping does
    assert holds.update([stove, pan, milk], [Hand((642, 382), 90, grip=True)], 0.2) == {3}


def test_video_scoring():
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("run_video", Path(__file__).parents[1] / "tools" / "run_video.py")
    rv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rv)
    truth = {"steps": {"bread": [2.0, 6.0], "tomato_board": [8.0, 11.0]}, "mistakes": [["early", "cheese"]]}
    events = [{"t": 1.0, "kind": "early", "step": "cheese", "text": "", "objects": ["cheese"]},
              {"t": 9.0, "kind": "missing", "step": "slice", "text": "", "objects": ["knife"]}]
    s = rv.score(truth, {"bread": 5.0, "tomato_board": 30.0}, events)
    assert s["steps_recognised"] == 1                       # tomato_board marked far too late
    assert s["mistakes_caught"] == {"early:cheese": True}
    assert [e["kind"] for e in s["false_alarms"]] == ["missing"]


def test_salad_recipe_mirrors_the_captaincook4d_graph():
    r = load_recipe("salad")
    assert [s.id for s in r.steps][:4] == ["rinse", "dry", "slice", "place"]
    assert set(r.step("oil").requires) == {"salt", "cheese", "pepper", "garnish"}
    assert r.fixed() == {"sink"}


def test_cc4d_step_names():
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("cc4d", Path(__file__).parents[1] / "tools" / "cc4d_truth.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert m.step_id("Season-Season the tomato slices with salt") == "salt"
    assert m.step_id("Season-Season platter with 1/4 teaspoon black pepper") == "pepper"
    assert m.step_id("Add-Add a drizzle of extra-virgin olive oil, about 1 tablespoon, over the entire platter") == "oil"


def test_mined_regions_merge_unless_most_of_the_frame():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
    from ego_mine import merge
    regs = [{"kind": "hand", "crop": [0, 0, 100, 100]}, {"kind": "object", "crop": [50, 50, 150, 150]},
            {"kind": "object", "crop": [300, 300, 340, 340]}]
    out = merge(regs, 640 * 360)
    assert sorted(r["crop"] for r in out) == [[0, 0, 150, 150], [300, 300, 340, 340]]
    assert {r["kind"] for r in out if r["crop"][0] == 0} == {"hand"}      # a merge with a hand square is a hand region
    big = merge([{"kind": "object", "crop": [0, 0, 400, 300]}, {"kind": "object", "crop": [300, 0, 640, 360]}], 640 * 360)
    assert len(big) == 2                                                   # their union would be the whole frame
