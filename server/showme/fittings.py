"""What sits on the sides of things: panels, filters, grilles, coils, screens, knobs, cables.

An air conditioner, a router and a coffee machine are different boxes with the same fittings on them. Each function here draws one,
``w`` wide and ``h`` high, with its middle at the origin of the side it is on (Make.on): x to the right, y up and z out of it, as
that side is seen. It also says how the thing moves: a door swings about its hinges, a filter slides out, a dial turns.
The ready-made things are made with these, and so is whatever a model describes in words (kinds.py).
"""
from __future__ import annotations

import math

from .moves import euler, mul, rot

OUT = [0, 0, 1]
STEEL, DARK, BLACK, WHITE, COPPER, BRASS, RED = "#b9bec4", "#3a3f46", "#1f2226", "#f2f2ee", "#c46f45", "#c99a45", "#c0392b"
HINGED = {"left": lambda w, h: ([-w / 2, 0, 0], [0, 1, 0], -105), "right": lambda w, h: ([w / 2, 0, 0], [0, 1, 0], 105),
          "top": lambda w, h: ([0, h / 2, 0], [1, 0, 0], -88), "bottom": lambda w, h: ([0, -h / 2, 0], [1, 0, 0], 88)}


def tint(color: str, k: float) -> str:
    """Darker (k < 1) or lighter."""
    v = [int(color[i:i + 2], 16) for i in (1, 3, 5)]
    v = [x * k for x in v] if k <= 1 else [x + (255 - x) * (k - 1) for x in v]
    return "#" + "".join(f"{round(min(255, max(0, x))):02x}" for x in v)


def dark(color: str) -> bool:
    return sum(int(color[i:i + 2], 16) * k for i, k in ((1, 0.3), (3, 0.59), (5, 0.11))) < 110


# ---------------------------------------------------------------- what covers something

def panel(m, of, w, h, c, thick=None, hinge=None, finish="paint", z=0.0, soft=0.5, deg=None):
    t = thick or min(1.6, max(0.4, 0.06 * min(w, h)))
    m.box(of, (w, h, t), (0, 0, z + t / 2), c, finish, round=min(soft, t * 0.45), face=OUT)
    if hinge:
        about, axis, by = HINGED[hinge](w, h)
        m.joint(of, open=(about, axis, math.copysign(deg, by) if deg else by))
    return z + t


def recess(m, of, w, h, z=0.02, color="#23272c"):
    m.box(of, (w, h, 0.1), (0, 0, z), color, "paint", face=OUT)


def door(m, of, w, h, c, hinge="left", glass=False, handle=None, z=0.0, finish="paint"):
    t = panel(m, of, w, h, c, min(2.2, max(0.6, 0.06 * min(w, h))), hinge, finish, z)
    if glass:
        m.box(of, (w * 0.76, h * 0.72, 0.3), (0, 0, t + 0.05), "#20262c", "glass", face=OUT)
    if handle:
        x = {"left": w / 2 - 0.08 * w - 0.5, "right": 0.08 * w + 0.5 - w / 2}.get(hinge, 0)
        y = {"top": -h / 2 + 0.12 * h, "bottom": h / 2 - 0.12 * h}.get(hinge, 0)
        with m.on("front", (x, y, t)):
            bar(m, handle, min(0.4 * w, 14) if hinge in ("top", "bottom") else 1, 1 if hinge in ("top", "bottom") else min(0.4 * h, 14), STEEL)
        m.joint(handle, **{"with": of.replace(" ", "_")})


def drawer(m, of, w, h, c, deep=12.0, grip=True, z=0.0):
    t = min(1.4, max(0.5, 0.1 * h))
    m.box(of, (w, h, t), (0, 0, z + t / 2), c, "paint", round=0.3, face=OUT)
    m.box(of, (w * 0.94, h * 0.8, deep), (0, 0, z - deep / 2), tint(c, 0.86), "plastic", face=OUT)
    if grip:
        m.box(of, (min(w * 0.4, 9), max(0.5, 0.1 * h), 0.8), (0, 0.2 * h, z + t + 0.4), tint(c, 0.62) if not dark(c) else STEEL, "metal", round=0.3, face=OUT)
    m.joint(of, out=[0, 0, 0.7 * deep])


