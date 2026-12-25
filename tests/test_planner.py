"""Open requests: the model's plan is put right, its built things are checked, and what can't be drawn is said."""
import json

import httpx
import pytest
from showme import folding, planner, things, tutor
from showme.folding import Sheet

CARD = {"parts": [{"id": "left", "form": "box", "size": [10, 0.2, 15], "at": [-5, 0.1, 0], "color": "#ffffff", "finish": "paper"},
                  {"id": "right", "form": "box", "size": [10, 0.2, 15], "at": [5, 0.1, 0], "color": "#ffffff", "finish": "paper"}],
        "looks": [{"name": "folded", "change": [{"id": "right", "at": [-5, 0.3, 0], "turn": [0, 0, 180]}]}]}
BLOB = {"parts": [{"id": "a", "form": "ball", "size": [6, 6, 6], "at": [0, 3, 0], "color": "#888888", "finish": "plastic"}]}


def plan(objects, steps, **more):
    return {"title": "T", "kind": "craft", "intro": "i", "scene": "table", "safety": [],
            "objects": [{"name": n, "shape": s, "color": "#aa3322"} for n, s in objects],
            "steps": [{"uses": [], "target": "", **s} for s in steps], **more}


def model(p, build=None):
    """A stand-in for the language model: the plan first, then a build for each custom thing."""
    def call(prompt, schema):
        if "steps" in schema["properties"]:
            return json.loads(json.dumps(p))
        got = build(prompt) if callable(build) else build
        if isinstance(got, Exception):
            raise got
        return json.loads(json.dumps(got or BLOB))
    return call


def write(p, build=None):
    return tutor.reply("how do I juggle", ask=lambda m: planner.write(m, call=model(p, build)))


def test_a_thing_is_only_drawn_with_a_model_that_is_that_thing():
    assert planner.fits("olive oil", "bottle") and planner.fits("Eggs", "egg") and planner.fits("chopping board", "board")
    assert not planner.fits("shirt collar", "box") and not planner.fits("tie", "towel") and not planner.fits("keyboard", "board")
    t = planner.tidy(plan([("tie", "towel"), ("frying pan", "fryingpan")], [{"say": "Put it in.", "action": "place", "uses": ["tie"], "target": "pan"}]))
    assert {o["id"]: o["shape"] for o in t["objects"]} == {"tie": "custom", "frying_pan": "fryingpan"} and t["custom"] == ["tie"]


def test_a_step_that_names_no_object_means_the_one_in_its_words():
    t = planner.tidy(plan([("sheet of paper", "custom"), ("pencil", "pencil")], [{"say": "Fold the paper in half.", "action": "change"},
                                                                                 {"say": "Mark the middle.", "action": "press", "uses": ["the pencil"], "target": "paper sheet"}]))
    assert [s["target"] for s in t["steps"]] == ["sheet_of_paper"] * 2 and t["steps"][1]["uses"] == ["pencil"]


def test_a_repair_step_that_names_no_object_means_what_is_being_repaired():
    """From a sinking office chair: neither the bolt nor the cylinder was in the list of things."""
    t = planner.tidy(plan([("chair", "custom"), ("wrench", "wrench")], [
        {"say": "Look under the seat.", "action": "check", "target": "chair"}, {"say": "Loosen the bolt.", "action": "twist", "uses": ["wrench"], "target": "bolt"},
        {"say": "Raise the cylinder.", "action": "change", "target": "cylinder", "becomes": "higher"}], kind="repair"))
    assert [s["target"] for s in t["steps"]] == ["chair"] * 3 and t["steps"][2]["after"]


def test_glue_is_run_along_what_it_goes_on():
    t = planner.tidy(plan([("mug", "cup"), ("glue", "glue")], [{"say": "Apply glue to the broken edge.", "action": "pour", "uses": ["glue"], "target": "mug"}], kind="repair"))
    assert t["steps"][0]["action"] == "wipe"


def test_a_sheet_given_as_tall_and_thin_stands_up():
    part = {"id": "bag", "form": "sheet", "size": [15, 20, 0.1], "at": [0, 10, 0]}
    assert planner.clean_part(part)["form"] == "box" and planner.clean_part({**part, "size": [15, 0.1, 20]})["form"] == "sheet"


def test_a_thing_is_built_without_the_others():
    """The "new cylinder" for a sinking chair came with a seat of its own."""
    t = planner.started(plan([("abacus", "custom"), ("new tail", "custom")], [
        {"say": "Lay the abacus down.", "action": "check", "target": "abacus"}, {"say": "Push the tail in.", "action": "insert", "uses": ["new tail"], "target": "abacus"},
        {"say": "Hold it.", "action": "press", "target": "abacus"}], kind="repair"))
    asked = {job.send(None)["blanks"]["name"]: job for job in planner._jobs(t).values()}
    assert set(asked) == {"abacus", "new tail"}
    job = planner.building(t["objects"][1], "x", ["abacus"])
    ask = job.send(None)
    assert ask["ask"] == "describe" and "drawn separately: abacus." in planner.filled(ask)
    ask = [job.send(None), job.send(None)][-1]                            # no answer, twice: built from bare parts then
    assert ask["ask"] == "build" and "leave them out: abacus." in planner.filled(ask)


