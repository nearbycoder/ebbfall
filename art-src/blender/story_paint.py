"""Flat things that need drawing rather than modelling: the tide chart on the table, the sea behind the Comptroller's window. Plain Python.

    .work/film/venv/bin/python art-src/blender/story_paint.py chart | seaglass          -> .work/film/tex/<name>.png"""
import os, sys, math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage as ni
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); TEX = ROOT + '/.work/film/tex'; FONTS = ROOT + '/game/Assets/Ebbfall/Resources/UI/Fonts/'
def noise(h, w, cell, seed, o=6, gain=.55, ax=1.0):
    r = np.random.default_rng(seed); t = np.zeros((h, w), np.float32); a = 1.0; n = 0
    for i in range(o):
        c = cell / 2 ** i; g = r.normal(0, 1, (int(h / c) + 5, int(w / (c * ax)) + 5)).astype(np.float32); yy = np.arange(h) / c + 1; xx = np.arange(w) / (c * ax) + 1; t += a * ni.map_coordinates(g, np.meshgrid(yy, xx, indexing='ij'), order=2 if c > 8 else 1, mode='nearest'); n += a * a; a *= gain
        if c < 2: break
    return t / math.sqrt(n)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, m): m = m[..., None] if m.ndim == 2 else m; return a * (1 - m) + np.asarray(b, np.float32) * m
def save(im, name): os.makedirs(TEX, exist_ok=True); Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{TEX}/{name}.png'); print('PAINT', name, im.shape)

