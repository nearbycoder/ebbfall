"""The two Cordon Authority bosses: Old Marrow, a bucket-wheel excavator decades past its retirement, and Foreclosure, Captain Stroud's landship.

  blender -b --python-exit-code 1 --python art-src/blender/authority_bosses.py -- look marrow|foreclosure [ok|broken|wreck|legs|wheel] [angles] [ppu]
  blender -b --python-exit-code 1 --python art-src/blender/authority_bosses.py -- export marrow|foreclosure [hull,wheel,legs,broken,wreck]

Parts live in bosses_kit.py. Old Marrow ships for headings 0 and 16 only, with a separate 12-frame wheel and one burnt sprite per crawler.
"""
import sys, os, json, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bosses_kit import *
import bosses_kit as bk

# ================================================================ old marrow
LEGS = [(2.55, -2.85), (2.55, 2.85), (-2.65, -2.85), (-2.65, 2.85)]
WHEEL = (5.42, 0.0, 2.50); CORE = (-0.55, 0.0, 3.75)

def marrow_leg(h, i, state='ok'):
    """A pair of crawlers under a walking beam, with the riveted knee that carries a quarter of the machine."""
    x, y = LEGS[i]; s = 1 if y > 0 else -1; e = 1 if x > 0 else -1; g = root('leg%d' % i); g.parent = h; g.location = (x, y, 0); r = random.Random(i * 31 + 5); RNG.seed(200 + i); dead = state == 'dead'
    for dy in (-0.41, 0.41): t = crawler(g, (0, dy, 0), 3.18, 0.94, 0.54, wheels=6, link=0.155); [o.__setitem__('group', 'out' if dy * s > 0 else 'in') for o in t.children_recursive]
    box_girder(g, (-1.12, 0, 1.00), (1.12, 0, 1.00), 0.20, 0.34, 'girder', ribs=8); st = Steel(g)
    for xx in (-0.98, -0.40, 0.40, 0.98): st.bar((xx, -0.70, 1.00), (xx, 0.70, 1.00), 0.10, 0.09, 'girder2')
    # sloped deck armour, lapped sheets in issue enamel, one per leg gone
    miss = {0: (1, 3), 1: (-1, 0), 2: (1, 0), 3: (-1, 2)}[i]; L = 0.74
    for d in (-1, 1):
        for j in range(4):
            cx = -1.11 + j * L
            if (d, j) == miss: st.bar((cx - 0.3, d * 0.2, 1.22), (cx - 0.3, d * 0.70, 1.02), 0.03, 0.03, 'steel'); st.bar((cx + 0.3, d * 0.2, 1.22), (cx + 0.3, d * 0.70, 1.02), 0.03, 0.03, 'steel'); continue
            m = 'bcobalt' if j in (1, 2) else ('enamel', 'old', 'enamel2', 'enamel')[(i + j + (d > 0)) % 4]
            plate((L + 0.03, 0.62, 0.024), (cx, d * 0.43, 1.145 + r.uniform(0, 0.014)), getattr(M, m), g, (-d * 20 + r.uniform(-1.2, 1.2), r.uniform(-0.8, 0.8), 0), 0.012, r.uniform(0.38, 0.6), rivets=0.12)
        for j in range(5):
            cx = -1.26 + j * 0.63
            if r.random() < 0.14: continue
            m = 'bcobalt' if j == (2 if d == s else 3) else r.choice(('enamel', 'enamel2', 'old', 'old2')); hh = r.uniform(0.36, 0.46); plate((0.60, hh, 0.022), (cx, d * 0.735, 1.02 - hh / 2), getattr(M, m), g, (d * -90 if d > 0 else 90, 0, 0) if d > 0 else (90 + r.uniform(-4, 5), 0, r.uniform(-1, 1)), 0.016, r.uniform(0.36, 0.6), rivets=0.13)
            st.bar((cx, d * 0.60, 0.98), (cx, d * 0.73, 0.98), 0.05, 0.03, 'steel')
    for d in (-1, 1):
        for dy in (-0.41, 0.41): plate((0.50, 0.58, 0.022), (d * 1.50, dy, 0.92), M.enamel2 if (d > 0) == (dy > 0) else M.old2, g, (0, d * 38, 0), 0.014, rivets=0.13)
        chevrons(0.40, 0.50, g, (d * 1.512, -0.41, 0.937), (0, d * 38, 0), 0.22, vee=False, seed=i + d, keep=0.02)
    stencil('%d' % (201 + i), 0.24, (-0.40, -s * 0.43, 1.172), M.mark if s > 0 else M.amark, g, rot=(s * 20, 0, 0), bold=0.004); tags(g, (0.15, s * 0.53, 1.150), (-s * 20, 0, 4), 2, i)
    # kingpin, yoke and the box-girder knee
    lathe([(0.50, 1.20), (0.50, 1.30), (0.44, 1.33), (0.44, 1.46), (0.36, 1.50), (0.34, 1.62)], M.girder2, g, n=30); bolts([(0.47 * math.cos(D(a)), 0.47 * math.sin(D(a)), 1.315) for a in range(0, 360, 24)], M.steel, g, r=0.018, h=0.03, n=6); stain((0.05, -0.05, 1.325), (1.3, 1.1), g, 'oil')
    before = set(g.children_recursive); foot, head = Vector((0, 0, 1.58)), Vector((x * 0.60 - x, y * 0.46 - y, 2.16)); box_girder(g, foot, head, 0.50, 0.46, 'old', ribs=5, w2=0.74, h2=0.40); R = basis(foot, head); c = (foot + head) / 2
    q = c + R @ Vector((-0.02, 0, 0.262)); o = plate((0.92, 0.46, 0.022), (0, 0, 0), M.enamel, g, amp=0.012, rivets=0.11, tint=0.5); o.location = q; o.rotation_euler = R.to_euler(); q = c + R @ Vector((0.28, 0, 0.277)); o = plate((0.26, 0.50, 0.016), (0, 0, 0), M.bcobalt, g, amp=0.008, rivets=0.12); o.location = q; o.rotation_euler = R.to_euler()
    for yy in (-0.33, 0.33): cyl(0.10, 0.10, tuple(foot + R @ Vector((0.05, yy, 0))), M.steel, g, n=16, rot=(90, 0, math.degrees(math.atan2(R.col[0].y, R.col[0].x))), bevel=0.008)
    # steering ram, hoses, conduit
    a = Vector((-e * 0.62, -s * 0.10, 1.28)); b = head + Vector((-e * 0.48, 0, -0.12)); m1 = a.lerp(b, 0.55); rod([tuple(a), tuple(m1)], 0.062, M.gunmetal, g); rod([tuple(m1), tuple(b)], 0.032, M.steel, g)
    for j in range(3): cable([(e * (0.30 + j * 0.07), s * 0.06, 1.24), (e * (0.42 + j * 0.06), -s * 0.18, 1.42 - j * 0.05), tuple(head + Vector((e * 0.30, s * 0.10, -0.12 - j * 0.04))), tuple(head + Vector((e * 0.10, 0, 0.02)))], 0.016, M.rubber, g)
    for o in set(g.children_recursive) - before: o['group'] = 'knee'
    conduit(g, [(-0.9, s * 0.02, 1.235), (-0.5, s * 0.02, 1.235)], n=3); meter(g, (-0.88, -0.10 * s, 1.20), 0 if s < 0 else 180, pipe=0); rungs(g, (0.62, s * 0.775, 0.30), (0.62, s * 0.775, 1.06), 0.20, (1, 0, 0)); caged_lamp(g, (1.24, s * 0.30, 1.28), (0, 22, 0), 0.06)
    if i % 2 == 0: box_ammo((0.36, 0.18, 0.13), (-1.10, s * 0.28, 1.17), g, M.gtarp, 5); rope_coil((1.02, -s * 0.22, 1.20), 0.11, g, M.gunmetal, r=0.014)
    else: tarp((0.46, 0.40, 0.13), (-1.12, 0.0, 1.20), g, M.gtarp, seed=i); old_tyre((0.98, s * 0.10, 1.24), 0.16, g, axis='Z')
    st.done(); heap(g, (-1.3, s * 0.62, 1.06), (0.3, s * 0.66, 1.06), 0.16, 0.06, i, clods=10); heap(g, (0.6, -s * 0.5, 1.10), (1.3, -s * 0.46, 1.10), 0.26, 0.07, i + 9, clods=9)
    for d in (-1, 1): skirt_mud(g, -1.5, 1.5, d * 0.745, d, 0.7, i * 3 + d, 16)
    for dx, dy in ((1.05, -s * 0.45), (-1.15, s * 0.42), (1.2, s * 0.4)): stain((dx, dy, 1.185), (0.8, 0.5), g, 'mud', (s * 20 * (1 if dy * s < 0 else -1), 0, 0))
    return g

def marrow_wheel(w):
    """Bucket wheel about Y through the origin. One 36 degree sector is modelled and copied ten times with identical paint, so twelve frames of 3 degrees loop without a flicker."""
    S = root('sector'); S.parent = w; RNG.seed(77); mud = earth('mud', '#6B5B45', '#4A3D2D'); st = Steel(S); R = 1.80; A = 18.0
    for y in (-0.47, 0.47): lathe([(R - 0.30, -0.018), (R, -0.018), (R, 0.018), (R - 0.30, 0.018)], M.ochre, S, (0, y, 0), 'Y', n=8, closed=True, a0=-A, a1=A); lathe([(R - 0.05, -0.05), (R + 0.02, -0.05), (R + 0.02, 0.05), (R - 0.05, 0.05)], M.girder, S, (0, y, 0), 'Y', n=8, closed=True, a0=-A, a1=A); lathe([(R - 0.33, -0.035), (R - 0.28, -0.035), (R - 0.28, 0.035), (R - 0.33, 0.035)], M.girder, S, (0, y, 0), 'Y', n=8, closed=True, a0=-A, a1=A)
    lathe([(R - 0.16, -0.46), (R - 0.14, 0.46), (R - 0.17, 0.46), (R - 0.19, -0.46)], M.oxide, S, (0, 0, 0), 'Y', n=8, closed=True, a0=-A, a1=A)
    for y in (-0.40, 0.40):
        lathe([(0.46, -0.016), (0.74, -0.016), (0.74, 0.016), (0.46, 0.016)], M.girder, S, (0, y, 0), 'Y', n=8, closed=True, a0=-A, a1=A); st.ibeam((0.60, y, 0), (R - 0.28, y, 0), 0.11, 0.15, 0.018, 'ochre', (0, 1, 0), ribs=3)
        for t in (-9, 9): P = lambda q, rr: (rr * math.cos(D(q)), y * 0.98, rr * math.sin(D(q))); st.bar(P(t * 0.6, 0.72), P(t * 1.9, R - 0.30), 0.035, 0.035, 'girder2', (0, 1, 0))
        bolts([(rr * math.cos(D(t)), y * 1.0 + (0.026 if y > 0 else -0.026), rr * math.sin(D(t))) for rr, t in [(0.66, -12), (0.66, 0), (0.66, 12), (0.52, -9), (0.52, 9)] + [(R - 0.15, q) for q in (-15, -9, -3, 3, 9, 15)]], M.steel, S, r=0.019, h=0.03, axis='Y', n=6)
    st.bar((0.95, -0.40, 0), (0.95, 0.40, 0), 0.06, 0.06, 'girder2'); st.bar((1.30, -0.40, 0.0), (1.30, 0.40, 0.0), 0.05, 0.05, 'girder2')
    lathe([(0.48, -0.50), (0.48, 0.50)], M.girder2, S, (0, 0, 0), 'Y', n=8, a0=-A, a1=A, cap=False); lathe([(0.001, 0.64), (0.22, 0.64), (0.24, 0.60), (0.24, 0.52), (0.44, 0.50), (0.48, 0.46)], M.gunmetal, S, (0, 0, 0), 'Y', n=8, a0=-A, a1=A); lathe([(0.48, -0.46), (0.44, -0.50), (0.24, -0.52), (0.24, -0.60), (0.22, -0.64), (0.001, -0.64)], M.gunmetal, S, (0, 0, 0), 'Y', n=8, a0=-A, a1=A)
    # bucket: rolled back plate, two cheeks, a thick cast lip with six picks, everything caked
    back = [(1.80, -0.30), (2.06, -0.34), (2.24, -0.24), (2.34, -0.06), (2.35, 0.14)]; W = 1.16; v, f = [], []
    for a, b in back: v += [(a, -W / 2, b), (a, W / 2, b)]
    for q in range(len(back) - 1): f.append((q * 2, q * 2 + 1, q * 2 + 3, q * 2 + 2))
    o = mesh(v, f, M.girder, S); sd = o.modifiers.new('s', 'SOLIDIFY'); sd.thickness = 0.035
    for y in (-W / 2, W / 2): dent(prism([(1.78, -0.30), (2.06, -0.35), (2.25, -0.25), (2.36, -0.06), (2.37, 0.15), (2.10, 0.20), (1.80, 0.10)], 0.03, (0, y, 0), M.girder, S, bevel=0.005, axis='Y'), 0.008, 3, 2); st.bar((1.82, y * 1.02, 0.06), (2.34, y * 1.02, 0.12), 0.05, 0.03, 'steel', (0, 1, 0)); st.bar((1.84, y * 0.80, -0.22), (1.84, y * 0.80, 0.05), 0.10, 0.08, 'girder2')
    box((0.07, W + 0.05, 0.10), (2.355, 0, 0.145), M.gunmetal, S, bevel=0.010)
    for j in range(6): y = (j - 2.5) * 0.215; prism([(2.30, 0.12), (2.40, 0.12), (2.415, 0.20), (2.375, 0.42), (2.345, 0.40), (2.32, 0.22)], 0.085, (0, y, 0), M.steel, S, bevel=0.006, axis='Y'); box((0.10, 0.12, 0.10), (2.36, y, 0.19), M.oxide, S, bevel=0.008)
    for q in range(3): st.bar((2.02 + q * 0.14, -W * 0.46, -0.355 + q * 0.075), (2.02 + q * 0.14, W * 0.46, -0.355 + q * 0.075), 0.03, 0.03, 'oxide')
    st.done()
    def lump(c, sz, sd):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1)
        for p in bm.verts: p.co *= 1 + 0.50 * mnoise.noise(p.co * 1.5 + Vector((sd, 0, 0))) + 0.34 * mnoise.noise(p.co * 4 + Vector((0, sd, 0))) + 0.16 * mnoise.noise(p.co * 9 + Vector((0, sd, 0)))
        for p in bm.verts: p.co = Vector((p.co.x * sz[0], p.co.y * sz[1], p.co.z * sz[2]))
        me = bpy.data.meshes.new('l'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('l', me); bpy.context.scene.collection.objects.link(o); me.materials.append(mud); o.location = c; o.parent = S
    lump((2.08, 0.06, -0.10), (0.24, 0.50, 0.17), 1); lump((2.00, -0.22, -0.02), (0.17, 0.26, 0.14), 2); lump((1.76, 0.16, 0.30), (0.09, 0.36, 0.22), 4); lump((1.72, -0.22, 0.42), (0.05, 0.24, 0.12), 6); lump((1.66, 0.49, 0.10), (0.13, 0.025, 0.26), 5); lump((1.62, -0.49, -0.16), (0.15, 0.025, 0.30), 7); lump((2.10, 0.22, -0.335), (0.20, 0.30, 0.035), 8); lump((2.25, -0.30, -0.22), (0.10, 0.22, 0.05), 9)
    for j in range(12): clod(S, (1.72 + 0.12 * (j % 4), (-1) ** j * 0.50 + 0.01 * j, -0.3 + 0.05 * j), 0.03 + 0.004 * (j % 5), j, mud)
    settle(S); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); kids = []
    for o in cube_parts(S): me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); me.transform(o.matrix_world if S.parent is None else S.matrix_world.inverted() @ o.matrix_world); kids.append((me, o.color[0], o.color[1])); bpy.data.objects.remove(o)
    for o in list(S.children_recursive): bpy.data.objects.remove(o)
    bpy.data.objects.remove(S)
    for i in range(10):
        for me, t, q in kids: o = bpy.data.objects.new('w', me); bpy.context.scene.collection.objects.link(o); o.parent = w; o.rotation_euler = (0, D(i * 36), 0); o['tint'], o['seed'] = t, q

def cab(p, loc, size, yaw, roof='enamel', lamps=2, name='', seed=0):
    """Operator's hut the size of a garden shed: welded box, raked windscreen under a visor, door, stove pipe. Front is local +X."""
    g = root('cab'); g.parent = p; g.location = loc; g.rotation_euler = (0, 0, D(yaw)); L, W, H = size; x0, x1 = -L / 2, L / 2; s = Steel(g); mm = M.enamel
    prism([(x0, 0), (x1 - 0.06, 0), (x1 + 0.10, H * 0.42), (x1 - 0.10, H), (x0, H)], W, (0, 0, 0), M.old, g, axis='Y', bevel=0.010)
    for y in (-1, 1):
        plate((L * 0.46, H * 0.44, 0.018), (x0 + L * 0.28, y * (W / 2 + 0.012), H * 0.26), M.enamel2, g, (90, 0, 0 if y < 0 else 180), 0.010, rivets=0.11); slit(g, (0.02 + L * 0.16, y * (W / 2 + 0.01), H * 0.70), 0 if y < 0 else 180, L * 0.30, H * 0.24); slit(g, (x0 + L * 0.22, y * (W / 2 + 0.01), H * 0.72), 0 if y < 0 else 180, L * 0.16, H * 0.18)
    tilt = math.degrees(math.atan2(0.20, H * 0.58)); box((0.014, W * 0.82, H * 0.40), (x1 + 0.005, 0, H * 0.71), M.glass, g, (0, -tilt, 0), bevel=0.003)
    for y in (-0.42, -0.14, 0.14, 0.42): s.bar((x1 + 0.085, y * W, H * 0.46), (x1 - 0.075, y * W, H * 0.95), 0.03, 0.03, 'gunmetal')
    s.bar((x1 + 0.09, -W * 0.46, H * 0.49), (x1 + 0.09, W * 0.46, H * 0.49), 0.04, 0.03, 'gunmetal'); plate((0.26, W * 1.04, 0.016), (x1 + 0.02, 0, H + 0.005), M.gunmetal, g, (0, 16, 0), 0.008)
    chevrons(W * 0.9, H * 0.30, g, (x1 + 0.055, 0, H * 0.20), (90 - 10, 0, 90), 0.22, vee=False, seed=seed, keep=0.10)
    plate((L * 0.98, W * 1.08, 0.028), (-0.03, 0, H + 0.03), getattr(M, roof), g, (0, 0, 0), 0.014, 0.5, rivets=0.12); door(g, (x0 - 0.01, 0.10, 0.02), -90, 'navy', H * 0.84, 0.34); box((0.26, 0.22, 0.10), (-L * 0.18, W * 0.18, H + 0.09), M.old2, g, bevel=0.01); grille(-L * 0.18, W * 0.18, 0.18, 0.15, H + 0.145, g, n=5)
    lathe([(0.045, 0), (0.045, 0.34), (0.075, 0.36), (0.02, 0.42)], M.oxide, g, (-L * 0.34, -W * 0.28, H + 0.04), n=14); stain((-L * 0.34, -W * 0.28, H + 0.05), (0.5, 0.45), g, 'soot'); whip((-L * 0.38, W * 0.36, H + 0.04), 0.8, g)
    for i in range(lamps): caged_lamp(g, (x1 - 0.08, (i - (lamps - 1) / 2) * W * 0.55, H + 0.14), (0, 14, (i * 2 - 1) * 8), 0.055)
    conduit(g, [(x0 + 0.05, -W * 0.40, H + 0.055), (L * 0.2, -W * 0.40, H + 0.055)], n=2); s.done()
    if name: stencil(name, 0.15, (0.12, 0, H + 0.052), M.amark, g, rot=(0, 0, -90), bold=0.003)
    return g

