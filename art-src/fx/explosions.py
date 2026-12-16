"""Volumetric effects: run `python3 art-src/fx/explosions.py <name>` (or `all`). Frames are cached in .work/fx and packed by atlas.py.

Fireballs, smoke and dust are swarms of growing lobes whose surfaces are pushed out by round billow noise, then volume
rendered. Heat lingers in the creases, so a fireball cracks into embers instead of fading evenly. fluid.py holds the renderer.
"""
import sys, os, subprocess
import numpy as np
from fluid import *

HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.path.join(HERE, '../../.work/fx'); M = 96

def bumps(cells, seed):
    """Tileable field of round bumps with sharp creases between them (1 - F1 squared)."""
    r = np.random.default_rng(seed); pts = r.random((cells, cells, cells, 3)).astype(np.float32); g = (np.arange(M, dtype=np.float32) + .5) / M * cells; z, y, x = np.meshgrid(g, g, g, indexing='ij'); iz, iy, ix = [a.astype(np.int32) for a in (z, y, x)]; best = np.full((M, M, M), 9., np.float32)
    for oz in (-1, 0, 1):
        for oy in (-1, 0, 1):
            for ox in (-1, 0, 1):
                cz, cy, cx = iz + oz, iy + oy, ix + ox; p = pts[cz % cells, cy % cells, cx % cells]; d = (cz + p[..., 0] - z) ** 2 + (cy + p[..., 1] - y) ** 2 + (cx + p[..., 2] - x) ** 2; best = np.minimum(best, d)
    return np.clip(1 - best * 1.15, 0, 1)

def billow(seed): return .56 * bumps(4, seed) + .29 * bumps(9, seed + 1) + .15 * bumps(19, seed + 2)

def sample(vol, z, y, x):
    """Periodic trilinear look-up; coordinates in tiles."""
    z, y, x = [(a % 1) * M for a in (z, y, x)]; iz, iy, ix = [np.minimum(a.astype(np.int32), M - 1) for a in (z, y, x)]; fz, fy, fx = z - iz, y - iy, x - ix; jz, jy, jx = (iz + 1) % M, (iy + 1) % M, (ix + 1) % M; f = vol.ravel(); s = M
    g = lambda a, b, c: np.take(f, (a * s + b) * s + c)
    return ((g(iz, iy, ix) * (1 - fx) + g(iz, iy, jx) * fx) * (1 - fy) + (g(iz, jy, ix) * (1 - fx) + g(iz, jy, jx) * fx) * fy) * (1 - fz) + ((g(jz, iy, ix) * (1 - fx) + g(jz, iy, jx) * fx) * (1 - fy) + (g(jz, jy, ix) * (1 - fx) + g(jz, jy, jx) * fx) * fy) * fz

class Cloud:
    def __init__(s, n, nz, seed): s.n, s.nz = n, nz; s.Z, s.Y, s.X = np.meshgrid(np.arange(nz, dtype=np.float32), np.arange(n, dtype=np.float32) - n / 2, np.arange(n, dtype=np.float32) - n / 2, indexing='ij'); s.noise = billow(seed); s.slow = bumps(3, seed + 9)
    def depth(s, lobes, k=.28):
        """Depth below the merged surface of all lobes (x, y, z, r), in cells; smooth union so they melt together."""
        acc = np.zeros((s.nz, s.n, s.n), np.float32); kk = k
        for x, y, z, r in lobes:
            m = r + 7.5 / k; lo = [max(0, int(c - m)) for c in (z, y + s.n / 2, x + s.n / 2)]; hi = [min(h, int(c + m) + 1) for c, h in zip((z, y + s.n / 2, x + s.n / 2), (s.nz, s.n, s.n))]
            if any(a >= b for a, b in zip(lo, hi)): continue
            w = tuple(slice(a, b) for a, b in zip(lo, hi)); q = np.sqrt((s.Z[w] - z) ** 2 + (s.Y[w] - y) ** 2 + (s.X[w] - x) ** 2); acc[w] += np.exp(np.clip((r - q) * kk, -12, 12))
        return np.log(np.maximum(acc, 1e-6)) / kk

