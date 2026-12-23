"""Open requests: a tutorial for something the library doesn't have, written by a language model.

Three passes, so that a small free model can do it too:

1. **Plan.** The model writes the steps and names the things in them. Each thing is either one of the library's
   models or "custom", and says how it looks after the steps that change its form (a flat sheet, folded, a boat).
2. **Build.** For every custom thing short requests ask for its parts (boxes, balls, cords and ribbons with sizes in cm)
   and then, one change at a time, for which parts are different afterwards. Paper and cloth are folded exactly
   (folding.py): the model only says which corner goes where. web/tut/custom.js moves the parts from look to look.
3. **Check.** What the model said is not trusted. A thing drawn with a model that doesn't match its name is built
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

from .folding import CORNERS, EDGES, PLACES, Sheet

MAX_CUSTOM, MAX_PARTS, MAX_LOOKS, MAX_PIECES = 6, 16, 10, 60
FORMS = ["box", "cylinder", "cone", "ball", "ring", "cup", "sheet", "cord", "ribbon"]
FINISHES = ["wood", "metal", "plastic", "rubber", "glass", "cloth", "paper", "leather", "food", "skin", "paint"]
SCENES = ["kitchen", "table", "floor", "outdoors"]

# The library models a new tutorial may use, and the names each one is right for. Models made for one repair (a tap that
# comes apart, a cistern, a car's corner) are left out: they would bring their own faults into someone else's tutorial.
FITS = {
    "round": "tomato apple orange lemon lime onion potato peach plum nectarine grapefruit beetroot mango avocado kiwi fruit",
    "bread": "bread toast slice sandwich", "egg": "egg", "ginger": "ginger root turmeric", "bottle": "bottle oil vinegar milk sauce syrup shampoo wine",
    "jar": "jar honey jam jelly marmalade spice paste pickle mayonnaise mustard", "shaker": "shaker salt pepper cinnamon", "bag": "bag cheese crisps rice pasta sugar flour",
    "box": "box carton case", "plate": "plate dish saucer", "bowl": "bowl", "board": "board", "pan": "saucepan pan", "fryingpan": "frying skillet pan wok",
    "pot": "pot casserole", "cup": "cup mug", "jug": "jug pitcher water juice", "kettle": "kettle", "press": "press cafetiere", "spoon": "spoon teaspoon tablespoon",
    "spatula": "spatula turner slice", "knife": "knife", "towel": "towel cloth napkin rag", "stove": "stove hob cooker burner", "sink": "sink basin",
    "screwdriver": "screwdriver", "wrench": "wrench spanner", "hammer": "hammer mallet", "nail": "nail", "pencil": "pencil pen marker", "plunger": "plunger",
    "sandpaper": "sandpaper", "scraper": "scraper", "brush": "brush paintbrush", "lever": "lever", "glue": "glue adhesive", "pump": "pump", "lamp": "lamp",
    "bulb": "bulb", "outlet": "outlet socket", "picture": "picture frame", "planter": "planter pot flowerpot", "plant": "plant houseplant", "sack": "sack compost soil",
    "trowel": "trowel", "ladle": "ladle", "whisk": "whisk", "colander": "colander strainer sieve", "pancake": "pancake crepe", "packet": "packet sachet yeast seeds",
    "dropper": "dropper", "button": "button", "needle": "needle", "spool": "spool thread", "scissors": "scissors shears", "battery": "battery", "tub": "tub margarine butter yoghurt filler",
}
FITS = {k: set(v.split()) | {k} for k, v in FITS.items()}
POURS = {"bottle", "jar", "bag", "cup", "jug", "kettle", "press", "pan", "pot", "fryingpan", "sack", "packet", "dropper", "ladle", "shaker", "trowel"}
FOODS = {"round", "tomato", "bread", "egg", "ginger"}
FLATS = {"plate", "board", "bowl", "pan", "fryingpan", "pot", "cup"}
HOSTS = FLATS | {"jug", "board", "press", "colander", "planter"}
BLADES = re.compile(r"knife|blade|cutter|scissor|shears|saw|peeler|scalpel")
TOOLS = re.compile(r"knife|spoon|spatula|brush|scraper|cloth|sponge|trowel|towel")
KNOWN_PLACE = re.compile(r"\b(take|get|gather|set|lay|put|place|start|prepare)\b")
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
    "cut": "a knife or scissors on the target", "stir": "a spoon in the target", "wipe": "rub the target with a cloth, brush or sandpaper",
    "twist": "turn the target, by hand or with a tool (say the direction)", "press": "push down on the target", "insert": "push the held thing into the target",
    "remove": "take the target off what it is on", "rinse": "hold a thing under the tap", "hit": "hammer a nail", "crack": "break an egg into the target",
    "scoop": "a ladle or spatula moves the second used thing to the target", "flip": "turn the target over", "shake": "shake the held thing",
    "change": "hands (or a held tool) change the target's form or move one of its parts: fold, tie, wrap, roll, bend, peel, pull, push, slide, open",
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
- objects: every physical thing handled or worked on, at most {max_objects}: {{name, shape, color}}. name: one or two plain words, each different.
  shape is one of: {shapes}.
  Use one of these ONLY if the thing really is that. For anything else use "custom": it is then built from parts.
  color is the real colour, like #c0392b.
  Something worked on while it is on something else is ONE custom object with it: a tie on a shirt collar, a lace in a shoe, a hinge on a door.
  A piece that has come off, or a new part to fit, is an object of its own.
- steps: 4 to {max_steps}: {{say, action, uses, target, becomes}}. Every tool and material they name is in objects.
  say: one short instruction, one movement only, but exact: where, which way, how far or how hard, and what to look for. Not "Hit the
  base" but "Tap around the rim of the base until the cylinder drops out". For folding: which edge or corner goes where, one fold at a time.
  action: {actions}.
  uses: names of what the hand holds (at most two; empty if bare hands). target: the name of the object that is acted on.
  becomes: ONLY when the step changes the form of its target (folded, tied, wrapped, opened, taken apart): one sentence on exactly
  what the target looks like after it, so that someone could draw it. Leave it out for every other step.
  Also: tip (optional), direction (clockwise or anticlockwise, for twist), wait_s (seconds, for wait and heat).
If it is dangerous enough to need a professional (gas, mains electricity, structural work, car brakes), or harmful, set
refuse to one sentence saying why, and leave objects and steps empty. If it is not a hands-on task, set refuse to say so."""