def marrow_core(p, state='ok'):
    """The heart: the hoist generator that feeds everything, under eight armoured petals and a shutter."""
    x, y, z = CORE; g = root('core'); g.parent = p; g.location = (x, y, 0); op = state != 'ok'; n = 8; st = Steel(g); r0, r1, z0, z1 = 1.04, 0.70, 3.44, 4.00
    cyl(1.10, 0.10, (0, 0, 3.46), M.girder2, g, n=8, bevel=0.01, rot=(0, 0, 22.5)); cyl(0.74, 0.5, (0, 0, 3.62), M.ink, g, n=24, bevel=0)
    if op:
        # shutter blown: wound rotor and burnt-out windings glowing in the pit
        for q in range(16): a = q * math.pi / 8; box((0.12, 0.09, 0.40), (0.60 * math.cos(a), 0.60 * math.sin(a), 3.80), M.copper if q % 3 else M.ink, g, rot=(0, 0, math.degrees(a)), bevel=0.008)
        cyl(0.34, 0.42, (0, 0, 3.86), M.girder2, g, n=20, bevel=0.02); lathe([(0.36, 0), (0.50, 0), (0.50, 0.05), (0.36, 0.05)], ember(1.7), g, (0, 0, 3.84), n=24, closed=True); cyl(0.12, 0.3, (0, 0, 4.06), M.steel, g, n=14, bevel=0.01)
        for a in range(0, 360, 45): many([((0.26, 0.03, 0.05), (0.24 * math.cos(D(a)), 0.24 * math.sin(D(a)), 4.07), (0, 0, a))], M.oxide, g)
    for i in range(n):
        a = i * 45; c, sn = math.cos(D(a)), math.sin(D(a)); w0, w1 = 2 * r0 * math.tan(D(22.5)), 2 * r1 * math.tan(D(22.5)); R = Vector((c, sn, 0)); T_ = Vector((-sn, c, 0)); Z = Vector((0, 0, 1)); P = lambda rr, t, zz: R * rr + T_ * t + Z * zz
        if op and i in (0, 5, 6): continue
        m = M.bcobalt if i % 2 == 0 else M.enamel; o = mesh([P(r0, -w0 / 2 + 0.012, z0), P(r0, w0 / 2 - 0.012, z0), P(r1, w1 / 2 - 0.012, z1), P(r1, -w1 / 2 + 0.012, z1)], [(0, 1, 2, 3)], m, g); dent(o, 0.010, 2.2, 4, i); sd = o.modifiers.new('s', 'SOLIDIFY'); sd.thickness = 0.04; tag(o, tint=0.42 + 0.02 * (i * 3 % 7))
        if op: o.location = (0.06 * c, 0.06 * sn, 0.02 * (i % 3)); o.rotation_euler = (D(-9 * sn * (1 + i % 2)), D(12 * c * (1 + i % 2)), D(5 * (i % 3 - 1)))
        bolts([tuple(P(r0 - 0.04 + 0.02, t * w0, z0 + 0.06)) for t in (-0.36, -0.12, 0.12, 0.36)] + [tuple(P(r1 + 0.05, t * w1, z1 - 0.05)) for t in (-0.3, 0.3)], M.steel, g, r=0.017, h=0.04, n=6); weld(tuple(P(r0, w0 / 2, z0 + 0.01)), tuple(P(r1, w1 / 2, z1)), g, 0.012)
    if op: return g
    # closed shutter: two cobalt leaves with a dog-toothed joint, ribs, lugs and four clamps; a ring of cold slits under the lip says there is power inside
    oct_ = [(0.69 * math.cos(D(q)) / math.cos(D(22.5)), 0.69 * math.sin(D(q)) / math.cos(D(22.5))) for q in (22.5, 67.5, 112.5, 157.5)]; teeth = [(x_, 0.045 if j % 2 else -0.045) for j, x_ in enumerate(np.linspace(-0.62, 0.62, 12))]
    for sd in (-1, 1):
        out = [(a_, b_ * sd) for a_, b_ in oct_]; jn = [(a_, b_ + sd * 0.012) for a_, b_ in teeth]; pts = out + jn if sd > 0 else out + jn; v = [(a_, b_, 0.10 * max(0, 1 - abs(b_) / 0.66)) for a_, b_ in pts]
        o = mesh(v, [tuple(range(len(v)))], M.bcobalt, g, (0, 0, z1 + 0.05)); rk.bm_fix(o); sd_m = o.modifiers.new('s', 'SOLIDIFY'); sd_m.thickness = 0.05; tag(o, tint=0.50 if sd > 0 else 0.44)
        for xx in (-0.30, 0.30): st.bar((xx, sd * 0.09, z1 + 0.155), (xx, sd * 0.60, z1 + 0.085), 0.04, 0.035, 'bcobalt')
        bolts([(xx, sd * 0.10, z1 + 0.135) for xx in np.linspace(-0.56, 0.56, 8)], M.steel, g, r=0.018, h=0.03, n=6); st.bar((-0.64, sd * 0.055, z1 + 0.150), (0.64, sd * 0.055, z1 + 0.150), 0.05, 0.02, 'enamel2')
        for xx in (-0.5, 0.5): box((0.16, 0.24, 0.09), (xx, sd * 0.62, z1 + 0.06), M.gunmetal, g, rot=(0, 0, -sd * 45 * (1 if xx > 0 else -1)), bevel=0.008); cyl(0.035, 0.30, (xx * 1.18, sd * 0.74, z1 - 0.02), M.steel, g, rot=(0, 50 * (1 if xx > 0 else -1), sd * 45 * (1 if xx > 0 else -1)), n=12, bevel=0.004)
    for i in range(8): a_ = i * 45; box((0.035, 0.30, 0.055), (0.742 * math.cos(D(a_)), 0.742 * math.sin(D(a_)), z1 - 0.005), alamp(), g, rot=(0, 25, a_), bevel=0.003); box((0.10, 0.40, 0.022), (0.725 * math.cos(D(a_)), 0.725 * math.sin(D(a_)), z1 + 0.045), M.gunmetal, g, rot=(0, 18, a_), bevel=0.004)
    st.done()
    return g

def marrow_body(h, state='ok', mast=True):
    """Everything above the crawlers. state broken: shutter gone, stays snapped, walkways hanging. The boom never moves: the wheel sprite is cut to fit it."""
    op = state != 'ok'; RNG.seed(11); rr = random.Random(4); top = h; h = root('deck'); h.parent = top; st = Steel(h); WX, WY, WZ = WHEEL
    # ---- portal frame and slewing ring
    for (x, y) in LEGS: box_girder(h, (x * 0.60, y * 0.46, 2.14), (x * 0.12, y * 0.10, 2.10), 0.66, 0.34, 'girder', ribs=4)
    lathe([(1.15, 1.92), (1.78, 1.92), (1.82, 2.00), (1.82, 2.20), (1.70, 2.24), (1.15, 2.24)], M.girder2, h, n=48, closed=True); many([((0.07, 0.07, 0.12), (1.80 * math.cos(D(a)), 1.80 * math.sin(D(a)), 2.29), (0, 0, a)) for a in np.arange(0, 360, 4.5)], M.gunmetal, h); lathe([(1.60, 2.24), (1.74, 2.24), (1.74, 2.40), (1.60, 2.40)], M.steel, h, n=48, closed=True)
    # ---- main deck: plate girder rim, patched decking
    plan = [(-3.15, -1.15), (-2.75, -1.95), (2.05, -1.95), (2.70, -1.25), (2.70, 1.25), (2.05, 1.95), (-2.75, 1.95), (-3.15, 1.15)]; prism(plan, 0.10, (0, 0, 2.42), M.girder2, h, bevel=0.008)
    for a, b in zip(plan, plan[1:] + plan[:1]): st.ibeam((*a, 2.38), (*b, 2.38), 0.09, 0.24, 0.018, 'girder', ribs=max(2, int(math.dist(a, b) / 0.4)))
    for i in range(9):
        for j in range(6):
            cx, cy = -2.84 + i * 0.66, -1.64 + j * 0.655
            if abs(cy) < 1.0 and -2.2 < cx < 1.0: continue
            if cx > 2.2 and abs(cy) > 1.3 or cx < -2.7 and abs(cy) > 1.3: continue
            plate((0.67, 0.665, 0.018), (cx, cy, 2.478 + rr.uniform(0, 0.012)), getattr(M, rr.choice(('steel', 'steel', 'old2', 'girder2', 'oxide', 'old'))), h, (rr.uniform(-0.6, 0.6), rr.uniform(-0.6, 0.6), 0), 0.008, rr.uniform(0.32, 0.6), rivets=0.16)
    ring = [(2.66, -1.22, 2.49), (2.03, -1.91, 2.49), (-0.10, -1.91, 2.49)]; handrail(h, ring, 0.5, seed=1); handrail(h, [(-0.95, -1.91, 2.49), (-2.72, -1.91, 2.49), (-3.11, -1.12, 2.49), (-3.11, -0.72, 2.49)], 0.5, seed=2, lost=0.3 if op else 0.06); handrail(h, [(2.66, 1.22, 2.49), (2.03, 1.91, 2.49), (0.3, 1.91, 2.49), (-1.0, 1.91, 2.49), (-2.72, 1.91, 2.49), (-3.11, 1.12, 2.49), (-3.11, 0.72, 2.49)], 0.5, seed=3, lost=0.25 if op else 0.04)
    # stairs down to the crawlers, one each side, with a landing
    stairs(h, (-1.70, -2.14, 1.36), (-0.55, -2.14, 2.46), 0.34, (0, 1, 0)); walk(h, (-2.10, -2.14, 1.36), (-1.70, -2.14, 1.36), 0.36, sides=(-1,), seed=2); st.bar((-2.05, -2.0, 1.36), (-2.05, -1.9, 2.4), 0.03, 0.03, 'girder2'); st.bar((-1.72, -2.28, 1.36), (-1.72, -1.95, 2.4), 0.03, 0.03, 'girder2'); walk(h, (-0.90, -2.12, 2.47), (-0.15, -2.12, 2.47), 0.36, sides=(-1,), seed=4)
    stairs(h, (1.45, 2.14, 1.36), (0.30, 2.14, 2.46), 0.34, (0, 1, 0)); walk(h, (1.85, 2.14, 1.36), (1.45, 2.14, 1.36), 0.36, sides=(1,), seed=5)
    # ---- machine house: corrugated mining shed with Authority slabs bolted over it
    x0, x1, yb, zb, ze = -2.30, 1.05, 1.12, 2.49, 3.36; gap = 0.18 if op else 0
    wall(h, (x0, -yb), (x1, -yb), zb, ze, ['old', 'oxide', 'old2', 'old', 'enamel2', 'old'], 1, gap=gap); wall(h, (x1, yb), (x0, yb), zb, ze, ['old2', 'old', 'enamel2', 'oxide', 'old', 'old2'], 2, gap=gap); wall(h, (x1, -yb), (x1, yb), zb, ze, ['enamel2', 'old', 'old'], 3); wall(h, (x0, yb), (x0, -yb), zb, ze, ['old', 'oxide', 'old2'], 4); box((x1 - x0 - 0.10, 2 * yb - 0.10, ze - zb), ((x0 + x1) / 2, 0, (zb + ze) / 2), M.ink, h, bevel=0)
    for s in (-1, 1):
        yaw = 0 if s < 0 else 180
        for xx, m, w in ((-1.98, 'bcobalt', 0.52), (-1.20, 'enamel', 0.70), (0.66, 'bcobalt', 0.50)):
            if op and (s, m) == (-1, 'enamel'): plate((w, 0.66, 0.03), (xx + 0.1, s * (yb + 0.16), 2.86), getattr(M, m), h, (74, 12, yaw), 0.03, rivets=0.12); continue
            plate((w, 0.70, 0.030), (xx, s * (yb + 0.075), 2.93), getattr(M, m), h, (90 + rr.uniform(-2, 2), 0, yaw + rr.uniform(-1, 1)), 0.012, rivets=0.12); many([((0.03, 0.09, 0.03), (xx + dx * w * 0.4, s * (yb + 0.03), zz), (0, 0, 0)) for dx in (-1, 1) for zz in (2.66, 3.2)], M.steel, h)
        door(h, (-0.46 if s < 0 else 0.05, s * (yb + 0.02), 2.50), yaw, 'navy', 0.80, 0.36)
        for xx in (-0.05, 0.24) if s < 0 else (-0.42, -0.75): slit(h, (xx, s * (yb + 0.02), 3.02), yaw, 0.20, 0.16, lit=(xx == 0.24))
        for q in range(3): meter(h, (-1.44 + q * 0.21, s * (yb + 0.16), 2.50), yaw, (0.15, 0.10, 0.22 + 0.04 * (q % 2)), ('enamel2', 'ochre', 'navy')[q], 0.5)
    # roof sheets over a low ridge, laps crooked, the Authority's cobalt band painted straight across them
    for s in (-1, 1):
        for i in range(6):
            xx = x0 + 0.02 + (i + 0.5) * (x1 - x0 + 0.06) / 6
            if op and (s, i) in ((-1, 1), (1, 4)): continue
            m = {0: 'bcobalt', 5: 'bcobalt'}.get(i, ('enamel', 'old', 'enamel2', 'old')[(i + (s > 0)) % 4]); plate((0.60, 1.26, 0.020), (xx, s * 0.60, 3.465 + rr.uniform(0, 0.014)), getattr(M, m), h, (-s * 9, rr.uniform(-1, 1), rr.uniform(-0.8, 0.8)), 0.014, rr.uniform(0.4, 0.58), rivets=0.14)
    st.bar((x0, 0, 3.575), (x1, 0, 3.575), 0.16, 0.03, 'girder2')
    for s in (-1, 1): st.bar((x0 - 0.04, s * 1.20, 3.355), (x1 + 0.04, s * 1.20, 3.355), 0.05, 0.06, 'oxide')
    marrow_core(h, state)
    # roof clutter: stacks, ventilators, duct, water tank, tarpaulin
    for yy, hh in ((-0.62, 1.00), (-0.34, 0.84)):
        lathe([(0.125, 0), (0.125, 0.10), (0.092, 0.13), (0.088, hh), (0.105, hh + 0.01), (0.105, hh + 0.05), (0.080, hh + 0.05), (0.080, hh - 0.2)], M.oxide, h, (-1.98, yy, 3.50), rot=(0, rr.uniform(-5, -2), 0), n=20); cyl(0.080, 0.01, (-1.98 - 0.05 * hh, yy, 3.50 + hh - 0.04), M.gap, h, bevel=0); lathe([(0.0945, hh * 0.55), (0.0945, hh * 0.70)], M.enamel2, h, (-1.98, yy, 3.50), n=20, cap=False)
    stain((-2.02, -0.48, 3.545), (1.0, 1.1), h, 'soot', (9, 0, 0)); stain((-2.1, -0.10, 3.585), (0.8, 0.9), h, 'soot')
    for xx, yy in ((0.82, 0.62), (0.82, -0.60)): lathe([(0.13, 0), (0.13, 0.12), (0.20, 0.14), (0.20, 0.22), (0.10, 0.28), (0.001, 0.29)], M.enamel2, h, (xx, yy, 3.46), n=20); stain((xx, yy, 3.475 + 0.02), (0.6, 0.6), h, 'bloom', (-9 if yy > 0 else 9, 0, 0))
    box((0.50, 0.34, 0.24), (-1.94, 0.66, 3.58), M.old2, h, (-9, 0, 0), bevel=0.01); grille(-1.94, 0.66, 0.36, 0.22, 3.71, h, n=7); hose([(-1.70, 0.66, 3.60), (-1.50, 0.78, 3.60), (-1.40, 0.98, 3.52), (-1.38, 1.14, 3.30)], 0.055, M.old, h); conduit(h, [(-1.64, -1.02, 3.44), (0.98, -1.02, 3.44)], n=3); conduit(h, [(0.98, 1.04, 3.44), (-1.30, 1.04, 3.44)], n=2); rungs(h, (0.40, -yb - 0.08, 2.5), (0.40, -yb - 0.08, 3.5), 0.22, (1, 0, 0), cage=None)
    if not op: tarp((0.46, 0.40, 0.14), (0.30, 0.86, 3.43), h, M.gtarp, rot=8, seed=6); box_ammo((0.26, 0.15, 0.12), (-1.40, -0.98, 3.46), h, M.gtarp, 12)
    # ---- deck clutter
    drumx, drumy = -2.62, 1.36; rk_ = root('reel'); rk_.parent = h; rk_.location = (drumx, drumy, 3.02)          # trailing-cable reel
    for yy in (-0.16, 0.16): lathe([(0.40, -0.012), (0.48, -0.012), (0.48, 0.012), (0.40, 0.012)], M.ochre, rk_, (0, yy, 0), 'Y', n=32, closed=True); many([((0.86, 0.02, 0.035), (0, yy, 0), (0, a, 0)) for a in (0, 45, 90, 135)], M.girder2, rk_); lathe([(0.10, -0.02), (0.16, -0.02), (0.16, 0.02), (0.10, 0.02)], M.steel, rk_, (0, yy, 0), 'Y', n=16, closed=True)
    prof = []; [prof.extend([(0.30, -0.14 + i * 0.047), (0.345, -0.117 + i * 0.047)]) for i in range(6)]; lathe(prof + [(0.30, 0.142)], M.rubber, rk_, (0, 0, 0), 'Y', n=28); many([((0.06, 0.04, 0.56), (d * 0.16, yy, -0.27), (0, d * 17, 0)) for d in (-1, 1) for yy in (-0.22, 0.22)], M.girder2, rk_); cable([(drumx + 0.30, drumy, 3.15), (drumx + 0.2, drumy + 0.3, 2.62), (drumx - 0.1, drumy + 0.62, 2.40), (drumx - 0.2, drumy + 0.68, 1.4), (drumx - 0.7, drumy + 0.9, 0.35), (drumx - 1.3, drumy + 1.1, 0.04)], 0.030, M.rubber, h)
    motor(h, (1.62, 1.36, 2.72), 0.17, 0.46, 'X', 'old2'); drum(h, (1.62, 0.62, 2.86), 0.20, 0.62, 'Y'); box((0.34, 0.26, 0.34), (1.62, 1.06, 2.66), M.girder, h, bevel=0.01); stain((1.60, 1.10, 2.50), (1.2, 1.2), h, 'oil')
    for i, (xx, yy, m) in enumerate(((-2.55, -1.58, 'navy'), (-2.36, -1.64, 'oxide'), (-2.46, -1.42, 'old2'))): lathe([(0.085, 0), (0.092, 0.01), (0.085, 0.02), (0.085, 0.13), (0.092, 0.14), (0.085, 0.15), (0.085, 0.27), (0.092, 0.28), (0.080, 0.285), (0.001, 0.280)], getattr(M, m), h, (xx, yy, 2.50), n=18)
    box_ammo((0.50, 0.24, 0.20), (0.95, -1.55, 2.50), h, M.gtarp, 3); box_ammo((0.34, 0.22, 0.16), (1.42, -1.60, 2.50), h, M.wood, -8); rope_coil((1.10, 1.62, 2.50), 0.17, h, M.gunmetal, 4, 0.018); tarp((0.80, 0.42, 0.28), (-0.35, 1.58, 2.50), h, M.gtarp, rot=-3, seed=2); box((0.52, 0.36, 0.42), (-1.55, 1.56, 2.70), M.enamel2, h, bevel=0.012); chevrons(0.46, 0.30, h, (-1.55, 1.56, 2.916), (0, 0, 0), 0.16, seed=3); conduit(h, [(-1.28, 1.56, 2.62), (-0.9, 1.40, 2.55), (-0.4, 1.28, 2.55)], n=3)
    main_pipe(h, [(-3.0, 1.0, 2.60), (-2.2, 1.30, 2.60), (1.2, 1.30, 2.60), (2.0, 1.16, 2.74), (2.6, 1.16, 2.90)], 0.045)
    heap(h, (1.85, -0.9, 2.49), (2.5, -0.75, 2.49), 0.55, 0.13, 3, clods=26); heap(h, (-3.0, -0.5, 2.49), (-2.5, -1.2, 2.49), 0.6, 0.16, 5, clods=30); heap(h, (2.1, 0.9, 2.49), (2.5, 1.2, 2.49), 0.4, 0.09, 6, clods=14)
    # ---- receiving hopper under the boom belt
    for dx, dy, yaw in ((0, -0.46, 0), (0, 0.46, 180)): plate((0.86, 0.50, 0.028), (1.62 + dx, dy, 2.92), M.girder, h, (90 - 14, 0, yaw), 0.014, rivets=0.12)
    plate((0.92, 0.50, 0.028), (1.17, 0, 2.95), M.enamel2, h, (90, 0, 90), 0.014, rivets=0.12); box((0.8, 0.80, 0.1), (1.62, 0, 2.62), M.ink, h, bevel=0); heap(h, (1.30, 0, 2.70), (2.05, 0, 2.70), 0.84, 0.20, 12, clods=30)
    st.done(); deck = h; h = root('boom'); h.parent = top; st = Steel(h)
    # ---- bucket-wheel boom: two lattice girders fork round the wheel, belt between them, walkway outside
    zr = 3.02; tip = WX + 0.42
    for s in (-1, 1):
        girder(h, (1.95, s * 0.95, zr), (tip, s * 0.95, WZ + 0.06), 0.26, 0.64, 9, 0.060, 0.026, 'girder', 'girder2', seed=s + 5, odd={3: 'ochre', 6: 'old2'} if s < 0 else {1: 'ochre', 5: 'oxide'}); box((0.34, 0.34, 0.60), (2.02, s * 0.95, 2.80), M.girder, h, bevel=0.01); cyl(0.13, 0.46, (2.02, s * 0.95, 3.02), M.gunmetal, h, 'Y', n=20, bevel=0.01)
        sl = math.degrees(math.atan2(zr - WZ - 0.06, tip - 1.95)); P = lambda xx, dz=0: zr - (xx - 1.95) * math.tan(D(sl)) + dz
        for xx, L, m in (((2.66, 0.78, 'enamel'), (3.50, 0.80, 'bcobalt'), (4.36, 0.60, 'enamel2')) if s < 0 else ((2.55, 0.66, 'enamel2'), (3.28, 0.72, 'bcobalt'), (4.10, 0.84, 'enamel'))):         # armour sheets hung on the flank
            plate((L, 0.46, 0.026), (xx, s * 1.125, P(xx, 0.04)), getattr(M, m), h, ((90 + rr.uniform(-3, 4)), 0, 0 if s < 0 else 180), 0.016, rr.uniform(0.4, 0.56), rivets=0.11); many([((0.03, 0.06, 0.03), (xx + dx * L * 0.4, s * 1.10, P(xx, dz)), (0, 0, 0)) for dx in (-1, 1) for dz in (-0.1, 0.2)], M.steel, h)
        plate((0.92, 0.36, 0.024), (4.55, s * 0.95, P(4.55, 0.345)), M.enamel, h, (0, sl, 0), 0.012, rivets=0.11); chevrons(0.84, 0.30, h, (4.55, s * 0.95, P(4.55, 0.362)), (0, sl, 0), 0.24, vee=False, seed=s + 9, keep=0.10)
        plate((0.66, 0.36, 0.024), (2.78, s * 0.95, P(2.78, 0.345)), M.bcobalt, h, (0, sl, 0), 0.012, rivets=0.11)
        # bearing housings: gearbox and motor to port, chute and grease lines to starboard
        box((0.74, 0.22, 0.74), (WX, s * 0.94, WZ), M.girder, h, bevel=0.014); lathe([(0.30, 0), (0.30, 0.10), (0.24, 0.13), (0.16, 0.14), (0.14, 0.20), (0.001, 0.21)], M.gunmetal, h, (WX, s * 1.05, WZ), 'Y', rot=(0, 0, 0 if s > 0 else 180), n=26); bolts([(WX + 0.27 * math.cos(D(a)), s * 1.16, WZ + 0.27 * math.sin(D(a))) for a in range(0, 360, 30)], M.steel, h, r=0.018, h=0.03, axis='Y', n=6); plate((0.78, 0.30, 0.022), (WX, s * 0.95, WZ + 0.385), M.bcobalt, h, amp=0.010, rivets=0.11)
        caged_lamp(h, (4.02, s * 1.00, P(4.02, 0.44)), (0, 10, -s * 10), 0.065); cable([(2.1, s * 0.86, 3.42), (2.9, s * 0.84, 3.30), (3.9, s * 0.83, 3.14), (4.9, s * 0.84, 3.0), (WX - 0.2, s * 0.90, WZ + 0.42)], 0.020, M.rubber, h); conduit(h, [(2.3, s * 1.02, P(2.3, 0.35)), (3.95, s * 1.02, P(3.95, 0.35))], n=2)
        stain((WX, s * 1.072, WZ - 0.18), (0.6, 0.5), h, 'oil', (90, 0, 0 if s < 0 else 180))
    box((0.40, 0.20, 0.34), (WX - 0.55, 1.16, WZ + 0.10), M.old2, h, bevel=0.012); motor(h, (WX - 0.98, 1.22, WZ + 0.16), 0.13, 0.42, 'X', 'old')
    walk(h, (2.30, -1.36, 2.86), (4.90, -1.36, 2.54), 0.34, sides=(-1,), seed=7, lost=0.1, h=0.5) if not op else (walk(h, (2.30, -1.36, 2.86), (3.50, -1.36, 2.70), 0.34, sides=(-1,), seed=7, lost=0.3), walk(h, (3.50, -1.36, 2.70), (4.62, -1.62, 1.66), 0.34, sides=(-1,), seed=8, lost=0.35, brackets=False))
    if not op: worker((3.95, -1.34, 2.67), h, 15, pose='rail')
    for xx in (2.45, 2.95): st.bar((xx, -0.90, P(xx, 0.25)), (xx, 0.90, P(xx, 0.25)), 0.09, 0.10, 'girder'); st.bar((xx, -0.90, P(xx, -0.28)), (xx, 0.90, P(xx, -0.28)), 0.09, 0.10, 'girder')
    st.bar((2.45, -0.85, P(2.45, 0.25)), (2.95, 0.85, P(2.95, 0.25)), 0.035, 0.035, 'girder2'); belt(h, (3.05, 0, 2.78), (1.35, 0, 3.02), 0.66, 8, load=0.14, seed=1)
    plate((0.50, 0.92, 0.026), (2.98, 0, 3.22), M.enamel2, h, (0, 24, 0), 0.016, rivets=0.12)          # spill guard behind the wheel
    st.done(); h = deck; st = Steel(h)
    # ---- operators' cabs
    for s in (-1, 1): st.bar((2.05, -1.60 + s * 0.30, 2.44), (2.95, -1.60 + s * 0.30, 2.44), 0.08, 0.12, 'girder')
    cab(h, (2.42, -1.64, 2.50), (1.10, 0.92, 1.02), -4, 'bcobalt', 2, '6', 1)
    st.done(); marrow_counterweight(top, state); marrow_tail(top, state)
    if mast: marrow_mast(top, state)

