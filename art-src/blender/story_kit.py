"""Set building for the EBBFALL story stills: real scale (one unit is two metres), a real sky for light, sets and machines from story_lib, ground and water made
for the lens that looks at them. Blender only renders the set over nothing; story_film.py adds sky, haze, beams and the print.

Convention: the camera looks roughly along +Y, +X is screen right. The bottom 18 % of every frame is kept quiet for the caption strip.
"""
import bpy, math, os, sys, json, random, hashlib, subprocess, time
import numpy as np
from mathutils import Vector, Matrix, Euler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ebbkit as K
from ebbkit import srgb
import rigs_kit as rk, gritkit as gk, grit
WORK = os.path.join(K.ROOT, '.work/film'); LIB = WORK + '/lib'; RAW = WORK + '/raw'; PY = WORK + '/venv/bin/python'; FILM = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'story_film.py')
OPT = dict(scale=1.0, samples=96, detail=1.0); PANELS = {}; J = {}; COLS = {}; GAIN = 10.0; D2 = math.radians
def panel(f): PANELS[f.__name__] = f; return f

# ---------------------------------------------------------------- stage
def stage(pid, sky, air=None, grade=None, sun=1.0, skylight=1.0, size=(3840, 2160), bounces=6, **extra):
    """Empty set under a sky. sky: see story_sky. air: haze for story_film. sun, skylight: how far the lamps depart from the real sky."""
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; J.clear(); COLS.clear(); _bl.clear(); sky = dict(sky); sky.update(sun=tuple(map(float, os.environ['SUN'].split(',')))) if 'SUN' in os.environ else None; pid += os.environ.get('TAG', ''); sky.setdefault('gain', 1.0); sky['gain'] *= GAIN; random.seed(pid); rk.RNG.seed(sum(map(ord, pid))); J.update(dict(dict(id=pid, sky=sky, air=dict(dict(b0=.004, H=4.0, b1=.0002), **(air or {})), grade=grade or {}, beams=[], streaks=[]), **extra))
    s.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices()
    for d in p.devices: d.use = d.type != 'CPU'
    c = s.cycles; c.device = 'GPU'; c.samples = OPT['samples']; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_denoising = True; c.denoising_use_gpu = True; c.max_bounces = bounces; c.transparent_max_bounces = 24; c.sample_clamp_indirect = 8; c.caustics_reflective = c.caustics_refractive = False; c.blur_glossy = .5
    s.render.film_transparent = True; s.view_settings.view_transform = 'Standard'; s.render.resolution_x, s.render.resolution_y = (round(a * OPT['scale']) for a in size); s.render.resolution_percentage = 100; s.render.use_persistent_data = False
    h = hashlib.md5((json.dumps(sky, sort_keys=True, default=str) + str(os.path.getmtime(os.path.join(os.path.dirname(__file__), 'story_sky.py')))).encode()).hexdigest()[:12]; f = f'{WORK}/sky/{h}.exr'; os.makedirs(WORK + '/sky', exist_ok=True)
    if not os.path.exists(f): json.dump(sky, open(f + '.spec', 'w')); subprocess.run([PY, FILM, 'pano', f + '.spec', f], check=True)
    q = json.load(open(f + '.json')); J['sunDir'] = q['sun']; w = bpy.data.worlds.new('W'); s.world = w; w.use_nodes = True; n = w.node_tree; e = n.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(f); bg = n.nodes['Background']; n.links.new(e.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = skylight
    w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 1024; L = np.array(q['light']); e = float(L.max())
    if sun > 0 and e > 1e-5: l = bpy.data.lights.new('Sun', 'SUN'); l.energy = e * sun; l.color = tuple(L / e); l.angle = math.radians(.9); o = bpy.data.objects.new('Sun', l); s.collection.objects.link(o); d = Vector(q['sun']); o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    return s
def camera(loc, look, lens=35, roll=0, shift=(0, 0), fstop=0, focus=None, near=.05):
    c = bpy.data.cameras.new('Cam'); c.lens = lens; c.clip_end = 80000; c.clip_start = near; c.shift_x, c.shift_y = shift; o = bpy.data.objects.new('Cam', c); s = bpy.context.scene; s.collection.objects.link(o); o.location = loc; q = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y'); o.rotation_euler = (q.to_matrix() @ Matrix.Rotation(math.radians(roll), 3, 'Z')).to_euler(); s.camera = o
    if fstop: c.dof.use_dof = True; c.dof.aperture_fstop = fstop * 2; c.dof.aperture_blades = 9; f = Vector(focus or look) - Vector(loc); c.dof.focus_distance = f.dot(o.rotation_euler.to_matrix() @ Vector((0, 0, -1)))           # world is drawn at half size, so the glass is too
    bpy.context.view_layer.update(); J['camera'] = dict(matrix=[list(r) for r in o.matrix_world], lens=lens, sensor=36.0, shift=list(shift)); return o
def sunmap(center=(0, 20, 0), size=60, res=4096): J['_sunmap'] = (Vector(center), size, res)
def light(kind, loc, energy, color=(1, .72, .42), r=.05, look=None, size=None, angle=None, blend=.35, cam=False):
    l = bpy.data.lights.new('L', kind); l.energy = energy; l.color = color; o = bpy.data.objects.new('L', l); bpy.context.scene.collection.objects.link(o); o.location = loc; o.visible_camera = cam; o.visible_transmission = cam
    if kind == 'AREA': l.shape = 'RECTANGLE'; l.size, l.size_y = size
    else: l.shadow_soft_size = r
    if kind == 'SPOT': l.spot_size = math.radians(angle); l.spot_blend = blend
    if look is not None: o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o
def fill(az, el, k=.15, soft=50, c=(1, .90, .78)):
    """The grip's white sheet: a broad weak light from one side, k of the sun's strength. Never seen in pools."""
    s = bpy.data.objects['Sun']; l = bpy.data.lights.new('Fill', 'SUN'); l.energy = s.data.energy * k; l.color = c; l.angle = math.radians(soft); o = bpy.data.objects.new('Fill', l); bpy.context.scene.collection.objects.link(o); a, e = math.radians(az), math.radians(el); o.rotation_euler = (-Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))).to_track_quat('-Z', 'Y').to_euler(); o.visible_glossy = False; return o
