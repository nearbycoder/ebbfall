"""First-pass shapes of the ten standard Cordon Authority machines, RETIRED from the game: the sprites come from authority_ground.py and authority_static.py through authority.py.
Only story_models.py still inks these simple hulls for the story art, so they stay. Each builder fills a hull Part (and a turret Part) and returns its sheet spec."""
import math, random
from authority_kit import *

# ================================================================ bailiff: wedge car, small gun
def bailiff(h, t):
    for x in (0.70, -0.70):
        for s in (1, -1): tyre(h, 0.31, 0.25, (x, s * 0.56, 0.31)); cyl(h, 0.05, 0.3, (x, s * 0.35, 0.31), 'gun', 'Y')
    box(h, (1.9, 0.62, 0.22), (-0.02, 0, 0.30), 'under', bevel=0.05)
    clad(h, hull([(-1.16, .34, .46, .60, .30, .38, .30), (-0.95, .28, .50, .72, .36, .43, .34), (-0.10, .26, .52, .80, .38, .45, .33), (0.28, .26, .50, .76, .38, .45, .32), (1.20, .26, .32, .37, .30, .36, .30)], 0.06),
         plates=[('cobalt', [(0.46, -0.20), (1.02, -0.17), (1.02, 0.17), (0.46, 0.20)]), ('cobalt', rect(-1.02, -0.62, -0.5, 0.5))], seams=[(0.36, -1, 0.36, 1), (-0.22, -1, -0.22, 1), (1.09, -1, 1.09, 1)])
    prism(h, [(0.20, -0.30), (0.335, -0.29), (0.335, 0.29), (0.20, 0.30)], 0.05, (0, 0, 0.775), 'glass', (0, 2, 0), 0.012)                 # windscreen slit
    for s in (1, -1):
        # wheel arches, the car's shoulders
        clad(h, slab(rounded([(0.28, s * 0.42), (1.06, s * 0.42), (1.0, s * 0.72), (0.34, s * 0.72)][::s], 0.10), 0.585, 0.68, 0.035, 3), plates=[('cobalt', rect(0.52, 0.84, *sorted((s * 0.56, s * 0.8))))], seams=[(0.46, -1, 0.46, 1)], inset=0.02)
        clad(h, slab(rounded([(-1.04, s * 0.40), (-0.34, s * 0.40), (-0.38, s * 0.72), (-1.0, s * 0.72)][::s], 0.10), 0.585, 0.68, 0.035, 3), seams=[(-0.86, -1, -0.86, 1)], inset=0.02)
        box(h, (0.62, 0.06, 0.16), (0, s * 0.45, 0.42), 'shade', bevel=0.02); box(h, (0.26, 0.10, 0.11), (-0.02, s * 0.49, 0.36), 'under', bevel=0.02)
        headlamp(h, 0.045, (1.13, s * 0.27, 0.37)); box(h, (0.16, 0.012, 0.07), (0.05, s * 0.405, 0.66), 'glass', (s * 20, 0, 0), 0.005)
        bolts(h, [(0.98, s * 0.60, 0.68), (0.36, s * 0.60, 0.68), (-0.42, s * 0.60, 0.68), (-0.98, s * 0.50, 0.68)], 0.018, 0.012)
    lampstrip(h, (0.035, 0.36, 0.03), (1.145, 0, 0.365), (0, 10, 0)); cyl(h, 0.035, 0.28, (-1.16, -0.24, 0.52), 'gun', 'X'); cyl(h, 0.035, 0.28, (-1.16, -0.15, 0.52), 'gun', 'X')
    grille(h, (0.22, 0.34, 0.02), (-0.44, 0, 0.80), 4); serial(h, (-0.80, 0.14, 0.775), 0.30, 0.07, 0, 4, 'ceramic'); box(h, (0.10, 0.5, 0.12), (-1.17, 0.02, 0.42), 'under', bevel=0.03); aerial(h, (-0.98, 0.30, 0.68), 0.55)
    # turret: open-backed pintle box with one gun
    cyl(t, 0.30, 0.07, (0, 0, 0.03), 'gasket'); clad(t, hull([(-0.30, .05, .14, .24, .18, .22, .16), (-0.05, .05, .15, .30, .25, .28, .18), (0.30, .05, .13, .20, .14, .18, .12)], 0.035, 3), plates=[('cobalt', rect(-0.20, 0.10, -0.12, 0.12))], seams=[(0.17, -1, 0.17, 1)], inset=0.025, gap=0.028)
    box(t, (0.14, 0.11, 0.12), (0.30, 0, 0.16), 'gun', bevel=0.02); mz = barrel(t, 0.62, 0.026, (0.34, 0, 0.17), 0.36, ring='gun'); cyl(t, 0.09, 0.12, (0.10, -0.30, 0.17), 'shade', 'Y', bevel=0.015); tube(t, [(0.12, -0.26, 0.24), (0.22, -0.16, 0.26), (0.28, -0.06, 0.20)], 0.022, 'gun'); lampstrip(t, (0.03, 0.10, 0.03), (0.05, 0.20, 0.27)); cyl(t, 0.03, 0.06, (-0.16, 0.18, 0.28), 'glass')
    return dict(cell=3.0, lift=0.2, turret_cell=2.4, turret_lift=0.1, mount=(-0.16, 0, 0.80), muzzles=[mz], lamps=[[1.16, 0.27, 0.37], [1.16, -0.27, 0.37]])

