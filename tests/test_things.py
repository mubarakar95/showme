"""Ready-made things (things.py) and what steps do to them (moves.py)."""

import pytest
from showme import moves, planner, things

ALL = "crack hair hole stain limescale jammed page"


def pos(p):
    return p.get("path") or [p["at"]]


def same(a, b, eps=0.02):
    return all(abs(x - y) <= eps for u, v in zip(pos(a), pos(b), strict=True) for x, y in zip(u, v, strict=True))


def body(key, **kw):
    parts, joints, _ = things.make(key, "", ALL)
    return moves.Body(parts, joints, **kw)


@pytest.mark.parametrize("key", things.THINGS)
def test_every_thing_is_sound(key):
    parts, joints, tool = things.make(key, "", ALL)
    ids = [p["id"] for p in parts]
    names = {p["of"] for p in parts}
    assert len(ids) == len(set(ids)) and 0 < len(ids) <= 120
    assert -0.05 <= moves.around(parts)[0][1] < 0.6                         # it stands on the table
    assert all(p.get("path") or p.get("size") or p.get("points") for p in parts)
    for name, j in joints.items():
        assert name in names, name
        assert j.get("with", name) in names and j.get("behind", name) in names, (name, j)
    assert (tool is not None) == bool(things.THINGS[key]["tool"])
    assert things.find(key.replace("_part", "").replace("_", " ")) or key in things.THINGS


@pytest.mark.parametrize("way", ["", "over", "side"])
def test_every_part_comes_off_and_goes_back(way):
    for key in things.THINGS:
        b = body(key)
        if way:
            b.step("", way)
        for name in list(b.names):
            for result in ("off", "on"):
                before = {p["id"]: p for p in b.now()}
                look = b.step(name, result)
                assert look, (key, name, result)
                after = {p["id"]: p for p in look["change"]}
                for m in look["move"]:                                       # the way there ends where the look says
                    r = moves.rot(m["axis"], m["deg"])
                    t = moves.sub(moves.add(m["about"], m["by"]), moves.app(r, m["about"]))
                    assert all(same(moves.put(before[i], r, t), after[i]) for i in m["ids"]), (key, name, result)
                if result == "off":
                    lowest = min(moves.extent(p)[0][1] for p in b.now(name))
                    assert -0.3 < lowest < 3, (key, name, lowest)            # lying on the table, not in the air or under it
        if way:
            b.step("", "upright")
        assert all(same(p, b.home[p["id"]]) for p in b.now()), key


def test_a_handle_goes_along_with_its_door():
    b = body("cupboard")
    look = b.step("door", "open")
    moved = {i for m in look["move"] for i in m["ids"]}
    assert {p["id"] for p in b.of("door") + b.of("handle")} <= moved and not moved & {p["id"] for p in b.of("top_hinge")}
    assert b.step("door", "open") is None and b.step("door", "closed")


def test_a_new_part_takes_over_what_was_fixed_to_the_old_one():
    b = body("office_chair")
    new = b.spare("gas_lift")
    b.step("", "over")
    b.step("gas_lift", "off")                                               # the base is on it, and comes off with it
    assert b.loose("base") and b.loose("wheels")
    b.step(new, "on")
    assert b.fixed_to("base") == new and b.state["base"] == "off"
    b.step("base", "on")
    b.step("", "upright")
    assert all(same(p, b.home[p["id"]], 0.05) for p in b.now("base", "wheels", new))
    assert b.loose("gas_lift")                                              # the old one stays where it was put


def test_screws_turn_where_they_are_and_are_laid_down_together():
    b = body("cupboard")
    assert b.step("hinge_screws", "turned", -1) is None                     # not round each other
    b.step("hinge_screws", "off")
    at = [moves.middle([p]) for p in b.now("hinge_screws")]
    assert max(abs(p[0] - q[0]) for p in at for q in at) < 10


def test_a_knob_keeps_turning_the_way_it_is_told():
    b = body("washing_machine")
    a, c = b.step("filter", "turned", 1), b.step("filter", "turned", 1)
    assert a["move"][0]["deg"] == c["move"][0]["deg"] and a["move"][0]["axis"] == c["move"][0]["axis"]


def test_what_comes_off_is_worked_on_from_above():
    b = body("mug")
    assert "face" in b.now("handle")[0]
    b.step("handle", "off")
    assert "face" not in b.now("handle")[0]
    b.step("handle", "on")
    assert "face" in b.now("handle")[0]


def test_begin_puts_things_where_they_must_have_been():
    b = body("laptop")
    b.begin([("fan", "off")])                                               # behind the cover, and on the underside
    assert b.state["bottom_cover"] == "off" and b.state[""] == "over"
    b = body("suitcase")
    b.begin([("wheel", "on")])
    assert b.state["wheel"] == "off"
    b = body("office_chair")
    b.begin([("gas_lift", "off"), ("base", "on")])                          # it comes off with the gas lift, so it is on to begin with
    assert b.state["base"] == "on"