BUILD = """You build 3D models from simple parts. Build: {name} (for the tutorial "{title}").
{color}Real size in cm: a hand is 18 long, a mug 9 high, a keyboard 45 wide. x is right, y is up, z is towards the viewer. The thing stands on a table: the table is y = 0 and
the middle of the thing is x = 0, z = 0. Use 1 to {max_parts} parts, enough that anyone would recognise it.
Build only what the name says: a "mug handle" is the loose handle without the mug, a "wheel" is the wheel without the suitcase.{others}

Each part: {{id, form, size, at, turn, color, finish}}.
- form: box; cylinder (upright); cone (point up); ball; ring (lying flat); cup (hollow, open at the top);
  sheet (thin and flat; points gives its outline as [x, z] pairs around its middle); cord (round string, wire or pipe) and
  ribbon (flat strip: tie, belt, tape), which both run through path, a list of 3 to 10 [x, y, z] points, with thick or width.
- size: [width x, height y, depth z]. at: [x, y, z] of the part's MIDDLE, so a part that is 4 high on the table has y = 2.
- turn: degrees about x, y and z; [0, 0, 90] lays an upright cylinder along x.
- color: real colours like #8a5a2b. finish: {finishes}.
Parts that belong together must touch.

Example, a mug: {{"parts": [{{"id": "body", "form": "cup", "size": [8, 9, 8], "at": [0, 4.5, 0], "turn": [0, 0, 0], "color": "#d9e2e8", "finish": "plastic"}},
{{"id": "handle", "form": "cord", "path": [[4, 7.5, 0], [6.5, 7, 0], [6.5, 3, 0], [4, 2.5, 0]], "thick": 1, "color": "#d9e2e8", "finish": "plastic"}}], "looks": []}}
{looks}
Answer with JSON only, on one line, leaving out what does not apply (turn when it is [0, 0, 0], points, path)."""

