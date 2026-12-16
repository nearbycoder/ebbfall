"""Print the campaign chart of the Meridin Basin: coast, sea-bed contours, soundings, lettering, plus two overlays of the sea coming back.

Usage: python3 art-src/ui/make_chart.py [out dir]      (needs numpy, scipy, pillow)
Coordinates are 0..1 from the bottom-left corner, the same space as MissionDef.ChartPos. SITES lists where each mission sits.
The land is invented: one hand-placed outline, roughened with noise, and relief built from distance to that outline.
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates

HERE = os.path.dirname(os.path.abspath(__file__)); UI = os.path.join(HERE, "../../game/Assets/Ebbfall/Resources/UI")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(UI, "Tex")
W, H = 2048, 1536
INK, SALT, BONE, RUST, TIDE, FOAM, COBALT, BROWN = [np.array(c, float) for c in ((20, 32, 43), (244, 237, 223), (214, 200, 174), (217, 83, 44), (30, 140, 138), (143, 211, 200), (62, 91, 217), (122, 82, 54))]
SITES = {1: (0.165, 0.275), 2: (0.285, 0.455), 3: (0.405, 0.295), 4: (0.555, 0.375), 5: (0.475, 0.600), 6: (0.700, 0.235), 7: (0.790, 0.455), 8: (0.655, 0.685), 9: (0.335, 0.790), 10: (0.865, 0.800)}
rng = np.random.default_rng(1841)
X, Y = np.meshgrid((np.arange(W) + 0.5) / W, 1 - (np.arange(H) + 0.5) / H); AR = W / H

def noise(sigma, seed): n = gaussian_filter(np.random.default_rng(seed).standard_normal((H // 2, W // 2)), sigma / 2, mode="wrap"); n = (n - n.mean()) / n.std(); return np.asarray(Image.fromarray(n.astype(np.float32)).resize((W, H), Image.BICUBIC))
def blob(x, y, r): return np.exp(-(((X - x) * AR) ** 2 + (Y - y) ** 2) / (r * r))
def px(x, y): return x * W, (1 - y) * H

# ---- outline ----
COAST = [(0.86, 0.855), (0.80, 0.90), (0.70, 0.915), (0.60, 0.885), (0.52, 0.925), (0.42, 0.93), (0.33, 0.885), (0.24, 0.90), (0.15, 0.85), (0.095, 0.75), (0.12, 0.64), (0.07, 0.54), (0.06, 0.42), (0.095, 0.32), (0.055, 0.22), (0.10, 0.12), (0.20, 0.075), (0.32, 0.105), (0.42, 0.065), (0.54, 0.10), (0.64, 0.07), (0.76, 0.095), (0.86, 0.16), (0.925, 0.27), (0.90, 0.38), (0.94, 0.48), (0.91, 0.58), (0.93, 0.68), (0.86, 0.745), (0.90, 0.785), (1.02, 0.80), (1.02, 0.93), (0.91, 0.86)]
def smooth_loop(p, n=24):
    p = np.array(p); out = []
    for i in range(len(p)):
        a, b, c, d = p[i - 1], p[i], p[(i + 1) % len(p)], p[(i + 2) % len(p)]
        for t in np.linspace(0, 1, n, endpoint=False): out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)
im = Image.new("L", (W, H), 0); ImageDraw.Draw(im).polygon([px(x, y) for x, y in smooth_loop(COAST)], fill=255); inside = np.asarray(im) > 127
sd = (distance_transform_edt(inside) - distance_transform_edt(~inside)) / H
sd = sd + 0.013 * noise(46, 3) + 0.006 * noise(17, 4) + 0.0025 * noise(7, 5)
strait = np.clip((X - 0.865) / 0.02, 0, 1) * (np.abs(Y - 0.85) < 0.12)
sd_keep = gaussian_filter(sd, 1.2)

# ---- relief, metres. Zero is the old high-water mark ----
deep = np.clip(sd_keep / 0.30, 0, 1); rel = -14 * np.clip(sd_keep / 0.02, -8, 1) - 150 * (3 * deep ** 2 - 2 * deep ** 3)
rel += np.where(sd_keep > 0, (13 * noise(90, 11) + 7 * noise(38, 12) + 2.4 * noise(15, 13)) * np.clip(sd_keep / 0.08, 0, 1), 0)
ridge = 1 - np.abs(noise(26, 21)); canyon = np.clip((blob(0.80, 0.46, 0.15)) * 1.5, 0, 1); rel -= canyon * np.clip(ridge - 0.35, 0, 1) * 60
rel += 190 * blob(0.315, 0.800, 0.080) + 130 * blob(0.385, 0.765, 0.055) + 60 * blob(0.23, 0.74, 0.06)      # the ridge at High Ground
rel += 55 * blob(0.655, 0.700, 0.085) - 46 * blob(0.475, 0.600, 0.075) - 28 * blob(0.60, 0.50, 0.05)
pit = np.hypot((X - 0.715) * AR, Y - 0.255); steps = np.clip(1 - pit / 0.085, 0, 1); rel -= 120 * (np.floor(steps * 6) / 6 * 0.8 + steps * 0.2)                            # the strip mine under Old Marrow
rel = gaussian_filter(rel, 1.6)
ocean = (sd_keep > 0) & (X > 0.885 + 0.004 * np.sin(Y * 60)) & (Y > 0.772)

def lines(f, step, width):
    gy, gx = np.gradient(f); g = np.sqrt(gx * gx + gy * gy) + 1e-6; return np.clip(width / 2 + 0.5 - np.abs(f / step - np.round(f / step)) * step / g, 0, 1)
def level(f, at, width): gy, gx = np.gradient(f); return np.clip(width / 2 + 0.5 - np.abs(f - at) / (np.sqrt(gx * gx + gy * gy) + 1e-6), 0, 1)
def dots(tone, cell, angle):
    y, x = np.mgrid[0:H, 0:W].astype(float); t = np.deg2rad(angle); u, v = (x * np.cos(t) + y * np.sin(t)) / cell, (-x * np.sin(t) + y * np.cos(t)) / cell
    r = np.hypot(u - np.floor(u) - 0.5, v - np.floor(v) - 0.5) * cell; return np.clip(np.sqrt(np.clip(tone, 0, 1) / np.pi) * cell * 1.25 - r + 0.5, 0, 1) * (tone > 0.01)
def mix(img, col, a): return img + (col - img) * a[..., None]
def off(a, dx, dy): return np.roll(np.roll(a, dy, 0), dx, 1)

# ---- colour plates, each a little off register ----
isle = (rel > 0) & (sd_keep > 0) & (blob(0.33, 0.79, 0.2) > 0.2); land = (sd_keep <= 0) | isle; img = np.ones((H, W, 3)) * SALT
tone = np.clip(-rel / 190, 0, 1); img = mix(img, np.array([226, 211, 180.]), off(np.where(land, 0, 0.75 * np.floor(tone * 5) / 5), 3, 2))
img = mix(img, BONE, off(land.astype(float), 3, 2)); gy, gx = np.gradient(gaussian_filter(rel, 3)); shade = np.clip((gx + gy) * 0.55, 0, 1)
img = mix(img, np.array([150, 118, 84.]), off(dots(np.where(land, 0.12, 0) + shade * np.where(land, 0.30, 0.34), 7.5, 45), 2, 2) * 0.75)
img = mix(img, np.array([176, 158, 128.]), off(dots(np.where(land, np.clip(0.42 + sd_keep * 9, 0, 0.42), 0), 7.5, 45), 2, 2) * 0.9)
lake = np.hypot((X - 0.475) * AR * 0.86, (Y - 0.600) * 1.12) + 0.016 * noise(44, 61) + 0.007 * noise(16, 62); small = np.hypot((X - 0.600) * AR, (Y - 0.505) * 1.5) + 0.010 * noise(26, 63)
brine = (lake < 0.077) | (small < 0.026); brine &= ~land
brine_f = gaussian_filter(brine.astype(float), 1.4); sea = np.clip(gaussian_filter((ocean).astype(float), 1.0), 0, 1)
img = mix(img, TIDE * 0.75 + FOAM * 0.25, off(np.clip(brine_f, 0, 1) * 0.92, 4, 3)); img = mix(img, TIDE, off(sea, 4, 3))

# ---- ink plate ----
wet = (brine_f > 0.5) | ocean; dry = ~land & ~wet
ink = np.zeros((H, W)); brown = np.maximum(lines(rel, 10, 1.1) * 0.42, lines(rel, 50, 2.2) * 0.8) * dry
hill = np.where(land, np.maximum(lines(rel + 40 * noise(60, 31) * np.clip(-sd_keep / 0.05, 0, 1), 22, 1.2) * 0.35, 0), 0); brown = np.maximum(brown, hill)
img = mix(img, BROWN, brown); ink = np.maximum(ink, level(sd_keep * 1000, 0, 5.0)); ink = np.maximum(ink, level(gaussian_filter(isle.astype(float), 1.5), 0.5, 4.0)); ink = np.maximum(ink, level(distance_transform_edt(~isle), 8, 1.3) * 0.55 * ~isle); ink = np.maximum(ink, level(sd_keep * 1000, 7, 1.4) * 0.6 * ~land); ink = np.maximum(ink, level(sd_keep * 1000, 13, 1.1) * 0.35 * ~land)
d_b = distance_transform_edt(brine_f > 0.5); ink = np.maximum(ink, level(gaussian_filter(brine.astype(float), 2.0), 0.5, 3.2) * ~ocean)
waves = np.clip(1.1 - np.abs(((Y * H + 3.2 * np.sin(X * 190)) % 17) - 8.5), 0, 1); img = mix(img, FOAM, waves * (sea * 0.65 + (d_b > 9) * brine_f * 0.5))
img = mix(img, INK, ink)

# ---- lettering and symbols, drawn at 2x ----
S = 2; lay = Image.new("RGBA", (W * S, H * S), (20, 32, 43, 0)); d = ImageDraw.Draw(lay)
def font(name, size): return ImageFont.truetype(os.path.join(UI, "Fonts", name + ".ttf"), int(size * S))
def P(x, y): return x * W * S, (1 - y) * H * S
ink_c, rust_c, cob_c, tide_c = (20, 32, 43), (186, 62, 26), (46, 70, 184), (14, 96, 98)
def text(s, x, y, f, size, col=ink_c, a=235, angle=0, anchor="mm", track=0, halo=True):
    ft = font(f, size); w = sum(d.textlength(c, font=ft) + track * S for c in s) if track else d.textlength(s, font=ft); h = int(size * S * 1.6); t = Image.new("RGBA", (int(w) + 60, h + 40), col + (0,)); td = ImageDraw.Draw(t); X0, Y0 = 30, (h + 40) / 2
    def put(dd, fill, stroke, sf):
        if track:
            cx = X0
            for c in s: dd.text((cx, Y0), c, font=ft, fill=fill, anchor="lm", stroke_width=stroke, stroke_fill=sf); cx += d.textlength(c, font=ft) + track * S
        else: dd.text((X0, Y0), s, font=ft, fill=fill, anchor="lm", stroke_width=stroke, stroke_fill=sf)
    if halo:
        hl = Image.new("RGBA", t.size, (244, 237, 223, 0)); put(ImageDraw.Draw(hl), (244, 237, 223, 200), int(3 * S), (244, 237, 223, 200)); t = Image.alpha_composite(t, hl); td = ImageDraw.Draw(t)
    put(td, col + (a,), 0, None); t = t.rotate(angle, expand=True, resample=Image.BICUBIC); cx, cy = P(x, y); ox = {"m": t.width / 2, "l": 30, "r": t.width - 30}[anchor[0]]; lay.alpha_composite(t, (int(cx - ox), int(cy - t.height / 2)))

f_it, f_c, f_disp, f_mono = "Barlow-MediumItalic", "BarlowCondensed-SemiBold", "BigShouldersDisplay-Black", "SplineSansMono-Medium"
# soundings: what the lead line said before the water went
pts = []
for _ in range(9000):
    x, y = rng.uniform(0.05, 0.95), rng.uniform(0.06, 0.94); i, j = int((1 - y) * H), int(x * W)
    if sd_keep[i, j] < 0.02 or rel[i, j] > -6 or brine_f[max(i - 12, 0):i + 12, j - 14:j + 14].max() > 0.1 or any(((x - a) * AR) ** 2 + (y - b) ** 2 < 0.040 ** 2 for a, b in pts): continue
    if any(((x - a) * AR) ** 2 + (y - b) ** 2 < 0.052 ** 2 for a, b in SITES.values()): continue
    pts.append((x, y))
KEEP = [(0.44, 0.445, 0.17, 0.045), (0.155, 0.165, 0.10, 0.05), (0.44, 0.872, 0.10, 0.03), (0.66, 0.765, 0.10, 0.03), (0.80, 0.56, 0.09, 0.04), (0.475, 0.498, 0.08, 0.02), (0.72, 0.155, 0.09, 0.03), (0.56, 0.31, 0.06, 0.02)]
ft = font(f_c, 15)
for x, y in pts:
    if any(abs(x - a) < w and abs(y - b) < h for a, b, w, h in KEEP): continue
    z = -rel[int((1 - y) * H), int(x * W)]; s = str(int(round(max(z, 1)))) if ocean[int((1 - y) * H), int(x * W)] == False else None
    if s: d.text(P(x, y), s, font=ft, fill=ink_c + (150,), anchor="mm")
# roads: the causeway and the haul route
def path(p, w, col, dash=None):
    q = []
    for i in range(len(p) - 1):
        a, b, c, e = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, len(p) - 1)]; a, b, c, e = map(np.array, (a, b, c, e))
        for t in np.linspace(0, 1, 60, endpoint=False): q.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t * t + (3 * b - a - 3 * c + e) * t ** 3))
    q = [P(*v) for v in q]
    for i in range(len(q) - 1):
        if dash and (i // dash) % 2: continue
        d.line([q[i], q[i + 1]], fill=col, width=int(w * S))
CAUSE = [(0.135, 0.205), (0.20, 0.36), (0.285, 0.455), (0.350, 0.560), (0.405, 0.690), (0.480, 0.810), (0.525, 0.920)]
path(CAUSE, 8, ink_c + (230,)); path(CAUSE, 4.4, (250, 245, 234, 255)); path(CAUSE, 1.2, ink_c + (160,), 4)
# the wall
gx0, gy0, gx1, gy1 = 0.889, 0.765, 0.882, 0.915; a, b = np.array(P(gx0, gy0)), np.array(P(gx1, gy1)); n = 15
d.line([tuple(a), tuple(b)], fill=cob_c + (255,), width=int(13 * S)); d.line([tuple(a), tuple(b)], fill=(232, 237, 242, 255), width=int(5 * S))
for i in range(n + 1): c = a + (b - a) * i / n; d.rectangle([c[0] - 10 * S, c[1] - 3.4 * S, c[0] + 10 * S, c[1] + 3.4 * S], fill=cob_c + (255,))
# grounded ships and wrecks
def ship(x, y, l, ang, col=ink_c, fill=(250, 245, 234, 255)):
    t = np.deg2rad(ang); c, s = np.cos(t), np.sin(t); cx, cy = P(x, y); pts2 = [(-l, -0.16 * l), (0.55 * l, -0.2 * l), (l, 0), (0.55 * l, 0.2 * l), (-l, 0.16 * l)]
    d.polygon([(cx + (u * c - v * s) * S, cy + (u * s + v * c) * S) for u, v in pts2], fill=fill, outline=col + (255,), width=int(2.4 * S)); d.line([(cx + (-0.6 * l * c) * S, cy + (-0.6 * l * s) * S), (cx + 0.4 * l * c * S, cy + 0.4 * l * s * S)], fill=col + (255,), width=int(2 * S))
ship(0.128, 0.190, 30, -18, rust_c); [ship(x, y, l, r) for x, y, l, r in ((0.235, 0.245, 13, 40), (0.345, 0.20, 11, 160), (0.47, 0.215, 14, 75), (0.39, 0.385, 10, 20), (0.62, 0.43, 10, 110), (0.18, 0.60, 13, 60), (0.24, 0.55, 9, -20), (0.56, 0.77, 11, 30), (0.83, 0.30, 12, 130))]
for k in range(9): x, y = 0.530 + (k % 3) * 0.013, 0.350 - (k // 3) * 0.015; d.ellipse([P(x, y)[0] - 4 * S, P(x, y)[1] - 4 * S, P(x, y)[0] + 4 * S, P(x, y)[1] + 4 * S], fill=ink_c + (255,))
for x, y in ((0.625, 0.655), (0.690, 0.700), (0.635, 0.725)): cx, cy = P(x, y); d.polygon([(cx, cy - 11 * S), (cx - 8 * S, cy + 7 * S), (cx + 8 * S, cy + 7 * S)], outline=cob_c + (255,), fill=(244, 237, 223, 255), width=int(2.4 * S))
# names
text("Constancy", 0.163, 0.168, f_it, 27, rust_c, anchor="lm"); text("aground", 0.163, 0.146, f_it, 18, rust_c, anchor="lm"); text("The Flats", 0.30, 0.350, f_it, 34, anchor="mm", track=5, angle=8)
text("T H E   E B B", 0.442, 0.440, f_disp, 62, a=70, angle=12, track=10, halo=False); text("Pilings", 0.560, 0.315, f_it, 28); text("Glasswater", 0.478, 0.498, f_it, 28, tide_c); text("Marrow Pit", 0.722, 0.162, f_it, 27); text("The Thermals", 0.800, 0.555, f_it, 29, track=2, angle=-10)
text("High Ground", 0.440, 0.872, f_it, 29, track=2); text("Survey lands", 0.668, 0.765, f_it, 26, cob_c); text("Sill Strait", 0.818, 0.728, f_it, 26, angle=24); text("Cordon Gates", 0.800, 0.872, f_c, 24, cob_c, anchor="mm"); text("Open sea", 0.944, 0.836, f_it, 25, (244, 237, 223), halo=False); text("shut 41 years", 0.800, 0.848, f_it, 18, cob_c)
text("Old shoreline", 0.052, 0.665, f_it, 19, a=200, angle=72); text("Old shoreline", 0.700, 0.052, f_it, 19, a=200, angle=0); text("Causeway", 0.205, 0.410, f_it, 20, a=220, angle=54)
# cartouche
x0, y0 = 0.030, 0.965; cx, cy = P(x0, y0); d.rectangle([cx, cy, cx + 372 * S, cy + 166 * S], fill=(244, 237, 223, 255), outline=ink_c + (255,), width=int(4 * S)); d.rectangle([cx + 8 * S, cy + 8 * S, cx + 364 * S, cy + 158 * S], outline=ink_c + (255,), width=int(1.4 * S))
d.text((cx + 24 * S, cy + 16 * S), "Meridin Basin", font=font(f_disp, 58), fill=ink_c + (255,)); d.text((cx + 24 * S, cy + 84 * S), "Soundings in metres below the old", font=font("Barlow-Medium", 19), fill=ink_c + (255,)); d.text((cx + 24 * S, cy + 106 * S), "high-water mark. Not corrected since.", font=font("Barlow-Medium", 19), fill=ink_c + (255,)); d.text((cx + 24 * S, cy + 131 * S), "Halyard Company working copy", font=font(f_mono, 14), fill=rust_c + (255,))
# compass
cx, cy = P(0.934, 0.110); R = 92 * S
for r, w in ((1, 3), (0.93, 1.4), (0.60, 1.6)): d.ellipse([cx - R * r, cy - R * r, cx + R * r, cy + R * r], outline=ink_c + (255,), width=int(w * S), fill=(244, 237, 223, 235) if r == 1 else None)
for k in range(72): t = np.deg2rad(k * 5); r0 = 0.84 if k % 6 == 0 else 0.885; d.line([(cx + np.cos(t) * R * r0, cy + np.sin(t) * R * r0), (cx + np.cos(t) * R * 0.93, cy + np.sin(t) * R * 0.93)], fill=ink_c + (255,), width=int(1.6 * S))
for k in range(16):
    L = (0.80, 0.50, 0.60, 0.50)[k % 4]; t = np.deg2rad(k * 22.5 - 90); wv = 0.105 if k % 4 == 0 else 0.06; tip = (cx + np.cos(t) * R * L, cy + np.sin(t) * R * L)
    for sgn in (-1, 1): t2 = t + sgn * np.pi / 8 * 0.95; d.polygon([tip, (cx, cy), (cx + np.cos(t2) * R * wv * 1.7, cy + np.sin(t2) * R * wv * 1.7)], fill=(rust_c if k == 0 else ink_c) + (255,) if sgn < 0 else (244, 237, 223, 255), outline=ink_c + (255,))
d.text((cx, cy - R * 1.16), "N", font=font(f_disp, 30), fill=ink_c + (255,), anchor="mm")

lay = np.asarray(lay.resize((W, H), Image.LANCZOS)).astype(float); img = mix(img, lay[..., :3], lay[..., 3] / 255)
# graticule and ladder border
g = np.zeros((H, W)); M = 26
for k in range(1, 8): g[:, int(W * k / 8)] = 1; g[:, int(W * k / 8) + 1] = 0.4
for k in range(1, 6): g[int(H * k / 6), :] = 1; g[int(H * k / 6) + 1, :] = 0.4
img = mix(img, INK, g * 0.16)
b = Image.new("L", (W, H), 0); bd = ImageDraw.Draw(b); paper = Image.new("L", (W, H), 0); pd = ImageDraw.Draw(paper)
for r in ((0, 0, W, M), (0, H - M, W, H), (0, 0, M, H), (W - M, 0, W, H)): pd.rectangle(r, fill=255)
bd.rectangle([2, 2, W - 3, H - 3], outline=255, width=3); bd.rectangle([M - 3, M - 3, W - M + 2, H - M + 2], outline=255, width=4)
for i in range(32):
    if i % 2 == 0: x0 = M + (W - 2 * M) * i / 32; x1 = M + (W - 2 * M) * (i + 1) / 32; bd.rectangle([x0, 8, x1, M - 8], fill=255); bd.rectangle([x0, H - M + 8, x1, H - 8], fill=255)
for i in range(24):
    if i % 2 == 0: y0 = M + (H - 2 * M) * i / 24; y1 = M + (H - 2 * M) * (i + 1) / 24; bd.rectangle([8, y0, M - 8, y1], fill=255); bd.rectangle([W - M + 8, y0, W - 8, y1], fill=255)
img = mix(img, SALT, np.asarray(paper) / 255.0); img = mix(img, INK, np.asarray(b) / 255.0)
# paper tooth, folds
tooth = 1 + 0.016 * noise(1.0, 51) + 0.014 * noise(60, 52) + 0.010 * noise(5, 53); img *= tooth[..., None]
for fx in (1 / 3, 2 / 3): e = (X - fx) * W; img *= (1 - 0.10 * np.exp(-(e / 2.2) ** 2) + 0.05 * np.exp(-((e - 5) / 4) ** 2) - 0.030 * np.exp(-np.clip(e, 0, None) / 60) * (e > 0))[..., None]
e = (Y - 0.5) * H; img *= (1 - 0.10 * np.exp(-(e / 2.2) ** 2) + 0.05 * np.exp(-((e + 5) / 4) ** 2))[..., None]
Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB").save(os.path.join(OUT, "chart.png")); print("chart")

# ---- the sea returns ----
def sea_overlay(name, mask, strength):
    h, w = 1152, 1536; m = gaussian_filter(mask.astype(float), 1.0); depth = np.clip(distance_transform_edt(mask) / 60, 0, 1); wl = waves * (0.35 + 0.3 * depth); shore = np.clip(1 - np.abs(distance_transform_edt(mask) - 3) / 2.2, 0, 1) + 0.6 * np.clip(1 - np.abs(distance_transform_edt(mask) - 12) / 1.5, 0, 1) + 0.35 * np.clip(1 - np.abs(distance_transform_edt(mask) - 22) / 1.3, 0, 1)
    col = (FOAM * 0.55 + TIDE * 0.45) + ((TIDE * 0.86) - (FOAM * 0.55 + TIDE * 0.45)) * depth[..., None]; col = mix(col, FOAM * 0.5 + SALT * 0.5, np.clip(wl + shore, 0, 1) * 0.8); col = mix(col, INK, np.clip(1.4 - np.abs(distance_transform_edt(mask) - 0.5), 0, 1) * 0.8)
    a = m * (strength + 0.10 * depth); border = (X * W > M + 2) & (X * W < W - M - 2) & (Y * H > M + 2) & (Y * H < H - M - 2); a *= border; cxy = (X < 0.222) & (Y > 0.852); a = np.where(cxy, 0, a); comp = np.hypot((X - 0.934) * W, (Y - 0.110) * H) < 96; a = np.where(comp, 0, a)
    out = np.dstack([np.clip(col, 0, 255), np.clip(a * 255, 0, 255)]).astype(np.uint8); Image.fromarray(out, "RGBA").resize((w, h), Image.LANCZOS).save(os.path.join(OUT, name + ".png")); print(name)
from_gate = np.hypot((X - 0.885) * AR, Y - 0.84) + 0.02 * noise(60, 71); reach = (from_gate < 0.50) & (rel < -18 - 160 * np.clip((from_gate - 0.20) / 0.30, 0, 1) ** 1.2) & ~land
lab = gaussian_filter(reach.astype(float), 6) > 0.5; sea_overlay("chart_sea1", (lab & (rel < -8)) | ocean, 0.80); sea_overlay("chart_sea2", ((rel < -3) & ~land) | ocean, 0.80)
