"""More ready-made things: what heats, cools, cleans, lights and connects a home, and what stands in its kitchen (see things.py)."""
from __future__ import annotations

import math

from . import fittings as F
from .moves import matrix
from .things import BLACK, BRASS, DARK, RED, STEEL, WHITE, WOOD, arc, shade, thing

AC = r"(air ?-?con(ditioner|ditioning|d)?s?|aircon|a ?c|hvac|cooling|mini[- ]?split|split(?= (unit|system|ac|air)))"
UNIT = r"( (unit|system|machine|filter|cover|panel|remote|vent|coils?|drain|fan)(?! (screw|driver)))?"


# ---------------------------------------------------------------- cooling and heating

@thing("air_conditioner", rf"((split|wall|room|indoor|inside|home|house|bedroom|mounted|inverter|mini)[- ])*{AC}(?! (adapter|adaptor|power|cable|cord|outlet|plug|socket|voltage|current|motor)){UNIT}|indoor unit( of .*)?|evaporator( coils?)?|swamp cooler", "#f3f5f5", "floor")
def air_conditioner(m, c):
    """A split unit on the wall. Its front panel swings up; the filters behind it slide out over the coil."""
    F.wall(m, 60, 50)
    y = 33
    m.box("body", (52, 17, 7.6), (0, y, 3.9), c, "paint", round=1.4, face=[0, 0, 1], spot=[0, y + 8.6, 4])
    m.box("body", (52, 3, 11.4), (0, y + 7.6, 5.8), c, "paint", round=1.3, face=[0, 1, 0])
    for x in (-25.2, 25.2):
        m.box("body", (1.8, 17, 11), (x, y, 5.6), shade(c, 0.97), "paint", round=0.6)
    with m.on("front", (0, y + 1.6, 7.8)):
        F.coil(m, "coil", 46, 9.6)
    for of, x in (("filter", 11.7), ("other filter", -11.7)):
        with m.on("front", (x, y + 1.6, 9.4)):
            F.mesh(m, of, 22.4, 9.6, "#5f8fb4", "#3f6f96", up=False)
        m.joint(of, out=[0, -9, 8], behind="front_panel")
    m.joint("coil", behind="front_panel")
    with m.on("front", (0, y + 1.4, 10.6)):
        F.panel(m, "front panel", 48.6, 11.6, shade(c, 1.5), 1.5, "top", deg=82)
    m.box("front panel", (48.6, 0.35, 0.2), (0, y - 3.2, 12.2), "#c9d2d6", "chrome")
    with m.on("front", (17, y - 1.4, 12.1)):
        F.screen(m, "display", 6, 2.2, "24°C")
    m.text("front panel", "COOL", (5, 1.4), (-20, y + 4.6, 12.14), shade(c, 1.5), "#7c8a92")
    m.joint("display", **{"with": "front_panel"})
    m.box("outlet", (47, 3.4, 0.5), (0, y - 6.6, 9.2), "#2b3238", "paint", face=[0, 0, 1])
    with m.on("front", (0, y - 6.8, 9.6)):
        F.louvre(m, "vent", 46.4, 3.4, shade(c, 0.96), 1, tilt=34)
    m.box("drain pan", (47, 1.6, 7), (0, y - 5.4, 5), "#c9d2d6", "plastic", round=0.5, face=[0, 0, 1])
    m.joint("drain pan", behind="front_panel", out=[0, -4, 12])
    m.cord("drain pipe", [[24, y - 8, 1.2], [26.6, y - 9, 1.2], [27, y - 14, 1.2], [27, 1, 1.2]], 1.5, "#e2e0d6", "plastic", face=[0, 0, 1])
    m.cord("power cable", [[-24, y - 8, 0.8], [-26.6, y - 9, 0.8], [-27, y - 15, 0.8], [-27, 10, 0.8]], 0.7, "#dfe2e2", "rubber", face=[0, 0, 1])
    with m.on("front", (-27, 8, 0)):
        F.socket(m, "power socket", 4.6, 4.6)
    m.box("remote", (4, 11, 1.6), (17, 14, 1), WHITE, "plastic", round=0.7, face=[0, 0, 1])
    with m.on("front", (17, 17.2, 1.8)):
        F.screen(m, "remote", 2.9, 2.6, "24")
    for i in range(6):
        m.cyl("remote", 0.8, 0.3, (16 + (i % 2) * 2, 14.4 - i // 2 * 1.4, 1.9), RED if i == 0 else "#8a949c", "plastic", "z")
    for i in range(3):
        m.ball("drip", (0.9, 1.4, 0.9), (6 + 1.6 * i, y - 9.6 - 3.6 * i, 9.6), "#7fc0e0", "glass", face=[0, 0, 1])
    m.fault("drip")
    m.joint("remote", out=[0, 0, 10])


@thing("outdoor_unit", rf"(outdoor|outside|external|exterior|rooftop|condenser|compressor|condensing)( {AC})* unit( (of|for|on) (my |the |an |a )?[\w -]*)?|{AC} (outdoor|outside|external|condenser|compressor)( unit)?|condenser( coils?| fins?)?|compressor|heat pump", "#e3e4df", "outdoors")
def outdoor_unit(m, c):
    F.feet(m, "feet", 50, 20, 0, 4, BLACK, 3)
    m.box("body", (50, 38, 19), (0, 22, 0), c, "paint", round=0.7, face=[0, 0, 1])
    m.cyl("fan", 29, 0.3, (-7, 22, 9.6), "#1c2024", "paint", "z", face=[0, 0, 1])
    with m.on("front", (-7, 22, 9.8)):
        F.blades(m, "fan", 28, "#59626a", 4)
    m.joint("fan", behind="grille")
    with m.on("front", (-7, 22, 12.4)):
        F.round_grille(m, "grille", 31, "#2f353a", 0, 6, 10)
    for x in (13, 15.6, 18.2, 20.8):
        m.box("vents", (1.2, 26, 0.3), (x, 22, 9.6), shade(c, 0.62), "paint", face=[0, 0, 1])
    m.box("top cover", (51, 1.8, 20), (0, 41.8, 0), shade(c, 0.94), "paint", round=0.6, face=[0, 1, 0])
    with m.on("top", (0, 42.6, 0)):
        F.screws(m, "screws", 47, 16, 1.6)
    with m.on("left", (-25, 22, -1)):
        F.coil(m, "coil", 15, 32, c="#a9b5bc", bends=False)
    with m.on("right", (25, 14, 0)):
        F.panel(m, "service panel", 10, 14, shade(c, 0.9), 1, None)
    for z, t, k in ((3.4, 1.8, "#d9d6cb"), (-1.4, 1.2, F.COPPER)):
        m.cord("pipe" if z > 0 else "other pipe", [[25.4, 10, z], [28.4, 10, z], [29.4, 7, z], [29.6, 0.6, z - 2]], t, k, "metal")
    m.text("label", "OUTDOOR UNIT", (11, 2), (17, 38, 9.62), shade(c, 1.4), "#5a646b")


@thing("window_ac", rf"(window|portable|through[- ]the[- ]wall|floor[- ]standing)( {AC})(?! remote)( unit)?|dehumidifier|air cooler|evaporative cooler", "#eceeec", "floor")
def window_ac(m, c):
    """A portable one, on castors, with its hose."""
    m.box("body", (26, 46, 22), (0, 26, 0), c, "paint", round=2, face=[0, 0, 1])
    with m.on("front", (0, 38, 11)):
        F.louvre(m, "vent", 20, 7, shade(c, 0.9), 3)
    with m.on("top", (0, 49, 0)):
        F.panel(m, "control panel", 18, 9, "#2b3036", 0.7, None)
        F.screen(m, "display", 6, 3, "18°C", 0.8)
        F.button(m, "button", 1.6, WHITE, 0.8, 2, 13)
    with m.on("right", (13, 26, 0)):
        F.grille(m, "grille", 16, 20, shade(c, 0.75))
    with m.on("front", (0, 20, 11)):
        F.mesh(m, "filter", 18, 14, "#6d93ad", "#7d868d")
    with m.on("front", (0, 20, 12.4)):
        F.grille(m, "cover", 20, 16, shade(c, 0.85), "h", 1.4, back=False)
        m.joint("cover", open=([0, -8, 0], [1, 0, 0], 80))
    m.joint("filter", behind="cover")
    with m.on("front", (0, 7, 11)):
        F.drawer(m, "water tank", 18, 7, "#9fc4d4", 12)
    F.hose(m, "hose", [[0, 36, -11], [0, 37, -17], [-10, 40, -20], [-22, 46, -20]], 7, "#d5d8d8", ribs=True)
    F.wheels(m, "wheels", 20, 14, 1.8, 1.4)


@thing("air_purifier", r"(air )?(purifier|humidifier|ioni[sz]er|diffuser)( filter)?|hepa filter", "#f1f2f1", "table")
def air_purifier(m, c):
    m.cyl("body", 24, 34, (0, 18, 0), c, "plastic", face=[0, 0, 1])
    m.row("body", arc(40, 12.1, 14), (0.7, 18, 0.3), shade(c, 0.72), "plastic", closed=True, gap=1.9)
    m.cyl("base", 25, 1.6, (0, 0.8, 0), DARK, "plastic")
    with m.on("top", (0, 35, 0)):
        F.round_grille(m, "grille", 20, DARK, 0.5, 4, 10)
        m.cyl("display", 7, 1.2, (0, 0, 0.6), "#1f2a33", "plastic", "z", face=[0, 0, 1])
        m.text("display", "AUTO", (4.6, 1.8), (0, 0, 1.24), "#1f2a33", "#7ed6a5")
        F.button(m, "button", 1.6, WHITE, 0.5, 1)
    m.parts[-1]["at"] = [0, 35.9, 8.6]
    with m.on("back", (0, 15, -9)):
        F.pleats(m, "filter", 14, 18, "#ece8da")
    with m.on("back", (0, 15, -11.4)):
        F.panel(m, "back cover", 15.6, 20, shade(c, 0.93), 1.2, None)
    m.joint("filter", behind="back_cover")
    F.cable(m, "power cable", [[0, 3, -12], [8, 0.6, -15], [19, 0.6, -12]], WHITE)


@thing("boiler", r"(gas |combi |water |hot water |electric )?(boiler|water heater|immersion heater|geyser|hot water (tank|cylinder)|calorifier|furnace)|instant heater|pressure gauge", "#f0f1ef", "floor")
def boiler(m, c):
    F.wall(m, 56, 54)
    m.box("body", (30, 38, 15), (0, 33, 7.6), c, "paint", round=1.4, face=[0, 0, 1])
    with m.on("front", (0, 19, 15.2)):
        F.panel(m, "control panel", 26, 7, DARK, 0.9)
        m.cyl("pressure gauge", 5, 0.8, (-8.5, 0, 1.2), WHITE, "plastic", "z", face=[0, 0, 1])
        m.ring("pressure gauge", 5.4, 0.6, (-8.5, 0, 1.4), STEEL, "chrome", [90, 0, 0])
        m.box("pressure gauge", (0.3, 2.2, 0.2), (-8.1, 0.7, 1.75), RED, "paint", [0, 0, -30])
    for of, x in (("knob", 0), ("other knob", 5)):
        with m.on("front", (x, 19, 16.1)):
            F.knob(m, of, 3, "#d9dcdc")
    with m.on("front", (10, 19, 16.1)):
        F.button(m, "reset button", 1.8, RED)
    m.box("window", (4, 1.6, 0.2), (0, 26, 15.3), "#f0a43a", "screen", face=[0, 0, 1])
    with m.on("front", (0, 38, 15.2)):
        F.panel(m, "front cover", 27, 20, shade(c, 1.4), 0.8)
    for i, (x, k) in enumerate(((-10, F.COPPER), (-5, F.COPPER), (0, "#e6c13d"), (5, F.COPPER), (10, F.COPPER))):
        m.cord("gas pipe" if i == 2 else "pipe" if i == 1 else "other pipes", [[x, 14, 6], [x, 8, 6], [x, 0.6, 6]], 1.5, k, "metal", face=[0, 0, 1])
    m.cyl("valve", 2.6, 2.6, (-5, 8, 6), BRASS, "brass", face=[0, 0, 1])
    m.box("valve", (4.6, 1, 1.2), (-4, 8, 8), "#2f6fae", "plastic", round=0.4)
    m.cyl("flue", 7, 6, (0, 53, 7), "#dfe2e2", "plastic")
    m.joint("valve", turned=90)


@thing("thermostat", r"(room |smart |wall |heating |digital )?thermostat|(temperature|heating) (control|controller|dial)|timer", "#f4f5f4", "floor")
def thermostat(m, c):
    F.wall(m, 44, 34)
    m.box("back plate", (17, 17, 1), (0, 17, 0.5), shade(c, 0.85), "plastic", round=0.4, face=[0, 0, 1])
    for i, k in enumerate((RED, "#2f6fae", "#3f8f4f", "#e0c23a")):
        m.cord("wires", [[-3 + 2 * i, 21, 1], [-3 + 2 * i, 19, 2], [-3 + 2 * i, 17.6, 1.4]], 0.5, k, "rubber", face=[0, 0, 1])
    for i in (0, 1):
        m.cyl("battery" if i == 0 else "other battery", 2.4, 8, (0, 13 - 3 * i, 2), "#2b2f35", "plastic", "x", face=[0, 0, 1])
        m.cyl("battery" if i == 0 else "other battery", 2.45, 2, (2.6, 13 - 3 * i, 2), BRASS, "metal", "x")
    m.box("cover", (18, 18, 2.4), (0, 17, 4.4), c, "plastic", round=1, face=[0, 0, 1])
    with m.on("front", (0, 19, 5.6)):
        F.screen(m, "display", 11, 6.4, "21.5°")
    for i, w in enumerate(("+", "-")):
        with m.on("front", (3.5 - 7 * i, 11.6, 5.6)):
            F.button(m, "up button" if i == 0 else "down button", 3, shade(c, 0.85), words=w)
        m.joint("up button" if i == 0 else "down button", **{"with": "cover"})
    m.joint("display", **{"with": "cover"})
    for n in ("battery", "other battery", "wires"):
        m.joint(n, behind="cover")


@thing("exhaust_fan", r"((kitchen|bathroom|exhaust|extractor|ventilation|cooker|chimney|range|toilet|ceiling) )*(exhaust|extractor|extraction|ventilation) (fan|hood)?|(cooker|range|kitchen|extractor) hood|chimney hood|(kitchen )?chimney", "#c3c9cd", "floor")
def exhaust_fan(m, c):
    """A cooker hood seen from slightly below, its grease filters under the canopy."""
    F.wall(m, 60, 54)
    m.box("chimney", (16, 22, 12), (0, 43, 7), c, "metal", round=0.3, face=[0, 0, 1])
    m.box("hood", (50, 7, 26), (0, 29, 13.4), c, "metal", round=0.6, face=[0, 0, 1])
    m.box("hood", (34, 4.4, 19), (0, 33.6, 10), shade(c, 0.92), "metal", round=1.6)
    for of, x in (("filter", 11.6), ("other filter", -11.6)):
        with m.on([[1, 0, 0], [0, 0.94, -0.34], [0, 0.34, 0.94]], (x, 21.6, 15)):
            m.box(of, (22, 12, 0.7), (0, 0, 0.4), shade(c, 0.6), "metal", face=[0, 0, 1])
            F.grille(m, of, 21, 11, shade(c, 1.2), "h", 1.0, 0.7, back=False)
            m.cord(of, [[-2.4, -3.6, 1.2], [-2.4, -3.6, 2.6], [2.4, -3.6, 2.6], [2.4, -3.6, 1.2]], 0.5, DARK, "metal")
        m.joint(of, out=[0, -5, 9], open=([x, 27, 13], [1, 0, 0], -60))
    with m.on("front", (0, 29, 26.4)):
        F.button(m, "button", 1.8, WHITE, 0, 4, 3.4)
    m.ball("light", (3.4, 1.4, 3.4), (20, 25.4, 20), "#fff0c4", "screen", face=[0, 0, 1])
    m.cyl("fan", 11, 0.4, (0, 27, 6.6), BLACK, "paint", "z", face=[0, 0, 1])
    with m.on("front", (0, 27, 6.8)):
        F.blades(m, "fan", 10, "#8a939a", 6)
    m.joint("fan", behind="filter")


@thing("extractor_fan", r"(bathroom|shower|toilet|window|wall|ceiling)( (exhaust|extractor|ventilation|vent))? (fan|vent)", "#eef0ee", "floor")
def extractor_fan(m, c):
    """A fan in a wall, with a square grille over its blades."""
    F.wall(m, 56, 50)
    y = 28
    m.box("housing", (30, 30, 1.2), (0, y, 0.9), shade(c, 0.9), "plastic", round=0.4, face=[0, 0, 1])
    m.add("housing", "tube", shade(c, 0.86), "plastic", size=[26, 5, 26], at=[0, y, 3.4], turn=[90, 0, 0], thick=0.9, face=[0, 0, 1])
    m.cyl("housing", 24, 0.3, (0, y, 1.7), "#2b3238", "paint", "z")
    with m.on("front", (0, y, 3.2)):
        F.blades(m, "blades", 22, "#8d99a3", 6)
    m.cyl("hub", 6, 2.2, (0, y, 4.8), "#5d6972", "plastic", "z", face=[0, 0, 1])
    m.joint("hub", behind="grille", **{"with": "blades"})
    m.joint("blades", behind="grille", out=[0, -4, 16])
    with m.on("front", (0, y, 7)):
        F.grille(m, "grille", 32, 32, c, "h", 2.4, 1.1, back=False)
    for dx, dy, w, h in ((0, 16.4, 34, 1.8), (0, -16.4, 34, 1.8), (-16.4, 0, 1.8, 34), (16.4, 0, 1.8, 34)):
        m.box("grille", (w, h, 4), (dx, y + dy, 5.6), c, "plastic", round=0.4, face=[0, 0, 1])
    m.joint("grille", out=[0, -6, 12])
    with m.on("front", (0, y, 7.7)):
        F.screws(m, "screws", 32.6, 32.6, 1.7)
    m.cord("pull cord", [[12, y - 17, 4], [12, 6, 4]], 0.3, WHITE, "cloth", face=[0, 0, 1])


# ---------------------------------------------------------------- electricity and light

@thing("light_switch", r"(light |dimmer |wall |double )?switch(es)?( plate)?|dimmer", WHITE, "floor")
def light_switch(m, c):
    F.wall(m, 44, 36)
    m.box("back box", (17, 17, 0.6), (0, 18, 0.2), "#8d949b", "metal", face=[0, 0, 1])
    for i, k in enumerate(("#8a5a34", "#2f6fae", "#5f9a4a")):
        m.cord("wires", [[-4 + 4 * i, 25, 0.6], [-4 + 4 * i, 22, 2], [-3 + 3 * i, 18, 1.4]], 0.7, k, "rubber", face=[0, 0, 1])
    m.box("cover", (18, 18, 1.4), (0, 18, 3), c, "plastic", round=0.6, face=[0, 0, 1])
    m.box("switch", (7, 9, 1.4), (0, 18, 4), shade(c, 1.4), "plastic", [8, 0, 0], round=0.4, face=[0, 0, 1])
    m.joint("switch", turned=0, **{"with": "cover"}, open=([0, 18, 3.4], [1, 0, 0], -16))
    with m.on("front", (0, 18, 3.7)):
        F.screws(m, "screws", 0.1, 13.6, 1.4, n=2)
    for s in m.parts:
        if s["of"] == "screws":
            s["at"][1] = 24.8 if s["id"] == "screws" else 11.2
    m.joint("wires", behind="cover")


@thing("power_socket", r"(power |wall |electrical |electric |plug |mains )(socket|outlet|point)|(usb )?(wall )?outlet|receptacle", WHITE, "floor")
def power_socket(m, c):
    F.wall(m, 44, 36)
    m.box("back box", (24, 14, 0.6), (0, 18, 0.2), "#8d949b", "metal", face=[0, 0, 1])
    for i, k in enumerate(("#8a5a34", "#2f6fae", "#5f9a4a")):
        m.cord("wires", [[-5 + 5 * i, 24, 0.6], [-5 + 5 * i, 21, 2], [-4 + 4 * i, 18, 1.4]], 0.7, k, "rubber", face=[0, 0, 1])
    m.box("cover", (26, 15, 1.4), (0, 18, 3), c, "plastic", round=0.6, face=[0, 0, 1])
    for x in (-6.4, 6.4):
        for a, b, w, h in ((-1.6, -1.6, 0.8, 1.6), (1.6, -1.6, 0.8, 1.6), (0, 1.6, 0.8, 1.8)):
            m.box("socket", (w, h, 0.1), (x + a, 17.4 + b, 3.74), BLACK, "paint", face=[0, 0, 1])
        m.box("switch", (2.2, 3, 0.8), (x, 22.6, 3.8), shade(c, 1.3), "plastic", [8, 0, 0], round=0.25, face=[0, 0, 1])
    with m.on("front", (0, 18, 3.7)):
        F.screws(m, "screws", 22.6, 0.1, 1.3, n=2)
    for n in ("socket", "switch"):
        m.joint(n, **{"with": "cover"})
    m.joint("wires", behind="cover")


@thing("fuse_box", r"(fuse|breaker|circuit breaker|electrical|distribution) (box|panel|board)|consumer unit|circuit breaker|breaker|fuse|rcd|mcb", "#dfe2e3", "floor")
def fuse_box(m, c):
    F.wall(m, 56, 44)
    m.box("body", (44, 26, 6), (0, 23, 3), c, "paint", round=0.6, face=[0, 0, 1])
    m.box("body", (40, 11, 0.4), (0, 23, 6.1), shade(c, 0.8), "paint")
    for i in range(9):
        x = -16 + 4 * i
        of = "main switch" if i == 0 else "tripped breaker" if i == 5 else "breakers"
        m.box(of, (3.6, 9, 2), (x, 23, 7), WHITE, "plastic", round=0.2, face=[0, 0, 1])
        m.box(of, (1.8, 3, 1.6), (x, 23 + (-1.6 if i == 5 else 1.6), 8.6), RED if i == 0 else "#2b3036", "plastic", round=0.3, face=[0, 0, 1], spot=[x, 23, 9.4])
    m.joint("tripped breaker", up=[0, 0.6, 0.6])
    m.joint("main switch", up=[0, 0.6, 0.6])
    with m.on("front", (0, 23, 9.8)):
        F.panel(m, "cover", 42, 20, "#cfdde4", 0.8, "top", "clear", deg=95)
    m.text("label", "FUSES", (9, 2.2), (0, 33.4, 6.05), c, "#5a646b")
    for n in ("tripped breaker", "main switch", "breakers"):
        m.joint(n, behind="cover")


@thing("ceiling_light", r"(ceiling |pendant |light |led |downlight |bathroom )?(light fitting|light fixture|ceiling light|lampshade|chandelier|downlight|spotlight|pendant|tube light|light)( bulb)?", "#f1ead8", "floor")
def ceiling_light(m, c):
    F.ceiling(m, 46, 26, 52)
    m.cyl("ceiling plate", 9, 1.6, (0, 51.2, 0), WHITE, "plastic", face=[0, -1, 0])
    m.cord("cable", [[0, 51, 0], [0, 44, 0], [0, 37, 0]], 0.7, "#e9e9e4", "rubber", face=[0, 0, 1])
    m.cyl("bulb holder", 4, 5, (0, 35.6, 0), DARK, "plastic", face=[0, 0, 1])
    m.cyl("bulb", 3, 2.6, (0, 32, 0), STEEL, "metal", face=[0, 0, 1])
    m.ball("bulb", 8, (0, 27.4, 0), "#fff0b8", "screen", face=[0, 0, 1])
    m.add("shade", "tube", c, "cloth", size=[26, 14, 26], at=[0, 30, -1], thick=0.4, face=[0, 0, 1])
    m.joint("bulb", out=[0, -9, 0])
    m.parts[-1]["form"], m.parts[-1]["finish"] = "tube", "clear"


@thing("desk_lamp", r"(desk|table|bedside|floor|standing|reading|standard) lamp|lamp", "#2f6f6a", "table")
def desk_lamp(m, c):
    m.cyl("base", 15, 1.8, (0, 0.9, 0), c, "metal")
    m.cord("arm", [[0, 1.6, -2], [-7, 14, -3], [-8, 16, -3]], 1.1, STEEL, "chrome")
    m.cyl("joint", 2.6, 2.4, (-8, 16, -3), DARK, "plastic", "z", face=[0, 0, 1])
    m.cord("upper arm", [[-8, 16, -3], [2, 28, -1], [3.4, 29, -1]], 1.1, STEEL, "chrome")
    m.cyl("shade", (12, 12), 9, (7, 27, 1), c, "metal", [0, 0, 42], taper=0.42, face=[0, 0, 1])
    m.ball("bulb", 5, (10, 23.4, 1), "#fff0b8", "screen")
    m.cyl("switch", 2, 0.8, (3.6, 2.2, 3.4), RED, "plastic")
    F.cable(m, "cable", [[-6, 0.8, -4], [-14, 0.4, -6], [-20, 0.4, 2]], BLACK)


@thing("power_strip", r"(power|extension|surge) (strip|lead|cord|cable|board|protector|bar|block)|multi[- ]?plug|adapter plug", "#f0f0ec", "table")
def power_strip(m, c):
    m.box("body", (36, 4, 8), (0, 2, 0), c, "plastic", round=1, face=[0, 1, 0])
    for i in range(4):
        with m.on("top", (-10 + 7.4 * i, 4, 0)):
            F.socket(m, "socket" if i == 1 else "other sockets", 5.6, 5.6, shade(c, 0.9))
    with m.on("top", (-15.6, 4, 0)):
        m.box("switch", (2.4, 4, 1), (0, 0, 0.4), RED, "screen", [8, 0, 0], round=0.3, face=[0, 0, 1])
    F.cable(m, "cable", [[18, 2, 0], [24, 0.6, 4], [27, 0.6, 12], [19, 0.6, 15]], c)
    m.box("plug", (4.4, 3.4, 5), (-10, 6.4, 0), DARK, "plastic", round=0.8, face=[0, 1, 0])
    m.cord("plug", [[-10, 8, 0], [-10, 11, 1], [-13, 12, 5], [-18, 0.6, 9]], 0.7, DARK, "rubber")


@thing("solar_panel", r"solar (panel|cell|module|array|light)s?|photovoltaic( panel)?", "#1d3557", "outdoors")
def solar_panel(m, c):
    with m.on(matrix([-32, 0, 0]), (0, 20, 0)):
        m.box("frame", (50, 32, 1.6), (0, 0, 0), "#c5cacf", "metal", round=0.2, face=[0, 0, 1])
        m.box("panel", (47.6, 29.6, 0.4), (0, 0, 0.8), c, "glass", face=[0, 0, 1])
        m.box("panel", (47.6, 29.6, 0.3), (0, 0, 0.7), c, "plastic")
        for i in range(7):
            m.box("cells", (0.24, 29.6, 0.1), (-20.4 + 6.8 * i, 0, 1.02), "#d6dde2", "paint", face=[0, 0, 1])
        for i in range(4):
            m.box("cells", (47.6, 0.24, 0.1), (0, -11.1 + 7.4 * i, 1.02), "#d6dde2", "paint")
        for x in (-20, 20):
            m.box("clamp", (3, 1.4, 1.6), (x, -16.4, 0.4), DARK, "metal", face=[0, 0, 1])
    for x in (-18, 18):
        m.cord("legs", [[x, 0.4, 13], [x, 8, 13]], 1.4, STEEL, "metal")
        m.cord("legs", [[x, 0.4, -13], [x, 31, -13]], 1.4, STEEL, "metal")
    m.box("junction box", (6, 4, 2), (0, 25, -7), BLACK, "plastic", round=0.4, face=[0, 0, -1])
    m.cord("cable", [[2, 24, -8], [12, 10, -12], [26, 0.6, -6], [27, 0.6, 8]], 0.7, BLACK, "rubber")


# ---------------------------------------------------------------- water and safety

@thing("water_purifier", r"(water|ro|reverse osmosis|under[- ]sink|kitchen|tap|sediment|carbon|aquarium)( water)? (purifier|filter|softener|filtration system)( cartridge| housing| system)?|(ro|water) (system|membrane)|filter cartridge", "#f2f4f4", "floor")
def water_purifier(m, c):
    F.wall(m, 56, 50)
    m.box("bracket", (44, 6, 5), (0, 42, 2.6), "#8d949b", "metal", round=0.4, face=[0, 0, 1])
    for i, (x, k, of) in enumerate(((-13, "#dfe9ee", "first filter"), (0, "#33383d", "filter"), (13, "#cfe0d6", "last filter"))):
        m.cyl("filter head" if i == 1 else "other heads", 10, 6, (x, 38, 7), "#2f6fae", "plastic", face=[0, 0, 1])
        m.cyl("housing" if i == 1 else "other housings", 9.4, 24, (x, 23, 7), "#bcd8e6", "clear", face=[0, 0, 1])
        m.cyl("housing" if i == 1 else "other housings", 9.8, 2, (x, 34, 7), "#9cc3d8", "clear")
        m.cyl(of, 6, 21, (x, 23.4, 7), k, "cloth", face=[0, 0, 1])
    m.joint("housing", out=[0, -9, 6])
    m.joint("filter", behind="housing", out=[0, -11, 8])
    m.cord("inlet pipe", [[-18, 38, 7], [-23, 38, 7], [-25, 34, 6], [-25, 1, 4]], 1.2, "#2f6fae", "plastic", face=[0, 0, 1])
    m.cord("outlet pipe", [[18, 38, 7], [22, 38, 7], [24, 42, 6], [24, 49, 5]], 1.2, WHITE, "plastic", face=[0, 0, 1])
    m.cyl("valve", 3, 3, (-25, 14, 4.4), BRASS, "brass", face=[0, 0, 1])
    m.box("valve", (5, 1, 1.4), (-24, 14, 6.8), RED, "plastic", round=0.4)
    m.joint("valve", turned=90)
    with m.on("front", (0, 38, 12)):
        F.button(m, "pressure button", 1.8, RED)


@thing("water_dispenser", r"water (dispenser|cooler)|water jug dispenser", "#eef0f0", "floor")
def water_dispenser(m, c):
    m.box("body", (22, 36, 20), (0, 18.4, 0), c, "plastic", round=1.4, face=[0, 0, 1])
    m.cyl("bottle", 17, 16, (0, 46, 0), "#8cc3df", "clear")
    m.cyl("bottle", 17, 3.4, (0, 39, 0), "#8cc3df", "clear", taper=1)
    m.box("body", (17, 11, 0.4), (0, 27, 10), "#cfd5d8", "plastic")
    for of, x, k in (("hot tap", -4, RED), ("cold tap", 4, "#2f6fae")):
        m.cyl(of, 2, 4, (x, 31, 11.4), WHITE, "plastic", "z", face=[0, 0, 1])
        m.box(of, (2.4, 1.2, 2), (x, 32.4, 12.4), k, "plastic", round=0.3)
        m.cyl(of, 1.2, 2, (x, 29.8, 12.8), WHITE, "plastic")
    m.box("drip tray", (15, 1.4, 6), (0, 21.6, 12.4), DARK, "plastic", round=0.4, face=[0, 1, 0])
    m.joint("drip tray", out=[0, 0, 6])


@thing("stop_valve", r"(stop|shut[- ]?off|gate|ball|water|mains|isolation|gas)( water)? (valve|tap|cock)|stopcock|water meter|gas meter|meter", "#c0392b", "table")
def stop_valve(m, c):
    m.cyl("pipe", 4.4, 46, (0, 9, 0), F.COPPER, "metal", "x", face=[0, 0, 1], spot=[-14, 9, 2.4])
    m.cyl("body", 7, 11, (0, 9, 0), BRASS, "brass", "x", face=[0, 0, 1])
    for x in (-6.4, 6.4):
        m.add("nut" if x < 0 else "other nut", "hex", BRASS, "brass", size=[7.6, 2.8, 7.6], at=[x, 9, 0], turn=[0, 0, 90], face=[0, 0, 1])
    m.cyl("stem", 2.6, 6, (0, 14.4, 0), BRASS, "brass")
    m.ring("handle", 13, 1.6, (0, 18, 0), c, "paint", face=[0, 1, 0], spot=[0, 18.6, 0])
    for a in (0, 60, 120):
        x, z = 6 * math.cos(math.radians(a)), 6 * math.sin(math.radians(a))
        m.cord("handle", [[-x, 18, -z], [x, 18, z]], 1.1, c, "paint")
    m.cyl("handle", 3.4, 2, (0, 18, 0), c, "paint")
    for x in (-19, 19):
        m.cord("clips", [[x, 0.4, -3], [x, 6, -3], [x, 11.6, 0], [x, 6, 3], [x, 0.4, 3]], 0.9, STEEL, "metal")
    m.joint("handle", turned=120)


@thing("gas_cylinder", r"(gas|propane|butane|lpg|oxygen|helium) (cylinder|bottle|tank|canister|regulator)|regulator", "#c0392b", "floor")
def gas_cylinder(m, c):
    m.add("cylinder", "capsule", c, "paint", size=[26, 38, 26], at=[0, 21, 0], face=[0, 0, 1])
    m.cyl("cylinder", 22, 3, (0, 1.6, 0), shade(c, 0.7), "paint")
    m.add("collar", "tube", shade(c, 0.8), "paint", size=[15, 8, 15], at=[0, 42, 0], thick=0.7, face=[0, 0, 1])
    m.cyl("valve", 3.4, 6, (0, 43, 0), BRASS, "brass", face=[0, 0, 1])
    m.cyl("valve", 6, 1.8, (0, 47, 0), "#2b2f35", "plastic", face=[0, 1, 0])
    m.cyl("regulator", 8, 3, (0, 43, 8), "#8d949b", "metal", "z", face=[0, 0, 1])
    m.cyl("regulator", 3, 4, (0, 43, 4), BRASS, "brass", "z")
    m.cord("hose", [[0, 43, 9.6], [2, 41, 13], [12, 26, 17], [19, 4, 14], [26, 1, 10]], 1.5, "#d9772b", "rubber")
    m.text("label", "GAS", (10, 5), (0, 24, 13.05), WHITE, RED, bend=13)
    m.joint("valve", turned=120)


@thing("fire_extinguisher", r"(fire )?extinguisher", RED, "floor")
def fire_extinguisher(m, c):
    m.add("cylinder", "capsule", c, "paint", size=[16, 40, 16], at=[0, 20.6, 0], face=[0, 0, 1])
    m.cyl("cylinder", 14, 2, (0, 1, 0), BLACK, "rubber")
    m.cyl("valve", 5, 5, (0, 42.4, 0), BRASS, "brass", face=[0, 0, 1])
    m.box("handle", (3, 1.4, 13), (0, 45.4, 4), BLACK, "metal", round=0.5, face=[0, 1, 0])
    m.box("lever", (3, 1.4, 13), (0, 48.6, 4), BLACK, "metal", [-8, 0, 0], round=0.5, face=[0, 1, 0])
    m.joint("lever", up=[0, 1.4, 0], open=([0, 47, -2], [1, 0, 0], 10))
    m.ring("pin", 4.4, 0.6, (5.6, 47, 0), "#e6c13d", "metal", [90, 0, 0], face=[1, 0, 0])
    m.cyl("pin", 0.6, 6, (1.4, 47, 0), STEEL, "metal", "x")
    m.joint("pin", out=[10, 0, 0])
    m.cyl("gauge", 3.6, 1.2, (0, 42.6, 3), WHITE, "plastic", "z", face=[0, 0, 1])
    m.box("gauge", (0.3, 1.4, 0.1), (0.3, 43, 3.7), "#3f8f4f", "paint", [0, 0, -20])
    m.cord("hose", [[-2.6, 42.4, 0], [-8, 43, 0], [-10.6, 34, 0], [-8.8, 30, 0], [-10, 38, 0], [-14, 40.4, 0]], 1.5, BLACK, "rubber")
    m.cyl("nozzle", 3.8, 7, (-17.4, 40, 0), BLACK, "plastic", [0, 0, -83], taper=0.6)
    m.text("label", "FIRE EXTINGUISHER", (12, 9), (0, 24, 8.06), WHITE, RED, bend=8)


@thing("safe", r"(gun |wall |key |security )?safe|strong ?box|cash box|combination lock", "#4a5058", "table")
def safe(m, c):
    m.box("body", (34, 30, 24), (0, 16, -2), c, "metal", round=0.6, face=[0, 0, 1])
    F.feet(m, "feet", 32, 22, 0, 2.4)
    m.box("inside", (27, 23, 0.4), (0, 16, 10.1), "#1c2024", "paint", face=[0, 0, 1])
    m.box("shelf", (27, 0.7, 4), (0, 16, 8.4), STEEL, "metal")
    with m.on("front", (0, 16, 10.3)):
        F.panel(m, "door", 29, 25, shade(c, 1.1), 2.6, "left", "metal")
    with m.on("front", (3, 18, 12.9)):
        F.knob(m, "dial", 8, BLACK)
    with m.on("front", (3, 10, 12.9)):
        F.lever(m, "handle", 9, STEEL, finish="chrome")
    for n in ("dial", "handle"):
        m.joint(n, **{"with": "door"})
    m.joint("inside", behind="door")


@thing("door_lock", r"(door|front door|deadbolt|cylinder|euro|smart|yale|mortice|mortise)[- ](lock|cylinder|bolt|latch|deadbolt)|deadbolt|lock cylinder|door ?handle|door ?knob|key ?hole|strike plate", BRASS, "floor")
def door_lock(m, c):
    """Close up: the edge of a door with its lock, handle and key."""
    m.box("door", (34, 44, 4), (3, 22, 0), WOOD, "wood", face=[0, 0, 1])
    m.box("plate", (8, 26, 0.7), (-6, 24, 2.3), c, "brass", round=0.3, face=[0, 0, 1])
    m.cyl("handle", 3.4, 4, (-6, 30, 4.4), c, "brass", "z", face=[0, 0, 1])
    m.cord("handle", [[-6, 30, 6], [0, 30.4, 6.6], [7, 29.6, 6.2]], 2, c, "brass")
    m.joint("handle", turned=-35)
    m.cyl("cylinder", 4.4, 2.2, (-6, 18, 3), STEEL, "chrome", "z", face=[0, 0, 1])
    m.box("cylinder", (0.5, 2, 0.1), (-6, 18, 4.16), BLACK, "paint")
    m.joint("cylinder", out=[0, 0, 9])
    m.box("key", (0.5, 1.6, 6), (-6, 18, 7), "#d6d9dc", "metal", face=[0, 0, 1], spot=[-6, 18, 13])
    m.cyl("key", 5, 0.6, (-6, 18, 11.6), "#d6d9dc", "metal", "x")
    m.joint("key", out=[0, 0, 8], turned=90)
    m.box("edge plate", (0.5, 20, 3), (-14.3, 22, 0), c, "brass", face=[-1, 0, 0])
    m.box("latch", (3, 3.4, 1.8), (-15.4, 30, 0), STEEL, "metal", round=0.4, face=[-1, 0, 0])
    m.box("bolt", (3.4, 4.4, 1.8), (-15.6, 18, 0), STEEL, "metal", round=0.2, face=[-1, 0, 0])
    m.joint("bolt", out=[3, 0, 0])
    with m.on("front", (-6, 24, 2.6)):
        F.screws(m, "screws", 0.1, 23, 1.5, n=2)
    for i, s in enumerate(p for p in m.parts if p["of"] == "screws"):
        s["at"][1] = 35.4 if i == 0 else 12.6
    m.screw("fixing screw", (-14.5, 14, 0), 1.5, 3, (-1, 0, 0))


@thing("key", r"((house|door|spare|car|front door) )?keys?|key ?ring", BRASS, "table")
def key(m, c):
    m.ring("bow", 9, 1.6, (-8, 1, 0), c, "brass", spot=[-8, 1.8, -4])
    m.box("shaft", (17, 1, 2.4), (5, 1, 0), c, "brass", round=0.3)
    for i, h in enumerate((1.4, 2.2, 1.2, 1.8)):
        m.box("teeth", (1.6, 1, h), (5.4 + 2.2 * i, 1, 1.2 + h / 2), c, "brass")
    m.ring("key ring", 11, 0.5, (-14.6, 0.6, 1.6), STEEL, "chrome")


@thing("car_key", r"(car|key|remote|vehicle|garage|gate) (key|fob|remote)( fob)?( battery)?|key ?fob|fob|garage (door )?opener", "#2b2f35", "table")
def car_key(m, c):
    """Drawn large, lying on its back: the shell comes apart over a coin cell."""
    out = [[-8, -5], [-4, -6], [6, -5], [9, -2.4], [9, 2.4], [6, 5], [-4, 6], [-8, 5]]
    m.slab("lower half", out, 1.4, (-2, 0.7, 0), shade(c, 0.8), "plastic", round=0.6)
    with m.on("top", (-3, 1.4, 0)):
        F.board(m, "circuit board", 13, 8)
        F.coin(m, "battery", 6.4, 0.6)
    m.slab("upper half", out, 1.6, (-2, 3.4, 0), c, "plastic", round=0.7)
    for i, (x, w) in enumerate(((-6.4, "LOCK"), (-1.8, "OPEN"), (2.8, "BOOT"))):
        m.box("buttons", (3.8, 0.6, 5), (x, 4.4, 0), "#59626a", "rubber", round=0.25)
        with m.on("top", (x, 4.72, 0)):
            m.text("buttons", w, (3.2, 1.6), (0, 0, 0), "#59626a", WHITE)
    m.joint("buttons", **{"with": "upper_half"})
    m.box("key blade", (15, 0.8, 2.2), (14, 1.6, 0), "#d3d7da", "chrome", round=0.2)
    for i in range(4):
        m.box("key blade", (1.4, 0.8, 0.8), (11 + 2.6 * i, 1.6, 1.4), "#d3d7da", "chrome")
    m.ring("key ring", 8, 0.5, (-13.4, 1.6, 0), STEEL, "chrome")
    m.joint("upper half", flat=False)
    for n in ("battery", "circuit board"):
        m.joint(n, behind="upper_half")
    m.joint("battery", out=[0, 5, 3])


@thing("mailbox", r"(mail|letter|post) ?box", "#9c2f2f", "outdoors")
def mailbox(m, c):
    m.box("post", (5, 24, 5), (0, 12, 0), WOOD, "wood")
    m.box("body", (17, 14, 28), (0, 30, 0), c, "metal", round=2, face=[0, 0, 1])
    with m.on("front", (0, 30, 14)):
        F.panel(m, "door", 15.4, 12.6, shade(c, 1.1), 1, "bottom")
        m.cyl("handle", 2, 1.4, (0, 4.4, 1.6), STEEL, "chrome", "z", face=[0, 0, 1])
    m.joint("handle", **{"with": "door"})
    m.box("flag", (0.6, 8, 1.4), (9, 34, 2), "#e6c13d", "paint", face=[1, 0, 0])
    m.box("flag", (0.6, 3.4, 5), (9, 36.4, 4), "#e6c13d", "paint")
    m.joint("flag", turned=-90)


@thing("garage_door", r"garage( door)?|roller (door|shutter)|shutter", "#dfe2e0", "floor")
def garage_door(m, c):
    for x in (-26, 26):
        m.box("frame", (5, 46, 4), (x, 23, -1), "#b9b3a6", "paint", face=[0, 0, 1])
        m.box("track" if x > 0 else "other track", (1.4, 42, 1.4), (x * 0.9, 21, 2), STEEL, "metal", face=[0, 0, 1])
    m.box("frame", (57, 6, 4), (0, 47, -1), "#b9b3a6", "paint")
    for i in range(5):
        m.box("door", (45, 7.8, 1.6), (0, 4 + 8.1 * i, 0.4), c, "paint", round=0.4, face=[0, 0, 1])
    m.box("handle", (7, 1.6, 1.4), (0, 9, 2), BLACK, "metal", round=0.4, face=[0, 0, 1])
    m.cyl("spring", 3, 38, (0, 45, 3.4), DARK, "metal", "x", form="coil", thick=0.6, turns=28, face=[0, 0, 1])
    for x in (-21, 21):
        m.cyl("rollers", 2.2, 1.6, (x * 1.08, 12, 2), WHITE, "plastic", "z", face=[0, 0, 1])
    m.joint("handle", **{"with": "door"})
    m.joint("door", up=[0, 17, 0], open=([0, 40, 0.4], [1, 0, 0], -70))


@thing("ladder", r"(step )?ladder|step ?stool", "#c5cacf", "floor")
def ladder(m, c):
    for x in (-10, 10):
        m.cord("frame", [[x, 0.4, 10], [x * 0.8, 52, -1]], 1.8, c, "metal", face=[0, 0, 1])
        m.cord("back legs", [[x, 0.4, -14], [x * 0.8, 51, -2]], 1.6, shade(c, 0.8), "metal")
    for i in range(6):
        y = 7 + 8 * i
        k = y / 52
        m.box("step" if i == 2 else "other steps" if i < 5 else "platform", (19.6 - 3.4 * k, 1.2, 4.4), (0, y, 10 - 11 * k), DARK if i < 5 else RED, "rubber", round=0.3)
    m.cord("brace", [[-9, 22, 5.4], [-9.4, 21, -8]], 0.7, STEEL, "metal", face=[-1, 0, 0])
    for x in (-10, 10):
        m.cyl("feet", 2.6, 2, (x, 1, 10), BLACK, "rubber")


@thing("bin", r"(rubbish|trash|garbage|waste|recycling|wheelie|dust|kitchen|pedal|compost)[- ]?(bin|can|basket)|wheelie bin|bin|composter|dumpster", "#4f6f5a", "floor")
def bin_(m, c):
    m.cyl("body", (22, 22), 38, (0, 19.4, 0), c, "plastic", face=[0, 0, 1])
    m.cyl("rim", 23.4, 1.8, (0, 38, 0), shade(c, 0.75), "plastic")
    m.cyl("inside", 20, 0.4, (0, 39, 0), "#1c1f22", "paint")
    m.ball("bag", (21, 5, 21), (0, 38, 0), "#e9ebec", "clear")
    m.cyl("lid", 24, 2.6, (0, 41, 0), shade(c, 0.85), "plastic", taper=0.8)
    m.joint("lid", open=([0, 40, -11.6], [1, 0, 0], -85))
    m.box("pedal", (7, 1.2, 5), (0, 2.4, 12.6), STEEL, "metal", round=0.4)
    for n in ("bag", "inside"):
        m.joint(n, behind="lid")


@thing("fireplace", r"(wood|log|pellet|multi ?fuel)[- ]?(burning )?(stove|burner|fire)|fireplace|hearth", "#2f3338", "floor")
def fireplace(m, c):
    m.box("hearth", (48, 2, 32), (0, 1, 2), "#8a8f93", "foam")
    F.legs(m, "legs", 34, 22, 8, 2.4, c)
    m.box("body", (34, 28, 22), (0, 21, 0), c, "metal", round=0.8, face=[0, 0, 1])
    m.box("body", (37, 2, 25), (0, 36, 0), shade(c, 1.1), "metal", round=0.6)
    m.box("fire", (24, 15, 0.4), (0, 23, 11.1), "#2a1510", "paint", face=[0, 0, 1])
    for x, k, h in ((-6, "#f08a24", 9), (0, "#f6c343", 11), (6, "#e8602c", 8)):
        m.add("flames", "cone", k, "screen", size=[6, h, 1.2], at=[x, 17 + h / 2, 11.6])
    m.fault("flames")
    m.cyl("logs", 3.4, 20, (0, 17, 11.8), "#6b4326", "wood", "x", face=[0, 0, 1])
    with m.on("front", (0, 22, 12.4)):
        F.door(m, "door", 28, 19, shade(c, 1.15), "left", True)
        with m.on("front", (11.6, 0, 1.4)):
            F.bar(m, "handle", 1, 5, BRASS)
    m.joint("handle", **{"with": "door"})
    with m.on("front", (0, 10, 11)):
        F.drawer(m, "ash pan", 22, 4, shade(c, 0.9), 14)
    m.cyl("flue", 7, 20, (0, 46.6, -4), c, "metal", face=[0, 0, 1])
    for n in ("fire", "flames", "logs"):
        m.joint(n, behind="door")


@thing("mirror", r"(bathroom |wall |hand |full[- ]length )?mirror", "#a9713f", "floor")
def mirror(m, c):
    F.wall(m, 50, 52)
    m.box("frame", (32, 42, 1.8), (0, 28, 1), c, "wood", round=0.5, face=[0, 0, 1])
    m.box("mirror", (28, 38, 0.3), (0, 28, 2.02), "#dfe9ee", "chrome", face=[0, 0, 1])
    m.joint("mirror", **{"with": "frame"})


# ---------------------------------------------------------------- kitchen

@thing("gas_stove", r"(gas|electric|induction|kitchen|camping|ceramic) (stove|hob|cooktop|cooker|burner|range)|(stove|hob|burner|cooktop)( (top|burner|knob|head|ring|cap|igniter|ignition))?|cooktop|igniter|burner cap", "#c5cacf", "kitchen")
def gas_stove(m, c):
    m.box("body", (50, 5, 32), (0, 2.6, 0), c, "metal", round=0.6, face=[0, 1, 0], spot=[0, 5.2, 0])
    for i, x in enumerate((-13, 13)):
        o = "other " if i == 0 else ""
        m.cyl(f"{o}burner", 11, 1, (x, 5.5, -3), "#8a939a", "metal")
        m.cyl(f"{o}burner", 7.4, 1.8, (x, 6.6, -3), "#aab1b7", "metal")
        m.row(f"{o}burner", [[a, 6.9, b - 3] for a, _, b in arc(28, 3.8, cx=x)], (0.4, 1.0, 0.3), "#2b2f35", "paint", closed=True, gap=0.9)
        m.cyl(f"{o}burner cap", 6, 0.9, (x, 8, -3), "#2b2f35", "paint")
        m.cyl(f"{o}igniter", 0.8, 2, (x + 4.8, 7, -3), WHITE, "plastic")
        for a in range(4):
            u, v = math.cos(math.radians(45 + 90 * a)), math.sin(math.radians(45 + 90 * a))
            m.cord(f"{o}pan support", [[x + 9.6 * u, 5.4, -3 + 9.6 * v], [x + 9 * u, 10, -3 + 9 * v], [x + 2.6 * u, 10, -3 + 2.6 * v]], 0.9, "#23272b", "metal", spot=[x + 6, 10.4, 3] if a == 0 else None)
        m.ring(f"{o}pan support", 19, 0.9, (x, 5.8, -3), "#23272b", "metal")
        with m.on("front", (x, 2.7, 16)):
            F.knob(m, f"{o}knob", 4, "#2b2f35")
    for n in ("burner cap", "burner", "igniter"):
        m.joint(n, behind="pan_support")
    m.joint("burner", behind="burner_cap")
    for i in range(12):
        a = math.radians(30 * i)
        m.add("flame", "cone", "#3f8fe0", "screen", size=[1, 2.2, 1], at=[13 + 4.4 * math.cos(a), 8.2, -3 + 4.4 * math.sin(a)])
    m.fault("flame")


@thing("rice_cooker", r"(rice|slow|pressure|multi|electric pressure|instant)[- ]?(cooker|pot)|instant ?pot|steamer|crock ?pot|bread ?maker|yogurt maker", "#e9e6df", "table")
def rice_cooker(m, c):
    m.add("body", "cup", c, "plastic", size=[27, 18, 27], at=[0, 10, 0], face=[0, 0, 1], spot=[0, 5, 13.6])
    F.feet(m, "feet", 18, 18, 0, 2)
    m.add("inner pot", "cup", "#5b6269", "metal", size=[23.4, 15.4, 23.4], at=[0, 12, 0], face=[0, 1, 0], spot=[0, 19.6, 0])
    m.ring("inner pot", 23.6, 0.7, (0, 19.5, 0), "#8d949b", "metal")
    m.ring("seal", 24, 0.8, (0, 19.6, 0), "#d9dcdc", "rubber")
    m.ball("lid", (27.4, 11, 27.4), (0, 20, 0), shade(c, 1.4), "plastic", form="dome")
    m.parts[-1]["at"] = [0, 22.8, 0]
    m.parts[-1]["size"] = [27.4, 5.6, 27.4]
    m.cyl("steam valve", 3.4, 1.6, (0, 26, -5), DARK, "plastic")
    m.cord("handle", [[-5, 24.6, 5], [-4, 28, 5], [4, 28, 5], [5, 24.6, 5]], 1.4, DARK, "plastic")
    m.joint("lid", open=([0, 19.6, -13.4], [1, 0, 0], -80))
    m.joint("steam valve", **{"with": "lid"}, turned=60)
    m.joint("handle", **{"with": "lid"})
    m.joint("seal", behind="lid")
    m.joint("inner pot", behind="lid", out=[0, 20, 8])
    with m.on("front", (0, 9, 12.9)):
        F.panel(m, "control panel", 11, 11, "#2b3036", 1.2)
        F.screen(m, "display", 7, 3, "0:25", 1.2)
    with m.on("front", (0, 5.8, 14.1)):
        F.button(m, "button", 1.8, "#e08a2b", 0, 2, 4)
    F.cable(m, "power cable", [[12, 3, -7], [20, 0.6, -8], [27, 0.6, 0]], BLACK)


@thing("sous_vide", r"(sous ?vide|immersion)( (machine|stick|cooker|circulator|device|wand|heater|precision cooker))?|(water|immersion) circulator|precision cooker", "#2b3036", "kitchen")
def sous_vide(m, c):
    """The stick that hangs in a pot of water."""
    m.cyl("body", 5.2, 15, (0, 7.6, 0), STEEL, "chrome", face=[0, 0, 1])
    m.row("body", [[0, 1, 0], [0, 4.6, 0]], (0.5, 5.6, 5.6), DARK, "metal", gap=1.1, piece="round")
    m.cyl("body", 6.6, 15, (0, 22.2, 0), c, "plastic")
    m.cyl("control panel", 6.7, 1, (0, 30, 0), BLACK, "plastic", face=[0, 1, 0])
    with m.on("front", (0, 25.2, 3.1)):
        F.screen(m, "display", 4, 2.6, "56.5", 0.6)
    m.cyl("button", 1.4, 0.6, (0, 21.6, 3.4), "#e08a2b", "plastic", "z", face=[0, 0, 1])
    m.box("clip", (3, 9, 1.4), (0, 13.2, -5), DARK, "plastic", round=0.4, face=[0, 0, -1])
    m.box("clip", (3, 1.6, 4), (0, 17.2, -3.4), DARK, "plastic", round=0.4)
    m.cord("power cable", [[0, 29, -2.6], [2, 18, -7], [5, 5, -9], [12, 1.4, -9], [22, 1, -4]], 0.8, BLACK, "rubber")
    m.box("power cable", (3, 2, 2.4), (23, 1.1, -3.6), BLACK, "plastic", round=0.4)
    for n in ("control panel", "display", "button", "power cable", "clip"):
        m.joint(n, **{"with": "body"})


@thing("coffee_machine", r"(coffee|espresso|cappuccino|nespresso|pod|capsule|filter coffee|drip)[- ]?(machine|maker)|(espresso|coffee) (machine|maker) (head|filter|basket)|portafilter|coffee ?maker|keurig", "#33383d", "table")
def coffee_machine(m, c):
    m.box("body", (24, 5, 26), (0, 2.6, 0), c, "plastic", round=1, face=[0, 0, 1])
    m.box("body", (24, 30, 10), (0, 18, -8), c, "plastic", round=1, face=[0, 0, 1])
    m.box("body", (24, 9, 22), (0, 32, -1), c, "plastic", round=1.2, face=[0, 0, 1])
    with m.on("front", (0, 32.6, 10)):
        m.box("body", (20, 5.4, 0.3), (0, 0, 0.1), "#c5cacf", "chrome")
        F.button(m, "button", 2.4, WHITE, 0.3, 3, 4.4)
        F.lamp(m, "light", 0.9, "#7ed6a5", 0.3)
    m.parts[-1]["at"][0] += 8.6
    m.cyl("brew head", 9, 3, (0, 26.4, 3), STEEL, "chrome", face=[0, 0, 1])
    m.cyl("filter holder", 8.4, 3, (0, 23.6, 3), STEEL, "chrome", face=[0, 0, 1], spot=[0, 23.6, 14])
    m.cyl("filter holder", 2.6, 12, (0, 23.4, 11.6), BLACK, "plastic", "z")
    m.cyl("filter holder", 1.6, 2, (0, 21.4, 3), STEEL, "chrome")
    m.joint("filter holder", turned=-45, out=[0, -3, 7])
    m.box("drip tray", (18, 1.4, 14), (0, 5.6, 5), STEEL, "metal", round=0.3, face=[0, 1, 0])
    m.row("drip tray", [[-7.6, 6.4, 5], [7.6, 6.4, 5]], (0.7, 0.1, 11), BLACK, "paint", gap=1.7)
    m.joint("drip tray", out=[0, 0, 9])
    m.add("cup", "cup", WHITE, "plastic", size=[7, 6.4, 7], at=[0, 9.6, 3])
    m.box("water tank", (9, 24, 9), (17, 14, -8), "#a9d3e2", "clear", round=0.8, face=[1, 0, 0])
    m.box("water tank", (8, 13, 8), (17, 8.6, -8), "#7fbcd6", "glass")
    m.box("tank lid", (9.4, 1.2, 9.4), (17, 26.6, -8), c, "plastic", round=0.4)
    m.joint("tank lid", **{"with": "water_tank"})
    m.joint("water tank", out=[0, 9, 0])
    m.cord("steam wand", [[-9, 28, 5], [-10, 24, 7], [-10.4, 13, 9]], 1, STEEL, "chrome")


@thing("air_fryer", r"air ?fryer|deep (fat )?fryer|fryer", "#2b2f35", "table")
def air_fryer(m, c):
    m.box("body", (26, 31, 27), (0, 16.6, -1), c, "plastic", round=5, face=[0, 0, 1])
    F.feet(m, "feet", 20, 20, 0, 2.2)
    with m.on("front", (0, 26, 12.6)):
        F.screen(m, "display", 12, 4, "180°C")
    m.box("inside", (21, 12, 0.3), (0, 11.4, 12.6), "#14171a", "paint", face=[0, 0, 1])
    m.box("basket", (20, 11, 18), (0, 11, 3.6), "#4a5056", "metal", round=0.8, face=[0, 0, 1])
    m.box("basket", (22, 13, 2), (0, 11.4, 13.6), shade(c, 1.15), "plastic", round=0.8, face=[0, 0, 1])
    m.cord("handle", [[0, 13, 14], [0, 13.6, 20], [0, 11, 22.4], [0, 6, 21.6]], 3, STEEL, "metal", face=[0, 0, 1])
    m.joint("basket", out=[0, 0, 15])
    m.joint("handle", **{"with": "basket"})


@thing("stand_mixer", r"(stand|hand|kitchen|dough|cake|electric)[- ](mixer|whisk|beater)|kitchen ?aid|dough mixer", "#b5342c", "table")
def stand_mixer(m, c):
    m.box("base", (20, 4, 34), (0, 2, 0), c, "paint", round=1.8, face=[0, 0, 1])
    m.box("stand", (10, 20, 9), (0, 13, -11), c, "paint", round=2.4)
    m.add("head", "capsule", c, "paint", size=[12, 32, 12], at=[0, 28, -1], turn=[90, 0, 0], face=[0, 1, 0])
    m.cyl("head", 6, 1.4, (0, 28, 15), STEEL, "chrome", "z")
    m.cyl("beater", 1.6, 8, (0, 20, 5), STEEL, "chrome")
    for a in (0, 60, 120):
        x, z = 4 * math.cos(math.radians(a)), 4 * math.sin(math.radians(a))
        m.cord("beater", [[0, 17, 5], [x, 13, 5 + z], [x * 0.7, 8.6, 5 + z * 0.7], [0, 7, 5], [-x * 0.7, 8.6, 5 - z * 0.7], [-x, 13, 5 - z], [0, 17, 5]], 0.4, STEEL, "chrome")
    m.add("bowl", "cup", STEEL, "chrome", size=[19, 12, 19], at=[0, 10.2, 5], face=[0, 0, 1])
    m.cyl("speed lever", 1.4, 4, (7, 27, -4), BLACK, "plastic", "x", face=[1, 0, 0])
    for n in ("beater", "speed lever"):
        m.joint(n, **{"with": "head"})
    m.joint("head", open=([0, 24, -12], [1, 0, 0], -38))
    m.joint("bowl", out=[0, 0, 14])


@thing("bbq", r"(gas |charcoal |kettle )?(bbq|barbecue|barbeque|grill)( burner| grate)?|smoker", "#2b2f33", "outdoors")
def bbq(m, c):
    for a in (90, 210, 330):
        x, z = math.cos(math.radians(a)), math.sin(math.radians(a))
        m.cord("legs", [[15 * x, 0.6, 15 * z], [8 * x, 24, 8 * z]], 1.4, STEEL, "metal")
    m.add("bowl", "cup", c, "paint", size=[34, 14, 34], at=[0, 28, 0], face=[0, 0, 1])
    for i in range(16):
        a, r = 2.4 * i, 2.8 * math.sqrt(i)
        m.ball("coals", 4, (r * math.cos(a), 30, r * math.sin(a)), "#d9552b" if i % 3 == 0 else "#3a3533", "cloth")
    m.ring("grate", 32, 0.7, (0, 34, 0), STEEL, "chrome", spot=[0, 34.6, 4])
    for i in range(-5, 6):
        w = math.sqrt(max(1, 15.6 ** 2 - (2.7 * i) ** 2))
        m.cord("grate", [[2.7 * i, 34, -w], [2.7 * i, 34, w]], 0.5, STEEL, "chrome")
    m.ball("lid", (35, 14, 35), (0, 42, -1), c, "paint", form="dome")
    m.cord("handle", [[-4, 48.6, 0], [-4, 51.6, 0], [4, 51.6, 0], [4, 48.6, 0]], 1.2, WOOD, "wood")
    m.joint("handle", **{"with": "lid"})
    m.joint("lid", open=([0, 35, -17], [1, 0, 0], -75))
    m.cyl("vent", 4, 0.8, (0, 24.6, 14), STEEL, "metal", "z", face=[0, 0, 1])
    for n in ("coals", "grate"):
        m.joint(n, behind="lid")
    m.joint("coals", behind="grate")


@thing("sink_unit", r"garbage disposal|waste disposal|insinkerator|food waste disposer", STEEL, "floor")
def sink_unit(m, c):
    m.box("worktop", (52, 2.4, 32), (0, 48, 0), "#b9ab94", "foam")
    m.box("sink", (30, 13, 22), (0, 42, 0), c, "metal", round=2, face=[0, 0, 1])
    m.cyl("disposal unit", 15, 20, (0, 23, 0), "#4a5058", "metal", face=[0, 0, 1])
    m.cyl("disposal unit", 11, 4, (0, 34, 0), STEEL, "metal")
    m.ring("mounting ring", 13, 1.8, (0, 35, 0), STEEL, "chrome", face=[0, 0, 1])
    m.cyl("reset button", 2.4, 1, (0, 12.6, 0), RED, "plastic", face=[0, 0, 1], spot=[0, 12, 1])
    m.cord("waste pipe", [[7, 30, 0], [14, 30, 0], [17, 26, 0], [17, 12, 0], [22, 9, 0]], 3.4, WHITE, "plastic", face=[0, 0, 1])
    m.joint("mounting ring", turned=40)


@thing("sewing_machine", r"sewing machine|overlocker|serger|bobbin( case)?", "#eceae4", "table")
def sewing_machine(m, c):
    m.box("base", (44, 6, 18), (0, 3, 0), c, "plastic", round=1.2, face=[0, 0, 1])
    m.box("body", (11, 24, 13), (15.6, 17, 0), c, "plastic", round=2, face=[0, 0, 1])
    m.box("arm", (40, 10, 12), (0, 27, 0), c, "plastic", round=2.4, face=[0, 0, 1])
    m.box("head", (10, 13, 11), (-15, 21.6, 0), c, "plastic", round=1.6, face=[0, 0, 1])
    m.cyl("needle bar", 1.4, 5, (-15, 13.4, 0), STEEL, "chrome")
    m.add("needle", "cone", STEEL, "chrome", size=[0.7, 5, 0.7], at=[-15, 9.4, 0], turn=[180, 0, 0], face=[0, 0, 1])
    m.box("presser foot", (3, 0.7, 4), (-15, 7.4, 0.4), STEEL, "metal", round=0.2, face=[0, 0, 1])
    m.cyl("presser foot", 0.8, 6, (-13.6, 10.4, 0), STEEL, "metal")
    m.box("needle plate", (10, 0.3, 9), (-14, 6.1, 0), STEEL, "metal")
    m.box("bobbin cover", (6, 0.4, 5), (-14, 6.3, 6), "#bcd8e6", "clear", face=[0, 1, 0])
    m.cyl("bobbin", 3.6, 1.4, (-14, 5.6, 6), RED, "cloth")
    m.joint("bobbin", behind="bobbin_cover", out=[0, 6, 2])
    m.cyl("thread", 4.4, 6, (8, 35.4, -2), "#c0392b", "cloth")
    m.cyl("thread", 5, 0.6, (8, 38.8, -2), WHITE, "plastic")
    m.cord("top thread", [[8, 38, -2], [-2, 33, 1], [-12, 32.4, 4], [-15, 28, 6.2], [-15, 16, 6], [-15, 9, 0.4]], 0.22, "#c0392b", "cloth", face=[0, 0, 1])
    m.cyl("hand wheel", 11, 2.6, (22.4, 27, 0), DARK, "plastic", "x", face=[1, 0, 0])
    with m.on("front", (13, 27, 6)):
        F.knob(m, "stitch dial", 5, DARK)
    with m.on("front", (15.6, 14, 6.5)):
        F.button(m, "button", 2, "#5fa8c8", 0, 2)
    m.joint("hand wheel", turned=120)


@thing("ironing_board", r"ironing board", "#6f8fa6", "floor")
def ironing_board(m, c):
    m.slab("board", [[-26, -5], [-20, -8], [24, -8.6], [28, -6], [28, 6], [24, 8.6], [-20, 8], [-26, 5]], 2, (0, 40, 0), c, "cloth", round=0.8)
    for z in (-5, 5):
        m.cord("legs", [[-18, 0.6, z], [16, 39, z]], 1.3, STEEL, "metal", face=[0, 0, 1])
        m.cord("legs", [[18, 0.6, z], [-14, 39, z]], 1.3, STEEL, "metal")
    m.box("lever", (6, 0.8, 1.4), (12, 37.6, 9), RED, "plastic", face=[0, 0, 1])


@thing("cardboard_box", r"(cardboard|moving|packing|shipping|parcel|delivery|storage|gift|present|wrapped|shoe|tool)[- ]?box|parcel|package|(wrapped )?(gift|present)", "#c39a6b", "table")
def cardboard_box(m, c):
    m.box("box", (28, 17, 20), (0, 8.6, 0), c, "paper", face=[0, 0, 1])
    m.box("inside", (26.8, 0.2, 18.8), (0, 17.2, 0), shade(c, 0.5), "paper")
    for z, of in ((-1, "back flap"), (1, "front flap")):
        m.box(of, (27.6, 0.4, 9.8), (0, 17.6, 5 * z), shade(c, 1.12), "paper", face=[0, 1, 0])
        m.joint(of, open=([0, 17.4, 10 * z], [1, 0, 0], 115 * z))
    for x, of in ((-1, "left flap"), (1, "right flap")):
        m.box(of, (9.6, 0.3, 19.6), (9 * x, 17.32, 0), shade(c, 0.95), "paper", face=[0, 1, 0])
        m.joint(of, open=([13.8 * x, 17.3, 0], [0, 0, 1], -115 * x))
    m.box("tape", (28.2, 0.14, 3), (0, 17.9, 0), "#d9c08a", "plastic", face=[0, 1, 0])
    for x in (-14.05, 14.05):
        m.box("tape", (0.14, 5, 3), (x, 15.4, 0), "#d9c08a", "plastic")
    m.text("label", "PARCEL", (9, 5), (6, 7, 10.03), WHITE)


@thing("paint_can", r"(paint|varnish|primer|stain|emulsion|gloss|lacquer|wood ?stain)[- ]?(can|tin|pot|bucket|tub)|(tin|can|pot) of (paint|varnish|primer)", "#5f8fb4", "table")
def paint_can(m, c):
    m.cyl("can", 17, 18, (0, 9, 0), STEEL, "metal")
    m.cyl("can", 17.1, 11, (0, 9, 0), c, "plastic")
    m.text("can", "PAINT", (15, 7), (0, 9, 8.62), c, WHITE if F.dark(c) else DARK, bend=8.62)
    m.ring("can", 17, 1, (0, 18, 0), STEEL, "chrome")
    m.cyl("paint", 15, 0.3, (0, 17.6, 0), c, "plastic")
    m.cyl("lid", 15.6, 0.9, (0, 18.4, 0), STEEL, "metal", face=[0, 1, 0], spot=[7.4, 18.8, 0])
    m.cord("handle", [[-8.7, 15, 0], [-8, 12, 6.4], [0, 10.4, 10.4], [8, 12, 6.4], [8.7, 15, 0]], 0.5, STEEL, "chrome")
    m.joint("paint", behind="lid")


@thing("storage_jar", r"(vacuum|thermos) flask|thermos|flask|water bottle|drinks? bottle|lunch ?box|tupperware|food container|storage (box|container|jar)", "#3f7f8f", "table")
def storage_jar(m, c):
    m.cyl("bottle", 9, 22, (0, 11.4, 0), c, "metal", face=[0, 0, 1])
    m.cyl("bottle", 7.4, 2.4, (0, 23.4, 0), STEEL, "chrome")
    m.ring("seal", 7, 0.8, (0, 24.6, 0), WHITE, "rubber")
    with m.on("top", (0, 24.4, 0)):
        F.cap(m, "lid", 7.8, DARK, 0, 5)
    m.cord("strap", [[3.6, 27, 0], [8, 28, 0], [8, 23, 0], [4.6, 22, 0]], 0.9, DARK, "rubber")


@thing("kitchen_scales", r"(kitchen |digital |food )?scales?", "#c9ced2", "table")
def kitchen_scales(m, c):
    m.box("body", (24, 3, 22), (0, 1.8, 0), WHITE, "plastic", round=1, face=[0, 1, 0])
    m.cyl("plate", 17, 1, (0, 4.2, -2.2), c, "chrome")
    with m.on("top", (0, 3.3, 8.4)):
        F.screen(m, "display", 9, 2.8, "250 g")
        F.button(m, "button", 1.8, "#8a949c", 0, 2, 16)


@thing("ice_maker", r"ice (maker|machine|tray|cube tray)|ice cubes?", "#8fc6dc", "table")
def ice_maker(m, c):
    m.box("tray", (30, 3, 12), (0, 1.6, 0), c, "plastic", round=0.8, face=[0, 1, 0])
    for i in range(12):
        m.box("ice", (3.6, 3, 3.6), (-11.9 + 4.76 * (i % 6), 3, -2.6 + 5.2 * (i // 6)), "#dff1f8", "glass", round=0.7)
    m.joint("ice", out=[0, 7, 6])


@thing("drying_rack", r"clothes ?(line|horse|airer|dryer rack)|drying rack", "#e9e6df", "floor")
def drying_rack(m, c):
    for z in (-9, 9):
        m.cord("legs", [[-20, 0.6, z], [18, 34, z]], 1, STEEL, "metal", face=[0, 0, 1])
        m.cord("legs", [[20, 0.6, z], [-18, 34, z]], 1, STEEL, "metal")
    for i in range(6):
        m.cord("rails", [[-22, 35, -10 + 4 * i], [22, 35, -10 + 4 * i]], 0.6, c, "metal")
    for x in (-22, 22):
        m.cord("frame", [[x, 35, -11], [x, 35, 11]], 1, STEEL, "metal")
    m.band("towel", [[-8, 20, 10.6], [-8, 34, 10.6], [-8, 35.6, 10], [-8, 34, 9.4], [-8, 24, 9.2]], 16, 0.4, "#5f8fb4", "cloth", face=[0, 0, 1])


@thing("bath_scale", r"bathroom scales?|weighing scales?", "#2f3a44", "floor")
def bath_scale(m, c):
    m.box("scales", (30, 2.4, 30), (0, 1.6, 0), c, "glass", round=1, face=[0, 1, 0])
    m.box("scales", (28, 1.6, 28), (0, 1.2, 0), "#59626a", "plastic", round=0.8)
    with m.on("top", (0, 2.9, -9)):
        F.screen(m, "display", 10, 4, "68.2 kg")
    m.box("battery cover", (8, 0.4, 5), (0, 0.3, 4), BLACK, "plastic", face=[0, -1, 0])
    m.cyl("battery", 4, 0.7, (0, 0.9, 4), STEEL, "chrome", face=[0, -1, 0])
    m.joint("battery", behind="battery_cover")


@thing("hookah", r"hookahs?|shishas?( pipe)?|water pipe", "#2d6b86", "table")
def hookah(m, c):
    m.ball("base", (17, 15, 17), (0, 8, 0), c, "glass", face=[0, 0, 1])
    m.cyl("base", 13, 1.4, (0, 0.8, 0), shade(c, 0.8), "glass")
    m.cyl("base", (6, 9), 7, (0, 17, 0), c, "glass")
    m.ball("water", (13, 8, 13), (0, 5.6, 0), "#a9d3e2", "clear")
    m.cyl("grommet", 5.4, 1.4, (0, 20.8, 0), BLACK, "rubber", face=[0, 1, 0])
    m.cyl("stem", 2, 34, (0, 24, 0), STEEL, "chrome", face=[0, 0, 1], spot=[0, 30, 1])
    for y, d in ((23, 5.6), (27, 4), (33, 4.4)):
        m.ball("stem", (d, 3, d), (0, y, 0), "#c9a24b", "brass")
    m.cyl("tray", 13, 0.7, (0, 38.6, 0), "#c9a24b", "brass", face=[0, 1, 0])
    m.cyl("bowl", (6.4, 3), 5.4, (0, 42, 0), "#a5522f", "ceramic", face=[0, 1, 0])
    m.cyl("bowl", 5.2, 0.3, (0, 44.7, 0), "#3a2a22", "ceramic")
    m.cord("hose", [[1.4, 26, 0], [6, 28, 2], [14, 20, 5], [17, 6, 8], [22, 1, 10], [30, 1, 8], [32, 1, 0], [26, 1, -5]], 1.5, "#7a2230", "cloth", spot=[14, 20, 5])
    m.cord("mouthpiece", [[26, 1, -5], [21, 1.2, -8], [15, 1.4, -9]], 1.3, STEEL, "chrome")
    m.joint("mouthpiece", **{"with": "hose"})
    m.joint("hose", out=[10, 0, 4])
    m.joint("bowl", out=[0, 8, 0], **{"with": "stem"})
    m.joint("tray", behind="bowl", out=[0, 8, 0], **{"with": "stem"})
    m.joint("stem", out=[0, 30, 0])


@thing("typewriter", r"type ?writers?", "#3f6f73", "table")
def typewriter(m, c):
    m.box("body", (36, 6, 34), (0, 4, 0), c, "paint", round=1.6, face=[0, 0, 1])
    m.box("body", (36, 6, 17), (0, 9.6, -8), c, "paint", round=1.4)
    F.feet(m, "body", 30, 28)
    for r in range(4):
        y, z = 10.4 - 1.1 * r, 3.4 + 3.4 * r
        m.row("keys", [[-13.6 + 0.8 * r, y, z], [13 + 0.8 * r, y, z]], (2.1, 0.9, 2.1), "#f2eee0", "plastic", gap=2.75, piece="round", face=[0, 1, 0])
    m.box("space bar", (17, 0.9, 1.8), (0, 7.4, 15.8), "#f2eee0", "plastic", round=0.4, face=[0, 1, 0])
    m.cyl("platen", 4.4, 32, (0, 16.4, -11), BLACK, "rubber", "x", face=[0, 0, 1])
    for x, of in ((-1, "platen knob"), (1, "other platen knob")):
        m.cyl(of, 3.6, 2.6, (x * 18, 16.4, -11), DARK, "plastic", "x", face=[x, 0, 0])
    m.box("carriage", (34, 2, 6), (0, 13.6, -12), STEEL, "metal", round=0.4)
    m.cord("return lever", [[-15, 15, -8.6], [-20, 17, -6], [-23, 18, -3]], 0.8, STEEL, "chrome")
    m.band("paper", [[0, 14.6, -8.7], [0, 17, -8.6], [0, 19.4, -10], [0, 26, -13], [0, 33, -15]], 21, 0.15, "#fbfaf4", "paper", face=[0, 0, 1])
    m.box("spool holder", (28, 0.8, 7), (0, 12.9, -2.6), "#2f3439", "metal", round=0.3)
    m.row("type bars", [[x, 14.2, z] for x, _, z in arc(16, 4.2, start=200, end=340, cz=2.4)], (0.5, 0.5, 3), "#c5cacf", "chrome", gap=0.8, face=[0, 1, 0])
    for x, of in ((-1, "ribbon spool"), (1, "other ribbon spool")):
        m.cyl(of, 7.4, 0.5, (x * 10.4, 13.8, -2.6), STEEL, "metal")
        m.cyl(of, 5.8, 1.4, (x * 10.4, 14.6, -2.6), BLACK, "cloth")
        m.cyl(of, 7.4, 0.5, (x * 10.4, 15.5, -2.6), STEEL, "metal", face=[0, 1, 0])
        m.screw("screw" if x < 0 else "other screw", (x * 10.4, 16.2, -2.6), 1.8, 1.2)
        m.joint(of, out=[x * 14, 12, 8], behind="screw" if x < 0 else "other_screw")
    m.cord("ribbon", [[-7.6, 14.7, -3.4], [-3.4, 15.4, -7.6], [3.4, 15.4, -7.6], [7.6, 14.7, -3.4]], 0.9, "#1c1c1f", "cloth", spot=[0, 15.4, -7.4])
