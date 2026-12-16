"""Sandpiper: raiding hovercraft. Sagging patched skirt, flat plated deck, a slit-windowed cab set off to starboard, lashed cargo to port, two caged airscrews and a twin rocket launcher amidships."""
from rigs_akit import *

DECK = 0.46
def _outline(g=0.0):
    """Deck plan, sheared from flat plate. g grows it outward."""
    p = [(1.20, -0.24), (1.20, 0.24), (0.98, 0.56), (0.66, 0.74), (-1.08, 0.74), (-1.24, 0.60), (-1.24, -0.60), (-1.08, -0.74), (0.66, -0.74), (0.98, -0.56)]
    if not g: return p
    n = len(p); out = []
    for i in range(n):
        a, b, c = Vector(p[i - 1]), Vector(p[i]), Vector(p[(i + 1) % n]); u, w = (b - a).normalized(), (c - b).normalized(); m = Vector((u.y, -u.x)) + Vector((w.y, -w.x)); m = m / max(0.5, m.length_squared / 2) ; out.append(tuple(b + m * g))
    return out

def _ring(n=900, rnd=3):
    """Smoothed outline resampled evenly: the line the skirt hangs from."""
    P = [Vector(p) for p in _outline()]
    for _ in range(rnd): P = [q for i in range(len(P)) for q in (P[i].lerp(P[(i + 1) % len(P)], 0.22), P[i].lerp(P[(i + 1) % len(P)], 0.78))]
    L = [0]
    for i in range(len(P)): L.append(L[-1] + (P[(i + 1) % len(P)] - P[i]).length)
    out, j = [], 0
    for i in range(n):
        d = L[-1] * i / n
        while L[j + 1] < d: j += 1
        out.append(P[j].lerp(P[(j + 1) % len(P)], (d - L[j]) / (L[j + 1] - L[j])))
    return out, L[-1]

