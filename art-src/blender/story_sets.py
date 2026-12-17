"""Sets built for the story stills alone: the Gates, the harbour town, the canyon, the Comptroller's office, the chart table, and water that has got loose."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from story_kit import *
import story_kit as S, props_lib as P, props_authkit as A
from props_authkit import conc, guard, ladder, grp, slab, struts, truss, floods, cage, M, box, cyl, mesh as pmesh, RNG, U, D, ribbon, streak, lime, drip, weep, stencil, ragged, ball, rod
from rigs_kit import tube, bolts, simple
from gritkit import plate, dent, tag
import gritkit as gk

def keep(r, name):
    """Turn everything under r into one instanced collection."""
    import story_lib as L; rk.settle(r) if not any(o.get('set') for o in r.children_recursive) else A.finish(r); c = L.bake({name: r})[name]; bpy.context.scene.collection.children.unlink(c)
    for o in [r] + list(r.children_recursive): bpy.data.objects.remove(o)
    for m in bpy.data.materials: m['mine'] = 1
    return c

# ================================================================ the Gates. Local units; SG of them make a world unit... the wall stands 40 world units (80 m)
SG = 2.5; BAY = 9.0; GH = 16.0
def gconc(name='gconc', **kw): c = dict(target='#77746B', board=.075, stain=1.0, mineral=.75, rust=.30, crack=.25, joints=(1.5, .75), damp=0.0, flakes=.45, lift=.45); c.update(kw); return conc(name, **c)
def leafp(): return grit.paint('a_gleaf', '#4A5570', fail=.60, rust=.85, soot=.55, salt=0, fade=.25, bleach='#8A91A0', scale=.8)
def gate_leaf(g, z0, H=7.2, W=6.6, seed=0, lost=()):
    """Riveted steel leaf: skin plates, deep girders, strongbacks."""
    n, m = 8, 6; lp = leafp(); q = random.Random(seed)
    for i in range(n):
        for j in range(m):
            if (i, j) in lost: continue
            plate((W / n + .012, H / m + .012, .035), (-W / 2 + (i + .5) * W / n, -.05 - .010 * ((i + j) % 2), z0 + (j + .5) * H / m), lp if q.random() < .86 else M.rust2, g, rot=(90, 0, 0), amp=.012, rivets=.075, tint=q.uniform(.36, .62))
    for j in range(m + 1): z = z0 + j * H / m; box((W, .34, .045), (0, -.24, z), M.rust2, g, bevel=.004); box((W, .035, .15), (0, -.41, z), M.rust2, g, bevel=.004); gk.many([((.028, .30, H / m * .42), (x, -.22, z - .10), (0, 0, 0)) for x in np.linspace(-W / 2 + .2, W / 2 - .2, 17)], M.rust2, g)
    gk.many([((.09, .26, H), (x, -.22, z0 + H / 2), (0, 0, 0)) for x in (-W / 2 + .05, -W / 4, 0, W / 4, W / 2 - .05)], M.gunmetal, g, .004)
def bay(kind='shut', seed=1, number='7', lamps_on=True, lost=(), top=True):
    """One bay: half a pier either side, the gate below, the curtain wall with its inspection galleries above."""
    RNG.seed(seed); r = K.root('bay'); cm = gconc(); c2 = gconc('gconc2', target='#6C6A62', stain=.9, mineral=.4); B = BAY / 2
    prof = [(0, -3.6), (1.2, -3.35), (1.25, -3.0), (7.9, -2.35), (8.0, -2.75), (8.5, -2.75), (8.6, -2.1), (12.6, -1.75), (12.7, -2.05), (13.1, -2.05), (13.2, -1.5), (GH + .6, -1.35)]
    for s in (-1, 1):
        nz_ = 70; zs = np.unique(np.concatenate([np.linspace(0, GH + .6, nz_), [p[0] for p in prof]])); ys = np.interp(zs, [p[0] for p in prof], [p[1] for p in prof]); xs = np.linspace(B - 1.15, B, 9) * s; v = []; f = []                       # pier: subdivided so it can be bruised
        for z, y in zip(zs, ys):
            v += [(xs[0], .6, z)] + [(x, y, z) for x in xs]
        m_ = len(xs) + 1; f = [(i * m_ + j, i * m_ + j + 1, (i + 1) * m_ + j + 1, (i + 1) * m_ + j) for i in range(len(zs) - 1) for j in range(m_ - 1)]; o = pmesh(v, f if s > 0 else [q[::-1] for q in f], cm, r); dent(o, .030, 1.1, 0, seed)
        ladder(r, (s * (B - .5), -3.42, 1.2), (s * (B - .5), -2.45, 7.9), .10, hoops=True); guard(r, [(s * (B - 1.15), -2.70, 8.5), (s * B, -2.70, 8.5)], .20, every=.28); guard(r, [(s * (B - 1.15), -2.02, 13.1), (s * B, -2.02, 13.1)], .20, every=.28); rod([(s * (B - .86), np.interp(z, zs, ys) - .03, z) for z in np.linspace(.3, GH, 24)], .022, M.gunmetal, r); rod([(s * (B - .80), np.interp(z, zs, ys) - .02, z) for z in np.linspace(.3, GH, 24)], .012, M.rubber, r)
        lime(r, [(s * (B - .45), -2.80, 8.1), (s * (B - .42), -2.60, 6.2), (s * (B - .5), -2.80, 4.2)], .25, .9, dens=.8); drip(r, [(s * (B - .9), -2.08, 12.7), (s * (B - .9), -1.9, 11), (s * (B - .88), -2.0, 9)], .2, .7, dens=.8)
    W = BAY - 2.3
    def lift(z0, z1, y, m): o = box((W + .02, .5, z1 - z0), (0, y + .25, (z0 + z1) / 2), m, r, bevel=.008); dent(o, .018, 1.6, 14, RNG.random() * 20)
    lift(8.0, 10.2, -.95, cm); lift(10.25, 12.6, -.70, c2); lift(12.9, GH + .2, -.45, cm); slab(r, (W, .55, .16), (0, -1.05, 10.22), c2, cuts=10); slab(r, (W, .75, .22), (0, -.95, 12.75), c2, cuts=10); slab(r, (W + .1, 1.1, .34), (0, -1.15, 8.02), c2, cuts=10)
    guard(r, [(-W / 2, -1.62, 8.2), (W / 2, -1.62, 8.2)], .20, every=.30, gone=.1); guard(r, [(-W / 2, -1.28, 12.86), (W / 2, -1.28, 12.86)], .20, every=.30)
    for i in range(9):                                                          # gallery slits, a few still lit
        x = -W / 2 + (i + .5) * W / 9; box((.30, .10, .62), (x, -.72 - .02, 11.5), M.gap, r, bevel=0); slab(r, (.40, .08, .05), (x, -.78, 11.17), c2, cuts=1); slab(r, (.42, .10, .05), (x, -.79, 11.86), c2, cuts=1)
        if lamps_on and RNG.random() < .4: box((.24, .02, .5), (x, -.775, 11.5), A.alamp(), r, bevel=0)
        lime(r, [(x + U(-.1, .1), -.98, 10.15), (x + U(-.2, .2), -.99, U(8.4, 9.2))], .10, U(.3, .7), dens=U(.5, .9)) if RNG.random() < .75 else drip(r, [(x, -.98, 10.15), (x, -.99, 8.3)], .1, .6)
        drip(r, [(x, -.725, 11.15), (x, -.73, 10.35)], .16, .30, dens=.8)
    for i in range(4): x = U(-W / 2 + .3, W / 2 - .3); lime(r, [(x, -.475, GH), (x + U(-.2, .2), -.48, U(13.2, 14.6))], .15, U(.4, .9), dens=.8)
    # the mouth: a dark slot, guides, the leaf
    box((W + .4, .1, 8.6), (0, .58, 4.2), M.gap, r, bevel=0); [box((.16, .9, 7.9), (s * (W / 2 - .06), -.2, 3.95), M.gunmetal, r, bevel=.006) for s in (-1, 1)]
    z0 = {'shut': .25, 'open': 6.2, 'ajar': 1.5}.get(kind, .25); 
    if kind != 'none': gate_leaf(r, z0, seed=seed, lost=lost)
    if kind == 'shut': o = stencil(number, 1.7, (0, -.10, 4.7), M.mark, r, rot=(90, 0, 0), bold=.03)
    for i in range(5): slab(r, (W + .3, .62, .30), (0, -.95 - i * .58, .42 - i * .10), c2, cuts=10, amp=.02)                                              # apron
    if top:          # parapet, hoist house, gantry, lamps
        for i in range(6): slab(r, (BAY / 6 - .02, .20, .52), (-B + (i + .5) * BAY / 6, -1.42, GH + .84), cm, cuts=4, amp=.010) if RNG.random() < .93 else ragged(r, (-B + i * BAY / 6, -1.42), (-B + (i + 1) * BAY / 6, -1.42), GH + .58, .04, .30, .16, c2)
        slab(r, (BAY, 2.6, .25), (0, -.15, GH + .48), c2, cuts=8); h = grp(r, (0, .25, GH + .6)); A.slab(h, (3.4, 1.3, 1.5), (0, 0, .75), c2, cuts=6); A.ribbed(h, 3.7, 1.6, (0, 0, 1.58), A.zinc(), rot=(0, 0, 0)); [A.window(h, (x, -.66, .9), .36, .30, lamps_on and i == 1) for i, x in enumerate((-1.2, -.4, .4, 1.2))]
        [cyl(.20, .10, (s * 1.2, -.75, 1.25), M.oxide, h, 'X', n=24) for s in (-1, 1)]; [rod([(s * 1.2, -.95, GH + 1.85), (s * 1.2, -.80, z0 + 7.2)], .018, M.gunmetal, r) for s in (-1, 1)]
        A.mastlight(r, (-B + .4, -1.1, GH + .6), 1.5, lamps_on); floods(r, (2.6, -1.35, GH + 1.1), 2, 0, lamps_on, .9)
    return r
def gates(n0, n1, loc, rot=0, kinds=None, seed=3, lamps_on=True, scale=1.0):
    """A run of bays n0..n1 along local +X. kinds: {index: collection} replaces single bays. Returns a function from local (bay units) to world."""
    V = [keep(bay('shut', 11 + i, str((4, 7, 2)[i]), lamps_on), f'bay{i}{lamps_on}') for i in range(3)]; sg = SG * scale; M_ = Matrix.Translation(loc) @ Matrix.Rotation(math.radians(rot), 4, 'Z') @ Matrix.Scale(sg, 4)
    for i in range(n0, n1):
        c = (kinds or {}).get(i, V[(i * 7 + seed) % 3])
        if c: e = inst(c); e.matrix_world = M_ @ Matrix.Translation((i * BAY, 0, 0))
    return lambda x, y, z: M_ @ Vector((x, y, z))
def crack_line(p, q, seed=1, rough=.16, n=90):
    """Fractal path between two points on a wall (x, z)."""
    r = np.random.default_rng(seed); t = np.linspace(0, 1, n); d = np.zeros(n); a = rough
    for o in range(6): k_ = 2 ** (o + 1); d += a * np.interp(t * k_, np.arange(k_ + 1), r.normal(0, 1, k_ + 1)); a *= .55
    d *= np.sin(np.pi * t) ** .4; u = np.array([q[1] - p[1], p[0] - q[0]], float); u /= np.hypot(*u); L = np.hypot(q[0] - p[0], q[1] - p[1]); return np.stack([p[0] + (q[0] - p[0]) * t + u[0] * d * L * .35, p[1] + (q[1] - p[1]) * t + u[1] * d * L * .35], 1)

# ================================================================ loose water
def foam_mat(name='spray', c=(.80, .83, .84), trans=.35):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = .35; b.inputs['Subsurface Weight'].default_value = 0; b.inputs['Transmission Weight'].default_value = trans; b.inputs['IOR'].default_value = 1.2; m['mine'] = 1; return m
def drops(P_, R_, m=None, name='drops'):
    """A cloud of real droplets."""
    P_ = np.asarray(P_, np.float32); R_ = np.broadcast_to(np.asarray(R_, np.float32), len(P_)); c = bpy.data.pointclouds.new(name); c.resize(len(P_)); c.attributes['position'].data.foreach_set('vector', P_.ravel()); a = c.attributes.get('radius') or c.attributes.new('radius', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.ascontiguousarray(R_)); c.materials.append(m or foam_mat()); o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); return o
def curl(p, s, seed=0):
    """Cheap swirling offset for points: three decorrelated noises."""
    x, y, z = p[:, 0] * s, p[:, 1] * s, p[:, 2] * s; return np.stack([noise(y + z * .7, z - x * .3 + 5, seed), noise(z + x * .7, x - y * .3 + 9, seed + 1), noise(x + y * .7, y - z * .3 + 2, seed + 2)], 1)
def jet(n, src, vel, T, spread=.10, turb=.5, g=4.9, seed=1, size=(.012, .05), floor=None, scale=1.0, splash=.35, pw=1.3, clump=2.0):
    """Ballistic water thrown from a mouth. src(rng, n) -> start points. vel: mean velocity (units/s). T: longest age (s). g in units/s2.
    Water leaves as ropes and breaks into ever finer spray; where it lands it bursts again. Returns points, radii."""
    r = np.random.default_rng(seed); p0 = src(r, n); v = np.array(vel, float) * (1 + spread * r.normal(0, .5, (n, 1))); hold = curl(p0, clump, seed) * turb * 1.5; v = v + hold + r.normal(0, spread * np.linalg.norm(vel) * .22, (n, 3)); t = T * r.random(n) ** (1 / pw); p = p0 + v * t[:, None]; p[:, 2] -= .5 * g * t * t; e = curl(p, .55 * clump, seed + 7) * (turb * t[:, None]) + curl(p, 2.1 * clump, seed + 9) * (turb * .45 * t[:, None]); p = p + e
    R_ = size[0] + (size[1] - size[0]) * r.random(n) ** 4 * np.clip(1.25 - t / T, .15, 1); 
    if floor is not None:
        z = floor(p[:, 0], p[:, 1]) if callable(floor) else np.full(n, float(floor)); hit = p[:, 2] < z; b = hit & (r.random(n) < splash); k_ = int(b.sum()); dz = np.abs(r.normal(0, 1, k_)) ** 1.4 * (z[b] - p[b, 2]) * .30; p[b, 2] = z[b] + dz; p[b, :2] += r.normal(0, 1, (k_, 2)) * (dz[:, None] * .5 + .05); ok = ~hit | b; p, R_ = p[ok], R_[ok]
    return p, R_ * scale
def spout(o, u, v, w, n=4e6, **kw):
    """White water leaving a mouth (story_spray makes it). o: middle of the mouth's foot, u: half its width, v: its height, w: velocity. All world units."""
    J.setdefault('spray', dict(jets=[]))['jets'].append(dict(o=[float(x) for x in o], u=[float(x) for x in u], v=[float(x) for x in v], w=[float(x) for x in w], n=n, **kw)); return J['spray']
