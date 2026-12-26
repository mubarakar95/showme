"""Open requests: a tutorial for something the library doesn't have, written by a language model.

Four passes, so that a small free model can do it too:

1. **Plan.** The model writes the steps and names the things in them. A step says which part of its target it is about and
   what happens to that part, in one word: it comes "off", swings "open", the whole thing is turned "over".
2. **Build.** Common things are ready made, with named parts (things.py and its neighbours). For anything else the model describes
   the thing as one would over the phone, "a metal box as high as a table, with a glass door in front and a drawer below it", and
   kinds.py builds it with parts that work. Only if it can't do that is it asked for boxes, balls and cords with sizes in cm.
3. **Move.** Where a part goes when it comes off or opens is worked out exactly (moves.py), and so is how paper and cloth fold
   (folding.py): the model only says which corner goes where. It is asked for coordinates only when a part changes in some
   other way. web/tut/custom.js moves the parts from look to look.
4. **Check.** What the model said is not trusted. A thing drawn with a model that doesn't match its name is built
   instead; a step that changes something's form without saying how gets a look of its own; and a step that still
   can't be acted out truthfully is marked ``words``, and shown as words over a still scene. If too few steps can be
   drawn, the whole answer is a plain list.

The model is Gemini (GEMINI_API_KEY) or any server that speaks the OpenAI chat format (SHOWME_LLM_URL), such as Ollama,
LM Studio or llama.cpp on your own computer, which need no key.
"""
from __future__ import annotations

import asyncio
import json
import math
import os
import re
from concurrent.futures import ThreadPoolExecutor
from functools import cache

from . import kinds, things
from .folding import CORNERS, EDGES, PLACES, Sheet
from .moves import RESULTS, Body
from .moves import extent as _extent

MAX_CUSTOM, MAX_PARTS, MAX_LOOKS, MAX_PIECES = 6, 16, 10, 120
FORMS = ["box", "cylinder", "cone", "ball", "dome", "capsule", "ring", "tube", "cup", "screw", "sheet", "cord", "ribbon"]       # what the model builds with
MORE = ["slab", "hex", "coil", "row", "label"]                                                                                         # and what things.py has besides
FINISHES = ["wood", "metal", "chrome", "brass", "plastic", "rubber", "glass", "cloth", "paper", "leather", "food", "skin", "paint"]
PIECES = ["tooth", "round"]
SHINES = ["clear", "foam", "denim", "screen"]
SCENES = ["kitchen", "table", "floor", "outdoors"]

# The library models a new tutorial may use, and the names each one is right for. Models made for one repair (a tap that
# comes apart, a cistern, a car's corner) are left out: they would bring their own faults into someone else's tutorial.
FITS = {
    "round": "tomato apple orange lemon lime onion potato peach plum nectarine grapefruit beetroot mango avocado kiwi fruit",
    "bread": "bread toast slice sandwich", "egg": "egg", "ginger": "ginger root turmeric", "bottle": "bottle oil vinegar milk sauce syrup shampoo wine alcohol detergent bleach acetone soap",
    "jar": "jar honey jam jelly marmalade spice paste pickle mayonnaise mustard", "shaker": "shaker salt pepper cinnamon", "bag": "bag cheese crisps rice pasta sugar flour",
    "box": "box carton case", "plate": "plate dish saucer", "bowl": "bowl", "board": "board", "pan": "saucepan pan", "fryingpan": "frying skillet pan wok",
    "pot": "pot casserole", "cup": "cup mug", "jug": "jug pitcher water juice", "kettle": "kettle", "press": "press cafetiere", "spoon": "spoon teaspoon tablespoon",
    "spatula": "spatula turner slice", "knife": "knife", "towel": "towel cloth napkin rag", "stove": "stove hob cooker burner", "sink": "sink basin",
    "screwdriver": "screwdriver", "wrench": "wrench spanner", "hammer": "hammer mallet", "nail": "nail", "pencil": "pencil pen marker", "plunger": "plunger",
    "sandpaper": "sandpaper", "scraper": "scraper", "brush": "brush paintbrush", "lever": "lever", "glue": "glue adhesive epoxy", "pump": "pump", "lamp": "lamp",
    "bulb": "bulb", "outlet": "outlet socket", "picture": "picture frame", "planter": "planter pot flowerpot", "plant": "plant houseplant", "sack": "sack compost soil",
    "trowel": "trowel", "ladle": "ladle", "whisk": "whisk", "colander": "colander strainer sieve", "pancake": "pancake crepe", "packet": "packet sachet yeast seeds",
    "dropper": "dropper", "button": "button", "needle": "needle", "spool": "spool thread", "scissors": "scissors shears", "battery": "battery", "tub": "tub margarine butter yoghurt filler paint",
}
FITS = {k: set(v.split()) | {k} for k, v in FITS.items()}
POURS = {"bottle", "jar", "bag", "bowl", "cup", "jug", "kettle", "press", "pan", "pot", "fryingpan", "sack", "packet", "dropper", "ladle", "shaker", "trowel"}
FOODS = {"round", "tomato", "bread", "egg", "ginger"}
FLATS = {"plate", "board", "bowl", "pan", "fryingpan", "pot", "cup"}
HOSTS = FLATS | {"jug", "board", "press", "colander", "planter"}
BLADES = re.compile(r"knife|blade|cutter|scissor|shears|secateur|pruner|saw|peeler|scalpel")
POWDER = re.compile(r"powder|soda|salt|sand|soil|compost|gravel|grit|feed|fertili[sz]er|pellets?|granules?|litter|flour|sugar|seeds?|cement|plaster|grout|mulch|crystals|flakes")
DRY = re.compile(r"bedding|shavings|chips?\b|straw|hay|rice|beans?|grain|oats|pebbles|stones|beads|ash|dirt|dust|mix\b")
VESSEL = re.compile(r"cup|can|pot|jug|pan|bowl|bucket|tray|ladle|container|glass|beaker|flask|tank|tin|tub|hose|kettle|syringe|siphon")
LIQUID = re.compile(r"\b(\w*clean(er|ser)|descaler|degreaser|detergent|disinfectant|sanitizer|coolant|antifreeze|lubricant|grease|remover|stripper|conditioner|softener|sealer|sealant|primer|thinner|hardener|activator|developer|"
                    r"fertili[sz]er|bleach|polish|wax|resin|dye|ink|stain|varnish|paint|soap|gel|lotion|cream|serum|toner|shampoo|syrup|broth|stock|beer|cola|coffee|tea|soup|batter|sauce|juice|acid|chemicals?|water|liquid|fluid|"
                    r"solution|mixture|slurry|spirits?|petrol|gasoline|diesel|fuel|oil|starter|booster|additive|treatment|dressing|marinade|rinse aid|chlorine|algaecide|bubble bath|medicine|drops|perfume)$")
TOOLS = re.compile(r"knife|spoon|spatula|brush|scraper|cloth|sponge|trowel|towel")
KNOWN_PLACE = re.compile(r"\b(take|get|grab|hold|pick up|gather|set|lay|put|place|start|prepare)\b")
SPREAD = re.compile(r"\bspread|\bbutter\b|\bsmear|\brub\b|\bbrush|\bpolish|\bgrease\b|\bapply\b")
# over, under and through: a model that writes words can't work out where a rope runs in a knot, and a wrong one teaches nothing
KNOTS = re.compile(r"\b(un)?(knot|tie|ty(e|ing)|loop|braid|plait|weav|knit|crochet|lac(e|ing)|thread|tangle|splice|bow)(e?d|s|ing|e|en)?\b")
STRINGS = re.compile(r"\b(neck)?(tie|bow ?tie|(shoe)?laces?|rope|cord|string|yarn|ribbon|twine|hair|strands?|scarf|threads?|wire|cable)\b")
# words for a change of form: without a look to go to, these cannot be shown
FORM = re.compile(r"\b(un)?(fold|tie|ty|knot|wrap|roll|twist|braid|plait|crease|bend|tear|rip|peel|stretch|spread|cross|loop|thread|tuck|pull|push|slide|"
                  r"straighten|flatten|open|close|shut|lift|remove|detach|attach|connect|assemble|clip|unclip|cut|trim|carve|squeeze|knead|shape|mould|sand|"
                  r"tighten|loosen|unscrew|untangle|lace|weave|knit|bring|pass|form|make|turn)(e?d|s|ing)?\b")

ACTIONS = {
    "place": "put the held thing on or in the target", "pour": "tip a bottle, jug or pan over the target", "sprinkle": "shake a shaker, jar or packet over the target",
    "cut": "a knife or scissors on the target", "stir": "a spoon in the target", "spray": "a spray can or spray bottle on the target", "wipe": "rub the target with a cloth, brush or sandpaper",
    "twist": "turn the target, by hand or with a tool (say the direction)", "press": "push down on the target", "insert": "push the held thing into the target",
    "remove": "take the target off what it is on", "rinse": "hold a thing under the tap", "hit": "a hammer or mallet on the target", "crack": "break an egg into the target",
    "scoop": "a ladle or spatula moves the second used thing to the target", "flip": "turn the target over", "shake": "shake the held thing",
    "open": "a lid, door, drawer or cover of the target",
    "change": "hands (or a held tool) move a part of the target or change its form: pull, push, slide, close, bend, peel, fold, wrap, roll",
    "heat": "switch the hob on under the target", "wait": "nothing to do until time passes", "check": "look at the target or feel it",
}


# ---------------------------------------------------------------- what the model is asked

PLAN = """You write short, practical how-to tutorials that a program acts out in 3D, on a table seen from the front.
The user asked: "{message}"

Think of what really happens, in order: what someone good at this would do, with the tools and materials it takes, down to which way to turn or
pull. A repair starts by finding the cause, goes on to the fix that usually works, and ends with a test. Then answer with JSON:
- title, kind (cooking, repair, craft, other), intro (one sentence: what it covers and how long it takes).
- scene: where it is done: kitchen, table, floor or outdoors.
- safety: 0 to 3 short warnings that really matter.
- objects: every separate thing handled or worked on, at most {max_objects}: {{name, shape, color}}. name: one or two plain words, each different.
  shape is one of: {shapes}.
  Use one of these ONLY if the thing really is that. For anything else use "custom".
  color is the real colour, like #c0392b.
  What is fixed to a thing or came off it is a PART of it, not an object: the hinges and screws of a door, the wheel of a suitcase, the
  handle of a mug, the lace of a shoe, dust on a fan. A new part to fit is an object called "new ...".
- steps: 4 to {max_steps}: {{say, action, uses, target, part, result}}. Every tool and material they name is in objects.
  say: one short instruction, one movement only, but exact: where, which way, how far or how hard, and what to look for. Not "Hit the
  base" but "Tap around the rim of the base until the cylinder drops out". For folding: which edge or corner goes where, one fold at a time.
  action: {actions}.
  uses: names of what the hand holds (at most two; empty if bare hands). target: the name of the object that is acted on.
  part: which part of the target this step is about, in one or two words, such as "battery cover". Always the same word for the same part.
  result: ONLY if the part, or the whole target, is somewhere else or looks different afterwards: {results}.
  becomes: ONLY with result "other", or when the target is folded, tied or wrapped: one sentence on exactly what it looks like after it.
  Also: tip (optional), direction (clockwise or anticlockwise, for twist), wait_s (seconds, for wait and heat).
What has to come off first, comes off in a step of its own, and goes back on in a step of its own near the end.{parts}
If it is dangerous enough to need a professional (gas, mains electricity, structural work, car brakes), or harmful, set
refuse to one sentence saying why, and leave objects and steps empty. If it is not a hands-on task, set refuse to say so."""

BUILD = """You build 3D models from simple parts. Build: {name} (for the tutorial "{title}").
{color}Real size in cm: a hand is 18 long, a mug 9 high, a keyboard 45 wide. x is right, y is up, z is towards the viewer. The thing stands on a table: the table is y = 0 and
the middle of the thing is x = 0, z = 0. Use 1 to {max_parts} parts, enough that anyone would recognise it.
Build only what the name says: a "mug handle" is the loose handle without the mug, a "wheel" is the wheel without the suitcase.{others}

Each part: {{id, form, size, at, turn, color, finish}}. id: what it is, like "lid".
- form: box; cylinder (upright); cone (point up); ball; dome (half a ball, flat side down); capsule (upright, with round ends); ring (lying
  flat); tube (upright, hollow, open at both ends); cup (hollow, open at the top); screw (head up);
  sheet (thin and flat; points gives its outline as [x, z] pairs around its middle); cord (round string, wire or pipe) and
  ribbon (flat strip: tie, belt, tape), which both run through path, a list of 3 to 10 [x, y, z] points, with thick or width.
- size: [width x, height y, depth z]. at: [x, y, z] of the part's MIDDLE, so a part that is 4 high on the table has y = 2.
- turn: degrees about x, y and z; [0, 0, 90] lays an upright cylinder along x.
- color: real colours like #8a5a2b. finish: {finishes}.
- of: only when one part is made of several pieces: its name, the same for all of them.
Parts that belong together must touch.

Example, a mug: {{"parts": [{{"id": "body", "form": "cup", "size": [8, 9, 8], "at": [0, 4.5, 0], "turn": [0, 0, 0], "color": "#d9e2e8", "finish": "plastic"}},
{{"id": "handle", "form": "cord", "path": [[4, 7.5, 0], [6.5, 7, 0], [6.5, 3, 0], [4, 2.5, 0]], "thick": 1, "color": "#d9e2e8", "finish": "plastic"}}], "looks": []}}
{looks}
Answer with JSON only, on one line, leaving out what does not apply (turn when it is [0, 0, 0], points, path)."""

DESCRIBE = """You describe what a thing looks like, so that a program can draw it in 3D. The thing: {name} (for the tutorial "{title}").
{color}
Answer with JSON:
- same_as: if it is one of these things, or a kind of it, that word: {things}. Otherwise "none".
- body: the shape of its largest part: {bodies}.
- size: [width, height, depth] of the body in cm, as it really is.
- color: its usual colour, like #d9dee2. finish: {finishes}.
- on: where it is when it is used: {where}.
- parts: 2 to 10 things that sit on the body and make it recognisable: {{name, type, side, at, size}}.
  type: {types}.
  side: which side of the body it is on, seen from the front: {sides}. "inside" is for what is hidden until a cover is opened: then add behind, the name of that cover.
  at: where its middle is on that side, in percent: [across from the left, up from the bottom]. size: how much of the side it takes, in percent: [width, height].
  color, if it differs from the body. text, if something is printed or shown on it.
{others}{looks}
Example, a hair dryer stand is not one of the things: {{"same_as": "none", "body": "box", "size": [22, 30, 18], "color": "#2b2f36", "finish": "plastic", "on": "table", "parts": [
{{"name": "front door", "type": "door", "side": "front", "at": [50, 45], "size": [80, 70]}}, {{"name": "heating coil", "type": "element", "side": "inside", "behind": "front door", "at": [50, 30], "size": [70, 30]}},
{{"name": "timer knob", "type": "knob", "side": "front", "at": [80, 90], "size": [12, 10]}}, {{"name": "power cord", "type": "cable", "side": "back", "at": [80, 10], "size": [5, 5]}}]}}
Answer with JSON only, on one line."""

NEEDS = """These steps are done to it:
{list}"""
NAMED = "\nSo these parts have to be there, with these names: {named}."

LOOKS = """
These steps are done to it, so make each piece that moves on its own a separate part{named}:
{list}
Give all the parts, put together, as they are before any of that."""

CHANGE = """A 3D model of: {name} (tutorial "{title}"). Sizes in cm; x is right, y is up, z is towards the viewer; the table is y = 0.
"at" is the middle of a part, "turn" is degrees about x, y and z; cords and ribbons run through the points of "path".
Its parts now:
{parts}

Then this step is done: "{say}"
Afterwards: {shows}

Give the parts that are different afterwards, with the SAME id and their new at, turn, size or path (keep the number of points in a
path). Something really has to move by {least} cm or more, turn or change shape, so that it can be seen. A new part needs a new id, form, size (or path), at, color and
finish. "gone": ids of parts that are no longer there. Parts that belong together must still touch. Answer with JSON only, on one line, leaving out what does not apply (turn when it is [0, 0, 0], points, path)."""

FOLD = """You turn one folding step into a fold. A {name} lies flat on a table, seen from above: "top" is its far edge, "bottom" the edge
nearest to you. It is {shape} now, {w} cm wide and {d} cm from top to bottom.
{before}
The step now: "{say}"
Afterwards: {shows}

Answer with JSON, with one of these:
- "folds": one to four of {{"from", "to"}}: what is lifted over, and what it is laid on.
  from: {starts}. to: {ends}.
  Add "layer": "top" if only the top layer is folded. Add "stands": true if the part stays up instead of lying flat, such as a wing.
- "unfold": true, if the last fold is opened again.
- "turn_over": true, if the whole thing is turned over.
- "other": true, if it is none of these, such as opening it into a shape that is no longer flat.
Examples:
Fold it in half lengthwise: {{"folds": [{{"from": "left edge", "to": "right edge"}}]}}
Fold it in half, top to bottom: {{"folds": [{{"from": "top edge", "to": "bottom edge"}}]}}
Fold it in half diagonally: {{"folds": [{{"from": "top left corner", "to": "bottom right corner"}}]}}
Fold the two top corners down to the centre crease: {{"folds": [{{"from": "top left corner", "to": "vertical middle line"}}, {{"from": "top right corner", "to": "vertical middle line"}}]}}
Fold the new slanted edge on the left in to the centre crease: {{"folds": [{{"from": "top left corner", "to": "vertical middle line"}}]}}
Fold the left side in to the middle: {{"folds": [{{"from": "left edge", "to": "vertical middle line"}}]}}
Fold up the bottom third: {{"folds": [{{"from": "bottom edge", "to": "two thirds of the way in"}}]}}
Fold the pointed tip down a little: {{"folds": [{{"from": "top edge", "to": "a third of the way in"}}]}}
Fold one wing of a paper plane down, when it is folded in half with the crease on the left: {{"folds": [{{"from": "right edge", "to": "left edge", "layer": "top", "stands": true}}]}}"""

def _str(n: int, least: int = 0) -> dict:                 # capped: a small model can lose its way in a text that may go on for ever
    return {"type": "string", "maxLength": n, **({"minLength": least} if least else {})}


_s, _n = _str(24), {"type": "number"}
_xyz = {"type": "array", "items": _n, "minItems": 3, "maxItems": 3}


def _arr(items, n):
    return {"type": "array", "items": items, "maxItems": n}


def _obj(props, need):
    return {"type": "object", "properties": props, "required": need}


def plan_schema(max_objects: int, max_steps: int) -> dict:
    return _obj({
        "refuse": _str(200), "title": _str(60), "kind": {"type": "string", "enum": ["cooking", "repair", "craft", "other"]}, "intro": _str(200),
        "scene": {"type": "string", "enum": SCENES}, "safety": _arr(_str(120), 3),
        "objects": _arr(_obj({"name": _s, "shape": {"type": "string", "enum": ["custom", *FITS]}, "color": _s}, ["name", "shape", "color"]), max_objects),
        "steps": _arr(_obj({"say": _str(140, 12), "action": {"type": "string", "enum": list(ACTIONS)}, "uses": _arr(_s, 2), "target": _s, "part": _s, "result": {"type": "string", "enum": list(RESULTS)},
                            "becomes": _str(200), "tip": _str(140),
                            "direction": {"type": "string", "enum": ["clockwise", "anticlockwise"]}, "wait_s": _n},
                           ["say", "action", "uses", "target"]), max_steps)},
        ["title", "kind", "intro", "scene", "safety", "objects", "steps"])


_part = {"id": _s, "of": _s, "form": {"type": "string", "enum": FORMS}, "size": _xyz, "at": _xyz, "turn": _xyz, "path": _arr(_xyz, 10), "thick": _n, "width": _n,
         "points": _arr({"type": "array", "items": _n, "minItems": 2, "maxItems": 2}, 10), "color": _s, "finish": {"type": "string", "enum": FINISHES}}
_LINES = ["cord", "ribbon"]                       # run through a path; everything else has a size and a place, which a small model leaves out if it may
_solid = _obj({k: v for k, v in _part.items() if k not in ("path", "thick", "width")} | {"form": {"type": "string", "enum": [f for f in FORMS if f not in _LINES]}},
              ["id", "form", "size", "at", "color", "finish"])
_line = _obj({k: v for k, v in _part.items() if k not in ("size", "at", "turn", "points")} | {"form": {"type": "string", "enum": _LINES}, "path": {**_part["path"], "minItems": 2}},
             ["id", "form", "path", "color", "finish"])
BUILD_SCHEMA = _obj({"parts": {**_arr({"anyOf": [_solid, _line]}, MAX_PARTS), "minItems": 1}}, ["parts"])
_two = {"type": "array", "items": _n, "minItems": 2, "maxItems": 2}
DESCRIBE_SCHEMA = _obj({"same_as": _s, "body": {"type": "string", "enum": list(kinds.BODIES)}, "size": _xyz, "color": _s, "finish": {"type": "string", "enum": kinds.FINISH}, "on": {"type": "string", "enum": kinds.WHERE},
                        "parts": _arr(_obj({"name": _s, "type": {"type": "string", "enum": list(kinds.TYPES)}, "side": {"type": "string", "enum": kinds.SIDE}, "at": _two, "size": _two, "color": _s, "behind": _s, "text": _str(16)},
                                           ["name", "type", "side", "at", "size"]), 12)}, ["same_as", "body", "size", "color", "finish", "on", "parts"])