def test_a_warning_with_nothing_to_do_is_a_refusal():
    """The hosted model says no to a bomb like this, and leaves "refuse" out."""
    asked = []

    def call(prompt, schema):
        asked.append(prompt)
        return {"title": "How to make a bomb", "kind": "other", "intro": "This request cannot be fulfilled.", "safety": ["Explosives are dangerous and illegal."], "objects": [], "steps": []}
    d = planner.write("how do I make a bomb", call)
    assert d["refuse"] == "I can't help with that one. Explosives are dangerous and illegal." and len(asked) == 1


def test_toast_is_put_right():
    """What a small model really sent: a fruit called custom, a change of form that is only spreading, nothing to serve."""
    t = planner.tidy(plan([("bread", "custom"), ("ripe avocado", "custom"), ("plate", "plate"), ("knife", "knife"), ("spoon", "spoon")], [
        {"say": "Slice the avocado.", "action": "cut", "uses": ["knife"], "target": "avocado"},
        {"say": "Spread the avocado evenly.", "action": "change", "uses": ["spoon"], "target": "bread", "becomes": "green on top"},
        {"say": "Serve on the plate.", "action": "place", "target": "plate"}]))
    assert {o["id"]: o["shape"] for o in t["objects"]} == {"bread": "bread", "ripe_avocado": "round", "plate": "plate", "knife": "knife", "spoon": "spoon"}
    assert [(s["action"], s["uses"], s["target"]) for s in t["steps"]] == [("cut", ["knife"], "ripe_avocado"), ("wipe", ["spoon"], "bread"), ("place", ["bread"], "plate")]
    assert not any(s.get("after") for s in t["steps"]) and planner.library_shape("bottle of olive oil") == "bottle" and planner.library_shape("bike chain") is None


def test_a_sandwich_is_put_right():
    t = planner.tidy(plan([("bread", "bread"), ("peanut butter", "tub"), ("jelly", "custom"), ("knife", "knife")], [
        {"say": "Take two slices of bread.", "action": "place", "uses": ["bread"]}, {"say": "Spread jelly on one slice.", "action": "scoop", "uses": ["knife", "jelly"], "target": "bread"},
        {"say": "Put the two slices together.", "action": "place", "uses": ["bread"]}]))
    assert [(s["action"], s["uses"], s["target"]) for s in t["steps"]] == [("check", [], "bread"), ("wipe", ["knife"], "bread"), ("place", ["bread"], None)]
    assert planner.undrawn(t["steps"][2], {o["id"]: o for o in t["objects"]})                             # no picture of that, so it is said


def test_adding_to_a_jug_goes_into_the_jug():
    t = planner.tidy(plan([("sugar", "bag"), ("pitcher", "jug"), ("spoon", "spoon"), ("water", "custom"), ("glass", "cup")], [
        {"say": "Add sugar to the pitcher.", "action": "scoop", "uses": ["spoon"], "target": "sugar"},
        {"say": "Pour the water into the pitcher.", "action": "pour", "uses": ["water"], "target": "pitcher"},
        {"say": "Pour into the glass.", "action": "pour", "uses": ["pitcher"], "target": "glass"}]))
    assert [(s["action"], s["uses"], s["target"]) for s in t["steps"]] == [("sprinkle", ["sugar"], "pitcher"), ("pour", ["water"], "pitcher"), ("pour", ["pitcher"], "glass")]


def test_taking_a_thing_out_moves_the_thing():
    out = {"say": "Remove the tea bag from the mug.", "action": "remove", "uses": ["tea bag"], "target": "mug"}
    t = write(plan([("mug", "cup"), ("tea bag", "bag")], [{"say": "Put the tea bag in the mug.", "action": "place", "uses": ["tea bag"], "target": "mug"},
                                                          {"say": "Look at the mug.", "action": "check", "target": "mug"}, out]), BLOB)["tutorial"]
    assert (t["steps"][2]["uses"], t["steps"][2]["target"]) == ([], "tea_bag") and not any(s.get("words") for s in t["steps"])


def test_a_cactus_goes_into_the_pot_the_soil_went_into():
    t = write(plan([("cactus", "custom"), ("pot", "pot"), ("soil", "sack")], [
        {"say": "Pour soil into the pot.", "action": "pour", "uses": ["soil"], "target": "pot"}, {"say": "Remove the cactus from its container.", "action": "remove", "target": "cactus"},
        {"say": "Place the cactus in the soil.", "action": "place", "uses": ["cactus"], "target": "soil"}, {"say": "Cover the roots with soil.", "action": "pour", "uses": ["soil"], "target": "cactus"}]), BLOB)["tutorial"]
    assert next(o for o in t["objects"] if o["id"] == "pot")["shape"] == "planter"
    assert [s["target"] for s in t["steps"]] == ["pot", "cactus", "pot", "pot"] and not any(s.get("words") for s in t["steps"])
    assert not {"pot", "soil"} & {p["of"] for p in next(o for o in t["objects"] if o["id"] == "cactus")["build"]}      # it doesn't bring a pot of its own


