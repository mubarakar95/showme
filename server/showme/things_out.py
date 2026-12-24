"""More ready-made things: vehicles and what is under their bonnets, the garden, and what is used outdoors (see things.py)."""
from __future__ import annotations

import math

from . import fittings as F
from .things import (
    BLACK,
    BRASS,
    DARK,
    RED,
    RUBBER,
    STEEL,
    WHITE,
    WOOD,
    shade,
    thing,
    wheel,
)

LEAF, SOIL = "#4f8a3c", "#4a3322"


# ---------------------------------------------------------------- cars

@thing("car", r"(electric |family |my )?(car|vehicle|van|suv|truck|lorry|taxi|automobile|sedan|hatchback|pickup|minivan|jeep)( (body|door|bonnet|hood|roof|window|bumper|paint|boot|trunk|wash|exterior|number plate))?|bonnet|bumper|tail ?gate|car boot", "#2f6fae", "outdoors")
def car(m, c):
    side = [[-27, 6], [-27, 13], [-25, 15.6], [-13, 17], [-6, 24.6], [11, 24.8], [18, 17.4], [26, 16], [27.4, 12], [27, 6]]
    m.slab("body", [[x, -y] for x, y in side], 20, (0, 0, 0), c, "plastic", [90, 0, 0], round=1.6, face=[0, 0, 1], spot=[4, 13, 11])
    m.slab("windows", [[x, -y] for x, y in ((-10.6, 17.2), (-5.4, 23.4), (10.4, 23.6), (15.6, 17.4))], 20.3, (0, 0, 0), "#26323c", "glass", [90, 0, 0], round=0.4, face=[0, 0, 1])
    m.box("body", (1, 7, 20.4), (2, 20.6, 0), c, "plastic")
    m.box("windscreen", (0.5, 9.4, 17), (-9.7, 20.8, 0), "#33444f", "glass", [0, 0, -43], face=[-0.7, 0.7, 0])
    for z, of in ((4, "wiper"), (-4, "other wiper")):
        m.cord(of, [[-13.6, 17.4, z + 3], [-10.6, 20.4, z], [-8.4, 22.6, z - 2]], 0.5, BLACK, "rubber", face=[-0.7, 0.7, 0])
        m.joint(of, out=[-2, 3, 0])
    m.box("bonnet", (13, 0.7, 18), (-19.4, 16.9, 0), shade(c, 1.12), "plastic", [0, 0, 6.5], round=0.3, face=[0, 1, 0])
    m.joint("bonnet", open=([-12.6, 17.6, 0], [0, 0, 1], -52))
    m.box("engine", (11, 1.6, 15), (-19.4, 15.2, 0), "#4a5058", "metal")
    m.joint("engine", behind="bonnet")
    m.box("door", (12.6, 10, 0.6), (-3.6, 12, 10.1), shade(c, 1.1), "plastic", round=0.3, face=[0, 0, 1])
    m.box("door handle", (2.4, 0.7, 0.7), (0.6, 14.6, 10.6), STEEL, "chrome", round=0.3, face=[0, 0, 1])
    m.joint("door", open=([-9.8, 12, 10.1], [0, 1, 0], -62))
    m.joint("door handle", **{"with": "door"})
    m.box("fuel cap", (2.8, 2.8, 0.3), (20.6, 14, 10.2), shade(c, 0.8), "plastic", round=0.14, face=[0, 0, 1])
    m.joint("fuel cap", open=([22, 14, 10.2], [0, 1, 0], 100))
    for x, front in ((-17, True), (17.6, False)):
        for z in (-9.4, 9.4):
            wheel(m, "front wheel" if front and z > 0 else "rear wheel" if z > 0 else "other wheels", 11, 3.4, (x, 5.5, z))
    for z in (-6.8, 6.8):
        m.ball("headlight" if z > 0 else "other headlight", (2, 2.6, 4), (-26.6, 12, z), "#fff6d8", "screen", face=[-1, 0, 0])
        m.ball("tail light", (1.6, 2.6, 3.6), (26.6, 13, z), RED, "screen", face=[1, 0, 0])
    m.box("bumper", (1.6, 3, 19), (-27.2, 7.6, 0), DARK, "plastic", round=0.7, face=[-1, 0, 0])
    m.box("bumper", (1.6, 3, 19), (27.2, 7.6, 0), DARK, "plastic", round=0.7)
    m.box("mirror", (1.6, 2.2, 2.4), (-8.6, 17.6, 11.4), c, "plastic", round=0.6, face=[0, 0, 1])
    with m.on("left", (-28.05, 8, 0)):
        m.text("number plate", "SHOW ME", (7, 1.8), (0, 0, 0), "#f4f4ee", BLACK)


@thing("engine_bay", r"((car|vehicle|engine|motor|diesel|brake|power steering|windscreen|washer|screen ?wash|radiator|coolant|antifreeze|air|under[- ]?bonnet|under[- ]?hood) )*(engine( bay| compartment)?|dip ?stick|((car|front) )?head ?(light|lamp)( (bulb|unit|housing|assembly|connector))?|coolant( (reservoir|tank|level|cap))?|(oil|coolant|washer|brake) (cap|reservoir|filler|fluid|level)( cap| level)?|washer fluid|brake fluid|screen ?wash|antifreeze|engine air filter|spark plugs?|alternator|serpentine belt|fan belt|timing belt)|engine oil|motor oil|oil (change|level|check|filter)", "#59626a", "table")
def engine_bay(m, c):
    """Seen from the front of the car with the bonnet up."""
    m.box("bay", (58, 14, 40), (0, 7, 0), "#30363c", "metal", round=1)
    m.box("bay", (54, 1, 36), (0, 14.2, 0), "#1f2327", "paint")
    for x in (-28, 28):
        m.box("wing", (4, 16, 42), (x, 9, 0), "#2f6fae", "plastic", round=1.4)
    m.box("grille", (52, 9, 2), (0, 8, 21), BLACK, "plastic", round=0.6, face=[0, 0, 1])
    m.box("bonnet", (58, 1, 40), (0, 45.1, -11.5), "#2f6fae", "plastic", [-65, 0, 0], round=0.4, face=[0, 0.4, 0.9])
    m.fault("bonnet")
    m.box("bulkhead", (58, 13, 1.6), (0, 20.4, -20.8), "#30363c", "metal", round=0.3)
    m.joint("bonnet", shut=([0, 27, -20], [1, 0, 0], 65))
    for x, k in ((22, ""), (-22, "other ")):
        m.box(k + "headlight", (11, 7, 6), (x, 13, 20), "#dfeaee", "clear", round=1.4, face=[0, 0, 1])
        m.ball(k + "headlight", (6, 5.4, 4), (x, 12.6, 20.6), "#f7f1d8", "chrome")
    m.cyl("headlight bulb", 1.8, 4, (22, 16.6, 19.4), "#fff6d8", "glass")
    m.cyl("headlight bulb", 3, 1.2, (22, 18.6, 19.4), STEEL, "metal", face=[0, 1, 0])
    m.box("connector", (3.4, 2.6, 2.6), (22, 20.4, 19.4), BLACK, "plastic", round=0.5, face=[0, 1, 0])
    m.cord("connector", [[22, 21.6, 19.4], [23.4, 23.4, 18], [25.4, 21, 15.6], [25.8, 17, 14.6]], 0.7, "#2b2f35", "rubber")
    m.joint("connector", out=[0, 8, 4])
    m.joint("headlight bulb", behind="connector", out=[0, 11, 5])
    m.box("engine cover", (24, 4, 17), (-1, 17.6, -2), c, "plastic", round=1.2, face=[0, 1, 0])
    m.text("engine cover", "ENGINE", (13, 3.4), (-1, 19.66, -3), c, WHITE, turn=[-90, 0, 0], face=[0, 1, 0])
    for i in range(4):
        m.cyl("spark plugs", 2, 3, (-9 + 5.4 * i, 16.4, 9), WHITE, "plastic", face=[0, 1, 0])
        m.cord("leads", [[-9 + 5.4 * i, 18, 9], [-9 + 5.4 * i, 20.4, 7], [-6 + 4 * i, 19.8, 5]], 0.8, RED, "rubber")
    with m.on("top", (-7, 19.4, 3.6)):
        F.cap(m, "oil cap", 5.4, "#e0a52a", 0, 2, "OIL")
    m.cord("dipstick", [[6.6, 15, 9.4], [6.6, 21, 9.4], [6.6, 23, 9.4]], 0.5, STEEL, "metal")
    m.ring("dipstick", 3.4, 0.9, (6.6, 24.6, 9.4), "#e6c13d", "plastic", [90, 0, 0], face=[0, 1, 0], spot=[6.6, 26.2, 9.4])
    m.joint("dipstick", out=[0, 13, 3])
    for of, x, z, k, w in (("coolant", 18, 10, "#d977a0", "COOLANT"), ("washer fluid", -20, 12, "#4a90c0", "WASHER"), ("brake fluid", 18, -12, "#d9c27a", "BRAKE")):
        m.box(f"{of} reservoir", (10, 9, 8), (x, 18, z), "#eef2f2", "clear", round=1, face=[0, 0, 1])
        m.box(of, (9, 5.4, 7), (x, 16.6, z), k, "glass", face=[0, 0, 1])
        with m.on("top", (x, 22.4, z)):
            F.cap(m, f"{of} cap", 4.4, BLACK if of == "coolant" else "#2f6fae" if of[0] == "w" else "#e6c13d", 0, 1.8)
        m.text(f"{of} reservoir", w, (8, 1.8), (x, 20.4, z + 4.06), "#eef2f2", DARK)
    m.box("battery", (13, 10, 9), (-18, 19, -11), BLACK, "plastic", round=0.5, face=[0, 1, 0])
    for of, x, k in (("positive terminal", -21.6, RED), ("negative terminal", -14.4, "#8d949b")):
        m.cyl(of, 2.2, 2, (x, 25, -8.6), k, "metal", face=[0, 1, 0])
    m.box("air filter box", (12, 7, 10), (17.4, 17.6, -1), DARK, "plastic", round=0.7, face=[0, 1, 0])
    with m.on("top", (17.4, 21.2, -1)):
        F.pleats(m, "air filter", 10, 8, "#e8d9a8", "#c0392b")
        F.panel(m, "filter cover", 12.4, 10.4, shade(DARK, 1.3), 1.2, "top", "plastic", 2, deg=95)
    m.joint("air filter", behind="filter_cover")
    m.cord("belt", [[-13, 9, 19], [-13, 14, 19.4], [-8, 16, 19.4], [-3, 14, 19.4], [-3, 9, 19]], 0.9, BLACK, "rubber", face=[0, 0, 1])


