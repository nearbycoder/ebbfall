"""Skies for the story stills: a real atmosphere (Rayleigh, Mie, ozone, multiple scattering) with ray-marched clouds. Plain numpy + numba, no Blender.

A sky is a dict: sun=(azimuth, elevation) in degrees (0 = +X, 90 = +Y), haze = aerosol amount (1 = clear day), clouds = list of layers, cirrus = dict,
stars = 0..1, moon... `Sky(**dict).radiance(dirs)` gives linear RGB for any array of unit vectors. One unit of light is the sun's irradiance outside the air / 10.
"""
import math, numpy as np
from numba import njit, prange
PI = math.pi; RG, RT = 6360.0, 6440.0        # km
BR = np.array([5.802, 13.558, 33.1]) * 1e-3; BO = np.array([0.650, 1.881, 0.085]) * 1e-3      # per km

# ---------------------------------------------------------------- noise
@njit(cache=True, fastmath=True)
def _h(i, j, k, s):
    n = (i * 73856093) ^ (j * 19349663) ^ (k * 83492791) ^ (s * 1274126177); n = (n ^ (n >> 13)) * 1274126177 & 0x7fffffff; return (n ^ (n >> 16)) & 0x7fffffff
@njit(cache=True, fastmath=True)
def _g(h, x, y, z):
    h = h & 15; u = x if h < 8 else y; v = y if h < 4 else (x if h == 12 or h == 14 else z); return (u if h & 1 == 0 else -u) + (v if h & 2 == 0 else -v)
@njit(cache=True, fastmath=True)
def perlin(x, y, z, s=0):
    i, j, k = math.floor(x), math.floor(y), math.floor(z); x -= i; y -= j; z -= k; i = int(i); j = int(j); k = int(k); u = x * x * x * (x * (x * 6 - 15) + 10); v = y * y * y * (y * (y * 6 - 15) + 10); w = z * z * z * (z * (z * 6 - 15) + 10)
    a = _g(_h(i, j, k, s), x, y, z); b = _g(_h(i + 1, j, k, s), x - 1, y, z); c = _g(_h(i, j + 1, k, s), x, y - 1, z); d = _g(_h(i + 1, j + 1, k, s), x - 1, y - 1, z)
    e = _g(_h(i, j, k + 1, s), x, y, z - 1); f = _g(_h(i + 1, j, k + 1, s), x - 1, y, z - 1); g = _g(_h(i, j + 1, k + 1, s), x, y - 1, z - 1); h = _g(_h(i + 1, j + 1, k + 1, s), x - 1, y - 1, z - 1)
    p = a + u * (b - a); q = c + u * (d - c); r = e + u * (f - e); t = g + u * (h - g); p = p + v * (q - p); r = r + v * (t - r); return p + w * (r - p)
@njit(cache=True, fastmath=True)
def fbm(x, y, z, o, gain=0.5, s=0):
    a, t = 1.0, 0.0
    for i in range(o): t += a * perlin(x, y, z, s + i); a *= gain; x = x * 2.03 + 5.1; y = y * 2.03 - 3.7; z = z * 2.03 + 1.3
    return t
@njit(cache=True, fastmath=True)
def billow(x, y, z, o, gain=0.5, s=0):
    a, t, n = 1.0, 0.0, 0.0
    for i in range(o): t += a * (1 - 2 * abs(perlin(x, y, z, s + i))); n += a; a *= gain; x = x * 2.07 + 5.1; y = y * 2.07 - 3.7; z = z * 2.07 + 1.3
    return t / n
@njit(cache=True, fastmath=True)
def ss(a, b, x): t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

# ---------------------------------------------------------------- air
@njit(cache=True, fastmath=True)
def _med(h, mie, hm):
    r = math.exp(-h / 8.0); m = math.exp(-h / hm) * mie * 3.996e-3; o = max(0.0, 1 - abs(h - 25) / 15); return r, m, o
@njit(cache=True, fastmath=True)
def _dist(r, mu):
    """Distance to the top of the air, or -1 when the ground is in the way."""
    d = r * r * (mu * mu - 1) + RG * RG
    if mu < 0 and d >= 0: return -1.0
    return -r * mu + math.sqrt(max(0.0, r * r * (mu * mu - 1) + RT * RT))
