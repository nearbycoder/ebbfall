"""Who they are: clothes, hair, set and light for every portrait. One function per character, each returns the finish settings."""
import bpy, math, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import portraits_stage as S, portraits_mat as M, portraits_hair as H, portraits_people as P, portraits_cloth as K
from portraits_face import ss, vnoise, spline, make, source, normals, EYE, A
from portraits_hair import _n, curves

MASKS = ('red', 'dark', 'lips', 'stub', 'grime', 'oil', 'frk', 'scar', 'age'); rad = math.radians

def person(cid, skin, eye='#4A3520', gaze=(0, 0), yaw=0, pitch=0, roll=0, shell={}, iris={}, fuzz=26000, fuzz_col=(.08, .3), lash=None, brow=None, hair=None, before=None):
    """Head with eyes, brows, lashes and peach fuzz. f.v0 / f.bvh0 are the unposed head: hats and hair are fitted there and carried along by f.at."""
    f = P.get(cid); f.v0 = f.v.copy(); f.bvh0 = BVHTree.FromPolygons(f.v0.tolist(), f.q.tolist())
    if before: before(f)
    f.pose(yaw, pitch, roll); o = f.build(cid); [o.data.attributes.new(k, 'FLOAT', 'POINT') for k in MASKS if k not in f.mask]; o.data.materials.append(M.skin('skin', **skin)); R = Matrix(f.pose_m[0].tolist())
    sm, im = M.eye_shell('shell', **shell), M.iris('iris', eye, **iris)
    for s in (1, -1):
        for n, mt in (('eye_shell', sm), ('eye_iris', im)):
            v, _, q, ls = source(n); e = np.split(q, np.cumsum(ls)[:-1]); e = make(n, v, [x.tolist() for x in e]); e.data.materials.append(mt); m = e.modifiers.new('s', 'SUBSURF'); m.levels = m.render_levels = 1; e.matrix_world = Matrix.Translation(Vector(f.at(EYE * [s, 1, 1] + f.eye_off[s])[0])) @ (R @ Matrix.Rotation(rad(gaze[0]), 3, 'Z') @ Matrix.Rotation(rad(gaze[1]), 3, 'X')).to_4x4()
    hm = hair or M.hair('hair', .8, .3)
    if brow: H.brows(f, hm, **brow)
    if lash is not False: H.lashes(f, hm, **(lash or {}))
    if fuzz: H.vellus(f, M.hair('vellus', fuzz_col[0], fuzz_col[1], .5), fuzz)
    f.hair = hm; return f

def rigid(f, o):
    """Carry an object built in unposed head space along with the posed head."""
    R, pv = f.pose_m; o.matrix_world = Matrix.Translation(Vector(pv)) @ Matrix(R.tolist()).to_4x4() @ Matrix.Translation(-Vector(pv)) @ o.matrix_world; return o

def fill(w=3.0, colour='#C9CDD0'):
    """Bounce from the room behind the camera: keeps the shadows readable at radio size."""
    return S.area((.25, -1.7, .15), (0, 0, -.1), 1.2, w, colour)

def eyelight(loc, size=.10, k=6.0, colour='#FFE9CF'):
    """A window that only the eyes and wet skin can see."""
    c = S.card(size, size * 1.3, loc, M.plain('eyelight', colour, emit=k), look=(0, 0, 0)); c.visible_camera = c.visible_diffuse = c.visible_shadow = c.visible_transmission = False; return c

NECK = (0, .078, -.155); TILT = (0, -.38, 1)
def collar_ring(bv, gap=.006, centre=NECK, tilt=TILT, n=110, open_=5, far=.13): return K.ring(bv, centre, tilt, n, gap, far, open_, 360 - 2 * open_, smoothing=8)

def collar(name, bv, mat, stand=.045, fall=.075, point=.03, flare=.25, spread=.022, gap=.006, open_=8, roll=.008, rise_back=.01, noise=.003, seed=1, thick=.0025, V=22, centre=NECK, tilt=TILT, up=False, skirt=.016, front_open=0.0, fold=1.0, far=.13, onto=None, lie=.007, pull=.8):
    """Coat collar. Stands off the neck, rolls over and falls on the shoulders; up=True keeps it standing. point: longer towards the front tips. Returns (object, (U,V,3) points)."""
    R, D, z = collar_ring(bv, gap, centre, tilt, open_=open_, far=far); n = len(R); u = np.linspace(0, 1, n); tip = np.abs(u - .5) * 2; f = tip ** 5; st = stand + rise_back * (1 - tip ** 2) * 1.0; fl = fall + point * f; out = []
    for j in range(V):
        t = j / (V - 1)
        if up: h = (st + fl) * t - skirt * (1 - t) ** 2; r = flare * np.maximum(h, 0) + .010 * np.sin(t * 3.1) * fold + spread * t ** 3 + .004 * (1 - t) ** 3 + (.0045 * (1 - u) if open_ < 2 else 0); p = R + z * h[:, None] + D * r[:, None]
        else:
            a = st / (st + fl); k = np.clip(t / a, 0, 1); m = np.clip((t - a) / (1 - a), 0, 1); h = st * k - fl * m * (1 - .10 * m) + roll * np.sin(np.pi * np.clip((t - a * .75) / (.5 * a + .12), 0, 1)); r = flare * st * k + spread * (1 - (1 - np.minimum(m * 3, 1)) ** 2) + fl * m * .62 + roll * .5 * (m > 0); p = R + z * h[:, None] + D * r[:, None]
        out.append(p)
    Pts = np.stack(out, 1); t = np.linspace(0, 1, V)[None, :]; Pts[:, :, 0] += np.sign(R[:, :1]) * front_open * (f[:, None]) * t
    if onto is not None and not up:                       # let the fall lie on the garment below it
        a = stand / (stand + fall)
        for i in range(n):
            for j in range(V):
                k = float(ss(t[0, j], a + .12, 1.0)) * pull
                if k > 0: h = onto.find_nearest(Vector(Pts[i, j])); q = np.array(h[0]) + np.array(h[1]) * (lie if np.dot(np.array(h[1]), D[i]) > 0 else -lie); Pts[i, j] += (q - Pts[i, j]) * k * [.35, 1, .35]
        for _ in range(3): Pts[1:-1, 1:-1] = (Pts[:-2, 1:-1] + Pts[2:, 1:-1] + Pts[1:-1, :-2] + Pts[1:-1, 2:] + 2 * Pts[1:-1, 1:-1]) / 6
    flat = Pts.reshape(-1, 3); w = (vnoise(flat, 26, seed, 3) + .5 * vnoise(flat, 70, seed + 3, 3)) * noise; Pts = Pts + (D[:, None] * .8 + z * .4) * w.reshape(n, V, 1) * np.minimum(1, t * 3)[..., None]; o = K.grid(name, Pts, mat, thick=thick, cav_it=4, cav_scale=.0012); return o, Pts

def necksel(b, lo=-.50, line=-.150, slope=.35, sleeve=.34):
    return (b[:, 2] < line + slope * (b[:, 1] - .07)) & (b[:, 2] > lo) & (np.abs(b[:, 0]) < sleeve)

def button(at, r, mat, axis=(0, -1, 0), holes=4):
    K.lathe('button', [(0, .0016), (r * .55, .0016), (r * .72, .0028), (r * .95, .0024), (r, .0008), (r * .9, 0)], mat, 28, at, axis); dark = bpy.data.materials.get('hole') or M.plain('hole', '#080706'); q = Vector((0, 0, 1)).rotation_difference(Vector(axis).normalized())
    for k in range(holes): a = math.pi / 4 + k * math.pi * 2 / holes; p = Vector(at) + q @ Vector((math.cos(a) * r * .28, math.sin(a) * r * .28, .0014)); K.lathe('hole', [(0, .0006), (r * .11, .0006), (r * .12, 0)], dark, 10, p, axis, 0)

def hit(bv, x, z, y=-.5):
    """Front surface at (x, z)."""
    h = bv.ray_cast(Vector((x, y, z)), Vector((0, 1, 0))); return (np.array(h[0]), np.array(h[1])) if h[0] is not None else (None, None)

def mesh_of(o): d = bpy.context.evaluated_depsgraph_get(); d.update(); return BVHTree.FromObject(o, d)

# ---------------------------------------------------------------- caps and hair pieces that need the head
def cap_grid(f, rim, U=160, V=40, gap=.0025, slack=0.0, back=0.0, centre=(0, .082, .02), top=84, squash=1.0):
    """Skull-following surface from a rim (function: azimuth deg -> height z) to the crown, in unposed head space."""
    c = np.array(centre); G = np.empty((U, V, 3)); th = np.linspace(0, 2 * np.pi, U, endpoint=False)
    for i, t in enumerate(th):
        d0 = np.array([math.sin(t), -math.cos(t), 0]); z0 = rim(math.degrees(t) if t <= math.pi else 360 - math.degrees(t)); r0 = .09
        for j in range(V):
            k = j / (V - 1); e0 = math.atan2(z0 - c[2], r0); e = e0 + (rad(top) - e0) * k; d = d0 * math.cos(e) + np.array([0, 0, math.sin(e)]); h = f.bvh0.ray_cast(Vector(c + d * .3), Vector(-d), .3); r = (np.array(h[0]) - c) @ d if h[0] is not None else .09
            if j == 0 and abs(r * math.cos(e) - r0) > .002: r0 = r * math.cos(e); e = math.atan2(z0 - c[2], r0); d = d0 * math.cos(e) + np.array([0, 0, math.sin(e)])
            G[i, j] = c + d * (r + gap) + np.array([0, back * k ** 2, slack * math.sin(k * math.pi / 2) ** 2 * squash])
    for _ in range(3): G = (np.roll(G, 1, 0) + 2 * G + np.roll(G, -1, 0)) / 4; G[:, 1:-1] = (G[:, :-2] + 2 * G[:, 1:-1] + G[:, 2:]) / 4
    return G


def neckpin(line, slope, w=.022):
    """Hold a garment along its neck seam."""
    return lambda b: 1 - ss((line + slope * (b[:, 1] - .07)) - b[:, 2], .004, w)

def goggles(f, at=(0, -.012, .056), gap=.066, r=.0275, brass=None, rubber=None, lens=None, strap=None, tilt=.42, toe=.22, strap_up=(0, .30, 1), strap_c=(0, .082, .040), hair=.008):
    """Two dented cups on a leather strap, pushed up on the forehead."""
    for s in (1, -1):
        ax = _n(np.array([s * toe, -1, tilt])); c = np.array(at) + [s * gap / 2, 0, 0]; h = f.bvh0.ray_cast(Vector(c + ax * .1), Vector(-ax), .2); c = np.array(h[0]) if h[0] is not None else c
        rigid(f, K.lathe('cup', [(r * 1.02, -.012), (r * 1.12, .000), (r * 1.10, .006), (r * .99, .012), (r * .97, .019), (r * .90, .020), (r * .88, .010), (r * .90, -.008)], rubber, 56, c, ax)); rigid(f, K.lathe('bezel', [(r * .98, .016), (r * 1.06, .0165), (r * 1.07, .0235), (r * 1.02, .0255), (r * .90, .0250), (r * .885, .0225), (r * .89, .0175)], brass, 64, c, ax)); rigid(f, K.lathe('lens', [(.0001, .0262), (r * .45, .0254), (r * .90, .0228)], lens, 48, c, ax)); rigid(f, K.lathe('back', [(.0001, .004), (r * .95, .004)], M.plain('gogback', '#0C0B0A', .9) if 'gogback' not in bpy.data.materials else bpy.data.materials['gogback'], 32, c, ax, 0))
        e1 = _n(np.cross(ax, [0, 0, 1.0])); e2 = np.cross(ax, e1)
        for k in range(8): a = k * math.pi / 4 + .3; rigid(f, K.lathe('rivet', [(.0001, .0016), (.0010, .0012), (.0015, 0)], brass, 10, c + ax * .0245 + (e1 * math.cos(a) + e2 * math.sin(a)) * r * .985, ax, 0))
    c0 = np.array(at); h = f.bvh0.ray_cast(Vector(c0 + [0, -.1, .04]), Vector((0, 1, -.4)).normalized(), .2); c0 = np.array(h[0]) if h[0] is not None else c0; rigid(f, K.tube('bridge', [c0 + [-.010, -.013, .004], c0 + [0, -.017, .006], c0 + [.010, -.013, .004]], .0024, brass))
    R, D, up = K.ring([f.bvh0], strap_c, strap_up, 120, hair, .2, 34, 292, smoothing=10); w = .0105; pr = [(-w, 0), (-w, .0022), (-w * .5, .0030), (w * .5, .0030), (w, .0022), (w, 0)]; R = R + up * (vnoise(R, 30, 3, 2) * .0015)[:, None]; rigid(f, K.sweep('strap', R, up, D, pr, strap, closed=False))
    th = M.fuzz('gthread', '#9C8A68')
    for sg in (-1, 1): L = R + up * (sg * w * .72) + D * .0027; st = K.stitches('gst', f.at(L), th, .003, .0016, .00030, out=f.pose_m[0] @ np.array([0, -1, 0]))
    return R, D, up

