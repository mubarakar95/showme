"""More ready-made things: the body and what is done for it, babies and children, first aid, and pets (see things.py).

The person is a plain figure, like a doll in a first-aid book: it shows where, and leaves out who.
"""
from __future__ import annotations

import math

from . import fittings as F
from .things import BLACK, DARK, RED, STEEL, WHITE, shade, thing, wheel

SKIN, CLOTH = "#d9a27c", "#5f8fb4"


def limb(m, of, a, b, thick, c, finish="skin", **k):
    """A rounded piece from one point to another."""
    m.cord(of, [a, [(p + q) / 2 for p, q in zip(a, b, strict=True)], b], thick, c, finish, **k)
    for q in (a, b):
        m.ball(of, thick, q, c, finish)


# ---------------------------------------------------------------- parts of the body

@thing("foot", r"((sprained|twisted|swollen|left|right|injured|sore|my|own) )*(ankles?|foot|feet|toes?|toe ?nails?|heel|leg|knee|shin|calf|thigh|blister)( (wound|cramp|injury))?", SKIN, "table")
def foot(m, c):
    limb(m, "leg", [16, 34, 0], [4, 12, 0], 9.4, c, face=[0, 0, 1])
    m.ball("ankle", (10.4, 10, 9.6), (2.6, 9, 0), c, "skin", face=[0, 0, 1])
    m.ball("ankle", (3, 3, 2), (2.6, 9.6, 4.6), shade(c, 0.95), "skin")
    m.ball("heel", (10, 9, 8.6), (4.6, 5, 0), c, "skin", face=[1, 0, 0])
    m.add("foot", "capsule", c, "skin", size=[9.4, 22, 7.4], at=[-6, 4.6, 0], turn=[0, 0, 96], face=[0, 1, 0])
    for i in range(5):
        z = -3.8 + 1.95 * i
        s = 3 if i == 4 else 2.2 - 0.12 * (3 - i)
        m.ball("big toe" if i == 4 else "toes", (s * 1.7, s, s), (-17.6 + 0.35 * abs(3 - i), 2.6, z), c, "skin", face=[0, 1, 0])
        m.ball("big toe nail" if i == 4 else "nails", (s * 0.7, 0.4, s * 0.7), (-18.6 + 0.35 * abs(3 - i), 2.6 + s * 0.45, z), "#f2d3c4", "plastic", face=[0, 1, 0])


@thing("hand", r"((left|right|injured|burnt|cut|bleeding|my|own) )*(hands?|fingers?|thumbs?|wrists?|palms?|finger ?nails?|nails?(?= (polish|varnish|art|care))|knuckles?|forearms?|splinter)( (wound|cut|burn|nail))?|manicure", SKIN, "table")
def hand(m, c):
    """Lying on the table, back of the hand up."""
    limb(m, "forearm", [0, 3, 30], [0, 2.8, 12], 7, c, face=[0, 1, 0])
    m.ball("wrist", (7, 5, 7), (0, 2.8, 11.6), c, "skin", face=[0, 1, 0])
    m.box("palm", (11, 3.8, 12), (0, 2.6, 3), c, "skin", round=1.8, face=[0, 1, 0])
    for i, (x, long) in enumerate(((-4.1, 8.4), (-1.4, 10), (1.4, 9.4), (4.1, 7))):
        of = "index finger" if i == 0 else "fingers"
        limb(m, of, [x, 2.6, -2.4], [x * 1.18, 2.1, -2.4 - long], 2.3, c, face=[0, 1, 0], spot=[x * 1.12, 3.4, -2.4 - long * 0.6] if i == 0 else None)
        m.ball("index nail" if i == 0 else "nails", (1.4, 0.4, 1.8), (x * 1.18, 3.1, -2.8 - long), "#f2d3c4", "plastic", face=[0, 1, 0])
    limb(m, "thumb", [-5, 2.4, 5], [-10.4, 1.9, -0.6], 2.7, c, face=[0, 1, 0])
    m.ball("thumb nail", (1.6, 0.4, 2), (-10.8, 3, -1), "#f2d3c4", "plastic", face=[0, 1, 0])
    m.cord("cut", [[1, 4.6, 0], [3, 4.7, 2], [4, 4.6, 5]], 0.5, "#b5282a", "skin", face=[0, 1, 0])
    m.fault("cut")


@thing("head", r"((my|own|bleeding|blocked|left|right|sore) )*(head|face|eyes?|eye ?(brows?|lashes|lids?)|nose|mouth|lips?|ears?|cheeks?|forehead|chin|beard|moustache|skin|neck|nose ?bleed)( (wound|make ?up|mask|wax|shape))?|make ?up", SKIN, "table")
def head(m, c):
    m.add("neck", "cylinder", c, "skin", size=[11, 12, 11], at=[0, 9, -1], face=[0, 0, 1])
    m.box("shoulders", (40, 7, 15), (0, 3.4, -1), CLOTH, "cloth", round=3.2)
    m.ball("head", (22, 28, 24), (0, 28, 0), c, "skin", face=[0, 0, 1], spot=[0, 33, 11.6])
    m.ball("hair", (23.6, 21, 25), (0, 33.4, -2.6), "#4a3020", "foam", face=[0, 1, 0])
    for x, o in ((1, ""), (-1, "other ")):
        m.ball(f"{o}ear", (3, 6.4, 4), (11.2 * x, 27, -1), c, "skin", face=[x, 0, 0])
        m.ball(f"{o}eye", (4.6, 2.8, 1.6), (4.4 * x, 29.6, 10.6), "#f7f7f4", "plastic", face=[0, 0, 1])
        m.ball(f"{o}eye", (2.1, 2.1, 0.9), (4.4 * x, 29.6, 11.3), "#3f6f8a", "plastic")
        m.ball(f"{o}eye", (1, 1, 0.5), (4.4 * x, 29.6, 11.7), BLACK, "plastic")
        m.cord(f"{o}eyebrow", [[2.2 * x, 32.6, 11], [4.6 * x, 33.4, 10.8], [7 * x, 32.5, 9.6]], 0.8, "#4a3020", "cloth", face=[0, 0, 1])
        m.ball("cheek" if x > 0 else "other cheek", (5, 5, 2), (6 * x, 24.4, 8.8), shade(c, 1.04), "skin", face=[0, 0, 1])
    m.ball("nose", (3.6, 5.6, 4.4), (0, 26, 12), c, "skin", face=[0, 0, 1])
    m.ball("mouth", (7, 1.5, 1.6), (0, 20.8, 10.4), "#b5555a", "skin", face=[0, 0, 1])
    m.ball("mouth", (6, 1.6, 1.6), (0, 19.8, 10.2), "#c2666a", "skin")
    m.ball("chin", (7, 4, 4), (0, 17, 8), c, "skin", face=[0, 0, 1])


