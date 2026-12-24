"""More ready-made things: what is cooked, and the kitchen tools it is made with (see things.py).

What the library has and can cut, crack or pour (a tomato, bread, an egg, a bottle) stays with the library.
"""
from __future__ import annotations

import math

from .things import BLACK, DARK, RED, STEEL, THINGS, WHITE, WOOD, arc, shade, thing

GREEN, CRUST, MEAT = "#5f9a3c", "#d9a45c", "#a8443a"
before = set(THINGS)


def scatter(n, r, y=0.0):
    """Places spread evenly over a round."""
    return [(r * math.sqrt((i + 0.5) / n) * math.cos(2.4 * i), y, r * math.sqrt((i + 0.5) / n) * math.sin(2.4 * i)) for i in range(n)]


@thing("dough", r"((bread|pizza|cookie|pastry|pie|pasta|fresh|risen|sticky|sourdough|chapati|roti) )*(dough|pastry|batter ball|sourdough( starter)?|chapatis?|roti|naan|flatbread)( ball)?", "#ecd9b0", "kitchen")
def dough(m, c):
    m.ball("dough", (24, 12, 22), (0, 5.4, 0), c, "skin", face=[0, 1, 0])
    m.ball("flour", (34, 0.5, 30), (0, 0.2, 0), "#f7f3ea", "foam", face=[0, 1, 0])


@thing("pizza", r"(pizza|margherita|calzone|quiche)( (slice|base))?", CRUST, "kitchen")
def pizza(m, c):
    m.cyl("base", 32, 1.4, (0, 0.8, 0), c, "food", face=[0, 1, 0])
    m.ring("crust", 33, 2.6, (0, 1.4, 0), shade(c, 0.9), "food", spot=[0, 2.6, 15])
    m.cyl("sauce", 28, 0.4, (0, 1.6, 0), "#c0452f", "food", face=[0, 1, 0])
    for i, (x, _, z) in enumerate(scatter(11, 12)):
        m.ball("cheese", (7, 0.9, 6), (x, 2, z), "#f3dfa0", "food", face=[0, 1, 0], turn=[0, 40 * i, 0])
    for x, _, z in scatter(7, 10):
        m.cyl("toppings", 4, 0.6, (z, 2.5, x), "#b5342c", "food", face=[0, 1, 0])
    for i, (x, _, z) in enumerate(scatter(5, 9)):
        m.ball("basil", (4, 0.5, 2.2), (-x, 2.9, z), GREEN, "food", turn=[0, 70 * i, 0])


@thing("cake", r"((birthday|chocolate|sponge|wedding|carrot|cheese|layer|fruit) ?)*(cakes?|gateau|cheese ?cake|brownies?)( (layer|slice|top|sponge))?|icing|frosting|cake (tin|decoration)", "#f1d3d8", "kitchen")
def cake(m, c):
    m.cyl("stand", 32, 1, (0, 4, 0), WHITE, "plastic")
    m.cyl("stand", 11, 4, (0, 2, 0), WHITE, "plastic")
    m.cyl("bottom layer", 25, 6, (0, 7.6, 0), "#c98a4a", "food", face=[0, 0, 1])
    m.cyl("filling", 25.2, 1.2, (0, 11.2, 0), "#b5342c", "food", face=[0, 0, 1])
    m.cyl("top layer", 25, 6, (0, 14.8, 0), "#c98a4a", "food", face=[0, 0, 1])
    m.cyl("icing", 26, 1.8, (0, 18.4, 0), c, "food", face=[0, 1, 0])
    m.row("icing", [[x, 19.6, z] for x, _, z in arc(20, 11.6)], (2.6, 1.8, 2.6), shade(c, 1.3), "food", closed=True, gap=3.6, piece="round")
    for x, _, z in scatter(5, 6):
        m.cyl("candles", 0.9, 6, (x, 22.2, z), "#4a90c0", "skin")
        m.ball("flames", (1, 1.9, 1), (x, 26.2, z), "#f6b93a", "screen")


@thing("cupcake", r"cup ?cakes?|muffins?|scones?|biscuits?|cookies?|macarons?|donuts?|doughnuts?|croissants?|bagels?", "#d9a45c", "kitchen")
def cupcake(m, c):
    for x, z in ((-9, -4), (9, -4), (0, 7)):
        m.cyl("cases", 9, 7, (x, 3.6, z), "#e6a3b4", "paper", taper=1.3, face=[0, 0, 1])
        m.ball("cakes", (12.4, 9, 12.4), (x, 8, z), c, "food", face=[0, 1, 0])
        m.ball("icing", (9, 6, 9), (x, 12, z), "#f7efe4", "food", face=[0, 1, 0])
        m.ball("cherries", 2.8, (x, 15.6, z), RED, "food")


