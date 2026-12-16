"""Heavy-plant parts for the two bosses: riveted girders, catwalks, corrugated sheds, sheaves and stays, worn stripes, soot, torn holes and fire.

Same scale rule as gritkit: one unit is two metres. A handrail stands 0.5 high, a door 1.0, a person 0.88.
Everything that repeats is merged into one mesh per material, so a machine with ten thousand members stays quick to instance.
"""
from gritkit import *
import gritkit as gk, rigs_kit as rk, grit, ebbkit as k, bmesh, random

grit.LOW.update(        # paints only the bosses wear
    bcobalt=dict(target='#3A4A70', fail=0.50, rust=0.5, soot=0.5, fade=0.22, bleach='#5F6C8E'),
    girder=dict(target='#66645D', fail=0.70, rust=0.80, soot=0.62, metal=0.2, rough=0.62), girder2=dict(target='#45464A', fail=0.6, rust=0.85, soot=0.62, metal=0.25, rough=0.6), ochre=dict(target='#75623F', fail=0.80, rust=0.9, soot=0.7),
    old=dict(target='#86877F', fail=0.62, rust=0.75, soot=0.75, fade=0.25, bleach='#A5A294'), old2=dict(target='#676B69', fail=0.62, rust=0.75, soot=0.78, fade=0.2), navy=dict(target='#2B3655', fail=0.62, rust=0.6, soot=0.7, fade=0.35, bleach='#5C667E'),
    hazard2=dict(target='#8A6D3B', fail=0.40, rust=0.6, soot=0.6, dent=0, fade=0.2, bleach='#A89570'), gtarp=dict(target='#54585A', fail=0.0, rust=0.0, soot=0.6, rough=0.96, dent=0.9), belt=dict(target='#232426', fail=0.0, rust=0.0, soot=0.3, rough=0.9, dent=0.2, fade=0.2), coat=dict(target='#4A5058', fail=0.0, rust=0.0, soot=0.4, rough=0.95), helmet=dict(target='#8E9290', fail=0.2, rust=0.1, soot=0.4))
def parade():
    """Captain Stroud's ship was painted last month and has been in one long fight since: whole coats, with the damage where it was hit."""
    was = {n: dict(v) for n, v in grit.LOW.items()}
    for n, d in dict(enamel=dict(fail=0.30, soot=0.5, rust=0.42), enamel2=dict(fail=0.33, soot=0.6, rust=0.45), old=dict(fail=0.46, rust=0.6), old2=dict(fail=0.48, rust=0.6), bcobalt=dict(fail=0.34, fade=0.12, soot=0.42, rust=0.4), amark=dict(fail=0.42)).items(): grit.LOW[n].update(d)
    return was            # give this back to grit.LOW when she is built: other machines share the paint shop
def calm(amount=0.4):
    """Thin out the dust that settles in patches on every flat, so that big plates keep one readable colour at game size. Call once the paints exist."""
    dust = [srgb('#8A7A63'), srgb('#93836B')]
    for m in bpy.data.materials:
        if not m.name.startswith(('g_enamel', 'g_old', 'g_bcobalt')) or m.get('calm'): continue
        m['calm'] = True
        for l in list(m.node_tree.links):          # factor of every mix whose second colour is dust
            n = l.to_node
            if n.bl_idname not in ('ShaderNodeMix', 'ShaderNodeMixRGB') or l.from_node.bl_idname != 'ShaderNodeMath' or not l.to_socket.name.startswith('Fac'): continue
            if any(any(all(abs(i.default_value[q] - c[q]) < 0.002 for q in range(3)) for c in dust) for i in n.inputs if i.type == 'RGBA' and not i.is_linked):
                for i in l.from_node.inputs:
                    if not i.is_linked and i.type == 'VALUE' and i.enabled: i.default_value *= amount; m['calm_hits'] = m.get('calm_hits', 0) + 1
PLACE = Matrix.Identity(4)

# ---------------------------------------------------------------- plain surfaces
def earth(name='spoil', a='#6E5D46', b='#3F3427', scale=1.0, rough=1.0):
    """Wet silt, clay and broken rock: two tones, strong relief, no paint."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    g = rk._Nodes(name); p = g.new('TexCoord').outputs['Object']; n1, n2, n3 = g.noise(p, 2.2 * scale, 6, 0.65), g.noise(p, 9 * scale, 8, 0.75), g.noise(p, 40 * scale, 4, 0.7)
    c = g.mix(g.ramp(n1, 0.35, 0.65), srgb(b), srgb(a)); c = g.mix(g.ramp(n2, 0.50, 0.66, 0, 0.6), c, srgb('#8E7D62')); c = g.mix(g.ramp(n3, 0.56, 0.70, 0, 0.5), c, srgb('#2B241B')); g.put(g.bsdf.inputs['Base Color'], c); g.bsdf.inputs['Roughness'].default_value = rough; g.bsdf.inputs['Specular IOR Level'].default_value = 0.2
    b_ = g.new('Bump'); b_.inputs['Strength'].default_value = 0.8; b_.inputs['Distance'].default_value = 0.05; g.put(b_.inputs['Height'], g.math('ADD', n2, g.math('MULTIPLY', n3, 0.4))); g.put(g.bsdf.inputs['Normal'], b_.outputs[0]); return g.m
def stain_mat(name, color, strength=0.9, scale=5.0, rough=0.95, stretch=(1, 1, 1), hard=0.35):
    """See-through grime: opaque in the middle, eaten away by noise toward the rim. Laid on a unit square."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    g = rk._Nodes(name); p = g.new('TexCoord').outputs['Object']; r = g.new('VectorMath', p, operation='LENGTH').outputs['Value']; info = g.new('SeparateColor', g.new('ObjectInfo').outputs['Color']).outputs[1]; off = g.new('CombineXYZ', g.math('MULTIPLY', info, 31.0), g.math('MULTIPLY', info, 17.0), 0.0)
    q = g.new('VectorMath', g.new('VectorMath', p, stretch, operation='MULTIPLY').outputs[0], off.outputs[0], operation='ADD').outputs[0]; n = g.math('ADD', g.math('MULTIPLY', g.noise(q, scale, 7, 0.7), 0.75), g.math('MULTIPLY', g.noise(q, scale * 4, 5, 0.7), 0.25))
    a = g.math('SUBTRACT', g.ramp(r, 0.5, 0.0, 0, 1.25), g.math('MULTIPLY', g.ramp(n, 0.35, 0.65), 0.95), True); a = g.math('MULTIPLY', g.ramp(a, 0.0, hard), strength, True)
    g.put(g.bsdf.inputs['Base Color'], srgb(color)); g.put(g.bsdf.inputs['Alpha'], a); g.bsdf.inputs['Roughness'].default_value = rough; g.bsdf.inputs['Specular IOR Level'].default_value = 0.15; return g.m