@thing("long_hair", r"((my|her|own|long|curly|wet|dry|tangled|straight) )*(hair|braids?|plaits?|pony ?tail|dread ?locks|hair ?(style|cut|do|line|bun)|fringe|scalp|bun)(?! (dryer|dr|clip|tie|band|brush|in|on|from))|french (braid|plait)", "#6b4326", "table")
def long_hair(m, c):
    """Seen from behind: three strands to plait."""
    m.box("shoulders", (42, 8, 14), (0, 4, 0), CLOTH, "cloth", round=3.6)
    m.cyl("neck", 10, 9, (0, 11, 0), SKIN, "skin")
    m.ball("head", (25, 29, 26), (0, 32, 0), c, "foam", face=[0, 0, 1])
    for x in (-1, 1):
        m.ball("ears", (3, 6, 4), (12.4 * x, 29, -2), SKIN, "skin", face=[x, 0, 0])
    for of, x in (("left strand", -7), ("middle strand", 0), ("right strand", 7)):
        for i in range(3):
            m.cord(of, [[x * 0.7 + (i - 1) * 1.9, 39, 11.6], [x + (i - 1) * 2, 26, 14], [x + (i - 1) * 1.8, 13, 13.4], [x + (i - 1) * 1.1, 4, 12.6]], 2.7, shade(c, 0.92 + 0.1 * i), "cloth", face=[0, 0, 1], spot=[x, 16, 15] if i == 0 else None)


@thing("teeth", r"((my|own|wisdom|loose|sensitive|upper|lower|front|back) )*(teeth|tooth|gums?|dentures?|braces|tongue|molar|enamel|cavity|retainer)", "#f7f4ea", "table")
def teeth(m, c):
    for y, o, s in ((9, "lower", 1), (19, "upper", -1)):
        m.cord(f"{o} gum", [[-15, y - 3 * s, -9], [-12, y - 3 * s, 3], [0, y - 3 * s, 9], [12, y - 3 * s, 3], [15, y - 3 * s, -9]], 5.4, "#d9777a", "skin", face=[0, 0, 1])
        for i in range(10):
            a = math.radians(180 - 20 * i)
            x, z = 14.4 * math.cos(a), -8 + 16.4 * math.sin(a)
            m.box("front tooth" if i == 5 and o == "upper" else f"{o} teeth", (4 if 2 < i < 7 else 4.6, 6, 2.8 if 2 < i < 7 else 4.2), (x, y + 0.6 * s, z), c, "plastic", [0, 90 - math.degrees(a), 0], round=1, face=[0, 0, 1])
    m.ball("tongue", (15, 3.4, 15), (0, 8, -3), "#d0666c", "skin", face=[0, 1, 0])
    m.joint("upper teeth", **{"with": "upper_gum"})
    m.joint("front tooth", **{"with": "upper_gum"})


@thing("person", r"((sick|injured|unconscious|choking|adult|old|young|whole|my|elderly) )*(persons?|patients?|casualty|body|man|woman|human|mannequin|figure|chest|back(?= (pain|massage))|spine|belly|stomach|shoulders?|arms?|elbow|yourself|victim|rib ?cage)( (pain|massage|wound))?|cpr|recovery position|heimlich", CLOTH, "floor")
def person(m, c):
    """Standing, arms a little out."""
    m.ball("head", (8.4, 10.4, 9), (0, 52.6, 0), SKIN, "skin", face=[0, 0, 1])
    m.ball("hair", (9, 7.4, 9.4), (0, 55, -0.9), "#4a3020", "foam")
    m.cyl("neck", 3.8, 4, (0, 46.6, 0), SKIN, "skin", face=[0, 0, 1])
    m.add("chest", "capsule", c, "cloth", size=[15, 17, 8.6], at=[0, 38, 0], face=[0, 0, 1])
    m.add("belly", "capsule", c, "cloth", size=[12.6, 13, 8], at=[0, 30, 0], face=[0, 0, 1])
    m.ball("hips", (13.4, 9, 9), (0, 25.4, 0), "#3a4a5c", "cloth", face=[0, 0, 1])
    for x, o in ((1, ""), (-1, "other ")):
        m.ball(f"{o}shoulder", 5.8, (7.6 * x, 43, 0), c, "cloth", face=[0, 0, 1])
        limb(m, f"{o}arm", [8 * x, 42.6, 0], [12.4 * x, 33, 0], 4, SKIN, face=[0, 0, 1])
        limb(m, f"{o}forearm", [12.4 * x, 33, 0], [14.6 * x, 23.6, 2], 3.2, SKIN, face=[0, 0, 1])
        m.ball(f"{o}hand", (3.2, 5, 2.4), (15.2 * x, 21, 2.6), SKIN, "skin", face=[0, 0, 1])
        limb(m, f"{o}thigh", [3.6 * x, 24, 0], [4.4 * x, 13.6, 0.4], 5.8, "#3a4a5c", "cloth", face=[0, 0, 1])
        limb(m, f"{o}leg", [4.4 * x, 13.6, 0.4], [4.8 * x, 3, 0], 4.4, "#3a4a5c", "cloth", face=[0, 0, 1])
        m.ball(f"{o}foot", (4.4, 3, 9), (5 * x, 1.6, 2), DARK, "leather", face=[0, 1, 0])
    for x, o in ((1, ""), (-1, "other ")):
        for a, b in ((f"{o}hand", f"{o}forearm"), (f"{o}forearm", f"{o}arm"), (f"{o}foot", f"{o}leg"), (f"{o}leg", f"{o}thigh")):
            m.joint(a, **{"with": b.replace(" ", "_")})
        m.joint(f"{o}arm", up=[5 * x, 9, 0], open=([7.6 * x, 43, 0], [0, 0, 1], 95 * x))
        m.joint(f"{o}thigh", up=[0, 0, 0.1], open=([3.6 * x, 24, 0], [1, 0, 0], -80))
        m.joint(f"{o}leg", open=([4.4 * x, 13.6, 0.4], [1, 0, 0], 85))
        m.joint(f"{o}forearm", open=([12.4 * x, 33, 0], [1, 0, 0], -100))
    m.joint("hair", **{"with": "head"})


