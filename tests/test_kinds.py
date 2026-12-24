"""Anything there is: a name finds the thing it stands for, and what has no ready-made drawing is built from a few words about it (kinds.py)."""
import json

import pytest
from showme import kinds, moves, planner, things, tutor


def plan(objects, steps, title="T", scene="table"):
    return {"title": title, "kind": "repair", "intro": "i", "scene": scene, "safety": [], "objects": [{"name": n, "shape": s, "color": ""} for n, s in objects],
            "steps": [{"uses": [], "target": "", **s} for s in steps]}


@pytest.mark.parametrize("name, key", [
    ("AC", "air_conditioner"), ("A/C", "air_conditioner"), ("aircon", "air_conditioner"), ("air conditioner", "air_conditioner"), ("split ac", "air_conditioner"), ("ac filter", "air_conditioner"),
    ("outdoor ac unit", "outdoor_unit"), ("fridge", "fridge"), ("rice cooker", "rice_cooker"), ("bathroom fan", "extractor_fan"), ("cooker hood", "exhaust_fan"), ("power adapter", "power_adapter"),
    ("lawn mower", "lawn_mower"), ("fire extinguisher", "fire_extinguisher"), ("wheelbarrow", "wheelbarrow"), ("my foot", "foot"), ("solar panel", "solar_panel"),
])
def test_a_name_finds_its_thing(name, key):
    assert things.find(name) == key


@pytest.mark.parametrize("name, key", [("cutting board", "seedling"), ("ice pack", "bag"), ("air filter", "spray_can"), ("cup holder", "mug"), ("wiper arm", "person"), ("needle eye", "eyeball"), ("table leg", "person")])
def test_a_word_in_a_name_is_not_the_thing(name, key):
    assert things.find(name) != key


@pytest.mark.parametrize("asked, key", [("clean the outdoor unit of my AC", "outdoor_unit"), ("my car AC is not cold", "dashboard"), ("my window AC leaks", "window_ac"), ("my AC is not cooling", "air_conditioner")])
def test_which_air_conditioner_is_meant(asked, key):
    t = planner.tidy(plan([("AC", "box")], [{"say": "Check the AC.", "action": "check", "target": "AC"}]), asked)
    assert t["objects"][0]["thing"] == key and t["objects"][0]["shape"] == "custom"


def test_a_chest_with_a_lid_is_nobodys_chest():
    t = planner.tidy(plan([("chest", "custom")], [{"say": "Lift the lid.", "action": "open", "target": "chest", "part": "lid", "result": "open"}]), "open a chest")
    assert "thing" not in t["objects"][0]
    t = planner.tidy(plan([("chest", "custom")], [{"say": "Push down hard on the chest.", "action": "press", "target": "chest"}]), "how do I do CPR")
    assert t["objects"][0]["thing"] == "person"


def sound(parts, joints, tool):
    ids, names = [p["id"] for p in parts], {p["of"] for p in parts}
    assert 0 < len(ids) <= planner.MAX_PIECES and len(ids) == len(set(ids))
    assert -0.05 <= moves.around(parts)[0][1] < 0.6
    lo, hi = moves.around(parts)
    assert max(b - a for a, b in zip(lo, hi, strict=True)) <= things.BIG + 1
    assert all(n in names and j.get("behind", n) in names and j.get("with", n) in names for n, j in joints.items())
    clean = [planner.clean_part(p) for p in parts]
    assert all(clean)


@pytest.mark.parametrize("kind", kinds.BODIES)
def test_every_kind_of_body_carries_parts_that_come_off(kind):
    d = {"body": kind, "size": [30, 24, 20], "color": "#4a7fb0", "finish": "plastic", "on": "table", "parts": [{"name": "cover", "type": "panel", "side": "front"}, {"name": "dial", "type": "knob", "side": "top"}]}
    parts, joints, tool = kinds.described(d, "gadget", "", ["cover", "battery"], ["cover"])
    sound(parts, joints, tool)
    if kind not in ("tool", "stick"):
        b = moves.Body(parts, joints)
        assert "cover" in b.names and b.step("cover", "off") and b.step("cover", "on")


