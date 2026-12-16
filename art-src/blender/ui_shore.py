"""Pictures for the screens between missions, rendered with the game's own models, paint and grime.

blender -b --python-exit-code 1 --python art-src/blender/ui_shore.py -- <outdir> rig:<id>... parts:<id>... deck hull chart light ship [draft]

rig:   a rig hung on chains in the Constancy's car deck, as the garage shows it
parts: every upgrade of that rig as its own layer, bolted to the same picture
deck:  the car deck behind it.   hull: the Constancy's side, where jobs are chalked.   chart: the chart of the Basin on its table
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gritkit import *
import rigs, grit
from rigs_kit import _Nodes
V = Vector; W, H = 1440, 1240; DRAFT = 'draft' in sys.argv

# ---------------------------------------------------------------- the rig on its chains
# span: picture width in units at the rig. hang: where the slings are made fast. hook: height of the hook. yaw: which way the bow points, 0 is to the right
RIGS = dict(
    kestrel=dict(span=4.1, hang=[(1.02, 0.34, 0.62), (1.02, -0.34, 0.62), (-0.95, 0.36, 0.80), (-0.95, -0.36, 0.80)], hook=2.15),
    bulwark=dict(span=5.1, hang=[(1.45, 0.85, 0.83), (1.45, -0.85, 0.83), (-1.45, 0.86, 0.83), (-1.45, -0.86, 0.83)], hook=2.75),
    sandpiper=dict(span=4.6, hang=[(1.10, 0.55, 0.70), (1.10, -0.55, 0.70), (-1.15, 0.62, 0.70), (-1.15, -0.62, 0.70)], hook=2.55),
    anvil=dict(span=5.4, hang=[(1.55, 0.62, 0.80), (1.55, -0.62, 0.80), (-1.60, 0.66, 0.66), (-1.60, -0.66, 0.66)], hook=2.75),
    lamprey=dict(span=5.0, hang=[(1.25, 0.72, 0.64), (1.25, -0.72, 0.64), (-1.30, 0.72, 0.64), (-1.30, -0.72, 0.64)], hook=2.60),
    petrel=dict(span=4.5, hang=[(0.0, 0.0, 1.35)], hook=2.45))
AZ, EL = -57, 20

def aim(c, target, az, el, dist, width, px, py):
    """Long lens on a point; width: units across the picture at the target."""
    t = V(target); d = V((math.cos(D(az)) * math.cos(D(el)), math.sin(D(az)) * math.cos(D(el)), math.sin(D(el)))); c.location = t + d * dist; c.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); s = bpy.context.scene
    c.data.type = 'PERSP'; c.data.sensor_fit = 'HORIZONTAL'; c.data.sensor_width = 36; c.data.lens = 36 * dist / width; s.render.resolution_x, s.render.resolution_y = px, py; s.render.pixel_aspect_x = s.render.pixel_aspect_y = 1; s.render.resolution_percentage = 50 if DRAFT else 100
def area(loc, at, e, c, size, sy=None):
    l = bpy.data.lights.new('area', 'AREA'); l.energy = e; l.color = c; l.size = size
    if sy: l.shape = 'RECTANGLE'; l.size_y = sy
    o = bpy.data.objects.new('area', l); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (V(at) - V(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
def dark(sky=0.05):
    s = bpy.context.scene; s.world.node_tree.nodes['Background'].inputs[1].default_value = sky
    for o in list(s.collection.objects):
        if o.type == 'LIGHT': bpy.data.objects.remove(o)
def links(a, b, parent, r=0.026, link=0.13, sag=0.0, m=None): chain(a, b, parent, sag, r, link, m or M.steel)

def hung(uid, samples=96):
    """The rig as it hangs: model, slings, hook and the hoist chain that leaves the top of the picture."""
    q = RIGS[uid]; s = rigs.make(uid, samples if not DRAFT else 24); h, t = s['hull'], s.get('turret'); dark(0.06)
    if t: t.parent = h; t.location = s['mount']; t.rotation_euler = (0, 0, D(-9))
    if uid == 'petrel':
        try: import rigs_petrel; rt = rigs_petrel.rotor_blade(); rt.parent = h; rt.location = rigs_petrel.MAST; rt.rotation_euler = (0, 0, D(38)); settle(rt)
        except Exception as e: print('no rotor', e)
    g = root('sling'); hk = V((0, 0, q['hook'])); st = M.steel
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
    for i, p in enumerate(q['hang']):
        p = V(p)
        if uid == 'petrel': p = V(__import__('rigs_petrel').MAST) + V((0, 0, 0.09))
        else:
            for _ in range(8):        # make the sling fast to whatever is really there
                ok, at, nr, *_r = sc.ray_cast(dg, V((p.x, p.y, 3)), V((0, 0, -1)))
                if ok and at.z > p.z - 0.22: p = at + V((0, 0, 0.03)); break
                p.x *= 0.93; p.y *= 0.93
            print('SLING', uid, i, tuple(round(c, 2) for c in p))
        links(p, hk - V((0, 0, 0.10)), g, 0.015, 0.085, 0.012); torus(0.045, 0.014, tuple(p), st, g, 'Y', n=20, seg=8); cyl(0.030, 0.05, tuple(p - V((0, 0, 0.03))), M.dark, g, n=14)
    torus(0.10, 0.024, tuple(hk - V((0, 0, 0.09))), st, g, 'X', n=32, seg=10)
    hookpts = [(0, 0, 0.42), (0, 0, 0.30)] + [(0, 0.02 + 0.115 * math.cos(D(95 - i * 20)), 0.125 + 0.115 * math.sin(D(95 - i * 20))) for i in range(13)]
    tag(tube([tuple(hk + V(p) - V((0, 0, 0.11))) for p in hookpts], 0.034, st, g), True); cyl(0.07, 0.09, tuple(hk + V((0, 0, 0.30))), M.oxide, g, n=24, bevel=0.01); box((0.16, 0.24, 0.26), tuple(hk + V((0, 0, 0.46))), M.oxide, g, bevel=0.02); cyl(0.085, 0.10, tuple(hk + V((0, 0, 0.46))), st, g, 'Y', n=24, bevel=0.01)
    links(hk + V((0, 0, 0.58)), hk + V((0, 0, 3.6)), g, 0.026, 0.14); settle(g)
    # warm lamps on the deckhead to the left, cold day through the bow door to the right
    area((-3.6, -5.2, 5.0), (0, 0, 0.4), 1250, (1, .78, .52), 1.0); area((1.6, -6.5, 2.6), (0.2, 0, 0.4), 330, (1, .86, .68), 2.2); area((6.5, 3.4, 2.4), (0, 0, 0.5), 1250, (.66, .80, 1), 2.4, 3.2); area((-2, 5, 5), (0, 0, .6), 560, (.78, .86, 1), 2.0); area((0, -3, -4), (0, 0, 0), 130, (.9, .74, .54), 5)
    sp = q['span']; aim(bpy.context.scene.camera, (0, 0, 0.30 + sp * (H / W * 0.5 - 0.24)), AZ, EL, 15, sp, W, H); return h, t, g

def shoot(path, sat=1.02, con=0.94, gain=1.0):
    a = k._render(); a = k.bleed(a, 6); lit = a[..., :3].max(-1, keepdims=True) > 0.5; a = grit.grade(a, sat, con); a = np.where(np.isnan(a), lit.astype(np.float32), a); a[..., :3] = np.clip(a[..., :3] * gain, 0, 1); k.save_png(a, path); print('SAVED', path)

# ---------------------------------------------------------------- what the garage bolts on
# Every builder works in its own frame: x along the rig, y up the surface, z out of it. Sizes are rig units (one is two metres).
def own(name, hex_, **kw): return grit.paint('up_' + name, hex_, **{**dict(fail=0.46, rust=0.62, soot=0.75, salt=0.12, scale=1.7, dent=0.5), **kw})
def brass(): return own('brass', '#A07A3A', fail=0.1, rust=0.12, soot=0.70, metal=0.75, rough=0.36)
def copper(): return own('copper', '#8E5738', fail=0.1, rust=0.10, soot=0.72, metal=0.75, rough=0.40)
def iron(): return own('iron', '#7A7B79', fail=0.1, rust=0.50, soot=0.70, metal=0.6, rough=0.5)
def cream(): return own('cream', '#BCAF8C')
def blue(): return own('blue', '#54757C')
def ochre(): return own('ochre', '#AC8640')
def P_patch(g, w=.5, h=.28): plate((w, h, .020), (0, 0, .018), cream(), g, rivets=.055, amp=.006); plate((w * .46, h * .62, .018), (w * .30, -h * .30, .036), blue(), g, rot=(0, 0, 7), rivets=.05, amp=.006); weld((-w / 2, -h / 2, .02), (-w / 2, h / 2, .02), g, .012, iron())
def P_door(g, w=.7, h=.34, m=None):
    plate((w, h, .045), (0, 0, .03), m or iron(), g, rivets=.06, amp=.005, bevel=.01); many([((w * .9, .04, .02), (0, y, .065), (0, 0, 0)) for y in (-h * .28, h * .28)], iron(), g, .004); box((w * .42, .035, .012), (0, h * .04, .058), M.gap, g, bevel=0); many([((w * .46, .018, .02), (0, h * .04 + d, .064), (0, 0, 0)) for d in (-.027, .027)], brass(), g, .003)
    for x in (-w / 2, w / 2): weld((x, -h / 2, .04), (x, h / 2, .04), g, .014, iron())
def P_plough(g, w=1.0, h=.34):
    for sd in (-1, 1): plate((w / 2, h, .035), (sd * w * .23, 0, .13), ochre(), g, rot=(8, sd * 24, 0), rivets=.07, amp=.006); many([((.055, h * .9, .02), (sd * x * w, 0, .20 - .33 * x * w * .9), (8, sd * 24, 14 * sd)) for x in (.12, .30)], M.dark, g, .002)
    many([((.06, .13, .03), (-w * .45 + i * w * .9 / 7, -h * .56, .12 + .10 * (1 - abs(i / 3.5 - 1))), (-14, 0, 0)) for i in range(8)], iron(), g, .006); rod([(0, h * .55, .22), (0, -h * .55, .24)], .022, iron(), g)
def P_cyls(g, n=3, r=.065):
    for i in range(n):
        x = (i - (n - 1) / 2) * r * 2.5
        for j in range(8): cyl(r * (1 if j % 2 == 0 else .80), .016, (x, 0, .02 + j * .022), iron(), g, n=24, bevel=.002)
        cyl(r * .7, .05, (x, 0, .21), brass(), g, n=20, bevel=.008); hose([(x, 0, .23), (x, .03, .30), (x + .05, .10, .31), (x + .06, .16, .22)], .016, copper(), g, 5)
def P_ring(g, R=.2):
    torus(R, .020, (0, 0, .02), brass(), g, n=48, seg=10); torus(R * .72, .012, (0, 0, .015), iron(), g, n=40, seg=8); bolts([(R * math.cos(i * math.pi / 8), R * math.sin(i * math.pi / 8), .04) for i in range(16)], iron(), g, r=.016, h=.022, n=6); many([((R * .5, .022, .018), (R * .86 * math.cos(a), R * .86 * math.sin(a), .015), (0, 0, math.degrees(a))) for a in [i * math.pi / 3 for i in range(6)]], iron(), g, .003)
def cog(R, n, z, g, at=(0, 0), m=None, t=.04):
    m = m or iron(); cyl(R, t, (at[0], at[1], z), m, g, n=48, bevel=.004); many([((R * .16, R * .13, t), (at[0] + R * 1.06 * math.cos(a), at[1] + R * 1.06 * math.sin(a), z), (0, 0, math.degrees(a))) for a in [i * 2 * math.pi / n for i in range(n)]], m, g, .003); cyl(R * .22, t * 1.7, (at[0], at[1], z), brass(), g, n=16, bevel=.006); many([((R * 1.5, R * .10, t * 1.2), (at[0], at[1], z), (0, 0, a)) for a in (30, 90, 150)], m, g, .003)
def P_gear(g, R=.16): cog(R, 22, .05, g); cog(R * .52, 12, .05, g, (R * 1.62, R * .25), ochre()); rod([(0, R * 1.1, .085), (R * 1.62, R * .85, .085)], .012, M.dark, g); rod([(0, -R * 1.1, .085), (R * 1.75, -R * .35, .085)], .012, M.dark, g)
def P_pipes(g, w=.5):
    for i in range(4): y = -.10 + i * .065; hose([(-w / 2, y, .02), (-w / 2, y, .11), (-w * .2, y + .01 * i, .13), (w * .25, y, .12), (w / 2, y * .6, .10), (w / 2, y * .6, .0)], .020, copper(), g, 6); [cyl(.030, .03, (x, y, z), brass(), g, n=6, bevel=.003) for x, z in ((-w / 2, .05), (w / 2, .04))]
    box((.10, .30, .05), (0, 0, .10), iron(), g, bevel=.01)
def P_stack(g, h=.55, r=.085):
    cyl(r * 1.5, .03, (0, 0, .015), iron(), g, n=24); lathe([(r, 0), (r, h * .7), (r * 1.15, h * .72), (r * 1.15, h * .78), (r * .95, h * .8), (r * 1.05, h), (r * .86, h), (r * .80, h * .7), (.001, h * .65)], own('stack', '#6B6E70', rust=.5, soot=.7, metal=.5), g, n=28); lathe([(r * 1.35, h * .18), (r * 1.35, h * .60)], cream(), g, n=28, cap=False); many([((.02, .04, h * .3), (r * 1.36 * math.cos(a), r * 1.36 * math.sin(a), h * .39), (0, 0, math.degrees(a))) for a in [i * math.pi / 5 for i in range(10)]], M.gap, g, 0); hose([(r, 0, h * .12), (r * 2.2, 0, h * .10), (r * 2.8, .05, 0)], .022, copper(), g, 5)
def P_sleeve(g, r=.085, L=.34, off=None):
    c = root('sl'); c.parent = g; c.location = (0, 0, -r if off is None else -off); lathe([(r * 1.10, -L / 2), (r * 1.30, -L / 2 + .02), (r * 1.30, -L * .22), (r * 1.14, -L * .20), (r * 1.14, L * .20), (r * 1.30, L * .22), (r * 1.30, L / 2 - .02), (r * 1.10, L / 2)], brass(), c, axis='X', n=32); bolts([(x, r * 1.30 * math.cos(a), r * 1.30 * math.sin(a)) for x in (-L * .36, L * .36) for a in [i * math.pi / 4 for i in range(8)]], iron(), c, r=.014, h=.02, n=6); [torus(r * 1.18, .010, (x, 0, 0), iron(), c, 'X', n=30, seg=6) for x in (-.04, 0, .04)]
def rounds(pts, r, L, g, d=(0, 0, 1), tip=None):
    d = V(d).normalized(); q = d.to_track_quat('Z', 'Y').to_euler()
    for p in pts: e = root('rd'); e.parent = g; e.location = p; e.rotation_euler = q; lathe([(r, 0), (r, L * .62), (r * .8, L * .68), (.001, L * .68)], brass(), e, n=14); lathe([(r * .78, L * .66), (r * .74, L * .80), (r * .40, L * .94), (.001, L)], tip or own('tip', '#93412E'), e, n=14)
def P_ammo(g, s=1.0):
    box_ammo((.26 * s, .18 * s, .17 * s), (0, 0, 0), g, own('tin', '#6F7B52')); n = 13
    for i in range(n): t = i / (n - 1); x = .02 + t * .30; z = .18 * s + .10 * math.sin(min(1, t * 1.8) * math.pi) - max(0, t - .5) * .30; rounds([(x * s, -.05 * s, z)], .015 * s, .12 * s, g, (0, 1, .1))
    rod([(-.05 * s, 0, .18 * s), (-.05 * s, 0, .22 * s), (.05 * s, 0, .22 * s), (.05 * s, 0, .18 * s)], .008, brass(), g)
def P_shells(g, n=4, r=.045, L=.34):
    w = n * r * 2.5; rounds([((i - (n - 1) / 2) * r * 2.4, (i % 2) * .02, .02) for i in range(n)], r, L, g, tip=own('tip2', '#AC8640')); many([((w, .02, .035), (0, sy * r * 1.5, z), (0, 0, 0)) for sy in (-1, 1) for z in (.06, L * .45)] + [((.02, r * 3.2, .035), (sx * w / 2, 0, z), (0, 0, 0)) for sx in (-1, 1) for z in (.06, L * .45)], iron(), g, .003); box((w * 1.05, r * 3.6, .02), (0, 0, .01), M.wood, g, bevel=.004)
def P_rockets(g, nx=3, ny=2, r=.045, L=.46):
    for i in range(nx):
        for j in range(ny): y, z = (i - (nx - 1) / 2) * r * 2.3, r * 1.4 + j * r * 2.3; lathe([(r, -L / 2), (r, L / 2), (r * .86, L / 2), (r * .86, L / 2 - .03), (.001, L / 2 - .03)], blue(), g, (0, y, z), 'X', n=20); lathe([(r * .80, L / 2 - .05), (r * .72, L / 2 + .04), (r * .30, L / 2 + .12), (.001, L / 2 + .13)], own('tip', '#93412E'), g, (0, y, z), 'X', n=16)
    w = nx * r * 2.4; many([((.03, w, .02), (x, 0, z), (0, 0, 0)) for x in (-L * .3, L * .3) for z in (.005, ny * r * 2.4 + .01)] + [((.03, .02, ny * r * 2.5), (x, sy * w / 2, ny * r * 1.2), (0, 0, 0)) for x in (-L * .3, L * .3) for sy in (-1, 1)], iron(), g, .003)
def P_valve(g, R=.10): cyl(.035, .10, (0, 0, .05), brass(), g, n=16, bevel=.006); handwheel((0, 0, .12), R, g, own('valve', '#93412E'), spokes=4, r=R * .14); hose([(-.18, 0, .03), (-.08, 0, .05), (.08, 0, .05), (.20, -.03, .03)], .024, copper(), g, 5); cyl(.040, .04, (-.09, 0, .05), brass(), g, 'X', n=6, bevel=.003); cyl(.040, .04, (.09, 0, .05), brass(), g, 'X', n=6, bevel=.003); rod([(0, .02, .10), (0, .22, .16)], .012, iron(), g); ball(.026, (0, .23, .165), own('tip', '#93412E'), g)
def P_pots(g, n=4, col=None):
    box((n * .11, .10, .03), (0, 0, .015), iron(), g, bevel=.004)
    for i in range(n): x = (i - (n - 1) / 2) * .105; e = root('pot'); e.parent = g; e.location = (x, 0, .02); e.rotation_euler = (D(24), D((i - (n - 1) / 2) * 9), 0); lathe([(.042, 0), (.042, .17), (.036, .17), (.034, .14), (.001, .13)], own('pot', '#59614A'), e, n=20); lathe([(.044, .06), (.044, .10)], col or ochre(), e, n=20, cap=False)
    cable([(-n * .05, .05, .02), (0, .09, .05), (n * .05, .06, .02)], .008, M.ink, g)
def P_ram(g, L=.62): cyl(.048, L * .55, (-L * .18, 0, .08), ochre(), g, 'X', n=24, bevel=.008); cyl(.024, L * .5, (L * .28, 0, .08), own('chrome', '#C9CCCC', metal=.9, rough=.2, rust=0, fail=0), g, 'X', n=18, bevel=.003); [torus(.050, .008, (x, 0, .08), iron(), g, 'X', n=24, seg=6) for x in (-L * .42, L * .07)]; [box((.05, .12, .12), (x, 0, .05), iron(), g, bevel=.01) for x in (-L * .5, L * .5)]; hose([(-L * .35, .05, .10), (-L * .2, .12, .12), (0, .10, .05)], .014, M.rubber, g, 5); hose([(0, .05, .12), (.05, .13, .12), (.14, .10, .03)], .014, M.rubber, g, 5)
def P_coil(g, r=.08, h=.30):
    cyl(r * 1.5, .03, (0, 0, .015), iron(), g, n=24); lathe([(r * .8, .02), (r * .8, h)], own('slate', '#3A3F44', rust=0), g, n=24)
    tag(tube([(r * math.cos(t * .42), r * math.sin(t * .42), .05 + t / 150 * (h - .08)) for t in range(150)], .011, copper(), g), True); [lathe([(r * 1.0, z), (r * 1.35, z + .012), (r * 1.0, z + .024)], cream(), g, n=24) for z in (.03, h - .02)]; ball(r * .62, (0, 0, h + r * .55), brass(), g); rod([(r * 1.8, 0, .0), (r * 1.8, 0, h * .8), (r * .9, 0, h + r * .7)], .012, iron(), g); ball(.024, (r * .95, 0, h + r * .7), brass(), g)
def P_bags(g, n=4):
    for j in range(2):
        for i in range(n - j): sack(((i - (n - 1 - j) / 2) * .20, RNG.uniform(-.01, .01), .05 + j * .085), (.23, .15, .10), g, cloth('canvas'), rot=(0, 0, RNG.uniform(-6, 6)), ties=0)
def P_tyres(g, n=1, R=.13): [old_tyre(((i - (n - 1) / 2) * R * 2.2, 0, R * .28), R, g, axis='Z') for i in range(n)]; rod([(-n * R, R * .6, .05), (0, R * 1.0, .07), (n * R, R * .6, .05)], .012, M.rope, g)
def P_bottles(g, n=3, r=.055, h=.34):
    for i in range(n): bottle(((i - (n - 1) / 2) * r * 2.3, 0, .01), r, h, g, (blue(), cream(), ochre())[i % 3])
    many([((n * r * 2.5, .012, .03), (0, -r * 1.05, z), (0, 0, 0)) for z in (h * .3, h * .62)], iron(), g, .002); hose([(-n * r, 0, h + .05), (0, .02, h + .12), (n * r, 0, h + .04), (n * r * 1.5, 0, .05)], .010, copper(), g, 5)
def P_optic(g, s=1.0):
    for a in (90, 210, 330): rod([(.11 * s * math.cos(D(a)), .11 * s * math.sin(D(a)), 0), (0, 0, .20 * s)], .010, M.wood, g)
    cyl(.035 * s, .05 * s, (0, 0, .21 * s), brass(), g, n=18, bevel=.005); e = root('tel'); e.parent = g; e.location = (0, 0, .28 * s); e.rotation_euler = (0, D(-8), D(-30)); lathe([(.034 * s, -.18 * s), (.034 * s, .02 * s), (.046 * s, .03 * s), (.050 * s, .20 * s), (.040 * s, .20 * s), (.038 * s, .185 * s), (.001, .18 * s)], brass(), e, axis='X', n=24); cyl(.038 * s, .004, (.188 * s, 0, 0), M.glass, e, 'X', n=20, bevel=0); torus(.07 * s, .008 * s, (0, .05 * s, 0), iron(), e, 'Y', n=24, seg=6)
def P_dish(g, R=.15): rod([(0, 0, 0), (0, 0, .16)], .020, iron(), g); e = root('dish'); e.parent = g; e.location = (0, 0, .24); e.rotation_euler = (D(58), 0, D(24)); lathe([(.02, 0), (R * .5, .018), (R, .07), (R * 1.03, .07), (R * .5, .008), (.02, -.012)], cream(), e, n=36); rod([(0, 0, 0), (0, 0, .17)], .008, iron(), e); ball(.022, (0, 0, .17), own('tip', '#93412E'), e); [rod([(R * .9 * math.cos(D(a)), R * .9 * math.sin(D(a)), .065), (0, 0, .16)], .005, iron(), e) for a in (0, 120, 240)]; cable([(0, 0, .02), (.06, .03, .03), (.14, .02, 0)], .009, M.ink, g)
def P_bell(g, s=3.0): b = bell((0, 0, 0), g, None, 0, .042); b.scale = (s, s, s)
def P_mines(g, n=2, R=.13):
    for i in range(n): x = (i - (n - 1) / 2) * R * 2.2; lathe([(R, .0), (R * 1.05, .03), (R, .07), (R * .70, .10), (.001, .11)], own('mine', '#4B5358'), g, (x, 0, i * .01), n=32); torus(R * 1.02, .010, (x, 0, .035), ochre(), g, n=36, seg=6); [cyl(.012, .05, (x + R * .6 * math.cos(a), R * .6 * math.sin(a), .12), brass(), g, n=10, bevel=.002) for a in (.4, 2.5, 4.6)]
def P_buoy(g, R=.13): torus(R * .8, .03, (0, 0, .03), M.rope, g, n=28, seg=8); ball(R, (0, 0, R * 1.05), ochre(), g, n=28); lathe([(R * 1.015, R * .85), (R * 1.015, R * 1.25)], cream(), g, n=32, cap=False); cyl(.012, .22, (0, 0, R * 2.1 + .08), iron(), g, n=10, bevel=0); lantern((0, 0, R * 2.1 + .17), g, r=.034); lifebuoy((0, 0, .03), g, R=.001, r=.0005) if False else None
def P_lattice(g, L=.9): lattice((-L / 2, 0, .07), (L / 2, 0, .07), .12, .12, g, ochre(), n=9, r=.013, r2=.008); [box((.06, .20, .10), (x, 0, .04), iron(), g, bevel=.008) for x in (-L / 2, L / 2)]
def P_governor(g, s=1.0):
    cyl(.07 * s, .06 * s, (0, 0, .03 * s), iron(), g, n=24, bevel=.008); cyl(.014 * s, .34 * s, (0, 0, .20 * s), brass(), g, n=12, bevel=0); cyl(.035 * s, .03 * s, (0, 0, .36 * s), brass(), g, n=18, bevel=.005); cyl(.04 * s, .04 * s, (0, 0, .13 * s), brass(), g, n=18, bevel=.005)
    for sd in (-1, 1): rod([(0, 0, .35 * s), (sd * .11 * s, 0, .24 * s), (0, 0, .13 * s)], .010 * s, iron(), g); ball(.046 * s, (sd * .115 * s, 0, .235 * s), brass(), g)
def P_fan(g, R=.20, up=True):
    e = root('fan'); e.parent = g; e.location = (0, 0, R + .05 if up else .05); e.rotation_euler = (0, D(90) if up else 0, 0); lathe([(R, -.05), (R * 1.05, -.05), (R * 1.08, .05), (R * 1.02, .06), (R, .05)], ochre(), e, n=44, closed=True); cyl(R * .22, .12, (0, 0, 0), brass(), e, n=24, bevel=.02)
    for i in range(5): a = i * 72; box((R * .76, R * .30, .012), (R * .56 * math.cos(D(a)), R * .56 * math.sin(D(a)), 0), cream(), e, rot=(0, 26, 0) if False else (26, 0, a), bevel=.003)
    [torus(R * q, .005, (0, 0, .07), iron(), e, n=40, seg=5) for q in (.45, .75, 1)]; many([((R * 2, .008, .008), (0, 0, .07), (0, 0, a)) for a in (0, 45, 90, 135)], iron(), e)
    if up: many([((.06, .03, .12), (0, y, .05), (0, 0, 0)) for y in (-R * .6, R * .6)], iron(), g, .004)
def P_bomb(g, r=.07, L=.40):
    lathe([(.001, L * .5), (r * .4, L * .46), (r * .9, L * .28), (r, L * .10), (r, -L * .12), (r * .5, -L * .38), (r * .42, -L * .5), (.001, -L * .5)], own('bomb', '#6F7B52'), g, (0, 0, r * 1.2), 'X', n=26); lathe([(r * 1.02, L * .02), (r * 1.02, L * .08)], ochre(), g, (0, 0, r * 1.2), 'X', n=26, cap=False); many([((L * .18, r * 2, .008), (-L * .44, 0, r * 1.2), (a, 0, 0)) for a in (45, 135)], iron(), g, .001); [torus(r * 1.08, .008, (x, 0, r * 1.2), iron(), g, 'X', n=24, seg=6) for x in (-L * .1, L * .2)]; box((L * .5, .05, .05), (0, 0, .01), iron(), g, bevel=.004)
def P_cork(g, n=5):
    ck = fabric('cork', '#B08A5A', .45, .1)
    for i in range(n): o = box((.15, .13, .12), ((i - (n - 1) / 2) * .165, RNG.uniform(-.01, .01), .065), ck, g, rot=(RNG.uniform(-4, 4), 0, RNG.uniform(-5, 5)), bevel=.015); dent(o, .012, 8, 4, i)
    for y in (-.035, .035): lash([(-(n * .083), y, .02), (-(n * .08), y, .13), (0, y, .135), (n * .08, y, .13), (n * .083, y, .02)], g, .009)
def P_tiles(g, nx=5, ny=3, s=.085): [box((s * .93, s * .93, .035), ((i - (nx - 1) / 2) * s, (j - (ny - 1) / 2) * s, .02), cream() if (i + j) % 4 else blue(), g, rot=(RNG.uniform(-2, 2), RNG.uniform(-2, 2), 0), bevel=.010) for i in range(nx) for j in range(ny)]; many([((nx * s * 1.05, .014, .04), (0, sy * ny * s * .52, .02), (0, 0, 0)) for sy in (-1, 1)], iron(), g, .003)
def P_links(g, n=5):
    for i in range(n): x = (i - (n - 1) / 2) * .115; box((.10, .30, .035), (x, 0, .025), iron(), g, rot=(RNG.uniform(-3, 3), RNG.uniform(-3, 3), 0), bevel=.006); many([((.030, .27, .04), (x, 0, .055), (0, 0, 0)), ((.05, .05, .06), (x, 0, .055), (0, 0, 0))], iron(), g, .005); [cyl(.016, .12, (x, y, .025), brass(), g, 'X', n=10, bevel=.002) for y in (-.13, .13)]
def P_gen(g, r=.12, L=.36): lathe([(r * .5, -L / 2), (r, -L * .42), (r, L * .42), (r * .5, L / 2), (.001, L / 2)], blue(), g, (0, 0, r * 1.15), 'X', n=32); many([((L * .7, .012, .03), (0, r * 1.0 * math.cos(a), r * 1.15 + r * 1.0 * math.sin(a)), (math.degrees(a) + 90, 0, 0)) for a in [i * math.pi / 8 for i in range(16)]], iron(), g, .002); cyl(r * .42, .10, (L * .56, 0, r * 1.15), copper(), g, 'X', n=28, bevel=.004); many([((L * .8, r * 1.8, .03), (0, 0, .015), (0, 0, 0))], iron(), g, .004); cable([(L * .6, 0, r * 1.6), (L * .8, .05, r * 1.4), (L * .9, .1, .02)], .014, copper(), g); cable([(L * .55, -.03, r * 1.6), (L * .7, -.10, r * 1.2), (L * .8, -.12, .02)], .014, M.ink, g)
def P_teeth(g, w=1.5, n=9): box((w, .10, .04), (0, 0, .03), iron(), g, bevel=.006); many([((w / n * .72, .20, .035), ((i - (n - 1) / 2) * w / n, -.11, .05), (14, 0, RNG.uniform(-3, 3))) for i in range(n)], ochre(), g, .010); bolts([((i - (n - 1) / 2) * w / n, .0, .055) for i in range(n)], iron(), g, r=.018, h=.02, n=6)
def P_rods(g, L=.7): [cyl(.016, L, (0, -.06 + i * .045, .05), copper(), g, 'X', n=12, bevel=.003) for i in range(4)]; [cyl(.026, .05, (L * .5, -.06 + i * .045, .05), cream(), g, 'X', n=12, bevel=.005) for i in range(4)]; [box((.04, .24, .06), (x, .01, .04), own('slate', '#3A3F44', rust=0), g, bevel=.006) for x in (-L * .36, 0, L * .3)]
def P_caps(g, n=4, r=.062, h=.24):
    for i in range(n): x = (i - (n - 1) / 2) * r * 2.25; cyl(r, h, (x, 0, h / 2 + .01), blue() if i % 2 else cream(), g, n=24, bevel=.012); lathe([(r * .3, h), (r * .42, h + .02), (r * .3, h + .04), (r * .42, h + .06), (.001, h + .06)], cream(), g, (x, 0, 0), n=16); ball(.020, (x, 0, h + .08), brass(), g)
    rod([((i - (n - 1) / 2) * r * 2.25, 0, h + .085) for i in range(n)], .010, copper(), g); many([((n * r * 2.35, .012, .03), (0, -r * 1.03, h * .5), (0, 0, 0))], iron(), g, .002)
def P_vane(g): rod([(0, 0, 0), (0, 0, .26)], .010, iron(), g); e = root('vane'); e.parent = g; e.location = (0, 0, .26); e.rotation_euler = (0, 0, D(-12)); rod([(-.20, 0, 0), (.16, 0, 0)], .008, brass(), e); mesh([(-.20, 0, .07), (-.10, 0, .0), (-.20, 0, -.07), (-.26, 0, 0)], [(0, 1, 2, 3)], ochre(), e).modifiers.new('s', 'SOLIDIFY').thickness = .006; lathe([(.028, .10), (.001, .20)], brass(), e, axis='X', n=12); [ball(.028, (.07 * math.cos(a), .07 * math.sin(a), -.06), own('tip', '#93412E'), e, cut=0) for a in (0, 2.1, 4.2)]; torus(.07, .004, (0, 0, -.06), iron(), e, n=24, seg=5)
def P_oil(g): [can((x, 0, 0), g, m, size=(.085, .16, .20)) for x, m in ((-.10, ochre()), (0, own('tip', '#93412E')))]; lantern((.11, 0, .0), g, r=.05); lash([(-.16, 0, .02), (-.15, -.09, .10), (.02, -.09, .12), (.15, -.06, .10)], g, .008)
def P_dial(g, R=.10): cyl(R * 1.2, .05, (0, 0, .025), iron(), g, n=32, bevel=.008); torus(R, .014, (0, 0, .055), brass(), g, n=36, seg=8); cyl(R * .94, .008, (0, 0, .052), cream(), g, n=32, bevel=0); many([((.008, R * .16, .004), (R * .76 * math.cos(a), R * .76 * math.sin(a), .058), (0, 0, math.degrees(a) - 90)) for a in [i * math.pi / 6 for i in range(12)]], M.ink, g); many([((.010, R * .7, .006), (0, R * .28, .062), (0, 0, -24))], own('tip', '#93412E'), g); handwheel((R * 1.9, 0, .06), R * .55, g, brass(), spokes=4); hose([(-R, -R * .6, .03), (-R * 2, -R * .9, .05), (-R * 2.6, -R * .3, .01)], .014, copper(), g, 5)
def P_plate2(g, w=.42, h=.46): plate((w, h, .04), (0, 0, .03), iron(), g, rivets=.06, amp=.004, bevel=.02); plate((w * .5, h * .4, .02), (0, h * .05, .06), ochre(), g, rivets=.05, amp=.004)
def P_rudder(g, w=.34, h=.62): plate((w, h, .020), (0, 0, .02), cream(), g, rot=(0, 0, -6), rivets=.06, amp=.006); many([((w * .9, .025, .02), (0, y, .035), (0, 0, -6)) for y in (-h * .3, 0, h * .3)], ochre(), g, .003)
def P_collar(g, r=.06): [lathe([(r, z), (r * 1.5, z + .01), (r * 1.5, z + .05), (r, z + .06)], brass(), g, n=24) for z in (-.16, .14)]; [rod([(r * 1.3 * math.cos(a), r * 1.3 * math.sin(a), -.14), (r * 1.3 * math.cos(a + .9), r * 1.3 * math.sin(a + .9), .17)], .014, iron(), g) for a in [i * 2 * math.pi / 5 for i in range(5)]]
def P_super(g): lathe([(.05, -.10), (.13, -.08), (.15, -.02), (.13, .05), (.05, .07), (.001, .07)], iron(), g, (0, 0, .16), 'Y', n=32); lathe([(.045, 0), (.062, .14), (.075, .15), (.060, .15), (.045, .02), (.001, .02)], brass(), g, (0, -.07, .16), 'Y', rot=(180, 0, 0) if False else (0, 0, 0), n=24); hose([(.0, .0, .30), (.10, .0, .32), (.20, .02, .22), (.22, .02, .02)], .040, copper(), g, 6); [torus(.044, .008, p, iron(), g, a, n=20, seg=6) for p, a in (((.05, 0, .325), 'X'), ((.22, .02, .08), 'Z'))]

# place: pixel of the hung picture, how it lies (side, front, top, n = the surface itself), then optional plane=(axis, value), yaw, roll, off and the builder's own sizes
FIT = dict(
    kestrel=dict(a1=[(P_patch, 640, 752, 'side', dict(plane=(1, -.44), w=.62, h=.20))], a2=[(P_door, 690, 862, 'side', dict(plane=(1, -.50), w=.80, h=.30))], a3=[(P_plough, 1052, 925, 'front', dict(plane=(0, 1.36), w=1.0, h=.30))],
        e1=[(P_cyls, 520, 705, 'top', dict(plane=(2, .78), n=3, r=.055, yaw=90))], e2=[(P_ring, 836, 1010, 'side', dict(R=.21)), (P_ring, 356, 868, 'side', dict(R=.21))], e3=[(P_gear, 470, 832, 'side', dict(plane=(1, -.47), R=.12))],
        p1=[(P_sleeve, 905, 672, 'side', dict(r=.034, L=.30, yaw=-9)), (P_sleeve, 925, 655, 'side', dict(r=.034, L=.30, yaw=-9))], p2=[(P_ammo, 682, 640, 'top', dict(yaw=-9, s=.9))], p3=[(P_shells, 945, 845, 'n', dict(n=4, r=.03, L=.20))],
        s1=[(P_rockets, 760, 566, 'top', dict(nx=1, ny=1, r=.055, L=.50, yaw=-9))], s2=[(P_valve, 872, 800, 'side', dict(R=.075))], s3=[(P_pots, 372, 762, 'n', dict(n=3))]),
    bulwark=dict(a1=[(P_patch, 500, 862, 'side', dict(plane=(1, -1.18), w=.62, h=.30))], a2=[(P_door, 1120, 872, 'n', dict(w=.50, h=.95, m='ochre', roll=0))], a3=[(P_door, 382, 842, 'side', dict(w=.50, h=.34))],
        e1=[(P_pipes, 486, 712, 'top', dict(w=.46))], e2=[(P_ring, 1010, 1068, 'side', dict(R=.17)), (P_ring, 925, 1072, 'side', dict(R=.17))], e3=[(P_stack, 392, 668, 'top', dict(h=.60, r=.085))],
        p1=[(P_sleeve, 1195, 826, 'side', dict(r=.085, L=.34, yaw=-9))], p2=[(P_shells, 880, 892, 'top', dict(n=4, r=.045, L=.34))], p3=[(P_bell, 745, 662, 'top', dict(s=3.4, yaw=-9))],
        s1=[(P_ammo, 858, 655, 'top', dict(s=1.1, yaw=-9))], s2=[(P_ram, 1015, 815, 'n', dict(L=.62))], s3=[(P_coil, 640, 625, 'top', dict(r=.085, h=.28))]),
    sandpiper=dict(a1=[(P_patch, 560, 965, 'n', dict(w=.70, h=.30, off=.07)), (P_patch, 800, 1010, 'n', dict(w=.60, h=.28, off=.05))], a2=[(P_cork, 560, 878, 'top', dict(n=6, off=.06))], a3=[(P_tyres, 985, 985, 'n', dict(n=1, R=.16)), (P_tyres, 1080, 950, 'n', dict(n=1, R=.16)), (P_tyres, 1132, 880, 'n', dict(n=1, R=.16))],
        e1=[(P_dial, 452, 690, 'front', dict(R=.10))], e2=[(P_fan, 1030, 875, 'top', dict(R=.15))], e3=[(P_fan, 640, 845, 'top', dict(R=.20))],
        p1=[(P_shells, 775, 800, 'top', dict(n=4, r=.035, L=.28))], p2=[(P_rockets, 628, 640, 'top', dict(nx=3, ny=1, r=.048, L=.46))], p3=[(P_dish, 790, 585, 'top', dict(R=.15))],
        s1=[(P_ammo, 620, 705, 'side', dict(s=1.0))], s2=[(P_bottles, 450, 838, 'top', dict(n=3, r=.055, h=.34))], s3=[(P_coil, 900, 800, 'top', dict(r=.07, h=.24))]),
    anvil=dict(a1=[(P_door, 1088, 905, 'side', dict(w=.46, h=.46))], a2=[(P_bags, 560, 748, 'top', dict(n=4))], a3=[(P_lattice, 640, 856, 'side', dict(L=.80))],
        e1=[(P_gear, 640, 905, 'side', dict(R=.12))], e2=[(P_ring, 928, 1018, 'side', dict(R=.17)), (P_ring, 762, 970, 'side', dict(R=.17))], e3=[(P_ram, 1180, 955, 'front', dict(L=.70))],
        p1=[(P_shells, 405, 712, 'top', dict(n=4, r=.05, L=.34))], p2=[(P_dial, 745, 715, 'side', dict(R=.10))], p3=[(P_bomb, 890, 765, 'top', dict(r=.10, L=.60))],
        s1=[(P_pots, 1040, 742, 'top', dict(n=4))], s2=[(P_optic, 1240, 700, 'top', dict(s=1.25))], s3=[(P_pots, 1120, 702, 'top', dict(n=4, col='red'))]),
    lamprey=dict(a1=[(P_patch, 490, 895, 'side', dict(plane=(1, -.94), w=.60, h=.28))], a2=[(P_tiles, 1065, 815, 'n', dict(nx=4, ny=3))], a3=[(P_teeth, 1085, 1030, 'front', dict(w=1.6, n=9))],
        e1=[(P_governor, 820, 790, 'top', dict(s=1.1))], e2=[(P_links, 670, 925, 'side', dict(n=5))], e3=[(P_stack, 600, 770, 'top', dict(h=.60, r=.085))],
        p1=[(P_caps, 480, 820, 'top', dict(n=4))], p2=[(P_rods, 740, 800, 'side', dict(L=.80))], p3=[(P_coil, 330, 805, 'top', dict(r=.085, h=.34))],
        s1=[(P_mines, 770, 905, 'top', dict(n=2, R=.12))], s2=[(P_gen, 660, 840, 'top', dict(r=.12, L=.34))], s3=[(P_buoy, 975, 690, 'top', dict(R=.12))]),
    petrel=dict(a1=[(P_patch, 902, 878, 'side', dict(w=.34, h=.22))], a2=[(P_plate2, 812, 845, 'side', dict(w=.30, h=.32))], a3=[(P_collar, 688, 620, 'top', dict(plane=(1, 0), r=.07))],
        e1=[(P_governor, 688, 540, 'top', dict(plane=(1, 0), s=.8))], e2=[(P_rudder, 318, 640, 'side', dict(w=.40, h=.62))], e3=[(P_super, 600, 665, 'top', dict())],
        p1=[(P_sleeve, 1085, 942, 'side', dict(r=.034, L=.34, roll=-8))], p2=[(P_ammo, 985, 815, 'top', dict(s=.95))], p3=[(P_dial, 1005, 900, 'side', dict(R=.08))],
        s1=[(P_bomb, 780, 925, 'side', dict(plane=(1, -.34), r=.065, L=.46))], s2=[(P_vane, 985, 690, 'top', dict())], s3=[(P_oil, 470, 790, 'top', dict(plane=(1, -.12)))]))

def fit(uid):
    """Render every upgrade as a layer of its own over the hung rig: the part with the light of the deck on it, and the shadow it throws."""
    import json; from bpy_extras.object_utils import world_to_camera_view as wcv; h, t, g = hung(uid, 64); s = bpy.context.scene; cam = s.camera; bpy.context.view_layer.update(); old = [o for o in s.objects if o.type in {'MESH', 'CURVE', 'FONT'}]; dg = bpy.context.evaluated_depsgraph_get(); out = {}
    fr = [cam.matrix_world @ p for p in cam.data.view_frame(scene=s)]; eye = cam.matrix_world.translation; tr, br, bl, tl = fr
    for key, items in FIT[uid].items():
        RNG.seed(sum(map(ord, uid + key))); made = root(f'{uid}_{key}'); spots = []
        for fn, px, py, how, kw in items:
            kw = dict(kw); pl, yaw, roll_, off = kw.pop('plane', None), kw.pop('yaw', 0), kw.pop('roll', 0), kw.pop('off', 0); u, v = px / W, py / H; d = (tl.lerp(tr, u).lerp(bl.lerp(br, u), v) - eye).normalized(); nr = V((0, 0, 1))
            if pl: at = eye + d * ((pl[1] - eye[pl[0]]) / d[pl[0]])
            else:
                for i in range(60):        # thin things are easy to miss: look around the spot
                    r_, a_ = 3.2 * math.sqrt(i), i * 2.4; u, v = (px + r_ * math.cos(a_)) / W, (py + r_ * math.sin(a_)) / H; d = (tl.lerp(tr, u).lerp(bl.lerp(br, u), v) - eye).normalized(); ok, at, nr, *_ = s.ray_cast(dg, eye, d)
                    if ok: break
                if not ok: print('MISS', uid, key); at = eye + d * ((0 - eye.y) / d.y)
            if how == 'side': b = (V((1, 0, 0)), V((0, 0, 1)), V((0, -1, 0)))
            elif how == 'front': b = (V((0, 1, 0)), V((0, 0, 1)), V((1, 0, 0)))
            elif how == 'top': b = (V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)))
            else: z = nr if nr.dot(d) < 0 else -nr; x = V((1, 0, 0)) if abs(z.x) < .8 else V((0, 1, 0)); x = (x - z * x.dot(z)).normalized(); y = z.cross(x); b = (x, y, z)
            e = root(key); e.parent = made; import mathutils; m = mathutils.Matrix((b[0], b[1], b[2])).transposed().to_4x4(); m = mathutils.Matrix.Translation(at + b[2] * off) @ mathutils.Matrix.Rotation(D(yaw), 4, 'Z') @ m @ mathutils.Matrix.Rotation(D(roll_), 4, 'Z'); e.matrix_world = m
            for q in ('m', 'col'):
                if isinstance(kw.get(q), str): kw[q] = dict(ochre=ochre, red=lambda: own('tip', '#93412E'))[kw[q]]()
            fn(e, **kw); spots.append(e)
        settle(made); bpy.context.view_layer.update(); new = parts(made); P = []
        for o in new: P += [wcv(s, cam, o.matrix_world @ V(c)) for c in o.bound_box]
        x0, x1, y0, y1 = min(p.x for p in P), max(p.x for p in P), 1 - max(p.y for p in P), 1 - min(p.y for p in P); x0, x1, y0, y1 = max(0, int(x0 * W) - 26), min(W, int(x1 * W) + 34), max(0, int(y0 * H) - 26), min(H, int(y1 * H) + 44)
        s.render.use_border = s.render.use_crop_to_border = True; s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = x0 / W, x1 / W, 1 - y1 / H, 1 - y0 / H
        for o in old: o.is_holdout = True
        A = k._render()
        for o in old: o.is_holdout = False; o.is_shadow_catcher = True
        for o in parts(g): o.is_shadow_catcher = False; o.is_holdout = True
        for o in new: o.visible_camera = False
        B = k._render()
        for o in old: o.is_shadow_catcher = o.is_holdout = False
        lit = A[..., :3].max(-1, keepdims=True) > .5; C = grit.grade(A, 1.04, .94); C = np.where(np.isnan(C), lit.astype(np.float32), C); C[..., :3] = np.clip(C[..., :3] * 1.06, 0, 1); a, sh = C[..., 3:4], np.clip(B[..., 3:4] * 1.12 - .04, 0, 1); hh, ww = a.shape[:2]; ex, ey = np.minimum(np.arange(ww), np.arange(ww)[::-1]) / 26, np.minimum(np.arange(hh), np.arange(hh)[::-1]) / 26; sh = sh * np.clip(np.minimum(ex[None, :], ey[:, None]), 0, 1)[..., None]; al = a + sh * (1 - a); R = np.dstack([np.where(al > 1e-3, C[..., :3] * a / np.maximum(al, 1e-3), 0), al]).astype(np.float32); R = k.bleed(R, 4); k.save_png(R, f'{OUT_}/{uid}_{key}.png')
        q = wcv(s, cam, spots[0].matrix_world @ V((0, 0, .06))); out[key] = dict(x=x0, y=y0, w=R.shape[1], h=R.shape[0], ax=round(q.x * W), ay=round((1 - q.y) * H)); s.render.use_border = False
        for o in [made, *made.children_recursive]: bpy.data.objects.remove(o)
        print('PART', uid, key, out[key])
    json.dump(out, open(f'{OUT_}/{uid}.json', 'w'))
OUT_ = ''

# ---------------------------------------------------------------- the chart
def chart(work):
    """art-src/ui-shore/chart.py draws the sheet; here it becomes paper: folded, curled, held down with brass, under a lamp. Seen straight from above, so a point of the page is the same point of the picture."""
    rigs.fresh(160 if not DRAFT else 32); RNG.seed(7); dark(0.10); s = bpy.context.scene; s.render.film_transparent = False; r = root('chart'); PW, PH = 25.8, 10.8; px = lambda x, y: ((x + 330 - 1290) / 100, (540 - y) / 100)
    m = bpy.data.materials.new('sheet'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; im = t.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(work + '/map.png'); im.interpolation = 'Cubic'; tc = t.nodes.new('ShaderNodeTexCoord'); t.links.new(tc.outputs['UV'], im.inputs[0]); t.links.new(im.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .82; b.inputs['Specular IOR Level'].default_value = .25
    nt = t.nodes.new('ShaderNodeTexNoise'); nt.inputs['Scale'].default_value = 34; nt.inputs['Detail'].default_value = 8; t.links.new(tc.outputs['Object'], nt.inputs[0]); bp = t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .16; bp.inputs['Distance'].default_value = .02; t.links.new(nt.outputs[0], bp.inputs['Height']); t.links.new(bp.outputs[0], b.inputs['Normal'])
    nx, ny = 516, 216; v, f, uv = [], [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, w = i / nx, j / ny; q = u * 6; fo = abs(q - round(q)); ridge = (1 if round(q) % 2 else -1) * math.exp(-fo * 13) * .075 * (0 if round(q) in (0, 6) else 1); fv = abs(w - .5); z = ridge + math.exp(-fv * 26) * .060 * (1 if int(q) % 2 else -.7); P = V((u * 25.8, w * 10.8, 0))
            z += mnoise.noise(P * .42) * .10 + mnoise.noise(P * 1.5 + V((9, 0, 0))) * .030 + abs(mnoise.noise(P * 3.4)) * .018; c = max(0, 1 - (min(u, 1 - u) * 25.8 + min(w, 1 - w) * 10.8) / 2.2); z += c * c * .7; v.append(((u - .5) * PW, (w - .5) * PH, z))
    for j in range(ny):
        for i in range(nx): a = j * (nx + 1) + i; f.append((a, a + 1, a + nx + 2, a + nx + 1))
    o = mesh(v, f, m, r); me = o.data; l = me.uv_layers.new(name='u').data
    for p in me.polygons:
        p.use_smooth = True
        for li in p.loop_indices: co = me.vertices[me.loops[li].vertex_index].co; l[li].uv = (co.x / PW + .5, co.y / PH + .5)
    objs = []
    def at(x, y, z=0.12, rot=0): g = root('ob'); g.parent = r; X, Y = px(x, y); g.location = (X, Y, z); g.rotation_euler = (0, 0, D(rot)); objs.append(g); return g
    g = at(905, 985, rot=-6); bz = brass(); st = own('steelp', '#A9ABA8', metal=.9, rough=.3, rust=.12, fail=0, soot=.4)        # dividers
    for sd in (-1, 1): e = root('leg'); e.parent = g; e.location = (-1.25, 0, .06 + sd * .015); e.rotation_euler = (0, 0, D(sd * 9)); rod([(0, 0, 0), (.6, sd * .05, 0), (1.5, sd * .02, 0)], .055, bz, e); lathe([(.05, 1.45), (.062, 1.5), (.05, 1.62), (.018, 1.9), (.004, 2.75)], st, e, axis='X', n=14)
    lathe([(.001, 0), (.15, 0), (.16, .03), (.16, .10), (.12, .13), (.001, .13)], bz, g, (-1.25, 0, 0), n=32); lathe([(.05, .13), (.06, .15), (.04, .17), (.001, .17)], st, g, (-1.25, 0, 0), n=20)
    g = at(1236, 1012, rot=11); lathe([(.001, -1.0), (.016, -.98), (.066, -.80), (.066, .78)], own('pencil', '#8E3B2C', metal=0, rough=.5, rust=0), g, (0, 0, .06), 'X', n=6); lathe([(.066, .78), (.069, .80), (.069, .90), (.06, .91), (.06, 1.0), (.001, 1.02)], bz, g, (0, 0, .06), 'X', n=16)        # pencil
    g = at(-176, 900, rot=20); lathe([(.001, 0), (.62, 0), (.66, .05), (.66, .26), (.60, .30), (.56, .24), (.001, .22)], bz, g, n=56); cyl(.55, .01, (0, 0, .235), own('card', '#CFC3A0', metal=0), g, n=48, bevel=0); mesh([(-.42, 0, .27), (0, -.06, .27), (.42, 0, .27), (0, .06, .27)], [(0, 1, 2, 3)], own('tip', '#93412E'), g, rot=(0, 0, 33)); cyl(.03, .06, (0, 0, .26), bz, g, n=14, bevel=.01)        # boat compass
    g = at(2112, 168, rot=0); lathe([(.001, .05), (.40, .05), (.44, .12), (.46, .9), (.50, .92), (.50, .98), (.43, .98), (.42, .60), (.001, .60)], own('mug', '#C9C2AC', metal=0, rough=.35, rust=.5, fail=.3), g, n=48); cyl(.415, .01, (0, 0, .78), own('tea', '#3A2413', metal=0, rough=.08, rust=0, fail=0, soot=0), g, n=40, bevel=0); rod(smooth([(.44, 0, .75), (.74, 0, .72), (.74, 0, .30), (.45, 0, .26)], 8), .05, own('mug', '#C9C2AC'), g)
    for x, y in ((-268, 66), (2196, 1012)): g = at(x, y); lathe([(.001, 0), (.42, 0), (.45, .06), (.40, .40), (.20, .55), (.15, .60), (.18, .70), (.001, .72)], own('lead', '#5E6163', metal=.7, rough=.6, rust=.1), g, n=40)        # lead weights on the corners
    for x, y, R in ((1840, 968, .19), (1866, 1000, .15)): g = at(x, y); lathe([(.001, .05), (R * .86, .05), (R * .9, .06), (R, .06), (R, 0), (.001, 0)], bz, g, n=36)
    settle(r); area((-13, 8, 9), (1, 0, 0), 1500, (1, .90, .76), 2.4); area((14, 5, 8), (3, 0, 0), 620, (.84, .90, 1), 5); area((0, -2, 14), (0, 0, 0), 560, (1, .97, .92), 14)
    c = s.camera; c.data.type = 'ORTHO'; c.data.sensor_fit = 'HORIZONTAL'; c.data.ortho_scale = PW; c.location = (0, 0, 20); c.rotation_euler = (0, 0, 0); s.render.resolution_x, s.render.resolution_y = 2580, 1080; s.render.pixel_aspect_x = s.render.pixel_aspect_y = 1; s.render.resolution_percentage = 50 if DRAFT else 100
    shoot(f'{OUT_}/chart.png', 1.0, 1.0); o.hide_render = True; s.render.film_transparent = True; s.cycles.samples = 8; a = k._render(); k.save_png(np.dstack([a[..., 3]] * 3 + [np.ones_like(a[..., 3])]), f'{OUT_}/chart_objects.png')

# ---------------------------------------------------------------- the ship's side
def hull():
    """The Constancy from the ramp: the plate where jobs are chalked."""
    rigs.fresh(200 if not DRAFT else 32); RNG.seed(11); dark(0.06); s = bpy.context.scene; s.render.film_transparent = False; r = root('hull'); sx = 12.9
    blk = grit.paint('uh_side', '#27302E', fail=0.50, rust=1.0, soot=0.5, salt=0.16, scale=0.42, dent=0.9, rough=.72); red = grit.paint('uh_boot', '#6A2F22', fail=0.62, rust=1.0, soot=0.6, salt=0.8, scale=0.5, dent=0.9); cr = grit.paint('uh_cream', '#A79C80', fail=0.6, rust=0.9, soot=0.6, salt=.3, scale=0.5, dent=0.7); wb = grit.paint('uh_weld', '#3B3A34', fail=.2, rust=1.0, soot=.5, scale=1.4)
    xs = [-7.6, -4.9, -2.1, .5, 3.2, 5.9, 8.2]
    for j, (z0, z1, m) in enumerate(((-3.6, -1.95, red), (-1.95, -.05, blk), (-.05, 1.85, blk), (1.85, 3.6, cr))):
        off = .9 if j % 2 else 0
        for a, b in zip(xs, xs[1:]): x0, x1 = a + off, b + off; o = box((x1 - x0 - .02, .04, z1 - z0 - .02), ((x0 + x1) / 2, (j % 2) * .025, (z0 + z1) / 2), m, r, bevel=.006); dent(o, .055, 1.1, 8, int(a * 7 + j * 31)); weld((x1, -.02, z0), (x1, -.02, z1), r, .017, wb); bolts([(x1 - .12, -.035, z0 + (i + .5) * (z1 - z0) / 12) for i in range(12)], m, r, r=.020, h=.022, axis='Y', n=10)
        weld((-8, -.03, z1), (8, -.03, z1), r, .019, wb); bolts([(-7.5 + i * .165, -.035, z1 - .10) for i in range(92)], m, r, r=.020, h=.022, axis='Y', n=10)
    box((16, .16, .16), (0, -.07, 1.93), grit.paint('uh_belt', '#4A4034', fail=.5, rust=1, soot=.7, scale=.7), r, bevel=.03); [box((.05, .16, .30), (-7 + i * 1.35, -.06, 1.78), wb, r, bevel=.01) for i in range(11)]        # rubbing strake
    for i, x in enumerate((-6.1, -3.5, 3.7, 6.3)): old_tyre((x, -.26, 1.50 - .05 * (i % 2)), .40, r, axis='Y'); chain((x, -.22, 1.90), (x, -.20, 2.75), r, .0, .016, .10)
    for x in (-5.2, 1.9, 5.3): lathe([(.16, 0), (.13, .02), (.10, .05), (.085, .05), (.075, -.05), (.001, -.05)], wb, r, (x, -.03, -.35), axis='Y', rot=(0, 0, 180), n=24); stain('rust', (x, -.055, -1.15), .42, 1.6, r, rot=0, pitch=90) if False else None
    for i in range(7): stencil(str(2 + i), .17, (-6.42, -.06, -3.05 + i * .42), cr, r, rot=(90, 0, 0))
    settle(r); area((-5.5, -6.0, 4.6), (-1.5, 0, 0), 620, (1, .78, .54), 1.4); area((6.5, -5.0, 3.6), (2.5, 0, 0), 330, (.66, .80, 1), 2.6); area((0, -8, -1), (0, 0, 0), 70, (.9, .86, .8), 8)
    c = s.camera; c.data.type = 'ORTHO'; c.data.sensor_fit = 'HORIZONTAL'; c.data.ortho_scale = sx; c.location = (0, -12, 0); c.rotation_euler = (D(90), 0, 0); s.render.resolution_x, s.render.resolution_y = 2580, 1080; s.render.pixel_aspect_x = s.render.pixel_aspect_y = 1; s.render.resolution_percentage = 50 if DRAFT else 100; shoot(f'{OUT_}/hull.png', 1.0, 1.0)

# ---------------------------------------------------------------- the car deck
def emit(name, c, e):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o = t.nodes.new('ShaderNodeOutputMaterial'); q = t.nodes.new('ShaderNodeEmission'); q.inputs[0].default_value = (*c, 1); q.inputs[1].default_value = e; t.links.new(q.outputs[0], o.inputs[0]); return m
def point(loc, e, c, r=0.05): l = bpy.data.lights.new('pt', 'POINT'); l.energy = e; l.color = c; l.shadow_soft_size = r; o = bpy.data.objects.new('pt', l); bpy.context.scene.collection.objects.link(o); o.location = loc; return o
def caged(p, side, r, on=True):
    """Bulkhead lamp: cast base, glass, wire cage."""
    g = root('lampb'); g.parent = r; g.location = p; g.rotation_euler = (0, D(90 * side), 0); cyl(0.10, 0.05, (0, 0, 0.02), M.dark, g, n=20); lathe([(0.075, 0.04), (0.08, 0.10), (0.06, 0.17), (0.001, 0.19)], emit('bulb', (1, .70, .36), 26 if on else 0.2), g, n=20)
    for a in range(0, 180, 45): rod([(0.10 * math.cos(D(a)), 0.10 * math.sin(D(a)), 0.04), (0.10 * math.cos(D(a)), 0.10 * math.sin(D(a)), 0.15), (0, 0, 0.23), (-0.10 * math.cos(D(a)), -0.10 * math.sin(D(a)), 0.15), (-0.10 * math.cos(D(a)), -0.10 * math.sin(D(a)), 0.04)], 0.006, M.dark, g)
    if on: point((p[0] + 0.30 * side, p[1], p[2]), 26, (1, .66, .34), 0.07)
def wetdeck(name, hex_):
    """Deck plate: worn non-slip paint, tyre black, salt, and standing water that mirrors the bow door."""
    g = _Nodes(name); tc = g.new('TexCoord'); P = tc.outputs['Object']; a, b, c = g.noise(P, 0.55, 6, 0.6), g.noise(P, 3.0, 8, 0.72), g.noise(P, 26, 5, 0.7); base = srgb(hex_); col = g.mix(g.ramp(b, 0.34, 0.66), base, srgb('#2E2420')); col = g.mix(g.ramp(b, 0.56, 0.62), col, srgb('#5B4334')); col = g.mix(g.math('MULTIPLY', g.ramp(c, 0.5, 0.7), 0.5), col, srgb('#81705C'))
    run = g.noise(g.new('VectorMath', P, (1.7, 0.10, 1), operation='MULTIPLY').outputs[0], 1.0, 5, 0.6); col = g.mix(g.math('MULTIPLY', g.ramp(run, 0.52, 0.62), 0.72), col, srgb('#15110F')); wet = g.ramp(a, 0.53, 0.565); col = g.mix(g.math('MULTIPLY', wet, 0.75), col, srgb('#0B0B0B'))
    g.put(g.bsdf.inputs['Base Color'], col); g.put(g.bsdf.inputs['Roughness'], g.math('ADD', g.math('MULTIPLY', g.math('SUBTRACT', 1.0, wet), g.ramp(b, 0.3, 0.7, 0.34, 0.75)), 0.03)); bp = g.new('Bump'); bp.inputs['Strength'].default_value = 0.35; bp.inputs['Distance'].default_value = 0.02; g.put(bp.inputs['Height'], g.math('MULTIPLY', g.math('ADD', g.math('MULTIPLY', b, 0.8), g.math('MULTIPLY', c, 0.3)), g.math('SUBTRACT', 1.0, wet))); g.put(g.bsdf.inputs['Normal'], bp.outputs[0]); return g.m

def deck(samples=160):
    """The Constancy's car deck, bow door down, morning outside."""
    rigs.fresh(samples if not DRAFT else 32); RNG.seed(4); dark(0.02); s = bpy.context.scene; s.cycles.max_bounces = 8; s.render.film_transparent = False; r = root('deck'); X, Z, Y1 = 3.7, 2.75, 22.0
    wall = grit.paint('ud_wall', '#8C8470', fail=0.62, rust=0.9, soot=0.7, salt=0.2, scale=0.7, dent=0.8); low = grit.paint('ud_low', '#3D5048', fail=0.68, rust=0.9, soot=0.8, salt=0.6, scale=0.7, dent=0.8); head = grit.paint('ud_head', '#7A7463', fail=0.5, rust=0.8, soot=0.9, salt=0, scale=0.8, dent=0.5); fr = grit.paint('ud_frame', '#857C68', fail=0.6, rust=0.95, soot=0.7, salt=0.3, scale=1.1, dent=0.4); yel = grit.paint('ud_line', '#B79A4A', fail=0.75, rust=0.2, soot=0.8, salt=0.2, scale=1.6)
    box((2 * X, Y1 + 8, 0.1), (0, (Y1 - 8) / 2, -0.05), wetdeck('ud_deck', '#5A3A2C'), r, bevel=0); box((2 * X, Y1 + 8, 0.06), (0, (Y1 - 8) / 2, Z + 0.03), head, r, bevel=0)
    for sd in (-1, 1):
        for i in range(19): y = -5 + i * 1.5; a = box((0.03, 1.49, 1.0), (sd * X, y + 0.75, 0.5), low, r, bevel=0.004); b = box((0.03, 1.49, Z - 1.0), (sd * (X + 0.012), y + 0.75, 1.0 + (Z - 1) / 2), wall, r, bevel=0.004); dent(a, 0.030, 1.6, 6, i * 3 + sd); dent(b, 0.030, 1.6, 6, i * 5 + sd); weld((sd * (X - 0.02), y, 0), (sd * (X - 0.02), y, Z), r, 0.012)
        for z in (0.45, 0.9, 1.35, 1.8, 2.25): many([((0.09, Y1 + 8, 0.018), (sd * (X - 0.05), (Y1 - 8) / 2, z), (0, 0, 0)), ((0.016, Y1 + 8, 0.06), (sd * (X - 0.095), (Y1 - 8) / 2, z - 0.02), (0, 0, 0))], fr, r, bevel=0.002)
        for i in range(15): y = -4.4 + i * 1.8; many([((0.30, 0.022, Z), (sd * (X - 0.15), y, Z / 2), (0, 0, 0)), ((0.022, 0.14, Z), (sd * (X - 0.30), y, Z / 2), (0, 0, 0))], fr, r, bevel=0.003); prism([(0, 0), (-0.55, 0), (0, -0.55)] if sd > 0 else [(0, 0), (0.55, 0), (0, -0.55)], 0.022, (sd * (X - 0.30), y, Z - 0.16), fr, r, axis='Y', bevel=0.002)
        for x, z, q, m in ((0.22, 2.52, 0.045, M.oxide), (0.36, 2.58, 0.028, M.copper), (0.50, 2.50, 0.06, fr)): rod([(sd * (X - x), -5, z), (sd * (X - x), Y1, z)], q, m, r); many([((q * 2.6, 0.06, q * 2.6), (sd * (X - x), y, z), (0, 0, 0)) for y in [-4.4 + i * 1.8 for i in range(15)]], M.dark, r)
        rod(smooth([(sd * (X - 0.12), -2 + i * 0.6, 2.06 - 0.07 * abs(math.sin(i * 1.05))) for i in range(40)], 3), 0.014, M.rubber, r)
    for i in range(15): y = -4.4 + i * 1.8; many([((2 * X, 0.024, 0.26), (0, y, Z - 0.13), (0, 0, 0)), ((2 * X, 0.16, 0.022), (0, y, Z - 0.26), (0, 0, 0))], fr, r, bevel=0.003)
    for x in (-2.6, -1.7, -0.85, 0.85, 1.7, 2.6): many([((0.016, Y1 + 8, 0.12), (x, (Y1 - 8) / 2, Z - 0.06), (0, 0, 0))], fr, r)
    many([((0.05, Y1 + 8, 0.02), (0, (Y1 - 8) / 2, Z - 0.46), (0, 0, 0)), ((0.016, Y1 + 8, 0.16), (0, (Y1 - 8) / 2, Z - 0.37), (0, 0, 0)), ((0.12, Y1 + 8, 0.02), (0, (Y1 - 8) / 2, Z - 0.28), (0, 0, 0))], M.steel, r)      # the hoist rail down the middle
    for x in (-1.22, 1.22):
        for i in range(34): y = -5 + i * 0.8; o = box((0.07, 0.62, 0.004), (x + RNG.uniform(-.006, .006), y, 0.003), yel, r, bevel=0)
    for x in (-2.45, 0, 2.45):
        for i in range(16): y = -3 + i * 1.5; torus(0.075, 0.016, (x, y, 0.006), M.steel, r, n=20, seg=6); many([((0.15, 0.03, 0.02), (x, y, 0.008), (0, 0, a)) for a in (45, 135)], M.steel, r)
    for i, y in enumerate((0.1, 3.7, 7.3, 10.9, 14.5)):
        for sd in (-1, 1): caged((sd * (X - 0.32), y + (0.9 if sd > 0 else 0), 1.98), -sd, r, not (sd > 0 and i == 1))
    # what people who live here keep along the sides
    def drum(x, y, m, z=0, lie=False): g = root('drum'); g.parent = r; g.location = (x, y, z + (0.16 if lie else 0)); g.rotation_euler = (D(90) if lie else 0, 0, RNG.uniform(0, 6)); lathe([(0.001, 0), (0.15, 0), (0.155, 0.02), (0.150, 0.04), (0.150, 0.14), (0.157, 0.15), (0.150, 0.16), (0.150, 0.28), (0.157, 0.29), (0.150, 0.30), (0.150, 0.40), (0.155, 0.42), (0.145, 0.425), (0.140, 0.41), (0.001, 0.41)], m, g, n=32); cyl(0.022, 0.02, (0.09, 0, 0.42), M.steel, g, n=10)
    for x, y, m in ((2.9, 1.6, T.rust), (3.2, 1.9, T.teal), (2.95, 2.25, T.rust2), (3.2, 4.6, T.cream), (2.9, 4.8, T.rust), (-3.15, 6.6, T.teal), (-2.95, 7.0, T.rust2), (3.1, 8.2, T.rust2), (-3.1, 11.5, T.rust)): drum(x, y, m)
    drum(3.18, 1.75, T.rust2, 0.43); drum(2.95, 2.9, T.cream, 0, True)
    for x, y, z, w, m in ((-3.05, 1.35, 0, .50, T.wood), (-3.1, 1.35, .30, .42, T.tarp), (-2.85, 4.2, 0, .55, T.wood), (-3.1, 4.75, 0, .5, T.teal), (-3.05, 4.4, .30, .4, T.wood), (2.95, 6.4, 0, .6, T.wood), (3.1, 6.5, .30, .45, T.wood), (-3.0, 9.2, 0, .6, T.tarp), (2.9, 11, 0, .6, T.wood)): box_ammo((w, w * 0.62, 0.30), (x, y, z), r, m, RNG.uniform(-12, 12) + 90)
    for j, (x, y) in enumerate(((2.75, 3.4), (-2.8, 2.75), (-2.95, 8.0), (2.9, 9.5))):
        for i in range(4 - j % 2): old_tyre((x + RNG.uniform(-.03, .03), y + RNG.uniform(-.03, .03), 0.07 + i * 0.135), 0.30, r, axis='Z')
    # work bench to port with a vice, tins and a lamp over it
    box((0.56, 1.7, 0.05), (-3.10, 0.0, 0.50), T.wood, r, bevel=0.01); many([((0.05, 0.05, 0.48), (-3.10 + a, b, 0.24), (0, 0, 0)) for a in (-.24, .24) for b in (-.78, .78)], M.oxide, r); box((0.16, 0.24, 0.16), (-2.98, -0.45, 0.60), M.oxide, r, bevel=0.02); rod([(-2.86, -0.60, 0.62), (-2.86, -0.30, 0.62)], 0.012, M.steel, r)
    for i in range(7): cyl(RNG.uniform(.03, .05), RNG.uniform(.08, .14), (-3.22 + RNG.uniform(-.05, .05), -0.1 + i * 0.13, 0.58), RNG.choice([T.rust, T.teal, T.cream, M.brass]), r, n=16)
    for i in range(9): y = -0.75 + i * 0.18; rod([(-X + 0.06, y, 1.32), (-X + 0.07, y + RNG.uniform(-.02, .02), 1.32 - RNG.uniform(.16, .34))], RNG.uniform(.010, .018), RNG.choice([M.steel, M.oxide, M.dark]), r)
    for y, n in ((2.9, 5), (5.6, 4)): flaked_coil = [torus(0.16 + 0.004 * (i % 2), 0.018, (-X + 0.16, y, 1.55 - i * 0.012), M.rope, r, 'X', n=32, seg=8) for i in range(n)]
    for sd, x, y in ((1, 3.28, 0.45), (1, 3.28, 0.72)): cyl(0.10, 0.75, (x, y, 0.375), T.rust if y < .6 else T.teal, r, n=26, bevel=0.03); cyl(0.04, 0.12, (x, y, 0.80), M.brass, r, n=14)
    for x, y, L in ((-1.9, 2.2, 1.05), (2.05, 1.2, 0.8), (1.6, 5.5, 1.2), (-1.5, 7.5, 1.3)): links((x, y, Z - 0.26), (x, y, Z - L), r, 0.016, 0.095); tag(tube([(x, y + 0.0, Z - L), (x, y, Z - L - 0.08)] + [(x, y + 0.065 * math.cos(D(95 - i * 20)), Z - L - 0.16 + 0.065 * math.sin(D(95 - i * 20))) for i in range(13)], 0.018, M.steel, r), True)
    # bow door down, ramp out, flats beyond
    y = Y1; many([((X * 2, 0.2, 0.5), (0, y, Z - 0.25), (0, 0, 0)), ((0.7, 0.2, Z), (-X + 0.35, y, Z / 2), (0, 0, 0)), ((0.7, 0.2, Z), (X - 0.35, y, Z / 2), (0, 0, 0))], fr, r); g = _Nodes('ud_day'); t = g.t; pz = g.new('SeparateXYZ', g.new('TexCoord').outputs['Object']).outputs[2]; n = g.noise(g.new('VectorMath', g.new('TexCoord').outputs['Object'], (0.12, 1, 1.6), operation='MULTIPLY').outputs[0], 0.9, 6, 0.6)
    c = g.mix(g.ramp(pz, -0.2, 6.0), srgb('#F2DDB4'), srgb('#8FA6B4')); c = g.mix(g.math('MULTIPLY', g.ramp(n, 0.45, 0.62), 0.5), c, srgb('#FFF2D6')); g.bsdf.inputs['Base Color'].default_value = (0, 0, 0, 1); g.put(g.bsdf.inputs['Emission Color'], c); g.bsdf.inputs['Emission Strength'].default_value = 0.95
    o = box((40, 0.1, 16), (0, Y1 + 26, 6), g.m, r, bevel=0); box((40, 30, 0.1), (0, Y1 + 14, -0.35), grit.paint('ud_silt', '#8B7A60', fail=0, rust=0, soot=0.3, rough=1, scale=0.3), r, bevel=0)
    for x, h_, w in ((-7, .7, 3.0), (-2.6, .35, 1.6), (4.6, .9, 2.6), (9, .5, 4)): box((w, 1, h_), (x, Y1 + 24, h_ / 2 - .3), grit.paint('ud_far', '#6E6A60', fail=0, rust=0, soot=0.1), r, bevel=0.1)
    settle(r); area((0, Y1 + 1.5, 1.6), (0, 0, 0.4), 2600, (.86, .92, 1), 5, 2.4); l = bpy.data.lights.new('Sun', 'SUN'); l.energy = 5; l.angle = D(0.8); l.color = (1, .86, .66); so = bpy.data.objects.new('Sun', l); s.collection.objects.link(so); so.rotation_euler = V((0.10, -1, -0.115)).to_track_quat('-Z', 'Y').to_euler()
    area((0, -3.6, 2.5), (0, 3, 0.3), 150, (1, .80, .56), 2.6)
    c = s.camera; c.data.type = 'PERSP'; c.data.sensor_fit = 'HORIZONTAL'; c.data.sensor_width = 36; c.data.lens = 21; c.location = (0.0, -2.9, 1.18); c.rotation_euler = (D(90.5), 0, 0); c.data.clip_start = 0.05; s.render.resolution_x, s.render.resolution_y = 2580, 1080; s.render.pixel_aspect_x = s.render.pixel_aspect_y = 1; s.render.resolution_percentage = 50 if DRAFT else 100

