"""More ready-made things: electronics, music, sport and games, the office and the workshop, and science (see things.py)."""
from __future__ import annotations

import math

from . import fittings as F
from .things import BLACK, BRASS, DARK, RED, STEEL, WHITE, WOOD, arc, shade, thing

SCREEN = "#2d6b86"


# ---------------------------------------------------------------- electronics

@thing("router", r"((wi ?-?fi|wireless|internet|broadband|mesh|network|home|new) )*(router|modem|access point|hotspot|repeater|extender|booster)( (box|cable|antenna|light))?|wi ?-?fi( (box|network|signal|password|connection))?|broadband|ethernet( (port|cable))?|network switch", "#2b2f35", "table")
def router(m, c):
    """Its sockets face the viewer, since that is where the work is."""
    m.box("body", (36, 5, 20), (0, 3, 0), c, "plastic", round=1.6, face=[0, 1, 0])
    for i in range(5):
        m.ball("lights", (1, 0.4, 1), (-8 + 4 * i, 5.6, 5), "#7ed6a5" if i < 4 else "#e0a52a", "screen", face=[0, 1, 0])
    m.row("vents", [[-12, 5.5, -3], [12, 5.5, -3]], (0.6, 0.12, 6), BLACK, "paint", gap=1.4)
    for i, x in enumerate((-15.6, -5.4, 5.4, 15.6)):
        m.cyl("antenna" if i == 3 else "antennas", 1.8, 2, (x, 4, -10.6), c, "plastic", "z")
        m.add("antenna" if i == 3 else "antennas", "capsule", c, "plastic", size=[1.8, 21, 1.8], at=[x * 1.06, 14, -11.4], turn=[0, 0, -x * 0.5], face=[0, 0, 1])
    with m.on("front", (-3, 3, 10)):
        F.ports(m, "ports", 4, 2.6, 2.1, 3.5)
    with m.on("front", (-14, 3, 10)):
        F.hole(m, "power port", 1.8)
    with m.on("front", (13, 3, 10)):
        F.hole(m, "reset button", 1)
    with m.on("front", (9, 3, 10)):
        F.button(m, "power button", 1.8, RED)
    m.box("network cable", (2.2, 1.8, 4), (-8.2, 3, 12), "#e6c13d", "clear", round=0.2, face=[0, 0, 1])
    m.cord("network cable", [[-8.2, 3, 14], [-8.4, 2, 18], [-14, 0.6, 21], [-26, 0.6, 19]], 0.9, "#e6c13d", "rubber")
    m.joint("network cable", out=[0, 0, 7])
    m.cyl("power cable", 1.8, 4, (-14, 3, 12), BLACK, "plastic", "z", face=[0, 0, 1])
    m.cord("power cable", [[-14, 3, 14], [-15, 1.6, 16], [-22, 0.6, 14], [-28, 0.6, 8]], 0.7, BLACK, "rubber")
    m.joint("power cable", out=[0, 0, 7])
    m.box("label", (10, 0.12, 5), (9, 5.54, -4), WHITE, "paper")
    with m.on("top", (9, 5.6, -4)):
        m.text("label", "WI-FI PASSWORD", (9, 4), (0, 0, 0), WHITE)


@thing("tv", r"((smart|flat[- ]?screen|led|lcd|oled|wall|big|new) )*(tv|television|telly)( (screen|stand|mount|bracket|wall))*(?! remote)|tv bracket|(home cinema )?projector( screen)?", "#1f2226", "floor")
def tv(m, c):
    F.wall(m, 62, 48)
    m.box("wall bracket", (16, 14, 1), (0, 26, 0.5), "#59626a", "metal", face=[0, 0, 1])
    for x in (-6, 6):
        m.box("bracket arms", (2, 18, 1.4), (x, 26, 1.8), STEEL, "metal", face=[0, 0, 1])
        for y in (20.6, 31.4):
            m.screw("screws", (x, y, 1.4), 1.6, 3, (0, 0, 1))
    m.box("tv", (54, 31, 2.6), (0, 26, 4.4), c, "plastic", round=0.6, face=[0, 0, 1])
    m.box("screen", (52, 28.6, 0.2), (0, 26.4, 5.8), "#24506a", "screen", face=[0, 0, 1])
    m.box("tv", (20, 9, 1.8), (0, 20, 2.6), shade(c, 1.3), "plastic")
    m.joint("screen", **{"with": "tv"})
    m.ball("standby light", (0.9, 0.9, 0.4), (0, 11.4, 5.8), RED, "screen", face=[0, 0, 1])
    m.joint("standby light", **{"with": "tv"})
    m.joint("tv", flat=False, out=[0, 0, 12])
    for n in ("wall bracket", "bracket arms", "screws"):
        m.joint(n, behind="tv")
    m.cord("cables", [[4, 14, 2], [5, 6, 1.4], [6, 0.6, 2]], 0.8, BLACK, "rubber", face=[0, 0, 1])


@thing("monitor", r"((computer|pc|second|dual|external|gaming) )*monitor( (stand|screen|cable))?|(computer|desktop) (screen|display)|imac", "#2b2f35", "table")
def monitor(m, c):
    m.box("screen", (50, 29, 1.8), (0, 29, 0), c, "plastic", round=0.5, face=[0, 0, 1])
    m.box("screen", (48, 26.6, 0.2), (0, 29.4, 1), SCREEN, "screen", face=[0, 0, 1])
    m.box("arm", (5, 20, 2), (0, 13, -3), STEEL, "metal", round=0.4, face=[0, 0, 1])
    m.box("arm", (9, 9, 3), (0, 26, -2.4), shade(c, 1.2), "plastic", round=0.5)
    m.box("base", (24, 1.4, 17), (0, 0.8, -1), STEEL, "metal", round=0.5)
    m.cyl("power button", 1.4, 0.6, (22, 15.4, 1), "#7ed6a5", "screen", "z", face=[0, 0, 1])
    m.cord("cable", [[4, 20, -2], [6, 8, -6], [12, 0.6, -9], [26, 0.6, -8]], 0.9, BLACK, "rubber")
    m.joint("power button", **{"with": "screen"})


@thing("desktop_pc", r"((desktop|gaming|personal|tower|my) )*(computer|pc)( (case|tower|fan|side panel))?|(motherboard|graphics card|gpu|cpu( cooler)?|power supply|heat ?sink|pc (case|tower|parts)|memory slots?|server)", "#2b2f35", "table")
def desktop_pc(m, c):
    """Lying open side to the viewer."""
    m.box("case", (48, 42, 1.4), (0, 22, -8), c, "metal", face=[0, 0, 1])
    for x, y, w, h in ((0, 43, 48, 1.4), (0, 1, 48, 1.4), (-23.4, 22, 1.4, 42), (23.4, 22, 1.4, 42)):
        m.box("case", (w, h, 17), (x, y, 0), c, "metal", face=[0, 0, 1])
    with m.on("front", (-4, 25, -7.2)):
        F.board(m, "motherboard", 34, 31)
        m.box("processor", (6, 6, 0.6), (-3, 6, 0.8), STEEL, "metal", face=[0, 0, 1])
        m.cyl("cooler", 11, 4, (-3, 6, 3.2), "#8d949b", "metal", "z", face=[0, 0, 1])
        with m.on("front", (-3, 6, 5.2)):
            F.blades(m, "cooler", 10, BLACK, 7)
        for i in range(4):
            m.box("memory slot" if i == 3 else "memory slots", (0.9, 14, 0.8), (6 + 2 * i, 6, 0.8), BLACK if i % 2 else "#59626a", "plastic", face=[0, 0, 1])
        for i in (0, 1, 3):
            m.box("memory" if i == 3 else "other memory", (0.6, 13.4, 3.6), (6 + 2 * i, 6, 2.8), "#1f6b45", "plastic", face=[0, 0, 1])
            m.box("memory" if i == 3 else "other memory", (0.9, 11, 2.4), (6 + 2 * i, 6, 3.4), RED if i == 3 else "#3a3f46", "metal", face=[0, 0, 1])
            for y in (-1.8, 13.8):
                m.box("clips" if i == 3 else "other clips", (1.4, 1.2, 2), (6 + 2 * i, y, 1.8), WHITE, "plastic", round=0.2, face=[0, 0, 1])
        m.box("graphics card", (25, 3.4, 9), (-3, -9, 5), "#3a3f46", "metal", round=0.4, face=[0, 0, 1])
        for x in (-9, 0):
            with m.on("front", (x, -9, 9.5)):
                F.blades(m, "graphics card", 3, BLACK, 5)
    m.joint("memory", out=[0, 0, 11])
    m.joint("graphics card", out=[0, 0, 12])
    m.box("power supply", (16, 10, 14), (-14, 7, 0), BLACK, "metal", round=0.3, face=[0, 0, 1])
    m.box("drive", (11, 2.4, 9), (15, 6, 0), "#8d949b", "metal", round=0.3, face=[0, 0, 1])
    m.joint("drive", out=[0, 0, 10])
    m.cyl("fan", 11, 1.4, (20, 30, 1), BLACK, "plastic", "x", face=[0, 0, 1])
    for k, x in ((RED, -4), ("#e6c13d", -1), (BLACK, 2)):
        m.cord("power cables", [[-8, 10, 2], [x, 12, 4], [x + 9, 17, 1], [13, 21, -5]], 0.6, k, "rubber", face=[0, 0, 1])
    with m.on("front", (0, 22, 8.6)):
        F.panel(m, "side panel", 48, 43, shade(c, 1.15), 0.8, None, "metal")
        F.screws(m, "panel screws", 44, 39, 1.4, 0.8)
    m.joint("side panel", open=([-24, 22, 8.6], [0, 1, 0], -105))
    m.joint("panel screws", **{"with": "side_panel"})
    for n in ("motherboard", "processor", "cooler", "memory", "other memory", "memory slot", "clips", "graphics card", "power supply", "drive", "fan", "power cables"):
        m.joint(n, behind="side_panel")


