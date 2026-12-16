"""Halyard rigs: preview, export, wrecks.

blender -b --python-exit-code 1 --python art-src/blender/rigs.py -- preview <out dir> <ids...>
blender -b --python-exit-code 1 --python art-src/blender/rigs.py -- export <ids...>        (no ids: all)
blender -b --python-exit-code 1 --python art-src/blender/rigs.py -- wreck <ids...>
"""
import sys, os, importlib, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rigs_kit import *
import rigs_kit as rk
import gritkit; from grit import grade        # the worn look: materials, parts and finish shared by every model
IDS = ['kestrel', 'bulwark', 'sandpiper', 'anvil', 'lamprey', 'petrel', 'tanker', 'hauler']; OUT = os.path.join(k.ART, 'Units')
MODELS = {u: importlib.import_module('rigs_' + u) for u in IDS}        # all up front, so editing one model never disturbs a running batch

def fresh(samples):
    """Empty scene on the GPU alone: sharing tiles with a busy CPU makes every render wait for its slowest half."""
    k.reset(samples); k._catcher = None; c = bpy.context.scene.cycles; c.adaptive_threshold = 0.03; c.denoising_use_gpu = True
    for d in bpy.context.preferences.addons['cycles'].preferences.devices: d.use = d.type != 'CPU'

def make(uid, samples=64, **kw):
    fresh(samples); RNG.seed(sum(map(ord, uid))); s = MODELS[uid].build(**kw)
    for r in (s['hull'], s.get('turret')):
        if r: settle(r)
    return s

def look(uid, out, angles=(3, 13, 27), ppu=220, **kw):
    """Contact sheet on silt with real shadows, turret mounted and pointing a little off the hull."""
    s = make(uid, 40, **kw); h, t = s['hull'], s.get('turret')
    if t: t.parent = h; t.location = s['mount']; t.rotation_euler = (0, 0, D(14))
    bpy.ops.mesh.primitive_plane_add(size=80); p = bpy.context.object; p.is_shadow_catcher = True; c, l = fit(extent(h)); c -= 0.75; k.frame(c, c, lift=l, ppu=ppu); g = np.array(srgb_bytes('#B8A88F'), np.float32); tiles = []
    for i in angles: h.rotation_euler = (0, 0, i * 2 * math.pi / 32); a = k._render(); a = grade(a); tiles.append(a[..., :3] * a[..., 3:4] + g * (1 - a[..., 3:4]))
    b = np.concatenate(tiles, 1); k.save_png(np.dstack([b, np.ones(b.shape[:2], np.float32)]), f'{out}/{uid}{"_dep" if kw.get("deployed") else ""}_prev.png')
def srgb_bytes(h): h = h.lstrip('#'); return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]


# ---------------------------------------------------------------- export
def extent(r, cast=True, deg=None):
    """Screen reach over every heading of the model, and of its shadow when cast: (half width, lowest, highest)."""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); P, G = [], []
    for o in parts(r):
        e = o.evaluated_get(dg); me = e.to_mesh(); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); w = np.array(o.matrix_world, np.float32); q = v.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]; e.to_mesh_clear(); (G if o.get('ghost') else P).append(q)
    P = np.concatenate(P); A = np.concatenate([P] + G); X, lo, hi = 0, 9, -9
    for i in range(32) if deg is None else [deg / 11.25]:
        c, s = math.cos(i * math.pi / 16), math.sin(i * math.pi / 16)
        for Q, dx, dy in [(P, 0, 0.7002)] + ([(A, 0.649, -0.622)] if cast else []): x = Q[:, 0] * c - Q[:, 1] * s + dx * Q[:, 2]; y = Q[:, 0] * s + Q[:, 1] * c + dy * Q[:, 2]; X = max(X, np.abs(x).max()); lo, hi = min(lo, y.min()), max(hi, y.max())
    return X, lo, hi
def fit(*ex):
    """Smallest cell (in quarter units) and the lift that hold all the extents."""
    X, lo, hi = max(e[0] for e in ex), min(e[1] for e in ex), max(e[2] for e in ex); return math.ceil((max(2 * X, hi - lo) + 0.14) * 4) / 4, round(float(hi + lo) / 2, 2)
def _hide(r, on):
    for o in parts(r): o.hide_render = on
def _shadow_only(o): o.visible_camera = False; o['ghost'] = True; return o
def _edges(a, cell, name):
    n = round(cell * k.PPU * a.shape[0] / (4 * cell * k.PPU)); 
    for i in range(32):
        y, x = divmod(i, 8); c = a[y * n:(y + 1) * n, x * n:(x + 1) * n, 3]; e = max(c[0].max(), c[-1].max(), c[:, 0].max(), c[:, -1].max())
        if e > 0.1: print(f'WARNING {name} heading {i} reaches its cell border ({e:.2f})'); return
