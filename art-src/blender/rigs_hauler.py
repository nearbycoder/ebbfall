"""Evacuation hauler: a forward-control lorry with a plank bed, drop sides and half an awning. Ten people and whatever they could lift, on their way to high ground."""
from gritkit import *
from rigs_kit import _boat

ZB = 0.605; AX0, AX1 = -1.76, -0.80; HOOPS = (AX0, (AX0 + AX1) / 2, AX1)
def awning(x, a, off=0.0):
    """Point on the canvas. a: degrees round the hoop, 0 starboard edge, 180 port."""
    t = (x - AX0) / (AX1 - AX0); sag = 0.048 * abs(math.sin(math.pi * 2 * t)) ** 0.8; c, s = math.cos(D(a)), math.sin(D(a)); n = 0.016 * mnoise.noise(Vector((x * 3.1, a * 0.035, 5))) + 0.007 * mnoise.noise(Vector((x * 11, a * 0.11, 2)))
    k_ = 1 - sag * 0.8 * s; return Vector((x, -(0.665 + off + n) * k_ * math.copysign(abs(c) ** 0.72, c), ZB + 0.15 + (0.585 + off + n - sag) * abs(s) ** 0.78))
def canvas(parent, m):
    N, K_ = 44, 60; a0, a1 = 24, 152; v = [awning(AX0 - 0.03 + (AX1 - AX0 + 0.06) * i / N, a0 + (a1 - a0) * j / K_) for i in range(N + 1) for j in range(K_ + 1)]; f = []
    for i in range(N):
        for j in range(K_):
            x, y = i / N, j / K_; rag = 0.05 * mnoise.noise(Vector((x * 9, 1, 0))) + 0.03
            if y < rag or (math.hypot((x - 0.83) * 1.0, (y - 0.24) * 1.4) + 0.10 * mnoise.noise(Vector((x * 14, y * 18, 7))) < 0.085): continue
            q = lambda a, b: a * (K_ + 1) + b; f.append((q(i, j), q(i + 1, j), q(i + 1, j + 1), q(i, j + 1)))
    o = mesh(v, f, m, parent); bm_fix(o); o.modifiers.new('s', 'SOLIDIFY').thickness = 0.008; return tag(o, True)
def patch_(x, a, w, d_, m, parent, off=0.010, seed=0):
    """Cloth patch following the awning, stitched round the edge."""
    v = [awning(x + (i / 8 - 0.5) * w + 0.012 * mnoise.noise(Vector((i, j, seed))), a + (j / 8 - 0.5) * d_, off) for i in range(9) for j in range(9)]; tag(mesh(v, [(i * 9 + j, i * 9 + j + 1, i * 9 + j + 10, i * 9 + j + 9) for i in range(8) for j in range(8)], m, parent), True); e = [(t, -1) for t in row_(7)] + [(t, 1) for t in row_(7)] + [(-1, t) for t in row_(7)] + [(1, t) for t in row_(7)]; tag(studs([awning(x + p * w * 0.46, a + q * d_ * 0.46, off + 0.003) for p, q in e], M.rope, parent, 0.0045), True)
def row_(n): return [-1 + 2 * i / (n - 1) for i in range(n)]

def chair(loc, parent, rot=(0, 0, 0), m=None, h_=0.235):
    """Kitchen chair at true size."""
    g = root('chair'); g.parent = parent; g.location = loc; g.rotation_euler = [D(a) for a in rot]; m = m or M.wood; w = 0.20; it = [((0.018, 0.018, h_), (sx * w / 2, sy * w / 2, h_ / 2), (0, 0, 0)) for sx in (-1, 1) for sy in (-1, 1)] + [((w + 0.03, w + 0.03, 0.014), (0, 0, h_), (0, 0, 0))] + [((0.016, 0.016, 0.25), (-w / 2 - 0.012, sy * w / 2, h_ + 0.12), (0, -6, 0)) for sy in (-1, 1)] + [((0.010, w, 0.040), (-w / 2 - 0.018 - i * 0.008, 0, h_ + 0.13 + i * 0.075), (0, -6, 0)) for i in range(2)] + [((0.010, w, 0.012), (sx * w / 2, 0, 0.09), (0, 0, 0)) for sx in (-1, 1)] + [((w, 0.010, 0.012), (0, sy * w / 2, 0.12), (0, 0, 0)) for sy in (-1, 1)]; tag(many(it, m, g, bevel=0.003), True); return g
