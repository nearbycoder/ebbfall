"""The cast of the story stills: CC0 bodies, posed on a small skeleton, in clothes that are cut from the body's own shape and then simulated until they hang.

    blender -b --python-exit-code 1 --python art-src/blender/story_people.py -- [names... | all] [--look]

Each figure is stored in .work/film/lib/p_<name>.blend like any other model (one unit = two metres, feet at 0, facing +X). --look also renders a turnaround to
.work/film/people_<name>.png. Work happens in metres with the body facing -Y and is turned and halved at the end.
"""
import sys, os, math, json, time, random; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, numpy as np
from mathutils import Vector, Matrix, Euler, kdtree, noise as mn
import ebbkit as k, rigs_kit as rk, gritkit as gk, story_lib as L
SRC = os.path.join(k.ROOT, '.work/humans/bundle/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend'); R = math.radians
J = dict(hips=((0, .02, .92), (0, .03, 1.06)), spine=((0, .03, 1.06), (0, .05, 1.22)), chest=((0, .05, 1.22), (0, .045, 1.40)), neck=((0, .045, 1.40), (0, .01, 1.49)), head=((0, .01, 1.49), (0, 0, 1.68)), clav=((.02, .02, 1.385), (.165, .045, 1.345)), arm=((.175, .045, 1.335), (.288, .048, 1.085)), fore=((.288, .048, 1.085), (.372, -.040, .872)), hand=((.372, -.040, .872), (.405, -.070, .805)), fing=((.405, -.070, .805), (.428, -.095, .72)), thumb=((.365, -.075, .845), (.375, -.125, .80)),
         thigh=((.092, .015, .88), (.150, .012, .475)), shin=((.150, .012, .475), (.175, .060, .085)), foot=((.175, .060, .085), (.215, -.07, .025)))
PAR = dict(spine='hips', chest='spine', neck='chest', head='neck', clav='chest', arm='clav', fore='arm', hand='fore', fing='hand', thumb='hand', thigh='hips', shin='thigh', foot='shin')
SIDED = {'clav', 'arm', 'fore', 'hand', 'fing', 'thumb', 'thigh', 'shin', 'foot'}

def lap(v, e, it, w=.5, keep=None):
    a, b = e.T; n = len(v); deg = np.maximum(np.bincount(a, minlength=n) + np.bincount(b, minlength=n), 1)
    for _ in range(it): m = np.stack([(np.bincount(a, v[b, i], n) + np.bincount(b, v[a, i], n)) / deg for i in range(3)], 1); v = v + (m - v) * (w if keep is None else w * (1 - keep)[:, None])
    return v
def arr(me, what='vertices', f='co', n=3, t=np.float32): a = np.empty(len(getattr(me, what)) * n, t); getattr(me, what).foreach_get(f, a); return a.reshape(-1, n) if n > 1 else a
def obj(name, me): o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def active(*os_):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in os_]; bpy.context.view_layer.objects.active = os_[-1]

