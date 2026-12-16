"""Workshop helpers for the Halyard rigs: layered paint, salvage greebles, burnt-out wrecks and the export path.

Sits on top of ebbkit (projection, light, sheet layout). Vehicle models live in rigs_<name>.py, the command line in rigs.py.
Everything that can fall off in a fire is tagged with obj['loose'] = True so `burn` can drop it.
"""
import bpy, math, random, json, os, sys
import numpy as np
from mathutils import Matrix, Vector, Euler, noise as mnoise
import ebbkit as k
from ebbkit import PAL, srgb, root, _finish

D = math.radians
RNG = random.Random(7)

# ---------------------------------------------------------------- materials
class _Nodes:
    """Tiny node-graph helper: n('Type', socket=value or output)."""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.bsdf = s.t.nodes['Principled BSDF']
    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        elif v is not None: sock.default_value = v
    def new(s, kind, *inputs, **props):
        n = s.t.nodes.new('ShaderNode' + kind)
        for a, b in props.items(): setattr(n, a, b)
        for i, v in enumerate(inputs): s.put(n.inputs[i], v)
        return n
    def math(s, op, a, b=0.0, clamp=False): n = s.new('Math', operation=op, use_clamp=clamp); s.put(n.inputs[0], a); s.put(n.inputs[1], b); return n.outputs[0]
    def ramp(s, v, a, b, lo=0.0, hi=1.0): n = s.new('MapRange'); [s.put(n.inputs[i], x) for i, x in enumerate((v, a, b, lo, hi))]; return n.outputs[0]
    def mix(s, f, a, b, blend='MIX'): n = s.new('Mix', data_type='RGBA', blend_type=blend, clamp_factor=True); s.put(n.inputs[0], f); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return n.outputs[2]
    def noise(s, vec, scale, detail=5, rough=0.6): n = s.new('TexNoise'); s.put(n.inputs['Vector'], vec); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough; return n.outputs[0]

def lin(c): return PAL[c] if c in PAL else srgb(c)
def _albedo(target):
    """Paint colour that renders as `target` on a sunlit top face (the sky's blue gloss lifts green and blue, so take that off first)."""
    t = lin(target); return tuple(max(0.004, min(0.95, (c - g) / e)) for c, g, e in zip(t, (0.010, 0.012, 0.014), (0.93, 0.93, 0.93))) + (1.0,)
def _scale(c, f): return tuple(min(1, x * f) for x in c[:3]) + (1.0,)
def _blend(a, b, f): return tuple(x * (1 - f) + y * f for x, y in zip(a[:3], b[:3])) + (1.0,)

