"""Cordon Authority aircraft and emplacements (art direction v2): Notary, Summons, Toll gun, Tariff, Ledger.

Issued plant, long in the field. Everything is flat sheet on a frame: `Face` is one flat facet of a machine, `panel` bolts a thin, slightly dented plate on it,
so seams, rivets, missing covers and odd replacement panels come from the construction and not from a texture.

  blender -b --python-exit-code 1 --python art-src/blender/authority_static.py -- look <ids> [h=2,13,27 cell= lift= ppu= s=]      zoomed sheets in .work/auth-static
  ... -- export <ids> [s=40]   hull, shadow, turret and json through authority.py, then the rotor strip        ... -- rotor <ids>   the strip alone
  ... -- wreck <ids>           wreck image (own shadow and scorched ground baked in) and its json entry        ... -- lookwreck <ids>   the same, zoomed on silt
Each builder returns the dict authority.py describes. Use `export` here rather than authority.py for the two aircraft: the rotor strip is blurred differently.
"""
import sys, os, json, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gritkit import *
import gritkit, grit, rigs_kit as rk, ebbkit as k

OUT = os.path.join(k.ART, 'Units'); WORK = os.path.join(k.ROOT, '.work', 'auth-static'); IDS = ('notary', 'summons', 'tollgun', 'tariff', 'ledger')

# ---------------------------------------------------------------- surfaces
class Shop:
    """The shared worn paints, issued-plant grade: a little less rust and ground salt than Halyard gets, so big flats do not turn to speckle."""
    OVER = dict(enamel=dict(soot=0.5, rust=0.45, fail=0.38), enamel2=dict(soot=0.6, rust=0.45, fail=0.40), cobalt=dict(fail=0.48, rust=0.45), dark=dict(rust=0.30, fail=0.22), gunmetal=dict(rust=0.30, fail=0.25), steel=dict(rust=0.45, fail=0.35))
    def __init__(s, low): s.low = low; s.base = rk.M if low else rk.T
    def __getattr__(s, n):
        if n.startswith('_'): raise AttributeError(n)
        if n not in s.OVER: return getattr(s.base, n)
        c = dict(grit.LOW[n]); c.update(s.OVER[n]); return grit.paint('a_' + n + ('' if s.low else '_t'), c.pop('target'), salt=0.22 if s.low else 0, **c)
M, T = Shop(True), Shop(False)
def ink(name, color, hole=0.60):
    """Stencil and stripe paint: no thickness, no edge, flaking away to whatever is under it."""
    if 'ink_' + name in bpy.data.materials: return bpy.data.materials['ink_' + name]
    g = rk._Nodes('ink_' + name); P = g.new('NewGeometry').outputs['Position']; tc = g.new('TexCoord').outputs['Object']; sd = g.new('SeparateColor', g.new('ObjectInfo').outputs['Color']).outputs[1]; P = g.new('VectorMath', tc, g.new('CombineXYZ', g.math('MULTIPLY', sd, 41.0), g.math('MULTIPLY', sd, 23.0), 0.0).outputs[0], operation='ADD').outputs[0]
    a, b = g.noise(P, 9, 5, 0.7), g.noise(P, 34, 4, 0.7); col = g.mix(g.ramp(a, 0.3, 0.7), rk._scale(srgb(color), 0.62), srgb(color)); g.put(g.bsdf.inputs['Base Color'], col); g.bsdf.inputs['Roughness'].default_value = 0.85; g.put(g.bsdf.inputs['Alpha'], g.math('MULTIPLY', g.ramp(b, hole + 0.05, hole - 0.03), g.ramp(a, hole + 0.04, hole - 0.06))); return g.m
def white(): return ink('white', '#C3BAA6')
def black(): return ink('black', '#22262A')
def blue(): return ink('blue', '#37466F', 0.58)
def yellow(): return ink('yellow', '#A9863C', 0.57)
def motor(): return grit.paint('a_motor', '#2E3235', fail=0.12, rust=0.10, soot=0.4, salt=0, metal=0.5, rough=0.42, dent=0.1)
def bladep(): return grit.paint('a_blade', '#34383A', fail=0.14, rust=0.10, soot=0.5, salt=0, rough=0.55, dent=0.1, fade=0.2)
def issue(): return grit.paint('a_small', '#B3B6B2', fail=0.34, rust=0.35, soot=0.28, salt=0, rough=0.6, fade=0.2, bleach='#C2BFB4')
def issue_blue(): return grit.paint('a_smallblue', '#54648F', fail=0.40, rust=0.30, soot=0.25, salt=0, rough=0.6, fade=0.2, bleach='#7F8CAB')
def conc():
    """Poured concrete: broad tone, water marks down the sides, wet corners, rubbed arrises, blown silt. No speckle."""
    if 'a_conc' in bpy.data.materials: return bpy.data.materials['a_conc']
    g = rk._Nodes('a_conc'); tc = g.new('TexCoord'); sep = g.new('SeparateColor', g.new('ObjectInfo').outputs['Color']); geo = g.new('NewGeometry'); P = g.new('VectorMath', tc.outputs['Object'], g.new('CombineXYZ', g.math('MULTIPLY', sep.outputs[1], 37.0), g.math('MULTIPLY', sep.outputs[1], 71.0), 0.0).outputs[0], operation='ADD').outputs[0]; up = g.ramp(g.new('SeparateXYZ', geo.outputs['True Normal']).outputs[2], 0.45, 0.95); side = g.math('SUBTRACT', 1.0, up); pz = g.new('SeparateXYZ', geo.outputs['Position']).outputs[2]
    broad, mid, fine = g.noise(P, 1.1, 4, 0.55), g.noise(P, 4.0, 7, 0.66), g.noise(P, 42, 3, 0.6); ao = g.new('AmbientOcclusion', samples=6); ao.inputs['Distance'].default_value = 0.30; bev = g.new('Bevel', samples=4); bev.inputs['Radius'].default_value = 0.03; edge = g.ramp(g.new('VectorMath', bev.outputs[0], geo.outputs['True Normal'], operation='DOT_PRODUCT').outputs['Value'], 0.998, 0.94)
    col = g.mix(g.ramp(broad, 0.32, 0.68), srgb('#5E5B55'), srgb('#86837A')); tone = g.math('MULTIPLY', g.ramp(mid, 0.3, 0.7, 0.84, 1.10), g.math('MULTIPLY', g.ramp(fine, 0.3, 0.7, 0.93, 1.06), g.ramp(sep.outputs[0], 0, 1, 0.55, 1.45))); col = g.mix(1.0, col, g.new('CombineColor', tone, tone, tone).outputs[0], 'MULTIPLY')
    run = g.noise(g.new('VectorMath', P, (11, 11, 0.6), operation='MULTIPLY').outputs[0], 1.0, 4, 0.6); col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', g.ramp(run, 0.47, 0.64), side), 0.60), col, srgb('#34302A')); col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', g.ramp(run, 0.40, 0.30), side), 0.35), col, srgb('#A39E90'))
    col = g.mix(g.math('MULTIPLY', g.ramp(g.noise(P, 1.7, 6, 0.62), 0.56, 0.72), 0.55), col, srgb('#37322C')); col = g.mix(g.math('MULTIPLY', g.ramp(ao.outputs['AO'], 0.86, 0.35), 0.70), col, srgb('#24201B')); col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', edge, g.ramp(mid, 0.42, 0.56)), 0.55), col, srgb('#A7A296'))
    col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', up, g.ramp(g.noise(P, 1.5, 5, 0.6), 0.44, 0.62)), 0.42), col, srgb('#93836B')); col = g.mix(g.math('MULTIPLY', g.ramp(pz, 0.22, 0.0), 0.40), col, srgb('#93836B')); g.put(g.bsdf.inputs['Base Color'], col); g.bsdf.inputs['Roughness'].default_value = 0.94; g.bsdf.inputs['Specular IOR Level'].default_value = 0.25
    b = g.new('Bump'); b.inputs['Strength'].default_value = 0.5; b.inputs['Distance'].default_value = 0.05; g.put(b.inputs['Height'], g.math('ADD', g.math('MULTIPLY', mid, 0.6), g.math('MULTIPLY', fine, 0.18))); g.put(g.bsdf.inputs['Normal'], b.outputs[0]); return g.m
def alamp(): return simple('alamp', '#CFE4FF', emit=1.2)
def hot():
    """Carbon-arc white in the middle, cold blue at the rim, broken by the rings of the glass."""
    if 'a_hot' in bpy.data.materials: return bpy.data.materials['a_hot']
    g = rk._Nodes('a_hot'); c = g.new('SeparateXYZ', g.new('TexCoord').outputs['Object']).outputs; r = g.math('SQRT', g.math('ADD', g.math('MULTIPLY', c[0], c[0]), g.math('MULTIPLY', c[1], c[1]))); ring = g.ramp(g.math('SINE', g.math('MULTIPLY', r, 190.0)), -0.2, 0.9, 0.72, 1.0); g.bsdf.inputs['Base Color'].default_value = srgb('#AFC4DA'); g.bsdf.inputs['Roughness'].default_value = 0.15
    g.put(g.bsdf.inputs['Emission Color'], g.mix(g.ramp(r, 0.10, 0.27), srgb('#F6FAFF'), srgb('#8FB8EE'))); g.put(g.bsdf.inputs['Emission Strength'], g.math('MULTIPLY', g.ramp(r, 0.08, 0.28, 5.0, 0.95), ring)); return g.m
def dglass(): return grit.paint('g_dglass', '#1C2529', fail=0.0, rust=0.0, soot=0.25, salt=0, rough=0.20, dent=0.05, fade=0.0)
def burnt(): return grit.paint('g_burnt', '#211E1C', fail=0.35, rust=0.8, soot=1.0, salt=0, rough=0.85, metal=0.3, fade=0)
def sack(i=0): return grit.paint(f'g_sack{i}', ('#6E6957', '#625E50', '#7A7462')[i % 3], fail=0.0, rust=0.0, soot=0.42, salt=0.30, rough=1.0, dent=0.3, scale=0.9, fade=0.25)
def gtarp(s): return grit.paint('g_gtarp' + ('' if s.low else '_t'), '#5F6464', fail=0.0, rust=0.0, soot=0.6, salt=0.4 if s.low else 0, rough=0.95, dent=0.9)
def paper(): return grit.paint('g_tag', '#A39A80', fail=0.0, rust=0.0, soot=0.35, salt=0, rough=0.9, dent=0.0)
def brass(): return grit.paint('g_case', '#7E6532', fail=0.2, rust=0.3, soot=0.5, salt=0.3, rough=0.45, metal=0.7, dent=0)

def stain_mat(kind):
    """See-through grime, denser at the -X end of its quad and fading toward +X. soot: a widening plume. rust, oil: runs."""
    name = 'stain_' + kind
    if name in bpy.data.materials: return bpy.data.materials[name]
    g = rk._Nodes(name); tc = g.new('TexCoord'); c = g.new('SeparateXYZ', tc.outputs['Object']).outputs; sd = g.new('SeparateColor', g.new('ObjectInfo').outputs['Color']).outputs[1]; off = g.new('CombineXYZ', g.math('MULTIPLY', sd, 31.0), g.math('MULTIPLY', sd, 57.0), 0.0).outputs[0]
    P = g.new('VectorMath', tc.outputs['Object'], off, operation='ADD').outputs[0]; ay = g.math('ABSOLUTE', c[1])
    if kind == 'soot':
        wide = g.math('ADD', 0.16, g.math('MULTIPLY', g.math('ADD', c[0], 0.5), 0.30)); d = g.math('MULTIPLY', g.ramp(g.math('DIVIDE', ay, wide), 1.0, 0.1), g.ramp(c[0], 0.5, -0.30)); d = g.math('MULTIPLY', d, g.ramp(g.noise(P, 3.0, 5, 0.7), 0.30, 0.62, 0.45, 1.0)); top = 0.92; col = srgb('#0F0D0C')
    else:
        n = g.noise(g.new('VectorMath', P, (0.9, 13.0 if kind == 'rust' else 7.0, 1), operation='MULTIPLY').outputs[0], 1.0, 4, 0.6); d = g.math('MULTIPLY', g.ramp(n, 0.46, 0.62), g.ramp(c[0], 0.5, -0.45)); d = g.math('MULTIPLY', d, g.ramp(ay, 0.5, 0.40)); top = 0.72 if kind == 'rust' else 0.85; col = srgb('#43291B' if kind == 'rust' else '#14100C')
    d = g.math('MULTIPLY', g.math('MULTIPLY', d, g.ramp(c[0], -0.5, -0.46)), top); g.bsdf.inputs['Base Color'].default_value = col; g.bsdf.inputs['Roughness'].default_value = 0.35 if kind == 'oil' else 0.95; g.bsdf.inputs['Specular IOR Level'].default_value = 0.3; g.put(g.bsdf.inputs['Alpha'], d); return g.m

# ---------------------------------------------------------------- flat construction
class Face:
    """A flat facet: corners counter-clockwise seen from outside, a to b is its local X. Gives places and angles for plates, stencils and stains."""
    def __init__(s, *q): s.p = [Vector(c) for c in q]; a, b, c, d = s.p; s.o = (a + b + c + d) / 4; s.x = ((b - a) + (c - d)).normalized(); s.n = s.x.cross((d - a) + (c - b)).normalized(); s.y = s.n.cross(s.x); s.w = ((b - a).length + (c - d).length) / 2; s.h = ((d - a).length + (c - b).length) / 2; s.R = Matrix((s.x, s.y, s.n)).transposed()
    def at(s, x, y, z=0.0): return tuple(s.o + s.x * x + s.y * y + s.n * z)
    def rot(s, spin=0): return [math.degrees(a) for a in (s.R @ Matrix.Rotation(D(spin), 3, 'Z')).to_euler()]
    def text(s, t, size, x, y, m, parent, spin=0, z=0.017): o = tag(stencil(t, size, s.at(x, y, z), m, parent, rot=s.rot(spin), bold=0.002), True); o.visible_shadow = False; return o
    def stain(s, kind, x, y, L, W, parent, spin=0, z=0.018):
        """Starts at (x, y) and runs along local X turned by spin."""
        c, n = math.cos(D(spin)), math.sin(D(spin)); o = mesh([(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], [(0, 1, 2, 3)], stain_mat(kind), parent, s.at(x + c * L / 2, y + n * L / 2, z + RNG.uniform(0, 0.002)), s.rot(spin)); o.scale = (L, W, 1); o.visible_shadow = False; return tag(o, True)
    def flow(s, kind, p, d, L, W, parent, z=0.018):
        """Stain from a world point along a world direction, laid on this facet."""
        q = Vector(p) - s.o; d = Vector(d); return s.stain(kind, q.dot(s.x), q.dot(s.y), L, W, parent, math.degrees(math.atan2(d.dot(s.y), d.dot(s.x))), z)
    def paint(s, fn, w, h, m, parent, x=0, y=0, z=0.017, res=0.012, worn=0.12, spin=0):
        """Flaking paint: every little cell where fn(u, v) is true and the noise has not eaten it."""
        nx, ny = max(1, round(w / res)), max(1, round(h / res)); v, f = [], []; c, n = math.cos(D(spin)), math.sin(D(spin)); sd = RNG.random() * 40
        for i in range(nx):
            for j in range(ny):
                u, q = (i + 0.5) * w / nx - w / 2, (j + 0.5) * h / ny - h / 2
                if not fn(u, q) or mnoise.noise(Vector((u * 11, q * 11, sd))) + 0.6 * mnoise.noise(Vector((u * 31, q * 31, sd))) > worn: continue
                b = len(v); hx, hy = w / nx / 2, h / ny / 2
                for du, dq in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)): a, e = u + du, q + dq; v.append(s.at(x + a * c - e * n, y + a * n + e * c, z))
                f.append((b, b + 1, b + 2, b + 3))
        if not f: return None
        o = tag(mesh(v, f, m, parent), True); o.visible_shadow = False; return o
    def chevrons(s, w, h, parent, x=0, y=0, pitch=0.11, worn=0.10, spin=0, st=None): return s.paint(lambda u, v: ((u + abs(v)) / pitch) % 1 < 0.5 if h > 0.16 else ((u + v) / pitch) % 1 < 0.5, w, h, yellow(), parent, x, y, 0.0185, 0.010, worn, spin)
def flat(x, y, z, w, h, spin=0): c, n = math.cos(D(spin)), math.sin(D(spin)); return Face(*[(x + u * w / 2 * c - v * h / 2 * n, y + u * w / 2 * n + v * h / 2 * c, z) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
def studs(pts, m, parent, r=0.009, h=0.010):
    """Rivet heads on any slope: (place, normal)."""
    v, f = [], []; bv, bf = rk._lathe([(r, -h * 0.4), (r, h * 0.2), (r * 0.6, h * 0.7)], 6)
    for p, n in pts: R = Vector(n).to_track_quat('Z', 'Y').to_matrix(); b = len(v); v += [Vector(p) + R @ Vector(c) for c in bv]; f += [tuple(b + i for i in t) for t in bf]
    return mesh(v, f, m, parent) if v else None
def panel(q, m, parent, t=0.014, off=0.0, gap=0.004, rivets=0.10, amp=0.005, tint=None, rm=None, inset=0.024, cuts=3, bevel=0.004, r=0.0085):
    """One plate on a facet. Its own object, not turned, so rust and water run down it and not along it."""
    f = q if isinstance(q, Face) else Face(*q); P = []
    for i in range(4): p = f.p[i]; P.append(p + ((f.p[i - 1] - p).normalized() + (f.p[(i + 1) % 4] - p).normalized()) * gap - f.o)
    v = [p + f.n * off for p in P] + [p + f.n * (off + t) for p in P]; o = mesh(v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, parent, tuple(f.o), bevel=bevel); dent(o, amp, 2.6, cuts, RNG.random() * 50); tag(o, tint=RNG.uniform(0.40, 0.60) if tint is None else tint)
    if rivets:
        pts = []
        for i in range(4):
            a, b = P[i], P[(i + 1) % 4]; e = b - a; L = e.length
            if L < 0.06: continue
            e.normalize(); inn = f.n.cross(e); n = max(2, round((L - 2 * inset) / rivets) + 1); pts += [(f.o + a + e * (inset + (L - 2 * inset) * j / (n - 1)) + inn * inset + f.n * (off + t), f.n) for j in range(n if n == 2 else n - 1)]
        studs(pts, rm or m, parent, r=r)
    f.off = off + t; return f
def skin(sections, mf, parent, core, rivets=0.10, amp=0.005, t=0.014, shrink=0.985, ends=True, **kw):
    """Plate a faceted body along X. sections: (x, [(y, z)...]). mf(i, j) gives a material, (material, tint) or None for a missing plate. Returns the facets."""
    S = [[Vector((x, y, z)) for y, z in ring] for x, ring in sections]; n = len(S[0]); F = {}; mid = [sum(r, Vector()) / n for r in S]
    v = [m + (p - m) * shrink for r, m in zip(S, mid) for p in r]; f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(S) - 1) for j in range(n)] + [tuple(range(n)), tuple(range((len(S) - 1) * n, len(S) * n))]; o = mesh(v, f, core, parent); rk.bm_fix(o)
    for i in range(len(S) - 1):
        for j in range(n):
            q = (S[i][j], S[i + 1][j], S[i + 1][(j + 1) % n], S[i][(j + 1) % n]); fc = Face(*q)
            if (fc.o - (mid[i] + mid[i + 1]) / 2).dot(fc.n) < 0: fc = Face(q[1], q[0], q[3], q[2])
            if fc.y.z < -0.3 or (abs(fc.n.z) > 0.7 and fc.x.x < 0): fc = Face(*fc.p[2:], *fc.p[:2])          # local Y always points up a side, local X forward on a deck
            F[i, j] = fc; m = mf(i, j)
            if m is None: continue
            m, tint = m if isinstance(m, tuple) else (m, None); panel(fc, m, parent, t=t, rivets=rivets, amp=amp, tint=tint, **kw)
    return F
