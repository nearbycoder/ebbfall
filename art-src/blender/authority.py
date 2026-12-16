"""Cordon Authority sprites: the ten standard machines and both bosses, through the shared light (ebbkit.reset) and finish (grit.grade).

  blender -b --python-exit-code 1 --python art-src/blender/authority.py -- [--hull|--wreck|--all] <ids>      export to Resources/Art/Units
  blender -b --python-exit-code 1 --python art-src/blender/authority.py -- preview <out dir> <ids>           zoomed contact sheet <id>_prev.png
  blender -b --python-exit-code 1 --python art-src/blender/authority.py -- wreckprev <out dir> <ids>         zoomed wreck <id>_wreck_prev.png

Default is --hull: hull, shadow, turret, rotor sheets and json (an existing "wreck" entry is kept). --wreck: the wreck image and its json entry. --all: both.
Preview options, anywhere: --at=3,13,27 (headings 0..31), --ppu=220, --rel=14 (turret off the hull, degrees), --samples=40. --to=<dir> writes exports somewhere else for a trial.

A model is a function named after its id, taking nothing, in authority_ground.py (wheeled, tracked, hover) or authority_static.py (air and emplacements). It builds
with gritkit (hull on z = 0 facing +X, turret round its own origin) and returns a dict:
  hull, turret    root empties (turret may be missing)          mount, muzzles, lamps, muzzles2, turretLamps, exhausts    copied into the json
  drum=(r, h)     stand-in for the turret in the hull's shadow, or cast=[(size, centre), ...] boxes in turret space for long launchers
  static=True     one heading of hull, 32 of turret             rotor=dict(build=fn(root), cell, mounts, period, r)        blades, blurred into 8 frames
  wreck=fn(s)     breaks the freshly built model in place; without it rigs_kit.burn does, using slew, slip, size and blast as on the Bulwark. face=heading of the wreck
Bosses have their own sheets: authority_bosses.py provides build_marrow / build_foreclosure(state) and export_marrow / export_foreclosure(what); take --only=hull,wheel,legs,turret,broken,wreck.
Judge the result with art-src/blender/authority_check.py.
"""
import sys, os, time, math, json, importlib, inspect
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
import gritkit, rigs_kit as rk, grit
import authority_kit as a
from authority_kit import k

AIR, BOSS = ('notary', 'summons', 'tollgun', 'tariff', 'ledger'), ('old_marrow', 'foreclosure')
IDS = ('bailiff', 'assessor', 'collector', 'auditor', 'usher') + AIR + BOSS
def module(uid): return importlib.import_module('authority_bosses' if uid in BOSS else 'authority_static' if uid in AIR else 'authority_ground')

def fresh(samples):
    """Empty scene on the GPU alone: sharing tiles with a busy CPU makes every render wait for its slowest half."""
    a.reset(samples); c = bpy.context.scene.cycles; c.adaptive_threshold = 0.03; c.denoising_use_gpu = True
    for d in bpy.context.preferences.addons['cycles'].preferences.devices: d.use = d.type != 'CPU'
def make(uid, samples):
    fresh(samples); rk.RNG.seed(sum(map(ord, uid))); s = getattr(module(uid), uid)(); [rk.settle(r) for r in (s['hull'], s.get('turret')) if r]; return s

# ---------------------------------------------------------------- measuring and sheets
def cloud(objs, cast=False):
    """World-space vertices. Whips and wires cast nothing worth making a cell bigger for."""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); P = [np.zeros((0, 3), np.float32)]
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh()
        if len(me.vertices):
            v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); w = np.array(o.matrix_world, np.float32); v = v.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]; d = np.ptp(v, 0)
            if not (cast and max(d[0], d[1]) < 0.25 and d[2] > 0.45): P.append(v)
        e.to_mesh_clear()
    return np.concatenate(P)
def reach(P, heads, shadow=False):
    X, lo, hi = 0, 9, -9
    for i in heads:
        c, s = math.cos(i * math.pi / 16), math.sin(i * math.pi / 16)
        for dx, dy in ((0, 0), (0.649, -0.622)) if shadow else ((0, k.K),): x = P[:, 0] * c - P[:, 1] * s + dx * P[:, 2]; y = P[:, 0] * s + P[:, 1] * c + dy * P[:, 2]; X = max(X, np.abs(x).max()); lo, hi = min(lo, y.min()), max(hi, y.max())
    return float(X), float(lo), float(hi)
