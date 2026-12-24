"""Anything that isn't ready made, drawn from a description: "a box, 40 wide, with a door on the front and a dial beside it".

A small language model knows what a dehumidifier has on it and where, and can't work out the coordinates of a single corner. So it
is asked for no coordinates: it gives the kind of body (BODIES), its real size, and a list of parts, each with a type (TYPES), a
side and a place on that side in hundredths. This turns that into the same named, jointed pieces as the ready-made things
(things.py, fittings.py): parts sit exactly on their side, a handle goes on the door it is on, what is behind a cover gets a space
to be in, and a door swings, a filter slides out, a knob turns.

Every part that the steps name is there in the end. One that the description forgot is drawn from its name alone (``type_of``).
"""
from __future__ import annotations

import math
import re

from . import fittings as F
from .fittings import BLACK, BRASS, COPPER, DARK, RED, STEEL, WHITE, dark, tint
from .moves import around, mul, rot
from .things import FILTH, SIDES, Make, finish, match

SMALL, LARGE = 15.0, 58.0                                      # how large things are drawn, in cm: a coin larger than life, a shed smaller
HEX = re.compile(r"#[0-9a-fA-F]{6}")

BODIES = {
    "box": "any machine, appliance, device, case or furniture with flat sides", "rounded": "the same with soft, rounded edges",
    "cylinder": "round and upright: a can, a tank, a drum", "lying_cylinder": "round and lying: a motor, a roll", "bottle": "with a neck and a cap",
    "pot": "round, hollow and open at the top: a bowl, a bucket, a vase", "tray": "flat, hollow and open at the top", "ball": "round all over", "egg": "a ball that is not equally wide and high",
    "dome": "half a ball", "cone": "round and pointed", "board": "thin and standing up: a screen, a sign, a window", "plate": "thin and lying flat: a board, a slab, a phone, a tile",
    "wedge": "slanting: a ramp, a doorstop", "cage": "bars or wire all round: a cage, a crate, a basket", "tent": "cloth stretched over poles",
    "table": "a top on legs", "shelves": "open shelves", "cart": "a box on wheels", "tool": "held in the hand by its handle, with a working end", "stick": "long, thin and stiff: a rod, a pole",
    "line": "long and soft: a rope, a cable, a hose, a chain, a strap", "pipe": "a piece of pipe", "ring": "a ring or a hoop", "wheel": "a wheel or a disc on its edge",
    "sack": "soft and filled: a bag, a cushion, a pillow", "fabric": "cloth, clothing, leather or paper, lying flat", "heap": "loose stuff: sand, soil, nuts, powder", "liquid": "a puddle or a drop of liquid",
}
ROUND = {"cylinder", "bottle", "pot", "ball", "egg", "dome", "cone"}
SIDE = ["front", "back", "left", "right", "top", "bottom", "inside"]
WHERE = ["table", "floor", "wall", "ceiling", "ground"]
FINISH = ["plastic", "metal", "wood", "paint", "glass", "rubber", "cloth", "leather", "paper", "chrome", "brass", "clay", "stone", "foam", "food"]
_FINISH = {"clay": "food", "stone": "foam", "glass": "clear"}


# ---------------------------------------------------------------- the kinds of parts

class Part:
    """One part, on its side: (w, h) wide and high, drawn about the origin of that side."""

    def __init__(self, name, kind, w, h, c, body, words=""):
        self.name, self.kind, self.w, self.h, self.c, self.body, self.words = name, kind, w, h, c, body, words


def _own(p, usual):
    return p.c or usual


def _door(m, p):
    F.door(m, p.name, p.w, p.h, _own(p, tint(p.body, 1.25) if not dark(p.body) else tint(p.body, 1.12)), "left", glass=bool(re.search(r"glass|window", p.name)))
    m.box(p.name, (max(0.5, 0.03 * p.w), min(0.4 * p.h, 9), 1), (0.42 * p.w, 0, min(2.2, max(0.6, 0.06 * min(p.w, p.h))) + 0.5), STEEL, "chrome", round=0.24, face=[0, 0, 1])


def _panel(m, p):
    F.panel(m, p.name, p.w, p.h, _own(p, tint(p.body, 1.3) if dark(p.body) else tint(p.body, 0.93)))


def _flap(m, p):
    F.panel(m, p.name, p.w, p.h, _own(p, tint(p.body, 1.25) if dark(p.body) else tint(p.body, 0.9)), hinge="top")


def _lid(m, p):
    if p.kind.get("round"):
        F.round_lid(m, p.name, min(p.w, p.h), _own(p, tint(p.body, 0.85)), max(0.8, 0.05 * p.w))
        m.joint(p.name, open=([0, p.h / 2, 0], [1, 0, 0], -80))
    else:
        F.lid(m, p.name, p.w, p.h, _own(p, tint(p.body, 1.2) if dark(p.body) else tint(p.body, 0.92)), max(0.8, 0.045 * max(p.w, p.h)))


def _drawer(m, p):
    F.drawer(m, p.name, p.w, p.h, _own(p, tint(p.body, 1.12)), deep=min(p.kind["deep"], 14))


def _tray(m, p):
    F.drawer(m, p.name, p.w, max(p.h, 1.6), _own(p, tint(p.body, 0.75)), deep=min(p.kind["deep"], 12), grip=False)


def _tank(m, p):
    F.tank(m, p.name, p.w, p.h, min(5.0, max(2.0, 0.4 * min(p.w, p.h))), _own(p, "#bcdcea"))


def _filter(m, p):
    (F.pleats if re.search(r"hepa|paper|pleat|cabin|carbon|engine|air_filter", p.name) else F.mesh)(m, p.name, p.w, p.h, _own(p, "#e8e4d6" if re.search(r"hepa|paper|pleat|cabin|air_filter", p.name) else "#5f86a8"))


def _grille(m, p):
    F.grille(m, p.name, p.w, p.h, _own(p, DARK if not dark(p.body) else "#0f1113"), "h" if p.w >= p.h else "v")


def _louvre(m, p):
    F.louvre(m, p.name, p.w, p.h, _own(p, tint(p.body, 1.2)), max(1, min(5, round(p.h / 2.4))))


def _fan(m, p):
    d = min(p.w, p.h)
    F.hole(m, p.name, d * 1.06)
    F.blades(m, p.name, d, _own(p, "#8d949b"), 5)


def _coil(m, p):
    F.coil(m, p.name, p.w, p.h)


def _slot(m, p):
    F.slot(m, p.name, p.w, p.h)


def _hole(m, p):
    d = min(p.w, p.h)
    m.ring(p.name, d * 1.15, 0.12 * d, (0, 0, 0.05), tint(p.body, 0.7), "metal", [90, 0, 0], face=[0, 0, 1])
    F.hole(m, p.name, d)


def _spout(m, p):
    F.spout(m, p.name, max(3.0, 1.4 * max(p.w, p.h)), _own(p, STEEL), max(0.8, min(2.4, 0.5 * min(p.w, p.h))))


def _nozzle(m, p):
    d = min(p.w, p.h)
    m.cyl(p.name, d, 0.6 * d, (0, 0, 0.3 * d), _own(p, DARK), "plastic", "z", face=[0, 0, 1])
    m.cyl(p.name, 0.6 * d, 1.2 * d, (0, 0, 1.0 * d), _own(p, DARK), "plastic", "z", face=[0, 0, 1])
    m.cyl(p.name, 0.3 * d, 0.1, (0, 0, 1.62 * d), "#0f1113", "paint", "z", face=[0, 0, 1])


def _lens(m, p):
    d = min(p.w, p.h)
    m.cyl(p.name, d, 0.36 * d, (0, 0, 0.18 * d), DARK, "plastic", "z", face=[0, 0, 1])
    m.cyl(p.name, 0.9 * d, 0.2 * d, (0, 0, 0.42 * d), _own(p, "#30353c"), "metal", "z", face=[0, 0, 1])
    m.ball(p.name, (0.72 * d, 0.72 * d, 0.2 * d), (0, 0, 0.5 * d), "#3a5f8a", "glass", face=[0, 0, 1])


def _zip(m, p):
    wide = p.w >= p.h
    long = max(p.w, p.h) / 2
    m.box(p.name, (p.w, max(1.4, min(p.h, 2)), 0.2) if wide else (max(1.4, min(p.w, 2)), p.h, 0.2), (0, 0, 0.1), tint(p.body, 0.7), "cloth", face=[0, 0, 1])
    m.row(p.name, [[-long, 0, 0.35], [long, 0, 0.35]] if wide else [[0, -long, 0.35], [0, long, 0.35]], (0.4, 0.4, 0.8), _own(p, BRASS), "metal", gap=0.7, face=[0, 0, 1])
    at = (0.6 * long, 0, 0.6) if wide else (0, 0.6 * long, 0.6)
    m.box("slider" if p.name != "slider" else p.name, (1.4, 1.1, 0.6), at, STEEL, "metal", round=0.2, face=[0, 0, 1])
    m.joint("slider", out=[-1.1 * long, 0, 0] if wide else [0, -1.1 * long, 0])


def _pipe(m, p):
    d, long = max(0.8, min(p.w, p.h, 3.0)), max(4.0, 0.25 * p.kind["scale"])
    m.cyl(p.name, d, long, (0, 0, long / 2), _own(p, COPPER if "copper" in p.name else "#aab1b7"), "metal", "z", face=[0, 0, 1])
    m.ring(p.name, d * 1.3, 0.3 * d, (0, 0, 0.15 * d), tint(_own(p, "#aab1b7"), 0.8), "metal", [90, 0, 0])