def belt(p, a, b, w, idlers, load=0.12, seed=0, cover=True):
    """Troughed conveyor: rubber belt on three-roll idlers, loaded with spoil. a is the loaded (low) end."""
    a, b = Vector(a), Vector(b); R = basis(a, b); L = (b - a).length; n = max(4, int(L / 0.12)); v, f = [], []; prof = [(-0.5, 0.11), (-0.26, 0.0), (0.26, 0.0), (0.5, 0.11)]
    for i in range(n + 1): v += [a.lerp(b, i / n) + R @ Vector((0, u * w, z * w * 1.3 + 0.008 * math.sin(i * 1.7))) for u, z in prof]
    for i in range(n): f += [(i * 4 + j, i * 4 + 4 + j, i * 4 + 5 + j, i * 4 + 1 + j) for j in range(3)]
    o = mesh(v, f, M.belt, p); sd = o.modifiers.new('s', 'SOLIDIFY'); sd.thickness = 0.012; s = Steel(p)
    for i in range(idlers):
        q = a.lerp(b, (i + 0.5) / idlers)
        for u0, z0, u1, z1 in ((-0.56, 0.16, -0.27, 0.0), (-0.25, 0, 0.25, 0), (0.27, 0, 0.56, 0.16)): s.bar(q + R @ Vector((0, u0 * w, z0 * w * 1.3 - 0.04)), q + R @ Vector((0, u1 * w, z1 * w * 1.3 - 0.04)), 0.06, 0.06, 'gunmetal')
        s.bar(q + R @ Vector((0, -0.62 * w, -0.10)), q + R @ Vector((0, 0.62 * w, -0.10)), 0.05, 0.04, 'girder2')
        for u in (-1, 1): s.bar(q + R @ Vector((0, u * 0.60 * w, -0.10)), q + R @ Vector((0, u * 0.60 * w, 0.14)), 0.035, 0.035, 'girder2')
    s.done()
    if load: heap(p, a + (b - a) * 0.02 + Vector((0, 0, 0.012)), b - (b - a) * 0.02 + Vector((0, 0, 0.012)), w * 0.80, load, seed, clods=int(L * 16))

def marrow_mast(h, state='ok'):
    """Lattice A-frame four storeys up, with the rope gear that holds boom and counterweight against each other."""
    op = state != 'ok'; lean = root('mast'); lean.parent = h; g = lean; s = Steel(g); top = Vector((0.50, 0, 6.30))
    for sd in (-1, 1):
        girder(g, (1.32, sd * 1.02, 2.50), (0.62, sd * 0.40, 6.20), 0.24, 0.24, 13, 0.042, 0.018, 'girder', 'girder2', (1, 0, 0), 0.15, 0.15, seed=sd + 21, gusset=0.07, odd={4: 'ochre', 5: 'ochre', 9: 'old'} if sd < 0 else {2: 'old2', 7: 'ochre'})
        box((0.44, 0.44, 0.16), (1.32, sd * 1.02, 2.56), M.girder, g, bevel=0.012); bolts(rect(1.32, sd * 1.02, 0.44, 0.44, 2.65, 3, 3, 0.06), M.steel, g, r=0.020, h=0.03, n=6)
        girder(g, (-2.02, sd * 1.04, 2.50), (0.40, sd * 0.36, 6.16), 0.16, 0.16, 15, 0.032, 0.014, 'girder2', 'girder2', (0, 1, 0), seed=sd + 31, gusset=0)
        rungs(g, (1.40, sd * 0.98 + 0.02, 2.6), (0.76, sd * 0.42, 6.1), 0.17, (0, 1, 0), cage=(1, 0, 0.2)) if sd > 0 else None
    F = lambda t, sd: Vector((1.32, sd * 1.02, 2.50)).lerp(Vector((0.62, sd * 0.40, 6.20)), t)
    for t in (0.42, 0.72): s.ibeam(F(t, -1), F(t, 1), 0.07, 0.10, 0.014, 'girder')
    for t0, t1 in ((0.42, 0.72), (0.72, 1.0)): s.bar(F(t0, -1), F(t1, 1), 0.030, 0.030, 'girder2'); s.bar(F(t0, 1), F(t1, -1), 0.030, 0.030, 'girder2')
    walk(g, (F(0.42, -1).x, -0.62, F(0.42, -1).z + 0.08), (F(0.42, 1).x, 0.62, F(0.42, 1).z + 0.08), 0.30, sides=(1,), seed=9)
    # head: crossbeam, sheaves, service platform, cold light
    for dx in (-0.20, 0.24): s.ibeam(top + Vector((dx, -0.62, 0)), top + Vector((dx, 0.62, 0)), 0.10, 0.16, 0.018, 'girder', ribs=5)
    for yy in (-0.42, -0.27, 0.27, 0.42): sheave(g, (0.52, yy, 6.46), 0.19, 'Y', 'girder2', 0.05)
    rod([(0.52, -0.56, 6.46), (0.52, 0.56, 6.46)], 0.035, M.steel, g)
    for yy in (-0.52, 0.52): plate((0.42, 0.36, 0.022), (0.52, yy, 6.42), M.bcobalt, g, (90, 0, 0 if yy < 0 else 180), 0.010, rivets=0.10)
    plate((0.46, 0.22, 0.02), (0.52, 0, 6.62), M.enamel, g, amp=0.01, rivets=0.1); handrail(g, [(0.80, -0.62, 6.38), (0.80, 0.62, 6.38), (0.18, 0.62, 6.38)], 0.42, seed=12, lost=0.2 if op else 0); walk(g, (0.86, -0.62, 6.37), (0.86, 0.62, 6.37), 0.22, sides=(), seed=10)
    caged_lamp(g, (0.52, 0.0, 6.76), (0, 35, 0), 0.07); whip((0.30, -0.5, 6.4), 0.9, g); s.done()
    if state == 'wreck': return g
    for sd in (-1, 1):          # standing ropes
        f1, f2 = (5.02, sd * 0.95, 3.02), (3.62, sd * 0.95, 3.20); b1, b2 = [CW_SAG @ Vector(q) if op else Vector(q) for q in ((-4.62, sd * 0.56, 4.66), (-3.10, sd * 0.56, 4.42))]; t = (0.56, sd * 0.36, 6.56)
        for q in (f1, f2, b1, b2): anchor(h, q, Vector(t) - Vector(q), 'girder2', 0.8)
        if op and sd < 0: snapped(h, t, f1, 0.34, 3); ropes(h, t, f2, 3, 0.05, 0.013, 0.05); ropes(h, t, b2, 3, 0.05, 0.013, 0.16); snapped(h, t, b1, 0.5, 5)
        else: ropes(h, t, f1, 4, 0.045, 0.013, 0.05); ropes(h, t, f2, 3, 0.05, 0.012, 0.03); ropes(h, t, b1, 4, 0.045, 0.013, 0.06); ropes(h, t, b2, 3, 0.05, 0.012, 0.03)
    ropes(h, (0.40, 0, 6.5), (-2.6, 0, 4.5), 4, 0.05, 0.010, 0.10); ropes(h, (0.62, 0.22, 6.4), (1.62, 0.5, 3.06), 3, 0.06, 0.010, 0.02)

def snapped(p, a, b, t, seed=0):
    """A stay that has parted: one end hangs from the mast and sways, the other lies whipped across whatever it was holding."""
    a, b = Vector(a), Vector(b); r = random.Random(seed); d = (b - a) * t
    for i in range(3): e = r.uniform(-0.12, 0.12); L = d.length * r.uniform(0.7, 1.1); hose([tuple(a), tuple(a + Vector((d.x * 0.18, e, -L * 0.35))), tuple(a + Vector((d.x * 0.30 + e, e * 2, -L * 0.72))), tuple(a + Vector((d.x * 0.26 + e * 2, e * 3 - 0.1, -L)))], 0.013, M.gunmetal, p, 5)
    for i in range(3): e = r.uniform(-0.2, 0.2); hose([tuple(b), tuple(b + Vector((-d.x * 0.12, e, 0.12))), tuple(b + Vector((-d.x * 0.34, e * 2 - 0.2, -0.10))), tuple(b + Vector((-d.x * 0.42, e * 2 - 0.45, -0.75)))], 0.013, M.gunmetal, p, 5)