@pytest.mark.parametrize("name, key", [
    ("bike chain", "bicycle"), ("office chair", "office_chair"), ("kitchen drawer", "drawers"), ("smoke alarm", "smoke_alarm"), ("jeans", "jeans"), ("chain lube", "spray_can"),
    ("rubber washer", "nut_part"), ("washing machine", "washing_machine"), ("spray paint", "spray_can"), ("rolling pin", None), ("plastic bag", None), ("water bottle", None), ("drain snake", None),
    ("soldering iron", None), ("fishing rod", None), ("paper lantern", None), ("tape measure", None), ("ironing board", None), ("abacus", None), ("paint", None),
])
def test_a_name_finds_its_thing(name, key):
    assert things.find(name) == key


@pytest.mark.parametrize("key, said, part", [
    ("office_chair", "gas cylinder", "gas lift"), ("drawers", "tracks", "runners"), ("jacket", "zipper pull", "slider"), ("laptop", "back panel", "bottom cover"), ("shower", "holes", "nozzles"),
])
def test_other_words_for_a_part(key, said, part):
    assert things.match(things.names(key), said) == part


def test_a_fault_is_drawn_only_when_it_is_the_matter():
    assert not any(p["of"] == "limescale" for p in things.make("shower", "", "fix a leaking shower")[0])
    assert any(p["of"] == "limescale" for p in things.make("shower", "", "remove limescale from the shower head")[0])


# ---------------------------------------------------------------- whole plans, as the language model gives them

def drawn(message, objects, steps):
    """The finished tutorial for a plan. Nothing more may be asked: all of it is known."""
    def call(prompt, schema):
        if "steps" in schema["properties"]:
            return {"title": message, "kind": "repair", "scene": "table", "objects": [{"name": n, "shape": s, "color": ""} for n, s in objects], "steps": steps}
        raise AssertionError("asked for more: " + prompt[:80])
    return planner.write(message, call)


def step(say, action, target, part="", result="", uses=(), **kw):
    return {"say": say, "action": action, "uses": list(uses), "target": target, "part": part, "result": result, **kw}


def test_a_chair_comes_apart_and_stands_up_again():
    t = drawn("my office chair keeps sinking", [("office chair", "custom"), ("hammer", "hammer")], [
        step("Flip the chair over", "flip", "office chair", "", "over"),
        step("Hit the base", "hit", "office chair", "base", "still", ["hammer"]),
        step("Remove the base", "remove", "office chair", "base", "off"),
        step("Remove the old cylinder", "remove", "office chair", "gas lift", "off"),
        step("Insert the new cylinder", "insert", "office chair", "gas lift", "on", becomes="a new cylinder is in"),
        step("Press down on the seat", "press", "office chair", "seat", "down")])
    says = [s["say"] for s in t["steps"]]
    assert not any(s.get("words") for s in t["steps"])
    assert says[5:7] == ["Put the base back on.", "Turn the office chair the right way up again."]
    assert [s.get("at") for s in t["steps"]][1:6] == ["base", "base", "gas_lift", "new_gas_lift", "base"]
    chair = next(o for o in t["objects"] if o["shape"] == "custom")
    now = {p["id"]: p for p in chair["build"]}
    for look in chair["looks"].values():
        now |= {p["id"]: {**now[p["id"]], **p} for p in look["change"]}
    first = {p["id"]: p for p in things.make("office_chair")[0]}
    assert all(same(now[i], p, 0.1) for i, p in first.items() if p["of"] in ("seat", "base", "wheels", "backrest"))


def test_a_step_points_at_the_part():
    t = drawn("tighten a loose cupboard door hinge", [("cupboard door", "custom"), ("screwdriver", "screwdriver")], [
        step("Hold the door steady", "press", "cupboard door", "door", "still"),
        step("Tighten the hinge screws", "twist", "cupboard door", "hinge screws", "turned", ["screwdriver"])])
    assert [s.get("at") for s in t["steps"]] == ["door", "hinge_screws"]
    assert not t["steps"][1].get("after")                                   # they turn where they are


def test_the_bag_comes_off_the_shower_head():
    t = drawn("unblock a shower head", [("shower head", "custom"), ("plastic bag", "bag"), ("clip", "custom"), ("vinegar", "bottle")], [
        step("Fill the bag with vinegar", "pour", "plastic bag", uses=["vinegar"]),
        step("Place the bag over the shower head", "place", "shower head", "shower head", "on", ["plastic bag"]),
        step("Remove the bag", "remove", "plastic bag", "", "off", ["clip"])])
    assert t["steps"][1]["target"] == "shower_head" and t["steps"][1]["uses"] == ["plastic_bag"]
    assert t["steps"][2]["target"] == "plastic_bag" and t["steps"][2]["uses"] == [] and not t["steps"][2].get("words")