@thing("pie", r"((apple|shepherd'?s|meat|pot) )?(pies?|tarts?|lasagn[ae]|casserole dish|pudding|crumble|gratin)", CRUST, "kitchen")
def pie(m, c):
    m.add("dish", "cup", "#9fb8c4", "plastic", size=[32, 6, 32], at=[0, 3, 0])
    m.ball("filling", (29, 6, 29), (0, 4.6, 0), "#a8452f", "food", face=[0, 1, 0])
    m.ring("crust", 32, 2.4, (0, 6.2, 0), c, "food", spot=[0, 7.4, 14])
    for i in range(-2, 3):
        w = math.sqrt(15 ** 2 - (5 * i) ** 2)
        m.box("lattice", (2.8, 0.7, 2 * w), (5 * i, 7.8, 0), c, "food", round=0.3, face=[0, 1, 0])
        m.box("lattice", (2 * w, 0.7, 2.8), (0, 8.3, 5 * i), shade(c, 1.1), "food", round=0.3)


@thing("chicken", r"((whole|roast|raw|cooked|fried) )*(chicken|turkey|duck|poultry)( (breasts?|legs?|wings?|thighs?|drumsticks?))?", "#d9a06a", "kitchen")
def chicken(m, c):
    m.ball("body", (24, 15, 18), (0, 8.4, 0), c, "food", face=[0, 1, 0])
    m.ball("breast", (17, 9, 14), (-3, 12, 0), shade(c, 1.1), "food", face=[0, 1, 0])
    for z in (-1, 1):
        m.ball("legs" if z > 0 else "other leg", (13, 8, 7), (9, 8, 8 * z), shade(c, 0.94), "food", turn=[0, 24 * z, 14], face=[0, 0, z])
        m.cyl("legs" if z > 0 else "other leg", 2.2, 8, (17, 10.4, 5.6 * z), "#efe0c4", "food", [0, 24 * z, 66])
        m.ball("wings" if z > 0 else "other wing", (10, 4, 4), (-5, 9, 9 * z), shade(c, 0.94), "food", turn=[0, -20 * z, 10], face=[0, 0, z])
    m.ball("tray", (40, 1.6, 28), (0, 0.8, 0), "#c5cacf", "metal")


@thing("steak", r"((beef|raw|pork|lamb|minced|ground) )*(steaks?|meat|beef|pork|lamb|ribs?|bacon|ham|mince|burger patt(y|ies)|patt(y|ies)|meat ?balls?|kebabs?|chops?)", MEAT, "kitchen")
def steak(m, c):
    m.slab("steak", [[-14, -4], [-9, -9], [3, -10], [12, -6], [14, 2], [8, 9], [-4, 9], [-12, 5]], 3.6, (0, 1.9, 0), c, "food", round=1.4, face=[0, 1, 0])
    m.cord("fat", [[-13.6, 2.4, -4], [-9, 2.4, -8.8], [3, 2.4, -9.8], [12, 2.4, -6]], 2.4, "#efd9c4", "food", spot=[0, 3.8, -8.6])
    for a, b in (((-6, -3), (0, 1)), ((2, -5), (6, 0)), ((-3, 4), (4, 5))):
        m.cord("marbling", [[a[0], 3.76, a[1]], [(a[0] + b[0]) / 2, 3.78, (a[1] + b[1]) / 2 + 1], [b[0], 3.76, b[1]]], 0.5, "#efd9c4", "food")


@thing("fish", r"((whole|raw|fresh|smoked|grilled) )*(fish|salmon|trout|tuna|cod|sardines?|mackerel|bass)( (fillets?|scales?|bones?|head|fins?))?|prawns?|shrimps?|lobster|squid|seafood", "#9fb4be", "kitchen")
def fish(m, c):
    m.ball("body", (30, 5, 13), (0, 2.8, 0), c, "food", face=[0, 1, 0])
    m.ball("body", (28, 5.2, 7), (0, 2.6, 2.6), shade(c, 1.4), "food")
    m.ball("head", (9, 4.8, 9), (-12, 2.9, 0), shade(c, 0.85), "food", face=[0, 1, 0])
    m.ball("eye", (1.9, 0.6, 1.9), (-14, 5, -0.6), BLACK, "plastic")
    m.slab("tail", [[0, 0], [8, -6], [6, 0], [8, 6]], 0.7, (13.6, 2.6, 0), shade(c, 0.8), "food", round=0.2, face=[0, 1, 0])
    m.slab("fins", [[-5, 0], [5, 0], [3, -4], [-1, -4.4]], 0.6, (1, 3, -5.8), shade(c, 0.8), "food", round=0.2, face=[0, 1, 0])
    m.row("scales", [[-6, 5.3, -1.6], [10, 4.6, -1.4]], (1.5, 0.2, 3.4), shade(c, 1.15), "chrome", gap=1.8)
    m.joint("eye", **{"with": "head"})