# ================================================================ assessor: low tank, one long barrel
def assessor(h, t):
    for s in (1, -1):
        track(h, -1.42, 1.42, s * 0.78, 0.42, 0.56, wheels=6, side=s)
        o = s * 0.54, s * 1.02; y0, y1 = min(o), max(o)
        clad(h, slab(rounded([(-1.36, y0), (0.98, y0), (1.10, (y0 + y1) / 2), (0.98, y1), (-1.36, y1)], 0.08), 0.575, 0.68, 0.035, 3), plates=[('cobalt', rect(-0.56, 0.42, y0 + 0.13, y1 - 0.11))], seams=[(0.56, -2, 0.56, 2), (-0.70, -2, -0.70, 2)], inset=0.022)
        for i in range(4): x = -1.04 + i * 0.6; box(h, (0.54, 0.035, 0.24), (x, s * 1.015, 0.47), 'ceramic' if i != 1 else 'cobalt', (s * -4, 0, 0), 0.02); bolts(h, [(x - 0.2, s * 1.0, 0.685), (x + 0.2, s * 1.0, 0.685)], 0.016, 0.012)
        serial(h, (0.77, s * 0.78, 0.684), 0.26, 0.13, 0, 11 + s, 'navy'); headlamp(h, 0.055, (1.30, s * 0.42, 0.56)); tube(h, [(1.20, s * 0.50, 0.56), (1.40, s * 0.47, 0.60), (1.40, s * 0.36, 0.60), (1.22, s * 0.33, 0.58)], 0.014, 'steel')
        box(h, (0.10, 0.07, 0.07), (1.40, s * 0.26, 0.33), 'gun', bevel=0.015); cyl(h, 0.06, 0.34, (-1.40, s * 0.30, 0.60), 'gun', 'X'); cyl(h, 0.042, 0.02, (-1.575, s * 0.30, 0.60), 'gasket', 'X')
        box(h, (0.50, 0.17, 0.12), (-1.02, s * 0.80, 0.73), 'shade', bevel=0.025); box(h, (0.04, 0.19, 0.13), (-1.10, s * 0.80, 0.735), 'gasket', bevel=0); box(h, (0.04, 0.19, 0.13), (-0.94, s * 0.80, 0.735), 'gasket', bevel=0)
    clad(h, hull([(-1.40, .22, .46, .58, .46, .53, .47), (-1.22, .18, .48, .71, .48, .53, .49), (0.62, .18, .50, .74, .48, .53, .49), (1.34, .24, .42, .50, .44, .50, .46), (1.46, .30, .38, .44, .42, .46, .42)], 0.045),
         plates=[('cobalt', [(0.76, -0.27), (1.28, -0.22), (1.28, 0.22), (0.76, 0.27)])], seams=[(0.66, -1, 0.66, 1), (-0.62, -1, -0.62, 1), (1.36, -1, 1.36, 1)])
    for y in (-0.22, 0.22): grille(h, (0.44, 0.30, 0.03), (-0.93, y, 0.735), 6)
    lampstrip(h, (0.035, 0.46, 0.03), (1.425, 0, 0.47), (0, 20, 0))
    cable(h, (-0.62, 0.50, 0.76), (-1.22, 0.47, 0.74), -0.01, 0.018, 'gun'); cyl(h, 0.74, 0.05, (-0.02, 0, 0.75), 'gasket', bevel=0.01)
    # turret: wide flat wedge, gun longer than the turret
    clad(t, hull([(-0.86, .06, .20, .30, .40, .50, .38), (-0.60, .02, .20, .40, .54, .66, .44), (0.06, .02, .18, .44, .58, .72, .42), (0.52, .02, .16, .34, .42, .52, .30), (0.74, .05, .15, .25, .24, .30, .20)], 0.05),
         plates=[('cobalt', [(-0.52, -0.26), (0.04, -0.30), (0.40, -0.20), (0.40, 0.20), (0.04, 0.30), (-0.52, 0.26)])], seams=[(0.03, 0.30, 0.10, 1), (0.03, -0.30, 0.10, -1), (-0.62, -1, -0.62, 1), (0.46, -1, 0.46, 1)])
    prism(t, rounded([(0.60, -0.21), (0.86, -0.15), (0.86, 0.15), (0.60, 0.21)], 0.05), 0.24, (0, 0, 0.17), 'shade', bevel=0.04); mz = barrel(t, 1.62, 0.052, (0.80, 0, 0.18), 0.44)
    hatch(t, 0.135, (-0.22, 0.10, 0.43)); box(t, (0.16, 0.13, 0.10), (0.20, -0.36, 0.40), 'shade', (0, 0, -8), 0.02); lampstrip(t, (0.025, 0.09, 0.03), (0.27, -0.365, 0.42), (0, 0, -8)); serial(t, (0.17, 0, 0.433), 0.30, 0.10, 90, 7, 'ceramic')
    for s in (1, -1):
        for i in range(3): cyl(t, 0.036, 0.13, (0.36 - i * 0.085, s * (0.60 + i * 0.03), 0.24), 'gun', 'X', (0, -24, s * 38), 0.006, 12)
        tube(t, [(-0.84, s * 0.34, 0.22), (-1.06, s * 0.32, 0.22), (-1.06, 0, 0.22)], 0.016, 'steel'); tube(t, [(-0.84, s * 0.36, 0.10), (-1.06, s * 0.32, 0.10), (-1.06, 0, 0.10)], 0.016, 'steel'); tube(t, [(-1.06, s * 0.2, 0.10), (-1.06, s * 0.2, 0.22)], 0.012, 'steel')
    box(t, (0.15, 0.24, 0.14), (-0.95, 0.15, 0.17), 'navy', bevel=0.03); box(t, (0.15, 0.22, 0.12), (-0.95, -0.14, 0.16), 'shade', bevel=0.03); aerial(t, (-0.70, -0.36, 0.34), 0.75)
    return dict(cell=3.7, lift=0.2, turret_cell=5.0, turret_lift=0.1, mount=(-0.08, 0, 0.76), muzzles=[mz], lamps=[[1.34, 0.42, 0.56], [1.34, -0.42, 0.56]])