def test_sewing_goes_round_the_last_part_worked_on():
    t = drawn("patch a hole in my jeans", [("jeans", "custom"), ("patch", "custom"), ("needle", "needle")], [
        step("Place the patch under the hole", "place", "jeans", "hole", "on", ["patch"]),
        step("Stitch around the edge", "stitch", "jeans", "", "", ["needle"])])
    look = next(o for o in t["objects"] if o["name"] == "jeans")["looks"]
    seam = next(iter(look.values()))["change"][0]["path"]
    xs = [q[0] for q in seam]
    assert max(xs) - min(xs) < 12                                           # not round the whole pair


def test_only_what_is_round_turns():
    b = body("mixer_tap")
    assert b.step("body", "turned", 1) is None                              # the spanner goes round, the tap stays
    assert body("washing_machine").step("filter", "turned", 1)


def test_the_right_way_up_and_tested_in_one_step():
    t = drawn("my office chair keeps sinking", [("office chair", "custom")], [
        step("Turn the chair upside down", "change", "office chair", "seat", "other", becomes="it rests on its seat"),
        step("Remove the mechanism from the seat", "remove", "office chair", "mechanism", "off"),
        step("Place the mechanism back onto the seat", "place", "office chair", "mechanism", "on"),
        step("Flip the chair upright and test the lever", "change", "office chair", "seat", "upright")])
    looks = next(iter(t["objects"]))["looks"]
    assert [s["say"] for s in t["steps"]][2].startswith("Place the mechanism") and len(t["steps"]) == 4 and len(looks) == 4


def test_a_wall_to_hang_things_on_is_the_wall_behind():
    hang = drawn("hang a picture on the wall", [("picture", "picture"), ("nail", "nail"), ("pencil", "pencil"), ("wall", "custom")], [
        step("Mark the spot on the wall with the pencil", "place", "wall", "surface", "other", ["pencil"]),
        step("Place the nail against the mark", "place", "wall", "surface", "in", ["nail"])])
    assert {o["id"]: o["shape"] for o in hang["objects"]}["wall"] == "wall"
    assert hang["steps"][0]["action"] == "wipe"                             # the pencil draws, and isn't left standing there
    fill = drawn("fill a hole in the wall", [("wall", "custom"), ("putty knife", "custom")], [step("Scrape round the hole", "wipe", "wall", "hole", "still", ["putty knife"])])
    assert next(o for o in fill["objects"] if o["id"] == "wall")["shape"] == "custom"


def test_a_sink_whose_handle_and_washer_come_off_is_a_tap():
    t = drawn("replace a dripping tap washer", [("sink", "sink"), ("wrench", "wrench")], [
        step("Pull the handle off", "remove", "sink", "handle", "off"),
        step("Take out the old washer", "remove", "sink", "washer", "off"),
        step("Push the handle back on", "place", "sink", "handle", "on")])
    assert [s.get("at") for s in t["steps"]] == ["handle", "washer", "handle"] and all(s.get("after") for s in t["steps"])


def test_a_kettle_is_emptied_into_the_sink():
    t = drawn("clean my kettle", [("kettle", "kettle"), ("vinegar", "bottle")], [
        step("Open the lid", "open", "kettle", "lid", "open"),
        step("Pour vinegar into the kettle", "pour", "kettle", "interior", "other", ["vinegar"]),
        step("Boil it", "heat", "kettle", "base", "other"),
        step("Pour the liquid out into the sink", "pour", "kettle", "interior", "gone")])
    assert not any(s.get("words") for s in t["steps"])
    assert t["steps"][-1]["uses"] == ["kettle"] and t["steps"][-1]["target"] == "sink"


def test_a_bowl_under_the_filter_stands_on_the_floor():
    t = drawn("clean the filter of my washing machine", [("washing machine", "custom"), ("shallow bowl", "bowl")], [
        step("Place the bowl under the filter", "place", "washing machine", "body", "on", ["shallow bowl"]),
        step("Pull the filter out", "remove", "washing machine", "filter", "off")])
    assert t["steps"][0]["at"] == "in_front"


def test_a_towel_it_is_laid_on_goes_under_it():
    t = drawn("my laptop fan is loud", [("laptop", "custom"), ("towel", "towel"), ("screwdriver", "screwdriver")], [
        step("Place the laptop face down on a soft towel", "place", "laptop", "base", "side", ["towel"]),
        step("Twist the cover screws until they are loose", "twist", "laptop", "cover screws", None, ["screwdriver"])])
    first = t["steps"][0]
    assert first["uses"] == [] and first["after"]["towel"] == "laptop.under" and "towel" in {o["id"] for o in t["objects"]}