@pytest.mark.parametrize("kind", kinds.TYPES)
@pytest.mark.parametrize("side", kinds.SIDE)
def test_every_type_of_part_on_every_side(kind, side):
    d = {"body": "box", "size": [40, 30, 25], "color": "#d7dbdd", "parts": [{"name": "thing on it", "type": kind, "side": side}]}
    parts, joints, tool = kinds.described(d, "gadget", "")
    sound(parts, joints, tool)
    assert any(p["of"] == "thing_on_it" for p in parts)


@pytest.mark.parametrize("d", [{}, {"body": "spaceship"}, {"size": [0, -4, 1e9]}, {"size": "big", "parts": "many"}, {"parts": [None, {"name": ""}, {"name": "lid", "side": "under", "at": [900, None]}]}, {"body": "box", "color": "blue", "parts": [{"name": f"button {i}"} for i in range(60)]}])
def test_nonsense_still_gives_something_sound(d):
    parts, joints, tool = kinds.described(d, "gizmo", "", ["lid", "drain hose", "left knob"], ["lid"])
    sound(parts, joints, tool)
    assert {"lid", "drain_hose", "left_knob"} <= {p["of"] for p in parts}


@pytest.mark.parametrize("name, kind", [("power button", "button"), ("power cord", "cable"), ("drain hose", "hose"), ("battery cover", "panel"), ("air vent", "grille"), ("oil cap", "cap"), ("cover screws", "screws"), ("lens", "lens"), ("zip", "zip")])
def test_what_a_part_is_goes_by_its_last_words(name, kind):
    assert kinds.type_of(name) == kind


STOVE = {"same_as": "none", "body": "box", "size": [50, 95, 50], "color": "#30353c", "finish": "metal", "on": "floor",
         "parts": [{"name": "glass door", "type": "door", "side": "front"}, {"name": "ash drawer", "type": "drawer", "side": "front", "at": [50, 14]}]}


def written(p, describe, message="m"):
    asked = []

    def call(prompt, schema):
        asked.append(prompt)
        if "steps" in schema["properties"]:
            return json.loads(json.dumps(p))
        assert "body" in schema["properties"], "only a description is asked for"
        return json.loads(json.dumps(describe))
    return planner.write(message, call), asked


def test_a_thing_nobody_drew_before_is_described_and_then_moves():
    p = plan([("egg incubator", "custom")], [{"say": "Open the glass door.", "action": "open", "target": "egg incubator", "part": "glass door", "result": "open"},
                                           {"say": "Pull out the ash drawer.", "action": "remove", "target": "egg incubator", "part": "ash drawer", "result": "off"},
                                           {"say": "Close the glass door.", "action": "change", "target": "egg incubator", "part": "glass door", "result": "closed"}])
    t, asked = written(p, STOVE)
    assert len(asked) == 2 and "ash drawer" in asked[1]
    assert not any(s.get("words") for s in t["steps"]) and [s["at"] for s in t["steps"]] == ["glass_door", "ash_drawer", "glass_door"]


def test_a_description_may_say_it_is_a_thing_we_have():
    assert planner.alike("fridge", "ice box", ["door", "shelf"], ["door"]) == "fridge"
    assert planner.alike("fridge", "ice box", ["door", "propeller", "anchor"], ["propeller"]) is None
    assert planner.alike("none", "ice box", [], []) is None


# ---------------------------------------------------------------- what a step means

def steps(objects, said, message="m"):
    return planner.tidy(plan(objects, said), message)


def test_the_hose_comes_off_again_and_the_drain_stays():
    t = steps([("ac unit", "box"), ("hose", "custom")], [{"say": "Place the vacuum hose over the drain outlet.", "action": "place", "uses": ["hose"], "target": "ac unit", "part": "outlet", "result": "on"},
                                                       {"say": "Remove the vacuum hose from the outlet.", "action": "remove", "target": "ac unit", "part": "outlet", "result": "off"}], "water is leaking from my air conditioner")
    assert [(s["action"], s["uses"], s["target"]) for s in t["steps"]] == [("place", ["hose"], "ac_unit"), ("remove", [], "hose")]


def test_a_garden_hose_is_not_the_drain_pipe():
    t = steps([("AC unit", "box"), ("garden hose", "custom")], [{"say": "Spray water from the garden hose onto the coils.", "action": "spray", "uses": ["garden hose"], "target": "AC unit", "part": "coils"}], "clean the outdoor unit of my AC")
    assert t["steps"][0]["uses"] == ["garden_hose"] and next(o for o in t["objects"] if o["id"] == "garden_hose")["thing"] == "hose_gun"