def _skirt(h):
    """Bag and fingers in rubberised canvas: two dozen sewn panels that sag between their straps, hems torn and crusted with silt."""
    N, PAN = 936, 26; ring, per = _ring(N); nr = []
    for i in range(N): t = (ring[(i + 3) % N] - ring[i - 3]).normalized(); nr.append(Vector((t.y, -t.x, 0)))
    rub = grit.paint('g_skirt', '#45423B', fail=0, rust=0, soot=0.55, salt=0.50, rough=0.82, dent=1.1, scale=1.5, fade=0.35, bleach='#857C6C'); rub2 = grit.paint('g_skirt2', '#5A4A3C', fail=0, rust=0, soot=0.6, salt=0.50, rough=0.9, dent=1.2, scale=1.3, fade=0.4); hem = grit.paint('g_hem', '#5C5547', fail=0, rust=0, soot=0.35, salt=0.95, rough=1.0, dent=1.2, scale=1.8, fade=0.3); new = grit.paint('g_skirt3', '#3C4A44', fail=0, rust=0, soot=0.5, salt=0.5, rough=0.9, dent=1.2, scale=1.3, fade=0.4)
    prof = [(-0.02, 0.470), (0.050, 0.462), (0.110, 0.420), (0.150, 0.360), (0.163, 0.300), (0.155, 0.240), (0.130, 0.185), (0.120, 0.150), (0.112, 0.100), (0.092, 0.050), (0.066, 0.004)]; w = N // PAN; limp = [RNG.uniform(0.0, 1.0) for _ in range(PAN)]
    def at(i, j):
        i %= N; pan, f = i // w, (i % w) / w; o, z = prof[j]; bag = math.sin(math.pi * min(1, j / 7)) if j <= 7 else 0; sag = math.sin(math.pi * f) ** 0.7; L = 0.6 * limp[pan] + 0.4 * limp[(pan + (1 if f > 0.5 else -1)) % PAN]
        fing = abs(math.sin(math.pi * f * 3)) ** 0.5; low = max(0, (j - 6) / 4); P = ring[i]; wr = mnoise.noise(Vector((i * 0.10, z * 9, 3.7))) * 0.012 + mnoise.noise(Vector((i * 0.035, z * 4, 9.1))) * 0.020
        out = o + bag * (0.030 * sag - 0.020 * L * sag - 0.012) + low * (0.030 * fing - 0.022) + wr * (bag + low * 0.5); dz = -bag * 0.062 * L * sag + (0.016 * mnoise.noise(Vector((i * 0.09, 5.5, 1))) if j == len(prof) - 1 else 0); q = P.to_3d() + nr[i] * out; return Vector((q.x, q.y, max(0.0, z + dz)))
    for pan in range(PAN):
        v = [at(pan * w + i, j) for i in range(w + 1) for j in range(len(prof))]; J = len(prof); f = [(i * J + j, (i + 1) * J + j, (i + 1) * J + j + 1, i * J + j + 1) for i in range(w) for j in range(J - 1)]; m = rub2 if pan in (3, 17) else new if pan in (9, 22) else rub; B = [q for q in f if q[0] % J < 7]; burnt = RNG.random() < 0.42; o = tag(mesh(v, B, m, h), burnt, RNG.uniform(0.36, 0.62)); bm_fix(o); o = tag(mesh(v, [q for q in f if q[0] % J >= 7], hem, h), burnt, RNG.uniform(0.40, 0.60)); bm_fix(o)
        seam_ = [tuple(at(pan * w, j) + nr[(pan * w) % N] * 0.006) for j in range(1, 8)]; frame_(smooth(seam_, 3), 0.0075, M.leather, h)
    # glued and stitched patches, following the bag
    for c, a, b, m in ((70, 26, 3, 'tarp'), (268, 22, 2, 'canvas'), (402, 30, 3, 'leather'), (590, 24, 2, 'tarp'), (655, 18, 3, 'canvas'), (850, 28, 3, 'leather')):
        rows = range(2, 2 + b + 1); v = [at(c + i, j) + nr[(c + i) % N] * 0.006 + Vector((0, 0, 0.002)) for i in range(a + 1) for j in rows]; J = len(rows); f = [(i * J + j, (i + 1) * J + j, (i + 1) * J + j + 1, i * J + j + 1) for i in range(a) for j in range(J - 1)]; o = tag(mesh(v, f, getattr(M, m), h), tint=RNG.uniform(0.4, 0.6)); bm_fix(o); o.modifiers.new('s', 'SOLIDIFY').thickness = 0.004
        many([((0.016, 0.004, 0.004), tuple(at(c + i, j) + nr[(c + i) % N] * 0.011), (0, 0, RNG.uniform(0, 180))) for i in range(1, a, 2) for j in (2, 2 + b)], M.rope, h)
    # clamp strip and its bolts where the skirt meets the hull
    P = [(ring[i].x + nr[i].x * 0.022, ring[i].y + nr[i].y * 0.022, 0.470) for i in range(0, N, 8)]; frame_(P + P[:1], 0.013, M.steel, h); bolts([(ring[i].x + nr[i].x * 0.028, ring[i].y + nr[i].y * 0.028, 0.484) for i in range(0, N, 12)], M.oxide, h, r=0.009, h=0.012, n=6)