def test_the_chain_is_what_goes_on_the_chainring():
    t = drawn("my bike chain fell off", [("bicycle", "custom")], [
        step("Use your fingers to lift the chain and place it onto the teeth of the chainring", "place", "chainring", "chainring", "on"),
        step("Wind the crank forward", "change", "crank", "crank", "turned")])
    assert t["steps"][0]["at"] == "chain" and t["steps"][0]["after"]


def test_a_new_string_takes_the_place_of_the_old_one():
    t = drawn("restring my guitar", [("guitar", "custom"), ("new string", "spool"), ("string winder", "lever")], [
        step("Pull the old string out", "remove", "guitar", "string", "off"),
        step("Press the bridge pin down to release the hole", "press", "guitar", "bridge pin", "out"),
        step("Insert the new string end into the bridge hole", "insert", "guitar", "bridge", "in", ["new string"]),
        step("Turn the tuning peg using the string winder until the string is taut", "twist", "guitar", "tuning peg", None, ["string winder", "new string"], direction="clockwise"),
        step("Pluck the string to check the pitch", "check", "guitar", "string", "other")])
    assert [s.get("at") for s in t["steps"]] == ["string", "bridge_pin", "new_string", "tuning_peg", "new_string"]
    assert t["steps"][2]["uses"] == [] and t["steps"][1]["after"]


def test_a_bag_for_the_vinegar_is_no_rucksack_and_comes_off_again():
    t = drawn("my shower head is clogged", [("shower head", "round"), ("vinegar", "bottle"), ("bag", "bag")], [
        step("Fill the bag with vinegar", "pour", "bag", "opening", "other", ["vinegar"]),
        step("Place the bag over the shower head", "place", "shower head", "nozzles", "other", ["bag"]),
        step("Remove the bag and rinse the shower head under the tap", "rinse", "shower head", "nozzles", "gone", ["shower head"])])
    assert {o["id"]: o["shape"] for o in t["objects"]}["bag"] == "bag"
    assert [s["say"] for s in t["steps"]][2:] == ["Remove the bag.", "Rinse the shower head under the tap"]
    assert t["steps"][2]["action"] == "remove" and t["steps"][2]["target"] == "bag"


def test_thread_goes_through_the_needle_and_is_cut_at_the_seam():
    t = drawn("fix a hole in my jeans", [("jeans", "custom"), ("thread", "spool"), ("needle", "needle"), ("scissors", "scissors")], [
        step("Thread the needle by pulling the thread through the eye", "insert", "needle", "eye", "other", ["thread", "needle"]),
        step("Stitch around the edges of the hole", "change", "jeans", "hole", "other", ["needle", "thread"], becomes="stitches"),
        step("Cut the excess thread close to the knot", "cut", "thread", "tail", "gone", ["scissors"])])
    assert t["steps"][0]["after"] == {"thread": "rest"}                     # the reel is not left standing on the needle
    assert t["steps"][2]["target"] == "jeans" and t["steps"][2]["at"] == "hole" and not t["steps"][2].get("words")


def test_rubbing_something_on_needs_no_new_look():
    t = drawn("fix a stuck jacket zip", [("jacket", "custom"), ("pencil", "pencil")], [
        step("Rub the pencil tip over the stuck teeth", "change", "jacket", "teeth", "other", ["pencil"], becomes="the teeth are dark")])
    assert t["steps"][0]["action"] == "wipe" and t["steps"][0]["at"] == "teeth"


def test_turned_over_and_switched_on_stands_up_again():
    t = drawn("my laptop fan is loud", [("laptop", "custom"), ("screwdriver", "screwdriver")], [
        step("Turn the laptop upside down", "change", "laptop", "base", "over"),
        step("Remove the bottom cover", "remove", "laptop", "bottom cover", "off"),
        step("Check the laptop by turning it over and powering it on", "check", "laptop", "base", "upright")])
    assert [s["say"] for s in t["steps"]][2] == "Put the bottom cover back on."
    assert t["steps"][-1]["after"] and len(t["steps"]) == 4


def test_a_change_nobody_can_build_shows_where_the_hand_goes():
    t = drawn("my bike chain fell off", [("bicycle", "custom")], [
        step("Pull the rear derailleur towards the front to make some slack", "change", "bicycle", "rear derailleur", "other", becomes="the chain is slack")])
    s = t["steps"][0]
    assert s["at"] == "rear_derailleur" and not s.get("words") and (s["action"] == "check" or s.get("after"))
