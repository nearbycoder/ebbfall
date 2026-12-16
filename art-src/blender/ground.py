"""EBBFALL ground textures: seamless 1024 px tiles covering 12 x 12 world units, colour + OpenGL normal map.

Plain Python (numpy + Pillow), no Blender needed:   python3 art-src/blender/ground.py [names...] [--preview DIR]
Everything is built on a torus: noise is shaped in the frequency domain, cells and stamps wrap around the edges.
"""
import math, os, sys
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); OUT = os.path.join(ROOT, 'game/Assets/Ebbfall/Resources/Art/Ground')
N = 2048; FINAL = 1024; UNITS = 12.0; U = N / UNITS            # working pixels per world unit
FY = np.fft.fftfreq(N, 1 / N)[:, None]; FX = np.fft.fftfreq(N, 1 / N)[None, :]; FR = np.hypot(FX, FY)
YY, XX = np.mgrid[0:N, 0:N].astype(np.float32)

# ---------------------------------------------------------------- noise on a torus
def unit(a): return (a - a.mean()) / (a.std() + 1e-9)
def spectral(seed, filt):
    return np.real(np.fft.ifft2(np.fft.fft2(np.random.default_rng(seed).standard_normal((N, N))) * filt)).astype(np.float32)
def noise(seed, wave, octave_fall=1.0, low=None):
    """Gaussian noise whose largest features are about `wave` units. octave_fall: 1 = natural, 2 = smooth blobs. Unit variance."""
    f0 = UNITS / wave; f = np.where(FR < 1, 1, FR); filt = 1 / (1 + (f / f0) ** (2 * octave_fall + 1)) ** 0.5 / 1; filt = np.where(FR < (low or f0 * 0.45), 0, filt); return unit(spectral(seed, filt))
def band(seed, lo, hi):
    """Noise limited to wavelengths between lo and hi units."""
    a, b = UNITS / hi, UNITS / lo; return unit(spectral(seed, np.exp(-((np.log(np.maximum(FR, .5)) - math.log(math.sqrt(a * b))) / (0.5 * math.log(b / a) + .05)) ** 2 * 1.5)))
def soft(seed, wave): return band(seed, wave * 0.6, wave * 1.7)
def blur(a, r):
    """Gaussian blur, r in world units."""
    s = r * U; return np.real(np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * (math.pi * FR * s / N) ** 2))).astype(np.float32)
def sample(a, x, y):
    x = np.mod(x, N); y = np.mod(y, N); x0 = np.floor(x).astype(np.int32); y0 = np.floor(y).astype(np.int32); fx = (x - x0).astype(np.float32); fy = (y - y0).astype(np.float32); x0 %= N; y0 %= N; x1 = (x0 + 1) % N; y1 = (y0 + 1) % N
    if a.ndim == 3: fx = fx[..., None]; fy = fy[..., None]
    return (a[y0, x0] * (1 - fx) + a[y0, x1] * fx) * (1 - fy) + (a[y1, x0] * (1 - fx) + a[y1, x1] * fx) * fy
def warp(a, dx, dy): return sample(a, XX + dx * U, YY + dy * U)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): t = t[..., None] if (np.ndim(t) == 2 and (np.ndim(a) == 3 or np.ndim(a) == 1)) else t; return a * (1 - t) + b * t
def lin(h): h = h.lstrip('#'); v = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32); return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4).astype(np.float32)
def to_srgb(a): a = np.clip(a, 0, 1); return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)