class Figure:
    def __init__(s, sex='m', height=1.0, wide=1.0, head=1.0):
        s.k = height; n = f"GEO-body_{dict(m='male', f='female')[sex]}_realistic"
        with bpy.data.libraries.load(SRC) as (a, b): b.objects = [n]
        o = b.objects[0]; bpy.context.scene.collection.objects.link(o); o.location = (0, 0, 0); s.f = (1, 1, 1) if sex == 'm' else (.955, .97, .972); bpy.context.view_layer.update()
        for m in o.modifiers: m.levels = m.render_levels = 1 if m.type == 'MULTIRES' else 0
        dg = bpy.context.evaluated_depsgraph_get(); fine = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); o.modifiers.clear(); s.low = obj('low', o.data.copy()); s.fine = obj('fine', fine); bpy.data.objects.remove(o)
        for q in (s.low, s.fine):
            v = arr(q.data)
            if wide != 1: t = np.clip((1.42 - v[:, 2]) / .1, 0, 1); v[:, :2] *= (1 + (wide - 1) * t)[:, None]
            if head != 1: t = np.clip((v[:, 2] - 1.40) / .08, 0, 1)[:, None]; c = np.array([0, .01, 1.43]); v = v + (v - c) * (head - 1) * t
            q.data.vertices.foreach_set('co', v.astype(np.float32).ravel()); q.data.materials.clear()
        ad = bpy.data.armatures.new('rig'); s.rig = obj('rig', ad); active(s.rig); bpy.ops.object.mode_set(mode='EDIT'); E = ad.edit_bones
        for b, (p, q) in J.items():
            for sd in ((1, -1) if b in SIDED else (0,)):
                e = E.new(b + {1: '.L', -1: '.R', 0: ''}[sd]); fx = lambda c: Vector((c[0] * s.f[0] * (sd or 1) * (wide if b in ('arm', 'fore', 'clav', 'hand', 'fing', 'thumb') else 1), c[1] * s.f[1], c[2] * s.f[2])); e.head, e.tail = fx(p), fx(q)
        for e in E:
            b, _, sd = e.name.partition('.'); p = PAR.get(b)
            if p: e.parent = E.get(p + '.' + sd) or E.get(p)
        bpy.ops.object.mode_set(mode='OBJECT')
        active(s.low, s.rig); bpy.ops.object.parent_set(type='ARMATURE_AUTO')
        s.rest = {b.name: b.matrix_local.copy() for b in ad.bones}; s.v = arr(s.low.data); s.e = arr(s.low.data, 'edges', 'vertices', 2, np.int32); s.n = arr(s.low.data, 'vertices', 'normal'); W = np.zeros((len(s.v), len(s.low.vertex_groups)), np.float32)
        for i, vt in enumerate(s.low.data.vertices):
            for g in vt.groups: W[i, g.group] = g.weight
        s.W = W / np.maximum(W.sum(1, keepdims=True), 1e-6); s.names = [g.name for g in s.low.vertex_groups]; s.dom = np.array(s.names)[s.W.argmax(1)]; s.tree = kdtree.KDTree(len(s.v)); [s.tree.insert(p, i) for i, p in enumerate(s.v)]; s.tree.balance(); s.parts = []; s.bind(s.fine, s.near(arr(s.fine.data))); a = s.fine.modifiers.new('a', 'ARMATURE'); a.object = s.rig
    def near(s, v):
        W = np.zeros((len(v), len(s.names)), np.float32)
        for i, p in enumerate(v):
            t = 0
            for _, j, d in s.tree.find_n(p, 4): w = 1 / (d + .003); W[i] += s.W[j] * w; t += w
            W[i] /= t
        return W
    def bind(s, o, W):
        """Fresh vertex groups from a weight table. Copied meshes drag their old groups along, so clear those first."""
        o.vertex_groups.clear(); G = [o.vertex_groups.new(name=q) for q in s.names]
        for j, g in enumerate(G):
            col = np.round(W[:, j], 2)
            for val in np.unique(col):
                if val > 0.01: g.add(np.flatnonzero(col == val).tolist(), float(val), 'REPLACE')
    def pose(s, P, f0=1, f1=34):
        """P: bone -> (forward, out, twist) in degrees, each about the joint. Names without a side apply to both."""
        s.rig.rotation_mode = 'QUATERNION'
        for b in s.rig.pose.bones:
            n, _, sd = b.name.partition('.'); a = P.get(b.name, P.get(n)); b.rotation_mode = 'QUATERNION'; g = {'L': 1, 'R': -1}.get(sd, 1); b.rotation_quaternion = (1, 0, 0, 0); b.keyframe_insert('rotation_quaternion', frame=f0)
            if a: M = Matrix.Rotation(R(-a[0]), 3, 'X') @ Matrix.Rotation(R(-a[1] * g), 3, 'Y') @ Matrix.Rotation(R(a[2] * g), 3, 'Z'); B = s.rest[b.name].to_3x3(); b.rotation_quaternion = (B.inverted() @ M @ B).to_quaternion()
            b.keyframe_insert('rotation_quaternion', frame=f1)
    def mat(s, bone): return s.rig.pose.bones[bone].matrix @ s.rest[bone].inverted()
    # ---- cutting
    def volume(s, keep, loose, relax=20, bulk=None):
        """Closed lump of the body where keep is true, inflated by loose metres (array or number), muscles ironed out."""
        v = lap(s.v.astype(float), s.e, relax, .5); n = lap(s.n.astype(float), s.e, 12, .5); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6); v = v + n * (np.broadcast_to(loose, len(v))[:, None]); v = bulk(v, s.v) if bulk else v; me = s.low.data.copy(); me.vertices.foreach_set('co', v.astype(np.float32).ravel()); bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.flatnonzero(~keep)], context='VERTS')
        loops = [e for e in bm.edges if e.is_boundary]; bmesh.ops.holes_fill(bm, edges=loops, sides=0); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.vertex_colors; return obj('vol', me)
    def skirt(s, z1, z0, r1, r0, cy=.015, n=40, wav=0.0):
        v = []; m = 14
        for i in range(m): t = i / (m - 1); z = z1 + (z0 - z1) * t; a = np.linspace(0, 2 * np.pi, n, endpoint=False); q = t ** .85; rx, ry = r1[0] + (r0[0] - r1[0]) * q, r1[1] + (r0[1] - r1[1]) * q; w = 1 + wav * t * np.sin(a * 7 + 1); v.append(np.stack([np.cos(a) * rx * w, cy + np.sin(a) * ry * w, np.full(n, z)], 1))
        v = np.concatenate(v); f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)] + [tuple(reversed(range(n))), tuple(range((m - 1) * n, m * n))]; me = bpy.data.meshes.new('sk'); me.from_pydata(v.tolist(), [], f); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return obj('sk', me)
    def garment(s, vols, voxel, open_, mat, pin, frames=72, wind=None, name='coat', weights=None, mass=.4, bend=2.0, tension=20, thick=.004, sim=True, grow=0.0, relax=2, cols=(), damp=3, sub=1, smooth=4):
        active(*vols); bpy.ops.object.join() if len(vols) > 1 else None; o = bpy.context.object; m = o.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = voxel; dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); bpy.data.objects.remove(o); me.vertex_colors; me.materials.clear(); e = arr(me, 'edges', 'vertices', 2, np.int32); v = lap(arr(me).astype(float), e, smooth, .5); me.vertices.foreach_set('co', v.astype(np.float32).ravel()); me.update()
        c = arr(me, 'polygons', 'center'); n = arr(me, 'polygons', 'normal'); kill = open_(c, n); bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.flatnonzero(kill)], context='FACES'); bm.verts.ensure_lookup_table()
        seen = set(); big = []
        for q in bm.verts:            # keep the largest piece: remeshing leaves crumbs
            if q in seen: continue
            st, comp = [q], []; seen.add(q)
            while st:
                x = st.pop(); comp.append(x)
                for ed in x.link_edges: y = ed.other_vert(x); (seen.add(y), st.append(y)) if y not in seen else None
            big.append(comp)
        big.sort(key=len); bmesh.ops.delete(bm, geom=[x for c_ in big if len(c_) < .12 * len(big[-1]) for x in c_], context='VERTS'); bm.to_mesh(me); bm.free(); o = obj(name, me); v = arr(me); W = s.near(v)
        if weights: W = weights(v, W, s.names)
        s.bind(o, W)
        a = o.modifiers.new('a', 'ARMATURE'); a.object = s.rig; p = np.round(pin(v), 2); g = o.vertex_groups.new(name='pin'); [g.add(np.flatnonzero(p == q).tolist(), float(q), 'REPLACE') for q in np.unique(p) if q > .01]; s.parts.append(o); o['thick'] = thick; o['sub'] = sub
        if sim:
            m = o.modifiers.new('cloth', 'CLOTH'); st, cc = m.settings, m.collision_settings; st.quality = 6; st.mass = mass; st.tension_stiffness = st.compression_stiffness = tension; st.shear_stiffness = tension * .35; st.bending_stiffness = bend; st.tension_damping = st.compression_damping = 5; st.air_damping = damp * .5; st.vertex_group_mass = 'pin'; st.pin_stiffness = 1; st.shrink_min = -grow; cc.distance_min = .006; cc.collision_quality = 3; cc.use_self_collision = False
            m.point_cache.frame_start, m.point_cache.frame_end = 1, frames; s.frames = max(getattr(s, 'frames', 1), frames)
        o.data.materials.append(mat); return o
    def collide(s, o, t=.008): m = o.modifiers.new('c', 'COLLISION'); o.collision.thickness_outer = t; o.collision.thickness_inner = .03; o.collision.cloth_friction = 14; o.collision.damping = .5
    # ---- tailoring, all in the rest pose
    def wrist(s, v, at=.93): return s._along(v, 'fore', at)
    def _along(s, v, bone, at, inner=.27): p, q = (np.array(x) * np.array(s.f) for x in J[bone]); a = np.abs(v[:, 0]); u = np.stack([a, v[:, 1], v[:, 2]], 1); d = q - p; return (((u - p) @ d) / (d @ d) > at) & (a > inner * s.f[0])
    def armpart(s): return np.isin(s.dom, [b + x for b in ('arm', 'fore', 'hand', 'fing', 'thumb') for x in ('.L', '.R')])
    def coat(s, mat, loose=.030, hem=.50, flare=(.32, .28), hood=False, collar=True, vent=True, front=True, relax=26, hoodout=.044, slack=.05, **kw):
        kz = s.f[2]; s.hem = hem; arm = s.armpart(); v = s.v; neck = 1.47 * kz if not hood else 9; keep = np.where(arm, ~s.wrist(v, .97), (v[:, 2] > .86 * kz) & (v[:, 2] < neck)); lo = np.full(len(v), loose); up = v[:, 2] > 1.43 * kz; lo[up & ~arm] = hoodout if hood else loose * .9; lo[arm] = loose * .85
        def bulk(p, q):
            w = np.clip((q[:, 2] - .95) / .15, 0, 1) * np.clip((1.25 - q[:, 2]) / .15, 0, 1) * ~arm; p = p.copy(); p[:, 0] *= 1 + .12 * w; p[:, 1] -= .012 * w
            if hood: h = np.clip((q[:, 2] - 1.45 * kz) / .05, 0, 1); p[:, 1] += h * .020; p[:, 0] *= 1 + .06 * h; p[:, 2] += .020 * np.clip((q[:, 2] - 1.6 * kz) / .05, 0, 1); p = np.where((q[:, 1:2] < -.10) & (h[:, None] > 0), np.stack([p[:, 0], np.maximum(p[:, 1], -.165), p[:, 2]], 1), p)
            return p
        vols = [s.volume(keep, lo, relax, bulk)]; wr = .965
        if hem < .85: vols.append(s.skirt(1.02 * kz, hem * kz, (.185 * s.f[0] + loose, .132 + loose), flare))
        def open_(c, n):
            o = (c[:, 2] < hem * kz + .014) & (np.abs(c[:, 0]) < .32) & (n[:, 2] < -.5) if hem < .85 else (c[:, 2] < .875 * kz) & (n[:, 2] < -.5) & (np.abs(c[:, 0]) < .28); o |= s.wrist(c, wr - .05) & (np.abs(n[:, 2]) + np.abs(n[:, 1]) > .3) & s.wrist(c, wr - .012)
            if hood: a = np.hypot(c[:, 0] / .078, (c[:, 2] - 1.553 * kz) / .100); o |= (a < 1) & (c[:, 1] < -.03)
            else: o |= (c[:, 2] > neck - .006) & (n[:, 2] > .4)
            if front and hem < .85: o |= (np.abs(c[:, 0]) < .009) & (c[:, 1] < 0) & (c[:, 2] < .78 * kz)
            if vent and hem < .7: o |= (np.abs(c[:, 0]) < .009) & (c[:, 1] > 0) & (c[:, 2] < .72 * kz)
            return o
        def wt(v, W, names):
            t = np.clip((.95 * kz - v[:, 2]) / .15, 0, 1) * ~(np.abs(v[:, 0]) > .30); i = names.index('hips'); H = np.zeros_like(W); H[:, i] = .55
            for sd, nm in ((1, 'thigh.L'), (-1, 'thigh.R')): H[:, names.index(nm)] = .45 * np.clip(.5 + sd * v[:, 0] / .16, 0, 1)
            return W * (1 - t)[:, None] + H * t[:, None]
        def pin(v): z = v[:, 2] / kz; p = np.where(z > 1.40, .55, 0) + np.where((z > 1.36) & (z <= 1.40) & (np.abs(v[:, 0]) < .17), .3, 0); p = np.where(z > 1.48, .62 if hood else .9, p); a = np.abs(v[:, 0]) / s.f[0]; sl = (a > .20 + np.clip(1.25 - z, 0, 1) * .25) & (z > .84) & (z < 1.36); p = np.where(sl, np.where(s._along(v, 'fore', .70), .85, .50), p); return p
        return s.garment(vols, .0135, open_, mat, pin, weights=wt, grow=slack, smooth=14, bend=kw.pop('bend', 8.0), mass=.5, **kw)
    def trousers(s, mat, loose=.016, cuff=.10, **kw):
        kz = s.f[2]; leg = ~s.armpart(); v = s.v; keep = leg & (v[:, 2] < 1.04 * kz) & (v[:, 2] > cuff); lo = loose * (1 + .5 * np.clip((.5 - v[:, 2]) / .3, 0, 1)); open_ = lambda c, n: ((c[:, 2] > 1.04 * kz - .012) & (n[:, 2] > .3)) | ((c[:, 2] < cuff + .010 + loose * .3) & (n[:, 2] < -.4)); pin = lambda v: np.where(v[:, 2] > .97 * kz, 1.0, .10) + np.where(v[:, 2] < cuff + .05, .3, 0); return s.garment([s.volume(keep, lo, 12)], .0125, open_, mat, pin, grow=kw.pop('grow', .05), name='trousers', **kw)
    def boots(s, mat, top=.24):
        v = s.v; leg = ~s.armpart(); keep = leg & (v[:, 2] < top)
        def bulk(p, q): t = np.clip((.05 - q[:, 2]) / .05, 0, 1); p = p.copy(); p[:, 2] = np.where(q[:, 2] < .03, np.minimum(p[:, 2], -.004), p[:, 2]); return p
        return s.garment([s.volume(keep, .012, 5, bulk)], .0085, lambda c, n: (c[:, 2] > top - .005) & (n[:, 2] > .3), mat, lambda v: np.ones(len(v)), sim=False, name='boots', thick=.004)
    def hat(s, prof, mat, loc=(0, -.015, 0), sx=.80, sy=1.0, tilt=0, n=48, wob=0.0, **kw):
        """Lathe around the skull, pinned to the head. prof: (radius, height) in metres above the ears' line z = 1.56."""
        t = np.linspace(0, 2 * np.pi, n, endpoint=False); v = np.concatenate([np.stack([np.cos(t) * r * sx, np.sin(t) * r * sy, np.full(n, z)], 1) for r, z in prof]); m = len(prof); f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)]; f.append(tuple(range((m - 1) * n, m * n))); me = bpy.data.meshes.new('hat'); v += wob * np.array([mn.noise_vector(Vector(p) * 14) for p in v]); me.from_pydata(v.tolist(), [], f); me.transform(Matrix.Translation((loc[0], loc[1], 1.592 * s.f[2] + loc[2])) @ Matrix.Rotation(R(tilt), 4, 'X')); return s.fix(me, mat, 'head', **kw)
    def fix(s, me, mat, bone, thick=.003, sub=1): o = obj('fix', me); o.data.materials.append(mat); o.vertex_groups.clear(); g = o.vertex_groups.new(name=bone); g.add(list(range(len(me.vertices))), 1.0, 'REPLACE'); a = o.modifiers.new('a', 'ARMATURE'); a.object = s.rig; s.parts.append(o); o['thick'] = thick; o['sub'] = sub; return o
    def patch(s, pick, off, mat, bone='head', rough=0.0, thick=.0, name='patch', seed=1, freq=30):
        """Skin of the body lifted off it: knitted caps, hair, gloves. pick(v) -> bool."""
        v = s.v; p = pick(v); bm = bmesh.new(); bm.from_mesh(s.low.data); bm.verts.ensure_lookup_table(); co = lap(v.astype(float), s.e, 3, .5) + s.n * (np.broadcast_to(off, len(v))[:, None] + rough * np.array([mn.noise(Vector(q) * freq + Vector((seed, 0, 0))) if a else 0 for q, a in zip(v, p)])[:, None]); [setattr(b, 'co', c) for b, c in zip(bm.verts, co)]; bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.flatnonzero(~p)], context='VERTS'); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return s.fix(me, mat, bone, thick)
    def run(s, wind=None, gust=.6, frames=None):
        sc = bpy.context.scene; n = frames or getattr(s, 'frames', 2); sc.frame_start, sc.frame_end = 1, n; s.collide(s.low)
        if wind: bpy.ops.object.effector_add(type='WIND', rotation=Vector(wind).to_track_quat('Z', 'Y').to_euler()); e = bpy.context.object; e.field.strength = Vector(wind).length * 6; e.field.noise = gust * Vector(wind).length * 3; e.field.flow = .3
        for f in range(1, n + 1): sc.frame_set(f)
        bpy.context.view_layer.update(); return s
    def finish(s, name, bare=('head', 'neck', 'hand', 'fing', 'thumb'), skin=0, extra=None, bare_skin=None, eyes=True):
        """Freeze everything, turn to +X, halve to game units, add held things (extra(figure, parent) in final units) and store."""
        dg = bpy.context.evaluated_depsgraph_get(); out = []; T = Matrix.Scale(.5 * s.k, 4) @ Matrix.Rotation(R(90), 4, 'Z'); s.T = T; r = k.root('fig')
        for o in s.parts:
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); me.transform(o.matrix_world); trim(me, o.data, getattr(s, 'hem', 0) + .10) if o.name.startswith('trousers') else None; q = obj('wear', me); q['tint'] = random.Random(len(out)).uniform(.40, .60)
            me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
            if o.get('sub'): m = q.modifiers.new('s', 'SUBSURF'); m.levels = m.render_levels = int(o['sub'])
            if o.get('thick'): m = q.modifiers.new('t', 'SOLIDIFY'); m.thickness = o['thick']; m.offset = 1
            q.matrix_world = T; q.parent = r; out.append(q)
        F = s.fine; names = [g.name for g in F.vertex_groups]; me = bpy.data.meshes.new_from_object(F.evaluated_get(dg), depsgraph=dg); dom = np.array([names[max(v.groups, key=lambda g: g.weight).group] if v.groups else '' for v in F.data.vertices]); bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); ok = np.array([d.partition('.')[0] in bare for d in dom]); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.flatnonzero(~ok)], context='VERTS'); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.materials.clear(); me.materials.append(bare_skin or gk.skin(skin)); q = obj('skin', me); q.matrix_world = T; q.parent = r; q['tint'] = .5
        if eyes:
            for sd in (-1, 1): p = T @ s.mat('head') @ Vector((sd * .0325 * s.f[0], -.121 * s.f[1], 1.574 * s.f[2])); e = gk.ball(.0118 * .5 * s.k, tuple(p), rk.simple('eye', '#1a1512', rough=.12, spec=.8), r, n=12)
        if extra: extra(s, r)
        rk.settle(r); L.write('p_' + name, L.bake({'p_' + name: r}))
    def at(s, bone, p=None): return s.T @ s.mat(bone) @ Vector(p if p is not None else [a * b for a, b in zip(J[bone.partition('.')[0]][1], (s.f[0] * (-1 if bone.endswith('R') else 1), s.f[1], s.f[2]))])

