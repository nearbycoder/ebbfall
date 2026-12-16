"""Interface objects: real things rendered face-on with the game's light and grime, cut out on transparency.

blender -b --python-exit-code 1 --python art-src/blender/ui_objects.py -- <outdir> [names]

Objects lie in the XY plane facing +Z (toward the viewer). 1 unit = the object's own radius or so; `shot` sets the framing.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gritkit import *
from rigs_kit import _Nodes
import grit
OUT = {}
def studio(samples=96):
    """Face-on camera, the game's sun, plus a dim warm card and a cold card so bare metal has something to reflect."""
    k.reset(samples); s = bpy.context.scene; s.camera.rotation_euler = (0, 0, 0)
    for loc, e, c, sz in (((-5, 4, 6), 120, (1, .86, .66), 5), ((6, -5, 5), 70, (.55, .72, 1), 6)):
        l = bpy.data.lights.new('card', 'AREA'); l.energy = e; l.color = c; l.size = sz; o = bpy.data.objects.new('card', l); s.collection.objects.link(o); o.location = loc; o.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return root('ui')
def shot(name, w, h, px, r, cx=0, cy=0, sat=0.9, con=1.0, finish=True):
    s = bpy.context.scene; s.render.resolution_x = round(px * 2); s.render.resolution_y = round(px * 2 * h / w); s.render.pixel_aspect_x = s.render.pixel_aspect_y = 1; c = s.camera; c.data.sensor_fit = 'HORIZONTAL'; c.data.ortho_scale = w; c.location = (cx, cy, 60)
    settle(r) if finish else None; a = k._render(); a = k.bleed(k.downscale(a, 2)); k.save_png(grit.grade(a, sat, con), f"{OUT['dir']}/{name}.png")

