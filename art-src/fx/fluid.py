"""Small 3D smoke-and-fire solver plus a volume renderer in EBBFALL's sprite projection. numpy only.

Grid axes are [z, y, x]; one cell is one length unit. Frames come out as float arrays (h, w, 4):
R = smoke brightness lit by the game's upper-left sun, G = heat seen by the camera, A = opacity. B is spare.
The runtime shader turns G into fire through a colour ramp, so one sheet goes from white-hot to cold soot.
"""
import numpy as np

HY = 0.7002                                    # screen Y per unit of height, same as Proj.HeightToY
SUN = np.array([-0.722 * .9, 0.692 * .9, 1.0])  # ground x, ground y, up

def noise3(shape, beta, lo, hi, seed):
    """Smooth periodic random field, zero mean, unit deviation."""
    r = np.random.default_rng(seed); k = np.sqrt(sum(g ** 2 for g in freqs(shape))); k[0, 0, 0] = 1
    f = np.fft.rfftn(r.standard_normal(shape).astype(np.float32)) * np.where((k >= lo) & (k <= hi), k ** -beta, 0)
    v = np.fft.irfftn(f, shape).astype(np.float32); return (v - v.mean()) / v.std()

def freqs(shape):
    nz, ny, nx = shape
    return np.meshgrid(np.fft.fftfreq(nz) * nz, np.fft.fftfreq(ny) * ny, np.fft.rfftfreq(nx) * nx, indexing='ij')

