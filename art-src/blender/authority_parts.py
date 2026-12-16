"""Issued fittings of the Cordon Authority, on top of gritkit: `from authority_parts import *`.

`Face` is one flat facet of a machine: it knows places and angles for plates, stencils and stains. `panel` bolts a thin, slightly dented plate on a facet, `skin` plates a
whole faceted body that way, so seams, rivets and odd replacement panels come from the construction and not from a texture. The first half is shared with authority_static.py.
"""
from gritkit import *
import gritkit, grit, rigs_kit as rk

def alamp(): return simple('alamp', '#CFE4FF', emit=1.2)
def tail_red(): return simple('atail', '#7E231B', rough=0.4, emit=0.12)
def dglass(): return grit.paint('g_dglass', '#1C2529', fail=0.0, rust=0.0, soot=0.25, salt=0, rough=0.20, dent=0.05, fade=0.0)
def burnt(): return grit.paint('g_burnt', '#211E1C', fail=0.35, rust=0.8, soot=1.0, salt=0, rough=0.85, metal=0.3, fade=0)
def gtarp(s): return grit.paint('g_gtarp' + ('' if s.low else '_t'), '#5F6464', fail=0.0, rust=0.0, soot=0.6, salt=0.4 if s.low else 0, rough=0.95, dent=0.9)
def drab_yellow(s): return grit.paint('g_yellow' + ('' if s.low else '_t'), '#8A7036', fail=0.40, rust=0.5, soot=0.5, salt=0.4 if s.low else 0, fade=0.3)
def paper(): return grit.paint('g_tag', '#A39A80', fail=0.0, rust=0.0, soot=0.35, salt=0, rough=0.9, dent=0.0)
def brass(): return grit.paint('g_case', '#7E6532', fail=0.2, rust=0.3, soot=0.5, salt=0.3, rough=0.45, metal=0.7, dent=0)

def stain_mat(kind):
    """See-through grime, denser at the -X end of its quad and fading toward +X. soot: a widening plume. rust, oil: runs."""
    name = 'stain_' + kind
    if name in bpy.data.materials: return bpy.data.materials[name]
    g = rk._Nodes(name); tc = g.new('TexCoord'); c = g.new('SeparateXYZ', tc.outputs['Object']).outputs; sd = g.new('SeparateColor', g.new('ObjectInfo').outputs['Color']).outputs[1]; off = g.new('CombineXYZ', g.math('MULTIPLY', sd, 31.0), g.math('MULTIPLY', sd, 57.0), 0.0).outputs[0]
    P = g.new('VectorMath', tc.outputs['Object'], off, operation='ADD').outputs[0]; ay = g.math('ABSOLUTE', c[1])
    if kind == 'soot':
        wide = g.math('ADD', 0.16, g.math('MULTIPLY', g.math('ADD', c[0], 0.5), 0.30)); d = g.math('MULTIPLY', g.ramp(g.math('DIVIDE', ay, wide), 1.0, 0.1), g.ramp(c[0], 0.5, -0.30)); d = g.math('MULTIPLY', d, g.ramp(g.noise(P, 3.0, 5, 0.7), 0.30, 0.62, 0.45, 1.0)); top = 0.90; col = srgb('#0F0D0C')
    else:
        n = g.noise(g.new('VectorMath', P, (0.8, 6.5 if kind == 'rust' else 5.0, 1), operation='MULTIPLY').outputs[0], 1.0, 5, 0.65); d = g.math('MULTIPLY', g.ramp(n, 0.40, 0.66), g.ramp(c[0], 0.5, -0.40)); d = g.math('MULTIPLY', d, g.ramp(ay, 0.48, 0.10)); top = 0.85; col = srgb('#3E281C' if kind == 'rust' else '#14100C')
    d = g.math('MULTIPLY', g.math('MULTIPLY', d, g.ramp(c[0], -0.5, -0.36)), top); g.bsdf.inputs['Base Color'].default_value = col; g.bsdf.inputs['Roughness'].default_value = 0.35 if kind == 'oil' else 0.95; g.bsdf.inputs['Specular IOR Level'].default_value = 0.3; g.put(g.bsdf.inputs['Alpha'], d); return g.m
def ink(kind='dark', wear=0.40):
    """Stencil paint: flat, dry and flaking, without the bright chipped rims that would make lettering look cast in metal. kind: dark, light or tide."""
    name = f'ink_{kind}_{wear:g}'
    if name in bpy.data.materials: return bpy.data.materials[name]
    g = rk._Nodes(name); P = g.new('VectorMath', g.new('TexCoord').outputs['Object'], g.new('ObjectInfo').outputs['Color'], operation='ADD').outputs[0]; n, m = g.noise(P, 16, 6, 0.7), g.noise(P, 5, 3, 0.6)
    col = g.mix(g.ramp(m, 0.35, 0.65, 0.0, 0.55), srgb({'dark': '#24282C', 'light': '#B4AD9E', 'blue': '#37466F'}[kind]), srgb('#5A4C3F')); g.put(g.bsdf.inputs['Base Color'], col); g.bsdf.inputs['Roughness'].default_value = 0.9; g.bsdf.inputs['Specular IOR Level'].default_value = 0.2; g.put(g.bsdf.inputs['Alpha'], g.math('MULTIPLY', g.ramp(n, wear, wear + 0.05), 0.92)); return g.m

# ---------------------------------------------------------------- flat construction
def painted(o):
    """Marks lying on a plate must not count as an obstacle, or the worn paints would grow grime in their outline."""
    if o: o.visible_shadow = False
    return o
