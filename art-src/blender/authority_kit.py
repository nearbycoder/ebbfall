"""Cordon Authority construction kit: sheets, finish, rotors and the Part-based toolkit of the first pass. Sits on top of ebbkit.

Art direction v2: new models are built with gritkit plus the issued fittings in authority_parts.py (`from authority_parts import *`). This file still serves
models made from Parts: its material names now resolve to the worn paints of grit.py, and `sheet`, `single` and `look` apply grit.grade themselves.

How an Authority hull is made: one closed solid is sliced into ceramic and cobalt plates with real gaps between them, over a slightly
smaller black core. That gives flush colour panels and gasketed seams that follow any shape. Everything is baked into root space, so procedural
wear is continuous from plate to plate and identical in every heading.
"""
import bpy, bmesh, math, os, json, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Matrix, Vector, noise as _mn
import ebbkit as k
from ebbkit import PPU, HEADINGS, ART, srgb
import rigs_kit as rk, grit, gritkit

UNITS = os.path.join(ART, 'Units')
WORK = os.path.join(k.ROOT, '.work', 'authority')

def reset(samples=40):
    """Fresh scene. ebbkit keeps its shadow catcher in a module global, which a new scene has just deleted."""
    k.reset(samples); k._catcher = None
    try: bpy.context.preferences.addons['cycles'].preferences.kernel_optimization_level = 'OFF'      # per-scene Metal kernels can take minutes to compile on a busy machine
    except Exception: pass

