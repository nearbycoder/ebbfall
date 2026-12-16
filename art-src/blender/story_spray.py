"""White water, as the camera sees it: millions of droplets thrown on real paths, lit through their own thickness, smeared by the shutter.

Plain Python (numpy + numba). story_film calls spray() with the notes a scene left in J['spray'] = dict(jets=[...], key=..., ...). A jet is a mouth (origin o and
two edge vectors u, v), a throw velocity, an age and how torn it is; where it meets the floor it bursts again and drifts off as smoke.
"""
import math, numpy as np
from numba import njit, prange
from story_sky import perlin, fbm, ss, hg

@njit(cache=True, fastmath=True, parallel=True)
def throw(n, o, u, v, w, T, spread, turb, clump, g, floor, splash, drift, seed, age, drag, taper, mist):
    """Positions, velocities and weights of n drops."""
    P = np.empty((n, 3), np.float32); V = np.empty((n, 3), np.float32); W = np.zeros(n, np.float32); sp = math.sqrt(w[0] ** 2 + w[1] ** 2 + w[2] ** 2); C = 256
    for c in prange(C):
        np.random.seed(seed * 1009 + c)
        for i in range(c, n, C):
            a, b = np.random.random() * 2 - 1, np.random.random(); t = T * np.random.random() ** (1 / age); a0 = a; born = -t
            # the mouth spits in gouts: where and when the noise is high
            q = fbm(a * 2.6 + 7, b * 1.8, born * 2.6, 5, 0.62, seed); dens = 0.42 + 1.9 * q
            if dens < np.random.random() * 0.9: W[i] = 0; P[i] = 0; V[i] = 0; continue
            edge = 1 + 0.9 * spread * t; x = np.empty(3); vel = np.empty(3); k1 = perlin(a * 3.1, b * 2.7, born * 2.3, seed + 3); k2 = perlin(a * 3.1 + 9, b * 2.7, born * 2.3, seed + 4); k3 = perlin(a * 3.1, b * 2.7 + 9, born * 2.3, seed + 5); sl = 1 + spread * (0.8 * k1 + 0.35 * np.random.normal()) - 0.22 * abs(a) ** 3 * taper
            for k in range(3): vel[k] = w[k] * sl + (u[k] * k2 * 0.55 + (v[k] * k3 * 0.55)) * spread * 1.4 + np.random.normal() * sp * spread * 0.055
            f = (1 - math.exp(-drag * t)) / drag
            for k in range(3): x[k] = o[k] + a * u[k] * (1 - 0.10 * min(t, 1.0) * taper) + b * v[k] + vel[k] * f
            x[2] -= 0.5 * g * t * t * (1 - 0.18 * drag * t); vel[2] -= g * t * 0.9
            for k in range(2): vel[k] *= math.exp(-drag * t)
            # turbulence grows with age: three sizes of swirl
            am = turb * t ** 1.25
            for s in range(3):
                fr = clump * 2.1 ** s; m = am / 2.0 ** s; x[0] += m * perlin(x[1] * fr, x[2] * fr + 3, born * .7 + x[0] * fr * .5, seed + 11 + s); x[1] += m * perlin(x[2] * fr + 5, x[0] * fr, born * .7 + x[1] * fr * .5, seed + 21 + s); x[2] += 0.8 * m * perlin(x[0] * fr, x[1] * fr + 8, born * .7 + x[2] * fr * .5, seed + 31 + s)
            wt = 1.0
            if x[2] < floor:
                if np.random.random() > splash: W[i] = 0; P[i] = 0; V[i] = 0; continue
                over = floor - x[2]; up = over * (0.25 + 0.75 * np.random.random()) * 0.55 * (1 + 0.9 * perlin(x[0] * 0.35, x[1] * 0.35, 1.3, seed + 41)); r = np.random.random() ** 1.7; x[2] = floor + up * r * drift; sc = 0.35 * up + 0.15
                x[0] += np.random.normal() * sc + w[0] / sp * up * 0.6 * r; x[1] += np.random.normal() * sc + w[1] / sp * up * 0.6 * r
                for s in range(3): fr = clump * 1.3 * 2.1 ** s; m = 0.9 * up / 1.9 ** s; x[0] += m * perlin(x[1] * fr, x[2] * fr + 3, x[0] * fr, seed + 51 + s); x[1] += m * perlin(x[2] * fr + 5, x[0] * fr, x[1] * fr, seed + 61 + s); x[2] = max(floor, x[2] + 0.7 * m * perlin(x[0] * fr, x[1] * fr + 8, x[2] * fr, seed + 71 + s))
                vel[0] *= 0.25; vel[1] *= 0.25; vel[2] = sp * 0.12 * r; wt = (1 - 0.55 * r) * mist
            P[i, 0], P[i, 1], P[i, 2] = x[0], x[1], x[2]; V[i, 0], V[i, 1], V[i, 2] = vel[0], vel[1], vel[2]; W[i] = wt * np.random.random() ** -0.0 * (0.5 + np.random.random())
    return P, V, W