def slab(x0, x1, y0, y1, z0, z1, parent, mat_, splits=1, skip=(), rivets=0.10, amp=0.005, core=None, t=0.012, **kw):
    """Sheet-metal cabinet: five faces, long sides and top divided into `splits`. mat_(side, i) with side in top +y -y +x -x. Returns facets by (side, i)."""
    box((x1 - x0 - 0.01, y1 - y0 - 0.01, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 - 0.002), core or M.dark, parent, bevel=0); F = {}; xs = [x0 + (x1 - x0) * i / splits for i in range(splits + 1)]
    for i in range(splits): a, b = xs[i], xs[i + 1]; F['top', i] = Face((a, y0, z1), (b, y0, z1), (b, y1, z1), (a, y1, z1)); F['-y', i] = Face((a, y0, z0), (b, y0, z0), (b, y0, z1), (a, y0, z1)); F['+y', i] = Face((b, y1, z0), (a, y1, z0), (a, y1, z1), (b, y1, z1))
    F['+x', 0] = Face((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)); F['-x', 0] = Face((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1))
    for key, f in F.items():
        if key in skip: continue
        m = mat_(*key); m, tint = m if isinstance(m, tuple) else (m, None); panel(f, m, parent, t=t, rivets=rivets, amp=amp, tint=tint, **kw)
    return F
def group(parent, loc=(0, 0, 0), rot=(0, 0, 0)): g = root('g'); g.parent = parent; g.location = loc; g.rotation_euler = [D(a) for a in rot]; return g
def bars(items, m, parent, bevel=0.0):
    """Straight members as one object: (a, b, width, depth) or (a, b, width, depth, True) for angle iron."""
    out = []
    for it in items:
        a, b = Vector(it[0]), Vector(it[1]); d = b - a; R = d.to_track_quat('X', 'Z').to_matrix(); w, h = it[2], it[3]; c = (a + b) / 2
        if len(it) > 4: th = 0.007; out += [((d.length, w, th), tuple(c + R @ Vector((0, 0, -h / 2))), R), ((d.length, th, h), tuple(c + R @ Vector((0, w / 2, 0))), R)]
        else: out.append(((d.length, w, h), tuple(c), R))
    return many(out, m, parent, bevel=bevel)
def chute(pts, w, h, m, parent, pitch=0.026):
    """Segmented flexible ammunition chute."""
    p = [Vector(q) for q in smooth(pts, 10)]; out = []; acc = 0.0
    for a, b in zip(p, p[1:]):
        d = b - a; L = d.length
        while acc < L: R = d.to_track_quat('X', 'Z').to_matrix(); out.append(((pitch * 0.72, w, h), tuple(a + d * (acc / L)), R)); acc += pitch
        acc -= L
    return tag(many(out, m, parent, bevel=0.003), True)
def louvres(f, w, h, n, parent, x=0, y=0, m=None, spin=0, s=None):
    """Pressed ventilation slots on a facet."""
    s = s or M; R = f.R @ Matrix.Rotation(D(spin), 3, 'Z'); c, q = math.cos(D(spin)), math.sin(D(spin)); it, dk = [], []
    for i in range(n): v = -h / 2 + h * (i + 0.5) / n; p = f.at(x - v * q, y + v * c, 0.020); it.append(((w, h / n * 0.42, 0.012), p, R @ Matrix.Rotation(D(28), 3, 'X'))); dk.append(((w * 1.02, h / n * 0.42, 0.003), f.at(x - (v - h / n * 0.45) * q, y + (v - h / n * 0.45) * c, 0.0165), R))
    many(dk, s.gap, parent); many(it, m or s.steel, parent)
def caged(loc, parent, r=0.030, s=None, rot=(0, 0, 0)):
    """Bulkhead lamp in a wire guard, the one clean thing the Authority owns."""
    s = s or M; g = group(parent, loc, rot); cyl(r * 1.35, 0.018, (0, 0, 0.006), s.dark, g, bevel=0.004, n=14); b = ball(r, (0, 0, 0.014), alamp(), g, scale=(1, 1, 1.35), cut=0, n=14); tag(b, True)
    for a in (0, 60, 120): c, n = math.cos(D(a)) * r * 1.22, math.sin(D(a)) * r * 1.22; rod([(-c, -n, 0.01), (-c * 0.95, -n * 0.95, r * 1.0), (-c * 0.4, -n * 0.4, r * 1.6), (c * 0.4, n * 0.4, r * 1.6), (c * 0.95, n * 0.95, r * 1.0), (c, n, 0.01)], 0.0042, s.dark, g)
    tag(torus(r * 1.22, 0.0042, (0, 0, r * 0.85), s.dark, g, n=16, seg=5), True); return g
def conduit(pts, parent, r=0.011, s=None, m=None, clips=0.16, bend=3):
    """Galvanised pipe with saddle clips."""
    s = s or M; hose(pts, r, m or s.steel, parent, bend); p = [Vector(q) for q in pts]; it = []
    for a, b in zip(p, p[1:]):
        d = b - a; n = int(d.length / clips); R = d.to_track_quat('X', 'Z').to_matrix()
        for i in range(n): it.append(((0.016, r * 3.4, r * 2.3), tuple(a + d * ((i + 0.5) / n)), R))
    if it: many(it, s.dark, parent, bevel=0.002)
def meter(loc, rot, parent, s=None):
    """Water and power meter box: the Authority bolts one to everything. Faces local -Y."""
    s = s or M; g = group(parent, loc, (0, 0, rot)); f = slab(-0.065, 0.065, -0.035, 0.035, 0, 0.19, g, lambda a, i: s.enamel2, rivets=0, core=s.dark)
    q = f['-y', 0]; cyl(0.036, 0.012, (0, -0.052, 0.125), s.dark, g, 'Y', n=16, bevel=0.003); cyl(0.028, 0.004, (0, -0.0595, 0.125), paper(), g, 'Y', n=16, bevel=0); many([((0.004, 0.003, 0.022), (0.006, -0.063, 0.132), (0, 32, 0))], s.ink, g); q.paint(lambda u, v: True, 0.07, 0.03, s.cobalt, g, 0, -0.055, worn=0.3); return g
def insp(loc, parent, rot=(0, 0, 0), size=(0.042, 0.030)):
    """Wired-on inspection tag."""
    g = group(parent, loc, rot); tag(box((size[0], size[1], 0.003), (size[0] / 2 + 0.012, 0, 0), paper(), g, bevel=0), True); rod([(0, 0, 0.004), (0.016, 0, 0)], 0.003, M.steel, g); return g
def bags(path, courses, parent, size=(0.250, 0.145, 0.070), lean=0.030, drop=0.0, seed=0, deep=1):
    """Sandbag wall: flat, packed, sagging sacks with sewn ears, courses breaking joint; deep: how many extra rows back the lower courses."""
    L, W, H = size; p = [Vector((q[0], q[1], 0)) for q in path]; z0 = path[0][2] if len(path[0]) > 2 else 0; seg = [(b - a).length for a, b in zip(p, p[1:])]; tot = sum(seg); buckets = [([], []) for _ in range(3)]; rnd = random.Random(seed + 5)
    def along(d):
        for a, b, l in zip(p, p[1:], seg):
            if d <= l: return a + (b - a) * (d / l), (b - a).normalized()
            d -= l
        return p[-1], (p[-1] - p[-2]).normalized()
    def one(o, u, z, L=L, W=W, H=H):
        yaw = math.atan2(u.y, u.x) + D(rnd.uniform(-6, 6)); R = Matrix.Rotation(yaw, 3, 'Z') @ Matrix.Rotation(D(rnd.uniform(-5, 5)), 3, 'Y') @ Matrix.Rotation(D(rnd.uniform(-6, 6)), 3, 'X'); sd = rnd.random() * 90; v, f = buckets[rnd.randrange(3)]; b = len(v); N, K = 14, 14; l, w, h = L * rnd.uniform(0.96, 1.08), W * rnd.uniform(0.94, 1.08), H * rnd.uniform(0.94, 1.12)
        for a in range(N + 1):
            t = a / N * 2 - 1; at = abs(t); e = max(0.0, 1 - at ** 5); ew = 0.74 + 0.26 * e ** 0.5; eh = 0.16 + 0.84 * e ** 0.55
            for q in range(K): th = 2 * math.pi * q / K; cy, cz = math.cos(th), math.sin(th); y = w / 2 * ew * math.copysign(abs(cy) ** 0.55, cy); zz = h / 2 * eh * math.copysign(abs(cz) ** 0.62, cz); P = Vector((t * l / 2, y, zz)); P += mnoise.noise_vector(P * 11 + Vector((sd, 0, 0))) * 0.0075 + mnoise.noise_vector(P * 34 + Vector((0, sd, 0))) * 0.0022; P.z -= 0.010 * (1 - at) * (1 if zz > 0 else 0.3); v.append(o + Vector((0, 0, z)) + R @ P)
        f += [(b + a * K + q, b + a * K + (q + 1) % K, b + (a + 1) * K + (q + 1) % K, b + (a + 1) * K + q) for a in range(N) for q in range(K)] + [tuple(b + q for q in reversed(range(K))), tuple(b + N * K + q for q in range(K))]
    for c in range(courses):
        for r in range(1 + max(0, min(deep, courses - 1 - c))):
            n = int(tot / (L * 0.93)); off = ((c + r) % 2) * 0.5
            for i in range(n + 1):
                d = (i + off) * L * 0.93
                if d > tot or (c and rnd.random() < drop * c): continue
                o, u = along(d); nrm = Vector((-u.y, u.x, 0)); one(o + nrm * ((r - 0.5 * deep) * W * 0.94 + c * lean + rnd.uniform(-0.010, 0.010)), u, z0 + c * H * 0.88 + H * 0.47)
    for i, (v, f) in enumerate(buckets):
        if v: o = mesh(v, f, sack(i), parent); rk.bm_fix(o); o.data.set_sharp_from_angle(angle=D(80)); tag(o, tint=0.5 + (i - 1) * 0.1)
def concrete(outline, z0, z1, parent, top=1.0, tint=0.5, amp=0.012, scale=3.0, cuts=4, m=None): return tag(dent(prism(outline, z1 - z0, (0, 0, (z0 + z1) / 2), m or conc(), parent, bevel=0.010, top=top), amp, scale, cuts, RNG.random() * 40), tint=tint)
def frustum(outline, z0, z1, top, m, parent, bevel=0.010, tint=0.5, amp=0.012):
    """Poured block that tapers toward the centre of the emplacement whatever bites are taken out of its outline."""
    n = len(outline); v = [(x, y, z0) for x, y in outline] + [(x * top, y * top, z1) for x, y in outline]; o = mesh(v, [tuple(reversed(range(n))), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], m, parent, bevel=bevel); return tag(dent(o, amp, 2.6, 4, RNG.random() * 40), tint=tint)
def crack(pts, z, parent, w=0.007, m=None):
    """Wandering crack on a flat."""
    P = [Vector((x, y, z)) for x, y in pts]; q = [P[0]]
    for a, b in zip(P, P[1:]):
        n = max(2, int((b - a).length / 0.05)); d = (b - a).normalized(); s = Vector((-d.y, d.x, 0)); q += [a.lerp(b, i / n) + s * RNG.uniform(-0.018, 0.018) for i in range(1, n)] + [b]
    bars([(a, b + (b - a) * 0.1, w * RNG.uniform(0.5, 1.4), 0.004) for a, b in zip(q, q[1:])], m or simple('crack', '#1C1916', rough=1, spec=0), parent)
def rubble(cx, cy, r, n, parent, m=None, size=(0.02, 0.06), z=0.0):
    for i in range(n): a, d, s = RNG.uniform(0, 6.28), r * RNG.random() ** 0.7, RNG.uniform(*size); tag(prism([(s * RNG.uniform(0.5, 1) * math.cos(j * 1.2566 + RNG.uniform(-.3, .3)), s * RNG.uniform(0.5, 1) * math.sin(j * 1.2566 + RNG.uniform(-.3, .3))) for j in range(5)], s * 0.8, (cx + d * math.cos(a), cy + d * math.sin(a), z + s * 0.3), m or conc(), parent, rot=(RNG.uniform(-25, 25), RNG.uniform(-25, 25), RNG.uniform(0, 360)), bevel=0.003), tint=RNG.uniform(0.4, 0.65))
def casings(cx, cy, r, n, parent, L=0.10, rad_=0.016, z=0.0, spin=None):
    for i in range(n): a, d = RNG.uniform(0, 6.28), r * RNG.random() ** 0.6; o = lathe([(rad_ * 1.1, 0), (rad_ * 1.1, 0.008), (rad_, 0.010), (rad_, L), (rad_ * 0.8, L), (rad_ * 0.8, 0.02)], brass(), parent, (cx + d * math.cos(a), cy + d * math.sin(a), z + rad_), 'X', (0, 0, RNG.uniform(0, 360) if spin is None else spin + RNG.uniform(-25, 25)), n=10); tag(o, True)
def ngon(n, r, ph=0.0): return [(r * math.cos(ph + i * 2 * math.pi / n), r * math.sin(ph + i * 2 * math.pi / n)) for i in range(n)]
def lamp_post(loc, h, parent, lean=(0.02, 0.01)):
    x, y, z = loc; rod([(x, y, z), (x + lean[0], y + lean[1], z + h)], 0.012, M.dark, parent); box((0.07, 0.07, 0.012), (x, y, z + 0.006), M.dark, parent, bevel=0.003); caged((x + lean[0], y + lean[1], z + h), parent, 0.028); cable([(x + 0.02, y, z + h), (x + 0.035, y - 0.02, z + h * 0.5), (x + 0.06, y - 0.05, z + 0.02)], 0.006, M.rubber, parent)
def genset(loc, rot, parent, s=M):
    """Skid generator, the same issued model wherever it turns up: 0.64 long, louvred, sooty round the stack."""
    g = group(parent, loc, (0, 0, rot)); bars([((-0.36, y, 0.03), (0.36, y, 0.03), 0.04, 0.05) for y in (-0.13, 0.13)] + [((x, -0.15, 0.045), (x, 0.15, 0.045), 0.03, 0.03) for x in (-0.28, 0.28)], s.dark, g, bevel=0.004)
    F = slab(-0.32, 0.32, -0.155, 0.155, 0.06, 0.37, g, lambda a, i: (s.enamel2, 0.5) if (a, i) not in (('top', 0), ('-y', 0), ('+y', 0)) else s.cobalt, 3, core=s.dark, amp=0.004)
    for sd in ('-y', '+y'): louvres(F[sd, 1], 0.15, 0.20, 7, g, s=s); louvres(F[sd, 2], 0.15, 0.20, 7, g, s=s); F[sd, 1].stain('rust', 0, 0.15, 0.28, 0.18, g, -90)
    louvres(F['+x', 0], 0.23, 0.24, 8, g, s=s); f = F['-x', 0]; box((0.02, 0.18, 0.13), (-0.342, 0, 0.26), s.dark, g, bevel=0.006); [cyl(0.018, 0.008, (-0.354, y, 0.285), paper(), g, 'X', n=12, bevel=0) for y in (-0.05, 0.0, 0.05)]; many([((0.014, 0.012, 0.018), (-0.356, y, 0.235), (0, 0, 0)) for y in (-0.06, -0.03, 0.0, 0.03)], s.steel, g); tag(ball(0.010, (-0.356, 0.06, 0.235), alamp(), g, n=8), True)
    t = F['top', 1]; grille(0.215, 0, 0.16, 0.22, 0.386, g, n=8, frame=s.enamel2, s=s); cyl(0.024, 0.022, (-0.22, -0.09, 0.392), s.steel, g, n=14, bevel=0.004); rod([(-0.25, 0.03, 0.382), (-0.25, 0.03, 0.405), (-0.25, 0.11, 0.405), (-0.25, 0.11, 0.382)], 0.005, s.steel, g); F['top', 0].text('G2', 0.085, 0.035, 0.035, white(), g, -90)
    hose([(0.02, 0.07, 0.375), (0.02, 0.07, 0.44), (0.02, 0.075, 0.475), (0.035, 0.10, 0.50), (0.06, 0.145, 0.52)], 0.019, burnt(), g, 4); t.stain('soot', 0.0, 0.07, 0.26, 0.20, g, 20); lathe([(0.026, 0), (0.026, 0.008), (0.020, 0.012)], s.steel, g, (0.02, 0.07, 0.385), n=12)
    for x in (-0.24, 0.24): rod([(x, -0.165, 0.34), (x, -0.185, 0.36), (x, -0.165, 0.385)], 0.005, s.steel, g)
    insp((-0.29, -0.172, 0.20), g, (0, 70, 0)); return g
def drum(loc, parent, m=None, r=0.135, h=0.42, rot=(0, 0, 0), s=M):
    """200 litre drum: rolling hoops, rim, bung."""
    g = group(parent, loc, rot); dent(lathe([(r * 0.96, 0.010), (r * 1.02, 0.0), (r * 1.02, 0.014), (r, 0.020), (r, h * 0.32), (r * 1.035, h * 0.335), (r, h * 0.35), (r, h * 0.65), (r * 1.035, h * 0.665), (r, h * 0.68), (r, h - 0.02), (r * 1.02, h - 0.014), (r * 1.02, h), (r * 0.97, h), (r * 0.96, h - 0.014), (0.001, h - 0.014)], m or s.cobalt, g, n=26), 0.006, 5, 1); cyl(0.018, 0.016, (r * 0.6, 0, h - 0.008), s.steel, g, n=8, bevel=0.003); return tag(g, True)

# ================================================================ aircraft (never near the ground: no salt, so `T` throughout)
def blade(R, r0, chord, n, m, parent, twist=16, tip=None, root_m=None):
    """Thin twisted blades with a worn leading edge, hub fittings and bolts."""
    for i in range(n):
        g = group(parent, (0, 0, 0), (0, 0, i * 360 / n)); N = 9; v, f = [], []
        for j in range(N + 1): t = j / N; x = r0 + (R - r0) * t; c = chord * (0.62 + 0.55 * min(1, t * 5) - 0.42 * t); a = D(twist * (1 - 0.7 * t)); v += [(x, u * c * math.cos(a) , u * c * math.sin(a) + dz) for u, dz in ((-0.5, 0), (-0.15, 0.006), (0.5, 0), (-0.15, -0.004))]
        for j in range(N): f += [(j * 4 + q, j * 4 + 4 + q, j * 4 + 4 + (q + 1) % 4, j * 4 + (q + 1) % 4) for q in range(4)]
        f += [(0, 1, 2, 3), tuple(N * 4 + q for q in (3, 2, 1, 0))]; o = mesh(v, f, m, g); rk.bm_fix(o)
        if tip: box((R * 0.07, chord * 0.80, 0.009), (R * 0.955, chord * 0.02, 0.0), tip, g, rot=(twist * 0.3, 0, 0), bevel=0)
        box((r0 * 0.9, chord * 0.5, 0.018), (r0 * 0.75, 0, 0), root_m or T.dark, g, bevel=0.003)