# ---------------------------------------------------------------- materials
class G:
    """Tiny node-graph helper."""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.b = s.t.nodes['Principled BSDF']
    def n(s, kind, **kw):
        n = s.t.nodes.new(kind)
        for a, v in kw.items(): setattr(n, a, v)
        return n
    def put(s, sock, v):
        if hasattr(v, 'links'): s.t.links.new(v, sock)
        else: sock.default_value = v
    def math(s, op, a, b=0.0, c=None, clamp=False):
        n = s.n('ShaderNodeMath', operation=op, use_clamp=clamp); s.put(n.inputs[0], a); s.put(n.inputs[1], b)
        if c is not None: s.put(n.inputs[2], c)
        return n.outputs[0]
    def ramp(s, v, a, b, lo=0.0, hi=1.0):
        n = s.n('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); s.put(n.inputs[0], v)
        for i, x in zip((1, 2, 3, 4), (a, b, lo, hi)): s.put(n.inputs[i], x)
        return n.outputs[0]
    def noise(s, scale, detail=6, rough=0.6, stretch=None, off=0.0):
        v = s.n('ShaderNodeTexCoord').outputs['Object']
        if stretch or off:
            mp = s.n('ShaderNodeMapping'); s.put(mp.inputs[0], v); mp.inputs['Scale'].default_value = stretch or (1, 1, 1); mp.inputs['Location'].default_value = (off, off * 0.7, off * 0.3); v = mp.outputs[0]
        n = s.n('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough; s.put(n.inputs['Vector'], v); return n.outputs[0]
    def mix(s, a, b, f, mode='MIX'):
        n = s.n('ShaderNodeMix', data_type='RGBA', blend_type=mode); s.put(n.inputs[0], f); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return n.outputs[2]

def paint(name, color, rough=0.45, metal=0.0, var=0.10, chips=0.35, chip='#4B5661', grime=0.5, crust=0.0, streak=0.3, dust=0.12, crust_col='#BFAE8C', grime_col='#5B5346', soot=0.0, spec=0.35, coat=0.0):
    """Layered surface. crust: height (units) that salt climbs from the ground. soot: 0..1 burned."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    g = G(name); b = g.b; base = srgb(color); geo = g.n('ShaderNodeNewGeometry'); nsep = g.n('ShaderNodeSeparateXYZ'); g.put(nsep.inputs[0], geo.outputs['Normal']); nz = nsep.outputs[2]
    osep = g.n('ShaderNodeSeparateXYZ'); g.put(osep.inputs[0], g.n('ShaderNodeTexCoord').outputs['Object']); z = osep.outputs[2]
    fine = g.noise(5.0); broad = g.noise(1.3, 3, 0.5, off=3.1)
    out = g.mix(base, tuple(c * (1 - 2.2 * var) for c in base[:3]) + (1,), g.ramp(broad, 0.42, 0.68))
    out = g.mix(out, tuple(c * (1 - 1.4 * var) for c in base[:3]) + (1,), g.ramp(fine, 0.5, 0.7))
    if dust: out = g.mix(out, srgb(crust_col), g.math('MULTIPLY', g.math('MULTIPLY', g.ramp(nz, 0.6, 0.95), g.ramp(broad, 0.45, 0.62)), dust))
    if streak:
        st = g.ramp(g.noise(1.0, 5, 0.6, (9, 9, 0.9)), 0.52, 0.7); side = g.ramp(nz, 0.75, 0.35); out = g.mix(out, srgb(grime_col), g.math('MULTIPLY', g.math('MULTIPLY', st, side), streak))
    if grime:
        ao = g.n('ShaderNodeAmbientOcclusion', samples=8); ao.inputs['Distance'].default_value = 0.22; occ = g.ramp(ao.outputs['AO'], 0.72, 0.2); out = g.mix(out, srgb(grime_col), g.math('MULTIPLY', g.math('MULTIPLY', occ, g.ramp(fine, 0.25, 0.6, 0.45, 1)), grime))
    if crust:
        edge = g.math('ADD', g.math('DIVIDE', z, crust), g.math('MULTIPLY', g.math('SUBTRACT', g.noise(6.5, 8, 0.7, off=1.7), 0.5), 2.2)); out = g.mix(out, srgb(crust_col), g.ramp(edge, 1.05, 0.35, 0, 0.86))
    if chips:
        bv = g.n('ShaderNodeBevel', samples=4); bv.inputs['Radius'].default_value = 0.035; d = g.n('ShaderNodeVectorMath', operation='DOT_PRODUCT'); g.put(d.inputs[0], bv.outputs[0]); g.put(d.inputs[1], geo.outputs['Normal'])
        e = g.ramp(d.outputs['Value'], 0.99, 0.93); n2 = g.ramp(g.noise(7.5, 7, 0.7, off=5.3), 0.64 - chips * 0.22, 0.67 - chips * 0.2); spall = g.ramp(g.noise(4.2, 8, 0.75, off=9.1), 0.72 - chips * 0.06, 0.735 - chips * 0.06)
        out = g.mix(out, srgb(chip), g.math('MAXIMUM', g.math('MULTIPLY', e, n2), g.math('MULTIPLY', spall, 0.75)))
    if soot:
        s = g.math('ADD', g.ramp(g.noise(1.6, 7, 0.68, off=7.7), 0.66 - soot * 0.42, 0.74 - soot * 0.30), 0.0); out = g.mix(out, srgb('#17181A'), g.math('MULTIPLY', s, 0.55 + 0.42 * soot)); d = 1 - 0.50 * soot; out = g.mix(out, (d, d * 0.97, d * 0.93, 1), 1.0, 'MULTIPLY'); ash = g.ramp(g.noise(8, 8, 0.75, off=2.2), 0.58, 0.72); out = g.mix(out, srgb('#8A8378'), g.math('MULTIPLY', ash, 0.35 * soot))
    g.put(b.inputs['Base Color'], out); b.inputs['Metallic'].default_value = metal; b.inputs['Specular IOR Level'].default_value = spec; b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.18
    g.put(b.inputs['Roughness'], g.ramp(fine, 0.3, 0.7, max(0.05, rough - 0.08), min(1, rough + 0.15) + soot * 0.2)); return g.m

def glow(name, color, strength):
    if name in bpy.data.materials: return bpy.data.materials[name]
    g = G(name); c = srgb(color); g.b.inputs['Base Color'].default_value = c; g.b.inputs['Emission Color'].default_value = c; g.b.inputs['Emission Strength'].default_value = strength; g.b.inputs['Roughness'].default_value = 0.3; return g.m

# Albedos are darker than the palette hexes on purpose: under the shared sun a top face renders close to the palette value.
_SPEC = dict(
    ceramic=dict(color='#EBEFF3', rough=0.42, var=0.07, chips=0.42, grime=0.65, crust=0.42, streak=0.45, coat=0.1),
    shade=dict(color='#A2ABB7', rough=0.5, var=0.09, chips=0.35, grime=0.6, crust=0.42, streak=0.35),
    cobalt=dict(color='#3259DE', rough=0.42, var=0.10, chips=0.34, chip='#AEB8C8', grime=0.45, crust=0.36, streak=0.25, dust=0.05, coat=0.1),
    navy=dict(color='#1B2A66', rough=0.5, var=0.12, chips=0.35, chip='#7C88A8', grime=0.4, crust=0.36, dust=0.10),
    gasket=dict(color='#14171C', rough=0.8, var=0.1, chips=0, grime=0, streak=0, dust=0.10),
    under=dict(color='#2A3038', rough=0.7, var=0.15, chips=0.3, chip='#7C858C', grime=0.4, crust=0.5, dust=0.25),
    steel=dict(color='#69727B', rough=0.42, metal=0.6, var=0.15, chips=0.4, chip='#A6AEB5', grime=0.6, crust=0.35),
    gun=dict(color='#3A424C', rough=0.38, metal=0.55, var=0.12, chips=0.45, chip='#8B949D', grime=0.4, dust=0.08),
    tooth=dict(color='#A9ADAE', rough=0.35, metal=0.4, var=0.2, chips=0.3, chip='#D8DADA', grime=0.5, streak=0, dust=0.1),
    rubber=dict(color='#1C1F23', rough=0.9, var=0.2, chips=0, grime=0.3, crust=0.55, crust_col='#A29175', dust=0.3),
    track=dict(color='#30353B', rough=0.6, metal=0.3, var=0.2, chips=0.6, chip='#959DA4', grime=0.4, crust=0.45, crust_col='#A29175', dust=0.3),
    glass=dict(color='#0C1830', rough=0.12, var=0.05, chips=0, grime=0.1, dust=0.05, streak=0, spec=0.8),
    brass=dict(color='#C08A2E', rough=0.4, metal=0.3, var=0.1, chips=0.3, grime=0.4),
    spoil=dict(color='#8C6A4C', rough=0.95, var=0.22, chips=0, grime=0.6, streak=0, dust=0.35),
    concrete=dict(color='#8F9299', rough=0.9, var=0.14, chips=0.5, chip='#6A6C70', grime=0.7, crust=0.12, streak=0.5, dust=0.22),
)
_PAINT = paint
BURN = 0.0            # set while building a wreck
AGE = 0.0             # extra decades of weather
_WORN = dict(ceramic='enamel', shade='enamel2', cobalt='cobalt', navy='amark', gasket='ink', under='gunmetal', steel='steel', gun='gunmetal', tooth='steel', rubber='rubber', track='dark', brass='brass', spoil='rust2', concrete='concrete')
def M(name, ground=1.0):
    """Worn Authority paint by its first-pass name. ground: anything above 0 takes the salt and mud that climb from the flats; 0 for turrets and aircraft."""
    if paint is not _PAINT: return paint(name)          # somebody swapped the paint shop for another style (story_models.py inks these shapes)
    if name in ('lamp', 'lampwhite'): return rk.simple('lamp_dead', '#2B333C') if BURN else rk.simple('alamp', '#CFE4FF', emit=1.2)
    if name == 'ember': return glow('ember', '#FF6A1E', 2.2)
    if name == 'glass': return rk.M.glass
    n = _WORN.get(name, name); low = ground > 0; c = dict(grit.LOW[n]); t = c.pop('target'); c['salt'] = c.get('salt', 0.5) * min(1, ground) if low else 0; key = f'p_{n}_{ground:g}'
    if AGE: c['rust'] = min(1, c.get('rust', 0.5) + 0.3 * AGE); c['fail'] = min(1, c.get('fail', 0.5) + 0.15 * AGE); key += '_old'
    m = grit.paint(key + ('_burn' if BURN else ''), t, **c)
    if BURN: rk.char(m)
    return m

# ---------------------------------------------------------------- mesh plumbing
class Part:
    """A root plus the material family it uses. Everything added through it is baked into root space."""
    def __init__(s, name, ground=1.0): s.root = k.root(name); s.ground = ground; s.muted = []
    def m(s, name): return M(name, s.ground) if isinstance(name, str) else name
    def add(s, o):
        o = bake(o); o.parent = s.root; return stash(o)
def stash(o):
    """Finished parts leave the scene until render time, or every later step would re-evaluate all of them."""
    for c in list(o.users_collection): c.objects.unlink(o)
    return o
def settle(r):
    """Stable tint and texture seed for every part that has none yet (the worn paints read both from the object colour)."""
    for i, o in enumerate(x for x in r.children_recursive if x.type in {'MESH', 'CURVE'}):
        if tuple(o.color) == (1, 1, 1, 1): q = random.Random(i * 7919 + 13); o.color = (o.get('tint', 0.5 + q.uniform(-0.07, 0.07)), q.random(), 0, 1)
def unstash(r):
    for o in r.children_recursive:
        if not o.users_collection: bpy.context.scene.collection.objects.link(o)
def bake(o):
    """Apply modifiers and transform so object space equals root space."""
    if not o.users_collection: bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); mats = [m for m in o.data.materials]; o.parent = None
    if o.type == 'CURVE': n = bpy.data.objects.new('tube', me); bpy.context.scene.collection.objects.link(n); bpy.data.objects.remove(o); o = n
    else: o.modifiers.clear(); o.data = me
    if not me.materials:
        for m in mats: me.materials.append(m)
    o.matrix_world = Matrix.Identity(4); return o
def _solid(v, f, m, bevel=0.0, seg=3, smooth=40):
    me = bpy.data.meshes.new('solid'); me.from_pydata(v, [], f); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.update(); o = bpy.data.objects.new('solid', me); bpy.context.scene.collection.objects.link(o); k._finish(o, m, None, (0, 0, 0), (0, 0, 0), bevel, seg); return o

def seg(o, n):
    for md in o.modifiers:
        if md.type == 'BEVEL': md.segments = n
    return o
def box(p, size, loc, m, rot=(0, 0, 0), bevel=0.03, taper=(1, 1), n=3): return p.add(seg(k.box(size, loc, p.m(m), None, rot, bevel, taper), n))
def cyl(p, r, h, loc, m, axis='Z', rot=(0, 0, 0), bevel=0.015, verts=28, r2=None): return p.add(k.cyl(r, h, loc, p.m(m), None, axis, rot, bevel, verts, r2))
def sph(p, r, loc, m, scale=(1, 1, 1), sg=24): return p.add(k.sph(r, loc, p.m(m), None, scale, sg))
def torus(p, R, r, loc, m, axis='Z', rot=(0, 0, 0)): return p.add(k.torus(R, r, loc, p.m(m), None, axis, rot))
def prism(p, outline, h, loc, m, rot=(0, 0, 0), bevel=0.03, axis='Z', top=1.0, n=3): return p.add(seg(k.prism(outline, h, loc, p.m(m), None, rot, bevel, axis, top), n))
def tube(p, pts, r, m): return p.add(k.tube(pts, r, p.m(m), None))
def mirror_y(fn):
    """Call fn(side) for port (+1) and starboard (-1)."""
    for s in (1, -1): fn(s)

def stations(rows):
    """Vertices and faces of a hull lofted along X. Each row: (x, z_bottom, z_waist, z_top, half_bottom, half_waist, half_top)."""
    v, f = [], []
    for x, zb, zm, zt, wb, wm, wt in rows: v += [(x, -wb, zb), (x, -wm, zm), (x, -wt, zt), (x, wt, zt), (x, wm, zm), (x, wb, zb)]
    n = len(rows)
    for i in range(n - 1):
        a, b = i * 6, i * 6 + 6
        for j in range(6): j2 = (j + 1) % 6; f.append((a + j, b + j, b + j2, a + j2))
    f.append(tuple(range(5, -1, -1))); f.append(tuple(range((n - 1) * 6, n * 6))); f = [tuple(reversed(q)) for q in f]
    return v, f
def rounded(outline, r, n=4):
    """Round the corners of a plan outline."""
    out = []; L = len(outline)
    for i in range(L):
        p, a, b = Vector(outline[i]), Vector(outline[i - 1]), Vector(outline[(i + 1) % L]); u, w = (a - p), (b - p); d = min(r, u.length * 0.45, w.length * 0.45); s, e = p + u.normalized() * d, p + w.normalized() * d
        for j in range(n + 1): t = j / n; q = (1 - t) ** 2 * s + 2 * t * (1 - t) * p + t * t * e; out.append((q.x, q.y))
    return out
def ngon(n, r, phase=0.0): return [(r * math.cos(phase + i * 2 * math.pi / n), r * math.sin(phase + i * 2 * math.pi / n)) for i in range(n)]
def rect(x0, x1, y0, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

def _bool(o, cutter, op, solver='MANIFOLD'):
    md = o.modifiers.new('x', 'BOOLEAN'); md.operation = op; md.object = cutter; md.solver = solver
def _region(outline, z0, z1, grow=0.0, rot=None):
    """Cutting volume from a plan outline, optionally grown outward."""
    if grow:
        n = len(outline); out = []
        for i in range(n):
            p, a, b = Vector(outline[i]), Vector(outline[i - 1]), Vector(outline[(i + 1) % n]); e1, e2 = (p - a).normalized(), (b - p).normalized(); n1, n2 = Vector((e1.y, -e1.x)), Vector((e2.y, -e2.x)); h = n1 + n2; h = h / max(h.dot(n1), 0.35) * 1.0 if h.length > 1e-4 else n1; out.append(tuple(p + h * grow))
        outline = out
    v = [(x, y, z0) for x, y in outline] + [(x, y, z1) for x, y in outline]; n = len(outline); f = [tuple(reversed(range(n))), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    o = _solid(v, f, None); 
    if rot is not None: o.matrix_world = rot
    return o
def _copy(o):
    c = bpy.data.objects.new('copy', o.data.copy()); bpy.context.scene.collection.objects.link(c); c.matrix_world = o.matrix_world.copy(); return c
def clad(p, solid, base='ceramic', plates=(), seams=(), gap=0.035, inset=0.035, core='gasket', crisp=0.010, zr=(-5, 20)):
    """Turn a closed solid into plates over a dark core.
    plates: (material, plan outline) or (material, outline, z0, z1). seams: plan segments (x0, y0, x1, y1) cut right through, or (x0, y0, x1, y1, width)."""
    solid = bake(solid); solid.data.materials.clear(); cs = [v.co for v in solid.data.vertices]; lo0, hi0 = [min(c[i] for c in cs) for i in range(3)], [max(c[i] for c in cs) for i in range(3)]
    inner = _copy(solid); inner.data.materials.append(p.m(core)); nr = [v.normal.copy() for v in inner.data.vertices]
    for v, q in zip(inner.data.vertices, nr): v.co -= q * inset
    inner.parent = p.root; slots = []; jobs = []; body = []; cutters = []; made = []
    for s in seams:
        x0, y0, x1, y1 = s[:4]; w = (s[4] if len(s) > 4 else gap) / 2; d = Vector((x1 - x0, y1 - y0)).normalized(); q = Vector((-d.y, d.x)) * w; slots.append(_region([(x0 - q.x, y0 - q.y), (x1 - q.x, y1 - q.y), (x1 + q.x, y1 + q.y), (x0 + q.x, y0 + q.y)], *zr))
    for pl in plates:
        z0, z1 = (pl[2], pl[3]) if len(pl) > 3 else zr; g = gap if len(pl) > 3 else 0; r, gr = _region(pl[1], z0, z1), _region(pl[1], z0 - g, z1 + g, gap); cutters += [r, gr]; jobs.append((pl[0], [(r, 'INTERSECT')])); body.append((gr, 'DIFFERENCE'))
    jobs.insert(0, (base, body))
    for m, ops in jobs:
        for solver in ('MANIFOLD', 'EXACT', 'FLOAT'):
            o = _copy(solid); o.data.materials.append(p.m(m))
            for c, op in ops + [(c, 'DIFFERENCE') for c in slots]: _bool(o, c, op, solver)
            if crisp: bv = o.modifiers.new('c', 'BEVEL'); bv.width = crisp; bv.segments = 1; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(50)
            bake(o); vs = [v.co for v in o.data.vertices]
            if vs and all(min(c[i] for c in vs) > lo0[i] - 0.02 and max(c[i] for c in vs) < hi0[i] + 0.02 for i in range(3)): break
            bpy.data.objects.remove(o); o = None
        if o is None: print('WARNING plate failed', p.root.name, m, [round(x, 2) for x in (*lo0, *hi0)]); continue
        o.parent = p.root; o.data.set_sharp_from_angle(angle=math.radians(38)); made.append(stash(o))
    stash(inner)
    for c in cutters + slots + [solid]: bpy.data.objects.remove(c)
    return made + [inner]
def revolve(profile, n=40, bevel=0.0, centre=(0, 0)):
    """Closed solid of revolution about Z from (radius, z) points, bottom to top."""
    v, f = [], []; m = len(profile)
    for r, z in profile: v += [(centre[0] + r * math.cos(i * 2 * math.pi / n), centre[1] + r * math.sin(i * 2 * math.pi / n), z) for i in range(n)]
    for j in range(m - 1): f += [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for i in range(n)]
    f += [tuple(reversed(range(n))), tuple(range((m - 1) * n, m * n))]; return _solid(v, f, None, bevel, 2)
def ring(profile, centre=(0, 0), n=48):
    """Open ring of revolution: the (radius, z) profile is a closed loop."""
    v, f = [], []; m = len(profile)
    for r, z in profile: v += [(centre[0] + r * math.cos(i * 2 * math.pi / n), centre[1] + r * math.sin(i * 2 * math.pi / n), z) for i in range(n)]
    for j in range(m): j2 = (j + 1) % m; f += [(j * n + i, j * n + (i + 1) % n, j2 * n + (i + 1) % n, j2 * n + i) for i in range(n)]
    return _solid(v, f, None)
def hull(rows, bevel=0.08, n=4): v, f = stations(rows); return _solid(v, f, None, bevel, n)
def slab(outline, z0, z1, bevel=0.06, n=4, top=1.0): return seg(k.prism(outline, z1 - z0, (0, 0, (z0 + z1) / 2), None, None, (0, 0, 0), bevel, 'Z', top), n)

# ---------------------------------------------------------------- fittings
def bolts(p, pts, r=0.022, h=0.02, m='steel'):
    v, f = [], []
    for x, y, z in pts:
        b = len(v); v += [(x + r * math.cos(i * math.pi / 3), y + r * math.sin(i * math.pi / 3), z - 0.02) for i in range(6)] + [(x + r * .85 * math.cos(i * math.pi / 3), y + r * .85 * math.sin(i * math.pi / 3), z + h) for i in range(6)]
        f += [tuple(b + 6 + i for i in range(6))] + [(b + i, b + (i + 1) % 6, b + 6 + (i + 1) % 6, b + 6 + i) for i in range(6)]
    return p.add(_solid(v, f, p.m(m)))
def lampstrip(p, size, loc, rot=(0, 0, 0), m='lamp', rim=0.03):
    """Recessed lamp bar: dark housing with the light set into its upward / outward face (+X of the strip's own frame for thin strips, +Z otherwise)."""
    x, y, z = size; box(p, (x + rim * 2, y + rim * 2, z), loc, 'gasket', rot, 0.012, n=2); R = Matrix.Rotation(math.radians(rot[2]), 3, 'Z') @ Matrix.Rotation(math.radians(rot[1]), 3, 'Y') @ Matrix.Rotation(math.radians(rot[0]), 3, 'X'); q = Vector(loc) + R @ Vector((0, 0, z * 0.5)); box(p, (x, y, 0.02), q, m, rot, 0.006, n=1)
def headlamp(p, r, loc, rot=(0, 0, 0), m='lampwhite'):
    cyl(p, r * 1.35, r * 0.9, loc, 'gasket', 'X', rot, 0.008, 16); R = Matrix.Rotation(math.radians(rot[2]), 3, 'Z') @ Matrix.Rotation(math.radians(rot[1]), 3, 'Y'); q = Vector(loc) + R @ Vector((r * 0.45, 0, 0)); cyl(p, r, 0.02, q, m, 'X', rot, 0.0, 16)
def grille(p, size, loc, n=5, along='x', frame='gasket', slat='steel', rot=0.0):
    """Louvred intake set in a dark tray, slats tilted to catch the sun."""
    x, y, z = size; ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot)); box(p, (x, y, z), loc, frame, (0, 0, rot), 0.01, n=1)
    for i in range(n):
        t = (i + 0.5) / n - 0.5; dx, dy = (t * x * 0.94, 0) if along == 'x' else (0, t * y * 0.94); q = (loc[0] + dx * ca - dy * sa, loc[1] + dx * sa + dy * ca, loc[2] + z / 2 + 0.005)
        box(p, (x * 0.94 / n * 0.62, y * 0.88, 0.018) if along == 'x' else (x * 0.88, y * 0.94 / n * 0.62, 0.018), q, slat, (0, 28, rot) if along == 'x' else (-28, 0, rot), 0.0)
def hatch(p, r, loc, m='ceramic', hinge=180):
    x, y, z = loc; cyl(p, r * 1.16, 0.03, (x, y, z), 'gasket', bevel=0.005); cyl(p, r, 0.07, (x, y, z + 0.02), m, bevel=0.025); cyl(p, r * 0.55, 0.02, (x, y, z + 0.06), 'shade', bevel=0.006)
    a = math.radians(hinge); box(p, (0.07, r * 0.9, 0.06), (x + math.cos(a) * r * 1.05, y + math.sin(a) * r * 1.05, z + 0.02), 'steel', (0, 0, hinge), 0.012, n=1); b = a + math.pi; tube(p, [(x + math.cos(b) * r * 0.55 - math.sin(b) * 0.06, y + math.sin(b) * r * 0.55 + math.cos(b) * 0.06, z + 0.07), (x + math.cos(b) * r * 0.75, y + math.sin(b) * r * 0.75, z + 0.1), (x + math.cos(b) * r * 0.55 + math.sin(b) * 0.06, y + math.sin(b) * r * 0.55 - math.cos(b) * 0.06, z + 0.07)], 0.012, 'gun')
def serial(p, loc, w=0.5, h=0.09, rot=0.0, seed=1, m='navy', flat=True):
    """Stencilled serial block: an abstract run of bars, never letters."""
    r = random.Random(seed); ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot)); t = 0.0
    while t < w:
        b = r.choice((0.016, 0.026, 0.045)); hh = r.choice((1, 1, 0.6)) * h
        if t + b > w: break
        dx, dy = t + b / 2 - w / 2, (hh - h) / 2; q = (loc[0] + dx * ca - dy * sa, loc[1] + dx * sa + dy * ca, loc[2]); box(p, (b, hh, 0.008), q, m, (0, 0, rot), 0.0); t += b + r.choice((0.018, 0.026))