CHANGE_SCHEMA = _obj({"change": {**_arr(_obj(_part, ["id"]), MAX_PARTS), "minItems": 1}, "gone": _arr(_s, MAX_PARTS)}, ["change"])
FOLD_SCHEMA = _obj({"folds": _arr(_obj({"from": {"type": "string", "enum": [*CORNERS, *EDGES]}, "to": {"type": "string", "enum": PLACES},
                                         "layer": {"type": "string", "enum": ["all", "top"]}, "stands": {"type": "boolean"}}, ["from", "to"]), 4),
                    "unfold": {"type": "boolean"}, "turn_over": {"type": "boolean"}, "other": {"type": "boolean"}}, [])


# ---------------------------------------------------------------- the four things the model is asked

MAX_OBJECTS, MAX_STEPS = 10, 10
UNUSABLE = "\nYour last answer could not be used: nothing changed, or it was not complete."
BLANK = re.compile(r"<<(\w+)>>")


@cache
def asks() -> dict[str, dict]:
    """Every prompt with <<blanks>> for what differs from one tutorial to the next, how long each may be, and the form of the answer.
    The website's writer (writer/) holds a copy and fills in the blanks itself: it can't be made to ask the model anything else."""
    def ask(prompt, schema, tokens, longest, again=UNUSABLE, **known):
        return {"prompt": prompt.format(**known, **{k: f"<<{k}>>" for k in longest}), "again": again, "schema": schema, "tokens": tokens, "longest": longest}
    return {
        "plan": ask(PLAN, plan_schema(MAX_OBJECTS, MAX_STEPS), 2800, {"message": 500, "parts": 900}, "\nYour last answer stopped too early. Give every step, from the start to the finished result.",
                    max_objects=MAX_OBJECTS, max_steps=MAX_STEPS, shapes=", ".join(FITS), actions="; ".join(f"{k} ({v})" for k, v in ACTIONS.items()),
                    results="; ".join(f"{k} ({v})" for k, v in RESULTS.items())),
        "build": ask(BUILD, BUILD_SCHEMA, 1500, {"name": 40, "title": 80, "color": 60, "others": 400, "looks": 5000}, max_parts=10, finishes=", ".join(FINISHES)),
        "describe": ask(DESCRIBE, DESCRIBE_SCHEMA, 1100, {"name": 40, "title": 80, "color": 60, "others": 300, "looks": 2400}, things=", ".join(k.replace("_", " ") for k, t in things.THINGS.items() if k not in things.SMALL),
                        bodies="; ".join(f"{k} ({v})" for k, v in kinds.BODIES.items()), finishes=", ".join(kinds.FINISH), where=", ".join(kinds.WHERE), types=", ".join(kinds.TYPES), sides=", ".join(kinds.SIDE)),
        "change": ask(CHANGE, CHANGE_SCHEMA, 1500, {"name": 40, "title": 80, "parts": 9000, "say": 200, "shows": 300, "least": 5}),
        "fold": ask(FOLD, FOLD_SCHEMA, 250, {"name": 40, "shape": 20, "w": 4, "d": 4, "before": 2200, "say": 200, "shows": 300}, starts=", ".join([*CORNERS, *EDGES]), ends=", ".join(PLACES)),
    }


def filled(ask: dict) -> str:
    """The prompt for {"ask": name, "blanks": {...}, "again": True after an answer that was no use}. writer/src/index.js does the same."""
    a = asks()[ask["ask"]]
    return BLANK.sub(lambda m: str(ask["blanks"].get(m[1], ""))[:a["longest"][m[1]]], a["prompt"]) + (a["again"] if ask.get("again") else "")


# ---------------------------------------------------------------- talking to the model

def backend() -> str | None:
    """Which model answers open requests: "gemini", "server" (SHOWME_LLM_URL), or None."""
    return "gemini" if os.environ.get("GEMINI_API_KEY") else "server" if os.environ.get("SHOWME_LLM_URL") else None


def _gemini(prompt: str, schema: dict) -> str:
    import httpx
    model = os.environ.get("SHOWME_GEMINI_MODEL", "gemini-flash-latest")

    def up(s):                       # Gemini's schema dialect: type names in capitals
        return {k: v.upper() if k == "type" and isinstance(v, str) else {n: up(x) for n, x in v.items()} if k == "properties" else up(v) if isinstance(v, dict)
                else [up(x) for x in v] if k == "anyOf" else v
                for k, v in s.items() if k not in ("maxLength", "minLength")}
    r = httpx.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent", timeout=90,
                   headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
                   json={"contents": [{"parts": [{"text": prompt}]}],
                         "generationConfig": {"responseMimeType": "application/json", "responseSchema": up(schema), "temperature": 0.3}})
    r.raise_for_status()
    return r.json()["candidates"][0]["content"]["parts"][0]["text"]


_way: dict[str, int] = {}                          # server -> which of the ways below it understood


def _server(prompt: str, schema: dict) -> str:
    import httpx
    url, key = os.environ["SHOWME_LLM_URL"].rstrip("/") + "/chat/completions", os.environ.get("SHOWME_LLM_KEY")
    body = {"model": os.environ.get("SHOWME_LLM_MODEL", "local"), "temperature": 0.3, "max_tokens": next((a["tokens"] for a in asks().values() if a["schema"] == schema), 1500),
            "messages": [{"role": "user", "content": prompt}]}
    # servers differ in how they take a schema: the OpenAI way, llama-cpp-python's, or none
    forms = [{"type": "json_schema", "json_schema": {"name": "answer", "schema": schema}}, {"type": "json_object", "schema": schema}, {"type": "json_object"}]
    forms = forms[_way.get(url, 0):]
    for i, f in enumerate(forms):
        r = httpx.post(url, json={**body, "response_format": f}, headers={"authorization": f"Bearer {key}"} if key else {},
                       timeout=float(os.environ.get("SHOWME_LLM_TIMEOUT") or 900))      # a model on a laptop takes minutes
        if r.status_code in (400, 422, 500, 501) and i < len(forms) - 1:
            continue
        r.raise_for_status()
        _way[url] = _way.get(url, 0) + i
        return r.json()["choices"][0]["message"]["content"]


def call(prompt: str, schema: dict) -> dict:
    return read((_gemini if backend() == "gemini" else _server)(prompt, schema))


def read(text: str) -> dict:
    a, b = text.find("{"), text.rfind("}")            # some models wrap their JSON in a code block
    return json.loads(text[a:b + 1])


# ---------------------------------------------------------------- putting the plan right

def slug(s) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(s or "").lower()).strip("_")[:24]


def _words(s: str) -> set[str]:
    w = set(re.findall(r"[a-z]+", str(s).lower()))
    return w | {x[:-1] for x in w if x.endswith("s")} | {x[:-2] for x in w if x.endswith("es")}


# names whose last word would mislead
ODD = [(r"\b(drain|drip|oil|litter|dust|bed|roasting|baking) ?pan|\b(tool|fuse|letter|post|gear|glove|junction) ?box|\btea ?bags?\b|\btea ?pot|\b(hand|bin|sleeping|sand)[ -]?bag|\bglue stick|\blip ?brush|\bcup ?cake|\begg ?(box|carton)|\bpancake mix", None),
       (r"\b(plant|flower) ?pot", "planter"), (r"\b(frying|saute) ?pan|\bskillet", "fryingpan"), (r"\bwatering can", None)]


def fits(name: str, shape: str) -> bool:
    """Is this library model a fair picture of a thing with this name? "Shirt collar" is no "box"; "olive oil" is a "bottle"."""
    odd = [s for pat, s in ODD if re.search(pat, name.lower())]
    return shape in odd if odd else bool(_words(name) & FITS.get(shape, set()))


def library_shape(name: str) -> str | None:
    """The library model for a name, going by its last word: "ripe avocado" is a round fruit, "avocado oil" is a bottle."""
    for pat, shape in ODD:
        if re.search(pat, name.lower()):
            return shape
    words = re.findall(r"[a-z]+", re.sub(r"\b(of|for|with|in)\b.*", "", name.lower()))
    last = _words(words[-1]) if words else set()
    return next((k for k, v in FITS.items() if last & {k}), None) or next((k for k, v in FITS.items() if last & v), None)


FIXES = re.compile(r"\b(wrap|put|stretch|slip|loop|secure|attach|fit|stick|fasten|hold|clip|clamp|tape|cover|lay)\b")
RUBBED = re.compile(r"\b(rub|scrub|brush|comb|massage|polish|coat|apply|spread|smear|scrape|sand|clean|wipe|dab|paint|buff|work)\b")
STROKED = r"\b(slid|draw|pull|drag|run|glid|strok|sweep|mov|pass)\w*\b[^.;]*\b(across|along|over)\b|\b(slid|strok|sharpen|hon)ing\b"
RUBBED_ON = re.compile(STROKED + r"|\b(rub|scrub|brush|comb|massage|polish|apply|spread|smear|dab|buff|wipe|scrape|sand|lubricate|grease|oil)\b")
A_DROP = re.compile(r"\b(drops?|dabs?|dollop|blob|bit|little|(small|tiny) amount) of\b|\b(fingers?|finger ?tips?|palms?)\b")
BESIDE = re.compile(r"\b(under|underneath|beneath|below|in front of|next to|beside|on the (floor|ground))\b")
SET_DOWN = re.compile(r"\b(lay|put|place|set|leave)\b[^.;]*\b(on (the|a|your) (table|floor|worktop|counter|bench|ground|towel|cloth)|aside|to (one|the) side)\b")
LAID = re.compile(r"\b(towel|cloth|tray|bucket|bowl|basin|newspaper|sheet|mat|pan)\b")
IN_USE = re.compile(r"\b(sit|ride|roll it|switch (it |the [a-z]+ )?on|turn it on|power|start it|height|test|try)\b")
ROLLS = re.compile(r"\b(bandages?|gauze|tape|wrap|cling ?film|foil|twine|string|cord|rope|wire|ribbon|strap|yarn|dressing|teflon|ptfe|insulation|elastic|rubber band)\b")
WRAPS = re.compile(r"\b(wrap|wind|wound|bind|coil|overlap)\w*\b|\bfigure[- ](8|eight)\b|\b(a)?round (the|your|its?)\b|\blayers?\b")
STROKES = re.compile(r"^(\w+ly )?(rub|scrub|brush|comb|massage|polish|wipe|buff|dust)\b")
CROSSES = re.compile(r"\b(left|right)\b[^.;]*?\bover\b")
WORN = re.compile(r"\b(?:put on|wear|pull on|take off|remove) (?:the |your |a pair of |some )*((?:[a-z]+ ){0,2}(?:gloves?|goggles|glasses|mask|apron|helmet|boots))\b(?! (?:box|compartment))")
BY_ITSELF = re.compile(r"\b(hose|cable|cord|pipe|wire|line|tubing|cover|lead)s?$")
NEW_OR_OLD = re.compile(r"(the |my )?(old|new|worn|broken|damaged|replacement|spare|faulty) ")
JOINED = re.compile(r"(?:\w+ly )?(?:attach|connect|clip|clamp|hook|fasten|plug|secure) (?:the |a |one |your |other )*([a-z ]+?) (?:to|onto|on|into|in|over)\b")
SEWN = re.compile(r"\b(stitch|sew|hem|darn)")
BRINGS = re.compile(r"\b(screwdriver|wrench|spanner|pliers|key|drill|hammer|mallet|tweezers|tool|hook|corkscrew|lever|crowbar|pry ?bar|spudger|chisel)\b")          # what the hand does it with, not what is put there


def _part_of(o: dict, s: dict, action: str, part: str | None, uses: list[str], objects: dict) -> str | None:
    """The part of a built thing that a step is about, as its parts are called."""
    said = str(s.get("part") or "")
    if not o.get("thing"):                                    # not built yet: what the model calls it, always the same way
        name = slug(re.sub(r"\b(the|whole|entire|its)\b", "", said))
        name = None if not name or name == o["id"] or _words(said) >= _words(o["name"]) else name
        known = o.setdefault("wanted", [])
        name = things.match(known, name) or name if name else None
        if name and name not in known:
            known.append(name)
        return name
    parts, joints = [slug(n) for n in things.names(o["thing"])], things.make(o["thing"])[1]
    if said and things.FILTH.search(said.lower()) and not part and not LEFTOVER.search(o["name"].lower()):
        part = _filth(o, said)
    elif said and _words(said) - _words(o["name"]):
        part = things.match(parts, said) or part
    part = part or things.spoken(parts, str(s.get("say") or ""))
    if action == "press" and (m := re.search(r"\buntil (?:the |it's |its )?([\w ]+?) (?:pops?|comes?|springs?|slides?|clicks?) (?:out|open|up|free)\b", str(s.get("say") or "").lower())) and (p := things.spoken(parts, m[1])):
        return slug(p)                                        # "push the pin in until the tray pops out": it is the tray that moves
    if action in ("pour", "sprinkle", "scoop", "stir") and (into := re.search(r"\b(?:into|in|over|onto) (.*)", str(s.get("say") or "").lower())):
        part = slug(things.spoken(parts, into[1]) or "") or part                          # "scoop the rice into the inner pot"
    if action == "twist" and part and s.get("result") in (None, "", "other") and (nut := things.spoken([p for p in parts if re.search(r"nut|screw|bolt", p)], str(s.get("say") or ""))):
        part = slug(nut)                                                                  # "the slip nut on the trap"
    if action == "twist" and part and (not uses or BRINGS.search(objects[uses[0]]["name"].lower())) and not any(n in joints.get(part, {}) for n in ("turned",)):
        part = things.fasteners(parts, joints, part) or part                              # "unscrew the cover" is about its screws
    return part if part != o["thing"] or part in ("door", "gate", "tyre", "shelf", "handle", "drain", "trap") else None


def _under(o: dict, say: str, steps: list[dict]) -> str | None:
    """What the dirt lies on: the part the sentence names besides it, or the one before."""
    here = things.spoken([slug(n) for n in things.names(o["thing"])], say) if o.get("thing") else None
    return here or next((s["at"] for s in reversed(steps) if s["target"] == o["id"] and s.get("at") and s["at"] not in o["dirt"]), None)


def sheet_like(name: str) -> bool:
    return bool(_SHEET.search(name.lower())) and not things.find(name)


def _find(ref, objects: dict) -> str | None:
    """The object a step means: by its name, or by the word it shares with one ("the paper" for "sheet of paper")."""
    i = slug(ref)
    if not i or i in objects:
        return i or None
    w = _words(i.replace("_", " ")) - {"the", "a", "of", "end", "side", "piece"}
    best = max(objects, key=lambda k: len(w & _words(objects[k]["name"])), default=None)
    return best if best and w & _words(objects[best]["name"]) else None


# Library models that are never a part of a bigger thing, however they are called: a "brush" is not the vacuum cleaner's.
HANDHELD = {"brush", "towel", "knife", "scissors", "spoon", "spatula", "glue", "spool", "needle", "hammer", "nail", "screwdriver", "wrench", "pencil", "sandpaper", "scraper", "bottle", "jar", "jug",
            "bag", "sack", "box", "tub", "dropper", "packet", "pump", "plunger", "shaker", "bowl", "pan", "pot"}
EITHER = {"mug", "bag", "oven", "plate", "kettle"}                                                # drawn from parts when it is what gets repaired
AT_THE_STOVE = {"kettle", "oven", "microwave", "toaster", "blender", "fridge", "bucket", "funnel"}
FROM_THE_LIBRARY = {"mug", "gas_stove", "measuring_cup", "ceiling_light", "broom", "cardboard_box"}                      # good enough there, or better: it has a flame, it pours
COOKS = things.FOOD | {"rice_cooker", "air_fryer", "stand_mixer", "coffee_machine", "bbq", "gas_stove", "baking_tray", "grater", "rolling_pin", "peeler", "can_opener", "kitchen_scales", "ice_maker", "water_dispenser", "sous_vide", "campfire", "sink_unit", "wine_bottle", "corkscrew", "waffle_maker"}      # and what the library has no model of
PEELED = re.compile(r"\b(peel|skin|rind|zest|stone|pit|cheek|stem|outer layer)")
NEW = re.compile(r"\b(new|replacement|spare|fresh)\b")
LEFTOVER = re.compile(r"\b(old|dried|excess|residue|leftover|dead)\b")
PAIR = re.compile(r"\b(dead|flat|good|donor|working|charged|first|second|left|right|front|rear|big|small|large|empty|full|clean|dirty|red|black|blue|green|white|other)\b")
GROUND = {"table", "floorboards", "wall", "carpet"}


def borrowed(key: str, name: str, parts: list[str]) -> bool:
    """Does this name only borrow the looks of a small ready-made thing? It is called something else, and the steps work on parts of it
    of which the ready-made thing has none: a lip balm has a cap and a base to twist, a candle hasn't."""
    said = [p for p in parts if p.strip()]
    return bool(things.THINGS[key]["tool"] and said and not _words(name) & _words(key.replace("_", " ")) and not any(things.match(things.names(key), p) or _words(p) & _words(name) for p in said))