def _run(m, p, thick, c, plug, ribs=False):
    """A cable or a hose: out of its side, down to the table and away. It is made in the frame of its side, so "down" is given with it."""
    down, floor = p.kind["down"], p.kind["floor"]
    out = [0.0, 0.0, max(3.0, 0.1 * p.kind["scale"])]
    drop = [d * max(0.0, floor - thick / 2 - 0.1) for d in down]
    way = [0.0, 0.0, 1.0] if abs(down[2]) < 0.5 else [1.0, 0.0, 0.0]
    side = [1.0, 0.0, 0.0] if abs(down[0]) < 0.5 else [0.0, 0.0, 1.0]
    far = max(5.0, 0.18 * p.kind["scale"])
    path = [[0, 0, 0], out, [out[i] * 1.5 + 0.7 * drop[i] for i in range(3)], [drop[i] + way[i] * (1.7 * out[2] + 0.4 * far) + side[i] * 0.15 * far for i in range(3)], [drop[i] + way[i] * (1.7 * out[2] + 0.8 * far) + side[i] * far for i in range(3)]]
    if not floor:
        path = [[0, 0, 0], out, [side[i] * far + out[i] * 1.2 for i in range(3)]]
    (F.hose if not plug else F.cable)(m, p.name, path, *([thick, c, "plastic", ribs] if not plug else [c, thick]))
    m.parts[-1 - bool(plug)]["face"] = m.parts[-1]["face"] = [0.0, 1.0, 0.0]


def _cable(m, p):
    _run(m, p, max(0.5, min(0.9, 0.02 * p.kind["scale"])), _own(p, "#2b2f35"), bool(re.search(r"cord|cable|lead|plug|power", p.name)))


def _hose(m, p):
    _run(m, p, max(1.0, min(2.6, 0.05 * p.kind["scale"])), _own(p, "#8d949b"), False, True)


def _button(m, p):
    F.button(m, p.name, min(p.w, p.h), _own(p, RED if re.search(r"power|start|stop|reset|emergency|trigger", p.name) else "#59626a" if not dark(p.body) else "#c5cacf"))


def _buttons(m, p):
    d = min(p.h, p.w / 3.4)
    F.button(m, p.name, d, _own(p, "#59626a" if not dark(p.body) else "#c5cacf"), n=3, gap=p.w / 3)


def _keys(m, p):
    n, r = 4, 3
    for i in range(n):
        for j in range(r):
            m.box(p.name, (p.w / n * 0.78, p.h / r * 0.74, 0.7), ((i - (n - 1) / 2) * p.w / n, (j - (r - 1) / 2) * p.h / r, 0.35), _own(p, "#d7dbdd" if dark(p.body) else "#59626a"), "plastic", round=0.2, face=[0, 0, 1])


def _switch(m, p):
    F.switch(m, p.name, p.w, p.h, _own(p, "#30353c" if not dark(p.body) else "#d7dbdd"))


def _knob(m, p):
    F.knob(m, p.name, min(p.w, p.h), _own(p, DARK if not dark(p.body) else "#c5cacf"))


def _lever(m, p):
    F.lever(m, p.name, max(p.w, p.h), _own(p, RED if re.search(r"release|emergency|brake|safety", p.name) else STEEL), finish="metal")


def _handle(m, p):
    F.bar(m, p.name, p.w, p.h, _own(p, STEEL if not re.search(r"grip|rubber|plastic", p.name) else DARK), max(1.4, min(3.0, 0.06 * p.kind["scale"])))


def _push(m, p, w, h, y, back):
    """What a cart is pushed by."""
    t = max(0.9, 0.03 * p.kind["scale"])
    a, top = 0.42 * w, y + 1.15 * h + 4
    m.cord(p.name, [[-a, y + 0.5 * h, back], [-a, top - 2, back - 0.16 * h - 2], [-a + 2, top, back - 0.18 * h - 2.4], [a - 2, top, back - 0.18 * h - 2.4], [a, top - 2, back - 0.16 * h - 2], [a, y + 0.5 * h, back]], t, _own(p, STEEL), "metal", face=[0, 1, 0], spot=[0, top + t / 2, back - 0.18 * h - 2.4])


def _screen(m, p):
    F.screen(m, p.name, p.w, p.h, p.words, frame=DARK if not dark(p.body) else "#59626a")


def _gauge(m, p):
    d = min(p.w, p.h)
    m.cyl(p.name, d, 0.9, (0, 0, 0.45), STEEL, "chrome", "z", face=[0, 0, 1])
    m.cyl(p.name, 0.86 * d, 0.2, (0, 0, 0.92), WHITE, "paint", "z", face=[0, 0, 1])
    for i in range(7):
        a = math.radians(210 - 40 * i)
        m.box(p.name, (0.1 * d, 0.03 * d, 0.1), (0.34 * d * math.cos(a), 0.34 * d * math.sin(a), 1.04), BLACK, "paint", [0, 0, math.degrees(a)])
    m.box(p.name, (0.36 * d, 0.05 * d, 0.14), (0.1 * d, 0.1 * d, 1.1), RED, "paint", [0, 0, 45])


def _light(m, p):
    F.lamp(m, p.name, min(p.w, p.h), _own(p, "#ffe9a8" if re.search(r"bulb|lamp|head|torch", p.name) else "#7ed6a5"))


def _label(m, p):
    m.box(p.name, (p.w, p.h, 0.12), (0, 0, 0.06), _own(p, WHITE), "paper", face=[0, 0, 1])
    m.text(p.name, p.words or p.name.replace("_", " ").upper(), (p.w * 0.94, p.h * 0.9), (0, 0, 0.13), _own(p, WHITE), WHITE if dark(_own(p, WHITE)) else "#23272d")


def _latch(m, p):
    F.latch(m, p.name, p.w, p.h, _own(p, STEEL))


def _lock(m, p):
    d = min(p.w, p.h)
    m.cyl(p.name, d, 0.7, (0, 0, 0.35), _own(p, BRASS), "brass", "z", face=[0, 0, 1])
    m.box(p.name, (0.12 * d, 0.5 * d, 0.1), (0, 0, 0.72), BLACK, "paint", face=[0, 0, 1])
    m.joint(p.name, turned=90)


def _hinge(m, p):
    for y in (-1, 1) if p.kind["many"] else (0,):
        at = y * 0.36 * p.kind["high"]
        m.box(p.name, (max(1.4, p.w), max(2.4, p.h), 0.3), (0, at, 0.15), _own(p, STEEL), "metal", round=0.1, face=[0, 0, 1])
        m.cyl(p.name, 0.7, max(2.6, 1.05 * p.h), (0, at, 0.5), tint(_own(p, STEEL), 0.8), "metal", face=[0, 0, 1])


def _screws(m, p):
    many = p.kind["many"]
    F.screws(m, p.name, p.w if many else 0, p.h if many else 0, max(1.0, min(2.0, 0.035 * p.kind["scale"])), n=4 if many else 1, c=_own(p, STEEL))


def _nuts(m, p):
    many = p.kind["many"]
    F.nuts(m, p.name, p.w if many else 0, p.h if many else 0, max(1.4, min(2.6, 0.045 * p.kind["scale"])), n=4 if many else 1, c=_own(p, STEEL))


def _cap(m, p):
    F.cap(m, p.name, min(p.w, p.h), _own(p, DARK if not dark(p.body) else "#c5cacf"))


def _clip(m, p):
    m.box(p.name, (p.w, 0.36 * p.h, 0.6), (0, 0.28 * p.h, 0.3), _own(p, DARK), "plastic", round=0.2, face=[0, 0, 1])
    m.box(p.name, (0.7 * p.w, p.h, 0.6), (0, -0.1 * p.h, 0.9), _own(p, DARK), "plastic", [-7, 0, 0], round=0.25, face=[0, 0, 1])
    m.joint(p.name, open=([0, 0.4 * p.h, 0.6], [1, 0, 0], -50))


def _belt(m, p):
    r, w = 0.5 * min(p.w, p.h), max(p.w, p.h)
    a = 0.5 * (w - 2 * r)
    flat = p.w >= p.h
    pts = [(a + r * math.cos(t), r * math.sin(t)) for t in (math.pi * (i / 6 - 0.5) for i in range(7))] + [(-a - r * math.cos(t), -r * math.sin(t)) for t in (math.pi * (i / 6 - 0.5) for i in range(7))]
    pts = [(x, y) if flat else (-y, x) for x, y in pts]
    if re.search("chain", p.name):
        m.row(p.name, [[x, y, 0.9] for x, y in pts], (0.9, 0.7, 0.7), _own(p, STEEL), "metal", closed=True, gap=1.2, face=[0, 0, 1])
    else:
        m.cord(p.name, [[x, y, 0.9] for x, y in [*pts, pts[0]]], max(0.6, 0.12 * r), _own(p, BLACK), "rubber", face=[0, 0, 1])
    for s in (-1, 1):
        m.cyl(f"{p.name}_pulleys" if "belt" in p.name else p.name, 1.7 * r, 0.8, (s * a if flat else 0, 0 if flat else s * a, 0.5), STEEL, "metal", "z", face=[0, 0, 1])


def _strap(m, p):
    m.box(p.name, (p.w, p.h, 0.4), (0, 0, 0.3), _own(p, "#3a4a5c"), "cloth", round=0.18, face=[0, 0, 1])
    m.box(p.name, (0.14 * p.w, 1.3 * p.h, 0.8), (0.2 * p.w, 0, 0.4), STEEL, "metal", round=0.2, face=[0, 0, 1])


def _spring(m, p):
    d, long = max(1.0, 0.7 * min(p.w, p.h)), max(p.w, p.h)
    m.add(p.name, "coil", _own(p, STEEL), "metal", size=[d, long, d], at=[0, 0, d / 2], turn=[0, 0, 90] if p.w >= p.h else None, thick=max(0.2, 0.12 * d), turns=max(4, round(long / (0.45 * d))), face=[0, 0, 1])


def _seal(m, p):
    if not p.kind["in"] and p.kind["round"]:
        d = 0.24 * p.kind["scale"]
        return m.ring(p.name, d, 0.14 * d, (0, 0, 0.1), _own(p, "#30353c"), "rubber", [90, 0, 0], face=[0, 0, 1], spot=[0, -0.45 * d, 0.3])
    if p.kind.get("round") or p.w < 1.5 * p.h < 2.3 * p.w and max(p.w, p.h) < 0.4 * p.kind["scale"]:
        m.ring(p.name, min(p.w, p.h), max(0.4, 0.1 * min(p.w, p.h)), (0, 0, 0.3), _own(p, "#30353c"), "rubber", [90, 0, 0], face=[0, 0, 1], spot=[0, -0.45 * min(p.w, p.h), 0.7])
    else:
        a, b = p.w / 2, p.h / 2
        m.cord(p.name, [[-a, -b, 0.3], [-a, b, 0.3], [a, b, 0.3], [a, -b, 0.3], [-a, -b, 0.3]], 0.7, _own(p, "#30353c"), "rubber", face=[0, 0, 1], spot=[0, -b, 0.7])
    return None


