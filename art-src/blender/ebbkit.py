"""Shared Blender kit for EBBFALL sprites.

Every sprite in the game goes through this file so projection, light and sheet layout always match.

Projection: orthographic camera looking north (+Y) and down at 55 degrees, image stretched vertically by 1/sin(55)
so the ground plane maps 1:1 to the screen. A thing at ground (x, y) with height z is drawn at (x, y + 0.7002 z).
Light: hard low sun from the north-west (upper left) and a weak cold sky, so shadows fall sharp and deep to the south-east. Never change it per model.

Model conventions: 1 Blender unit = 1 game unit (about a metre). Vehicles face +X, centred on the origin, wheels on z=0.

Run scripts as: blender -b --python-exit-code 1 --python art-src/blender/<script>.py -- [args]
"""
import bpy, math, os, sys, json, tempfile
from mathutils import Matrix, Vector
import numpy as np

ELEV = math.radians(55.0); K = 1.0 / math.tan(ELEV); PPU = 64; HEADINGS = 32
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")); ART = os.path.join(ROOT, "game/Assets/Ebbfall/Resources/Art")

# ---------------------------------------------------------------- palette
def srgb(h):
    h = h.lstrip('#'); v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) for c in v) + (1.0,)
PAL = {k: srgb(v) for k, v in dict(ink='#14202B', deep='#0D1620', salt='#F1E9DA', bone='#D9CDB6', rust='#D9532C', brass='#E0A33A', tide='#1E8C8A',
       foam='#8FD3C8', cobalt='#3E5BD9', ceramic='#E8EDF2', rubber='#23262A', steel='#7C858C', darksteel='#3A4248', rope='#B99A63', wood='#8A6A48', oxide='#8A4527').items()}

# ---------------------------------------------------------------- scene
def reset(samples=48, sun=4.3, sky=0.34):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene
    s.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences
    try:
        p.compute_device_type = 'METAL'; p.get_devices()
        for d in p.devices: d.use = True
        s.cycles.device = 'GPU'
    except Exception: pass
    s.cycles.samples = samples; s.cycles.use_denoising = True; s.cycles.max_bounces = 5; s.render.use_persistent_data = True
    s.render.film_transparent = True; s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'
    s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'; s.render.image_settings.compression = 15
    w = bpy.data.worlds.new('W'); s.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.50, 0.60, 0.74, 1); bg.inputs[1].default_value = sky
    l = bpy.data.lights.new('Sun', 'SUN'); l.energy = sun; l.angle = math.radians(0.6); l.color = (1.0, 0.91, 0.78); so = bpy.data.objects.new('Sun', l); s.collection.objects.link(so)
    # travels toward +X -Y and down: upper-left light, lower-right shadow, 48 degrees high
    d = Vector((0.72, -0.69, -1.11)).normalized(); so.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    c = bpy.data.cameras.new('Cam'); c.type = 'ORTHO'; c.clip_end = 400; co = bpy.data.objects.new('Cam', c); s.collection.objects.link(co); s.camera = co
    co.rotation_euler = (math.pi / 2 - ELEV, 0, 0)
    return s

def frame(width_units, height_units, center=(0, 0), lift=0.0, ppu=PPU):
    """Aim the camera so the image covers width x height ground units. `lift` raises the view centre (units of screen Y) for tall things."""
    s = bpy.context.scene; cam = s.camera; px, py = round(width_units * ppu), round(height_units * ppu)
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = px, py, 100
    s.render.pixel_aspect_x, s.render.pixel_aspect_y = 1.0 / math.sin(ELEV), 1.0      # pixels are sin(55) as tall as wide: ground becomes square
    cam.data.sensor_fit = 'HORIZONTAL'; cam.data.ortho_scale = width_units
    look = Vector((center[0], center[1] + lift, 0)); back = Vector((0, -math.cos(ELEV), math.sin(ELEV))) * 100
    cam.location = look + back

def root(name='root'):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); return e

