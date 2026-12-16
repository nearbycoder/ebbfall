"""Clothes and kit for the portraits: simulated coats and scarves on the CC0 body, hand-shaped collars, real knitted yarn, leather, buckles."""
import bpy, math, os, hashlib, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from portraits_face import source, make, normals, ss, vnoise, spline, A
from portraits_hair import curves, _n
import portraits_mat as M
import portraits_stage as S

CACHE = os.path.join(S.WORK, 'cache')

# ---------------------------------------------------------------- body under the clothes
class Body:
    """Torso and upper arms, blended like the face, with the arms lowered. Used as collider and as the pattern the clothes are cut from."""
    def __init__(self, fem=0.0, wide=1.0, deep=1.0, drop=34, shrug=0.0, lean=0.0, arm_l=None, arm_r=None):
        m, f, q, _ = source('torso'); b = m * (1 - fem) + f * fem; self.b = b; v = b.copy(); low = ss(-b[:, 2], .10, .20); v[:, 0] *= 1 + (wide - 1) * low; v[:, 1] = .07 + (v[:, 1] - .07) * (1 + (deep - 1) * low)
        for s, dr in ((1, arm_l if arm_l is not None else drop), (-1, arm_r if arm_r is not None else drop)):
            j = A([s * .165 * wide, .085, -.235]); x = (v[:, 0] - j[0]) * s; k = ss(x - .25 * (v[:, 2] - j[2]), -.045, .050) * (v[:, 0] * s > .06); a = np.radians(dr) * k * s; d = v - j; ca, sa = np.cos(a), np.sin(a); v[:, 0] = j[0] + d[:, 0] * ca + d[:, 2] * sa; v[:, 2] = j[2] + d[:, 2] * ca - d[:, 0] * sa
        v[:, 2] += shrug * ss(np.abs(b[:, 0]), .05, .13) * low; self.v = v; self.q = q.reshape(-1, 4); self.x = np.abs(b[:, 0]); self.arm = ss(self.x, .17, .24)
    def bvh(self): return BVHTree.FromPolygons(self.v.tolist(), self.q.tolist())

def _cache(key, fn):
    os.makedirs(CACHE, exist_ok=True); p = os.path.join(CACHE, hashlib.md5(repr(key).encode()).hexdigest()[:16] + '.npy')
    if os.path.exists(p): return np.load(p)
    import time; t = time.time(); r = fn(); np.save(p, r); print('  simulated in', round(time.time() - t, 1), 's'); return r

def simulate(v, q, colliders, frames=45, pin=None, grow=0.05, mass=0.35, tension=25, bend=1.5, gravity=1.0, gap=0.003, selfc=True, quality=7, damping=6.0, friction=12, pressure=0.0, key=None, wind=None):
    """Blender cloth. colliders: list of (v, q). pin: per-vertex 0..1. grow: how much longer the cloth becomes than its pattern, which is what makes folds."""
    def run():
        sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, frames; o = make('sim', v, q); o.data.shade_smooth(); cs = []; print('sim', len(v), 'verts', frames, 'frames')
        for cv, cq in colliders: c = make('col', cv, cq); m = c.modifiers.new('c', 'COLLISION'); c.collision.thickness_outer = gap; c.collision.thickness_inner = 0.02; c.collision.cloth_friction = friction; c.collision.damping = 0.6; cs.append(c)
        m = o.modifiers.new('cloth', 'CLOTH'); st, cc = m.settings, m.collision_settings; st.quality = quality; st.mass = mass * 0.001 * 50; st.tension_stiffness = st.compression_stiffness = tension; st.shear_stiffness = tension * .4; st.bending_stiffness = bend; st.tension_damping = st.compression_damping = damping; st.air_damping = 2.0; st.shrink_min = -grow; st.effector_weights.gravity = gravity
        if pin is not None: g = o.vertex_groups.new(name='pin'); [g.add([int(i)], float(pin[i]), 'REPLACE') for i in np.flatnonzero(pin > 0.01)]; st.vertex_group_mass = 'pin'; st.pin_stiffness = 1.0
        if pressure: st.use_pressure = True; st.uniform_pressure_force = pressure
        cc.distance_min = gap; cc.collision_quality = 3; cc.use_self_collision = selfc; cc.self_distance_min = gap * 0.9; cc.self_friction = 5
        for f in range(1, frames + 1): sc.frame_set(f)
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); r = np.empty(len(e.vertices) * 3, np.float32); e.vertices.foreach_get('co', r); r = r.reshape(-1, 3).astype(float)
        for c in cs + [o]: bpy.data.objects.remove(c)
        sc.frame_set(1); return r
    return _cache((key, len(v), float(np.round(v.sum(), 4)), frames, grow, mass, tension, bend, gravity, gap, selfc, pressure, 2), run) if key else run()