class Face:
    """A flat facet: corners counter-clockwise seen from outside, a to b is its local X. Gives places and angles for plates, stencils and stains."""
    def __init__(s, *q): s.p = [Vector(c) for c in q]; a, b, c, d = s.p; s.o = (a + b + c + d) / 4; s.x = ((b - a) + (c - d)).normalized(); s.n = s.x.cross((d - a) + (c - b)).normalized(); s.y = s.n.cross(s.x); s.w = ((b - a).length + (c - d).length) / 2; s.h = ((d - a).length + (c - b).length) / 2; s.R = Matrix((s.x, s.y, s.n)).transposed()
    def at(s, x, y, z=0.0): return tuple(s.o + s.x * x + s.y * y + s.n * z)
    def rot(s, spin=0): return [math.degrees(a) for a in (s.R @ Matrix.Rotation(D(spin), 3, 'Z')).to_euler()]
    def up(s, z): return getattr(s, 'off', 0.014) + z
    def text(s, t, size, x, y, m, parent, spin=0, z=0.0035): return painted(tag(stencil(t, size, s.at(x, y, s.up(z)), ink(m) if isinstance(m, str) else m, parent, rot=s.rot(spin), bold=0.0025), True))
    def stain(s, kind, x, y, L, W, parent, spin=0, z=0.0045):
        """Starts at (x, y) and runs along local X turned by spin."""
        c, n = math.cos(D(spin)), math.sin(D(spin)); o = mesh([(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], [(0, 1, 2, 3)], stain_mat(kind), parent, s.at(x + c * L / 2, y + n * L / 2, s.up(z + RNG.uniform(0, 0.002))), s.rot(spin)); o.scale = (L, W, 1); return painted(tag(o, True))
    def paint(s, fn, w, h, m, parent, x=0, y=0, z=0.0025, res=0.007, worn=0.12, spin=0):
        """Flaking paint: every little cell where fn(u, v) is true and the noise has not eaten it."""
        nx, ny = max(1, round(w / res)), max(1, round(h / res)); v, f = [], []; c, n = math.cos(D(spin)), math.sin(D(spin)); sd = RNG.random() * 40
        for i in range(nx):
            for j in range(ny):
                u, q = (i + 0.5) * w / nx - w / 2, (j + 0.5) * h / ny - h / 2
                if not fn(u, q) or mnoise.noise(Vector((u * 7, q * 7, sd))) + 0.45 * mnoise.noise(Vector((u * 24, q * 24, sd))) + 0.25 * mnoise.noise(Vector((u * 60, q * 60, sd))) > worn + 0.5 * min(0.12, w / 2 - abs(u), h / 2 - abs(q)): continue
                b = len(v); hx, hy = w / nx / 2, h / ny / 2
                for du, dq in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)): a, e = u + du, q + dq; v.append(s.at(x + a * c - e * n, y + a * n + e * c, s.up(z)))
                f.append((b, b + 1, b + 2, b + 3))
        return painted(tag(mesh(v, f, m, parent), True)) if f else None
    def chevrons(s, w, h, parent, x=0, y=0, pitch=0.11, worn=0.10, spin=0, st=None): return s.paint(lambda u, v: ((u + abs(v)) / pitch) % 1 < 0.5 if h > 0.16 else ((u + v) / pitch) % 1 < 0.5, w, h, (st or M).hazard, parent, x, y, 0.003, 0.007, worn, spin)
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
        w = studs(pts, rm or m, parent, r=r)
        if w: o['rivets'] = w.name        # they go where their plate goes when the machine is wrecked
    f.off = off + t; return f
def skin(sections, mf, parent, core, rivets=0.10, amp=0.005, t=0.014, shrink=0.985, ends=True, **kw):
    """Plate a faceted body along X. sections: (x, [(y, z)...]). mf(i, j) gives a material, (material, tint) or None for a missing plate. Returns the facets."""
    S = [[Vector((x, y, z)) for y, z in ring] for x, ring in sections]; n = len(S[0]); F = {}; mid = [sum(r, Vector()) / n for r in S]
    v = [m + (p - m) * shrink for r, m in zip(S, mid) for p in r]; f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(S) - 1) for j in range(n)] + [tuple(range(n)), tuple(range((len(S) - 1) * n, len(S) * n))]; o = mesh(v, f, core, parent); rk.bm_fix(o)
    for i in range(len(S) - 1):
        for j in range(n):
            q = (S[i][j], S[i + 1][j], S[i + 1][(j + 1) % n], S[i][(j + 1) % n]); fc = Face(*q)
            if (fc.o - (mid[i] + mid[i + 1]) / 2).dot(fc.n) < 0: fc = Face(q[1], q[0], q[3], q[2])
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
    for i in range(n): v = -h / 2 + h * (i + 0.5) / n; p = f.at(x - v * q, y + v * c, f.up(0.006)); it.append(((w, h / n * 0.42, 0.012), p, R @ Matrix.Rotation(D(28), 3, 'X'))); dk.append(((w * 1.02, h / n * 0.42, 0.003), f.at(x - (v - h / n * 0.45) * q, y + (v - h / n * 0.45) * c, f.up(0.0025)), R))
    many(dk, s.gap, parent); many(it, m or s.steel, parent)