# ---------------------------------------------------------------- materials
def mat(name, color, rough=0.6, metal=0.0, wear=0.0, wear_color=None, dirt=0.0, dirt_color=None, emit=0.0, bump=0.0, scale=3.0):
    """Painted / worn surface. wear: 0..1 chipped bright edges. dirt: 0..1 salt and grime settled low and in corners."""
    key = name
    if key in bpy.data.materials: return bpy.data.materials[key]
    m = bpy.data.materials.new(key); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links; b = N['Principled BSDF']
    col = PAL[color] if isinstance(color, str) and color in PAL else srgb(color) if isinstance(color, str) else color
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Base Color'].default_value = col
    tc = N.new('ShaderNodeTexCoord'); out = None
    noise = N.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = scale; noise.inputs['Detail'].default_value = 8; noise.inputs['Roughness'].default_value = 0.65; L.new(tc.outputs['Object'], noise.inputs['Vector'])
    # broad tonal variation so nothing is flat
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs[0].default_value = 0.55; mix.inputs[6].default_value = col
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position = 0.3; ramp.color_ramp.elements[0].color = (0.55, 0.55, 0.58, 1); ramp.color_ramp.elements[1].position = 0.72; L.new(noise.outputs[0], ramp.inputs[0]); L.new(ramp.outputs[0], mix.inputs[7]); out = mix.outputs[2]
    if dirt > 0:
        ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.35; inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; L.new(ao.outputs['AO'], inv.inputs[1])
        geo = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], sep.inputs[0]); low = N.new('ShaderNodeMapRange'); low.inputs[1].default_value = 0.0; low.inputs[2].default_value = 0.9; low.inputs[3].default_value = 0.9; low.inputs[4].default_value = 0.0; L.new(sep.outputs[2], low.inputs[0])
        add = N.new('ShaderNodeMath'); add.operation = 'ADD'; L.new(inv.outputs[0], add.inputs[0]); L.new(low.outputs[0], add.inputs[1]); mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; L.new(add.outputs[0], mul.inputs[0]); L.new(noise.outputs[0], mul.inputs[1]); sc = N.new('ShaderNodeMath'); sc.operation = 'MULTIPLY'; sc.use_clamp = True; sc.inputs[1].default_value = dirt * 1.9; L.new(mul.outputs[0], sc.inputs[0])
        dm = N.new('ShaderNodeMix'); dm.data_type = 'RGBA'; dm.inputs[7].default_value = dirt_color or PAL['bone']; L.new(out, dm.inputs[6]); L.new(sc.outputs[0], dm.inputs[0]); out = dm.outputs[2]
    if wear > 0:
        bev = N.new('ShaderNodeBevel'); bev.samples = 4; bev.inputs['Radius'].default_value = 0.045; geo2 = N.new('ShaderNodeNewGeometry'); dot = N.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'; L.new(bev.outputs[0], dot.inputs[0]); L.new(geo2.outputs['Normal'], dot.inputs[1])
        mr = N.new('ShaderNodeMapRange'); mr.inputs[1].default_value = 0.995; mr.inputs[2].default_value = 0.9; mr.inputs[3].default_value = 0; mr.inputs[4].default_value = 1; L.new(dot.outputs['Value'], mr.inputs[0])
        n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 9; n2.inputs['Detail'].default_value = 6; L.new(tc.outputs['Object'], n2.inputs['Vector']); r2 = N.new('ShaderNodeMapRange'); r2.inputs[1].default_value = 0.62 - wear * 0.25; r2.inputs[2].default_value = 0.7 - wear * 0.2; L.new(n2.outputs[0], r2.inputs[0])
        m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; L.new(mr.outputs[0], m2.inputs[0]); L.new(r2.outputs[0], m2.inputs[1]); wm = N.new('ShaderNodeMix'); wm.data_type = 'RGBA'; wm.inputs[7].default_value = wear_color or PAL['steel']; L.new(out, wm.inputs[6]); L.new(m2.outputs[0], wm.inputs[0]); out = wm.outputs[2]
    L.new(out, b.inputs['Base Color'])
    if bump > 0: bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; L.new(noise.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    if emit > 0: b.inputs['Emission Color'].default_value = col; b.inputs['Emission Strength'].default_value = emit
    return m

# ---------------------------------------------------------------- modelling helpers (all return the object, parented to `parent`)
def _finish(o, m, parent, loc, rot, bevel, seg=2):
    if m: o.data.materials.clear(); o.data.materials.append(m)
    o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]
    if bevel > 0: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'; b.harden_normals = False
    if parent: o.parent = parent
    for p in o.data.polygons: p.use_smooth = True
    if len(o.data.polygons): o.data.set_sharp_from_angle(angle=math.radians(38))
    return o