CW_SAG = about((-1.55, 0, 3.86), 4.0, -7.0, 2.5, (0.0, 0, -0.04))
def marrow_counterweight(h, state='ok'):
    """Counterweight boom out over the discharge belt: lattice, winch house, concrete slabs and scrap ingots on the end."""
    op = state != 'ok'; g = root('cw'); g.parent = h; s = Steel(g); a, b = Vector((-1.55, 0, 3.86)), Vector((-5.70, 0, 4.34)); Z = lambda x: a.z + (b.z - a.z) * (a.x - x) / (a.x - b.x)
    girder(g, a, b, 1.06, 0.48, 9, 0.060, 0.026, 'girder', 'girder2', seed=41, odd={2: 'ochre', 5: 'old2', 6: 'old2'})
    for sd in (-1, 1): s.ibeam((-1.75, sd * 0.53, 3.62), (-1.85, sd * 0.95, 2.50), 0.12, 0.12, 0.018, 'girder'); s.ibeam((-2.75, sd * 0.53, 3.74), (-2.45, sd * 0.95, 2.50), 0.10, 0.10, 0.016, 'girder'); s.bar((-1.85, sd * 0.95, 2.6), (-2.72, sd * 0.53, 3.68), 0.035, 0.035, 'girder2')
    sl = math.degrees(math.atan2(b.z - a.z, a.x - b.x))
    for sd in (-1, 1): walk(g, (-1.9, sd * 0.72, Z(-1.9) + 0.25), (-5.2, sd * 0.72, Z(-5.2) + 0.25), 0.30, sides=(sd,), seed=50 + sd, lost=0.35 if op and sd < 0 else 0.05)
    for xx in (-4.05, -4.30): s.bar((xx, -0.5, Z(xx) + 0.26), (xx, 0.5, Z(xx) + 0.26), 0.10, 0.06, 'girder')
    # winch house: one shed, one open drum
    w = root('winch'); w.parent = g; w.location = (-2.92, 0, Z(-2.92) + 0.26); w.rotation_euler = (0, D(sl), 0)
    wall(w, (-0.48, -0.44), (0.48, -0.44), 0, 0.56, ['enamel2', 'old'], 7, 0.5); wall(w, (0.48, 0.44), (-0.48, 0.44), 0, 0.56, ['old', 'oxide'], 8, 0.5); wall(w, (0.48, -0.44), (0.48, 0.44), 0, 0.56, ['old'], 9, 0.5); wall(w, (-0.48, 0.44), (-0.48, -0.44), 0, 0.56, ['enamel2'], 10, 0.5); box((0.9, 0.82, 0.5), (0, 0, 0.26), M.ink, w, bevel=0); slit(w, (0.05, -0.46, 0.36), 0, 0.28, 0.12)
    for i, m in enumerate(('bcobalt', 'enamel')): plate((0.54, 1.02, 0.020), (-0.26 + i * 0.52, 0, 0.60), getattr(M, m), w, (RNG.uniform(-1, 1), 4, 0), 0.016, rivets=0.12)
    lathe([(0.07, 0), (0.07, 0.16), (0.11, 0.17), (0.11, 0.23), (0.001, 0.26)], M.old2, w, (0.22, 0.24, 0.60), n=16)
    drum(g, (-3.78, 0.12, Z(-3.78) + 0.50), 0.17, 0.58, 'Y'); motor(g, (-3.78, -0.36, Z(-3.78) + 0.42), 0.10, 0.26, 'X', 'old2'); stain((-3.78, 0, Z(-3.78) + 0.30), (0.8, 0.9), g, 'oil', (0, sl, 0))
    # counterweights: cast slabs, no two the same, strapped; ingots piled on top
    for i in range(5):
        xx = -4.48 - i * 0.27; hh = 1.06 + (0.08, -0.04, 0.05, 0.0, -0.10)[i]; dent(tag(box((0.235, 1.52 + RNG.uniform(-0.05, 0.05), hh), (xx, RNG.uniform(-0.03, 0.03), Z(xx) + 0.06), M.concrete, g, (0, sl + RNG.uniform(-1, 1), RNG.uniform(-1.2, 1.2)), bevel=0.014), tint=RNG.uniform(0.34, 0.58)), 0.010, 3.0)
        if i in (1, 3): s.bent([(xx, -0.79, Z(xx) - 0.46), (xx, -0.79, Z(xx) + 0.62), (xx, 0.79, Z(xx) + 0.62), (xx, 0.79, Z(xx) - 0.46)], 0.06, 0.018, 'oxide', (1, 0, 0))
        many([((0.03, 0.03, 0.06), (xx, yy, Z(xx) + hh / 2 + 0.07), (0, 0, 0)) for yy in (-0.4, 0.4)], M.oxide, g)
    for i in range(7): tag(box((0.40, 0.13, 0.11), (-4.85 + RNG.uniform(-0.08, 0.08), -0.42 + i * 0.14, Z(-4.85) + 0.70), M.oxide if i % 3 else M.girder2, g, (0, sl, RNG.uniform(-5, 5)), bevel=0.012), tint=RNG.uniform(0.35, 0.6))
    plate((1.50, 0.84, 0.030), (-5.74, 0, Z(-5.74) + 0.06), M.bcobalt, g, (90, 0, -90), 0.016, 0.5, rivets=0.12); plate((0.40, 1.44, 0.026), (-5.50, 0, Z(-5.5) + 0.66), M.enamel, g, (0, sl, 0), 0.016, rivets=0.12); chevrons(0.34, 1.34, g, (-5.50, 0, Z(-5.5) + 0.678), (0, sl, 0), 0.26, vee=False, slope=0.8, seed=4, keep=0.10)
    for sd in (-1, 1): plate((0.96, 0.50, 0.026), (-5.02, sd * 0.80, Z(-5.02) + 0.02), M.enamel if sd < 0 else M.enamel2, g, (90, 0, 0 if sd < 0 else 180), 0.014, rivets=0.12); stencil('PLANT 6', 0.17, (-5.02, sd * 0.818, Z(-5.02) + 0.04), M.amark, g, rot=(90, 0, 0 if sd < 0 else 180), bold=0.004)
    caged_lamp(g, (-5.80, 0.5, Z(-5.8) + 0.58), (0, 30, 180), 0.055); handrail(g, [(-5.2, 0.86, Z(-5.2) + 0.26), (-5.2, 0.60, Z(-5.2) + 0.26)], 0.5, seed=3); s.done()
    if not op: worker((-4.18, -0.72, Z(-4.18) + 0.26), g, -70, pose='rail')
    if op: g.matrix_basis = CW_SAG
    return g

def marrow_tail(h, state='ok'):
    """Discharge conveyor on its own little crawler: open lattice, loaded belt, patched hoods, drive house on the end."""
    op = state != 'ok'; top = h; h = root('tail'); h.parent = top; a, b = Vector((-2.35, 0, 2.66)), Vector((-7.72, 0, 2.16)); Z = lambda x: a.z + (b.z - a.z) * (a.x - x) / (a.x - b.x); sl = math.degrees(math.atan2(b.z - a.z, a.x - b.x)); s = Steel(h)
    girder(h, a, b, 1.18, 0.50, 12, 0.056, 0.024, 'girder', 'girder2', top=False, seed=61, odd={4: 'ochre', 8: 'oxide', 9: 'old2'}, skip=((5, 'R'), (9, 'L'))); belt(h, (-2.5, 0, Z(-2.5) + 0.12), (-7.45, 0, Z(-7.45) + 0.12), 0.80, 15, load=0.17, seed=3)
    for i, (xx, m) in enumerate(((-2.95, 'enamel'), (-3.62, 'bcobalt'), (-4.95, 'old2'))):          # arched weather hoods, the rest lost years ago
        if op and i == 1: continue
        v, f = [], []; n = 10
        for j in range(n + 1): t = D(180 * j / n); v += [(xx - 0.30, -0.56 * math.cos(t), Z(xx) + 0.26 + 0.34 * math.sin(t) ** 0.8 + 0.012 * mnoise.noise(Vector((j, i, 0)))), (xx + 0.30, -0.56 * math.cos(t), Z(xx) + 0.27 + 0.34 * math.sin(t) ** 0.8)]
        for j in range(n): f.append((j * 2, j * 2 + 1, j * 2 + 3, j * 2 + 2))
        o = mesh(v, f, getattr(M, m), h, rot=(0, 0, RNG.uniform(-1.5, 1.5))); dent(o, 0.010, 2, 3, i); sd = o.modifiers.new('s', 'SOLIDIFY'); sd.thickness = 0.018
        for e in (-0.29, 0.0, 0.29): s.bent([(xx + e, -0.575 * math.cos(D(180 * j / n)), Z(xx) + 0.275 + 0.35 * math.sin(D(180 * j / n)) ** 0.8) for j in range(n + 1)], 0.03, 0.016, 'girder', (1, 0, 0))
    if not op: walk(h, (-2.9, -0.80, Z(-2.9) + 0.10), (-7.3, -0.80, Z(-7.3) + 0.10), 0.30, sides=(-1,), seed=70, lost=0.08)
    else: walk(h, (-2.9, -0.80, Z(-2.9) + 0.10), (-4.3, -0.80, Z(-4.3) + 0.10), 0.30, sides=(-1,), seed=70, lost=0.3); walk(h, (-4.3, -0.80, Z(-4.3) + 0.08), (-5.5, -1.06, 0.95), 0.30, sides=(-1,), seed=71, lost=0.4, brackets=False)
    handrail(h, [(-3.0, 0.64, Z(-3.0) + 0.26), (-7.2, 0.64, Z(-7.2) + 0.26)], 0.34, seed=72, toe=False, lost=0.15); conduit(h, [(-2.8, 0.70, Z(-2.8) + 0.16), (-7.2, 0.70, Z(-7.2) + 0.16)], n=3)
    # head drum and drive house
    cyl(0.25, 0.94, (-7.72, 0, Z(-7.72) + 0.02), M.gunmetal, h, 'Y', n=26, bevel=0.012)
    for sd in (-1, 1): plate((0.96, 0.66, 0.028), (-7.62, sd * 0.66, Z(-7.6) + 0.06), M.enamel if sd < 0 else M.enamel2, h, (90, 0, 0 if sd < 0 else 180), 0.014, rivets=0.12); plate((0.40, 0.40, 0.020), (-7.50, sd * 0.69, Z(-7.6) + 0.04), M.bcobalt, h, (90, 0, 0 if sd < 0 else 180), 0.010, rivets=0.12)
    plate((0.62, 1.30, 0.026), (-7.50, 0, Z(-7.5) + 0.43), M.bcobalt, h, (0, sl, 0), 0.016, 0.5, rivets=0.12); plate((0.46, 1.30, 0.026), (-7.98, 0, Z(-7.98) + 0.30), M.enamel, h, (0, -38, 0), 0.014, rivets=0.12); chevrons(0.40, 1.20, h, (-7.99, 0, Z(-7.98) + 0.318), (0, -38, 0), 0.26, vee=False, seed=2, keep=0.12)
    motor(h, (-7.30, 0.95, Z(-7.3) + 0.10), 0.15, 0.42, 'X', 'old2'); box((0.36, 0.28, 0.32), (-7.70, 0.92, Z(-7.7) + 0.06), M.girder, h, bevel=0.01); caged_lamp(h, (-7.95, -0.4, Z(-7.95) + 0.56), (0, 30, 180), 0.055); heap(h, (-7.3, -0.3, Z(-7.3) + 0.45), (-7.6, 0.4, Z(-7.6) + 0.45), 0.4, 0.07, 9, clods=12)
    # tail crawler
    girder(h, (-5.6, 0, 2.06), (-5.6, 0, 0.62), 0.74, 0.60, 3, 0.05, 0.024, up=(1, 0, 0), seed=62); box_girder(h, (-5.6, -0.72, 0.66), (-5.6, 0.72, 0.66), 0.66, 0.22, 'girder', ribs=4)
    for sd in (-1, 1):
        crawler(h, (-5.6, sd * 0.68, 0), 1.80, 0.64, 0.42, wheels=4, link=0.12); plate((1.50, 0.48, 0.022), (-5.6, sd * 0.70, 0.70), M.enamel2 if sd < 0 else M.enamel, h, amp=0.014, rivets=0.13); plate((0.50, 0.44, 0.016), (-5.35, sd * 0.70, 0.722), M.bcobalt, h, amp=0.008, rivets=0.12)
        for q in range(2): plate((0.66, 0.26, 0.02), (-5.95 + q * 0.70, sd * 0.94, 0.56), (M.old, M.enamel2)[q], h, (90, 0, 0 if sd < 0 else 180), 0.016, rivets=0.12)
        skirt_mud(h, -6.4, -4.8, sd * 0.95, sd, 0.5, 90 + sd, 10)
    heap(h, (-6.3, -0.2, 0.80), (-5.0, 0.2, 0.80), 0.5, 0.10, 14, clods=12); s.done()

def dead_leg(h, i, worse=0.0):
    """One crawler shot to pieces: deck burst, outer track shed along the ground, the whole unit fallen on its outer side while the knee hangs on."""
    x, y = LEGS[i]; s = 1 if y > 0 else -1; e = 1 if x > 0 else -1; g = marrow_leg(h, i, 'dead'); settle(g); solidify_curves(g); r = random.Random(i + 3); kids = cube_parts(g); knee = [o for o in kids if o.get('group') == 'knee']; low = [o for o in kids if o.get('group') != 'knee']; out = [o for o in low if o.get('group') == 'out']; lit = [o for o in kids if o.data.materials and o.data.materials[0].name.startswith('alamp')]; [o.data.materials.__setitem__(0, M.glass) for o in lit]
    shift(out, about((e * 1.2, s * 0.41, 0), -s * 7, 0, s * e * (6 + 3 * worse), (0, s * 0.16, -0.02))); shift(low, about((0, -s * 0.3, 0.1), -s * (7 + 4 * worse), e * (3.5 + 2 * worse), s * 2, (0, s * 0.02, -0.07 - 0.05 * worse))); head = Vector((x * 0.60 - x, y * 0.46 - y, 2.16)); shift(knee, about(head, -s * 2, 0, 0, (0, 0, -0.02)))
    for o in [o for o in low if o.data.materials and o.data.materials[0].name.split('_')[-1] in ('enamel', 'enamel2', 'old', 'old2', 'bcobalt')]:
        q = r.random(); lo, hi = span(o)
        if max(hi - lo) < 0.3: continue
        if q < 0.12 + 0.1 * worse: bpy.data.objects.remove(o)
        elif q < 0.45: c = (lo + hi) / 2; shift([o], about(c, r.uniform(-22, 22), r.uniform(-18, 18), r.uniform(-14, 14), (r.uniform(-0.06, 0.06), r.uniform(-0.06, 0.06), r.uniform(0, 0.08))))
    crumple([o for o in cube_parts(g) if not o.get('stain')], 0.045, 1.1, i); tear(g, (-e * 0.55, s * 0.44, 1.10), 0.40, i + 3, hot=1.0 if i in (0, 3) else 0); tear(g, (e * 0.75, -s * 0.30, 1.14), 0.30, i + 11); strip([o for o in cube_parts(g) if o.get('group') != 'knee'], i, 0.35, 0.22)
    # shed track: shoes lying in a loose curve beside the machine
    P = [Vector((e * 1.45, s * 0.55, 0.03)), Vector((e * 1.15, s * 1.02, 0.03)), Vector((e * 0.35, s * 1.10, 0.03)), Vector((-e * 0.55, s * 0.98, 0.04)), Vector((-e * 1.35, s * 1.06, 0.03))]; C = [Vector(q) for q in smooth([tuple(q) for q in P], 9)]; A, B, acc = [], [], 0.0
    for a, b in zip(C, C[1:]):
        acc += (b - a).length
        if acc > 0.135: acc = 0; R = basis(a, b) @ Matrix.Rotation(D(r.uniform(-7, 7)), 3, 'X'); A.append(((0.125, 0.44, 0.03), tuple(b), R)); B.append(((0.03, 0.42, 0.045), tuple(b + Vector((0, 0, 0.03))), R))
    many(A, M.dark, g, bevel=0.004); many(B, M.steel, g); scatter(g, 1.9, 22, 60 + i, size=0.11, hole=0.7, squash=0.62); return g

def damage_body(h):
    """Fire and shell damage for the broken state. Positions are the json's broken.fires."""
    for q, R, sd, hot in (((-1.72, -0.62, 3.50), 0.40, 3, 1.3), ((0.62, 0.70, 3.50), 0.34, 5, 0), ((2.25, 1.05, 2.50), 0.40, 6, 0), ((-4.72, 0.45, 4.35), 0.36, 8, 0), ((-7.45, -0.25, 2.60), 0.36, 9, 1.2), ((2.35, -1.50, 3.54), 0.30, 12, 0)): tear(h, q, R, sd, hot=hot)
SPOTS = [((-0.55, 0.0, 3.9), 1.35), ((-1.72, -0.62, 3.50), 0.95), ((0.62, 0.70, 3.50), 0.8), ((2.25, 1.05, 2.60), 0.95), ((-4.72, 0.45, 4.35), 0.8), ((-7.45, -0.25, 2.60), 0.95), ((2.35, -1.50, 3.40), 0.8), ((-0.4, -1.3, 2.9), 0.8), ((-0.6, 1.3, 2.9), 0.8)] + [((LEGS[i][0] + dx, LEGS[i][1] + dy, 1.1), R) for i in range(4) for dx, dy, R in ((0.5 if LEGS[i][0] < 0 else -0.5, 0.4 if LEGS[i][1] > 0 else -0.4, 1.0), (0.8 if LEGS[i][0] > 0 else -0.8, -0.3 if LEGS[i][1] > 0 else 0.3, 0.8))]
FIRES = [[-0.55, 0.0, 3.95], [-1.72, -0.62, 3.5], [2.25, 1.05, 2.5], [-7.45, -0.25, 2.6], [-2.2, -2.6, 1.1], [2.9, 2.5, 1.1]]