def _battery(m, p):
    if re.search(r"coin|button_cell|cr20", p.name):
        return F.coin(m, p.name, min(p.w, p.h))
    if re.search(r"pack|lithium|block|car|lead", p.name) or 0.5 < p.w / max(p.h, 0.1) < 2 and max(p.w, p.h) > 0.45 * p.kind["scale"]:
        m.box(p.name, (p.w, p.h, max(1.4, 0.24 * min(p.w, p.h))), (0, 0, max(0.7, 0.12 * min(p.w, p.h))), _own(p, "#30353c"), "plastic", round=0.4, face=[0, 0, 1])
        return m.text(p.name, "BATTERY", (0.6 * p.w, 0.3 * p.h), (0, 0, max(1.4, 0.24 * min(p.w, p.h)) + 0.02), _own(p, "#30353c"), "#e6c13d")
    long, n = max(p.w, p.h), 2 if p.kind["many"] else 1
    d = min(0.3 * long, 0.9 * min(p.w, p.h) / n)
    for i in range(n):
        at = (i - (n - 1) / 2) * 1.12 * d
        with m.on("front", (0, at, 0) if p.w >= p.h else (at, 0, 0)):
            F.cell(m, p.name, d, long, "x" if p.w >= p.h else "y", _own(p, "#2f5f8a"))
    return None


def _motor(m, p):
    F.motor(m, p.name, 0.8 * min(p.w, p.h), max(p.w, p.h) * 0.9, "x" if p.w >= p.h else "y", _own(p, "#7d858d"))


def _board(m, p):
    F.board(m, p.name, p.w, p.h, c=_own(p, "#1f6b45"))


def _roller(m, p):
    d, long = max(1.0, min(p.w, p.h)), max(p.w, p.h)
    m.cyl(p.name, d, long, (0, 0, d / 2), _own(p, "#59626a"), "rubber", "x" if p.w >= p.h else "y", face=[0, 0, 1])
    m.cyl(p.name, 0.4 * d, 1.12 * long, (0, 0, d / 2), STEEL, "metal", "x" if p.w >= p.h else "y")
    m.joint(p.name, turned=90)


def _gear(m, p):
    d = min(p.w, p.h)
    m.cyl(p.name, 0.86 * d, 1.0, (0, 0, 0.5), _own(p, BRASS), "metal", "z", face=[0, 0, 1])
    m.row(p.name, [[0.46 * d * math.cos(math.radians(a)), 0.46 * d * math.sin(math.radians(a)), 0.5] for a in range(0, 360, 12)], (0.09 * d, 0.13 * d, 1.0), _own(p, BRASS), "metal", closed=True, gap=0.18 * d, face=[0, 0, 1])
    m.cyl(p.name, 0.22 * d, 1.3, (0, 0, 0.6), STEEL, "metal", "z", face=[0, 0, 1])
    m.joint(p.name, turned=60)


def _blade(m, p):
    m.box(p.name, (p.w, p.h, max(0.25, 0.04 * min(p.w, p.h))), (0, 0, 0.4), _own(p, "#d3d7da"), "chrome", round=0.05, face=[0, 0, 1])
    m.box(p.name, (p.w, 0.2 * p.h, 0.12), (0, -0.4 * p.h, 0.62), "#f2f4f5", "chrome", face=[0, 0, 1])


def _element(m, p):
    n = 3
    path = []
    for i in range(n):
        y = (i - (n - 1) / 2) * p.h * 0.8 / n
        path += [[-0.44 * p.w, y, 0.8], [0.44 * p.w, y, 0.8]][::1 if i % 2 == 0 else -1]
    m.cord(p.name, path, max(0.5, 0.05 * min(p.w, p.h)), _own(p, "#c4552d"), "metal", face=[0, 0, 1])


def _shelf(m, p):
    m.box(p.name, (p.w, max(0.6, 0.03 * p.kind["scale"]), 4.5), (0, 0, 2.2), _own(p, tint(p.body, 0.9)), "plastic", round=0.2, face=[0, 1, 0])


def _wire(m, p):
    w = max(p.w, 5)
    for i, c in enumerate((RED, "#2f6fae", "#e6c13d")[:3 if p.kind["many"] else 1]):
        y = (i - 1) * 0.7
        m.cord(p.name, [[-w / 2, y, 0.4], [-w / 6, y + 0.9, 1.4], [w / 6, y - 0.7, 1.2], [w / 2, y, 0.4]], 0.45, p.c or c, "rubber", face=[0, 0, 1])


def _port(m, p):
    F.ports(m, p.name, 3 if p.kind["many"] else 1, max(1.2, min(p.w, 0.05 * p.kind["scale"] + 1)), max(0.9, min(p.h, 0.035 * p.kind["scale"] + 0.6)), max(1.8, 0.075 * p.kind["scale"] + 1.2), c=_own(p, "#8d949b"))


def _brush(m, p):
    if p.w > 2.6 * p.h or p.h > 2.6 * p.w:
        d, long = min(p.w, p.h), max(p.w, p.h)
        along = p.w >= p.h
        m.cyl(p.name, 0.5 * d, long, (0, 0, d / 2), _own(p, "#c0392b"), "plastic", "x" if along else "y", face=[0, 0, 1])
        for k in range(5):
            a = 2 * math.pi * k / 5
            y, z = 0.36 * d * math.cos(a), d / 2 + 0.36 * d * math.sin(a)
            m.row(p.name, [[-long / 2, y, z], [long / 2, y, z]] if along else [[y, -long / 2, z], [y, long / 2, z]], (0.3, 0.26 * d, 0.3), "#2b2f35", "cloth", gap=0.7)
        m.joint(p.name, turned=90)
    else:
        F.bristles(m, p.name, p.w, p.h, _own(p, "#d8cfb8"))


def _pad(m, p):
    t = max(0.6, 0.12 * min(p.w, p.h))
    m.box(p.name, (p.w, p.h, t), (0, 0, t / 2), _own(p, "#3f464e"), "foam" if re.search("foam|sponge", p.name) else "cloth", round=0.45 * t, face=[0, 0, 1])


def _seat(m, p):
    t = max(1.4, 0.2 * min(p.w, p.h))
    m.box(p.name, (p.w, p.h, t), (0, 0, t / 2), _own(p, "#30353c"), "leather", round=0.45 * t, face=[0, 0, 1])


def _antenna(m, p):
    long = max(8.0, 0.3 * p.kind["scale"])
    m.cyl(p.name, 1.1, long, (0, 0, long / 2), _own(p, BLACK), "plastic", "z", face=[0, 0, 1])
    m.ball(p.name, 1.3, (0, 0, long), _own(p, BLACK), "plastic")


def _bracket(m, p):
    m.box(p.name, (p.w, p.h, 0.4), (0, 0, 0.2), _own(p, STEEL), "metal", round=0.1, face=[0, 0, 1])
    for x in (-0.34, 0.34):
        m.cyl(p.name, 0.16 * min(p.w, 2 * p.h), 0.1, (x * p.w, 0, 0.42), BLACK, "paint", "z")


def _socket(m, p):
    F.socket(m, p.name, p.w, p.h, _own(p, WHITE))


def _tip(m, p):
    d = min(p.w, p.h)
    m.add(p.name, "cone", _own(p, STEEL), "metal", size=[d, 1.6 * d, d], at=[0, 0, 0.8 * d], turn=[90, 0, 0], face=[0, 0, 1])


def _magnet(m, p):
    m.box(p.name, (p.w, p.h, 0.8), (0, 0, 0.4), _own(p, "#3a3f46"), "metal", round=0.2, face=[0, 0, 1])


def _rope(m, p):
    long = max(p.w, p.h, 6)
    if abs(p.kind["down"][2]) > 0.5:                          # from the top it goes up
        t = max(0.4, 0.012 * p.kind["scale"])
        long = max(7.0, 0.3 * p.kind["scale"])
        m.cord(p.name, [[0, 0, 0], [0.04 * long, 0, 0.5 * long], [0, 0, long]], t, _own(p, "#e4d9c0"), "cloth", face=[0, 0, 1])
        return
    m.cord(p.name, [[0, 0, 0.3], [0, -0.3 * long, 1.0], [0.06 * long, -0.65 * long, 0.8], [0, -long, 0.5]], max(0.4, 0.012 * p.kind["scale"]), _own(p, "#e4d9c0"), "cloth", face=[0, 0, 1])


def _bag(m, p):
    t = max(1.6, 0.4 * min(p.w, p.h))
    m.box(p.name, (p.w, p.h, t), (0, 0, t / 2), _own(p, "#d9cdb4"), "cloth", round=0.48 * t, face=[0, 0, 1])


def _stuff(m, p):
    for i in range(9):
        r = 0.42 * math.sqrt((i + 0.5) / 9)
        x, y, d = r * p.w * math.cos(2.4 * i), r * p.h * math.sin(2.4 * i), 0.3 * min(p.w, p.h)
        m.ball(p.name, (d, d, 0.5 * d), (x, y, 0.1 * d), tint(_own(p, "#9a7a4e"), 0.85 + 0.05 * (i % 5)), "foam", face=[0, 0, 1])


def _water(m, p):
    m.ball(p.name, (p.w, p.h, 0.6), (0, 0, 0.1), _own(p, "#7fbcd6"), "glass", face=[0, 0, 1])


def _knobby(m, p):
    """Something nobody has a word for here: a block of its own colour, with its name on it."""
    t = max(0.8, 0.16 * min(p.w, p.h))
    c = _own(p, tint(p.body, 0.72) if not dark(p.body) else tint(p.body, 1.4))
    m.box(p.name, (p.w, p.h, t), (0, 0, t / 2), c, "plastic", round=0.4 * t, face=[0, 0, 1])


