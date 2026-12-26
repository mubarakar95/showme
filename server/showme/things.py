"""Household things, ready made: a chair that looks like a chair, with parts that have names.

A language model can say which part of a chair does what, and is bad at building the chair. So what people repair most is made
here by hand, from the same simple pieces as anything else a tutorial shows (web/tut/custom.js), and the model picks from the
list. Every piece belongs to a named part ("gas lift"); moves.py takes the parts off, opens them and turns the thing over.

Sizes are in cm, x right, y up, z towards the viewer, y = 0 the table. Small things are drawn larger than life so that a hand
can be seen working on them, and large ones smaller.
"""
from __future__ import annotations

import math
import re
from contextlib import contextmanager
from functools import cache

from .moves import add, app, around, euler, extent, matrix, mul, put, rot

BIG = 60                                                       # nothing is drawn larger than this
STEEL, DARK, BLACK, WHITE, CREAM, WOOD, BRASS, RED, RUBBER = "#b9bec4", "#3a3f46", "#1f2226", "#f2f2ee", "#e9e2d0", "#a9713f", "#c99a45", "#c0392b", "#26272a"

THINGS: dict[str, dict] = {}


def thing(key: str, names: str, color: str = "", scene: str = "", tool: dict | None = None):
    """Registers a maker. ``names``: what it is called, as a pattern; ``color``: its usual colour; ``scene``: where it stands."""
    def keep(f):
        THINGS[key] = {"make": f, "names": re.compile(rf"\b({names})(s|es)?\b"), "color": color, "scene": scene, "tool": tool}
        return f
    return keep


SIDES = {k: rot(*v) for k, v in {"front": ((1, 0, 0), 0), "back": ((0, 1, 0), 180), "right": ((0, 1, 0), 90), "left": ((0, 1, 0), -90), "top": ((1, 0, 0), -90), "bottom": ((1, 0, 0), 90)}.items()}


class Make:
    """Collects the pieces of one thing."""

    def __init__(self):
        self.parts, self.joints, self.count, self.faults, self.frame = [], {}, {}, set(), None

    @contextmanager
    def on(self, side="front", at=(0, 0, 0)):
        """What is made inside this lies on one side of the thing, at ``at``: x and y along that side as it is seen, z out of it."""
        was, r, t = self.frame, SIDES[side] if isinstance(side, str) else side, list(at)
        self.frame = (mul(was[0], r), add(app(was[0], t), was[1])) if was else (r, t)
        try:
            yield self
        finally:
            self.frame = was

    def add(self, of: str, form: str, color: str, finish: str, **k):
        of = of.replace(" ", "_")
        n = self.count[of] = self.count.get(of, 0) + 1
        p = {"id": of if n == 1 else f"{of}_{n}", "of": of, "form": form, "color": color, "finish": finish, **{a: b for a, b in k.items() if b is not None}}
        self.parts.append(put(p, *self.frame) if self.frame else p)

    def box(self, of, size, at, color, finish="plastic", turn=None, **k):
        self.add(of, "box", color, finish, size=list(size), at=list(at), turn=turn, **k)

    def cyl(self, of, d, h, at, color, finish="metal", along="y", form="cylinder", **k):
        self.add(of, form, color, finish, size=[d, h, d] if not isinstance(d, tuple) else [d[0], h, d[1]], at=list(at), turn={"x": [0, 0, 90], "z": [90, 0, 0]}.get(along) if isinstance(along, str) else along, **k)

    def ball(self, of, size, at, color, finish="plastic", form="ball", **k):
        self.add(of, form, color, finish, size=[size] * 3 if isinstance(size, (int, float)) else list(size), at=list(at), **k)

    def ring(self, of, d, thick, at, color, finish="metal", turn=None, **k):
        self.add(of, "ring", color, finish, size=[d, thick, d] if not isinstance(d, tuple) else [d[0], thick, d[1]], at=list(at), turn=turn, **k)

    def cord(self, of, path, thick, color, finish="rubber", **k):
        self.add(of, "cord", color, finish, path=[list(p) for p in path], thick=thick, **k)

    def band(self, of, path, width, thick, color, finish="cloth", **k):
        self.add(of, "ribbon", color, finish, path=[list(p) for p in path], width=width, thick=thick, **k)

    def slab(self, of, points, h, at, color, finish="cloth", turn=None, **k):
        self.add(of, "slab", color, finish, points=[list(p) for p in points], size=[1, h, 1], at=list(at), turn=turn, **k)

    def row(self, of, path, size, color, finish="metal", **k):
        self.add(of, "row", color, finish, path=[list(p) for p in path], size=list(size), **k)

    def screw(self, of, at, d=2.0, h=3.0, face=(0, 1, 0), color=STEEL):
        turn = {(0, 0, 1): [90, 0, 0], (1, 0, 0): [0, 0, -90], (-1, 0, 0): [0, 0, 90], (0, -1, 0): [180, 0, 0]}.get(tuple(face))
        self.add(of, "screw", color, "metal", size=[d, h, d], at=[a - f * h * 0.42 for a, f in zip(at, face, strict=True)], turn=turn, face=list(face))

    def face(self, of, *way):
        next(p for p in self.parts if p["of"] == of.replace(" ", "_"))["face"] = list(way)

    def fault(self, *of):
        """What is wrong with it (a crack, a stain): only drawn when the tutorial is about that."""
        self.faults |= {n.replace(" ", "_") for n in of}

    def text(self, of, words, size, at, color=WHITE, ink="#23272d", bend=None, **k):
        """Something printed: a label, a scale, a sign. ``bend``: the radius of the can or bottle it goes round."""
        self.add(of, "label", color, "paper", size=[*size, 0.1], at=list(at), text=words, ink=ink, bend=bend, **{"face": [0, 0, 1], **k})

    def joint(self, of, **k):
        if self.frame:                                         # given as seen on that side
            r, t = self.frame
            k = {a: ([round(x, 3) for x in add(app(r, v[0]), t)], app(r, v[1]), v[2]) if a in ("open", "shut") and isinstance(v[0], list | tuple) else app(r, v) if isinstance(v, list | tuple) else v for a, v in k.items()}
        self.joints.setdefault(of.replace(" ", "_"), {}).update(k)


def frame_path(x0, y0, x1, y1, z):
    """Once round a rectangle that faces the viewer, with tight corners."""
    c, out = 0.8, []
    for (x, y), (a, b), (d, e) in (((x0, y0), (0, 1), (1, 0)), ((x1, y0), (-1, 0), (0, 1)), ((x1, y1), (0, -1), (-1, 0)), ((x0, y1), (1, 0), (0, -1))):
        out += [[x + a * c, y + b * c, z], [x, y, z], [x + d * c, y + e * c, z]]
        out.append([x + d * abs(x1 - x0) / 2, y + e * abs(y1 - y0) / 2, z])
    return out


def arc(n, r, y=0.0, start=0.0, end=360.0, cx=0.0, cz=0.0, rz=None):
    """Points round a circle that lies flat."""
    return [[round(cx + r * math.cos(math.radians(start + (end - start) * i / n)), 3), y, round(cz + (rz or r) * math.sin(math.radians(start + (end - start) * i / n)), 3)] for i in range(n)]


def wheel(m, of, d, w, at, along="z", rim=STEEL, tyre=RUBBER, spokes=0):
    x, y, z = at
    if spokes:
        m.ring(of, d, w, at, tyre, "rubber", [90, 0, 0] if along == "z" else [0, 0, 90])
        m.ring(of, d - 1.6 * w, w * 0.5, at, rim, "chrome", [90, 0, 0] if along == "z" else [0, 0, 90])
        for i in range(spokes):
            a, r = math.pi * i / spokes, d / 2 - w
            m.cord(of, [[x - r * math.cos(a), y - r * math.sin(a), z], [x + r * math.cos(a), y + r * math.sin(a), z]] if along == "z" else [[x, y - r * math.sin(a), z - r * math.cos(a)], [x, y + r * math.sin(a), z + r * math.cos(a)]], 0.18, STEEL, "metal")
    else:
        m.cyl(of, d, w, at, tyre, "rubber", along)
        m.cyl(of, d * 0.55, w * 1.08, at, rim, "plastic", along)
        m.cyl(of, d * 0.2, w * 1.16, at, STEEL, "metal", along)


def wall(m, w=58, h=46, color="#e4ded2"):
    m.box("wall", (w, h, 1.6), (0, h / 2, -0.8), color, "paint")


# ---------------------------------------------------------------- furniture

@thing("office_chair", "(office|desk|computer|swivel|gaming|revolving) (chair|seat)", "#3b4048", "floor")
def office_chair(m, c):
    m.box("seat", (30, 5, 29), (0, 29, 0), c, "cloth", round=2.4)
    m.box("backrest", (27, 28, 4), (0, 47, -14), c, "cloth", [-8, 0, 0], round=2)
    m.cord("backrest", [[0, 25, -4], [0, 25, -15], [0, 30, -17], [0, 40, -16]], 2, BLACK, "plastic")
    m.cyl("gas lift", 3, 13, (0, 19, 0), STEEL, "chrome")
    m.cyl("gas lift", 5, 11, (0, 10.5, 0), BLACK, "metal")
    m.box("mechanism", (11, 2, 12), (0, 25.6, 0), DARK, "metal", round=0.5)
    m.cord("height lever", [[4, 25.4, 2], [12, 25.2, 2], [18, 24.4, 2]], 1.1, BLACK, "plastic", spot=[17, 24.6, 2])
    m.cyl("base", 7, 4, (0, 5.4, 0), BLACK, "plastic")
    for i in range(5):
        a = math.radians(72 * i + 90)
        x, z = 19 * math.cos(a), 19 * math.sin(a)
        m.cord("base", [[0, 6, 0], [x * 0.5, 5.6, z * 0.5], [x, 4.6, z]], 2.4, BLACK, "plastic")
        m.cyl("wheels", 3.4, 2.4, (x, 1.7, z), RUBBER, "rubber", [90, 72 * i, 0])
    for s, side in ((-1, "left"), (1, "right")):
        m.cord("armrests", [[13 * s, 27, 2], [17 * s, 27, 2], [17.5 * s, 33, 1], [17.5 * s, 38, 0]], 1.8, BLACK, "plastic")
        m.box("armrests", (4.4, 1.8, 16), (17.5 * s, 39, 0), BLACK, "rubber", round=0.8)
    for x, z in ((-4, -4), (4, -4), (-4, 4), (4, 4)):
        m.screw("mechanism screws", (x, 24.5, z), 1.6, 2, (0, -1, 0))
    m.joint("gas lift", up=[0, 5, 0], out=[0, -12, 0])
    m.joint("height lever", turned=25)


@thing("chair", "(dining |kitchen |wooden |rocking )?chair|(bar ?)?stool", "#b07a45", "floor")
def chair(m, c):
    m.box("seat", (28, 2.6, 27), (0, 27, 0), c, "wood", round=1)
    for x, z, of in ((11.6, 11, "leg"), (-11.6, 11, "other legs"), (11.6, -11.6, "other legs"), (-11.6, -11.6, "other legs")):
        m.cyl(of, 2.8, 26, (x, 13, z), c, "wood", taper=1.25)
    for x in (-11.6, 11.6):
        m.cyl("backrest", 2.6, 31, (x, 43, -12.4), c, "wood", [-5, 0, 0])
        m.cyl("rungs", 1.5, 22, (x, 10, 0), c, "wood", "z")
    for y in (39, 46, 53):
        m.box("backrest", (22, 4, 1.4), (0, y, -12.4 - (y - 43) * 0.09), c, "wood", [-5, 0, 0], round=0.6)
    m.cyl("rungs", 1.5, 22, (0, 12, 0), c, "wood", "x")
    m.screw("screw", (11.6, 28.4, 11), 1.8, 4)


@thing("table", "(coffee |dining |side |bedside |kitchen )?table|desk|workbench", "#a9713f", "floor")
def table(m, c):
    m.box("top", (56, 2.4, 34), (0, 33, 0), c, "wood", round=0.8)
    m.box("frame", (48, 4, 1.6), (0, 30, 13), c, "wood")
    m.box("frame", (48, 4, 1.6), (0, 30, -13), c, "wood")
    for x, z, of in ((24.5, 13.5, "leg"), (-24.5, 13.5, "other legs"), (24.5, -13.5, "other legs"), (-24.5, -13.5, "other legs")):
        m.box(of, (3.2, 32, 3.2), (x, 16, z), c, "wood", round=0.4)
    m.box("bracket", (4, 4, 0.5), (20.6, 29.6, 14.2), STEEL, "metal")
    m.screw("screw", (21, 30, 14.5), 1.5, 2.5, (0, 0, 1))
    m.cyl("ring mark", 7, 0.06, (-10, 34.25, 4), "#e6d6bd", "paint")
    m.joint("leg", turned=60)
    m.fault("ring mark")


@thing("drawers", "(chest of |set of )?drawers?|dresser|nightstand|bedside cabinet|filing cabinet|drawer unit", "#c39a6b", "floor")
def drawers(m, c):
    pale = "#dcc39c"
    for x in (-19, 19):
        m.box("cabinet", (1.6, 38, 28), (x, 20, 0), c, "wood")
    m.box("cabinet", (39.6, 1.8, 29), (0, 39.8, 0), c, "wood", round=0.4)
    m.box("cabinet", (36.4, 1.4, 28), (0, 1.8, 0), c, "wood")
    m.box("cabinet", (36.4, 36, 0.8), (0, 20, -13.4), pale, "wood")
    for i, of in enumerate(("bottom drawer", "drawer", "top drawer")):
        y = 8.6 + 12 * i
        m.box(of, (36, 11, 1.6), (0, y, 14.2), c, "wood", round=0.3, face=[0, 0, 1])
        m.box(of, (33, 0.8, 25), (0, y - 4, 1), pale, "wood")
        for x in (-16.4, 16.4):
            m.box(of, (0.9, 8, 25), (x, y - 0.4, 1), pale, "wood")
        m.box(of, (33, 8, 0.8), (0, y - 0.4, -11), pale, "wood")
        m.cord(of.replace("drawer", "handle"), [[-4, y, 15], [-4, y, 17], [4, y, 17], [4, y, 15]], 0.9, STEEL, "chrome", face=[0, 0, 1])
        for x in (-17.6, 17.6):
            m.box("runners" if of == "drawer" else "other runners", (0.8, 1.6, 25), (x, y - 1, 0.4), STEEL, "metal")
        m.joint(of, out=[0, 0, 17])
    m.screw("runner screw", (17.1, 19.6, 11), 1.3, 1.6, (-1, 0, 0))
    m.joint("handle", out=[0, 0, 6])


@thing("cupboard", "cupboard|cabinet|wardrobe|closet|(cupboard|cabinet|wardrobe|kitchen) door", "#dfe3df", "floor")
def cupboard(m, c):
    inner = "#c9a877"
    for x in (-19, 19):
        m.box("cabinet", (1.6, 46, 22), (x, 23, 0), c, "paint")
    for y in (0.8, 45.2):
        m.box("cabinet", (39.6, 1.6, 22), (0, y, 0), c, "paint")
    m.box("cabinet", (37, 44, 0.8), (0, 23, -10.6), inner, "wood")
    m.box("shelf", (36.4, 1.4, 19), (0, 23, -0.5), inner, "wood")
    m.box("door", (39, 45, 1.8), (0, 23, 12.2), c, "paint", round=0.4, face=[0, 0, 1])
    m.box("door", (28, 34, 0.5), (0, 23, 13.1), c, "paint", round=0.2)
    m.cord("handle", [[15, 20, 13], [15, 20, 15.4], [15, 27, 15.4], [15, 27, 13]], 0.9, STEEL, "chrome", face=[0, 0, 1], spot=[15, 23.5, 15.8])
    for y, n in ((38, "top hinge"), (8, "bottom hinge")):
        m.box(n, (4.4, 5, 0.5), (-15.6, y, 13.5), STEEL, "metal", round=0.2, face=[0, 0, 1])
        m.box(n, (1.6, 5, 2), (-19.4, y, 12.4), STEEL, "metal")
        m.cyl(n, 1.3, 5.6, (-18.4, y, 13.6), STEEL, "metal")
        for dy in (-1.4, 1.4):
            m.screw("hinge screws", (-15, y + dy, 14), 1.4, 1.6, (0, 0, 1))
    m.joint("door", open=([-19, 23, 12.2], [0, 1, 0], -105))


@thing("door", "(front |back |bedroom |bathroom |interior |internal |squeaky |creaky )?door|doorknob|door ?(handle|knob|latch|lock|hinge)", "#e7e3da", "floor")
def door(m, c):
    m.box("frame", (3, 58, 5), (-19, 29, 0), WHITE, "paint")
    m.box("frame", (3, 58, 5), (19, 29, 0), WHITE, "paint")
    m.box("frame", (41, 3, 5), (0, 57.5, 0), WHITE, "paint")
    m.box("door", (34, 54, 2), (0, 28.2, 1), c, "paint", round=0.3, face=[0, 0, 1])
    for y, h in ((42, 20), (15, 22)):
        for x in (-7.6, 7.6):
            m.box("door", (11, h, 0.6), (x, y, 1.9), c, "paint", round=0.25)
    m.cyl("handle", 3.4, 0.6, (13.4, 28, 2.4), STEEL, "chrome", "z", face=[0, 0, 1])
    m.cord("handle", [[13.4, 28, 2.4], [13.4, 28, 5], [6.6, 28, 5]], 1.3, STEEL, "chrome")
    m.box("latch", (0.8, 2.6, 1), (17.3, 28, 1), BRASS, "brass", face=[0, 0, 1])
    m.cyl("lock", 1.8, 0.6, (13.4, 22, 2.4), BRASS, "brass", "z", face=[0, 0, 1])
    m.screw("handle screws", (13.4, 29.2, 2.8), 0.9, 1, (0, 0, 1))
    m.screw("handle screws", (13.4, 26.8, 2.8), 0.9, 1, (0, 0, 1))
    for y, n in ((48, "top hinge"), (9, "bottom hinge")):
        m.cyl(n, 1.5, 5, (-17.3, y, 2.8), STEEL, "metal", face=[0, 0, 1])
        m.box(n, (3, 5, 0.3), (-15.6, y, 2.1), STEEL, "metal")
        m.box(n, (1.6, 5, 0.3), (-18.4, y, 2.6), STEEL, "metal")
        for dy in (-1.5, 1.5):
            m.screw("hinge screws", (-15.2, y + dy, 2.35), 1, 1, (0, 0, 1))
        m.cyl("hinge pin", 0.8, 6.4, (-17.3, y + 0.5, 2.8), BRASS, "brass", face=[0, 1, 0])
    m.joint("door", open=([-17.3, 28, 2.8], [0, 1, 0], -75))
    m.joint("handle", turned=-35)
    m.joint("hinge pin", out=[0, 5, 0])


@thing("window", "(sash |double[- ]glazed )?window( pane| frame| handle| seal)?", "#f4f4f1", "floor")
def window(m, c):
    for x in (-23, 23):
        m.box("frame", (3, 44, 5), (x, 24, 0), c, "paint")
    m.box("frame", (49, 3, 5), (0, 46.5, 0), c, "paint")
    m.box("sill", (56, 2, 10), (0, 1, 2), c, "paint", round=0.6)
    for x, of in ((-10.8, "sash"), (10.8, "other sash")):
        m.box(of, (2.4, 40, 2.4), (x - 9, 24, 1), c, "plastic", face=[0, 0, 1])
        m.box(of, (2.4, 40, 2.4), (x + 9, 24, 1), c, "plastic")
        for y in (4.4, 43.6):
            m.box(of, (20.4, 2.4, 2.4), (x, y, 1), c, "plastic")
        m.box("glass" if of == "sash" else of, (15.8, 37, 0.5), (x, 24, 1), "#cfe5ec", "clear", face=[0, 0, 1])
        m.cord("seal" if of == "sash" else "other seal", frame_path(x - 7.8, 5.6, x + 7.8, 42.4, 2), 0.5, RUBBER, "rubber", closed=True, face=[0, 0, 1])
    m.cyl("handle", 2, 0.8, (-1.8, 24, 2.6), STEEL, "chrome", "z", face=[0, 0, 1])
    m.box("handle", (1.3, 8, 1), (-1.8, 21, 3.4), STEEL, "chrome", round=0.4)
    m.joint("sash", open=([-21, 24, 1], [0, 1, 0], -60))
    m.joint("handle", turned=90)


@thing("shelf", "shel(f|ves)|shelving|floating shelf|bracket", "#b98a5a", "floor")
def shelf(m, c):
    wall(m)
    m.box("shelf", (46, 2, 15), (0, 28, 8), c, "wood", round=0.4)
    for x, of in ((14, "bracket"), (-14, "other bracket")):
        m.box(of, (2.4, 14, 0.7), (x, 20, 0.4), DARK, "metal", face=[0, 0, 1])
        m.box(of, (2.4, 0.7, 13), (x, 26.6, 6.6), DARK, "metal")
        m.cord(of, [[x, 15, 0.8], [x, 20, 4], [x, 26.2, 11]], 0.9, DARK, "metal")
        for y in (15, 23):
            m.screw("screws" if of == "bracket" else "other screws", (x, y, 1), 1.6, 3, (0, 0, 1))
    m.cyl("wall plug", 1.4, 0.5, (14, 11, 0.2), RED, "plastic", "z", face=[0, 0, 1])


@thing("blind", "(venetian |roller |window )?blinds?|shutter", "#efece3", "floor")
def blind(m, c):
    wall(m, 58, 50)
    m.box("headrail", (46, 3, 4), (0, 46, 2.4), c, "metal", face=[0, 0, 1])
    for i in range(12):
        m.box("slats" if i != 6 else "slat", (44, 0.35, 4), (0, 42 - 3 * i, 2.6), c, "plastic", [28, 0, 0])
    for x in (-15, 15):
        m.cord("ladder strings", [[x, 44, 4.2], [x, 7, 4.2]], 0.3, "#cfcabb", "cloth")
    m.box("bottom rail", (44, 1.4, 4), (0, 6, 2.6), c, "plastic")
    m.cord("pull cord", [[20, 44, 4.8], [20.4, 30, 5], [20, 14, 5]], 0.4, "#cfcabb", "cloth", face=[0, 0, 1])
    m.ball("pull cord", (1.4, 2.4, 1.4), (20, 13, 5), c)
    m.cord("wand", [[-19, 44, 4.8], [-19.4, 22, 5]], 0.7, "#dfe6e8", "clear")
    m.joint("slats", up=[0, 4, 0])