class Sim:
    def __init__(s, shape, seed=0, buoyancy=.05, cooling=.06, fade=.006, swirl=.35, drag=.0, ground=3, weight=0.):
        s.shape = shape; s.u = [np.zeros(shape, np.float32) for _ in range(3)]   # z, y, x
        s.d = np.zeros(shape, np.float32); s.t = np.zeros(shape, np.float32); s.burst = np.zeros(shape, np.float32)
        s.buoyancy, s.cooling, s.fade, s.swirl, s.drag, s.ground, s.weight = buoyancy, cooling, fade, swirl, drag, ground, weight
        s.Z, s.Y, s.X = np.meshgrid(*[np.arange(n, dtype=np.float32) for n in shape], indexing='ij')
        kz, ky, kx = [2 * np.pi * a / b for a, b in zip(freqs(shape), shape)]
        s.k = [np.sin(kz), np.sin(ky), np.sin(kx)]; s.k2 = sum(a * a for a in s.k); s.k2[s.k2 < 1e-9] = 1

    def blob(s, z, y, x, r, density=1., heat=1., push=0., vel=(0, 0, 0), rough=None):
        """Drop a soft ball of hot smoke, optionally blowing outwards."""
        dz, dy, dx = s.Z - z, s.Y - y, s.X - x; q = np.sqrt(dz * dz + dy * dy + dx * dx)
        edge = r * (1 + (rough * .22 if rough is not None else 0)); w = np.clip((edge - q) / (r * .35) + .5, 0, 1); w = w * w * (3 - 2 * w)
        s.d = np.maximum(s.d, w * density); s.t = np.maximum(s.t, w * heat); g = np.exp(-(q / (r * 1.3)) ** 2); n = np.maximum(q, 1)
        for i, (c, v) in enumerate(zip((dz, dy, dx), vel)): s.u[i] += g * (c / n * push * np.minimum(q / r, 1) + v)

    def gather(s, fields, dt):
        """Semi-Lagrangian look-up, all fields sharing one set of weights."""
        nz, ny, nx = s.shape
        z = np.clip(s.Z - s.u[0] * dt, 0, nz - 1.001); y = np.clip(s.Y - s.u[1] * dt, 0, ny - 1.001); x = np.clip(s.X - s.u[2] * dt, 0, nx - 1.001)
        iz, iy, ix = z.astype(np.int32), y.astype(np.int32), x.astype(np.int32); fz, fy, fx = z - iz, y - iy, x - ix
        base = (iz * ny + iy) * nx + ix; out = [np.zeros(s.shape, np.float32) for _ in fields]
        for oz in (0, 1):
            for oy in (0, 1):
                for ox in (0, 1):
                    w = (fz if oz else 1 - fz) * (fy if oy else 1 - fy) * (fx if ox else 1 - fx); i = base + (oz * ny + oy) * nx + ox
                    for o, f in zip(out, fields): o += w * np.take(f, i)
        return out

    def project(s, source=None):
        """Remove divergence, except where gas is expanding."""
        F = [np.fft.rfftn(c) for c in s.u]; div = sum(1j * k * f for k, f in zip(s.k, F))
        if source is not None: div = div - np.fft.rfftn(source)
        p = div / -s.k2
        s.u = [np.fft.irfftn(f - 1j * k * p, s.shape).astype(np.float32) for k, f in zip(s.k, F)]

    def confine(s, dt):
        """Vorticity confinement: gives back the small curls a coarse grid swallows."""
        gr = lambda f, a: (np.roll(f, -1, a) - np.roll(f, 1, a)) * .5
        w = [gr(s.u[2], 1) - gr(s.u[1], 2), gr(s.u[0], 2) - gr(s.u[2], 0), gr(s.u[1], 0) - gr(s.u[0], 1)]
        m = np.sqrt(sum(a * a for a in w)); n = [gr(m, a) for a in range(3)]; l = np.sqrt(sum(a * a for a in n)) + 1e-4; n = [a / l for a in n]
        s.u[0] += s.swirl * dt * (n[1] * w[2] - n[2] * w[1]); s.u[1] += s.swirl * dt * (n[2] * w[0] - n[0] * w[2]); s.u[2] += s.swirl * dt * (n[0] * w[1] - n[1] * w[0])

    def step(s, dt=1., expand=0.):
        s.u[0] += dt * (s.buoyancy * s.t - s.weight * s.d); s.confine(dt)
        if s.drag: s.u = [c * np.exp(-s.drag * dt) for c in s.u]
        g = s.ground; s.u[0][:g] = np.maximum(s.u[0][:g], 0)
        s.project(expand * s.t if expand else None); s.u[0][:g] = np.maximum(s.u[0][:g], 0)
        back = s.gather(s.u + [s.d, s.t], dt)
        # One MacCormack correction on what the eye sees keeps edges crisp.
        keep_u = s.u; s.u = [-c for c in s.u]; again = s.gather(back[3:], dt); s.u = keep_u
        for i, old in enumerate((s.d, s.t)):
            b = back[3 + i]; fix = b + .5 * (old - again[i]); lo, hi = b * .75, b * 1.25 + .01; back[3 + i] = np.clip(fix, lo, hi)
        s.u = back[:3]; s.d = back[3] * np.exp(-s.fade * dt); s.t = np.maximum(back[4] - dt * s.cooling * (.25 + back[4] ** 2 * 1.4), 0)
        rim = np.minimum.reduce([s.X, s.shape[2] - 1 - s.X, s.Y, s.shape[1] - 1 - s.Y, s.shape[0] - 1 - s.Z]); s.d *= np.clip(rim / 6, 0, 1)

def shift(a, dy, dx, fill=0.):
    """Sub-cell shift with bilinear weights; `fill` is what lies outside."""
    iy, ix = int(np.floor(dy)), int(np.floor(dx)); fy, fx = dy - iy, dx - ix; p = np.pad(a, 3, constant_values=fill); h, w = a.shape
    g = lambda oy, ox: p[3 + iy + oy:3 + iy + oy + h, 3 + ix + ox:3 + ix + ox + w]
    return (g(0, 0) * (1 - fx) + g(0, 1) * fx) * (1 - fy) + (g(1, 0) * (1 - fx) + g(1, 1) * fx) * fy