def caged(loc, parent, r=0.030, s=None, rot=(0, 0, 0)):
    """Bulkhead lamp in a wire guard, the one clean thing the Authority owns."""
    s = s or M; g = group(parent, loc, rot); cyl(r * 1.35, 0.018, (0, 0, 0.006), s.dark, g, bevel=0.004, n=14); b = ball(r * 0.82, (0, 0, 0.014), alamp(), g, scale=(1, 1, 1.2), cut=0, n=14); tag(b, True)
    for a in (20, 110): c, n = math.cos(D(a)) * r * 1.22, math.sin(D(a)) * r * 1.22; rod([(-c, -n, 0.01), (-c * 0.95, -n * 0.95, r * 1.0), (-c * 0.4, -n * 0.4, r * 1.6), (c * 0.4, n * 0.4, r * 1.6), (c * 0.95, n * 0.95, r * 1.0), (c, n, 0.01)], 0.0066, s.gunmetal, g)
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
def drum(loc, parent, m=None, r=0.135, h=0.42, rot=(0, 0, 0), s=M):
    """200 litre drum: rolling hoops, rim, bung."""
    g = group(parent, loc, rot); dent(lathe([(r * 0.96, 0.010), (r * 1.02, 0.0), (r * 1.02, 0.014), (r, 0.020), (r, h * 0.32), (r * 1.035, h * 0.335), (r, h * 0.35), (r, h * 0.65), (r * 1.035, h * 0.665), (r, h * 0.68), (r, h - 0.02), (r * 1.02, h - 0.014), (r * 1.02, h), (r * 0.97, h), (r * 0.96, h - 0.014), (0.001, h - 0.014)], m or s.cobalt, g, n=26), 0.006, 5, 1); cyl(0.018, 0.016, (r * 0.6, 0, h - 0.008), s.steel, g, n=8, bevel=0.003); return tag(g, True)


# ================================================================ ground machines: bodies, turrets and issued equipment
SIDE = ('bot', 'sl', 'su', 'top', 'pu', 'pl')
def body(rows, mf, parent, core=None, rivets=0.10, amp=0.005, t=0.014, ends=True, **kw):
    """Armoured tub lofted along X and plated facet by facet. rows: (x, z bottom, z waist, z top, half widths bottom, waist, top), aft to fore. mf(i, side) gives a paint,
    (paint, tint) or None for a missing plate; side is bot, sl/su (starboard lower/upper), top, pu/pl, and 'rear'/'front' with i 0 lower, 1 upper. Local X of every side facet runs forward."""
    S = [[Vector((x, y, z)) for y, z in ((wb, zb), (-wb, zb), (-wm, zm), (-wt, zt), (wt, zt), (wm, zm))] for x, zb, zm, zt, wb, wm, wt in rows]; N = len(S); F = {}; mid = [sum(r, Vector()) / 6 for r in S]
    v = [m + (p - m) * 0.985 for r, m in zip(S, mid) for p in r]; o = mesh(v, [(i * 6 + j, i * 6 + (j + 1) % 6, i * 6 + 6 + (j + 1) % 6, i * 6 + 6 + j) for i in range(N - 1) for j in range(6)] + [tuple(range(6)), tuple(range(N * 6 - 6, N * 6))], core or M.dark, parent); rk.bm_fix(o)
    for i in range(N - 1):
        for j in range(6): F[i, SIDE[j]] = Face(S[i][j], S[i + 1][j], S[i + 1][(j + 1) % 6], S[i][(j + 1) % 6])
    if ends: a, b = S[0], S[-1]; F[0, 'rear'] = Face(a[0], a[1], a[2], a[5]); F[1, 'rear'] = Face(a[5], a[2], a[3], a[4]); F[0, 'front'] = Face(b[1], b[0], b[5], b[2]); F[1, 'front'] = Face(b[2], b[5], b[4], b[3])
    for (i, sd), f in F.items():
        m = mf(i, sd)
        if m is None: continue
        m, tint = m if isinstance(m, tuple) else (m, None); panel(f, m, parent, t=t, rivets=rivets, amp=amp, tint=tint, **kw)
    return F
def tower(lo, hi, z0, z1, mf, parent, core=None, rivets=0.10, amp=0.004, t=0.014, roof=None, loc=(0, 0, 0), **kw):
    """Faceted turret or casemate: side plates between two plan outlines (counter-clockwise, same count) under a roof plate. mf(i) paints side i, roof is (paint, tint). Returns the side facets and the roof height."""
    q = Vector(loc); a, b = [Vector((x, y, z0)) + q for x, y in lo], [Vector((x, y, z1)) + q for x, y in hi]; n = len(a); ca, cb = sum(a, Vector()) / n, sum(b, Vector()) / n
    rk.bm_fix(mesh([ca + (p - ca) * 0.985 for p in a] + [cb + (p - cb) * 0.985 for p in b], [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], core or T.dark, parent)); F = []
    for i in range(n):
        j = (i + 1) % n; f = Face(a[i], a[j], b[j], b[i]); F.append(f); m = mf(i)
        if m is None: continue
        m, tint = m if isinstance(m, tuple) else (m, None); panel(f, m, parent, t=t, rivets=rivets, amp=amp, tint=tint, **kw)
    if roof: m, tint = roof; o = prism([(cb.x + (p.x - cb.x) * 0.995, cb.y + (p.y - cb.y) * 0.995) for p in b], t, (0, 0, z1 + q.z + t / 2), m, parent, bevel=0.004); tag(dent(o, amp, 2.4, 4, RNG.random() * 40), tint=tint)
    return F, z1 + q.z + t