def surface(name, target, rough=0.6, metal=0.0, fade=0.0, chips=0.0, streak=0.0, salt=0.0, grime=0.5, bump=0.04, var=0.22, scale=1.0, stripes=None, under='#7A3B26', weave=False, emit=0.0, dust=0.0):
    """Layered surface: base tone variation, sun bleaching on top faces, rust streaks down the sides, crevice grime, chipped edges over primer, salt crust near the ground.
    stripes: (second colour, width) paints diagonal hazard bars."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    g = _Nodes(name); base = _albedo(target); tc = g.new('TexCoord'); info = g.new('ObjectInfo'); sep = g.new('SeparateColor', info.outputs['Color']); geo = g.new('NewGeometry')
    seed = g.new('CombineXYZ', *[g.math('MULTIPLY', sep.outputs[1], f) for f in (37.0, 71.0, 53.0)]); off = g.new('VectorMath', tc.outputs['Object'], seed.outputs[0], operation='ADD').outputs[0]
    n1 = g.noise(off, 1.7 * scale, 5); n2 = g.noise(off, 9 * scale, 6, 0.7); nz = g.new('SeparateXYZ', geo.outputs['True Normal']).outputs[2]; pz = g.new('SeparateXYZ', geo.outputs['Position']).outputs[2]
    if stripes:
        c = g.new('SeparateXYZ', tc.outputs['Object']); w = g.math('FRACT', g.math('DIVIDE', g.math('ADD', g.math('ADD', c.outputs[0], c.outputs[1]), c.outputs[2]), stripes[1] * 2)); col = g.mix(g.math('GREATER_THAN', w, 0.5), base, _albedo(stripes[0]))
    else: col = base
    tone = g.math('MULTIPLY', g.ramp(n1, 0.32, 0.68, 1 - var, 1 + var * 0.45), g.ramp(sep.outputs[0], 0, 1, 0.55, 1.45)); col = g.mix(1.0, col, g.new('CombineColor', tone, tone, tone).outputs[0], 'MULTIPLY')
    up = g.ramp(nz, 0.55, 0.95); side = g.math('SUBTRACT', 1.0, up)
    if fade: col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', up, g.ramp(n1, 0.45, 0.7)), fade), col, _blend(_scale(base, 1.5), PAL['bone'], 0.3))
    if streak:
        sv = g.new('VectorMath', off, (11, 11, 0.9), operation='MULTIPLY').outputs[0]; st = g.math('MULTIPLY', g.ramp(g.noise(sv, 1.0, 3), 0.52, 0.66), side); col = g.mix(g.math('MULTIPLY', st, streak), col, srgb('#5E2E1B'))
    if grime or dust: ao = g.new('AmbientOcclusion', samples=4); ao.inputs['Distance'].default_value = 0.32
    if grime:
        cor = g.math('MULTIPLY', g.ramp(ao.outputs['AO'], 0.78, 0.25), g.ramp(n2, 0.3, 0.6, 0.35, 1.0)); col = g.mix(g.math('MULTIPLY', cor, grime), col, srgb('#33261E'))
    if chips:
        bev = g.new('Bevel', samples=4); bev.inputs['Radius'].default_value = 0.05; dot = g.new('VectorMath', bev.outputs[0], geo.outputs['True Normal'], operation='DOT_PRODUCT').outputs['Value']; edge = g.ramp(dot, 0.998, 0.93)
        spots = g.ramp(g.noise(off, 5.5 * scale, 7, 0.75), 0.70 - chips * 0.05, 0.71 - chips * 0.05); near = g.math('MULTIPLY', edge, g.ramp(n2, 0.60 - chips * 0.22, 0.64 - chips * 0.2)); chip = g.math('MAXIMUM', near, spots)
        col = g.mix(g.math('MULTIPLY', chip, 0.9), col, srgb(under)); bare = g.math('MULTIPLY', edge, g.ramp(n2, 0.70 - chips * 0.2, 0.73 - chips * 0.2)); col = g.mix(bare, col, srgb('#B9B4A8'))
    if dust:        # pale salt blown into the corners of flat decks, and a few dried drip rings
        d = g.math('MULTIPLY', g.math('MULTIPLY', g.ramp(ao.outputs['AO'], 0.99, 0.80), up), g.ramp(g.noise(off, 4.2, 6, 0.7), 0.42, 0.62)); col = g.mix(g.math('MULTIPLY', d, dust), col, srgb('#D8C9AE'))
    if salt: col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', g.ramp(pz, 0.62, 0.02), g.ramp(n2, 0.34, 0.62, 0.15, 1.0)), salt), col, srgb('#CFC2A9'))
    g.put(g.bsdf.inputs['Base Color'], col); g.put(g.bsdf.inputs['Roughness'], g.ramp(n2, 0.3, 0.7, max(0.02, rough - 0.1), min(1, rough + 0.12))); g.bsdf.inputs['Metallic'].default_value = metal; g.bsdf.inputs['Specular IOR Level'].default_value = 0.3 if metal < 0.1 else 0.5
    if bump or weave:
        h = n2
        if weave: wv = g.new('TexWave'); g.put(wv.inputs['Vector'], tc.outputs['Object']); wv.inputs['Scale'].default_value = 14; wv.inputs['Distortion'].default_value = 1.5; h = g.math('ADD', g.math('MULTIPLY', wv.outputs[1], 0.3), n2)
        b = g.new('Bump'); b.inputs['Strength'].default_value = bump * (4 if weave else 1.6); b.inputs['Distance'].default_value = 0.05; g.put(b.inputs['Height'], h); g.put(g.bsdf.inputs['Normal'], b.outputs[0])
    if emit: g.bsdf.inputs['Emission Color'].default_value = base; g.bsdf.inputs['Emission Strength'].default_value = emit
    return g.m

class Mats:
    """Paint shop. `low` adds the salt crust that creeps up from the ground; turrets are modelled at z = 0 and must not get it."""
    _S = dict(
        rust=dict(target='#DB5127', rough=0.58, fade=0.42, chips=0.72, streak=0.45, dust=0.30), rust2=dict(target='#B9431F', rough=0.62, fade=0.32, chips=0.8, streak=0.55, dust=0.35), cream=dict(target='#EFE3CB', rough=0.62, fade=0.1, chips=0.55, streak=0.6, var=0.14, under='#8A4527'),
        teal=dict(target='#1E8E8B', rough=0.56, fade=0.34, chips=0.65, streak=0.45, dust=0.25), tank=dict(target='#1C8797', rough=0.45, fade=0.25, chips=0.4, streak=0.45, scale=0.8), foam=dict(target='#8FD3C8', rough=0.6, fade=0.1, chips=0.5, streak=0.4), brass=dict(target='#E0A33A', rough=0.55, fade=0.2, chips=0.5, streak=0.35),
        steel=dict(target='#8D959A', rough=0.5, metal=0.35, streak=0.4, chips=0.2, under='#8A4527'), dark=dict(target='#3C454C', rough=0.55, metal=0.3, chips=0.45, under='#7C858C', streak=0.2), ink=dict(target='#1B252D', rough=0.7, grime=0.2), gap=dict(target='#15191C', rough=0.9, grime=0, bump=0, var=0.05),
        oxide=dict(target='#8A4527', rough=0.8, var=0.35, chips=0.2, under='#5E2E1B'), copper=dict(target='#C9743A', rough=0.45, metal=0.4), rubber=dict(target='#34373A', rough=0.9, var=0.25, grime=0.35), rope=dict(target='#C6A468', rough=0.95, bump=0.15, scale=3), wood=dict(target='#A07E55', rough=0.85, var=0.35, scale=1.4, bump=0.1),
        canvas=dict(target='#D6C8A8', rough=0.95, var=0.2, weave=True, streak=0.15), tarp=dict(target='#2F7F7C', rough=0.9, var=0.25, weave=True, fade=0.2), leather=dict(target='#7B4B2E', rough=0.7), skin=dict(target='#B07A55', rough=0.7, grime=0.3), wool=dict(target='#3E4A57', rough=1.0, bump=0.1), red=dict(target='#B23A2A', rough=0.6, chips=0.4),
        mark=dict(target='#F1E9DA', rough=0.7, var=0.10, grime=0.15, bump=0), markink=dict(target='#1B252D', rough=0.8, grime=0, bump=0), marktide=dict(target='#1E8C8A', rough=0.8, grime=0.1, bump=0))
    def __init__(s, low): s.low = low
    def __getattr__(s, n):
        if n.startswith('_') or n not in s._S: raise AttributeError(n)
        c = dict(s._S[n]); key = n + ('' if s.low else '_t')
        if s.low: c['salt'] = 0.75 if n == 'rubber' else 0.5
        return surface(key, c.pop('target'), **c)
    def custom(s, name, target, **kw):
        if s.low: kw.setdefault('salt', 0.5)
        return surface(name + ('' if s.low else '_t'), target, **kw)
    @property
    def hazard(s): return surface('hazard' + ('' if s.low else '_t'), 'brass', rough=0.6, chips=0.6, stripes=('#20282E', 0.11), salt=0.4 if s.low else 0)
    @property
    def glass(s): return simple('glass', '#16303A', rough=0.12, spec=0.9)
    @property
    def lens(s): return simple('lens', '#FFE7B0', rough=0.3, emit=0.9)
    @property
    def tail(s): return simple('tail', '#C9301F', rough=0.3, emit=0.5)
    @property
    def blur(s):
        """See-through disc for spinning propellers."""
        m = simple('blur', '#59626A', rough=0.5); m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.22; return m
def simple(name, target, rough=0.5, emit=0.0, spec=0.5):
    if name in bpy.data.materials: return bpy.data.materials[name]
    g = _Nodes(name); c = lin(target); g.bsdf.inputs['Base Color'].default_value = c; g.bsdf.inputs['Roughness'].default_value = rough; g.bsdf.inputs['Specular IOR Level'].default_value = spec
    if emit: g.bsdf.inputs['Emission Color'].default_value = c; g.bsdf.inputs['Emission Strength'].default_value = emit
    return g.m
M, T = Mats(True), Mats(False)

# ---------------------------------------------------------------- primitives built straight from vertices (bpy.ops gets slow with hundreds of parts)
box, prism = k.box, k.prism
def tube(points, r, m, parent): o = k.tube(points, r, m, parent); o.data.use_fill_caps = True; return o
def tag(o, loose=False, tint=None):
    """tint: 0..1, 0.5 neutral. Mismatched panels come from this."""
    if loose: o['loose'] = True
    if tint is not None: o['tint'] = tint
    return o
def mesh(v, f, m, parent, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, seg=2):
    me = bpy.data.meshes.new('m'); me.from_pydata([tuple(p) for p in v], [], f); me.update(); o = bpy.data.objects.new('m', me); bpy.context.scene.collection.objects.link(o); return _finish(o, m, parent, loc, rot, bevel, seg)
_AX = {'Z': Matrix.Identity(4), 'X': Matrix.Rotation(D(90), 4, 'Y'), 'Y': Matrix.Rotation(D(-90), 4, 'X')}
def _lathe(profile, n, closed=False, a0=0.0, a1=360.0, cap=True):
    """Revolve (radius, height) points about Z. Open ends are capped unless cap=False (painted bands); closed=True joins last to first (rings)."""
    full = abs(a1 - a0) >= 359.9; cols = n if full else n + 1; v, f = [], []; P = len(profile)
    for r, z in profile:
        for i in range(cols): a = D(a0 + (a1 - a0) * i / n); v.append((r * math.cos(a), r * math.sin(a), z))
    for j in range(P if closed else P - 1):
        j2 = (j + 1) % P
        for i in range(n): i2 = (i + 1) % cols; f.append((j * cols + i, j * cols + i2, j2 * cols + i2, j2 * cols + i))
    if not closed and full and cap: f.append(tuple(reversed(range(cols)))); f.append(tuple((P - 1) * cols + i for i in range(cols)))
    return v, f
def lathe(profile, m, parent, loc=(0, 0, 0), axis='Z', rot=(0, 0, 0), n=32, closed=False, a0=0.0, a1=360.0, bevel=0.0, cap=True):
    v, f = _lathe(profile, n, closed, a0, a1, cap); q = _AX[axis]; return mesh([q @ Vector(p) for p in v], f, m, parent, loc, rot, bevel)
def cyl(r, h, loc, m, parent, axis='Z', rot=(0, 0, 0), bevel=0.015, n=24, r2=None):
    """Bevelled cylinder or cone, centred on loc."""
    r2 = r if r2 is None else r2; b = min(bevel, h * 0.45, min(r, max(r2, 0.001)) * 0.45); p = [(r - b, -h / 2), (r, -h / 2 + b), (r2, h / 2 - b), (max(0.0005, r2 - b), h / 2)] if b > 0.001 else [(r, -h / 2), (max(0.0005, r2), h / 2)]
    return lathe(p, m, parent, loc, axis, rot, n)
def torus(R, r, loc, m, parent, axis='Z', rot=(0, 0, 0), n=32, a0=0.0, a1=360.0, seg=10): return lathe([(R + r * math.cos(t * 2 * math.pi / seg), r * math.sin(t * 2 * math.pi / seg)) for t in range(seg)], m, parent, loc, axis, rot, n, True, a0, a1)
def ball(r, loc, m, parent, scale=(1, 1, 1), n=20, cut=-90, rot=(0, 0, 0)):
    """Sphere, or a dome when cut (latitude in degrees) is raised."""
    s = 10; prof = [(max(0.0005, r * math.cos(D(cut + (90 - cut) * i / s))), r * math.sin(D(cut + (90 - cut) * i / s))) for i in range(s + 1)]; o = lathe(prof, m, parent, loc, 'Z', rot, n); o.scale = scale; return o
def smooth(pts, n=6):
    """Catmull-Rom through the points, for hoses and ropes that hang naturally."""
    p = [Vector(q) for q in pts]; p = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]; out = []
    for i in range(1, len(p) - 2):
        for j in range(n): t = j / n; a, b, c, d = p[i - 1:i + 3]; out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return [tuple(q) for q in out] + [tuple(p[-2])]
def hose(pts, r, m, parent, n=6): return tube(smooth(pts, n), r, m, parent)
def many(items, m, parent, bevel=0.0):
    """Many boxes in one object. items: (size, loc, rot degrees or Matrix)."""
    v, f = [], []
    for size, loc, rot in items:
        R = rot.to_4x4() if isinstance(rot, Matrix) else Euler([D(a) for a in rot]).to_matrix().to_4x4(); x, y, z = [a / 2 for a in size]; b = len(v)
        v += [Vector(loc) + R @ Vector(c) for c in ((-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z))]
        f += [tuple(b + i for i in q) for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    return mesh(v, f, m, parent, bevel=bevel, seg=1)
def bolts(pts, m, parent, r=0.03, h=0.025, axis='Z', n=8):
    """Domed bolt heads, merged."""
    v, f = [], []; q = _AX[axis]
    for p in pts:
        bv, bf = _lathe([(r, -h / 2), (r, h * 0.15), (r * 0.6, h / 2)], n); b = len(v); v += [q @ Vector(c) + Vector(p) for c in bv]; f += [tuple(b + i for i in t) for t in bf]
    return mesh(v, f, m, parent)
def row(a, b, n): return [tuple(Vector(a).lerp(Vector(b), i / max(1, n - 1))) for i in range(n)]
def rect(cx, cy, w, h, z, nx=3, ny=3, inset=0.05):
    """Bolt positions round the rim of a w x h plate."""
    x, y = w / 2 - inset, h / 2 - inset; p = set()
    for i in range(nx): t = -x + 2 * x * i / (nx - 1); p |= {(cx + t, cy - y, z), (cx + t, cy + y, z)}
    for i in range(ny): t = -y + 2 * y * i / (ny - 1); p |= {(cx - x, cy + t, z), (cx + x, cy + t, z)}
    return sorted(p)

# ---------------------------------------------------------------- salvage greebles
def seam(a, b, parent, w=0.02, m=None):
    """Dark panel gap laid on a surface between two points (any direction)."""
    a, b = Vector(a), Vector(b); d = b - a; q = d.to_track_quat('X', 'Z').to_matrix(); return many([((d.length, w, 0.012), (a + b) / 2, q)], m or M.gap, parent)
def seam_rect(cx, cy, w, h, z, parent, t=0.02):
    x, y = w / 2, h / 2; return many([((w, t, 0.012), (cx, cy - y, z), (0, 0, 0)), ((w, t, 0.012), (cx, cy + y, z), (0, 0, 0)), ((t, h, 0.012), (cx - x, cy, z), (0, 0, 0)), ((t, h, 0.012), (cx + x, cy, z), (0, 0, 0))], M.gap, parent)
def patch(cx, cy, w, h, z, m, parent, rot=0, tint=0.5, set_=M):
    """Bolted-on repair plate, lying on a top surface."""
    g = root('patch'); g.parent = parent; g.location = (cx, cy, z); g.rotation_euler = (0, 0, D(rot)); tag(box((w, h, 0.03), (0, 0, 0.012), m, g, bevel=0.012), tint=tint); bolts([(sx * (w / 2 - 0.045), sy * (h / 2 - 0.045), 0.034) for sx in (-1, 1) for sy in (-1, 1)], set_.steel, g, r=0.022); return g
def grille(cx, cy, w, h, z, parent, n=6, along='X', s=M, frame=None):
    """Recessed louvres in a top face; slats run across `along`."""
    box((w, h, 0.02), (cx, cy, z), s.gap, parent, bevel=0); L, W = (w, h) if along == 'X' else (h, w); it = []
    for i in range(n):
        t = -L / 2 + L * (i + 0.5) / n; it.append(((L / n * 0.55, W * 0.94, 0.02), (cx + t, cy, z + 0.02) if along == 'X' else (cx, cy + t, z + 0.02), (0, -25, 0) if along == 'X' else (25, 0, 0)))
    if along != 'X': it = [((b, a, c), l, r) for (a, b, c), l, r in it]
    many(it, s.steel, parent); t = 0.045; many([((w + t * 2, t, 0.05), (cx, cy + sg * (h / 2 + t / 2), z + 0.01), (0, 0, 0)) for sg in (-1, 1)] + [((t, h, 0.05), (cx + sg * (w / 2 + t / 2), cy, z + 0.01), (0, 0, 0)) for sg in (-1, 1)], frame or s.dark, parent, bevel=0.01)
def hatch(cx, cy, z, r, m, parent, rot=0, s=M, wheel=True):
    """Round ship's hatch with coaming, dogs and a handwheel."""
    g = root('hatch'); g.parent = parent; g.location = (cx, cy, z); g.rotation_euler = (0, 0, D(rot)); cyl(r * 1.16, 0.05, (0, 0, 0.02), s.dark, g, bevel=0.015); lathe([(r, 0.03), (r, 0.075), (r * 0.9, 0.1), (0.001, 0.115)], m, g, n=28)
    for a in range(0, 360, 60): x, y = math.cos(D(a)), math.sin(D(a)); box((0.07, 0.045, 0.05), (x * r * 1.02, y * r * 1.02, 0.07), s.steel, g, rot=(0, 0, a), bevel=0.01)
    if wheel: torus(r * 0.42, 0.018, (0, 0, 0.155), s.steel, g, n=20, seg=6); many([((r * 0.8, 0.022, 0.02), (0, 0, 0.15), (0, 0, a)) for a in (0, 60, 120)], s.steel, g)
    box((0.1, r * 0.9, 0.05), (-r * 1.12, 0, 0.06), s.steel, g, bevel=0.015); return g
