"""Petrel: home-built gyrocopter. Welded tube truss with doped canvas on some bays, pilot in the open, flat engine pushing a wooden airscrew, bombs on racks under two patched stub wings.
The main rotor is a separate blurred strip."""
from rigs_akit import *
MAST = (-0.12, 0.0, 1.42); ROTOR_R = 1.42

def _stations():
    """Truss frames: x, half width, bottom z, top z."""
    return [(0.98, 0.085, 0.40, 0.56), (0.66, 0.155, 0.335, 0.655), (0.30, 0.185, 0.315, 0.70), (-0.06, 0.185, 0.315, 0.72), (-0.42, 0.150, 0.330, 0.60), (-0.80, 0.100, 0.355, 0.52), (-1.16, 0.066, 0.385, 0.50), (-1.50, 0.034, 0.420, 0.49)]

def _bay(a, b, side, m, h, tint=None, seed=0, pull=0.010):
    """One doped panel laced to four corners, sucked in between the tubes."""
    c = [Vector(q) for q in (a[0], b[0], b[1], a[1])]; N = 9; v, f = [], []; nrm = (c[1] - c[0]).cross(c[3] - c[0]).normalized() * (1 if side > 0 else -1)
    for i in range(N + 1):
        for j in range(N + 1): s, t = i / N, j / N; p = (c[0] * (1 - s) + c[1] * s) * (1 - t) + (c[3] * (1 - s) + c[2] * s) * t; w = 16 * s * (1 - s) * t * (1 - t); v.append(p + nrm * (0.014 - pull * w + 0.006 * mnoise.noise(p * 7 + Vector((seed, 0, 0)))))
    for i in range(N):
        for j in range(N): q = i * (N + 1) + j; f.append((q, q + N + 1, q + N + 2, q + 1))
    o = tag(mesh(v, f, m, h), True, RNG.uniform(0.40, 0.60) if tint is None else tint); o.modifiers.new('s', 'SOLIDIFY').thickness = 0.005; return o

