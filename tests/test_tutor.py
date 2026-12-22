"""Chat tutorials: the library, matching a request to it, the model's answer checked, and the safety refusals."""
import json

from fastapi.testclient import TestClient

from showme import tutor
from showme.app import app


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


def test_recipe_steps_become_animated_actions():
    salad = next(t for t in tutor.library() if t["live"] == "salad")
    acts = {s["id"]: s["action"] for s in salad["steps"]}
    assert acts["rinse"] == "rinse" and acts["dry"] == "wipe" and acts["slice"] == "cut"
    assert acts["salt"] == "sprinkle" and acts["cheese"] == "sprinkle" and acts["oil"] == "pour"
    assert any(o["id"] == "seasoning" for o in salad["objects"])   # all 11 of its objects are kept


def test_requests_find_the_library_tutorial():
    for ask, title in [("my tap is dripping", "Fix a dripping tap"), ("how do I fix a flat bike tyre", "Fix a bike puncture"),
                       ("unblock my kitchen sink", "Unblock a sink with a plunger"), ("how do I make masala chai", "Masala chai (2 cups)"),
                       ("cheese sandwich please", "Cheese and tomato sandwich")]:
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
    r = tutor.reply("how do I build a deck", ask=lambda m: {"title": "x", "steps": []})
    assert r["tutorial"] is None


def test_chat_endpoint(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    c = TestClient(app)
    assert c.get("/chat").status_code == 200
    items = c.get("/api/tutorials").json()
    assert any(i["live"] == "chai" for i in items)
    r = c.post("/api/chat", json={"message": "my tap is dripping"}).json()
    assert r["tutorial"]["kind"] == "repair" and len(r["tutorial"]["steps"]) == 10
    r = c.post("/api/chat", json={"message": "how do I knit a scarf"}).json()      # no model on this server
    assert r["tutorial"] is None and "GEMINI_API_KEY" in r["reply"] and r["suggestions"]