@thing("car_battery", r"(car|vehicle|motorbike|motorcycle|van|truck|lead[- ]acid|12 ?v(olt)?|dead|flat|inverter|ups) battery( terminals?)?|battery terminals?", "#2b2f35", "table")
def car_battery(m, c):
    m.box("battery", (30, 19, 18), (0, 9.6, 0), c, "plastic", round=0.7, face=[0, 0, 1])
    m.box("battery", (30.4, 2.4, 18.4), (0, 19, 0), shade(c, 1.25), "plastic", round=0.7)
    m.text("battery", "12 V BATTERY", (19, 6), (0, 10, 9.06), "#e6c13d", BLACK)
    for of, x, k, w in (("positive terminal", 10.4, RED, "+"), ("negative terminal", -10.4, "#4a90c0", "-")):
        m.cyl(of, 3, 3, (x, 21.6, 2), "#b5b9bd", "metal", face=[0, 1, 0])
        m.text(of, w, (3, 3), (x, 20.24, 6.4), k, WHITE, turn=[-90, 0, 0], face=[0, 1, 0])
    for of, x, k, d in (("positive clamp", 10.4, RED, 1), ("negative clamp", -10.4, BLACK, -1)):
        m.ring(of, 5, 1.8, (x, 22, 2), "#8d949b", "metal", face=[0, 1, 0])
        m.box(of, (2.4, 1.8, 3.4), (x, 22, 5), "#8d949b", "metal")
        m.screw(of, (x, 23.2, 5.4), 1.5, 2.2)
        m.cord(of, [[x, 22, 0], [x + 3 * d, 24, -5], [x + 9 * d, 18, -12], [x + 12 * d, 2, -13]], 1.6, k, "rubber")
    m.cord("handle", [[-7, 20, -6], [-6, 24, -6], [6, 24, -6], [7, 20, -6]], 0.9, BLACK, "plastic")


@thing("jump_leads", r"jump(er)? (leads?|cables?|starter|start)", RED, "table")
def jump_leads(m, c):
    for of, k, z in (("red clamp", c, 5), ("black clamp", "#2b2f35", -5)):
        m.cord(of.split()[0] + " cable", [[-15, 1, z], [-6, 1, z + 5], [4, 1, z - 4], [15, 1, z]], 1.3, k, "rubber")
        for x, o in ((-20, "other "), (20, "")):
            d = 1 if x > 0 else -1
            for y, t in ((2.8, 9), (0.9, -9)):
                m.box(o + of, (9, 1.2, 2.6), (x, y, z), k, "plastic", [0, 0, t * d * 0.6], round=0.5)
            m.box(o + of, (3.6, 2.6, 2), (x + 5.4 * d, 1.9, z), "#c98a45", "metal")


@thing("wiper", r"((wind ?(screen|shield)|car|front|rear|new|old) )*wipers?( (blade|arm|rubber|refill)s?)?|wiper blades?|wind ?(screen|shield)", "#2b2f35", "table")
def wiper(m, c):
    """The bottom of a windscreen with its wiper arm."""
    m.box("windscreen", (56, 34, 0.7), (0, 22, -6), "#a9cdd8", "clear", [-28, 0, 0], round=0.3, face=[0, 0.45, 0.9])
    m.box("cowl", (58, 5, 10), (0, 3, 6), "#34393f", "plastic", round=1.4, face=[0, 0, 1])
    m.cyl("nut", 3.4, 2.4, (17, 6.6, 7), STEEL, "metal", form="hex", face=[0, 1, 0])
    m.cord("wiper arm", [[17, 6, 7], [13, 9, 5.6], [2, 20, -1.6]], 1.5, c, "metal", face=[0, 0.4, 0.9])
    m.cyl("wiper arm", 3.6, 2, (17, 5.8, 7), c, "metal")
    m.box("clip", (3.4, 2.6, 2), (2, 20.6, -1.2), "#59626a", "plastic", [-28, 0, 0], round=0.4, face=[0, 0.4, 0.9])
    m.cord("wiper blade", [[-19, 10, 3.4], [-6, 16.6, -0.4], [2, 20.2, -2.4], [12, 25.6, -5]], 1.1, BLACK, "rubber", face=[0, 0.4, 0.9], spot=[2, 20.4, -1])
    m.cord("wiper blade", [[-19, 9.6, 2.8], [-6, 16, -1.4], [2, 19.6, -3.4], [12, 25, -6]], 0.7, "#59626a", "rubber")
    m.joint("wiper arm", up=[0, 3, 5])
    m.joint("clip", up=[0, 1.6, 1.6], **{"with": "wiper_arm"})
    m.joint("wiper blade", **{"with": "wiper_arm"})


@thing("dashboard", r"(car |vehicle )?(dashboard|glove ?(box|compartment)|steering wheel|car radio|gear ?(stick|lever|shift)|horn|car interior|infotainment|speedometer|cabin( air)? filter|pollen filter|(car|ac|air) vents?|hand ?brake)( (filter|cover|housing|wheel))?", "#3a3f46", "table")
def dashboard(m, c):
    m.box("dashboard", (58, 14, 14), (0, 25, -6), c, "leather", round=3, face=[0, 0, 1])
    m.box("dashboard", (58, 16, 9), (0, 12, -7), shade(c, 0.85), "plastic", round=1.6, face=[0, 0, 1])
    m.cyl("steering wheel", 6.4, 3, (-16, 22, 7), BLACK, "plastic", [68, 0, 0], face=[0, 0.35, 0.94])
    m.ring("steering wheel", 21, 2, (-16, 22, 6), BLACK, "leather", [68, 0, 0], face=[0, 0.35, 0.94], spot=[-16, 32, 3])
    for x in (-22, -10):
        m.box("steering wheel", (7, 2, 1.4), (x, 22, 6.4), "#59626a", "plastic", round=0.5)
    with m.on("front", (-16, 31, 1)):
        F.screen(m, "speedometer", 13, 4, "50 km/h")
    with m.on("front", (3, 25.6, 1)):
        F.screen(m, "radio", 13, 7, "87.9 FM", frame=BLACK)
    for of, x in (("vent", 3), ("other vent", 22)):
        with m.on("front", (x, 33 if of == "vent" else 28, 1)):
            F.louvre(m, of, 9, 3.4, "#23272b", 3)
    m.box("inside", (18, 10, 0.3), (18, 14.4, -2.3), "#14171a", "paint", face=[0, 0, 1])
    with m.on("front", (18, 15.6, -2.1)):
        F.panel(m, "filter cover", 14.6, 5, "#59626a", 0.7, None, "plastic", 1.6)
        F.pleats(m, "filter", 13, 4, "#e8e4d6", WHITE, 0.2, 1.4)
    with m.on("front", (18, 14.4, 1.2)):
        F.panel(m, "glovebox", 20, 11.6, shade(c, 1.15), 1.4, "bottom", "leather", deg=85)
        with m.on("front", (0, 4, 1.4)):
            F.latch(m, "latch", 4, 1.6)
    m.joint("latch", **{"with": "glovebox"})
    m.joint("filter", behind="filter_cover", out=[0, 0, 12])
    m.joint("filter cover", behind="glovebox")
    m.joint("inside", behind="glovebox")
    m.cord("gear stick", [[3, 4, 4], [3, 12, 5], [3, 14, 5]], 1.2, STEEL, "chrome")
    m.ball("gear stick", 4, (3, 15, 5), BLACK, "leather")