@thing("memory_stick", r"((new|old|ddr\d?|desktop|laptop) )*(memory( (stick|module|card))?|ram( (stick|module))?)|dimm", "#1f6b45", "table")
def memory_stick(m, c):
    m.box("memory", (38, 9, 0.9), (0, 5, 0), c, "plastic", face=[0, 0, 1])
    for i in range(8):
        m.box("chips", (3.4, 4.6, 0.5), (-15.8 + 4.5 * i, 5.6, 0.6), BLACK, "plastic", face=[0, 0, 1])
    m.row("contacts", [[-18, 1.2, 0.5], [18, 1.2, 0.5]], (0.55, 0.12, 1.6), BRASS, "brass", gap=0.85, face=[0, 0, 1])
    m.box("notch", (0.9, 1.8, 1.1), (3, 0.9, 0), "#b98a5a", "paint", face=[0, 0, 1])


@thing("drive_part", r"(hard|solid state|external|usb|flash|thumb|pen|ssd|disk|disc) (drive|disk|stick)|ssd|usb stick|sd card|memory card|micro ?sd", "#59626a", "table")
def drive_part(m, c):
    m.box("drive", (24, 2, 16), (0, 1.2, 0), c, "metal", round=0.5, face=[0, 1, 0])
    with m.on("top", (0, 2.22, 0)):
        m.text("label", "1 TB", (12, 7), (0, 0, 0), "#e8eaec")
    m.box("connector", (1.4, 1, 10), (12.6, 1.2, 0), BRASS, "brass", face=[1, 0, 0])


@thing("sim_card", r"((nano|new|old|e|micro) )*sim( (card|tray|slot|ejector|pin))?(?! tool)|credit card|bank card|gift card|id card|passport", "#e8b04a", "table")
def sim_card(m, c):
    """The edge of a phone with its card tray, drawn large."""
    m.box("phone", (46, 3.4, 26), (0, 1.8, -8), "#30353c", "metal", round=1.6, face=[0, 1, 0])
    m.box("screen", (42, 0.2, 22), (0, 3.56, -8), "#24506a", "screen", face=[0, 1, 0])
    m.box("slot", (15, 1.8, 0.3), (-6, 1.8, 5.02), BLACK, "paint", face=[0, 0, 1])
    m.box("tray", (14, 1.2, 12), (-6, 1.8, -0.6), STEEL, "metal", round=0.4, face=[0, 1, 0])
    m.box("tray", (15, 1.9, 0.6), (-6, 1.8, 5.3), STEEL, "metal", round=0.3, face=[0, 0, 1])
    m.cyl("pin hole", 0.9, 0.2, (3.6, 1.8, 5.2), BLACK, "paint", "z", face=[0, 0, 1])
    m.box("sim card", (9, 0.4, 8), (-6.4, 2.5, -0.8), c, "plastic", round=0.18, face=[0, 1, 0])
    m.box("sim card", (3.8, 0.2, 3.8), (-7, 2.76, -0.8), BRASS, "brass", round=0.09)
    m.joint("tray", out=[0, 0, 13])
    m.joint("sim card", out=[0, 5, 2], behind="tray", **{"with": "tray"})


@thing("circuit_board", r"((printed|electronic|old) )*(circuit( board)?|pcb|arduino|raspberry pi|breadboard|micro ?controller|resistors?|leds?(?= circuit)|transistor|solder( joint)?|capacitor)", "#1f6b8a", "table")
def circuit_board(m, c):
    m.box("board", (40, 1, 28), (0, 1.6, 0), c, "plastic", round=0.3, face=[0, 1, 0])
    F.feet(m, "feet", 38, 26, 0, 1.6, BRASS)
    m.box("chip", (10, 1.6, 6), (-2, 2.9, 2), BLACK, "plastic", round=0.2, face=[0, 1, 0])
    for z in (-1.4, 5.4):
        m.row("chip", [[-6.4, 2.4, z], [2.4, 2.4, z]], (0.4, 0.8, 0.9), STEEL, "metal", gap=1.1)
    m.box("usb port", (6, 3.4, 7), (-18, 3.6, -7), STEEL, "metal", face=[-1, 0, 0])
    m.row("pins", [[-14, 2.9, 12], [16, 2.9, 12]], (1.1, 1.8, 1.8), BLACK, "plastic", gap=1.6)
    m.row("pins", [[-14, 2.9, -12], [16, 2.9, -12]], (1.1, 1.8, 1.8), BLACK, "plastic", gap=1.6)
    m.cyl("led", 2.4, 3, (12, 4, 4), RED, "clear", face=[0, 1, 0])
    m.ball("led", 2.4, (12, 5.4, 4), RED, "screen")
    for i, x in enumerate((8, 12)):
        m.cyl("resistor" if i == 0 else "other resistor", 1.5, 5, (x, 3.2, -4), "#d9c08a", "plastic", "z", face=[0, 1, 0])
        for z, k in ((-5, RED), (-4, "#6b4326"), (-3, BRASS)):
            m.cyl("resistor" if i == 0 else "other resistor", 1.6, 0.4, (x, 3.2, z), k, "plastic", "z")
    m.cyl("capacitor", 3.6, 5, (-10, 4.6, 6), "#30353c", "plastic", face=[0, 1, 0])
    m.cord("wires", [[14, 4, 12], [18, 9, 10], [16, 5, 0], [12, 3, 3]], 0.6, "#e6c13d", "rubber")


@thing("speaker", r"((bluetooth|smart|loud|portable|home) )*(loud)?speakers?|sound ?bar|amplifier|(guitar )?amp|sub ?woofer|alexa|radio|boom ?box|stereo", "#2f3a44", "table")
def speaker(m, c):
    m.box("body", (22, 36, 20), (0, 18.6, 0), c, "wood", round=0.6, face=[0, 0, 1])
    for of, y, d in (("woofer", 12.6, 15), ("tweeter", 28.4, 7)):
        m.ring(of, d + 2, 1.2, (0, y, 10.2), STEEL, "metal", [90, 0, 0], face=[0, 0, 1], spot=[0, y, 11.6])
        m.ball(of, (d, d, 2), (0, y, 10), BLACK, "rubber", face=[0, 0, 1])
        m.ball(of, (d * 0.36, d * 0.36, 2.4), (0, y, 10.6), "#59626a", "metal")
    with m.on("front", (0, 18.6, 12)):
        F.grille(m, "grille", 21, 34, BLACK, "h", 0.9, back=False)
    for n in ("woofer", "tweeter"):
        m.joint(n, behind="grille")
    with m.on("back", (0, 8, -10)):
        F.button(m, "terminals", 2, RED, 0, 2)