# ================================================================ collector: broad heavy, twin barrels, shoulder sponsons
def collector(h, t):
    for s in (1, -1):
        track(h, -1.86, 1.78, s * 1.14, 0.62, 0.78, wheels=7, side=s, pitch=0.16); o = s * 0.80, s * 1.50; y0, y1 = min(o), max(o); ym = (y0 + y1) / 2
        clad(h, slab(rounded([(-1.80, y0), (1.42, y0), (1.56, ym), (1.42, y1), (-1.80, y1)], 0.10), 0.79, 0.93, 0.045, 3), plates=[('cobalt', rect(-1.06, -0.12, y0 + 0.12, y1 - 0.12))], seams=[(0.02, -2, 0.02, 2), (-1.20, -2, -1.20, 2), (1.22, -2, 1.22, 2)], inset=0.025)
        for i in range(5): x = -1.48 + i * 0.66; box(h, (0.60, 0.05, 0.36), (x, s * 1.49, 0.64), 'cobalt' if i in (1, 3) else 'ceramic', (s * -4, 0, 0), 0.025); bolts(h, [(x - 0.22, s * 1.46, 0.932), (x + 0.22, s * 1.46, 0.932)], 0.02, 0.014)
        # shoulder sponson: a drum pod with its own gun
        clad(h, slab(rounded([(0.18, s * 1.02), (0.96, s * 0.98), (1.24, s * 1.16), (1.24, s * 1.50), (0.96, s * 1.70), (0.34, s * 1.70), (0.18, s * 1.56)][::s], 0.14), 0.62, 1.16, 0.10, 5, 0.94), plates=[('cobalt', [(0.40, s * 1.16), (0.88, s * 1.14), (1.02, s * 1.26), (1.02, s * 1.44), (0.88, s * 1.54), (0.40, s * 1.54)][::s], 0.95, 3)], seams=[(0.30, -2, 0.30, 2)], inset=0.03)
        box(h, (0.16, 0.20, 0.20), (1.24, s * 1.33, 0.88), 'gun', bevel=0.04); cyl(h, 0.034, 0.46, (1.50, s * 1.33, 0.88), 'gun', 'X'); cyl(h, 0.052, 0.10, (1.69, s * 1.33, 0.88), 'gun', 'X'); serial(h, (0.64, s * 1.34, 1.164), 0.30, 0.10, 0, 21 + s, 'ceramic'); bolts(h, [(0.36, s * 1.10, 1.14), (0.36, s * 1.60, 1.14)], 0.022, 0.014)
        headlamp(h, 0.07, (1.86, s * 0.58, 0.74)); box(h, (0.12, 0.09, 0.10), (1.90, s * 0.40, 0.36), 'gun', bevel=0.02); torus(h, 0.075, 0.022, (1.99, s * 0.40, 0.36), 'steel', 'X')
        cyl(h, 0.10, 0.50, (-1.78, s * 0.46, 0.96), 'gun', 'X', (0, -8, 0), 0.02); cyl(h, 0.075, 0.02, (-2.03, s * 0.46, 1.0), 'gasket', 'X', (0, -8, 0)); cyl(h, 0.13, 0.20, (-1.70, s * 0.46, 0.96), 'shade', 'X', (0, -8, 0), 0.02)
        box(h, (0.36, 0.22, 0.16), (-1.50, s * 1.14, 0.99), 'shade', bevel=0.03); box(h, (0.04, 0.24, 0.17), (-1.50, s * 1.14, 0.995), 'gasket', bevel=0); box(h, (0.10, 0.10, 0.10), (-1.24, s * 1.22, 0.97), 'navy', bevel=0.02)
    clad(h, hull([(-1.80, .24, .60, .80, .68, .78, .72), (-1.60, .20, .60, .96, .70, .78, .72), (0.80, .20, .62, 1.00, .70, .78, .72), (1.52, .26, .56, .80, .68, .78, .70), (1.86, .34, .52, .62, .62, .70, .62)], 0.06),
         plates=[('cobalt', [(0.98, -0.44), (1.66, -0.40), (1.66, 0.40), (0.98, 0.44)]), ('cobalt', rect(-0.86, -0.62, -2, 2))], seams=[(0.88, -2, 0.88, 2), (1.74, -2, 1.74, 2)])
    prism(h, [(1.60, 0.30), (1.82, 0.24), (2.02, 0.40), (1.98, 0.60), (1.80, 0.62)], 1.30, (0, 0, 0), 'ceramic', bevel=0.04, axis='Y'); lampstrip(h, (0.045, 0.60, 0.03), (2.0, 0, 0.53), (0, 72, 0)); box(h, (0.30, 0.04, 0.03), (1.86, 0.42, 0.63), 'gasket', bevel=0); box(h, (0.30, 0.04, 0.03), (1.86, -0.42, 0.63), 'gasket', bevel=0)
    for y in (-0.36, 0, 0.36): grille(h, (0.62, 0.30, 0.04), (-1.26, y, 0.965), 7)
    cyl(h, 1.00, 0.06, (-0.10, 0, 1.0), 'gasket', bevel=0.01)
    # turret: slab-sided octagon with two guns in separate slots
    clad(t, hull([(-1.12, .10, .28, .42, .48, .60, .46), (-0.84, .03, .28, .58, .70, .84, .58), (0.30, .03, .26, .62, .74, .92, .58), (0.78, .03, .24, .50, .62, .74, .50), (0.98, .08, .22, .36, .48, .56, .44)], 0.06),
         plates=[('cobalt', [(-0.74, -0.46), (0.24, -0.46), (0.62, -0.34), (0.62, 0.34), (0.24, 0.46), (-0.74, 0.46)])], seams=[(0.36, 0.46, 0.44, 2), (0.36, -0.46, 0.44, -2), (-0.86, -2, -0.86, 2), (-0.30, 0.46, -0.30, 2), (-0.30, -0.46, -0.30, -2), (0.80, -2, 0.80, 2)])
    mz = []
    for s in (1, -1):
        box(t, (0.34, 0.30, 0.30), (0.96, s * 0.25, 0.25), 'shade', bevel=0.06); mz.append(barrel(t, 1.42, 0.066, (1.10, s * 0.25, 0.26), 0.42)); hatch(t, 0.16, (-0.36, s * 0.24, 0.61), 'ceramic', 180 if s > 0 else 90)
        for i in range(4): cyl(t, 0.042, 0.15, (0.50 - i * 0.10, s * (0.82 + i * 0.035), 0.36), 'gun', 'X', (0, -24, s * 40), 0.008, 12)
        box(t, (0.36, 0.10, 0.22), (-0.62, s * 0.84, 0.28), 'shade', (0, 0, s * 8), 0.03); serial(t, (0.32, s * 0.14, 0.608), 0.2, 0.10, 90, 30 + s, 'ceramic')
    box(t, (0.22, 0.20, 0.14), (0.22, -0.64, 0.56), 'shade', (0, 0, -6), 0.03); lampstrip(t, (0.03, 0.14, 0.03), (0.32, -0.65, 0.58), (0, 0, -6)); box(t, (0.26, 0.78, 0.24), (-1.22, 0, 0.26), 'under', bevel=0.04)
    for y in (-0.26, 0, 0.26): box(t, (0.24, 0.22, 0.20), (-1.26, y, 0.32), 'navy' if y == 0 else 'shade', bevel=0.03)
    aerial(t, (-0.94, 0.42, 0.48), 0.85); aerial(t, (-0.94, -0.42, 0.48), 0.6, (-0.1, -0.05)); cyl(t, 0.05, 0.10, (0.02, 0.62, 0.60), 'glass')
    return dict(cell=4.8, lift=0.3, cast=1.05, turret_cell=5.4, turret_lift=0.15, mount=(-0.10, 0, 1.02), muzzles=mz, muzzles2=[[1.75, 1.33, 0.88], [1.75, -1.33, 0.88]], lamps=[[1.92, 0.58, 0.74], [1.92, -0.58, 0.74]])