def quadnormals(v, q): return normals(v, np.asarray(q))

def smooth(v, q, it=1, w=0.5, keep=None):
    q = np.asarray(q); e = np.unique(np.sort(np.vstack([q[:, [i, (i + 1) % 4]] for i in range(4)]), 1), axis=0); a, b = e.T; deg = np.maximum(np.bincount(a, minlength=len(v)) + np.bincount(b, minlength=len(v)), 1)
    for _ in range(it): m = np.stack([(np.bincount(a, v[b, k], len(v)) + np.bincount(b, v[a, k], len(v))) / deg for k in range(3)], 1); v = v + (m - v) * (w if keep is None else (w * (1 - keep))[:, None])
    return v

def cloth_object(name, v, q, mat, thick=0.0016, sub=1, uv=None, cav_it=5, cav_scale=0.0022, bevel=False):
    """Turn arrays into a garment: hollow/ridge attribute for wear, thickness, smoothing, fabric UVs in metres."""
    v, q = np.asarray(v, float), np.asarray(q); o = make(name, v, q); n = quadnormals(v, q); L = smooth(v, q, cav_it, 1.0); c = ((L - v) * n).sum(1); a = o.data.attributes.new('cav', 'FLOAT', 'POINT'); a.data.foreach_set('value', (np.clip(c / cav_scale, -1, 1) * .5 + .5).astype(np.float32))
    if uv is None: th = np.arctan2(v[:, 0], -(v[:, 1] - .07)); uv = np.stack([th * .17, v[:, 2]], 1)
    u = o.data.uv_layers.new(name='UVMap'); li = np.empty(len(o.data.loops), np.int32); o.data.loops.foreach_get('vertex_index', li); u.data.foreach_set('uv', uv[li].astype(np.float32).ravel())
    if thick: s = o.modifiers.new('t', 'SOLIDIFY'); s.thickness = thick; s.offset = 1; s.use_rim = True
    if sub: s = o.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = sub
    o.data.materials.append(mat); return o

def coat(body, select, loose=0.010, key='coat', grow=0.05, frames=45, shape=None, extra=(), noise=0.004, pin=None, big=0.0, **kw):
    """Cut a garment from the body surface and let it hang. select(b) -> bool per vertex in base space. shape(b, v, n) -> extra offset vectors. Returns (v, q, base positions)."""
    v, q = body.v, body.q; keep = select(body.b)[q].all(1); q2 = q[keep]; used = np.unique(q2); idx = -np.ones(len(v), int); idx[used] = np.arange(len(used)); q2 = idx[q2]; n = normals(v, q); s = v.copy()
    n = smooth(n, q, 30, .6); n = _n(n); s = smooth(s, q, 14, .5); o = s + n * (loose + noise * (1 + vnoise(v, 16, 5, 2))[:, None]); o = o + (shape(body.b, v, n) if shape else 0); o = o + n * (big * vnoise(v * [1, 1, .55], 22, 11, 2))[:, None]; o = o[used]; b = body.b[used]
    skin = body.q[(body.b[:, 2] < -.10)[body.q].all(1)]; r = simulate(o, q2, [(body.v, skin)] + list(extra), frames, grow=grow, key=key, pin=None if pin is None else pin(b), **kw) if frames else o; return r, q2, b

# ---------------------------------------------------------------- shaped strips: collars, straps, bands
def grid(name, P, mat, closed=False, thick=0.002, sub=1, **kw):
    """Surface from a (U, V, 3) array of points. closed: U wraps round."""
    U, V = P.shape[:2]; i = np.arange(U * V).reshape(U, V); a = np.vstack([i, i[:1]]) if closed else i; q = np.stack([a[:-1, :-1], a[1:, :-1], a[1:, 1:], a[:-1, 1:]], -1).reshape(-1, 4); du = np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1); u = np.r_[0, np.cumsum(du)][:U]; dv = np.linalg.norm(np.diff(P, axis=1), axis=2).mean(0); w = np.r_[0, np.cumsum(dv)]
    uv = np.stack([np.repeat(u, V), np.tile(w, U)], 1); return cloth_object(name, P.reshape(-1, 3), q, mat, thick, sub, uv, **kw)