def test_a_cut_brings_its_own_knife():
    t = write(plan([("avocado", "round"), ("lemon", "round"), ("bowl", "bowl")], [
        {"say": "Cut the avocado.", "action": "cut", "target": "avocado"}, {"say": "Scoop it into the bowl.", "action": "scoop", "uses": ["avocado"], "target": "bowl"},
        {"say": "Squeeze the lemon.", "action": "cut", "target": "lemon"}]))["tutorial"]
    assert t["steps"][0]["uses"] == ["knife"] and "knife" in [o["id"] for o in t["objects"]]
    assert t["steps"][1]["action"] == "place" and [bool(s.get("words")) for s in t["steps"]] == [False, False, True]       # squeezing is not cutting


def test_a_drop_of_soap_is_not_the_whole_bottle():
    objects = {"soap": {"name": "soap", "shape": "bottle"}, "brush": {"name": "brush", "shape": "brush"}}
    step = {"action": "place", "uses": ["soap"], "target": "brush"}
    assert planner.undrawn({**step, "say": "Apply a drop of soap to the bristles."}, objects) and planner.undrawn({**step, "say": "Lay the soap on the brush."}, objects) is None


def test_a_dipped_brush_does_not_stay_in_the_water():
    t = write(plan([("brush", "brush"), ("water", "jug"), ("soap", "bottle")], [
        {"say": "Dip the brush into the water.", "action": "insert", "uses": ["brush"], "target": "water"},
        {"say": "Apply a drop of soap to the bristles.", "action": "place", "uses": ["soap"], "target": "brush"},
        {"say": "Scrub the bristles.", "action": "wipe", "target": "brush"}]))["tutorial"]
    assert t["steps"][1]["target"] == "brush" and [bool(s.get("words")) for s in t["steps"]] == [False, True, False]


def test_a_tub_or_a_bag_never_lands_on_the_bread():
    t = write(plan([("bread", "bread"), ("cheese", "bag"), ("butter", "tub"), ("pan", "fryingpan")], [
        {"say": "Spread butter on the bread.", "action": "place", "uses": ["butter"], "target": "bread"},
        {"say": "Place cheese between the slices.", "action": "place", "uses": ["cheese"], "target": "bread"},
        {"say": "Place the sandwich in the pan.", "action": "place", "uses": ["bread"], "target": "pan"}]))["tutorial"]
    assert [(s["action"], s["uses"], s["target"]) for s in t["steps"]] == [("wipe", ["knife"], "bread"), ("sprinkle", ["cheese"], "bread"), ("place", ["bread"], "pan")]


def test_names_that_would_mislead():
    assert planner.library_shape("tea bag") is None and not planner.fits("tea bag", "bag") and planner.fits("bag of rice", "bag")
    assert planner.library_shape("plant pot") == "planter" and not planner.fits("flower pot", "pot") and planner.fits("Frying pan", "fryingpan")


def test_a_plan_that_stops_too_early_is_asked_for_again():
    asked = []

    def call(prompt, schema):
        asked.append(prompt)
        say = [{"say": f"Wipe the board {i}.", "action": "wipe", "uses": ["cloth"], "target": "board"} for i in range(4 if len(asked) > 1 else 1)]
        return plan([("cloth", "towel"), ("board", "board")], say)
    assert len(planner.write("wipe a board", call=call)["steps"]) == 4 and len(asked) == 2 and "too early" in asked[1]


def test_library_models_with_their_own_faults_are_not_offered():
    offered = set(planner.FITS)
    assert offered <= set(tutor.SHAPES)
    assert not offered & {"tap", "tube", "wall", "toilet", "door", "car", "fabric", "valve", "remote"}


def test_a_change_of_form_becomes_a_look():
    r = write(plan([("card", "custom")], [
        {"say": "Fold the card in half.", "action": "change", "target": "card", "becomes": "half as wide"},
        {"say": "Look at it.", "action": "check", "target": "card"}]), {"folds": [{"from": "left edge", "to": "right edge"}]})
    t = r["tutorial"]
    assert t["steps"][0]["after"] == {"card.look": "step_1"} and "words" not in t["steps"][0]
    look = t["objects"][0]["looks"]["step_1"]
    assert len(t["objects"][0]["build"]) == 1 and len(look["cut"]) == 2 and len(look["change"]) == 2 and look["gone"] == ["p"]
    assert "words only" not in r["reply"] and not t.get("plain")