@thing("car_wheel", r"(car|spare|flat|front|rear|alloy|van) (wheel|tyre|tire)|wheel (nuts?|bolts?|lugs?)|lug ?nuts?|hub ?cap|flat (tyre|tire)|brake (disc|pad|caliper)s?|alloy", "#c3c9cd", "floor")
def car_wheel(m, c):
    """Seen from the side, on its hub."""
    m.box("car", (58, 20, 6), (0, 44, -11), "#2f6fae", "plastic", round=2, face=[0, 0, 1])
    m.cyl("brake disc", 24, 1.4, (0, 22, -5), "#8d949b", "metal", "z", face=[0, 0, 1])
    m.cyl("hub", 9, 4, (0, 22, -4), "#5a6068", "metal", "z", face=[0, 0, 1])
    m.box("caliper", (6, 12, 4), (10, 27, -4.4), RED, "paint", [0, 0, -30], round=1, face=[0, 0, 1])
    m.ring("wheel", 43, 10, (0, 22, 1), RUBBER, "rubber", [90, 0, 0], face=[0, 0, 1], spot=[0, 39, 6])
    m.ring("wheel", 27, 3, (0, 22, 3), c, "metal", [90, 0, 0])
    m.cyl("wheel", 9, 2.6, (0, 22, 3), c, "metal", "z")
    for i in range(5):
        a = math.radians(90 + 72 * i)
        m.box("wheel", (10, 3.6, 1.8), (8 * math.cos(a), 22 + 8 * math.sin(a), 3), c, "metal", [0, 0, 90 + 72 * i], round=0.7)
        b = a + math.radians(36)
        m.add("nuts", "hex", STEEL, "chrome", size=[2.2, 1.8, 2.2], at=[3 * math.cos(b), 22 + 3 * math.sin(b), 5], turn=[90, 0, 0], face=[0, 0, 1])
    m.cyl("hub cap", 6, 1, (0, 22, 6.6), shade(c, 0.85), "chrome", "z", face=[0, 0, 1])
    m.cyl("valve", 0.8, 3, (0, 34.4, 4.6), BLACK, "rubber", "z", face=[0, 0, 1])
    m.joint("wheel", flat=False)
    m.joint("nuts", behind="hub_cap")
    for n in ("brake disc", "caliper", "hub"):
        m.joint(n, behind="wheel")


@thing("car_jack", r"(car |trolley |scissor |bottle )?jack", RED, "floor")
def car_jack(m, c):
    m.box("base", (18, 1.4, 11), (0, 0.8, 0), c, "metal", round=0.3)
    for a, b in (((-3, 1.6), (-13, 11)), ((3, 1.6), (13, 11)), ((-13, 11), (-3, 20.6)), ((13, 11), (3, 20.6))):
        x, y, w, d = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, math.dist(a, b), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        m.box("arms", (w, 2.4, 5), (x, y, 0), c, "metal", [0, 0, d], round=0.4, face=[0, 0, 1])
    m.box("saddle", (10, 1.8, 7), (0, 21.6, 0), DARK, "rubber", round=0.4)
    m.cyl("screw rod", 1.6, 38, (3, 11, 0), STEEL, "metal", "x", face=[0, 0, 1])
    m.cord("handle", [[22, 11, 0], [26, 11, 0], [26, 5, 0], [33, 5, 0]], 1.2, STEEL, "chrome", face=[0, 0, 1])
    m.joint("saddle", up=[0, 5, 0])
    m.joint("handle", turned=180)


@thing("motorcycle", r"(motor ?(cycle|bike)|moped|vespa|scooter|dirt bike)( (chain|battery|engine|tyre|brake|seat|oil))?", "#b5342c", "floor")
def motorcycle(m, c):
    for x, of in ((-19, "front wheel"), (19, "rear wheel")):
        wheel(m, of, 21, 3.4, (x, 10.5, 0), spokes=6)
    m.cord("frame", [[-13, 32, 0], [-6, 21, 0], [6, 14, 0], [19, 11, 0]], 1.8, DARK, "metal")
    m.box("engine", (13, 11, 9), (-1, 15, 0), "#8d949b", "metal", round=1, face=[0, 0, 1])
    m.row("engine", [[-1, 11, 4.6], [-1, 19, 4.6]], (0.4, 0.8, 12), "#aab1b7", "metal", gap=1, face=[0, 0, 1])
    m.add("fuel tank", "capsule", c, "plastic", size=[10, 17, 10], at=[-3, 27, 0], turn=[0, 0, 84], face=[0, 0, 1])
    with m.on("top", (-4, 31.6, 0)):
        F.cap(m, "fuel cap", 3.4, STEEL, 0, 1)
    m.add("seat", "capsule", BLACK, "leather", size=[8, 19, 5], at=[13, 27, 0], turn=[0, 0, 94], face=[0, 1, 0])
    m.box("tail", (7, 3, 5), (23, 27, 0), c, "plastic", round=1.2)
    m.ball("tail light", (1.6, 2, 3.4), (26.6, 27, 0), RED, "screen", face=[1, 0, 0])
    for z in (-2.6, 2.6):
        m.cord("fork", [[-19, 10.5, z], [-13, 32, z]], 1.4, STEEL, "chrome", face=[0, 0, 1])
    m.cord("handlebars", [[-8, 35, 12], [-11, 35, 6], [-13, 33, 0], [-11, 35, -6], [-8, 35, -12]], 1.3, BLACK, "metal", spot=[-8, 35.8, 11])
    m.ball("headlight", (6, 7, 7), (-16.6, 30, 0), "#fff6d8", "screen", face=[-1, 0, 0])
    m.cyl("exhaust", 3.2, 24, (13, 9, 5), STEEL, "chrome", [0, 0, 84], face=[0, 0, 1])
    m.cord("chain", [[4, 14, -3], [19, 12.6, -3], [19, 8.6, -3], [4, 11, -3]], 0.8, "#59626a", "metal", closed=True, face=[0, 0, 1])
    m.cord("stand", [[2, 9, 3], [5, 0.6, 9]], 1, STEEL, "metal")


@thing("boat", r"(sailing |rowing |fishing |motor )?(boat|ship|yacht|dinghy|kayak|canoe|raft)|sail", "#c9d4da", "floor")
def boat(m, c):
    hull = [[-26, 0], [-20, -8], [-4, -10], [16, -8.6], [22, 0], [16, 8.6], [-4, 10], [-20, 8]]
    m.slab("hull", hull, 9, (0, 5, 0), "#2f6fae", "plastic", round=3, face=[0, 0, 1])
    m.slab("deck", [[x * 0.92, z * 0.86] for x, z in hull], 1, (0, 9.8, 0), WOOD, "wood")
    m.cyl("mast", 1.2, 42, (-3, 31, 0), "#d9c9a8", "wood")
    m.slab("sail", [[0, 0], [21, 0], [1, -34]], 0.4, (-2, 14, 0), "#f3f1e8", "cloth", [90, 0, 0], round=0.1, face=[0, 0, 1])
    m.slab("front sail", [[0, 0], [-18, 0], [0, -29]], 0.4, (-4.4, 14, 0), "#e8b04a", "cloth", [90, 0, 0], round=0.1, face=[0, 0, 1])
    m.cyl("boom", 0.9, 22, (8, 13.6, 0), "#d9c9a8", "wood", "x", face=[0, 0, 1])
    m.box("rudder", (4, 9, 0.8), (23, 4.6, 0), WOOD, "wood", face=[0, 0, 1])
    m.cord("rope", [[-3, 51, 0], [-15, 30, 0], [-25, 9.4, 0]], 0.3, "#8a7a5a", "cloth")


