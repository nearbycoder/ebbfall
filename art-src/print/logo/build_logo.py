#!/usr/bin/env python3
"""EBBFALL logotype and bell-buoy emblem. Everything is drawn here: no typeface is involved.

The letters are hull-plate stencils: one slab stem, one slit, then the arms. A single tide line runs through the
whole word two thirds of the way down. Above it the letters stand; below it they are only a reflection, broken into
slices that slide a little further with depth."""
import math, os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "portraits"))
import printkit as pk
from printkit import PAL
UI = os.path.join(pk.ROOT, "game/Assets/Ebbfall/Resources/UI"); ICONS = os.path.join(pk.ROOT, "game/Assets/Ebbfall/Icons")

CAP, TIDE, SL, ST = 560, 386, 15, 108                                          # cap height, waterline, slit, stem
def bowl(x, y0, y1, w, t, r, rr=None):
    """Right-hand bowl of a B, open to the stem side, with a squared counter softened on the outer corners."""
    ri = max(r - t * .72, 10); x1 = x + w
    return (f"M{x} {y0}H{x1 - r}Q{x1} {y0} {x1} {y0 + r}V{y1 - r}Q{x1} {y1} {x1 - r} {y1}H{x}V{y1 - t}H{x1 - t - ri}Q{x1 - t} {y1 - t} {x1 - t} {y1 - t - ri}V{y0 + t + ri}Q{x1 - t} {y0 + t} {x1 - t - ri} {y0 + t}H{x}Z")
def stem(x=0, h=CAP, ch=26): return f"M{x + ch} 0H{x + ST}V{h}H{x}V{ch}Z"          # one plate corner always cropped
# feet start above the waterline (FT < TIDE), so every letter is already itself before the reflection begins
FT = 326
def E(): a = ST + SL; return stem() + f"M{a} 0H268V88L250 88H{a}ZM{a} 164H240V250H{a}ZM{a} {FT}H274V560H{a}Z", 274
def B(): a = ST + SL; return stem() + bowl(a, 0, 202, 172, 70, 66) + f"M{a} 190H{a + 108}Q{a + 188} 190 {a + 188} 270V476Q{a + 188} 560 {a + 104} 560H{a}V{FT}H{a + 78}Q{a + 94} {FT} {a + 94} {FT - 16}V278Q{a + 94} 262 {a + 78} 262H{a}Z", 311
def F(): a = ST + SL; return stem() + f"M{a} 0H262V88H{a}ZM{a} 164H236V250H{a}Z", 262
def A(): return "M112 0H161V150L137 270V350H128L92 560H0L98 26ZM176 0H225L239 26L337 560H245L209 350H200V270L176 150ZM137 264H200V350H137Z", 337
def Lc(): a = ST + SL; return stem() + f"M{a} {FT}H268V560H{a}Z", 268

def wave(y, amp, wl, ph, x0=-60, x1=2460, rev=False):
    """Smooth wave as cubic segments, returned without the leading M."""
    n = max(4, int((x1 - x0) / (wl / 4))); xs = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
    if rev: xs = xs[::-1]
    f = lambda x: y + amp * (math.sin(2 * math.pi * x / wl + ph) + .35 * math.sin(2 * math.pi * x / (wl * .47) + ph * 2.1)); g = lambda x: amp * (2 * math.pi / wl * math.cos(2 * math.pi * x / wl + ph) + .35 * 2 * math.pi / (wl * .47) * math.cos(2 * math.pi * x / (wl * .47) + ph * 2.1))
    out = f"{xs[0]:.1f} {f(xs[0]):.1f}"
    for a, b in zip(xs, xs[1:]): h = (b - a) / 3; out += f"C{a + h:.1f} {f(a) + g(a) * h:.1f} {b - h:.1f} {f(b) - g(b) * h:.1f} {b:.1f} {f(b):.1f}"
    return out