@njit(cache=True, fastmath=True)
def _grid(P, W, lo, c, nx, ny, nz):
    G = np.zeros((nz, ny, nx), np.float32)
    for i in range(len(P)):
        if W[i] <= 0: continue
        x, y, z = (P[i, 0] - lo[0]) / c, (P[i, 1] - lo[1]) / c, (P[i, 2] - lo[2]) / c; a, b, d = int(x), int(y), int(z)
        if 0 <= a < nx and 0 <= b < ny and 0 <= d < nz: G[d, b, a] += W[i]
    return G
@njit(cache=True, fastmath=True, parallel=True)
def _shade(G, d, c, k, far=40):
    """How much light from direction d (or from a point when far < 0) reaches each cell."""
    nz, ny, nx = G.shape; S = np.empty((nz, ny, nx), np.float32)
    for z in prange(nz):
        for y in range(ny):
            for x in range(nx):
                a = 0.0; px, py, pz = x + .5, y + .5, z + .5
                for s in range(1, far):
                    st = 0.6 + s * 0.14; px += d[0] * st; py += d[1] * st; pz += d[2] * st; i, j, l = int(px), int(py), int(pz)
                    if i < 0 or j < 0 or l < 0 or i >= nx or j >= ny or l >= nz: break
                    a += G[l, j, i] * st
                    if a * k * c > 7: break
                S[z, y, x] = math.exp(-a * k * c)
    return S
@njit(cache=True, fastmath=True, parallel=True)
def _tri(S, P, lo, c):
    """Light at each drop, read smoothly between the cells."""
    nz, ny, nx = S.shape; o = np.empty(len(P), np.float32)
    for i in prange(len(P)):
        x, y, z = min(max((P[i, 0] - lo[0]) / c - .5, 0.0), nx - 1.001), min(max((P[i, 1] - lo[1]) / c - .5, 0.0), ny - 1.001), min(max((P[i, 2] - lo[2]) / c - .5, 0.0), nz - 1.001); a, b, d = int(x), int(y), int(z); fx, fy, fz = x - a, y - b, z - d; m = 0.0
        for q in range(8):
            u, v, w = q & 1, (q >> 1) & 1, q >> 2; m += S[min(d + w, nz - 1), min(b + v, ny - 1), min(a + u, nx - 1)] * (fx if u else 1 - fx) * (fy if v else 1 - fy) * (fz if w else 1 - fz)
        o[i] = m
    return o
@njit(cache=True, fastmath=True, parallel=True)
def _splat(P, V, W, L, idx, o, R, f, w, h, sx, sy, tm, A, C, dt, size, sub):
    """One slab of drops onto the picture: A optical depth, C depth-weighted light. Each thread paints its own band of rows."""
    B = 48
    for bd in prange(B):
        y0, y1 = h * bd // B, h * (bd + 1) // B
        for q in range(len(idx)):
            i = idx[q]; x, y, z = P[i, 0] - o[0], P[i, 1] - o[1], P[i, 2] - o[2]; cz = -(R[0, 2] * x + R[1, 2] * y + R[2, 2] * z)
            if cz < 1.2: continue
            cy = R[0, 1] * x + R[1, 1] * y + R[2, 1] * z; pc = (h / w - (cy / cz * f - sy)) * .5 * w - .5; mg = 16 + 0.5 * dt * (abs(V[i, 0]) + abs(V[i, 1]) + abs(V[i, 2])) / cz * f * .5 * w * 1.5
            if pc < y0 - mg or pc > y1 + mg: continue
            for s in range(sub):
                jt = (i * 0.6180339887498949 + s * 0.38196601) % 1.0; u = (s + jt) / sub - 0.5; x, y, z = P[i, 0] + V[i, 0] * dt * u - o[0], P[i, 1] + V[i, 1] * dt * u - o[1], P[i, 2] + V[i, 2] * dt * u - o[2]; cx = R[0, 0] * x + R[1, 0] * y + R[2, 0] * z; cy = R[0, 1] * x + R[1, 1] * y + R[2, 1] * z; cz = -(R[0, 2] * x + R[1, 2] * y + R[2, 2] * z)
                if cz < 1.0: continue
                px = (cx / cz * f + 1 - sx) * .5 * w - .5; py = (h / w - (cy / cz * f - sy)) * .5 * w - .5; ix, iy = int(math.floor(px)), int(math.floor(py)); r = max(size * f / cz * .5 * w, 0.0); a = W[i] * r * r * 3.14 / sub; rr = r + .5; n = int(math.ceil(rr))
                if ix < -14 or ix > w + 14 or iy + 14 < y0 or iy - 14 > y1: continue
                di = math.sqrt(x * x + y * y + z * z)
                if n <= 1:
                    fx, fy = px - ix, py - iy
                    for dy in range(2):
                        Y = iy + dy
                        if Y < y0 or Y >= y1: continue
                        for dx in range(2):
                            X = ix + dx
                            if 0 <= X < w and di < tm[Y, X] + .15: m = a * (fx if dx else 1 - fx) * (fy if dy else 1 - fy); A[Y, X] += m; C[Y, X, 0] += m * L[i, 0]; C[Y, X, 1] += m * L[i, 1]; C[Y, X, 2] += m * L[i, 2]
                else:
                    if n > 12: n = 12; rr = 12.0
                    tot = 1.5708 * rr * rr
                    for dy in range(-n, n + 1):
                        Y = iy + dy
                        if Y < y0 or Y >= y1: continue
                        for dx in range(-n, n + 1):
                            e = 1 - ((ix + dx - px) ** 2 + (iy + dy - py) ** 2) / (rr * rr); X = ix + dx
                            if e > 0 and 0 <= X < w and di < tm[Y, X] + .15: m = a * e / tot; A[Y, X] += m; C[Y, X, 0] += m * L[i, 0]; C[Y, X, 1] += m * L[i, 1]; C[Y, X, 2] += m * L[i, 2]

