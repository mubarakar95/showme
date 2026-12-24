"""More ready-made things: what everyday questions asked for and a wrong thing was drawn for, such as a spade that was a broom (see things.py)."""
from __future__ import annotations

import math

from . import fittings as F
from .things import (
    BLACK,
    BRASS,
    DARK,
    RED,
    STEEL,
    WHITE,
    WOOD,
    shade,
    thing,
    wheel,
)

UPRIGHT = {"hold": "upright", "thick": 2.6}


# ---------------------------------------------------------------- the garden shed

@thing("spade", r"((garden|digging|snow|border|coal) )*(spade|shovel)s?( (handle|blade))?", "#59626a", "outdoors", tool={"grip": [0, 30, 0], **UPRIGHT})
def spade(m, c):
    m.slab("blade", [[-5, -14], [5, -14], [5, -3], [3, -0.6], [0, 0], [-3, -0.6], [-5, -3]], 0.5, (0, 0.2, 0), c, "metal", [90, 0, 0], round=0.2, face=[0, 0, 1])
    m.cyl("socket", 2.6, 6, (0, 15.4, 0), c, "metal")
    m.cyl("handle", 2, 24, (0, 29, 0), WOOD, "wood", face=[0, 0, 1])
    m.cord("grip", [[0, 40, 0], [-3.4, 43, 0], [-3.4, 46, 0], [3.4, 46, 0], [3.4, 43, 0], [0, 40, 0]], 1.4, BLACK, "rubber")


@thing("garden_fork", r"(garden|digging|pitch|border|muck)[- ]?forks?", "#59626a", "outdoors", tool={"grip": [0, 30, 0], **UPRIGHT})
def garden_fork(m, c):
    for x in (-4.5, -1.5, 1.5, 4.5):
        m.cord("prongs", [[x * 0.8, 14, 0], [x, 12, 0.4], [x, 0.4, 0]], 0.9, c, "metal", face=[0, 0, 1])
    m.box("head", (9, 1.6, 1.4), (0, 14, 0), c, "metal", round=0.4)
    m.cyl("handle", 2, 26, (0, 28, 0), WOOD, "wood", face=[0, 0, 1])
    m.cord("grip", [[0, 40, 0], [-3.4, 43, 0], [-3.4, 46, 0], [3.4, 46, 0], [3.4, 43, 0], [0, 40, 0]], 1.4, BLACK, "rubber")


@thing("rake", r"((garden|leaf|lawn|soil) )*rakes?|hoe", "#3f7f4f", "outdoors", tool={"grip": [0, 32, 0], "tilt": 28, **UPRIGHT})
def rake(m, c):
    m.box("head", (17, 1.4, 1.4), (0, 4.4, 0), c, "metal", round=0.4, face=[0, 0, 1])
    m.row("teeth", [[-7.8, 2.2, 0], [7.8, 2.2, 0]], (0.7, 4.2, 0.7), c, "metal", gap=1.56, up=[0, 1, 0], face=[0, 0, 1])
    m.cyl("handle", 1.9, 42, (0, 25.6, 0), WOOD, "wood", face=[0, 0, 1])


@thing("axe", r"(hand ?)?axes?|hatchets?|(splitting |wood )?(axe|maul)|tomahawk", "#b5342c", "outdoors", tool={"grip": [0, 24, 0], **UPRIGHT})
def axe(m, c):
    m.slab("head", [[-3, -7], [3, -7.4], [9, -9], [9.6, -5], [9, -1], [3, -2.6], [-3, -3]], 2, (0, 0, 0), c, "metal", [90, 0, 0], round=0.4, face=[0, 0, 1])
    m.slab("edge", [[7.6, -8.9], [9.4, -9.1], [10, -5], [9.4, -0.9], [7.6, -1.1]], 1, (0, 0, 0), "#e4e7ea", "chrome", [90, 0, 0], round=0.1, face=[1, 0, 0])
    m.cord("handle", [[0, 0.6, 0], [0, 12, 0], [0.8, 24, 0], [-0.4, 34, 0], [1.4, 37, 0]], 2.2, WOOD, "wood", spot=[0, 20, 1])


@thing("sprinkler", r"((lawn|garden|water|oscillating|rotating) )*sprinklers?( head)?", "#3f8f5a", "outdoors")
def sprinkler(m, c):
    m.cyl("base", 26, 2, (0, 1, 0), DARK, "plastic", face=[0, 1, 0])
    m.cyl("body", 7, 9, (0, 6, 0), c, "plastic", face=[0, 0, 1])
    m.cyl("cap", 5, 2.4, (0, 11.6, 0), "#e6c13d", "plastic", face=[0, 1, 0])
    for a in range(3):
        x, z = math.cos(math.radians(120 * a + 20)), math.sin(math.radians(120 * a + 20))
        m.cord("arms", [[0, 11, 0], [8 * x, 12, 8 * z], [12 * x - 2 * z, 13, 12 * z + 2 * x]], 1.4, c, "plastic")
        m.cyl("nozzles", 2, 1.6, (12 * x - 2 * z, 14, 12 * z + 2 * x), BLACK, "plastic", face=[0, 1, 0])
    m.cyl("connector", 4, 5, (13, 3.2, 0), BRASS, "brass", "x", form="hex", face=[1, 0, 0])
    m.cord("hose", [[15, 3.2, 0], [22, 1.4, 2], [32, 1.2, 10]], 2.2, "#3f8f4a", "rubber")
    m.joint("hose", out=[9, 0, 3])
    m.joint("cap", out=[0, 9, 0])
    m.joint("nozzles", **{"with": "arms"})
    m.joint("arms", behind="cap", out=[0, 8, 0])


# ---------------------------------------------------------------- on wheels, and for sport

@thing("scooter", r"((kick|push|electric|e|kids'?|folding|micro) )*(e-?)?scooters?( (brake|handle ?bars?|battery|deck))?", "#2f6fae", "floor")
def scooter(m, c):
    m.box("deck", (30, 3, 9), (4, 7, 0), DARK, "metal", round=1.2, face=[0, 1, 0])
    m.box("grip tape", (24, 0.3, 7.6), (6, 8.6, 0), BLACK, "rubber", face=[0, 1, 0])
    wheel(m, "front wheel", 11, 3, (-20, 5.5, 0))
    wheel(m, "rear wheel", 11, 3, (24, 5.5, 0))
    m.cord("neck", [[-10, 7, 0], [-15, 9, 0], [-17, 13, 0]], 3, c, "metal")
    for z in (-2.4, 2.4):
        m.cord("forks", [[-20, 5.5, z], [-18, 13, z * 0.7]], 1.2, c, "metal", face=[0, 0, 1] if z > 0 else None)
    m.cyl("stem", 2.8, 42, (-14.4, 34, 0), c, "metal", [0, 0, -7], face=[0, 0, 1])
    m.cyl("folding latch", 4, 3, (-16.6, 16.4, 0), RED, "plastic", [0, 0, -7], face=[0, 0, 1])
    m.cyl("handlebar", 1.8, 20, (-11.8, 54.6, 0), STEEL, "metal", "z")
    for z in (-10, 10):
        m.cyl("grips", 2.8, 6, (-11.8, 54.6, z), BLACK, "rubber", "z", face=[0, 0, 1] if z > 0 else None)
    m.cord("brake lever", [[-13, 54.6, 6], [-15.6, 53.4, 8], [-16, 52.8, 12]], 0.8, STEEL, "chrome")
    m.box("display", (3, 1, 4), (-11.4, 56, 0), BLACK, "plastic", round=0.4, face=[0, 1, 0])
    m.slab("rear brake", [[0, -2], [9, -2], [9, 2], [0, 2]], 0.7, (17, 11.6, 0), STEEL, "metal", round=0.2, face=[0, 1, 0])
    m.box("battery cover", (18, 0.5, 6.4), (4, 5.2, 0), shade(DARK, 1.4), "plastic", round=0.2, face=[0, -1, 0])
    m.cyl("axle bolt", 2, 1, (-20, 5.5, 3), STEEL, "metal", "z", form="hex", face=[0, 0, 1])
    m.joint("front wheel", behind="axle_bolt", out=[0, 0, 14])
    m.joint("rear wheel", out=[0, 0, 14])