def top(x, y, z, w=1.0, h=1.0, spin=0): """A level place to paint on at height z (the surface itself).""" ; return flat(x, y, z - 0.014, w, h, spin)
def band(f, w, h, parent, x=0, y=0, m=None, worn=0.30, z=0.0025, res=0.007): return f.paint(lambda u, v: True, w, h, m or M.cobalt, parent, x, y, z, res, worn)
def hazard(f, w, h, parent, x=0, y=0, pitch=0.12, worn=0.06, s=None, vee=False, spin=0):
    """Chevrons in dull yellow and black, half scraped away."""
    s = s or M; fn = (lambda u, v: ((u + (abs(v) if vee else v)) / pitch) % 1 < 0.5); f.paint(fn, w, h, drab_yellow(s), parent, x, y, 0.003, 0.007, worn, spin); f.paint(lambda u, v: not fn(u, v), w, h, ink('dark', 0.36), parent, x, y, 0.003, 0.007, worn, spin)
def weep(f, n, parent, L=(0.08, 0.22), W=0.05, spin=None, kind='rust', edge=0.9):
    """Water and rust running off a facet from its upper rim. On level plates pass the way it drains as spin."""
    if spin is None: d = Vector((0, 0, -1)); spin = math.degrees(math.atan2(d.dot(f.y), d.dot(f.x)))
    c, s = math.cos(D(spin)), math.sin(D(spin)); ext = f.h / 2 if abs(s) > 0.7 else f.w / 2; wide = f.w if abs(s) > 0.7 else f.h
    for _ in range(n): q = RNG.uniform(-0.46, 0.46) * wide; r = ext * RNG.uniform(0.5, 1) * edge; l = min(RNG.uniform(*L), ext * 1.7); f.stain(kind, -c * r - s * q, -s * r + c * q, l, W * RNG.uniform(0.5, 1.5), parent, spin)
def smear(x, y, z, L, W, parent, spin=0, kind='soot'): flat(x, y, z - 0.018, L, W).stain(kind, 0, 0, L, W, parent, spin)
def edge_weld(F, keys, parent, r=0.0075, m=None):
    """Beads along the local X rims of facets: a seam between two plates is a lumpy line, not a gap."""
    for k_ in keys: f = F[k_]; weld(f.p[2] + f.n * 0.010, f.p[3] + f.n * 0.010, parent, r, m or M.gunmetal)

def headlamp(loc, r, parent, rot=(0, 0, 0), s=None, stalk=0.05):
    """Cold driving lamp in a wire guard, facing +X. Returns the place of its light."""
    s = s or M; g = group(parent, loc, rot); lathe([(r * 0.35, -r * 1.3), (r * 0.9, -r * 0.6), (r * 1.05, 0), (r * 1.05, r * 0.4), (r * 0.9, r * 0.4), (r * 0.85, 0)], s.dark, g, axis='X', n=16); tag(ball(r * 0.86, (r * 0.1, 0, 0), alamp(), g, scale=(0.45, 1, 1), n=14), True)
    for a in (0, 90): c, n = math.cos(D(a)) * r * 1.1, math.sin(D(a)) * r * 1.1; rod([(0, -c, -n), (r * 0.9, -c * 0.8, -n * 0.8), (r * 1.1, 0, 0), (r * 0.9, c * 0.8, n * 0.8), (0, c, n)], 0.0045, s.gunmetal, g)
    if stalk: rod([(-r * 0.3, 0, -r * 0.8), (-r * 0.3, 0, -r - stalk)], 0.009, s.dark, g)
    return tuple(Vector(loc) + Vector((r * 0.6, 0, 0)))
def searchlight(loc, r, parent, s=None, rot=(0, 0, 0)):
    """Big lamp on a yoke with cooling fins behind and slats across the glass."""
    s = s or T; g = group(parent, loc, rot); lathe([(r * 0.45, -r * 1.25), (r * 0.72, -r * 1.0), (r * 0.95, -r * 0.2), (r * 1.08, 0.0), (r * 1.08, r * 0.45), (r * 0.94, r * 0.45), (r * 0.90, r * 0.15)], s.enamel2, g, axis='X', n=24); tag(cyl(r * 0.88, 0.006, (r * 0.22, 0, 0), alamp(), g, 'X', bevel=0, n=20), True)
    for i in range(3): cyl(r * (0.74 - i * 0.07), 0.010, (-r * (1.02 + i * 0.12), 0, 0), s.gunmetal, g, 'X', n=18, bevel=0.002)
    many([((0.012, r * 1.84 * math.cos(math.asin(q)), 0.006), (r * 0.38, 0, r * 0.9 * q), (0, 18, 0)) for q in (-0.6, -0.2, 0.2, 0.6)], s.dark, g)
    for sd in (-1, 1): many([((0.028, 0.010, r * 1.7), (0, sd * r * 1.16, -r * 0.75), (0, 0, 0))], s.gunmetal, g, bevel=0.002); cyl(0.018, 0.014, (0, sd * r * 1.2, 0), s.steel, g, 'Y', n=10)
    many([((0.05, r * 2.4, 0.012), (0, 0, -r * 1.6), (0, 0, 0))], s.gunmetal, g, bevel=0.003); return g