def fit(*ex, margin=0.06, step=8): X, lo, hi = max(e[0] for e in ex), min(e[1] for e in ex), max(e[2] for e in ex); return math.ceil((max(2 * X, hi - lo) + 2 * margin) * step) / step, round((hi + lo) / 2, 2)
def ghost(o): o['ghost'] = True; o.visible_camera = False; return o
def stand_in(s):
    """The turret is a separate sprite, so plain solids stand in for it: they ground it on the deck and fill out the hull's cast shadow."""
    m = s['mount']; h = s['hull']
    if 'cast' in s: return [ghost(rk.box(sz, (m[0] + q[0], m[1] + q[1], m[2] + q[2]), rk.T.ink, h, bevel=0)) for sz, q in s['cast']]
    r, z = s.get('drum', (0.4, 0.3)); return [ghost(rk.cyl(r, z, (m[0], m[1], m[2] + z / 2 + 0.02), rk.T.ink, h))]
def hide(r, on): [setattr(o, 'hide_render', on) for o in rk.parts(r)]
def colour(r, cell, lift, heads, cols, name):
    for o in rk.parts(r): o.visible_camera = not o.get('ghost')
    return a.sheet(r, cell, lift, heads, cols, warn=name)
def shadow(r, cell, lift, heads, cols, name): s = a.sheet(r, cell, lift, heads, cols, shadow=True, warn=name); s[..., 3] = np.clip((s[..., 3] - 0.10) / 0.90, 0, 1); return s      # trim the catcher's faint wide halo

def export(uid, samples=28):
    s = make(uid, samples); h, t = s['hull'], s.get('turret'); U = f'{a.UNITS}/{uid}'; one = dict(headings=1, cols=1) if s.get('static') else {}; heads, cols = ([0], 1) if one else (range(32), 8); rnd = lambda v: [[round(float(c), 3) for c in p] for p in v]
    old = json.load(open(U + '.json')) if os.path.exists(U + '.json') else {}; meta = dict(id=uid, ppu=k.PPU, headings=32, cols=8, mount=[round(float(c), 3) for c in s.get('mount', (0, 0, 0))], muzzles=rnd(s.get('muzzles', [])), lamps=rnd(s.get('lamps', [])))
    for key in ('muzzles2', 'turretLamps', 'exhausts'):
        if key in s: meta[key] = rnd(s[key])
    if t: hide(t, True); stand_in(s); tc, tl = fit(reach(cloud(rk.parts(t)), range(32))); meta['turret'] = dict(cell=tc, lift=tl)
    if 'rotor' in s:
        r = s['rotor']; meta['rotor'] = dict(cell=r['cell'], frames=8, mounts=rnd(r['mounts'])); dm = a.disc_mat()
        for m in r['mounts']: ghost(rk.cyl(r['r'], 0.01, m, dm, h, bevel=0))
    solid = [o for o in rk.parts(h) if not o.get('ghost')]; cell, lift = fit(reach(cloud(solid), heads)); sc, sl = fit(reach(cloud(rk.parts(h), True), heads, True), margin=0.15); meta['hull'] = dict(cell=cell, lift=lift, **one); meta['shadow'] = dict(cell=sc, lift=sl, **one)
    if 'wreck' in old: meta['wreck'] = old['wreck']
    print('FIT', uid, meta['hull'], meta['shadow'], meta.get('turret')); k.save_png(colour(h, cell, lift, heads, cols, uid), U + '_hull.png'); k.save_png(shadow(h, sc, sl, heads, cols, uid), U + '_shadow.png')
    if t: hide(h, True); hide(t, False); k.save_png(colour(t, tc, tl, range(32), 8, uid + ' turret'), U + '_turret.png')
    if 'rotor' in s: fresh(16); k.save_png(a.rotor_strip(r['build'], r['cell'], r['period'], plain=True), U + '_rotor.png')
    a.write_json(uid, meta)

def wreck(uid, out=None, samples=40):
    """One burnt-out image with its cast shadow and the scorched ground baked in, as rigs.py does it. out: zoomed preview on silt instead of the game file."""
    import authority_wrecks as W
    s = make(uid, samples); yard = W.wreck(uid, s); h = s['hull']; h.rotation_euler.z = yard.rotation_euler.z = math.radians(11.25 * s.get('face', 0)); objs = rk.parts(h) + rk.parts(yard); R = s.get('size', 1.4); P = cloud(objs); c, l = fit(reach(P, [0]), reach(P, [0], True), (R * 1.30, -R * 1.22, R * 1.22), margin=0.12); ss, ppu = (1, 200) if out else (2, k.PPU)
    k.frame(c, c, lift=l, ppu=ppu * ss); x = k._render(); img = grit.grade(k.downscale(x, ss) if ss > 1 else x, 0.82, 1.0); x = k.shadow_pass(objs); sh = np.clip(((k.downscale(x, ss) if ss > 1 else x)[..., 3] - 0.06) / 0.94, 0, 1) * 0.72; A = img[..., 3]; al = A + sh * (1 - A); w = np.maximum(al, 1e-5)[..., None]
    img = np.dstack([img[..., :3] * A[..., None] / w + np.array([0.07, 0.06, 0.06]) * ((sh * (1 - A))[..., None] / w), al]).astype(np.float32); img = k.bleed(rk.scorch(img, c, l, R * 1.18, sum(map(ord, uid)))); al = img[..., 3]
    if out: k.save_png(silt(img), f'{out}/{uid}_wreck_prev.png'); return
    e = max(al[0].max(), al[-1].max(), al[:, 0].max(), al[:, -1].max()); print('WARNING wreck reaches border', uid, e) if e > 0.1 else None; p = f'{a.UNITS}/{uid}'; k.save_png(img, p + '_wreck.png'); meta = json.load(open(p + '.json')); meta['wreck'] = dict(cell=c, lift=l); a.write_json(uid, meta)