def build_marrow(state='ok', legs=True, wheel=True, dead=()):
    h = root('marrow'); RNG.seed(1); w = None; wreck_ = state == 'wreck'
    b = root('body'); b.parent = h; marrow_body(b, state)
    if wreck_:
        R_ = {c.name.split('.')[0]: c for c in b.children}; R_['deck'].matrix_basis = about((0, 0, 2.2), 5, -3, 0, (0, 0, -1.22)); R_['boom'].matrix_basis = about((2.0, 0, 3.0), -3, 14, -6, (-0.05, -0.05, -1.10)); R_['cw'].matrix_basis = about((-1.55, 0, 3.86), 12, -13, -15, (0.10, 0.35, -1.00)); R_['tail'].matrix_basis = about((-5.6, 0, 0), -4, -9, -5, (0, -0.05, -0.28)); R_['mast'].matrix_basis = about((1.0, -1.0, 2.6), 74, 6, -20, (0.1, -0.25, -1.30))
    if state == 'broken': settle(b); solidify_curves(b); damage_body(b); crumple([o for o in cube_parts(b) if o.data.materials and o.data.materials[0].name.split('_')[-1] in ('enamel', 'enamel2', 'old', 'old2', 'bcobalt', 'concrete')], 0.018, 1.3, 2)
    if wreck_:
        settle(b); solidify_curves(b); c_ = Vector((-0.55, 0.1, 2.4)); tear(b, c_, 1.05, 4, hot=0.5); tear(b, (-2.0, -0.9, 2.3), 0.6, 5); tear(b, (0.7, 0.9, 2.3), 0.55, 6); tear(b, (-6.9, 0.1, 2.2), 0.45, 7); strip(cube_parts(b), 17, 0.35, 0.16); crumple(cube_parts(b), 0.11, 0.7, 4)
        for a_, z_, c2, r_ in (((0.6, -2.6, 1.3), (2.2, -2.9, 0.4), (3.9, -2.0, 0.03), 0.02), ((0.2, -3.0, 0.6), (-2.2, -2.4, 0.3), (-4.4, -2.1, 0.03), 0.02), ((3.0, 0.8, 1.5), (4.2, 1.6, 0.5), (5.4, 2.4, 0.03), 0.02), ((-3.0, 0.8, 2.2), (-3.8, 1.5, 0.7), (-5.2, 1.9, 0.03), 0.02)):
            for j in range(3): hose([a_, tuple(Vector(z_) + Vector((0, j * 0.09, 0))), tuple(Vector(c2) + Vector((j * 0.15, j * 0.12, 0)))], r_, M.gunmetal, h, 9)
        scatter(h, 6.2, 120, 18, size=0.20, hole=0.35, squash=0.62)
    if legs:
        for i in range(4):
            if state == 'ok' and i not in dead: marrow_leg(h, i)
            else:
                g = dead_leg(h, i, {0: 1.0}.get(i, 0.3) + wreck_ * 0.8)
                bake_into(g) if not wreck_ else None
                if wreck_: x, y = LEGS[i]; s = 1 if y > 0 else -1; g.matrix_basis = Matrix.Translation((x + (0.1, 0.2, -0.25, 0.1)[i], y + s * 0.45, -0.04)) @ Matrix.Rotation(D((8, -14, -10, 12)[i]), 4, 'Z') @ Matrix.Rotation(D(-s * 5), 4, 'X'); bake_into(g)
    if wheel:
        w = root('wheel'); w.parent = h; marrow_wheel(w); w.location = WHEEL
        if wreck_: w.matrix_basis = Matrix.Translation((5.70, -0.95, 1.05)) @ Matrix.Rotation(D(14), 4, 'Z') @ Matrix.Rotation(D(62), 4, 'X') @ Matrix.Rotation(D(17), 4, 'Y')
    if wreck_ and w: settle(w); solidify_curves(w); tear(w, (0.9, 0.5, -1.2), 0.5, 3); crumple(cube_parts(w), 0.07, 1.0, 8)
    calm(0.6)
    if state != 'ok': darken_lamps()
    if dead or state == 'broken': burn_mats(0.30, SPOTS)
    elif wreck_: burn_mats(0.80)
    return h, w