def beam(p, look=None, c=(1, .8, .5), k=1.0, outer=14, inner=3, reach=40, g=.55, size=.06):
    """A shaft of light in the air (story_film draws it). Without look: a bare lamp's glow."""
    b = dict(p=list(p), c=[x * k for x in c], reach=reach, g=g, size=size)
    if look is not None: b.update(d=list((Vector(look) - Vector(p)).normalized()), outer=outer, inner=inner)
    J['beams'].append(b)
def headlamp(p, look, k=1.0, c=(1, .80, .52), outer=20, inner=4, reach=45, watts=60, air=1.0, spread=58):
    """Lamp that lights the set and the dust in front of it."""
    light('SPOT', p, watts * k, c, .04, look, angle=spread, blend=.8); beam(p, look, c, k * air, outer, inner, reach); glowdot(p, .05, c, 40 * k)
def glowdot(p, r, c, k): o = sphere(p, r, emitter(c, k)); o.visible_shadow = False; return o
_bl = {}
def emitter(c, k):
    key = f'em{tuple(round(x, 2) for x in c)}{k:.2f}'
    if key not in bpy.data.materials: m = bpy.data.materials.new(key); m.use_nodes = True; n = m.node_tree; n.nodes.clear(); e = n.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*c, 1); e.inputs[1].default_value = k; o = n.nodes.new('ShaderNodeOutputMaterial'); n.links.new(e.outputs[0], o.inputs[0]); m['mine'] = 1
    return bpy.data.materials[key]
def sphere(p, r, m, sub=3, scale=(1, 1, 1)): bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=p); o = bpy.context.object; o.data.materials.append(m); o.scale = scale; [setattr(f, 'use_smooth', True) for f in o.data.polygons]; return o

# ---------------------------------------------------------------- mesh from arrays
def mesh(v, q, m=None, attrs=None, smooth=True, name='m', sharp=None):
    """Fast mesh from arrays. q: (n, 4) or (n, 3) indices. attrs: name -> per-vertex float."""
    v = np.asarray(v, np.float32); q = np.asarray(q, np.int32); me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); k = q.shape[1]; me.loops.add(q.size); me.loops.foreach_set('vertex_index', q.ravel()); me.polygons.add(len(q)); me.polygons.foreach_set('loop_start', np.arange(0, q.size, k, dtype=np.int32)); me.update(calc_edges=True); me.validate()
    if smooth: me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    for a, x in (attrs or {}).items(): x = np.asarray(x, np.float32); t = me.attributes.new(a, 'FLOAT' if x.ndim == 1 else 'FLOAT_COLOR', 'POINT'); t.data.foreach_set('value' if x.ndim == 1 else 'color', x.ravel())
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if m: me.materials.append(m)
    if sharp: me.set_sharp_from_angle(angle=math.radians(sharp))
    return o
def gridfaces(nv, nu, closed=False):
    i = np.arange(nv * nu).reshape(nv, nu); i = np.concatenate([i, i[:, :1]], 1) if closed else i; return np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)

# ---------------------------------------------------------------- noise on arrays
_P = np.random.default_rng(5).permutation(256); _P = np.concatenate([_P, _P, _P]); _A = np.linspace(0, 2 * np.pi, 16, endpoint=False); _GX, _GY = np.cos(_A).astype(np.float32), np.sin(_A).astype(np.float32)
def noise(x, y, s=0):
    x = np.asarray(x, np.float64) + s * 17.31; y = np.asarray(y, np.float64) - s * 9.77; i, j = np.floor(x), np.floor(y); u, v = (x - i).astype(np.float32), (y - j).astype(np.float32); i, j = i.astype(np.int64) & 255, j.astype(np.int64) & 255; a, b = _P[i], _P[i + 1]
    g = lambda h, p, q: _GX[h & 15] * p + _GY[h & 15] * q; f = lambda t: t * t * t * (t * (t * 6 - 15) + 10); U, V = f(u), f(v); n0 = g(_P[a + j], u, v); n1 = g(_P[b + j], u - 1, v); n2 = g(_P[a + j + 1], u, v - 1); n3 = g(_P[b + j + 1], u - 1, v - 1); n0 = n0 + U * (n1 - n0); n2 = n2 + U * (n3 - n2); return (n0 + V * (n2 - n0)) * 1.5
