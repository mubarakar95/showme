"""What the pictures of real answers show. Each of these was wrong once: the answer is one the language model gave (evals/answers/),
drawn by today's code."""
import json
from functools import cache

import pytest
from showme import planner, ready, things


@cache
def drawn(name):
    return ready.replay(ready.answers()[name])["tutorial"]


def step(name, words):
    return next(s for s in drawn(name)["steps"] if words.lower() in s["say"].lower())


def thing(name, oid):
    return next(o for o in drawn(name)["objects"] if o["id"] == oid)


def kinds_of(o):
    return {p["of"] for p in o["build"]}


@pytest.mark.parametrize("says, key", [("onion", "onion"), ("tea bag", "tea_bag"), ("bar of soap", "soap_bar"), ("candle", "candle"), ("pillowcase", "pillowcase"), ("whetstone", "whetstone"),
                                       ("sharpening stone", "whetstone"), ("spirit level", "spirit_level"), ("lemon", "lemon"), ("avocado", "avocado"), ("duvet cover", "duvet_cover")])
def test_everyday_things_are_what_they_are_called(says, key):
    assert things.find(says) == key


def test_an_onion_is_peeled_then_halved_then_sliced():
    o = next(o for o in drawn("cut-an-onion")["objects"] if "onion" in o["id"])
    looks = [{p.get("of") for p in v["change"]} for v in o["looks"].values() if v.get("change")]
    assert {"flesh", "skin"} <= kinds_of(o) and any("pieces" in x for x in looks)


def test_a_present_is_one_thing_that_gets_wrapped():
    t = drawn("wrap-a-gift-box")
    folds = [s for s in t["steps"] if "fold" in s["say"].lower()]
    assert len([o for o in t["objects"] if "box" in o["id"]]) == 1 and folds and all(s.get("after") for s in folds)
    assert not [s for s in t["steps"] if s.get("words")]


def test_the_duvet_ends_up_inside_its_cover():
    s = step("change-a-duvet-cover", "insert the duvet")
    assert s["uses"] == ["duvet"] and s["target"] == "new_cover" and s["at"] == "opening"
    assert step("change-a-duvet-cover", "pull the new cover over")["after"] == {"duvet": "hidden"}
    assert {o["id"] for o in drawn("change-a-duvet-cover")["objects"]} >= {"old_cover", "new_cover", "duvet"}


def test_a_bowl_goes_inside_the_microwave_not_on_top():
    assert step("clean-the-microwave-with-lemon", "bowl inside the microwave")["at"] == "inside"


def test_the_trap_is_what_comes_off_a_blocked_sink():
    n = "unclog-the-bathroom-sink"
    assert step(n, "remove it from the pipes")["at"] == "trap" and step(n, "anticlockwise")["at"] != step(n, "cover the sink drain").get("at")


def test_a_splinter_is_in_a_hand():
    assert {"splinter", "palm"} <= kinds_of(thing("remove-a-splinter", "skin")) and step("remove-a-splinter", "pull the splinter")["after"]


def test_eggs_are_scooped_out_of_the_pan():
    s = step("make-scrambled-eggs", "onto the plate")
    assert s["action"] == "scoop" and len(s["uses"]) == 2 and "pan" in s["uses"][1] and "plate" in s["target"]


def test_a_tv_is_not_on_the_wall_until_it_is_lifted_there():
    s = step("mount-a-tv-on-the-wall", "lift the tv")
    assert s["at"] == "tv" and s["after"] and thing("mount-a-tv-on-the-wall", "level")["build"][0]["size"][0] < 40


def test_what_is_fixed_to_the_wall_is_not_put_in_a_bag():
    s = step("how-to-unclog-a-shower-head", "inside the plastic bag")
    assert s["uses"] == ["plastic_bag"] and s["target"] == "shower_head"


def test_buttons_are_on_the_machine_not_in_the_water():
    assert step("how-do-i-use-a-sous-vide-machine-2", "set the temperature")["target"] == "stick"


def test_an_iron_is_held_by_its_handle_and_moved():
    s = step("iron-a-shirt", "button band")
    assert s["action"] == "wipe" and s["uses"] == ["iron"] and thing("iron-a-shirt", "iron")["tool"]["hold"] == "power"


def test_a_thing_only_the_sentence_names_is_in_the_picture():
    """The model put the case and the ironing board in a step, but not in its list of things."""
    assert any("iron" in o["id"] and "board" in o["id"] for o in drawn("iron-a-shirt")["objects"])
    p = {"title": "T", "kind": "other", "intro": "i", "scene": "table", "safety": [], "objects": [{"name": "sunglasses", "shape": "custom", "color": ""}],
         "steps": [{"say": "Place the sunglasses in the protective case.", "action": "place", "uses": [], "target": "sunglasses"}]}
    t = planner.tidy(json.loads(json.dumps(p)), "store my sunglasses")
    assert any("case" in o["name"] for o in t["objects"])