def voronoi(seed, cells, jitter=0.85, dx=0, dy=0, squash=None):
    """Worley cells on a cells x cells wrapped grid. Returns distance to border (world units), cell id, distance to seed (units), offsets to seed."""
    g = np.random.default_rng(seed); pts = (np.stack(np.meshgrid(np.arange(cells), np.arange(cells), indexing='xy'), -1) + 0.5 + (g.random((cells, cells, 2)) - 0.5) * jitter).astype(np.float32)
    px = (XX + dx * U) / N * cells; py = (YY + dy * U) / N * cells; cx = np.floor(px).astype(np.int32); cy = np.floor(py).astype(np.int32)
    best = np.full((N, N), 1e9, np.float32); bid = np.zeros((N, N), np.int32); bx = np.zeros((N, N), np.float32); by = np.zeros((N, N), np.float32); cand = []
    for oy in range(-2, 3):
        for ox in range(-2, 3):
            ix, iy = cx + ox, cy + oy; w = pts[iy % cells, ix % cells]; vx = w[..., 0] + (ix // cells) * cells - px; vy = w[..., 1] + (iy // cells) * cells - py; d = vx * vx + vy * vy; i = (iy % cells) * cells + ix % cells
            cand.append((ox, oy)); m = d < best; best = np.where(m, d, best); bid = np.where(m, i, bid); bx = np.where(m, vx, bx); by = np.where(m, vy, by)
    edge = np.full((N, N), 1e9, np.float32)
    for ox, oy in cand:                                                        # exact distance to the nearest bisector
        ix, iy = cx + ox, cy + oy; w = pts[iy % cells, ix % cells]; vx = w[..., 0] + (ix // cells) * cells - px; vy = w[..., 1] + (iy // cells) * cells - py; ex = vx - bx; ey = vy - by; l = np.sqrt(ex * ex + ey * ey); m = l > 1e-4
        edge = np.where(m, np.minimum(edge, ((bx + vx) * 0.5 * ex + (by + vy) * 0.5 * ey) / np.maximum(l, 1e-4)), edge)
    k = UNITS / cells; return edge * k, bid, np.sqrt(best) * k, bx * k, by * k
def rnd(ids, seed): n = int(ids.max()) + 1; return np.random.default_rng(seed).random(n).astype(np.float32)[ids]

def stamp(h, col, seed, count, size, shape, colors, height=0.02, mask=None, alpha=1.0, shade=0.35):
    """Scatter small shapes (shells, pebbles, flecks). shape(u, v, rng) -> (coverage 0..1, profile 0..1) in local coordinates -1..1."""
    g = np.random.default_rng(seed); made = 0; tries = 0
    while made < count and tries < count * 30:
        tries += 1; x, y = g.random(2) * N
        if mask is not None and g.random() > mask[int(y), int(x)]: continue
        r = g.uniform(*size) * U; R = int(r * 1.5) + 2; iy = np.arange(int(y) - R, int(y) + R + 1); ix = np.arange(int(x) - R, int(x) + R + 1); Y, X = np.meshgrid(iy - y, ix - x, indexing='ij'); a = g.random() * 2 * math.pi; c, s = math.cos(a), math.sin(a)
        u = (X * c + Y * s) / r; v = (-X * s + Y * c) / r; cov, prof = shape(u, v, g); sel = np.ix_(iy % N, ix % N); cc = lin(colors[g.integers(len(colors))]) * g.uniform(0.85, 1.12); lit = 1 + shade * (np.roll(prof, (-1, -1), (0, 1)) - np.roll(prof, (1, 1), (0, 1))) * r * 0.35
        # soft contact shadow on the lower right
        sh = np.roll(cov, (max(1, int(r * 0.22)), max(1, int(r * 0.22))), (0, 1)) * (1 - cov); col[sel] *= (1 - 0.38 * alpha * sh)[..., None]; w = (cov * alpha)[..., None]; col[sel] = col[sel] * (1 - w) + (cc * np.clip(lit, 0.55, 1.35)[..., None]) * w; h[sel] = np.maximum(h[sel], h[sel] * (1 - cov) + cov * (h[sel] + prof * height)); made += 1
def aa(d, w=0.12): return np.clip(0.5 - d / w, 0, 1)
def pebble(u, v, g):
    e = g.uniform(0.6, 0.95); w = 1 + 0.12 * np.sin(3 * np.arctan2(v, u) + g.random() * 6); d = np.hypot(u, v / e) * w; return aa(d - 0.9, 0.3), np.sqrt(np.clip(1 - d * d, 0, 1))
def fan_shell(u, v, g):
    r = np.hypot(u, v + 0.7) / 1.5; a = np.arctan2(u, v + 0.7); lim = 0.85; ribs = 0.5 + 0.5 * np.cos(a * 22); edge = 0.96 + 0.04 * np.cos(a * 22); cov = aa(r - edge, 0.16) * aa(np.abs(a) - lim, 0.2); return cov, cov * (0.55 + 0.45 * ribs) * np.clip(r * 1.4, 0, 1)
def sliver(u, v, g):
    d = np.abs(np.hypot(u, v - 0.9) - 1.0) - 0.2 * np.clip(1 - u * u, 0, 1); cov = aa(d, 0.16) * aa(np.abs(u) - 0.85, 0.2); return cov, cov
def spiral(u, v, g):
    w = 0.42 * (1 - (u + 1) / 2) + 0.04; d = np.abs(v) - w; cov = aa(d, 0.16) * aa(np.abs(u) - 0.95, 0.15); return cov, cov * (0.6 + 0.4 * np.cos(u * 16 + v * 3)) * np.sqrt(np.clip(1 - (v / (w + 1e-3)) ** 2, 0, 1))
def ring(u, v, g):
    r = np.hypot(u, v); cov = aa(r - 0.95, 0.25); return cov, np.where(r < 0.35, 0.1, np.clip(1.25 - r, 0, 1)) * cov
def angular(u, v, g):
    n = g.integers(4, 7); a = g.random(); d = np.full(u.shape, -9.0)
    for i in range(n): t = (i + a + g.uniform(-.25, .25)) / n * 2 * math.pi; d = np.maximum(d, u * math.cos(t) + v * math.sin(t) - g.uniform(0.6, 0.95))
    return aa(d, 0.2), np.clip(-d * 2.2, 0, 1) ** 0.6

# ---------------------------------------------------------------- output
def normals(h, strength):
    """h in world units. Image rows run down, so +Y (up) is the negative row direction."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5 * U * strength; dy = -(np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5 * U * strength
    n = np.stack([-dx, -dy, np.ones_like(h)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)
def half(a): k = N // FINAL; return a.reshape(FINAL, k, FINAL, k, -1).mean((1, 3))
def relief(h, strength, amount):
    """Light from the upper left baked gently into the colour so the surface reads even in flat light."""
    n = normals(h, strength); l = np.array([-0.48, 0.46, 0.745]); s = (n[..., 0] * l[0] + n[..., 1] * l[1] + n[..., 2] * l[2]) / l[2]; return 1 + (np.clip(s, 0.3, 1.8) - 1) * amount
def write(name, col, h, strength=1.0, keep_mean=None):
    if keep_mean: col = col * (lin(keep_mean) / col.mean((0, 1)))
    c = to_srgb(half(col)); n = half(normals(h, strength)); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    os.makedirs(OUT, exist_ok=True); dither = (np.random.default_rng(1).random(c.shape) - 0.5) / 255
    Image.fromarray(np.uint8(np.clip((c + dither) * 255 + .5, 0, 255))).save(f'{OUT}/{name}.png', optimize=True); Image.fromarray(np.uint8(np.clip((n * .5 + .5) * 255 + .5, 0, 255))).save(f'{OUT}/{name}_n.png', optimize=True); print('SAVED', name, (c.mean((0, 1)) * 255).round(), 'std', (c.std((0, 1)) * 255).round(1))
def flatten(col, r=3.0, keep=0.25):
    """Remove big soft blotches that would betray the tile, keep the fine detail."""
    big = np.stack([blur(col[..., i], r) for i in range(3)], -1); return col / big * (col.mean((0, 1)) * (1 - keep) + big * keep)

# ---------------------------------------------------------------- surfaces
def ripples(seed, wave, angle, spread=0.5, wander=0.35):
    """Phase of wind/wave ripples with natural forks. From a one-sided band of the spectrum, so amplitude can be normalised away."""
    f0 = UNITS / wave; a = math.radians(angle); kx, ky = math.cos(a), math.sin(a); along = FX * kx + FY * ky; across = -FX * ky + FY * kx
    filt = np.exp(-((along - f0) / (f0 * wander)) ** 2 - (across / (f0 * spread)) ** 2); g = np.random.default_rng(seed); z = np.fft.ifft2(np.fft.fft2(g.standard_normal((N, N))) * filt); return np.angle(z).astype(np.float32), unit(np.abs(z).astype(np.float32))

def silt():
    ph, amp = ripples(11, 0.42, 62, 0.42, 0.3); ph2, _ = ripples(12, 0.17, 80, 0.5, 0.4); t = (ph / math.pi + 1) / 2
    prof = np.where(t < 0.68, ss(0, 0.68, t), 1 - ss(0.68, 1, t))                        # long stoss side, short lee side
    where = ss(-0.9, 0.8, noise(13, 3.2, 1.6) + 0.35 * amp); grain = band(14, 0.012, 0.05); lumps = noise(15, 0.5, 0.8); soft = noise(16, 2.4, 1.6)
    h = prof * 0.035 * (0.22 + 0.78 * where) + (1 - where) * 0.007 * np.sin(ph2) + 0.006 * lumps + 0.0016 * grain + 0.02 * soft
    col = np.ones((N, N, 3), np.float32) * lin('#BCAC92'); crest = (prof - 0.5) * (0.25 + 0.75 * where); col *= (1 + 0.16 * crest + 0.028 * lumps + 0.035 * grain)[..., None]
    col = mix(col, lin('#A08B6E') * np.ones(3), 0.35 * ss(0.3, 1.5, -prof * 2 + 1 + 0.4 * lumps) * where); col = mix(col, lin('#CDBFA6'), 0.32 * ss(0.2, 1.6, soft)); col = mix(col, lin('#A99C88'), 0.28 * ss(0.4, 1.8, -soft + .3 * lumps))
    speck = band(17, 0.02, 0.05); col *= (1 - 0.25 * ss(2.1, 3.2, speck))[..., None]; col *= (1 + 0.28 * ss(2.2, 3.3, -speck))[..., None]
    m = ss(-0.6, 1.2, noise(18, 1.6, 1.2)); trough = 1 - 0.75 * prof
    stamp(h, col, 1, 520, (0.012, 0.028), pebble, ['#8C7C68', '#75695C', '#A99880', '#C9BEA9', '#6A625A'], 0.012, trough)
    stamp(h, col, 2, 150, (0.02, 0.05), sliver, ['#E9DFCC', '#DDD0B8', '#F0E8DA'], 0.01, m * trough); stamp(h, col, 3, 54, (0.035, 0.07), fan_shell, ['#E8DCC6', '#DFC7AE', '#D8CDBA', '#E6CDB8'], 0.016, m); stamp(h, col, 4, 34, (0.04, 0.075), spiral, ['#E2D5BE', '#CDB79A', '#D9C9B4'], 0.018, m)
    stamp(h, col, 5, 26, (0.018, 0.03), ring, ['#8E7B63', '#97866D'], 0.012, 1 - m, 0.8)          # worm casts
    col = flatten(col, 2.2, 0.4); col *= relief(h, 1.5, 0.75)[..., None]; write('silt', col, h, 1.3, '#B8A88F')

def salt():
    wx, wy = soft(21, 0.8) * 0.05 + soft(35, 0.16) * 0.007, soft(22, 0.8) * 0.05 + soft(36, 0.16) * 0.007; e, i, _, _, _ = voronoi(23, 8, 0.82, wx, wy); e2, i2, _, _, _ = voronoi(26, 23, 0.9, wx * 1.2, wy * 1.2)
    g = band(27, 0.015, 0.05); cr = band(28, 0.04, 0.12); lumps = noise(29, 0.7, 0.9); big = noise(30, 2.6, 1.6); vary = soft(33, 1.0)
    wdt = 0.05 * np.clip(1 + 0.45 * vary, 0.35, 2); ridge = np.clip(1 - e / wdt, 0, 1) ** 0.8; lip = np.exp(-(e / 0.2) ** 2); split = np.exp(-(e / 0.009) ** 2) * ss(-0.3, 0.6, soft(31, 0.6)); sel = ss(0.35, 0.6, rnd(i, 13)); fine = np.clip(1 - e2 / 0.022, 0, 1) * sel * ss(0.08, 0.2, e)
    blister = ss(1.2, 2.4, band(34, 0.08, 0.2)) * (1 - lip); h = 0.05 * ridge * (1 + 0.2 * cr) + 0.018 * lip - 0.03 * split + 0.014 * fine + 0.012 * blister + 0.0022 * cr + 0.0007 * g + 0.005 * lumps
    col = np.ones((N, N, 3), np.float32) * lin('#D8CCB7'); col *= (0.94 + 0.12 * rnd(i, 5))[..., None]; col = mix(col, lin('#C9B79E'), 0.3 * ss(0.2, 1.6, big + .4 * lumps)); col = mix(col, lin('#D3BFB6'), 0.35 * ss(0.5, 1.8, -big + .3 * cr))
    col = mix(col, lin('#B5A58B'), 0.5 * ss(0.07, 0.26, e) * ss(-0.7, 1.5, lumps + 0.3 * cr) * (1 - fine)); col = mix(col, lin('#F6F0E4'), np.clip(0.95 * ss(0, 0.6, ridge) + 0.22 * lip + 0.55 * fine + 0.35 * blister, 0, 1)); col = mix(col, lin('#8A7862'), 0.7 * split)
    col *= (1 + 0.025 * g + 0.025 * cr)[..., None]; spark = band(32, 0.015, 0.03); col = mix(col, lin('#FFFDF6'), 0.55 * ss(2.6, 3.3, spark)); stamp(h, col, 6, 150, (0.016, 0.04), angular, ['#FBF7EE', '#EFE6D6', '#B7A68D'], 0.02)
    col = flatten(col, 2.4, 0.35); col *= relief(h, 1.2, 0.7)[..., None]; write('salt', col, h, 1.0, '#D6CAB6')

def cracked():
    wx, wy = soft(41, 0.6) * 0.045, soft(42, 0.6) * 0.045; jx, jy = soft(51, 0.14) * 0.008, soft(52, 0.14) * 0.008; e, i, d, ox, oy = voronoi(43, 13, 0.9, wx + jx, wy + jy); e2, i2, _, _, _ = voronoi(44, 34, 0.92, wx * 1.2 + jx, wy * 1.2 + jy); lumps = noise(45, 0.5, 0.9); g = band(46, 0.012, 0.05); fl = soft(48, 0.12)
    w1 = 0.026 + 0.009 * np.clip(soft(49, 1.4), -1.5, 2); crack = 1 - ss(w1 * 0.75, w1 * 1.15, e); on = ss(0.45, 0.5, rnd(i, 7)); hair = (1 - ss(0.005, 0.014, e2)) * on * (1 - crack) * ss(-0.8, 0.2, soft(53, 0.5))
    curl = np.exp(-((e - w1) / 0.09) ** 2) * (e > w1 * 0.8); tilt = (ox * (rnd(i, 8) - .5) + oy * (rnd(i, 9) - .5)) * 0.07
    h = (1 - crack) * (0.05 + 0.024 * curl + tilt + 0.005 * lumps) - 0.014 * hair + 0.0009 * g; col = np.ones((N, N, 3), np.float32) * lin('#A8947A')
    col *= (0.88 + 0.22 * rnd(i, 10))[..., None]; col = mix(col, lin('#B7A78F'), 0.45 * ss(0.5, 0.95, rnd(i, 11))); col = mix(col, lin('#947A5E'), 0.35 * ss(0.65, 1, rnd(i, 12))); col = mix(col, lin('#CDBEA5'), 0.45 * curl * ss(-1.4, 1, lumps + fl * .3)); col = mix(col, lin('#8E7B65'), 0.3 * ss(0.3, 1.6, lumps)); col *= (1 + 0.035 * g)[..., None]
    col = mix(col, lin('#79634D'), 0.75 * hair); col = mix(col, lin('#5A483C'), 0.93 * crack); col = mix(col, lin('#8E7A62'), 0.6 * crack * ss(0.2, 1.0, soft(50, 0.7)))     # silt blown into the cracks
    stamp(h, col, 7, 240, (0.012, 0.03), pebble, ['#75644F', '#C6B79E', '#8B7963'], 0.012); stamp(h, col, 8, 30, (0.03, 0.055), sliver, ['#E9DFCC', '#DDD0B8'], 0.01)
    col = flatten(col, 2.2, 0.3); col *= relief(h, 1.1, 0.75)[..., None]; write('cracked', col, h, 1.0, '#A28E75')

def road():
    g = band(61, 0.012, 0.04); lumps = noise(62, 0.6, 0.9); big = noise(63, 2.2, 1.5); wx, wy = noise(64, 0.2, 1) * 0.01, noise(65, 0.2, 1) * 0.01
    e1, i1, d1, _, _ = voronoi(66, 96, 0.95, wx, wy); e2, i2, d2, _, _ = voronoi(67, 170, 0.95, wx, wy); c1 = rnd(i1, 1); c2 = rnd(i2, 2); s1 = (c1 > 0.62) * ss(0.004, 0.03, e1) * (0.35 + 0.65 * rnd(i1, 3)); s2 = ss(0.002, 0.018, e2) * (c2 > 0.25)
    rut = np.zeros((N, N), np.float32)                                                   # pairs of wheel lines that wind round the torus and close on themselves
    for k, (a, b, o) in enumerate([(1, 0, 0.18), (1, 0, 0.67), (0, 1, 0.31), (0, 1, 0.8), (1, 1, 0.45), (1, -1, 0.12)]):
        wob = soft(70 + k, 4.5) * 0.2; phase = (a * YY - b * XX) / N + o + wob / UNITS if a and b else ((YY if a else XX) / N + o + wob / UNITS); L = math.hypot(a, b); dist = (np.mod(phase, 1) - 0.5) * UNITS / L
        for s in (-0.55, 0.55): rut = np.maximum(rut, np.exp(-((dist - s) / 0.14) ** 4) * (0.75 if k > 3 else 1.0))
    rut *= ss(-1.5, 0.2, soft(77, 1.3)); tread = 0.5 + 0.5 * np.sin((XX + YY * 0.35) / U * 2 * math.pi * 5)
    patch = ss(1.15, 1.35, soft(78, 1.1) + 0.12 * lumps); loose = np.clip(1 - rut * 0.9 - patch * 0.85, 0, 1)
    h = 0.02 * s1 * loose + 0.01 * s2 * (0.3 + 0.7 * loose) - 0.026 * blur(rut, 0.02) + 0.004 * rut * tread + 0.012 * patch + 0.006 * lumps + 0.001 * g
    col = np.ones((N, N, 3), np.float32) * lin('#9A8D7B'); st = np.stack([0.8 + 0.4 * c2, 0.8 + 0.39 * c2, 0.81 + 0.37 * c2], -1); col *= 1 + (st - 1) * (0.35 + 0.65 * loose)[..., None] * 0.75; col *= (1 - 0.3 * (1 - ss(0.002, 0.016, e2)) * (0.3 + 0.7 * loose))[..., None]
    tint = mix(mix(np.ones((N, N, 3), np.float32) * lin('#A79C8C'), lin('#7B736A'), ss(0.35, 0.4, rnd(i1, 4))), lin('#B9A88C'), ss(0.75, 0.8, rnd(i1, 5))); col = mix(col, tint * (0.85 + 0.3 * rnd(i1, 6))[..., None], np.clip(s1 * 1.8, 0, 1) * loose)
    col = mix(col, lin('#857660'), 0.6 * rut); col *= (1 - 0.07 * rut * tread)[..., None]; col = mix(col, lin('#857B6D'), 0.55 * patch); col *= (1 + 0.035 * g * (1 + rut) + 0.03 * lumps)[..., None]; col = mix(col, lin('#B8A88F'), 0.16 * ss(0.3, 1.8, big)); stamp(h, col, 9, 170, (0.02, 0.045), angular, ['#A99E8E', '#776E64', '#C3B69F', '#8C8072'], 0.02, loose)
    col = flatten(col, 1.2, 0.15); col *= relief(h, 1.3, 0.75)[..., None]; write('road', col, h, 1.1, '#968A79')

def rock():
    """Basalt pavement: stacked bedding sheets with sharp broken edges, joints and barnacle colonies."""
    wx, wy = soft(81, 1.2) * 0.05, soft(82, 1.2) * 0.05; jx, jy = band(96, 0.05, 0.22) * 0.012, band(97, 0.05, 0.22) * 0.012; lumps = noise(85, 0.5, 0.9); g = band(86, 0.012, 0.04); gr = band(98, 0.06, 0.2); col = np.ones((N, N, 3), np.float32) * lin('#5C5B59'); h = np.zeros((N, N), np.float32); lip = h.copy(); foot = h.copy(); fr = h.copy()
    for k, (cells, share) in enumerate(((7, 1.0), (9, 0.52), (12, 0.42), (17, 0.3))):                     # each sheet keeps only some of its broken slabs, the rest shows the one below
        e, i, _, ox, oy = voronoi(120 + k, cells, 0.98, wx * (1 + k * .3) + jx, wy * (1 - k * .2) + jy); keep = (rnd(i, 30 + k) < share).astype(np.float32); side = np.clip(blur(keep, 0.012), 0, 1); inside = ss(0.45, 0.55, side)
        tilt = (ox * (rnd(i, 40 + k) - .5) + oy * (rnd(i, 50 + k) - .5)) * 0.10; h = np.where(inside > 0.5, h * 0.35 + 0.045 * (k + 1) + tilt, h); t = mix(mix(lin('#64625E') * np.ones((N, N, 3), np.float32), lin('#6B635A'), ss(0.4, 1, rnd(i, 60 + k))), lin('#5B5D5F'), ss(0.45, 1, rnd(i, 70 + k))) * (0.86 + 0.28 * rnd(i, 80 + k))[..., None]
        col = mix(col, t, inside); soft_out = blur(keep, 0.05) * (1 - inside); foot = np.maximum(foot * (1 - inside), np.clip(soft_out * 2.2, 0, 1)); edge_in = inside * np.clip((1 - blur(keep, 0.03)) * 2.4, 0, 1); lip = np.maximum(lip * (1 - inside), edge_in); fr = np.maximum(fr * (1 - inside), inside * (1 - ss(0.005, 0.016, e)) * 0.8)
    e2, _, _, _, _ = voronoi(88, 23, 0.95, wx * 1.4 + jx, wy * 1.4 + jy); fr2 = (1 - ss(0.003, 0.011, e2)) * ss(0.35, 0.8, soft(89, 1.0)); pits = ss(1.9, 2.8, band(90, 0.03, 0.08)); h = blur(h, 0.008) + 0.006 * lumps + 0.0045 * gr + 0.0012 * g - 0.03 * fr - 0.014 * fr2 - 0.01 * pits
    col *= (1 + 0.035 * g + 0.05 * gr + 0.05 * lumps)[..., None]; col = mix(col, lin('#A0978A'), 0.5 * lip * ss(-1.0, 0.8, lumps + gr * .4)); col *= (1 - 0.5 * foot)[..., None]; col = mix(col, lin('#A99A83'), 0.6 * np.clip(foot + fr * .4, 0, 1) * ss(0.0, 1.0, soft(94, 1.0)))         # silt caught under the risers
    col *= (1 - 0.6 * fr)[..., None]; col *= (1 - 0.42 * fr2)[..., None]; col *= (1 - 0.35 * pits)[..., None]; cl = ss(0.7, 1.7, soft(95, 0.6)) * (1 - fr)
    stamp(h, col, 10, 950, (0.016, 0.036), ring, ['#B5AB9B', '#A39A8B', '#C4BAA9', '#928A7D'], 0.02, cl, 0.85); stamp(h, col, 11, 110, (0.02, 0.05), angular, ['#6F6A64', '#57585A', '#7F7568'], 0.02, 1 - cl)
    col = flatten(col, 1.8, 0.25); col *= relief(h, 0.9, 0.8)[..., None]; write('rock', col, h, 0.85, '#625F5B')
def deck():
    rows = 24; pw = UNITS / rows; yu = YY / U; xu = XX / U; r = np.minimum((yu / pw).astype(np.int32), rows - 1); fy = yu / pw - r; g = np.random.default_rng(101); jid = np.zeros((N, N), np.int32); jd = np.full((N, N), 9, np.float32)
    for k in range(rows):                                                                # butt joints sit on the beams, staggered
        js = np.sort(g.choice(np.arange(0, 12, 1.5), 3, replace=False)) + 0.35; m = r == k; x = xu[m]; idx = np.searchsorted(js, x) % 3; jid[m] = k * 3 + idx; jd[m] = np.min([np.abs((x - j + 6) % 12 - 6) for j in js], 0)
    seam = np.minimum(np.minimum(fy, 1 - fy) * pw, jd); off = (rnd(jid, 1) * 60).astype(np.float32); gx = noise(102, 2.2, 1.0); grain_src = spectral(103, np.exp(-(FX / 26) ** 2) * np.exp(-((np.abs(FY) - 170) / 130) ** 2)); grain_src = unit(grain_src); grain = sample(grain_src, XX + off * 37, YY + off * 11 + gx * 5); fig = sample(noise(104, 0.9, 1.1), XX * 0.5 * 2 + off * 53, YY * 2 + off * 29)
    tone = rnd(jid, 2); bow = np.sin(np.clip(fy, 0, 1) * math.pi) ** 0.5; gap = 1 - ss(0.008, 0.022, seam + 0.003 * noise(105, 0.3, 1)); worn = ss(0.2, 1.8, noise(106, 1.6, 1.2)); h = 0.03 * bow + 0.0016 * grain - 0.05 * gap + 0.012 * (rnd(jid, 3) - .5)
    col = np.ones((N, N, 3), np.float32) * lin('#8F7E68'); col *= (0.78 + 0.42 * tone)[..., None]; col = mix(col, lin('#9C958A'), 0.65 * ss(0.4, 0.9, rnd(jid, 4))); col = mix(col, lin('#7A5E44'), 0.5 * ss(0.78, 0.95, rnd(jid, 5))); col *= (1 + 0.1 * grain)[..., None]; col *= (1 - 0.3 * ss(1.0, 2.0, np.sin(fig * 9) * 0.5 + grain * .7))[..., None]; col = mix(col, lin('#B5A68E'), 0.35 * worn); col = mix(col, lin('#2B2622'), 0.9 * gap)
    nails = np.zeros((N, N), np.float32); nx = np.minimum(np.mod(xu - 0.35 + 0.1, 1.5), 1.5 - np.mod(xu - 0.35 + 0.1, 1.5)); nx2 = np.minimum(np.mod(xu - 0.35 - 0.1, 1.5), 1.5 - np.mod(xu - 0.35 - 0.1, 1.5)); nyy = np.minimum(np.abs(fy - 0.22), np.abs(fy - 0.78)) * pw; nd = np.hypot(np.minimum(nx, nx2), nyy); col = mix(col, lin('#4A3A2E'), 0.8 * (1 - ss(0.012, 0.024, nd))); col = mix(col, lin('#6B4B34'), 0.25 * (1 - ss(0.02, 0.07, nd)))
    # steel: two riveted straps and a few repair plates
    steel = np.zeros((N, N), np.float32); sd = np.full((N, N), 9, np.float32); sh = np.zeros((N, N), np.int32); riv = np.full((N, N), 9, np.float32)
    def plate(cx, cy, w, hh, n):
        nonlocal steel, sd, sh, riv
        dx = np.abs((xu - cx + 6) % 12 - 6) - w / 2; dy = (np.abs((yu - cy + 6) % 12 - 6) - hh / 2) if hh < 12 else np.full((N, N), -9, np.float32); d = np.maximum(dx, dy); m = d < 0; sd = np.where(m, -d, sd); sh = np.where(m, n, sh); steel = np.maximum(steel, m.astype(np.float32))
        lx = (xu - cx + 6) % 12 - 6; ly = (yu - cy + 6) % 12 - 6; pitch = 0.5 if hh >= 12 else 0.3
        ry = np.minimum(np.mod(yu, pitch), pitch - np.mod(yu, pitch)) if hh >= 12 else np.abs(np.mod(ly + hh / 2 - 0.1, pitch) - pitch / 2) - 0; a = np.hypot(np.abs(lx) - (w / 2 - 0.11), ry if hh >= 12 else (np.mod(ly + pitch / 2, pitch) - pitch / 2)); riv = np.where(m, np.minimum(riv, a), riv)
        if hh < 12: b = np.hypot(np.abs(ly) - (hh / 2 - 0.11), np.mod(lx + pitch / 2, pitch) - pitch / 2); riv = np.where(m, np.minimum(riv, b), riv)
    plate(3.2, 0, 0.8, 12, 1); plate(9.2, 0, 0.8, 12, 2); plate(6.1, 2.5, 1.9, 1.0, 3); plate(11.6, 7.25, 1.5, 1.5, 4); plate(5.4, 9.5, 1.2, 1.0, 5); plate(1.0, 4.75, 1.1, 0.5, 6)
    lumps = noise(107, 0.5, 0.9); g2 = band(108, 0.012, 0.05); rust = ss(0.1, 1.3, noise(109, 0.9, 1.0) + 0.9 * np.exp(-(sd / 0.12) ** 2) + .25 * g2); sc = np.ones((N, N, 3), np.float32) * lin('#7A7973'); sc *= (0.86 + 0.28 * np.random.default_rng(5).random(8).astype(np.float32)[sh])[..., None]
    diam = ((np.mod(xu * 7 + np.floor(yu * 7) * .5, 1) - .5) ** 2 * 3 + (np.mod(yu * 7, 1) - .5) ** 2 * 14); tread = (1 - ss(0.25, 0.5, diam)) * (sh >= 3); sc *= (1 + 0.14 * tread + 0.05 * lumps + 0.04 * g2)[..., None]; sc = mix(sc, lin('#7D5A42'), 0.6 * rust); sc = mix(sc, lin('#A8A59C'), 0.4 * ss(0.6, 1.8, lumps) * (1 - rust)); rv = 1 - ss(0.028, 0.044, riv); sc = mix(sc, lin('#97938A'), 0.6 * rv); sc *= (1 - 0.35 * (np.exp(-((riv - 0.055) / 0.014) ** 2)))[..., None]; sc *= (1 - 0.4 * (1 - ss(0.0, 0.02, sd)))[..., None]
    ao = blur(steel, 0.05) * (1 - steel); col *= (1 - 0.6 * np.clip(ao * 1.6, 0, 1))[..., None]; col = mix(col, sc, steel); h = h * (1 - steel) + steel * (0.055 + 0.018 * rv * np.sqrt(np.clip(1 - (riv / 0.045) ** 2, 0, 1)) + 0.006 * tread + 0.002 * lumps)
    col = mix(col, lin('#B8A88F'), 0.3 * ss(0.5, 1.8, noise(110, 1.1, 1.0)) * (1 - 0.5 * steel)); col *= relief(h, 0.9, 0.65)[..., None]; write('deck', col, h, 0.9, '#8A7C6A')

def water():
    """Ripple normals: two crossing wave trains with rounded troughs and pinched crests, plus a little wind chop."""
    ang = np.arctan2(FY, FX); lobes = lambda a: np.exp(-((np.angle(np.exp(1j * (ang - math.radians(a)))) / 0.5) ** 2)) + np.exp(-((np.angle(np.exp(1j * (ang - math.radians(a + 180)))) / 0.5) ** 2))
    def train(seed, wave, a, wide=0.45): return unit(spectral(seed, np.exp(-((np.log(np.maximum(FR, .5)) - math.log(UNITS / wave)) / wide) ** 2) * lobes(a)))
    a = train(201, 1.9, 52); b = train(202, 1.05, 20); c = train(203, 0.5, 70, 0.4); d = train(204, 0.24, 40, 0.35); pinch = lambda w: 1 - np.sqrt(0.12 + (1 - np.sin(np.clip(w, -2.4, 2.4) * 0.65)) * 0.5)
    push = blur(a, 0.05) * 0.06; h = 0.055 * pinch(a) + 0.034 * pinch(warp(b, push, push)) + 0.011 * pinch(warp(c, push, -push)) + 0.0024 * d; h = blur(h, 0.012)
    n = half(normals(h, 2.4)); n /= np.linalg.norm(n, axis=-1, keepdims=True); Image.fromarray(np.uint8((n * .5 + .5) * 255 + .5)).save(f'{OUT}/water_n.png', optimize=True); print('SAVED water_n tilt', np.abs(n[..., :2]).mean().round(3))

def foam():
    """Lace: rounded bubbles of several sizes cut out of a foam film. Continuous everywhere, so the water shader can mask it by shore distance."""
    wx, wy = soft(211, 1.4) * 0.12 + soft(221, 0.35) * 0.012, soft(212, 1.4) * 0.12 + soft(222, 0.35) * 0.012; raft = unit(soft(213, 2.2) + soft(223, 0.8) * 0.5); solid = np.zeros((N, N), np.float32)
    # each scale punches rounded holes: hole = well inside a cell. Film remains where no scale punches.
    def film(seed, cells, w): e, i, d, _, _ = voronoi(seed, cells, 0.9, wx, wy); r = e - 0.22 * np.clip(d - 0.55 * UNITS / cells, 0, 9); return 1 - ss(w - 0.004, w + 0.016, r), i
    big, _ = film(215, 12, 0.026 * (1 + 0.55 * np.clip(raft, -1.2, 2))); mid, im_ = film(216, 27, 0.016 * (1 + 0.5 * np.clip(raft, -1.2, 2))); small, _ = film(217, 62, 0.009 * (1 + 0.5 * np.clip(raft, -1, 2)))
    a = np.maximum(big * (0.55 + 0.45 * ss(-1.6, 0, raft)), np.maximum(mid * 0.95 * ss(-0.3, 0.45, raft), small * 0.85 * ss(0.75, 1.5, raft))); e, i, d, _, _ = voronoi(218, 110, 0.9, wx, wy); a = np.maximum(a, 0.7 * (1 - ss(0.014, 0.028, d)) * (rnd(i, 3) > 0.6) * ss(-0.2, 0.8, raft)); a *= 0.86 + 0.14 * np.clip(band(224, 0.03, 0.1), -1, 1)
    a = half(np.clip(a, 0, 1))[..., 0]; im = np.ones((FINAL, FINAL, 4)); im[..., 3] = a; Image.fromarray(np.uint8(im * 255 + .5)).save(f'{OUT}/foam.png', optimize=True); print('SAVED foam cover', a.mean().round(3))

ALL = dict(silt=silt, salt=salt, cracked=cracked, road=road, rock=rock, deck=deck, water=water, foam=foam)
def previews(names, d):
    os.makedirs(d, exist_ok=True)
    for n in names:
        if n == 'foam': im = Image.open(f'{OUT}/foam.png'); bg = Image.new('RGBA', im.size, '#1E8C8A'); bg.alpha_composite(im); im = bg.convert('RGB')
        else: im = Image.open(f'{OUT}/{"water_n" if n == "water" else n}.png').convert('RGB')
        t = Image.new('RGB', (3072, 3072)); [t.paste(im, (x * 1024, y * 1024)) for x in range(3) for y in range(3)]; t.resize((1536, 1536), Image.LANCZOS).save(f'{d}/ground_{n}_3x3.png'); im.resize((612, 612), Image.LANCZOS).resize((1224, 1224), Image.NEAREST).crop((0, 0, 1224, 1224)).save(f'{d}/ground_{n}_game.png')
if __name__ == '__main__':
    av = sys.argv[1:]; pd = av[av.index('--preview') + 1] if '--preview' in av else None; names = [a for a in av if a in ALL] or list(ALL)
    for n in names: ALL[n]()
    if pd: previews(names, pd)
