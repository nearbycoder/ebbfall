"""From Blender's linear plates to a finished still. Runs in plain Python (numpy, numba, scipy, OpenEXR, pillow), never inside Blender.

    python story_film.py pano <spec.json> <out.exr>        the sky as a light source, for the render
    python story_film.py finish <panel> [--half]           .work/film/raw/<panel>.exr + .json -> .work/film/out/<panel>.png
    python story_film.py ship <panel>...                   .work/film/out -> game/Assets/Ebbfall/Resources/Art/Story

What happens here: the sky behind the set, salt haze with height, sun shafts through it (shadow map from the sun's side), lamp and headlight beams, blown dust or
rain, then the print: exposure, film curve, halation, lens softness, vignette, grain. The set itself is never touched, so the light can be re-timed in seconds.
"""
import sys, os, json, math, time, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from numba import njit, prange
from scipy import ndimage as ni
import OpenEXR
import story_sky as K
from story_sky import fbm, perlin, hg, ss, _h
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); WORK = os.path.join(ROOT, '.work/film')

def exr_write(path, a): OpenEXR.File({'compression': OpenEXR.ZIP_COMPRESSION, 'type': OpenEXR.scanlineimage}, {'RGB': np.ascontiguousarray(a, np.float32)}).write(path)
def exr_read(path):
    o = {}
    with OpenEXR.File(path) as f:
        for p in f.parts:
            for n, c in p.channels.items(): o[n] = np.asarray(c.pixels)
    return o
def plates(path):
    """(rgb premultiplied, alpha, depth) from one of Blender's multilayer files."""
    o = exr_read(path); C = D = None
    for n, p in o.items():
        l = n.lower()
        if p.ndim == 3 and p.shape[2] == 4 and C is None: C = p
        if 'depth' in l: D = p if p.ndim == 2 else p[..., 0]
    if C is None: pick = lambda s: next(p for n, p in o.items() if n.endswith('Combined.' + s)); C = np.stack([pick(c) for c in 'RGBA'], -1)
    return C[..., :3].astype(np.float32), np.clip(C[..., 3], 0, 1).astype(np.float32), None if D is None else D.astype(np.float32)

# ---------------------------------------------------------------- air
@njit(cache=True, fastmath=True, parallel=True)
def haze(o, D, tm, Jt, b0, H, b1, sun, sh, shM, shk, turb, tf, wind, seed, steps, far, gz):
    """Single scattering of the fog light Jt (per ray) in an exponential layer over the flats, with sun shadows and optional billowing dust."""
    h, w = D.shape[0], D.shape[1]; O = np.zeros((h, w, 3), np.float32); T = np.ones((h, w), np.float32); S = sh.shape[0]
    for y in prange(h):
        for x in range(w):
            dx, dy, dz = D[y, x, 0], D[y, x, 1], D[y, x, 2]; L = min(tm[y, x], far); tr = 1.0; acc = 0.0; j = ((x * 7 + y * 13 + (x * y) % 17) * 0.6180339887) % 1.0; n = steps
            for s in range(n):
                t0 = L * (s / n) ** 1.8; t1 = L * ((s + 1) / n) ** 1.8; t = t0 + (t1 - t0) * j; dt = t1 - t0; px, py, pz = o[0] + dx * t, o[1] + dy * t, o[2] + dz * t; b = b0 * math.exp(-max(pz - gz, 0.0) / H) + b1
                if turb > 0: q = fbm((px + wind[0]) * tf, (py + wind[1]) * tf, (pz + wind[2]) * tf * 1.7, 5, 0.55, seed); b *= max(0.02, 1 + turb * q * 1.9)
                V = 1.0
                if shk > 0:
                    u = shM[0, 0] * px + shM[0, 1] * py + shM[0, 2] * pz + shM[0, 3]; v = shM[1, 0] * px + shM[1, 1] * py + shM[1, 2] * pz + shM[1, 3]; q = shM[2, 0] * px + shM[2, 1] * py + shM[2, 2] * pz + shM[2, 3]
                    iu, iv = int(u * S), int(v * S)
                    if 0 <= iu < S and 0 <= iv < S and sh[iv, iu] < q - 0.05: V = 1 - shk
                a = math.exp(-b * dt); acc += tr * (1 - a) * V; tr *= a
                if tr < 0.003: break
            for k in range(3): O[y, x, k] = acc * Jt[y, x, k]
            T[y, x] = tr
    return O, T