def test_the_filter_cover_is_a_cover():
    names = things.names("air_conditioner")
    assert things.match(names, "filter cover") == "front panel" and things.match(names, "air filter") == "filter"
    assert things.spoken(things.names("water_purifier") if "water_purifier" in things.THINGS else ["wall"], "Unplug the power cord from the wall outlet.") != "wall"


def test_an_old_lock_is_the_lock_of_the_door():
    t = steps([("old lock", "custom"), ("door", "custom")], [{"say": "Pull the old lock out of the door.", "action": "remove", "target": "old lock", "part": "body", "result": "off"}], "replace a door lock")
    assert [o["id"] for o in t["objects"]] == ["door"] and t["steps"][0]["at"] == "lock"


def test_gloves_go_on_the_hands():
    t = steps([("rose bush", "plant"), ("gloves", "towel")], [{"say": "Put on the gloves to protect your hands.", "action": "place", "uses": ["gloves"], "target": "rose bush", "part": "hands", "result": "on"}])
    assert (t["steps"][0]["action"], t["steps"][0]["target"]) == ("check", "gloves")


def test_until_the_tray_pops_out():
    t = steps([("phone", "custom"), ("sim tool", "screwdriver")], [{"say": "Push the sim tool into the pinhole until the tray pops out.", "action": "press", "uses": ["sim tool"], "target": "phone", "part": "pinhole", "result": "out"}])
    assert t["steps"][0]["at"] == "sim_tray"


def test_a_vacuum_bag_is_no_rucksack():
    t = steps([("vacuum", "custom"), ("old bag", "bag")], [{"say": "Pull the old bag out of the vacuum body.", "action": "remove", "target": "old bag", "part": "body", "result": "off"}], "change the vacuum cleaner bag")
    bag = next(o for o in t["objects"] if o["id"] == "old_bag")
    assert "thing" not in bag and bag["on"].startswith("vacuum.")


def test_rice_goes_into_the_pot_and_not_on_the_cooker():
    t = steps([("rice cooker", "custom"), ("measuring cup", "cup")], [{"say": "Scoop two cups of rice into the inner pot.", "action": "scoop", "uses": ["measuring cup"], "target": "rice cooker", "part": "body"}])
    assert (t["steps"][0]["action"], t["steps"][0]["at"]) == ("sprinkle", "inner_pot")


def test_a_crease_is_two_steps():
    t = steps([("paper", "custom")], [{"say": "Fold the paper in half, then unfold it to make a crease.", "action": "change", "target": "paper", "becomes": "creased"}])
    assert [s["say"] for s in t["steps"]] == ["Fold the paper in half.", "Unfold it to make a crease."]


def test_the_fire_is_out_in_the_end():
    t = steps([("fire extinguisher", "custom"), ("campfire", "custom")], [{"say": "Aim at the base of the fire.", "action": "spray", "uses": ["fire extinguisher"], "target": "campfire", "part": "flames"},
                                                                       {"say": "Sweep from side to side.", "action": "spray", "uses": ["fire extinguisher"], "target": "campfire", "part": "flames"}])
    fire = next(o for o in t["objects"] if o["id"] == "campfire")
    assert [v["result"] for v in fire["looks"].values()] == ["gone"] and "after" not in t["steps"][0] and t["steps"][1]["after"]


# ---------------------------------------------------------------- wrapping, plaiting, and mesh that stays as it is

@pytest.mark.parametrize("key, part", [("foot", "ankle"), ("foot", "foot"), ("bicycle", "handlebar")])
def test_a_bandage_goes_round_and_round(key, part):
    parts, _, _ = things.make(key)
    mine = [p for p in parts if p["of"] == part] or parts[:1]
    first, more = things.wrapping(mine, 1, 0, "#eeeeee"), things.wrapping(mine, 2, 2, "#eeeeee")
    assert len(first) == len(more) == 2 and {p["form"] for p in first} == {"tube"} and not {p["id"] for p in first} & {p["id"] for p in more}
    assert all(planner.clean_part(p) for p in first + more)


def test_a_plait_crosses_from_side_to_side():
    parts = things.make("long_hair")[0]
    loose, one, all_of_it = things.plait(parts, [], apart=True), things.plait(parts, ["right"]), things.plait(parts, ["right", "left"] * 4, tied=True)
    assert loose and one and one != loose and any(p["of"] == "hair_tie" for p in all_of_it)


