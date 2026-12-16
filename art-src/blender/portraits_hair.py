"""Hair for the portraits, grown strand by strand in numpy: scalp hair, brows, lashes, stubble, peach fuzz, plus the wet line of the eyes."""
import bpy, math, numpy as np
from mathutils import Vector
from portraits_face import ss, vnoise, normals, EYE, R_EYE, spline, make
import portraits_mat as M

def curves(name, pts, r0, r1=None, mat=None, taper=1.0):
    """pts: (strands, points, 3). Radius goes from r0 at the root to r1 at the tip; r0 may be per strand."""
    S, P = pts.shape[:2]; c = bpy.data.hair_curves.new(name); c.add_curves([P] * S); c.points.foreach_set('position', np.asarray(pts, np.float32).ravel()); r1 = r0 if r1 is None else r1; t = np.linspace(0, 1, P) ** taper; r = np.broadcast_to(np.asarray(r0, float).reshape(-1, 1), (S, 1)) * (1 - t) + np.broadcast_to(np.asarray(r1, float).reshape(-1, 1), (S, 1)) * t
    a = c.attributes.get('radius') or c.attributes.new('radius', 'FLOAT', 'POINT'); a.data.foreach_set('value', r.astype(np.float32).ravel()); o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o)
    if mat: c.materials.append(mat)
    return o

def scatter(face, density, n, rng, pose=True):
    """Random roots on the skin, density = per-vertex weight. Returns position, normal, base-space position."""
    q = face.q; v = face.v; w = np.clip(density[q].mean(1), 0, None); ar = np.linalg.norm(np.cross(v[q[:, 2]] - v[q[:, 0]], v[q[:, 3]] - v[q[:, 1]]), axis=1); p = w * ar; f = rng.choice(len(q), n, p=p / p.sum()); a, b = rng.random(n), rng.random(n); k = np.stack([(1 - a) * (1 - b), a * (1 - b), a * b, (1 - a) * b], 1)[..., None]
    return (v[q[f]] * k).sum(1), _n((face.n[q[f]] * k).sum(1)), (face.b[q[f]] * k).sum(1)

def _n(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)

# ---------------------------------------------------------------- scalp
def scalp(b, front=0.062, temple=0.045, recede=0.0, side=0.010, burn=-0.012, nape=-0.062, rng=None, noise=0.003, seed=3, soft=0.007):
    """Density 0..1 of the hairline in base-head space. front/temple/side/nape: hairline heights; burn: bottom of the sideburn; recede pulls back the temples."""
    th = np.degrees(np.arctan2(np.abs(b[:, 0]), -(b[:, 1] - 0.075))); z = np.interp(th, [0, 14, 30, 44, 54, 62, 70, 78, 86, 96, 108, 122, 150, 180], [front, front - 0.001 + recede * 0.2, front + recede, temple + recede, 0.030, burn + 0.006, burn, burn + 0.002, 0.004, side + 0.004, 0.000, -0.026, nape, nape]) + vnoise(b, 120, seed, 3) * noise; return ss(b[:, 2] - z, -soft * 0.4, soft) * (b[:, 2] > -0.09)

def off_head(face, p, gap):
    """Push points out of the skin (and out of anything else in the same BVH list)."""
    out = p.copy()
    for i, c in enumerate(p):
        h = face.bvh.find_nearest(Vector(c))
        if h[0] is not None:
            d = (Vector(c) - h[0]).dot(h[1])
            if d < gap and (Vector(c) - h[0]).length < 0.05: out[i] = h[0] + h[1] * gap
    return out

def grow(face, root, nrm, base, flow, length, P=12, lift=0.35, gravity=0.0, gap=0.0015, wander=0.0, rng=None, stiff=0.55, curl=0.0, curl_f=2.0, layer=0.0):
    """Guides: each strand leaves along its normal, then bends to flow(position, base, t) -> direction. layer: extra height that grows away from the scalp."""
    n = len(root); step = (np.broadcast_to(length, n) / (P - 1))[:, None]; pts = np.empty((n, P, 3)); pts[:, 0] = root - nrm * 0.0006; d = _n(nrm * lift + flow(root, base, 0.0) * (1 - lift)); rng = rng or np.random.default_rng(1); ph = rng.uniform(0, 6.28, n)
    for k in range(1, P):
        t = k / (P - 1); want = flow(pts[:, k - 1], base, t); d = _n(d * (1 - stiff) + _n(want + rng.normal(0, wander, (n, 3)) + np.array([0, 0, -gravity * t])) * stiff); p = pts[:, k - 1] + d * step
        pts[:, k] = off_head(face, p, gap * min(1, t * 4) + layer * t)
    if curl: 
        t = np.linspace(0, 1, P)[None, :, None]; tan = _n(np.gradient(pts, axis=1)); side = _n(np.cross(tan, nrm[:, None] + 1e-3)); up = np.cross(side, tan); a = t * curl_f * 6.28 + ph[:, None, None]; pts = pts + (side * np.cos(a) + up * np.sin(a)) * curl * np.minimum(1, t * 3)
    return pts