def stain(loc, size, parent, kind='soot', rot=(0, 0, 0)):
    """kind: soot, oil, mud, salt, rustrun."""
    m = {'soot': lambda: stain_mat('st_soot', '#0E0C0B', 0.93, 5.0), 'burn': lambda: stain_mat('st_burn', '#0B0908', 0.98, 3.2, hard=0.22), 'oil': lambda: stain_mat('st_oil', '#15110D', 0.85, 6.0, 0.35), 'mud': lambda: stain_mat('st_mud', '#5D4E3A', 0.92, 5.0), 'silt': lambda: stain_mat('st_silt', '#85755B', 0.85, 6.0), 'run': lambda: stain_mat('st_run', '#43281A', 0.75, 4.0, stretch=(7, 0.8, 1)), 'bloom': lambda: stain_mat('st_bloom', '#6E3F26', 0.8, 6.0)}[kind]()
    w, h = size; o = mesh([(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], [(0, 1, 2, 3)], m, parent, loc, rot); o.scale = (w, h, 1); o['stain'] = True; return o
def alamp(): return simple('alamp', '#CFE4FF', emit=1.2)
def ember(s=1.0):
    """Cooling fire deep in a hole: black crust, dull red only in the cracks."""
    name = 'ember%d' % int(s * 10)
    if name in bpy.data.materials: return bpy.data.materials[name]
    g = rk._Nodes(name); p = g.new('TexCoord').outputs['Object']; n = g.math('ABSOLUTE', g.math('SUBTRACT', g.noise(p, 5.0, 6, 0.65), 0.5)); hot = g.ramp(n, 0.055, 0.0); big = g.ramp(g.noise(p, 1.7, 3, 0.5), 0.46, 0.60); e = g.math('MULTIPLY', hot, big)
    g.put(g.bsdf.inputs['Base Color'], srgb('#15100D')); g.bsdf.inputs['Roughness'].default_value = 1; g.bsdf.inputs['Specular IOR Level'].default_value = 0; g.put(g.bsdf.inputs['Emission Color'], g.mix(e, srgb('#5A1406'), srgb('#D9641E'))); g.put(g.bsdf.inputs['Emission Strength'], g.math('MULTIPLY', e, s)); return g.m

# ---------------------------------------------------------------- structural steel
def basis(a, b, up=(0, 0, 1)):
    x = (Vector(b) - Vector(a)).normalized(); y = Vector(up).cross(x)
    if y.length < 1e-3: y = Vector((0, 1, 0)).cross(x) if abs(x.y) < 0.9 else Vector((1, 0, 0)).cross(x)
    y.normalize(); z = x.cross(y); return Matrix((x, y, z)).transposed()
class Steel:
    """Collects rolled sections and welds them into one mesh per paint when done."""
    def __init__(s, parent, loose=False, jit=0.0): s.p, s.it, s.loose, s.jit = parent, {}, loose, jit
    def add(s, m, *items): s.it.setdefault(m, []).extend(items)
    def bar(s, a, b, w, h=None, m='girder', up=(0, 0, 1), over=0.0):
        a, b = Vector(a), Vector(b); L = (b - a).length
        if L > 1e-4: s.add(m, ((L + over, w, h or w), tuple((a + b) / 2), basis(a, b, up)))
    def angle(s, a, b, w, t, m='girder', up=(0, 0, 1), sy=1, sz=1):
        """L-section: the two flanges meet on the line a-b and open toward -sy, -sz."""
        a, b = Vector(a), Vector(b); R = basis(a, b, up); L = (b - a).length; c = (a + b) / 2; s.add(m, ((L, w, t), tuple(c + R @ Vector((0, -sy * w / 2, 0))), R), ((L, t, w), tuple(c + R @ Vector((0, 0, -sz * w / 2))), R))
    def ibeam(s, a, b, w, h, t, m='girder', up=(0, 0, 1), ribs=0):
        a, b = Vector(a), Vector(b); R = basis(a, b, up); L = (b - a).length; c = (a + b) / 2; s.add(m, ((L, w, t), tuple(c + R @ Vector((0, 0, h / 2))), R), ((L, w, t), tuple(c - R @ Vector((0, 0, h / 2))), R), ((L, t, h), tuple(c), R))
        for i in range(ribs): q = a.lerp(b, (i + 0.5) / ribs); s.add(m, ((t, w * 0.9, h), tuple(q), R))
    def bent(s, pts, w, h=None, m='girder', up=(0, 0, 1)):
        for a, b in zip(pts, pts[1:]): s.bar(a, b, w, h, m, up, (w + (h or w)) * 0.3)
    def done(s, bevel=0.0):
        out = []
        for m, it in s.it.items(): o = many(it, getattr(M, m) if isinstance(m, str) else m, s.p, bevel=bevel); out.append(tag(o, s.loose))
        s.it = {}; return out

def girder(parent, a, b, w, h, bays, c=0.055, l=0.024, m='girder', lm='girder2', up=(0, 0, 1), w2=None, h2=None, jit=0.010, gusset=0.12, top=True, seed=1, odd=None, skip=()):
    """Four-chord riveted lattice of angle sections with gusset plates, every bay a touch out of true.
    odd: {bay: paint} for replaced panels. skip: (bay, face) pairs whose diagonal is missing; faces L R T B."""
    r = random.Random(seed); a, b = Vector(a), Vector(b); R = basis(a, b, up); w2, h2 = w2 or w, h2 or h; s = Steel(parent); N = []
    for n in range(bays + 1):
        t = n / bays; q = a.lerp(b, t); ww, hh = w + (w2 - w) * t, h + (h2 - h) * t; e = 0 if n in (0, bays) else jit
        N.append({(i, j): q + R @ Vector((0, i * ww / 2 + r.uniform(-e, e), j * hh / 2 + r.uniform(-e, e))) for i in (-1, 1) for j in (-1, 1)})
    for n in range(bays):
        mm = (odd or {}).get(n, m)
        for (i, j) in N[0]: s.angle(N[n][i, j], N[n + 1][i, j], c, 0.014, mm, R.col[2], i, j)
        f = n % 2
        for face, (p, q) in {'L': ((1, -1), (1, 1)), 'R': ((-1, -1), (-1, 1)), 'T': ((-1, 1), (1, 1)), 'B': ((-1, -1), (1, -1))}.items():
            if face == 'T' and not top: continue
            u = R.col[1] if face in 'LR' else R.col[2]
            if (n, face) not in skip: s.bar(N[n][p if f else q], N[n + 1][q if f else p], 0.010, l, lm, u) if face in 'LR' else s.bar(N[n][p if f else q], N[n + 1][q if f else p], l, 0.010, lm, u)
    for n in range(bays + 1):
        for p, q in (((-1, -1), (-1, 1)), ((1, -1), (1, 1)), ((-1, 1), (1, 1)), ((-1, -1), (1, -1))):
            if not top and p[1] == q[1] == 1: continue
            s.bar(N[n][p], N[n][q], l * 1.15, l * 1.15, lm)
        if gusset:
            for i in (-1, 1):
                for j in (-1, 1): s.add(m, ((gusset, 0.012, gusset * 0.72), tuple(N[n][i, j] + R @ Vector((0, i * 0.004, -j * gusset * 0.26))), R))
    s.done(); return N
def box_girder(parent, a, b, w, h, m='girder', up=(0, 0, 1), ribs=6, w2=None, h2=None, flange=0.05, rivets=True):
    """Riveted plate box with stiffeners and proud flanges, optionally tapering."""
    a, b = Vector(a), Vector(b); R = basis(a, b, up); w2, h2 = w2 or w, h2 or h; L = (b - a).length; mm = getattr(M, m) if isinstance(m, str) else m; P = lambda t, y, z: a.lerp(b, t) + R @ Vector((0, y, z)); v = []
    for t, ww, hh in ((0, w, h), (1, w2, h2)): v += [P(t, -ww / 2, -hh / 2), P(t, ww / 2, -hh / 2), P(t, ww / 2, hh / 2), P(t, -ww / 2, hh / 2)]
    o = mesh(v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], mm, parent); rk.bm_fix(o); dent(o, 0.008, 2.4, 5); s = Steel(parent)
    for j in (-1, 1):
        n = 8
        for q in range(n): t0, t1 = q / n, (q + 1) / n; W0, W1 = w + (w2 - w) * t0, w + (w2 - w) * t1; H0, H1 = h + (h2 - h) * t0, h + (h2 - h) * t1; p, e = P(t0, 0, j * (H0 / 2 + 0.008)), P(t1, 0, j * (H1 / 2 + 0.008)); s.bar(p, e, (W0 + W1) / 2 + flange, 0.016, m, R.col[2], 0.002)
    rv = []
    for i in range(ribs):
        t = (i + 0.5) / ribs; ww, hh = w + (w2 - w) * t, h + (h2 - h) * t
        for y in (-1, 1): s.add(m, ((0.016, 0.024, hh * 0.96), tuple(P(t, y * (ww / 2 + 0.010), 0)), R))
    if rivets:
        nr = max(4, int(L / 0.11))
        for i in range(nr): t = (i + 0.5) / nr; ww, hh = w + (w2 - w) * t, h + (h2 - h) * t; rv += [tuple(P(t, y * (ww / 2 + flange * 0.1), hh / 2 + 0.020)) for y in (-1, 1)]
        bolts(rv, mm, parent, r=0.011, h=0.014, n=6)
    s.done(); return o

# ---------------------------------------------------------------- access: rails, catwalks, stairs, ladders
def handrail(parent, pts, h=0.5, m='girder2', gap=0.36, r=0.011, toe=True, seed=0, lost=0.0, loose=True, bend=0.012):
    """Posts, top rail, knee rail and toe board along a walkway edge, knocked about. lost: share of the bays with no rail left."""
    rr = random.Random(seed + len(pts) * 7); s = Steel(parent, loose); P = [Vector(p) for p in pts]; nodes = []
    for a, b in zip(P, P[1:]):
        n = max(1, round((b - a).length / gap))
        for i in range(n): nodes.append((a.lerp(b, i / n), a.lerp(b, (i + 1) / n)))
    up = Vector((0, 0, h)); prev = None
    for a, b in nodes:
        la = prev if prev is not None else Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), 0)) * bend; lb = Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-0.6, 0.3))) * bend * (1 if rr.random() < 0.85 else 4); prev = lb
        s.bar(a, a + up + la, r * 1.7, r * 1.7, m)
        if rr.random() < lost: continue
        s.bar(a + up + la, b + up + lb, r * 1.8, r * 1.8, m); s.bar(a + up * 0.52 + la * 0.5, b + up * 0.52 + lb * 0.5, r * 1.2, r * 1.2, m)
        if toe: s.bar(a + Vector((0, 0, 0.028)), b + Vector((0, 0, 0.028)), 0.006, 0.05, m)
    a, b = nodes[-1]; s.bar(b, b + up + prev, r * 1.7, r * 1.7, m); s.done()
def walk(parent, a, b, w, sides=(-1, 1), m='steel', up=(0, 0, 1), seed=3, h=0.5, rail='girder2', lost=0.0, brackets=True, plain=False):
    """Grating catwalk from a to b: bearer angles, cross bars you can see through, kick rails."""
    a, b = Vector(a), Vector(b); R = basis(a, b, up); L = (b - a).length; s = Steel(parent); rr = random.Random(seed)
    for y in (-1, 1): s.bar(a + R @ Vector((0, y * w / 2, -0.02)), b + R @ Vector((0, y * w / 2, -0.02)), 0.018, 0.05, 'girder2')
    n = max(2, round(L / 0.42))
    for i in range(n):                                  # grating panels, a few replaced by solid tread plate
        t0, t1 = i / n, (i + 1) / n; p, q = a.lerp(b, t0), a.lerp(b, t1)
        if plain or rr.random() < 0.3: s.bar(p + (q - p) * 0.03, q - (q - p) * 0.03, w * 0.94, 0.012, rr.choice(('steel', 'old2', m)))
        else:
            c = max(2, round((q - p).length / 0.062))
            for j in range(c): e = p.lerp(q, (j + 0.5) / c); s.add(m, ((0.030, w * 0.95, 0.010), tuple(e), R))
            for y in (-0.3, 0, 0.3): s.bar(p + R @ Vector((0, y * w, 0.002)), q + R @ Vector((0, y * w, 0.002)), 0.010, 0.012, m)
    if brackets:
        for i in range(n + 1): e = a.lerp(b, i / n); s.add('girder2', ((0.022, w, 0.03), tuple(e - Vector((0, 0, 0.05))), R))
    s.done()
    for y in sides: e = R @ Vector((0, y * w / 2, 0)); handrail(parent, [a + e, b + e], h, rail, seed=seed + y, lost=lost)