def bicycle(loc, parent, rot=(0, 0, 0)):
    """Somebody's bicycle, roped to the side. Local X along it, Z up."""
    g = root('bike'); g.parent = parent; g.location = loc; g.rotation_euler = [D(a) for a in rot]; R = 0.162; fr = M.teal; f, b = (0.275, 0, R), (-0.265, 0, R); bb = (-0.045, 0, R - 0.012); st, hd = (-0.105, 0, 0.385), (0.185, 0, 0.395)
    for c in (f, b): tag(torus(R, 0.0075, c, M.rubber, g, 'Y', n=30, seg=6), True); tag(torus(R - 0.011, 0.004, c, M.steel, g, 'Y', n=28, seg=5), True); [rod([c, (c[0] + (R - 0.01) * math.cos(D(a)), 0.0, c[2] + (R - 0.01) * math.sin(D(a)))], 0.0016, M.steel, g) for a in range(0, 360, 24)]; tag(cyl(0.011, 0.04, c, M.steel, g, 'Y', n=10), True)
    for p, q, r in ((bb, st, 0.008), (bb, hd, 0.009), (st, hd, 0.008), (b, bb, 0.006), (b, st, 0.0055), (hd, f, 0.007), (st, (-0.115, 0, 0.43), 0.006), (hd, (0.175, 0, 0.445), 0.006)): rod([p, q], r, fr, g)
    rod([(0.135, -0.11, 0.455), (0.185, -0.06, 0.450), (0.185, 0.06, 0.450), (0.135, 0.11, 0.455)], 0.006, M.steel, g); tag(box((0.115, 0.055, 0.022), (-0.125, 0, 0.440), M.leather, g, bevel=0.008, taper=(0.8, 0.7)), True); tag(torus(0.036, 0.004, bb, M.steel, g, 'Y', n=18, seg=5), True); rod([(bb[0] - 0.05, -0.03, bb[2] - 0.05), (bb[0] + 0.05, 0.03, bb[2] + 0.05)], 0.005, M.steel, g); rod([(0.30, 0, 0.345), (0.40, 0, 0.30)], 0.004, M.steel, g); tag(many([((0.16, 0.085, 0.006), (-0.25, 0, 0.345), (0, 0, 0))], M.steel, g), True); return g
def side(x0, x1, s, m, parent, tint=0.5, z=None, tilt=0, boards=2):
    """Drop side: boards on iron straps, hinged at the floor."""
    g = root('plate'); g['keep'] = True; g.parent = parent; g.location = ((x0 + x1) / 2, s * 0.700, ZB - 0.010 if z is None else z); g.rotation_euler = (D(s * tilt), 0, 0); L = x1 - x0 - 0.02; h_ = 0.175
    for i in range(boards): o = dent(tag(box((L, 0.022, h_ / boards * 0.955), (RNG.uniform(-.006, .006), 0, h_ * (i + 0.5) / boards), m, g, rot=(RNG.uniform(-2, 2), RNG.uniform(-0.4, 0.4), 0), bevel=0.003), tint=tint + RNG.uniform(-.07, .07)), 0.006, 2.5, 4, i + x0)
    many([((0.030, 0.030, h_ + 0.016), (x, 0, h_ / 2), (0, 0, 0)) for x in (-L * 0.42, -L * 0.02, L * 0.40)], M.dark, g, bevel=0.002); bolts([(x, s * 0.018, h_ * q) for x in (-L * 0.42, -L * 0.02, L * 0.40) for q in (0.25, 0.75)], M.steel, g, r=0.007, h=0.010, axis='Y', n=6); return g