LOOKS = """
It changes during the tutorial, so make each piece that moves on its own a separate part:
{list}
Give the parts as they are at the START, before any of that."""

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
        "steps": _arr(_obj({"say": _str(140, 12), "action": {"type": "string", "enum": list(ACTIONS)}, "uses": _arr(_s, 2), "target": _s, "becomes": _str(200), "tip": _str(140),
                            "direction": {"type": "string", "enum": ["clockwise", "anticlockwise"]}, "wait_s": _n},
                           ["say", "action", "uses", "target"]), max_steps)},
        ["title", "kind", "intro", "scene", "safety", "objects", "steps"])


_part = {"id": _s, "form": {"type": "string", "enum": FORMS}, "size": _xyz, "at": _xyz, "turn": _xyz, "path": _arr(_xyz, 10), "thick": _n, "width": _n,
         "points": _arr({"type": "array", "items": _n, "minItems": 2, "maxItems": 2}, 10), "color": _s, "finish": {"type": "string", "enum": FINISHES}}
_LINES = ["cord", "ribbon"]                       # run through a path; everything else has a size and a place, which a small model leaves out if it may
_solid = _obj({k: v for k, v in _part.items() if k not in ("path", "thick", "width")} | {"form": {"type": "string", "enum": [f for f in FORMS if f not in _LINES]}},
              ["id", "form", "size", "at", "color", "finish"])
_line = _obj({k: v for k, v in _part.items() if k not in ("size", "at", "turn", "points")} | {"form": {"type": "string", "enum": _LINES}, "path": {**_part["path"], "minItems": 2}},
             ["id", "form", "path", "color", "finish"])
BUILD_SCHEMA = _obj({"parts": {**_arr({"anyOf": [_solid, _line]}, MAX_PARTS), "minItems": 1}}, ["parts"])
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
        "plan": ask(PLAN, plan_schema(MAX_OBJECTS, MAX_STEPS), 2600, {"message": 500}, "\nYour last answer stopped too early. Give every step, from the start to the finished result.",
                    max_objects=MAX_OBJECTS, max_steps=MAX_STEPS, shapes=", ".join(FITS), actions="; ".join(f"{k} ({v})" for k, v in ACTIONS.items())),
        "build": ask(BUILD, BUILD_SCHEMA, 1500, {"name": 40, "title": 80, "color": 60, "others": 400, "looks": 5000}, max_parts=10, finishes=", ".join(FINISHES)),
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
ODD = [(r"\btea ?bags?\b|\btea ?pot|\b(hand|bin|sleeping|sand)[ -]?bag|\bglue stick|\blip ?brush|\bcup ?cake|\begg ?(box|carton)|\bpancake mix", None),
       (r"\b(plant|flower) ?pot", "planter"), (r"\b(frying|saute) ?pan|\bskillet", "fryingpan"), (r"\bwatering can", "jug")]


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


def _find(ref, objects: dict) -> str | None:
    """The object a step means: by its name, or by the word it shares with one ("the paper" for "sheet of paper")."""
    i = slug(ref)
    if not i or i in objects:
        return i or None
    w = _words(i.replace("_", " ")) - {"the", "a", "of", "end", "side", "piece"}
    best = max(objects, key=lambda k: len(w & _words(objects[k]["name"])), default=None)
    return best if best and w & _words(objects[best]["name"]) else None


