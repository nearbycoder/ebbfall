"""Objects only the in-play interface uses: the tin arrow the gulls lead with, the signaller who shows squad orders, Old Marrow's bucket teeth, loose salvage.

blender -b --python-exit-code 1 --python art-src/blender/ui_hud.py -- <outdir> [names]      then art-src/ui-sea/hud.py paints the rest and packs the sheet
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ui_objects import *
import ui_objects as uo
import bmesh
from gritkit import *
from mathutils import Matrix

def prism(pts, z0, z1, m, parent, bevel=0.02, holes=()):
    """Flat plate cut to an outline."""
    me = bpy.data.meshes.new('prism'); bm = bmesh.new(); vs = [bm.verts.new((x, y, z0)) for x, y in pts]; f = bm.faces.new(vs); f.normal_update()
    if f.normal.z > 0: f.normal_flip()
    e = bmesh.ops.extrude_face_region(bm, geom=[f]); [setattr(v.co, 'z', z1) for v in e['geom'] if isinstance(v, bmesh.types.BMVert)]; bmesh.ops.triangulate(bm, faces=[q for q in bm.faces if len(q.verts) > 4]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('prism', me); bpy.context.scene.collection.objects.link(o); o.parent = parent; me.materials.append(m)
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 2; b.limit_method = 'ANGLE'
    return o

def arrow(r):
    """Cut from a drum lid, painted signal amber, bolted through twice. Points right."""
    m = grit.paint('hud_amber', '#E8A028', fail=0.55, rust=0.75, soot=0.30, salt=0.15, rough=0.7, metal=0.1, scale=1.5, dent=0.9, fade=0.05); edge = grit.paint('hud_rim', '#3A2B20', fail=0.8, rust=0.9, soot=0.7, metal=0.4, rough=0.6, scale=2.0)
    out = [(1.18, 0.0), (0.12, 0.86), (0.02, 0.80), (0.22, 0.34), (-1.00, 0.28), (-0.78, 0.0), (-1.00, -0.28), (0.22, -0.34), (0.02, -0.80), (0.12, -0.86)]
    prism([(x * 1.0, y * 1.0) for x, y in out], -0.03, 0.03, edge, r, 0.02); o = prism([(x * 0.90 + 0.015, y * 0.86) for x, y in out], 0.02, 0.055, m, r, 0.012)
    for x, y in ((-0.48, 0.0), (0.46, 0.0)): cyl(0.085, 0.02, (x, y, 0.065), M.steel, r, n=24, bevel=0.006); hexnut(x, y, 0.09, 0.058, M.oxide, r, 17 + 30 * (x > 0))

def signaller(r, pose):
    """Deckhand in hooded oilskins seen from the front, flagsticks in both fists, dressed and simulated like the cast of the story stills. The flags themselves are drawn live."""
    import story_people as sp; sp.L.write = lambda *a: None; sp.L.bake = lambda d: d; rk = sp.rk; rk.RNG.seed(5)
    oil = fabric('hud_oil', '#A87A24', .85, .16, rough=.5); f = sp.Figure('m', 1.0, 1.04); f.trousers(oil, loose=.026); f.boots(cloth('black'), .34); f.coat(oil, hood=True, hem=.56, flare=(.29, .25), hoodout=.040, loose=.034)
    up = dict(follow=((4, 138, 0), (2, 6, 0)), hold=((4, 64, 0), (4, 64, 0)), free=((4, 112, 0), (4, 112, 0)))[pose]; bend_ = dict(follow=((10, 0, 0), (12, 0, 0)), hold=((4, 0, 0), (4, 0, 0)), free=((6, 0, 0), (6, 0, 0)))[pose]
    f.pose(sp.stand(arm_R=up[0], arm_L=up[1], fore_R=bend_[0], fore_L=bend_[1], hand_R=(0, 0, 0), hand_L=(0, 0, 0), fing_R=(70, 0, 0), fing_L=(70, 0, 0), thigh_L=(2, 5, 0), thigh_R=(-2, 5, 0), shin_L=(-2, 0, 0), head=(4, 0, 8 if pose == 'follow' else 0), spine=(1, 0, 0))); f.run((2.2, -2.4, .3))
    wood = grit.paint('hud_stick', '#8A6B42', fail=0.2, rust=0, soot=0.5, rough=0.9, scale=9); spots = []
    def sticks(s, q):
        for sd in 'RL': h = (s.at('hand.' + sd) + s.at('fing.' + sd)) / 2; e = s.at('fore.' + sd, [c * d for c, d in zip(sp.J['fore'][0], (-1 if sd == 'R' else 1, 1, 1))]); d = (h - e).normalized(); d.x = 0; d.normalize(); a, b = h - d * 0.055, h + d * 0.335; gk_rod(a, b, wood, q); spots.append((a, b, h))
    def gk_rod(a, b, m, q): rod([tuple(a), tuple(b)], 0.0105, m, q)
    f.finish('signal', bare=('head', 'neck', 'hand', 'fing', 'thumb', 'fore'), skin=0, extra=sticks); fig = [o for o in bpy.context.scene.collection.objects if o.name.startswith('fig')][-1]
    for o in list(bpy.context.scene.objects):      # the bare body and its skeleton stay behind, unseen
        if o.type in ('MESH', 'ARMATURE') and o.parent != fig and not o.name.startswith('card'): o.hide_render = True
    fig.matrix_world = Matrix(((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1)))
    for (a, b, h), sd in zip(spots, 'RL'): print(f'STICK {pose} {sd} hand {h.y:.3f} {h.z:.3f} tip {b.y:.3f} {b.z:.3f}')

def steel_cast(name, hex_='#4A4640', **k_): return grit.paint(name, hex_, **{**dict(fail=0.9, rust=0.75, soot=0.5, metal=0.45, rough=0.5, scale=1.4, dent=1.0), **k_})
def jaw(r):
    """One length of the bucket's cutting lip: cast bar, bolted tooth seats. Repeats sideways, so nothing may cross its ends."""
    m = steel_cast('hud_lip'); o = box((2.40, 0.62, 0.34), (0, 0.18, 0), m, r, bevel=0.05); box((2.40, 0.16, 0.44), (0, 0.46, 0), m, r, bevel=0.035)
    box((0.86, 0.66, 0.52), (0, -0.06, 0.06), m, r, bevel=0.07, taper=(0.86, 0.9)); w = grit.paint('hud_weld', '#57504A', fail=0.6, rust=0.5, soot=0.6, metal=0.6, rough=0.5, scale=5)
    for x in (-0.47, 0.47): rod([(x, 0.26, 0.17), (x + 0.01, 0.0, 0.18), (x, -0.12, 0.17)], 0.035, w, r)
    for x in (-0.24, 0.24): cyl(0.10, 0.05, (x, 0.06, 0.33), M.steel, r, n=24, bevel=0.01); hexnut(x, 0.06, 0.38, 0.08, M.oxide, r, 20 + x * 50)
    for x in (-0.82, 0.82): cyl(0.055, 0.04, (x, 0.46, 0.23), M.oxide, r, n=18, bevel=0.015)
