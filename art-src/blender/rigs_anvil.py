"""Anvil: siege truck. Cab-forward eight-wheeler with a louvred armour screen, bare ladder frame, shell racks and a loading davit amidships, a short heavy mortar in an open cradle over the rear bogie.
Dig in: four folding outriggers swing down on screw jacks and a recoil spade bites the ground behind."""
from rigs_akit import *

XS, WY, WR, WW = (1.34, 0.66, -0.64, -1.32), 0.66, 0.315, 0.235
EL, TP, TL = 52, (-0.06, 0.40), 0.80      # barrel elevation, trunnion (x, z) above the mount, muzzle distance along the tube

def _frame(h):
    """Ladder frame, axles, springs, propshaft: the truck's bones are on show between cab and mortar."""
    for s in (-1, 1):
        many([((3.62, 0.016, 0.15), (-0.06, s * 0.235, 0.485), (0, 0, 0)), ((3.62, 0.055, 0.014), (-0.06, s * 0.215, 0.557), (0, 0, 0)), ((3.62, 0.055, 0.014), (-0.06, s * 0.215, 0.413), (0, 0, 0))], M.rust2, h, bevel=0.003); bolts([(x, s * 0.246, z) for x in [-1.75 + i * 0.125 for i in range(29)] for z in (0.455, 0.515)], M.steel, h, r=0.009, h=0.010, axis='Y', n=6)
        for x in XS:
            L = 0.30; [many([((L * (1 - i * 0.17), 0.045, 0.011), (x, s * 0.33, 0.375 - i * 0.013), (0, 0, 0))], M.dark, h) for i in range(4)]; many([((0.05, 0.06, 0.07), (x + q * 0.155, s * 0.30, 0.425), (0, 0, 0)) for q in (-1, 1)] + [((0.030, 0.065, 0.10), (x, s * 0.33, 0.355), (0, 0, 0))], M.steel, h, bevel=0.004)
            cyl(0.085, 0.07, (x, s * (WY - 0.14), WR), M.dark, h, 'Y', n=20)
    for x in (1.62, 1.00, 0.36, 0.06, -0.30, -0.98, -1.62): box((0.07, 0.43, 0.11), (x, 0, 0.485), M.rust2, h, bevel=0.005)
    for i, x in enumerate(XS):
        cyl(0.040, 2 * WY - 0.2, (x, 0, WR), M.dark, h, 'Y', n=14); ball(0.092, (x, 0.02, WR), M.oxide, h, scale=(1.1, 0.95, 1), n=16); cyl(0.036, 0.10, (x - 0.09, 0.02, WR + 0.01), M.steel, h, 'X', n=12)
        for s in (-1, 1): w = wheel(WR, WW, (x, s * WY, WR), h, hubm=[M.oxide, M.cream, M.rust2, M.steel, M.oxide, M.oxide, M.cream, M.rust2][i * 2 + (s > 0)], side=s, lugs=22, worn=1.2 if (i, s) not in ((1, -1), (3, 1)) else 0.45, holes=8, nuts=8); w.rotation_euler = (0, 0, D([5, 3.5, 0, 0][i]))
    tube([(1.0, 0.02, 0.37), (0.40, 0.02, 0.40), (-0.16, 0.02, 0.40), (-0.55, 0.02, 0.33)], 0.022, M.steel, h); tube([(-0.72, 0.02, 0.33), (-1.24, 0.02, 0.33)], 0.020, M.steel, h); box((0.24, 0.20, 0.17), (0.18, 0.02, 0.42), M.dark, h, bevel=0.012); cyl(0.07, 0.04, (0.32, 0.02, 0.42), M.steel, h, 'X', n=16)      # transfer box
    for x, y, r, L, m in ((-0.06, 0.13, 0.045, 0.26, 'oxide'), (-0.06, -0.12, 0.045, 0.26, 'teal')): cyl(r, L, (x, y, 0.60), getattr(M, m), h, 'X', n=18, bevel=0.012)       # air bottles
    cable([(0.92, 0.17, 0.57), (0.40, 0.16, 0.575), (0.0, 0.17, 0.57), (-0.40, 0.17, 0.575), (-1.6, 0.16, 0.57)], 0.0075, M.ink, h); cable([(0.92, -0.17, 0.57), (0.50, -0.18, 0.58), (-0.1, -0.16, 0.57), (-0.5, -0.17, 0.57)], 0.006, M.copper, h)