@thing("camera", r"((digital|dslr|film|mirrorless|instant|polaroid|my) )*camera( (lens|battery|sensor|strap|body|cap))?(?! (doorbell|phone))|(camera )?lens( cap)?|dslr|viewfinder", "#2b2f35", "table")
def camera(m, c):
    m.box("body", (27, 17, 9), (0, 9, 0), c, "leather", round=1.8, face=[0, 0, 1])
    m.box("body", (27, 3.4, 9), (0, 17.6, 0), shade(c, 0.85), "plastic", round=1)
    m.box("viewfinder", (9, 5, 8), (0, 20.4, 0), shade(c, 0.85), "plastic", round=1.2, face=[0, 1, 0])
    m.box("grip", (5.4, 16, 4), (-11, 9, 5), BLACK, "rubber", round=1.8, face=[0, 0, 1])
    m.cyl("shutter button", 2.6, 1.2, (-10.6, 19.8, 2), STEEL, "chrome")
    m.cyl("mode dial", 5, 1.6, (9.6, 20, 0), BLACK, "plastic")
    m.joint("mode dial", turned=60)
    m.cyl("lens", 14.6, 5, (2, 9, 7), BLACK, "plastic", "z", face=[0, 0, 1])
    m.cyl("lens", 13.4, 6, (2, 9, 12), shade(c, 1.15), "plastic", "z")
    m.row("lens", [[2 + 6.8 * math.cos(a / 5), 9 + 6.8 * math.sin(a / 5), 12] for a in range(31)], (0.5, 4, 0.5), BLACK, "rubber", closed=True, gap=0.9, face=[0, 0, 1])
    m.cyl("glass", 10.4, 0.6, (2, 9, 15), "#3a5f8a", "glass", "z", face=[0, 0, 1])
    m.ball("glass", (8, 8, 2), (2, 9, 14.6), "#26406a", "glass")
    m.cyl("lens cap", 13.8, 1.2, (2, 9, 16.4), BLACK, "plastic", "z", face=[0, 0, 1])
    m.text("lens cap", "LENS CAP", (8, 2.6), (2, 9, 17.02), BLACK, "#c5cacf")
    m.joint("glass", behind="lens_cap", **{"with": "lens"})
    m.joint("lens cap", **{"with": "lens"})
    m.box("battery door", (7, 0.6, 6), (-9, 0.4, 0), "#59626a", "plastic", face=[0, -1, 0])
    m.box("battery", (5, 9, 4), (-9, 5, 0), "#30353c", "plastic", face=[0, -1, 0])
    m.joint("battery", behind="battery_door", out=[0, -8, 0])
    m.cord("strap", [[-13.4, 15, 0], [-20, 9, 2], [-18, 0.6, 8], [0, 0.6, 14], [18, 0.6, 9], [20, 9, 2], [13.4, 15, 0]], 0.9, BLACK, "cloth")


@thing("security_camera", r"((security|cctv|ip|outdoor|baby|web|surveillance|dash|doorbell|ring|video) )+(camera|cam|monitor|doorbell)|cctv|web ?cam|(video |wireless |ring )?door ?bell|intercom|motion sensor", WHITE, "floor")
def security_camera(m, c):
    F.wall(m, 46, 40)
    m.cyl("mount", 9, 1.6, (0, 30, 0.8), shade(c, 0.9), "plastic", "z", face=[0, 0, 1])
    with m.on("front", (0, 30, 1.6)):
        F.screws(m, "screws", 0.1, 6.4, 1.2, n=2)
    for i, s in enumerate(p for p in m.parts if p["of"] == "screws"):
        s["at"][1] = 33.2 if i == 0 else 26.8
    m.cord("arm", [[0, 30, 2], [0, 28, 6], [0, 24, 8]], 1.8, STEEL, "metal", face=[0, 0, 1])
    m.add("camera", "capsule", c, "plastic", size=[9, 20, 9], at=[0, 20, 10], turn=[76, 0, 0], face=[0, 0, 1])
    m.cyl("lens", 6.6, 1.4, (0, 17.4, 19.4), BLACK, "plastic", [76, 0, 0], face=[0, -0.2, 0.97])
    m.cyl("lens", 3, 1.8, (0, 17.4, 19.6), "#3a5f8a", "glass", [76, 0, 0])
    m.ball("light", (0.9, 0.9, 0.5), (2.2, 18.4, 20), RED, "screen", face=[0, 0, 1])
    for n in ("lens", "light"):
        m.joint(n, **{"with": "camera"})
    m.cord("cable", [[3, 30, 0.8], [9, 26, 0.6], [11, 14, 0.6], [11, 1, 0.6]], 0.6, "#2b2f35", "rubber", face=[0, 0, 1])


@thing("drone", r"drones?( (propeller|battery))?|quad ?copter|propellers?", "#d7dbdd", "table")
def drone(m, c):
    m.box("body", (18, 6, 11), (0, 8, 0), c, "plastic", round=2, face=[0, 1, 0])
    m.box("battery", (9, 3, 7), (2, 11.6, 0), DARK, "plastic", round=0.6, face=[0, 1, 0])
    m.ball("camera", 5, (-9.6, 6, 0), BLACK, "plastic", face=[-1, 0, 0])
    for i, (x, z) in enumerate(((-1, 1), (1, 1), (1, -1), (-1, -1))):
        m.cord("arms", [[6 * x, 8, 3.6 * z], [18 * x, 9, 13 * z]], 2, c, "plastic")
        m.cyl("motors", 3.4, 3.4, (18 * x, 10, 13 * z), "#59626a", "metal")
        of = "propeller" if i == 0 else "other propellers"
        for k in (0, 180):
            m.box(of, (9, 0.4, 1.7), (18 * x + 4.6 * math.cos(math.radians(k + 30 * i)), 12.2, 13 * z - 4.6 * math.sin(math.radians(k + 30 * i))), BLACK, "plastic", [8, k + 30 * i, 0], round=0.18, face=[0, 1, 0], spot=[18 * x, 12.6, 13 * z])
        m.cord("legs", [[18 * x, 8, 13 * z], [18 * x, 0.4, 13 * z]], 0.9, c, "plastic")
    m.joint("propeller", turned=90)


@thing("game_console", r"(playstation|xbox|nintendo( switch)?|(game|games|gaming) console|ps\d|game ?boy|handheld console|set[- ]top box|dvd player|blu[- ]?ray( player)?|streaming (stick|box)|console|nas)( (fan|disc|vent))?", "#eef1f3", "table")
def game_console(m, c):
    m.box("console", (40, 8, 26), (0, 5, 0), c, "plastic", round=1.6, face=[0, 1, 0])
    m.box("console", (39, 2.6, 26.4), (0, 5, 0), BLACK, "plastic", round=0.8)
    F.feet(m, "feet", 36, 22, 0, 2.6)
    m.box("disc slot", (17, 0.8, 0.4), (-8, 5, 13.3), "#0f1113", "paint", face=[0, 0, 1])
    m.cyl("disc", 12, 0.3, (-8, 5, 7), "#cfd8e2", "chrome", face=[0, 0, 1])
    m.joint("disc", out=[0, 0, 11])
    with m.on("front", (14, 5, 13.2)):
        F.button(m, "power button", 2.2, "#4a90c0")
    with m.on("front", (7, 5, 13.2)):
        F.ports(m, "ports", 2, 2, 1, 3, c="#4a90c0")
    with m.on("back", (0, 5, -13.2)):
        F.grille(m, "vent", 20, 4, BLACK, "v")
    m.box("top cover", (38, 0.9, 24), (0, 9.4, 0), shade(c, 0.94), "plastic", round=0.4, face=[0, 1, 0])


@thing("record_player", r"(record player|turn ?table|vinyl( records?)?|gramophone|stylus|cassette( (tape|player|deck))?|cd player|tape recorder)", "#8a5a34", "table")
def record_player(m, c):
    m.box("base", (40, 7, 32), (0, 4.6, 0), c, "wood", round=0.8, face=[0, 0, 1])
    F.feet(m, "feet", 38, 30, 0, 3)
    m.cyl("platter", 27, 1.4, (-4, 8.8, 0), STEEL, "metal")
    m.cyl("record", 26, 0.4, (-4, 9.8, 0), BLACK, "plastic", face=[0, 1, 0], spot=[-4, 10, 8])
    m.cyl("record", 9, 0.5, (-4, 9.85, 0), RED, "paper")
    for r in (6, 8, 10, 12):
        m.ring("record", 2 * r, 0.12, (-4, 10, 0), "#3a3f46", "plastic")
    m.cyl("spindle", 0.8, 2.4, (-4, 10.6, 0), STEEL, "chrome")
    m.cyl("tonearm", 5, 3, (14.6, 9.6, -9), STEEL, "chrome")
    m.cord("tonearm", [[14.6, 12, -12], [14.6, 12, -9], [13, 11.8, 2], [7, 11, 7]], 0.9, STEEL, "chrome", spot=[7, 11.8, 7])
    m.box("needle", (2, 1.6, 3.4), (6.4, 10.8, 7.6), BLACK, "plastic", [0, 40, 0], round=0.3)
    m.joint("needle", **{"with": "tonearm"})
    m.joint("tonearm", up=[0, 2.4, 0], turned=20)
    with m.on("top", (15, 8.1, 11)):
        F.knob(m, "speed knob", 4, BLACK)


@thing("power_bank", r"power ?bank|portable charger|(wireless|phone|battery|laptop) charger|charging (pad|dock|station)|ups|inverter|transformer", "#30353c", "table")
def power_bank(m, c):
    m.box("body", (17, 3.4, 27), (0, 1.8, 0), c, "plastic", round=1.4, face=[0, 1, 0])
    for i in range(4):
        m.ball("lights", (1, 0.3, 1), (-3 + 2 * i, 3.5, 9), "#7ed6a5" if i < 3 else "#59626a", "screen", face=[0, 1, 0])
    with m.on("front", (0, 1.8, 13.5)):
        F.ports(m, "ports", 2, 3, 1.4, 5, c=STEEL)
    with m.on("right", (8.5, 1.8, 6)):
        F.button(m, "button", 1.6, STEEL)
    m.box("cable", (2.4, 1.2, 3.6), (-2.5, 1.8, 15), WHITE, "plastic", round=0.3, face=[0, 0, 1])
    m.cord("cable", [[-2.5, 1.8, 17], [-4, 1, 21], [-14, 0.5, 20], [-20, 0.5, 8]], 0.7, WHITE, "rubber")
    m.joint("cable", out=[0, 0, 7])