def lid(m, of, w, h, c, thick=1.4, z=0.0, knob=False):
    """On top of something: hinged at the back, which is up as that side is seen."""
    m.box(of, (w, h, thick), (0, 0, z + thick / 2), c, "plastic", round=min(0.7, thick * 0.45), face=OUT)
    if knob:
        m.cyl(of, 0.12 * w + 1.6, 1.8, (0, 0, z + thick + 0.9), tint(c, 0.6), "plastic", "z", face=OUT)
    m.joint(of, open=([0, h / 2, z], [1, 0, 0], -80))


def round_lid(m, of, d, c, thick=1.6, z=0.0, knob=True, finish="plastic"):
    m.cyl(of, d, thick, (0, 0, z + thick / 2), c, finish, "z", face=OUT)
    if knob:
        m.cyl(of, 0.2 * d, 0.14 * d, (0, 0, z + thick + 0.07 * d), tint(c, 0.6) if not dark(c) else STEEL, "plastic", "z", face=OUT)


# ---------------------------------------------------------------- what air and water go through

def mesh(m, of, w, h, c="#5f86a8", frame=None, z=0.0, thick=0.9, up=False):
    """A filter: a frame with fine cloth in it."""
    e, f = max(0.4, 0.05 * min(w, h)), frame or tint(c, 0.7)
    m.box(of, (w - e, h - e, thick * 0.3), (0, 0, z + thick / 2), tint(c, 1.5), "cloth", face=OUT)
    for y in (-1, 1):
        m.box(of, (w, e, thick), (0, y * (h - e) / 2, z + thick / 2), f, "plastic", face=OUT)
    for x in (-1, 0, 1):
        m.box(of, (e, h - 2 * e, thick), (x * (w - e) / 2, 0, z + thick / 2), f, "plastic", face=OUT)
    m.row(of, [[0, -h / 2 + e, z + thick * 0.7], [0, h / 2 - e, z + thick * 0.7]], (0.12, 0.12, w - e), tint(c, 0.8), "plastic", gap=max(0.45, h / 22), face=OUT)
    m.joint(of, out=[0, 0.8 * h, 1.5] if up else [0, 0, max(6.0, 0.6 * h)])


def pleats(m, of, w, h, c="#e8e4d6", frame="#8d949b", z=0.0, thick=1.8):
    """A pleated paper filter: a car's, an air purifier's."""
    m.box(of, (w, h, thick * 0.6), (0, 0, z + thick * 0.3), tint(c, 0.8), "paper", face=OUT)
    m.row(of, [[-w / 2 + 0.6, 0, z + thick * 0.7], [w / 2 - 0.6, 0, z + thick * 0.7]], (max(0.2, w / 70), thick * 0.6, h * 0.92), c, "paper", gap=max(0.45, w / 30), face=OUT)
    for x, y, a, b in ((0, h / 2, w, 0.8), (0, -h / 2, w, 0.8), (w / 2, 0, 0.8, h), (-w / 2, 0, 0.8, h)):
        m.box(of, (a, b, thick), (x, y, z + thick / 2), frame, "plastic", face=OUT)
    m.joint(of, out=[0, 0, max(6.0, 0.5 * h)])


def grille(m, of, w, h, c=DARK, bars="h", gap=None, z=0.0, back=True):
    """Bars over a dark hole."""
    if back:
        recess(m, of, w, h, z)
    n, t = gap or max(0.7, 0.075 * (h if bars == "h" else w)), 0.42
    path = [[0, -h / 2 + n / 2, z + 0.4], [0, h / 2 - n / 2, z + 0.4]] if bars == "h" else [[-w / 2 + n / 2, 0, z + 0.4], [w / 2 - n / 2, 0, z + 0.4]]
    m.row(of, path, (n * t, 0.6, w if bars == "h" else h), c, "plastic", gap=n, face=OUT)


