"""Camera, light, backdrop and film finish shared by every portrait."""
import bpy, math, os, time, numpy as np
from mathutils import Vector
import portraits_mat as M

W, H = 768, 960; ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); WORK = os.path.join(ROOT, '.work', 'gportraits'); OUT = os.path.join(ROOT, 'game', 'Assets', 'Ebbfall', 'Resources', 'Art', 'Portraits')

def reset(samples=96):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices()
    for d in p.devices: d.use = True
    s.cycles.device = 'GPU'; s.cycles.samples = samples; s.cycles.use_adaptive_sampling = True; s.cycles.adaptive_threshold = 0.012; s.cycles.use_denoising = True; s.cycles.denoiser = 'OPENIMAGEDENOISE'; s.cycles.denoising_prefilter = 'ACCURATE'
    s.cycles.max_bounces = 8; s.cycles.transparent_max_bounces = 24; s.cycles.sample_clamp_indirect = 4; s.cycles.blur_glossy = 0.3; s.cycles.caustics_reflective = s.cycles.caustics_refractive = False; s.cycles_curves.shape = 'RIBBONS' if hasattr(s.cycles_curves, 'shape') else s.cycles_curves.shape; s.cycles_curves.subdivisions = 3
    s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_depth = '16'; s.render.image_settings.color_mode = 'RGBA'; s.render.film_transparent = False; s.render.filter_size = 1.35
    w = bpy.data.worlds.new('W'); s.world = w; w.use_nodes = True; ambient('#5A6676', 0.02); return s

def ambient(colour, k): b = bpy.context.scene.world.node_tree.nodes['Background']; b.inputs[0].default_value = M.srgb(colour); b.inputs[1].default_value = k

def camera(look=(0, 0.0, -0.02), dist=1.35, height=0.46, yaw=0, pitch=0, fstop=2.0, focus=None, shift=(0, 0), roll=0):
    """height: metres of scene covered by the frame at the look point. yaw: walk the camera round to the person's left."""
    s = bpy.context.scene; s.render.resolution_x, s.render.resolution_y = W, H; c = bpy.data.cameras.new('Cam'); o = bpy.data.objects.new('Cam', c); s.collection.objects.link(o); s.camera = o; look = Vector(look); a, b = math.radians(yaw), math.radians(pitch)
    o.location = look + Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))) * dist; q = (look - o.location).to_track_quat('-Z', 'Y'); o.rotation_euler = q.to_euler(); o.rotation_euler.rotate_axis('Z', math.radians(roll)); c.sensor_fit = 'VERTICAL'; c.sensor_height = 36; c.lens = 36 * dist / height; c.shift_x, c.shift_y = shift
    c.dof.use_dof = fstop > 0; c.dof.aperture_fstop = max(fstop, 0.1) ; c.dof.aperture_blades = 7; c.dof.focus_distance = (Vector(focus) - o.location).dot((look - o.location).normalized()) if focus is not None else dist; c.clip_start = 0.02; return o

def area(loc, look, size, watts, colour='#FFFFFF', size_y=None, spread=180, name='L', hide=True):
    l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.energy = watts; l.color = M.srgb(colour)[:3]; l.spread = math.radians(spread)
    if size_y: l.shape = 'RECTANGLE'; l.size_y = size_y
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = not hide; return o

def sphere_light(loc, r, watts, colour): l = bpy.data.lights.new('P', 'POINT'); l.shadow_soft_size = r; l.energy = watts; l.color = M.srgb(colour)[:3]; o = bpy.data.objects.new('P', l); bpy.context.scene.collection.objects.link(o); o.location = loc; return o

def card(w, h, loc, mat, look=None, name='card'):
    """Upright rectangle (flag, window, wall), facing -Y unless look is given."""
    me = bpy.data.meshes.new(name); me.from_pydata([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [], [(0, 1, 2, 3)]); me.update(); u = me.uv_layers.new(name='UVMap')
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): u.data[i].uv = c
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.location = loc; me.materials.append(mat)
    if look is not None: o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Y', 'Z').to_euler()
    return o

# --- images without PIL: Blender's own numpy round trip
def load(path):
    im = bpy.data.images.load(path, check_existing=False); im.colorspace_settings.name = 'Non-Color'; w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)[::-1].copy()
