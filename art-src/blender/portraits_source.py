"""Cuts the parts we need out of Blender Studio's CC0 "Human Base Meshes" bundle into the small portraits_src.blend.
Run once:  blender -b --python art-src/blender/portraits_source.py -- <path to human_base_meshes_bundle.blend>

Everything is stored in head space: origin between the eyes, metres, +x = the person's left, -y = forward, +z = up.
'head' and 'torso' carry the male shape as position and the female shape as the 'female' attribute, so portraits_face can blend them freely."""
import bpy, sys, os, numpy as np
from mathutils import Vector

SRC = sys.argv[sys.argv.index('--') + 1]; HERE = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True)
want = ['GEO-body_male_realistic', 'GEO-body_female_realistic', 'GEO-head_animation_realistic.sclera.L', 'GEO-head_animation_realistic.iris.L', 'Hand  - Realistic']
with bpy.data.libraries.load(SRC) as (a, b): b.objects = [n for n in a.objects if any(n == w or n.startswith(w + '.eye') for w in want)]
for o in b.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update(); out = []

def evaluated(o, level):
    for m in o.modifiers:
        if m.type == 'MULTIRES': m.levels = m.render_levels = level
    bpy.context.view_layer.update(); d = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(d); me = bpy.data.meshes.new_from_object(e, depsgraph=d); me.transform(o.matrix_world); return me

def arrays(me):
    n = len(me.vertices); v = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', v); q = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', q)
    s = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', s); return v.reshape(-1, 3), q, np.append(s, len(q))

def match(A, F, seed):
    """Both bodies were modelled on one topology but stored in a different order. Walk the two meshes together from one shared half-edge."""
    def half(q, s):
        d = {}
        for f in range(len(s) - 1):
            vs = q[s[f]:s[f + 1]].tolist()
            for i, u in enumerate(vs): d[(u, vs[(i + 1) % len(vs)])] = (f, i)
        return d
    (_, qa, sa), (_, qf, sf) = A, F; ha, hf = half(qa, sa), half(qf, sf); m = -np.ones(len(A[0]), np.int64); stack = [seed]; done = set()
    while stack:
        (u, v), (x, y) = stack.pop(); a = ha.get((u, v)); b = hf.get((x, y))
        if a is None or b is None or a[0] in done: continue
        done.add(a[0]); va = qa[sa[a[0]]:sa[a[0] + 1]].tolist(); vb = qf[sf[b[0]]:sf[b[0] + 1]].tolist(); n = len(va); assert n == len(vb); va = va[a[1]:] + va[:a[1]]; vb = vb[b[1]:] + vb[:b[1]]
        for i in range(n):
            assert m[va[i]] in (-1, vb[i]); m[va[i]] = vb[i]; stack.append(((va[(i + 1) % n], va[i]), (vb[(i + 1) % n], vb[i])))
    print('matched', (m >= 0).mean(), len(done)); return m

M, W = (bpy.data.objects[f'GEO-body_{s}_realistic'] for s in ('male', 'female')); mids = []
for o in (M, W): e = [c.matrix_world.translation for c in o.children if '.eye' in c.name]; mids.append(np.array((e[0] + e[1]) / 2, np.float32))
# seed: the base cage has one long run of identical indices on the face; take an edge there
bm, bf = arrays(M.data), arrays(W.data); same = [f for f in range(len(bm[2]) - 1) if np.array_equal(bm[1][bm[2][f]:bm[2][f + 1]], bf[1][bf[2][f]:bf[2][f + 1]])]; nose = min(same, key=lambda f: np.linalg.norm(bm[0][bm[1][bm[2][f]]] - (mids[0] - np.array(M.matrix_world.translation) + [0.01, -0.03, -0.03]))); i, j = (int(x) for x in bm[1][bm[2][nose]:bm[2][nose] + 2]); match(bm, bf, ((i, j), (i, j)))
for lev, tag, low in ((3, 'head', -0.24), (2, 'torso', -0.95)):
    A, F = arrays(evaluated(M, lev)), arrays(evaluated(W, lev))
    def first(X):                                         # the first subdivided segment on the way from base vertex i to j
        v, q, s = X; nb = set()
        for k in np.flatnonzero(q == i): f = np.searchsorted(s, k, 'right') - 1; fs = q[s[f]:s[f + 1]].tolist(); p = fs.index(i); nb |= {fs[p - 1], fs[(p + 1) % len(fs)]}
        d = v[j] - v[i]; return max(nb, key=lambda n: np.dot(v[n] - v[i], d) / np.linalg.norm(v[n] - v[i]))
    m = match(A, F, ((i, first(A)), (i, first(F)))); va = A[0] - mids[0]; vf = F[0][m] - mids[1]; q = A[1].reshape(-1, 4); ok = (va[:, 2] > low) & (m >= 0); q = q[ok[q].all(1)]
    used = np.unique(q); idx = -np.ones(len(va), np.int32); idx[used] = np.arange(len(used)); me = bpy.data.meshes.new(tag); me.from_pydata(va[used], [], idx[q]); me.update()
    at = me.attributes.new('female', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', vf[used].ravel()); o = bpy.data.objects.new(tag, me); out.append(o); print(tag, len(used), len(q))
scl = bpy.data.objects['GEO-head_animation_realistic.sclera.L']; c = scl.matrix_world.translation.copy()
for n, t in ((scl.name, 'eye_shell'), ('GEO-head_animation_realistic.iris.L', 'eye_iris')):
    o = bpy.data.objects[n]; me = o.data.copy(); me.transform(o.matrix_world); me.transform(__import__('mathutils').Matrix.Translation(-c)); p = bpy.data.objects.new(t, me); out.append(p); print(t, len(me.vertices), [round(x, 4) for x in Vector(me.vertices[0].co)])
h = bpy.data.objects['Hand  - Realistic']; me = evaluated(h, 1); me.transform(__import__('mathutils').Matrix.Translation(-h.matrix_world.translation)); p = bpy.data.objects.new('hand', me); out.append(p)
for o in out: o.data.materials.clear()
bpy.data.libraries.write(os.path.join(HERE, 'portraits_src.blend'), set(out), compress=True)