@thing("printer_3d", r"3 ?d[- ]printer( (bed|nozzle))?|laser cutter|cnc( machine)?|extruder|print (bed|head)", "#2b2f35", "table")
def printer_3d(m, c):
    m.box("base", (40, 5, 38), (0, 2.6, 0), c, "metal", round=0.5, face=[0, 0, 1])
    m.box("bed", (30, 1, 28), (0, 7.6, 2), "#3a5f7a", "glass", face=[0, 1, 0])
    for x in (-19, 19):
        m.box("frame", (2.4, 42, 2.4), (x, 26, -3), STEEL, "metal", face=[0, 0, 1])
    m.box("frame", (40, 2.4, 2.4), (0, 47, -3), STEEL, "metal")
    m.box("gantry", (38, 2, 2), (0, 24, -1), "#59626a", "metal", face=[0, 0, 1])
    m.box("print head", (7, 8, 6), (4, 22, 2), c, "plastic", round=0.6, face=[0, 0, 1])
    m.add("nozzle", "cone", BRASS, "brass", size=[2.2, 3, 2.2], at=[4, 16.6, 2], turn=[180, 0, 0], face=[0, 0, 1])
    m.joint("nozzle", **{"with": "print_head"})
    m.cyl("print", 9, 7, (4, 11.4, 2), "#e08a2b", "plastic", taper=0.6, face=[0, 0, 1])
    m.cyl("filament spool", 15, 4, (0, 55, -3), "#e08a2b", "plastic", "z", face=[0, 0, 1])
    m.cyl("filament spool", 5, 4.4, (0, 55, -3), BLACK, "plastic", "z")
    m.cord("filament", [[6, 53, -3], [12, 44, 0], [4, 27, 2]], 0.4, "#e08a2b", "plastic")
    with m.on("front", (12, 2.8, 19)):
        F.screen(m, "screen", 8, 3, "210°C")


# ---------------------------------------------------------------- music

@thing("violin", r"(violin|viola|cello|fiddle|double bass)( (strings?|bow|bridge|pegs?|chin ?rest))?|chin ?rest|rosin|(violin )?bow(?= hair)", "#a8552e", "table")
def violin(m, c):
    """Lying on the table, its scroll to the left."""
    out = [[2, -6.6], [6, -8], [10, -7], [13, -5], [16, -6.6], [22, -9], [27, -7.4], [29, 0], [27, 7.4], [22, 9], [16, 6.6], [13, 5], [10, 7], [6, 8], [2, 6.6], [0.6, 0]]
    m.slab("body", out, 3.6, (0, 3, 0), c, "wood", round=1.2, face=[0, 1, 0], spot=[21, 5, 6])
    m.box("neck", (22, 2, 2.6), (-9, 4.4, 0), c, "wood", round=0.8, face=[0, 1, 0])
    m.box("fingerboard", (29, 0.9, 3), (-5, 5.8, 0), BLACK, "wood", round=0.3, face=[0, 1, 0])
    m.box("peg box", (8, 2.6, 2.6), (-23, 4.2, 0), c, "wood", round=0.7)
    m.cyl("scroll", 4, 3, (-28, 4, 0), c, "wood", "z", face=[0, 1, 0])
    for i, (x, z) in enumerate(((-21, 1), (-22.6, -1), (-24.4, 1), (-26, -1))):
        of = "peg" if i == 0 else "other pegs"
        m.cyl(of, 1, 6, (x, 4.2, 3.4 * z), BLACK, "wood", "z", face=[0, 0, z])
        m.ball(of, (2.6, 1.4, 2.4), (x, 4.2, 7 * z), BLACK, "wood")
    m.joint("peg", turned=70)
    m.box("bridge", (0.8, 4, 6), (15, 6.6, 0), "#e4c48a", "wood", round=0.2, face=[0, 1, 0])
    m.slab("tailpiece", [[0, -1.6], [8, -0.8], [8, 0.8], [0, 1.6]], 0.8, (19.6, 6.4, 0), BLACK, "wood", round=0.3, face=[0, 1, 0])
    m.box("chin rest", (6, 2, 6), (25, 6, 5), BLACK, "wood", round=0.9, face=[0, 1, 0])
    for i in range(4):
        z = -0.9 + 0.6 * i
        m.cord("string" if i == 3 else "other strings", [[-23, 5, z * 0.6], [-19, 6.6, z * 0.7], [15, 8.8, z * 1.8], [20, 7, z]], 0.2, "#e4e7ea", "metal", spot=[6, 8.4, z * 1.4] if i in (0, 3) else None)
    for z in (-4, 4):
        m.cord("f holes", [[12, 4.86, z], [14, 4.86, z * 1.2], [17, 4.86, z]], 0.5, BLACK, "paint")
    m.cord("bow", [[-24, 1, 15], [0, 1.8, 15.6], [25, 1, 15]], 0.7, "#6b3a22", "wood")
    m.cord("bow", [[-24, 0.6, 16], [25, 0.6, 16]], 0.4, WHITE, "cloth")


@thing("piano", r"((grand|upright|digital|electric) )?(piano|organ|synthesi[sz]er)( (keys?|pedals?|strings?))?|midi keyboard|xylophone", "#26201e", "floor")
def piano(m, c):
    m.box("body", (52, 38, 14), (0, 21, -6), c, "plastic", round=0.6, face=[0, 0, 1])
    m.box("lid", (54, 1.4, 16), (0, 40.8, -6), c, "plastic", round=0.4, face=[0, 1, 0])
    m.joint("lid", open=([0, 40, -14], [1, 0, 0], -75))
    m.box("key bed", (52, 3, 10), (0, 19, 5), c, "plastic", round=0.5)
    m.row("white keys", [[-23, 21.2, 5.4], [23, 21.2, 5.4]], (1.8, 1.2, 8), "#f6f5f0", "plastic", gap=1.98)
    m.row("black keys", [[-21, 22.2, 3.6], [21, 22.2, 3.6]], (0.9, 1.2, 4.8), BLACK, "plastic", gap=2.9)
    m.box("music stand", (24, 10, 0.8), (0, 30, 2), shade(c, 1.4), "plastic", [-14, 0, 0], round=0.3, face=[0, 0, 1])
    for x in (-24, 24):
        m.box("legs", (2.4, 18, 2.4), (x, 9, 8), c, "plastic")
    for x in (-3, 0, 3):
        m.box("pedals", (1.4, 0.8, 5), (x, 2, 3), BRASS, "brass", round=0.35)


@thing("accordion", r"((piano|button) )?(accordion|concertina|squeeze ?box)( (keys?|bellows|straps?|buttons?|reeds?))?", "#a3262a", "table")
def accordion(m, c):
    for s, w in ((-1, 9), (1, 9)):
        m.box("body" if s < 0 else "keyboard side", (w, 34, 18), (s * 16, 17.4, 0), c, "paint", round=1.4, face=[0, 0, 1])
        for i in range(5):
            m.box("grille", (0.8, 16, 0.3), (s * 16 - 3 + 1.5 * i, 19, 9.1), "#e6c13d", "brass", face=[0, 0, 1] if i == 2 else None)
    for i in range(12):
        big = i % 2 == 0
        m.box("bellows", (1.9, 33 if big else 30.4, 17.4 if big else 15), (-10.5 + 1.9 * i, 17.4, 0), BLACK if big else "#c9c2b0", "leather", round=0.4, face=[0, 0, 1] if i == 6 else None)
    m.box("keyboard", (7, 32, 2), (24, 17.4, 6), BLACK, "plastic", round=0.3)
    m.row("keys", [[24.4, 3, 7.4], [24.4, 32, 7.4]], (1.75, 0.9, 6.8), "#f6f5f0", "plastic", gap=1.9, face=[0, 0, 1])
    m.row("black keys", [[22.4, 4, 8.1], [22.4, 31, 8.1]], (0.9, 0.9, 3.6), BLACK, "plastic", gap=2.9, face=[0, 0, 1])
    m.row("buttons", [[-22, 5, 3], [-22, 30, 3]], (1.1, 0.9, 1.1), WHITE, "plastic", gap=2, piece="round", up=[-1, 0, 0], face=[-1, 0, 0])
    m.row("buttons", [[-22, 5, -1], [-22, 30, -1]], (1.1, 0.9, 1.1), WHITE, "plastic", gap=2, piece="round", up=[-1, 0, 0])
    m.cord("straps", [[14, 33, -9], [14, 28, -15], [14, 8, -15], [14, 2, -9]], 1.8, BLACK, "leather")
    m.joint("keys", up=[0, 0, -1])