def _airscrew(h, y, s):
    """Four-blade wooden airscrew in a sheet hoop with a wire guard, on a tripod, chain driven; twin rudders behind."""
    x0, z0, R = -0.90, 0.92, 0.385; g = root('fan'); g.parent = h; g.location = (x0, y, z0); hoop = M.cream if s > 0 else M.rust
    o = lathe([(R, -0.075), (R + 0.011, -0.075), (R + 0.011, 0.075), (R, 0.075)], hoop, g, axis='X', n=44, closed=True); dent(o, 0.010, 3, 1, 4 + s); tag(o, tint=0.5)
    for x in (-0.075, 0.075): torus(R + 0.008, 0.010, (x, 0, 0), M.steel, g, 'X', n=44, seg=6)
    for x in (-0.15, 0.155): torus(R * 0.80, 0.0055, (x, 0, 0), M.steel, g, 'X', n=36, seg=5); torus(R * 0.46, 0.0055, (x, 0, 0), M.steel, g, 'X', n=28, seg=5)
    for a in range(0, 360, 30):
        c, sn = math.cos(D(a + 8)), math.sin(D(a + 8)); b = RNG.uniform(-0.012, 0.012)
        frame_([(0.08, R * c, R * sn), (0.150 + b, R * 0.82 * c, R * 0.82 * sn), (0.165 + b, R * 0.46 * c, R * 0.46 * sn), (0.165, R * 0.14 * c, R * 0.14 * sn)], 0.0052, M.steel, g)
        if a % 60 == 0: frame_([(-0.08, R * c, R * sn), (-0.15, R * 0.8 * c, R * 0.8 * sn), (-0.155, R * 0.14 * c, R * 0.14 * sn)], 0.0055, M.steel, g)
    cyl(0.050, 0.20, (0.055, 0, 0), M.dark, g, 'X', n=18, bevel=0.008); lathe([(0.062, 0), (0.060, 0.03), (0.030, 0.075), (0.004, 0.085)], M.steel, g, (-0.03, 0, 0), 'X', rot=(0, 180, 0), n=18); cyl(0.070, 0.05, (0.0, 0, 0), M.wood, g, 'X', n=18, bevel=0.006)
    for i in range(4):      # blades: real section and twist, coarse at the root, fine at the tip, sheathed leading edge
        a = i * 90 + (24 if s > 0 else 51); Q = Matrix.Rotation(D(a), 3, 'X'); v = []; S = 9
        for q in range(S):
            t = q / (S - 1); r_ = 0.05 + (R - 0.072) * t; ch = (0.026 + 0.062 * math.sin(math.pi * min(1, 0.16 + t * 0.66))) * (1 - 0.35 * max(0, t - 0.7) / 0.3); tw = D(52 - 34 * t); th = 0.016 * (1 - 0.7 * t)
            for u, e in ((-0.5, 0), (-0.1, 1), (0.5, 0), (-0.1, -0.5)): c_ = u * ch; p_ = (e * th * math.cos(tw) + c_ * math.sin(tw), c_ * math.cos(tw) - e * th * math.sin(tw), r_); v.append(Q @ Vector(p_))
        f = [(q * 4 + j, q * 4 + (j + 1) % 4, q * 4 + 4 + (j + 1) % 4, q * 4 + 4 + j) for q in range(S - 1) for j in range(4)] + [(0, 1, 2, 3), ((S - 1) * 4 + 3, (S - 1) * 4 + 2, (S - 1) * 4 + 1, (S - 1) * 4)]; o = mesh(v, f, grit.paint('g_blade', '#9C8B6B', fail=0.35, rust=0, soot=0.45, salt=0, rough=0.7, dent=0.1, under='#5A4630'), g); bm_fix(o); tag(o, tint=0.50 + 0.04 * i)
        many([((0.012, 0.050, 0.030), Q @ Vector((0, 0, R - 0.045)), Q @ Matrix.Rotation(D(-18), 3, 'Z'))], M.brass, g)
    # tripod, chain case, rudders with their push rod
    for yy in (-0.24, 0.24): frame_([(x0 + 0.06, y + yy * 0.95, z0 - 0.30), (x0 + 0.12, y + yy, DECK + 0.01)], 0.013, M.dark, h); frame_([(x0 + 0.08, y + yy * 0.15, z0 - 0.02), (x0 + 0.10, y + yy * 0.8, DECK + 0.01)], 0.011, M.dark, h)
    frame_([(x0 + 0.10, y, z0), (x0 + 0.34, y * 0.80, DECK + 0.02)], 0.014, M.dark, h); box((0.045, 0.085, 0.42), (x0 + 0.115, y, z0 - 0.21), M.rust2, h, bevel=0.006); cyl(0.07, 0.045, (x0 + 0.115, y, z0), M.rust2, h, 'X', n=20, bevel=0.005)
    for q in (-0.13, 0.13):
        plate((0.21, 0.012, 0.60), (x0 - 0.30, y + q, z0 - 0.03), M.rust if (q > 0) == (s > 0) else M.teal, h, rot=(0, 0, s * 5 + RNG.uniform(-2, 2)), amp=0.012, tint=RNG.uniform(0.42, 0.55)); frame_([(x0 - 0.205, y + q, DECK + 0.01), (x0 - 0.20, y + q, z0 + 0.31)], 0.010, M.steel, h); many([((0.215, 0.018, 0.016), (x0 - 0.30, y + q, z0 + zz), (0, 0, s * 5)) for zz in (-0.2, 0.14)], M.steel, h)
    frame_([(x0 - 0.34, y - 0.17, z0 + 0.285), (x0 - 0.34, y + 0.17, z0 + 0.285)], 0.007, M.steel, h); frame_([(x0 - 0.20, y - 0.17, z0 + 0.31), (x0 - 0.20, y + 0.17, z0 + 0.31)], 0.011, M.steel, h); frame_([(x0 - 0.075, y, z0 + R), (x0 - 0.20, y, z0 + 0.31)], 0.009, M.steel, h)