def box(size, loc, m, parent, rot=(0, 0, 0), bevel=0.04, taper=(1, 1)):
    """Box; taper scales the top face in x,y for sloped armour."""
    x, y, z = [a / 2 for a in size]; tx, ty = taper; v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x * tx, -y * ty, z), (x * tx, -y * ty, z), (x * tx, y * ty, z), (-x * tx, y * ty, z)]
    me = bpy.data.meshes.new('box'); me.from_pydata(v, [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); me.update()
    o = bpy.data.objects.new('box', me); bpy.context.scene.collection.objects.link(o); return _finish(o, m, parent, loc, rot, bevel)
def cyl(r, h, loc, m, parent, axis='Z', rot=(0, 0, 0), bevel=0.02, verts=28, r2=None):
    """Cylinder or cone (r2 = far radius) centred on loc, along an axis."""
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r if r2 is None else r2, depth=h); o = bpy.context.object
    base = {'Z': (0, 0, 0), 'X': (0, 90, 0), 'Y': (-90, 0, 0)}[axis]; return _finish(o, m, parent, loc, [a + b for a, b in zip(base, rot)], bevel)
def sph(r, loc, m, parent, scale=(1, 1, 1), seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=seg, ring_count=seg // 2); o = bpy.context.object; o.scale = scale; return _finish(o, m, parent, loc, (0, 0, 0), 0)
def torus(R, r, loc, m, parent, axis='Z', rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=32, minor_segments=10); o = bpy.context.object; base = {'Z': (0, 0, 0), 'X': (0, 90, 0), 'Y': (90, 0, 0)}[axis]; return _finish(o, m, parent, loc, [a + b for a, b in zip(base, rot)], 0)
def prism(outline, height, loc, m, parent, rot=(0, 0, 0), bevel=0.04, axis='Z', top=1.0):
    """Extrude a 2D outline [(a,b),...] (counter-clockwise). axis Z: plan view in XY. axis Y: side profile in XZ, extruded across the vehicle."""
    n = len(outline); h = height / 2; cx = sum(p[0] for p in outline) / n; cy = sum(p[1] for p in outline) / n
    lo = [(a, b, -h) for a, b in outline]; hi = [(cx + (a - cx) * top, cy + (b - cy) * top, h) for a, b in outline]; v = lo + hi
    if axis == 'Y': v = [(a, -c, b) for a, b, c in v]
    f = [tuple(reversed(range(n))), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    me = bpy.data.meshes.new('prism'); me.from_pydata(v, [], f); me.update(); o = bpy.data.objects.new('prism', me); bpy.context.scene.collection.objects.link(o); return _finish(o, m, parent, loc, rot, bevel)
def tube(points, r, m, parent):
    """Pipe, rope, cable or rail through a list of 3D points."""
    c = bpy.data.curves.new('tube', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 3; s = c.splines.new('POLY'); s.points.add(len(points) - 1)
    for p, q in zip(s.points, points): p.co = (*q, 1)
    o = bpy.data.objects.new('tube', c); bpy.context.scene.collection.objects.link(o); c.materials.append(m); o.parent = parent; return o
def wheel(r, w, loc, parent, tyre=None, hub=None):
    t = tyre or mat('rubber', 'rubber', 0.9, dirt=0.5); cyl(r, w, loc, t, parent, 'Y', bevel=min(0.08, r * 0.2)); cyl(r * 0.55, w * 1.06, loc, hub or mat('hub', 'darksteel', 0.5, 0.6, dirt=0.4), parent, 'Y', bevel=0.02)

# ---------------------------------------------------------------- rendering
def _pixels(path):
    img = bpy.data.images.load(path, check_existing=False); w, h = img.size; a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a); bpy.data.images.remove(img); return a.reshape(h, w, 4)[::-1].copy()
def _render():
    p = os.path.join(tempfile.gettempdir(), f'ebb_{os.getpid()}.png'); bpy.context.scene.render.filepath = p; bpy.ops.render.render(write_still=True); return _pixels(p)
def save_png(arr, path):
    """arr: H x W x 4 float 0..1, top row first, straight alpha, sRGB values."""
    os.makedirs(os.path.dirname(path), exist_ok=True); h, w = arr.shape[:2]; img = bpy.data.images.new('o', w, h, alpha=True); img.alpha_mode = 'STRAIGHT'; img.pixels.foreach_set(np.ascontiguousarray(arr[::-1], np.float32).ravel()); img.filepath_raw = path; img.file_format = 'PNG'; img.save(); bpy.data.images.remove(img); print('SAVED', path, w, h)
def bleed(a, n=3):
    """Push edge colour into transparent pixels so bilinear filtering never shows dark fringes."""
    rgb, al = a[..., :3].copy(), a[..., 3]; known = al > 0.02
    for _ in range(n):
        acc = np.zeros_like(rgb); cnt = np.zeros(al.shape, np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): k = np.roll(known, (dy, dx), (0, 1)); acc += np.roll(rgb, (dy, dx), (0, 1)) * k[..., None]; cnt += k
        new = ~known & (cnt > 0); rgb[new] = acc[new] / cnt[new][:, None]; known |= new
    return np.dstack([rgb, al])
_catcher = None
def _shadow_mode(on, objs):
    global _catcher
    if on and _catcher is None:
        bpy.ops.mesh.primitive_plane_add(size=200); _catcher = bpy.context.object; _catcher.is_shadow_catcher = True
    if _catcher: _catcher.hide_render = not on
    for o in objs:
        if hasattr(o, 'visible_camera'): o.visible_camera = not on
def meshes(r): return [o for o in r.children_recursive if o.type in {'MESH', 'CURVE'}]
def shadow_pass(objs, blur=0):
    _shadow_mode(True, objs); s = bpy.context.scene; k = s.cycles.samples; s.cycles.samples = 24; a = _render(); s.cycles.samples = k; _shadow_mode(False, objs)
    al = np.clip(a[..., 3] * 1.0, 0, 1); al[al < 0.03] = 0; return np.dstack([np.zeros(al.shape + (3,), np.float32), al.astype(np.float32)])
def downscale(a, f):
    h, w = a.shape[0] // f * f, a.shape[1] // f * f; b = a[:h, :w].reshape(h // f, f, w // f, f, 4); al = b[..., 3:4]; s = al.sum((1, 3)); c = (b[..., :3] * al).sum((1, 3)) / np.maximum(s, 1e-5); return np.dstack([c, s / (f * f)])

def heading_sheet(r, cell_units, lift=0.0, shadow=False, cols=8, ss=1):
    """32 headings of everything under `r`, row-major from the top-left. Frame i faces i*11.25 deg CCW from east.
    All headings are instanced on one grid and rendered in a single image, so keep a little empty margin in each cell."""
    s = bpy.context.scene; rows = HEADINGS // cols; n = round(cell_units * PPU); W, H = cols * cell_units, rows * cell_units; col = bpy.data.collections.new('sheet'); members = [r] + list(r.children_recursive)
    for o in members: col.objects.link(o)
    inst = []
    for i in range(HEADINGS):
        y, x = divmod(i, cols); e = bpy.data.objects.new('inst', None); e.instance_type = 'COLLECTION'; e.instance_collection = col; e.location = ((x + 0.5) * cell_units - W / 2, H / 2 - (y + 0.5) * cell_units, 0); e.rotation_euler = (0, 0, i * 2 * math.pi / HEADINGS); s.collection.objects.link(e); inst.append(e)
    parked = [(o, list(o.users_collection)) for o in members]                # the originals themselves must not render
    for o, cs in parked:
        for c in cs:
            if c is not col: c.objects.unlink(o)
    frame(W, H, lift=lift, ppu=PPU * ss); a = _render(); a = downscale(a, ss) if ss > 1 else a; a = a[:rows * n, :cols * n]; sh = None
    for i in range(HEADINGS):
        y, x = divmod(i, cols); c = a[y * n:(y + 1) * n, x * n:(x + 1) * n, 3]; edge = max(c[0].max(), c[-1].max(), c[:, 0].max(), c[:, -1].max())
        if edge > 0.1: print(f'WARNING heading {i} touches its cell border: increase cell or adjust lift'); break
    if shadow: frame(W, H, lift=lift, ppu=PPU * ss); sh = downscale(shadow_pass(meshes(r)), 2 * ss)
    for e in inst: bpy.data.objects.remove(e)
    for o, cs in parked:
        for c in cs:
            if c is not col: c.objects.link(o)
    bpy.data.collections.remove(col); return bleed(a), sh

def export_unit(uid, hull, cell, turret=None, turret_cell=None, mount=(0, 0, 1.0), muzzles=((1.2, 0, 0.2),), lift=0.0, turret_lift=0.0, extra=None, ss=1):
    """Write <uid>_hull.png, _shadow.png, _turret.png and <uid>.json. Model the turret around its own origin: the pivot axis is x=y=0 and z=0 is the
    mount plane. The game draws it at hull position + rotated mount xy + mount z * 0.7002 in screen Y. muzzles are turret-local (or hull-local with no turret)."""
    d = os.path.join(ART, 'Units'); meta = dict(id=uid, ppu=PPU, headings=HEADINGS, cols=8, hull=dict(cell=cell, lift=lift), mount=list(mount), muzzles=[list(m) for m in muzzles])
    if turret:
        for o in meshes(turret): o.hide_render = True
    s, sh = heading_sheet(hull, cell, lift, True, ss=ss); save_png(s, f'{d}/{uid}_hull.png'); save_png(sh, f'{d}/{uid}_shadow.png')
    if turret:
        for o in meshes(turret): o.hide_render = False
        for o in meshes(hull): o.hide_render = True
        t, _ = heading_sheet(turret, turret_cell or cell, turret_lift, ss=ss); save_png(t, f'{d}/{uid}_turret.png'); meta['turret'] = dict(cell=turret_cell or cell, lift=turret_lift)
        for o in meshes(hull): o.hide_render = False
    meta.update(extra or {}); json.dump(meta, open(f'{d}/{uid}.json', 'w'), indent=1)

def export_prop(pid, r, width, height, lift=0.0, solid=None, hp=0, states=None, flat=False, ss=2, extra=None, variant=''):
    """Single static sprite + shadow. width/height: ground units covered by the image; lift raises the view centre for tall props.
    solid: footprint, {'circle': r} or {'box': [w, h]} or {'boxes': [[cx, cy, w, h], ...]}, or None for walk-through. flat: drawn as a decal."""
    d = os.path.join(ART, 'Props'); frame(width, height, lift=lift, ppu=PPU * ss); a = bleed(downscale(_render(), ss)); save_png(a, f'{d}/{pid}{variant}.png')
    if not flat: save_png(downscale(shadow_pass(meshes(r)), 2 * ss), f'{d}/{pid}{variant}_shadow.png')
    if not variant: json.dump(dict(id=pid, ppu=PPU, w=width, h=height, lift=lift, solid=solid, hp=hp, states=states or [], flat=flat, **(extra or {})), open(f'{d}/{pid}.json', 'w'), indent=1)

def preview(r, out, cell=5, lift=0.3, angles=(0, 6, 13, 21, 28), ppu=160):
    """Contact sheet at high zoom for checking a model by eye before exporting."""
    frame(cell, cell, lift=lift, ppu=ppu); s = []
    for i in angles: r.rotation_euler = (0, 0, i * 2 * math.pi / HEADINGS); a = _render(); g = np.array([0.72, 0.66, 0.56], np.float32); s.append(a[..., :3] * a[..., 3:4] + g * (1 - a[..., 3:4]))
    r.rotation_euler = (0, 0, 0); b = np.concatenate(s, 1); save_png(np.dstack([b, np.ones(b.shape[:2], np.float32)]), out)
def args(): return sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