def notary(h=None, t=None):
    """Inspection quadcopter: two frame plates, a strapped battery box, four bare motors behind bent rod guards, a lens, a stinger and a trailing wire aerial."""
    h = h or root('hull'); s = T; mounts = []; arm = []; RM = 0.385; Eb = issue_blue()
    # frame: two drilled plates on standoffs, electronics between them
    for z in (0.185, 0.262): dent(prism([(-0.20, -0.055), (-0.12, -0.090), (0.14, -0.090), (0.22, -0.045), (0.22, 0.045), (0.14, 0.090), (-0.12, 0.090), (-0.20, 0.055)], 0.010, (0, 0, z), s.dark, h, bevel=0.002), 0.003, 6, 2)
    [cyl(0.008, 0.075, (x, y, 0.223), s.steel, h, n=8, bevel=0) for x in (-0.13, 0.02, 0.15) for y in (-0.07, 0.07)]; box((0.22, 0.11, 0.05), (0.0, 0, 0.222), s.enamel2, h, bevel=0.004)
    # battery box under two webbing straps; cobalt lid with the number
    E_ = issue(); F = slab(-0.190, 0.085, -0.098, 0.098, 0.268, 0.385, h, lambda a, i: (Eb, 0.56) if a == 'top' else E_, rivets=0, core=s.dark, amp=0.003); F['top', 0].text('61', 0.115, -0.012, 0, white(), h, -90); bolts(rect(-0.0525, 0, 0.275, 0.196, 0.399, 4, 3, 0.014), s.steel, h, r=0.006, h=0.008, n=6)
    for x in (-0.150, 0.055): tag(many([((0.016, 0.206, 0.005), (x, 0, 0.402), (0, 0, 0)), ((0.016, 0.005, 0.13), (x, 0.103, 0.338), (0, 0, 0)), ((0.016, 0.005, 0.13), (x, -0.103, 0.338), (0, 0, 0)), ((0.024, 0.026, 0.008), (x, 0.03, 0.405), (0, 0, 0))], s.leather, h), True)
    cable([(-0.16, 0.03, 0.33), (-0.205, 0.035, 0.33), (-0.215, 0.03, 0.27), (-0.15, 0.03, 0.235)], 0.007, s.rubber, h); cable([(-0.16, -0.02, 0.33), (-0.212, -0.02, 0.32), (-0.205, -0.02, 0.26), (-0.15, -0.02, 0.23)], 0.007, s.red, h)
    # nose: sloped enamel housing, lens ball in a fork, work lamp
    N = slab(0.095, 0.205, -0.074, 0.074, 0.262, 0.335, h, lambda a, i: E_, rivets=0, core=s.dark, amp=0.002); panel(Face((0.205, -0.074, 0.330), (0.275, -0.056, 0.215), (0.275, 0.056, 0.215), (0.205, 0.074, 0.330)), E_, h, rivets=0, t=0.008); louvres(N['top', 0], 0.07, 0.07, 4, h, s=s, spin=90)
    many([((0.07, 0.008, 0.040), (0.285, y, 0.185), (0, 18, 0)) for y in (-0.052, 0.052)], s.dark, h, bevel=0.002); ball(0.044, (0.312, 0, 0.172), s.dark, h, n=18); cyl(0.028, 0.022, (0.348, 0, 0.160), s.steel, h, 'X', (0, 18, 0), n=16, bevel=0.003); cyl(0.021, 0.004, (0.3595, 0, 0.1565), s.glass, h, 'X', (0, 18, 0), n=14, bevel=0); cyl(0.020, 0.030, (0.275, 0.062, 0.235), s.dark, h, 'X', n=12, bevel=0.003); tag(ball(0.017, (0.286, 0.062, 0.235), alamp(), h, n=10), True)
    # stinger: light gun with a drilled jacket and a belt out of a can
    box((0.17, 0.042, 0.048), (0.10, 0, 0.130), s.dark, h, bevel=0.004); cyl(0.0155, 0.15, (0.255, 0, 0.130), s.dark, h, 'X', n=10, bevel=0.002); cyl(0.0085, 0.16, (0.385, 0, 0.130), s.steel, h, 'X', n=8, bevel=0); cyl(0.013, 0.022, (0.455, 0, 0.130), s.dark, h, 'X', n=8, bevel=0.002); box_ammo((0.085, 0.060, 0.070), (0.02, -0.085, 0.085), h, s.enamel2, 0, s); chute([(0.03, -0.085, 0.150), (0.06, -0.05, 0.172), (0.09, -0.01, 0.156)], 0.034, 0.010, brass(), h, 0.014)
    # arms, speed controllers, wiring, motors and guards: no two guards are still round
    for q, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        A_ = group(h); arm.append(A_)
        x, y = sx * RM, sy * RM; mounts.append([x, y, 0.292]); a = (sx * 0.10, sy * 0.066, 0.224); b = (x, y, 0.222); d = Vector(b) - Vector(a); bars([(a, b, 0.026, 0.022), ((sx * 0.10, sy * 0.066, 0.186), tuple(Vector(a) + d * 0.55), 0.012, 0.008)], E_ if q != 2 else s.steel, A_, bevel=0.002)
        mid = Vector(a) + d * 0.52; e = group(A_, tuple(mid + Vector((0, 0, 0.017))), (0, 0, math.degrees(math.atan2(d.y, d.x)))); box((0.085, 0.044, 0.016), (0, 0, 0), s.dark, e, bevel=0.002); many([((0.003, 0.040, 0.012), (u, 0, 0.012), (0, 0, 0)) for u in (-0.030, -0.018, -0.006, 0.006, 0.018, 0.030)], s.steel, e); cable([tuple(Vector(a) + Vector((0, 0.012, 0.016))), tuple(mid + Vector((0.01, 0.03, 0.012))), tuple(Vector(b) + Vector((0, 0.01, 0.018)))], 0.005, s.rubber, A_)
        lathe([(0.036, 0), (0.036, 0.012), (0.030, 0.016), (0.030, 0.022), (0.041, 0.024), (0.041, 0.052), (0.034, 0.058), (0.012, 0.058), (0.012, 0.070)], motor(), A_, (x, y, 0.222), n=20); many([((0.004, 0.012, 0.022), (x + 0.041 * math.cos(D(w)), y + 0.041 * math.sin(D(w)), 0.262), (0, 0, w)) for w in range(0, 360, 40)], s.copper, A_)
        ang = math.degrees(math.atan2(y, x)); G = 0.252; wob = (0.012, 0.006, 0.020, 0.010)[q]; sd = q * 5.3
        def ring(R, z, a0, a1, w=wob, kink=None):
            out = []
            for i in range(33): u = D(a0 + (a1 - a0) * i / 32); r = R + w * mnoise.noise(Vector((math.cos(u) * 1.6, math.sin(u) * 1.6, sd))) * 1.6 - (0.055 * math.exp(-((math.degrees(u) - kink) / 13) ** 2) if kink is not None else 0); out.append((x + r * math.cos(u), y + r * math.sin(u), z + w * 0.8 * mnoise.noise(Vector((math.cos(u) * 2, math.sin(u) * 2, sd + 9)))))
            return out
        if q == 2: p = ring(G, 0.292, ang - 150, ang + 118); p.append((p[-1][0] - 0.02, p[-1][1] + 0.030, 0.262)); rod(p, 0.0115, E_, A_)
        else: rod(ring(G, 0.292, ang, ang + 360, kink=ang + (40 if q == 1 else 500)), 0.0115, E_ if q != 1 else s.steel, A_)
        rod(ring(G * 0.98, 0.212, ang - 100, ang + 100), 0.0070, E_, A_)
        for w in (ang, ang + 120, ang - 120): c, n = math.cos(D(w)), math.sin(D(w)); rod([(x + 0.03 * c, y + 0.03 * n, 0.214), (x + G * 0.97 * c, y + G * 0.97 * n, 0.212), (x + G * c, y + G * n, 0.290)], 0.0062, s.dark, A_)
        # outer bumper strip: sheet riveted to the rods, the only place left for paint
        sh = lathe([(G + 0.044, 0.212), (G + 0.050, 0.214), (G + 0.012, 0.296), (G + 0.005, 0.294)], Eb if sx < 0 else E_, A_, (x, y, 0), n=16, closed=True, a0=ang - 74, a1=ang + (74 if q != 1 else 28)); rk.bm_fix(sh); dent(sh, 0.007, 5, 0); tag(sh, tint=0.60); bolts([(x + (G + 0.030) * math.cos(D(ang + w)), y + (G + 0.030) * math.sin(D(ang + w)), 0.262) for w in (-56, -20, 20)], s.steel, A_, r=0.007, h=0.010, n=6)
        if sy > 0: tag(ball(0.011, (x + (G + 0.034) * math.cos(D(ang + 8)), y + (G + 0.034) * math.sin(D(ang + 8)), 0.266), alamp() if sx > 0 else s.tail, A_, n=8), True)
    # skids, trailing aerial with its weight, whip, tag
    for y in (-1, 1): rod([(0.13, y * 0.08, 0.182), (0.17, y * 0.165, 0.035), (0.15, y * 0.175, 0.018), (-0.14, y * 0.178, 0.016), (-0.17, y * 0.165, 0.032), (-0.12, y * 0.08, 0.182)], 0.0075, s.dark, h)
    rod(smooth([(-0.19, 0.03, 0.19), (-0.26, 0.04, 0.17), (-0.36, 0.02, 0.10), (-0.47, 0.05, 0.05), (-0.55, 0.03, 0.04)], 6), 0.005, s.rubber, h); tag(ball(0.014, (-0.555, 0.03, 0.038), s.brass, h, n=8), True); whip((-0.18, -0.05, 0.262), 0.22, h, s, -20); insp((-0.15, 0.10, 0.185), h, (0, 30, 150))
    return dict(hull=h, turret=None, muzzles=[(0.468, 0, 0.130)], lamps=[[0.30, 0.062, 0.235]], mount=(0, 0, 0), rotor=dict(build=lambda p: (blade(0.234, 0.030, 0.030, 2, bladep(), p, 18, issue(), motor()), lathe([(0.024, -0.010), (0.024, 0.008), (0.012, 0.016), (0.001, 0.018)], motor(), p, n=14)), cell=0.5, mounts=mounts, period=180, r=0.232), size=0.55, arms=arm, wreck=wreck_notary)

def summons(h=None, t=None):
    """Twin-rotor gunship: a riveted slab-sided fuselage hung between two scarred ring shrouds on box spars."""
    h = h or root('hull'); s = T; mounts = []; pod = []
    def sec(w, zb, zt, cb=0.58, ct=0.62, b=0.24, u=0.20): H = zt - zb; return [(-w * cb, zb), (w * cb, zb), (w, zb + H * b), (w, zt - H * u), (w * ct, zt), (-w * ct, zt), (-w, zt - H * u), (-w, zb + H * b)]
    X = [(-1.84, sec(0.045, 0.56, 0.66)), (-1.44, sec(0.095, 0.50, 0.69)), (-1.04, sec(0.175, 0.40, 0.73)), (-0.64, sec(0.285, 0.21, 0.80)), (-0.22, sec(0.335, 0.15, 0.84)), (0.12, sec(0.345, 0.14, 0.85)), (0.44, sec(0.345, 0.14, 0.84)), (0.80, sec(0.320, 0.15, 0.755)), (1.18, sec(0.250, 0.19, 0.60)), (1.50, sec(0.150, 0.26, 0.445))]
    def mf(i, j):
        if (i, j) == (3, 6): return None                        # access cover left off on the starboard side
        if i == 5 or (i == 1 and j in (3, 4, 5)): return (s.cobalt, 0.52)
        if (i, j) == (4, 2): return (s.steel, 0.42)
        if j in (0, 1, 7): return (s.enamel2, 0.40)
        return s.enamel2 if (i, j) in ((6, 6), (2, 4), (0, 2)) else s.enamel
    F = skin(X, mf, h, s.dark, rivets=0.075, amp=0.006)
    nose = X[-1][1]; c = (1.50, 0, 0.35)
    for j in range(0, 8, 2): a, b, d = [(1.50, *nose[(j + q) % 8]) for q in (0, 1, 2)]; panel(Face(a, b, d, c) if j % 4 == 0 else Face(a, b, d, c), s.enamel2, h, rivets=0, off=-0.006, t=0.010)
    # what shows where the cover is missing: frames, loom, a filter can
    f = F[3, 6]; f.paint(lambda u, v: True, f.w * 0.92, f.h * 0.9, s.gap, h, worn=9, z=-0.003, res=0.03); bars([(f.at(u, -f.h * 0.45, 0.004), f.at(u, f.h * 0.45, 0.004), 0.018, 0.012) for u in (-0.17, -0.02, 0.15)], s.oxide, h); [cable([f.at(-f.w * 0.46, v, 0.008), f.at(-0.05, v + RNG.uniform(-0.03, 0.03), 0.018), f.at(f.w * 0.46, v * 0.5, 0.008)], 0.007, m, h) for v, m in ((0.06, s.rubber), (0.03, s.red), (-0.03, s.steel), (-0.08, s.rubber))]; cyl(0.035, 0.11, f.at(0.07, -0.02, 0.01), s.brass, h, 'X', n=14, bevel=0.005)
    # canopy: flat dirty panes in a welded cage, pilot's roof plated over
    B = [(0.46, 0.215, 0.838), (0.82, 0.205, 0.752), (1.16, 0.150, 0.612), (1.36, 0.105, 0.522)]; C = [(0.52, 0.155, 0.945), (0.82, 0.148, 0.940), (1.10, 0.112, 0.770), (1.36, 0.104, 0.526)]; L = lambda q, sd: (q[0], sd * q[1], q[2]); gl = dglass()
    panel(Face(L(C[0], -1), L(C[1], -1), L(C[1], 1), L(C[0], 1)), s.enamel, h, t=0.022, rivets=0.07, tint=0.46); panel(Face(L(B[0], 1), L(B[0], -1), L(C[0], -1), L(C[0], 1)), s.enamel2, h, rivets=0.09)
    for i in (1, 2): mesh([L(C[i], -1), L(C[i + 1], -1), L(C[i + 1], 1), L(C[i], 1)], [(0, 1, 2, 3)], gl, h)
    for sd in (-1, 1):
        for i in range(3): q = [L(B[i], sd), L(B[i + 1], sd), L(C[i + 1], sd), L(C[i], sd)]; q = q if sd < 0 else [q[1], q[0], q[3], q[2]]; (panel(Face(*q), s.enamel2, h, t=0.018, rivets=0.07) if i == 0 else mesh(q, [(0, 1, 2, 3)], gl, h))
        bars([(L(C[i], sd), L(C[i + 1], sd), 0.022, 0.018) for i in range(3)] + [(L(B[i], sd), L(B[i + 1], sd), 0.024, 0.014) for i in range(3)] + [(L(B[i], sd), L(C[i], sd), 0.022, 0.016) for i in (1, 2)], s.enamel2, h, bevel=0.003)
        side = Face(L(B[1], -1), L(B[2], -1), L(C[2], -1), L(C[1], -1)) if sd < 0 else Face(L(B[2], 1), L(B[1], 1), L(C[1], 1), L(C[2], 1)); panel(Face(side.at(-0.10, -0.085), side.at(0.11, -0.085), side.at(0.11, -0.005), side.at(-0.10, 0.015)), s.enamel2, h, off=0.012, t=0.012, rivets=0.07)        # slab of armour bolted over the sill
    bars([(L(C[i], -1), L(C[i], 1), 0.024, 0.018) for i in (1, 2, 3)] + [((C[1][0], 0.0, C[1][2]), (C[2][0], 0.0, C[2][2]), 0.016, 0.014), ((C[2][0], 0.0, C[2][2]), (C[3][0], 0.0, C[3][2]), 0.014, 0.012)], s.enamel2, h, bevel=0.003); rod([(1.12, -0.03, 0.775), (1.20, 0.055, 0.70), (1.22, 0.07, 0.685)], 0.005, s.dark, h)
    # engine deck: intake boxes, oil cooler, exhausts and what they have done to the paint
    top = F[4, 4]; E = slab(-0.58, 0.06, -0.165, 0.165, 0.80, 0.905, h, lambda a, i: s.enamel2 if i != 1 else s.enamel, 3, core=s.dark, rivets=0.08); grille(-0.475, 0, 0.15, 0.25, 0.921, h, n=8, s=s, frame=s.enamel2); grille(-0.045, 0, 0.14, 0.25, 0.921, h, n=8, s=s, frame=s.enamel2); E['top', 1].text('NO STEP', 0.036, 0, 0.10, black(), h); cyl(0.030, 0.016, (-0.26, -0.06, 0.925), s.brass, h, n=14, bevel=0.004); ex = []
    for sd in (-1, 1):
        ex.append(exhaust([(-0.40, sd * 0.17, 0.865), (-0.47, sd * 0.235, 0.875), (-0.58, sd * 0.262, 0.885), (-0.76, sd * 0.275, 0.890)], 0.042, h, s)); bars([((-0.48, sd * 0.262, 0.934), (-0.70, sd * 0.272, 0.936), 0.085, 0.006)], burnt(), h); bolts([(x, sd * 0.267, 0.940) for x in (-0.52, -0.66)], s.steel, h, r=0.007, h=0.008); torus(0.046, 0.006, (-0.60, sd * 0.264, 0.886), s.steel, h, 'X', n=16, seg=5)
        for i, x_, L_ in ((2, -0.66, 0.40), (1, -1.06, 0.38)): u = F[i, 3 if sd > 0 else 5]; u.flow('soot', tuple(u.o + Vector((x_ - u.o.x, 0, 0))), (-1, 0, 0), L_, u.h * 1.0, h)
        tp = flat(-1.68, sd * 0.30, 0.636, 1, 1); tp.flow('soot', (-1.475, sd * 0.24, 0.636), (-1, 0, 0), 0.30, 0.20, h, z=0.004); tp.flow('oil', (-1.50, sd * 0.26, 0.636), (-1, 0, 0), 0.25, 0.30, h, z=0.005)
    F[2, 4].flow('soot', (-0.66, 0, 0.78), (-1, 0, 0), 0.39, 0.24, h); F[1, 4].flow('soot', (-1.05, 0, 0.72), (-1, 0, 0), 0.38, 0.14, h)
    # flanks: oil from the gearboxes, water under the rivets, numbers, steps
    for sd, j in ((1, 2), (-1, 6)):
        for i in (3, 4, 5, 6):
            g = F[i, j]
            if (i, j) != (3, 6): g.stain('rust', 0, g.h * 0.42, g.h * 0.95, g.w * 0.9, h, -90)
        low = F[4, 1 if sd > 0 else 7]; low.stain('oil', 0, low.h * 0.45, low.h * 0.9, low.w * 0.8, h, -90); g = F[6, j]; g.text('71', 0.17, 0.0, 0.0, black(), h); [rod([g.at(u, -0.12, 0.012), g.at(u, -0.12, 0.04), g.at(u + 0.10, -0.12, 0.04), g.at(u + 0.10, -0.12, 0.012)], 0.005, s.steel, h) for u in (-0.16,)]; insp(F[5, j].at(0.05, -0.05, 0.02), h, F[5, j].rot(-80))
    F[5, 4].text('71', 0.25, 0.0, 0.0, white(), h, -90 if F[5, 4].x.x > 0 else 90, z=0.016)
    # spine: conduit, whips, beacon, tail surfaces
    conduit([(-0.60, 0.075, 0.845), (-1.04, 0.060, 0.752), (-1.62, 0.02, 0.700)], h, 0.011, s); cable([(-0.60, -0.06, 0.835), (-1.00, -0.07, 0.762), (-1.44, -0.03, 0.712), (-1.66, -0.02, 0.70)], 0.008, s.rubber, h); caged((-1.16, 0, 0.735), h, 0.028, s); whip((-0.88, -0.10, 0.765), 0.55, h, s, -24); box((0.07, 0.008, 0.09), (-1.30, 0.03, 0.75), s.dark, h, rot=(0, -16, 0), bevel=0.002)
    for sd in (-1, 1):
        q = [(-1.78, sd * 0.05, 0.615), (-1.46, sd * 0.07, 0.615), (-1.54, sd * 0.56, 0.625), (-1.80, sd * 0.56, 0.625)]; q = q if sd > 0 else [q[1], q[0], q[3], q[2]]; panel(Face(*q), s.enamel if sd > 0 else s.enamel2, h, t=0.018, rivets=0.07, amp=0.008); box((0.014, 0.40, 0.022), (-1.715, sd * 0.31, 0.630), s.dark, h, bevel=0.002)
        fin = [(-1.90, sd * 0.57, 0.46), (-1.50, sd * 0.57, 0.48), (-1.62, sd * 0.585, 0.88), (-1.88, sd * 0.585, 0.90)]; fin = fin if sd < 0 else [fin[1], fin[0], fin[3], fin[2]]; ff = panel(Face(*fin), s.cobalt, h, t=0.020, off=-0.010, rivets=0.07, amp=0.007, tint=0.55); bars([((-1.49, sd * 0.571, 0.47), (-1.615, sd * 0.585, 0.89), 0.022, 0.026), ((-1.63, sd * 0.585, 0.892), (-1.89, sd * 0.585, 0.905), 0.024, 0.016)], s.steel, h, bevel=0.003); ff.text('71', 0.13, 0, 0.02, white(), h, z=0.012); rod([(-1.50, sd * 0.10, 0.55), (-1.70, sd * 0.56, 0.52)], 0.008, s.dark, h)
    # rotors
    for sd in (1, -1):
        x, y = -0.02, sd * 1.20; mounts.append([x, y, 0.60])
        P_ = group(h); pod.append(P_)
        for q in range(8):          # shroud: eight rolled sections, lapped and strapped; some newer than others
            a0 = q * 45 + 22.5; mid = (a0 + 22.5) % 360; out_ = abs((mid - sd * 90 + 180) % 360 - 180) < 46; m = s.cobalt if out_ else (s.enamel2 if (q * 3 + (sd > 0)) % 7 in (1, 5) else s.enamel); dr = RNG.uniform(-0.006, 0.006); dr = (0.004 if q % 2 else -0.003) + dr * 0.3; o = lathe([(0.735 + dr, 0.392), (0.735 + dr, 0.600), (0.752 + dr, 0.632), (0.792 + dr, 0.634), (0.816 + dr, 0.604), (0.804 + dr, 0.430), (0.772 + dr, 0.388)], m, P_, (x, y, 0), n=9, closed=True, a0=a0 - 0.8, a1=a0 + 45.8); rk.bm_fix(o); dent(o, 0.009 if q != 3 else 0.026, 3.4, 1); tag(o, tint=RNG.uniform(0.42, 0.58))
        it, bl = [], []
        for q in range(8):
            a = D(q * 45 + 22.5); c, n = math.cos(a), math.sin(a); it += [((0.085, 0.034, 0.010), (x + 0.772 * c, y + 0.772 * n, 0.638), (0, 0, math.degrees(a))), ((0.010, 0.034, 0.17), (x + 0.816 * c, y + 0.816 * n, 0.52), (0, 0, math.degrees(a)))]; bl += [(x + r * c + o_ * n, y + r * n - o_ * c, 0.646) for r in (0.748, 0.796) for o_ in (-0.010, 0.010)]
        many(it, s.dark, P_, bevel=0.002); bolts(bl, s.steel, P_, r=0.0065, h=0.007, n=6); studs([((x + 0.812 * math.cos(D(a)), y + 0.812 * math.sin(D(a)), 0.585), (math.cos(D(a)), math.sin(D(a)), 0.1)) for a in range(0, 360, 6)], s.enamel2, P_, r=0.0075); torus(0.812, 0.0075, (x, y, 0.470), s.steel, P_, n=56, seg=5)
        for a, L_ in ((sd * 90 - 25, 0.20), (sd * 90 + 30, 0.10), (200, 0.16), (305, 0.12)):      # long bare scrapes on the lip
            lathe([(0.790, 0.6365), (0.8165, 0.6055), (0.8168, 0.600), (0.786, 0.6362)], s.steel, P_, (x, y, 0), n=6, closed=True, a0=a, a1=a + math.degrees(L_))
        # spars through the duct, gearbox, shaft, hoses
        bars([((x, sd * 0.30, 0.47), (x, sd * 1.96, 0.47), 0.070, 0.060)], s.dark, P_, bevel=0.004); bars([((x, y, 0.45), (x + 0.76 * math.cos(D(a)), y + 0.76 * math.sin(D(a)), 0.41), 0.016, 0.030) for a in (sd * 90 + 118, sd * 90 - 118)] + [((x - 0.22, sd * 0.31, 0.44), (x - 0.30, sd * 0.49, 0.44), 0.04, 0.05), ((x + 0.22, sd * 0.31, 0.44), (x + 0.30, sd * 0.49, 0.44), 0.04, 0.05)], s.dark, P_, bevel=0.003); cyl(0.021, 0.80, (x - 0.02, sd * 0.74, 0.520), s.steel, P_, 'Y', n=12, bevel=0); [cyl(0.032, 0.03, (x - 0.02, sd * v, 0.520), s.dark, P_, 'Y', n=12, bevel=0.004) for v in (0.46, 0.74, 1.02)]
        lathe([(0.105, 0.420), (0.115, 0.430), (0.115, 0.475), (0.085, 0.500), (0.080, 0.545), (0.040, 0.560), (0.034, 0.590)], s.dark, P_, (x, y, 0), n=20); bolts([(x + 0.100 * math.cos(D(a)), y + 0.100 * math.sin(D(a)), 0.485) for a in range(0, 360, 45)], s.steel, P_, r=0.009, h=0.012, n=6); cable([(x + 0.05, sd * 0.34, 0.50), (x + 0.065, sd * 0.70, 0.505), (x + 0.07, sd * 1.05, 0.50), (x + 0.05, sd * 1.13, 0.49)], 0.009, s.rubber, P_); sp = flat(x, sd * 1.56, 0.5005, 0.70, 0.080, sd * 90); sp.stain('oil', -0.33, 0, 0.62, 0.085, P_, z=0.002)
        tag(ball(0.016, (x + 0.60, y + sd * 0.55, 0.618), alamp() if sd > 0 else s.tail, P_, n=8), True)
        # wing root: walkway plate between body and duct, hazard edge, grey roll lashed on it
        w = [(-0.50, sd * 0.30, 0.50), (0.44, sd * 0.33, 0.50), (0.33, sd * 0.50, 0.50), (-0.37, sd * 0.50, 0.50)]; w = w if sd > 0 else [w[1], w[0], w[3], w[2]]; W_ = panel(Face(*w), s.enamel2, h, t=0.018, rivets=0.09, amp=0.006, tint=0.40); W_.chevrons(0.30, 0.055, h, 0.22 * (1 if W_.x.x > 0 else -1), -0.03 * sd * 0, st=s, pitch=0.07)
        # rocket rack: open frame, six tubes, two already spent
        gx, gy, gz = 0.93, sd * 0.505, 0.265
        for r_ in (-1, 1):
            for c_ in (-1, 0, 1):
                yy, zz = gy + c_ * 0.098, gz + r_ * 0.050; lathe([(0.042, -0.31), (0.045, -0.30), (0.045, 0.30), (0.042, 0.31), (0.037, 0.31), (0.037, 0.24)], s.enamel if (r_, c_) != (1, sd) else s.steel, h, (gx, yy, zz), 'X', n=16); spent = (r_, c_) in ((1, 0), (-1, sd)); cyl(0.036, 0.01, (gx + 0.22, yy, zz), s.gap, h, 'X', bevel=0, n=14)
                if not spent: lathe([(0.030, 0.0), (0.031, 0.07), (0.022, 0.115), (0.004, 0.135)], s.rust2, h, (gx + 0.235, yy, zz), 'X', n=14)
        for u in (-0.27, -0.02, 0.26): bars([((gx + u, gy - 0.155, gz - 0.105), (gx + u, gy + 0.155, gz - 0.105), 0.020, 0.012), ((gx + u, gy - 0.155, gz + 0.105), (gx + u, gy + 0.155, gz + 0.105), 0.020, 0.012), ((gx + u, gy - 0.155, gz - 0.105), (gx + u, gy - 0.155, gz + 0.105), 0.020, 0.012), ((gx + u, gy + 0.155, gz - 0.105), (gx + u, gy + 0.155, gz + 0.105), 0.020, 0.012)], s.dark, h, bevel=0.002)
        bars([((gx - 0.27, gy + v, gz + 0.112), (gx + 0.26, gy + v, gz + 0.112), 0.016, 0.010) for v in (-0.15, 0.15)] + [((gx - 0.10, sd * 0.30, 0.40), (gx - 0.10, gy, gz + 0.11), 0.05, 0.03), ((gx + 0.12, sd * 0.28, 0.40), (gx + 0.12, gy, gz + 0.11), 0.05, 0.03)], s.dark, h, bevel=0.002); flat(gx - 0.17, gy, gz + 0.106, 0.16, 0.27).paint(lambda u, v: True, 0.15, 0.25, s.cobalt, h, worn=0.16, z=0.0); cable([(0.60, sd * 0.30, 0.46), (0.58, sd * 0.40, 0.42), (gx - 0.31, gy, gz + 0.05)], 0.008, s.rubber, h)
        # landing skids
        rod(smooth([(0.98, sd * 0.40, 0.11), (0.90, sd * 0.40, 0.045), (0.74, sd * 0.40, 0.020), (-0.62, sd * 0.40, 0.020)], 5), 0.016, s.dark, h); [rod([(u, sd * 0.40, 0.025), (u, sd * 0.30, 0.10), (u, sd * 0.18, 0.18)], 0.014, s.dark, h) for u in (-0.42, 0.54)]
        lamp((1.485, sd * 0.105, 0.300), 0.034, h, s=s, bracket=False); tag(ball(0.029, (1.495, sd * 0.105, 0.300), alamp(), h, scale=(0.6, 1, 1), n=12), True)
    # chin gun: twin barrels in a bolted ring, belt from the bay
    lathe([(0.105, 0.0), (0.112, -0.03), (0.095, -0.08), (0.04, -0.10)], s.dark, h, (1.20, 0, 0.215), n=20); box((0.20, 0.15, 0.085), (1.24, 0, 0.130), s.dark, h, bevel=0.006)
    for y in (-0.034, 0.034): cyl(0.020, 0.20, (1.42, y, 0.130), s.dark, h, 'X', n=12, bevel=0.003); cyl(0.0125, 0.26, (1.62, y, 0.130), s.steel, h, 'X', n=10, bevel=0); cyl(0.018, 0.035, (1.735, y, 0.130), s.dark, h, 'X', n=10, bevel=0.003)
    rod([(1.36, -0.12, 0.44), (1.60, -0.125, 0.43)], 0.005, s.steel, h); F[7, 4].chevrons(0.30, 0.05, h, -0.12 * F[7, 4].x.x, 0.115, st=s, pitch=0.07); F[7, 4].chevrons(0.30, 0.05, h, -0.12 * F[7, 4].x.x, -0.115, st=s, pitch=0.07)
    roll((-0.86, -0.085, 0.80), (-0.86, 0.085, 0.80), 0.040, h, gtarp(s), s, 2)
    def rotor(p): blade(0.708, 0.085, 0.066, 4, bladep(), p, 15, grit.paint('a_tip', '#8C7646', fail=0.4, rust=0.2, soot=0.5, salt=0), motor()); lathe([(0.085, -0.016), (0.085, 0.014), (0.050, 0.024), (0.046, 0.044), (0.001, 0.050)], T.steel, p, n=18); bolts([(0.066 * math.cos(D(a)), 0.066 * math.sin(D(a)), 0.020) for a in range(0, 360, 45)], T.dark, p, r=0.008, h=0.012)
    return dict(hull=h, turret=None, mount=(0, 0, 0), muzzles=[(1.27, 0.505, 0.265), (1.27, -0.505, 0.265)], muzzles2=[[1.755, 0, 0.130]], lamps=[[1.51, 0.105, 0.30], [1.51, -0.105, 0.30]], exhausts=[list(p) for p in ex], rotor=dict(build=rotor, cell=1.5625, mounts=mounts, period=90, r=0.708), size=1.75, pods=pod, wreck=wreck_summons)