@thing("cricket_bat", r"(cricket )bats?( (handle|grip))?", "#dcc08a", "table")
def cricket_bat(m, c):
    m.box("blade", (34, 2.6, 8), (-8, 1.8, 0), c, "wood", round=0.9, face=[0, 1, 0])
    m.box("spine", (28, 1.4, 3), (-9, 3.4, 0), shade(c, 0.94), "wood", round=0.6, face=[0, 1, 0])
    m.cyl("handle", 2.6, 18, (17, 1.8, 0), shade(c, 0.8), "wood", "x")
    m.cyl("grip", 3.2, 15, (18.4, 1.8, 0), RED, "rubber", "x", face=[0, 1, 0])
    m.box("sticker", (12, 0.1, 6), (-14, 3.2, 0), "#2f6fae", "paper", face=[0, 1, 0])
    m.ball("ball", 6, (6, 3.2, 13), "#a32a2a", "leather")
    m.joint("grip", out=[14, 0, 0])


@thing("baseball_bat", r"(baseball |softball |rounders )bats?( grip)?|(?<!cricket )(?<!racket )\bbats?(?= (and|&) ball)", "#d9b078", "table")
def baseball_bat(m, c):
    m.cyl("barrel", 6, 18, (-15, 3.2, 0), c, "wood", "x", round=1.6, face=[0, 1, 0])
    m.cyl("barrel", (3, 6), 12, (0, 3.2, 0), c, "wood", [0, 0, 90])
    m.cyl("handle", 3, 18, (14, 3.2, 0), c, "wood", "x")
    m.cyl("grip", 3.4, 14, (15, 3.2, 0), BLACK, "leather", "x", face=[0, 1, 0])
    m.cyl("knob", 4.6, 1.4, (23.4, 3.2, 0), c, "wood", "x")
    m.ball("ball", 6, (4, 3, 13), WHITE, "leather")
    m.joint("grip", out=[14, 0, 0])


@thing("golf_club", r"golf (clubs?|irons?|drivers?|putters?)( grip)?|\bputter", "#8d949b", "table")
def golf_club(m, c):
    m.cyl("shaft", 1.1, 44, (0, 1.8, 0), STEEL, "chrome", "x", face=[0, 1, 0])
    m.cyl("grip", 2.4, 14, (22, 1.8, 0), BLACK, "rubber", "x", face=[0, 1, 0])
    m.slab("head", [[0, -1.6], [3.6, -1], [4.6, 5], [2, 7.6], [-2, 7], [-1, 1]], 2.4, (-24, 1.4, 0), c, "metal", round=0.6, face=[0, 1, 0])
    m.ball("ball", 3.6, (-29, 1.8, 6), WHITE, "plastic")
    m.joint("grip", out=[14, 0, 0])


@thing("barbell", r"bar ?bells?( (plates?|collars?))?|weight plates?|bench press( bar)?|deadlift( bar)?", "#30353c", "floor")
def barbell(m, c):
    m.cyl("bar", 1.6, 62, (0, 9.4, 0), STEEL, "chrome", "x", face=[0, 0, 1])
    for s, k in ((1, ""), (-1, "other ")):
        m.cyl(k + "plate", 18, 2.4, (s * 20, 9.4, 0), c, "rubber", "x", round=0.4, face=[s, 0, 0])
        m.cyl(k + "plate", 8, 2.8, (s * 20, 9.4, 0), RED, "paint", "x")
        m.cyl(k + "small plate", 12, 2, (s * 22.8, 9.4, 0), shade(c, 1.4), "rubber", "x", face=[s, 0, 0])
        m.cyl(k + "collar", 4, 2.2, (s * 25.4, 9.4, 0), STEEL, "metal", "x", face=[s, 0, 0])
        m.joint(k + "collar", out=[s * 9, 0, 0])
        m.joint(k + "small plate", behind=(k + "collar").replace(" ", "_"), out=[s * 13, 0, 0])
        m.joint(k + "plate", behind=(k + "small plate").replace(" ", "_"), out=[s * 17, 0, 0])


@thing("kettlebell", r"kettle ?bells?", "#30353c", "floor")
def kettlebell(m, c):
    m.ball("body", (20, 18, 20), (0, 9.4, 0), c, "metal", face=[0, 0, 1])
    m.cord("handle", [[-6, 15, 0], [-7, 22, 0], [-4, 26, 0], [4, 26, 0], [7, 22, 0], [6, 15, 0]], 2.8, STEEL, "metal", spot=[0, 26, 1.4])
    m.cyl("label", 9, 0.4, (0, 10, 9.9), "#e6c13d", "paint", "z", face=[0, 0, 1])


@thing("yoga_mat", r"(yoga|exercise|gym|pilates|camping|sleeping) mats?", "#7a5fa8", "floor")
def yoga_mat(m, c):
    m.box("mat", (46, 0.7, 20), (4, 0.4, 0), c, "foam", round=0.1, face=[0, 1, 0])
    m.cyl("roll", 7, 20, (-20, 3.6, 0), shade(c, 0.92), "foam", "z", face=[0, 1, 0])
    m.cyl("roll", 3, 20.2, (-20, 3.6, 0), shade(c, 0.7), "foam", "z")


@thing("exercise_bike", r"(exercise|stationary|spin|gym|static) (bike|cycle)s?( (pedal|seat|belt))?|peloton|elliptical( trainer)?|cross trainer", "#2f3439", "floor")
def exercise_bike(m, c):
    for x in (-19, 19):
        m.cyl("feet", 3, 24, (x, 1.6, 0), BLACK, "rubber", "z", face=[0, 0, 1])
    m.cord("frame", [[-19, 2, 0], [-6, 10, 0], [6, 12, 0], [19, 2, 0]], 3.4, c, "metal")
    m.cyl("flywheel", 19, 3, (-13, 13, 0), "#8d949b", "metal", "z", face=[0, 0, 1])
    m.box("belt cover", (20, 11, 4.4), (0, 14, 0), c, "plastic", round=2, face=[0, 0, 1])
    m.cord("frame", [[-8, 14, 0], [-15, 38, 0]], 3, c, "metal")
    m.cyl("seat post", 2.6, 18, (11, 24, 0), STEEL, "chrome", [0, 0, -12], face=[0, 0, 1])
    m.add("seat", "dome", BLACK, "leather", size=[12, 4, 9], at=[13, 34, 0], face=[0, 1, 0])
    m.cyl("seat knob", 3.4, 2.4, (9.6, 18, 3.2), RED, "plastic", "z", face=[0, 0, 1])
    m.cord("handlebar", [[-15, 39, -9], [-20, 41, -8], [-15, 40, 0], [-20, 41, 8], [-15, 39, 9]], 1.8, BLACK, "rubber", spot=[-19, 41, 8])
    m.box("display", (1.6, 6, 9), (-15.6, 45, 0), BLACK, "plastic", [0, 0, 20], round=0.5, face=[0.9, 0.3, 0])
    m.box("display", (0.4, 4.4, 7), (-14.8, 45.3, 0), "#2d6b86", "screen", [0, 0, 20])
    m.cyl("tension knob", 3.4, 2.6, (-11, 27, 3), RED, "plastic", "z", face=[0, 0, 1])
    for s, k in ((1, ""), (-1, "other ")):
        m.cord(k + "crank", [[2, 13, 3 * s], [2 + 5 * s, 13 - 5 * s, 3.6 * s]], 1.4, STEEL, "chrome")
        m.box(k + "pedal", (6, 1.6, 4.4), (2 + 5 * s, 13 - 5 * s, 6.4 * s), BLACK, "plastic", round=0.4, face=[0, 1, 0])
        m.joint(k + "pedal", out=[0, 0, 9 * s])
    m.joint("seat", **{"with": "seat_post"})
    m.joint("seat post", up=[0, 5, 0], out=[0, 16, 0])


