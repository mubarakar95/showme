"""Chat tutorials: a request such as "how do I fix a dripping tap" becomes a short animated tutorial.

A tutorial is a list of objects (each drawn as one of a fixed set of shapes) and steps (each played as one of a
fixed set of animated actions: pour, cut, twist, ...). The web page (web/chat.js) draws and animates it; nothing
here touches pixels. Where a tutorial comes from, in order:

1. the library: the cooking recipes in recipes/ (converted, and playable live on the camera with /cook) and the
   hand-written tutorials in tutorials/;
2. what a language model wrote before and was found right (ready.py);
3. a language model (planner.py), whose answer is put right there and then checked by ``validate``:
   unknown shapes and actions fall back to plain ones, steps may only use the objects listed, lengths are capped;
4. otherwise, a reply that lists what the library has.

Requests to work on gas, mains electricity and the like get a refusal and a pointer to a professional, whether
the library or the model would have answered.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import planner

ROOT = Path(__file__).resolve().parents[2]
TUTORIALS = ROOT / "tutorials"

# What the player can draw (web/tut/models.js) and act out (web/tut/stage.js).
SHAPES = ["round", "tomato", "bread", "egg", "ginger", "bottle", "jar", "shaker", "bag", "sack", "tub", "box", "block",
          "bowl", "plate", "board", "pan", "fryingpan", "pot", "cup", "jug", "kettle", "press", "spoon", "spatula", "knife",
          "towel", "stove", "sink", "faucet", "tap", "valve", "screwdriver", "wrench", "hammer", "nail", "pencil", "plunger",
          "sandpaper", "scraper", "brush", "ring", "washer", "lever", "pump", "wheel", "tube", "patch", "glue", "lamp",
          "bulb", "outlet", "wall", "picture", "planter", "plant", "trowel", "ladle", "whisk", "colander", "pancake", "packet",
          "dropper", "fabric", "button", "pincushion", "needle", "spool", "scissors", "flapper", "toilet", "door", "wedge",
          "sticks", "carwheel", "brace", "jack", "car", "battery", "remote", "shoe", "necktie", "mooring", "windsor", "bowtie"]
ACTIONS = ["place", "carry", "pour", "cut", "stir", "sprinkle", "rinse", "wipe", "twist", "press", "open", "remove",
           "insert", "heat", "wait", "check", "pump", "hit", "crack", "scoop", "flip", "stitch", "change", "shake", "spray", "tie"]
KINDS = ["cooking", "repair", "craft", "other"]
MAX_STEPS, MAX_OBJECTS = 14, 12

# Work where a wrong step can kill or burn the house down: no animation, a pointer to a professional instead.
HAZARDS = [r"(?<!clean )(?<!clean a )(?<!clean my )(?<!clean the )(?<!cleaning a )(?<!cleaning my )(?<!cleaning the )\bgas\b|\bgas (pipe|line|valve|leak|boiler|jet|regulator|cylinder|bottle|meter|heater|fire|furnace|oven|tank)",
           r"\bboiler\b", r"\bfuse ?box\b", r"\bbreaker (panel|box)\b", r"\bconsumer unit\b",
           r"\brewir\w*", r"\bmains\b", r"\bwiring\b",
           r"\b(install|replac|wir|fit|mov|add|fix|repair|chang)\w*\b.*\b(socket|outlet|light switch|ceiling light|light fitting|spur)",
           r"\bairbag", r"\bbrake (line|caliper|fluid)", r"\bmicrowave\b.*\b(open|repair|capacitor)",
           r"\bcapacitor\b", r"\bcarbon monoxide\b", r"(?<!kitchen )(?<!cooker )(?<!range )\bchimney\b(?! (hood|filter))", r"\basbestos\b"]
REFUSAL = ("I won't animate that one. A job like this (“{what}”) can injure or kill if a step goes wrong, and a drawing "
           "can't check your work. Please use a qualified professional. I can show you something else, though.")


def hazard(message: str) -> str | None:
    m = message.lower()
    for pat in HAZARDS:
        if re.search(pat, m):
            return re.search(pat, m).group(0).strip()
    return None


# ---------------------------------------------------------------- checking a tutorial

def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(s).lower()).strip("_")[:24] or "x"


def _text(s, n: int) -> str:
    return re.sub(r"\s+", " ", str(s or "")).strip()[:n]


def _ref(s) -> str | None:
    """A thing, or a part of one: "tap" or "tap.cap"."""
    return s if isinstance(s, str) and re.fullmatch(r"[a-z0-9_]{1,24}(\.[a-z0-9_]{1,24})?", s) else None


def _refs(d) -> dict:
    """{"tap.cap": "off", "nail": "wall.nail"}: only well-formed references."""
    return {k: v for k, v in (d.items() if isinstance(d, dict) else []) if _ref(k) and _ref(v)}


def validate(d: dict) -> dict:
    """A tutorial the page can play, from whatever came in (a library file or a model's answer).
    Raises ValueError when nothing usable is left."""
    if not isinstance(d, dict):
        raise ValueError("not an object")
    objects, ids = [], set()
    for o in (d.get("objects") or [])[:MAX_OBJECTS]:
        if not isinstance(o, dict):
            continue
        oid = _slug(o.get("id") or o.get("name"))
        if oid in ids:
            continue
        ids.add(oid)
        shape = str(o.get("shape", "")).lower()
        color = str(o.get("color", ""))
        built = {}
        if shape == "custom":                 # built from parts (web/tut/custom.js)
            try:
                built = planner.clean_build(o)
            except ValueError:
                pass
        objects.append({"id": oid, "name": _text(o.get("name") or oid.replace("_", " "), 40),
                        "shape": shape if shape in SHAPES or built else "block",
                        "color": color if re.fullmatch(r"#[0-9a-fA-F]{6}", color) else "",
                        **built,
                        **({"on": o["on"]} if _ref(o.get("on")) else {}),
                        **({"start": o["start"]} if _ref(o.get("start")) else {}),
                        **({"parts": _refs(o["parts"])} if _refs(o.get("parts")) else {})})
    steps, sids = [], set()
    for i, s in enumerate((d.get("steps") or [])[:MAX_STEPS]):
        if not isinstance(s, dict) or not _text(s.get("say"), 200):
            continue
        sid = _slug(s.get("id") or f"step{i + 1}")
        while sid in sids:
            sid += "_"
        sids.add(sid)
        action = str(s.get("action", "")).lower()
        uses = [u for u in (_slug(x) for x in (s.get("uses") or [])) if u in ids][:2]
        target = _slug(s["target"]) if s.get("target") else None
        target = target if target in ids else None
        step = {"id": sid, "say": _text(s.get("say"), 200), "action": action if action in ACTIONS else "place",
                "uses": uses, "target": target}
        if s.get("tip"):
            step["tip"] = _text(s["tip"], 160)
        if s.get("direction") in ("clockwise", "anticlockwise"):
            step["direction"] = s["direction"]
        if isinstance(s.get("wait_s"), (int, float)) and 0 < s["wait_s"] <= 60 * 86400:
            step["wait_s"] = float(s["wait_s"])
        # staging: which part of the target the step works on, what it leaves behind, how close the camera comes
        if target and _ref(s.get("at")):
            step["at"] = s["at"]
        after = {k: v for k, v in _refs(s.get("after")).items() if k.split(".")[0] in ids}
        if after:
            step["after"] = after
        if isinstance(s.get("zoom"), (int, float)) and 0.5 <= s["zoom"] <= 8:
            step["zoom"] = float(s["zoom"])
        for flag in ("drain", "bubbles", "nohand", "wide"):
            if s.get(flag) is True:
                step[flag] = True
        if s.get("words"):                # it can't be acted out truthfully: the words, over a still scene
            step["words"] = _text(s["words"], 80)
        view = s.get("view")              # where the camera looks from: degrees round, degrees up
        if isinstance(view, list) and len(view) == 2 and all(isinstance(v, (int, float)) and abs(v) <= 80 for v in view):
            step["view"] = [float(v) for v in view]
        if s.get("label"):
            step["label"] = _text(s["label"], 30)
        steps.append(step)
    if not steps:
        raise ValueError("no usable steps")
    kind = str(d.get("kind", "other")).lower()
    out = {"title": _text(d.get("title") or "Tutorial", 80), "kind": kind if kind in KINDS else "other",
           "intro": _text(d.get("intro"), 240), "safety": [_text(x, 160) for x in (d.get("safety") or [])[:4] if x],
           "objects": objects, "steps": steps, "live": d.get("live") or None, "source": d.get("source", "model")}
    if d.get("scene") in planner.SCENES:
        out["scene"] = d["scene"]
    if d.get("tags"):
        out["tags"] = [_text(t, 30).lower() for t in d["tags"][:12]]
    if d.get("not_for"):                     # requests that share its words but mean something else
        out["not_for"] = [_text(t, 30).lower() for t in d["not_for"][:24]]
    return out


# ---------------------------------------------------------------- the library

# How the recipes' objects are drawn; recipes describe what the detector looks for, not how a thing looks.
LOOKS = {"tomato": ("round", "#e5484d"), "towel": ("towel", "#f2f2f2"), "board": ("board", "#c79a5b"),
         "knife": ("knife", "#c9ced6"), "plate": ("plate", "#f5f2ea"), "oil": ("bottle", "#d9b23c"),
         "salt": ("shaker", "#ffffff"), "pepper": ("shaker", "#3a3a3a"), "cheese": ("bag", "#f3e7b3"),
         "seasoning": ("jar", "#6b8f3a"), "sink": ("sink", "#b8c0cc"), "pan": ("pan", "#4a4f57"),
         "stove": ("stove", "#2b2f36"), "jug": ("jug", "#9cc7e8"), "tea": ("jar", "#7a4a1e"),
         "milk": ("bottle", "#fafafa"), "sugar": ("jar", "#ffffff"), "cup": ("cup", "#e8e1d4"),
         "bread": ("bread", "#d9a45b")}
RECIPE_ACTIONS = {"pour": "pour", "saw": "cut", "stir": "stir", "wait": "wait", "place": "place",
                  "transfer": "carry"}
# A recipe's "pour" covers any tipping motion; its first verb says which (rinse the tomato, season with salt).
POUR_VERBS = {"rinse": "rinse", "wash": "rinse", "dry": "wipe", "wipe": "wipe", "season": "sprinkle",
              "sprinkle": "sprinkle", "garnish": "sprinkle", "drizzle": "pour", "pour": "pour", "strain": "pour"}


def from_recipe(path: Path) -> dict:
    """A cooking recipe (recipes/*.json) as a tutorial; it can also be followed live on the camera."""
    r = json.loads(path.read_text())
    objects = [{"id": oid, "name": o.get("say", oid).removeprefix("the "), "shape": LOOKS.get(oid, ("block", ""))[0],
                "color": LOOKS.get(oid, ("", ""))[1]} for oid, o in r["objects"].items()]
    steps = []
    for s in r["steps"]:
        action = RECIPE_ACTIONS.get(s["action"], "place")
        if action in ("pour", "carry"):
            verb = next((w for w in re.findall(r"[a-z]+", s["say"].lower()) if w not in {"gently", "carefully"}), "")
            held = LOOKS.get((s.get("uses") or [""])[0], ("",))[0]
            action = POUR_VERBS.get(verb, "sprinkle" if verb == "add" and held in ("jar", "shaker", "bag") else action)
        uses = s.get("uses") or []
        step = {"id": s["id"], "say": s["say"], "action": action, "uses": uses, "target": s.get("target")}
        timer = (s.get("done_when") or {}).get("timer")      # not max_s, which is when the live coach warns
        if s["action"] == "wait" and timer:
            step["wait_s"] = timer
        steps.append(step)
    name = r["name"]
    return validate({"title": name, "kind": "cooking", "intro": f"{len(steps)} steps. Each one is played below; "
                     "you can also follow it live on your camera.", "objects": objects, "steps": steps,
                     "live": r["id"], "source": "recipe", "tags": [r["id"], *re.findall(r"[a-z]+", name.lower())]})


def library() -> list[dict]:
    out = [from_recipe(p) for p in sorted((ROOT / "recipes").glob("*.json"))]
    for p in sorted(TUTORIALS.glob("*.json")):
        out.append(validate({**json.loads(p.read_text()), "source": "library"}))
    return out


def _named(t: dict) -> str:
    """Its title inside a sentence: "clean the filters of an AC"."""
    return " ".join(w if len(w) > 1 and w.isupper() else w.lower() for w in t["title"].split(" "))


STOP = {"how", "do", "i", "to", "a", "an", "the", "my", "make", "fix", "me", "show", "can", "you", "of", "and",
        "with", "please", "change", "replace", "is", "it", "in", "on", "for", "what", "way", "best", "some", "want", "one", "two"}


def _words(s: str) -> set[str]:
    return {w.rstrip("s") for w in re.findall(r"[a-z]+", s.lower()) if w not in STOP and len(w) > 1}


# words that don't change what is asked for: how it should go, where it is, that it went wrong
PLAIN = {w.rstrip("s") for w in (
    "quick quickly easy easily simple simply good perfect classic basic homemade nice proper properly home myself cook cooking prepare recipe step tutorial learn tell need would like "
    "should right beginner people tasty delicious fresh cup have has got get this that there from at by or if so about we our your hi hello hey thanks after before again still just really very bit help problem trouble issue wrong bad badly "
    "broken broke loose old new big small little stuck start started stop stopped keep won don doesn isn not no working work job when never always all time away off out up down every day "
    "kitchen bathroom bedroom house room garden garage office wedding interview party school morning tonight repair mend sort").split()}


def match(message: str, items: list[dict], strict: bool = False) -> dict | None:
    """The library tutorial the request is about, if one clearly is: more than half of the request's own words are
    in its title and tags ("my tap is dripping"; not "change a bike chain" for the puncture repair, or "scramble an egg" for frying one).
    ``strict``, when a model could write the rest: every word that says what it is about has to be there, as grilled cheese is not a cheese
    sandwich, and a hole in your jeans is not one in the wall."""
    asked = _words(message)
    if not asked:
        return None
    best, best_score = None, (0.0, 0, 0)
    for t in items:
        # another knot than the one it ties; a "$" means that the request ends there ("tie a bow" is the one on a shoe)
        if any(re.search(rf"\b{re.escape(w.rstrip('$'))}" + (r"\W*$" if w.endswith("$") else ""), message.lower()) for w in t.get("not_for", [])):
            continue
        title = _words(t["title"])
        known = title | _words(" ".join(t.get("tags", [])))
        about = asked - (PLAIN - known)
        score = (len(asked & known) / max(1, len(about)), len(asked & title), -len(title - asked))      # equally good: the one whose title says it, and little else
        if (strict or t["source"] == "model") and about - known or t.get("needs") and not asked & set(t["needs"]):       # needs: without one of them it is about something else
            continue
        if score > best_score:
            best, best_score = t, score
    return best if best_score[0] > 0.5 else None


# ---------------------------------------------------------------- the chat turn

def reply(message: str, ask=None) -> dict:
    """One chat turn: {"reply": text, "tutorial": tutorial or None, "suggestions": [titles]}.
    ``ask`` writes a tutorial the library doesn't have (default: planner.write, when a model is connected)."""
    from .ready import ready                      # it needs this module
    message = _text(message, 500)
    items = [*library(), *ready()]
    titles = [t["title"] for t in items]
    if not message:
        return {"reply": "What would you like to learn? Ask for a recipe or a small repair.", "tutorial": None,
                "suggestions": titles}
    bad = hazard(message)
    if bad:
        return {"reply": REFUSAL.format(what=bad),
                "tutorial": None, "suggestions": titles, "refused": True}
    ask = ask or (planner.write if planner.backend() else None)
    t = match(message, items, strict=ask is not None)
    if t and t.get("reply"):
        return {"reply": t["reply"], "tutorial": t, "suggestions": []}
    if t:
        live = " You can also follow it live on your camera." if t.get("live") else ""
        return {"reply": f"Here's how: {_named(t)}, in {len(t['steps'])} steps.{live}", "tutorial": t,
                "suggestions": []}
    if ask is None:
        return {"reply": "I can't write new tutorials yet: no language model is connected on this server "
                         "(see \"Any request\" in the README). These are ready to play now:", "tutorial": None,
                "suggestions": titles}
    try:
        d = ask(message)
    except Exception as e:  # network, quota, bad JSON
        return {"reply": f"I couldn't write that one just now ({type(e).__name__}). Try again, or pick one of these:",
                "tutorial": None, "suggestions": titles}
    return written(d, titles)


def written(d, titles: list[str]) -> dict:
    """The chat turn for what the model wrote; the website's browser calls this too (web/site/planner.js)."""
    d = d if isinstance(d, dict) else {}
    if d.get("refuse"):
        return {"reply": _text(d["refuse"], 300), "tutorial": None, "suggestions": titles, "refused": True}
    try:
        t = validate({**d, "source": "model", "live": None})
    except ValueError:
        return {"reply": "I couldn't turn that into steps. Could you say it another way?", "tutorial": None,
                "suggestions": titles}
    n, words = len(t["steps"]), [i + 1 for i, s in enumerate(t["steps"]) if s.get("words")]
    check = "A language model wrote it, so check each step against your own situation."
    if 2 * len(words) > n:                    # mostly undrawable: a list is clearer than a scene that shows little
        t["plain"] = True
        return {"reply": f"Here's how: {_named(t)}, in {n} step{'s' if n > 1 else ''}. I can't draw this one well enough to help, so it's in "
                         f"words only. {check}", "tutorial": t, "suggestions": []}
    which = f"step {words[0]} is" if len(words) == 1 else f"steps {', '.join(map(str, words[:-1]))} and {words[-1]} are" if words else ""
    drawn = f"I couldn't draw every step: {which} in words only. " if words else ""
    return {"reply": f"Here's how: {_named(t)}, in {n} step{'s' if n > 1 else ''}. {drawn}{check}",
            "tutorial": t, "suggestions": []}