def flatten(d, step=5.0):
    """Path data (absolute M H V L Q Z only) to dense polygons, so the sunk half can be bent."""
    import re
    tok = re.findall(r"[MHVLQZ]|-?[\d.]+", d); polys, cur, i, cmd = [], [], 0, None; x = y = 0.0
    def to(nx, ny):
        nonlocal x, y
        n = max(1, int(math.hypot(nx - x, ny - y) / step)); cur.extend((x + (nx - x) * k / n, y + (ny - y) * k / n) for k in range(1, n + 1)); x, y = nx, ny
    while i < len(tok):
        if tok[i].isalpha():
            cmd = tok[i]; i += 1
            if cmd == "Z":
                to(*cur[0]); polys.append(cur); cur = []
                continue
        v = float(tok[i]); i += 1
        if cmd == "M": x, y = v, float(tok[i]); i += 1; cur = [(x, y)]; cmd = "L"
        elif cmd == "H": to(v, y)
        elif cmd == "V": to(x, v)
        elif cmd == "L": ny = float(tok[i]); i += 1; to(v, ny)
        elif cmd == "Q":
            cy, ex, ey = float(tok[i]), float(tok[i + 1]), float(tok[i + 2]); i += 3; sx, sy = x, y
            for k in range(1, 13): u = k / 12; to((1 - u) ** 2 * sx + 2 * u * (1 - u) * v + u * u * ex, (1 - u) ** 2 * sy + 2 * u * (1 - u) * cy + u * u * ey)
    return polys

def wordmark(fill):
    import random
    gap = 46; x = 0; word = []
    kern = {("F", "A"): -34, ("A", "L"): -6, ("B", "F"): 2, ("L", "L"): -4, ("E", "B"): -2}
    seq = [("E", E), ("B", B), ("B", B), ("F", F), ("A", A), ("L", Lc), ("L", Lc)]
    for i, (n, fn) in enumerate(seq):
        d, w = fn(); word.append((x, d)); x += w + gap + (kern.get((n, seq[i + 1][0]), 0) if i < 6 else 0)
    total = x - gap; k = 2240 / total; ox = 80; oy = 40; stretch = 1.20          # reflections run a little long
    T = oy + TIDE * k; depth = (CAP - TIDE) * stretch * k; H = int(round((T + depth + 40) / 4) * 4)
    up = "".join(f'<path d="{d}" transform="translate({px:.1f} 0)"/>' for px, d in word)
    down = ""
    for px, d in word:
        for poly in flatten(d):
            if max(q[1] for q in poly) <= TIDE: continue
            pts = []
            for qx, qy in poly:
                X = ox + (px + qx) * k; D = (max(qy, TIDE) - TIDE) * stretch * k; a = 11 * min(1, D / 130) + 3 * min(1, D / 20)
                pts.append((X + a * math.sin(D / 13 + X / 260 + .6) , T + D + (5 * math.sin(X / 70 + 1.0) * min(1, D / 150))))
            down += "M" + "L".join("%.1f %.1f" % q for q in pts) + "Z"
    rng = random.Random(23); cuts = ""                                          # ripples: lens-shaped gaps, longer and thicker with depth
    for r, (dy, th) in enumerate(((50, 5), (88, 7), (128, 8.5), (166, 10))):
        x = -rng.uniform(0, 300)
        while x < 2400:
            L = rng.uniform(260, 640); y = T + dy + rng.uniform(-5, 5); b = rng.uniform(-7, 7)
            cuts += f"M{x:.0f} {y:.1f}C{x + L * .3:.0f} {y - th + b:.1f} {x + L * .6:.0f} {y - th * .4 - b:.1f} {x + L:.0f} {y:.1f}C{x + L * .65:.0f} {y + th * .7 - b:.1f} {x + L * .3:.0f} {y + th * .5 + b:.1f} {x:.0f} {y:.1f}Z"; x += L * rng.uniform(.80, 1.06)
    defs = (f'<clipPath id="up"><path d="M-60 -60L{wave(T - 13, 5, 430, .4)}L2460 -60Z"/></clipPath><clipPath id="dn"><path d="M{wave(T + 19, 5, 430, .4)}L2460 {H}L-60 {H}Z"/></clipPath>'
        f'<mask id="rip" maskUnits="userSpaceOnUse" x="0" y="0" width="2400" height="{H}"><rect width="2400" height="{H}" fill="#fff"/><path d="{cuts}" fill="#000"/></mask>')
    line = f'<path d="M{wave(T + 3, 5, 430, .4, 8, 2392)}" fill="none" stroke="{fill}" stroke-width="7" stroke-linecap="round"/>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2400 {H}" width="2400" height="{H}"><title>EBBFALL</title><defs>{defs}</defs><g fill="{fill}"><g clip-path="url(#up)"><g transform="translate({ox} {oy}) scale({k:.4f})">{up}</g></g>'
        f'<g mask="url(#rip)"><g clip-path="url(#dn)"><path d="{down}"/></g></g></g>{line}</svg>'), H