@thing("aeroplane", r"(aero|air)plane|aircraft|(passenger |jet )?(jet|plane)(?! crash)|airliner|glider|(aircraft )?wings?", "#eef1f3", "floor")
def aeroplane(m, c):
    m.add("fuselage", "capsule", c, "plastic", size=[8.6, 54, 8.6], at=[0, 16, 0], turn=[0, 0, 90], face=[0, 0, 1])
    m.row("windows", [[-18, 17.4, 4.1], [17, 17.4, 4.1]], (0.9, 0.4, 1.2), "#26323c", "glass", gap=2.2, face=[0, 0, 1])
    m.ball("cockpit", (6, 3, 6), (-22.6, 18, 0), "#26323c", "glass", face=[-0.8, 0.6, 0])
    for z, o in ((1, ""), (-1, "other ")):
        m.slab(f"{o}wing", [[-6, 0], [4, 0], [13, 25 * z], [8, 25 * z]], 1, (0, 14, 2 * z), shade(c, 0.85), "metal", round=0.4, face=[0, 1, 0], spot=[6, 14.6, 14 * z])
        m.box(f"{o}flap", (3, 0.7, 11), (9.4, 14, 15 * z), "#c0392b", "metal", [0, 20 * z, 0], round=0.2, face=[0, 1, 0])
        m.joint(f"{o}flap", open=([7.8, 14, 15 * z], [0, 0, 1], -35))
        m.cyl(f"{o}engine", 5, 9, (0.6, 11, 12 * z), "#59626a", "metal", "x", face=[-1, 0, 0])
        m.cyl(f"{o}engine", 4.2, 0.4, (-4, 11, 12 * z), "#1c2024", "paint", "x")
        m.slab("tailplane", [[0, 0], [6, 0], [9, 9 * z], [6, 9 * z]], 0.8, (18, 18, 1 * z), shade(c, 0.85), "metal", round=0.3)
    m.slab("tail fin", [[0, 0], [8, 0], [10, -13], [6, -13]], 1, (17, 19, 0), "#2f6fae", "plastic", [90, 0, 0], round=0.3, face=[0, 0, 1])
    for x, z in ((-19, 0), (4, 4), (4, -4)):
        m.cord("landing gear", [[x, 13, z], [x, 4, z]], 0.8, STEEL, "metal")
        m.cyl("landing gear", 5, 1.8, (x, 2.5, z), RUBBER, "rubber", "z")


@thing("rocket", r"(space )?(rocket|spaceship|space ?craft|shuttle|missile)", "#eef1f3", "floor")
def rocket(m, c):
    m.cyl("first stage", 11, 28, (0, 20, 0), c, "metal", face=[0, 0, 1])
    m.cyl("second stage", 11, 12, (0, 40.4, 0), shade(c, 0.85), "metal", face=[0, 0, 1])
    m.add("nose cone", "cone", RED, "plastic", size=[11, 11, 11], at=[0, 52, 0], face=[0, 0, 1])
    m.ring("window", 5, 0.9, (0, 41, 5.4), STEEL, "chrome", [90, 0, 0], face=[0, 0, 1])
    m.cyl("window", 4, 0.4, (0, 41, 5.5), "#4a90c0", "glass", "z")
    for i in range(4):
        with m.on([[math.cos(math.radians(90 * i + 45)), 0, math.sin(math.radians(90 * i + 45))], [0, 1, 0], [-math.sin(math.radians(90 * i + 45)), 0, math.cos(math.radians(90 * i + 45))]], (0, 0, 0)):
            m.slab("fins", [[0, 0], [8, 5], [8, 10], [0, -7]], 0.9, (5.2, 12, 0), RED, "plastic", [90, 0, 0], round=0.3, face=[0, 0, 1])
    m.add("engine", "cone", "#59626a", "metal", size=[9, 7, 9], at=[0, 4.6, 0], face=[0, 0, 1])
    m.text("first stage", "ROCKET", (8, 3), (0, 26, 5.56), c, "#2f6fae", bend=5.56)


@thing("train", r"(steam |electric |toy )?(train|locomotive|tram|railway)", "#2f6f4f", "floor")
def train(m, c):
    for z in (-6, 6):
        m.box("track", (60, 1.4, 1.2), (0, 2.4, z), STEEL, "metal")
    m.row("track", [[-29, 0.9, 0], [29, 0.9, 0]], (2.6, 1.6, 18), WOOD, "wood", gap=5)
    m.cyl("boiler", 11, 28, (-8, 16, 0), c, "metal", "x", face=[0, 0, 1])
    m.cyl("smokebox", 11.6, 3, (-23, 16, 0), BLACK, "metal", "x", face=[-1, 0, 0])
    m.cyl("chimney", 4, 8, (-19, 25, 0), BLACK, "metal", taper=1.3)
    m.ball("dome", 5, (-8, 21.6, 0), BRASS, "brass")
    m.box("cab", (13, 17, 14), (13, 19.4, 0), c, "paint", round=0.6, face=[0, 0, 1])
    m.box("cab", (16, 1.4, 16), (13, 28.4, 0), BLACK, "paint", round=0.5)
    m.box("window", (6, 6, 0.4), (13, 22, 7), "#cfe5ec", "glass", face=[0, 0, 1])
    for x, d in ((-17, 7), (-7, 10), (4, 10), (15, 7)):
        for z in (-6, 6):
            m.cyl("wheels" if z > 0 else "other wheels", d, 1.4, (x, 3 + d / 2, z), RED, "metal", "z", face=[0, 0, 1])
    m.cord("coupling rod", [[-7, 8, 7.2], [4, 8, 7.2]], 1.1, STEEL, "chrome", face=[0, 0, 1])


# ---------------------------------------------------------------- the garden

@thing("lawn_mower", r"(lawn ?|petrol |electric |push |robot )*mower( blade)?|grass cutter", "#c0392b", "outdoors")
def lawn_mower(m, c):
    m.box("deck", (30, 6, 24), (-4, 6.4, 0), c, "paint", round=2.4, face=[0, 0, 1])
    m.cyl("engine", 14, 8, (-4, 13, 0), DARK, "metal", face=[0, 1, 0])
    m.cyl("engine", 11, 2, (-4, 18, 0), BLACK, "plastic")
    m.box("air filter cover", (5, 6, 7), (-14, 13, 0), BLACK, "plastic", round=0.8, face=[-1, 0, 0])
    m.box("air filter", (2.4, 4.6, 5.4), (-12.6, 13, 0), "#e8c33a", "foam", face=[-1, 0, 0])
    m.joint("air filter", behind="air_filter_cover")
    m.cyl("spark plug", 1.8, 5, (4.6, 13, 0), WHITE, "plastic", "x", face=[1, 0, 0])
    with m.on("top", (-9, 17, 6)):
        F.cap(m, "fuel cap", 4, "#e6c13d", 0, 1.8)
    with m.on("top", (1, 17, 6)):
        F.cap(m, "oil cap", 3, "#2f6fae", 0, 1.6)
    m.box("blade", (22, 0.7, 3.4), (-4, 3, 0), STEEL, "metal", [0, 24, 0], face=[0, -1, 0], spot=[4, 2.6, 3])
    m.cyl("blade bolt", 3, 1.6, (-4, 2.2, 0), "#8d949b", "metal", form="hex", face=[0, -1, 0])
    for x in (-15, 8):
        for z in (-12.6, 12.6):
            wheel(m, "wheels" if z > 0 else "other wheels", 9 if x < 0 else 10, 2.6, (x, 4.6, z))
    for z in (-8, 8):
        m.cord("handle", [[9, 9, z], [24, 34, z], [27, 39, z]], 1.5, DARK, "metal", face=[1, 0, 0])
    m.cord("handle", [[27, 39, -8], [28.4, 41, 0], [27, 39, 8]], 1.7, BLACK, "rubber", face=[0, 1, 0])
    m.ball("grass bag", (17, 14, 17), (17, 14, 0), "#3a5a46", "cloth", face=[1, 0, 0])
    m.cord("pull cord", [[-4, 19, 0], [6, 24, 3], [15, 27, 5]], 0.4, BLACK, "cloth")
    m.box("pull cord", (1.4, 1.4, 4), (15, 27, 5), BLACK, "plastic", round=0.6)


@thing("hedge_trimmer", r"hedge ?(trimmer|cutter)|chain ?saw|pole saw", "#d9772b", "table")
def hedge_trimmer(m, c):
    m.box("body", (19, 10, 9), (14, 6.4, 0), c, "plastic", round=2.4, face=[0, 0, 1])
    m.cord("handle", [[8, 10, 0], [10, 17, 0], [20, 17, 0], [23, 10, 0]], 2.2, BLACK, "rubber")
    m.cord("handle", [[4, 6, -5], [3, 15, -4], [3, 15, 4], [4, 6, 5]], 1.5, BLACK, "rubber")
    m.slab("bar", [[-26, -2.6], [4, -3], [4, 3], [-26, 2.6]], 0.8, (0, 5, 0), STEEL, "metal", [90, 0, 0], round=0.2, face=[0, 0, 1])
    m.row("chain", [[-26, 7.8, 0], [4, 8.2, 0], [4, 1.8, 0], [-26, 2.2, 0]], (1.3, 1, 1.2), "#59626a", "metal", closed=True, gap=1.8, face=[0, 0, 1])
    m.box("trigger", (1.4, 2.4, 1), (18, 15, 0), RED, "plastic", round=0.3, face=[0, 0, 1])
    m.cyl("tension screw", 2, 1, (7.6, 5, 4.7), STEEL, "metal", "z", face=[0, 0, 1])
    with m.on("front", (15, 6, 4.5)):
        F.cap(m, "oil cap", 3.6, BLACK, 0, 1)