def _cab(h):
    """Flat-fronted cab of welded plate; the windscreen is a steel louvre, the side glass a slot."""
    g = root('cab'); g.parent = h; W = 0.54; prof = [(0.98, 0.50), (1.80, 0.50), (1.855, 0.60), (1.855, 0.83), (1.70, 1.19), (1.00, 1.22), (0.96, 1.18)]
    dent(tag(prism(prof, 2 * W, (0, 0, 0), M.rust, g, axis='Y', bevel=0.006), tint=0.50), 0.007, 2.4, 3, 2); plate((0.66, 2 * W - 0.02, 0.014), (1.345, 0, 1.213), M.rust, g, rot=(0, 2.5, 0), amp=0.005, tint=0.57, rivets=0.10, s=M.steel)
    for a, b in (((1.855, -W, 0.83), (1.70, -W, 1.19)), ((1.855, W, 0.83), (1.70, W, 1.19)), ((1.70, -W, 1.195), (1.70, W, 1.195)), ((1.855, -W, 0.60), (1.855, W, 0.60)), ((1.855, -W, 0.60), (1.855, -W, 0.83)), ((1.855, W, 0.60), (1.855, W, 0.83))): weld(a, b, g, 0.010)
    # screen: dark opening, frame, louvre blades bent open by the driver, wipers long gone
    nx, nz = math.cos(D(23.4)), math.sin(D(23.4)); c = Vector((1.778, 0, 1.01)); many([((0.010, 0.94, 0.27), c + Vector((nx, 0, nz)) * 0.004, (0, -23.4, 0))], M.gap, g); up = Vector((-nz, 0, nx))
    many([((0.034, 0.96, 0.020), c + up * q + Vector((nx, 0, nz)) * 0.012, (0, -23.4, 0)) for q in (-0.142, 0.142)] + [((0.036, 0.022, 0.30), c + Vector((nx, 0, nz)) * 0.012 + Vector((0, y, 0)), (0, -23.4, 0)) for y in (-0.48, -0.02, 0.48)], M.rust2, g, bevel=0.004)
    for s in (-1, 1): many([((0.052, 0.435, 0.0085), c + up * (-0.108 + i * 0.036) + Vector((nx, 0, nz)) * 0.024 + Vector((0, s * 0.245 - 0.01, 0)), (RNG.uniform(-1.0, 1.0), (-78 if (s, i) not in ((1, 3), (1, 4)) else -30) + RNG.uniform(-6, 6), RNG.uniform(-1, 1))) for i in range(7)], M.steel, g)
    # nose: hook plate, grille bars, number, I-beam bumper with bites out of it
    many([((0.012, 0.50, 0.16), (1.862, 0, 0.72), (0, 0, 0))], M.gap, g); many([((0.020, 0.022, 0.17), (1.870, -0.23 + i * 0.046, 0.72), (0, 0, RNG.uniform(-8, 8))) for i in range(11)], M.steel, g); stencil('8', 0.24, (1.42, 0.30, 1.2185), M.mark, g, pitch=2.5, bold=0.003)
    many([((0.016, 1.34, 0.17), (1.955, 0, 0.47), (0, 0, 0)), ((0.075, 1.34, 0.016), (1.955, 0, 0.548), (0, 0.8, 0)), ((0.075, 1.34, 0.016), (1.955, 0, 0.392), (0, -1.5, 0))], M.dark, h, bevel=0.003); [box((0.12, 0.05, 0.10), (1.90, s * 0.24, 0.47), M.dark, h, bevel=0.005) for s in (-1, 1)]; [torus(0.036, 0.011, (2.00, s * 0.40, 0.47), M.steel, h, 'Y', n=14, seg=6) for s in (-1, 1)]; cable([(2.01, 0.40, 0.44), (2.02, 0.22, 0.40), (2.01, 0.02, 0.43), (2.02, -0.20, 0.385), (2.01, -0.40, 0.44)], 0.012, M.steel, h); rope_coil((1.965, 0.16, 0.57), 0.060, h, r=0.009)
    lamps = [(1.925, 0.42, 0.655), (1.91, -0.42, 0.655)]; lamp((1.895, 0.42, 0.655), 0.056, g, m=M.dark); lamp((1.885, -0.42, 0.655), 0.050, g, m=M.steel)
    for s in (-1, 1): [rod([(1.89, s * 0.42 + a, 0.585), (1.965, s * 0.42 + a, 0.655), (1.89, s * 0.42 + a, 0.725)], 0.005, M.steel, g) for a in (-0.03, 0.03)]
    for s in (-1, 1):       # doors, slots, steps, mirrors (one is a shaving glass)
        many([((0.22, 0.010, 0.07), (1.46, s * (W + 0.003), 1.03), (0, 0, 0))], M.gap, g); many([((0.26, 0.022, 0.012), (1.46, s * (W + 0.008), 1.03 + q), (0, 0, 0)) for q in (-0.042, 0.042)], M.steel, g); plate((0.26, 0.012, 0.075), (1.46, s * (W + 0.035), 1.105), M.rust2 if s > 0 else M.cream, g, rot=(s * 58, 0, 0), amp=0.006)
        for x in (1.20, 1.66): seam((x, s * (W + 0.004), 0.52), (x, s * (W + 0.004), 1.15), g, 0.010)
        seam((1.20, s * (W + 0.004), 1.15), (1.66, s * (W + 0.004), 1.15), g, 0.010); many([((0.07, 0.016, 0.014), (1.27, s * (W + 0.014), 0.86), (0, 0, 0))], M.steel, g); [many([((0.03, 0.02, 0.05), (1.67, s * (W + 0.010), z), (0, 0, 0))], M.dark, g) for z in (0.66, 1.06)]
        rod([(1.70, s * W, 1.10), (1.76, s * (W + 0.13), 1.13), (1.76, s * (W + 0.13), 0.98)], 0.006, M.steel, g); plate((0.012, 0.075, 0.12 if s > 0 else 0.09), (1.755, s * (W + 0.14), 1.055), M.dark, g, amp=0.002)
        folded(XS[0], s * WY, WR, WR + 0.085, 0.27, 18, 150, M.rust if s > 0 else M.teal, h, s, n=4, amp=0.012, torn=s < 0); folded(XS[1], s * WY, WR, WR + 0.085, 0.27, 34, 148, M.rust2 if s > 0 else M.rust, h, s, n=4, amp=0.012)
    plate((0.30, 0.012, 0.36), (1.02, -W - 0.015, 0.86), M.cream, g, amp=0.014, rivets=0, tint=0.44)
    # roof: hatch, rack of kit, horn, aerial
    port(1.48, -0.24, 1.215, 0.125, M.rust2, g, rot=175); periscope(1.64, -0.20, 1.205, g); rod([(1.03, 0.12, 1.22), (1.03, 0.12, 1.30), (1.03, 0.50, 1.30), (1.03, 0.50, 1.22)], 0.007, M.steel, g); rod([(1.30, 0.50, 1.215), (1.30, 0.50, 1.29), (1.03, 0.50, 1.30)], 0.007, M.steel, g); roll((1.10, 0.10, 1.265), (1.10, 0.48, 1.265), 0.052, g, M.tarp, straps=3); box_ammo((0.20, 0.15, 0.09), (1.10, -0.10, 1.222), g, M.wood, 5); roll((1.06, -0.46, 1.255), (1.26, -0.45, 1.255), 0.040, g, M.canvas, straps=2); lathe([(0.012, 0), (0.016, 0.07), (0.042, 0.13), (0.044, 0.135)], M.brass, g, (1.62, 0.12, 1.235), 'X', n=14)
    signal((1.02, -0.50, 1.20), 0.62, h, cloth('g_signal', '#7C4736'), L=0.34, W=0.11, seed=21, aim=174)
    # behind the cab: stack with a burnt shroud, snorkel with a can filter, spare wheel on end
    pipe = exhaust([(0.90, -0.44, 0.60), (0.895, -0.44, 0.90), (0.89, -0.44, 1.30), (0.865, -0.44, 1.40)], 0.030, h); lathe([(0.046, 0), (0.046, 0.32)], M.steel, h, (0.893, -0.44, 0.84), n=18, cap=False); many([((0.005, 0.030, 0.012), (0.893 + 0.047 * math.cos(D(a)), -0.44 + 0.047 * math.sin(D(a)), 0.88 + i * 0.045), (0, 0, a)) for i in range(6) for a in (200, 240, 280, 320)], M.gap, h)
    tube([(0.90, 0.46, 0.60), (0.90, 0.46, 1.24)], 0.034, M.dark, h); lathe([(0.04, 0), (0.078, 0.015), (0.078, 0.12), (0.066, 0.135), (0.001, 0.14)], M.cream, h, (0.90, 0.46, 1.22), n=22); torus(0.079, 0.006, (0.90, 0.46, 1.30), M.steel, h, n=20, seg=5)
    w = wheel(WR * 0.96, WW * 0.9, (0.815, 0.03, 0.96), h, hubm=M.rust2, lugs=22, worn=0.8); w.rotation_euler = (0, D(-6), D(90 + 4)); chain((0.80, -0.30, 1.04), (0.80, 0.30, 1.10), h, 0.05, r=0.007, link=0.042)
    return lamps, pipe