# type: (how it is drawn, its usual side, where on it, how large there, what the names of such parts look like). A size of [w, h] is in hundredths of the side; None: square, by the first number.
# "keep" parts stay where they are, "inside" ones lie behind a cover, "low" ones are on the outside at the bottom.
TYPES = {
    "door": (_door, "front", (50, 50), (84, 84), r"doors?|gate|hatch|shutter"),
    "panel": (_panel, "front", (50, 50), (70, 60), r"panels?|covers?|plate|housing|casing|shroud|guard|fascia|bezel|shield|shell|skin|sheet|board cover|compartment"),
    "flap": (_flap, "front", (50, 30), (40, 30), r"flaps?|visor"),
    "lid": (_lid, "top", (50, 50), (94, 92), r"lids?|top cover|hood|bonnet"),
    "drawer": (_drawer, "front", (50, 25), (84, 24), r"drawers?|dispenser drawer"),
    "tray": (_tray, "front", (50, 10), (76, 10), r"trays?|drip pan|crumb tray|basin|dish"),
    "tank": (_tank, "right", (50, 50), (60, 60), r"tanks?|reservoir|containers?|canister|hopper|bowl|jug|carafe|chamber|cartridge|bucket|vial"),
    "filter": (_filter, "inside", (50, 50), (72, 56), r"filters?|mesh|sieve|strainer|membrane|screen filter"),
    "grille": (_grille, "front", (50, 75), (60, 26), r"grilles?|grills?|vents?|air ?(inlet|outlet|intake)|speakers?|slots|louvers? cover"),
    "louvre": (_louvre, "front", (50, 20), (80, 14), r"louv(re|er)s?|slats?|blinds?|fins?"),
    "fan": (_fan, "front", (50, 55), (56, None), r"fans?|propellers?|impellers?|rotors?|turbine"),
    "coil": (_coil, "inside", (50, 50), (80, 50), r"coils?|radiator|heat ?exchanger|condenser|evaporator|heatsink"),
    "slot": (_slot, "front", (50, 60), (40, 5), r"slots?|slit|opening|gap|inlet|outlet|mouth|crack"),
    "hole": (_hole, "front", (50, 50), (10, None), r"holes?|drain|eyelet|keyhole|valve hole|jet"),
    "spout": (_spout, "front", (50, 72), (10, None), r"spouts?|taps?|faucet|dispenser"),
    "nozzle": (_nozzle, "front", (50, 60), (9, None), r"nozzles?|jets?|sprayer|spray head|muzzle|sensor|valve( stem)?|connector|adapt[eo]r|barrel"),
    "lens": (_lens, "front", (50, 55), (30, None), r"lens(es)?|camera|eyepiece|objective|scope|peephole"),
    "zip": (_zip, "front", (50, 60), (80, 6), r"zips?|zippers?|zip slider|slider"),
    "pipe": (_pipe, "back", (70, 30), (7, None), r"pipes?|tubes?|ducts?|chimney|exhaust|flue"),
    "cable": (_cable, "back", (80, 14), (6, None), r"cables?|power (cord|lead|cable)|leads?|plugs?|(power|electric|mains) (cords?|leads?|cables?|plugs?|supply|line|wires?|connection)|cords?"),
    "hose": (_hose, "back", (25, 20), (8, None), r"hoses?"),
    "button": (_button, "front", (78, 80), (9, None), r"buttons?|trigger|push ?button|reset|start|pedals?"),
    "buttons": (_buttons, "front", (70, 80), (30, 8), r"controls?|control panel|buttons"),
    "keys": (_keys, "front", (50, 40), (60, 40), r"keys|keypad|keyboard"),
    "switch": (_switch, "front", (80, 72), (12, 11), r"switch(es)?|toggle|breaker|selector"),
    "knob": (_knob, "front", (78, 70), (14, None), r"knobs?|dials?|thermostat|regulator|handwheel|adjuster|timer|wheel valve|valve"),
    "lever": (_lever, "right", (50, 60), (26, 8), r"levers?|arms?|cranks?|pawl|choke|throttle|kickstand"),
    "handle": (_handle, "top", (50, 50), (40, 6), r"handles?|grips?|pulls?|rail|bars?|railings?"),
    "screen": (_screen, "front", (50, 72), (44, 20), r"displays?|screens?|monitor|readout|lcd|touch ?screen"),
    "gauge": (_gauge, "front", (30, 74), (18, None), r"gauges?|meters?|manometer|clock face|scale|indicator"),
    "light": (_light, "front", (22, 84), (5, None), r"lights?|leds?|lamps?|bulbs?|status light"),
    "label": (_label, "front", (50, 40), (44, 18), r"labels?|stickers?|logo|name ?plate|sign|badge|instructions|markings?|scale"),
    "latch": (_latch, "front", (50, 88), (12, 8), r"latch(es)?|catch(es)?|buckles?|clasps?|hooks?"),
    "lock": (_lock, "front", (85, 50), (8, None), r"locks?|keyhole|cylinder"),
    "hinge": (_hinge, "front", (4, 50), (4, 10), r"hinges?"),
    "screws": (_screws, "front", (50, 50), (88, 88), r"screws?|bolts?|fasteners?|studs?|pins?|rivets?"),
    "nut": (_nuts, "front", (50, 50), (60, 60), r"nuts?"),
    "cap": (_cap, "top", (70, 50), (22, None), r"caps?|stoppers?|bungs?|corks?|plug|fuel cap|filler|cover cap|valve cap"),
    "clip": (_clip, "front", (50, 88), (10, 10), r"clips?|clamps?|tabs?|pegs?|fastening"),
    "belt": (_belt, "inside", (50, 50), (70, 24), r"belts?|chains?|tracks?"),
    "strap": (_strap, "front", (50, 60), (90, 9), r"straps?|bands?|harness|ribbon|tape|tie|velcro"),
    "spring": (_spring, "inside", (50, 50), (40, 10), r"springs?|dampers?|shock absorber|coil spring"),
    "seal": (_seal, "inside", (50, 50), (86, 86), r"seals?|gaskets?|o[- ]?rings?|washers?|weather ?strip|rubber ring|rims?"),
    "battery": (_battery, "inside", (50, 50), (52, 22), r"batter(y|ies)|cells?|battery pack"),
    "motor": (_motor, "inside", (50, 45), (46, 28), r"motors?|engine|compressor|pump|generator|alternator|starter|actuator|transformer|solenoid"),
    "board": (_board, "inside", (50, 50), (60, 44), r"circuit( board)?|pcb|(main|mother|logic|control) ?board|chips?|electronics|capacitor|fuses?|relay|module"),
    "roller": (_roller, "inside", (50, 50), (70, 12), r"rollers?|drums?|spindles?|axles?|shafts?|spools?|bobbins?|rods?|pole|cylinders?|pistons?|bearings?"),
    "gear": (_gear, "inside", (60, 50), (26, None), r"gears?|cogs?|sprockets?|pulleys?|rotor|disc|disk"),
    "blade": (_blade, "bottom", (50, 50), (50, 10), r"blades?|knife|cutters?|teeth|edge|jaws?|scraper"),
    "element": (_element, "inside", (50, 30), (74, 30), r"(heating )?elements?|heater|burner|filament|igniter|electrodes?"),
    "shelf": (_shelf, "inside", (50, 50), (90, 4), r"shel(f|ves)|racks?|baskets?|divider"),
    "wire": (_wire, "inside", (50, 40), (40, 10), r"wires?|wiring|terminals?|contacts?|thread"),
    "port": (_port, "front", (50, 30), (24, 8), r"ports?|usb.*|jacks?|sockets? port|hdmi.*|connectors"),
    "socket": (_socket, "front", (50, 50), (22, 22), r"sockets?|outlets?|holder|dock|charging .*"),
    "brush": (_brush, "bottom", (50, 40), (70, 14), r"brush(es)?|bristles?|roller brush|broom|mop head|beater bar|agitator"),
    "pad": (_pad, "bottom", (50, 50), (60, 50), r"pads?|cushions?|foam|sponges?|insulation|mat|lining|upholstery|padding|insoles?|liner"),
    "seat": (_seat, "top", (50, 50), (80, 70), r"seats?|saddle|headrest|backrest|armrests?|chin rest"),
    "wheel": (None, "low", (50, 0), (20, None), r"wheels?|casters?|castors?|tyres?|tires?"),
    "leg": (None, "low", (50, 0), (10, None), r"legs?|feet|foot|stands?|supports?|posts?"),
    "base": (None, "low", (50, 0), (108, 8), r"bases?|pedestal|platform|plinth|frame|stand"),
    "antenna": (_antenna, "top", (85, 30), (5, None), r"antennas?|aerials?"),
    "bracket": (_bracket, "back", (50, 80), (40, 12), r"brackets?|mounts?|mounting .*|hangers?|rail mount|holders?"),
    "tip": (_tip, "front", (50, 50), (10, None), r"tips?|points?|needles?|probes?|spikes?|bits?|nibs?|stylus"),
    "magnet": (_magnet, "inside", (50, 50), (16, 12), r"magnets?"),
    "string": (_rope, "top", (50, 50), (8, 40), r"strings?|wicks?|laces?|ropes?|tassels?|tails?|drawstring|cords?"),
    "bag": (_bag, "inside", (50, 45), (56, 66), r"(dust ?)?bags?|sacks?|pouch|pockets?|bladder"),
    "stuff": (_stuff, "inside", (50, 12), (60, 16), r"contents|filling|soil|sand|powder|pellets?|beans?|food|litter|salt|debris|dust|dirt|leaves|crumbs|ice|gravel|granules|grounds"),
    "liquid": (_water, "inside", (50, 20), (70, 24), r"water|liquid|oil|fluid|paint|juice|coolant|ink|glue"),
    "other": (_knobby, "front", (50, 40), (26, 18), r"$^"),
}
_NAMES = {k: re.compile(rf"\b({v[4]})$") for k, v in TYPES.items()}
COVERS = ("door", "panel", "lid", "flap")
VAGUE = {"panel", "wheel", "lever", "base", "leg", "roller", "slot", "hole", "label", "strap", "stuff", "gear", "nozzle", "tray"}         # names that mean many things
PLACE = re.compile(r"\b(edges?|corners?|sides?|middle|cent(re|er)|surface|seams?|ends?|half|halves|area|spots?|front|back|top|bottom|rim|inside|outside|interior|exterior|layers?|body|unit|frame|rest|neck|tip|joints?|line|crease|marks?)$")
OWN = {"tent": ["poles", "guy_ropes", "pegs"], "cage": ["bars"], "table": ["top", "legs"], "shelves": ["sides", "shelf", "back"], "wheel": ["hub", "tyre"], "line": ["end"]}      # what a body has already
WITHIN = {k for k, v in TYPES.items() if v[1] == "inside"}
FILLS = {"seal", "coil", "element", "stuff", "shelf"}