@thing("cage", r"((hamster|gerbil|mouse|rat|rabbit|guinea ?pig|pet|bird|budgie|parrot|dog|chinchilla|small|new|old) )*(cage|hutch|crate(?= .*(dog|pet)))|(hamster|gerbil|rabbit) (home|house|run)", "#4a7fb0", "table")
def cage(m, c):
    """A tray, bars all round, a lid of bars, a door in front; inside a wheel, and a bottle on the side."""
    w, d, h = 46, 28, 30
    m.box("base", (w + 2, 1, d + 2), (0, 0.6, 0), c, "plastic", round=0.4, face=[0, 0, 1])
    for x, z, a, b in ((0, d / 2 + 0.6, w + 2, 1), (0, -d / 2 - 0.6, w + 2, 1), (w / 2 + 0.6, 0, 1, d + 2), (-w / 2 - 0.6, 0, 1, d + 2)):
        m.box("base", (a, 7, b), (x, 4, z), c, "plastic", round=0.3, face=[0, 0, 1] if z > 0 else None)
    m.box("floor", (w - 0.6, 2.4, d - 0.6), (0, 2.4, 0), "#e3c48f", "foam", round=0.8, face=[0, 1, 0])
    for a, b, z in ((-w / 2, w / 2, -d / 2), (-w / 2, -8, d / 2), (8, w / 2, d / 2)):
        m.row("bars", [[a, 3.7 + h / 2, z], [b, 3.7 + h / 2, z]], (0.35, h - 7.4, 0.35), STEEL, "metal", gap=1.9)
    m.row("bars", [[-8, 27, d / 2], [8, 27, d / 2]], (0.35, 6, 0.35), STEEL, "metal", gap=1.9)
    for x in (-w / 2, w / 2):
        m.row("bars", [[x, 7.4 + (h - 7.4) / 2, -d / 2], [x, 7.4 + (h - 7.4) / 2, d / 2]], (0.35, h - 7.4, 0.35), STEEL, "metal", gap=1.9)
    for y in (18, h):
        m.cord("bars", [[-w / 2, y, -d / 2], [w / 2, y, -d / 2]], 0.5, STEEL, "metal")
        for x in (-w / 2, w / 2):
            m.cord("bars", [[x, y, -d / 2], [x, y, d / 2]], 0.5, STEEL, "metal")
    m.cord("bars", [[-w / 2, h, d / 2], [w / 2, h, d / 2]], 0.5, STEEL, "metal", face=[0, 0, 1], spot=[-16, 20, d / 2])
    m.row("lid", [[-w / 2, h + 0.8, 0], [w / 2, h + 0.8, 0]], (0.35, 0.35, d), STEEL, "metal", gap=1.9)
    for z in (-d / 2, d / 2):
        m.box("lid", (w + 1, 0.8, 0.8), (0, h + 0.8, z), c, "plastic", round=0.2, face=[0, 1, 0])
    for x in (-w / 2, w / 2):
        m.box("lid", (0.8, 0.8, d), (x, h + 0.8, 0), c, "plastic", round=0.2)
    m.cord("handle", [[-5, h + 1.4, 0], [-4, h + 4.6, 0], [4, h + 4.6, 0], [5, h + 1.4, 0]], 1.1, c, "plastic")
    m.joint("handle", **{"with": "lid"})
    m.joint("lid", open=([0, h + 0.8, -d / 2], [1, 0, 0], -100))
    m.row("door", [[-7.4, 15.8, d / 2 + 0.7], [7.4, 15.8, d / 2 + 0.7]], (0.35, 15.6, 0.35), STEEL, "metal", gap=1.8)
    for y in (8, 23.6):
        m.box("door", (15.6, 0.7, 0.7), (0, y, d / 2 + 0.7), c, "plastic", round=0.2, face=[0, 0, 1])
    m.box("latch", (2, 3, 1), (6.4, 16, d / 2 + 1.4), c, "plastic", round=0.3, face=[0, 0, 1])
    m.joint("latch", **{"with": "door"})
    m.joint("door", open=([-7.8, 16, d / 2 + 0.7], [0, 1, 0], -110))
    m.ring("wheel", 14, 3, (-13, 13, -5), "#e0a03c", "plastic", [90, 0, 0], face=[0, 0, 1])
    m.row("wheel", [[-13 + 6.4 * math.cos(a / 3), 13 + 6.4 * math.sin(a / 3), -5] for a in range(20)], (0.4, 0.4, 4), "#c9822a", "plastic", closed=True, gap=1.6, face=[0, 0, 1])
    m.cord("wheel", [[-13, 13, -7], [-16, 3.6, -8]], 0.8, STEEL, "metal")
    m.cord("wheel", [[-13, 13, -7], [-10, 3.6, -8]], 0.8, STEEL, "metal")
    m.cyl("water bottle", 5, 11, (w / 2 + 3.2, 21, 2), "#a9d4ea", "clear", face=[1, 0, 0])
    m.cyl("water bottle", 5.2, 1.6, (w / 2 + 3.2, 15, 2), c, "plastic")
    m.cord("water bottle", [[w / 2 + 3.2, 14.4, 2], [w / 2 + 2, 12.4, 2], [w / 2 - 2.6, 10.6, 2]], 0.8, STEEL, "chrome")
    m.add("food bowl", "cup", "#c0392b", "clay", size=[8, 3.4, 8], at=[9, 5.2, 4], face=[0, 1, 0])
    for n in ("wheel", "food bowl", "floor"):
        m.joint(n, behind="lid")


@thing("bee_smoker", r"(bee|beehive|hive|beekeep\w*('s)?|apiary) ?smoker", "#b9bec4", "outdoors")
def bee_smoker(m, c):
    """A can with a spout on a hinged lid, and the bellows behind it."""
    m.add("can", "cup", c, "metal", size=[13, 22, 13], at=[-5, 11.4, 0], face=[0, 0, 1], spot=[-5, 11, 6.6])
    for y in (1, 21.8):
        m.ring("can", 13.4, 0.6, (-5, y, 0), shade(c, 0.85), "metal")
    m.cyl("grate", 11.4, 0.6, (-5, 4, 0), DARK, "metal", face=[0, 1, 0])
    m.joint("grate", behind="lid")
    m.ball("fuel", (10.6, 8, 10.6), (-5, 9, 0), "#8a6a42", "foam", face=[0, 1, 0])
    m.joint("fuel", behind="lid")
    m.add("lid", "cone", c, "metal", size=[13.6, 11, 13.6], at=[-5, 27.8, 0], taper=0.34, face=[0, 0, 1], spot=[-5, 26, 6])
    m.cyl("spout", 4.4, 6, (-7.8, 33.4, 0), c, "metal", [0, 0, 52], face=[-1, 0.4, 0])
    m.joint("spout", **{"with": "lid"})
    m.joint("lid", open=([1.8, 22.4, 0], [0, 0, 1], -105))
    m.box("bellows", (1.4, 17, 12), (3.4, 12, 0), WOOD, "wood", round=0.4)
    for i in range(4):
        m.box("bellows", (1.1, 14.4 - (i % 2) * 1.4, 10.4 - (i % 2) * 1.4), (4.6 + 1.1 * i, 12, 0), "#5a3a26", "leather", round=0.4, face=[0, 0, 1] if i == 1 else None)
    m.box("bellows", (1.4, 17, 12), (9.4, 12, 0), WOOD, "wood", round=0.4)
    m.cyl("air holes", 1.2, 1.2, (2.4, 4.4, 0), BLACK, "metal", "x", face=[0, 0, 1], spot=[-5, 4, 6.6])
    m.cord("hook", [[-11.6, 17, 0], [-14, 18, 0], [-14, 13, 0]], 0.7, STEEL, "metal")