@thing("helmet", r"((bike|bicycle|cycling|cycle|motorbike|motorcycle|safety|crash|ski|riding|cricket|hard) )*(helmets?|hard ?hat)( (strap|visor|padding))?", "#2f6fae", "table")
def helmet(m, c):
    m.add("shell", "dome", c, "paint", size=[25, 15, 30], at=[0, 11, 0], face=[0, 1, 0])
    m.ring("rim", (25.4, 30.4), 1.4, (0, 3.8, 0), BLACK, "rubber")
    for x in (-6, 0, 6):
        m.cord("vents", [[x, 16.6 - abs(x) * 0.12, 7], [x * 0.95, 18.9 - abs(x) * 0.2, 0], [x, 16.6 - abs(x) * 0.12, -7]], 1.8, "#20262c", "paint")
    m.box("visor", (17, 0.8, 7), (0, 5.6, 16.6), shade(c, 0.7), "plastic", [12, 0, 0], round=0.3, face=[0, 1, 0])
    for s in (-1, 1):
        m.cord("strap", [[s * 11.6, 4, 2], [s * 13, 1.2, 9], [s * 5, 0.7, 20]], 1, BLACK, "cloth")
    m.box("buckle", (6, 1, 2.6), (0, 0.8, 20.6), DARK, "plastic", round=0.3, face=[0, 1, 0])
    m.joint("visor", out=[0, 3, 10])


# ---------------------------------------------------------------- health and beauty

@thing("walking_frame", r"walking frames?|zimmer( frame)?|walkers?|rollators?", "#c5cacf", "floor")
def walking_frame(m, c):
    for s, k in ((-1, "other "), (1, "")):
        m.cord("frame", [[s * 13, 8, 9], [s * 12, 40, 5], [s * 12, 42, 0], [s * 12, 40, -5], [s * 13, 8, -9]], 1.8, c, "chrome", face=[s, 0, 0])
        m.cyl("handles", 2.8, 9, (s * 12, 42.2, 0), BLACK, "rubber", "z", face=[0, 1, 0])
        for z, of in ((9, "legs"), (-9, "legs")):
            m.cyl(of, 1.6, 9, (s * 13.1, 5.6, z), STEEL, "chrome", face=[0, 0, 1] if z > 0 else None)
            m.cyl("feet", 3, 2.4, (s * 13.1, 1.2, z), BLACK, "rubber", face=[0, 0, 1] if z > 0 else None)
            m.cyl("height buttons", 1, 0.8, (s * 14, 8.4, z), BRASS, "brass", "x", face=[s, 0, 0])
    for y in (34, 22):
        m.cord("cross bar", [[-12.4, y, -6], [12.4, y, -6]], 1.6, c, "chrome", face=[0, 0, 1])
    m.joint("feet", **{"with": "legs"})
    m.joint("legs", out=[0, 4, 0])


@thing("walking_stick", r"walking (sticks?|canes?)|(?<!sugar )(?<!candy )\bcanes?\b(?! (sugar|chair))", "#8a5a34", "table", tool={"grip": [0, 41, 0], "along": [1, 0, 0], "hold": "power", "thick": 2.4})
def walking_stick(m, c):
    m.cyl("shaft", 1.8, 38, (0, 21, 0), c, "wood", face=[0, 0, 1])
    m.cord("handle", [[0, 38, 0], [0, 41, 0], [2, 42.6, 0], [7, 42, 0]], 2.4, shade(c, 0.7), "wood", spot=[3, 42.6, 1])
    m.cyl("ferrule", 2.8, 2.4, (0, 1.2, 0), BLACK, "rubber", face=[0, 0, 1])
    m.cyl("height button", 1, 0.8, (0, 14, 1), BRASS, "brass", "z", face=[0, 0, 1])


@thing("crutches", r"crutch(es)?( (pad|tip|foot|feet))?", "#c5cacf", "floor")
def crutches(m, c):
    for s in (-1, 1):
        x = 8 * s
        for d in (-2.6, 2.6):
            m.cord("frame", [[x, 15, 0], [x + d * 0.8, 20, 0], [x + d, 46, 0]], 1.3, c, "chrome", face=[0, 0, 1] if d > 0 else None)
        m.box("underarm pads", (9, 3.4, 4), (x, 47.4, 0), DARK, "foam", round=1.4, face=[0, 1, 0])
        m.cyl("hand grips", 2.6, 5.6, (x, 32, 0), DARK, "foam", "x", face=[0, 0, 1])
        m.cyl("legs", 1.5, 16, (x, 9, 0), STEEL, "chrome", face=[0, 0, 1])
        m.cyl("height buttons", 1, 0.8, (x, 12, 0.9), BRASS, "brass", "z", face=[0, 0, 1])
        m.cyl("feet", 3.2, 2.4, (x, 1.2, 0), BLACK, "rubber", face=[0, 0, 1])
    m.joint("feet", **{"with": "legs"})
    m.joint("legs", out=[0, 4, 0])


@thing("electric_toothbrush", r"(electric|sonic|rechargeable|battery) tooth ?brush(es)?( (head|charger|battery))?|water flosser|oral irrigator", "#f2f5f6", "table")
def electric_toothbrush(m, c):
    m.box("charger", (9, 2.4, 9), (0, 1.3, 0), WHITE, "plastic", round=1, face=[0, 0, 1])
    m.cord("cable", [[0, 1, -4.4], [4, 0.6, -9], [14, 0.6, -10], [22, 0.6, -5]], 0.6, WHITE, "plastic")
    m.cyl("handle", 5.4, 22, (0, 13.6, 0), c, "plastic", round=1.6, face=[0, 0, 1])
    m.box("grip", (3, 14, 1), (0, 13, 2.4), "#2f8fc0", "rubber", round=0.5)
    m.cyl("button", 2.2, 0.8, (0, 17, 3), WHITE, "rubber", "z", face=[0, 0, 1])
    m.cyl("light", 0.9, 0.4, (0, 9, 3), "#6fd08a", "screen", "z", face=[0, 0, 1])
    m.cyl("shaft", 0.9, 4, (0, 26, 0), STEEL, "chrome", face=[0, 1, 0])
    m.cyl("brush head", (1.4, 2.6), 11, (0, 30.4, 0), c, "plastic", face=[0, 0, 1])
    m.cyl("brush head", 4, 1.6, (0, 37, 0.4), c, "plastic", "z")
    m.row("bristles", [[-1, 37, 2], [1, 37, 2]], (0.7, 2.6, 1.8), "#8fc6dc", "cloth", gap=0.8, face=[0, 0, 1])
    m.joint("bristles", **{"with": "brush_head"})
    m.joint("brush head", out=[0, 12, 0])


@thing("hair_clippers", r"((electric|hair|beard|body|dog|pet|nose|cordless) )+(shavers?|trimmers?|clippers?)( (blade|head|guard|comb))?", "#2b2f35", "table", tool={"grip": [0, 15, 0], "thick": 5, "hold": "upright", "stands": True})
def hair_clippers(m, c):
    m.box("body", (5.6, 20, 4.4), (0, 15, 0), c, "plastic", round=1.8, face=[0, 0, 1])
    m.box("blade", (6, 3, 1.6), (0, 4, 0.4), "#e4e7ea", "chrome", round=0.2, face=[0, 0, 1])
    m.row("blade", [[-2.6, 2.2, 0.8], [2.6, 2.2, 0.8]], (0.4, 1.4, 0.6), "#c5cacf", "chrome", gap=0.6)
    m.box("guard", (6.6, 3.4, 3), (0, 2, 0.4), "#59626a", "clear", round=0.3, face=[0, 0, 1])
    m.row("guard", [[-3, 1, 2], [3, 1, 2]], (0.4, 1.8, 1), BLACK, "plastic", gap=0.85)
    m.box("switch", (1.6, 4, 0.8), (0, 16, 2.5), RED, "plastic", round=0.3, face=[0, 0, 1])
    m.cord("lever", [[2.6, 8, 0.6], [4, 9.4, 0.6], [4.4, 12, 0.6]], 0.9, STEEL, "chrome")
    m.box("charging port", (1.8, 0.4, 1), (0, 25, 0), BLACK, "plastic", face=[0, 1, 0])
    m.joint("guard", out=[0, -1, 9])
    m.joint("blade", behind="guard", out=[0, 0, 8])