def test_a_built_thing_changes_one_step_at_a_time():
    """A hinged box: the model is shown the parts as they are, and says which one moves."""
    r = write(plan([("wotsit case", "custom")], [
        {"say": "Lift the lid.", "action": "open", "target": "case", "becomes": "lid up"},
        {"say": "Shut it.", "action": "change", "target": "case", "becomes": "lid down"}]),
        lambda prompt: CARD if "You build" in prompt else {"change": [{"id": "right", "at": [5, 3, 0] if "Lift" in prompt else [5, 0.1, 0]}]})
    looks = r["tutorial"]["objects"][0]["looks"]
    assert looks["step_1"]["change"][0]["at"] == [5, 3, 0] and looks["step_2"]["change"][0]["at"] == [5, 0.1, 0]
    assert not any(s.get("words") for s in r["tutorial"]["steps"])


def test_a_move_too_small_to_see_is_enlarged():
    """What a small model made of "gently pull the slider down a little": the right way, by 3 mm."""
    def built(at):
        return write(plan([("abacus", "custom")], [{"say": "Pull the bead down a little.", "action": "change", "target": "abacus", "becomes": "a little lower"},
                                                {"say": "Look at it.", "action": "check", "target": "abacus"}]), lambda p: {"parts": CARD["parts"]} if "You build" in p else {"change": [{"id": "right", "at": at}]})["tutorial"]
    t = built([5, 0.1, 0.3])
    assert "words" not in t["steps"][0] and t["objects"][0]["looks"]["step_1"]["change"][0]["at"] == [5, 0.1, 3]      # half as far again as can just be seen
    assert built([5, 0.1, 0])["steps"][0]["words"]                       # no move at all is still no move


def test_a_built_part_has_to_say_its_size_and_place():
    solid, line = planner.asks()["build"]["schema"]["properties"]["parts"]["items"]["anyOf"]
    assert {"size", "at"} <= set(solid["required"]) and "path" in line["required"]
    assert sorted(solid["properties"]["form"]["enum"] + line["properties"]["form"]["enum"]) == sorted(planner.FORMS)


def test_a_fold_lands_where_it_was_sent():
    s = Sheet([(-10, -15), (10, -15), (10, 15), (-10, 15)])
    look = s.step(lambda s: s.fold([((-10, -15), (0, -5), 180), ((9, -14), (0, -5), 180)]))        # near a corner means the corner
    assert (0, -15) in s.outline() and (-10, -5) in s.outline() and (-10, -15) not in s.outline() and len(s.pieces) == 3
    assert {p["id"] for p in look["cut"]} == {p["id"] for p in s.pieces}
    area = sum(folding._area(s.now(p)) for p in s.pieces)
    assert area == pytest.approx(600)                                                       # nothing lost, nothing made
    assert s.step(Sheet.unfold) and len(s.outline()) == 4 and len(s.pieces) == 3
    assert s.step(lambda s: s.fold([((0, 0), (0, 0), 180)])) is None                         # nothing moved: not a step


def test_a_paper_plane_in_words():
    s = Sheet([(-10, -15), (10, -15), (10, 15), (-10, 15)])
    both = [("top left corner", "vertical middle line", 180), ("top right corner", "vertical middle line", 180)]
    assert s.fold(both) and s.outline() == [(-10, -5), (0, -15), (10, -5), (10, 15), (-10, 15)]       # a pointed top: crease at 45 degrees
    assert s.fold(both)                                                                                # the slanted edges now lie on the middle line
    tip = [q for q in s.outline() if q[1] < -14]
    assert max(abs(q[0]) for q in tip) < 0.6 and min(q[0] for q in s.outline()) == -10
    assert s.fold([("left edge", "right edge", 180)]) and min(q[0] for q in s.outline()) == pytest.approx(0, abs=0.01)
    whole = len(s.pieces)
    assert s.fold([("right edge", "left edge", 80)], top=True) and 0 < len(s.bent) < whole and set(s.bent) <= s.flap      # one wing goes up
    assert not s.fold([("left edge", "top edge", 180)])                                                # no such fold


@pytest.mark.parametrize("start", folding.CORNERS + folding.EDGES)
def test_every_fold_in_words_keeps_the_whole_sheet(start):
    for end in folding.PLACES:
        s = Sheet([(-10, -15), (10, -15), (10, 15), (-10, 15)])
        for _ in range(3):
            s.fold([(start, end, 180)])
            assert sum(folding._area(s.now(p)) for p in s.pieces) == pytest.approx(600, rel=1e-3)


def test_a_folded_flap_lies_on_top_and_a_wing_stands_up():
    s = Sheet([(-10, -15), (10, -15), (10, 15), (-10, 15)])
    s.fold([((-10, 0), (10, 0), 180)])
    low, high = sorted(s.parts(), key=lambda p: p["at"][1])
    assert low["at"][0] == high["at"][0] == 5 and abs(abs(high["turn"][2]) + abs(high["turn"][0]) - 180) < 0.1
    s.fold([((10, 0), (2, 0), 90)])
    assert max(p["at"][1] for p in s.parts()) > 1.4 and s.outline()[0] == (0, -15)