@thing("wheelbarrow", r"wheel ?barrow|garden cart|hand truck|sack truck|trolley", "#3f7f5a", "outdoors")
def wheelbarrow(m, c):
    m.slab("tray", [[-18, -10], [15, -14], [15, 14], [-18, 10]], 1.2, (0, 13, 0), c, "metal", round=0.4)
    for z in (-1, 1):
        m.box("tray", (34, 11, 1), (-1, 19, 13 * z), c, "metal", [22 * z, 7 * z, 0], round=0.3, face=[0, 0, 1])
        m.cord("handles", [[-24, 8, 3 * z], [-2, 12, 9 * z], [14, 14, 12 * z], [29, 20, 13 * z]], 1.6, WOOD, "wood", face=[0, 0, 1])
        m.cyl("grips", 2.4, 7, (27, 19.4, 13 * z), BLACK, "rubber", [0, 0, 112], face=[0, 0, 1])
        m.cord("legs", [[10, 13, 9 * z], [12, 0.6, 9 * z], [5, 12, 8 * z]], 1.4, DARK, "metal")
    m.box("tray", (1, 11, 22), (-20, 19, 0), c, "metal", [0, 0, 24], round=0.3)
    m.box("tray", (1, 10, 29), (17, 18.4, 0), c, "metal", [0, 0, -18], round=0.3)
    wheel(m, "wheel", 14, 4, (-24, 7, 0))
    m.cyl("axle", 1.6, 9, (-24, 7, 0), STEEL, "metal", "z", face=[0, 0, 1])
    m.cyl("nut", 2.8, 1.4, (-24, 7, 4), STEEL, "chrome", "z", form="hex", face=[0, 0, 1])
    m.joint("wheel", flat=False)


@thing("seedling", r"((tomato|chilli|pepper|lettuce|basil|herb|vegetable|young|baby|cucumber|flower|strawberry|sunflower|tree) )*(seedlings?|sapling|plug plant|transplant|cuttings?)|(tomato|pepper|chilli|cucumber|bean|strawberry|potato|vegetable) plants?|sprout", LEAF, "outdoors")
def seedling(m, c):
    m.add("pot", "tube", "#b5623e", "paint", size=[15, 13, 15], at=[0, 6.6, 0], thick=0.8, face=[0, 0, 1])
    m.cyl("soil", 13.6, 10, (0, 6.4, 0), SOIL, "foam", face=[0, 1, 0], spot=[3, 11.6, 3])
    m.cord("roots", [[0, 9, 0], [2, 6, 2], [-1, 4, 3]], 0.4, "#e4d9b8", "cloth")
    m.cord("stem", [[0, 9, 0], [0.4, 18, 0], [0, 27, 0.4]], 1, c, "food", face=[0, 0, 1])
    for i, (y, s) in enumerate(((15, 7), (19, 8), (23, 6.4), (27, 5))):
        a = 100 * i
        for k in (0, 180):
            x, z = math.cos(math.radians(a + k)), math.sin(math.radians(a + k))
            m.ball("lower leaves" if i == 0 else "leaves", (s, 0.7, s * 0.5), (x * s * 0.5, y + 0.8, z * s * 0.5), shade(c, 1 + 0.08 * i), "food", turn=[0, -(a + k), 14])
    m.joint("roots", **{"with": "stem"})


@thing("garden_bed", r"(garden|raised|flower|vegetable|planting) (bed|soil|patch|border)|(planting )?hole|ground|soil|earth|lawn|grass|weeds?|turf|compost heap|dirt", SOIL, "outdoors")
def garden_bed(m, c):
    m.box("edge", (52, 7, 1.8), (0, 3.6, 16), WOOD, "wood", face=[0, 0, 1])
    m.box("edge", (52, 7, 1.8), (0, 3.6, -16), WOOD, "wood")
    for x in (-25.4, 25.4):
        m.box("edge", (1.8, 7, 32), (x, 3.6, 0), WOOD, "wood")
    m.box("soil", (49, 5.6, 30), (0, 3, 0), c, "foam", face=[0, 1, 0], spot=[-8, 6, 4])
    m.cyl("hole", 9, 0.2, (6, 5.9, 3), "#24180f", "foam", face=[0, 1, 0])
    m.ball("mound", (9, 4, 7), (15, 6, 8), shade(c, 1.15), "foam")
    for i, (x, z) in enumerate(((-19, -9), (-11, -9), (-3, -9), (5, -9), (13, -9))):
        for k in range(3):
            a = math.radians(120 * k + 30 * i)
            m.ball("plants", (3.6, 0.8, 1.8), (x + 1.4 * math.cos(a), 8.2, z + 1.4 * math.sin(a)), LEAF, "food", turn=[0, -math.degrees(a), 28])
    for i, (x, z) in enumerate(((-17, 8), (-14, 3), (-19, 1))):
        for k in (-1, 0, 1):
            m.cord("weeds", [[x, 5.6, z], [x + 1.2 * k, 9, z + 0.4], [x + 2.6 * k, 10.6, z + 0.6]], 0.45, "#7fa04a", "food", face=[0, 1, 0])
    m.fault("hole")


@thing("shrub", r"((rose|lavender|hydrangea|berry|blueberry|fruit|box) )*(bush(es)?|shrub|hedge)|roses?|(tree|dead|low|rose) branch(es)?|(rose|flower) (stem|cane)|branch", "#c0304a", "outdoors")
def shrub(m, c):
    ways = [(-15, 34, 5), (-7, 42, -4), (1, 46, 3), (9, 41, -5), (16, 35, 4)]
    for i, (x, y, z) in enumerate(ways):
        of = "dead stem" if i == 4 else "stem" if i == 2 else "branches"
        k = "#8a6a45" if i == 4 else "#5f7f3a"
        m.cord(of, [[x * 0.12, 1, z * 0.1], [x * 0.5, y * 0.45, z * 0.6], [x, y, z]], 1.3, k, "wood" if i == 4 else "food", face=[0, 0, 1])
        if i == 4:
            continue
        for t in (0.35, 0.5, 0.66, 0.82):
            for s in (-1, 1):
                m.ball("leaves", (6, 0.8, 3.4), (x * t + 3 * s, y * t + 1, z * t + (1.6 if s > 0 else -1)), LEAF, "food", turn=[14 * s, 40 * s, 16 * s])
        m.ball("flower" if i == 2 else "flowers", (6.4, 5.4, 6.4), (x, y + 1.6, z), c, "cloth")
        m.ball("flower" if i == 2 else "flowers", (4, 4, 4), (x, y + 3.4, z), shade(c, 1.25), "cloth")
    m.ball("soil", (30, 4, 22), (0, 0.6, 0), SOIL, "foam")
    m.joint("flowers", **{"with": "branches"})
    m.joint("flower", **{"with": "stem"})


@thing("tree", r"((apple|fruit|christmas|palm|oak|lemon|orange|olive|bonsai) )?trees?( (trunk|stump))?|bonsai|log", LEAF, "outdoors")
def tree(m, c):
    m.cyl("trunk", 6, 26, (0, 13, 0), "#6b4a2e", "wood", taper=0.75, face=[0, 0, 1])
    m.cord("branch", [[0, 20, 0], [8, 27, 2], [17, 32, 3]], 2.2, "#6b4a2e", "wood", face=[0, 0, 1])
    m.cord("other branch", [[0, 22, 0], [-8, 29, 1], [-14, 34, 2]], 2, "#6b4a2e", "wood")
    for x, y, z, s in ((0, 45, 0, 24), (-13, 38, 3, 17), (14, 37, 2, 18), (3, 38, 9, 17), (-4, 40, -8, 17)):
        m.ball("leaves", (s, s * 0.8, s), (x, y, z), shade(c, 0.9 + s / 200), "foam")
    for x, y, z in ((-14, 34, 12), (5, 36, 17), (17, 34, 10), (-3, 46, 12)):
        m.ball("fruit", 3.4, (x, y, z), RED, "food")
    m.ball("soil", (26, 3, 22), (0, 0.4, 0), SOIL, "foam")


@thing("cactus", r"cactus|cacti|succulent|aloe( vera)?", "#4f8f5a", "table")
def cactus(m, c):
    m.add("pot", "cup", "#c96f45", "paint", size=[17, 14, 17], at=[0, 7, 0])
    m.cyl("soil", 15.4, 1, (0, 12.4, 0), SOIL, "foam")
    m.add("cactus", "capsule", c, "food", size=[11, 24, 11], at=[0, 24, 0], face=[0, 0, 1])
    m.add("arm", "capsule", c, "food", size=[5, 11, 5], at=[8.4, 27, 0], face=[0, 0, 1])
    m.add("arm", "capsule", c, "food", size=[4.6, 7, 4.6], at=[5.6, 22.6, 0], turn=[0, 0, 80])
    for i in range(6):
        a = math.radians(60 * i)
        m.row("spines", [[5.5 * math.cos(a), 14, 5.5 * math.sin(a)], [5.5 * math.cos(a), 32, 5.5 * math.sin(a)]], (0.3, 1.2, 0.3), "#f0e8cf", "paint", gap=2, face=[math.cos(a), 0, math.sin(a)])
    m.ball("flower", (5, 3, 5), (0, 36.6, 0), "#e0608a", "cloth")