def fbm(x, y, o=5, gain=.5, s=0):
    t, a = 0, 1.0
    for i in range(o): t = t + a * noise(x, y, s + i * 3); a *= gain; x, y = x * 2.03, y * 2.03
    return t
def sst(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def cells(x, y, s=0, jit=.85):
    """Voronoi: distance to the nearest border and a random number per cell."""
    i, j = np.floor(x), np.floor(y); rnd = lambda a, b, k: (np.sin(a * 127.1 + b * 311.7 + k * 74.7 + s * 13.1) * 43758.5453) % 1.0; F1 = np.full(x.shape, 9.0); F2 = F1.copy(); X1 = np.zeros(x.shape); Y1 = X1.copy(); C = X1.copy(); X2 = X1.copy(); Y2 = X1.copy()
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            p, q = i + a, j + b; cx = p + .5 + jit * (rnd(p, q, 1) - .5); cy = q + .5 + jit * (rnd(p, q, 2) - .5); d = (cx - x) ** 2 + (cy - y) ** 2; n = d < F1; m = ~n & (d < F2)
            F2 = np.where(n, F1, np.where(m, d, F2)); X2 = np.where(n, X1, np.where(m, cx, X2)); Y2 = np.where(n, Y1, np.where(m, cy, Y2)); F1 = np.where(n, d, F1); X1 = np.where(n, cx, X1); Y1 = np.where(n, cy, Y1); C = np.where(n, rnd(p, q, 3), C)
    nx, ny = X2 - X1, Y2 - Y1; L = np.sqrt(nx * nx + ny * ny) + 1e-9; return np.abs(((X1 + X2) / 2 - x) * nx + ((Y1 + Y2) / 2 - y) * ny) / L, C

# ---------------------------------------------------------------- the lens's own patch of world
def fan(near, far, ny, nx, half=None, z=0.0, margin=1.12):
    """Points on the ground spread evenly over the picture: (x, y) arrays (ny, nx) and the distance of each row."""
    c = bpy.context.scene.camera; m = c.matrix_world; f = m.to_3x3() @ Vector((0, 0, -1)); a0 = math.atan2(f.y, f.x); half = half or math.degrees(math.atan(18 / c.data.lens)) * margin + abs(c.data.shift_x) * 40 + abs(math.degrees(math.asin(f.z))) * .5; r = np.geomspace(near, far, ny); a = a0 + np.radians(half) * (1 - 2 * np.arange(nx) / (nx - 1)); return c.location.x + r[:, None] * np.cos(a)[None], c.location.y + r[:, None] * np.sin(a)[None], r

# ---------------------------------------------------------------- paint
class N_(rk._Nodes):
    pass
def nodes(name): return rk._Nodes(name)
def silt(name='silt', dry='#9C8A6E', wet='#3A3127', salt='#CFC6B4', bumpk=1.0, water=(.018, .020, .017), chop=0.0, fine=1.0, rough=.96, glint=.0):
    """Sea bed: pale dry silt, dark where it is wet, crusted white where the salt came up, standing water where the attribute 'pool' says so."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    g = nodes(name); P = g.new('NewGeometry').outputs['Position']; at = lambda n: g.new('Attribute', attribute_name=n).outputs['Fac']; M, A = (lambda a, b: g.math('MULTIPLY', a, b)), (lambda a, b: g.math('ADD', a, b)); w, s, p, d = at('wet'), at('salt'), at('pool'), at('dark'); n0, n1, n2, n3 = g.noise(P, .35, 5, .6), g.noise(P, 2.1, 8, .7), g.noise(P, 17 * fine, 6, .75), g.noise(P, 110 * fine, 4, .7)
    col = g.mix(g.ramp(n1, .3, .7), srgb(dry), tuple(c * .72 for c in srgb(dry)[:3]) + (1,)); col = g.mix(M(g.ramp(n0, .35, .7), .5), col, srgb('#B3A386')); col = g.mix(M(g.ramp(n2, .52, .72), .55), col, tuple(c * .45 for c in srgb(dry)[:3]) + (1,)); col = g.mix(M(g.ramp(n3, .56, .70), .5), col, srgb('#C9BCA2'))
    wm = g.ramp(A(w, M(g.math('SUBTRACT', n1, .5), .55)), .22, .78); col = g.mix(wm, col, g.mix(g.ramp(n2, .35, .7), srgb(wet), tuple(c * .55 for c in srgb(wet)[:3]) + (1,)))
    sm = g.ramp(A(s, A(M(g.math('SUBTRACT', n2, .5), .9), M(g.math('SUBTRACT', n1, .5), .5))), .34, .62); col = g.mix(sm, col, g.mix(g.ramp(n3, .4, .7), srgb(salt), tuple(c * .8 for c in srgb(salt)[:3]) + (1,))); col = g.mix(M(g.ramp(A(d, M(g.math('SUBTRACT', n2, .5), .6)), .2, .9), .7), col, tuple(c * .34 for c in srgb(dry)[:3]) + (1,))
    g.put(g.bsdf.inputs['Base Color'], col); g.put(g.bsdf.inputs['Roughness'], g.math('SUBTRACT', rough, M(M(wm, g.ramp(n2, .35, .6)), .62))); g.bsdf.inputs['Specular IOR Level'].default_value = .3
    b = g.new('Bump'); b.inputs['Strength'].default_value = .8; b.inputs['Distance'].default_value = .012 * bumpk; g.put(b.inputs['Height'], A(A(M(n2, 1.0), M(n3, .35)), M(n1, 1.6))); g.put(g.bsdf.inputs['Normal'], b.outputs[0])
    W = g.N.new('ShaderNodeBsdfPrincipled') if hasattr(g, 'N') else g.m.node_tree.nodes.new('ShaderNodeBsdfPrincipled'); W.inputs['Base Color'].default_value = (*water, 1); W.inputs['Roughness'].default_value = .025; W.inputs['IOR'].default_value = 1.33
    if chop: cb = g.new('Bump'); cb.inputs['Strength'].default_value = .5; cb.inputs['Distance'].default_value = chop; g.put(cb.inputs['Height'], g.noise(g.new('VectorMath', P, (9, 22, 1), operation='MULTIPLY').outputs[0], 1.0, 4, .55)); g.put(W.inputs['Normal'], cb.outputs[0])
    nt = g.m.node_tree; mx = nt.nodes.new('ShaderNodeMixShader'); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); nt.links.new(p, mx.inputs[0]); nt.links.new(g.bsdf.outputs[0], mx.inputs[1]); nt.links.new(W.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0]); g.m['mine'] = 1; return g.m

# ---------------------------------------------------------------- the sea bed
class Bed:
    """Height field of the flats. Every feature adds to h and to the paint masks; build() meshes it for the current camera."""
    def __init__(s, seed=1, swell=.22, scale=.06, rough=.05, ripple=.010, wave=.085, wind=25, salt=.0, plates=0.0, cell=.55, pool=None, wet=0.0, flat=None):
        s.q = dict(seed=seed, swell=swell, scale=scale, rough=rough, ripple=ripple, wave=wave, wind=wind, salt=salt, plates=plates, cell=cell, pool=pool, wet=wet); s.trk, s.mnd, s.flt, s.fn = [], [], [], []
    def tracks(s, pts, gauge=.62, width=.13, depth=.035, tread=.10, worn=1.0): s.trk.append((np.array(rk.smooth([(*p[:2], 0) for p in pts], 24))[:, :2], gauge, width, depth, tread, worn)); return s
    def mound(s, x, y, r, h, sx=1.0, rot=0, wet=0, p=2.0): s.mnd.append((x, y, r, h, sx, math.radians(rot), wet, p)); return s
    def level(s, x, y, rx, ry, z=0.0, rot=0): s.flt.append((x, y, rx, ry, z, math.radians(rot))); return s
    def add(s, fn): s.fn.append(fn); return s
    def at(s, x, y, dist=None):
        q = s.q; x, y = np.asarray(x, float), np.asarray(y, float); sd = q['seed']; d = dist if dist is not None else np.full(x.shape, 5.0); h = q['swell'] * fbm(x * q['scale'], y * q['scale'], 4, .45, sd) + q['rough'] * fbm(x * .9, y * .9, 4, .5, sd + 20); wet = np.zeros(x.shape) + q['wet']; salt = np.zeros(x.shape); dark = np.zeros(x.shape); hold = np.ones(x.shape)
        for cx, cy, rx, ry, z, a in s.flt: u = (x - cx) * math.cos(a) + (y - cy) * math.sin(a); v = -(x - cx) * math.sin(a) + (y - cy) * math.cos(a); m = 1 - sst(.75, 1.25, np.sqrt((u / rx) ** 2 + (v / ry) ** 2)); h = h * (1 - m) + z * m
        for f in s.fn:
            r = f(x, y, h, dict(wet=wet, salt=salt, dark=dark)); h = r if not isinstance(r, tuple) else r[0]
        for cx, cy, r, hh, sx, a, w, p in s.mnd: u = ((x - cx) * math.cos(a) + (y - cy) * math.sin(a)) / sx; v = -(x - cx) * math.sin(a) + (y - cy) * math.cos(a); e = np.exp(-((u * u + v * v) / (r * r)) ** (p / 2)) * (1 + .35 * noise(x * 1.3 / max(r, .5), y * 1.3 / max(r, .5), sd + 40)); h = h + hh * e; wet = wet + w * e
        L = q['pool']; depth = 99.0
        if q['plates']:          # salt polygons: buckled rims, dished middles
            wx, wy = x + .22 * noise(x * 1.3, y * 1.3, sd + 7), y + .22 * noise(x * 1.3, y * 1.3, sd + 8); e, c = cells(wx / q['cell'], wy / q['cell'], sd); e = e * q['cell']; k = q['plates'] * sst(-.45, .15, fbm(x * .07, y * .07, 3, .5, sd + 11) + .12); rw = np.maximum(.035, d * .0062); rim = np.exp(-(e / rw) ** 1.6) * (.035 / rw) ** .35 * (1 + .55 * noise(x * 5, y * 5, sd + 12)); h = h + k * (.048 * rim + .022 * np.exp(-(e / .12) ** 2) + .03 * (c - .5) * sst(0, .10, e)) * np.exp(-d / 160); salt = np.maximum(salt, k * (.25 + .85 * np.exp(-(e / .085) ** 1.2) + .25 * (c - .5))); hold = 1 - .85 * np.clip(k, 0, 1)
        if q['ripple']:
            a = math.radians(q['wind']); u = x * math.cos(a) + y * math.sin(a); v = -x * math.sin(a) + y * math.cos(a); wl = q['wave']; u = u + .55 * wl * 2 * noise(x * .9, y * .9, sd + 3) + wl * 1.5 * noise(x * 2.2, y * 2.2, sd + 4); ph = u / wl + .25 * noise(v * 1.6, u * .7, sd + 5); f = ph - np.floor(ph); cr = np.where(f < .68, f / .68, (1 - f) / .32); cr = cr * cr * (3 - 2 * cr); am = q['ripple'] * np.clip(.65 + .9 * noise(x * .35, y * .35, sd + 6), .08, 1.5) * hold * np.exp(-d / 26); h = h + am * (cr - .5)
        h = h + .0035 * fbm(x * 9, y * 9, 3, .55, sd + 30) * np.exp(-d / 9); salt = np.maximum(salt, q['salt'] * np.clip(.5 + .9 * fbm(x * .16, y * .16, 4, .55, sd + 13), 0, 1.2))
        for P, ga, w, dp, tr, worn in s.trk:
            seg = np.diff(P, axis=0); ln = np.maximum(np.hypot(*seg.T), 1e-6); cum = np.concatenate([[0], np.cumsum(ln)]); best = np.full(x.shape, 9e9); side = np.zeros(x.shape); along = np.zeros(x.shape); lo, hi = P.min(0) - 2, P.max(0) + 2; ok = (x > lo[0]) & (x < hi[0]) & (y > lo[1]) & (y < hi[1]); X, Y = x[ok], y[ok]; b, sg, al = np.full(X.shape, 9e9), np.zeros(X.shape), np.zeros(X.shape)
            for i in range(len(seg)): t = np.clip(((X - P[i, 0]) * seg[i, 0] + (Y - P[i, 1]) * seg[i, 1]) / ln[i] ** 2, 0, 1); dx, dy = X - P[i, 0] - t * seg[i, 0], Y - P[i, 1] - t * seg[i, 1]; dd = np.hypot(dx, dy); n = dd < b; b = np.where(n, dd, b); sg = np.where(n, np.sign(seg[i, 0] * dy - seg[i, 1] * dx), sg); al = np.where(n, cum[i] + t * ln[i], al)
            for sd_ in (-1, 1):
                c = np.abs(b * sg - sd_ * ga + .02 * noise(al * .8, al * 0 + sd_ * 9, 3)); m = 1 - sst(w * .86, w * 1.06, c); lip = np.exp(-((c - w * 1.25) / (w * .32)) ** 2); trd = (np.abs(((al / tr + c / w * .5) % 1) - .5) * 2 > .45) * .010 * worn; k = np.clip(.8 + .5 * noise(al * .5, al * 0 + 5, sd), .15, 1.2) * worn
                h[ok] = h[ok] * (1 - m * .5 * np.clip(k, 0, 1)) + (h[ok] * .5 * m * np.clip(k, 0, 1)) - dp * k * m + dp * .45 * k * lip + trd * m; dark[ok] = np.maximum(dark[ok], m * .55 * np.clip(k, 0, 1)); salt[ok] = salt[ok] * (1 - m * .7 * np.clip(k, 0, 1))
        pool = np.zeros(x.shape)
        if L is not None: depth = h - L; wet = np.maximum(wet, 1 - sst(.0, .085, depth)); salt = salt * sst(.0, .06, depth); pool = (depth < 0).astype(float); h = np.maximum(h, L)
        return h, dict(wet=np.clip(wet, 0, 1), salt=np.clip(salt, 0, 1.4), pool=pool, dark=np.clip(dark, 0, 1))
    def z(s, x, y): return float(s.at(np.array([x]), np.array([y]))[0][0])
    def build(s, m=None, near=.7, far=2600, ny=3000, nx=1000, crag=0, **kw):
        k = OPT['detail']; X, Y, r = fan(near, far, int(ny * k), int(nx * k), **kw); d = np.broadcast_to(r[:, None], X.shape); h, a = s.at(X, Y, d); fade = np.exp(-np.maximum(d - 600, 0) / 500); h = h * fade; P = np.stack([X, Y, h], -1)
        if crag:          # cliffs: push the steep faces in and out along their own normal, in beds and cracks
            n = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12; n *= np.sign(n[..., 2:3] + 1e-9); m_ = sst(.12, .55, 1 - n[..., 2]); z = h + .8 * noise(X * .09, Y * .09, 71); bed_ = noise(z * .9, X * .03, 72) + .6 * noise(z * 2.1, X * .05, 73); cr = -1.2 * (1 - sst(0, .16, np.abs(noise(X * .36, Y * .36, 75)))); ro = fbm(X * .7 + z * .5, Y * .7 - z * .7, 3, .5, 77)
            P = P + n * (crag * m_ * (.62 * bed_ + .42 * cr + .48 * ro) * np.clip(d / 12, .3, 1.6))[..., None]
        return mesh(P.reshape(-1, 3), gridfaces(*X.shape)[:, ::-1], m or silt(), {k_: v.ravel() for k_, v in a.items()}, name='bed')

# ---------------------------------------------------------------- open water
def water_mat(name='sea', deep='#1B2622', milk='#5E574A', silted=.35, foam='#D8D8D0', rough=.045, small=.006, scale=1.0):
    if name in bpy.data.materials: return bpy.data.materials[name]
    g = nodes(name); P = g.new('NewGeometry').outputs['Position']; at = lambda n: g.new('Attribute', attribute_name=n).outputs['Fac']; M, A = (lambda a, b: g.math('MULTIPLY', a, b)), (lambda a, b: g.math('ADD', a, b)); n0, n1, n2 = g.noise(P, .10 * scale, 5, .6), g.noise(P, 3.0 * scale, 9, .74), g.noise(P, 26 * scale, 5, .7)
    body = g.mix(g.math('MULTIPLY', g.ramp(n0, .35, .7), silted), srgb(deep), srgb(milk)); f = at('foam'); vo = g.new('TexVoronoi', feature='DISTANCE_TO_EDGE'); vo.inputs['Scale'].default_value = 5.5 * scale; wb = g.new('VectorMath', P, g.new('VectorMath', g.new('CombineXYZ', n1, n2, 0.0).outputs[0], (.35 / scale, .35 / scale, 0), operation='MULTIPLY').outputs[0], operation='ADD'); g.put(vo.inputs['Vector'], wb.outputs[0]); lace = g.ramp(vo.outputs['Distance'], .16, .02)
    fm = g.ramp(A(f, A(M(g.math('SUBTRACT', n1, .5), .8), M(M(lace, g.ramp(f, .02, .4)), .30))), .42, .62); g.put(g.bsdf.inputs['Base Color'], g.mix(fm, body, srgb(foam))); g.put(g.bsdf.inputs['Roughness'], A(A(rough, M(fm, .7)), at('rgh'))); g.bsdf.inputs['IOR'].default_value = 1.33
    b = g.new('Bump'); b.inputs['Strength'].default_value = 1.0; b.inputs['Distance'].default_value = small; g.put(b.inputs['Height'], A(g.noise(g.new('VectorMath', P, (5 * scale, 8 * scale, 1), operation='MULTIPLY').outputs[0], 1.0, 5, .6), M(fm, .9))); g.put(g.bsdf.inputs['Normal'], b.outputs[0]); g.m['mine'] = 1; return g.m
def sea(level=0.0, wind=8.0, dirn=250, height=1.0, fetch=1.0, seed=2, near=1.0, far=5000, ny=1500, nx=1500, m=None, chop=.8, n=72, longest=30.0, foam=0.0, extra=None, shore=None, calm=None, spread=45, **kw):
    """A wind sea summed wave by wave on the camera's own grid; waves too small for a pixel become roughness. dirn: compass the waves run toward.
    foam: whitecap amount. extra(x, y) -> (dz, foam). shore: Bed, so the sea fades and foams into the shallows. calm(x, y) -> 0..1 wave height."""
    k = OPT['detail']; X, Y, r = fan(near, far, int(ny * k), int(nx * k), **kw); d = np.broadcast_to(r[:, None], X.shape); rng = np.random.default_rng(seed); lam = np.geomspace(longest, .10, n) * rng.uniform(.9, 1.1, n); kk = 2 * np.pi / lam; U = wind / 2 ** .5; Lp = (wind ** 2 / 9.8) / 2; kp = 1 / max(Lp * fetch, .5); S = np.exp(-1.25 * (kp / kk) ** 2) / kk ** 3 * 8.1e-3; dk = np.gradient(kk) * -1; am = np.sqrt(np.maximum(2 * S * np.abs(dk), 0)) * height; ang = np.radians(dirn + rng.normal(0, spread, n) * np.clip(kk / kp, .35, 1.6) ** .4); ph = rng.uniform(0, 6.28, n)
    Z = np.zeros(X.shape); DX = Z.copy(); DY = Z.copy(); JX = Z.copy(); rgh = Z.copy(); foot = d * (2 * 1.1 * 18 / bpy.context.scene.camera.data.lens / 18 * 18 / 1920); dr = np.gradient(r)[:, None]; foot = np.maximum(foot * 2, dr * 2.2); gust = np.clip(1 + .45 * fbm(X * .02, Y * .02, 3, .5, seed), .3, 1.6); am_ = gust * (calm(X, Y) if calm else 1.0); dep = None
    if shore is not None: dep = level - shore.at(X, Y, np.full(X.shape, 40.0))[0]; am_ = am_ * sst(-.02, .35, dep)
    for a, q, t, p in zip(am, kk, ang, ph): w = sst(1.0, 2.6, 2 * np.pi / q / foot); A = a * w * am_; th = q * (X * math.cos(t) + Y * math.sin(t)) + p; s, c = np.sin(th), np.cos(th); Z += A * c; DX -= chop * A * math.cos(t) * s; DY -= chop * A * math.sin(t) * s; JX += chop * A * q * c; rgh += (a * q * (1 - w) * am_) ** 2 * .5
    fo = foam * sst(.28, .75, JX + .25 * fbm(X * .12, Y * .12, 4, .6, seed + 9)) * gust; 
    if dep is not None: fo = np.maximum(fo, .74 * np.exp(-(np.maximum(dep, 0) / .011) ** .8) * sst(-.5, .3, noise(X * .8, Y * .8, seed + 4) + .2) + .40 * np.exp(-np.maximum(dep, 0) / .05) * sst(-.1, .6, fbm(X * 1.1, Y * 1.1, 4, .6, seed + 5)))
    if extra: dz, f2 = extra(X, Y); Z = Z + dz; fo = np.maximum(fo, f2)
    o = mesh(np.stack([X + DX, Y + DY, level + Z], -1).reshape(-1, 3), gridfaces(*X.shape)[:, ::-1], m or water_mat(), dict(foam=fo.ravel(), rgh=np.clip(np.sqrt(rgh) * .85, 0, .34).ravel()), name='sea'); return o

# ---------------------------------------------------------------- the store
def use(fid):
    """Append a model from story_lib once; returns its collections."""
    f = fid.replace(':', '__')
    if f in COLS: return COLS[f]
    with bpy.data.libraries.load(f'{LIB}/{f}.blend', link=False) as (a, b): b.collections = [c for c in a.collections if c in (f, f + '_t')]
    meta = json.load(open(f'{LIB}/{f}.json')); c = {q.name.split('.')[0]: q for q in b.collections}; COLS[f] = dict(hull=c[f], turret=c.get(f + '_t'), meta=meta); _retouch(); return COLS[f]
LIT = dict(k=1.0)          # how hard the painted lamps and windows burn in this scene
GROUND = dict(dry='#9C8A6E')
def _retouch():
    """Sprite paints carry a little fake light; take it out, and let real lamps burn."""
    for m in bpy.data.materials:
        if m.get('mine') or not m.use_nodes: continue
        m['mine'] = 1; nt = m.node_tree; b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if b is None: continue
        e = b.inputs['Emission Strength']
        if m.name.split('.')[0] in ('gw', 'gr', 'gb', 'weed'): e.default_value = 0; continue          # paint, not a lamp
        if m.name.startswith('drift'):
            e.default_value = 0; [nt.links.remove(l) for l in list(b.inputs['Emission Color'].links) + list(e.links) + list(b.inputs['Base Color'].links)]; n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 4; n.inputs['Detail'].default_value = 8; g = nt.nodes.new('ShaderNodeNewGeometry'); nt.links.new(g.outputs['Position'], n.inputs['Vector']); r = nt.nodes.new('ShaderNodeValToRGB'); c = srgb(GROUND['dry']); r.color_ramp.elements[0].position = .32; r.color_ramp.elements[1].position = .68; r.color_ramp.elements[0].color = tuple(x * .62 for x in c[:3]) + (1,); r.color_ramp.elements[1].color = c; nt.links.new(n.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs['Base Color']); continue
        if e.is_linked: mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = LIT['k']; s = e.links[0].from_socket; nt.links.new(s, mu.inputs[0]); nt.links.new(mu.outputs[0], e)
        elif e.default_value > 0: e.default_value *= LIT['k']
def inst(col, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, parent=None):
    e = bpy.data.objects.new('i', None); e.instance_type = 'COLLECTION'; e.instance_collection = col; e.location = loc; e.rotation_euler = [math.radians(a) for a in rot]; e.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale; e.parent = parent; bpy.context.scene.collection.objects.link(e); return e
def put(fid, loc=(0, 0, 0), rot=0, turret=0, scale=1.0, pitch=0, roll=0, bed=None, sink=0.0, elev=0):
    """Place a model. rot: heading in degrees (models face +X). bed: stand it on that ground, leaning with the slope."""
    c = use(fid); x, y = loc[:2]; z = loc[2] if len(loc) > 2 else 0.0
    if bed is not None:
        a = math.radians(rot); e = 1.0 * scale; f = lambda u, v: bed.z(x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)); p, q, r, s = f(e, 0), f(-e, 0), f(0, .6 * e), f(0, -.6 * e); z += (p + q + r + s) / 4 - sink; pitch -= math.degrees(math.atan2(p - q, 2 * e)); roll += math.degrees(math.atan2(r - s, 1.2 * e))
    M = Matrix.Translation((x, y, z)) @ Euler((math.radians(roll), math.radians(pitch), math.radians(rot)), 'XYZ').to_matrix().to_4x4() if False else Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rot), 4, 'Z') @ Matrix.Rotation(math.radians(pitch), 4, 'Y') @ Matrix.Rotation(math.radians(roll), 4, 'X') @ Matrix.Scale(scale, 4)
    h = inst(c['hull']); h.matrix_world = M
    if c['turret']: T = M @ Matrix.Translation(c['meta'].get('mount', (0, 0, 0))) @ Matrix.Rotation(math.radians(turret), 4, 'Z') @ Matrix.Rotation(math.radians(-elev), 4, 'Y'); t = inst(c['turret']); t.matrix_world = T; h['T'] = [list(r) for r in T]
    h['M'] = [list(r) for r in M]; h['fid'] = fid; return h
def COLSLAST(fid): return [o for o in bpy.context.scene.collection.objects if o.get('fid') == fid][-1]
def spot(h, p): """World position of a model-space point.""" ; return tuple(Matrix([list(r) for r in h['M']]) @ Vector(p))
def lamps(h, k=1.0, watts=60, reach=40, c=(1, .80, .52), outer=18, ahead=9, drop=.25, which=None, air=1.0):
    """Switch on a rig's headlamps."""
    L = COLS[h['fid'].replace(':', '__')]['meta'].get('lamps') or []
    for i, p in enumerate(L):
        if which is None or i in which: headlamp(spot(h, (p[0] + .03, p[1], p[2])), spot(h, (p[0] + ahead, p[1] * 1.6, p[2] - drop * ahead * .3)), k, c, outer, 3, reach, watts, air)
def many(fid, places, **kw): return [put(fid, p[:3], p[3] if len(p) > 3 else 0, scale=p[4] if len(p) > 4 else 1.0, **kw) for p in places]

# ---------------------------------------------------------------- small stuff
def stones(bed, n, x0, x1, y0, y1, size=(.01, .05), m=None, seed=1, flat=.6, keep=None, power=3.0, sink=.3):
    """Loose stones, shells and crusts, all in one mesh."""
    r = np.random.default_rng(seed); n = int(n); x, y = r.uniform(x0, x1, n), r.uniform(y0, y1, n); s = size[0] + (size[1] - size[0]) * r.random(n) ** power
    if keep: k = keep(x, y) > r.random(n); x, y, s = x[k], y[k], s[k]; n = len(x)
    if not n: return
    z, a = bed.at(x, y); ok = a['pool'] < .5; x, y, z, s = x[ok], y[ok], z[ok], s[ok]; n = len(x); t = (1 + 5 ** .5) / 2; V = np.array([(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]) / 1.9; F = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)])
    P = V[None] * (1 + r.uniform(-.35, .35, (n, 12, 1))) * np.stack([np.ones(n), r.uniform(.5, 1, n), r.uniform(.25, 1, n) * flat], -1)[:, None]; a = r.uniform(0, 6.28, n); c, q = np.cos(a)[:, None], np.sin(a)[:, None]; X = P[..., 0] * c - P[..., 1] * q; Y = P[..., 0] * q + P[..., 1] * c; P = np.stack([X * s[:, None] + x[:, None], Y * s[:, None] + y[:, None], P[..., 2] * s[:, None] + (z + s * flat * (.5 - sink))[:, None]], -1)
    return mesh(P.reshape(-1, 3), (F[None] + np.arange(n)[:, None, None] * 12).reshape(-1, 3), m or stone(), smooth=False, name='stones')