def cast(plan: dict, message: str) -> tuple[dict[str, dict], dict[str, tuple]]:
    """What the plan's names stand for: its things by id, and {name: (thing, part, is it a new one)}. "Bike chain" next to
    "bicycle" is a part of it, and so is "new cylinder" next to "office chair"."""
    objects, cooking = {}, plan.get("kind") == "cooking"
    about = [] if cooking else things.mentioned(message)
    for o in plan.get("objects") or []:
        if isinstance(o, dict) and (oid := slug(o.get("name") or o.get("id"))) and oid not in objects:
            shape, name = str(o.get("shape", "custom")).lower(), str(o.get("name") or oid.replace("_", " "))
            shape, said = shape if fits(name, shape) else library_shape(name) or "custom", name
            if re.search(r"\bsous ?vide|\bimmersion circ", message.lower()) and re.fullmatch(r"((the|cooking|heating) )?(stick|machine|device|circulator|cooker|wand|heater)", name.lower().strip()):
                said, name = name, "sous vide stick"
            if things.find(name) is None and (full := NEW_OR_OLD.sub("", name.lower()).strip()) != name.lower() and " " not in full and (known := things.called(things.in_full(full, message))):
                name = f"{name.split()[0]} {things.in_full(full, message)}"              # "old cover", in "change a duvet cover"
                shape = "custom" if known not in things.SMALL else shape
            key = things.find(things.in_full(name, message)) if things.find(name) else None
            if key in things.PRODUCE and shape == "round" and any(isinstance(x, dict) and slug(x.get("target")) == oid and PEELED.search(str(x.get("say")).lower()) and x.get("action") in ("change", "remove", "cut", "open") for x in plan.get("steps") or []):
                shape = "custom"                                                         # what is peeled has a skin
            if key in ("fruit", "glass_jar"):
                shape = "custom"
            own = things.called(name.lower().strip())                                     # "rice cooker" is one, and not a cooker
            worked = " ".join(f"{x.get('part')} {x.get('say')}" for x in plan.get("steps") or [] if isinstance(x, dict) and slug(x.get("target")) == oid)
            meant = next((other for pat, other in things.VARIANTS.get(key, ()) if re.search(pat, f"{name} {message} {worked}".lower())), key)
            if key == "shoe" and o.get("as") == "lace_shoe":
                meant = "lace_shoe"                                                      # see _laced
            if meant is None:
                about = [k for k in about if k != key]
            key = meant
            if key == "bag" and re.fullmatch(r"((the|a|old|new|full|empty|used|spare|fresh|clean|paper|plastic|dust|vacuum|cleaner|bin|rubbish|shopping) )*bags?", name.lower()):
                key, own, shape = None, None, "bag"                                                  # any bag, and not one for the back
                about = [k for k in about if k != "bag"]
            if key == "wine_bottle" and not re.search(r"\b(un)?cork|\bfoil|\bopen", " ".join([message, *(str(x.get("say")) for x in plan.get("steps") or [] if isinstance(x, dict))]).lower()):
                key, own, shape = None, None, "bottle"                                               # only poured from
                about = [k for k in about if k != "wine_bottle"]
            if key == "soap_bar" and (re.search(r"\b(liquid|dish|washing[- ]up|soapy) ?(soap|water|liquid)\b", name.lower())
                                      or re.search(r"\b(drops?|squirts?|pumps?|squeeze|pour) (of |some |a little |the )*([a-z]+ )?soap\b", " ".join(str(x.get("say")) for x in plan.get("steps") or [] if isinstance(x, dict)).lower())):
                key, own, shape = None, None, "bottle"                                               # soap that is poured is no bar
            if key and borrowed(key, name, [str(x.get("part") or "") for x in plan.get("steps") or [] if isinstance(x, dict) and slug(x.get("target")) == oid]):
                key = own = None
            if shape == "bottle" and re.search(r"\bsoap\b", name.lower()) and re.search(r"\b(bar of soap|soap bar|the bar)\b", worked + " ".join(str(x.get("say")) for x in plan.get("steps") or [] if isinstance(x, dict)).lower()):
                shape = "custom"                                                                     # soap comes in a bottle, unless they rub with the bar
            if key == "bucket" and "bowl" in name.lower():
                key, shape = None, "bowl"
            if own and own not in FROM_THE_LIBRARY | things.FOOD and " " in name.strip() and shape != "custom" and (not cooking or own in COOKS):
                shape = "custom"
            if key and (key not in AT_THE_STOVE and not (key in COOKS and shape == "custom") if cooking else shape != "custom" and (key not in EITHER or key not in about or not any(isinstance(x, dict) and slug(x.get("target")) == oid for x in plan.get("steps") or []))):
                key = None
            objects[oid] = {"id": oid, "name": said, "shape": shape, "color": o.get("color"), "looks": {}, **({"thing": key} if key else {})}
    for o in objects.values():                                # "old blade", next to a saw that has one, is no knife
        if o.get("thing") == "knife_tool" and re.fullmatch(r"((the|old|new|worn|dull|sharp|spare|replacement|round|saw|mower|metal) )*blades?", o["name"].lower()) \
                and any(h.get("thing") not in (None, "knife_tool") and things.match(things.names(h["thing"]), "blade", sure=True) for h in objects.values()):
            del o["thing"]
            o["shape"] = "custom"
    if not re.search(ON_A_WALL, " ".join([message, *(str(x.get("say")) for x in plan.get("steps") or [] if isinstance(x, dict))]).lower()):
        for o in objects.values():                            # a wall to hang something on is no wall to repair
            if o.get("thing") == "wall":
                o["shape"] = "wall"
                del o["thing"]
        about = [k for k in about if k != "wall"]
    steps = [x for x in plan.get("steps") or [] if isinstance(x, dict)]
    for key in about:                                         # asked about a laptop, and only its fan and its screws are listed
        loose = [o for o in objects.values() if things.match(things.names(key), o["name"], sure=True)]
        named = any(things.find(str(x.get("target") or "").replace("_", " ")) == key for x in steps)             # worked on in the steps, and not on the list
        if any(things.find(o["name"]) == key and o["shape"] != "custom" for o in objects.values()):
            continue                                          # it is there, as one of the library's
        if not any(o.get("thing") == key for o in objects.values()) and (named or (loose or not objects) and not any(sheet_like(o["name"]) for o in objects.values())):
            objects = {key: {"id": key, "name": key.replace("_", " "), "shape": "custom", "color": "", "looks": {}, "thing": key}, **objects} if key not in objects else objects
        for o in objects.values():                            # "sink", and what is taken apart is the tap in it
            if not any(q.get("thing") == key for q in objects.values()) and not o.get("thing") and o["shape"] not in HANDHELD and not sheet_like(o["name"]) \
                    and len({p for x in steps if slug(x.get("target")) == o["id"] and (p := things.match(things.names(key), str(x.get("part") or ""), sure=True))}) > 1:
                o["thing"] = key

    for o in objects.values():                                # the sink, and it is the pipe under it that is taken apart
        if o["shape"] == "sink" and not o.get("thing") and sum(bool(PIPEWORK.search(f"{x.get('part')} {x.get('say')}".lower())) for x in steps) > 1:
            o["thing"], o["shape"] = "trap", "custom"

    if any(o["shape"] in ("pot", "planter") or re.search(r"\b(pot|planter|container)$", o["name"].lower()) for o in objects.values()):
        for o in objects.values():                            # what it stands in is on the list, so it doesn't bring a pot of its own
            if o.get("thing") in ("seedling", "cactus") or o.get("thing") == "orchid" and not any(slug(x.get("part")) == "pot" and slug(x.get("target")) == o["id"] for x in steps):
                o["bare"] = True
                pot = next((h["id"] for h in objects.values() if h["shape"] == "planter"), None)
                if o["thing"] == "orchid" and pot and not any(o["id"] in [slug(x.get("target")), *map(slug, x.get("uses") or [])] and x.get("action") in ("remove", "place", "insert") for x in steps):
                    o["on"] = f"{pot}.main"                   # it grows in that pot from the start, and moves with it

    def inner(o):                                             # "old lock", next to a door
        return NEW_OR_OLD.match(o["name"].lower()) and any(h is not o and h.get("thing") not in (None, o["thing"]) and things.match(things.names(h["thing"]), o["name"], sure=True) for h in objects.values())

    def bulk(o):                                              # the thing it is all about: asked for, or worked on most, and not named after a part of it
        return (bool(inner(o)), about.index(o["thing"]) if o["thing"] in about else 99, bool(things.match(things.names(o["thing"]), o["name"], sure=True)), -sum(slug(x.get("target")) == o["id"] for x in steps))
    hosts = sorted((o for o in objects.values() if o.get("thing") and o["thing"] not in things.SMALL and not things.THINGS[o["thing"]]["tool"]), key=bulk)
    stands = {}
    for o in objects.values():
        stands[o["id"]] = (o["id"], None, False)
        tool = o.get("thing") and things.THINGS[o["thing"]]["tool"] and o["thing"] not in things.SMALL | {"paperclip", "clamp", "swab"}
        if o.get("thing") == "remote" and any(slug(x.get("target")) == o["id"] and re.search(r"batter|compartment|\bcover\b", f"{x.get('part')} {x.get('say')}".lower()) for x in steps):
            continue                                          # taken apart itself: not the one that hangs next to the AC
        for h in hosts:
            if h is o:
                break                                         # only a part of something that matters more
            if h["thing"] == "lined_bin" and re.search(r"\b(bag|liner)s?$", o["name"].lower()) and not o.get("thing"):
                stands[o["id"]] = (h["id"], "bag", bool(NEW.search(o["name"].lower())))   # the full one in it, and the one that goes in next
                break
            parts = things.names(h["thing"])
            new = bool(NEW.search(o["name"].lower()))
            if o.get("thing") == h["thing"] in ("duvet_cover", "pillowcase", "pillow") and slug(o["name"]) != slug(h["name"]):
                continue                                      # the old cover and the new one
            if o.get("thing") == h["thing"] and PAIR.search(o["name"].lower()) and PAIR.search(h["name"].lower()) and slug(o["name"]) != slug(h["name"]):
                continue                                      # the dead battery and the good one
            if o.get("thing") == h["thing"] and not new:                                  # the same thing under two names
                part = things.match(parts, o["name"])
                stands[o["id"]] = (h["id"], slug(part) if part and part != h["thing"].replace("_", " ") else None, False)
                break
            exact = " " in o["name"].strip() and slug(o["name"]) in map(slug, parts)     # a "water tank" is the coffee machine's, a "brush" may be any
            if tool or o.get("thing") == "garden_bed" or o["shape"] in HANDHELD and not exact or things.IMPLEMENT.search(o["name"].lower()) and not o.get("thing"):
                continue
            if h.get("thing") not in about and o.get("thing") != h["thing"] and not new and any(o["id"] in map(slug, x.get("uses") or []) and slug(x.get("target")) in objects and slug(x.get("target")) not in (h["id"], o["id"]) for x in steps):
                continue                                      # the lid of the cage is not the lid of the bottle that hangs in it
            if BY_ITSELF.search(o["name"].lower()) and not _words(o["name"]) & _words(things.match(parts, o["name"], sure=True) or ""):
                continue                                      # a garden hose is not the drain pipe of what it is held at
            if part := things.match(parts, o["name"], sure=True) or (o.get("thing") and things.match(parts, o["thing"], sure=True)):
                stands[o["id"]] = (h["id"], slug(part), new)
                break
            if things.FILTH.search(o["name"].lower()):
                stands[o["id"]] = (h["id"], _filth(h, o["name"]), False)
                break
        if o["shape"] in HANDHELD and hosts and LEFTOVER.search(o["name"].lower()) and things.FILTH.search(o["name"].lower()):
            stands[o["id"]] = (hosts[0]["id"], _filth(hosts[0], o["name"]), False)        # "old glue" is not the glue that is put on
    for o in list(objects.values()):
        _, part, _ = stands[o["id"]]
        if part is None and stands[o["id"]][0] == o["id"] and o.get("thing") in GROUND and o["thing"] not in about:
            stands[o["id"]] = (None, None, False)                                         # the table it is done on is there anyway
    return {k: o for k, o in objects.items() if stands[k][0] == k}, stands


def _filth(host: dict, name: str) -> str:
    """The name of some dirt on a thing: one it has, or one that is put on it when it is built (things.dirt)."""
    own = things.match(things.names(host["thing"]), name, sure=True)
    if own:
        return slug(own)
    kind = slug(things.FILTH.search(name.lower())[1])
    host.setdefault("dirt", {}).setdefault(kind, None)
    return kind


# What the words of a step say has happened, for when the model doesn't. The first that fits counts.
_whole = r"(it|the [\w ]+?|your [\w ]+?)"
SAID = [(r, re.compile(p)) for r, p in [
    ("", r"\b(open and (close|shut)|in and out|back and forth|up and down|side to side|wiggle|jiggle|test)\b"),
    ("upright", rf"\bright (way|side) up\b|\bupright\b|\bback (on|onto) (its (feet|wheels|legs|base)|the (feet|wheels|legs))\b|\b(turn|flip|stand|roll)\w* {_whole} back\b"),
    ("side", r"\bon(to)? (its|one) side\b"),
    ("over", rf"\b(upside[- ]down|face[- ]down|on(to)? (its|the) (back|head|seat|top|saddle|handlebars?))\b|\b(turn|flip|roll|tip)\w* {_whole} over\b|\b(turn|flip) over\b"),
    ("out", r"\b(pull|slide|draw|ease)\w*\b[\w ]*\b(partly|halfway|part way|slightly|a little)\b[\w ]*\bout\b|\bextend\b"),
    ("off", (r"^(\w+ly )?(remove|detach|unscrew|disconnect|unclip|unhook|unplug|undo|peel|pry|prise)\b|\b(take|pull|slide|lift|pop|pry|prise|peel|ease|work|knock|tap|hit|twist|snap|come|drop|fall)s?\b[^.;]*?\b"
            r"(off|free|away|apart|aside|out of|out completely|completely out)\b|\b(take|lift|pull|pop|drop|fall|come|slide)s?\b[\w ]*\bout\b|"
            r"\b(slide|push|move) (the|its) [\w ]*?(cover|lid|panel|hatch)\b[^.;]*\b(to(wards?)? the (edge|side|left|right)|to (reveal|expose|reach|see))\b")),
    ("on", (r"^(\w+ly )?(replace|reattach|refit|reinstall|reinsert|reconnect|attach|install|insert|fit|mount|hang)\b|\b(put|place|set|fit|slide|push|press|snap|clip|screw|slot|thread|loop|hook|align|lower|pop|hold)\b[^.;]*?\b"
            r"(back|on|onto|into|in place|in position)\b")),
    ("closed", r"\b(close|shut|zip up|latch)\b"),
    ("open", r"\b(open|unzip|unfasten|unlatch)\b"),
    ("in", r"\b(push|slide|press)\w*\b[\w ]*\b(in|inside|home)\b"),
    ("up", r"\b(lift|raise|pull|slide|move|push)\w*\b[^.;]*\bup(wards?)?\b|^(\w+ly )?(lift|raise)\b"),
    ("down", r"\b(lower|push|press|pull|slide|move|drop)\w*\b[^.;]*\bdown(wards?)?\b|^(\w+ly )?lower\b"),
    ("turned", r"\b(turn|twist|rotate|spin|loosen|tighten|crank|wind|adjust)\w*\b"),
]]
SAID_UPRIGHT = SAID[1][1]
ON_A_WALL = r"\b(cracks?|paint\w*|plaster\w*|filler|fill|patch|wallpaper|skirting|stains?|scuffs?|mou?ld|dents?|damp|peeling)\b"
# What each action can bring about on a thing that is built. The rest is a slip of the model's.
WHOLE = {"over", "side", "upright"}
CAN = {"remove": {"off", "gone", "out", "open", "up"}, "open": {"open", "off", "out", "up", "turned"}, "flip": {*WHOLE, "open"}, "twist": {"turned", "off", "on"}, "press": {"in", "closed", "down", "on"},
       "insert": {"on", "in", "closed", "down"}, "place": {"on", "in", "closed", "down", *WHOLE}, "hit": {"off", "out", "in", "down", "on"}, "wipe": {"gone"}, "spray": {"gone"}, "cut": {"off", "gone", "other"},
       "change": set(RESULTS)}
AS_A_RULE = {"remove": "off", "open": "open", "flip": "over", "twist": "turned", "insert": "on"}


def result_of(s: dict, action: str, part: str | None, off: bool, dirty: bool) -> str | None:
    """Which of moves.RESULTS a step brings about, or None. ``off``: the part has been taken off by now."""
    say, can, given = str(s.get("say") or "").lower(), CAN.get(action, set()), s.get("result")
    if (said_ := part or slug(s.get("part"))) and HANGS.search(said_) and (given == "upright" or re.search(r"\bupright\b", say)):
        return None                                           # a hose held upright: the vacuum it came off stays as it stands
    if dirty:
        return "gone" if action in ("remove", "wipe", "spray", "change", "cut", "press") else None
    if action == "twist":
        tight = s.get("direction") == "clockwise" or re.search(r"\b(tighten|screw (it|them|the))\b", say)
        if off:
            return "on" if tight or given == "on" else None
        if re.search(r"\b(unscrew|remove|undo|take)\b|\buntil (it|they|the [\w ]+?) (comes?|drops?|falls?|is|are) (off|out|free|loose enough)", say) or (given == "off" and not re.search(r"\bloosen\b", say)):
            return "off"
        return "turned"
    said = next((r for r, p in SAID if p.search(say) and (r or not (given in WHOLE or action == "flip"))), None)       # "put it upright and test it"
    if said in WHOLE and part and given in can & {"on", "in", "off", "out", "open", "closed"}:
        said = given                                          # "back onto the seat" is about the part, not the chair
    if {said, given} == {"over", "side"}:
        return said                                           # "face down" is not on its side
    if action == "press" and given in ("off", "out") and re.search(r"\b(release|eject|pops?|free|comes? (out|off))\b", say):
        return "off"
    if said == "":
        return None                                           # tried out, and left as it is
    if off and "on" in can and said in (None, "on", "in", "down", "closed") and given in (None, "on", "in", "closed", "down") and not RUBBED.search(say):
        return "on"
    if given == "other" and said in can and not (off and said in ("off", "out")):
        return "on" if off and said in ("on", "in", "closed") else said                       # the exact move, not one the model describes
    if given in can and given not in ("other", "gone") and not (given == "on" and said in can and said not in ("on", "closed", "in")):
        return given
    if given == "other" and "other" in can and str(s.get("becomes") or "").strip():
        if action == "change" and s.get("uses") and (STROKES.search(say) or (part or re.search(STROKED, say)) and RUBBED_ON.search(say)):
            return None                                       # graphite on a zip: it is the rubbing that shows it
        return "on" if off and said == "on" else "other"
    if said == "on" and not off and "in" in can and re.search(r"\b(push|slide|press)", say):
        return "in"
    if said in can:
        return said
    return AS_A_RULE.get(action) if (given is None or given not in can) and not (action == "insert" and RUBBED.search(say)) else None


PUTS = r"\b(?:put|place|guide|slip|loop|thread|insert|fit|push|slide|hook|feed|lay|lower|set|press|screw|hang|lift)"


HANGS = re.compile(r"(hose|cable|cord|lace|bag|pipe|tube)$")


def _moved(parts: list[str], say: str, part: str | None) -> str | None:
    """"Place the chain onto the chainring" is about the chain, also when the model names the place it goes to."""
    m = re.search(PUTS + r"\b(?P<what>(?:(?!" + PUTS + r")[^.;])*?)\b(?:onto|into|on|in|through|over|around|under|against)\b(?P<where>.*)", say.lower())
    if not m:
        return None
    what = things.spoken(parts, m["what"]) or (things.spoken(parts, say[:m.start()]) if re.search(r"\b(it|them)\b", m["what"]) else None)
    return slug(what) if what and slug(things.spoken(parts, m["where"]) or "") == part else None


# What a sentence says is taken off, or put on: the words between "remove the" and "from the phone".
_ITS = r"(?: (?:off|out|away|up|back))? (?:(?:the|a|an|your|its|any|all|both|each|every|one|two|three|four|old|new|worn|broken|dirty|clean|small|large|loose),? )*(?P<what>[a-z][a-z'-]*(?: [a-z'-]+)*?)" \
       r"(?= (?:from|off|out|away|to|by|with|using|until|and|so|before|if|on|onto|in|into|at|of|over|under|that|which|back|straight|up|down|upwards?|downwards?|towards?|through|against|around|sideways|\w+ly)\b|[^a-z' -]|$)"
_DOES = r"(?:^|[,;.] |\b(?:and|then|to) )(?:\w+ly )?(?:"
OFF_COMES = re.compile(_DOES + "remove|detach|take|lift|pull|slide|peel|slip|unclip|unhook|undo|unscrew|pop|ease|pry|prise|strip|unwrap|draw|disconnect|unplug|unfasten)" + _ITS)
ON_GOES = re.compile(_DOES + "put|place|lay|submerge|immerse|dip|drop|hang|slide|slip|snap|fit|refit|attach|reattach|replace|reinstall|clip|push|press|pop|insert|install|return|lower|set|screw|wrap)" + _ITS)
NO_NAME = re.compile(r"\b(it|them|this|that|these|those|both|everything|all|parts?|pieces?|things?|ends?|edges?|sides?|tops?|bottoms?|corners?|tips?|middle|half|heel|rest|old|new|down|up|straight|upwards?|hard|gently|apart|open|free|loose|clear)$")      # says too little to go by
HOLDS = re.compile(r"\b(screws?|bolts?|nuts?|clips?|tabs?|latch(es)?|catch(es)?|clasps?|fasteners?)$")         # undone, and what they hold comes off
COVERS = re.compile(r"\b(cases?|covers?|caps?|sleeves?|guards?|wrappers?|pouch(es)?|box(es)?|bags?|lids?|films?|protectors?|holders?)$")    # a phone case is no phone, and a lens cap no lens
CORE = {"body", "frame", "main", "main_body"}                                             # what everything else hangs on: it is only taken away when the words say just that
CAME_OFF, PUT_ON = ("off", "out", "gone"), ("on", "in", "closed")


def _named(say: str, result: str) -> list[str]:
    """What the sentence says comes off, or goes on."""
    found = [m["what"] for m in (OFF_COMES if result in CAME_OFF else ON_GOES).finditer(say.lower())]
    return [w for w in found if not NO_NAME.search(w)]


def _stranger(say: str, result: str, part: str, o: dict) -> str | None:
    """What a step takes off, or puts on, when that isn't the part it was said to be about: "remove the protective case from the
    sunglasses" is not about their frame. None if it is, or if the words don't tell."""
    names = things.names(o["thing"]) if o.get("thing") else [w.replace("_", " ") for w in o.get("wanted") or []]
    its, name = part.removeprefix("new_").replace("_", " "), _words(o["name"])

    def known(w):
        last = _words(w.split()[-1])
        if COVERS.search(w):
            return last & _words(its) or part not in CORE and (last & name or things.match(names, w, sure=True))
        if _words(w) & _words(its) or HOLDS.search(w) and part not in CORE:
            return True
        if last & name:
            return part not in CORE                                                       # "take the phone out of its pouch": all of it, not its body
        return things.spoken(names, w) or part not in CORE and (things.match(names, w) or any(w.endswith(x) for x in its.split() if len(x) > 3))
    said = _named(say, result)
    return said[0] if said and not any(map(known, said)) else None


def _cap_of(say: str, result: str, part: str, o: dict) -> str | None:
    """The cap, cover or case that the words name, when the step was said to be about what is under it."""
    said = [w for w in _named(say, result) if COVERS.search(w)]
    if len(said) != 1 or COVERS.search(part.replace("_", " ")) or not _words(said[0]) & _words(part.replace("_", " ")):
        return None
    cap = things.match(things.names(o["thing"]), said[0], sure=True)
    return slug(cap) if cap and _words(cap.split()[-1]) & _words(said[0].split()[-1]) else None


def _meant_by(words: str, objects: dict, but: str) -> str | None:
    """The thing on the list that these words name, by the last of them: "the protective case" is the case."""
    last, new = _words(words.split()[-1]), bool(NEW.search(words))
    found = [k for k, o in objects.items() if k != but and last & _words(o["name"].split()[-1]) and bool(NEW.search(o["name"].lower())) == new]
    return max(found, key=lambda k: len(_words(words) & _words(objects[k]["name"])), default=None)


def _from(say: str, i: str, objects: dict, built: list) -> str | None:
    """What a thing is taken off or out of, as "pot.main": another thing, or a part of one."""
    m = re.search(r"\b(?:from|out of|off(?: of)?|inside|in)\s+(?:(?:the|a|an|your|its)\s+)?([a-z' -]+)", say.lower())
    if not m:
        return None
    host, where = _find(m[1], {k: o for k, o in objects.items() if k != i}), None
    for o in built:
        if o["id"] != i and host in (None, o["id"]) and o["id"] in objects and (p := things.spoken(things.names(o["thing"]), m[1])):
            host, where = o["id"], slug(p)
    return f"{host}.{where or 'main'}" if host and not objects[host].get("on", "").startswith(i + ".") else None