@thing("secateurs", r"(garden(ing)? |pruning |hedge |grass )?(secateurs?|pruners?|shears|loppers?)|pruning (scissors|saw)", "#c0392b", tool={"grip": [0, 13, 0], "thick": 4.4, "hold": "upright"})
def secateurs(m, c):
    for x in (-1, 1):
        m.cord("handles", [[-0.6 * x, 8, 0], [1.6 * x, 12, 0], [2.2 * x, 17, 0], [1.4 * x, 21, 0]], 1.5, c, "rubber")
    m.cyl("pivot", 1.8, 1.4, (0, 8, 0), STEEL, "metal", "z")
    m.slab("blades", [[-0.6, 0], [1.2, 0.6], [0.8, -5], [0, -8]], 0.4, (0, 8, 0), "#d3d7da", "chrome", [90, 180, 180], round=0.1)
    m.slab("blades", [[0.4, 0], [-1.4, 0.4], [-1.4, -4], [-0.4, -7]], 0.4, (0, 8, 0.4), "#8d949b", "metal", [90, 180, 180], round=0.1)


@thing("watering_can", r"watering can|garden sprayer", "#4f8f7a", "outdoors")
def watering_can(m, c):
    m.cyl("can", 17, 18, (0, 9.2, 0), c, "metal", face=[0, 0, 1])
    m.cord("spout", [[-7, 5, 0], [-16, 14, 0], [-23, 24, 0]], 2.6, c, "metal")
    m.cyl("rose", 6, 2, (-24, 25.6, 0), BRASS, "brass", [0, 0, 42], face=[-0.7, 0.7, 0])
    m.cord("handle", [[-4, 18, 0], [0, 28, 0], [10, 24, 0], [12, 12, 0], [8.4, 6, 0]], 1.6, c, "metal")
    m.cyl("water", 14, 0.3, (0, 18.2, 0), "#7fbcd6", "glass")


@thing("hose_gun", r"(hose|garden hose|water|trigger|spray)( pipe)? (gun|nozzle|sprayer|wand)", "#3f8f5a", tool={"grip": [0, 9, 0], "thick": 3.2, "hold": "wide", "nozzle": [-13, 18.4, 0], "spray": [-1, -0.1, 0]})
def hose_gun(m, c):
    m.cyl("handle", 3.2, 14, (0, 8, 0), BLACK, "rubber")
    m.ball("body", (5.4, 5, 4.4), (0, 16.6, 0), c, "plastic")
    m.cyl("barrel", 3.2, 9, (-5.6, 17.4, 0), c, "plastic", [0, 0, 84])
    m.cyl("nozzle", 4.2, 3, (-11.4, 18, 0), BRASS, "brass", [0, 0, 84], face=[-1, 0, 0])
    m.cord("trigger", [[-3.4, 14.6, 0], [-4.4, 11, 0], [-3.2, 7.4, 0]], 0.9, "#c0392b", "plastic")
    m.cyl("connector", 3.6, 2.4, (0, 0.6, 0), "#e0a52a", "plastic")
    m.cord("hose", [[0, 0, 0], [0.6, -6, 0], [5, -11, 1], [14, -12, 3], [24, -9, 6]], 2.2, c, "rubber")


@thing("hammock", r"hammock", "#c96f45", "outdoors")
def hammock(m, c):
    for x in (-27, 27):
        m.cyl("tree" if x < 0 else "other tree", 6, 50, (x, 25, 0), "#6b4a2e", "wood", face=[0, 0, 1])
        m.band("strap" if x < 0 else "other strap", [[x - 3.2, 36, 0], [x, 36, 3.2], [x + 3.2, 36, 0], [x, 36, -3.2]], 3, 0.4, "#2f3a44", "cloth", closed=True, face=[0, 0, 1])
        s = 1 if x < 0 else -1
        m.ring("carabiner" if x < 0 else "other carabiner", 3.4, 0.6, (x + 5 * s, 34.6, 0), STEEL, "chrome", [90, 0, 0], face=[0, 0, 1])
        for z in (-7, 0, 7):
            m.cord("ropes", [[x + 6 * s, 34, 0], [x + 11 * s, 28, z]], 0.4, "#e4d9b8", "cloth")
    for z, k in ((-5.4, c), (0, shade(c, 1.35)), (5.4, c)):
        m.band("hammock", [[-16, 28, z], [-9, 19, z], [0, 15.6, z], [9, 19, z], [16, 28, z]], 5.6, 0.4, k, "cloth", face=[0, 1, 0])


@thing("campfire", r"(camp ?|bon)?fire( pit| wood)?|kindling|firewood", "#f08a24", "outdoors")
def campfire(m, c):
    for i in range(10):
        a = math.radians(36 * i)
        m.ball("stones", (6, 4.4, 5), (15 * math.cos(a), 1.8, 15 * math.sin(a)), "#8d9296", "foam", turn=[0, 40 * i, 0])
    for i in range(5):
        a = math.radians(72 * i)
        m.cord("logs", [[9 * math.cos(a), 1.2, 9 * math.sin(a)], [1.2 * math.cos(a), 15, 1.2 * math.sin(a)]], 2.6, "#6b4326", "wood")
    for i in range(6):
        m.cord("kindling", [[-5 + 2 * i, 1, -3], [-4 + 1.6 * i, 3, 3]], 0.6, WOOD, "wood")
    for x, z, h, k in ((0, 0, 20, c), (3, 2, 14, "#f6c343"), (-3, 1, 15, "#e8602c"), (0, 3, 10, "#f9e08a")):
        m.add("flames", "cone", k, "screen", size=[6, h, 6], at=[x * 1.6, 7 + h / 2, z + 3])


@thing("pressure_washer", r"(pressure|power|jet) washer|karcher", "#e6c13d", "outdoors")
def pressure_washer(m, c):
    m.box("body", (17, 28, 15), (0, 17, 0), c, "plastic", round=2.4, face=[0, 0, 1])
    F.wheels(m, "wheels", 20, 0, 4, 2.6, n=2, y=4)
    m.cord("handle", [[-6, 31, -5], [-6, 43, -7], [6, 43, -7], [6, 31, -5]], 1.6, BLACK, "metal")
    with m.on("front", (0, 24, 7.5)):
        F.knob(m, "switch", 4.4, BLACK)
    m.cyl("water inlet", 3, 3, (-4, 9, 8.6), BRASS, "brass", "z", face=[0, 0, 1])
    m.cyl("pump outlet", 3, 3, (4, 9, 8.6), BLACK, "plastic", "z", face=[0, 0, 1])
    m.cord("hose", [[4, 9, 10], [8, 4, 16], [18, 1, 17], [24, 1, 8], [21, 12, 4]], 1.3, BLACK, "rubber")
    m.cord("gun", [[21, 12, 4], [21, 17, 4], [14, 19, 5]], 2, DARK, "plastic", face=[0, 0, 1])
    m.cord("lance", [[21, 17, 4], [22, 34, 2], [22, 45, 1]], 1.1, STEEL, "chrome")
    m.cyl("nozzle", 2.2, 3.4, (22, 46.4, 0.8), "#c0392b", "plastic", face=[0, 0, 1])


@thing("bird_feeder", r"bird (feeder|house|box|table|bath)|nest box", WOOD, "outdoors")
def bird_feeder(m, c):
    m.box("body", (17, 19, 14), (0, 32, 0), c, "wood", face=[0, 0, 1])
    m.cyl("hole", 5, 0.2, (0, 34, 7.05), BLACK, "paint", "z", face=[0, 0, 1])
    m.cyl("perch", 0.9, 4, (0, 28.6, 9), shade(c, 0.7), "wood", "z", face=[0, 0, 1])
    for x in (-1, 1):
        m.box("roof", (14.4, 1, 18), (5.7 * x, 45, 0), "#8a4a35", "wood", [0, 0, -34 * x], face=[0, 1, 0])
    m.slab("body", [[-8.5, 0], [8.5, 0], [0, -6]], 14, (0, 41.4, 0), c, "wood", [90, 0, 0], round=0.1)
    m.box("floor", (18, 1, 15), (0, 22.2, 0), shade(c, 0.85), "wood", face=[0, -1, 0])
    m.cyl("post", 3.4, 22, (0, 11, 0), shade(c, 0.7), "wood")
    m.joint("roof", open=([0, 48, -8], [1, 0, 0], -70))


