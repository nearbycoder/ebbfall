"""Control pictures: the buttons, keys, mouse and thumb rings shown in prompts, and the big controller on the settings page.
The scheme is an Xbox controller's: green A, red B, blue X, yellow Y, LB RB LT RT, two sticks, D-pad, View and Menu. Own models, no maker's marks.

blender -b --python-exit-code 1 --python art-src/blender/ui_controls.py -- [atlas] [thumbs] [pad] [--draft]
writes into Resources/UI/Controls: controls.png + .json (cells), thumbs.png + .json (the sticks of a touch screen), pad.png + .json (anchor points)
"""
import os, sys, math, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector
import ebbkit as k
from ebbkit import srgb, root, box, cyl, sph, torus, prism, tube
A = k.args(); DRAFT = '--draft' in A; DO = [a for a in A if not a.startswith('-')] or ['atlas', 'thumbs', 'pad']
OUT = os.path.join(k.ROOT, 'game/Assets/Ebbfall/Resources/UI/Controls'); os.makedirs(OUT, exist_ok=True); FONTS = os.path.join(k.ROOT, 'game/Assets/Ebbfall/Resources/UI/Fonts')
GEM = dict(A='#5BE02E', B='#FF3B26', X='#2E9BFF', Y='#FFC414'); BONE, INK, AMBER, CARBON = '#D8CDB6', '#070605', '#FF9A14', '#141619'

def studio(samples):
    """Straight down, the game's sun for shape and two big soft lights so glossy plastic has something to shine with."""
    k.reset(14 if DRAFT else samples, sun=2.2, sky=.46); s = bpy.context.scene; s.camera.rotation_euler = (0, 0, 0); s.render.pixel_aspect_x = s.render.pixel_aspect_y = 1; s.cycles.max_bounces = 6