# ---------------------------------------------------------------- round the house

@thing("mouse_trap", r"((mouse|rat|snap|spring) ?)+traps?", "#d9b98a", "floor")
def mouse_trap(m, c):
    m.box("base", (30, 1.8, 15), (0, 1, 0), c, "wood", round=0.2, face=[0, 1, 0])
    m.cyl("spring", 2.6, 9, (0, 3, 0), STEEL, "chrome", "z", face=[0, 1, 0])
    m.row("spring", [[0, 3, -4], [0, 3, 4]], (3.2, 3.2, 0.5), "#8d949b", "chrome", gap=1)
    m.cord("bar", [[0, 3, 5.4], [12.6, 2.8, 5.4], [12.6, 2.8, -5.4], [0, 3, -5.4]], 0.8, STEEL, "chrome", spot=[12.6, 3, 0])
    m.joint("bar", open=([0, 3, 0], [0, 0, 1], 172))
    m.box("trigger", (7, 0.6, 5), (-9, 2.6, 0), "#e6c13d", "plastic", round=0.2, face=[0, 1, 0])
    m.ball("bait", (3, 2, 3), (-9, 3.8, 0), "#e8b04a", "food")
    m.cord("catch", [[-14, 2.6, 0], [-7, 4.6, 1.6], [2, 4.4, 1.6]], 0.5, STEEL, "chrome")
    m.joint("bait", out=[0, 7, 9])


@thing("waffle_maker", r"((waffle|sandwich|toastie|panini|toasted sandwich|pizzelle|electric) )+(maker|press|iron|toaster|grill)s?( plates?)?", "#30353c", "kitchen")
def waffle_maker(m, c):
    m.box("base", (30, 6, 28), (0, 4.4, 0), c, "plastic", round=2, face=[0, 0, 1])
    F.feet(m, "base", 24, 22)
    m.box("lower plate", (25, 0.8, 22), (0, 7.4, 1), "#17191c", "metal", round=0.4, face=[0, 1, 0])
    for i in range(6):
        m.box("lower plate", (24, 0.7, 0.8), (0, 8, -7.6 + 3.5 * i), "#30343a", "metal")
        m.box("lower plate", (0.8, 0.7, 21), (-9.5 + 3.8 * i, 8, 1), "#30343a", "metal")
    m.box("lid", (30, 6, 28), (0, 12, 0), shade(c, 1.25), "plastic", round=2, face=[0, 1, 0])
    m.box("upper plate", (25, 0.8, 22), (0, 8.9, 1), "#17191c", "metal", round=0.4, face=[0, -1, 0])
    m.box("handle", (12, 2, 5), (0, 12, 16), BLACK, "plastic", round=0.8, face=[0, 0, 1])
    m.box("latch", (4, 4, 1), (0, 8.6, 15), STEEL, "chrome", round=0.3, face=[0, 0, 1])
    m.cyl("light", 1.6, 0.6, (8, 15.1, 8), RED, "screen", face=[0, 1, 0])
    for n in ("upper plate", "handle", "light"):
        m.joint(n, **{"with": "lid"})
    m.joint("lid", open=([0, 9, -13], [1, 0, 0], -96))
    m.joint("lower plate", behind="lid", out=[0, 9, 7])
    F.cable(m, "power cable", [[13, 3, -12], [20, 1, -15], [29, 0.8, -9]])


@thing("doorbell", r"((video|wireless|smart|ring|front|battery) )*(door ?bells?|intercom)( (button|battery|camera|chime|cover|housing))?", "#2b2f35", "floor")
def doorbell(m, c):
    F.wall(m, 40, 44)
    m.box("bracket", (9, 24, 1), (0, 24, 0.6), "#59626a", "metal", round=0.2, face=[0, 0, 1])
    m.box("body", (11, 27, 2.4), (0, 24, 2.4), c, "plastic", round=1.6, face=[0, 0, 1])
    m.box("contacts", (6.8, 5.6, 0.3), (0, 25, 3.7), "#6d747b", "metal", round=0.1, face=[0, 0, 1])
    m.box("battery", (6, 8, 1.2), (0, 23.6, 4.1), "#d08a2a", "plastic", round=0.3, face=[0, 0, 1])
    m.box("cover", (11.4, 27.4, 1.4), (0, 24, 5.2), shade(c, 1.5), "plastic", round=1, face=[0, 0, 1])
    m.cyl("lens", 5, 1, (0, 32, 6), BLACK, "glass", "z", face=[0, 0, 1])
    m.cyl("button", 6.4, 1, (0, 17.4, 6), WHITE, "plastic", "z", face=[0, 0, 1])
    m.ring("light", 7.4, 0.6, (0, 17.4, 6), "#4ab0e0", "screen", [90, 0, 0])
    m.screw("screw", (0, 11.6, 6), 1.5, 1.2, face=(0, 0, 1))
    for n in ("lens", "button", "light"):
        m.joint(n, **{"with": "cover"})
    m.joint("screw", out=[0, 0, 9])
    m.joint("cover", behind="screw", out=[0, -3, 14])
    m.joint("battery", behind="cover", out=[0, 0, 12])
    m.joint("body", behind="cover", out=[0, 0, 16])


@thing("aquarium_filter", r"((aquarium|fish ?tank|canister|hang[- ]on[- ]back|tank|pond|turtle tank|internal|external) )+(filter|pump)s?( (unit|housing|system|cartridge|media|sponge|lid))?", "#30353c", "table")
def aquarium_filter(m, c):
    """A canister, with what it filters through in it."""
    m.cyl("housing", 20, 24, (0, 12.6, 0), "#9fb8c2", "clear", round=1, face=[0, 0, 1])
    m.cyl("base", 21, 2.4, (0, 1.2, 0), c, "plastic", face=[0, 0, 1])
    m.cyl("filter media", 17, 5, (0, 5.4, 0), "#e9e4d6", "foam", face=[0, 0, 1])
    m.cyl("carbon", 17, 5, (0, 10.8, 0), "#26292e", "foam", face=[0, 0, 1])
    m.cyl("sponge", 17, 6.4, (0, 17, 0), "#2f8fc0", "foam", face=[0, 0, 1])
    m.cyl("lid", 21.4, 6, (0, 27.4, 0), c, "plastic", round=1, face=[0, 1, 0])
    m.cyl("impeller", 4, 2.4, (0, 23.4, 0), WHITE, "plastic", face=[0, -1, 0])
    for s in (-1, 1):
        m.box("clips" if s > 0 else "other clips", (1.6, 7, 4.4), (s * 11, 24.6, 0), RED, "plastic", round=0.4, face=[s, 0, 0])
        m.cord("hoses" if s > 0 else "other hoses", [[s * 5, 30, 0], [s * 5, 37, 0], [s * 11, 40, -3], [s * 20, 36, -8], [s * 24, 24, -10]], 2.2, "#3f8f5a", "clear")
        m.joint("hoses" if s > 0 else "other hoses", **{"with": "lid"})
        m.joint("clips" if s > 0 else "other clips", **{"with": "lid"})
    m.joint("impeller", **{"with": "lid"})
    m.joint("lid", out=[0, 14, 0])
    m.joint("sponge", behind="lid", out=[0, 20, 0])
    m.joint("carbon", behind="sponge", out=[0, 26, 0])
    m.joint("filter media", behind="sponge", out=[0, 30, 0])
    F.cable(m, "power cord", [[8, 27, -7], [16, 14, -12], [20, 1, -12], [32, 0.8, -6]])


