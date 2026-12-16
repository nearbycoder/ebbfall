"""Draws the small effect sprites and packs everything into one sheet: Art/FX/fx_atlas.png + fx_atlas.json.

Channels: R = brightness of the lit surface, G = heat (runs through the fire ramp in the shader), A = opacity.
Colour always comes from the game. One sheet means one material, so the whole effects layer is a single draw call.
Also writes the stand-alone soft particles listed in docs/TECH.md. Run explosions.py first.
"""
import os, json
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.path.join(HERE, '../../.work/fx'); OUT = os.path.join(HERE, '../../game/Assets/Ebbfall/Resources/Art/FX'); W, H = 4096, 2048
sheet = np.zeros((H, W, 4), np.float32); regions = {}; rng = np.random.default_rng(77)

def noise2(h, w, beta=1.6, lo=1, seed=0):
    r = np.random.default_rng(seed); k = np.hypot(*np.meshgrid(np.fft.fftfreq(w) * w, np.fft.fftfreq(h) * h)); k[0, 0] = 1; v = np.real(np.fft.ifft2(np.fft.fft2(r.standard_normal((h, w))) * np.where(k >= lo, k ** -beta, 0))); o = np.argsort(v.ravel()); e = np.empty(h * w); e[o] = np.linspace(0, 1, h * w); return e.reshape(h, w)
def grid(h, w): y, x = np.mgrid[0:h, 0:w]; return (x + .5) / w * 2 - 1, 1 - (y + .5) / h * 2
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def rgba(a, r=1., g=0.): z = np.zeros(a.shape + (4,), np.float32); z[..., 0] = r; z[..., 1] = g; z[..., 3] = np.clip(a, 0, 1); return z
def down(img, k):
    h, w = img.shape[0] // k, img.shape[1] // k; a = img[..., 3:4]; p = img.copy(); p[..., :3] *= a; p = p.reshape(h, k, w, k, 4).mean((1, 3)); p[..., :3] /= np.maximum(p[..., 3:4], 1e-4); return p

def put(name, x, y, frames, cols, fps=0, lift=0., loop=False):
    """lift: how far above the cell centre the ground origin sits, as a fraction of the cell (negative = below)."""
    h, w = frames[0].shape[:2]; regions[name] = dict(x=x, y=y, w=w, h=h, cols=cols, frames=len(frames), fps=fps, lift=lift, loop=loop)
    for i, f in enumerate(frames): r, c = divmod(i, cols); sheet[y + r * h:y + (r + 1) * h, x + c * w:x + (c + 1) * w] = np.maximum(sheet[y + r * h:y + (r + 1) * h, x + c * w:x + (c + 1) * w], f)

def cached(name, size):
    f = np.load(f'{CACHE}/{name}.npz')['f'].astype(np.float32) / 255; return list(f) if f.shape[1] == size else [resize(g, size) for g in f]
def resize(g, size):
    p = g.copy(); p[..., :3] *= p[..., 3:4]; o = np.dstack([np.asarray(Image.fromarray(p[..., c]).resize((size, size), Image.BICUBIC)) for c in range(4)]); o = np.clip(o, 0, 1); o[..., :3] /= np.maximum(o[..., 3:4], 1e-3); return np.clip(o, 0, 1)

def rounded(frames, cy, rad=.73, seed=5):
    """The solver's domain is a box; trim the smoke to a lumpy ball so no flat side ever shows."""
    n = frames[0].shape[0]; x, y = grid(n, n); r = np.hypot(x * 1.04, y - cy); m = ss(rad, rad - .24, r + (noise2(n, n, 2.6, 2, seed) - .5) * .42); out = []
    for f in frames: g = f.copy(); g[..., 3] *= m; out.append(g)
    return out
def lifted(frames):
    """Water glows from inside: keep the modelling, lose the grey."""
    for f in frames: f[..., 0] = np.where(f[..., 3] > 0, .46 + .62 * f[..., 0], 0)
    return [np.clip(f, 0, 1) for f in frames]