def tooth(r):
    """Forged digging tooth, ground bright at the tip. Root at the top."""
    m = steel_cast('hud_tooth', '#57534C', fail=0.95, rust=0.45, metal=0.6, rough=0.42); tip = grit.paint('hud_tip', '#A9A59B', fail=0.4, rust=0.12, soot=0.2, metal=0.8, rough=0.32, scale=2.0, dent=1.0); secs = [(0.62, 0.40, 0.26, 0.0), (0.30, 0.40, 0.28, 0.0), (0.0, 0.37, 0.28, 0.02), (-0.45, 0.29, 0.22, 0.05), (-0.85, 0.20, 0.14, 0.10), (-1.12, 0.12, 0.07, 0.15), (-1.20, 0.07, 0.04, 0.17)]
    def part(q, m_):
        v, f = [], []
        for y, w, d, z in q:
            for i in range(20): a = i / 20 * 2 * math.pi; c, s = math.cos(a), math.sin(a); v.append((math.copysign(abs(c) ** 0.45, c) * w, y, z + math.copysign(abs(s) ** 0.45, s) * d))
        for j in range(len(q) - 1):
            for i in range(20): a, b = j * 20 + i, j * 20 + (i + 1) % 20; f.append((a, b, b + 20, a + 20))
        f += [tuple(range(19, -1, -1)), tuple(range((len(q) - 1) * 20, len(q) * 20))]; o = mesh(v, f, m_, r); dent(o, 0.018, 2.2, 1, 3); return o
    part(secs[:5], m); part([(-0.80, 0.215, 0.155, 0.095)] + secs[4:], tip); box((0.12, 0.52, 0.05), (0, 0.02, 0.29), m, r, bevel=0.02); cyl(0.09, 0.06, (0, 0.34, 0.28), M.oxide, r, n=20, bevel=0.015)