def gatemark(p, loc, s=0.3, rot=0.0, m='ceramic'):
    """The Authority's mark: a sluice gate, three leaves under a lintel, over a water line."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for dx, dy, w, h in ((0, 0.42, 1.0, 0.16), (-0.36, 0.02, 0.2, 0.52), (0, 0.10, 0.2, 0.36), (0.36, 0.02, 0.2, 0.52), (0, -0.42, 1.0, 0.12)): box(p, (w * s, h * s, 0.008), (loc[0] + (dx * ca - dy * sa) * s, loc[1] + (dx * sa + dy * ca) * s, loc[2]), m, (0, 0, rot), 0.0)
def rail(p, pts, h=0.3, r=0.014, m='steel', mid=True, closed=False):
    """Handrail with posts along a path of (x, y, z) deck points."""
    if closed: pts = list(pts) + [pts[0]]
    tube(p, [(x, y, z + h) for x, y, z in pts], r, m)
    if mid: tube(p, [(x, y, z + h * 0.52) for x, y, z in pts], r * 0.75, m)
    for x, y, z in pts: tube(p, [(x, y, z - 0.02), (x, y, z + h)], r, m)
def ladder(p, a, b, w=0.22, n=8, r=0.012, m='steel', side=(0, 1, 0)):
    a, b, s = Vector(a), Vector(b), Vector(side).normalized() * w / 2; tube(p, [a - s, b - s], r, m); tube(p, [a + s, b + s], r, m)
    for i in range(n): q = a.lerp(b, (i + 0.5) / n); tube(p, [q - s, q + s], r * 0.8, m)
def cable(p, a, b, sag=0.1, r=0.016, m='rubber', n=7):
    a, b = Vector(a), Vector(b); tube(p, [tuple(a.lerp(b, i / n) + Vector((0, 0, -sag * 4 * (i / n) * (1 - i / n)))) for i in range(n + 1)], r, m)
def aerial(p, loc, h=0.7, lean=(-0.12, 0), m='gun'):
    x, y, z = loc; cyl(p, 0.035, 0.07, (x, y, z + 0.03), 'gasket', bevel=0.008, verts=12); tube(p, [(x, y, z), (x + lean[0] * 0.4, y + lean[1] * 0.4, z + h * 0.6), (x + lean[0], y + lean[1], z + h)], 0.011, m); sph(p, 0.022, (x + lean[0], y + lean[1], z + h), 'lamp', sg=8)
def track(p, x0, x1, y, w, h, z=0.0, pitch=0.13, wheels=5, side=1, m='track'):
    """Track run seen from above: loop body, cleats all the way round, road wheels on the outer face."""
    r = h / 2; L = x1 - x0; pts = []; N = 10
    for i in range(N + 1): a = -math.pi / 2 + math.pi * i / N; pts.append((x1 - r + r * math.cos(a), z + r + r * math.sin(a)))
    for i in range(N + 1): a = math.pi / 2 + math.pi * i / N; pts.append((x0 + r + r * math.cos(a), z + r + r * math.sin(a)))
    prism(p, [(a, b) for a, b in pts], w * 0.92, (0, y, 0), 'rubber', bevel=0.0, axis='Y'); loop = []; per = 0; seq = pts + [pts[0]]
    for a, b in zip(seq, seq[1:]): per += math.dist(a, b)
    n = max(8, round(per / pitch)); d = 0; tgt = [i * per / n for i in range(n)]; j = 0
    for a, b in zip(seq, seq[1:]):
        l = math.dist(a, b)
        while j < n and tgt[j] <= d + l + 1e-6 and l > 1e-6: t = (tgt[j] - d) / l; ang = math.atan2(b[1] - a[1], b[0] - a[0]); loop.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, ang)); j += 1
        d += l
    v, f = [], []
    for cx, cz, a in loop:
        ca, sa = math.cos(a), math.sin(a); hl, ht = per / n * 0.34, 0.032; b = len(v)
        for yy in (-w / 2, w / 2):
            for lx, lz in ((-hl, -0.01), (hl, -0.01), (hl * 0.7, -0.01 - ht), (-hl * 0.7, -0.01 - ht)): v.append((cx + lx * ca - lz * sa, y + yy, cz + lx * sa + lz * ca))
        f += [(b, b + 1, b + 2, b + 3), (b + 7, b + 6, b + 5, b + 4)] + [(b + i, b + 4 + i, b + 4 + (i + 1) % 4, b + (i + 1) % 4) for i in range(4)]
    p.add(_solid(v, f, p.m(m)))
    for i in range(wheels): cx = x0 + r + (L - 2 * r) * i / max(1, wheels - 1); cyl(p, r * 0.74, 0.05, (cx, y + side * w * 0.48, z + r), 'under', 'Y', bevel=0.015); cyl(p, r * 0.32, 0.08, (cx, y + side * w * 0.5, z + r), 'shade', 'Y', bevel=0.012, verts=14)
def tyre(p, r, w, loc, hub='shade', lugs=14, cap='cobalt'):
    """Road wheel with tread lugs and a dished ceramic hub on both faces."""
    x, y, z = loc; cyl(p, r, w, loc, 'rubber', 'Y', bevel=min(0.06, r * 0.22), verts=32); v, f = [], []
    for i in range(lugs):
        a = i * 2 * math.pi / lugs
        for s in (-1, 1):
            b = len(v); a2 = a + s * 0.05 * math.pi / lugs * 4
            for yy in (0.04 * w * s, 0.5 * w * s):
                for da, rr in ((-0.28, r - 0.01), (0.28, r - 0.01), (0.2, r + 0.022), (-0.2, r + 0.022)): q = a2 + da * 2 * math.pi / lugs; v.append((x + rr * math.cos(q), y + yy, z + rr * math.sin(q)))
            f += [(b, b + 1, b + 2, b + 3), (b + 7, b + 6, b + 5, b + 4)] + [(b + j, b + 4 + j, b + 4 + (j + 1) % 4, b + (j + 1) % 4) for j in range(4)]
    p.add(_solid(v, f, p.m('rubber')))
    for s in (-1, 1): cyl(p, r * 0.56, 0.03, (x, y + s * w * 0.5, z), hub, 'Y', bevel=0.01, verts=20); cyl(p, r * 0.22, 0.06, (x, y + s * w * 0.52, z), cap, 'Y', bevel=0.012, verts=14)
def barrel(p, length, r, base, sleeve=0.45, brake=True, m='gun', ring='cobalt', drop=0.0):
    """Gun barrel along +X from `base`, with thermal sleeve, coloured band and a slotted muzzle brake. Returns the muzzle point."""
    x, y, z = base; cyl(p, r, length, (x + length / 2, y, z), m, 'X', bevel=0.004, verts=20); cyl(p, r * 1.5, length * sleeve, (x + length * sleeve / 2, y, z), 'ceramic', 'X', bevel=r * 0.25, verts=24); cyl(p, r * 1.62, length * 0.07, (x + length * sleeve * 0.98, y, z), ring, 'X', bevel=0.008, verts=24)
    if brake:
        cyl(p, r * 1.7, r * 4.2, (x + length - r * 2.1, y, z), m, 'X', bevel=r * 0.3, verts=20)
        for i in (-1, 1): box(p, (r * 0.8, r * 3.6, r * 1.3), (x + length - r * 2.1 + i * r * 0.95, y, z), 'gasket', bevel=0.0)
    cyl(p, r * 0.72, 0.012, (x + length, y, z), 'gasket', 'X', bevel=0.0, verts=16); return (x + length, y, z)

def rock(p, r, loc, seed=0, m='spoil'):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=r, subdivisions=2, location=loc); o = bpy.context.object
    for v in o.data.vertices: v.co *= 1 + 0.45 * _mn.noise(v.co / r * 1.1 + Vector((seed * 1.7, seed, 0)))
    o.rotation_euler = (seed, seed * 2.1, seed * 0.7); o.data.materials.append(p.m(m)); o.data.update(); return p.add(o)

# ---------------------------------------------------------------- sheets
def _hide(objs, v):
    for o in objs: o.hide_render = v
def fit(parts, shadow_parts=(), headings=range(HEADINGS), margin=0.06, snap=16):
    """Smallest cell and lift that hold every heading of some meshes, with the ground shadow of others. Whips and wires cast nothing worth keeping."""
    def cloud(objs, solid):
        out = []
        for o in objs:
            lo, hi, sp = _span(o); d = hi - lo
            if solid and (sp < 0.08 or (max(d.x, d.y) < 0.22 and d.z > 0.35)): continue
            a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', a); out.append(a.reshape(-1, 3))
        return np.concatenate(out) if out else np.zeros((1, 3), np.float32)
    A, B = cloud(parts, False), cloud(shadow_parts, True); xs, ys = [0.0], [0.0]
    for h in headings:
        t = h * 2 * math.pi / HEADINGS; c, n = math.cos(t), math.sin(t)
        for P, fx, fy in ((A, 0, k.K), (B, 0, 0), (B, 0.649, -0.622)):
            if len(P) < 2: continue
            x, y = P[:, 0] * c - P[:, 1] * n + fx * P[:, 2], P[:, 0] * n + P[:, 1] * c + fy * P[:, 2]; xs += [abs(x).max()]; ys += [y.min(), y.max()]
    size = max(2 * max(xs), max(ys) - min(ys)) + 2 * margin + (0.18 if len(B) > 1 else 0); return float(math.ceil(size * snap) / snap), round(float(max(ys) + min(ys)) / 2, 2)
def sheet(r, cell, lift=0.0, headings=range(HEADINGS), cols=8, ss=2, shadow=False, hide=(), warn='', ppu=PPU):
    """Every heading instanced on one grid and rendered at once. Shadows use a wider grid so long ones never reach a neighbour's cell."""
    settle(r); hs = list(headings); rows = math.ceil(len(hs) / cols); pad = 1.7 if shadow else 1.0; pitch = math.ceil(cell * pad * 32 - 1e-6) / 32 if shadow and ppu == PPU else cell * pad; W, H = cols * pitch, rows * pitch; sc = bpy.context.scene; col = bpy.data.collections.new('sheet'); members = [r] + list(r.children_recursive); was = {o: o.hide_render for o in hide}; _hide(hide, True)
    parked = [(o, list(o.users_collection)) for o in members]; inst = []
    for o, cs in parked:
        for c in cs: c.objects.unlink(o)
        col.objects.link(o)
    for i, h in enumerate(hs): y, x = divmod(i, cols); e = bpy.data.objects.new('inst', None); e.instance_type = 'COLLECTION'; e.instance_collection = col; e.location = ((x + 0.5) * pitch - W / 2, H / 2 - (y + 0.5) * pitch, 0); e.rotation_euler = (0, 0, h * 2 * math.pi / HEADINGS); sc.collection.objects.link(e); inst.append(e)
    res = ppu // 2 if shadow else ppu; n = round(cell * res); k.frame(W, H, lift=lift, ppu=res * ss)
    a = k.shadow_pass([o for o in members if o.type in {'MESH', 'CURVE'}]) if shadow else k._render()
    a = k.downscale(a, ss) if ss > 1 else a; out = np.zeros((rows * n, cols * n, 4), np.float32)
    for i in range(len(hs)):
        y, x = divmod(i, cols); cy, cx = round((y + 0.5) * pitch * res) - n // 2, round((x + 0.5) * pitch * res) - n // 2; c = a[cy:cy + n, cx:cx + n]; e = max(c[0, :, 3].max(), c[-1, :, 3].max(), c[:, 0, 3].max(), c[:, -1, 3].max()); out[y * n:y * n + n, x * n:x * n + n] = c
        if shadow: f = np.minimum(1, (np.minimum(np.arange(n), np.arange(n)[::-1]) + 0.0) / 5); out[y * n:y * n + n, x * n:x * n + n, 3] *= f[None] * f[:, None]
        if e > (0.35 if shadow else 0.08): print(f'WARNING {warn} {"shadow" if shadow else "colour"} heading {hs[i]} touches its cell border ({e:.2f})')
    for e in inst: bpy.data.objects.remove(e)
    for o, cs in parked:
        col.objects.unlink(o)
        for c in cs: c.objects.link(o)
    bpy.data.collections.remove(col)
    for o, v in was.items(): o.hide_render = v
    return out if shadow else grit.grade(k.bleed(out))
