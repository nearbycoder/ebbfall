"""More interface objects for the Unity kit, rendered like ui_objects.py (face-on, same light, same grime).

blender -b --python-exit-code 1 --python art-src/blender/ui_sea.py -- <outdir> [names]
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ui_objects import *
import ui_objects as uo
from rigs_kit import _Nodes, smooth
from mathutils import Vector
import grit, random

def twist(a, b, parent, m, R=0.10, pitch=0.42, phase=0, fray=0, sag=None):
    """Laid rope along any polyline: three strands of yarn, so even a thick knot reads as rope and not as a tube."""
    pts = smooth([Vector(p) for p in a], 10) if b is None else [Vector(a).lerp(Vector(b), i / 40) for i in range(41)]; pts = [Vector(p) for p in pts]; run = 0; fr = []; up = Vector((0, 0, 1))
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); n = up - t * up.dot(t); n = n.normalized() if n.length > 1e-3 else Vector((0, 1, 0)); up = n; run += (p - pts[i - 1]).length if i else 0; fr.append((p, n, t.cross(n), run))
    for s in range(3):
        for f in range(4):
            out = []
            for p, n, b2, u in fr: w = u / pitch * 2 * math.pi + s * 2.0944 + phase; c = n * math.cos(w) + b2 * math.sin(w); d = -n * math.sin(w) + b2 * math.cos(w); q = f * 1.5708 + u / pitch * 9; out.append(tuple(p + c * R * 0.56 + (c * math.cos(q) + d * math.sin(q)) * R * 0.28))
            tag(tube(out, R * 0.27, m, parent), True)
    for i in range(fray):
        p, n, b2, u = fr[RNG.randrange(len(fr))]; w = RNG.uniform(0, 6.28); c = n * math.cos(w) + b2 * math.sin(w); q = p + c * R * 0.9; e = q + Vector((RNG.uniform(-1, 1), RNG.uniform(-1, 1), RNG.uniform(0, .6))) * R * 1.3 + c * R * 0.5; tube([tuple(q), tuple((q + e) / 2 + c * R * 0.2), tuple(e)], R * 0.028, m, parent)
def manila(name='ui_rope', hex_='#7C6848', soot=0.65): return grit.paint(name, hex_, fail=0, rust=0, soot=soot, rough=1.0, scale=4, dent=0.3)
def line_mat(): return grit.paint('ui_line', '#8F8364', fail=0, rust=0, soot=0.55, rough=1.0, scale=5, dent=0.2)

def rope_long(r, pitches=18, tar=False):
    """Eighteen twists in one strip: the atlas row wraps, so a rope of any length shows no seam."""
    m = manila('ui_tarred', '#3F3426', 0.8) if tar else manila()
    for s in range(3):
        for f in range(7):
            fa = f * 2 * math.pi / 7; pts = []
            for i in range(-6, pitches * 24 + 7):
                t = i / 24; a = 2 * math.pi * (t + s / 3); fa2 = fa + t * 2 * math.pi * 14 / pitches * 1.0; b1 = Vector((0, math.cos(a), math.sin(a))); b2 = Vector((0, -math.sin(a), math.cos(a))); pts.append(Vector((t, 0, 0)) + b1 * 0.135 + (b1 * math.cos(fa2) + b2 * math.sin(fa2)) * 0.082)
            tube([tuple(p) for p in pts], 0.048, m, r)
    for i in range(260):
        x = RNG.uniform(0.3, pitches - 0.3); a = RNG.uniform(0, 6.28); p = Vector((x, math.cos(a) * 0.23, math.sin(a) * 0.23)); tube([tuple(p), tuple(p + Vector((RNG.uniform(.05, .16), math.cos(a) * .04 + RNG.uniform(-.03, .03), math.sin(a) * .05))), tuple(p + Vector((RNG.uniform(.1, .24), math.cos(a) * .07 + RNG.uniform(-.04, .04), .05)))], 0.006, m, r)

def cleat(r, rope=False):
    """Horn cleat on its base plate. With rope: figure-of-eight turns and a locking hitch, the 'on' state."""
    b = brass('ui_brass5', 0.55, 0.6, 1.3); o = box((1.35, 0.46, 0.09), (0, 0, 0.0), b, r, bevel=0.03); dent(o, 0.01, 2.0, 2, 7)
    for x in (-0.55, 0.55): cyl(0.062, 0.03, (x, 0, 0.055), M.steel, r, n=20, bevel=0.006); box((0.10, 0.014, 0.02), (x, 0, 0.068), M.dark, r, rot=(0, 0, 35 if x < 0 else -20), bevel=0)
    for x in (-0.22, 0.22): cyl(0.13, 0.40, (x, 0, 0.22), b, r, n=28, bevel=0.03, r2=0.10)
    pts = [(-1.02, 0.02, 0.56), (-0.75, 0, 0.50), (-0.35, 0, 0.45), (0, 0, 0.44), (0.35, 0, 0.45), (0.75, 0, 0.50), (1.02, -0.02, 0.56)]; loft([(p[0], p[1], p[2], w, w * 0.85) for p, w in zip(pts, (0.035, 0.085, 0.13, 0.15, 0.13, 0.085, 0.035))], b, r) if False else None
    tube([p for p in pts], 0.115, b, r); ball(0.115, pts[0], b, r, n=16); ball(0.115, pts[-1], b, r, n=16)
    if rope:
        m = manila(); R = 0.085; z = 0.30
        twist([(-1.9, -0.62, 0.05), (-1.1, -0.42, 0.10), (-0.5, -0.24, z), (-0.1, -0.22, z), (0.55, -0.20, z), (0.66, 0.0, z), (0.55, 0.20, z), (0, 0.22, z), (-0.55, 0.20, z), (-0.66, 0.0, z), (-0.5, -0.20, z + .1)], None, r, m, R, fray=10)
        for k_, zz in ((0, 0.60), (1, 0.70)):
            twist([(-0.62, 0.24, 0.34), (-0.42, 0.20, zz - .06), (0.0, 0.0, zz + 0.06), (0.42, -0.20, zz - .06), (0.62, -0.26, 0.34)], None, r, m, R, phase=1 + k_, fray=6); twist([(-0.62, -0.26, 0.36), (-0.42, -0.20, zz), (0.0, 0.0, zz + 0.16), (0.42, 0.20, zz), (0.62, 0.26, 0.36)], None, r, m, R, phase=2 + k_, fray=6)
        twist([(0.60, 0.26, 0.40), (0.9, 0.34, 0.30), (1.25, 0.20, 0.10), (1.6, 0.36, 0.06), (1.95, 0.30, 0.05)], None, r, m, R, fray=10)

def lead(r):
    """Hand lead of a sounding line: cast weight, tallow hollow, rope becket. Hangs from a line at the value it marks."""
    m = grit.paint('ui_lead', '#4B4E50', fail=0.2, rust=0.15, soot=0.5, salt=0.5, metal=0.5, rough=0.6, scale=1.5, dent=1.0)
    o = lathe([(0.001, -1.30), (0.16, -1.30), (0.25, -1.24), (0.30, -1.05), (0.26, -0.40), (0.19, 0.10), (0.13, 0.28), (0.10, 0.36), (0.001, 0.37)], m, r, axis='Z', rot=(-84, 0, 0), n=48); dent(o, 0.03, 2.4, 1, 9)
    torus(0.10, 0.030, (0, 0.43, 0.02), m, r, n=28, seg=8); twist([(0, 0.40, 0.10), (0.07, 0.52, 0.06), (0.05, 0.74, 0.04), (0, 0.95, 0.04), (0, 1.3, 0.04)], None, r, manila(), 0.05, 0.22, fray=5); twist([(0, 0.40, -0.02), (-0.07, 0.52, 0.0), (-0.05, 0.74, 0.03), (0, 0.95, 0.04)], None, r, manila(), 0.05, 0.22)
    for y in (0.78, 0.86, 0.94): torus(0.075, 0.018, (0, y, 0.04), grit.paint('ui_whip', '#8C7A58', fail=0, rust=0, soot=0.5, rough=1), r, rot=(-90, 0, 0), n=24, seg=6)
def knot(r):
    """Figure-eight stopper in a horizontal line, the depth mark."""
    m = line_mat(); R = 0.135
    twist([(-1.6, 0, 0.1), (-0.8, 0.0, 0.1), (-0.35, 0.20, 0.16), (0.10, 0.34, 0.30), (0.42, 0.12, 0.42), (0.20, -0.24, 0.40), (-0.22, -0.30, 0.22), (-0.46, 0.02, 0.12), (-0.18, 0.34, 0.14), (0.16, 0.10, 0.12), (0.30, -0.20, 0.14), (0.72, 0.0, 0.1), (1.6, 0.0, 0.1)], None, r, m, R, 0.42, fray=16)
    twist([(-0.40, -0.16, 0.36), (-0.05, 0.08, 0.50), (0.30, 0.22, 0.36)], None, r, m, R, 0.42)
def hook(r):
    """Forged cargo hook on a swivel eye."""
    m = grit.paint('ui_hook', '#54504A', fail=0.85, rust=0.7, soot=0.6, metal=0.4, rough=0.55, scale=1.8, dent=0.6); pts = [(0, 0.95, 0), (0, 0.55, 0)]
    for i in range(15): a = D(95 - i * 18.5); pts.append((0.02 + 0.50 * math.cos(a) * (1 - i * .004), -0.02 + 0.50 * math.sin(a), 0))
    n = len(pts)
    for i in range(n - 1): w = 0.085 + 0.06 * math.sin(min(1, i / (n - 1) * 1.1) * math.pi) - (0.05 if i > n - 4 else 0); tag(tube([pts[i], pts[i + 1]], w, m, r), True); ball(w, pts[i + 1], m, r, n=14)
    torus(0.17, 0.055, (0, 1.12, 0), m, r, n=32, seg=10); cyl(0.12, 0.13, (0, 0.90, 0), m, r, 'Y', n=24, bevel=0.02)
def ring(r): m = grit.paint('ui_ring', '#5A554C', fail=0.85, rust=0.6, soot=0.6, metal=0.5, rough=0.5, scale=1.8, dent=0.5); o = torus(0.80, 0.12, (0, 0, 0), m, r, n=64, seg=12); dent(o, 0.02, 2, 1, 4)
def block(r):
    """Wooden snatch block with a brass sheave: the top end of a halyard."""
    w = grit.paint('ui_block', '#5E4730', fail=0.3, rust=0, soot=0.6, salt=0.3, rough=0.8, scale=1.6, dent=0.5); b = brass('ui_brass6', 0.6, 0.5, 1.6)
    o = ball(0.62, (0, 0, 0), w, r, scale=(0.78, 1.12, 0.40), n=32); dent(o, 0.02, 2, 1, 3); box((0.20, 1.30, 0.05), (0, 0.02, 0.24), M.oxide, r, bevel=0.012); cyl(0.13, 0.10, (0, 0, 0.28), b, r, n=28, bevel=0.015); hexnut(0, 0, 0.35, 0.07, M.steel, r, 12); torus(0.17, 0.055, (0, 0.86, 0.05), M.oxide, r, n=32, seg=10); torus(0.12, 0.035, (0, -0.78, 0.05), M.oxide, r, n=28, seg=8)
def shell(r):
    """Fixed round for the deck gun: brass case, steel nose, driving band."""
    b = brass('ui_brass7', 0.5, 0.35, 1.5); lathe([(0.001, -1.20), (0.36, -1.20), (0.36, -1.12), (0.31, -1.10), (0.31, -1.05), (0.345, -1.02), (0.335, 0.20), (0.27, 0.42), (0.27, 0.50)], b, r, axis='Z', rot=(-86, 0, 0), n=56); m = grit.paint('ui_nose', '#5C5F58', fail=0.5, rust=0.3, soot=0.4, metal=0.5, rough=0.5, scale=1.6)
    lathe([(0.262, 0.48), (0.262, 0.70), (0.235, 0.92), (0.17, 1.14), (0.09, 1.28), (0.06, 1.32), (0.001, 1.33)], m, r, axis='Z', rot=(-86, 0, 0), n=56); torus(0.265, 0.014, (0, 0.58, 0), M.copper, r, rot=(-86, 0, 0), n=56, seg=6)
    cyl(0.10, 0.02, (0, 0, 0), b, r) if False else None
def bend(pts, n=7):
    """Catmull-Rom through the points, so profiles and wires read as turned and bent metal instead of facets."""
    P = [pts[0]] + list(pts) + [pts[-1]]; o = []
    for i in range(1, len(P) - 2):
        for k in range(n): t = k / n; o.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(P[i - 1], P[i], P[i + 1], P[i + 2])))
    return o + [tuple(pts[-1])]

def lantern_big(r, lit=True):
    """Storm lantern, hung by its bail. The flame and its light are painted on afterwards (art-src/ui-sea/pack.py)."""
    m = grit.paint('ui_lant', '#6B4A34', fail=0.6, rust=0.7, soot=0.6, metal=0.2, rough=0.6, scale=1.6, dent=0.8); gl = simple('lampglass', '#C98F4A' if lit else '#5F6A66', rough=0.2, emit=0.55 if lit else 0.0)
    lathe([(0.001, -1.0), (0.48, -1.0), (0.52, -0.94), (0.52, -0.66), (0.40, -0.56), (0.30, -0.52), (0.30, -0.46), (0.001, -0.46)], m, r, axis='Z', rot=(-86, 0, 0), n=48); lathe(bend([(0.26, -0.46), (0.37, -0.28), (0.415, -0.02), (0.36, 0.24), (0.22, 0.44)]), gl, r, axis='Z', rot=(-86, 0, 0), n=40, cap=False)
    lathe([(0.24, 0.42), (0.34, 0.46), (0.34, 0.54), (0.22, 0.64), (0.20, 0.80), (0.26, 0.84), (0.12, 0.94), (0.001, 0.95)], m, r, axis='Z', rot=(-86, 0, 0), n=40)
    for sd in (-1, 1): tube(bend([(sd * 0.50, -0.78, 0), (sd * 0.58, -0.4, 0), (sd * 0.56, 0.3, 0), (sd * 0.34, 0.62, 0)]), 0.042, m, r)
    for a in (-35, 0, 35): x = 0.43 * math.sin(D(a)); tube([(x * .72, -0.46, 0.43 * math.cos(D(a)) * .72), (x, -0.05, 0.43 * math.cos(D(a))), (x * .6, 0.42, 0.43 * math.cos(D(a)) * .6)], 0.012, M.steel, r)
    if lit: ball(0.10, (0, -0.14, 0.45), simple('flame', '#FFF3C4', emit=1.0), r, scale=(0.75, 1.9, 0.3), n=20); ball(0.22, (0, -0.10, 0.40), simple('flame2', '#FFC873', emit=0.85), r, scale=(0.9, 1.5, 0.2), n=20)
    tube(bend([(-0.52, 0.30, 0.0), (-0.50, 0.90, 0.0), (-0.27, 1.24, 0), (0.0, 1.34, 0), (0.27, 1.24, 0), (0.50, 0.90, 0.0), (0.52, 0.30, 0.0)]), 0.018, M.steel, r)

def bottle(r, cork=True, note=True, note_out=False):
    """Salt-scoured bottle lying on its side, neck to the right. The glass is rendered see-through."""
    g = _Nodes('ui_bottle'); s = bpy.context.scene; s.cycles.film_transparent_glass = True; s.cycles.max_bounces = 10; s.cycles.transmission_bounces = 10
    if 'Transmission Weight' in g.bsdf.inputs: g.bsdf.inputs['Transmission Weight'].default_value = 1.0
    n = g.noise(g.new('TexCoord').outputs['Object'], 5, 8, 0.7); g.bsdf.inputs['Base Color'].default_value = srgb('#C4DFD0'); g.put(g.bsdf.inputs['Roughness'], g.ramp(n, 0.35, 0.7, 0.05, 0.5)); g.bsdf.inputs['IOR'].default_value = 1.18
    prof = [(0.001, -1.35), (0.30, -1.36), (0.40, -1.32), (0.43, -1.22), (0.43, 0.30), (0.40, 0.48), (0.28, 0.70), (0.17, 0.86), (0.150, 1.22), (0.185, 1.24), (0.185, 1.33), (0.145, 1.35)]
    lathe(prof, g.m, r, axis='Z', rot=(0, 90, 0), n=64, cap=False)
    crust = grit.paint('ui_crust', '#A79F8A', fail=0, rust=0, soot=0.5, salt=1, rough=1, scale=3)
    for i in range(46): x = RNG.uniform(-1.3, 0.5); a = RNG.uniform(-2.6, -0.3); ball(RNG.uniform(0.012, 0.04), (x, 0.43 * math.sin(a), 0.43 * math.cos(a)), crust, r, scale=(1, 1, 0.5), n=8)
    if note: p = grit.paint('ui_note', '#E6D5AC', fail=0, rust=0, soot=0.35, rough=1, scale=3); o = lathe([(0.17, -1.0), (0.18, 0.18)], p, r, axis='Z', rot=(0, 90, 0), loc=((0.95 if note_out else 0), -0.12 if not note_out else 0, 0), n=40, cap=False); lathe([(0.13, -0.98), (0.14, 0.20)], p, r, axis='Z', rot=(0, 90, 0), loc=((0.95 if note_out else 0), -0.12 if not note_out else 0, 0), n=40, cap=False); torus(0.185, 0.018, ((0.95 if note_out else 0) - 0.4, -0.12 if not note_out else 0, 0), manila(), r, rot=(0, 90, 0), n=30, seg=6)
    if cork: c = grit.paint('ui_cork', '#8A6440', fail=0, rust=0, soot=0.5, rough=1, scale=8, dent=0.6); o = cyl(0.145, 0.34, (1.36, 0, 0), c, r, 'X', n=28, bevel=0.02, r2=0.16); dent(o, 0.02, 6, 1, 2)
def cork(r): c = grit.paint('ui_cork', '#8A6440', fail=0, rust=0, soot=0.5, rough=1, scale=8, dent=0.6); o = cyl(0.40, 0.95, (0, 0, 0), c, r, 'X', n=40, bevel=0.05, r2=0.44); dent(o, 0.03, 5, 1, 2)

def gull2(r, flap=0.0):
    """Herring gull from above, facing +X, with separate flight feathers and a white trailing edge. flap -1..1."""
    g = _Nodes('gw2'); at = g.new('Attribute'); at.attribute_name = 'uvw'; sep = g.new('SeparateXYZ', at.outputs['Vector']); u, v = sep.outputs[0], sep.outputs[1]
    n = g.noise(at.outputs['Vector'], 14, 6, 0.7); col = g.mix(g.ramp(n, 0.3, 0.7), srgb('#8B9297'), srgb('#A9AEB0')); col = g.mix(g.ramp(v, 0.86, 0.92), col, srgb('#E6E2D6')); col = g.mix(g.ramp(v, 0.07, 0.02), col, srgb('#D8D5CB')); col = g.mix(g.ramp(u, 0.77, 0.83), col, srgb('#1D1F22')); spot = g.math('MULTIPLY', g.ramp(u, 0.945, 0.955), g.ramp(u, 0.985, 0.975)); col = g.mix(spot, col, srgb('#E9E6DB'))
    cov = g.math('MULTIPLY', g.ramp(v, 0.42, 0.46), g.ramp(v, 0.54, 0.48)); col = g.mix(g.math('MULTIPLY', cov, 0.35), col, srgb('#50565B')); g.put(g.bsdf.inputs['Base Color'], col); g.bsdf.inputs['Roughness'].default_value = 0.9; wm = g.m
    body = grit.paint('gb2', '#DEDACF', fail=0, rust=0, soot=0.22, rough=0.95, dent=0.1, scale=5); back = grit.paint('gbk', '#9AA0A3', fail=0, rust=0, soot=0.2, rough=0.95, dent=0.1, scale=5); bill = grit.paint('gk2', '#C08A2E', fail=0, rust=0, soot=0.15, scale=5)
    ball(0.155, (0.02, 0, 0), body, r, scale=(2.6, 1.0, 0.85), n=28); ball(0.150, (-0.06, 0, 0.035), back, r, scale=(1.9, 0.92, 0.80), n=24); ball(0.098, (0.42, 0, 0.04), body, r, scale=(1.35, 0.95, 1.0), n=22); cyl(0.030, 0.17, (0.60, 0, 0.03), bill, r, 'X', n=10, r2=0.006)
    for sd in (-1, 1): ball(0.014, (0.485, sd * 0.072, 0.08), M.ink, r, n=8)
    a1, a2 = 24 * flap + 6, 34 * (flap - 0.35 * (1 - abs(flap))) - 4; el = 0.42; span = 1.45
    def at_(t):
        L = span * t; z = math.sin(D(a1)) * min(L, span * el) + math.sin(D(a2)) * max(0, L - span * el); y = math.cos(D(a1)) * min(L, span * el) + math.cos(D(a2)) * max(0, L - span * el); return 0.20 + 0.24 * math.sin(min(1, t / 0.5) * math.pi / 2) - 0.66 * max(0, t - 0.45) ** 1.35, 0.07 + y, z
    F = 30
    for sd in (-1, 1):
        for i in range(F):      # each feather is its own overlapping blade, longest at the wrist
            t0, t1 = i / F, min(1, (i + 1.35) / F); lead, y0, z0 = at_(t0); lead1, y1, z1 = at_(t1); t = (i + .5) / F; ch = 0.37 * (1 - 0.16 * t) * (1 - t ** 7) + 0.02 + RNG.uniform(-.008, .008); sweep_ = max(0, t - 0.5) * 0.34; V, Fc, UV = [], [], []
            for j in range(9): q = j / 8; w = 1 if q < 0.8 else 1 - ((q - 0.8) / 0.2) ** 2 * 0.45; ym = (y0 + y1) / 2; hw = (y1 - y0) / 2 * w; zz = (z0 + z1) / 2 + 0.05 * math.sin(q * math.pi) * (1 - t * .6) + 0.02 + (i % 2) * 0.0016 + t * .004; V += [(lead - ch * q, sd * (ym - hw + sweep_ * q * q * .5), zz), ((lead1 - ch * q), sd * (ym + hw + sweep_ * q * q * .5), zz + 0.010)]; UV += [(t0, q, 0), (t1, q, 0)]
            for j in range(8): b_ = j * 2; Fc.append((b_, b_ + 1, b_ + 3, b_ + 2) if sd > 0 else (b_, b_ + 2, b_ + 3, b_ + 1))
            o = mesh(V, Fc, wm, r); a_ = o.data.attributes.new('uvw', 'FLOAT_VECTOR', 'POINT'); a_.data.foreach_set('vector', [c for p in UV for c in p])
    for i in range(9): a = D(-20 + 40 * i / 8); R = 0.37; y = 0.05 * (i / 4 - 1); pl = [(-0.30, y - .022, 0.0 + i * .001), (-0.30, y + .022, 0.0 + i * .001), (-0.30 - R * math.cos(a), R * math.sin(a) + .030, 0.004), (-0.31 - R * math.cos(a), R * math.sin(a) - .030, 0.0)]; mesh(pl, [(0, 1, 2, 3)], body, r)

def main():
    a = k.args(); uo.OUT['dir'] = os.path.abspath(a[0]); want = a[1:]; jobs = dict(
        porthole=(porthole, {}, 2.3, 2.2, 960), rope=(rope_long, {}, 18.0, 0.62, 2048), hawser=(rope_long, dict(tar=True), 18.0, 0.62, 2048), tally1=(tally, dict(txt='1'), 2.1, 2.1, 128),
        cleat=(cleat, {}, 3.9, 1.7, 640), cleat_rope=(cleat, dict(rope=True), 3.9, 1.7, 640), lead=(lead, {}, 0.9, 2.8, 160), knot=(knot, {}, 3.0, 1.5, 320), hook=(hook, {}, 1.5, 2.2, 240), ring=(ring, {}, 2.0, 2.0, 200), block=(block, {}, 1.4, 2.3, 220), shell=(shell, {}, 0.86, 2.7, 110), lantern=(lantern_big, {}, 1.4, 2.6, 300), lantern_off=(lantern_big, dict(lit=False), 1.4, 2.6, 300),
        bottle=(bottle, {}, 3.1, 1.06, 620), bottle_open=(bottle, dict(cork=False, note_out=True), 3.1, 1.06, 620), bottle_empty=(bottle, dict(cork=False, note=False), 3.1, 1.06, 620), cork=(cork, {}, 1.2, 1.0, 120),
        bell=(bell, {}, 1.9, 1.9, 520), buoy=(buoy, {}, 2.0, 2.6, 420), float_net=(float_net, {}, 2.2, 2.2, 300), **{f'gull{i}': (gull2, dict(flap=math.cos(i / 8 * 2 * math.pi)), 1.6, 3.2, 150) for i in range(8)})
    off = dict(bell=(0, .48), buoy=(0, .5), rope=(9, 0), hawser=(9, 0), lead=(0, -0.12), hook=(0, 0.30), shell=(0, 0.06), block=(0, 0.06), lantern=(0, 0.18), lantern_off=(0, 0.18), cleat=(0, 0), cleat_rope=(0, 0), **{f'gull{i}': (0.0, 0) for i in range(8)})
    for n, (fn, kw, w, h, px) in jobs.items():
        if want and n not in want: continue
        r = studio(); RNG.seed(11); fn(r, **kw); c = off.get(n, (0, 0)); shot(n, w, h, px, r, cx=c[0], cy=c[1])
if __name__ == '__main__': main()
