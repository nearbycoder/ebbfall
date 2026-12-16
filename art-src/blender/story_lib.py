"""Model store for the story stills: builds every rig, machine, house and wreck once and keeps it as a .blend collection the scenes can append in a second.

    blender -b --python-exit-code 1 --python art-src/blender/story_lib.py -- [ids... | all] [--force]

Files go to .work/film/lib/<id>.blend with a collection <id> (and <id>_t for a turret, modelled round its own pivot) plus <id>.json with bounds, mount and
lamp points. Nothing is rendered here. Modifiers and curves are baked to mesh and the sprite-only stand-ins are thrown away.
"""
import sys, os, json, time, random, importlib; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
import ebbkit as k
LIB = os.path.join(k.ROOT, '.work/film/lib')
RIGS = ['kestrel', 'bulwark', 'sandpiper', 'petrel', 'anvil', 'lamprey', 'tanker', 'hauler']
GROUND = ['bailiff', 'assessor', 'collector', 'auditor', 'usher']; STATIC = ['notary', 'summons', 'tollgun', 'tariff', 'ledger']
PROPS = ['ferry_constancy', 'ferry_constancy:float', 'wreck_trawler', 'wreck_tug', 'wreck_barge', 'wreck_rowboat', 'wreck_rowboat:2', 'wreck_submersible', 'wreck_crane', 'wreck_freighter_bow', 'wreck_freighter_mid', 'wreck_freighter_stern', 'shack_a', 'shack_a:2', 'shack_a:3', 'shack_b', 'shack_b:2', 'shack_c', 'shack_c:2', 'stilt_house_a',
         'stilt_house_b', 'stilt_house_c', 'water_tower', 'pump_house', 'windmill', 'radio_mast', 'market_awning', 'pier_piling', 'pier_piling:2', 'walkway_h', 'walkway_h:2', 'walkway_v', 'lamp_post', 'barrel', 'crates', 'crates:2', 'tyre_stack', 'net_rack', 'boat_small', 'boat_small:2', 'sandbags', 'flag_halyard', 'auth_barrier', 'auth_wall_h', 'auth_wall_post',
         'auth_office', 'auth_bunker', 'auth_tank', 'auth_pipe_h', 'auth_pump_mast', 'auth_substation', 'auth_substation:ruin', 'auth_pylon', 'auth_pylon:ruin', 'auth_dish', 'auth_crate', 'auth_toll_booth', 'auth_floodlight', 'survey_station', 'survey_dome', 'sluice_gate', 'sluice_gate:open', 'dam_wall', 'control_house', 'rock_a', 'rock_a:2', 'rock_b', 'rock_b:2', 'rock_c', 'rock_spire',
         'rock_spire:2', 'rock_arch', 'bones_leviathan', 'salt_pillar', 'driftwood', 'driftwood:2', 'light_tower', 'tide_gauge', 'kelp_dry', 'kelp_dry:2']
ALL = RIGS + [r + '_dep' for r in ('anvil',)] + ['petrel_rotor'] + GROUND + STATIC + ['marrow', 'foreclosure'] + PROPS

def bake(roots, tint=True):
    """Every part becomes a plain mesh in world space of its root's collection."""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); out = {}
    for name, r in roots.items():
        col = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(col); inv = r.matrix_world.inverted(); n = 0
        for o in [r] + list(r.children_recursive):
            if o.type not in {'MESH', 'CURVE', 'FONT', 'SURFACE'} or o.hide_render or o.get('ghost') or not o.visible_camera or o.is_shadow_catcher: continue
            if any(q is not r and q in roots.values() for q in ancestors(o)): continue
            e = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(e, depsgraph=dg)
            if not len(me.polygons): continue
            b = bpy.data.objects.new(name, me); b.matrix_world = inv @ o.matrix_world; b.color = o.color; b.visible_shadow = o.visible_shadow; b.visible_diffuse = o.visible_diffuse; b.visible_glossy = o.visible_glossy; col.objects.link(b); n += 1
        out[name] = col; print('  ', name, n, 'parts'); bpy.context.view_layer.update(); fuse(col)
    return out
def fuse(col):
    """Join a model into one mesh per visibility class. What the paints ask of each part (its own coordinates, tint, seed) moves into mesh attributes first."""
    g = {}
    for o in list(col.objects):
        me = o.data; n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); c = co.reshape(-1, 3); lo, hi = c.min(0), c.max(0); put = lambda nm, ty, dm, v, f='vector': me.attributes.new(nm, ty, dm).data.foreach_set(f, np.ascontiguousarray(v, np.float32).ravel())
        fn = np.empty(len(me.polygons) * 3, np.float32); me.polygons.foreach_get('normal', fn); put('oco', 'FLOAT_VECTOR', 'POINT', c); put('ono', 'FLOAT_VECTOR', 'FACE', fn); put('ogn', 'FLOAT_VECTOR', 'POINT', (c - lo) / np.maximum(hi - lo, 1e-6)); put('otint', 'FLOAT_COLOR', 'POINT', np.tile(np.array(o.color, np.float32), (n, 1)), 'color'); put('ornd', 'FLOAT', 'POINT', np.full(n, random.Random(len(g) * 31 + n).random()), 'value')
        me.transform(o.matrix_world); o.matrix_world = __import__('mathutils').Matrix(); g.setdefault((o.visible_shadow, o.visible_diffuse, o.visible_glossy), []).append(o)
    for key, os_ in g.items():
        if len(os_) < 2: continue
        bpy.ops.object.select_all(action='DESELECT')
        for o in os_: o.select_set(True)
        bpy.context.view_layer.objects.active = os_[0]; bpy.ops.object.join()
    for m in {m for o in col.objects for m in o.data.materials if m}:
        if not m.use_nodes or m.get('fused'): continue
        m['fused'] = 1; nt = m.node_tree; at = {}
        def attr(nm, out):
            if nm not in at: n = nt.nodes.new('ShaderNodeAttribute'); n.attribute_name = nm; at[nm] = n
            return at[nm].outputs[out]
        for n in list(nt.nodes):
            swap = {'OBJECT_INFO': {'Color': ('otint', 'Color'), 'Random': ('ornd', 'Fac')}, 'TEX_COORD': {'Object': ('oco', 'Vector'), 'Normal': ('ono', 'Vector'), 'Generated': ('ogn', 'Vector')}}.get(n.type, {})
            for sock, (nm, out) in swap.items():
                for l in list(n.outputs[sock].links): nt.links.new(attr(nm, out), l.to_socket)
    print('   fused', col.name, len(col.objects), 'objects', sum(len(o.data.polygons) for o in col.objects), 'faces', len({m for o in col.objects for m in o.data.materials}), 'paints')