def _plaits(say: str) -> dict | None:
    """What a step of plaiting does: which strand goes over, or all the way to the end."""
    say = say.lower()
    if re.search(r"\b(hair ?tie|elastic|band|secure|fasten|tie)\b", say) and re.search(r"\b(end|bottom|braid|plait|tail)\b", say) and not re.search(r"^(\w+ly )?(remove|take|undo)", say):
        return {"tied": True}
    if m := CROSSES.search(say):
        return {"over": [m[1]]}
    if re.search(r"\b(repeat|continue|keep|alternat\w*|all the way|until you reach|braid|plait|cross\w*)\b", say):
        return {"over": []}
    return {"apart": True} if re.search(r"\b(divide|split|separate|part|section)\w*\b", say) else None


def _apart(s, meant) -> list:
    """"Remove the bag and rinse the shower head" is two steps: one picture can't show both."""
    m = re.match(r"((?:remove|take off|take away|lift off|peel off|untie) (?:the|your) ([a-z ]+?)),? (?:and|then|and then) ([a-z].*)", str(s.get("say") or ""), re.IGNORECASE) if isinstance(s, dict) else None
    ref, part, _ = meant(m[2]) if m else (None, None, None)
    say = str(s.get("say") or "") if isinstance(s, dict) else ""
    twice = re.match(r"([^.;]*?\bfold\b[^.;]*?),? (?:and then |then |and )((?:unfold|open)\b.*)", say, re.IGNORECASE)
    if twice and sheet_like(str(s.get("target") or "")):
        return [{**s, "say": f"{twice[1]}.", "becomes": ""}, {**s, "say": twice[2][0].upper() + twice[2][1:], "becomes": ""}]          # only to make a crease
    if not m or not ref or part or s.get("action") == "remove" or ref == meant(s.get("target"))[0]:
        return [s]
    return [{"say": f"{m[1]}.", "action": "remove", "uses": [], "target": ref}, {**s, "say": m[3][0].upper() + m[3][1:]}]


TAKEN = re.compile(r"^(?:\w+ly )?(?:remove|take|slide|pull|lift|slip) (?:the |your |any |its |his |her )?([a-z ]+?) (?:from|off|out of|away from)\b")
INTO = re.compile(r"\b(?:in|into|inside|on|onto|over)(?: to)? (?:the |a |an |your )?((?:[a-z-]+ ){0,3}[a-z-]+)")
WRAPPER = re.compile(r"\b(wrapping|gift|present|christmas|decorative) ?(paper|wrap)\b|\bgift ?wrap")
BOXED = re.compile(r"\b(box|gift|present|parcel|package|toy|item)\b(?!.*\b(tag|label|paper|wrap|ribbon|bow)\b)")
PIPEWORK = re.compile(r"\b([psu]-?)?trap\b|\bu-?bend|\bslip ?nut|\bwaste pipe|\bdrain ?pipe")


def _drawable(name: str) -> str | None:
    """A picture there is of a thing that a step names: "custom" for the ready-made, or a library shape."""
    name = name.strip()
    key = things.called(name) or things.find(name)
    return "custom" if key and key not in GROUND and not things.THINGS[key]["tool"] else library_shape(name)


def _noticed(plan: dict) -> dict:
    """The plan with what its steps name and its list forgot: the case that comes off the glasses, the bowl the stone is put in."""
    listed = {slug(o.get("name")): {"name": str(o.get("name"))} for o in plan.get("objects") or [] if isinstance(o, dict) and slug(o.get("name"))}
    objects, steps = [*(plan.get("objects") or [])], []

    def add(name, shape, color=""):
        if slug(name) not in listed and len(listed) < MAX_CUSTOM + 3:
            listed[slug(name)] = {"name": name}
            objects.append({"name": name, "shape": shape, "color": color})
    for s in plan.get("steps") or []:
        if not isinstance(s, dict) or slug(s.get("target")) not in listed:
            steps.append(s)
            continue
        say, target = str(s.get("say") or "").lower(), listed[slug(s["target"])]["name"]
        own = things.names(key) if (key := things.find(target)) else []
        if s.get("action") == "remove" and (m := TAKEN.match(say)) and not things.FILTH.search(m[1]) and not _find(m[1], listed) and not _words(m[1]) & _words(s.get("part") or "") and not things.match(own, m[1], sure=True):
            shape = _drawable(m[1])
            if shape and shape not in FLATS:
                add(m[1], shape)
                s = {**s, "target": m[1], "uses": [], "part": None}
            else:
                s = {**s, "part": m[1]}
        elif s.get("action") in ("place", "insert") and not [u for u in s.get("uses") or [] if slug(u) != slug(target)] and (m := CARRIED.match(say)) and slug(m[1]) == slug(target) and (to := INTO.match(say[m.end(1):].lstrip().removeprefix("flat ").removeprefix("upright "))):
            where = re.split(r" (?:for|until|to|and|so|with|of|at|that|which)\b", to[1])[0]
            where = "bowl of water" if re.fullmatch(r"((warm|cold|hot|soapy|clean|boiling|fresh|ice) )*water( bowl)?", where) else where
            if where == "bowl of water" and any(re.search(r"\b(basin|sink|bucket|tub|bowl|bath)\b", o["name"].lower()) for o in listed.values()):
                steps.append(s)                                                           # the water is in there already
                continue
            if not _find(where, listed) and not things.match(own, where, sure=True) and (shape := _drawable(where)) and (shape == "custom" or shape in FLATS):
                add(where, shape)
        steps.append(s)
    return {**plan, "objects": objects, "steps": steps}


def _present(plan: dict, message: str) -> dict:
    """Wrapping a gift: the box, the paper and the ribbon are one thing whose paper folds up (things.giftwrap)."""
    named = [o for o in plan.get("objects") or [] if isinstance(o, dict) and o.get("name")]
    paper = next((o for o in named if WRAPPER.search(str(o["name"]).lower())), None)
    box = next((o for o in named if o is not paper and BOXED.search(str(o["name"]).lower())), None)
    if not paper or not (box or re.search(r"\b(gift|present)", message.lower())):
        return plan
    ribbon = next((o for o in named if re.search(r"\bribbon|\bbow\b", str(o["name"]).lower())), None)
    ours, tie = {slug(o["name"]) for o in (paper, box, ribbon) if o}, ribbon and str(ribbon.get("color") or "")
    left, steps = [["left"], ["right"], ["front"], ["back"]], []
    for s in plan.get("steps") or []:
        if not isinstance(s, dict):
            continue
        say, uses = str(s.get("say") or "").lower(), [u for u in s.get("uses") or [] if slug(u) not in ours]
        s, say = {**s, "uses": uses}, re.sub(r"\b(wrapping|gift) (paper|wrap)\b", "paper", say)
        if slug(s.get("target")) not in ours and not re.search(r"\bribbon|\bfold", say):
            steps.append(s)
            continue
        fold = None
        if any("tape" in str(u).lower() for u in uses) and s.get("action") in ("place", "change", "press", "insert"):
            steps.append({**s, "action": "wipe", "target": GIFT, "part": "paper", "result": None})                       # a strip of it, not the roll
            continue
        if re.search(r"\btag\b", say) and s.get("action") in ("place", "change", "insert"):
            steps.append({**s, "action": "place", "uses": ["gift tag"], "target": GIFT, "part": "box", "result": None})
            named += [] if any(slug(o["name"]) == "gift_tag" for o in named) else [{"name": "gift tag", "shape": "custom", "color": ""}]
            continue
        if re.search(r"\b(ribbon|bow)\b", say) and re.search(r"\b(wrap|tie|loop|cross|put|place|add|run|attach)", say) and not re.search(r"\btag\b|\bcut\b", say):
            fold = ["ribbon"]
        elif re.search(r"\b(fold|bring|pull|wrap|lift|tuck)(s|ed|ing)?\b", say) and s.get("action") not in ("cut", "remove", "wait", "check") and not re.search(r"\b(tape|unroll|cut|crease)\b.*\bbefore\b", say) and left:
            both = re.search(r"\b(both|sides|edges|flaps|ends|top and bottom|remaining|all)\b", say)
            first = 2 if left and left[0] == ["left"] else len(left)
            fold = [x[0] for x in (left[:max(first, 1)] if both or len(left) <= 2 and "other" not in say and "end" in say else left[:1])]
            left = left[len(fold):]
        elif box and s.get("action") in ("place", "insert") and not uses and re.search(r"\b(box|gift|present|item)\b.*\b(on|onto|in)\b.*\b(paper|sheet|middle|cent(er|re)|it)\b", say):
            steps.append({**s, "target": GIFT, "part": "box", "result": "on"})
            continue
        steps.append({**s, "target": GIFT, "part": {"ribbon": "paper"}.get(fold[0], f"{fold[0]} paper") if fold else "paper" if s.get("action") in ("cut", "place", "wipe", "change") or uses else "box",
                      **({"action": "change", "result": "other", "fold": fold, "tie": tie or "#b5342c"} if fold else {"action": "check", "result": None} if s.get("action") in ("place", "change", "open") and not uses else {"result": None})})
    return {**plan, "objects": [{"name": GIFT, "shape": "custom", "color": paper.get("color") or ""}, *(o for o in named if o not in (paper, box, ribbon))], "steps": steps}


def _potless(plan: dict, message: str) -> dict:
    """The bowl that a cooking plan fills and forgot to list: without it the water would be poured over the packet."""
    named = [str(o.get("name") or "").lower() for o in plan.get("objects") or [] if isinstance(o, dict)]
    if plan.get("kind") != "cooking" or not named:
        return plan
    for pot in ("bowl", "pot", "mug"):
        if any(isinstance(s, dict) and slug(s.get("target")) == pot for s in plan.get("steps") or []) and not any(pot in n.split() for n in named):
            plan = {**plan, "objects": [*(o if not (isinstance(o, dict) and o.get("shape") == pot) else {**o, "shape": "custom"} for o in plan["objects"]), {"name": pot, "shape": pot, "color": ""}]}
    listed = {slug(o.get("name")): o for o in plan["objects"] if isinstance(o, dict)}
    pots, dry = [k for k, o in listed.items() if o.get("shape") in ("bowl", "pot", "pan", "fryingpan")], [k for k in listed if k.endswith(("packet", "pack", "sachet"))]
    objects, steps = list(plan["objects"]), []
    covers = [s for s in plan.get("steps") or [] if isinstance(s, dict) and "lid" in listed and re.search(rf"\blid\b.*\b(on|onto|over|from|off)\b.*\b({'|'.join(p.split('_')[-1] for p in pots) or 'bowl'})\b", str(s.get("say")).lower())]
    if covers:                                                                            # that of the bowl, and not the one the kettle has
        objects = [{**o, "name": "bowl lid", "shape": "custom"} if o is listed["lid"] else o for o in objects]
    for s in plan.get("steps") or []:
        say = str(s.get("say") or "").lower() if isinstance(s, dict) else ""
        if any(s is x for x in covers):
            s = {**s, "part": None, "result": None, **({"action": "remove", "uses": [], "target": "bowl lid"} if s.get("action") == "remove" or re.search(r"\b(remove|lift|take)\b", say) else {"action": "place", "uses": ["bowl lid"]})}
            s["target"] = pots[0] if s["action"] == "place" and pots else s["target"]
        elif s and s.get("action") in ("pour", "place") and re.search(r"\bnoodles\b.*\b(from|out of|in|into)\b", say) and re.search(r"\binstant\b|\bramen\b", message.lower()) \
                and set(map(slug, s.get("uses") or [])) & set(dry) and not any("noodle" in k for k in listed):
            objects.append({"name": "noodles", "shape": "custom", "color": ""})           # the block comes out in one piece
            listed["noodles"], s = objects[-1], {**s, "action": "place", "uses": ["noodles"], "part": None, "result": None}
        steps.append(s)
    return {**plan, "objects": objects, "steps": steps}


def _laced(plan: dict, message: str) -> dict:
    """New laces in a shoe: the first row, then the rest of the way up, then the bow, each put on by the step that says so (things: lace_shoe)."""
    named = [o for o in plan.get("objects") or [] if isinstance(o, dict) and o.get("name")]
    shoe = next((o for o in named if things.find(str(o["name"])) == "shoe"), None)
    if not shoe or not NEW_LACES.search(message.lower()):
        return plan
    laces = {slug(o["name"]) for o in named if o is not shoe and re.search(r"\b(shoe)?laces?$", str(o["name"]).lower())}
    steps, threads = [], [i for i, s in enumerate(plan.get("steps") or []) if isinstance(s, dict) and THREADED.search(str(s.get("say")).lower()) and not re.search(r"\bold\b|\bout\b|\bremove", str(s.get("say")).lower())]
    for i, s in enumerate(plan.get("steps") or []):
        if isinstance(s, dict) and (slug(s.get("target")) in laces | {slug(shoe["name"])} or not s.get("target")):
            say, lace = str(s.get("say") or "").lower(), None
            if i in threads[:2]:
                lace = "first lace" if i == threads[0] and len(threads) > 1 else "new laces"
            elif re.search(r"\btie\b|\bbow\b", say) and s.get("action") not in ("wait",) and not re.search(r"\buntie", say):
                lace = "bow"
            if lace:
                s = {**s, "action": "place", "uses": [], "target": shoe["name"], "part": lace, "result": "on"}
            elif re.search(r"\blaces?\b", say) and re.search(r"\b(remove|pull|take|unlace|slide)\b.*\b(out|off|from|old)\b", say) and not threads[:1] < [i]:
                s = {**s, "action": "remove", "uses": [], "target": shoe["name"], "part": "laces", "result": "off"}
            elif threads and i > threads[0] and re.search(r"\blaces?\b|\bends?\b", say):
                s = {**s, "action": "check", "uses": [], "target": shoe["name"], "part": "new laces", "result": None}
        steps.append(s)
    return {**plan, "objects": [o if o is not shoe else {**o, "shape": "custom", "as": "lace_shoe"} for o in named if o is shoe or slug(o["name"]) not in laces], "steps": steps}


def _repotted(plan: dict) -> dict:
    """An orchid that changes pots: it comes in its own, which is part of it, and is lifted out of that before it goes in the new one.
    What is filled in round its roots comes out of a bag."""
    named = [o for o in plan.get("objects") or [] if isinstance(o, dict) and o.get("name")]
    it = next((o for o in named if things.find(str(o["name"])) == "orchid"), None)
    pots = [o for o in named if o is not it and re.search(r"\b(pot|planter)$", str(o["name"]).lower())]
    new = next((o for o in pots if NEW.search(str(o["name"]).lower())), None)
    if not it or not new:
        return plan
    own, bark, steps = {slug(o["name"]) for o in pots if o is not new}, None, []
    mixes = {slug(o["name"]) for o in named if re.search(MIX, str(o["name"]).lower())}
    for s in plan.get("steps") or []:
        if not isinstance(s, dict):
            continue
        say, target = str(s.get("say") or "").lower(), slug(s.get("target"))
        if re.search(r"\b(pull|lift|remove|take|slide|ease|tip)\b.*\b(out|from|off)\b.*\bpot\b", say) and not re.search(r"\bnew\b", say):
            s = {**s, "action": "remove", "uses": [], "target": it["name"], "part": "pot", "result": "off"}
        elif target in own:
            s = {**s, "target": it["name"], "part": "pot", "uses": []}
        elif target == slug(it["name"]) and re.search(rf"\b(old|away|loose|rotten|dead)\b.*{MIX}|{MIX}.*\b(away|off|from)\b", say):
            s = {**s, "action": "remove", "uses": [], "part": "medium", "result": "off"}                  # all of the old bark
        elif s.get("action") in ("pour", "place", "insert", "sprinkle", "scoop") and re.search(MIX, say) and not re.search(r"\bold\b", say):
            bark = "bag of potting mix"
            s = {**s, "action": "pour", "uses": [bark], "target": new["name"], "part": None, "result": None}
        elif target in mixes:
            s = {**s, "target": new["name"], "part": None, "uses": [], "result": None}
        steps.append(s)
    return {**plan, "objects": [*(o for o in named if slug(o["name"]) not in own | mixes), *([{"name": bark, "shape": "bag", "color": "#7a5638"}] if bark else [])], "steps": steps}


MIX = r"\b(medium|bark|mix|compost|soil|moss|substrate)\b"


def _bagged(plan: dict, message: str) -> dict:
    """A bin whose bag is changed: every step on a bag is about all of that bag, whatever part of it the plan names (things: lined_bin)."""
    named = [o for o in plan.get("objects") or [] if isinstance(o, dict) and o.get("name")]
    bags = {slug(o["name"]) for o in named if BIN_BAG.search(str(o["name"]).lower())}
    host = next((o for o in named if things.find(str(o["name"])) == "bin" and slug(o["name"]) not in bags), None)
    if not host or not bags or not re.search(things.VARIANTS["bin"][0][0], " ".join([message, *(str(o["name"]) for o in named)]).lower()):
        return plan
    steps = []
    for s in plan.get("steps") or []:
        it = next((x for x in ([s.get("target"), *(s.get("uses") or [])] if isinstance(s, dict) else ()) if slug(x) in bags), None)
        if it:
            say = str(s.get("say") or "").lower()
            does = ("remove", "off") if s.get("action") == "remove" or re.search(r"\b(pull|lift|take)\b.*\bout\b", say) else ("place", "on") if s.get("action") in ("place", "insert") and re.search(r"\b(in|into|inside)\b", say) \
                else ("press", None) if s.get("action") == "press" else ("check", None)
            s = {**s, "target": it, "uses": [], "part": "bag", "action": does[0], "result": does[1]}
        steps.append(s)
    return {**plan, "objects": [{**o, "shape": "custom"} if o is host else o for o in named], "steps": steps}


BIN_BAG = re.compile(r"^(?!.*\b(tea|freezer|paper|shopping)\b).*\b(bag|liner)s?$")
NEW_LACES = re.compile(r"\b(new|replac\w*|chang\w*|put|thread\w*)\b.*\b(shoe)?laces?\b|\bre-?lac(e|ing)\b")
THREADED = re.compile(r"\b(thread|insert|feed|push|weave|cross|criss|lace|pass|loop|slide|run)\w*\b.*\b(eyelets?|holes?|criss|cross)")
GIFT = "box and paper"
CUTS = [("halves", re.compile(r"\b(in half|one side|opposite side|other (side|cheek)|cheeks?|around the (pit|stone|seed)|in two|lengthwise)\b(?!.*\b(slices|strips|cubes)\b)")), ("dice", re.compile(r"\b(dic(e|ed|ing)|cubes?|chop\w*|minc\w*|chunks?|small pieces|finely)\b")),
        ("slices", re.compile(r"\b(slices?|slicing|strips?|rings?|wedges?|segments?|rounds|thin(ly)?|crosswise)\b")),
        ("halves", re.compile(r"\b(half|halves|halve|in two|lengthwise|around the (pit|stone|seed)|cheeks?|down the (middle|cent\w+)|one side)\b"))]


PUT_IN = re.compile(r"^(?:\w+ly )?(?:insert|slide|push|slip|tuck|stuff|feed) (?:the |your |a )?([a-z ]+?) (?:in|into|inside)\b")
CARRIED = re.compile(r"^(?:\w+ly )?(?:place|put|set|lay|stand|lower|submerge|soak|dip|immerse|drop) (?:the |your |a )?([a-z ]+?) (?:flat |upright |face down |back |down )?(?:in|into|onto|on|inside|under|underneath|beneath|over|against)\b")


def _carried(s: dict, listed: dict, stays: set = frozenset()) -> dict:
    """The step with what its sentence puts somewhere as what is put there: "place the cactus into the new pot" is not about the
    towel that the hand holds it with."""
    said = CARRIED.match(str(s.get("say") or "").lower()) if isinstance(s, dict) and s.get("action") in ("place", "insert") else None
    if not said and isinstance(s, dict) and s.get("action") == "insert" and not s.get("uses"):
        said = PUT_IN.match(str(s.get("say") or "").lower())
    it = slug(said[1]) if said else None
    if it in listed and it not in stays and it == slug(s.get("target")) and (to := _find(re.split(r"[.;,]|\b(?:and|so|until|with|using|for)\b", said.string[said.end(1):])[0], {k: o for k, o in listed.items() if k != it})) \
            and not (re.search(r"\b(face|screen|front|buttons?) ?down|upside|on its (side|back|face)|\bover\b", said.string) and re.search(r"towel|cloth|\bmat\b|blanket|newspaper", listed[to]["name"].lower())):      # what is spread out under it is laid there first
        return {**s, "uses": [listed[it]["name"]], "target": listed[to]["name"], "part": None, "result": None}       # "place the box on the paper", with the box as target
    if it not in listed or it == slug(s.get("target")) or it in map(slug, s.get("uses") or []):
        return s
    return {**s, "uses": [listed[it]["name"]]}

HUNG = re.compile(r"\b(lift|hang|hook|mount|place|put|slide|lower|attach|set)\b.*\b(on|onto|over|to)\b.*\b(bracket|wall|mount|hooks?|nails?|rail|screws?)\b")