def softbox(loc, size, e, aim=(0, 0, 0), col=(1, .97, .92)): l = bpy.data.lights.new('soft', 'AREA'); l.energy = e; l.size = size; l.color = col; o = bpy.data.objects.new('soft', l); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
def plastic(name, color, rough=.28, coat=.5, emit=0.0, grain=0.0, used=0.0):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; c = srgb(color); b.inputs['Base Color'].default_value = c; b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .08
    if emit: b.inputs['Emission Color'].default_value = c; b.inputs['Emission Strength'].default_value = emit
    if used:
        N, L = m.node_tree.nodes, m.node_tree.links; tc = N.new('ShaderNodeTexCoord'); ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .22; ao.samples = 8; n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3.1; n.inputs['Detail'].default_value = 9; n.inputs['Roughness'].default_value = .72; L.new(tc.outputs['Object'], n.inputs['Vector'])
        inv = N.new('ShaderNodeMapRange'); inv.inputs[1].default_value, inv.inputs[2].default_value, inv.inputs[3].default_value, inv.inputs[4].default_value = .98, .55, 0, 1; L.new(ao.outputs['AO'], inv.inputs[0]); r = N.new('ShaderNodeMapRange'); r.inputs[1].default_value, r.inputs[2].default_value = .40, .66; L.new(n.outputs[0], r.inputs[0])
        ml = N.new('ShaderNodeMath'); ml.operation = 'MULTIPLY_ADD'; ml.use_clamp = True; L.new(inv.outputs[0], ml.inputs[0]); ml.inputs[1].default_value = used * 1.1; q = N.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; q.inputs[1].default_value = used * .32; L.new(r.outputs[0], q.inputs[0]); L.new(q.outputs[0], ml.inputs[2])
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = c; mx.inputs[7].default_value = srgb('#4A3B28'); L.new(ml.outputs[0], mx.inputs[0]); L.new(mx.outputs[2], b.inputs['Base Color']); rr = N.new('ShaderNodeMapRange'); rr.inputs[3].default_value, rr.inputs[4].default_value = max(.08, rough - .10), rough + .25; L.new(r.outputs[0], rr.inputs[0]); L.new(rr.outputs[0], b.inputs['Roughness'])
    if grain: N, L = m.node_tree.nodes, m.node_tree.links; n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 130; bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = grain; bp.inputs['Distance'].default_value = .01; L.new(n.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    return m
bone = lambda: plastic('bone', BONE, .46, .15, .06, .14, .62); ink = lambda: plastic('ink', INK, .7, 0); dark = lambda: plastic('carbon', CARBON, .45, .2, 0, 0, .3); amber = lambda: plastic('amber', AMBER, .28, .4, .60, 0, .25)
_font = {}
def text(t, size, loc, m, p, font='BarlowCondensed-Bold', depth=.05, track=1.0):
    """Letters centred on their own ink, not on the type's line."""
    f = _font.get(font) or _font.setdefault(font, bpy.data.fonts.load(f'{FONTS}/{font}.ttf')); c = bpy.data.curves.new('t', 'FONT'); c.body = t; c.font = f; c.size = size; c.extrude = depth; c.bevel_depth = 0; c.resolution_u = 8; c.space_character = track; o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update(); b = [Vector(q) for q in o.bound_box]; cx, cy = (min(q.x for q in b) + max(q.x for q in b)) / 2, (min(q.y for q in b) + max(q.y for q in b)) / 2; o.location = (loc[0] - cx, loc[1] - cy, loc[2]); c.materials.append(m); o.parent = p; return o
def lathe(prof, m, p, loc=(0, 0, 0), n=72):
    v, f = [], []
    for r, z in prof: v += [(r * math.cos(i / n * math.tau), r * math.sin(i / n * math.tau), z) for i in range(n)]
    for j in range(len(prof) - 1): f += [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for i in range(n)]
    f.append(tuple(range((len(prof) - 1) * n, len(prof) * n))); me = bpy.data.meshes.new('lathe'); me.from_pydata(v, [], f); me.update(); o = bpy.data.objects.new('lathe', me); bpy.context.scene.collection.objects.link(o); k._finish(o, m, p, loc, (0, 0, 0), 0); o.data.set_sharp_from_angle(angle=math.radians(50)); return o
def at(p, x=0, y=0, z=0, s=1.0, rot=0): g = root('g'); g.parent = p; g.location = (x, y, z); g.scale = (s,) * 3; g.rotation_euler = (0, 0, math.radians(rot)); return g
def chevron(p, x, y, a, m, s=1.0): g = at(p, x, y, .12, s, a); prism([(-.10, -.26), (.20, 0), (-.10, .26), (-.22, .14), (-.06, 0), (-.22, -.14)], .10, (0, 0, 0), m, g, bevel=.02); return g

# ---- pieces. Each is about 2.2 units across and looks up at the camera
def bezel(g, r=1.12): lathe([(r, 0), (r, .16), (r - .04, .22), (r - .11, .235), (r - .17, .20), (r - .19, .08), (.01, .08)], bone(), g)
def gloss(): return plastic('gloss', '#0B0C0E', .13, 1.0, 0, 0, .12)
def face(p, ch, s=1.0, rim=True):
    """Black glossy dome, coloured letter sunk just under the surface and lit."""
    g = at(p, s=s)
    if rim: bezel(g)
    q = .93 if rim else 1.0; lathe([(q * .985, .04), (q * .985, .26), (q * .955, .34), (q * .88, .40), (q * .70, .445), (q * .42, .475), (q * .18, .485), (.01, .487)], gloss(), g); text(ch, 1.36, (0, 0, .462), plastic('gem' + ch, GEM[ch], .3, 0, 1.15), g, 'Barlow-SemiBold', .035).scale = (1.08, 1, 1)
def slab(p, outline, label, size, m=None, off=(0, 0)):
    o = prism(outline, .20, (0, 0, .10), bone(), p, bevel=.07); o.modifiers['b'].segments = 4; n = len(outline); C_ = Vector((sum(a for a, _ in outline) / n, sum(b for _, b in outline) / n)); w, h = max(a for a, _ in outline) - min(a for a, _ in outline), max(b for _, b in outline) - min(b for _, b in outline)
    o = prism([((a - C_.x) * (1 - .26 / w) + C_.x, (b - C_.y) * (1 - .26 / h) + C_.y) for a, b in outline], .34, (0, 0, .22), gloss(), p, bevel=.13); o.modifiers['b'].segments = 6; text(label, size, (*off, .385), plastic('white', '#F6F1E4', .5, 0, .55), p, 'Barlow-SemiBold', .02)
def rounded(pts, r=.28, n=7):
    """Round the corners of an outline."""
    out = []; N = len(pts)
    for i in range(N):
        a, b, c = (Vector(pts[(i + d) % N]) for d in (-1, 0, 1)); u, w = (a - b).normalized(), (c - b).normalized(); q = min(r, (a - b).length * .48, (c - b).length * .48); s, e = b + u * q, b + w * q; out += [tuple((1 - t) ** 2 * s + 2 * t * (1 - t) * b + t * t * e) for t in [j / n for j in range(n + 1)]]
    return out
def mirror(pts): return [(-a, b) for a, b in reversed(pts)]
LBUMP = rounded([(-1.98, -.62), (1.86, -.62), (2.02, .30), (1.70, .66), (-.90, .66), (-1.95, .16)], .34); LTRIG = rounded([(-.78, -.35), (-.30, -1.06), (.58, -1.02), (.88, -.30), (.88, .70), (.60, 1.06), (-.56, 1.06), (-.88, .70)], .34)
def bumper(p, t): slab(p, LBUMP if t[0] == 'L' else mirror(LBUMP), t, 1.16, off=(.06 if t[0] == 'L' else -.06, 0))
def trigger(p, t): slab(p, LTRIG if t[0] == 'L' else mirror(LTRIG), t, 1.10, off=(0, .08))
def cap(g, q):
    """Thumbstick: knurled black rim round a smooth dish."""
    m = plastic('rubber', '#17181B', .55, .12, 0, .5); lathe([(q, .08), (q, .36), (q * .97, .44), (q * .90, .47), (q * .80, .455), (q * .74, .40), (q * .55, .355), (q * .25, .335), (.01, .33)], m, g, n=96)
    n = 52; [box((q * .20, q * .052, .05), (math.cos(a) * q * .895, math.sin(a) * q * .895, .465), m, g, rot=(0, 0, math.degrees(a)), bevel=.012) for a in [i / n * math.tau for i in range(n)]]
def stick(p, ch, arrows=True, s=1.0):
    g = at(p, s=s); q = .66; lathe([(q + .24, 0), (q + .24, .16), (q + .20, .22), (q + .13, .235), (q + .08, .20), (q + .07, .05), (.01, .05)], bone(), g); cap(g, q); text(ch, q * 1.22, (0, 0, .35), plastic('white', '#F6F1E4', .5, 0, .55), g, 'Barlow-SemiBold', .02)
    if arrows: [chevron(g, math.cos(math.radians(a)) * 1.08, math.sin(math.radians(a)) * 1.08, a, amber(), .74) for a in (0, 90, 180, 270)]
def dpad(p, lit=None, s=1.0, rim=True):
    """The Series pad: a faceted black dish with the cross standing in it."""
    g = at(p, s=s)
    if rim: bezel(g, 1.14)
    m = gloss(); n = 64; w = .30; Q = .93; v, f = [(0, 0, .30)], []
    for j, (r, z) in enumerate(((.30, .27), (.62, .25), (.86, .34), (Q, .40), (Q, .06))): v += [(r * math.cos(i / n * math.tau), r * math.sin(i / n * math.tau), z) for i in range(n)]
    f = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + j * n + i, 1 + (j + 1) * n + i, 1 + (j + 1) * n + (i + 1) % n, 1 + j * n + (i + 1) % n) for j in range(4) for i in range(n)]
    me = bpy.data.meshes.new('dish'); me.from_pydata(v, [], f); me.update(); o = bpy.data.objects.new('dish', me); bpy.context.scene.collection.objects.link(o); k._finish(o, m, g, (0, 0, 0), (0, 0, 0), 0)
    m = plastic('cross', '#1B1D21', .34, .55, 0, 0, .2); e = Q * .985; O_ = [(w, -w), (e, -w), (e, w), (w, w), (w, e), (-w, e), (-w, w), (-e, w), (-e, -w), (-w, -w), (-w, -e), (w, -e)]; C4 = (0, 3, 6, 9); n = 12
    v = [(x, y, .42 if i in C4 else .53) for i, (x, y) in enumerate(O_)] + [(x, y, .05) for x, y in O_]
    f = [C4, (0, 1, 2, 3), (3, 4, 5, 6), (6, 7, 8, 9), (9, 10, 11, 0)] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    me = bpy.data.meshes.new('cross'); me.from_pydata(v, [], f); me.update(); o = bpy.data.objects.new('cross', me); bpy.context.scene.collection.objects.link(o); k._finish(o, m, g, (0, 0, 0), (0, 0, 0), .03, 4)
    if lit is not None: me.materials.append(amber()); me.polygons[(2, 1, 4, 3)[lit]].material_index = 1
    for i, a in enumerate((90, 0, -90, 180)):
        if rim: prism([(.50, -.15), (.76, 0), (.50, .15)], .02, (0, 0, .497), ink() if lit == i else plastic('white', '#F6F1E4', .5, 0, .55), at(g, rot=a), rot=(0, -10, 0), bevel=0)