# ---- flipbooks
put('fireball', 0, 0, rounded(cached('fireball_a', 256), -.16, 1.0), 6, 30, -.23); put('smoke_a', 0, 1536, cached('smoke_a', 256), 8, 10, -.16); put('smoke_b', 1536, 0, cached('smoke_b', 256), 4, 10, -.16)
put('dust', 2560, 0, cached('dust_a', 256), 4, 16, -.06); put('flames', 3584, 0, cached('flames', 128), 4, 20, -.36, True); put('splash', 2048, 1024, lifted(cached('splash', 256)), 4, 18, -.25); put('fireball_small', 3072, 1024, rounded(cached('fireball_b', 128), -.22, .80, 6), 6, 36, -.23)

# ---- scorch marks and craters
def scorch(seed, n=256):
    x, y = grid(n, n); r = np.hypot(x, y); a = np.arctan2(y, x); k = noise2(n, n, 1.5, 2, seed); spokes = np.interp((a + np.pi) / (2 * np.pi) * 90, np.arange(91), np.append(v := np.random.default_rng(seed).random(90), v[0])); edge = .50 + .30 * (k - .5) + .26 * spokes ** 2
    core = ss(edge + .12, edge - .22, r); rays = ss(1.0, .2, r) * ss(.55, .95, spokes) * ss(.35, .75, k) * .5; return rgba(np.clip(core * (.62 + .38 * k) + rays, 0, 1) * ss(1, .86, r), .10 + .22 * k)
def crater(seed, n=256):
    x, y = grid(n, n); k = noise2(n, n, 1.7, 2, seed); r = np.hypot(x, y) * (1 + .28 * (k - .5)); h = np.exp(-((r - .52) / .13) ** 2) * .5 - np.exp(-(r / .42) ** 4) * .8; h += (noise2(n, n, 1.5, 4, seed + 1) - .5) * .07 * ss(.95, .4, r); gy, gx = np.gradient(h); lit = np.clip(.46 + (gx * 1 + gy * .96) * n * .16, .05, 1); return rgba(ss(.96, .55, r) * (.45 + .5 * ss(.75, .45, r)), lit * (1 - .45 * ss(.42, .1, r)))
for i in range(3): put(f'scorch{i}', 3072 + i * 256, 1792, [scorch(10 + i)], 1)
put('crater', 3840, 1792, [crater(31)], 1)

# ---- shock ring, foam ring, star flare
x, y = grid(256, 256); r = np.hypot(x, y); k = noise2(256, 256, 1.4, 3, 5)
ang = np.arctan2(y, x); q = np.random.default_rng(21); streak = sum(np.cos(ang * m + q.uniform(0, 6.28)) * q.uniform(.4, 1) for m in (5, 9, 14, 23, 37, 52)) / 2.4; tail = np.exp(-np.clip(.925 - r, 0, 1) * (11 + 5 * streak)); put('ring', 1536, 1024, [rgba(ss(.955, .925, r) * (tail * (.62 + .30 * streak) + .30 * np.exp(-((r - .925) / .012) ** 2)) * (.55 + .9 * k))], 1)
cells = np.random.default_rng(8).random((90, 2)) * 2 - 1; d = np.sort(np.stack([np.hypot(x - a, y - b) for a, b in cells]), 0); lace = ss(.10, .0, d[1] - d[0]); band = ss(.50, .74, r) * ss(.97, .84, r); put('foam_ring', 1792, 1024, [rgba(band * (.30 + .9 * lace) * (.4 + k), .97)], 1)
ang = np.arctan2(y, x); flare = np.zeros_like(r)
# the flash at the heart of a blast: a ragged ball of light, brighter on one side, with torn gas at its edge. No star points.
_n1, _n2 = noise2(r.shape[0], r.shape[1], 2.0, 2, 771), noise2(r.shape[0], r.shape[1], 1.3, 7, 772); _edge = .50 + (_n1 - .5) * .62 + .10 * np.cos(ang - .8)
f = np.clip((_edge - r) / .30, 0, 1) ** 1.1; f = np.clip(f * 1.25 - np.clip(_n2 - .42, 0, 1) * 1.1 * np.clip(r / .45, 0, 1), 0, 1); f = np.maximum(f, np.exp(-(r / .20) ** 2)); f = np.clip(np.maximum(f, .34 * np.exp(-(r / .42) ** 2)) * np.clip((1 - r) / .12, 0, 1), 0, 1); put('flare', 1536, 1280, [rgba(ss(.02, .4, f), 1, np.clip(f * 1.1, 0, 1))], 1)