def round_grille(m, of, d, c=DARK, z=0.0, rings=4, spokes=8):
    for i in range(1, rings + 1):
        m.ring(of, d * i / rings, 0.4, (0, 0, z), c, "metal", [90, 0, 0], face=OUT, spot=[0, -d * 0.3, z + 0.3])
    for i in range(spokes // 2):
        a = math.pi * i / (spokes // 2)
        m.cord(of, [[-d / 2 * math.cos(a), -d / 2 * math.sin(a), z], [d / 2 * math.cos(a), d / 2 * math.sin(a), z]], 0.35, c, "metal", face=OUT)


def louvre(m, of, w, h, c, slats=1, z=0.0, tilt=28):
    """Flaps that steer the air; they swing."""
    each = h / slats
    for i in range(slats):
        m.box(of, (w, each * 0.92, 0.5), (0, (i - (slats - 1) / 2) * each, z + 0.8), c, "plastic", [tilt, 0, 0], round=0.2, face=OUT)
    m.joint(of, open=([0, 0, z + 0.8], [1, 0, 0], 50), turned=40)


def coil(m, of, w, h, z=0.0, c="#aeb9bf", bends=True):
    """The fins of a heat exchanger, with the copper bends at one end."""
    m.box(of, (w, h, 0.8), (0, 0, z + 0.4), tint(c, 0.6), "metal", face=OUT)
    m.row(of, [[-w / 2 + 0.2, 0, z + 1.1], [w / 2 - 0.2, 0, z + 1.1]], (max(0.16, w / 260), 0.7, h * 0.98), c, "metal", gap=max(0.4, w / 95), face=OUT)
    for i in range(max(2, min(5, round(h / 3))) if bends else 0):
        y = -h / 2 + h * (i + 0.5) / max(2, min(5, round(h / 3)))
        m.ring(of, 1.7, 0.6, (w / 2 + 0.3, y, z + 0.8), COPPER, "metal", [90, 0, 0])


def blades(m, of, d, c=DARK, n=5, z=0.0, hub=None):
    """A fan seen from the front."""
    m.cyl(of, d * 0.24, 1.6, (0, 0, z + 0.9), hub or tint(c, 0.7), "plastic", "z", face=OUT)
    for i in range(n):
        a = 360 / n * i
        x, y = math.cos(math.radians(a)), math.sin(math.radians(a))
        m.cyl(of, (d * 0.36, d * 0.22), 0.35, (x * d * 0.29, y * d * 0.29, z + 0.7), c, "plastic", _blade(a), face=OUT)
    m.joint(of, turned=70)


def _blade(a):
    return euler(mul(mul(rot((0, 0, 1), a), rot((1, 0, 0), 22)), rot((1, 0, 0), 90)))


def slot(m, of, w, h, z=0.0):
    recess(m, of, w, h, z + 0.05)


def hole(m, of, d, z=0.0):
    m.cyl(of, d, 0.12, (0, 0, z + 0.05), "#17191c", "paint", "z", face=OUT)


def spout(m, of, reach, c=STEEL, thick=2.0, finish="chrome", drop=None):
    m.cord(of, [[0, 0, 0], [0, 0.6, reach * 0.5], [0, 0.4, reach * 0.85], [0, -(drop or reach * 0.4), reach]], thick, c, finish, face=OUT, spot=[0, -(drop or reach * 0.4), reach])


def hose(m, of, path, thick=1.6, c="#8d949b", finish="plastic", ribs=False):
    m.cord(of, path, thick, c, finish)
    if ribs:
        m.row(of, path, (0.35, thick * 1.12, thick * 1.12), tint(c, 0.85), finish, gap=0.9, piece=None)


def cable(m, of, path, c="#2b2f35", thick=0.6, plug=True):
    """A lead with its plug at the end of the path."""
    m.cord(of, path, thick, c, "rubber")
    if plug:
        (a, b), k = path[-2:], 1
        d = [y - x for x, y in zip(a, b, strict=True)]
        k = math.hypot(*d) or 1
        x, y, z = (p + 1.6 * q / k for p, q in zip(b, d, strict=True))
        m.box(of, (3, 2, 2.4), (x, max(y, 1.0), z), c, "plastic", round=0.5)


# ---------------------------------------------------------------- what is read or operated

def screen(m, of, w, h, words="", z=0.0, c="#2d6b86", frame=None, lit=True):
    if frame:
        m.box(of, (w + 1.2, h + 1.2, 0.6), (0, 0, z + 0.3), frame, "plastic", round=0.25, face=OUT)
        z += 0.6
    m.box(of, (w, h, 0.24), (0, 0, z + 0.12), c, "screen" if lit else "glass", face=OUT)
    if words:
        m.text(of, words, (w * 0.8, h * 0.7), (0, 0, z + 0.26), "#10222b", "#b8f1ff")


def button(m, of, d, c, z=0.0, n=1, gap=None, words="", square=False):
    for i in range(n):
        x = (i - (n - 1) / 2) * (gap or 1.7 * d)
        if square:
            m.box(of, (d * 1.3, d * 0.9, 0.7), (x, 0, z + 0.35), c, "plastic", round=0.25, face=OUT)
        else:
            m.cyl(of, d, 0.8, (x, 0, z + 0.4), c, "plastic", "z", face=OUT)
    if words:
        m.text(of, words, (d * 0.8, d * 0.6), (0, 0, z + 0.82), c, WHITE if dark(c) else DARK)


def switch(m, of, w, h, c=WHITE, z=0.0):
    """A rocker switch in its frame."""
    m.box(of, (w * 0.62, h * 0.7, 1.0), (0, 0, z + 0.4), tint(c, 1.3), "plastic", [7, 0, 0], round=0.25, face=OUT)
    m.box(of, (w, h, 0.4), (0, 0, z + 0.2), tint(c, 0.88), "plastic", round=0.15, face=OUT)
    m.joint(of, turned=12)


def knob(m, of, d, c=DARK, z=0.0, long=None):
    t = long or max(0.8, 0.45 * d)
    m.cyl(of, d, t, (0, 0, z + t / 2), c, "plastic", "z", face=OUT)
    m.cyl(of, d * 1.16, 0.3, (0, 0, z + 0.15), tint(c, 0.7), "plastic", "z", face=OUT)
    m.box(of, (d * 0.12, d * 0.42, 0.14), (0, d * 0.24, z + t + 0.04), WHITE if dark(c) else RED, "paint", face=OUT)
    m.joint(of, turned=100)


def cap(m, of, d, c=DARK, z=0.0, long=None, words="", ribs=True):
    """A screw cap, from above or from the front."""
    t = long or max(1.0, 0.5 * d)
    m.cyl(of, d, t, (0, 0, z + t / 2), c, "plastic", "z", face=OUT)
    if ribs:
        m.row(of, [[d / 2 * math.cos(math.radians(a)), d / 2 * math.sin(math.radians(a)), z + t / 2] for a in range(0, 360, 18)], (d * 0.05, t * 0.8, d * 0.05), tint(c, 0.75), "plastic", closed=True, gap=d * 0.13, face=OUT)
    if words:
        m.text(of, words, (d * 0.74, d * 0.42), (0, 0, z + t + 0.02), c, WHITE if dark(c) else DARK)
    m.joint(of, turned=120)


def bar(m, of, w, h, c=STEEL, out=2.0, thick=None, finish="chrome"):
    """A handle to pull: lying if it is wider than high."""
    t, wide = thick or max(0.5, 0.09 * max(w, h)), w >= h
    a = [[-w / 2, 0, 0], [-w / 2, 0, out], [w / 2, 0, out], [w / 2, 0, 0]] if wide else [[0, -h / 2, 0], [0, -h / 2, out], [0, h / 2, out], [0, h / 2, 0]]
    m.cord(of, a, t, c, finish, face=OUT, spot=[0, 0, out + t / 2])


def lever(m, of, long, c=DARK, z=0.0, finish="plastic", hub=None):
    d = hub or max(1.2, 0.22 * long)
    m.cyl(of, d, 1.2, (0, 0, z + 0.6), tint(c, 0.8), finish, "z", face=OUT)
    m.box(of, (long, max(0.7, 0.14 * long), 0.8), (long * 0.42, 0, z + 1.4), c, finish, round=0.35, face=OUT)
    m.joint(of, turned=90)


def latch(m, of, w, h, c=STEEL, z=0.0):
    m.box(of, (w, h, 0.5), (0, 0, z + 0.25), tint(c, 0.8), "metal", round=0.15, face=OUT)
    m.box(of, (w * 0.66, h * 0.62, 0.7), (0, -0.05 * h, z + 0.8), c, "metal", round=0.25, face=OUT)
    m.joint(of, open=([0, h / 2, z + 0.6], [1, 0, 0], -70))


def screws(m, of, w, h, d=1.4, z=0.0, n=4, c=STEEL):
    spots = {1: [(0, 0)], 2: [(1, 0), (-1, 0)], 3: [(0, 1), (1, -1), (-1, -1)], 4: [(1, 1), (-1, 1), (1, -1), (-1, -1)]}.get(n) or [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
    for x, y in spots:
        m.screw(of, (x * w / 2, y * h / 2, z + 0.5), d, 2.0 * d, (0, 0, 1), c)


def nuts(m, of, w, h, d=1.8, z=0.0, n=4, c=STEEL):
    for i in range(n):
        a = 2 * math.pi * (i + 0.25) / n
        x, y = (w / 2 * math.cos(a), h / 2 * math.sin(a)) if n > 1 else (0, 0)
        m.add(of, "hex", c, "metal", size=[d, d * 0.6, d], at=[x, y, z + d * 0.3], turn=[90, 0, 0], face=OUT)


def lamp(m, of, d, c="#7ed6a5", z=0.0, n=1, gap=None):
    for i in range(n):
        m.ball(of, (d, d, d * 0.7), ((i - (n - 1) / 2) * (gap or 2.4 * d), 0, z + 0.1), c, "screen", face=OUT)


def socket(m, of, w, h, c=WHITE, z=0.0, holes=2):
    m.box(of, (w, h, 0.5), (0, 0, z + 0.25), c, "plastic", round=0.2, face=OUT)
    for i in range(holes):
        m.cyl(of, 0.13 * w, 0.1, ((i - (holes - 1) / 2) * 0.36 * w, 0, z + 0.52), BLACK, "paint", "z")


def ports(m, of, n, w=1.5, h=1.2, gap=2.2, z=0.0, c="#e6b93d"):
    for i in range(n):
        x = (i - (n - 1) / 2) * gap
        m.box(of, (w, h, 0.3), (x, 0, z + 0.1), c if i else "#4a90c0", "plastic", face=OUT)
        m.box(of, (w * 0.7, h * 0.6, 0.3), (x, -0.05 * h, z + 0.14), BLACK, "paint", face=OUT)


# ---------------------------------------------------------------- what is inside

def cell(m, of, d, long, along="x", c="#2b2f35", z=0.0, band=BRASS):
    m.cyl(of, d, long, (0, 0, z + d / 2), c, "plastic", along, face=OUT)
    m.cyl(of, d * 1.02, long * 0.3, (0.33 * long, 0, z + d / 2) if along == "x" else (0, 0.33 * long, z + d / 2), band, "metal", along)
    m.cyl(of, d * 0.35, 0.5, (long / 2 + 0.2, 0, z + d / 2) if along == "x" else (0, long / 2 + 0.2, z + d / 2), STEEL, "metal", along)


def coin(m, of, d, z=0.0, words="CR2032"):
    m.cyl(of, d, max(0.4, 0.16 * d), (0, 0, z + max(0.2, 0.08 * d)), "#cfd4d8", "chrome", "z", face=OUT)
    m.text(of, words, (d * 0.6, d * 0.2), (0, 0, z + max(0.4, 0.16 * d) + 0.02), "#cfd4d8", "#5a6068")


def board(m, of, w, h, z=0.0, c="#1f6b45"):
    m.box(of, (w, h, 0.4), (0, 0, z + 0.2), c, "plastic", face=OUT)
    for x, y, a, b in ((-0.22, 0.12, 0.26, 0.26), (0.2, 0.24, 0.16, 0.2), (0.24, -0.2, 0.3, 0.14), (-0.3, -0.28, 0.12, 0.2)):
        m.box(of, (a * min(w, 1.5 * h), b * h, 0.4), (x * w, y * h, z + 0.6), BLACK, "plastic", face=OUT)
    m.row(of, [[-0.44 * w, 0.42 * h, z + 0.55], [0.3 * w, 0.42 * h, z + 0.55]], (0.3, 0.3, 0.8), BRASS, "metal", gap=0.7, face=OUT)


def motor(m, of, d, long, along="x", c="#7d858d", z=0.0):
    m.cyl(of, d, long, (0, 0, z + d / 2), c, "metal", along, face=OUT)
    a = [[-0.36 * long, 0, z + d / 2], [0.36 * long, 0, z + d / 2]] if along == "x" else [[0, -0.36 * long, z + d / 2], [0, 0.36 * long, z + d / 2]]
    m.row(of, a, (0.4, d * 1.06, d * 0.5), tint(c, 0.8), "metal", gap=1.1, face=OUT)


def tank(m, of, w, h, deep, c="#bcdcea", level=0.6, z=0.0, water="#7fbcd6"):
    """A see-through container with something in it."""
    m.box(of, (w, h, deep), (0, 0, z + deep / 2), c, "clear", round=0.6, face=OUT)
    if level:
        m.box(of, (w * 0.92, h * level, deep * 0.9), (0, -h * (1 - level) / 2 + 0.2, z + deep / 2), water, "glass")
    m.joint(of, out=[0, 0, max(6.0, 0.8 * deep)])


def bristles(m, of, w, h, c="#d8cfb8", z=0.0, back="#4a5058", long=2.0):
    m.box(of, (w, h, 1.0), (0, 0, z + 0.5), back, "plastic", round=0.35, face=OUT)
    n = max(2, min(6, round(h / 1.2)))
    for i in range(n):
        y = (i - (n - 1) / 2) * h * 0.86 / n
        m.row(of, [[-w * 0.44, y, z + 1 + long / 2], [w * 0.44, y, z + 1 + long / 2]], (0.35, long, 0.35), c, "cloth", gap=0.6, face=OUT)


# ---------------------------------------------------------------- what it stands on

def feet(m, of, w, d, y=0.0, size=2.0, c=BLACK, h=1.0):
    for x in (-1, 1):
        for z in (-1, 1):
            m.cyl(of, size, h, (x * (w / 2 - size), y + h / 2, z * (d / 2 - size)), c, "rubber")


def legs(m, of, w, d, h, thick=2.2, c="#8d949b", finish="metal", splay=0.0):
    for x in (-1, 1):
        for z in (-1, 1):
            a, b = x * (w / 2 - thick), z * (d / 2 - thick)
            m.cord(of, [[a * (1 + splay), 0.2, b * (1 + splay)], [a, h, b]], thick, c, finish)


def wheels(m, of, w, d, r, thick=1.6, c="#26272a", rim=STEEL, n=4, y=None):
    from .things import wheel
    for x in (-1, 1):
        for z in ((-1, 1) if n > 2 else (0,)):
            wheel(m, of, 2 * r, thick, (x * w / 2, r if y is None else y, z * d / 2), "x", rim, c)
    m.joint(of, turned=90)


# ---------------------------------------------------------------- where it hangs

def wall(m, w=60, h=50, color="#c6d1cd"):
    m.box("wall", (w, h, 1.6), (0, h / 2, -0.8), color, "paint")


def ceiling(m, w=46, d=30, y=50, color="#d3dad6"):
    m.box("ceiling", (w, 1.4, d), (0, y + 0.7, 0), color, "paint")