def lamp(loc, r, parent, s=M, rot=(0, 0, 0), bracket=True, m=None):
    """Headlamp facing +X."""
    g = root('lamp'); g.parent = parent; g.location = loc; g.rotation_euler = [D(a) for a in rot]; lathe([(r * 0.45, -r * 1.1), (r * 0.95, -r * 0.35), (r * 1.08, 0.0), (r * 1.08, r * 0.35), (r * 0.9, r * 0.35), (r * 0.86, r * 0.1)], m or s.dark, g, axis='X', n=18); ball(r * 0.88, (r * 0.05, 0, 0), s.lens, g, scale=(0.5, 1, 1), n=16)
    if bracket: cyl(r * 0.25, r * 1.4, (-r * 0.2, 0, -r * 1.3), s.dark, g, bevel=0)
    return g
def rail(pts, h, parent, m=None, r=0.018, posts=None, s=M):
    """Hand railing following base points, with a mid wire."""
    m = m or s.steel; up = lambda p, f: (p[0], p[1], p[2] + h * f); tag(tube([up(p, 1) for p in pts], r, m, parent), True); tag(tube([up(p, 0.5) for p in pts], r * 0.6, m, parent), True)
    for p in posts or pts: tag(tube([p, up(p, 1)], r, m, parent), True)
def coil(loc, R, parent, m=None, turns=3, r=0.035, s=M, rot=(0, 0, 0)):
    """Flaked rope or hose coil."""
    g = root('coil'); g.parent = parent; g.location = loc; g.rotation_euler = [D(a) for a in rot]; p = []
    for i in range(turns * 18 + 1): a = i / 18 * 2 * math.pi; q = R - (i / 18) * r * 0.6 + 0.012 * math.sin(a * 2.7); p.append((q * math.cos(a), q * math.sin(a), r + (i / 18) * r * 1.25))
    tag(tube(p, r, m or s.rope, g), True); return g
def lifebuoy(loc, parent, R=0.24, r=0.07, rot=(0, 0, 0), s=M, spin=0):
    """Cream ring with four rust bands and a grab line."""
    g = root('buoy'); g.parent = parent; g.location = loc; g.rotation_euler = [D(a) for a in rot]
    for i in range(4): a = spin + i * 90; tag(torus(R, r, (0, 0, 0), s.cream, g, n=10, a0=a + 14, a1=a + 76), True); tag(torus(R, r * 1.05, (0, 0, 0), s.rust, g, n=6, a0=a - 14, a1=a + 14), True)
    tag(torus(R + r * 0.95, 0.014, (0, 0, 0.0), s.rope, g, n=24, seg=6), True); return g