def ring(bvhs, centre, up=(0, 0, 1), n=96, gap=0.004, far=0.30, start=0.0, span=360, fwd=(0, -1, 0), smoothing=3, default=0.07):
    """Points round a body part: rays shot inwards at `centre` in the plane across `up`. Angle 0 = forwards, positive towards the person's left."""
    up = Vector(up).normalized(); f = Vector(fwd); f = (f - up * f.dot(up)).normalized(); l = up.cross(f); l = -l if l.x < 0 and abs(l.x) > .3 else l; c = Vector(centre); a = np.radians(start + np.linspace(0, span, n, endpoint=span < 360)); rr = []
    for t in a:
        d = f * math.cos(t) + l * math.sin(t); best = default
        for b in bvhs:
            h = b.ray_cast(c + d * far, -d, far)
            if h[0] is not None: best = max(best, (h[0] - c).dot(d)) if best != default else (h[0] - c).dot(d)
        rr.append(best)
    r = np.array(rr)
    for _ in range(smoothing): r = np.maximum(r, (np.roll(r, 1) + r + np.roll(r, -1)) / 3) if span == 360 else np.maximum(r, np.convolve(np.pad(r, 1, 'edge'), [1 / 3] * 3, 'valid'))
    D = np.array([f * math.cos(t) + l * math.sin(t) for t in a]); return np.array(c) + D * (r + gap)[:, None], D, np.array(up)

def sweep(name, path, up, out, profile, mat, closed=True, sub=1, smooth_=True):
    """Solid strip: profile = closed outline [(along up, along out), ...] carried along the path."""
    path, out = np.asarray(path), np.asarray(out); up = np.broadcast_to(np.asarray(up, float), path.shape); pr = np.asarray(profile, float); n, m = len(path), len(pr); v = (path[:, None] + up[:, None] * pr[None, :, :1] + out[:, None] * pr[None, :, 1:]).reshape(-1, 3); i = np.arange(n * m).reshape(n, m); a = np.vstack([i, i[:1]]) if closed else i; b = np.roll(a, -1, 1); q = np.stack([a[:-1], b[:-1], b[1:], a[1:]], -1).reshape(-1, 4).tolist()
    if not closed: q += [i[0].tolist()[::-1], i[-1].tolist()]
    o = make(name, v, q, smooth_); o.data.materials.append(mat)
    if sub: s = o.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = sub
    return o

def tube(name, pts, r, mat, res=8, cyclic=False, radii=None):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 4; c.use_fill_caps = True; s = c.splines.new('NURBS' if len(pts) > 3 else 'POLY'); s.points.add(len(pts) - 1); s.points.foreach_set('co', np.hstack([np.asarray(pts, float), np.ones((len(pts), 1))]).ravel()); s.use_cyclic_u = cyclic; s.use_endpoint_u = not cyclic; s.order_u = min(4, len(pts)); s.resolution_u = res
    if radii is not None: s.points.foreach_set('radius', np.asarray(radii, float))
    o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); c.materials.append(mat); return o

def lathe(name, prof, mat, n=64, at=(0, 0, 0), axis=(0, 0, 1), sub=1, close=False, scale=(1, 1, 1), hard=False):
    """prof: [(radius, height), ...] spun round `axis`."""
    p = np.asarray(prof, float); t = np.linspace(0, 2 * np.pi, n, endpoint=False); v = np.stack([np.outer(np.cos(t), p[:, 0]), np.outer(np.sin(t), p[:, 0]), np.broadcast_to(p[:, 1], (n, len(p)))], -1).reshape(-1, 3) * np.asarray(scale); R = np.array(Vector((0, 0, 1)).rotation_difference(Vector(axis).normalized()).to_matrix()); v = v @ R.T + np.asarray(at); i = np.arange(n * len(p)).reshape(n, -1); a = np.vstack([i, i[:1]]); q = np.stack([a[:-1, :-1], a[1:, :-1], a[1:, 1:], a[:-1, 1:]], -1).reshape(-1, 4).tolist()
    if close: q += [i[:, 0].tolist()[::-1], i[:, -1].tolist()]
    o = make(name, v, q, not hard); o.data.materials.append(mat)
    if sub: s = o.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = sub
    return o

def block(name, size, at, mat, rot=(0, 0, 0), bevel=0.0008):
    x, y, z = (a / 2 for a in size); v = [(sx * x, sy * y, sz * z) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]; o = make(name, v, [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]], False); o.location = at; o.rotation_euler = [math.radians(a) for a in rot]; o.data.materials.append(mat)
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 2
    return o