def mist(p, r, k=1.0, c=None, add=None, f=None):
    """A bank of spray or smoke (story_film draws it). c: share of the sky's light it returns, add: light from lamps."""
    J.setdefault('mist', []).append(dict(p=list(p), r=list(r) if hasattr(r, '__len__') else [r] * 3, k=k, c=c, add=add, f=f))
def sheet_water(pts, w0, w1, name='fall', seed=1, depth=.12, n=60, ragged_=.5, white=.5):
    """A falling curtain: pts = path of its middle (x, y, z), widths from lip to foot."""
    P_ = np.array(rk.smooth([tuple(p) for p in pts], 14)); m = len(P_); v, fo = [], []; d = np.gradient(P_, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); side = np.array([1.0, 0, 0])
    for i in range(m):
        t = i / (m - 1); u = np.linspace(-1, 1, n); w = w0 + (w1 - w0) * t; rib = noise(u * 5 * w, np.full(n, t * 1.3 + seed), seed) + .6 * noise(u * 14 * w, np.full(n, t * 2.2 + seed), seed + 1) + .3 * noise(u * 40 * w, np.full(n, t * 6 + seed), seed + 2); x = P_[i, 0] + u * w / 2 * (1 + .12 * ragged_ * noise(u * 0 + t * 5, np.full(n, float(seed)), 4)); out = -depth * (1 - u * u) ** .5 * (.4 + .6 * rib); v.append(np.stack([x, P_[i, 1] + out, np.full(n, P_[i, 2])], 1)); fo.append(np.clip(white + .5 * rib * (.4 + t) - .5 * np.abs(u) ** 6, 0, 1))
    return mesh(np.concatenate(v), gridfaces(m, n), fall_mat(), dict(foam=np.concatenate(fo)), name=name)