def brass(name='ui_brass', tarnish=0.8, green=0.75, scale=1.0, metal=0.75):
    """Salt-air brass: rubbed bright on edges, brown elsewhere, verdigris in the corners and weeping from them."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    g = _Nodes(name); tc = g.new('TexCoord'); P = tc.outputs['Object']; geo = g.new('NewGeometry'); mid, fine, grain = g.noise(P, 3.2 * scale, 8, 0.7), g.noise(P, 11 * scale, 8, 0.75), g.noise(P, 48 * scale, 4, 0.7)
    ao = g.new('AmbientOcclusion', samples=8); ao.inputs['Distance'].default_value = 0.16; cav = g.ramp(ao.outputs['AO'], 0.95, 0.45); bev = g.new('Bevel', samples=8); bev.inputs['Radius'].default_value = 0.03; edge = g.ramp(g.new('VectorMath', bev.outputs[0], geo.outputs['True Normal'], operation='DOT_PRODUCT').outputs['Value'], 0.998, 0.90)
    col = g.mix(g.ramp(mid, 0.34, 0.66), srgb('#7A5C33'), srgb('#3B2C1D')); col = g.mix(g.math('MULTIPLY', g.ramp(fine, 0.45, 0.62), tarnish), col, srgb('#2C2117')); col = g.mix(g.math('MULTIPLY', edge, 0.85), col, srgb('#B38A4E'))
    gr = g.math('MULTIPLY', g.math('MAXIMUM', g.math('MULTIPLY', cav, g.ramp(fine, 0.34, 0.56)), g.ramp(mid, 0.60, 0.67)), green); vg = g.mix(g.ramp(grain, 0.4, 0.62), srgb('#3F6A5E'), srgb('#86A893')); col = g.mix(gr, col, vg); col = g.mix(g.math('MULTIPLY', g.ramp(grain, 0.62, 0.72), 0.35), col, srgb('#C9BDA4'))
    g.put(g.bsdf.inputs['Base Color'], col); g.put(g.bsdf.inputs['Metallic'], g.math('MULTIPLY', g.math('SUBTRACT', 1.0, gr, True), metal)); g.put(g.bsdf.inputs['Roughness'], g.math('ADD', g.ramp(fine, 0.3, 0.7, 0.30, 0.55), g.math('MULTIPLY', gr, 0.4), True))
    b = g.new('Bump'); b.inputs['Strength'].default_value = 0.5; b.inputs['Distance'].default_value = 0.03; g.put(b.inputs['Height'], g.math('ADD', g.math('MULTIPLY', mid, 0.8), g.math('ADD', g.math('MULTIPLY', grain, 0.25), g.math('MULTIPLY', gr, 0.4)))); g.put(g.bsdf.inputs['Normal'], b.outputs[0]); return g.m
def hexnut(x, y, z, r, m, p, a=0): return cyl(r, r * 0.9, (x, y, z), m, p, rot=(0, 0, a), n=6, bevel=r * 0.12)
def wingnut(x, y, z, p, m, a=0, s=1.0):
    g = root('wn'); g.parent = p; g.location = (x, y, z); g.rotation_euler = (0, 0, D(a)); g.scale = (s,) * 3; cyl(0.055, 0.12, (0, 0, 0.02), m, g, n=18, bevel=0.012)
    for sd in (-1, 1): o = box((0.15, 0.035, 0.11), (sd * 0.10, 0, 0.07), m, g, rot=(0, sd * -24, 0), bevel=0.016, taper=(0.7, 0.8))
    cyl(0.026, 0.10, (0, 0, 0.11), M.steel, g, n=14, bevel=0.006)

def porthole(r, R=1.0):
    """Deadlight frame with a clear centre (the glass and the water are drawn live behind it)."""
    b = brass(); o = lathe([(0.735, 0.0), (0.735, 0.12), (0.755, 0.15), (0.80, 0.155), (0.83, 0.12), (0.845, 0.085), (0.985, 0.075), (1.005, 0.055), (1.005, 0.0)], b, r, n=96, cap=False); dent(o, 0.010, 1.6, 1, 3)
    torus(0.742, 0.020, (0, 0, 0.085), M.rubber, r, n=72, seg=8)
    for i in range(12):
        a = D(i * 30 + 15); x, y = 0.918 * math.cos(a), 0.918 * math.sin(a); cyl(0.046, 0.016, (x, y, 0.088), M.steel if i in (2, 7) else b, r, n=20, bevel=0.004)
        if i != 9: hexnut(x, y, 0.108, 0.034, M.oxide if i in (2, 5, 7) else b, r, RNG.uniform(0, 60))
    for sd in (-1, 1): box((0.16, 0.075, 0.10), (-0.98, sd * 0.10, 0.07), b, r, bevel=0.02)            # hinge
    cyl(0.035, 0.36, (-1.03, 0, 0.10), M.steel, r, 'Y', n=18, bevel=0.006); box((0.17, 0.085, 0.08), (-0.955, 0, 0.12), b, r, bevel=0.02)
    for a in (38, -38): x, y = 0.965 * math.cos(D(a)), 0.965 * math.sin(D(a)); o = box((0.17, 0.085, 0.10), (x, y, 0.07), b, r, rot=(0, 0, a), bevel=0.018); wingnut(x * 1.0, y * 1.0, 0.15, r, b, a + 70)
def float_net(r):
    """Tarred diamond-mesh net round a glass fishing float, pole tipped up; the glass itself is drawn live."""
    m = grit.paint('ui_tar', '#4A3C28', fail=0, rust=0, soot=0.7, rough=0.95, scale=3); tip = Matrix.Rotation(D(-62), 3, 'X'); knots = []
    for j in range(6):
        for tw in (-1, 1):
            run = []
            for i in range(41):
                t = i / 40; lat = D(80 - 160 * t); lon = D(j * 60 + tw * 180 * t + RNG.uniform(-1.2, 1.2)); q = tip @ Vector((math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)))
                if q.z > 0.02: run.append(tuple(q * 1.02))
                elif len(run) > 2: tag(tube(run, 0.036, m, r), True); run = []
                else: run = []
            if len(run) > 2: tag(tube(run, 0.036, m, r), True)
    for j in range(6):
        for kn in range(1, 6): t = kn / 6; lat = D(80 - 160 * t); lon = D(j * 60 + 180 * t); q = tip @ Vector((math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat))); ball(0.078, tuple(q * 1.03), m, r, n=10) if q.z > 0.05 else None
    q = tip @ Vector((0, 0, 1)); o = torus(0.17, 0.045, tuple(q * 1.0), m, r, n=24, seg=8); o.rotation_euler = q.to_track_quat('Z', 'Y').to_euler(); cable([tuple(q * 1.04), (0.02, 1.06, 0.45), (0.0, 1.22, 0.30)], 0.045, m, r)
def gull(r, flap=0.0):
    """Herring-gull shape from above, facing +X. flap -1..1."""
    import bmesh
    def feather(name, stops, bars):
        if name in bpy.data.materials: return bpy.data.materials[name]
        g = _Nodes(name); at = g.new('Attribute'); at.attribute_name = 'uvw'; sep = g.new('SeparateXYZ', at.outputs['Vector']); u, v = sep.outputs[0], sep.outputs[1]; col = srgb(stops[0][1])
        for pos, c in stops[1:]: col = g.mix(g.ramp(u, pos - 0.035, pos + 0.035), col, srgb(c))
        w = g.new('TexWave'); w.inputs['Scale'].default_value = bars; w.inputs['Distortion'].default_value = 1.2; g.put(w.inputs['Vector'], g.new('CombineXYZ', u, g.math('MULTIPLY', v, 0.15), 0.0).outputs[0]); col = g.mix(g.math('MULTIPLY', g.ramp(w.outputs[1], 0.45, 0.1), 0.45), col, srgb('#3A3D40')); col = g.mix(g.math('MULTIPLY', g.ramp(g.noise(at.outputs['Vector'], 9, 6, 0.7), 0.45, 0.7), 0.35), col, srgb('#6D675C')); g.put(g.bsdf.inputs['Base Color'], col); g.bsdf.inputs['Roughness'].default_value = 0.9; return g.m
    wm = feather('gw', [(0, '#8C9296'), (0.74, '#70767B'), (0.80, '#1B1D20'), (0.965, '#C9C6BD')], 7.5); body = grit.paint('gb', '#CFCABD', fail=0, rust=0, soot=0.35, rough=0.95, dent=0.1, scale=5); bill = grit.paint('gk', '#A97B2E', fail=0, rust=0, soot=0.2, scale=5)
    loft([(x, 0, z, a, b) for x, z, a, b in ((-0.52, 0, 0.02, 0.02), (-0.40, 0, 0.09, 0.07), (-0.1, 0, 0.17, 0.14), (0.16, 0.01, 0.16, 0.15), (0.34, 0.03, 0.10, 0.11), (0.46, 0.04, 0.095, 0.10), (0.55, 0.04, 0.05, 0.06), (0.58, 0.04, 0.01, 0.01))], body, r) if False else None
    ball(0.16, (0.02, 0, 0), body, r, scale=(2.5, 1.0, 0.85), n=24); ball(0.095, (0.42, 0, 0.04), body, r, scale=(1.3, 0.95, 1.0), n=18); cyl(0.030, 0.17, (0.585, 0, 0.03), bill, r, 'X', n=10, r2=0.006)
    for sd in (-1, 1): ball(0.014, (0.475, sd * 0.072, 0.07), M.ink, r, n=8)
    N, K_ = 34, 12
    for sd in (-1, 1):
        v, f, uv = [], [], []; a1, a2 = 24 * flap + 6, 34 * (flap - 0.35 * (1 - abs(flap))) - 4
        for i in range(N + 1):
            t = i / N; L = 1.42 * t; el = 0.42; z = math.sin(D(a1)) * 1.42 * min(t, el) + math.sin(D(a2)) * 1.42 * max(0, t - el); y = math.cos(D(a1)) * 1.42 * min(t, el) + math.cos(D(a2)) * 1.42 * max(0, t - el); lead = 0.22 + 0.22 * math.sin(min(1, t / 0.5) * math.pi / 2) - 0.62 * max(0, t - 0.45) ** 1.35; ch = 0.40 * (1 - 0.25 * t) * (1 - t ** 5) + 0.012; notch = 0.05 * max(0, (t - 0.55) / 0.45) * (0.5 + 0.5 * math.cos(t * 9 * 2 * math.pi)) + 0.016 * (0.5 + 0.5 * math.cos(t * 24 * 2 * math.pi))
            for j in range(K_ + 1): q = j / K_; v.append((lead - (ch - notch) * q, sd * (0.07 + y), z + 0.05 * math.sin(q * math.pi) * (1 - t * 0.6) + 0.02)); uv.append((t, q, 0))
        for i in range(N):
            for j in range(K_): a = i * (K_ + 1) + j; f.append((a, a + 1, a + K_ + 2, a + K_ + 1) if sd < 0 else (a, a + K_ + 1, a + K_ + 2, a + 1))
        o = mesh(v, f, wm, r); at = o.data.attributes.new('uvw', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', [c for p in uv for c in p])
    v, f, uv = [], [], []
    for i in range(13): a = D(-24 + 48 * i / 12); R = 0.36 + 0.014 * math.cos(i * 2.1); v += [(-0.34, 0.05 * (i / 6 - 1), 0.01), (-0.34 - R * math.cos(a), R * math.sin(a), 0.0)]; uv += [(0.0, 0, 0), (0.0, 1, 0)]
    for i in range(12): f.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    o = mesh(v, f, body, r)
def rope(r, pitch=1.0, n=3):
    m = grit.paint('ui_rope', '#7C6848', fail=0, rust=0, soot=0.65, rough=1.0, scale=4, dent=0.3)
    for s in range(3):
        for f in range(7):         # each strand is a bundle of yarns
            fa = f * 2 * math.pi / 7; pts = []
            for i in range(-6, n * 24 + 7):
                t = i / 24; a = 2 * math.pi * (t + s / 3); c = Vector((0, math.cos(a), math.sin(a))) * 0.135; b1 = Vector((0, math.cos(a), math.sin(a))); b2 = Vector((0, -math.sin(a), math.cos(a))); fa2 = fa + t * 5.0; pts.append(Vector((t * pitch, 0, 0)) + c + (b1 * math.cos(fa2) + b2 * math.sin(fa2)) * 0.082)
            tube([tuple(p) for p in pts], 0.048, m, r)
    for i in range(70): x = RNG.uniform(0, n); a = RNG.uniform(0, 6.28); p = Vector((x, math.cos(a) * 0.25, math.sin(a) * 0.25)); tube([tuple(p), tuple(p + Vector((RNG.uniform(.05, .16), math.cos(a) * .05 + RNG.uniform(-.03, .03), math.sin(a) * .05))), tuple(p + Vector((RNG.uniform(.1, .26), math.cos(a) * .11 + RNG.uniform(-.05, .05), .05)))], 0.006, m, r)
def link(r, edge=False, cut=False):
    """Ship's stud-link chain, cobalt paint nearly gone."""
    m = grit.paint('ui_chain', '#3C4A70', fail=0.95, rust=0.75, soot=0.6, metal=0.3, rough=0.6, scale=1.6); path = []
    for i in range(48): a = i / 48 * 2 * math.pi; x = math.copysign(0.42, math.cos(a)) + 0.40 * math.cos(a); path.append(Vector((x, 0.40 * math.sin(a), 0)))
    if cut: path = path[7:] + path[:4]
    else: path = path + [path[0]]
    q = Matrix.Rotation(D(90 if edge else 0), 3, 'X'); o = tube([tuple(q @ p) for p in path], 0.155, m, r); dent_ = None
    if not edge and not cut: cyl(0.10, 0.70, (0, 0, 0), m, r, 'Y', n=20, bevel=0.02)
    torus(0.158, 0.02, (-0.1, 0.40, 0) if not edge else (-0.1, 0, 0.40), m, r, 'X', n=20, seg=6)