# ------------------------------------------------------------------------------------------------ emblem
def buoy(c):
    """Bell buoy, upright, origin at the waterline of its float. c: ink, light, accent."""
    k, w, r = c
    return (f'<path d="M-64 92L-40 168H40L64 92Z" fill="{k}"/>'                                                        # keel weight
        f'<path d="M-236 -62H236L196 98H-196Z" fill="{k}"/><path d="M-214 -40H40L30 -4H-205Z" fill="{w}"/><path d="M-196 30H18L2 76H-184Z" fill="{r}"/>'
        f'<path d="M-158 -62L-74 -420H74L158 -62H110L42 -380H-42L-110 -62Z" fill="{k}"/><path d="M-122 -190H122M-92 -312H92" stroke="{k}" stroke-width="24"/>'
        f'<path d="M0 -372V-330" stroke="{k}" stroke-width="20"/><path d="M0 -346C-40 -346 -48 -300 -52 -258C-56 -222 -66 -206 -86 -190V-164H86V-190C66 -206 56 -222 52 -258C48 -300 40 -346 0 -346Z" fill="{k}"/><path d="M-14 -326C-34 -318 -36 -288 -40 -256C-43 -226 -50 -210 -62 -196H-30C-24 -240 -26 -290 -14 -326Z" fill="{w}"/><circle cx="0" cy="-148" r="22" fill="{k}"/>'
        f'<path d="M-96 -444H96V-410H-96Z" fill="{k}"/><path d="M-44 -444V-500C-44 -530 44 -530 44 -500V-444Z" fill="{k}"/><path d="M-28 -456V-496C-28 -506 -8 -508 -2 -508V-456Z" fill="{r}"/><path d="M0 -522V-592" stroke="{k}" stroke-width="16"/><path d="M-44 -560L0 -620L44 -560Z" fill="{k}"/>')

def emblem(c, rx=200, halftone=False):
    """c: sky, sun, ink, light, accent, water."""
    sky, sun, k, w, r, t = c
    wv = lambda y, a=13, wl=250, ph=0, **q: wave(y, a, wl, ph, -40, 1064, **q)
    ground = f'<path d="M-20 800L180 786L330 806L560 780L760 800L1044 782V1044H-20Z" fill="{w}"/><path d="M-20 800L180 786L330 806L560 780L760 800L1044 782" fill="none" stroke="{k}" stroke-width="12"/>'
    def crack(*q): return '<path d="' + "".join("M%d %d" % (x, y) if i == 0 else "L%d %d" % (x, y) for i, (x, y) in enumerate([(x - h, y) for x, y, h in q] + [(x + h, y + h * .5) for x, y, h in q[::-1]])) + f'Z" fill="{k}"/>'
    cracks = (crack((120, 792, 2), (134, 828, 4), (104, 866, 6), (128, 912, 8), (88, 968, 11), (104, 1044, 15)) + crack((126, 908, 6), (196, 926, 6), (262, 908, 5), (330, 938, 6), (372, 924, 4)) + crack((372, 806, 2), (352, 846, 4), (384, 884, 6), (366, 930, 8), (420, 984, 11), (402, 1044, 15))
        + crack((368, 934, 5), (452, 912, 5), (520, 932, 5), (598, 906, 4)) + crack((640, 792, 2), (618, 836, 4), (646, 872, 5), (594, 910, 8), (640, 976, 11), (690, 1044, 15)) + crack((636, 972, 6), (724, 948, 6), (796, 966, 6), (868, 932, 5))
        + crack((846, 796, 2), (868, 836, 4), (838, 878, 6), (870, 934, 8), (940, 976, 10), (952, 1044, 14)) + crack((866, 930, 5), (944, 900, 5), (1044, 914, 6)) + crack((-20, 884, 4), (48, 870, 4), (108, 862, 3)) + crack((420, 984, 6), (520, 1000, 6), (560, 1044, 8)))
    return (f'<clipPath id="p"><rect width="1024" height="1024" rx="{rx}"/></clipPath><g clip-path="url(#p)"><rect width="1024" height="1024" fill="{sky}"/><circle cx="520" cy="420" r="338" fill="{sun}"/>'
        f'<path d="M{wv(468)}L{wv(512, rev=True)}Z" fill="{t}"/><path d="M{wv(546, 11, 220, 1.0)}" fill="none" stroke="{t}" stroke-width="14"/>'
        f'<ellipse cx="610" cy="806" rx="300" ry="22" fill="{k}"/><g transform="translate(548 722) rotate(17) scale(.98)">{buoy((k, w, r))}</g>{ground}{cracks}</g>')