@njit(cache=True, fastmath=True)
def trans(r, mu, mie, hm, tint, n=24):
    o = np.zeros(3); L = _dist(r, mu)
    if L < 0: return o
    a = b = c = 0.0
    for i in range(n):
        t = L * ((i + 0.5) / n) ** 2; dt = L * (((i + 1) / n) ** 2 - (i / n) ** 2); h = math.sqrt(r * r + t * t + 2 * r * mu * t) - RG; x, y, z = _med(max(h, 0.0), mie, hm); a += x * dt; b += y * dt; c += z * dt
    for k in range(3): o[k] = math.exp(-(BR[k] * a + b * (tint[k] + 0.11) + BO[k] * c))
    return o
@njit(cache=True, fastmath=True, parallel=True)
def trans_lut(mie, hm, tint, nh=64, nm=256):
    T = np.zeros((nh, nm, 3))
    for i in prange(nh):
        for j in range(nm): T[i, j] = trans(RG + 0.001 + (RT - RG) * (i / (nh - 1)) ** 2, -0.3 + 1.3 * j / (nm - 1), mie, hm, tint)
    return T
@njit(cache=True, fastmath=True)
def look(T, h, mu):
    nh, nm = T.shape[0], T.shape[1]; a = math.sqrt(max(h, 0) / (RT - RG)) * (nh - 1); b = (mu + 0.3) / 1.3 * (nm - 1); a = min(max(a, 0.0), nh - 1.001); b = min(max(b, 0.0), nm - 1.001); i, j = int(a), int(b); a -= i; b -= j; o = np.zeros(3)
    for k in range(3): o[k] = (T[i, j, k] * (1 - b) + T[i, j + 1, k] * b) * (1 - a) + (T[i + 1, j, k] * (1 - b) + T[i + 1, j + 1, k] * b) * a
    return o
@njit(cache=True, fastmath=True, parallel=True)
def ms_lut(T, mie, hm, tint, alb, nh=24, nm=48):
    M = np.zeros((nh, nm, 3))
    for i in prange(nh):
        for j in range(nm):
            r0 = RG + 0.01 + (RT - RG - 0.02) * (i / (nh - 1)) ** 2; ms = -0.3 + 1.3 * j / (nm - 1); L2 = np.zeros(3); F = np.zeros(3); N = 64
            for s in range(N):
                cz = 1 - 2 * (s + 0.5) / N; ph = s * 2.399963; sz = math.sqrt(1 - cz * cz); dx = sz * math.cos(ph); d = r0 * r0 * (cz * cz - 1) + RG * RG; hit = cz < 0 and d >= 0
                Lm = (-r0 * cz - math.sqrt(d)) if hit else _dist(r0, cz); th = np.ones(3); n = 16
                for q in range(n):
                    t = Lm * (q + 0.5) / n; dt = Lm / n; r = math.sqrt(r0 * r0 + t * t + 2 * r0 * cz * t); h = r - RG; x, y, z = _med(max(h, 0.0), mie, hm); mus = (r0 * ms + t * (dx * math.sqrt(1 - min(1.0, ms * ms)) + cz * ms)) / r; Ts = look(T, h, mus)
                    for k in range(3):
                        sc = BR[k] * x + y * tint[k]; ex = sc + 0.11 * y + BO[k] * z; a = math.exp(-ex * dt); f = (1 - a) / max(ex, 1e-9) * sc * th[k]; L2[k] += f * Ts[k] / (4 * PI) / N; F[k] += f / N; th[k] *= a
                if hit:
                    r = RG; mus = (r0 * ms + Lm * (dx * math.sqrt(1 - min(1.0, ms * ms)) + cz * ms)) / r; Ts = look(T, 0.0, mus)
                    for k in range(3): L2[k] += th[k] * Ts[k] * max(0.0, mus) * alb[k] / PI / N
            for k in range(3): M[i, j, k] = L2[k] / (1 - min(F[k], 0.95))
    return M