@thing("baby", r"((new ?born|crying|my) )*(baby|babies|infant|new ?born|toddler|child|kid)(?! (seat|car seat|gate|bottle|monitor|food|carrier|bath|cot))", "#a9cfd9", "table")
def baby(m, c):
    """Lying on a mat, as if on a changing table."""
    m.box("mat", (52, 2.4, 34), (0, 1.2, 0), "#e8dcc2", "cloth", round=1)
    m.ball("head", (13, 12.6, 13), (-14.6, 8.6, 0), "#e3b190", "skin", face=[0, 1, 0])
    m.ball("hair", (8, 6, 8), (-19, 10, 0), "#8a5a34", "foam")
    for z in (-2.4, 2.4):
        m.ball("eyes", (1.3, 0.8, 1.2), (-13.4, 14.5, z), "#33404a", "plastic", face=[0, 1, 0])
    m.ball("mouth", (1, 0.6, 2.4), (-10.4, 13.2, 0), "#c2666a", "skin", face=[0, 1, 0])
    m.add("body", "capsule", c, "cloth", size=[14, 21, 10], at=[0.4, 7.4, 0], turn=[0, 0, 90], face=[0, 1, 0])
    m.ball("nappy", (11, 10.6, 15), (10, 7.4, 0), WHITE, "cloth", face=[0, 1, 0])
    for z in (-5.4, 5.4):
        m.box("tabs", (3, 0.6, 3), (7.6, 12, z), "#6fb0d0", "cloth", [14 * (1 if z > 0 else -1), 0, 0], round=0.2, face=[0, 1, 0])
    m.joint("tabs", **{"with": "nappy"})
    for s in (-1, 1):
        limb(m, "legs", [12, 7, 4.6 * s], [20, 8, 7 * s], 5, "#e3b190", face=[0, 1, 0])
        m.ball("feet", (6, 4, 4), (23, 8.6, 7.6 * s), "#e3b190", "skin", face=[1, 0, 0])
        limb(m, "arms", [-6, 7.6, 6 * s], [-3.4, 6, 12.6 * s], 3.8, "#e3b190", face=[0, 1, 0])
        m.ball("hands", 3.8, (-2.6, 5.8, 14.4 * s), "#e3b190", "skin", face=[0, 1, 0])
    m.joint("feet", **{"with": "legs"})
    m.joint("legs", up=[0, 5, 0])


# ---------------------------------------------------------------- first aid and care

@thing("nappy_part", r"((clean|new|fresh|dirty|used|disposable|cloth|old|soiled|wet) )*(nappy|nappies|diapers?)", WHITE, "table")
def nappy_part(m, c):
    m.slab("nappy", [[-14, -10], [-14, 10], [-6, 6], [6, 6], [14, 10], [14, -10], [6, -6], [-6, -6]], 1.4, (0, 0.8, 0), c, "cloth", round=0.6)
    m.box("pad", (18, 0.8, 7), (0, 1.6, 0), "#e6eef2", "cloth", round=0.35)
    for z in (-10.6, 10.6):
        m.box("tabs", (4, 0.4, 3.4), (-12, 1.2, z), "#6fb0d0", "cloth", round=0.15)


@thing("bandage", r"((elastic|crepe|compression|sterile|medical|adhesive|triangular|gauze) )*(bandages?|gauze|dressing|sling|medical tape)", "#efe4cf", tool={"grip": [0, 4.4, 0], "thick": 6.4, "hold": "wide", "stands": True})
def bandage(m, c):
    m.cyl("roll", 7.4, 8, (0, 4, 0), c, "cloth")
    m.cyl("core", 2.4, 8.1, (0, 4, 0), shade(c, 0.7), "cloth")
    m.band("end", [[2, 4, 3.4], [6, 4, 3.8], [11, 4, 2.6], [15, 4, 3.4]], 8, 0.2, c, "cloth", face=[0, 0, 1])


