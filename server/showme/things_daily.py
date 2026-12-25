"""More ready-made things: what is in every home and was missing (see things.py). Each was added because an everyday question drew something
else for it: a tea bag that looked like a honey dipper, an onion made of a ball and a box, soap as a candle, a duvet as a thin strip.
"""
from __future__ import annotations

import math
import random

from .moves import around
from .things import STEEL, WHITE, shade, thing

LINEN = "#eef0ee"

# ---------------------------------------------------------------- washing, polishing, small things


@thing("soap_bar", r"((bar|piece|block|cake) of )?(hand |bath |saddle |marseille |castile )?soap( bar)?", "#e8d9b5", tool={"grip": [0, 2.6, 0], "thick": 5, "hold": "flat", "stands": True})
def soap_bar(m, c):
    m.box("soap", (9.4, 3.2, 5.8), (0, 1.6, 0), c, "skin", round=1.5, face=[0, 1, 0])
    m.box("soap", (6, 0.3, 2.6), (0, 3.1, 0), shade(c, 0.9), "skin", round=0.14)


@thing("tea_bag", r"((used|green|black|herbal|fresh|new|camomile|chamomile|mint) )*tea ?bags?", "#b98d55", "kitchen")
def tea_bag(m, c):
    m.box("bag", (5.4, 1.1, 6.4), (0, 0.7, 0), "#ece3cf", "cloth", round=0.5, face=[0, 1, 0])
    m.box("tea", (4.2, 0.9, 4.6), (0, 0.95, 0.4), c, "foam", round=0.4, face=[0, 1, 0])
    m.cord("string", [[0, 1, -3.1], [0.8, 0.5, -6], [3.4, 0.3, -8.4], [6.4, 0.3, -7.6], [8, 0.3, -5.6]], 0.22, "#f7f5ee", "cloth", face=[0, 1, 0])
    m.box("tag", (3, 0.2, 3), (8.6, 0.2, -4.2), "#4f8a5b", "paper", [0, 18, 0], face=[0, 1, 0])


@thing("shoe_polish", r"(shoe|boot|leather|furniture|metal|brass|silver|chrome) (polish|wax|cream|balm|conditioner)|(tin|can|jar) of (polish|wax)|polish|bees ?wax|leather conditioner", "#3a2620", "table")
def shoe_polish(m, c):
    m.add("tin", "cup", STEEL, "chrome", size=[9, 2.6, 9], at=[0, 1.3, 0])
    m.cyl("polish", 8.3, 1.7, (0, 1.2, 0), c, "skin", face=[0, 1, 0])
    m.cyl("lid", 9.4, 1.1, (11, 0.7, 2), c, "paint", face=[0, 1, 0])
    m.cyl("lid", 6.4, 0.2, (11, 1.3, 2), "#d8b25a", "paper")


@thing("wipe_pad", r"((alcohol|antiseptic|cotton|make-?up( remover)?|cleansing|disinfect\w*|sterile|gauze|wet|baby|lens|screen|cleaning) )+(pads?|wipes?|rounds?|squares?)|cotton wool( ball)?|wet ?wipes?", "#f4f6f5",
       tool={"grip": [0, 1.2, 0], "thick": 4, "hold": "flat", "stands": True})
def wipe_pad(m, c):
    m.box("pad", (7.4, 0.8, 7.4), (0, 0.5, 0), c, "cloth", round=0.35, face=[0, 1, 0])
    m.box("pad", (6.8, 0.8, 6.8), (0.3, 1, 0.2), shade(c, 0.96), "cloth", [0, 6, 0], round=0.35)


@thing("spirit_level", r"((spirit|bubble|laser|torpedo|builder'?s) )?level", "#f0c23b", tool={"grip": [0, 5, 0], "thick": 4, "hold": "flat", "stands": True})
def spirit_level(m, c):
    m.box("body", (30, 5, 2.4), (0, 2.5, 0), c, "metal", round=0.3, face=[0, 0, 1])
    for x in (-14.7, 14.7):
        m.box("ends", (1, 5.2, 2.6), (x, 2.5, 0), "#2b2f35", "rubber", round=0.3)
    m.box("window", (6.4, 2.2, 2.7), (0, 3.7, 0), "#d9f26b", "paint", round=0.2, face=[0, 1, 0])
    m.ball("bubble", (2, 1, 0.8), (0, 4, 1.2), "#f6ffd9", "plastic", face=[0, 0, 1])
    for x in (-1.5, 1.5):
        m.box("window", (0.25, 2.3, 2.8), (x, 3.7, 0), "#23282c", "paint")
    for x in (-10, 10):
        m.cyl("end vials", 2.6, 2.6, (x, 2.5, 0), "#d9f26b", "paint", "z", face=[0, 0, 1])