def stitches(name, path, mat, length=0.0032, gap=0.0012, r=0.00035, out=None):
    """Sewn thread along a path of points (dashes that dive into the cloth)."""
    p = spline(path, 0.0004); per = int((length + gap) / 0.0004); k = max(3, int(length / 0.0004)); c = []
    for i in range(0, len(p) - k, per): c.append(p[np.linspace(i, i + k, 5).astype(int)])
    if not c: return None
    c = np.array(c); n = np.zeros_like(c[:, 0]) + (np.asarray(out) if out is not None else np.array([0, -1, 0.0])); c = c + n[:, None] * (np.array([-1, .6, 1, .6, -1]) * r)[None, :, None]; return curves(name, c, r, r, mat)

# ---------------------------------------------------------------- wool
def knit(name, pos, stitches_, rows, mat, r=0.00115, rib=0, depth=0.9, bulge=1.15, fuzz=0, fuzz_mat=None, seed=4, closed=True, loose=0.05, pp=12):
    """Real yarn. pos(u, v) -> (points, normals) with u, v arrays in 0..1 (u round, v up). rib: width of the rib in stitches (0 = plain)."""
    rng = np.random.default_rng(seed); ph = np.linspace(0, 2 * np.pi * stitches_, stitches_ * pp + 1); out = []
    for j in range(rows):
        st = ph / (2 * np.pi); wob = np.interp(st, np.arange(stitches_ + 1), rng.normal(0, loose, stitches_ + 1)); x = st + 0.23 * np.sin(2 * ph); y = j + 0.5 - bulge * 0.5 * np.cos(ph) + wob; z = np.cos(2 * ph) * depth
        if rib: k = np.floor(st / rib) % 2; z = np.where(k == 0, z + 0.55, -z - 1.7)
        u = np.clip(x / stitches_, 0, 1) if not closed else (x / stitches_) % 1.0; p, n = pos(u, np.clip(y / rows, 0, 1)); out.append(p + n * (z * r)[:, None])
    out = np.array(out); o = curves(name, out, r, r, mat)
    if fuzz:
        P = out.reshape(-1, 3); i = rng.integers(0, len(P), fuzz); d = _n(rng.normal(0, 1, (fuzz, 3))); L = rng.uniform(.0015, .0050, fuzz); t = np.linspace(0, 1, 5); bendv = rng.normal(0, 1, (fuzz, 3)); curves(name + '_fuzz', P[i][:, None] + d[:, None] * (r * .7 + L[:, None] * t)[..., None] + bendv[:, None] * (L[:, None] * .35 * t ** 2)[..., None], .000026, .000012, fuzz_mat or mat)
    return o

def grid_pos(P):
    """Bilinear lookup in a (U, V, 3) grid closed in U, for knit()."""
    U, V = P.shape[:2]; du = np.roll(P, -1, 0) - np.roll(P, 1, 0); dv = np.gradient(P, axis=1); N = _n(np.cross(du, dv))
    def f(u, v):
        a, b = u * U, v * (V - 1); i, j = np.floor(a).astype(int) % U, np.minimum(np.floor(b).astype(int), V - 2); s, t = (a - np.floor(a))[:, None], (b - j)[:, None]; i1 = (i + 1) % U
        L = lambda X: X[i, j] * (1 - s) * (1 - t) + X[i1, j] * s * (1 - t) + X[i, j + 1] * (1 - s) * t + X[i1, j + 1] * s * t
        return L(P), _n(L(N))
    return f

def fleece(name, v, q, mat, n=30000, length=0.016, r=0.00004, seed=3, curl=0.0035, clumps=900, P=9, flat=0.25):
    """Shearling: curly locks that gather into clumps."""
    rng = np.random.default_rng(seed); q = np.asarray(q); nr = normals(v, q); ar = np.linalg.norm(np.cross(v[q[:, 2]] - v[q[:, 0]], v[q[:, 3]] - v[q[:, 1]]), axis=1)
    def pick(m): f = rng.choice(len(q), m, p=ar / ar.sum()); a, b = rng.random(m), rng.random(m); k = np.stack([(1 - a) * (1 - b), a * (1 - b), a * b, (1 - a) * b], 1)[..., None]; return (v[q[f]] * k).sum(1), _n((nr[q[f]] * k).sum(1))
    cp, cn = pick(clumps); cd = _n(cn + rng.normal(0, flat, (clumps, 3)) + [0, 0, -.12]); cph = rng.uniform(0, 6.28, clumps); p, nn = pick(n); idx = np.empty(n, int)
    for s in range(0, n, 4000): idx[s:s + 4000] = np.argmin(((p[s:s + 4000, None] - cp[None]) ** 2).sum(2), 1)
    t = np.linspace(0, 1, P)[None, :, None]; L = (length * rng.uniform(.6, 1.1, n))[:, None, None]; d = cd[idx]; e1 = _n(np.cross(d, [0.3, 0.5, 0.8])); e2 = np.cross(d, e1); a = t * 7.5 + cph[idx][:, None, None] + rng.normal(0, .35, (n, 1, 1)); tip = cp[idx] + d * length * .9; c = p[:, None] + d[:, None] * L * t; c = c + (tip[:, None] - (p + d * L[:, 0])[:, None]) * t ** 1.6 * .62 + (e1[:, None] * np.cos(a) + e2[:, None] * np.sin(a)) * curl * np.minimum(1, t * 2.5); return curves(name, c, r, r * .5, mat)

