"""The chart of the Meridin Basin: draws the printed sheet and works out the ground under it.

python3 art-src/ui-shore/chart.py <outdir>     -> map.png (ink on paper, twice the size of the screen) and ground.npy (height of every point, 0..1)

The ground is what the game floods: the sea on the campaign page is real water that stands wherever the ground is lower than the tide. Sites are in the
units of a 1920 x 1080 page, from its top left; the sheet is 2580 wide so that wide screens see more of it. Keep SITES in step with ChartSites in CampaignScreen.cs.
"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W, H, S = 2580, 1080, 2; OX = (W - 1920) // 2
SITES = [(240, 838), (486, 676), (762, 800), (1006, 628), (1290, 770), (1196, 462), (1496, 590), (1668, 800), (1404, 236), (1716, 300)]
LIGHT, HOME = (1044, 322), (196, 560)
LETTERS = ((1060, 520, 530, 40), (200, 150, 724, 20), (640, 110, 645, 44), (1045, 92, 716, 18), (1215, 120, 380, 20), (1530, 115, 680, 22), (1675, 120, 902, 20), (1400, 140, 138, 22), (2070, 34, 480, 260), (1165, 80, 306, 18), (1310, 80, 852, 16), (2068, 150, 925, 64), (560, 110, 940, 130), (1912, 16, 330, 150))
rng = np.random.default_rng(41); FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../game/Assets/Ebbfall/Resources/UI/Fonts/')

def blur(a, s):
    h, w = a.shape; p = int(s * 3) + 2; b = np.pad(a, p, mode='reflect'); fy = np.fft.fftfreq(b.shape[0])[:, None]; fx = np.fft.rfftfreq(b.shape[1])[None]; g = np.exp(-2 * (math.pi * s) ** 2 * (fx * fx + fy * fy)); return np.fft.irfft2(np.fft.rfft2(b) * g, s=b.shape)[p:p + h, p:p + w]
def noise(w, h, size, octaves=5, gain=0.5, seed=0):
    r = np.random.default_rng(seed); out = np.zeros((h, w)); amp = 1; tot = 0
    for o in range(octaves):
        s = size / 2 ** o
        if s < 2: break
        gw, gh = int(w / s) + 3, int(h / s) + 3; g = Image.fromarray(r.random((gh, gw)).astype(np.float32)); out += amp * np.asarray(g.resize((int(gw * s), int(gh * s)), Image.BICUBIC))[:h, :w]; tot += amp; amp *= gain
    return out / tot * 2 - 1
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def seg(X, Y, pts):
    """Distance to a polyline."""
    d = np.full(X.shape, 1e9)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]): dx, dy = bx - ax, by - ay; t = np.clip(((X - ax) * dx + (Y - ay) * dy) / (dx * dx + dy * dy), 0, 1); d = np.minimum(d, np.hypot(X - ax - t * dx, Y - ay - t * dy))
    return d
def spline(p, n=14):
    out = []
    for i in range(len(p) - 1):
        a, b, c, d = (np.array(p[max(0, min(len(p) - 1, j))], float) for j in (i - 1, i, i + 1, i + 2))
        for k in range(n): t = k / n; out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out + [tuple(p[-1])]

def ground():
    """Half-size height field: 0 the deepest trench .. 0.62 the old coast .. 1 hills."""
    w, h = W // 2, H // 2; Y, X = np.mgrid[0:h, 0:w].astype(float) * 2; x = X - OX; n1, n2, n3 = noise(w, h, 260, 6, .55, 3), noise(w, h, 90, 5, .6, 5), noise(w, h, 420, 3, .5, 8)
    # old coast: a great bay open to the east through the strait
    n4 = noise(w, h, 150, 6, .62, 9); wx, wy = 150 * n1 + 110 * n4, 130 * n1 + 120 * n4; coast = np.minimum.reduce([(Y - 30 - wy) / 420, (1046 - Y + 60 * n3 + wy * .55) / 330, (x + 290 + wx * 1.4) / 420])
    land = 1 - np.clip(coast, 0, 1); g = 0.35 + 0.13 * n1 + 0.11 * n2 + 0.03 * n4 + 0.42 * land ** 2.2
    # the land on both sides of the strait, and the ocean behind the wall
    strait = 1852 + 24 * np.sin(Y / 150); near = np.exp(-((x - strait) / 150) ** 2); mouth = np.exp(-((Y - 330) / 120) ** 2); g += near * (1 - mouth) * 0.42
    ocean = step(0, 60, x - strait - 26 + 30 * n2)
    route = spline([(60, 900)] + SITES + [(strait[150, 0], 330)]); d = seg(x, Y, route); g -= 0.30 * np.exp(-(d / 74) ** 2) * (0.75 + 0.5 * n2) + 0.12 * np.exp(-(d / 180) ** 2)
    for i, (sx, sy) in enumerate(SITES): r = np.hypot(x - sx, (Y - sy) * 1.25); g = g * (1 - np.exp(-(r / 92) ** 4)) + (0.015 + 0.05 * (r / 92)) * np.exp(-(r / 92) ** 4)
    for (sx, sy), rad, top in ((LIGHT, 76, 0.80), (HOME, 96, 0.40)): r = np.hypot(x - sx, (Y - sy) * 1.6) + 16 * n2; k = 1 - step(rad * .6, rad * 1.5, r); g = g * (1 - k) + np.maximum(g, top) * k if top > .5 else g * (1 - k) + top * k
    g = np.clip(blur(g, 1.2), 0.0, 1.0); g = g * (1 - ocean) + 0.0 * ocean; return g, ocean, strait

def lines(f, levels, width):
    gy, gx = np.gradient(f); s = np.hypot(gx, gy) + 1e-6; out = np.zeros(f.shape)
    for l in levels: out = np.maximum(out, np.clip(width - np.abs(f - l) / s, 0, 1))
    return out

def main(out):
    os.makedirs(out, exist_ok=True); g, ocean, strait = ground(); np.save(f'{out}/ground.npy', np.dstack([g, ocean]).astype(np.float32)); w, h = W * S, H * S
    up = lambda a: np.asarray(Image.fromarray(a.astype(np.float32)).resize((w, h), Image.BICUBIC)); G = up(blur(g, 2.5)); O = up(ocean); Y, X = np.mgrid[0:h, 0:w].astype(np.float32) / S; x = X - OX
    # paper
    fib = noise(w, h, 7, 3, .7, 11); blot = noise(w, h, 900, 6, .55, 12); P = np.empty((h, w, 3), np.float32); base = np.array([214, 194, 152], np.float32) / 255; P[:] = base; P *= (1 + 0.045 * fib + 0.10 * blot)[..., None]
    isl = G > 0.62; sea = step(0.60, 0.50, G) * (1 - O) + O
    def wash(mask, rgb, a): P[:] = P * (1 - (mask * a)[..., None] * (1 - np.array(rgb, np.float32)))
    uneven = 0.75 + 0.35 * noise(w, h, 300, 5, .6, 14); wash(step(0.615, 0.625, G) * (1 - O), (.86, .70, .42), .62 * uneven); wash(step(0.44, 0.40, G) * (1 - O), (.62, .80, .80), .30 * uneven); wash(step(0.30, 0.27, G) * (1 - O), (.55, .74, .78), .34 * uneven); wash(O, (.42, .62, .70), .62 * uneven)
    band = np.clip(1 - np.abs(G - 0.60) / 0.03, 0, 1) * (G < 0.62) * (1 - O); wash(band, (.50, .74, .74), .34)
    ink = np.zeros((h, w), np.float32); red = np.zeros((h, w), np.float32); wob = 0.80 + 0.30 * noise(w, h, 24, 3, .6, 15)
    coast = lines(np.where(O > .5, 0.9, G), [0.62], 3.0); ink = np.maximum(ink, coast * .95); ink = np.maximum(ink, lines(G, [0.50], 1.5) * (1 - O) * .55); dash = (np.sin((X + Y * 1.7) * 0.55) > -.1).astype(np.float32); ink = np.maximum(ink, lines(G, [0.40], 1.5) * dash * (1 - O) * .60); dot = (np.sin((X * 1.3 - Y) * 0.9) > .2).astype(np.float32); ink = np.maximum(ink, lines(G, [0.27], 1.6) * dot * (1 - O) * .7); ink = np.maximum(ink, lines(G, list(np.arange(0.66, 1.0, 0.045)), 1.2) * .42 * (1 - O))
    # hachures: short strokes down every slope of the old land
    gy, gx = np.gradient(blur(np.asarray(Image.fromarray(G).resize((w // 4, h // 4))), 2)); im = Image.new('L', (w, h), 0); d = ImageDraw.Draw(im)
    for _ in range(26000):
        px, py = rng.uniform(0, w // 4 - 1), rng.uniform(0, h // 4 - 1); i, j = int(py), int(px); gg = G[i * 4, j * 4]; s = math.hypot(gx[i, j], gy[i, j])
        if gg < 0.635 or O[i * 4, j * 4] > .1 or s < 0.0011: continue
        L = min(22, 7 + s * 2600); ux, uy = gx[i, j] / s, gy[i, j] / s; d.line([(px * 4, py * 4), (px * 4 - ux * L, py * 4 - uy * L)], fill=int(min(235, 70 + s * 42000)), width=2)
    ink = np.maximum(ink, np.asarray(im, np.float32) / 255 * .78)
    # lettering, soundings, rose, wall, borders
    im = Image.new('L', (w, h), 0); d = ImageDraw.Draw(im); rd = Image.new('L', (w, h), 0); dr = ImageDraw.Draw(rd); f = lambda n, s: ImageFont.truetype(FONT + n, int(s * S)); it, cond, num = 'Barlow-MediumItalic.ttf', 'BarlowCondensed-SemiBold.ttf', 'BarlowCondensed-SemiBold.ttf'; P2 = lambda p: ((p[0] + OX) * S, p[1] * S)
    fn = f(num, 15); pts = []
    for _ in range(6000):
        px, py = rng.uniform(-OX + 40, W - OX - 40), rng.uniform(40, H - 40)
        if any((px - a) ** 2 + (py - b) ** 2 < 43 ** 2 for a, b in pts): continue
        gg, oo = G[int(py * S), int((px + OX) * S)], O[int(py * S), int((px + OX) * S)]
        if gg > 0.57 and oo < .5: continue
        if any(abs(px - a) < b and abs(py - c) < e for a, b, c, e in LETTERS): continue
        pts.append((px, py)); v = (30 + rng.integers(0, 40)) if oo > .5 else max(1, int((0.60 - gg) * 52)); t = str(v); d.text(P2((px, py)), t, font=fn, fill=170, anchor='mm')
        if rng.random() < .3 and v < 20: bb = fn.getlength(t); d.text((P2((px, py))[0] + bb * .5 + 2, P2((px, py))[1] + 8), str(rng.integers(1, 6)), font=f(num, 10), fill=150, anchor='lm')
    def arc(text, pts, font, track, fill=245, draw=None):
        p = spline(pts, 40); L = [0]
        for a, b in zip(p, p[1:]): L.append(L[-1] + math.dist(a, b))
        fo = f(*font); tw = sum(fo.getlength(c) / S + track for c in text) - track; s = (L[-1] - tw) / 2
        for c in text:
            cw = fo.getlength(c) / S; m = s + cw / 2; k = next((i for i in range(len(L) - 1) if L[i + 1] >= m), len(L) - 2); t = (m - L[k]) / max(1e-6, L[k + 1] - L[k]); ax, ay = p[k][0] + (p[k + 1][0] - p[k][0]) * t, p[k][1] + (p[k + 1][1] - p[k][1]) * t; ang = math.degrees(math.atan2(p[k + 1][1] - p[k][1], p[k + 1][0] - p[k][0]))
            g_ = Image.new('L', (int(cw * S * 2 + 60), int(font[1] * S * 2.2)), 0); ImageDraw.Draw(g_).text((g_.width / 2, g_.height / 2), c, font=fo, fill=fill, anchor='mm'); g_ = g_.rotate(-ang, Image.BICUBIC); q = P2((ax, ay)); (draw or im).paste(255, (int(q[0] - g_.width / 2), int(q[1] - g_.height / 2)), g_); s += cw + track
    arc('MERIDIN  BASIN', [(560, 560), (900, 520), (1250, 560), (1560, 470)], (it, 60), 30, 185); arc('SCOUR FLATS', [(60, 720), (200, 716), (340, 752)], (it, 26), 6); arc('Meridin Causeway', [(540, 600), (640, 640), (740, 700)], (it, 20), 2); arc('PILINGS', [(960, 720), (1060, 722), (1130, 700)], (it, 26), 5); arc('The Bedrock Cut', [(1100, 380), (1230, 372), (1330, 396)], (it, 21), 3); arc('Pumping Canyons', [(1420, 680), (1540, 690), (1640, 664)], (it, 22), 3); arc('SILL WORKS', [(1560, 900), (1680, 910), (1790, 890)], (it, 24), 5); arc('Sexton Ridge', [(1260, 150), (1400, 128), (1540, 150)], (it, 26), 4); arc('SILL STRAIT', [(1800, 500), (1815, 590), (1800, 690)], (it, 26), 6); arc('THE OCEAN', [(2060, 240), (2090, 480), (2050, 760)], (it, 46), 26, 190); arc("Corrigal's Light", [(1090, 300), (1160, 312), (1240, 300)], (it, 19), 2); arc('The Weeping Stairs', [(-220, 300), (-150, 420), (-170, 560)], (it, 26), 5); arc('Station Nine', [(1230, 850), (1310, 858), (1390, 846)], (it, 20), 2)
    cx, cy, R = 560, 946, 92; c0 = P2((cx, cy))
    for r_, w_ in ((R, 3), (R * .94, 1), (R * .62, 2)): d.ellipse([c0[0] - r_ * S, c0[1] - r_ * S, c0[0] + r_ * S, c0[1] + r_ * S], outline=220, width=w_)
    for a in range(0, 360, 5): r0 = R * (.94 if a % 10 else .88); d.line([(c0[0] + r0 * S * math.sin(math.radians(a)), c0[1] - r0 * S * math.cos(math.radians(a))), (c0[0] + R * S * math.sin(math.radians(a)), c0[1] - R * S * math.cos(math.radians(a)))], fill=200, width=2)
    for k, (a0, l) in enumerate([(a, R * 1.10 if a % 90 == 0 else R * .72 if a % 45 == 0 else R * .46) for a in range(0, 360, 45)] ):
        for sd in (-1, 1): t = math.radians(a0); b_ = math.radians(a0 + sd * 45); tip = (c0[0] + l * S * math.sin(t), c0[1] - l * S * math.cos(t)); sh = (c0[0] + R * .17 * S * math.sin(b_), c0[1] - R * .17 * S * math.cos(b_)); d.polygon([c0, sh, tip], outline=230, fill=220 if sd > 0 else 0)
    d.text((c0[0], c0[1] - (R * 1.10 + 17) * S), 'N', font=f('BigShouldersDisplay-Bold.ttf', 30), fill=230, anchor='mm')
    for a in np.arange(0, 360, 22.5): t = math.radians(a); d.line([(c0[0] + R * 1.25 * S * math.sin(t), c0[1] - R * 1.25 * S * math.cos(t)), (c0[0] + 5200 * math.sin(t), c0[1] - 5200 * math.cos(t))], fill=46, width=1)
    gate = [(strait[int(y / 2), 0] + 10, y) for y in range(196, 470, 6)]; dr.line([P2(p) for p in gate], fill=255, width=13)
    for i in range(0, len(gate), 5): a = P2(gate[i]); dr.rectangle([a[0] - 22, a[1] - 11, a[0] + 22, a[1] + 11], fill=255)
    arc('CORDON GATES', [(1912, 190), (1918, 330), (1912, 480)], (cond, 22), 5, 255, rd)
    x0, y0, x1, y1 = 44, 34, W - 44, H - 34
    for k, w_ in ((0, 5), (7, 1), (18, 1), (24, 3)): d.rectangle([(x0 + k) * S, (y0 + k) * S, (x1 - k) * S, (y1 - k) * S], outline=230, width=w_)
    for i, xx in enumerate(np.arange(x0 + 24, x1 - 24, 40)):
        if i % 2: d.rectangle([xx * S, (y0 + 8) * S, min(x1 - 24, xx + 40) * S, (y0 + 17) * S], fill=210); d.rectangle([xx * S, (y1 - 17) * S, min(x1 - 24, xx + 40) * S, (y1 - 8) * S], fill=210)
    for i, yy in enumerate(np.arange(y0 + 24, y1 - 24, 40)):
        if i % 2: d.rectangle([(x0 + 8) * S, yy * S, (x0 + 17) * S, min(y1 - 24, yy + 40) * S], fill=210); d.rectangle([(x1 - 17) * S, yy * S, (x1 - 8) * S, min(y1 - 24, yy + 40) * S], fill=210)
    tx = 2068; d.text(P2((tx, 880)), 'MERIDIN BASIN', font=f('BigShouldersDisplay-Bold.ttf', 40), fill=240, anchor='mm'); d.text(P2((tx, 914)), 'and the approaches to Sill Strait', font=f(it, 18), fill=210, anchor='mm'); d.text(P2((tx, 944)), 'Soundings in fathoms', font=f(it, 16), fill=200, anchor='mm'); d.text(P2((tx, 968)), 'as they were before the Ebb', font=f(it, 16), fill=200, anchor='mm')
    d.text(P2((-190, 110)), 'Plate 41', font=f(it, 20), fill=200, anchor='mm')
    T = np.asarray(im, np.float32) / 255; ink = np.maximum(ink, T * .92); red = np.asarray(rd, np.float32) / 255
    # handled for forty years: rings, thumb marks, folds rubbed white, ink worn off
    wear = np.clip(0.62 + 0.75 * noise(w, h, 130, 6, .62, 21) + .2 * fib, .18, 1); ink *= wear * wob; red *= np.clip(wear * 1.3, 0, 1); P = P * (1 - ink[..., None] * (1 - np.array([.13, .12, .12], np.float32))); P = P * (1 - red[..., None] * .86 * (1 - np.array([.62, .16, .10], np.float32)))
    stain = np.zeros((h, w), np.float32)
    for (sx, sy, r, a) in ((1110, 930, 74, .5), (1900, 560, 80, .42), (-150, 800, 78, .45), (2110, 160, 82, .4)): q = np.hypot(x - sx, Y - sy) + 5 * noise(w, h, 60, 3, .5, int(r)); stain = np.maximum(stain, a * (np.exp(-((q - r) / 3.4) ** 2) * (0.5 + .5 * np.sin(np.arctan2(Y - sy, x - sx) * 1.0 + r)) + .10 * (q < r)))
    big = step(.10, .5, noise(w, h, 620, 6, .6, 31)); stain = np.maximum(stain, big * .13); edge = np.minimum(np.minimum(X, W - X), np.minimum(Y, H - Y)); stain = np.maximum(stain, .42 * np.exp(-edge / 46) * (.8 + .5 * blot)); P = P * (1 - stain[..., None] * (1 - np.array([.64, .46, .27], np.float32)))
    for fx in [W * i / 6 for i in range(1, 6)]: P = P * (1 - .10 * np.exp(-((X - fx) / 2.0) ** 2))[..., None] + (.10 * np.exp(-((X - fx - 3) / 2.5) ** 2) * np.clip(.4 + noise(w, h, 40, 3, .6, 33), 0, 1))[..., None]
    for fy in (H / 2,): P = P * (1 - .10 * np.exp(-((Y - fy) / 2.0) ** 2))[..., None] + (.10 * np.exp(-((Y - fy - 3) / 2.5) ** 2) * np.clip(.4 + noise(w, h, 40, 3, .6, 34), 0, 1))[..., None]
    Image.fromarray((np.clip(P, 0, 1) * 255).astype(np.uint8)).save(f'{out}/map.png'); Image.fromarray((g * 255).astype(np.uint8)).save(f'{out}/ground.png')
if __name__ == '__main__': main(sys.argv[1])