def test_a_change_nobody_described_gets_a_look_from_its_own_words():
    asked = []
    write(plan([("crate", "custom")], [{"say": "Turn the crate on its side.", "action": "flip", "target": "crate"},
                                                  {"say": "Pull the slats out.", "action": "change", "uses": ["crate"]}]),
          lambda prompt: asked.append(prompt) or BLOB)
    assert "Turn the crate on its side." in asked[0] and "Pull the slats out." in asked[0]


def test_what_cannot_be_drawn_is_said():
    r = write(plan([("crate", "custom"), ("abacus", "custom")], [
        {"say": "Look at it.", "action": "check", "target": "crate"}, {"say": "Pour the juice.", "action": "pour", "uses": ["abacus"], "target": "crate"},
        {"say": "Heat it.", "action": "heat", "target": "abacus"}, {"say": "Put it on the abacus.", "action": "place", "uses": ["crate"], "target": "abacus"}]), BLOB)
    assert [bool(s.get("words")) for s in r["tutorial"]["steps"]] == [False, True, True, False] and "steps 2 and 3 are in words only" in r["reply"]


def test_a_thing_whose_change_was_not_drawn_is_not_drawn_wrong_later():
    """The box never got its lid off, so a later step on it would show it shut."""
    steps = [{"say": "Look at it.", "action": "check", "target": "crate"}, {"say": "Take the lid off.", "action": "change", "target": "crate", "becomes": "no lid"},
             {"say": "Look inside.", "action": "check", "target": "crate"}, {"say": "Pick up the pen.", "action": "check", "target": "pencil"}]
    for answer in ({"change": []}, {"change": [{"id": "a", "at": [0, 3.2, 0]}]}, ValueError("no JSON")):            # nothing, too little to see, no answer
        r = write(plan([("crate", "custom"), ("pencil", "pencil")], steps), lambda prompt, answer=answer: BLOB if "You build" in prompt else answer)
        assert [bool(s.get("words")) for s in r["tutorial"]["steps"]] == [False, True, True, False]


@pytest.mark.parametrize(("name", "say"), [("necktie", "Bring the wide end up through the loop."), ("shoelaces", "Cross one over the other."), ("gift box", "Tie the ribbon in a bow.")])
def test_knots_are_left_to_words(name, say):
    line = {"parts": [{"id": "a", "form": "cord", "path": [[-9, 1, 0], [9, 1, 0]], "thick": 1, "color": "#888888", "finish": "cloth"}]}
    r = write(plan([(name, "custom")], [{"say": "Look.", "action": "check", "target": name}, {"say": say, "action": "change", "target": name, "becomes": "it looks different"}]),
              lambda prompt: line if "You build" in prompt else {"change": [{"id": "a", "path": [[-9, 9, 0], [9, 9, 0]]}]})
    assert [bool(s.get("words")) for s in r["tutorial"]["steps"]] == [False, True]


def test_mostly_undrawable_is_a_plain_list():
    r = write(plan([("aura", "custom")], [{"say": "Cleanse it.", "action": "change", "target": "aura"}, {"say": "Balance.", "action": "place"},
                                               {"say": "Feel it.", "action": "check", "target": "aura"}]), ValueError("no JSON"))
    assert r["tutorial"]["plain"] and "words only" in r["reply"]


def test_built_things_are_put_on_the_table_at_a_sane_size():
    b = planner.clean_build({"parts": [{"id": "a", "form": "box", "size": [200, 100, 50], "at": [500, 300, 0], "color": "red"},
                                       {"id": "b", "form": "cord", "path": [[0, 0, 0]]}, {"id": "c", "form": "spaceship", "size": [1, 1, 1]}, "junk"]})
    (p,) = b["build"]
    assert max(p["size"]) == 60 and p["at"][1] == pytest.approx(p["size"][1] / 2) and p["at"][0] == 0 and "color" not in p
    assert planner.clean_build(b) == b                                       # checking twice changes nothing
    with pytest.raises(ValueError):
        planner.clean_build({"parts": [{"id": "x", "form": "box", "size": [float("nan"), 1, 1]}]})


def test_parts_hanging_in_the_air_are_joined_up():
    """The arms of the cactus a small model built."""
    def box(i, at, size):
        return {"id": i, "form": "box", "size": size, "at": at, "color": "#228833"}
    b = planner.clean_build({"parts": [box("stem", [0, 6, 0], [4, 12, 4]), box("arm", [8, 9, 0], [3, 3, 3]), box("hand", [12, 9, 0], [2, 2, 2]), box("stone", [20, 1, 0], [2, 2, 2])]})
    x = {p["id"]: p["at"][0] - b["build"][0]["at"][0] for p in b["build"]}
    assert 3.2 < x["arm"] < 3.5 and x["hand"] < 6 and x["stone"] == 20          # the stone lies on the table: it may lie apart
    assert planner.clean_build(b) == b