def tally(r, txt):
    """Stamped brass disc on a wire."""
    b = brass('ui_brass2', 0.4, 0.4, 1.6); o = lathe([(0.001, 0.05), (0.80, 0.05), (0.86, 0.075), (0.95, 0.075), (1.0, 0.045), (1.0, 0.0)], b, r, n=64); dent(o, 0.02, 1.8, 1, 5); stencil(txt, 1.35, (0, -0.02, 0.058), M.ink, r, bold=0.03)
def bell(r):
    """Ship's bell, side on."""
    b = brass('ui_brass3', 0.8, 0.7, 1.0); prof = [(0.001, 1.02), (0.16, 1.02), (0.34, 0.98), (0.42, 0.86), (0.46, 0.60), (0.52, 0.30), (0.64, 0.10), (0.78, 0.0), (0.80, -0.04), (0.76, -0.07), (0.70, -0.02)]; o = lathe([(x, z) for x, z in prof], b, r, axis='Z', rot=(-82, 0, 0), n=72, cap=False)
    for z, rr in ((0.66, 0.462), (0.60, 0.468), (0.14, 0.625)): torus(rr, 0.014, (0, z * math.sin(D(82)), z * math.cos(D(82))), b, r, rot=(-82, 0, 0), n=64, seg=6)
    ball(0.13, (0, -0.16, 0.0), M.dark, r); cyl(0.04, 0.3, (0, 0.0, 0), M.dark, r, 'Y'); torus(0.12, 0.045, (0, 1.14, 0.14), b, r, n=24, seg=8)