@thing("projector", r"((home cinema|video|portable|mini|led|digital|movie) )*projectors?( (lamp|bulb|lens|filter|remote))?", "#eceeef", "table")
def projector(m, c):
    m.box("body", (34, 11, 26), (0, 7, 0), c, "plastic", round=2, face=[0, 0, 1])
    F.feet(m, "body", 26, 18)
    m.cyl("lens ring", 11, 4, (-8, 7.4, 14), DARK, "plastic", "z", face=[0, 0, 1])
    m.ball("lens", (8, 8, 3), (-8, 7.4, 16), "#3a5f8a", "glass", face=[0, 0, 1])
    m.cyl("lens cap", 11.6, 1.2, (-8, 7.4, 18.2), BLACK, "plastic", "z", face=[0, 0, 1])
    m.joint("lens cap", out=[0, 0, 11])
    m.joint("lens", behind="lens_cap")
    m.box("focus ring", (6, 0.8, 3), (-8, 12.8, 9), DARK, "plastic", round=0.2, face=[0, 1, 0])
    with m.on("top", (8, 12.6, 2)):
        F.button(m, "buttons", 2, DARK, n=3, gap=3.4)
    with m.on("front", (8.6, 7, 13)):
        F.grille(m, "vent", 13, 6)
    with m.on("right", (17, 7, 2)):
        F.mesh(m, "filter", 13, 6)
        F.panel(m, "filter cover", 14, 7, shade(c, 0.9), 0.8, "top", "plastic", 1, deg=95)
    m.joint("filter", behind="filter_cover", out=[14, 0, 0])
    F.cable(m, "power cable", [[-14, 5, -13], [-18, 1, -18], [-30, 0.8, -14]])


@thing("binoculars", r"binoculars?|field glasses|opera glasses", "#2b2f35", "table")
def binoculars(m, c):
    for s, k in ((1, ""), (-1, "other ")):
        m.cyl("body", 8, 13, (s * 5, 4.6, 1), c, "rubber", "z", face=[0, 1, 0])
        m.cyl("body", 9.4, 6, (s * 5, 4.8, 9), c, "rubber", "z")
        m.cyl(k + "lens", 8, 0.6, (s * 5, 4.8, 12.2), "#6a4f8a", "glass", "z", face=[0, 0, 1])
        m.cyl(k + "eyepiece", 5.6, 5, (s * 5, 4.6, -8), BLACK, "rubber", "z", face=[0, 0, -1])
        m.cyl(k + "lens cap", 10, 1.2, (s * 5, 4.9, 13.4), BLACK, "plastic", "z", face=[0, 0, 1])
        m.joint(k + "lens cap", out=[0, 0, 10])
        m.joint(k + "lens", behind=(k + "lens cap").replace(" ", "_"))
    m.box("bridge", (6, 3, 8), (0, 5, 0), c, "plastic", round=0.8)
    m.cyl("focus wheel", 3.4, 4.6, (0, 7.4, -1), "#59626a", "rubber", "z", face=[0, 1, 0])
    m.cord("strap", [[9, 5, -4], [16, 1, -8], [14, 0.6, -18], [0, 0.6, -21], [-14, 0.6, -18], [-16, 1, -8], [-9, 5, -4]], 0.9, BLACK, "cloth", spot=[0, 0.9, -21])


@thing("tripod", r"((camera|phone|mini) )*tripods?( (leg|head|mount))?", "#2b2f35", "floor")
def tripod(m, c):
    for a, of in ((90, "leg"), (210, "other legs"), (330, "other legs")):
        x, z = math.cos(math.radians(a)), math.sin(math.radians(a))
        m.cord(of, [[2 * x, 38, 2 * z], [9 * x, 20, 9 * z]], 2.2, c, "metal", spot=[6 * x, 28, 6 * z + 1])
        m.cord(of, [[9 * x, 20, 9 * z], [16 * x, 1, 16 * z]], 1.5, STEEL, "chrome")
        m.box("leg lock" if a == 90 else "other leg locks", (3, 2.6, 3), (9 * x, 20, 9 * z), RED, "plastic", round=0.6, face=[x, 0, z])
        m.ball("feet", 2.2, (16 * x, 1.2, 16 * z), BLACK, "rubber")
    m.cyl("centre column", 2, 14, (0, 41, 0), STEEL, "chrome", face=[0, 0, 1])
    m.cyl("collar", 5, 3.4, (0, 38, 0), c, "plastic", face=[0, 0, 1])
    m.box("head", (5, 4, 5), (0, 48.6, 0), c, "plastic", round=1, face=[0, 0, 1])
    m.cord("pan handle", [[0, 48, -2], [2, 45, -10], [3, 43, -15]], 1.4, BLACK, "rubber")
    m.box("plate", (7, 1, 7), (0, 51.2, 0), "#59626a", "metal", round=0.3, face=[0, 1, 0])
    m.cyl("mounting screw", 1.2, 1.6, (0, 52.2, 0), BRASS, "brass", face=[0, 1, 0])
    m.joint("mounting screw", **{"with": "plate"})
    m.joint("plate", out=[0, 8, 6])


@thing("stairs", r"((wooden|creaky|squeaky|carpeted|spiral|basement|loose) )*(stair(s|case|way|well)?|steps(?= (up|down|to))|banisters?|handrails?|balustrades?)( (treads?|risers?|rail|gate|carpet))?", "#b07a45", "floor")
def stairs(m, c):
    for i in range(5):
        x, y = -18 + 9 * i, 5.4 + 7 * i
        of = "tread" if i == 1 else "treads"
        m.box("riser" if i == 1 else "risers", (0.8, y + 0.6, 26), (x - 4, (y + 0.6) / 2, 0), "#eee9df", "paint", face=[-1, 0, 0])
        m.box(of, (10.4, 1.4, 28), (x + 0.6, y + 1.2, 0), c, "wood", round=0.3, face=[0, 1, 0])
        m.cyl("balusters", 1.2, 20, (x, y + 11.8, 12), WHITE, "paint", face=[0, 0, 1])
    m.cord("handrail", [[-22, 24, 12], [22, 57, 12]], 2.4, c, "wood", face=[0, 0, 1], spot=[0, 41.6, 12])
    m.joint("tread", out=[-9, 6, 0])


@thing("cube_puzzle", r"(rubik'?s|speed|magic|puzzle) cubes?", BLACK, "table")
def cube_puzzle(m, c):
    face = {"x": ("#c0392b", "#e67e22"), "z": ("#2f6fae", "#3f8f4a"), "y": ("#f7f5ee", "#e6c13d")}
    for i, (of, y) in enumerate((("bottom layer", 4), ("middle layer", 12), ("top layer", 20))):
        m.box(of, (24, 7.8, 24), (0, y, 0), BLACK, "plastic", round=0.8, face=[0, 0, 1])
        for a in (-8, 0, 8):
            for s in (0, 1):
                m.box(of, (6.8, 6.8, 0.3), (a, y, 12.05 * (1 - 2 * s)), face["z"][s], "plastic", round=0.1)
                m.box(of, (0.3, 6.8, 6.8), (12.05 * (1 - 2 * s), y, a), face["x"][s], "plastic", round=0.1)
            if i == 2:
                for b in (-8, 0, 8):
                    m.box(of, (6.8, 0.3, 6.8), (a, 24, b), face["y"][0], "plastic", round=0.1)