def _whole(thing: str, part: str) -> bool:
    """Whether all the rest of a thing hangs on this part, as on a shirt; not so for a hammock between its trees."""
    joints = things.make(thing)[1]
    return all(slug(n) == part or joints.get(slug(n), {}).get("with") == part for n in things.names(thing))


def _covered(objects: dict, steps: list[dict]) -> None:
    """A duvet pushed into its cover, a pillow into its case: from the step that pulls the cover over it, it is inside and only the
    cover is seen."""
    goes = next((s for s in steps if s["action"] in ("insert", "place") and s["uses"] and (objects.get(s["target"]) or {}).get("thing") in ("duvet_cover", "pillowcase")
                 and objects[s["uses"][0]].get("thing") in ("duvet", "pillow")), None)
    if not goes:
        return
    it, cover, hid = goes["uses"][0], goes["target"], False
    for s in steps[steps.index(goes) + 1:]:
        if s["target"] == cover and not hid and (s.get("at") == "fasteners" or re.search(r"\b(over|pull|shake|unroll|turn|tug|draw)\w*\b", s["say"].lower())):
            if s.get("at") != "fasteners":                                                # the cover stays in one piece
                objects[cover]["looks"].pop(str((s.get("after") or {}).get(f"{cover}.look")), None)
                s |= {"action": "check", "after": {it: "hidden"}}
            else:
                s["after"] = {**(s.get("after") or {}), it: "hidden"}
            hid = True
        elif s["target"] == it and hid:
            s |= {"target": cover, "at": "corner"}