def jerrycan(loc, parent, m, rot=(0, 0, 0), size=(0.16, 0.28, 0.36), s=M):
    g = root('can'); g.parent = parent; g.location = loc; g.rotation_euler = [D(a) for a in rot]; x, y, z = size; tag(box(size, (0, 0, z / 2), m, g, bevel=0.035), True); many([((x * 1.04, y * 0.6, 0.025), (0, 0, z * 0.35), (0, 0, 0)), ((x * 1.04, y * 0.6, 0.025), (0, 0, z * 0.65), (0, 0, 0))], s.ink, g); tag(tube([(0, -y * 0.28, z), (0, -y * 0.28, z + 0.06), (0, y * 0.12, z + 0.06), (0, y * 0.12, z)], 0.016, m, g), True); cyl(0.035, 0.05, (0, y * 0.32, z + 0.02), s.dark, g); return g
def tyre(r, w, loc, parent, hubm=None, lugs=14, s=M, dish=0.5, side=1, flat=False):
    """Fat off-road tyre about the Y axis: rounded carcass, chevron lugs, dished hub with nuts. side: +1/-1 outward face."""
    g = root('wheel'); g.parent = parent; g.location = loc; g['wheel'] = r; h = w / 2; sh = min(r * 0.3, h * 0.75); ri = r * 0.56
    lathe([(ri, -h * 0.75), (r * 0.8, -h), (r - sh * 0.35, -h * 0.86), (r * 0.965, -h * 0.5), (r * 0.975, 0), (r * 0.965, h * 0.5), (r - sh * 0.35, h * 0.86), (r * 0.8, h), (ri, h * 0.75)], s.rubber, g, axis='Y', n=30)
    it = []
    for i in range(lugs):
        for sd in (-1, 1): a = 360 / lugs * (i + (0.5 if sd > 0 else 0)); R = Matrix.Rotation(D(-a), 3, 'Y'); it.append(((r * 0.13, h * 0.95, r * 0.10), R @ Vector((0, sd * h * 0.47, r * 0.97)), R @ Matrix.Rotation(D(sd * 24), 3, 'Z')))
        a = 360 / lugs * i
    many(it, s.rubber, g, bevel=0.012); cyl(ri * 1.02, w * 0.72, (0, 0, 0), s.dark, g, 'Y', bevel=0.02)
    for sd in (-1, 1):
        q = 180 if sd < 0 else 0; lathe([(ri, h * 0.62), (ri * 0.95, h * 0.82), (ri * 0.8, h * 0.8), (ri * 0.62, h * dish), (0.001, h * dish)], hubm or s.cream, g, axis='Y', rot=(0, 0, q) if sd < 0 else (0, 0, 0), n=24)
        cyl(ri * 0.3, h * 0.35, (0, sd * h * (dish + 0.12), 0), s.steel, g, 'Y', n=12); bolts([(ri * 0.46 * math.cos(a * math.pi / 3), sd * h * (dish + 0.02), ri * 0.46 * math.sin(a * math.pi / 3)) for a in range(6)], s.steel, g, r=0.02, h=0.04, axis='Y', n=6)
    return g
def tyre_fender(loc, parent, R=0.2, r=0.075, hang=0.22, axis='Y', s=M, m=None):
    """Old tyre slung on rope, tugboat style, hanging flat against a side."""
    tag(torus(R, r, loc, m or s.rubber, parent, axis=axis, n=22), False); many([((r * 0.5, r * 2.02, r * 0.4), (loc[0] + R * 1.0 * math.cos(D(a)), loc[1], loc[2] + R * 1.0 * math.sin(D(a))), (0, -a, 0)) for a in range(0, 360, 30)], s.ink, parent) if axis == 'Y' else None
    for d in (-0.06, 0.06): tag(tube([(loc[0] + d * 0.6, loc[1], loc[2] + R), (loc[0] + d, loc[1], loc[2] + R + hang)], 0.016, s.rope, parent), True)
def track(parent, y, length, h, w, z0=0.0, s=M, link=0.13, guard=None, tint=0.5):
    """Crawler track on one side: shaped loop of plates, road wheels, idler and sprocket. Returns nothing."""
    r = h * 0.44; a = length / 2 - r - 0.03; path = []; ramp_ = 0.0; n = 16
    pts = [Vector((a, z0 + h - r)), Vector((-a, z0 + h - r))]; lowx = a * 0.72; rr = h * 0.2
    for i in range(n + 1): t = D(90 - 180 * 0.82 * i / n); path.append(Vector((a + r * math.cos(t), pts[0].y + r * math.sin(t))))
    path += [Vector((lowx, z0 + 0.03)), Vector((-lowx, z0 + 0.03))]
    for i in range(n + 1): t = D(270 - 180 * 0.18 - 180 * 0.82 * i / n); path.append(Vector((-a + r * math.cos(t), pts[1].y + r * math.sin(t))))
    path.append(path[0].copy()); seg = [(path[i + 1] - path[i]).length for i in range(len(path) - 1)]; L = sum(seg); n = round(L / link); it, gr = [], []
    for i in range(n):
        d = L * i / n; j = 0
        while d > seg[j]: d -= seg[j]; j += 1
        u = (path[j + 1] - path[j]).normalized(); p = path[j] + u * d; ang = math.degrees(math.atan2(u.y, u.x)); R = Matrix.Rotation(D(-ang), 3, 'Y'); nrm = Vector((-u.y, u.x)) ; it.append(((L / n * 0.86, w, 0.05), (p.x, y, p.y), R)); q = p + nrm * 0.035; gr.append(((L / n * 0.3, w * 0.96, 0.05), (q.x, y, q.y), R))
    many(it, s.dark, parent, bevel=0.01); many(gr, s.steel, parent, bevel=0.01)
    for x in (a, -a): cyl(r * 0.92, w * 0.7, (x, y, z0 + h - r), s.dark, parent, 'Y', n=20); cyl(r * 0.5, w * 1.02, (x, y, z0 + h - r), s.rust2, parent, 'Y', n=16)
    m = 5
    for i in range(m): x = -lowx + 2 * lowx * i / (m - 1); cyl(rr, w * 0.9, (x, y, z0 + rr + 0.05), s.steel, parent, 'Y', n=16); cyl(rr * 0.45, w * 1.0, (x, y, z0 + rr + 0.05), s.dark, parent, 'Y', n=10)
    box((2 * a, w * 0.5, h * 0.4), (0, y, z0 + h * 0.5), s.ink, parent, bevel=0.02)
def stencil(text, size, loc, m, parent, rot=(0, 0, 0), bold=0.008, pitch=None):
    """Painted lettering, a hair proud of the surface. Centre-aligned. Baked to a mesh so the shadow pass treats it like everything else.
    pitch: lettering that reads from the nose, on a panel sloping down toward it by this many degrees."""
    if pitch is not None: rot = (-pitch, 0, -90)
    c = bpy.data.curves.new('txt', 'FONT'); c.body = text; c.size = size; c.align_x, c.align_y = 'CENTER', 'CENTER'; c.extrude = 0.002; c.offset = bold; tmp = bpy.data.objects.new('txt', c); bpy.context.scene.collection.objects.link(tmp); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(tmp); o = bpy.data.objects.new('txt', me); bpy.context.scene.collection.objects.link(o); me.materials.clear(); me.materials.append(m); o.location = loc; o.rotation_euler = [D(a) for a in rot]; o.parent = parent; return o
def badge(loc, R, parent, s=M, rot=(0, 0, 0), ground=None, mark=None):
    """Halyard Company mark: a rope hitch, two bars crossed by a loop, on a disc."""
    g = root('badge'); g.parent = parent; g.location = loc; g.rotation_euler = [D(a) for a in rot]; cyl(R, 0.012, (0, 0, 0.004), ground or s.cream, g, bevel=0.002); m = mark or s.rust; w = R * 0.24
    many([((R * 1.5, w, 0.012), (0, R * 0.24, 0.014), (0, 0, 0)), ((R * 1.5, w, 0.012), (0, -R * 0.24, 0.014), (0, 0, 0))], m, g); many([((w * 0.95, R * 1.35, 0.012), (R * 0.02, 0, 0.022), (0, 0, -32))], s.teal, g); return g