@njit(cache=True, fastmath=True, parallel=True)
def beams(o, D, tm, Ls, dens, turb, tf, wind, seed, steps):
    """Light scattered out of lamps. A row of Ls: position, axis, cos(outer), cos(inner), r, g, b, reach, asymmetry, size. Outer < -1: a bare lamp."""
    h, w = D.shape[0], D.shape[1]; O = np.zeros((h, w, 3), np.float32); N = Ls.shape[0]
    for y in prange(h):
        for x in range(w):
            dx, dy, dz = D[y, x, 0], D[y, x, 1], D[y, x, 2]; Z = tm[y, x]; j = ((x * 5 + y * 11 + (x * y) % 19) * 0.6180339887) % 1.0
            for l in range(N):
                L = Ls[l]; qx, qy, qz = L[0] - o[0], L[1] - o[1], L[2] - o[2]; tc = qx * dx + qy * dy + qz * dz; d2 = max(qx * qx + qy * qy + qz * qz - tc * tc, 0.0); hh = math.sqrt(d2 + L[13] ** 2); R = L[11]
                if d2 > R * R: continue
                half = math.sqrt(max(R * R - d2, 0.0)); lo, hi = max(tc - half, 0.02), min(tc + half, Z); cone = L[6] > -1
                if cone:          # only the stretch of the ray that is inside the cone
                    c2 = L[6] * L[6]; da = dx * L[3] + dy * L[4] + dz * L[5]; ca = -(qx * L[3] + qy * L[4] + qz * L[5]); A = da * da - c2; B = da * ca + tc * c2; C = ca * ca - c2 * (qx * qx + qy * qy + qz * qz); di = B * B - A * C
                    if di <= 0:
                        if A < 0: continue
                    else:
                        sq = math.sqrt(di); r1, r2 = (-B - sq) / A, (-B + sq) / A
                        if r1 > r2: r1, r2 = r2, r1
                        if A < 0: lo, hi = max(lo, r1), min(hi, r2)
                        elif da > 0: lo = max(lo, r2)
                        else: hi = min(hi, r1)
                if hi <= lo: continue
                a0, a1 = math.atan((lo - tc) / hh), math.atan((hi - tc) / hh); m = 0.0
                for s in range(steps):
                    if cone and L[6] > 0.9877: t = lo + (hi - lo) * (s + j) / steps; wq = (hi - lo) / steps
                    else: th = a0 + (a1 - a0) * (s + j) / steps; t = tc + hh * math.tan(th); wq = (a1 - a0) / steps / hh * ((t - tc) ** 2 + hh * hh)
                    px, py, pz = o[0] + dx * t, o[1] + dy * t, o[2] + dz * t; vx, vy, vz = px - L[0], py - L[1], pz - L[2]; r = math.sqrt(vx * vx + vy * vy + vz * vz) + 1e-6; c = (vx * L[3] + vy * L[4] + vz * L[5]) / r; f = 1.0
                    if cone: f = ss(L[6], L[7], c)
                    if f <= 0: continue
                    f *= math.exp(-r * dens * 0.8) * max(0.0, 1 - r / R); ph = hg(-(vx * dx + vy * dy + vz * dz) / r * -1.0, L[12]) if L[12] != 0 else 0.0796
                    if L[6] > 0.9877: f *= 0.02          # a searchlight: rays run parallel, no falloff
                    else: f /= (r * r + L[13] ** 2)
                    if turb > 0: f *= max(0.05, 1 + turb * 1.8 * fbm((px + wind[0]) * tf, (py + wind[1]) * tf, (pz + wind[2]) * tf * 1.6, 4, 0.55, seed))
                    m += f * ph * wq
                m *= dens
                O[y, x, 0] += m * L[8]; O[y, x, 1] += m * L[9]; O[y, x, 2] += m * L[10]
    return O