def _sheet(r, cell, lift, shadow, ss):
    """heading_sheet, plus shadow-only stand-ins that must stay out of the camera's sight."""
    for o in parts(r):
        if o.get('ghost'): o.visible_camera = False
    a, sh = k.heading_sheet(r, cell, lift, shadow, ss=ss)
    if sh is not None: sh[..., 3] = np.clip((sh[..., 3] - 0.10) / 0.90, 0, 1); _edges(sh, cell, 'shadow')       # trim the catcher's faint wide halo
    return grade(a), sh

def export(uid, ss=2, samples=28):
    more = []
    if uid == 'anvil': s = make(uid, samples, deployed=True); more.append(extent(s['hull']))       # legs-out sheet shares the hull's cell, so measure it first
    s = make(uid, samples); h, t = s['hull'], s.get('turret'); d = OUT; mount = s['mount']
    meta = dict(id=uid, ppu=k.PPU, headings=32, cols=8, hull=dict(cell=s['cell'], lift=s['lift']), mount=list(mount), muzzles=[[round(c, 3) for c in m] for m in s['muzzles']], lamps=[list(l) for l in s['lamps']])
    for key in ('muzzles2', 'exhausts'):
        if key in s: meta[key] = [list(p) for p in s[key]]
    if t:       # the turret is a separate sprite, so a plain drum stands in for it: grounds it on the deck and fills out the cast shadow
        r, z = s['drum']; _hide(t, True); g = _shadow_only(cyl(r, z, (mount[0], mount[1], mount[2] + z / 2 + 0.02), T.ink, h))
    cell, lift = fit(extent(h), *more); meta['hull'] = dict(cell=cell, lift=lift)
    if t: tcell, tlift = fit(extent(t, False))
    print('FIT', uid, cell, lift, (tcell, tlift) if t else ''); a, sh = _sheet(h, cell, lift, True, ss); k.save_png(a, f'{d}/{uid}_hull.png'); k.save_png(sh, f'{d}/{uid}_shadow.png')
    if t: _hide(h, True); _hide(t, False); a, _ = _sheet(t, tcell, tlift, False, ss); k.save_png(a, f'{d}/{uid}_turret.png'); meta['turret'] = dict(cell=tcell, lift=tlift)
    if uid == 'anvil':
        s2 = make(uid, samples, deployed=True); _hide(s2['turret'], True); r, z = s2['drum']; _shadow_only(cyl(r, z, (mount[0], mount[1], mount[2] + z / 2 + 0.02), T.ink, s2['hull'])); a, sh = _sheet(s2['hull'], cell, lift, True, ss); meta['deployed'] = True; k.save_png(a, f'{d}/{uid}_deployed.png'); k.save_png(sh, f'{d}/{uid}_deployed_shadow.png')
    if uid == 'petrel': meta['rotor'] = rotor(f'{d}/{uid}_rotor.png')
    meta['wreck'] = wreck(uid, f'{d}/{uid}_wreck.png'); json.dump(meta, open(f'{d}/{uid}.json', 'w'), indent=1); print('EXPORTED', uid)

WRECK_HEADING = 1.6        # a little off square, so a dead machine never lines up with the screen
SHADOW = 0.72              # the strength the game gives every other cast shadow
def wreck(uid, path, ss=2, samples=40, ppu=k.PPU, ground=False):
    """One burnt-out image, nose a little north of east, with cast shadow and scorched ground baked in. ground: paint it over plain silt, for looking at."""
    s = make(uid, samples); s['id'] = uid; yard = burn(s); h = s['hull']; settle(h); yard.rotation_euler.z = h.rotation_euler.z = D(WRECK_HEADING * 11.25); objs = parts(h) + parts(yard); R = s.get('size', 1.4); c, l = fit(extent(h, True, 0), extent(yard, True, 0), (R * 1.30, -R * 1.22, R * 1.22)); k.frame(c, c, lift=l, ppu=ppu * ss); a = grade(k.downscale(k._render(), ss), 0.82, 1.0); sh = k.downscale(k.shadow_pass(objs), ss)[..., 3] * SHADOW
    A = a[..., 3]; out = A + sh * (1 - A); img = np.dstack([a[..., :3] * A[..., None] / np.maximum(out, 1e-5)[..., None] + np.array([0.07, 0.06, 0.06]) * (sh * (1 - A) / np.maximum(out, 1e-5))[..., None], out]).astype(np.float32); img = k.bleed(scorch(img, c, l, R * 1.18, sum(map(ord, uid)))); al = img[..., 3]
    if ground: img = np.dstack([img[..., :3] * al[..., None] + np.array(srgb_bytes('#A89A82'), np.float32) * (1 - al[..., None]), np.ones(al.shape, np.float32)])
    e = max(al[0].max(), al[-1].max(), al[:, 0].max(), al[:, -1].max()); print('WARNING wreck reaches border', uid, e) if e > 0.1 else None; k.save_png(img, path); return dict(cell=c, lift=l)