@njit(cache=True, fastmath=True)
def hg(c, g): return (1 - g * g) / (4 * PI * (1 + g * g - 2 * g * c) ** 1.5)
@njit(cache=True, fastmath=True, parallel=True)
def air_lut(T, M, mie, hm, tint, sun, g, na=720, ne=200):
    """Sky as seen from the ground: rows elevation -6..90 (dense near the horizon), columns azimuth from the sun 0..180."""
    A = np.zeros((ne, na, 3)); r0 = RG + 0.02; ms = sun[2]; ss_ = math.sqrt(max(0.0, 1 - ms * ms))
    for i in prange(ne):
        e = (i / (ne - 1)) ** 2 * PI / 2 + 0.0004; cz = math.sin(e); sz = math.cos(e); L = _dist(r0, cz); n = 48
        for j in range(na):
            dx = sz * math.cos(j / (na - 1) * PI); c = dx * ss_ + cz * ms; pr = 3 / (16 * PI) * (1 + c * c); pm = hg(c, g) * 0.85 + hg(c, -0.2) * 0.15; th = np.ones(3)
            for q in range(n):
                t = L * ((q + 0.5) / n) ** 2; dt = L * (((q + 1) / n) ** 2 - (q / n) ** 2); r = math.sqrt(r0 * r0 + t * t + 2 * r0 * cz * t); h = r - RG; x, y, z = _med(max(h, 0.0), mie, hm); mus = (r0 * ms + t * c) / r; Ts = look(T, h, mus)
                a = math.sqrt(max(h, 0) / (RT - RG)) * 23; b = min(max((mus + 0.3) / 1.3 * 47, 0.0), 46.99); ia, ib = min(int(a), 22), int(b); fa, fb = a - ia, b - ib
                for k in range(3):
                    m = (M[ia, ib, k] * (1 - fb) + M[ia, ib + 1, k] * fb) * (1 - fa) + (M[ia + 1, ib, k] * (1 - fb) + M[ia + 1, ib + 1, k] * fb) * fa
                    sr, sm = BR[k] * x, y * tint[k]; ex = sr + sm + 0.11 * y + BO[k] * z; a_ = math.exp(-ex * dt); A[i, j, k] += th[k] * (1 - a_) / max(ex, 1e-9) * ((sr * pr + sm * pm) * Ts[k] + (sr + sm) * m); th[k] *= a_
    return A
@njit(cache=True, fastmath=True)
def air(A, dx, dy, dz, sun):
    ne, na = A.shape[0], A.shape[1]; e = math.asin(min(1.0, max(dz, 0.0005))); a = math.sqrt(e / (PI / 2)) * (ne - 1); hl = math.sqrt(max(1e-12, dx * dx + dy * dy)); sl = math.sqrt(max(1e-12, sun[0] ** 2 + sun[1] ** 2)); c = (dx * sun[0] + dy * sun[1]) / (hl * sl); b = math.acos(min(1.0, max(-1.0, c))) / PI * (na - 1)
    a = min(max(a, 0.0), ne - 1.001); b = min(b, na - 1.001); i, j = int(a), int(b); a -= i; b -= j; o = np.zeros(3)
    for k in range(3): o[k] = (A[i, j, k] * (1 - b) + A[i, j + 1, k] * b) * (1 - a) + (A[i + 1, j, k] * (1 - b) + A[i + 1, j + 1, k] * b) * a
    return o