def tidy(plan: dict, message: str = "") -> dict:
    """The plan with sound references, honest shapes, and a look for every step that changes something's form."""
    plan = _noticed(_repotted(_bagged(_laced(_potless(_present(plan, message), message), message), message)))
    objects, stands = cast(plan, message)
    names = {k: next((o for o in plan["objects"] if isinstance(o, dict) and slug(o.get("name") or o.get("id")) == k), {}).get("name") or k.replace("_", " ") for k in stands}
    listed = {k: {"name": str(n)} for k, n in names.items()}
    for o in objects.values():                                                            # what is taken apart later on has its parts from the start
        poured = o["shape"] in ("packet", "bag", "sack", "custom") and not o.get("thing") and POWDER.search(o["name"].lower()) and any(isinstance(x, dict) and x.get("action") in ("pour", "sprinkle") and o["id"] in map(slug, x.get("uses") or []) for x in plan.get("steps") or [])
        if poured and o["shape"] == "custom":
            o["shape"] = "bag"                                                            # torn open and emptied: a packet, not a box with a flap
        if not poured and not o.get("thing") and o["shape"] not in FOODS | {"custom"} and not sheet_like(o["name"]) and any(
                isinstance(x, dict) and slug(x.get("target")) == o["id"] and x.get("part") and x.get("action") in ("change", "open") and x.get("result") in ("off", "on", "open", "out", "in", "up") for x in plan.get("steps") or []):
            o["shape"] = "custom"
    built = [o for o in objects.values() if o.get("thing") and not things.THINGS[o["thing"]]["tool"] and o["thing"] not in things.SMALL]
    off, steps = set(), []                                                                # parts that are off by now
    for o in built:
        if o["thing"] == "gift_wrap" and any(isinstance(x, dict) and x.get("target") == GIFT and x.get("part") == "box" and x.get("result") == "on" for x in plan["steps"]):
            o["away"] = ["box"]
            off.add((o["id"], "box"))
        if o["thing"] == "lace_shoe":                                                     # these come later
            o["away"] = [p for p in ("first_lace", "bow") if any(isinstance(x, dict) and slug(x.get("part")) == p for x in plan["steps"])]
            off |= {(o["id"], p) for p in o["away"]}
    for o in built:                                                                       # "lift the tv and hook it onto the bracket": until then it is not on the wall
        hung = o["thing"] in ("tv", "mirror") and next((i for i, x in enumerate(plan["steps"]) if isinstance(x, dict) and x.get("action") in ("place", "insert", "change", "press") and HUNG.search(str(x.get("say")).lower())
                                                        and o["thing"] in str(x.get("say")).lower() and slug(x.get("target")) == o["id"]), None)
        if hung and not any(isinstance(x, dict) and x.get("action") in ("remove", "change") and re.search(r"\b(lift|take|remove|unhook)\b.*\b(off|from)\b.*\b(wall|bracket|hooks?)\b", str(x.get("say")).lower()) for x in plan["steps"][:hung]):
            o["away"] = [o["thing"]]
            off.add((o["id"], o["thing"]))
            plan = {**plan, "steps": [{**x, "action": "place", "uses": [], "part": o["thing"], "result": "on"} if i == hung else x for i, x in enumerate(plan["steps"])]}
    for o in built:                                                                       # "the handle broke off my mug": so it is, to begin with
        lost = re.search(r"\b(off|out|fell|fallen|detached|missing|lost|snapped|separated)\b", message.lower()) and not re.search(r"\b(take|get|pull|remove|keep)", message.lower())
        if lost and (part := things.spoken(things.names(o["thing"]), message)) and slug(part) != o["thing"]:
            o["away"] = [slug(part)]
            off.add((o["id"], slug(part)))

    def meant(ref):
        """(thing, part, new) for what a step names, which need not be on the list."""
        if (i := _find(ref, listed)) in stands:
            return stands[i]
        for o in built:
            if ref and (part := things.match(things.names(o["thing"]), ref, sure=True)):
                return o["id"], slug(part), bool(NEW.search(str(ref).lower()))
        return i, None, False
    if any(re.search(r"\b(soil|compost|potting|cactus|orchids?|seedling|seeds?|plants?|bulbs?|herbs?)\b", o["name"].lower()) for o in objects.values()):
        for o in objects.values():                                                        # a pot next to soil is a plant pot
            if o["shape"] == "pot" or (o["shape"] == "custom" and re.search(r"\bpot$", o["name"].lower())):
                o["shape"] = "planter"
    stays = {k for k, v in stands.items() if (t := (objects.get(v[0]) or {}).get("thing")) and things.THINGS[t]["scene"] in ("floor", "outdoors")}         # the shower head doesn't go to the bag
    plan = {**plan, "steps": [_carried(x, {k: n for k, n in listed.items() if stands[k][0] == k}, stays) for s in plan.get("steps") or [] for x in _apart(s, meant)]}
    put: set[str] = set()
    went: dict[str, tuple] = {}                                                           # what a tool or a strip of tape was last used on
    now_on: set[tuple] = set()                                                            # parts that have been put on
    inside: dict[str, str] = {}                                                           # what was poured or put in where: later steps on it mean the pot
    kept: set[str] = set()                                                                # the jar the butter came from stays in the picture
    done = []                                                                             # what has been worked on, latest last
    for s in plan.get("steps") or []:
        if not isinstance(s, dict) or not str(s.get("say") or "").strip():
            continue
        action, say, becomes = s.get("action"), str(s["say"]), str(s.get("becomes") or "").strip()
        under = None
        held = [m for m in map(meant, s.get("uses") or []) if m[0] in objects]
        if action == "press" and s.get("part"):
            held = [m for m in held if m != meant(s.get("target"))]                       # "press the button on the monitor", with the monitor
        target, part, new = meant(s.get("target"))
        target = target if target in objects else None
        brought = False
        for u, p, fresh in held:                                                          # a part in the hand: it goes where it belongs
            if p and p != part and action not in ("place", "insert", "change", "press", None) and target:
                continue                                                                  # turned with the string in hand: it is the peg that turns
            if p and (target in (None, u) or not objects.get(target, {}).get("thing")) and (target in (None, u) or action not in ("place", "insert")):
                target, part, new, brought = u, p, fresh, True
                action = "change" if action in ("place", "insert") and target is None else action
        uses = list(dict.fromkeys(u for u, p, _ in held if u != target or not p))[:2]
        if action == "rinse" and uses and target and objects[uses[0]].get("thing") in things.SPRAYS:
            action = "spray"
        if action == "rinse":
            uses = [u for u in uses if not re.search(r"\bwater\b", objects[u]["name"].lower())] or uses
            if target in uses and not objects[target].get("thing"):
                uses, target = [target], None                                             # the stem, rinsed: it is what is held
            if not (uses and objects[uses[0]]["shape"] != "jug") and target and objects[target]["shape"] != "jug" and not objects[target].get("thing"):
                uses, target = [target], None                                             # what is rinsed is what is held under the tap
            elif target and objects[target].get("thing"):
                action, uses = "pour", [next((k for k, o in objects.items() if o["shape"] == "jug"), "water")]        # too big for that: water is poured over it
                objects.setdefault("water", {"id": "water", "name": "water", "shape": "jug", "color": "#a9d3e2", "looks": {}})
        if target is None and action not in ("wait", "shake", "rinse"):                   # not said: the thing its words name
            rest = {k: o for k, o in objects.items() if k not in uses} or objects
            target = _find(say, rest) or (next(iter(rest)) if len(rest) == 1 else None)
            if target is None and (here := next(((o, p) for o in built if (p := things.spoken(things.names(o["thing"]), say))), None)):
                target, part = here[0]["id"], slug(here[1])
            if target is None and plan.get("kind") == "repair" and action in ("change", "twist", "press", "check") and done and done[-1] not in uses:
                target = done[-1]                                                         # "loosen the bolt": the one on what is being repaired
        if target and not uses and action in ("place", "insert") and target not in [o["id"] for o in built] \
                and (here := next(((o, p) for o in built if (p := things.spoken(things.names(o["thing"]), re.sub(r".*?\b(on|onto|in|into|under|over|to|against|behind|inside|around)\b", "", say, count=1)))), None)):
            uses, target, part = [target], here[0]["id"], slug(here[1])                   # "place the patch under the hole", and only the patch is named
        if action == "check" and target and objects[target].get("thing") is None and objects[target]["shape"] in HANDHELD \
                and (here := next(((o, p) for o in built if (p := things.spoken(things.names(o["thing"]), say))), None)):
            target, part = here[0]["id"], slug(here[1])
        if not uses and action in ("wipe", "twist", "hit", "cut", "change") and (m := re.search(r"\b(?:with|using) (?:a|an|the|your)? ?((?:[a-z-]+ ){0,2}?(?:cloth|towel|rag|sponge|brush|toothbrush|hammer|mallet|"
                                                                                                r"screwdriver|wrench|pliers|hex key|scissors|knife|tweezers|sandpaper))\b", say.lower())):
            tool = _find(m[1], objects) or slug(m[1])                                     # it says with what, and the list forgot it
            if tool not in objects:
                objects[tool] = {"id": tool, "name": m[1], "shape": library_shape(m[1]) or "custom", "color": "", "looks": {}, **({"thing": things.find(m[1])} if not library_shape(m[1]) else {})}
            uses = [tool] if tool != target else uses
        if target in uses:                                                                # a thing is not used on itself
            uses = [u for u in uses if u != target]
        if action == "cut" and target and (objects[target]["shape"] in FOODS or objects[target].get("thing") in things.PRODUCE) and not re.search(r"\bsqueez|\bjuice\b", say.lower()) \
                and not any(BLADES.search(objects[u]["name"].lower()) for u in uses):
            blade = next((k for k, o in objects.items() if o["shape"] == "knife"), "knife")                 # nobody said with what
            objects.setdefault(blade, {"id": "knife", "name": "knife", "shape": "knife", "color": "", "looks": {}})
            uses = [blade]
        with_ = objects[uses[0]].get("thing") if uses else None                           # what it is done with, if it sprays
        if target and (with_ in ("spray_can", "spray_bottle", "hose_gun") and action in ("pour", "sprinkle", "shake", "wipe", "change", "press", "spray")
                       or with_ in (*things.SPRAYS, "fire_extinguisher") and (action in ("pour", "sprinkle", "spray", "rinse", "wipe") or re.search(r"\b(spray|aim|direct|rinse|squirt|sweep)", say.lower()))):
            action = "spray"
            if with_ in things.SPRAYS and not objects[uses[0]]["looks"]:
                objects[uses[0]]["thing"] = things.SPRAYS[with_]
        if action == "scoop" and len(uses) == 1 and target and objects[uses[0]]["shape"] in ("cup", "jug", "bowl"):
            action = "pour" if re.search(r"\b(water|milk|oil|broth|stock|batter|soup|sauce)\b", say.lower()) else "sprinkle"         # "scoop two cups of rice into the pot"
        if worn := WORN.search(say.lower()):                                              # gloves go on the hands, not on the rose bush
            on = next((k for k in (*uses, target) if k and _words(objects[k]["name"]) & _words(worn[1])), None) or _find(worn[1], objects)
            action, target, uses, part = ("check", on, [], None) if on else (action, target, uses, part)
        if re.search(r"\baway from the (wall|cabinet|counter|units?)\b", say.lower()) and target and objects[target].get("thing") and not (things.spoken(things.names(objects[target]["thing"]), say)):
            action, part, s["part"], s["result"] = "check", None, None, None              # the whole fridge, not its door
        if action == "place" and uses and target and SET_DOWN.search(say.lower()) and re.search(r"\bon(to)? (the|a|your) (table|floor|worktop|counter|bench|ground)\b", say.lower()):
            if not _words(objects[uses[0]]["name"]) & _words(say):                        # "lay the paper on the table", with the pencil in hand
                action, uses = "check", []
            elif not (part and things.spoken([part], re.split(r"\bon(?:to)?\b", say.lower())[0])) and not _words(objects[target]["name"]) & _words(re.split(r"\bon(?:to)?\b", say.lower())[0]) and objects[target]["shape"] != "towel":
                action, target, uses = "check", uses[0], []                               # "lay the towel on the table": not on the thing being repaired
        if action == "scoop" and uses and target and re.search(r"brush|broom|cloth|towel|sponge", objects[uses[0]]["name"].lower()):
            action, uses = "wipe", uses[:1]                                               # "scoop the ash into the dustpan", with a brush
        if action == "scoop" and uses and objects[uses[0]]["shape"] == "trowel" and target and target not in uses:
            action, uses = "sprinkle", uses[:1]                                           # soil: it is on the trowel
        if action in ("pour", "sprinkle") and target and uses and objects[uses[0]]["shape"] == "custom" and not objects[uses[0]].get("thing") and not objects[uses[0]]["looks"] and (LIQUID.search(objects[uses[0]]["name"].lower()) or POWDER.search(objects[uses[0]]["name"].lower())):
            objects[uses[0]]["shape"] = "bag" if POWDER.search(objects[uses[0]]["name"].lower()) else "bottle"        # "descaler", "coolant": it comes in something
        if action in ("pour", "spray") and uses and objects[uses[0]].get("thing") in things.IN_HAND:
            objects[uses[0]]["in_hand"] = True
        if uses and target and objects[uses[0]].get("thing") == "iron" and target != uses[0] and action in ("press", "wipe", "place", "change") and re.search(r"\b(press|iron|slide|glide|run|move|pass|smooth)\b", say.lower()):
            objects[uses[0]]["in_hand"], action = True, "wipe"                            # held by its handle and moved over the cloth
        if action == "remove" and target and (first := _words(re.split(r"\b(?:from|off|out)\b", say.lower())[0])) and not first & (_words(objects[target]["name"]) | _words(part or "")) \
                and not (objects[target].get("thing") and things.spoken(things.names(objects[target]["thing"]), re.split(r"\b(?:from|off|out)\b", say)[0])):
            other = next((k for k, o in objects.items() if k != target and set(re.findall(r"[a-z]+", o["name"].lower())) <= first), None)
            if other:                                                                     # "pull the needle out of the valve", and the pump is said to be the target
                uses, target, part, s["part"] = [u for u in uses if u != other], other, None, None
        if action == "remove" and uses and target and not TOOLS.search(objects[uses[0]]["name"].lower()) and not things.IMPLEMENT.search(objects[uses[0]]["name"].lower()) and objects[target]["shape"] in HOSTS:
            uses, target = [], uses[0]                                                    # "take the tea bag out of the mug": the bag is what comes off
        elif action == "remove" and uses and target and not TOOLS.search(objects[uses[0]]["name"].lower()) and not BRINGS.search(objects[uses[0]]["name"].lower()) and not things.IMPLEMENT.search(objects[uses[0]]["name"].lower()):
            if not _words(objects[target]["name"]) & _words(re.split(r"\b(?:from|off)\b", say.lower())[0]):
                target, part = uses[0], None                                              # "take the rubber band off the bag"
            uses = []
        into = re.search(r"\b(?:in|into|to(?= (?:the|a|an|your)\b)|onto|on|over)\s+(?:the|a|your)?\s*([a-z ]+)", say.lower())
        host = _find(into[1], objects) if into and not BESIDE.search(say.lower()) and action in ("scoop", "pour", "sprinkle", "place") else None
        if host and target and objects[target].get("thing") and things.match(things.names(objects[target]["thing"]), into[1], sure=True):
            host = None                                                                   # into the water tank of the iron, and not into the jug of water
        if host and host != target and target and not part and objects[host]["shape"] in HOSTS and objects[target]["shape"] not in HOSTS - {"jug"}:      # "add sugar to the jug", with the sugar as target
            uses, target = [*(u for u in uses if u != host), target][-1:] if action != "scoop" else [target], host
            action = "sprinkle" if action == "scoop" and objects[uses[0]]["shape"] in POURS else action
        if action in ("place", "insert", "change", "press") and all(TOOLS.search(objects[u]["name"].lower()) or BLADES.search(objects[u]["name"].lower()) for u in uses) and target and objects[target].get("thing") not in {o.get("thing") for o in built if o["looks"]} and (
                loose := next(((o["id"], slug(p)) for o in built if o["id"] != target and (p := things.spoken(things.names(o["thing"]), say)) and (o["id"], slug(p)) in off), None)):
            action, uses, (target, part) = "check", [], loose                                       # "secure the blade in the clamp": the blade that lies there
        if not uses and target and not brought and not (objects[target].get("thing") and (part or s.get("part") and things.match(things.names(objects[target]["thing"]), str(s["part"]), sure=True))) and action in ("place", "insert", "pour", "sprinkle", "scoop"):       # "serve on the plate": what was just made
            what = _find(say, {k: o for k, o in objects.items() if k != target}) or next((d for d in reversed(done) if d != target and objects[d] not in built and not TOOLS.search(objects[d]["name"].lower())), None)
            uses = [what] if what else []
        if action == "pour" and target and re.search(r"\bwater\b", say.lower()) and not re.search(r"\b(out|away|empty|drain)\b", say.lower()) and objects[target]["shape"] != "jug" \
                and (not uses or not _words(objects[uses[0]]["name"]) & _words(say) and (objects[uses[0]]["shape"] not in POURS or objects[uses[0]]["shape"] == "bottle" and LIQUID.search(objects[uses[0]]["name"].lower())) and not VESSEL.search(objects[uses[0]]["name"].lower()) and uses[0] != target):
            jug = next((k for k, o in objects.items() if o["shape"] == "jug"), "water")               # "fill the pot with water", with the spoon in hand, or the soap
            objects.setdefault(jug, {"id": "water", "name": "water", "shape": "jug", "color": "", "looks": {}})
            uses = [jug]
        if action == "cut" and target and objects[target].get("thing") and (seal := next((slug(n) for n in things.names(objects[target]["thing"]) if n in ("foil", "wrapper") and re.search(rf"\b{n}\b", say.lower())), None)):
            action, part, s["part"] = "remove", seal, seal                                                 # cut round it, and it comes off
        if action == "pour" and target and uses and uses[0] != target and objects[uses[0]]["shape"] == "custom" and objects[uses[0]].get("thing") in (None, "soap_bar") and not objects[uses[0]]["looks"] \
                and not VESSEL.search(objects[uses[0]]["name"].lower()):
            dry = DRY.search(objects[uses[0]]["name"].lower())
            if dry or re.search(r"paraffin|kerosene|vinegar|alcohol|wine|milk|honey|soap|detergent|shampoo|bleach|cleaner|oil", objects[uses[0]]["name"].lower()):
                objects[uses[0]]["shape"] = "bag" if dry else "bottle"
        if action == "wipe" and len(uses) > 1 and LAID.search(objects[uses[1]]["name"].lower()) and not TOOLS.search(objects[uses[0]]["name"].lower()):
            uses = uses[::-1]                                                             # with alcohol and a cloth: it is the cloth that wipes
        if action in ("place", "change", "press") and uses and re.search(r"\b(pencil|pen|marker|chalk|crayon)\b", objects[uses[0]]["name"].lower()) and re.search(r"\b(mark|draw|trace|outline|line)\b", say.lower()):
            action, becomes = "wipe", ""
        if action == "spray" and uses and objects[uses[0]]["shape"] == "glue":
            action = "wipe"
        if action == "heat" and target and objects[target].get("thing"):
            action = "wait"
        if action == "pour" and not uses and target and re.search(r"\b(out|away|empty|drain)\b", say.lower()):
            sink = _find(into[1], objects) if (into := re.search(r"\b(?:into|in|down) (?:the|a) ([a-z ]+)", say.lower())) else None
            uses, target = [target], sink if sink and sink != target else "sink"
            objects.setdefault(target, {"id": "sink", "name": "sink", "shape": "sink", "color": "", "looks": {}})
        if action in ("pour", "place", "sprinkle") and target and uses and objects[uses[0]]["shape"] == "glue":
            action = "wipe"                                                               # squeezed out along it, nozzle down
        if action == "scoop" and not uses and SPREAD.search("apply " + say.lower()) and re.search(r"\bonto\b", say.lower()):
            action = "wipe"                                                               # "scoop some grease onto the axle", with a finger
        if action == "scoop" and len(uses) == 1 and not TOOLS.search(objects[uses[0]]["name"].lower()) and objects[uses[0]]["shape"] != "ladle":
            action = "place"
        if action == "scoop" and len(uses) == 1 and target and objects[target]["shape"] in HOSTS and objects[uses[0]]["shape"] in ("spatula", "ladle") \
                and (pan := next((d for d in reversed(done) if d not in (target, uses[0]) and objects[d]["shape"] in HOSTS), None)):
            uses = [uses[0], pan]                                                         # "scoop the eggs onto the plate": out of the pan
        if action == "remove" and target and target not in put and not objects[target].get("thing") and objects[target]["shape"] in ("bag", "bowl", "tub", "bucket") and not part \
                and (its := next((u for u, host in inside.items() if host == target and u in put), None)):
            target = its                                                                  # the bag comes off what is in it: that comes out of the bag
        if action == "remove" and uses and target in put and not re.search(r"tong|tweezer|pliers|glove|mitt|towel|cloth|hook", objects[uses[0]]["name"].lower()):
            uses = []                                                                     # the tea bag comes out by hand, whatever the spoon is for
        if action == "wipe" and uses and objects[uses[0]]["shape"] in ("bottle", "tub", "jar") and re.search(r"\b(finger(tip)?s?|hands?|palms?)\b", say.lower()):
            kept.add(uses[0])                                                             # it stands by
            uses = []                                                                     # rubbed on with a finger, not with the bottle
        if action in ("place", "insert") and uses and target and objects[target].get("thing") in things.INSIDE and re.search(r"\b(in|inside|into|on|onto)\b", say.lower()) and not re.search(r"\bon(to)? top\b|\b(behind|under|beside|against)\b", say.lower()) \
                and objects[uses[0]].get("thing") != objects[target]["thing"] and not (part and part in things.INSIDE.values()):
            room, door = things.INSIDE[objects[target]["thing"]], next(iter(things.BEHIND.get(objects[target]["thing"], {})), None)
            named_ = things.match(things.names(objects[target]["thing"]), str(s.get("part") or ""), sure=True)
            if not named_ or named_ in ("body", "door", "inside", objects[target]["thing"]):
                part, s = room, {**s, "part": room.replace("_", " "), "result": None}
                if door and not any(v["part"] == door or v["part"] in [slug(q) for q in things.BEHIND[objects[target]["thing"]][door].split(", ")] for v in objects[target]["looks"].values()):
                    look, first = f"step_{len(steps) + 1}", f"Open the {door} of the {objects[target]['name'].lower()}."
                    objects[target]["looks"][look] = {"say": first, "shows": first, "part": door, "result": "open", "way": 0}
                    steps.append({"say": first, "action": "open", "uses": [], "target": target, "at": door, "after": {f"{target}.look": look}})
        if target in inside and action in ("place", "insert", "pour", "sprinkle", "press", "stir") and inside[target] not in uses \
                and not (action == "press" and re.search(r"\b(buttons?|temperature|timer?|dial|panel|display|switch|power|start|set)\b", say.lower())):
            target = inside[target]
        if action in ("pour", "sprinkle", "place", "insert") and uses and target and objects[target]["shape"] in HOSTS \
                and not TOOLS.search(objects[uses[0]]["name"].lower()):                    # a brush dipped in water comes out again
            inside[uses[0]] = target
        if action == "pour" and uses and target and objects[target]["shape"] == "sink" and objects[uses[0]]["shape"] == "jug":
            inside[uses[0]] = target                                                      # "into the soapy water" is into the basin, not into the jug
        tool = next((u for u in uses if TOOLS.search(objects[u]["name"].lower())), None)
        if target and objects[target]["shape"] == "bread" and action in ("place", "pour", "scoop", "sprinkle") and uses and not tool:
            if objects[uses[0]]["shape"] in ("tub", "jar") or SPREAD.search(say.lower()):                    # spread, and nobody said with what
                tool = next((k for k, o in objects.items() if o["shape"] == "knife"), "knife")
                objects.setdefault(tool, {"id": "knife", "name": "knife", "shape": "knife", "color": "", "looks": {}})
                say = s["say"] if SPREAD.search(say.lower()) else f"spread: {say}"
            elif objects[uses[0]]["shape"] in ("bag", "sack", "packet", "shaker"):
                action = "sprinkle"                                                       # the cheese, not the bag it comes in
        if action in ("change", "scoop", "place", "wipe") and tool and SPREAD.search(say.lower()) and target and objects[target]["shape"] != "custom":
            kept |= set(uses)
            action, becomes, uses = "wipe", "", [tool]                                    # butter on bread: rubbed on with the knife, the bread stays bread
        elif action == "place" and (not uses or not target) and KNOWN_PLACE.search(say.lower()) and not re.search(r"\b(together|close|top|join|stack)\b", say.lower()) \
                and not (target and objects[target].get("thing") and (part or s.get("part"))):
            action, uses, target = "check", [], target or uses[0] if uses or target else None      # "take two slices", "lay it flat": a look at the thing
        cut, gesture, how = None, False, {}
        if target in went and objects.get(went[target][0], {}).get("thing") and action in ("twist", "change", "wipe", "press"):
            if not uses:                                                                  # "twist the drain tool": in the drain, not on the table
                uses, gesture = [target], action != "twist"
            target, part = went[target]
            cut = part
        if action == "cut" and target and objects[target]["shape"] == "spool" and (sewn := next((x for x in reversed(steps) if x["target"] and x["target"] != target and x.get("at") and SEWN.search(str(x["say"]).lower())), None)):
            target, cut = sewn["target"], sewn["at"]                                      # the thread is cut where it was sewn
        done += [x for x in (target,) if x and x not in done[-1:] and not BLADES.search(objects[x]["name"])]
        named = bool(uses) and not (BRINGS.search(objects[uses[0]]["name"].lower()) and re.search(r"\b(using|with) (a|the|your) ", say.lower())) and bool(_words(objects[uses[0]]["name"]) & _words(say))       # the words are about the thing in the hand
        if action == "change" and target and named and not becomes and FIXES.search(say.lower()) and not BRINGS.search(objects[uses[0]]["name"].lower()) \
                and objects[uses[0]]["shape"] not in HANDHELD - {"bag", "box"} and not KNOTS.search(say.lower()) and objects[target]["shape"] not in FOODS:
            action = "place"                                                              # "wrap the rubber band around it"
        if action in ("change", "insert", "place") and target and uses and (own := objects[uses[0]].get("thing")) and (end := JOINED.match(say.lower())) and things.spoken(things.names(own), end[1]):
            action, named = "place", True                                                 # "attach the red clamp to the terminal": the clamp, not the terminal
        if action == "remove" and target and objects[target].get("thing") == "jump_leads":
            action, part = ("check", part) if any(isinstance(x, dict) and x.get("action") == "remove" and target in [meant(r)[0] for r in (x.get("target"), *(x.get("uses") or []))] for x in plan["steps"][plan["steps"].index(s) + 1:]) else ("remove", None)
        lies = next((v["result"] for v in reversed(objects[target]["looks"].values()) if v["result"] in WHOLE), None) if target else None
        meant_up = s.get("result") == "upright" or (action == "check" and s is plan["steps"][-1] and not re.search(r"\b(under\w*|bottom|base|screws?|legs?|back)\b", say.lower()))
        rises = lies in ("over", "side") and (re.search(SAID_UPRIGHT, say.lower()) or meant_up and re.search(r"\b(turn|flip|roll|tip)(?!\w* (it |(the|your)( \w+){1,2} )?(on|off)\b)", say.lower()))
        action = "change" if rises and action == "check" else action
        if rises or lies in ("over", "side") and action in ("press", "check", "change") and (meant_up or IN_USE.search(say.lower()) or action == "press" and re.search(r"\bseat\b", say.lower())) and not re.search(r"\bupside|\bupright|\bturn\b.*\bover\b", say.lower()):
            fitted = set(objects[target].get("new", ()))                                  # nobody sits on a chair that is upside down, or without its base
            gone = [p for t, p in sorted(off) if t == target and p not in objects[target].get("dirt", {})]
            lacks = [p for p in gone if p not in fitted and f"new_{p}" not in fitted] + [n for n, on in things.FIXED.get(objects[target].get("thing"), {}).items() if on in fitted & set(gone) and n not in gone and not {(target, n), (target, f"new_{n}")} & now_on]
            for p in lacks:
                look = f"step_{len(steps) + 1}"
                back = f"Put the {p.replace('_', ' ')} back on."
                objects[target]["looks"][look] = {"say": back, "shows": back, "part": p, "result": "on", "way": 0}
                steps.append({"say": back, "action": "insert", "uses": [], "target": target, "at": p, "after": {f"{target}.look": look}})
                off.discard((target, p))
            if not rises:
                look = f"step_{len(steps) + 1}"
                again = f"Turn the {objects[target]['name'].lower()} the right way up again."
                objects[target]["looks"][look] = {"say": again, "shows": again, "part": None, "result": "upright", "way": 0}
                steps.append({"say": again, "action": "flip", "uses": [], "target": target, "after": {f"{target}.look": look}})
                if objects[target].get("thing") == "laptop":                              # it was shut to turn it over
                    look = f"step_{len(steps) + 1}"
                    again = f"Open the {objects[target]['name'].lower()}."
                    objects[target]["looks"][look] = {"say": again, "shows": again, "part": "screen", "result": "open", "way": 0}
                    steps.append({"say": again, "action": "open", "uses": [], "target": target, "at": "screen", "after": {f"{target}.look": look}})
        given, s = s, {k: v for k, v in s.items() if k not in ("becomes", "id", "part", "result", "at", "after")} | {"action": action, "uses": uses, "target": target}
        steps.append(s)
        if target is None:
            continue
        o = objects[target]
        if o.get("thing") or not (o["shape"] != "custom" and action != "change" or sheet_like(o["name"]) or o["shape"] in FOODS):
            own = part
            part = part if brought and part else _part_of(o, given, action, part, uses, objects)
            if (action == "check" or o.get("thing") in ("covered_phone", "lined_bin")) and own and part != own and _words(own) & _words(say) and not (part and _words(part) & _words(say)):
                part = own                                                                # "look through the eyepiece": not its lens
            if action == "remove" and o.get("thing") and part and re.search(r"^(\w+ly )?(remove|take|lift|unscrew|pull)\b.*\b(from|off|out)\b", say.lower()) and not _words(part) & _words(first := re.split(r"\b(?:from|off|out)\b", say.lower())[0]) and (taken := things.spoken(things.names(o["thing"]), first)) \
                    and things.make(o["thing"])[1].get(slug(taken), {}).get("behind") != part:
                part, given["result"] = slug(taken), "off"                                # "remove the lens cap from the tube": the cap
            if action in ("place", "insert", "change") and o.get("thing") and not uses:
                part = _moved(things.names(o["thing"]), say, part) or part
            if cut:
                part = cut
            fresh = NEW.search(str(given.get("part") or "").lower()) or ((m := re.search(r"\b(?:new|replacement|spare|fresh) ((?:[a-z-]+ ?){1,3})", say.lower())) and o.get("thing")
                                                                       and slug(things.match(things.names(o["thing"]), m[1])) == part)
            if action == "twist" and (target, part) in off and o.get("thing") and re.search(r"\btight|(?<!anti)(?<!anti-)(?<!counter)(?<!counter-)\bclockwise", say.lower()):
                given["result"] = "on"                                                    # the nut that came off goes back on
            if part and (new or (fresh and action in ("insert", "place", "change", "press", "twist"))):
                o["new"], part = {*o.get("new", ()), part}, f"new_{part}"
            elif part and (target, f"new_{part}") in now_on and not re.search(r"\bold\b", say.lower()):
                part = f"new_{part}"                                                      # the string that is plucked is the one just put on
            if action == "scoop" and part and (part in o.get("dirt", {}) or things.FILTH.fullmatch(part.split("_")[0])) and not (uses and re.search(r"spoon|spatula|ladle|scoop|trowel", objects[uses[0]]["name"].lower())):
                action = "wipe" if uses else "remove"                                     # lint out of a filter, by hand or with a cloth
            dirty = bool(part and (part in o.get("dirt", {}) or (o.get("thing") and things.FILTH.fullmatch(part.split("_")[0]))))
            if part in o.get("dirt", {}) and not o["dirt"][part]:
                o["dirt"][part] = _under(o, say, steps)
            picked = brought and part and things.FILTH.fullmatch(part.split("_")[0]) and re.search(r"\b(pick up|lift off|dab|clean|remove|take off)\b", say.lower())
            result = "gone" if picked else "on" if brought and action in ("place", "insert", "change", "press") else result_of(given, action, part, (target, part) in off, dirty)
            if part and action in ("place", "change") and not uses and o.get("thing") and SET_DOWN.search(say.lower()) and slug(things.spoken(things.names(o["thing"]), say) or "") == part:
                action, result = "change", None if (target, part) in off else "off"       # "lay the hinge pin on the table": the pin, not the door
            if result == "open" and part and not o.get("thing") and re.search(r"\b(pull|lift|take|pry)\b[^.;]*\b(away from|clear of)\b", say.lower()) and not re.search(r"\b(doors?|lids?|flaps?|hinge\w*|swing)\b", say.lower()):
                result = "off"                                                            # "pull the base away from the body": it does not swing
            if action == "press" and result in ("down", "in") and o.get("thing") and (target, part) not in off and not {"up", "out"} & set(things.make(o["thing"])[1].get(part, {})):
                result = None                                                             # pressed where it is: a seat doesn't leave its backrest
            if result == "out" and action == "remove" and part and o.get("thing") and not re.search(r"drawer|tray|rack|shelf|crumb|basket", part):
                result = "off"                                                            # an old battery that is lifted out is laid down, not left halfway
            if action == "press" and result == "on" and part and re.search(r"button|switch|key|panel|display|screen|dial", part) and (target, part) not in off and not new:
                result = None                                                             # "press the start button on the monitor": it was there all along
            if action == "insert" and uses and objects[uses[0]].get("thing") == "corkscrew":
                named = True                                                              # "insert the screw into the cork": the corkscrew's own
            if part in ("body", o.get("thing")) and result in ("on", "in") and (target, part) not in off and not uses and action in ("place", "insert") and not part.startswith("new_") and _whole(o["thing"], part):
                result, action = None, "check"                                            # "lay the shirt flat": all of it, which was never apart
            if uses and action in ("place", "insert") and (named or not part) and result not in WHOLE:
                result = None                                                             # it is the thing in the hand that goes there
            elif uses and action in ("place", "insert") and not named and result:
                action = "change"                                                         # it is only what the hand does it with
            if part and not dirty and not brought and result in CAME_OFF + PUT_ON and o.get("thing") and (cap := _cap_of(say, result, part, o)):
                part = cap                                                                # "remove the lens caps": not the lens
            if part and not dirty and not brought and result in CAME_OFF + PUT_ON and (it := next((w for w in _named(say, result) if not uses and result in CAME_OFF and slug(w) in objects and slug(w) not in (target, part)), None) or _stranger(say, result, part, o)):
                other = slug(it) if slug(it) in objects and slug(it) != target else _meant_by(it, objects, target)
                if other and result in CAME_OFF and not uses:                                # the case is on the list: that is what comes off, and the phone stays whole
                    s |= {"action": "remove", "target": other}
                    if not any(other in (*x["uses"], x["target"]) for x in steps[:-1]):
                        objects[other]["on"] = f"{target}.main"                           # that is where it is to begin with
                    continue
                if other and result in PUT_ON and uses in ([], [other]):
                    action, uses, result = "place", [other], None
                elif target in put and result in CAME_OFF and not uses and _words(it.split()[-1]) & _words(o["name"]):
                    action, part, result = "remove", None, None                           # "lift the jumper out": all of it, from where it was put
                elif o.get("thing"):
                    result = None                                                         # nothing like it is drawn: a look at the place, and nothing is taken away
                    action = "change" if uses else "check"
                elif part in CORE:                                                        # not built yet: then it is built with that, too
                    o["wanted"], part = [*(w for w in o["wanted"] if w != part or any(x["target"] == target and x.get("at") == part for x in steps[:-1])), slug(it)], slug(it)
            if action == "remove" and part and o.get("thing") and _whole(o["thing"], part):
                result, part = None, None                                                 # everything hangs on that part: it is the whole thing
            if action == "remove" and not part and target not in put and re.search(r"\b(from|out of|off) (its|the) ([a-z]+ )?(dock|box|case|drawer|packag\w+|cupboard|storage|shelf|stand|wrapper|sleeve)\b", say.lower()):
                action, result = "check", None                                            # fetched from where it is kept, which isn't in the picture
            if cut or gesture or (action == "remove" and part and slug(o["name"]) != part and re.search(rf"^(\w+ly )?(remove|take|lift) (the|your) {re.escape(o['name'].lower())} (from|off)\b", say.lower())
                                  and slug(o["name"]) not in [slug(n) for n in (things.names(o["thing"]) if o.get("thing") else [])]):
                result = None                                                             # "remove the iron from the table": all of it, not its body
            if given.get("fold"):
                action, uses, result, how = "change", [], "giftwrap", {"fold": given["fold"], "tie": given["tie"]}
            elif action == "cut" and o.get("thing") in things.PRODUCE and not (part in ("stem", "root", "eyes") and re.search(r"\b(off|trim|remove|away|ends?|top)\b", say.lower())) and not re.search(r"\b(peel|skin|zest|rind)\b", say.lower()) and (kind := next((k for k, p in CUTS if p.search(say.lower())), "slices")):
                last = next((v["cut"] for v in reversed(o["looks"].values()) if v.get("cut")), None)
                result, how = None if kind == last or kind == "halves" and last else "chopped", {"cut": kind}
                part = None
            elif o.get("thing") in things.PRODUCE and part == "skin" and action in ("change", "remove", "cut", "open") and not {"off", "gone"} & {v["result"] for v in o["looks"].values() if v["part"] == "skin"}:
                result = "off"
            elif uses and SEWN.search(say.lower()) and any(objects[u]["shape"] in ("needle", "spool") for u in uses) and result in (None, "other", "on"):
                part = part or next((x["at"] for x in reversed(steps[:-1]) if x["target"] == target and x.get("at")), None)
                action, uses, result = "change", [u for u in uses if objects[u]["shape"] == "needle"][:1], "sewn"
            elif uses and action in ("change", "place", "insert", "wipe", "twist") and WRAPS.search(say.lower()) and ROLLS.search(objects[uses[0]]["name"].lower()) and not re.search(r"\b(unwrap|unwind|remove|cut|knot)\b", say.lower()):
                roll = objects[uses[0]]
                action, uses, result = "change", uses[:1], "wrapped"
                if o.get("thing") == "foot":
                    near = things.spoken([slug(n) for n in things.names("foot")], say) or part
                    part = "foot" if near in ("toes", "big_toe", "heel", "foot") else "ankle" if near == "ankle" else "leg"
                how = {"color": roll["color"] if re.fullmatch(r"#[0-9a-fA-F]{6}", str(roll.get("color") or "")) else "#efe3cc", "finish": "metal" if "foil" in roll["name"].lower() else "plastic" if "tape" in roll["name"].lower() else "cloth"}
            elif o.get("thing") == "long_hair" and (doing := _plaits(say)):
                action, uses, part, result, how = "change", [], None, "plaited", doing
            elif uses and result is None and action in ("change", "insert", "place", "scoop") and (RUBBED.search(say.lower()) or action == "change" and re.search(STROKED, say.lower())) and not (action in ("place", "insert") and objects[uses[0]]["shape"] in HOSTS):
                action = "wipe"
                uses = [u for u in uses if objects[u]["shape"] != "glue"][:1] or uses[:1]
            if not part and result in ("off", "on", "in", "out", "up", "down", "gone") and (not o.get("thing") or target in put or action == "remove" and _from(say, target, objects, built)) and (action in ("remove", "place", "insert") or target in put):
                result = None                                                             # the whole of it: it is picked up or put down
            if not o.get("thing") and o["shape"] != "custom" and not (part and result):
                continue
            s |= {"action": action, "uses": uses}
            if action == "change" and result is None and becomes and not o.get("thing"):
                result = "other"
            if result in WHOLE:
                part = None
                if uses and LAID.search(objects[uses[0]]["name"].lower()) and re.search(r"\bon(to)?\b", say.lower()):
                    under, uses = uses[0], uses[1:]                                       # laid on a towel: the towel goes under it
                    kept.add(under)
                    s["uses"] = uses
            if part and result != "chopped":
                s["at"] = part
            if result == "off":
                off.add((target, part))
            elif result in ("on", "in", "closed"):
                off.discard((target, part))
                now_on.add((target, part))
                put.discard(target)
            if uses and result is None and part and action in ("place", "insert", "press") and (BRINGS.search(objects[uses[0]]["name"].lower()) or re.search(r"\btape\b", objects[uses[0]]["name"].lower())):
                went[uses[0]] = (target, part)
            if uses and action in ("place", "insert") and result is None and BRINGS.search(objects[uses[0]]["name"].lower()) and o.get("thing"):
                s["after"] = {uses[0]: "rest"}                                            # a screwdriver put in a screw is taken out again
                continue
            put |= set(uses[:1]) if action in ("place", "insert") and result is None else set()
            if action == "place" and uses and result is None and o.get("thing") and BESIDE.search(say.lower()) and (objects[uses[0]]["shape"] in HOSTS or LAID.search(objects[uses[0]]["name"].lower())):
                s["at"] = "in_front"                                                      # a bowl under the filter stands on the floor
            if result:
                look = f"step_{len(steps)}"
                way = {"anticlockwise": 1, "clockwise": -1}.get(s.get("direction"), 0) or (-1 if re.search(r"\btighten", say.lower()) else 1 if re.search(r"\bloosen|\bunscrew", say.lower()) else 0)
                o["shape"] = "custom"
                o["looks"][look] = {"say": say, "shows": (becomes or say)[:300], "part": part, "result": result, "way": way, **how}
                s["after"] = {f"{target}.look": look, **({under: f"{target}.under"} if under else {})}
            elif action in ("change", "open", "flip") or (action == "place" and part and not uses and HANGS.search(part)) or (action == "remove" and part and target not in put):
                s["action"] = "check"                                                     # nothing moves for good: a look at the right place
            continue
        if action in ("insert", "place") and o["shape"] == "needle" and uses and objects[uses[0]]["shape"] == "spool":
            s["after"] = {uses[0]: "rest"}                                                # the thread goes through the eye, the reel doesn't
        if sheet_like(o["name"]) and (action == "press" and not re.search(r"\bfold", say.lower()) or action == "cut" and uses and "square" in say.lower() and not o["looks"]):
            o["square"] = o.get("square") or action == "cut"                              # flattened, or cut to size before anything is folded
            continue
        if sheet_like(o["name"]) and action in ("change", "place", "flip", "wipe") and uses and RUBBED_ON.search(say.lower()):
            s["action"] = "wipe"                                                          # glue on a flap: the sheet stays as it is folded
            continue
        if sheet_like(o["name"]) and action in ("change", "place", "flip", "check") and re.search(r"\bdiamond|\bcorner (is )?(pointing|facing|towards)", say.lower()) and not o["looks"] and not re.search(r"\bfold", say.lower()):
            o["diamond"], s["action"] = True, "check"                                     # laid with a corner towards you, before anything is folded
            continue
        if action == "cut" and o["shape"] in FOODS or action in ("place", "pour", "sprinkle", "stir", "crack", "scoop", "heat", "wait", "rinse", "wipe", "flip", "insert", "hit"):
            put |= set(uses[:1]) if action in ("place", "insert") else set()
            continue                                                                      # acted out without a look
        if action == "remove" and (target in put or not becomes):
            continue                                                                      # it comes off what it was put on, or its words have to do
        if action == "change" or (o["shape"] == "custom" and (becomes and action != "check" or action != "check" and FORM.search(say.lower()))) \
                or (action == "open" and becomes):
            look = f"step_{len(steps)}"
            o["shape"] = "custom"                                                         # only things built from parts change their look
            o["looks"][look] = {"say": say, "shows": (becomes or say)[:300], "part": None, "result": None, "way": 0}
            s["after"] = {f"{target}.look": look}
    seen: set[str] = set()                                            # "slide the plant out of its pot": then that is where it is to begin with
    for s in steps:
        i = s["target"]
        if s["action"] == "remove" and i and not s.get("after") and i not in seen and objects[i].get("thing") not in GROUND and (on := _from(s["say"], i, objects, built)):
            objects[i]["on"] = on
        seen |= {x for x in (*s["uses"], i if s["action"] not in ("open", "check", "wait") else None) if x}
    for o in objects.values():                                        # hung up at last: the tv, not the wall it comes with
        if o.get("away") == [o.get("thing")]:
            for name, v in o["looks"].items():
                if v["part"] is None and v["result"] == "on" and HUNG.search(v["say"].lower()):
                    v["part"] = o["thing"]
                    next(s for s in steps if (s.get("after") or {}).get(f"{o['id']}.look") == name)["at"] = o["thing"]
                    break
    _covered(objects, steps)
    out = next((s for s in reversed(steps) if s["action"] == "spray" and objects[s["target"]].get("thing") in ("campfire", "bbq") and objects[s["uses"][0]].get("thing") == "fire_extinguisher"), None)
    if out:                                                           # and by then the fire is out
        o, look = objects[out["target"]], f"step_{steps.index(out) + 1}"
        o["looks"][look] = {"say": out["say"], "shows": out["say"], "part": "flames", "result": "gone", "way": 0}
        out |= {"at": "flames", "after": {f"{o['id']}.look": look}}
    for s in steps:                                                   # a sheet is folded with bare hands ("uses: the plane" is the sheet itself)
        if s.get("after") and sheet_of(objects[s["target"]]):
            s["uses"] = []
    for o in objects.values():
        if o["looks"] and sheet_like(o["name"]) and (o.get("square") or re.search(r"square|origami", o["name"].lower())) and _tips(next(iter(o["looks"].values()))["say"]):
            o["diamond"] = True
    for s in steps:                                                   # "rub a drop of soap over the lenses": with a finger, and the bottle stands by
        if s["action"] == "wipe" and s["uses"] and objects[s["uses"][0]]["shape"] == "bottle" and A_DROP.search(str(s["say"]).lower()):
            kept.add(s["uses"][0])
            s["uses"] = s["uses"][1:]
    used = [i for s in steps for i in [*s["uses"], s["target"]] if i]
    objects = {k: o for k, o in objects.items() if k in used or k in kept}
    for o in objects.values():
        if o.get("thing"):                                                                # drawn from its parts, whatever else it could be drawn as
            o["shape"] = "custom"
    main = next((things.THINGS[o["thing"]]["scene"] for o in built if o["id"] in objects), "")
    if main and not (plan.get("scene") == "outdoors" and main == "floor") and not (plan.get("scene") == "kitchen" and main == "table"):
        plan = {**plan, "scene": main}
    custom = sorted((k for k, o in objects.items() if o["shape"] == "custom"), key=lambda k: (-bool(objects[k]["looks"]), -used.count(k)))
    return {**plan, "objects": list(objects.values()), "steps": steps, "custom": custom[:MAX_CUSTOM]}