# ================================================================ auditor: six-wheel truck, raised six-tube launcher
def auditor(h, t):
    for x in (1.02, -0.44, -1.10):
        for s in (1, -1): tyre(h, 0.30, 0.24, (x, s * 0.60, 0.30), lugs=13)
        cyl(h, 0.05, 1.0, (x, 0, 0.30), 'gun', 'Y')
    for s in (1, -1): box(h, (2.9, 0.12, 0.14), (-0.10, s * 0.28, 0.42), 'under', bevel=0.02)
    box(h, (0.9, 0.5, 0.16), (-0.5, 0, 0.36), 'gun', bevel=0.04)
    # cab
    clad(h, hull([(0.52, .32, .70, 1.10, .50, .58, .45), (1.10, .30, .70, 1.08, .50, .58, .44), (1.42, .32, .64, .74, .48, .56, .48), (1.58, .34, .50, .60, .44, .52, .46)], 0.05),
         plates=[('cobalt', rect(0.66, 1.06, -0.30, 0.30), 0.9, 3)], seams=[(0.58, -2, 0.58, 2), (1.47, -2, 1.47, 2)])
    prism(h, rounded([(-0.19, -0.37), (0.19, -0.42), (0.19, 0.42), (-0.19, 0.37)], 0.05), 0.04, (1.262, 0, 0.925), 'glass', (0, 46.7, 0), 0.01); box(h, (0.36, 0.035, 0.06), (1.262, 0, 0.93), 'ceramic', (0, 46.7, 0), 0.01)
    for s in (1, -1):
        box(h, (0.28, 0.03, 0.17), (0.88, s * 0.525, 0.88), 'glass', (s * 17, 0, 0), 0.01); headlamp(h, 0.06, (1.60, s * 0.36, 0.47)); box(h, (0.10, 0.14, 0.16), (1.20, s * 0.66, 0.92), 'shade', (0, 0, 0), 0.03); tube(h, [(1.18, s * 0.50, 0.86), (1.20, s * 0.62, 0.90)], 0.016, 'gun')
        clad(h, slab(rounded([(0.66, s * 0.46), (1.40, s * 0.46), (1.34, s * 0.75), (0.72, s * 0.75)][::s], 0.09), 0.60, 0.68, 0.03, 3), seams=[(1.16, -2, 1.16, 2)], inset=0.018)
        clad(h, slab(rounded([(-1.48, s * 0.46), (-0.08, s * 0.46), (-0.12, s * 0.75), (-1.42, s * 0.75)][::s], 0.09), 0.62, 0.70, 0.03, 3), plates=[('cobalt', rect(-1.02, -0.52, *sorted((s * 0.57, s * 0.9))))], seams=[(-0.40, -2, -0.40, 2), (-1.14, -2, -1.14, 2)], inset=0.018)
        box(h, (0.40, 0.22, 0.30), (0.24, s * 0.58, 0.50), 'ceramic' if s > 0 else 'shade', bevel=0.04); box(h, (0.24, 0.015, 0.16), (0.24, s * 0.695, 0.50), 'cobalt', bevel=0.005); bolts(h, [(0.10, s * 0.52, 0.65), (0.38, s * 0.52, 0.65), (0.10, s * 0.64, 0.65), (0.38, s * 0.64, 0.65)], 0.016, 0.01)
        # folded stabiliser leg with pad
        box(h, (0.10, 0.10, 0.42), (-1.56, s * 0.46, 0.46), 'steel', bevel=0.015); cyl(h, 0.11, 0.05, (-1.56, s * 0.46, 0.22), 'gun', bevel=0.012, verts=16)
    box(h, (0.22, 0.86, 0.60), (0.38, 0, 0.74), 'shade', bevel=0.05); grille(h, (0.12, 0.66, 0.02), (0.38, 0, 1.045), 8, 'y'); cyl(h, 0.045, 0.62, (0.36, 0.40, 1.04), 'gun'); cyl(h, 0.06, 0.18, (0.36, 0.40, 1.26), 'steel')
    clad(h, slab(rounded(rect(-1.50, 0.24, -0.42, 0.42), 0.06), 0.50, 0.66, 0.03, 3), seams=[(-0.06, -2, -0.06, 2)], inset=0.02); cyl(h, 0.40, 0.08, (-0.60, 0, 0.70), 'gasket', bevel=0.01); lampstrip(h, (0.04, 0.44, 0.03), (1.575, 0, 0.52), (0, 62, 0)); lampstrip(h, (0.12, 0.035, 0.03), (-1.50, 0.2, 0.66)); cable(h, (0.28, -0.30, 0.90), (-0.30, -0.20, 0.72), 0.06); aerial(h, (0.60, -0.36, 1.06), 0.6)
    # launcher: pitched-up 3 x 2 tube box on a yoke
    cyl(t, 0.34, 0.12, (0, 0, 0.06), 'shade', bevel=0.02); R = Matrix.Rotation(math.radians(-20), 4, 'Y'); piv = Vector((-0.30, 0, 0.32)); X = Matrix.Translation(piv) @ R
    for s in (1, -1): prism(t, [(-0.40, 0.06), (0.24, 0.06), (0.16, 0.60), (-0.02, 0.62)], 0.08, (0, s * 0.60, 0), 'shade', bevel=0.02, axis='Y'); cyl(t, 0.09, 0.14, (0.06, s * 0.62, 0.50), 'cobalt', 'Y', bevel=0.02); tube(t, [(-0.30, s * 0.5, 0.12), (0.34, s * 0.5, 0.42)], 0.03, 'steel')
    q = Part('tmp', False)
    clad(q, slab(rounded(rect(-0.52, 0.82, -0.54, 0.54), 0.05), 0.0, 0.62, 0.05, 4), plates=[('cobalt', rect(-0.30, 0.52, -0.38, 0.38), 0.5, 3), ('shade', rect(0.70, 2, -2, 2))], seams=[(-0.42, -2, -0.42, 2)]); mz = []
    for j, z in enumerate((0.17, 0.45)):
        for y in (-0.34, 0, 0.34):
            cyl(q, 0.132, 0.05, (0.825, y, z), 'gasket', 'X', bevel=0.0); torus(q, 0.135, 0.018, (0.845, y, z), 'steel', 'X'); cyl(q, 0.095, 0.07, (0.83, y, z), 'ceramic', 'X', bevel=0.0); cyl(q, 0.085, 0.10, (0.90, y, z), 'cobalt', 'X', bevel=0.0, r2=0.03); mz.append(tuple(X @ Vector((0.96, y, z)))); cyl(q, 0.11, 0.05, (-0.53, y, z), 'gun', 'X', bevel=0.01)
    serial(q, (-0.02, 0.18, 0.625), 0.5, 0.12, 0, 41, 'ceramic'); gatemark(q, (0.30, -0.15, 0.625), 0.22, -90); bolts(q, [(x, y, 0.62) for x in (-0.34, 0.60) for y in (-0.46, 0.46)], 0.022, 0.012); lampstrip(q, (0.20, 0.03, 0.03), (0.12, -0.46, 0.62))
    for s in (1, -1): box(q, (0.9, 0.03, 0.05), (0.15, s * 0.55, 0.31), 'gasket', bevel=0.005)
    for o in list(q.root.children): o.matrix_world = X; bake(o); o.parent = t.root
    bpy.data.objects.remove(q.root)
    return dict(cell=3.9, lift=0.3, cast=9, turret_cell=2.9, turret_lift=0.4, mount=(-0.60, 0, 0.74), muzzles=mz, lamps=[[1.62, 0.36, 0.47], [1.62, -0.36, 0.47]])

# ================================================================ usher: hover skiff with two outriggers
def usher(h, t):
    for s in (1, -1):
        y = s * 0.98
        prism(h, rounded([(-1.10, y - 0.21), (0.74, y - 0.21), (1.02, y), (0.74, y + 0.21), (-1.10, y + 0.21)], 0.10), 0.20, (0, 0, 0.14), 'rubber', bevel=0.07, top=1.06)
        rows = [(-1.12, .22, .30, .40, .12, .20, .13), (-0.94, .22, .30, .48, .16, .23, .15), (0.55, .22, .30, .46, .16, .23, .14), (1.14, .24, .29, .33, .03, .05, .03)]; o = hull(rows, 0.04); o.location = (0, y, 0)
        clad(h, o, plates=[('cobalt', rect(-0.58, 0.40, y - 0.12, y + 0.12))], seams=[(0.56, -2, 0.56, 2), (-0.84, -2, -0.84, 2)], inset=0.022)
        for x in (0.42, -0.58):                                                                                                         # struts with hydraulic lines
            prism(h, [(x - 0.13, s * 0.30), (x + 0.13, s * 0.30), (x + 0.08, s * 0.86), (x - 0.08, s * 0.86)][::s], 0.09, (0, 0, 0.42), 'shade', bevel=0.025); box(h, (0.16, 0.05, 0.11), (x, s * 0.66, 0.425), 'cobalt', bevel=0.01); tube(h, [(x + 0.11, s * 0.36, 0.48), (x + 0.10, s * 0.62, 0.50), (x + 0.07, s * 0.84, 0.46)], 0.014, 'rubber')
        cyl(h, 0.12, 0.24, (-1.14, y, 0.36), 'gun', 'X', bevel=0.02, r2=0.10); cyl(h, 0.09, 0.02, (-1.265, y, 0.36), 'lamp', 'X'); headlamp(h, 0.04, (1.02, s * 0.93, 0.36)); serial(h, (-0.10, y, 0.478), 0.34, 0.09, 0, 51 + s, 'ceramic'); bolts(h, [(-0.72, y, 0.47), (0.49, y, 0.455)], 0.02, 0.012)
    prism(h, rounded([(-1.18, -0.36), (0.66, -0.36), (1.26, 0), (0.66, 0.36), (-1.18, 0.36)], 0.14), 0.22, (0, 0, 0.15), 'rubber', bevel=0.08, top=1.05)
    clad(h, hull([(-1.30, .24, .36, .50, .28, .36, .28), (-1.10, .22, .38, .58, .34, .42, .32), (0.16, .22, .38, .62, .34, .44, .32), (0.80, .24, .36, .50, .26, .34, .24), (1.56, .30, .35, .38, .03, .06, .04)], 0.05),
         plates=[('cobalt', [(0.48, -0.22), (1.22, -0.06), (1.22, 0.06), (0.48, 0.22)]), ('cobalt', rect(-0.66, -0.42, -2, 2))], seams=[(0.40, -2, 0.40, 2), (1.30, -2, 1.30, 2)])
    # lift intake and ducted pusher fan
    cyl(h, 0.24, 0.06, (-0.20, 0, 0.60), 'gasket', bevel=0.01); grille(h, (0.30, 0.44, 0.03), (-0.92, 0, 0.575), 5)
    torus(h, 0.34, 0.055, (-1.34, 0, 0.74), 'ceramic', 'X'); cyl(h, 0.31, 0.10, (-1.34, 0, 0.74), 'gasket', 'X', bevel=0.0); torus(h, 0.345, 0.03, (-1.29, 0, 0.74), 'cobalt', 'X')
    for i in range(6): a = i * math.pi / 3; box(h, (0.03, 0.09, 0.28), (-1.40, -0.16 * math.sin(a), 0.74 + 0.16 * math.cos(a)), 'steel', (math.degrees(a), 0, 0), 0.0)
    cyl(h, 0.07, 0.14, (-1.36, 0, 0.74), 'shade', 'X', bevel=0.02)
    for s in (1, -1): box(h, (0.26, 0.03, 0.56), (-1.54, s * 0.14, 0.74), 'cobalt' if s > 0 else 'ceramic', (0, 0, s * 3), 0.01); lampstrip(h, (0.26, 0.03, 0.03), (0.92, s * 0.185, 0.472), (0, 9, s * -14)); tube(h, [(-0.70, s * 0.38, 0.56), (-1.0, s * 0.39, 0.54), (-1.2, s * 0.34, 0.56)], 0.016, 'steel')
    box(h, (0.10, 0.30, 0.07), (0.30, 0, 0.635), 'glass', bevel=0.015); aerial(h, (-0.78, 0.28, 0.56), 0.6)
    # turret: twin flak with a drum each side
    cyl(t, 0.26, 0.06, (0, 0, 0.03), 'gasket', bevel=0.01); clad(t, hull([(-0.28, .05, .16, .26, .14, .18, .13), (-0.06, .04, .16, .32, .18, .22, .15), (0.26, .05, .14, .22, .12, .15, .11)], 0.035, 3), plates=[('cobalt', rect(-0.18, 0.12, -0.10, 0.10))], inset=0.022, gap=0.026); mz = []
    for s in (1, -1): cyl(t, 0.13, 0.13, (0.0, s * 0.29, 0.18), 'shade', 'Y', bevel=0.02); cyl(t, 0.07, 0.16, (0.0, s * 0.29, 0.18), 'cobalt', 'Y', bevel=0.01); box(t, (0.24, 0.09, 0.11), (0.24, s * 0.17, 0.18), 'gun', bevel=0.02); cyl(t, 0.034, 0.46, (0.50, s * 0.17, 0.19), 'gun', 'X'); cyl(t, 0.058, 0.12, (0.70, s * 0.17, 0.19), 'steel', 'X', r2=0.07, bevel=0.0); cyl(t, 0.05, 0.02, (0.765, s * 0.17, 0.19), 'gasket', 'X', bevel=0); mz.append((0.78, s * 0.17, 0.19))
    return dict(cell=3.8, lift=0.2, turret_cell=2.2, turret_lift=0.1, mount=(-0.20, 0, 0.62), muzzles=mz, lamps=[[1.04, 0.93, 0.36], [1.04, -0.93, 0.36]])