@thing("chess", r"chess( ?(board|set|pieces?|clock|game))?|(checkers|draughts)( board)?", "#8a5a34", "table")
def chess(m, c):
    m.box("board", (40, 1.6, 40), (0, 0.8, 0), c, "wood", round=0.3, face=[0, 1, 0])
    for i in range(8):
        for j in range(i % 2, 8, 2):
            m.box("squares", (4.6, 0.2, 4.6), (-16.1 + 4.6 * i, 1.7, -16.1 + 4.6 * j), "#efe2c4", "paint", face=[0, 1, 0] if i == j == 4 else None)
    tall = {"king": (0.5, 9), "queen": (-0.5, 8.4), "bishop": (1.5, 7.2), "knight": (2.5, 6.4), "rook": (3.5, 5.4)}
    for name, (x, h) in tall.items():
        m.cyl(name, (1.6, 3.4), h, (4.6 * x, 1.7 + h / 2, 16.1), "#f3ead2", "plastic", face=[0, 0, 1])
        m.ball(name, 2.2, (4.6 * x, 2.2 + h, 16.1), "#f3ead2", "plastic")
        m.cyl("black pieces", (1.6, 3.4), h, (4.6 * x, 1.7 + h / 2, -16.1), BLACK, "plastic")
        m.ball("black pieces", 2.2, (4.6 * x, 2.2 + h, -16.1), BLACK, "plastic")
    for i in range(8):
        m.cyl("pawn" if i == 4 else "pawns", (1.4, 2.8), 4, (-16.1 + 4.6 * i, 3.7, 11.5), "#f3ead2", "plastic", face=[0, 0, 1])
        m.ball("pawn" if i == 4 else "pawns", 2, (-16.1 + 4.6 * i, 6, 11.5), "#f3ead2", "plastic")
    m.joint("pawn", out=[0, 0, -9.2])


@thing("water_meter", r"((water|gas|electric|electricity|smart|parking) )+meters?( (box|reading|display))?", "#2f6fae", "table")
def water_meter(m, c):
    m.cyl("pipe", 4.4, 44, (0, 7, 0), "#b87d4b", "metal", "x", face=[0, 0, 1])
    for s in (-1, 1):
        m.cyl("nuts", 7, 4, (s * 11.4, 7, 0), BRASS, "brass", "x", form="hex", face=[0, 0, 1])
    m.cyl("body", 17, 12, (0, 8, 0), c, "metal", face=[0, 0, 1])
    m.cyl("dial", 14, 0.6, (0, 14.4, 0), WHITE, "paint", face=[0, 1, 0])
    m.text("dial", "00482", (8, 2.4), (0, 14.8, -2), WHITE, BLACK, turn=[-90, 0, 0], face=[0, 1, 0])
    m.cord("needle", [[0, 15, 2.6], [2.4, 15, 4]], 0.4, RED, "paint")
    m.cyl("glass", 14.4, 0.6, (0, 15.6, 0), "#dfeaee", "clear", face=[0, 1, 0])
    m.cyl("lid", 17, 1.4, (0, 17, 0), shade(c, 0.8), "metal", face=[0, 1, 0])
    m.joint("lid", open=([0, 16.6, -8.4], [1, 0, 0], -105))
    for n in ("dial", "needle", "glass"):
        m.joint(n, behind="lid")


# ---------------------------------------------------------------- the kitchen again

@thing("coffee_grinder", r"((electric|manual|burr|blade|coffee|spice|bean) )*(coffee|spice|bean) (grinder|mill)s?( (hopper|burrs?|lid))?|burr grinder", "#2f343a", "kitchen")
def coffee_grinder(m, c):
    m.box("body", (15, 22, 18), (0, 13, 0), c, "plastic", round=2, face=[0, 0, 1])
    F.feet(m, "body", 11, 13)
    m.box("chute", (6, 3, 4), (0, 13.4, 9.6), BLACK, "plastic", round=0.6, face=[0, 0, 1])
    m.box("container", (10, 8.4, 7), (0, 6.2, 11.4), "#dcebf0", "clear", round=0.8, face=[0, 0, 1])
    m.box("grounds", (8.6, 3.4, 5.6), (0, 4, 11.4), "#4a2f1d", "clay", round=0.8)
    m.cyl("dial", 6, 2, (0, 19.4, 9.6), STEEL, "chrome", "z", face=[0, 0, 1])
    m.box("dial", (0.7, 2.4, 0.4), (0, 20.6, 10.8), BLACK, "paint")
    m.cyl("button", 2, 0.8, (5, 15.4, 9.2), "#2f8fc0", "plastic", "z", face=[0, 0, 1])
    m.cyl("burr holder", 13, 1.6, (0, 24.6, 0), BLACK, "plastic")
    m.cyl("lower burr", 8, 1.6, (0, 25.8, 0), STEEL, "chrome")
    m.cyl("burr", 8.6, 2.4, (0, 28, 0), "#b9bec4", "chrome", face=[0, 1, 0], taper=0.86)
    for a in range(0, 360, 45):
        m.box("burr", (3.4, 0.5, 0.7), (2.4 * math.cos(math.radians(a)), 29.4, 2.4 * math.sin(math.radians(a))), "#7d858c", "metal", [0, -a, 0])
    m.cyl("hopper", 17, 12, (0, 32, 0), "#c9d3d8", "clear", form="cup", face=[0, 0, 1])
    m.cyl("beans", 14.4, 5, (0, 33.6, 0), "#4a2f1d", "clay")
    m.row("beans", [[x, 36.4, z] for x, z in ((-5, -3), (-2, 3), (1, -4), (4, 2), (0, 0), (-4, 1), (3, -2), (5, -1))], (2.2, 1.1, 1.5), "#5c3a22", "clay")
    m.cyl("lid", 17.6, 1.6, (0, 38.8, 0), BLACK, "plastic", face=[0, 1, 0])
    m.cyl("lid", 4, 1.8, (0, 40.4, 0), BLACK, "plastic")
    m.joint("grounds", **{"with": "container"})
    m.joint("beans", **{"with": "hopper"})
    m.joint("lid", **{"with": "hopper"})
    m.joint("container", out=[0, 0, 12])
    m.joint("burr", behind="hopper")
    F.cable(m, "power cable", [[7, 3, -8], [14, 1, -12], [24, 0.8, -8]])


@thing("food_processor", r"((mini|electric) )*food (processor|chopper)s?( (bowl|blade|lid))?|(electric|vegetable) chopper", "#d9dee2", "kitchen")
def food_processor(m, c):
    m.box("base", (24, 11, 22), (0, 6, 0), c, "plastic", round=2.4, face=[0, 0, 1])
    F.feet(m, "base", 18, 16)
    m.cyl("dial", 6, 2, (0, 6.4, 11.6), STEEL, "chrome", "z", face=[0, 0, 1])
    m.box("dial", (0.8, 3, 0.4), (0, 7, 12.8), BLACK, "paint")
    m.cyl("shaft", 3, 9, (0, 15.4, 0), WHITE, "plastic")
    m.add("bowl", "cup", "#dcebf0", "clear", size=[23, 17, 23], at=[0, 20.4, 0], face=[0, 0, 1])
    m.cord("handle", [[11, 26, 0], [17, 25, 0], [17, 16, 0], [11, 14.6, 0]], 2, BLACK, "rubber")
    m.cyl("blade", 4, 9, (0, 17, 0), BLACK, "plastic", face=[0, 1, 0])
    m.slab("blade", [[1, -1.2], [9.4, -0.2], [9, 1.6], [1, 1.6]], 0.3, (0, 14.4, 0), STEEL, "chrome", round=0.1)
    m.slab("blade", [[-1, 1.2], [-9.4, 0.2], [-9, -1.6], [-1, -1.6]], 0.3, (0, 17.6, 0), STEEL, "chrome", round=0.1)
    m.cyl("lid", 23.6, 2, (0, 29.8, 0), "#c9d3d8", "clear", face=[0, 1, 0])
    m.add("lid", "cup", "#c9d3d8", "clear", size=[8, 9, 10], at=[4, 34.4, 0])
    m.cyl("pusher", (6.4, 8.4), 11, (4, 36.4, 0), BLACK, "plastic", face=[0, 1, 0])
    m.joint("handle", **{"with": "bowl"})
    m.joint("pusher", **{"with": "lid"})
    m.joint("blade", behind="lid")
    F.cable(m, "power cable", [[11, 3, -9], [18, 1, -13], [28, 0.8, -9]])


