"""Clay for the Ebbfall portraits: a small CSG modelling kit plus one anatomical head.

Units are centimetres. Head space: origin between the eyes' level at the centre of the skull,
+x to the viewer's right, +y up, +z towards the viewer. Eye line is y=0, chin about y=-11, crown about y=+11.5.
"""
import math, os, struct, subprocess, hashlib
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WORK = os.path.join(ROOT, ".work", "portraits")

ADD, SUB, INT, PAINT, PUSH, POP_ADD, POP_SUB, POP_INT, DISP = range(9)
ELL, POLY, BOX, TORUS, CONE, PLANE = range(6)
FBM, STRAND, POLAR, WEAVE = range(4)

# materials (shared by every portrait; printkit maps them to inks)
MATS = dict(skin=1, eye=2, iris=3, pupil=4, glint=5, lash=6, lip=7, brow=8, hair=9, hair2=10, mouth=11, teeth=12,
            cloth=20, cloth2=21, cloth3=22, trim=23, metal=24, glass=25, strap=26, cap=27, peak=28, badge=29, prop=30, prop2=31, paper=32, knit=33, scar=34, glove=35, stubble=36, button=37, lens=38, line=39)


def T(x=0, y=0, z=0):
    m = np.eye(4); m[:3, 3] = (x, y, z); return m


def Rx(a): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return np.array([[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1.0]])
def Ry(a): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1.0]])
def Rz(a): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.0]])