# ---------------------------------------------------------------- cloth and kit
def wool(n, c, grime=.5): return gk.fabric('wl_' + n, c, grime, .12)
def lamp_in(f, r, side='L', drop=.0, size=.036):
    p = f.at('fing.' + side); gk.lantern((p.x, p.y, p.z - .16 * 1.0 - drop), r, r=size)
def pack(f, r, m=None, roll=True):
    p = f.T @ f.mat('chest') @ Vector((0, .20, 1.24)); gk.sack(tuple(p), (.11, .17, .23), r, m or gk.cloth('canvas'), (0, 4, 0), 2, seed=3)
    if roll: q = f.T @ f.mat('chest') @ Vector((0, .19, 1.47)); gk.roll((q.x, q.y - .12, q.z), (q.x, q.y + .12, q.z), .036, r, gk.cloth('brick'))
def trim(me, rest, z):
    """Cut away what the coat hides, so nothing pokes through it."""
    v = arr(rest); bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.flatnonzero(v[:, 2] > z)], context='VERTS') if len(v) == len(bm.verts) else print('trim: other topology', len(v), len(bm.verts)); bm.to_mesh(me); bm.free()
CAST = {}
def cast(f): CAST[f.__name__] = f; return f
OUT = dict(clav=(0, -4, 0), arm=(-3, -12, -8), fore=(3, 4, -32), hand=(0, 0, -24), fing=(36, 0, 0), thumb=(16, 0, 0))          # arms hanging naturally
def stand(**kw): P = dict(OUT); P.update({'thigh.L': (3, -2, 0), 'thigh.R': (-3, 0, 0), 'shin.L': (-5, 0, 0), 'shin.R': (0, 0, 0), 'spine': (2, 0, 2), 'head': (2, 0, 4)}); P.update({a.replace('_', '.'): b for a, b in kw.items()}); return P