@thing("glasses_case", r"((protective|hard|soft|storage) )*(((sun)?glasses|spectacles?|specs) (case|pouch)|protective (case|pouch|sleeve))", "#4a3b32", "table")
def glasses_case(m, c):
    m.box("case", (17, 4.4, 7.4), (0, 2.2, 0), c, "leather", round=2.1, face=[0, 1, 0])
    m.box("lid", (17, 2.2, 7.4), (0, 5, 0), shade(c, 1.12), "leather", round=1.05, face=[0, 1, 0])
    m.box("clasp", (2.2, 2.2, 0.5), (0, 4.2, 3.8), "#c99a45", "brass", round=0.2, face=[0, 0, 1])
    m.joint("lid", open=([0, 4, -3.7], [1, 0, 0], -100))


@thing("gift_tag", r"((gift|name|price|luggage|present|paper|old) )*(gift|name|price|luggage|swing) (tag|label)", "#e8c37a", "table")
def gift_tag(m, c):
    m.slab("tag", [(-4, -2.4), (3, -2.4), (4.6, 0), (3, 2.4), (-4, 2.4)], 0.3, (0, 0.2, 0), c, "paper", round=0.08, face=[0, 1, 0])
    m.ring("hole", 0.9, 0.3, (3.2, 0.4, 0), STEEL, "chrome")
    m.cord("string", [[3.2, 0.5, 0], [6, 0.5, 1], [8, 0.3, -0.6], [6, 0.3, -1.6], [3.2, 0.5, 0]], 0.2, "#b5342c", "cloth")


@thing("whetstone", r"(whet|sharpening |water |oil |honing |grind ?)stones?( block)?", "#8d959b", "table")
def whetstone(m, c):
    m.box("base", (24, 1.6, 9.6), (0, 0.8, 0), "#a9764a", "wood", round=0.4, face=[0, 0, 1])
    m.box("coarse side", (20, 1.5, 7), (0, 2.3, 0), shade(c, 0.72), "paint", round=0.15, face=[0, 0, 1])
    m.box("stone", (20, 1.5, 7), (0, 3.8, 0), c, "paint", round=0.15, face=[0, 1, 0])


# ---------------------------------------------------------------- bedding

def quilted(m, of, w, d, y, thick, c, finish="cloth", n=(3, 4)):
    """A filled cloth: soft pads side by side."""
    for i in range(n[0]):
        for j in range(n[1]):
            a, b = w / n[0], d / n[1]
            m.box(of, (a + 0.6, thick, b + 0.6), ((i + 0.5) * a - w / 2, y, (j + 0.5) * b - d / 2), c, finish, round=thick * 0.48, face=[0, 1, 0])


@thing("duvet", r"((the|bare|old|new|clean|warm|winter|summer|double|single|king|feather|down) )*(duvets?( insert)?|quilts?|comforters?|doonas?|eiderdown)", LINEN, "floor")
def duvet(m, c):
    quilted(m, "duvet", 40, 46, 2.4, 4.6, c)
    for x in (-1, 1):
        m.ball("corner" if x > 0 else "other corners", (4.6, 3.6, 4.6), (19 * x, 2.2, 22), shade(c, 0.95), "cloth", face=[0, 1, 0])


@thing("duvet_cover", r"((the|old|new|dirty|clean|fresh|used|double|single) )*(duvet|quilt|comforter|doona) covers?", "#7fa3b8", "floor")
def duvet_cover(m, c):
    """Laid flat, its open end with the buttons towards the viewer."""
    m.box("cloth", (44, 1.7, 44), (0, 0.9, -3), c, "cloth", round=0.8, face=[0, 1, 0])
    for i in range(5):
        m.box("cloth", (2.4, 0.16, 43), (-17.6 + 8.8 * i, 1.78, -3), shade(c, 1.25), "cloth", round=0.05)
    m.box("opening", (43, 0.7, 6), (0, 0.5, 21.4), shade(c, 0.6), "cloth", round=0.3, face=[0, 1, 0])
    m.box("fasteners", (44, 0.7, 7), (0, 1.35, 21), shade(c, 0.95), "cloth", round=0.3, face=[0, 1, 0])
    for i in range(5):
        m.cyl("fasteners", 1.7, 0.5, (-14 + 7 * i, 1.9, 21.6), WHITE, "plastic", face=[0, 1, 0])
    for x in (-1, 1):
        m.ball("corner" if x > 0 else "other corner", (4, 2.2, 4), (20 * x, 1.1, -23), shade(c, 0.92), "cloth", face=[0, 1, 0])
    for part in ("opening", "fasteners", "corner", "other corner"):
        m.joint(part, **{"with": "cloth"})
    m.joint("fasteners", open=([0, 1.6, 17.6], [1, 0, 0], -120), flat=False)