@thing("sausage", r"(sausages?|hot ?dogs?|frankfurters?|chorizo|salami)", "#a85a3a", "kitchen")
def sausage(m, c):
    for i, z in enumerate((-6, 0, 6)):
        m.cord("sausage" if i == 2 else "other sausages", [[-12, 2.4, z + 1], [0, 2.4, z - 1], [12, 2.4, z + 1]], 4.4, c, "food", spot=[0, 4.6, 5] if i == 2 else None)
        for x in (-12, 12):
            m.ball("sausage" if i == 2 else "other sausages", 4.4, (x, 2.4, z + 1), c, "food")


@thing("burger", r"((ham|cheese|veggie|beef) ?)?burgers?( buns?)?|sliders?|buns?(?! hair)", "#d9964a", "kitchen")
def burger(m, c):
    for of, w, h, y, k, f in (("bottom bun", 20, 4, 2.2, c, "food"), ("lettuce", 23, 0.8, 4.8, GREEN, "food"), ("patty", 20, 3, 6.8, "#5f3424", "food"), ("cheese", 20, 0.6, 8.7, "#f0b83a", "food"), ("tomato", 18, 1, 9.6, "#c9402f", "food")):
        if of == "cheese":
            m.box(of, (18, h, 18), (0, y, 0), k, f, [0, 45, 0], round=0.25, face=[0, 1, 0])
        else:
            m.cyl(of, w, h, (0, y, 0), k, f, face=[0, 1, 0])
    m.ball("top bun", (21, 11, 21), (0, 12.8, 0), c, "food", form="dome", face=[0, 1, 0])
    for x, _, z in scatter(14, 7):
        m.ball("top bun", (0.9, 0.5, 0.6), (x, 18 - 0.055 * (x * x + z * z), z), "#f3e6c4", "food")


@thing("sushi", r"sushi( rolls?)?|maki|nigiri|spring rolls?|dumplings?|gyoza|samosas?|momos?|wontons?", "#f6f4ec", "kitchen")
def sushi(m, c):
    for i in range(4):
        x = -12 + 8 * i
        m.cyl("seaweed", 7, 6, (x, 3.2, 2), "#1f2f26", "paper", face=[0, 1, 0])
        m.cyl("rice", 6.4, 6.1, (x, 3.24, 2), c, "foam", face=[0, 1, 0])
        m.cyl("filling", 2.6, 6.3, (x, 3.28, 2), "#e8764a", "food", face=[0, 1, 0])
        m.cyl("filling", 1.4, 6.32, (x + 1.4, 3.28, 2.8), GREEN, "food")
    m.box("mat", (38, 0.5, 20), (0, 0.24, 1), "#c9a45c", "wood", round=0.2)
    for z in (13, 14.6):
        m.cyl("chopsticks", 0.8, 30, (0, 0.6, z), "#6b3a22", "wood", "x")


@thing("noodles", r"(noodles?|spaghetti|pasta( sauce)?|ramen|macaroni|penne|tagliatelle|pad thai)", "#ecc878", "kitchen")
def noodles(m, c):
    m.add("bowl", "cup", "#4a7a9a", "plastic", size=[28, 11, 28], at=[0, 5.6, 0])
    for i in range(16):
        a = 0.7 * i
        r = 4 + 6 * ((i * 7) % 5) / 5
        m.cord("noodles", [[r * math.cos(a), 8.4, r * math.sin(a)], [r * 0.4 * math.cos(a + 1.4), 11.4 - 0.12 * i, r * 0.4 * math.sin(a + 1.4)], [r * math.cos(a + 2.7), 9, r * math.sin(a + 2.7)]], 1.2, shade(c, 0.95 + 0.02 * (i % 4)), "food", spot=[0, 11, 0] if i == 0 else None)
    m.ball("sauce", (12, 3, 12), (0, 11.2, 0), "#b5402c", "food", face=[0, 1, 0])
    m.ball("basil", (4.4, 0.6, 2.4), (1, 13, 0), GREEN, "food")