def _racks(h):
    """Ready rounds in open angle-iron cradles either side of the frame, and the davit that lifts them."""
    for s in (-1, 1):
        y0, z0 = s * 0.46, 0.615; frame_([(0.28, s * 0.245, 0.56), (0.28, s * 0.64, 0.56)], 0.014, M.dark, h); frame_([(-0.18, s * 0.245, 0.56), (-0.18, s * 0.64, 0.56)], 0.014, M.dark, h)
        for x in (0.28, 0.05, -0.18): many([((0.022, 0.40, 0.016), (x, s * 0.46, 0.578), (0, 0, 0)), ((0.022, 0.016, 0.20), (x, s * 0.655, 0.66), (RNG.uniform(-3, 3), 0, 0)), ((0.022, 0.016, 0.20), (x, s * 0.27, 0.66), (0, 0, 0))], M.steel, h)
        many([((0.50, 0.016, 0.022), (0.05, s * yy, 0.755), (0, RNG.uniform(-1, 1), 0)) for yy in (0.27, 0.655)], M.steel, h)
        bods = [M.tarp, M.oxide, M.tarp, M.dark, M.tarp]; n = 0
        for row_, ys in enumerate(((0.335, 0.462, 0.590), (0.398, 0.526))):
            for yy in ys:
                if (s, row_, yy) in ((-1, 1, 0.526),): continue
                L = 0.50; fl = (n + (s > 0)) % 2; shell((-0.20 if fl else 0.30, s * yy, 0.645 + row_ * 0.108), (0, 0, 0 if fl else 180), 0.060, L, h, bods[n % 5], M.rust2 if n % 3 else M.steel, band=M.cream, fins=True); n += 1
        over((0.16, s * 0.27, 0.62), (0.16, s * 0.66, 0.62), 0.26, h, 0.007); over((-0.07, s * 0.27, 0.62), (-0.07, s * 0.66, 0.62), 0.25, h, 0.007, M.leather)
    # fuel and battery boxes slung under the racks
    box((0.42, 0.22, 0.20), (0.05, 0.50, 0.44), M.rust, h, bevel=0.008); cyl(0.030, 0.03, (0.18, 0.56, 0.552), M.brass, h, n=14); dent(cyl(0.115, 0.44, (0.05, -0.50, 0.43), M.tank if False else M.cream, h, 'X', n=24, bevel=0.016), 0.008, 5, 1, 4); [torus(0.118, 0.007, (0.05 + d, -0.50, 0.43), M.steel, h, 'X', n=20, seg=5) for d in (-0.12, 0.12)]
    # davit: post, boom stowed aft over the port rack, chain fall with a grab
    px, py = 0.46, 0.30; cyl(0.050, 0.05, (px, py, 0.59), M.dark, h, n=18, bevel=0.005); tube([(px, py, 0.57), (px, py, 1.14)], 0.021, M.dark, h); tip = (-0.10, 0.52, 1.23); frame_([(px, py, 1.12), tip], 0.012, M.cream, h); frame_([(px, py, 1.03), tip], 0.009, M.cream, h); [frame_([(px + (tip[0] - px) * q, py + (tip[1] - py) * q, 1.12 + 0.11 * q), (px + (tip[0] - px) * (q + 0.12), py + (tip[1] - py) * (q + 0.12), 1.03 + 0.20 * (q + 0.12))], 0.005, M.cream, h) for q in (0.0, 0.17, 0.34, 0.51, 0.68)]; frame_([(px, py, 0.80), (px + (tip[0] - px) * 0.36, py + (tip[1] - py) * 0.36, 1.10)], 0.009, M.dark, h); cyl(0.035, 0.024, (tip[0], tip[1], tip[2] - 0.02), M.steel, h, 'Y', n=14, bevel=0.003); chain((tip[0], tip[1], 1.20), (tip[0] + 0.01, tip[1] + 0.01, 0.99), h, 0.0, r=0.007, link=0.040); cyl(0.028, 0.05, (tip[0], tip[1], 0.965), M.rust, h, n=12); torus(0.026, 0.007, (tip[0], tip[1], 0.915), M.steel, h, 'Y', n=12, seg=6, a0=-60, a1=200); cyl(0.030, 0.07, (px + 0.045, py, 0.92), M.dark, h, 'Y', n=14); rod([(px + 0.045, py + 0.04, 0.92), (px + 0.045, py + 0.055, 0.99), (px + 0.045, py + 0.10, 0.99)], 0.007, M.steel, h)