def machine_gun(loc, L, parent, s=None, r=0.018, rot=(0, 0, 0), feed=1):
    """Water-jacket gun with a slotted shroud, along +X from loc; returns the muzzle."""
    s = s or T; g = group(parent, loc, rot); box((0.20, 0.052, 0.062), (0.0, 0, 0), s.gunmetal, g, bevel=0.006); many([((0.07, 0.056, 0.012), (-0.02, 0, 0.036), (0, 0, 0))], s.steel, g, bevel=0.003); a = L * 0.62
    lathe([(r * 1.1, 0.10), (r * 1.25, 0.11), (r * 1.25, a), (r * 0.8, a + 0.012)], s.dark, g, axis='X', n=14); cyl(r * 0.62, L - 0.02, (L / 2, 0, 0), s.steel, g, 'X', n=10, bevel=0); lathe([(r * 0.6, L - 0.075), (r * 1.05, L - 0.06), (r * 1.05, L), (r * 0.5, L)], s.dark, g, axis='X', n=12)
    for i in range(int((a - 0.12) / 0.045)): x = 0.135 + i * 0.045; many([((0.020, r * 0.9, r * 2.6), (x, 0, 0), (0, 0, 0)), ((0.020, r * 2.6, r * 0.9), (x, 0, 0), (0, 0, 0))], s.ink, g)
    if feed: box_ammo((0.11, 0.075, 0.10), (0.01, feed * 0.085, -0.055), g, s.gunmetal, s=s); chute([(0.01, feed * 0.085, 0.045), (0.01, feed * 0.06, 0.065), (0.01, feed * 0.028, 0.035)], 0.035, 0.010, s.steel, g, 0.016)
    return tuple(Vector(loc) + Euler([D(q) for q in rot]).to_matrix() @ Vector((L, 0, 0)))
def smoke_pots(loc, n, parent, s=None, rot=(0, 0, 0), r=0.030, L=0.13, pitch=0.070):
    """Bank of dischargers on a bracket, firing up and along local +X."""
    s = s or T; g = group(parent, loc, rot); many([((0.02, pitch * n, 0.05), (-0.01, 0, -0.01), (0, 0, 0))], s.gunmetal, g, bevel=0.003)
    for i in range(n): y = (i - (n - 1) / 2) * pitch; q = (0, -32, (i - (n - 1) / 2) * 7); lathe([(r * 0.9, -0.01), (r, 0), (r, L * 0.8), (r * 1.12, L * 0.82), (r * 1.12, L), (r * 0.86, L), (r * 0.86, L * 0.7)], s.enamel2 if i % 2 else s.gunmetal, g, (0.01, y, 0.01), 'X', q, 14); o = cyl(r * 0.84, 0.004, (0.01 + L * 0.72 * math.cos(D(32)), y + L * 0.72 * math.sin(D(q[2])) * 0.85, 0.01 + L * 0.72 * math.sin(D(32))), s.gap, g, 'X', q, 0, 12)
    return g
class Shop:
    """A paint shop with a few colours swapped: Shop(M, rubber=...)."""
    def __init__(s, base, **kw): s.__dict__.update(kw); s._base = base
    def __getattr__(s, n): return getattr(s.__dict__['_base'], n)
def tyre_black(): return grit.paint('g_rubber_tyre', '#1D1E20', fail=0.0, rust=0.0, soot=0.25, salt=0.55, rough=0.92, dent=0.2, fade=0.12)
def hub_paint(): return grit.paint('g_hub', '#7F8482', fail=0.5, rust=0.6, soot=0.45, salt=0.30, fade=0.1)
def road_wheel(x, y, z, r, w, parent, hub=None, side=1, worn=0.8):
    """Truck wheel with a deep dished, hand-holed disc: the hub has to read from above and from the side."""
    g = wheel_tyre(r, w, (x, y, z), parent, hubm=hub or hub_paint(), s=Shop(M, rubber=tyre_black()), dish=0.02, worn=worn); ri = r * 0.54
    for sd in (-1, 1):
        cyl(ri * 0.30, w * 0.42, (0, sd * w * 0.24, 0), T.gunmetal, g, 'Y', n=14, bevel=0.006)
        for i in range(6): a = D(i * 60 + 30); cyl(ri * 0.13, 0.006, (ri * 0.70 * math.cos(a), sd * (w * 0.5 * 0.02 + 0.004), ri * 0.70 * math.sin(a)), T.gap, g, 'Y', n=10, bevel=0)
    return g
def mudguard(x, y0, y1, z, L, parent, m, tints=(0.45, 0.45, 0.45), drop=0.13, run=0.15, s=None, mf=None):
    """Pressed wing over a wheel, three flat plates on angle brackets. y0 inboard, y1 outboard. Returns the top facet."""
    a, b = min(y0, y1), max(y0, y1); q = [(x - L / 2 - run, z - drop), (x - L / 2, z), (x + L / 2, z + 0.004), (x + L / 2 + run, z - drop * 0.8)]; out = []
    for i in range(3): (xa, za), (xb, zb) = q[i], q[i + 1]; mm = mf(i) if mf else m; out.append(panel(Face((xa, a, za), (xb, a, zb), (xb, b, zb), (xa, b, za)), mm, parent, t=0.012, tint=tints[i], rivets=0.13, amp=0.008)) if mm else out.append(None)
    for xx in (x - L * 0.4, x + L * 0.4): many([((0.016, b - a, 0.022), (xx, (a + b) / 2, z - 0.014), (0, 0, 0))], (s or M).dark, parent)
    return out[1]
def ladder(a, b, parent, w=0.16, n=6, r=0.0085, m=None, side=(0, 1, 0)):
    a, b, s = Vector(a), Vector(b), Vector(side).normalized() * w / 2; m = m or M.steel; rod([tuple(a - s), tuple(b - s)], r, m, parent); rod([tuple(a + s), tuple(b + s)], r, m, parent)
    for i in range(n): q = a.lerp(b, (i + 0.5) / n) + Vector((0, 0, RNG.uniform(-0.003, 0.003))); rod([tuple(q - s), tuple(q + s)], r * 0.8, m, parent)