def buoy(r):
    """Bell buoy, side on: rusted can, cage, bell, lamp."""
    m = M.rust2; lathe([(0.001, -0.62), (0.45, -0.60), (0.78, -0.30), (0.80, 0.0), (0.74, 0.06), (0.30, 0.10)], m, r, axis='Z', rot=(-86, 0, 0), n=48); torus(0.80, 0.05, (0, -0.1, 0), M.rubber, r, rot=(-86, 0, 0), n=48, seg=8)
    for a in (20, 110, 200, 290): x, z = math.cos(D(a)), math.sin(D(a)); tube([(x * 0.55, 0.06, z * 0.55), (x * 0.22, 1.35, z * 0.22)], 0.035, M.steel, r)
    for y, q in ((0.55, 0.42), (0.95, 0.32), (1.35, 0.23)): torus(q, 0.028, (0, y, 0), M.steel, r, rot=(-90, 0, 0), n=32, seg=6)
    lathe([(0.02, 0.30), (0.10, 0.29), (0.14, 0.16), (0.20, 0.02), (0.21, 0.0)], brass('ui_brass4'), r, (0, 0.62, 0), axis='Z', rot=(-88, 0, 0), n=32, cap=False); cyl(0.10, 0.20, (0, 1.48, 0), M.lens, r, 'Y'); cyl(0.13, 0.05, (0, 1.60, 0), M.dark, r, 'Y')
