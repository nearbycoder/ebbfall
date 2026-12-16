"""Pieces only the in-play interface uses, painted here or rendered by art-src/blender/ui_hud.py, packed into one small sheet.
python3 hud.py <rendered pieces dir> <game/Assets/Ebbfall/Resources/UI/Hud>"""
import json, sys, os
import numpy as np
from PIL import Image, ImageFilter, ImageDraw
src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); tmp = os.path.join(src, 'paint'); keep = sys.argv; sys.argv = ['cloth.py', tmp, 'none']
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import cloth as C
sys.argv = keep; noise, hexc, smooth, blurm = C.noise, C.hexc, C.smooth, C.blurmask; W, H, GAP = 2048, 1024, 12
rd = lambda n: np.asarray(Image.open(f'{src}/{n}.png').convert('RGBA'), np.float32) / 255
img = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)); P = {}
def put(n, c, a, shade=0):
    """shade: also keep a blurred silhouette, so the piece can throw a soft shadow. Its box is wider than the piece by that many pixels on each side."""
    P[n] = np.dstack([c, a]).astype(np.float32)
    if shade: q = np.pad(a, shade); P[n + '_s'] = np.asarray(img(np.dstack([np.zeros(q.shape + (3,)), blurm(q, shade * .42)])).resize((q.shape[1] // 2, q.shape[0] // 2), Image.LANCZOS), np.float32) / 255
def lift(a, gain=1.3, con=1.06, sat=1.1): c = a[..., :3] * gain; g = c.mean(2, keepdims=True); c = g + (c - g) * sat; return np.clip((c - .42) * con + .42, 0, 1), a[..., 3]

for n, g in dict(arrow=1.16, jaw=1.5, tooth=1.5, bit1=1.5, bit2=1.6, bit3=1.5).items(): put(n, *lift(rd(n), g), 14 if not n.startswith('bit') else 0)
def oilskin(n):
    """Tar and salt on the oilskins, heavier towards the hem, so the signaller has been at sea for a while."""
    c, a = lift(rd(n), 1.50, 1.04, .92); h, w = a.shape; v = np.mgrid[0:h, 0:w][0] / h; q, f = noise(h, w, 34, 5, .65, 7), noise(h, w, 7, 4, .6, 8); d = smooth(.44, .70, q * .6 + f * .3 + v * .22 - .06) * .58; s_ = smooth(.60, .72, f * .6 + q * .4) * .28
    c = c * (1 - d[..., None]) + c * hexc('#5A4630') * d[..., None]; return c * (1 - s_[..., None]) + hexc('#B9AE94') * s_[..., None] * c.max(2, keepdims=True), a
def closed(c, a):
    """With both arms up the coat rides up and leaves a hole above the trousers: pull the legs up into it."""
    h, w = a.shape; row = a[:, int(w * .40):int(w * .60)].sum(1); e = [y for y in range(int(h * .55), int(h * .9)) if row[y] < 1.5]
    if not e: return c, a
    y0, y1 = e[0], e[-1] + 1; d = y1 - y0 + 7; c2, a2 = c.copy(), a.copy(); lc, la = np.zeros_like(c), np.zeros_like(a); lc[y1 - d:h - d], la[y1 - d:h - d] = c[y1:], a[y1:]; a2[y0:] = 0; k = a2[..., None]; return c2 * k + lc * (1 - k), np.maximum(a2, la)
for n in ('follow', 'hold', 'free'): put('sem_' + n, *closed(*oilskin('sem_' + n)), 16)

# a semaphore flag: red over yellow, cut on the diagonal
C.want = set(); C.out = src; C.flag('semflag', 200, 190, 'square', lambda U, V: (C.P('#E2482A', '#F2B233'), (V < 1 - U).astype(int)), 33); s = rd('semflag'); put('semflag', np.clip(s[..., :3] * .98, 0, 1), s[..., 3])

# brush strokes: white paint, tinted in play. Dry bristles at the tail, flakes missing.
def stroke(n, w, h, seed):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); u, v = x / w, y / h; a, b = noise(h, w, 22, 5, .65, seed), noise(h, w, 5, 3, .6, seed + 1); br = np.repeat(noise(h, 1, 4, 3, .7, seed + 2), w, 1)
    e = np.minimum(v - .10 - .10 * noise(1, w, 30, 4, .6, seed + 3), .90 - .10 * noise(1, w, 30, 4, .6, seed + 4) - v) * h; al = smooth(0, 2.4, e) * smooth(.02, .05, u - .05 * a) * smooth(1.0, .93, u + .16 * (br - .4) + .05 * a); al *= 1 - .9 * smooth(.60, .68, a * .55 + b * .45); al *= 1 - .75 * smooth(.50, .62, br) * smooth(.62, .95, u); put(n, np.repeat((.82 + .30 * a)[..., None], 3, 2), al)
for i in range(4): stroke(f'dash{i}', 150, 40, 40 + i * 9)

# a smear of rust and salt in the shape of a blow: thick in the middle, thrown outwards
w, h = 620, 230; y, x = np.mgrid[0:h, 0:w].astype(np.float32); cx, cy, R = w / 2, 560., 440.; r, th = np.hypot(x - cx, y - cy), np.arctan2(x - cx, cy - y); t = np.clip(np.abs(th) / .62, 0, 1); body = 1 - t ** 1.7; n1, n2 = noise(h, w, 60, 6, .62, 70), noise(h, w, 9, 4, .6, 71)
ray = np.interp(th, np.linspace(-.8, .8, 260), noise(1, 260, 9, 4, .62, 73)[0]); inner, outer = R + 4 - 14 * n1, R + 14 + body * (46 + 70 * (ray - .35)) + 12 * n2
a = smooth(0, 5, r - inner) * smooth(0, 14, outer - r) * smooth(0, .10, body); core = np.exp(-((r - R - 14) / 16) ** 2) * body; a *= np.clip(.30 + .55 * core + .75 * n1 - .45 * smooth(.5, .7, n2), 0, 1); a = np.maximum(a, core * .95 * smooth(.2, .45, n1 + body * .3)); spl = noise(h, w, 13, 3, .6, 75); a = np.maximum(a, smooth(.735, .76, spl) * smooth(outer + 44, outer, r) * (r > outer) * body)
put('hurt', np.repeat((.72 + .42 * core + .16 * n2)[..., None], 3, 2), np.clip(a, 0, 1))

# a quarter of a foam ring running out over water, centre at the bottom right corner
N = 400; y, x = np.mgrid[0:N, 0:N].astype(np.float32); r = np.hypot(N - x, N - y) / N; q1, q2, q3 = noise(N, N, 90, 6, .62, 80), noise(N, N, 14, 5, .66, 81), noise(N, N, 5, 3, .6, 84); rr = r + (q1 - .5) * .07; crest = smooth(.900, .930, rr) * smooth(.975, .950, rr); froth = smooth(.46, .60, q2 * .7 + q3 * .3 + .16 * smooth(.80, .93, rr) - .05) * smooth(.74, .92, rr) * smooth(.96, .93, rr); trough = np.exp(-((rr - .86) / .06) ** 2)
al = np.clip(crest * (.35 + 1.0 * q2) + froth * .55 + .25 * np.exp(-((rr - .76) / .012) ** 2) * smooth(.4, .6, q2), 0, 1); al = np.maximum(al, trough * .30) * (r < 1); w_ = np.clip((crest + froth) * 1.4, 0, 1)[..., None]; put('foam', w_ * np.array([1, .99, .94]) * (.80 + .25 * q3[..., None]) + (1 - w_) * hexc('#22383A'), al)

# the Authority's printed strip: white stock, cobalt rules and a header bar, feed holes, one torn end
def strip(c, x, y, a, b):
    ink = hexc('#2B40A0'); fade = (.62 + .38 * smooth(.35, .6, b))[..., None]
    for yy, t in ((20, 3.4), (28, 1.2), (176, 1.2), (184, 3.4)): m = np.exp(-((y - yy) / t) ** 4) * (x > 46) * (x < 1354); c = c * (1 - .8 * m[..., None] * fade) + ink * .8 * m[..., None] * fade
    m = smooth(0, 1.5, x - 46) * smooth(0, 1.5, 62 - x) * smooth(0, 1.5, y - 42) * smooth(0, 1.5, 162 - y); c = c * (1 - .86 * m[..., None] * fade) + ink * .86 * m[..., None] * fade; return c
C.sheet('slip', 1400, 204, '#E9EAE4', 520, stain='#6A6456', creases_x=(.23, .5, .77), torn=2, dirt=.16, extra=strip); s = rd('slip'); d = Image.fromarray((s * 255).astype(np.uint8)); dr = ImageDraw.Draw(d)
for y0 in range(16, 204, 34): dr.ellipse((14, y0 - 5, 26, y0 + 7), fill=(0, 0, 0, 0)); dr.ellipse((1374, y0 - 5, 1386, y0 + 7), fill=(0, 0, 0, 0))
s = np.asarray(d, np.float32) / 255; put('slip', np.clip(s[..., :3] * 1.10, 0, 1), s[..., 3], 14)

# marks for the sea chart, white so they can be tinted: a hull pointing right, an ink blot, a hand-drawn ring
def mark(n, N, f, seed): y, x = np.mgrid[0:N, 0:N].astype(np.float32) / N * 2 - 1; q = noise(N, N, N / 4, 4, .6, seed) - .5; put(n, np.ones((N, N, 3)) * (.9 + .2 * q[..., None]), np.clip(f(x, y, q) * N / 3 + .5, 0, 1) * (1 - .7 * smooth(.16, .22, noise(N, N, N / 9, 3, .6, seed + 1) - .5)))
mark('hull', 96, lambda x, y, q: np.minimum(np.minimum(.86 - x - np.abs(y) * .95, x + .80 - np.maximum(0, .42 - np.abs(y)) * .7), .70 - np.abs(y)) + q * .10, 90); mark('blot', 64, lambda x, y, q: .62 - np.hypot(x, y) + q * .35, 94); mark('ringmark', 200, lambda x, y, q: .065 + q * .05 - np.abs(np.hypot(x * .98, y * 1.03) - .84 + .02 * np.sin(np.arctan2(y, x) * 2)), 98)

sheet = np.zeros((H, W, 4), np.float32); sky = np.zeros(W, int) + GAP; rects = {}
for n, a in sorted(P.items(), key=lambda kv: (-max(kv[1].shape[:2]), kv[0])):
    h, w = a.shape[:2]; yy, xx = min((int(sky[x:x + w + GAP].max()), x) for x in range(GAP, W - w - GAP + 1, 2)); assert yy + h + GAP <= H, (n, yy + h); sheet[yy:yy + h, xx:xx + w] = a; rects[n] = (xx, yy, w, h); sky[xx:xx + w + GAP] = yy + h + GAP
print('used', sky.max(), 'of', H); c, al = sheet[..., :3], sheet[..., 3]; blur = lambda m, r: np.asarray(Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
sure = al > .6; fill, have = c.copy(), sure.copy()
for r in (1.2, 3, 10): b, k = np.dstack([blur(c[..., i] * sure, r) for i in range(3)]), blur(sure * 1.0, r); m = ~have & (k > .02); fill[m] = (b / np.maximum(k, .02)[..., None])[m]; have |= m
t = smooth(.25, .6, al)[..., None]; t[blur(sure * 1.0, 3) < .02] = 1; sheet[..., :3] = c * t + fill * (1 - t); img(sheet).save(f'{out}/hud.png')
json.dump({'width': W, 'height': H, 'pieces': [dict(name=n, x=int(r[0]), y=int(r[1]), w=int(r[2]), h=int(r[3])) for n, r in sorted(rects.items())]}, open(f'{out}/hud.json', 'w')); print(len(rects), 'pieces')