def single(r, w, h, lift=0.0, ss=2, baked_shadow=0.0, ppu=PPU):
    """One image of everything under r, optionally with its ground shadow flattened in underneath."""
    unstash(r); settle(r); k.frame(w, h, lift=lift, ppu=ppu * ss); a = grit.grade(k.downscale(k._render(), ss), 0.8, 1.05) if BURN or baked_shadow else grit.grade(k.downscale(k._render(), ss))
    if baked_shadow:
        k.frame(w, h, lift=lift, ppu=ppu * ss); s = k.downscale(k.shadow_pass(k.meshes(r)), ss)[..., 3] * baked_shadow; al = a[..., 3] + s * (1 - a[..., 3]); a = np.dstack([a[..., :3] * (a[..., 3] / np.maximum(al, 1e-5))[..., None], al])
    return k.bleed(a)
def write_json(uid, meta): json.dump(meta, open(os.path.join(UNITS, f'{uid}.json'), 'w'), indent=1); print('JSON', uid)

def look(hullp, out, cell=5, lift=0.3, headings=(0, 6, 13, 21, 28), ppu=128, turret=None, mount=(0, 0, 1), relative=0.0, cols=None, height=None):
    """Zoomed contact sheet on a silt ground with real shadows, turret fitted."""
    r = hullp.root; unstash(r); settle(r); (unstash(turret.root), settle(turret.root)) if turret else None; bpy.ops.mesh.primitive_plane_add(size=400); pl = bpy.context.object; pl.data.materials.append(k.mat('siltground', '#A08F76', 0.95)); tr = turret.root if turret else None; s = []; h = height or cell
    for i in headings:
        a = i * 2 * math.pi / HEADINGS; r.rotation_euler = (0, 0, a)
        if tr: tr.location = Matrix.Rotation(a, 3, 'Z') @ Vector(mount); tr.rotation_euler = (0, 0, a + math.radians(relative))
        k.frame(cell, h, lift=lift, ppu=ppu); s.append(grit.grade(k._render())[..., :3])
    r.rotation_euler = (0, 0, 0)
    if tr: tr.location = (0, 0, 0); tr.rotation_euler = (0, 0, 0)
    bpy.data.objects.remove(pl); cols = cols or len(s); rows = [np.concatenate(s[i:i + cols], 1) for i in range(0, len(s), cols)]
    if rows[-1].shape != rows[0].shape: rows[-1] = np.pad(rows[-1], ((0, 0), (0, rows[0].shape[1] - rows[-1].shape[1]), (0, 0)))
    b = np.concatenate(rows, 0); k.save_png(np.dstack([b, np.ones(b.shape[:2], np.float32)]), out)

