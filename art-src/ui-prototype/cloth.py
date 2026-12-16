"""Signal flags, glass, cracks, signal tape and a paint-wear mask: the interface pieces that are textures, not models."""
import numpy as np, sys, os
from PIL import Image, ImageDraw, ImageFilter
out = sys.argv[1]; rng = np.random.default_rng(4)
def noise(h, w, cell, oct=5, gain=.55, seed=0):
    r = np.random.default_rng(seed); s = np.zeros((h, w), np.float32); a = 1; t = 0
    for o in range(oct): c = max(1, cell / 2 ** o); g = Image.fromarray((r.random((int(h / c) + 3, int(w / c) + 3)) * 255).astype(np.uint8)).resize((int((int(w / c) + 3) * c), int((int(h / c) + 3) * c)), Image.BICUBIC); s += np.asarray(g, np.float32)[:h, :w] / 255 * a; t += a; a *= gain
    return s / t
hexc = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def flag(name, w, h, shape, draw, seed, patch=None):
    """draw(u, v) -> colour index map + palette. Cloth 4x the on-screen size."""
    U, V = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h); pal, idx = draw(U, V); c = pal[idx]; n1, n2, n3 = noise(h, w, 120, 6, .6, seed), noise(h, w, 26, 5, .65, seed + 1), noise(h, w, 5, 2, .5, seed + 2)
    c = c * (0.72 + 0.62 * n1[..., None]); bleach = smooth(.5, .72, n1)[..., None] * .16; c = c * (1 - bleach) + hexc('#B4A78F') * bleach                        # sun rot
    st = smooth(.46, .80, n2) * smooth(.35, .75, noise(h, w, 200, 3, .5, seed + 3)); c = c * (1 - .34 * st[..., None]) + hexc('#4A3B2A') * .34 * st[..., None]; lum = c.mean(-1, keepdims=True); c = lum + (c - lum) * 1.0                  # stains
    drip = smooth(.60, .72, noise(h, w, 18, 3, .6, seed + 5) * .5 + np.repeat(noise(1, w, 22, 3, .6, seed + 6), h, 0) * .5); c *= 1 - .25 * drip[..., None]
    yy, xx = np.mgrid[0:h, 0:w]; weave = 0.93 + 0.07 * np.sin(xx * 2.1) * np.sin(yy * 2.1) + (n3 - .5) * .22; c *= weave[..., None]
    for k in np.unique(idx): e = np.asarray(Image.fromarray(((idx == k) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)), np.float32) / 255; m = np.exp(-((e - .5) / .16) ** 2); c *= 1 - .28 * m[..., None]; c = c + (np.exp(-((e - .72) / .05) ** 2) * ((xx + yy) % 12 < 7))[..., None] * .16          # lapped, stitched seams
    if patch: x0, y0, x1, y1, col = patch; m = (U > x0) & (U < x1) & (V > y0) & (V < y1); c[m] = (hexc(col) * (0.7 + .6 * n2[..., None]) * weave[..., None])[m]; e = np.minimum(np.minimum(U - x0, x1 - U) * w, np.minimum(V - y0, y1 - V) * h); st = m & (e > 3) & (e < 6) & ((xx + yy) % 14 < 8); c[st] = .62
    a = np.ones((h, w), np.float32); fr = .985 - .10 * noise(h, w, 34, 4, .7, seed + 7) ** 1.4 * 2 * np.repeat(rng.random((h, 1)) * .5 + .5, w, 1)                                      # frayed fly end
    if shape == 'pennant': a *= smooth(0, .012, np.minimum(V - U * .5 - .01 * n2, 1 - U * .5 - V - .01 * n2)); a *= U < fr + .03
    elif shape == 'swallow': cut = 1 - np.maximum(0, .24 * (1 - np.abs(V - .5) * 2)); a *= U < np.minimum(fr + .02, cut - .05 * noise(h, w, 20, 3, .6, seed + 8))
    else: a *= U < fr + .02
    e2 = .012 + .02 * noise(h, w, 30, 3, .6, seed + 9)
    if shape != 'pennant': a *= (V > e2 * .6) & (V < 1 - e2)
    hole = smooth(.74, .77, noise(h, w, 46, 4, .55, seed + 10)) * (U > .3); a *= 1 - hole; hem = U < .045; c[hem] = (hexc('#8D8064') * weave[..., None])[hem]
    im = Image.fromarray((np.dstack([np.clip(c, 0, 1), a]) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for v in (.1, .9) if shape != 'pennant' else (.08, .92): y = v * h; d.ellipse((w * .006, y - 9, w * .006 + 18, y + 9), fill=(92, 78, 52, 255), outline=(38, 30, 22, 255), width=3); d.ellipse((w * .006 + 5, y - 4, w * .006 + 13, y + 4), fill=(16, 14, 12, 255))
    im.filter(ImageFilter.GaussianBlur(.6)).save(f'{out}/{name}.png')
P = lambda *h: np.stack([hexc(x) for x in h]); RED, SALT, TIDE, OCH, INK = '#D2442A', '#F3E8CE', '#1C8F88', '#EDA62E', '#16202B'
flag('flag_toll', 432, 272, 'swallow', lambda U, V: (P(RED, SALT), ((V > .36) & (V < .64)).astype(int)), 10, (.50, .62, .70, .90, '#6E4A3A'))
flag('flag_tank', 320, 256, 'square', lambda U, V: (P(TIDE, SALT), ((U < .5) == (V < .5)).astype(int)), 20)
flag('flag_light', 400, 192, 'pennant', lambda U, V: (P(OCH, INK), ((U > .42) & (U < .6)).astype(int)), 30)
flag('flag_home', 448, 280, 'swallow', lambda U, V: (P(SALT, RED), ((V < .28) | (V > .72)).astype(int)), 40, (.22, .40, .40, .62, '#7F7660'))
# ---- glass: scratches, salt bloom creeping in from the rim, wiped arc, one hard reflection. Transparent elsewhere
S = 512; yy, xx = np.mgrid[0:S, 0:S]; X, Y = (xx - S / 2 + .5) / (S / 2), (yy - S / 2 + .5) / (S / 2); R = np.hypot(X, Y); n1, n2 = noise(S, S, 90, 6, .6, 50), noise(S, S, 12, 4, .6, 51); bloom = smooth(.62, 1.02, R + (n1 - .5) * .55 + np.clip(Y, 0, 1) * .10) * (.45 + .55 * n2); al = bloom * .62; col = np.ones((S, S, 3), np.float32) * hexc('#B9B19C'); im = Image.new('L', (S * 2, S * 2), 0); d = ImageDraw.Draw(im)
for i in range(90): x, y = rng.random(2) * S * 2; L = rng.exponential(90); a = rng.normal(.5, .5); b = rng.integers(20, 120); d.line((x, y, x + L * np.cos(a), y + L * np.sin(a)), fill=int(b), width=int(rng.integers(1, 3)))
scr = np.asarray(im.resize((S, S), Image.LANCZOS), np.float32) / 255; al = np.maximum(al, scr * .55); refl = smooth(.05, 0, np.abs(np.hypot(X + .05, Y + .10) - .80) - .035) * smooth(.35, .75, -(X + Y * 1.2)) * (.6 + .4 * n2); al = np.maximum(al, refl * .55); col = col * (1 - refl[..., None]) + refl[..., None] * np.array([1, .96, .86]); al *= R < 1; Image.fromarray((np.dstack([np.clip(col, 0, 1), al]) * 255).astype(np.uint8)).save(f'{out}/glass.png')
# ---- bullet crack: star, rings, crushed centre
im = Image.new('L', (S * 2, S * 2), 0); sh = Image.new('L', (S * 2, S * 2), 0); d, e = ImageDraw.Draw(im), ImageDraw.Draw(sh); c = np.array([1.30 * S, .72 * S]); rays = []
for i in range(15):
    a = i / 15 * 6.283 + rng.normal(0, .12); p = c.copy(); pts = [tuple(p)]; L = rng.uniform(.35, 1.5) * S
    for s in range(14): a += rng.normal(0, .09); p = p + L / 14 * np.array([np.cos(a), np.sin(a)]); pts.append(tuple(p))
    rays.append(pts); d.line(pts, fill=230, width=3); e.line([(x + 4, y + 5) for x, y in pts], fill=200, width=6)
for ring in (2, 4, 7):
    for i in range(15):
        if rng.random() < .62: q, r2 = rays[i][ring], rays[(i + 1) % 15][ring]; m = ((q[0] + r2[0]) / 2 + rng.normal(0, 6), (q[1] + r2[1]) / 2 + rng.normal(0, 6)); d.line((q, m, r2), fill=190, width=2); e.line([(x + 3, y + 4) for x, y in (q, m, r2)], fill=150, width=5)
d.ellipse((c[0] - 22, c[1] - 22, c[0] + 22, c[1] + 22), fill=215); L_, D_ = [np.asarray(q.filter(ImageFilter.GaussianBlur(1.2)).resize((S, S), Image.LANCZOS), np.float32) / 255 for q in (im, sh)]; al = np.maximum(L_ * .9, D_ * .55) * (R < 1); col = (L_ / np.maximum(L_ + D_ * .6, 1e-3))[..., None] * np.array([.86, .88, .84]); Image.fromarray((np.dstack([np.clip(col, 0, 1), al]) * 255).astype(np.uint8)).save(f'{out}/crack.png')
# ---- signal tape: yellowed paper, sprocket holes, creases, oil thumbprints; 2400 x 200
w, h = 1600, 220; n1, n2, n3 = noise(h, w, 160, 5, .6, 70), noise(h, w, 30, 5, .6, 71), noise(h, w, 3, 2, .5, 72); c = hexc('#BFAE8A') * (.74 + .46 * n1[..., None]) * (.95 + .1 * n3[..., None]); st = smooth(.48, .80, n2); c = c * (1 - .35 * st[..., None]) + hexc('#4B3722') * .35 * st[..., None]; yy, xx = np.mgrid[0:h, 0:w]
for x in (210, 640, 1120, 1430): q = xx - x - (yy - h / 2) * .18; c *= (1 - .22 * np.exp(-(q / 3) ** 2) + .16 * np.exp(-((q - 6) / 4) ** 2))[..., None]
edge = np.minimum(yy - 5 * noise(h, w, 24, 3, .6, 73) * 2, h - yy - 5 * noise(h, w, 24, 3, .6, 74) * 2); a = (edge > 2).astype(np.float32); c *= (1 - .35 * np.exp(-np.maximum(edge - 2, 0) / 7))[..., None]
im = Image.fromarray((np.dstack([np.clip(c, 0, 1), a]) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
for x in range(14, w, 32): d.ellipse((x - 5, 16, x + 5, 26), fill=(0, 0, 0, 0)); d.ellipse((x - 5, h - 27, x + 5, h - 17), fill=(0, 0, 0, 0))
im.save(f'{out}/tape.png')
# ---- wear mask for painted words: alpha = paint that is still there. Tileable enough at 1024
n = noise(512, 1024, 26, 6, .72, 80); g = noise(512, 1024, 6, 4, .6, 81); keep = 1 - smooth(.625, .655, n * .62 + g * .38 + .03) * .7; brush = np.repeat(noise(512, 1, 5, 2, .5, 82), 1024, 1) * .35 + noise(512, 1024, 14, 4, .6, 83) * .65; keep *= .92 + .08 * smooth(.3, .6, brush); Image.fromarray((np.dstack([np.ones((512, 1024, 3)), keep]) * 255).astype(np.uint8)).save(f'{out}/wear.png')