@thing("soup", r"((bowl of|tomato|chicken|vegetable) )*(soup|stew|curry|chilli con carne|porridge|cereal|oat ?meal|smoothie bowl|dal|broth|gravy|risotto|biryani|fried rice|rice bowl|cooked rice)", "#d9772b", "kitchen")
def soup(m, c):
    m.add("bowl", "cup", "#eef0ee", "plastic", size=[27, 11, 27], at=[0, 5.6, 0])
    m.cyl("soup", 24, 1, (0, 9.2, 0), c, "food", face=[0, 1, 0])
    for i, (x, _, z) in enumerate(scatter(8, 9)):
        m.box("pieces", (3, 1.8, 3), (x, 9.8, z), (GREEN, "#e08a2b", "#f3dfa0")[i % 3], "food", [0, 37 * i, 0], round=0.6)


@thing("salad", r"((green|fruit|caesar|greek|side) )?salad( (bowl|leaves|dressing))?|lettuce|cabbage|spinach|kale|(salad )?greens", "#7fb04a", "kitchen")
def salad(m, c):
    for i, (x, _, z) in enumerate(scatter(16, 10)):
        r = math.hypot(x, z)
        m.ball("leaves", (12, 2, 10), (x * 0.9, 11 - 0.5 * r, z * 0.9), shade(c, 0.8 + 0.05 * (i % 7)), "food", turn=[z * 3.4, 50 * i, -x * 3.4], face=[0, 1, 0])
    m.ball("heart", (13, 13, 13), (0, 7, 0), shade(c, 1.4), "food")


@thing("carrot", r"((peeled|raw|baby) )?(carrots?|parsnips?|radish(es)?|turnips?|courgettes?|zucchini|cucumbers?|aubergines?|egg ?plants?|leeks?|celery|asparagus|spring onions?|green beans?)", "#e07a2b", "kitchen")
def carrot(m, c):
    m.cyl("carrot", 6.4, 26, (0, 3.3, 0), c, "food", [0, 0, 90], taper=0.34, face=[0, 1, 0], spot=[-2, 6, 0])
    for x in (4, 8, 0, -4):
        m.ring("carrot", 6.1 - 0.16 * (13 - x), 0.18, (x, 3.3, 0), shade(c, 0.85), "food", [0, 0, 90])
    for i in range(5):
        m.cord("leaves", [[12.8, 3.4, 0], [18, 4 + i, -2 + i], [23, 3 + 1.4 * i, -5 + 2.4 * i]], 0.9, GREEN, "food")


@thing("pepper", r"((red|green|yellow|bell|sweet|chilli|hot|jalape[nñ]o) )+peppers?|chill?i(es)?|capsicum|corn( on the cob)?|sweet ?corn", RED, "kitchen")
def pepper(m, c):
    for i in range(4):
        a = math.radians(90 * i + 45)
        m.ball("pepper", (12, 17, 12), (3.6 * math.cos(a), 9, 3.6 * math.sin(a)), c, "plastic", face=[0, 0, 1])
    m.cord("stem", [[0, 16, 0], [0, 19, 0], [1.4, 21.4, 0]], 1.9, GREEN, "food")
    m.cyl("stem", 5.4, 1.2, (0, 16.4, 0), GREEN, "food")


@thing("garlic", r"garlic( (cloves?|bulbs?))?|shallots?|(garlic )cloves?", "#f1ece0", "kitchen")
def garlic(m, c):
    for i in range(7):
        a = 2 * math.pi * i / 7
        m.ball("cloves", (6, 12, 6), (4.2 * math.cos(a), 6.2, 4.2 * math.sin(a)), c, "food", turn=[math.degrees(0.16 * math.sin(a)), 0, -math.degrees(0.16 * math.cos(a))], face=[0, 0, 1])
    m.cyl("stem", 2.4, 8, (0, 14, 0), shade(c, 0.9), "food", taper=0.7)
    m.ball("loose clove", (4.4, 4, 8.4), (13, 2, 5), "#e4cfd6", "food", face=[0, 1, 0])


@thing("broccoli", r"broccoli|cauliflower|florets?", "#4f8f3c", "kitchen")
def broccoli(m, c):
    m.cyl("stalk", 6, 11, (0, 5.6, 0), "#9fbf6a", "food", taper=1.2, face=[0, 0, 1])
    for x, _, z in scatter(9, 8):
        y = 16 - 0.05 * (x * x + z * z)
        m.cord("stalk", [[x * 0.2, 9, z * 0.2], [x, y - 3, z]], 2.2, "#9fbf6a", "food")
        for a in range(3):
            m.ball("florets", 6.4, (x + 2 * math.cos(2.1 * a), y + 0.8 * a, z + 2 * math.sin(2.1 * a)), shade(c, 0.9 + 0.08 * a), "foam", face=[0, 1, 0])


