"""Interface pieces that are surfaces, not models: flags, tape, paper, tags, glass, cracks, and the tiling noise the shaders use. python3 cloth.py <outdir>"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
out = sys.argv[1]; want = set(sys.argv[2:]); os.makedirs(out, exist_ok=True); rng = np.random.default_rng(4)
def on(n): return not want or n in want

def noise(h, w, cell, oct=5, gain=.55, seed=0, wrap=False):
    r = np.random.default_rng(seed); s = np.zeros((h, w), np.float32); a = 1; t = 0
    for o in range(oct):
        c = max(1, cell / 2 ** o)
        if wrap:
            gh, gw = max(1, round(h / c)), max(1, round(w / c)); g = r.random((gh, gw)); g = np.pad(g, 3, 'wrap'); k = Image.fromarray((g * 255).astype(np.uint8)).resize((round((gw + 6) * w / gw), round((gh + 6) * h / gh)), Image.BICUBIC); y, x = round(3 * h / gh), round(3 * w / gw); s += np.asarray(k, np.float32)[y:y + h, x:x + w] / 255 * a
        else: g = Image.fromarray((r.random((int(h / c) + 3, int(w / c) + 3)) * 255).astype(np.uint8)).resize((int((int(w / c) + 3) * c), int((int(h / c) + 3) * c)), Image.BICUBIC); s += np.asarray(g, np.float32)[:h, :w] / 255 * a
        t += a; a *= gain
    return s / t
hexc = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def save(name, c, a, blur=.6):
    im = Image.fromarray((np.dstack([np.clip(c, 0, 1), np.clip(a, 0, 1)]) * 255).astype(np.uint8)); (im.filter(ImageFilter.GaussianBlur(blur)) if blur else im).save(f'{out}/{name}.png'); return im
def blurmask(m, r): return np.asarray(Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255

# ---------------------------------------------------------------- signal flags
P = lambda *h: np.stack([hexc(x) for x in h]); RED, SALT, TIDE, OCH, INK, COB = '#D2442A', '#F3E8CE', '#1C8F88', '#EDA62E', '#16202B', '#3A57C4'
def flag(name, w, h, shape, draw, seed, patch=None):
    if not on(name): return
    U, V = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h); pal, idx = draw(U, V); c = pal[idx]; n1, n2, n3 = noise(h, w, 120, 6, .6, seed), noise(h, w, 26, 5, .65, seed + 1), noise(h, w, 5, 2, .5, seed + 2)
    c = c * (0.76 + 0.56 * n1[..., None]); bleach = smooth(.5, .72, n1)[..., None] * .16; c = c * (1 - bleach) + hexc('#B4A78F') * bleach
    st = smooth(.46, .80, n2) * smooth(.35, .75, noise(h, w, 200, 3, .5, seed + 3)); c = c * (1 - .34 * st[..., None]) + hexc('#4A3B2A') * .34 * st[..., None]
    drip = smooth(.60, .72, noise(h, w, 18, 3, .6, seed + 5) * .5 + np.repeat(noise(1, w, 22, 3, .6, seed + 6), h, 0) * .5); c *= 1 - .22 * drip[..., None]
    yy, xx = np.mgrid[0:h, 0:w]; weave = 0.93 + 0.07 * np.sin(xx * 2.1) * np.sin(yy * 2.1) + (n3 - .5) * .22; c *= weave[..., None]
    for k in np.unique(idx): e = blurmask(idx == k, 2.5); m = np.exp(-((e - .5) / .16) ** 2); c *= 1 - .28 * m[..., None]; c = c + (np.exp(-((e - .72) / .05) ** 2) * ((xx + yy) % 12 < 7))[..., None] * .14
    if patch: x0, y0, x1, y1, col = patch; m = (U > x0) & (U < x1) & (V > y0) & (V < y1); c[m] = (hexc(col) * (0.7 + .6 * n2[..., None]) * weave[..., None])[m]; e = np.minimum(np.minimum(U - x0, x1 - U) * w, np.minimum(V - y0, y1 - V) * h); s = m & (e > 3) & (e < 6) & ((xx + yy) % 14 < 8); c[s] = .62
    a = np.ones((h, w), np.float32); fr = .985 - .10 * noise(h, w, 34, 4, .7, seed + 7) ** 1.4 * 2 * np.repeat(rng.random((h, 1)) * .5 + .5, w, 1)
    if shape == 'pennant': a *= smooth(0, .012, np.minimum(V - U * .5 - .01 * n2, 1 - U * .5 - V - .01 * n2)); a *= U < fr + .03
    elif shape == 'swallow': cut = 1 - np.maximum(0, .24 * (1 - np.abs(V - .5) * 2)); a *= U < np.minimum(fr + .02, cut - .05 * noise(h, w, 20, 3, .6, seed + 8))
    else: a *= U < fr + .02
    e2 = .012 + .02 * noise(h, w, 30, 3, .6, seed + 9)
    if shape != 'pennant': a *= (V > e2 * .6) & (V < 1 - e2)
    a *= 1 - smooth(.76, .79, noise(h, w, 46, 4, .55, seed + 10)) * (U > .3); hem = U < .05; c[hem] = (hexc('#A3956F') * weave[..., None])[hem]
    im = Image.fromarray((np.dstack([np.clip(c, 0, 1), a]) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for v in (.1, .9) if shape != 'pennant' else (.10, .90): y = v * h; d.ellipse((w * .006, y - 7, w * .006 + 14, y + 7), fill=(132, 106, 62, 255), outline=(38, 30, 22, 255), width=2); d.ellipse((w * .006 + 4, y - 3, w * .006 + 10, y + 3), fill=(16, 14, 12, 255))
    im.filter(ImageFilter.GaussianBlur(.5)).save(f'{out}/{name}.png')
W, H = 360, 228
flag('flag_toll', W, H, 'swallow', lambda U, V: (P(RED, SALT), (np.abs(V - .5 - .20 * (np.abs(((U - .05) * 3.2) % 2 - 1) * 2 - 1)) < .13).astype(int)), 10, (.50, .74, .68, .95, '#6E4A3A'))            # break: a jagged crack
flag('flag_tank', W, H, 'square', lambda U, V: (P(TIDE, SALT), ((U < .5) == (V < .5)).astype(int)), 20)                                                # escort
flag('flag_home', W, H, 'swallow', lambda U, V: (P(SALT, RED, TIDE), np.where(V > .84, 2, ((V > .20 + np.abs(U - .40) * 1.25) & (np.abs(U - .40) < .25) & ((V < .48 + np.abs(U - .40) * .0) | (np.abs(U - .40) > .075))).astype(int))), 40)             # go home: a roof and a door above the waterline
flag('flag_hold', W, H, 'square', lambda U, V: (P(OCH, INK), ((np.abs(U - .5) < .09) | (np.abs(V - .5) < .14)).astype(int)), 50, (.10, .66, .26, .88, '#8B6A2E'))   # hold
flag('flag_find', W, H, 'square', lambda U, V: (P(SALT, TIDE, RED), np.where((np.abs(U - .5) < .17) & (np.abs(V - .5) < .27), 2, ((U < .16) | (U > .84) | (V < .2) | (V > .8)).astype(int))), 60)   # find: a box in a box
flag('flag_kill', W, H, 'swallow', lambda U, V: (P(INK, RED, SALT), np.where(np.abs(np.abs(V - .5) * 1.1 + .16 - U * .8) < .085, 1, np.where(np.abs(np.abs(V - .5) * 1.1 + .40 - U * .8) < .03, 2, 0))), 70, (.70, .10, .84, .32, '#3A4650'))   # fight: a red spearhead
flag('flag_move', W, H, 'square', lambda U, V: (P(TIDE, OCH), ((U * 1.58 + V) % .86 < .43).astype(int)), 80)                                          # reach
flag('flag_light', W, 190, 'pennant', lambda U, V: (P(OCH, INK), ((U > .42) & (U < .6)).astype(int)), 30)                                              # optional
flag('flag_spare', W, 190, 'pennant', lambda U, V: (P(SALT, TIDE), (U < .34).astype(int)), 90)
flag('flag_dare', W, 190, 'pennant', lambda U, V: (P(RED, SALT), ((U > .28) & (U < .40) | (U > .55) & (U < .67)).astype(int)), 95)

# ---------------------------------------------------------------- glass and cracks, transparent elsewhere
S = 448; yy, xx = np.mgrid[0:S, 0:S]; X, Y = (xx - S / 2 + .5) / (S / 2), (yy - S / 2 + .5) / (S / 2); R = np.hypot(X, Y)
if on('glass'):
    n1, n2 = noise(S, S, 90, 6, .6, 50), noise(S, S, 12, 4, .6, 51); bloom = smooth(.66, 1.02, R + (n1 - .5) * .5 + np.clip(Y, 0, 1) * .10) * (.45 + .55 * n2); al = bloom * .52; col = np.ones((S, S, 3), np.float32) * hexc('#C2BAA4'); im = Image.new('L', (S * 2, S * 2), 0); d = ImageDraw.Draw(im)
    for i in range(80): x, y = rng.random(2) * S * 2; L = rng.exponential(90); a = rng.normal(.5, .5); d.line((x, y, x + L * np.cos(a), y + L * np.sin(a)), fill=int(rng.integers(20, 110)), width=int(rng.integers(1, 3)))
    scr = np.asarray(im.resize((S, S), Image.LANCZOS), np.float32) / 255; al = np.maximum(al, scr * .5); refl = smooth(.05, 0, np.abs(np.hypot(X + .05, Y + .10) - .80) - .035) * smooth(.35, .75, -(X + Y * 1.2)) * (.6 + .4 * n2); refl = np.maximum(refl, smooth(.03, 0, np.abs(np.hypot(X - .03, Y - .04) - .86) - .012) * smooth(.5, .9, X + Y) * .5); al = np.maximum(al, refl * .62); col = col * (1 - refl[..., None]) + refl[..., None] * np.array([1, .97, .9]); al *= R < 1; save('glass', col, al, 0)
def crack(name, seed, at, rays=15, reach=1.5):
    if not on(name): return
    r = np.random.default_rng(seed); im = Image.new('L', (S * 2, S * 2), 0); sh = Image.new('L', (S * 2, S * 2), 0); d, e = ImageDraw.Draw(im), ImageDraw.Draw(sh); c = np.array(at) * S; rs = []
    for i in range(rays):
        a = i / rays * 6.283 + r.normal(0, .12); p = c.copy(); pts = [tuple(p)]; L = r.uniform(.35, reach) * S
        for s in range(14): a += r.normal(0, .09); p = p + L / 14 * np.array([np.cos(a), np.sin(a)]); pts.append(tuple(p))
        rs.append(pts)
        for s in range(14): w = max(1, round(4 * (1 - s / 14))); d.line(pts[s:s + 2], fill=240 - s * 8, width=w); e.line([(x + 4, y + 5) for x, y in pts[s:s + 2]], fill=200, width=w + 3)
        if r.random() < .5: q = pts[int(r.integers(4, 9))]; b = a + r.choice([-1, 1]) * .6; L2 = r.uniform(.1, .4) * S; d.line((q, (q[0] + L2 * np.cos(b), q[1] + L2 * np.sin(b))), fill=170, width=2)
    for ring in (2, 4, 7):
        for i in range(rays):
            if r.random() < .62: q, z = rs[i][ring], rs[(i + 1) % rays][ring]; m = ((q[0] + z[0]) / 2 + r.normal(0, 6), (q[1] + z[1]) / 2 + r.normal(0, 6)); d.line((q, m, z), fill=200, width=2); e.line([(x + 3, y + 4) for x, y in (q, m, z)], fill=150, width=5)
    d.ellipse((c[0] - 20, c[1] - 20, c[0] + 20, c[1] + 20), fill=225); L_, D_ = [np.asarray(q.filter(ImageFilter.GaussianBlur(1.1)).resize((S, S), Image.LANCZOS), np.float32) / 255 for q in (im, sh)]; al = np.maximum(L_ * .95, D_ * .55) * (R < 1); save(name, (L_ / np.maximum(L_ + D_ * .6, 1e-3))[..., None] * np.array([.94, .97, .93]), al, 0)
crack('crack', 4, (1.30, .72)); crack('crack2', 9, (.62, 1.22), 12, 1.3)

# ---------------------------------------------------------------- paper
def sheet(name, w, h, tone, seed, stain='#4B3722', creases_x=(), creases_y=(), torn=5, dirt=.35, extra=None):
    if not on(name): return
    n1, n2, n3 = noise(h, w, 260, 6, .6, seed), noise(h, w, 40, 5, .6, seed + 1), noise(h, w, 3, 2, .5, seed + 2); y, x = np.mgrid[0:h, 0:w].astype(np.float32); c = hexc(tone) * (.80 + .36 * n1[..., None]) * (.95 + .1 * n3[..., None]); st = smooth(.50, .82, n2 * .6 + n1 * .4 + .08); c = c * (1 - dirt * st[..., None]) + hexc(stain) * dirt * st[..., None]
    for k in creases_x: q = x - k * w - (y - h / 2) * .012 + (n2 - .5) * 6; c *= (1 - .20 * np.exp(-(q / 2.5) ** 2) + .14 * np.exp(-((q - 5) / 4) ** 2) - .05 * np.exp(-np.abs(q) / 40) * np.sign(q))[..., None]
    for k in creases_y: q = y - k * h - (x - w / 2) * .010 + (n2 - .5) * 6; c *= (1 - .20 * np.exp(-(q / 2.5) ** 2) + .14 * np.exp(-((q - 5) / 4) ** 2) - .05 * np.exp(-np.abs(q) / 40) * np.sign(q))[..., None]
    if extra: c = extra(c, x, y, n1, n2)
    e = np.minimum(np.minimum(x - torn * 2 * noise(h, w, 30, 4, .65, seed + 3), w - x - torn * 2 * noise(h, w, 30, 4, .65, seed + 4)), np.minimum(y - torn * 2 * noise(h, w, 30, 4, .65, seed + 5), h - y - torn * 2 * noise(h, w, 30, 4, .65, seed + 6))); a = smooth(1.2, 2.6, e); c *= (1 - .34 * np.exp(-np.maximum(e - 2, 0) / 10) - .16 * np.exp(-np.maximum(e - 2, 0) / 46))[..., None]; c += (np.exp(-((e - 3.4) / 1.3) ** 2) * .16)[..., None]
    return save(name, c, a, .5)
def mug(c, x, y, cx, cy, r, k=.4): q = np.abs(np.hypot(x - cx, y - cy) - r); m = np.exp(-(q / 3.2) ** 2) * (.4 + .6 * (np.sin(np.arctan2(y - cy, x - cx) * 2 + 1) * .5 + .5)) + .16 * (np.hypot(x - cx, y - cy) < r); return c * (1 - k * m[..., None]) + hexc('#4A2E18') * k * m[..., None]
def tabs(name, w, h, seed):     # signal tape: sprocket holes along both edges
    im = sheet(name, w, h, '#D2C19A', seed, creases_x=(.1, .31, .55, .8), torn=3, dirt=.28)
    if im is None: return
    a = np.asarray(im).copy(); a[:, :3] = a[:, 3:6]; a[:, -3:] = a[:, -6:-3]; im = Image.fromarray(a); d = ImageDraw.Draw(im)      # run the paper off both ends so the strip can repeat
    for x in range(16, w, 32): d.ellipse((x - 5, 12, x + 5, 22), fill=(0, 0, 0, 0)); d.ellipse((x - 5, h - 23, x + 5, h - 13), fill=(0, 0, 0, 0))
    im.save(f'{out}/{name}.png')
tabs('tape', 2048, 176, 70)
sheet('paper', 820, 1040, '#D8C9A4', 200, creases_x=(.5,), creases_y=(.34, .67), torn=6, dirt=.30, extra=lambda c, x, y, a, b: mug(c, x, y, 660, 900, 92))
def ruled(c, x, y, a, b):      # the Authority's stationery: cold stock, cobalt rules, a header bar with nothing in it
    ink = hexc('#33488E'); fade = (.55 + .45 * smooth(.35, .6, b))[..., None]
    for yy_, t in [(150, 5), (160, 1.6)] + [(250 + i * 56, 1.3) for i in range(11)]: m = np.exp(-((y - yy_) / t) ** 4) * (x > 56) * (x < 690); c = c * (1 - .55 * m[..., None] * fade) + ink * .55 * m[..., None] * fade
    m = ((x > 56) & (x < 690) & (y > 52) & (y < 60)) * 1.0; c = c * (1 - .7 * m[..., None] * fade) + ink * .7 * m[..., None] * fade
    for i in range(34): m = ((x > 560 + i * 3.8) & (x < 560 + i * 3.8 + (1 + (i * 7) % 3)) & (y > 76) & (y < 128)) * 1.0; c = c * (1 - .75 * m[..., None]) + hexc('#22262E') * .75 * m[..., None]
    return mug(c, x, y, 150, 830, 70, .22)
sheet('form', 746, 960, '#D9DAD2', 230, stain='#5B5347', creases_x=(.34, .67), creases_y=(.5,), torn=2, dirt=.24, extra=ruled)
sheet('scrap', 520, 300, '#DCCBA2', 260, creases_x=(.5,), torn=8, dirt=.32)
def tag(name, tone, seed):
    if not on(name): return
    w, h = 460, 216; im = sheet(name, w, h, tone, seed, torn=1, dirt=.34); a = np.asarray(im, np.float32) / 255; y, x = np.mgrid[0:h, 0:w].astype(np.float32); c, al = a[..., :3].copy(), a[..., 3].copy(); al *= smooth(0, 2, x + np.minimum(y, h - y) * 1.0 - 58)        # clipped corners at the string end
    r = np.hypot(x - 46, y - h / 2); m = smooth(27, 25, r); n = noise(h, w, 14, 4, .6, seed + 9); c = c * (1 - m[..., None]) + hexc('#8A3B26') * (.7 + .5 * n[..., None]) * m[..., None]; c *= (1 - .4 * np.exp(-((r - 27) / 2.2) ** 2))[..., None]; al *= smooth(9.5, 11.5, r); c *= (1 - .45 * np.exp(-((r - 11) / 2.5) ** 2))[..., None]
    save(name, c, al, .4)
tag('tag', '#D9BE85', 300); tag('tag2', '#CDB48A', 320); tag('tag3', '#C7BFA6', 340)

# ---------------------------------------------------------------- tiling noise: R paint that is still there, G foam web, B soft cloud, A fine grain
if on('noise'):
    N = 1024; n = noise(N, N, 26, 6, .72, 80, True); g = noise(N, N, 6.1, 4, .6, 81, True); f = n * .62 + g * .38; f = (f - f.mean()) / f.std(); keep = smooth(1.75, 1.05, f)          # threshold softness is sharpened again in the shader
    def worley(cells, seed):
        r = np.random.default_rng(seed); p = r.random((cells, cells, 2)); yy, xx = np.mgrid[0:N, 0:N].astype(np.float32) / N * cells; d1 = np.full((N, N), 9.); d2 = d1.copy()
        for j in range(-1, 2):
            for i in range(-1, 2): cy, cx = np.floor(yy).astype(int) + j, np.floor(xx).astype(int) + i; q = p[cy % cells, cx % cells]; d = np.hypot(cx + q[..., 0] - xx, cy + q[..., 1] - yy); m = d < d1; d2 = np.where(m, d1, np.minimum(d2, d)); d1 = np.where(m, d, d1)
        return d2 - d1
    wob = noise(N, N, 90, 4, .6, 90, True) - .5; yy, xx = np.mgrid[0:N, 0:N]; a, b = worley(9, 1), worley(21, 2); ix = lambda q, k: q[(yy + (wob * k).astype(int)) % N, (xx + (np.roll(wob, 300, 0) * k).astype(int)) % N]
    web = np.clip(1 - ix(a, 130) / .34, 0, 1) ** 1.6 * .75 + np.clip(1 - ix(b, 70) / .42, 0, 1) ** 1.8 * .5; web *= .5 + .8 * noise(N, N, 130, 4, .6, 91, True); cloud = noise(N, N, 256, 6, .5, 92, True); cloud = (cloud - cloud.min()) / (cloud.max() - cloud.min()); grain = noise(N, N, 4.1, 3, .7, 93, True)
    Image.fromarray((np.clip(np.dstack([keep, web, cloud, (grain - .5) * 1.6 + .5]), 0, 1) * 255).astype(np.uint8)).save(f'{out}/noise.png')