# ================================================================ air
def _blades(p, n, r, hub, chord, mat='gun', twist=14, tip='ceramic'):
    for i in range(n):
        a = i * 360 / n; ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a)); m = (r + hub) / 2; box(p, (r - hub, chord, 0.02), (ca * m, sa * m, 0), mat, (twist, 0, a), 0.004, n=1); box(p, (r * 0.14, chord * 1.02, 0.022), (ca * r * 0.92, sa * r * 0.92, 0), tip, (twist, 0, a), 0.0)
    cyl(p, hub * 1.25, 0.05, (0, 0, 0.01), 'shade', bevel=0.012, verts=16); cyl(p, hub * 0.6, 0.05, (0, 0, 0.035), 'cobalt', bevel=0.012, verts=12)

def notary(h, t):
    """A palm-sized pod with a lens, four ring guards and a stamp-shaped gun under the chin."""
    mounts = []
    for sx in (1, -1):
        for s in (1, -1):
            x, y = sx * 0.40, s * 0.40; mounts.append([x, y, 0.27]); a = math.degrees(math.atan2(y, x)); box(h, (0.34, 0.075, 0.05), (x * 0.52, y * 0.52, 0.20), 'shade', (0, 0, a), 0.015); cyl(h, 0.055, 0.10, (x, y, 0.20), 'gun', bevel=0.01, verts=14)
            g = ring([(0.235, 0.17), (0.235, 0.25), (0.255, 0.27), (0.28, 0.265), (0.29, 0.23), (0.28, 0.17)], (x, y), 36); q = math.radians(a + 90)
            clad(h, g, 'ceramic' if sx > 0 else 'cobalt', seams=[(x + 0.5 * math.cos(q), y + 0.5 * math.sin(q), x - 0.5 * math.cos(q), y - 0.5 * math.sin(q))], gap=0.03, inset=0.012, crisp=0.004)
            for j in (0, 1): b = math.radians(a + 45 + j * 90); tube(h, [(x - 0.24 * math.cos(b), y - 0.24 * math.sin(b), 0.185), (x + 0.24 * math.cos(b), y + 0.24 * math.sin(b), 0.185)], 0.011, 'gun')
            sph(h, 0.022, (x + 0.285 * sx * 0.72, y + 0.285 * s * 0.72, 0.265), 'lampwhite' if sx > 0 else 'lamp', sg=10)
    clad(h, hull([(-0.36, .13, .20, .27, .09, .13, .09), (-0.22, .08, .20, .34, .15, .20, .13), (0.14, .08, .20, .36, .15, .21, .13), (0.36, .12, .19, .26, .08, .12, .08)], 0.045, 4), plates=[('cobalt', [(-0.24, -0.11), (0.10, -0.12), (0.20, -0.06), (0.20, 0.06), (0.10, 0.12), (-0.24, 0.11)])], seams=[(0.24, -1, 0.24, 1)], inset=0.02, gap=0.022)
    sph(h, 0.07, (0.345, 0, 0.20), 'gasket', sg=16); sph(h, 0.045, (0.385, 0, 0.215), 'lamp', sg=12); box(h, (0.16, 0.07, 0.06), (0.16, 0, 0.06), 'gun', bevel=0.012); cyl(h, 0.018, 0.22, (0.34, 0, 0.06), 'gun', 'X'); serial(h, (-0.12, 0, 0.352), 0.13, 0.06, 90, 61, 'ceramic'); tube(h, [(-0.30, 0.04, 0.26), (-0.42, 0.06, 0.40)], 0.009, 'gun')
    def rotor(p): _blades(p, 2, 0.222, 0.035, 0.042)
    return dict(cell=1.6, lift=0.1, muzzles=[(0.46, 0, 0.06)], lamps=[[0.40, 0, 0.21]], rotor=dict(build=rotor, cell=0.5, mounts=mounts, period=180, r=0.22))