# ================================================================ emplacements
def rebar(x, y, z, n, parent, ang=0, L=0.10):
    for i in range(n): a = D(ang + RNG.uniform(-35, 35)); u = (i - (n - 1) / 2) * 0.045; px, py = x - u * math.sin(D(ang)), y + u * math.cos(D(ang)); l = L * RNG.uniform(0.6, 1.2); rod([(px, py, z), (px + math.cos(a) * l * 0.6, py + math.sin(a) * l * 0.6, z + 0.01), (px + math.cos(a) * l, py + math.sin(a) * l, z + RNG.uniform(-0.03, 0.05))], 0.0055, M.rust2, parent)
def trench(a, b, parent, w=0.17, gone=(2,), cables=3):
    """Cable trench: two poured kerbs, chequer-plate covers, one lifted to show the cables; the far end goes down a capped pit."""
    a, b = Vector(a), Vector(b); d = b - a; L = d.length; g = group(parent, tuple(a), (0, 0, math.degrees(math.atan2(d.y, d.x)))); n = round(L / 0.17)
    for s in (-1, 1): dent(tag(box((L, 0.045, 0.055), (L / 2, s * w / 2, 0.020), conc(), g, bevel=0.008), tint=0.42), 0.008, 5, 4)
    box((L, w, 0.012), (L / 2, 0, 0.002), M.gap, g, bevel=0)
    for i in range(cables): cable([(0, (i - 1) * 0.036, 0.022), (L * 0.35, (i - 1) * 0.042 + 0.008, 0.018), (L * 0.7, (i - 1) * 0.036 - 0.008, 0.020), (L - 0.02, (i - 1) * 0.04, 0.016)], 0.013, M.rubber, g)
    dent(tag(box((0.07, w + 0.07, 0.065), (L + 0.02, 0, 0.026), conc(), g, bevel=0.010), tint=0.46), 0.008, 5, 4)
    for i in range(n):
        if i in gone: continue
        plate((L / n * 0.95, w * 0.96, 0.010), (L * (i + 0.5) / n, RNG.uniform(-0.006, 0.006), 0.051 + RNG.uniform(0, 0.006)), M.gunmetal if i % 3 else M.enamel2, g, rot=(RNG.uniform(-2, 2), RNG.uniform(-2, 2), RNG.uniform(-3, 3)), amp=0.004, bevel=0.002)
    for i in gone: plate((L / n * 0.95, w * 0.96, 0.010), (L * (i + 0.5) / n + 0.03, w * 1.15, 0.030), M.gunmetal, g, rot=(-20, 4, 17), amp=0.006, bevel=0.002)