def dog(loc, parent, rot=0):
    """Asleep, or pretending to be."""
    g = root('dog'); g.parent = parent; g.location = loc; g.rotation_euler = (0, 0, D(rot)); m, d = cloth('ochre'), cloth('brown'); t = lambda o: tag(o, True); t(ball(0.062, (0, 0, 0.040), m, g, scale=(1.35, 0.85, 0.68), n=16)); t(ball(0.048, (-0.060, 0.012, 0.038), m, g, scale=(1.0, 1.05, 0.80), n=14)); t(ball(0.032, (0.085, 0.045, 0.036), m, g, scale=(1.1, 0.9, 0.95), n=14)); t(ball(0.018, (0.102, 0.076, 0.026), d, g, scale=(0.9, 1.3, 0.8), n=10)); [t(ball(0.014, (0.074 + q * 0.030, 0.036 - q * 0.02, 0.060), d, g, scale=(0.7, 1.2, 0.5), n=8)) for q in (-0.6, 0.8)]; limb([(0.05, 0.02, 0.018), (0.07, 0.075, 0.012), (0.045, 0.105, 0.010)], 0.015, 0.010, m, g); limb([(-0.07, 0.03, 0.016), (-0.03, 0.085, 0.012), (0.01, 0.10, 0.010)], 0.018, 0.010, m, g); limb([(-0.10, 0.0, 0.03), (-0.115, 0.05, 0.015), (-0.08, 0.095, 0.010)], 0.012, 0.005, d, g); return g