def nut(r): m = steel_cast('hud_nut', '#6B5A45', fail=0.6, rust=0.6, scale=2.0); o = cyl(0.92, 0.55, (0, 0, 0), m, r, n=6, bevel=0.10, rot=(24, 14, 10)); g = root('n'); g.parent = r; g.rotation_euler = (D(24), D(14), D(10)); cyl(0.50, 0.58, (0, 0, 0.01), M.dark, g, n=32, bevel=0.0); torus(0.52, 0.045, (0, 0, 0.275), m, g, n=32, seg=8)
def gear(r):
    b = brass('hud_brass', 0.5, 0.4, 1.4); g = root('n'); g.parent = r; g.rotation_euler = (D(-22), D(18), D(0)); pts = []
    for i in range(12):
        for a, R in ((-11, 0.74), (-7, 0.98), (7, 0.98), (11, 0.74)): q = D(i * 30 + a); pts.append((math.cos(q) * R, math.sin(q) * R))
    prism(pts, -0.12, 0.12, b, g, 0.02); cyl(0.60, 0.02, (0, 0, 0.12), M.dark, g, n=40, bevel=0); cyl(0.34, 0.34, (0, 0, 0.03), b, g, n=32, bevel=0.03); cyl(0.17, 0.36, (0, 0, 0.035), M.dark, g, n=24, bevel=0)
    for i in range(4): q = D(i * 90 + 20); box((0.40, 0.14, 0.10), (math.cos(q) * 0.46, math.sin(q) * 0.46, 0.13), b, g, rot=(0, 0, i * 90 + 20), bevel=0.02)
def bolt(r):
    m = steel_cast('hud_bolt', '#5E5F5B', fail=0.7, rust=0.55, scale=2.0); g = root('n'); g.parent = r; g.rotation_euler = (0, 0, D(38)); cyl(0.42, 0.34, (-0.80, 0, 0), m, g, 'X', n=6, bevel=0.05); cyl(0.20, 1.45, (0.08, 0, 0), m, g, 'X', n=28, bevel=0.03)
    for i in range(9): torus(0.195, 0.032, (0.08 + i * 0.085, 0, 0), m, g, 'X', n=28, seg=6)

def main():
    a = k.args(); uo.OUT['dir'] = os.path.abspath(a[0]); want = a[1:]; jobs = dict(arrow=(arrow, 2.5, 2.0, 300, 0.09, 0), **{f'sem_{q}': (lambda r, q=q: signaller(r, q), 1.56, 1.46, 340, 0, 0.70) for q in ('follow', 'hold', 'free')}, jaw=(jaw, 2.40, 1.20, 216, 0, 0.11), tooth=(tooth, 1.0, 2.0, 108, 0, -0.29), bit1=(nut, 2.2, 2.2, 96, 0, 0), bit2=(gear, 2.2, 2.2, 96, 0, 0), bit3=(bolt, 2.2, 2.2, 96, 0, 0))
    for n, (fn, w, h, px, cx, cy) in jobs.items():
        if want and n not in want: continue
        r = studio(); RNG.seed(11); fn(r); shot(n, w, h, px, r, cx=cx, cy=cy)
if __name__ == '__main__': main()