# ---- muzzle flashes point along +X from the left edge: burning gas torn by turbulence, hottest at the bore, no outline and no star points
def muzzle(seed, w=256, h=128, k=2):
    q = np.random.default_rng(seed); X, y = grid(h * k, w * k); X = (X + 1) / 2; n1 = noise2(h * k, w * k, 2.1, 2, seed); n2 = noise2(h * k, w * k, 1.35, 6, seed + 1); n3 = noise2(h * k, w * k, 2.3, 2, seed + 2)
    x = X + (n1 - .5) * .20 * X; yy = y + (n3 - .5) * .85 * X ** .8; reach = q.uniform(.78, .96); t = np.clip(x / reach, 0, 1)
    wide = .07 + q.uniform(.40, .56) * t ** .62 * (1 - t) ** .42; body = np.exp(-(yy / np.maximum(wide, 1e-3)) ** 2 * 1.5) * (1 - t) ** .55 * (x < reach)
    tear = np.clip(n2 * .62 + n1 * .46 - .34, 0, 1); v = np.clip(body * 1.30 - tear * (.22 + 1.25 * t), 0, 1)
    for s in (-1, 1): a = s * q.uniform(.95, 1.25); u = X * np.cos(a) + y * .5 * np.sin(a); c = -X * np.sin(a) + y * .5 * np.cos(a); p = np.clip(u / q.uniform(.15, .26), 0, 1); v = np.maximum(v, np.clip(np.exp(-(c / (.018 + .05 * p)) ** 2) * (1 - p) * (u > 0) * 1.1 - tear * .9 * p, 0, 1) * .8)
    bore = np.exp(-((X - .045) / .055) ** 2 - (y * .5 / .045) ** 2); v = np.clip(np.maximum(v, bore), 0, 1); heat = np.clip(v ** .9 * (1.08 - .80 * t) + bore * .5, 0, 1); edge = ss(0, .02, X) * ss(1, .94, X) * ss(1, .86, np.abs(y))
    return down(rgba(ss(.03, .62, v) * .94, np.clip(.45 + .7 * v, 0, 1), heat) * edge[..., None], k)
put('muzzle', 3840, 1024, [muzzle(s) for s in (41, 52, 63)], 1)

def bolt(seed, w=256, h=128):
    q = np.random.default_rng(seed); k = 3; im = Image.new('L', (w * k, h * k)); glow = Image.new('L', (w * k, h * k)); dr, dg = ImageDraw.Draw(im), ImageDraw.Draw(glow)
    def path(p0, p1, rough, depth):
        pts = [np.array(p0, float), np.array(p1, float)]
        for _ in range(depth): pts = [p for a, b in zip(pts[:-1], pts[1:]) for p in (a, (a + b) / 2 + np.array([-(b - a)[1], (b - a)[0]]) * q.normal(0, rough))] + [pts[-1]]
        return pts
    main = [np.array([a[0], h * k / 2 + np.clip(a[1] - h * k / 2, -h * k * .36, h * k * .36)]) for a in path((2, h * k / 2), (w * k - 2, h * k / 2), .13, 6)]; runs = [(main, 7)]
    for _ in range(4): i = q.integers(8, 48); a = main[i]; runs.append((path(a, a + np.array([q.uniform(60, 170), q.normal(0, 70)]), .2, 4), 3))
    for pts, wd in runs: t = [tuple(p) for p in pts]; dr.line(t, 255, wd); dg.line(t, 255, wd * 5)
    from PIL import ImageFilter
    c = np.asarray(im.filter(ImageFilter.GaussianBlur(1.6)), np.float32) / 255; g = np.asarray(glow.filter(ImageFilter.GaussianBlur(14)), np.float32) / 255; x, y = grid(h * k, w * k); v = np.clip(c * 1.2 + g * .42, 0, 1) * ss(1, .8, np.abs(y)); return down(rgba(v, np.clip(.35 + c, 0, 1)), k)
put('bolt', 3840, 1408, [bolt(s) for s in (4, 15, 33)], 1)

