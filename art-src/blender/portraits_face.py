"""Heads for the portraits: one CC0 anatomical base (portraits_src.blend), reshaped in numpy into invented people.

All brushes take landmarks in the untouched base head (origin between the eyes, metres, +x = person's left, -y = forward), so the order of the
edits does not matter. Painted masks (lips, stubble, sunburn, grime ...) are point attributes read by portraits_mat.skin."""
import bpy, os, math, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'portraits_src.blend'); EYE = np.array([0.0329, 0, 0]); R_EYE = 0.01235
A = np.array

def ss(x, a=0.0, b=1.0): t = np.clip((np.asarray(x, np.float64) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

_src = {}
def source(name):
    if name not in _src:
        with bpy.data.libraries.load(SRC) as (a, b): b.objects = [name]
        o = b.objects[0]; me = o.data; n = len(me.vertices); v = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', v); q = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', q); f = None
        s = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', s)
        if 'female' in me.attributes: f = np.empty(n * 3, np.float32); me.attributes['female'].data.foreach_get('vector', f); f = f.reshape(-1, 3).astype(np.float64)
        _src[name] = v.reshape(-1, 3).astype(np.float64), f, q, s
    return _src[name]

def make(name, v, q, smooth=True, coll=None):
    """Mesh object from arrays (quads, or any list of faces)."""
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(v, np.float32), [], q if isinstance(q, list) else np.asarray(q).reshape(-1, 4) if np.asarray(q).ndim == 1 else q); me.validate(); me.update()
    if smooth: me.shade_smooth()
    o = bpy.data.objects.new(name, me); (coll or bpy.context.scene.collection).objects.link(o); return o

def normals(v, q):
    d1, d2 = v[q[:, 2]] - v[q[:, 0]], v[q[:, 3]] - v[q[:, 1]]; fn = np.cross(d1, d2); n = np.zeros_like(v)
    for i in range(4):
        for a in range(3): n[:, a] += np.bincount(q[:, i], fn[:, a], len(v))
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)