def tollgun(h=None, t=None):
    """Toll gun: a cast and welded cupola on a poured plinth, served from lockers behind a sandbag wall."""
    h, t = h or root('hull'), t or root('turret'); ph = math.pi / 6; Z = 0.46
    # apron slab, half broken up, then the plinth with one corner knocked off down to the bars
    concrete([(1.30, -0.62), (1.36, 0.34), (0.98, 1.00), (0.10, 1.28), (-0.80, 1.20), (-1.34, 0.50), (-1.36, -0.46), (-0.86, -1.14), (0.06, -1.34), (0.86, -1.20)], 0.0, 0.055, h, 0.985, 0.44, 0.018, 2.2); P = ngon(6, 1.10, ph); c0 = P[4]; bite = [(c0[0] * f - c0[1] * q, c0[1] * f + c0[0] * q) for f, q in ((0.93, -0.20), (0.86, -0.13), (0.90, -0.04), (0.80, 0.03), (0.88, 0.10), (0.92, 0.21))]
    frustum(P[:4] + bite + P[5:], 0.04, Z, 0.94, conc(), h, tint=0.58); rebar(c0[0] * 0.84, c0[1] * 0.84, 0.30, 4, h, math.degrees(math.atan2(c0[1], c0[0])), 0.16); rubble(c0[0] * 1.10, c0[1] * 1.10, 0.20, 9, h, size=(0.025, 0.07), z=0.05); rubble(c0[0] * 1.20, c0[1] * 1.2, 0.34, 10, h, size=(0.012, 0.03), z=0.0)
    tri = simple('crack', '#1C1916', rough=1, spec=0); crack([(c0[0] * 0.80, c0[1] * 0.80), (0.10, -0.86), (-0.12, -0.80)], Z + 0.001, h); crack([(0.70, 0.62), (0.94, 0.28)], Z + 0.001, h); crack([(-1.30, 0.1), (-1.12, 0.22)], 0.058, h)
    faces = []
    for i in range(6):          # shutter-board lines and weeping drains on every face of the pour
        a, b = Vector(P[i]), Vector(P[(i + 1) % 6]); f = Face((*a, 0.05), (*b, 0.05), (*(b * 0.94), Z), (*(a * 0.94), Z)); faces.append(f); e = 0.70 if i in (3, 4) else 0.94; bars([(f.at(-f.w * e / 2, y, 0.003), f.at(f.w * e / 2, y, 0.003), 0.006, 0.004) for y in (-0.09, 0.05)], tri, h)
        for u in (-0.30, 0.02, 0.28): f.stain('rust', u + RNG.uniform(-0.05, 0.05), f.h * 0.48, f.h * RNG.uniform(0.6, 0.95), RNG.uniform(0.10, 0.22), h, -90, z=0.005)
    # cobalt station plate on the south-west face, scraped chevrons along the south kerb
    f = faces[3]; q = panel(Face(f.at(-0.47, -0.10), f.at(0.11, -0.10), f.at(0.11, 0.17), f.at(-0.47, 0.17)), M.cobalt, h, off=0.026, t=0.010, rivets=0.12, tint=0.66); q.text('TOLL 4', 0.145, 0.0, 0.0, white(), h, z=0.040); q.stain('rust', 0, 0.12, 0.24, 0.5, h, -90, z=0.042); e5 = faces[5]; e5.paint(lambda u, v: ((u + v) / 0.17) % 1 < 0.5, 0.86, 0.10, yellow(), h, 0, 0.115, 0.014, 0.012, 0.30)
    g = flat(0, 0, Z + 0.002, 1, 1); ap = 1.10 * 0.94 * math.cos(math.pi / 6)
    for a in (-90, -30, 30, 150): gg = flat(ap * 0.94 * math.cos(D(a)), ap * 0.94 * math.sin(D(a)), Z + 0.012, 0.9, 0.1, a + 90); w_, x_ = (0.84, 0) if a != -90 else (0.36, 0.24); [gg.paint(lambda u, v: (((u + v) / 0.16) % 1 < 0.5) == on, w_, 0.075, m, h, x_, 0, 0.0, 0.012, wn) for on, m, wn in ((True, yellow(), 0.34), (False, black(), 0.12))]
    # race ring let into the pour
    cyl(0.76, 0.05, (0, 0, Z + 0.015), M.oxide, h, n=56, bevel=0.006); cyl(0.70, 0.06, (0, 0, Z + 0.045), M.dark, h, n=56, bevel=0.006); bolts([(0.73 * math.cos(D(a)), 0.73 * math.sin(D(a)), Z + 0.046) for a in range(0, 360, 12)], M.steel, h, r=0.013, h=0.016, n=6); flat(-0.2, -0.80, Z + 0.004, 1, 1).stain('oil', 0, 0.02, 0.30, 0.34, h, -80, z=0.0)
    # service side (north-west): ammunition lockers, open crate of rounds, loading ramp up to the ring
    box_ammo((0.44, 0.24, 0.26), (-0.98, 0.80, 0.055), h, M.enamel2, 38); box_ammo((0.34, 0.22, 0.18), (-0.64, 1.10, 0.055), h, M.cobalt, 24); box_ammo((0.30, 0.20, 0.12), (-0.99, 0.80, 0.315), h, M.tarp, 30)
    gx = group(h, (-0.16, 1.16, 0.055), (0, 0, 8)); many([((0.40, 0.012, 0.13), (0, y, 0.065), (0, 0, 0)) for y in (-0.12, 0.12)] + [((0.012, 0.24, 0.13), (x, 0, 0.065), (0, 0, 0)) for x in (-0.2, 0.2)] + [((0.40, 0.24, 0.01), (0, 0, 0.005), (0, 0, 0))], M.wood, gx, bevel=0.003)
    for i in range(5):
        for j in range(3):
            if (i, j) in ((3, 2), (4, 2), (4, 1)): continue
            lathe([(0.028, 0), (0.028, 0.12), (0.020, 0.135), (0.020, 0.15), (0.017, 0.19), (0.003, 0.225)], brass() if (i + j) % 4 else M.oxide, gx, (-0.155 + i * 0.076, -0.076 + j * 0.076, 0.012), n=10)
    R = group(h, (-0.60, 0.52, 0.0), (0, 0, 139)); bars([((-0.02, y, Z + 0.07), (0.40, y, 0.28), 0.022, 0.05) for y in (-0.085, 0.085)], M.steel, R, bevel=0.003); many([((0.030, 0.16, 0.012), (-0.02 + 0.42 * i / 9, 0, Z + 0.06 - 0.25 * i / 9), (0, 30, 0)) for i in range(10)], M.dark, R); lathe([(0.028, 0), (0.028, 0.12), (0.020, 0.14), (0.017, 0.19), (0.003, 0.225)], brass(), R, (0.20, 0.03, 0.405), 'X', (0, 30, 0), n=10)
    # sandbags: a proper wall on the west, a tired one on the north-east; a gap for the crew on the south
    bags([(1.40 * math.cos(D(a)), 1.40 * math.sin(D(a)), 0.0) for a in range(156, 234, 6)], 4, h, seed=3, drop=0.05); bags([(1.36 * math.cos(D(a)), 1.36 * math.sin(D(a)), 0.0) for a in range(4, 60, 6)], 4, h, seed=8, drop=0.13); bags([(-0.30, -1.42, 0), (0.10, -1.47, 0), (0.46, -1.44, 0)], 2, h, seed=21, drop=0.2)
    # power and water: meter box, conduit up the pour, trench running out to the south-east
    trench((0.64, -0.96, 0), (1.12, -1.62, 0), h); f = faces[4]; conduit([(0.60, -0.90, 0.06), (0.56, -0.83, 0.30), (0.53, -0.80, Z + 0.02), (0.47, -0.60, Z + 0.02)], h, 0.015); conduit([(0.67, -0.88, 0.06), (0.63, -0.80, 0.30), (0.60, -0.77, Z + 0.02), (0.53, -0.56, Z + 0.02)], h, 0.011); meter((-0.20, -1.17, 0.055), 4, h); conduit([(-0.13, -1.15, 0.10), (0.18, -1.12, 0.075), (0.46, -1.02, 0.07)], h, 0.011)
    lamp_post((1.10, 0.12, 0.055), 0.62, h); lamp_post((-0.60, -1.12, 0.055), 0.60, h, (-0.03, 0.02)); casings(0.30, -1.14, 0.26, 9, h, z=0.055); casings(1.12, -0.36, 0.18, 5, h, z=0.055); insp(q.at(0.24, 0.10, 0.045), h, q.rot(-95), (0.05, 0.036)); can((-0.38, -1.16, 0.055), h, M.enamel2, (0, 0, 20)); many([((0.50, 0.075, 0.018), (0.02 + 0.02 * i, -1.22 - 0.10 * i, 0.068), (0, 0, 3 - 4 * i)) for i in range(0)], M.wood, h)
    # ------------------------------------------------ cupola: ten cast flats, welded slab cheeks, roof plate
    s = T; cyl(0.665, 0.055, (0, 0, 0.030), s.dark, t, n=52, bevel=0.006); bolts([(0.64 * math.cos(D(a)), 0.64 * math.sin(D(a)), 0.062) for a in range(6, 366, 15)], s.steel, t, r=0.010, h=0.012, n=6); N = 10; tiers = [(0.620, 0.055), (0.585, 0.250), (0.400, 0.405)]; core = lathe([(r - 0.012, z) for r, z in tiers], s.dark, t, n=10, rot=(0, 0, 18)); W_ = {}
    for k_ in range(2):
        (r0, z0), (r1, z1) = tiers[k_], tiers[k_ + 1]
        for i in range(N):
            a, b = D(18 + i * 36), D(54 + i * 36); mid = (i * 36 + 36) % 360
            if mid in (0,): continue
            m = s.cobalt if k_ == 0 and mid in (108, 144, 216, 252) else s.enamel2 if mid in (72,) and k_ == 1 else s.enamel; W_[k_, i] = panel(Face((r0 * math.cos(a), r0 * math.sin(a), z0), (r0 * math.cos(b), r0 * math.sin(b), z0), (r1 * math.cos(b), r1 * math.sin(b), z1), (r1 * math.cos(a), r1 * math.sin(a), z1)), m, t, t=0.020, gap=0.001, rivets=0, amp=0.008, tint=0.52)
            weld((r0 * 1.02 * math.cos(b), r0 * 1.02 * math.sin(b), z0 + 0.01), (r1 * 1.02 * math.cos(b), r1 * 1.02 * math.sin(b), z1 + 0.012), t, 0.0065, s.enamel2 if i % 4 else s.steel)
    top = ngon(10, 0.405, D(18)); dent(tag(prism(top, 0.022, (0, 0, 0.412), s.enamel, t, bevel=0.005), tint=0.50), 0.005, 3, 3); weld_ring = [(0.403 * math.cos(D(18 + i * 36)), 0.403 * math.sin(D(18 + i * 36)), 0.424) for i in range(11)]; [weld(a, b, t, 0.0055, s.enamel2) for a, b in zip(weld_ring, weld_ring[1:])]; Rf = flat(0, 0, 0.424, 0.8, 0.8)
    panel(flat(-0.225, 0.0, 0.4235, 0.235, 0.56), s.cobalt, t, t=0.010, rivets=0.09, tint=0.54); flat(-0.225, 0.0, 0.434, 0.2, 0.5).text('4', 0.26, 0, 0, white(), t, -90, z=0.002)
    # gunhouse front: welded slabs either side of the slot, bolted mantlet, canvas, tube
    prism([(0.24, 0.055), (0.735, 0.055), (0.720, 0.245), (0.40, 0.418), (0.24, 0.418)], 0.50, (0, 0, 0), s.enamel2, t, axis='Y', bevel=0.008)
    for sd in (-1, 1):
        ck = [(0.25, sd * 0.262, 0.06), (0.75, sd * 0.262, 0.06), (0.735, sd * 0.262, 0.25), (0.40, sd * 0.262, 0.43)]; ck = ck if sd < 0 else [ck[1], ck[0], ck[3], ck[2]]; panel(Face(*ck), s.enamel if sd < 0 else s.enamel2, t, off=-0.004, t=0.026, rivets=0.11, amp=0.006, r=0.011)
    sl = panel(Face((0.725, -0.25, 0.252), (0.725, 0.25, 0.252), (0.41, 0.25, 0.425), (0.41, -0.25, 0.425)), s.enamel, t, t=0.022, rivets=0.095, amp=0.005, r=0.011); sl.chevrons(0.42, 0.075, t, 0, -0.115, st=s, pitch=0.12, worn=0.06); sl.text('60', 0.085, 0.13, 0.06, black(), t, 180, z=0.024); weld((0.40, -0.262, 0.43), (0.40, 0.262, 0.43), t, 0.007, s.steel)
    dent(tag(box((0.13, 0.34, 0.205), (0.775, 0, 0.185), s.dark, t, bevel=0.014, taper=(0.8, 0.92))), 0.004, 5, 3); studs([((0.842, y, z), (1, 0, 0)) for y in (-0.14, 0.14) for z in (0.11, 0.25)], s.steel, t, r=0.014, h=0.016); dent(lathe([(0.090, -0.01), (0.098, 0.03), (0.080, 0.055), (0.088, 0.085), (0.070, 0.115)], s.canvas, t, (0.825, 0, 0.185), 'X', n=22), 0.008, 8, 1)
    barrel([('enamel2', [(0.060, 0.08), (0.060, 0.34), (0.052, 0.36)]), ('steel', [(0.047, 0.34), (0.044, 0.86)]), ('cobalt', [(0.0485, 0.44), (0.0475, 0.56)]), ('dark', [(0.040, 0.84), (0.038, 1.06)]), ('dark', [(0.044, 1.03), (0.058, 1.045), (0.058, 1.075), (0.044, 1.083), (0.044, 1.105), (0.058, 1.113), (0.058, 1.145), (0.034, 1.150), (0.034, 1.08)])], t, (0.825, 0, 0.185)); cyl(0.033, 0.008, (1.972, 0, 0.185), s.gap, t, 'X', bevel=0)
    for y in (-0.062, 0.062): cyl(0.023, 0.30, (0.97, y, 0.262), s.dark, t, 'X', n=12, bevel=0.004); cyl(0.012, 0.10, (1.16, y, 0.258), s.steel, t, 'X', n=8, bevel=0)
    # feed: ready-rounds box hung on the left cheek, jointed chute over the shoulder into the breech
    F = slab(-0.20, 0.20, 0.565, 0.755, 0.06, 0.335, t, lambda a, i: s.enamel2, 1, core=s.dark, rivets=0.10); bars([((x, 0.50, 0.10), (x, 0.60, 0.10), 0.03, 0.02) for x in (-0.13, 0.13)], s.dark, t); F['top', 0].text('60 HE', 0.052, -0.02, 0.035, black(), t, 180); rod([(-0.12, 0.60, 0.350), (-0.12, 0.60, 0.375), (0.0, 0.60, 0.375), (0.0, 0.60, 0.350)], 0.005, s.steel, t); chute([(0.13, 0.66, 0.335), (0.15, 0.62, 0.46), (0.17, 0.50, 0.535), (0.20, 0.36, 0.50), (0.22, 0.27, 0.40)], 0.105, 0.028, s.gunmetal, t, 0.030)
    # roof furniture
    port(0.0, 0.17, 0.424, 0.125, s.enamel2, t, s=s, rot=90); [periscope(0.16 + 0.02 * i, -0.10 + 0.0 * i - i * 0.095, 0.424, t, -i * 24, s) for i in range(2)]; lathe([(0.048, 0), (0.048, 0.03), (0.068, 0.034), (0.063, 0.055), (0.001, 0.064)], s.steel, t, (-0.02, -0.20, 0.424), n=18); box((0.12, 0.10, 0.085), (0.18, 0.14, 0.466), s.dark, t, bevel=0.006, taper=(0.84, 0.9)); box((0.008, 0.070, 0.042), (0.238, 0.14, 0.470), s.glass, t, bevel=0.002)
    rod([(0.30, -0.315, 0.35), (0.32, -0.33, 0.46)], 0.010, s.dark, t); lamp((0.345, -0.335, 0.475), 0.048, t, s=s, bracket=False); tag(ball(0.041, (0.362, -0.335, 0.475), alamp(), t, scale=(0.5, 1, 1), n=14), True); [rod([(0.365, -0.335 + dy - 0.05 * (dz != 0) * 0, 0.475 + dz - 0.052 * (dy != 0)), (0.385, -0.335 + dy, 0.475 + dz), (0.365, -0.335 + dy, 0.475 + dz + 0.052 * (dy != 0))], 0.004, s.dark, t) for dy, dz in ((-0.02, 0), (0.02, 0))]
    for a in (108, 252): x, y = math.cos(D(a)), math.sin(D(a)); rod([(0.50 * x - 0.08 * y, 0.50 * y + 0.08 * x, 0.325), (0.54 * x - 0.08 * y, 0.54 * y + 0.08 * x, 0.36), (0.54 * x + 0.08 * y, 0.54 * y - 0.08 * x, 0.36), (0.50 * x + 0.08 * y, 0.50 * y - 0.08 * x, 0.325)], 0.0065, s.steel, t)
    for a in (72, 180, 288): torus(0.026, 0.0065, (0.37 * math.cos(D(a)), 0.37 * math.sin(D(a)), 0.436), s.steel, t, 'Y', (0, 0, a), n=12, seg=5)
    # counterweight and what the crew hung on it
    box((0.10, 0.46, 0.17), (-0.655, 0, 0.145), s.dark, t, bevel=0.010); bars([((-0.60, y, 0.24), (-0.78, y, 0.24), 0.014, 0.010) for y in (-0.20, 0.20)] + [((-0.78, -0.24, z), (-0.78, 0.24, z), 0.010, 0.010) for z in (0.16, 0.24)], s.steel, t); roll((-0.69, -0.21, 0.285), (-0.69, 0.15, 0.285), 0.056, t, gtarp(s), s, 3); can((-0.685, -0.30, 0.08), t, s.enamel2, (0, 0, 0), s); whip((-0.30, -0.24, 0.42), 0.60, t, s, -12); chain((-0.71, 0.24, 0.20), (-0.60, 0.42, 0.20), t, 0.05, 0.007, 0.04, s.steel)
    for key in ((0, 1), (0, 8), (1, 2), (1, 6), (0, 3), (0, 5)):
        if key in W_: W_[key].stain('rust', 0, W_[key].h * 0.45, W_[key].h * 0.9, W_[key].w * 0.8, t, -90, z=0.022)
    insp((-0.30, -0.53, 0.22), t, (0, 60, -110)); flat(0.64, 0, 0.30, 0.1, 0.1)
    return dict(hull=h, turret=t, static=True, mount=(0, 0, 0.53), muzzles=[(1.985, 0, 0.185)], turretLamps=[[0.39, -0.335, 0.475]], drum=(0.54, 0.40), size=1.45, wreck=wreck_tollgun)

def twall(loc, rot, parent, L=0.60, H=0.66, mark=None, lean=0, broken=False):
    """Precast blast wall unit: splayed foot, tapering blade, lifting loops, shutter seam, number."""
    g = group(parent, loc, (lean, 0, rot)); o = prism([(-0.15, 0), (0.15, 0), (0.15, 0.055), (0.055, 0.12), (0.036, H), (-0.036, H), (-0.055, 0.12), (-0.15, 0.055)], L, (0, 0, 0), conc(), g, axis='Y', bevel=0.008); o.rotation_euler = (0, 0, D(90)); dent(o, 0.012, 3, 5, RNG.random() * 30); tag(o, tint=RNG.uniform(0.44, 0.62))
    for x in (-L * 0.3, L * 0.3): rod([(x - 0.025, 0, H - 0.01), (x - 0.025, 0, H + 0.035), (x + 0.025, 0, H + 0.035), (x + 0.025, 0, H - 0.01)], 0.006, M.oxide, g)
    f = Face((-L / 2, -0.055, 0.12), (L / 2, -0.055, 0.12), (L / 2, -0.036, H), (-L / 2, -0.036, H)); b = Face((L / 2, 0.055, 0.12), (-L / 2, 0.055, 0.12), (-L / 2, 0.036, H), (L / 2, 0.036, H))
    for F in (f, b):
        for u in (-0.2, 0.05, 0.22): F.stain('rust', u * L / 0.6 + RNG.uniform(-0.04, 0.04), F.h * 0.49, F.h * RNG.uniform(0.5, 0.95), RNG.uniform(0.08, 0.18), g, -90, z=0.012)
        F.paint(lambda u, v: ((u + v) / 0.15) % 1 < 0.5, L * 0.94, 0.075, yellow(), g, 0, F.h * 0.37, 0.010, 0.012, 0.06); F.paint(lambda u, v: ((u + v) / 0.15) % 1 >= 0.5, L * 0.94, 0.075, black(), g, 0, F.h * 0.37, 0.010, 0.012, 0.02)
        if mark: F.text(mark, 0.17, 0, -0.02, blue(), g, z=0.012)
    if broken: rebar(L * 0.42, 0, H - 0.02, 3, g, 20, 0.12)
    return g