# ---------------------------------------------------------------- clouds. A layer row: base, top (km), cover 0..1, size (km), density, stretch, wind angle, seed, softness, ragged, patch (km), clear spot az/width
@njit(cache=True, fastmath=True)
def cloud(x, y, h, L, fine):
    b, t, cov, size, den, st, wa, seed, soft, rag, patch = L[0], L[1], L[2], L[3], L[4], L[5], L[6], int(L[7]), L[8], L[9], L[10]
    b = b + (t - b) * 0.22 * perlin(x / (size * 0.45), y / (size * 0.45), 0.7, seed + 50); q = (h - b) / (t - b)
    if q <= 0 or q >= 1: return 0.0
    c, s = math.cos(wa), math.sin(wa); u = (x * c + y * s) / (size * st); v = (-x * s + y * c) / size; w = h / size * 1.6
    wx = 0.35 * perlin(u * 0.9, v * 0.9, w * 0.5 + 7, seed + 3); wy = 0.35 * perlin(u * 0.9 + 9, v * 0.9, w * 0.5, seed + 4); u += wx; v += wy
    n = 0.5 + 0.5 * (0.9 * perlin(u, v, w, seed) + 0.5 * billow(u * 2.1, v * 2.1, w * 2.1, 2, 0.5, seed + 9)); cc = cov + 0.5 * perlin(x / patch, y / patch, 0.3, seed + 31)
    prof = ss(0, 0.10 + 0.1 * soft, q) * ss(1.0, 0.35, q); d = n * (0.35 + 0.65 * prof) - 1.0 + cc * 0.85 - 0.25 * q - 0.35 * (1 - ss(0, 0.08, q))
    if d <= -0.30 * rag: return 0.0
    d += rag * (0.20 * billow(u * 5.3, v * 5.3, w * 5.3, 5 if fine else 2, 0.55, seed + 17) - 0.06)
    return den * min(1.0, max(0.0, d / (0.04 + 0.5 * soft)))
@njit(cache=True, fastmath=True)
def shade(x, y, h, L, sun):
    """Optical depth toward the sun."""
    o = 0.0; st = (L[1] - L[0]) * 0.06; t = 0.0
    for i in range(7):
        t += st; px, py, ph = x + sun[0] * t, y + sun[1] * t, h + max(sun[2], 0.03) * t + t * t / (2 * RG); o += cloud(px, py, ph, L, False) * st; st *= 1.75
        if ph > L[1]: break
    return o
@njit(cache=True, fastmath=True, parallel=True)
def render(D, A, T, sun, layers, cir, sunI, amb, vis, stars, ground, glow, seed, N=72):
    n = D.shape[0]; O = np.zeros((n, 3)); al = np.ones(n)
    for i in prange(n):
        dx, dy, dz = D[i, 0], D[i, 1], D[i, 2]; col = air(A, dx, dy, dz, sun); c = dx * sun[0] + dy * sun[1] + dz * sun[2]
        if stars > 0 and dz > 0:
            q = 420.0; X, Y, Z = dx * q, dy * q, dz * q; a, b, e = int(math.floor(X)), int(math.floor(Y)), int(math.floor(Z)); hh = _h(a, b, e, 77)
            if hh % 1000 < 60:
                r = ((hh >> 4) % 1000) / 1000.0; g = ((hh >> 9) % 1000) / 1000.0; f = (X - a - 0.3 - 0.4 * r) ** 2 + (Y - b - 0.3 - 0.4 * g) ** 2 + (Z - e - 0.5) ** 2; m = stars * (r ** 14 * 1.0 + 0.012) * math.exp(-f * 60) * ss(0.02, 0.35, dz)
                col[0] += m * (0.8 + 0.4 * g); col[1] += m * 0.95; col[2] += m * (1.25 - 0.4 * g)
        base = col.copy(); tr = 1.0
        if dz > 0.004 and cir[0] > 0:                      # cirrus veil at 8 km
            t = 8.0 / (dz + 0.02); x, y = dx * t, dy * t; ca, sa = math.cos(cir[2]), math.sin(cir[2]); u = (x * ca + y * sa) / cir[3]; v = (-x * sa + y * ca) / cir[3]
            w1 = fbm(u * 0.35, v * 0.9, 1.7, 4, 0.5, seed + 3); f = 0.5 + 0.34 * fbm(u * 0.45 + w1 * 0.55, v * 1.9 + w1 * 0.75, 0.2, 7, 0.56, seed + 5) + 0.22 * perlin(u * 0.22, v * 0.5, 0.7, seed + 6); cv = cir[0] + 0.35 * perlin(x / 22, y / 22, 0.1, seed + 8); d = ss(0.86 - cv, 1.55 - cv * 0.6, f) ** 1.3 * cir[1] * 0.75 * ss(0.03, 0.26, dz); a = 1 - math.exp(-d * 1.4)
            Ts = look(T, 8.0, sun[2] + 0.04); ph = hg(c, 0.72) * 2.6 + 0.16
            for k in range(3): col[k] = col[k] * (1 - a) + a * (Ts[k] * sunI * ph * 0.55 + amb[k] * 0.9)
        if dz > 0.002:
            for l in range(layers.shape[0]):
                L = layers[l]; r0 = RG; b1 = r0 * dz; t0 = -b1 + math.sqrt(b1 * b1 + 2 * RG * L[0] + L[0] ** 2); t1 = -b1 + math.sqrt(b1 * b1 + 2 * RG * L[1] + L[1] ** 2)
                if t0 > 160: continue
                t1 = min(t1, t0 + 40); dt = (t1 - t0) / N; j = ((_h(i, l, 3, 5) % 1000) / 1000.0); tr_ = 1.0; acc = np.zeros(3); wd = 0.0; ws = 0.0; p1 = hg(c, 0.78) * 0.75 + hg(c, -0.15) * 0.25
                for s in range(N):
                    t = t0 + (s + j) * dt; h = math.sqrt(RG * RG + t * t + 2 * RG * dz * t) - RG; x, y = dx * t, dy * t; de = cloud(x, y, h, L, t < 60)
                    if de <= 0.001: continue
                    q = (h - L[0]) / (L[1] - L[0]); od = shade(x, y, h, L, sun); Ts = look(T, h, sun[2] + t * 0.0 + h / 900.0); sc = 0.0; a_, b_, g_ = 1.0, 1.0, 1.0
                    sc = p1 * math.exp(-od) + 0.45 * (hg(c, 0.45)) * math.exp(-od * 0.38) + 0.26 * hg(c, 0.12) * math.exp(-od * 0.13); ex = math.exp(-de * dt); w = tr_ * (1 - ex); up = cloud(x, y, h + (L[1] - h) * 0.45, L, False) * (L[1] - h); am = 0.16 + 0.84 * math.exp(-0.09 * up)
                    for k in range(3): acc[k] += w * (Ts[k] * sunI * sc * 1.9 + amb[k] * am * math.exp(-0.10 * de * (1 - q)) + ground[k] * (1 - q) * 0.35)
                    wd += w * t; ws += w; tr_ *= ex
                    if tr_ < 0.01: tr_ = 0.0; break
                if ws > 0:
                    f = math.exp(-(wd / ws) / vis)
                    for k in range(3): col[k] = col[k] * tr_ + acc[k] * f + base[k] * ws * (1 - f)
                    tr *= tr_
        O[i] = col; al[i] = tr
    return O, al