def step(loc, w, parent, m=None, side=1): x, y, z = loc; rod([(x - w / 2, y, z), (x - w / 2, y + side * 0.05, z - 0.05), (x + w / 2, y + side * 0.05, z - 0.05), (x + w / 2, y, z)], 0.0075, m or M.steel, parent)
def reel(loc, R, w, parent, axis='Y', s=None, full=0.85, m=None):
    """Cable drum: two steel cheeks, turns of cable, a hub."""
    s = s or M; g = root('reel'); g.parent = parent; g.location = loc; q = {'X': (0, 0, -90), 'Y': (0, 0, 0), 'Z': (-90, 0, 0)}[axis]; g.rotation_euler = [D(a) for a in q]
    for sd in (-1, 1): lathe([(R * 0.18, sd * w / 2), (R, sd * w / 2), (R * 1.01, sd * (w / 2 + 0.012)), (R * 0.94, sd * (w / 2 + 0.016)), (R * 0.18, sd * (w / 2 + 0.012))][::sd], m or s.enamel2, g, axis='Y', n=28); many([((R * 1.5, 0.008, 0.022), (0, sd * (w / 2 + 0.014), 0), (0, a, 0)) for a in (0, 60, 120)], s.dark, g)
    n = int(w / 0.026); o = torus(R * full, 0.0145, (0, 0, 0), s.rubber, g, 'Y', n=26, seg=6); tag(o, True)
    for i in range(n): tag(torus(R * full * RNG.uniform(0.97, 1.0), 0.0145, (0, -w / 2 + 0.013 + (w - 0.026) * i / max(1, n - 1), 0), s.rubber, g, 'Y', n=26, seg=6), True)
    cyl(R * full * 0.96, w * 0.96, (0, 0, 0), s.ink, g, 'Y', n=22, bevel=0); cyl(R * 0.16, w + 0.07, (0, 0, 0), s.steel, g, 'Y', n=12, bevel=0.004); return g
def guard_fan(loc, R, parent, s=None, rot=(0, 0, 0), depth=0.16, blades=6, m=None):
    """Ducted fan lying flat behind a wire guard; local +Z is the intake."""
    s = s or M; g = group(parent, loc, rot); lathe([(R * 1.04, -depth / 2), (R * 1.08, depth / 2 - 0.02), (R * 1.14, depth / 2), (R * 1.14, depth / 2 + 0.010), (R * 1.02, depth / 2 + 0.010), (R, depth / 2 - 0.02), (R, -depth / 2)], m or s.enamel2, g, n=40, closed=True); cyl(R * 1.01, 0.01, (0, 0, -depth / 2), s.gap, g, n=32, bevel=0)
    for i in range(blades): a = 360 / blades * i + 11; many([((R * 0.80, R * 0.26, 0.010), (math.cos(D(a)) * R * 0.55, math.sin(D(a)) * R * 0.55, -0.01), (24, 0, a))], s.gunmetal, g, bevel=0.003)
    cyl(R * 0.17, 0.07, (0, 0, 0.0), s.steel, g, n=16, bevel=0.012)
    for q in (0.30, 0.52, 0.74, 0.96): torus(R * q, 0.0052, (0, 0, depth / 2 + 0.012), s.steel, g, n=32, seg=5)
    for a in (0, 45, 90, 135): c, n = math.cos(D(a)) * R * 1.05, math.sin(D(a)) * R * 1.05; rod([(-c, -n, depth / 2 + 0.012), (0, 0, depth / 2 + 0.020), (c, n, depth / 2 + 0.012)], 0.0060, s.gunmetal, g)
    return g
def crew(loc, parent, rot=0, sk=0): """Authority crewman in a hatch: navy serge, grey helmet.""" ; return human(loc, parent, 'navy', ('helmet', 'grey'), rot, 'hatch', sk, s=T)
def strap(pts, parent, m=None, w=0.022): """Webbing or steel band pulled over a load.""" ; p = [Vector(q) for q in pts]; return tag(bars([(a, b, w, 0.005) for a, b in zip(p, p[1:])], m or M.leather, parent), True)
def shackle(loc, parent, s=None, axis='Y'): s = s or M; x, y, z = loc; torus(0.040, 0.012, (x, y, z), s.steel, parent, axis, n=14, seg=6); box((0.05, 0.035, 0.06), (x - math.copysign(0.035, x), y, z + 0.02), s.dark, parent, bevel=0.005)
def pry_tools(x0, x1, y, z, parent):
    """Shovel, bar and pick clipped along a side."""
    rod([(x0, y, z), (x1, y, z)], 0.008, M.wood, parent); many([((0.085, 0.065, 0.006), (x1 + 0.03, y, z), (0, 0, 0))], M.steel, parent, bevel=0.002); rod([(x0 + 0.04, y + 0.03, z), (x1 - 0.06, y + 0.032, z)], 0.0085, M.steel, parent); many([((0.016, 0.07, 0.012), (x0 + (x1 - x0) * q, y + 0.015, z + 0.006), (0, 0, 0)) for q in (0.2, 0.7)], M.dark, parent)
