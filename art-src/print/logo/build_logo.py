#!/usr/bin/env python3
"""EBBFALL logotype and bell-buoy emblem. Everything is drawn here: no typeface is involved.

The letters are hull-plate stencils: one slab stem, one slit, then the arms. A single tide line runs through the
whole word two thirds of the way down. Above it the letters stand; below it they are only a reflection, broken into
slices that slide a little further with depth.

The plates are then painted and rusted (plate_maps), lit as real geometry in Blender (logo_render.py) and set in the water
(waterline). usage: build_logo.py [--draft] [--word] [--mark]; a draft goes to .work/gportraits/logo.
Writes logo.png, logo_ink.png, logo_mark.png next to this script (the game letters its title itself). assets/icon.svg, app_icon.png and the favicons are left alone."""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "portraits"))
import printkit as pk
from printkit import PAL
UI = HERE; ICONS = os.path.join(pk.ROOT, "game/Assets/Ebbfall/Icons")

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

# ------------------------------------------------------------------------------------------------ paint, primer, rust
sys.path.insert(0, os.path.join(HERE, "..", "icons"))
import wear
from wear import ss, field, blur, sample, chips
TMP = os.path.join(pk.ROOT, ".work/gportraits/logo"); BLENDER = os.environ.get("BLENDER", "blender")
def hx(h): return pk.rgb(h).astype(float)
def lerp(a, b, t): return a + (b - a) * t[..., None]
def streaks(src, decay, rng, wl=7):
    """Whatever is loose runs down: a one-sided vertical trail, uneven from column to column."""
    h, w = src.shape; out = np.zeros_like(src); d = decay ** (1 + 1.8 * np.clip(field((4, w), wl, rng, 3)[1] * .5 + .5, 0, 2)); cur = np.zeros(w)
    for y in range(h): cur = np.maximum(cur * d, src[y]); out[y] = cur
    return blur(out, .9)