def tariff(h=None, t=None):
    """Tariff battery: eight ribbed missile canisters caged on a welded yoke, a plated pedestal, blast walls, its own generator."""
    h, t = h or root('hull'), t or root('turret'); Z = 0.11
    # pad poured in four bays; the bays have settled differently
    for (x0, x1, y0, y1), z, tn in (((-1.36, -0.008, -1.32, -0.016), Z, 0.52), ((0.008, 1.36, -1.32, -0.016), Z - 0.018, 0.42), ((-1.36, -0.008, 0.0, 1.32), Z - 0.010, 0.46), ((0.008, 1.36, 0.0, 1.32), Z + 0.008, 0.57)): cx, cy = (0.24 if x0 < -1 else 0), (0.24 if x1 > 1 else 0); q = [(x0 + (0.24 if x0 < -1 and y0 < -1 else 0), y0), (x1 - (0.24 if x1 > 1 and y0 < -1 else 0), y0), (x1, y0 + (0.24 if x1 > 1 and y0 < -1 else 0)), (x1, y1 - (0.24 if x1 > 1 and y1 > 1 else 0)), (x1 - (0.24 if x1 > 1 and y1 > 1 else 0), y1), (x0 + (0.24 if x0 < -1 and y1 > 1 else 0), y1), (x0, y1 - (0.24 if x0 < -1 and y1 > 1 else 0)), (x0, y0 + (0.24 if x0 < -1 and y0 < -1 else 0))]; q = [p for i, p in enumerate(q) if i == 0 or (Vector(p) - Vector(q[i - 1])).length > 1e-4]; q = q[:-1] if (Vector(q[0]) - Vector(q[-1])).length < 1e-4 else q; concrete(q, 0.0, z, h, 0.99, tn, 0.010, 2.4)
    crack([(-1.34, -0.50), (-0.95, -0.62), (-0.62, -0.50), (-0.40, -0.10)], Z + 0.003, h); crack([(0.95, 1.30), (0.80, 0.85), (1.00, 0.55), (1.34, 0.50)], Z + 0.010, h); crack([(0.30, -1.30), (0.42, -1.02), (0.30, -0.80)], Z - 0.014, h); rubble(1.36, 0.46, 0.14, 7, h, size=(0.015, 0.045)); rubble(-1.30, -1.12, 0.16, 8, h, size=(0.015, 0.05))
    for a in (45, 135, 225, 315): gg = flat(0.92 * math.cos(D(a)), 0.92 * math.sin(D(a)), Z + 0.018, 1, 1, a + 90); gg.paint(lambda u, v: ((u + v) / 0.17) % 1 < 0.5, 0.70, 0.085, yellow(), h, 0, 0, 0, 0.012, 0.13); gg.paint(lambda u, v: ((u + v) / 0.17) % 1 >= 0.5, 0.70, 0.085, black(), h, 0, 0, 0, 0.012, 0.02)
    # pedestal: base flange, eight plated flats, gussets, cable gland, access door
    cyl(0.56, 0.045, (0, 0, Z + 0.025), M.dark, h, n=8, rot=(0, 0, 22.5), bevel=0.005); bolts([(0.50 * math.cos(D(a)), 0.50 * math.sin(D(a)), Z + 0.055) for a in range(0, 360, 15)], M.steel, h, r=0.016, h=0.024, n=6); lathe([(0.36, Z + 0.04), (0.30, 1.02)], M.dark, h, n=8, rot=(0, 0, 22.5))
    for i in range(8):
        a, b = D(22.5 + i * 45), D(67.5 + i * 45); r0, r1, rm = 0.375, 0.315, 0.345; P = lambda r, u, z: (r * math.cos(u), r * math.sin(u), z); z0, zm, z1 = Z + 0.05, 0.62, 1.02; lo = panel(Face(P(r0, a, z0), P(r0, b, z0), P(rm, b, zm), P(rm, a, zm)), M.enamel2 if i in (2, 5) else M.enamel, h, rivets=0.09, amp=0.005); hi = panel(Face(P(rm, a, zm), P(rm, b, zm), P(r1, b, z1), P(r1, a, z1)), M.cobalt, h, rivets=0.09, amp=0.004, tint=0.55); lo.stain('rust', 0, lo.h * 0.47, lo.h * 0.9, lo.w * 0.9, h, -90)
        if i % 2 == 0: u = D(i * 45); g = group(h, (0, 0, 0), (0, 0, i * 45 + 45)); prism([(0.34, Z + 0.045), (0.53, Z + 0.045), (0.53, Z + 0.075), (0.36, Z + 0.34), (0.34, Z + 0.34)], 0.022, (0, 0, 0), M.enamel2, g, axis='Y', bevel=0.003)
        if i == 5: many([((0.17, 0.012, 0.28), lo.at(0, -0.02, 0.022), lo.R @ Matrix.Rotation(D(-90), 3, 'X'))], M.enamel2, h, bevel=0.004); many([((0.012, 0.02, 0.05), lo.at(0.06, -0.02, 0.034), lo.R @ Matrix.Rotation(D(-90), 3, 'X'))], M.steel, h); hi.text('T2', 0.15, 0, 0, white(), h)
    cyl(0.46, 0.05, (0, 0, 1.055), M.dark, h, n=44, bevel=0.005); bolts([(0.43 * math.cos(D(a)), 0.43 * math.sin(D(a)), 1.083) for a in range(0, 360, 20)], M.steel, h, r=0.010, h=0.014, n=6); cyl(0.40, 0.05, (0, 0, 1.10), M.steel, h, n=44, bevel=0.004)
    # blast walls on the west and north, one unit shoved over
    walls = [twall((-1.30, -0.36, Z - 0.02), -90, h, mark='2'), twall((-1.285, 0.27, Z - 0.02), -92, h, broken=True), twall((-0.93, 1.16, Z - 0.02), 0, h, 0.60, mark='T2'), twall((-0.30, 1.175, Z - 0.02), 2, h), twall((1.28, 0.72, Z - 0.04), 84, h, lean=-9, broken=True)]
    # plant: generator with its drum, cables across the pad, meter, spares crate, lamps, sandbags on the trench
    genset((0.92, -0.80, Z - 0.01), 18, h); drum((1.20, -0.36, Z - 0.02), h, M.cobalt, 0.125, 0.40); can((1.08, -0.22, Z - 0.02), h, M.enamel2, (0, 0, 40)); can((1.17, -0.17, Z - 0.02), h, M.oxide, (0, 0, 25)); cable([(1.19, -0.40, Z + 0.38), (1.14, -0.52, Z + 0.46), (1.00, -0.66, Z + 0.40)], 0.010, M.rubber, h)
    for i, m in enumerate((M.rubber, M.rubber, M.dark)): cable([(0.58, -0.92 + i * 0.05, Z + 0.10), (0.46, -0.88 + i * 0.06, Z + 0.015), (0.30 + 0.06 * i, -0.66 + i * 0.03, Z + 0.015), (0.22 + 0.05 * i, -0.46 + i * 0.01, Z + 0.03), (0.16 + 0.05 * i, -0.38 + 0.01 * i, 0.30), (0.14 + 0.04 * i, -0.335 + 0.012 * i, 0.60), (0.15 + 0.04 * i, -0.33, 1.02)], 0.017, m, h)
    many([((0.05, 0.16, 0.014), (0.20, -0.375, 0.48), (0, 0, 22)), ((0.05, 0.16, 0.014), (0.20, -0.355, 0.80), (0, 0, 22))], M.steel, h); meter((-0.50, -0.50, Z), -8, h); conduit([(-0.46, -0.47, Z + 0.03), (-0.34, -0.36, Z + 0.03), (-0.26, -0.28, Z + 0.10)], h, 0.012)
    c = crate = group(h, (-0.78, -0.90, Z), (0, 0, -7)); box_ammo((1.00, 0.27, 0.23), (0, 0, 0), c, M.enamel2); [bars([((x, -0.145, 0.0), (x, -0.145, 0.235), 0.030, 0.008), ((x, -0.145, 0.237), (x, 0.145, 0.237), 0.030, 0.008)], M.dark, c) for x in (-0.36, 0.0, 0.36)]; flat(0.19, 0, 0.234, 0.3, 0.2).text('SPARE', 0.085, 0, 0, black(), c, z=0.002); flat(-0.18, 0, 0.234, 0.28, 0.24).paint(lambda u, v: True, 0.26, 0.24, M.cobalt, c, worn=0.18, z=0.002); roll((-0.40, 0.02, 0.29), (0.0, 0.05, 0.285), 0.050, c, gtarp(M), M, 3)
    lamp_post((1.22, -1.12, Z - 0.02), 0.62, h); lamp_post((-1.10, 0.92, Z - 0.02), 0.78, h, (0.03, -0.02)); bags([(-0.10, -1.44, 0), (0.34, -1.46, 0), (0.80, -1.45, 0)], 2, h, seed=5, drop=0.25); trench((-0.30, -1.30, 0), (-0.62, -1.72, 0), h, gone=(1,)); conduit([(-0.34, -1.28, Z + 0.012), (-0.30, -0.80, Z + 0.012), (-0.22, -0.42, Z + 0.012)], h, 0.015); flat(0.05, 0.02, Z + 0.012, 1, 1).stain('oil', -0.10, -0.50, 0.46, 0.46, h, -70, z=0); flat(0, 0, Z + 0.012, 1, 1).stain('soot', -0.45, 0.1, 0.9, 0.9, h, 180, z=0)
    # ------------------------------------------------ launcher
    s = T; cyl(0.40, 0.045, (0, 0, 0.03), s.dark, t, n=44, bevel=0.005); box((0.56, 0.86, 0.055), (-0.04, 0, 0.075), s.enamel2, t, bevel=0.006); tilt = group(t, (-0.10, 0, 0.36), (0, -17, 0))
    for sd in (-1, 1):
        prism([(-0.27, 0.06), (0.16, 0.06), (0.00, 0.43), (-0.19, 0.43)], 0.024, (0, sd * 0.835, 0), s.gunmetal, t, axis='Y', bevel=0.004); bars([((-0.265, sd * 0.852, 0.06), (-0.185, sd * 0.852, 0.43), 0.030, 0.016), ((0.155, sd * 0.852, 0.06), (-0.005, sd * 0.852, 0.43), 0.030, 0.016), ((-0.19, sd * 0.852, 0.43), (0.0, sd * 0.852, 0.43), 0.030, 0.016), ((-0.10, sd * 0.852, 0.08), (-0.10, sd * 0.852, 0.30), 0.030, 0.014)], s.enamel2, t, bevel=0.002); bars([((-0.22, sd * 0.40, 0.085), (-0.22, sd * 0.84, 0.085), 0.07, 0.05), ((0.14, sd * 0.40, 0.085), (0.14, sd * 0.84, 0.085), 0.07, 0.05), ((-0.04, sd * 0.815, 0.10), (-0.08, sd * 0.815, 0.42), 0.05, 0.02)], s.dark, t, bevel=0.004); cyl(0.052, 0.040, (-0.10, sd * 0.862, 0.36), s.enamel2, t, 'Y', n=20, bevel=0.005); studs([((-0.10 + 0.036 * math.cos(D(a)), sd * 0.884, 0.36 + 0.036 * math.sin(D(a))), (0, sd, 0)) for a in range(0, 360, 60)], s.steel, t)
        cyl(0.036, 0.30, (0.20, sd * 0.30, 0.18), s.dark, t, 'X', (0, -52, 0), n=14, bevel=0.004); cyl(0.020, 0.24, (0.30, sd * 0.30, 0.30), s.steel, t, 'X', (0, -52, 0), n=10, bevel=0)
    mz = []; wy, wz, x0, x1 = 0.372, 0.300, -0.60, 0.58; X = Matrix.Translation(tilt.location) @ Matrix.Rotation(D(-17), 4, 'Y'); spent = {(1, 2), (0, 0)}
    for r_ in range(2):
        for c_ in range(4):
            y, z = (c_ - 1.5) * wy, (r_ - 0.5) * wz + 0.02; hw, hh = wy / 2 - 0.010, wz / 2 - 0.008; tone = RNG.uniform(0.42, 0.58); odd = (r_, c_) == (1, 3)
            box((x1 - x0 - 0.03, hw * 2 - 0.02, hh * 2 - 0.02), ((x0 + x1) / 2, y, z), s.dark, tilt, bevel=0)
            for a, b, m in ((x0, -0.26, s.enamel2 if odd else s.enamel), (-0.26, 0.18, s.enamel2 if odd else s.enamel), (0.18, 0.46, s.cobalt), (0.46, x1, s.enamel2)):
                S = [Face((a, y - hw, z + hh), (b, y - hw, z + hh), (b, y + hw, z + hh), (a, y + hw, z + hh))] if r_ else []
                if c_ == 0: S.append(Face((a, y - hw, z - hh), (b, y - hw, z - hh), (b, y - hw, z + hh), (a, y - hw, z + hh)))
                if c_ == 3: S.append(Face((b, y + hw, z - hh), (a, y + hw, z - hh), (a, y + hw, z + hh), (b, y + hw, z + hh)))
                for f in S: panel(f, m, tilt, t=0.010, rivets=0.085 if b - a > 0.2 else 0, amp=0.006, tint=tone)
            if r_: bars([((x, y - hw, z + hh + 0.014), (x, y + hw, z + hh + 0.014), 0.018, 0.020) for x in (-0.50, -0.37, -0.15, -0.04, 0.07)], s.enamel2 if not odd else s.steel, tilt, bevel=0.003)
            ft = Face((x1, y - hw, z - hh), (x1, y + hw, z - hh), (x1, y + hw, z + hh), (x1, y - hw, z + hh)); rim = [(ft.at(u * (hw - 0.010), -hh, 0.014), ft.at(u * (hw - 0.010), hh, 0.014), 0.020, 0.030) for u in (-1, 1)] + [(ft.at(-hw, u * (hh - 0.010), 0.014), ft.at(hw, u * (hh - 0.010), 0.014), 0.020, 0.030) for u in (-1, 1)]; bars(rim, s.dark, tilt, bevel=0.003)
            if (r_, c_) in spent: ft.paint(lambda u, v: True, hw * 1.9, hh * 1.9, s.gap, tilt, worn=9, z=0.004, res=0.05); ft.stain('soot', 0, -0.13, 0.28, 0.5, tilt, 90, z=0.006); lathe([(0.105, 0.0), (0.105, 0.012), (0.094, 0.012), (0.094, -0.10)], burnt(), tilt, (x1 + 0.002, y, z), 'X', n=20); cyl(0.093, 0.004, (x1 - 0.004, y, z), s.gap, tilt, 'X', n=20, bevel=0)
            else: panel(ft, s.enamel if not odd else s.rust2, tilt, t=0.012, gap=0.014, rivets=0, amp=0.004); bars([(ft.at(-hw * 0.72, v, 0.014), ft.at(hw * 0.72, v, 0.014), 0.018, 0.010) for v in (-0.075, 0.075)], s.enamel2 if not odd else s.rust2, tilt, bevel=0.002); ft.text(str(r_ * 4 + c_ + 1), 0.100, 0.0, 0.0, blue(), tilt, z=0.014); studs([(ft.at(u * hw * 0.82, v * hh * 0.80, 0.013), ft.n) for u in (-1, 1) for v in (-1, 1)], s.steel, tilt, r=0.010); ft.stain('rust', 0, 0.07, 0.17, 0.26, tilt, -90, z=0.0155)
            if r_: f = Face((-0.26, y - hw, z + hh), (0.18, y - hw, z + hh), (0.18, y + hw, z + hh), (-0.26, y + hw, z + hh)); Face((0.18, y - hw, z + hh), (0.46, y - hw, z + hh), (0.46, y + hw, z + hh), (0.18, y + hw, z + hh)).text(str(c_ + 5), 0.17, 0.0, 0, white(), tilt, -90, z=0.013); ((x1 and (r_, c_) in spent) and Face((0.46, y - hw, z + hh), (x1, y - hw, z + hh), (x1, y + hw, z + hh), (0.46, y + hw, z + hh)).stain('soot', 0.07, 0, 0.42, 0.40, tilt, 180, z=0.022))
            lathe([(0.10, 0), (0.10, -0.02), (0.07, -0.035), (0.06, -0.015)], s.dark, tilt, (x0 + 0.004, y, z), 'X', n=18); mz.append(tuple(X @ Vector((x1 + 0.05, y, z))))
    # cage holding the eight together: angle iron hoops, tie rods, lifting eyes
    ty, tz0, tz1 = wy * 2 + 0.008, -wz + 0.005, wz + 0.036; hoops = []
    for x in (-0.585, -0.26, 0.165, 0.475): hoops += [((x, -ty, tz1), (x, ty, tz1), 0.040, 0.026), ((x, -ty, tz0), (x, -ty, tz1), 0.040, 0.026), ((x, ty, tz0), (x, ty, tz1), 0.040, 0.026), ((x, -ty, tz0), (x, ty, tz0), 0.040, 0.026)]
    bars(hoops, s.gunmetal, tilt, bevel=0.004); bolts([(x, v, tz1 + 0.016) for x in (-0.585, -0.26, 0.165, 0.475) for v in (-0.70, -0.372, 0.0, 0.372, 0.70)], s.steel, tilt, r=0.011, h=0.012, n=6); [torus(0.032, 0.008, (x, v, tz1 + 0.030), s.steel, tilt, 'Y', n=14, seg=5) for x in (-0.585, 0.475) for v in (-0.56, 0.56)]
    for sd in (-1, 1): bars([((-0.585, sd * (ty + 0.014), 0.02), (0.475, sd * (ty + 0.014), 0.02), 0.012, 0.07)], s.enamel2, tilt, bevel=0.003); conduit([(-0.56, sd * (ty + 0.02), 0.19), (0.40, sd * (ty + 0.02), 0.19)], tilt, 0.010, s)
    # rear: harness from the pedestal, junction box, interrogator aerial, optical head, stowed cover
    for i in range(4): cable([(-0.20, -0.24 + i * 0.16, 0.10), (-0.46, -0.26 + i * 0.17, 0.05 + 0.015 * (i % 2)), (-0.665, -0.34 + i * 0.22, -0.02), (-0.70, -0.40 + i * 0.27, 0.03), (-0.625, -0.42 + i * 0.28, 0.09)], 0.012, s.rubber, t)
    J = slab(-0.50, -0.30, -0.69, -0.42, tz1, tz1 + 0.10, tilt, lambda a, i: s.enamel2, rivets=0, core=s.dark); louvres(J['top', 0], 0.14, 0.12, 5, tilt, s=s, spin=90); tag(ball(0.012, (-0.295, -0.46, tz1 + 0.06), alamp(), tilt, n=8), True); rod([(-0.40, 0.50, tz1), (-0.40, 0.50, tz1 + 0.20)], 0.014, s.dark, tilt); box((0.030, 0.26, 0.10), (-0.39, 0.50, tz1 + 0.20), s.enamel, tilt, rot=(0, -12, 12), bevel=0.004); many([((0.006, 0.24, 0.010), (-0.371, 0.503, tz1 + 0.20 + z), (0, -12, 12)) for z in (-0.028, 0, 0.028)], s.dark, tilt)
    box((0.10, 0.085, 0.075), (0.36, -0.02, tz1 + 0.055), s.dark, tilt, bevel=0.005); cyl(0.026, 0.02, (0.415, -0.02, tz1 + 0.058), s.glass, tilt, 'X', n=14, bevel=0.003); cable([(0.31, -0.02, tz1 + 0.05), (0.16, 0.02, tz1 + 0.035), (-0.10, -0.20, tz1 + 0.03), (-0.30, -0.50, tz1 + 0.05)], 0.007, s.rubber, tilt); roll((-0.42, -0.14, tz1 + 0.045), (-0.42, 0.28, tz1 + 0.045), 0.045, tilt, gtarp(s), s, 3); insp((0.50, -ty - 0.02, 0.10), tilt, (0, 80, -30), (0.05, 0.034))
    return dict(hull=h, turret=t, static=True, mount=(0, 0, 1.13), muzzles=[tuple(round(c, 3) for c in m) for m in sorted(mz, key=lambda m: (-m[2] > -0.5, abs(m[1])))], drum=(0.56, 0.80), size=1.5, tilt=tilt, walls=walls, crate=crate, wreck=wreck_tariff)