@thing("curtain", "curtains?( rail| rod| pole| hook| ring)?|drapes?|towel rail|towel bar", "#6f8fa6", "floor")
def curtain(m, c):
    wall(m, 58, 54)
    m.cyl("rail", 1.8, 54, (0, 48, 6), WOOD, "wood", "x", face=[0, 0, 1])
    for x in (-27.6, 27.6):
        m.ball("rail", 3.2, (x, 48, 6), WOOD, "wood")
    for x, of in ((22, "bracket"), (-22, "other bracket")):
        m.cyl(of, 4, 0.6, (x, 48, 0.3), STEEL, "metal", "z", face=[0, 0, 1])
        m.cyl(of, 1.2, 6, (x, 48, 3), STEEL, "metal", "z")
        m.screw("screw", (x, 49.3, 0.7), 1.2, 2, (0, 0, 1))
    for k, x0 in enumerate((-20, 4)):
        for i in range(8):
            m.cyl("curtain", (2.6, 2), 40, (x0 + i * 2.2, 26, 6 + (0.8 if i % 2 else -0.4)), c, "cloth")
        for i in range(0, 8, 2):
            m.ring("rings" if k else "hooks", 2.6, 0.3, (x0 + i * 2.2, 47.4, 6), STEEL, "metal", [0, 0, 90])


@thing("sofa", "sofa|couch|settee|armchair|loveseat", "#7d8b84", "floor")
def sofa(m, c):
    dark = "#5f6b65"
    m.box("frame", (56, 9, 26), (0, 8, 0), c, "cloth", round=1.6)
    m.box("back", (56, 22, 7), (0, 22, -11), c, "cloth", [-6, 0, 0], round=3)
    for x in (-25.4, 25.4):
        m.box("arm" if x > 0 else "other arm", (6, 17, 27), (x, 14, 0.4), c, "cloth", round=2.6)
        for z in (-10, 11):
            m.cyl("feet", 2.4, 3.6, (x, 1.8, z), WOOD, "wood", taper=1.3)
    for x, of in ((11.2, "cushion"), (-11.2, "other cushion")):
        m.box(of, (21.6, 6, 21), (x, 15.4, 3.4), c, "cloth", round=2.4)
        m.box("back cushions", (21, 15, 6), (x, 24.6, -6), c, "cloth", [-10, 0, 0], round=2.6)
        m.cord("seam" if x > 0 else "other seam", [[x - 10, 15.4, 13.9], [x, 15.4, 14.1], [x + 10, 15.4, 13.9]], 0.35, dark, "cloth", face=[0, 0, 1])
    m.joint("cushion", up=[0, 7, 0])


@thing("bed", "bed( frame)?|mattress|bunk ?bed|cot|crib", "#b98a5a", "floor")
def bed(m, c):
    m.box("headboard", (46, 26, 2), (0, 17, -27), c, "wood", round=0.8)
    for x in (-22, 22):
        m.box("side rail" if x > 0 else "other side rail", (1.8, 6, 54), (x, 9, 0), c, "wood")
        for z, of in ((26, "leg"), (-26, "other legs")):
            m.box(of if x > 0 else "other legs", (3, 9, 3), (x, 4.5, z), c, "wood", round=0.4)
    m.box("footboard", (46, 9, 2), (0, 9, 27.4), c, "wood", round=0.6)
    for i in range(9):
        m.box("slat" if i == 5 else "slats", (42, 0.9, 3.4), (0, 10.4, -23 + 5.8 * i), "#dcc39c", "wood")
    m.box("mattress", (42, 7, 52), (0, 14.6, 0), WHITE, "cloth", round=2.4)
    m.screw("bolt", (24, 9, 24), 1.8, 3, (1, 0, 0))
    m.joint("mattress", up=[0, 14, 0], open=([-21, 11, 0], [0, 0, 1], 55))


# ---------------------------------------------------------------- clothes: they lie on the table and are seen from above

def garment(m, c, body="body", length=25, width=15, sleeve=21, open_front=False, finish="cloth"):
    """A top laid flat, neck away from the viewer."""
    y, w, n = 0.7, width, length
    m.slab(body, [(-5, -n + 2), (5, -n + 2), (w - 2, -n + 5), (w, -n + 14), (w, n - 6), (w - 1, n - 4), (-w + 1, n - 4), (-w, n - 6), (-w, -n + 14), (-w + 2, -n + 5)], 1.3, (0, y, 0), c, finish, round=0.6, smooth=True)
    for s in (-1, 1):
        m.slab("sleeve" if s > 0 else "other sleeve", [(s * (w - 4), -n + 4.5), (s * (w + 1), -n + 8), (s * (w + 9), -n + 14 + sleeve * 0.65), (s * (w + 3.4), -n + 16 + sleeve * 0.75), (s * (w - 1.6), -n + 16)], 1.1, (0, y + 0.05, 0), c, finish, round=0.5, smooth=True)


def shade(c: str, k: float) -> str:
    v = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(min(255, x * k) if k < 1 else x + (255 - x) * (k - 1)):02x}" for x in v)


def lifted(c: str, least: int) -> str:
    """A colour light enough that the edges and the parts can still be told apart, and no brighter than paint and plastic are ("#0000ff")."""
    v = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    if max(v) > 200 and min(v) < 40:
        v = [round(0.72 * x + 0.28 * (0.3 * v[0] + 0.5 * v[1] + 0.2 * v[2] + 60)) for x in v]
        c = "#" + "".join(f"{min(255, x):02x}" for x in v)
    return c if max(v) >= least else "#" + "".join(f"{x + least - max(v):02x}" for x in v)


def zipper(m, x, z0, z1, y, gap=0.0, w=1.0, teeth=STEEL, at=0.35, tape=None):
    """Two rows of teeth that meet below the slider and part above it (the far side is up)."""
    zs = z1 + (z0 - z1) * at
    for s in (-1, 1):
        if tape:
            m.band("tape", [[x + s * 1.1 * w, y - 0.1, z1], [x + s * 1.1 * w, y - 0.1, zs], [x + s * (1.1 * w + gap * 0.7), y - 0.1, (zs + z0) / 2], [x + s * (1.1 * w + gap), y - 0.1, z0]], 1.7 * w, 0.25, tape, "cloth")
        m.row("teeth", [[x + s * 0.28 * w, y, z1], [x + s * 0.28 * w, y, zs]], (0.42 * w, 0.5 * w, 0.85 * w), teeth, "metal", gap=0.95 * w, piece="tooth", spot=[x, y + 0.2, zs + 3] if s < 0 else None)
        m.row("teeth", [[x + s * 0.28 * w, y, zs], [x + s * (0.5 * w + gap * 0.7), y, (zs + z0) / 2], [x + s * (0.6 * w + gap), y, z0]], (0.42 * w, 0.5 * w, 0.85 * w), teeth, "metal", gap=0.95 * w, piece="tooth")
    m.slab("slider", [(-1.1 * w, -1.5 * w), (1.1 * w, -1.5 * w), (0.75 * w, 1.4 * w), (-0.75 * w, 1.4 * w)], 1.0 * w, (x, y + 0.35 * w, zs), shade(teeth, 0.85), "chrome", round=0.25 * w)
    m.ring("slider", (0.9 * w, 1.1 * w), 0.25 * w, (x, y + 1.0 * w, zs + 0.7 * w), teeth, "chrome")
    m.box("slider", (0.9 * w, 0.25 * w, 3.2 * w), (x, y + 0.95 * w, zs + 2.6 * w), teeth, "chrome", round=0.12 * w)
    m.box("bottom stop", (1.5 * w, 0.7 * w, 0.9 * w), (x, y + 0.05, z1 + 0.5 * w), teeth, "chrome", round=0.15 * w)
    m.joint("slider", up=[0, 0, (z0 - zs) * 0.8], out=[0, 0, (z0 - zs) * 0.8])


@thing("jacket", "jacket|coat|parka|anorak|raincoat|fleece|cardigan|blazer|gilet|windbreaker", "#33566f", "table")
def jacket(m, c):
    d = shade(c, 0.72)
    garment(m, c, sleeve=24, width=15.5, finish="cloth")
    m.slab("lining", [(-1.4, 21), (1.4, 21), (1.4, 4), (4.4, -21), (-4.4, -21), (-1.4, 4)], 0.25, (0, 1.42, 0), shade(c, 1.35), "cloth", round=0.05)
    m.cord("collar", [[-5.4, 1.8, -19.5], [-4.6, 2, -23.4], [0, 2.1, -24.6], [4.6, 2, -23.4], [5.4, 1.8, -19.5]], 2.2, d, "cloth")
    zipper(m, 0, -20, 20, 1.75, gap=3.4, w=1.15, at=0.42)
    for s in (-1, 1):
        m.box("pocket" if s > 0 else "other pocket", (1.1, 0.35, 8), (s * 9.4, 1.45, 8), d, "cloth", [0, s * 14, 0], round=0.15)
    m.band("hem", [[-14.6, 1.0, 20.4], [0, 1.1, 21], [14.6, 1.0, 20.4]], 2, 1, d, "cloth")


@thing("hoodie", "hoodie|hooded \\w+|hood|sweatshirt|tracksuit( top| bottoms)?|drawstring|jogg(ers|ing bottoms)", "#7a8b99", "table")
def hoodie(m, c):
    d = shade(c, 0.78)
    garment(m, c, sleeve=24, width=16)
    m.slab("hood", [(-7.4, -13), (-8.6, -20), (-6, -28), (0, -30), (6, -28), (8.6, -20), (7.4, -13), (0, -10.4)], 2, (0, 1.3, 3), c, "cloth", round=0.9, smooth=True)
    m.slab("hood", [(-4.6, -13), (-5.4, -19), (0, -24.4), (5.4, -19), (4.6, -13), (0, -11)], 0.3, (0, 2.35, 3), d, "cloth", round=0.1, smooth=True)
    for s in (-1, 1):
        m.ring("eyelet" if s > 0 else "other eyelet", 1.6, 0.4, (3.4 * s, 2.3, -7.4), STEEL, "chrome")
    m.cord("drawstring", [[3.4, 2.4, -7.4], [4, 1.9, -3], [3.2, 1.7, 1], [4, 1.7, 5]], 0.8, WHITE, "cloth", spot=[3.6, 2.3, -2])
    m.cyl("drawstring", 0.9, 1.6, (4.1, 1.7, 5.6), STEEL, "metal", "z")
    m.cord("other drawstring", [[-3.4, 2.4, -7.4], [-4, 1.9, -3], [-3.4, 1.7, 2]], 0.8, WHITE, "cloth")
    m.slab("pocket", [(-7, 4), (7, 4), (9.4, 14), (-9.4, 14)], 0.5, (0, 1.4, 0), d, "cloth", round=0.2)
    m.band("hem", [[-15, 1.0, 20.6], [0, 1.1, 21], [15, 1.0, 20.6]], 2.2, 1.2, d, "cloth")
    m.joint("drawstring", out=[0, 0, 9])


@thing("shirt", "(t[- ]?|dress |polo |school )?shirt|blouse|tee|top|uniform|pyjama( top)?", "#dfe7ee", "table")
def shirt(m, c):
    d = shade(c, 0.84)
    garment(m, c, sleeve=12, width=15)
    m.slab("collar", [(-5.6, -22.4), (-1, -17), (0, -18.6), (1, -17), (5.6, -22.4), (3.6, -24.4), (-3.6, -24.4)], 0.8, (0, 1.6, 0.4), c, "cloth", round=0.3)
    m.box("button band", (2.4, 0.3, 37), (0, 1.42, 1.6), d, "cloth", round=0.1)
    for i in range(6):
        for part in ("button",) if i == 2 else ("other buttons",):
            m.cyl(part, 1.7, 0.45, (0, 1.75, -14 + 6.4 * i), WHITE, "plastic")
            m.cyl(part, 1.0, 0.1, (0, 2.0, -14 + 6.4 * i), "#c9ccd0", "plastic")
    m.slab("stain", [(-2.6, -1), (-1, -2.4), (1.6, -1.8), (2.6, 0.6), (0.6, 2.4), (-2, 1.6)], 0.08, (-7, 1.45, 4), "#a8683d", "paint", round=0.02, smooth=True)
    m.slab("pocket", [(-3, -3.4), (3, -3.4), (3, 2.6), (0, 3.8), (-3, 2.6)], 0.3, (7.4, 1.45, -6), d, "cloth", round=0.1)
    m.cord("hem", [[-13.6, 1.2, 20.2], [0, 1.4, 20.6], [13.6, 1.2, 20.2]], 0.4, d, "cloth")
    m.fault("stain")


@thing("jumper", "jumper|sweater|pullover|knitwear|knitted \\w+|woolly", "#8c5a5a", "table")
def jumper(m, c):
    d = shade(c, 0.8)
    garment(m, c, sleeve=24, width=16)
    m.ring("neck", (11, 7), 1.8, (0, 1.6, -21), d, "cloth")
    m.band("hem", [[-15, 1.1, 20.4], [0, 1.2, 21], [15, 1.1, 20.4]], 3, 1.3, d, "cloth")
    for i in range(9):
        m.cord("body", [[-13 + 3.25 * i, 1.45, -12], [-13 + 3.25 * i, 1.5, 4], [-13 + 3.25 * i, 1.45, 18]], 0.5, d, "cloth")
    m.slab("hole", [(-2.2, -0.6), (-0.8, -2), (1.4, -1.6), (2.4, 0.4), (0.8, 1.9), (-1.6, 1.5)], 0.12, (6, 1.72, 5), "#2a1f1f", "paint", round=0.02, smooth=True)
    m.cord("loose thread", [[7.6, 1.9, 5], [9, 2.2, 6.4], [8.4, 1.9, 8.4], [10, 1.8, 10]], 0.35, shade(c, 1.2), "cloth")
    m.fault("hole", "loose thread")


@thing("jeans", "jeans|trousers|pants|chinos|leggings|shorts|dungarees|skirt", "#3d5877", "table")
def jeans(m, c):
    d, light = shade(c, 0.78), "#d9a45a"
    m.slab("body", [(-11.4, -25), (11.4, -25), (13.4, -12), (13, 25), (3, 25), (0.4, -6), (-0.4, -6), (-3, 25), (-13, 25), (-13.4, -12)], 1.4, (0, 0.7, 0), c, "denim", round=0.6)
    m.box("waistband", (23.4, 1.8, 3), (0, 0.95, -24.6), d, "denim", round=0.6)
    m.cyl("button", 2, 0.6, (0, 2.1, -24.6), "#b87333", "brass")
    for x in (-8, 8):
        m.box("belt loops", (1, 0.5, 4), (x, 2.0, -24.6), c, "denim", round=0.15)
        m.cord("pocket" if x > 0 else "other pocket", [[x * 0.75, 1.5, -22.6], [x * 0.95, 1.5, -18.6], [x * 1.45, 1.5, -17.4]], 0.45, light, "cloth")
    m.row("seam", [[0, 1.5, -22.6], [0.6, 1.5, -16], [0, 1.5, -8]], (1.0, 0.16, 0.3), light, "cloth", gap=1.5)
    for s in (-1, 1):
        m.row("seam", [[s * 12.6, 1.45, -20], [s * 12.4, 1.45, 23]], (1.0, 0.16, 0.3), light, "cloth", gap=1.5)
        m.row("hem", [[s * 3.8, 1.5, 23.4], [s * 12, 1.5, 23.4]], (1.0, 0.16, 0.3), light, "cloth", gap=1.5)
    m.slab("hole", [(-2.6, -0.5), (-1, -1.9), (1.4, -1.6), (2.8, 0.2), (1, 1.8), (-1.6, 1.4)], 0.12, (7.6, 1.45, 4), "#e8e4d8", "cloth", round=0.02, smooth=True)
    for i in range(5):
        m.cord("hole", [[5.4 + i, 1.6, 2.8 + 0.2 * i], [5.6 + i, 1.7, 5.2]], 0.16, "#ffffff", "cloth")
    zipper(m, 0.2, -22.4, -10, 1.7, gap=0.5, w=0.7, teeth=BRASS, at=0.5)
    m.joint("hole", flat=True)
    m.fault("hole")


@thing("sock", "socks?|tights|stockings?", "#5f7f6a", "table")
def sock(m, c):
    d = shade(c, 0.75)
    m.slab("body", [(-5, -24), (5, -24), (5.4, 4), (7, 9), (20, 13), (23, 18), (20, 23), (2, 22), (-5, 15)], 1.6, (-6, 0.8, 0), c, "cloth", round=0.7, smooth=True)
    m.box("cuff", (10.6, 2, 5), (-6, 1, -22), d, "cloth", round=0.8)
    m.slab("toe", [(-4, -4.6), (2, -4), (5, 0), (2, 4.6), (-4, 4.4)], 1.9, (12, 0.95, 18), d, "cloth", round=0.8, smooth=True)
    m.slab("heel", [(-4, -4), (2, -4), (4, 0), (0, 4.4), (-4, 2)], 1.9, (-6, 0.95, 16), d, "cloth", round=0.8, smooth=True)
    m.slab("hole", [(-2, -0.6), (-0.6, -2), (1.6, -1.4), (2, 0.8), (0, 2), (-1.6, 1.2)], 0.12, (4, 1.65, 17), "#241f1c", "paint", round=0.02, smooth=True)
    m.fault("hole")


@thing("shoe", "shoes?|trainers?|sneakers?|boots?|heels?|sandals?|footwear|loafers?", "#44505c", "table")
def shoe(m, c):
    sole = [(-15, -4.6), (-12, -5.8), (-4, -5), (5, -6), (13, -5.4), (17.4, -2), (17.4, 2.4), (13, 5.4), (5, 6), (-4, 5), (-12, 5.8), (-15, 4.6)]
    m.slab("sole", sole, 2.8, (0, 1.4, 0), WHITE, "rubber", round=0.8, smooth=True, face=[0, 0, 1], spot=[4, 2.6, 6.2])
    m.ball("upper", (19, 8, 11.4), (7.6, 6.4, 0), c, "leather", form="dome", spot=[10, 9.6, 0])
    m.slab("upper", [(-14, -4.4), (-6, -4.4), (6, -4.8), (10, 0), (6, 4.8), (-6, 4.4), (-14, 4.4)], 8, (0, 6, 0), c, "leather", round=2.8, smooth=True)
    m.slab("upper", [(-13.6, -4), (-4, -3.8), (-1, 0), (-4, 3.8), (-13.6, 4)], 5, (0.4, 10.6, 0), c, "leather", round=2.2, smooth=True)
    m.ball("opening", (10.6, 0.8, 5.4), (-7.6, 13.1, 0), "#15171a", "cloth")
    m.box("heel", (4.4, 7.4, 8.2), (-12.6, 6, 0), shade(c, 0.7), "leather", round=1.8)
    m.ball("toe", (8, 5.4, 10), (13, 5.2, 0), shade(c, 0.7), "leather", form="dome")
    m.box("tongue", (5, 1.1, 5.6), (-1.6, 13.4, 0), shade(c, 1.15), "cloth", [0, 0, 58], round=0.5)
    for i in range(4):
        x, y = 0.4 + 2.5 * i, 11.4 - 1.15 * i
        for s in (-1, 1):
            m.ring("eyelets", 0.9, 0.3, (x, y - 0.3, 2.5 * s), STEEL, "metal", [0, 0, -28])
        m.cord("laces", [[x, y, -2.5], [x + 0.5, y + 0.7, 0], [x, y, 2.5]], 0.62, WHITE, "cloth", spot=[0.6, 12.2, 0] if i == 0 else None)
    for s in (-1, 1):
        m.cord("laces", [[0.4, 12, 0.3 * s], [-1.4, 14, 3.4 * s], [0.6, 13.4, 5 * s], [2, 11.6, 2 * s]], 0.62, WHITE, "cloth")
        m.cord("laces", [[0.4, 12, 0.3 * s], [2.2, 9.6, 4.6 * s], [3, 6, 5.8 * s]], 0.62, WHITE, "cloth")


@thing("bag", "(back|ruck|hand|school|sports|gym|shoulder|tote|messenger|kit)[- ]?(bag|pack|sack)|bag|purse|satchel|pencil case|holdall|duffel", "#5a6b4a", "table")
def bag(m, c):
    d = shade(c, 0.72)
    m.box("body", (28, 32, 14), (0, 16, 0), c, "cloth", round=4.5, face=[0, 0, 1])
    m.box("front pocket", (20, 14, 4.4), (0, 10.4, 8), c, "cloth", round=2, face=[0, 0, 1])
    m.cord("handle", [[-4, 31, -2], [-3.4, 35, -2], [3.4, 35, -2], [4, 31, -2]], 1.5, d, "cloth")
    zp = [[-14.2, 12, 1.5], [-14.4, 24, 1.5], [-10, 31.8, 1.5], [0, 32.4, 1.5], [10, 31.8, 1.5], [14.4, 24, 1.5], [14.2, 12, 1.5]]
    m.band("zip", zp, 2.2, 0.3, d, "cloth", spot=[0, 32.8, 1.5])
    m.row("zip", [[x * 1.01, y + 0.25 * (y > 30), z] for x, y, z in zp], (0.5, 0.6, 1.0), STEEL, "metal", gap=0.9, piece="tooth")
    m.box("slider", (2.6, 1.2, 1.8), (8.4, 32.8, 1.5), STEEL, "chrome", [0, 0, -14], round=0.4)
    m.box("slider", (0.9, 3.4, 0.4), (9.4, 31.6, 2.9), STEEL, "chrome", [0, 0, 8], round=0.15)
    m.band("strap", [[9, 29, -7], [15, 33, -4], [19.4, 22, 2], [18, 8, 2], [12, 3.4, -5]], 3.4, 0.8, d, "cloth", spot=[19, 20, 3])
    m.band("other strap", [[-9, 29, -7], [-15, 33, -4], [-19.4, 22, 2], [-18, 8, 2], [-12, 3.4, -5]], 3.4, 0.8, d, "cloth")
    m.box("buckle", (4.6, 3.4, 1.4), (18.6, 11, 2.6), BLACK, "plastic", [0, 0, -8], round=0.4, face=[0, 0, 1])
    m.row("seam", [[-9, 16.8, 10.3], [9, 16.8, 10.3]], (1, 0.2, 0.3), CREAM, "cloth", gap=1.6, face=[0, 0, 1])
    m.joint("slider", out=[-16, 0.2, 0], up=[-16, 0.2, 0])


@thing("belt", "belt|watch ?strap|dog (lead|collar|leash)|leash|collar", "#6b4326", "table")
def belt(m, c):
    m.band("strap", [[-20, 0.5, 4], [-14, 0.5, -10], [2, 0.5, -14], [18, 0.5, -8], [20, 0.5, 4], [10, 0.5, 11], [0, 0.5, 11]], 3.6, 0.6, c, "leather", spot=[10, 0.9, 11])
    m.cord("buckle", [[-24, 0.9, 5], [-24, 0.9, 11], [-18, 0.9, 11.6], [-17, 0.9, 5.4]], 0.9, BRASS, "brass", closed=True, spot=[-20.6, 1.4, 11.2])
    m.cord("buckle pin", [[-20.4, 1.2, 4.6], [-20.8, 1.6, 8], [-21, 1.4, 11.8]], 0.7, BRASS, "brass")
    for i in range(5):
        m.cyl("hole" if i == 2 else "other holes", 0.8, 0.06, (14 - 2.8 * i, 0.86, 9.6 + 0.25 * i), "#1a0f08", "paint")


