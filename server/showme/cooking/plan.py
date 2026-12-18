"""Turn the cook's current step into visual instructions anchored to objects.

Anchors are ``{"obj": track_id, "u": 0..1, "v": 0..1}`` (a point in a
tracked object's box) or ``{"xy": [x, y]}`` (normalised image point). The
client re-resolves anchors on every frame from the latest tracks, so the
drawing stays on the pan while the pan (or the phone) moves.

Primitives (space "camera"):
  outline     obj, tone               glow round an object to use
  arrow       from, to, tone          from the object to where it goes
  ghost_hand  gesture, at, [from]     a translucent hand acting out the step:
                                      carry | pour | transfer | saw | stir
  timer       at, left, total         countdown ring for timed steps
  label       at, text, tone          short tag ("here", "not yet")
  banner      text, tone              top-of-screen message (mistakes, missing items)
"""
from __future__ import annotations

from .engine import Event, StepTracker
from .observe import Obj, Scene

GESTURE = {"place": "carry", "pour": "pour", "transfer": "transfer", "saw": "saw", "stir": "stir"}
SHOW_MISTAKE_S = 6.0


def _best(scene: Scene, name: str | None) -> Obj | None:
    if not name:
        return None
    cands = scene.named(name)
    return max(cands, key=lambda o: (o.held, o.score, o.w * o.h)) if cands else None


def _at(o: Obj, u=0.5, v=0.5) -> dict:
    return {"obj": o.track, "u": u, "v": v}


def plan(tracker: StepTracker, scene: Scene, events: list[Event]) -> dict:
    now = scene.t
    items: list[dict] = []
    say = ""
    state = "cooking"
    cur = tracker.current()

    recent = [e for e in events if e.kind != "done" and now - e.t < SHOW_MISTAKE_S]
    mistake = recent[-1] if recent else None

    if tracker.finished:
        state, say = "finished", "All done. Enjoy!"
        items.append({"type": "banner", "text": say, "tone": "ok"})
    elif cur is not None:
        say = cur.say
        u = _best(scene, cur.uses[0] if cur.uses else None)
        t = _best(scene, cur.target)
        g = GESTURE.get(cur.action)
        if u is not None:
            items.append({"type": "outline", "obj": u.track, "tone": "hint"})
        if t is not None and cur.action != "wait":
            items.append({"type": "outline", "obj": t.track, "tone": "hint", "dashed": True})
        if cur.action in ("place", "pour", "transfer") and u is not None and t is not None:
            items.append({"type": "arrow", "from": _at(u, 0.5, 0.2), "to": _at(t, 0.5, 0.1), "tone": "hint"})
        if g and t is not None:
            if g in ("pour", "transfer"):
                gh = {"type": "ghost_hand", "gesture": g, "at": _at(t, 0.5, -0.25)}
            elif g == "carry":
                gh = {"type": "ghost_hand", "gesture": g, "at": _at(t, 0.5, 0.35)}
            else:
                gh = {"type": "ghost_hand", "gesture": g, "at": _at(t, 0.5, 0.45)}
            if u is not None and g in ("carry", "transfer"):
                gh["from"] = _at(u, 0.5, 0.4)
            items.append(gh)
        if cur.action == "place" and t is not None:
            items.append({"type": "label", "at": _at(t, 0.5, 0.0), "text": "here", "tone": "hint"})
        if cur.action == "wait":
            total = cur.done_when.get("timer", 0)
            left = max(0, int(round(total - (now - tracker.ready_since.get(cur.id, now)))))
            at = _at(t, 0.5, 0.0) if t is not None else {"xy": [0.5, 0.4]}
            items.append({"type": "timer", "at": at, "left": left, "total": total})
        absent = [n for n in cur.uses + ([cur.target] if cur.target else []) if not scene.named(n)]
        if absent and mistake is None:
            items.append({"type": "banner", "text": f"Looking for {tracker.recipe.say(absent[0])}…", "tone": "hint"})

    if mistake is not None:
        state = "mistake" if mistake.kind != "missing" else "missing"
        text = mistake.text
        if mistake.kind == "early" and cur is not None:   # what to do instead, as of now
            text += f" First, {cur.say[0].lower()}{cur.say[1:]}"
        items.append({"type": "banner", "text": text, "tone": "error" if mistake.kind != "missing" else "hint"})
        for name in mistake.objects:
            o = _best(scene, name)
            if o is not None:
                items.append({"type": "outline", "obj": o.track, "tone": "error"})
                if mistake.kind == "early":
                    items.append({"type": "label", "at": _at(o, 0.5, 0.0), "text": "not yet", "tone": "error"})
        say = text

    return {
        "space": "camera",
        "items": items,
        "say": say,
        "state": state,
        "recipe": tracker.recipe.name,
        "steps": tracker.status(),
        "current": cur.id if cur else None,
    }