def children(guides, roots, n, rng, density_roots, clump=0.5, frizz=0.0006, spread=0.0006, trim=0.25, k=3, kink=0.0):
    """Strands between the guides. density_roots: (n,3) root positions on the scalp."""
    G, P = guides.shape[:2]; g0 = roots; out = np.empty((n, P, 3)); t = np.linspace(0, 1, P)[None, :, None]
    for s in range(0, n, 4000):
        r = density_roots[s:s + 4000]; d = np.linalg.norm(r[:, None] - g0[None], axis=2); i = np.argpartition(d, k, 1)[:, :k]; w = 1 / (np.take_along_axis(d, i, 1) + 0.0008) ** 2; w /= w.sum(1, keepdims=True); rel = guides - guides[:, :1]; m = (rel[i] * w[..., None, None]).sum(1) + r[:, None]
        near = np.take_along_axis(i, np.argmax(w, 1)[:, None], 1)[:, 0]; c = guides[near]; tt = t ** 1.5; out[s:s + 4000] = m * (1 - clump * tt) + c * clump * tt
    cut = 1 - rng.random((n, 1, 1)) ** 2 * trim; seg = out - out[:, :1]; x = np.linspace(0, 1, P)[None, :] * cut[:, :, 0] * (P - 1); i0 = np.minimum(x.astype(int), P - 2); f = (x - i0)[..., None]; out = out[:, :1] + np.take_along_axis(seg, i0[..., None], 1) * (1 - f) + np.take_along_axis(seg, i0[..., None] + 1, 1) * f
    walk = np.cumsum(rng.normal(0, 1, (n, P, 3)), 1) / math.sqrt(P); out += walk * frizz * t + rng.normal(0, 1, (n, 1, 3)) * spread * np.minimum(1, t * 4)
    if kink: out += rng.normal(0, kink, (n, P, 3)) * np.minimum(1, t * 5)
    return out

# ---------------------------------------------------------------- face hair
def brows(face, mat, shape, n=420, length=0.0085, seed=5, r=0.000042, messy=0.25, sides=(1, -1), lift=0.22, thick=1.0):
    """shape: [(x, z, half height), ...] from the nose outwards, in front-view base coordinates."""
    rng = np.random.default_rng(seed); pts = np.array(shape, float); b = face.b; out, rad = [], []
    for s in sides:
        x = b[:, 0] * s; zc, hh = np.interp(x, pts[:, 0], pts[:, 1]), np.interp(x, pts[:, 0], pts[:, 2]); d = np.clip(1 - np.abs(b[:, 2] - zc) / np.maximum(hh, 1e-4), 0, 1) ** 0.6 * (x > pts[0, 0] - 0.001) * (x < pts[-1, 0]) * (b[:, 1] < 0.03)
        d = d * ss(x, pts[0, 0] - 0.001, pts[0, 0] + 0.006); p, nr, bb = scatter(face, d, n, rng); u = np.clip((bb[:, 0] * s - pts[0, 0]) / (pts[-1, 0] - pts[0, 0]), 0, 1); rel = (bb[:, 2] - np.interp(bb[:, 0] * s, pts[:, 0], pts[:, 1])) / np.maximum(np.interp(bb[:, 0] * s, pts[:, 0], pts[:, 2]), 1e-4)
        up = 1.15 * (1 - u) ** 1.6 - 0.35 * u - rel * 0.55; dr = np.stack([np.full(n, s * 1.0) * (0.25 + u), 0.35 * u, up], 1) + rng.normal(0, messy, (n, 3)); R = face.pose_m[0] if face.pose_m else np.eye(3); dr = _n(dr) @ R.T; dr = _n(dr - (dr * nr).sum(1, keepdims=True) * nr + nr * lift); L = length * (0.55 + 0.45 * np.sin(np.pi * np.clip(u * 0.8 + 0.2, 0, 1))) * rng.uniform(0.6, 1.1, n); t = np.linspace(0, 1, 6)
        tg = _n(dr - (dr * nr).sum(1, keepdims=True) * nr); c = p[:, None] - nr[:, None] * 0.0004 + tg[:, None] * (L[:, None] * t)[..., None] + nr[:, None] * (L[:, None] * lift * (t * 1.5 - 0.7 * t ** 2))[..., None]; down = np.array([0, 0, -1.0]) @ R.T; c += (down * ((L * np.maximum(u - 0.2, 0))[:, None] * 0.35 * t ** 2)[..., None]); out.append(c); rad.append(rng.uniform(0.7, 1.25, n) * r * thick)
    return curves('brows', np.vstack(out), np.concatenate(rad), np.concatenate(rad) * 0.25, mat)

