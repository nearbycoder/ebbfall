"""Cordon Authority ground machines: Bailiff, Assessor, Collector, Auditor, Usher. An army of public-works plant: folded and welded enamel plate, dulled cobalt, plate numbers,
meter boxes, conduit and paperwork, long in the field. One function per machine, see authority.py for what it returns."""
from authority_parts import *

# ================================================================ Bailiff: a bank van cut down to a wedge
def bailiff():
    h, t = root('hull'), root('turret'); E, E2, C, G = M.enamel, M.enamel2, M.cobalt, M.gunmetal
    # chassis: axles, springs, sump
    box((1.96, 0.46, 0.16), (-0.02, 0, 0.27), M.ink, h, bevel=0.01)
    for x in (0.70, -0.70): cyl(0.035, 0.86, (x, 0, 0.29), M.dark, h, 'Y', n=12); cyl(0.085, 0.12, (x, 0.04, 0.29), M.dark, h, 'Y', n=14)
    for x in (0.70, -0.70):
        for s in (-1, 1): road_wheel(x, s * 0.525, 0.29, 0.295, 0.205, h, hub=T.oxide if x < 0 and s < 0 else None); many([((0.34, 0.030, 0.008), (x, s * 0.36, 0.33 + i * 0.011), (0, 0, 0)) for i in range(4)], M.dark, h)
    # hull: a wedge of flat plate, high at the ring, falling to the nose
    paint_ = lambda i, sd: {('top', 0): (C, 0.42), ('top', 1): (E, 0.38), ('top', 2): (E, 0.46), ('top', 3): (E2, 0.5), ('top', 4): (C, 0.46)}.get((sd, i)) or ((E2, 0.42) if sd in ('rear', 'bot') else (C, 0.4) if (sd, i) == ('pu', 4) else (E, 0.5 if i % 2 else 0.40))
    F = body([(-1.08, .34, .50, .59, .26, .35, .27), (-0.80, .28, .48, .73, .30, .40, .31), (-0.28, .26, .48, .77, .30, .41, .32), (0.20, .26, .48, .77, .30, .41, .31), (0.50, .26, .47, .61, .30, .41, .31), (1.08, .32, .40, .45, .24, .33, .26)], paint_, h, rivets=0.095)
    edge_weld(F, [(i, 'su') for i in range(5)], h); [edge_weld(F, [(i, 'top')], h) for i in range(5)]
    for k_, n in (((1, 'su'), 5), ((1, 'pu'), 5), ((2, 'su'), 5), ((2, 'pu'), 4), ((3, 'su'), 2), ((0, 'rear'), 4), ((1, 'sl'), 5), ((2, 'pl'), 5)): weep(F[k_], n, h)
    for i, sp in ((0, 180), (1, 180), (2, 0), (3, 0), (4, 0)): weep(F[i, 'top'], 4, h, spin=sp, L=(0.07, 0.2))
    # ram: folded blade on two push arms, notice stencilled across it, one end bent back
    for s in (-1, 1): bars([((0.86, s * 0.20, 0.30), (1.20, s * 0.20, 0.29), 0.05, 0.06), ((0.96, s * 0.20, 0.42), (1.17, s * 0.22, 0.36), 0.026, 0.03)], G, h, bevel=0.005)
    lo, hi = [(1.14, -0.56), (1.245, -0.34), (1.245, 0.34), (1.17, 0.57)], [(1.06, -0.55), (1.155, -0.33), (1.155, 0.33), (1.09, 0.56)]; R_ = []
    for i in range(3): (xa, ya), (xb, yb) = lo[i], lo[i + 1]; (xc, yc), (xd, yd) = hi[i + 1], hi[i]; R_.append(panel(Face((xa, ya, 0.13), (xb, yb, 0.13), (xc, yc, 0.45), (xd, yd, 0.45)), (E2, 0.46), h, t=0.022, rivets=0, amp=0.010) if False else panel(Face((xa, ya, 0.13), (xb, yb, 0.13), (xc, yc, 0.45), (xd, yd, 0.45)), E2, h, t=0.022, rivets=0, amp=0.010, tint=0.46))
    hazard(R_[1], 0.64, 0.15, h, 0, 0.06, pitch=0.14, worn=0.12); hazard(R_[0], 0.20, 0.15, h, 0, 0.06, pitch=0.14, worn=0.02); hazard(R_[2], 0.18, 0.15, h, 0, 0.06, pitch=0.14, worn=0.10); R_[1].text('FINAL NOTICE', 0.075, 0, -0.075, 'dark', h)
    many([((0.018, 1.10, 0.030), (1.105, 0, 0.462), (0, -15, 0))], G, h, bevel=0.004); many([((0.10, 0.020, 0.018), (1.10, y, 0.45), (0, -15, 0)) for y in (-0.42, -0.14, 0.14, 0.42)], G, h)
    lamps = [headlamp((1.02, s * 0.25, 0.545), 0.040, h, stalk=0.03) for s in (-1, 1)]
    # windscreen: two armoured flaps on the slope, the driver's propped open
    f = F[3, 'top']; f2 = panel(flat(0, 0, 0, 1, 1) and Face(f.at(-0.12, -0.27, .014), f.at(0.12, -0.27, .014), f.at(0.12, -0.02, .014), f.at(-0.12, -0.02, .014)), E, h, t=0.014, rivets=0.07, tint=0.40); many([((0.012, 0.15, 0.010), f2.at(0.02, 0, 0.020), f.R)], M.gap, h)
    many([((0.20, 0.22, 0.006), f.at(0.0, 0.135, 0.018), f.R)], dglass(), h); many([((0.012, 0.25, 0.018), f.at(q, 0.135, 0.020), f.R) for q in (-0.11, 0.11)] + [((0.23, 0.012, 0.018), f.at(0, 0.135 + q, 0.020), f.R) for q in (-0.12, 0.0, 0.12)], G, h)
    box((0.20, 0.25, 0.016), f.at(-0.16, 0.135, 0.105), E, h, rot=(0, -14, 0), bevel=0.004); rod([f.at(-0.02, 0.24, 0.02), f.at(-0.09, 0.24, 0.10)], 0.005, M.steel, h)
    # bonnet: louvres over the radiator, towing eye, number
    f = F[4, 'top']; louvres(f, 0.20, 0.22, 6, h, -0.12, 0.0, spin=90); f.text('B 07', 0.105, 0.14, 0.0, 'light', h, -90); many([((0.02, 0.05, 0.012), f.at(x, s * 0.21, 0.02), f.R) for x in (-0.2, 0.2) for s in (-1, 1)], M.steel, h)
    for s in (-1, 1): shackle((1.10, s * 0.10, 0.37), h)
    # wings: thin, kicked about, one of them cobalt, one rear panel gone
    for x, s, mf, tn in ((0.70, 1, lambda i: E, (0.38, 0.5, 0.42)), (0.70, -1, lambda i: E2, (0.5, 0.45, 0.5)), (-0.70, 1, lambda i: C if i == 1 else E, (0.36, 0.42, 0.45)), (-0.70, -1, lambda i: None if i == 0 else E, (0.5, 0.42, 0.40))):
        w = mudguard(x, s * 0.345, s * 0.650, 0.645, 0.30, h, E, tn, drop=0.11, run=0.13, mf=mf); weep(w, 3, h, spin=s * 90, L=(0.05, 0.13))
    # side bins and doors
    for s, (a, b) in ((1, (-0.40, 0.36)), (-1, (-0.40, 0.10))):
        g = slab(a, b, *sorted((s * 0.40, s * 0.575)), 0.30, 0.50, h, lambda sd, i: (E2, 0.46) if sd != 'top' else (E, 0.42), 2 if s > 0 else 1, rivets=0.09, core=M.dark)
        f = g['+y' if s > 0 else '-y', 0]; weep(f, 4, h); many([((0.05, 0.014, 0.018), f.at(0.08, 0.05, 0.02), (0, 0, 0))], M.steel, h); f.text('07', 0.10, -0.06, -0.01, 'dark', h); step(((a + b) / 2, s * 0.58, 0.31), 0.16, h, side=s)
    for s, sd in ((1, 'pu'), (-1, 'su')):
        f = F[1, sd]; q = -1 if s > 0 else 1; seam(f.at(-0.16, -0.16, 0.016), f.at(-0.16, 0.16, 0.016), h, 0.008); seam(f.at(0.18, -0.16, 0.016), f.at(0.18, 0.16, 0.016), h, 0.008); many([((0.11, 0.030, 0.012), f.at(0.02, 0.07 * q, 0.018), f.R)], M.gap, h); many([((0.15, 0.012, 0.016), f.at(0.02, (0.07 + d) * q, 0.020), f.R) for d in (-0.024, 0.024)], G, h); rod([f.at(0.13, -0.03, 0.015), f.at(0.13, -0.03, 0.04), f.at(0.13, 0.05, 0.04), f.at(0.13, 0.05, 0.015)], 0.006, M.steel, h)
    meter((-0.06, 0.545, 0.512), 180, h).scale = (0.8, 0.8, 0.62); conduit([(-0.06, 0.52, 0.62), (-0.06, 0.44, 0.68), (-0.10, 0.36, 0.772), (-0.30, 0.335, 0.792)], h, 0.008); insp((-0.15, 0.585, 0.42), h, (0, 60, 90))
    cable([(0.55, -0.44, 0.44), (0.30, -0.60, 0.30), (0.12, -0.60, 0.42), (0.02, -0.50, 0.52), (-0.32, -0.46, 0.53), (-0.45, -0.60, 0.40)], 0.009, M.steel, h)
    # roof: driver's hatch to port of the ring, vents
    port(0.06, 0.18, 0.785, 0.10, E2, h, rot=180); periscope(0.165, 0.18, 0.785, h); band(F[2, 'top'], 0.10, 0.60, h, -0.18, 0)
    # tail: document chest chained to the deck, exhaust, spare wheel, can
    f = F[0, 'top']; g = group(h, (-0.93, 0.02, 0.665), (0, -27 + 12, 0)); box_ammo((0.23, 0.36, 0.17), (0, 0, 0), g, E, 3); flat(0, 0, 0.172, 0.23, 0.36).text('FORMS', 0.062, 0, 0, 'dark', g, -87); band(flat(0, 0, 0.162, 1, 1), 0.06, 0.37, g, 0.085, 0, worn=0.2)
    strap([(-0.12, 0.10, 0.02), (-0.12, 0.10, 0.178), (0.12, 0.10, 0.178), (0.12, 0.10, 0.02)], g, w=0.018); chain((-1.07, 0.22, 0.66), (-0.80, 0.22, 0.75), h, 0.03, r=0.006, link=0.036)
    ep = exhaust([(-0.36, -0.36, 0.60), (-0.55, -0.405, 0.60), (-0.60, -0.41, 0.74), (-0.78, -0.40, 0.77), (-0.98, -0.385, 0.75)], 0.026, h); lathe([(0.04, 0), (0.05, 0.015), (0.05, 0.20), (0.04, 0.215)], M.oxide, h, (-0.62, -0.405, 0.77), 'X', (0, 0, 180), 16); many([((0.012, 0.11, 0.012), (x, -0.40, 0.80), (0, 0, 0)) for x in (-0.66, -0.72, -0.79)], M.steel, h); smear(-0.90, -0.30, 0.735, 0.20, 0.16, h, 20)
    wheel = old_tyre((-1.17, -0.02, 0.50), 0.235, h, axis='X', rot=(0, 14, 0)); cyl(0.13, 0.05, (-1.175, -0.02, 0.50), E2, h, 'X', rot=(0, 14, 0)); bolts([(-1.205, -0.02 + 0.085 * math.cos(D(a)), 0.50 + 0.085 * math.sin(D(a))) for a in range(0, 360, 60)], M.steel, h, r=0.011, axis='X', n=6)
    can((-1.02, 0.30, 0.60), h, G, rot=(0, -20, 0)); many([((0.02, 0.09, 0.045), (-1.10, s * 0.31, 0.46), (0, 0, 0)) for s in (-1, 1)], tail_red(), h, bevel=0.004); whip((-0.74, -0.24, 0.74), 0.60, h)
    roll((-0.66, 0.28, 0.80), (-0.66, -0.20, 0.80), 0.048, h, gtarp(M), straps=3)
    # ------------------------------------------------ turret: one man, one gun, one lamp
    cyl(0.275, 0.05, (0, 0, 0.01), T.dark, t, n=32, bevel=0.006); bolts([(0.262 * math.cos(D(a)), 0.262 * math.sin(D(a)), 0.038) for a in range(0, 360, 20)], T.steel, t, r=0.008, h=0.010, n=6)
    lo = [(0.27, -0.12), (0.27, 0.12), (0.08, 0.245), (-0.20, 0.235), (-0.32, 0.12), (-0.32, -0.12), (-0.20, -0.235), (0.08, -0.245)]; hi = [(0.17, -0.10), (0.17, 0.10), (0.05, 0.19), (-0.18, 0.185), (-0.27, 0.10), (-0.27, -0.10), (-0.18, -0.185), (0.05, -0.19)]
    S, z = tower(lo, hi, 0.03, 0.235, lambda i: {2: (T.cobalt, 0.46), 6: (T.enamel2, 0.5), 4: (T.enamel2, 0.45)}.get(i, (T.enamel, 0.44)), t, rivets=0.08, roof=(T.enamel, 0.40)); [weep(f, 3, t, L=(0.05, 0.14), W=0.035) for f in S]
    band(top(-0.05, 0, z), 0.13, 0.38, t, -0.12, 0, T.cobalt, worn=0.22); port(-0.06, 0.04, z, 0.088, T.enamel2, t, rot=180, s=T); periscope(0.09, 0.05, z, t, 0, T)
    mz = machine_gun((0.28, -0.015, 0.145), 0.70, t, r=0.020, feed=1); many([((0.05, 0.16, 0.13), (0.245, -0.015, 0.145), (0, 0, 0))], T.gunmetal, t, bevel=0.006); smear(0.62, -0.015, 0.155, 0.01, 0.01, t)
    searchlight((0.06, -0.30, 0.215), 0.062, t); many([((0.05, 0.10, 0.014), (0.05, -0.27, 0.105), (0, 0, 0))], T.gunmetal, t); cable([(0.0, -0.30, 0.21), (-0.08, -0.29, 0.13), (-0.14, -0.22, 0.16)], 0.007, T.rubber, t)
    smoke_pots((0.04, 0.275, 0.13), 3, t, rot=(0, 0, 62), r=0.020, L=0.09, pitch=0.05); box_ammo((0.12, 0.20, 0.10), (-0.36, 0.02, 0.06), t, T.enamel2, 90, s=T); rod([(-0.16, 0.21, 0.20), (-0.16, 0.235, 0.23), (-0.02, 0.235, 0.235), (-0.02, 0.215, 0.20)], 0.006, T.steel, t)
    return dict(hull=h, turret=t, mount=(-0.16, 0, 0.79), muzzles=[mz], lamps=lamps, exhausts=[ep], drum=(0.27, 0.24), size=1.15, slew=58, slip=(-0.10, 0.08), blast=[(0.62, 0.05, 0.60, 0.20)], face=3)