def render(d, t, size, span, base, sigma=.16, glow=.22, ambient=.42, detail=None):
    """Orthographic volume render. span: cells across the image; base: image rows (0..1 from the bottom) of ground-centre."""
    nz, ny, nx = d.shape; h = w = size; lit = np.empty_like(d); up = np.ones((ny, nx), np.float32); sun = up.copy()
    for k in range(nz - 1, -1, -1):
        lit[k] = sun * (1 - ambient) + ambient * up; a = np.exp(-d[k] * sigma * .95); sun = shift(sun * a, SUN[1], SUN[0], 1.); up = blur1(up * np.exp(-d[k] * sigma * .5)) * .985 + .015
    px = (np.arange(w) + .5) / w * span - span / 2 + nx / 2 - .5; py = ((np.arange(h) + .5) / h - base) * span + ny / 2 - .5
    T = np.ones((h, w), np.float32); R = np.zeros_like(T); G = np.zeros_like(T)
    ix = np.clip(px.astype(int), 0, nx - 2); fx = np.clip(px - ix, 0, 1)[None].astype(np.float32); inx = ((px >= 0) & (px <= nx - 1))[None]
    for k in range(nz - 1, -1, -1):
        if d[k].max() < .003 and t[k].max() < .01: continue
        y = py - HY * k; iy = np.clip(y.astype(int), 0, ny - 2); fy = np.clip(y - iy, 0, 1)[:, None].astype(np.float32); ok = (((y >= 0) & (y <= ny - 1))[:, None] & inx)
        s = lambda f: ((f[k][iy][:, ix] * (1 - fx) + f[k][iy][:, ix + 1] * fx) * (1 - fy) + (f[k][iy + 1][:, ix] * (1 - fx) + f[k][iy + 1][:, ix + 1] * fx) * fy) * ok
        den = s(d); heat = s(t); L = s(lit); a = 1 - np.exp(-den * sigma * 1.22); R += T * a * L; G += T * np.minimum(heat, 1.5) ** 1.5 * glow; T *= 1 - a
    A = 1 - T; return np.dstack([np.clip(R / np.maximum(A, 1e-3), 0, 1), np.clip(1 - np.exp(-G * 1.35), 0, 1), np.zeros_like(A), A])[::-1]

def blur1(a):
    p = np.pad(a, 1, mode='edge'); return (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] + p[1:-1, 1:-1] * 2) / 6

def grow(frames, start=.0, feather=.06):
    """Fade the outer border so nothing is ever cut off by its cell."""
    h, w = frames[0].shape[:2]; y, x = np.mgrid[0:h, 0:w]; e = np.minimum.reduce([x, w - 1 - x, y, h - 1 - y]) / (w * feather); m = np.clip(e, 0, 1); m = m * m * (3 - 2 * m)
    out = []
    for f in frames: f = f.copy(); f[..., 3] *= m; f[..., 1] *= m; out.append(f)
    return out

def ramp(g):
    """Same colour ramp as FxParticle.shader, for previews."""
    g = g[..., None]; c = np.concatenate([np.clip(g * 2.1, 0, 1) ** 1.35, np.clip(g * 1.55 - .16, 0, 1) ** 1.5, np.clip(g * 1.9 - .95, 0, 1) ** 1.6], -1); return c * (.9 + 2.6 * g * g)

def preview(frames, cols, smoke=(.40, .36, .33), bg=(.47, .40, .30)):
    h, w = frames[0].shape[:2]; rows = (len(frames) + cols - 1) // cols; sheet = np.zeros((rows * h, cols * w, 3), np.float32)
    for i, f in enumerate(frames):
        a = f[..., 3:4]; c = np.array(bg) * (1 - a) + a * f[..., :1] * np.array(smoke) + ramp(f[..., 1]); r, q = divmod(i, cols); sheet[r * h:(r + 1) * h, q * w:(q + 1) * w] = c
    return (np.clip(sheet, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)

def save(frames, name, folder):
    import os; os.makedirs(folder, exist_ok=True); np.savez_compressed(f'{folder}/{name}.npz', f=(np.clip(np.stack(frames), 0, 1) * 255 + .5).astype(np.uint8))