@thing("yo_yo", r"yo[- ]?yos?", "#c0392b", "table")
def yo_yo(m, c):
    """Two halves on an axle, seen from the side, with the string coming out of the gap."""
    m.cyl("axle", 2, 6, (0, 13, 0), STEEL, "chrome", "x", face=[0, 0, 1])
    m.cyl("bearing", 4.4, 2, (0, 13, 0), "#8d949b", "chrome", "x", face=[0, 0, 1])
    for s, of in ((-1, "body"), (1, "other half")):
        m.cyl(of, 24, 5, (s * 5.4, 13, 0), c, "plastic", "x", face=[s, 0, 0], round=1.6)
        m.cyl(of, 15, 1, (s * 8, 13, 0), shade(c, 1.5), "plastic", "x")
        m.cyl(of, 6, 1, (s * 2.6, 13, 0), shade(c, 0.7), "plastic", "x")
    m.joint("other half", out=[22, 0, 0])
    m.joint("bearing", behind="other_half", out=[14, 0, 8])
    m.ring("string", 5.4, 1.4, (0, 13, 0), WHITE, "cloth", [0, 0, 90])
    m.cord("string", [[0, 13, 2.8], [0, 22, 7], [0, 14, 14], [2, 4, 17], [7, 1.2, 19], [13, 0.7, 19], [18, 0.7, 16]], 0.5, WHITE, "cloth", spot=[0, 20, 8])
    m.ring("string", 4, 0.5, (20, 0.6, 15), WHITE, "cloth")


@thing("drum", r"((snare|bass|kick|african) )?(drums?( (kit|set|skin|head|key|stick))?|bongos?|djembe|tambourine|cymbals?)", "#b5342c", "floor")
def drum(m, c):
    m.cyl("shell", 34, 15, (0, 22, 0), c, "plastic", face=[0, 0, 1])
    for y in (15, 29):
        m.ring("rim" if y > 20 else "bottom rim", 35.6, 1.2, (0, y, 0), STEEL, "chrome", spot=[0, 30, 17.4] if y > 20 else None)
    m.cyl("drum head", 33.6, 0.5, (0, 29.6, 0), "#f3f1ea", "paper", face=[0, 1, 0])
    for i in range(8):
        a = math.radians(45 * i + 22)
        m.cord("tension rods", [[17.8 * math.cos(a), 15, 17.8 * math.sin(a)], [17.8 * math.cos(a), 30, 17.8 * math.sin(a)]], 0.7, STEEL, "chrome")
        m.ball("tension rods", 1.6, (17.8 * math.cos(a), 30.6, 17.8 * math.sin(a)), STEEL, "chrome")
    for a in (90, 210, 330):
        m.cord("stand", [[0, 14, 0], [16 * math.cos(math.radians(a)), 0.6, 16 * math.sin(math.radians(a))]], 1.1, STEEL, "chrome")
    for z in (-3, 3):
        m.cord("sticks", [[-14, 31, 6 + z], [12, 32, z * 2.4]], 1, "#d9b98a", "wood")


@thing("flute", r"(flute|recorder|clarinet|saxophone|trumpet|trombone|harmonica|oboe|bagpipes?|whistle)( (reed|valve|key)s?)?|reed|mouthpiece", BRASS, "table")
def flute(m, c):
    """A trumpet, on its side."""
    m.cord("tube", [[-26, 13, 0], [6, 13, 0], [15, 13, 0], [18, 9, 0], [15, 5, 0], [-9, 5, 0], [-13, 9, 0], [-9, 13, 0]], 1.4, c, "brass", face=[0, 0, 1])
    m.cyl("bell", (12, 12), 11, (21, 13, 0), c, "brass", [0, 0, 90], taper=0.2, face=[1, 0, 0])
    m.cyl("mouthpiece", 2.8, 4, (-27, 13, 0), STEEL, "chrome", "x", face=[-1, 0, 0])
    for i in range(3):
        m.cyl("valves", 2.6, 12, (-2 + 3.4 * i, 9, 0), c, "brass", face=[0, 0, 1])
        m.cyl("valve caps", 2, 1.6, (-2 + 3.4 * i, 17, 0), WHITE, "plastic", face=[0, 1, 0])
    m.joint("valve caps", up=[0, 1.5, 0])
    for x in (-16, 12):
        m.cord("stand", [[x, 0.4, -4], [x, 4.4, 0], [x, 0.4, 4]], 0.7, "#59626a", "metal")


@thing("microphone", r"(microphone|mic|megaphone|karaoke)( stand)?", "#2b2f35", "table")
def microphone(m, c):
    m.cyl("base", 15, 1.6, (0, 0.8, 0), c, "metal")
    m.cord("stand", [[0, 1.4, 0], [0, 17, 0]], 1.2, STEEL, "chrome", face=[0, 0, 1])
    m.cyl("microphone", 4.4, 17, (0, 27, 1), c, "metal", [14, 0, 0], taper=1.3, face=[0, 0, 1])
    m.ball("grille", 8.4, (0, 38, 3.8), "#8d949b", "cloth", face=[0, 0, 1])
    m.box("switch", (1.4, 3, 0.8), (0, 28, 3.6), RED, "plastic", [14, 0, 0], round=0.3, face=[0, 0, 1])


# ---------------------------------------------------------------- sport, toys and parties

@thing("ball", r"((foot|basket|volley|base|cricket|soccer|rugby|beach|exercise|yoga|flat|golf|bowling|tennis) ?)+balls?( (valve|pump))?|ball|frisbee", WHITE, "table")
def ball(m, c):
    m.ball("ball", 26, (0, 13, 0), c, "leather", face=[0, 0, 1])
    pts = [(0, 0)] + [(63, 72 * i) for i in range(5)] + [(116, 72 * i + 36) for i in range(5)]
    for th, ph in pts:
        t, p = math.radians(th), math.radians(ph)
        n = [math.sin(t) * math.cos(p), math.sin(t) * math.sin(p), math.cos(t)]
        z = n
        x = [z[1], -z[0], 0] if abs(z[2]) < 0.95 else [1, 0, 0]
        k = math.hypot(*x)
        x = [v / k for v in x]
        y = [z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0]]
        with m.on([[x[i], y[i], z[i]] for i in range(3)], (0, 13, 0)):
            m.ball("panels", (9.6, 9.6, 2.6), (0, 0, 12), BLACK, "leather", face=[0, 0, 1])
    m.cyl("valve", 1.4, 0.6, (5, 20, 10.4), "#59626a", "rubber", [55, 24, 0], face=[0.36, 0.5, 0.78])
    m.joint("panels", **{"with": "ball"})
    m.joint("valve", **{"with": "ball"})


@thing("racket", r"((tennis|badminton|squash|table tennis|ping pong|cricket|baseball) )*(racquet|racket|bat|paddle)( (strings?|grip))?|shuttlecock|(golf|hockey) (club|stick)|grip tape", "#3f7fae", "table")
def racket(m, c):
    m.ring("frame", (25, 32), 1.6, (-12, 1.4, 0), c, "plastic", [0, 90, 0], spot=[-12, 2.2, 12])
    for i in range(-5, 6):
        w = 14 * math.sqrt(max(0.05, 1 - (i / 6) ** 2))
        m.cord("strings", [[-12 - w, 1.4, 2 * i], [-12 + w, 1.4, 2 * i]], 0.18, "#f3f1ea", "plastic", spot=[-12, 1.6, 0] if i == -5 else None)
        w = 11 * math.sqrt(max(0.05, 1 - (i / 6) ** 2))
        m.cord("strings", [[-12 + 2.6 * i, 1.4, -w], [-12 + 2.6 * i, 1.4, w]], 0.18, "#f3f1ea", "plastic")
    for z in (-3, 3):
        m.cord("frame", [[1, 1.4, 2 * z], [8, 1.4, z * 0.3]], 1.3, c, "plastic")
    m.cyl("handle", 3, 20, (17, 1.6, 0), BLACK, "leather", "x", face=[0, 1, 0])
    m.row("handle", [[8, 1.6, 0], [26, 1.6, 0]], (0.3, 3.2, 3.2), "#3a3f46", "leather", gap=1.8)
    m.ball("ball", 6.4, (4, 3.2, 13), "#cfe04a", "cloth")