def stairs(parent, a, b, w, side, m='girder2', rail=(-1, 1), h=0.45):
    """Flight from a (foot) to b (head). side: horizontal unit vector across the flight."""
    a, b, e = Vector(a), Vector(b), Vector(side).normalized(); n = max(3, round((b.z - a.z) / 0.105)); s = Steel(parent); d = (b - a); f = Vector((d.x, d.y, 0)).normalized(); R = Matrix((f, e, Vector((0, 0, 1)))).transposed()
    for y in (-1, 1): s.bar(a + e * y * w / 2, b + e * y * w / 2, 0.016, 0.07, m)
    for i in range(n): s.add('steel', ((0.085, w, 0.010), tuple(a.lerp(b, (i + 0.5) / n)), R))
    for y in rail:
        o = e * y * w / 2; up = Vector((0, 0, h)); s.bar(a + o + up, b + o + up, 0.018, 0.018, m); s.bar(a + o + up * 0.5, b + o + up * 0.5, 0.012, 0.012, m); q = max(2, round(d.length / 0.4))
        for i in range(q + 1): p = a.lerp(b, i / q) + o; s.bar(p, p + up, 0.016, 0.016, m)
    s.done()
def rungs(parent, a, b, w, side, m='steel', cage=None):
    """Vertical ladder, optionally with safety hoops bulging toward `cage`."""
    a, b, e = Vector(a), Vector(b), Vector(side).normalized(); s = Steel(parent); L = (b - a).length; n = max(2, round(L / 0.14))
    for y in (-1, 1): s.bar(a + e * y * w / 2, b + e * y * w / 2, 0.015, 0.022, m)
    for i in range(n): p = a.lerp(b, (i + 0.5) / n); s.bar(p - e * w / 2, p + e * w / 2, 0.012, 0.012, m)
    if cage:
        c = Vector(cage); H = []
        for i in range(max(2, round(L / 0.3))):
            p = a.lerp(b, (i + 1.5) / (round(L / 0.3) + 1)); q = [p + e * math.cos(D(t)) * w * 0.75 + c * math.sin(D(t)) * 0.3 for t in range(0, 181, 30)]; s.bent(q, 0.012, 0.012, m); H.append(q)
        for j in (1, 3, 5): s.bent([q[j] for q in H], 0.010, 0.010, m)
    s.done()

# ---------------------------------------------------------------- sheet, sheds, plates
def corrugated(L, H, loc, m, parent, rot=(0, 0, 0), pitch=0.085, amp=0.013, seed=0, warp=0.012, tint=None):
    """Ribbed sheet standing in local XZ with ribs vertical, facing -Y. Bowed and kinked."""
    n = max(2, round(L / pitch)) * 4; k_ = 4; v, f = [], []; prof = (0, 1, 1, 0)
    for j in range(k_ + 1):
        for i in range(n + 1): x = -L / 2 + L * i / n; z = -H / 2 + H * j / k_; y = -amp * prof[i % 4] + warp * mnoise.noise(Vector((x * 1.9 + seed * 5.1, z * 2.3, seed))) * 1.6; v.append((x, y, z))
    for j in range(k_):
        for i in range(n): q = j * (n + 1) + i; f.append((q, q + 1, q + n + 2, q + n + 1))
    o = mesh(v, f, m, parent, loc, rot); sd = o.modifiers.new('s', 'SOLIDIFY'); sd.thickness = 0.008; [setattr(p, 'use_smooth', False) for p in o.data.polygons]; return tag(o, tint=tint)
def wall(parent, a, b, z0, z1, mats, seed=0, sheet=0.62, rib=True, gap=0.0):
    """Cladding between two plan points, outside on the right of a->b, hung as separate sheets. gap: chance of a missing one."""
    r = random.Random(seed); a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0)); L = (b - a).length; n = max(1, round(L / sheet)); ang = math.degrees(math.atan2(b.y - a.y, b.x - a.x)); R = basis(a, b); out = R @ Vector((0, -1, 0))
    for i in range(n):
        if r.random() < gap: continue
        c = a.lerp(b, (i + 0.5) / n) + out * r.uniform(0.0, 0.012); m = mats[i % len(mats)] if not isinstance(mats, str) else mats; l = L / n + 0.02; h = z1 - z0 + r.uniform(-0.02, 0.02); q = r.uniform(0.36, 0.64)
        if rib: corrugated(l, h, (c.x, c.y, (z0 + z1) / 2), getattr(M, m), parent, (r.uniform(-1, 1), r.uniform(-0.7, 0.7), ang), seed=seed + i, tint=q)
        else: plate((l, h, 0.022), (c.x, c.y, (z0 + z1) / 2), getattr(M, m), parent, (90, 0, ang), 0.010, q, rivets=0.12)
def quad_plate(parent, a, b, c, d, m, t=0.026, inset=0.008, rivets=0.12, amp=0.012, off=0.0, seed=0, tint=None, beads=False):
    """Dented armour plate filling any four-sided opening, corners counter-clockwise from outside."""
    P = [Vector(q) for q in (a, b, c, d)]; nrm = (P[1] - P[0]).cross(P[3] - P[0]); nrm = nrm.normalized() if nrm.length > 1e-6 else (P[2] - P[1]).cross(P[0] - P[1]).normalized(); ce = sum(P, Vector()) / 4; P = [q + (ce - q).normalized() * inset * 1.4 for q in P]; W, H = max((P[1] - P[0]).length, (P[2] - P[3]).length), max((P[3] - P[0]).length, (P[2] - P[1]).length); nx, ny = max(2, min(16, round(W / 0.12))), max(2, min(16, round(H / 0.12))); v, f = [], []; mm = getattr(M, m) if isinstance(m, str) else m; s_ = Vector((seed * 3.1, seed * 1.7, seed)); Q = lambda u, w: (P[0].lerp(P[1], u)).lerp(P[3].lerp(P[2], u), w)
    for j in range(ny + 1):
        for i in range(nx + 1): q = Q(i / nx, j / ny); v.append(q + nrm * (off + t + amp * (mnoise.noise(q * 2.3 + s_) + 0.5 * mnoise.noise(q * 5 + s_))))
    for j in range(ny):
        for i in range(nx): q = j * (nx + 1) + i; f.append((q, q + 1, q + nx + 2, q + nx + 1))
    o = mesh(v, f, mm, parent); sd = o.modifiers.new('s', 'SOLIDIFY'); sd.thickness = t; tag(o, tint=RNG.uniform(0.38, 0.60) if tint is None else tint)
    if rivets:
        e = 0.030; it = []; R = basis(P[0], P[1], nrm)
        for (u0, w0), (u1, w1), L in (((0, 0), (1, 0), (P[1] - P[0]).length), ((0, 1), (1, 1), (P[2] - P[3]).length), ((0, 0), (0, 1), (P[3] - P[0]).length), ((1, 0), (1, 1), (P[2] - P[1]).length)):
            n = max(2, round(L / rivets))
            for i in range(n): q_ = (i + 0.5) / n; u, w = u0 + (u1 - u0) * q_, w0 + (w1 - w0) * q_; q = Q(min(1 - e / max(W, 0.1), max(e / max(W, 0.1), u)), min(1 - e / max(H, 0.1), max(e / max(H, 0.1), w))); it.append(((0.019, 0.019, 0.012), tuple(q + nrm * (off + t * 1.1 + 0.004 + amp * (mnoise.noise(q * 2.3 + s_) + 0.5 * mnoise.noise(q * 5 + s_)))), R))
        many(it, mm, parent)
    if beads: [weld(tuple(P[i] + nrm * (off + t)), tuple(P[(i + 1) % 4] + nrm * (off + t)), parent, 0.009, M.girder2) for i in range(4)]
    return o
def scar(parent, loc, nrm, r=0.07, seed=0):
    """Shell strike that did not get through: ragged hole punched in the outer skin, lips curled unevenly, paint flaked to metal round it, soot."""
    R = basis((0, 0, 0), (1, 0, 0), nrm) if abs(Vector(nrm).normalized().x) < 0.9 else basis((0, 0, 0), (0, 1, 0), nrm); q = random.Random(seed); n = 17; g = root('scar'); g.parent = parent; g.location = loc; g.rotation_euler = R.to_euler(); turn, squash = q.uniform(0, 3.1), q.uniform(0.55, 0.85)
    def ring(k_, lo, hi, z0, z1):
        o = []
        for i in range(n): a = 6.283 * i / n; e = r * k_ * (q.uniform(lo, hi) + 0.25 * mnoise.noise(Vector((math.cos(a) * 1.6, math.sin(a) * 1.6, seed)))); x, y = e * math.cos(a), e * squash * math.sin(a); o.append((x * math.cos(turn) - y * math.sin(turn), x * math.sin(turn) + y * math.cos(turn), q.uniform(z0, z1)))
        return o
    hole = ring(1.0, 0.62, 1.05, 0.004, 0.004); mesh([(0, 0, 0.004)] + hole, [(0, i + 1, (i + 1) % n + 1) for i in range(n)], M.gap, g); lip = [(x * k_, y * k_, z) for (x, y, _), k_, z in zip(hole, [q.uniform(1.10, 1.55) for _ in hole], [q.uniform(0.004, 0.045) for _ in hole])]; mesh(hole + lip, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n) if q.random() > 0.22], M.girder2, g)
    worn(lambda a, b: math.hypot(a, b) < r * 2.6, r * 5.2, r * 5.2, 'steel', g, (0, 0, 0.003), cell=0.012, keep=-0.02, seed=seed, scale=13, edge=0); stain((r * 0.6, 0, 0.0035), (r * 8, r * 5.5), g, 'soot', (0, 0, math.degrees(turn))); return g