def ease(t, k): return (1 - np.exp(-k * t)) / (1 - np.exp(-k))

def fireball(seed, n=136, frames=36, count=44, spread=.27, tall=1.0, size=256):
    r = np.random.default_rng(seed); c = Cloud(n, int(n * 1.05), seed); L = []
    for i in range(count):
        a = r.uniform(0, 2 * np.pi); e = np.arcsin(r.uniform(0, 1) ** .8); sp = r.uniform(.35, 1.0) ** .7; L.append((np.cos(a) * np.cos(e) * sp, np.sin(a) * np.cos(e) * sp, np.sin(e) * sp * tall, r.uniform(.45, 1.0) * (1.15 - .55 * sp), r.uniform(0, 1)))
    # a few fast ragged tongues break the silhouette
    for i in range(13): a = r.uniform(0, 2 * np.pi); e = r.uniform(.05, 1.15); sp = r.uniform(1.15, 1.62); L.append((np.cos(a) * np.cos(e) * sp, np.sin(a) * np.cos(e) * sp, np.sin(e) * sp * tall, r.uniform(.20, .38), r.uniform(0, 1)))
    out = []
    for f in range(frames):
        t = (f + .6) / frames; g = ease(t, 5.5); R = n * spread * (.16 + .84 * g); rise = n * .20 * t ** 1.5 * tall; lobes = []
        for dx, dy, dz, rr, j in L: lobes.append((dx * R * .82, dy * R * .82, 5 + dz * R * .86 + rise * (.4 + .8 * max(dz, 0)), rr * n * spread * .46 * (.26 + .74 * ease(t, 7)) * (1 + .20 * t)))
        dep = c.depth(lobes, .30); sc = n * .40 * (.35 + .65 * g) * (1 + .18 * t); zz = (c.Z - rise) / sc - t * .22; b = sample(c.noise, zz, c.Y / sc, c.X / sc); amp = n * .085 * (.5 + .5 * g); sd = dep + (b - .42) * amp * 1.5
        wear = np.clip((t - .42) / .58, 0, 1); sl = sample(c.slow, c.Z / (n * .5) - t * .3, c.Y / (n * .5) + .3, c.X / (n * .5)); sd = sd - wear ** 1.2 * n * .13 * (1.25 - sl * .9)
        den = np.clip(sd / (2.2 + 9 * wear), 0, 1) * (1 - .55 * wear) * (c.Z > 1)
        cool = 1.80 * np.exp(-t * 4.1) - .30; heat = np.clip(cool + 1.15 * np.exp(-t * 2.0) * (.50 - b) * 2.0 + np.clip(sd / (n * .10), 0, 1) * .40 * np.exp(-t * 4.0), 0, 1.5) * np.clip(sd / 2.0, 0, 1)
        img = render(den, heat, size, n * .98, .27, sigma=.42, glow=.30 * (1 - .25 * t), ambient=.30); img[..., 1] *= np.clip((1 - t) * 2.6, 0, 1); img[..., 3] *= np.clip((1 - t) * 3.2, 0, 1); out.append(img)
    return grow(out)

def smoke(seed, n=128, frames=16, size=256):
    """One rolling puff that swells, climbs a little and tears apart."""
    r = np.random.default_rng(seed); c = Cloud(n, n, seed); L = []
    for i in range(15): a = r.uniform(0, 6.283); q = r.uniform(0, 1) ** .6; L.append((np.cos(a) * q, np.sin(a) * q, r.uniform(-.4, .9), r.uniform(.5, 1.0)))
    out = []
    for f in range(frames):
        t = f / (frames - 1); g = ease(t, 2.2); R = n * (.10 + .15 * g); z0 = n * (.20 + .13 * t); lobes = [(x * R, y * R, z0 + z * R * .8, rr * n * (.105 + .055 * g)) for x, y, z, rr in L]
        dep = c.depth(lobes, .26); sc = n * (.40 + .16 * g); b = sample(c.noise, c.Z / sc - t * .42, c.Y / sc, c.X / sc + t * .05); sd = dep + (b - .40) * n * .13; sl = sample(c.slow, c.Z / (n * .55) - t * .4, c.Y / (n * .55) + .3, c.X / (n * .55)); sd -= t ** 1.4 * n * .15 * (1.2 - sl * .9)
        den = np.clip(sd / (3 + 12 * t), 0, 1) * (1 - .62 * t); img = render(den, den * 0, size, n * .98, .34, sigma=.26, ambient=.34); img[..., 1] = 0; img[..., 3] *= np.clip((1 - t) * 2.6 + .12, 0, 1); out.append(img)
    return grow(out)