# ---------------------------------------------------------------- rotors
def rotor_strip(build, cell, period, frames=8, blur=6, ss=2, plain=False):
    """Spinning blades seen flat: one blade period over `frames` cells, each averaged over its own arc so it reads as motion. plain: build takes a root empty (gritkit models), not a Part."""
    p = Part('rotor', 0); build(p.root if plain else p); settle(p.root); sc = bpy.context.scene; col = bpy.data.collections.new('r'); kids = [p.root] + list(p.root.children_recursive)
    for o in kids:
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o)
    inst = []
    for i in range(frames): e = bpy.data.objects.new('i', None); e.instance_type = 'COLLECTION'; e.instance_collection = col; e.location = ((i + 0.5 - frames / 2) * cell, 0, 0); sc.collection.objects.link(e); inst.append(e)
    k.frame(cell * frames, cell, ppu=PPU * ss); acc = None; step = math.radians(period) / frames
    for j in range(blur):
        for i, e in enumerate(inst): e.rotation_euler = (0, 0, (i + (j / blur - 0.5) * 0.85) * step)
        a = k._render(); q = np.dstack([a[..., :3] * a[..., 3:4], a[..., 3:4]]); acc = q if acc is None else acc + q
    acc /= blur; out = np.dstack([acc[..., :3] / np.maximum(acc[..., 3:4], 1e-5), acc[..., 3:4]]); return grit.grade(k.bleed(k.downscale(out, ss)))
