"""Ready-made things added after the round of new questions of 26 December 2026 (see things.py): an orchid that was a green lump, fruit that was
a tomato, a screen protector that never reached its phone, a bin bag as large as the bin beside it.
"""
from __future__ import annotations

import math

from .things import DARK, STEEL, THINGS, shade, thing

GREEN = "#4f8a4b"


@thing("lined_bin", r"(kitchen |rubbish |waste )?bin with (a|its) bag", "#5d6b73", "floor")
def lined_bin(m, c):
    """Open at the top; its bag stands in it and is folded over the rim."""
    sack = "#dfe5e6" if sum(int(c[i:i + 2], 16) for i in (1, 3, 5)) < 330 else "#3a3f46"            # it must show against the bin
    m.add("body", "cup", c, "plastic", size=[25, 34, 25], at=[0, 17, 0], face=[0, 0, 1])
    m.ring("rim", 25.4, 1.1, (0, 34, 0), shade(c, 0.8), "plastic")
    m.add("bag", "cup", sack, "skin", size=[22.4, 33, 22.4], at=[0, 18.4, 0], face=[0, 1, 0], spot=[0, 36, 12])
    fold = [[round(13.1 * math.cos(a), 2), round(33.4 + 0.7 * math.sin(5 * a), 2), round(13.1 * math.sin(a), 2)] for a in (2 * math.pi * k / 40 for k in range(41))]
    m.band("bag", fold, 5.4, 0.5, sack)                            # its edge hangs over the rim, uneven as film is
    m.cord("bag", [[x * 0.97, y + 2.5, z * 0.97] for x, y, z in fold], 0.9, shade(sack, 1.08), "skin")
    for a in range(0, 360, 24):                                    # and creased all the way down
        x, z = math.cos(math.radians(a)), math.sin(math.radians(a))
        m.cord("bag", [[11.4 * x, 33, 11.4 * z], [11.5 * math.cos(math.radians(a + 5)), 20, 11.5 * math.sin(math.radians(a + 5))], [10.6 * x, 3, 10.6 * z]], 0.5, shade(sack, 0.9), "skin")
    for x, z, s, k in ((-4, 2, 11, "#d8cfb8"), (4.6, 3, 9, "#b98d55"), (1, -5, 10, "#a9bfae"), (-5, -5, 8, "#d9822b"), (6, -3, 7, "#e9ebec")):
        m.ball("rubbish", (s, s * 0.7, s), (x, 33.4, z), k, "paper")
    m.joint("rubbish", **{"with": "bag"})
    m.joint("bag", lift=44)                                        # up and over the rim, not through the side


@thing("covered_phone", r"(smart ?|mobile )?phone with (a|its) screen protector", "#30353c", "table")
def covered_phone(m, c):
    """Lying on its back, twice life size, with a sheet of glass on its screen."""
    m.box("body", (17, 1.5, 34), (0, 0.95, 0), c, "metal", round=0.7)
    m.box("screen", (16, 0.35, 32.6), (0, 1.8, 0), "#24506f", "screen", round=0.16, face=[0, 1, 0])
    m.box("speaker", (4, 0.08, 0.5), (0, 2.0, -15.4), "#0b0d10", "plastic")
    m.box("side button", (0.4, 0.6, 5), (8.6, 1.1, -1), STEEL, "metal", face=[1, 0, 0])
    m.box("protector", (15.6, 0.3, 32), (0, 2.25, 0), "#cfe6ee", "clear", round=0.14, face=[0, 1, 0], spot=[6.6, 2.4, 14.6])
    for x in (-7.7, 7.7):                                          # its edges catch the light: glass on glass is hard to see
        m.box("protector", (0.25, 0.34, 32), (x, 2.27, 0), "#eaf6fa", "glass")
    for z in (-15.9, 15.9):
        m.box("protector", (15.6, 0.34, 0.25), (0, 2.27, z), "#eaf6fa", "glass")