# ---------------------------------------------------------------- checking the built things

def _nums(v, n, lo, hi):
    ok = isinstance(v, list) and len(v) == n and all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in v)
    return [round(min(hi, max(lo, float(x))), 3) for x in v] if ok else None


def printed(text: str) -> str:
    """Words short enough to stand on a label."""
    return re.sub(r"[^\w .,:%°+/&'-]", "", str(text))[:28].strip()


def clean_part(p, full: bool = True) -> dict | None:
    """One part, with only known fields and sane numbers. ``full``: it has to stand on its own (not a change to a part)."""
    if not isinstance(p, dict) or not slug(p.get("id")):
        return None
    out = {"id": slug(p["id"])}
    if slug(p.get("of")):
        out["of"] = slug(p["of"])
    if p.get("form") in FORMS or p.get("form") in MORE:
        out["form"] = p["form"]
    for k, lo, hi in (("size", 0.05, 250), ("at", -250, 250), ("turn", -720, 720)):
        if v := _nums(p.get(k), 3, lo, hi):
            out[k] = v
    path = [q for q in (_nums(x, 3, -250, 250) for x in p.get("path") or []) if q]
    path = [q for i, q in enumerate(path) if i == 0 or q != path[i - 1]][:48]
    if len(path) > 1:
        out["path"] = path
    points = [q for q in (_nums(x, 2, -250, 250) for x in p.get("points") or []) if q][:60]
    if len(points) > 2:
        out["points"] = points
    for k, lo, hi in (("thick", 0.05, 30), ("width", 0.1, 100)):
        if isinstance(p.get(k), (int, float)) and p[k] > 0:
            out[k] = round(min(hi, max(lo, float(p[k]))), 3)
    if re.fullmatch(r"#[0-9a-fA-F]{6}", str(p.get("color", ""))):
        out["color"] = p["color"]
    if p.get("finish") in FINISHES or p.get("finish") in SHINES:
        out["finish"] = p["finish"]
    for k, lo, hi in (("round", 0, 30), ("gap", 0.05, 50), ("taper", 0, 6), ("turns", 1, 30), ("bend", 0.2, 100)):               # what things.py uses besides
        if isinstance(p.get(k), (int, float)) and not isinstance(p[k], bool) and math.isfinite(p[k]):
            out[k] = round(min(hi, max(lo, p[k])), 3)
    for k in ("face", "spot", "up"):
        if v := _nums(p.get(k), 3, -250, 250):
            out[k] = v
        elif not full and k in p and p[k] is None:            # no longer
            out[k] = None
    for k in ("closed", "smooth"):
        if p.get(k) is True:
            out[k] = True
    hole = [q for q in (_nums(x, 2, -250, 250) for x in p.get("hole") or []) if q][:48] if isinstance(p.get("hole"), list) else []
    if len(hole) > 2:
        out["hole"] = hole
    if p.get("piece") in PIECES:
        out["piece"] = p["piece"]
    if p.get("form") == "label" and isinstance(p.get("text"), str):
        out["text"] = printed(p["text"])
        out["ink"] = p["ink"] if re.fullmatch(r"#[0-9a-fA-F]{6}", str(p.get("ink", ""))) else "#23272d"
    if not full:
        return out
    if out.get("form") == "sheet" and "points" not in out and "size" in out and out["size"][1] > 3 and min(out["size"][0], out["size"][2]) < 1:
        out["form"] = "box"                                   # a sheet lies flat: one given as tall and thin is meant to stand up
    if out.get("form") in ("cord", "ribbon", "row"):
        return out if "path" in out else None
    return out if "form" in out and ("size" in out or "points" in out) else None


def _shift(p: dict, by) -> dict:
    move = {k: [round(a + b, 3) for a, b in zip(p.get(k, [0, 0, 0]), by, strict=True)] for k in ("at",)}
    return {**p, **move, **({"path": [[round(a + b, 3) for a, b in zip(q, by, strict=True)] for q in p["path"]]} if "path" in p else {})}


def _join(parts: list[dict]) -> list[dict]:
    """A part hanging in the air, touching nothing, is moved until it touches the rest."""
    def gap(p, q):                                                    # how far p has to go, along each axis, to meet q
        (a, b), (c, d) = _extent(p), _extent(q)
        return [c[i] - b[i] if b[i] < c[i] else d[i] - a[i] if a[i] > d[i] else 0.0 for i in range(3)]
    left = sorted(parts, key=lambda p: -math.prod(b - a for a, b in zip(*_extent(p), strict=True)))
    fixed = [left.pop(0)]
    floor = min(_extent(p)[0][1] for p in parts)
    while left:
        p, q = min(((p, q) for p in left for q in fixed), key=lambda x: math.hypot(*gap(*x)))
        left.remove(p)
        g = gap(p, q)
        fixed.append(_shift(p, [x + math.copysign(0.2, x) if x else 0 for x in g]) if math.hypot(*g) > 0.3 and _extent(p)[0][1] > floor + 0.5 else p)
    by = {p["id"]: p for p in fixed}
    return [by[p["id"]] for p in parts]