def spray(out, J, o, R, cam, tm, sky, haze=None, scale=1.0):
    """Lay the scene's white water over the picture. haze(depth) -> (transmission, airlight) so far water fades like everything else."""
    S = J['spray']; H, W = tm.shape; P, V, Q = [], [], []
    for i, j in enumerate(S['jets']):
        n = int(j.get('n', 3e6) * scale); a = throw(n, np.array(j['o'], float), np.array(j['u'], float), np.array(j['v'], float), np.array(j['w'], float), j.get('T', 2.4), j.get('spread', .2), j.get('turb', 1.0), j.get('clump', .35), j.get('g', 4.9), j.get('floor', 0.0), j.get('splash', .7), j.get('drift', 1.0), j.get('seed', 1) + i, j.get('age', 1.0), j.get('drag', .12), j.get('taper', 1.0), j.get('mist', 1.0)); ok = a[2] > 0; P.append(a[0][ok]); V.append(a[1][ok]); Q.append(a[2][ok] * j.get('k', 1.0) / scale)
    P, V, Q = np.concatenate(P), np.concatenate(V), np.concatenate(Q); c = S.get('cell', .45); lo = np.percentile(P[::50], .2, axis=0) - c * 2; hi = np.percentile(P[::50], 99.8, axis=0) + c * 2; dim = np.minimum(((hi - lo) / c).astype(int) + 1, 420); size = S.get('size', .03); k = S.get('sigma', 1.0) * size * size * math.pi / c ** 3; G = _grid(P, Q, lo, c, int(dim[0]), int(dim[1]), int(dim[2])); rd = lambda d, kk: _tri(_shade(G, np.array(d, float), c, kk), P, lo.astype(np.float64), float(c)); D = P - o; D /= np.linalg.norm(D, axis=1, keepdims=True)
    amb = np.array(S.get('amb') or (sky.amb * sky.gain * S.get('ambk', 1.0)), float); up = (rd([.15, -.1, 1.0], k) + rd([-.7, -.5, .45], k) + rd([.7, -.5, .45], k)) / 3; L = amb[None] * (S.get('fill', .12) + 1.05 * up)[:, None]
    keys = S.get('keys') or [dict(dir=list(sky.sun), c=list(sky.light * sky.gain))]
    for q in keys:
        d = np.array(q['dir'], float); d /= np.linalg.norm(d); T = rd(d, k * q.get('soft', .6)); ph = .5 * (1 + .6 * (D @ d)) / math.pi + q.get('rim', .35) * np.clip(D @ d, 0, 1) ** 6; fall = 1.0
        if 'at' in q: r = np.linalg.norm(P - np.array(q['at'], float), axis=1); fall = np.exp(-(r / q.get('reach', 30)) ** 2)[:, None]
        L = L + np.array(q['c'], float)[None] * (T * ph)[:, None] * fall
    L = L.astype(np.float32); f = cam['lens'] / (cam['sensor'] / 2); z = (P - o) @ (R @ np.array([0, 0, -1.0])); nS = S.get('slabs', 36); ok = np.flatnonzero(z > .3); e = np.quantile(z[ok][::20], np.linspace(0, 1, nS + 1)); e[0], e[-1] = 0, 1e9; b = np.digitize(z[ok], e) - 1; order = np.argsort(b, kind='stable'); bs = np.searchsorted(b[order], np.arange(nS + 1)); tm32 = np.ascontiguousarray(tm, np.float32); R = np.ascontiguousarray(R, float)
    for s in range(nS - 1, -1, -1):
        idx = ok[order[bs[s]:bs[s + 1]]]
        if not len(idx): continue
        A = np.zeros((H, W), np.float32); C = np.zeros((H, W, 3), np.float32); _splat(P, V, Q, L, idx, o, R, f, W, H, 2 * cam['shift'][0], 2 * cam['shift'][1], tm32, A, C, S.get('shutter', .014), size, S.get('sub', 4)); m = A > 1e-6; col = C[m] / A[m][:, None]; al = 1 - np.exp(-A[m] * S.get('sigma', 1.0))
        if haze is not None: t_, j_ = haze(float(np.median(z[idx[::7]]))); col = col * t_ + j_[m] * (1 - t_)
        out[m] = out[m] * (1 - al[:, None]) + col * al[:, None]
    print(f'  spray: {len(P) / 1e6:.1f} M drops, {dim} cells'); return out