def test_what_is_made_of_bars_keeps_them_level_when_it_is_moved():
    parts, joints, _ = things.make("extractor_fan")
    b = moves.Body(parts, joints)
    look = b.step("grille", "off")
    r = moves.rot(look["move"][0]["axis"], look["move"][0]["deg"])
    bars, before = next(p for p in b.now("grille") if p["form"] == "row"), next(p for p in parts if p["of"] == "grille" and p["form"] == "row")
    assert [round(x) for x in bars["up"]] == [round(x) for x in moves.app(r, before.get("up") or before["face"])] and planner.clean_part(bars)["up"] == bars["up"]
    lo, hi = moves.extent(bars)
    assert min(h - a for a, h in zip(lo, hi, strict=True)) < 2 and lo[1] > -0.5                         # a flat thing, lying or leaning, and not in the air
    bars = {**bars, "up": [0.0, 0.0, 1.0]}
    turned = moves.put(bars, moves.rot((1, 0, 0), 90), [0, 0, 0])
    assert [round(x) for x in turned["up"]] == [0, -1, 0]


def test_all_the_drawings_are_packed_for_the_browser():
    from pathlib import Path
    root = Path(planner.__file__).parent
    packed = json.loads((root.parents[1] / "tools" / "planner_files.json").read_text())
    needs = {p.name for p in root.glob("things*.py")} | {"kinds.py", "fittings.py", "moves.py", "folding.py", "planner.py"}
    assert needs <= set(packed)


# ---------------------------------------------------------------- slips seen in answers of the live model

def test_the_remote_of_an_ac_is_a_remote():
    t = steps([("remote", "custom"), ("air conditioner", "custom")], [{"say": "Slide the battery cover off.", "action": "change", "target": "remote", "part": "battery cover", "result": "off"},
                                                                    {"say": "Point the remote at the air conditioner and press a button.", "action": "press", "uses": ["remote"], "target": "air conditioner", "part": "display"}], "my AC remote is not working")
    assert {o["id"]: o["thing"] for o in t["objects"]} == {"remote": "remote", "air_conditioner": "air_conditioner"} and t["steps"][0]["at"] == "battery_cover"


def test_the_cap_comes_off_and_not_the_tube():
    t = steps([("main tube", "custom"), ("lens cap", "round"), ("eyepiece", "custom")], [{"say": "Remove the lens cap from the front of the main tube", "action": "remove", "target": "main tube", "part": "front opening", "result": "open"},
                                                                                      {"say": "Check the view through the eyepiece", "action": "check", "target": "eyepiece", "part": "lens"}], "assemble a telescope")
    assert [o["id"] for o in t["objects"]] == ["telescope"] and [s["at"] for s in t["steps"]] == ["lens_cap", "eyepiece"]


def test_the_screws_of_a_pump_come_out_before_its_base_does():
    t = steps([("pump", "pump"), ("screwdriver", "screwdriver")], [{"say": "Remove the screws from the base.", "action": "remove", "uses": ["screwdriver"], "target": "pump", "part": "screws", "result": "off"},
                                                                {"say": "Pull the base away from the main body.", "action": "change", "target": "pump", "part": "base", "result": "open"}])
    assert [(v["part"], v["result"]) for v in t["objects"][0]["looks"].values()] == [("screws", "off"), ("base", "off")]


def test_other_heaters_are_no_radiators_and_a_bee_smoker_is_no_barbecue():
    for name, asked, key in (("heater", "replace the wick in a paraffin heater", None), ("smoker", "how to clean a beehive smoker", "bee_smoker"), ("smoker", "clean my smoker", "bbq")):
        t = steps([(name, "custom")], [{"say": "Look at it.", "action": "check", "target": name}], asked)
        assert t["objects"][0].get("thing") == key


def test_a_towel_under_the_drain_pan_and_not_the_ac_on_a_jug():
    t = steps([("air conditioner", "custom"), ("towel", "towel"), ("water jug", "jug")], [{"say": "Place the towel under the drain pan to catch any residual water.", "action": "place", "uses": ["towel"], "target": "air conditioner", "part": "drain pan"}],
              "why is water dripping from my split AC")
    assert (t["steps"][0]["uses"], t["steps"][0]["target"]) == (["towel"], "air_conditioner")