def _leg(h, x, s, dep):
    """Folding outrigger: fabricated beam hinged on the frame, screw jack and pad at its end. Stowed it lies along the sill; deployed it reaches out and down into the ground."""
    f = 1 if x > -0.5 else -1; g = root('leg'); g.parent = h; y0 = s * (0.725 if f > 0 else 0.60); zh = 0.68 if f > 0 else 0.775; g.location = (x, y0, zh); L = 0.62; hz = M.hazard if f > 0 else M.rust; many([((0.085, abs(y0) - 0.20, 0.016), (x, s * (abs(y0) + 0.24) / 2, zh + q), (0, 0, 0)) for q in (-0.066, 0.066)] + [((0.085, 0.016, 0.20), (x, s * 0.25, zh - 0.05), (0, 0, 0)), ((0.016, abs(y0) - 0.24, 0.12), (x + f * 0.03, s * (abs(y0) + 0.20) / 2, zh), (0, 0, 0))], M.dark, h); cyl(0.026, 0.17, (x, y0, zh), M.steel, h, n=14, bevel=0.004)
    g.rotation_euler = (0, 0, D(s * (90 - f * 14) if dep else (180 if f > 0 else 0))); b = root('beam'); b.parent = g; b.rotation_euler = (0, D(19 if dep else 0), 0)
    for q in (-1, 1): sheet([(0, -0.055), (L, -0.030), (L + 0.03, 0.02), (L, 0.040), (0, 0.055)], 0.012, (0, q * 0.036, 0), hz, b, axis='Y', amp=0.005, cuts=2, tint=0.48)
    many([((L * 0.86, 0.075, 0.010), (L * 0.46, 0, 0.047), (0, 1.4, 0)), ((L * 0.80, 0.075, 0.010), (L * 0.44, 0, -0.045), (0, -2.0, 0))], hz, b); bolts([(L * t, q * 0.045, 0.0) for t in (0.2, 0.45, 0.7) for q in (-1, 1)], M.steel, b, r=0.012, h=0.012, axis='Y', n=6); cyl(0.022, 0.30, (0.28, 0, 0.085), M.dark, b, 'X', rot=(0, 5, 0), n=12); cyl(0.012, 0.20, (0.50, 0, 0.072), M.steel, b, 'X', rot=(0, 5, 0), n=10)
    e = Vector((L + 0.055, 0, 0)); R = Matrix.Rotation(D(19 if dep else 0), 3, 'Y'); p = R @ e; cyl(0.040, 0.16, tuple(p), M.dark, g, n=16, bevel=0.005); z0 = zh + p.z; drop = z0 - 0.045 if dep else 0.20; tube([tuple(p + Vector((0, 0, 0.17 if not dep else 0.10))), tuple(p - Vector((0, 0, drop)))], 0.020, M.steel, g)
    [torus(0.0215, 0.0035, tuple(p - Vector((0, 0, 0.09 + i * 0.022))), M.dark, g, n=10, seg=4) for i in range(int((drop - 0.10) / 0.022))]; rod([tuple(p + Vector((-0.06, 0, 0.175 if not dep else 0.105))), tuple(p + Vector((0.06, 0, 0.175 if not dep else 0.105)))], 0.007, M.steel, g); lathe([(0.115, 0), (0.115, 0.012), (0.045, 0.030), (0.030, 0.055)], M.rust2, g, tuple(p - Vector((0, 0, drop + 0.012))), n=20)
    if dep: w = g.rotation_euler.z; c = Vector((x + p.x * math.cos(w), y0 + p.x * math.sin(w), 0)); mound((c.x, c.y, -0.004), 0.170, 0.026, h, seed=x * 3 + s, hole=0.55)