@thing("dumbbell", r"(dumb|bar|kettle) ?bells?|weights?( plate)?|(exercise|yoga|gym) (mat|equipment|band)|resistance band", "#30353c", "floor")
def dumbbell(m, c):
    m.cyl("bar", 3, 40, (0, 7.6, 0), STEEL, "chrome", "x", face=[0, 0, 1])
    m.row("grip", [[-7, 7.6, 0], [7, 7.6, 0]], (0.4, 3.2, 3.2), "#8d949b", "metal", gap=0.9)
    for x in (-1, 1):
        m.cyl("plates" if x > 0 else "other plates", 15, 4, (12 * x, 7.6, 0), c, "rubber", "x", face=[x, 0, 0])
        m.cyl("plates" if x > 0 else "other plates", 12, 3, (15.6 * x, 7.6, 0), RED, "rubber", "x")
        m.cyl("collar" if x > 0 else "other collar", 5, 2.4, (18.4 * x, 7.6, 0), STEEL, "chrome", "x", face=[x, 0, 0])
    m.joint("collar", turned=120)


@thing("treadmill", r"(tread ?mill|running machine|exercise bike|elliptical|rowing machine|cross trainer)( belt)?", "#2b2f35", "floor")
def treadmill(m, c):
    m.box("deck", (50, 5, 24), (-2, 4, 0), c, "plastic", round=1.2, face=[0, 0, 1])
    m.box("belt", (44, 0.8, 17), (-4, 6.9, 0), "#14171a", "rubber", round=0.3, face=[0, 1, 0])
    m.cyl("roller", 3, 18, (-26, 5, 0), STEEL, "metal", "z", face=[-1, 0, 0])
    m.box("motor cover", (9, 6, 22), (20, 7.4, 0), shade(c, 1.4), "plastic", round=1.6, face=[0, 1, 0])
    for z in (-10.6, 10.6):
        m.cord("frame", [[17, 7, z], [24, 38, z]], 2.2, STEEL, "metal", face=[0, 0, 1])
        m.cord("handrails", [[24, 34, z], [6, 32, z]], 1.9, BLACK, "rubber", face=[0, 0, 1])
        m.screw("adjusting screws", (-28, 4.6, z * 0.86), 2, 3, (-1, 0, 0))
    m.box("console", (5, 10, 24), (24, 41, 0), c, "plastic", [0, 0, -18], round=1.2, face=[-1, 0, 0])
    m.box("console", (0.5, 6, 14), (21.4, 41.8, 0), SCREEN, "screen", [0, 0, -18])
    m.box("safety key", (1, 2, 3), (21, 36.4, 7), RED, "plastic", round=0.4, face=[-1, 0, 0])


@thing("kite", r"kites?( (string|tail))?", RED, "floor")
def kite(m, c):
    with m.on(F.rot((0, 0, 1), 18), (0, 32, 0)):
        m.slab("sail", [[0, -18], [13, -4], [0, 24], [-13, -4]], 0.4, (0, 0, 0), c, "cloth", [90, 0, 0], round=0.1, face=[0, 0, 1])
        m.slab("sail", [[0, -18], [13, -4], [0, -4]], 0.5, (0, 0, 0.1), "#e6c13d", "cloth", [90, 0, 0], round=0.1)
        m.cord("spine", [[0, 18, -0.5], [0, -24, -0.5]], 0.8, WOOD, "wood", face=[0, 0, 1])
        m.cord("cross spar", [[-13, 4, -0.5], [13, 4, -0.5]], 0.8, WOOD, "wood", face=[0, 0, 1])
        m.cord("tail", [[0, -24, 0], [3, -28, 2], [-3, -30, 4]], 0.5, WHITE, "cloth")
    m.cord("string", [[0, 34, 0.5], [6, 20, 12], [16, 3, 20]], 0.25, WHITE, "cloth")
    m.cyl("reel", 5, 6, (18, 2.6, 20), WOOD, "wood", "x")


@thing("balloon", r"balloons?( (animal|arch|dog))?|party decorations?", "#c0304a", "table")
def balloon(m, c):
    for x, y, z, k in ((0, 34, 3, c), (-11, 29, -2, "#e6c13d"), (11, 28, -3, "#4a90c0")):
        of = "balloon" if x == 0 else "other balloons"
        m.ball(of, (17, 21, 17), (x, y, z), k, "plastic", face=[0, 0, 1])
        m.add(of, "cone", k, "plastic", size=[2.4, 2, 2.4], at=[x, y - 11, z])
        m.cord("string" if x == 0 else "other strings", [[x, y - 12, z], [x * 0.6 + 1, 12, z], [0, 2, 0]], 0.25, WHITE, "cloth")
    m.box("weight", (6, 3, 6), (0, 1.6, 0), BRASS, "plastic", round=0.6)


@thing("lego", r"(lego|building) (bricks?|blocks?|set)|lego|jenga|jigsaw( puzzle)?|puzzle|(rubik'?s? )cube|board game|chess ?board|playing cards|dice|domino(es)?", RED, "table")
def lego(m, c):
    def brick(of, x, y, z, k, n=4):
        m.box(of, (4 * n, 5, 8), (x, y + 2.6, z), k, "plastic", round=0.2, face=[0, 1, 0])
        for i in range(n):
            for d in (-2, 2):
                m.cyl(of, 2.4, 1, (x - 2 * n + 2 + 4 * i, y + 5.6, z + d), k, "plastic")
    brick("bottom brick", 0, 0, 0, "#2f6fae", 6)
    brick("middle brick", -2, 5.1, 0, "#e6c13d", 4)
    brick("top brick", 4, 10.2, 0, c, 3)
    brick("loose brick", 22, 0, 6, "#3f8f4f", 2)


@thing("cube_puzzle", r"rubik'?s?( cube)?|magic cube", RED, "table")
def cube_puzzle(m, c):
    ks = [c, "#2f6fae", "#e6c13d", "#3f8f4f", "#e08a2b", WHITE]
    for j, of in ((0, "bottom layer"), (1, "middle layer"), (2, "top layer")):
        y = 3.4 + 6.4 * j
        m.box(of, (19, 6.2, 19), (0, y, 0), BLACK, "plastic", round=0.5, face=[0, 1, 0] if j == 2 else [0, 0, 1])
        for i in range(3):
            for s, (side, at) in enumerate((("front", (0, 0, 9.5)), ("right", (9.5, 0, 0)), ("left", (-9.5, 0, 0)))):
                with m.on(side, (at[0], y, at[2])):
                    m.box(of, (5.4, 5.4, 0.3), (-6.3 + 6.3 * i, 0, 0.1), ks[(i * 2 + j * 3 + s) % 6], "plastic", round=0.12, face=[0, 0, 1])
            if j == 2:
                for k in range(3):
                    m.box(of, (5.4, 0.3, 5.4), (-6.3 + 6.3 * i, y + 3.2, -6.3 + 6.3 * k), ks[(i + 2 * k) % 6], "plastic", round=0.12)
    m.joint("top layer", turned=45)


@thing("puppet", r"(sock )?puppets?|snow ?man|scare ?crow|robot|origami \w+", "#eef1f3", "table")
def puppet(m, c):
    """A robot: the cheerful kind."""
    m.box("body", (18, 18, 13), (0, 19, 0), c, "plastic", round=2.4, face=[0, 0, 1])
    m.box("head", (16, 13, 13), (0, 37, 0), c, "plastic", round=3, face=[0, 0, 1])
    m.box("face", (12.6, 8, 0.6), (0, 37, 6.4), "#1f2a33", "plastic", round=0.28, face=[0, 0, 1])
    for x in (-3, 3):
        m.ball("eyes", (2.6, 3, 0.8), (x, 37.4, 6.8), "#7ed6e5", "screen", face=[0, 0, 1])
    m.cyl("neck", 5, 4, (0, 29.4, 0), DARK, "rubber")
    m.cord("antenna", [[0, 43, 0], [0, 48, 0]], 0.6, STEEL, "metal")
    m.ball("antenna", 2.4, (0, 48.6, 0), RED, "screen")
    m.box("panel", (10, 7, 0.6), (0, 20, 6.6), "#4a90c0", "plastic", round=0.28, face=[0, 0, 1])
    for x, o in ((1, ""), (-1, "other ")):
        m.cord(f"{o}arm", [[9.6 * x, 25, 0], [14 * x, 20, 1], [14 * x, 13, 5]], 3, DARK, "rubber", face=[0, 0, 1])
        m.ball(f"{o}hand", 5, (14 * x, 11.4, 5.6), c, "plastic", face=[0, 0, 1])
        m.joint(f"{o}hand", **{"with": f"{o}arm".replace(" ", "_")})
        m.box("legs", (5, 10, 6), (4.6 * x, 5, 0), DARK, "rubber", round=1.4)
        m.box("feet", (7, 3, 10), (4.6 * x, 1.6, 1.6), c, "plastic", round=1.3)


# ---------------------------------------------------------------- the desk and the workshop