def boat(parent, loc, L=1.35, W=0.40, H=0.22, yaw=0, cover=True, m='old'):
    """Clinker ship's boat under a tarpaulin, thwarts showing where the cover has torn."""
    g = root('boat'); g.parent = parent; g.location = loc; g.rotation_euler = (0, 0, D(yaw)); n, e = 14, 9; v, f = [], []
    sec = lambda t: (W / 2 * math.sin(math.pi * min(0.97, max(0.03, 0.10 + t * 0.87))) ** 0.55, H * (1 + 0.5 * (2 * t - 1) ** 4))
    for i in range(n + 1):
        t = i / n; w, h = sec(t)
        for j in range(e): a = math.pi * j / (e - 1); v.append(((t - 0.5) * L, -w * math.cos(a), h - (h + 0.0) * math.sin(a) ** 0.7))
    for i in range(n):
        for j in range(e - 1): q = i * e + j; f.append((q, q + 1, q + e + 1, q + e))
    o = mesh(v, f, getattr(M, m), g); sd = o.modifiers.new('s', 'SOLIDIFY'); sd.thickness = 0.02; s = Steel(g)
    for sd_ in (-1, 1): s.bent([((i / n - 0.5) * L, sd_ * sec(i / n)[0] * 1.02, sec(i / n)[1]) for i in range(n + 1)], 0.03, 0.025, 'wood')
    for t in (0.25, 0.42, 0.6, 0.76): w = sec(t)[0]; s.bar(((t - 0.5) * L, -w, H * 0.8), ((t - 0.5) * L, w, H * 0.8), 0.08, 0.018, 'wood')
    s.done()
    if cover:
        v, f = [], []; k_ = 8
        for i in range(n + 1):
            t = i / n * 0.72; w, h = sec(t)
            for j in range(k_ + 1): u = j / k_ * 2 - 1; v.append(((t - 0.5) * L, u * w * 1.08, h + 0.10 * (1 - abs(u)) ** 0.8 + 0.022 * mnoise.noise(Vector((t * 9, u * 2.2, L)))))
        for i in range(n):
            for j in range(k_): q = i * (k_ + 1) + j; f.append((q, q + k_ + 1, q + k_ + 2, q + 1))
        o = mesh(v, f, M.gtarp, g); sd = o.modifiers.new('s', 'SOLIDIFY'); sd.thickness = 0.008; tag(o, True)
        for t in (0.12, 0.3, 0.48, 0.64): w, h = sec(t); rod([((t - 0.5) * L, u * w * 1.10, h + 0.105 * (1 - abs(u)) ** 0.8 + 0.006) for u in (-1, -0.5, 0, 0.5, 1)], 0.007, M.rope, g)
    return g
def davit(parent, loc, side, h=0.62, reach=0.34, m='girder'):
    """Curved boat davit leaning outboard, with block and fall."""
    x, y, z = loc; P = [(x, y, z), (x, y + side * 0.01, z + h * 0.55), (x, y + side * reach * 0.35, z + h * 0.92), (x, y + side * reach, z + h)]; hose(P, 0.022, getattr(M, m), parent, 5); cyl(0.04, 0.08, (x, y, z + 0.03), M.gunmetal, parent, n=12, bevel=0.004); box((0.03, 0.05, 0.07), (x, y + side * reach, z + h - 0.06), M.oxide, parent, bevel=0.006); return (x, y + side * reach, z + h - 0.09)
def flag(parent, a, L, H, m='bcobalt', seed=0, band='enamel', swallow=0.25, droop=0.28):
    """Sun-rotted bunting streaming aft (-X) from its hoist at a: rippled, hem torn, a pale band across it."""
    N, K_ = 22, 8; v, f, g_ = [], [], []; r = random.Random(seed); fray = [r.uniform(0.80, 1.0) for _ in range(K_ + 1)]; a = Vector(a)
    for i in range(N + 1):
        t = i / N
        for j in range(K_ + 1): u = j / K_ * 2 - 1; l = L * (fray[j] if t > 0.6 else 1 - (1 - fray[j]) * t / 0.6) * (1 - swallow * (1 - abs(u)) * t); v.append(a + Vector((-t * l, 0.10 * math.sin(t * 8 + u * 0.8) * t * H * 2.2 + 0.05 * math.sin(t * 17) * t, u * H / 2 * (1 - 0.30 * t) - droop * t * t * L - 0.03 * math.sin(t * 8 + 1) * t)))
    for i in range(N):
        for j in range(K_):
            q = i * (K_ + 1) + j; t = (i + 0.5) / N; face = (q, q + K_ + 1, q + K_ + 2, q + 1)
            if mnoise.noise(Vector((i * 0.35, j * 0.5, seed))) > 0.42 and t > 0.45: continue
            (g_ if 0.18 < t < 0.30 else f).append(face)
    for F, mm in ((f, m), (g_, band)):
        if F: o = mesh(v, F, getattr(T, mm) if hasattr(T, mm) else getattr(M, mm), parent); sd = o.modifiers.new('s', 'SOLIDIFY'); sd.thickness = 0.008; tag(o, True)
def tub(parent, loc, yaw=0, r=0.25, s=None):
    """Open gun tub: splinter ring, twin barrels behind a bent shield, ammunition lockers."""
    s = s or M; g = root('tub'); g.parent = parent; g.location = loc; g.rotation_euler = (0, 0, D(yaw)); lathe([(r, 0), (r, 0.20), (r - 0.022, 0.20), (r - 0.022, 0.012), (0.001, 0.012)], s.enamel2, g, n=22, a0=0, a1=360); bolts([((r + 0.004) * math.cos(D(a)), (r + 0.004) * math.sin(D(a)), 0.205) for a in range(0, 360, 24)], s.steel, g, r=0.010, h=0.012, n=6); cyl(0.05, 0.20, (0, 0, 0.10), s.gunmetal, g, n=14, bevel=0.006); box((0.22, 0.12, 0.10), (-0.02, 0, 0.25), s.gunmetal, g, bevel=0.010)
    for y in (-0.045, 0.045): cyl(0.016, 0.46, (0.30, y, 0.27), s.gunmetal, g, 'X', n=10, bevel=0.003); cyl(0.026, 0.14, (0.16, y, 0.27), s.steel, g, 'X', n=10, bevel=0.003)
    for y in (-1, 1): plate((0.18, 0.15, 0.014), (0.10, y * 0.095, 0.29), s.enamel, g, (0, 72, y * 22), 0.005, rivets=0.07); box((0.10, 0.06, 0.09), (-0.04, y * 0.10, 0.25), s.oxide if y > 0 else s.gtarp, g, bevel=0.006)
    return g
def door(parent, loc, yaw, m='navy', h=1.0, w=0.42):
    """Steel door facing local -Y, with frame, handle and a step."""
    g = root('door'); g.parent = parent; g.location = loc; g.rotation_euler = (0, 0, D(yaw)); box((w + 0.07, 0.03, h + 0.05), (0, 0, h / 2 + 0.02), M.girder2, g, bevel=0.004); dent(tag(box((w, 0.03, h), (0, -0.014, h / 2), getattr(M, m), g, bevel=0.006), tint=RNG.uniform(0.4, 0.6)), 0.006, 3); many([((0.02, 0.03, 0.10), (w * 0.34, -0.045, h * 0.5), (0, 0, 0)), ((0.05, 0.02, 0.05), (-w * 0.46, -0.03, h * 0.25), (0, 0, 0)), ((0.05, 0.02, 0.05), (-w * 0.46, -0.03, h * 0.75), (0, 0, 0)), ((w * 1.2, 0.16, 0.015), (0, -0.10, -0.01), (0, 0, 0))], M.steel, g); return g
def slit(parent, loc, yaw, w=0.30, h=0.12, hood=True, lit=False, pitch=0):
    """Armoured window: deep frame, dark glass, steel visor plate propped above."""
    g = root('slit'); g.parent = parent; g.location = loc; g.rotation_euler = (D(pitch), 0, D(yaw)); t = 0.028; many([((w + t * 2, 0.035, t), (0, 0, sg * (h / 2 + t / 2)), (0, 0, 0)) for sg in (-1, 1)] + [((t, 0.035, h), (sg * (w / 2 + t / 2), 0, 0), (0, 0, 0)) for sg in (-1, 1)], M.gunmetal, g, bevel=0.004); box((w, 0.01, h), (0, 0.006, 0), alamp() if lit else M.glass, g, bevel=0)
    if hood: many([((w * 1.15, 0.11, 0.014), (0, -0.055, h / 2 + 0.035), (-24, 0, 0))], M.enamel2, g, bevel=0.003)
    return g