@njit(cache=True, fastmath=True, parallel=True)
def puffs(o, D, tm, P, out, J, seed):
    """Banks of spray, smoke and steam: soft ellipsoids with torn edges, laid over the picture from the far one to the near one. Row: centre, radii, density, r, g, b, add r, g, b, noise scale."""
    h, w = D.shape[0], D.shape[1]
    for y in prange(h):
        for x in range(w):
            for i in range(P.shape[0]):
                p = P[i]; qx, qy, qz = (o[0] - p[0]) / p[3], (o[1] - p[1]) / p[4], (o[2] - p[2]) / p[5]; ex, ey, ez = D[y, x, 0] / p[3], D[y, x, 1] / p[4], D[y, x, 2] / p[5]; a = ex * ex + ey * ey + ez * ez; b = (qx * ex + qy * ey + qz * ez) / a; m = qx * qx + qy * qy + qz * qz - b * b * a
                if m > 5.5: continue
                sa = math.sqrt(a); tau = p[6] * math.exp(-m) * 0.886 / sa * (math.erf((tm[y, x] + b) * sa) - math.erf(b * sa))
                if tau < 1e-4: continue
                t = min(max(-b, 0.0), tm[y, x]); f = p[13]; n = fbm((o[0] + D[y, x, 0] * t) * f, (o[1] + D[y, x, 1] * t) * f, (o[2] + D[y, x, 2] * t) * f, 6, 0.58, seed + i % 7); t1 = t + 0.6 / sa; n2 = fbm((o[0] + D[y, x, 0] * t1) * f * 1.7, (o[1] + D[y, x, 1] * t1) * f * 1.7, (o[2] + D[y, x, 2] * t1) * f * 1.7, 5, 0.58, seed + 11); e = 1 + 1.5 * n + 1.0 * n2 - m * 0.16
                if e <= 0: continue
                al = 1 - math.exp(-tau * e * e); li = 0.80 + 0.35 * n2
                for k in range(3): out[y, x, k] = out[y, x, k] * (1 - al) + al * li * (J[y, x, k] * p[7 + k] + p[10 + k])
def streaks(shape, n, L, ang, seed, spread=4, width=1.0, jitter=.5):
    """Blown grains or rain: n soft dashes, length L px, seen as the shutter saw them."""
    H, W = shape; r = np.random.default_rng(seed); a = np.zeros(shape, np.float32); _streak(a, r.uniform(-L, W + L, n), r.uniform(-L, H + L, n), np.radians(ang + r.normal(0, spread, n)), L * r.lognormal(0, jitter, n), width * r.uniform(.5, 1.6, n), r.random(n) ** 3); return a
@njit(cache=True, fastmath=True)
def _streak(a, X, Y, A, L, W, I):
    H, Wd = a.shape
    for i in range(len(X)):
        c, s = math.cos(A[i]), math.sin(A[i]); n = int(L[i]) + 1; w = W[i]; R = int(w * 2) + 1
        for q in range(n):
            f = q / n; e = math.sin(f * math.pi) * I[i]; x, y = X[i] + c * q, Y[i] + s * q; ix, iy = int(math.floor(x)), int(math.floor(y))
            for v in range(iy - R, iy + R + 1):
                if v < 0 or v >= H: continue
                for u in range(ix - R, ix + R + 1):
                    if u < 0 or u >= Wd: continue
                    p = -(u - x) * s + (v - y) * c; al = (u - x) * c + (v - y) * s
                    if abs(al) <= 0.5: a[v, u] += e * math.exp(-(p / w) ** 2)

# ---------------------------------------------------------------- the print
def blur(a, s): return np.stack([_blur(a[..., k], s) for k in range(a.shape[2])], -1) if a.ndim == 3 else _blur(a, s)
def _blur(a, s):
    if s < 6: return ni.gaussian_filter(a, s, mode='nearest', truncate=3.0)
    f = max(1, int(s / 3)); h, w = a.shape; H, W = h // f * f, w // f * f; b = a[:H, :W].reshape(h // f, f, w // f, f).mean((1, 3)); b = ni.gaussian_filter(b, s / f, mode='nearest', truncate=3.0); return ni.zoom(b, (h / b.shape[0], w / b.shape[1]), order=1, mode='nearest', grid_mode=True)[:h, :w]
def curve(x, con=1.0, toe=0.0, white=11.0):
    """Scene light (middle grey 0.18) to print, 0..1 display-linear-ish. Long soft shoulder, firm shadows."""
    v = np.log2(np.maximum(x, 1e-6) / .18); s = 0.62 * con; y = 1 / (1 + np.exp(-(v * s + 0.0)) ** 1.0); y = y ** (1.0 + toe); return y