def depth():
    """How far away everything is, 0..1 over 26 units, for the haze that is laid in afterwards."""
    m = bpy.data.materials.new('depth'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o = t.nodes.new('ShaderNodeOutputMaterial'); e = t.nodes.new('ShaderNodeEmission'); cd = t.nodes.new('ShaderNodeCameraData'); mr = t.nodes.new('ShaderNodeMapRange'); mr.inputs[2].default_value = 26; t.links.new(cd.outputs['View Distance'], mr.inputs[0]); t.links.new(mr.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], o.inputs[0]); s = bpy.context.scene; s.view_layers[0].material_override = m; s.cycles.samples = 4; s.cycles.use_denoising = False; a = k._render(); s.view_layers[0].material_override = None; return np.where(a[..., 0] <= 0.04045, a[..., 0] / 12.92, ((a[..., 0] + 0.055) / 1.055) ** 2.4)

def main():
    global OUT_; a = k.args(); out = OUT_ = os.path.abspath(a[0])
    for j in a[1:]:
        if j == 'draft': continue
        kind, _, uid = j.partition(':')
        if kind == 'rig': hung(uid); shoot(f'{out}/rig_{uid}.png')
        if kind == 'parts': fit(uid)
        if kind == 'chart': chart(os.path.abspath(uid))
        if kind == 'hull': hull()
        if kind == 'deck': deck(); shoot(f'{out}/deck.png', 0.95, 1.0); np.save(f'{out}/deck_z.npy', depth().astype(np.float16))
if __name__ == '__main__': main()
