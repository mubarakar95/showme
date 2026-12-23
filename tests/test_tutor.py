"""Chat tutorials: the library, matching a request to it, the model's answer checked, and the safety refusals."""
import json
from pathlib import Path

from fastapi.testclient import TestClient

from showme import tutor
from showme.app import app

ROOT = Path(__file__).resolve().parent.parent
TUTORIALS = ROOT / "tutorials"


def test_library_has_recipes_and_repairs():
    items = tutor.library()
    titles = {t["title"] for t in items}
    assert {"Tomato mozzarella salad", "Masala chai (2 cups)", "Fix a dripping tap", "Fix a bike puncture"} <= titles
    for t in items:
        ids = {o["id"] for o in t["objects"]}
        assert t["steps"] and all(s["action"] in tutor.ACTIONS for s in t["steps"])
        assert all(o["shape"] in tutor.SHAPES for o in t["objects"])
        for s in t["steps"]:      # every step's objects are drawn
            assert set(s["uses"]) <= ids and (s["target"] is None or s["target"] in ids)
    recipes = [t for t in items if t["source"] == "recipe"]
    assert recipes and all(t["live"] for t in recipes)


def test_library_files_lose_nothing_when_checked():
    """Everything written in tutorials/ survives validate(), so a misspelt field or an over-long list shows up here.
    (That `at` and `after` name real parts of the 3D models is checked by tools/check_tutorials.js.)"""
    files = sorted(TUTORIALS.glob("*.json"))
    assert len(files) == 24
    given = lambda d: {k: v for k, v in d.items() if v not in (None, "", [])}
    for p in files:
        raw, t = json.loads(p.read_text()), tutor.validate(json.loads(p.read_text()))
        ids = {o["id"] for o in t["objects"]}
        for key in ("objects", "steps"):
            for a, b in zip(raw[key], t[key], strict=True):
                assert given(a) == given(b), (p.name, a["id"])
        for s in t["steps"]:
            assert all(ref.split(".")[0] in ids for ref in s.get("after", {})), (p.name, s["id"])


def test_near_misses_go_to_the_model_not_the_library():
    for ask in ["scramble an egg", "paint a wall", "hang a shelf", "change a bike chain", "change a car battery", "change car oil",
                "change a watch battery", "unblock a toilet", "hang a door",
                "tie a half windsor", "tie a clove hitch", "tie my hair", "clean my shoes", "tie a ribbon bow", "iron a tie", "how to untie a knot"]:
        assert tutor.match(ask, tutor.library()) is None, ask
    assert tutor.match("make chai for two", tutor.library())["live"] == "chai"


def test_with_a_model_another_dish_is_not_answered_from_the_library():
    lib = tutor.library()
    for ask in ["make a grilled cheese sandwich", "peanut butter sandwich", "blueberry pancakes", "make a peanut butter and jelly sandwich",
                "patch a hole in my jeans", "tighten a loose cupboard hinge", "fix a flat football", "unblock the shower", "hang a picture on a string", "my garden hose is dripping"]:
        assert tutor.match(ask, lib, strict=True) is None, ask
    for ask in ["make pancakes", "how do I fry an egg", "easy pancakes recipe", "a quick cheese sandwich", "how do I boil an egg", "make chai for two", "my kitchen tap is dripping", "my old kitchen tap won't stop dripping", "cook pasta", "make pizza"]:
        assert tutor.match(ask, lib, strict=True) or tutor.match(ask, lib) is None, ask
    for t in lib:
        assert tutor.match(f"help me {t['title'].lower()} at home", lib, strict=True) == t


def test_staging_from_a_model_is_checked():
    t = tutor.validate({"title": "x", "objects": [{"id": "a", "name": "a", "shape": "tap", "parts": {"cap": "off", "<b>": "x"}, "on": "nope nope"}],
                        "steps": [{"id": "s", "say": "Do it.", "action": "remove", "uses": [], "target": "a", "at": "cap", "zoom": 900, "view": [1, "x"],
                                   "after": {"a.cap": "off", "ghost.cap": "off", "a.cap; x": "y"}}]})
    assert t["objects"][0]["parts"] == {"cap": "off"} and "on" not in t["objects"][0]
    s = t["steps"][0]
    assert s["at"] == "cap" and s["after"] == {"a.cap": "off"} and "zoom" not in s and "view" not in s


def test_recipe_steps_become_animated_actions():
    salad = next(t for t in tutor.library() if t["live"] == "salad")
    acts = {s["id"]: s["action"] for s in salad["steps"]}
    assert acts["rinse"] == "rinse" and acts["dry"] == "wipe" and acts["slice"] == "cut"
    assert acts["salt"] == "sprinkle" and acts["cheese"] == "sprinkle" and acts["oil"] == "pour"
    chai = next(t for t in tutor.library() if t["live"] == "chai")
    assert {s["id"]: s["wait_s"] for s in chai["steps"] if "wait_s" in s} == {"boil": 120, "simmer": 60}   # as the step says
    assert any(o["id"] == "seasoning" for o in salad["objects"])   # all 11 of its objects are kept