@thing("mushroom", r"mushrooms?", "#d9c4a4", "kitchen")
def mushroom(m, c):
    for x, z, k in ((-7, 0, 1), (7, 3, 0.8)):
        m.cyl("stem", 5 * k, 9 * k, (x, 4.6 * k, z), "#f1ebdc", "food", face=[0, 0, 1])
        m.ball("cap", (14 * k, 9 * k, 14 * k), (x, 11 * k, z), c, "food", form="dome", face=[0, 1, 0])


@thing("banana", r"bananas?|plantains?", "#f0cf45", "kitchen")
def banana(m, c):
    for i in range(3):
        m.cord("banana" if i == 2 else "other bananas", [[-13, 6.4 - i, -5 + 4 * i], [-4, 2.6, -2 + 4.4 * i], [6, 2.6, -2 + 4.4 * i], [14, 7 - i, -5 + 4 * i]], 4.4, c, "food", spot=[1, 4.8, 7] if i == 2 else None)
        m.ball("tips", 2.2, (-13.8, 6.8 - i, -5 + 4 * i), "#5a4326", "food")
    m.cyl("stem", 3.4, 4, (15.4, 7.4, -1), "#8a8a3a", "food", [0, 0, -46])


@thing("pineapple", r"pineapples?|coconuts?", "#d99a35", "kitchen")
def pineapple(m, c):
    m.add("fruit", "capsule", c, "food", size=[16, 24, 16], at=[0, 12.4, 0], face=[0, 0, 1])
    for j in range(7):
        r = 8 * math.sqrt(max(0.1, 1 - ((j - 3) / 4.6) ** 2)) + 0.2
        m.row("skin", [[x, 3.6 + 3 * j, z] for x, _, z in arc(24, r, 0, 10 * j, 360 + 10 * j)], (1.6, 1.6, 1), "#8a5a26", "food", closed=True, gap=3)
    for i in range(12):
        a, t = 2.4 * i, 1 - i / 14
        m.ball("crown", (2.4, 13, 0.9), (3.4 * t * math.cos(a), 29 + 0.5 * i, 3.4 * t * math.sin(a)), shade(GREEN, 0.8 + 0.04 * i), "food", turn=[math.degrees(0.6 * t * math.sin(a)), -math.degrees(a) + 90, -math.degrees(0.6 * t * math.cos(a))], face=[0, 0, 1])


@thing("melon", r"(water ?|honeydew )?melons?|pumpkins?|squash|jack[- ]o[- ]?lantern|papaya", "#e07f2b", "kitchen")
def melon(m, c):
    for i in range(8):
        a = math.pi * i / 4
        m.ball("skin", (15, 20, 15), (6.4 * math.cos(a), 10, 6.4 * math.sin(a)), shade(c, 1 + 0.06 * (i % 2)), "food", face=[0, 0, 1])
    m.cyl("lid", 11, 2.4, (0, 19.4, 0), shade(c, 0.9), "food")
    m.cord("lid", [[0, 20, 0], [0, 23, 0], [2, 26, 0]], 2.4, "#6b7a3a", "food")
    for x in (-4.4, 4.4):
        m.cyl("eyes", 3.4, 0.5, (x, 13, 13.4), "#3a1f10", "paint", "z", face=[0, 0, 1])
    m.box("mouth", (10, 2, 0.6), (0, 7, 13.7), "#3a1f10", "paint", round=0.28, face=[0, 0, 1])
    m.fault("eyes", "mouth")


@thing("strawberry", r"(straw|blue|rasp|black|cran)?berr(y|ies)|cherr(y|ies)|grapes?|olives?|dates?(?= fruit)|figs?|pomegranates?", "#c92f3a", "kitchen")
def strawberry(m, c):
    for x, z in ((-8, 0), (2, 5), (8, -4)):
        m.ball("strawberries", (9, 7, 7), (x, 3.6, z), c, "plastic", face=[0, 1, 0])
        m.add("strawberries", "cone", c, "plastic", size=[6.6, 7, 6.6], at=[x - 4.4, 3.4, z], turn=[0, 0, 90])
        for i in range(4):
            m.ball("leaves", (3.6, 0.5, 1.6), (x + 4, 4 + 1.6 * math.sin(1.57 * i), z + 1.6 * math.cos(1.57 * i)), GREEN, "food", turn=[90 * i, 0, 60])