def fall_mat(name='fall'):
    if name in bpy.data.materials: return bpy.data.materials[name]
    g = nodes(name); O = g.new('NewGeometry').outputs['Position']; f = g.new('Attribute', attribute_name='foam').outputs['Fac']; n = g.noise(g.new('VectorMath', O, (7, 7, .9), operation='MULTIPLY').outputs[0], 1.0, 8, .7); a = g.ramp(g.math('ADD', f, g.math('MULTIPLY', g.math('SUBTRACT', n, .5), 1.5)), .25, .8); g.put(g.bsdf.inputs['Base Color'], g.mix(a, srgb('#7C8480'), srgb('#E4E8E6'))); g.put(g.bsdf.inputs['Alpha'], a); g.bsdf.inputs['Roughness'].default_value = .3; b = g.new('Bump'); b.inputs['Distance'].default_value = .05; g.put(b.inputs['Height'], n); g.put(g.bsdf.inputs['Normal'], b.outputs[0]); g.m['mine'] = 1; return g.m

# ================================================================ rock
def rock_mat(name='cliff', a='#7A6650', b='#4E4034', band=1.6, pale='#A3937A'):
    if name in bpy.data.materials: return bpy.data.materials[name]
    g = nodes(name); O = g.new('NewGeometry').outputs['Position']; n0, n1, n2 = g.noise(O, .08, 6, .65), g.noise(O, .9, 9, .72), g.noise(O, 9, 6, .75); z = g.new('SeparateXYZ', O).outputs[2]; s = g.math('ADD', g.math('MULTIPLY', z, band), g.math('MULTIPLY', n0, 7.0)); w = g.noise(g.new('CombineXYZ', g.math('MULTIPLY', n1, .4), 0.0, s).outputs[0], 1.0, 5, .65); col = g.mix(g.ramp(w, .34, .62), srgb(b), srgb(a)); col = g.mix(g.math('MULTIPLY', g.ramp(w, .60, .68), .7), col, srgb(pale)); col = g.mix(g.math('MULTIPLY', g.ramp(n2, .5, .75), .5), col, tuple(c * .4 for c in srgb(b)[:3]) + (1,)); up = g.ramp(g.new('SeparateXYZ', g.new('NewGeometry').outputs['Normal']).outputs[2], .55, .85); col = g.mix(g.math('MULTIPLY', up, .75), col, srgb('#9C8A6E')); g.put(g.bsdf.inputs['Base Color'], col); g.bsdf.inputs['Roughness'].default_value = .96; bp = g.new('Bump'); bp.inputs['Distance'].default_value = .16; bp.inputs['Strength'].default_value = 1.0; g.put(bp.inputs['Height'], g.math('ADD', g.math('MULTIPLY', n1, 1.6), g.math('ADD', g.math('MULTIPLY', n2, .25), g.math('MULTIPLY', w, .8)))); g.put(g.bsdf.inputs['Normal'], bp.outputs[0]); g.m['mine'] = 1; return g.m