@cast
def hood():
    """Hooded long coat, wind from behind, hands low."""
    f = Figure('m', 1.03); f.trousers(wool('dk', '#2E2B28')); f.boots(gk.cloth('black')); f.coat(wool('ol', '#4A4A3C'), hood=True, hem=.40, flare=(.34, .30)); f.pose(stand(head=(6, 0, 6))); f.run((2, -4, .3)); f.finish('hood', extra=lambda s, r: None)
@cast
def cap():
    """Short jacket, flat cap, bedroll on the back, weight on one leg."""
    f = Figure('m', 1.0); f.trousers(wool('br', '#3F362C')); f.boots(gk.cloth('leather')); f.coat(wool('bl', '#3C4448'), hem=.74, flare=(.235, .185), loose=.026); m = wool('cp', '#33302B'); f.hat([(.119, -.010), (.122, .015), (.140, .050), (.135, .080), (.09, .108), (.01, .114)], m, wob=.007, loc=(0, -.006, 0), tilt=-5); f.hat([(.03, -.004), (.100, -.004), (.101, .001)], m, loc=(0, -.088, .004), sx=.74, sy=.72, tilt=14)
    f.pose(stand(thigh_L=(7, 1, 4), shin_L=(-9, 0, 0), spine=(1, -1, 4), head=(0, 0, -14))); f.run((2, -2, 0)); f.finish('cap', skin=2, extra=lambda s, r: pack(s, r))