def skirt(parts_, y, z0, z1, parent, side=1, x1=0.0, gap=0.012, hang=True):
    """Side armour in separate hinged sections, fore to aft from x1: (length, paint, tint, tilt degrees, number or None) or (length, None) where one is missing. Returns the facets."""
    x = x1; out = []
    for p in parts_:
        L = p[0]
        if p[1]:
            c, s = math.cos(D(p[3])), math.sin(D(p[3])); h = z1 - z0; yb, zb = y + side * s * h, z1 - c * h; a, b = x - L + gap / 2, x - gap / 2; dz = RNG.uniform(-0.006, 0.006)
            q = (Vector((a, yb, zb + dz)), Vector((b, yb, zb)), Vector((b, y, z1)), Vector((a, y, z1 + dz))); f = panel(Face(*q) if side < 0 else Face(q[1], q[0], q[3], q[2]), p[1], parent, t=0.018, rivets=0.11, amp=0.010, tint=p[2]); out.append(f); weep(f, 3, parent, L=(0.06, 0.20), W=0.06)
            if len(p) > 4 and p[4]: f.text(p[4], h * 0.55, 0, 0.0, 'light' if p[1] is M.cobalt else 'dark', parent)
        else: rod([(x - L, y, z1 - 0.02), (x, y, z1 - 0.02)], 0.010, M.steel, parent)
        if hang: many([((0.035, 0.030, 0.085), (x - L * q, y + side * 0.008, z1 - 0.01), (0, 0, 0)) for q in (0.2, 0.8)], M.gunmetal, parent, bevel=0.004)
        x -= L
    return out
def pump(loc, R, parent, s=None, spin=0):
    """Deck pump: bolted volute, motor with cooling fins, two hose couplings. What a water utility puts where others put ammunition."""
    s = s or M; g = group(parent, loc, (0, 0, spin)); lathe([(R * 1.25, 0), (R * 1.25, 0.018), (R, 0.022), (R, 0.06), (R * 0.82, 0.085), (R * 0.45, 0.09)], s.enamel2, g, n=28); bolts([(R * 1.13 * math.cos(D(a)), R * 1.13 * math.sin(D(a)), 0.022) for a in range(0, 360, 30)], s.steel, g, r=0.009, h=0.012, n=6)
    lathe([(R * 0.42, 0.08), (R * 0.42, 0.19), (R * 0.30, 0.205), (0.001, 0.205)], s.gunmetal, g, n=20); many([((R * 1.02, 0.007, 0.09), (0, 0, 0.135), (0, 0, a)) for a in range(0, 180, 20)], s.gunmetal, g)
    cyl(R * 0.30, R * 0.9, (R * 1.15, 0, 0.045), s.enamel2, g, 'X', n=16, bevel=0.004); lathe([(R * 0.30, 0), (R * 0.42, 0.004), (R * 0.42, 0.03), (R * 0.30, 0.034)], s.brass, g, (R * 1.55, 0, 0.045), 'X', n=16); cyl(R * 0.29, 0.004, (R * 1.95, 0, 0.045), s.gap, g, 'X', n=14, bevel=0); return g
def valve(loc, r, parent, s=None, rot=(0, 0, 0)): """Handwheel on a stem.""" ; s = s or M; g = group(parent, loc, rot); torus(r, 0.0075, (0, 0, 0.05), s.red, g, n=18, seg=6); many([((r * 2, 0.008, 0.007), (0, 0, 0.05), (0, 0, a)) for a in (0, 60, 120)], s.red, g); cyl(0.009, 0.06, (0, 0, 0.025), s.steel, g, n=8); return g
def stack(loc, r, h, parent, s=None, lean=(0, -8, 0)):
    """Upright exhaust with a perforated guard and rain flap. Returns its mouth."""
    s = s or M; g = group(parent, loc, lean); lathe([(r * 1.5, 0), (r * 1.5, 0.02), (r, 0.03), (r, h), (r * 0.82, h), (r * 0.82, h - 0.08)], burnt(), g, n=18); cyl(r * 0.80, 0.004, (0, 0, h - 0.05), s.gap, g, n=14, bevel=0); tag(lathe([(r * 1.38, h * 0.22), (r * 1.38, h * 0.74)], s.enamel2, g, n=18, cap=False), tint=0.35); it = []
    for i in range(10):
        for z in (0.32, 0.48, 0.64): a = 36 * i + (18 if z == 0.48 else 0); it.append(((0.012, r * 0.34, h * 0.07), (r * 1.385 * math.cos(D(a)), r * 1.385 * math.sin(D(a)), h * z), (0, 0, a)))
    many(it, s.gap, g); tag(cyl(r * 1.02, 0.006, (-r * 1.1, 0, h + r * 0.75), burnt(), g, rot=(0, -52, 0), n=16), True); R = Euler([D(a) for a in lean]).to_matrix(); return tuple(Vector(loc) + R @ Vector((0, 0, h)))
def links(x0, y0, z, n, pitch, parent, rot=(0, 0, 0), w=0.19, s=None):
    """Spare track shoes pinned on a plate, along local Y."""
    s = s or M; g = group(parent, (x0, y0, z), rot); many([((0.075, pitch * 0.86, 0.024), (0, i * pitch, 0.012), (RNG.uniform(-2, 2), 0, 0)) for i in range(n)], s.dark, g, bevel=0.004); many([((0.020, pitch * 0.80, 0.020), (0, i * pitch, 0.030), (0, 0, 0)) for i in range(n)], s.steel, g, bevel=0.003); rod([(0, -pitch * 0.7, 0.02), (0, (n - 0.3) * pitch, 0.02)], 0.007, s.steel, g); return g
def dense(outline, step=0.04):
    """Split a plan outline into short runs, for skirts."""
    out = []
    for a, b in zip(outline, list(outline[1:]) + [outline[0]]): a, b = Vector(a), Vector(b); n = max(1, round((b - a).length / step)); out += [tuple(a.lerp(b, i / n)) for i in range(n)]
    return out
