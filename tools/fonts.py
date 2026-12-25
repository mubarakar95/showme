"""The phone app's letters: four fixed cuts of the variable font the website uses, with the Latin letters only, since an app cannot set a font's
width. The licence (SIL Open Font License, mobile/assets/fonts/OFL.txt) keeps the name "Mona" for the original, so these are called ShowMe.
    python tools/fonts.py "MonaSans[wdth,wght].ttf"      (from github.com/google/fonts, ofl/monasans; needs fonttools)"""
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

OUT = Path(__file__).resolve().parent.parent / "mobile/assets/fonts"
CUTS = {"Display": (75, 800), "Say": (88, 740), "Strong": (100, 660), "Text": (100, 530)}      # width, weight
LETTERS = [*range(0x20, 0x7F), *range(0xA0, 0x180), *range(0x2010, 0x2027), 0x2032, 0x2033, 0x20AC, 0x2122, 0x2190, 0x2192, 0x2212]

for cut, (width, weight) in CUTS.items():
    f = instantiateVariableFont(TTFont(sys.argv[1]), {"wdth": width, "wght": weight})
    for r in f["name"].names:
        if r.nameID in (1, 3, 4, 6, 16):
            r.string = {6: f"ShowMe-{cut}", 3: f"ShowMe-{cut}"}.get(r.nameID, f"ShowMe {cut}")
        elif r.nameID in (2, 17):
            r.string = "Regular"
    o = subset.Options(layout_features=["kern", "liga", "mark", "mkmk", "ccmp", "tnum"], name_IDs=["*"], hinting=False, notdef_outline=True)
    s = subset.Subsetter(o)
    s.populate(unicodes=LETTERS)
    s.subset(f)
    f.save(OUT / f"ShowMe-{cut}.ttf")