@thing("plaster", r"(sticking )?plasters?(?! (wall|board|er))|band[- ]?aids?|adhesive strip|blister plaster|patch bandage", "#d9a878", "table")
def plaster(m, c):
    m.box("plaster", (24, 0.6, 8), (0, 0.4, 0), c, "cloth", round=0.28)
    m.box("pad", (8, 0.5, 6), (0, 0.8, 0), WHITE, "cloth", round=0.2)
    for x in (-6.4, 6.4):
        m.box("backing", (9, 0.2, 5.6), (x * 1.16, 0.9, 0), "#eef2f3", "paper", [0, 0, 4 if x > 0 else -4])


@thing("first_aid_kit", r"first[- ]aid (kit|box|bag)|medical kit", "#c0392b", "table")
def first_aid_kit(m, c):
    m.box("case", (32, 9, 20), (0, 4.6, 0), c, "plastic", round=1.4, face=[0, 0, 1])
    m.box("inside", (29, 0.4, 17), (0, 9.2, 0), "#f2f2ee", "cloth")
    m.cyl("bandage", 5, 6, (-9, 11, 2), "#efe4cf", "cloth", "x")
    m.box("plasters", (8, 2.4, 6), (0, 10.4, 3), "#d9a878", "paper", round=0.3)
    m.cyl("bottle", 4, 7, (9, 11.4, -3), "#4a90c0", "plastic", "x")
    m.box("lid", (32, 5, 20), (0, 12, 0), c, "plastic", round=1.4, face=[0, 1, 0])
    m.box("lid", (9, 0.3, 3), (0, 14.6, 0), WHITE, "paint")
    m.box("lid", (3, 0.3, 9), (0, 14.6, 0), WHITE, "paint")
    m.joint("lid", open=([0, 9.6, -10], [1, 0, 0], -100))
    with m.on("front", (0, 9.6, 10)):
        F.latch(m, "latch", 5, 4)
    for n in ("inside", "bandage", "plasters", "bottle"):
        m.joint(n, behind="lid")


@thing("thermometer", r"(digital |ear |fever |meat |oral |kitchen |forehead )?thermometer|temperature probe", WHITE, "table")
def thermometer(m, c):
    m.add("thermometer", "capsule", c, "plastic", size=[5, 24, 2.6], at=[4, 1.6, 0], turn=[0, 0, 90], face=[0, 1, 0])
    m.cyl("tip", 1.5, 8, (-11, 1.6, 0), "#d3d7da", "chrome", "x")
    m.ball("tip", (2, 1.5, 1.5), (-15, 1.6, 0), "#d3d7da", "chrome")
    with m.on("top", (2, 2.8, 0)):
        F.screen(m, "display", 8, 3, "36.8")
    m.cyl("button", 2.4, 0.6, (12, 3, 0), "#4a90c0", "plastic", face=[0, 1, 0])


@thing("blood_pressure_monitor", r"blood[- ]pressure (monitor|cuff|machine|meter)|(glucose|blood sugar) (meter|monitor)|glucometer|pulse oximeter|nebuli[sz]er|hearing aids?", "#eef1f2", "table")
def blood_pressure_monitor(m, c):
    m.box("monitor", (18, 6, 14), (-8, 3.2, 0), c, "plastic", round=1.6, face=[0, 1, 0])
    with m.on("top", (-9.6, 6.2, 1)):
        F.screen(m, "display", 10, 9, "120 / 80")
        F.button(m, "button", 3, "#4a90c0")
    for p in m.parts:
        if p["of"] == "button":
            p["at"] = [-1.8, 6.5, -2]
    m.box("contacts", (11.4, 3.6, 0.3), (-9, 3.2, -7), DARK, "plastic", round=0.1, face=[0, 0, -1])
    m.cyl("battery", 2, 9, (-9, 3.2, -7.2), "#d08a2a", "metal", "x", face=[0, 0, -1])
    m.cyl("battery", 0.8, 0.8, (-4.2, 3.2, -7.2), STEEL, "metal", "x")
    m.box("battery cover", (12, 4.2, 0.5), (-9, 3.2, -8.5), shade(c, 0.9), "plastic", round=0.2, face=[0, 0, -1])
    m.joint("battery cover", out=[0, 0, -12])
    m.joint("battery", behind="battery_cover", out=[0, 0, -9])
    m.cord("tube", [[0, 3, -7], [1, 1, -13], [8, 1, -12], [13, 4, -5]], 0.9, DARK, "rubber")
    m.add("cuff", "tube", "#3f5f8a", "cloth", size=[15, 14, 15], at=[15, 7.4, 0], thick=1, face=[0, 0, 1])


@thing("pill_bottle", r"(pills?|tablets?(?= (bottle|pack|box))|medicine|vitamin|painkiller|medication|capsule|antibiotic|cough syrup|eye ?drops?|inhaler)( (bottle|pack|box|packet|strip|organi[sz]er|spray))?|inhaler|spacer|asthma pump", "#e08a2b", "table")
def pill_bottle(m, c):
    m.cyl("bottle", 11, 16, (0, 8.2, 0), c, "clear", face=[0, 0, 1])
    m.cyl("bottle", 10.6, 0.8, (0, 0.6, 0), c, "plastic")
    m.text("label", "MEDICINE", (11, 8), (0, 8, 5.56), WHITE, bend=5.56)
    for i in range(9):
        a = 2.4 * i
        m.add("pills", "capsule", WHITE if i % 2 else RED, "plastic", size=[1.8, 3.8, 1.8], at=[2.7 * math.cos(a), 2 + 0.9 * i, 2.7 * math.sin(a)], turn=[70, 40 * i, 30])
    with m.on("top", (0, 16, 0)):
        F.cap(m, "cap", 11.6, WHITE, 0, 4)
    m.joint("pills", behind="cap", out=[0, 11, 6])