# ================================================================ Assessor: the standard tank, low, flat and numbered
def assessor():
    h, t = root('hull'), root('turret'); E, E2, C, G = M.enamel, M.enamel2, M.cobalt, M.gunmetal
    for s in (-1, 1): track(h, s * 0.735, 2.92, 0.50, 0.36, wheels=6)
    body([(-1.38, .26, .38, .50, .42, .52, .54), (-1.16, .20, .34, .52, .52, .54, .54), (1.06, .18, .34, .50, .52, .54, .54), (1.46, .31, .37, .43, .46, .50, .52)], lambda i, sd: (E2, 0.42) if sd in ('front', 'rear', 'sl', 'pl', 'su', 'pu') else None, h, rivets=0.12)
    # deck: full width over the tracks, nose and tail cut back
    tn = {('top', 0): (E2, 0.46), ('top', 1): (E, 0.40), ('top', 2): (E, 0.45), ('top', 3): (C, 0.44)}
    F = body([(-1.46, .49, .52, .54, .88, .91, .84), (-1.22, .49, .53, .605, .90, .93, .80), (-0.36, .49, .54, .625, .90, .935, .80), (0.62, .49, .54, .625, .90, .935, .78), (1.40, .42, .45, .475, .86, .89, .80)], lambda i, sd: tn.get((sd, i)) or ((E2, 0.44) if sd in ('front', 'rear', 'bot') else (E, 0.5 if i % 2 else 0.42)), h, rivets=0.11)
    edge_weld(F, [(i, 'su') for i in range(4)] + [(i, 'top') for i in range(4)], h)
    weep(F[3, 'top'], 7, h, spin=0, L=(0.10, 0.3)); [weep(F[i, 'top'], 6, h, spin=sp, L=(0.08, 0.22)) for i, sp in ((1, 90), (2, -90), (0, 180), (1, -90), (2, 90))]
    # skirts
    for s, q in ((1, [(0.52, E, 0.45, 4, None), (0.56, C, 0.42, 3, '31'), (0.56, E, 0.40, 5, None), (0.54, E2, 0.50, 2, 'SILL 3'[:0] or None), (0.50, E, 0.45, 9, None)]), (-1, [(0.52, E2, 0.5, 5, None), (0.56, E, 0.40, 3, '31'), (0.56, None), (0.54, C, 0.45, 4, None), (0.50, E, 0.42, 3, None)])): skirt(q, s * 0.945, 0.17, 0.515, h, s, x1=1.34)
    for s in (-1, 1):
        plate((0.20, 0.34, 0.014), (1.50, s * 0.73, 0.415), E, h, rot=(0, 34, RNG.uniform(-3, 3)), amp=0.02, rivets=0.11, tint=0.42); plate((0.22, 0.34, 0.014), (-1.53, s * 0.73, 0.43), M.rubber, h, rot=(0, -62, 0), amp=0.02)
        shackle((1.50, s * 0.36, 0.33), h); shackle((-1.42, s * 0.36, 0.34), h)
    # glacis: hatch, lamps on stalks, spare links, tow wire, plate number
    f = F[3, 'top']; lamps = []
    for s in (-1, 1): g = group(h, f.at(0.28, s * 0.62, 0.02), (0, 11, 0)); lamps.append(tuple(Vector(f.at(0.28, s * 0.62, 0.02)) + Vector((0.03, 0, 0.07)))); headlamp((0, 0, 0.065), 0.042, g, stalk=0.03); rod([(0.06, -0.085, 0), (0.07, -0.085, 0.12), (0.07, 0.085, 0.12), (0.06, 0.085, 0)], 0.007, M.steel, g)
    f.text('A 31', 0.15, 0.17, -0.22, 'light', h, -90); links(1.235, 0.04, f.at(0.225, 0, 0.016)[2], 4, 0.115, h, (0, 11, 0)); hazard(f, 0.05, 1.40, h, 0.355, 0, pitch=0.13, worn=0.05)
    port(0.80, 0.30, 0.612, 0.125, E2, h, rot=180); [periscope(0.955 - abs(a) * 0.001, 0.30 + (1 - i) * 0.095, 0.585, h, a) for i, a in enumerate((28, 0, -28))]; port(0.80, -0.32, 0.612, 0.10, E, h, rot=150)
    cable([(1.42, -0.40, 0.44), (1.22, -0.62, 0.53), (0.60, -0.70, 0.645), (-0.2, -0.71, 0.645), (-0.9, -0.68, 0.64), (-1.38, -0.50, 0.58)], 0.012, M.steel, h); many([((0.03, 0.05, 0.03), (x, -0.705, 0.645), (0, 0, 0)) for x in (0.45, -0.05, -0.65)], G, h, bevel=0.004)
    # fenders: numbered bins, the meter, tools, a lashed tarpaulin
    g = slab(-0.16, 0.44, 0.70, 0.90, 0.625, 0.755, h, lambda sd, i: (E2, 0.45 + i * 0.07) if sd == 'top' else (E, 0.42), 2, rivets=0.09); many([((0.03, 0.014, 0.05), (x, 0.905, 0.72), (0, 0, 0)) for x in (0.0, 0.30)], M.steel, h); g['top', 1].text('FORM 9', 0.055, 0, 0, 'dark', h); band(g['top', 0], 0.28, 0.06, h, 0, 0.06)
    g = slab(-1.10, -0.66, 0.71, 0.90, 0.615, 0.72, h, lambda sd, i: (E, 0.40), 1, rivets=0.09); weep(g['top', 0], 4, h, spin=90, L=(0.05, 0.12)); can((-0.30, 0.80, 0.625), h, G, rot=(0, 0, 4)); can((-0.40, 0.80, 0.625), h, E2, rot=(0, 0, -3)); rod([(-0.24, 0.71, 0.74), (-0.46, 0.71, 0.74)], 0.006, M.leather, h)
    roll((-0.40, -0.82, 0.685), (-1.02, -0.83, 0.68), 0.062, h, gtarp(M), straps=4); pry_tools(-0.28, 0.40, -0.82, 0.655, h); meter((0.56, -0.83, 0.612), 0, h).scale = (0.9, 0.9, 0.7); conduit([(0.56, -0.79, 0.66), (0.56, -0.72, 0.655), (0.50, -0.64, 0.655), (-0.50, -0.64, 0.655), (-0.62, -0.55, 0.64)], h, 0.008); insp((0.53, -0.865, 0.66), h, (0, 70, -60))
    # engine deck: louvre banks and the deck pump
    for y in (-0.30, 0.30): grille(-0.95, y, 0.50, 0.40, 0.632, h, n=13, frame=E2)
    pump((-0.61, 0.0, 0.632), 0.085, h, spin=90); hose([(-0.61, 0.17, 0.677), (-0.60, 0.30, 0.67), (-0.52, 0.46, 0.665), (-0.60, 0.60, 0.665), (-0.78, 0.62, 0.66)], 0.020, M.rubber, h); valve((-0.66, -0.13, 0.632), 0.040, h); [cyl(0.034, 0.024, (x, y, 0.645), M.steel, h, n=12, bevel=0.005) for x, y in ((-1.22, 0.0), (-0.50, -0.50))]
    eps = []
    for s in (-1, 1): eps.append(exhaust([(-1.20, s * 0.62, 0.60), (-1.30, s * 0.62, 0.66), (-1.42, s * 0.62, 0.665), (-1.56, s * 0.63, 0.64)], 0.034, h)); tag(lathe([(0.048, 0.0), (0.048, 0.15)], E2, h, (-1.46, s * 0.62, 0.66), 'X', n=14, cap=False), tint=0.35); smear(-1.32, s * 0.60, 0.612, 0.22, 0.24, h, 0)
    f = F[0, 'rear']; band(f, 1.5, 0.05, h, 0, 0); hazard(F[0, 'top'], 0.14, 0.46, h, 0.02, 0.0, pitch=0.13, worn=0.10); box_ammo((0.15, 0.34, 0.13), (-1.50, -0.02, 0.40), h, E2); many([((0.02, 0.08, 0.04), (-1.475, s * 0.80, 0.48), (0, 0, 0)) for s in (-1, 1)], tail_red(), h, bevel=0.004)
    # ------------------------------------------------ turret: a flat casemate with sloped cheeks, long single gun
    cyl(0.56, 0.06, (0, 0, 0.01), T.dark, t, n=44, bevel=0.006); bolts([(0.535 * math.cos(D(a)), 0.535 * math.sin(D(a)), 0.043) for a in range(0, 360, 12)], T.steel, t, r=0.009, h=0.010, n=6); e, e2, c, gm = T.enamel, T.enamel2, T.cobalt, T.gunmetal
    lo = [(0.64, -0.22), (0.64, 0.22), (0.30, 0.58), (-0.44, 0.56), (-0.68, 0.36), (-0.68, -0.36), (-0.44, -0.56), (0.30, -0.58)]; hi = [(0.50, -0.19), (0.50, 0.19), (0.20, 0.45), (-0.42, 0.44), (-0.62, 0.30), (-0.62, -0.30), (-0.42, -0.44), (0.20, -0.45)]
    S, z = tower(lo, hi, 0.04, 0.265, lambda i: {1: (e2, 0.46), 7: (e, 0.40), 2: (e, 0.46), 6: (e, 0.5)}.get(i, (e, 0.42)), t, rivets=0.095, roof=(e, 0.42)); [weep(f, 4, t, L=(0.06, 0.16), W=0.045) for f in S]
    for i in range(8): a, b = hi[i], hi[(i + 1) % 8]; weld((a[0], a[1], z - 0.006), (b[0], b[1], z - 0.006), t, 0.007, T.gunmetal)
    R = top(0, 0, z); band(R, 0.20, 0.80, t, -0.46, 0, c, worn=0.24); R.text('31', 0.15, -0.46, 0.20, 'light', t, -90); weep(top(-0.1, 0, z, 0.9, 0.8), 7, t, spin=-90, L=(0.08, 0.2)); weep(top(-0.1, 0, z, 0.9, 0.8), 6, t, spin=90, L=(0.08, 0.2))
    for s in (-1, 1):       # cheek plates stood off on studs, the starboard one swapped from another machine
        f = S[1 if s > 0 else 7]; q = [f.at(x * f.w * 0.40, y * f.h * 0.44, 0.05) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; g = panel(Face(*q), c if s > 0 else e2, t, t=0.022, rivets=0.10, amp=0.008, tint=0.44); many([((0.03, 0.03, 0.05), f.at(x, y, 0.03), f.R) for x in (-0.12, 0.12) for y in (-0.05, 0.05)], gm, t); weep(g, 3, t)
        smoke_pots((0.06, s * 0.60, 0.13), 4, t, rot=(0, 0, s * 52), r=0.023, L=0.10, pitch=0.056); rod([(-0.06, s * 0.505, 0.20), (-0.06, s * 0.54, 0.225), (-0.34, s * 0.54, 0.225), (-0.34, s * 0.50, 0.20)], 0.007, T.steel, t)
    # mantlet, gun
    prism([(0.56, 0.05), (0.78, 0.085), (0.80, 0.16), (0.74, 0.245), (0.54, 0.255)], 0.40, (0, 0, 0), gm, t, axis='Y', bevel=0.010); bolts([(0.765, y, 0.215) for y in (-0.16, -0.08, 0.08, 0.16)], T.steel, t, r=0.010, n=6)
    barrel([('canvas', [(0.085, -0.04), (0.092, 0.0), (0.074, 0.03), (0.080, 0.06), (0.062, 0.09)])], t, (0.80, 0, 0.16)); barrel([('gunmetal', [(0.052, 0.06), (0.050, 0.30)]), ('enamel2', [(0.060, 0.14), (0.060, 0.46)]), ('gunmetal', [(0.050, 0.46), (0.046, 0.62)]), ('enamel', [(0.044, 0.60), (0.068, 0.625), (0.068, 0.80), (0.044, 0.825)]), ('gunmetal', [(0.042, 0.80), (0.037, 1.24)]), ('dark', [(0.038, 1.16), (0.056, 1.17), (0.056, 1.20), (0.038, 1.205), (0.038, 1.235), (0.056, 1.24), (0.056, 1.275), (0.030, 1.275), (0.030, 1.20)])], t, (0.80, 0, 0.16)); cyl(0.030, 0.006, (2.066, 0, 0.16), T.gap, t, 'X', bevel=0)
    for x in (0.96, 1.10, 1.24): torus(0.061, 0.006, (x, 0, 0.16), T.steel, t, 'X', n=18, seg=5)
    for x in (1.66, 1.70, 1.74, 1.78, 1.82): lathe([(0.0415, 0), (0.0415, 0.014)], ink('light', 0.30), t, (x, 0, 0.16), 'X', n=16, cap=False)
    cyl(0.014, 0.30, (0.92, -0.145, 0.19), gm, t, 'X', n=10); cyl(0.022, 0.10, (0.84, -0.145, 0.19), T.steel, t, 'X', n=10); headlamp((0.80, 0.155, 0.275), 0.030, t, s=T, stalk=0.02)
    # roof: assessor's cupola with a head out of it, sight, loader's hatch, inspection plates
    lathe([(0.165, 0), (0.165, 0.045), (0.148, 0.065), (0.130, 0.065)], e2, t, (-0.16, 0.20, z), n=28); port(-0.16, 0.20, z + 0.060, 0.118, e, t, rot=170, s=T, open_=True); crew((-0.15, 0.20, z - 0.03), t, 6); [periscope(-0.16 + 0.155 * math.cos(D(a)), 0.20 + 0.155 * math.sin(D(a)), z + 0.04, t, a, T) for a in (-60, -20, 20, 60)]
    port(-0.18, -0.22, z, 0.112, e2, t, rot=-160, s=T); box((0.13, 0.12, 0.085), (0.30, 0.18, z + 0.042), gm, t, bevel=0.008, taper=(0.85, 0.92)); box((0.008, 0.085, 0.045), (0.362, 0.18, z + 0.046), dglass(), t, bevel=0.002); panel(flat(0.22, -0.16, z + 0.0, 0.22, 0.20, 4), e2, t, t=0.012, rivets=0.07, tint=0.5); lathe([(0.045, 0), (0.045, 0.025), (0.062, 0.03), (0.058, 0.048), (0.001, 0.056)], gm, t, (0.02, -0.02, z), n=18)
    for s in (-1, 1): torus(0.024, 0.006, (0.40, s * 0.22, z + 0.012), T.steel, t, 'Y', n=12, seg=5)
    caged((-0.40, -0.36, z), t, 0.026, T); conduit([(-0.40, -0.33, z + 0.006), (-0.40, -0.05, z + 0.006), (-0.30, 0.02, z + 0.006)], t, 0.006, T)
    # bustle: bin and rack
    B = slab(-0.96, -0.67, -0.33, 0.33, 0.07, 0.215, t, lambda sd, i: (e2, 0.46) if sd != 'top' else (e, 0.45), 1, rivets=0.09, core=T.dark); [rod([(-0.66, -0.36, q), (-1.02, -0.35, q), (-1.02, 0.35, q), (-0.66, 0.36, q)], 0.0065, T.steel, t) for q in (0.10, 0.20, 0.30)]; [rod([(-1.02, y, 0.08), (-1.02, y, 0.30)], 0.0065, T.steel, t) for y in (-0.35, 0, 0.35)]
    roll((-0.86, -0.30, 0.285), (-0.87, 0.12, 0.28), 0.062, t, gtarp(T), s=T, straps=4); box_ammo((0.15, 0.17, 0.12), (-0.86, 0.24, 0.222), t, gm, 5, T); whip((-0.56, -0.30, z), 0.85, t, T); whip((-0.56, 0.34, z), 0.55, t, T, -15)
    return dict(hull=h, turret=t, mount=(-0.10, 0, 0.640), muzzles=[(2.075, 0, 0.16)], lamps=lamps, exhausts=eps, drum=(0.50, 0.27), size=1.6, slew=-40, slip=(0.10, -0.16), blast=[(-0.85, 0.12, 0.66, 0.30)], gun=(0.62, 0.16, 4.5), face=2)

# ================================================================ Collector: heavy tank, stepped slab on slab, with the takings chained on behind
def collector():
    h, t = root('hull'), root('turret'); E, E2, C, G = M.enamel, M.enamel2, M.cobalt, M.gunmetal
    for s in (-1, 1): track(h, s * 1.02, 3.72, 0.66, 0.50, wheels=7, link=0.095)
    body([(-1.80, .32, .50, .72, .62, .72, .74), (-1.50, .24, .46, .74, .72, .74, .74), (1.36, .22, .44, .70, .72, .74, .74), (1.84, .40, .50, .58, .66, .70, .72)], lambda i, sd: (E2, 0.38) if sd in ('front', 'rear', 'su', 'pu', 'sl', 'pl') else None, h, rivets=0.13)
    # first step: slab sponsons over the tracks, fore and aft, with a boarding gap between them
    P = {}
    for s in (-1, 1):
        a, b = 0.76, 1.335; yy = lambda q: (s * q[0], s * q[1])
        def spon(rows, mf, key):
            S = [(x, zb, (zb + zt) / 2, zt, 0, 0, 0) for x, zb, zt, *_ in rows]; F = {}
            for i in range(len(rows) - 1):
                (x0, b0, t0), (x1, b1, t1) = rows[i], rows[i + 1]; o0, o1 = b, b; i0, i1 = a, a; lean = 0.055
                q = [(x0, i0, t0), (x1, i1, t1), (x1, o1 - lean, t1), (x0, o0 - lean, t0)]; q = [Vector((x, s * y, z)) for x, y, z in q]; F['top', i] = Face(*(q if s > 0 else (q[3], q[2], q[1], q[0])))
                q = [(x0, o0, b0), (x1, o1, b1), (x1, o1 - lean, t1), (x0, o0 - lean, t0)]; q = [Vector((x, s * y, z)) for x, y, z in q]; F['side', i] = Face(*((q[1], q[0], q[3], q[2]) if s > 0 else q))
            for nm, (x, zb, zt), d in (('rear', rows[0], -1), ('front', rows[-1], 1)): q = [Vector((x, d * s * a, zb)), Vector((x, d * s * b, zb)), Vector((x, d * s * (b - 0.055), zt)), Vector((x, d * s * a, zt))]; F[nm, 0] = Face(*(q if s > 0 else (q[1], q[0], q[3], q[2])))
            n = len(rows); ym = s * (a + b) / 2; mesh([Vector((x, s * y, z)) for x, zb, zt in rows for y, z in ((a, zb), (b, zb), (b - 0.055, zt), (a, zt))], [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(n - 1) for j in range(4)] + [(0, 1, 2, 3), tuple(n * 4 - 4 + j for j in range(4))], M.dark, h); rk.bm_fix(bpy.context.scene.collection.objects[-1])
            for k_, f in F.items(): m, tint = mf(*k_); panel(f, m, h, t=0.020, rivets=0.115, amp=0.007, tint=tint)
            return F
        P[s, 'f'] = spon([(0.52, 0.66, 0.90), (1.22, 0.66, 0.90), (1.64, 0.64, 0.80), (1.80, 0.62, 0.70)], lambda sd, i: (C, 0.44) if (sd, i) == ('top', 1) else (E, 0.3) if sd == 'side' and i % 2 else (E2, 0.46) if sd in ('rear', 'front') else (E, 0.36), 'f')
        P[s, 'r'] = spon([(-1.84, 0.66, 0.80), (-1.50, 0.66, 0.88), (-0.72, 0.66, 0.90), (0.10, 0.66, 0.90)], lambda sd, i: (E2, 0.46) if (sd, i) in (('top', 0), ('rear', 0), ('front', 0)) else (C, 0.42) if (sd, i) == ('side', 1) else (E, 0.38 if i % 2 else 0.28), 'r')
        for k_ in ('f', 'r'):
            F = P[s, k_]
            for i in range(3): weep(F['side', i], 5, h, L=(0.08, 0.2)); weep(F['top', i], 4, h, spin=90 * s if s > 0 else -90, L=(0.08, 0.22)); f = F['side', i]; weld(f.p[2] + f.n * 0.012, f.p[3] + f.n * 0.012, h, 0.009, G)
        # gap: step plate, ladder down the side, grab rails, conduit crossing
        plate((0.40, 0.56, 0.022), (0.31, s * 1.04, 0.675), M.steel, h, rivets=0.10, tint=0.42); ladder((0.31, s * 1.375, 0.14), (0.31, s * 1.335, 0.70), h, w=0.22, n=5, r=0.0105, side=(1, 0, 0)); [rod([(x, s * 1.28, 0.91), (x, s * 1.33, 1.05), (x, s * 1.10, 1.05), (x, s * 1.06, 0.91)], 0.009, M.steel, h) for x in (0.09, 0.54)]
        skirt([(0.50, E2, 0.46, 3, None), (0.66, E, 0.40, 4, 'C 04' if s > 0 else None), (0.40, None), (0.66, E, 0.46, 3, None if s > 0 else 'C 04'), (0.68, E2 if s < 0 else E, 0.44, 6, None), (0.52, E2, 0.42, 4, None)], s * 1.345, 0.22, 0.655, h, s, x1=1.72)
        plate((0.24, 0.50, 0.016), (1.90, s * 1.02, 0.56), M.rubber, h, rot=(0, 42, 0), amp=0.02); plate((0.24, 0.50, 0.016), (-1.94, s * 1.02, 0.56), M.rubber, h, rot=(0, -62, 0), amp=0.02); shackle((1.87, s * 0.44, 0.44), h)
    # second step: the box between, glacis of two plates, a third slab round the ring
    tn = {('top', 0): (E2, 0.46), ('top', 1): (E2, 0.41), ('top', 2): (E, 0.32), ('top', 3): (E, 0.36), ('top', 4): (E, 0.3)}
    F = body([(-1.86, .70, .74, .78, .70, .75, .72), (-1.62, .70, .78, .95, .74, .75, .70), (-0.70, .70, .80, .97, .74, .75, .70), (0.60, .70, .80, .97, .74, .75, .70), (1.18, .70, .76, .86, .74, .75, .70), (1.88, .52, .56, .60, .70, .72, .68)], lambda i, sd: tn.get((sd, i)) or (E2, 0.4), h, rivets=0.12, t=0.020)
    f = F[4, 'top']; weep(f, 8, h, spin=0, L=(0.14, 0.34)); f.text('C 04', 0.19, 0.12, 0.36, 'dark', h, -90); hazard(f, 0.07, 1.30, h, 0.32, 0, pitch=0.17, worn=0.04); band(f, 0.13, 1.34, h, -0.28, 0, worn=0.26); f.text('CORDON AUTHORITY', 0.062, -0.28, 0, 'light', h, -90); lamps = []
    for s in (-1, 1): p = Vector(f.at(0.20, s * 0.56, 0.02)); lamps.append(tuple(p + Vector((0.03, 0, 0.075)))); headlamp(p + Vector((0, 0, 0.075)), 0.050, h, stalk=0.03); g = group(h, p, (0, 20, 0)); rod([(0.07, -0.095, 0), (0.10, -0.09, 0.15), (0.10, 0.09, 0.15), (0.07, 0.095, 0)], 0.008, M.steel, g)
    links(1.46, -0.52, f.at(0, 0, 0.018)[2] + 0.030, 4, 0.125, h, (0, 20.5, 0)); port(0.83, 0.40, 0.945, 0.135, E2, h, rot=180); [periscope(0.99 - abs(a) * 0.001, 0.40 + (1 - i) * 0.10, 0.915, h, a) for i, a in enumerate((28, 0, -28))]
    cable([(1.84, -0.40, 0.52), (1.50, -0.66, 0.75), (1.16, -0.69, 0.885), (0.6, -0.68, 0.995), (-0.4, -0.69, 0.995), (-1.2, -0.67, 0.99)], 0.015, M.steel, h)
    ring_ = [(0.93 * math.cos(D(22.5 + 45 * i)), 0.74 * math.sin(D(22.5 + 45 * i))) for i in range(8)]; tag(dent(prism([(x - 0.10, y) for x, y in ring_], 0.055, (0, 0, 1.00), E2, h, bevel=0.008), 0.005, 2.4, 3), tint=0.45); bolts([(0.97 * 0.87 * math.cos(D(a)) - 0.10, 0.66 * math.sin(D(a)), 1.032) for a in range(0, 360, 15)], M.steel, h, r=0.012, n=6)
    # engine deck aft: three louvre banks, caged stacks, soot
    for y in (-0.42, 0.0, 0.42): grille(-1.22, y, 0.58, 0.34, 0.982, h, n=14, frame=E2)
    eps = [stack((-1.56, s * 0.62, 0.95), 0.046, 0.34, h, lean=(s * -6, -12, 0)) for s in (-1, 1)]; [smear(-1.70, s * 0.60, 0.950, 0.17, 0.24, h, 180) for s in (-1, 1)]; [smear(-1.40, s * 0.58, 0.985, 0.30, 0.26, h, 0) for s in (-1, 1)]
    # toll chest: riveted strongbox on a shelf behind, chained three ways, still full
    many([((0.46, 0.07, 0.05), (-2.00, y, 0.60), (0, 0, 0)) for y in (-0.42, 0.42)], G, h, bevel=0.005); plate((0.44, 1.04, 0.020), (-2.02, 0, 0.632), M.steel, h, rivets=0.12, tint=0.4)
    K = slab(-2.20, -1.90, -0.42, 0.42, 0.645, 0.90, h, lambda sd, i: (C, 0.44) if sd == 'top' else (E2, 0.42), 1, rivets=0.07, t=0.018, core=M.dark); bars([((-2.225, y, 0.66), (-2.225, y, 0.915), 0.045, 0.012) for y in (-0.26, 0.26)] + [((-2.22, y, 0.925), (-1.89, y, 0.925), 0.045, 0.012) for y in (-0.26, 0.26)], G, h); K['top', 0].text('TOLL', 0.13, 0.0, 0.0, 'light', h, -90); lathe([(0.035, 0), (0.035, 0.018), (0.001, 0.020)], M.brass, h, (-2.228, 0, 0.80), 'X', (0, 0, 180), 16)
    chain((-2.24, -0.52, 0.66), (-1.86, 0.10, 0.945), h, 0.0, r=0.014, link=0.075, m=G); chain((-2.24, 0.52, 0.66), (-1.86, -0.10, 0.945), h, 0.0, r=0.014, link=0.075, m=G); box((0.05, 0.03, 0.055), (-2.07, 0.0, 0.955), M.brass, h, bevel=0.006); insp((-2.24, 0.12, 0.84), h, (0, 90, 20), (0.07, 0.045))
    many([((0.02, 0.10, 0.05), (-1.87, s * 0.66, 0.70), (0, 0, 0)) for s in (-1, 1)], tail_red(), h, bevel=0.004)
    # what lives on the sponsons
    B = slab(-1.46, -0.82, 0.86, 1.18, 0.905, 1.04, h, lambda sd, i: (E, 0.30 + i * 0.1) if sd == 'top' else (E2, 0.42), 2, rivets=0.09); B['top', 0].text('LEDGERS', 0.052, 0, 0, 'dark', h); band(B['top', 1], 0.07, 0.30, h, 0.08, 0); many([((0.03, 0.014, 0.05), (x, 1.185, 1.0), (0, 0, 0)) for x in (-1.36, -1.22, -1.04, -0.90)], M.steel, h)
    roll((-0.62, 0.98, 0.985), (-0.04, 1.0, 0.98), 0.078, h, gtarp(M), straps=4); roll((-1.40, -1.06, 0.975), (-0.78, -1.04, 0.975), 0.072, h, M.canvas, straps=3); reel((-0.50, -1.02, 1.02), 0.12, 0.20, h, 'X'); [can((-0.22 + i * 0.10, -1.04, 0.915), h, (G, E2, M.oxide)[i], rot=(0, 0, RNG.uniform(-5, 5))) for i in range(3)]; rod([(-0.30, -0.95, 1.05), (0.06, -0.95, 1.05)], 0.007, M.leather, h); pry_tools(0.62, 1.16, 1.14, 0.94, h)
    meter((0.66, -1.12, 0.915), 0, h); conduit([(0.66, -1.05, 0.99), (0.62, -0.92, 0.935), (0.50, -0.80, 0.93), (0.30, -0.785, 0.93), (-1.50, -0.785, 0.925)], h, 0.011); caged((0.60, 0.84, 0.92), h, 0.030); caged((-1.70, -0.98, 0.83), h, 0.030); caged((-1.70, 0.98, 0.83), h, 0.030)
    # ------------------------------------------------ turret: two slabs, one on the other, and a mantlet as wide as a door
    e, e2, c, gm = T.enamel, T.enamel2, T.cobalt, T.gunmetal; cyl(0.80, 0.06, (0, 0, 0.015), T.dark, t, n=52, bevel=0.006)
    lo = [(0.86, -0.40), (0.86, 0.40), (0.48, 0.80), (-0.62, 0.78), (-0.98, 0.46), (-0.98, -0.46), (-0.62, -0.78), (0.48, -0.80)]; hi = [(0.74, -0.36), (0.74, 0.36), (0.40, 0.68), (-0.58, 0.67), (-0.90, 0.40), (-0.90, -0.40), (-0.58, -0.67), (0.40, -0.68)]
    S, z1 = tower(lo, hi, 0.045, 0.34, lambda i: {2: (c, 0.44), 6: (e, 0.32), 1: (e2, 0.42), 7: (e2, 0.46), 0: (gm, 0.5)}.get(i, (e, 0.36)), t, rivets=0.11, t=0.020, roof=(e, 0.32)); [weep(f, 6, t, L=(0.08, 0.24)) for f in S]
    lo2 = [(0.42, -0.30), (0.42, 0.30), (0.18, 0.50), (-0.56, 0.50), (-0.74, 0.32), (-0.74, -0.32), (-0.56, -0.50), (0.18, -0.50)]; S2, z = tower(lo2, [(x * 0.93, y * 0.93) for x, y in lo2], z1 - 0.005, z1 + 0.085, lambda i: (e2, 0.42), t, rivets=0.11, t=0.018, roof=(e, 0.3)); R = top(0, 0, z); band(R, 0.30, 0.94, t, -0.36, 0, c, worn=0.24); R.text('04', 0.21, -0.36, 0.20, 'light', t, -90); weep(top(-0.1, 0, z, 0.9, 0.9), 8, t, spin=-90); weep(top(-0.1, 0, z, 0.9, 0.9), 8, t, spin=90)
    for L_, zz in ((hi, z1), (lo2, z1 + 0.008), ([(x * 0.93, y * 0.93) for x, y in lo2], z)):
        for i in range(8): a, b = L_[i], L_[(i + 1) % 8]; weld((a[0], a[1], zz - 0.006), (b[0], b[1], zz - 0.006), t, 0.009, T.gunmetal)
    # mantlet: cast block behind a bolted slab, two sleeves
    prism([(0.80, 0.05), (1.05, 0.085), (1.08, 0.19), (1.00, 0.315), (0.76, 0.33)], 0.92, (0, 0, 0), e2, t, axis='Y', bevel=0.012); g = panel(Face((1.062, -0.44, 0.09), (1.062, 0.44, 0.09), (1.03, 0.44, 0.275), (1.03, -0.44, 0.275)), e, t, t=0.028, rivets=0.11, amp=0.006, tint=0.42); hazard(top(0.885, 0, 0.334), 0.13, 0.88, t, 0, 0, pitch=0.17, worn=0.06, s=T); weep(g, 4, t, L=(0.05, 0.14)); mz = []
    for s in (-1, 1):
        barrel([('gunmetal', [(0.115, 0.0), (0.115, 0.05), (0.088, 0.08), (0.084, 0.12)]), ('canvas', [(0.080, 0.10), (0.092, 0.13), (0.076, 0.155), (0.086, 0.185), (0.066, 0.21)]), ('enamel2', [(0.068, 0.20), (0.068, 0.52), (0.056, 0.54)]), ('gunmetal', [(0.054, 0.53), (0.046, 1.02)]), ('dark', [(0.048, 0.96), (0.070, 0.97), (0.070, 1.005), (0.048, 1.01), (0.048, 1.04), (0.070, 1.045), (0.070, 1.08), (0.048, 1.085), (0.048, 1.11), (0.068, 1.115), (0.068, 1.145), (0.036, 1.145), (0.036, 1.06)])], t, (1.08, s * 0.215, 0.185)); cyl(0.037, 0.006, (2.21, s * 0.215, 0.185), T.gap, t, 'X', bevel=0); mz.append((2.225, s * 0.215, 0.185)); [torus(0.069, 0.0065, (x, s * 0.215, 0.185), T.steel, t, 'X', n=20, seg=5) for x in (1.34, 1.46, 1.57)]; cyl(0.024, 0.30, (1.18, s * 0.215, 0.285), gm, t, 'X', n=12)
    lathe([(0.070, 0), (0.070, 0.10)], c, t, (1.45, 0.215, 0.185), 'X', n=22, cap=False); bars([((1.40, -0.20, 0.245), (1.40, 0.20, 0.245), 0.03, 0.012)], gm, t)
    mg = [machine_gun((0.98, s * 0.555, 0.20), 0.46, t, r=0.016, feed=0) for s in (-1, 1)]; many([((0.16, 0.12, 0.16), (0.88, s * 0.555, 0.19), (0, 0, 0)) for s in (-1, 1)], gm, t, bevel=0.008)
    # cheeks and flanks: stand-off slabs, pots, grab rails, tool crates
    for s in (-1, 1):
        f = S[3 if False else (2 if s > 0 else 6)]; q = [f.at(x * f.w * 0.36, y * f.h * 0.42, 0.06) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; g = panel(Face(*q), e if s > 0 else c, t, t=0.026, rivets=0.12, amp=0.009, tint=0.44); weep(g, 5, t); g.text('C 04', 0.12, 0.0, 0.0, 'dark' if s > 0 else 'light', t); many([((0.03, 0.03, 0.07), f.at(x, y, 0.035), f.R) for x in (-0.28, 0.28) for y in (-0.07, 0.07)], gm, t)
        smoke_pots((0.62, s * 0.62, 0.30), 4, t, rot=(0, 0, s * 42), r=0.026, L=0.12, pitch=0.064)
    lathe([(0.20, 0), (0.20, 0.05), (0.18, 0.075), (0.155, 0.075)], e2, t, (-0.08, 0.22, z), n=32); port(-0.08, 0.22, z + 0.070, 0.140, e, t, rot=180, s=T); [periscope(-0.08 + 0.19 * math.cos(D(a)), 0.22 + 0.19 * math.sin(D(a)), z + 0.045, t, a, T) for a in range(-80, 81, 40)]; port(-0.10, -0.24, z, 0.128, e2, t, rot=-160, s=T, open_=True); crew((-0.09, -0.24, z - 0.02), t, -8, 1)
    box((0.15, 0.14, 0.10), (0.24, 0.02, z + 0.05), gm, t, bevel=0.008, taper=(0.85, 0.92)); box((0.008, 0.10, 0.05), (0.31, 0.02, z + 0.054), dglass(), t, bevel=0.002); searchlight((0.58, -0.46, z1 + 0.115), 0.075, t); lathe([(0.055, 0), (0.055, 0.03), (0.075, 0.036), (0.070, 0.056), (0.001, 0.064)], gm, t, (0.56, 0.34, z1), n=20)
    for s in (-1, 1): torus(0.028, 0.0075, (0.30, s * 0.34, z + 0.014), T.steel, t, 'Y', n=12, seg=5); torus(0.028, 0.0075, (-0.82, s * 0.30, z1 + 0.014), T.steel, t, 'Y', n=12, seg=5)
    K = slab(-1.24, -0.97, -0.46, 0.46, 0.09, 0.27, t, lambda sd, i: (e2, 0.42), 1, rivets=0.10, core=T.dark); [rod([(-0.95, -0.50, q), (-1.30, -0.49, q), (-1.30, 0.49, q), (-0.95, 0.50, q)], 0.0075, T.steel, t) for q in (0.13, 0.25, 0.37)]; [rod([(-1.30, y, 0.10), (-1.30, y, 0.37)], 0.0075, T.steel, t) for y in (-0.49, -0.16, 0.16, 0.49)]
    tag(tarp((0.30, 0.46, 0.13), (-1.12, -0.20, 0.275), t, gtarp(T), T, 0, 7), True); box_ammo((0.18, 0.20, 0.13), (-1.12, 0.18, 0.28), t, gm, 4, T); box_ammo((0.16, 0.14, 0.11), (-1.12, 0.38, 0.28), t, e2, -5, T); whip((-0.84, -0.42, z1), 1.0, t, T); whip((-0.84, 0.42, z1), 0.6, t, T, -16); caged((-0.70, 0.40, z1 + 0.01), t, 0.028, T)
    return dict(hull=h, turret=t, mount=(-0.10, 0, 1.03), muzzles=mz, muzzles2=mg, lamps=lamps, exhausts=eps, drum=(0.74, 0.42), size=2.1, slew=27, slip=(-0.12, 0.12), blast=[(1.02, -0.36, 0.90, 0.30), (-1.15, 0.50, 0.95, 0.30)], face=29)

# ================================================================ Auditor: missile truck, six canisters on a raised cradle behind an armoured cab
def auditor():
    h, t = root('hull'), root('turret'); E, E2, C, G = M.enamel, M.enamel2, M.cobalt, M.gunmetal
    # frame, axles, wheels, tanks between them
    bars([((-1.60, y, 0.46), (1.50, y, 0.46), 0.07, 0.12) for y in (-0.26, 0.26)] + [((x, -0.30, 0.46), (x, 0.30, 0.46), 0.06, 0.09) for x in (-1.50, -0.88, -0.1, 0.55, 1.40)], M.dark, h, bevel=0.005)
    for x in (1.08, -0.56, -1.22):
        cyl(0.04, 0.95, (x, 0, 0.30), M.dark, h, 'Y', n=12); cyl(0.095, 0.15, (x, 0, 0.30), M.dark, h, 'Y', n=14)
        for s in (-1, 1): road_wheel(x, s * 0.57, 0.30, 0.305, 0.215, h, hub=T.oxide if (x < -1 and s > 0) else None); many([((0.40, 0.034, 0.009), (x, s * 0.36, 0.36 + i * 0.012), (0, 0, 0)) for i in range(5)], M.dark, h)
    bars([((-1.10, 0, 0.36), (0.9, 0, 0.36), 0.05, 0.05)], M.dark, h)
    for s in (-1, 1): cyl(0.125, 0.52, (0.24, s * 0.50, 0.42), E2 if s > 0 else G, h, 'X', n=24, bevel=0.012); [torus(0.128, 0.007, (x, s * 0.50, 0.42), M.steel, h, 'X', n=22, seg=5) for x in (0.08, 0.40)]; cyl(0.028, 0.02, (0.24, s * 0.50, 0.55), M.steel, h, n=10)
    # cab: wedge of plate with shuttered windows
    tn = {('top', 0): (C, 0.44), ('top', 1): (E2, 0.46), ('top', 2): (E, 0.42), ('su', 0): (E, 0.42), ('pu', 0): (E, 0.46)}
    F = body([(0.70, .50, .68, 1.03, .40, .57, .47), (1.16, .50, .68, 1.05, .40, .575, .47), (1.42, .48, .66, .80, .42, .57, .50), (1.68, .42, .54, .64, .42, .54, .50)], lambda i, sd: tn.get((sd, i)) or ((E2, 0.44) if sd in ('rear', 'bot') else (E, 0.42)), h, rivets=0.10)
    edge_weld(F, [(i, 'su') for i in range(3)] + [(i, 'top') for i in range(3)], h); [weep(F[k_], 4, h) for k_ in ((0, 'su'), (0, 'pu'), (1, 'su'), (1, 'pu'), (0, 'rear'), (1, 'front'), (0, 'front'))]; weep(F[0, 'top'], 4, h, spin=180); weep(F[2, 'top'], 5, h, spin=0)
    f = F[1, 'top']
    for y, op in ((-0.23, False), (0.23, True)):
        many([((0.22, 0.33, 0.006), f.at(0, y, 0.018), f.R)], dglass(), h); many([((0.018, 0.38, 0.02), f.at(q, y, 0.022), f.R) for q in (-0.125, 0.125)] + [((0.25, 0.016, 0.02), f.at(0, y + q, 0.022), f.R) for q in (-0.18, 0.18)], G, h)
        if op: many([((0.22, 0.008, 0.014), f.at(0, y + q, 0.028), f.R) for q in (-0.09, 0, 0.09)], G, h); o = box((0.22, 0.36, 0.014), f.at(-0.19, y, 0.115), E2, h, rot=(0, 4, 0), bevel=0.004); rod([f.at(0.0, y + 0.17, 0.02), f.at(-0.10, y + 0.17, 0.11)], 0.005, M.steel, h)
        else: g = panel(Face(f.at(-0.11, y - 0.165, 0.03), f.at(0.11, y - 0.165, 0.03), f.at(0.11, y + 0.165, 0.03), f.at(-0.11, y + 0.165, 0.03)), E, h, t=0.012, rivets=0.10, tint=0.40); many([((0.016, 0.22, 0.01), g.at(0.015, 0, 0.016), g.R)], M.gap, h); weep(g, 3, h, spin=0, L=(0.05, 0.12))
    for sd, q in (('su', 1), ('pu', -1)): f = F[0, sd]; seam(f.at(-0.15, -0.17, 0.016), f.at(-0.15, 0.17, 0.016), h, 0.009); seam(f.at(0.17, -0.17, 0.016), f.at(0.17, 0.17, 0.016), h, 0.009); many([((0.17, 0.10, 0.006), f.at(0.01, 0.07 * q, 0.016), f.R)], dglass(), h); many([((0.20, 0.016, 0.016), f.at(0.01, (0.07 + e) * q, 0.020), f.R) for e in (-0.056, 0, 0.056)], G, h); rod([f.at(-0.10, -0.06 * q, 0.015), f.at(-0.10, -0.06 * q, 0.04), f.at(-0.03, -0.06 * q, 0.04), f.at(-0.03, -0.06 * q, 0.015)], 0.0065, M.steel, h); f.text('M 12', 0.085, 0.04, -0.11 * q, 'dark', h, 0 if q > 0 else 180)
    f = F[2, 'top']; louvres(f, 0.42, 0.12, 5, h, -0.02, 0.0, spin=90); f.text('M 12', 0.10, 0.06, 0.34, 'dark', h, -90); hazard(F[1, 'front'], 0.98, 0.085, h, 0, 0, pitch=0.13, worn=0.08)
    bars([((1.74, -0.60, 0.44), (1.74, 0.60, 0.44), 0.055, 0.10)] + [((1.45, y, 0.44), (1.74, y, 0.44), 0.05, 0.07) for y in (-0.26, 0.26)], G, h, bevel=0.006); hazard(Face((1.768, -0.58, 0.40), (1.768, 0.58, 0.40), (1.768, 0.58, 0.485), (1.768, -0.58, 0.485)), 1.1, 0.07, h, pitch=0.13, worn=0.10); lamps = []
    for s in (-1, 1): lamps.append(headlamp((1.70, s * 0.46, 0.555), 0.044, h, stalk=0.02)); shackle((1.79, s * 0.24, 0.42), h); rod([(1.36, s * 0.55, 0.86), (1.50, s * 0.68, 0.93), (1.50, s * 0.70, 0.98)], 0.0065, M.steel, h); box((0.018, 0.085, 0.13), (1.49, s * 0.70, 1.00), G, h, bevel=0.005)
    for s in (-1, 1): mudguard(1.08, s * 0.44, s * 0.70, 0.655, 0.30, h, E, (0.5, 0.42, 0.40), drop=0.12, run=0.16, mf=lambda i, s=s: C if (s < 0 and i == 1) else E)
    F0 = F[0, 'top']; F0.text('M 12', 0.17, 0.0, 0.18, 'light', h, -90); port(0.95, -0.20, 1.050, 0.125, E2, h, rot=180); caged((0.80, 0.36, 1.045), h, 0.030); caged((0.80, -0.38, 1.045), h, 0.030); rod([(0.74, -0.44, 1.05), (0.74, -0.44, 1.10), (1.10, -0.44, 1.12), (1.10, -0.44, 1.07)], 0.0065, M.steel, h); whip((0.76, 0.42, 1.04), 0.9, h)
    # blast shield behind the cab, leaning back from the launch
    for y0, y1, m, q in ((-0.58, -0.20, E2, 0.5), (-0.20, 0.20, E, 0.40), (0.20, 0.58, E2, 0.44)): g = panel(Face((0.60, y1, 0.66), (0.60, y0, 0.66), (0.50, y0, 1.12), (0.50, y1, 1.12)), m, h, t=0.022, rivets=0.12, amp=0.012, tint=q); g.stain('soot', 0.0, 0.22, 0.46, 0.50, h, -90); hazard(g, g.w * 0.94, 0.09, h, 0, 0.16, pitch=0.15, worn=0.06)
    bars([((0.62, y, 0.66), (0.53, y, 1.10), 0.04, 0.05) for y in (-0.56, -0.2, 0.2, 0.56)], G, h); bars([((0.50, -0.60, 1.13), (0.50, 0.60, 1.13), 0.035, 0.030)], G, h)
    # flat bed in plates over the rear axles, tie-downs, tail board
    D_ = slab(-1.62, 0.62, -0.62, 0.62, 0.595, 0.655, h, lambda sd, i: ((C, 0.44) if i == 0 else (E2, 0.42) if i in (1, 3) else (E, 0.44)) if sd == 'top' else (E2, 0.46), 5, rivets=0.12, amp=0.006)
    for i in range(5): weep(D_['top', i], 4, h, spin=90, L=(0.1, 0.3)); weep(D_['top', i], 4, h, spin=-90, L=(0.1, 0.3)); [torus(0.022, 0.006, (-1.40 + i * 0.45, s * 0.59, 0.665), M.steel, h, 'Y', n=10, seg=5) for s in (-1, 1)]
    hazard(D_['top', 0], 0.07, 1.20, h, -0.175, 0, pitch=0.15, worn=0.07); D_['top', 0].text('STAND CLEAR', 0.070, 0.05, 0, 'light', h, -90); smear(-1.10, 0, 0.665, 0.50, 0.9, h, 180); bars([((-1.66, -0.60, 0.50), (-1.66, 0.60, 0.50), 0.05, 0.10)], G, h, bevel=0.005); hazard(Face((-1.687, 0.58, 0.455), (-1.687, -0.58, 0.455), (-1.687, -0.58, 0.545), (-1.687, 0.58, 0.545)), 1.12, 0.08, h, pitch=0.13, worn=0.08)
    for s in (-1, 1): plate((0.016, 0.24, 0.26), (-1.60, s * 0.57, 0.38), M.rubber, h, rot=(0, 10, 0), amp=0.02); many([((0.02, 0.10, 0.045), (-1.69, s * 0.48, 0.60), (0, 0, 0))], tail_red(), h, bevel=0.004); box((0.30, 0.06, 0.07), (-0.02, s * 0.66, 0.60), G, h, bevel=0.005); cyl(0.028, 0.30, (-0.02, s * 0.67, 0.50), M.steel, h, n=12); cyl(0.07, 0.016, (-0.02, s * 0.67, 0.35), M.steel, h, n=16)
    # reload crane: folding jib laid over the cab, hook made fast; cable reels on the other side
    cx, cy = 0.36, -0.42; cyl(0.095, 0.05, (cx, cy, 0.68), G, h, n=20); cyl(0.058, 0.46, (cx, cy, 0.92), E2, h, n=18); bolts([(cx + 0.08 * math.cos(D(a)), cy + 0.08 * math.sin(D(a)), 0.708) for a in range(0, 360, 60)], M.steel, h, r=0.010, n=6); box((0.15, 0.12, 0.12), (cx, cy, 1.16), E2, h, bevel=0.008)
    bars([((cx - 0.10, cy, 1.185), (1.02, cy - 0.16, 1.275), 0.072, 0.085)], M.hazard, h, bevel=0.006); bars([((0.92, cy - 0.145, 1.262), (1.52, cy - 0.235, 1.335), 0.048, 0.058)], G, h, bevel=0.005); rod([(cx + 0.04, cy - 0.0, 1.05), (0.72, cy - 0.10, 1.19)], 0.020, M.steel, h); rod([(cx + 0.04, cy, 1.05), (0.54, cy - 0.05, 1.12)], 0.030, G, h); cyl(0.045, 0.05, (1.50, cy - 0.235, 1.315), M.steel, h, 'Y', n=14); rod([(1.54, cy - 0.235, 1.30), (1.60, -0.60, 0.95), (1.70, -0.57, 0.54)], 0.0055, M.steel, h); torus(0.026, 0.009, (1.60, -0.60, 0.94), M.red, h, 'Y', n=12, seg=6, a0=-60, a1=210)
    hose([(cx - 0.05, cy + 0.06, 1.12), (cx - 0.12, cy + 0.10, 0.96), (cx - 0.08, cy + 0.06, 0.78), (cx - 0.02, cy + 0.12, 0.67)], 0.012, M.rubber, h)
    for s_ in (-1, 1): bars([((0.22, 0.30 + 0.13 * (s_ + 1) / 2 * 2 - 0.13 + 0.12, 0.66), (0.30, 0.30 + 0.12 + 0.13 * s_, 0.84), 0.022, 0.03), ((0.38, 0.30 + 0.12 + 0.13 * s_, 0.66), (0.30, 0.30 + 0.12 + 0.13 * s_, 0.84), 0.022, 0.03)], G, h)
    reel((0.30, 0.42, 0.835), 0.155, 0.17, h, 'Y'); reel((0.31, 0.11, 0.765), 0.105, 0.14, h, 'Y', m=C); cable([(0.18, 0.40, 0.78), (0.05, 0.42, 0.69), (-0.05, 0.30, 0.672), (-0.14, 0.26, 0.675)], 0.0135, M.rubber, h); cable([(0.22, 0.12, 0.72), (0.06, 0.16, 0.672), (-0.06, 0.06, 0.672), (-0.17, 0.10, 0.675)], 0.0135, M.rubber, h)
    eps = [stack((0.60, -0.655, 0.62), 0.036, 0.42, h, lean=(6, -4, 0))]; meter((-0.22, -0.60, 0.665), 0, h).scale = (0.9, 0.9, 0.75); box_ammo((0.30, 0.15, 0.11), (-1.36, 0.50, 0.665), h, E2, 2); can((-1.48, -0.50, 0.665), h, G, rot=(0, 0, 3)); roll((-1.50, -0.30, 0.71), (-1.50, 0.26, 0.705), 0.045, h, gtarp(M)); insp((0.12, -0.645, 0.50), h, (90, 0, 0)); step((0.95, 0.575, 0.50), 0.20, h, side=1); step((0.95, -0.575, 0.50), 0.20, h, side=-1)
    # ------------------------------------------------ turret: turntable, yoke, six canisters in a frame, deflector behind
    e, e2, c, gm = T.enamel, T.enamel2, T.cobalt, T.gunmetal; cyl(0.43, 0.05, (0, 0, 0.005), T.dark, t, n=44, bevel=0.006); bolts([(0.41 * math.cos(D(a)), 0.41 * math.sin(D(a)), 0.032) for a in range(0, 360, 15)], T.steel, t, r=0.009, h=0.010, n=6); tag(prism([(0.34, -0.40), (0.34, 0.40), (-0.36, 0.46), (-0.46, 0.30), (-0.46, -0.30), (-0.36, -0.46)], 0.05, (0, 0, 0.055), e2, t, bevel=0.006), tint=0.44); tl, zc = -20, 0.50; X = Matrix.Translation((0, 0, zc)) @ Matrix.Rotation(D(tl), 4, 'Y')
    for s in (-1, 1):
        prism([(-0.30, 0.07), (0.26, 0.07), (0.13, 0.56), (-0.12, 0.58)], 0.026, (0, s * 0.475, 0), e2, t, axis='Y', bevel=0.005); g = panel(Face((0.22 * s, s * 0.492, 0.11), (-0.25 * s, s * 0.492, 0.11), (-0.10 * s, s * 0.492, 0.54), (0.10 * s, s * 0.492, 0.54)) if False else (Face((0.24, 0.49, 0.10), (-0.28, 0.49, 0.10), (-0.11, 0.49, 0.55), (0.12, 0.49, 0.55)) if s > 0 else Face((-0.28, -0.49, 0.10), (0.24, -0.49, 0.10), (0.12, -0.49, 0.55), (-0.11, -0.49, 0.55))), c if s > 0 else e, t, rivets=0.09, tint=0.44); weep(g, 4, t); cyl(0.075, 0.06, (0, s * 0.51, zc), gm, t, 'Y', n=20, bevel=0.006); bolts([(0.052 * math.cos(D(a)), s * 0.542, zc + 0.052 * math.sin(D(a))) for a in range(0, 360, 60)], T.steel, t, r=0.009, axis='Y', n=6); rod([(0.24, s * 0.40, 0.09), (0.34, s * 0.40, 0.42)], 0.018, T.steel, t); rod([(0.24, s * 0.40, 0.09), (0.28, s * 0.40, 0.24)], 0.027, gm, t)
    g = group(t, (0, 0, zc), (0, tl, 0)); mz = []; R_, py, pz = 0.118, 0.272, 0.140
    for row_, z in enumerate((-pz, pz)):
        for i, y in enumerate((-py, 0, py)):
            spent = (row_, i) == (1, 0); m = e if (row_ + i) % 2 else e2; tag(lathe([(R_, -0.58), (R_, 0.55), (R_ * 1.06, 0.555), (R_ * 1.06, 0.60), (R_ * 0.88, 0.60), (R_ * 0.88, 0.40)], m, g, (0, y, z), 'X', n=26), tint=RNG.uniform(0.36, 0.50)); [torus(R_ * 1.02, 0.0065, (x, y, z), T.steel, g, 'X', n=24, seg=5) for x in (-0.30, 0.24)]; tag(lathe([(R_ * 1.012, 0.28), (R_ * 1.012, 0.36)], c, g, (0, y, z), 'X', n=26, cap=False), tint=0.46)
            if spent: cyl(R_ * 0.87, 0.005, (0.42, y, z), T.gap, g, 'X', n=20, bevel=0); smear_ = lathe([(R_ * 1.02, 0.47), (R_ * 1.02, 0.55)], burnt(), g, (0, y, z), 'X', n=26, cap=False)
            else: lathe([(R_ * 0.88, 0.585), (R_ * 0.70, 0.605), (0.001, 0.612)], c if row_ else gm, g, (0, y, z), 'X', n=22); rod([(0.605, y - 0.04, z), (0.632, y - 0.04, z), (0.632, y + 0.04, z), (0.605, y + 0.04, z)], 0.0055, T.steel, g)
            lathe([(R_ * 0.96, -0.58), (R_ * 0.60, -0.62), (R_ * 0.78, -0.69), (R_ * 0.66, -0.69), (R_ * 0.48, -0.62)], burnt(), g, (0, y, z), 'X', n=20); mz.append(tuple(X @ Vector((0.64, y, z))))
    for x in (-0.46, -0.04, 0.42):
        w, q = 0.425, 0.290; bars([((x, -w, zz), (x, w, zz), 0.036, 0.022) for zz in (-q, 0, q)] + [((x, yy, -q), (x, yy, q), 0.022, 0.036) for yy in (-w, -py / 2, py / 2, w)], gm, g, bevel=0.003)
    bars([((-0.50, yy, zz), (0.46, yy, zz), 0.028, 0.028) for yy in (-0.425, 0.425) for zz in (-0.29, 0.29)], gm, g, bevel=0.003); f = Face((-0.42, -0.10, 0.30), (-0.08, -0.10, 0.30), (-0.08, 0.10, 0.30), (-0.42, 0.10, 0.30)); panel(f, e, g, t=0.012, rivets=0.08, tint=0.42); f.text('12', 0.13, 0, 0, 'dark', g, -90); many([((0.05, 0.03, 0.02), (x, y, 0.315), (0, 0, 0)) for x in (-0.46, 0.42) for y in (-0.30, 0.30)], T.steel, g)
    # deflector, operator's hood, sight and cabling
    for y0, y1, x0 in ((-0.46, -0.16, -0.50), (-0.16, 0.16, -0.56), (0.16, 0.46, -0.50)): q = panel(Face((x0, y1, 0.07), (x0, y0, 0.07), (x0 - 0.13, y0, 0.27), (x0 - 0.13, y1, 0.27)), e2, t, t=0.018, rivets=0.11, amp=0.012, tint=0.42); q.stain('soot', 0, 0.11, 0.24, 0.30, t, -90)
    K = slab(-0.16, 0.16, -0.70, -0.53, 0.10, 0.36, t, lambda sd, i: (e, 0.42) if sd == 'top' else (e2, 0.46), 1, rivets=0.08, core=T.dark); box((0.02, 0.10, 0.08), (0.175, -0.615, 0.29), dglass(), t, bevel=0.003); weep(K['-y', 0], 3, t); searchlight((0.06, -0.62, 0.465), 0.050, t); bars([((-0.10, -0.50, 0.12), (0.10, -0.50, 0.12), 0.06, 0.04)], gm, t)
    cable([(-0.14, -0.56, 0.34), (-0.24, -0.48, 0.42), (-0.34, -0.40, 0.52), (-0.42, -0.30, 0.62)], 0.0125, T.rubber, t); cable([(-0.30, 0.40, 0.10), (-0.42, 0.42, 0.24), (-0.46, 0.36, 0.40)], 0.0125, T.rubber, t); box((0.16, 0.09, 0.14), (-0.18, 0.55, 0.20), gm, t, bevel=0.005); cyl(0.034, 0.012, (-0.18, 0.60, 0.22), paper(), t, 'Y', n=14, bevel=0)
    return dict(hull=h, turret=t, mount=(-0.62, 0, 0.672), muzzles=mz, lamps=lamps, exhausts=eps, cast=[((1.10, 0.90, 0.60), (0, 0, 0.52)), ((0.5, 0.96, 0.4), (0, 0, 0.25))], size=1.75, slew=24, slip=(0.0, 0.14), blast=[(1.05, -0.10, 1.02, 0.22)], tblast=[(0.10, 0.16, 0.72, 0.20)], face=2)

# ================================================================ Usher: armoured raft on a skirt, outriggers either side, flak amidships, two pushers aft
def usher():
    h, t = root('hull'), root('turret'); E, E2, C, G = T.enamel, T.enamel2, T.cobalt, M.gunmetal        # rides above the mud: no salt line on the plate
    raft = [(1.30, -0.26), (1.30, 0.26), (0.98, 0.52), (-1.06, 0.55), (-1.24, 0.40), (-1.24, -0.40), (-1.06, -0.55), (0.98, -0.52)]; skirt_bag(raft, 0.30, h, out=0.12)
    S, z = tower(raft, [(x * 0.955, y * 0.93) for x, y in raft], 0.28, 0.40, lambda i: {0: (E2, 0.46), 1: (C, 0.44), 7: (C, 0.44)}.get(i, (E2, 0.44)), h, core=M.dark, rivets=0.11, roof=(M.dark, 0.5)); [weep(f, 6, h, L=(0.04, 0.10)) for f in S]
    # deck plates, lapped, one of them a chequered steel patch
    zd = z + 0.004; tops = []
    for q, m, tn in (([(0.94, -0.47), (1.22, -0.24), (1.22, 0.24), (0.94, 0.47)], C, 0.44), ([(0.36, -0.485), (0.92, -0.475), (0.92, 0.475), (0.36, 0.485)], E, 0.50), ([(-0.52, -0.495), (0.34, -0.485), (0.34, 0.485), (-0.52, 0.495)], E, 0.45), ([(-1.0, -0.505), (-0.54, -0.495), (-0.54, 0.0), (-1.0, 0.0)], E, 0.46), ([(-1.0, 0.0), (-0.54, 0.0), (-0.54, 0.495), (-1.0, 0.505)], E2, 0.48), ([(-1.17, -0.36), (-1.02, -0.50), (-1.02, 0.50), (-1.17, 0.36)], E2, 0.42)): tops.append(panel(Face(*[(x, y, zd) for x, y in q]), m, h, t=0.016, rivets=0.11, amp=0.006, tint=tn))
    for f in tops[:5]: weep(f, 2, h, spin=90, L=(0.06, 0.16)); weep(f, 2, h, spin=-90, L=(0.06, 0.16))
    zd += 0.016; tops[0].text('U 22', 0.135, 0.0, 0.0, 'light', h, -90); hazard(tops[1], 0.06, 0.92, h, 0.24, 0, pitch=0.13, worn=0.05); bars([(a, b, 0.05, 0.05) for a, b in (((1.315, -0.26, 0.33), (1.315, 0.26, 0.33)), ((1.31, 0.26, 0.33), (0.99, 0.53, 0.33)), ((1.31, -0.26, 0.33), (0.99, -0.53, 0.33)))], M.rubber, h, bevel=0.008)
    # outriggers: boxed floats with their own skirts and lift fans, slung on two beams each
    for s in (-1, 1):
        y = s * 0.93; o = [(0.96, y - 0.10), (0.96, y + 0.10), (0.78, y + 0.19), (-0.86, y + 0.19), (-0.98, y + 0.10), (-0.98, y - 0.10), (-0.86, y - 0.19), (0.78, y - 0.19)]; skirt_bag(o, 0.22, h, out=0.075, finger=0.07, seed=s * 5)
        mf = lambda i, s=s: (C, 0.44) if i == (2 if s > 0 else 6) else (E, 0.36); S, zo = tower(o, [(x * 0.97, y + (yy - y) * 0.82) for x, yy in o], 0.20, 0.345, mf, h, core=M.dark, rivets=0.11, roof=(M.dark, 0.5)); [weep(f, 6, h, L=(0.05, 0.12)) for f in S]; zo += 0.003; P = []
        for x0, x1, m, tn in ((0.36, 0.90, E, 0.48), (-0.14, 0.34, E2, 0.52), (-0.92, -0.16, E, 0.50) if s > 0 else (-0.92, -0.16, C, 0.44)): P.append(panel(Face((x0, y - 0.145, zo), (x1, y - 0.145 + (0.06 if x1 > 0.8 else 0), zo), (x1, y + 0.145 - (0.06 if x1 > 0.8 else 0), zo), (x0, y + 0.145, zo)), m, h, t=0.016, rivets=0.10, tint=tn)); weep(P[-1], 4, h, spin=s * 90, L=(0.05, 0.14))
        hazard(P[0], 0.07, 0.24, h, 0.17, 0, pitch=0.12, worn=0.08); P[0].text('22', 0.11, -0.10, 0, 'dark', h, -90); guard_fan((0.10, y, zo + 0.055), 0.118, h, depth=0.09, blades=5)
        for x in (0.56, -0.62): bars([((x, s * 0.50, 0.385), (x, s * 0.80, 0.375), 0.10, 0.07)], G, h, bevel=0.006); bars([((x, s * 0.46, 0.44), (x, s * 0.84, 0.395), 0.030, 0.026)], M.steel, h); [cyl(0.030, 0.12, (x, s * q, 0.40), M.steel, h, 'X', n=12, bevel=0.005) for q in (0.52, 0.80)]; box((0.15, 0.06, 0.09), (x, s * 0.815, 0.375), G, h, bevel=0.006)
        hose([(0.30, s * 0.50, 0.42), (0.30, s * 0.64, 0.33), (0.22, s * 0.74, 0.34), (0.12, s * 0.80, 0.40)], 0.024, M.rubber, h); rod([(0.86, y - 0.10, zo + 0.02), (0.88, y - 0.10, zo + 0.11), (0.88, y + 0.10, zo + 0.11), (0.86, y + 0.10, zo + 0.02)], 0.0075, M.steel, h)
        roll((-0.74, y, zo + 0.065), (-0.34, y + s * 0.01, zo + 0.065), 0.055, h, gtarp(M)) if s > 0 else box_ammo((0.34, 0.17, 0.12), (-0.54, y, zo + 0.018), h, E2, 2); caged((-0.86, y, zo + 0.012), h, 0.028)
    lamps = [headlamp((0.98, s * 0.93, 0.41), 0.040, h, stalk=0.02) for s in (-1, 1)]
    # barbette for the gun ring
    ring_ = [(0.40 * math.cos(D(22.5 + 45 * i)) - 0.12, 0.40 * math.sin(D(22.5 + 45 * i))) for i in range(8)]; tower(ring_, [(-0.12 + (x + 0.12) * 0.92, y * 0.92) for x, y in ring_], zd - 0.01, zd + 0.085, lambda i: (E2, 0.50) if i % 2 else (E, 0.46), h, core=M.dark, rivets=0.10, roof=(E, 0.46))
    # helm: low armoured box to starboard with slits; lockers, bitts, coiled line, rails and wire
    B = slab(0.40, 0.72, -0.40, -0.10, zd, zd + 0.20, h, lambda sd, i: (E, 0.48) if sd == 'top' else (E2, 0.50), 1, rivets=0.085); many([((0.006, 0.20, 0.035), (0.738, -0.25, zd + 0.135), (0, 0, 0))], dglass(), h); many([((0.016, 0.24, 0.012), (0.742, -0.25, zd + q), (0, 0, 0)) for q in (0.11, 0.16)], G, h); port(0.54, -0.25, zd + 0.212, 0.105, E2, h, rot=180, open_=True); crew((0.55, -0.25, zd + 0.14), h, 0, 2); weep(B['-y', 0], 4, h)
    box_ammo((0.30, 0.17, 0.12), (0.62, 0.30, zd), h, G, 3); rope_coil((0.80, 0.30, zd), 0.075, h); bitts((1.08, 0, zd), h, rot=90, r=0.026, h=0.085, gap=0.12); meter((0.36, 0.42, zd), 180, h).scale = (0.85, 0.85, 0.75); conduit([(0.36, 0.36, zd + 0.06), (0.36, 0.20, zd + 0.012), (0.24, 0.10, zd + 0.012)], h, 0.009); insp((0.40, -0.43, zd + 0.12), h, (90, 0, 0))
    for s in (-1, 1):
        ps = [(0.96, s * 0.475), (0.62, s * 0.485), (0.28, s * 0.49)] if s > 0 else [(0.96, s * 0.475), (0.74, s * 0.48)]; [rod([(x, y, zd), (x + RNG.uniform(-0.012, 0.012), y, zd + 0.19)], 0.008, M.steel, h) for x, y in ps]
        for q in (0.10, 0.18): cable([(x, y, zd + q - (0.01 if i % 2 else 0)) for i, (x, y) in enumerate(ps)], 0.0045, M.steel, h, 4)
    # machinery aft: engine box between two caged pushers, rudders, stack
    B = slab(-0.98, -0.60, -0.15, 0.15, zd, zd + 0.16, h, lambda sd, i: (E2, 0.44), 1, rivets=0.09); louvres(B['top', 0], 0.28, 0.22, 7, h, spin=90); eps = [exhaust([(-0.72, s * 0.15, zd + 0.11), (-0.80, s * 0.20, zd + 0.15), (-0.92, s * 0.16, zd + 0.20), (-1.06, s * 0.15, zd + 0.21)], 0.022, h) for s in (-1, 1)]; smear(-0.96, 0, zd + 0.004, 0.22, 0.30, h, 180)
    for s in (-1, 1): pusher((-0.94, s * 0.335, zd + 0.275), 0.225, h, m=C if s < 0 else E)
    pump((-0.62, 0.36, zd), 0.055, h, spin=70); can((-0.60, -0.38, zd), h, E2); whip((-0.56, -0.12, zd), 0.75, h); many([((0.02, 0.07, 0.04), (-1.205, s * 0.30, 0.36), (0, 0, 0)) for s in (-1, 1)], tail_red(), h, bevel=0.004)
    # ------------------------------------------------ turret: open-backed shield round a twin flak gun
    e, e2, c, gm = T.enamel, T.enamel2, T.cobalt, T.gunmetal; cyl(0.33, 0.045, (0, 0, 0.01), T.dark, t, n=40, bevel=0.006); bolts([(0.315 * math.cos(D(a)), 0.315 * math.sin(D(a)), 0.034) for a in range(0, 360, 18)], T.steel, t, r=0.008, h=0.010, n=6); cyl(0.285, 0.016, (0, 0, 0.038), T.steel, t, n=36, bevel=0.004)
    P = [(-0.20, 0.335), (0.06, 0.345), (0.27, 0.20), (0.27, -0.20), (0.06, -0.345), (-0.20, -0.335)]; H = [(-0.20, 0.30), (0.03, 0.305), (0.19, 0.18), (0.19, -0.18), (0.03, -0.305), (-0.20, -0.30)]
    for i in range(5):
        a, b, a2, b2 = P[i], P[i + 1], H[i], H[i + 1]; f = Face((*b, 0.03), (*a, 0.03), (*a2, 0.27), (*b2, 0.27)); m = {0: (c, 0.48), 4: (e, 0.52), 2: (e, 0.50)}.get(i, (e, 0.48))
        if i == 2:       # split round the guns
            for (y0, y1, z0, z1) in ((-0.20, 0.20, 0.03, 0.10), (-0.20, -0.165, 0.10, 0.27), (0.165, 0.20, 0.10, 0.27), (-0.055, 0.055, 0.10, 0.27)): k0, k1 = (z0 - 0.03) / 0.24, (z1 - 0.03) / 0.24; X_ = lambda k_: 0.27 - 0.08 * k_; panel(Face((X_(k0), y0, z0), (X_(k0), y1, z0), (X_(k1), y1, z1), (X_(k1), y0, z1)), m[0], t, t=0.016, rivets=0, tint=m[1])
            continue
        panel(f if f.n.dot(Vector((f.o.x + 0.05, f.o.y, 0))) > 0 else Face((*a, 0.03), (*b, 0.03), (*b2, 0.27), (*a2, 0.27)), m[0], t, t=0.016, rivets=0.085, amp=0.007, tint=m[1]); weep(f, 3, t, L=(0.05, 0.12), W=0.035)
    bars([((*H[i], 0.275), (*H[i + 1], 0.275), 0.020, 0.016) for i in range(5)], gm, t); mz = []
    for s in (-1, 1):
        y = s * 0.11; g = group(t, (0.02, y, 0.185), (0, -5, 0)); box((0.30, 0.070, 0.085), (0.0, 0, 0), gm, g, bevel=0.006); box((0.10, 0.055, 0.03), (-0.04, 0, 0.055), T.steel, g, bevel=0.004); lathe([(0.034, 0.14), (0.038, 0.16), (0.038, 0.34), (0.026, 0.36), (0.021, 0.38), (0.019, 0.78), (0.020, 0.78), (0.040, 0.87), (0.034, 0.87), (0.017, 0.80)], gm, g, axis='X', n=18); [torus(0.039, 0.0045, (x, 0, 0), T.steel, g, 'X', n=16, seg=5) for x in (0.18, 0.22, 0.26, 0.30)]; tag(lathe([(0.0215, 0.56), (0.0215, 0.60)], c, g, axis='X', n=14, cap=False), tint=0.5)
        cyl(0.075, 0.058, (-0.02, s * 0.075, 0.035), e2, g, 'Y', n=22, bevel=0.006); cyl(0.05, 0.064, (-0.02, s * 0.076, 0.035), gm, g, 'Y', n=18, bevel=0.004); mz.append(tuple(Matrix.Translation((0.02, y, 0.185)) @ Matrix.Rotation(D(-5), 4, 'Y') @ Vector((0.88, 0, 0))))
    prism([(-0.10, 0.04), (0.10, 0.04), (0.05, 0.16), (-0.05, 0.16)], 0.10, (0.0, 0, 0), gm, t, axis='Y', bevel=0.005); rod([(0.08, 0, 0.24), (0.08, 0, 0.33)], 0.006, T.steel, t); torus(0.032, 0.004, (0.08, 0, 0.36), T.steel, t, 'X', n=18, seg=5); torus(0.015, 0.003, (0.08, 0, 0.36), T.steel, t, 'X', n=12, seg=5)
    box((0.10, 0.14, 0.02), (-0.20, 0, 0.10), T.leather, t, bevel=0.005); bars([((-0.20, 0, 0.04), (-0.20, 0, 0.10), 0.03, 0.03)], gm, t); human((-0.19, 0, 0.115), t, 'navy', ('helmet', 'grey'), 0, 'oars', 0, s=T, legs='navy'); box_ammo((0.13, 0.10, 0.10), (-0.22, 0.22, 0.045), t, gm, 8, T); box_ammo((0.13, 0.10, 0.10), (-0.22, -0.22, 0.045), t, e2, -6, T); searchlight((0.10, -0.37, 0.235), 0.045, t)
    return dict(hull=h, turret=t, mount=(-0.12, 0, 0.535), muzzles=mz, lamps=lamps, exhausts=eps, drum=(0.31, 0.25), size=1.6, slew=64, slip=(0.04, 0.08), blast=[(0.62, 0.05, 0.42, 0.24)], face=3)
