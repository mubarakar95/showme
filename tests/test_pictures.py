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


# ---------------------------------------------------------------- the ten new questions of 26 December 2026

@pytest.mark.parametrize("says, key", [("orchid", "orchid"), ("fruit", "fruit"), ("humidifier", "humidifier"), ("air purifier", "air_purifier"), ("ice", "ice_cubes"), ("ice cream", "ice_cream"), ("ice cube tray", "ice_maker"),
                                       ("broom handle", "stick"), ("broom", "broom"), ("phone", "phone"), ("trainers", "shoe"), ("noodles", "noodles"), ("glass jar", "glass_jar"), ("charging lead", "cable")])
def test_what_was_missing_has_its_own_picture(says, key):
    assert things.find(says) == key


def test_the_vacuum_stays_on_its_wheels_while_its_hose_is_held_upright():
    n = "fix-a-clogged-vacuum-cleaner-hose"
    s = step(n, "vertically")
    assert s["at"] == "hose" and not s.get("after") and not s.get("words")
    assert step(n, "insert the broom handle")["uses"] == ["broom_handle"] and step(n, "insert the broom handle")["at"] == "hose"


def test_a_bin_bag_comes_out_of_the_bin_and_the_new_one_goes_in():
    n = "how-do-i-change-a-bin-bag"
    assert [o["id"] for o in drawn(n)["objects"]] == ["bin"] and not [s for s in drawn(n)["steps"] if s.get("words")]
    assert step(n, "pull it straight up")["at"] == "bag" and step(n, "lower the new bag")["at"] == "new_bag"
    out = thing(n, "bin")["looks"][step(n, "pull it straight up")["after"]["bin.look"]]
    assert all(m["lift"] > 34 for m in out["move"])                # over the rim, not through the side
    assert any(i.startswith("rubbish") for m in out["move"] for i in m["ids"])


def test_a_screen_protector_lies_on_the_phone():
    n = "how-do-i-replace-a-phone-screen-protector"
    assert {"screen", "protector"} <= kinds_of(thing(n, "phone")) and not [o for o in drawn(n)["objects"] if "protector" in o["id"]]
    assert step(n, "lift the corner")["at"] == "protector" and step(n, "align the new protector")["at"] == "new_protector" and step(n, "press firmly")["at"] == "new_protector"
    look = thing(n, "phone")["looks"][step(n, "dab")["after"]["phone.look"]]
    assert look["gone"] and all(i.startswith("dust") for i in look["gone"])                 # picked up, not strewn on


def test_an_orchid_stands_in_its_pot_and_its_food_is_poured():
    n = "how-do-i-water-and-feed-an-orchid"
    o = thing(n, "orchid")
    assert {"leaves", "flowers", "roots"} <= kinds_of(o) and "pot" not in kinds_of(o) and o["on"].startswith("planter")
    assert not step(n, "pour the fertilizer").get("words")


def test_noodles_go_into_a_bowl_that_the_plan_forgot():
    n = "make-instant-noodles"
    assert step(n, "place the noodles")["target"] == step(n, "boiling water")["target"] == "bowl" and kinds_of(thing(n, "noodles")) == {"noodles"}


def test_new_laces_go_in_row_by_row_and_end_in_a_bow():
    n = "put-new-laces-in-my-trainers"
    assert [s.get("at") for s in drawn(n)["steps"]][:5] == ["laces", "first_lace", "new_laces", "new_laces", "bow"]
    assert all(step(n, w)["after"] for w in ("pull the old", "insert one end", "criss-cross", "bow"))


def test_shoes_that_are_only_cleaned_keep_their_laces():
    assert "bow" not in kinds_of(next(o for o in drawn("clean-white-sneakers")["objects"] if "sneaker" in o["id"]))


def test_fruit_is_fruit_and_not_a_tomato():
    assert "fruit" in kinds_of(thing("make-a-smoothie-in-a-blender", "fruit"))


def test_the_tank_comes_off_the_humidifier():
    n = "how-do-i-clean-a-humidifier"
    assert step(n, "remove the water tank")["at"] == step(n, "place the water tank")["at"] == "water_tank" and step(n, "wipe the base")["at"] == "base"


def test_what_is_put_in_a_glass_jar_is_seen_in_it():
    n = "make-overnight-oats-in-a-jar"
    assert {"jar", "lid"} <= kinds_of(thing(n, "glass_jar")) and not [o for o in drawn(n)["objects"] if "lid" in o["id"]]
    assert step(n, "twist the lid anticlockwise")["at"] == "lid" and step(n, "pour the milk")["target"] == "glass_jar"


def test_pencil_lead_is_no_charging_lead():
    n = "how-do-i-put-a-new-lead-in-a-mechanical-pencil"
    assert kinds_of(thing(n, "new_lead")) == {"tube", "leads"} and not step(n, "shake a few").get("words")


def test_an_orchid_leaves_its_old_pot_and_goes_into_a_plant_pot():
    n = "how-do-i-repot-an-orchid"
    assert thing(n, "new_pot")["shape"] == "planter" and step(n, "pull the orchid")["at"] == "pot" and step(n, "pick away")["at"] == "medium"
    assert step(n, "place the orchid")["target"] == step(n, "pour the new medium")["target"] == "new_pot" and not step(n, "pour the new medium").get("words")


def test_the_lid_of_the_bowl_is_not_the_lid_of_the_kettle():
    """The same question, planned another way: no noodles on the list, and a lid."""
    n = "make-instant-noodles-2"
    assert step(n, "out of the packet")["uses"] == ["noodles"] and kinds_of(thing(n, "noodles")) == {"noodles"}
    on, off = step(n, "place the lid"), step(n, "remove the lid")
    assert (on["uses"], on["target"]) == (["bowl_lid"], "bowl") and off["target"] == "bowl_lid" and "knob" in kinds_of(thing(n, "bowl_lid"))
