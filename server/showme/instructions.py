"""Visual instructions: the small language the reasoning layer speaks and the
renderer draws.

Every item is anchored in a coordinate *space* (for homework: "page", the
flattened sheet). The fast loop supplies the current page -> camera mapping,
so the renderer can keep items attached to the paper as it moves. The same
format will carry object-anchored items (space "object:<track id>") for the
cooking and repair tracks.

Primitives
  circle     box, tone             ring a region (e.g. the wrong line)
  check      at                    tick mark beside a correct result
  ghost_ink  text, at, size        faint handwriting showing what to write
  note       text, at, target      margin callout with a leader line to target
  arrow      from, to              directional arrow
  highlight  box, tone             translucent fill over a region

Tones: "error", "ok", "hint".
"""
from __future__ import annotations

from typing import Any


def circle(box, tone="error") -> dict[str, Any]:
    return {"type": "circle", "box": list(box), "tone": tone}


def check(at) -> dict[str, Any]:
    return {"type": "check", "at": list(at), "tone": "ok"}


def ghost_ink(text, at, size, tone="hint") -> dict[str, Any]:
    return {"type": "ghost_ink", "text": text, "at": list(at), "size": int(size), "tone": tone}


def note(text, at, target=None, tone="hint") -> dict[str, Any]:
    d = {"type": "note", "text": text, "at": list(at), "tone": tone}
    if target is not None:
        d["target"] = list(target)
    return d


def arrow(frm, to, tone="hint") -> dict[str, Any]:
    return {"type": "arrow", "from": list(frm), "to": list(to), "tone": tone}


def highlight(box, tone="hint") -> dict[str, Any]:
    return {"type": "highlight", "box": list(box), "tone": tone}


def overlay(items: list[dict], space: str, say: str = "", **meta) -> dict[str, Any]:
    return {"space": space, "items": items, "say": say, **meta}