@thing("stapler", r"(stapler|staple gun|staples?|staple remover|hole punch(er)?)( (tray|spring|refill))?", "#c0392b", "table")
def stapler(m, c):
    m.box("base", (32, 1.6, 7), (0, 0.9, 0), DARK, "metal", round=0.5, face=[0, 1, 0])
    m.box("anvil", (3, 0.4, 3.4), (-13, 1.9, 0), STEEL, "metal")
    m.box("magazine", (28, 2, 3.4), (-1, 4.6, 0), STEEL, "metal", [0, 0, -4], round=0.2, face=[0, 1, 0])
    m.row("staples", [[-13, 6.4, 0], [2, 5.4, 0]], (0.24, 1, 2.4), "#d6dade", "chrome", gap=0.42, face=[0, 1, 0])
    m.box("follower", (3, 1.6, 2.8), (6, 5.4, 0), "#59626a", "plastic", round=0.2)
    m.box("top arm", (31, 3.8, 6), (0, 9, 0), c, "plastic", [0, 0, -6], round=1.5, face=[0, 1, 0])
    m.cyl("hinge", 3.4, 7.4, (14, 5, 0), STEEL, "metal", "z", face=[0, 0, 1])
    m.joint("top arm", open=([14, 5, 0], [0, 0, 1], -72))
    m.joint("staples", behind="top_arm", out=[0, 6, 4], **{"with": "magazine"})
    m.joint("follower", **{"with": "magazine"})
    m.joint("magazine", behind="top_arm")
    m.joint("magazine", out=[-9, 0, 0])


@thing("power_adapter", r"((power|ac|dc|mains|wall|plug|travel|usb|laptop|router|charger|wall) )*(adapter|adaptor|power (supply|brick)|power plug|wall plug)( (cable|cord|plug))?", "#2b2f35", "table")
def power_adapter(m, c):
    """The plug with a box on it, and the thin cable to whatever it feeds."""
    m.box("adapter", (9, 6.4, 8), (-9, 3.4, 0), c, "plastic", round=0.9, face=[0, 1, 0])
    for z in (-1.9, 1.9):
        m.box("pins", (3.4, 1.3, 0.5), (-15, 3.4, z), "#d6b25a", "chrome", round=0.1, face=[-1, 0, 0])
    with m.on("top", (-9, 6.62, 0)):
        m.text("adapter", "12 V  1 A", (6, 1.8), (0, 0, 0.05), c, "#c9d0d4")
    m.cord("cable", [[-4.6, 3, 0], [0, 1, 1], [4, 0.5, 5], [10, 0.5, 3], [13, 0.6, -3], [18, 1, -4]], 0.6, c, "rubber")
    m.cyl("connector", 1.7, 4, (19.6, 1.1, -4.3), c, "plastic", "x", face=[1, 0, 0])
    m.cyl("connector", 1, 2, (22.4, 1.1, -4.4), STEEL, "chrome", "x")
    m.joint("connector", **{"with": "cable"})