def type_of(name: str) -> str:
    """What kind of part a name stands for, going by its last words: "drain hose" is a hose, "battery cover" a panel."""
    n = re.sub(r"[^a-z0-9 -]", " ", str(name).lower().replace("_", " ")).strip()
    n = re.sub(r"\b(of|for|on|in)\b.*", "", n).strip() or n
    best, size = "other", 0
    for k, pat in _NAMES.items():
        if (m := pat.search(n)) and len(m[0]) > size:
            best, size = k, len(m[0])
    return best


# ---------------------------------------------------------------- the body

class Body:
    """What the parts sit on: its size, and where each side is. ``open`` sides are left free for what lies behind a cover."""

    def __init__(self, m: Make, kind: str, w: float, h: float, d: float, c: str, finish: str):
        self.m, self.kind, self.w, self.h, self.d, self.c, self.finish = m, kind, w, h, d, c, finish
        self.y = 0.0                                          # how far it stands above the table
        self.scale = max(w, h, d)

    def size(self, side: str) -> tuple[float, float]:
        """How wide and how high a side is."""
        w, h, d = self.w, self.h, self.d
        k = {"dome": 0.72, "ball": 0.8, "egg": 0.8, "cone": 0.6, "bottle": 0.92}.get(self.kind, 1) if side not in ("top", "bottom") else {"ball": 0.5, "egg": 0.5, "dome": 0.5, "cone": 0.3, "bottle": 0.3}.get(self.kind, 1)
        a, b = {"front": (w, h), "back": (w, h), "left": (d, h), "right": (d, h), "top": (w, d), "bottom": (w, d)}[side]
        return a * k, b * (k if self.kind != "bottle" or side in ("top", "bottom") else 0.6)

    def at(self, side: str, x: float, y: float):
        """(rotation, place) of a point on a side: x and y in cm from its middle. Round bodies are gone round."""
        w, h, d = self.w, self.h, self.d
        mid = self.y + h / 2
        if side in ("top", "bottom"):
            top = self.y + h if side == "top" else self.y
            if self.kind in ("ball", "egg", "dome") and side == "top":
                top -= h * (0.5 if self.kind != "dome" else 1) * (1 - math.sqrt(max(0.0, 1 - (2 * x / w) ** 2 - (2 * y / d) ** 2)))
            r = SIDES[side]
            return r, [x, top, -y if side == "top" else y]
        if self.kind in ROUND:
            turn = {"front": 0, "right": 90, "back": 180, "left": -90}[side]
            up = 2 * y / h if self.kind != "dome" else 0.5 + y / h
            k = {"ball": lambda: math.sqrt(max(0.05, 1 - up * up)), "egg": lambda: math.sqrt(max(0.05, 1 - up * up)), "dome": lambda: math.sqrt(max(0.05, 1 - max(0, up) ** 2)), "cone": lambda: max(0.1, 0.5 - y / h)}.get(self.kind, lambda: 1)()
            a = turn + math.degrees(math.asin(max(-0.95, min(0.95, x / (0.5 * w * k)))))
            s, c = math.sin(math.radians(a)), math.cos(math.radians(a))
            lean = {"ball": -math.degrees(math.asin(max(-0.95, min(0.95, up)))), "egg": -math.degrees(math.asin(max(-0.95, min(0.95, up)))) * 0.8, "dome": -math.degrees(math.asin(max(0, min(0.95, up)))), "cone": -math.degrees(math.atan2(w / 2, h))}.get(self.kind, 0)
            return mul(rot((0, 1, 0), a), rot((1, 0, 0), lean)), [0.5 * w * k * s, mid + (y - 0.2 * h if self.kind == "bottle" else y), 0.5 * d * k * c]
        r = SIDES[side]
        out = {"front": [x, mid + y, d / 2], "back": [-x, mid + y, -d / 2], "right": [w / 2, mid + y, -x], "left": [-w / 2, mid + y, x]}[side]
        if self.kind in ("lying_cylinder", "wheel") and side in ("front", "back"):
            a = math.asin(max(-0.95, min(0.95, 2 * y / h)))
            z = 0.5 * d * math.cos(a)
            return mul(r, rot((1, 0, 0), -math.degrees(a))), [out[0], mid + y, z if side == "front" else -z]
        return r, out

    def draw(self, spaces: dict[str, tuple]):
        """The body itself. ``spaces``: {side: (x, y, w, h, deep)}, what is left hollow behind a cover."""
        m, w, h, d, c, f, y0, of = self.m, self.w, self.h, self.d, self.c, self.finish, self.y, "body"
        y = y0 + h / 2
        up = [0, 0, 1]
        if self.kind in ("box", "rounded", "cart", "board", "plate"):
            soft = 0.26 * min(w, h, d) if self.kind == "rounded" else min(1.2, 0.08 * min(w, h, d))
            if not spaces:
                m.box(of, (w, h, d), (0, y, 0), c, f, round=soft, face=up if h > 0.35 * d else [0, 1, 0])
                return
            lo, hi = [-w / 2, y0, -d / 2], [w / 2, y0 + h, d / 2]
            for side, (_, _, _, _, deep) in spaces.items():      # the core gives way on the sides that have something in them
                k, far = {"front": (2, 1), "back": (2, 0), "left": (0, 0), "right": (0, 1), "top": (1, 1), "bottom": (1, 0)}[side]
                if far:
                    hi[k] -= deep
                else:
                    lo[k] += deep
            m.box(of, [b - a for a, b in zip(lo, hi, strict=True)], [(a + b) / 2 for a, b in zip(lo, hi, strict=True)], c, f, round=0.1, face=up)
            for side, (sx, sy, sw, sh, deep) in spaces.items():
                a, b = self.size(side)
                r, at = self.at(side, 0, 0)
                with m.on(r, at):
                    for bw, bh, bx, by in ((a, b / 2 - (sy + sh / 2), 0, (b / 2 + sy + sh / 2) / 2), (a, b / 2 + (sy - sh / 2), 0, (-b / 2 + sy - sh / 2) / 2),
                                           (a / 2 - (sx + sw / 2), sh, (a / 2 + sx + sw / 2) / 2, sy), (a / 2 + (sx - sw / 2), sh, (-a / 2 + sx - sw / 2) / 2, sy)):
                        if bw > 0.05 and bh > 0.05:
                            m.box(of, (bw, bh, deep), (bx, by, -deep / 2), c, f, face=[0, 0, 1])
                    m.box(of, (sw, sh, 0.1), (sx, sy, -deep + 0.06), tint(c, 0.35) if not dark(c) else "#0f1113", "paint", face=[0, 0, 1])
            return
        if self.kind == "cylinder":
            if "top" in spaces or "inside" in spaces:
                m.add(of, "cup", c, f, size=[w, h, d], at=[0, y, 0], face=up)
            else:
                m.cyl(of, (w, d), h, (0, y, 0), c, f, face=up)
                for e in (0.035, 0.965):
                    m.ring(of, (w * 1.01, d * 1.01), 0.02 * self.scale, (0, y0 + e * h, 0), tint(c, 0.85), f)
        elif self.kind == "lying_cylinder":
            m.cyl(of, (h, d), w, (0, y, 0), c, f, "x", face=up)
        elif self.kind == "bottle":
            m.add(of, "capsule", c, f, size=[w, 0.8 * h, d], at=[0, y0 + 0.42 * h, 0], face=up)
            m.cyl(of, (w, d), 0.5 * h, (0, y0 + 0.25 * h, 0), c, f, face=up)
            m.cyl(of, 0.34 * w, 0.2 * h, (0, y0 + 0.86 * h, 0), c, f)
        elif self.kind == "pot":
            m.add(of, "cup", c, f, size=[w, h, d], at=[0, y, 0], face=up)
            m.ring(of, (w * 1.02, d * 1.02), 0.03 * self.scale, (0, y0 + 0.985 * h, 0), tint(c, 0.9), f)
        elif self.kind == "tray":
            t = max(0.5, 0.03 * self.scale)
            m.box(of, (w, t, d), (0, y0 + t / 2, 0), c, f, round=0.3 * t, face=[0, 1, 0])
            for x, z, a, b in ((0, d / 2, w, t), (0, -d / 2, w, t), (w / 2, 0, t, d), (-w / 2, 0, t, d)):
                m.box(of, (a, h, b), (x, y, z), c, f, round=0.3 * t)
        elif self.kind in ("ball", "egg"):
            m.ball(of, (w, h, d), (0, y, 0), c, f, face=up)
        elif self.kind == "dome":
            m.ball(of, (w, h, d), (0, y, 0), c, f, form="dome", face=[0, 0.5, 0.86])
        elif self.kind == "cone":
            m.add(of, "cone", c, f, size=[w, h, d], at=[0, y, 0], face=up)
        elif self.kind == "wedge":
            with m.on([[0, -1, 0], [0, 0, -1], [1, 0, 0]], (0, y0, 0)):
                m.slab(of, [[-d / 2, 0], [d / 2, 0], [-d / 2, -h]], w, (0, 0, 0), c, f, round=0.15, face=[0.6, 0, -0.8])
        elif self.kind == "cage":
            t = max(0.35, 0.011 * self.scale)
            for a in (0, 1):
                m.box(of, (w, 2 * t, d), (0, y0 + t + a * (h - 2 * t), 0), tint(c, 0.8), f, round=0.8 * t, face=[0, 1, 0] if a else up)
            for x in (-1, 1):
                m.row("bars", [[x * w / 2, y, -d / 2], [x * w / 2, y, d / 2]], (t, h, t), c, "metal", gap=max(1.2, 0.055 * self.scale), face=[0, 1, 0])
                m.row("bars", [[-w / 2, y, x * d / 2], [w / 2, y, x * d / 2]], (t, h, t), c, "metal", gap=max(1.2, 0.055 * self.scale), face=[0, 1, 0])
        elif self.kind == "tent":
            a = math.degrees(math.atan2(h, d / 2))
            for z in (-1, 1):
                m.box(of, (w, math.hypot(h, d / 2), 0.5), (0, y0 + h / 2, z * d / 4), c, "cloth", [z * (a - 90), 0, 0], round=0.2, face=[0, 0.5, z * 0.86])
            for x in (-1, 1):
                m.cord("poles", [[x * w / 2, y0, d / 2], [x * w / 2, y0 + h * 1.04, 0], [x * w / 2, y0, -d / 2]], 0.9, STEEL, "metal", face=[x, 0, 0])
                m.cord("guy ropes", [[x * w / 2, y0 + h, 0], [x * (w / 2 + 0.3 * w), 0.4, 0]], 0.35, "#e4d9c0", "cloth")
                m.cyl("pegs", 0.8, 3, (x * (w / 2 + 0.3 * w), 1, 0), STEEL, "metal", [0, 0, 20 * x])
        elif self.kind == "table":
            t = max(1.2, 0.05 * self.scale)
            m.box("top", (w, t, d), (0, y0 + h - t / 2, 0), c, f, round=0.4, face=[0, 1, 0])
            F.legs(m, "legs", w, d, h - t, max(1.4, 0.045 * self.scale), tint(c, 0.8), f if f in ("wood", "metal") else "metal")
        elif self.kind == "shelves":
            t = max(1.0, 0.03 * self.scale)
            for x in (-1, 1):
                m.box("sides", (t, h, d), (x * (w - t) / 2, y, 0), c, f, round=0.2, face=[x, 0, 0])
            n = max(3, min(5, round(h / (0.24 * self.scale))))
            for i in range(n):
                m.box("shelf" if i == n - 2 else "other shelves", (w - 2 * t, t, d * 0.97), (0, y0 + t / 2 + i * (h - t) / (n - 1), 0), tint(c, 1.1), f, round=0.2, face=[0, 1, 0])
            m.box("back", (w, h, 0.5), (0, y, -d / 2), tint(c, 0.85), f)
        elif self.kind == "line":
            r = max(5.0, 0.32 * self.scale)
            t = max(0.5, min(2.4, min(w, h, d)))
            pts = [[r * (1 - 0.055 * i / 6) * math.cos(i * math.pi / 6), t / 2 + 0.9 * t * (i // 12), 0.8 * r * (1 - 0.055 * i / 6) * math.sin(i * math.pi / 6)] for i in range(30)]
            m.cord(of, [[r * 1.7, t / 2, 1.05 * r], [r * 1.35, t / 2, 0.5 * r], *pts], t, c, f, face=[0, 1, 0], spot=[0, 2 * t, 0.7 * r])
            for x in (1.7,):
                m.cyl("end", 1.2 * t, 1.5 * t, (r * x, max(0.6 * t, t / 2), 1.05 * r), tint(c, 0.6), "metal", [90, 0, 0])
        elif self.kind == "pipe":
            m.add(of, "tube", c, f, size=[min(h, d), w, min(h, d)], at=[0, y0 + min(h, d) / 2, 0], turn=[0, 0, 90], thick=max(0.3, 0.07 * min(h, d)), face=up)
        elif self.kind == "ring":
            t = max(0.8, 0.12 * w)
            m.ring(of, (w, d), t, (0, y0 + t / 2, 0), c, f, face=[0, 1, 0], spot=[0, t, 0.45 * d])
        elif self.kind == "wheel":
            t = max(1.0, min(d, w, h))
            big = max(w, h)
            m.cyl("tyre" if f == "rubber" else of, big, t, (0, y0 + big / 2, 0), c, f, "z", face=up, spot=[0, y0 + 0.12 * big, t / 2])
            m.cyl("hub", 0.5 * big, 1.06 * t, (0, y0 + big / 2, 0), STEEL, "metal", "z", face=up)
            m.cyl("hub", 0.14 * big, 1.2 * t, (0, y0 + big / 2, 0), DARK, "metal", "z", face=up)
        elif self.kind == "sack":
            m.box(of, (w, h, d), (0, y, 0), c, f if f in ("cloth", "leather", "paper", "plastic") else "cloth", round=0.46 * min(w, h, d), face=[0, 1, 0] if h < 0.7 * w else up)
        elif self.kind == "fabric":
            m.slab(of, [[-w / 2, -d / 2], [w / 2, -d / 2], [w / 2, d / 2], [-w / 2, d / 2]], 0.6, (0, y0 + 0.3, 0), c, f if f in ("cloth", "leather", "paper", "rubber", "foam") else "cloth", round=0.2, face=[0, 1, 0])
        elif self.kind == "heap":
            m.add(of, "dome", c, "foam", size=[w, h, d], at=[0, h / 2, 0], face=[0, 1, 0])
            for i in range(26):
                r = 0.47 * math.sqrt((i + 0.5) / 26)
                x, z = r * w * math.cos(2.4 * i), r * d * math.sin(2.4 * i)
                s = 0.075 * w * (0.8 + 0.1 * (i % 5))
                m.ball(of, (s, 0.8 * s, s), (x, h * math.sqrt(max(0.02, 1 - (2 * r) ** 2)), z), tint(c, 0.8 + 0.09 * (i % 5)), "foam")
        elif self.kind == "liquid":
            m.ball(of, (w, 0.8, d), (0, 0.2, 0), c, "glass", face=[0, 1, 0])
            m.ball(of, (0.3 * w, 0.8, 0.3 * d), (0.52 * w, 0.2, 0.3 * d), c, "glass")


# ---------------------------------------------------------------- tools and sticks, which are held

HEADS = [(r"hammer|mallet|maul|sledge", "hammer"), (r"saw", "saw"), (r"brush|broom|mop|duster|squeegee", "brush"), (r"plier|tong|cutter|crimp|clipper|snip|tweezer|shear|stripper|pincer|clamp|extractor|cracker|puller", "jaws"),
         (r"knife|blade|chisel|scraper|spatula|trowel|float|slicer|shovel|spade|hoe|rake|scoop|peeler|spoon", "blade"), (r"roller|wheel|cutter", "roller"), (r"hook|pick", "hook"),
         (r"gun|drill|dispenser|iron|torch|scanner|sander|grinder|dryer|wand|tester|detector|probe", "gun"), (r"wrench|spanner|ratchet|key", "wrench")]


def _tool(m: Make, name: str, w, h, d, c, finish, parts) -> dict:
    """Something with a handle: its working end is at y = 0, where it touches the work, and the hand is above."""
    what = " ".join([name, *(p["name"] for p in parts)]).lower().replace("_", " ")
    head = next((k for pat, k in HEADS if re.search(rf"\b\w*({pat})", name.lower())), None) or next((k for pat, k in HEADS if re.search(rf"\b\w*({pat})", what)), "blade")
    grip = "handle"
    hold = {"grip": [0, 15, 0], "thick": 2.6, "hold": "upright", "tilt": 30}
    if head == "gun":
        m.box("body", (15, 5.4, 5), (3, 16, 0), c, "plastic", round=1.8, face=[0, 0, 1])
        m.cyl("nozzle", 2.4, 5, (-6.6, 16, 0), STEEL, "metal", "x", face=[-1, 0, 0])
        m.box(grip, (4, 11, 3.6), (6, 9.4, 0), DARK, "rubber", [0, 0, 12], round=1.4, face=[0, 0, 1])
        m.box("trigger", (1, 3, 1.4), (2.8, 11.4, 0), RED, "plastic", round=0.4, face=[-1, 0, 0])
        return {"grip": [5.6, 10, 0], "thick": 4, "hold": "wide", "nozzle": [-9, 16, 0], "spray": [-1, 0, 0], "stands": True}
    if head == "jaws":
        for s in (-1, 1):
            m.cord(grip if s > 0 else "other handle", [[0.5 * s, 6, 0], [2.4 * s, 11, 0], [2.6 * s, 20, 0]], 1.7, c, "rubber")
            m.cord("jaws", [[0.5 * s, 6.4, 0], [1.5 * s, 3.6, 0], [0.35 * s, 0.4, 0]], 1.3, STEEL, "metal")
        m.cyl("pivot", 2, 1.8, (0, 6.2, 0), STEEL, "metal", "z")
        return {"grip": [0, 15, 0], "thick": 5, "hold": "upright", "tilt": 24}
    m.add(grip, "capsule", c, "wood" if finish == "wood" else "rubber", size=[2.6, 12, 2.6], at=[0, 16, 0])
    m.cyl("shaft", 1.1, 7, (0, 7.6, 0), STEEL, "metal")
    if head == "brush":
        with m.on("bottom", (0, 3.4, 0)):
            F.bristles(m, "brush", 7, 3, long=2.4)
    elif head == "roller":
        m.cyl("roller", 5, 7 if "paint" in what or "lint" in what else 1.2, (0, 2.5, 0), "#e8e4d6" if "paint" in what else STEEL, "cloth" if "paint" in what else "metal", "x")
    elif head == "hammer":
        m.box("head", (9, 4, 4), (0, 2, 0), STEEL, "metal", round=0.6)
        m.cyl("shaft", 1.6, 9, (0, 7, 0), c, "wood")
    elif head == "hook":
        m.cord("hook", [[0, 6, 0], [0, 2, 0], [0.8, 0.4, 0], [2, 0.8, 0], [2.2, 2, 0]], 0.7, STEEL, "metal")
    elif head == "wrench":
        m.ring("head", 4.4, 1.2, (0, 2.6, 0), STEEL, "chrome", [90, 0, 0])
    elif head == "saw":
        m.box("blade", (5, 6, 0.3), (0, 3, 0), "#d3d7da", "chrome")
        m.row("teeth", [[-2.4, 0.2, 0], [2.4, 0.2, 0]], (0.5, 0.5, 0.3), "#d3d7da", "chrome", gap=0.6, piece="tooth")
    else:
        m.box("blade", (6, 5, 0.4), (0, 2.5, 0), "#d3d7da", "chrome", round=0.1)
    return hold


def _stick(m: Make, w, h, d, c, finish) -> dict:
    t = max(0.7, min(2.6, sorted((w, h, d))[1]))
    m.cyl("rod", t, 26, (0, 13, 0), c, finish)
    m.cyl("tip", t * 1.02, 2, (0, 1, 0), tint(c, 0.6), finish)
    return {"grip": [0, 15, 0], "thick": t, "hold": "pinch" if t < 1.4 else "upright", "tilt": 26}


# ---------------------------------------------------------------- putting it together

def _num(v, lo, hi, usual):
    return min(hi, max(lo, float(v))) if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else usual


def _pair(v):
    return v if isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in v) else None


def slug(s) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(s or "").lower()).strip("_")[:24].strip("_")


def shown_size(w: float, h: float, d: float) -> float:
    """By how much a thing is drawn larger or smaller than it is, so that a hand can be seen working on it."""
    big = max(w, h, d)
    return SMALL / big if big < SMALL else LARGE / big if big > LARGE else 1.0


def cleaned(d: dict, color: str = "") -> dict:
    """A description with nothing in it that can't be drawn."""
    kind = d.get("body") if d.get("body") in BODIES else "box"
    size = d.get("size") if isinstance(d.get("size"), list) and len(d["size"]) == 3 else [30, 25, 20]
    w, h, dd = (_num(v, 0.2, 2000, 20.0) for v in size)
    k = shown_size(w, h, dd)
    w, h, dd = w * k, h * k, dd * k
    if kind in ("cylinder", "pot", "bottle", "ball", "dome", "cone", "egg"):
        w = dd = max(w, dd) if kind != "egg" else w
        h = w if kind == "ball" else h
    if kind in ("cart", "box", "rounded", "table", "shelves", "tray"):                       # nothing so thin that its sides have no room
        dd, w = max(dd, 0.12 * max(w, h)), max(w, 0.12 * max(h, dd))
    if kind == "board":
        dd = max(1.2, min(dd, 0.14 * max(w, h)))
        w = max(w, 0.25 * h)
    if kind == "plate":
        if h > min(w, dd):                                    # given standing up
            h, dd = dd, h
        h = max(1.0, min(h, 0.16 * max(w, dd)))
    w, h, dd = (max(1.0, v) for v in (w, h, dd))
    c = next((x for x in (color, str(d.get("color") or "")) if HEX.fullmatch(x)), "#c9ced2")
    f = d.get("finish") if d.get("finish") in FINISH else {"sack": "cloth", "fabric": "cloth", "line": "rubber", "wheel": "rubber", "table": "wood", "shelves": "wood"}.get(kind, "plastic")
    parts, seen = [], set()
    for p in (d.get("parts") or [])[:14]:
        if not isinstance(p, dict) or not (name := slug(p.get("name"))) or name in seen or name in ("body", "main_body", "housing", "casing"):
            continue
        seen.add(name)
        t = p.get("type") if p.get("type") in TYPES else type_of(name)
        named = type_of(name)                                 # "lens" is a lens, whatever else it was called; a "plate" may be anything
        t = named if named != "other" and (named not in VAGUE or t == "other") else t
        parts.append({"name": name, "type": t, "side": p.get("side") if p.get("side") in SIDE else None, "at": _pair(p.get("at")), "size": _pair(p.get("size")),
                      "color": p["color"] if HEX.fullmatch(str(p.get("color") or "")) else None, "behind": slug(p.get("behind")), "words": re.sub(r"[^\w .,:%°+/-]", "", str(p.get("text") or ""))[:16]})
    return {"body": kind, "size": (w, h, dd), "color": c, "finish": _FINISH.get(f, f), "on": d.get("on") if d.get("on") in WHERE else "table", "parts": parts}


def _box(p, a, b, body: Body):
    """(x, y, w, h) of a part on a side a wide and b high, in cm from its middle; at least large enough to see."""
    _, _, at, size, _ = TYPES[p["type"]]
    x, y = p["at"] or at
    w, h = p["size"] or size
    s = body.scale
    square = size[1] is None
    least, most = {"screws": (0, 1), "label": (0.12, 1)}.get(p["type"], (0.055, 0.34) if square else (0.05, 1.0))
    w = min(max(_num(w, 1, 100, 30) * a / 100, least * s, 1.0), most * s, a * (0.98 if p["type"] in COVERS else 0.94))
    h = w if square else min(max(_num(h, 1, 100, 30) * b / 100, 0.03 * s, 0.8), b * (0.98 if p["type"] in COVERS else 0.94))
    if square:
        w = h = min(w, a * 0.94, b * 0.94)
    if p["type"] in ("label", "screen", "buttons") and h < 0.09 * s:
        h = min(0.09 * s, b * 0.9)
    if p["type"] == "handle" and (w > h) == (p["type"] == "handle" and min(w, h) > 0.16 * s):
        h = min(h, 0.05 * s) if w >= h else h
    x, y = (_num(x, 0, 100, 50) - 50) * a / 100, (_num(y, 0, 100, 50) - 50) * b / 100
    x, y = max(-(a - w) / 2, min((a - w) / 2, x)), max(-(b - h) / 2, min((b - h) / 2, y))
    return [x, y, w, h]


def _over(p, q) -> float:
    """How much of the smaller of two rectangles lies on the other."""
    x = min(p[0] + p[2] / 2, q[0] + q[2] / 2) - max(p[0] - p[2] / 2, q[0] - q[2] / 2)
    y = min(p[1] + p[3] / 2, q[1] + q[3] / 2) - max(p[1] - p[3] / 2, q[1] - q[3] / 2)
    return max(0.0, x) * max(0.0, y) / max(0.01, min(p[2] * p[3], q[2] * q[3]))


def _apart(boxes: list[tuple[dict, list]], a: float, b: float) -> None:
    """Moves what lies on top of each other by accident to a free place on its side. Something small on something large is meant."""
    for i, (p, r) in enumerate(boxes):
        def clash(r, i=i, p=p):
            return sum(_over(r, q) for o, q in boxes[:i] if o["type"] not in ("screws", "seal", "hinge") and p["type"] not in ("screws", "seal", "hinge") and not _on(o, q, p, r))
        if clash(r) < 0.15:
            continue
        spots = [[x * (a - r[2]) / 8, y * (b - r[3]) / 8, r[2], r[3]] for x in range(-4, 5) for y in range(-4, 5)]
        best = min(spots, key=lambda s: (round(clash(s), 2), math.dist(s[:2], r[:2])))
        if clash(best) > 0.15:                                # nowhere: smaller, then
            small = [[x * (a - 0.6 * r[2]) / 8, y * (b - 0.6 * r[3]) / 8, 0.6 * r[2], 0.6 * r[3]] for x in range(-4, 5) for y in range(-4, 5)]
            best = min([best, *small], key=lambda s: (round(clash(s), 1), -s[2], math.dist(s[:2], r[:2])))
        if clash(best) < clash(r):
            r[:] = best


CARRIES = {"door", "panel", "lid", "flap", "drawer", "screen", "tank", "pad", "seat", "board", "grille", "label"}
CARRIED = {"handle", "latch", "lock", "button", "buttons", "keys", "switch", "knob", "screen", "gauge", "light", "label", "slot", "hole", "nozzle", "port", "cap", "clip", "screws", "hinge", "seal", "louvre", "grille", "lever", "other", "cable"}


def _on(o, q, p, r) -> bool:
    """Is p, small, meant to sit on o, large?"""
    return o["type"] in CARRIES and p["type"] in CARRIED and r[2] * r[3] < 0.55 * q[2] * q[3] and abs(r[0] - q[0]) <= q[2] / 2 + 0.01 and abs(r[1] - q[1]) <= q[3] / 2 + 0.01


def described(d: dict, name: str, color: str = "", wanted: list[str] = (), moving: list[str] = ()) -> tuple[list[dict], dict, dict | None]:
    """(parts, joints, how it is held) of a thing described in words, as things.make gives them. ``wanted``: what the steps call its
    parts; ``moving``: those that come off, open or slide, which have to be there whatever they are."""
    d = cleaned(d, color)
    kind, (w, h, dd), c = d["body"], d["size"], d["color"]
    for p in d["parts"]:
        if p["type"] in ("screws", "nut") and p["size"] and max(p["size"]) < 30 and p["name"].endswith("s"):
            p["at"], p["size"] = None, None                                                # the size of one of them, and not of where they are
    m = Make()
    given = [p for p in d["parts"] if not match(OWN.get(kind, []), p["name"], sure=True)]
    for n in dict.fromkeys(slug(x).removeprefix("new_") for x in wanted):                               # every part that a step works on is there
        if n and not FILTH.fullmatch(n.split("_")[0]) and not match([*(p["name"] for p in given), *OWN.get(kind, [])], n):
            t = type_of(n)
            if t != "other" and not PLACE.search(n.replace("_", " ")) or n in moving and not re.fullmatch(PLACE, n.split("_")[-1]):
                given.append({"name": n, "type": t, "side": None, "at": None, "size": None, "color": None, "behind": "", "words": ""})
    if kind in ("tool", "stick"):
        tool = _tool(m, name, w, h, dd, c, d["finish"], given) if kind == "tool" else _stick(m, w, h, dd, c, d["finish"])
        have = list(dict.fromkeys(p["of"] for p in m.parts))
        for p in given:
            if match(have, p["name"]) or p["type"] in ("handle", "base"):
                continue
            t = p["type"] if TYPES[p["type"]][0] else "other"
            with m.on("front", (0, 17 - 2.6 * (len(m.joints) % 3), 1.3)):
                TYPES[t][0](m, Part(p["name"], _about(p, 24, dd, 12, [0, -1, 0], 0), 2.4, 2.0, p["color"], c, p["words"]))
        return finish(m, None, tool)
    body = Body(m, kind, w, h, dd, c, d["finish"])

    # what it stands on
    low = [p for p in given if TYPES[p["type"]][1] == "low"]
    if kind == "cart" and not any(p["type"] == "wheel" for p in low):
        low.append({"name": "wheels", "type": "wheel", "color": None})
    if kind not in ("table", "shelves", "line", "fabric", "heap", "liquid", "wheel", "ring", "plate"):
        r = 0.0
        for p in low:
            if p["type"] == "wheel":
                r = max(1.6, min(0.17 * h + 0.6, 0.09 * body.scale + 0.5) * (1.6 if kind == "cart" else 1))
                F.wheels(m, p["name"], w * 0.84, dd * 0.8, r, max(0.9, 0.5 * r), c=p["color"] or "#26272a", y=r)
                body.y = max(body.y, 1.55 * r)
        for p in low:
            if p["type"] == "leg":
                tall = max(1.2, 0.14 * h) if r else max(1.4, (0.16 if re.search("feet|foot", p["name"]) else 0.45) * min(h, 0.6 * body.scale))
                if not r:
                    lying = kind in ("lying_cylinder", "ball", "egg", "wheel")
                    F.legs(m, p["name"], w * (0.8 if lying or kind in ROUND else 1), dd * (0.62 if lying else 0.8 if kind in ROUND else 1), tall + (0.2 * h if lying else 0.2), max(0.9, 0.035 * body.scale), p["color"] or DARK)
                    body.y = max(body.y, tall)
            elif p["type"] == "base" and not r:
                t = max(1.0, 0.07 * h)
                if kind in ROUND:
                    m.cyl(p["name"], (1.1 * w, 1.1 * dd), t, (0, t / 2, 0), p["color"] or tint(c, 0.6), "plastic", face=[0, 0, 1])
                else:
                    m.box(p["name"], (1.06 * w, t, 1.06 * dd), (0, t / 2, 0), p["color"] or tint(c, 0.6), "plastic", round=0.4 * t, face=[0, 0, 1])
                body.y = max(body.y, t)
        given = [p for p in given if p not in low]
    if d["on"] == "wall" and kind in ("box", "rounded", "board", "cylinder", "plate", "lying_cylinder"):
        body.y = max(body.y, 8.0)

    if kind == "cart":
        for p in [p for p in given if p["type"] == "handle"][:1]:
            _push(m, Part(p["name"], _about(p, body.scale, dd, h, [0, -1, 0], 0), w, h, p["color"], c), w, h, body.y, -dd / 2)
            given = [q for q in given if q is not p]

    # what is behind what
    covers = [p for p in given if p["type"] in COVERS and p["side"] != "inside"]
    for p in given:
        behind = match([q["name"] for q in covers], p["behind"]) if p["behind"] else None
        cover = next((q for q in covers if q["name"] == behind and q is not p), None)
        if cover is None and p not in covers and (p["side"] == "inside" or p["side"] is None and p["type"] in WITHIN):
            mine = [q for q in covers if set(q["name"].split("_")) & set(p["name"].split("_")) - {"cover", "door", "lid", "panel"}]
            cover = (mine or sorted(covers, key=lambda q: COVERS.index(q["type"])) or [None])[0]
        p["in"] = cover["name"] if cover and p not in covers else None
        if p["in"]:
            p["side"] = cover["side"] or TYPES[cover["type"]][1]
        elif p["side"] in (None, "inside"):
            usual = TYPES[p["type"]][1]
            full = {q["side"] for q in given if q is not p and q["type"] in ("door", "tank", "grille", "drawer", "screen", "fan", "keys")}
            p["side"] = usual if usual not in ("inside", "low") else next((x for x in ("front", "right", "top", "left") if x not in full), "front")
        if (kind in ("plate", "tray", "fabric", "ring", "table", "heap", "liquid", "line") or kind == "sack" and h < 0.7 * w) and p["side"] == "front" and p["type"] not in ("drawer", "cable"):
            p["side"] = "top"                                 # there is no front to speak of
        elif kind == "pot" and p["side"] == "top" and p["type"] == "handle":
            p["side"] = "right"

    # where on its side each one is
    places, spaces = {}, {}
    for side in SIDES:
        a, b = body.size(side)
        mine = sorted((p for p in given if p["side"] == side and not p["in"]), key=lambda p: (p["type"] not in CARRIES, p["type"] not in COVERS))
        boxes = [(p, _box(p, a, b, body)) for p in mine]
        boxes.sort(key=lambda x: (x[0]["type"] not in CARRIES, -x[1][2] * x[1][3]))
        _apart(boxes, a, b)
        for p, r in boxes:
            places[p["name"]] = (side, r)
        for q, r in boxes:
            inner = [p for p in given if p["in"] == q["name"]]
            if not inner or q["type"] not in COVERS:
                continue
            if r[2] * r[3] < 0.12 * a * b:                    # too small a cover for what is said to be behind it
                r[2], r[3] = max(r[2], 0.4 * a), max(r[3], 0.4 * b)
                r[0], r[1] = max(-(a - r[2]) / 2, min((a - r[2]) / 2, r[0])), max(-(b - r[3]) / 2, min((b - r[3]) / 2, r[1]))
            deep = min(0.42 * {"front": dd, "back": dd, "left": w, "right": w}.get(side, h), max(3.0, 0.16 * body.scale))
            sw, sh = r[2] * 0.93, r[3] * 0.92
            if side not in spaces:
                spaces[side] = (r[0], r[1], sw, sh, deep)
            within = [(p, _box({**p, "at": p["at"], "size": p["size"]}, sw, sh, body)) for p in inner]
            within.sort(key=lambda x: (x[0]["type"] not in FILLS, -x[1][2] * x[1][3]))
            _apart(within, sw, sh)
            for p, s in within:
                places[p["name"]] = (side, [r[0] + s[0], r[1] + s[1], s[2], s[3]])
    body.draw(spaces)

    # and the parts themselves, the large ones first
    hollow = kind in ("box", "rounded", "cart", "board", "plate")
    levels: dict[str, float] = {}
    order = sorted(given, key=lambda p: (p["in"] is None, p["type"] not in CARRIES, -places[p["name"]][1][2] * places[p["name"]][1][3]))
    for p in order:
        side, (x, y, pw, ph) = places[p["name"]]
        r, at = body.at(side, x, y)
        out = 0.0
        if p["in"]:
            deep = spaces.get(side, (0, 0, 0, 0, 0))[4] if hollow else 0
            out = -deep + 0.1 if hollow else 0.0
            if p["type"] in FILLS and p["type"] != "seal":
                pass
            elif any(q is not p and q["in"] == p["in"] and q["type"] in FILLS and _over(places[q["name"]][1], [x, y, pw, ph]) > 0.3 for q in given):
                out += 1.0
        else:
            under = [q for q in order if q["name"] in levels and not q["in"] and places[q["name"]][0] == side and _on(q, places[q["name"]][1], p, [x, y, pw, ph])]
            if under:
                top = max(under, key=lambda q: levels[q["name"]])
                out = levels[top["name"]]
                if top["type"] in (*COVERS, "drawer", "tank"):
                    m.joint(p["name"], **{"with": top["name"]})
        n = len(m.parts)
        with m.on(r, at), m.on("front", (0, 0, out)):
            down = {"top": [0, 0, -1], "bottom": [0, 0, 1]}.get(side, [0, -1, 0])
            about = _about(p, body.scale, {"front": dd, "back": dd, "left": w, "right": w}.get(side, h), ph, down, at[1] if side not in ("top", "bottom") else 0, kind in ROUND or kind == "lying_cylinder")
            (TYPES[p["type"]][0] or _knobby)(m, Part(p["name"], about, pw, ph, p["color"], c, p["words"]))
        if p["in"]:
            m.joint(p["name"], behind=p["in"])
            if "out" not in m.joints.get(p["name"], {}):
                m.joint(p["name"], out=[v * max(6.0, 0.25 * body.scale) for v in (r[0][2], r[1][2], r[2][2])])
        if p["type"] in CARRIES and len(m.parts) > n:
            t = {"door": min(2.2, max(0.6, 0.06 * min(pw, ph))), "panel": min(1.6, max(0.4, 0.06 * min(pw, ph))), "flap": min(1.6, max(0.4, 0.06 * min(pw, ph))), "lid": max(0.8, 0.045 * max(pw, ph)), "drawer": min(1.4, max(0.5, 0.1 * ph)),
                 "screen": 0.84, "tank": min(5.0, max(2.0, 0.4 * min(pw, ph))), "board": 0.4, "grille": 0.7, "label": 0.13}.get(p["type"], 0.8)
            levels[p["name"]] = out + t
    for p in given:                                           # a screw that holds a cover on
        if p["type"] in ("screws", "hinge") and "with" not in m.joints.get(p["name"], {}):
            hosts = [q for q in covers if places[q["name"]][0] == places[p["name"]][0]]
            if hosts and not p["in"]:
                m.joint(p["name"], **{"with": hosts[0]["name"]})
    if d["on"] == "wall" and body.y >= 8.0:
        (x0, _, _), (x1, y1, _) = around(m.parts)
        back = -dd / 2
        m.box("wall", (max(40.0, 1.5 * (x1 - x0)), max(34.0, y1 + 8), 1.4), ((x0 + x1) / 2, max(34.0, y1 + 8) / 2, back - 0.8), "#c6d1cd", "paint")
    return finish(m)


def _about(p, scale, deep, high, down, floor, is_round=False) -> dict:
    """What a part may need to know about the thing it is on."""
    many = p["name"].endswith("s") and not p["name"].endswith("ss") or p["type"] == "hinge" and high > 0.3 * scale
    return {"in": p.get("in"), "scale": scale, "deep": 0.8 * deep, "many": many, "high": high, "down": down, "floor": floor, "round": is_round}