def main():
    a = k.args(); OUT['dir'] = os.path.abspath(a[0]); want = a[1:]; jobs = dict(
        porthole=(porthole, {}, 2.3, 2.2, 760), float_net=(float_net, {}, 2.2, 2.2, 260), rope=(rope, {}, 3.0, 0.62, 384), link=(link, {}, 2.2, 1.3, 260), link_edge=(link, dict(edge=True), 2.2, 0.6, 260), link_cut=(link, dict(cut=True), 2.2, 1.3, 260),
        tally2=(tally, dict(txt='2'), 2.1, 2.1, 128), tally3=(tally, dict(txt='3'), 2.1, 2.1, 128), tally4=(tally, dict(txt='4'), 2.1, 2.1, 128), bell=(bell, {}, 1.9, 1.9, 420), **{f'gull{i}': (gull, dict(flap=math.cos(i / 8 * 2 * math.pi)), 3.2, 3.2, 224) for i in range(8)}, buoy=(buoy, {}, 2.0, 2.6, 300))
    for n, (fn, kw, w, h, px) in jobs.items():
        if want and n not in want: continue
        r = studio(); RNG.seed(11); fn(r, **kw); shot(n, w, h, px, r, cx=1.5 if n == 'rope' else 0, cy=dict(bell=0.48, buoy=0.5).get(n, 0))
if __name__ == '__main__': main()
