"""Web page assets: the logo as a small inline SVG, two tiny subset fonts, favicon and the template thumbnail.

Usage: python3 art-src/ui/make_web_template.py      (needs fonttools, brotli, pillow)
Reads the finished logo and badge from art-src/print/logo and writes into the WebGL template, index.html included.
"""
import math, os, re
from fontTools.ttLib import TTFont
from fontTools import subset
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); GAME = os.path.join(HERE, "../../game/Assets"); LOGO = os.path.join(HERE, "../print/logo")
FONTS = os.path.join(GAME, "Ebbfall/Resources/UI/Fonts"); PAGE = os.path.join(GAME, "WebGLTemplates/Ebbfall"); OUT = os.path.join(PAGE, "TemplateData")


def thin(points, slack):
    """Douglas-Peucker: the ripple below the waterline is sampled far finer than a loading screen can show."""
    if len(points) < 3: return points
    (ax, ay), (bx, by) = points[0], points[-1]; span = math.hypot(bx - ax, by - ay); worst, at = 0.0, 0
    for i, (x, y) in enumerate(points[1:-1], 1):
        d = abs((bx - ax) * (ay - y) - (ax - x) * (by - ay)) / span if span > 1e-6 else math.hypot(x - ax, y - ay)
        if d > worst: worst, at = d, i
    return [points[0], points[-1]] if worst <= slack else thin(points[:at + 1], slack)[:-1] + thin(points[at:], slack)


def slim(match):
    d = match.group(1)
    if len(d) > 4000:
        loops = []
        for loop in re.findall(r"M([^MZ]+)Z", d):
            pts = [tuple(map(float, p.split())) for p in loop.split("L")]; far = max(range(len(pts)), key=lambda i: math.hypot(pts[i][0] - pts[0][0], pts[i][1] - pts[0][1]))
            kept = thin(pts[:far + 1], 0.7)[:-1] + thin(pts[far:] + pts[:1], 0.7)[:-1]; loops.append("M" + "L".join(f"{round(x)} {round(y)}" for x, y in kept) + "Z")
        d = "".join(loops)
    return ' d="' + re.sub(r"-?\d+\.\d+", lambda m: format(round(float(m.group(0)), 1 if len(d) < 600 else 0), "g"), d) + '"'


# The logo is inline so that it paints with the first bytes of the page, before any other request returns.
svg = open(os.path.join(LOGO, "logo.svg"), encoding="utf-8").read(); svg = re.sub(r"<title>.*?</title>", "", svg); svg = re.sub(r' d="([^"]+)"', slim, svg)
svg = re.sub(r"<svg [^>]*>", '<svg class="word" viewBox="0 0 2400 668" role="img" aria-label="Ebbfall">', svg, count=1)
page = os.path.join(PAGE, "index.html"); html = open(page, encoding="utf-8").read(); html, n = re.subn(r'<svg class="word".*?</svg>', lambda _: svg, html, count=1, flags=re.S); assert n == 1
open(page, "w", encoding="utf-8").write(html); print("logo", len(svg), "bytes")

for name, text in (("BarlowCondensed-SemiBold", None), ("SplineSansMono-Medium", "0123456789%. ")):
    opt = subset.Options(); opt.flavor = "woff2"; opt.layout_features = ["kern", "liga"]; s = subset.Subsetter(opt); ft = TTFont(os.path.join(FONTS, name + ".ttf")); s.populate(text=text or "".join(chr(i) for i in range(32, 127))); s.subset(ft); ft.flavor = "woff2"; p = os.path.join(OUT, name + ".woff2"); ft.save(p); print(name, os.path.getsize(p))

badge = Image.open(os.path.join(LOGO, "favicon_256.png")).convert("RGBA")
badge.resize((64, 64), Image.LANCZOS).quantize(64, method=Image.Quantize.FASTOCTREE).save(os.path.join(OUT, "favicon.png"), optimize=True); badge.resize((128, 128), Image.LANCZOS).save(os.path.join(PAGE, "thumbnail.png"), optimize=True)