def _tail(h, dep):
    """Recoil spade on two drag links: folded up against the tail, or driven in with the earth heaped behind it."""
    if dep: piv, foot = Vector((-1.74, 0, 0.46)), Vector((-2.02, 0, 0.03)); ang = 62
    else: piv, foot = Vector((-1.74, 0, 0.46)), Vector((-1.97, 0, 0.60)); ang = -16
    for s in (-1, 1): tube([(piv.x, s * 0.235, piv.z), (foot.x, s * 0.30, foot.z + (0.12 if dep else 0.0))], 0.024, M.dark, h); cyl(0.034, 0.06, (piv.x, s * 0.245, piv.z), M.steel, h, 'Y', n=14); cyl(0.026, 0.20, (piv.x + 0.02, s * 0.12, piv.z + (0.0 if dep else 0.06)), M.rust2, h, 'X', rot=(0, 30 if dep else -20, 0), n=14); tube([(piv.x - 0.05, s * 0.12, piv.z - (0.05 if dep else -0.10)), (foot.x + 0.03, s * 0.14, foot.z + (0.14 if dep else 0.02))], 0.013, M.steel, h)
    g = root('spade'); g.parent = h; g.location = (foot.x, 0, foot.z + (0.10 if dep else 0.02)); g.rotation_euler = (0, D(ang + 90 if dep else ang), 0)
    if dep: g.rotation_euler = (0, D(16), 0)
    sheet([(-0.46, 0.16), (0.46, 0.16), (0.46, -0.10), (0.34, -0.20), (0.20, -0.13), (0.07, -0.21), (-0.07, -0.13), (-0.22, -0.21), (-0.34, -0.13), (-0.46, -0.18)], 0.020, (0, 0, 0), M.hazard, g, rot=(90, 0, 90), amp=0.010, rivets=0.12, tint=0.48, s=M.steel); many([((0.05, 0.016, 0.27), (-0.030 if not dep else 0.03, y, 0.015), (0, 0, 0)) for y in (-0.30, 0, 0.30)], M.rust2, g); many([((0.045, 0.94, 0.030), (0.0, 0, 0.165), (0, 0, 0))], M.dark, g, bevel=0.004)
    if dep: berm((foot.x + 0.01, 0, 0), 1.12, 0.34, 0.15, h, seed=7)