def seaglass():
    W, H = 1620, 2530; y, x = np.mgrid[0:H, 0:W].astype(np.float32); u = x / W; wl = .205 * H + 9 * np.sin(x / 190 + .5) + 5 * np.sin(x / 71 + 2) + 3 * noise(H, W, 60, 3, 3)[0][None]; d = (y - wl) / H
    sky = np.stack([np.full((H, W), v, np.float32) for v in (.74, .79, .80)], -1) * (1 + .13 * noise(H, W, 420, 5, 6, ax=2.2))[..., None] * (1 - .25 * ss(.1, 0, y / H))[..., None]
    k = np.exp(-np.maximum(d, 0) * np.array([7.2, 4.1, 4.7])[:, None, None]).transpose(1, 2, 0); water = k * np.array([.40, .58, .50]) * .95; s = (x + .42 * y) ; shaft = np.zeros((H, W), np.float32); r = np.random.default_rng(4); g = r.normal(0, 1, 400); xs = np.arange(400)
    for c, a in ((150, 1.0), (62, .7), (27, .4)): shaft += a * np.interp((x + (.30 + .18 * (u - .5)) * y * 1.0) / c, xs, np.roll(g, int(c)))
    shaft = np.clip(.5 + .42 * shaft, 0, 2.2); water *= (1 + (shaft - .6) * .75 * np.exp(-np.maximum(d, 0) * 2.6))[..., None]; water *= (1 + .16 * noise(H, W, 300, 8, 6))[..., None]; glare = np.exp(-((u - .56) / .30) ** 2) * np.exp(-np.maximum(d, 0) * 4.5); water += glare[..., None] * np.array([.20, .32, .28])
    water += np.array([.010, .020, .019])                                  # what the deep gives back
    im = Image.new('L', (W, H), 0); D = ImageDraw.Draw(im)                 # weed along the foot, a shoal, the piles of a drowned jetty
    for px, pw in ((250, 46), (505, 38), (1390, 52)): D.polygon([(px - pw / 2, int(.205 * H)), (px + pw / 2, int(.205 * H)), (px + pw / 2 + 12, H), (px - pw / 2 - 8, H)], fill=150)
    D.line([(250, 900), (505, 1500)], fill=120, width=20); D.line([(505, 860), (250, 1480)], fill=110, width=20)
    im = im.filter(ImageFilter.GaussianBlur(9)); D = ImageDraw.Draw(im)
    for i in range(46):
        px = r.choice([r.uniform(0, 560), r.uniform(1050, W)]); L = r.uniform(380, 1250) * (1 if px < 600 else .75); n = 60; ph, am = r.uniform(0, 6), r.uniform(12, 46); P = [(px + am * math.sin(q / n * 5 + ph) * (q / n) + 50 * (q / n) ** 2, H - L * q / n) for q in range(n + 1)]; wd = r.uniform(5, 15)
        for q in range(n): D.line([P[q], P[q + 1]], fill=int(120 + 70 * r.random()), width=max(1, int(wd * (1 - .7 * q / n))))
        for q in range(4, n, 3): s_ = 1 if (q // 3) % 2 else -1; l = r.uniform(26, 64) * (1 - .5 * q / n); a = P[q]; D.polygon([a, (a[0] + s_ * l * .5, a[1] - l * .42), (a[0] + s_ * l, a[1] - l * .30), (a[0] + s_ * l * .45, a[1] - l * .06)], fill=int(120 + 80 * r.random()))
    for i in range(120):
        a = r.normal(0, 1, 2); cx, cy = 1010 + a[0] * 150 + a[1] * 60, 1130 + a[1] * 62 - a[0] * 22; l = r.uniform(11, 26); t = r.normal(-.14, .12); c, s_ = math.cos(t), math.sin(t); Q = [(-1, 0), (-.3, -.22), (.5, -.16), (.8, 0), (1.15, -.22), (1.15, .22), (.8, 0), (.5, .16), (-.3, .22)]; D.polygon([(cx + (p * c - q * s_) * l, cy + (p * s_ + q * c) * l) for p, q in Q], fill=int(r.uniform(120, 235)))
    m = np.asarray(im.filter(ImageFilter.GaussianBlur(4.5)), np.float32) / 255; water = water * (1 - m[..., None] * .80) + m[..., None] * np.array([.004, .012, .011])
    sn = np.zeros((H, W), np.float32); n = 2600; np.add.at(sn, (r.integers(0, H, n), r.integers(0, W, n)), r.random(n) ** 3); sn = ni.gaussian_filter(sn, 1.6) * 9 + ni.gaussian_filter(np.roll(sn, 331, 1), 4.5) * 26; water += (sn * np.exp(-np.maximum(d, 0) * 1.6))[..., None] * np.array([.35, .5, .44])
    under = ss(0, -.004, d); edge = np.exp(-((d * H - 5) / 5.0) ** 2); out = water * (1 - under[..., None]) + sky * under[..., None]; out += edge[..., None] * np.array([.42, .46, .44]) * (.6 + .5 * noise(H, W, 46, 9, 4))[..., None]; under2 = np.exp(-np.maximum(d, 0) * 46) * (d > 0); out += under2[..., None] * np.array([.10, .17, .15]) * (1 + .9 * noise(H, W, 40, 12, 4, ax=3))[..., None]
    runs = np.clip(noise(H, W, 44, 15, 5, ax=.12) - .7, 0, 1) * ss(.0, .5, y / H) * .10; out = out * (1 + runs[..., None] * .5) * (1 - .12 * np.clip(noise(H, W, 260, 16, 6), 0, 1))[..., None]          # old runs and smears on the glass
    save(np.clip(out, 0, 1) ** (1 / 2.2), 'seaglass')

def chart():
    W, H = 4800, 3300; r = np.random.default_rng(11); f = lambda n, s: ImageFont.truetype(FONTS + n + '.ttf', s); sz = (H // 2, W // 2); up = lambda a: np.asarray(Image.fromarray(a.astype(np.float32)).resize((W, H), Image.BICUBIC))
    z = up(noise(*sz, 620, 21, 7, .5)) * 10; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); z = z + (xx / W - .42) * -26 + 6 * np.sin(yy / H * 4) ; p = np.full((H, W, 3), (.800, .735, .600), np.float32); land = ss(4.5, 5.0, z); p = mix(p, (.735, .640, .450), land * .9); shal = ss(-2, 4.5, z) * (1 - land); p = mix(p, (.640, .670, .590), shal * .75)
    gx, gy = np.gradient(z); sl = np.hypot(gx, gy) + 1e-6; ln = lambda st, w: np.clip(w - np.abs((z / st + .5) % 1 - .5) * st / sl, 0, 1); ink = np.array([.235, .265, .300]); p = mix(p, ink, ln(1.5, 1.6) * .50 * (1 - land * .5)); p = mix(p, ink, ln(7.5, 3.2) * .72); p = mix(p, (.20, .17, .14), np.clip(3.4 - np.abs(z - 4.75) / sl, 0, 1) * .95)
    im = Image.fromarray((p * 255).astype(np.uint8)); D = ImageDraw.Draw(im, 'RGBA'); I = (48, 46, 50, 225); m = 130
    for i in range(1, 12): x = m + (W - 2 * m) * i / 12; D.line([(x, m), (x, H - m)], fill=(60, 58, 60, 70), width=2)
    for i in range(1, 8): y = m + (H - 2 * m) * i / 8; D.line([(m, y), (W - m, y)], fill=(60, 58, 60, 70), width=2)
    for q, w in ((m, 7), (m - 18, 2), (m - 58, 4)): D.rectangle([q, q, W - q, H - q], outline=I, width=w)
    for i in range(96): x0, x1 = (m + (W - 2 * m) * (i + e) / 96 for e in (0, 1)); [D.rectangle([x0, y, x1, y + 26], fill=I) for y in (m - 46, H - m + 20) if i % 2]
    for i in range(64): y0, y1 = (m + (H - 2 * m) * (i + e) / 64 for e in (0, 1)); [D.rectangle([x, y0, x + 26, y1], fill=I) for x in (m - 46, W - m + 20) if i % 2]
    s1, s2 = f('Barlow-MediumItalic', 34), f('Barlow-Medium', 22)
    put_ = []
    for i in range(5200):                                                  # soundings
        x, y = r.uniform(m + 40, W - m - 110), r.uniform(m + 30, H - m - 70)
        if any(abs(x - a) < 92 and abs(y - b) < 58 for a, b in put_): continue
        put_.append((x, y)); v = z[int(y), int(x)]
        if v < 4: t = str(int(max(1, 5 - v))); D.text((x, y), t, font=s1, fill=(40, 46, 58, 215)); D.text((x + 18 * len(t), y + 16), str(r.integers(1, 9)), font=s2, fill=(40, 46, 58, 190))
        elif r.random() < .3: [D.line([(x, y), (x + a, y - 20)], fill=(70, 60, 40, 130), width=3) for a in (-9, 0, 9)]
    cx, cy = 3560, 2230                                                    # rose
    for R_, w in ((430, 3), (418, 2), (352, 3), (250, 2)): D.ellipse([cx - R_, cy - R_, cx + R_, cy + R_], outline=(120, 44, 40, 210), width=w)
    for a in range(0, 360, 2): q = math.radians(a); l = 42 if a % 10 == 0 else 20; D.line([(cx + 352 * math.cos(q), cy + 352 * math.sin(q)), (cx + (352 + l) * math.cos(q), cy + (352 + l) * math.sin(q))], fill=(120, 44, 40, 210), width=3)
    for a in range(0, 360, 45): q = math.radians(a - 90); L = 330 if a % 90 == 0 else 210; P = lambda g, l: (cx + l * math.cos(g), cy + l * math.sin(g)); D.polygon([(cx, cy), P(q - .25, L * .24), P(q, L)], fill=(44, 42, 46, 230)); D.polygon([(cx, cy), P(q + .25, L * .24), P(q, L)], outline=(44, 42, 46, 230), width=3)
    bx, by, bw, bh = 250, 2060, 1480, 1060; D.rectangle([bx, by, bx + bw, by + bh], fill=(206, 190, 154, 255), outline=I, width=5); D.text((bx + 40, by + 24), 'TABLE OF TIDES', font=f('BarlowCondensed-Bold', 84), fill=I); D.text((bx + 620, by + 50), 'HEIGHTS IN FATHOMS ABOVE DATUM', font=f('BarlowCondensed-SemiBold', 40), fill=I)
    for i in range(10): y = by + 150 + i * 44; D.line([(bx + 30, y), (bx + bw - 30, y)], fill=(48, 46, 50, 120), width=2); [D.text((bx + 44 + j * 158, y + 4), f'{(i * 53 + j * 47) % 24:02d}.{(i * 17 + j * 29) % 60:02d}' if j % 2 == 0 else f'{max(0, 6.4 - .07 * (i * 9 + j) * 1.3):.1f}', font=f('SplineSansMono-Medium', 30), fill=(40, 42, 50, 225)) for j in range(9)]
    X = np.arange(bx + 40, bx + bw - 40, 4); t = (X - bx) / bw; Y = by + 840 - 150 * np.exp(-np.maximum(t - .52, 0) * 9) * np.sin(t * 62) * (.65 + .35 * np.sin(t * 9)) + 165 * ss(.52, .80, t); [D.line([(bx + 40, by + q), (bx + bw - 40, by + q)], fill=(48, 46, 50, 90), width=2) for q in (640, 740, 840, 940, 1010)]; D.line(list(zip(X.tolist(), Y.tolist())), fill=(36, 58, 96, 255), width=8, joint='curve')
    red = (158, 40, 30, 230); D.line([(bx + 60, by + 655), (bx + .93 * bw, by + 655)], fill=red, width=6); pts = [(1180, 1640), (1660, 1290), (2180, 1120), (2680, 900), (3260, 830), (3900, 560), (4290, 530)]
    for k in range(3): D.line([(x + r.uniform(-5, 5), y + r.uniform(-5, 5)) for x, y in pts], fill=(158, 40, 30, 150), width=8, joint='curve')
    for (x, y), n in zip(pts, ('HALYARD', 'THE TOLL', 'STATION NINE', 'PILINGS', 'MARROW', 'CANYON', 'THE GATES')): D.ellipse([x - 34, y - 34, x + 34, y + 34], outline=red, width=8); D.text((x + 46, y + 12), n, font=f('BarlowCondensed-Bold', 78), fill=(38, 36, 40, 240))
    D.line([(4220, 340), (4410, 770)], fill=(30, 30, 34, 255), width=20); [D.line([(4220 + i * 24 - 26, 340 + i * 54 + 12), (4220 + i * 24 + 26, 340 + i * 54 - 12)], fill=(30, 30, 34, 255), width=10) for i in range(9)]; D.text((2060, 1830), 'THE DRY SEA', font=f('BigShouldersDisplay-Bold', 210), fill=(44, 46, 56, 190)); D.text((2070, 2050), 'SURVEYED BEFORE THE EBB . CORRECTED BY HAND', font=f('BarlowCondensed-SemiBold', 56), fill=(44, 46, 56, 190))
    p = np.asarray(im.convert('RGB'), np.float32) / 255; fade = 1 - .30 * np.clip(up(noise(*sz, 260, 31, 7)), 0, 1.4)[..., None]; p = p * fade + (1 - fade) * np.array([.80, .72, .57]); st = up(noise(*sz, 420, 32, 7, .6)); p *= (1 - .20 * ss(.2, 1.3, st))[..., None] * np.array([1, .97, .90]) ** ss(.2, 1.3, st)[..., None]; p *= (1 - .07 * np.abs(up(noise(*sz, 14, 33, 3))))[..., None]
    for X_, v in ((W * .25, 1), (W * .5, 1), (W * .75, 1), (H * .5, 0)): q = (xx if v else yy) - X_ - 3 * np.sin((yy if v else xx) / 300); p *= (1 - .34 * np.exp(-(q / 5) ** 2) * (.6 + .4 * np.clip(st, -1, 1)))[..., None]; p = p + (.05 * np.exp(-((q - 14) / 9) ** 2))[..., None]; p *= (1 - .10 * np.exp(-np.abs(q) / 60))[..., None]
    for cx, cy, R_ in ((2480, 2620, 250), (2960, 420, 235)): q = np.hypot(xx - cx, yy - cy) + 5 * np.sin(np.arctan2(yy - cy, xx - cx) * 5); p = mix(p, p * np.array([.60, .46, .32]), (np.exp(-((q - R_) / 13) ** 2) * (.55 + .4 * np.sin(np.arctan2(yy - cy, xx - cx) + 1)) + .10 * (q < R_)).clip(0, 1))
    e = np.minimum(np.minimum(xx, W - xx), np.minimum(yy, H - yy)) + 26 * up(noise(*sz, 120, 35, 6)); p *= (1 - .45 * np.exp(-np.maximum(e, 0) / 46))[..., None]; save(p, 'chart')
if __name__ == '__main__': [globals()[n]() for n in sys.argv[1:]]