def terraces(h, step, sharp=.75):
    """Turn a smooth height into ledges and risers."""
    q = h / step; i = np.floor(q); f = q - i; return (i + sst(sharp * .5, 1 - sharp * .12, f)) * step

# ================================================================ harbour town of forty-one years ago
def plaster(name, c): return P.M('pl_' + name, c, raw=True, rust=0, streak=.6, streak_color='#3A332B', var=.3, plates=None, rough=.95, wear=.3, grime=.8, dust=.1, crust=0, fade=.2) if False else grit.paint('pl_' + name, c, fail=.18, rust=0.0, soot=.75, salt=0, rough=.95, under='#6B5C4A', fade=.2, dent=.4)
def townhouse(i, w=2.6, d=2.6, floors=3, c='#A39A86', roof='#4A4745'):
    """Narrow quayside house: sash windows with sills, a door, a shopfront, slate roof, chimney pots."""
    RNG.seed(200 + i); r = K.root('th'); h = 1.45 * floors + .2; pm = plaster(c[1:], c); tr = M.wood; sl = grit.paint('slate', roof, fail=0, rust=0, soot=.7, salt=0, rough=.8, fade=.3); o = box((w, d, h), (0, 0, h / 2), pm, r, bevel=.006); dent(o, .02, 1.2, 10, i); n = 3 if w > 2.3 else 2
    for f in range(floors):
        for j in range(n):
            x = -w / 2 + (j + .5) * w / n; z = .85 + f * 1.45
            if f == 0 and j == 0: box((.44, .06, 1.05), (x, -d / 2 - .01, .52), tr, r, bevel=.004); box((.60, .08, .08), (x, -d / 2 - .03, 1.10), pm, r); continue
            box((.40, .05, .66), (x, -d / 2 + .005, z), M.gap, r, bevel=0); box((.36, .02, .62), (x, -d / 2 - .012, z), gk.M.glass, r, bevel=0); gk.many([((.40, .03, .035), (x, -d / 2 - .025, z + q), (0, 0, 0)) for q in (-.32, 0, .32)] + [((.03, .03, .66), (x + q, -d / 2 - .025, z), (0, 0, 0)) for q in (-.185, 0, .185)], M.cream, r); box((.50, .10, .04), (x, -d / 2 - .05, z - .36), pm, r, bevel=.004)
            if RNG.random() < .35: [box((.18, .02, .64), (x + s * .30, -d / 2 - .025, z), (M.teal, M.rust2, M.cream)[i % 3], r, bevel=.003) for s in (-1, 1)]
    rise = U(.7, 1.1); v = [(-w / 2 - .1, -d / 2 - .12, h), (w / 2 + .1, -d / 2 - .12, h), (w / 2 + .1, d / 2, h), (-w / 2 - .1, d / 2, h), (-w / 2 - .1, 0, h + rise), (w / 2 + .1, 0, h + rise)]; pmesh(v, [(0, 1, 5, 4), (2, 3, 4, 5)], sl, r); pmesh([(-w / 2, -d / 2, h), (-w / 2, d / 2, h), (-w / 2, 0, h + rise), (w / 2, -d / 2, h), (w / 2, 0, h + rise), (w / 2, d / 2, h)], [(0, 1, 2), (3, 4, 5)], pm, r); gk.many([((w + .2, .02, .012), (0, -d / 2 * (1 - q) - .1 * (1 - q), h + rise * q + .012), (0, 0, 0)) for q in np.linspace(.05, .95, 11)], sl, r)
    box((.34, .40, .9), (w / 2 - .25, .1, h + rise * .8), pm, r, bevel=.004); [cyl(.05, .2, (w / 2 - .25, .1 + q, h + rise * .8 + .54), M.rust2, r, n=10) for q in (-.1, .1)]; rod([(-w / 2 - .02, -d / 2 - .05, h), (-w / 2 - .02, -d / 2 - .05, .1)], .022, M.gunmetal, r); box((w + .15, .07, .06), (0, -d / 2 - .14, h - .02), M.gunmetal, r, bevel=.004); return r
