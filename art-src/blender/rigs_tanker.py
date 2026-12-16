"""Freehold water tanker: an oval riveted tank off some older lorry, on six tired wheels. Every valve is padlocked or tied shut, because it is carrying a town's week."""
from gritkit import *
from rigs_kit import _boat

X0, X1, RY, RZ, ZC = -1.60, 0.50, 0.560, 0.440, 0.985
LAPS = [X0, X0 + 0.50, X0 + 1.02, X0 + 1.56, X1]
DENTS = [(-0.15, 62, 0.034, 0.20), (-1.05, -58, 0.040, 0.24), (-1.36, 35, 0.020, 0.14), (0.28, -40, 0.026, 0.17), (-0.62, -88, 0.030, 0.22), (-0.80, 80, 0.028, 0.18)]
def skin(x, deg, off=0.0, dented=True):
    """Point on the tank's skin. deg: angle off the top, + to port."""
    a = D(deg); i = sum(1 for e in LAPS[1:-1] if x > e); d = off + (0.007 if i % 2 else 0.0)
    if dented:
        d += 0.0065 * mnoise.noise(Vector((x * 2.6, a * 1.7, 2.0)))
        for dx, da, dep, rad in DENTS: q = math.hypot(x - dx, D(deg - da) * 0.5) / rad; d -= dep * max(0, 1 - q * q) ** 2
    return Vector((x, (RY + d) * math.sin(a), ZC + (RZ + d) * math.cos(a)))
def shell_(xa, xb, off, m, parent, a0=-180, a1=180, nx=14, na=84, tint=0.5, thick=0.0):
    v = [skin(xa + (xb - xa) * i / nx, a0 + (a1 - a0) * j / na, off) for i in range(nx + 1) for j in range(na + 1)]
    if a1 - a0 >= 360:
        for i in range(nx + 1): v[i * (na + 1) + na] = v[i * (na + 1)].copy()
    q = lambda i, j: i * (na + 1) + j; o = tag(mesh(v, [(q(i, j), q(i, j + 1), q(i + 1, j + 1), q(i + 1, j)) for i in range(nx) for j in range(na)], m, parent), tint=tint)
    if thick: o.modifiers.new('s', 'SOLIDIFY').thickness = thick
    return o
def wet(kind, x, w, a0, a1, parent): return stain_patch(kind, lambda u, v: skin(x + (v - 0.5) * w, a0 + (a1 - a0) * u, 0.0065), parent, N=18)

def gate(y, z, parent, r=0.032, L=0.15, wheel=0.052, m=None, cap=True):
    """Outlet with a gate valve: flange, body, spindle and wheel."""
    g = root('gate'); g.parent = parent; g.location = (X0 - 0.085, y, z); cyl(r, L, (-L / 2, 0, 0), M.oxide, g, 'X', n=16, bevel=0.003)
    for x in (-0.02, -L): cyl(r * 1.55, 0.014, (x, 0, 0), M.dark, g, 'X', n=18, bevel=0.003)
    bolts([(-0.032, r * 1.25 * math.cos(D(a)), r * 1.25 * math.sin(D(a))) for a in range(0, 360, 60)], M.steel, g, r=0.007, h=0.012, axis='X', n=6); box((0.055, 0.055, 0.060), (-L * 0.52, 0, 0.028), M.brass, g, bevel=0.008); rod([(-L * 0.52, 0, 0.05), (-L * 0.52, 0, 0.125)], 0.008, M.steel, g); handwheel((-L * 0.52, 0, 0.120), wheel, g, m or M.red, 'Z', rot=RNG.uniform(0, 90)); cyl(r * 0.85, 0.008, (-L - 0.010, 0, 0), M.brass if cap else M.gap, g, 'X', n=14, bevel=0); return g