def _boat(u, v):
    """Inside test for the Freehold mark: a boat hull standing on pilings. u right, v up, both about -0.55..0.55."""
    if -0.08 <= v <= 0.25: return abs(u) <= 0.36 + (v + 0.08) / 0.33 * 0.19
    if -0.46 <= v < -0.08: return any(abs(u - c) < 0.05 for c in (-0.26, 0, 0.26)) or (-0.32 <= v <= -0.25 and abs(u) < 0.26)
    if 0.25 < v <= 0.55: return abs(u + 0.06) < 0.055 or (v > 0.42 and -0.06 <= u <= 0.26 - (0.55 - v) * 0.5)
    return False
def decal(inside, size, m, parent, place, res=90, worn=0.36):
    """Paint a 2D shape onto any surface: the shape is cut into small quads and each corner goes through place(u, v) -> (x, y, z).
    worn: lower flakes more paint off."""
    v, f, idx = [], [], {}
    def vert(i, j):
        if (i, j) not in idx: idx[i, j] = len(v); v.append(place((i / res - 0.5) * 1.2 * size, (j / res - 0.5) * 1.2 * size))
        return idx[i, j]
    for i in range(res):
        for j in range(res):
            a, b = ((i + 0.5) / res - 0.5) * 1.2, ((j + 0.5) / res - 0.5) * 1.2
            if inside(a, b) and mnoise.noise(Vector((a * 9, b * 9, size * 31))) + 0.5 * mnoise.noise(Vector((a * 23, b * 23, 4))) < worn: f.append((vert(i, j), vert(i + 1, j), vert(i + 1, j + 1), vert(i, j + 1)))
    return mesh(v, f, m, parent)
def freehold(loc, size, parent, m, rot=(0, 0, 0)):
    R = Euler([D(a) for a in rot]).to_matrix(); return decal(_boat, size, m, parent, lambda u, v: Vector(loc) + R @ Vector((u, v, 0)))
def freehold_drum(x, yc, zc, R, deg, size, parent, m, side):
    """The mark wrapped round a tank lying along X. deg: angle off the top; side +1 port, -1 starboard."""
    def place(u, v): a = D(deg) - v / R; return (x - side * u, yc + side * R * math.sin(a), zc + R * math.cos(a))
    return decal(_boat, size, m, parent, place)
def pennant(loc, h, parent, m, length=0.5, width=0.2, s=M, lean=-8, swallow=True):
    """Whip aerial with a streaming swallow-tailed flag (streams aft, toward -X)."""
    g = root('pennant'); g.parent = parent; g.location = loc; g.rotation_euler = (0, D(lean), 0); tag(tube([(0, 0, 0), (0, 0, h)], 0.016, s.steel, g), True); cyl(0.035, 0.08, (0, 0, 0.04), s.dark, g); N = 12; v, f = [], []
    for i in range(N + 1):
        t = i / N; yy = 0.07 * math.sin(t * 7.5) * t; hw = width / 2 * (1 - 0.45 * t)
        for j in range(5): q = j / 4 * 2 - 1; cut = (0.16 * (1 - abs(q)) * t ** 4) if swallow else 0; v.append((-t * length + cut, yy + 0.35 * length * t * 0.3, h - width / 2 - 0.02 + q * hw - 0.06 * t * t))
    for i in range(N):
        for j in range(4): a = i * 5 + j; f.append((a, a + 5, a + 6, a + 1))
    o = tag(mesh(v, f, m, g), True); sd = o.modifiers.new('s', 'SOLIDIFY'); sd.thickness = 0.012; return g
def figure(loc, parent, coat, hat, rot=0, s=M, scale=1.0, hatkind='helmet', arms='wheel', skin=None, lean=0):
    """Small seated person seen mostly from above."""
    g = root('fig'); g.parent = parent; g.location = loc; g.rotation_euler = (0, D(lean), D(rot)); g.scale = (scale,) * 3; sk = skin or s.skin
    tag(ball(0.17, (0, 0, 0.2), coat, g, scale=(0.78, 1.15, 1.25)), True); tag(ball(0.1, (0.02, 0, 0.5), sk, g), True)
    if hatkind == 'helmet': tag(ball(0.118, (0.0, 0, 0.5), hat, g, cut=-12), True); tag(box((0.1, 0.19, 0.06), (0.085, 0, 0.51), s.glass, g, bevel=0.02), True)
    elif hatkind == 'cap': tag(ball(0.112, (0.0, 0, 0.52), hat, g, cut=5), True); tag(cyl(0.1, 0.02, (0.09, 0, 0.53), hat, g, bevel=0.005), True)
    elif hatkind == 'scarf': tag(ball(0.122, (-0.015, 0, 0.5), hat, g, scale=(1, 1, 1.05), cut=-40), True)
    elif hatkind == 'brim': tag(ball(0.1, (0, 0, 0.54), hat, g, cut=0), True); tag(cyl(0.19, 0.02, (0, 0, 0.54), hat, g, bevel=0.005), True)
    pts = {'wheel': [(0.02, 0.18, 0.32), (0.14, 0.2, 0.22), (0.3, 0.09, 0.26)], 'lap': [(0.02, 0.18, 0.32), (0.1, 0.2, 0.16), (0.2, 0.05, 0.1)], 'guns': [(0.02, 0.18, 0.34), (0.16, 0.2, 0.28), (0.34, 0.1, 0.34)]}[arms]
    for sd in (-1, 1): q = [(x, sd * y, z) for x, y, z in pts]; tag(hose(q, 0.05, coat, g, 4), True); tag(ball(0.05, q[-1], sk, g, n=10), True)
    return g
def bundle(size, loc, parent, m, rope=None, rot=(0, 0, 0), s=M, ties=2):
    """Soft roped sack or bedroll."""
    x, y, z = size; v, f = k.bpy.data.meshes.new('t'), None; n = 14; ring = 10; vv, ff = [], []
    for i in range(n + 1):
        t = i / n; e = math.sin(math.pi * min(1, max(0, t * 0.94 + 0.03))) ** 0.42; pinch = 1 - sum(0.10 * math.exp(-((t - (j + 1) / (ties + 1)) * 16) ** 2) for j in range(ties))
        for j in range(ring): a = 2 * math.pi * j / ring; w = 1 + 0.08 * mnoise.noise(Vector((t * 4 + loc[0] * 7, j * 0.9, loc[1] * 5))); vv.append((x * (t - 0.5), y / 2 * math.cos(a) * e * pinch * w, z / 2 * math.sin(a) * e * pinch * w))
    for i in range(n):
        for j in range(ring): a, b = i * ring + j, i * ring + (j + 1) % ring; ff.append((a, b, b + ring, a + ring))
    ff += [tuple(range(ring)), tuple(reversed(range(n * ring, (n + 1) * ring)))]; g = root('bundle'); g.parent = parent; g.location = loc; g.rotation_euler = [D(a) for a in rot]; tag(mesh(vv, ff, m, g), True)
    for j in range(ties): t = (j + 1) / (ties + 1) - 0.5; o = tag(torus(y / 2 * 0.93, 0.02, (x * t, 0, 0), rope or s.rope, g, axis='X', n=16, seg=6), True); o.scale = (z / y, 1, 1)
    return g
def crate(size, loc, parent, rot=0, m=None, s=M):
    g = root('crate'); g.parent = parent; g.location = loc; g.rotation_euler = (0, 0, D(rot)); x, y, z = size; m = m or s.wood; tag(box(size, (0, 0, z / 2), m, g, bevel=0.015), True); n = 3; t = 0.03
    tag(many([((x * 1.02, t, t), (0, sy * (y / 2 - 0.01), zz), (0, 0, 0)) for sy in (-1, 1) for zz in (0.05, z - 0.03)] + [((t, y * 1.02, t), (sx * (x / 2 - 0.01), 0, zz), (0, 0, 0)) for sx in (-1, 1) for zz in (0.05, z - 0.03)], m, g, bevel=0.006), True); many([((x * 0.96, 0.012, 0.01), (0, -y / 2 + y * (i + 1) / (n + 1), z + 0.002), (0, 0, 0)) for i in range(n)], s.gap, g); return g