@thing("moka_pot", r"((stove ?top|italian|aluminium) )*(moka|mocha|percolator|espresso) ?pots?|stove ?top (coffee|espresso) maker|percolator", "#c3c9cd", "kitchen")
def moka_pot(m, c):
    d = shade(c, 0.86)
    m.add("base", "cylinder", d, "metal", size=[14, 10, 14], at=[0, 5.2, 0], taper=0.82, sides=8, face=[0, 0, 1])
    m.cyl("valve", 1.6, 1.2, (0, 6.4, 6.8), BRASS, "brass", "z", face=[0, 0, 1])
    m.cyl("funnel", 10, 1, (0, 10.6, 0), STEEL, "chrome", face=[0, 1, 0])
    m.cyl("coffee", 8.6, 0.8, (0, 11.2, 0), "#4a2f1d", "clay", face=[0, 1, 0])
    m.ring("gasket", 10.4, 0.7, (0, 11.6, 0), WHITE, "rubber")
    m.add("top", "cylinder", c, "metal", size=[14.6, 12, 14.6], at=[0, 17.8, 0], taper=1.12, sides=8, face=[0, 0, 1])
    m.box("top", (3, 3, 4), (-7.4, 22, 0), c, "metal", [0, 0, 24], round=0.6)
    m.cord("handle", [[7, 22.6, 0], [14, 23, 0], [14.6, 18, 0], [13.4, 11, 0]], 2.2, BLACK, "rubber", face=[1, 0, 0])
    m.add("lid", "cone", c, "metal", size=[15.6, 3, 15.6], at=[0, 25.2, 0], face=[0, 1, 0])
    m.ball("lid", 2.6, (0, 27.4, 0), BLACK, "plastic")
    m.joint("lid", open=([7, 24, 0], [0, 0, 1], -100), **{"with": "top"})
    m.joint("handle", **{"with": "top"})
    m.joint("coffee", behind="top", **{"with": "funnel"})
    for n in ("funnel", "gasket"):
        m.joint(n, behind="top")


@thing("thermos", r"((vacuum|thermos|insulated|steel) )+(flask|bottle|mug|cup)s?|thermos|travel mugs?|(reusable|metal|steel|insulated) (water )?bottles?", "#2f6f8f", "table")
def thermos(m, c):
    m.cyl("body", 10, 25, (0, 13, 0), c, "chrome", round=1.4, face=[0, 0, 1])
    m.cyl("base", 10.2, 2, (0, 1.2, 0), STEEL, "chrome")
    m.cyl("neck", 7.6, 4, (0, 26.6, 0), STEEL, "chrome")
    m.ring("seal", 7.4, 0.7, (0, 28.4, 0), "#e6ebee", "rubber")
    m.cyl("stopper", 6.6, 3.4, (0, 29.6, 0), BLACK, "plastic", face=[0, 1, 0])
    m.cyl("stopper", 2.6, 0.8, (0, 31.6, 0), "#c9342a", "plastic")
    m.cyl("cup", 9, 8, (0, 31.4, 0), STEEL, "chrome", taper=0.9, face=[0, 1, 0])
    m.joint("stopper", behind="cup")
    m.joint("seal", behind="cup", **{"with": "stopper"})


# ---------------------------------------------------------------- and the rest of the house

@thing("hearing_aid", r"((digital|small|rechargeable) )*hearing (aid|device|instrument)s?( (battery|dome|tube|tubing|door))?", "#d8c3a5", "table")
def hearing_aid(m, c):
    """The kind that sits behind the ear, far larger than life, on its side."""
    m.slab("body", [(-9, -13), (-3, -15), (4, -12), (8, -4), (9, 6), (6, 12), (0, 12), (-1, 6), (-1, -2), (-4, -7), (-9, -8)], 6, (0, 3.2, 0), c, "plastic", round=2, smooth=True, spot=[4, 6.4, 0])
    m.box("battery compartment door", (7.4, 5.8, 5), (3.2, 3.2, 14.4), shade(c, 0.86), "plastic", round=1.2, face=[0, 0, 1])
    m.cyl("battery", 5, 2.2, (3.2, 3.2, 13), STEEL, "chrome", face=[0, 1, 0])
    m.box("contacts", (4, 2.6, 0.5), (3.2, 3.2, 11.6), BRASS, "brass", face=[0, 0, 1])
    m.cyl("microphone", 1.2, 0.5, (2.6, 6.4, -9), BLACK, "rubber", face=[0, 1, 0])
    m.cyl("microphone", 1.2, 0.5, (5.4, 6.4, -4.6), BLACK, "rubber")
    m.box("button", (2.4, 0.8, 5), (5.4, 6.4, 2.6), shade(c, 0.7), "rubber", round=0.4, face=[0, 1, 0])
    m.cyl("hook", 2.4, 3, (-10, 3.4, -10.4), "#dcebf0", "clear", "x")
    m.cord("tube", [[-11, 3.4, -10.4], [-17, 3.4, -9], [-20, 3.4, -2], [-20, 3, 6], [-18, 2.6, 11]], 1, "#dcebf0", "glass")
    m.add("dome", "dome", "#aeb9c0", "rubber", size=[6, 4.4, 6], at=[-17.2, 3.2, 13.2], turn=[90, 0, 0], face=[0, 0, 1])
    m.cyl("sound outlet", 1.4, 0.6, (-17.2, 3.2, 17.4), BLACK, "rubber", "z", face=[0, 0, 1])
    m.ball("wax", (1.8, 1.2, 1.2), (-16.6, 3.8, 17.4), "#c9923a", "clay")
    m.joint("battery compartment door", open=([-0.4, 3.2, 12], [0, 1, 0], -100))
    m.joint("battery", behind="battery_compartment_door", out=[0, 0, 9])
    m.joint("contacts", behind="battery_compartment_door")
    m.joint("dome", out=[0, 0, 7])
    m.joint("sound outlet", **{"with": "dome"})
    m.fault("wax")


@thing("small_wheel", r"((electric|kick|e|push) ?-?)*(scooter|wheel ?barrow|trolley|(lawn ?)?mower|go-?kart|hand ?truck) (front |back |rear )?(wheel|tyre|tire|inner tube)s?", "#26272a", "table")
def small_wheel(m, c):
    """The wheel of a scooter or a wheelbarrow, on its side: a fat tyre on a rim without spokes."""
    m.ring("tyre", 34, 7, (0, 4, 0), c, "rubber", spot=[0, 7.6, 14], face=[0, 1, 0])
    for a in range(0, 360, 15):
        x, z = math.cos(math.radians(a)), math.sin(math.radians(a))
        m.box("tyre", (0.9, 5, 1.6), (17.1 * x, 4, 17.1 * z), "#1b1c1e", "rubber", [0, -a, 0], round=0.3)
    m.ring("inner tube", 27, 3.4, (0, 4, 0), "#59626a", "rubber", spot=[0, 5.8, 12])
    m.cyl("rim", 21, 5, (0, 4, 0), STEEL, "metal", round=0.6, spot=[-6, 6.6, 5])
    m.ring("rim", 21, 1.2, (0, 6.4, 0), "#aeb6bb", "chrome")
    for a in range(30, 390, 60):
        m.cyl("rim", 3.6, 0.4, (6.6 * math.cos(math.radians(a)), 6.5, 6.6 * math.sin(math.radians(a))), "#59626a", "metal")
    m.cyl("hub", 7, 7, (0, 4, 0), "#59626a", "metal", face=[0, 1, 0])
    m.ring("bearing", 5, 1, (0, 7.6, 0), STEEL, "chrome")
    m.cyl("axle", 2.2, 10, (0, 5, 0), STEEL, "chrome", face=[0, 1, 0])
    m.cyl("valve", 1, 4.4, (6.6, 8, 5.4), BRASS, "brass", [0, 40, 24], face=[0, 1, 0])
    m.cyl("valve cap", 1.5, 1.6, (5.7, 10.4, 4.7), BLACK, "plastic", [0, 40, 24], face=[0, 1, 0])
    m.ball("hole", (1.6, 0.6, 1.6), (-9, 7.2, 11), RED, "paint")
    m.joint("inner tube", behind="tyre")
    m.fault("hole")