@thing("wheelchair", r"wheel ?chair( (brake|wheel|seat|footrest))?|walking frame|walker|rollator|crutch(es)?|walking stick|cane", "#2f3a44", "floor")
def wheelchair(m, c):
    for x, o in ((13, ""), (-13, "other ")):
        wheel(m, f"{o}rear wheel" if o else "wheel", 29, 1.8, (x, 14.5, -3), "x", spokes=6)
        m.ring(f"{o}hand rim", 26, 0.8, (x + (1.8 if x > 0 else -1.8), 14.5, -3), STEEL, "chrome", [0, 0, 90], face=[1 if x > 0 else -1, 0, 0])
        wheel(m, "castors", 7, 2, (x * 0.8, 3.5, 13), "x")
        m.cord("frame", [[x * 0.8, 4, 13], [x * 0.8, 20, 10], [x * 0.8, 20, -10], [x * 0.8, 40, -12], [x * 0.8, 41, -17]], 1.4, STEEL, "chrome", face=[0, 0, 1])
        m.cyl("handles", 2.2, 6, (x * 0.8, 41, -18), BLACK, "rubber", "z", face=[0, 1, 0])
        m.box("armrests", (3, 1.8, 15), (x * 0.82, 30, -2), BLACK, "leather", round=0.7, face=[0, 1, 0])
        m.box("footrests", (8, 1, 6), (x * 0.36, 3, 21), DARK, "plastic", round=0.3, face=[0, 1, 0])
        m.cord("footrests", [[x * 0.5, 3, 20], [x * 0.7, 18, 11]], 1.1, STEEL, "chrome")
        m.box("brake", (1, 8, 1.4), (x * 0.95, 23, 8), RED, "plastic", [-24, 0, 0], round=0.4, face=[1, 0, 0])
    m.box("seat", (19, 2.2, 18), (0, 21, -1), c, "leather", round=0.9, face=[0, 1, 0])
    m.box("backrest", (19, 18, 1.8), (0, 33, -11.4), c, "leather", [-5, 0, 0], round=0.8, face=[0, 0, 1])
    m.joint("brake", turned=40, open=([12, 19, 7], [1, 0, 0], 35))


@thing("pram", r"(baby )?(pram|push ?chair|stroller|buggy)( wheel)?", "#3a4a5c", "floor")
def pram(m, c):
    for x in (-10, 10):
        for z in (-12, 13):
            wheel(m, "front wheel" if z > 0 else "wheels", 11 if z < 0 else 9, 2.4, (x, 5.5 if z < 0 else 4.5, z), "x")
        m.cord("frame", [[x, 5, 13], [x, 20, 2], [x, 40, -17]], 1.4, STEEL, "metal", face=[1, 0, 0])
        m.cord("frame", [[x, 5, -12], [x, 20, 2]], 1.4, STEEL, "metal")
    m.cord("handle", [[-10, 40, -17], [-6, 43, -19], [6, 43, -19], [10, 40, -17]], 2, BLACK, "rubber", face=[0, 1, 0])
    m.box("seat", (17, 4, 16), (0, 19, 3), c, "cloth", round=1.6, face=[0, 1, 0])
    m.box("seat", (17, 20, 4), (0, 28, -6), c, "cloth", [-24, 0, 0], round=1.6)
    m.ball("hood", (20, 15, 20), (0, 39, -8), shade(c, 1.25), "cloth", form="dome", face=[0, 1, 0])
    m.joint("hood", open=([0, 33, -12], [1, 0, 0], -50))
    m.cord("harness", [[-4, 32, -4], [-1, 24, 2], [0, 21, 5]], 0.9, BLACK, "cloth")
    m.cord("harness", [[4, 32, -4], [1, 24, 2], [0, 21, 5]], 0.9, BLACK, "cloth")
    m.box("buckle", (3, 3, 1.4), (0, 22, 4.4), RED, "plastic", round=0.5, face=[0, 0.4, 0.9])
    m.box("basket", (17, 6, 15), (0, 10, 0), DARK, "cloth", round=1)
    m.box("brake", (8, 1, 2.4), (0, 5, -15), RED, "plastic", round=0.4, face=[0, 1, 0])


@thing("child_seat", r"((child|baby|infant|toddler|booster|isofix|car)('s)? )+seats?( (harness|straps?|base|belt))?|car ?seat|booster|high ?chair|seat ?belt", "#3a4a5c", "table")
def child_seat(m, c):
    """On the back seat of a car."""
    m.box("car seat", (44, 9, 32), (0, 6, 3), "#8d949b", "cloth", round=3, face=[0, 1, 0])
    m.box("car seat", (44, 32, 8), (0, 24, -14), "#8d949b", "cloth", [-9, 0, 0], round=3)
    m.box("base", (21, 5, 23), (0, 13, 1), BLACK, "plastic", round=1.6, face=[0, 0, 1])
    m.box("seat", (24, 8, 20), (0, 18.4, 3), c, "cloth", round=3, face=[0, 1, 0])
    m.box("seat", (24, 29, 7), (0, 31, -7.6), c, "cloth", [-10, 0, 0], round=3)
    for x in (-1, 1):
        m.box("seat", (4, 13, 17), (11.6 * x, 24, 0), shade(c, 1.2), "cloth", round=1.8)
        m.box("headrest", (3.4, 9, 7), (9.4 * x, 40, -4.6), shade(c, 1.2), "cloth", round=1.5, face=[0, 0, 1])
        m.band("harness", [[4 * x, 37, -4], [4 * x, 30, -1.4], [2 * x, 24.4, 3.4]], 2.4, 0.4, BLACK, "cloth", face=[0, 0.3, 0.95])
    m.box("buckle", (4.4, 4.4, 1.6), (0, 23.4, 4.4), RED, "plastic", [-30, 0, 0], round=0.6, face=[0, 0.5, 0.86])
    m.band("harness", [[0, 22, 5.4], [0, 22.6, 8.6], [0, 21.6, 11]], 2.2, 0.4, BLACK, "cloth")
    m.band("seat belt", [[19, 40, -9], [14, 27, 0], [8, 16, 13], [-14, 15, 12], [-20, 11, 4]], 3, 0.3, "#59626a", "cloth", face=[0, 0, 1])
    m.box("belt buckle", (3.4, 5, 3), (-20, 12, 5), RED, "plastic", round=0.6, face=[0, 1, 0])
    m.joint("headrest", up=[0, 5, 0])