def skirt_rubber():
    """Reinforced rubber sheet: near black above, greyed by dried brine in the folds, pale where the fingers drag. No blotches."""
    if 'g_rubber_skirt' in bpy.data.materials: return bpy.data.materials['g_rubber_skirt']
    g = rk._Nodes('g_rubber_skirt'); tc = g.new('TexCoord').outputs['Object']; geo = g.new('NewGeometry'); pz = g.new('SeparateXYZ', geo.outputs['Position']).outputs[2]; nz = g.new('SeparateXYZ', geo.outputs['Normal']).outputs[2]; ao = g.new('AmbientOcclusion', samples=6); ao.inputs['Distance'].default_value = 0.10
    n, f = g.noise(tc, 2.2, 5, 0.6), g.noise(tc, 22, 6, 0.7); run = g.noise(g.new('VectorMath', tc, (14, 14, 1.2), operation='MULTIPLY').outputs[0], 1.0, 4, 0.6); col = g.mix(g.ramp(n, 0.35, 0.65), srgb('#1B1C1E'), srgb('#2B2B2B')); col = g.mix(g.math('MULTIPLY', g.ramp(run, 0.48, 0.66), 0.45), col, srgb('#5E574B')); col = g.mix(g.math('MULTIPLY', g.ramp(nz, 0.35, 0.95), g.ramp(f, 0.3, 0.6, 0.25, 0.65)), col, srgb('#6E6557'))
    col = g.mix(g.math('MULTIPLY', g.ramp(pz, 0.15, 0.0), g.ramp(f, 0.25, 0.60, 0.35, 0.9)), col, srgb('#85785F')); col = g.mix(g.ramp(ao.outputs['AO'], 0.75, 0.25, 0, 0.8), col, srgb('#100F0E')); g.put(g.bsdf.inputs['Base Color'], col); g.bsdf.inputs['Roughness'].default_value = 0.82; g.bsdf.inputs['Specular IOR Level'].default_value = 0.35; b = g.new('Bump'); b.inputs['Strength'].default_value = 0.4; b.inputs['Distance'].default_value = 0.02; g.put(b.inputs['Height'], f); g.put(g.bsdf.inputs['Normal'], b.outputs[0]); return g.m
def skirt_bag(outline, z1, parent, out=0.12, finger=0.085, m=None, seed=0):
    """Hover skirt: an upper bag of rubber sheet clamped under a bolted strip, and worn fingers below it, caked where they drag."""
    m = m or skirt_rubber(); P = dense(outline, 0.022); per = sum((Vector(a) - Vector(b)).length for a, b in zip(P, P[1:] + P[:1])); o = sweep(P, [(-0.02, z1), (out * 0.55, z1 - 0.015), (out * 0.95, z1 - 0.07), (out, z1 - 0.125), (out * 0.86, z1 - 0.17)], m, parent, lobes=0); dent(o, 0.010, 5.0, 1, seed); q = sweep(P, [(out * 0.80, z1 - 0.155), (out * 1.06, z1 - 0.185), (out * 1.02, 0.07), (out * 0.80, 0.012), (out * 0.55, 0.006)], m, parent, lobes=round(per / finger), lobe=0.34); dent(q, 0.006, 7, 0, seed + 3)
    e = dense(outline, 0.10); C = sum((Vector(p) for p in outline), Vector((0, 0))) / len(outline); it = []
    for a, b in zip(e, e[1:] + e[:1]): a, b = Vector(a), Vector(b); d = b - a; n = Vector((d.y, -d.x)).normalized(); c = (a + b) / 2 + n * 0.012; it.append(((d.length * 1.02, 0.018, 0.034), (c.x, c.y, z1 - 0.004), (0, 0, math.degrees(math.atan2(d.y, d.x)))))
    many(it, M.gunmetal, parent, bevel=0.003); bolts([(q_[1][0], q_[1][1], z1 + 0.016) for q_ in it], M.steel, parent, r=0.008, h=0.010, n=6)
def pusher(loc, R, parent, s=None, yaw=0, m=None):
    """Upright ducted propeller behind wire mesh, on a braced pylon, thrusting aft, with two rudders in the wash."""
    s = s or M; g = group(parent, loc, (0, 90, yaw)); guard_fan((0, 0, 0), R, g, s, depth=0.20, blades=5, m=m); g2 = group(parent, loc, (0, 0, yaw)); x, y, z = loc
    many([((0.012, 0.012, R * 2.0), (-0.16, sd * R * 0.42, 0), (0, 0, 0)) for sd in (-1, 1)], s.gunmetal, g2); [tag(panel(Face((-0.30, sd * R * 0.42 + 0.02, -R * 0.82), (-0.16, sd * R * 0.42, -R * 0.82), (-0.16, sd * R * 0.42, R * 0.82), (-0.30, sd * R * 0.42 + 0.02, R * 0.82)), s.cobalt if sd > 0 else s.enamel2, g2, t=0.010, rivets=0.12, tint=0.44) and g2) for sd in (-1, 1)]
    for sd in (-1, 1): bars([((0.10, sd * R * 0.9, -R * 0.4), (0.26, sd * R * 0.75, -R - 0.06), 0.022, 0.022), ((-0.08, sd * R * 0.9, -R * 0.4), (-0.12, sd * R * 0.75, -R - 0.06), 0.022, 0.022)], s.gunmetal, g2)
    box((0.26, 0.18, 0.14), (0.16, 0, -0.02), s.enamel2, g2, bevel=0.008, taper=(0.9, 0.85)); [cyl(0.016, 0.05, (0.08 + i * 0.05, sd * 0.10, 0.03), burnt(), g2, 'Y', n=10, bevel=0) for i in range(4) for sd in (-1, 1)]; return g2