MCELL, MLIFT, SCELL, SLIFT = 17.0, 0.9, 20.0, -0.4; WCELL = 5.25; LCELL, LLIFT = 5.75, 1.1; RCELL, RLIFT = 20.0, 0.6
def leg_tiles(good, bad):
    """Four burnt crawlers for each facing, cut so that they can be laid over the healthy machine: wherever the healthy crawler would still show past the
    wreck, the tile carries what stands behind it, or burnt ground."""
    n = round(LCELL * 64); out = np.zeros((2 * n, 4 * n, 4), np.float32)
    for row, side in ((0, 1), (1, -1)):
        for i in range(4):
            A, under = good[row][i]; d = bad[row][i]; al = d[..., 3]; hole = np.clip(A - al, 0, 1); cx, cy = side * LEGS[i][0], side * LEGS[i][1]
            soot = scorch(np.zeros((n, n, 4), np.float32), LCELL, LLIFT - 0.15, 2.0, 20 + i + row * 7, 0.80, 1.15); clear = 1 - under[..., 3]; sa = soot[..., 3] * clear; rs = np.random.RandomState(i); gr = np.kron(rs.rand(n // 4 + 1, n // 4 + 1), np.ones((4, 4)))[:n, :n] * 0.018 + rs.rand(n, n) * 0.02; dirt = np.dstack([0.085 + gr, 0.074 + gr, 0.062 + gr]).astype(np.float32)
            wide = np.clip(A, 0, 1).astype(np.float32)          # the dead crawler's old outline melts into burnt ground instead of ending in a ruled edge
            for step in (9, 7, 5, 4, 3, 2): wide = (wide + np.roll(wide, step, 0) + np.roll(wide, -step, 0) + np.roll(wide, step, 1) + np.roll(wide, -step, 1)) / 5
            patch = np.kron(rs.rand(n // 9 + 1, n // 9 + 1), np.ones((9, 9)))[:n, :n]
            for _ in range(4): patch = (patch + np.roll(patch, 3, 0) + np.roll(patch, -3, 0) + np.roll(patch, 3, 1) + np.roll(patch, -3, 1)) / 5
            halo = np.clip((wide * 2.2 - 0.10) * np.clip((patch - 0.5) * 5 + 0.75, 0, 1), 0, 1); rim = np.minimum.reduce([np.arange(n)[None].repeat(n, 0), np.arange(n)[None].repeat(n, 0)[:, ::-1], np.arange(n)[:, None].repeat(n, 1), np.arange(n)[:, None].repeat(n, 1)[::-1]]); halo *= np.clip(rim / 14, 0, 1)
            ga = np.maximum(np.maximum(sa, halo * 0.9 * clear), hole * clear); bg_a = np.clip(ga + hole * under[..., 3], 0, 1); w_ = (hole * under[..., 3])[..., None]; bg = (dirt * ga[..., None] + under[..., :3] * w_) / np.maximum(ga[..., None] + w_, 1e-5); o = al + bg_a * (1 - al); rgb = (d[..., :3] * al[..., None] + bg * (bg_a * (1 - al))[..., None]) / np.maximum(o, 1e-5)[..., None]; out[row * n:row * n + n, i * n:i * n + n] = np.dstack([rgb, o])
            e = max(o[0].max(), o[-1].max(), o[:, 0].max(), o[:, -1].max()); print(f'LEG {i} side {side}: healthy pixels past the wreck {(hole > 0.5).mean() * 100:.1f}%', 'WARNING border' if e > 0.1 else '')
    return k.bleed(out)
def _tile(h, i, side):
    h.rotation_euler = (0, 0, 0 if side > 0 else math.pi); k.frame(LCELL, LCELL, (side * LEGS[i][0], side * LEGS[i][1]), LLIFT, 128); n = round(LCELL * 64); return tone(k.downscale(k._render(), 2)[:n, :n])
def export_marrow(what=('hull', 'wheel', 'legs', 'broken', 'wreck'), samples=32):
    two = dict(headings=2, cols=2); U = f'{UNITS}/old_marrow'
    meta = dict(id='old_marrow', ppu=64, headings=32, cols=2, hull=dict(cell=MCELL, lift=MLIFT, **two), shadow=dict(cell=SCELL, lift=SLIFT, **two), mount=[0, 0, 0], muzzles=[], legs=[list(q) for q in LEGS], core=list(CORE), legRadius=1.6, coreRadius=0.9,
                wheel=dict(cell=WCELL, cols=12, rows=2, frames=12, fps=14, mounts=[list(WHEEL)], radius=2.45), legsBroken=dict(cell=LCELL, lift=LLIFT, cols=4, rows=2), tailEnd=[-8.1, 0, 2.2], lamps=[[2.90, -1.90, 3.66], [2.90, -1.38, 3.66], [4.02, 1.0, 3.2], [4.02, -1.0, 3.2], [0.52, 0.0, 6.76], [-7.95, -0.4, 2.7]], broken=dict(cell=MCELL, lift=MLIFT, fires=FIRES), wreck=dict(cell=RCELL, lift=RLIFT))
    bk.UP = 0.76         # she stands in her own shade more than any other machine
    if 'hull' in what or 'wheel' in what:
        fresh(samples); h, w = build_marrow('ok'); settle(h); ws = cube_parts(w); body = [o for o in cube_parts(h) if o not in set(ws)]
        for o in ws: o.visible_camera = False         # the wheel still shades the boom it hangs from
        if 'hull' in what:
            print('FIT hull', extent(body, (0, 180)), 'cell', MCELL, MLIFT, 'shadow', extent(body + ws, (0, 180), True)); k.save_png(cells(h, (0, 180), MCELL, MLIFT, 2, warn='old_marrow'), U + '_hull.png'); k.save_png(cells(h, (0, 180), SCELL, SLIFT, 2, True, warn='old_marrow'), U + '_shadow.png')
        if 'wheel' in what:
            n = round(WCELL * 64); out = np.zeros((2 * n, 12 * n, 4), np.float32)
            for o in body: o.is_holdout = True; o.visible_camera = True
            for o in ws: o.visible_camera = True
            for row, side in ((0, 1), (1, -1)):
                h.rotation_euler = (0, 0, 0 if side > 0 else math.pi)
                for f in range(12): w.rotation_euler = (0, D(-3 * f), 0); k.frame(WCELL, WCELL, (side * WHEEL[0], side * WHEEL[1]), WHEEL[2] * k.K, 128); out[row * n:row * n + n, f * n:f * n + n] = tone(k.downscale(k._render(), 2)[:n, :n])
            a = out[..., 3]; print('WHEEL border', max(a[0].max(), a[-1].max(), a[:, 0].max(), a[:, -1].max())); k.save_png(k.bleed(out), U + '_wheel.png')
    if 'legs' in what:
        fresh(samples); h, w = build_marrow('ok', wheel=False); settle(h); L = [c for i in range(4) for c in h.children if c.name.split('.')[0] == 'leg%d' % i]; good = []
        for side in (1, -1):
            row = []
            for i in range(4):
                mine = cube_parts(L[i]); rest = [o for o in cube_parts(h) if o not in set(mine)]; [setattr(o, 'is_holdout', True) for o in rest]; A = _tile(h, i, side)[..., 3].copy(); [setattr(o, 'is_holdout', False) for o in rest]; [setattr(o, 'hide_render', True) for o in mine]; under = _tile(h, i, side); [setattr(o, 'hide_render', False) for o in mine]; row.append((A, under))
            good.append(row)
        bad = [[None] * 4, [None] * 4]
        for i in range(4):          # each wreck hides behind the healthy rest of the machine
            fresh(samples); h, w = build_marrow('ok', wheel=False, dead=(i,)); settle(h); g = [c for c in h.children if c.name.split('.')[0] == 'leg%d' % i][0]; mine = set(cube_parts(g))
            for o in cube_parts(h): o.is_holdout = o not in mine
            for row, side in ((0, 1), (1, -1)): bad[row][i] = _tile(h, i, side)
        k.save_png(leg_tiles(good, bad), U + '_legs_broken.png')
    if 'broken' in what:
        fresh(samples); h, w = build_marrow('broken'); settle(h); [setattr(o, 'visible_camera', False) for o in cube_parts(w)]; a = cells(h, (0, 180), MCELL, MLIFT, 2, warn='old_marrow broken'); n = round(MCELL * 64)
        for row, side in ((0, 1), (1, -1)):
            t = a[:, row * n:row * n + n]
            for i in range(4): t = scorch(t, MCELL, MLIFT, 2.0, 20 + i + row * 7, 0.80, 1.15, (side * LEGS[i][0], side * LEGS[i][1] + 0.15))
            a[:, row * n:row * n + n] = t
        k.save_png(a, U + '_hull_broken.png')
    if 'wreck' in what: fresh(samples); h, w = build_marrow('wreck'); settle(h); a = flat(h, RCELL, RLIFT); k.save_png(k.bleed(scorch(a, RCELL, RLIFT, 7.2, 5, 0.75, 1.45)), U + '_wreck.png')
    json.dump(meta, open(U + '.json', 'w'), indent=1); print('JSON old_marrow')

# ================================================================ foreclosure
MOUNT = (0.50, 0.0, 1.92); LIDS = [(round(-0.70 + i * 0.235, 3), round(sd * (0.36 + j * 0.225), 3), 0.70) for sd in (1, -1) for i in range(3) for j in range(2)]; PODS = [(sx * 1.95 - 0.12, sd * 1.64) for sx in (1, -1) for sd in (1, -1)]
HULL = [(-3.62, 0.78, 0.92, 0.84, 1.42), (-3.28, 1.02, 1.16, 0.52, 1.50), (-2.0, 1.06, 1.20, 0.48, 1.55), (1.45, 1.06, 1.20, 0.48, 1.56), (2.40, 0.84, 1.04, 0.52, 1.58), (3.20, 0.36, 0.60, 0.70, 1.63), (3.84, 0.03, 0.09, 1.12, 1.70)]
def hx(x):
    """Hull section at x: half-breadth at the keel, at the deck, keel height, deck height."""
    for p, q in zip(HULL, HULL[1:]):
        if x <= q[0]: t = max(0, (x - p[0]) / (q[0] - p[0])); return [p[i] + (q[i] - p[i]) * t for i in (1, 2, 3, 4)]
    return list(HULL[-1][1:])
def deg(R): return [math.degrees(a) for a in R.to_euler()]

def pod(h, i, state='ok'):
    """One of four independent track units: crawler, spaced skirts, plated roof, swing arm to the hull."""
    x, y = PODS[i]; s = 1 if y > 0 else -1; e = 1 if x > 0 else -1; g = root('pod%d' % i); g.parent = h; g.location = (x, y, 0); r = random.Random(i * 17 + 2); RNG.seed(300 + i); st = Steel(g); X0, X1, YO, YI, ZT = -1.02, 1.02, 0.47, 0.42, 1.03
    crawler(g, (0, 0, 0), 2.60, 0.92, 0.66, wheels=5, link=0.125); box((1.9, 0.70, 0.10), (0, 0, 0.93), M.girder2, g, bevel=0.006)
    tops = [('enamel', 'bcobalt', 'bcobalt', 'enamel2'), ('old', 'bcobalt', 'bcobalt', 'enamel'), ('enamel', 'bcobalt', 'bcobalt', 'old'), ('enamel2', 'bcobalt', 'bcobalt', 'enamel')][i]; W = (X1 - X0) / 4
    for j in range(4): a, b = X1 - W * j, X1 - W * (j + 1); quad_plate(g, (b, -0.45, ZT), (a, -0.45, ZT), (a, 0.45, ZT), (b, 0.45, ZT), tops[j], off=r.uniform(0, 0.012), seed=i * 5 + j, rivets=0.13, amp=0.014)
    for d in (-1, 1):                                             # sloped end plates over the sprocket and idler
        a, b = d * 1.02, d * 1.36; q = [(a, -0.45, ZT), (b, -0.45, 0.70), (b, 0.45, 0.70), (a, 0.45, ZT)]; q = q if d > 0 else [q[0], q[3], q[2], q[1]]; quad_plate(g, *q, 'enamel2' if d * e > 0 else 'old2', seed=i + d, rivets=0.13, amp=0.016)
        R = basis((a, 0, ZT), (b, 0, 0.70)); c = Vector(((a + b) / 2, 0, (ZT + 0.70) / 2)) + R.col[2] * 0.046
        if d * e > 0: chevrons(0.34, 0.84, g, c, deg(R), 0.24, vee=True, seed=i, keep=0.08)
    for j in range(5):                                            # skirts outboard, one shot away on two of the units
        a, b = X1 + 0.10 - j * 0.45, X1 + 0.10 - (j + 1) * 0.45
        if (i, j) in ((1, 3), (2, 1)): st.bar((a, s * 0.46, 0.96), (b, s * 0.46, 0.96), 0.03, 0.03, 'steel'); continue
        z0 = 0.44 + r.uniform(-0.03, 0.05); m = 'bcobalt' if j == (1 if e > 0 else 3) else r.choice(('enamel', 'enamel2', 'old')); q = [(b, s * 0.50, z0), (a, s * 0.50, z0), (a, s * 0.50, 1.02), (b, s * 0.50, 1.02)]; q = q if s < 0 else [q[1], q[0], q[3], q[2]]; quad_plate(g, *q, m, off=r.uniform(0, 0.015), seed=i * 7 + j, rivets=0.12, amp=0.020); st.bar(((a + b) / 2, s * 0.40, 0.98), ((a + b) / 2, s * 0.49, 0.98), 0.05, 0.03, 'steel')
    for xx in (-0.5, 0.5):                                        # swing arms and rams
        box_girder(g, (xx, -s * 0.34, 0.74), (xx, -s * 0.82, 0.82), 0.34, 0.26, 'girder', ribs=2); rod([(xx + 0.26, -s * 0.36, 0.98), (xx + 0.22, -s * 0.80, 1.30)], 0.040, M.gunmetal, g); rod([(xx + 0.23, -s * 0.66, 1.2), (xx + 0.22, -s * 0.86, 1.36)], 0.022, M.steel, g); cable([(xx - 0.1, -s * 0.30, 1.05), (xx - 0.05, -s * 0.52, 1.18), (xx, -s * 0.78, 1.12)], 0.016, M.rubber, g)
    stencil('%d' % (31 + i), 0.20, (0.80, s * 0.18, ZT + 0.056), M.amark, g, rot=(0, 0, -90), bold=0.003); tags(g, (-0.92, s * 0.30, ZT + 0.055), n=2, seed=i)
    z = ZT + 0.045
    if i == 0: many([((0.10, 0.26, 0.030), (-0.10 - q * 0.13, s * 0.20, z + 0.02), (0, 0, RNG.uniform(-3, 3))) for q in range(6)], M.gunmetal, g, bevel=0.004); tarp((0.52, 0.40, 0.14), (-0.72, -0.05, z), g, M.gtarp, seed=4)
    if i == 1: box_ammo((0.42, 0.20, 0.15), (-0.62, s * 0.22, z), g, M.gtarp, 3); box_ammo((0.34, 0.20, 0.13), (-0.20, s * 0.24, z), g, M.navy, -5); rope_coil((0.36, s * 0.16, z), 0.13, g, M.gunmetal, r=0.013)
    if i == 2: lad = Steel(g, True); [lad.bar((-0.85, yy, z + 0.02), (0.55, yy + 0.03, z + 0.02), 0.022, 0.025, 'steel') for yy in (s * 0.12, s * 0.30)]; [lad.bar((-0.80 + q * 0.14, s * 0.12, z + 0.03), (-0.80 + q * 0.14, s * 0.32, z + 0.03), 0.014, 0.014, 'steel') for q in range(10)]; lad.done(); can((-0.92, -s * 0.2, z), g, M.enamel2)
    if i == 3: roll((-0.80, s * 0.26, z + 0.06), (-0.20, s * 0.24, z + 0.06), 0.07, g, M.gtarp); old_tyre((0.28, s * 0.10, z + 0.04), 0.16, g, axis='Z'); box_ammo((0.26, 0.18, 0.12), (-0.86, -s * 0.18, z), g, M.oxide, 10)
    caged_lamp(g, (1.04, s * 0.30, ZT + 0.10), (0, 18, 0), 0.05) if e > 0 else None; st.done()
    heap(g, (-1.0, s * 0.42, z - 0.01), (-0.1, s * 0.44, z - 0.01), 0.12, 0.04, i, clods=6); skirt_mud(g, -1.2, 1.2, s * 0.53, s, 0.7, i * 3, 18); stain((1.0, 0, z + 0.004), (0.7, 0.8), g, 'mud'); stain((-0.2, s * 0.1, z + 0.004), (0.9, 0.6), g, 'silt')
    if i in (0, 3): scar(g, (0.15 if i == 0 else -0.3, -s * 0.2, z + 0.004), (0, 0, 1), 0.06, i)
    return g

def tier(g, x0, x1, y, z0, z1, rf=0.0, ra=0.0, rs=0.0, mats=('enamel',), n=3, roof=None, seed=0):
    """Plated deckhouse with raked faces. rf, ra, rs: how far the front, back and sides lean in at the top."""
    k_ = 0; X = lambda t, top: (x0 + (ra if top else 0)) * (1 - t) + (x1 - (rf if top else 0)) * t
    box((x1 - x0 - rf - ra, 2 * (y - rs) - 0.02, z1 - z0 - 0.02), ((x0 + ra + x1 - rf) / 2, 0, (z0 + z1) / 2), M.ink, g, bevel=0)
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        for s in (-1, 1): q = [(X(t0, 0), s * y, z0), (X(t1, 0), s * y, z0), (X(t1, 1), s * (y - rs), z1), (X(t0, 1), s * (y - rs), z1)]; q = q if s < 0 else [q[1], q[0], q[3], q[2]]; quad_plate(g, *q, mats[(i + (s > 0)) % len(mats)], seed=seed + i * 2 + s, rivets=0.12)
    for i in range(2):
        a, b = -y + i * y, i * y; quad_plate(g, (x1, a, z0), (x1, b, z0), (x1 - rf, b * (y - rs) / y, z1), (x1 - rf, a * (y - rs) / y, z1), mats[i % len(mats)], seed=seed + 20 + i, rivets=0.12); quad_plate(g, (x0, b, z0), (x0, a, z0), (x0 + ra, a * (y - rs) / y, z1), (x0 + ra, b * (y - rs) / y, z1), mats[(i + 1) % len(mats)], seed=seed + 30 + i, rivets=0.12)
    if roof:
        c = len(roof); a, b = x0 + ra - 0.05, x1 - rf + 0.05
        for i in range(c): quad_plate(g, (a + (b - a) * i / c, -(y - rs) - 0.05, z1), (a + (b - a) * (i + 1) / c, -(y - rs) - 0.05, z1), (a + (b - a) * (i + 1) / c, y - rs + 0.05, z1), (a + (b - a) * i / c, y - rs + 0.05, z1), roof[i], off=0.004 * (i % 2), seed=seed + 40 + i, rivets=0.12)

def landship_hull(h, state='ok'):
    op = state != 'ok'; RNG.seed(41); r = random.Random(8); g = root('keel'); g.parent = h; st = Steel(g); v, f = [], []
    for x, yb, yt, zb, zt in HULL: v += [(x, -yb + 0.03, zb), (x, yb - 0.03, zb), (x, yt - 0.03, zt - 0.02), (x, -yt + 0.03, zt - 0.02)]
    for i in range(len(HULL) - 1): f += [tuple(i * 4 + q for q in (j, (j + 1) % 4, (j + 1) % 4 + 4, j + 4)) for j in range(4)]
    f += [(3, 2, 1, 0), tuple(len(HULL) * 4 - 4 + q for q in range(4))]; rk.bm_fix(mesh(v, f, M.girder2, g))
    # armour belt in two strakes, plates of uneven length, a replaced one here and there
    cuts = [-3.62, -3.22, -2.55, -1.72, -1.05, -0.20, 0.52, 1.30, 1.92, 2.50, 3.05, 3.50, 3.84]
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        A, B = hx(a), hx(b)
        for s in (-1, 1):
            for lo, hi, mm in ((0.0, 0.42, ('old2', 'enamel2', 'old')), (0.42, 1.0, ('enamel', 'old', 'enamel', 'enamel2'))):
                P = lambda x, H, t: (x, s * (H[0] + (H[1] - H[0]) * t), H[2] + (H[3] - H[2]) * t); q = [P(a, A, lo), P(b, B, lo), P(b, B, hi), P(a, A, hi)]; q = q if s < 0 else [q[1], q[0], q[3], q[2]]; m = 'bcobalt' if hi == 1.0 and i in (2, 6, 8) else mm[(i + (s > 0)) % len(mm)]; quad_plate(g, *q, m, 0.030 if hi == 1 else 0.022, seed=i * 3 + s, rivets=0.12, amp=0.014)
    # decks: worn steel with lapped repairs
    dc = [-3.62, -3.20, -2.60, -1.95, -1.30, -0.65, 0.0, 0.62, 1.22, 1.80]
    for i, (a, b) in enumerate(zip(dc, dc[1:])):
        ya, yb, za, zb = hx(a)[1], hx(b)[1], hx(a)[3], hx(b)[3]
        for j in range(3): u0, u1 = -1 + j * 2 / 3, -1 + (j + 1) * 2 / 3; m = 'bcobalt' if i == 1 else ('old2' if j == 1 else r.choice(('enamel2', 'old', 'old2', 'steel'))); quad_plate(g, (a, ya * u0, za), (b, yb * u0, zb), (b, yb * u1, zb), (a, ya * u1, za), m, off=r.uniform(0, 0.010), seed=i * 4 + j, rivets=0.14, amp=0.010)
    for s in (-1, 1): st.bent([(x, s * (hx(x)[1] + 0.012), hx(x)[3] + 0.03) for x in np.linspace(-3.60, 1.9, 12)], 0.05, 0.06, 'enamel2')       # waterway bar
    # raked prow: five V-strakes swept back from the ridge, the last ones striped
    cen = [2.18, 2.62, 2.98, 3.26, 3.52, 3.80]; zc = [1.80, 1.83, 1.84, 1.83, 1.80, 1.76]; edge = [1.72, 2.12, 2.52, 2.90, 3.28, 3.76]
    for i, m in enumerate(('bcobalt', 'enamel', 'enamel2', 'enamel', 'old')):
        E0, E1 = hx(edge[i]), hx(edge[i + 1])
        for s in (-1, 1): q = [(cen[i], 0, zc[i]), (cen[i + 1], 0, zc[i + 1]), (edge[i + 1], s * E1[1], E1[3]), (edge[i], s * E0[1], E0[3])]; q = q if s > 0 else [q[3], q[2], q[1], q[0]]; quad_plate(g, *q, m, 0.030, off=0.006 * (i % 2), seed=60 + i * 2 + s, rivets=0.11, amp=0.014, beads=i % 2 == 0)
    for s in (-1, 1):                                             # hazard chevrons over the last three strakes, pointing the way she pushes
        def P(u, v, s=s): t = u * 3 + 2; a = min(4, int(t)); f_ = t - a; c, e, z = cen[a] + (cen[a + 1] - cen[a]) * f_, edge[a] + (edge[a + 1] - edge[a]) * f_, zc[a] + (zc[a + 1] - zc[a]) * f_; H = hx(e); return (c + (e - c) * v, s * H[1] * v, z + (H[3] - z) * v)
        drape_stripes(g, P, lambda q: ((q.x + abs(q.y) * 0.85) / 0.50) % 1 < 0.5, 70, 46, 0.052, 0.30, 3 + s)
    st.bent([(c, 0, z + 0.045) for c, z in zip(cen, zc)], 0.10, 0.035, 'gunmetal'); prism([(3.60, 1.84), (3.84, 1.82), (3.92, 1.66), (3.66, 1.00), (3.20, 0.50), (3.05, 0.50), (3.05, 0.74), (3.46, 1.12)], 0.15, (0, 0, 0), M.gunmetal, g, axis='Y', bevel=0.014); bolts([(3.70 - t * 0.10, sd * 0.085, 1.66 - t * 0.17) for t in range(5) for sd in (-1, 1)], M.steel, g, r=0.018, h=0.03, axis='Y', n=6)
    for s in (-1, 1):                                             # splinter board in front of the turret, hawse gear, prow lamps
        a, b = Vector((2.14, 0, 1.80)), Vector((1.66, s * 1.12, 1.58)); q = [a, b, b + Vector((0.03, 0, 0.24)), a + Vector((0.05, 0, 0.22))]; quad_plate(g, *(q if s > 0 else [q[1], q[0], q[3], q[2]]), 'enamel2', 0.022, seed=70 + s, rivets=0.12); [st.bar(a.lerp(b, t) + Vector((0, 0, 0.16)), a.lerp(b, t) + Vector((-0.14, 0, 0.0)), 0.02, 0.03, 'girder2') for t in (0.15, 0.4, 0.65, 0.9)]
        caged_lamp(g, (3.30, s * 0.46, 1.78), (0, 16, s * 14), 0.065); torus(0.07, 0.020, (3.12, s * 0.66, 1.30), M.gunmetal, g, 'Y', n=16, seg=6, rot=(0, 0, -s * 30)); box((0.12, 0.10, 0.14), (3.06, s * 0.64, 1.36), M.gunmetal, g, bevel=0.010)
        for xx in (2.48, 2.64): cyl(0.040, 0.13, (xx, s * 0.78, 1.70), M.gunmetal, g, n=14, bevel=0.006)
        chain((2.56, s * 0.30, 1.80), (3.10, s * 0.28, 1.80), g, 0.0, 0.012, 0.075); cable([(2.50, s * 0.80, 1.70), (2.1, s * 0.98, 1.66), (1.7, s * 1.08, 1.62), (1.35, s * 1.10, 1.62)], 0.016, M.gunmetal, g)
    port(2.86, -0.02, 1.875, 0.12, M.enamel2, g, rot=90); [stencil('FORECLOSURE', 0.17, (-0.30, s * 1.232, 1.27), M.amark, g, rot=(97.5, 0, 0 if s < 0 else 180), bold=0.004) for s in (-1, 1)]
    for i, m in enumerate(('old2', 'enamel', 'bcobalt', 'enamel', 'enamel2')):      # transom: plates, name and port of registry
        y0, y1 = 1 - i * 0.4, 1 - (i + 1) * 0.4; quad_plate(g, (-3.62, 0.78 * y0, 0.86), (-3.62, 0.78 * y1, 0.86), (-3.62, 0.90 * y1, 1.42), (-3.62, 0.90 * y0, 1.42), m, 0.026, seed=120 + i, rivets=0.12)
    stencil('FORECLOSURE', 0.185, (-3.668, 0, 1.24), M.amark, g, rot=(90, 0, -90), bold=0.005); stencil('CORDON 4', 0.12, (-3.668, 0, 1.03), M.amark, g, rot=(90, 0, -90), bold=0.003); [cyl(0.045, 0.05, (-3.65, y, 0.80), M.gunmetal, g, 'X', n=14, bevel=0.004) for y in (-0.5, 0.5)]
    stain((3.0, 0.2, 1.90), (1.2, 0.9), g, 'mud', (0, 4, 20)) if False else None
    for q, nn, rr_ in (((2.72, -0.42, 1.775), (0.1, -0.3, 1), 0.075), ((2.36, 0.50, 1.765), (0, 0.2, 1), 0.055), ((1.64, -1.205, 1.22), (0.1, -1, 0.1), 0.07), ((-0.9, 1.225, 1.26), (0, 1, 0.1), 0.06), ((3.05, 0.60, 1.24), (0.5, 0.85, 0), 0.06), ((-2.9, -1.205, 1.18), (0, -1, 0.1), 0.065)): scar(g, q, nn, rr_, int(q[0] * 10))
    # barbette
    lathe([(1.02, 1.54), (1.02, 1.64), (0.97, 1.67), (0.94, 1.80), (0.90, 1.84), (0.70, 1.84)], M.enamel2, g, (0.50, 0, 0), n=44, cap=False); cyl(0.86, 0.10, (0.50, 0, 1.84), M.ink, g, n=40, bevel=0.005); bolts([(0.50 + 0.995 * math.cos(D(a)), 0.995 * math.sin(D(a)), 1.66) for a in range(0, 360, 12)], M.steel, g, r=0.016, h=0.028, n=6); worn(lambda a, b: 0.80 < math.hypot(a, b) < 0.97 and (math.degrees(math.atan2(b, a)) % 30) < 15, 2.0, 2.0, 'ochre', g, (0.50, 0, 1.850), cell=0.03, keep=0.1)
    # deck edge rails, with canvas dodgers that have mostly blown out
    for s in (-1, 1):
        E = lambda x: (x, s * (hx(x)[1] - 0.04), hx(x)[3] + 0.04); handrail(g, [E(-0.95), E(-0.35)], 0.48, seed=20 + s, toe=False); handrail(g, [E(-3.55), E(-3.20), E(-2.80)], 0.48, seed=24 + s, lost=0.4 if op else 0.1, toe=False); tub(g, (1.50, s * 0.94, 1.60), s * 18, 0.22)
        for xx, sz, m in ((0.98 - 0.0, 0.16, 'enamel2'), (-0.62, 0.20, 'navy')): box((sz * 1.5, 0.14, 0.18), (xx, s * 1.02, 1.68), getattr(M, m), g, bevel=0.008); 
        for q in range(3): meter(g, (-0.30 - q * 0.17, s * 0.83, 1.60), 0 if s < 0 else 180, (0.13, 0.08, 0.20), ('enamel2', 'ochre', 'enamel2')[q], 0)
        conduit(g, [(0.92, s * 1.10, 1.61), (-0.90, s * 1.10, 1.61)], n=2); rungs(g, (0.62, s * (hx(0.62)[0] + 0.08), 0.50), (0.62, s * (hx(0.62)[1] + 0.05), 1.60), 0.22, (1, 0, 0)); box((0.5, 0.05, 0.04), (0.62, s * 1.25, 1.02), M.girder2, g)
    handrail(g, [(-3.58, -0.86, 1.46), (-3.58, 0.86, 1.46)], 0.46, seed=27, toe=False)
    stain((0.1, -1.0, 1.612), (1.0, 0.5), g, 'oil'); stain((-0.6, 0.95, 1.612), (0.9, 0.5), g, 'silt'); st.done(); return g

def landship_tower(h, state='ok'):
    """Stepped bridge tower: deckhouse, chart house, bridge with slit windows, wings, rangefinder, tripod mast and signal yard."""
    op = state != 'ok'; RNG.seed(52); g = root('tower'); g.parent = h; st = Steel(g); ZD, Z1, Z2, Z3 = 1.58, 2.16, 2.70, 3.14
    tier(g, -2.58, -0.66, 0.72, ZD, Z1, 0.10, 0.06, 0.05, ('enamel', 'enamel2', 'old', 'enamel'), 4, ('old2', 'enamel2', 'steel', 'old2'), 10); tier(g, -2.14, -0.86, 0.52, Z1 + 0.03, Z2, 0.10, 0.05, 0.03, ('enamel', 'bcobalt', 'enamel2'), 3, ('old2', 'enamel2'), 20)
    for s in (-1, 1):
        yaw = 0 if s < 0 else 180; door(g, (-1.92, s * 0.745, ZD + 0.02), yaw, 'navy', 0.50, 0.26); door(g, (-1.02, s * 0.53, Z1 + 0.04), yaw, 'navy', 0.46, 0.24)
        for xx in (-1.40, -1.12): slit(g, (xx, s * 0.745, ZD + 0.36), yaw, 0.16, 0.09, pitch=0)
        slit(g, (-1.60, s * 0.535, Z1 + 0.32), yaw, 0.22, 0.08); handrail(g, [(-0.80, s * 0.68, Z1 + 0.03), (-1.5, s * 0.70, Z1 + 0.03), (-2.46, s * 0.70, Z1 + 0.03)], 0.40, seed=s + 3, lost=0.35 if op else 0.05, toe=False); conduit(g, [(-2.3, s * 0.755, ZD + 0.46), (-2.1, s * 0.755, ZD + 0.46)], n=2); rungs(g, (-2.36, s * 0.76, ZD), (-2.36, s * 0.73, Z1 + 0.02), 0.18, (1, 0, 0))
        meter(g, (-1.66, s * 0.77, ZD + 0.02), yaw, (0.14, 0.08, 0.22), 'ochre' if s > 0 else 'enamel2', 0.16)
    stairs(g, (-2.95, -0.38, ZD), (-2.50, -0.38, Z1 + 0.02), 0.22, (0, 1, 0), h=0.36)
    if state != 'wreck' or True:
        # bridge: eight-sided, armoured band, dark slits under a heavy visor
        pl = [(-1.86, -0.50), (-1.06, -0.60), (-0.74, -0.34), (-0.74, 0.34), (-1.06, 0.60), (-1.86, 0.50)]; n = len(pl); zs, zt = Z2 + 0.22, Z2 + 0.33
        prism(pl, 0.42, (0, 0, Z2 + 0.23), M.ink, g, bevel=0); band = [(x * 1.0 + (0.012 if x > -1 else -0.012 if x < -1.8 else 0), y * 1.02) for x, y in pl]
        for i in range(n):
            a, b = band[i], band[(i + 1) % n]; quad_plate(g, (*a, Z2 + 0.01), (*b, Z2 + 0.01), (*b, zs), (*a, zs), ('enamel', 'enamel', 'bcobalt', 'enamel', 'enamel2', 'enamel2')[i], 0.028, seed=80 + i, rivets=0.11); R = basis((*a, 0), (*b, 0)); L = math.dist(a, b); c = Vector(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (zs + zt) / 2)); box((L * 0.98, 0.012, zt - zs), tuple(c), M.glass, g, deg(R), bevel=0)
            for q in range(max(1, int(L / 0.17)) + 1): p = Vector((*a, 0)).lerp(Vector((*b, 0)), q / max(1, int(L / 0.17))); st.bar((p.x, p.y, zs - 0.01), (p.x, p.y, zt + 0.05), 0.026, 0.026, 'enamel2')
            quad_plate(g, (*a, zt), (*b, zt), (*b, Z3), (*a, Z3), 'enamel2', 0.024, seed=90 + i, rivets=0.11)
        roof = [(-1.94, -0.56), (-1.04, -0.68), (-0.64, -0.38), (-0.64, 0.38), (-1.04, 0.68), (-1.94, 0.56)]; dent(tag(prism(roof, 0.030, (0, 0, Z3 + 0.02), M.enamel, g, bevel=0.008), tint=0.5), 0.008, 2.0, 4); [quad_plate(g, *[(x, y, Z3 + 0.030) for x, y in q], m, 0.016, off=0.003 * i, seed=99 + i, rivets=0.11) for i, (q, m) in enumerate((([(-1.93, -0.55), (-1.46, -0.61), (-1.46, 0.61), (-1.93, 0.55)], 'enamel'), ([(-1.47, -0.61), (-1.04, -0.665), (-1.04, 0.665), (-1.47, 0.61)], 'bcobalt'), ([(-1.05, -0.665), (-0.65, -0.375), (-0.65, 0.375), (-1.05, 0.665)], 'enamel')))]; stain((-1.72, -0.12, Z3 + 0.052), (0.6, 0.7), g, 'soot'); port(-1.72, -0.26, Z3 + 0.045, 0.11, M.enamel2, g, rot=30); lathe([(0.045, 0), (0.045, 0.12), (0.075, 0.13), (0.07, 0.17), (0.001, 0.19)], M.old2, g, (-1.76, 0.02, Z3 + 0.045), n=14); scar(g, (-0.92, -0.34, Z3 + 0.052), (0, 0, 1), 0.055, 12); [rod([(x, y, Z3 + 0.04), (x, y, Z3 + 0.20)], 0.008, M.steel, g) for x, y in ((-0.70, -0.36), (-0.70, 0.36), (-1.04, 0.64), (-1.04, -0.64))]; rod([(-1.04, -0.64, Z3 + 0.20), (-0.70, -0.36, Z3 + 0.20), (-0.70, 0.36, Z3 + 0.20), (-1.04, 0.64, Z3 + 0.20)], 0.008, M.steel, g); st.bent([(x, y, Z3 - 0.005) for x, y in roof + roof[:1]], 0.05, 0.03, 'gunmetal')
        for s in (-1, 1):                                          # wings with searchlight and rail
            for q in range(3): st.add('steel', ((0.20, 0.44, 0.012), (-1.52 + q * 0.21, s * 0.82, Z2 + 0.02), (0, 0, 0)))
            st.bar((-1.6, s * 0.6, Z2), (-1.6, s * 1.02, Z2), 0.03, 0.05, 'girder2'); st.bar((-1.04, s * 0.6, Z2), (-1.04, s * 1.02, Z2), 0.03, 0.05, 'girder2'); st.bar((-1.3, s * 0.54, Z1 + 0.2), (-1.3, s * 1.0, Z2), 0.03, 0.03, 'girder2'); handrail(g, [(-1.62, s * 0.60, Z2 + 0.03), (-1.62, s * 1.03, Z2 + 0.03), (-1.02, s * 1.03, Z2 + 0.03), (-1.02, s * 0.66, Z2 + 0.03)], 0.36, seed=33 + s, toe=True, lost=0.3 if op else 0); caged_lamp(g, (-1.02, s * 0.94, Z2 + 0.42), (0, 10, s * 8), 0.085)
            quad_plate(g, *([(-1.60, s * 1.045, Z2 + 0.05), (-1.04, s * 1.045, Z2 + 0.05), (-1.04, s * 1.045, Z2 + 0.27), (-1.60, s * 1.045, Z2 + 0.27)] if s < 0 else [(-1.04, s * 1.045, Z2 + 0.05), (-1.60, s * 1.045, Z2 + 0.05), (-1.60, s * 1.045, Z2 + 0.27), (-1.04, s * 1.045, Z2 + 0.27)]), 'bcobalt', 0.012, seed=35, rivets=0.11)
        # director with stereoscopic rangefinder, voice pipes, aerial loop
        cyl(0.15, 0.12, (-1.18, 0, Z3 + 0.10), M.gunmetal, g, n=20, bevel=0.008); b_ = root('rf'); b_.parent = g; b_.location = (-1.18, 0, Z3 + 0.22); b_.rotation_euler = (0, 0, D(16)); box((0.26, 0.30, 0.16), (0, 0, 0), M.enamel2, b_, bevel=0.010, taper=(0.85, 0.9)); cyl(0.050, 1.02, (0.04, 0, 0.02), M.enamel, b_, 'Y', n=16, bevel=0.008); [(cyl(0.062, 0.12, (0.04, s * 0.46, 0.02), M.gunmetal, b_, 'Y', n=16, bevel=0.008), box((0.02, 0.07, 0.05), (0.10, s * 0.46, 0.02), M.glass, b_, bevel=0)) for s in (-1, 1)]
        box((0.30, 0.22, 0.10), (-1.62, 0.26, Z3 + 0.09), M.old2, g, bevel=0.008); grille(-1.62, 0.26, 0.22, 0.14, Z3 + 0.145, g, n=6)
    # tripod mast, yard, halyards with a hoist of dirty signal flags, crow's nest
    top = Vector((-2.04, 0, 4.18)); tilt = about((-1.96, 0, 2.8), 38, 20, 0) if op else Matrix.Identity(4); tp = lambda p: tuple(tilt @ Vector(p)); msts = [((-1.98, 0, Z2), tuple(top), 0.044), ((-1.56, 0.36, Z2 + 0.40), (-2.0, 0.02, 3.84), 0.026), ((-1.56, -0.36, Z2 + 0.40), (-2.0, -0.02, 3.84), 0.026)]
    for a, b, rr in msts[:1 if op else 3]: rod([tp(a), tp(b)], rr, M.girder, g)
    rod([tp((-2.00, -0.74, 3.80)), tp((-2.00, 0.74, 3.80))], 0.024, M.enamel2, g); rod([tp((-2.00, -0.40, 4.02)), tp((-2.00, 0.40, 4.02))], 0.016, M.enamel2, g); rod([tp((-2.02, 0, 4.02)), tp((-2.28, 0, 4.10))], 0.018, M.girder2, g); [rod([tp((-2.0, s * 0.66, 3.80)), tp((-2.02, 0, 4.06))], 0.005, M.gunmetal, g) for s in (-1, 1)]; lathe([(0.13, 0), (0.15, 0.01), (0.15, 0.15), (0.135, 0.15), (0.13, 0.02)], M.enamel2, g, tp((-2.0, 0, 3.30)), rot=(38, 20, 0) if op else (0, 0, 0), n=18); whip(tp((-2.02, 0.05, 4.1)), 0.30, g)
    if not op:
        box((0.05, 0.10, 0.05), (-2.0, 0, 4.21), alamp(), g, bevel=0.004)
        for s in (-1, 1): rod([(-2.0, s * 0.68, 3.80), (-2.02, s * 0.60, 2.75)], 0.006, M.rope, g)
        for q, (s, z, m) in enumerate(((-1, 3.66, 'bcobalt'), (-1, 3.46, 'enamel'), (-1, 3.26, 'hazard2'), (1, 3.64, 'enamel'), (1, 3.44, 'navy'))): flag(g, (-2.01, s * (0.68 - (3.80 - z) * 0.08), z), 0.26, 0.16, m, q + 3, m, 0.0, 0.25)
        flag(g, (-2.22, 0, 3.90), 0.82, 0.44, 'bcobalt', 1, droop=0.44)
    else: ropes(g, tp((-2.0, 0.3, 3.80)), (-2.6, 1.3, 1.6), 2, 0.1, 0.006, 0.2)
    # funnels, aft deck, boats
    for s, hh in ((-1, 0.86), (1, 0.98)):
        o = root('fun'); o.parent = g; o.location = (-2.92, s * 0.30, 1.54); o.rotation_euler = (0, D(-13), 0); lathe([(0.21, 0), (0.21, 0.08), (0.165, 0.11), (0.155, hh), (0.175, hh + 0.01), (0.175, hh + 0.06), (0.135, hh + 0.06), (0.135, hh - 0.3)], M.old2, o, n=26); cyl(0.135, 0.01, (0, 0, hh - 0.10), M.gap, o, bevel=0, n=22); lathe([(0.161, hh * 0.55), (0.159, hh * 0.76)], M.bcobalt, o, n=26, cap=False); lathe([(0.1605, hh * 0.80), (0.1565, hh)], M.ink, o, n=26, cap=False); [st.bent([tuple(o.matrix_basis @ Vector((0.0 + 0.16 * math.cos(D(a)), 0.16 * math.sin(D(a)), hh * 0.9))), (-2.92 + 0.45 * math.cos(D(a)), s * 0.30 + 0.45 * math.sin(D(a)), 1.58)], 0.008, 0.008, 'steel') for a in (90 * s, 200)]; lathe([(0.05, 0), (0.05, hh + 0.02), (0.035, hh + 0.02)], M.oxide, o, (0.20, 0, 0), n=10)
    stain((-3.15, 0.05, 1.585), (1.1, 1.5), g, 'soot', (0, -3, 0)); grille(-3.36, 0.0, 0.22, 0.56, 1.53, g, n=7); tub(g, (-3.18, -0.72, 1.53), 180, 0.20); drum(g, (-3.28, 0.66, 1.72), 0.10, 0.30, 'Y'); box_ammo((0.30, 0.18, 0.14), (-2.72, 0.95, 1.58), g, M.gtarp, 4)
    a = davit(g, (-2.44, -1.00, 1.58), -1, 0.74, 0.22); b = davit(g, (-1.42, -1.00, 1.58), -1, 0.74, 0.22)
    if not op: boat(g, (-1.93, -1.16, 1.90), 1.36, 0.40, 0.20); [rod([q, (q[0], q[1], 2.12)], 0.009, M.rope, g) for q in (a, b)]
    else: boat(g, (-2.0, -1.24, 1.30), 1.30, 0.38, 0.20, 8, False).rotation_euler = (D(-58), D(16), D(6)); rod([b, (b[0] - 0.1, b[1] - 0.05, 1.5)], 0.009, M.rope, g)
    a = davit(g, (-2.44, 1.00, 1.58), 1, 0.74, 0.22); b = davit(g, (-1.42, 1.00, 1.58), 1, 0.74, 0.22); hose([a, (a[0] + 0.02, a[1] + 0.05, 1.7), (a[0] + 0.1, a[1] + 0.06, 1.2), (a[0] - 0.05, a[1] + 0.05, 0.98)], 0.009, M.rope, g); hose([b, (b[0], b[1] + 0.02, 1.9), (b[0] - 0.06, b[1] + 0.05, 1.45)], 0.009, M.rope, g); roll((-2.2, 1.02, 1.67), (-1.65, 1.03, 1.67), 0.075, g, M.gtarp); rope_coil((-1.25, 1.00, 1.60), 0.11, g, M.gunmetal, r=0.013)
    if not op: worker((-1.46, -0.80, Z2 + 0.03), g, -20, 'navy', 'navy', 'rail'); worker((-0.48, 0.98, 1.60), g, 200); worker((-3.18, -0.60, 1.55), g, 170, pose='work') if False else None
    st.done(); return g

def landship_turret(t):
    """Main battery: slab-sided mounting, three tubes in canvas boots, missile cells let into the roof aft. Origin on the mount plane."""
    RNG.seed(63); g = root('gunhouse'); g.parent = t; st = Steel(g); H = 0.50; pl = [(0.90, -0.50), (0.90, 0.50), (0.46, 0.84), (-0.62, 0.84), (-1.04, 0.56), (-1.04, -0.56), (-0.62, -0.84), (0.46, -0.84)]; tp = [(x * 0.86 - (0.06 if x > 0.8 else 0), y * 0.88) for x, y in pl]
    cyl(0.84, 0.06, (0, 0, 0.0), M.gunmetal, g, n=44, bevel=0.006); prism([(x * 0.96, y * 0.96) for x, y in pl], H - 0.04, (0, 0, H / 2 + 0.01), M.ink, g, bevel=0, top=0.87)
    for i in range(8): a, b = pl[i], pl[(i + 1) % 8]; c, d = tp[(i + 1) % 8], tp[i]; m = ('enamel2', 'enamel', 'enamel', 'old', 'enamel2', 'old', 'enamel', 'enamel')[i]; quad_plate(g, (*a, 0.03), (*b, 0.03), (*c, H), (*d, H), m, 0.034, seed=i, rivets=0.12, beads=True)
    roof = [(0.0, 0.74), (0.385, 0.74), (0.714, 0.44)]; quad_plate(g, (-0.88, -0.50, H), (-0.52, -0.74, H), (-0.52, 0.74, H), (-0.88, 0.50, H), 'old2', 0.02, seed=11); quad_plate(g, (-0.54, -0.74, H), (0.02, -0.74, H), (0.02, 0.74, H), (-0.54, 0.74, H), 'enamel2', 0.02, seed=12); quad_plate(g, (0.0, -0.74, H), (0.40, -0.74, H), (0.40, 0.74, H), (0.0, 0.74, H), 'enamel', 0.024, seed=13); quad_plate(g, (0.39, -0.73, H), (0.715, -0.44, H), (0.715, 0.44, H), (0.39, 0.73, H), 'bcobalt', 0.022, seed=14)
    quad_plate(g, (-0.02, -0.30, H + 0.02), (0.40, -0.30, H + 0.02), (0.40, 0.30, H + 0.02), (-0.02, 0.30, H + 0.02), 'bcobalt', 0.016, seed=15, rivets=0.10)
    for s in (-1, 1):                                              # cheeks: spaced slabs, one cobalt; rangefinder ears; pots; grab rails
        q = [(0.98, s * 0.46, 0.05), (0.50, s * 0.90, 0.05), (0.43, s * 0.82, 0.46), (0.80, s * 0.46, 0.46)]; quad_plate(g, *(q if s > 0 else [q[1], q[0], q[3], q[2]]), 'bcobalt' if s < 0 else 'enamel', 0.034, off=0.06, seed=20 + s, rivets=0.10); q = [(0.36, s * 0.90, 0.05), (-0.52, s * 0.90, 0.05), (-0.50, s * 0.82, 0.44), (0.32, s * 0.82, 0.44)]; quad_plate(g, *(q if s > 0 else [q[1], q[0], q[3], q[2]]), 'enamel' if s < 0 else 'enamel2', 0.030, off=0.05, seed=22 + s, rivets=0.11)
        st.add('steel', *[((0.03, 0.08, 0.03), (x, s * 0.86, z), (0, 0, 0)) for x in (-0.4, 0.24) for z in (0.14, 0.34)]); box((0.20, 0.16, 0.15), (-0.80, s * 0.82, 0.32), M.gunmetal, g, bevel=0.010); box((0.02, 0.10, 0.07), (-0.69, s * 0.84, 0.33), M.glass, g, bevel=0)
        for i in range(4): cyl(0.028, 0.14, (0.30 - i * 0.08, s * 0.955, 0.40), M.gunmetal, g, rot=(s * -55, 30, 0), n=12, bevel=0.004)
        rungs(g, (-0.20, s * 0.95, 0.02), (-0.20, s * 0.90, 0.46), 0.18, (1, 0, 0)) if s > 0 else conduit(g, [(-0.5, -0.93, 0.40), (0.1, -0.93, 0.40)], n=2)
        # missile cells: an armoured box each side, 3 x 2 lids; two have fired
        box((0.76, 0.50, 0.14), (-0.465, s * 0.472, H + 0.09), M.gunmetal, g, bevel=0.010); stain((-0.46, s * 0.47, H + 0.165), (0.9, 0.7), g, 'soot')
        for i in range(3):
            for j in range(2):
                cx, cy = -0.70 + i * 0.235, s * (0.36 + j * 0.225)
                if (s, i, j) in ((1, 0, 1), (-1, 2, 0)): cyl(0.082, 0.02, (cx, cy, H + 0.165), M.gap, g, n=18, bevel=0); torus(0.085, 0.012, (cx, cy, H + 0.17), M.oxide, g, n=18, seg=5); plate((0.20, 0.19, 0.022), (cx - 0.14, cy, H + 0.24), M.enamel2, g, (0, -74, 0), 0.004); continue
                tag(box((0.205, 0.195, 0.032), (cx, cy, H + 0.175), getattr(M, 'bcobalt' if (i + j) % 3 == 0 else ('enamel', 'old')[j]), g, (RNG.uniform(-1, 1), RNG.uniform(-1, 1), 0), bevel=0.008), tint=RNG.uniform(0.4, 0.6)); st.add('gunmetal', ((0.03, 0.15, 0.03), (cx - 0.095, cy, H + 0.19), (0, 0, 0)), ((0.02, 0.17, 0.02), (cx + 0.088, cy, H + 0.19), (0, 0, 0))); torus(0.066, 0.008, (cx, cy, H + 0.192), M.gunmetal, g, n=18, seg=5)
    lathe([(0.19, 0), (0.19, 0.09), (0.165, 0.12), (0.15, 0.12)], M.enamel2, g, (0.20, 0.50, H + 0.02), n=28); port(0.20, 0.50, H + 0.14, 0.135, M.enamel, g, rot=170); [periscope(0.20 + 0.178 * math.cos(D(a)), 0.50 + 0.178 * math.sin(D(a)), H + 0.10, g, a) for a in range(-80, 81, 40)]; port(0.20, -0.48, H + 0.03, 0.13, M.old, g, rot=-160)
    box((0.15, 0.14, 0.12), (0.52, -0.30, H + 0.09), M.gunmetal, g, bevel=0.010, taper=(0.8, 0.9)); box((0.012, 0.10, 0.06), (0.592, -0.30, H + 0.10), alamp(), g, bevel=0.002); caged_lamp(g, (0.56, 0.30, H + 0.12), (0, 6, 0), 0.055); stencil('9', 0.26, (0.18, 0.0, H + 0.043), M.mark, g, rot=(0, 0, -90), bold=0.006); lathe([(0.06, 0), (0.06, 0.04), (0.085, 0.05), (0.08, 0.08), (0.001, 0.09)], M.old2, g, (-0.02, 0.0, H + 0.02), n=18) if False else None
    tags(g, (-0.06, -0.60, H + 0.03), n=2, seed=3)
    # bustle: rack of spares, grey tarp, whips
    for z in (0.06, 0.20, 0.34): st.bent([(-1.02, -0.50, z), (-1.30, -0.46, z), (-1.30, 0.46, z), (-1.02, 0.50, z)], 0.014, 0.014, 'steel')
    for y in (-0.46, -0.15, 0.15, 0.46): st.bar((-1.30, y, 0.05), (-1.30, y, 0.34), 0.014, 0.014, 'steel'); st.bar((-1.02, y, 0.06), (-1.30, y, 0.06), 0.02, 0.014, 'steel')
    tarp((0.28, 0.44, 0.20), (-1.16, 0.20, 0.08), g, M.gtarp, seed=5); box_ammo((0.18, 0.30, 0.18), (-1.16, -0.24, 0.08), g, M.navy, 2); roll((-1.16, -0.42, 0.34), (-1.16, 0.10, 0.36), 0.062, g, M.gtarp); whip((-0.84, 0.46, H), 0.80, g); whip((-0.84, -0.44, H), 0.55, g, lean=-14)
    for q, nn, rr in (((0.70, 0.08, H + 0.028), (0, 0, 1), 0.05), ((0.06, -0.955, 0.24), (0, -1, 0.1), 0.055), ((0.22, 0.965, 0.26), (0, 1, 0.1), 0.05)): scar(g, q, nn, rr, int(rr * 999))
    # three tubes
    mz = []
    for y, L in ((-0.33, 2.62), (0.0, 2.76), (0.33, 2.62)):
        box((0.22, 0.26, 0.32), (0.90, y, 0.245), M.gunmetal, g, bevel=0.012, taper=(0.75, 0.94)); dent(lathe([(0.115, -0.02), (0.125, 0.03), (0.100, 0.06), (0.112, 0.10), (0.088, 0.13), (0.094, 0.17), (0.076, 0.20)], M.gtarp, g, (0.98, y, 0.24), 'X', n=22), 0.010, 8, 1); k0 = L - 2.62
        for m, prof in (('gunmetal', [(0.078, 0.15), (0.078, 0.52), (0.064, 0.55), (0.060, 1.02)]), ('bcobalt' if y == 0 else 'enamel2', [(0.068, 0.62), (0.068, 0.80)]), ('steel', [(0.052, 1.00), (0.047, 1.50 + k0)]), ('gunmetal', [(0.054, 1.44 + k0), (0.072, 1.46 + k0), (0.072, 1.50 + k0), (0.054, 1.51 + k0), (0.054, 1.54 + k0), (0.072, 1.55 + k0), (0.072, 1.59 + k0), (0.054, 1.60 + k0), (0.066, 1.61 + k0), (0.066, 1.64 + k0), (0.040, 1.64 + k0), (0.040, 1.56 + k0)])): lathe(prof, getattr(M, m), g, (0.98, y, 0.24), 'X', n=22)
        cyl(0.041, 0.01, (L - 0.005, y, 0.24), M.gap, g, 'X', bevel=0); cyl(0.026, 0.44, (1.22, y, 0.325), M.gunmetal, g, 'X', n=12, bevel=0.004); mz.append([round(L, 3), y, 0.24])
    cyl(0.014, 0.40, (1.14, -0.50, 0.30), M.gunmetal, g, 'X', n=8); st.done(); return mz

def paint_of(o): return o.data.materials[0].name if o.data.materials else ''
PLATED = tuple('g_' + n for n in ('enamel', 'enamel2', 'old', 'old2', 'bcobalt', 'navy', 'hazard2', 'amark', 'mark'))
def plated(objs): return [o for o in objs if paint_of(o).replace('_t', '') in PLATED]
def middle(o): lo, hi = span(o); return (lo + hi) / 2
FFIRES = [[2.42, -0.40, 1.72], [-1.20, -0.10, 2.95], [-0.45, 0.92, 1.62], [-2.95, -0.62, 1.62], [2.05, -1.66, 0.98]]
FSPOTS = [((2.42, -0.40, 1.70), 0.85), ((-1.10, -0.15, 2.95), 0.75), ((-0.45, 0.92, 1.55), 0.65), ((-2.95, -0.62, 1.55), 0.75), ((1.9, -1.66, 0.95), 0.85), ((1.1, -1.18, 1.2), 0.5), ((-2.3, 1.62, 1.0), 0.6)]

def dead_pod(g, i, worse=0.0):
    """A track unit knocked out: thrown over on its outer side, roof burst, track shed along the ground."""
    x, y = PODS[i]; s = 1 if y > 0 else -1; e = 1 if x > 0 else -1; r = random.Random(i + 40); kids = cube_parts(g); shift(kids, about((0, -s * 0.3, 0.1), -s * (7 + 5 * worse), e * (3.5 + 3 * worse), s * 3, (-e * 0.12, -s * 0.02, -0.10 - 0.05 * worse)))
    for o in plated(kids):
        lo, hi = span(o); q = r.random()
        if max(hi - lo) < 0.3: continue
        if q < 0.15 + 0.12 * worse: bpy.data.objects.remove(o)
        elif q < 0.5: shift([o], about((lo + hi) / 2, r.uniform(-20, 20), r.uniform(-16, 16), r.uniform(-14, 14), (r.uniform(-0.05, 0.05), r.uniform(-0.05, 0.05), r.uniform(0, 0.08))))
    crumple([o for o in cube_parts(g) if not o.get('stain')], 0.038, 1.2, i); tear(g, (e * 0.15, s * 0.02, 0.98), 0.36, i + 3, hot=(0.4 if worse else 1.0) if i == 1 else 0); tear(g, (-e * 0.75, -s * 0.15, 0.98), 0.22, i + 9); strip(cube_parts(g), i, 0.35, 0.2)
    P = [Vector((e * 0.75, s * 0.52, 0.03)), Vector((e * 0.45, s * 0.76, 0.03)), Vector((-e * 0.15, s * 0.86, 0.03)), Vector((-e * 0.85, s * 0.74, 0.04)), Vector((-e * 1.45, s * 0.88, 0.03))]; C = [Vector(q) for q in smooth([tuple(q) for q in P], 9)]; A, B, acc = [], [], 0.0
    for a, b in zip(C, C[1:]):
        acc += (b - a).length
        if acc > 0.125: acc = 0; R = basis(a, b) @ Matrix.Rotation(D(r.uniform(-7, 7)), 3, 'X'); A.append(((0.112, 0.38, 0.028), tuple(b), R)); B.append(((0.028, 0.36, 0.042), tuple(b + Vector((0, 0, 0.028))), R))
    many(A, M.dark, g, bevel=0.004); many(B, M.steel, g); scatter(g, 1.2, 16, 70 + i, size=0.09, hole=0.75, squash=0.62, centre=(-e * 0.45, 0))

def ruin_foreclosure(h, state):
    """Parts are baked to the ship's own space first, so holes, fires and scorching all speak one set of coordinates."""
    wreck_ = state == 'wreck'; settle(h); R_ = {c.name.split('.')[0]: c for c in h.children}
    for c in h.children: solidify_curves(c)
    for i in range(4):
        g = R_['pod%d' % i]
        if wreck_: dead_pod(g, i, 1.0); s = 1 if PODS[i][1] > 0 else -1; g.matrix_basis = Matrix.Translation((PODS[i][0] + (0.35, 0.15, -0.1, 0.05)[i], PODS[i][1] + s * (0.30, 0.22, 0.12, 0.28)[i], -0.03)) @ Matrix.Rotation(D((14, -9, 5, -12)[i]), 4, 'Z')
        elif i == 1: dead_pod(g, i)
        elif i == 2: tear(g, (-0.3, 0.05, 1.0), 0.30, 12); crumple(plated(cube_parts(g)), 0.02, 1.4, 5)
        else: crumple(plated(cube_parts(g)), 0.012, 1.4, i)
        bake_into(g)
    k_, t = R_['keel'], R_['tower']; bake_into(k_); bake_into(t); high = [o for o in cube_parts(t) if middle(o).z > 2.58 and middle(o).x > -2.6]; fun = [o for o in cube_parts(t) if middle(o).z > 1.64 and -3.5 < middle(o).x < -2.6 and 0.05 < middle(o).y < 0.55]
    if not wreck_:
        shift(high, about((-1.3, 0.1, 2.68), -6, 7, 9, (0.04, 0.02, -0.12))); crumple(plated(high), 0.040, 1.6, 3); shift(fun, about((-2.92, 0.35, 1.66), -58, 8, 10, (0.05, 0.08, 0.02))); r = random.Random(5); [bpy.data.objects.remove(o) for o in plated(high) if abs(middle(o).y) > 0.85]; high = [o for o in cube_parts(t) if middle(o).z > 2.5 and middle(o).x > -2.6]
        for o in plated(high):
            if r.random() < 0.28: c = middle(o); shift([o], about(c, r.uniform(-28, 28), r.uniform(-28, 28), r.uniform(-18, 18), ((c.x + 1.3) * 0.16, c.y * 0.20, r.uniform(-0.10, 0.06))))
        tear(t, (-0.92, -0.24, 3.02), 0.40, 4, hot=1.1); tear(t, (-1.62, 0.34, 3.14), 0.26, 7); tear(t, (-1.45, -0.72, 2.0), 0.24, 8)
        for q, R, sd, hot in (((2.42, -0.40, 1.74), 0.40, 3, 1.2), ((-0.45, 0.95, 1.58), 0.30, 5, 0), ((-2.95, -0.62, 1.52), 0.32, 6, 1.0), ((1.1, -1.18, 1.22), 0.24, 9, 0), ((3.15, 0.44, 1.60), 0.24, 10, 0), ((-2.2, -1.19, 1.25), 0.20, 11, 0)): tear(k_, q, R, sd, hot=hot)
        crumple(plated(cube_parts(k_)), 0.020, 1.3, 2); shift([o for o in cube_parts(k_) if paint_of(o) in ('g_hazard2', 'g_amark') and middle(o).x > 2], Matrix.Translation((0, 0, 0.022))); strip(cube_parts(k_) + cube_parts(t), 4, 0.22, 0.2); shift(cube_parts(k_) + cube_parts(t), about((0.5, 0, 1.6), 1.6, 1.4, 0, (0, 0, -0.03)))
        scatter(h, 3.2, 34, 8, size=0.10, hole=0.72, squash=0.62)
    else:
        tear(t, (-1.3, -0.1, 2.5), 0.62, 4); shift([o for o in cube_parts(t) if middle(o).z > 2.2 and middle(o).x > -2.6], about((-1.4, -0.5, 2.16), 64, 5, 14, (0.05, -0.30, -0.42))); shift(fun, about((-2.92, 0.35, 1.66), -72, 8, 24, (0.0, 0.1, -0.1))); tear(t, (-1.9, 0.3, 1.9), 0.42, 8)
        tear(k_, (2.0, 0.15, 1.2), 0.86, 5, hot=0.35); bow = [o for o in cube_parts(k_) if o.type == 'MESH' and middle(o).x > 1.9 and span(o)[0].x > 1.2]; shift(bow, about((1.95, 0, 0.6), -9, 13, -15, (0.26, -0.12, -0.10)))
        for q, R, sd, hot in (((0.5, 0.0, 1.78), 0.60, 6, 0.4), ((-0.5, -1.0, 1.4), 0.46, 7, 0), ((-2.95, 0.5, 1.45), 0.46, 9, 0), ((-1.9, -1.15, 1.2), 0.36, 11, 0)): tear(k_, q, R, sd, hot=hot)
        al = cube_parts(k_) + cube_parts(t); strip(al, 4, 0.40, 0.2); al = cube_parts(k_) + cube_parts(t); crumple(al, 0.075, 0.9, 2); shift(al, about((0, 0, 0.6), 5, -2, 0, (0, 0, -0.34))); scatter(h, 4.1, 90, 8, size=0.15, hole=0.45, squash=0.66)

def build_foreclosure(state='ok'):
    was = parade(); h = root('landship'); landship_hull(h, state); [pod(h, i, state) for i in range(4)]; landship_tower(h, state); t = root('turret'); mz = landship_turret(t); calm()
    if state != 'ok': ruin_foreclosure(h, state)
    if state == 'wreck':                                          # the gunhouse was lifted off its ring and lies against the port side
        settle(t); solidify_curves(t); tear(t, (-0.3, 0.1, 0.5), 0.42, 4); tear(t, (0.3, -0.85, 0.3), 0.26, 5); strip(cube_parts(t), 9, 0.4, 0.2); gun = [o for o in cube_parts(t) if middle(o).x > 1.0]; shift([o for o in gun if middle(o).y > 0.2], about((1.0, 0.33, 0.24), 0, 9, 7)); shift([o for o in gun if abs(middle(o).y) < 0.1], about((1.0, 0, 0.24), 0, -7, -3)); crumple(cube_parts(t), 0.045, 1.0, 6); t.parent = h; t.matrix_basis = Matrix.Translation((0.15, -2.72, 0.12)) @ Matrix.Rotation(D(-24), 4, 'Z') @ Matrix.Rotation(D(11), 4, 'X') @ Matrix.Rotation(D(6), 4, 'Y'); bake_into(t)
    if state != 'ok': darken_lamps(); burn_mats(0.26, FSPOTS) if state == 'broken' else burn_mats(0.78)
    grit.LOW.update(was); return h, t, mz

ALL32 = [i * 11.25 for i in range(32)]
def export_foreclosure(what=('hull', 'turret', 'broken', 'wreck'), samples=32):
    """Seven columns by five rows: the ship reaches nine units on screen with her mast up, and this keeps 64 px a unit inside a 4096 px sheet."""
    bk.UP = 0.81; U = f'{UNITS}/foreclosure'; fresh(samples); h, t, mz = build_foreclosure('ok'); settle(h); settle(t); t.location = (0, 0, MOUNT[2]); H, T = cube_parts(h), cube_parts(t)
    X, lo, hi = extent(H, ALL32); need = max(2 * X, hi - lo) + 0.06; ppu = min(64.0, math.floor(585 / need * 10) / 10); n = math.ceil(need * ppu); cell = n / ppu; lift = round((lo + hi) / 2, 3); tx, tlo, thi = extent(T, ALL32); tl = (tlo + thi) / 2; tneed = max(2 * tx, thi - tlo) + 0.06; tcell = math.ceil(tneed * 16) / 16; tppu = 64
    mast = cyl(0.80, 0.50, (MOUNT[0], 0, MOUNT[2] + 0.26), M.ink, h, n=24); mast['proxy'] = True; sx, slo, shi = extent(H + [mast], ALL32, True); scell = math.ceil((max(2 * sx, shi - slo) + 0.3) * 2) / 2; sl = round((slo + shi) / 2, 3); bpy.data.objects.remove(mast)
    print(f'FIT foreclosure hull x {X:.2f} y {lo:.2f}..{hi:.2f} cell {cell:.3f} ppu {ppu} | turret {tneed:.2f} cell {tcell:.3f} ppu {tppu:.1f} | shadow cell {scell} lift {sl}')
    RC, RL = 11.5, 0.2
    meta = dict(id='foreclosure', ppu=ppu, headings=32, cols=8, hull=dict(cell=round(cell, 4), lift=lift, cols=7), shadow=dict(cell=scell, lift=sl, cols=8), turret=dict(cell=round(tcell, 4), cols=8, lift=round(tl - MOUNT[2] * k.K, 3)), mount=list(MOUNT), muzzles=mz, muzzles2=[list(q) for q in LIDS], lamps=[[3.34, 0.46, 1.78], [3.34, -0.46, 1.78], [2.92, 1.94, 1.13], [2.92, -1.94, 1.13], [-0.98, 0.94, 3.12], [-0.98, -0.94, 3.12]], exhausts=[[-3.12, 0.30, 2.52], [-3.10, -0.30, 2.40]], broken=dict(cell=round(cell, 4), lift=lift, cols=7, fires=FFIRES), wreck=dict(cell=RC, lift=RL))
    if 'hull' in what:
        for o in T: o.hide_render = True
        k.save_png(cells(h, ALL32, cell, lift, 7, ppu=ppu, warn='foreclosure'), U + '_hull.png'); p = cyl(0.80, 0.50, (MOUNT[0], 0, MOUNT[2] + 0.26), M.ink, h, n=24)        # a drum stands in for the gunhouse, whose own heading the sheet cannot know
        k.save_png(cells(h, ALL32, scell, sl, 8, True, warn='foreclosure'), U + '_shadow.png'); bpy.data.objects.remove(p)
        for o in T: o.hide_render = False
    if 'turret' in what:
        for o in H: o.hide_render = True
        k.save_png(cells(t, ALL32, tcell, tl, 8, ppu=tppu, warn='foreclosure turret'), U + '_turret.png')
    if 'broken' in what: fresh(samples); h, t, mz = build_foreclosure('broken'); settle(h); [setattr(o, 'hide_render', True) for o in cube_parts(t)]; print('FIT broken', extent(cube_parts(h), ALL32)); k.save_png(cells(h, ALL32, cell, lift, 7, ppu=ppu, warn='foreclosure broken'), U + '_hull_broken.png')
    if 'wreck' in what: fresh(samples); h, t, mz = build_foreclosure('wreck'); settle(h); print('FIT wreck', extent(cube_parts(h), [0], True)); a = flat(h, RC, RL); k.save_png(k.bleed(scorch(a, RC, RL, 4.3, 6, 0.78, 1.35)), U + '_wreck.png')
    json.dump(meta, open(U + '.json', 'w'), indent=1); print('JSON foreclosure')

# ================================================================ command line
if __name__ == '__main__':
    a = k.args(); mode, who = a[0], a[1]; t0 = time.time()
    if mode == 'look':
        what = a[2] if len(a) > 2 else 'ok'; angles = [float(x) for x in a[3].split(',')] if len(a) > 3 else [0]; ppu = int(a[4]) if len(a) > 4 else 110; os.makedirs(WORK, exist_ok=True); fresh(24)
        if who == 'marrow':
            bk.UP = 0.76
            if what == 'wheel': h = root('w'); w = root('ww'); w.parent = h; w.location = WHEEL; marrow_wheel(w); settle(h); look(h, f'{WORK}/look_wheel.png', 6, 6, WHEEL[2] * 0.7, angles, ppu, len(angles), centre=(WHEEL[0] if angles[0] == 0 else -WHEEL[0], 0))
            else: h, w = build_marrow(what); settle(h); print('PARTS', len(cube_parts(h))); c = [float(x) for x in a[5].split(',')] if len(a) > 5 else (0, 0.75, 18.4, 11.2); look(h, f'{WORK}/look_marrow_{what}{"_crop" if len(a) > 5 else ""}.png', c[2], c[3], c[1], angles, ppu, centre=(c[0], 0))
        else:
            h, t, mz = build_foreclosure(what); settle(h); settle(t); t.parent = h; t.matrix_basis = about((0, 0, 0), 0, 0, 12, MOUNT) if what != 'wreck' else t.matrix_basis; [setattr(o, 'hide_render', what == 'broken' and len(a) > 5) for o in cube_parts(t)]; print('PARTS', len(cube_parts(h))); c = [float(x) for x in a[5].split(',')] if len(a) > 5 else (0, 0.75, 9.6, 8.8); look(h, f'{WORK}/look_foreclosure_{what}{"_crop" if len(a) > 5 else ""}.png', c[2], c[3], c[1], angles, ppu, min(3, len(angles)), centre=(c[0], 0))
    if mode == 'export': what = a[2].split(',') if len(a) > 2 else None; f = globals()['export_' + who]; f(what) if what else f()
    print('TIME', mode, who, round(time.time() - t0, 1))