def tidy(plan: dict) -> dict:
    """The plan with sound references, honest shapes, and a look for every step that changes something's form."""
    objects, steps = {}, []
    for o in plan.get("objects") or []:
        if isinstance(o, dict) and (oid := slug(o.get("name") or o.get("id"))) and oid not in objects:
            shape, name = str(o.get("shape", "custom")).lower(), str(o.get("name") or oid.replace("_", " "))
            objects[oid] = {**o, "id": oid, "name": name, "shape": shape if fits(name, shape) else library_shape(name) or "custom", "looks": {}}
    if any(re.search(r"\b(soil|compost|potting|cactus|seedling|seeds?|plants?|bulbs?|herbs?)\b", o["name"].lower()) for o in objects.values()):
        for o in objects.values():                                                        # a pot next to soil is a plant pot
            if o["shape"] == "pot" or (o["shape"] == "custom" and re.search(r"\bpot$", o["name"].lower())):
                o["shape"] = "planter"
    put: set[str] = set()
    inside: dict[str, str] = {}                                                           # what was poured or put in where: later steps on it mean the pot
    kept: set[str] = set()                                                                # the jar the butter came from stays in the picture
    done = []                                                                             # what has been worked on, latest last
    for s in plan.get("steps") or []:
        if not isinstance(s, dict) or not str(s.get("say") or "").strip():
            continue
        action, say, becomes = s.get("action"), str(s["say"]), str(s.get("becomes") or "").strip()
        uses = [u for u in dict.fromkeys(_find(x, objects) for x in s.get("uses") or []) if u][:2]
        target = _find(s.get("target"), objects)
        if target is None and action not in ("wait", "shake", "rinse"):                   # not said: the thing its words name
            rest = {k: o for k, o in objects.items() if k not in uses} or objects
            target = _find(say, rest) or (next(iter(rest)) if len(rest) == 1 else None)
            if target is None and plan.get("kind") == "repair" and action in ("change", "twist", "press", "check") and done and done[-1] not in uses:
                target = done[-1]                                                         # "loosen the bolt": the one on what is being repaired
        if target in uses:                                                                # a thing is not used on itself
            uses = [u for u in uses if u != target]
        if action == "cut" and target and objects[target]["shape"] in FOODS and not re.search(r"\bsqueez|\bjuice\b", say.lower()) \
                and not any(BLADES.search(objects[u]["name"].lower()) for u in uses):
            blade = next((k for k, o in objects.items() if o["shape"] == "knife"), "knife")                 # nobody said with what
            objects.setdefault(blade, {"id": "knife", "name": "knife", "shape": "knife", "color": "", "looks": {}})
            uses = [blade]
        if action == "remove" and uses and target and not TOOLS.search(objects[uses[0]]["name"].lower()) and objects[target]["shape"] in HOSTS:
            uses, target = [], uses[0]                                                    # "take the tea bag out of the mug": the bag is what comes off
        into = re.search(r"\b(?:in|into|to|onto|on|over)\s+(?:the|a|your)?\s*([a-z ]+)", say.lower())
        host = _find(into[1], objects) if into and action in ("scoop", "pour", "sprinkle", "place") else None
        if host and host != target and target and objects[host]["shape"] in HOSTS and objects[target]["shape"] not in HOSTS - {"jug"}:      # "add sugar to the jug", with the sugar as target
            uses, target = [*(u for u in uses if u != host), target][-1:] if action != "scoop" else [target], host
            action = "sprinkle" if action == "scoop" and objects[uses[0]]["shape"] in POURS else action
        if not uses and target and action in ("place", "insert", "pour", "sprinkle", "scoop"):       # "serve on the plate": what was just made
            what = _find(say, {k: o for k, o in objects.items() if k != target}) or next((d for d in reversed(done) if d != target), None)
            uses = [what] if what else []
        if action in ("pour", "place", "sprinkle") and target and uses and objects[uses[0]]["shape"] == "glue":
            action = "wipe"                                                               # squeezed out along it, nozzle down
        if action == "scoop" and len(uses) == 1 and not TOOLS.search(objects[uses[0]]["name"].lower()) and objects[uses[0]]["shape"] != "ladle":
            action = "place"
        if target in inside and action in ("place", "insert", "pour", "sprinkle", "press", "stir") and inside[target] not in uses:
            target = inside[target]
        if action in ("pour", "sprinkle", "place", "insert") and uses and target and objects[target]["shape"] in HOSTS \
                and not TOOLS.search(objects[uses[0]]["name"].lower()):                    # a brush dipped in water comes out again
            inside[uses[0]] = target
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
        elif action == "place" and (not uses or not target) and KNOWN_PLACE.search(say.lower()) and not re.search(r"\b(together|close|top|join|stack)\b", say.lower()):
            action, uses, target = "check", [], target or uses[0] if uses or target else None      # "take two slices", "lay it flat": a look at the thing
        done += [x for x in (target,) if x and x not in done[-1:] and not BLADES.search(objects[x]["name"])]
        s = {k: v for k, v in s.items() if k not in ("becomes", "id")} | {"action": action, "uses": uses, "target": target}
        steps.append(s)
        if target is None:
            continue
        o = objects[target]
        if action == "cut" and o["shape"] in FOODS or action in ("place", "pour", "sprinkle", "stir", "crack", "scoop", "heat", "wait", "rinse", "wipe", "flip", "insert", "hit"):
            put |= set(uses[:1]) if action in ("place", "insert") else set()
            continue                                                                      # acted out without a look
        if action == "remove" and (target in put or not becomes):
            continue                                                                      # it comes off what it was put on, or its words have to do
        if action == "change" or (o["shape"] == "custom" and (becomes and action != "check" or action != "check" and FORM.search(say.lower()))) \
                or (action == "open" and becomes):
            look = f"step_{len(steps)}"
            o["shape"] = "custom"                                                         # only things built from parts change their look
            o["looks"][look] = (say, (becomes or say)[:300])
            s["after"] = {f"{target}.look": look}
    for s in steps:                                                   # a sheet is folded with bare hands ("uses: the plane" is the sheet itself)
        if s.get("after") and sheet_of(objects[s["target"]]):
            s["uses"] = []
    used = [i for s in steps for i in [*s["uses"], s["target"]] if i]
    objects = {k: o for k, o in objects.items() if k in used or k in kept}
    custom = sorted((k for k, o in objects.items() if o["shape"] == "custom"), key=lambda k: (-bool(objects[k]["looks"]), -used.count(k)))
    return {**plan, "objects": list(objects.values()), "steps": steps, "custom": custom[:MAX_CUSTOM]}