def plate_maps(mask, coat, rng, k, floor, rivets=(), loss=0.0, dents=1.0, guard=()):
    """mask: plate coverage; coat: painted colour image. Three nested layers: paint, red lead under it, rusted steel under that."""
    sh = mask.shape; y, x = np.mgrid[0:sh[0], 0:sh[1]].astype(np.float32); near = 1 - ss(blur(mask, 5 * k), .55, .97); wide = 1 - ss(blur(mask, 16 * k), .5, 1); low = ss(y / k, floor - 150, floor)
    n = field(sh, 150 * k, rng, 7, .66); n = .84 * n + .95 * (chips(sh, 11 * k, rng) - .5) + .55 * (chips(sh, 4.5 * k, rng) - .5) + .22 * field(sh, 260 * k, rng, 1); t = 1.62 - loss - .95 * near - .35 * wide - .45 * low
    for X, Y, r in rivets: t -= .55 * np.exp(-(np.hypot(x - X * k, y - Y * k) / (r * k * 1.5)) ** 2)
    for X, Y, r in guard: t += 1.1 * np.exp(-(np.hypot(x - X * k, y - Y * k) / (r * k)) ** 4)
    bare = ss(n - t, 0, .05); step = .30 + .16 * field(sh, 40 * k, rng, 3); steel = ss(n - t - step, 0, .06)
    g1, g2, g3 = field(sh, 90 * k, rng, 5), field(sh, 14 * k, rng, 5, .7), field(sh, 3 * k, rng, 3); rain = field((sh[0] // 24 + 2, sh[1]), 9 * k, rng, 3); rain = sample(rain, y / 24, x)
    paint = coat * (1 - .20 * ss(g1, -.3, 2.2) - .10 * ss(g2, .2, 2.4) - .16 * ss(rain, .5, 2.4) - .25 * wide * ss(g2, -.6, 1.6))[..., None]; paint = lerp(paint, paint * .6 + .4 * hx("#A79F8E") * paint.mean(-1, keepdims=True) ** .5, .5 * ss(-g2, .8, 2))
    lead = lerp(np.broadcast_to(hx("#7C3A28"), coat.shape), hx("#54291F"), ss(g2, -.8, 1.6)); lead = lerp(lead, hx("#96644A"), .5 * ss(g3 + g1 * .5, .8, 2.2)); rust = lerp(np.broadcast_to(hx("#3B2A22"), coat.shape), hx("#6B3A22"), ss(g2, -.5, 1.2)); rust = lerp(rust, hx("#93603A"), .8 * ss(g3 * .7 + g2 * .6, .9, 2)); worn = ss(field(sh, 30 * k, rng, 4), .5, 1.2); rust = lerp(rust, hx("#6A6964"), worn * .75)
    run = streaks(steel * mask * ss(g2, -.9, .8), .5 ** (1 / (46 * k)), rng, 8 * k); long = streaks(steel * mask * (chips(sh, 6 * k, rng) < .16), .5 ** (1 / (120 * k)), rng, 5 * k); stain = np.clip(run * .42 + long * .62, 0, .85) * (1 - .5 * bare)
    c = lerp(paint, lead, bare); c = lerp(c, rust, steel); c = lerp(c, c * hx("#8E6446") * 1.35 + .05 * hx("#5A3A26"), stain)
    weed = ss(y / k + 12 * field(sh, 60 * k, rng, 3) + 5 * g3, floor - 62, floor - 14); c = lerp(c, hx("#2C3530") * (.75 + .25 * ss(g2, -1, 1))[..., None], weed * np.where(y / k > floor + 14, .10, .72)); salt = ss(field(sh, 10 * k, rng, 4), 1.0, 1.7) * np.exp(-((y / k - (floor - 66) - 9 * field(sh, 110 * k, rng, 2)) / 15) ** 2); c = lerp(c, hx("#C9C1B0"), salt * .7)
    sc = wear.scratch(sh, rng, 16, 1.5, k) * ss(g1, -.8, .6); c = lerp(c, hx("#5C4C42"), sc * .6); edge_hi = ss(1 - blur(mask, 2.2 * k), .15, .45) * ss(g2, -.4, .7); c = lerp(c, hx("#6E6962"), edge_hi * .6)
    rough = .62 - .06 * g2 * .5 + .16 * bare + .10 * steel - .30 * worn * steel - .12 * weed; metal = np.clip(worn * steel * .85 + edge_hi * .5, 0, 1)
    height = .50 + .050 * dents * field(sh, 120 * k, rng, 2) + .006 * dents * field(sh, 42 * k, rng, 2) - .085 * bare - .050 * steel + .020 * g2 * (.05 + steel) + .010 * g3 * (.07 + 1.6 * steel) - .05 * sc; curl = np.clip(blur(bare, 2.2 * k) - bare, 0, 1) * (1 - bare); height += .085 * curl      # paint lifts along the flaked edge
    return np.clip(c, 0, 1), np.stack([np.clip(rough, .12, .95), metal, np.clip(height, 0, 1)], -1)

def put(a, p): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(p); return p
def job(name, size, plates, rivets, maps, **kw): return dict(name=name, size=size, plates=plates, rivets=rivets, colour=put(maps[0], f"{TMP}/{name}_c.png"), data=put(maps[1], f"{TMP}/{name}_d.png"), out=f"{TMP}/{name}_lit.png", **kw)
def light(jobs):
    f = f"{TMP}/jobs.json"; json.dump(jobs, open(f, "w")); r = subprocess.run([BLENDER, "-b", "--python-exit-code", "1", "--python", os.path.join(HERE, "logo_render.py"), "--", f], capture_output=True, text=True)
    if r.returncode: print(r.stdout[-3000:], r.stderr[-2000:]); raise SystemExit("render failed")
    return [np.asarray(Image.open(j["out"]).convert("RGBA")).astype(float) / 255 for j in jobs]

# ------------------------------------------------------------------------------------------------ the word
def layout():
    """Letters standing straight, in output pixels: [(outlines, rivets)], waterline, foot of the letters."""
    gap = 46; x = 0; word = []; kern = {("F", "A"): -34, ("A", "L"): -6, ("B", "F"): 2, ("L", "L"): -4, ("E", "B"): -2}; seq = [("E", E), ("B", B), ("B", B), ("F", F), ("A", A), ("L", Lc), ("L", Lc)]
    for i, (n, fn) in enumerate(seq): d, w = fn(); word.append((n, x, d)); x += w + gap + (kern.get((n, seq[i + 1][0]), 0) if i < 6 else 0)
    k = 2240 / (x - gap); ox, oy = 80, 40; plates, rivets = [], []
    for n, px, d in word:
        plates += [[[(ox + (px + a) * k, oy + b * k) for a, b in q]] for q in flatten(d, 6)]
        at = [(22, 46), (86, 24), (22, 140), (86, 140), (22, 236), (86, 236), (22, 332), (86, 332), (22, 430), (86, 430)] if n != "A" else [(140, 24), (197, 24), (96, 170), (241, 170), (80, 300), (257, 300), (62, 400), (275, 400)]
        a = ST + SL; at += dict(E=[(a + 20, 22), (250, 22), (a + 20, 228), (222, 228), (a + 20, 346)], B=[(a + 20, 22), (a + 20, 346), (a + 168, 340), (a + 152, 84)], F=[(a + 20, 22), (244, 22), (a + 20, 228), (218, 228)], A=[], L=[(a + 20, 346), (250, 346)])[n]
        rivets += [(ox + (px + u) * k, oy + v * k, 8.5) for u, v in at]
    return plates, rivets, oy + TIDE * k, k

def word_render(coats, draft=False):
    plates, rivets, T, k = layout(); H = wordmark("#fff")[1]; s = 2; dd = "".join("M" + "L".join("%.2f %.2f" % p for p in pl[0]) + "Z" for pl in plates)
    m = pk.chrome_svg(f'<svg xmlns="http://www.w3.org/2000/svg" width="2400" height="{H}"><path d="{dd}" fill="#fff"/></svg>', 2400, H, os.path.join(pk.WORK, "plates.png"), scale=s)[..., 3].astype(float)
    jobs = [job(n, (2400, H), [(p, 30, 3.2) for p in plates], rivets, plate_maps(m, np.broadcast_to(hx(c), m.shape + (3,)), np.random.default_rng(31), s, T - 14, rivets, loss), samples=32 if draft else 160, scale=1 if draft else 2, relief=26, **kw) for n, c, loss, kw in coats]
    return light(jobs), T, H

def waterline(img, T, H, ink, out):
    """Above the tide the lit plates; below it the same plates seen as a broken reflection."""
    s = img.shape[1] // 2400; rgb, a = img[..., :3], img[..., 3:]; rgb = rgb / np.maximum(a, 1e-3) * (a > .02)
    for _ in range(5):                                                                                # let colour bleed outwards so warped edges never pick up black
        e = np.stack([blur(a[..., 0] * rgb[..., i], 3 * s) for i in range(3)], -1) / np.maximum(blur(a[..., 0], 3 * s), 1e-4)[..., None]; rgb = np.where(a > .6, rgb, e); a = np.maximum(a, (blur(a[..., 0], 3 * s) > .02)[..., None] * 1.0)
    mask = pk.chrome_svg(wordmark("#fff")[0], 2400, H, os.path.join(pk.WORK, "word.png"), scale=s)[..., 3].astype(float); y, x = np.mgrid[0:H * s, 0:2400 * s].astype(np.float32) / s; rng = np.random.default_rng(8); sh = mask.shape
    q = np.clip(y - T, 0, None); D = q - 5 * np.sin(x / 70 + 1) * np.minimum(1, q / 150); sx = x - (11 * np.minimum(1, D / 130) + 3 * np.minimum(1, D / 20)) * np.sin(D / 13 + x / 260 + .6); sy = T + np.maximum(D, 0) / 1.2
    sunk = np.stack([sample(blur(rgb[..., i], 1.6 * s), np.minimum(sy, T + 150) * s, sx * s) for i in range(3)], -1); grey = sunk.mean(-1, keepdims=True); glint = np.clip(mask - sample(mask, (y - 2.6) * s, x * s), 0, 1) * (y > T + 22); swell = .5 + .5 * np.sin(D / 6.5 + x / 130 + 1.4 * field(sh, 120 * s, rng, 2))
    wet = (sunk * .55 + grey * .45) * np.array([.70, .755, .765]) * (1.00 - .30 * ss(q, 10, 190))[..., None] * (.80 + .34 * swell)[..., None]; wet = lerp(wet, hx(ink["glint"]), glint * .62)
    up = rgb * (1 - .42 * ss(y, T - 58, T - 12))[..., None]; below = (y > T + 3)[..., None]; c = np.where(below, wet, up)
    foam = ss(field(sh, 26 * s, rng, 4), -1.7, -.6); line = pk.chrome_svg(f'<svg xmlns="http://www.w3.org/2000/svg" width="2400" height="{H}"><path d="M{wave(T + 3, 5, 430, .4, 8, 2392)}" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round"/></svg>', 2400, H, os.path.join(pk.WORK, "line.png"), scale=s)[..., 3].astype(float)
    c = lerp(c, hx(ink["foam"]) * (.90 + .10 * field(sh, 40 * s, rng, 3).clip(-1, 1))[..., None], np.clip(line * 1.6, 0, 1)); edge = wear.stencil(mask, 5, s, amount=0, edge=.75); al = np.where(line > .02, np.maximum(line * (.45 + .55 * foam), edge * (line < .5)), edge); al = np.where(below[..., 0], al * (1 - .16 * ss(q, 60, 190)), al)
    f = lambda z: z.reshape(H, s, 2400, s, -1).mean((1, 3)); A_ = f(al)[..., 0]; C_ = f(c * al[..., None]) / np.maximum(A_, 1e-4)[..., None]; Image.fromarray((np.clip(np.dstack([C_, A_]), 0, 1) * 255 + .5).astype(np.uint8)).save(out, optimize=True)

# ------------------------------------------------------------------------------------------------ the mark: painted on a pressed plate
def rrect(x0, y0, x1, y1, r, n=20): return [(cx + r * math.cos(a), cy + r * math.sin(a)) for cx, cy, o in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)) for a in [math.radians(o + 90 * i / n) for i in range(n + 1)]]
def mark_job(draft=False):
    s = 2; rng = np.random.default_rng(77); flat = emblem(("#6C3426", "#B9AF9A", "#1C2125", "#A79E8A", "#783B2A", "#3A5551"), rx=0); a = pk.chrome_svg(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="1024" height="1024">{flat}</svg>', 1024, 1024, os.path.join(pk.WORK, "mark_coat.png"), scale=s)[..., :3].astype(float); sh = a.shape[:2]
    y, x = np.mgrid[0:sh[0], 0:sh[1]].astype(np.float32); wy, wx = (field(sh, 70, rng, 3) * 2.2 for _ in range(2)); a = np.stack([sample(a[..., i], y + wy, x + wx) for i in range(3)], -1); m = pk.chrome_svg('<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024"><rect width="1024" height="1024" rx="200"/></svg>', 1024, 1024, os.path.join(pk.WORK, "mark_a.png"), scale=s)[..., 3].astype(float)
    bolts = [(u, v, 21) for u in (104, 920) for v in (104, 920)]; c, d = plate_maps(m, a, rng, s, 1180, bolts, .10, .8, guard=((605, 480, 120), (690, 250, 110))); d[..., 2] = np.clip(d[..., 2] + .06 * ss(1 - blur(m, 14 * s), .015, .05), 0, 1)      # pressed rim
    return job("mark", (1024, 1024), [([rrect(0, 0, 1024, 1024, 200)], 40, 9)], bolts, (c, d), samples=32 if draft else 160, scale=1 if draft else 1.5, relief=26)

def main():
    draft = "--draft" in sys.argv; os.makedirs(TMP, exist_ok=True); out = TMP if draft else UI
    for name, col in (("logo", PAL["salt"]),): open(os.path.join(HERE, "logo.svg"), "w").write(wordmark(col)[0])
    flat = emblem((PAL["rust"], PAL["salt"], PAL["ink"], PAL["salt"], PAL["rust"], PAL["tide"])); open(os.path.join(HERE, "logo_mark.svg"), "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024"><title>Ebbfall</title>{flat}</svg>')
    if "--mark" not in sys.argv:
        (a, b), T, H = word_render((("logo", "#C6BCA6", 0.0, {}), ("logo_ink", "#1D262C", -.15, {})), draft); waterline(a, T, H, dict(glint="#D8D0BE", foam="#DDD5C4"), f"{out}/logo.png"); waterline(b, T, H, dict(glint="#6E7C80", foam="#2A343A"), f"{out}/logo_ink.png")
    if "--word" not in sys.argv:
        a, = light([mark_job(draft)]); im = Image.fromarray((a * 255 + .5).astype(np.uint8)).resize((512, 512), Image.LANCZOS); im.save(f"{out}/logo_mark.png", optimize=True)

if __name__ == "__main__": main(); print("logo done")
