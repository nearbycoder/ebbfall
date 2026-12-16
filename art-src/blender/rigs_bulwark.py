"""Bulwark: siege crawler cut from a harbour tug. Riveted hull plate over a tractor chassis, a ship's deck gun behind welded cheeks, the wheelhouse roof for a cupola."""
from gritkit import *

def wheelhouse(t):
    """The port cheek is a length of the tug's own wheelhouse front, torch-cut out and hung on the turret: three windows, two plated over, one kept as a vision slit."""
    g = root('plate'); g['keep'] = True; g.parent = t; g.location = (-0.12, 0.715, 0.195); g.rotation_euler = (D(-64), 0, D(1.5)); o = dent(tag(box((0.88, 0.33, 0.022), (0, 0, 0), T.cream, g, bevel=0.004), tint=0.60), 0.010, 2.4, 5, 4); bolts(rect(0, 0, 0.88, 0.33, 0.014, 10, 2, 0.022), T.steel, g, r=0.008, h=0.010, n=6)
    for i, x in enumerate((-0.28, 0.0, 0.28)):
        w, l = 0.205, 0.175; box((w, l, 0.010), (x, -0.012, 0.010), T.gap, g, bevel=0); many([((w + 0.036, 0.020, 0.026), (x, -0.012 + sd * (l / 2 + 0.008), 0.016), (0, 0, 0)) for sd in (-1, 1)] + [((0.020, l, 0.026), (x + sd * (w / 2 + 0.008), -0.012, 0.016), (0, 0, 0)) for sd in (-1, 1)], T.wood, g, bevel=0.003)
        if i == 1: many([((w * 0.98, 0.026, 0.010), (x, -0.012 + (j - 2.5) * 0.030, 0.024), (28, 0, 0)) for j in range(6)], T.dark, g); box((w * 0.9, 0.028, 0.008), (x, -0.025, 0.022), T.glass, g, bevel=0)
        else: p = plate((w - 0.012, l - 0.010, 0.012), (x, -0.012, 0.018), (T.rust2, T.rust)[i // 2], g, rot=(0, 0, (3, 0, -2)[i]), amp=0.010, tint=0.46); [weld((x - sd * w * 0.46, -0.012 - l * 0.46 * sd, 0.026), (x + sd * w * 0.46, -0.012 - l * 0.46 * sd, 0.026), g, 0.006, T.oxide) for sd in (-1, 1)]
    rod([(-0.42, 0.175, 0.03), (-0.1, 0.180, 0.042), (0.42, 0.172, 0.03)], 0.010, T.wood, g); many([((0.016, 0.016, 0.05), (x, 0.172, 0.012), (0, 0, 0)) for x in (-0.38, -0.12, 0.14, 0.38)], T.steel, g)

def build(deployed=False):
    h, t = root('hull'), root('turret')
    for s in (-1, 1): track(h, s * 0.86, 3.42, 0.60, 0.40, wheels=6)
    # tub, glacis and stern: flat ship plate meeting at welds
    prism([(-1.50, 0.24), (1.18, 0.24), (1.62, 0.52), (1.16, 0.78), (-1.56, 0.78), (-1.62, 0.50)], 1.32, (0, 0, 0), M.rust2, h, axis='Y', bevel=0.010)
    plate((0.60, 1.30, 0.035), (1.37, 0, 0.665), M.rust, h, rot=(0, 29.5, 0), tint=0.46, rivets=0.11); weld((1.15, -0.66, 0.80), (1.15, 0.66, 0.80), h)
    # deck over the tracks: five mismatched plates a side, lapped
    for s in (-1, 1):
        x = 1.66
        for L, m, q in ((0.58, 'rust', 0.40), (0.74, 'rust', 0.56), (0.62, 'cream' if s > 0 else 'rust2', 0.45), (0.80, 'rust', 0.47), (0.56, 'teal' if s < 0 else 'rust', 0.50)): plate((L + 0.02, 0.50, 0.024), (x - L / 2, s * 0.86, 0.79 + RNG.uniform(0, 0.012)), getattr(M, m), h, rot=(RNG.uniform(-0.7, 0.7), RNG.uniform(-0.6, 0.6), 0), tint=q, rivets=0.10); x -= L
        # side skirts: heavy hull plate, bottom edges torn and bent, one missing on the starboard side to show the wheels
        for i, (cx, L, m) in enumerate([(1.22, 0.62, 'rust'), (0.56, 0.66, 'rust2'), (-0.12, 0.66, 'rust'), (-0.82, 0.70, 'cream' if s < 0 else 'teal')]):
            if s < 0 and i == 1: rod([(0.25, -1.10, 0.74), (0.87, -1.10, 0.74)], 0.010, M.steel, h); continue
            g = plate((L, 0.34, 0.020), (cx, s * 1.095, 0.60), getattr(M, m), h, rot=(s * (90 + RNG.uniform(-3, 6)), 0, 0), amp=0.022, rivets=0.12)
        many([((0.03, 0.02, 0.10), (xx, s * 1.10, 0.77), (0, 0, 0)) for xx in (1.42, 1.02, 0.78, 0.34, 0.10, -0.36, -0.56, -1.08)], M.steel, h, bevel=0.004)
        plate((0.26, 0.42, 0.016), (-1.70, s * 0.86, 0.60), M.rubber, h, rot=(0, -78, 0), amp=0.02)         # mud flaps
        plate((0.22, 0.42, 0.016), (1.70, s * 0.86, 0.70), M.rust2, h, rot=(0, 50, 0), amp=0.02)
    slats(-1.30, -0.42, 1.21, 0.40, 0.78, h, side=1); slats(0.16, 0.96, -1.21, 0.40, 0.78, h, side=-1)
    # tug's draught marks still legible on the port skirt
    for i, c in enumerate('864'): stencil(c, 0.11, (1.40 - i * 0.13, 1.112, 0.62), M.mark, h, rot=(90, 0, 180), bold=0.002)
    # glacis stowage: spare shoes, tow shackles, lamps in cages, coiled hawser as a bow fender
    many([((0.075, 0.17, 0.028), (1.30 + 0.0 * i, -0.50 + i * 0.185, 0.735), (0, 29.5, 0)) for i in range(4)], M.dark, h, bevel=0.004); many([((0.018, 0.15, 0.028), (1.306, -0.50 + i * 0.185, 0.752), (0, 29.5, 0)) for i in range(4)], M.steel, h)
    lamps = []
    for s in (-1, 1):
        lamp((1.44, s * 0.60, 0.83), 0.052, h, m=M.dark); lamps.append((1.47, s * 0.60, 0.83)); rod([(1.38, s * 0.60 - 0.075, 0.72), (1.50, s * 0.60 - 0.075, 0.90), (1.50, s * 0.60 + 0.075, 0.90), (1.38, s * 0.60 + 0.075, 0.72)], 0.007, M.steel, h); rod([(1.505, s * 0.60, 0.91), (1.50, s * 0.60, 0.74)], 0.005, M.steel, h)
        torus(0.055, 0.016, (1.60, s * 0.42, 0.50), M.steel, h, 'Y', n=16, seg=7); box((0.09, 0.06, 0.10), (1.56, s * 0.42, 0.53), M.dark, h, bevel=0.008); torus(0.050, 0.015, (-1.66, s * 0.42, 0.52), M.steel, h, 'Y', n=16, seg=7)
    for dz, dx in ((0.0, 0), (0.045, -0.02), (0.02, 0.035)): cable([(1.36, -0.98, 0.50 + dz), (1.60 + dx, -0.74, 0.43 + dz), (1.70 + dx, -0.2, 0.40 + dz), (1.69 + dx, 0.25, 0.41 + dz), (1.60 + dx, 0.74, 0.44 + dz), (1.36, 0.98, 0.50 + dz)], 0.024, M.rope, h)
    cable([(1.48, 0.42, 0.62), (1.18, 0.60, 0.83), (0.50, 0.64, 0.82), (-0.30, 0.65, 0.82), (-1.0, 0.63, 0.82), (-1.35, 0.50, 0.83)], 0.013, M.steel, h)      # tow wire along the hull
    # driver: offset hatch and three periscopes
    plate((0.46, 1.28, 0.022), (0.92, 0, 0.795), M.rust, h, tint=0.5, rivets=0.12); port(0.94, 0.34, 0.805, 0.13, M.rust2, h, rot=200)
    for i, a in enumerate((32, 0, -32)): periscope(1.10 - abs(a) * 0.0012, 0.34 + (1 - i) * 0.10, 0.80, h, a)
    stencil('12', 0.19, (0.92, -0.34, 0.809), M.mark, h, rot=(0, 0, -90), bold=0.003)
    # engine deck: louvres, filler caps, cut-down funnel, soot
    plate((0.98, 1.28, 0.022), (-1.04, 0, 0.795), M.rust2, h, tint=0.46, rivets=0.12)
    for s in (-1, 1): grille(-0.86, s * 0.28, 0.34, 0.40, 0.815, h, n=11, frame=M.rust2)
    for x, y in ((-1.14, 0.46), (-1.14, -0.50)): cyl(0.045, 0.03, (x, y, 0.82), M.brass, h, n=14, bevel=0.006); many([((0.07, 0.012, 0.014), (x, y, 0.838), (0, 0, 30))], M.steel, h)
    lathe([(0.115, 0), (0.115, 0.05), (0.085, 0.07), (0.082, 0.40), (0.098, 0.41), (0.098, 0.44), (0.070, 0.44), (0.070, 0.30)], M.oxide, h, (-1.36, 0.28, 0.80), rot=(0, -10, 0), n=24); cyl(0.070, 0.01, (-1.415, 0.28, 1.12), M.gap, h, bevel=0); lathe([(0.0845, 0.16), (0.0845, 0.25)], M.cream, h, (-1.36, 0.28, 0.80), rot=(0, -10, 0), n=24, cap=False)
    for a in (40, 160, 280): rod([(-1.40 + 0.09 * math.cos(D(a)), 0.28 + 0.09 * math.sin(D(a)), 1.10), (-1.36 + 0.26 * math.cos(D(a)), 0.28 + 0.26 * math.sin(D(a)), 0.80)], 0.005, M.steel, h)
    stain('soot', (-1.33, 0.30, 0.8285), 0.86, 0.92, h, 108, clip=(-1.62, 1.6, -1.09, 1.09)); stain('soot', (-1.34, 0.22, 0.8265), 0.66, 0.62, h, -172, clip=(-1.62, 1.6, -1.09, 1.09)); stain('soot', (-1.62, -0.31, 0.8285), 0.40, 0.40, h, -64, clip=(-1.62, 1.6, -1.09, 1.09)); stain('oil', (-1.12, 0.44, 0.821), 0.34, 0.40, h); stain('oil', (-1.06, -0.52, 0.821), 0.30, 0.46, h); stain('oil', (-0.70, -0.46, 0.821), 0.26, 0.30, h); stain('wear', (0.80, 0.08, 0.818), 0.60, 0.56, h); stain('wear', (-0.30, 0.82, 0.822), 0.30, 0.70, h); stain('oil', (0.72, 0.62, 0.820), 0.22, 0.30, h)
    pipe = exhaust([(-1.30, -0.30, 0.82), (-1.36, -0.30, 0.93), (-1.50, -0.30, 0.95), (-1.66, -0.31, 0.90)], 0.036, h)
    # stowage on the fenders and the stern rack: what a crew actually lives out of
    for i, (x, m) in enumerate([(0.16, 'oxide'), (0.06, 'tarp'), (-0.04, 'oxide')]): can((x, 0.98, 0.80), h, getattr(M, m), rot=(0, 0, RNG.uniform(-5, 5)))
    rod([(0.25, 0.90, 0.93), (-0.12, 0.90, 0.93)], 0.006, M.leather, h); box_ammo((0.36, 0.17, 0.14), (-0.52, 0.97, 0.80), h, M.tarp, 2); box_ammo((0.30, 0.18, 0.11), (-0.92, 0.95, 0.80), h, M.wood, -4); roll((-1.22, 0.72, 0.87), (-1.22, 1.08, 0.87), 0.062, h)
    # bow fenders keep the tug's mooring gear: bitts with the hawser still turned up on them to starboard, the rest of the line faked down to port
    bitts((1.30, -0.87, 0.81), h, rot=90, r=0.048, h=0.15, gap=0.21); cable([(1.30, -0.80, 0.86), (1.44, -0.72, 0.85), (1.58, -0.62, 0.72), (1.66, -0.5, 0.50)], 0.014, M.rope, h); lathe([(0.030, -0.03), (0.052, -0.022), (0.046, 0), (0.052, 0.022), (0.030, 0.03), (0.022, 0.0)], M.oxide, h, (1.575, -0.64, 0.735), 'X', rot=(0, -30, 0), n=18, closed=True)
    flaked((1.24, 0.87, 0.812), 0.40, 0.24, h, rot=(0, 0, 4), runs=7, r=0.0145); stain('wear', (1.04, 0.80, 0.822), 0.34, 0.62, h); stain('oil', (0.98, -0.84, 0.822), 0.26, 0.30, h)
    box_ammo((0.40, 0.20, 0.13), (0.62, -0.94, 0.80), h, M.teal, 1); rod([(0.30, -1.02, 0.82), (-0.52, -1.02, 0.82)], 0.010, M.wood, h); rod([(0.24, -0.97, 0.82), (-0.44, -0.97, 0.82)], 0.013, M.steel, h); many([((0.15, 0.10, 0.010), (-0.58, -1.02, 0.82), (0, 0, 0))], M.steel, h, bevel=0.003)
    roll((-0.66, -0.96, 0.87), (-1.16, -0.94, 0.87), 0.070, h, M.tarp, straps=4); old_tyre((-1.46, -0.88, 0.85), 0.15, h, axis='Z')
    for y in (-0.62, 0, 0.62): rod([(-1.58, y, 0.80), (-1.84, y, 0.80), (-1.84, y, 1.0)], 0.009, M.steel, h)
    for z in (0.82, 0.91, 1.0): rod([(-1.60, -0.64, z), (-1.84, -0.64, z), (-1.84, 0.64, z), (-1.60, 0.64, z)], 0.007, M.steel, h)
    tarp((0.28, 0.56, 0.18), (-1.71, 0.30, 0.81), h, M.canvas, seed=3); box_ammo((0.17, 0.36, 0.16), (-1.72, -0.22, 0.81), h, M.oxide); can((-1.72, -0.52, 0.81), h, M.teal, rot=(0, 0, 90))
    chain((-1.84, -0.60, 0.98), (-1.84, 0.0, 0.98), h, 0.07); many([((0.03, 0.09, 0.05), (-1.63, s * 0.60, 0.70), (0, 0, 0)) for s in (-1, 1)], M.red, h, bevel=0.006); many([((0.008, 0.06, 0.028), (-1.647, s * 0.60, 0.70), (0, 0, 0)) for s in (-1, 1)], simple('g_tail', '#6E1A12', rough=0.25, emit=0.12, spec=0.8), h)
    # ------------------------------------------------ turret: low, wide, slab cheeks stood off the ring
    cyl(0.58, 0.07, (0, 0, 0.01), T.dark, t, n=44, bevel=0.008); bolts([(0.555 * math.cos(D(a)), 0.555 * math.sin(D(a)), 0.048) for a in range(0, 360, 12)], T.steel, t, r=0.010, h=0.012, n=6)
    plan = [(0.66, -0.30), (0.66, 0.30), (0.36, 0.62), (-0.52, 0.60), (-0.82, 0.42), (-0.82, -0.42), (-0.52, -0.60), (0.36, -0.62)]; dent(tag(prism(plan, 0.32, (0, 0, 0.20), T.rust, t, bevel=0.010, top=0.90), tint=0.52), 0.008, 2.2, 3)
    top = [(x * 0.89 - 0.01, y * 0.89) for x, y in plan]; tag(prism(top, 0.020, (0, 0, 0.368), T.rust, t, bevel=0.005), tint=0.48)
    for i in range(8): a, b = plan[i], plan[(i + 1) % 8]; weld((a[0] * 0.9, a[1] * 0.9, 0.36), (b[0] * 0.9, b[1] * 0.9, 0.36), t, 0.009, T.oxide)
    for s in (-1, 1):       # appliqué: sections of bilge plate and grating welded on at a stand-off
        plate((0.56, 0.30, 0.030), (0.62, s * 0.44, 0.20), T.rust2 if s > 0 else T.rust, t, rot=(0, 0, 0) and (0, 0, 0) or (s * 72, 0, s * -44), amp=0.012, rivets=0.10, tint=0.45); plate((0.74, 0.27, 0.022), (-0.10, s * 0.655, 0.20), T.cream, t, rot=(s * 82, 0, 0), amp=0.018, rivets=0.11) if s < 0 else wheelhouse(t); many([((0.02, 0.07, 0.02), (x, s * 0.625, z), (0, 0, 0)) for x in (-0.38, 0.18) for z in (0.12, 0.28)], T.steel, t)
        for i in range(3): cyl(0.028, 0.13, (0.36 - i * 0.075, s * 0.715, 0.24), T.dark, t, rot=(s * -58, 34, 0), n=12, bevel=0.004)          # smoke pots
    # roof: commander's cupola is the tug's old chart-table hatch; loader's hatch; sight; vents
    lathe([(0.185, 0), (0.185, 0.055), (0.165, 0.085), (0.15, 0.085)], T.rust2, t, (-0.18, 0.26, 0.375), n=30); port(-0.18, 0.26, 0.455, 0.135, T.rust, t, rot=165, s=T, open_=True); person((-0.165, 0.26, 0.405), t, 'ochre', rot=24, s=T)
    for a in range(-60, 61, 40): periscope(-0.18 + 0.175 * math.cos(D(a)), 0.26 + 0.175 * math.sin(D(a)), 0.42, t, a, T)
    port(-0.20, -0.26, 0.378, 0.125, T.rust2, t, rot=-170, s=T); box((0.13, 0.12, 0.09), (0.34, 0.26, 0.42), T.dark, t, bevel=0.010, taper=(0.82, 0.9)); box((0.012, 0.085, 0.05), (0.402, 0.26, 0.425), T.glass, t, bevel=0.003); lathe([(0.055, 0), (0.055, 0.03), (0.075, 0.035), (0.070, 0.055), (0.001, 0.065)], T.steel, t, (0.16, -0.40, 0.378), n=20)
    plate((0.30, 0.24, 0.014), (0.24, -0.06, 0.383), T.cream, t, rot=(0, 0, 4), rivets=0.07, tint=0.42); seam((-0.50, -0.50, 0.380), (-0.50, 0.50, 0.380), t, w=0.010); seam((0.06, 0.0, 0.380), (-0.50, 0.0, 0.380), t, w=0.008)
    for s in (-1, 1): rod([(0.10, s * 0.50, 0.375), (0.10, s * 0.50, 0.41), (-0.12, s * 0.51, 0.41), (-0.12, s * 0.51, 0.375)], 0.006, T.steel, t); torus(0.028, 0.007, (0.48, s * 0.36, 0.385), T.steel, t, 'Y', n=12, seg=5)
    stencil('12', 0.15, (-0.64, 0.02, 0.382), T.mark, t, rot=(0, 0, -90), bold=0.002)
    # deck gun: mantlet, canvas boot, recoil cylinders, long stepped tube, baffle brake
    box((0.20, 0.50, 0.28), (0.72, 0, 0.19), T.dark, t, bevel=0.018, taper=(0.8, 0.94)); dent(lathe([(0.125, -0.02), (0.135, 0.03), (0.112, 0.06), (0.122, 0.10), (0.098, 0.13), (0.104, 0.17), (0.085, 0.20)], T.canvas, t, (0.80, 0, 0.19), 'X', n=26), 0.010, 8, 1)
    barrel([('steel', [(0.082, 0.16), (0.082, 0.52), (0.070, 0.55), (0.066, 1.10)]), ('rust2', [(0.076, 0.60), (0.076, 0.86)]), ('steel', [(0.058, 1.08), (0.052, 1.62)]), ('dark', [(0.060, 1.56), (0.082, 1.58), (0.082, 1.62), (0.060, 1.63), (0.060, 1.66), (0.082, 1.67), (0.082, 1.71), (0.060, 1.72), (0.060, 1.75), (0.080, 1.76), (0.080, 1.79), (0.045, 1.79), (0.045, 1.70)])], t, (0.80, 0, 0.19)); cyl(0.046, 0.01, (2.585, 0, 0.19), T.gap, t, 'X', bevel=0)
    for y in (-0.105, 0.105): cyl(0.032, 0.46, (1.03, y, 0.265), T.dark, t, 'X', n=14, bevel=0.005); cyl(0.018, 0.16, (1.32, y * 0.9, 0.265), T.steel, t, 'X', n=10)
    for x in (1.46, 1.50, 1.54, 1.58): torus(0.078, 0.009, (x, 0, 0.19), T.rope, t, 'X', n=18, seg=5)
    cyl(0.017, 0.44, (0.98, -0.235, 0.245), T.dark, t, 'X', n=10); cyl(0.030, 0.16, (0.84, -0.235, 0.245), T.steel, t, 'X', n=12)      # coaxial gun
    # bustle basket, overfilled
    for z in (0.08, 0.19, 0.30): rod([(-0.76, -0.50, z), (-1.10, -0.48, z), (-1.10, 0.48, z), (-0.76, 0.50, z)], 0.007, T.steel, t)
    for y in (-0.48, -0.16, 0.16, 0.48): rod([(-0.80, y, 0.08), (-1.10, y, 0.08), (-1.10, y, 0.30)], 0.007, T.steel, t)
    roll((-0.95, -0.44, 0.17), (-0.95, 0.16, 0.18), 0.085, t, T.tarp, s=T, straps=4); roll((-0.99, -0.20, 0.31), (-0.97, 0.42, 0.30), 0.066, t, T.canvas, s=T); box_ammo((0.17, 0.26, 0.16), (-0.95, 0.32, 0.09), t, T.oxide, 4, T); can((-0.98, -0.44, 0.20), t, T.cream, (0, 12, 90), T); tag(tarp((0.30, 0.40, 0.10), (-0.94, 0.05, 0.27), t, T.canvas, T, 8, 9), True)
    whip((-0.70, -0.40, 0.37), 0.95, t, T); whip((-0.72, 0.36, 0.37), 0.62, t, T, -14); rope_coil((-0.62, -0.28, 0.379), 0.085, t, s=T, turns=5)
    bell((0.36, -0.28, 0.378), t, T, rot=-38); stain('wear', (-0.16, 0.02, 0.3865), 0.62, 0.66, t); stain('wear', (0.10, 0.36, 0.3865), 0.30, 0.50, t, 20); stain('oil', (0.30, -0.10, 0.386), 0.20, 0.30, t)
    return dict(hull=h, turret=t, mount=(-0.06, 0, 0.84), muzzles=[(2.60, 0, 0.19)], muzzles2=[(1.22, -0.235, 0.245)], exhausts=[(-1.43, 0.28, 1.24), pipe], lamps=lamps, cell=6.0, lift=0.3, tcell=6.0, tlift=0.2, drum=(0.5, 0.34), blast=[(-0.95, -0.12, 0.80, 0.36), (0.95, 0.80, 0.80, 0.24)], slew=38, slip=(-0.12, -0.2), gun=(0.78, 0.19, 4.5), tilt=(8, 0.5), bleach=[(-0.86, 0.28, 0.82, 0.16), (-1.36, 0.28, 1.1, 0.14)], tbleach=[(-0.18, 0.26, 0.46, 0.15)], size=1.7)