def grade(a, g):
    """a: scene-linear, exposed so that 0.18 is mid grey."""
    temp, tint = g.get('temp', 0), g.get('tint', 0); a = a * np.array([1 + .16 * temp, 1 - .05 * tint, 1 - .16 * temp], np.float32)
    M = np.array([[.842, .079, .079], [.042, .878, .080], [.042, .079, .879]], np.float32); m = g.get('bleed', .9); M = np.eye(3, dtype=np.float32) * (1 - m) + M * m; a = np.maximum(a @ M.T, 0)
    con = g.get('contrast', 1.0); lo, hi = np.array(g.get('lo', (0, 0, 0)), np.float32), np.array(g.get('hi', (0, 0, 0)), np.float32); v = np.log2(np.maximum(a, 1e-7) / .18); y = 1 / (1 + np.exp(-(v * .80 * con - .12)))          # display value, gamma already in the curve
    tl = g.get('toe', .022); y = np.maximum(y - tl, 0) / (1 - tl); wp = g.get('wp', .97); y = np.minimum(y / wp, 1.15); y = np.where(y > .85, .85 + .15 * (1 - np.exp(-(y - .85) / .15)), y)
    l = (y @ np.array([.26, .66, .08], np.float32))[..., None]; y = l + (y - l) * g.get('sat', 1.0); am = g.get('amber', 0); y = np.concatenate([y[..., :1], y[..., 1:2] - am * np.clip(np.minimum(y[..., :1], y[..., 1:2]) - y[..., 2:3] - .11, 0, 1), y[..., 2:3]], -1) if am else y; y = y + lo * (1 - l) ** 3 + hi * l ** 2 * .6; bl = g.get('black', .012); return np.clip(bl + y * (1 - bl), 0, 1)