def _cab(h):
    """Armoured box for two: sloped plates, vision slits under hinged flaps, periscope, roof hatch."""
    cx, cy, z = 0.58, -0.20, DECK + 0.01; g = root('cab'); g.parent = h; g.location = (cx, cy, z); a, b, H = 0.27, 0.29, 0.31
    sheet([(-a, 0), (a + 0.07, 0), (a + 0.085, 0.09), (a - 0.03, H), (-a + 0.02, H)], 2 * b, (0, 0, 0), M.rust, g, axis='Y', amp=0.010, tint=0.50)
    plate((0.50, 0.57, 0.016), (-0.01, 0, H + 0.006), M.cream, g, rot=(0, 0.6, 0), amp=0.006, tint=0.48, rivets=0.085, s=M.steel)
    plate((0.255, 0.56, 0.018), (a + 0.036, 0, 0.205), M.rust2, g, rot=(0, 62.5, 0), amp=0.008, tint=0.50, rivets=0.09, s=M.steel)
    nx, nz = math.cos(D(27.5)), math.sin(D(27.5))
    for y, w_ in ((0.125, 0.17), (-0.135, 0.15)):
        p = Vector((a + 0.036, y, 0.225)) + Vector((nx, 0, nz)) * 0.014; many([((0.010, w_, 0.030), p, (0, -27.5, 0))], M.gap, g); many([((0.016, w_ + 0.03, 0.010), p + Vector((-nz, 0, nx)) * 0.021 + Vector((nx, 0, nz)) * 0.004, (0, -27.5, 0)), ((0.016, w_ + 0.03, 0.010), p - Vector((-nz, 0, nx)) * 0.021 + Vector((nx, 0, nz)) * 0.004, (0, -27.5, 0))], M.steel, g); plate((0.075, w_ + 0.02, 0.012), tuple(p + Vector((0.035, 0, 0.052))), M.cream if y > 0 else M.rust, g, rot=(0, -8 if y > 0 else 12, 0), amp=0.006)
    for s in (-1, 1): many([((0.20, 0.012, 0.028), (0.05, s * (b + 0.004), 0.215), (0, 0, 0))], M.gap, g); many([((0.24, 0.018, 0.010), (0.05, s * (b + 0.008), 0.215 + q), (0, 0, 0)) for q in (-0.020, 0.020)], M.steel, g); seam((-0.14, s * (b + 0.006), 0.02), (-0.14, s * (b + 0.006), 0.27), g, 0.010)
    plate((0.34, 0.014, 0.22), (0.02, b + 0.022, 0.11), M.teal, g, amp=0.014, rivets=0, tint=0.5); weld((a + 0.085, -b, 0.09), (a - 0.03, -b, H), g); weld((a + 0.085, b, 0.09), (a - 0.03, b, H), g); weld((a - 0.03, -b, H), (a - 0.03, b, H), g)
    port(-0.06, 0.10, H + 0.014, 0.125, M.rust2, g, rot=190); periscope(0.15, 0.10, H + 0.012, g); periscope(0.10, -0.13, H + 0.012, g, -20); stencil('3', 0.17, (0.02, -0.135, H + 0.0165), M.red, g, rot=(0, 0, -90), bold=0.003); lathe([(0.035, 0), (0.035, 0.04), (0.055, 0.045), (0.050, 0.065), (0.001, 0.072)], M.steel, g, (-0.17, -0.16, H + 0.01), n=16); [rod([(-0.20, s * 0.24, H + 0.01), (-0.20, s * 0.24, H + 0.045), (0.12, s * 0.24, H + 0.045), (0.12, s * 0.24, H + 0.01)], 0.006, M.steel, g) for s in (-1, 1)]
    return g