def stone(name='stone', c='#6E6252', v=.5):
    if name in bpy.data.materials: return bpy.data.materials[name]
    g = nodes(name); P = g.new('NewGeometry').outputs['Position']; n = g.noise(P, 6, 4, .6); n2 = g.noise(P, 60, 4, .7); b = srgb(c); g.put(g.bsdf.inputs['Base Color'], g.mix(g.ramp(n2, .4, .7), g.mix(g.ramp(n, .35, .65), tuple(x * (1 - v) for x in b[:3]) + (1,), b), srgb('#A99C84'))); g.bsdf.inputs['Roughness'].default_value = .95; g.m['mine'] = 1; return g.m
def wire(a, b, sag=.5, r=.012, m=None, n=24): P = [Vector(a).lerp(Vector(b), i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]; return rk.tube([tuple(p) for p in P], r, m or gk.M.ink, None)

# ---------------------------------------------------------------- output
def shoot():
    """Render the set (and the sun's view of it for the shafts), write the notes for the lab, and print it."""
    pid = J['id']; s = bpy.context.scene; os.makedirs(RAW, exist_ok=True); vl = s.view_layers[0]; vl.use_pass_z = True; f = s.render.image_settings; t = time.time(); rk_ = [o for o in bpy.data.objects if o.type in {'MESH', 'CURVE', 'FONT'} and tuple(round(c, 3) for c in o.color) == (1, 1, 1, 1)]
    for i, o in enumerate(rk_): q = random.Random(i * 7919 + 13); o.color = (o.get('tint', .5 + q.uniform(-.06, .06)), q.random(), 0, 1)
    try: f.media_type = 'MULTI_LAYER_IMAGE'
    except Exception: pass
    f.file_format = 'OPEN_EXR_MULTILAYER'; f.color_depth = '32'; f.exr_codec = 'ZIP'; cam = s.camera; q = J.pop('_sunmap', None)
    if q and OPT.get('sunmap', True):
        C, S, res = q; d = Vector(J['sunDir']); c = bpy.data.cameras.new('SunCam'); c.type = 'ORTHO'; c.ortho_scale = S; c.clip_start = .1; c.clip_end = S * 8; o = bpy.data.objects.new('SunCam', c); s.collection.objects.link(o); o.location = C + d * S * 3; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); bpy.context.view_layer.update(); keep = (s.render.resolution_x, s.render.resolution_y, s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces); s.render.resolution_x = s.render.resolution_y = res; s.cycles.samples = 1; s.cycles.use_denoising = False; s.cycles.max_bounces = 0; s.camera = o; s.render.filepath = f'{RAW}/{pid}_sun.exr'; bpy.ops.render.render(write_still=True)
        s.render.resolution_x, s.render.resolution_y, s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces = keep; s.camera = cam; M = o.matrix_world.inverted(); J['shadow'] = dict(matrix=[[M[0][i] / S + (.5 if i == 3 else 0) for i in range(4)], [M[1][i] / S + (.5 if i == 3 else 0) for i in range(4)], [-M[2][i] for i in range(4)], [0, 0, 0, 1]])
    else: J.pop('shadow', None)
    s.render.filepath = f'{RAW}/{pid}.exr'; bpy.ops.render.render(write_still=True); json.dump(J, open(f'{RAW}/{pid}.json', 'w'), indent=1); print('SHOT', pid, f'{time.time() - t:.0f} s', flush=True); subprocess.run([PY, FILM, 'finish', pid], check=True)