def quay_mat():
    """Dressed stone, green-black and weeping below the line where the sea used to be."""
    if 'quay' in bpy.data.materials: return bpy.data.materials['quay']
    g = nodes('quay'); O = g.new('TexCoord').outputs['Object']; p = g.new('SeparateXYZ', O).outputs; mul, add = (lambda a, b: g.math('MULTIPLY', a, b)), (lambda a, b: g.math('ADD', a, b)); row = g.math('DIVIDE', p[2], .30); ri = g.math('FLOOR', row); cx = add(g.math('DIVIDE', p[0], .72), mul(ri, .5)); wn = g.new('TexWhiteNoise', noise_dimensions='2D'); g.put(wn.inputs[0], g.new('CombineXYZ', ri, g.math('FLOOR', cx), 0.0).outputs[0]); e = lambda v, w: g.ramp(g.math('ABSOLUTE', g.math('SUBTRACT', g.math('FRACT', v), .5)), .5 - w * 2, .5 - w * .6); j = g.math('MAXIMUM', e(row, .035), e(cx, .016)); n1, n2, n3 = g.noise(O, 1.1, 8, .7), g.noise(O, 7, 8, .75), g.noise(O, 40, 4, .7); t = add(.62, mul(wn.outputs[0], .55)); col = g.mix(1.0, g.mix(g.ramp(n1, .35, .65), srgb('#6F6A5F'), srgb('#8A8274')), g.new('CombineColor', t, t, t).outputs[0], 'MULTIPLY'); col = g.mix(mul(g.ramp(n2, .5, .7), .5), col, srgb('#3F3A33')); tide = g.ramp(add(p[2], mul(g.math('SUBTRACT', n1, .5), .9)), 2.75, 2.35); weed = g.mix(g.ramp(n2, .35, .65), srgb('#10140E'), srgb('#2C3320')); col = g.mix(mul(tide, g.ramp(n2, .2, .5, .75, 1)), col, weed); bar = g.ramp(n3, .52, .60); col = g.mix(mul(mul(bar, g.ramp(add(p[2], n1), 2.2, 2.9)), mul(tide, .7)), col, srgb('#A8A290')); col = g.mix(mul(j, .85), col, srgb('#171512')); g.put(g.bsdf.inputs['Base Color'], col); g.put(g.bsdf.inputs['Roughness'], g.math('SUBTRACT', .92, mul(tide, mul(g.ramp(n2, .4, .6), .62)))); b = g.new('Bump'); b.inputs['Distance'].default_value = .03; g.put(b.inputs['Height'], g.math('SUBTRACT', add(mul(n2, .6), mul(n3, .25)), mul(j, 1.2))); g.put(g.bsdf.inputs['Normal'], b.outputs[0]); g.m['mine'] = 1; return g.m

# ================================================================ things that stand about in many scenes
def crowd(places, names=('hood', 'cap', 'shawl', 'walker', 'child', 'mechanic'), seed=1, bed=None, z=0.0):
    """places: (x, y, heading[, name]). Everyone a little different in height."""
    q = random.Random(seed); o = []; last = None
    for p in places:
        n = p[3] if len(p) > 3 else q.choice([m for m in names if m != last]); last = n; o.append(put('p_' + n, (p[0], p[1], (bed.z(p[0], p[1]) if bed else z) - .004), p[2], scale=q.uniform(.96, 1.05)))
    return o
def flame(h):
    """Where the painted flame of a placed model burns, in the world."""
    o = [o for o in COLS[h['fid'].replace(':', '__')]['hull'].objects if any(m and 'g_flame' in m.name for m in o.data.materials)][0]; i = [k_ for k_, m in enumerate(o.data.materials) if m and 'g_flame' in m.name][0]; f = [p for p in o.data.polygons if p.material_index == i]; return spot(h, tuple(sum((Vector(p.center) for p in f), Vector()) / len(f)))
def lantern(p, k=1.0, c=(1, .62, .28), r=.028, reach=6, watts=5, shadow=True):
    """Small flame in a glass: a hot point, its light, its halo."""
    glowdot(p, r, c, 60 * k); l = light('POINT', p, watts * k, c, .03); l.data.use_shadow = shadow; beam(p, None, c, .5 * k, reach=reach, size=.06); return l
def hand_lamp(p):
    """A storm lantern set down on the ground: tank, cage, cap and bail, thirty-six centimetres tall."""
    x, y, z = p; m = simple('lampiron', '#2A2622', rough=.5); cyl(.046, .036, (x, y, z + .018), m, None, n=24); cyl(.026, .016, (x, y, z + .042), m, None, n=20); cyl(.034, .014, (x, y, z + .134), m, None, n=24); cyl(.020, .026, (x, y, z + .150), m, None, n=20)
    [rod([(x + .038 * math.cos(a), y + .038 * math.sin(a), z + .036), (x + .042 * math.cos(a), y + .042 * math.sin(a), z + .085), (x + .032 * math.cos(a), y + .032 * math.sin(a), z + .132)], .0028, m, None) for a in (.4, 1.97, 3.54, 5.11)]; rod([(x + .042 * math.cos(t), y, z + .12 + .085 * math.sin(t)) for t in np.linspace(0, math.pi, 9)], .0024, m, None)