@thing("razor", r"(safety |electric |disposable |beard |hair )?(razor|shaver|trimmer|clippers?)( (blade|head))?|nail (clippers?|scissors)|electric toothbrush", "#3a4a5c", tool={"grip": [0, 11, 0], "thick": 2.2, "hold": "upright", "tilt": 30})
def razor(m, c):
    m.cord("handle", [[0, 4, 0], [0, 11, 0.6], [0, 19, 0]], 1.9, c, "rubber")
    m.box("head", (7, 2.2, 1.6), (0, 2.6, 0.6), STEEL, "chrome", [24, 0, 0], round=0.4, face=[0, 0, 1])
    m.row("blade", [[-3, 2.2, 1.5], [3, 2.2, 1.5]], (5.8, 0.3, 0.2), "#e4e7ea", "chrome", face=[0, 0, 1])


@thing("cosmetics", r"lip ?stick|mascara|foundation|eye ?(liner|shadow)|nail (polish|varnish)|moisturi[sz]er|sun ?(cream|screen)|(hand|face) cream|lotion|perfume|deodorant|shaving foam|hair (gel|dye)|toothpaste|ointment|antiseptic( cream)?|cream", "#c0506a", "table")
def cosmetics(m, c):
    m.cyl("tube", 8, 2, (0, 1.4, 0), WHITE, "plastic")
    m.cyl("cap", 6, 4, (0, 2, 0), WHITE, "plastic", face=[0, 1, 0])
    m.add("tube", "cylinder", c, "plastic", size=[8, 15, 6], at=[0, 11, 0], face=[0, 0, 1])
    m.box("tube", (9.6, 3, 0.8), (0, 19, 0), shade(c, 0.85), "plastic", round=0.2)
    m.text("tube", "CREAM", (6, 3), (0, 11.6, 3.04), c, WHITE)


# ---------------------------------------------------------------- animals

def four_legged(m, c, k, ears, tail, snout):
    m.add("body", "capsule", c, "foam", size=[14 * k, 33 * k, 14 * k], at=[3 * k, 20 * k, 0], turn=[0, 0, 90], face=[0, 0, 1])
    m.ball("chest", (13 * k, 15 * k, 13 * k), (-9 * k, 21 * k, 0), c, "foam", face=[-1, 0, 0])
    m.cord("neck", [[-10 * k, 23 * k, 0], [-15 * k, 30 * k, 0]], 9 * k, c, "foam", face=[0, 0, 1])
    m.ball("head", (13 * k, 12 * k, 12 * k), (-17 * k, 34 * k, 0), c, "foam", face=[0, 0, 1])
    m.add("muzzle", "capsule", shade(c, 1.2), "foam", size=[6.4 * k, snout * k, 6.4 * k], at=[(-23 - snout / 6) * k, 32 * k, 0], turn=[0, 0, 90], face=[-1, 0, 0])
    m.ball("nose", 2.4 * k, ((-23.4 - snout * 0.66) * k, 33 * k, 0), BLACK, "rubber", face=[-1, 0, 0])
    m.cord("mouth", [[(-23 - snout * 0.5) * k, 30 * k, 2 * k], [-21 * k, 29.4 * k, 3 * k]], 0.5 * k, "#5a3a34", "rubber", face=[0, 0, 1])
    for z in (-1, 1):
        m.ball("eyes", 1.8 * k, (-21.4 * k, 36.4 * k, 3.6 * z * k), BLACK, "plastic", face=[-1, 0, 0])
        if ears == "flop":
            m.ball("ears", (5 * k, 10 * k, 2 * k), (-14.6 * k, 33.6 * k, 6.4 * z * k), shade(c, 0.7), "foam", face=[0, 0, z], turn=[0, 0, 12])
        else:
            m.add("ears", "cone", c, "foam", size=[4.6 * k, 6.4 * k, 2.4 * k], at=[-15.6 * k, 41.6 * k, 3.8 * z * k], face=[0, 1, 0])
        for x, o in ((-8, "front"), (14, "back")):
            limb(m, f"{o} paw" if z > 0 else "other legs", [x * k, 17 * k, 4.4 * z * k], [x * k, 2.6 * k, 4.4 * z * k], 4.4 * k, c, "foam", face=[0, 0, 1])
            m.ball(f"{o} paw" if z > 0 else "other legs", (6.4 * k, 3.4 * k, 4.8 * k), ((x - 1.4) * k, 1.7 * k, 4.4 * z * k), shade(c, 1.15), "foam", face=[0, 0, 1])
    m.cord("tail", tail, 2.6 * k, c, "foam")