# ---- shards: ceramic plate fragments, then scrap metal
def shard(seed, kind, n=64, k=6):
    q = np.random.default_rng(seed); s = n * k; im = Image.new('L', (s, s)); dr = ImageDraw.Draw(im); c = s / 2
    if kind == 'metal' and seed % 4 == 0: L, t = c * .8, c * .16; a = q.uniform(0, 3.14); poly = [(c + np.cos(a) * u - np.sin(a) * v, c + np.sin(a) * u + np.cos(a) * v) for u, v in ((-L, -t), (L * .9, -t * .6), (L, t), (-L * .8, t * 1.2))]
    else: m = q.integers(4, 7); A = np.sort(q.uniform(0, 6.283, m) * .35 + np.arange(m) / m * 6.283 * .9); R = c * q.uniform(.42, .86, m); poly = [(c + np.cos(a) * r, c + np.sin(a) * r * .86) for a, r in zip(A, R)]
    dr.polygon(poly, 255)
    if kind == 'metal' and seed % 4 == 2: e = c * .20; dr.ellipse((c - e, c - e, c + e, c + e), 0)
    m = np.asarray(im, np.float32) / 255; from PIL import ImageFilter
    b = np.asarray(im.filter(ImageFilter.GaussianBlur(s * .035)), np.float32) / 255; gy, gx = np.gradient(b); lit = .66 + (gx + gy) * s * (.085 if kind == 'ceramic' else .12); lit += (noise2(s, s, 1.1, 4, seed) - .5) * (.06 if kind == 'ceramic' else .34); x, y = grid(s, s); lit += (y - x) * .10
    return down(rgba(m, np.clip(lit, .12, 1)), k)
put('shard_ceramic', 3584, 768, [shard(100 + i, 'ceramic') for i in range(8)], 8); put('shard_metal', 3584, 832, [shard(200 + i, 'metal') for i in range(8)], 8)

# ---- soft glow, tracks, oil
x, y = grid(128, 128); r = np.hypot(x, y); g = np.clip((1 / (1 + (r * 3.2) ** 2) - 1 / (1 + 3.2 ** 2)) * 1.12, 0, 1) * ss(1, .85, r); put('glow', 3584, 896, [rgba(g)], 1)
def tracks(kind, n=128):
    x, y = grid(n, n); k = noise2(n, n, 1.2, 3, 9 if kind else 10); band = ss(.02, .10, .26 - np.abs(np.abs(y) - .62)) if kind else ss(.02, .07, .13 - np.abs(np.abs(y) - .66)); phase = (x + 1) * (6 if kind else 8); bar = ss(.25, .42, np.abs((phase + (0 if kind else np.sign(y) * np.abs(np.abs(y) - .66) * 5)) % 1 - .5)); lit = .30 + .5 * ss(.0, .25, (phase % 1) - .5) * (1 - bar); return rgba(band * (.60 + .40 * bar) * (.40 + .85 * k) * .9, lit)
put('tracks', 3712, 896, [tracks(1)], 1); put('tracks_wheel', 3840, 896, [tracks(0)], 1)
k = noise2(128, 128, 2.0, 1, 12); rr = r * (1.25 + .7 * (k - .5)); hi = ss(.55, .9, noise2(128, 128, 2.2, 2, 13)); put('oil', 3968, 896, [rgba(ss(.80, .66, rr) * .92, .06 + .30 * hi * ss(.6, .2, rr))], 1)

# ---- small stuff, 64 px cells at 1792,1280
x, y = grid(64, 128); s = np.clip(1 - np.abs(y) * 2.4 / np.clip(1 - np.abs(x) ** 1.6, .02, 1), 0, 1) ** 1.4 * ss(1, .8, np.abs(x)); put('spark', 1792, 1280, [rgba(s, 1, s)], 1)
x, y = grid(64, 64); r = np.hypot(x, y); put('ember', 1920, 1280, [rgba(ss(.9, .1, r) ** 1.5, 1, ss(.9, 0, r))], 1); lit = np.clip(.72 + (y - x) * .35, .3, 1); put('drop', 1984, 1280, [rgba(ss(.62, .42, np.hypot(x, y * .8)) * .85, lit)], 1)
put('plus', 1792, 1344, [rgba(np.maximum(ss(.24, .18, np.abs(x)) * ss(.74, .68, np.abs(y)), ss(.24, .18, np.abs(y)) * ss(.74, .68, np.abs(x))))], 1); tw = np.clip(1 - (np.abs(x) ** .55 + np.abs(y) ** .55), 0, 1); put('glint', 1856, 1344, [rgba(ss(0, .35, tw) + 0 * x, 1)], 1)
e = np.abs(r - .74); put('thin_ring', 1920, 1344, [rgba(ss(.12, .03, e))], 1); put('puff', 1984, 1344, [rgba(ss(1, .1, r) * (.55 + .45 * noise2(64, 64, 1.5, 1, 3)), .9)], 1)