def toolbox(loc, parent, m, size=(0.36, 0.18, 0.16), rot=0, s=M):
    g = root('tb'); g.parent = parent; g.location = loc; g.rotation_euler = (0, 0, D(rot)); x, y, z = size; tag(box(size, (0, 0, z / 2), m, g, bevel=0.02), False); seam((-x / 2, -y / 2 - 0.003, z * 0.62), (x / 2, -y / 2 - 0.003, z * 0.62), g, 0.015); many([((0.04, 0.02, 0.05), (sx * x * 0.28, -y / 2 - 0.01, z * 0.62), (0, 0, 0)) for sx in (-1, 1)], s.steel, g); tag(tube([(-x * 0.2, 0, z), (-x * 0.2, 0, z + 0.05), (x * 0.2, 0, z + 0.05), (x * 0.2, 0, z)], 0.015, s.steel, g), True); return g
def loft(sections, m, parent, loc=(0, 0, 0), rot=(0, 0, 0), n=20, power=2.0, bevel=0):
    """Body along X from sections (x, half width, half height, centre z). power > 2 squares the cross-section off."""
    v, f = [], []; e = 2.0 / power
    for x, w, h, z in sections:
        for j in range(n): a = 2 * math.pi * j / n; c, s = math.cos(a), math.sin(a); v.append((x, w * math.copysign(abs(c) ** e, c), z + h * math.copysign(abs(s) ** e, s)))
    S = len(sections)
    for i in range(S - 1):
        for j in range(n): a, b = i * n + j, i * n + (j + 1) % n; f.append((a, b, b + n, a + n))
    f += [tuple(reversed(range(n))), tuple(range((S - 1) * n, S * n))]
    for q in range(len(f)): f[q] = tuple(reversed(f[q])) if q < len(f) - 2 else f[q]
    o = mesh(v, f, m, parent, loc, rot, bevel); bm_fix(o); return o
def bm_fix(o):
    """Make all normals point outward."""
    import bmesh; b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free()
def sweep(outline, profile, m, parent, loc=(0, 0, 0), lobes=0, lobe=0.0):
    """Sweep a (outward, up) profile round a closed plan outline. lobes pinches it into hovercraft skirt fingers."""
    P = [Vector(p) for p in outline]; n = len(P); v, f = [], []; per = [0]
    for i in range(n): per.append(per[-1] + (P[(i + 1) % n] - P[i]).length)
    for i in range(n):
        t = (P[(i + 1) % n] - P[i - 1]).normalized(); nr = Vector((t.y, -t.x)); ph = per[i] / per[n] * lobes; pin = abs(math.sin(math.pi * ph)) ** 0.6 if lobes else 1
        for o_, z in profile: q = P[i] + nr * (o_ * (1 - lobe) + o_ * lobe * pin if o_ > 0 else o_); v.append((q.x, q.y, z))
    m_ = len(profile)
    for i in range(n):
        i2 = (i + 1) % n
        for j in range(m_ - 1): f.append((i * m_ + j, i2 * m_ + j, i2 * m_ + j + 1, i * m_ + j + 1))
    o = mesh(v, f, m, parent, loc); bm_fix(o); return o

# ---------------------------------------------------------------- finishing
def settle(r):
    """Give every part a stable tint and texture seed (never the Object Info random value: that changes per heading and would shimmer)."""
    for i, o in enumerate(x for x in r.children_recursive if x.type in {'MESH', 'CURVE', 'FONT'}):
        q = random.Random(i * 7919 + 13); o.color = (o.get('tint', 0.5 + q.uniform(-0.045, 0.045)), q.random(), 0, 1)
def parts(r): return [o for o in r.children_recursive if o.type in {'MESH', 'CURVE', 'FONT'}]
def grade(a, sat=1.10, con=1.06, pivot=0.46):
    """Small shared grade: a touch more colour and contrast so sprites hold up at half size."""
    c = a[..., :3]; l = (c * np.array([0.3, 0.59, 0.11], np.float32)).sum(-1, keepdims=True); c = l + (c - l) * sat; c = pivot + (c - pivot) * con; return np.dstack([np.clip(c, 0, 1), a[..., 3]])

# ---------------------------------------------------------------- fire damage
ASH = '#7D776D'
def char(m, hot=()):
    """Burn a paint the way a real fire does: matt grey-black soot, broad soft areas of fresh orange-brown rust where the paint is gone, pale ash lying on flats and
    heat-bleached scale round the openings. Everything is keyed to world position so neighbouring plates burn as one machine, not as separate speckled tiles.
    hot: [(x, y, z, radius, hole)] in world space. hole > 0 eats a ragged hole of about radius * hole through every skin it meets."""
    if m.get('charred'): return
    m['charred'] = True; g = _Nodes.__new__(_Nodes); g.m, g.t = m, m.node_tree; g.bsdf = b = g.t.nodes['Principled BSDF']; i = b.inputs['Base Color']; src = i.links[0].from_socket if i.links else tuple(i.default_value)
    def soft(v, a, c, lo=0.0, hi=1.0): n = g.new('MapRange', interpolation_type='SMOOTHSTEP'); [g.put(n.inputs[j], x) for j, x in enumerate((v, a, c, lo, hi))]; return n.outputs[0]
    mul = lambda a, c: g.math('MULTIPLY', a, c)
    geo = g.new('NewGeometry'); pos = geo.outputs['Position']; up = soft(g.new('SeparateXYZ', geo.outputs['True Normal']).outputs[2], 0.35, 0.9); z = g.new('SeparateXYZ', pos).outputs[2]
    shift = lambda a, c, d: g.new('VectorMath', pos, (a, c, d), operation='ADD').outputs[0]
    broad, mid, fine, grain = g.noise(shift(3, 9, 1), 0.95, 3, 0.5), g.noise(pos, 2.4, 6, 0.6), g.noise(pos, 9, 6, 0.7), g.noise(pos, 42, 3, 0.6); ashn = g.noise(shift(7, 2, 5), 1.5, 5, 0.62)
    col = g.mix(0.90, src, g.mix(soft(mid, 0.32, 0.68), srgb('#12110F'), srgb('#37332F')))
    rustc = g.mix(soft(fine, 0.3, 0.7), srgb('#4A2C1E'), srgb('#7A4F33')); rustc = g.mix(mul(soft(grain, 0.5, 0.75), 0.6), rustc, srgb('#A06A41')); rm = mul(soft(g.math('ADD', broad, mul(g.math('SUBTRACT', mid, 0.5), 0.55)), 0.545, 0.735), soft(fine, 0.25, 0.55, 0.55, 1.0)); col = g.mix(mul(rm, 0.86), col, rustc)
    run = g.noise(g.new('VectorMath', pos, (13, 13, 0.8), operation='MULTIPLY').outputs[0], 1.0, 4, 0.6); col = g.mix(mul(mul(soft(run, 0.5, 0.66), g.math('SUBTRACT', 1.0, up)), 0.45), col, srgb('#6B432A'))
    col = g.mix(mul(mul(up, soft(g.math('ADD', ashn, mul(g.math('SUBTRACT', fine, 0.5), 0.35)), 0.46, 0.72)), soft(grain, 0.2, 0.6, 0.35, 0.70)), col, srgb(ASH))
    alpha = None
    for x, y, h_, r, hole in hot:
        d = g.math('DIVIDE', g.new('VectorMath', pos, (x, y, h_), operation='DISTANCE').outputs['Value'], r); d = g.math('ADD', d, g.math('ADD', mul(g.math('SUBTRACT', mid, 0.5), 1.7), mul(g.math('SUBTRACT', fine, 0.5), 0.7)))
        col = g.mix(mul(soft(d, 3.0, 1.7), 0.60), col, rustc); col = g.mix(mul(soft(d, 2.0, 1.15), soft(fine, 0.25, 0.6, 0.35, 0.80)), col, srgb('#A39B8E')); col = g.mix(mul(soft(d, 1.25, 0.85), 0.85), col, srgb('#12100F'))
        if hole: a = g.math('GREATER_THAN', d, hole); alpha = a if alpha is None else mul(alpha, a)
    col = g.mix(mul(soft(z, 0.30, 0.0), 0.5), col, srgb('#5A5045'))
    for l in list(i.links): g.t.links.remove(l)
    g.put(i, col)
    for n in ('Roughness', 'Alpha'):
        for l in list(b.inputs[n].links): g.t.links.remove(l)
    b.inputs['Roughness'].default_value = 0.96; b.inputs['Metallic'].default_value = 0; b.inputs['Emission Strength'].default_value = 0; b.inputs['Alpha'].default_value = 1; b.inputs['Specular IOR Level'].default_value = 0.15
    if alpha is not None: g.put(b.inputs['Alpha'], alpha)