# ---------------------------------------------------------------- checking the built things

def _nums(v, n, lo, hi):
    ok = isinstance(v, list) and len(v) == n and all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in v)
    return [round(min(hi, max(lo, float(x))), 3) for x in v] if ok else None


def clean_part(p, full: bool = True) -> dict | None:
    """One part, with only known fields and sane numbers. ``full``: it has to stand on its own (not a change to a part)."""
    if not isinstance(p, dict) or not slug(p.get("id")):
        return None
    out = {"id": slug(p["id"])}
    if p.get("form") in FORMS:
        out["form"] = p["form"]
    for k, lo, hi in (("size", 0.05, 250), ("at", -250, 250), ("turn", -720, 720)):
        if v := _nums(p.get(k), 3, lo, hi):
            out[k] = v
    path = [q for q in (_nums(x, 3, -250, 250) for x in p.get("path") or []) if q]
    path = [q for i, q in enumerate(path) if i == 0 or q != path[i - 1]][:12]
    if len(path) > 1:
        out["path"] = path
    points = [q for q in (_nums(x, 2, -250, 250) for x in p.get("points") or []) if q][:12]
    if len(points) > 2:
        out["points"] = points
    for k, lo, hi in (("thick", 0.05, 30), ("width", 0.1, 100)):
        if isinstance(p.get(k), (int, float)) and p[k] > 0:
            out[k] = round(min(hi, max(lo, float(p[k]))), 3)
    if re.fullmatch(r"#[0-9a-fA-F]{6}", str(p.get("color", ""))):
        out["color"] = p["color"]
    if p.get("finish") in FINISHES:
        out["finish"] = p["finish"]
    if not full:
        return out
    if out.get("form") == "sheet" and "points" not in out and "size" in out and out["size"][1] > 3 and min(out["size"][0], out["size"][2]) < 1:
        out["form"] = "box"                                   # a sheet lies flat: one given as tall and thin is meant to stand up
    if out.get("form") in ("cord", "ribbon"):
        return out if "path" in out else None
    return out if "form" in out and ("size" in out or "points" in out) else None