def disc_mat():
    """Half-transparent, so a spinning disc throws a thin shadow."""
    m = bpy.data.materials.new('disc'); m.use_nodes = True; nt = m.node_tree; mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.45; tr = nt.nodes.new('ShaderNodeBsdfTransparent'); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(nt.nodes['Principled BSDF'].outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], nt.nodes['Material Output'].inputs[0]); return m
def disc_caster(p, mounts, r):
    """Half-transparent discs that only exist for the shadow pass."""
    m = disc_mat(); return [cyl(p, r, 0.01, q, m, bevel=0) for q in mounts]

# ---------------------------------------------------------------- damage
def _span(o):
    v = [c.co for c in o.data.vertices]
    if not v: return Vector(), Vector(), 0
    lo, hi = Vector([min(c[i] for c in v) for i in range(3)]), Vector([max(c[i] for c in v) for i in range(3)]); return lo, hi, max(hi - lo)
def move(objs, mtx):
    for o in objs: o.data.transform(mtx)
def about(c, rx=0, ry=0, rz=0, to=(0, 0, 0)):
    """Rotate about a point, then shift."""
    c = Vector(c); return Matrix.Translation(c + Vector(to)) @ Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Rotation(math.radians(ry), 4, 'Y') @ Matrix.Rotation(math.radians(rx), 4, 'X') @ Matrix.Translation(-c)