def caged_lamp(parent, loc, aim=(0, 0, 0), r=0.055, s=None):
    """Cold floodlight in a wire guard, facing local +X."""
    s = s or M; g = root('cl'); g.parent = parent; g.location = loc; g.rotation_euler = [D(a) for a in aim]; lathe([(r * 0.5, -r * 1.5), (r * 1.05, -r * 0.6), (r * 1.2, r * 0.3), (r * 1.05, r * 0.3), (r * 0.95, 0)], s.gunmetal, g, axis='X', n=16); cyl(r * 0.92, 0.012, (r * 0.12, 0, 0), alamp(), g, 'X', bevel=0, n=16)
    it = [((r * 0.1, r * 2.3, r * 0.1), (r * 0.55, 0, q * r * 0.6), (0, 0, 0)) for q in (-1, 0, 1)] + [((r * 0.1, r * 0.1, r * 2.3), (r * 0.55, q * r * 0.6, 0), (0, 0, 0)) for q in (-1, 0, 1)]; many(it, s.steel, g); box((r * 0.7, r * 0.5, r * 1.4), (-r * 0.5, 0, -r * 1.5), s.gunmetal, g, bevel=0.004); return g
def meter(parent, loc, yaw=0, size=(0.17, 0.09, 0.24), m='enamel2', pipe=0.4):
    """Meter box: dial glass, hasp, inspection tag and the conduit that feeds it. Faces local -Y."""
    g = root('meter'); g.parent = parent; g.location = loc; g.rotation_euler = (0, 0, D(yaw)); x, y, z = size; tag(box(size, (0, 0, z / 2), getattr(M, m), g, bevel=0.008), tint=RNG.uniform(0.4, 0.6)); cyl(x * 0.26, 0.012, (0, -y / 2 - 0.004, z * 0.68), M.gunmetal, g, 'Y', n=14, bevel=0.002); cyl(x * 0.20, 0.014, (0, -y / 2 - 0.006, z * 0.68), M.glass, g, 'Y', n=14, bevel=0); many([((x * 0.5, 0.006, z * 0.22), (0, -y / 2 - 0.003, z * 0.28), (0, 0, 2))], M.ochre, g)
    if pipe: rod([(x * 0.2, 0, z), (x * 0.2, 0, z + pipe)], 0.012, M.steel, g)
    return g
def conduit(parent, pts, r=0.014, m='steel', clamps=0.3, n=1, gap=0.034, side=(0, 1, 0)):
    """A bank of parallel pipes with saddle clamps."""
    e = Vector(side); P = [Vector(p) for p in pts]
    for i in range(n): o = e * (i - (n - 1) / 2) * gap; tube([tuple(p + o) for p in P], r * RNG.uniform(0.8, 1.15), getattr(M, m if i % 3 else 'gunmetal'), parent)
    it = []
    for a, b in zip(P, P[1:]):
        c = int((b - a).length / clamps); R = basis(a, b)
        it += [((0.022, n * gap + 0.03, r * 2.6), tuple(a.lerp(b, (j + 0.5) / c)), R) for j in range(c)]
    if it: many(it, M.gunmetal, parent)
def main_pipe(parent, pts, r=0.05, m='enamel2', flange=0.6):
    """Water main: swept pipe, flanges with bolts at every joint."""
    hose(pts, r, getattr(M, m), parent, 5); P = [Vector(p) for p in pts]
    for a, b in zip(P, P[1:]):
        c = max(1, round((b - a).length / flange)); R = (b - a).to_track_quat('Z', 'Y').to_euler()
        for j in range(c): q = a.lerp(b, (j + 0.5) / c); o = lathe([(r * 1.5, -0.018), (r * 1.5, -0.002), (r * 1.46, 0), (r * 1.5, 0.002), (r * 1.5, 0.018)], M.gunmetal, parent, tuple(q), n=14); o.rotation_euler = R
def sheave(parent, loc, R, axis='Y', m='girder2', w=0.05):
    """Grooved rope wheel with spokes."""
    lathe([(R * 0.84, -w * 0.5), (R, -w * 0.5), (R * 0.93, -w * 0.12), (R * 0.93, w * 0.12), (R, w * 0.5), (R * 0.84, w * 0.5)], getattr(M, m), parent, loc, axis, n=30, closed=True); cyl(R * 0.2, w * 1.7, loc, M.steel, parent, axis, n=14, bevel=0.004)
    q = _ax(axis); many([((R * 1.8, w * 0.3 if axis != 'Z' else R * 0.12, R * 0.12 if axis != 'Z' else w * 0.3), loc, q @ Matrix.Rotation(D(a), 3, 'Y' if axis != 'Z' else 'Z')) for a in (0, 60, 120)], getattr(M, m), parent)
def _ax(axis): return Matrix.Rotation(D(90), 3, 'Z') if axis == 'X' else Matrix.Identity(3)
def ropes(parent, a, b, n=4, spread=0.05, r=0.013, sag=0.06, m='gunmetal', across=(0, 1, 0), cut=None, loose=False):
    """Parallel standing ropes. cut=(t, drop): snapped at t, the stub hanging `drop` below its anchor."""
    a, b, e = Vector(a), Vector(b), Vector(across)
    for i in range(n):
        o = e * (i - (n - 1) / 2) * spread; g = sag * RNG.uniform(0.8, 1.2); tag(tube([tuple(a.lerp(b, t / 8) + o - Vector((0, 0, g * 4 * (t / 8) * (1 - t / 8)))) for t in range(9)], r, getattr(M, m), parent), loose)
def anchor(parent, loc, d, m='gunmetal', s=1.0):
    """Rope socket and turnbuckle plate at the end of a stay, pointing along d."""
    R = basis((0, 0, 0), d); c = Vector(loc); many([((0.22 * s, 0.26 * s, 0.03 * s), tuple(c), R), ((0.10 * s, 0.30 * s, 0.09 * s), tuple(c + R @ Vector((0.1 * s, 0, 0))), R)], getattr(M, m), parent, bevel=0.006)

# ---------------------------------------------------------------- paint jobs
def worn(inside, W, H, m, parent, loc, rot=(0, 0, 0), cell=0.022, keep=0.22, seed=0, scale=4.0, edge=0.5):
    """Paint laid on a flat plate as small flakes. inside(u, v) in units from the centre. keep: higher leaves more paint."""
    nx, ny = max(2, round(W / cell)), max(2, round(H / cell)); v, f, idx = [], [], {}
    def vert(i, j):
        if (i, j) not in idx: idx[i, j] = len(v); v.append(((i / nx - 0.5) * W, (j / ny - 0.5) * H, 0))
        return idx[i, j]
    for i in range(nx):
        for j in range(ny):
            a, b = ((i + 0.5) / nx - 0.5) * W, ((j + 0.5) / ny - 0.5) * H; e = max(abs(a) / (W / 2), abs(b) / (H / 2)); n = mnoise.noise(Vector((a * scale, b * scale, seed * 3.3))) + 0.55 * mnoise.noise(Vector((a * scale * 3.1, b * scale * 3.1, seed + 9))) + 0.35 * mnoise.noise(Vector((a * scale * 9, b * scale * 9, seed)))
            if inside(a, b) and n + max(0, e - 0.8) * edge < keep: f.append((vert(i, j), vert(i + 1, j), vert(i + 1, j + 1), vert(i, j + 1)))
    return mesh(v, f, getattr(M, m) if isinstance(m, str) else m, parent, loc, rot) if f else None
def chevrons(W, H, parent, loc, rot=(0, 0, 0), pitch=0.26, slope=1.0, vee=True, m='ochre', keep=0.16, seed=0, dark='amark'):
    """Hazard stripes, half scraped away. vee: they meet in the middle."""
    fn = lambda u, v: ((u + (abs(v) if vee else v) * slope) / pitch) % 1 < 0.5
    worn(fn, W, H, m, parent, loc, rot, keep=keep, seed=seed); worn(lambda u, v: not fn(u, v), W, H, dark, parent, loc, rot, keep=keep - 0.05, seed=seed)