def _extent(p: dict) -> tuple[list, list]:
    """Lowest and highest corner of a part, near enough (a turned part is taken as the box round it)."""
    if p.get("path"):
        r = p.get("thick", 0.6) / 2 if p.get("form") == "cord" else 0.1
        return [min(q[i] for q in p["path"]) - r for i in range(3)], [max(q[i] for q in p["path"]) + r for i in range(3)]
    at = p.get("at", [0, 0, 0])
    w, h, d = p.get("size", [5, 0.2, 5])
    if p.get("points"):
        w, h, d = 2 * max(abs(q[0]) for q in p["points"]), min(h, 3), 2 * max(abs(q[1]) for q in p["points"])
    x, y, z = (math.radians(a) for a in p.get("turn", [0, 0, 0]))
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    m = [[cy * cz, -cy * sz, sy], [cx * sz + sx * sy * cz, cx * cz - sx * sy * sz, -sx * cy], [sx * sz - cx * sy * cz, sx * cz + cx * sy * sz, cx * cy]]
    half = [sum(abs(m[i][j]) * v / 2 for j, v in enumerate((w, h, d))) for i in range(3)]
    return [at[i] - half[i] for i in range(3)], [at[i] + half[i] for i in range(3)]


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
                if below < -0.02 and "path" in q:
                    q["path"] = [[a, round(b - below, 3), c] for a, b, c in q["path"]]
                elif below < -0.02:
                    a, b, c = q.get("at") or now.get(q["id"], {}).get("at", [0, 0, 0])
                    q["at"] = [a, round(b - below, 3), c]                         # nothing sinks into the table
                change.append(q)
                now[q["id"]] = {**now.get(q["id"], {}), **q}
        gone = [g for g in map(slug, x.get("gone") or []) if g in now]
        for g in gone:
            now.pop(g)
        if now != before and now:
            looks[name] = {"change": change, **({"cut": cut} if cut else {}), **({"gone": gone} if gone else {})}
        elif not now:
            now = before
    return {"build": parts, **({"looks": looks} if looks else {})}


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
    if a == "pour" and not (held and t and (held["shape"] in POURS or any(p.get("form") == "cup" for p in held.get("build") or []))):
        return "nothing to pour from"
    if a == "sprinkle" and not (held and t and held["shape"] in POURS):
        return "nothing to shake it from"
    if a == "cut" and not (held and t and BLADES.search(held["name"].lower()) and t["shape"] in FOODS):
        return "the cut could not be built"
    if a == "crack" and not (held and held["shape"] == "egg" and t):
        return "there is no egg"
    if a == "hit" and not (held and held["shape"] == "hammer" and t and t["shape"] == "nail"):
        return "hammering is only drawn for nails"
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
    if not _SHEET.search(name) or 2 * sum(bool(_FOLDS.search(" ".join(v).lower())) for v in looks.values()) < len(looks) or not looks:
        return None
    cloth = bool(re.search(r"napkin|serviette|cloth|towel|blanket|scarf|bandana|handkerchief|shirt|tee", name))
    if re.search(r"shirt|\btee", name):
        outline = _TEE
    else:
        w, d = (40, 40) if cloth else (18, 18) if re.search("square|origami|napkin|note", name) else (30, 45) if "news" in name else (21, 29.6)
        outline = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    color = str(o.get("color") or "")
    return Sheet(outline, color if re.fullmatch(r"#[0-9a-fA-F]{6}", color) else "#f4f1e8", "cloth" if cloth else "food" if "tortilla" in name else "paper")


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
        for name, (say, shows) in looks:
            corners = sheet.outline()
            xs, zs = [c[0] for c in corners], [c[1] for c in corners]

            def use(a, sheet=sheet):
                folds = [(f["from"], f["to"], 80 if f.get("stands") else 180) for f in a.get("folds") or []]
                if folds:
                    top = all(f.get("layer") == "top" for f in a["folds"])
                    return sheet.step(lambda s: (a.get("unfold") and s.unfold(), s.fold(folds, top))[1])
                if a.get("unfold"):
                    return sheet.step(Sheet.unfold)
                return sheet.step(Sheet.turn_over) if a.get("turn_over") else {"other": True} if a.get("other") else None
            got = yield from _ask("fold", use, name=o["name"], shape={3: "a triangle", 4: "four-sided"}.get(len(corners), f"{len(corners)}-sided"),
                                  w=f"{max(xs) - min(xs):.0f}", d=f"{max(zs) - min(zs):.0f}", say=say, shows=shows,
                                  before="Done so far: " + " ".join(done) if done else "Nothing has been folded yet.")
            if not got or got.get("other"):
                break                                           # no longer flat: said in words, and so is what comes after it
            out["looks"][name] = got
            done.append(say)
        return clean_build(out)

    out = yield from _ask("build", clean_build, name=o["name"], title=title, color=f"Its main colour is {o['color']}. " if o.get("color") else "",
                          others=f" These are built separately, so leave them out: {', '.join(others)}." if others else "",
                          looks=LOOKS.format(list="\n".join(f"- {say} ({shows})" for _, (say, shows) in looks)) if looks else "")
    if not out:
        return None
    for name, (say, shows) in looks:
        now = {p["id"]: p for p in out["build"]}
        for x in out.get("looks", {}).values():
            for g in x.get("gone", []):
                now.pop(g, None)
            for p in x["change"]:
                now[p["id"]] = {**now.get(p["id"], {}), **p}
        if KNOTS.search(f"{say} {shows}".lower()) or (STRINGS.search(o["name"].lower()) and re.search(r"\b(through|under|over|around|behind|cross\w*|tuck\w*)\b", say.lower())):
            break

        def use(a, name=name, now=now, out=out):
            new = clean_build({"build": out["build"], "looks": {**out.get("looks", {}), name: a}}, centred=True)
            if name in new.get("looks", {}) and not differs(now, new["looks"][name]):
                new["looks"][name]["change"] = enlarged(now, new["looks"][name]["change"])
                new = clean_build(new, centred=True)
            return new if name in new.get("looks", {}) and differs(now, new["looks"][name]) else None
        new = yield from _ask("change", use, name=o["name"], title=title, parts="\n".join(json.dumps(p) for p in now.values()), say=say, shows=shows,
                              least=f"{1.5 * least(now):.1f}")
        if not new:
            break                                               # what comes later would start from the wrong form
        out = new
    return out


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
    plan = yield {"ask": "plan", "blanks": {"message": message}}
    if isinstance(plan, dict) and not plan.get("refuse") and not plan.get("steps") and not plan.get("objects") and isinstance(plan.get("safety"), list) and plan["safety"]:
        plan["refuse"] = f"I can't help with that one. {plan['safety'][0]}"               # a warning and nothing to do is a no, wherever it is put
    if isinstance(plan, dict) and not str(plan.get("refuse") or "").strip() and len(plan.get("steps") or []) < 3:
        plan = yield {"ask": "plan", "blanks": {"message": message}, "again": True}
    return plan