@thing("calculator", r"calculator|cash register|till|card (reader|machine)|key ?pad", "#30353c", "table")
def calculator(m, c):
    m.box("body", (20, 2.6, 30), (0, 1.4, 0), c, "plastic", round=1.1, face=[0, 1, 0])
    with m.on("top", (0, 2.7, -9.4)):
        F.screen(m, "display", 16, 5, "3.1415", c="#7f9a86")
    for i in range(16):
        m.box("keys", (3.4, 0.9, 3), (-6.4 + 4.3 * (i % 4), 3, -2.4 + 4 * (i // 4)), "#e08a2b" if i % 4 == 3 else "#d7dbdd", "plastic", round=0.35)
        with m.on("top", (-6.4 + 4.3 * (i % 4), 3.47, -2.4 + 4 * (i // 4))):
            m.text("keys", "789/456+123-0.=%"[i], (2, 2), (0, 0, 0), "#e08a2b" if i % 4 == 3 else "#d7dbdd")
    m.box("battery cover", (9, 0.4, 7), (0, 0.2, 5), shade(c, 0.8), "plastic", face=[0, -1, 0])


@thing("pen", r"((fountain|ball ?point|ink|gel|leaky|apple|digital) )+(pen|pencil|stylus)|(pen|ink) (refill|cartridge|nib)|nib|pencil sharpener", "#2f4f8a", tool={"grip": [0, 6, 0], "hold": "pinch", "thick": 1.2, "tilt": 34})
def pen(m, c):
    m.add("nib", "cone", BRASS, "brass", size=[1.1, 3, 1.1], at=[0, 1.5, 0], turn=[180, 0, 0])
    m.cyl("barrel", 1.5, 13, (0, 9.4, 0), c, "plastic")
    m.cyl("ring", 1.6, 0.6, (0, 9.4, 0), BRASS, "brass")
    m.box("clip", (0.4, 6, 0.4), (0, 13, 0.9), BRASS, "brass", round=0.15)


@thing("envelope", r"envelopes?|(birthday |greeting |post)?cards?(?= (making|for|to))|letters?(?= (in|to))|stamps?|invitation|bookmark|calendar|poster|map", "#f1e9d6", "table")
def envelope(m, c):
    m.box("envelope", (32, 0.7, 22), (0, 0.5, 0), c, "paper", round=0.2, face=[0, 1, 0])
    for a in ([[-16, -11], [0, 1.6], [-16, 11]], [[16, -11], [0, 1.6], [16, 11]]):
        m.slab("folds", a, 0.16, (0, 0.94, 0), shade(c, 0.95), "paper", round=0.04)
    m.slab("flap", [[-16, -11], [16, -11], [0, 3]], 0.24, (0, 1.12, 0), shade(c, 1.2), "paper", round=0.06, face=[0, 1, 0], spot=[0, 1.3, 0])
    m.box("letter", (28, 0.3, 18), (0, 1, 0.4), WHITE, "paper", face=[0, 1, 0])
    m.joint("flap", open=([0, 1, -11], [1, 0, 0], -168))
    m.joint("letter", out=[0, 1, -14], behind="flap")


@thing("whiteboard", r"(white|black|chalk|notice|cork|pin) ?board|easel|canvas( painting)?|painting|picture hanging|sign( ?post)?", "#f6f7f7", "floor")
def whiteboard(m, c):
    for x in (-1, 1):
        m.cord("legs", [[17 * x, 0.6, 10], [6 * x, 50, -2]], 1.6, WOOD, "wood")
    m.cord("legs", [[0, 0.6, -16], [0, 50, -3]], 1.6, WOOD, "wood")
    m.box("board", (46, 30, 1.4), (0, 31, 2.4), c, "plastic", [-9, 0, 0], round=0.3, face=[0, 0.15, 0.98])
    m.box("frame", (48, 32, 1), (0, 31, 1.9), WOOD, "wood", [-9, 0, 0], round=0.3)
    m.box("ledge", (48, 1.6, 4), (0, 15, 5.6), WOOD, "wood", round=0.4)
    m.cyl("marker", 1.4, 9, (8, 16.6, 6), "#2f6fae", "plastic", "x")
    m.box("eraser", (6, 2, 2.4), (-6, 16.8, 6), "#4a5058", "cloth", round=0.5)


@thing("microscope", r"microscope( (lens|slide|eyepiece))?|(glass )?slide|eyepiece", "#eef1f3", "table")
def microscope(m, c):
    m.box("base", (20, 3.4, 26), (0, 1.8, 0), c, "plastic", round=1.4, face=[0, 1, 0])
    m.cord("arm", [[0, 3, -10], [0, 17, -13], [0, 30, -10], [0, 34, -3]], 4.4, c, "plastic")
    m.box("stage", (17, 1.4, 15), (0, 15, 0), BLACK, "metal", round=0.3, face=[0, 1, 0])
    m.box("slide", (13, 0.4, 4), (0, 16, 1), "#cfe8f0", "glass", face=[0, 1, 0])
    m.joint("slide", out=[0, 1, 11])
    m.cyl("light", 5, 2, (0, 4.4, 1), "#fff3cf", "screen", face=[0, 1, 0])
    m.cyl("nosepiece", 7, 2.4, (0, 27, 0), STEEL, "chrome", face=[0, 0, 1])
    for x, a in ((0, 0), (3, 24), (-3, -24)):
        m.cyl("objective lens" if x == 0 else "other lenses", 2.4, 7, (x * 1.3, 22.6, 0.6), STEEL, "chrome", [0, 0, a], face=[0, 0, 1])
    m.cyl("tube", 5, 13, (0, 36, 0), BLACK, "plastic", [16, 0, 0])
    m.cyl("eyepiece", 4, 6, (0, 44.4, 2.4), DARK, "rubber", [16, 0, 0], face=[0, 0.9, 0.3])
    m.cyl("focus knob", 5.4, 3, (5, 11, -12), BLACK, "plastic", "x", face=[1, 0, 0])
    m.joint("focus knob", turned=120)


@thing("telescope", r"((refractor|reflector|astronomical|my|new) )*telescope( (tube|mount|tripod|lens|eyepiece))?|finder ?scope", "#e9edf0", "floor")
def telescope(m, c):
    """A refractor on a tripod, looking up to the left."""
    a = 24
    along, up = [math.cos(math.radians(a)), math.sin(math.radians(a))], [-math.sin(math.radians(a)), math.cos(math.radians(a))]

    def at(d, h=0.0, z=0.0):                                       # so far towards the sky, so far above the middle of the tube
        return (-d * along[0] + -h * up[0] * -1, 50 + d * along[1] + h * up[1], z)
    lie = [0, 0, 90 - a]
    for x, z in ((-15, 9), (15, 9), (0, -17)):
        m.cord("tripod", [[x * 0.1, 40, z * 0.1], [x, 0.6, z]], 1.8, "#7a5534", "wood", face=[0, 0, 1])
    m.cyl("tripod", 12, 0.8, (0, 17, 0), "#59626a", "metal")
    m.cyl("tripod", 6, 3, (0, 40.4, 0), DARK, "metal")
    m.cyl("mount", 5, 5, (0, 44, 0), "#59626a", "metal", face=[0, 0, 1], spot=[0, 44, 2.6])
    m.box("mount", (8, 2, 6), at(0, -4.2), "#59626a", "metal", [0, 0, -a], round=0.4)
    m.cyl("screw", 2.4, 3, (0, 44, 4), BLACK, "plastic", "z", face=[0, 0, 1])
    m.joint("screw", turned=120, out=[0, 0, 10])
    m.cyl("tube", 6.6, 44, at(2), c, "paint", lie, face=[0, 0, 1])
    m.cyl("tube", 7.4, 1.2, at(-6), DARK, "metal", lie)
    m.cyl("tube", 7.4, 1.2, at(7), DARK, "metal", lie)
    m.cyl("tube", 8.4, 9, at(26), shade(c, 0.94), "paint", lie)
    m.cyl("objective lens", 7.2, 0.8, at(30.3), "#3a5f8a", "glass", lie, face=[-along[0], along[1], 0])
    m.cyl("lens cap", 9, 1.6, at(31.4), BLACK, "plastic", lie, face=[-along[0], along[1], 0])
    m.joint("lens cap", **{"with": "tube"})
    m.joint("objective lens", behind="lens_cap", **{"with": "tube"})
    m.cyl("focuser", 4.6, 6, at(-22.6), DARK, "metal", lie, face=[0, 0, 1])
    m.cyl("focus knob", 3, 1.6, at(-22.6, -1.2, 3.2), BLACK, "plastic", "z", face=[0, 0, 1])
    m.joint("focus knob", turned=120, **{"with": "focuser"})
    m.joint("focuser", **{"with": "tube"})
    m.cyl("eyepiece", 3.4, 6, at(-28), BLACK, "rubber", lie, face=[along[0], -along[1], 0])
    m.joint("eyepiece", **{"with": "tube"})
    m.cyl("finder", 2.4, 12, at(-12, 6.4), DARK, "metal", lie, face=[0, 0, 1])
    m.cyl("finder", 1.2, 3, at(-12, 4), DARK, "metal", [0, 0, -a])
    m.joint("finder", **{"with": "tube"})


@thing("globe", r"globe|earth|planets?|world|moon|solar system|sun|eclipse|orbit|seasons|day and night", "#3f7fb5", "table")
def globe(m, c):
    """The sun, the earth and the moon: not to scale."""
    m.ball("sun", 20, (-19, 22, 0), "#f6b93a", "screen", face=[0, 0, 1])
    m.ball("earth", 12, (13, 22, 0), c, "plastic", face=[0, 0, 1])
    for x, y, z, a, b in ((11.6, 24, 4.9, 6, 4), (15.6, 20.4, 4.4, 4, 5), (10, 19.6, 3.6, 3, 3), (13, 27.4, 1, 5, 1.6)):
        m.ball("land", (a, b, 2.4), (x, y, z), "#5f9a4a", "food", face=[0, 0, 1])
    m.joint("land", **{"with": "earth"})
    m.ball("moon", 4, (23, 25, 4), "#d3d5d6", "foam", face=[0, 0, 1])
    m.ring("moon path", 23, 0.24, (13, 22, 0), "#8d949b", "metal", [14, 0, 14])
    m.cord("axis", [[10.4, 14, 0], [15.6, 30, 0]], 0.4, STEEL, "metal", face=[0, 0, 1])
    for x, y in ((-19, 6), (13, 8)):
        m.cord("stands", [[x, 1, 0], [x, y + 8, 0]], 0.7, BLACK, "metal")
        m.cyl("stands", 11, 1, (x, 0.6, 0), BLACK, "metal")
    m.joint("moon", open=([13, 22, 0], [0.24, 0.94, 0.24], 120))


@thing("atom", r"atoms?|molecules?|dna|electrons?|nucleus|(water|chemical) molecule|virus|cell(?= (work|divide|biology))", "#c0392b", "table")
def atom(m, c):
    for i in range(9):
        a, y = 2.4 * i, -3.4 + 0.85 * i
        r = 3.4 * math.sqrt(max(0.1, 1 - (y / 4.4) ** 2))
        m.ball("protons" if i % 2 else "neutrons", 4.6, (r * math.cos(a), 25 + y, r * math.sin(a)), c if i % 2 else "#8d949b", "plastic", face=[0, 0, 1])
    for a in (0, 60, 120):
        m.ring("electron paths", (42, 15), 0.4, (0, 25, 0), "#59626a", "metal", [0, 0, a])
        m.ball("electrons", 2.6, (21 * math.cos(math.radians(a)), 25 + 21 * math.sin(math.radians(a)), 0), "#4a90c0", "screen", face=[0, 0, 1])
    m.cord("stand", [[0, 1, 0], [0, 20, 0]], 0.8, BLACK, "metal")
    m.cyl("stand", 14, 1.2, (0, 0.6, 0), BLACK, "metal")


@thing("magnet", r"(electro|horse ?shoe |fridge )?magnets?|compass", RED, "table")
def magnet(m, c):
    pts = arc(13, 11, 0, 180, 360 + 15)
    m.cord("magnet", [[x, 22 - z, 0] for x, _, z in pts], 7, c, "paint", face=[0, 0, 1])
    for x, w in ((-11, "N"), (11, "S")):
        m.cyl("poles", 7.2, 12, (x, 15, 0), STEEL, "metal", face=[0, -1, 0])
        m.text("poles", w, (4, 4), (x, 15, 3.64), STEEL, BLACK, bend=3.64)
    for i in range(5):
        m.cord("field lines", [[-11, 8.6, 0], [-5, 7 - 1.1 * i, 0], [5, 7 - 1.1 * i, 0], [11, 8.6, 0]], 0.24, "#4a90c0", "plastic", face=[0, 0, 1])
    m.row("filings", [[-13, 0.6, 3], [13, 0.6, 3]], (0.4, 1.4, 0.4), "#59626a", "metal", gap=1.1)


@thing("engine_model", r"(four[- ]stroke|combustion|petrol|steam|jet|piston|electric) (engine|motor)|pistons?|crank ?shaft|cylinder head|gear ?box|gears?(?= work)|clutch|turbine|generator|dynamo", "#8d949b", "table")
def engine_model(m, c):
    """One cylinder cut open: valves, spark plug, piston, rod and crank."""
    for x in (-10, 10):
        m.box("cylinder", (3, 24, 14), (x, 30, 0), c, "metal", face=[0, 0, 1])
    m.box("cylinder", (23, 3, 14), (0, 43, 0), c, "metal")
    m.box("cylinder", (20, 24, 0.8), (0, 30, -7), shade(c, 0.6), "metal")
    m.cyl("piston", 16, 8, (0, 29, 0), STEEL, "chrome", face=[0, 0, 1])
    for y in (30.4, 32):
        m.ring("piston", 16.4, 0.5, (0, y, 0), BLACK, "metal")
    m.box("connecting rod", (3, 19, 2.4), (2, 18.6, 1), "#59626a", "metal", [0, 0, 11], round=0.6, face=[0, 0, 1])
    m.cyl("crankshaft", 15, 3, (0, 9, 0), "#59626a", "metal", "z", face=[0, 0, 1])
    m.cyl("crankshaft", 3.4, 14, (0, 9, 0), STEEL, "chrome", "z")
    m.cyl("crankshaft", 3, 6, (4, 10, 2), BRASS, "brass", "z")
    for x, of, k in ((-5, "inlet valve", "#4a90c0"), (5, "exhaust valve", RED)):
        m.cyl(of, 1, 12, (x, 45, 0), k, "metal", face=[0, 0, 1])
        m.cyl(of, 5.4, 1, (x, 40.6, 0), k, "metal")
        m.joint(of, up=[0, 2, 0])
    m.cyl("spark plug", 2, 8, (0, 47, 0), WHITE, "plastic", face=[0, 0, 1])
    m.ball("spark", 2.4, (0, 40, 0), "#f6c343", "screen", face=[0, 0, 1])
    m.joint("piston", up=[0, 6, 0])
    m.joint("crankshaft", turned=120)
    m.box("base", (26, 2, 18), (0, 1, 0), WOOD, "wood")