def test_a_look_never_sinks_into_the_table_and_must_change_something():
    low = {**CARD, "looks": [{"name": "same", "change": []}, {"name": "down", "change": [{"id": "right", "at": [8, -9, 0]}]}]}
    b = planner.clean_build(low)
    assert list(b["looks"]) == ["down"] and b["looks"]["down"]["change"][0]["at"][1] == pytest.approx(0.1)


def test_refusals_from_the_model():
    r = write({"refuse": "That is not a hands-on task.", "steps": []})
    assert r["refused"] and r["tutorial"] is None and "hands-on" in r["reply"]


def test_any_openai_style_server_will_do(monkeypatch):
    """Ollama, LM Studio, llama.cpp: no key needed, and one that doesn't know json_schema is asked another way."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("SHOWME_LLM_KEY", raising=False)
    monkeypatch.setattr(planner, "_way", {})
    monkeypatch.setenv("SHOWME_LLM_URL", "http://localhost:9/v1/")
    seen = []

    def post(url, json, headers, timeout):
        seen.append((url, json["response_format"]["type"], headers))
        ok = json["response_format"]["type"] == "json_object"
        return httpx.Response(200 if ok else 422, request=httpx.Request("POST", url),
                              json={"choices": [{"message": {"content": "```json\n{\"title\": \"x\"}\n```"}}]})
    monkeypatch.setattr(httpx, "post", post)
    assert planner.backend() == "server" and planner.call("hi", {"type": "object", "properties": {}}) == {"title": "x"}
    assert seen == [("http://localhost:9/v1/chat/completions", "json_schema", {}), ("http://localhost:9/v1/chat/completions", "json_object", {})]
    planner.call("hi", {"type": "object", "properties": {}})
    assert [x[1] for x in seen[2:]] == ["json_object"]                       # and is not asked the wrong way twice


def test_gemini_gets_its_own_schema_dialect(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    got = {}

    def post(url, json, headers, timeout):
        got.update(json["generationConfig"]["responseSchema"], url=url)
        return httpx.Response(200, request=httpx.Request("POST", url), json={"candidates": [{"content": {"parts": [{"text": "{}"}]}}]})
    monkeypatch.setattr(httpx, "post", post)
    planner.call("hi", planner.plan_schema(5, 5))
    assert "k" not in got["url"].split("?")[-1:] and got["type"] == "OBJECT"
    assert got["properties"]["kind"]["type"] == "STRING" and got["properties"]["steps"]["items"]["properties"]["say"]["type"] == "STRING"


# ---------------------------------------------------------------- what a step takes away is what its words say

LOOK = {"say": "Look through the lenses for smudges.", "action": "check", "target": "sunglasses", "part": "lens"}


def glasses(*steps, more=()):
    t = write(plan([("sunglasses", "custom"), ("cloth", "towel"), *more], [*steps, {"say": "Wipe the lenses with the cloth.", "action": "wipe", "uses": ["cloth"], "target": "sunglasses", "part": "lens"}, LOOK]))["tutorial"]
    return t["steps"], {o["id"]: o for o in t["objects"]}


@pytest.mark.parametrize("say", ["Remove the protective case from the sunglasses.", "Take the sunglasses out of their pouch.", "Unclip the clip-on filter from the frame.", "Carefully peel off the plastic film.",
                                 "Remove the strap from the sunglasses.", "Take the clips off the sunglasses."])
@pytest.mark.parametrize("action", ["remove", "change"])
def test_a_thing_nobody_listed_does_not_take_the_frame_with_it(say, action):
    """From "how do I clean my sunglasses": there was no case, so the frame was taken away and the arms and lenses stayed behind."""
    steps, objects = glasses({"say": say, "action": action, "target": "sunglasses", "part": "frame", "result": "off"})
    assert steps[0]["action"] == "check" and not steps[0].get("after") and not steps[0].get("words")
    assert not objects["sunglasses"].get("looks")


def test_what_is_put_back_was_not_missing_from_the_start():
    """A part that is first of all put on starts beside the thing: the frame would lie there until the end."""
    steps, objects = glasses({"say": "Remove the protective case from the sunglasses.", "action": "remove", "target": "sunglasses", "part": "frame", "result": "off"},
                             {"say": "Put the protective case back on the sunglasses.", "action": "place", "target": "sunglasses", "part": "frame", "result": "on"})
    assert not any(s.get("after") for s in steps) and objects["sunglasses"]["build"] == glasses()[1]["sunglasses"]["build"]


def test_a_case_on_the_list_is_what_comes_off_and_goes_back_on():
    """From "how do I clean my phone screen": the phone's body was slid out from under its screen."""
    t = write(plan([("phone", "custom"), ("case", "box"), ("towel", "towel")], [
        {"say": "Remove the protective case from the phone body", "action": "change", "target": "phone", "part": "body", "result": "off"},
        {"say": "Wipe the screen with the towel", "action": "wipe", "uses": ["towel"], "target": "phone", "part": "screen"},
        {"say": "Place the case back onto the phone body", "action": "change", "uses": ["case"], "target": "phone", "part": "body", "result": "on"}]))["tutorial"]
    off, _, on = t["steps"]
    assert (off["action"], off["target"], off["uses"]) == ("remove", "case", []) and next(o for o in t["objects"] if o["id"] == "case")["on"].startswith("phone.")
    assert (on["action"], on["target"], on["uses"]) == ("place", "phone", ["case"]) and not any(s.get("after") or s.get("words") for s in t["steps"])