@thing("dog", r"((my|big|small|wet|smelly|old|shedding) )*(dogs?|pupp(y|ies)|pets?|horses?|ponies|pony|paws?|dog'?s (paws?|ears?|teeth|nails|claws|coat|fur))( (paw|nails?|claws?|fur|coat|ear|teeth))?", "#b5804a", "floor")
def dog(m, c):
    four_legged(m, c, 1.15, "flop", [[23, 25, 0], [29, 32, 0], [31, 38, 0]], 9)
    m.ring("collar", 13, 1.8, (-15.4, 30.4, 0), RED, "leather", [0, 0, 38], face=[0, 0, 1])
    m.cyl("tag", 2.6, 0.4, (-18.6, 25.6, 0), "#e6c13d", "brass", "x", face=[-1, 0, 0])
    m.ball("coat", (18, 7, 13), (4, 29, 0), shade(c, 1.1), "foam", face=[0, 1, 0])
    m.joint("tag", **{"with": "collar"})


@thing("cat", r"((my|old|long[- ]haired|shedding) )*(cats?|kittens?|rabbits?|bunny|guinea ?pigs?|hamsters?)( (paw|nails?|claws?|fur|coat|ear|teeth))?", "#8d8a86", "floor")
def cat(m, c):
    four_legged(m, c, 1.0, "up", [[19, 23, 0], [26, 25, 0], [28, 34, 0], [24, 41, 0]], 3)
    for z in (-1, 1):
        for i in range(3):
            m.cord("whiskers", [[-24, 32, 2 * z], [-25, 32 + 1.6 * (i - 1), 9 * z]], 0.16, WHITE, "plastic")


@thing("litter_box", r"(cat )?litter ?(box|tray)?|(dog|cat|pet) (bed|bowl|crate|flap)", "#4a90c0", "floor")
def litter_box(m, c):
    m.box("tray", (40, 9, 28), (0, 4.6, 0), c, "plastic", round=1.6, face=[0, 0, 1])
    m.box("litter", (36, 0.6, 24), (0, 9.1, 0), "#d9d4c8", "foam", face=[0, 1, 0])
    for x, z in ((-9, 3), (-6, 5), (7, -4)):
        m.ball("clumps", (4, 2.4, 3), (x, 9.8, z), "#8a7a62", "foam")
    m.box("scoop", (9, 0.8, 8), (10, 10.4, 6), WHITE, "plastic", [0, 20, 6], round=0.3)
    m.cyl("scoop", 1.6, 12, (20, 12, 2.6), WHITE, "plastic", [0, 20, 82])


@thing("fish_tank", r"((fresh ?water|gold|tropical|my|glass) )*(fish ?(tank|bowl)|aquarium)( (filter|water|glass|pump|heater|gravel))?|terrarium|vivarium|goldfish|(tropical |pet )?fish(?= tank)", "#cfe8f0", "table")
def fish_tank(m, c):
    m.box("tank", (50, 30, 24), (0, 16, 0), c, "clear", round=0.3, face=[0, 0, 1])
    m.box("water", (48.6, 23, 22.6), (0, 13.4, 0), "#7fc0da", "glass", face=[0, 1, 0])
    m.box("base", (52, 1.6, 26), (0, 0.8, 0), BLACK, "plastic", round=0.4)
    m.box("gravel", (48.4, 3, 22.4), (0, 3, 0), "#c9a878", "foam", face=[0, 1, 0])
    m.box("lid", (52, 2, 26), (0, 32, 0), BLACK, "plastic", round=0.6, face=[0, 1, 0])
    m.joint("lid", open=([0, 31.4, -13], [1, 0, 0], -70))
    m.box("filter", (6, 13, 5), (19, 20, -8), DARK, "plastic", round=0.6, face=[0, 0, 1])
    m.box("filter sponge", (4.4, 5, 0.8), (19, 17.6, -5.2), "#e8c33a", "foam", face=[0, 0, 1])
    m.joint("filter", out=[0, 17, 5])
    m.joint("filter sponge", **{"with": "filter"})
    m.cyl("heater", 2, 13, (-21, 17, -8), "#d9e4e8", "clear")
    for i, (x, y, z, k) in enumerate(((-6, 17, 2, "#f0802c"), (6, 11, 5, "#e6c13d"), (-13, 9, -2, "#f0802c"))):
        m.ball("fish", (6, 3.6, 2), (x, y, z), k, "plastic", face=[0, 0, 1])
        m.slab("fish", [[0, 0], [3.4, -2], [3.4, 2]], 0.4, (x + 2.4, y, z), k, "plastic", [90, 0, 0], round=0.1)
        m.ball("fish", 0.7, (x - 2, y + 0.5, z + 0.8), BLACK, "plastic")
    for x, h in ((-17, 14), (-14, 10), (12, 12), (15, 16)):
        m.cord("plants", [[x, 4, -5], [x + 1.4, 4 + h * 0.5, -5], [x - 0.6, 4 + h, -5]], 1.2, "#4f9a4a", "food", face=[0, 0, 1])
    for n in ("filter", "water", "fish", "gravel", "plants"):
        m.joint(n, behind="lid")
    m.joint("filter", behind="lid")


# ---------------------------------------------------------------- inside the body, for how it works