def small(p, kind, s=1.0, rim=True):
    g = at(p, s=s); w = plastic('white', '#F6F1E4', .5, 0, .9)
    if rim: bezel(g, 1.06)
    q = .87 if rim else 1.0; lathe([(q, .04), (q, .26), (q - .05, .33), (q - .16, .355), (.01, .36)], gloss(), g)
    if kind == 'menu': [prism(rounded([(-.42, -.065), (.42, -.065), (.42, .065), (-.42, .065)], .05, 4), .03, (0, y, .365), w, g, bevel=0) for y in (-.25, 0, .25)]
    elif kind == 'share': box((.62, .085, .03), (0, -.20, .365), w, g, bevel=0); [tube([(0, -.02, .372), (0, .36, .372)], .045, w, g), tube([(-.17, .20, .372), (0, .37, .372), (.17, .20, .372)], .045, w, g)]
    else:
        def frame_(x, y, z): prism(rounded([(x - .32, y - .24), (x + .32, y - .24), (x + .32, y + .24), (x - .32, y + .24)], .06, 4), .02, (0, 0, z), w, g, bevel=0); prism(rounded([(x - .23, y - .15), (x + .23, y - .15), (x + .23, y + .15), (x - .23, y + .15)], .03, 4), .02, (0, 0, z + .008), gloss(), g, bevel=0)
        frame_(-.13, .12, .362); frame_(.15, -.12, .384)