@thing("house", r"(house|home|building|roof|gutters?|cottage|shed|cabin|hut|barn|greenhouse|dog ?house|kennel)( (roof|tiles?|gutter))?|insulation|attic|loft", "#d9c9a8", "outdoors")
def house(m, c):
    m.box("walls", (40, 24, 28), (0, 12, 0), c, "paint", face=[0, 0, 1])
    with m.on([[0, -1, 0], [0, 0, -1], [1, 0, 0]], (0, 24, 0)):
        m.slab("walls", [[-14, 0], [14, 0], [0, -12.6]], 40, (0, 0, 0), c, "paint", round=0.1)
    for z in (-1, 1):
        m.box("roof" if z > 0 else "other roof", (45, 1.4, 22), (0, 30.4, 8.2 * z), "#9c4a35", "paint", [42.5 * z, 0, 0], face=[0, 0.7, 0.7 * z])
        for i in range(5):
            m.cord("tiles" if z > 0 else "other tiles", [[-22, 24.4 + 3 * i, (15.2 - 3.3 * i) * z], [22, 24.4 + 3 * i, (15.2 - 3.3 * i) * z]], 0.6, "#7f3a2a", "paint", face=[0, 0.7, 0.7 * z])
    m.box("chimney", (5, 12, 5), (12, 40, -5), "#a85a42", "paint")
    m.box("door", (8, 15, 0.8), (0, 7.6, 14.2), "#2f5f4f", "wood", face=[0, 0, 1])
    m.joint("door", open=([-4, 7.6, 14.2], [0, 1, 0], -95))
    for x in (-13, 13):
        m.box("window" if x < 0 else "other window", (8.6, 8, 0.6), (x, 13, 14.1), "#8fc0d6", "glass", face=[0, 0, 1])
        m.box("window" if x < 0 else "other window", (0.6, 8, 0.8), (x, 13, 14.2), WHITE, "paint")
        m.box("window" if x < 0 else "other window", (8.6, 0.6, 0.8), (x, 13, 14.2), WHITE, "paint")
    m.cord("gutter", [[-23, 22.6, 17], [23, 22.6, 17]], 1.7, "#59626a", "metal", face=[0, 0, 1])
    m.cord("downpipe", [[21, 22, 17], [20.6, 19, 14.6], [20.6, 0.6, 14.6]], 1.4, "#59626a", "metal", face=[0, 0, 1])


@thing("wind_turbine", r"(wind )(turbine|mill)|windmill|weather ?vane", "#eef1f3", "outdoors")
def wind_turbine(m, c):
    m.cyl("tower", 4.4, 38, (0, 19, 0), c, "paint", taper=0.55, face=[0, 0, 1])
    m.box("generator", (5, 4.6, 11), (0, 39.4, -2), shade(c, 0.9), "plastic", round=1.6, face=[1, 0, 0])
    m.ball("hub", 4.4, (0, 39.4, 4.6), "#c0392b", "plastic", face=[0, 0, 1])
    for i in range(3):
        a = math.radians(90 + 120 * i)
        m.slab("blades", [[0, -1.6], [6, -2], [21, -0.4], [21, 0.4], [0, 0.8]], 0.5, (1.4 * math.cos(a), 39.4 + 1.4 * math.sin(a), 5), c, "paint", _spoke(math.degrees(a)), round=0.2, face=[0, 0, 1])
    m.joint("blades", turned=80)
    m.ball("ground", (30, 3, 24), (0, 0, 0), "#6f9a4a", "cloth")


def _spoke(a):
    return F.euler(F.mul(F.rot((0, 0, 1), a), F.rot((1, 0, 0), 90)))


@thing("swimming_pool", r"(swimming |paddling )?pool( (filter|pump|cover))?|hot tub|jacuzzi", "#4fb0d0", "outdoors")
def swimming_pool(m, c):
    m.box("edge", (56, 5, 38), (0, 2.5, 0), "#d9d0bd", "foam", round=0.8)
    m.box("water", (48, 0.6, 30), (0, 5, 0), c, "glass", face=[0, 1, 0])
    m.box("water", (48, 0.4, 30), (0, 4.9, 0), c, "plastic")
    for x in (15, 21):
        m.cord("steps", [[x, 2, -10], [x, 13, -13], [x, 13, -17], [x, 4, -18]], 1, STEEL, "chrome")
    m.cyl("skimmer", 7, 1, (-14, 5.6, -17), WHITE, "plastic", face=[0, 1, 0])
    m.box("skimmer basket", (6, 3, 6), (-14, 4.4, -17), "#8fa0aa", "plastic")
    m.cyl("pump", 9, 12, (-22, 10, -13), "#4a5058", "metal", "x", face=[0, 0, 1])
    m.joint("skimmer basket", behind="skimmer")


@thing("traffic", r"traffic (light|signal)s?|road|zebra crossing|crossing|street", "#2b2f35", "floor")
def traffic(m, c):
    m.box("post", (3, 24, 3), (0, 12, 0), STEEL, "metal")
    m.box("signal", (13, 31, 9), (0, 36, 0), c, "plastic", round=1.4, face=[0, 0, 1])
    for of, y, k in (("red light", 46, "#ff4a3a"), ("amber light", 36, "#6b4f1f"), ("green light", 26, "#1f4f2f")):
        m.cyl(of, 8, 0.8, (0, y, 4.6), k, "screen", "z", face=[0, 0, 1])
        m.cyl("signal", (9, 9), 3, (0, y + 0.4, 5.4), BLACK, "plastic", "z", form="tube", thick=0.4)


@thing("volcano", r"volcano|mountain|hill|earthquake", "#6b5a4a", "floor")
def volcano(m, c):
    for y, w, h, k in ((8, 50, 16, 1), (21, 34, 11, 0.9), (30, 24, 8, 0.8)):
        m.cyl("mountain", w, h, (0, y, 0), shade(c, k), "foam", taper=0.68, face=[0, 0, 1])
    m.cyl("crater", 13, 0.6, (0, 34.2, 0), "#2a1510", "foam")
    m.cyl("lava", 10, 0.8, (0, 34.5, 0), "#f0602c", "screen")
    for a in (70, 140, 20):
        x, z = math.cos(math.radians(a)), math.sin(math.radians(a))
        m.cord("lava", [[5 * x, 34.6, 5 * z], [9 * x, 30, 9 * z], [13 * x, 22, 13 * z], [19 * x, 11, 19 * z]], 2, "#f0602c", "screen", face=[0, 0, 1])
    for x, y, s in ((-1, 41, 9), (4, 47, 12), (-3, 53, 14)):
        m.ball("smoke", s, (x, y, 0), "#a5a8ab", "foam")


@thing("bridge", r"(suspension |rope )?bridge", "#b5483a", "floor")
def bridge(m, c):
    m.box("deck", (58, 1.8, 11), (0, 14, 0), "#8d949b", "metal", face=[0, 1, 0])
    for x in (-16, 16):
        for z in (-5, 5):
            m.box("towers", (2.4, 38, 2.4), (x, 19, z), c, "paint", face=[0, 0, 1])
        for y in (24, 36):
            m.box("towers", (2, 1.6, 10), (x, y, 0), c, "paint")
    for z in (-5, 5):
        m.cord("cables", [[-29, 15, z], [-16, 38, z], [0, 18, z], [16, 38, z], [29, 15, z]], 0.8, c, "metal", face=[0, 0, 1])
        for i in range(-8, 9):
            x = 3.4 * i
            top = 18 + 20 * (x / 16) ** 2 if abs(x) <= 16 else 38 - 23 * (abs(x) - 16) / 13
            m.cord("hangers", [[x, 15, z], [x, max(15.4, top), z]], 0.25, STEEL, "metal")
    m.box("water", (58, 0.6, 26), (0, 0.3, 0), "#5fa8c8", "glass")


@thing("fishing_rod", r"fishing (rod|line|reel|pole|hook)|fishing", "#2f5f4f", "table")
def fishing_rod(m, c):
    m.cord("rod", [[-6, 3, 4], [10, 12, 0], [28, 24, -4]], 0.9, c, "plastic")
    m.cyl("handle", 2.4, 15, (-15, 2, 7), "#b58a5a", "foam", [0, 22, 82], face=[0, 0, 1])
    m.cyl("reel", 7, 4, (-7, 0.8 + 3.5, 8), "#59626a", "metal", "z", face=[0, 0, 1])
    m.cord("reel", [[-7, 4.3, 10], [-7, 4.3, 12], [-3, 6, 12]], 0.7, STEEL, "chrome")
    m.cord("line", [[-5, 5, 6], [10, 13, 0], [28, 24.4, -4], [27, 12, 2], [26, 5, 5]], 0.15, "#dfe8ec", "cloth")
    m.cord("hook", [[26, 5, 5], [26, 2, 5], [24.6, 1.2, 5], [23.8, 2.4, 5]], 0.35, STEEL, "chrome", face=[0, 0, 1])
    m.ball("float", 2.4, (26.4, 8.4, 4), RED, "plastic")
    m.joint("reel", turned=180)