def finish(pid, half=False, spec=None, save=True):
    t0 = time.time(); J = json.load(open(f'{WORK}/raw/{pid}.json')); g = J['grade']; rgb, al, dep = plates(f'{WORK}/raw/{pid}.exr'); H, W = al.shape; c = J['camera']; R = np.array(c['matrix'])[:3, :3]; o = np.array(c['matrix'])[:3, 3]; asp = H / W; tx = c['sensor'] / 2 / c['lens']
    if H > 1100 and half: rgb, al, dep = rgb[::2, ::2], al[::2, ::2], dep[::2, ::2]; H, W = al.shape
    px = ((np.arange(W) + .5) / W * 2 - 1) * tx + 2 * c['shift'][0] * tx; py = (1 - (np.arange(H) + .5) / H * 2) * tx * asp + 2 * c['shift'][1] * tx; D = np.stack([np.broadcast_to(px, (H, W)), np.broadcast_to(py[:, None], (H, W)), np.full((H, W), -1.0)], -1); ln = np.linalg.norm(D, axis=-1); D = (D / ln[..., None]) @ R.T
    sky = K.Sky(**J['sky']); tm = np.where((al > .003) & (dep < 1e6), dep, 0); hole = (al > .003) & (dep >= 1e6)
    if hole.any(): tm = np.where(hole, ni.maximum_filter(tm, 5), tm)
    tm = np.where(al > .003, tm * ln, 1e6).astype(np.float64); amin = float(al.min())
    if amin < .999 and not J.get('noSky'):
        f = 1; S, through = sky.radiance(D[f // 2::f, f // 2::f], 150 if W > 1200 else 72); zoom = (lambda a: ni.zoom(a, (H / a.shape[0], W / a.shape[1]) + (1,) * (a.ndim - 2), order=1, mode='nearest', grid_mode=True)) if f > 1 else (lambda a: a); S = zoom(S); through = zoom(through)
        dk = J.get('disk', {}); cs = D @ sky.sun; through = np.where(through > .55, through, 0)
        if dk.get('on', 1) and sky.sun[2] > -.02: r = math.radians(dk.get('r', .42)); e = np.clip((cs - math.cos(r * 1.25)) / (math.cos(r) - math.cos(r * 1.25)), 0, 1); S += (e * through ** 1.6 * dk.get('power', 60) * sky.gain)[..., None] * (sky.light * .1); vis = float((through * (e > .5)).sum() / max((e > .5).sum(), 1)); th = np.degrees(np.arccos(np.clip(cs, -1, 1))); S += ((dk.get('bloom', 4.0) * vis * (2.2 * np.exp(-th / .55) + .50 * np.exp(-th / 2.2) + .12 * np.exp(-th / 7))) * sky.gain)[..., None].astype(np.float32) * (sky.light * .1).astype(np.float32)
        S *= J.get('skyk', 1.0)
    else: S = np.zeros((H, W, 3), np.float32)
    A = J['air']; out = None
    if A.get('b0', 0) + A.get('b1', 0) > 0:
        Jt = np.ones((H, W, 3), np.float32) * np.array(A['color'], np.float32) if A.get('color') else sky.horizon(D, A.get('lift', .03)); Jt = Jt * A.get('gain', 1.0) * np.array(A.get('tint', (1, 1, 1)), np.float32) + np.array(A.get('add', (0, 0, 0)), np.float32)
        sh, shM, shk = np.ones((2, 2), np.float32), np.eye(4), 0.0
        if A.get('shafts') and J.get('shadow'): q = J['shadow']; sh = plates(f'{WORK}/raw/{pid}_sun.exr')[2][::-1].copy(); shM = np.array(q['matrix']); shk = float(A['shafts'])
        skyfar = A.get('far', 400.0); F, T = haze(o, D, tm, Jt, A['b0'], A.get('H', 2.0), A.get('b1', 0), sky.sun, np.ascontiguousarray(sh, np.float32), shM, shk, A.get('turb', 0.0), A.get('tf', .15), np.array(A.get('wind', (0, 0, 0)), float), int(A.get('seed', 3)), A.get('steps', 40), skyfar, A.get('gz', 0.0))
        if shk or A.get('turb'): F = blur(F, 1.2 * W / 1920)
        base = rgb + (1 - al[..., None]) * S; skyhold = A.get('sky', 1.0); Tm = np.where(al > .003, T, 1 - (1 - T) * skyhold); Fm = np.where((al > .003)[..., None], F, F * skyhold); out = base * Tm[..., None] + Fm
    else: out = rgb + (1 - al[..., None]) * S; T = np.ones((H, W), np.float32)
    B = J.get('beams') or []
    if B:
        P = J.get('beamair', {}); rows = np.array([[*b['p'], *b.get('d', (1, 0, 0)), math.cos(math.radians(b['outer'])) if 'outer' in b else -2, math.cos(math.radians(b.get('inner', b.get('outer', 0) * .5))), *b['c'], b.get('reach', 60), b.get('g', .5), b.get('size', .05)] for b in B], float)
        G = beams(o, D, np.where(al > .5, tm, 1e5), rows, P.get('dens', .02), P.get('turb', 0.0), P.get('tf', .5), np.array(P.get('wind', (0, 0, 0)), float), 11, P.get('steps', 24)); out = out + blur(G, 1.0 * W / 1920)
    if J.get('spray'):
        import story_spray as Y; Jh = sky.horizon(D, A.get('lift', .03)) * A.get('gain', 1.0) * np.array(A.get('tint', (1, 1, 1)), np.float32); ab = A.get('b0', 0) * .6 + A.get('b1', 0); out = Y.spray(np.ascontiguousarray(out, np.float32).copy(), J, o, R, c, np.where(al > .003, tm, 1e6), sky, lambda z: (math.exp(-ab * z), Jh), J['spray'].get('scale', 1.0) * (W / 3840) ** 1.0 if W < 3000 else 1.0)
    if J.get('mist'):
        f0 = np.array(J['camera']['matrix'])[:3, :3] @ np.array([0, 0, -1.0]); rows = sorted(([*m['p'], *m['r'], m['k'], *(m.get('c') or (1, 1, 1)), *(m.get('add') or (0, 0, 0)), m.get('f') or .9 / max(min(m['r']), .2)] for m in J['mist']), key=lambda m: -float((np.array(m[:3]) - o) @ f0)); out = np.ascontiguousarray(out, np.float32); puffs(o, D, tm, np.array(rows, float), out, np.ascontiguousarray((lambda a: a * .45 + a.mean(-1, keepdims=True) * .55)(sky.horizon(D, J.get('mistlift', .12))), np.float32), 31)
    for q in J.get('streaks') or []:
        s = streaks((H, W), int(q['n']), q['len'] * W / 1920, q['ang'], q.get('seed', 1), q.get('spread', 4), q.get('w', .8) * W / 1920); s = blur(s, q.get('blur', .5) * W / 1920); lum = blur(out, 30 * W / 1920) if q.get('lit', 1) else 1.0; out = out * (1 - np.clip(s * q.get('hide', 0), 0, .9))[..., None] + s[..., None] * (lum * q.get('k', 1.0) + np.array(q.get('add', (0, 0, 0)), np.float32))
    # ---- exposure and print
    lum = out @ np.array([.2126, .7152, .0722], np.float32); z = lum[int(H * .08):int(H * .82)]; key = float(np.exp(np.mean(np.log(np.maximum(z, 1e-6)))));  ev = g.get('ev', 0.0); k = (g['exposure'] if 'exposure' in g else .12 / key) * 2 ** ev; out = np.minimum(out * k, 60); s = W / 1920
    print(f'  {pid}: key {key:.4g}, exposure {k / 2 ** ev:.4g}')
    hot = np.maximum(out - 1.0, 0); hot = hot / (1 + hot / 12); hl = g.get('halation', .5); gl = g.get('glow', .35)
    out = out + hl * (blur(hot, 5 * s) * np.array([.16, .05, .015], np.float32) + blur(hot, 14 * s) * np.array([.085, .024, .008], np.float32)) + gl * (blur(hot, 38 * s) * .06 + blur(hot, 130 * s) * .045); out = out * (1 - g.get('mist', .06)) + blur(out, 22 * s) * g.get('mist', .06)          # halation round hot things, veiling glare, a breath of diffusion
    yy, xx = np.mgrid[0:H, 0:W]; r2 = ((xx / W - .5) * 2) ** 2 * .72 + ((yy / H - .47) * 2) ** 2 * .42; out *= (1 / (1 + g.get('vignette', .34) * r2) ** 2)[..., None].astype(np.float32)
    im = grade(out.astype(np.float32), g); im = blur(im, .55 * s)
    if W > 2200: im = im[:H // 2 * 2, :W // 2 * 2].reshape(H // 2, 2, W // 2, 2, 3).mean((1, 3)); H, W = H // 2, W // 2
    im = im + .55 * (im - blur(im, .9)); rng = np.random.default_rng(sum(map(ord, pid))); n = ni.gaussian_filter(rng.normal(0, 1, (H, W)).astype(np.float32), .62) * 1.9 + ni.gaussian_filter(rng.normal(0, 1, (H, W)).astype(np.float32), 1.5) * 1.6; nc = np.stack([ni.gaussian_filter(rng.normal(0, 1, (H, W)).astype(np.float32), .8) * 2.0 for _ in range(3)], -1); l = im.mean(-1); amp = g.get('grain', .0105) * (0.45 + 1.1 * np.sqrt(np.clip(l, 0, 1)) * (1 - .75 * l)); im = im + (amp * n)[..., None] + (amp[..., None] * nc * .35); im = np.clip(im, 0, 1)
    if save:
        from PIL import Image; p = f'{WORK}/out/{pid}.png'; Image.fromarray((im * 255 + .5 + rng.uniform(-.5, .5, im.shape)).clip(0, 255).astype(np.uint8)).save(p, compress_level=6); print('FILM', p, im.shape[1], im.shape[0], f'{time.time() - t0:.1f} s')
    return im
def ship(ids):
    """Copy the approved stills into the game, after checking their size."""
    from PIL import Image; import shutil; d = f'{ROOT}/game/Assets/Ebbfall/Resources/Art/Story'; os.makedirs(d, exist_ok=True)
    for i in ids:
        f = f'{WORK}/out/{i}.png'; im = Image.open(f); want = (2560, 1080) if i.endswith('_wide') else (1920, 1080); assert im.size == want and im.mode == 'RGB', (i, im.size, im.mode); shutil.copyfile(f, f'{d}/{i}.png'); print('SHIPPED', i, im.size)
if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'pano': q = json.load(open(a[1])); s = K.Sky(**q); exr_write(a[2], K.pano(s, 2560)); json.dump(dict(light=(s.light * s.gain).tolist(), sun=s.sun.tolist(), amb=(s.amb * s.gain).tolist()), open(a[2] + '.json', 'w'))
    elif a[0] == 'ship': ship(a[1:])
    elif a[0] == 'finish':
        for p in a[1:]:
            if not p.startswith('--'): finish(p, '--half' in a)