@thing("suitcase", "suitcase|luggage|carry-?on|trolley( bag| case)?|trunk", "#35506b", "floor")
def suitcase(m, c):
    d = shade(c, 0.7)
    m.box("body", (32, 44, 15), (0, 26, 0), c, "plastic", round=3.6, face=[0, 0, 1])
    for i in range(5):
        m.box("body", (1.4, 36, 0.8), (-11 + 5.5 * i, 26, 7.6), d, "plastic", round=0.35)
    m.band("zip", [[-16.1, 6, 0], [-16.1, 46, 0], [-12, 48.2, 0], [12, 48.2, 0], [16.1, 46, 0], [16.1, 6, 0]], 1.6, 0.3, BLACK, "cloth", spot=[0, 48.4, 0])
    m.box("slider", (1.4, 1, 3), (13, 48.6, 0), STEEL, "chrome", round=0.3)
    for x in (-7, 7):
        m.cyl("telescopic handle", 1.1, 10, (x, 52, -5.6), STEEL, "chrome")
    m.box("telescopic handle", (17, 2.4, 2.6), (0, 57.6, -5.6), BLACK, "plastic", round=1)
    m.cord("handle", [[-5, 48, 1.6], [-4, 50, 1.6], [4, 50, 1.6], [5, 48, 1.6]], 1.6, BLACK, "rubber")
    for x, z, of in ((12.4, 5, "wheel"), (-12.4, 5, "other wheels"), (12.4, -5, "other wheels"), (-12.4, -5, "other wheels")):
        m.box("housing" if of == "wheel" else of, (4.6, 2.4, 4.6), (x, 4, z), BLACK, "plastic", round=0.8)
        wheel(m, of, 4.2, 2, (x, 2.1, z), "x", "#5b6067")
    m.screw("wheel screw", (15, 2.1, 5), 1.3, 2.4, (1, 0, 0))
    m.joint("telescopic handle", shut=[0, -9, 0])
    m.joint("slider", out=[-20, 0, 0])


@thing("umbrella", "umbrellas?|parasol", "#2f5d8a", "table")
def umbrella(m, c):
    """Open and upside down, so that the ribs can be reached."""
    r, n = 27, 8
    m.add("canopy", "dome", c, "cloth", size=[2 * r, 13, 2 * r], at=[0, 7, 0], turn=[180, 0, 0], spot=[-12, 3, 8])
    for i in range(n):
        a = math.radians(360 / n * i + 22.5)
        co, si = math.cos(a), math.sin(a)
        path = [[1.4 * co, 1.6, 1.4 * si], [0.5 * r * co, 3.4, 0.5 * r * si], [0.82 * r * co, 8, 0.82 * r * si], [r * co, 13.2, r * si]]
        of = "rib" if i == 1 else "other ribs"
        m.cord(of, path, 0.7, STEEL, "chrome", spot=[0.6 * r * co, 4.6, 0.6 * r * si] if i == 1 else None)
        m.cord("stretchers" if i != 1 else "stretcher", [[1.4 * co, 15, 1.4 * si], [0.5 * r * co, 3.8, 0.5 * r * si]], 0.6, STEEL, "chrome")
    m.cyl("shaft", 1.3, 40, (0, 21, 0), STEEL, "chrome")
    m.cyl("runner", 3, 3.4, (0, 15, 0), BLACK, "plastic")
    m.cord("handle", [[0, 40, 0], [0, 49, 0], [2.6, 53, 0], [6, 50, 0]], 2.6, WOOD, "wood")
    m.joint("runner", up=[0, 8, 0], out=[0, 8, 0])


@thing("glasses", "(sun|reading |eye)?glasses|spectacles|specs|goggles", "#33302e", "table")
def glasses(m, c):
    """Twice life size, the arms towards the viewer."""
    for s in (-1, 1):
        rim = [[s * 8.4 + 5.6 * math.cos(math.radians(a)), 7 + 5 * math.sin(math.radians(a)), -8] for a in range(0, 360, 30)]
        m.cord("frame", rim, 0.9, c, "plastic", closed=True, face=[0, 0, 1])
        m.cyl("lens" if s > 0 else "other lens", (10.6, 9.4), 0.35, (s * 8.4, 7, -8), "#d8ecf2", "clear", "z", face=[0, 0, 1])
        m.ball("nose pad" if s > 0 else "other nose pad", (0.8, 2, 1), (s * 2.6, 6, -7.2), "#e8e3dc", "clear")
        m.box("hinge" if s > 0 else "other hinge", (1.4, 1.5, 2), (s * 14.4, 9, -7.6), STEEL, "chrome", round=0.25)
        m.cord("arm" if s > 0 else "other arm", [[s * 14.6, 9, -6.6], [s * 15, 9, 4], [s * 14.6, 8.6, 14], [s * 14, 5, 19]], 1.1, c, "plastic", spot=[14.9, 9.4, 4] if s > 0 else None)
        m.screw("screw" if s > 0 else "other screw", (s * 14.4, 10.2, -7.6), 1.1, 2)
    m.cord("frame", [[-3, 8.4, -8], [0, 9.3, -7.8], [3, 8.4, -8]], 0.9, c, "plastic")
    m.joint("arm", shut=([14.4, 9, -7.6], [0, 1, 0], -82))


# ---------------------------------------------------------------- electronics

@thing("laptop", "laptop|notebook computer|macbook|chromebook|(laptop|computer) (fan|screen|battery|keyboard)", "#aab0b7", "table")
def laptop(m, c):
    c = lifted(c, 0x66)
    d = shade(c, 0.82)
    m.box("base", (38, 0.7, 26), (0, 2.1, 0), c, "metal", round=0.3)
    for x, z, w, dd in ((-18.7, 0, 0.6, 26), (18.7, 0, 0.6, 26), (0, -12.7, 38, 0.6), (0, 12.7, 38, 0.6)):
        m.box("base", (w, 1.6, dd), (x, 1.2, z), c, "metal")
    for r in range(5):
        m.row("keyboard", [[-16.4 + 0.5 * r, 2.62, -8 + 2.6 * r], [16.4, 2.62, -8 + 2.6 * r]], (2.1, 0.4, 2.1), BLACK, "plastic", gap=2.5)
    m.box("key", (2.2, 0.5, 2.2), (2.4, 2.8, -2.8), "#30343a", "plastic", round=0.2)
    m.box("trackpad", (10, 0.1, 6), (0, 2.5, 8.6), d, "metal", round=0.05)
    m.box("screen", (38, 25, 0.9), (0, 15.2, -13.6), c, "metal", [-8, 0, 0], round=0.4, face=[0, 0.14, 1], spot=[0, 14, -12.6])
    m.box("screen", (36, 22.4, 0.1), (0, 15.4, -13.08), "#2d5d86", "screen", [-8, 0, 0])
    for x in (-12, 12):
        m.cyl("hinge", 1.3, 6, (x, 2.6, -13), DARK, "metal", "x")
    m.box("bottom cover", (37.6, 0.4, 25.6), (0, 0.2, 0), d, "metal", round=0.18, face=[0, -1, 0])
    for x in (-17, 17):
        for z in (-11, 11):
            m.screw("cover screws", (x, -0.05, z), 1.1, 1.1, (0, -1, 0))
    m.cyl("fan", 7.4, 1, (-10, 1.1, -7.6), BLACK, "plastic", face=[0, -1, 0])
    for i in range(9):
        m.box("fan", (3, 0.15, 0.7), (-10 + 2 * math.cos(math.radians(40 * i)), 0.55, -7.6 + 2 * math.sin(math.radians(40 * i))), "#565c64", "plastic", [0, -40 * i, 24])
    m.box("battery", (30, 0.9, 8), (0, 1.1, 6), "#2c3036", "plastic", round=0.2, face=[0, -1, 0])
    m.box("memory", (9, 0.4, 3.4), (6, 0.9, -5), "#1d6b45", "plastic", face=[0, -1, 0])
    m.box("charging port", (0.3, 0.8, 2), (-19.05, 1.3, -8), BLACK, "metal", face=[-1, 0, 0])
    m.joint("screen", shut=([0, 3.5, -11.85], [1, 0, 0], 98))
    m.joint("bottom cover", flat=False)


@thing("phone", "(smart|mobile |cell)?-?phones?( screen| case| battery)?|iphone|android|tablet|ipad|e-?reader|kindle", "#30353c", "table")
def phone(m, c):
    """Lying on its back, twice life size."""
    m.box("body", (17, 1.5, 34), (0, 1.15, 0), c, "metal", round=0.7)
    m.box("screen", (16, 0.35, 32.6), (0, 2.0, 0), "#24506f", "screen", round=0.16)
    m.box("speaker", (4, 0.08, 0.5), (0, 2.2, -15.4), "#0b0d10", "plastic")
    m.box("charging port", (3, 0.7, 0.3), (0, 1.2, 17), BLACK, "metal", round=0.12, face=[0, 0, 1])
    m.box("sim tray", (0.3, 0.6, 4), (8.6, 1.2, -6), STEEL, "metal", face=[1, 0, 0])
    m.box("side button", (0.4, 0.6, 5), (8.6, 1.3, -1), STEEL, "metal", face=[1, 0, 0])
    m.box("back cover", (16.8, 0.4, 33.8), (0, 0.2, 0), c, "glass", round=0.18, face=[0, -1, 0])
    m.box("battery", (8, 0.3, 18), (-2, 0.35, 3), "#14171b", "plastic", face=[0, -1, 0])
    m.cyl("camera", 3, 0.5, (5.6, -0.05, -13.6), BLACK, "glass", face=[0, -1, 0])
    m.cord("crack", [[-6, 2.2, -14], [-3, 2.2, -9], [-4.4, 2.2, -5], [0, 2.2, -1], [-1, 2.2, 4]], 0.14, WHITE, "paint")
    m.joint("sim tray", out=[4, 0, 0])
    m.joint("back cover", flat=False)
    m.fault("crack")


@thing("keyboard", "(computer |mechanical |piano )?keyboard|keycaps?", "#3a3f46", "table")
def keyboard(m, c):
    m.box("body", (46, 1.6, 16), (0, 0.8, 0), c, "plastic", round=0.7)
    for r in range(5):
        m.row("keys", [[-21.4, 2.1, -5.6 + 2.8 * r], [21.4, 2.1, -5.6 + 2.8 * r]], (2.3, 1.2, 2.3), "#e6e6e2", "plastic", gap=2.75)
    m.box("switch", (1.4, 1.6, 1.4), (1.4, 2.0, 0), RED, "plastic")
    m.box("key", (2.5, 1.4, 2.5), (1.4, 2.4, 0), "#f4c04a", "plastic", round=0.35)
    m.cord("cable", [[0, 1, -8], [0, 0.6, -12], [8, 0.4, -15], [20, 0.4, -16]], 0.8, BLACK, "rubber")
    m.box("crumbs", (0.8, 0.5, 0.7), (4.2, 1.8, 1.4), "#c99a5b", "food")
    m.box("crumbs", (0.6, 0.4, 0.6), (-1.4, 1.8, 1.5), "#c99a5b", "food")
    m.fault("crumbs")


@thing("remote", r"((tv|remote|ac|a c|air ?-?con(ditioner|ditioning)?|fan|universal) )?(remote|remote control(ler)?)s?|clicker", "#26292e", "table")
def remote(m, c):
    m.box("body", (11, 2.6, 36), (0, 1.7, 0), c, "plastic", round=1.2)
    m.cyl("button", 2, 0.6, (0, 3.2, -14), RED, "rubber")
    for r in range(5):
        for x in (-3, 0, 3):
            m.cyl("other buttons", 2, 0.6, (x, 3.2, -9 + 3.6 * r), "#d9dcdf", "rubber")
    m.box("battery cover", (8.4, 0.4, 15), (0, 0.35, 7), shade(c, 1.25), "plastic", round=0.15, face=[0, -1, 0])
    for x, of in ((-1.7, "battery"), (1.7, "other battery")):
        m.cyl(of, 2.6, 12, (x, 1.5, 7), "#d08a2a", "metal", "z", face=[0, -1, 0])
        m.cyl(of, 1, 0.8, (x, 1.5, 0.8 if x < 0 else 13.2), STEEL, "metal", "z")
    m.box("contacts", (6, 1.8, 0.3), (0, 1.5, 14.4), STEEL, "chrome", face=[0, -1, 0])
    m.joint("battery cover", out=[0, 0, 12], flat=False)


@thing("mouse", "(computer |wireless )?mouse", "#30343a", "table")
def mouse(m, c):
    m.ball("body", (17, 9, 27), (0, 4.6, 0), c, "plastic", form="dome")
    m.ball("button", (7.6, 8.8, 12), (-3.9, 4.8, -7), shade(c, 1.5), "plastic", form="dome", spot=[-3.9, 9.2, -7])
    m.ball("other button", (7.6, 8.8, 12), (3.9, 4.8, -7), shade(c, 1.5), "plastic", form="dome", spot=[3.9, 9.2, -7])
    m.cyl("body", (16.4, 26), 0.5, (0, 0.5, 0), shade(c, 0.8), "plastic")
    m.cyl("sensor", 2.4, 0.2, (0, 0.2, -4.4), RED, "screen", face=[0, -1, 0])
    for z in (-11, 11.4):
        m.box("feet", (7, 0.2, 1.2), (0, 0.2, z), "#aeb6bb", "plastic", face=[0, -1, 0])
    m.cyl("wheel", 3.6, 1.4, (0, 8, -7), "#7d848c", "rubber", "x")
    m.cord("cable", [[0, 3, -13], [0, 1, -17], [6, 0.5, -21], [18, 0.5, -22]], 0.9, BLACK, "rubber")
    m.box("battery cover", (8, 0.4, 11), (0, 0.2, 4), DARK, "plastic", face=[0, -1, 0])


@thing("headphones", "headphones?|earphones?|headset|earbuds?|ear ?(pads?|cushions?)", "#2c2f34", "table")
def headphones(m, c):
    m.cord("headband", [[-13, 14, 0], [-13, 25, 0], [-7, 33, 0], [0, 35, 0], [7, 33, 0], [13, 25, 0], [13, 14, 0]], 2.2, c, "plastic")
    m.cord("headband", [[-7, 32, 0], [0, 33.8, 0], [7, 32, 0]], 3, shade(c, 1.2), "leather")
    for s in (-1, 1):
        m.cyl("cup" if s > 0 else "other cup", 14, 4, (s * 13, 8, 0), c, "plastic", "x", face=[s, 0, 0])
        m.cyl("cup" if s > 0 else "other cup", 9, 0.4, (s * 15.2, 8, 0), STEEL, "metal", "x")
        m.ring("cushion" if s > 0 else "other cushion", 14, 4, (s * 9.6, 8, 0), "#1b1c1f", "leather", [0, 0, 90], face=[-s, 0, 0])
    m.cord("cable", [[13, 1.4, 0], [12, 0.6, 5], [0, 0.5, 9], [-10, 0.5, 11], [-20, 0.5, 9]], 0.8, BLACK, "rubber", spot=[0, 0.9, 9])
    m.cyl("plug", 1.4, 3.4, (-22, 0.7, 8.6), STEEL, "chrome", "x")


@thing("cable", "(usb |charging |charger |phone |headphone |power )?(cable|charger|lead|wire|cord)|plug", "#e9e9e6", "table")
def cable(m, c):
    m.box("plug", (6, 6, 5), (-20, 3, -6), c, "plastic", round=1.2)
    for z in (-7.2, -4.8):
        m.box("plug", (3, 0.6, 1), (-24, 3.6, z), BRASS, "brass")
    m.cord("cable", [[-17, 2, -6], [-9, 0.6, -7], [0, 0.6, 2], [10, 0.6, 7], [16, 0.6, 2], [19, 0.6, 0]], 1.1, c, "rubber", spot=[0, 1.1, 2])
    m.cyl("strain relief", 1.9, 4, (18, 0.95, 0.6), shade(c, 0.85), "rubber", [0, 25, 90])
    m.box("connector", (5, 1.8, 3), (22, 0.95, -0.6), c, "plastic", [0, 15, 0], round=0.5)
    m.box("connector", (3, 0.9, 2), (25.6, 0.95, -1.5), STEEL, "chrome", [0, 15, 0], round=0.3)
    for i in range(3):
        m.cord("frayed part", [[12 + 0.5 * i, 0.9, 6.6], [13 + 0.3 * i, 1.7, 6.8 - 0.5 * i], [14.2, 0.9, 5]], 0.22, ("#c0392b", "#d99a2b", "#c98a5a")[i], "metal")
    m.fault("frayed part")


@thing("ceiling_fan", "ceiling fan", "#8a5a34", "floor")
def ceiling_fan(m, c):
    m.box("wall", (84, 68, 1.6), (0, 34, -34.8), "#dfe4e2", "paint")
    m.box("ceiling", (34, 1.6, 47), (0, 67.2, -10.6), "#f4f4f1", "paint", face=[0, -1, 0])
    m.cyl("ceiling plate", 13, 4, (0, 64.4, 0), STEEL, "metal", taper=1.3)
    m.cyl("rod", 2.4, 14, (0, 56, 0), STEEL, "metal")
    m.cyl("motor", 17, 7, (0, 46, 0), STEEL, "metal", taper=0.8)
    for i in range(5):
        a = math.radians(72 * i - 60)
        x, z = math.cos(a), -math.sin(a)
        m.box("blade brackets", (8, 0.7, 3), (10.4 * x, 43.4, 10.4 * z), STEEL, "metal", [0, 72 * i - 60, 0], round=0.3, spot=[5.2, 44, 9])
        m.box("blades", (27, 0.8, 8.4), (25 * x, 44, 25 * z), c, "wood", [0, 72 * i - 60, 0], round=0.4, spot=[17.4, 44.6, 30.2])
        for r in (12, 14):
            m.screw("blade screws", (r * x, 44.6, r * z), 1.5, 1.6)
    m.add("light", "dome", "#fbf6e6", "glass", size=[13, 6, 13], at=[0, 40.4, 0], turn=[180, 0, 0], face=[0, 0, 1])
    m.cord("pull chain", [[7, 42.6, 4.4], [7.4, 36, 4.6], [7.4, 28, 4.6]], 0.5, STEEL, "chrome", spot=[7.4, 29, 4.9])
    m.ball("pull chain", 1.8, (7.4, 27.2, 4.6), c, "wood")
    m.joint("blades", turned=40)
    m.joint("pull chain", down=[0, -3, 0])
    m.joint("ceiling plate", down=[0, -9, 0])


@thing("fan", "(desk |standing |electric |pedestal )?fan", "#e8eaea", "table")
def fan(m, c):
    m.cyl("base", 18, 2, (0, 1, 0), c, "plastic", taper=0.86)
    m.cyl("base", 2.4, 12, (0, 7, 0), c, "plastic")
    m.cyl("motor", 9, 9, (0, 24, -5), c, "plastic", "z")
    for a in range(0, 180, 45):
        m.box("blades", (22, 5, 0.6), (0, 24, 1.6), "#8fb2c6", "plastic", [18, 0, a], round=0.25, face=[0, 0, 1])
    m.cyl("hub", 4, 2.6, (0, 24, 2.4), STEEL, "plastic", "z", face=[0, 0, 1])
    for k, (z, of) in enumerate(((4.6, "grille"), (-1.4, "back grille"))):
        for d in (29, 20, 11):
            m.ring(of, d, 0.5, (0, 24, z), STEEL, "chrome", [90, 0, 0], face=[0, 0, 1], spot=[0, 24, z + 0.4])
        for a in range(0, 180, 30):
            ca, sa = 14.4 * math.cos(math.radians(a)), 14.4 * math.sin(math.radians(a))
            m.cord(of, [[-ca, 24 - sa, z], [ca, 24 + sa, z]], 0.35, STEEL, "chrome")
    m.cyl("button", 1.8, 0.8, (0, 2.4, 6), RED, "plastic")


@thing("printer", "printer|scanner|photocopier|ink ?cartridge", "#d9dcdd", "table")
def printer(m, c):
    d = shade(c, 0.6)
    m.box("body", (44, 13, 28), (0, 7.5, 0), c, "plastic", round=1.6)
    m.box("body", (32, 4.4, 1), (0, 5, 13.8), d, "plastic", face=[0, 0, 1])
    m.box("lid", (43, 2.4, 25), (0, 15.4, -1), shade(c, 0.9), "plastic", round=0.8)
    m.box("inside", (34, 0.4, 17), (0, 14.1, 0), d, "plastic")
    for x, col, of in ((-5.4, BLACK, "cartridge"), (0, "#2a8fc0", "other cartridges"), (5.4, "#c0398b", "other cartridges")):
        m.box(of, (4.6, 2.4, 7), (x, 14.6, 1), col, "plastic", round=0.4)
    m.box("paper tray", (30, 1, 14), (0, 3.2, 15), d, "plastic", round=0.3)
    m.box("paper", (24, 0.4, 13), (0, 4, 16), WHITE, "paper")
    m.box("jammed paper", (22, 0.2, 6), (0, 6.4, 15.6), WHITE, "paper", [24, 0, 4])
    m.box("screen", (7, 0.4, 3.4), (15, 14.3, 12), "#24506f", "screen", [20, 0, 0])
    m.joint("lid", open=([0, 14.4, -13], [1, 0, 0], -62))
    m.joint("paper tray", out=[0, 0, 9])
    m.joint("jammed paper", out=[0, 1, 9])
    m.fault("jammed paper")


@thing("controller", "(game |gaming |xbox |playstation )?(controller|gamepad|joystick)", "#e6e7ea", "table")
def controller(m, c):
    m.slab("body", [(-15, -9), (-6, -10.4), (6, -10.4), (15, -9), (19, 0), (20.4, 12), (15.4, 15.6), (9, 7), (-9, 7), (-15.4, 15.6), (-20.4, 12), (-19, 0)], 6.4, (0, 3.6, 0), c, "plastic", round=2.6, smooth=True)
    for x, z, of in ((-11, -3, "stick"), (6.4, 3.4, "other stick")):
        m.cyl(of, 2.6, 3, (x, 7.8, z), DARK, "plastic")
        m.cyl(of, 5.4, 1.4, (x, 9.8, z), BLACK, "rubber", spot=[x, 10.5, z])
    for x, z, col in ((12, -6, "#d9b13a"), (12, 0, "#4aa564"), (9, -3, "#3a7dc0"), (15, -3, "#c0392b")):
        m.cyl("buttons", 2.4, 1, (x, 7.1, z), col, "plastic")
    m.box("d-pad", (6, 1, 2), (-6.4, 7, 3.4), DARK, "plastic", round=0.3)
    m.box("d-pad", (2, 1, 6), (-6.4, 7, 3.4), DARK, "plastic", round=0.3)
    m.box("battery cover", (13, 0.5, 9), (0, 0.4, -2), shade(c, 0.85), "plastic", round=0.2, face=[0, -1, 0])