def key(p, label, w=1.0, size=None, x=0, y=0, s=1.0, font='Barlow-SemiBold', arrow=None):
    """A key cap seen from above: skirt, dished top, dark legend."""
    g = at(p, x, y, 0, s); W = 1.02 * 2 * w; H = 2.04; r = lambda a, b, q: rounded([(-a, -b), (a, -b), (a, b), (-a, b)], q, 6); prism(r(W / 2 + .05, H / 2 + .05, .26), .10, (0, 0, .05), dark(), g, bevel=.03)
    n = len(r(1, 1, .2)); a_, b_ = r(W / 2, H / 2, .24), r(W / 2 - .23, H / 2 - .21, .20); v = [(a, b, .08) for a, b in a_] + [(a, b, .20) for a, b in a_] + [(a, b + .05, .62) for a, b in b_]; f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(2) for i in range(n)] + [tuple(range(2 * n, 3 * n))]
    me = bpy.data.meshes.new('key'); me.from_pydata(v, [], f); me.update(); o = bpy.data.objects.new('key', me); bpy.context.scene.collection.objects.link(o); k._finish(o, bone(), g, (0, 0, 0), (0, 0, 0), .05, 4)
    if arrow is not None: chevron(g, 0, .05, arrow, ink(), 1.7).location.z = .62
    else: text(label, size or (1.28 if len(label) == 1 else .74), (0, .05, .625), ink(), g, font, .02)
def mouse(p, lit=None):
    g = at(p); sup = lambda a, b, t: (a * math.copysign(abs(math.cos(t)) ** .80, math.cos(t)), b * math.copysign(abs(math.sin(t)) ** .80, math.sin(t))); O = [sup(.76, 1.10, i / 96 * math.tau) for i in range(96)]; s = .84 if lit == 'move' else 1.0; g.scale = (s,) * 3
    prism([(a * 1.07, b * 1.05) for a, b in O], .12, (0, 0, .06), dark(), g, bevel=.04); split = .16; gap = .035
    def part(keep, m, h): pts = [q for q in (keep(a, b) for a, b in O)]; o = prism(pts, h, (0, 0, .10 + h / 2), m, g, bevel=.10); o.modifiers['b'].segments = 5; return o
    part(lambda a, b: (a, min(b, split - gap)), bone(), .40); part(lambda a, b: (min(a, -gap), max(b, split + gap)), amber() if lit == 'l' else bone(), .40); part(lambda a, b: (max(a, gap), max(b, split + gap)), amber() if lit == 'r' else bone(), .40)
    cyl(.17, .13, (0, .60, .50), dark(), g, 'X', bevel=.03)
    if lit == 'move': [chevron(p, math.cos(math.radians(a)) * (1.04 if a % 180 == 0 else 1.12), math.sin(math.radians(a)) * 1.10, a, amber(), .62) for a in (0, 90, 180, 270)]
def touch(p, kind):
    ring = lambda R, r=.075: torus(R, r, (0, 0, .12), bone(), p)
    def thumb(x, y, r): lathe([(r, .05), (r, .20), (r * .93, .30), (r * .7, .36), (.01, .38)], amber(), p, (x, y, 0)); torus(r + .05, .035, (x, y, .08), dark(), p)
    if kind in 'lr': lathe([(1.0, 0), (1.0, .04), (.01, .04)], plastic('smoke', '#3A4044', .6, .1), p); ring(1.0); thumb(0, 0, .42); [chevron(p, math.cos(math.radians(a)) * .72, math.sin(math.radians(a)) * .72, a, bone(), .55) for a in (0, 90, 180, 270)]
    elif kind == 'tap': lathe([(1.0, 0), (1.0, .03), (.01, .03)], plastic('smoke', '#3A4044', .6, .1), p); ring(1.0, .05); ring(.72, .065); thumb(0, 0, .42)
    else: lathe([(1.06, 0), (1.06, .03), (.01, .03)], plastic('smoke', '#3A4044', .6, .1), p); ring(1.06, .06); thumb(-.40, -.06, .33); thumb(.40, .10, .33)

CELLS = [('pad_a', 1, lambda p: face(p, 'A')), ('pad_b', 1, lambda p: face(p, 'B')), ('pad_x', 1, lambda p: face(p, 'X')), ('pad_y', 1, lambda p: face(p, 'Y')), ('pad_lb', 2, lambda p: bumper(p, 'LB')), ('pad_rb', 2, lambda p: bumper(p, 'RB')), ('pad_lt', 1, lambda p: trigger(p, 'LT')), ('pad_rt', 1, lambda p: trigger(p, 'RT')), ('pad_ls', 1, lambda p: stick(p, 'L')), ('pad_rs', 1, lambda p: stick(p, 'R')),
    ('pad_up', 1, lambda p: dpad(p, 0)), ('pad_right', 1, lambda p: dpad(p, 1)), ('pad_down', 1, lambda p: dpad(p, 2)), ('pad_left', 1, lambda p: dpad(p, 3)), ('pad_dpad', 1, lambda p: dpad(p)), ('pad_menu', 1, lambda p: small(p, 'menu')), ('pad_view', 1, lambda p: small(p, 'view')),
    ('mouse_left', 1, lambda p: mouse(p, 'l')), ('mouse_right', 1, lambda p: mouse(p, 'r')), ('mouse_move', 1, lambda p: mouse(p, 'move')), ('touch_left', 1, lambda p: touch(p, 'l')), ('touch_right', 1, lambda p: touch(p, 'r')), ('touch_tap', 1, lambda p: touch(p, 'tap')), ('touch_two', 1, lambda p: touch(p, 'two'))]