@cast
def shawl():
    """Old woman in a head shawl and a long skirted coat, bundle held to her chest."""
    f = Figure('f', .95, 1.06); f.trousers(wool('dk', '#2E2B28')); f.boots(gk.cloth('black')); f.coat(wool('pl', '#4B3B40'), hood=True, hem=.24, flare=(.30, .28), hoodout=.034, loose=.028, vent=False, front=False); P = stand(spine=(10, 0, 0), chest=(8, 0, 0), head=(10, 0, 0), arm=(30, -18, 14), fore=(84, 0, 62), hand=(0, 0, 0), fing=(50, 0, 0)); f.pose(P); f.run((2, -3, 0))
    f.finish('shawl', skin=1, extra=lambda s, r: gk.sack(tuple(s.T @ s.mat('chest') @ Vector((0, -.27, 1.14))), (.13, .20, .14), r, gk.cloth('bone'), (0, 0, 10), 1, seed=5))
@cast
def child():
    """Child in a hooded yellow oilskin cut down from a grown-up's."""
    f = Figure('f', .64, 1.05, head=1.24); f.trousers(wool('br', '#3F362C')); f.boots(gk.cloth('black'), .3); f.coat(gk.fabric('wl_ye', '#8A7034', .5, .1, rough=.7), hood=True, hem=.50, flare=(.30, .26), hoodout=.036, loose=.03); f.pose(stand(head=(-8, 0, 8), arm_L=(10, 14, 0))); f.run((2, -3, 0)); f.finish('child', skin=0)
