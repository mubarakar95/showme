"""Chat tutorials: a request such as "how do I fix a dripping tap" becomes a short animated tutorial.

A tutorial is a list of objects (each drawn as one of a fixed set of shapes) and steps (each played as one of a
fixed set of animated actions: pour, cut, twist, ...). The web page (web/chat.js) draws and animates it; nothing
here touches pixels. Where a tutorial comes from, in order:

1. the library: the cooking recipes in recipes/ (converted, and playable live on the camera with /cook) and the
   hand-written tutorials in tutorials/;
2. a language model (Gemini, with GEMINI_API_KEY), asked for this exact format and then checked by ``validate``:
   unknown shapes and actions fall back to plain ones, steps may only use the objects listed, lengths are capped;
3. otherwise, a reply that lists what the library has.

Requests to work on gas, mains electricity and the like get a refusal and a pointer to a professional, whether
the library or the model would have answered.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TUTORIALS = ROOT / "tutorials"

# What the player can draw (web/tut/models.js) and act out (web/tut/stage.js).
SHAPES = ["round", "tomato", "bread", "egg", "ginger", "bottle", "jar", "shaker", "bag", "sack", "tub", "box", "block",
          "bowl", "plate", "board", "pan", "fryingpan", "pot", "cup", "jug", "kettle", "press", "spoon", "spatula", "knife",
          "towel", "stove", "sink", "faucet", "tap", "valve", "screwdriver", "wrench", "hammer", "nail", "pencil", "plunger",
          "sandpaper", "scraper", "brush", "ring", "washer", "lever", "pump", "wheel", "tube", "patch", "glue", "lamp",
          "bulb", "outlet", "wall", "picture", "planter", "plant", "trowel", "ladle", "whisk", "colander", "pancake", "packet",
          "dropper", "fabric", "button", "pincushion", "needle", "spool", "scissors", "flapper", "toilet", "door", "wedge",
          "sticks", "carwheel", "brace", "jack", "car", "battery", "remote"]
ACTIONS = ["place", "carry", "pour", "cut", "stir", "sprinkle", "rinse", "wipe", "twist", "press", "open", "remove",
           "insert", "heat", "wait", "check", "pump", "hit", "crack", "scoop", "flip", "stitch"]
KINDS = ["cooking", "repair", "craft", "other"]
MAX_STEPS, MAX_OBJECTS = 14, 12

# Work where a wrong step can kill or burn the house down: no animation, a pointer to a professional instead.
HAZARDS = [r"\bgas\b", r"\bboiler\b", r"\bfuse ?box\b", r"\bbreaker (panel|box)\b", r"\bconsumer unit\b",
           r"\brewir", r"\bmains\b", r"\bwiring\b",
           r"\b(install|replac|wir|fit|mov|add|fix|repair|chang)\w*\b.*\b(socket|outlet|light switch|ceiling light|light fitting|spur)",
           r"\bairbag", r"\bbrake (line|caliper|fluid)", r"\bmicrowave\b.*\b(open|repair|capacitor)",
           r"\bcapacitor\b", r"\bcarbon monoxide\b", r"\bchimney\b", r"\basbestos\b"]
REFUSAL = ("I won't animate that one: {what} can injure or kill if a step goes wrong, and a drawing can't check "
           "your work. Please use a qualified professional. I can show you something else, though.")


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
        objects.append({"id": oid, "name": _text(o.get("name") or oid.replace("_", " "), 40),
                        "shape": shape if shape in SHAPES else "block",
                        "color": color if re.fullmatch(r"#[0-9a-fA-F]{6}", color) else "",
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
    if d.get("tags"):
        out["tags"] = [_text(t, 30).lower() for t in d["tags"][:12]]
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


STOP = {"how", "do", "i", "to", "a", "an", "the", "my", "make", "fix", "me", "show", "can", "you", "of", "and",
        "with", "please", "change", "replace", "is", "it", "in", "on", "for", "what", "way", "best", "some", "want", "one", "two"}


def _words(s: str) -> set[str]:
    return {w.rstrip("s") for w in re.findall(r"[a-z]+", s.lower()) if w not in STOP and len(w) > 1}


def match(message: str, items: list[dict]) -> dict | None:
    """The library tutorial the request is about, if one clearly is: more than half of the request's own words are
    in its title and tags ("my tap is dripping"; not "change a bike chain" for the puncture repair, or "scramble an egg" for frying one)."""
    asked = _words(message)
    if not asked:
        return None
    best, best_score = None, (0.0, 0)
    for t in items:
        title = _words(t["title"])
        known = title | _words(" ".join(t.get("tags", [])))
        score = (len(asked & known) / len(asked), len(asked & title))      # equally good: the one whose title says it
        if score > best_score:
            best, best_score = t, score
    return best if best_score[0] > 0.5 else None


# ---------------------------------------------------------------- the model

PROMPT = """You write short, practical step-by-step tutorials that a web page turns into simple animations.
The user asked: {message!r}