@thing("toilet_cistern", r"(toilet|open) (cistern|tank) (mechanism|insides?|parts|internals)|(flush|toilet) (mechanism|valve)|toilet (flapper|float|fill valve|siphon|syphon)|ball ?cock|fill valve", "#f6f6f3", "floor")
def toilet_cistern(m, c):
    """The tank behind a toilet with its front left clear, for what goes wrong inside it."""
    d = shade(c, 0.94)
    m.box("bowl", (26, 3, 20), (0, 14.5, 6), c, "plastic", round=1.2)
    m.cyl("bowl", (24, 26), 12, (0, 6.4, 4), c, "plastic", taper=1.15)
    m.box("cistern", (46, 32, 1.4), (0, 33, -8.4), d, "plastic", round=0.5)
    m.box("cistern", (46, 1.6, 18), (0, 17, 0), d, "plastic", round=0.5)
    for x in (-22.4, 22.4):
        m.box("cistern", (1.4, 32, 18), (x, 33, 0), d, "plastic", round=0.5)
    m.box("cistern", (46, 32, 0.6), (0, 33, 8.8), "#dcebf0", "clear", face=[0, 0, 1])
    m.box("cistern lid", (48.4, 2.6, 20.4), (0, 50.4, 0), c, "plastic", round=1, face=[0, 1, 0])
    m.box("water", (43.4, 14, 15.6), (0, 25, 0), "#a9d3e2", "clear", face=[0, 1, 0])
    m.cyl("overflow tube", 3, 22, (3.4, 29, -3), "#e8ecee", "plastic", face=[0, 0, 1])
    m.cyl("flush valve", 9, 2.6, (-1.6, 19, 0), "#e8ecee", "plastic", face=[0, 0, 1])
    m.cyl("flapper", 8, 1.4, (-1.6, 21, 0.4), "#c9342a", "rubber", face=[0, 0, 1], round=0.5)
    m.box("flapper", (6, 1, 1.6), (1.6, 21.4, -1.6), "#c9342a", "rubber", [0, 20, 0], round=0.4)
    m.ball("flapper", (3.6, 2.4, 3.6), (-1.6, 21.6, 0.4), "#c9342a", "rubber")
    m.row("chain", [[-1.6, 22.8, 0.8], [-3, 32, 2.4], [-5, 43, 4]], (0.9, 0.5, 0.6), STEEL, "chrome", gap=0.95, face=[0, 0, 1])
    m.cord("lever arm", [[-15, 44.4, 6.6], [-10, 44.4, 5], [-4.4, 43.6, 4]], 1, BRASS, "brass", face=[0, 0, 1])
    m.cyl("handle", 3, 1.6, (-16, 44.4, 9.8), STEEL, "chrome", "z", face=[0, 0, 1])
    m.box("handle", (8, 1.8, 1.2), (-13, 44.2, 11), STEEL, "chrome", round=0.6, face=[0, 0, 1])
    m.cyl("fill valve", 3.4, 25, (15, 30.4, -1), "#e8ecee", "plastic", face=[0, 0, 1])
    m.cyl("fill valve", 5, 4, (15, 44, -1), "#59626a", "plastic")
    m.cord("float arm", [[15, 42.6, 0], [11.6, 40, 2.4], [10, 34.6, 3]], 0.7, BRASS, "brass")
    m.ball("float", (8, 8, 8), (9.6, 33, 3.4), "#e08a2a", "plastic", face=[0, 0, 1])
    m.cord("refill tube", [[13.4, 42, -2], [9, 45, -3], [4.4, 42, -3]], 0.8, BLACK, "rubber")
    m.cord("supply hose", [[15, 16, -1], [17, 11, -3], [25, 9, -5]], 1.4, STEEL, "chrome")
    m.cyl("water supply valve", 4, 4, (27, 9, -4), STEEL, "chrome", "x")
    m.cyl("water supply valve", 5.4, 1.6, (27, 9, 0.4), "#c9342a", "plastic", "z", face=[0, 0, 1])
    m.joint("handle", turned=-30)
    m.joint("water supply valve", turned=90)
    m.joint("chain", behind="cistern_lid")
    m.joint("flapper", behind="cistern_lid", open=([1.6, 21, -1.6], [0, 0, 1], -50))
    m.joint("float", behind="cistern_lid", up=[0, 6, 0])
    m.joint("float arm", **{"with": "fill_valve"})
    m.joint("refill tube", **{"with": "fill_valve"})
    m.joint("fill valve", behind="cistern_lid")


@thing("cpap_mask", r"((cpap|bipap|oxygen|nebuli[sz]er|breathing|sleep apn(o)?ea|resmed) )+(face |nasal |nose )?masks?", "#dfe6ea", "table")
def cpap_mask(m, c):
    """Lying on its back, the way it is taken apart."""
    b = "#4f7f9f"
    m.add("cushion", "cup", "#cfe3ea", "rubber", size=[15, 5, 19], at=[0, 2.7, 1], turn=[180, 0, 0], spot=[0, 5, 9])
    m.ring("cushion", (15.6, 19.6), 1.8, (0, 1.6, 1), "#e4eef2", "rubber")
    m.slab("frame", [(-7.6, -1), (-5.4, -8.6), (0, -11), (5.4, -8.6), (7.6, -1), (6.4, 7), (0, 9.6), (-6.4, 7)], 1.6, (0, 6, 1), c, "plastic", round=0.7, smooth=True, spot=[4, 7, 5])
    m.box("frame", (3.4, 1.6, 9), (0, 6.6, -12), c, "plastic", round=0.7)
    m.box("forehead pad", (9, 1.8, 3.6), (0, 6, -17), "#cfe3ea", "rubber", round=0.8)
    m.cyl("elbow", 5.4, 4, (0, 8.6, 2), "#c9d3d8", "plastic", face=[0, 1, 0])
    m.cord("elbow", [[0, 10, 2], [0, 12.4, 3.4], [0, 12.8, 7]], 4, "#c9d3d8", "plastic")
    m.cord("hose", [[0, 12.8, 7], [1, 11, 14], [6, 4, 21], [18, 2, 25], [32, 2, 21]], 3.4, "#aeb9c0", "rubber")
    m.row("hose", [[0, 12.4, 9], [1, 11, 14], [6, 4.2, 21], [18, 2, 25], [32, 2, 21]], (4.1, 0.6, 4.1), "#8d989f", "rubber", gap=1.5)
    for x in (-1, 1):
        m.box("clip", (3, 1.4, 3.4), (8.6 * x, 5.6, 4), b, "plastic", round=0.5, face=[0, 1, 0])
        m.band("headgear", [[9.4 * x, 5, 4], [16 * x, 2.6, 2], [20 * x, 1, -6], [17 * x, 1, -18], [8 * x, 1, -26], [0, 1, -28]], 3, 0.5, b, "cloth", up=[0, 1, 0])
        m.band("headgear", [[4 * x, 5.8, -17], [10 * x, 3.4, -18], [17 * x, 1.2, -17.4]], 2.4, 0.5, b, "cloth", up=[0, 1, 0])
    m.joint("clip", **{"with": "headgear"})
    m.joint("hose", **{"with": "elbow"})
    m.joint("cushion", behind="frame")
    m.joint("forehead pad", **{"with": "frame"})
    m.joint("headgear", out=[0, 1, -16])