def test_requests_find_the_library_tutorial():
    for ask, title in [("my tap is dripping", "Fix a dripping tap"), ("how do I fix a flat bike tyre", "Fix a bike puncture"),
                       ("unblock my kitchen sink", "Unblock a sink with a plunger"), ("how do I make masala chai", "Masala chai (2 cups)"),
                       ("cheese sandwich please", "Cheese and tomato sandwich"), ("change a light bulb", "Change a bulb in a table lamp"),
                       ("how do I hang a picture", "Hang a picture on the wall"), ("fill a hole in the wall", "Fill a small hole in a wall"),
                       ("how to fry an egg", "Fry an egg"), ("make french press coffee", "Make coffee in a French press"),
                       ("repot my plant", "Repot a house plant"), ("boil an egg", "Boil an egg"), ("make pancakes", "Make pancakes"),
                       ("how do I drain spaghetti", "Cook pasta"), ("grow basil from seed", "Grow basil from seed"),
                       ("a button fell off my shirt", "Sew on a button"), ("my toilet keeps running", "Fix a toilet that keeps running"),
                       ("my door is sagging", "Fix a loose door hinge"), ("my door squeaks", "Stop a door squeaking"),
                       ("I have a flat tyre on my car", "Change a flat car tyre"), ("change a tyre", "Change a flat car tyre"),
                       ("my bike has a puncture", "Fix a bike puncture"), ("my tv remote is dead", "Change the batteries in a remote"),
                       ("how do I tie my shoelaces", "Tie your shoelaces"), ("tie my shoes", "Tie your shoelaces"), ("tie a bow", "Tie your shoelaces"),
                       ("how to tie a tie", "Tie a tie"), ("tie a necktie for an interview", "Tie a tie"), ("how do I do a four in hand", "Tie a tie"), ("how do I tie a bowline", "Tie a bowline"), ("tie a rope to a post", "Tie a bowline"),
                       ("tie a windsor knot", "Tie a Windsor knot"), ("how to tie my tie in a full windsor", "Tie a Windsor knot"),
                       ("tie a bow tie", "Tie a bow tie"), ("how do I tie a bowtie for a wedding", "Tie a bow tie"), ("tie my tie for a wedding", "Tie a tie"), ("how to tie a bow?", "Tie your shoelaces")]:
        r = tutor.reply(ask, ask=lambda m: (_ for _ in ()).throw(AssertionError("model asked")))
        assert r["tutorial"]["title"] == title, ask


def test_hazardous_requests_are_refused_without_asking_the_model():
    def never(m):
        raise AssertionError("model asked")
    for ask in ["how do I fix my gas boiler", "rewire a light switch", "replace a plug socket", "bleed my brake lines"]:
        r = tutor.reply(ask, ask=never)
        assert r.get("refused") and r["tutorial"] is None, ask


MODEL_ANSWER = {
    "title": "Change a bike chain", "kind": "repair", "intro": "Ten minutes with a chain tool.",
    "safety": ["Check the chain is joined before riding."],
    "objects": [{"id": "chain", "name": "chain", "shape": "ring", "color": "#333333"},
                {"id": "tool", "name": "chain tool", "shape": "spaceship", "color": "red"},
                {"id": "bike", "name": "bike", "shape": "wheel"}],
    "steps": [{"id": "s1", "say": "Shift to the smallest sprocket.", "action": "twist", "uses": [], "target": "bike", "direction": "clockwise"},
              {"id": "s2", "say": "Push a pin out with the chain tool.", "action": "yeet", "uses": ["tool", "ghost"], "target": "chain"},
              {"id": "s3", "say": "", "action": "place"},
              {"id": "s4", "say": "Thread the new chain and join it.", "action": "insert", "uses": ["chain"], "target": "nowhere"}],
}


def test_model_answers_are_checked():
    r = tutor.reply("how do I change a bike chain", ask=lambda m: json.loads(json.dumps(MODEL_ANSWER)))
    t = r["tutorial"]
    assert t["source"] == "model" and t["live"] is None and "language model" in r["reply"]
    assert [o["shape"] for o in t["objects"]] == ["ring", "block", "wheel"]          # unknown shape -> block
    assert t["objects"][1]["color"] == ""                                            # not a hex colour
    assert [s["id"] for s in t["steps"]] == ["s1", "s2", "s4"]                       # the empty step is dropped
    assert t["steps"][1]["action"] == "place" and t["steps"][1]["uses"] == ["tool"]  # unknown action, unknown object
    assert t["steps"][2]["target"] is None


def test_model_refusal_and_failure():
    r = tutor.reply("how do I build a deck", ask=lambda m: {"refuse": "Structural work needs a builder.", "steps": []})
    assert r["refused"] and "builder" in r["reply"]
    r = tutor.reply("how do I build a deck", ask=lambda m: (_ for _ in ()).throw(TimeoutError()))
    assert r["tutorial"] is None and r["suggestions"]
    for useless in ({"title": "x", "steps": []}, None, ["steps"]):
        r = tutor.reply("how do I build a deck", ask=lambda m, d=useless: d)
        assert r["tutorial"] is None and r["suggestions"]


def test_chat_endpoint(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("SHOWME_LLM_URL", raising=False)
    c = TestClient(app)
    assert c.get("/chat").status_code == 200
    items = c.get("/api/tutorials").json()
    assert any(i["live"] == "chai" for i in items)
    r = c.post("/api/chat", json={"message": "my tap is dripping"}).json()
    assert r["tutorial"]["kind"] == "repair" and len(r["tutorial"]["steps"]) == 13
    r = c.post("/api/chat", json={"message": "how do I knit a scarf"}).json()      # no model on this server
    assert r["tutorial"] is None and "no language model" in r["reply"] and r["suggestions"]