def ledger(h=None, t=None):
    """Searchlight tower: tapering angle-iron lattice, caged ladder, grated platform, sandbagged foot with its own generator; a drum lamp on a yoke."""
    h, t = h or root('hull'), t or root('turret'); H = 3.28; half = lambda z: 0.47 + (0.235 - 0.47) * z / H
    concrete([(-0.74, -0.70), (0.66, -0.74), (0.76, -0.60), (0.74, 0.70), (0.62, 0.76), (-0.70, 0.72)], 0.0, 0.085, h, 0.985, 0.48, 0.014, 2.4); crack([(-0.70, 0.20), (-0.30, 0.06), (-0.10, -0.30), (0.10, -0.72)], 0.088, h); rubble(0.10, -0.80, 0.16, 8, h, size=(0.014, 0.04)); legs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; Zs = [0.16, 0.78, 1.36, 1.90, 2.40, 2.86, H]
    C = lambda q, z: (legs[q % 4][0] * half(z), legs[q % 4][1] * half(z), z)
    for q in range(4): x, y, _ = C(q, 0.1); concrete([(x - 0.125, y - 0.125), (x + 0.125, y - 0.125), (x + 0.125, y + 0.125), (x - 0.125, y + 0.125)], 0.07, 0.145, h, 0.86, 0.56, 0.006, 5, 2); box((0.17, 0.17, 0.016), (x, y, 0.152), M.oxide, h, bevel=0.003); bolts([(x + a * 0.060, y + b * 0.060, 0.170) for a in (-1, 1) for b in (-1, 1)], M.steel, h, r=0.012, h=0.026, n=6)
    # legs in two lengths with fish plates, horizontals, crossed braces; one brace is gone and one is bowed
    L = []
    for q in range(4):
        sx, sy = legs[q]
        for z0, z1 in ((0.15, 1.36), (1.36, 2.40), (2.40, H)): a, b = Vector(C(q, z0)), Vector(C(q, z1)); L += [(tuple(a), tuple(b), 0.050, 0.050)]
    g = M.enamel2; legsL = []
    for a, b, w, d in L:
        a, b = Vector(a), Vector(b); sx, sy = math.copysign(1, a.x), math.copysign(1, a.y); dd = b - a; R = dd.to_track_quat('X', 'Y').to_matrix(); c = (a + b) / 2; legsL += [((dd.length, 0.050, 0.009), tuple(c + Vector((-sx * 0.022, 0, 0))), Matrix((dd.normalized(), Vector((1, 0, 0)), Vector((0, 1, 0)))).transposed()), ((dd.length, 0.050, 0.009), tuple(c + Vector((0, -sy * 0.022, 0))), Matrix((dd.normalized(), Vector((0, 1, 0)), Vector((-1, 0, 0)))).transposed())]
    tag(many(legsL, M.enamel, h, bevel=0.002), tint=0.56); hz, br = [], []
    for i, z in enumerate(Zs):
        for q in range(4):
            a, b = C(q, z), C(q + 1, z)
            if i: hz.append((a, b, 0.030, 0.026))
            if i == len(Zs) - 1: continue
            zz = Zs[i + 1]
            for e, (u, v) in enumerate(((C(q, z), C(q + 1, zz)), (C(q + 1, z), C(q, zz)))):
                if (q, i, e) == (0, 3, 1): continue
                off = 0.010 if e else -0.004; n = Vector(((0, -1), (1, 0), (0, 1), (-1, 0))[q]).to_3d() * off; u, v = Vector(u) + n, Vector(v) + n
                if (q, i, e) == (0, 1, 0): mid = (u + v) / 2 + Vector((0.02, -0.055, -0.02)); br += [(tuple(u), tuple(mid), 0.024, 0.010), (tuple(mid), tuple(v), 0.024, 0.010)]
                else: br.append((tuple(u), tuple(v), 0.024, 0.010))
    bars(hz, M.enamel, h, bevel=0.002); tag(bars(br, g, h, bevel=0.001), tint=0.56); gus = []; gb = []
    for i, z in enumerate(Zs[1:-1]):
        for q in range(4):
            for e in (0, 1): nx, ny = ((0, -1), (1, 0), (0, 1), (-1, 0))[(q - e) % 4]; x, y, _ = C(q, z); sx, sy = legs[q]; cx, cy = x - (sx * 0.045 if nx == 0 else 0) + nx * 0.008, y - (sy * 0.045 if ny == 0 else 0) + ny * 0.008; gus.append(((0.12 if nx == 0 else 0.008, 0.12 if ny == 0 else 0.008, 0.10), (cx, cy, z), (0, 0, 0))); gb += [((cx + (u if nx == 0 else 0) + nx * 0.006, cy + (u if ny == 0 else 0) + ny * 0.006, z + w), (nx, ny, 0)) for u in (-0.035, 0.035) for w in (-0.03, 0.03)]
    many(gus, M.enamel, h, bevel=0.001); studs(gb, M.steel, h, r=0.008)
    # station plates: cobalt, numbered, on the two faces you read it from
    f = Face((-half(1.2) - 0.02, -half(1.2) - 0.030, 1.00), (half(1.2) + 0.02, -half(1.2) - 0.030, 1.00), (half(1.6) + 0.02, -half(1.6) - 0.030, 1.62), (-half(1.6) - 0.02, -half(1.6) - 0.030, 1.62))
    # ladder on the south face, hooped above the first bay
    sy = lambda z: -half(z) - 0.065; lx = -0.115; W2 = 0.085; pts = [0.10 + 0.125 * i for i in range(27)]; [rod([(lx + e * W2, sy(0.09), 0.09), (lx + e * W2, sy(1.7), 1.7), (lx + e * W2, sy(H) , H + 0.02), (lx + e * W2, sy(H) + 0.01, H + 0.26)], 0.0085, M.steel, h) for e in (-1, 1)]; bars([((lx - W2, sy(z), z), (lx + W2, sy(z) + RNG.uniform(-0.002, 0.002), z + (0.02 if i == 9 else 0)), 0.011, 0.011) for i, z in enumerate(pts) if i != 14], M.steel, h); bars([((lx + e * W2, sy(z), z), (lx + e * W2, -half(z), z), 0.012, 0.010) for z in Zs[1:] for e in (-1, 1)], M.dark, h)
    for z in (1.55, 1.95, 2.35, 2.75, 3.12): rod([(lx + W2 * 1.0 * math.cos(D(a)) * 1.25, sy(z) - 0.005 - 0.145 * math.sin(D(a)) ** 0.8 if a not in (0, 180) else sy(z), z) for a in range(0, 181, 20)], 0.0055, M.steel, h)
    for a in (40, 90, 140): rod([(lx + W2 * math.cos(D(a)) * 1.25, sy(z) - 0.005 - 0.145 * math.sin(D(a)) ** 0.8, z) for z in (1.55, 2.35, 3.12)], 0.0045, M.steel, h)
    # cobalt number plates on the south and east bays, clear of the ladder
    for (a, b, z0, z1, side) in ((0.0, 1, 0.86, 1.28, 's'), (0.0, 1, 1.46, 1.82, 'e')):
        e0, e1 = half(z0) + 0.028, half(z1) + 0.028; q = [(0.005, -e0, z0), (e0 - 0.03, -e0, z0), (e1 - 0.03, -e1, z1), (0.005, -e1, z1)] if side == 's' else [(e0, -e0 + 0.04, z0), (e0, e0 - 0.04, z0), (e1, e1 - 0.04, z1), (e1, -e1 + 0.04, z1)]; p_ = panel(Face(*q), M.cobalt, h, rivets=0.10, amp=0.008, tint=0.56); p_.text('L7', 0.20, 0, 0.0, white(), h); p_.stain('rust', 0, p_.h * 0.46, p_.h * 0.9, p_.w * 0.9, h, -90)
    # feeder bundle down the north-east leg, junction box half way
    for i in range(3): cable([(half(H) + 0.02, 0.12 - i * 0.03, H), (half(2.4) + 0.025, 0.16 - i * 0.03, 2.4), (half(1.36) + 0.028, 0.22 - i * 0.03, 1.36), (half(0.3) + 0.03, 0.26 - i * 0.03, 0.30), (0.56, 0.22 - 0.04 * i, 0.10), (0.70, 0.06 - 0.03 * i, 0.10)], 0.011, M.rubber, h)
    B_ = slab(0.0, 0.16, -half(2.1) - 0.10, -half(2.1) - 0.02, 2.02, 2.22, h, lambda a, i: M.enamel2, rivets=0); B_['-y', 0].text('!', 0.12, 0, 0, M.hazard, h)
    # platform: angle frame, open grating, toe boards in cobalt and enamel, handrail with one panel of mesh, trapdoor over the ladder
    w = 0.46; zt = H + 0.035; bars([((-w, y, H), (w, y, H), 0.04, 0.05) for y in (-w, -0.16, 0.16, w)] + [((x, -w, H), (x, w, H), 0.04, 0.05) for x in (-w, w)] + [((sx * half(2.95), sy_ * half(2.95), 2.95), (sx * 0.43, sy_ * 0.43, H - 0.02), 0.030, 0.030) for sx in (-1, 1) for sy_ in (-1, 1)], M.dark, h, bevel=0.002)
    many([((2 * w, 0.006, 0.020), (0, -w + 0.030 + i * 0.0405, zt), (0, 0, 0)) for i in range(22) if not (-w + 0.030 + i * 0.0405 < -0.22 and False)], M.steel, h); many([((0.006, 2 * w, 0.014), (-w + 0.08 + i * 0.115, 0, zt), (0, 0, 0)) for i in range(7)], M.steel, h); box((0.27, 0.22, 0.010), (lx, -0.35, zt + 0.018), M.gunmetal, h, rot=(0, 0, 2), bevel=0.002); [panel(flat(sx * 0.345, y, zt + 0.012, 0.225, 0.29), M.cobalt if (sx, y) != (1, 0.305) else M.enamel2, h, t=0.010, rivets=0.09, amp=0.006, tint=0.60) for sx in (-1, 1) for y in (-0.305, 0.0, 0.305)]
    toe = {'s': Face((-w, -w, H - 0.03), (w, -w, H - 0.03), (w, -w, H + 0.11), (-w, -w, H + 0.11)), 'n': Face((w, w, H - 0.03), (-w, w, H - 0.03), (-w, w, H + 0.11), (w, w, H + 0.11)), 'e': Face((w, -w, H - 0.03), (w, w, H - 0.03), (w, w, H + 0.11), (w, -w, H + 0.11)), 'w': Face((-w, w, H - 0.03), (-w, -w, H - 0.03), (-w, -w, H + 0.11), (-w, w, H + 0.11))}
    for key, f in toe.items():
        for i in range(2): a, b = (-w, 0.0) if i == 0 else (0.0, w); q = Face(f.at(a, -0.07), f.at(b, -0.07), f.at(b, 0.07), f.at(a, 0.07)); panel(q, M.cobalt if (key in 'sn') == (i == 0) or key == 'e' else M.enamel, h, t=0.012, rivets=0.11, amp=0.007, tint=0.55); q.stain('rust', 0, 0.06, 0.13, 0.4, h, -90)
    toe['s'].paint(lambda u, v: ((u + v) / 0.10) % 1 < 0.5, 0.40, 0.11, yellow(), h, 0.23, 0, 0.0145, 0.010, 0.06)
    pr = [(-w, -w), (0.02, -w), (w, -w), (w, 0), (w, w), (0, w), (-w, w), (-w, 0)]
    for x, y in pr: rod([(x, y, H), (x * 1.01 + RNG.uniform(-0.008, 0.008), y * 1.01 + RNG.uniform(-0.008, 0.008), H + 0.46)], 0.0075, M.steel, h)
    for z in (0.27, 0.46): rod([(0.02, -w, H + z), (w, -w, H + z), (w * 1.02, 0.0, H + z - 0.012), (w, w, H + z), (0, w, H + z), (-w, w, H + z), (-w, 0.02, H + z - 0.006), (-w, -w, H + z)], 0.0072, M.steel, h)
    caged((0.44, -0.46, H + 0.46), h, 0.026); box_ammo((0.20, 0.12, 0.10), (0.30, 0.34, zt + 0.01), h, M.enamel2, 8); rope_coil((-0.33, 0.33, zt + 0.01), 0.075, h, M.rubber, 3, 0.011)
    # foot: sandbags on three sides, generator, drum, meter, warning lamps, guy wires to pickets
    bags([(-0.40, -0.96, 0), (-0.80, -0.84, 0), (-0.96, -0.42, 0), (-0.98, 0.2, 0), (-0.95, 0.72, 0)], 4, h, seed=2, drop=0.07, lean=-0.03); bags([(0.36, 0.98, 0), (-0.10, 1.0, 0), (-0.62, 0.96, 0)], 3, h, seed=12, drop=0.10); bags([(0.96, 0.82, 0), (0.80, 0.98, 0), (0.60, 1.0, 0)], 2, h, seed=4)
    genset((1.02, 0.10, 0.0), 90 - 6, h); cable([(1.04, -0.24, 0.10), (0.90, -0.42, 0.02), (0.64, -0.30, 0.095), (0.56, -0.02, 0.10)], 0.015, M.rubber, h); drum((1.12, -0.48, 0.0), h, M.rust2, 0.12, 0.39); can((0.94, -0.56, 0.0), h, M.enamel2, (0, 0, 30)); meter((0.24, -0.66, 0.085), 3, h); conduit([(0.24, -0.60, 0.12), (0.30, -0.50, 0.10), (half(0.3), -half(0.3) + 0.06, 0.14)], h, 0.010); caged((0.62, -0.66, 0.085), h, 0.030); caged((-0.66, 0.60, 0.085), h, 0.030)
    for ax, ay, sx, sy_ in ((1.22, -1.06, 1, -1), (-1.22, -1.02, -1, -1), (-1.18, 1.22, -1, 1), (1.22, 1.22, 1, 1)): x, y, z = sx * half(2.4), sy_ * half(2.4), 2.40; cable([(x, y, z), ((x + ax) / 2, (y + ay) / 2, z / 2 - 0.035), (ax, ay, 0.10)], 0.0042, M.steel, h, 8); rod([(ax - sx * 0.03, ay - sy_ * 0.03, -0.02), (ax + sx * 0.015, ay + sy_ * 0.015, 0.12)], 0.012, M.oxide, h)
    trench((-0.10, -0.74, 0), (0.02, -1.22, 0), h, gone=(1,)); f = flat(0, 0, 0.088, 1, 1); f.stain('rust', -0.4, -0.45, 0.4, 0.3, h, 30, z=0); cyl(0.20, 0.06, (0, 0, H + 0.06), M.dark, h, n=28, bevel=0.005)
    # ------------------------------------------------ lamp head
    s = T; cyl(0.17, 0.045, (0, 0, 0.022), s.dark, t, n=28, bevel=0.004); bolts([(0.145 * math.cos(D(a)), 0.145 * math.sin(D(a)), 0.05) for a in range(0, 360, 45)], s.steel, t, r=0.009, h=0.012, n=6); box((0.15, 0.74, 0.035), (0, 0, 0.065), s.enamel2, t, bevel=0.005)
    for sd in (-1, 1): prism([(-0.085, 0.05), (0.085, 0.05), (0.045, 0.47), (-0.045, 0.47)], 0.020, (0, sd * 0.365, 0), s.enamel2, t, axis='Y', bevel=0.004); cyl(0.048, 0.045, (0, sd * 0.390, 0.405), s.dark, t, 'Y', n=18, bevel=0.005); bars([((0.07, sd * 0.35, 0.075), (0.02, sd * 0.35, 0.32), 0.02, 0.012)], s.dark, t)
    torus(0.060, 0.007, (0, -0.435, 0.405), s.steel, t, 'Y', n=20, seg=5); [rod([(0.058 * math.cos(D(a)), -0.435, 0.405 + 0.058 * math.sin(D(a))), (-0.058 * math.cos(D(a)), -0.435, 0.405 - 0.058 * math.sin(D(a)))], 0.0045, s.steel, t) for a in (20, 110)]
    d = group(t, (0, 0, 0.405), (0, 4, 0)); R = 0.300
    for i in range(12):         # drum rolled from twelve strakes, cobalt band amidships
        a0, a1 = i * 30, i * 30 + 30
        for x0, x1, m in ((-0.27, -0.06, s.enamel), (-0.06, 0.11, s.cobalt), (0.11, 0.25, s.enamel if i % 5 else s.enamel2)):
            q = lambda x, a: (x, R * math.cos(D(a)), R * math.sin(D(a))); panel(Face(q(x0, a0), q(x1, a0), q(x1, a1), q(x0, a1)) if False else Face(q(x1, a0), q(x0, a0), q(x0, a1), q(x1, a1)), m, d, t=0.010, off=0.0, gap=0.001, rivets=0, amp=0.004, tint=0.52)
    cyl(R * 0.955, 0.50, (-0.01, 0, 0), s.dark, d, 'X', n=24, bevel=0); bolts_x = [((x, (R + 0.013) * math.cos(D(a)), (R + 0.013) * math.sin(D(a))), (0, math.cos(D(a)), math.sin(D(a)))) for x in (-0.25, -0.075, 0.125, 0.232) for a in range(0, 360, 15)]; studs(bolts_x, s.steel, d, r=0.0075); [torus(R + 0.012, 0.009, (x, 0, 0), s.enamel2, d, 'X', n=36, seg=5) for x in (-0.06, 0.11)]
    lathe([(R + 0.004, 0.235), (R + 0.034, 0.245), (R + 0.034, 0.285), (R - 0.02, 0.290), (R - 0.03, 0.262), (R - 0.03, 0.235)], s.dark, d, axis='X', n=40, closed=True); studs([((0.290, (R + 0.016) * math.cos(D(a)), (R + 0.016) * math.sin(D(a))), (1, 0, 0)) for a in range(0, 360, 30)], s.steel, d, r=0.010)
    tag(ball(R - 0.028, (0.215, 0, 0), hot(), d, n=32, rot=(0, 90, 0), cut=0, scale=(1, 1, 0.40)), True); arc = lambda a, e=0.012: [(0.215 + 0.40 * 0.272 * math.cos(D(w)) + e, 0.275 * math.sin(D(w)) * math.cos(D(a)), 0.275 * math.sin(D(w)) * math.sin(D(a))) for w in range(-90, 91, 15)]; [rod(arc(a), 0.0050, s.dark, d) for a in (0, 60, 120)]; torus(0.165, 0.0050, (0.215 + 0.109 * 0.80 + 0.012, 0, 0), s.dark, d, 'X', n=26, seg=5)
    lip = lathe([(R + 0.026, 0.275), (R + 0.032, 0.275), (R + 0.040, 0.335), (R + 0.034, 0.335)], s.enamel2, d, axis='X', n=12, closed=True, a0=115, a1=245); rk.bm_fix(lip); dent(lip, 0.005, 5, 1)
    for i in range(6): cyl(R * (0.90 - i * 0.035), 0.012, (-0.285 - i * 0.026, 0, 0), s.dark if i % 2 else s.gunmetal, d, 'X', n=28, bevel=0.002)
    cyl(0.09, 0.07, (-0.45, 0, 0), s.enamel2, d, 'X', n=18, bevel=0.006); grille_y = flat(-0.16, 0, R + 0.012, 0.16, 0.14); panel(grille_y, s.enamel2, d, off=-0.004, t=0.030, rivets=0.06, amp=0.002); louvres(Face(*[(p.x, p.y, p.z + 0.012) for p in grille_y.p]), 0.12, 0.10, 4, d, s=s, spin=90); flat(0.025, 0, R + 0.012, 0.16, 0.2).text('7', 0.14, 0, 0, white(), d, -90, z=0.002)
    cable([(-0.46, 0.03, -0.02), (-0.50, 0.10, -0.20), (-0.30, 0.16, -0.34), (-0.08, 0.10, -0.34)], 0.014, s.rubber, d); rod([(0.0, 0.10, R + 0.01), (0.0, 0.10, R + 0.045), (0.0, -0.10, R + 0.045), (0.0, -0.10, R + 0.01)], 0.006, s.steel, d); flat(-0.2, 0.0, R + 0.02, 1, 1).stain('soot', 0.05, 0, 0.20, 0.2, d, 180, z=0); insp((0.02, 0.385, 0.16), t, (0, 70, 60)); flat(0, 0, 0, 1, 1)
    z = 0.405 - math.sin(D(4)) * 0.32; return dict(hull=h, turret=t, static=True, mount=(0, 0, H + 0.09), muzzles=[(0.33, 0, round(z, 3))], turretLamps=[[0.33, 0, round(z, 3)]], drum=(0.29, 0.66), size=1.25, wreck=wreck_ledger)

# ================================================================ how they die: break the model into pieces first, then hand it to the shared fire in rigs_kit
def moved(g, pivot, d=(0, 0, 0), rot=(0, 0, 0)):
    """Push a group about a point of its own."""
    p = Vector(pivot); g.matrix_basis = Matrix.Translation(p + Vector(d)) @ (Matrix.Rotation(D(rot[2]), 4, 'Z') @ Matrix.Rotation(D(rot[1]), 4, 'Y') @ Matrix.Rotation(D(rot[0]), 4, 'X')) @ Matrix.Translation(-p) @ g.matrix_basis; bpy.context.view_layer.update(); return g
def adopt(objs, g):
    bpy.context.view_layer.update()
    for o in objs: W = o.matrix_world.copy(); o.parent = g; o.matrix_parent_inverse = Matrix(); o.matrix_basis = g.matrix_world.inverted() @ W
def snap(objs, co, no, parent, rag=0.04):
    """Break parts across a plane. Whole parts go to one side or the other; the ones it crosses are cut, each a little out of line. Returns the group holding the +no side."""
    g = group(parent); co, no = Vector(co), Vector(no).normalized(); far = []; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        if o.type == 'CURVE':
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); q = bpy.data.objects.new('c', me); bpy.context.scene.collection.objects.link(q); q.parent = o.parent; q.matrix_parent_inverse = o.matrix_parent_inverse.copy(); q.matrix_basis = o.matrix_basis.copy(); [q.__setitem__(a, o[a]) for a in ('tint', 'loose') if a in o]; bpy.data.objects.remove(o); o = q; bpy.context.view_layer.update()
        W = o.matrix_world; c = co + no * RNG.uniform(-rag, rag); ds = [(W @ v.co - c).dot(no) for v in o.data.vertices]
        if not ds or max(ds) <= 0: continue
        if min(ds) >= 0: far.append(o); continue
        b = o.copy(); b.data = o.data.copy(); bpy.context.scene.collection.objects.link(b); I = W.inverted(); n = (W.to_3x3().transposed() @ no).normalized()
        for x, sg in ((o, 1), (b, -1)):
            bm = bmesh.new(); bm.from_mesh(x.data); r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=I @ c, plane_no=n * sg, clear_outer=True); e = [q for q in r['geom_cut'] if isinstance(q, bmesh.types.BMEdge)]
            if e: bmesh.ops.holes_fill(bm, edges=e, sides=0)
            bm.to_mesh(x.data); bm.free()
        far.append(b)
    bpy.context.view_layer.update(); adopt(far, g); bpy.context.view_layer.update(); return g
def ragged(p, n, r, parent, count=7, L=0.14, m=None):
    """Torn skin, bent frames and loose wire standing out of a break."""
    n = Vector(n).normalized(); a = n.orthogonal().normalized(); b = n.cross(a)
    for i in range(count):
        u = i * 6.283 / count + RNG.uniform(-.3, .3); o = Vector(p) + (a * math.cos(u) + b * math.sin(u)) * r * RNG.uniform(0.7, 1.0); l = L * RNG.uniform(0.4, 1.2); d = (n + (a * math.cos(u) + b * math.sin(u)) * RNG.uniform(-0.5, 0.6) + Vector((0, 0, RNG.uniform(-.3, .2)))).normalized()
        if i % 2: hose([tuple(o - d * 0.03), tuple(o + d * l * 0.6), tuple(o + d * l + Vector((RNG.uniform(-.04, .04), RNG.uniform(-.04, .04), -0.05)))], RNG.choice((0.005, 0.007, 0.010)), m or M.oxide, parent)
        else: t = d.cross(Vector((RNG.uniform(-1, 1), RNG.uniform(-1, 1), 0.3))).normalized() * L * RNG.uniform(0.15, 0.32); q = [o - t, o + t, o + d * l + t * 0.4, o + d * l * 0.8 - t * 0.2]; x = mesh([tuple(c) for c in q], [(0, 1, 2, 3)], m or M.rust2, parent); x.modifiers.new('s', 'SOLIDIFY').thickness = 0.010
def sooty(hits, floor=0.0):
    """Concrete and sacking do not rust: soot spreads out from the fires and the rest keeps its colour. Marks the paints so the steel treatment leaves them alone."""
    for m in bpy.data.materials:
        n = m.name.split('.')[0]
        if not m.use_nodes or n in ('crack',) or not (n.startswith('g_sack') or n == conc().name.split('.')[0]): continue
        m['charred'] = True; g = rk._Nodes.__new__(rk._Nodes); g.m, g.t = m, m.node_tree; g.bsdf = b = g.t.nodes['Principled BSDF']; i = b.inputs['Base Color']; src = i.links[0].from_socket if i.links else tuple(i.default_value); pos = g.new('NewGeometry').outputs['Position']; n1, n2 = g.noise(pos, 1.7, 5, 0.6), g.noise(pos, 8, 5, 0.7); tot = floor
        for x, y, z, r in hits: d = g.math('DIVIDE', g.new('VectorMath', pos, (x, y, z), operation='DISTANCE').outputs['Value'], r); d = g.math('ADD', d, g.math('ADD', g.math('MULTIPLY', g.math('SUBTRACT', n1, 0.5), 1.3), g.math('MULTIPLY', g.math('SUBTRACT', n2, 0.5), 0.6))); tot = g.math('MAXIMUM', tot, g.math('MULTIPLY', g.ramp(d, 1.25, 0.35), 0.90))
        for l in list(i.links): g.t.links.remove(l)
        g.put(i, g.mix(tot, g.mix(0.22, src, srgb('#5B5348')), srgb('#191614')))
def still(s, i, parent, bend=0, drop=0, lose=()):
    """A dead rotor standing on its shaft: blades drooped, one or two snapped short."""
    g = group(parent, s['rotor']['mounts'][i]); s['rotor']['build'](g); kids = [c for c in g.children if c.type == 'EMPTY']
    for j, c in enumerate(kids):
        if j in lose: [bpy.data.objects.remove(o) for o in list(c.children_recursive) if max(o.dimensions) > 0.05]; continue
        c.rotation_euler.y = D(bend * RNG.uniform(0.4, 1.4)); c.rotation_euler.z += D(RNG.uniform(-9, 9))
    g.rotation_euler.z = D(drop); return g