def test_what_is_poured_comes_in_something():
    t = steps([("hamster cage", "box"), ("bedding", "bag"), ("lid", "plate"), ("water bottle", "bottle")], [
        {"say": "Pour the bedding into the cage.", "action": "pour", "uses": ["bedding"], "target": "hamster cage", "part": "bottom"}, {"say": "Put the lid back onto the cage.", "action": "place", "uses": ["lid"], "target": "hamster cage", "part": "top"}])
    shapes = {o["id"]: o["shape"] for o in t["objects"]}
    assert shapes["bedding"] == "bag" and t["steps"][0]["uses"] == ["bedding"] and "water_bottle" not in t["steps"][1]["uses"]
    t = steps([("stick", "custom"), ("pot", "pot")], [{"say": "Fill the pot halfway with water", "action": "pour", "uses": ["stick"], "target": "pot"},
                                                 {"say": "Take the stick off the pot rim", "action": "remove", "uses": ["stick"], "target": "pot", "part": "clip", "result": "off"}], "how do I use a sous vide machine")
    assert t["steps"][0]["uses"] == ["water"] and "after" not in t["steps"][1] and next(o for o in t["objects"] if o["id"] == "stick")["thing"] == "sous_vide"


def test_a_plan_that_is_no_json_is_asked_for_again():
    p, n = plan([("AC", "custom")], [{"say": "Open the front panel.", "action": "open", "target": "AC", "part": "front panel"}, {"say": "Slide out the filter.", "action": "remove", "target": "AC", "part": "filter"}, {"say": "Look inside.", "action": "check", "target": "AC"}]), []

    def call(prompt, schema):
        n.append(prompt)
        return json.loads('{"title": "T", "wait_s": 5000' if len(n) == 1 else json.dumps(p))
    assert len(planner.write("clean my AC", call)["steps"]) == 3 and len(n) == 2
    n.clear()
    with pytest.raises(json.JSONDecodeError):
        planner.write("clean my AC", lambda *_: json.loads("{"))


def test_the_stove_is_out_while_it_is_cleaned():
    assert "flames" not in {p["of"] for p in things.make("fireplace", "", "How to clean a pellet stove")[0]}
    assert "flames" in {p["of"] for p in things.make("fireplace", "", "Light the kindling in the stove")[0]}


def test_mesh_lies_on_the_table():
    b = moves.Body(*things.make("air_conditioner")[:2])
    b.step("filter", "off")
    assert -0.3 < min(moves.extent(p)[0][1] for p in b.now("filter") if p["form"] != "row") < 1


def test_the_remote_of_the_ac_is_opened_and_not_the_ac():
    battery = [{"say": "Open the battery cover on the back of the remote.", "action": "open", "target": "remote", "part": "battery cover", "result": "open"},
               {"say": "Remove the old battery from the remote.", "action": "remove", "target": "remote", "part": "battery", "result": "off"}]
    things_ = [("air conditioner", "box"), ("remote", "button")]
    t = steps(things_, [*battery, {"say": "Open the front panel.", "action": "open", "target": "air conditioner", "part": "front panel"}], "AC is not turning on")
    assert [(s["target"], s["at"]) for s in t["steps"]] == [("remote", "battery_cover"), ("remote", "battery"), ("air_conditioner", "front_panel")]
    t = steps(things_, [{"say": "Press the button on the remote.", "action": "press", "target": "remote", "part": "button"}], "AC is not turning on")
    assert t["steps"][0]["target"] == "air_conditioner"                     # it hangs next to it


def test_a_cork_is_pulled_and_not_pushed():
    t = steps([("wine bottle", "bottle"), ("foil", "custom"), ("corkscrew", "lever"), ("cork", "round")], [
        {"say": "Cut the foil around the neck of the bottle.", "action": "cut", "uses": ["corkscrew"], "target": "wine bottle", "part": "neck", "result": "other"},
        {"say": "Insert the screw into the center of the cork.", "action": "insert", "uses": ["corkscrew"], "target": "cork", "part": "center", "result": "in"},
        {"say": "Pull the lever upwards to lift the cork out of the bottle.", "action": "change", "uses": ["corkscrew"], "target": "cork", "part": "center", "result": "off"}], "how do I open a wine bottle")
    b = next(o for o in t["objects"] if o["id"] == "wine_bottle")
    assert b["thing"] == "wine_bottle" and [(k["part"], k["result"]) for k in b["looks"].values()] == [("foil", "off"), ("cork", "off")]
    t = steps([("wine bottle", "bottle"), ("pan", "pan")], [{"say": "Pour a splash of wine into the pan.", "action": "pour", "uses": ["wine bottle"], "target": "pan"}], "how to deglaze a pan")
    assert t["objects"][0]["shape"] == "bottle" and "thing" not in t["objects"][0]