def glasses(f, at, pitch, mat, lens, w=.0245, h=.0175, gap=.0185, arm=.125, roll=0, splay=0.0, r=.0013):
    """Reading glasses. Local frame: lenses in the x-z plane, arms running to +y."""
    M0 = Matrix.Translation(Vector(at)) @ Matrix.Rotation(rad(roll), 4, 'Y') @ Matrix.Rotation(rad(pitch), 4, 'X'); out = []
    for s in (1, -1):
        c = s * (gap / 2 + w); t = np.linspace(0, 2 * np.pi, 40, endpoint=False); p = np.stack([c + w * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .82, .0025 * np.cos(t) * s * 0 + .002 * np.abs(np.cos(t)), h * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .88 - .002 * (np.sin(t) < 0)], 1); out.append(K.tube('rim', p, r, mat, cyclic=True)); L = make('glass', np.vstack([[c, -.0012, 0], p * [1, 1, 1]]), [[0, i + 1, (i + 1) % 40 + 1] for i in range(40)]); L.data.materials.append(lens); out.append(L)
        x = c + s * w; out.append(K.tube('arm', [(x, 0, .006), (x + s * .004, .004, .006), (x + s * (.005 + splay * .3), arm * .5, .005), (x + s * (.003 + splay), arm, .000), (x + s * splay, arm + .022, -.018)], r * .95, mat)); out.append(K.lathe('hinge', [(.0001, .0012), (.0012, .0012), (.0016, 0)], mat, 10, (x + s * .003, -.0005, .006), (0, -1, 0), 0))
    out.append(K.tube('nose', [(-gap / 2 - .001, 0, .004), (-gap * .25, -.0035, .0085), (gap * .25, -.0035, .0085), (gap / 2 + .001, 0, .004)], r, mat))
    for o in out: o.matrix_world = M0 @ o.matrix_world; rigid(f, o)

def peaked(f, cloth, band, visor, trim=None, front=.058, back=.018, rise=.052, over=.020, tall=.016, visor_len=.050, droop=33, soft=.004, gap=.006, pipe=None, tilt=0.0, crush=0.0, cord=None, seed=3, half=64):
    """Peaked cap in unposed head space. Returns the point above the visor where a badge sits, and its outward direction."""
    U = 144; up = np.array(_n(np.array([tilt, -(front - back) / .19 * -1 * -1, 1.0]))); up = _n(np.array([tilt, (front - back) / .20, 1.0])); c = np.array([0, .080, (front + back) / 2]); R, D, _ = K.ring([f.bvh0], c, up, U, gap, .2, 0, 360, smoothing=14); th = np.linspace(0, 2 * np.pi, U, endpoint=False); fr = (np.cos(th) * .5 + .5) ** 1.5; bh = .034
    B = np.stack([R + up * h + D * d for h, d in ((-.002, -.003), (-.002, .0005), (0, .0015), (bh * .5, .0020), (bh, .0022), (bh + .002, 0))], 1); rigid(f, K.grid('band', B, band, closed=True, thick=0, cav_it=3))
    ow = over * (.75 + .35 * np.abs(np.sin(th)) + .25 * fr); hh = rise * .55 + tall * fr; prof = [(bh, .0), (bh + .004, .002), (None, .55), (None, .97), (None, 1.0), (None, .93), (None, .62), (None, .25), (None, -.6)]; rows = []; rR = np.linalg.norm(R - c, axis=1)
    for k, (z, t) in enumerate(prof):
        if z is not None: rows.append(R + up * z + D * (.002 + t)); continue
        if k < 5: zz = bh + .004 + hh * (.35, .86, 1.0)[k - 2]; rows.append(R + up * np.reshape(zz, (-1, 1)) + D * (ow * t)[:, None]); continue
        x = (.93, .62, .25, .02)[k - 5]; zz = bh + .004 + hh * 1.0 + rise * .10 * (1 - t) ** .8; need = ((f.v0[f.b[:, 2] > .05] - c) @ up).max() + .009; zz = np.maximum(zz, zz + (need - zz.mean()) * math.sqrt(1 - x * x) * (need > zz.mean())); rows.append(c + up * np.reshape(zz, (-1, 1)) + D * ((rR + ow) * x)[:, None])
    G = np.stack(rows, 1); fl = G.reshape(-1, 3); wr = vnoise(fl, 24, seed, 3) * soft + vnoise(fl * [1, 1, .4], 60, seed + 1, 2) * soft * .35; G = G + (D[:, None] * .7 + up * .5) * wr.reshape(U, -1, 1) * np.array([0, .15, 1, .6, .4, .8, 1, 1, .5])[None, :, None] - up * (crush * np.clip(np.sin(th * 1.0 + 2.2), 0, 1))[:, None, None] * np.array([0, 0, .3, 1, 1, 1, 1, 1, 1])[None, :, None]; rigid(f, K.grid('crown', G, cloth, closed=True, thick=0, sub=2, cav_it=2, cav_scale=.0015))
    if pipe: rigid(f, K.tube('piping', G[:, 4], .0016, pipe, cyclic=True)); rigid(f, K.tube('piping2', B[:, 4] + up * .001 + D * .0008, .0013, pipe, cyclic=True))
    a = np.radians(np.linspace(-half, half, 61)); ca = c; Vg = []
    for t in np.linspace(0, 1, 12):
        row = []
        for x in a:
            i = (math.degrees(x) % 360) / 360 * U; i0 = int(i) % U; w = i - int(i); p = R[i0] * (1 - w) + R[(i0 + 1) % U] * w; d = _n(D[i0] * (1 - w) + D[(i0 + 1) % U] * w); k = max(0, math.cos(x / rad(half) * math.pi / 2)) ** .62; L = visor_len * k * t; row.append(p + up * .003 + d * (.001 + L * math.cos(rad(droop))) - up * (L * math.sin(rad(droop)) + .10 * L * L / visor_len) + np.array([0, -1, 0]) * L * .12)
        Vg.append(row)
    Vg = np.array(Vg).transpose(1, 0, 2); rigid(f, K.grid('visor', Vg, visor, thick=.0026, sub=1, cav_it=2)); rigid(f, K.tube('visoredge', Vg[:, -1] , .0016, visor))
    if cord:
        for sg in (-1, 1): q = [R[int((math.degrees(x) % 360) / 360 * U) % U] + D[int((math.degrees(x) % 360) / 360 * U) % U] * (.0048 + .0012 * math.sin(k * 1.9 + sg * 1.57)) + up * (.0085 + .0016 * math.cos(k * 1.9 + sg * 1.57) - .003 * math.cos(x)) for k, x in enumerate(np.radians(np.linspace(-62, 62, 120)))]; rigid(f, K.tube('cord', q, .0017, cord, res=3))
        for x in (-63, 63): i = int((x % 360) / 360 * U); rigid(f, K.lathe('cbtn', [(.0001, .0042), (.0035, .0036), (.0060, .0014), (.0062, 0)], cord, 24, R[i] + D[i] * .003 + up * .008, D[i]))
    return R[0] + up * (bh + .004 + hh[0] * .42) + D[0] * (ow[0] * .42 + .002), D[0], up

def authority_badge(f, p, d, up, enamel, steel, s=1.0, put=True):
    """Invented insignia of the Cordon Authority: a drop of water standing on three ledger lines."""
    d, up = _n(d), _n(up - d * (up @ d)); r = np.cross(up, d); place = (lambda o: rigid(f, o)) if put else (lambda o: o); shield = [(0, .019), (.013, .015), (.0145, .002), (.010, -.010), (0, -.018), (-.010, -.010), (-.0145, .002), (-.013, .015)]
    def plate(o, z0, z1, k, m): q = np.array(o) * k * s; n = len(q); v = [p + r * x + up * y + d * z * s for z in (z0, z1) for x, y in q]; place(K.make('badge', v, [list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)], False)).data.materials.append(m)
    plate(shield, 0, .0020, 1.12, steel); plate(shield, .0020, .0027, .96, enamel); t = np.linspace(0, 2 * np.pi, 28, endpoint=False); plate([(.0052 * math.sin(a) * (1 if math.cos(a) < 0 else (1 - math.cos(a)) ** .6 + .0), .0045 + (.0055 if math.cos(a) < 0 else .0105) * math.cos(a)) for a in t], .0027, .0040, 1, steel)
    for k, w in enumerate((.0088, .0078, .0055)): y = -.0042 - k * .0036; plate([(-w, y), (w, y), (w, y + .0016), (-w, y + .0016)], .0027, .0038, 1, steel)

def scarfsim(bv_body, body, mat, key, r=.105, h=.30, z=-.02, grow=.10, frames=48, squash=.9, tail=None, centre=(0, .075), n=150, m=56, ctr_tilt=.10, **kw):
    """A long tube of cloth dropped over the head so that it piles up round the neck."""
    th = np.linspace(0, 2 * np.pi, n, endpoint=False); P = np.empty((n, m, 3))
    for j in range(m): t = j / (m - 1); zz = z - h * t; w = 1 + .10 * math.sin(t * 25) * (t > .05); rr = r * w * (.82 + .35 * t); P[:, j] = np.stack([centre[0] + rr * np.sin(th) * 1.0, centre[1] - rr * np.cos(th) * .95, np.full(n, zz) + ctr_tilt * -.5 * np.cos(th) * rr], 1)
    v = P.reshape(-1, 3); v = v + np.random.default_rng(5).normal(0, .0012, v.shape); i = np.arange(n * m).reshape(n, m); a = np.vstack([i, i[:1]]); q = np.stack([a[:-1, :-1], a[1:, :-1], a[1:, 1:], a[:-1, 1:]], -1).reshape(-1, 4); out = K.smooth(K.simulate(v, q, bv_body, frames, grow=grow, key=key, **kw), q, 7, .55); uv = np.stack([np.repeat(th * r, m), np.tile(np.linspace(0, h, m), n)], 1); return K.cloth_object('scarf', out, q, mat, .0022, 1, uv=uv, cav_it=4, cav_scale=.0030), out, q

def headmesh(f): q = f.q[::1]; return (f.v[:], q)

def lowhead(f, body):
    """Collider for scarves: head, neck and shoulders, thinned."""
    k = (f.b[:, 2] < .02) & (f.b[:, 2] > -.16); q = f.q[k[f.q].all(1)]; u = np.unique(q); idx = -np.ones(len(f.b), int); idx[u] = np.arange(len(u)); skin = body.q[(body.b[:, 2] < -.12)[body.q].all(1)]; return [(f.v[u], idx[q]), (body.v, skin)]

def backdrop(lo, hi, k=.3, z0=-.8, z1=1.0, y=6, size=(9, 5), name='sky'):
    g = M.G(name); z = g.n('SeparateXYZ', g.obj).outputs[2]; nb = g.noise(g.obj, .9, 4); g.set(Base_Color=(0, 0, 0, 1), Emission_Strength=k, Emission_Color=g.mix(g.ramp(g.add(z, g.mul(nb, .5)), z0 + .25, z1 + .25, smooth=True), M.srgb(lo), M.srgb(hi)), Roughness=1.0); return S.card(*size, (0, y, .2), g.m)

def seam(bv, pts, thread, out=(0, -1, 0), **k):
    p = [hit(bv, x, z)[0] for x, z in spline(pts, .004)]; p = [q for q in p if q is not None]; return K.stitches('seam', np.array(p) + np.array(out) * .0012, thread, out=out, **k) if len(p) > 4 else None

# ---------------------------------------------------------------- hair styles and shared clothes
def world(f): R = f.pose_m[0]; return lambda d: _n(np.asarray(d, float)) @ R.T

def buzz(f, n=52000, length=(.0010, .0026), mat=None, r=.000045, **hl): H.stubble(f, H.scalp(f.b, **hl), mat or f.hair, n, length, r, 21, .5, .35, .85, 'buzz')

