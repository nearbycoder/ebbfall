"""Cut static weights out of the variable OFL fonts, because Unity only reads a variable font's default weight.

Usage: python3 -I art-src/ui/make_fonts.py <dir with BSD.ttf SSM.ttf> <out dir>
BSD.ttf = BigShouldersDisplay[wght].ttf, SSM.ttf = SplineSansMono[wght].ttf, both from github.com/google/fonts (OFL 1.1).
"""
import os, sys
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

src, out = sys.argv[1], sys.argv[2]
JOBS = [("BSD.ttf", "BigShouldersDisplay", "Black", 900), ("BSD.ttf", "BigShouldersDisplay", "Bold", 700),
        ("SSM.ttf", "SplineSansMono", "Medium", 500), ("SSM.ttf", "SplineSansMono", "Bold", 700)]
for file, family, style, weight in JOBS:
    f = TTFont(os.path.join(src, file))
    f = instancer.instantiateVariableFont(f, {"wght": weight})
    for rec in list(f["name"].names):  # keep names unique per file so the OS and Unity never confuse weights
        if rec.nameID in (1, 16): rec.string = f"{family} {style}"
        elif rec.nameID in (2, 17): rec.string = "Regular"
        elif rec.nameID == 4: rec.string = f"{family} {style}"
        elif rec.nameID == 6: rec.string = f"{family}-{style}"
    f["OS/2"].usWeightClass = weight
    path = os.path.join(out, f"{family}-{style}.ttf"); f.save(path); print(path, os.path.getsize(path))