def floodlamp(p, look, k=1.0, watts=4000, c=(.80, .90, 1), spread=44, outer=13, reach=80, air=1.0, r=.16, dot=None): light('SPOT', p, watts * k, c, .12, look, angle=spread, blend=.6); beam(p, look, c, k * air, outer, 3, reach, size=.2); glowdot(p, r, c, dot or 60 * k)
def lit_string(a, b, n=9, sag=.5, c=(1, .62, .28), k=1.0, watts=1.2):
    wire(a, b, sag, .006)
    for i in range(1, n): t = i / n; p = Vector(a).lerp(Vector(b), t) - Vector((0, 0, sag * 4 * t * (1 - t) + .06)); glowdot(tuple(p), .022, c, 45 * k); (light('POINT', tuple(p), watts * k, c, .03) if i % 3 == 1 else None)
def reeds(bed, n, clumps, seed=1, h=(.35, .95), c='#4A4632'):
    """Stands of dead reed: thin bent blades, some with a seed head. clumps: (x, y, rx, ry)."""
    r = np.random.default_rng(seed); V, F, k_ = [], [], 0; m = simple('reed', c, rough=.9); per = n // len(clumps)
    for cx, cy, rx, ry in clumps:
        x, y = cx + r.normal(0, rx * .5, per), cy + r.normal(0, ry * .5, per); z = bed.at(x, y)[0]; H_ = r.uniform(*h, per); a = r.uniform(0, 6.28, per); b = r.uniform(.04, .40, per) * H_; w = r.uniform(.0035, .008, per); s_ = np.linspace(0, 1, 7)[None]
        px = x[:, None] + np.cos(a)[:, None] * b[:, None] * s_ ** 2.2; py = y[:, None] + np.sin(a)[:, None] * b[:, None] * s_ ** 2.2; pz = z[:, None] - .05 + H_[:, None] * (s_ - .12 * s_ ** 3 * (b / H_)[:, None] * 3); ww = w[:, None] * (1 - .85 * s_) ; ww = np.where((r.random(per) < .22)[:, None] & (s_ > .70) & (s_ < .95), w[:, None] * 2.6, ww); nx, ny = -np.sin(a)[:, None], np.cos(a)[:, None]; v = np.stack([np.stack([px - nx * ww, py - ny * ww, pz], -1), np.stack([px + nx * ww, py + ny * ww, pz], -1)], 2).reshape(-1, 3); i = np.arange(per)[:, None] * 14 + np.arange(6)[None] * 2 + k_; F.append(np.stack([i, i + 1, i + 3, i + 2], -1).reshape(-1, 4)); V.append(v); k_ += len(v)
    return mesh(np.concatenate(V), np.concatenate(F), m, name='reeds')
def image_mat(name, f, emit=0.0, rough=.85, alpha=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f); t.extension = 'EXTEND'; L_ = m.node_tree.links; b.inputs['Roughness'].default_value = rough; m['mine'] = 1
    if emit: L_.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit; b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Specular IOR Level'].default_value = 0
    else: L_.new(t.outputs[0], b.inputs['Base Color'])
    return m
def card(c, u, v, m, n=1):
    """Textured rectangle: centre, half-vectors."""
    c, u, v = Vector(c), Vector(u), Vector(v); o = mesh([tuple(c + u * a + v * b) for b in np.linspace(-1, 1, n + 1) for a in np.linspace(-1, 1, n + 1)], gridfaces(n + 1, n + 1), m, smooth=n > 1, name='card'); l = o.data.uv_layers.new(); w = np.array([(a, b) for b in np.linspace(0, 1, n + 1) for a in np.linspace(0, 1, n + 1)], np.float32); i = np.empty(len(o.data.loops), np.int32); o.data.loops.foreach_get('vertex_index', i); l.data.foreach_set('uv', w[i].ravel()); return o
_hb = {}
def skin_ray(h, p, d):
    """First hit on a placed model's hull: model-space start and direction -> model-space point, normal."""
    k_ = h['fid'].replace(':', '__')
    if k_ not in _hb:
        from mathutils.bvhtree import BVHTree; o = max(COLS[k_]['hull'].objects, key=lambda o: len(o.data.polygons)); me = o.data; co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); _hb[k_] = BVHTree.FromPolygons(co.reshape(-1, 3).tolist(), [tuple(q.vertices) for q in me.polygons])
    a, n, *_ = _hb[k_].ray_cast(Vector(p), Vector(d).normalized(), 60); return (a, n) if a else None
def portholes(h, us, z, side=1, lit=.6, r=.13, c=(1, .62, .28), k=14, seed=1):
    """Round windows let into a ship's plating, some with a lamp behind them."""
    q = random.Random(seed)
    for u in us:
        t = skin_ray(h, (u, side * 12, z), (0, -side, 0))
        if not t: continue
        p = Vector(spot(h, t[0])); n = (Matrix([list(v) for v in h['M']]).to_3x3() @ t[1]).normalized(); n = n if n.dot(Matrix([list(v) for v in h['M']]).to_3x3() @ Vector((0, side, 0))) > 0 else -n; R_ = n.to_track_quat('Z', 'Y'); on = q.random() < lit; g = emitter(tuple(a * q.uniform(.8, 1) for a in c), round(k * q.choice((.35, .7, 1, 1.5)), 1)) if on else simple('deadport', '#0B0D0E', rough=.08)
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=r * .20, major_segments=28, minor_segments=8, location=p + n * .02, rotation=R_.to_euler()); bpy.context.object.data.materials.append(M.rust2); bpy.ops.mesh.primitive_cylinder_add(radius=r * .92, depth=.02, vertices=24, location=p + n * .022, rotation=R_.to_euler()); bpy.context.object.data.materials.append(g)
def board(text, w, h, loc, rot=0, paint='#8E2A20', ground='#B9AE95', size=None, post=True):
    """Hand-lettered sheet-iron sign on two posts."""
    r = K.root('board'); r.location = loc; r.rotation_euler = (0, 0, math.radians(rot)); gm = grit.paint('sg' + ground[1:], ground, fail=.45, rust=.9, soot=.4, salt=0, fade=.2); o = box((w, .03, h), (0, 0, 0), gm, r, bevel=.004); dent(o, .02, 1.5, 14, 3)
    for i, t in enumerate(text.split('|')[::-1]): stencil(t, size or h * .42, (0, -.022, -h * .5 + h * (i + .5) / len(text.split('|'))), simple('sgp' + paint[1:], paint, rough=.8), r, rot=(90, 0, 0))
    if post: [rod([(s * w * .42, .03, h / 2 + .05), (s * w * .42, .03, -loc[2] - .1)], .022, M.rust2, r) for s in (-1, 1)]
    return r

