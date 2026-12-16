"""How the Authority's machines die. The shared fire lives in rigs_kit.burn (holes, shed tracks, burnt tyres, buckled plate, charred paint); this adds what is particular to
machines made of thin issued panels: some are blown clean off the dark carcass, some hang by a corner, and islands of chalky enamel and cobalt outlive the fire."""
import bpy, math
import rigs_kit as rk
from rigs_kit import M, T, D, RNG, Vector, srgb

def drop(o):
    for c in list(o.children_recursive): bpy.data.objects.remove(c)
    w = bpy.data.objects.get(o.get('rivets', '')); bpy.data.objects.remove(o)
    if w: bpy.data.objects.remove(w)
def peel(r, off=0.13, sprung=0.26, top=0.95):
    """Lose and spring the panels under a root. Each is its own object with its origin on the facet, so it can simply swing, and its rivet heads swing with it."""
    for o in [o for o in r.children_recursive if o.type == 'MESH' and not o.visible_shadow]: bpy.data.objects.remove(o)        # stencils, stains and bands burn off
    for o in [o for o in r.children_recursive if o.type == 'MESH' and o.get('loose') and o.get('rivets')]: drop(o)
    bpy.context.view_layer.update()
    for o in [o for o in r.children_recursive if o.type == 'MESH' and bpy.data.objects.get(o.get('rivets', ''))]:
        d = sorted(o.dimensions); w = bpy.data.objects[o['rivets']]; q = RNG.random()
        if d[0] > 0.14 or not 0.12 < d[2] < top or d[1] < 0.08: continue
        if q < off: drop(o)
        elif q < off + sprung:
            A = o.matrix_basis.copy(); o.rotation_euler = [a + D(RNG.uniform(-8, 8)) for a in o.rotation_euler]; o.location += Vector((RNG.uniform(-.015, .015), RNG.uniform(-.015, .015), RNG.uniform(0.0, .03)))
            bpy.context.view_layer.update(); w.matrix_basis = o.matrix_basis @ A.inverted() @ w.matrix_basis

def survivors():
    """Remember the sound paint before the fire: {material: socket or colour}."""
    out = {}
    for m in bpy.data.materials:
        if m.use_nodes and m.name.startswith(('g_enamel', 'g_cobalt')) and 'Principled BSDF' in m.node_tree.nodes: i = m.node_tree.nodes['Principled BSDF'].inputs['Base Color']; out[m.name] = i.links[0].from_socket if i.links else tuple(i.default_value)
    return out
def outlive(src, hits):
    """Islands of smoked enamel between the soot and the rust, hard-edged where the paint has blistered, none of them near a hole."""
    for name, paint in src.items():
        m = bpy.data.materials[name]; g = rk._Nodes.__new__(rk._Nodes); g.m, g.t = m, m.node_tree; g.bsdf = b = g.t.nodes['Principled BSDF']; i = b.inputs['Base Color']; burnt = i.links[0].from_socket; mul = lambda a, c: g.math('MULTIPLY', a, c)
        pos = g.new('NewGeometry').outputs['Position']; big, mid, fine = g.noise(g.new('VectorMath', pos, (11, 4, 2), operation='ADD').outputs[0], 1.25, 3, 0.5), g.noise(pos, 5.5, 5, 0.62), g.noise(pos, 26, 4, 0.7); v = g.math('ADD', big, g.math('ADD', mul(g.math('SUBTRACT', mid, 0.5), 0.55), mul(g.math('SUBTRACT', fine, 0.5), 0.30)))
        for x, y, z, r in hits: d = g.math('DIVIDE', g.new('VectorMath', pos, (x, y, z), operation='DISTANCE').outputs['Value'], r); v = g.math('SUBTRACT', v, g.ramp(d, 4.2, 1.8, 0.0, 0.6))
        keep = g.ramp(v, 0.525, 0.555); rim = mul(g.ramp(v, 0.49, 0.525), g.math('SUBTRACT', 1.0, keep)); smoke = g.ramp(mid, 0.35, 0.65, 0.46, 0.80); col = g.mix(mul(rim, 0.6), burnt, srgb('#17130F'))
        col = g.mix(mul(keep, 0.92), col, g.mix(smoke, srgb('#1A1815'), paint)); g.put(i, col)

def wreck(uid, s):
    """Break a freshly built model in place. Returns the root of the scraps lying round it. A model may bring its own s['wreck'](s), called before the fire."""
    s['id'] = uid; keep = rk.scraps; rk.scraps = lambda yard, R, n, ms, *a, **kw: keep(yard, R, n, [M.enamel2, M.dark, M.enamel, M.steel, M.cobalt, M.gunmetal], *a, **kw)
    try:
        if 'wreck' in s: s['wreck'](s)
        for r in (s['hull'], s.get('turret')):
            if r: peel(r)
        src = survivors(); yard = rk.burn(s)
    finally: rk.scraps = keep
    bpy.context.view_layer.update(); W = s['hull'].matrix_world; hits = [(*(W @ Vector(b[:3])), b[3]) for b in s.get('blast', [])]
    if s.get('turret'): hits += [(*(s['turret'].matrix_world @ Vector(b[:3])), b[3]) for b in s.get('tblast', [])]
    outlive(src, hits); rk.settle(s['hull']); return yard