def test_what_is_back_on_is_not_put_back_twice():
    t = steps([("skateboard", "board"), ("wrench", "wrench"), ("new wheel", "round"), ("new bearing", "round")], [
        {"say": "Place the skateboard upside down on the table.", "action": "flip", "target": "skateboard", "result": "over"},
        {"say": "Twist the nut anticlockwise until it comes off.", "action": "twist", "uses": ["wrench"], "target": "skateboard", "part": "nut", "direction": "anticlockwise"},
        {"say": "Pull the old wheel off the axle.", "action": "remove", "target": "skateboard", "part": "wheel", "result": "off"},
        {"say": "Press the new bearing into the new wheel.", "action": "press", "uses": ["new bearing"], "target": "new wheel", "part": "bearing", "result": "in"},
        {"say": "Slide the new wheel onto the axle.", "action": "insert", "uses": ["new wheel"], "target": "skateboard", "part": "wheel", "result": "on"},
        {"say": "Twist the nut clockwise until it is tight.", "action": "twist", "uses": ["wrench"], "target": "skateboard", "part": "nut", "direction": "clockwise"},
        {"say": "Flip the skateboard back over.", "action": "flip", "target": "skateboard", "result": "upright"}], "how to replace a skateboard wheel")
    looks = [(k["part"], k["result"]) for k in t["objects"][0]["looks"].values()]
    assert looks == [(None, "over"), ("nut", "off"), ("wheel", "off"), ("new_bearing", "on"), ("new_wheel", "on"), ("nut", "on"), (None, "upright")]


def test_a_button_was_there_all_along():
    t = steps([("monitor", "custom")], [{"say": "Press the start button on the monitor.", "action": "press", "uses": ["monitor"], "target": "monitor", "part": "button", "result": "other", "becomes": "The display lights up."}], "how to use a blood pressure monitor")
    assert "after" not in t["steps"][0] and t["steps"][0]["at"] == "button"


NAMED = {**dict.fromkeys(("string cutter", "hand blender", "bread maker", "popcorn machine", "cleaning tablets", "smart plug", "ear plugs", "barbed wire", "massage chair", "tambourine", "resistance band", "lobster", "trumpet", "curling iron", "jigsaw puzzle", "dog bed",
                          "vase", "pasta machine", "air compressor", "pencil sharpener", "xylophone", "inhaler", "coconut", "nail clippers", "spinning top", "roller skates", "hot water bottle", "lunch box", "cat tree", "easel", "compass",
                          "hockey stick", "leaf blower", "grass trimmer", "punching bag", "fairy lights"), None),
         "spade": "spade", "garden fork": "garden_fork", "axe": "axe", "electric scooter": "scooter", "cricket bat": "cricket_bat", "baseball bat": "baseball_bat", "golf club": "golf_club", "kettlebell": "kettlebell", "yoga mat": "yoga_mat",
         "exercise bike": "exercise_bike", "bike helmet": "helmet", "walker": "walking_frame", "crutches": "crutches", "cane": "walking_stick", "electric toothbrush": "electric_toothbrush", "beard trimmer": "hair_clippers",
         "mouse trap": "mouse_trap", "sandwich maker": "waffle_maker", "door bell": "doorbell", "aquarium filter": "aquarium_filter", "projector": "projector", "staircase": "stairs", "rubik's cube": "cube_puzzle", "water meter": "water_meter",
         "coffee grinder": "coffee_grinder", "food processor": "food_processor", "moka pot": "moka_pot", "thermos flask": "thermos", "hearing aid": "hearing_aid", "scooter tyre": "small_wheel", "tablet": "phone", "blender": "blender",
         "p trap": "trap", "broom": "broom", "racket": "racket", "chainsaw": "hedge_trimmer", "toaster": "toaster", "wheelchair": "wheelchair", "treadmill": "treadmill", "water filter": "water_purifier", "security camera": "security_camera",
         "kitchen chimney": "exhaust_fan", "fish tank": "fish_tank", "spark plug": "engine_bay", "rose bush": "shrub", "backpack": "bag"}