def bun(f, c, axis, mat, R=.026, r=.016, n=2600, seed=3, squash=.7, wild=1.0):
    """Coiled knot of hair (unposed head space)."""
    rng = np.random.default_rng(seed); a = _n(np.asarray(axis, float)); e1 = _n(np.cross(a, [0.2, 0.1, 1])); e2 = np.cross(a, e1); P = 34; t = np.linspace(0, 1, P); th0 = rng.uniform(0, 6.28, n); q = rng.random(n) ** .5; ph = rng.uniform(0, 6.28, n); turns = rng.uniform(.8, 1.5, n); th = th0[:, None] + t[None] * turns[:, None] * 6.28; tw = ph[:, None] + t[None] * 2.4; big = R * (1 - .35 * t[None] * q[:, None]); rad_ = big + r * q[:, None] * np.cos(tw); h = r * squash * q[:, None] * np.sin(tw) + r * .5 * (1 - t[None]) * 0; p = np.asarray(c) + e1 * (np.cos(th) * rad_)[..., None] + e2 * (np.sin(th) * rad_ * .92)[..., None] + a * h[..., None] + np.cumsum(rng.normal(0, .00018 * wild, (n, P, 3)), 1) + a * (np.sin(th * 3 + ph[:, None]) * .0016 * wild)[..., None]; p = f.at(p.reshape(-1, 3)).reshape(n, P, 3); curves('bun', p, .000042, .000025, mat); m = int(160 * wild); i = rng.integers(0, n, m); b = p[i, P // 2]; d = _n(rng.normal(0, 1, (m, 3)) + [0, 0, .2]); u = np.linspace(0, 1, 8); L = rng.uniform(.010, .034, m); curves('bunstray', b[:, None] + d[:, None] * (L[:, None] * u)[..., None] + rng.normal(0, 1, (m, 1, 3)) * (u ** 2)[None, :, None] * .006, .000035, .00001, mat)

def combed(f, target, mat, hl, n=42000, guides=1300, seed=5, layer=.004, frizz=.0006, lift=.16, wander=.06, stray=260, part=0.0, spread=.0005, clump=.35, over=1.06, P=16):
    """Hair drawn back over the skull to a knot at `target` (unposed head space)."""
    rng = np.random.default_rng(seed); d = H.scalp(f.b, **hl); T = f.at(target)[0]; p, nr, b = H.scatter(f, d, guides, rng); L = np.linalg.norm(p - T, axis=1) * over + .012
    fl = lambda q, bx, t: _n(T - q); g = H.grow(f, p, nr, b, fl, L, P, lift, 0, .0014, wander, rng, .7, layer=layer); r2, _, _ = H.scatter(f, d, n, rng); curves('hair', H.children(g, p, n, rng, r2, clump, frizz, spread, .06), .000040, .000026, mat)
    if stray:
        q, nr, b = H.scatter(f, d * (f.b[:, 2] > -.03), stray, rng); up = world(f)([0, .2, 1.0]); fl2 = lambda x, bx, t: _n(_n(T - x) * (1 - .7 * t) + nr * (.8 - .5 * t) + rng.normal(0, .25, x.shape)); curves('stray', H.grow(f, q, nr, b, fl2, rng.uniform(.02, .075, stray), 12, .5, .5, .002, .2, rng, .45, curl=.003, curl_f=.7), .000032, .00001, mat)

def person_coat(f, key, fem, wide, deep, mat, line=-.150, slope=.35, loose=.010, grow=.016, bend=120, big=.008, lo=-.50, drop=35, shrug=0.0, frames=34, seed=2, sleeve=.36, thick=.002, iron=2, **kw):
    body = K.Body(fem, wide, deep, drop=drop, shrug=shrug); v, q, b = K.coat(body, lambda b: necksel(b, lo, line, slope, sleeve), loose=loose, key=key, grow=grow, frames=frames, bend=bend, tension=45, mass=.5, pin=neckpin(line, slope), big=big, selfc=False, quality=5, **kw); v = K.smooth(v, q, iron, .5); o = K.cloth_object('coat', v, q, mat, thick, 1); return body, BVHTree.FromPolygons(v.tolist(), q.tolist()), (v, q, b, o)

def tuckneck(o, centre, tilt, h, r=(.105, .150)):
    """Press the coat down and in under the collar seam: what climbs the neck there would show over the collar."""
    n = len(o.data.vertices); p = np.empty(n * 3, np.float32); o.data.vertices.foreach_get('co', p); p = p.reshape(-1, 3) - np.array(centre); z = _n(np.array(tilt, float)); up = p @ z; flat = p - up[:, None] * z; w = (1 - ss(np.linalg.norm(flat, axis=1), *r)) * ss(up, h - .012, h + .012); q = np.array(centre) + flat * (1 - .16 * w)[:, None] + (up - w * np.maximum(up - h, 0) * .95 - w * .004)[:, None] * z; o.data.vertices.foreach_set('co', q.astype(np.float32).ravel()); o.data.update()

def shirtfront(bv, mat, w=.050, z0=-.135, z1=-.225, lift=.006, seed=3, name='front'):
    """What shows between the collar points: the garment underneath."""
    X, Z = np.linspace(-w, w, 34), np.linspace(z0, z1, 34); P = np.array([[(lambda p: p if p is not None else np.array([x, .05, z]))(hit(bv, x, z)[0]) for z in Z] for x in X]); P[:, :, 1] -= lift + .0030 * vnoise(P.reshape(-1, 3) * [1, 1, .6], 45, seed, 3).reshape(34, 34); return K.grid(name, P[::-1], mat, thick=.001)

def neckfill(bv, mat, z=-.130, h=.05, flare=.006, gap=.004, sag=.0, tilt=(0, -.32, 1), seed=4, name='undershirt', fold=.003, centre_y=.082, thick=.0016):
    """Plain collarless shirt or neckcloth between the skin and the coat."""
    R, D, up = K.ring([bv], (0, centre_y, z), tilt, 110, gap, .12); V = 20; P = np.stack([R + D * (flare * (1 - j / (V - 1)) ** 2 * 3 + .004 * math.sin(j / (V - 1) * 3.1)) + up * (h * (j / (V - 1)) - h * .55) for j in range(V)], 1); P += (D[:, None] * (vnoise(P.reshape(-1, 3) * [1, 1, 1.8], 38, seed, 3) * fold).reshape(110, V, 1)); return K.grid(name, P, mat, closed=True, thick=thick)

# ================================================================================================= the cast
def brakka():
    """Heavy driver. Once collected tolls for the Authority; the nose was broken there."""
    hm = M.hair('hair', .93, .15, .42, .2, grey=.22); hl = dict(front=.066, temple=.056, recede=.010, side=.012, burn=-.006, nape=-.058, soft=.016)
    def skull(f): f.paint('stub', H.scalp(f.b, **hl) * .55); f.paint('oil', f.w((0, .03, .10), (.08, .09, .05)) * .6)
    f = person('brakka', dict(tone='#4E3024', deep='#4A1E16', lips='#4A2A24', red=.25, rough=.42, pores=1.4, fine=.6, stubble='#171210', mottled=.7, grime_amt=.25, grime='#0C0806', spots=.2, spec=.55, dust=.12, scale=.0018), eye='#24170E', gaze=(-23, -5), yaw=24, pitch=-4, roll=-2, shell=dict(white='#A39686', blood=.22, yellow=.5), lash=dict(up=.0055, low=.003, n=(80, 40)), hair=hm, fuzz=12000, before=skull,
               brow=dict(shape=[(.010, .0145, .0045), (.022, .0175, .0058), (.036, .0195, .0050), (.050, .0150, .0025)], n=620, length=.0085, messy=.3, r=.00006))
    buzz(f, 70000, (.0016, .0036), hm, .000062, **hl); H.stubble(f, f.mask['stub'] * (f.b[:, 2] < -.02), hm, 15000, (.0010, .0040), .00005, 12, .8, .4, .6, 'beard')
    canvas = M.cloth('canvas', '#2E322E', weave=1.0, weave_h=.0003, rough=.85, worn=.7, dirt=.8, fade='#8A8270', stain=.6, sheen=.15, salt=.35); body, cb, _ = person_coat(f, 'brakka_coat', 0.0, 1.15, 1.10, canvas, line=-.152, loose=.018, grow=.018, bend=110, big=.012, shrug=.010, drop=33); bv = [body.bvh()]
    hide = M.leather('hide', '#4A3626', .62, .6, .6); o, P = collar('collar', bv, hide, stand=.050, fall=.072, point=.020, flare=.30, spread=.022, gap=.020, open_=15, roll=.016, noise=.006, seed=9, thick=.004, onto=cb, lie=.012, pull=.6); U, V = P.shape[:2]; i = np.arange(U * V).reshape(U, V); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); v = P.reshape(-1, 3); n = normals(v, q); c = np.array(NECK); far = P[:, V - 1]; flip = ((n.reshape(U, V, 3)[U // 4, V // 2]) @ (far[U // 4] - P[U // 4, 0])) < 0; q = q[:, ::-1] if flip else q
    v2 = v + normals(v, q) * .003; K.fleece('shearling', v2, q, M.fuzz('fleece', '#8C7E68'), 52000, .019, .000048, 3, .0042, 1500, 10); K.fleece('undercoat', v2, q, M.fuzz('fleece2', '#5E5344'), 16000, .010, .00005, 8, .003, 900, 6)
    neckfill(bv[0], M.cloth('vest', '#7A7262', weave=1.2, weave_h=.0004, worn=.3, dirt=.7, stain=.5), z=-.150, h=.075, gap=.005, flare=.010); shirtfront(bv[0], bpy.data.materials['vest'], lift=.010); zipm = M.metal('zip', '#6E6A60', .4, amt=.8); placket([cb], canvas, 0, .040, -.195, -.46, 3); p, _ = hit(cb, .0, -.262); K.block('tab', (.010, .0035, .030), p + [0, -.010, -.01], zipm, rot=(6, 0, 4)); K.lathe('tabring', [(.0042, 0), (.0056, .0012), (.0070, 0), (.0056, -.0012), (.0042, 0)], zipm, 20, p + [0, -.011, .012], (0, -1, .2))
    fill(4.0); S.camera((0, .0, -.062), 1.35, .45, yaw=0, fstop=2.2, focus=f.at(EYE * [-1, 1, 1])[0]); S.area((-.85, -.55, .62), (0, 0, 0), .10, 46, '#FFE0BC'); S.area((.95, .75, .25), (0, .05, -.02), .25, 26, '#9FB6D6'); eyelight((-.35, -1.2, .22), .13, 6); S.ambient('#6E7C90', .05)
    hold(); return dict(centre=(.5, .42))

def hold():
    """Vehicle deck of the Constancy: ribs, one sodium lamp."""
    backdrop('#1B1D1E', '#2C3032', .5, -1, 1); rib = M.metal('rib', '#3A302A', .6, .6, scale=.2); S.area((1.6, 1.6, .9), (.4, 4, 0), .3, 160, '#FFA45A'); S.area((-2, 2, 1.4), (-.6, 4, 0), .4, 90, '#7F98B8')
    for k, x in enumerate((-1.25, -.72, .30, .92, 1.5)): K.block('rib', (.10, .16, 4), (x, 3.2 + .1 * k, 0), rib, bevel=.01)
    K.block('plate', (6, .05, 4), (0, 3.9, 0), M.metal('wall', '#4A3C34', .7, .3, scale=.1), bevel=0); K.tube('pipe', [(-2, 3.0, .42), (2, 3.1, .46)], .05, rib); S.card(.10, .10, (.62, 2.8, .34), M.plain('lamp', '#FFB060', emit=16)); K.lathe('lampcage', [(.07, 0), (.08, .05), (.09, .12)], rib, 24, (.62, 2.85, .30))

def ilse():
    """Dr Ilse Quennell, Authority hydrologist until last week."""
    hm = M.hair('hair', .95, .1, .45, .2, grey=.13); hl = dict(front=.064, temple=.048, recede=.004, side=.006, burn=-.014, nape=-.056, soft=.012); sh = lambda f: f.paint('stub', H.scalp(f.b, **hl) * .9)
    f = person('ilse', dict(tone='#5C3A2A', deep='#57261C', lips='#5A332C', red=.22, rough=.46, pores=1.0, fine=.5, stubble='#120E0C', mottled=.6, grime_amt=.12, spec=.5, dust=.06, scale=.0019), eye='#2A1A10', gaze=(9, 6), yaw=15, pitch=-3, roll=3, shell=dict(white='#ABA096', blood=.4, yellow=.35), lash=dict(up=.0075, low=.0036, n=(110, 55)), hair=hm, fuzz=20000, fuzz_col=(.2, .3), before=sh,
               brow=dict(shape=[(.0100, .0180, .0030), (.022, .0225, .0036), (.036, .0235, .0028), (.050, .0185, .0014)], n=640, length=.0070, messy=.22, r=.00005))
    rng = np.random.default_rng(8); d = H.scalp(f.b, **hl); p, n, b = H.scatter(f, d, 1900, rng); W = world(f); fl = lambda q, bx, t: _n(n * 1.1 + rng.normal(0, .5, q.shape) + W([0, .25, .15])); g = H.grow(f, p, n, b, fl, rng.uniform(.018, .030, 1900), 22, .85, .25, .0015, .25, rng, .35, curl=.0030, curl_f=3.2); r2, _, _ = H.scatter(f, d, 30000, rng); curves('coils', H.children(g, p, 30000, rng, r2, .82, .0012, .0007, .3), .000042, .00003, hm)
    cl = M.cloth('fieldcoat', '#7F827C', weave=.9, weave_h=.00028, rough=.84, worn=.45, dirt=.75, dirt_col='#2A241C', fade='#A8A598', stain=.75, sheen=.12, salt=.3); cob = M.cloth('cobalt', '#2C3856', weave=.9, weave_h=.00025, worn=.7, dirt=.5, fade='#7A7F90', stain=.3); body, cb, _ = person_coat(f, 'ilse_coat', .9, .95, .95, cl, line=-.150, loose=.012, grow=.014, bend=90, big=.008, drop=37); bv = [body.bvh()]
    collar('collar', bv, cl, stand=.036, fall=.036, point=.020, flare=.22, spread=.009, gap=.009, open_=9, noise=.0035, seed=21, onto=cb, lie=.006); neckfill(bv[0], M.cloth('shirt', '#8B8778', weave=.8, weave_h=.0002, worn=.3, dirt=.6, stain=.4), z=-.136, h=.052, gap=.005); shirtfront(bv[0], bpy.data.materials['shirt']); placket([cb], cl, -.004, .034, -.180, -.47, 5); bt = M.plain('btn', '#3A3A38', .5)
    for z in (-.235, -.300): q, nn = hit(cb, -.004, z); button(q + [0, -.0095, 0], .0075, bt, (0, -1, .1))
    torn_badge(cb, (.088, -.262)); th = M.fuzz('thread', '#9A988A')
    for sg in (1, -1): seam(cb, [(sg * .016, -.205), (sg * .075, -.212), (sg * .145, -.205)], th)
    # chart tube slung on a strap
    lt = M.leather('strap', '#3A2618', .5); pts = [hit(cb, x, z) for x, z in spline([(-.112, -.150), (-.085, -.200), (-.035, -.265), (.030, -.345), (.06, -.40)], .004)]; pts = [(a, b_) for a, b_ in pts if a is not None]; A_ = np.array([a for a, _ in pts]) + [0, -.0035, 0]; sid = _n(np.cross(np.gradient(A_, axis=0), [0, -1, 0])); K.sweep('strap', A_, sid, np.tile([0, -1.0, 0], (len(A_), 1)), [(-.013, 0), (-.013, .0022), (-.011, .003), (.011, .003), (.013, .0022), (.013, 0)], lt, False); tube_m = M.leather('tube', '#4E3626', .6, .8, .6); ax = _n(np.array([-.42, .10, 1.0])); K.lathe('charttube', [(.0001, -.30), (.040, -.30), (.040, .175), (.0435, .176), (.0435, .232), (.040, .238), (.0001, .239)], tube_m, 48, (-.150, .165, -.10), ax); br = M.metal('brass', '#7A6238', .45, amt=.8); K.lathe('ferrule', [(.0405, .166), (.0448, .167), (.0448, .177), (.0405, .178)], br, 48, (-.150, .165, -.10), ax)
    fill(3.6); S.camera((-.004, .0, -.066), 1.35, .47, yaw=0, fstop=2.2, focus=f.at(EYE * [1, 1, 1])[0]); S.area((.85, -.60, .55), (0, 0, 0), .16, 40, '#E6EEF2'); S.area((-.9, .8, .4), (0, .05, -.03), .3, 14, '#FFC890'); eyelight((.35, -1.2, .25), .14, 6, '#DDE8F2'); S.ambient('#6E7C90', .05)
    station(); return dict(centre=(.5, .42), tint_hi=(1.0, 1.0, .97))

def torn_badge(cb, at, w=.052, h=.038, seed=4):
    """Where the insignia was: a rectangle of unfaded cloth, its stitch holes, broken threads, and one corner still hanging on."""
    rng = np.random.default_rng(seed); dark = M.cloth('unfaded', '#53605F', weave=.9, weave_h=.0003, worn=.1, dirt=.5, stain=.3); th = M.fuzz('thr', '#C6C2B0'); X, Z = np.linspace(-w / 2, w / 2, 22), np.linspace(-h / 2, h / 2, 16); P = np.array([[hit(cb, at[0] + x, at[1] + z + x * .06)[0] for z in Z] for x in X])
    for _ in range(6): P[1:-1, 1:-1] = (P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:]) / 4
    P[:, :, 1] -= .0042; P[:, :, 1] -= rng.normal(0, .0002, P.shape[:2]); K.grid('ghost', P[::-1], dark, thick=0, sub=1)
    E = np.vstack([P[:, 0], P[-1, :], P[::-1, -1], P[0, ::-1]]); m = 190; i = rng.integers(0, len(E), m); d = _n(np.stack([rng.normal(0, 1, m), -abs(rng.normal(.5, .4, m)), rng.normal(-.35, 1, m)], 1)); L = rng.uniform(.003, .011, m); u = np.linspace(0, 1, 9); k = rng.normal(0, 1, (m, 3)); c = E[i][:, None] + d[:, None] * (L[:, None] * u)[..., None] + k[:, None] * (np.sin(u * 4)[None, :, None] * .0016) + np.array([0, 0, -1]) * (L[:, None] * u ** 2 * .6)[..., None]; curves('threads', c, .00013, .00010, th)
    cob = M.cloth('scrap', '#34416A', weave=.7, weave_h=.0003, worn=.5, dirt=.4, fade='#9AA0B0'); wh = M.cloth('scrapw', '#A9A99F', weave=.7, weave_h=.0003, worn=.4, dirt=.4); n = 14; a = P[-1, -1] ; G = np.empty((n, n, 3))
    for r in range(n):
        for q in range(n): x, z = r / (n - 1), q / (n - 1); lim = .55 + .25 * math.sin(z * 9) + .12 * math.sin(z * 23); x *= lim; G[r, q] = a + np.array([.0015 - .030 * x, -.0022 - .012 * x ** 2 - .004 * z * x, .0015 - .021 * z - .012 * x * x])
    K.grid('scrap', G, wh, thick=.0006); G2 = G[:, 4:8].copy(); G2[:, :, 1] -= .0009; K.grid('scrapband', G2, cob, thick=.0002)

def station():
    backdrop('#39454A', '#1A2228', .5, -.8, .8); t = M.plain('tube', '#CFE2EA', emit=10)
    for x, z, h in ((-.80, .30, .34), (-.50, .33, .34), (.98, .25, .30)): S.card(.035, h, (x, 3.6, z), t)
    rib = M.metal('rib', '#3E4648', .5, .4, scale=.2); [K.block('r', (.05, .1, 4), (x, 3.3, 0), rib, bevel=0) for x in (-1.3, -.15, .62, 1.4)]; S.area((0, 2, 1.5), (0, 3.6, 0), .6, 60, '#A9C0CC')

def oda():
    """Quartermaster. Third engineer on the Constancy the day the sea left."""
    hm = M.hair('hair', .62, .12, .38, .45, grey=.50); hl = dict(front=.060, temple=.044, recede=.004, side=.004, burn=-.016, nape=-.058, soft=.010)
    def dirt(f):
        f.paint('grime', f.w((-.050, -.004, -.040), (.016, .03, .009)) * .75); f.paint('grime', f.w((.022, -.018, .046), (.016, .02, .008)) * .65); f.paint('grime', f.w((.03, .0, -.095), (.02, .03, .012)) * .6); f.paint('stub', H.scalp(f.b, **hl) * .35)
    f = person('oda', dict(tone='#A37A63', deep='#8E4638', lips='#84544A', red=.55, rough=.46, pores=1.2, fine=.9, spots=.35, stubble='#5A5048', mottled=.8, grime_amt=.22, grime='#14100C'), eye='#504A40', gaze=(16, 1), yaw=-17, pitch=1, roll=2, shell=dict(white='#B0A69A', blood=.5, yellow=.35), iris=dict(inner='#6A5428'), lash=dict(up=.0050, low=.0026, n=(60, 28)), hair=hm, before=dirt,
               brow=dict(shape=[(.0105, .0165, .0036), (.022, .0208, .0042), (.036, .0225, .0034), (.050, .0175, .0016)], n=360, length=.0085, messy=.35, r=.000055))
    B = (.010, .125, .112); combed(f, B, hm, hl, 36000, 900, 5, .007, .0013, .26, .16, 520, clump=.62, spread=.0007); bun(f, np.array(B) + [0, .004, .008], (0.1, .35, 1), hm, .022, .017, 2600, wild=2.6)
    frame_m = M.plain('horn', '#2A1A10', .28, Coat_Weight=.5); glasses(f, (0.002, -.006, .089), -58, frame_m, M.glass('rglass', '#D8DCD4', .35), arm=.105, splay=.004, roll=3)
    drill = M.cloth('drill', '#5E3A2C', weave=1.1, weave_h=.0003, rough=.82, worn=.8, dirt=.9, dirt_col='#15100C', fade='#A08A76', stain=.85, sheen=.1, twill=True, salt=.12); body, cb, _ = person_coat(f, 'oda_coat', .6, 1.12, 1.12, drill, line=-.150, loose=.012, grow=.014, bend=70, big=.009, drop=34, shrug=.004); bv = [body.bvh()]
    collar('collar', bv, drill, stand=.034, fall=.038, point=.018, flare=.24, spread=.009, gap=.011, open_=15, noise=.0040, seed=13, onto=cb, lie=.005, front_open=.004); neckfill(bv[0], M.cloth('ker', '#3C5653', weave=.7, weave_h=.0002, worn=.5, dirt=.6, fade='#8FA098', stain=.5), z=-.130, h=.058, gap=.006, fold=.0060, flare=.010); shirtfront(bv[0], bpy.data.materials['ker'], w=.034, z1=-.200, lift=.007); placket([cb], drill, .002, .036, -.200, -.47, 8); br = M.metal('brass', '#8A6E3C', .4, amt=.75); th = M.fuzz('thread', '#B0A07C')
    for z in (-.232, -.300, -.368): q, _ = hit(cb, .002, z); K.lathe('snap', [(.0001, .0030), (.0040, .0032), (.0066, .0020), (.0072, 0)], br, 28, q + [0, -.0100, 0], (0, -1, .1))
    pocket(cb, drill, th, (-.088, -.285), .062, .06, br)
    # spanner on the shoulder, in a hand that has not been clean since the sea left
    black = M.skin('oilskin_hand', tone='#5A4034', deep='#4A2A20', rough=.34, pores=1.2, fine=.8, grime_amt=.95, grime='#070504', red=.2, spec=.6); h = K.hand('hand', black, curl=(72, 92, 48), thumb=(34, 26, 30)); vv = np.empty(len(h.data.vertices) * 3, np.float32); h.data.vertices.foreach_get('co', vv); vv = vv.reshape(-1, 3); g = np.clip(.55 + .6 * vnoise(vv, 45, 3, 3), .25, 1)
    for k in MASKS: a = h.data.attributes.new(k, 'FLOAT', 'POINT'); a.data.foreach_set('value', (g if k == 'grime' else g * 0 + (.6 if k == 'oil' else 0)).astype(np.float32))
    a = h.data.attributes.new('base', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', vv.ravel()); wr = np.array([.186, -.086, -.268]); K.place(h, wr, (-.30, -.10, -.95), (.90, .16, -.34)); steel = M.metal('steel', '#6E6C68', .38, amt=.7)
    spanner(h, steel); sl = drill; K.lathe('cuff', [(.040, .020), (.043, .022), (.046, .060), (.052, .20), (.047, .205), (.041, .06)], sl, 40, (0, 0, 0), (0, 0, 1)).matrix_world = h.matrix_world.copy()
    fill(3.4); S.camera((.006, .0, -.056), 1.35, .46, yaw=0, fstop=2.4, focus=f.at(EYE * [-1, 1, 1])[0]); S.area((-.80, -.70, .66), (0, 0, 0), .10, 34, '#FFE2BE'); S.area((.9, .8, .35), (0, .05, -.05), .3, 15, '#9DB2CF'); eyelight((-.32, -1.2, .26), .12, 5.5); S.ambient('#6E7C90', .05)
    engine(); return dict(centre=(.5, .42))

def spanner(h, steel):
    """Big open-ended spanner lying through the fist, along the hand's x axis."""
    M0 = h.matrix_world @ Matrix.Translation(Vector((0, .034, -.112))) @ Matrix.Rotation(math.pi, 4, 'Y'); out = [K.block('shaft', (.30, .0085, .019), (.055, 0, 0), steel, bevel=.003)]; t = np.linspace(rad(38), rad(322), 40); R = .030; o = [(R * math.cos(a), R * math.sin(a) * 1.02) for a in t]; i = [(R * .52 * math.cos(a), R * .50 * math.sin(a)) for a in t[::-1]]
    v = [(x, y_, z) for y_ in (-.006, .006) for x, z in o + i]; n = len(o); m = 2 * n; q = [[a, a + 1, m - 2 - a, m - 1 - a] for a in range(n - 1)]; f = [x[::-1] for x in q] + [[x + m for x in y] for y in q] + [[a, (a + 1) % m, m + (a + 1) % m, m + a] for a in range(m)]; j = make('jaw', v, f, False); j.data.materials.append(steel); bv = j.modifiers.new('b', 'BEVEL'); bv.width = .0016; bv.segments = 2; j.location = (.222, 0, 0); j.rotation_euler = (0, rad(-15), 0); out.append(j); bpy.context.view_layer.update()
    for o in out: o.matrix_world = M0 @ o.matrix_world

def pocket(cb, mat, thread, at, w, h, stud=None):
    X, Z = np.linspace(-w / 2, w / 2, 24), np.linspace(0, -h, 24)
    def sheet(zs, lift, nm, cutc=0): P = np.array([[hit(cb, at[0] + x, at[1] + z - cutc * (1 - abs(x) / (w / 2)) * (z / zs[-1] if zs[-1] else 0))[0] for z in zs] for x in X]); P[:, :, 1] -= lift; K.grid(nm, P, mat, thick=.0018, cav_it=3); return P
    sheet(Z, .0030, 'pocket'); F = sheet(np.linspace(.006, -.020, 12), .0062, 'flap', .010); K.stitches('fs', F[:, -2] + [0, -.0022, 0], thread); K.stitches('ps', np.array([hit(cb, at[0] + x, at[1] + z)[0] for x, z in spline([(-w / 2 + .003, -.02), (-w / 2 + .003, -h + .003)], .003)]) + [0, -.0055, 0], thread); K.stitches('ps', np.array([hit(cb, at[0] + x, at[1] + z)[0] for x, z in spline([(w / 2 - .003, -.02), (w / 2 - .003, -h + .003)], .003)]) + [0, -.0055, 0], thread)
    if stud: K.lathe('stud', [(.0001, .0026), (.0034, .0028), (.0058, .0018), (.0062, 0)], stud, 24, F[12, -3] + [0, -.0025, 0], (0, -1, .1))

def engine():
    backdrop('#2A211A', '#15181A', .5, -.8, .9); dial = M.plain('dial', '#B89C68', emit=.38); br = M.metal('brassb', '#8A6A3A', .4, scale=.2); pipe = M.metal('pipe', '#4A4640', .5, scale=.2)
    for x, z, r in ((-.78, .30, .13), (-.50, .05, .09), (.62, .36, .10), (.95, .10, .15)): K.lathe('rim', [(r, 0), (r * 1.12, .02), (r * 1.1, .05), (r * .97, .05)], br, 40, (x, 3.2, z), (0, -1, 0)); K.lathe('dial', [(.0001, .03), (r, .03)], dial, 40, (x, 3.2, z), (0, -1, 0), 0)
    for x in (-1.2, -.28, .30, 1.3): K.tube('p', [(x, 3.4, -2), (x, 3.4, 2)], .05, pipe)
    S.area((-1.5, 1.8, 1.2), (0, 3.3, .1), .4, 120, '#FFB36B'); S.area((1.6, 2.0, -.4), (.5, 3.3, .1), .4, 40, '#86A0BE')

def jory():
    """Scout driver, nineteen. Has never seen the sea."""
    hm = M.hair('hair', .86, .22, .34, .35); hl = dict(front=.066, temple=.050, side=.006, burn=-.022, nape=-.072, soft=.012)
    def windburn(f): f.paint('stub', H.scalp(f.b, **hl) * .5 + beard(f) * .30); f.paint('grime', f.w((-.052, .004, -.058), (.016, .03, .010)) * .55 + f.w((-.028, -.018, .030), (.022, .02, .007)) * .4 + f.w((.02, -.02, -.098), (.02, .02, .008)) * .5 + f.w((-.018, -.030, -.030), (.007, .02, .012)) * .3)
    f = person('jory', dict(tone='#96705A', deep='#96443A', lips='#8C564C', red=.85, rough=.46, pores=1.25, fine=.5, freckle=.75, frk_col='#5A3420', stubble='#5A4636', mottled=.95, grime='#3A2A1E', grime_amt=.20, dust=.7, scale=.0026), eye='#4A4A34', gaze=(-19, 3), yaw=20, pitch=3, roll=-4, shell=dict(white='#BDB4AA', blood=.35, yellow=.1), iris=dict(inner='#6A4A1E', pupil=.0017), lash=dict(up=.0080, low=.0042, n=(120, 60)), hair=hm, before=windburn,
               brow=dict(shape=[(.0090, .0185, .0038), (.022, .0222, .0048), (.036, .0245, .0038), (.051, .0195, .0018)], n=620, length=.0090, messy=.28, r=.00005))
    rng = np.random.default_rng(7); d = H.scalp(f.b, **hl); p, n, b = H.scatter(f, d, 1500, rng); W = world(f); wind = W([.75, .55, .10]); lg = np.interp(b[:, 2], [-.06, .0, .05, .11], [.028, .040, .070, .085]) * rng.uniform(.75, 1.15, 1500); fl = lambda q, bx, t: _n(n * (.75 - .55 * t) + wind * (.7 + .5 * t) + W([0, .1, -.25]) * t); g = H.grow(f, p, n, b, fl, lg, 16, .6, .25, .004, .30, rng, .42, curl=.0055, curl_f=1.1); r2, _, _ = H.scatter(f, d, 36000, rng); ch = H.children(g, p, 36000, rng, r2, .72, .0016, .0006, .3)
    curves('hair', ch, .000045, .000018, hm)
    br, rb, ls = M.metal('brass', '#8A6A38', .36, amt=.7), M.leather('rubber', '#241C18', .6, .4, .6), M.glass('lens', '#A8B0A0', .75); goggles(f, (0, -.012, .060), .068, .0275, br, rb, ls, M.leather('gstrap', '#4A3222', .55, .7), hair=.013)
    jk = M.leather('jacket', '#3E2A1E', .44, .55, .7, under='#7A5C40'); body, cb, _ = person_coat(f, 'jory_coat', fem=.25, wide=.90, deep=.90, mat=jk, iron=6, line=-.152, loose=.012, grow=.016, bend=110, big=.010, drop=38); sc = M.cloth('scarf', '#3F5E5A', weave=1.3, weave_h=.0005, rough=.95, worn=.7, dirt=.6, fade='#9AA898', stain=.5, sheen=.4, salt=.35); scarfsim(lowhead(f, body), body, sc, 'jory_scarf', r=.108, h=.27, z=-.058, grow=.03, frames=46, bend=14, tension=18, mass=.45)
    placket([cb], jk, .0, .030, -.24, -.47, 4, lift=.003); zp = M.metal('zip', '#77736A', .35); [K.block('tooth', (.0060, .0022, .0016), hit(cb, 0, z)[0] + [0, -.0075, 0], zp, bevel=0) for z in np.arange(-.25, -.45, -.0032)]
    fill(2.6); S.camera((.0, .0, -.046), 1.35, .44, yaw=0, fstop=2.0, focus=f.at(EYE * [-1, 1, 1])[0]); S.area((-.84, -.62, .64), (0, 0, 0), .10, 36, '#FFE3C0'); S.area((.75, 1.0, .45), (0, .05, .03), .25, 22, '#F2DCC0'); eyelight((-.34, -1.2, .20), .14, 6); S.ambient('#8A94A0', .09)
    H.stubble(f, beard(f) * (f.b[:, 2] < -.045), hm, 2600, (.0008, .0026), .00003, 31, .8, .5, .5, 'down'); flats(); return dict(centre=(.5, .42))

def beard(f): return P.beardzone(f)

def flats():
    """Open seabed in salt haze, a wreck on the horizon."""
    backdrop('#C2AA86', '#8A8E8C', .85, -.5, .9); wr = M.plain('wreck', '#6E6252', .95); K.block('hull', (1.5, .3, .22), (.95, 4.6, .02), wr, rot=(0, 7, 0), bevel=0); K.block('house', (.30, .3, .30), (1.2, 4.6, .22), wr, rot=(0, 7, 0), bevel=0); K.tube('mast', [(.70, 4.6, .0), (.76, 4.6, .68)], .018, wr); S.card(9, 2.2, (0, 5.2, -1.18), M.plain('ground', '#8E7A5E', .9, emit=.20))

def lyle():
    """Comptroller Hesper Lyle, at the window that looks down on the Basin."""
    hm = M.hair('hair', .80, .12, .30, .35, grey=.42); hl = dict(front=.060, temple=.044, recede=.003, side=.004, burn=-.012, nape=-.058, soft=.010, noise=.0025)
    f = person('lyle', dict(tone='#A58874', deep='#8E5244', lips='#7E544C', red=.40, rough=.44, pores=1.1, fine=.6, spots=.22, stubble='#6A6058', mottled=.75, scale=.0026), eye='#56646E', gaze=(22, 0), yaw=-24, pitch=1, roll=1, shell=dict(white='#B4ADA6', blood=.3, yellow=.2), iris=dict(pupil=.0016), lash=dict(up=.0070, low=.0032, n=(120, 50)), hair=hm, before=lambda f: f.paint('stub', H.scalp(f.b, **hl) * .5),
               brow=dict(shape=[(.0110, .0185, .0020), (.022, .0222, .0026), (.036, .0240, .0020), (.050, .0190, .0010)], n=760, length=.0070, messy=.10, r=.00006))
    B = (0, .196, .006); combed(f, B, hm, hl, 46000, 1200, 5, .0034, .00045, .07, .035, 46, spread=.0004, clump=.55); bun(f, np.array(B) + [0, .010, 0], (0, 1, .1), hm, .024, .017, 3600)
    wool = M.cloth('lylecoat', '#262F47', weave=.8, weave_h=.00022, rough=.84, worn=.16, dirt=.22, fade='#4C5874', stain=.12, sheen=.22); body, cb, _ = person_coat(f, 'lyle_coat', 1.0, .98, .96, wool, line=-.146, loose=.009, grow=.006, bend=160, big=.004, drop=38); bv = [body.bvh()]
    Rr = collar('collar', [f.bvh, bv[0]], wool, stand=.030, fall=.030, flare=.05, spread=.003, gap=.007, open_=-2, up=True, noise=.0010, seed=3, thick=.0032, centre=(0, .080, -.148), tilt=(0, -.30, 1), far=.12)[1]; sil = M.metal('silver', '#B4B8BC', .22, amt=.25); K.tube('edge', Rr[:, -1] + [0, 0, .0008], .0011, sil); placket([cb], wool, .010, .050, -.17, -.47, 5, lift=.003)
    for z in (-.205, -.262, -.319): 
        for x in (-.006,): q, _ = hit(cb, x, z); K.lathe('btn', [(.0001, .0036), (.0048, .0036), (.0070, .0020), (.0074, 0)], sil, 28, q + [0, -.0085, 0], (0, -1, .06))
    q, nn = hit(cb, .082, -.250); authority_badge(f, q + [0, -.003, 0], nn if nn[1] < 0 else -nn, (0, 0, 1), M.plain('enamelb', '#22305A', .18, Coat_Weight=1.0), sil, .62, put=False)
    fill(1.6); S.camera((.0, .0, -.046), 1.35, .44, yaw=0, fstop=2.4, focus=f.at(EYE * [-1, 1, 1])[0]); S.area((-1.05, -.34, .40), (0, 0, -.02), .26, 27, '#E2EBF0', size_y=.8); S.area((.9, .9, .3), (0, .05, -.05), .3, 9, '#8AA0C8'); eyelight((-.60, -1.1, .18), .12, 7, '#E2ECF6'); S.ambient('#5A6A86', .035)
    window(); return dict(centre=(.46, .42), tint_hi=(.98, 1.0, 1.0), tint_lo=(.93, .98, 1.08), vignette=.5)

def window():
    """A tall window over the Basin, rain-streaked salt on the panes; the great wall of the Gates far off."""
    backdrop('#0E1116', '#11161C', .5, -.8, .8); pane = M.G('pane'); P = pane.obj; z = pane.n('SeparateXYZ', P).outputs[2]; run = pane.noise(pane.vec('MULTIPLY', P, (14, 1, 1.2)), 1.0, 4, .6); pane.set(Base_Color=(0, 0, 0, 1), Emission_Strength=.95, Emission_Color=pane.mix(pane.mul(pane.ramp(run, .42, .66), .35), pane.mix(pane.ramp(z, -.9, .9, smooth=True), M.srgb('#7F8A8C'), M.srgb('#BCC8CE')), M.srgb('#6E7678'))); S.card(1.06, 3.6, (-.50, 3.0, .25), pane.m); bar = M.plain('bar', '#0A0C10', .6); far = M.plain('gates', '#8C979A', 1, emit=.42)
    for x in (-1.03, -.68, -.33, .03): K.block('bar', (.034, .05, 3.8), (x, 2.8, .2), bar, bevel=0)
    for zz in (-1.0, -.42, .16, .74): K.block('bar', (1.1, .05, .026), (-.50, 2.8, zz), bar, bevel=0)
    K.block('wall', (1.04, .02, .30), (-.50, 2.96, -.12), far, bevel=0); [K.block('tower', (.07, .02, .42), (x, 2.95, -.08), far, bevel=0) for x in (-.86, -.54, -.22)]

def stroud():
    """Captain Dacre Stroud of the landship Foreclosure."""
    hm = M.hair('hair', .42, .06, .36, .35, grey=.80); hl = dict(front=.05, side=.004, burn=-.018, nape=-.060, soft=.010)
    f = person('stroud', dict(tone='#A87E68', deep='#963E30', lips='#83524A', red=.75, rough=.46, pores=1.3, fine=.8, spots=.25, stubble='#6A625A', mottled=.7, grime_amt=.12), eye='#4E6070', gaze=(-21, 7), yaw=26, pitch=6, roll=-1, shell=dict(white='#B2A89E', blood=.5, yellow=.35), iris=dict(pupil=.0015), lash=dict(up=.0048, low=.0025, n=(55, 25)), hair=hm, before=lambda f: f.paint('stub', H.scalp(f.b, **hl) * .5),
               brow=dict(shape=[(.0085, .0150, .0050), (.022, .0185, .0062), (.036, .0205, .0052), (.052, .0150, .0028)], n=620, length=.0135, messy=.45, lift=.5, r=.00006))
    rng = np.random.default_rng(9); d = H.scalp(f.b, **hl) * (f.b[:, 2] < .04); p, n, b = H.scatter(f, d, 700, rng); W = world(f); fl = lambda q, bx, t: W(np.tile([0, .45, -.9], (len(q), 1))); g = H.grow(f, p, n, b, fl, rng.uniform(.009, .017, 700), 8, .3, 0, .0012, .12, rng, .7); r2, _, _ = H.scatter(f, d, 20000, rng); curves('sides', H.children(g, p, 20000, rng, r2, .2, .0005, .0004, .3), .000042, .000025, hm); H.stubble(f, f.mask['stub'] * (f.b[:, 2] < -.02) * (np.abs(f.b[:, 0]) + 0 > 0), hm, 6000, (.0004, .0012), .00004, 4)
    moustache(f, hm)
    cl = M.cloth('capcloth', '#6C6F6B', weave=.9, weave_h=.00025, rough=.82, worn=.45, dirt=.75, dirt_col='#2A2620', fade='#96978F', stain=.7, sheen=.15, salt=.15); bd = M.cloth('capband', '#27325A', weave=1.6, weave_h=.0004, rough=.75, worn=.6, dirt=.4, fade='#7880A0', stain=.2); vz = M.leather('visor', '#0E0E10', .16, .35, .3, scale=.5, under='#4A4640'); brd = M.metal('braid', '#8C7B4C', .42, amt=.7); pp, dd, uu = peaked(f, cl, bd, vz, front=.050, back=.012, over=.026, rise=.050, tall=.020, droop=36, visor_len=.052, pipe=M.cloth('pipe', '#2E3C6C', worn=.5), cord=brd); en = M.plain('enamelb', '#22305A', .2, Coat_Weight=1.0); sil = M.metal('silver', '#A8A8A0', .28, amt=.45); authority_badge(f, pp + dd * .0045 + uu * .002, dd - uu * .42, uu, en, sil, 1.05)
    body, cb, _ = person_coat(f, 'stroud_coat', 0.0, 1.05, 1.08, cl, line=-.148, loose=.010, grow=.008, bend=160, big=.006, drop=36); bv = [body.bvh()]; Rr = collar('collar', [f.bvh, bv[0]], cl, stand=.026, fall=.024, flare=.10, spread=.003, gap=.008, open_=0, up=True, noise=.0016, seed=3, thick=.0034, centre=(0, .080, -.150), tilt=(0, -.32, 1), far=.13)[1]; V = Rr.shape[1]; cob = M.cloth('tab', '#2A376A', weave=.8, worn=.5, dirt=.3)
    for a, e in ((6, 25), (-26, -7)): T = Rr[a:e] if a > 0 else Rr[a:e]; T = T[:, int(V * .2):int(V * .82)].copy(); T += _n(T - np.array([0, .080, 0]) * [1, 1, 0] - T * [0, 0, 1]) * .0042; K.grid('tab', T, cob, thick=.0012); m = T[len(T) // 2, T.shape[1] // 2]; K.lathe('pip', [(.0001, .0030), (.0036, .0026), (.0052, .0008), (.0054, 0)], brd, 24, m + _n(m - np.array([0, .080, m[2]])) * .0016, _n(m - np.array([0, .080, m[2]])))
    placket([cb], cl, .006, .046, -.18, -.47, 5, lift=.003)
    for z in (-.215, -.275, -.335): q, _ = hit(cb, -.004, z); K.lathe('btn', [(.0001, .0048), (.0046, .0044), (.0080, .0018), (.0084, 0)], brd, 28, q + [0, -.0085, 0], (0, -1, .06))
    glove = M.leather('glove', '#8E887A', .62, .55, .9, scale=1.0, under='#5E564A'); h = K.hand('glove', glove, curl=(58, 88, 46), thumb=(36, 24, 34), fat=.0016, per=dict(index=(46, 80, 42))); gloveseams(h, glove); K.place(h, (.160, -.100, -.290), (-.22, -.08, -.97), (.90, .14, -.36)); K.lathe('gcuff', [(.034, .030), (.037, .031), (.044, .080), (.050, .120), (.046, .121), (.036, .06)], glove, 40, scale=(1, .85, 1)).matrix_world = h.matrix_world.copy(); sl = K.lathe('sleeve', [(.041, .085), (.052, .088), (.058, .22), (.04, .22)], cl, 40, scale=(1, .9, 1)); sl.matrix_world = h.matrix_world.copy(); cane = M.plain('cane', '#1A100A', .25, Coat_Weight=.6); M0 = h.matrix_world @ Matrix.Translation(Vector((0, .032, -.112))) @ Matrix.Rotation(math.pi, 4, 'Y')
    for o in (K.lathe('cane', [(.0080, -.40), (.0085, .052)], cane, 24, axis=(1, 0, 0)), K.lathe('knob', [(.0086, .050), (.0105, .052), (.0105, .062), (.0085, .064), (.0125, .072), (.0165, .084), (.0150, .098), (.0080, .106), (.0001, .108)], sil, 32, axis=(1, 0, 0))): o.matrix_world = M0 @ o.matrix_world
    fill(2.6); S.camera((.004, .0, -.040), 1.35, .475, yaw=0, fstop=2.4, focus=f.at(EYE * [-1, 1, 1])[0]); S.area((-.80, -.78, .34), (0, 0, 0), .10, 36, '#FFE7CC'); S.area((.8, .9, .45), (0, .05, 0), .25, 24, '#8FA8D8'); eyelight((-.45, -1.2, .02), .13, 6); S.ambient('#6A7890', .05)
    bridge(); return dict(centre=(.5, .42))

def gloveseams(h, mat):
    """Three raised points on the back of a glove and the creases over the knuckles."""
    me = h.data; n = len(me.vertices); v = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3).astype(float); sg = -1 if v[:, 0].min() < -.06 else 1; q = np.array([p.vertices[:] for p in me.polygons]); nn = normals(v, q); d = np.zeros(n); back = ss(-nn[:, 1], .1, .5)
    for x0, x1 in ((.020, .010), (-.001, -.004), (-.020, -.014)): xc = sg * np.interp(v[:, 2], [-.10, -.01], [x0, x1]); d += np.exp(-((v[:, 0] - xc) / .0011) ** 2) * ss(v[:, 2], -.092, -.080) * ss(-v[:, 2], .0, .016) * .0016 * back
    for z in (-.075, -.083, -.091, -.02, .0, .012): d -= np.exp(-((v[:, 2] - z - .004 * np.sin(v[:, 0] * 90)) / .0012) ** 2) * .0008 * back
    d += vnoise(v * [1, 1, 2.0], 60, 3, 3) * .0010; v = v + nn * d[:, None]; me.vertices.foreach_set('co', v.astype(np.float32).ravel()); me.update()

def moustache(f, mat, seed=6):
    rng = np.random.default_rng(seed); b = f.b; x = np.abs(b[:, 0]); lo, hi = np.interp(x, [0, .01, .02, .030, .036], [-.0605, -.0600, -.0625, -.0680, -.0715]), np.interp(x, [0, .01, .02, .030, .036], [-.0520, -.0505, -.0520, -.0580, -.0640]); d = ss(b[:, 2], lo - .0010, lo + .0015) * ss(-b[:, 2], -hi - .0010, -hi + .0015) * (x < .036) * (b[:, 1] < .0) * (.25 + .75 * ss(x, .0005, .004)); W = world(f)
    def make_(m): return H.scatter(f, d, m, rng)
    p, n, bb = make_(420); s = np.sign(bb[:, 0] + 1e-9); u = np.clip(np.abs(bb[:, 0]) / .034, 0, 1); L = .015 + .020 * u + .004 * rng.random(420)
    def fl(q, bx, t): z = -.55 * (1 - u) - .42 + (1.55 * u) * t ** 1.5; return W(np.stack([s * (.55 + .55 * u), -.10 + .28 * t * u - .0 * u, z], 1))
    g = H.grow(f, p, n, bb, fl, L, 14, .42, 0, .0022, .08, rng, .45, layer=.0040); r2, _, _ = make_(6500); curves('moustache', H.children(g, p, 6500, rng, r2, .45, .0007, .0005, .25), .000062, .000025, mat)

def bridge():
    backdrop('#141A26', '#0C1018', .6, -.8, .9); gl = M.G('beam'); P = gl.obj; x = gl.n('SeparateXYZ', P); a = gl.ramp(x.outputs[2], .10, .0); gl.set(Base_Color=(0, 0, 0, 1), Emission_Color=M.srgb('#A9BEE0'), Emission_Strength=1.1); gl.set(Alpha=gl.mul(gl.ramp(x.outputs[2], -.11, 0, smooth=True), gl.mul(gl.ramp(x.outputs[2], .11, 0, smooth=True), gl.ramp(x.outputs[0], -1.2, 1.4, .5, .05)))); c = S.card(3.4, .5, (.55, 3.6, .40), gl.m); c.rotation_euler = (0, rad(-32), 0); fr = M.plain('frame', '#07090D', .7)
    for xx in (-.95, .15, 1.25): K.block('mull', (.05, .06, 3), (xx, 2.4, 0), fr, bevel=0)
    K.block('sill', (5, .1, .6), (0, 2.4, -.72), fr, bevel=0); K.block('head', (5, .1, .4), (0, 2.4, .86), fr, bevel=0); lm = M.plain('lampc', '#BFD0F0', emit=12); wl = M.plain('lampw', '#FFB870', emit=8)
    for xx, z, m in ((-.62, -.28, lm), (-.70, -.28, lm), (.55, -.25, wl), (.92, -.31, lm), (1.1, -.30, lm)): S.card(.022, .022, (xx, 4, z), m)

def papers():
    """Forms and flag artwork, drawn by portraits_forms.py with the system python (Pillow)."""
    import subprocess, os
    d = os.path.join(S.WORK, 'forms'); src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'portraits_forms.py')
    if not os.path.exists(d + '/pennant.png') or os.path.getmtime(d + '/pennant.png') < os.path.getmtime(src): subprocess.check_call(['python3', src, d])
    return d

def form(path, at, w, yaw=0, roll=0, curl=.02, bow=.010, seed=1, name='form'):
    """A hung sheet: free lower edge curling towards the viewer, cockled by the damp. `at` is the middle of the top edge."""
    h = w * 1180 / 840; U, V = 30, 42; u, v = np.meshgrid(np.linspace(-.5, .5, U), np.linspace(0, 1, V), indexing='ij'); pt = np.stack([u * w, np.zeros_like(u), -v * h], -1); fl = pt.reshape(-1, 3); wob = (vnoise(fl, 14, seed, 2) * .0035).reshape(U, V) * np.minimum(1, v * 3); pt[:, :, 1] = -curl * v ** 2.4 - bow * np.cos(u * 3.1) * v + wob; pt[:, :, 2] += curl * .35 * v ** 3; R = np.array(Matrix.Rotation(rad(yaw), 3, 'Z') @ Matrix.Rotation(rad(roll), 3, 'Y')); P_ = pt.reshape(-1, 3) @ R.T + np.array(at); i = np.arange(U * V).reshape(U, V); q = np.stack([i[:-1, 1:], i[1:, 1:], i[1:, :-1], i[:-1, :-1]], -1).reshape(-1, 4); o = make(name, P_, q); uv = np.stack([u + .5, 1 - v], -1).reshape(-1, 2); l = o.data.uv_layers.new(name='UVMap'); li = np.empty(len(o.data.loops), np.int32); o.data.loops.foreach_get('vertex_index', li); l.data.foreach_set('uv', uv[li].astype(np.float32).ravel()); o.data.materials.append(M.image(f'{name}m', path, .75, .22, bump=.0012)); m = o.modifiers.new('s', 'SUBSURF'); m.levels = m.render_levels = 1
    blk = bpy.data.materials.get('clipm') or M.metal('clipm', '#1C1C1E', .35, amt=.4); R4 = Matrix(R.tolist()).to_4x4(); top = Matrix.Translation(Vector(at)) @ R4
    for x in (.03 * w,):
        b = make('clip', [(x - .010, -.0045, -.012), (x + .010, -.0045, -.012), (x + .010, .0045, -.012), (x - .010, .0045, -.012), (x - .010, -.0012, .006), (x + .010, -.0012, .006), (x + .010, .0012, .006), (x - .010, .0012, .006)], [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [2, 3, 7, 6], [1, 2, 6, 5], [0, 4, 7, 3]], False); b.data.materials.append(blk); b.matrix_world = top; K.tube('cl', [(x - .006, -.001, .005), (x - .005, -.003, .018), (x, -.0035, .022), (x + .005, -.003, .018), (x + .006, -.001, .005)], .0008, blk).matrix_world = top
    return o

def headset(f, mat, pad, mic, gap=.021):
    c = np.array([0, .078, .0]); pts = []
    for a in np.radians(np.linspace(-84, 84, 41)):
        d = np.array([math.sin(a), .10, math.cos(a)]); d /= np.linalg.norm(d); h = f.bvh0.ray_cast(Vector(c + d * .3), Vector(-d), .3); r = (np.array(h[0]) - c) @ d if h[0] is not None else .1; pts.append(c + d * (r + gap))
    pts = np.array(pts); pts = np.stack([np.convolve(np.pad(pts[:, k], 4, 'edge'), np.ones(9) / 9, 'valid') for k in range(3)], 1); out = _n(pts - c); T = np.gradient(pts, axis=0); side = _n(np.cross(T, out)); rigid(f, K.sweep('hband', pts, side, out, [(-.011, 0), (-.011, .0018), (.011, .0018), (.011, 0)], mat, False)); k = slice(9, 32); rigid(f, K.sweep('pad', pts[k] - out[k] * .001, side[k], out[k], [(-.0135, -.004), (-.0145, .002), (-.010, .0062), (.010, .0062), (.0145, .002), (.0135, -.004), (.008, -.0075), (-.008, -.0075)], pad, False))
    for s in (1, -1):
        h = f.bvh0.ray_cast(Vector((s * .3, .084, -.016)), Vector((-s, 0, 0)), .3); x = abs(h[0].x) if h[0] is not None else .09; at = (s * (x - .004), .084, -.016); ax = (s, .10, .02); rigid(f, K.lathe('cushion', [(.020, 0), (.033, -.001), (.037, .008), (.034, .016), (.020, .017)], pad, 48, at, ax, scale=(1, 1, 1))); rigid(f, K.lathe('cup', [(.0001, .036), (.016, .035), (.026, .030), (.031, .020), (.031, .014), (.02, .013)], mat, 48, at, ax)); rigid(f, K.lathe('cap', [(.0001, .040), (.008, .0395), (.0095, .034)], mic, 24, at, ax)); rigid(f, K.tube('yoke', [np.array(at) + [s * .022, 0, .034], np.array(at) + [s * .012, 0, .050], pts[-1 if s > 0 else 0] + [0, 0, .014]], .0024, mat))
    a0 = np.array([.104, .078, -.030]); path = [a0, a0 + [.008, -.030, -.022], a0 + [-.006, -.095, -.044], [.052, -.052, -.079], [.030, -.062, -.079]]; rigid(f, K.tube('boom', path, .0021, mat)); rigid(f, K.lathe('mic', [(.0001, -.014), (.0075, -.012), (.0090, 0), (.0075, .012), (.0001, .014)], mic, 24, (.026, -.063, -.079), (-1, -.1, 0)))

def dispatch():
    """Cordon Dispatch. Nobody has seen the face; the paperwork is in the way."""
    hm = M.hair('hair', .90, .25, .34, .25); hl = dict(front=.058, temple=.046, side=.004, burn=-.02, nape=-.066)
    f = person('dispatch', dict(tone='#8A634C', deep='#84402F', lips='#7E5046', red=.4, rough=.45, mottled=.5), eye='#3A2818', gaze=(-4, 8), yaw=6, pitch=-5, roll=5, shell=dict(white='#B0A69C', blood=.5), lash=dict(up=.0075, low=.0035), hair=hm, brow=dict(shape=[(.0100, .0180, .0034), (.022, .0218, .0042), (.036, .0235, .0034), (.050, .0185, .0016)], n=520, length=.0080, messy=.2, r=.00005))
    B = (.004, .172, .050); combed(f, B, hm, hl, 42000, 900, 5, .005, .0012, .24, .16, 420, clump=.62, spread=.0007); bun(f, np.array(B) + [0, .008, .006], (0.1, 1, .3), hm, .026, .019, 2600, wild=2.2)
    bk = M.plain('bakelite', '#15130F', .30, Coat_Weight=.4); headset(f, M.metal('hsm', '#4A4C4C', .4, amt=.6, paint='#3C3F40', chips=.7), M.leather('pad', '#2A1E18', .5, .7), bk)
    shirt = M.cloth('shirtc', '#37466F', weave=.8, worn=.5, dirt=.5, fade='#8088A0', stain=.3); body, cb, _ = person_coat(f, 'dispatch_coat', .6, .93, .93, shirt, line=-.150, loose=.010, grow=.012, bend=60, big=.007, drop=36); collar('collar', [body.bvh()], shirt, stand=.032, fall=.038, point=.026, flare=.2, spread=.008, gap=.009, open_=10, onto=cb, lie=.005)
    D = papers(); Y = -.098; wire = M.metal('wire', '#3A3A3A', .4); z = lambda x: .020 + .30 * (x + .02) ** 2 + .05 * x; K.tube('line', [(x, Y, z(x) + .0185) for x in np.linspace(-.4, .4, 25)], .0009, wire)
    for i, x, w, yw, rl, cu, y in ((2, -.158, .112, 9, -3.0, .020, -.004), (0, -.014, .128, -3, 2.4, .026, -.006), (4, .150, .108, -10, 4.0, .016, .004), (3, -.272, .11, -8, -6, .02, 0.0)): form(f'{D}/form{i}.png', (x, Y + y, z(x)), w, yw, rl, cu, seed=i + 2, name=f'form{i}')
    # desk lamp: dented cobalt shade, warm bulb
    sh = M.metal('shade', '#8A8A86', .4, amt=.5, paint='#2C3A66', chips=.55); Lp = Vector((-.150, -.135, .128)); ax = Vector((-.60, .10, .80)).normalized(); K.lathe('shade', [(.052, -.032), (.053, -.030), (.045, -.004), (.029, .018), (.016, .029), (.014, .048), (.0001, .050)], sh, 56, Lp, ax); K.lathe('shadein', [(.050, -.031), (.043, -.004), (.027, .016), (.0001, .024)], M.plain('white', '#C9B48C', .5, emit=.25), 48, Lp, ax); K.lathe('bulb', [(.0001, -.034), (.013, -.030), (.018, -.018), (.013, .0), (.009, .012)], M.plain('bulb', '#FFC98A', emit=26), 24, Lp, ax); K.tube('arm', [Lp + ax * .058, Lp + ax * .075 + Vector((-.01, .01, .02)), (-.24, -.10, .16), (-.34, -.08, -.2)], .005, sh)
    S.area(Lp - ax * .026, Lp - ax, .04, 1.5, '#FFC88C', spread=160); S.area((-.70, -.85, .72), (0, -.05, 0), .12, 17, '#FFDDB4'); S.area((.9, .55, .5), (0, .05, 0), .2, 16, '#9FB6E0'); S.ambient('#6A7896', .045)
    fill(2.0); S.camera((-.012, -.02, -.030), 1.35, .43, yaw=0, fstop=6.3, focus=(0, Y + .03, 0)); shelves(); return dict(centre=(.48, .45))

def shelves():
    backdrop('#15181C', '#1A1E24', .5, -.8, .9); rng = np.random.default_rng(4); st = M.metal('shelf', '#4A5054', .5, scale=.2); cols = [M.plain(f'stack{k}', c, .9) for k, c in enumerate(('#8E8468', '#6E6A5C', '#4C5878', '#7C6048', '#A09880'))]; S.area((-.8, .6, 1.2), (0, 1.9, .1), .5, 34, '#FFCB90')
    for z in np.arange(-.75, 1.0, .27):
        K.block('sh', (3.4, .3, .014), (0, 1.9, z), st, bevel=0); x = -1.6
        while x < 1.6: w = rng.uniform(.04, .16); h = rng.uniform(.06, .23); K.block('pp', (w * .94, .22, h), (x + w / 2, 1.9, z + h / 2 + .008), cols[rng.integers(0, 5)], rot=(0, rng.normal(0, 1.5), 0), bevel=0); x += w + (rng.uniform(.02, .16) if rng.random() < .25 else 0)
    for x in (-.95, .05, 1.0): K.block('up', (.03, .32, 3), (x, 1.88, 0), st, bevel=0)

def marshal():
    """The Marshal. Nobody in the company owns a picture that shows the face."""
    hm = M.hair('hair', .85, .2, .4, .3, grey=.12); hl = dict(front=.06, side=.004, nape=-.070, soft=.010); f = person('marshal', dict(tone='#8A6248', red=.3, rough=.5), yaw=-9, pitch=-2, roll=-2, lash=False, hair=hm, before=lambda f: f.paint('stub', H.scalp(f.b, **hl) * .6), fuzz=9000)
    rng = np.random.default_rng(9); d = H.scalp(f.b, **hl) * (f.b[:, 2] < .05); p, n, b = H.scatter(f, d, 900, rng); W = world(f); fl = lambda q, bx, t: W(np.tile([0, .18, -1.0], (len(q), 1))); g = H.grow(f, p, n, b, fl, rng.uniform(.018, .042, 900), 10, .35, 0, .0016, .25, rng, .55, curl=.002, curl_f=.7); r2, _, _ = H.scatter(f, d, 26000, rng); curves('nape', H.children(g, p, 26000, rng, r2, .5, .001, .0005, .3), .000045, .00002, hm)
    cl = M.cloth('capcloth', '#2E302E', weave=1.0, weave_h=.0003, rough=.9, worn=.45, dirt=.7, fade='#6E685A', stain=.6, sheen=.4, salt=.12); bd = M.leather('capband', '#2E2018', .5, .8); peaked(f, cl, bd, M.leather('visor', '#15100C', .4, .7), front=.046, back=.004, over=.012, rise=.066, tall=-.004, soft=.0105, crush=.020, visor_len=.045, pipe=None, gap=.007)
    R, D, up = K.ring([f.bvh0], (0, .082, .028), (0, .20, 1), 120, .0125, .2, 0, 360, smoothing=10); w = .010; lt = M.leather('gstrap', '#5A3C26', .5, .8); rigid(f, K.sweep('strap', R, up, D, [(-w, 0), (-w, .0020), (w, .0020), (w, 0)], lt)); br = M.metal('brass', '#8A6E40', .35, amt=.6); i = 60; q, dd = R[i + 4], D[i + 4]; t_ = _n(np.cross(dd, up))
    rigid(f, K.tube('buckle', [q + dd * .004 + up * a + t_ * b_ for a, b_ in ((-.013, -.009), (.013, -.009), (.013, .009), (-.013, .009))], .0015, br, cyclic=True)); rigid(f, K.tube('prong', [q + dd * .005 - t_ * .009, q + dd * .0055 + t_ * .009], .0011, br))
    coatm = M.cloth('greatcoat', '#3A3026', weave=.9, weave_h=.0003, rough=.86, worn=.45, dirt=.75, fade='#83765E', stain=.7, sheen=.3, salt=.16); body, cb, (v, q_, b0, _) = person_coat(f, 'marshal_coat', .3, 1.04, 1.05, coatm, line=-.145, loose=.016, grow=.016, bend=90, big=.012, drop=33, shrug=.006); tuckneck(bpy.data.objects['coat'], (0, .080, -.152), (0, -.32, 1), -.012); collar('collar', [f.bvh, body.bvh()], coatm, stand=.026, fall=.034, flare=.22, spread=.003, gap=.010, open_=18, up=True, skirt=.034, noise=.006, seed=14, thick=.0034, far=.15, centre=(0, .080, -.152), fold=.7); th = M.fuzz('thread', '#A89A7C')
    for pts in ([(0, -.175), (.002, -.28), (0, -.42)], [(-.17, -.215), (-.08, -.235), (0, -.240), (.08, -.235), (.17, -.215)]):
        P_ = [cb.ray_cast(Vector((x, .6, z)), Vector((0, -1, 0)))[0] for x, z in spline(pts, .004)]; P_ = np.array([a for a in P_ if a is not None]); [K.stitches('bs', P_ + [k, .0016, k * .5], th, .0036, .0016, out=(0, 1, 0)) for k in (-.004, .004)]
    cabin(br); S.camera((.0, .0, -.050), 1.35, .47, yaw=180, fstop=2.4, focus=(0, .18, 0)); S.area((.75, -.85, .42), (0, .05, -.04), .14, 60, '#FFE2BC'); S.area((-.9, -.6, .5), (0, .05, -.04), .2, 24, '#C8D2DC'); S.area((.75, 1.2, .9), (0, .1, -.1), .3, 3.6, '#B8C2CA'); S.ambient('#8A8674', .03); return dict(centre=(.5, .45), haze_amt=.08, glow=.26)

def cabin(br):
    """Driver's cab of a crawler from the inside: slit windscreen, levers, house flag."""
    g = M.G('outside'); z = g.n('SeparateXYZ', g.obj).outputs[2]; g.set(Base_Color=(0, 0, 0, 1), Emission_Strength=2.4, Emission_Color=g.mix(g.ramp(z, -.20, .03, smooth=True), M.srgb('#8A7658'), M.srgb('#CDBB9A'))); S.card(12, 6, (0, -7, .1), g.m, look=(0, 0, .1)); wr = M.plain('farwreck', '#8E7C62', 1.0, emit=.28); K.block('w', (1.4, .2, .22), (-1.1, -6, .02), wr, rot=(0, 5, 0), bevel=0); K.block('w', (.3, .2, .34), (-1.3, -6, .16), wr, rot=(0, 5, 0), bevel=0)
    pl = M.metal('cabplate', '#4A4440', .6, amt=.7, paint='#3A4A46', chips=.8, scale=.4); dk = M.metal('cabdark', '#3A3430', .6, amt=.8, scale=.4); K.block('top', (2.4, .05, .9), (0, -.80, .655), pl, rot=(12, 0, 0)); K.block('bot', (2.4, .05, .9), (0, -.80, -.60), pl, rot=(-10, 0, 0)); K.block('post', (.055, .07, .6), (.30, -.79, 0), dk); K.block('post', (.055, .07, .6), (-.46, -.79, 0), dk); K.block('lip', (2.4, .07, .022), (0, -.76, .198), dk); K.block('lip', (2.4, .07, .022), (0, -.76, -.152), dk)
    for x in np.arange(-.72, .75, .06): K.lathe('riv', [(.0001, .006), (.006, .005), (.009, 0)], dk, 12, (x, -.742, .245), (0, 1, .2)); K.lathe('riv', [(.0001, .006), (.006, .005), (.009, 0)], dk, 12, (x, -.742, -.20), (0, 1, -.2))
    for x, h, l in ((-.245, -.075, .03), (-.205, -.115, .02), (.255, -.10, -.03)): K.tube('lever', [(x - l, -.40, -.6), (x, -.36, h)], .0075, dk); K.lathe('knob', [(.0001, .030), (.012, .027), (.017, .016), (.014, .003), (.008, 0)], M.plain('knobm', '#1C1410', .3) if 'knobm' not in bpy.data.materials else bpy.data.materials['knobm'], 24, (x, -.36, h - .005), (0, .1, 1))
    for x, zz, r in ((-.30, .255, .035),): K.lathe('gr', [(r, 0), (r * 1.15, .01), (r * 1.1, .03), (r * .96, .03)], br, 40, (x, -.70, zz), (0, 1, -.2)); K.lathe('gd', [(.0001, .012), (r, .012)], M.plain('gdial', '#A08E64', .6, emit=.10), 40, (x, -.70, zz), (0, 1, -.2), 0)
    # the house flag hangs from the roof rail, light coming through it
    w, h = .30, .19; U, V = 60, 40; u, v = np.meshgrid(np.linspace(0, 1, U), np.linspace(0, 1, V), indexing='ij'); drop = u * w; y = -.46 + .018 * np.sin(v * 9 + u * 2.5) * (.3 + u) + .010 * np.sin(v * 17 + 1); P_ = np.stack([-.196 + .044 * (v - .5) * 2 * 1.55 + .006 * np.sin(u * 8), y, .185 - drop], -1); i = np.arange(U * V).reshape(U, V); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); o = make('pennant', P_.reshape(-1, 3), q); l = o.data.uv_layers.new(name='UVMap'); uv = np.stack([u, v], -1).reshape(-1, 2); li = np.empty(len(o.data.loops), np.int32); o.data.loops.foreach_get('vertex_index', li); l.data.foreach_set('uv', uv[li].astype(np.float32).ravel()); g = M.G('flagm'); t = g.n('TexImage'); t.image = bpy.data.images.load(papers() + '/pennant.png'); tr = g.n('BsdfTranslucent', t.outputs[0]); g.set(Base_Color=t.outputs[0], Roughness=.9, Normal=g.bump(g.noise(g.obj, 400, 3), .4, .0004)); m = g.n('MixShader', .55, g.b.outputs[0], tr.outputs[0]); m2 = g.n('MixShader', t.outputs[1], g.n('BsdfTransparent').outputs[0], m.outputs[0]); g.put(g.out.inputs[0], m2.outputs[0]); o.data.materials.append(g.m); K.tube('rail', [(-1, -.46, .190), (1, -.46, .190)], .004, dk); S.area((-.5, -1.1, .25), (-.2, -.4, .05), .25, 10, '#FFE0B4'); S.area((-.45, .35, .30), (-.2, -.46, .06), .12, 9, '#FFDDB0')

# ================================================================================================= nan
def nan():
    """Warden of Pilings, seventies. Knitted cap, oilskin, forty years of wind."""
    hm = M.hair('hair', .10, .1, .38, .3, grey=.8)
    f = person('nan', dict(tone='#93705A', deep='#7A4034', lips='#775249', red=.42, rough=.48, pores=1.3, fine=1.1, spots=.55, mottled=.9, grime_amt=.28, grime='#2A1C14', dust=.2), eye='#4E4636', gaze=(20, 1), yaw=-24, pitch=1, roll=1, shell=dict(white='#A79C90', blood=.6, yellow=.5), iris=dict(pupil=.0015), lash=dict(up=.0045, low=.0025, n=(45, 20)), hair=hm,
               brow=dict(shape=[(.010, .0150, .0040), (.022, .0185, .0050), (.036, .0200, .0042), (.050, .0150, .002)], n=430, length=.0105, messy=.45, lift=.35, r=.00006))
    wool, fz = M.fuzz('wool', '#3C4A48'), M.fuzz('woolfuzz', '#6A7674'); rim = lambda a: np.interp(a, [0, 40, 75, 100, 130, 180], [.046, .038, .012, .004, -.004, -.012]); G = cap_grid(f, rim, slack=.016, back=.014, gap=.005, top=80)
    pos0 = K.grid_pos(G); tr = lambda pos: (lambda u, v: ((lambda p, n: (f.at(p), n @ f.pose_m[0].T))(*pos(u, v)))); rigid(f, K.grid('capliner', G - 0, M.plain('liner', '#15191A', .95), closed=True, thick=0, sub=0)); K.knit('cap', tr(pos0), 128, 46, wool, r=.00125, rib=2, depth=.85, fuzz=26000, fuzz_mat=fz, seed=3)
    B = G[:, :13].copy(); N = _n(np.cross(np.roll(B, -1, 0) - np.roll(B, 1, 0), np.gradient(B, axis=1))); k = np.linspace(0, 1, 13)[None, :, None]; B = B + N * (.0055 + .0015 * np.sin(k * 3.1)) + np.array([0, 0, -.003]); B += N * (vnoise(B.reshape(-1, 3), 25, 4, 2) * .0015).reshape(B.shape[0], 13, 1); rigid(f, K.grid('brimliner', B - N * .001, M.plain('liner2', '#15191A', .95), closed=True, thick=0, sub=0)); K.knit('brim', tr(K.grid_pos(B)), 118, 14, wool, r=.0014, rib=2, depth=.95, fuzz=16000, fuzz_mat=fz, seed=8)
    # grey wisps escaping at the temples and over the ears
    rng = np.random.default_rng(4); b = f.b; d = H.scalp(b, front=.07, side=-.004, burn=-.020, rng=rng) * (b[:, 2] < .030) * (b[:, 1] > .015) * (b[:, 1] < .16); p, n, bb = H.scatter(f, d, 260, rng); R = f.pose_m[0]
    fl = lambda q, bx, t: _n(np.stack([np.sign(bx[:, 0]) * .12, .55 - 1.0 * (bx[:, 1] > .05) * 0 + 0 * bx[:, 1], -.9 - 0 * bx[:, 0]], 1)) @ R.T; g = H.grow(f, p, n, bb, fl, rng.uniform(.022, .055, 260), P=12, lift=.35, wander=.35, rng=rng, curl=.0025, curl_f=.8); r2, _, _ = H.scatter(f, d, 5200, rng); curves('wisps', H.children(g, p, 5200, rng, r2, clump=.45, frizz=.0016, spread=.0005, trim=.5), .000034, .000012, hm)
    # jersey with a rolled neck, then the oilskin
    body = K.Body(.5, .96, 1.0, drop=36, shrug=.006); bv = [body.bvh()]; Rn, Dn, up = K.ring(bv, (0, .082, -.128), (0, -.30, 1), 96, .007, .12); t = np.linspace(0, 1, 26); prof = [(.006 + .016 * math.sin(math.pi * x) ** .7 + .006 * x, -.030 + .062 * x) for x in t]; J = np.stack([Rn + Dn * a + up * z for a, z in prof], 1); J += (Dn[:, None] * (vnoise(J.reshape(-1, 3), 30, 9, 2) * .004).reshape(96, 26, 1)); K.grid('rollin', J - Dn[:, None] * .0025, M.plain('liner3', '#1A1512', .95), closed=True, thick=0, sub=0); K.knit('roll', K.grid_pos(J), 92, 20, M.fuzz('wool2', '#5E5344'), r=.0015, rib=2, depth=1.0, fuzz=22000, fuzz_mat=M.fuzz('wool2f', '#8A7C68'), seed=5)
    oil = M.cloth('oilskin', '#6E5A2E', weave_h=.00008, rough=.52, worn=.75, dirt=.75, dirt_col='#14100A', fade='#A48E62', stain=.75, sheen=0, wax=1.0, salt=.35, folds=.35, coat=.15)
    v, q, b0 = K.coat(body, lambda b: necksel(b, -.46, -.150), loose=.013, key='nan_coat', grow=.016, frames=36, bend=160, tension=45, mass=.5, pin=neckpin(-.150, .35), big=.012); v = K.smooth(v, q, 5, .5); K.cloth_object('coat', v, q, oil, .002, 1); cb = [BVHTree.FromPolygons(v.tolist(), q.tolist())]
    cord = M.cloth('cord', '#3A3024', weave=2.6, weave_h=.0008, rough=.9, worn=.8, dirt=.6, fade='#7A6A50', stain=.4, twill=True, sheen=.6); collar('collar', bv, cord, stand=.036, fall=.044, point=.026, flare=.30, spread=.012, gap=.016, open_=9, noise=.0050, seed=5, front_open=.004, onto=cb[0])
    plait(f, None, [(-.070, .070, -.050), (-.078, .058, -.085), (-.086, .034, -.125), (-.092, .000, -.165), (-.088, -.030, -.215), (-.084, -.044, -.275)], M.hair('plaithair', .55, .1, .4, .4, grey=.45), .0100, .005, tie=M.leather('tie', '#4A3020'))
    shirtfront(bv[0], M.cloth('jersey', '#5E5344', weave=2.4, weave_h=.0009, rough=.95, worn=.5, dirt=.4, sheen=.4, twill=True), lift=.010); placket(cb, oil, x=-.006, w=.030, z0=-.178, z1=-.44, seed=2); brass = M.metal('brass', '#8A6A3A', .42, amt=.8)
    for z in (-.235, -.315): clasp(cb, (-.010, z), brass)
    fill(3.2); S.camera((0, .0, -.052), 1.35, .435, yaw=0, fstop=2.2, focus=f.at(EYE * [-1, 1, 1])[0]); S.area((-.90, -.72, .60), (0, 0, 0), .10, 34, '#FFE7CC'); S.area((.75, 1.0, .35), (0, .05, -.05), .35, 11, '#9DB2CF'); eyelight((-.30, -1.2, .28), .12, 5); S.ambient('#6E7C90', .06)
    pilings(); return dict(centre=(.5, .42))

def placket(bv, mat, x=0.0, w=.032, z0=-.19, z1=-.45, seed=1, lift=.004, n=60):
    zs = np.linspace(z0, z1, n); rows = []
    for k in np.linspace(-w / 2, w / 2, 7):
        r = []
        for z in zs: p, _ = hit(bv[0], x + k, z); r.append(p if p is not None else (r[-1] if r else np.array([x + k, 0, z])))
        rows.append(r)
    Pt = np.array(rows).transpose(1, 0, 2); Pt = (np.roll(Pt, 1, 0) + Pt * 2 + np.roll(Pt, -1, 0)) / 4 if False else Pt; Pt[:, :, 1] -= lift + .0015 * vnoise(Pt.reshape(-1, 3), 60, seed, 2).reshape(Pt.shape[:2]); K.grid('placket', Pt[:, ::-1], mat, thick=.003); th = bpy.data.materials.get('thread') or M.fuzz('thread', '#8E8268')
    for c in (1, 5): K.stitches('st', Pt[:, c] + [0, -.0026, 0], th, out=(0, -1, 0))
    return Pt

def clasp(bv, at, mat):
    """Oilskin hook and eye."""
    p, n = hit(bv[0], *at); p = p + np.array([0, -.0115, 0]); K.lathe('eye', [(.0052, -.0012), (.0075, -.0012), (.0082, 0), (.0075, .0012), (.0052, .0012), (.0046, 0), (.0052, -.0012)], mat, 32, p + [.012, 0, 0], (0, -1, .1)); K.tube('hook', [p + [-.016, .002, 0], p + [-.006, -.003, .0005], p + [.006, -.0035, 0], p + [.0125, -.002, 0], p + [.0130, .002, 0]], .0014, mat); K.block('plate', (.016, .002, .011), p + [-.016, .002, 0], mat, bevel=.0006)

def pilings():
    """Out-of-focus stilt town against a dust sky."""
    backdrop('#B29C7C', '#4A545E', .62, -.7, .9); wood = M.plain('farwood', '#2A231C', .95); rng = np.random.default_rng(6); lamp = M.plain('lampwin', '#FFB566', emit=9)
    for k in range(10): x = -1.5 + k * .33 + rng.normal(0, .07); y = rng.uniform(2.6, 4.2); K.tube('pile', [(x, y, -2), (x + rng.normal(0, .04), y, .02 + rng.uniform(-.2, .25))], .030, wood)
    for x, zz, w in ((-.82, .20, .55), (.66, .26, .62), (1.35, .12, .4)): K.block('hut', (w, .4, .30), (x, 3.2, zz), wood, bevel=0); K.block('roof', (w * 1.2, .5, .03), (x, 3.2, zz + .19), wood, rot=(0, 11, 0), bevel=0); S.card(.05, .07, (x - .12, 2.98, zz), lamp)

def plait(f, root, path, mat, r=.0105, r1=.005, n=2600, seed=3, tie=None):
    """A three-strand plait following a path, thinning to the tip, with strays."""
    p = spline(path, .002); N = len(p); t = np.linspace(0, 1, N); T = _n(np.gradient(p, axis=0)); side = _n(np.cross(T, [0, -1, 0.15])); out_ = np.cross(side, T); rng = np.random.default_rng(seed); rr = r + (r1 - r) * t; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; res = []
    for k in range(3):
        a = L / (r * 4.4) * 2 * np.pi + k * 2 * np.pi / 3; c = p + side * (np.sin(a) * rr * .95)[:, None] + out_ * (np.sin(2 * a) * rr * .42)[:, None]; m = n // 3; q = rng.random(m) ** .5; ph = rng.uniform(0, 6.28, m); tw = rng.normal(0, .6, m); off = (side[None] * (np.cos(ph[:, None] + tw[:, None] * t[None]) * q[:, None] * rr[None] * .62)[..., None] + out_[None] * (np.sin(ph[:, None] + tw[:, None] * t[None]) * q[:, None] * rr[None] * .62)[..., None]); s = c[None] + off + np.cumsum(rng.normal(0, .00010, (m, N, 3)), 1) * .8; res.append(s)
    curves('plait', np.vstack(res), .00004, .00002, mat); m = 220; i = rng.integers(0, N - 1, m); d = _n(rng.normal(0, 1, (m, 3)) + T[i] * 1.2); ln = rng.uniform(.006, .022, m); u = np.linspace(0, 1, 7); base = p[i] + out_[i] * rr[i][:, None] * .6; curves('strays', base[:, None] + d[:, None] * (ln[:, None] * u)[..., None] + np.array([0, 0, -1]) * ((ln[:, None] * u ** 2) * .5)[..., None], .000035, .00001, mat)
    if tie: i = int(N * .93); K.lathe('tie', [(rr[i] * .9, -.005), (rr[i] * 1.15, -.004), (rr[i] * 1.2, 0), (rr[i] * 1.15, .004), (rr[i] * .9, .005)], tie, 24, p[i], T[i])

SCENE = dict(marshal=marshal, oda=oda, jory=jory, brakka=brakka, ilse=ilse, nan=nan, lyle=lyle, stroud=stroud, dispatch=dispatch)
CROP = dict(marshal=(140, 110, 480), dispatch=(150, 100, 460), nan=(170, 110, 420), oda=(170, 110, 420), jory=(170, 110, 420), brakka=(170, 110, 420), ilse=(170, 110, 420), lyle=(150, 110, 420), stroud=(170, 70, 440))
SPOT = dict(jory=[(377, 386, 7, .52, (1.0, .66, .50))])