class Sky:
    def __init__(s, sun=(90, 8), haze=2.0, hm=1.2, tint=(1, 1, 1), g=0.78, clouds=(), cirrus=None, vis=45.0, stars=0.0, bounce=(0.30, 0.25, 0.18), gain=1.0, seed=0, ambient=1.0):
        a, e = math.radians(sun[0]), math.radians(sun[1]); s.sun = np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)]); tint = np.array(tint, float); s.gain, s.stars, s.vis, s.seed = gain, stars, vis, seed
        s.T = trans_lut(haze, hm, tint); s.M = ms_lut(s.T, haze, hm, tint, np.array(bounce, float)); s.A = air_lut(s.T, s.M, haze, hm, tint, s.sun, g); s.I = 1.0
        z = np.array([air(s.A, 0.3 * math.cos(q), 0.3 * math.sin(q), 0.95, s.sun) for q in np.linspace(0, 6, 8)] + [air(s.A, 0.94 * math.cos(q), 0.94 * math.sin(q), 0.3, s.sun) for q in np.linspace(0, 6, 8)]); s.amb = z.mean(0) * 1.1 * ambient; s.zen = z[:8].mean(0)
        s.light = look(s.T, 0.02, max(s.sun[2], 0.0)); s.ground = s.light * max(s.sun[2], 0) * np.array(bounce) / PI + s.amb * np.array(bounce)
        d = dict(base=1.4, top=2.6, cover=0.5, size=3.0, density=9.0, stretch=1.0, wind=20, seed=1, soft=0.3, rag=1.0, patch=14.0); s.layers = np.array([[*(lambda c: (c['base'], c['top'], c['cover'], c['size'], c['density'], c['stretch'], math.radians(c['wind']), c['seed'], c['soft'], c['rag'], c['patch']))({**d, **c})] for c in clouds]).reshape(-1, 11)
        c = dict(cover=0.0, density=1.0, wind=10, size=6.0); c.update(cirrus or {}); s.cir = np.array([c['cover'], c['density'], math.radians(c['wind']), c['size']])
    def radiance(s, D, N=72):
        """D: (..., 3) unit vectors -> linear RGB, and how much of the far sky shows through the clouds."""
        sh = D.shape[:-1]; o, a = render(np.ascontiguousarray(D.reshape(-1, 3), np.float64), s.A, s.T, s.sun, s.layers, s.cir, s.I, s.amb, s.vis, s.stars, s.ground, 0.0, s.seed, N); return (o * s.gain).reshape(*sh, 3).astype(np.float32), a.reshape(sh).astype(np.float32)
    def horizon(s, D, lift=0.02):
        """Air light just above the horizon in each direction, clouds ignored: the colour distance fades to."""
        sh = D.shape[:-1]; return (_hz(np.ascontiguousarray(D.reshape(-1, 3), np.float64), s.A, s.sun, lift) * s.gain).reshape(*sh, 3).astype(np.float32)