def build(deployed=False):
    h, t = root('hull'), root('turret'); _skirt(h)
    # hull: plenum box under a flat deck of mismatched plate, lapped and riveted
    prism(_outline(), 0.16, (0, 0, DECK - 0.09), M.rust2, h, bevel=0.006); prism(_outline(-0.07), 0.24, (0, 0, 0.20), M.dark, h, bevel=0); z = DECK; [many([((0.010, 0.05, 0.20), (x, s * 0.705, 0.22), (0, 0, 0)) for x in [-1.0 + i * 0.2 for i in range(9)]], M.rust2, h) for s in (-1, 1)]       # plenum tub, seen once the skirt has burnt off
    deck = grit.paint('g_deck', '#4F4A43', fail=0.75, rust=0.75, soot=0.6, salt=0.25, rough=0.85, dent=0.5, fade=0.45, bleach='#857A68'); deck2 = grit.paint('g_deck2', '#4A3129', fail=0.8, rust=0.9, soot=0.7, salt=0.25, rough=0.85, dent=0.5, fade=0.4)
    sheet([(1.19, -0.235), (1.19, 0.235), (0.97, 0.55), (0.80, 0.645), (0.80, -0.645), (0.97, -0.55)], 0.016, (0, 0, z), deck, h, amp=0.010, rivets=0.085, tint=0.52, s=M.steel)
    for (x0, x1, y0, y1), m, q in [((0.22, 0.83, 0.10, 0.725), deck, 0.46), ((0.24, 0.83, -0.725, 0.12), deck2, 0.52), ((-0.40, 0.25, 0.0, 0.735), deck, 0.56), ((-0.42, 0.26, -0.735, 0.02), deck, 0.48), ((-1.08, -0.38, 0.06, 0.735), deck2, 0.50), ((-1.08, -0.40, -0.735, 0.08), deck, 0.50), ((-1.235, -1.06, -0.59, 0.59), deck2, 0.48)]: plate((x1 - x0, y1 - y0, 0.014), ((x0 + x1) / 2, (y0 + y1) / 2, z + RNG.uniform(0.0, 0.008)), m, h, rot=(RNG.uniform(-0.4, 0.4), RNG.uniform(-0.4, 0.4), 0), amp=0.009, tint=q, rivets=0.095, s=M.steel)
    # toe rail of angle iron, cleats, worn tread strips
    E = _outline(-0.02); [many([((((Vector(b) - Vector(a)).length) * 0.97, 0.012, 0.034), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z + 0.022), (0, RNG.uniform(-0.6, 0.6), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))))], M.steel, h) for a, b in zip(E, E[1:] + E[:1])]
    for x, y, r in ((0.98, 0.42, 55), (0.98, -0.42, -55), (-0.98, 0.69, 0), (-0.98, -0.69, 0), (0.02, -0.69, 0)): g = root('cleat'); g.parent = h; g.location = (x, y, z + 0.01); g.rotation_euler = (0, 0, D(r)); box((0.06, 0.030, 0.02), (0, 0, 0.012), M.steel, g, bevel=0.004); tube([(-0.055, 0, 0.034), (0.055, 0, 0.034)], 0.010, M.steel, g)
    many([((0.17, 0.045, 0.006), (0.30 - i * 0.22, -0.665, z + 0.016), (0, 0, 0)) for i in range(6)], M.dark, h)
    _cab(h); lamps = [(1.10, 0.16, z + 0.095), (1.02, -0.20, z + 0.16)]; lamp((1.08, 0.16, z + 0.095), 0.045, h, m=M.steel); lamp((0.995, -0.20, z + 0.16), 0.036, h, m=M.dark); rod([(1.06, 0.10, z + 0.02), (1.14, 0.10, z + 0.10), (1.14, 0.22, z + 0.10), (1.06, 0.22, z + 0.02)], 0.006, M.steel, h)
    # bow: anchor lashed down on its warp, mooring line flaked beside it
    tube([(0.74, 0.30, z + 0.035), (1.02, 0.36, z + 0.035)], 0.013, M.dark, h); tube(smooth([(0.95, 0.24, z + 0.05), (1.03, 0.30, z + 0.03), (1.04, 0.36, z + 0.03), (1.00, 0.43, z + 0.03), (0.91, 0.47, z + 0.05)], 4), 0.012, M.dark, h); tube([(0.77, 0.23, z + 0.035), (0.745, 0.38, z + 0.035)], 0.010, M.dark, h); torus(0.022, 0.006, (0.715, 0.296, z + 0.035), M.steel, h, n=12, seg=6); chain((0.70, 0.29, z + 0.03), (0.52, 0.46, z + 0.03), h, 0.0, r=0.006, link=0.040); rope_coil((0.50, 0.52, z + 0.01), 0.095, h, turns=5, r=0.011)
    # port waist: cargo under a tarpaulin, netted with rope; cans, a chest, a spare blade lashed on top
    tarp((0.62, 0.36, 0.23), (0.05, 0.53, z + 0.01), h, M.tarp, seed=6, folds=1.2); [over((x, 0.33, z + 0.02), (x + RNG.uniform(-.03, .03), 0.725, z + 0.02), 0.255, h, 0.0065) for x in (-0.13, 0.04, 0.22)]; lash([(-0.27, 0.50, z + 0.05), (-0.18, 0.52, z + 0.22), (0.05, 0.54, z + 0.265), (0.29, 0.52, z + 0.22), (0.37, 0.50, z + 0.04)], h, 0.0065)
    tag(sheet([(0, -0.012), (0.12, -0.030), (0.36, -0.024), (0.40, 0), (0.36, 0.022), (0.12, 0.028), (0, 0.012)], 0.012, (-0.14, 0.60, z + 0.265), M.wood, h, rot=(6, 1, 4)), True)
    for x, m, r in ((-0.36, 'oxide', 90), (-0.46, 'rust', 86)): can((x, 0.63, z + 0.015), h, getattr(M, m), rot=(0, 0, r))
    box_ammo((0.20, 0.17, 0.13), (-0.42, 0.43, z + 0.015), h, M.wood, 8)
    # starboard waist: long boathook and sounding pole, net bag, toolbox
    rod([(0.34, -0.60, z + 0.05), (-0.62, -0.585, z + 0.05)], 0.010, M.wood, h); rod([(0.30, -0.63, z + 0.05), (-0.60, -0.62, z + 0.055)], 0.008, M.steel, h); rod(smooth([(0.34, -0.60, z + 0.05), (0.40, -0.60, z + 0.05), (0.42, -0.63, z + 0.05), (0.39, -0.65, z + 0.05)], 3), 0.008, M.steel, h); box_ammo((0.26, 0.14, 0.11), (-0.18, -0.50, z + 0.015), h, M.tarp, -3); roll((-0.38, -0.46, z + 0.065), (-0.58, -0.47, z + 0.065), 0.045, h, M.canvas, straps=2)
    # engine amidships aft: exposed block between the fans under a half-missing cowl
    box((0.44, 0.22, 0.20), (-0.62, 0, z + 0.12), M.dark, h, bevel=0.010)
    for s in (-1, 1):
        g = root('bk'); g.parent = h; g.location = (-0.62, s * 0.075, z + 0.21); g.rotation_euler = (D(-s * 38), 0, 0); box((0.40, 0.085, 0.10), (0, 0, 0.035), M.steel, g, bevel=0.006); many([((0.39, 0.10, 0.007), (0, 0, 0.0 + i * 0.019), (0, 0, 0)) for i in range(4)], M.dark, g); box((0.38, 0.065, 0.03), (0, 0, 0.098), M.oxide, g, bevel=0.008)
        [tube(smooth([(-0.76 + i * 0.09, s * 0.155, z + 0.20), (-0.77 + i * 0.085, s * 0.215, z + 0.19), (-0.72 + i * 0.03, s * 0.235, z + 0.15), (-0.60, s * 0.235, z + 0.145)], 4), 0.013, M.oxide, h) for i in range(4)]
    pipes = [exhaust([(-0.60, s * 0.235, z + 0.145), (-0.46, s * 0.235, z + 0.15), (-0.40, s * 0.225, z + 0.22), (-0.385, s * 0.215, z + 0.40 + 0.04 * s)], 0.023, h) for s in (-1, 1)]
    plate((0.22, 0.30, 0.012), (-0.53, 0, z + 0.315), M.rust, h, rot=(0, 5, 0), amp=0.012, rivets=0.075, tint=0.55, s=M.steel); lathe([(0.07, 0), (0.075, 0.01), (0.075, 0.05), (0.06, 0.058), (0.001, 0.062)], M.oxide, h, (-0.735, 0, z + 0.29), n=20); box((0.035, 0.30, 0.20), (-0.35, 0, z + 0.13), M.gap, h, bevel=0); many([((0.010, 0.30, 0.007), (-0.330, 0, z + 0.045 + i * 0.018), (0, 0, 0)) for i in range(10)], M.steel, h); tube([(-0.83, -0.42, z + 0.04), (-0.83, 0.42, z + 0.04)], 0.018, M.steel, h); cyl(0.055, 0.06, (-0.83, 0, z + 0.06), M.dark, h, 'X', n=16)
    for s in (-1, 1): _airscrew(h, s * 0.43, s)
    cyl(0.085, 0.30, (-0.44, -0.30, z + 0.10), M.cream, h, 'X', n=20, bevel=0.016); [torus(0.088, 0.006, (-0.44 + d, -0.30, z + 0.10), M.steel, h, 'X', n=18, seg=5) for d in (-0.08, 0.08)]
    for s in (-1, 1): box((0.03, 0.06, 0.035), (-1.235, s * 0.50, z + 0.03), tail_lens(), h, bevel=0.005)
    signal((0.34, -0.46, z + 0.30), 0.78, h, cloth('g_signal', '#7C4736'), L=0.36, W=0.11, seed=9, aim=170)
    # launcher pedestal: welded drum with gussets
    cyl(0.185, 0.30, (0, 0, z + 0.16), M.rust2, h, n=28, bevel=0.006); sheet([(0, 0), (0.14, 0), (0, 0.22)], 0.014, (0.18, 0, z + 0.01), M.rust2, h, axis='Y', cuts=1); [many([((0.10, 0.014, 0.20), (0.22 * math.cos(D(a)), 0.22 * math.sin(D(a)), z + 0.10), (0, 0, a))], M.rust2, h) for a in (90, 180, 270)]; lathe([(0.235, 0), (0.235, 0.022), (0.12, 0.022)], M.dark, h, (0, 0, z + 0.30), n=36); bolts([(0.215 * math.cos(D(a)), 0.215 * math.sin(D(a)), z + 0.326) for a in range(0, 360, 24)], M.steel, h, r=0.010, h=0.012, n=6)
    # ------------------------------------------------ twin launcher: two tube clusters either side of a gunner and a flak pair
    cyl(0.205, 0.035, (0, 0, 0.018), T.dark, t, n=34, bevel=0.005); plate((0.44, 0.34, 0.014), (-0.10, 0, 0.042), T.dark, t, amp=0.004, rivets=0.09, s=T.steel)
    for s in (-1, 1): sheet([(-0.10, 0.03), (0.16, 0.03), (0.06, 0.30), (-0.04, 0.30)], 0.016, (0.03, s * 0.175, 0), T.rust2, t, axis='Y', amp=0.004); tube([(0.01, s * 0.10, 0.262), (0.01, s * 0.30, 0.262)], 0.024, T.steel, t); cyl(0.045, 0.025, (0.01, s * 0.192, 0.262), T.steel, t, 'Y', n=16, bevel=0.004)
    muz = []
    for s in (-1, 1):
        g = root('pod'); g.parent = t; g.location = (0.0, s * 0.395, 0.275); g.rotation_euler = (0, D(-3.0 if s > 0 else -2.0), D(s * 0.8)); n = 0
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                y, zz = i * 0.072, j * 0.072; L = 0.66 + RNG.uniform(-0.012, 0.012); lathe([(0.0315, -0.30), (0.0315, -0.30 + L), (0.0265, -0.30 + L), (0.0265, -0.30 + L - 0.07)], [T.steel, T.dark, T.oxide][(n * 5 + (s > 0)) % 3], g, (0, y, zz), 'X', n=16); cyl(0.026, 0.004, (0.33, y, zz), T.gap, g, 'X', n=12, bevel=0); n += 1
                if (i, j) not in ((0, 1), (1, -1) if s > 0 else (-1, 0)): lathe([(0.023, 0), (0.021, 0.02), (0.010, 0.042), (0.002, 0.046)], T.rust2, g, (0.318, y, zz), 'X', n=12)
                cyl(0.012, 0.03, (-0.312, y, zz), T.brass, g, 'X', n=8)
        for x in (-0.22, 0.02, 0.27): many([((0.026, 0.232, 0.010), (x, 0, sg * 0.112), (0, 0, 0)) for sg in (-1, 1)] + [((0.026, 0.010, 0.232), (x, sg * 0.112, 0), (0, 0, 0)) for sg in (-1, 1)], T.dark, g)
        plate((0.36, 0.235, 0.010), (-0.06, 0, 0.122), T.rust if s > 0 else T.rust, g, amp=0.012, rivets=0.07, tint=0.55 if s > 0 else 0.46, s=T.steel); plate((0.42, 0.010, 0.22), (-0.04, s * 0.122, 0.0), T.rust2 if s > 0 else T.cream, g, amp=0.012); cable([(-0.32, 0.03, 0.02), (-0.42, 0.0, -0.02), (-0.36, -s * 0.10, -0.10), (-0.16, -s * 0.20, -0.14)], 0.009, T.ink, g); cable([(-0.32, -0.05, -0.05), (-0.39, -0.02, -0.08), (-0.30, -s * 0.12, -0.12), (-0.14, -s * 0.22, -0.16)], 0.007, T.ink, g); muz.append((0.37, round(s * 0.395, 3), 0.295))
    # flak pair, reflector sight, gunner on a tractor seat behind a narrow plate
    for s in (-1, 1): y = s * 0.052; box((0.26, 0.046, 0.06), (0.16, y, 0.300), bare(), t, bevel=0.006); lathe([(0.0165, 0.16), (0.0150, 0.40)], bare(), t, (0.29, y, 0.300), 'X', n=18); barrel([('dark', [(0.022, 0.0), (0.022, 0.16), (0.016, 0.165)]), ('dark', [(0.015, 0.39), (0.0215, 0.43), (0.0215, 0.46), (0.010, 0.46), (0.010, 0.42)])], t, (0.29, y, 0.300), T); many([((0.010, 0.050, 0.050), (0.315 + i * 0.032, y, 0.300), (0, 0, 0)) for i in range(4)], T.dark, t); box_ammo((0.10, 0.07, 0.10), (0.13, s * 0.118, 0.265), t, T.oxide if s > 0 else T.tarp, 0, T)
    sheet([(-0.15, 0), (0.15, 0.01), (0.13, 0.10), (0.04, 0.12), (0.035, 0.07), (-0.035, 0.07), (-0.04, 0.125), (-0.14, 0.10)], 0.012, (0.275, 0, 0.335), T.cream, t, rot=(78, 0, 90), amp=0.008, rivets=0.07, tint=0.46, s=T.steel)
    crew((-0.135, 0.0, 0.13), t, cloth('g_drab', '#9A8B6C'), T.oxide, s=T, lean=8, reach=0.16, hands=0.05, drop=-0.10); legs((-0.13, 0, 0.12), t, T.dark, 0.17, 0.09, s=T); plate((0.030, 0.17, 0.12), (-0.225, 0, 0.17), T.leather, t, rot=(0, -10, 0), amp=0.008); box((0.05, 0.045, 0.05), (0.06, 0, 0.36), T.dark, t, bevel=0.006)
    return dict(hull=h, turret=t, mount=(0.0, 0, 0.785), muzzles=muz, muzzles2=[(0.75, 0.052, 0.30), (0.75, -0.052, 0.30)], exhausts=pipes, lamps=lamps, cell=5.0, lift=0.4, tcell=2.5, tlift=0.2, drum=(0.28, 0.38), blast=[(0.40, 0.55, DECK + 0.02, 0.17), (-0.15, -0.45, DECK + 0.02, 0.18)], slew=-40, size=1.4)