def catmull(pts, n=6):
    """Smooth a hand-placed polyline (x, y, z, radius)."""
    p = [np.array(q, float) for q in pts]
    if len(p) < 3: return [tuple(q) for q in p]
    p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
        for j in range(n):
            t = j / n
            out.append(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    out.append(p[-2])
    return [(q[0], q[1], q[2], max(q[3], 0.01)) for q in out]


class Scene:
    def __init__(self):
        self.recs, self.pts, self.stack, self.groups, self.mat = [], [], [np.eye(4)], [], 1

    # --- transforms
    def pose(self, m):
        s = self
        class P:
            def __enter__(_): s.stack.append(s.stack[-1] @ m)
            def __exit__(_, *a): s.stack.pop()
        return P()

    def group(self, op=POP_ADD, k=0.0, mat=0, pad=1.0):
        s = self
        class G:
            def __enter__(_):
                s.groups.append((len(s.recs), [])); s.recs.append(None)
            def __exit__(_, *a):
                i, b = s.groups.pop()
                c, r = _enclose(b)
                s._raw(op, 0, k, mat, c, r + pad, np.eye(4), [0] * 12, bound=(op == POP_ADD))
                s.recs[i] = [PUSH, 0, 0, 0, *c, r + pad, *np.eye(4)[:3].flatten(), *([0] * 12), 0, 0, len(s.recs) - 1 - i, 0]
        return G()

    def _raw(self, op, typ, k, mat, c, r, M, params, ps=0, pc=0, bound=True):
        inv = np.linalg.inv(M)
        params = list(params) + [0] * (12 - len(params))
        self.recs.append([op, typ, k, mat, *c, r, *inv[:3].flatten(), *params, ps, pc, 0, 0])
        if bound and op in (ADD, POP_ADD) and self.groups: self.groups[-1][1].append((np.array(c), r))

    def prim(self, typ, M, params, c, r, op=ADD, k=0.0, mat=None, only=0):
        M = self.stack[-1] @ M
        m = self.mat if mat is None else (MATS[mat] if isinstance(mat, str) else mat)
        if op in (SUB, INT) and mat is None: m = 0
        cw = (M @ np.array([*c, 1.0]))[:3]
        params = list(params) + [0] * (12 - len(params))
        if only: params[11] = MATS[only] if isinstance(only, str) else only
        self._raw(op, typ, k, m, cw, r, M, params)

    # --- shapes
    def ell(self, x, y, z, rx, ry, rz, yaw=0, pitch=0, roll=0, **kw):
        self.prim(ELL, T(x, y, z) @ Ry(yaw) @ Rx(pitch) @ Rz(roll), (rx, ry, rz), (0, 0, 0), max(rx, ry, rz), **kw)

    def box(self, x, y, z, hx, hy, hz, rnd=0.2, yaw=0, pitch=0, roll=0, **kw):
        self.prim(BOX, T(x, y, z) @ Ry(yaw) @ Rx(pitch) @ Rz(roll), (hx, hy, hz, rnd), (0, 0, 0), math.sqrt(hx * hx + hy * hy + hz * hz), **kw)

    def torus(self, x, y, z, R, r, squash=1, yaw=0, pitch=0, roll=0, **kw):
        self.prim(TORUS, T(x, y, z) @ Ry(yaw) @ Rx(pitch) @ Rz(roll), (R, r, squash), (0, 0, 0), R + r, **kw)

    def cone(self, x, y, z, h, r1, r2, wall=0, rnd=0.1, squash=1, yaw=0, pitch=0, roll=0, **kw):
        R = max(r1, r2) / min(1, squash)
        self.prim(CONE, T(x, y, z) @ Ry(yaw) @ Rx(pitch) @ Rz(roll), (h, r1, r2, wall, rnd, squash), (0, 0, 0), math.hypot(h, R + wall), **kw)

    def half(self, x, y, z, yaw=0, pitch=0, roll=0, op=SUB, **kw):
        self.prim(PLANE, T(x, y, z) @ Ry(yaw) @ Rx(pitch) @ Rz(roll), (), (0, 0, 0), 1e6, op=op, **kw)

    def tube(self, pts, smooth=True, flat=1, op=ADD, k=0.0, mat=None, n=14, only=0):
        pts = [(*q[:3], q[3]) for q in pts]
        if smooth: pts = catmull(pts, n)
        P = np.array(pts); c = (P[:, :3].min(0) + P[:, :3].max(0)) / 2
        r = float((np.linalg.norm(P[:, :3] - c, axis=1) + P[:, 3]).max())
        M = self.stack[-1]; m = self.mat if mat is None else (MATS[mat] if isinstance(mat, str) else mat)
        if op in (SUB, INT) and mat is None: m = 0
        cw = (M @ np.array([*c, 1.0]))[:3]
        params = [flat] + [0] * 11
        if flat < 1: r /= flat
        if only: params[11] = MATS[only] if isinstance(only, str) else only
        self._raw(op, POLY, k, m, cw, r, M, params, len(self.pts), len(pts))
        self.pts += pts

    def ink(self, pts, mat="line", only=0, deep=0.025, n=8):
        """A drawn stroke: projected along local z onto whatever surface is there, so it follows the form."""
        self.tube([(q[0], q[1], 8.0, q[3]) for q in pts], op=PAINT, mat=mat, only=only, flat=deep, n=n)

    def disp(self, kind, amp, fx, fy, fz, seed=0, mat=0, reach=1.5, M=None, ball=None):
        M = self.stack[-1] @ (np.eye(4) if M is None else M)
        p = [amp, fx, fy, fz, seed, 0, 0, 0, 0, 0, 0, 0]
        if ball:
            c = (self.stack[-1] @ np.array([*ball[:3], 1.0]))[:3]; p[6:10] = [ball[3], *c]
        self.recs.append([DISP, kind, 0, MATS[mat] if isinstance(mat, str) else mat, 0, 0, 0, reach, *np.linalg.inv(M)[:3].flatten(), *p, 0, 0, 0, 0])

    # --- render
    def render(self, w, h, ppu, cam=(0, 0, 150), light=(-0.6, 0.6, 0.55), soft=14, tag="m"):
        exe = os.path.join(WORK, "maquette"); src = os.path.join(HERE, "maquette.c")
        if not os.path.exists(exe) or os.path.getmtime(exe) < os.path.getmtime(src):
            subprocess.check_call(["clang", "-O3", "-ffast-math", "-march=native", "-o", exe, src, "-lpthread", "-lm"])
        a = np.array(self.recs, np.float32); assert a.shape[1] == 36, a.shape
        p = np.array(self.pts, np.float32).reshape(-1, 4)
        head = np.array([w, h, ppu, cam[0], cam[1], cam[2], *light, soft, len(a), len(p), 0, 0, 0, 0], np.float32)
        blob = head.tobytes() + a.tobytes() + p.tobytes()
        key = hashlib.md5(blob + open(src, "rb").read()).hexdigest()[:10]
        fo = os.path.join(WORK, f"{tag}_{w}_{key}.bin")
        if not os.path.exists(fo):
            for old in os.listdir(WORK):
                if old.startswith(f"{tag}_{w}_") and old.endswith(".bin"): os.remove(os.path.join(WORK, old))
            fi = os.path.join(WORK, f"{tag}_{w}.scene"); open(fi, "wb").write(blob)
            subprocess.check_call([exe, fi, fo])
        o = np.fromfile(fo, np.float32).reshape(h, w, 9)
        return dict(mat=np.rint(o[..., 0]).astype(int), pos=o[..., 1:4], n=o[..., 4:7], sh=o[..., 7], ao=o[..., 8])


def _enclose(b):
    if not b: return (0, 0, 0), 1e6
    lo = np.min([c - r for c, r in b], 0); hi = np.max([c + r for c, r in b], 0)
    c = (lo + hi) / 2
    return tuple(c), max(float(np.linalg.norm(q - c)) + r for q, r in b)


# ------------------------------------------------------------------------------------------------ the head
FACE = dict(
    skull_w=1.0, skull_h=1.0, forehead=0.0, temple=1.0,
    jaw_w=0.9, jaw_y=0.0, jaw_r=1.0, chin_y=0.0, chin_z=0.0, chin_w=1.0, chin_r=1.0, cleft=0.0,
    cheek=1.0, cheek_y=0.0, flesh=1.0, hollow=0.0, jowl=0.0, under=0.0,
    brow=1.0, brow_y=0.0, brow_tilt=0.0, frown=0.0,
    eye_x=3.15, eye_y=0.0, eye_r=1.25, eye_z=0.0, open=1.0, lower=1.0, tilt=0.06, hood=0.0, bag=0.0, gaze=(0.0, 0.0), crow=0.0, lash=0.13, glint=(-0.22, 0.24, 0.17), socket=1.0, iris=0.60,
    nose_l=0.0, nose_w=1.0, nose_z=0.0, bump=0.0, tip=1.0, tip_y=0.0, bridge=1.0, crook=0.0, ala=1.0,
    mouth_y=0.0, mouth_w=1.0, upper=1.0, lower_lip=1.0, smile=0.0, smirk=0.0, muzzle=1.0, gap=0.0, teeth=0.0, purse=0.0, mouth_line=0.11,
    nasolabial=0.3, marion=0.0, furrow=0.0,
    ear=1.0, ear_out=0.0, neck=1.0, apple=0.6, tendon=1.0,
    brow_hair=0.42, brow_len=1.0, brow_arch=0.0, brow_in=0.0)


def head(s, **over):
    f = dict(FACE); f.update(over); g = type("F", (), f)
    sk = "skin"
    def both(fn):
        for sx in (-1, 1): fn(sx)
    # cranium and face block
    s.ell(0, 4.2 + (g.skull_h - 1) * 3, -1.2, 7.35 * g.skull_w, 7.5 * g.skull_h, 9.4, mat=sk)
    s.ell(0, 3.8, 2.2 + g.forehead, 6.2 * g.skull_w, 5.8, 6.4, k=1.5, mat=sk)
    s.ell(0, -2.5, 2.3, 5.5 * (0.5 + 0.5 * g.jaw_w), 6.4, 5.9, k=1.5, mat=sk)
    s.ell(0, -6.2, 1.2, 5.0 * g.jaw_w, 4.9, 6.0, k=1.5, mat=sk)
    both(lambda x: s.ell(x * 7.9 * g.skull_w, 2.0, 4.6, 1.4, 3.0, 2.8, op=SUB, k=2.4 * g.temple))
    # side of the face: masseter and parotid fill, so the cheekbone sits on something
    both(lambda x: s.ell(x * 4.9 * (0.3 + 0.7 * g.jaw_w), -3.6, 1.6, 1.75, 4.6, 4.0, k=2.2, mat=sk))
    both(lambda x: s.ell(x * 5.6 * g.skull_w, 0.4, 2.6, 1.6, 3.4, 3.6, k=2.0, mat=sk))
    both(lambda x: s.ell(x * 5.7 * g.skull_w * (.5 + .5 * g.jaw_w), -2.8, 0.3, 1.5, 3.8, 3.0, k=2.0, mat=sk))
    # zygoma
    both(lambda x: s.tube([(x * 3.5, -2.7 + g.cheek_y, 6.7, 1.1 * g.cheek), (x * 5.2 * (0.6 + 0.4 * g.skull_w), -1.8 + g.cheek_y, 5.0, 1.3 * g.cheek), (x * 6.2 * g.skull_w, -0.9, 1.4, 0.8), (x * 5.8 * g.skull_w, -0.7, -.6, .7)], k=2.6, mat=sk))
    # maxilla
    s.ell(0, -5.9 + g.mouth_y * 0.5, 5.3, 3.1, 3.1, 3.75 * g.muzzle, k=2.0, mat=sk)
    # jaw
    jy = g.jaw_y
    both(lambda x: s.tube([(x * 6.2 * g.jaw_w, -2.8, -0.9, 1.3 * g.jaw_r), (x * 5.75 * g.jaw_w, -7.0 + jy, 0.5, 1.5 * g.jaw_r), (x * 3.2 * (0.4 + 0.6 * g.jaw_w) * g.chin_w, -10.0 + g.chin_y, 5.0 + g.chin_z, 1.5), (0, -10.5 + g.chin_y, 6.9 + g.chin_z, 1.6)], k=1.8, mat=sk))
    s.ell(0, -9.9 + g.chin_y, 7.35 + g.chin_z, 1.9 * g.chin_w, 1.55 * g.chin_r, 1.5 * g.chin_r, k=1.4, mat=sk)
    if g.cleft: s.tube([(0, -9.0 + g.chin_y, 9.6 + g.chin_z, 0.12), (0, -10.6 + g.chin_y, 9.3 + g.chin_z, 0.2)], op=SUB, k=0.6 * g.cleft)
    # cheeks
    both(lambda x: s.ell(x * 3.8, -4.1, 5.9, 1.9 * g.flesh, 2.2 * g.flesh, 1.9 * g.flesh, k=1.8, mat=sk))
    if g.hollow: both(lambda x: s.ell(x * 7.2 * (.35 + .65 * g.jaw_w), -5.6, 5.2, 1.8, 2.4, 2.4, op=SUB, k=1.2 + 1.6 * g.hollow))
    if g.jowl: both(lambda x: s.ell(x * 4.0 * g.jaw_w, -8.9, 4.4, 1.8 * g.jowl, 1.9 * g.jowl, 2.0 * g.jowl, k=1.6, mat=sk))
    if g.under: s.ell(0, -11.2, 2.2, 3.8, 2.4 * g.under, 3.6, k=2.0, mat=sk)
    # brow ridge
    by = g.brow_y
    s.tube([(-5.9, 1.2 + by - g.brow_tilt, 4.6, 0.6), (-5.0, 2.1 + by - g.brow_tilt * .5, 6.3, 0.75 * (.5 + .5 * g.brow)), (-3.3, 2.6 + by, 7.75, 0.85 * g.brow), (-1.0, 2.0 + by - g.frown * 0.4, 8.35, 0.8 * g.brow), (0, 2.1 + by, 8.3, 0.75 * g.brow), (1.0, 2.0 + by - g.frown * 0.4, 8.35, 0.8 * g.brow), (3.3, 2.6 + by, 7.75, 0.85 * g.brow), (5.0, 2.1 + by - g.brow_tilt * .5, 6.3, 0.75 * (.5 + .5 * g.brow)), (5.9, 1.2 + by - g.brow_tilt, 4.6, 0.6)], k=2.0, mat=sk)
    # sockets
    ex, ey, er, ez = g.eye_x, g.eye_y, g.eye_r, 6.45 + g.eye_z
    both(lambda x: s.ell(x * ex, ey + 0.1, 9.25, 2.0, 1.35 * g.socket, 1.9, op=SUB, k=1.2))
    both(lambda x: s.ell(x * 1.65, ey + 0.55, 9.1 + (1 - g.socket) * .9, 0.75 * g.socket, 1.0 * g.socket, 1.1 * g.socket, op=SUB, k=0.9))
    # lids: a ball of skin, cut open, with the eye set inside
    both(lambda x: s.ell(x * ex, ey + 0.02, ez, er + 0.24, er + 0.24, er + 0.24, k=0.45, mat=sk))
    if g.hood: both(lambda x: s.tube([(x * 1.9, ey + 1.25, 7.6, 0.25), (x * ex, ey + 1.25, 7.95, 0.45), (x * 5.0, ey + 0.45, 6.5, 0.5)], k=1.1 * g.hood, mat=sk))
    if g.bag: both(lambda x: s.tube([(x * 1.9, ey - 0.95, 7.7, 0.12), (x * ex, ey - 1.55, 7.75, 0.34 * g.bag), (x * 4.5, ey - 1.15, 6.8, 0.15)], k=0.4, mat=sk))
    both(lambda x: s.tube([(x * 1.8, ey + 0.75, 8.2, 0.07), (x * ex, ey + 1.22 + 0.1 * g.open, 8.15, 0.10), (x * 4.5, ey + 0.75, 7.4, 0.07)], op=SUB, k=0.28))
    def slit(t, up):
        """Edge of the eye opening, t from inner (-1) to outer (+1) corner."""
        a = max(0.0, 1 - abs(t) ** 2.2)
        pk = 1 - 0.18 * (t + 0.25) if up else 1 + 0.12 * t
        y = (0.62 * g.open * a * pk) if up else (-0.48 * g.lower * a * pk)
        return y + g.tilt * t * 1.45
    def cut(x):
        with s.group(op=POP_SUB, k=0.05):
            n = 9
            ts = [-1 + 2 * i / (n - 1) for i in range(n)]
            pts = []
            for t in ts:
                u, l = slit(t, 1), slit(t, 0); r = max((u - l) / 2, 0.04)
                pts.append((x * (ex + t * 1.5), ey + (u + l) / 2, t, r))
            for zz in (7.2, 7.7, 8.2, 8.7):
                s.tube([(p[0], p[1], zz, p[3]) for p in pts], n=3)
    both(cut)
    both(lambda x: s.ell(x * ex, ey, ez, er, er, er, mat="eye"))
    gx, gy = g.gaze
    def eye(x):
        d = np.array([gx, gy, 1.0]); d /= np.linalg.norm(d); c = np.array([x * ex, ey, ez]); q = c + d * er
        s.ell(*q, g.iris, g.iris, g.iris, op=PAINT, mat="iris", only="eye"); s.ell(*q, g.iris * 0.5, g.iris * 0.5, g.iris * 0.5, op=PAINT, mat="pupil", only="iris")
        for m in ("iris", "pupil"): s.ell(q[0] + g.glint[0], q[1] + g.glint[1], q[2], g.glint[2], g.glint[2], 1.0, op=PAINT, mat="glint", only=m)
    both(eye)
    # lash lines follow the cut
    def lash(x):
        pts = []
        for i in range(9):
            t = -1 + 2 * i / 8; px = t * 1.5; y = slit(t, 1) + 0.03; R = er + 0.2
            pts.append((x * (ex + px), ey + y, ez + math.sqrt(max(R * R - px * px - y * y, 0.05)), g.lash * (0.55 + 0.5 * (t + 1) / 2)))
        s.tube(pts, n=3, mat="lash")
    if g.lash: both(lash)
    # nose
    nl, nz, w = g.nose_l, g.nose_z, g.nose_w; ty = -3.25 - nl + g.tip_y
    cr = g.crook
    s.tube([(0, 2.0 + by * 0.5, 8.35, 0.7 * g.bridge), (cr * 0.6, -0.2, 9.1 + nz * 0.5 + g.bump * 0.8, 0.62 * g.bridge), (cr, -1.6 - nl * 0.5, 10.0 + nz * 0.8 + g.bump * 0.6, 0.72 * g.bridge), (cr * 0.4, ty + 0.2, 11.0 + nz, 0.86 * g.tip)], k=0.8, mat=sk)
    s.ell(cr * 0.4, -1.9 - nl * 0.5, 8.5, 1.45 * w, 2.7, 1.9 + nz * 0.4, k=1.0, mat=sk)
    s.ell(0, ty, 11.1 + nz, 1.0 * g.tip, 0.9 * g.tip, 0.95 * g.tip, k=0.5, mat=sk)
    both(lambda x: s.ell(x * 1.22 * w, -3.65 - nl, 9.5 + nz * 0.5, 0.66 * g.ala, 0.72 * g.ala, 1.25, yaw=x * -14, k=0.75, mat=sk))
    s.tube([(0, ty - 0.75, 10.75 + nz, 0.36), (0, -4.35 - nl, 9.2, 0.45)], k=0.3, mat=sk)
    both(lambda x: s.ell(x * 0.72 * w, -4.42 - nl, 10.05 + nz * 0.7, 0.36 * w, 0.42, 0.75, yaw=x * -18, op=SUB, k=0.15))
    both(lambda x: s.tube([(x * 1.75 * w, -2.75 - nl, 9.35, 0.06), (x * 2.12 * w, -3.6 - nl, 9.0, 0.1), (x * 1.95 * w, -4.45 - nl, 8.9, 0.08)], op=SUB, k=0.45))
    # mouth
    my, mw, sm = g.mouth_y - 6.5, g.mouth_w, g.smile
    L = lambda t: g.smirk * t * 0.5 + sm * 0.75 * abs(t) ** 1.8       # corners lift
    zc = 9.35 + (g.muzzle - 1) * 3.5 - abs(sm) * 0.25; pu = g.purse
    Z = lambda t: zc - 1.55 * abs(t) ** 2 * (1 - 0.15 * sm) + pu * 0.4 * (1 - abs(t))
    X = lambda t: t * 2.6 * mw * (1 + 0.18 * sm) * (1 - 0.2 * pu)
    if g.gap:
        s.tube([(X(t), my - 0.1 + L(t) - g.gap * 0.45 * (1 - t * t), Z(t) + 0.2, max(0.05, g.gap * 0.62 * (1 - abs(t) ** 2.2))) for t in (-1, -.75, -.5, -.25, 0, .25, .5, .75, 1)], op=SUB, k=0.1, mat="mouth", n=3)
        if g.teeth: s.tube([(X(t) * 0.86, my + 0.12 + L(t) * 0.8 - g.gap * 0.18, Z(t * 0.9) - 0.42, 0.36 * g.teeth) for t in (-.9, -.6, -.3, 0, .3, .6, .9)], mat="teeth", n=3)
    lo = -g.gap * 0.95
    s.tube([(X(-.97), my + L(-1), Z(-1) + .1, .1), (X(-.5), my + 0.28 + L(-.5), Z(-.5) + .02, .36 * g.upper), (X(-.17), my + .42, Z(.17) + .06, .42 * g.upper), (0, my + .34, Z(0) + .06, .38 * g.upper), (X(.17), my + .42, Z(.17) + .06, .42 * g.upper), (X(.5), my + .28 + L(.5), Z(.5) + .02, .36 * g.upper), (X(.97), my + L(1), Z(1) + .1, .1)], k=0.28, mat="lip")
    s.tube([(X(-.93), my - .05 + L(-.95), Z(.93) + .05, .1), (X(-.45), my - .48 * g.lower_lip + L(-.45) + lo * .8, Z(.45) - .05, .46 * g.lower_lip), (0, my - .58 * g.lower_lip + lo, Z(0) - .08, .56 * g.lower_lip), (X(.45), my - .48 * g.lower_lip + L(.45) + lo * .8, Z(.45) - .05, .46 * g.lower_lip), (X(.93), my - .05 + L(.95), Z(.93) + .05, .1)], k=0.28, mat="lip")
    if not g.gap: s.ink([(X(t), my + L(t) - 0.04 + 0.07 * math.cos(t * 9), Z(t), g.mouth_line * (1.15 - 0.75 * abs(t) ** 3)) for t in (-1.03, -.85, -.6, -.3, 0, .3, .6, .85, 1.03)], mat="mouth", n=4)
    both(lambda x: s.ell(X(x * 1.08), my + L(x) - 0.05, Z(1) + 0.15, 0.4, 0.4, 0.45, op=SUB, k=0.6))
    s.tube([(-1.7, my - 1.65 + lo, 8.4, 0.3), (0, my - 1.8 + lo, 9.25 + (g.muzzle - 1) * 2, 0.35), (1.7, my - 1.65 + lo, 8.4, 0.3)], op=SUB, k=0.9)
    s.tube([(0, -4.9 - nl, 9.65 + (g.muzzle - 1) * 3, 0.12), (0, my + 0.95, 9.75 + (g.muzzle - 1) * 3, 0.16)], op=SUB, k=0.35)
    # age and expression
    nb = g.nasolabial + max(sm, 0) * 0.35
    if nb > 0: both(lambda x: s.tube([(x * 2.0 * w, -3.0 - nl, 9.15, 0.03), (x * (2.7 + sm * .3), -3.9, 8.85, 0.06), (x * (3.35 + sm * .5), -5.2, 8.2, 0.07), (x * (3.6 + sm * .6), my - 0.1, 7.55, 0.02)], op=SUB, k=1.5 * nb))
    if sm > .2: both(lambda x: s.ell(x * 4.0, -3.3, 6.6, 1.4 * sm ** .5, 1.3 * sm ** .5, 1.2 * sm ** .5, k=1.4, mat=sk))
    if g.marion: both(lambda x: s.tube([(x * 2.8 * mw, my - 0.4, 7.9, 0.06), (x * 3.0 * mw, my - 2.6, 7.3, 0.08)], op=SUB, k=0.9 * g.marion))
    if g.frown: both(lambda x: s.tube([(x * 0.55, 1.6 + by, 9.6, 0.05), (x * 0.75, 2.9 + by, 9.5, 0.05)], op=SUB, k=0.8 * g.frown))
    if g.frown > 0.5: both(lambda x: s.ink([(x * 0.62, 1.5 + by, 9, 0.02), (x * 0.5, 2.2 + by, 9, 0.07 * g.frown), (x * 0.72, 3.2 + by, 9, 0.01)]))
    if g.furrow:
        for i, (yy, a, b, th) in enumerate(((4.1, -3.2, 2.6, .06), (5.1, -2.6, 3.4, .075), (6.1, -1.6, 2.2, .05))):
            s.ink([(a, yy - .25, 8, .01), (a * .5, yy + .1, 8, th * g.furrow), ((a + b) / 2, yy - .05, 8, th * g.furrow * .8), (b * .55, yy + .1, 8, th * g.furrow), (b, yy - .2, 8, .01)])
    if g.crow: both(lambda x: [s.ink([(x * 4.75, ey + 0.1 + a * .2, 6, 0.065 * g.crow), (x * 5.4, ey + 0.25 + a * .62, 6, 0.05 * g.crow), (x * 6.0, ey + 0.25 + a * 1.2, 6, 0.01)]) for a in (-1.1, -.15, .8)])
    if g.bag > 0.5: both(lambda x: s.ink([(x * 1.75, ey - 0.75, 7, 0.02), (x * 2.6, ey - 1.45, 7, 0.055 * g.bag), (x * 3.9, ey - 1.55, 7, 0.01)]))
    # brows (hair)
    if g.brow_hair:
        rng = np.random.default_rng(int(g.brow_hair * 1000) + 7); bh = g.brow_hair
        def brows(x):
            P = catmull([(1.15 - g.brow_in, 1.55 + by - g.frown * .55, 0, bh * .85), (2.5, 2.3 + by + g.brow_arch * .6, 0, bh), (4.0 * (.7 + .3 * g.brow_len), 2.45 + by + g.brow_arch * .5 - g.brow_tilt * .4, 0, bh * .8), (5.6 * (.6 + .4 * g.brow_len), 1.35 + by - g.brow_tilt, 0, bh * .22)], 8)
            s.ink([(x * q[0], q[1], 8, q[3] * .72) for q in P], mat="brow", n=2)
            for i in range(len(P) - 2):                                   # stray hairs break the edge, leaning outward
                q, q2 = P[i], P[i + 2]; dx, dy = q2[0] - q[0], q2[1] - q[1]; l = math.hypot(dx, dy) + 1e-6; dx, dy = dx / l, dy / l
                for side in (1, -1):
                    if rng.random() < .35: continue
                    a = rng.uniform(.25, .8) * side; L = rng.uniform(.35, .85) * (.22 + bh); r0 = rng.uniform(.05, .10)
                    ox, oy = q[0] - dy * q[3] * .55 * side, q[1] + dx * q[3] * .55 * side
                    s.ink([(x * ox, oy, 8, r0), (x * (ox + (dx - dy * a * .6) * L), oy + (dy + dx * a * .6) * L, 8, .015)], mat="brow", n=1)
        both(brows)
    # ears
    if g.ear:
        e = g.ear
        def ear(x):
            with s.pose(T(x * (7.0 * g.skull_w + .55 + g.ear_out * .5), -0.7, -1.9) @ Ry(x * (68 - g.ear_out * 22)) @ Rx(-4) @ Rz(x * 10)):
                with s.group(k=0.35):
                    s.ell(x * .35, .2, -.35, 1.75 * e, 2.9 * e, 0.42, mat=sk)
                    s.ell(x * -0.1, -.35, 0.15, 0.95 * e, 1.5 * e, 0.75, op=SUB, k=0.25)
                    s.tube([(x * -.75 * e, .1 * e, .05, .2), (x * -1.05 * e, 1.0 * e, .35, .30), (x * -.45 * e, 2.4 * e, .5, .36), (x * .75 * e, 2.95 * e, .5, .42), (x * 1.8 * e, 2.0 * e, .45, .42), (x * 1.95 * e, .4 * e, .35, .36), (x * 1.25 * e, -1.4 * e, .2, .30), (x * .35 * e, -2.5 * e, .1, .48), (x * -.35 * e, -2.75 * e, -.05, .5)], k=0.2, mat=sk)
                    s.tube([(x * .25 * e, 1.9 * e, .0, .22), (x * .95 * e, .75 * e, .15, .30), (x * .75 * e, -.7 * e, .15, .28), (x * .1 * e, -1.75 * e, .1, .26), (x * -.45 * e, -1.5 * e, .15, .24)], k=0.22, mat=sk)
                    s.ell(x * -1.0 * e, -.65 * e, .25, .42, .62, .38, k=0.3, mat=sk)
        both(ear)


def neck(s, base=(0, -20, -3.5), **over):
    """Neck from the skull (call inside the head pose for the top, so it is given in head space)."""
    f = dict(FACE); f.update(over); n = f["neck"]
    s.tube([(0, -4, -2.6, 4.9 * n), (0, -12, -2.8, 4.9 * n), (base[0], base[1], base[2], 5.6 * n), (base[0], base[1] - 8, base[2] - 1, 7 * n)], k=1.6, mat="skin")
    for x in (-1, 1): s.tube([(x * 5.6, -4.5, -2.4, 0.9), (x * 4.1 * n, -11, 0.2, 1.1 * f["tendon"]), (x * 1.4, base[1] + 1.5, base[2] + 5.4 * n, 0.8)], k=2.4, mat="skin")
    if f["apple"]: s.ell(0, -14.0, 2.1 + (n - 1) * 4, .9, 1.5, 1.1 * f["apple"], k=1.2, mat="skin")