@thing("pillow", r"((the|bare|old|new|clean|throw|sofa|seat|bed|feather|memory foam) )*(pillows?|cushions?|bolsters?)", LINEN, "floor")
def pillow(m, c):
    m.box("pillow", (32, 8, 21), (0, 4.4, 0), c, "cloth", round=4, face=[0, 1, 0])
    m.ball("pillow", (27, 11, 17), (0, 4.8, 0), c, "cloth")
    for x in (-1, 1):
        for z in (-1, 1):
            m.ball("corner" if x > 0 and z > 0 else "corners", (5, 3.6, 5), (14.6 * x, 4.2, 9 * z), c, "cloth")


@thing("pillowcase", r"((the|old|new|dirty|clean|fresh) )*(pillow ?(case|slip|cover)s?|cushion covers?)", "#8fb0a2", "floor")
def pillowcase(m, c):
    m.box("pillowcase", (34, 1.6, 22), (0, 0.9, 0), c, "cloth", round=0.7, face=[0, 1, 0])
    m.box("opening", (1.4, 0.8, 18), (17, 1.1, 0), shade(c, 0.5), "cloth", round=0.3, face=[1, 0, 0])
    m.box("hem", (0.5, 0.2, 21), (13.6, 1.74, 0), shade(c, 1.3), "cloth")


# ---------------------------------------------------------------- fruit and vegetables that are peeled and cut up

# colour of the skin, of the flesh, of the stone; how wide, high and deep; what the skin comes off as
PRODUCE = {"onion": ("#c98b4e", "#f3eedd", None, (8.4, 8, 8.4)), "mango": ("#d9812f", "#f2b13a", "#d9c08a", (9, 11.6, 8)), "avocado": ("#3f5a34", "#d3da8c", "#7a4a2b", (7.4, 10.6, 7.4)),
           "potato": ("#b98d5a", "#ecd99b", None, (11, 7, 7.6)), "orange": ("#e58a2b", "#f3a63f", None, (8.4, 8.2, 8.4)), "lemon": ("#e9cf3f", "#f5eaa0", None, (9.4, 6.8, 6.8)), "apple": ("#b9372e", "#f2e9c8", "#5b3a22", (8.4, 7.8, 8.4)),
           "ginger_root": ("#c8a06a", "#e8cf8e", None, (12, 4.6, 5))}


def produce(key, names):
    skin, flesh, stone, (w, h, d) = PRODUCE[key]

    @thing(key, rf"((the|ripe|red|white|brown|yellow|sweet|large|small|whole|peeled|fresh|half|halved) )*({names})(?! (oil|juice|squeezer|peeler|press|tree|pie|soup))", skin, "kitchen")
    def make(m, c):
        c, y = skin if c and sum(int(c[i:i + 2], 16) for i in (1, 3, 5)) > 640 else c, h / 2 + 0.1             # "onion, white": the skin it comes in
        m.ball("flesh", (w - 0.5, h - 0.5, d - 0.5), (0, y, 0), flesh, "food", face=[0, 1, 0])
        if stone:
            m.ball("stone", (w * 0.42, h * 0.46, d * 0.42), (0, y, 0), stone, "wood")
        for s in (-1, 1):                                          # two shells, that come off as one peel
            m.add("skin", "dome", c, "food", size=[h, w / 2, d], at=[s * w / 4, y, 0], turn=[0, 0, -90 * s], face=[0, 0.3, 1])
        if key == "onion":
            m.add("stem", "cone", shade(c, 0.9), "paper", size=[2.6, 3, 2.6], at=[0, h + 1, 0], face=[0, 1, 0])
            for i in range(6):
                m.cord("root", [[0.5 * math.cos(i), 0.5, 0.5 * math.sin(i)], [1.6 * math.cos(i), 0.15, 1.6 * math.sin(i)]], 0.18, "#e4d9b8", "cloth")
        elif key in ("mango", "apple"):
            m.cord("stem", [[0, h - 0.2, 0], [0.3, h + 1, 0.1], [0.8, h + 1.9, 0]], 0.5, "#6b4a2b", "wood", face=[0, 1, 0])
        elif key == "avocado":
            m.ball("stem", (1.2, 0.8, 1.2), (0, h + 0.1, 0), "#6b4a2b", "wood", face=[0, 1, 0])
        elif key == "potato":
            for x, z in ((-3, 2.6), (2.2, 3.2), (3.6, -1)):
                m.ball("eyes", 0.7, (x, y + 1.4, z), shade(c, 0.6), "wood")
    return make