CELLS += [('key_' + c.lower(), 1, lambda p, c=c: key(p, c)) for c in 'QEFXP1234'] + [('key_esc', 1, lambda p: key(p, 'ESC', 1, .80)), ('key_tab', 2, lambda p: key(p, 'TAB', 1.55, .96)), ('key_space', 2, lambda p: key(p, 'SPACE', 2.1, .96)), ('key_enter', 2, lambda p: key(p, 'ENTER', 2.1, .96)),
    ('key_wasd', 2, lambda p: [key(p, c, 1, 1.28, x, y, .50) for c, x, y in (('W', 0, .56), ('A', -1.1, -.56), ('S', 0, -.56), ('D', 1.1, -.56))]), ('key_arrows', 2, lambda p: [key(p, '', 1, 1, x, y, .50, arrow=a) for a, x, y in ((90, 0, .56), (180, -1.1, -.56), (-90, 0, -.56), (0, 1.1, -.56))])]

def save(a, name, lift=.94):
    """Lift, keep the colours clean, and lay a soft dark pool behind so it reads on pale salt as well as on night water."""
    def gaussian_filter(q, s):
        t = np.exp(-.5 * (np.arange(-3 * s, 3 * s + 1) / s) ** 2); t /= t.sum(); return np.apply_along_axis(np.convolve, 1, np.apply_along_axis(np.convolve, 0, q, t, 'same'), t, 'same')
    c, al = a[..., :3], a[..., 3]; c = np.clip(c, 0, 1) ** lift; c = np.clip((c - .5) * 1.08 + .5, 0, 1); pool = np.clip(gaussian_filter(al, 7) * 1.25, 0, 1) * .62; out = al + pool * (1 - al); rgb = (c * al[..., None] + np.array([.03, .035, .04]) * (pool * (1 - al))[..., None]) / np.maximum(out, 1e-4)[..., None]; k.save_png(np.dstack([rgb, out]).astype(np.float32), f'{OUT}/{name}')
def shoot(w, h, px, z=60): s = bpy.context.scene; s.render.resolution_x = px * (1 if DRAFT else 2); s.render.resolution_y = round(s.render.resolution_x * h / w); c = s.camera; c.data.sensor_fit = 'HORIZONTAL'; c.data.ortho_scale = w; c.location = (0, 0, z); a = k._render(); return k.bleed(a if DRAFT else k.downscale(a, 2))

if 'atlas' in DO:
    studio(72); U, COLS, PX = 2.5, 12, 160; x = y = 0; spots = []
    for n, w, fn in CELLS:
        if x + w > COLS: x, y = 0, y + 1
        spots.append((n, x, y, w, fn)); x += w
    ROWS = y + 1; W, H = COLS * U, ROWS * U; softbox((-9, 12, 15), 12, 900); softbox((10, 4, 13), 9, 240, col=(.75, .87, 1)); meta = dict(width=COLS * PX, height=ROWS * PX, cells=[])
    for n, cx, cy, w, fn in spots: fn(at(None, (cx + w / 2) * U - W / 2, H / 2 - (cy + .5) * U)); meta['cells'].append(dict(id=n, x=cx * PX, y=cy * PX, w=w * PX, h=PX))
    save(shoot(W, H, COLS * PX), 'controls.png'); json.dump(meta, open(OUT + '/controls.json', 'w'), indent=1); print('ATLAS', COLS * PX, ROWS * PX, len(spots), 'pictures')

if 'thumbs' in DO:
    # what rides under the thumbs on a phone: the ring, the same ring lit while firing, and the stick's rubber cap
    _font.clear(); studio(96); U, PX = 2.5, 400; W = 3 * U; softbox((-9, 12, 15), 12, 900); softbox((10, 4, 13), 9, 240, col=(.75, .87, 1)); r = root('thumbs')
    for i, hot in enumerate((False, True)):
        g = at(r, (i - 1) * U); m = plastic('hotring', '#FF7A12', .3, 0, 1.15) if hot else bone(); n = 160; c_ = [(math.cos(t), math.sin(t)) for t in [j / 14 * math.tau for j in range(14)]]; me = bpy.data.meshes.new('ring'); me.from_pydata([((1 + .050 * a) * math.cos(i / n * math.tau), (1 + .050 * a) * math.sin(i / n * math.tau), .12 + .050 * b) for i in range(n) for a, b in c_], [], [(i * 14 + j, ((i + 1) % n) * 14 + j, ((i + 1) % n) * 14 + (j + 1) % 14, i * 14 + (j + 1) % 14) for i in range(n) for j in range(14)]); me.update(); o = bpy.data.objects.new('ring', me); bpy.context.scene.collection.objects.link(o); k._finish(o, m, g, (0, 0, 0), (0, 0, 0), 0)
        for a in range(0, 360, 15):
            if a % 90: b_ = box((.085 if a % 45 else .13, .030, .05), (math.cos(math.radians(a)) * .90, math.sin(math.radians(a)) * .90, .12), m, g, rot=(0, 0, a), bevel=.008)
        [chevron(g, math.cos(math.radians(a)) * 1.145, math.sin(math.radians(a)) * 1.145, a, plastic('hotring', '#FF7A12', .3, 0, 1.15) if hot else amber(), .40) for a in (0, 90, 180, 270)]
    g = at(r, U, s=1.0); lathe([(1.10, 0), (1.10, .16), (1.06, .23), (1.0, .25), (.95, .21), (.94, .05), (.01, .05)], bone(), g); cap(g, .94)
    save(shoot(W, U, 3 * PX), 'thumbs.png'); json.dump(dict(width=3 * PX, height=PX, cells=[dict(id=n, x=i * PX, y=0, w=PX, h=PX) for i, n in enumerate(('thumb_ring', 'thumb_fire', 'thumb_cap'))]), open(OUT + '/thumbs.json', 'w'), indent=1); print('THUMBS done')