def build(deployed=False):
    h = root('hull'); r = 0.285; WT = grit.paint('g_watertank', '#4A615F', fail=0.62, rust=0.85, soot=0.60, salt=0.35, fade=0.45, bleach='#8E968A')
    # frame, axles, wheels
    for s in (-1, 1): box((3.28, 0.050, 0.095), (0.0, s * 0.245, 0.445), M.rust2, h, bevel=0.005); many([((0.11, 0.025, 0.030), (x, s * 0.60, 0.37), (0, 0, 0)) for x in (-1.02,)] + [((0.60, 0.030, 0.022), (-1.02, s * 0.36, 0.33 + i * 0.016), (0, 0, 0)) for i in range(4)], M.dark, h)
    for x in (1.12, -0.72, -1.32): cyl(0.035, 1.10, (x, 0, r), M.dark, h, 'Y', n=14); [ball(0.10, (x, 0, r), M.dark, h, scale=(1, 1.1, 1), n=16) for _ in (0,) if x < 0]
    for s in (-1, 1):
        wheel_tyre(r, 0.17, (1.12, s * 0.60, r), h, hubm=M.cream, side=s, dish=0.30, worn=0.7)
        for x in (-0.72, -1.32): wheel_tyre(r * RNG.uniform(0.985, 1.0), 0.155, (x, s * 0.665, r), h, hubm=M.oxide if (x < -1) ^ (s > 0) else M.rust2, side=s, dish=0.25, worn=0.45); wheel_tyre(r, 0.15, (x, s * 0.485, r), h, hubm=M.oxide, side=s, dish=0.1, worn=0.4)
    # cradles and the tank itself: four lapped strakes, one of them a red-lead replacement
    for x in (-1.40, -0.84, -0.30, 0.24): box((0.055, 0.92, 0.20), (x, 0, 0.555), M.rust2, h, bevel=0.005); many([((0.045, 0.030, 0.15), (x, s * 0.50, 0.66), (s * -24, 0, 0)) for s in (-1, 1)], M.rust2, h, bevel=0.003)
    for i, (m, q) in enumerate(((WT, 0.50), (WT, 0.64), (M.rust2, 0.60), (WT, 0.43))): shell_(LAPS[i] - (0.012 if i % 2 else 0), LAPS[i + 1] + (0.012 if i % 2 else 0), 0.0, m, h, tint=q)
    for sd, x in ((-1, X0), (1, X1)):       # dished heads, welded and rusting round the rim
        v, f = [], []; N, K_ = 56, 10
        for i in range(K_ + 1):
            t = i / K_; e = math.cos(t * math.pi / 2) ** 0.55 if t < 1 else 0.0; dx = 0.075 * math.sin(t * math.pi / 2)
            for j in range(N): a = 360 * j / N; p = skin(x, a, 0.0, False); n = 0.008 * mnoise.noise(Vector((p.y * 3 * e, p.z * 3 * e, sd * 4))); v.append((x + sd * (dx + n), p.y * max(0.002, e), ZC + (p.z - ZC) * max(0.002, e)))
        f = [(i * N + j, i * N + (j + 1) % N, (i + 1) * N + (j + 1) % N, (i + 1) * N + j) for i in range(K_) for j in range(N)]; o = mesh(v, f, WT, h); bm_fix(o); tag(o, tint=0.42); tube([tuple(skin(x + sd * 0.004, a, 0.002)) for a in range(0, 361, 6)], 0.011, M.oxide, h)
    riv = []
    for k_, e in enumerate(LAPS[1:-1]): riv += [skin(e + d, a, 0.011) for d in (-0.030, 0.030) for a in range(-114, 115, 5)]
    riv += [skin(e + d, a, 0.008) for e, d in ((X0, 0.035), (X1, -0.035)) for a in range(-114, 115, 5)]
    for ang, (i0, i1) in ((34, (0, 2)), (-28, (1, 3)), (46, (2, 4)), (-40, (3, 4)), (-36, (0, 1))): xa, xb = LAPS[i0] + 0.02, LAPS[i1] - 0.02; riv += [skin(xa + (xb - xa) * i / (n - 1), ang + da, 0.010) for n in [max(3, int((xb - xa) / 0.050))] for i in range(n) for da in (0.0,)]
    studs(riv, WT, h, 0.0086)
    for x, a, w, hh, m in ((-0.98, -52, 0.22, 26, 'oxide'), (0.20, 66, 0.20, 22, 'rust'), (-1.38, 66, 0.15, 18, 'rust2')): shell_(x - w / 2, x + w / 2, 0.012, getattr(M, m), h, a - hh / 2, a + hh / 2, 6, 8, 0.5, 0.010); studs([skin(x + sx * w * 0.44, a + sy * hh * 0.44 * q, 0.020) for sx in (-1, 1) for sy in (-1, 1) for q in (0.35, 1)] + [skin(x, a + sy * hh * 0.44, 0.020) for sy in (-1, 1)], M.steel, h, 0.0085)
    # stains first, then the Freehold mark, then rust bleeding over it
    for k_, x, w, a0, a1 in (('lime', -1.16, 0.34, 14, 96), ('lime', -1.10, 0.30, -14, -100), ('lime', 0.10, 0.32, 14, 92), ('run', -0.30, 0.40, 12, 104), ('run', 0.16, 0.30, -14, -98), ('run', -1.44, 0.24, -10, -104), ('bleed', -0.60, 0.20, 36, 100), ('bleed', -0.10, 0.22, -30, -100), ('bleed', -1.38, 0.20, 40, 105), ('lime', -0.52, 0.24, -16, -90)): wet(k_, x, w, a0, a1, h)
    for s in (-1, 1):
        cx, ca = -0.53, 50
        def place(u, v, s=s): return skin(cx - s * u, s * (ca - math.degrees(v / 0.50)), 0.0075)
        decal(_boat, 0.60, grit.paint('g_boat', '#B8AE98', fail=0.45, rust=0.35, soot=0.30, salt=0, dent=0), h, place, 110, 0.15)
    for k_, x, w, a0, a1 in (('bleed', -0.66, 0.14, 30, 88), ('run', -0.42, 0.16, 24, 96), ('bleed', -0.40, 0.14, -28, -92), ('run', -0.68, 0.14, -22, -90)): wet(k_, x, w, a0, a1, h)
    # walkway on top: two planks and a run of dented tread plate, handrail bent where something hit it
    zt = ZC + RZ
    for x in (-1.42, -1.00, -0.55, -0.12, 0.34): many([((0.022, 0.40, 0.020), (x, 0, zt + 0.018), (0, 0, 0))], M.steel, h); rod([(x, 0.19, zt + 0.02), (x, 0.25, zt - 0.05)], 0.008, M.steel, h); rod([(x, -0.19, zt + 0.02), (x, -0.25, zt - 0.05)], 0.008, M.steel, h)
    many([((1.02, 0.092, 0.018), (-0.04 + RNG.uniform(-.02, .02), y, zt + 0.038), (RNG.uniform(-1.5, 1.5), 0, RNG.uniform(-0.5, 0.5))) for y in (-0.15, -0.052, 0.048)], M.wood, h, bevel=0.003); o = plate((0.92, 0.32, 0.010), (-1.04, 0, zt + 0.036), M.steel, h, amp=0.016, tint=0.44)
    many([((0.028, 0.006, 0.005), (-1.46 + i * 0.044 + (j % 2) * 0.022, -0.135 + j * 0.030, zt + 0.0445), (0, 0, 45 if (i + j) % 2 else -45)) for i in range(20) for j in range(10)], M.steel, h); stain('wear', (-1.02, 0.0, zt + 0.052), 0.30, 0.80, h); stain('oil', (-0.72, 0.08, zt + 0.053), 0.18, 0.26, h)
    rail = [(-1.44, 0.235, 0.205), (-1.02, 0.235, 0.215), (-0.60, 0.240, 0.185), (-0.34, 0.285, 0.130), (-0.08, 0.245, 0.195), (0.34, 0.235, 0.210)]; rod([(-1.44, 0.235, zt - 0.02)] + [(x, y, zt + z) for x, y, z in rail] + [(0.34, 0.235, zt - 0.02)], 0.0085, M.steel, h); rod([(x, y, zt + z * 0.52) for x, y, z in rail], 0.0055, M.steel, h); [rod([(x, 0.225, zt - 0.02), (x, y, zt + z)], 0.0075, M.steel, h) for x, y, z in rail[1:-1]]
    # manholes: dogged lids with a chain and padlock over them
    for x, q in ((-0.28 - 0.98, 0.0), (0.30 - 0.50, 0.0)):
        z = zt + 0.050; lathe([(0.135, -0.05), (0.135, 0.010), (0.155, 0.012), (0.155, 0.026), (0.140, 0.030), (0.110, 0.046), (0.001, 0.056)], M.rust if x < -0.6 else M.oxide, h, (x, 0, z), n=34); bolts([(x + 0.145 * math.cos(D(a)), 0.145 * math.sin(D(a)), z + 0.030) for a in range(0, 360, 36)], M.steel, h, r=0.010, h=0.016, n=6); handwheel((x, 0, z + 0.082), 0.062, h, M.steel, spokes=4, rot=20); chain((x - 0.02, -0.165, z + 0.020), (x + 0.03, 0.165, z + 0.020), h, -0.052, r=0.0062, link=0.040); box((0.030, 0.016, 0.036), (x + 0.055, -0.150, z + 0.036), M.brass, h, rot=(60, 0, 20), bevel=0.004); stain('oil', (x, 0.0, z + 0.0), 0.36, 0.40, h)
    # lookout on the tank, boathook across the knees, rug under him
    tag(tarp((0.30, 0.34, 0.030), (0.33, 0.02, zt + 0.046), h, cloth('brick'), seed=6, folds=1.5), True); human((0.28, 0.02, zt + 0.085), h, 'navy', ('brim', 'brown'), 18, 'lap', 1, legs='grey'); tag(tube([(0.12, -0.42, zt + 0.13), (0.45, 0.44, zt + 0.15)], 0.0075, M.wood, h), True)
    # ------------------------------------------------ cab: off-white lorry front, flat wings, one green door, plate over half the glass
    prism([(0.60, 0.50), (1.08, 0.50), (1.08, 0.88), (1.02, 1.215), (0.60, 1.225)], 0.96, (0, 0, 0), M.cream, h, axis='Y', bevel=0.010); plate((0.50, 1.00, 0.014), (0.815, 0, 1.232), M.cream, h, rot=(0, 0.8, 0), tint=0.60, rivets=0.10); rod([(0.57, -0.50, 1.224), (1.065, -0.50, 1.218), (1.065, 0.50, 1.218), (0.57, 0.50, 1.224)], 0.007, M.dark, h); stain('wear', (0.80, 0.18, 1.2465), 0.36, 0.34, h); stain('oil', (0.70, -0.30, 1.2465), 0.24, 0.26, h)
    for y, sh in ((0.225, None), (-0.225, M.rust2)): pane((1.054, y, 1.045), 0.36, 0.230, h, (0, 79.5, 0), shut=sh)
    plate((0.17, 0.42, 0.010), (1.14, 0.225, 1.215), M.rust2, h, rot=(0, 16, 0), amp=0.01); [rod([(1.06, y, 1.12), (1.20, y, 1.19)], 0.005, M.steel, h) for y in (0.03, 0.42)]       # sun and shrapnel visor
    for s in (-1, 1):
        plate((0.42, 0.54, 0.014), (0.84, s * 0.487, 0.765), M.teal if s > 0 else M.cream, h, rot=(90 * s, 0, 0), tint=0.55, amp=0.012); pane((0.84, s * 0.488, 1.080), 0.28, 0.19, h, (90, 0, 90) if s > 0 else (90, 180, 90), shut=M.rust if s < 0 else None); rod([(0.69, s * 0.500, 0.83), (0.69, s * 0.518, 0.83), (0.76, s * 0.518, 0.83), (0.76, s * 0.500, 0.83)], 0.005, M.steel, h); many([((0.022, 0.018, 0.06), (1.055, s * 0.492, z), (0, 0, 0)) for z in (0.62, 0.92)], M.dark, h, bevel=0.003); stain_patch('bleed', lambda u, v, s=s: (0.70 + v * 0.30, s * 0.4995, 0.94 - u * 0.36), h)
        rod([(1.05, s * 0.49, 0.93), (1.16, s * 0.66, 0.97), (1.16, s * 0.66, 1.13)], 0.006, M.steel, h); tag(box((0.010, 0.075, 0.125), (1.162, s * 0.668, 1.09), M.dark, h, bevel=0.003), tint=0.6)
    stencil('3', 0.20, (0.92, -0.485 + 0.80, 1.2425), M.markink, h, rot=(0, 0, -90), bold=0.003)
    # bonnet, radiator behind bars, wings beaten flat
    prism([(1.08, 0.47), (1.66, 0.47), (1.66, 0.80), (1.60, 0.845), (1.08, 0.885)], 0.50, (0, 0, 0), M.cream, h, axis='Y', bevel=0.012); seam((1.08, 0, 0.890), (1.60, 0, 0.850), h, 0.010)
    for s in (-1, 1):
        many([((0.030, 0.008, 0.16), (1.18 + i * 0.048, s * 0.252, 0.685), (0, 14, 0)) for i in range(8)], M.gap, h); plate((0.34, 0.16, 0.010), (1.36, s * 0.135, 0.876), M.rust if s < 0 else M.cream, h, rot=(0, 4.2, 0), rivets=0.07, amp=0.006, tint=0.52); rod([(1.14, s * 0.255, 0.80), (1.56, s * 0.258, 0.775)], 0.005, M.steel, h)
        w = root('wing'); w.parent = h; w.location = (0, s * 0.605, 0); wm = M.cream if s > 0 else M.rust; plate((0.46, 0.235, 0.014), (1.14, 0, 0.632), wm, w, rot=(0, 1, 0), amp=0.014, tint=0.50, rivets=0.11); plate((0.23, 0.232, 0.014), (1.455, 0, 0.565), wm, w, rot=(0, 38, 0), amp=0.014, tint=0.46); plate((0.27, 0.232, 0.014), (0.82, 0, 0.555), wm, w, rot=(0, -38, 0), amp=0.016, tint=0.46); box((0.64, 0.010, 0.030), (1.14, s * 0.116, 0.618), wm, w, bevel=0.002)
        plate((0.22, 0.20, 0.016), (0.62, s * 0.600, 0.455), M.steel, h, amp=0.010)      # cab step
        plate((1.26, 0.270, 0.014), (-1.02, s * 0.635, 0.622), M.rust if s < 0 else M.rust2, h, rivets=0.12, amp=0.016, tint=0.46); plate((0.18, 0.265, 0.012), (-1.715, s * 0.632, 0.555), M.rubber, h, rot=(0, -66, 0), amp=0.02); plate((0.16, 0.265, 0.012), (-0.335, s * 0.632, 0.565), M.rust2, h, rot=(0, 46, 0), amp=0.015)
    cyl(0.030, 0.03, (1.62, 0, 0.862), M.brass, h, n=14, bevel=0.004); box((0.030, 0.42, 0.29), (1.665, 0, 0.645), M.gap, h, bevel=0); many([((0.014, 0.011, 0.31), (1.690, -0.20 + i * 0.040, 0.645), (RNG.uniform(-2, 2), 0, 0)) for i in range(11)] + [((0.016, 0.45, 0.014), (1.690, 0, z), (0, 0, 0)) for z in (0.50, 0.79)], M.steel, h)
    prism([(0, 0), (0.05, 0), (0.05, 0.11), (0, 0.11), (0.0, 0.095), (0.035, 0.095), (0.035, 0.015), (0, 0.015)], 1.34, (1.715, 0, 0.385), M.rust2, h, axis='Y', bevel=0.003); bolts([(1.768, y, 0.44) for y in (-0.60, -0.30, 0.30, 0.60)], M.steel, h, r=0.012, h=0.016, axis='X', n=6); [torus(0.040, 0.011, (1.765, s * 0.22, 0.42), M.steel, h, 'Y', n=14, seg=6) for s in (-1, 1)]; cable([(1.765, -0.22, 0.42), (1.80, -0.05, 0.36), (1.78, 0.22, 0.42)], 0.011, M.steel, h)
    lamps = [(1.62, 0.47, 0.690), (1.62, -0.47, 0.690)]
    for x, y, z in lamps: lamp((x - 0.02, y, z), 0.050, h, m=M.dark); rod([(1.58, y * 0.6, z - 0.05), (1.58, y, z - 0.05)], 0.010, M.dark, h)
    # exhaust up the back of the cab, and what it has done to the tank
    exhaust([(0.555, -0.40, 0.52), (0.555, -0.40, 0.90), (0.545, -0.405, 1.36), (0.52, -0.41, 1.42)], 0.026, h); lathe([(0.040, 0), (0.040, 0.30)], M.oxide, h, (0.553, -0.40, 0.86), n=16, cap=False); pipe = (0.50, -0.415, 1.45); stain_patch('soot', lambda u, v: skin(0.47 - u * 0.62, -30 - (v - 0.5) * 70, 0.0085), h, N=20)
    whip((0.66, 0.40, 1.24), 0.62, h, M, -12); roll((0.70, -0.16, 1.285), (0.70, -0.46, 1.285), 0.042, h, M.tarp); box_ammo((0.17, 0.12, 0.085), (0.92, -0.33, 1.240), h, M.oxide, 8)
    # ------------------------------------------------ flanks: long suction hose, fuel, spare, what people have tied on
    hz = 0.705; pts = [(-1.52, -0.715, hz), (-0.9, -0.725, hz - 0.012), (-0.2, -0.715, hz + 0.004), (0.36, -0.700, hz - 0.006)]; cable(pts, 0.036, M.rubber, h, 8); P_ = smooth(pts, 18); [torus(0.0365, 0.0035, p, M.ink, h, 'X', n=14, seg=4) for p in P_]; [cyl(0.043, 0.06, p, M.brass, h, 'X', n=16, bevel=0.004) for p in ((-1.53, -0.715, hz), (0.37, -0.700, hz - 0.006))]
    for x in (-1.30, -0.56, 0.18): rod([(x, -0.56, 0.62), (x, -0.76, 0.64), (x, -0.775, 0.72)], 0.009, M.steel, h); lash([(x + 0.01, -0.68, 0.64), (x + 0.01, -0.672, 0.75), (x + 0.01, -0.765, 0.75), (x + 0.01, -0.77, 0.64)], h, 0.006)
    cyl(0.135, 0.46, (0.14, 0.52, 0.375), M.oxide, h, 'X', n=26, bevel=0.012); [lathe([(0.138, -0.012), (0.138, 0.012)], M.steel, h, (x, 0.52, 0.375), 'X', n=26, cap=False) for x in (0.0, 0.28)]; cyl(0.026, 0.03, (0.04, 0.56, 0.512), M.brass, h, n=12, bevel=0.004)
    g = root('spare'); g.parent = h; g.location = (0.14, -0.53, 0.345); wheel_tyre(0.235, 0.14, (0, 0, 0), g, hubm=M.oxide, dish=0.2, worn=0.2)
    many([((0.98, 0.085, 0.018), (0.06, 0.600 + i * 0.095, 0.540), (0, 0, RNG.uniform(-0.7, 0.7))) for i in range(2)], M.wood, h, bevel=0.003)
    for i, (x, m) in enumerate(((-0.50, 'tank'), (-0.60, 'cream'), (-0.70, 'oxide'), (-0.80, 'tarp'))): can((x, 0.690, 0.630), h, getattr(M, m), rot=(0, 0, RNG.uniform(-7, 7)))
    lash([(-0.44, 0.60, 0.74), (-0.46, 0.78, 0.755), (-0.84, 0.78, 0.755), (-0.88, 0.60, 0.74)], h, 0.006); bucket((-1.00, 0.69, 0.632), h, M.steel); bucket((-1.14, 0.70, 0.632), h, M.tank, 0.055, 0.10); rope_coil((-1.34, 0.67, 0.634), 0.105, h, turns=5, r=0.0105); bucket((0.36, 0.655, 0.552), h, M.oxide, 0.058, 0.10); slatbox((0.24, 0.17, 0.13), (0.08, 0.645, 0.550), h, 3); sack((0.08, 0.645, 0.69), (0.20, 0.14, 0.10), h, cloth('canvas'), (0, 0, 10), 1)
    # ------------------------------------------------ tail: manifold, three gates, a public tap with its cup, gauge glass and ladder
    cyl(0.042, 0.86, (X0 - 0.085, 0, 0.60), M.oxide, h, 'Y', n=18, bevel=0.004); [cyl(0.060, 0.020, (X0 - 0.085, s * 0.43, 0.60), M.dark, h, 'Y', n=18, bevel=0.003) for s in (-1, 1)]; rod([(X0 - 0.04, 0, 0.64), (X0 - 0.085, 0, 0.60)], 0.034, M.oxide, h)
    gate(-0.28, 0.60, h); gate(0.0, 0.60, h, 0.038, 0.17, 0.062, M.rust, cap=False); gate(0.28, 0.60, h, m=M.teal); chain((X0 - 0.165, -0.30, 0.71), (X0 - 0.175, 0.28, 0.71), h, 0.055, r=0.006, link=0.040)
    hose_ = [(X0 - 0.26, 0.0, 0.60), (X0 - 0.34, -0.02, 0.55), (X0 - 0.36, -0.20, 0.47), (X0 - 0.28, -0.46, 0.50), (X0 - 0.20, -0.50, 0.66)]; cable(hose_, 0.027, M.canvas, h); plate((0.20, 1.30, 0.014), (X0 - 0.165, 0, 0.445), M.steel, h, amp=0.012, rivets=0.12)
    rope_coil((X0 - 0.16, -0.46, 0.455), 0.130, h, M.canvas, turns=4, r=0.0165); bucket((X0 - 0.17, 0.50, 0.455), h, M.steel); rod([(X0 - 0.08, 0.36, 0.86), (X0 - 0.13, 0.36, 0.86), (X0 - 0.14, 0.36, 0.82)], 0.010, M.brass, h); rod([(X0 - 0.12, 0.36, 0.865), (X0 - 0.12, 0.36, 0.90)], 0.005, M.brass, h); lathe([(0.020, 0), (0.026, 0.045)], M.steel, h, (X0 - 0.135, 0.30, 0.73), n=12); chain((X0 - 0.09, 0.36, 0.84), (X0 - 0.135, 0.30, 0.775), h, 0.02, r=0.003, link=0.02)
    rod([(X0 - 0.05, -0.30, 0.74), (X0 - 0.095, -0.30, 0.74), (X0 - 0.095, -0.30, 1.22), (X0 - 0.05, -0.30, 1.22)], 0.009, M.copper, h)
    for y in (0.07, 0.25): rod([(X0 - 0.12, y, 0.50), (X0 - 0.10, y, 1.10), (X0 - 0.02, y, 1.38), (X0 + 0.12, y, 1.47)], 0.0085, M.steel, h)
    many([((0.012, 0.18, 0.012), (X0 - 0.118 + max(0, z - 1.10) * 0.28, 0.16, z), (0, 0, 0)) for z in (0.62, 0.74, 0.86, 0.98, 1.10, 1.22, 1.34)], M.steel, h); stain_patch('lime', lambda u, v: (X0 - 0.082, -0.10 + v * 0.36 - 0.1, 0.98 - u * 0.30), h, N=8)
    many([((0.012, 0.06, 0.032), (X0 - 0.262, s * 0.58, 0.47), (0, 0, 0)) for s in (-1, 1)], simple('g_tail', '#6E1A12', rough=0.25, emit=0.12, spec=0.8), h)
    return dict(hull=h, turret=None, mount=(0, 0, 1.0), muzzles=[(0, 0, 1.0)], exhausts=[pipe], lamps=lamps, cell=6.0, lift=0.45, blast=[(-0.52, 0.10, ZC + RZ + 0.0, 0.34), (0.84, 0.05, 1.23, 0.20)], bleach=[(-1.26, 0, ZC + RZ + 0.06, 0.18), (1.36, 0, 0.87, 0.2)], size=1.75)