Answer with JSON only, in this format:
- title: a short title ("Fix a dripping tap").
- kind: one of cooking, repair, craft, other.
- intro: one sentence on what this covers and how long it takes.
- safety: 0 to 3 short warnings that really matter for this task (switch off, unplug, sharp blade, hot oil).
- objects: at most {max_objects} things the user handles, each {{id, name, shape, color}}. shape is one of:
  {shapes}. Pick the closest; "round" is for fruit, vegetables and balls, "block" for anything else.
  color is a hex colour like #c0392b that looks like the real thing.
- steps: at most {max_steps}, in order, each {{id, say, action, uses, target, tip, direction, wait_s}}:
  say is one short imperative sentence; action is one of {actions};
  uses is the ids of at most two objects held in the hand (often one, empty for wait/heat/check);
  target is the id of the object acted on or put somewhere (or null); tip is optional, one short sentence;
  direction ("clockwise" or "anticlockwise") only for twist; wait_s only for wait or heat, in seconds.
Every id in uses and target must be one of the objects' ids. Keep it to what a careful beginner can do safely.
If the task needs a qualified professional (gas, mains electricity, structural work, car brakes), set
refuse to a one-sentence reason and leave steps empty."""

SCHEMA = {"type": "OBJECT", "properties": {
    "title": {"type": "STRING"}, "kind": {"type": "STRING", "enum": KINDS}, "intro": {"type": "STRING"},
    "refuse": {"type": "STRING"}, "safety": {"type": "ARRAY", "items": {"type": "STRING"}},
    "objects": {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {
        "id": {"type": "STRING"}, "name": {"type": "STRING"}, "shape": {"type": "STRING", "enum": SHAPES},
        "color": {"type": "STRING"}}, "required": ["id", "name", "shape"]}},
    "steps": {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {
        "id": {"type": "STRING"}, "say": {"type": "STRING"}, "action": {"type": "STRING", "enum": ACTIONS},
        "uses": {"type": "ARRAY", "items": {"type": "STRING"}}, "target": {"type": "STRING", "nullable": True},
        "tip": {"type": "STRING"}, "direction": {"type": "STRING", "enum": ["clockwise", "anticlockwise"]},
        "wait_s": {"type": "NUMBER"}}, "required": ["id", "say", "action"]}}},
    "required": ["title", "kind", "objects", "steps"]}


def ask_gemini(message: str, timeout: float = 40.0) -> dict:
    import httpx
    key = os.environ.get("GEMINI_API_KEY", "")
    if not key:
        raise RuntimeError("no GEMINI_API_KEY")
    model = os.environ.get("SHOWME_GEMINI_MODEL", "gemini-flash-latest")
    prompt = PROMPT.format(message=message[:500], max_objects=MAX_OBJECTS, max_steps=MAX_STEPS,
                           shapes=", ".join(SHAPES), actions=", ".join(ACTIONS))
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "responseSchema": SCHEMA, "temperature": 0.4}}
    r = httpx.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent", json=body,
                   headers={"x-goog-api-key": key}, timeout=timeout)
    r.raise_for_status()
    return json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])


def model_name() -> str | None:
    return "gemini" if os.environ.get("GEMINI_API_KEY") else None


# ---------------------------------------------------------------- the chat turn

def reply(message: str, ask=None) -> dict:
    """One chat turn: {"reply": text, "tutorial": tutorial or None, "suggestions": [titles]}.
    ``ask`` is the model call (default: Gemini when a key is set)."""
    message = _text(message, 500)
    items = library()
    titles = [t["title"] for t in items]
    if not message:
        return {"reply": "What would you like to learn? Ask for a recipe or a small repair.", "tutorial": None,
                "suggestions": titles}
    bad = hazard(message)
    if bad:
        return {"reply": REFUSAL.format(what=f"work on {bad}" if not bad.startswith("work") else bad),
                "tutorial": None, "suggestions": titles, "refused": True}
    t = match(message, items)
    if t:
        live = " You can also follow it live on your camera." if t.get("live") else ""
        return {"reply": f"Here's how: {t['title'].lower()}, in {len(t['steps'])} steps.{live}", "tutorial": t,
                "suggestions": []}
    ask = ask or (ask_gemini if model_name() else None)
    if ask is None:
        return {"reply": "I can't write new tutorials yet: the language model isn't connected on this server "
                         "(it needs GEMINI_API_KEY). These are ready to play now:", "tutorial": None,
                "suggestions": titles}
    try:
        d = ask(message)
    except Exception as e:  # network, quota, bad JSON
        return {"reply": f"I couldn't write that one just now ({type(e).__name__}). Try again, or pick one of these:",
                "tutorial": None, "suggestions": titles}
    if isinstance(d, dict) and d.get("refuse"):
        return {"reply": _text(d["refuse"], 300) + " Please use a qualified professional.", "tutorial": None,
                "suggestions": titles, "refused": True}
    try:
        t = validate({**d, "source": "model", "live": None})
    except ValueError:
        return {"reply": "I couldn't turn that into steps. Could you say it another way?", "tutorial": None,
                "suggestions": titles}
    return {"reply": f"Here's how: {t['title'].lower()}, in {len(t['steps'])} steps. Written by a language model, "
                     "so check each step against your own situation.", "tutorial": t, "suggestions": []}