for _key, _names in (("onion", "onions?|shallots?|(onion|garlic) bulb"), ("mango", "mango(es)?"), ("avocado", "avocados?"), ("potato", "(sweet )?potato(es)?|yam|beetroots?|turnips?|celeriac|swede"),
                     ("orange", "oranges?|grapefruits?|tangerines?|clementines?|mandarins?|satsumas?|pomelo"), ("lemon", "lemons?|limes?"), ("apple", "apples?|pears?|peach(es)?|nectarines?|plums?|quinces?"), ("ginger_root", "ginger( root)?|turmeric( root)?")):
    produce(_key, _names)


def peel(parts: list[dict]) -> list[dict]:
    """The skin of some food, in curls beside it."""
    (_, y0, z0), (x1, _, z1) = around(parts)
    c = next(p["color"] for p in parts if p["of"] == "skin")
    return [{"id": f"peel_{i + 1}", "of": "peel", "form": "ribbon", "color": c if i % 2 else shade(c, 1.12), "finish": "food", "width": 1.7, "thick": 0.16, "face": [0, 1, 0],
             "path": [[round(x1 + 3.4 + 2.6 * (i % 2) + 2.1 * math.cos(a + i), 2), round(y0 + 0.5 + 0.35 * abs(math.sin(2 * a)), 2), round((z0 + z1) / 2 - 3 + 2.7 * i + 1.5 * math.sin(a + i), 2)] for a in (0, 0.8, 1.6, 2.4, 3.2)]} for i in range(4)]


def chopped(parts: list[dict], how: str, n: int, skin: str | None = None) -> list[dict]:
    """What a knife leaves of some food: "halves", "slices" or "dice", where it lay."""
    (x0, y0, z0), (x1, y1, z1) = around(parts)
    flesh = next((p for p in parts if p["of"] in ("flesh", "pieces")), parts[0])
    c, rind = flesh["color"], skin or shade(flesh["color"], 0.9)
    w, h, d, x, z = x1 - x0, y1 - y0, z1 - z0, (x0 + x1) / 2, (z0 + z1) / 2
    out = []

    def add(form, size, at, color=c, turn=None, **k):
        out.append({"id": f"cut_{n + 1}_{len(out) + 1}", "of": "pieces", "form": form, "size": [round(v, 2) for v in size], "at": [round(v, 2) for v in at], "color": color, "finish": "food", **({"turn": turn} if turn else {}), **k})
    if how == "halves":
        r = max(w, d)
        for s in (-1, 1):
            add("dome", (d, w / 2, h), (x + s * r * 0.56, y0 + w / 4, z), rind, [180, 0, 0], face=[0, 1, 0])
            add("cylinder", (d * 0.97, 0.25, h * 0.97), (x + s * r * 0.56, y0 + w / 2 + 0.05, z), face=[0, 1, 0])
            for k in (0.66, 0.36):
                add("ring", (d * k, 0.16, h * k), (x + s * r * 0.56, y0 + w / 2 + 0.2, z), shade(c, 0.88))
    elif how == "slices":
        for i in range(7):
            k = math.sin(math.pi * (i + 1) / 8) ** 0.5
            add("cylinder", (h * k * 0.98, 0.7, d * k * 0.98), (x + (i - 3) * max(1.35, w / 7), y0 + h * k * 0.42, z), rind, [0, 0, 68], face=[0, 1, 0])
            add("cylinder", (h * k * 0.9, 0.74, d * k * 0.9), (x + (i - 3) * max(1.35, w / 7), y0 + h * k * 0.42, z), c, [0, 0, 68])
    else:
        rnd, s = random.Random(3), max(1.1, 0.17 * (w * h * d) ** (1 / 3))
        for i in range(34):
            r = 0.6 * max(min(w, 1.6 * d), min(d, 1.6 * w)) * math.sqrt((i + 0.5) / 34)
            add("box", (s, s, s), (x + r * math.cos(2.4 * i), y0 + s * (0.5 + (0.95 if i < 11 else 0) + (0.9 if i < 3 else 0)), z + r * math.sin(2.4 * i)), shade(c, 0.94 + 0.1 * rnd.random()), [0, rnd.randrange(0, 90), rnd.randrange(-8, 8)], round=0.12, face=[0, 1, 0])
    return out