@pytest.mark.parametrize("name", NAMED)
def test_a_name_gets_its_own_drawing_or_none(name):
    """A spade is no broom. What we have no drawing of is described by the model, which beats the wrong thing."""
    assert things.find(name) == NAMED[name]


def test_a_kitchen_chimney_is_a_cooker_hood_and_a_chimney_is_not_for_beginners():
    assert tutor.hazard("my kitchen chimney is not sucking smoke") is None and tutor.hazard("sweep my chimney") == "chimney"
    assert things.mentioned("my kitchen chimney is not sucking smoke") == ["exhaust_fan"]


def test_an_old_battery_that_is_lifted_out_makes_room():
    t = steps([("doorbell", "button"), ("old battery", "battery"), ("new battery", "battery")], [
        {"say": "Slide the cover off.", "action": "open", "target": "doorbell", "part": "cover", "result": "open"},
        {"say": "Lift the old battery out of the compartment.", "action": "remove", "target": "old battery", "result": "out"},
        {"say": "Push the new battery into the slot.", "action": "insert", "uses": ["new battery"], "target": "doorbell", "part": "battery", "result": "in"}], "how to replace a door bell battery")
    assert [(k["part"], k["result"]) for k in t["objects"][0]["looks"].values()][1] == ("battery", "off")
    b = moves.Body(*things.make("doorbell")[:2])
    b.step("cover", "open")
    assert b.state["cover"] == "off"                                        # it has no hinge


def test_the_bonnet_is_opened_when_the_steps_say_so():
    t = steps([("car", "car"), ("new bulb", "bulb")], [{"say": "Open the bonnet.", "action": "open", "target": "car", "part": "bonnet"}, {"say": "Pull the old bulb out.", "action": "remove", "target": "car", "part": "bulb", "result": "off"}],
              "how to replace a car headlight bulb")
    assert t["objects"][0]["thing"] == "engine_bay" and [s["at"] for s in t["steps"]] == ["bonnet", "headlight_bulb"]
    has = lambda say: any(p["of"] == "bonnet" for p in things.make("engine_bay", "", say)[0])
    assert has("Open the bonnet") and has("Lift the hood and prop it") and not has("Pull out the dipstick")


def test_what_stood_in_a_bag_that_is_not_drawn_just_stands_there():
    """The player looked for the thing it stood on, and stopped."""
    t = steps([("tent", "custom"), ("pole", "custom"), ("bag", "bag")], [
        {"say": "Remove the tent from the bag", "action": "remove", "uses": ["bag"], "target": "tent", "part": "body", "result": "out"},
        {"say": "Connect the pole segments", "action": "insert", "uses": ["pole"], "target": "pole", "part": "joint"}], "how to put up a tent")
    t = planner.finished(t, {})
    ids = {o["id"] for o in t["objects"]}
    assert all(o["on"].split(".")[0] in ids for o in t["objects"] if o.get("on"))


@pytest.mark.parametrize("key", [k for k in things.THINGS if things._made(k, "")[3]])
def test_dirt_that_is_drawn_with_a_thing_is_not_drawn_twice(key):
    """The wax in a hearing aid was put on itself, and the planner went round in circles."""
    for kind in things._made(key, "")[3]:
        parts, joints, _ = things.make(key, "", kind.replace("_", " "))
        job = planner.acting({"id": "it", "name": key, "dirt": {kind: kind}}, [("step_1", {"part": kind, "result": "gone", "say": "Wipe it off", "shows": "", "way": 0})], "", parts, joints)
        try:
            job.send(None)
        except StopIteration:
            pass


def test_what_the_hand_does_it_with_is_not_what_comes_off():
    t = steps([("scooter wheel", "round"), ("lever", "lever")], [{"say": "Pull the old tyre off the rim", "action": "remove", "uses": ["lever"], "target": "scooter wheel", "part": "tyre edge", "result": "off"}], "how to replace a scooter tyre")
    assert t["objects"][0]["thing"] == "small_wheel" and (t["steps"][0]["target"], t["steps"][0]["at"]) == ("scooter_wheel", "tyre")
    t = steps([("hearing aid", "custom"), ("wax loop", "custom")], [
        {"say": "Open the battery compartment door", "action": "change", "target": "hearing aid", "part": "battery compartment", "result": "open"},
        {"say": "Insert the wax loop into the sound outlet", "action": "insert", "uses": ["wax loop"], "target": "hearing aid", "part": "sound outlet", "result": "gone"}], "how to clean a hearing aid")
    assert t["steps"][0]["at"] == "battery_compartment_door" and t["steps"][1]["uses"] == ["wax_loop"]