def dust(seed, n=144, frames=16, size=256):
    """Low skirt of dirt thrown outwards along the ground."""
    nz = 52; r = np.random.default_rng(seed); c = Cloud(n, nz, seed); L = []
    for i in range(46): a = i / 46 * 6.283 + r.normal(0, .10); L.append((np.cos(a), np.sin(a), r.uniform(.72, 1.08), r.uniform(.4, 1.0), r.uniform(.1, 1)))
    for i in range(16): a = r.uniform(0, 6.283); L.append((np.cos(a), np.sin(a), r.uniform(.1, .6), r.uniform(.5, .9), r.uniform(.1, .8)))
    out = []
    for f in range(frames):
        t = (f + .5) / frames; g = ease(t, 3.6); R = n * (.06 + .32 * g); lobes = [(x * q * R, y * q * R, 3 + zz * n * .07 * (.4 + g), rr * n * (.035 + .048 * g)) for x, y, q, rr, zz in L]; dep = c.depth(lobes, .34); sc = n * .34; s = 1 + .9 * g; b = sample(c.noise, c.Z / sc - t * .3, c.Y / (sc * s), c.X / (sc * s)); sl = sample(c.slow, c.Z / (n * .5) + .2, c.Y / (n * .4), c.X / (n * .4))
        sd = dep + (b - .42) * n * .085 - t ** 1.2 * n * .085 * (1.35 - sl); den = np.clip(sd / (2.5 + 8 * t), 0, 1) * (1 - .7 * t) * (c.Z > 0); img = render(den, den * 0, size, n * .98, .44, sigma=.24, ambient=.42); img[..., 1] = 0; img[..., 3] *= np.clip((1 - t) * 2.0, 0, 1); out.append(img)
    return grow(out)

def flames(seed, n=96, frames=24, size=192):
    """Burning wreck fire. Every tongue lives a whole number of loops, so the strip is seamless by construction."""
    nz = 150; r = np.random.default_rng(seed); c = Cloud(n, nz, seed); L = [(r.normal(0, .5), r.normal(0, .32), r.random(), r.uniform(.5, 1), r.uniform(-1, 1), r.uniform(.6, 1.1)) for _ in range(64)]; out = []
    for f in range(frames):
        t = f / frames; lobes = []
        for x, y, ph, rr, w, sp in L:
            a = (t + ph) % 1; z = 5 + nz * .62 * sp * a ** 1.15; pull = 1 - .75 * a; rad = n * .072 * rr * np.clip(a * 7, 0, 1) * (1 - a) ** .75
            if rad > .8:
                px, py = x * n * .27 * pull + np.sin(6.283 * (a + ph)) * 5 * a + w * 6 * a, y * n * .24 * pull; lobes += [(px + w * q * 2, py, z + q * rad * 1.5, rad * (1 - .24 * q)) for q in range(4)]   # a tongue, not a ball
        dep = c.depth(lobes, .62); b = sample(c.noise, c.Z / 96 - t, c.Y / 34, c.X / 34); sd = dep + (b - .47) * 13; up = c.Z / nz; den = np.clip(sd / 5, 0, 1) * (.16 + .5 * np.clip(up * 2 - .7, 0, 1)); heat = np.clip(sd / 9, 0, 1) ** 1.2 * np.clip(1.25 - up * 1.5, 0, 1.1)
        img = render(den, heat, size, 92, .14, sigma=.10, glow=.072); out.append(img)
    return grow(out, feather=.05)