FOOD = {*PRODUCE, "tea_bag"}


# ---------------------------------------------------------------- a present

W, D, H = 22, 15, 9                                                # the box; the paper round it is folded in from four sides
_FLAT = {"left_paper": [-15.5, 0.15, 0], "left_paper_2": [-25.75, 0.15, 0], "right_paper": [15.5, 0.15, 0], "right_paper_2": [25.75, 0.15, 0], "front_paper": [0, 0.15, 13], "back_paper": [0, 0.15, -13]}


@thing("gift_wrap", r"box and paper", "#4a90c0", "table")
def gift_wrap(m, c):
    """A box on a sheet of paper that is folded round it (``giftwrap``)."""
    m.box("paper", (W, 0.25, D), (0, 0.15, 0), c, "paper", face=[0, 1, 0])
    for name, at in _FLAT.items():
        side = name.split("_")[0]
        m.box(f"{side} paper", (11.5 if name.endswith("2") else 9, 0.25, D + 22) if side in ("left", "right") else (W, 0.25, 11), at, c, "paper", face=[0, 1, 0])
    m.box("box", (W - 0.4, H - 0.6, D - 0.4), (0, H / 2 + 0.2, 0), "#e9ddc8", "paper", round=0.2, face=[0, 1, 0])
    m.box("box", (W, 2.4, D), (0, H - 1.1, 0), "#f4ecdc", "paper", round=0.2, face=[0, 1, 0])


def giftwrap(parts: list[dict], fold: list[str], ribbon: str) -> list[dict]:
    """The pieces of paper that are folded over the box next, and what closing the ends does to the others; or the ribbon."""
    have, out, up = {p["id"]: p for p in parts}, [], H + 0.45
    for side in fold:
        s = -1 if side in ("left", "back") else 1
        if side in ("left", "right"):
            out += [{"id": f"{side}_paper", "at": [s * (W / 2 + 0.25), H / 2 + 0.3, 0], "turn": [0, 0, 90 * s]}, {"id": f"{side}_paper_2", "at": [s * 5.6, up + 0.1 * s, 0], "turn": [0, 0, 180 * s]}]
        elif side in ("front", "back"):
            out.append({"id": f"{side}_paper", "at": [0, H / 2 + 0.3, s * (D / 2 + 0.3)], "turn": [-90 * s, 0, 0], "size": [W + 0.5, 0.25, H + 0.4]})
            other = "back" if side == "front" else "front"
            closed = abs(have.get(f"{other}_paper", {}).get("at", [0, 0, 99])[2]) < D / 2 + 2 or other in fold
            for q in ("left_paper", "left_paper_2", "right_paper", "right_paper_2"):      # their overhang is tucked in at this end
                if q in have and q.startswith(("left", "right")):
                    now = next((x for x in reversed(out) if x["id"] == q), {})
                    if not now:
                        out.append(now := {"id": q, "at": list(have[q]["at"])})
                    now["size"], now["at"] = [have[q]["size"][0], 0.25, D + (0.4 if closed else 11)], [*now["at"][:2], 0 if closed else -5.5 * s]
        elif side == "ribbon":
            def bit(form, size, at, **k):
                out.append({"id": f"ribbon_{len(out) + 1}", "of": "ribbon", "form": form, "size": size, "at": at, "color": ribbon, "finish": "cloth", "face": [0, 1, 0], **k})  # noqa: B023
            bit("box", [1.8, 0.2, D + 1.2], [0, up + 0.35, 0])
            bit("box", [W + 1.2, 0.2, 1.8], [0, up + 0.35, 0])
            for k in (-1, 1):
                bit("box", [1.8, H + 0.6, 0.2], [0, H / 2 + 0.4, k * (D / 2 + 0.55)])
                bit("box", [0.2, H + 0.6, 1.8], [k * (W / 2 + 0.55), H / 2 + 0.4, 0])
                bit("ring", [5.6, 1.1, 3.4], [2.9 * k, up + 1.5, 0], turn=[0, 0, 24 * k])
                bit("box", [5, 0.2, 1.5], [2.6 * k, up + 0.6, 2.6], turn=[0, -48 * k, 0])
            bit("ball", [2, 1.7, 2], [0, up + 1.2, 0])
    return out