def lid_edge(face, side, n=60):
    """Find the upper and lower lid margins by looking at the eye from straight ahead (head space). Returns (upper, lower, centre) after posing."""
    R, pv = face.pose_m if face.pose_m else (np.eye(3), np.zeros(3)); c0 = EYE * [side, 1, 1] + face.eye_off[side]; f = Vector(R @ np.array([0, 1.0, 0])); ups, los = [], []
    def skin_first(x, z):
        o = face.at([[x, -0.06, z]])[0]; h = face.bvh.ray_cast(Vector(o), f, 0.12)
        if h[0] is None: return None
        # distance from the eyeball surface along the ray
        dx, dz = x - c0[0], z - c0[2]; rr = (R_EYE * face.eye_r) ** 2 - dx * dx - dz * dz
        if rr <= 0: return h[0], True
        ye = c0[1] - math.sqrt(rr); return h[0], h[3] - 0.06 < ye
    for x in np.linspace(c0[0] - 0.0135, c0[0] + 0.0135, n):
        zs = np.linspace(c0[2] - 0.009, c0[2] + 0.009, 73); st = [skin_first(x, z) for z in zs]; op = [i for i, q in enumerate(st) if q and not q[1]]
        if len(op) < 2: continue
        lo, hi = op[0], op[-1]
        if hi + 1 < len(zs) and lo > 0: ups.append(np.array(st[hi + 1][0])); los.append(np.array(st[lo - 1][0]))
    return np.array(ups), np.array(los), face.at(c0)[0]

def lashes(face, mat, up=0.0075, low=0.004, n=(95, 55), seed=9, r=0.000050, droop=0.0, skip_low=False):
    rng = np.random.default_rng(seed); out = []; R = face.pose_m[0] if face.pose_m else np.eye(3); fwd, upv, rt = R @ np.array([0, -1.0, 0]), R @ np.array([0, 0, 1.0]), R @ np.array([1.0, 0, 0]); tears = []
    for s in (1, -1):
        U, Lw, c = lid_edge(face, s)
        if len(U) < 6: print('no lid edge', s, len(U)); continue
        U, Lw = spline(U[::3], 0.0004), spline(Lw[::3], 0.0004); t = np.linspace(0, 1, 7)
        for E, cnt, ln, sg in ((U, n[0], up, 1), (Lw, n[1], low, -1)):
            if sg < 0 and skip_low: continue
            i = rng.integers(2, len(E) - 2, cnt); p = E[i] + rng.normal(0, 0.00012, (cnt, 3)); lat = ((p - c) @ rt) / 0.013; L = ln * rng.uniform(0.55, 1.05, cnt) * (0.75 + 0.35 * np.clip(lat * s, -1, 1)) * (1 if sg > 0 else 0.9); cl = np.round(lat * 9) / 9 - lat
            d0 = fwd + rt * (lat * 0.75 + cl * 0.6)[:, None] + upv * sg * (-0.15 - droop * 0.5 if sg > 0 else 0.45); d1 = fwd * 0.45 + rt * (lat * 0.9)[:, None] + upv * sg * (1.05 - droop * 1.3 if sg > 0 else 0.6); d0, d1 = _n(d0), _n(d1 + rng.normal(0, 0.12, (cnt, 3)))
            out.append(p[:, None] + d0[:, None] * (L[:, None] * (t - 0.5 * t ** 2))[..., None] + d1[:, None] * (L[:, None] * 0.5 * t ** 2)[..., None])
        w = Lw + upv * 0.00012 + _n(c - Lw) * 0.0001; tears.append(w)
    o = curves('lashes', np.vstack(out), r, r * 0.2, mat); wm = M.wet()
    for w in tears:
        w = w[2:-2]; curves('tear', w[None], 0.00019, 0.00019, wm)
    return o

def stubble(face, mask, mat, n=9000, length=(0.0006, 0.0022), r=0.000045, seed=11, down=0.8, rough=0.35, lift=0.5, name='stubble'):
    rng = np.random.default_rng(seed); p, nr, b = scatter(face, mask, n, rng); R = face.pose_m[0] if face.pose_m else np.eye(3); d = _n(np.stack([np.sign(b[:, 0]) * 0.15, np.full(n, 0.15), np.full(n, -1.0)], 1) * down + rng.normal(0, rough, (n, 3))) @ R.T; d = _n(d - (d * nr).sum(1, keepdims=True) * nr + nr * lift); L = rng.uniform(*length, n); t = np.linspace(0, 1, 3)
    c = p[:, None] - nr[:, None] * 0.0003 + d[:, None] * (L[:, None] * t)[..., None]; return curves(name, c, r * rng.uniform(0.7, 1.2, n), r * 0.5, mat)

def vellus(face, mat, n=26000, seed=13, length=(0.0006, 0.0020), r=0.000011):
    """Peach fuzz: only seen against the rim light, but its absence is what makes a face look cast in plastic."""
    b = face.b; m = ss(b[:, 2], -0.13, -0.10) * (1 - face.mask.get('lips', 0)) * (1 - ss(b[:, 1], 0.05, 0.09))
    for s in (1, -1): m = m * ss(np.linalg.norm(b - EYE * [s, 1, 1], axis=1), 0.015, 0.02)
    return stubble(face, m, mat, n, length, r, seed, 0.7, 0.5, 0.75, 'vellus')