def rotor(path, frames=8, subs=18, sweep=34.0, ss=2):
    """Main rotor strip. Each frame averages `subs` blade angles over `sweep` degrees, weighted toward the leading edge; frames advance 180/frames degrees (two blades, so the loop is seamless)."""
    import rigs_petrel as rp; fresh(24); r = rp.rotor_blade(); settle(r); cell = 3.0; cols, rows = subs, frames; col = bpy.data.collections.new('rot'); sc = bpy.context.scene
    for o in [r] + list(r.children_recursive): col.objects.link(o); sc.collection.objects.unlink(o)
    W, H = cols * cell, rows * cell
    for f in range(frames):
        for j in range(subs): e = bpy.data.objects.new('i', None); e.instance_type = 'COLLECTION'; e.instance_collection = col; e.location = ((j + 0.5) * cell - W / 2, H / 2 - (f + 0.5) * cell, 0); e.rotation_euler = (0, 0, D(f * 180 / frames - sweep * j / (subs - 1))); sc.collection.objects.link(e)
    k.frame(W, H, ppu=k.PPU * ss); a = k.downscale(k._render(), ss); n = round(cell * k.PPU); out = []; w = np.linspace(1.0, 0.12, subs) ** 1.4; w /= w.sum(); yy, xx = np.mgrid[0:n, 0:n]; rad = np.hypot(xx - n / 2 + 0.5, yy - n / 2 + 0.5) / k.PPU
    for f in range(frames):
        t = a[f * n:(f + 1) * n].reshape(n, subs, n, 4).transpose(1, 0, 2, 3); al = (t[..., 3] * w[:, None, None]).sum(0); rgb = (t[..., :3] * t[..., 3:4] * w[:, None, None, None]).sum(0) / np.maximum(al, 1e-4)[..., None]; al = np.clip(al * 2.0, 0, 0.95)
        haze = np.where(rad < rp.ROTOR_R, 0.07 + 0.05 * (np.abs(rad - rp.ROTOR_R * 0.92) < 0.07), 0) * np.clip((rp.ROTOR_R - rad) * k.PPU, 0, 1); tot = al + haze * (1 - al); rgb = (rgb * al[..., None] + 0.62 * (haze * (1 - al))[..., None]) / np.maximum(tot, 1e-4)[..., None]; out.append(k.bleed(np.dstack([rgb, tot]).astype(np.float32)))
    strip = np.concatenate(out, 1); k.save_png(strip, path); sh = k.downscale(strip, 2); sh[..., :3] = 0; sh[..., 3] = np.clip(sh[..., 3] * 1.1, 0, 1); k.save_png(sh, path.replace('_rotor', '_rotor_shadow')); return dict(cell=cell, frames=frames, cols=frames, fps=24, mount=[round(c, 3) for c in rp.MAST])

if __name__ == '__main__':
    a = k.args(); mode = a[0] if a else 'export'; ids = a[1:] or IDS
    if mode == 'preview':
        for uid in a[2:]: T0 = time.time(); look(uid.split('+')[0], a[1], **(dict(deployed=True) if '+' in uid else {})); print('TIME', uid, round(time.time() - T0, 1))
    if mode == 'peek':          # quick wreck / rotor look: peek <out dir> <ids>
        for uid in a[2:]: rotor(f'{a[1]}/peek_rotor.png') if uid == 'rotor' else wreck(uid, f'{a[1]}/{uid}_wreck_peek.png', ss=1, ppu=160, samples=24, ground=True)
    if mode == 'export':
        for uid in ids: T0 = time.time(); export(uid); print('TIME', uid, round(time.time() - T0, 1))
    if mode == 'wreck':
        for uid in ids: p = f'{OUT}/{uid}.json'; meta = json.load(open(p)); meta['wreck'] = wreck(uid, f'{OUT}/{uid}_wreck.png'); json.dump(meta, open(p, 'w'), indent=1)
    if mode == 'rotor': p = f'{OUT}/petrel.json'; meta = json.load(open(p)); meta['rotor'] = rotor(f'{OUT}/petrel_rotor.png'); json.dump(meta, open(p, 'w'), indent=1)