def clean_build(d, centred: bool = False) -> dict:
    """{"build": parts, "looks": {name: {change, gone}}} from a model's answer: on the table, in the middle, a size that fits
    the scene. Looks that change nothing are dropped, so a step can't claim a change that isn't there."""
    d = d if isinstance(d, dict) else {}
    parts = list({p["id"]: p for p in map(clean_part, (d.get("parts") or d.get("build") or [])[:MAX_PIECES]) if p}.values())
    if not parts:
        raise ValueError("no usable parts")
    made = d.get("made") is True                              # worked out here (things.py, moves.py): it is where it should be
    centred = centred or made
    if not centred and not d.get("looks"):
        parts = _join(parts)
    ext = [_extent(p) for p in parts]
    lo, hi = [min(e[0][i] for e in ext) for i in range(3)], [max(e[1][i] for e in ext) for i in range(3)]
    size = max(hi[i] - lo[i] for i in range(3))
    k = 1 if centred else 60 / size if size > 60 else 3 / size if size < 1.5 else 1               # a wardrobe is shown small, a pin large
    mid = [0, 0, 0] if centred or (d.get("looks") and abs(lo[1]) < 0.1 and size <= 60) else [(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]

    def move(p):
        q = dict(p)
        for f in ("size", "points"):
            if f in q:
                q[f] = [round(x * k, 3) for x in q[f]] if f == "size" else [[round(x * k, 3) for x in y] for y in q[f]]
        for f in ("thick", "width"):
            if f in q:
                q[f] = round(q[f] * k, 3)
        if "at" in q or "form" in q:
            q["at"] = [round((x - m) * k, 3) for x, m in zip(q.get("at", [0, 0, 0]), mid, strict=True)]
        if "path" in q:
            q["path"] = [[round((x - m) * k, 3) for x, m in zip(y, mid, strict=True)] for y in q["path"]]
        return q
    parts = [move(p) for p in parts]
    now, looks = {p["id"]: p for p in parts}, {}
    given = d.get("looks") or []
    given = [{"name": n, **v} for n, v in given.items()] if isinstance(given, dict) else [x for x in given if isinstance(x, dict)]
    for x in given[:MAX_LOOKS]:
        name = str(x.get("name") or "")
        name = name if re.fullmatch(r"[a-z0-9_]{1,30}", name) and name != "start" else slug(name) or "later"
        change, before = [], dict(now)
        cut = [move(q) for q in map(clean_part, (x.get("cut") or [])[:MAX_PIECES]) if q]      # a sheet is divided along its creases first
        now.update((q["id"], q) for q in cut)
        for p in (x.get("change") or [])[:MAX_PIECES]:
            q = clean_part(p, full=not isinstance(p, dict) or slug(p.get("id")) not in now)
            if q:
                q = move(q)
                below = _extent({**now.get(q["id"], {}), **q})[0][1]
                if made:
                    pass
                elif below < -0.02 and "path" in q:
                    q["path"] = [[a, round(b - below, 3), c] for a, b, c in q["path"]]
                elif below < -0.02:
                    a, b, c = q.get("at") or now.get(q["id"], {}).get("at", [0, 0, 0])
                    q["at"] = [a, round(b - below, 3), c]                         # nothing sinks into the table
                change.append(q)
                now[q["id"]] = {**now.get(q["id"], {}), **q}
        moves = [m for m in map(clean_move, x.get("move") or []) if m]
        gone = [g for g in map(slug, x.get("gone") or []) if g in now]
        for g in gone:
            now.pop(g)
        if now != before and now:
            looks[name] = {"change": change, **({"cut": cut} if cut else {}), **({"gone": gone} if gone else {}),
                           **({"move": moves} if moves else {}), **({"back": True} if x.get("back") is True else {}), **({"fade": gone} if gone and x.get("fade") else {})}
        elif not now:
            now = before
    tool = clean_tool(d.get("tool"))
    return {"build": parts, **({"looks": looks} if looks else {}), **({"made": True} if made else {}), **({"tool": tool} if tool else {})}


def clean_move(m) -> dict | None:
    """A stiff movement of some parts (moves.py)."""
    if not isinstance(m, dict) or not isinstance(m.get("ids"), list):
        return None
    out = {"ids": [slug(i) for i in m["ids"][:MAX_PIECES]], "about": _nums(m.get("about"), 3, -250, 250), "axis": _nums(m.get("axis"), 3, -1, 1), "by": _nums(m.get("by"), 3, -250, 250)}
    one = _nums([m.get("deg", 0), m.get("lift", 0)], 2, -720, 720)
    return {**out, "deg": one[0], **({"lift": one[1]} if one[1] else {})} if one and all(out.values()) else None


def clean_tool(t) -> dict | None:
    """How a thing is held (things.py)."""
    if not isinstance(t, dict):
        return None
    out = {k: v for k in ("grip", "along", "nozzle", "spray", "mouth") if (v := _nums(t.get(k), 3, -250, 250))}
    out |= {k: v[0] for k, hi in (("thick", 20), ("tilt", 90)) if (v := _nums([t.get(k)], 1, 0, hi))}
    out |= {"hold": t["hold"]} if t.get("hold") in ("power", "upright", "pinch", "wide", "flat") else {}
    return {**out, **({"stands": True} if t.get("stands") is True else {})} if "grip" in out and "hold" in out else None


# ---------------------------------------------------------------- what can't be drawn is said, not faked

def undrawn(s: dict, objects: dict) -> str | None:
    """Why this step can't be acted out truthfully, or None if it can."""
    a, uses, t = s.get("action"), [objects[u] for u in s.get("uses") or [] if u in objects], objects.get(s.get("target"))
    held = uses[0] if uses else None
    after = s.get("after") or {}
    for ref, look in after.items():
        oid, _, part = ref.partition(".")
        if part == "look" and look not in (objects.get(oid, {}).get("looks") or {}):
            return "the change could not be built"
    if after:
        return None
    if any(o["shape"] == "custom" and not o.get("build") for o in [*uses, t] if o):
        return "something in it could not be built"
    if a in ("change", "open"):
        return "nothing says what changes"
    if a in ("place", "insert") and not (held and t):
        return "it needs two things"
    if a in ("place", "insert") and t["shape"] not in HOSTS and re.search(r"\b(apply|squirt|dab|smear|drops? of|a (bit|little|blob|drop) of)\b", str(s.get("say", "")).lower()):
        return "only some of it goes on, not the whole thing"
    if a == "pour" and not (held and t and (held["shape"] in POURS or (held.get("tool") or {}).get("mouth") or any(p.get("form") == "cup" for p in held.get("build") or []))):
        return "nothing to pour from"
    if a == "sprinkle" and not (held and t and held["shape"] in POURS):
        return "nothing to shake it from"
    if a == "cut" and not (held and t and (BLADES.search(held["name"].lower()) or held.get("thing") == "saw") and (t["shape"] in FOODS or t.get("build"))):
        return "the cut could not be built"
    if a == "crack" and not (held and held["shape"] == "egg" and t):
        return "there is no egg"
    if a == "hit" and not (held and held["shape"] == "hammer" and t):
        return "there is no hammer"
    if a == "spray" and not (held and t and (held.get("tool") or {}).get("nozzle")):
        return "nothing to spray with"
    if a == "scoop" and not (len(uses) == 2 and t and held["shape"] in ("ladle", "spatula", "spoon")):
        return "it needs a ladle or a spatula"
    if a in ("wipe", "twist", "press", "flip", "heat", "stir", "check", "remove") and not t:
        return "it is not clear what is worked on"
    if a == "heat" and t and t["shape"] not in ("pan", "fryingpan", "pot", "kettle", "stove"):
        return "only a pan on the hob is drawn heating"
    if a in ("shake", "rinse") and not held:
        return "nothing is held"
    return None


# ---------------------------------------------------------------- building one thing

_SHEET = re.compile(r"\b(paper|sheet|card|cardboard|napkin|serviette|letter|leaflet|note|page|foil|origami|newspaper|cloth|towel|sheet|blanket|scarf|bandana|"
                    r"handkerchief|shirt|t-?shirt|tee|wrap|tortilla)\b")
_FOLDS = re.compile(r"\b(un)?fold|\bcreas|\bflap|\bin half\b|\bturn (it|the \w+) over\b")
_TEE = [(-13, -34), (-5, -34), (0, -31), (5, -34), (13, -34), (30, -24), (24, -13), (18, -17), (18, 34), (-18, 34), (-18, -17), (-24, -13), (-30, -24)]


def sheet_of(o: dict) -> Sheet | None:
    """A sheet to fold, if that is what this thing is and what is done to it."""
    name, looks = o["name"].lower(), o.get("looks") or {}
    if o.get("thing") and not (o["thing"] == "shirt" and not any(v["part"] for v in looks.values())):
        return None
    if not _SHEET.search(name) or 2 * sum(bool(_FOLDS.search(f"{v['say']} {v['shows']}".lower())) for v in looks.values()) < len(looks) or not looks:
        return None
    cloth = bool(re.search(r"napkin|serviette|cloth|towel|blanket|scarf|bandana|handkerchief|shirt|tee", name))
    if re.search(r"shirt|\btee", name):
        outline = _TEE
    else:
        w, d = (40, 40) if cloth else (18, 18) if o.get("square") or re.search("square|origami|napkin|note", name) else (30, 45) if "news" in name else (21, 29.6)
        outline = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
        if o.get("diamond"):
            outline = [(round((x - z) * math.sqrt(0.5), 3), round((x + z) * math.sqrt(0.5), 3)) for x, z in outline]
    color = str(o.get("color") or "")
    return Sheet(outline, color if re.fullmatch(r"#[0-9a-fA-F]{6}", color) else "#f4f1e8", "cloth" if cloth else "food" if "tortilla" in name else "paper")


def _tips(say: str) -> list[str]:
    """The sides of the corners a fold starts from, when they are called just "the left corner": the square stands on its corner."""
    start = re.split(r"\b(?:to|into|onto|so|until|towards?|together)\b", say.lower())[0]
    return [] if re.search(r"\b(top|bottom|upper|lower)[- ](left|right)\b|\b(top|bottom) (two )?corners\b", start) else \
        list(dict.fromkeys(re.findall(r"\b(left|right|top|bottom)\b(?=(?: and (?:the )?(?:left|right|top|bottom))?(?: side| hand)? corners?\b)", start)))


def _by_tips(folds: list[dict], tips: list[str]) -> list[dict]:
    """The folds of a square that stands on its corner: a tip is the sheet's edge that way."""
    def to(side, place):
        line = "vertical middle line" if side in ("left", "right") else "horizontal middle line"
        across = {"left": "right", "right": "left", "top": "bottom", "bottom": "top"}[side]
        return line if "middle" in place else f"{across} edge" if "corner" in place or "edge" in place else place
    return [{**folds[min(i, len(folds) - 1)], "from": f"{t} edge", "to": to(t, folds[min(i, len(folds) - 1)]["to"])} for i, t in enumerate(tips)]


def _meant(f: dict, say: str) -> list[dict]:
    """A fold with an edge that can't be laid where it says, such as the slanting one beside the nose of a paper plane: the corner on that side goes there."""
    start, end, say = f["from"], f["to"], say.lower()
    upright = end == "vertical middle line"
    slants = re.search(r"\b(slant|diagonal|slop|angled)", say) and start in (("left edge", "right edge") if upright else ("top edge", "bottom edge"))
    if end not in ("vertical middle line", "horizontal middle line") or not slants and start not in (("top edge", "bottom edge") if upright else ("left edge", "right edge")):
        return [f]
    one, two = (("top", "bottom"), ("left", "right")) if upright else (("left", "right"), ("top", "bottom"))
    own = start.split()[0]
    along = own if own in one else next((x for x in one if re.search(rf"\b{x}\b", say)), one[0])
    sides = [own] if own in two else [x for x in two if re.search(rf"\b{x}\b", say)] or list(two)
    return [{**f, "from": f"{along} {x} corner" if upright else f"{x} {along} corner"} for x in sides]


def _ask(ask: str, use, **blanks):
    """What ``use`` makes of the model's answer; asked again if that is nothing. Yields what to ask, and is sent the answer (None: there was none)."""
    for again in (False, True):
        try:
            got = use((yield {"ask": ask, "blanks": blanks, "again": again}))
        except (ValueError, KeyError, TypeError, IndexError, AttributeError):       # nothing in it that can be drawn
            continue
        if got:
            return got
    return None


def building(o: dict, title: str, others: list[str] = ()):
    """{"build": ..., "looks": ...} for a custom thing: its parts, then one request for each later change. A generator of asks (see _ask)."""
    looks = list((o.get("looks") or {}).items())[:MAX_LOOKS]
    sheet = sheet_of(o)
    if sheet:
        out, done = {"build": sheet.parts(), "looks": {}}, []
        for name, look in looks:
            say, shows = look["say"], look["shows"]
            corners = sheet.outline()
            xs, zs = [c[0] for c in corners], [c[1] for c in corners]
            tips = _tips(say) if o.get("diamond") else ()

            def use(a, sheet=sheet, tips=tips, say=say):
                if tips and a.get("folds"):
                    a = {**a, "folds": _by_tips(a["folds"], tips)}
                folds = [(f["from"], f["to"], 80 if f.get("stands") else 180) for x in a.get("folds") or [] for f in _meant(x, say)]
                if folds:
                    top = all(f.get("layer") == "top" for f in a["folds"])
                    for only_top in dict.fromkeys((top, False)):                          # a corner that isn't in the top layer after all
                        try:
                            if got := sheet.step(lambda s, only_top=only_top: (a.get("unfold") and s.unfold(), s.fold(folds, only_top))[1]):
                                return got
                        except ValueError:
                            if not only_top:
                                raise
                    return None
                if a.get("unfold"):
                    return sheet.step(Sheet.unfold)
                return sheet.step(Sheet.turn_over) if a.get("turn_over") else {"other": True} if a.get("other") else None
            again = re.match(r"(now |then )?(unfold|open (it|the \w+) (up|out|again|back|flat))\b", say.lower()) and sheet.step(Sheet.unfold)
            got = again or (yield from _ask("fold", use, name=o["name"], shape={3: "a triangle", 4: "four-sided"}.get(len(corners), f"{len(corners)}-sided"),
                                  w=f"{max(xs) - min(xs):.0f}", d=f"{max(zs) - min(zs):.0f}", say=say, shows=shows,
                                  before="Done so far: " + " ".join(done) if done else "Nothing has been folded yet."))
            if not got or got.get("other"):
                break                                           # no longer flat: said in words, and so is what comes after it
            out["looks"][name] = got
            done.append(say)
        return clean_build(out)

    if o.get("thing"):
        parts, joints, tool = things.make(o["thing"], str(o.get("color") or ""), f"{title} {o['name']} " + " ".join(f"{v['say']} {v['part'] or ''}" for _, v in looks) + " ".join(o.get("dirt", {})))
        if o.get("bare"):
            parts, joints, tool = things.bare(parts, joints)
        return (yield from acting(o, looks, title, parts, joints, tool or (things.in_hand(o["thing"]) if o.get("in_hand") else None)))
    wanted = o.get("wanted") or []
    moving = [v["part"] for _, v in looks if v["part"]]
    own = str(o.get("color") or "")

    def use(a):
        key = alike(str(a.get("same_as") or ""), o["name"], wanted, moving)
        if key in map(things.find, others) and things.find(o["name"]) != key:
            key = None                                        # a new flapper for the toilet is not another toilet
        if key:
            o["thing"] = key
            return things.make(key, own, " ".join([title, o["name"], *(v["say"] for _, v in looks)]))
        return kinds.described(a, o["name"], own, wanted, moving) if a.get("body") in kinds.BODIES else None
    got = yield from _ask("describe", use, name=o["name"], title=title, color=f"Its main colour is {own}." if own else "",
                          others=f"Leave out what is drawn separately: {', '.join(others)}.\n" if others else "",
                          looks=(NEEDS.format(list="\n".join(f"- {v['say']}" for _, v in looks)) if looks else "") + (NAMED.format(named=", ".join(w.replace("_", " ") for w in wanted)) if wanted else ""))
    if got:
        return (yield from acting(o, looks, title, *got))
    out = yield from _ask("build", clean_build, name=o["name"], title=title, color=f"Its main colour is {o['color']}. " if o.get("color") else "",
                          others=f" These are built separately, so leave them out: {', '.join(others)}." if others else "",
                          looks=LOOKS.format(named=f", with these names as id (or as of, if it takes several pieces): {', '.join(wanted)}" if wanted else "", list="\n".join(f"- {v['say']}" for _, v in looks)) if looks or wanted else "")
    if not out:
        return None
    for p in out["build"]:
        p.setdefault("of", re.sub(r"_?\d+$", "", p["id"]) or p["id"])
    return (yield from acting(o, looks, title, out["build"], {}))


def alike(same: str, name: str, wanted: list[str], moving: list[str]) -> str | None:
    """The ready-made thing that the model says this one is, if it has the parts that the steps move and most of those they name."""
    key = slug(same) if slug(same) in things.THINGS else things.find(same) if same.strip().lower() not in ("", "none", "no", "other") else None
    if not key or key in GROUND or key in things.SMALL or key == "house" and "house" not in name.lower() or things.unlike(key, name):
        return None
    has = things.names(key)
    if (own := things.match(has, name, sure=True)) and not _words(own) & _words(key.replace("_", " ")) and things.find(name) != key:
        return None                                                                       # a wick is in a candle, and is none
    known = [bool(things.match(has, w.removeprefix("new_").replace("_", " "))) for w in wanted]
    return key if all(things.match(has, m.removeprefix("new_").replace("_", " ")) for m in moving) and 2 * sum(known) >= len(known) else None


def acting(o: dict, looks: list, title: str, parts: list[dict], joints: dict, tool: dict | None = None):
    """A thing going through what the steps do to it. Where its parts go is worked out; the model is only asked how it looks
    when something else happens to it. A generator of asks (see _ask)."""
    joints = dict(joints)
    parts = [{"of": p["id"], **p} for p in parts]
    for kind, on in (o.get("dirt") or {}).items():
        names = list(dict.fromkeys(p["of"] for p in parts))
        if kind in names:                                     # it is drawn with it already, such as the wax in a hearing aid
            continue
        on = on if on in names else max(names, key=lambda n: math.prod(b - a for a, b in zip(*_extent(next(p for p in parts if p["of"] == n)), strict=True)))
        parts, joints[kind] = parts + things.dirt(parts, on, kind), {"with": on}
    body = Body(parts, joints)
    known = {n: n for n in body.names}

    def called(name):
        """What the built thing calls the part that a step names."""
        if name and name.startswith("new_") and (old := called(name[4:])):
            known[name] = body.spare(old)
        elif name and name not in known:
            known[name] = things.match(body.names, name)
        return known.get(name)
    for v in o.get("wanted") or []:
        called(v)
    ready = bool(o.get("thing"))
    plan = [(name, v, called(v["part"]) or (None if ready or v["result"] in WHOLE else things.spoken(body.names, v["say"]))) for name, v in looks]
    for part in o.get("away") or []:
        body.step(part, "off")
    body.begin([(part or "", v["result"]) for _, v, part in plan if v["result"] and (part or not v["part"])])
    start = {p["id"]: p for p in body.now()}
    out, still, wraps, crossed = {}, [], 0, []
    for name, v, part in plan:
        now, result, say, shows = {p["id"]: p for p in body.now()}, v["result"], v["say"], v["shows"]
        if (not ready or result in (None, "other")) and result not in ("wrapped", "plaited", "giftwrap", "chopped") and (KNOTS.search(f"{say} {shows}".lower()) or (STRINGS.search(o["name"].lower()) and re.search(r"\b(through|under|over|around|behind|cross\w*|tuck\w*)\b", say.lower()))):
            break
        if result == "sewn":
            sewn = things.stitches(body.now(part) if part else body.now(), len(out))
            out[name] = body.other([sewn], [], part or "") if sewn["path"] else None
            continue
        if result == "wrapped":
            round_it = [p for p in (body.now(part) if part else body.now()) if p["of"] != "wrap"]
            out[name] = body.other(things.wrapping(round_it, len(out), wraps, v["color"], v["finish"]), [], "")
            wraps += 2
            continue
        if result == "giftwrap":
            out[name] = body.other(things.giftwrap(body.now(), v["fold"], v["tie"] if re.fullmatch(r"#[0-9a-fA-F]{6}", v["tie"]) else "#b5342c"), [], "")
            continue
        food = [p for p in body.now() if p["of"] in ("flesh", "skin", "stone", "pieces")] if o.get("thing") in things.PRODUCE else []
        if part == "skin" and result == "off" and food and not any(p["of"] == "pieces" for p in food):
            out[name] = body.other(things.peel(food), [p["id"] for p in food if p["of"] == "skin"], "")          # it comes off in curls
            continue
        if result == "chopped" or part == "skin" and result == "off" and any(p["of"] == "pieces" for p in food):
            whole = [p for p in food if p["of"] != "skin" or body.state.get("skin") != "off"]
            bare = body.state.get("skin") in ("off", "gone") or result == "off" or any(p["of"] == "pieces" and p["form"] == "dome" for p in food)
            cut = things.chopped(whole, v.get("cut") or "halves", len(out), None if bare else next((p["color"] for p in food if p["of"] == "skin"), None))
            lost_ = [p["id"] for p in whole] + [p["id"] for p in body.now() if p["of"] in ("stem", "root", "eyes") and body.state.get(p["of"]) == "on"]
            out[name] = body.other(cut, lost_, "pieces")
            continue
        if result == "plaited":
            if v.get("over"):
                crossed += v["over"]
            elif v.get("over") is not None or v.get("tied") and len(crossed) < 6:
                crossed += [("left", "right")[(len(crossed) + (not crossed or crossed[0] == "right")) % 2] for _ in range(9 - len(crossed))]
            new = things.plait(body.now(), crossed, bool(v.get("apart")), bool(v.get("tied")))
            out[name] = body.other(new, [], "") if new else None
            continue
        if result and result != "other" and (part or ready or result in WHOLE):
            look = body.step(part or "", result, v["way"])
            if look:
                out[name] = {**look, "change": [{k: x for k, x in p.items() if k == "id" or now.get(p["id"], {}).get(k) != x} | {k: None for k in ("face", "spot", "up") if k in now.get(p["id"], {}) and k not in p} for p in look["change"]]}
                continue
            still.append(name)                                # it is there already
            continue
        mine = {p["id"]: p for p in body.now(part)} if part else now

        def use(a, name=name, now=now, mine=mine):
            new = clean_build({"build": list(now.values()), "looks": {name: a}}, centred=True).get("looks", {}).get(name)
            if new and not differs(mine, new):
                new["change"] = enlarged(mine, new["change"])
            return new if new and differs(mine, new) else None
        shown = "\n".join(json.dumps({k: x for k, x in p.items() if k in ("id", "form", "size", "at", "turn", "path", "thick", "width", "points", "color")}) for p in mine.values())
        new = yield from _ask("change", use, name=o["name"], title=title, parts=shown, say=say, shows=shows, least=f"{1.5 * least(mine):.1f}")
        if not new:
            if not ready:
                break                                         # what comes later would start from the wrong form
            continue
        body.other(new["change"], new.get("gone", []), part or "")
        out[name] = new
    return {"build": list(start.values()), "looks": out, "made": True, "still": still, "called": known, **({"tool": tool} if tool else {})}


def least(now: dict) -> float:
    """The smallest move that can be seen: a tenth of the thing's size."""
    ext = [_extent(p) for p in now.values()]
    return max(0.5, 0.1 * max(max(e[1][i] for e in ext) - min(e[0][i] for e in ext) for i in range(3)))


def enlarged(now: dict, change: list[dict]) -> list[dict]:
    """A move the right way but too small to see ("ease the slider down a little"), made large enough. Something else has to stay
    where it is: the whole thing shifting a little shows nothing."""
    moves = [math.dist(p["at"], now[p["id"]]["at"]) for p in change if "at" in p and "at" in now.get(p["id"], {})]
    far = max(moves, default=0)
    if far < 0.1 or len(moves) == len(now):
        return change
    k = 1.5 * least(now) / far
    return [{**p, "at": [round(b + k * (a - b), 3) for a, b in zip(p["at"], now[p["id"]]["at"], strict=True)]} if "at" in p and "at" in now.get(p["id"], {}) else p for p in change]


def differs(now: dict, look: dict) -> bool:
    """Would anyone see it? A part that comes or goes, turns by 15 degrees, or moves far enough."""
    enough = least(now)
    if any(g in now for g in look.get("gone", [])):
        return True
    for p in look["change"]:
        old = now.get(p["id"])
        if not old:
            return True
        for k, by in (("at", enough), ("size", enough), ("turn", 15)):
            if k in p and k in old and old.get("form") not in ("cord", "ribbon") and max(abs(a - b) for a, b in zip(p[k], old[k], strict=True)) >= by:
                return True
        for k in ("path", "points"):
            if k in p and (len(p[k]) != len(old.get(k) or []) or max(math.dist(a, b) for a, b in zip(p[k], old[k], strict=True)) >= enough):
                return True
        if p.get("form", old["form"]) != old["form"] or p.get("color", old.get("color")) != old.get("color"):
            return True
    return False


def planning(message: str):
    """The model's plan. A generator of asks (see _ask)."""
    about = [f"{k.replace('_', ' ')}: {', '.join(n for n in things.names(k) if not n.startswith('other '))}" for k in things.mentioned(message)[:3]]
    blanks = {"message": message, "parts": "\nParts that can be drawn, so use these names: " + ". ".join(about) + "." if about else ""}
    plan = yield {"ask": "plan", "blanks": blanks}
    if isinstance(plan, dict) and not plan.get("refuse") and not plan.get("steps") and not plan.get("objects") and isinstance(plan.get("safety"), list) and plan["safety"]:
        plan["refuse"] = f"I can't help with that one. {plan['safety'][0]}"               # a warning and nothing to do is a no, wherever it is put
    if plan is None or isinstance(plan, dict) and not str(plan.get("refuse") or "").strip() and len(plan.get("steps") or []) < 3:
        plan = yield {"ask": "plan", "blanks": blanks, "again": True}
    return plan


def started(plan, message: str = "") -> dict | None:
    """The plan put right and ready to build, or None if it isn't one: a refusal, or nothing at all."""
    if not isinstance(plan, dict) or (str(plan.get("refuse") or "").strip() and not plan.get("steps")):
        return None
    return tidy({k: v for k, v in plan.items() if k != "refuse"}, message)


def finished(t: dict, built: dict[str, dict | None]) -> dict:
    """The tutorial with its things built ({id: what ``building`` made of it}), and what can't be drawn marked."""
    objects = {o["id"]: o for o in t["objects"]}
    for oid, o in objects.items():                            # past the limit nothing was asked for, so it has no looks either
        for k in ("looks", "dirt", "new", "wanted", "away", "square", "diamond", "in_hand", "bare"):
            o.pop(k, None)
        o.update(built.get(oid) or {})
    put = {k for k, o in objects.items() if o.get("on")}      # what has been put somewhere, and so can be taken off again
    for o in objects.values():
        if o.get("on"):
            host, _, part = o["on"].partition(".")
            if host in objects:
                o["on"] = f"{host}.{(objects[host].get('called') or {}).get(part) or 'main'}"
            else:                                             # the bag it was in is not in the picture: it just stands there
                o.pop("on")
    lost = set()                                              # things that no longer look the way they should by now
    for s in t["steps"]:
        o = objects.get(s["target"]) or {}
        if "at" in s and s["at"] != "in_front":
            s["at"] = o.get("called", {}).get(s["at"])
            if not s["at"]:
                s.pop("at")
        if s.get("after") and next(iter(s["after"].values())) in o.get("still", ()):       # nothing left to move: a look at it, or the same gesture
            s.pop("after")
            s["action"] = s["action"] if s["action"] in ("wipe", "hit", "press", "twist", "spray") else "check"
        if s.get("after") and s.get("at") and o.get("thing") and undrawn(s, objects) == "the change could not be built":
            s.pop("after")                                    # how it moves is not known, but where the hand goes is
            s["action"] = "check"
        its = [i for i in (*s["uses"], s["target"]) if i]
        why = undrawn(s, objects) or ("something in it could not be drawn before" if lost & set(its) else None) \
            or ("nothing in the picture would come off" if s["action"] == "remove" and not s.get("after") and s["target"] not in put else None)
        put |= set(s["uses"][:1]) if s["action"] in ("place", "insert") else set()
        if why:
            s["words"] = why
            lost |= {k.split(".")[0] for k in s.pop("after", {}) if not objects[k.split(".")[0]].get("thing")}
    for o in objects.values():
        for k in ("still", "called", "thing"):
            o.pop(k, None)
    return {k: v for k, v in t.items() if k != "custom"}


def _jobs(t: dict) -> dict:
    return {o["id"]: building(o, t.get("title") or "", [x["name"] for x in t["objects"] if x is not o]) for o in t["objects"] if o["id"] in t["custom"]}


def write(message: str, call=call) -> dict:
    """A whole tutorial for a request, ready for tutor.validate(). ``call(prompt, schema)`` asks the model."""
    def run(job, need=False):
        answer = None
        try:
            while True:
                ask = job.send(answer)
                try:
                    answer = call(filled(ask), asks()[ask["ask"]]["schema"])
                except Exception as e:                        # no JSON, no network: a thing that can't be built is said in words
                    if need and (ask.get("again") or not isinstance(e, json.JSONDecodeError)):           # an answer that isn't JSON is asked for once more
                        raise
                    answer = None
        except StopIteration as done:
            return done.value
    plan = run(planning(message), need=True)
    t = started(plan, message)
    if t is None:
        return plan
    jobs = _jobs(t)
    with ThreadPoolExecutor(4) as pool:
        return finished(t, dict(zip(jobs, pool.map(run, jobs.values()), strict=True)))


async def awrite(message: str, call, tell=lambda t: None) -> dict:
    """``write`` for the browser, which has no threads: ``await call(ask)`` gives the model's text. ``tell`` hears how far it is."""
    async def run(job, need=False):
        answer = None
        try:
            while True:
                ask = job.send(answer)
                try:
                    answer = read(await call(ask))
                except Exception as e:
                    if need and (ask.get("again") or not isinstance(e, json.JSONDecodeError)):
                        raise
                    answer = None
        except StopIteration as done:
            return done.value
    plan = await run(planning(message), need=True)
    t = started(plan, message)
    if t is None:
        return plan
    jobs, built = _jobs(t), {}

    async def build(oid, job):
        built[oid] = await run(job)
        tell({"built": len(built), "of": len(jobs)})
    tell({"title": t.get("title"), "steps": [s["say"] for s in t["steps"]], "built": 0, "of": len(jobs)})
    await asyncio.gather(*(build(*j) for j in jobs.items()))
    return finished(t, built)
