"""Lamprey: field workshop on a low crawler. A harbour crane's jib lies along the starboard side, the port fender is a bench with a vice, the stern carries cable and mines,
and the turret is an articulated welding boom fed by a transformer somebody took out of a pump house."""
from gritkit import *

def arm(p, q, w0, w1, y, parent, m, t=0.014):
    """Pair of flat link plates between two pins, cut from ship plate, with stiffener webs between them."""
    p, q = Vector((p[0], p[2])), Vector((q[0], q[2])); u = (q - p).normalized(); n = Vector((-u.y, u.x)); cap = lambda c, w, d: [c + n * w * math.cos(a) * d + u * w * math.sin(a) * d for a in (0, D(45), D(90), D(135), D(180))]
    out = [p + n * w0 - u * w0 * 0.3] + [p.lerp(q, 0.45) + n * (w0 * 1.25)] + [c for c in cap(q, w1, 1)] + [p.lerp(q, 0.45) - n * (w0 * 0.9)] + [c for c in reversed(cap(p, -w0, 1))][:3]
    for sd in (-1, 1): prism([(c.x, c.y) for c in reversed(out)], t, (0, sd * y, 0), m, parent, axis='Y', bevel=0.003); cyl(w1 * 0.62, 0.016, (q.x, sd * (y + t), q.y), T.dark, parent, 'Y', n=14, bevel=0.003); cyl(w0 * 0.55, 0.016, (p.x, sd * (y + t), p.y), T.dark, parent, 'Y', n=14, bevel=0.003)
    ang = -math.degrees(math.atan2(u.y, u.x)); L = (q - p).length
    for f in (0.28, 0.62): c = p.lerp(q, f); box((0.09, y * 2, 0.010), (c.x, 0, c.y), m, parent, rot=(0, ang, 0), bevel=0.002)
    for f, l, k_ in ((0.23, 0.44, w0 * 1.12), (0.70, 0.46, (w0 + w1) * 0.55)): c = p.lerp(q, f) + n * k_; tag(box((L * l, y * 2 + t * 1.6, 0.010), (c.x, 0, c.y), m, parent, rot=(0, ang + (4 if f > 0.5 else -4), 0), bevel=0.003), tint=0.78)        # top flange, welded in two lengths
def mine(loc, parent, r=0.078, rot=0, s=None):
    s = s or M; g = root('mine'); g.parent = parent; g.location = loc; g.rotation_euler = (0, 0, D(rot)); lathe([(r * 0.94, 0), (r, 0.006), (r, 0.030), (r * 0.94, 0.036), (r * 0.62, 0.038), (r * 0.58, 0.046), (0.001, 0.048)], s.dark, g, n=26); tag(lathe([(r * 0.56, 0.047), (r * 0.50, 0.052), (0.001, 0.053)], s.red, g, n=20), tint=0.55); cyl(r * 0.16, 0.014, (0, 0, 0.058), s.brass, g, n=10, bevel=0.002); bolts([(r * 0.80 * math.cos(D(a)), r * 0.80 * math.sin(D(a)), 0.040) for a in range(20, 380, 60)], s.steel, g, r=0.006, h=0.008, n=6); rod([(r * 0.98, -0.02, 0.018), (r * 1.18, -0.016, 0.018), (r * 1.18, 0.016, 0.018), (r * 0.98, 0.02, 0.018)], 0.004, s.steel, g); return g

def vice(loc, parent, rot=0):
    g = root('vice'); g.parent = parent; g.location = loc; g.rotation_euler = (0, 0, D(rot)); s = M.dark; box((0.085, 0.060, 0.014), (0, 0, 0.007), s, g, bevel=0.003); box((0.050, 0.045, 0.040), (0, 0, 0.032), s, g, bevel=0.006); box((0.028, 0.085, 0.050), (0.018, 0, 0.066), s, g, bevel=0.006); box((0.024, 0.085, 0.050), (0.068, 0, 0.066), s, g, bevel=0.006); many([((0.006, 0.080, 0.020), (x, 0, 0.084), (0, 0, 0)) for x in (0.034, 0.054)], M.steel, g); cyl(0.011, 0.10, (0.095, 0, 0.044), M.steel, g, 'X', n=10, bevel=0.002); rod([(0.148, -0.045, 0.030), (0.148, 0.045, 0.058)], 0.005, M.steel, g); return g