def summons(h, t):
    """Shrouded twin-rotor gunship: a long sealed pod slung between two great rings."""
    mounts = []
    for s in (1, -1):
        x, y, R = -0.02, s * 1.20, 0.74; mounts.append([x, y, 0.60]); g = ring([(R, 0.30), (R, 0.58), (R + 0.03, 0.63), (R + 0.10, 0.63), (R + 0.17, 0.54), (R + 0.17, 0.40), (R + 0.09, 0.30)], (x, y), 64)
        arc = lambda a0, a1, r0=0.5, r1=1.5: [(x + r0 * math.cos(a0), y + r0 * math.sin(a0)), (x + r1 * math.cos(a0), y + r1 * math.sin(a0)), (x + r1 * 1.3 * math.cos((a0 + a1) / 2), y + r1 * 1.3 * math.sin((a0 + a1) / 2)), (x + r1 * math.cos(a1), y + r1 * math.sin(a1)), (x + r0 * math.cos(a1), y + r0 * math.sin(a1))]
        clad(h, g, plates=[('cobalt', arc(s * math.radians(90) - 0.62, s * math.radians(90) + 0.62))], seams=[(x - 1, y, x - 0.5, y), (x + 0.5, y, x + 1, y)], inset=0.025)
        for a in (0, 60, 120): b = math.radians(a); tube(h, [(x - R * math.cos(b), y - R * math.sin(b), 0.36), (x + R * math.cos(b), y + R * math.sin(b), 0.36)], 0.024, 'gun')
        cyl(h, 0.14, 0.18, (x, y, 0.42), 'shade', bevel=0.03); sph(h, 0.035, (x + 0.60, y + s * 0.60, 0.60), 'lamp', sg=10); sph(h, 0.035, (x - 0.60, y + s * 0.60, 0.60), 'lamp', sg=10)
        # pylon, rocket pod
        prism(h, [(-0.22, s * 0.20), (0.46, s * 0.20), (0.34, s * 0.50), (-0.10, s * 0.50)][::s], 0.14, (0, 0, 0.46), 'shade', bevel=0.03)
        px, py = 0.92, s * 0.50; cyl(h, 0.16, 0.62, (px, py, 0.26), 'ceramic', 'X', bevel=0.03); cyl(h, 0.165, 0.10, (px - 0.12, py, 0.26), 'cobalt', 'X', bevel=0.01); cyl(h, 0.14, 0.02, (px + 0.31, py, 0.26), 'gasket', 'X', bevel=0.0); box(h, (0.30, 0.16, 0.08), (px - 0.16, s * 0.36, 0.36), 'shade', bevel=0.02)
        for i in range(6): a = i * math.pi / 3; cyl(h, 0.036, 0.05, (px + 0.31, py + 0.085 * math.cos(a), 0.26 + 0.085 * math.sin(a)), 'steel', 'X', bevel=0.0, verts=12)
        cyl(h, 0.036, 0.05, (px + 0.31, py, 0.26), 'steel', 'X', bevel=0.0, verts=12)
        # tail surfaces
        prism(h, [(-1.50, s * 0.06), (-1.20, s * 0.06), (-1.42, s * 0.62), (-1.64, s * 0.62)][::s], 0.05, (0, 0, 0.56), 'ceramic', bevel=0.02); prism(h, [(-1.80, 0.50), (-1.40, 0.50), (-1.62, 0.96), (-1.80, 0.96)], 0.045, (0, s * 0.63, 0), 'cobalt', bevel=0.015, axis='Y')
        cyl(h, 0.09, 0.44, (-0.74, s * 0.24, 0.62), 'gun', 'X', (0, 0, s * 4), 0.02); cyl(h, 0.07, 0.02, (-0.965, s * 0.255, 0.62), 'gasket', 'X', (0, 0, s * 4), 0); headlamp(h, 0.045, (1.50, s * 0.15, 0.30), (0, 0, s * 8)); tube(h, [(-0.3, s * 0.24, 0.10), (-0.3, s * 0.34, -0.02), (0.6, s * 0.34, -0.02), (0.7, s * 0.22, 0.10)], 0.02, 'gun')
    clad(h, hull([(-1.74, .40, .48, .58, .05, .08, .05), (-1.0, .28, .46, .66, .15, .20, .13), (-0.50, .10, .42, .78, .28, .38, .24), (0.40, .06, .40, .83, .32, .42, .27), (1.0, .08, .36, .71, .28, .38, .24), (1.46, .14, .30, .48, .18, .25, .17), (1.70, .20, .29, .37, .08, .12, .08)], 0.06),
         plates=[('cobalt', [(-0.36, -0.20), (0.32, -0.23), (0.32, 0.23), (-0.36, 0.20)]), ('cobalt', rect(-1.36, -1.04, -1, 1))], seams=[(0.40, -1, 0.40, 1), (-0.48, -1, -0.48, 1), (1.30, -1, 1.30, 1), (-0.04, 0.2, -0.04, 1), (-0.04, -0.2, -0.04, -1)])
    prism(h, rounded([(0.50, -0.19), (0.94, -0.155), (1.22, -0.09), (1.22, 0.09), (0.94, 0.155), (0.50, 0.19)], 0.05), 0.06, (0, 0, 0), 'glass', bevel=0.015).data.transform(Matrix.Translation((0.84, 0, 0.735)) @ Matrix.Rotation(math.radians(20), 4, 'Y') @ Matrix.Translation((-0.84, 0, 0)))
    box(h, (0.16, 0.34, 0.03), (0.60, 0, 0.795), 'ceramic', (0, 17, 0), 0.01); gatemark(h, (-0.02, 0, 0.82), 0.30, -90); serial(h, (-1.20, 0, 0.65), 0.22, 0.08, 0, 71, 'ceramic'); lampstrip(h, (0.22, 0.03, 0.03), (-0.72, 0, 0.735), (0, 12, 0)); cyl(h, 0.10, 0.08, (-0.45, 0, 0.79), 'gun', bevel=0.02); sph(h, 0.11, (1.22, 0, 0.14), 'gasket', sg=16); cyl(h, 0.03, 0.46, (1.48, 0.03, 0.12), 'gun', 'X'); cyl(h, 0.03, 0.46, (1.48, -0.03, 0.12), 'gun', 'X')
    prism(h, [(-1.86, 0.52), (-1.52, 0.56), (-1.70, 0.86), (-1.86, 0.86)], 0.04, (0, 0, 0), 'ceramic', bevel=0.015, axis='Y')
    def rotor(p): _blades(p, 4, 0.715, 0.085, 0.12, tip='cobalt')
    return dict(cell=4.8, lift=0.35, muzzles=[(1.25, 0.50, 0.26), (1.25, -0.50, 0.26)], muzzles2=[[1.72, 0, 0.12]], lamps=[[1.55, 0.15, 0.30], [1.55, -0.15, 0.30]], rotor=dict(build=rotor, cell=1.55, mounts=mounts, period=90, r=0.715))

# ================================================================ static
def _plinth(h, n, r, z0, z1, phase=0.0, plates=(), seams=(), mat='ceramic'):
    clad(h, slab(ngon(n, r, phase), z0, z1, 0.05, 4, 0.93), mat, plates=plates, seams=seams)