if 'pad' in DO:
    _font.clear(); studio(110); bpy.data.objects['Sun'].data.angle = math.radians(5); softbox((-90, 120, 190), 150, 190000); softbox((120, 30, 160), 90, 42000, col=(.75, .87, 1)); r = root('pad')
    SHELL = [(0, 52.8), (12, 52.7), (24, 52.2), (34, 51.2), (42, 49.2), (48, 46), (52.5, 41), (55.4, 36), (58.4, 29.5), (61, 24), (63.7, 18), (66.2, 11.7), (68.4, 5), (70.7, -1.5), (72.8, -8), (74.4, -14.7), (75.6, -21.3), (76.3, -28), (76.4, -34.5), (75.4, -41), (73.5, -45.6), (70.6, -49.4), (66.8, -51.9), (62.8, -52.2), (59.4, -49.6), (56.6, -45.2), (52.6, -38.4), (46.4, -29.6), (39.8, -21.9), (35.2, -18.4), (30.8, -16.7), (24, -15.9), (12, -15.8), (0, -15.8)]
    BACK = [(0, 40), (50, 38), (68, 2), (75.6, -24), (76.2, -34), (73.4, -46.2), (69.8, -51), (65.2, -53.8), (60.2, -54), (56, -51.6), (52.4, -47.4), (49.6, -43.4), (45.8, -37.6), (41.8, -31), (38.2, -25), (35, -21.9), (31, -19.7), (26, -18.8), (12, -18.6), (0, -18.6)]
    def spline(P, n):
        """Closed Catmull-Rom through the points."""
        P = np.array(P, float); N = len(P); out = []
        for i in range(N):
            a, b, c, d = P[i - 1], P[i], P[(i + 1) % N], P[(i + 2) % N]
            for t in np.arange(n) / n: out.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
        return np.array(out)
    both = lambda H_: H_ + [(-x, y) for x, y in reversed(H_[1:-1])]; O = spline(both(SHELL), 10)
    def dist(q, poly, closed=True):
        """Distance from points q to a polyline, and the nearest point on it."""
        A_, B_ = poly, np.roll(poly, -1, 0)
        if not closed: A_, B_ = poly[:-1], poly[1:]
        best = np.full(len(q), 1e9); near = np.zeros_like(q)
        for a, b in zip(A_, B_): ab = b - a; t = np.clip(((q - a) @ ab) / max(1e-9, ab @ ab), 0, 1); c = a + t[:, None] * ab; d = np.hypot(*(q - c).T); m = d < best; best[m] = d[m]; near[m] = c[m]
        return best, near
    def inside(q, poly):
        A_, B_ = poly, np.roll(poly, -1, 0); c = np.zeros(len(q), bool)
        for a, b in zip(A_, B_): m = (a[1] > q[:, 1]) != (b[1] > q[:, 1]); x = (b[0] - a[0]) * (q[:, 1] - a[1]) / ((b[1] - a[1]) or 1e-9) + a[0]; c ^= m & (q[:, 0] < x)
        return c
    LSX, LSY, RSX, RSY, DX, DY, FX, FY = -39.7, 29.6, 20.7, 7.3, -20.6, 4.8, 39.5, 28.8; WELLS = [(LSX, LSY, 15.5, 1.0), (RSX, RSY, 15.5, 1.0), (DX, DY, 14.5, .28)]
    def base(q, d):
        """Top surface: a soft pillow with a long flat middle, grips falling away, shallow bowls round the sticks."""
        e = np.clip(d / 15, 0, 1); z = 14 * (1 - (1 - e) ** 2.6) ** .60; x, y = q[:, 0], q[:, 1]; z -= np.clip((2 - y) / 55, 0, 1) ** 2 * 8 + np.clip((np.abs(x) - 46) / 30, 0, 1) ** 2 * 4 + np.clip((y - 36) / 17, 0, 1) ** 2 * 3.2
        for wx, wy, wr, dep in WELLS: t = np.clip(1 - np.hypot(x - wx, y - wy) / wr, 0, 1); z -= dep * 3.4 * t * t * (3 - 2 * t)
        return z
    # the shell is level under every control, as it is on the real one, so nothing sits half buried in the slope
    FLAT = [(LSX, LSY, 12.9, 17), (RSX, RSY, 12.9, 17), (DX, DY, 13.3, 17), (0, 43.6, 6.6, 9.2), (-11.2, 29.7, 4, 6), (11.2, 29.7, 4, 6), (0, 21.6, 5, 7)] + [(FX + a, FY + b, 5.9, 7.6) for a, b in ((0, -10.1), (10.3, 0), (-10.3, 0), (0, 10.1))]; LEVEL = []
    for x, y, r0, r1 in FLAT: p_ = np.array([[x, y]], float); LEVEL.append(float(base(p_, dist(p_, O)[0])[0]))
    def height(q, d):
        z = base(q, d)
        for (x, y, r0, r1), z0 in zip(FLAT, LEVEL): t = np.clip((r1 - np.hypot(q[:, 0] - x, q[:, 1] - y)) / (r1 - r0), 0, 1) * np.clip((d - 2.9) / 2, 0, 1); t = t * t * (3 - 2 * t); z = z * (1 - t) + z0 * t
        return z
    def sheet(v, f): me = bpy.data.meshes.new('shell'); me.from_pydata([tuple(map(float, a)) for a in v], [], f); me.update(); b = bpy.data.objects.new('shell', me); bpy.context.scene.collection.objects.link(b); b.parent = r; return me
    # the middle is a plain grid; the rolled edge is laid along the outline itself, so it is as smooth as the curve
    C_ = .8 if DRAFT else .42; gx, gy = np.meshgrid(np.arange(-80, 80 + C_, C_), np.arange(-55, 55 + C_, C_)); q = np.stack([gx.ravel(), gy.ravel()], 1); d, _ = dist(q, O); use = inside(q, O) & (d > 1.7); z = height(q, d)
    idx = np.full(len(q), -1); idx[use] = np.arange(use.sum()); nx = gx.shape[1]; J, I = np.meshgrid(np.arange(gx.shape[0] - 1), np.arange(nx - 1), indexing='ij'); k0 = (J * nx + I).ravel(); C4 = np.stack([idx[k0], idx[k0 + 1], idx[k0 + nx + 1], idx[k0 + nx]], 1); C4 = C4[(C4 >= 0).all(1)]
    mid = sheet(np.column_stack([q[use], z[use]]), [tuple(map(int, c)) for c in C4])
    tn = np.roll(O, -1, 0) - np.roll(O, 1, 0); tn /= np.hypot(*tn.T)[:, None]; nm = np.stack([tn[:, 1], -tn[:, 0]], 1); nm *= 1 if inside(O[:1] + nm[:1] * .2, O)[0] else -1
    V, n = [], len(O); steps = [0, .015, .05, .11, .2, .32, .5, .75, 1.05, 1.4, 1.8, 2.3, 2.9]; V.append(np.column_stack([O, height(O, np.zeros(n)) - 5]))
    for t in steps: e_ = O + nm * t; V.append(np.column_stack([e_, height(e_, np.full(n, t)) + (.012 if t < 2 else -.02)]))
    band = sheet(np.concatenate(V), [(a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i) for a in range(len(V) - 1) for i in range(n)])
    shell = plastic('shell', '#DDD5C4', .50, .10, .03, 0, .50); 
    for me in (mid, band):
        me.materials.append(shell)
        for pl in me.polygons: pl.use_smooth = True
    bm = __import__('bmesh').new(); bm.from_mesh(band); __import__('bmesh').ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(band); bm.free()
    # the dark half behind it: back shell, bumpers, triggers
    blk = plastic('blk', '#26282B', .50, .15, 0, 0, .35); slick = plastic('slick', '#1D1F22', .24, .7, 0, 0, .25); o = prism([tuple(a) for a in spline(both(BACK), 8)], 9, (0, 0, -18), blk, r, bevel=3.2); o.modifiers['b'].segments = 6
    for sx in (-1, 1):
        sd_ = lambda P: P if sx > 0 else mirror(P)
        o = prism(sd_(rounded([(24.5, 46), (24.8, 55.2), (36, 56.2), (45.5, 53.4), (53.2, 46.4), (58.6, 36), (60.5, 28), (50, 30), (40, 40)], 4, 8)), 8, (0, 0, -1.6), slick, r, bevel=2.2); o.modifiers['b'].segments = 6
        o = prism(sd_(rounded([(27.5, 48), (28.6, 57.6), (32.5, 60.4), (42.5, 59.6), (49.6, 55.2), (54, 47)], 5, 8)), 9, (0, 0, -7.5), slick, r, bevel=3.2); o.modifiers['b'].segments = 6
    # grime is laid out in millimetres here, and the shell gets the fine moulded grain of the real one
    for m, g_ in ((shell, .16), (blk, .5)):
        N, L = m.node_tree.nodes, m.node_tree.links
        for nd in N:
            if nd.type == 'TEX_NOISE': nd.inputs['Scale'].default_value = .045
            if nd.type == 'AMBIENT_OCCLUSION': nd.inputs['Distance'].default_value = 5
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 2.6; tc = N.new('ShaderNodeTexCoord'); L.new(tc.outputs['Object'], n.inputs['Vector']); bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = g_; bp.inputs['Distance'].default_value = .4; L.new(n.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], N['Principled BSDF'].inputs['Normal'])
    def h_at(x, y): p_ = np.array([[x, y]], float); return float(height(p_, dist(p_, O)[0])[0])
    spots = {}; mark = lambda n, x, y: spots.__setitem__(n, (x, y)); void = plastic('void', '#050506', .7, 0)
    for n, x, y in (('Move', LSX, LSY), ('Aim', RSX, RSY)):
        zz = h_at(x, y); lathe([(12.6, .35), (11.9, .95), (11.2, 1.05), (10.75, .8), (10.6, -.4)], shell, r, (x, y, zz), 96); cyl(10.7, .5, (x, y, zz + .1), void, r, bevel=0, verts=96); lathe([(8.2, .2), (6.5, 3.4), (4.6, 4.6), (.01, 4.8)], slick, r, (x, y, zz)); cap(at(r, x, y + .5, zz + 1.9, 8.9), 1.0); mark(n, x, y)
    lathe([(13.1, .1), (12.7, .55), (12.2, .6), (11.95, .3), (11.9, -1)], shell, r, (DX, DY, h_at(DX, DY)), 96); cyl(11.95, .4, (DX, DY, h_at(DX, DY) + .05), void, r, bevel=0, verts=96); dpad(at(r, DX, DY, h_at(DX, DY) - .7, 12.2), None, 1.0, False); mark('Slots', DX, DY)
    for c, dx, dy, n in (('A', 0, -10.1, 'Ability'), ('B', 10.3, 0, 'Back'), ('X', -10.3, 0, 'DeckGun'), ('Y', 0, 10.1, 'Order')): zz = h_at(FX + dx, FY + dy); cyl(5.75, .5, (FX + dx, FY + dy, zz), void, r, bevel=.1, verts=64); face(at(r, FX + dx, FY + dy, zz - .2, 5.35), c, 1.0, False); mark(n, FX + dx, FY + dy)
    for n, x, y, kd in (('Peek', -11.2, 29.7, 'view'), ('Pause', 11.2, 29.7, 'menu')): zz = h_at(x, y); cyl(3.75, .4, (x, y, zz), void, r, bevel=.1, verts=48); small(at(r, x, y, zz - .4, 3.45), kd, 1.0, False); mark(n, x, y)
    zz = h_at(0, 21.6); lz = lambda a, b: [(math.copysign(a - b, math.cos(t)) + b * math.cos(t), b * math.sin(t)) for t in [(i + .5) / 40 * math.tau for i in range(40)]]; prism(lz(4.7, 2.75), .4, (0, 21.6, zz), void, r, bevel=.1); o = prism(lz(4.4, 2.45), 1.3, (0, 21.6, zz + .4), gloss(), r, bevel=.4); w_ = plastic('white', '#F6F1E4', .5, 0, .9); tube([(-1.5, 21.9, zz + 1.1), (-1.5, 20.6, zz + 1.1), (1.5, 20.6, zz + 1.1), (1.5, 21.9, zz + 1.1)], .13, w_, r); tube([(0, 21.3, zz + 1.1), (0, 23.1, zz + 1.1)], .13, w_, r); tube([(-.7, 22.4, zz + 1.1), (0, 23.15, zz + 1.1), (.7, 22.4, zz + 1.1)], .13, w_, r)
    # guide button: a plain lit disc. The maker's mark is theirs, so it is not on ours
    zz = h_at(0, 43.6); cyl(6.35, .4, (0, 43.6, zz), void, r, bevel=.1, verts=64); lathe([(6.0, -.4), (6.0, .6), (5.7, 1.0), (4, 1.25), (.01, 1.35)], gloss(), r, (0, 43.6, zz)); torus(4.3, .42, (0, 43.6, zz + 1.2), plastic('halo', '#FFF6E4', .3, 0, 1.6), r)
    for sx, nb, nt in ((-1, 'SwapPrev', 'Secondary'), (1, 'SwapNext', 'Primary')): mark(nb, sx * 50.5, 47.5); mark(nt, sx * 38, 58.4)
    W, H, CY = 166.0, 122.0, 3.0; r.location = (0, -CY, 0); bpy.context.scene.camera.data.clip_end = 900; a = shoot(W, H, 1600, 400); save(a, 'pad.png', .97); json.dump(dict(width=1600, height=round(1600 * H / W), spots=[dict(id=n, x=round((x / W + .5) * 1600), y=round((.5 - (y - CY) / H) * 1600 * H / W)) for n, (x, y) in spots.items()]), open(OUT + '/pad.json', 'w'), indent=1); print('PAD done')