# ================================================================ working on the wall's face
_bvh = {}
def wallray(W_, x, z, front=-14.0):
    """Where a straight look from the front meets the wall. W_: the function gates2 returned. Gives (world point, world normal) or None."""
    i = round(x / BAY); kd = W_.kind(i) if W_.n[0] <= i < W_.n[1] else None
    if not kd: return None
    if kd not in _bvh:
        from mathutils.bvhtree import BVHTree; o = max(use('g_' + kd)['hull'].objects, key=lambda o: len(o.data.polygons)); me = o.data; co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); _bvh[kd] = BVHTree.FromPolygons(co.reshape(-1, 3).tolist(), [tuple(p.vertices) for p in me.polygons])
    p, n, *_ = _bvh[kd].ray_cast(Vector((x - i * BAY, front, z)), Vector((0, 1, 0)), 22)
    if p is None: return None
    n = (W_.M.to_3x3() @ n).normalized(); f = (W_.M.to_3x3() @ Vector((0, -1, 0))).normalized(); return W_.M @ Vector((p.x + i * BAY, p.y, p.z)), (n if n.dot(f) > 0 else f)
def crack(W_, p, q, w=.10, seed=1, rough=.16, n=260, branches=5):
    """A black fissure drawn over everything it crosses. p, q: local (x, z). Returns its points (world) from p to q."""
    L_ = crack_line(p, q, seed, rough, n); r = np.random.default_rng(seed); out = []; m = simple('fissure', '#060606', rough=1)
    def ribbon_(L_, w0, taper):
        t = np.gradient(L_, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; N = np.stack([-t[:, 1], t[:, 0]], 1); k_ = len(L_); u = np.linspace(0, 1, k_); ww = w0 * (np.clip(1 - u, 0, 1) ** .6 if taper else np.sin(np.pi * np.clip(u, .02, .98)) ** .35) * (.55 + .9 * np.abs(noise(u * 37, u * 0 + seed, seed))) ; v, f, mid = [], [], []
        for i in range(k_):
            h = [wallray(W_, *(L_[i] + N[i] * ww[i] * s_)) for s_ in (-1, 0, 1)]
            if any(x is None for x in h): v += [None] * 3; mid.append(None); continue
            v += [tuple(x[0] + x[1] * .035) for x in h]; mid.append((h[1][0].copy(), h[1][1].copy()))
        f = [(3 * i + j, 3 * i + j + 1, 3 * i + j + 4, 3 * i + j + 3) for i in range(k_ - 1) for j in (0, 1) if v[3 * i] and v[3 * i + 3] and (Vector(v[3 * i + 1]) - Vector(v[3 * i + 4])).length < 4]; mesh([x or (0, 0, -50) for x in v], f, m, smooth=False, name='crack'); return mid
    out = ribbon_(L_, w, False)
    for b in range(branches): i = r.integers(int(n * .12), int(n * .88)); a = r.uniform(0, 6.28); ln = r.uniform(.6, 2.2); ribbon_(crack_line(tuple(L_[i]), (L_[i][0] + math.cos(a) * ln, L_[i][1] + math.sin(a) * ln), seed * 31 + b, .25, 70), w * .45, True)
    return out
def weep_mat(name='weeping'):
    if name in bpy.data.materials: return bpy.data.materials[name]
    g = nodes(name); u = g.new('Attribute', attribute_name='uvw').outputs['Vector']; O = g.new('NewGeometry').outputs['Position']; e = g.new('Attribute', attribute_name='edge').outputs['Fac']; n = g.noise(g.new('VectorMath', u, (9, .55, 1), operation='MULTIPLY').outputs[0], 1.0, 8, .68); n2 = g.noise(g.new('VectorMath', u, (40, 2.0, 1), operation='MULTIPLY').outputs[0], 1.0, 5, .7); wh = g.ramp(g.math('ADD', g.math('ADD', g.math('MULTIPLY', n, .9), g.math('MULTIPLY', n2, .45)), g.math('MULTIPLY', e, .5)), .86, 1.10); g.put(g.bsdf.inputs['Base Color'], g.mix(wh, srgb('#15181A'), srgb('#DDE3E2'))); a = g.ramp(g.math('ADD', g.math('MULTIPLY', n, .8), g.math('MULTIPLY', e, .85)), .55, .95); g.put(g.bsdf.inputs['Alpha'], g.math('MAXIMUM', g.math('MULTIPLY', a, .80), wh)); g.put(g.bsdf.inputs['Roughness'], g.math('ADD', .16, g.math('MULTIPLY', wh, .4))); g.m['mine'] = 1; return g.m
def weep_sheet(W_, x, z, w, z1=0.2, seed=1, spread=.35, nu=14, dz=.14, strength=1.0):
    """Water running down the face from (x, z), clinging, jumping off every ledge. Returns the landing points."""
    r = np.random.default_rng(seed); zs = np.arange(z, z1, -dz); v, ed, uv, ok, land = [], [], [], [], []; last = None
    for i, zz in enumerate(zs):
        wz = w * (1 + spread * (z - zz) / max(z, 1)); cx = x + .25 * float(noise(np.array(zz * .5), np.array(seed * 1.0), seed)); row = []
        for j in range(nu):
            u = j / (nu - 1) * 2 - 1; h = wallray(W_, cx + u * wz, zz)
            row.append(h[0] + h[1] * .05 if h else None); ed.append(strength * (1 - abs(u) ** 2.5) * min(1.0, i / 3 + .3)); uv.append((cx + u * wz, zz, seed * 3.1))
        v += row; c = row[nu // 2]
        if c is not None and last is not None and (c - last).length > .9 and (c - last).length < 14 and zz < z - dz * 2: land.append(c)
        last = c
    f = []
    for i in range(len(zs) - 1):
        for j in range(nu - 1): q = [i * nu + j, i * nu + j + 1, (i + 1) * nu + j + 1, (i + 1) * nu + j]; (f.append(q) if all(v[k_] is not None for k_ in q) else None)
    if not f: return []
    o = mesh([tuple(p) if p is not None else (0, 0, -50) for p in v], f, weep_mat(), dict(edge=np.array(ed)), name='weep'); t = o.data.attributes.new('uvw', 'FLOAT_VECTOR', 'POINT'); t.data.foreach_set('vector', np.array(uv, np.float32).ravel()); o.visible_shadow = False; return land + ([last] if last is not None else [])
def arc(p, q, seed=1, r=.012, c=(.62, .78, 1), k=900, rough=.22, forks=3):
    """An electric arc."""
    g = np.random.default_rng(seed); n = 65; P_ = np.linspace(p, q, n); L_ = float(np.linalg.norm(np.subtract(q, p))); d = np.zeros((n, 3)); t = np.linspace(0, 1, n); a = rough
    for o in range(6): k_ = 2 ** (o + 1); d += a * np.stack([np.interp(t * k_, np.arange(k_ + 1), g.normal(0, 1, k_ + 1)) for _ in range(3)], 1); a *= .55
    P_ = P_ + d * (np.sin(np.pi * t) ** .5)[:, None] * L_ * .4; o = tube([tuple(x) for x in P_], r, emitter(c, k), None); o.visible_shadow = False
    for i in range(forks): j = g.integers(8, n - 8); arc(tuple(P_[j]), tuple(P_[j] + g.normal(0, 1, 3) * L_ * .25), seed * 7 + i, r * .5, c, k * .6, rough, 0)
    return P_
def sparks(p, n=160, v=3.2, seed=1, up=1.2, c=(1, .62, .25), k=160, T=.9, r=.0045, floor=0.0):
    """Glowing metal thrown from a point, each grain drawn as the streak the shutter saw."""
    g = np.random.default_rng(seed); cu = bpy.data.curves.new('sparks', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 0
    for i in range(n):
        d = g.normal(0, 1, 3); d[2] = abs(d[2]) * up; d = d / np.linalg.norm(d) * v * g.lognormal(-.2, .5); t0 = g.random() * T; s_ = np.linspace(t0, t0 + g.uniform(.03, .11), 7); P_ = np.array(p) + d * s_[:, None]; P_[:, 2] -= 2.45 * s_ ** 2
        if P_[:, 2].min() < floor: continue
        q = cu.splines.new('POLY'); q.points.add(6); q.points.foreach_set('co', np.concatenate([P_, np.ones((7, 1))], 1).astype(np.float32).ravel())
    cu.materials.append(emitter(c, k)); o = bpy.data.objects.new('sparks', cu); bpy.context.scene.collection.objects.link(o); o.visible_shadow = False; return o

# ================================================================ the store of sets
TH = [('#A39A86', '#4A4745', 3, 2.5), ('#8C7F6E', '#5A4238', 3, 2.2), ('#8F9690', '#45474A', 4, 2.4), ('#9A7B62', '#4B4744', 2, 3.0), ('#B1A58F', '#54433A', 3, 2.7), ('#77827F', '#3F4244', 3, 2.1)]
SETS = {**{f'g_shut{i}': (lambda i=i: bay('shut', 11 + i, str((4, 7, 2)[i]))) for i in range(3)}, 'g_open': lambda: bay('open', 21, '6'), 'g_ajar': lambda: bay('ajar', 22, '3', lost=((2, 1), (3, 1), (5, 3))), 'g_none': lambda: bay('none', 23, '4'), 'g_torn': lambda: bay('ajar', 24, '5', lost=[(i, j) for i in range(2, 8) for j in range(0, 5) if (i * 3 + j * 5) % 4]), **{f'th{i}': (lambda i=i: townhouse(i, TH[i][3], 2.6, TH[i][2], *TH[i][:2])) for i in range(6)}}
def gates2(n0, n1, loc, rot=0, kinds=None, seed=3, scale=1.0):
    """A run of stored bays along the wall's own +X. kinds: {index: 'open' | 'ajar' | 'none' | 'torn' | None}. Returns local (bay-metres) -> world."""
    M_ = Matrix.Translation(loc) @ Matrix.Rotation(math.radians(rot), 4, 'Z') @ Matrix.Scale(SG * scale, 4)
    for i in range(n0, n1):
        k_ = (kinds or {}).get(i, 'shut%d' % ((i * 7 + seed) % 3))
        if k_: e = inst(use('g_' + k_)['hull']); e.matrix_world = M_ @ Matrix.Translation((i * BAY, 0, 0))
    W_ = lambda x, y, z: M_ @ Vector((x, y, z)); W_.M, W_.n, W_.kind = M_, (n0, n1), lambda i: (kinds or {}).get(i, 'shut%d' % ((i * 7 + seed) % 3)); return W_
if __name__ == '__main__':
    import story_lib as L; a = K.args()
    for i in [x for x in SETS if x in a or 'all' in a]:
        if os.path.exists(f'{L.LIB}/{i}.blend') and '--force' not in a: continue
        t = time.time(); K.reset(8); K._catcher = None; r = SETS[i](); c = keep(r, i); bpy.context.scene.collection.children.link(c); L.write(i, {i: c}); print('SET', i, f'{time.time() - t:.0f} s', flush=True)