def spline(pts, step=0.0012):
    """Catmull-Rom through pts, resampled to an even step."""
    p = np.asarray(pts, float)
    if len(p) == 2: c = p[0] + (p[1] - p[0]) * np.linspace(0, 1, 60)[:, None]
    else:
        e = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); t = np.linspace(0, 1, 40, endpoint=False)[:, None]
        c = np.vstack([0.5 * (2 * e[i] + (e[i + 1] - e[i - 1]) * t + (2 * e[i - 1] - 5 * e[i] + 4 * e[i + 1] - e[i + 2]) * t ** 2 + (3 * e[i] - e[i - 1] - 3 * e[i + 1] + e[i + 2]) * t ** 3) for i in range(1, len(p))] + [p[-1:]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; n = max(3, int(s[-1] / step)); u = np.linspace(0, s[-1], n); return np.stack([np.interp(u, s, c[:, i]) for i in range(c.shape[1])], 1)

def vnoise(p, f, seed=0, octaves=3, gain=0.5):
    """Smooth value noise in 3D, about -1..1."""
    out = np.zeros(len(p)); amp, tot = 1.0, 0.0
    for o in range(octaves):
        x = p * f * 2 ** o + 31.7 * (seed + 1) + o * 17.3; i = np.floor(x).astype(np.int64); t = x - i; t = t * t * t * (t * (6 * t - 15) + 10); r = 0
        for c in range(8):
            d = A([c & 1, c >> 1 & 1, c >> 2 & 1]); h = i + d; k = (h[:, 0] * 374761393 + h[:, 1] * 668265263 + h[:, 2] * 2147483647 + (seed + o) * 1274126177) & 0xffffffff; k = ((k ^ (k >> 13)) * 1274126177) & 0xffffffff; k = (k ^ (k >> 16)) & 0xffffffff
            w = np.prod(np.where(d, t, 1 - t), 1); r = r + w * (k / 2 ** 31 - 1)
        out += amp * r; tot += amp; amp *= gain
    return out / tot * 1.6

class Face:
    def __init__(self, fem=0.0, seed=1):
        m, f, q, s = source('head'); self.b = m * (1 - fem) + f * fem; self.v = self.b.copy(); self.q = q.reshape(-1, 4); self.rng = np.random.default_rng(seed); self.seed = seed; self.fem = fem
        self.n0 = normals(self.b, self.q); self.mask = {}; self.gaze = (0, 0); self.eye_off = {1: np.zeros(3), -1: np.zeros(3)}; self.eye_r = 1.0; self.cr = np.zeros(len(self.b)); self.pose_m = None; self.kd = None
        e = np.vstack([self.q[:, [i, (i + 1) % 4]] for i in range(4)]); self.e = np.unique(np.sort(e, 1), axis=0)
    # --- weights
    def _d(self, p, s=1): p = np.asarray(p, float) * (A([s, 1, 1])); return self.b - p
    def w(self, p, r, s=1):
        """Smooth ball of influence; r can be per axis."""
        d = np.linalg.norm(self._d(p, s) / np.asarray(r, float), axis=1); return np.where(d < 1, (1 - d * d) ** 2, 0)
    def sides(self, p, sym): return (1,) if abs(p[0]) < 1e-6 else ((1, -1) if sym is True else (sym,) if sym in (1, -1) else (1,))
    # --- shape
    def grab(self, p, r, d, sym=True, k=None):
        """Pull a soft ball of flesh. sym: True = both sides, 1 / -1 = only the person's left / right. k scales the two sides unevenly."""
        for s in self.sides(p, sym): self.v += self.w(p, r, s)[:, None] * np.asarray(d, float) * A([s, 1, 1]) * (1 if k is None else k[0] if s == 1 else k[1])
        return self
    def swell(self, p, r, a, sym=True):
        for s in self.sides(p, sym): self.v += (self.w(p, r, s) * a)[:, None] * self.n0
        return self
    def size(self, p, r, k, sym=True):
        for s in self.sides(p, sym): self.v += self.w(p, r, s)[:, None] * self._d(p, s) * (np.asarray(k, float) - 1)
        return self
    def width(self, prof):
        """Head width by height: prof = [(z, scale), ...]."""
        z, k = zip(*sorted(prof)); self.v[:, 0] += self.b[:, 0] * (np.interp(self.b[:, 2], z, k) - 1); return self
    def depth(self, prof, y0=0.06):
        z, k = zip(*sorted(prof)); self.v[:, 1] += (self.b[:, 1] - y0) * (np.interp(self.b[:, 2], z, k) - 1); return self
    def lump(self, amp, f=60, mask=None, oct=3):
        n = vnoise(self.b, f, self.seed + int(f), oct) * amp; self.v += (n * (1 if mask is None else mask))[:, None] * self.n0; return self
    def near(self, pts):
        if self.kd is None:
            self.kd = KDTree(len(self.b))
            for i, c in enumerate(self.b): self.kd.insert(c, i)
            self.kd.balance()
        return A([self.kd.find(Vector(p))[1] for p in pts])
    def line(self, pts, snap=True, wobble=0.0):
        """A path on the skin: control points are dropped to the nearest skin."""
        c = spline(pts); c = self.b[self.near(c)] if snap else c
        if snap and len(c) > 8:                           # nearest vertices zigzag: iron the path out
            e = np.vstack([np.repeat(c[:1], 4, 0), c, np.repeat(c[-1:], 4, 0)]); k = np.hanning(11)[1:-1]; k /= k.sum(); c = np.stack([np.convolve(e[:, i], k, 'valid') for i in range(3)], 1)
        if wobble: n = len(c); t = np.linspace(0, 1, n); c = c + np.stack([np.interp(t, np.linspace(0, 1, max(4, n // 11)), self.rng.normal(0, wobble, max(4, n // 11))) for _ in range(3)], 1)
        return c
    def dist(self, c, r):
        """Distance to the path and the nearest parameter 0..1, for skin within r."""
        lo, hi = c.min(0) - r, c.max(0) + r; i = np.flatnonzero(((self.b > lo) & (self.b < hi)).all(1)); d = np.full(len(i), 9.0); t = np.zeros(len(i)); n = len(c)
        for k in range(n): x = np.linalg.norm(self.b[i] - c[k], axis=1); g = x < d; d[g] = x[g]; t[g] = k / (n - 1)
        j = d < r; return i[j], d[j], t[j]
    def crease(self, pts, width=0.0011, depth=0.0008, ridge=0.5, sym=False, taper=(0.25, 0.35), wobble=0.0004, soft=3.0, paint=1.0):
        """A wrinkle: a narrow valley with soft flesh standing up on both sides, fading at the ends."""
        for s in ((1, -1) if sym else (1,)):
            p = np.asarray(pts, float) * A([s, 1, 1]); c = self.line(p, wobble=wobble); i, d, t = self.dist(c, width * 5 * max(1, soft / 3)); env = ss(t, 0, max(taper[0], 1e-3)) * ss(1 - t, 0, max(taper[1], 1e-3)) * (0.75 + 0.25 * np.sin(t * 17 + self.rng.uniform(0, 6)))
            valley = np.exp(-(d / width) ** 2) ; bank = np.exp(-((d - width * 2.1) / (width * soft * 0.55)) ** 2); self.v[i] += ((-valley * depth + bank * depth * ridge) * env)[:, None] * self.n0[i]; self.cr[i] = np.maximum(self.cr[i], valley * env * paint * min(1, depth / 0.0007))
        return self
    # --- eyes and pose
    def lids(self, upper=0.0, lower=0.0, sym=True, k=(1, 1)):
        """Close the eyes by rotating the lids about the eyeball (degrees; positive upper = heavier lid, positive lower = squint)."""
        for s in ((1, -1) if sym is True else (sym,)):
            f = k[0] if s == 1 else k[1]; c = EYE * A([s, 1, 1]); cc = c + self.eye_off[s]; d = self.b - c; r = np.linalg.norm(d, axis=1); el = np.arctan2(d[:, 2], -d[:, 1]); near = np.where(r < 0.0215, ss(0.0215 - r, 0, 0.0065), 0) * (self.b[:, 1] < 0.004)
            up, lo = near * ss(el, -0.02, 0.06) * ss(1.35 - el, 0, 0.75), near * ss(-el, 0.02, 0.10) * ss(1.45 + el, 0, 0.8)
            side = 1 - 0.35 * ss(np.abs(d[:, 0]), 0.009, 0.017); ang = np.radians((up * upper - lo * lower) * f) * side; x = self.v - cc; ca, sa = np.cos(ang), np.sin(ang); y, z = x[:, 1] * ca - x[:, 2] * sa, x[:, 2] * ca + x[:, 1] * sa
            self.v[:, 1], self.v[:, 2] = cc[1] + y, cc[2] + z
        return self
    def eyes(self, dx=0.0, dy=0.0, dz=0.0, k=(1, 1)):
        """Move each eye with its lids and socket as one block. dx > 0 = wider apart."""
        for s in (1, -1): d = np.array([s * dx, dy, dz]) * (k[0] if s == 1 else k[1]); r = np.linalg.norm(self._d(EYE, s) / A([1, 1.4, 1]), axis=1); self.v += (1 - ss(r, 0.0175, 0.034))[:, None] * d; self.eye_off[s] = self.eye_off[s] + d
        return self
    def clear_eyes(self, gap=0.00025):
        """No lid may cut into the eyeball."""
        for s in (1, -1):
            c = EYE * A([s, 1, 1]) + self.eye_off[s]; d = self.v - c; r = np.linalg.norm(d, axis=1); lim = R_EYE * self.eye_r + gap; i = (r < lim) & (np.linalg.norm(self.b - EYE * A([s, 1, 1]), axis=1) < 0.018) & (self.b[:, 1] < -0.001) & (r > lim * 0.75); self.v[i] = c + d[i] / r[i][:, None] * lim
        return self
    def pose(self, yaw=0, pitch=0, roll=0, pivot=(0, 0.075, -0.095), lo=-0.175, hi=-0.075):
        """Turn the head on the neck. Positive yaw = towards the person's left, positive pitch = chin up, positive roll = towards the left shoulder."""
        self._pose = (yaw, pitch, roll, A(pivot, float), lo, hi); self.v = self.bend(self.v, self.b); R = A(Matrix.Rotation(math.radians(yaw), 3, 'Z') @ Matrix.Rotation(math.radians(-pitch), 3, 'X') @ Matrix.Rotation(math.radians(roll), 3, 'Y')); self.pose_m = (R, A(pivot, float)); return self
    def bend(self, v, b=None):
        if not hasattr(self, '_pose'): return v
        yaw, pitch, roll, pv, lo, hi = self._pose; b = v if b is None else b; w = ss(b[:, 2] - 0.25 * (b[:, 1] - 0.06), lo, hi)[:, None]; out = np.empty_like(v); d = v - pv
        # axis-angle blending keeps the neck from pinching
        R = Matrix.Rotation(math.radians(yaw), 3, 'Z') @ Matrix.Rotation(math.radians(-pitch), 3, 'X') @ Matrix.Rotation(math.radians(roll), 3, 'Y'); ax, an = R.to_quaternion().to_axis_angle(); ax = A(ax); a = w * an
        out = d * np.cos(a) + np.cross(np.broadcast_to(ax, d.shape), d) * np.sin(a) + ax * (d @ ax)[:, None] * (1 - np.cos(a)); return out + pv
    def at(self, p):
        """Where a head-space point ends up after posing."""
        p = np.atleast_2d(np.asarray(p, float)); return p if self.pose_m is None else (p - self.pose_m[1]) @ self.pose_m[0].T + self.pose_m[1]
    # --- masks
    def paint(self, name, val): self.mask[name] = np.maximum(self.mask.get(name, 0), val); return self
    def poly(self, pts, soft=0.001, front=True):
        """Soft mask inside an outline drawn in the front view (x, z); mirrored outlines are given whole."""
        c = spline(np.vstack([pts, pts[:1]]), 0.0008); x, z = self.b[:, 0], self.b[:, 2]; lo, hi = c.min(0) - 0.01, c.max(0) + 0.01; i = np.flatnonzero((x > lo[0]) & (x < hi[0]) & (z > lo[1]) & (z < hi[1]) & (self.b[:, 1] < 0.03)); p = np.stack([x[i], z[i]], 1); d = np.full(len(i), 9.0)
        for q in c: d = np.minimum(d, np.hypot(p[:, 0] - q[0], p[:, 1] - q[1]))
        ins = np.zeros(len(i), bool); a, b = c, np.roll(c, -1, 0)
        for (x1, y1), (x2, y2) in zip(a, b):
            if y1 != y2: ins ^= ((y1 > p[:, 1]) != (y2 > p[:, 1])) & (p[:, 0] < (x2 - x1) * (p[:, 1] - y1) / (y2 - y1) + x1)
        out = np.zeros(len(x)); out[i] = ss(np.where(ins, d, -d), -soft, soft); return out
    def lap(self, x, it=1):
        """Average of the neighbours, repeated."""
        a, b = self.e[:, 0], self.e[:, 1]; deg = np.bincount(a, minlength=len(x)) + np.bincount(b, minlength=len(x)); one = x.ndim == 1; x = x[:, None] if one else x
        for _ in range(it): x = np.stack([(np.bincount(a, x[b, k], len(x)) + np.bincount(b, x[a, k], len(x))) / np.maximum(deg, 1) for k in range(x.shape[1])], 1)
        return x[:, 0] if one else x
    def cavity(self, it=12):
        n = normals(self.v, self.q); return ((self.lap(self.v, it) - self.v) * n).sum(1)                       # positive in hollows
    def build(self, name, coll=None):
        self.clear_eyes_done = True; o = make(name, self.v, self.q, coll=coll); self.n = normals(self.v, self.q); self.mask['cav'] = np.clip(self.cavity(10) / 0.0009, -1, 1) * 0.5 + 0.5; self.mask['crease'] = self.cr
        for k, x in self.mask.items(): a = o.data.attributes.new(k, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(x, np.float32))
        a = o.data.attributes.new('base', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', self.b.astype(np.float32).ravel()); self.ob = o; tri = np.vstack([self.q[:, [0, 1, 2]], self.q[:, [0, 2, 3]]]); self.bvh = BVHTree.FromPolygons(self.v.tolist(), self.q.tolist()); return o

def mesh_bvh(o):
    d = bpy.context.evaluated_depsgraph_get(); return BVHTree.FromObject(o, d)