@cast
def lantern():
    """Man holding a lantern up at arm's length to see the water by."""
    f = Figure('m', 1.02); f.trousers(wool('dk', '#2E2B28')); f.boots(gk.cloth('leather')); f.coat(wool('rd', '#553830'), hem=.55, flare=(.28, .24)); m = wool('kn', '#3A4440'); f.patch(lambda v: (v[:, 2] > 1.575 - .25 * (v[:, 1] + .12)) & (v[:, 2] > 1.54), .010, m, rough=.003, thick=.006)
    f.pose(stand(arm_R=(72, 6, 0), fore_R=(34, 0, 0), hand_R=(-20, 0, 0), fing_R=(70, 0, 0), head=(4, 0, -8), spine=(2, 0, -8))); f.run((2, -4, 0)); f.finish('lantern', skin=0, extra=lambda s, r: lamp_in(s, r, 'R', -.02))
@cast
def walker():
    """Mid-stride, sack over one shoulder, head down."""
    f = Figure('m', 1.0); f.trousers(wool('gr', '#45443F')); f.boots(gk.cloth('leather')); f.coat(wool('oc', '#5F5138'), hem=.60, flare=(.27, .23)); f.hat([(.185, -.004), (.182, .004), (.122, .012), (.116, .085), (.095, .110), (.01, .104)], wool('br2', '#4A3D2F'), wob=.008, tilt=6)
    f.pose(stand(thigh_L=(17, -4, 0), shin_L=(-5, 0, 0), foot_L=(4, 0, 0), thigh_R=(-11, -4, 0), shin_R=(-17, 0, 0), foot_R=(-16, 0, 0), spine=(9, 0, 0), chest=(6, 0, 0), head=(8, 0, 0), arm_L=(-18, -18, 0), fore_L=(24, 0, 0), arm_R=(64, -10, 0), fore_R=(112, 0, 20), fing_R=(60, 0, 0))); f.run((1, 4, 0)); f.finish('walker', skin=3, extra=lambda s, r: gk.sack(tuple(s.T @ s.mat('chest') @ Vector((-.15, .20, 1.36))), (.17, .18, .30), r, gk.cloth('canvas'), (0, -18, 0), 2, seed=8))