def drape_stripes(parent, P, test, nu, nv, lift=0.05, keep=0.2, seed=0, m='hazard2', dark='amark'):
    """Hazard paint on any curved or sloping face. P(u, v) gives the point, test(point) says which of the two colours; both are worn through in the same places as real paint is."""
    pts = [[Vector(P(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]; nrm = (pts[-1][0] - pts[0][0]).cross(pts[0][-1] - pts[0][0]).normalized(); nrm = nrm if nrm.z > 0 else -nrm; v = [tuple(p + nrm * lift) for r in pts for p in r]; F = {m: [], dark: []}
    for i in range(nu):
        for j in range(nv):
            c = (pts[i][j] + pts[i + 1][j + 1]) / 2; n = mnoise.noise(c * 2.6 + Vector((0, 0, seed))) + 0.45 * mnoise.noise(c * 9 + Vector((seed, 0, 0))) + 0.18 * mnoise.noise(c * 30)
            if n < keep: q = i * (nv + 1) + j; F[m if test(c) else dark].append((q, q + nv + 1, q + nv + 2, q + 1))
    for mm, f in F.items():
        if f: mesh(v, f, getattr(M, mm), parent)
def tags(parent, loc, rot=(0, 0, 0), n=3, seed=0):
    """Inspection labels, stuck on crooked over the years."""
    r = random.Random(seed); g = root('tags'); g.parent = parent; g.location = loc; g.rotation_euler = [D(a) for a in rot]
    for i in range(n): many([((0.085, 0.06, 0.004), (i * 0.11 + r.uniform(-0.01, 0.01), r.uniform(-0.03, 0.03), 0.002 + i * 0.0005), (0, 0, r.uniform(-9, 9)))], [M.mark, M.ochre, M.mark, M.enamel][i % 4], g)

# ---------------------------------------------------------------- loads, people, machinery
def heap(parent, a, b, w, h, seed=0, m=None, clods=30, rough=1.0):
    """Ridge of spoil from a to b, ends tapering, with loose clods."""
    a, b = Vector(a), Vector(b); R = basis(a, b); L = (b - a).length; nx, ny = max(6, int(L / 0.07)), 12; v, f = [], []; m = m or earth(); r = random.Random(seed)
    for i in range(nx + 1):
        t = i / nx; e = min(1, t * L / (w * 0.6), (1 - t) * L / (w * 0.6)) ** 0.6
        for j in range(ny + 1): u = j / ny * 2 - 1; n = mnoise.noise(Vector((t * L * 2.6 + seed, u * 1.3, seed))) * 0.35 + mnoise.noise(Vector((t * L * 7, u * 3.5, seed + 4))) * 0.20; z = h * max(0, (1 - abs(u) ** 1.5)) * (0.85 + n * rough) * e; v.append(a.lerp(b, t) + R @ Vector((0, u * w / 2 * (0.9 + 0.25 * n), max(-0.004, z))))
    for i in range(nx):
        for j in range(ny): q = i * (ny + 1) + j; f.append((q, q + ny + 1, q + ny + 2, q + 1))
    o = mesh(v, f, m, parent); tag(o, True)
    for i in range(clods): t = r.random(); u = r.uniform(-0.95, 0.95); s = r.uniform(0.012, 0.045) * (1 if r.random() < 0.88 else 2.0); clod(parent, a.lerp(b, t) + R @ Vector((0, u * w / 2, h * max(0, 1 - abs(u) ** 1.5) * 0.85 + s * 0.2)), s, i + seed, m)
def clod(parent, loc, r, seed=0, m=None):
    """Broken lump of clay or rock: faceted, flattish, half sunk."""
    q_ = random.Random(seed * 13 + int(r * 9999)); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2 if r > 0.05 else 1, radius=r); sc = (q_.uniform(0.7, 1.5), q_.uniform(0.6, 1.1), q_.uniform(0.45, 0.8))
    for q in bm.verts: q.co *= 1 + 0.9 * mnoise.noise(q.co / r * 1.2 + Vector((seed * 2.3, seed, 0))); q.co = Vector((q.co.x * sc[0], q.co.y * sc[1], q.co.z * sc[2]))
    me = bpy.data.meshes.new('c'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('clod', me); bpy.context.scene.collection.objects.link(o); me.materials.append(m or earth()); o.location = (loc[0], loc[1], loc[2] - r * 0.15); o.rotation_euler = (q_.uniform(-0.5, 0.5), q_.uniform(-0.5, 0.5), q_.uniform(0, 6.28)); o.parent = parent; return tag(o, True)
def worker(loc, parent, rot=0, coat='coat', hat='helmet', pose='stand', s=None):
    """Standing crew, 0.88 tall: boots, long coat, hard hat."""
    s = s or M; g = root('worker'); g.parent = parent; g.location = loc; g.rotation_euler = (0, 0, D(rot)); c = getattr(s, coat)
    for y in (-0.05, 0.05): tag(lathe([(0.034, 0), (0.036, 0.16), (0.048, 0.42)], s.ink, g, (0.02 if y > 0 else -0.03, y, 0), n=10), True); tag(box((0.11, 0.055, 0.05), (0.045 if y > 0 else -0.005, y, 0.025), s.leather, g, bevel=0.012), True)
    tag(lathe([(0.105, 0.30), (0.098, 0.42), (0.088, 0.55), (0.098, 0.66), (0.060, 0.73), (0.030, 0.76)], c, g, n=14), True).scale = (0.78, 1.12, 1); tag(ball(0.052, (0.012, 0, 0.805), s.skin, g, scale=(1.05, 0.9, 1.12), n=12), True); tag(ball(0.058, (0, 0, 0.822), getattr(s, hat), g, cut=-5, n=14), True); tag(cyl(0.071, 0.008, (0.008, 0, 0.822), getattr(s, hat), g, n=14, bevel=0.002), True)
    arms = {'stand': [(0.0, 0.112, 0.66), (0.01, 0.135, 0.52), (0.06, 0.115, 0.40)], 'rail': [(0.0, 0.112, 0.66), (0.08, 0.150, 0.55), (0.21, 0.12, 0.52)], 'work': [(0.0, 0.112, 0.66), (0.10, 0.14, 0.56), (0.22, 0.05, 0.60)]}[pose]
    for sd in (-1, 1): q = [(x, sd * y, z) for x, y, z in arms]; tag(hose(q, 0.027, c, g, 5), True); tag(ball(0.026, q[-1], s.leather, g, n=8), True)
    return g
def motor(parent, loc, r, L, axis='X', m='old2'):
    """Finned electric motor with end bells, terminal box and feet."""
    x, y, z = loc; n = 18; cyl(r, L, loc, getattr(M, m), parent, axis, n=24, bevel=r * 0.12); q = _AXM[axis]; it = []
    for i in range(n): a = 2 * math.pi * i / n; R = q @ Matrix.Rotation(a, 3, 'X'); it.append(((L * 0.72, 0.014, r * 0.16), tuple(Vector(loc) + R @ Vector((0, 0, r * 1.04))), R))
    many(it, getattr(M, m), parent); lathe([(r * 0.95, 0), (r * 1.0, r * 0.1), (r * 0.5, r * 0.32), (r * 0.16, r * 0.34), (r * 0.16, r * 0.6)], M.gunmetal, parent, tuple(Vector(loc) + q @ Vector((L / 2, 0, 0))), axis, n=22); box((r * 0.7, r * 0.5, r * 0.35), (x, y, z + r * 1.1), M.gunmetal, parent, bevel=0.006)
    many([((L * 0.8 if axis == 'X' else r * 1.9, r * 1.9 if axis == 'X' else L * 0.8, 0.05), (x, y, z - r * 0.97), (0, 0, 0))], M.girder2, parent)
_AXM = {'X': Matrix.Identity(3), 'Y': Matrix.Rotation(D(90), 3, 'Z'), 'Z': Matrix.Rotation(D(-90), 3, 'Y')}
def drum(parent, loc, r, L, axis='Y', rope=0.016, flange=1.35):
    """Winch drum, rope wound on in lumpy layers, toothed flange."""
    q = _AXM[axis]; n = int(L * 0.86 / (rope * 1.8)); prof = []
    for i in range(n): x = -L * 0.43 + L * 0.86 * (i + 0.5) / n; s = 0.5 * L * 0.86 / n; prof += [(r, x - s), (r + rope, x)]
    lathe(prof + [(r, L * 0.43)], M.gunmetal, parent, loc, axis, n=24)
    for sd in (-1, 1): cyl(r * flange, 0.03, tuple(Vector(loc) + q @ Vector((sd * L / 2, 0, 0))), M.girder, parent, axis, n=30, bevel=0.005); cyl(r * 0.3, 0.16, tuple(Vector(loc) + q @ Vector((sd * (L / 2 + 0.06), 0, 0))), M.steel, parent, axis, n=14, bevel=0.005)
    many([((0.05, 0.05, r * 1.5), tuple(Vector(loc) + q @ Vector((sd * (L / 2 + 0.10), 0, 0)) - Vector((0, 0, r * 0.75))), (0, 0, 0)) for sd in (-1, 1)], M.girder2, parent)
def crawler(parent, loc, length, h, w, wheels=6, link=0.15, yaw=0, tilt=(0, 0)):
    """gritkit track placed anywhere, plus mud packed into it."""
    g = root('crawler'); g.parent = parent; g.location = loc; g.rotation_euler = (D(tilt[0]), D(tilt[1]), D(yaw)); gk.track(g, 0, length, h, w, wheels=wheels, link=link, sag=0.02); return g
def skirt_mud(parent, x0, x1, y, side, z=0.5, seed=0, n=14):
    """Clods of mud thrown up and dried on a skirt."""
    r = random.Random(seed)
    for i in range(n): clod(parent, (r.uniform(x0, x1), y + side * 0.01, r.uniform(0.15, z)), r.uniform(0.02, 0.055), i + seed, earth('mud', '#6B5B45', '#4A3D2D'))

# ---------------------------------------------------------------- damage
def cube_parts(r): return [o for o in r.children_recursive if o.type in {'MESH', 'CURVE'}]
def solidify_curves(r):
    """Curves to meshes, modifiers applied, transforms baked to the root's space, so that damage can cut and bend anything the same way."""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); inv = r.matrix_world.inverted()
    for o in cube_parts(r):
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); n = bpy.data.objects.new(o.name, me); bpy.context.scene.collection.objects.link(n); n.matrix_world = o.matrix_world
        for key in ('loose', 'tint', 'stain', 'seed', 'group'):
            if key in o: n[key] = o[key]
        me.transform(inv @ o.matrix_world); n.matrix_world = Matrix.Identity(4); n.parent = r
        if not me.materials and o.data.materials: me.materials.append(o.data.materials[0])
        bpy.data.objects.remove(o)
    for o in list(r.children_recursive):
        if o.type == 'EMPTY': bpy.data.objects.remove(o)
def bake_into(g):
    """Push a baked group's own placement into its meshes, so object space is machine space for every part."""
    for o in g.children: o.data.transform(g.matrix_basis)
    g.matrix_basis = Matrix.Identity(4)
def span(o):
    a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', a); a = a.reshape(-1, 3); return (Vector(a.min(0)), Vector(a.max(0))) if len(a) else (Vector(), Vector())
def about(c, rx=0, ry=0, rz=0, to=(0, 0, 0)):
    c = Vector(c); return Matrix.Translation(c + Vector(to)) @ Matrix.Rotation(D(rz), 4, 'Z') @ Matrix.Rotation(D(ry), 4, 'Y') @ Matrix.Rotation(D(rx), 4, 'X') @ Matrix.Translation(-c)
def shift(objs, mtx):
    for o in objs: o.data.transform(mtx)
def tear(r, c, R, seed=0, lips=True, hot=0.0, ring=1.5, up=(0, 0, 1), skip=()):
    """Blow a real hole: plating inside a ragged radius is deleted, what is left around it curls outward, and the hole shows black structure."""
    c = Vector(c); rnd = random.Random(seed); up = Vector(up)
    def rad(p): q = p - c; return R * (1 + 0.55 * mnoise.noise(q.normalized() * 2.1 + Vector((seed * 1.7, 0, seed))) + 0.25 * mnoise.noise(p * 9 / max(R, 0.2) * 0.4)) if q.length > 1e-5 else R
    for o in cube_parts(r):
        if o.type != 'MESH' or o in skip: continue
        lo, hi = span(o)
        if any(lo[i] > c[i] + R * ring or hi[i] < c[i] - R * ring for i in range(3)): continue
        bm = bmesh.new(); bm.from_mesh(o.data)
        for _ in range(4):
            es = [e for e in bm.edges if e.calc_length() > R * 0.22 and min((e.verts[0].co - c).length, (e.verts[1].co - c).length, ((e.verts[0].co + e.verts[1].co) / 2 - c).length) < R * ring + e.calc_length() * 0.5]
            if not es or len(bm.faces) > 60000: break
            bmesh.ops.subdivide_edges(bm, edges=es, cuts=1, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        dead = [f for f in bm.faces if (f.calc_center_median() - c).length < rad(f.calc_center_median())]
        if dead: bmesh.ops.delete(bm, geom=dead, context='FACES')
        if not bm.faces: bm.free(); bpy.data.objects.remove(o); continue
        if lips and not o.get('stain'):
            for v in bm.verts:
                d = (v.co - c).length; q = rad(v.co)
                if d < q * 1.35: t = max(0, 1 - (d - q) / (q * 0.35)); n = mnoise.noise(v.co * 7 + Vector((seed, 0, 0))); v.co += (up * (0.35 + n * 0.9) + (v.co - c).normalized() * 0.25) * t * t * R * 0.30
        bm.to_mesh(o.data); bm.free()
    g = Steel(r)           # ribs and torn pipe inside
    for i in range(6): a = rnd.uniform(0, 6.28); p = c + Vector((math.cos(a), math.sin(a), -0.55)) * R * 0.8; q = p + Vector((math.cos(a + 2.4), math.sin(a + 2.4), rnd.uniform(0.0, 0.7))) * R * rnd.uniform(0.6, 1.2); g.bar(p, q, rnd.uniform(0.012, 0.035), rnd.uniform(0.012, 0.04), rnd.choice(('girder2', 'oxide', 'ink')))
    g.done()
    if hot: o = ball(R * 0.55, tuple(c - up * R * 0.75), ember(hot), r, scale=(1.2, 0.9, 0.35), n=14); o['keep'] = True
def crumple(objs, amp, freq=0.9, seed=0, cut=0.4):
    """Large parts bend, with finer buckling on top."""
    for o in objs:
        if o.type != 'MESH': continue
        lo, hi = span(o)
        if max(hi - lo) > cut * 1.5 and len(o.data.polygons) < 30000:
            bm = bmesh.new(); bm.from_mesh(o.data); es = [e for e in bm.edges if e.calc_length() > cut]
            if es: bmesh.ops.subdivide_edges(bm, edges=es, cuts=2, use_grid_fill=False)
            bm.to_mesh(o.data); bm.free()
        s = Vector((seed * 3.7, seed * 1.3, seed)); n = len(o.data.vertices); a = np.empty(n * 3, np.float32); o.data.vertices.foreach_get('co', a); a = a.reshape(-1, 3)
        for i in range(n): p = Vector(a[i]); a[i] += np.array(mnoise.noise_vector(p * freq + s) * amp + mnoise.noise_vector(p * freq * 3.4 + s) * amp * 0.35, np.float32)
        o.data.vertices.foreach_set('co', a.ravel()); o.data.update()
def strip(objs, seed=0, lose=0.4, small=0.3):
    """Small fittings gone; loose cloth, crew and stowage always gone."""
    rnd = random.Random(seed)
    for o in list(objs):
        lo, hi = span(o) if o.type == 'MESH' else (Vector(), Vector((1, 1, 1)))
        if o.get('loose') == True or (max(hi - lo) < small and rnd.random() < lose): bpy.data.objects.remove(o)
def scatter(parent, R, n, seed=0, mats=('old2', 'girder2', 'oxide', 'navy', 'enamel2', 'ink'), size=0.16, hole=0.6, squash=0.7, centre=(0, 0)):
    """Torn plate, bars and clods on the ground."""
    rnd = random.Random(seed); s = Steel(parent)
    for i in range(n):
        a = rnd.uniform(0, 6.283); q = R * (hole + (1 - hole) * rnd.random() ** 1.6); x, y = centre[0] + q * math.cos(a), centre[1] + q * math.sin(a) * squash; z = size * rnd.uniform(0.3, 1.3); m = rnd.choice(mats)
        if rnd.random() < 0.6: w = rnd.uniform(0.3, 0.9); v = [(-z, -z * w, 0), (z * rnd.uniform(0.5, 1), -z * w * 0.8, 0.01), (z, z * w * rnd.uniform(0.3, 1), z * rnd.uniform(0, 0.3)), (-z * rnd.uniform(0.2, 1), z * w, 0.02)]; o = mesh(v, [(0, 1, 2, 3)], getattr(M, m), parent, (x, y, 0.03 + z * 0.1), (rnd.uniform(-18, 18), rnd.uniform(-18, 18), rnd.uniform(0, 360))); sd = o.modifiers.new('s', 'SOLIDIFY'); sd.thickness = 0.018
        else: b = Vector((math.cos(a * 5), math.sin(a * 5), rnd.uniform(0, 0.25))) * z * 1.5; s.bar((x, y, 0.03), Vector((x, y, 0.03)) + b, 0.02, 0.03, m)
    s.done()
    for i in range(n // 2): a = rnd.uniform(0, 6.283); q = R * (hole + (1 - hole) * rnd.random()); clod(parent, (centre[0] + q * math.cos(a), centre[1] + q * math.sin(a) * squash, 0.02), rnd.uniform(0.03, 0.09), i, earth('mud', '#6B5B45', '#4A3D2D'))
def burn_mats(amount=0.8, spots=()):
    """Burn every paint in the file: blistered to soot and scale in broad areas, ash on the flats, some of the old colour left where the fire did not reach.
    spots: (centre, radius) in the machine's own space, where it burned hardest. Parts must be baked (solidify_curves) for those to land."""
    for m in bpy.data.materials:
        if not m.use_nodes or m.get('burnt') or m.name.startswith(('st_', 'ember', 'spoil', 'glass')) or 'Principled BSDF' not in m.node_tree.nodes: continue
        m['burnt'] = True; g = rk._Nodes.__new__(rk._Nodes); g.m, g.t = m, m.node_tree; g.bsdf = b = g.t.nodes['Principled BSDF']; i = b.inputs['Base Color']; src = i.links[0].from_socket if i.links else tuple(i.default_value); geo = g.new('NewGeometry'); p = g.new('TexCoord').outputs['Object']; up = g.ramp(g.new('SeparateXYZ', geo.outputs['Normal']).outputs[2], 0.5, 0.95)
        big, mid, fine = g.noise(p, 0.75, 4, 0.55), g.noise(p, 2.6, 8, 0.7), g.noise(p, 12, 6, 0.7); mask = g.ramp(g.math('ADD', g.math('MULTIPLY', big, 0.7), g.math('MULTIPLY', mid, 0.3)), 0.62 - 0.30 * amount, 0.72 - 0.30 * amount)
        wob = g.math('MULTIPLY', g.math('SUBTRACT', g.math('ADD', g.math('MULTIPLY', mid, 0.7), g.math('MULTIPLY', big, 0.3)), 0.5), 2.6)
        for c_, R_ in spots: mask = g.math('MAXIMUM', mask, g.ramp(g.math('ADD', g.math('DIVIDE', g.new('VectorMath', p, tuple(c_), operation='DISTANCE').outputs['Value'], R_), wob), 1.15, 0.45))
        col = g.mix(g.math('MULTIPLY', mask, 0.94), g.mix(0.35 * amount, src, srgb('#2A211B')), g.mix(g.ramp(mid, 0.50, 0.68, 0, 0.75), srgb('#1C1714'), srgb('#5B3421'))); col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', up, mask), g.ramp(g.math('ADD', g.math('MULTIPLY', fine, 0.5), g.math('MULTIPLY', mid, 0.5)), 0.48, 0.62, 0, 0.50)), col, srgb('#7A736C'))
        for l in list(i.links): g.t.links.remove(l)
        g.put(i, col); r = b.inputs['Roughness']
        for l in list(r.links): g.t.links.remove(l)
        r.default_value = 0.92; b.inputs['Metallic'].default_value *= 1 - amount
        if amount > 0.5: b.inputs['Emission Strength'].default_value = 0
def darken_lamps():
    m = bpy.data.materials.get('alamp')
    if m: m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = srgb('#3B4147')

# ---------------------------------------------------------------- scene, sheets, checks
WORK = os.path.join(k.ROOT, '.work/bosses'); UNITS = os.path.join(k.ART, 'Units')
def fresh(samples=32):
    k.reset(samples); k._catcher = None; c = bpy.context.scene.cycles; c.adaptive_threshold = 0.03; c.denoising_use_gpu = True; c.transparent_max_bounces = 16
    for d in bpy.context.preferences.addons['cycles'].preferences.devices: d.use = d.type != 'CPU'
    g = rk._Nodes('silt_bounce'); g.put(g.bsdf.inputs['Base Color'], srgb('#B5A184')); g.bsdf.inputs['Roughness'].default_value = 1; g.bsdf.inputs['Specular IOR Level'].default_value = 0      # the ground she stands on, seen only as the light it throws up under those tall sides
    o = mesh([(-60, -60, -0.004), (60, -60, -0.004), (60, 60, -0.004), (-60, 60, -0.004)], [(0, 1, 2, 3)], g.m, None); o.name = 'silt_bounce'; o.visible_camera = False
def bounce(on): bpy.data.objects['silt_bounce'].hide_render = not on
def cast(r):
    """ebbkit's shadow pass without the stand-in ground in the way."""
    bounce(False); a = k.shadow_pass(cube_parts(r)); bounce(True); return a
def settle(r):
    """Stable tint and texture seed per part. Parts that must match (the ten sectors of the wheel) carry their own 'seed'."""
    for i, o in enumerate(x for x in r.children_recursive if x.type in {'MESH', 'CURVE', 'FONT'}): q = random.Random(i * 7919 + 13); o.color = (o.get('tint', 0.5 + q.uniform(-0.05, 0.05)), o.get('seed', q.random()), 0, 1)
def show(objs, on, cam=True):
    for o in objs: o.hide_render = not on; o.visible_camera = cam
UP = 0.81         # both bosses stand in their own shade; this opens it to the level of the other Authority machines
def tone(a, *p): b = grit.grade(a, *p); b[..., :3] = b[..., :3] ** UP; return b
def silt(w, h, ppu):
    """The game's silt ground as an H x W x 3 float array at any scale."""
    p = os.path.join(k.ART, 'Ground/silt.png'); t = k._pixels(p)[..., :3]; n = round(12 * ppu); yy = (np.arange(n) * t.shape[0] / n).astype(int); xx = (np.arange(n) * t.shape[1] / n).astype(int); t = t[yy][:, xx]; return np.tile(t, (h // n + 1, w // n + 1, 1))[:h, :w]
def over(bg, a, x=0, y=0, shade=1.0):
    """Composite an RGBA tile onto an RGB canvas in place."""
    h, w = a.shape[:2]; y0, x0 = max(0, y), max(0, x); y1, x1 = min(bg.shape[0], y + h), min(bg.shape[1], x + w); s = a[y0 - y:y1 - y, x0 - x:x1 - x]; al = s[..., 3:4] * shade; bg[y0:y1, x0:x1] = bg[y0:y1, x0:x1] * (1 - al) + s[..., :3] * al; return bg
def look(r, out, w, h, lift=0.0, angles=(0,), ppu=110, cols=1, crop=None, centre=(0, 0)):
    """Zoomed contact sheet over silt with its real shadow, graded like the export."""
    bounce(False); bpy.ops.mesh.primitive_plane_add(size=200); p = bpy.context.object; p.is_shadow_catcher = True; T = []
    for d in angles:
        r.rotation_euler = (0, 0, D(d)); k.frame(w, h, centre, lift=lift, ppu=ppu); a = tone(k._render()); al = a[..., 3]; a[..., 3] = np.clip((al - 0.05) / 0.95, 0, 1); T.append(over(silt(a.shape[1], a.shape[0], ppu).copy(), a))
    r.rotation_euler = (0, 0, 0); bpy.data.objects.remove(p); R = [np.concatenate(T[i:i + cols] + [np.zeros_like(T[0])] * (cols - len(T[i:i + cols])), 1) for i in range(0, len(T), cols)]; b = np.concatenate(R, 0); k.save_png(np.dstack([b, np.ones(b.shape[:2], np.float32)]).astype(np.float32), out)
def extent(objs, angles, cast=False):
    """(half width, lowest, highest) on screen over the headings, with the ground shadow if cast."""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); P = []
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh(); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); w = np.array(o.matrix_world, np.float32); P.append(v.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]); e.to_mesh_clear()
    P = np.concatenate(P); X, lo, hi = 0, 99, -99
    for d in angles:
        c, s = math.cos(D(d)), math.sin(D(d)); x, y = P[:, 0] * c - P[:, 1] * s, P[:, 0] * s + P[:, 1] * c
        for dx, dy in ((0, 0.7002),) + (((0.649, -0.622),) if cast else ()): xx, yy = x + dx * P[:, 2], y + dy * P[:, 2]; X = max(X, np.abs(xx).max()); lo, hi = min(lo, yy.min()), max(hi, yy.max())
    return float(X), float(lo), float(hi)
def cells(r, angles, cell, lift, cols, shadow=False, ss=2, ppu=64, warn='', hide=()):
    """One sheet, each cell rendered at its exact pixel grid: instanced side by side for colour, one at a time for long shadows."""
    n = round(cell * ppu) if not shadow else round(cell * ppu / 2); rows = math.ceil(len(angles) / cols); out = np.zeros((rows * n, cols * n, 4), np.float32); was = [(o, o.hide_render) for o in hide]
    for o in hide: o.hide_render = True
    for i, d in enumerate(angles):
        r.rotation_euler = (0, 0, D(d)); y, x = divmod(i, cols); pp = n / cell * ss; k.frame(cell, cell, lift=lift, ppu=pp); a = cast(r) if shadow else k._render(); a = k.downscale(a, ss)[:n, :n]
        if shadow: a[..., 3] = np.clip((a[..., 3] - 0.08) / 0.92, 0, 1); f = np.minimum(1, np.minimum(np.arange(n), np.arange(n)[::-1]) / 5); a[..., 3] *= f[None] * f[:, None]
        else: a = tone(a)
        e = max(a[0, :, 3].max(), a[-1, :, 3].max(), a[:, 0, 3].max(), a[:, -1, 3].max()); out[y * n:y * n + n, x * n:x * n + n] = a
        if e > (0.35 if shadow else 0.05): print(f'WARNING {warn} {"shadow" if shadow else "colour"} at {d} reaches its cell border ({e:.2f})')
    r.rotation_euler = (0, 0, 0); [setattr(o, 'hide_render', v) for o, v in was]; return out if shadow else k.bleed(out)
def flat(r, cell, lift, ss=2, ppu=64, shade=0.9, deg=0, catch=None):
    """One image with the cast shadow flattened in underneath (wrecks)."""
    r.rotation_euler = (0, 0, D(deg)); k.frame(cell, cell, lift=lift, ppu=ppu * ss); a = tone(k.downscale(k._render(), ss), 0.85, 1.03); s = k.downscale(cast(r), ss)[..., 3]; s = np.clip((s - 0.08) / 0.92, 0, 1) * shade; r.rotation_euler = (0, 0, 0); A = a[..., 3]; al = A + s * (1 - A); return np.dstack([a[..., :3] * (A / np.maximum(al, 1e-5))[..., None], al])
def scorch(a, cell, lift, R, seed=1, strength=0.72, squash=1.2, centre=(0, 0)):
    """Burnt ground under a wreck or a dead crawler, drawn numerically beneath the image."""
    n, w = a.shape[:2]; ys, xs = np.mgrid[0:n, 0:w]; x = (xs + 0.5) / n * cell - cell / 2 * w / n - centre[0]; y = cell / 2 - (ys + 0.5) / n * cell + lift - centre[1]; rs = np.random.RandomState(seed); th = np.arctan2(y, x); g = np.zeros((n, w), np.float32)
    for f in (2, 3, 5, 8, 13, 21, 34): g += np.sin(th * f + rs.uniform(0, 6.28)) / f ** 0.7
    from mathutils import noise as mn
    q = 6; small = np.array([[mn.noise(Vector((xx * 0.9 + seed, yy * 0.9, 0))) + 0.6 * mn.noise(Vector((xx * 3.1, yy * 3.1, seed))) for xx in x[0, ::q]] for yy in y[::q, 0]], np.float32); nz = np.repeat(np.repeat(small, q, 0), q, 1)[:n, :w]
    for _ in range(3): nz = (nz + np.roll(nz, 2, 0) + np.roll(nz, -2, 0) + np.roll(nz, 2, 1) + np.roll(nz, -2, 1)) / 5
    d = np.hypot(x, y * squash) / (R * (1 + 0.10 * g)) + nz * 0.35; grain = rs.rand(n, w) * 0.3 + 0.7; al = np.clip((1.05 - d) / 0.6, 0, 1) ** 1.2 * strength * grain; f = np.minimum(1, np.minimum.outer(np.minimum(np.arange(n), np.arange(n)[::-1]), np.full(w, n)) / 12.0) * np.minimum(1, np.minimum(np.arange(w), np.arange(w)[::-1]) / 12.0)[None]; al = al * f
    col = np.array([0.075, 0.065, 0.058], np.float32); A = a[..., 3]; o = A + al * (1 - A); rgb = (a[..., :3] * A[..., None] + col * (al * (1 - A))[..., None]) / np.maximum(o, 1e-5)[..., None]; return np.dstack([rgb, o]).astype(np.float32)