def silt(img): g = np.array([0.722, 0.659, 0.561], np.float32); return np.dstack([img[..., :3] * img[..., 3:4] + g * (1 - img[..., 3:4]), np.ones(img.shape[:2], np.float32)])
def preview(uid, out, at=(3, 13, 27), ppu=220, rel=14.0, samples=40):
    s = make(uid, samples); h, t = s['hull'], s.get('turret'); fixed = s.get('static'); tiles = []
    if 'rotor' in s:
        for m in s['rotor']['mounts']: r = k.root('rotor'); r.parent = h; r.location = m; s['rotor']['build'](r); rk.settle(r)
    if t: t.parent = h; t.location = s['mount']; t.rotation_euler = (0, 0, math.radians(rel))
    P = cloud(rk.parts(h)); c, l = fit(reach(P, at)); c += 0.25; l -= 0.1; bpy.ops.mesh.primitive_plane_add(size=80); bpy.context.object.is_shadow_catcher = True; k.frame(c, c, lift=l, ppu=ppu)
    for i in at:
        if fixed and t: t.rotation_euler.z = math.radians(i * 11.25)
        else: h.rotation_euler = (0, 0, i * math.pi / 16)
        tiles.append(silt(grit.grade(k._render())))
    k.save_png(np.concatenate(tiles, 1), f'{out}/{uid}_prev.png')

def boss(uid, mode, out=None, only=None):
    """Bosses are several sheets each and bring their own exporters; this only puts them behind the same command line."""
    B = module(uid); n = uid.replace('old_', ''); B.UNITS = a.UNITS
    if mode in ('preview', 'wreckprev'):
        st = 'wreck' if mode == 'wreckprev' else 'ok'; B.fresh(24); r = getattr(B, 'build_' + n)(st); h = r[0]; B.settle(h); p = f'{out}/{uid}{"_wreck" if st == "wreck" else ""}_prev.png'
        if n == 'marrow': B.look(h, p, 18.4, 11.2, 0.75, [0], 90, centre=(0, 0)); return
        t = r[1]; B.settle(t); t.parent = h
        if st == 'ok': t.matrix_basis = B.about((0, 0, 0), 0, 0, 12, B.MOUNT)
        B.look(h, p, 10.5, 10.5, 0.6, [30, 210], 90, 2); return
    f = getattr(B, 'export_' + n); every = inspect.signature(f).parameters['what'].default; f(only or {'--wreck': ['wreck'], '--wrecks': ['wreck'], '--all': list(every)}.get(mode) or [w for w in every if w != 'wreck'])

if __name__ == '__main__':
    av = k.args(); opt = {x[2:].split('=')[0]: x.split('=')[1] for x in av if x.startswith('--') and '=' in x}; flags = [x for x in av if x.startswith('--') and '=' not in x]; rest = [x for x in av if not x.startswith('--')]; mode, out = (flags or ['--hull'])[0], None
    if rest and rest[0] in ('preview', 'wreckprev'): mode, out = rest[0], os.path.abspath(rest[1]); rest = rest[2:]; os.makedirs(out, exist_ok=True)
    kw = {}
    if 'to' in opt: a.UNITS = os.path.abspath(opt['to']); os.makedirs(a.UNITS, exist_ok=True)
    if 'at' in opt: kw['at'] = [int(x) for x in opt['at'].split(',')]
    for q, f in (('ppu', int), ('rel', float), ('samples', int)):
        if q in opt: kw[q] = f(opt[q])
    for uid in rest or IDS:
        t0 = time.time()
        if uid in BOSS: boss(uid, mode, out, opt['only'].split(',') if 'only' in opt else None)
        elif mode == 'preview': preview(uid, out, **kw)
        elif mode == 'wreckprev': wreck(uid, out)
        else:
            if mode in ('--hull', '--all'): export(uid)
            if mode in ('--wreck', '--wrecks', '--all'): wreck(uid)
        print('DONE', mode, uid, round(time.time() - t0, 1), 's', flush=True)