@cast
def guard():
    """Authority trooper: greatcoat, helmet, long gun slung."""
    f = Figure('m', 1.05); f.trousers(wool('nv', '#2A323B')); f.boots(gk.cloth('black'), .34); f.coat(wool('gc', '#5C625F', .4), hem=.40, flare=(.29, .25), loose=.028); h = gk.M.enamel2; f.hat([(.148, -.034), (.146, -.026), (.134, -.014), (.130, .03), (.116, .080), (.078, .118), (.01, .130)], h, sx=.84, sy=1.0)
    f.pose(stand(arm_R=(2, -12, -8), fore_R=(16, 0, -30), head=(0, 0, 10)))
    def gun(s, r): p = s.T @ s.mat('chest') @ Vector((.10, .155, 1.52)); q = s.T @ s.mat('chest') @ Vector((-.10, .165, .82)); gk.rod([tuple(p), tuple(q)], .008, gk.M.gunmetal, r); gk.rod([tuple(p.lerp(q, .45)), tuple(q)], .017, gk.M.dark, r); gk.rod([tuple(p.lerp(q, .72)), tuple(q + Vector((-.002, 0, -.02)))], .022, gk.M.wood, r)
    f.run((1.5, -3, 0)); f.finish('guard', skin=2, extra=gun)
@cast
def clerk():
    """Toll officer: peaked cap, coat, clipboard in one hand, the other palm out."""
    f = Figure('m', 1.0); f.trousers(wool('nv', '#2A323B')); f.boots(gk.cloth('black'), .34); f.coat(wool('nv2', '#34404F', .4), hem=.46, flare=(.28, .24)); m = wool('gcap', '#5C625F'); f.hat([(.119, -.01), (.120, .035), (.155, .066), (.150, .082), (.07, .104), (.01, .108)], m, tilt=4); f.hat([(.02, 0), (.100, 0), (.102, .003)], gk.cloth('black'), loc=(0, -.090, -.006), sx=.74, sy=.70, tilt=26)
    f.pose(stand(arm_R=(86, 6, 0), fore_R=(14, 0, 0), hand_R=(-70, 0, 0), fing_R=(4, 0, 0), arm_L=(22, -14, 20), fore_L=(82, 0, 30), fing_L=(40, 0, 0), head=(0, 0, -4))); f.run((1.5, -3, 0))
    f.finish('clerk', skin=0, extra=lambda s, r: gk.box((.11, .15, .008), tuple(s.at('fing.L') + Vector((.03, 0, .03))), gk.M.wood, r, rot=(0, -25, 0), bevel=.002))