def build(deployed=False):
    h, t = root('hull'), root('turret'); _frame(h); lamps, pipe = _cab(h); _racks(h)
    # bed over the rear bogie: thick plate, turntable race, guards, worn tread, locker
    plate((1.30, 0.94, 0.022), (-0.98, 0, 0.578), M.rust, h, amp=0.009, tint=0.50, rivets=0.11, s=M.steel); lathe([(0.43, 0), (0.43, 0.035), (0.33, 0.035), (0.33, 0.0)], M.dark, h, (-0.66, 0, 0.590), n=44); bolts([(-0.66 + 0.405 * math.cos(D(a)), 0.405 * math.sin(D(a)), 0.632) for a in range(0, 360, 15)], M.steel, h, r=0.010, h=0.012, n=6)
    for s in (-1, 1):
        folded(XS[2], s * WY, WR, WR + 0.075, 0.26, 30, 120, M.rust if s > 0 else M.rust2, h, s, n=3, amp=0.012); folded(XS[3], s * WY, WR, WR + 0.075, 0.26, 58, 160, M.rust if s < 0 else M.cream, h, s, n=3, amp=0.014, torn=s > 0)
        box((0.030, 0.07, 0.04), (-1.645, s * 0.40, 0.578), tail_lens(), h, bevel=0.005); frame_([(-1.70, s * 0.235, 0.52), (-1.705, s * 0.80, 0.515)], 0.010, M.dark, h); plate((0.26, 0.27, 0.012), (-1.72, s * 0.665, 0.38), M.rubber, h, rot=(0, -80, 0), amp=0.016)
    box_ammo((0.17, 0.46, 0.15), (-1.50, -0.12, 0.592), h, M.teal, 1); can((-1.50, 0.26, 0.592), h, M.oxide, rot=(0, 0, 4)); can((-1.50, 0.36, 0.592), h, M.rust, rot=(0, 0, -5)); rope_coil((-1.28, 0.37, 0.592), 0.075, h, r=0.011); tarp((0.22, 0.30, 0.10), (-1.30, -0.33, 0.592), h, M.canvas, seed=5)
    rod([(-0.30, 0.445, 0.62), (-1.14, 0.450, 0.62)], 0.010, M.wood, h); cyl(0.035, 0.10, (-0.28, 0.445, 0.625), M.dark, h, 'X', n=14)       # ramming staff
    for x in (0.40, -1.70):
        for s in (-1, 1): _leg(h, x if x > 0 else x + 0.0, s, deployed)
    _tail(h, deployed)
    # ------------------------------------------------ open cradle: base ring, side cheeks, trunnions, toothed arc, recoil gear; nothing is covered
    lathe([(0.375, 0), (0.395, 0.010), (0.395, 0.040), (0.375, 0.050), (0.001, 0.050)], T.rust2, t, n=44); bolts([(0.365 * math.cos(D(a)), 0.365 * math.sin(D(a)), 0.054) for a in range(0, 360, 20)], T.steel, t, r=0.010, h=0.012, n=6); px, pz = TP
    for s in (-1, 1):
        y = s * 0.205; sheet([(-0.34, 0.05), (0.26, 0.05), (0.22, 0.14), (0.055, pz + 0.05), (px + 0.05, pz + 0.095), (px - 0.05, pz + 0.095), (px - 0.10, pz + 0.03), (-0.31, 0.16)], 0.022, (0, y, 0), T.rust, t, axis='Y', amp=0.006, tint=0.50); [cyl(r_, 0.026, (x, y, z), T.gap, t, 'Y', n=18, bevel=0) for x, z, r_ in ((-0.17, 0.155, 0.045), (0.08, 0.15, 0.050), (-0.04, 0.215, 0.034))]
        many([((0.60, 0.07, 0.014), (-0.04, y + s * 0.02, 0.056), (0, 0, 0)), ((0.014, 0.06, 0.22), (-0.24, y + s * 0.03, 0.14), (0, -14, 0))], T.rust2, t); weld((-0.34, y + s * 0.016, 0.062), (0.26, y + s * 0.016, 0.062), t, 0.009, T.oxide)
        cyl(0.062, 0.05, (px, s * 0.232, pz), T.steel, t, 'Y', n=20, bevel=0.005); cyl(0.030, 0.075, (px, s * 0.240, pz), T.dark, t, 'Y', n=14, bevel=0.004); bolts([(px + 0.046 * math.cos(D(a)), s * 0.260, pz + 0.046 * math.sin(D(a))) for a in range(0, 360, 60)], T.oxide, t, r=0.008, h=0.010, axis='Y', n=6)
    tube([(0.20, -0.20, 0.13), (0.20, 0.20, 0.13)], 0.018, T.steel, t); sector((px, 0.150, pz), 0.30, 196, 300, t, T.steel); cyl(0.035, 0.07, (0.02, 0.165, 0.105), T.brass, t, 'Y', n=14); tube([(0.02, 0.165, 0.105), (0.02, 0.30, 0.105)], 0.011, T.steel, t); handwheel((0.02, 0.305, 0.105), 0.070, t); rod([(0.07, 0.31, 0.105), (0.07, 0.35, 0.105)], 0.007, T.wood, t); handwheel((-0.24, 0.290, 0.20), 0.055, t, rot=(18, 0, 0)); tube([(-0.24, 0.29, 0.20), (-0.24, 0.24, 0.08)], 0.010, T.steel, t)
    g = root('tube'); g.parent = t; g.location = (px, 0, pz); g.rotation_euler = (0, D(-EL), 0)
    # the mortar: forged breech, hooped chase, flared lip, black bore. Scorched at the mouth, bare where hands and rounds rub
    lathe([(0.001, -0.335), (0.085, -0.33), (0.100, -0.31), (0.100, -0.27), (0.148, -0.25), (0.155, -0.23), (0.155, 0.10), (0.146, 0.125), (0.140, 0.13), (0.137, 0.34), (0.134, 0.345)], mortar(), g, axis='X', n=36); lathe([(0.134, 0.34), (0.130, 0.68), (0.136, 0.69)], mortar(), g, axis='X', n=36, cap=False); lathe([(0.136, 0.685), (0.152, 0.70), (0.156, 0.72), (0.156, 0.785), (0.148, TL), (0.104, TL), (0.100, 0.77), (0.100, 0.35)], bare(), g, axis='X', n=36, cap=False); cyl(0.101, 0.02, (0.40, 0, 0), T.gap, g, 'X', bevel=0)
    for x in (0.135, 0.335, 0.50): lathe([(0.146, x - 0.016), (0.146, x + 0.016)], T.oxide, g, axis='X', n=32, cap=False); box((0.034, 0.035, 0.030), (x, 0, 0.152), T.oxide, g, bevel=0.004)
    lathe([(0.134, 0.56), (0.134, 0.63)], T.cream, g, axis='X', n=32, cap=False)
    # sled, recoil cylinders with bright rods, breech lever, quadrant, sponge bucket on its hook
    many([((0.52, 0.035, 0.05), (-0.02, sg * 0.150, -0.06), (0, 0, 0)) for sg in (-1, 1)] + [((0.05, 0.33, 0.045), (x, 0, -0.16), (0, 0, 0)) for x in (-0.22, 0.02, 0.22)], T.rust2, g, bevel=0.005)
    for sg in (-1, 1): cyl(0.034, 0.34, (-0.02, sg * 0.092, 0.168), T.rust if sg > 0 else T.teal, g, 'X', n=18, bevel=0.006); cyl(0.017, 0.26, (0.28, sg * 0.092, 0.168), T.steel, g, 'X', n=12); box((0.034, 0.055, 0.07), (0.41, sg * 0.092, 0.152), T.dark, g, bevel=0.005); [cyl(0.037, 0.016, (x, sg * 0.092, 0.168), T.dark, g, 'X', n=18, bevel=0.002) for x in (-0.17, 0.13)]
    box((0.07, 0.10, 0.06), (-0.31, 0, 0.09), T.steel, g, bevel=0.006); rod([(-0.33, 0.02, 0.10), (-0.40, 0.06, 0.16), (-0.42, 0.12, 0.17)], 0.009, T.steel, g); torus(0.035, 0.008, (-0.355, 0, 0), T.steel, g, 'Y', n=12, seg=6); cable([(-0.36, -0.02, 0.02), (-0.42, -0.10, -0.06), (-0.34, -0.22, -0.12)], 0.006, T.rope, g); box((0.06, 0.020, 0.06), (0.02, -0.166, 0.10), T.brass, g, bevel=0.004)
    # layer on a hinged seat, sight on a post, fuze box, two smoke pots
    frame_([(-0.22, 0.26, 0.06), (-0.34, 0.36, 0.13)], 0.012, T.dark, t); plate((0.14, 0.14, 0.014), (-0.36, 0.385, 0.135), T.leather, t, amp=0.003); crew((-0.365, 0.385, 0.145), t, cloth('g_drab', '#94866A'), T.oxide, rot=-8, s=T, lean=5, reach=0.17, hands=0.07, drop=0.0); legs((-0.36, 0.385, 0.145), t, T.dark, 0.20, 0.055, drop=0.03, rot=-6, s=T)
    tube([(-0.12, 0.262, 0.40), (-0.12, 0.262, 0.60)], 0.009, T.steel, t); box((0.055, 0.035, 0.05), (-0.115, 0.262, 0.615), T.dark, t, bevel=0.005); box_ammo((0.15, 0.11, 0.10), (-0.24, -0.30, 0.05), t, T.tarp, 6, T)
    for i in range(3): cyl(0.030, 0.15, (0.14 - i * 0.004, -0.285 - i * 0.068, 0.155), T.dark, t, 'X', rot=(0, -42, 0), n=14, bevel=0.004); cyl(0.024, 0.006, (0.14 + 0.056, -0.285 - i * 0.068, 0.206), T.gap, t, 'X', rot=(0, -42, 0), n=12, bevel=0)
    many([((0.05, 0.24, 0.016), (0.10, -0.345, 0.095), (0, 0, 0)), ((0.04, 0.02, 0.06), (0.10, -0.25, 0.075), (0, 0, 0))], T.rust2, t, bevel=0.003)
    mz = (round(px + (TL + 0.02) * math.cos(D(EL)), 3), 0, round(pz + (TL + 0.02) * math.sin(D(EL)), 3))
    return dict(hull=h, turret=t, mount=(-0.66, 0, 0.625), muzzles=[mz], muzzles2=[(0.20, -0.35, 0.21)], exhausts=[pipe], lamps=lamps, cell=6.0, lift=0.35, tcell=3.0, tlift=0.45, drum=(0.24, 0.62), blast=[(1.28, 0.14, 1.232, 0.17), (-1.30, 0.10, 0.60, 0.16)], slew=55, slip=(-0.04, -0.08), size=1.8)