def refuse(fid):
    """Fuse a model that was stored in parts."""
    f = f'{LIB}/{fid}.blend'; bpy.ops.wm.open_mainfile(filepath=f, load_ui=False); cols = {c.name: c for c in bpy.data.collections if c.name in (fid, fid + '_t')}
    for c in cols.values():
        if c.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    if all(len(c.objects) <= 4 for c in cols.values()): return
    bpy.context.view_layer.update(); [fuse(c) for c in cols.values()]; bpy.data.libraries.write(f + '.tmp', set(cols.values()), compress=False); os.replace(f + '.tmp', f)
def ancestors(o):
    while o.parent: o = o.parent; yield o
def extent(col):
    lo, hi = np.full(3, 9e9), np.full(3, -9e9)
    for o in col.objects: c = np.array([o.matrix_world @ __import__('mathutils').Vector(p) for p in o.bound_box]); lo, hi = np.minimum(lo, c.min(0)), np.maximum(hi, c.max(0))
    return [[round(float(x), 3) for x in v] for v in (lo, hi)]
def write(fid, cols, **meta):
    meta['bounds'] = extent(cols[fid]); bpy.context.view_layer.update(); bpy.data.libraries.write(f'{LIB}/{fid}.blend', set(cols.values()), compress=False); json.dump(meta, open(f'{LIB}/{fid}.json', 'w')); print('LIB', fid, meta['bounds'], f'{os.path.getsize(f"{LIB}/{fid}.blend") / 1e6:.0f} MB')
def clean(v): return [[float(x) for x in p] for p in v or []]

def make(fid):
    import rigs_kit as rk, gritkit
    if fid in RIGS or fid in ('anvil_dep', 'petrel_rotor'):
        uid = fid.split('_')[0]; m = importlib.import_module('rigs_' + uid); k.reset(8); k._catcher = None; rk.RNG.seed(sum(map(ord, uid)))
        if fid == 'petrel_rotor':
            m.rotor_blade(); r = bpy.data.objects['rotor']; rk.settle(r); return write(fid, bake({fid: r}))
        s = m.build(deployed=True) if fid.endswith('_dep') else m.build()
    elif fid in GROUND: m = importlib.import_module('authority_ground'); k.reset(8); k._catcher = None; rk.RNG.seed(sum(map(ord, fid))); s = getattr(m, fid)()
    elif fid in STATIC:
        m = importlib.import_module('authority_static'); k.reset(8); k._catcher = None; rk.RNG.seed(sum(map(ord, fid))); s = getattr(m, fid)()
        if 'rotor' in s:
            for q in s['rotor']['mounts']: r = k.root('rotor'); r.parent = s['hull']; r.location = q; s['rotor']['build'](r)
    elif fid == 'marrow':
        import authority_bosses as ab, bosses_kit as bk; bk.fresh(8); h, w = ab.build_marrow('ok'); bk.settle(h); w.rotation_euler = (0, .12, 0); return write(fid, bake({fid: h}))
    elif fid == 'foreclosure':
        import authority_bosses as ab, bosses_kit as bk; bk.fresh(8); q = ab.build_foreclosure('ok'); h, t = (q['hull'], q['turret']) if isinstance(q, dict) else q[:2]; bk.settle(h); bk.settle(t); return write(fid, bake({fid: h, fid + '_t': t}), mount=list(getattr(ab, 'FMOUNT', (0, 0, 1))))
    else:
        import props_lib as P, props_freehold, props_wrecks, props_authority, props_natural, props_tide, props_ferry
        pid, _, st = fid.partition(':'); v = int(st) if st.isdigit() else 1; r = P.build(pid, v, None if st.isdigit() or not st else st, 8); return write(fid.replace(':', '__'), bake({fid.replace(':', '__'): r}))
    R = {fid: s['hull']}; rk.settle(s['hull'])
    if s.get('turret'): R[fid + '_t'] = s['turret']; rk.settle(s['turret'])
    write(fid, bake(R), mount=[float(x) for x in s.get('mount', (0, 0, 0))], lamps=clean(s.get('lamps')), exhausts=clean(s.get('exhausts')), turretLamps=clean(s.get('turretLamps')))

if __name__ == '__main__':
    a = k.args(); os.makedirs(LIB, exist_ok=True); ids = ALL if 'all' in a else [x for x in a if not x.startswith('--')]
    if '--fuse' in a: [refuse(i.replace(':', '__')) for i in ids]; ids = []
    for i in ids:
        if os.path.exists(f'{LIB}/{i.replace(":", "__")}.blend') and '--force' not in a: continue
        t = time.time()
        try: make(i); print('   %.1f s' % (time.time() - t), flush=True)
        except Exception as e: import traceback; traceback.print_exc(); print('FAILED', i, e, flush=True)