def at(g, p): bpy.context.view_layer.update(); return tuple(g.matrix_world @ Vector(p))
def put(o, loc, rot): o.parent_type = 'OBJECT'; o.location = loc; o.rotation_euler = [D(a) for a in rot]
def keep(h):
    """The shared fire throws away everything tagged loose. Steel rod outlives it; rubber, webbing and lamps do not."""
    for o in parts(h):
        if o.type == 'CURVE' and o.get('loose') and o.data.materials and not any(w in o.data.materials[0].name for w in ('rubber', 'leather', 'rope', 'canvas', 'red')): del o['loose']
def innards(p, r, parent, n=4):
    """What you see down a burnt hole: ribs, a sagging pipe, grey ash."""
    m = simple('g_rib', '#4A3F36', rough=1, spec=0.1); ash = simple('g_ash', '#4F4A43', rough=1, spec=0); m['charred'] = ash['charred'] = True; x, y, z = p
    bars([((x + r * (i / (n - 1) * 2 - 1) * 0.8, y - r, z - r * 0.35 + RNG.uniform(-0.02, 0.02)), (x + r * (i / (n - 1) * 2 - 1) * 0.8 + RNG.uniform(-0.02, 0.02), y + r, z - r * 0.35 + RNG.uniform(-0.02, 0.02)), r * 0.10, r * 0.14) for i in range(n)], m, parent); hose([(x - r, y + r * 0.2, z - r * 0.3), (x, y - r * 0.1, z - r * 0.55), (x + r, y + r * 0.3, z - r * 0.35)], r * 0.09, m, parent)
    o = mesh([(x + r * 1.2 * math.cos(a * 0.6283), y + r * 1.2 * math.sin(a * 0.6283), z - r * 0.85) for a in range(10)], [tuple(range(10))], ash, parent); return dent(o, r * 0.15, 8 / max(r, 0.1) * 0.3, 4, 3)
def flatout(s, h, z=0.0): h.rotation_euler = (0, 0, 0); h.location.z = z; bpy.context.view_layer.update()

def wreck_notary(s):
    """Came down on one corner: an arm torn off and lying beside it, skids flat, battery burnt out through the lid."""
    h = s['hull']; arm = s['arms']; m = s['rotor']['mounts']; s['id'] = 'notary'
    for i, lose in ((0, (1,)), (2, ()), (3, (0,))): still(s, i, arm[i], 10, 35 + i * 50, lose)
    [bpy.data.objects.remove(o) for o in [c for c in h.children if c.type == 'CURVE' and c.bound_box and min(b[2] for b in c.bound_box) < 0.06]]; keep(h)
    moved(arm[1], (*m[1][:2], 0.25), (0.16, -0.20, -0.155), (-11, 8, 48)); ragged((0.12, -0.08, 0.22), (0.7, -0.7, 0), 0.02, h, 5, 0.09); moved(arm[3], (-0.10, -0.066, 0.22), (0, 0, 0), (15, -10, 9)); moved(arm[0], (0.10, 0.066, 0.22), (0, 0, 0), (-4, 13, -7))
    body = group(h); adopt([c for c in h.children if c not in (body, arm[1])], body); moved(body, (0, 0, 0.1), (0, 0, -0.165), (9, 10, 24)); innards((-0.05, 0, 0.375), 0.08, body, 3); s['blast'] = [(*at(body, (-0.05, 0.0, 0.385)), 0.072)]; y = rk.burn(s)
    for i, o in enumerate(parts(y)):       # a drone sheds small stuff
        if i % 5 > 1: bpy.data.objects.remove(o); continue
        c = sum((Vector(b) for b in o.bound_box), Vector()) / 8; o.matrix_basis = Matrix.Translation((o.matrix_basis @ c) * Vector((0.9, 0.9, 0.5)).x - Vector((0, 0, (o.matrix_basis @ c).z * 0.4))) @ o.matrix_basis.to_3x3().to_4x4() @ Matrix.Diagonal((0.5, 0.5, 0.5, 1)) @ Matrix.Translation(-c)
    return y
def wreck_summons(s):
    """Belly-landed and broke its back: tail lying askew, starboard shroud torn off and flung flat, port one folded, engine bay burnt through."""
    h = s['hull']; s['id'] = 'summons'; pod = s['pods']; m = s['rotor']['mounts']; port, stb = pod
    still(s, 0, port, 7, 20, (2,)); still(s, 1, stb, 9, 60, (0, 3)); parts_ = [o for o in parts(h) if not any(o in p.children_recursive for p in pod)]
    tail = snap(parts_, (-1.06, 0, 0.5), (-1, 0.22, -0.1), h, 0.05); ragged((-1.10, 0, 0.48), (-1, 0.2, 0), 0.22, h, 11, 0.20); ragged((-1.14, 0, 0.45), (1, -0.2, 0), 0.20, tail, 8, 0.16); moved(tail, (-1.10, 0, 0.40), (-0.20, 0.16, -0.16), (-13, -9, 23))
    out_ = snap(parts(port), (0.0, 1.62, 0.5), (0.35, 1, 0.1), h, 0.03); moved(out_, (0.1, 1.85, 0.5), (0.13, 0.22, -0.34), (-26, 9, -12)); moved(port, (0, 0.45, 0.47), (0, 0.0, -0.02), (-11, 0, 4)); ragged((-0.02, -0.36, 0.48), (0, -1, 0), 0.07, h, 8, 0.20)
    body = group(h); adopt([c for c in h.children if c not in (body, stb, out_)], body); moved(body, (0, 0, 0.2), (0, 0, -0.17), (-7, 3, 0)); moved(stb, (*m[1][:2], 0.45), (-0.34, -0.30, -0.34), (9, -6, 37))
    keep(h); innards((-0.28, 0.02, 0.86), 0.25, body, 5); b = [at(body, q) for q in ((-0.28, 0.02, 0.90), (0.98, -0.12, 0.66))]; s['blast'] = [(*b[0], 0.27), (*b[1], 0.13)]; s['bleach'] = [(*at(body, (-1.0, 0.05, 0.6)), 0.22)]; y = rk.burn(s); h.rotation_euler = (0, 0, 0); h.location.z = -0.03; h.rotation_euler.z = y.rotation_euler.z = D(17); return y
def wreck_tollgun(s):
    """Ready rounds cooked off: roof gone, gunhouse jumped off its race and dropped with the tube in the dirt, a quarter of the plinth split away."""
    h, t = s['hull'], s['turret']; s.update(id='tollgun', slew=-52, slip=(0.17, -0.23), tilt=(13, 9), gun=(0.76, 0.185, 8), tblast=[(-0.06, 0.06, 0.43, 0.25)], bleach=[(-0.98, 0.80, 0.30, 0.26)]); sk = [o for o in parts(h) if o.data.materials and o.data.materials[0].name.startswith('g_sack')]
    cn = conc().name; big = [o for o in parts(h) if o.data.materials and o.data.materials[0].name == cn]; c = snap(big, (0.50, -0.46, 0.2), (0.80, -0.60, 0.0), h, 0.005); moved(c, (0.8, -0.7, 0), (0.07, -0.06, -0.02), (-6, 7, -4)); rubble(0.60, -0.56, 0.45, 26, h, size=(0.02, 0.075), z=0.05); rubble(1.25, -0.95, 0.40, 22, h, size=(0.015, 0.06)); rebar(0.52, -0.50, 0.36, 5, h, -40, 0.18)
    keep(h); keep(t); innards((-0.06, 0.06, 0.40), 0.22, t); gap = snap(sk, (-1.15, -0.62, 0), (0.45, -1, 0), h, 0.0); moved(gap, (-1.1, -0.8, 0), (-0.10, -0.14, -0.07), (9, 5, 12)); sooty([(0.1, -0.1, 0.5, 1.15), (-0.98, 0.80, 0.3, 0.75), (0.75, -0.75, 0.2, 0.8)], 0.22); y = rk.burn(s); flatout(s, h); return y
def wreck_tariff(s):
    """One canister went off in its box: the launcher has toppled off its pedestal, the outer pair blown clear, a wall unit flat on its back."""
    h, t = s['hull'], s['turret']; s.update(id='tariff'); t.parent = h; t.location = s['mount']; bpy.context.view_layer.update(); tl = s['tilt']; side = snap([o for o in parts(t)], at(tl, (0, 0.375, 0)), (0, 1, 0), h, 0.006)
    moved(side, (0, 0.56, 1.5), (-0.62, 0.36, -1.12), (24, 16, 64)); moved(t, (0, 0, 1.15), (0.50, -0.42, -0.64), (-34, 14, -27)); [bpy.data.objects.remove(o) for o in list(s['crate'].children_recursive)]; keep(h); [rk.scraps(group(h, (-0.78 + u, -0.90, 0.11)), 0.17, 13, [M.rust2, M.dark, M.oxide]) for u in (-0.14, 0.16)]; moved(s['walls'][3], (-0.30, 1.175, 0.09), (0.05, 0.10, 0.02), (82, 0, 6)); moved(s['walls'][0], (-1.30, -0.36, 0.09), (-0.05, 0, 0), (0, -17, 5))
    s['blast'] = [(*at(tl, (-0.12, 0.10, 0.33)), 0.22), (0.92, -0.80, 0.42, 0.13)]; s['bleach'] = [(*at(tl, (0.5, -0.4, 0.2)), 0.2), (0, 0, 1.0, 0.25)]; s['turret'] = None; ragged((0, 0, 1.06), (0, 0, 1), 0.24, h, 11, 0.20); innards(at(tl, (-0.12, 0.10, 0.29)), 0.19, h); rubble(-0.35, 1.45, 0.40, 18, h, size=(0.015, 0.05)); rubble(0.4, -0.4, 0.7, 20, h, size=(0.012, 0.045), z=0.11)
    sooty([(0.25, -0.20, 0.2, 1.15), (0.92, -0.80, 0.2, 0.75), (-0.6, 0.75, 0.2, 0.7), (-0.78, -0.90, 0.1, 0.55)], 0.20); y = rk.burn(s); s['turret'] = t; flatout(s, h); return y
def wreck_ledger(s):
    """Cut off at the second bay: the upper tower has gone over to the east and lies across the sand with its platform and drum smashed at the far end."""
    h, t = s['hull'], s['turret']; s.update(id='ledger'); t.parent = h; t.location = s['mount']; t.rotation_euler = (0, 0, D(-30)); bpy.context.view_layer.update()
    keep(h); keep(t)
    for o in [o for o in parts(h) if o.type == 'CURVE' and o.bound_box and min((o.matrix_world @ Vector(c)).z for c in o.bound_box) < 0.2 and max((o.matrix_world @ Vector(c)).z for c in o.bound_box) > 2.2 and max(abs((o.matrix_world @ Vector(c)).x) for c in o.bound_box) > 1.0]: bpy.data.objects.remove(o)      # guys have parted
    up = snap(parts(h) , (0, 0, 1.30), (0.22, 0.08, 1), h, 0.07); ang = -22; bpy.context.view_layer.update(); moved(up, (0.30, 0, 1.22), (0.04, 0, -0.14), (0, 0, 0)); p = Vector((0.34, 0, 1.08)); ax = Vector((-math.sin(D(ang)), math.cos(D(ang)), 0)); up.matrix_basis = Matrix.Translation(p) @ Matrix.Rotation(D(117), 4, ax) @ Matrix.Translation(-p) @ up.matrix_basis; bpy.context.view_layer.update()
    ragged((0.30, 0.25, 1.25), (0.4, 0.1, 1), 0.04, h, 5, 0.2); ragged((-0.30, -0.25, 1.25), (0.3, 0.1, 1), 0.04, h, 5, 0.2); e = at(up, (0, 0, 3.5)); cable([(0.6, 0.5, 0.02), (1.4, 0.9, 0.015), (2.0, 0.6, 0.015), (2.9, 0.9, 0.015)], 0.006, M.steel, h); cable([(-0.3, -0.6, 0.02), (-1.0, -1.1, 0.015), (-1.4, -0.9, 0.015)], 0.006, M.steel, h)
    s['blast'] = [(1.02, 0.10, 0.36, 0.14)]; s['bleach'] = [(0.2, 0.0, 1.1, 0.35), (*e, 0.3)]; s['turret'] = None; sooty([(0.2, 0.0, 0.1, 1.05), (1.0, 0.1, 0.1, 0.8)], 0.18); y = rk.burn(s); s['turret'] = t; flatout(s, h); return y

BUILD = dict(notary=notary, summons=summons, tollgun=tollgun, tariff=tariff, ledger=ledger)
# ================================================================ exporter
SILT = np.array([0.722, 0.659, 0.561], np.float32)
def author(): import authority as A; return A
def strip(r, samples=24, frames=8, subs=18, ss=2, haze=0.085):
    """Rotor strip: one blade period over the frames, each a run of blade angles weighted to the leading edge, over a faint disc."""
    author().fresh(samples); p = root('rotor'); RNG.seed(5); r['build'](p); settle(p); cell = r['cell']; col = bpy.data.collections.new('rot'); sc = bpy.context.scene; step = r['period'] / frames; sweep = max(36.0, step * 2.2)
    for o in [p] + list(p.children_recursive): [c.objects.unlink(o) for c in list(o.users_collection)]; col.objects.link(o)
    W, H = subs * cell, frames * cell
    for f in range(frames):
        for j in range(subs): e = bpy.data.objects.new('i', None); e.instance_type = 'COLLECTION'; e.instance_collection = col; e.location = ((j + 0.5) * cell - W / 2, H / 2 - (f + 0.5) * cell, 0); e.rotation_euler = (0, 0, D(f * step - sweep * j / (subs - 1))); sc.collection.objects.link(e)
    k.frame(W, H, ppu=k.PPU * ss); a = k.downscale(k._render(), ss); n = round(cell * k.PPU); w = np.linspace(1.0, 0.10, subs) ** 1.5; w /= w.sum(); yy, xx = np.mgrid[0:n, 0:n]; rad = np.hypot(xx - n / 2 + 0.5, yy - n / 2 + 0.5) / k.PPU; out = []
    for f in range(frames):
        t = np.stack([a[f * n:(f + 1) * n, round(j * cell * k.PPU):round(j * cell * k.PPU) + n] for j in range(subs)]); al = (t[..., 3] * w[:, None, None]).sum(0); rgb = (t[..., :3] * t[..., 3:4] * w[:, None, None, None]).sum(0) / np.maximum(al, 1e-4)[..., None]; al = np.clip(al * 1.5, 0, 0.96)
        hz = np.where(rad < r['r'], haze * (0.6 + 0.4 * rad / r['r']) + 0.06 * (np.abs(rad - r['r'] * 0.94) < r['r'] * 0.045), 0) * np.clip((r['r'] - rad) * k.PPU, 0, 1); tot = al + hz * (1 - al); rgb = (rgb * al[..., None] + 0.36 * (hz * (1 - al))[..., None]) / np.maximum(tot, 1e-4)[..., None]; out.append(k.bleed(np.dstack([rgb, tot]).astype(np.float32)))
    return grit.grade(np.concatenate(out, 1))
def export(uid, samples=40):
    author().export(uid, samples)
    if uid in ('notary', 'summons'): author().fresh(8); s = BUILD[uid](); k.save_png(strip(s['rotor']), f'{OUT}/{uid}_rotor.png')
def wreck(uid, zoom=None, samples=40, ss=2):
    """One burnt-out image with its cast shadow at the game's strength and scorched ground under it, as rigs.py does for Halyard. zoom: pixels per unit of a look on silt instead."""
    A = author(); s = A.make(uid, samples); yard = s['wreck'](s); h = s['hull']; settle(h); objs = parts(h) + parts(yard); R = s['size']; P = A.cloud(objs); e = [A.reach(P, [0]), A.reach(P, [0], True)]
    c, l = A.fit(*e, (R * 1.30, -R * 1.22, R * 1.22), margin=0.12); ss, ppu = (1, zoom) if zoom else (ss, k.PPU); k.frame(c, c, lift=l, ppu=ppu * ss); bpy.ops.mesh.primitive_plane_add(size=80); pl = bpy.context.object; pl.is_holdout = True; down = lambda i: k.downscale(i, ss) if ss > 1 else i; a = grit.grade(down(k._render()), 0.88, 1.0); a[..., :3] = a[..., :3] ** 0.88; bpy.data.objects.remove(pl)
    sh = down(k.shadow_pass(objs))[..., 3] * 0.72; A1 = a[..., 3]; o = A1 + sh * (1 - A1); a = np.dstack([(a[..., :3] * A1[..., None] + np.array([0.07, 0.06, 0.06]) * (sh * (1 - A1))[..., None]) / np.maximum(o, 1e-5)[..., None], o]).astype(np.float32); img = k.bleed(rk.scorch(a, c, l, R * 1.15, sum(map(ord, uid)))); al = img[..., 3]
    if zoom: g = np.array([0.66, 0.605, 0.51], np.float32); k.save_png(np.dstack([img[..., :3] * al[..., None] + g * (1 - al[..., None]), np.ones(al.shape, np.float32)]), f'{WORK}/lookwreck_{uid}.png'); return
    q = max(al[0].max(), al[-1].max(), al[:, 0].max(), al[:, -1].max()); print('WARNING wreck reaches border', uid, q) if q > 0.1 else None; p = f'{OUT}/{uid}'; k.save_png(img, p + '_wreck.png'); meta = json.load(open(p + '.json')); meta['wreck'] = dict(cell=c, lift=l); A.a.write_json(uid, meta); print('WRECK', uid, c, l)
def look(uid, heads=(2, 13, 27), ppu=None, cell=None, lift=None, rel=14, samples=32, tag_=''):
    """Contact sheet on silt with real shadows, turret fitted a little off the hull, rotors standing still."""
    A = author(); s = A.make(uid, samples); h, t = s['hull'], s['turret']; ppu = ppu or {'notary': 420, 'ledger': 170}.get(uid, 200); static = s.get('static')
    if t: t.parent = h; t.location = s['mount']
    if 'rotor' in s:
        for i, q in enumerate(s['rotor']['mounts']): p = root('r'); s['rotor']['build'](p); settle(p); p.parent = h; p.location = q; p.rotation_euler = (0, 0, D(25 + i * 40))
    P = A.cloud(parts(h)); c0, l0 = A.fit(A.reach(P, [0] if static else range(32))); bpy.ops.mesh.primitive_plane_add(size=80); bpy.context.object.is_shadow_catcher = True; c = cell or c0 + 0.5; k.frame(c, c, lift=l0 - 0.1 if lift is None else lift, ppu=ppu); tiles = []
    for i in heads:
        if static: t.rotation_euler = (0, 0, i * math.pi / 16)
        else: h.rotation_euler = (0, 0, i * math.pi / 16)
        a = grit.grade(k._render()); tiles.append(a[..., :3] * a[..., 3:4] + SILT * (1 - a[..., 3:4]))
    b = np.concatenate(tiles, 1); k.save_png(np.dstack([b, np.ones(b.shape[:2], np.float32)]), f'{WORK}/look_{uid}{tag_}.png')

if __name__ == '__main__':
    av = k.args(); mode = av[0] if av else 'export'; ids = [a for a in av[1:] if a in BUILD] or list(IDS); opt = dict(a.split('=') for a in av[1:] if '=' in a)
    for uid in ids:
        T0 = time.time()
        if mode == 'look': look(uid, tuple(int(x) for x in opt['h'].split(',')) if 'h' in opt else (2, 13, 27), int(opt['ppu']) if 'ppu' in opt else None, float(opt['cell']) if 'cell' in opt else None, float(opt['lift']) if 'lift' in opt else None, samples=int(opt.get('s', 32)), tag_=opt.get('tag', ''))
        elif mode == 'export': export(uid, int(opt.get('s', 40)))
        elif mode == 'rotor' and uid in ('notary', 'summons'): author().fresh(8); s = BUILD[uid](); k.save_png(strip(s['rotor']), f'{OUT}/{uid}_rotor.png')
        elif mode == 'lookwreck': wreck(uid, int(opt.get('ppu', 360 if uid == 'notary' else 190)), int(opt.get('s', 28)))
        elif mode == 'wreck': wreck(uid, samples=int(opt.get('s', 48)))
        print('TIME', mode, uid, round(time.time() - T0, 1), flush=True)