@thing("watch", "(wrist)?watch", "#8d949c", "table")
def watch(m, c):
    """Three times life size, face up."""
    m.cyl("case", 19, 4, (0, 2.6, 0), c, "chrome")
    m.cyl("face", 16, 0.3, (0, 4.7, 0), "#f7f5ee", "paint")
    m.cyl("glass", 17, 0.4, (0, 5.1, 0), "#e6f1f4", "clear")
    for a in range(0, 360, 30):
        m.box("face", (0.5, 0.2, 1.8), (6.6 * math.sin(math.radians(a)), 4.9, 6.6 * math.cos(math.radians(a))), DARK, "paint", [0, a, 0])
    m.box("hands", (0.6, 0.2, 5), (0, 5.0, -2.2), BLACK, "metal")
    m.box("hands", (4, 0.2, 0.7), (1.8, 5.0, 0), BLACK, "metal")
    m.cyl("crown", 2.4, 2, (10.4, 2.8, 0), c, "chrome", "x", face=[1, 0, 0])
    for s, of in ((-1, "strap"), (1, "other strap")):
        m.band(of, [[0, 2.4, s * 9.6], [0, 1.6, s * 16], [0, 0.6, s * 26]], 9, 0.9, "#5a3a22", "leather", spot=[0, 1.6, s * 17])
        m.cyl("pin" if s < 0 else "other pin", 0.9, 11, (0, 2.4, s * 10.2), STEEL, "metal", "x")
    m.cyl("back cover", 16.4, 0.6, (0, 0.4, 0), shade(c, 1.2), "metal", face=[0, -1, 0])
    m.cyl("battery", 7, 1, (2, 1.4, 1), "#d7dadd", "chrome", face=[0, -1, 0])
    m.joint("back cover", flat=False)


@thing("clock", "(wall |alarm )?clock", "#c0392b", "table")
def clock(m, c):
    """Lying on its back."""
    m.cyl("case", 36, 4, (0, 2.6, 0), c, "plastic")
    m.cyl("face", 32, 0.3, (0, 4.75, 0), "#f7f5ee", "paint")
    for a in range(0, 360, 30):
        m.box("face", (0.8, 0.2, 3), (13.6 * math.sin(math.radians(a)), 5, 13.6 * math.cos(math.radians(a))), DARK, "paint", [0, a, 0])
    m.box("hands", (0.9, 0.3, 12), (0, 5.4, -5), BLACK, "metal")
    m.box("hands", (8, 0.3, 1.2), (3.4, 5.4, 0), BLACK, "metal")
    m.box("mechanism", (11, 1.6, 11), (0, 0.8, 0), BLACK, "plastic", round=0.4, face=[0, -1, 0])
    m.cyl("battery", 2.6, 9, (0, 0.4, 7.6), "#d08a2a", "metal", "x", face=[0, -1, 0])


@thing("torch", "torch|flash ?light|headlamp|lantern", "#2b2f35", "table")
def torch(m, c):
    m.cyl("body", 7, 24, (0, 3.6, 0), c, "metal", "x", face=[0, 1, 0])
    m.cyl("head", 11, 8, (15, 5.6, 0), c, "metal", [0, 0, -90], taper=1.25)
    m.cyl("lens", 11, 0.6, (19.2, 5.6, 0), "#eaf3f6", "clear", "x", face=[1, 0, 0])
    m.cyl("end cap", 7.4, 3, (-13.4, 3.6, 0), DARK, "metal", "x", face=[-1, 0, 0])
    m.box("switch", (4, 1.2, 2.4), (3, 7.4, 0), RED, "rubber", round=0.5)
    m.cyl("battery", 4.6, 11, (-5, 3.6, 0), "#d08a2a", "metal", "x", face=[-1, 0, 0])
    m.joint("battery", out=[-14, 0, 0])
    m.joint("end cap", out=[-7, 0, 0])


@thing("smoke_alarm", "(smoke|fire|carbon monoxide|co) (alarm|detector)", "#f0f0ec", "table")
def smoke_alarm(m, c):
    m.cyl("base", 28, 1.6, (0, 0.8, 0), shade(c, 0.88), "plastic")
    m.cyl("circuit board", 20, 0.4, (0, 1.9, 0), "#1d6b45", "plastic")
    m.box("battery", (9, 3, 5), (-4, 3.4, 3), "#2b2f35", "metal", round=0.4)
    m.box("battery", (9, 3.04, 1.6), (-4, 3.4, 3), "#d9a33a", "metal")
    m.cyl("cover", 27, 5, (0, 5, 0), c, "plastic", taper=0.8, spot=[8, 7.5, 3])
    for a in range(0, 360, 30):
        m.box("cover", (3.4, 0.6, 1), (10.4 * math.cos(math.radians(a)), 6.6, 10.4 * math.sin(math.radians(a))), DARK, "plastic", [0, -a, -36])
    m.cyl("test button", 5, 0.8, (0, 7.8, 0), "#d9dcdf", "plastic")


# ---------------------------------------------------------------- bathroom and plumbing