def test_the_ac_in_the_room_is_not_the_one_outside():
    objects, pipe = [("air conditioner", "custom"), ("vacuum", "custom"), ("towel", "towel")], {"say": "Insert the vacuum nozzle into the end of the drain pipe outside.", "action": "insert", "uses": ["vacuum"], "target": "air conditioner", "part": "drain pipe"}
    under = {"say": "Place the towel under the unit to catch any loose water.", "action": "place", "target": "air conditioner", "part": "body"}
    t = steps(objects, [under, pipe], "my AC is dripping water inside the room")
    assert t["objects"][0]["thing"] == "air_conditioner" and t["steps"][0]["uses"] == ["towel"]
    for said in ("clean the outdoor unit of my AC", "my AC outside is noisy", "bent fins on the condenser of my air conditioner"):
        assert steps(objects, [{"say": "Look at it.", "action": "check", "target": "air conditioner"}], said)["objects"][0]["thing"] == "outdoor_unit", said


def test_the_cactus_goes_into_the_pot_and_not_the_towel():
    t = steps([("cactus", "custom"), ("new pot", "pot"), ("towel", "towel")], [{"say": "Place the cactus into the center of the new pot.", "action": "place", "uses": ["towel"], "target": "new pot"}], "how to repot a cactus")
    assert (t["steps"][0]["uses"], t["steps"][0]["target"]) == (["cactus"], "new_pot")


def test_a_running_toilet_is_looked_at_inside():
    said = [{"say": "Lift the cistern lid off.", "action": "remove", "target": "toilet", "part": "cistern lid", "result": "off"}, {"say": "Unclip the old flapper.", "action": "remove", "target": "toilet", "part": "flapper", "result": "off"},
            {"say": "Slide the new flapper on.", "action": "insert", "uses": ["new flapper"], "target": "toilet", "part": "flapper", "result": "on"}]
    t = steps([("toilet", "custom"), ("new flapper", "round")], said, "how to fix a running toilet")
    assert [o["thing"] for o in t["objects"]] == ["toilet_cistern"] and [s["at"] for s in t["steps"]] == ["cistern_lid", "flapper", "new_flapper"]
    assert steps([("toilet", "custom")], [{"say": "Scrub the bowl.", "action": "wipe", "target": "toilet", "part": "bowl"}], "how to clean a toilet")["objects"][0]["thing"] == "toilet"


def test_a_gas_hob_may_be_cleaned_but_not_worked_on():
    assert tutor.hazard("how to clean a gas stove burner") is None
    for said in ("fix a gas leak", "replace a gas stove", "clean the gas pipe", "clean my gas stove, it smells of gas", "gas boiler"):
        assert tutor.hazard(said), said


def test_a_filter_goes_into_the_sink_without_its_cooker_hood():
    t = steps([("chimney", "custom"), ("filter", "custom"), ("sink", "sink")], [{"say": "Pull the filter out.", "action": "remove", "target": "chimney", "part": "filter", "result": "off"},
                                                                              {"say": "Place the filter into the sink.", "action": "place", "target": "sink"}], "my kitchen chimney is not sucking smoke")
    assert "chimney" not in t["steps"][1]["uses"]


def test_vinegar_goes_into_the_tank_of_the_iron_and_not_into_the_jug():
    t = steps([("iron", "custom"), ("vinegar", "bottle"), ("water", "jug")], [{"say": "Remove the water tank from the body", "action": "change", "target": "iron", "part": "water tank", "result": "off"},
                                                                             {"say": "Pour the vinegar into the water tank", "action": "pour", "uses": ["vinegar"], "target": "iron", "part": "water tank", "result": "in"}], "how to descale a steam iron")
    assert (t["steps"][1]["uses"], t["steps"][1]["target"], t["steps"][1]["at"]) == (["vinegar"], "iron", "water_tank")