@thing("cheese", r"((cheddar|block of|grated|parmesan|feta|cream|soft|mozzarella|sliced) )*(cheese|mozzarella|feta|parmesan|paneer|tofu)( (block|wheel|slice))?|butter( (block|stick))?", "#f0c04a", "kitchen")
def cheese(m, c):
    m.slab("cheese", [[-14, 9], [14, 9], [14, -2], [-14, 6.6]], 10, (0, 5, 0), c, "food", round=0.4, face=[0, 0, 1])
    for x, y, d in ((-3, 6, 3), (4, 3.4, 2.2), (9, 7, 2.6), (-9, 3, 1.8)):
        m.ball("cheese", (d, d, 0.8), (x, y, 9.2), shade(c, 0.76), "food")
    m.box("board", (36, 1.4, 24), (0, -0.7, 3), WOOD, "wood", round=0.4)


@thing("chocolate", r"((dark|milk|white|melted) )*(chocolate( (bar|chips?|sauce))?|cocoa|fudge|toffee|caramel|candy|sweets?|marshmallows?)", "#5a3220", "kitchen")
def chocolate(m, c):
    m.box("bar", (26, 1.6, 14), (0, 0.9, 0), c, "plastic", round=0.3, face=[0, 1, 0])
    for i in range(18):
        m.box("squares", (3.7, 0.9, 3.7), (-10.6 + 4.24 * (i % 6), 2, -4.4 + 4.4 * (i // 6)), shade(c, 1.1), "plastic", round=0.36, face=[0, 1, 0])
    m.box("wrapper", (12, 2.2, 14.8), (8.6, 1.2, 0), "#c9a23a", "chrome", round=0.4, face=[0, 1, 0])


@thing("ice_cream", r"ice[- ]?cream( (cone|tub|scoop))?|popsicles?|ice loll(y|ies)|gelato|sorbet|sundae|milk ?shake", "#f0b6c4", "kitchen")
def ice_cream(m, c):
    m.add("cone", "cone", "#d9a45c", "food", size=[11, 22, 11], at=[0, 12, 0], turn=[180, 0, 0], face=[0, 0, 1])
    m.ball("scoop", 13, (0, 26, 0), c, "foam", face=[0, 0, 1])
    m.ball("top scoop", 11, (0, 35, 0), "#7a4a30", "foam", face=[0, 0, 1])
    m.cyl("wafer", 1.6, 12, (4, 41, 0), "#d9a45c", "food", [0, 0, -24])
    m.add("stand", "tube", STEEL, "metal", size=[9, 1, 9], at=[0, 15.6, 0], thick=0.6)
    for a in (90, 210, 330):
        m.cord("stand", [[4.5 * math.cos(math.radians(a)), 15.6, 4.5 * math.sin(math.radians(a))], [8 * math.cos(math.radians(a)), 0.4, 8 * math.sin(math.radians(a))]], 0.7, STEEL, "metal")


@thing("taco", r"(tacos?|burritos?|wraps?|quesadillas?|enchiladas?|fajitas?|pitta?s?|sandwich(es)? wrap|crepes? filled|dosas?|omelettes?)", "#e6b85a", "kitchen")
def taco(m, c):
    for z in (-1, 1):
        m.slab("shell", [[-13, 0], [-12, -6], [-8, -11], [0, -13.4], [8, -11], [12, -6], [13, 0]], 0.7, (0, 1, 1.6 * z), c, "food", [90 - 14 * z, 0, 0], round=0.25, face=[0, 0, z])
    for i in range(9):
        m.ball("filling", (4.4, 4, 4), (-9 + 2.3 * i, 11.4 - 0.09 * (-9 + 2.3 * i) ** 2 + 0.4, 0), ("#7a3f28", GREEN, "#c9402f", "#f0c04a")[i % 4], "food", face=[0, 1, 0], turn=[0, 30 * i, 0])


@thing("spices", r"(coffee|cocoa|kidney|black|green|baked) beans?|beans?|lentils?|nuts?(?= (mix|butter|bowl))|almonds?|peanuts?|walnuts?|popcorn|raisins?|spices?|herbs?|parsley|coriander|basil|mint|rosemary|thyme|curry powder|flour(?= (heap|pile))", "#6b4426", "kitchen")
def spices(m, c):
    m.add("bowl", "cup", WHITE, "plastic", size=[20, 8, 20], at=[0, 4, 0])
    for i, (x, _, z) in enumerate(scatter(26, 8)):
        m.ball("beans", (2.6, 1.5, 1.8), (x, 6.6 + 0.9 * (1 - math.hypot(x, z) / 9), z), shade(c, 0.85 + 0.05 * (i % 6)), "food", turn=[10 * (i % 3), 47 * i, 0], face=[0, 1, 0])


@thing("tin_can", r"(tin|can|tinned|canned) (can|of (beans|tomatoes|soup|tuna|cola|soda|beer))|(tinned|canned) (food|beans|tomatoes|tuna)|(soda|drinks?|beer|cola|food|tomato|bean) (can|tin)|(tin|soda|beer|coke)( can)|ring ?pull", "#c0392b", "kitchen")
def tin_can(m, c):
    m.cyl("can", 15, 20, (0, 10, 0), STEEL, "metal", face=[0, 0, 1])
    m.cyl("label", 15.2, 16, (0, 10, 0), c, "paper", face=[0, 0, 1])
    m.text("label", "TOMATO", (12, 5), (0, 11, 7.66), WHITE, RED, bend=7.66)
    m.cyl("food", 14, 0.4, (0, 19.4, 0), "#b5402c", "food")
    m.cyl("lid", 14.4, 0.5, (0, 20.2, 0), "#d3d7da", "chrome", face=[0, 1, 0])
    m.ring("ring pull", (3.4, 4.6), 0.5, (0, 20.8, 3.4), STEEL, "chrome")
    m.joint("ring pull", up=[0, 1.4, 0], **{"with": "lid"})
    m.joint("lid", open=([0, 20.2, -7], [1, 0, 0], -75))
    m.joint("food", behind="lid")


FOOD = set(THINGS) - before


# ---------------------------------------------------------------- kitchen tools

@thing("rolling_pin", r"rolling ?pin", "#c9964f", tool={"grip": [0, 2.8, 0], "along": [1, 0, 0], "thick": 5, "hold": "flat", "stands": True})
def rolling_pin(m, c):
    m.cyl("roller", 5.4, 25, (0, 2.7, 0), c, "wood", "x")
    for x in (-1, 1):
        m.cyl("handles", 2.6, 6, (16 * x, 2.7, 0), shade(c, 0.75), "wood", "x")


@thing("peeler", r"(vegetable |potato )?peeler|(cheese |micro)?plane grater|zester|pizza (cutter|wheel)|melon baller|apple corer", "#c0392b", tool={"grip": [0, 12, 0], "thick": 2.4, "hold": "upright", "tilt": 34})
def peeler(m, c):
    m.cord("handle", [[0, 7, 0], [0, 12, 0], [0, 18, 0]], 2.4, c, "rubber")
    m.cord("frame", [[-2.6, 0.6, 0], [-3, 4, 0], [0, 7.4, 0], [3, 4, 0], [2.6, 0.6, 0]], 0.7, STEEL, "chrome")
    m.box("blade", (5.4, 0.4, 1.4), (0, 0.6, 0), "#e4e7ea", "chrome", round=0.1)


@thing("can_opener", r"(can|tin|bottle|jar|wine) ?openers?|garlic (press|crusher)|nut ?cracker|ice cream scoop", "#c0392b", tool={"grip": [0, 13, 0], "thick": 4.4, "hold": "upright"})
def can_opener(m, c):
    for x in (-1, 1):
        m.cord("handles", [[0.4 * x, 5, 0], [1.8 * x, 10, 0], [2 * x, 18, 0]], 1.4, c, "rubber")
    m.cyl("wheel", 3.6, 0.6, (0, 3, 0.8), "#d3d7da", "chrome", "z")
    m.box("head", (4, 5, 0.8), (0, 4, 0), STEEL, "metal", round=0.3)
    m.box("key", (7, 1.8, 0.7), (0, 4, 2.4), STEEL, "chrome", round=0.3)


@thing("grater", r"(cheese |box )?grater|mandoline|food mill", "#c5cacf", "kitchen")
def grater(m, c):
    m.box("body", (15, 24, 11), (0, 12.4, 0), c, "metal", round=0.5, face=[0, 0, 1])
    for i in range(5):
        m.row("teeth", [[-5.4, 5 + 3.6 * i, 5.6], [5.4, 5 + 3.6 * i, 5.6]], (1.3, 0.6, 0.9), "#5a6068", "metal", gap=2.4, face=[0, 0, 1])
    m.cord("handle", [[-5, 24, 0], [-5, 28, 0], [5, 28, 0], [5, 24, 0]], 1.6, DARK, "rubber")


@thing("baking_tray", r"((baking|oven|roasting|muffin|cookie|cooking) )+(tray|sheet|tin|pan|dish|mould)|cooling rack|wire rack|oven (gloves?|mitts?)|(parchment|baking|greaseproof) paper|cling ?(film|wrap)|(aluminium|tin|kitchen) foil", "#8d949b", "kitchen")
def baking_tray(m, c):
    m.box("tray", (44, 1, 30), (0, 0.6, 0), c, "metal", round=0.4, face=[0, 1, 0])
    for x, z, w, d in ((0, 15, 44, 1), (0, -15, 44, 1), (22, 0, 1, 30), (-22, 0, 1, 30)):
        m.box("rim", (w, 2.4, d), (x, 1.6, z), c, "metal", round=0.3)
    m.box("paper", (41, 0.2, 27), (0, 1.3, 0), "#efe4cc", "paper", face=[0, 1, 0])


@thing("measuring_cup", r"measuring (cup|jug|spoons?)|(mixing|serving) (jug|cup)|beaker|test ?tubes?|(conical )?flask(?= (science|chemistry))|petri dish", "#d9eaf0", "kitchen")
def measuring_cup(m, c):
    m.add("jug", "tube", c, "clear", size=[17, 19, 17], at=[0, 9.6, 0], thick=0.5, face=[0, 0, 1])
    m.cyl("jug", 17, 0.6, (0, 0.4, 0), c, "clear")
    m.cyl("liquid", 15.8, 9, (0, 5, 0), "#7fbcd6", "glass", face=[0, 1, 0])
    for i in range(5):
        m.box("scale", (3.4 if i % 2 else 5, 0.4, 0.2), (0, 4 + 3 * i, 8.6), RED, "paint", face=[0, 0, 1])
    m.cord("handle", [[8.4, 16, 0], [14, 15, 0], [14, 5, 0], [8.4, 4, 0]], 1.6, c, "clear")


@thing("wine", r"(wine|champagne|cocktail|martini|beer|drinking|tall|pint)[- ]?glass(es)?|glass of (wine|water|beer|juice|milk)|cocktail( shaker)?|smoothie|(iced |bubble )?(tea|coffee|latte)(?= (glass|drink))|champagne", "#8c2f45", "kitchen")
def wine(m, c):
    m.cyl("foot", 13, 0.7, (0, 0.4, 0), "#dfeaee", "clear")
    m.cyl("stem", 1.3, 13, (0, 7, 0), "#dfeaee", "clear")
    m.ball("bowl", (15, 20, 15), (0, 22, 0), "#dfeaee", "clear", face=[0, 0, 1])
    m.ball("drink", (13.6, 11, 13.6), (0, 18.4, 0), c, "glass", face=[0, 1, 0])


@thing("wine_bottle", r"(red |white )?(wine|champagne|prosecco|cava|sparkling wine) bottles?|bottles? of ((red|white|sparkling) )?(wine|champagne|prosecco|cava)", "#2f4a37", "kitchen")
def wine_bottle(m, c):
    """Corked, with the foil over it."""
    m.cyl("bottle", 9, 20, (0, 10.2, 0), c, "glass", round=0.8, face=[0, 0, 1])
    m.cyl("bottle", (3.4, 9), 5, (0, 22.6, 0), c, "glass")
    m.cyl("neck", 3.3, 8, (0, 29, 0), c, "glass", face=[0, 0, 1])
    m.cyl("rim", 3.9, 1.2, (0, 32.4, 0), c, "glass", face=[0, 1, 0])
    m.cyl("label", 9.15, 10, (0, 10.5, 0), "#f2ead6", "paper", face=[0, 0, 1])
    m.text("label", "WINE", (6, 2.4), (0, 11, 4.62), "#f2ead6", "#6d2233")
    m.cyl("cork", 2.6, 5.4, (0, 30.7, 0), "#c99f6b", "wood", face=[0, 1, 0])
    m.cyl("foil", 4.2, 5, (0, 31.3, 0), "#7d2436", "metal", face=[0, 0, 1])
    m.joint("cork", behind="foil", out=[0, 14, 0])
    m.joint("foil", out=[0, 12, 0])


@thing("corkscrew", r"((winged|waiter'?s?|lever|wing) )?(cork ?screw|wine key|(wine|cork) (opener|puller|remover))s?", "#c0392b", tool={"grip": [0, 17, 0], "thick": 3.4, "hold": "upright"})
def corkscrew(m, c):
    m.cord("screw", [[0.9 * math.cos(a * 1.05), 0.4 + 0.42 * a, 0.9 * math.sin(a * 1.05)] for a in range(22)], 0.5, STEEL, "chrome", spot=[0, 4, 1])
    m.cyl("body", 1.4, 8, (0, 12.6, 0), STEEL, "chrome")
    m.cyl("collar", 4.6, 3, (0, 8.6, 0), "#b8bec4", "metal")
    for x in (-1, 1):
        m.cord("arms" if x < 0 else "lever", [[1.4 * x, 9.6, 0], [3.4 * x, 9, 0], [4.6 * x, 4, 0], [5, 0.8, 0] if x > 0 else [-5, 0.8, 0]], 1, STEEL, "metal")
    m.box("handle", (11, 2.6, 2.6), (0, 17, 0), c, "wood", round=1.2)