@njit(cache=True, fastmath=True, parallel=True)
def _hz(D, A, sun, lift):
    O = np.zeros((D.shape[0], 3))
    for i in prange(D.shape[0]): O[i] = air(A, D[i, 0], D[i, 1], max(D[i, 2], lift), sun)
    return O

def pano(sky, w=4096):
    """Equirectangular map in Blender's layout (+X in the middle, +Y a quarter to the left). Below the horizon: lit ground."""
    h = w // 2; v = (np.arange(h) + 0.5) / h; u = (np.arange(w) + 0.5) / w; el = (0.5 - v) * PI; az = (u - 0.5) * 2 * PI
    X = np.cos(el)[:, None] * np.cos(az)[None]; Y = -np.cos(el)[:, None] * np.sin(az)[None]; Z = np.broadcast_to(np.sin(el)[:, None], X.shape); D = np.stack([X, Y, np.maximum(Z, 0.004)], -1); half = h // 2 + 4
    o = np.zeros((h, w, 3), np.float32); o[:half] = sky.radiance(D[:half])[0]; o[half:] = o[half - 5][None]; gr = (sky.ground * sky.gain).astype(np.float32); k = np.clip((np.arange(half, h) - half) / (h * 0.02), 0, 1)[:, None, None]; o[half:] = o[half:] * (1 - k) + gr * k; return o
if __name__ == '__main__':
    import time, sys; from PIL import Image; t = time.time(); rows = []
    T = [dict(sun=(90, 6), haze=3, clouds=[dict(cover=c, size=z, soft=so, base=b, top=b + th, density=20, seed=sd)], cirrus=dict(cover=.45)) for c, z, so, b, th, sd in ((.40, 2.5, .15, 1.5, 1.2, 1), (.55, 2.5, .15, 1.5, 1.2, 1), (.55, 5, .1, 1.2, 2.2, 2), (.7, 3, .2, 1.2, 1.2, 3), (.9, 4, .3, 1.0, 1.6, 4), (.5, 1.2, .1, 2.5, .6, 5))]
    for q in T:
        s = Sky(**q); W, H = 960, 540; x = (np.arange(W) - W / 2) / (W / 2) * .62; y = (H / 2 - np.arange(H)) / (W / 2) * .62 + .30; D = np.stack([np.broadcast_to(x, (H, W)), np.ones((H, W)), np.broadcast_to(y[:, None], (H, W))], -1); D /= np.linalg.norm(D, axis=-1, keepdims=True); o = s.radiance(D)[0]; e = .5 / np.percentile(o.mean(-1), 70); o = o * e; o = o * (1 + o / 9) / (1 + o); rows.append((np.clip(o, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)); print(q['sun'], s.light, round(time.time() - t, 1), 's', 'exp', e)
    Image.fromarray(np.concatenate([np.concatenate(rows[:3], 1), np.concatenate(rows[3:], 1)], 0)).save(sys.argv[1])