@thing("shower", "shower( head| hose| ?rose| arm)?|shower ?head", "#cfd4d8", "floor")
def shower(m, c):
    wall(m, 50, 56, "#cfe0e4")
    m.cyl("wall plate", 6, 0.8, (0, 48, 0.4), c, "chrome", "z", face=[0, 0, 1])
    m.cord("arm", [[0, 48, 0.6], [0, 48.6, 6], [0, 47, 11], [0, 43.4, 13]], 2, c, "chrome", spot=[0, 49, 6])
    way, up = (0, -0.34, 0.94), (0, 0.94, 0.34)                       # the head looks at the viewer, a little down

    def on(k, x=0.0, y=0.0):
        return [x, round(42.8 + k * way[1] + y * up[1], 3), round(12.8 + k * way[2] + y * up[2], 3)]
    lean = [-70, 0, 0]
    m.cyl("nut", 4, 3, on(1.2), shade(c, 0.85), "chrome", lean, form="hex", spot=on(1.2, 0, 2.2), face=list(up))
    m.cyl("washer", 3, 0.6, on(3), RUBBER, "rubber", lean)
    m.cyl("shower head", 19, 5, on(5), c, "chrome", lean, taper=0.24, face=list(way), spot=on(8.6, 3, 5))
    m.cyl("shower head", 19, 1.6, on(8), c, "chrome", lean)
    m.cyl("shower head", 16.4, 0.3, on(8.9), "#dfe4e6", "plastic", lean)
    for r, n in ((2.4, 5), (5, 10), (7.2, 14)):
        ring = [on(9.3, r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]
        m.row("nozzles", ring, (0.9, 0.8, 0.9), "#5c6a74", "rubber", closed=True, gap=2 * math.pi * r / n, piece="round", face=list(way), spot=on(9.6))
    for x, y in ((-4, 3), (3, -4), (5, 2.4)):
        m.ball("limescale", (2.6, 0.9, 2), on(9.4, x, y), "#f7f3e6", "foam", turn=lean, face=list(way))
    m.fault("limescale")
    m.joint("shower head", flat=False)


@thing("toilet", "toilet( seat| lid| cistern| handle| flush| tank)?|cistern|loo", "#f6f6f3", "floor")
def toilet(m, c):
    m.box("cistern", (30, 24, 13), (0, 38, -12), c, "plastic", round=2, face=[0, 0, 1])
    m.box("cistern lid", (32, 2.4, 15), (0, 51.2, -12), c, "plastic", round=1)
    m.box("handle", (6, 1.6, 1.4), (-9, 46, -4.8), STEEL, "chrome", round=0.6, face=[0, 0, 1])
    m.cyl("base", (17, 22), 18, (0, 9, 0), c, "plastic", taper=1.1)
    m.ball("bowl", (28, 14, 34), (0, 20, 6), c, "plastic")
    m.ring("bowl", (29, 35), 4, (0, 25, 6), c, "plastic")
    m.cyl("water", (17, 21), 0.3, (0, 24.4, 6), "#b9dbe6", "glass")
    m.ring("seat", (29.4, 35), 2.2, (0, 27.8, 6), WHITE, "plastic", spot=[0, 29, 20])
    m.cyl("lid", (28.6, 34), 1.2, (0, 29.8, 6), WHITE, "plastic")
    for x in (-5, 5):
        m.cyl("seat hinge" if x > 0 else "other seat hinge", 2, 4, (x, 28.6, -10.4), STEEL, "chrome", "x")
        m.screw("seat bolts", (x, 29.8, -10.4), 1.6, 3)
    m.joint("lid", open=([0, 29.4, -10], [1, 0, 0], -98))
    m.joint("seat", open=([0, 27.6, -10], [1, 0, 0], -94), up=[0, 5, 0])
    m.joint("handle", turned=-30)


@thing("trap", "(sink |waste |drain ?|u-?|p-?|s-?)?(trap|u-?bend|waste pipe|drain pipe|drainpipe)|pipe|plumbing", "#eceeec", "floor")
def trap(m, c):
    """The pipe under a sink."""
    m.box("sink", (50, 3, 26), (0, 53, 0), STEEL, "metal", round=1)
    m.box("sink", (34, 9, 20), (0, 48, 0), STEEL, "metal", round=3)
    m.cyl("tail pipe", 5, 12, (0, 38, 0), c, "plastic")
    m.cord("trap", [[0, 31, 0], [0, 22, 0], [0, 16, 0], [1.6, 12.2, 0], [5.5, 10.6, 0], [9.4, 12.2, 0], [11, 16, 0], [11, 27, 0]], 5, c, "plastic", spot=[5, 12, 2.6], face=[0, 0, 1])
    for x, y, of in ((0, 32, "nut"), (11, 27.4, "other nut")):
        m.cyl(of, 8.4, 3.8, (x, y, 0), WHITE, "plastic", form="cylinder", face=[0, 0, 1], spot=[x, y, 4.3])
        for a in range(0, 360, 45):
            m.box(of, (1, 3.6, 1), (x + 4.2 * math.cos(math.radians(a)), y, 4.2 * math.sin(math.radians(a))), WHITE, "plastic", [0, -a, 0], round=0.3)
    m.ring("washer", 6.4, 1, (0, 29.8, 0), RUBBER, "rubber", face=[0, 0, 1])
    m.cord("wall pipe", [[11, 29, 0], [11, 34, 0], [15, 36, -2], [22, 36, -6], [25, 36, -14]], 4.6, c, "plastic")
    m.cyl("cleaning plug", 4, 1.8, (5, 8.4, 0), WHITE, "plastic", face=[0, 0, 1], spot=[5, 8.4, 2.1])
    m.joint("trap", out=[0, -11, 3], flat=False)


@thing("drain", "((shower|bath|sink|floor|kitchen|bathroom) )?(drain|plug ?hole|waste)( cover| grate)?|bath ?tub|bath", "#f2f3f1", "table")
def drain(m, c):
    m.slab("tray", [(-26, -17), (26, -17), (26, 17), (-26, 17)], 3, (0, 1.5, 0), c, "plastic", round=0.8, hole=[[round(6 * math.cos(math.radians(a)), 2), round(6 * math.sin(math.radians(a)), 2)] for a in range(0, 360, 15)])
    m.add("drain", "tube", STEEL, "chrome", size=[12.6, 3, 12.6], at=[0, 1.6, 0], thick=0.8, spot=[0, 2.6, 0])
    m.cyl("drain", 11.6, 0.2, (0, 0.2, 0), "#101214", "paint")
    m.cyl("cover", 12, 0.5, (0, 3.3, 0), STEEL, "chrome")
    for r in (2.2, 4.2):
        m.row("cover", [[x, 3.6, z] for x, _, z in arc(12, r)], (1.2, 0.12, 1.2), "#14171a", "paint", closed=True, gap=2 * math.pi * r / (5 if r < 3 else 9), piece="round")
    m.screw("screw", (0, 3.9, 0), 1.4, 2.6)
    for i in range(5):
        m.cord("hair", [[-3 + i, 1.6, 2], [-1 + 0.5 * i, 2.5, -1 + i * 0.6], [2, 1.8, 1 - i * 0.7], [0.5 + 0.4 * i, 2.6, 3 - i]], 0.35, "#3a281a", "cloth")
    m.fault("hair")


@thing("mixer_tap", "(mixer |kitchen |bathroom |basin |sink )?(tap|faucet)( aerator)?|aerator|spout", "#cfd4d8", "table")
def mixer_tap(m, c):
    m.box("sink", (50, 2, 30), (0, 1, 0), "#eef0ee", "plastic", round=0.7)
    m.cyl("base", 9, 2, (0, 3, -6), c, "chrome", taper=0.86)
    m.cyl("body", 5.4, 14, (0, 10.6, -6), c, "chrome", face=[0, 0, 1])
    m.cord("spout", [[0, 15, -6], [0, 24, -5], [0, 29, 1], [0, 27, 9], [0, 22, 11]], 3, c, "chrome", spot=[0, 29.6, 2])
    m.cyl("aerator", 3.8, 3, (0, 20.4, 11.2), shade(c, 0.82), "chrome", face=[0, 0, 1], spot=[0, 20.4, 13.2])
    m.cyl("handle", 4.4, 3, (3.6, 14, -6), c, "chrome", "x", face=[1, 0, 0])
    m.cord("handle", [[5, 14, -6], [9, 15.4, -6], [13, 18, -6]], 1.4, c, "chrome")
    m.cyl("washer", 3, 0.5, (0, 22.2, 11), RUBBER, "rubber")
    m.ball("limescale", (2, 0.8, 2), (0.8, 19, 12.4), "#f3efe2", "foam", face=[0, 0, 1])
    m.joint("handle", turned=-40)
    m.joint("aerator", out=[0, -8, 0], flat=False)
    m.fault("limescale")


@thing("radiator", "radiator|heater", "#f1f2ef", "floor")
def radiator(m, c):
    m.box("panel", (50, 36, 3), (0, 25, 0), c, "paint", round=0.8, face=[0, 0, 1])
    for i in range(12):
        m.box("panel", (2.2, 31, 1.2), (-22 + 4 * i, 25, 1.6), c, "paint", round=0.55)
    m.cyl("bleed valve", 2.4, 2.6, (26.2, 40, 0), BRASS, "brass", "x", face=[1, 0, 0])
    m.box("bleed valve", (1.6, 1, 1), (27.6, 40, 0), BRASS, "brass")
    m.cyl("valve", 5.4, 7, (-28, 11, 0), WHITE, "plastic", face=[0, 1, 0], spot=[-28, 14.6, 0])
    for x in (-27.6, 27):
        m.cord("pipe", [[x * 0.94, 10, 0], [x, 9, 0], [x, 0.4, 0]], 1.8, "#c46f45", "metal")
    m.joint("valve", turned=60)


@thing("tiles", "(bathroom |wall |floor |kitchen |cracked |broken )?(tile|tiles|grout)|sealant|caulk", "#e8edf0", "table")
def tiles(m, c):
    m.box("base", (50, 1, 38), (0, 0.5, 0), "#b9b4a8", "foam")
    for i in range(4):
        for j in range(3):
            of = "tile" if (i, j) == (2, 1) else "other tiles"
            m.box(of, (11.6, 1.3, 11.6), (-18.3 + 12.2 * i, 1.6, -12.2 + 12.2 * j), c, "plastic", round=0.3)
    m.cord("crack", [[2, 2.35, -4], [5, 2.4, -1], [7, 2.4, 1], [11, 2.35, 4]], 0.22, DARK, "paint")
    for x in (0, 12.2):
        m.box("grout", (0.7, 0.4, 37), (x, 1.9, 0), "#8d8578", "foam", spot=[x, 2.2, 2])
    m.fault("crack")


# ---------------------------------------------------------------- kitchen and laundry

def appliance(m, c, w=36, h=48, d=28):
    """A white box that is hollow behind its door."""
    for x in (-w / 2 + 0.8, w / 2 - 0.8):
        m.box("body", (1.6, h, d), (x, h / 2 + 1, 0), c, "paint")
    m.box("body", (w, 1.6, d), (0, h + 0.4, 0), c, "paint", round=0.4)
    m.box("body", (w, 1.6, d), (0, 1.6, 0), c, "paint")
    m.box("body", (w, h, 1), (0, h / 2 + 1, -d / 2), c, "paint")


@thing("washing_machine", "washing machine|washer dryer|washer|(tumble )?dryer", "#f2f3f1", "floor")
def washing_machine(m, c):
    m.box("body", (38, 46, 30), (0, 24, -1), c, "paint", round=1, face=[0, 0, 1])
    m.box("body", (38, 7, 0.5), (0, 43, 14.2), shade(c, 0.93), "plastic", face=[0, 0, 1])
    m.cyl("drum", 21, 0.6, (0, 24, 14.1), "#8d949b", "metal", "z", face=[0, 0, 1])
    m.row("drum", [[x, 24 + z, 14.5] for x, _, z in arc(20, 7)], (1, 0.1, 1), "#30353b", "paint", closed=True, gap=2.4, piece="round", face=[0, 0, 1])
    m.ring("door seal", 24, 2.6, (0, 24, 14.6), "#5a6068", "rubber", [90, 0, 0], face=[0, 0, 1], spot=[0, 13, 15.8])
    m.ring("door", 27, 3, (0, 24, 17), "#d5d9dc", "chrome", [90, 0, 0], face=[0, 0, 1], spot=[12.4, 24, 18.6])
    m.ball("door", (21, 21, 6), (0, 24, 16.6), "#9fb8c4", "glass")
    m.box("detergent drawer", (13, 4.6, 12), (-11, 43, 9), shade(c, 0.96), "plastic", round=0.5, face=[0, 0, 1])
    m.cyl("dial", 4.6, 2, (3, 43, 15.4), STEEL, "chrome", "z", face=[0, 0, 1])
    m.box("screen", (7, 2.4, 0.3), (12.4, 43, 14.6), "#2d6b86", "screen", face=[0, 0, 1])
    m.box("flap", (7, 5, 0.6), (13, 5, 14.4), shade(c, 0.85), "plastic", round=0.2, face=[0, 0, 1])
    m.cyl("filter", 4, 7, (13, 5, 11), "#3a7dc0", "plastic", "z", face=[0, 0, 1])
    m.box("hinge", (1.6, 5, 1.6), (-13.4, 24, 15.4), STEEL, "metal", face=[0, 0, 1])
    m.joint("door", open=([-14, 24, 15.4], [0, 1, 0], -105))
    m.joint("detergent drawer", out=[0, 0, 9])
    m.joint("filter", out=[0, 0, 10], turned=-90)
    m.joint("flap", open=([13, 2.6, 14.6], [1, 0, 0], 95))


@thing("dishwasher", "dish ?washer", "#e4e6e6", "floor")
def dishwasher(m, c):
    appliance(m, c, 38, 46, 28)
    grey = "#aab1b7"
    m.box("door", (37, 44, 2.2), (0, 25, 15), c, "paint", round=0.5, face=[0, 0, 1])
    m.box("handle", (20, 1.8, 1.6), (0, 43, 17), STEEL, "chrome", round=0.7, face=[0, 0, 1])
    for y, of in ((10, "lower rack"), (28, "upper rack")):
        for z in (-9, -3, 3, 9):
            m.cord(of, [[-16, y, z], [16, y, z]], 0.6, grey, "metal", spot=[0, y + 0.6, 9] if z == -9 else None)
        for x in (-16, -8, 0, 8, 16):
            m.cord(of, [[x, y + 5, -11], [x, y, -10.4], [x, y, 10.4], [x, y + 5, 11]], 0.6, grey, "metal")
        m.joint(of.replace(" ", "_"), out=[0, 0, 19])
    m.box("spray arm", (24, 1, 3), (0, 6.6, 0), "#5b7186", "plastic", [0, 24, 0], round=0.45)
    m.cyl("filter", 7, 5, (0, 4.6, 5), "#3a7dc0", "plastic")
    m.joint("door", open=([0, 3, 15], [1, 0, 0], 90))
    m.joint("filter", out=[0, 5, 8])
    m.joint("handle", out=[0, 0, 5])


@thing("fridge", "fridge|refrigerator|freezer|(fridge|freezer) (door|seal|shelf|drawer)", "#e7eaea", "floor")
def fridge(m, c):
    appliance(m, c, 32, 54, 26)
    m.box("door", (31.6, 52, 2.4), (0, 29, 14.6), c, "paint", round=0.6, face=[0, 0, 1])
    m.cord("seal", frame_path(-14.4, 5, 14.4, 53, 13.1), 0.8, "#6d747b", "rubber", closed=True, face=[0, 0, 1])
    m.cord("handle", [[13, 24, 16], [13, 24, 18], [13, 36, 18], [13, 36, 16]], 1.1, STEEL, "chrome", face=[0, 0, 1])
    for y, of in ((40, "top shelf"), (28, "shelf")):
        m.box(of, (28.4, 0.7, 22), (0, y, 0), "#cfe5ec", "clear")
    m.box("drawer", (27, 9, 20), (0, 9, 0.4), "#d6e6ea", "clear", round=0.6, face=[0, 0, 1])
    m.joint("door", open=([-15.8, 29, 14.6], [0, 1, 0], -112))
    m.joint("drawer", out=[0, 0, 12])
    m.joint("shelf", out=[0, 0, 12])
    m.cyl("temperature dial", 3.4, 1.2, (-9, 51, 4), "#8fa3ad", "plastic", face=[0, 0, 1])
    m.joint("temperature dial", behind="door")
    m.cord("coils", [[x * 11, 26 + 2.2 * i, -14.6] for i in range(12) for x in ((-1, 1) if i % 2 else (1, -1))], 0.7, "#3a3f45", "metal", face=[0, 0, -1], spot=[0, 38, -15])
    m.box("compressor", (13, 8, 6), (4, 7, -17), "#2e3338", "metal", round=2.4, face=[0, 0, -1])
    m.box("back panel", (29, 32, 0.6), (0, 37.5, -16.2), shade(c, 0.86), "metal", round=0.3, face=[0, 0, -1])
    for x in (-13, 13):
        for y in (23, 52):
            m.cyl("back panel screws", 1.5, 0.5, (x, y, -16.7), STEEL, "metal", "z", face=[0, 0, -1])
    m.joint("coils", behind="back_panel")
    m.joint("back panel", out=[0, -10, -14])
    m.joint("back panel screws", **{"with": "back_panel"})
    m.cord("power cable", [[-10, 8, -14], [-14, 5, -18], [-19, 1, -14], [-26, 0.5, -4], [-29, 0.8, 4]], 0.8, "#2b2f35", "rubber")
    m.box("plug", (3.4, 2.4, 4), (-29.4, 1.4, 6.4), "#2b2f35", "plastic", round=0.5)
    m.joint("plug", out=[-6, 4, 6])


@thing("oven", "oven|cooker door|(oven|cooker) (door|glass|rack|shelf|knob)|cooker", "#3d4248", "floor")
def oven(m, c):
    appliance(m, c, 38, 42, 28)
    m.box("panel", (38, 6, 2), (0, 41, 14.6), shade(c, 1.2), "metal", face=[0, 0, 1])
    for x in (-12, -4, 4, 12):
        m.cyl("knob" if x == 4 else "other knobs", 3.8, 2, (x, 41, 16.4), STEEL, "chrome", "z", face=[0, 0, 1])
    m.box("door", (37, 32, 2.4), (0, 21, 15), c, "metal", round=0.5, face=[0, 0, 1])
    m.box("glass", (28, 20, 0.5), (0, 19, 16.4), "#20262c", "glass", face=[0, 0, 1])
    m.cyl("handle", 1.6, 28, (0, 34, 18.6), STEEL, "chrome", "x", face=[0, 0, 1])
    for z in range(-10, 12, 4):
        m.cord("rack", [[-16.4, 18, z], [16.4, 18, z]], 0.6, STEEL, "chrome", spot=[0, 18.6, 6] if z == -10 else None)
    m.cord("rack", [[-16.4, 18, -11], [16.4, 18, -11], [16.4, 18, 11], [-16.4, 18, 11]], 0.8, STEEL, "chrome", closed=True)
    m.cyl("bulb", 3, 3, (10, 34, -12), "#fff3cf", "clear", "z", face=[0, 0, 1])
    for x in (-15, 15):
        m.box("hinge" if x > 0 else "other hinge", (2, 5, 2), (x, 6, 13.4), STEEL, "metal", face=[0, 0, 1])
    m.joint("door", open=([0, 5, 15], [1, 0, 0], 88))
    m.joint("rack", out=[0, 0, 15])
    m.joint("knob", turned=90)


@thing("microwave", "microwave( oven)?", "#d8dbdc", "table")
def microwave(m, c):
    appliance(m, c, 46, 24, 28)
    m.box("panel", (11, 23, 2), (17, 13, 14.4), "#2b3036", "plastic", face=[0, 0, 1])
    m.box("panel", (8, 3, 0.3), (17, 21, 15.5), "#2d6b86", "screen")
    m.cyl("button", 5, 1.6, (17, 9, 15.8), STEEL, "chrome", "z", face=[0, 0, 1])
    m.box("door", (34, 23, 2), (-5.6, 13, 14.6), c, "plastic", round=0.5, face=[0, 0, 1])
    m.box("door", (24, 15, 0.4), (-6, 13, 15.6), "#1d2329", "glass")
    m.cord("handle", [[9.4, 6, 15.4], [9.4, 6, 17.4], [9.4, 20, 17.4], [9.4, 20, 15.4]], 1.2, STEEL, "chrome", face=[0, 0, 1])
    m.cyl("plate", 22, 0.8, (-5.6, 3.6, 0), "#dcebf0", "clear")
    m.box("inside", (30, 0.3, 24), (-5.6, 2.6, 0), "#c9ced1", "metal", face=[0, 1, 0])
    m.joint("door", open=([-22.4, 13, 14.6], [0, 1, 0], -105))
    m.joint("plate", out=[0, 2, 18])


@thing("vacuum", "(vacuum( cleaner)?|hoover|dyson|(dust|dirt) extractor|shop[- ]?vac)( hose| filter| brush| roller| belt| bag)?|carpet cleaner", "#7a3f8f", "floor")
def vacuum(m, c):
    """Upright; turned over, its brush roll can be reached."""
    m.box("head", (28, 5, 12), (0, 3.6, 4), c, "plastic", round=1.8, face=[0, 0, 1])
    m.cyl("brush roll", 4, 25, (0, 2, 7), "#a83a32", "plastic", "x", face=[0, 0, 1], spot=[4, 2, 10])
    for a in range(0, 360, 90):
        m.row("brush roll", [[-11.6, 2 + 2 * math.sin(math.radians(a)), 7 + 2 * math.cos(math.radians(a))], [11.6, 2 + 2 * math.sin(math.radians(a + 80)), 7 + 2 * math.cos(math.radians(a + 80))]], (0.5, 0.9, 0.5), BLACK, "cloth", gap=0.9)
    for i in range(4):
        m.cord("hair", [[-5 + 2.4 * i, 0.4, 8.6], [-4.6 + 2.4 * i, 2.4, 9.4], [-4 + 2.4 * i, 4, 8]], 0.4, "#3a281a", "cloth", face=[0, 0, 1], spot=[-2, 2, 9.6] if i == 0 else None)
    m.cyl("wheels", 5, 1.6, (12, 2.6, -2), BLACK, "rubber", "x")
    m.cyl("wheels", 5, 1.6, (-12, 2.6, -2), BLACK, "rubber", "x")
    m.cyl("body", 9, 24, (0, 19, -4), shade(c, 0.8), "plastic", [-6, 0, 0], face=[0, 0, 1])
    m.cyl("bin", 10, 15, (0, 21, 2.6), "#cfe0e8", "clear", [-6, 0, 0], face=[0, 0, 1])
    m.cyl("filter", 6, 4, (0, 30.6, 1.6), "#e9c33c", "foam", [-6, 0, 0])
    m.cyl("wand", 2.4, 22, (0, 41, -7), STEEL, "metal", [-6, 0, 0])
    m.cord("handle", [[0, 51, -8], [0, 57, -9], [0, 59, -5], [0, 54, -3], [0, 49, -6]], 2, BLACK, "plastic")
    m.cord("hose", [[4, 9, -6], [9, 16, -9], [9, 28, -10], [4, 34, -8]], 2.6, "#3a3f46", "rubber", spot=[9, 22, -8])
    m.cyl("button", 2, 1, (0, 33, 3.4), RED, "plastic", "z", face=[0, 0, 1])
    m.cord("power cord", [[-3, 9, -9], [-10, 1, -14], [-20, 0.5, -8], [-30, 0.5, 0]], 0.9, BLACK, "rubber", spot=[-20, 0.6, -8])
    m.box("power cord", (3, 2, 3), (-31, 1.1, 1), BLACK, "plastic", round=0.4)
    m.fault("hair")


@thing("hair_dryer", "hair ?dr[iy]er|heat gun", "#b0476a", "table")
def hair_dryer(m, c):
    m.cyl("body", 12, 22, (0, 22, 0), c, "plastic", "x", face=[0, 0, 1])
    m.cyl("nozzle", 9, 6, (-13.6, 22, 0), BLACK, "plastic", [0, 0, 90], taper=0.7, face=[-1, 0, 0])
    m.cyl("filter", 12.4, 2.4, (12, 22, 0), BLACK, "plastic", "x", face=[1, 0, 0])
    m.row("filter", [[13.3, 22 + z, x] for x, _, z in arc(16, 4)], (0.9, 0.2, 0.9), "#8d949b", "metal", closed=True, gap=1.7, piece="round", face=[1, 0, 0])
    m.cyl("handle", (5.4, 4.6), 18, (4, 9.6, 0), c, "plastic", face=[0, 0, 1])
    m.box("switch", (1.6, 4, 1), (4, 13, 2.6), WHITE, "plastic", round=0.4, face=[0, 0, 1])
    m.cord("cable", [[4, 1, 0], [6, 0.6, 3], [14, 0.5, 6], [24, 0.5, 4]], 1, BLACK, "rubber")


@thing("iron", "(steam |clothes )?iron", "#3f7fae", "table")
def iron(m, c):
    sole = [(-13, -7), (4, -6.4), (12, -3), (17, 0), (12, 3), (4, 6.4), (-13, 7)]
    m.slab("soleplate", sole, 1.2, (0, 0.6, 0), STEEL, "chrome", round=0.3, smooth=True, face=[0, -1, 0])
    m.slab("body", [(x * 0.94, z * 0.92) for x, z in sole], 6, (0, 4.4, 0), c, "plastic", round=1.8, smooth=True)
    m.cord("handle", [[8, 7, 0], [6, 13, 0], [-4, 14.4, 0], [-11, 12.6, 0], [-11, 6, 0]], 3, BLACK, "plastic", spot=[-2, 15.8, 0])
    m.cyl("dial", 5, 1.2, (0, 7.8, 0), WHITE, "plastic")
    m.box("water tank", (7, 2.4, 7), (7.4, 6.8, 0), "#bfe0ec", "clear", round=0.9)
    for x, z in ((-8, 0), (-3, 3), (-3, -3), (3, 2.4), (3, -2.4), (9, 0)):
        m.cyl("steam holes", 1, 0.1, (x, -0.03, z), BLACK, "paint", face=[0, -1, 0])
    m.cord("cable", [[-13, 9, 0], [-18, 6, 2], [-22, 0.6, 7], [-14, 0.6, 13]], 1, BLACK, "rubber")


@thing("toaster", "toaster", "#c9ced2", "table")
def toaster(m, c):
    m.box("body", (32, 19, 17), (0, 11.4, 0), c, "chrome", round=3.4, face=[0, 0, 1])
    for z in (-3.4, 3.4):
        m.box("slot" if z > 0 else "other slot", (22, 0.3, 3.2), (0, 21, z), "#15171a", "paint")
    m.box("base", (31, 2, 16), (0, 1.4, 0), BLACK, "plastic", round=0.6)
    m.box("lever", (2.4, 1.8, 5), (17.4, 15, 0), BLACK, "plastic", round=0.6, face=[1, 0, 0])
    m.cyl("dial", 4, 1.6, (16.6, 6, 0), BLACK, "plastic", "x", face=[1, 0, 0])
    m.box("crumb tray", (24, 0.8, 14), (0, 1, 1.6), STEEL, "metal", face=[0, 0, 1])
    for x, z in ((-5, 6), (3, 7), (7, 4)):
        m.box("crumbs", (1.2, 0.7, 1), (x, 1.7, z), "#a8703a", "food")
    m.cord("cable", [[-16, 3, -4], [-20, 0.8, -4], [-25, 0.6, 2]], 1, BLACK, "rubber")
    m.joint("crumb tray", out=[0, 0, 13])
    m.joint("lever", up=[0, 5, 0])
    m.fault("crumbs")


@thing("kettle", "(electric |tea |water |stove ?top )?kettle|(tea|coffee) ?pot", "#c9ced2", "table")
def kettle(m, c):
    m.cyl("base", 19, 2.2, (0, 1.1, 0), BLACK, "plastic")
    m.add("body", "cup", c, "chrome", size=[18, 20, 18], at=[0, 12.4, 0], taper=0.82, face=[0, 0, 1])
    m.cyl("limescale", 13, 0.5, (0, 4.2, 0), "#f2ecdc", "foam")
    m.cord("spout", [[-7.4, 17, 0], [-9.6, 19, 0], [-11.6, 21.6, 0]], 3.2, c, "chrome")
    m.cord("handle", [[7.4, 20.6, 0], [12.6, 20.4, 0], [14.4, 13, 0], [12.4, 5.6, 0], [8, 5, 0]], 2.2, BLACK, "plastic", face=[1, 0, 0], spot=[14.6, 13, 0])
    m.box("switch", (3, 1, 2.4), (13, 4, 0), "#c23b34", "plastic", round=0.4)
    m.add("lid", "dome", c, "chrome", size=[14.4, 2.6, 14.4], at=[0, 23.6, 0])
    m.cyl("lid", 14.6, 0.8, (0, 22.4, 0), c, "chrome")
    m.ball("lid", 2.4, (0, 25.4, 0), BLACK, "plastic")
    m.cord("cable", [[0, 1.2, -9], [3, 0.6, -14], [12, 0.6, -15]], 1, BLACK, "rubber")
    m.joint("lid", open=([5.6, 22.4, 0], [0, 0, 1], -105))
    m.joint("switch", turned=20)
    m.fault("limescale")


@thing("blender", "blender|juicer|smoothie maker|mixer", "#3b4148", "table")
def blender(m, c):
    m.cyl("base", 17, 13, (0, 6.5, 0), c, "plastic", taper=0.8, face=[0, 0, 1])
    m.cyl("dial", 4.6, 1.6, (0, 6, 8.2), STEEL, "chrome", "z", face=[0, 0, 1])
    m.cyl("blade holder", 11, 3, (0, 14.4, 0), BLACK, "plastic")
    m.add("jug", "cup", "#dcebf0", "clear", size=[16, 24, 16], at=[0, 27.6, 0])
    m.cord("jug", [[7.6, 36, 0], [13, 34, 0], [13, 23, 0], [7, 20, 0]], 1.6, "#dcebf0", "glass")
    for a in range(0, 360, 90):
        m.box("blade", (5, 0.3, 1.4), (2.4 * math.cos(math.radians(a)), 17.4, 2.4 * math.sin(math.radians(a))), STEEL, "chrome", [0, -a, 24])
    m.cyl("lid", 16.6, 2.4, (0, 40.4, 0), BLACK, "rubber")
    m.cyl("lid", 6, 2, (0, 42.4, 0), "#dcebf0", "clear")


@thing("mug", "(broken |chipped |cracked |coffee )?(mug|teacup|cup|vase|teapot|jug)( handle)?", "#d9e2e8", "table")
def mug(m, c):
    m.add("mug", "cup", c, "plastic", size=[17, 19, 17], at=[0, 9.5, 0], face=[1, 0, 0], spot=[8.4, 9.6, 0])
    m.cord("handle", [[8.2, 15.4, 0], [13, 15, 0], [15, 10, 0], [13, 5, 0], [8, 4.4, 0]], 2.2, c, "plastic", face=[1, 0, 0], spot=[8.6, 15.6, 0])
    m.cord("crack", [[-2, 18.4, 8], [-1, 14, 8.6], [-3, 11, 8.3], [-1.6, 7, 8.3]], 0.2, DARK, "paint", face=[0, 0, 1])
    m.joint("handle", flat=True)
    m.fault("crack")


@thing("plate", "(broken |chipped |cracked |ceramic |china )(plate|bowl|dish)", "#e6ebee", "table")
def plate(m, c):
    edge = [(round(15 * math.cos(math.radians(a)), 2), round(15 * math.sin(math.radians(a)), 2)) for a in range(20, 303, 6)]
    crackle = [(8, -12.6), (6, -7), (9, -3), (7, 1.6)]
    m.slab("plate", edge + crackle, 1.4, (0, 1, 0), c, "plastic", round=0.5, spot=[7.4, 1.8, -2])
    m.slab("broken piece", [(14.1, 5.1), (15, 0), (14.4, -4.4), (12, -9), (8.6, -12.4), (6.4, -7), (9.4, -3), (7.4, 1.6)], 1.4, (0.3, 1, 0), c, "plastic", round=0.5, spot=[11, 1.8, -3])
    m.ring("rim", 22, 0.3, (-1, 1.8, 0), "#3a6ea5", "paint")
    m.joint("broken piece", out=[7, 0, -1])


# ---------------------------------------------------------------- bicycles and other wheels

@thing("bicycle", "bi(cycle|ke)( chain| brakes?| pedals?| wheel| saddle| seat| gears?| tyre)?|mountain bike|(rear |front )?derailleur|handlebars?", "#c0392b", "floor")
def bicycle(m, c):
    rx, fx, y, r = -17, 18, 11.6, 23
    for x, of in ((rx, "rear wheel"), (fx, "front wheel")):
        wheel(m, of, r, 1.7, (x, y, 0), "z", spokes=8)
        m.cyl(of, 2.2, 3, (x, y, 0), STEEL, "chrome", "z")
    tubes = [[(-3, 11, 0), (rx, y, 1.4)], [(-3, 11, 0), (rx, y, -1.4)], [(-6.6, 27, 0), (rx, y, 1.4)], [(-6.6, 27, 0), (rx, y, -1.4)], [(-3, 11, 0), (-7, 29, 0)], [(-3, 11, 0), (12.4, 26, 0)], [(-6.4, 26.6, 0), (12, 28.6, 0)]]
    for a, b in tubes:
        m.cord("frame", [a, b], 1.5 if a[2] == b[2] else 1, c, "paint", spot=[3, 28.4, 0] if a == (-3, 11, 0) and b == (rx, y, 1.4) else None)
    for z in (-1.5, 1.5):
        m.cord("fork", [[12.8, 26, z], [14.4, 20, z], [fx, y, z]], 1.1, c, "paint")
    m.cyl("fork", 2, 5, (12.2, 28, 0), c, "paint", [0, 0, 12])
    m.cord("handlebars", [[11.6, 30, 0], [11, 33.4, 0], [12.4, 34, 5], [9, 34, 10]], 1.1, BLACK, "metal", spot=[11.4, 34, 1])
    m.cord("handlebars", [[11, 33.4, 0], [12.4, 34, -5], [9, 34, -10]], 1.1, BLACK, "metal")
    m.cord("brake lever", [[11.6, 33.6, 7], [13.4, 32, 8], [11.4, 31.4, 11]], 0.7, STEEL, "chrome", face=[0, 0, 1])
    m.cord("brake cable", [[13, 33, 6], [16, 32, 3], [15.4, 27, 1.8], [15, 24.4, 1.2]], 0.4, BLACK, "rubber")
    for z in (-1.4, 1.4):
        m.box("brake pads", (3, 1.2, 0.7), (14.6, 22.4, z), BLACK, "rubber", [0, 0, -30], face=[0, 0, 1])
    m.cyl("seat post", 1.3, 7, (-7.4, 31, 0), STEEL, "chrome", [0, 0, 12])
    m.box("saddle", (10, 2, 5.4), (-7.4, 35, 0), BLACK, "leather", round=0.9)
    m.box("saddle", (5, 1.6, 2), (-1.6, 35, 0), BLACK, "leather", round=0.7)
    m.screw("saddle bolt", (-6.6, 28.6, 1.6), 1, 1.6, (0, 0, 1))
    m.cyl("chainring", 7.6, 0.6, (-3, 11, 2.4), STEEL, "chrome", "z", face=[0, 0, 1])
    m.cyl("cassette", 4.6, 1.8, (rx, y, 2.2), DARK, "metal", "z", face=[0, 0, 1])
    m.row("chain", [[-3, 14.9, 2.6], [rx, 13.9, 2.6], [rx - 2.2, y, 2.6], [rx - 0.4, 8.6, 2.6], [rx + 1, 5, 2.6], [-3, 7.2, 2.6], [0.8, 11, 2.6]], (0.9, 0.7, 0.5), "#8b7a5c", "metal", closed=True, gap=1.15, face=[0, 0, 1], spot=[-9.6, 14.6, 3])
    m.cord("rear derailleur", [[rx, 9.6, 2.8], [rx - 0.6, 8.4, 3], [rx + 0.8, 4.8, 3]], 0.9, BLACK, "metal", face=[0, 0, 1])
    m.cyl("rear derailleur", 1.8, 0.6, (rx + 0.8, 4.8, 3), BLACK, "plastic", "z")
    for s, of in ((1, "pedal"), (-1, "other pedal")):
        z = 3.6 * s
        m.cord("crank" if s > 0 else of, [[-3, 11, z], [-3 + 5.4 * s, 11 - 2.4 * s, z]], 1, STEEL, "chrome", face=[0, 0, 1])
        m.box(of, (3.6, 1, 3), (-3 + 5.4 * s, 11 - 2.4 * s, z + 2 * s), BLACK, "plastic", round=0.3, face=[0, 0, 1] if s > 0 else None)
    m.cord("stand", [[-9, 11, -1.6], [-12, 0.6, -8]], 0.8, STEEL, "metal")
    m.cyl("valve", 0.6, 2.4, (rx, 3.4, 0), BRASS, "brass", face=[0, 0, 1])
    m.joint("chain", out=[0, -3, 2], down=[0, -3, 2], up=[0, 3, 0])
    m.joint("seat post", up=[1, 5, 0])
    m.joint("saddle", up=[1, 5, 0], turned=25)
    for w, x in (("rear_wheel", rx), ("front_wheel", fx)):
        m.joint(w, flat=False, turned=60)


@thing("skateboard", "skate ?board|longboard", "#a8552e", "table")
def skateboard(m, c):
    m.slab("deck", [(-27, 0), (-24, -5.6), (-15, -7), (15, -7), (24, -5.6), (27, 0), (24, 5.6), (15, 7), (-15, 7), (-24, 5.6)], 1.4, (0, 7.6, 0), c, "wood", round=0.5, smooth=True)
    for x, k in ((-15, "other "), (15, "")):
        m.box(k + "truck", (6, 1.6, 6), (x, 6.2, 0), STEEL, "metal", round=0.4)
        m.cyl(k + "truck", 2.4, 13, (x, 3.3, 0), STEEL, "metal", "z")
        m.cyl(k + "kingpin", 2, 3.4, (x - 2.4, 3.8, 0), BRASS, "brass", form="hex")
        for z in (-7.6, 7.6):
            of = "wheel" if x > 0 < z else "other wheels"
            m.cyl(of, 6.4, 4, (x, 3.3, z), "#efe9d8", "rubber", "z", face=[0, 0, 1] if z > 0 else None)
            m.cyl("bearing" if of == "wheel" else of, 2.8, 4.3, (x, 3.3, z), STEEL, "chrome", "z", face=[0, 0, 1] if z > 0 else None)
            m.cyl("nut" if of == "wheel" else of, 1.6, 1.4, (x, 3.3, z + (2.8 if z > 0 else -2.8)), BRASS, "brass", "z", form="hex", face=[0, 0, 1] if z > 0 else None)
    m.joint("wheel", out=[0, 0, 9])


@thing("toy", "toy( car| truck| train)?|rc car|model car", "#c0392b", "table")
def toy(m, c):
    m.box("body", (36, 8, 17), (0, 8, 0), c, "plastic", round=2.6, face=[0, 0, 1])
    m.box("roof", (18, 8, 15), (-1, 15, 0), c, "plastic", round=2.8)
    m.box("window", (13, 4.4, 15.8), (-1, 15.4, 0), "#a9cbd8", "glass", round=1)
    for x in (-11, 11):
        for z in (-8.4, 8.4):
            wheel(m, "wheel" if x > 0 < z else "other wheels", 8, 3, (x, 4, z), "z")
    m.cyl("axle", 1.2, 20, (11, 4, 0), STEEL, "metal", "z", face=[0, 0, 1])
    m.box("battery cover", (10, 0.5, 7), (0, 3.8, 0), DARK, "plastic", face=[0, -1, 0])
    for z in (-5, 5):
        m.cyl("lights", 2.4, 0.6, (18, 8.6, z), "#ffe9a8", "clear", "x")
    m.joint("wheel", out=[0, 0, 9])


# ---------------------------------------------------------------- odds and ends

@thing("book", "(old |torn |paperback |hardback )?(book|notebook|diary|magazine)( spine| page| cover| binding)?", "#7a3535", "table")
def book(m, c):
    """Lying open."""
    m.box("cover", (44, 0.7, 29), (0, 0.4, 0), c, "leather", round=0.3, spot=[21, 0.8, 8])
    for s in (-1, 1):
        for k in range(3):
            m.slab("pages", [(s * 0.6, -13), (s * (20.4 - 0.4 * k), -13), (s * (20.4 - 0.4 * k), 13), (s * 0.6, 13)], 0.8, (0, 1.2 + 0.8 * k, 0), CREAM, "paper", round=0.2)
        for r in range(9):
            m.cord("text", [[s * 3, 3.24, -10 + 2.4 * r], [s * (17 if r % 4 else 12), 3.24, -10 + 2.4 * r]], 0.14, "#6b6b68", "paint")
    m.cyl("spine", 1.6, 29, (0, 0.8, 0), shade(c, 0.75), "leather", "z", spot=[0, 2.4, 0])
    m.box("loose page", (19, 0.12, 25), (11.4, 3.5, 0.4), WHITE, "paper", [0, 6, 3])
    m.joint("loose page", out=[9, 0.4, 3])
    m.fault("loose page")


@thing("guitar", "(acoustic |electric |bass )?guitar( string)?|ukulele|banjo", "#c07a3a", "table")
def guitar(m, c):
    """Lying on its back, the neck to the left."""
    out = [(4, 0), (6, -6.4), (11, -8), (15, -5.6), (19, -8.8), (25, -9.6), (29, -5), (30, 0), (29, 5), (25, 9.6), (19, 8.8), (15, 5.6), (11, 8), (6, 6.4)]
    m.slab("body", out, 5, (0, 2.6, 0), c, "wood", round=0.6, smooth=True)
    m.cyl("sound hole", 6, 0.1, (14, 5.15, 0), "#1a110a", "paint")
    m.box("neck", (28, 1.6, 3.6), (-9, 5, 0), shade(c, 0.55), "wood", round=0.4)
    for i in range(9):
        m.box("frets", (0.25, 0.3, 3.4), (-21 + 2.7 * i, 5.9, 0), BRASS, "brass")
    m.box("head", (8, 1.4, 5), (-26.6, 4.8, 0), shade(c, 0.6), "wood", round=0.4)
    m.box("bridge", (2, 1, 8), (22, 5.5, 0), DARK, "wood", round=0.3)
    for i in range(6):
        z = -1.4 + 0.56 * i
        m.cord("string" if i == 5 else "other strings", [[22, 6.3, z * 1.5], [-23, 6.3, z], [-24.6 - (i % 3) * 2, 5.7, 1.6 if i > 2 else -1.6]], 0.17 if i > 2 else 0.24, STEEL if i > 2 else BRASS, "chrome", spot=[4, 6.4, z * 1.2])
        side = 1 if i > 2 else -1
        m.cyl("tuning peg" if i == 5 else "other pegs", 1.2, 2.4, (-24.6 - (i % 3) * 2, 4.8, 3.6 * side), STEEL, "chrome", "z", face=[0, 0, 1] if side > 0 else None)
        m.cyl("bridge pin" if i == 5 else "other pins", 0.8, 0.8, (22, 6.2, z * 2.2), WHITE, "plastic")
    m.joint("tuning peg", turned=180)


@thing("hose", "(garden |water )?hose( pipe)?|hosepipe", "#3f8f4f", "table")
def hose(m, c):
    path = [[round((16 - 0.5 * i / 12) * math.cos(math.radians(30 * i)), 2), 1.2 + 2.2 * (i // 12), round((13 - 0.4 * i / 12) * math.sin(math.radians(30 * i)), 2)] for i in range(24)]
    m.cord("hose", path, 2.2, c, "rubber", spot=[0, 5, 12.4])
    m.cord("end", [[15, 1.4, -8], [20, 1.4, 0], [24, 1.2, 9]], 2.2, c, "rubber", spot=[21, 2.6, 2])
    m.cyl("connector", 3.6, 6, (25, 1.9, 12.6), "#e0a52a", "plastic", [90, 0, -14], face=[0, 1, 0])
    m.cyl("connector", 4.2, 1.6, (24.6, 2.1, 10.4), BLACK, "plastic", [90, 0, -14])
    m.slab("split", [(-2.6, 0), (0, -0.5), (2.6, 0), (0, 0.5)], 0.2, (20.4, 2.5, 0.6), BLACK, "paint", [0, -60, 0], round=0.02)
    m.cyl("clamp", 3.2, 1.4, (22.6, 1.5, 5), STEEL, "chrome", [90, 0, -24])
    m.fault("split")


@thing("padlock", "(pad|door |bike |cylinder )?lock|padlock", "#c99a45", "table")
def padlock(m, c):
    m.box("body", (22, 18, 8), (0, 9, 0), c, "brass", round=1.6, face=[0, 0, 1])
    m.cord("shackle", [[-7, 17, 0], [-7, 26, 0], [0, 32, 0], [7, 26, 0], [7, 17, 0]], 3, STEEL, "chrome")
    m.cyl("keyhole", 6, 0.4, (0, 8, 4), STEEL, "chrome", "z", face=[0, 0, 1])
    m.box("keyhole", (1, 3.4, 0.3), (0, 8, 4.3), BLACK, "paint")
    m.cyl("key", 6, 0.8, (0, 8, 13), STEEL, "metal", "z", face=[0, 0, 1], spot=[0, 8, 13.6])
    m.box("key", (1.6, 0.8, 9), (0, 8, 7.4), STEEL, "metal")
    m.joint("shackle", up=[0, 7, 0], open=([-7, 17, 0], [0, 1, 0], 60))
    m.joint("key", out=[0, 0, 9], turned=90)


@thing("broom", "broom|mop|(floor )?brush|squeegee", "#b98a5a", "table")
def broom(m, c):
    m.cyl("handle", 2, 42, (-6, 1.6, 0), c, "wood", "x", face=[0, 1, 0])
    m.box("head", (4.6, 3.4, 22), (18, 1.8, 0), shade(c, 0.7), "wood", round=0.8)
    for x in (19.6, 21, 22.4):
        m.row("bristles", [[x + 2, 1.6, -10], [x + 2, 1.6, 10]], (0.7, 0.7, 8), "#d8c08a", "cloth", gap=1.1, face=[1, 0, 0])
    m.cyl("socket", 3.4, 4, (14.6, 1.8, 0), STEEL, "metal", "x", face=[0, 1, 0])
    m.screw("screw", (14.6, 3.6, 0), 1.3, 2.4)
    m.joint("handle", out=[-10, 0, 0])


@thing("teddy", "teddy( bear)?|(soft|stuffed|plush) (toy|animal|bear)|doll|cuddly toy", "#b5804a", "table")
def teddy(m, c):
    d = shade(c, 1.35)
    m.ball("body", (17, 20, 14), (0, 10, 0), c, "cloth", face=[0, 0, 1])
    m.ball("body", (11, 12, 4), (0, 10, 5.6), d, "cloth")
    m.ball("head", (16, 14.6, 13.6), (0, 25, 0), c, "cloth", face=[0, 0, 1])
    m.ball("head", (7, 5.4, 5), (0, 23, 6), d, "cloth")
    m.ball("nose", (2.4, 1.6, 1.2), (0, 24.4, 8.5), BLACK, "plastic", face=[0, 0, 1])
    for s in (-1, 1):
        k = "" if s > 0 else "other "
        m.ball(k + "ear", (6, 6, 3), (s * 6.4, 31.4, 0), c, "cloth", face=[0, 0, 1])
        m.ball(k + "eye", 1.7, (s * 3, 27, 6.4), BLACK, "plastic", face=[0, 0, 1])
        m.add(k + "arm", "capsule", c, "cloth", size=[6, 14, 6], at=[s * 10.4, 13, 2], turn=[0, 0, s * 36], face=[0, 0, 1], spot=[s * 8.4, 17, 4.4])
        m.add(k + "leg", "capsule", c, "cloth", size=[7, 14, 7], at=[s * 6, 3.6, 8], turn=[90, 0, -s * 14], face=[0, 1, 0])
    m.row("seam", [[4.4, 17.2, 5.4], [5, 12, 6.4], [4, 6, 6]], (1.1, 0.25, 0.3), "#5b3a1c", "cloth", gap=1.7, face=[0, 0, 1])
    m.ball("stuffing", (3, 2.4, 2), (5, 12, 7), WHITE, "foam", face=[0, 0, 1])
    m.fault("stuffing")


@thing("necklace", "necklace|bracelet|(jewell?ery|silver|gold)?( )?chain|pendant|clasp|earrings?|jewell?ery", "#d4b04a", "table")
def necklace(m, c):
    loop = [[-3, 0.6, -13], [-14, 0.6, -9], [-17, 0.6, 1], [-8, 0.6, 9], [0, 0.6, 11], [8, 0.6, 9], [17, 0.6, 1], [14, 0.6, -9], [3, 0.6, -13]]
    m.row("chain", loop, (1.5, 0.5, 1.1), c, "chrome", gap=1.7, spot=[-15, 1, -7])
    m.ring("jump ring", 2.6, 0.5, (-4.4, 0.6, -13.4), c, "chrome")
    m.cord("clasp", [[3, 0.6, -13], [5, 0.6, -15], [3, 0.6, -16.6], [0.8, 0.6, -15], [1.6, 0.6, -13.4]], 0.8, c, "chrome", spot=[3, 1, -15.4])
    m.ball("pendant", (6, 2.2, 7.4), (0, 1.2, 15.4), "#2f7d6b", "glass")
    m.ring("pendant", (7, 8.4), 0.8, (0, 0.8, 15.4), c, "chrome")
    m.joint("clasp", out=[6, 0, -3])


@thing("wall", "(plaster|dry)?walls?|plaster(board)?|drywall|skirting( board)?|wallpaper|paint(work)?|ceiling", "#dfe3dc", "floor")
def wall_(m, c):
    m.box("wall", (56, 44, 2), (0, 24, 0), c, "paint", face=[0, 0, 1])
    m.box("skirting board", (56, 6, 2.6), (0, 3, 1), WHITE, "paint", round=0.4, face=[0, 0, 1])
    m.add("hole", "slab", "#5b5148", "foam", points=[[-3, -0.6], [-1, -2.6], [2, -2.2], [3.4, 0.4], [1, 2.6], [-2, 2]], size=[1, 0.16, 1], at=[8, 27, 1.05], turn=[90, 0, 0], round=0.02, smooth=True, face=[0, 0, 1])
    m.cord("crack", [[-20, 40, 1.05], [-17, 35, 1.05], [-18.4, 31, 1.05], [-14, 26, 1.05], [-13, 21, 1.05]], 0.35, "#5b5148", "paint", face=[0, 0, 1])
    m.add("stain", "slab", "#b8a889", "paint", points=[[-4, 0], [-2, -3], [2, -3.4], [5, 0], [2, 3], [-2, 3.4]], size=[1, 0.1, 1], at=[-6, 14, 1.05], turn=[90, 0, 0], round=0.02, smooth=True, face=[0, 0, 1])
    m.fault("hole", "crack", "stain")


@thing("floorboards", "(squeaky |creaky |loose |wooden |laminate )?(floor ?boards?|floors?|laminate|decking|planks?)", "#b07a45", "table")
def floorboards(m, c):
    for i in range(5):
        m.box("board" if i == 2 else "other boards", (56, 1.6, 7), (0, 3.4, -15 + 7.4 * i), shade(c, 1.06 if i == 2 else 0.94 + 0.03 * (i % 2)), "wood", round=0.25)
    for x in (-20, 20):
        m.box("joist", (4, 2.6, 38), (x, 1.3, 0), "#d2b384", "wood")
        m.screw("screw" if x > 0 else "other screw", (x, 4.4, 0), 1.6, 3.4)
    m.box("scratch", (9, 0.06, 0.5), (-4, 4.24, 1), "#e7d2ae", "paint", [0, 16, 0])
    m.fault("scratch")


@thing("carpet", "carpet|rug|doormat|mat|upholstery", "#8a7a92", "table")
def carpet(m, c):
    m.box("carpet", (52, 1.4, 34), (0, 0.7, 0), c, "cloth", round=0.5)
    m.box("edge", (52, 1.7, 2.2), (0, 0.85, 16.4), shade(c, 0.7), "cloth", round=0.5)
    m.add("stain", "slab", "#5e2430", "paint", points=[[-5, 0], [-3, -3.4], [1.6, -4], [5.4, -1], [4, 3], [-1, 4.2]], size=[1, 0.12, 1], at=[-4, 1.45, 0], round=0.02, smooth=True)
    m.fault("stain")


@thing("gate", "(garden )?gate|fence( panel| post)?|trellis", "#8f6a45", "outdoors")
def gate(m, c):
    for x in (-24, 24):
        m.box("post" if x > 0 else "other post", (4, 44, 4), (x, 22, 0), shade(c, 0.8), "wood", round=0.4, face=[0, 0, 1])
    for i in range(6):
        m.box("gate", (5.6, 34, 1.4), (-17.4 + 7 * i, 21, 0.6), c, "wood", round=0.3, face=[0, 0, 1])
    for y in (10, 32):
        m.box("gate", (41, 4, 1.4), (0, y, -0.8), c, "wood")
    for y, of in ((32, "top hinge"), (10, "bottom hinge")):
        m.box(of, (12, 2, 0.5), (-17, y, 1.6), BLACK, "metal", face=[0, 0, 1])
        m.cyl(of, 1.8, 4, (-22, y, 1.8), BLACK, "metal")
        m.screw("hinge screws", (-14, y, 2), 1.3, 2, (0, 0, 1))
    m.box("latch", (9, 1.8, 1), (20, 24, 2), BLACK, "metal", round=0.4, face=[0, 0, 1])
    m.joint("gate", open=([-22, 21, 1], [0, 1, 0], -60))
    m.joint("latch", out=[-5, 0, 0])


@thing("tent", "tent( pole)?|awning|canopy", "#5f8f5a", "outdoors")
def tent(m, c):
    for s in (-1, 1):
        m.add("side" if s > 0 else "other side", "slab", c, "cloth", points=[[-16.4, -18], [16.4, -18], [16.4, 18], [-16.4, 18]], size=[1, 0.3, 1], at=[s * 8.5, 14.6, 0], turn=[0, 0, -s * 58.7], round=0.05)
        for z in (-18, 18):
            m.cyl("pole" if s > 0 < z else "other poles", 0.9, 33, (s * 8.5, 14.8, z), STEEL, "metal", [0, 0, s * 31.3], face=[0, 0, 1])
    for s in (-1, 1):
        m.cord("guy rope" if s > 0 else "other guy rope", [[s * 9, 15, 18], [s * 26, 0.6, 20]], 0.4, "#e0a52a", "cloth")
        m.cyl("peg" if s > 0 else "other peg", 0.9, 5, (s * 26, 1.6, 20), STEEL, "metal", [0, 0, -s * 20])
    for s in (-1, 1):
        of = "door" if s > 0 else "other door"
        m.slab(of, [[0, -28], [s * 16.6, 0], [0, 0]], 0.3, (0, 0.4, 17.4), shade(c, 1.18), "cloth", [90, 0, 0], round=0.04, face=[0, 0, 1], spot=[s * 5, 9, 17.7])
    m.joint("door", open=([16.6, 0.4, 17.4], [-0.51, 0.86, 0], 150))
    m.row("zip", [[0, 1, 17.8], [0, 27, 17.8]], (1.3, 0.5, 0.4), "#e6c13d", "brass", gap=0.9, face=[0, 0, 1])
    m.box("slider", (1.8, 2.4, 0.8), (0, 8, 18.2), STEEL, "chrome", round=0.3, face=[0, 0, 1])
    m.joint("slider", up=[0, 9, 0])
    m.slab("tear", [(-2.6, 0), (0, -0.7), (2.6, 0), (0, 0.7)], 0.12, (8.8, 14.7, 4), "#1f2a1d", "paint", [0, 0, -58.7], round=0.02)
    m.fault("tear")


@thing("zip", "zip(per)?( pull| slider| teeth)?", "#2f4858", "table")
def zip_(m, c):
    """A zip on its own, much larger than life."""
    zipper(m, 0, -22, 21, 1, gap=6, w=2.6, at=0.45, tape=c)


@thing("hinge", "hinges?", "#b9bec4", "table")
def hinge(m, c):
    for s, of in ((-1, "leaf"), (1, "other leaf")):
        m.box(of, (13, 0.9, 24), (s * 7.6, 0.6, 0), c, "metal", round=0.25)
        for z in (-7, 0, 7):
            m.screw("leaf screws" if s < 0 else "screw" if z == 0 else "other screws", (s * 8, 1.6, z), 2.4, 3)
    for i in range(5):
        m.cyl("knuckle", 2.6, 4.6, (0, 1.5, -9.6 + 4.8 * i), shade(c, 0.9 if i % 2 else 1.1), "metal", "z", face=[0, 1, 0])
    m.cyl("pin", 1.5, 27, (0, 1.5, 0), BRASS, "brass", "z", face=[0, 1, 0], spot=[0, 1.6, 13])
    m.joint("pin", out=[0, 0, 12])
    m.joint("leaf", open=([0, 1.5, 0], [0, 0, 1], -80))


@thing("tyre", "(bike |bicycle |car )?(tyre|tire)|inner tube|puncture", "#26272a", "table")
def tyre(m, c):
    """A bicycle wheel lying on its side."""
    m.ring("tyre", 52, 4.4, (0, 2.4, 0), c, "rubber", spot=[0, 4.6, 24])
    m.ring("inner tube", 44, 2.4, (0, 2.8, 0), "#4b4f55", "rubber", spot=[0, 4, 21])
    m.ring("rim", 41, 2, (0, 2.6, 0), STEEL, "chrome")
    for i in range(9):
        a = math.radians(20 * i)
        m.cord("spokes", [[-19 * math.cos(a), 2.6, -19 * math.sin(a)], [0, 4.4, 0], [19 * math.cos(a), 2.6, 19 * math.sin(a)]], 0.3, STEEL, "metal")
    m.cyl("hub", 4.4, 6, (0, 3, 0), STEEL, "chrome")
    m.cyl("valve", 1, 4.4, (15.4, 3, 11.6), BRASS, "brass", [0, 40, 90])
    m.ball("hole", (1.4, 0.5, 1.4), (-10, 4.4, 19.4), RED, "paint")
    m.joint("tyre", up=[0, 5, 0])
    m.joint("inner tube", up=[0, 8, 0])
    m.fault("hole")


# ---------------------------------------------------------------- what the hand holds: each stands on its tip

def handle(m, of, y0, y1, d, c):
    m.cyl(of, d, y1 - y0, (0, (y0 + y1) / 2, 0), c, "rubber", taper=0.9)


@thing("pliers", "pliers|(needle[- ]nose|side cutters|wire (cutters|strippers))|nippers|tongs", "#c0392b", tool={"grip": [0, 15, 0], "thick": 4.4, "hold": "upright"})
def pliers(m, c):
    for s in (-1, 1):
        m.slab("jaw", [(s * 0.15, 0), (s * 1.0, 0), (s * 1.7, 4.6), (s * 0.15, 5.6)], 1.3, (0, 0, 0), STEEL, "metal", [-90, 0, 0], round=0.15)
        m.cord("handle", [[s * 0.8, 5.4, 0], [s * 1.9, 9, 0], [s * 2.2, 15, 0], [s * 1.9, 21, 0]], 1.7, c, "rubber")
    m.cyl("pivot", 2.6, 1.7, (0, 5.4, 0), STEEL, "metal", "z")


@thing("hex_key", "(hex|allen|torx)( |-)?(key|wrench)|radiator key|bleed key", "#4a4f56", tool={"grip": [4, 9.6, 0], "along": [1, 0, 0], "thick": 1.6, "hold": "power"})
def hex_key(m, c):
    m.cord("key", [[0, 0, 0], [0, 6, 0], [0, 8.6, 0], [0.9, 9.6, 0], [4, 9.6, 0], [15, 9.6, 0]], 1.1, c, "metal")


@thing("tweezers", "tweezers|tongs", "#c3c8cc", tool={"grip": [0, 7, 0], "hold": "pinch", "tilt": 24})
def tweezers(m, c):
    for s in (-1, 1):
        m.cord("arm", [[s * 0.12, 0, 0], [s * 0.7, 4, 0], [s * 0.9, 8, 0], [s * 0.12, 13, 0]], 0.6, c, "chrome")


@thing("knife_tool", "(utility|craft|stanley|box) (knife|cutter)|seam ripper|razor( blade)?|scalpel|blade", "#e0a52a", tool={"grip": [0, 9, 0], "thick": 2.4, "hold": "upright", "tilt": 28})
def knife_tool(m, c):
    m.slab("blade", [(-0.7, 0), (0.7, -1.6), (0.7, -5), (-0.7, -5)], 0.14, (0, 0, 0), STEEL, "chrome", [90, 0, 0], round=0.02)
    m.box("handle", (2.4, 14, 1.5), (0, 11.4, 0), c, "plastic", round=0.7)
    m.box("handle", (1, 4, 1.7), (0, 9, 0), BLACK, "rubber", round=0.3)


@thing("drill", "(power |electric |cordless )?drill|(electric|power) screwdriver|impact driver", "#2f6f8f", tool={"grip": [8, 17, 0], "along": [1, 0, 0.1], "thick": 4, "hold": "power"})
def drill(m, c):
    m.cyl("bit", 0.8, 8, (0, 4, 0), STEEL, "chrome")
    m.cyl("chuck", 3.6, 4.6, (0, 9.6, 0), BLACK, "metal", taper=1.25)
    m.cyl("body", 6.4, 12, (0, 17.6, 0), c, "plastic")
    m.box("grip", (13, 4.4, 3.8), (8, 18, 0), BLACK, "rubber", round=1.4)
    m.box("battery", (4.6, 9, 6), (16, 18, 0), c, "plastic", round=0.8)


@thing("saw", "(hand|hack|junior hack)? ?saw", "#c98a3a", tool={"grip": [15, 4.4, 0], "along": [0.3, 1, 0], "thick": 2.6, "hold": "power"})
def saw(m, c):
    m.slab("blade", [(-14, 0), (10, 0), (10, -7), (-14, -3.4)], 0.2, (0, 0.6, 0), STEEL, "chrome", [90, 0, 0], round=0.03)
    m.row("teeth", [[-14, 0.5, 0], [10, 0.5, 0]], (0.5, 0.7, 0.3), STEEL, "chrome", gap=0.8)
    m.box("handle", (7, 9, 2), (14, 4.6, 0), c, "wood", round=1)


@thing("mitre_saw", r"((sliding|compound|electric|power) )*(mit(re|er)|chop|table|circular|bench|radial arm|rip) saw( blade)?", "#3a6ea5", "table")
def mitre_saw(m, c):
    """A round blade in a head that swings down onto the table."""
    m.cyl("base", 30, 3, (0, 2, 2), "#8d949b", "metal", face=[0, 0, 1])
    m.box("base", (46, 3, 13), (0, 2, 2), "#aab1b7", "metal", round=0.5)
    m.box("fence", (44, 6, 1.6), (0, 6.4, -5), "#c5cacf", "metal", round=0.3, face=[0, 0, 1])
    m.box("arm", (5, 22, 5), (0, 13, -11), DARK, "metal", [12, 0, 0], round=0.8)
    m.cyl("blade", 25, 0.5, (0, 23, 3), "#d5dade", "chrome", "x", face=[1, 0, 0], spot=[0.4, 17, 6])
    m.row("blade", [[0, 23 + 12.6 * math.cos(a / 8), 3 + 12.6 * math.sin(a / 8)] for a in range(51)], (0.8, 1, 0.6), "#c5cacf", "chrome", closed=True, gap=1.5, face=[1, 0, 0])
    m.cyl("washer", 6, 0.6, (0.6, 23, 3), "#8d949b", "metal", "x", face=[1, 0, 0])
    m.add("bolt", "hex", "#59626a", "metal", size=[2.8, 1.8, 2.8], at=[1.8, 23, 3], turn=[0, 0, 90], face=[1, 0, 0])
    m.joint("washer", behind="bolt", out=[12, 0, 0])
    m.joint("blade", behind="washer", out=[18, 0, 0])
    m.joint("bolt", behind="guard", out=[14, 0, 0])
    m.add("guard", "dome", c, "paint", size=[27, 14, 5], at=[-0.6, 29.6, 3], face=[0, 0, 1])
    m.cyl("motor", 10, 13, (-9.4, 25, 1), c, "plastic", "x", face=[0, 0, 1])
    m.cyl("motor", 10.4, 2, (-15, 25, 1), BLACK, "plastic", "x")
    m.cord("handle", [[0, 35, 6], [0, 39, 11], [0, 35, 17], [0, 30, 15]], 2.6, BLACK, "rubber")
    m.box("trigger", (1.6, 3, 1.4), (0, 34, 13), RED, "plastic", round=0.4)
    m.cord("power cord", [[-14, 24, -4], [-16, 4, -12], [-24, 0.6, -8], [-32, 0.6, 2]], 0.9, BLACK, "rubber")
    for n in ("trigger",):
        m.joint(n, **{"with": "handle"})


@thing("file", "(nail |metal |wood )?(file|rasp)|emery board|chisel", "#8d949b", tool={"grip": [0, 18, 0], "thick": 2.4, "hold": "upright", "tilt": 40})
def file_(m, c):
    m.box("blade", (2, 14, 0.6), (0, 7, 0), c, "metal", round=0.1)
    m.cyl("handle", 2.6, 8, (0, 18, 0), "#d08a2a", "wood", taper=0.85)


@thing("spray_can", "spray paint|air(?= ?(can|spray|duster))( ?can| ?spray| ?duster)|(spray|aerosol|compressed air|duster|lubricant|silicone|wd-?40|oil spray|contact cleaner|dry lube)( ?can| ?spray| ?duster| lubricant)?|canned air|(chain |bike |silicone )?lube|lubricant|degreaser",
       "#2f62a8", tool={"grip": [0, 10, 0], "thick": 6.6, "hold": "wide", "nozzle": [-9, 21.6, 0], "spray": [-1, -0.12, 0], "stands": True})
def spray_can(m, c):
    m.cyl("can", 6.6, 17, (0, 8.6, 0), c, "metal")
    m.cyl("can", 6.7, 5, (0, 9, 0), "#e8c33a", "paint")
    m.cyl("can", 5.2, 2, (0, 18, 0), STEEL, "metal", taper=0.6)
    m.cyl("nozzle", 2.4, 2.6, (0, 20.4, 0), RED, "plastic")
    m.cord("straw", [[-1, 21, 0], [-9, 21.6, 0]], 0.4, RED, "plastic")


@thing("spray_bottle", "(cleaning|cleaner|water|window|stain|vinegar|glass|surface|fabric)( remover)? (spray|cleaner|remover)|(spray|cleaning|trigger) bottle|cleaner|disinfectant|stain remover|detergent spray",
       "#5fa8c8", tool={"grip": [0, 15, 0], "thick": 3.6, "hold": "wide", "nozzle": [-5.4, 20.4, 0], "spray": [-1, -0.1, 0], "stands": True})
def spray_bottle(m, c):
    m.cyl("bottle", 8, 12, (0, 6, 0), c, "glass", taper=0.8)
    m.cyl("bottle", 3.4, 4, (0, 13.6, 0), c, "glass")
    m.cyl("collar", 4, 2, (0, 16, 0), WHITE, "plastic")
    m.box("head", (8, 3.6, 3), (-1, 19.6, 0), WHITE, "plastic", round=1)
    m.cord("trigger", [[-3, 18, 0], [-4.4, 15.4, 0], [-3.4, 13.4, 0]], 1, RED, "plastic")
    m.cyl("nozzle", 1.8, 1, (-5.2, 20.2, 0), RED, "plastic", "x")


@thing("tape", "(duct |masking |electrical |sticky |packing |gaffer |plumber'?s |ptfe |teflon |insulating )?tape", "#9aa1a8", tool={"grip": [0, 6, 0], "thick": 3, "hold": "wide", "stands": True})
def tape(m, c):
    m.add("roll", "tube", c, "plastic", size=[12, 4.6, 12], at=[0, 6, 0], turn=[90, 0, 0], thick=2.2)
    m.add("roll", "tube", "#b98a5a", "paper", size=[7.8, 4.7, 7.8], at=[0, 6, 0], turn=[90, 0, 0], thick=0.4)
    m.band("end", [[5.8, 6, 0], [6, 2, 0], [5.4, 0.2, 0]], 4.6, 0.15, c, "plastic")


@thing("sponge", "sponge|scouring pad|scrubber|magic eraser|eraser", "#e3bd3e", tool={"grip": [0, 3, 0], "thick": 7, "hold": "flat", "stands": True})
def sponge(m, c):
    m.box("sponge", (11, 3, 7), (0, 2, 0), c, "foam", round=0.8)
    m.box("scourer", (11, 0.9, 7), (0, 0.5, 0), "#3f7d4a", "cloth", round=0.3)


@thing("toothbrush", "(old |soft )?(tooth|nail |cleaning |small |wire |scrubbing |bottle |stiff )brush", "#4a90c0", tool={"grip": [0, 13, 0], "thick": 1.6, "hold": "pinch", "tilt": 42})
def toothbrush(m, c):
    m.box("handle", (1.3, 18, 1), (0, 10.4, 0.6), c, "plastic", round=0.45)
    for x in (-0.35, 0.35):
        m.row("bristles", [[x, 0.6, -0.5], [x, 3.8, -0.5]], (0.5, 1.5, 0.5), WHITE, "cloth", gap=0.62, face=[0, 0, -1])


@thing("swab", "(cotton )?(swab|bud|q-?tip)|toothpick|skewer|cocktail stick|matchstick|chopstick|(wooden )?(stick|rod|dowel)", "#e6d3a8", tool={"grip": [0, 9, 0], "thick": 0.6, "hold": "pinch", "tilt": 30})
def swab(m, c):
    m.cyl("stick", 0.55, 13, (0, 6.8, 0), c, "wood")
    m.add("tip", "capsule", WHITE, "foam", size=[1.1, 2.4, 1.1], at=[0, 1, 0])


@thing("pry_tool", "pry(ing)? (tool|bar)|spudger|crow ?bar|plectrum|guitar pick|putty knife", "#3a7dc0", tool={"grip": [0, 11, 0], "thick": 1.8, "hold": "upright", "tilt": 34})
def pry_tool(m, c):
    m.slab("blade", [(-1.4, 0), (1.4, 0), (1, -4), (-1, -4)], 0.4, (0, 0, 0), c, "plastic", [90, 0, 0], round=0.1)
    m.box("handle", (2, 13, 0.9), (0, 10, 0), c, "plastic", round=0.4)


@thing("paperclip", "paper ?clip|(safety |sewing |straight |hair |bobby |opening )?pin|sim (tool|ejector)|hook|(coat ?hanger )?wire hook|crochet hook", "#b9bec4", tool={"grip": [0, 7, 0], "thick": 0.6, "hold": "pinch", "tilt": 18})
def paperclip(m, c):
    m.cord("wire", [[0, 0, 0], [0, 6, 0], [0, 10, 0], [1.4, 11.6, 0], [2.8, 10, 0], [2.8, 5, 0], [1.4, 3.8, 0], [0.7, 5, 0], [0.7, 8.6, 0]], 0.36, c, "chrome")


@thing("roller", "(paint |lint )?roller", "#e0a52a", tool={"grip": [0, 17, 0], "thick": 2.6, "hold": "upright", "tilt": 30})
def roller(m, c):
    m.cyl("roller", 4, 14, (0, 2, 0), WHITE, "foam", "x")
    m.cord("frame", [[7.4, 2, 0], [8.6, 2, 0], [8.6, 6, 0], [0, 8.4, 0], [0, 13, 0]], 0.7, STEEL, "chrome")
    handle(m, "handle", 12, 22, 2.6, c)


@thing("clamp", "clamp|(clothes ?)?peg|clip|vice|cable tie|zip tie|rubber band|elastic band|hair ?tie", "#30353c", tool={"grip": [0, 5, 0], "thick": 1.6, "hold": "pinch"})
def clamp(m, c):
    for s in (-1, 1):
        m.cord("arm", [[s * 0.3, 0, 0], [s * 1.1, 3, 0], [s * 0.5, 5.4, 0], [s * 1.8, 9.4, 0]], 1, c, "plastic")
    m.ring("spring", 1.8, 0.4, (0, 5.4, 0), STEEL, "chrome", [90, 0, 0])


@thing("funnel", "funnel", "#c9ced2", tool={"grip": [0, 9, 0], "thick": 6, "hold": "wide"})
def funnel(m, c):
    m.cyl("funnel", 1.6, 5, (0, 2.6, 0), c, "plastic")
    m.cyl("funnel", 2, 5, (0, 7.4, 0), c, "plastic", taper=4.6)
    m.add("funnel", "cup", c, "plastic", size=[11, 4, 11], at=[0, 11, 0])


# ---------------------------------------------------------------- small parts, larger than life

@thing("screw_part", "(wood |new |longer |small |replacement )?(screw|bolt)", STEEL, tool={"grip": [0, 6.4, 0], "hold": "pinch", "thick": 1})
def screw_part(m, c):
    m.add("screw", "screw", c, "metal", size=[3, 8, 3], at=[0, 4, 0])


@thing("nut_part", "((new|old|worn|rubber|metal|tap|faucet|flat|fibre|fiber) )*(nut|washer|o-?ring|gasket|seal|grommet|spacer|bearing)", STEEL)
def nut_part(m, c):
    m.add("ring", "tube", "#30353b" if c == STEEL else c, "rubber", size=[8, 1.8, 8], at=[0, 0.9, 0], thick=1.7)


@thing("spring_part", "spring", STEEL)
def spring_part(m, c):
    m.add("spring", "coil", c, "chrome", size=[4.4, 11, 4.4], at=[0, 5.5, 0], thick=0.5, turns=7)


@thing("patch_part", "(fabric |iron-?on |denim |repair |rubber |adhesive )?patch(es)?|fabric( scrap| piece)?|piece of (fabric|cloth)|felt( pads?)?|sticker", "#54708f")
def patch_part(m, c):
    m.slab("patch", [(-5, -5), (5, -5), (5, 5), (-5, 5)], 0.45, (0, 0.25, 0), c, "denim", round=0.15)
    for a, b in (((-4.2, -4.2), (4.2, -4.2)), ((4.2, -4.2), (4.2, 4.2)), ((4.2, 4.2), (-4.2, 4.2)), ((-4.2, 4.2), (-4.2, -4.2))):
        m.row("edge", [[a[0], 0.55, a[1]], [b[0], 0.55, b[1]]], (0.8, 0.12, 0.25), WHITE, "cloth", gap=1.2)


@thing("bucket", "bucket|pail|basin|bowl of (warm |soapy |hot )?water|(washing[- ]up )?bowl|container|tub|tray", "#3f7fae")
def bucket(m, c):
    m.add("bucket", "cup", c, "plastic", size=[21, 17, 21], at=[0, 8.5, 0])
    m.cyl("water", 17.6, 0.3, (0, 11.6, 0), "#a9d3e2", "glass")
    m.cord("handle", [[-10.2, 15.4, 0], [-8, 15.8, 8], [0, 15.8, 12], [8, 15.8, 8], [10.2, 15.4, 0]], 0.6, STEEL, "chrome")


@thing("candle", "candle", "#f1ead8", tool={"grip": [0, 6, 0], "thick": 2.6, "hold": "pinch", "stands": True})
def candle(m, c):
    m.cyl("candle", 2.8, 10, (0, 5, 0), c, "skin")
    m.cord("wick", [[0, 10, 0], [0.1, 11, 0], [0.3, 11.6, 0]], 0.25, "#3b2f22", "cloth")


# ---------------------------------------------------------------- using them

# What is fixed to what: it goes along when that opens or comes off.
FIXED = {k: {a.strip().replace(" ", "_"): b.strip().replace(" ", "_") for a, b in (x.split(">") for x in v.split(","))} for k, v in {
    "ceiling_fan": "blade screws>blades", "drawers": "handle>drawer, top handle>top drawer, bottom handle>bottom drawer", "cupboard": "handle>door", "door": "handle>door, latch>door, lock>door, handle screws>handle",
    "window": "glass>sash, seal>sash, handle>sash, other seal>other sash", "shelf": "screws>bracket, other screws>other bracket", "belt": "buckle pin>buckle", "suitcase": "wheel screw>wheel",
    "bag": "buckle>strap", "glasses": "nose pad>frame", "laptop": "cover screws>bottom cover", "phone": "speaker>screen, crack>screen, camera>back cover", "headphones": "cushion>cup, other cushion>other cup",
    "printer": "paper>paper tray", "watch": "pin>strap, other pin>other strap, glass>face, hands>face", "torch": "lens>head", "smoke_alarm": "test button>cover",
    "shower": "nozzles>shower head, limescale>shower head, nut>shower head", "toilet": "lid>seat, seat bolts>seat", "drain": "screw>cover", "mixer_tap": "limescale>aerator",
    "dishwasher": "handle>door", "fridge": "handle>door, seal>door", "oven": "handle>door, glass>door", "microwave": "handle>door", "vacuum": "hair>brush roll", "blender": "blade>blade holder, lid>jug",
    "bicycle": "saddle>seat post, saddle bolt>seat post, valve>rear wheel, cassette>rear wheel, crank>chainring, pedal>crank", "skateboard": "wheel>truck, bearing>wheel, nut>wheel, other kingpin>other truck",
    "gate": "latch>gate, top hinge>gate, bottom hinge>gate, hinge screws>gate", "hinge": "leaf screws>leaf, screw>other leaf, other screws>other leaf", "tyre": "valve>inner tube, hole>inner tube",
    "guitar": "bridge pin>string", "broom": "bristles>head, socket>head, screw>head", "jacket": "bottom stop>teeth", "office_chair": "wheels>base, base>gas lift", "book": "text>pages", "fan": "hub>blades",
}.items()}
# Where something is put that goes into it.
INSIDE = {"microwave": "inside", "oven": "rack", "fridge": "shelf", "dishwasher": "lower_rack", "washing_machine": "drum", "air_fryer": "basket", "toaster": "slot"}
# What can only be reached once something else is open or off.
BEHIND = {"fridge": {"door": "shelf, top shelf, drawer, seal"}, "dishwasher": {"door": "lower rack, upper rack, spray arm, filter"}, "oven": {"door": "rack, bulb"}, "microwave": {"door": "plate, inside"},
          "washing_machine": {"door": "door seal, drum", "flap": "filter"}, "cupboard": {"door": "shelf"}, "printer": {"lid": "cartridge, inside"}, "remote": {"battery cover": "battery, other battery, contacts"},
          "laptop": {"bottom cover": "fan, battery, memory"}, "phone": {"back cover": "battery"}, "watch": {"back cover": "battery"}, "smoke_alarm": {"cover": "battery, circuit board"}, "torch": {"end cap": "battery"},
          "fan": {"grille": "blades, hub"}, "drain": {"cover": "hair"}, "keyboard": {"key": "switch"}, "tyre": {"tyre": "inner tube, hole"}, "toilet": {"lid": "bowl, water"}}

@cache
def _made(key: str, color: str) -> tuple:
    t, m = THINGS[key], Make()
    t["make"](m, color or t["color"] or "#9aa1ab")
    joints = {n: {"with": on} for n, on in FIXED.get(key, {}).items()}
    for door, inside in BEHIND.get(key, {}).items():
        for n in inside.split(", "):
            joints.setdefault(n.replace(" ", "_"), {})["behind"] = door.replace(" ", "_")
    return *finish(m, joints, t["tool"]), m.faults


def finish(m: Make, joints: dict | None = None, tool: dict | None = None) -> tuple[list[dict], dict, dict | None]:
    """(parts, joints, how it is held) of what has been put together: on the table, in the middle, and not larger than BIG."""
    (x0, y0, z0), (x1, y1, z1) = around(m.parts)
    size, joints = max(x1 - x0, y1 - y0, z1 - z0), dict(joints or {})
    k = BIG / size if size > BIG and not tool else 1
    mid = (0, y0, 0) if tool else ((x0 + x1) / 2, y0, (z0 + z1) / 2)

    def at(v):
        return [round((a - b) * k, 3) + 0.0 for a, b in zip(v, mid, strict=True)]
    parts = []
    for p in m.parts:
        q = dict(p)
        for f in ("size",):
            if f in q:
                q[f] = [round(v * k, 3) for v in q[f]]
        for f in ("points", "hole"):
            if f in q:
                q[f] = [[round(v * k, 3) for v in xy] for xy in q[f]]
        for f in ("thick", "width", "gap", "round", "bend"):
            if f in q:
                q[f] = round(q[f] * k, 3)
        for f in ("at", "spot"):
            if f in q:
                q[f] = at(q[f])
        if "path" in q:
            q["path"] = [at(v) for v in q["path"]]
        parts.append(q)
    for n, j in m.joints.items():
        joints[n] = joints.get(n, {}) | {a: (at(v[0]), list(v[1]), v[2]) if a in ("open", "shut") and isinstance(v[0], list | tuple) else [round(x * k, 3) for x in v] if isinstance(v, list | tuple) else v for a, v in j.items()}
    return parts, joints, {a: at(v) if a in ("grip", "nozzle") else v for a, v in tool.items()} if tool else None


def make(key: str, color: str = "", about: str = "") -> tuple[list[dict], dict, dict | None]:
    """(parts, joints, how it is held if it is a tool) of a ready-made thing. ``about``: what the tutorial says; a fault that it
    doesn't mention is left out."""
    parts, joints, tool, faults = _made(key, lifted(color, 0x38) if re.fullmatch(r"#[0-9a-fA-F]{6}", color or "") else "")
    off = {f for f in faults if not (re.search(r"\bflame|\bburning\b|\blight(ing|s)? |\blit\b|\b(start|make|build|put out)\b.* fire\b", about.lower()) if f == "flames" else re.search(r"\b(open|lift|raise|close|shut|prop)\w*\b[^.;]{0,24}\bhood", about.lower()) if f == "bonnet" else None) and not any(w[:5] in about.lower() for w in f.split("_") if w not in ("loose", "part", "broken"))}
    return [dict(p) for p in parts if p["of"] not in off], joints, dict(tool) if tool else None


@cache
def in_hand(key: str) -> dict | None:
    """How a big thing is held to spray or pour with it (IN_HAND), where ``make`` puts it."""
    if key not in IN_HAND:
        return None
    m = Make()
    THINGS[key]["make"](m, THINGS[key]["color"])
    (x0, y0, z0), (x1, y1, z1) = around(m.parts)
    k = min(1, BIG / max(x1 - x0, y1 - y0, z1 - z0))
    return {a: [round((v[0] - (x0 + x1) / 2) * k, 3), round((v[1] - y0) * k, 3), round((v[2] - (z0 + z1) / 2) * k, 3)] if a in ("grip", "nozzle", "mouth") else v for a, v in IN_HAND[key].items()}


def bare(parts: list[dict], joints: dict) -> tuple[list[dict], dict, None]:
    """A plant without its pot: that is a thing of its own in this tutorial."""
    m = Make()
    m.parts = [p for p in parts if p["of"] not in ("pot", "soil")]
    return finish(m, joints)


@cache
def names(key: str) -> list[str]:
    """What its parts are called."""
    return list(dict.fromkeys(p["of"].replace("_", " ") for p in _made(key, "")[0]))


# Looks like the name of one of these things, and isn't.
NOT = re.compile(r"\b(chocolate|candy|snack|milk|juice|egg|match) ?(bar|can|carton|box)|\b(sleeping|punch) ?bag|\b(battery|ice|gel|heat) pack|\b(chopping|cutting|bread|surf|snow|skirting|dart) ?board|\bpaint ?brush|\b(rubber|elastic) band|\bwater (jug|glass)\b|"
                 r"\bpizza (cutter|wheel)|\b(paper|kitchen|dish|tea|hand|bath) towels?|\btea ?bags?|\b(plastic|freezer|sandwich|zip ?lock|bin|paper) bag|\btable ?(spoon|cloth)|\b(shoe|dish) ?rack|"
                 r"\b(drain|plumbing|plumber'?s) (snake|auger)|\bwall plugs?|\bsoldering iron|\b(hockey|glue|drum|fiddle) ?sticks?|\b(paper|chinese|sky) lantern|\btape measure|\bmeasuring tape|"
                 r"(?<!spray )\b(paint|wood|varnish|primer|filler)$")
# Words for a body, which are also words for other things: a wiper has an arm, a needle an eye, a chair legs.
OF_A_BODY = {"person", "foot", "hand", "head", "teeth", "heart", "lungs", "brain", "eyeball", "bones"}
_BEFORE = re.compile(r"(^|\b(a|an|my|your|the|his|her|their|our|on|in|of|for|to|from|and|or|with|at|both|human|bad|big|small|this|that|other|broken|bleeding|bruised|numb|cold|stiff|itchy|dirty|clean|wash|bandage|treat|massage|draw|splint)) $")
_UNIT = re.compile(r"\b(units?|systems?|machines?|sets?|kits?|models?|bod(y|ies)|surfaces?|areas?|parts?|assembl(y|ies)|insides?|outsides?|front|back|top|bottom|sides?|device|appliance|one)$")      # says nothing about what it is
# How some big things are held when they are what is sprayed or poured with. Until then they are things like any other.
IN_HAND = {
    "iron": {"grip": [-2, 14.2, 0], "along": [-1, 0, 0], "thick": 3, "hold": "power", "stands": True},
    "fire_extinguisher": {"grip": [0, 45.4, 4], "along": [0, 0, 1], "thick": 1.8, "hold": "power", "nozzle": [-21, 39.6, 0], "spray": [-1, -0.12, 0], "stands": True},
    "watering_can": {"grip": [6, 26.4, 0], "along": [1, -0.3, 0], "thick": 1.8, "hold": "power", "mouth": [-25, 26.6, 0], "stands": True},
}
# "AC unit", when the request is about the one outside
VARIANTS = {                                                          # None: a thing we don't have, for all its name
    "bin": [(r"\b(bin|rubbish|trash|garbage|waste|full|new) ?(bag|liner)s?\b", "lined_bin")],
    "cable": [(r"\bpencil\b", "pencil_lead")],
    "phone": [(r"\b(screen|glass|phone) (protector|guard)", "covered_phone")],
    "noodles": [(r"\binstant\b|\bpacket\b.*\b(noodles|ramen)", "noodle_block")],
    "car": [(r"\bhead ?(light|lamp)s?\b.*\b(bulb|unit|housing|assembly)|\bbulb\b.*\bhead ?(light|lamp)", "engine_bay")],
    "head": [(r"^(the |my |your |affected )*skin\b.*\b(splinter|cut|burn|graz|wound|sting|stung|tick|blister|thorn|wart|scrape|tattoo|bite)", "hand")],
    "person": [(r"^((\w+ )?chest|trunk)\b.*\b(lids?|drawers?|hinges?|locks?|padlock|wood\w*|toys?|treasure|storage)\b", None)],
    "radiator": [(r"\b(paraffin|kerosene|gas|propane|patio|fan|oil|space|electric|infrared|halogen|ceramic|portable|convector|wicks?|fuel) ?(heater|filled)?\b(?=.*\b(heater|wick|fuel))|\bheater\b.*\b(wick|fuel)", None)],
    "bbq": [(r"\bbee", None)],
    "toilet": [(r"\b(flapper|float|fill valve|inlet valve|flush valve|ball ?cock|s[iy]phon|overflow tube|refill tube|flush mechanism)\b|\brunning toilet|\btoilet\b.*\b(running|won'?t flush|not flush\w*|filling)\b", "toilet_cistern")],
    "exhaust_fan": [(r"\b(bathroom|shower|toilet|ceiling|loft|window)\b|\b(blades?|hub|fan guard|grille)\b", "extractor_fan")],
    "air_conditioner": [(r"^(?!.*\b(in|inside|into) (the |my |our )?((bed|living|dining|bath) ?)?(room|house|flat|office|hall)\b).*(\b(outdoor|outside|external|condensing) (ac |air ?con\w* )?(unit|coils?|ac|fan|condenser|compressor|part)\b|\b(condenser|compressor)\b|\b(ac|air ?con\w*|unit) (\w+ )?outside\b)", "outdoor_unit"), (r"\b(window|portable) (ac|air ?con\w*|unit)\b", "window_ac"),
                        (r"\b(car|vehicle|truck|van|suv)('?s)? (ac|a c|air ?-?con\w*|cooling)\b|\b(ac|air ?-?con\w*) (in|of) (my|the|a) (car|truck|van)\b", "dashboard")],
}
SPRAYS = {"hose": "hose_gun", "pressure_washer": "hose_gun"}                          # and what sprays when these are used
SMALL = {"screw_part", "nut_part", "spring_part", "patch_part"}                       # loose parts: they belong to a bigger thing if there is one


IMPLEMENT = re.compile(r"\b(tools?|puller|remover|snake|auger|opener|kit|cleaner|pick|wax loop)$")


# Names in which the words above say something else: "nail clippers" don't look like a razor. Better described by the model than drawn wrong.
MISNAMED = re.compile(r"\bpiping bags?|\bpunch(ing)? ?bags?|\b(hand|immersion|stick) blenders?|\bpopcorn (machine|maker)s?|\bbread ?(maker|machine)s?|\b(cleaning|dish ?washer|descaling|pain\w*|vitamin|aspirin|headache|denture|salt|sleeping|chlorine) tablets?|\bmake-?up brush(es)?|\b(smart|bath|sink|ear) plugs?|\bbarbed wire|\bcake stands?|\bcash registers?|\bmassage chairs?|"
                      r"\bjoysticks?|\b(door|coat|towel|candle) (rail|holder|rack)s?|\bfairy lights?|\bchristmas lights?|\bcymbals?|\btambourines?|\b(resistance|exercise) bands?|\bgenerators?|\bcontact lens cases?|\blobsters?|"
                      r"\bbath ?tubs?|\b(saxophone|trumpet|trombone|harmonica|bagpipe|tuba)s?|\bvr (headset|goggles)|\bcurling (irons?|tongs?|wands?)|\b(jigsaw )?puzzles?(?! cube)|\bplaying cards?|\bdice|\bdomino(es)?|\b(dog|cat|pet) (bed|bowl|flap)s?|"
                      r"\bvases?|\bsnow chains?|\b(pasta|egg|soda) (machine|maker|cooker)s?|\bair compressors?|\bcrochet hooks?|\bpencil sharpeners?|\bxylophones?|\binhalers?|\bpill (organi[sz]er|box)(es)?|\bcoconuts?|\bradiator hoses?|"
                      r"\bnail (clippers?|scissors)|\bclothes steamers?|\bspinning tops?|\broller ?(blade|skate)s?|\bfeather dusters?|\bhot water bottles?|\blunch ?box(es)?|\bpomegranates?|\bdumplings?|\btie rods?|\browing machines?|\bcat trees?|"
                      r"\btv stands?|\beasels?|\bweather ?vanes?|\bcompass(es)?|\bshuttlecocks?|\bhockey sticks?|\bleaf blowers?|\bstrimmers?|\b(string|weed|grass|edge) (trimmer|cutter|whacker|eater)s?|\b(ant|fly) traps?|\bgarage (door )?openers?")


# What only looks a little like a ready-made thing. It isn't one of its names above, and it isn't one either when the model says so (planner.alike).
UNLIKE = {k: re.compile(rf"\b({v})(s|es)?\b") for k, v in {
    "candle": "soap|wax|crayon|chalk|(lip )?balm", "funnel": "syringe|pipette", "plate": "figurine|ornament|vase", "pry_tool": "card", "sim_card": "(credit|bank|gift|id|debit) card|passport",
    "puppet": "snow ?man|snow ?men|scare ?crow|origami", "envelope": "calendar|poster|map|bookmark"}.items()}


def unlike(key: str, name: str) -> bool:
    """Is this name one that the ready-made thing must not stand for? Soap is no candle, whatever its form."""
    return key in UNLIKE and bool(UNLIKE[key].search(name.lower().replace("_", " ")))


def find(name: str) -> str | None:
    """The ready-made thing a name stands for: the longest match wins, so "bicycle chain" is a bicycle and "smoke alarm" no alarm clock."""
    n = re.sub(r"[^a-z0-9' -]", " ", name.lower()).strip()
    if MISNAMED.search(n):
        return None
    if " " in n and (key := called(n)):
        return key
    if NOT.search(n):
        return None
    best, size, tail = None, 0, ""
    for key, t in THINGS.items():
        for m in t["names"].finditer(n):
            if key in OF_A_BODY and m.start() and not _BEFORE.search(n[:m.start()]):
                continue
            got = len(m[0]) + (2 if m.end() == len(n) else 0)          # the last word says what it is
            if got > size:
                best, size, tail = key, got, n[m.end():].strip()
    if best and IMPLEMENT.search(n) and not THINGS[best]["tool"] and not re.search(rf"(?:{THINGS[best]['names'].pattern})$", n):
        return None                                                    # a drain tool is not a drain
    if tail and not re.match(r"(of|for|on|in|from|with|to|at|under|behind|inside|and|that|which)\b", tail) and not _UNIT.search(tail) and not match(names(best), tail, sure=True):
        return None                                                    # a cup holder is not a cup, a bicycle chain is on the bicycle
    return best


def called(name: str) -> str | None:
    """The thing that has exactly this name, not only a word of it."""
    return next((k for k, t in THINGS.items() if t["names"].fullmatch(name)), None) if name else None


def in_full(name: str, text: str) -> str:
    """What the request calls it: "fan", after "my ceiling fan wobbles", is the ceiling fan."""
    n, own = re.sub(r"[^a-z0-9' -]", " ", text.lower()), name.lower().strip()
    full = [m[0] for t in THINGS.values() for m in t["names"].finditer(n) if m[0].endswith(" " + own)]
    return max(full, key=len, default=name)


def mentioned(text: str) -> list[str]:
    """The things a request is about, tools and loose parts aside: "the zip on my jacket is stuck" is about a jacket and a zip."""
    n, found = re.sub(r"[^a-z0-9' -]", " ", text.lower()), []
    n = MISNAMED.sub(lambda m: " " * len(m[0]), n)
    if NOT.search(n):
        return []
    for key, t in THINGS.items():
        if key not in SMALL and not t["tool"]:
            found += [(m.start(), m.end(), key) for m in t["names"].finditer(n) if key not in OF_A_BODY or not m.start() or _BEFORE.search(n[:m.start()])]
    found.sort(key=lambda f: f[0] - f[1])
    kept = []
    for a, b, key in found:
        if all(b <= c or a >= d for c, d, _ in kept) and key not in [k for *_, k in kept]:
            kept.append((a, b, key))
    kept.sort()
    said = {key: n[a:b] for a, b, key in kept}
    return [k for k in said if not any(match(names(o), said[k], sure=True) and not match(names(k), said[o], sure=True) for o in said if o != k)]      # a jacket has a zip


# ---------------------------------------------------------------- which part is meant

ALSO = {w: v.split() for line in """cylinder piston strut: lift
panel housing casing shell case plate: cover case body panel
lid cap: cover cap lid
flap hatch: flap cover lid
cover: cap lid flap panel
knob dial: handle dial knob
thermostat: dial display thermostat
cord lead wire flex: cable cord lead wires
cable: cord lead wire
line tubing pipework: pipe hose tube
pipe: hose tube
hose: pipe tube
fin: coil coils fins
vane slat: vent louvre slats
lever grip: handle lever
track rail slide guide glide: runners rail
puller pull tab: slider
zipper zip: zip teeth slider
pad earpad: cushion pads
jet hole: nozzles
scale deposit buildup calcium mineral: limescale
ring gasket seal oring rubber: washer seal
pole shaft tube: shaft pole
castor caster roller: wheel wheels
pane: glass
display: screen
temple: arm
panelling plank: board
brushroll beater: roll
usb port socket: port
bolt nut: screw nut bolt
screw: bolt
tear rip split: tear hole
mark spot spill: stain mark
foot: leg feet
cushion: seat
blade: blades
bristle: bristles
stopper: stop
elbow bend: trap
mesh aerator filter screen: aerator filter
page sheet: page
jam: jammed
tank reservoir: tank cistern
gear: cassette derailleur
grille guard: grille
hub: motor
canopy: ceiling plate
hood: bonnet
downrod: rod
heater: panel
interior inside exterior outside surface: body wall
button: switch button
element: base""".splitlines() for w in line.split(":")[0].split() for v in [line.split(":")[1]]}
_SKIP = {"the", "a", "an", "old", "new", "loose", "broken", "my", "your", "its", "whole", "spare", "replacement", "main", "part", "piece", "small", "metal", "plastic", "both", "all", "two", "each"}


def _one(w: str) -> str:
    return w[:-3] + "y" if len(w) > 4 and w.endswith("ies") else w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w


def match(parts: list[str], text: str, sure: bool = False) -> str | None:
    """Which of these parts a name means: "gas cylinder" is the gas lift. ``sure``: only if its last word, what it is, fits."""
    said = [_one(w) for w in re.findall(r"[a-z]+", re.sub(r"\b(of|for|with|in|on|from|at|to)\b.*|(?<=\bfilter) (cap|plug|housing|unit|basket|cartridge)\b", "", str(text).lower().replace("_", " "))) if w not in _SKIP]
    if not said:
        return None
    if sure and len(said) > 1 and "battery" in said and not any("battery" in n for n in parts):
        return None                                                    # a battery's cover is no fuel cap
    best, most = None, 0.0
    for name in parts:
        own = [_one(w) for w in name.replace("_", " ").split()]
        score = 0.0 if any(w == said[-1] or w in ALSO.get(said[-1], ()) or _one(w) in map(_one, ALSO.get(said[-1], ())) for w in own) else -0.6          # a "filter cover" is a cover before it is a filter
        for w in said:
            last = 2 if w == said[-1] else 1
            if w in own:
                score += last * (1.5 if w == own[-1] else 1)
            elif any(_one(x) in own for x in ALSO.get(w, ())):
                score += last * 0.8
            elif w == said[-1] and sure:
                score = -9
        score -= 0.1 * len(own) + (0.8 if own[0] == "other" and not re.search(r"\b(other|second|remaining|rest)\b", text.lower()) else 0)
        if score > 0 and name.replace("_", " ") == str(text).lower().replace("_", " ").strip():
            score += 0.05                                              # "key" is one of them, "keys" is all
        if score > most + 1e-6:
            best, most = name, score
    return best if most > (1.2 if sure else 0.5) else None


def spoken(parts: list[str], say: str) -> str | None:
    """The part a sentence is about: the first one it names, in full if it can ("loosen the hinge screws" is not about the hinge)."""
    text, found = re.sub(r"\b(wall|power|mains|electrical) (outlet|socket|plug)s?\b", "power socket", say.lower()), []
    for name in parts:
        own = name.replace("_", " ").split()
        if own[0] == "other" and not re.search(r"\bother\b", text):
            continue
        for words, full in ((own, 1), (own[-1:], 0)):
            m = re.search(r"\b" + r"[ -]?".join(re.escape(_one(w).removesuffix("y")) + (r"(?:ys?|ies)" if _one(w).endswith("y") else r"(?:s|es)?") for w in words) + r"\b", text)
            if m:
                found.append((m.start(), -m.end(), -full, m[0].split()[-1] != own[-1], len(own), name))
                break
    found = [f for f in found if not any(g[0] <= f[0] and g[1] <= f[1] and g[:2] != f[:2] for g in found)]       # "hinge" in "hinge screws"
    return min(found)[-1] if found else None                                 # the same words can end two names: the plainest is meant


FASTENER = re.compile(r"(^|_)(screws?|bolts?|nuts?|kingpin)$")


def fasteners(parts: list[str], joints: dict, name: str) -> str | None:
    """What holds this part on: "unscrew the bottom cover" is about the cover's screws."""
    mine = [n for n in parts if FASTENER.search(n)]
    if name in mine:
        return name
    return next((n for n in mine if joints.get(n, {}).get("with") == name), None) or next((n for n in mine if set(n.split("_")) & {_one(w) for w in name.split("_")} | set(n.split("_")) & set(name.split("_"))), None)


# ---------------------------------------------------------------- dirt

DIRT = {"dust": "#a49d92", "debris": "#8b7355", "dirt": "#7a5f43", "mud": "#6b4f35", "crumb": "#b98a4e", "rust": "#9c5a2b", "glue": "#d9cfa6", "adhesive": "#d9cfa6", "residue": "#cfc6ae", "grime": "#5f5140",
        "grease": "#6a5330", "limescale": "#eceee6", "scale": "#eceee6", "mould": "#4c5a46", "mold": "#4c5a46", "wax": "#efe6cf", "gum": "#e6a3b4", "lint": "#b9b4c4", "hair": "#4a3626", "fluff": "#b9b4c4",
        "soap": "#e4e9dc", "corrosion": "#8fb5a0", "leaf": "#6f7f3a", "leaves": "#6f7f3a", "clog": "#5a4a3a", "blockage": "#5a4a3a", "gunk": "#5a4a3a", "sticker": "#e8e2c8", "paint": "#e6e2d8", "sealant": "#e9ebe6", "grout": "#cfcac0",
        "sand": "#cbb27c", "stain": "#7a4a2c"}
FILTH = re.compile(rf"\b({'|'.join(DIRT)})(s|es)?\b")


def dirt(parts: list[dict], name: str, kind: str) -> list[dict]:
    """A few bits of dust (glue, rust, hair) lying on a part, for a step to take away."""
    p = max((q for q in parts if q["of"] == name), key=lambda q: math.prod(q.get("size", [1, 1, 1])), default=None)
    if p is None:
        return []
    (x0, y0, z0), (x1, y1, z1) = around([p])
    n = p.get("face", [0, 1, 0])
    k = max(range(3), key=lambda i: abs(n[i]))
    lo, hi, a, b = [x0, y0, z0], [x1, y1, z1], (k + 1) % 3, (k + 2) % 3
    word = FILTH.search(kind.replace("_", " "))
    color, out = DIRT[word[1]] if word else "#8b7355", []
    big = min(2.4, max(0.5, 0.16 * min(hi[a] - lo[a], hi[b] - lo[b]) + 0.3))
    for i, (u, v, s) in enumerate(((-0.24, 0.1, 1), (0.05, -0.2, 0.8), (0.26, 0.14, 1.1), (-0.05, 0.24, 0.7), (0.14, -0.02, 0.9), (-0.3, -0.18, 0.6), (0.3, -0.24, 0.7))):
        at = [0.0, 0.0, 0.0]
        at[k] = hi[k] if n[k] > 0 else lo[k]
        at[a], at[b] = (lo[a] + hi[a]) / 2 + u * (hi[a] - lo[a]), (lo[b] + hi[b]) / 2 + v * (hi[b] - lo[b])
        size = [big * s] * 3
        size[k] = 0.3 * big * s
        out.append({"id": f"{kind}_{i + 1}", "of": kind, "form": "ball", "size": [round(x, 2) for x in size], "at": [round(x, 2) for x in at], "turn": [0, 0, 0], "color": color, "finish": "cloth", "face": list(n)})
    return out


def wrapping(parts: list[dict], n: int, done: int, color: str, finish: str = "cloth") -> list[dict]:
    """Two turns of a bandage, tape or cord round a part, across its longest piece; ``done``: how many are there already."""
    def bulk(p):
        lo, hi = extent(p)
        return math.prod(max(0.3, b - a) for a, b in zip(lo, hi, strict=True))
    p = max(parts, key=bulk)
    if "path" in p:
        a, b = p["path"][0], p["path"][-1]
        long, mid = max(0.1, math.dist(a, b)), [(x + y) / 2 for x, y in zip(a, b, strict=True)]
        axis = [(y - x) / long for x, y in zip(a, b, strict=True)]
        side = [0.0, 0.0, 1.0] if abs(axis[2]) < 0.9 else [1.0, 0.0, 0.0]
        u = _unit(_cross(axis, side))
        v, ru, rv = _cross(axis, u), 0.6 * max(p.get("thick", 1), p.get("width", 0)), 0.6 * p.get("thick", 1)
    else:
        size, r, mid = p.get("size", [1, 1, 1]), matrix(p.get("turn")), p["at"]
        k = max(range(3), key=lambda i: size[i])
        i, j = [q for q in range(3) if q != k]
        axis, u, v = ([r[row][q] for row in range(3)] for q in (k, i, j))
        long, ru, rv = size[k], 0.53 * size[i] + 0.15, 0.53 * size[j] + 0.15
    wide = min(5.0, max(0.8, 0.22 * long))
    out = []
    for t in range(2):
        at = (((done + t) * 0.62 * wide) % max(0.1, 0.62 * long - wide)) - (0.31 * long - 0.5 * wide)
        more = 1.03 + 0.015 * ((done + t) % 4)
        lie = mul([[x, a, y] for x, a, y in zip(u, axis, v, strict=True)], rot((0, 0, 1), 9 * (-1) ** (done + t)))              # each turn leans the other way
        out.append({"id": f"wrap_{n}_{t + 1}", "of": "wrap", "form": "tube", "size": [round(2 * more * ru, 3), round(wide, 3), round(2 * more * rv, 3)], "thick": 0.35, "at": [round(m + a * at, 3) for m, a in zip(mid, axis, strict=True)],
                    "turn": euler(lie), "color": shade(color, 1 - 0.06 * ((done + t) % 3)), "finish": finish})
    return out


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def _unit(a):
    d = math.sqrt(sum(x * x for x in a)) or 1.0
    return [x / d for x in a]


STRANDS = ["left_strand", "middle_strand", "right_strand"]


def plait(parts: list[dict], crossings: list[str], apart: bool = False, tied: bool = False) -> list[dict]:
    """Three strands after some crossings of a plait: "right" lays the right-hand strand over the one in the middle. What is not plaited yet hangs loose."""
    mine = {s: [p for p in parts if p["of"] == s] for s in STRANDS}
    if not all(mine.values()):
        return []
    top, low = max(p["path"][0][1] for v in mine.values() for p in v), min(p["path"][-1][1] for v in mine.values() for p in v)
    z = max(q[2] for v in mine.values() for p in v for q in p["path"])
    y0, n = top - 4.5, len(crossings)
    h = min(3.7, (y0 - low - 2.5) / max(1, n))
    lane, trail = {s: i - 1 for i, s in enumerate(STRANDS)}, {s: [[i - 1, y0, 0.0]] for i, s in enumerate(STRANDS)}
    for i, side in enumerate(crossings):
        x = -1 if side == "left" else 1
        over, under = next(s for s, v in lane.items() if v == x), next(s for s, v in lane.items() if v == 0)
        lane[over], lane[under] = 0, x
        y = y0 - h * i
        for s, up in ((over, 1.9), (under, -0.5)):
            trail[s] += [[0.5 * x, y - 0.5 * h, up], [lane[s], y - h, 0.4 if s == over else 0.0]]
    end = y0 - h * n
    gap, out = 2.9 if n else 5.0, []
    for s, own in mine.items():
        for i, p in enumerate(own):
            off = (i - (len(own) - 1) / 2)
            path = [[round(0.62 * p["path"][0][0], 3), top, round(p["path"][0][2], 3)]]
            path += [[round(gap * x + off * 1.05, 3), round(y, 3), round(z + up, 3)] for x, y, up in trail[s]]
            loose = 0.0 if tied else max(0.0, end - low - 1)
            spread = (9.5 if apart else 6.5) * min(1.0, loose / 12)
            for k in (0.5, 1.0):
                if loose > 1:
                    path.append([round((gap + (spread - gap) * k if spread > gap else gap) * lane[s] + off * (1.05 + 0.7 * k), 3), round(end - loose * k, 3), round(z - 0.6 * k, 3)])
            if loose <= 1:
                path.append([round(0.5 * lane[s] + 0.4 * off, 3), round(end - 3, 3), round(z, 3)])
            out.append({**p, "path": path[:24]})
    if tied:
        out.append({"id": "hair_tie", "of": "hair_tie", "form": "ring", "size": [5.6, 1.5, 4.4], "at": [0, round(end - 0.6, 3), round(z + 0.2, 3)], "turn": [0, 0, 0], "color": "#c0304a", "finish": "cloth"})
    return out


def stitches(parts: list[dict], n: int) -> dict:
    """A seam sewn round a part, on the side it faces."""
    (x0, y0, z0), (x1, y1, z1) = around(parts)
    face = parts[0].get("face", [0, 1, 0])
    k = max(range(3), key=lambda i: abs(face[i]))
    lo, hi, a, b = [x0, y0, z0], [x1, y1, z1], (k + 1) % 3, (k + 2) % 3
    ends, path = [(max(1.0, 0.56 * (hi[i] - lo[i]))) for i in (a, b)], []
    for i in range(24):
        t = 2 * math.pi * i / 24
        c, s = math.cos(t), math.sin(t)
        v = [0.0, 0.0, 0.0]
        v[k] = (hi[k] + 0.1) if face[k] > 0 else lo[k] - 0.1
        v[a] = (lo[a] + hi[a]) / 2 + ends[0] * math.copysign(abs(c) ** 0.6, c)
        v[b] = (lo[b] + hi[b]) / 2 + ends[1] * math.copysign(abs(s) ** 0.6, s)
        path.append([round(x, 2) for x in v])
    return {"id": f"stitches_{n + 1}", "of": "stitches", "form": "row", "path": [*path, path[0]], "size": [0.9, 0.2, 0.3], "gap": 1.3, "color": WHITE, "finish": "cloth"}


# the rest of the things, by where they are found; each registers its own (they need what is defined above)
from . import things_home, things_more, things_new, things_out, things_people, things_play  # noqa: F401
from .things_daily import FOOD as DAILY  # noqa: E402
from .things_daily import PRODUCE, chopped, giftwrap, peel  # noqa: F401
from .things_food import FOOD as COOKED  # noqa: E402

FOOD = COOKED | DAILY | {"fruit", "noodle_block", "ice_cubes", "glass_jar", "pot_lid"}