def main():
    os.makedirs(ICONS, exist_ok=True); os.makedirs(UI, exist_ok=True)
    for name, col in (("logo", PAL["salt"]), ("logo_ink", PAL["ink"])):
        svg, H = wordmark(col); a = pk.chrome_svg(svg, 2400, H, os.path.join(pk.WORK, name + ".png"), scale=2)
        rgb = pk.rgb(col); al = Image.fromarray((a[..., 3] * 255).astype(np.uint8)).resize((2400, H), Image.LANCZOS)
        im = Image.new("RGBA", (2400, H), tuple(int(round(v * 255)) for v in rgb) + (0,)); im.putalpha(al); im.save(os.path.join(UI, name + ".png"), optimize=True)
        if name == "logo": open(os.path.join(HERE, "logo.svg"), "w").write(svg)
    flat = emblem((PAL["rust"], PAL["salt"], PAL["ink"], PAL["salt"], PAL["rust"], PAL["tide"]))
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024"><title>Ebbfall</title>{flat}</svg>'
    open(os.path.join(HERE, "logo_mark.svg"), "w").write(svg); open(os.path.join(pk.ROOT, "assets/icon.svg"), "w").write(svg)
    # the printed version: same shapes as plates, then through the press
    S = lambda k=0, a=0, b=0: "rgb(%d,%d,%d)" % (k * 255, a * 255, b * 255)
    plates = emblem((S(0, 1), S(), S(1), S(), S(0, 1), S(0, 0, 1)), rx=0)
    grad = f'<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{S(.42, 1)}"/><stop offset=".55" stop-color="{S(0, 1)}"/></linearGradient><linearGradient id="h" x1="0" y1="0" x2="0" y2="1"><stop offset="0.35" stop-color="{S()}"/><stop offset="1" stop-color="{S(0, .62)}"/></linearGradient></defs>'
    plates = grad + plates.replace(f'V1044H-20Z" fill="{S()}"', f'V1044H-20Z" fill="{S(0, .16)}"').replace(f'<rect width="1024" height="1024" fill="{S(0, 1)}"/>', '<rect width="1024" height="1024" fill="url(#g)"/>').replace(f'r="338" fill="{S()}"', 'r="338" fill="url(#h)"')
    a = pk.chrome_svg(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="1024" height="1024">{plates}</svg>', 1024, 1024, os.path.join(pk.WORK, "mark_sep.png"), scale=2)
    m = pk.chrome_svg('<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024"><rect width="1024" height="1024" rx="200"/></svg>', 1024, 1024, os.path.join(pk.WORK, "mark_a.png"), scale=2)[..., 3]
    im = pk.press(a[..., :3] * a[..., 3:], ("ink", "rust", "tide"), seed=41, pitch=15, reg=((0, 0), (4.5, -3), (-4, 4)), alpha=m).resize((1024, 1024), Image.LANCZOS)
    im.save(os.path.join(ICONS, "app_icon.png"), optimize=True); im.resize((512, 512), Image.LANCZOS).save(os.path.join(UI, "logo_mark.png"), optimize=True)
    small = pk.chrome_svg(svg.replace("<svg ", '<svg width="1024" height="1024" ', 1), 1024, 1024, os.path.join(pk.WORK, "mark_flat.png")); small = Image.fromarray((small * 255 + .5).astype(np.uint8))
    for s in (256, 64): small.resize((s, s), Image.LANCZOS).save(os.path.join(HERE, f"favicon_{s}.png"), optimize=True)

if __name__ == "__main__": main(); print("logo done")