@thing("orchid", r"((the|my|white|pink|purple|potted|moth) )*(orchids?|phalaenopsis)( plant)?", "#c884b4", "table")
def orchid(m, c):
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    c = "#c884b4" if g > max(r, b) else c                          # "orchid, green": that is its leaves
    m.add("pot", "tube", "#d8dfe0", "clear", size=[17, 12, 17], at=[0, 6.2, 0], thick=0.6, face=[0, 0, 1])
    m.cyl("medium", 15.4, 9, (0, 5.4, 0), "#7a5638", "foam", face=[0, 1, 0], spot=[3.4, 10.2, 3.4])
    for i in range(9):                                             # bark, not soil
        a = 2.4 * i
        m.box("medium", (2.6, 1.1, 1.7), (2 * math.sqrt(i) * math.cos(a), 10.1, 2 * math.sqrt(i) * math.sin(a)), shade("#8a6242", 0.85 + 0.05 * (i % 5)), "wood", [8 * (i % 3), 50 * i, 10], round=0.3)
    for i, (a, r) in enumerate(((0.6, 6.4), (2.2, 6.8), (4.4, 6.2))):
        x, z = math.cos(a), math.sin(a)
        m.cord("roots", [[1.6 * x, 10.6, 1.6 * z], [4 * x, 12 + 0.4 * i, 4 * z], [r * x, 11.4, r * z], [(r + 1.6) * x, 8.6, (r + 1.6) * z]], 0.8, "#b9c7a4", "food", face=[0, 1, 0])
    for i, a in enumerate((10, 78, 175, 250)):                     # broad leaves from the foot
        x, z = math.cos(math.radians(a)), math.sin(math.radians(a))
        m.ball("leaves", (15, 0.9, 5.2), (6.6 * x, 13.6 + 0.6 * i, 6.6 * z), shade(GREEN, 0.92 + 0.07 * i), "food", turn=[0, -a, 13], face=[0, 1, 0])
    m.cord("stem", [[0, 11, 0], [-1, 22, 0.4], [0, 33, 0.8], [5, 40, 1], [12, 41, 1.2]], 0.8, "#6b8f4e", "food", face=[0, 0, 1])
    for x, y, s in ((1.6, 36.6, 1), (6, 39.4, 0.95), (10.6, 40, 0.8)):
        for k in range(5):
            a = math.radians(90 + 72 * k)
            m.ball("flowers", (4.2 * s, 3.2 * s, 0.7), (x + 2.2 * s * math.cos(a), y + 2.2 * s * math.sin(a), 2), c if k in (1, 4) else shade(c, 1.22), "skin", turn=[0, 0, math.degrees(a)], face=[0, 0, 1])
        m.ball("flowers", (1.5 * s, 1.7 * s, 1.5 * s), (x, y - 0.3, 2.8), "#8e2f6b", "skin")
    for n in ("roots", "leaves", "flowers"):
        m.joint(n, **{"with": "stem"})


@thing("fruit", r"((the|mixed|fresh|frozen|chopped|sliced|cut|soft|ripe) )*fruits?( (pieces|chunks|mix))?", "#c92f3a", "kitchen")
def fruit(m, c):
    """Strawberries, slices of banana, blueberries: a handful."""
    for x, z, a in ((-3.4, 1.6, 20), (0.6, 3.2, -30), (3.4, -1.8, 60)):
        m.add("fruit", "cone", c, "food", size=[3.6, 4.2, 3.6], at=[x, 1.8, z], turn=[90, a, 0], face=[0, 1, 0])
        m.ball("fruit", (3.6, 3.6, 2), (x - 2 * math.sin(math.radians(a)), 1.8, z - 2 * math.cos(math.radians(a))), c, "food")
        m.ball("leaves", (2.6, 2.6, 0.7), (x - 2.9 * math.sin(math.radians(a)), 2, z - 2.9 * math.cos(math.radians(a))), GREEN, "food", turn=[0, a, 0])
    for x, z, t in ((-1.4, -3.2, 0), (3, 2.6, 14), (-5.4, -1.6, -12), (0.4, -0.4, 8)):
        m.cyl("fruit", 3.8, 1.1, (x, 0.8 + abs(t) * 0.05, z), "#ecd9a0", "food", [t, 0, t], face=[0, 1, 0])
        m.cyl("fruit", 1.5, 1.16, (x, 0.82 + abs(t) * 0.05, z), "#d9bf78", "food", [t, 0, t])
    for x, z in ((5.8, 1), (1.6, -5), (-3.4, 4.8), (5.4, -4), (-6.2, 1.6)):
        m.ball("fruit", 1.9, (x, 0.95, z), "#41508a", "food")
    m.joint("leaves", **{"with": "fruit"})