def build(deployed=False):
    h = root('hull'); r = 0.275; zf = ZB + 0.010
    # frame and six wheels
    for s in (-1, 1): box((3.10, 0.050, 0.090), (-0.10, s * 0.245, 0.435), M.rust2, h, bevel=0.005); many([((0.58, 0.030, 0.022), (-0.98, s * 0.36, 0.32 + i * 0.016), (0, 0, 0)) for i in range(4)] + [((0.10, 0.025, 0.028), (-0.98, s * 0.58, 0.36), (0, 0, 0))], M.dark, h)
    for x in (1.20, -0.68, -1.28): cyl(0.034, 1.08, (x, 0, r), M.dark, h, 'Y', n=14); ball(0.095, (x, 0, r), M.dark, h, n=16) if x < 0 else None
    for s in (-1, 1):
        wheel_tyre(r, 0.165, (1.20, s * 0.575, r), h, hubm=M.teal, side=s, dish=0.30, worn=0.6)
        for x in (-0.68, -1.28): wheel_tyre(r * RNG.uniform(0.985, 1.0), 0.150, (x, s * 0.640, r), h, hubm=M.cream if (x < -1) and s > 0 else M.oxide, side=s, dish=0.25, worn=0.4); wheel_tyre(r, 0.145, (x, s * 0.468, r), h, hubm=M.oxide, side=s, dish=0.1, worn=0.3)
        plate((1.20, 0.10, 0.012), (-0.98, s * 0.690, 0.560), M.rust2, h, rot=(s * -14, 0, 0), amp=0.016); plate((0.18, 0.25, 0.012), (-1.72, s * 0.600, 0.50), M.rubber, h, rot=(0, -78, 0), amp=0.02)
    # bed: worn planks on cross-bearers, a few replaced
    many([((0.055, 1.36, 0.055), (x, 0, ZB - 0.052), (0, 0, 0)) for x in (-1.70, -1.30, -0.90, -0.50, -0.10, 0.30, 0.70)], M.rust2, h, bevel=0.003); n = 12; w = 1.37 / n
    for i in range(n): tag(box((2.70 + RNG.uniform(-.03, .03), w * 0.94, 0.022), (-0.455, -0.685 + w * (i + 0.5), ZB - 0.012 + RNG.uniform(-.002, .003)), M.wood if i not in (3, 8) else M.oxide, h, rot=(RNG.uniform(-1, 1), 0, RNG.uniform(-0.15, 0.15)), bevel=0.003), tint=RNG.uniform(0.48, 0.86))
    bolts([(x, -0.685 + w * (i + 0.5) + q, ZB + 0.002) for x in (-1.30, -0.90, -0.50, -0.10, 0.30) for i in range(n) for q in (-0.025, 0.025)], M.dark, h, r=0.006, h=0.006, n=6); stain('wear', (-0.30, 0.02, ZB + 0.0035), 0.46, 1.10, h); stain('oil', (0.10, -0.10, ZB + 0.0035), 0.40, 0.46, h)
    # drop sides: two are the lorry's own, one is somebody's front door, one has been let down and chained
    side(-1.80, -0.92, -1, M.teal, h, 0.55); side(-0.92, -0.02, -1, M.teal, h, 0.46); side(-0.02, 0.88, -1, M.rust, h, 0.52); side(-1.80, -0.92, 1, M.rust, h, 0.50); side(0.02, 0.88, 1, M.teal, h, 0.50)
    g = root('plate'); g['keep'] = True; g.parent = h; g.location = (-0.45, 0.705, ZB + 0.085); g.rotation_euler = (D(90), 0, 0); dm = M.cream; box((0.92, 0.215, 0.020), (0, 0, 0), dm, g, bevel=0.003); many([((0.40, 0.022, 0.012), (sx * 0.22, sy * 0.076, -0.014), (0, 0, 0)) for sx in (-1, 1) for sy in (-1, 1)] + [((0.022, 0.17, 0.012), (x, 0, -0.014), (0, 0, 0)) for x in (-0.42, -0.02, 0.02, 0.42)], dm, g, bevel=0.002); ball(0.016, (0.40, 0.0, -0.030), M.brass, g, n=10)
    for s in (-1, 1): many([((0.032, 0.030, 0.30), (x, s * 0.712, ZB + 0.055), (0, 0, 0)) for x in (-1.80, -0.92, 0.0, 0.88)], M.dark, h, bevel=0.003)
    side_ = root('tail'); side_.parent = h; box((0.022, 1.36, 0.16), (-1.822, 0, ZB - 0.105), M.rust, h, rot=(0, 4, 0), bevel=0.003); many([((0.030, 0.030, 0.18), (-1.832, y, ZB - 0.10), (0, 4, 0)) for y in (-0.5, 0, 0.5)], M.dark, h, bevel=0.002)        # tailboard let down, chained short
    for s in (-1, 1): chain((-1.80, s * 0.69, ZB + 0.17), (-1.835, s * 0.62, ZB - 0.05), h, 0.01, r=0.006, link=0.040)
    # headboard rack behind the cab
    many([((0.020, 1.36, 0.050), (0.90, 0, ZB + 0.10 + i * 0.095), (RNG.uniform(-1, 1), 0, 0)) for i in range(5)] + [((0.030, 0.030, 0.56), (0.915, y, ZB + 0.26), (0, 0, 0)) for y in (-0.66, -0.22, 0.22, 0.66)], M.wood, h, bevel=0.003)
    # ------------------------------------------------ cab, bilge green, flat-fronted
    prism([(0.97, 0.50), (1.60, 0.50), (1.635, 0.80), (1.565, 1.185), (0.97, 1.200)], 0.98, (0, 0, 0), M.teal, h, axis='Y', bevel=0.012); plate((0.66, 1.02, 0.014), (1.27, 0, 1.206), M.cream, h, rot=(0, 1.2, 0), tint=0.46, rivets=0.11); rod([(0.95, -0.51, 1.205), (1.60, -0.51, 1.192), (1.60, 0.51, 1.192), (0.95, 0.51, 1.205)], 0.007, M.dark, h)
    for y, sh in ((0.235, M.rust), (-0.235, None)): pane((1.6055, y, 0.990), 0.39, 0.250, h, (0, 79.7, 0), shut=sh)
    plate((0.15, 1.00, 0.010), (1.655, 0, 1.165), M.rust2, h, rot=(0, 14, 0), amp=0.012, tint=0.5); box((0.020, 0.46, 0.22), (1.632, 0, 0.655), M.gap, h, rot=(0, -6, 0), bevel=0); many([((0.014, 0.48, 0.013), (1.645, 0, 0.565 + i * 0.036), (0, RNG.uniform(-10, 10), RNG.uniform(-0.6, 0.6))) for i in range(6)], M.steel, h)
    for s in (-1, 1):
        plate((0.44, 0.40, 0.014), (1.27, s * 0.497, 0.790), M.rust if s < 0 else M.teal, h, rot=(90 * s, 0, 0), tint=0.50, amp=0.012); pane((1.27, s * 0.498, 1.055), 0.30, 0.17, h, (90, 0, 90) if s > 0 else (90, 180, 90)); rod([(1.12, s * 0.508, 0.86), (1.12, s * 0.528, 0.86), (1.19, s * 0.528, 0.86), (1.19, s * 0.508, 0.86)], 0.005, M.steel, h); stain_patch('bleed', lambda u, v, s=s: (1.10 + v * 0.34, s * 0.5095, 0.98 - u * 0.36), h)
        prism([(0.92, 0.46), (0.98, 0.575), (1.42, 0.580), (1.50, 0.46), (1.48, 0.45), (1.41, 0.565), (0.99, 0.560), (0.94, 0.45)], 0.20, (0, s * 0.585, 0), M.rust if s > 0 else M.teal, h, axis='Y', bevel=0.003); rod([(1.58, s * 0.50, 0.92), (1.70, s * 0.66, 0.96), (1.70, s * 0.66, 1.12)], 0.006, M.steel, h); box((0.010, 0.075, 0.125), (1.702, s * 0.665, 1.08), M.dark, h, bevel=0.003); torus(0.038, 0.011, (1.700, s * 0.22, 0.40), M.steel, h, 'Y', n=14, seg=6)
    prism([(0, 0), (0.05, 0), (0.05, 0.11), (0, 0.11), (0.0, 0.095), (0.035, 0.095), (0.035, 0.015), (0, 0.015)], 1.20, (1.655, 0, 0.365), M.rust2, h, axis='Y', bevel=0.003); old_tyre((1.745, 0.0, 0.400), 0.130, h, axis='X'); lash([(1.700, -0.04, 0.48), (1.745, -0.03, 0.52), (1.750, 0.03, 0.52), (1.700, 0.04, 0.48)], h, 0.007)
    lamps = [(1.685, 0.47, 0.600), (1.685, -0.47, 0.600)]
    for x, y, z in lamps: lamp((x - 0.015, y, z), 0.048, h, m=M.dark); rod([(1.60, y, z), (x - 0.03, y, z)], 0.010, M.dark, h)
    exhaust([(0.94, -0.56, 0.48), (0.955, -0.56, 0.70), (0.950, -0.56, 1.22), (0.935, -0.575, 1.27)], 0.022, h); pipe = (0.925, -0.585, 1.295); stain('soot', (1.02, -0.50, 1.222), 0.34, 0.44, h, 22, 1.2, clip=(0.95, 1.6, -0.5, 0.5))
    # cab roof rack: suitcases, an upturned chair, bedding, all of it roped by somebody in a hurry
    rr = [(1.00, -0.43), (1.54, -0.43), (1.54, 0.43), (1.00, 0.43), (1.00, -0.43)]; rod([(x, y, 1.275) for x, y in rr], 0.007, M.steel, h); [rod([(x, y, 1.20), (x, y, 1.275)], 0.006, M.steel, h) for x, y in rr[:4] + [(1.27, -0.43), (1.27, 0.43)]]
    case((0.32, 0.21, 0.085), (1.28, -0.26, 1.222), h, M.leather, (0, 0, 82)); sack((1.27, -0.27, 1.350), (0.30, 0.20, 0.13), h, cloth('brick'), (0, 0, 97), 1); mattress((1.275, 0.12, 1.268), (0.50, 0.60, 0.085), h, (0, 2, 3), ticking(), 0.0, 8); roll((1.10, 0.02, 1.350), (1.46, 0.05, 1.350), 0.050, h, cloth('blue')); chair((1.30, 0.27, 1.530), h, (180, 0, 12), M.wood, 0.200); lash([(1.00, -0.36, 1.275), (1.10, -0.28, 1.395), (1.22, -0.05, 1.390), (1.20, 0.22, 1.400), (1.00, 0.40, 1.275)], h); lash([(1.54, -0.34, 1.275), (1.42, -0.26, 1.400), (1.38, 0.02, 1.395), (1.42, 0.24, 1.400), (1.54, 0.38, 1.275)], h)
    # ------------------------------------------------ the awning: three bent pipes, patched sailcloth, lamp hung in its mouth
    for x in HOOPS: tube([tuple(awning(x, a, -0.006)) for a in range(8, 173, 6)] + [(x, 0.700, ZB + 0.10)], 0.011, M.steel, h); tube([tuple(awning(x, 10, -0.006)), (x, -0.700, ZB + 0.10)], 0.011, M.steel, h)
    rod([tuple(awning(x, 90, -0.004)) for x in HOOPS], 0.009, M.steel, h); cm = M.canvas; canvas(h, cm)
    for x, a, w, d_, m, sd in ((-0.97, 124, 0.22, 24, cloth('brick'), 1), (-1.60, 52, 0.17, 18, cloth('bone'), 2), (-0.92, 70, 0.12, 13, cloth('leather'), 4)): patch_(x, a, w, d_, m, h, seed=sd)
    tag(decal(_boat, 0.54, fabric('cl_mark', '#3A4C47', 0.5, 0.30), h, lambda u, v: awning(-1.36 + v, 93 - math.degrees(u / 0.60), 0.0075), 170, 0.46), True)
    for x in (-1.50, -1.06): lash([(x, -0.705, ZB + 0.06)] + [tuple(awning(x + 0.02 * math.sin(a), a, 0.008)) for a in (24, 50, 80, 110, 140, 152)] + [(x, 0.715, ZB + 0.06)], h, 0.006)
    stain_patch('run', lambda u, v: awning(-1.20 - v * 0.5, 96 + u * 52, 0.006), h); stain_patch('run', lambda u, v: awning(-1.0 - v * 0.4, 84 - u * 50, 0.006), h); [roll(tuple(awning(AX0 + 0.04, a, 0.012)), tuple(awning(AX1 - 0.02, a, 0.012)), 0.026, h, cm, straps=4) for a in (153,)]
    lantern((AX1 + 0.010, 0.03, ZB + 0.555), h); rod([(AX1 + 0.01, 0.03, ZB + 0.675), tuple(awning(AX1, 91, -0.01))], 0.003, M.steel, h)
    # ------------------------------------------------ people. Two rows facing each other, the oldest in the only chair, the youngest in the brightest coat
    zs = ZB + 0.165
    many([((1.36, 0.20, 0.018), (0.14, s * 0.555, ZB + 0.142), (0, 0, 0)) for s in (-1, 1)] + [((0.02, 0.18, 0.13), (x, s * 0.555, ZB + 0.068), (0, 0, 0)) for s in (-1, 1) for x in (-0.48, 0.14, 0.76)], M.wood, h, bevel=0.003)
    chair((0.60, 0.02, ZB), h, (0, 0, 176), None, 0.175); human((0.60, 0.02, ZB + 0.205), h, 'plum', ('shawl', 'bone'), 176, 'lap', 2, 0.93, lean=6, legs='black', hair='white'); tag(tarp((0.30, 0.28, 0.055), (0.46, 0.02, ZB + 0.195), h, cloth('brick'), seed=4, rot=4, folds=1.6), True)
    lash([(0.70, -0.10, ZB + 0.30), (0.885, -0.16, ZB + 0.30)], h); lash([(0.70, 0.13, ZB + 0.30), (0.885, 0.20, ZB + 0.30)], h)
    human((0.34, 0.540, zs), h, 'blue', ('cap', 'brown'), -96, 'lap', 1, legs='brown', hair='grey', look_=10)
    def baby(g): tag(ball(0.060, (0.105, 0.01, 0.125), cloth('bone'), g, scale=(0.75, 1.55, 0.72), n=16), True); tag(ball(0.027, (0.105, 0.085, 0.145), skin(0), g, n=12), True)
    human((-0.02, 0.545, zs), h, 'green', ('hair', None), -84, 'hold', 0, 0.97, legs='grey', hair='brown', hold=baby, look_=-12, lean=3)
    human((-0.40, 0.540, zs), h, 'canvas', ('wool', 'navy'), -100, 'lap', 3, legs='navy', look_=24)
    human((0.46, -0.545, zs), h, 'ochre', ('brim', 'brown'), 84, 'lap', 0, legs='brown', hair='grey', lean=4)
    human((0.10, -0.545, zs), h, 'grey', ('shawl', 'brick'), 98, 'lap', 1, 0.96, legs='plum', look_=20)
    human((-0.16, -0.500, zs - 0.01), h, 'yellow', ('hood', 'yellow'), 70, 'knees', 0, 0.68, legs='navy')           # the child
    human((-0.50, -0.545, zs), h, 'bone', ('hair', None), 104, 'lap', 2, legs='brown', hair='black', look_=-20)
    mattress((-1.18, 0.26, ZB + 0.055), (0.95, 0.46, 0.085), h, (0, 0, 2), seed=2); human((-0.90, 0.26, ZB + 0.115), h, 'canvas', ('bun', None), -22, 'knees', 1, 0.95, legs='brown', hair='white')
    human((-1.70, -0.30, ZB + 0.030), h, 'brick', ('cap', 'black'), 186, 'lap', 3, legs='grey', hair='black')         # riding the tailboard, boots hanging
    # ------------------------------------------------ what they brought
    slatbox((0.28, 0.20, 0.15), (-0.28, 0.06, ZB + 0.002), h, 8); sack((-0.28, 0.06, ZB + 0.205), (0.26, 0.19, 0.13), h, cloth('ochre'), (0, 0, 30), 1); case((0.30, 0.20, 0.085), (0.14, -0.02, ZB + 0.002), h, M.leather, (0, 0, 78)); case((0.26, 0.17, 0.075), (0.15, -0.03, ZB + 0.088), h, M.tarp, (0, 0, 100)); lantern((0.15, -0.03, ZB + 0.164), h, lit=False); sack((-0.62, 0.05, ZB + 0.085), (0.34, 0.25, 0.18), h, cloth('blue'), (0, 0, -24), 2); sack((-0.60, -0.16, ZB + 0.070), (0.26, 0.20, 0.15), h, cloth('bone'), (0, 0, 40), 1)
    mattress((-1.16, -0.36, ZB + 0.150), (0.62, 0.34, 0.075), h, (0, -8, -4), ticking('tick2', '#857B66', '#6A4038', 30), 0.05, 5); slatbox((0.30, 0.24, 0.16), (-1.26, -0.36, ZB), h, -3); roll((-1.60, 0.14, ZB + 0.07), (-1.60, 0.58, ZB + 0.07), 0.062, h, cloth('green')); bucket((-1.52, -0.02, ZB + 0.004), h, M.cream)
    lathe([(0.11, 0.0), (0.155, 0.10), (0.162, 0.10), (0.162, 0.092), (0.150, 0.085)], M.steel, h, (-0.72, 0.42, ZB + 0.004), n=28); sack((-0.72, 0.42, ZB + 0.095), (0.22, 0.20, 0.10), h, cloth('grey'), (0, 0, 60), 1)
    bicycle((0.36, -0.800, ZB - 0.185), h, (7, 0, 0)); lash([(0.52, -0.715, ZB + 0.15), (0.52, -0.825, ZB + 0.16), (0.53, -0.83, ZB + 0.03), (0.52, -0.715, ZB + 0.02)], h); lash([(0.24, -0.715, ZB + 0.16), (0.24, -0.835, ZB + 0.17), (0.25, -0.83, ZB + 0.02), (0.24, -0.715, ZB + 0.02)], h)
    dog((0.30, 0.17, ZB + 0.004), h, 150)
    ld = [(0.10, 0.775, ZB - 0.02), (0.84, 0.780, ZB + 0.02)]; [rod([(ld[0][0], ld[0][1], ld[0][2] + q), (ld[1][0], ld[1][1], ld[1][2] + q)], 0.010, M.wood, h) for q in (0, 0.13)]; [rod([(0.10 + i * 0.105 + 0.03, 0.776, ZB - 0.02 + i * 0.0055), (0.10 + i * 0.105 + 0.03, 0.776, ZB + 0.11 + i * 0.0055)], 0.007, M.wood, h) for i in range(7)]; bucket((-0.06, 0.800, ZB - 0.145), h, M.steel, 0.052, 0.095); rod([(-0.06, 0.735, ZB + 0.02), (-0.06, 0.80, ZB - 0.03)], 0.005, M.steel, h)
    plate((0.46, 0.13, 0.012), (0.22, 0.64, 0.400), M.steel, h, amp=0.01); [can((0.08 + i * 0.10, 0.64, 0.408), h, getattr(M, m), rot=(0, 0, RNG.uniform(-4, 4))) for i, m in enumerate(('tank', 'oxide', 'cream', 'tank'))]; cyl(0.115, 0.44, (0.30, -0.52, 0.375), M.oxide, h, 'X', n=24, bevel=0.010); wheel_tyre(0.0001 + 0.20, 0.12, (-0.22, -0.55, 0.36), h, hubm=M.rust2, dish=0.2, worn=0.2)
    many([((0.012, 0.06, 0.032), (-1.845, s * 0.56, 0.44), (0, 0, 0)) for s in (-1, 1)], simple('g_tail', '#6E1A12', rough=0.25, emit=0.12, spec=0.8), h); whip((1.02, 0.46, 1.21), 0.60, h, M, -12)
    return dict(hull=h, turret=None, mount=(0, 0, 1.0), muzzles=[(0, 0, 1.0)], exhausts=[pipe], lamps=lamps, cell=6.0, lift=0.4, blast=[(1.28, 0.10, 1.21, 0.24), (-0.30, -0.10, ZB + 0.0, 0.36)], bleach=[(-1.20, 0.1, ZB, 0.22)], size=1.72)