def gull(phase, n=64, k=8):
    """Seen from above, beating. Wings foreshorten as they rise, so the span breathes."""
    s = n * k; im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = s / 2; f = np.cos(phase); span = .90 - .30 * max(f, 0) - .12 * max(-f, 0); P = lambda u, v: (c + u * c, c - v * c)
    for sg in (1, -1):   # heading +X; wings along Y
        w = [(.16, 0), (.20, .20 * span), (.10, .52 * span), (-.12, 1.0 * span), (-.10, .62 * span), (-.14, .25 * span), (-.16, 0)]; d.polygon([P(u, sg * v) for u, v in w], (int(214 + 30 * (sg if f > 0 else 0)), 0, 0, 255)); d.polygon([P(u, sg * v) for u, v in ((.02, .74 * span), (-.12, 1.0 * span), (-.11, .78 * span))], (70, 0, 0, 255))
    d.polygon([P(*p) for p in ((.46, 0), (.36, .07), (.1, .10), (-.30, .05), (-.46, .10), (-.46, -.10), (-.30, -.05), (.1, -.10), (.36, -.07))], (250, 0, 0, 255)); a = np.asarray(im, np.float32) / 255; return down(rgba(a[..., 3], a[..., 0]), k)
put('gull', 1792, 1408, [gull(i / 8 * 2 * np.pi) for i in range(8)], 4, 12, 0, True)

os.makedirs(OUT, exist_ok=True); img = (np.clip(sheet, 0, 1) * 255 + .5).astype(np.uint8); Image.fromarray(img).save(f'{OUT}/fx_atlas.png', optimize=True)
json.dump(dict(width=W, height=H, regions=[dict(id=n, **v) for n, v in regions.items()]), open(f'{OUT}/fx_atlas.json', 'w'), indent=0)

# ---- the stand-alone soft particles promised in TECH.md (white, shape in alpha), for anyone who wants a plain texture
def single(name, a, n=256): Image.fromarray(np.dstack([np.full((n, n, 3), 255, np.uint8), (np.clip(a, 0, 1) * 255).astype(np.uint8)])).save(f'{OUT}/{name}.png', optimize=True)
x, y = grid(256, 256); r = np.hypot(x, y); k = noise2(256, 256, 1.6, 1, 4)
single('p_smoke', ss(.98, .1, r + (k - .5) * .5) * (.5 + .5 * k)); single('p_dust', ss(.95, .0, r + (k - .5) * .9) * k); single('p_glow', np.clip((1 / (1 + (r * 3.2) ** 2) - .089) * 1.1, 0, 1)); single('p_ring', ss(.70, .88, r) * ss(.97, .90, r)); single('p_spark', np.clip(1 - np.abs(y) * 7 / np.clip(1 - np.abs(x) ** 1.6, .02, 1), 0, 1) ** 1.4); single('p_debris', np.asarray(Image.fromarray((shard(203, 'metal')[..., 3] * 255).astype(np.uint8)).resize((256, 256), Image.BICUBIC)) / 255.)
if os.environ.get('PREVIEW'):
    a = sheet[..., 3:4]; from fluid import ramp
    Image.fromarray((np.clip((np.array([.30, .25, .19]) * (1 - a) + a * sheet[..., :1] * .62 + ramp(sheet[..., 1])) , 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).resize((2048, 1024), Image.LANCZOS).save(os.environ['PREVIEW'])
print('atlas', os.path.getsize(f'{OUT}/fx_atlas.png') // 1024, 'KB', len(regions), 'regions')