@thing("heart", r"(human )?heart(beat)?( (valve|attack))?|artery|arteries|blood (vessel|flow)s?|aorta", "#b5343a", "table")
def heart(m, c):
    m.ball("left ventricle", (19, 26, 17), (4, 17, 0), c, "skin", face=[0, 0, 1], turn=[0, 0, 18])
    m.ball("right ventricle", (16, 22, 16), (-6, 18, 2), shade(c, 0.85), "skin", face=[0, 0, 1], turn=[0, 0, 12])
    m.ball("right atrium", (12, 13, 12), (-10, 29, 0), shade(c, 1.15), "skin", face=[0, 0, 1])
    m.ball("left atrium", (12, 11, 12), (9, 30, -2), shade(c, 1.2), "skin", face=[0, 0, 1])
    m.cord("aorta", [[0, 27, 2], [-1, 38, 2], [5, 44, 0], [12, 41, -3], [13, 32, -7]], 6, "#d0453f", "skin", face=[0, 0, 1])
    for x in (0, 5, 9):
        m.cord("aorta", [[x, 42, 0], [x + 0.6, 49, 0]], 2.4, "#d0453f", "skin")
    m.cord("pulmonary artery", [[-4, 28, 6], [2, 35, 6], [10, 36, 3], [17, 35, 0]], 5, "#4a6fae", "skin", face=[0, 0, 1])
    m.cord("vena cava", [[-13, 46, -1], [-13, 34, -1]], 5, "#4a6fae", "skin", face=[0, 0, 1])
    m.cord("vena cava", [[-12, 24, -3], [-12, 6, -3]], 5, "#4a6fae", "skin")
    m.cord("coronary artery", [[-1, 27, 9], [2, 20, 10.4], [7, 12, 8]], 1.1, "#e6b04a", "skin", face=[0, 0, 1])


@thing("lungs", r"lungs?|breathing|windpipe|respiratory system|diaphragm", "#d98a8a", "table")
def lungs(m, c):
    m.cyl("windpipe", 5, 17, (0, 42, 0), "#e4d3c4", "skin", face=[0, 0, 1])
    m.row("windpipe", [[0, 34, 0], [0, 50, 0]], (0.8, 5.6, 5.6), "#cdb7a4", "skin", gap=1.9)
    for x, o in ((1, "left"), (-1, "right")):
        m.cord("airways", [[0, 34, 0], [5 * x, 30, 1], [9 * x, 24, 3]], 2.4, "#e4d3c4", "skin")
        m.ball(f"{o} lung", (17, 34, 15), (12 * x, 23, 0), c, "skin", face=[0, 0, 1], turn=[0, 0, 8 * x])
    m.ball("diaphragm", (44, 7, 24), (0, 6, 0), "#a8504a", "skin", form="dome", face=[0, 0, 1])
    m.joint("diaphragm", up=[0, 2.6, 0])


@thing("brain", r"(human )?brain|nervous system|neuron", "#d9a0a0", "table")
def brain(m, c):
    """From the side, its front to the left."""
    for z, of in ((6.6, "left half"), (-6.6, "right half")):
        m.ball(of, (36, 25, 15), (0, 25, z), c, "skin", face=[0, 0, 1] if z > 0 else [0, 0, -1])
    for i, (x, y, w) in enumerate(((-9, 31, 9), (2, 34, 9), (11, 29, 8), (-12, 24, 8), (-1, 27, 11), (8, 22, 9), (-6, 18, 10), (4, 17, 9))):
        def z(u, v):
            return 6.6 + 7.7 * math.sqrt(max(0.05, 1 - (u / 18) ** 2 - ((v - 25) / 12.6) ** 2))
        m.cord("folds", [[x + w * t, y + 1.9 * (-1) ** (k + i), z(x + w * t, y + 1.9 * (-1) ** (k + i))] for k, t in enumerate((-0.5, -0.25, 0, 0.25, 0.5))], 1.7, shade(c, 0.84), "skin", face=[0, 0, 1])
    m.joint("folds", **{"with": "left_half"})
    m.ball("cerebellum", (15, 10, 15), (12, 13.6, 0), shade(c, 0.78), "skin", face=[0, 0, 1])
    m.cord("brain stem", [[4, 17, 0], [5.4, 9, 0], [8, 1, 0]], 5.4, "#e4c4a8", "skin", face=[0, 0, 1])


@thing("eyeball", r"(human )?eye ?ball|retina|cornea|pupil|iris|contact lens(es)?( case)?", "#f6f4ee", "table")
def eyeball(m, c):
    m.ball("eyeball", 32, (0, 18, 0), c, "plastic", face=[0, 0, 1])
    m.ball("iris", (15, 15, 3), (0, 18, 14.8), "#4a8ab0", "plastic", face=[0, 0, 1])
    m.ball("pupil", (6, 6, 1), (0, 18, 16.2), BLACK, "plastic", face=[0, 0, 1])
    m.ball("lens", (17, 17, 6), (0, 18, 15.4), "#dff1f8", "glass", face=[0, 0, 1])
    m.cord("optic nerve", [[0, 18, -15], [2, 17, -22], [6, 14, -28]], 5, "#e6b890", "skin")
    for a in (200, 250, 300, 20, 60):
        x, y = math.cos(math.radians(a)), math.sin(math.radians(a))
        m.cord("blood vessels", [[15.4 * x, 18 + 15.4 * y, 4], [13.6 * x, 18 + 13.6 * y, 8.6]], 0.4, RED, "skin")
    m.joint("lens", out=[0, 0, 9])


@thing("bones", r"(broken )?bones?|joints?|skeleton|muscles?|ligament", "#efe6d2", "table")
def bones(m, c):
    """Two bones and their joint."""
    for y0, y1, of in ((4, 22, "lower bone"), (27, 46, "upper bone")):
        m.cyl(of, 5, y1 - y0, (0, (y0 + y1) / 2, 0), c, "plastic", face=[0, 0, 1])
        for y in (y0, y1):
            for x in (-3, 3):
                m.ball(of, (7, 6, 8), (x, y, 0), c, "plastic")
    m.ball("cartilage", (13, 3, 9), (0, 24.6, 0), "#8fc0d6", "skin", face=[0, 0, 1])
    for x in (-6, 6):
        m.cord("ligaments", [[x, 19, 1], [x * 1.25, 24.6, 1.4], [x, 30, 1]], 1.6, "#d9777a", "skin", face=[0, 0, 1])
    m.joint("upper bone", open=([0, 24.6, 0], [1, 0, 0], 60))