def blast(loc, R, parent, petals=6, m=None):
    """What stands round a blown hole: torn strips of plate curled back from the rim, and twisted pipework showing inside. The hole itself is eaten by `char`."""
    L = Vector(loc)
    for i in range(petals):
        a = 2 * math.pi * (i + RNG.uniform(-0.3, 0.3)) / petals; w = R * RNG.uniform(0.16, 0.42); ln = R * RNG.uniform(0.35, 0.95); lift_ = RNG.uniform(0.5, 1.5); c, s_ = math.cos(a), math.sin(a); rad, tan = Vector((c, s_, 0)), Vector((-s_, c, 0)); v, f, n = [], [], 5
        for j in range(n + 1): t = j / n; th = lift_ * t; q = L + rad * (R * 0.96 + ln * math.sin(th * 1.2) / 1.2) + Vector((0, 0, ln * (1 - math.cos(th * 1.3)))); ww = w * (1 - 0.75 * t ** 1.5) * RNG.uniform(0.8, 1.15); v += [q - tan * ww, q + tan * ww * RNG.uniform(0.7, 1.1)]
        f = [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(n)]; o = mesh(v, f, m or M.rust2, parent); o.modifiers.new('s', 'SOLIDIFY').thickness = 0.014
    for i in range(5):
        a = RNG.uniform(0, 6.28); p = L + Vector((math.cos(a) * R * 0.8, math.sin(a) * R * 0.8, -R * 0.75)); q = L + Vector((-math.cos(a + 0.5) * R * 0.6, -math.sin(a + 0.5) * R * 0.6, -R * RNG.uniform(0.3, 0.7))); hose([p, p.lerp(q, 0.5) + Vector((RNG.uniform(-.1, .1), RNG.uniform(-.1, .1), RNG.uniform(-0.02, 0.10))), q], RNG.choice((0.008, 0.012, 0.018)), M.steel, parent)
    box((R * 1.3, R * 0.8, R * 0.5), tuple(L + Vector((0, 0, -R * 0.95))), M.dark, parent, rot=(6, 4, 20), bevel=0.01)
def wires(parent, r, w, m, n=9):
    """The bead and cord wires that are all a fire leaves of a tyre, slumped round the rim."""
    for i in range(n):
        R = r * RNG.uniform(0.60, 0.92); y = w * RNG.uniform(-0.42, 0.42); ph, sl = RNG.uniform(0, 9), RNG.uniform(-0.05, 0.05); pts = []
        for j in range(33): a = j / 32 * 2 * math.pi; q = R * (1 + 0.10 * mnoise.noise(Vector((math.cos(a) * 1.6, math.sin(a) * 1.6, ph)))); pts.append((q * math.cos(a), y + sl * math.sin(a * 2 + ph) + w * 0.12 * mnoise.noise(Vector((math.cos(a) * 3, math.sin(a) * 3, ph + 4))), max(-r * 0.575 + RNG.uniform(0, 0.008), q * math.sin(a) - (R - r * 0.56) * 0.9)))
        tube(pts, RNG.uniform(0.0035, 0.006), m, parent)
def _bb(o, M4):
    c = [M4 @ Vector(q) for q in o.bound_box]; return Vector([min(p[i] for p in c) for i in range(3)]), Vector([max(p[i] for p in c) for i in range(3)])
def buckle(objs, amp=0.05, freq=1.1, seed=3.0, hits=()):
    """Push the whole machine through one smooth displacement field, so it warps as a body and nothing comes adrift."""
    import bmesh; bpy.context.view_layer.update(); s_ = Vector((seed, seed * 2.3, seed * 0.7))
    def field(p):
        d = mnoise.noise_vector(p * freq + s_) * amp + mnoise.noise_vector(p * freq * 3.1 + s_) * amp * 0.22
        for x, y, z, r, _ in hits: v = p - Vector((x, y, z)); l = v.length / (r * 2.2); d += (v.normalized() * 0.10 * r * (1 - l) ** 2 if 0 < l < 1 else Vector())
        return d
    for o in objs:
        W = o.matrix_world; I = W.to_3x3().inverted()
        if o.type == 'MESH':
            if max(o.dimensions) > 0.30 and len(o.data.polygons) < 80:
                bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > 0.16], cuts=3, use_grid_fill=True); bm.to_mesh(o.data); bm.free()
            for v in o.data.vertices: v.co += I @ field(W @ v.co)
            o.data.update()
        elif o.type == 'CURVE':
            for sp in o.data.splines:
                for q in sp.points: c = Vector(q.co[:3]); c += I @ field(W @ c); q.co = (*c, 1)
def scraps(yard, R, n, mats):
    """Torn plate, strip, pipe and fittings thrown out of a wreck. Most of it lands close in."""
    for i in range(n):
        a = RNG.uniform(0, 6.28); d = R * (0.85 + 0.60 * RNG.random() ** 1.7); x, y = d * math.cos(a), d * math.sin(a) * 0.85; z = RNG.uniform(0.02, 0.10) * (1.8 if RNG.random() < 0.16 else 1); q = RNG.random()
        if q < 0.60:
            N = RNG.randint(4, 6); P = [(z * RNG.uniform(0.5, 1.25) * math.cos(j * 6.283 / N + RNG.uniform(-.35, .35)), z * RNG.uniform(0.35, 1.0) * math.sin(j * 6.283 / N + RNG.uniform(-.35, .35))) for j in range(N)]; o = prism(P, 0.010, (x, y, z * 0.18 + 0.008), RNG.choice(mats), yard, rot=(RNG.uniform(-22, 22), RNG.uniform(-22, 22), RNG.uniform(0, 360)), bevel=0)
            import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2, use_grid_fill=True); [setattr(v, 'co', v.co + mnoise.noise_vector(v.co * 9 + Vector((i, 0, 0))) * z * 0.30) for v in bm.verts]; bm.to_mesh(o.data); bm.free()
        elif q < 0.82: b_ = RNG.uniform(0, 6.28); l = z * RNG.uniform(1.0, 2.6); hose([(x, y, 0.012), (x + l * 0.5 * math.cos(b_), y + l * 0.5 * math.sin(b_), 0.012 + z * RNG.uniform(0, 0.5)), (x + l * math.cos(b_ + 0.5), y + l * math.sin(b_ + 0.5), 0.012)], RNG.choice((0.005, 0.008, 0.012)), RNG.choice(mats), yard)
        else: box((z * 0.9, z * 0.45, z * 0.3), (x, y, z * 0.15), RNG.choice(mats), yard, rot=(RNG.uniform(-12, 12), RNG.uniform(-12, 12), RNG.uniform(0, 180)), bevel=0.004)