def tollgun(h, t):
    H = math.pi / 6; prism(h, ngon(6, 1.34, H), 0.16, (0, 0, 0.08), 'concrete', bevel=0.04, top=0.97)
    tri = lambda a0, a1, r0=0.5, r1=2.2: [(r0 * math.cos(a0), r0 * math.sin(a0)), (r1 * math.cos(a0), r1 * math.sin(a0)), (r1 * math.cos(a1), r1 * math.sin(a1)), (r0 * math.cos(a1), r0 * math.sin(a1))]
    _plinth(h, 6, 1.16, 0.16, 0.50, H, plates=[('cobalt', tri(H + i * math.pi / 3 + 0.10, H + (i + 1) * math.pi / 3 - 0.10)) for i in (0, 2, 4)], seams=[(0.5 * math.cos(H + i * math.pi / 3), 0.5 * math.sin(H + i * math.pi / 3), 2 * math.cos(H + i * math.pi / 3), 2 * math.sin(H + i * math.pi / 3)) for i in (1, 3, 5)])
    for i in range(6):
        a = H + i * math.pi / 3; x, y = 1.25 * math.cos(a), 1.25 * math.sin(a); cyl(h, 0.075, 0.40, (x, y, 0.30), 'ceramic', bevel=0.02, verts=16); cyl(h, 0.079, 0.09, (x, y, 0.34), 'cobalt', bevel=0.004, verts=16); cyl(h, 0.05, 0.03, (x, y, 0.51), 'lamp', bevel=0.01, verts=12)
        b = a + math.pi / 6; ap = 0.955
        if i % 2: lampstrip(h, (0.035, 0.46, 0.03), (ap * math.cos(b), ap * math.sin(b), 0.49), (0, 0, math.degrees(b)))
        else: serial(h, (0.86 * math.cos(b), 0.86 * math.sin(b), 0.505), 0.40, 0.11, math.degrees(b) - 90, 80 + i, 'ceramic')
    bolts(h, [(1.2 * math.cos(H + i * math.pi / 3 + d), 1.2 * math.sin(H + i * math.pi / 3 + d), 0.16) for i in range(6) for d in (0.25, 0.8)], 0.035, 0.02); box(h, (0.34, 0.26, 0.24), (-0.62, 1.12, 0.26), 'shade', (0, 0, 30), 0.03); box(h, (0.36, 0.05, 0.25), (-0.62, 1.12, 0.265), 'cobalt', (0, 0, 30), 0.01); cable(h, (-0.5, 1.02, 0.36), (-0.22, 0.80, 0.52), 0.02)
    cyl(h, 0.80, 0.08, (0, 0, 0.53), 'gasket', bevel=0.02); cyl(h, 0.74, 0.04, (0, 0, 0.58), 'steel', bevel=0.01)
    # dome: ceramic segments with a cobalt crown and cheeks
    prof = [(0.70, 0.0), (0.72, 0.10)] + [(0.72 * math.cos(a), 0.10 + 0.50 * math.sin(a)) for a in [math.radians(x) for x in (12, 24, 36, 48, 60, 72, 82)]]; d = revolve(prof, 48)
    clad(t, d, plates=[('cobalt', [(0.42 * math.cos(a * math.pi / 4 + math.pi / 8), 0.42 * math.sin(a * math.pi / 4 + math.pi / 8)) for a in range(8)], 0.3, 2), ('cobalt', [(-2, -0.16), (-0.48, -0.16), (-0.48, 0.16), (-2, 0.16)])], seams=[(0.44 * math.cos(a), 0.44 * math.sin(a), 2 * math.cos(a), 2 * math.sin(a)) for a in [math.radians(x) for x in (35, 90, 145, 215, 270, 325)]], inset=0.03)
    prism(t, rounded([(0.36, -0.22), (0.84, -0.17), (0.84, 0.17), (0.36, 0.22)], 0.06), 0.34, (0, 0, 0.26), 'shade', bevel=0.06); mz = barrel(t, 1.20, 0.058, (0.80, 0, 0.27), 0.46); hatch(t, 0.13, (-0.08, 0.10, 0.60), 'ceramic'); serial(t, (0.20, 0, 0.60), 0.24, 0.09, 90, 91, 'ceramic'); box(t, (0.14, 0.16, 0.12), (0.18, -0.40, 0.50), 'shade', (0, 0, 0), 0.025); lampstrip(t, (0.025, 0.11, 0.03), (0.24, -0.40, 0.53))
    for s in (1, -1): tube(t, [(-0.36, s * 0.46, 0.44), (-0.52, s * 0.50, 0.44), (-0.60, s * 0.34, 0.42)], 0.018, 'steel')
    return dict(cell=3.4, lift=0.1, cast=0.9, turret_cell=4.3, turret_lift=0.15, mount=(0, 0, 0.60), muzzles=[mz], static=True)

def tariff(h, t):
    prism(h, ngon(8, 1.46, math.pi / 8), 0.14, (0, 0, 0.07), 'concrete', bevel=0.04, top=0.97)
    clad(h, slab(ngon(8, 1.22, math.pi / 8), 0.14, 0.36, 0.05, 4, 0.94), plates=[('cobalt', rect(-2, 2, 0.52, 3)), ('cobalt', rect(-2, 2, -3, -0.52))], seams=[(0, -2, 0, 2), (-2, 0, 2, 0)])
    clad(h, revolve([(0.62, 0.34), (0.60, 0.46), (0.44, 0.62), (0.40, 0.96), (0.50, 1.06), (0.50, 1.12)], 32), seams=[(-2, 0, 2, 0), (0, -2, 0, 2)], inset=0.03); cyl(h, 0.435, 0.07, (0, 0, 0.78), 'cobalt', bevel=0.01); cyl(h, 0.54, 0.05, (0, 0, 1.12), 'gasket', bevel=0.01)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2; x, y = 1.18 * math.cos(a), 1.18 * math.sin(a); prism(h, [(0.40, 0.36), (0.98, 0.36), (0.50, 0.76), (0.40, 0.76)], 0.08, (0, 0, 0), 'shade', (0, 0, math.degrees(a)), 0.02, 'Y'); cyl(h, 0.07, 0.10, (x, y, 0.18), 'steel', bevel=0.015, verts=6)
        lampstrip(h, (0.035, 0.34, 0.03), (1.06 * math.cos(a - math.pi / 4), 1.06 * math.sin(a - math.pi / 4), 0.355), (0, 0, math.degrees(a) - 45))
    box(h, (0.42, 0.30, 0.46), (-0.92, -0.72, 0.36), 'shade', (0, 0, 38), 0.04); grille(h, (0.26, 0.20, 0.02), (-0.92, -0.72, 0.60), 4, rot=38); cable(h, (-0.78, -0.58, 0.50), (-0.36, -0.22, 0.62), 0.05, 0.026); cable(h, (-0.84, -0.54, 0.46), (-0.40, -0.14, 0.52), 0.05, 0.022); serial(h, (0.0, -0.80, 0.365), 0.6, 0.12, 0, 101, 'ceramic')
    # eight-cell box, tipped back on its yoke
    cyl(t, 0.42, 0.10, (0, 0, 0.05), 'shade', bevel=0.02)
    for s in (1, -1): prism(t, [(-0.30, 0.04), (0.30, 0.04), (0.14, 0.62), (-0.14, 0.62)], 0.10, (0, s * 0.90, 0), 'shade', bevel=0.02, axis='Y'); box(t, (0.50, 0.50, 0.08), (0, s * 0.66, 0.07), 'shade', bevel=0.02); cyl(t, 0.12, 0.16, (0, s * 0.92, 0.56), 'cobalt', 'Y', bevel=0.03); cyl(t, 0.05, 0.20, (0, s * 0.92, 0.56), 'steel', 'Y', bevel=0.01)
    X = Matrix.Translation((-0.06, 0, 0.14)) @ Matrix.Rotation(math.radians(-16), 4, 'Y'); q = Part('tmp', False)
    clad(q, slab(rounded(rect(-0.60, 0.66, -0.83, 0.83), 0.06), 0.02, 0.84, 0.06, 4), plates=[('cobalt', rect(-0.36, 0.40, 0.07, 0.66), 0.7, 3), ('cobalt', rect(-0.36, 0.40, -0.66, -0.07), 0.7, 3), ('shade', rect(0.54, 2, -2, 2))], seams=[(-0.48, -2, -0.48, 2), (-0.48, 0, 0.5, 0)]); mz = []
    for z in (0.24, 0.62):
        for y in (-0.60, -0.20, 0.20, 0.60):
            box(q, (0.05, 0.33, 0.31), (0.665, y, z), 'gasket', bevel=0.01); box(q, (0.03, 0.27, 0.25), (0.685, y, z), 'ceramic', bevel=0.02); cyl(q, 0.085, 0.10, (0.72, y, z), 'cobalt', 'X', bevel=0.0, r2=0.04); mz.append(tuple(X @ Vector((0.78, y, z)))); cyl(q, 0.10, 0.06, (-0.61, y, z), 'gun', 'X', bevel=0.01)
    serial(q, (0.0, 0.52, 0.845), 0.6, 0.12, 0, 103, 'ceramic'); gatemark(q, (0.14, -0.36, 0.845), 0.34, -90); bolts(q, [(x, y, 0.84) for x in (-0.42, 0.47) for y in (-0.74, 0, 0.74)], 0.026, 0.014)
    box(q, (0.22, 0.22, 0.16), (-0.46, -0.40, 0.90), 'shade', bevel=0.03); lampstrip(q, (0.03, 0.16, 0.03), (-0.37, -0.40, 0.965)); cyl(q, 0.02, 0.30, (-0.48, 0.50, 0.98), 'gun'); cyl(q, 0.12, 0.05, (-0.46, 0.50, 1.14), 'ceramic', 'X', (0, -20, 0), 0.02)
    for o in list(q.root.children): o.matrix_world = X; bake(o); o.parent = t.root
    bpy.data.objects.remove(q.root)
    return dict(cell=4.2, lift=0.2, cast=9, turret_cell=3.2, turret_lift=0.45, mount=(0, 0, 1.14), muzzles=mz, static=True)