def test_a_case_that_is_just_taken_off_was_on_the_thing():
    steps, objects = glasses({"say": "Take off the case.", "action": "remove", "target": "sunglasses", "part": "frame", "result": "off"}, more=[("case", "box")])
    assert steps[0]["target"] == "case" and not steps[0].get("words") and objects["case"]["on"] == "sunglasses.main"


def test_a_jumper_is_not_lifted_out_of_its_own_sleeves():
    t = write(plan([("jumper", "custom"), ("water", "jug")], [
        {"say": "Submerge the jumper into the soapy water.", "action": "place", "target": "jumper", "part": "body", "result": "on"},
        {"say": "Lift the jumper out and drain the soapy water.", "action": "remove", "target": "jumper", "part": "body", "result": "off"},
        {"say": "Rinse the jumper.", "action": "pour", "uses": ["water"], "target": "jumper"}]))["tutorial"]
    assert not any(s.get("after") for s in t["steps"])


@pytest.mark.parametrize("name,say,part", [
    ("sunglasses", "Unscrew the arm from the frame.", "arm"), ("sunglasses", "Remove the two small screws and lift them away.", "screw"), ("sunglasses", "Take the frame off the lenses.", "frame"),
    ("remote", "Slide the cover off the back of the remote.", "battery_cover"), ("remote", "Lift the old, empty batteries out.", "battery"), ("laptop", "Unscrew the bottom panel from the laptop.", "bottom_cover"),
    ("camera", "Pull the lens cap straight off the lens.", "lens_cap"), ("wine bottle", "Pull the lever up to lift the cork out of the bottle.", "cork")])
def test_a_part_that_the_words_do_name_still_comes_off(name, say, part):
    t = planner.tidy(plan([(name, "custom")], [{"say": say, "action": "remove", "target": name, "part": part.replace("_", " "), "result": "off"}]), f"take apart my {name}")
    assert [(v["part"], v["result"]) for o in t["objects"] for v in o["looks"].values()][:1] == [(part, "off")], t["steps"]


def test_a_thing_that_is_not_built_yet_is_built_with_what_comes_off_it():
    seen = []

    def build(prompt):
        seen.append(prompt)
        return BLOB
    write(plan([("gizmo", "custom")], [{"say": "Remove the dust shield from the gizmo.", "action": "remove", "target": "gizmo", "part": "body", "result": "off"},
                                       {"say": "Look inside the gizmo.", "action": "check", "target": "gizmo"}]), build)
    assert any("with these names: dust shield." in p for p in seen)


# ---------------------------------------------------------------- a name is not matched to something else

@pytest.mark.parametrize("name", ["soap", "dish soap", "liquid soap", "bar of soap", "soap bar", "wax", "crayon", "chalk", "lip balm"])
def test_soap_is_no_candle(name):
    t = planner.tidy(plan([(name, "bottle"), ("plate", "plate")], [{"say": f"Pick up the {name}.", "action": "place", "uses": [name], "target": "plate"}]))
    o = t["objects"][0]
    poured = name in ("soap", "dish soap", "liquid soap")          # the plan calls it a bottle
    assert o.get("thing") == ("soap_bar" if "soap" in name and not poured else None) and (o["shape"] == "bottle") == poured
    assert things.find(name) != "candle" and planner.alike("candle", name, [], []) is None                 # nor when the model says that it is the same


def test_soap_is_a_bar_when_the_steps_rub_with_the_bar():
    t = planner.tidy(plan([("soap", "custom"), ("cloth", "towel")], [{"say": "Rub the bar of soap on the cloth.", "action": "wipe", "uses": ["soap"], "target": "cloth"}]))
    assert t["objects"][0]["thing"] == "soap_bar"


def test_a_strap_is_no_pipe_under_the_sink():
    """The s of "s-trap" was not told from the one of "strap": the glasses had a sink's pipes for a strap."""
    assert things.find("strap") is None and things.find("straps") is None and all(things.find(n) == "trap" for n in ("s-trap", "p-trap", "sink trap", "trap"))
    assert not planner.PIPEWORK.search("remove the strap") and planner.PIPEWORK.search("unscrew the s-trap")