def splash(seed, n=144, frames=16, size=256):
    """Column of sea water with a ragged crown, falling back as drops."""
    nz = 140; r = np.random.default_rng(seed); c = Cloud(n, nz, seed); drops = []
    for i in range(760):
        crown = i < 470; a = r.uniform(0, 6.283); lump = 1 + .30 * np.sin(a * 5 + 1) + .22 * np.sin(a * 11 + 2); out_ = r.uniform(.45, 1.0) * lump if crown else r.uniform(0, .30) ** .8; up = r.uniform(.35, .95) * lump if crown else r.uniform(.5, 1.5); drops.append((np.cos(a) * out_, np.sin(a) * out_, up, r.uniform(.35, 1.0) ** 2))
    place = lambda d, t: (d[0] * n * (.05 + .40 * ease(min(t, 1), 1.6)), d[1] * n * (.05 + .40 * ease(min(t, 1), 1.6)), 2 + n * (1.62 * d[2] * t - 1.75 * t * t)); out = []
    for f in range(frames):
        t = (f + .7) / frames; lobes = []
        for d in drops:
            rad = n * .0215 * d[3] * (1 - .35 * t) * np.clip(t * 8, .4, 1)
            for q in range(4):   # each drop drags a thinning tail along its path
                x, y, z = place(d, max(0, t - q * .020))
                if z > -1: lobes.append((x, y, z, rad * (1 - .2 * q)))
        dep = c.depth(lobes, 1.0); b = sample(c.noise, c.Z / 90 + t, c.Y / 26, c.X / 26); core = n * .085 * np.clip(1 - t * 1.5, 0, 1); hgt = n * max(.02, 1.5 * t - 1.7 * t * t); col = core * np.clip(1.15 - c.Z / hgt, 0, 1) ** .6 - np.sqrt(c.X ** 2 + c.Y ** 2) - 6 * (c.Z > hgt) if core > 0 else np.full_like(c.X, -9)
        sd = np.maximum(dep, col + (b - .5) * 10) + (b - .5) * 2.6; den = np.clip(sd / 1.8, 0, 1) * (c.Z > 0) * .62
        fog = np.clip(c.depth([(d[0] * n * .34 * ease(t, 3), d[1] * n * .34 * ease(t, 3), 5 + 26 * t * d[2], n * .075) for d in drops[::30]], .25) / 12, 0, 1) * .085 * (1 - t) * (.2 + 1.6 * sample(c.noise, c.Z / 60 - t * .3, c.Y / 60 + t * .2, c.X / 60))
        img = render(den + fog, den * 0, size, n * .98, .25, sigma=.50, ambient=.60); img[..., 1] = 0; img[..., 3] *= np.clip((1 - t) * 3.0, 0, 1); out.append(img)
    return grow(out)

JOBS = dict(fireball_a=lambda: fireball(11, count=38, spread=.25, tall=.95), fireball_b=lambda: fireball(29, count=26, spread=.25, tall=.85), smoke_a=lambda: smoke(3), smoke_b=lambda: smoke(12), dust_a=lambda: dust(5), flames=lambda: flames(9), splash=lambda: splash(21))
COLS = dict(flames=8)

if __name__ == '__main__':
    names = sys.argv[1:] or ['all']
    if names == ['all']:
        ps = [subprocess.Popen([sys.executable, __file__, n]) for n in JOBS]; sys.exit(max(p.wait() for p in ps))
    from PIL import Image
    for n in names: f = JOBS[n](); save(f, n, CACHE); Image.fromarray(preview(f, COLS.get(n, 6 if len(f) == 36 else 4), smoke=dict(splash=(.9, .95, .97), fireball_a=(.20, .175, .16), fireball_b=(.20, .175, .16)).get(n, (.40, .36, .33)), bg=(.06, .22, .24) if n == 'splash' else (.47, .40, .30))).save(f'{CACHE}/{n}.png'); print(n, len(f), 'frames', flush=True)