def ledger(h, t):
    """A tall accountant of a tower: ladder, cable run, two decks, and a rotating lamp drum."""
    prism(h, rounded(rect(-0.92, 0.92, -0.92, 0.92), 0.28, 3), 0.16, (0, 0, 0.08), 'concrete', bevel=0.04, top=0.97)
    clad(h, slab(rounded(rect(-0.62, 0.62, -0.62, 0.62), 0.16, 4), 0.16, 0.52, 0.06, 4, 0.9), plates=[('cobalt', rect(-0.34, 0.34, -2, -0.36)), ('cobalt', rect(-0.34, 0.34, 0.36, 2))], seams=[(-2, 0, 2, 0)])
    prof = [(0.40, 0.5), (0.36, 0.9), (0.29, 2.0), (0.26, 3.0), (0.30, 3.22), (0.30, 3.3)]; clad(h, revolve(prof, 8), plates=[('cobalt', rect(-1, 1, -1, 1), 1.45, 1.86), ('cobalt', rect(-1, 1, -1, 1), 2.62, 2.80)], seams=[(-1, 0.0, 1, 0.0, 0.03)], inset=0.025, crisp=0.012)
    ladder(h, (-0.04, -0.52, 0.50), (-0.04, -0.42, 3.22), 0.22, 18, 0.016, side=(1, 0, 0)); [tube(h, [(x, -0.26, z), (x, -0.47, z)], 0.012, 'steel') for z in (1.0, 2.0, 2.9) for x in (-0.15, 0.07)]
    for dx in (0.0, 0.05): tube(h, [(0.40 + dx, -0.10, 0.5), (0.36 + dx, -0.12, 1.2), (0.30 + dx, -0.12, 2.2), (0.28 + dx, -0.12, 3.2)], 0.018, 'rubber')
    cyl(h, 0.52, 0.05, (0, 0, 2.18), 'gun', bevel=0.01, verts=8); rail(h, [(0.49 * math.cos(math.pi / 8 + i * math.pi / 4), 0.49 * math.sin(math.pi / 8 + i * math.pi / 4), 2.2) for i in range(8) if i not in (5,)], 0.22, 0.012, 'steel', False)
    cyl(h, 0.66, 0.08, (0, 0, 3.34), 'shade', bevel=0.02, verts=8); cyl(h, 0.685, 0.045, (0, 0, 3.34), 'cobalt', bevel=0.006, verts=8); rail(h, [(0.62 * math.cos(math.pi / 8 + i * math.pi / 4), 0.62 * math.sin(math.pi / 8 + i * math.pi / 4), 3.38) for i in range(8)], 0.26, 0.014, 'steel', True, True)
    for i in range(4): a = math.pi / 4 + i * math.pi / 2; tube(h, [(0.27 * math.cos(a), 0.27 * math.sin(a), 2.95), (0.60 * math.cos(a), 0.60 * math.sin(a), 3.31)], 0.025, 'shade'); cyl(h, 0.06, 0.08, (0.78 * math.cos(a), 0.78 * math.sin(a), 0.18), 'steel', bevel=0.01, verts=6); tube(h, [(0.80 * math.cos(a), 0.80 * math.sin(a), 0.2), (0.33 * math.cos(a), 0.33 * math.sin(a), 1.5)], 0.014, 'steel')
    for s in (1, -1): cyl(h, 0.05, 0.20, (0.36, s * 0.10, 2.62 + 0.0), 'gun', 'X', bevel=0.0, r2=0.12); cyl(h, 0.10, 0.015, (0.468, s * 0.10, 2.62), 'gasket', 'X', bevel=0)
    lampstrip(h, (0.035, 0.34, 0.03), (0.58, 0, 0.49)); lampstrip(h, (0.035, 0.34, 0.03), (-0.58, 0, 0.49)); serial(h, (0.0, -0.50, 0.50), 0.36, 0.10, 0, 111, 'ceramic'); cyl(h, 0.28, 0.06, (0, 0, 3.40), 'gasket', bevel=0.01)
    # lamp drum on a yoke
    cyl(t, 0.22, 0.08, (0, 0, 0.04), 'shade', bevel=0.02)
    for s in (1, -1): prism(t, [(-0.14, 0.06), (0.14, 0.06), (0.07, 0.48), (-0.07, 0.48)], 0.06, (0, s * 0.42, 0), 'cobalt', bevel=0.02, axis='Y'); box(t, (0.18, 0.28, 0.05), (0, s * 0.30, 0.06), 'shade', bevel=0.015); cyl(t, 0.07, 0.08, (0, s * 0.45, 0.42), 'steel', 'Y', bevel=0.015)
    q = Part('tmp', False); d = revolve([(0.20, -0.36), (0.30, -0.30), (0.35, -0.10), (0.37, 0.20), (0.40, 0.26), (0.40, 0.34)], 36); d.matrix_world = Matrix.Rotation(math.radians(90), 4, 'Y'); clad(q, d, plates=[('cobalt', rect(-0.16, 0.12, -1, 1))], seams=[(0.20, -1, 0.20, 1)], inset=0.025)
    cyl(q, 0.365, 0.02, (0.345, 0, 0), 'gasket', 'X', bevel=0); cyl(q, 0.335, 0.02, (0.355, 0, 0), 'lampwhite', 'X', bevel=0)
    for a in (-60, 0, 60): box(q, (0.02, 0.69, 0.018), (0.37, 0, 0), 'gun', (a, 0, 0), 0.0)
    for i in range(4): cyl(q, 0.31 - i * 0.02, 0.025, (-0.36 - i * 0.045, 0, 0), 'gun', 'X', bevel=0.005)
    [box(q, (0.15, 0.175, 0.025), (0.40, 0.41 * math.sin(math.radians(b)), 0.41 * math.cos(math.radians(b))), 'ceramic' if b else 'cobalt', (-b, 0, 0), 0.008) for b in (-66, -44, -22, 0, 22, 44, 66)]; serial(q, (-0.02, 0, 0.365), 0.2, 0.10, 90, 113, 'ceramic')
    for o in list(q.root.children): o.matrix_world = Matrix.Translation((0.02, 0, 0.42)) @ Matrix.Rotation(math.radians(8), 4, 'Y'); bake(o); o.parent = t.root
    bpy.data.objects.remove(q.root)
    return dict(cell=6.4, lift=0.55, cast=9, turret_cell=1.8, turret_lift=0.28, mount=(0, 0, 3.42), muzzles=[(0.42, 0, 0.37)], turretLamps=[[0.42, 0, 0.37]], static=True)