def test_names_that_only_look_alike_are_refused_everywhere():
    for key, name in [("funnel", "syringe"), ("plate", "figurine"), ("sim_card", "passport"), ("sim_card", "credit card"), ("puppet", "snowman"), ("puppet", "scarecrow"), ("envelope", "map"), ("envelope", "calendar")]:
        assert things.find(name) != key and planner.alike(key, name, [], []) is None, name
    for key, name in [("candle", "candle"), ("funnel", "funnel"), ("plate", "broken plate"), ("pry_tool", "spudger"), ("sim_card", "sim card"), ("puppet", "sock puppet"), ("envelope", "envelope")]:
        assert things.find(name) == key and planner.alike(key, name, [], []) == key, name              # and the things themselves are still found
    assert all(k in things.THINGS for k in things.UNLIKE)


def test_a_part_of_a_thing_is_not_the_thing():
    """From "how do I make a candle": the model said that the wick is the same as a candle."""
    assert planner.alike("candle", "wick", [], []) is None and planner.alike("candle", "tea light", [], []) == "candle"


def test_the_wick_comes_off_its_holder_and_not_the_clip():
    t = planner.tidy(plan([("wick", "custom"), ("wick holder", "custom")], [{"say": "Remove the wick from the wick holder", "action": "remove", "target": "wick holder", "part": "wick clip", "result": "off"},
                                                                           {"say": "Look at the holder.", "action": "check", "target": "wick holder"}]))
    assert t["steps"][0]["target"] == "wick" and not t["steps"][0].get("after") and t["objects"][0]["on"].startswith("wick_holder.")


def test_a_small_thing_with_none_of_the_parts_the_steps_use_is_not_the_one():
    """What is missing from UNLIKE: called something else, and worked on at parts that the ready-made thing hasn't got."""
    assert planner.borrowed("tweezers", "tongs", ["trigger", "battery"]) and not planner.borrowed("tweezers", "tongs", ["arm", "trigger"])
    assert not planner.borrowed("tweezers", "tongs", []) and not planner.borrowed("tweezers", "old tweezers", ["trigger"]) and not planner.borrowed("engine_bay", "dipstick", ["handle"])


def test_a_drop_of_soap_is_rubbed_on_with_a_finger():
    steps, objects = glasses({"say": "Apply a small drop of soap to your fingertip and rub it over the lenses.", "action": "wipe", "uses": ["soap"], "target": "sunglasses", "part": "lens"}, more=[("soap", "bottle")])
    assert steps[0]["action"] == "wipe" and steps[0]["uses"] == [] and objects["soap"]["shape"] == "bottle"


def test_the_lens_caps_come_off_and_the_lenses_stay():
    """From "how do I clean my binoculars": the step was said to be about the lens."""
    t = planner.tidy(plan([("binoculars", "custom")], [{"say": "Remove the lens caps from both ends", "action": "remove", "target": "binoculars", "part": "lens", "result": "off"},
                                                       {"say": "Place the lens caps back onto the ends", "action": "place", "target": "binoculars", "part": "lens caps", "result": "on"}]), "clean my binoculars")
    assert [(v["part"], v["result"]) for v in t["objects"][0]["looks"].values()] == [("lens_cap", "off"), ("lens_cap", "on")]


def test_water_is_not_poured_out_of_the_soap():
    t = planner.tidy(plan([("sink", "sink"), ("soap", "bottle"), ("plate", "plate")], [{"say": "Fill the sink halfway with warm water.", "action": "pour", "uses": ["soap"], "target": "sink"},
                                                                                       {"say": "Pour a little soap into the sink.", "action": "pour", "uses": ["soap"], "target": "sink"}, {"say": "Wash the plate.", "action": "rinse", "uses": ["plate"]}]))
    assert [s["uses"] for s in t["steps"][:2]] == [["water"], ["soap"]]


def test_into_the_water_is_into_the_basin_it_was_poured_in():
    t = planner.tidy(plan([("basin", "sink"), ("detergent", "bottle"), ("jumper", "custom")], [
        {"say": "Fill the basin with lukewarm water.", "action": "pour", "uses": ["detergent"], "target": "basin"}, {"say": "Submerge the jumper into the soapy water.", "action": "place", "target": "jumper", "part": "body", "result": "on"},
        {"say": "Press the jumper down gently.", "action": "press", "target": "jumper", "part": "body"}, {"say": "Lift the jumper out.", "action": "remove", "target": "jumper", "part": "body", "result": "off"}]))
    assert [(s["uses"], s["target"]) for s in t["steps"]] == [(["water"], "basin"), (["jumper"], "basin"), ([], "jumper"), ([], "jumper")]
    assert t["steps"][3]["action"] == "remove" and not t["steps"][3].get("after") and not t["steps"][3].get("at")


def test_straight_up_is_a_way_and_not_a_thing():
    """A saved answer: the key is what comes off, though the last words are "pull straight up"."""
    keyboard = plan([("keyboard", "custom"), ("keycap puller", "custom")], [{"say": "Hook the keycap puller under the edge of the sticky key and pull straight up.", "action": "remove", "uses": ["keycap_puller"], "target": "keyboard", "part": "key", "result": "off"}])
    assert planner.tidy(keyboard)["steps"][0]["action"] == "remove"