@cast
def jory():
    """The young driver from behind: jacket, trousers rolled, barefoot, boots hanging from one hand, curls in the wind."""
    f = Figure('f', 1.02); f.trousers(wool('jt', '#3E4036'), cuff=.34, loose=.020); f.coat(wool('jk', '#4A3327', .6), hem=.84, loose=.024, collar=True)
    hair = gk.fabric('hair_jory', '#4A3322', .3, .25); rng = np.random.default_rng(4)
    f.patch(lambda v: (v[:, 2] > 1.49 + .9 * np.maximum(-.03 - v[:, 1], 0)) & ~((v[:, 1] < -.055) & (v[:, 2] < 1.60)) & (v[:, 2] > 1.46), .022, hair, rough=.016, freq=38); f.pose(stand(thigh_L=(5, 4, 0), thigh_R=(-2, 5, 0), shin_L=(-4, 0, 0), arm_R=(2, -17, 0), fore_R=(10, 0, 0), fing_R=(62, 0, 0), arm_L=(6, -12, 0), fore_L=(18, 0, 0), fing_L=(15, 0, 0), head=(-5, 0, 10), spine=(-2, 0, 3))); f.run((3, -2.5, .4))
    def ex(s, r):
        M_ = s.T @ s.mat('head'); P = []
        for i in range(2600):
            th = rng.uniform(0, 6.28); z = rng.uniform(-.06, .135); rr = .093 * math.sqrt(max(0.03, 1 - ((z - .02) / .125) ** 2)); p = Vector((math.cos(th) * rr * .86, .005 + math.sin(th) * rr * 1.05, 1.545 * s.f[2] + z + .01))
            if p.y < -.06 and p.z < 1.60: continue
            d = Vector((math.cos(th), math.sin(th), .5 + rng.uniform(-.6, .6))).normalized(); c = []; a0, rad_, t_ = rng.uniform(0, 6.28), rng.uniform(.005, .011), rng.uniform(1.2, 2.4); u = d.orthogonal().normalized(); w = d.cross(u)
            for q in range(9): tt = q / 8; c.append(M_ @ (p + d * (.012 + tt * rng.uniform(.030, .040)) + (u * math.cos(a0 + tt * t_ * 6.28) + w * math.sin(a0 + tt * t_ * 6.28)) * rad_ + Vector((.012, -.006, -.010)) * tt * tt))
            P.append(c)
        cu = bpy.data.curves.new('curls', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .00085; cu.bevel_resolution = 0
        for c in P: sp = cu.splines.new('POLY'); sp.points.add(len(c) - 1); sp.points.foreach_set('co', np.array([(*q, 1) for q in c], np.float32).ravel())
        o = obj('curls', cu); cu.materials.append(hair); o.parent = r
        gk.rod([tuple(M_ @ Vector((math.cos(a) * .088, .005 + math.sin(a) * .108, 1.600 * s.f[2]))) for a in np.linspace(0, 6.283, 30)], .0032, gk.cloth('leather'), r)
        h = s.at('fing.R')
        for i, dx in enumerate((-.014, .016)): q = h + Vector((dx, (.02, -.016)[i], -.105)); gk.shell([(-.085, .030, .062, .024), (-.06, .022, .056, .024), (-.035, .004, .036, .024), (.03, 0, .030, .025), (.09, -.004, .033, .027), (.095, -.004, .028, .022)], gk.cloth('leather'), r, seed=i).matrix_local = Matrix.Translation(q) @ Matrix.Rotation(R(14 - 30 * i), 4, 'Y') @ Matrix.Rotation(R(20 * i), 4, 'Z')
    f.finish('jory', bare=('head', 'neck', 'hand', 'fing', 'thumb', 'shin', 'foot'), skin=0, extra=ex)
@cast
def lyle():
    """Seated upright at a desk, long coat, hair drawn back, hands on the paper in front of her."""
    f = Figure('f', 1.03); f.trousers(wool('ly', '#20252C', .2)); f.boots(gk.cloth('black')); f.coat(wool('ln', '#2A3A55', .2), hem=.86, loose=.016, slack=.02); hair = gk.fabric('hair_lyle', '#5A554E', .2, .3); f.patch(lambda v: (v[:, 2] > 1.50 + 1.1 * np.maximum(-.02 - v[:, 1], 0)) & (v[:, 2] > 1.455), .008, hair, rough=.002)
    f.pose(dict(OUT, **{'thigh': (84, 3, 0), 'shin': (-84, 0, 0), 'spine': (3, 0, 0), 'arm': (36, -14, -20), 'fore': (44, 0, -95), 'hand': (4, 0, -60), 'fing': (14, 0, 0), 'head': (12, 0, 0)})); f.run(None); f.finish('lyle', skin=2, extra=lambda s, r: gk.ball(.021, tuple(s.T @ s.mat('head') @ Vector((0, .066, 1.552 * s.f[2]))), hair, r, scale=(.8, 1.1, 1)))
@cast
def mechanic():
    """Bare-headed, sleeves and dungarees, a spanner in one hand."""
    f = Figure('f', .99); f.trousers(wool('mt', '#4A4F49'), loose=.02); f.boots(gk.cloth('leather')); f.coat(wool('mj', '#6A5844'), hem=.80, flare=(.23, .18), loose=.02); m = wool('sc', '#6E4234'); f.patch(lambda v: (v[:, 2] > 1.56 - .35 * v[:, 1] - .02) & (v[:, 2] > 1.53), .009, m, rough=.004, thick=.004)
    f.pose(stand(arm_R=(22, -6, 0), fore_R=(52, 0, -20), fing_R=(50, 0, 0), arm_L=(-4, -8, 0), fore_L=(14, 0, -20), head=(-4, 0, 6), thigh_R=(4, 3, 0))); f.run((2, -3, 0)); f.finish('mechanic', skin=3, extra=lambda s, r: gk.rod([tuple(s.at('fing.R') + Vector((-.02, 0, -.03))), tuple(s.at('fing.R') + Vector((.06, 0, .10)))], .006, gk.M.gunmetal, r))

def look(name):
    """Turnaround under a plain low sun."""
    import ebbkit; s = k.reset(48, 4.3, .5); f = f'{L.LIB}/p_{name}.blend'
    with bpy.data.libraries.load(f) as (a, b): b.collections = ['p_' + name]
    c = b.collections[0]
    for i in range(4): e = bpy.data.objects.new('i', None); e.instance_type = 'COLLECTION'; e.instance_collection = c; e.location = (-1.05 + .7 * i, 0, 0); e.rotation_euler = (0, 0, R((-70, 20, 110, 200)[i])); s.collection.objects.link(e)
    cam = s.camera; cam.data.type = 'PERSP'; cam.data.lens = 70; cam.location = (0, -5.6, .75); cam.rotation_euler = (R(86), 0, 0); s.render.resolution_x, s.render.resolution_y = 1400, 600; s.render.film_transparent = False; s.view_settings.view_transform = 'AgX'; s.view_settings.exposure = .4; s.render.filepath = f'{k.ROOT}/.work/film/people_{name}.png'; s.render.image_settings.color_mode = 'RGB'; s.cycles.denoising_use_gpu = True
    for d in bpy.context.preferences.addons['cycles'].preferences.devices: d.use = d.type != 'CPU'
    bpy.ops.mesh.primitive_plane_add(size=40); g = rk.simple('fl', '#8A7A62', rough=1); bpy.context.object.data.materials.append(g); bpy.ops.render.render(write_still=True)
if __name__ == '__main__':
    a = k.args(); ids = list(CAST) if 'all' in a else [x for x in a if x in CAST]
    for i in ids: t = time.time(); k.reset(8); rk.RNG.seed(5); CAST[i](); print('CAST', i, f'{time.time() - t:.0f} s', flush=True)
    if '--look' in a: [look(i) for i in ids]