def burn(s):
    """Turn a freshly built vehicle into its wreck, in place. Crew and cloth go first (nobody is ever left aboard).
    Optional keys in the model's dict: blast [(x, y, z, r)] holes in the hull; tblast the same on the turret; bleach [(x, y, z, r)] scorched openings without a hole;
    gun (x, z, droop degrees) lets everything on the turret forward of x sag; throw +1/-1 the side whose track is shed."""
    h, t = s['hull'], s.get('turret'); R = s.get('size', 1.4); D3 = lambda: Vector((RNG.uniform(-1, 1), RNG.uniform(-1, 1), RNG.uniform(-1, 1))); bpy.context.view_layer.update()
    if t:
        gun = s.get('gun')
        if gun:
            gx, gz, dr = gun; X = Matrix.Translation((gx, 0, gz)) @ Matrix.Rotation(D(dr), 4, 'Y') @ Matrix.Translation((-gx, 0, -gz)); inv = t.matrix_world.inverted()
            for o in list(t.children):
                objs = [q for q in [o] + list(o.children_recursive) if q.type in {'MESH', 'CURVE'}]
                if not objs: continue
                bb = [_bb(q, inv @ q.matrix_world) for q in objs]
                if (min(b[0].x for b in bb) + max(b[1].x for b in bb)) / 2 > gx: o.matrix_basis = X @ o.matrix_basis
        t.parent = h; mx, my, mz = s['mount']; q = s.get('slip', (-0.10, -0.13)); t.location = (mx + q[0], my + q[1], mz - 0.05); tl = s.get('tilt', (7, 6)); t.rotation_euler = (D(tl[0]), D(tl[1]), D(s.get('slew', 32)))
    # cloth, rope and crew are gone; a few steel boxes stay as shells; stowed tyres become rings of wire
    for g in [o for o in h.children_recursive if o.type == 'EMPTY' and o.name.split('.')[0] in ('bx', 'can')]:
        if RNG.random() < 0.4:
            for c in g.children_recursive: c.pop('loose', None) if 'loose' in c else None
            g.rotation_euler.z += D(RNG.uniform(-25, 25)); g.rotation_euler.x += D(RNG.uniform(-8, 8))
    for g in [o for o in h.children_recursive if o.type == 'EMPTY' and o.name.split('.')[0] == 'ot']:
        if RNG.random() < 0.7: w = root('rings'); w.parent = g; w.rotation_euler = (D(90), 0, 0); wires(w, 0.16, 0.05, M.oxide, 4); w.location.z = -0.02
    for o in list(h.children_recursive):
        if o.get('loose') or (o.type in {'MESH', 'CURVE'} and o.data.materials and o.data.materials[0].name in ('g_rope', 'g_rope_t', 'g_canvas', 'g_canvas_t', 'g_tarp', 'g_tarp_t', 'g_leather', 'g_leather_t', 'rope', 'canvas', 'tarp')): bpy.data.objects.remove(o)
    # plates: some blown clean off, some sprung at one corner
    for p in [o for o in h.children_recursive if o.type == 'EMPTY' and o.name.split('.')[0] == 'plate']:
        q = RNG.random(); kids = [c for c in p.children if c.type == 'MESH']; big = max((max(c.dimensions) for c in kids), default=0)
        if q < 0.14 and big < 0.9 and not p.get('keep'):
            for c in list(p.children_recursive): bpy.data.objects.remove(c)
        elif q < 0.40 and big < 0.9: p.rotation_euler = [a + D(RNG.uniform(-7, 7)) for a in p.rotation_euler]; p.location += Vector((RNG.uniform(-.02, .02), RNG.uniform(-.02, .02), RNG.uniform(0, .035)))
    drop = 0.05
    for i, w in enumerate([o for o in h.children_recursive if o.get('wheel')]):
        r = w['wheel']; wd = 0.2
        for c in list(w.children_recursive):
            if c.type in {'MESH', 'CURVE'} and c.data.materials and 'rubber' in c.data.materials[0].name: wd = max(wd, c.dimensions[1]); bpy.data.objects.remove(c)
        wires(w, r, wd, M.oxide); drop = max(drop, r * 0.40); w.rotation_euler.x += D(RNG.uniform(-7, 7)); w.rotation_euler.z += D(RNG.uniform(-9, 9))
    for e in [o for o in h.children if o.get('trk')]:       # crawler tracks: one side shed and lying out ahead, the other slack on its wheels
        a = list(e['trk']); side = 1 if a[0] > 0 else -1
        for c in [c for c in h.children if c.get('shoe') == round(a[0], 3)]: bpy.data.objects.remove(c)
        globals()['TRACK_WRECK'](h, a, side == s.get('throw', -1))
    h.rotation_euler = (D(3.0), D(-2.0), 0); h.location.z = -drop; bpy.context.view_layer.update(); W = h.matrix_world; hits = [(*(W @ Vector(b[:3])), b[3], 0.80) for b in s.get('blast', [])] + [(*(W @ Vector(b[:3])), b[3], 0) for b in s.get('bleach', [])]
    if t: hits += [(*(t.matrix_world @ Vector(b[:3])), b[3], 0.80) for b in s.get('tblast', [])] + [(*(t.matrix_world @ Vector(b[:3])), b[3], 0) for b in s.get('tbleach', [])]
    for x, y, z, r in s.get('blast', []): blast((x, y, z), r, h)
    for x, y, z, r in s.get('tblast', []): blast((x, y, z), r, t, m=T.rust2)
    buckle(parts(h), 0.055, 1.1, sum(map(ord, s.get('id', 'x'))) * 0.37, hits); yard = root('yard'); scraps(yard, R, 46, [M.rust2, M.dark, M.oxide, M.steel, M.rust]); settle(yard)
    for m in bpy.data.materials:
        if m.use_nodes and m.name.split('.')[0] not in ('pit', 'gap') and 'Principled BSDF' in m.node_tree.nodes: char(m, hits)
    return yard
def _cloud(n, w, cells, seed, octaves=4):
    """Plain value noise as an array, 0..1."""
    rs = np.random.RandomState(seed); out = np.zeros((n, w), np.float32); amp, tot = 1.0, 0.0
    for o in range(octaves):
        c = max(2, int(cells * 2 ** o)); g = rs.rand(c + 2, c + 2).astype(np.float32); y = np.linspace(0, c, n, endpoint=False); x = np.linspace(0, c, w, endpoint=False); yi, xi = y.astype(int), x.astype(int); fy, fx = y - yi, x - xi; fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
        a = g[yi][:, xi] * (1 - fx) + g[yi][:, xi + 1] * fx; b = g[yi + 1][:, xi] * (1 - fx) + g[yi + 1][:, xi + 1] * fx; out += amp * (a * (1 - fy[:, None]) + b * fy[:, None]); tot += amp; amp *= 0.55
    return out / tot
def scorch(img, cell, lift, R, seed=1):
    """Burnt ground under a wreck image: a soot-black core breaking up outward, a scorched brown margin and drifts of grey ash."""
    n, w = img.shape[:2]; ys, xs = np.mgrid[0:n, 0:w]; x = (xs + 0.5) / n * cell - cell / 2 * w / n; y = cell / 2 - (ys + 0.5) / n * cell + lift; big, small, ash = _cloud(n, w, cell * 0.9, seed), _cloud(n, w, cell * 5, seed + 1), _cloud(n, w, cell * 1.6, seed + 2); d = np.hypot(x / 1.12, y / 0.92) / R + (big - 0.5) * 0.95 + (small - 0.5) * 0.30
    ss = lambda v, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1)); grit_ = np.random.RandomState(seed + 5).rand(n, w).astype(np.float32); tooth = _cloud(n, w, cell * 11, seed + 3, 3) * 0.84 + grit_ * 0.16; soot = ss(d + (tooth - 0.5) * 0.55, 1.02, 0.58) * (0.50 + 0.50 * ss(small, 0.25, 0.6)) * (0.78 + 0.44 * tooth); brown = ss(d + (tooth - 0.5) * 0.5, 1.24, 0.85); al = np.clip(soot * 0.74 + brown * (1 - soot) * 0.34, 0, 1); k_ = (soot / np.maximum(al, 1e-4))[..., None].clip(0, 1); col = np.array([0.20, 0.15, 0.11]) * (1 - k_) + np.array([0.075, 0.068, 0.062]) * k_
    am = (ss(ash, 0.56, 0.70) * ss(d, 1.02, 0.7))[..., None] * 0.50; col = col * (1 - am) + np.array([0.42, 0.395, 0.365]) * am; edge = np.minimum(np.minimum(xs, w - 1 - xs), np.minimum(ys, n - 1 - ys)) / n; al = (al * ss(edge, 0.0, 0.06)).astype(np.float32); A = img[..., 3]; out = A + al * (1 - A); return np.dstack([(img[..., :3] * A[..., None] + col * (al * (1 - A))[..., None]) / np.maximum(out, 1e-5)[..., None], out]).astype(np.float32)