def build(deployed=False):
    h, t = root('hull'), root('turret'); zd = 0.585
    for s in (-1, 1): track(h, s * 0.745, 2.84, 0.50, 0.33, wheels=5, link=0.078)
    prism([(-1.28, 0.19), (1.00, 0.19), (1.38, 0.40), (1.24, 0.57), (-1.30, 0.57), (-1.36, 0.36)], 1.14, (0, 0, 0), M.rust2, h, axis='Y', bevel=0.008)
    # deck: lapped plates, no two alike, with the port fender in bilge green
    for (x, y, L, W, m, q) in ((0.96, 0.02, 0.64, 1.10, 'rust', 0.52), (0.22, 0.0, 0.88, 1.10, 'rust', 0.45), (-0.58, 0.01, 0.76, 1.12, 'rust2', 0.55), (-1.12, 0.0, 0.40, 1.10, 'rust', 0.40)): plate((L, W, 0.020), (x, y, zd - 0.004 + RNG.uniform(0, 0.006)), getattr(M, m), h, tint=q, rivets=0.12)
    for s in (-1, 1):
        x = 1.42
        for L, m, q in ((0.62, 'rust', 0.48), (0.70, 'teal' if s > 0 else 'rust', 0.50), (0.66, 'teal' if s > 0 else 'cream', 0.42), (0.80, 'rust', 0.55)): plate((L + 0.02, 0.385, 0.018), (x - L / 2, s * 0.735, zd + 0.004 + RNG.uniform(0, 0.010)), getattr(M, m), h, rot=(RNG.uniform(-1.2, 1.2), RNG.uniform(-0.8, 0.8), 0), tint=q, rivets=0.10); x -= L
        plate((0.22, 0.36, 0.014), (1.47, s * 0.735, 0.515), M.rust2, h, rot=(0, 46, 0), amp=0.02); plate((0.24, 0.35, 0.012), (-1.43, s * 0.735, 0.46), M.rubber, h, rot=(0, -74, 0), amp=0.02)
        for cx, L, m in ((1.02, 0.62, 'rust'), (0.36, 0.62, 'cream' if s < 0 else 'rust2'), (-0.94, 0.60, 'teal' if s < 0 else 'rust')): plate((L, 0.19, 0.016), (cx, s * 0.928, 0.485), getattr(M, m), h, rot=(s * (90 + RNG.uniform(-2, 7)), 0, RNG.uniform(-0.8, 0.8)), amp=0.020, rivets=0.12)
    clip = (-1.40, 1.40, -0.92, 0.92)
    # push blade: ship plate on two arms, edge worn bright, port corner bent back
    g = root('blade'); g.parent = h; g.location = (1.55, 0, 0.10); g.rotation_euler = (0, D(-6), 0); N = 20; v, f = [], []
    for i in range(N + 1):
        y = -0.88 + 1.76 * i / N; bend = -0.10 * max(0, (y - 0.55) / 0.33) ** 1.6
        for j in range(7): q = j / 6; v.append((0.05 * math.sin(q * 2.6) * -1 + bend * (0.4 + q) + 0.006 * mnoise.noise(Vector((y * 5, q * 3, 1))), y, 0.34 * q))
    for i in range(N):
        for j in range(6): a = i * 7 + j; f.append((a, a + 1, a + 8, a + 7))
    o = mesh(v, f, M.hazard, g); o.modifiers.new('s', 'SOLIDIFY').thickness = 0.022; many([((0.030, 0.20, 0.070), (0.012, y, 0.030), (0, 0, 0)) for y in (-0.76, -0.55, -0.34, -0.13, 0.08, 0.29, 0.50)], M.steel, g, bevel=0.004); bolts([(0.030, y + d, 0.045) for y in (-0.76, -0.55, -0.34, -0.13, 0.08, 0.29, 0.50) for d in (-0.06, 0.06)], M.steel, g, r=0.010, h=0.012, axis='X', n=6); rod([(-0.03, -0.88, 0.345), (-0.03, 0.0, 0.350), (-0.04, 0.56, 0.345), (-0.16, 0.87, 0.335)], 0.013, M.steel, g)
    for s in (-1, 1): box((0.62, 0.055, 0.075), (1.20, s * 0.50, 0.30), M.rust2, h, rot=(0, 4, 0), bevel=0.006); cyl(0.028, 0.24, (1.28, s * 0.24, 0.44), M.dark, h, 'X', rot=(0, 24, 0), n=14, bevel=0.004); cyl(0.015, 0.16, (1.44, s * 0.24, 0.37), M.steel, h, 'X', rot=(0, 24, 0), n=10, bevel=0)
    # driver's box, port bow: off-white, cut from a boat's deckhouse, one pane left and the other plated
    cab = root('cab'); cab.parent = h; cab.location = (0, 0.33, 0); dent(tag(prism([(0.44, 0.58), (1.20, 0.58), (1.15, 0.80), (1.00, 0.985), (0.46, 1.00)], 0.54, (0, 0, 0), M.cream, cab, axis='Y', bevel=0.007), tint=0.55), 0.010, 2.2, 4, 9); plate((0.58, 0.56, 0.014), (0.72, 0, 1.003), M.cream, cab, tint=0.46, rivets=0.09, rot=(0, 1.4, 0))
    w = root('ws'); w.parent = cab; w.location = (1.082, 0, 0.898); w.rotation_euler = (0, D(51), 0)
    box((0.165, 0.46, 0.010), (0, 0, 0.004), M.gap, w, bevel=0); box((0.150, 0.205, 0.008), (0, -0.115, 0.010), M.glass, w, bevel=0); plate((0.170, 0.225, 0.014), (0, 0.118, 0.014), M.rust, w, rot=(0, 0, 2), rivets=0.055, tint=0.44); box((0.030, 0.14, 0.006), (-0.02, 0.118, 0.023), M.gap, w, bevel=0); many([((0.185, 0.016, 0.024), (0, y, 0.012), (0, 0, 0)) for y in (-0.228, -0.002, 0.236)] + [((0.016, 0.47, 0.024), (x, 0, 0.012), (0, 0, 0)) for x in (-0.088, 0.088)], M.dark, w, bevel=0.003); plate((0.13, 0.21, 0.010), (-0.135, -0.115, 0.060), M.rust2, w, rot=(0, -62, 0))      # armoured shutter propped open
    for s in (-1, 1): seam((0.60, s * 0.274, 0.62), (0.60, s * 0.274, 0.94), cab, 0.010); seam((0.96, s * 0.274, 0.62), (0.96, s * 0.274, 0.94), cab, 0.010); box((0.22, 0.008, 0.13), (0.78, s * 0.273, 0.865), M.glass, cab, bevel=0); many([((0.26, 0.016, 0.014), (0.78, s * 0.275, z), (0, 0, 0)) for z in (0.795, 0.935)] + [((0.014, 0.016, 0.14), (x, s * 0.275, 0.865), (0, 0, 0)) for x in (0.66, 0.90)], M.dark, cab, bevel=0.002); rod([(0.64, s * 0.275, 0.72), (0.64, s * 0.295, 0.72), (0.72, s * 0.295, 0.72), (0.72, s * 0.275, 0.72)], 0.005, M.steel, cab)
    port(0.70, 0.01, 1.010, 0.115, M.rust2, cab, rot=180); roll((0.49, -0.22, 1.045), (0.49, 0.22, 1.045), 0.040, cab, M.tarp); lamp((1.00, -0.20, 1.045), 0.036, cab, m=M.dark); stain_patch('bleed', lambda u, v: (0.62 + v * 0.34, 0.279, 0.79 - u * 0.19), cab); stain_patch('run', lambda u, v: (0.46 + v * 0.22, -0.279, 0.97 - u * 0.34), cab); stencil('5', 0.15, (0.88, 0.0, 1.0155), M.markink, cab, rot=(0, 0, -90), bold=0.002)
    # engine bay beside it, louvred hood, stub stack with a rain flap
    dent(tag(prism([(0.40, 0.58), (1.16, 0.58), (1.12, 0.70), (0.42, 0.73)], 0.52, (0, -0.29, 0), M.rust, h, axis='Y', bevel=0.008), tint=0.42), 0.008, 2.5, 4, 2); g = root('hood'); g.parent = h; g.rotation_euler = (0, D(2.4), 0); g.location = (0.0, 0, 0.030); grille(0.90, -0.18, 0.30, 0.22, 0.722, g, n=11, frame=M.rust2); grille(0.90, -0.44, 0.30, 0.16, 0.722, g, n=11, frame=M.rust2); seam((0.68, -0.54, 0.722), (0.68, -0.04, 0.722), g, 0.010)
    exhaust([(0.52, -0.40, 0.70), (0.52, -0.40, 0.84), (0.50, -0.41, 1.02), (0.47, -0.42, 1.06)], 0.027, h); lathe([(0.040, 0.0), (0.042, 0.14)], M.oxide, h, (0.515, -0.40, 0.80), n=16, cap=False); pipe = (0.45, -0.425, 1.08); stain('soot', (0.50, -0.42, 0.748), 0.40, 0.50, h, -10, 2.4); stain('soot', (0.44, -0.40, zd + 0.024), 0.46, 0.60, h, 190, clip=clip); stain('oil', (0.62, -0.26, 0.752), 0.24, 0.28, h, 0, 2.4)
    lamps = [(1.36, -0.45, 0.645), (1.36, 0.47, 0.645)]
    for x, y, z in lamps: lamp((x - 0.02, y, z), 0.042, h, m=M.dark); rod([(x - 0.06, y - 0.06, 0.56), (x + 0.03, y - 0.06, 0.71), (x + 0.03, y + 0.06, 0.71), (x - 0.06, y + 0.06, 0.56)], 0.006, M.steel, h)
    for s in (-1, 1): torus(0.045, 0.013, (1.40, s * 0.34, 0.40), M.steel, h, 'Y', n=16, seg=7); box((0.06, 0.045, 0.08), (1.37, s * 0.34, 0.42), M.dark, h, bevel=0.006)
    # ------------------------------------------------ starboard: crane post aft, jib laid forward in its cradle, stock lashed underneath
    cx, cy = -1.04, -0.73; cyl(0.115, 0.020, (cx, cy, zd + 0.022), M.dark, h, n=24, bevel=0.004); bolts([(cx + 0.095 * math.cos(D(a)), cy + 0.095 * math.sin(D(a)), zd + 0.036) for a in range(0, 360, 45)], M.steel, h, r=0.010, h=0.012, n=6); lathe([(0.062, 0), (0.054, 0.04), (0.050, 0.30), (0.066, 0.31), (0.066, 0.34), (0.050, 0.35)], M.rust2, h, (cx, cy, zd + 0.03), n=20)
    for a in range(0, 360, 90): prism([(0.0, 0.0), (0.065, 0.0), (0.0, 0.13)], 0.010, (cx + 0.050 * math.cos(D(a + 45)), cy + 0.050 * math.sin(D(a + 45)), zd + 0.03), M.rust2, h, axis='Y', rot=(0, 0, a + 45), bevel=0)
    A, B = (cx + 0.06, cy, 0.985), (1.50, -0.80, 0.885); P = lattice(A, B, 0.165, 0.060, h, M.brass, n=15, r=0.0125, r2=0.0070); box((0.16, 0.13, 0.085), (cx - 0.02, cy, 0.975), M.brass, h, bevel=0.008); cyl(0.052, 0.12, (cx - 0.14, cy, 0.985), M.dark, h, 'Y', n=18); cyl(0.036, 0.085, (cx - 0.14, cy, 0.985), M.steel, h, 'Y', n=16); handwheel((cx - 0.14, cy - 0.085, 0.985), 0.055, h, M.dark, 'Y')
    cyl(0.052, 0.022, B, M.dark, h, 'Y', n=20, bevel=0.004); many([((0.10, 0.008, 0.07), (B[0], B[1] + sd * 0.020, B[2]), (0, 0, 0)) for sd in (-1, 1)], M.brass, h, bevel=0.002); rod([(cx - 0.12, cy, 1.030), (0.2, -0.765, 1.030), (B[0], B[1], B[2] + 0.052)], 0.0045, M.ink, h); rod([(B[0] + 0.05, B[1], B[2]), (B[0] + 0.05, B[1], 0.72)], 0.0045, M.ink, h); box((0.045, 0.030, 0.07), (B[0] + 0.05, B[1], 0.70), M.red, h, bevel=0.006); torus(0.026, 0.009, (B[0] + 0.05, B[1], 0.635), M.steel, h, 'Y', n=14, a0=-200, a1=70, seg=6)
    for sd in (-1, 1): rod([(0.98 + sd * 0.07, -0.77, zd), (0.98, -0.78, 0.80)], 0.011, M.steel, h)
    box((0.06, 0.20, 0.035), (0.98, -0.78, 0.815), M.wood, h, bevel=0.004); lash([(0.98, -0.69, 0.82), (0.98, -0.70, 1.00), (0.98, -0.79, 1.01), (0.98, -0.87, 0.99), (0.98, -0.87, 0.82)], h, 0.008)
    z = zd + 0.022
    for i, (L, W, m, q, dx) in enumerate(((1.02, 0.31, 'oxide', 0.46, 0.0), (0.94, 0.29, 'steel', 0.40, 0.03), (0.98, 0.26, 'oxide', 0.60, -0.05), (0.74, 0.28, 'rust2', 0.55, 0.07), (0.66, 0.22, 'steel', 0.50, -0.06))): plate((L, W, 0.013), (-0.20 + dx, -0.745 + RNG.uniform(-.015, .015), z), getattr(M, m), h, rot=(0, 0, RNG.uniform(-3, 3)), amp=0.005, tint=q); z += 0.017
    many([((1.30, 0.030, 0.006), (0.0, -0.575 - 0.0 * i, zd + 0.020 + i * 0.022), (0, 0, RNG.uniform(-0.8, 0.8))) for i in range(3)] + [((1.30, 0.006, 0.030), (0.0, -0.590, zd + 0.034 + i * 0.022), (0, 0, RNG.uniform(-0.8, 0.8))) for i in range(3)], M.oxide, h)
    for x in (-0.52, 0.08): chain((x, -0.565, zd + 0.11), (x + 0.02, -0.915, zd + 0.08), h, -0.012, r=0.006, link=0.040)
    for i in range(4): many([((0.055, 0.15, 0.024), (0.50 + i * 0.075, -0.80, zd + 0.030), (0, 0, RNG.uniform(-4, 4)))], M.dark, h, bevel=0.003)
    box_ammo((0.22, 0.15, 0.11), (1.22, -0.72, zd + 0.016), h, M.teal, 4)
    # ------------------------------------------------ port fender: bench, vice and tools; gas bottles caged behind it
    bx, by, bz = 0.40, 0.79, zd + 0.155; many([((0.64, 0.088, 0.018), (bx + RNG.uniform(-.012, .012), by - 0.135 + i * 0.09, bz), (RNG.uniform(-1, 1), 0, RNG.uniform(-0.6, 0.6))) for i in range(4)], M.wood, h, bevel=0.003); many([((0.020, 0.34, 0.020), (bx + sd * 0.27, by, bz - 0.018), (0, 0, 0)) for sd in (-1, 1)] + [((0.020, 0.020, 0.15), (bx + sd * 0.27, by + q, bz - 0.09), (0, 0, 0)) for sd in (-1, 1) for q in (-0.15, 0.09)], M.steel, h, bevel=0.002); [rod([(bx + sd * 0.27, by + 0.15, bz - 0.02), (bx + sd * 0.27, 0.91, zd - 0.06)], 0.008, M.steel, h) for sd in (-1, 1)]
    vice((bx + 0.16, by + 0.085, bz + 0.010), h, 90); rod([(bx - 0.10, by + 0.105, bz + 0.092), (bx + 0.20, by + 0.130, bz + 0.090), (bx + 0.42, by + 0.150, bz + 0.088)], 0.014, M.copper, h)
    it = [((0.15, 0.011, 0.010), (bx - 0.14, by - 0.02, bz + 0.016), (0, 0, 24)), ((0.030, 0.060, 0.024), (bx - 0.205, by - 0.048, bz + 0.020), (0, 0, 24)), ((0.14, 0.014, 0.006), (bx - 0.02, by - 0.06, bz + 0.014), (0, 0, -12)), ((0.12, 0.012, 0.006), (bx + 0.00, by - 0.095, bz + 0.014), (0, 0, -4)), ((0.10, 0.016, 0.006), (bx - 0.18, by + 0.06, bz + 0.014), (0, 0, 80))]; tag(many(it, M.steel, h, bevel=0.002), True); tag(box((0.12, 0.085, 0.022), (bx + 0.03, by + 0.02, bz + 0.020), M.oxide, h, rot=(0, 0, 8), bevel=0.003), True); tag(bolts([(bx + 0.03 + RNG.uniform(-.045, .045), by + 0.02 + RNG.uniform(-.03, .03), bz + 0.034) for _ in range(16)], M.steel, h, r=0.007, h=0.010, n=6), True); lathe([(0.026, 0), (0.026, 0.035), (0.006, 0.055), (0.004, 0.10)], M.copper, h, (bx + 0.26, by - 0.10, bz + 0.010), n=12); stain('oil', (bx + 0.10, by + 0.03, bz + 0.0125), 0.22, 0.30, h)
    gx0, gx1, gy0, gy1, gz = -0.66, -0.10, 0.615, 0.895, zd + 0.020
    pal = ['cream', 'oxide', 'cream', 'teal', 'oxide', 'cream', 'red']; n = 0
    for i in range(4):
        for j in range(2):
            if (i, j) == (2, 1): continue
            bottle((gx0 + 0.075 + i * 0.137, gy0 + 0.073 + j * 0.135, gz), 0.054, 0.42 if (i, j) != (3, 0) else 0.33, h, getattr(M, pal[n]), rot=(RNG.uniform(-2, 2), RNG.uniform(-2, 3), RNG.uniform(0, 360))); n += 1
    for z in (gz + 0.10, gz + 0.29): rod([(gx0, gy0, z), (gx1, gy0, z), (gx1, gy1, z), (gx0, gy1, z), (gx0, gy0, z)], 0.008, M.steel, h)
    for x in (gx0, (gx0 + gx1) / 2, gx1): [rod([(x, y, zd), (x, y, gz + 0.295)], 0.009, M.steel, h) for y in (gy0, gy1)]
    chain((gx0, gy1 + 0.012, gz + 0.24), (gx1, gy1 + 0.012, gz + 0.22), h, 0.045, r=0.006, link=0.040)
    can((0.98, 0.80, zd + 0.016), h, M.oxide, (0, 0, 4)); can((1.08, 0.80, zd + 0.016), h, M.tarp, (0, 0, -3)); bucket((0.84, 0.82, zd + 0.016), h, M.steel); old_tyre((1.25, 0.76, zd + 0.045), 0.125, h, axis='Z', rot=(0, 5, 0)); rope_coil((-0.86, 0.75, zd + 0.018), 0.125, h, M.ink, turns=6, r=0.012); box_ammo((0.26, 0.17, 0.12), (-1.14, 0.75, zd + 0.018), h, M.tarp, -3)
    for i in range(7): rod([(-1.22 + i * 0.013, 0.68, zd + 0.150 + (i % 2) * 0.010), (-1.10 + i * 0.016, 0.86, zd + 0.150 + (i % 2) * 0.012)], 0.0045, M.copper, h)
    stain('wear', (0.10, 0.74, zd + 0.028), 0.30, 0.36, h, clip=clip); stain('wear', (-0.72, 0.40, zd + 0.020), 0.40, 0.50, h, clip=clip); stain('oil', (-0.50, 0.36, zd + 0.021), 0.40, 0.50, h, clip=clip); stain('oil', (-0.90, -0.40, zd + 0.021), 0.34, 0.42, h, clip=clip); stain('oil', (0.34, 0.50, zd + 0.021), 0.20, 0.40, h, clip=clip)
    # ------------------------------------------------ stern: cable drum on trestles, mines in a tipping rack
    dx, dz = -0.84, zd + 0.275
    for s in (-1, 1):
        lathe([(0.245, -0.012), (0.252, 0.0), (0.245, 0.012), (0.05, 0.012), (0.05, -0.012)], M.wood if s < 0 else M.teal, h, (dx, 0.02 + s * 0.215, dz), 'Y', n=30, closed=True); many([((0.46, 0.010, 0.040), (dx, 0.02 + s * 0.232, dz), (0, a, 0)) for a in (12, 72, 132)], M.steel, h, bevel=0.002); cyl(0.034, 0.07, (dx, 0.02 + s * 0.25, dz), M.dark, h, 'Y', n=14); bolts([(dx + 0.17 * math.cos(D(a)), 0.02 + s * 0.232, dz + 0.17 * math.sin(D(a))) for a in range(0, 360, 45)], M.steel, h, r=0.009, h=0.016, axis='Y', n=6)
        rod([(dx - 0.20, 0.02 + s * 0.275, zd), (dx, 0.02 + s * 0.275, dz), (dx + 0.20, 0.02 + s * 0.275, zd)], 0.014, M.rust2, h)
    cyl(0.14, 0.42, (dx, 0.02, dz), M.ink, h, 'Y', n=22); pts = []
    for L in range(2):
        for i in range(15 * 20 + 1): a = i / 20 * 2 * math.pi; R = 0.150 + L * 0.022 + 0.004 * math.sin(a * 0.31); q = i / 300; q = q if L == 0 else 1 - q; pts.append((dx + R * math.cos(a), 0.02 - 0.19 + 0.38 * q, dz + R * math.sin(a)))
    tag(tube(pts[:301] + pts[301:301 + 190], 0.0125, M.rubber, h), True); cable([(dx + 0.16, 0.10, dz + 0.08), (dx + 0.30, 0.16, dz - 0.06), (-0.46, 0.22, zd + 0.06), (-0.36, 0.20, zd + 0.05)], 0.0125, M.rubber, h)
    rk_ = root('rack'); rk_.parent = h; rk_.location = (-1.485, 0.0, 0.600); rk_.rotation_euler = (0, D(-40), 0)
    box((0.40, 0.98, 0.012), (0, 0, -0.010), M.rust2, rk_, bevel=0.003); [rod([(-0.20, y, 0.0), (0.21, y, 0.0), (0.21, y, 0.055)], 0.009, M.steel, rk_) for y in (-0.485, -0.29, -0.095, 0.10, 0.295, 0.485)]; rod([(-0.205, -0.49, 0.045), (-0.205, 0.49, 0.045)], 0.010, M.steel, rk_); rod([(0.0, -0.49, 0.062), (0.0, 0.49, 0.062)], 0.006, M.steel, rk_)
    for i in range(5):
        for j in range(2):
            if (i, j) == (3, 1): continue
            mine((-0.102 + j * 0.198, -0.388 + i * 0.196, 0.0), rk_, 0.084, RNG.uniform(0, 360))
    for y in (-0.40, 0.40): rod([(-1.30, y, zd), (-1.36, y, 0.74)], 0.011, M.steel, h); rod([(-1.34, y, 0.36), (-1.60, y, 0.46)], 0.011, M.steel, h)
    many([((0.012, 0.05, 0.030), (-1.372, s * 0.52, 0.50), (0, 0, 0)) for s in (-1, 1)], simple('g_tail', '#6E1A12', rough=0.25, emit=0.12, spec=0.8), h)
    # turntable
    lathe([(0.36, 0), (0.36, 0.035), (0.34, 0.050), (0.30, 0.052), (0.30, 0.066), (0.001, 0.066)], M.dark, h, (-0.05, 0, zd + 0.004), n=40); bolts([(-0.05 + 0.342 * math.cos(D(a)), 0.342 * math.sin(D(a)), zd + 0.056) for a in range(0, 360, 15)], M.steel, h, r=0.010, h=0.012, n=6)
    # ================================================ turret: low green tub, operator behind a shield, transformer to starboard, jointed boom ahead
    cyl(0.315, 0.030, (0, 0, 0.015), T.dark, t, n=40, bevel=0.005); plan = [(0.22, -0.23), (0.22, 0.23), (0.04, 0.27), (-0.34, 0.25), (-0.41, 0.15), (-0.41, -0.15), (-0.34, -0.25), (0.04, -0.27)]
    dent(tag(prism(plan, 0.22, (0, 0, 0.14), T.teal, t, bevel=0.008, top=0.94), tint=0.72), 0.007, 2.4, 3, 6); tag(prism([(x * 0.94 - 0.004, y * 0.94) for x, y in plan], 0.014, (0, 0, 0.254), T.teal, t, bevel=0.004), tint=0.85)
    for i in range(8): a, b = plan[i], plan[(i + 1) % 8]; weld((a[0] * 0.945, a[1] * 0.945, 0.250), (b[0] * 0.945, b[1] * 0.945, 0.250), t, 0.007, T.oxide)
    port(-0.17, 0.055, 0.262, 0.120, T.rust2, t, rot=200, s=T, open_=True); human((-0.165, 0.055, 0.215), t, 'blue', ('helmet', 'black'), 8, 'oars', 1, s=T); plate((0.16, 0.16, 0.010), (0.07, -0.10, 0.266), T.cream, t, rot=(0, 0, -6), rivets=0.06, tint=0.45); stain('wear', (-0.10, -0.12, 0.2680), 0.24, 0.34, t); stain('oil', (0.10, 0.10, 0.2685), 0.18, 0.20, t)
    # shield with a welder's dark glass
    for s in (-1, 1): plate((0.30, 0.20, 0.016), (0.205, s * 0.175, 0.350), T.rust, t, rot=(0, 72, s * 7), amp=0.008, rivets=0.07, tint=0.5)
    plate((0.13, 0.16, 0.016), (0.225, 0, 0.275), T.rust2, t, rot=(0, 74, 0), amp=0.004); box((0.010, 0.11, 0.055), (0.242, 0.165, 0.395), T.gap, t, rot=(0, -18, 7), bevel=0.002); box((0.012, 0.09, 0.035), (0.246, 0.165, 0.395), T.glass, t, rot=(0, -18, 7), bevel=0)
    # transformer: oil tank with fins, porcelain terminals, soot where it has flashed over
    g = root('tx'); g.parent = t; g.location = (-0.14, -0.355, 0.155); box((0.31, 0.150, 0.215), (0, 0, 0), T.dark, g, bevel=0.006); many([((0.008, 0.200, 0.180), (-0.135 + i * 0.030, 0, -0.004), (0, 0, RNG.uniform(-1.5, 1.5))) for i in range(10)], T.steel, g); box((0.33, 0.170, 0.014), (0, 0, 0.112), T.dark, g, bevel=0.003)
    for x in (-0.10, 0.0, 0.10): lathe([(0.024, 0), (0.024, 0.012), (0.014, 0.016), (0.022, 0.026), (0.013, 0.031), (0.019, 0.041), (0.010, 0.048), (0.010, 0.062), (0.001, 0.064)], T.cream, g, (x, 0.01, 0.118), n=14)
    many([((0.04, 0.03, 0.02), (x, 0.10, -0.06), (0, 0, 0)) for x in (-0.1, 0.1)], T.steel, g); stain('soot', (0.10, 0.0, 0.1205), 0.16, 0.26, g, 180)
    # boom
    Pv, El, Wr = (0.165, 0, 0.300), (0.640, 0, 0.500), (1.150, 0, 0.395); arm(Pv, El, 0.062, 0.048, 0.054, t, T.cream); arm(El, Wr, 0.048, 0.034, 0.036, t, T.cream); box((0.10, 0.17, 0.10), (0.155, 0, 0.290), T.dark, t, bevel=0.008)
    for a, b, r in (((0.26, 0, 0.24), (0.46, 0, 0.375), 0.020), ((0.70, 0, 0.555), (0.92, 0, 0.500), 0.017)): a, b = Vector(a), Vector(b); u = (b - a); tube([tuple(a), tuple(a + u * 0.62)], r, T.dark, t); tube([tuple(a + u * 0.6), tuple(b)], r * 0.5, T.steel, t)
    rod([(-0.24, -0.345, 0.333), (-0.14, -0.345, 0.360), (-0.04, -0.345, 0.333)], 0.005, T.copper, t)
    cable([(-0.04, -0.345, 0.335), (0.10, -0.26, 0.46), (0.36, -0.084, 0.470), (0.62, -0.080, 0.545), (0.90, -0.060, 0.480), (1.12, -0.045, 0.425)], 0.0125, T.rubber, t);
    cable([(-0.06, 0.22, 0.262), (0.08, 0.235, 0.40), (0.24, 0.14, 0.53), (0.46, 0.084, 0.470), (0.64, 0.080, 0.565), (0.84, 0.066, 0.460), (1.10, 0.040, 0.425)], 0.0100, T.red, t)
    for x, z in ((0.40, 0.425), (0.55, 0.487), (0.82, 0.478), (1.00, 0.440)): tag(torus(0.072, 0.006, (x, 0, z + 0.010), T.leather, t, 'X', n=14, seg=5), True).scale = (0.9, 1.15, 1)
    # the head: copper jaws on porcelain, tips burnt blue-black
    box((0.085, 0.085, 0.075), (1.185, 0, 0.390), T.dark, t, bevel=0.006); many([((0.10, 0.018, 0.030), (1.20, s * 0.062, 0.390), (0, 0, 0)) for s in (-1, 1)], T.copper, t, bevel=0.003)
    for s in (-1, 1):
        lathe([(0.020, 0), (0.030, 0.008), (0.018, 0.018), (0.030, 0.027), (0.018, 0.037), (0.028, 0.046), (0.016, 0.056)], T.cream, t, (1.225, s * 0.060, 0.390), 'X', n=14); c = tag(tube(smooth([(1.28, s * 0.060, 0.390), (1.335, s * 0.072, 0.388), (1.395, s * 0.058, 0.378), (1.450, s * 0.016, 0.362)], 5), 0.015, T.copper, t), tint=0.4)
        P_ = c.data.splines[0].points; [setattr(p, 'radius', 1.15 - 0.65 * i / (len(P_) - 1)) for i, p in enumerate(P_)]; tube([(1.418, s * 0.042, 0.372), (1.462, s * 0.010, 0.358)], 0.0105, T.gap, t)
    lamp((0.215, -0.235, 0.485), 0.034, t, T, m=T.dark); roll((-0.43, -0.17, 0.265), (-0.43, 0.19, 0.265), 0.050, t, T.canvas, s=T); rod([(-0.40, -0.20, 0.20), (-0.50, -0.20, 0.205), (-0.50, 0.22, 0.205), (-0.40, 0.22, 0.20)], 0.006, T.steel, t); rope_coil((-0.02, 0.283, 0.150), 0.085, t, T.rubber, 5, 0.010, T, (90, 0, 0)); whip((-0.33, -0.16, 0.262), 0.72, t, T, -10)
    return dict(hull=h, turret=t, mount=(-0.05, 0, 0.655), muzzles=[(1.465, 0, 0.358)], exhausts=[pipe], lamps=lamps, cell=5.5, lift=0.3, tcell=4.0, tlift=0.15, drum=(0.27, 0.36), blast=[(0.80, -0.30, 0.71, 0.23), (-0.52, -0.22, 0.585, 0.22)], bleach=[(0.72, 0.33, 1.0, 0.16), (-1.45, 0.05, 0.62, 0.22)], gun=(0.14, 0.30, 15), slew=74, slip=(-0.06, 0.08), throw=-1, size=1.45)