@thing("ice_cubes", r"(crushed )?ice( cubes?)?(?! ?(cream|skat|maker|machine|pack|tray|scraper|box|bucket|lolly|hockey|axe|water))", "#dcebf3", "kitchen")
def ice_cubes(m, c):
    for x, y, z, a in ((-2.6, 1.3, 1.4, 12), (0.8, 1.3, 2.8, 40), (3.4, 1.3, -0.4, -20), (-0.6, 1.3, -2, 65), (0.6, 3.5, 0.6, 28)):
        m.box("ice", (2.7, 2.6, 2.7), (x, y, z), c, "glass", [6 if y > 2 else 0, a, 0], round=0.5, face=[0, 1, 0])


@thing("glass_jar", r"((glass|mason|kilner|canning|storage|preserving|clean|empty) )+jars?", "#dcebf0", "kitchen")
def glass_jar(m, c):
    """Clear, so that what goes in is seen; with a lid that screws on."""
    m.add("jar", "cup", "#dcebf0", "clear", size=[13, 16, 13], at=[0, 8, 0], face=[0, 1, 0], spot=[0, 15.4, 5])
    m.ring("rim", 12.6, 0.8, (0, 16, 0), "#eef6f8", "glass")
    m.cyl("lid", 13.6, 2.4, (0, 17.4, 0), "#b9c0c6", "metal", round=0.4, face=[0, 1, 0])
    m.joint("lid", out=[0, 6, 0])                                  # no hinge: it comes off


@thing("pot_lid", r"((glass|metal|steel|silicone) )*(pot|pan|saucepan|casserole|bowl) lid", "#b9c0c6", "kitchen")
def pot_lid(m, c):
    """Lies on a bowl or a pan, with a knob to lift it by."""
    m.add("lid", "dome", c, "metal", size=[27, 3, 27], at=[0, 1.9, 0], face=[0, 1, 0])
    m.cyl("lid", 27.6, 0.7, (0, 0.4, 0), c, "metal")
    m.cyl("knob", 1.6, 1.8, (0, 4, 0), DARK, "plastic")
    m.ball("knob", (3.8, 2, 3.8), (0, 5.4, 0), DARK, "plastic", face=[0, 1, 0])
    m.joint("knob", **{"with": "lid"})


@thing("pencil_lead", r"((new|spare|refill|graphite|mechanical) )*pencil leads?|(graphite|refill) leads?", "#2b2f35", "table")
def pencil_lead(m, c):
    """Thin leads in the clear tube they come in, open at the top."""
    m.add("tube", "cup", "#cfe0e8", "clear", size=[2.4, 9, 2.4], at=[0, 4.5, 0], face=[0, 1, 0])
    for i in range(6):
        a = math.radians(60 * i)
        m.cyl("leads", 0.32, 9.6, (0.62 * math.cos(a), 5.1, 0.62 * math.sin(a)), c, "metal", [3 * math.sin(a), 0, -3 * math.cos(a)], face=[0, 1, 0])
    m.joint("leads", **{"with": "tube"})


@thing("noodle_block", r"(block|brick|cake|nest) of (instant |dried )?noodles", "#e8c66f", "kitchen")
def noodle_block(m, c):
    """Instant noodles as they come out of the packet."""
    for k in range(4):
        for i in range(6):
            pts = [[-6 + 12 * j / 10, 0.7 + 0.95 * k + 0.28 * math.sin(1.9 * j + i), -5 + 2 * i + 0.75 * math.sin(2.4 * j + 1.6 * k)] for j in range(11)]
            m.cord("noodles", pts if k % 2 else [[z, y, x] for x, y, z in pts], 0.78, shade(c, 0.92 + 0.05 * ((i + k) % 4)), "food", face=[0, 1, 0])