def _wing(h, s):
    """Fabric over ribs: hollow between them, stitched, patched; the port tip is stripped to the bones."""
    z, y0, y1 = 0.60, 0.20, 1.07; le, te = lambda y: 0.275 - 0.06 * (y - y0), lambda y: -0.245 + 0.02 * (y - y0); ribs = [y0 + (y1 - y0) * i / 8 for i in range(9)]; sec = [(0.0, 0.0), (0.05, 0.026), (0.18, 0.043), (0.38, 0.044), (0.66, 0.026), (1.0, 0.002)]; bare = 1.5 if s < 0 else 0
    def at(y, i, lo=False): x = le(y) + (te(y) - le(y)) * sec[i][0]; return Vector((x, s * y, z + (sec[i][1] if not lo else -0.35 * sec[i][1])))
    cov = y1 - bare * (y1 - y0) / 8; N = 56; v, f = [], []
    for k_ in range(N + 1):
        y = y0 + (cov - y0) * k_ / N; q = (y - y0) / (y1 - y0) * 8; sag = math.sin(math.pi * (q % 1)) ** 2 if 0 < k_ < N else 0
        for i in range(len(sec)): p = at(y, i); p.z -= 0.011 * sag * (1 if 0 < i < 5 else 0.2); p += Vector((0, 0, 0.004 * mnoise.noise(Vector((y * 9, i * 1.3, s))))); p.x += (RNG.uniform(-0.016, 0.010) if i == 5 else 0) + (RNG.uniform(-0.006, 0.006)); p.y += (s * RNG.uniform(-0.035, 0.02) if k_ == N and bare else 0); v.append(p)
        for i in (4, 2, 1): v.append(at(y, i, True))
    J = len(sec) + 3
    for k_ in range(N):
        for i in range(J): a, b = k_ * J + i, k_ * J + (i + 1) % J; f.append((a, b, b + J, a + J))
    a_, b_ = 0, N // 3 + 1      # panels of different cloth, sewn at a rib
    for n, (lo, hi, m, q) in enumerate([(0, N // 2, doped('red'), 0.54), (N // 2, N, doped('cream') if s < 0 else doped('red'), 0.46)] if True else []): F = [t for t in f if lo * J <= t[0] < hi * J]; o = tag(mesh(v, F, m, h), True, q); bm_fix(o)
    for y in ribs: frame_([tuple(at(y, i) + Vector((0, 0, 0.004))) for i in range(6)], 0.0055 if y > cov else 0.0034, M.wood if y > cov else doped('dark'), h)      # rib tapes; bare ribs past the torn edge
    frame_([(le(y0 - 0.12) - 0.10, 0, z + 0.015), (le(y1) - 0.09, s * y1, z + 0.016)], 0.013, M.dark, h); frame_([(te(y0) + 0.13, 0, z + 0.012), (te(y1) + 0.12, s * y1, z + 0.014)], 0.010, M.dark, h); frame_([(le(y0), s * y0, z), (le(y1), s * y1, z), (le(y1) - 0.05, s * (y1 + 0.03), z + 0.005), (te(y1) + 0.10, s * (y1 + 0.03), z + 0.008), (te(y1), s * y1, z)], 0.0085, M.steel, h)
    if s > 0: o = _bay(((0.10, 0.72, z + 0.047), (0.10, 0.58, z + 0.049)), ((-0.07, 0.74, z + 0.040), (-0.065, 0.58, z + 0.041)), 1, doped('teal'), h, 0.5, 3, 0.0); many([((0.014, 0.004, 0.004), (0.095 - i * 0.02, yy, z + 0.062 - i * 0.0012), (0, 0, RNG.uniform(60, 120))) for i in range(9) for yy in (0.585, 0.728)], M.rope, h)
    # lift struts and a drag wire
    frame_([(0.12, s * 0.72, z), (0.10, s * 0.185, 0.33)], 0.011, M.steel, h); frame_([(-0.10, s * 0.72, z), (-0.06, s * 0.185, 0.33)], 0.010, M.steel, h); frame_([(0.12, s * 0.86, z + 0.04), (-0.06, s * 0.12, 0.98)], 0.0045, M.steel, h)
    # bomb racks: two each side, slim cases with sheet fins and nose fuses
    for i, y in enumerate((0.40, 0.84)):
        many([((0.30, 0.030, 0.022), (0.03, s * y, z - 0.035), (0, 0, 0)), ((0.016, 0.07, 0.05), (0.10, s * y, z - 0.055), (0, 0, 0)), ((0.016, 0.07, 0.05), (-0.05, s * y, z - 0.055), (0, 0, 0))], M.dark, h); g = root('bomb'); g.parent = h; g.location = (-0.19, s * y, z - 0.115); body = M.tarp if (i + (s > 0)) % 2 else M.oxide
        lathe([(0.010, 0), (0.016, 0.10), (0.046, 0.19), (0.050, 0.24), (0.050, 0.42), (0.043, 0.47), (0.026, 0.512), (0.012, 0.530), (0.012, 0.555), (0.004, 0.56)], body, g, axis='X', n=20); lathe([(0.0515, 0.40), (0.0515, 0.43)], M.cream, g, axis='X', n=20, cap=False); many([((0.085, 0.004, 0.105), (0.045, 0, 0), (a, 0, 0)) for a in (45, 135)], M.steel, g); lathe([(0.050, 0.010), (0.053, 0.010), (0.053, 0.060), (0.050, 0.060)], M.steel, g, axis='X', n=16, closed=True); loosen(g)

def build(deployed=False):
    h = root('hull'); S = _stations(); TB = M.rust2
    # ---- the truss: four longerons, frames, diagonals
    for sy in (-1, 1):
        for up in (0, 1): frame_(smooth([(x, sy * w, (z1 if up else z0)) for x, w, z0, z1 in S], 3), 0.0125, TB, h)
        for i in range(len(S) - 1):
            a, b = S[i], S[i + 1]; frame_([(a[0], sy * a[1], a[2] if i % 2 else a[3]), (b[0], sy * b[1], b[3] if i % 2 else b[2])], 0.0085, TB, h)
            frame_([(a[0], sy * a[1], a[2]), (a[0], sy * a[1], a[3])], 0.0105, TB, h); joints([(a[0], sy * a[1], a[3])], 0.017, h)
    for i, (x, w, z0, z1) in enumerate(S):
        for zz in (z0, z1) if i not in (2,) else (z0,): frame_([(x, -w, zz), (x, w, zz)], 0.0105, TB, h)
        if i > 3 and i < len(S) - 1: b = S[i + 1]; frame_([(x, -w, z1), (b[0], b[1], b[3])], 0.007, TB, h)
    P = lambda i, sy, up: (S[i][0], sy * S[i][1], S[i][3] if up else S[i][2]); side = lambda i, sy, m, q=None: _bay((P(i, sy, 0), P(i, sy, 1)), (P(i + 1, sy, 0), P(i + 1, sy, 1)), sy if True else 1, m, h, q, i * 3 + sy)
    red, crm, teal = doped('red'), doped('cream'), doped('teal')
    for sy in (-1, 1): side(0, -sy, red, 0.52); side(1, -sy, red if sy > 0 else crm, 0.48); side(2, -sy, red, 0.50)
    side(3, 1, crm, 0.42); side(5, 1, teal, 0.5); side(5, -1, red, 0.45)
    _bay((P(0, -1, 1), P(0, 1, 1)), (P(1, -1, 1), P(1, 1, 1)), -1, red, h, 0.56, 4, 0.004); _bay((P(5, -1, 1), P(5, 1, 1)), (P(6, -1, 1), P(6, 1, 1)), -1, red, h, 0.5, 8, 0.010); _bay((P(6, -1, 1), P(6, 1, 1)), (P(7, -1, 1), P(7, 1, 1)), -1, crm, h, 0.46, 9, 0.008)
    stencil('5', 0.17, (0.79, 0, 0.6405), M.mark, h, pitch=17, bold=0.003)
    for sy in (-1, 1): many([((0.005, 0.012, 0.006), (0.67 + i * 0.03, sy * (0.152 - i * 0.0066), 0.668 - i * 0.0087), (0, 0, 20 * sy)) for i in range(10)], M.rope, h)       # lacing along the nose
    prism([(0.99, -0.09), (1.10, -0.055), (1.10, 0.055), (0.99, 0.09)], 0.17, (0, 0, 0.485), M.steel, h, bevel=0.012)          # sheet nose cap
    for sy in (-1, 1): _wing(h, sy)
    # ---- cockpit: plywood floor, seat, stick, panel, a scrap of screen; pilot out in the wind
    sheet([(0.94, 0.08), (0.64, 0.145), (0.30, 0.17), (0.02, 0.17), (0.02, -0.17), (0.30, -0.17), (0.64, -0.145), (0.94, -0.08)], 0.010, (0, 0, 0.345), M.wood, h, amp=0.003); plate((0.19, 0.20, 0.03), (0.12, 0, 0.42), M.leather, h, amp=0.008); plate((0.026, 0.21, 0.25), (0.015, 0, 0.55), M.leather, h, rot=(0, -10, 0), amp=0.010)
    crew((0.125, 0, 0.500), h, cloth('g_drab_l', '#94866A'), M.leather, lean=2, hatkind='wrap', scarf=cloth('g_signal', '#7C4736'), reach=0.15, hands=0.045, drop=0.02); legs((0.13, 0, 0.490), h, M.dark, 0.26, 0.07, drop=0.02); tube([(0.36, 0, 0.35), (0.29, 0, 0.53)], 0.008, M.steel, h); strip((0.07, 0.03, 0.715), 0.24, 0.045, h, cloth('g_signal', '#7C4736'), aim=168, drop=0.10, seed=5)
    box((0.03, 0.29, 0.09), (0.545, 0, 0.695), M.dark, h, rot=(0, -14, 0), bevel=0.005); [lathe([(0.024, 0), (0.024, 0.010), (0.019, 0.012), (0.001, 0.012)], M.steel, h, (0.528, y, 0.705), 'X', rot=(0, 180, 0), n=14) for y in (-0.09, -0.03, 0.03, 0.09)]
    plate((0.008, 0.25, 0.12), (0.60, 0, 0.775), murk(), h, rot=(0, -34, 0), amp=0.001, tint=0.5); rod([(0.645, -0.13, 0.715), (0.575, -0.125, 0.83), (0.575, 0.125, 0.83), (0.645, 0.13, 0.715)], 0.007, M.steel, h); frame_(smooth([(0.50, 0.17, 0.685), (0.30, 0.20, 0.715), (0.02, 0.195, 0.735)], 4), 0.016, M.leather, h); frame_(smooth([(0.50, -0.17, 0.685), (0.30, -0.20, 0.715), (0.02, -0.195, 0.735)], 4), 0.016, M.leather, h)
    # ---- fuel: dented drum slung under the mast, hoses, a can wired on
    g = root('tank'); g.parent = h; g.location = (-0.15, 0, 0.80); dent(lathe([(0.001, -0.175), (0.07, -0.172), (0.088, -0.15), (0.088, 0.15), (0.07, 0.172), (0.001, 0.175)], M.cream, g, axis='Y', n=26), 0.008, 5, 1, 3); [torus(0.091, 0.006, (0, d, 0), M.steel, g, 'Y', n=24, seg=5) for d in (-0.10, 0.10)]; cyl(0.020, 0.03, (0, -0.05, 0.098), M.brass, g, n=12); cable([(0.0, 0.10, -0.08), (-0.10, 0.14, -0.10), (-0.22, 0.06, -0.12)], 0.008, M.ink, g)
    # ---- mast: tripod of tube with a canvas-bound leg, rotor head gimbal
    top = (MAST[0], 0, MAST[2] - 0.06)
    for a in ((0.02, 0.185, 0.72), (0.02, -0.185, 0.72), (-0.42, 0.150, 0.60), (-0.42, -0.150, 0.60)): frame_([a, (top[0] + (0.02 if a[0] > -0.1 else -0.02), math.copysign(0.030, a[1]), top[2] - 0.04)], 0.0135, M.cream if a[0] > -0.1 else TB, h)
    frame_([(-0.045, 0.125, 0.93), (-0.045, -0.125, 0.93)], 0.008, TB, h); ragged([(0.005, 0.165, 0.80), (-0.045, 0.118, 0.97)], 0.021, h, M.canvas); cyl(0.034, 0.10, (MAST[0], 0, MAST[2] - 0.08), M.dark, h, n=18, bevel=0.005); box((0.085, 0.060, 0.030), (MAST[0], 0, MAST[2] - 0.035), M.steel, h, bevel=0.005); frame_([(MAST[0] + 0.02, 0.03, MAST[2] - 0.05), (0.08, 0.11, 1.02), (0.26, 0.06, 0.56)], 0.006, M.steel, h)
    # ---- engine: flat four, finned, every pipe showing; airscrew behind
    ex, ez = -0.47, 0.80; box((0.30, 0.15, 0.17), (ex, 0, ez), M.dark, h, bevel=0.010); box((0.12, 0.12, 0.05), (ex + 0.02, 0, ez + 0.105), M.steel, h, bevel=0.008); cyl(0.052, 0.07, (ex + 0.02, 0, ez + 0.16), M.oxide, h, n=18, bevel=0.008); cyl(0.040, 0.06, (ex + 0.16, 0.0, ez + 0.07), M.steel, h, 'X', n=16)
    for sy in (-1, 1):
        for dx in (-0.075, 0.075):
            cyl(0.050, 0.14, (ex + dx, sy * 0.145, ez), M.dark, h, 'Y', n=18, bevel=0.004); [cyl(0.064, 0.0065, (ex + dx, sy * (0.095 + i * 0.019), ez), M.steel, h, 'Y', n=20, bevel=0) for i in range(6)]; box((0.095, 0.035, 0.10), (ex + dx, sy * 0.222, ez), M.rust if sy > 0 else M.brass, h, bevel=0.008)
            cable([(ex + dx, sy * 0.235, ez + 0.03), (ex + dx * 0.6, sy * 0.15, ez + 0.11), (ex + 0.08, sy * 0.04, ez + 0.11)], 0.0045, M.ink, h); tube(smooth([(ex + dx, sy * 0.19, ez - 0.055), (ex + dx - 0.02, sy * 0.20, ez - 0.13), (ex - 0.13, sy * 0.195, ez - 0.155)], 4), 0.015, M.oxide, h)
        frame_([(ex - 0.10, sy * 0.06, ez - 0.09), (-0.42, sy * 0.150, 0.60)], 0.010, M.dark, h); frame_([(ex + 0.13, sy * 0.06, ez - 0.09), (-0.22, sy * 0.165, 0.67)], 0.010, M.dark, h)
    pipes = [exhaust([(ex - 0.13, sy * 0.195, ez - 0.155), (ex - 0.22, sy * 0.20, ez - 0.16), (ex - 0.30, sy * 0.225, ez - 0.14), (ex - 0.36, sy * 0.25, ez - 0.10)], 0.020, h) for sy in (-1, 1)]
    px, R = -0.70, 0.385; cyl(0.032, 0.10, (px + 0.06, 0, ez), M.steel, h, 'X', n=16); cyl(0.050, 0.030, (px, 0, ez), M.wood, h, 'X', n=18, bevel=0.004); lathe([(0.038, 0), (0.030, 0.03), (0.004, 0.045)], M.steel, h, (px - 0.015, 0, ez), 'X', rot=(0, 180, 0), n=16)
    for i in range(2):
        Q = Matrix.Rotation(D(62 + i * 180), 3, 'X'); v = []; N = 10
        for q in range(N):
            t = q / (N - 1); r_ = 0.03 + (R - 0.03) * t; ch = (0.030 + 0.044 * math.sin(math.pi * min(1, 0.12 + t * 0.70))) * (1 - 0.45 * max(0, t - 0.75) / 0.25); tw = D(50 - 34 * t); th = 0.015 * (1 - 0.7 * t)
            for u, e in ((-0.5, 0), (-0.1, 1), (0.5, 0), (-0.1, -0.5)): c_ = u * ch; v.append(Q @ Vector((e * th * math.cos(tw) + c_ * math.sin(tw), c_ * math.cos(tw) - e * th * math.sin(tw), r_)) + Vector((px, 0, ez)))
        f = [(q * 4 + j, q * 4 + (j + 1) % 4, q * 4 + 4 + (j + 1) % 4, q * 4 + 4 + j) for q in range(N - 1) for j in range(4)] + [(0, 1, 2, 3), (39, 38, 37, 36)]; o = mesh(v, f, M.wood, h); bm_fix(o)
    _smear(h, px, ez, R, 62)
    # ---- tail: tube-framed fin and rudder, tailplane on wires, skid
    fin = [(-1.18, 0.50), (-1.50, 0.49), (-1.62, 0.56), (-1.64, 0.94), (-1.54, 1.02), (-1.42, 0.98)]; frame_([(x, 0, z) for x, z in fin + fin[:1]], 0.010, TB, h); frame_([(-1.47, 0, 0.46), (-1.47, 0, 1.00)], 0.012, TB, h)
    _bay(((-1.20, 0, 0.505), (-1.425, 0, 0.965)), ((-1.46, 0, 0.50), (-1.46, 0, 0.985)), 1, red, h, 0.5, 2, 0.006); _bay(((-1.48, 0, 0.50), (-1.48, 0, 0.99)), ((-1.62, 0, 0.57), (-1.625, 0, 0.94)), 1, crm, h, 0.44, 5, 0.006); [frame_([(-1.30 - i * 0.0, 0, 0.70), (-1.63, 0, 0.72)], 0.006, TB, h) for i in (0,)]
    for sy in (-1, 1):
        pl = [(-1.16, sy * 0.06), (-1.20, sy * 0.46), (-1.26, sy * 0.50), (-1.46, sy * 0.48), (-1.50, sy * 0.05)]; frame_([(x, y, 0.505) for x, y in pl + pl[:1]], 0.009, TB, h); frame_([(-1.36, sy * 0.04, 0.51), (-1.36, sy * 0.49, 0.51)], 0.007, TB, h)
        _bay(((-1.165, sy * 0.06, 0.505), (-1.205, sy * 0.47, 0.505)), ((-1.355, sy * 0.06, 0.505), (-1.355, sy * 0.485, 0.505)), sy, red if sy > 0 else crm, h, 0.52, 7, 0.005); _bay(((-1.368, sy * 0.06, 0.505), (-1.368, sy * 0.485, 0.505)), ((-1.495, sy * 0.06, 0.500), (-1.455, sy * 0.48, 0.495)), sy, red, h, 0.47, 11, 0.005)
        frame_([(-1.30, sy * 0.38, 0.51), (-1.50, 0, 0.86)], 0.004, M.steel, h); frame_([(-1.30, sy * 0.38, 0.51), (-1.40, 0, 0.42)], 0.0045, M.steel, h); cable([(0.10, sy * 0.20, 0.62), (-0.50, sy * 0.165, 0.575), (-1.47, sy * 0.045, 0.64)], 0.0035, M.steel, h, 3)
    tube([(-1.40, 0, 0.41), (-1.56, 0, 0.16)], 0.012, M.steel, h); plate((0.10, 0.04, 0.010), (-1.585, 0, 0.135), M.steel, h, rot=(0, -25, 0), amp=0.003)
    # ---- undercarriage: vee legs, bungee, narrow tyres
    for sy in (-1, 1):
        w = wheel(0.150, 0.085, (0.16, sy * 0.44, 0.150), h, hubm=M.cream if sy > 0 else M.oxide, lugs=18, worn=0.35, holes=6, nuts=4); frame_([(0.30, sy * 0.185, 0.315), (0.16, sy * 0.385, 0.150), (-0.06, sy * 0.185, 0.315)], 0.012, TB, h); ragged([(0.19, sy * 0.342, 0.185), (0.165, sy * 0.385, 0.155), (0.12, sy * 0.35, 0.18)], 0.020, h, M.leather, tail=False)
    frame_([(0.16, -0.39, 0.150), (0.16, 0.39, 0.150)], 0.012, M.steel, h)
    # ---- nose gun in a bent tube cradle, belt box beside it, lamp and pitot
    gy, gz = 0.0, 0.335; box((0.26, 0.052, 0.075), (0.95, gy, gz), M.gunmetal, h, bevel=0.006); lathe([(0.0160, 0.26), (0.0150, 0.42)], bare(), h, (1.07, gy, gz), 'X', n=18); barrel([('dark', [(0.026, 0), (0.026, 0.26), (0.020, 0.27)]), ('dark', [(0.015, 0.40), (0.022, 0.41), (0.022, 0.46), (0.009, 0.46), (0.009, 0.42)])], h, (1.07, gy, gz), M); many([((0.016, 0.020, 0.010), (1.10 + i * 0.030, gy, gz + zz), (0, 0, 0)) for i in range(7) for zz in (-0.0225, 0.0225)], M.gap, h)
    frame_([(0.98, 0.085, 0.40), (1.10, 0.045, 0.30), (1.10, -0.045, 0.30), (0.98, -0.085, 0.40)], 0.010, M.steel, h); box_ammo((0.15, 0.08, 0.11), (0.86, 0.115, 0.275), h, M.oxide, 4); n = 6; many([((0.028, 0.014, 0.012), (0.90, 0.085 - i * 0.012, 0.385 - 0.006 * abs(i - 2)), (0, 0, 0)) for i in range(n)], M.brass, h, bevel=0.003)
    lamps = [(1.02, -0.135, 0.50)]; lamp((0.99, -0.135, 0.50), 0.036, h, m=M.steel); frame_([(0.90, -0.10, 0.52), (0.97, -0.135, 0.46)], 0.007, M.steel, h); rod([(0.24, 1.00, 0.60), (0.46, 1.00, 0.60)], 0.0055, M.steel, h)
    # kit strapped where it fits: bedroll on the spine, rope, can behind the seat
    roll((-0.86, -0.085, 0.565), (-0.86, 0.085, 0.565), 0.036, h, M.canvas, straps=2); can((-0.24, -0.215, 0.60), h, M.oxide, rot=(0, 0, 90)); rope_coil((-0.02, 0.215, 0.66), 0.055, h, r=0.009, rot=(80, 0, 0)); signal((-1.15, 0.0, 0.50), 0.50, h, cloth('g_signal', '#7C4736'), L=0.26, W=0.08, seed=12, aim=175)
    return dict(hull=h, turret=None, mount=(0, 0, 0.4), muzzles=[(1.54, 0, 0.335)], lamps=lamps, muzzles2=[(0.08, 0.40, 0.485), (0.08, -0.40, 0.485), (0.08, 0.84, 0.485), (0.08, -0.84, 0.485)], exhausts=pipes, cell=5.0, lift=0.45, blast=[(0.86, 0.0, 0.625, 0.10)], size=1.2)

def _smear(h, px, ez, R, deg, n=7, sweep=62):
    """What a shutter makes of a turning airscrew: each blade trails a fading fan."""
    for k_ in range(n):
        m = rk.simple(f'g_blur{k_}', '#4E4739', rough=1.0, spec=0.0); m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.30 * (1 - k_ / n) ** 1.5 + 0.02
        for b in (0, 180):
            v, f = [], []; a0, a1 = [deg + b + sweep * q / n for q in (k_, k_ + 1)]
            for q in range(7): t = 0.06 + (R * 0.985 - 0.06) * q / 6; v += [(px, -t * math.sin(D(a)), ez + t * math.cos(D(a))) for a in (a0, a1)]
            f = [(q * 2, q * 2 + 1, q * 2 + 3, q * 2 + 2) for q in range(6)]; tag(mesh(v, f, m, h), True)

def rotor_blade():
    """Two narrow blades on a teetering head: aluminium spar, rag-covered roots, one tip replaced. Modelled at the origin, spun by the strip renderer."""
    r = root('rotor'); cyl(0.040, 0.05, (0, 0, 0.0), T.dark, r, n=18, bevel=0.006); cyl(0.018, 0.10, (0, 0, 0.025), T.steel, r, n=12); box((0.40, 0.050, 0.022), (0, 0, 0.012), T.steel, r, bevel=0.004); bolts([(x, 0, 0.026) for x in (-0.16, -0.10, 0.10, 0.16)], T.oxide, r, r=0.011, h=0.014, n=6)
    tar = rk.simple('g_rotor', '#2B2823', rough=0.8, spec=0.2); tip = rk.simple('g_rotortip', '#8F8672', rough=0.9, spec=0.2)
    for s in (-1, 1):
        L = ROTOR_R - 0.17; box((L, 0.080, 0.013), (s * (0.17 + L / 2), -s * 0.008, 0.012), tar, r, bevel=0.004); many([((L, 0.016, 0.016), (s * (0.17 + L / 2), s * 0.024, 0.012), (0, 0, 0))], tar, r, bevel=0.003); box((0.10, 0.084, 0.016), (s * (ROTOR_R - 0.050), -s * 0.008, 0.012), tip, r, bevel=0.003); box((0.09, 0.080, 0.018), (s * 0.60 + 0.1 * s * (s > 0), -s * 0.008, 0.012), tar, r, bevel=0.003)
    return r