def within(p, c, r):
    """Parts whose middle lies within r of a point: a wheel, a pod."""
    out = []
    for o in p.root.children: lo, hi, _ = _span(o); out += [o] if ((lo + hi) / 2 - Vector(c)).length < r else []
    return out
def crumple(p, amp, freq=1.5, seed=0):
    for o in p.root.children:
        if _span(o)[2] > 0.7:
            bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > 0.45], cuts=2, use_grid_fill=False); bm.to_mesh(o.data); bm.free()
        for v in o.data.vertices: v.co += _mn.noise_vector(v.co * freq + Vector((seed * 3.7, seed * 1.3, 0))) * amp
def blast(p, centre, r, seed=0, stuff=True, hot=False):
    """Bite a jagged hole through every plate near a point and leave torn structure inside."""
    rnd = random.Random(seed); bpy.ops.mesh.primitive_ico_sphere_add(radius=r, subdivisions=3); c = bpy.context.object; c.data.materials.append(p.m('gasket'))
    for v in c.data.vertices: v.co = Vector(centre) + v.co * (1 + 0.75 * _mn.noise(v.co / r * 1.9 + Vector((seed, 0, 0))) + rnd.uniform(-0.05, 0.05))
    bpy.context.view_layer.update()
    for o in list(p.root.children):
        lo, hi, sp = _span(o)
        if sp < 0.12 or any(lo[i] > centre[i] + r * 1.4 or hi[i] < centre[i] - r * 1.4 for i in range(3)): continue
        md = o.modifiers.new('x', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = c; md.solver = 'EXACT'; bake(o).parent = p.root
        if not o.data.polygons: bpy.data.objects.remove(o)
    bpy.data.objects.remove(c)
    if stuff:
        for i in range(7):
            a, e = rnd.uniform(0, 6.28), rnd.uniform(0.3, 0.9); s = Vector(centre) + Vector((math.cos(a), math.sin(a), -0.5)) * r * 0.7; t = s + Vector((math.cos(a + 2.5) * r * e, math.sin(a + 2.5) * r * e, r * rnd.uniform(0.5, 1.3))); tube(p, [s, s.lerp(t, 0.6) + Vector((0, 0, rnd.uniform(0, 0.08))), t], rnd.choice((0.018, 0.028, 0.04)) * max(1, r * 2), rnd.choice(('gun', 'steel', 'rubber')))
        box(p, (r * 0.9, r * 0.5, r * 0.4), (centre[0], centre[1], centre[2] - r * 0.75), 'under', (12, 20, 35), 0.02)
        if hot: sph(p, r * 0.42, (centre[0], centre[1], centre[2] - r * 0.55), 'ember', (1.2, 0.9, 0.5))
def strip_parts(p, seed, lose=0.35, loose=0.25, small=0.35, plate_loss=0.12, shift=0.06):
    """Small fittings blown off, plates sprung from the core."""
    rnd = random.Random(seed)
    for o in list(p.root.children):
        lo, hi, sp = _span(o); c = (lo + hi) / 2
        if sp < small:
            if rnd.random() < lose: bpy.data.objects.remove(o)
        elif o.data.materials and o.data.materials[0].name.split('_')[0] in ('ceramic', 'cobalt', 'shade') and sp < 1.6:
            q = rnd.random()
            if q < plate_loss: bpy.data.objects.remove(o)
            elif q < plate_loss + loose: o.data.transform(about(c, rnd.uniform(-9, 9), rnd.uniform(-9, 9), rnd.uniform(-7, 7), (rnd.uniform(-shift, shift), rnd.uniform(-shift, shift), rnd.uniform(0, shift * 0.8))))
def debris(p, radius, n, seed, size=0.12, hole=0.5):
    """Broken ceramic and bracketry thrown on the ground."""
    rnd = random.Random(seed)
    for i in range(n):
        a = rnd.uniform(0, 6.28); d = radius * (hole + (1 - hole) * rnd.random() ** 0.8); s = size * rnd.uniform(0.4, 1.3); m = rnd.choice(('ceramic', 'ceramic', 'cobalt', 'shade', 'gun', 'under')); pts = [(s * rnd.uniform(0.5, 1) * math.cos(j * 1.2566 + rnd.uniform(-0.3, 0.3)), s * rnd.uniform(0.5, 1) * math.sin(j * 1.2566 + rnd.uniform(-0.3, 0.3))) for j in range(5)]
        prism(p, pts, s * 0.28, (d * math.cos(a), d * math.sin(a), s * 0.16), m, (rnd.uniform(-22, 22), rnd.uniform(-22, 22), rnd.uniform(0, 360)), 0.008, n=1)
def scorch(a, cell, lift, r, seed=1, strength=0.78, squash=1.0):
    """Lay a burnt ring on the ground under a wreck image, numerically: no mesh needed."""
    n = a.shape[0]; w = a.shape[1]; ys, xs = np.mgrid[0:n, 0:w]; x = (xs + 0.5) / n * cell - cell / 2 * w / n; y = cell / 2 - (ys + 0.5) / n * cell + lift; g = np.zeros((n, w), np.float32); rs = np.random.RandomState(seed); th = np.arctan2(y, x)
    for f in (2, 3, 5, 8, 13, 21): g += np.sin(th * f + rs.uniform(0, 6.28)) / f ** 0.75
    d = np.hypot(x, y * squash) / (r * (1 + 0.13 * g)); grain = rs.rand(n, w) * 0.25 + 0.75; al = np.clip((1.08 - d) / 0.50, 0, 1) ** 1.15 * strength * grain; col = np.array([0.085, 0.075, 0.07], np.float32); A = a[..., 3]; out = A + al * (1 - A); rgb = (a[..., :3] * A[..., None] + col * (al * (1 - A))[..., None]) / np.maximum(out, 1e-5)[..., None]; return np.dstack([rgb, out])