@thing("humidifier", r"((cool|warm|ultrasonic|room|air|essential oil|aroma|mist) )*(humidifier|oil diffuser|aroma diffuser)", "#eef1f1", "table")
def humidifier(m, c):
    """A base with a dial, and a clear tank of water that stands on it."""
    m.cyl("base", (22, 18), 9, (0, 4.6, 0), c, "plastic", taper=0.94, face=[0, 0, 1])
    m.cyl("base", (20, 16), 0.5, (0, 9.2, 0), DARK, "plastic", face=[0, 1, 0])
    m.cyl("dial", 4, 1.4, (0, 4.8, 9.2), STEEL, "chrome", "z", face=[0, 0, 1])
    m.add("water tank", "cup", "#a9d3e2", "clear", size=[20, 21, 16], at=[0, 20.2, 0], face=[0, 1, 0], spot=[6, 30, 4])
    m.cyl("nozzle", 3, 24, (0, 21, 0), shade(c, 0.9), "plastic")    # the mist comes up through the tank, which is filled from above
    m.cyl("nozzle", 5, 3, (0, 34, 0), shade(c, 0.86), "plastic", taper=0.7, face=[0, 1, 0])


@thing("lace_shoe", r"(shoe|trainer) with (its|new) laces", "#e9ecec", "table")
def lace_shoe(m, c):
    """A trainer whose laces cross from the toe up, and are tied in a bow at the end."""
    THINGS["shoe"]["make"](m, c)
    m.parts[:] = [p for p in m.parts if p["of"] != "laces"]
    hole = [(0.4 + 2.5 * i, 11.6 - 1.15 * i) for i in range(4)]    # from the ankle to the toe
    lace = "#e4574c"                                               # in a colour that shows on any shoe
    m.cord("first lace", [[hole[3][0], hole[3][1], -2.5], [hole[3][0] + 0.4, hole[3][1] + 0.8, 0], [hole[3][0], hole[3][1], 2.5], [10, 6.4, 7], [9, 0.5, 10], [2, 0.4, 12]], 0.62, lace, "cloth", spot=[8.2, 9, 0])
    m.cord("laces", [[hole[3][0], hole[3][1], -2.5], [hole[3][0] + 0.4, hole[3][1] + 0.8, 0], [hole[3][0], hole[3][1], 2.5]], 0.62, lace, "cloth", spot=[4, 11.4, 0])
    for (x, y), (u, v) in zip(hole[1:], hole, strict=False):
        for s in (-1, 1):
            m.cord("laces", [[x, y, 2.5 * s], [(x + u) / 2 + 0.3, (y + v) / 2 + 0.8, 0], [u, v, -2.5 * s]], 0.62, lace, "cloth")
    for s in (-1, 1):
        m.cord("laces", [[0.4, 11.6, 2.5 * s], [0.6, 10.6, 5 * s], [2, 7, 6.8 * s], [3, 3.4, 7.6 * s]], 0.62, lace, "cloth")
        m.cord("bow", [[0.4, 12.6, 0.3 * s], [-1.6, 14.8, 3.6 * s], [0.6, 14.4, 5.6 * s], [2.2, 12.4, 2.4 * s], [0.6, 12.5, 0.2 * s]], 0.7, lace, "cloth", face=[0, 1, 0], spot=[0.4, 13, 0])
    m.ball("bow", (1.5, 1.3, 1.5), (0.5, 12.6, 0), lace, "cloth")


@thing("stick", r"((wooden|long|thin|old) )*(broom|mop)[ -]?(handle|stick|pole)", "#c69c6d",
       tool={"grip": [0, 26, 0], "thick": 2, "hold": "power", "tilt": 20})
def stick(m, c):
    m.cyl("stick", 2, 44, (0, 22, 0), c, "wood", face=[0, 0, 1])
    m.ball("stick", (2, 1.6, 2), (0, 44, 0), c, "wood")