def save(a, path):
    h, w = a.shape[:2]; im = bpy.data.images.new('o', w, h, alpha=True); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; im.pixels.foreach_set(np.clip(a, 0, 1)[::-1].astype(np.float32).ravel()); im.filepath_raw = path; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)

def render(path, scale=1.0, samples=None, region=None):
    s = bpy.context.scene; s.render.resolution_percentage = round(100 * scale); s.render.filepath = path
    if samples: s.cycles.samples = samples
    s.render.use_border = s.render.use_crop_to_border = region is not None
    if region: s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = region
    t = time.time(); bpy.ops.render.render(write_still=True); print('render', os.path.basename(path), round(time.time() - t, 1), 's'); return path

def blur(a, r):
    """Gaussian by FFT with mirrored edges."""
    h, w = a.shape[:2]; p = int(r * 3) + 1; p = min(p, h - 1, w - 1); b = np.pad(a, ((p, p), (p, p)) + ((0, 0),) * (a.ndim - 2), 'reflect'); fy, fx = np.fft.fftfreq(b.shape[0])[:, None], np.fft.rfftfreq(b.shape[1])[None]; k = np.exp(-2 * (math.pi * r) ** 2 * (fx * fx + fy * fy)); k = k[..., None] if a.ndim == 3 else k; return np.fft.irfft2(np.fft.rfft2(b, axes=(0, 1)) * k, b.shape[:2], axes=(0, 1))[p:p + h, p:p + w]

def down(a, k):
    h, w = a.shape[0] // k * k, a.shape[1] // k * k; return a[:h, :w].reshape(h // k, k, w // k, k, -1).mean((1, 3))

def finish(a, seed=1, haze=(0.62, 0.60, 0.54), haze_amt=0.05, sat=0.80, grain=0.013, glow=0.16, vignette=0.55, edge=True, tint_lo=(0.96, 1.0, 1.05), tint_hi=(1.04, 1.0, 0.93), expo=1.0, centre=(0.5, 0.45)):
    """Film finish: halation, lifted salt-haze blacks, muted colour, grain, and a soft ragged fade to nothing at the border."""
    rng = np.random.default_rng(seed); h, w = a.shape[:2]; k = h / H; c = np.clip(a[..., :3], 0, 1).astype(np.float64) * expo; hot = np.clip(c - 0.62, 0, 1); c = c + glow * (blur(hot, 7 * k) * np.array([1.25, 0.95, 0.7]) + 0.6 * blur(hot, 32 * k) * np.array([1.2, 0.95, 0.8])); c = 1 - (1 - np.clip(c, 0, 1)) * (1 - haze_amt * np.array(haze))
    l = (c @ np.array([0.30, 0.59, 0.11]))[..., None]; c = l + (c - l) * sat; c = c * (np.array(tint_lo) * (1 - l) + np.array(tint_hi) * l); y, x = np.mgrid[0:h, 0:w]; u, v = (x / w - centre[0]) / 0.5, (y / h - centre[1]) / 0.58; r = np.sqrt(u * u + v * v); c = c * (1 - vignette * np.clip((r - 0.45) / 0.85, 0, 1) ** 1.6)[..., None]
    g = blur(rng.normal(0, 1, (h, w)), 0.45 * k); g /= g.std(); gc = blur(rng.normal(0, 1, (h, w, 3)), 0.6 * k); gc /= gc.std(); c = c + (g[..., None] * 0.8 + gc * 0.35) * grain * (0.35 + 1.3 * np.sqrt(np.clip(l, 0, 1)) * (1.05 - l)); al = np.ones((h, w))
    if edge:
        n = sum(blur(rng.normal(0, 1, (h, w)), s * k) * s * k * q for s, q in ((60, 1.0), (24, 0.6), (9, 0.3))); n /= n.std(); d = np.minimum.reduce([x, w - 1 - x, y, h - 1 - y]) / k + 9 * n; cx, cy = np.maximum(np.abs(x / w - 0.5) - 0.28, 0) / 0.22, np.maximum(np.abs(y / h - 0.5) - 0.32, 0) / 0.18; rr = np.hypot(cx, cy); t = np.clip((1.0 - rr + 0.035 * n) / 0.42, 0, 1); al = t * t * (3 - 2 * t); m = np.clip(np.minimum.reduce([x, w - 1 - x, y, h - 1 - y]) / (10 * k), 0, 1); al *= m * m * (3 - 2 * m)
    return np.dstack([np.clip(c, 0, 1), al])