def started(plan) -> dict | None:
    """The plan put right and ready to build, or None if it isn't one: a refusal, or nothing at all."""
    if not isinstance(plan, dict) or (str(plan.get("refuse") or "").strip() and not plan.get("steps")):
        return None
    return tidy({k: v for k, v in plan.items() if k != "refuse"})


def finished(t: dict, built: dict[str, dict | None]) -> dict:
    """The tutorial with its things built ({id: what ``building`` made of it}), and what can't be drawn marked."""
    objects = {o["id"]: o for o in t["objects"]}
    for oid, o in objects.items():                            # past the limit nothing was asked for, so it has no looks either
        if "looks" in o:
            o.pop("looks")
        o.update(built.get(oid) or {})
    put = set()                                               # what has been put somewhere, and so can be taken off again
    lost = set()                                              # things that no longer look the way they should by now
    for s in t["steps"]:
        its = [i for i in (*s["uses"], s["target"]) if i]
        why = undrawn(s, objects) or ("something in it could not be drawn before" if lost & set(its) else None) \
            or ("nothing in the picture would come off" if s["action"] == "remove" and not s.get("after") and s["target"] not in put else None)
        put |= set(s["uses"][:1]) if s["action"] in ("place", "insert") else set()
        if why:
            s["words"] = why
            lost |= {k.split(".")[0] for k in s.pop("after", {})}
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
                except Exception:                             # no JSON, no network: a thing that can't be built is said in words
                    if need:
                        raise
                    answer = None
        except StopIteration as done:
            return done.value
    plan = run(planning(message), need=True)
    t = started(plan)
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
                except Exception:
                    if need:
                        raise
                    answer = None
        except StopIteration as done:
            return done.value
    plan = await run(planning(message), need=True)
    t = started(plan)
    if t is None:
        return plan
    jobs, built = _jobs(t), {}

    async def build(oid, job):
        built[oid] = await run(job)
        tell({"built": len(built), "of": len(jobs)})
    tell({"title": t.get("title"), "steps": [s["say"] for s in t["steps"]], "built": 0, "of": len(jobs)})
    await asyncio.gather(*(build(*j) for j in jobs.items()))
    return finished(t, built)