# ---------------------------------------------------------------- hands
FINGERS = dict(index=[(.030, -.0885), (.042, -.1385), (.049, -.1635), (.054, -.1885)], middle=[(.010, -.0915), (.011, -.1455), (.0155, -.1735), (.0185, -.2035)], ring=[(-.010, -.0895), (-.0145, -.1425), (-.014, -.1675), (-.0125, -.1925)], little=[(-.028, -.0815), (-.043, -.1235), (-.049, -.1435), (-.052, -.1635)], thumb=[(.035, -.0335), (.060, -.0555), (.075, -.0825), (.092, -.1085)])
def hand(name, mat, curl=(70, 85, 55), thumb=(38, 30, 35), spread=0.0, fat=0.0, left=True, per=None, cut=.06):
    """A hand with bent fingers. Fingers point to -z, palm to +y, thumb to +x (right hand) or -x (left). fat: glove thickness. Returns the object, unplaced."""
    v, _, q, ls = source('hand'); q = q.reshape(-1, 4); v = v.copy(); b = v.copy(); nm = list(FINGERS); P = {}
    for f, j in FINGERS.items():
        J = []
        for x, z in j: i = np.hypot(b[:, 0] - x, b[:, 2] - z) < .008; J.append([x, b[i, 1].mean() if i.any() else 0.0, z])
        P[f] = np.array(J)
    def near(J, p):                                       # distance to the finger's polyline
        d = np.full(len(p), 9.0)
        for a, c in zip(J[:-1], J[1:]): ab = c - a; t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1.4); d = np.minimum(d, np.linalg.norm(p - (a + t[:, None] * ab), axis=1))
        return d
    D = np.stack([near(P[f], b) for f in nm], 1); own = np.exp(-(D / .006) ** 2); own /= own.sum(1, keepdims=True) + 1e-9; palm = np.array([0, 1.0, 0])
    for k, f in enumerate(nm):
        J = P[f].copy(); ang = thumb if f == 'thumb' else (per or {}).get(f, curl); w0 = own[:, k]
        for j in (0, 1, 2):
            base = P[f]; d = _n(base[j + 1] - base[j]); prev = _n(base[j] - base[j - 1]) if j else d; s = (b - base[j]) @ _n(d + prev); w = ss(s, -.007, .007) * (w0 if f != 'thumb' or j else np.where(D[:, k] < .03, ss(w0, .2, .8), 0)); dn = _n(J[j + 1] - J[j]); ax = _n(np.cross(dn, palm)) if f != 'thumb' else _n(np.cross(dn, _n(np.array([-.75, .9, -.45]) if j == 0 else np.array([-1.0, .35, -.25])))); a = np.radians(ang[j]) * w; r = v - J[j]
            v = r * np.cos(a)[:, None] + np.cross(np.broadcast_to(ax, r.shape), r) * np.sin(a)[:, None] + ax * (r @ ax)[:, None] * (1 - np.cos(a))[:, None] + J[j]; c, si = math.cos(math.radians(ang[j])), math.sin(math.radians(ang[j]))
            for m in range(j + 1, 4): r1 = J[m] - J[j]; J[m] = r1 * c + np.cross(ax, r1) * si + ax * (r1 @ ax) * (1 - c) + J[j]
    v = smooth(v, q, 2, .35); n = normals(v, q); v = v + n * fat
    if left: v[:, 0] *= -1; q = q[:, ::-1]
    keep = (v[:, 2] < cut)[q].all(1); u = np.unique(q[keep]); idx = -np.ones(len(v), int); idx[u] = np.arange(len(u)); return cloth_object(name, v[u], idx[q[keep]], mat, 0, 2, uv=v[u][:, [0, 2]], cav_it=6, cav_scale=.0015)

def place(o, at, x, z):
    """Orient an object: its local x and z axes point along the given world directions."""
    z = Vector(z).normalized(); x = Vector(x); x = (x - z * x.dot(z)).normalized(); y = z.cross(x); o.matrix_world = Matrix.Translation(Vector(at)) @ Matrix((x, y, z)).transposed().to_4x4(); return o
