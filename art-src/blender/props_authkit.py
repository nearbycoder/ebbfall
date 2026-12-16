"""Building parts for the Cordon Authority and the ferry (art direction v2): stained board-marked concrete, ribbed steel cladding, pipework, razor wire,
barred windows, caged lamps, dead weeds. Sits on gritkit (worn parts) and props_lib (registry, framing, export).

Scale: one unit is two metres. Door 1.05 tall, storey 1.4, standing person 0.88, handrail 0.5 high and 0.009 thick.
The sun comes from the north-west, so every south wall is in shade and every roof, ledge and batter flatter than 58 degrees is lit: put the story on those.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gritkit import *
import gritkit as gk, props_lib as P, grit
from props_lib import drift, ghosts, lerp, pick
from rigs_kit import simple, mesh

def U(a, b): return RNG.uniform(a, b)
def grp(parent, loc=(0, 0, 0), rot=(0, 0, 0)): g = root('g'); g.parent = parent; g.location = loc; g.rotation_euler = [D(a) for a in rot]; return g

# ---------------------------------------------------------------- registry
def gpu():
    """The GPU alone: sharing tiles with a busy CPU makes every render wait for its slowest half."""
    bpy.context.scene.cycles.adaptive_threshold = 0.03; bpy.context.scene.cycles.denoising_use_gpu = True
    for d in bpy.context.preferences.addons['cycles'].preferences.devices: d.use = d.type != 'CPU'
def asset(pid, *a, **kw):
    """P.prop for worn models: own random stream, stable paint seeds."""
    kw.setdefault('samples', 48)
    def deco(fn):
        def build(r, v, st): gpu(); RNG.seed(sum(map(ord, pid)) * 31 + v * 7); fn(r, v, st); finish(r)
        build.__module__ = fn.__module__; build.__name__ = fn.__name__; P.prop(pid, *a, **kw)(build); return fn
    return deco
def finish(r):
    """Paint seeds for everything that has none yet (tiles are settled copy by copy so that neighbours match)."""
    for i, o in enumerate(x for x in r.children_recursive if x.type in {'MESH', 'CURVE', 'FONT'} and not x.get('set') and not x.get('soft')): q = random.Random(i * 7919 + 13); o.color = (o.get('tint', 0.5 + q.uniform(-0.06, 0.06)), q.random(), 0, 1)
def tiles(r, fn, step, axis='x', copies=(-1, 0, 1), hide=()):
    """Identical copies of a repeating piece. Copies in `hide` only cast light and shadow."""
    for n in copies:
        g = grp(r, (n * step, 0, 0) if axis == 'x' else (0, n * step, 0), (0, 0, 0 if axis == 'x' else 90)); RNG.seed(4711); fn(g); finish(g)
        for o in g.children_recursive: o['set'] = 1
        if n in hide: ghosts(g)

# ---------------------------------------------------------------- concrete
def conc(name='conc', target='#6F6D66', board=0.10, stain=0.6, mineral=0.12, rust=0.15, damp=0.35, crack=0.35, joints=None, tone=1.0, flakes=0.3, lift=1.75):
    """Board-marked concrete, cast forty years ago and never washed. stain: dark runs. mineral: pale lime curtains. damp: height of the wet foot. joints: (w, h) of lifts."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    g = rk._Nodes(name); base = srgb(target); tc = g.new('TexCoord'); geo = g.new('NewGeometry'); info = g.new('ObjectInfo'); sep = g.new('SeparateColor', info.outputs['Color']); seed = g.new('CombineXYZ', *[g.math('MULTIPLY', sep.outputs[1], f) for f in (37.0, 71.0, 53.0)]); O = tc.outputs['Object']; V = lambda a, b, op: g.new('VectorMath', a, b, operation=op).outputs[0]; Q = V(O, seed.outputs[0], 'ADD')
    up = g.ramp(g.new('SeparateXYZ', geo.outputs['True Normal']).outputs[2], 0.62, 0.95); side = g.math('SUBTRACT', 1.0, up); pz = g.new('SeparateXYZ', geo.outputs['Position']).outputs[2]; ln = g.new('SeparateXYZ', tc.outputs['Normal']); lo = g.new('SeparateXYZ', O)
    broad, mid, fine, grain = g.noise(Q, 0.7, 4, 0.6), g.noise(Q, 3.1, 8, 0.7), g.noise(Q, 12, 8, 0.75), g.noise(Q, 44, 4, 0.7)
    along = g.new('Mix', data_type='FLOAT'); g.put(along.inputs[0], g.math('GREATER_THAN', g.math('ABSOLUTE', ln.outputs[0]), g.math('ABSOLUTE', ln.outputs[1]))); g.put(along.inputs[2], lo.outputs[0]); g.put(along.inputs[3], lo.outputs[1]); along = along.outputs[0]; zz = g.math('ADD', lo.outputs[2], 50.0)
    row_ = g.math('DIVIDE', zz, board); fr = g.math('FRACT', row_); grooves = g.math('MULTIPLY', g.ramp(g.math('ABSOLUTE', g.math('SUBTRACT', fr, 0.5)), 0.42, 0.49), side); wn = g.new('TexWhiteNoise', noise_dimensions='2D'); g.put(wn.inputs[0], g.new('CombineXYZ', g.math('FLOOR', row_), g.math('FLOOR', g.math('ADD', g.math('DIVIDE', along, 1.7), g.math('MULTIPLY', g.math('FLOOR', row_), 0.37))), 0.0).outputs[0]); bt = g.math('MULTIPLY', g.math('SUBTRACT', wn.outputs[0], 0.5), side)
    t = g.math('MULTIPLY', g.ramp(broad, 0.3, 0.7, 0.70 * tone, 1.16 * tone), g.math('MULTIPLY', g.ramp(fine, 0.3, 0.7, 0.86, 1.08), g.ramp(sep.outputs[0], 0, 1, 0.6, 1.4))); t = g.math('MULTIPLY', g.math('MULTIPLY', t, g.math('ADD', 1.0, g.math('MULTIPLY', side, lift))), g.math('ADD', 1.0, g.math('MULTIPLY', bt, 0.30))); col = g.mix(1.0, base, g.new('CombineColor', t, t, t).outputs[0], 'MULTIPLY')
    col = g.mix(g.math('MULTIPLY', g.ramp(mid, 0.52, 0.66), 0.45), col, srgb('#87806F')); col = g.mix(g.math('MULTIPLY', g.ramp(mid, 0.45, 0.33), 0.5), col, srgb('#4F4D49')); col = g.mix(g.math('MULTIPLY', grooves, 0.45), col, srgb('#3A3833'))
    h = g.math('SUBTRACT', g.math('ADD', g.math('MULTIPLY', fine, 0.5), g.math('MULTIPLY', grain, 0.25)), g.math('MULTIPLY', grooves, 0.35))
    if joints:          # cold joints between the lifts, each lift a slightly different pour
        jx, jz = g.math('FRACT', g.math('DIVIDE', g.math('ADD', along, 100.0), joints[0])), g.math('FRACT', g.math('DIVIDE', zz, joints[1])); w = lambda v, s: g.ramp(g.math('ABSOLUTE', g.math('SUBTRACT', v, 0.5)), 0.5 - 0.016 / s, 0.5 - 0.006 / s); j = g.math('MULTIPLY', g.math('MAXIMUM', w(jx, joints[0]), w(jz, joints[1])), side); wn2 = g.new('TexWhiteNoise', noise_dimensions='2D'); g.put(wn2.inputs[0], g.new('CombineXYZ', g.math('FLOOR', g.math('DIVIDE', g.math('ADD', along, 100.0), joints[0])), g.math('FLOOR', g.math('DIVIDE', zz, joints[1])), 0.0).outputs[0]); s2 = g.math('ADD', 1.0, g.math('MULTIPLY', g.math('MULTIPLY', g.math('SUBTRACT', wn2.outputs[0], 0.5), side), 0.34)); col = g.mix(1.0, col, g.new('CombineColor', s2, s2, s2).outputs[0], 'MULTIPLY'); col = g.mix(g.math('MULTIPLY', j, 0.8), col, srgb('#2A2825')); h = g.math('SUBTRACT', h, g.math('MULTIPLY', j, 0.5))
    if flakes: sp = g.math('MULTIPLY', g.ramp(g.noise(Q, 1.9, 9, 0.74), 0.70 - 0.12 * flakes, 0.71 - 0.12 * flakes), side); col = g.mix(g.math('MULTIPLY', sp, 0.75), col, g.mix(g.ramp(grain, 0.4, 0.6), srgb('#5B5348'), srgb('#8D8270'))); h = g.math('SUBTRACT', h, g.math('MULTIPLY', sp, 0.7))
    run = lambda sx, sz, off: g.noise(V(V(Q, (sx, sx, sz), 'MULTIPLY'), (off, off, off), 'ADD'), 1.0, 5, 0.62)
    col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', g.math('MULTIPLY', g.ramp(run(7, 0.30, 3.0), 0.46, 0.64), g.ramp(run(1.1, 0.25, 9.0), 0.36, 0.56)), side), stain), col, srgb('#25231F')); col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', g.ramp(run(9, 0.35, 21.0), 0.58, 0.68), side), rust), col, srgb('#5A3520'))
    col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', g.math('MULTIPLY', g.ramp(run(5.5, 0.22, 33.0), 0.50, 0.60), g.ramp(run(0.8, 0.18, 41.0), 0.50, 0.60)), side), min(1, mineral * 1.6)), col, g.mix(g.ramp(fine, 0.35, 0.65), srgb('#8F8974'), srgb('#C2BBA6')))
    if crack: vo = g.new('TexVoronoi', feature='DISTANCE_TO_EDGE'); wb = g.new('VectorMath', g.new('TexNoise').outputs[1], (0.5, 0.5, 0.5), operation='SUBTRACT'); g.put(wb.inputs[0].links[0].from_node.inputs['Vector'], Q); wb.inputs[0].links[0].from_node.inputs['Scale'].default_value = 2.4; g.put(vo.inputs['Vector'], V(Q, g.new('VectorMath', wb.outputs[0], (0.6, 0.6, 0.6), operation='MULTIPLY').outputs[0], 'ADD')); vo.inputs['Scale'].default_value = 0.75; ck = g.math('MULTIPLY', g.ramp(vo.outputs['Distance'], 0.011, 0.004), g.ramp(g.noise(Q, 0.9, 3, 0.5), 0.60 - 0.25 * crack, 0.64 - 0.25 * crack)); col = g.mix(g.math('MULTIPLY', ck, 0.85), col, srgb('#211F1C')); h = g.math('SUBTRACT', h, ck)
    ao = g.new('AmbientOcclusion', samples=6); ao.inputs['Distance'].default_value = 0.35; cav = g.ramp(ao.outputs['AO'], 0.92, 0.30); col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', cav, g.ramp(fine, 0.2, 0.6, 0.5, 1)), 0.75), col, srgb('#1D1A16'))
    bev = g.new('Bevel', samples=6); bev.inputs['Radius'].default_value = 0.04; edge = g.ramp(g.new('VectorMath', bev.outputs[0], geo.outputs['True Normal'], operation='DOT_PRODUCT').outputs['Value'], 0.998, 0.92); col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', edge, g.ramp(fine, 0.48, 0.56)), 0.65), col, srgb('#938B7B'))
    # flat tops: black biological crust, silt in the hollows, dried puddles
    col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', up, g.ramp(g.noise(Q, 1.3, 7, 0.7), 0.42, 0.60)), 0.62), col, srgb('#45423B')); col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', up, g.ramp(g.noise(V(Q, (7.7, 3.1, 1.0), 'ADD'), 1.7, 7, 0.7), 0.50, 0.64)), 0.60), col, srgb('#8A7B63')); col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', up, g.ramp(ao.outputs['AO'], 1.0, 0.75)), 0.55), col, srgb('#8F806A'))
    if damp: wob = g.math('ADD', pz, g.math('MULTIPLY', g.math('SUBTRACT', g.noise(Q, 1.6, 6, 0.65), 0.5), damp * 1.3)); col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', g.ramp(wob, damp * 1.25, damp * 0.95), g.ramp(wob, damp * 0.55, damp * 0.9)), 0.6), col, srgb('#A89E88')); col = g.mix(g.math('MULTIPLY', g.ramp(wob, damp * 0.95, damp * 0.6), 0.55), col, srgb('#37332B')); col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', g.ramp(pz, 0.22, 0.02), g.ramp(fine, 0.35, 0.6)), 0.6), col, srgb('#8B7B64'))
    g.put(g.bsdf.inputs['Base Color'], col); g.bsdf.inputs['Roughness'].default_value = 0.95; g.bsdf.inputs['Specular IOR Level'].default_value = 0.2; b = g.new('Bump'); b.inputs['Strength'].default_value = 0.7; b.inputs['Distance'].default_value = 0.035; g.put(b.inputs['Height'], g.math('ADD', h, g.math('MULTIPLY', mid, 0.8))); g.put(g.bsdf.inputs['Normal'], b.outputs[0]); return g.m
def C1(): return conc()
def Cdark(): return conc('concdark', '#57554F', stain=0.8, mineral=0.05)
def Cfoot(): return conc('concfoot', '#76705F', board=0.16, stain=0.4, mineral=0, crack=0.8, damp=0.0, flakes=0.5)

# more paints, created on demand
def zinc(): return grit.paint('a_zinc', '#6F7371', fail=0.14, rust=0.45, soot=0.85, salt=0.4, rough=0.60, metal=0.30, fade=0.2, bleach='#8C8D86')
def enam(): return grit.paint('a_enam', '#858883', fail=0.36, rust=0.6, soot=0.85, salt=0.4, fade=0.25, bleach='#A29F92')          # sunlit plant: duller than M.enamel so roofs never go white
def wallp(): return grit.paint('a_wall', '#A2A6A2', fail=0.34, rust=0.6, soot=0.6, salt=0.5, fade=0.1)          # upright sheet: walls face away from the sun, so their paint starts paler
def rooft(): return grit.paint('a_rooft', '#6E726F', fail=0.34, rust=0.6, soot=0.95, salt=0.3, fade=0.4, bleach='#8A8574', scale=1.3)       # big sheet roofs: grimier, so no large clean field
def cobrib(): return grit.paint('a_cobrib', '#36456C', fail=0.22, rust=0.45, soot=0.65, salt=0.3, fade=0.5, bleach='#6C7690')
def tin(): return grit.paint('a_tin', '#564B42', fail=0.45, rust=0.45, soot=0.6, salt=0.5, rough=0.8, fade=0.2)
def felt(): return grit.paint('a_felt', '#3E3D3A', fail=0.0, rust=0.0, soot=0.6, salt=0.0, rough=0.97, fade=0.5, bleach='#7A7365', dent=0.9)
def paper(): return grit.paint('a_paper', '#A39B84', fail=0.0, rust=0.0, soot=0.5, salt=0.2, rough=1.0, fade=0.3)
def gcan(): return grit.paint('a_gcan', '#5C5F59', fail=0.0, rust=0.0, soot=0.7, salt=0.4, rough=1.0, dent=1.0, fade=0.45)      # grey tarpaulin
def porc(): return grit.paint('a_porc', '#4A2E25', fail=0.0, rust=0.0, soot=0.5, salt=0.2, rough=0.28, dent=0.0, fade=0.2)
def yellow(): return grit.paint('a_yell', '#8C6C2C', fail=0.6, rust=0.7, soot=0.6, salt=0.3)
def soil(): return grit.paint('a_soil', '#4A3A2B', fail=0, rust=0, soot=0.4, salt=0.1, rough=1)
def _tube(name, hi, lo, dirt):
    """Cold light behind glass. It only emits, so it is the same in sun and shade, and it stays pale cyan: the game finds lit Authority glass by that colour (PropSprite.shader) and makes it glow at night."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    g = rk._Nodes(name); O = g.new('NewGeometry').outputs['Position']; n = g.math('ADD', g.math('MULTIPLY', g.noise(O, 9, 6, .7), .6), g.math('MULTIPLY', g.noise(O, 31, 4, .7), .4)); c = g.mix(g.ramp(n, .36, .50, 1 - dirt, 1), srgb(lo), srgb(hi)); g.bsdf.inputs['Base Color'].default_value = srgb('#0B1014'); g.bsdf.inputs['Roughness'].default_value = .35; g.put(g.bsdf.inputs['Emission Color'], c); g.bsdf.inputs['Emission Strength'].default_value = 1.0; return g.m
def alamp(): return _tube('alamp', '#C3DEFF', '#A9CBEE', .3)
def apane(): return _tube('apane', '#ABCDEE', '#566F84', 1.0)
def red(): return simple('redl', '#C8402C', emit=0.9)
def dead(): return simple('deadglass', '#1A2226', rough=0.15, spec=0.8)
def murk(): return grit.paint('a_murk', '#2B3536', fail=0.0, rust=0.0, soot=0.5, salt=0.0, rough=0.25, dent=0.1, fade=0.35, bleach='#6E6C60')      # skylight glass under forty years of dust
def warm(): return simple('warml', '#FFC27A', rough=0.5, emit=0.95)

# ---------------------------------------------------------------- sheets and walls
def ribbed(parent, w, d, loc, m, rot=(0, 0, 0), pitch=0.085, amp=0.011, sw=0.46, lap=0.02, jitter=1.0, tints=(0.36, 0.64), gone=0.0, odd=None):
    """Ribbed steel sheets side by side, ribs along local y, rain side +z. rot (90, 0, 0) makes a south wall. odd: list of other paints for a few sheets."""
    g = grp(parent, loc, rot); n = max(1, round(w / sw)); s = w / n
    for i in range(n):
        if RNG.random() < gone: continue
        k_ = max(2, round((s + lap) / pitch)); p = (s + lap) / k_; xs, zs = [], []
        for j in range(k_):
            for f, z in ((0.0, 0), (0.30, 0), (0.42, 1), (0.80, 1), (0.92, 0)): xs.append((j + f) * p); zs.append(z * amp)
        xs.append(k_ * p); zs.append(0); ny = max(2, round(d / 0.35)); dy = d + U(-0.03, 0.02) * jitter; sd = U(0, 99); v = []; f = []; c = len(xs)
        for q in range(ny + 1):
            y = (q / ny - 0.5) * dy
            for x, z in zip(xs, zs): v.append((x - (s + lap) / 2, y, z + 0.016 * jitter * mnoise.noise(Vector((x * 1.4 + sd, y * 1.2, sd))) + (0.022 * jitter * max(0, mnoise.noise(Vector((x * 5 + sd, 0.3, sd)))) if q in (0, ny) else 0)))
        for q in range(ny):
            for j in range(c - 1): a = q * c + j; f.append((a, a + 1, a + c + 1, a + c))
        o = mesh(v, f, m if not odd or RNG.random() > 0.22 else pick(odd), g, (-w / 2 + (i + 0.5) * s, U(-0.012, 0.012) * jitter, 0.004 * (i % 2) + U(0, 0.004)), (U(-0.3, 0.3) * jitter, U(-0.4, 0.4) * jitter, U(-0.5, 0.5) * jitter)); md = o.modifiers.new('s', 'SOLIDIFY'); md.thickness = 0.008; tag(o, tint=U(*tints))
    return g
def slab(parent, size, loc, m, rot=(0, 0, 0), bevel=0.012, amp=0.010, tint=None, cuts=4): o = box(size, loc, m, parent, rot=rot, bevel=bevel); dent(o, amp, 1.6, cuts, seed=U(0, 50)); return tag(o, tint=tint)
def chip(o, pts, r=0.10):
    """Break lumps off a dented (subdivided) concrete part round the given local points."""
    b = o.data; c0 = sum((v.co for v in b.vertices), Vector()) / len(b.vertices)
    for p in pts:
        p = Vector(p); R = r * U(0.7, 1.4)
        for v in b.vertices:
            d = (v.co - p).length
            if d < R: v.co += (c0 - v.co).normalized() * (R - d) * (0.75 + 0.5 * mnoise.noise(v.co * 14))
    return o
def window(parent, loc, w, h, on=True, rot=0, bars=None, frame=None, sill=True, deep=0.06, board=False):
    """Barred window in a wall facing south before rotation: reveal, dirty pane, bars, sill."""
    g = grp(parent, loc, (0, 0, rot)); f = frame or M.gunmetal; box((w + 0.07, 0.02, h + 0.07), (0, 0.0, 0), M.gap, g, bevel=0); box((w, 0.02, h), (0, -0.006, 0), apane() if on else dead(), g, bevel=0); n = bars if bars is not None else max(2, round(w / 0.085)); it = [((w + 0.09, deep, 0.025), (0, -deep / 2, s * (h / 2 + 0.03)), (0, 0, 0)) for s in (-1, 1)] + [((0.025, deep, h + 0.06), (s * (w / 2 + 0.03), -deep / 2, 0), (0, 0, 0)) for s in (-1, 1)] + [((0.016, 0.02, h), (0, -0.02, 0), (0, 0, 0)), ((w, 0.02, 0.014), (0, -0.02, h * 0.16), (0, 0, 0))]
    many(it, f, g); many([((0.012, 0.012, h + 0.05), (-w / 2 + w * (i + 0.5) / n + U(-0.004, 0.004), -deep - 0.004, 0), (0, U(-2, 2), 0)) for i in range(n)] + [((w + 0.08, 0.010, 0.016), (0, -deep - 0.008, z * h), (0, 0, 0)) for z in (-0.26, 0.26)], M.steel, g) if n else None
    if sill: slab(g, (w + 0.16, 0.10, 0.035), (0, -0.05, -h / 2 - 0.05), Cfoot(), bevel=0.006, amp=0.004)
    if board: plate((w * U(0.5, 0.8), h * U(0.4, 0.95), 0.014), (U(-0.1, 0.1) * w, -0.035, U(-0.05, 0.05)), M.wood, g, rot=(90, 0, U(-5, 5)))
    return g
def door(parent, loc, m=None, w=0.50, h=1.05, rot=0, number=None, light=True):
    """Steel door facing south: frame, strap hinges, latch, kick plate, caged lamp above."""
    g = grp(parent, loc, (0, 0, rot)); many([((0.05, 0.07, h + 0.06), (s * (w / 2 + 0.025), -0.02, h / 2), (0, 0, 0)) for s in (-1, 1)] + [((w + 0.10, 0.07, 0.05), (0, -0.02, h + 0.04), (0, 0, 0))], M.gunmetal, g, bevel=0.005); plate((w, h, 0.02), (0, -0.015, h / 2), m or M.enamel2, g, rot=(90, 0, 0), amp=0.006); many([((w * 0.42, 0.014, 0.030), (-w * 0.28, -0.034, z * h), (0, 0, 0)) for z in (0.18, 0.82)] + [((0.03, 0.04, 0.10), (w * 0.36, -0.04, h * 0.48), (0, 0, 0)), ((w * 0.9, 0.012, 0.14), (0, -0.03, 0.09), (0, 0, 0))], M.steel, g, bevel=0.003); slab(g, (w + 0.24, 0.24, 0.07), (0, -0.14, 0.0), Cfoot(), bevel=0.01)
    if number: stencil(number, 0.16, (0, -0.030, h * 0.70), M.amark, g, rot=(90, 0, 0), bold=0.002)
    if light: cage(g, (0, -0.06, h + 0.16), 0.034, out=(0, -1, 0))
    return g
def cage(parent, loc, r=0.04, out=(0, -1, 0), on=True, m=None):
    """Bulkhead lamp in a wire cage, looking along `out`."""
    g = root('cage'); g.parent = parent; g.location = loc; g.rotation_euler = Vector(out).to_track_quat('X', 'Z').to_euler(); cyl(r * 1.35, r * 0.7, (-r * 0.5, 0, 0), m or M.gunmetal, g, 'X', n=14, bevel=0.004); ball(r, (0, 0, 0), alamp() if on else dead(), g, scale=(1.2, 1, 1), n=12)
    for a in (0, 60, 120): c, s = math.cos(D(a)), math.sin(D(a)); rod([(-r * 0.3, c * r * 1.25, s * r * 1.25), (r * 0.9, c * r * 1.2, s * r * 1.2), (r * 1.45, 0, 0), (r * 0.9, -c * r * 1.2, -s * r * 1.2), (-r * 0.3, -c * r * 1.25, -s * r * 1.25)], 0.0045, M.steel, g)
    return g
def tube_lamp(parent, a, b, on=True, r=0.016):
    """Fluorescent batten under a tin reflector."""
    a, b = Vector(a), Vector(b); L = (b - a).length; q = (b - a).to_track_quat('X', 'Z').to_euler(); g = grp(parent, tuple((a + b) / 2)); g.rotation_euler = q; many([((L + 0.06, 0.075, 0.012), (0, 0, 0.030), (14, 0, 0)), ((0.03, 0.05, 0.05), (-L / 2, 0, 0.005), (0, 0, 0)), ((0.03, 0.05, 0.05), (L / 2, 0, 0.005), (0, 0, 0))], M.gunmetal, g); cyl(r, L * 0.94, (0, -0.012, 0), alamp() if on else dead(), g, 'X', n=8, bevel=0); return g

# ---------------------------------------------------------------- steelwork
def struts(segs, w, m, parent, h=None, bevel=0.0):
    """Many square bars between point pairs in one mesh."""
    it = []
    for a, b in segs: a, b = Vector(a), Vector(b); d = b - a; it.append(((d.length, w, h or w), (a + b) / 2, d.to_track_quat('X', 'Z').to_matrix()))
    return many(it, m, parent, bevel)
def truss(parent, a, b, w0, w1, bays, m, leg=0.045, brace=0.02, x=False, skip=0.0):
    """Four-legged angle-iron mast from a to b. Returns the ring corners."""
    a, b = Vector(a), Vector(b); q = (b - a).normalized().to_track_quat('Z', 'Y').to_matrix(); cs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; R = [[a.lerp(b, i / bays) + q @ Vector((cx * lerp(w0, w1, i / bays) / 2, cy * lerp(w0, w1, i / bays) / 2, 0)) for cx, cy in cs] for i in range(bays + 1)]
    struts([(R[i][c], R[i + 1][c]) for i in range(bays) for c in range(4)], leg, m, parent); br = []
    for i in range(bays):
        for c in range(4):
            d = (c + 1) % 4; br.append((R[i + 1][c], R[i + 1][d]))
            if x: br += [(R[i][c], R[i + 1][d]), (R[i][d], R[i + 1][c])]
            else: br.append((R[i][c], R[i + 1][d]) if (i + c) % 2 else (R[i][d], R[i + 1][c]))
    struts([s for s in br if RNG.random() >= skip], brace, m, parent); many([((leg * 2.2, leg * 2.2, 0.012), tuple(R[i][c]), q) for i in range(1, bays) for c in range(4)], m, parent); return R
def ladder(parent, a, b, w=0.20, m=None, r=0.009, step=0.14, side=(1, 0, 0), hoops=False, out=(0, -1, 0)):
    m = m or M.steel; a, b = Vector(a), Vector(b); s = Vector(side).normalized() * w / 2; struts([(a - s, b - s), (a + s, b + s)], r * 2, m, parent, h=r * 3); n = int((b - a).length / step); struts([(a.lerp(b, i / n) - s, a.lerp(b, i / n) + s) for i in range(1, n)], r * 1.5, m, parent)
    if hoops:
        o = Vector(out).normalized(); L = (b - a).length; k_ = max(2, int((L - 1.0) / 0.35)); rings = []
        for i in range(k_ + 1): c = a.lerp(b, (1.0 + (L - 1.0) * i / k_) / L); pts = [c + s * 1.15 * math.cos(D(t)) + o * 0.36 * math.sin(D(t)) for t in range(0, 181, 30)]; rings.append(pts); rod([tuple(p) for p in pts], 0.006, m, parent)
        struts([(rings[0][j], rings[-1][j]) for j in (1, 3, 5)], 0.010, m, parent)
def guard(parent, pts, h=0.50, m=None, r=0.0085, every=0.55, mid=True, gone=0.0, kick=False):
    """Handrail of tube: posts, top and mid rail, a few bent."""
    m = m or M.steel; P_ = [Vector(p) for p in pts]
    for a, b in zip(P_, P_[1:]):
        if RNG.random() < gone: continue
        n = max(1, round((b - a).length / every)); up = Vector((0, 0, h)); tops = []
        for i in range(n + 1): p = a.lerp(b, i / n); t = p + up + Vector((U(-0.012, 0.012), U(-0.012, 0.012), U(-0.008, 0.004))); tops.append(t); rod([tuple(p), tuple(t)], r, m, parent)
        rod([tuple(t) for t in tops], r * 1.1, m, parent); rod([tuple(t - up * 0.48) for t in tops], r * 0.75, m, parent) if mid else None
        if kick: struts([(a + Vector((0, 0, 0.04)), b + Vector((0, 0, 0.04)))], 0.010, m, parent, h=0.06)
def grate(parent, x0, x1, y0, y1, z, m=None, bar=0.055, frame=0.03):
    """Open grid flooring on an angle frame."""
    m = m or M.gunmetal; w, d = x1 - x0, y1 - y0; box((w, d, 0.004), ((x0 + x1) / 2, (y0 + y1) / 2, z - 0.02), M.gap, parent, bevel=0); n = max(2, int(w / bar)); many([((0.012, d, 0.022), (x0 + w * (i + 0.5) / n, (y0 + y1) / 2, z), (0, 0, 0)) for i in range(n)] + [((w, frame, 0.04), ((x0 + x1) / 2, y, z - 0.01), (0, 0, 0)) for y in (y0, y1)] + [((frame, d, 0.04), (x, (y0 + y1) / 2, z - 0.01), (0, 0, 0)) for x in (x0, x1)], m, parent)
def stair(parent, a, b, w=0.42, m=None, side=(1, 0, 0), rail=True):
    """Steel stair from a (bottom) to b (top)."""
    m = m or M.gunmetal; a, b = Vector(a), Vector(b); s = Vector(side).normalized() * w / 2; n = max(3, round((b.z - a.z) / 0.10)); struts([(a - s, b - s), (a + s, b + s)], 0.018, m, parent, h=0.07); d = b - a; yaw = math.degrees(math.atan2(d.y, d.x)); many([((0.12, w, 0.014), tuple(a.lerp(b, (i + 0.5) / n)), (0, 0, yaw)) for i in range(n)], m, parent)
    if rail: u = Vector((0, 0, 0.5)); [rod([tuple(a + t), tuple(a + t + u), tuple(b + t + u), tuple(b + t)], 0.009, M.steel, parent) for t in (-s, s)]
def razor(parent, pts, R=0.10, pitch=0.10, r=0.0042, m=None, squash=1.0):
    """Concertina wire along a path."""
    P_ = [Vector(p) for p in pts]
    for a, b in zip(P_, P_[1:]):
        L = (b - a).length; n = max(3, int(L / pitch)); ph = U(0, 6); q = (b - a).to_track_quat('X', 'Z').to_matrix(); out = []; sg = 12
        for i in range(n * sg + 1): t = i / (n * sg); an = 2 * math.pi * i / sg; w = 1 + 0.07 * math.sin(i * 0.21 + ph); out.append(tuple(a.lerp(b, t) + q @ Vector((pitch * 0.95 * math.sin(an + 0.6), R * w * math.cos(an), R * squash * w * math.sin(an)))))
        rod(out, r, m or M.steel, parent)
def yarm(parent, x, y, z, h=0.30, lean=0.0, m=None): struts([((x, y, z), (x, y, z + h * 0.35)), ((x, y, z + h * 0.35), (x, y - 0.13, z + h)), ((x, y, z + h * 0.35), (x, y + 0.13, z + h))], 0.020, m or M.gunmetal, parent)
def fence(parent, a, b, h=0.95, every=0.9, wire=True, gone=(), posts=True):
    """Chain-link on tube posts with three strands above. A see-through weave, so the yard shows behind it."""
    a, b = Vector(a), Vector(b); n = max(1, round((b - a).length / every)); u = Vector((0, 0, h)); ms = link_mat(); L = (b - a).length; ang = math.degrees(math.atan2((b - a).y, (b - a).x))
    for i in range(n + 1): p = a.lerp(b, i / n); rod([tuple(p), tuple(p + u + Vector((0, 0, 0.16)))], 0.011, M.gunmetal, parent)
    for i in range(n):
        if i in gone: continue
        p, q = a.lerp(b, i / n), a.lerp(b, (i + 1) / n); o = mesh([p + Vector((0, 0, 0.03)), q + Vector((0, 0, 0.03)), q + u, p + u], [(0, 1, 2, 3)], ms, parent); rod([tuple(p + u), tuple(p.lerp(q, 0.5) + u - Vector((0, 0, U(0, 0.025)))), tuple(q + u)], 0.007, M.gunmetal, parent)
        if wire: [rod([tuple(p + u + Vector((0, 0, z))), tuple(q + u + Vector((0, 0, z)))], 0.004, M.steel, parent) for z in (0.07, 0.15)]
def link_mat():
    if 'link' in bpy.data.materials: return bpy.data.materials['link']
    g = rk._Nodes('link'); O = g.new('NewGeometry').outputs['Position']; s = g.new('SeparateXYZ', O); h = g.math('ADD', s.outputs[0], s.outputs[1]); f = lambda v: g.ramp(g.math('ABSOLUTE', g.math('SUBTRACT', g.math('FRACT', g.math('MULTIPLY', v, 17.0)), 0.5)), 0.36, 0.42); al = g.math('MAXIMUM', f(g.math('ADD', h, s.outputs[2])), f(g.math('ADD', g.math('SUBTRACT', h, s.outputs[2]), 40.0))); g.put(g.bsdf.inputs['Alpha'], g.math('MULTIPLY', al, 0.85)); g.put(g.bsdf.inputs['Base Color'], g.mix(g.ramp(g.noise(O, 3.0, 5), 0.45, 0.6), srgb('#6C6E6C'), srgb('#5A3A28'))); g.bsdf.inputs['Roughness'].default_value = 0.7; return g.m

# ---------------------------------------------------------------- pipes, power, plant
def bend(pts, r):
    """Polyline with rounded corners."""
    P_ = [Vector(p) for p in pts]; out = [P_[0]]
    for a, b, c in zip(P_, P_[1:], P_[2:]): d1, d2 = (a - b), (c - b); t = min(r, d1.length * 0.45, d2.length * 0.45); p0, p1 = b + d1.normalized() * t, b + d2.normalized() * t; out += [p0 * (1 - q) ** 2 + b * 2 * q * (1 - q) + p1 * q * q for q in (0, 0.17, 0.33, 0.5, 0.67, 0.83, 1)]
    return [tuple(p) for p in out + [P_[-1]]]
def flange(parent, loc, d, r, m=None, n=10, two=True):
    """Bolted joint across direction d."""
    q = Vector(d).normalized().to_track_quat('Z', 'Y'); g = root('fl'); g.parent = parent; g.location = loc; g.rotation_euler = q.to_euler(); [cyl(r * 1.36, 0.030, (0, 0, s * 0.018), m or M.gunmetal, g, n=28, bevel=0.005) for s in ((-1, 1) if two else (0,))]; bolts([(r * 1.2 * math.cos(2 * math.pi * i / n), r * 1.2 * math.sin(2 * math.pi * i / n), s * 0.044) for i in range(n) for s in (-1, 1)], M.steel, g, r=0.013, h=0.02, n=6); return g
def main_(parent, pts, r, m, ends=True, every=0, curve=None):
    """Water main: swept pipe, flanges at the ends and every so often."""
    c = k.tube(bend(pts, curve or r * 1.7), r, m, parent); c.data.bevel_resolution = 7; c.data.use_fill_caps = True; P_ = [Vector(p) for p in pts]
    if ends: flange(parent, pts[0], P_[1] - P_[0], r); flange(parent, pts[-1], P_[-1] - P_[-2], r)
    if every:
        for a, b in zip(P_, P_[1:]): n = int((b - a).length / every); [flange(parent, tuple(a.lerp(b, (i + 1) / (n + 1))), b - a, r) for i in range(n)]
    return c
def wheelvalve(parent, loc, r=0.13, m=None, rot=(0, 0, 0), stem=0.22):
    """Gate valve: yoke, rising stem, spoked handwheel."""
    g = grp(parent, loc, rot); many([((0.02, 0.03, stem), (s * 0.05, 0, stem * 0.5), (0, s * 7, 0)) for s in (-1, 1)], M.gunmetal, g, bevel=0.003); cyl(0.012, stem * 1.5, (0, 0, stem * 0.8), M.steel, g, n=8); torus(r, r * 0.085, (0, 0, stem), m or M.cobalt, g, n=24, seg=6); many([((r * 2, 0.014, 0.010), (0, 0, stem), (0, 0, a)) for a in (0, 60, 120)], m or M.cobalt, g); return g
def conduit(parent, pts, r=0.011, m=None, clips=0.35): rod(bend(pts, 0.05), r, m or M.gunmetal, parent); return None
def meter(parent, loc, rot=0, s=1.0, m=None, dial=True):
    """Meter box: lid, dial window, conduit stub, seal tag."""
    g = grp(parent, loc, (0, 0, rot)); x, y, z = 0.20 * s, 0.09 * s, 0.28 * s; slab(g, (x, y, z), (0, -y / 2, 0), m or M.enamel2, bevel=0.006, amp=0.003); many([((x * 1.06, y * 1.1, 0.012), (0, -y / 2, z / 2), (6, 0, 0))], M.gunmetal, g); rod([(0, -y / 2, -z / 2), (0, -y / 2, -z / 2 - 0.25 * s)], 0.011, M.gunmetal, g)
    if dial: cyl(x * 0.28, 0.012, (0, -y - 0.002, z * 0.16), M.steel, g, 'Y', n=16); cyl(x * 0.22, 0.014, (0, -y - 0.004, z * 0.16), dead(), g, 'Y', n=16, bevel=0)
    return g
def cabinet(parent, loc, size=(0.50, 0.26, 0.72), rot=0, m=None, on=True, stripe=True):
    """Street cabinet: two louvred doors, sloping roof, plinth."""
    g = grp(parent, loc, (0, 0, rot)); x, y, z = size; slab(g, (x + 0.06, y + 0.06, 0.07), (0, 0, 0.035), Cfoot()); slab(g, (x, y, z), (0, 0, 0.07 + z / 2), m or M.enamel2, amp=0.005); plate((x + 0.05, y + 0.08, 0.014), (0, 0, z + 0.085), m or enam(), g, rot=(5, 0, 0), amp=0.006); seam((0, -y / 2 - 0.002, 0.10), (0, -y / 2 - 0.002, z + 0.04), g, 0.010); many([((x * 0.34, 0.010, 0.012), (s * x * 0.25, -y / 2 - 0.006, 0.07 + z * 0.80 - i * 0.030), (25, 0, 0)) for i in range(5) for s in (-1, 1)] + [((0.018, 0.02, 0.07), (0.04, -y / 2 - 0.01, 0.07 + z * 0.45), (0, 0, 0))], M.steel, g)
    if stripe: plate((x * 0.9, 0.05, 0.005), (0, -y * 0.18, z + 0.099), M.cobalt, g, rot=(5, 0, 0), amp=0.002)
    if on: box((0.03, 0.01, 0.018), (x * 0.3, -y / 2 - 0.008, z * 0.52), alamp(), g, bevel=0)
    return g
def blower(parent, loc, s=1.0, rot=0, m=None, r=0.19):
    """Roof condenser: folded sheet case on skids, fan under a wire guard, coil on the sides."""
    g = grp(parent, loc, (0, 0, rot)); g.scale = (s, s, s); m = m or M.enamel2; many([((0.62, 0.04, 0.06), (0, y, 0.03), (0, 0, 0)) for y in (-0.16, 0.16)], M.gunmetal, g, bevel=0.004); slab(g, (0.56, 0.46, 0.34), (0, 0, 0.23), m, amp=0.006, bevel=0.008); many([((0.50, 0.008, 0.010), (0, y * 0.236, 0.11 + i * 0.030), (y * 25, 0, 0)) for i in range(9) for y in (-1, 1)], M.gunmetal, g); many([((0.008, 0.38, 0.010), (x * 0.286, 0, 0.11 + i * 0.030), (0, 0, 0)) for i in range(9) for x in (-1, 1)], M.gunmetal, g); fan(g, (0, 0, 0.402), r); return g
def fan(parent, loc, r, m=None, blades=5):
    g = grp(parent, loc, (0, 0, U(0, 70))); lathe([(r * 1.10, -0.02), (r * 1.10, 0.035), (r * 1.02, 0.035), (r * 1.0, -0.02)], m or M.gunmetal, g, n=30); cyl(r, 0.006, (0, 0, -0.016), M.gap, g, n=30, bevel=0); many([((r * 0.80, r * 0.34, 0.010), (math.cos(2 * math.pi * i / blades) * r * 0.52, math.sin(2 * math.pi * i / blades) * r * 0.52, 0.0), Matrix.Rotation(2 * math.pi * i / blades, 3, 'Z') @ Matrix.Rotation(D(24), 3, 'X')) for i in range(blades)], M.dark, g); cyl(r * 0.18, 0.04, (0, 0, 0.004), M.gunmetal, g, n=14); [torus(r * q, 0.0045, (0, 0, 0.042), M.steel, g, n=26, seg=4) for q in (0.30, 0.52, 0.74, 0.96)]; many([((2 * r, 0.009, 0.006), (0, 0, 0.045), (0, 0, a)) for a in (0, 60, 120)], M.steel, g); return g
def duct(parent, pts, w, h, m=None):
    """Rectangular sheet-metal duct along axis-aligned points, flanged every so often."""
    m = m or zinc(); P_ = [Vector(p) for p in pts]
    for a, b in zip(P_, P_[1:]): d = b - a; e = d.normalized() * w * 0.5; R = d.to_track_quat('X', 'Z').to_matrix(); o = dent(many([((d.length + w * 0.98, w, h), (a + b) / 2, R)], m, parent, 0.004), 0.006, 2); n = max(1, int(d.length / 0.5)); many([((0.022, w + 0.035, h + 0.035), a.lerp(b, (i + 0.5) / n), R) for i in range(n)], M.gunmetal, parent)
def mushroom(parent, loc, r=0.09, h=0.22, m=None): x, y, z = loc; cyl(r * 0.62, h, (x, y, z + h / 2), m or zinc(), parent, n=16); lathe([(r * 1.25, h - 0.03), (r * 1.25, h + 0.01), (r * 0.5, h + 0.07), (0.001, h + 0.08)], m or zinc(), parent, loc, n=20)
def insulator(parent, a, b, r=0.055, n=6, m=None):
    """String of porcelain sheds from a to b."""
    a, b = Vector(a), Vector(b); L = (b - a).length; q = (b - a).to_track_quat('Z', 'Y'); g = root('ins'); g.parent = parent; g.location = a; g.rotation_euler = q.to_euler(); pr = [(r * 0.35, 0)]
    for i in range(n): z = L * (i + 0.15) / n; pr += [(r * 0.35, z), (r, z + L / n * 0.28), (r * 0.94, z + L / n * 0.36), (r * 0.38, z + L / n * 0.52)]
    lathe(pr + [(r * 0.35, L)], m or porc(), g, n=16); cyl(r * 0.5, 0.04, (0, 0, 0), M.steel, g, n=10); cyl(r * 0.5, 0.04, (0, 0, L), M.steel, g, n=10); return g
def mastlight(parent, loc, h=0.8, on=True): x, y, z = loc; rod([(x, y, z), (x, y, z + h)], 0.012, M.gunmetal, parent); cage(parent, (x, y, z + h + 0.03), 0.045, (0, 0, 1), on)
def floods(parent, loc, n=2, rot=0, on=True, s=1.0, tilt=-28):
    """Bank of square floodlights on a bar, facing south before rotation."""
    g = grp(parent, loc, (0, 0, rot)); w = 0.30 * s; many([((n * w * 1.12, 0.035, 0.035), (0, 0.06, 0), (0, 0, 0))], M.gunmetal, g)
    for i in range(n): x = (i - (n - 1) / 2) * w * 1.12; f = grp(g, (x, 0, 0), (tilt + U(-5, 5), 0, U(-7, 7))); slab(f, (w * 0.92, 0.09 * s, w * 0.74), (0, 0.0, 0), M.gunmetal, amp=0.003, bevel=0.008); box((w * 0.80, 0.012, w * 0.60), (0, -0.05 * s, 0), alamp() if on else dead(), f, bevel=0); many([((w * 0.012, 0.01, w * 0.66), (q * w * 0.22, -0.068 * s, 0), (0, 0, 0)) for q in (-1, 0, 1)] + [((w * 0.88, 0.008, w * 0.012), (0, -0.068 * s, q * w * 0.16), (0, 0, 0)) for q in (-1, 1)], M.steel, f); many([((w * 0.7, 0.07 * s, 0.012), (0, 0.06 * s, (j - 1.5) * w * 0.15), (0, 0, 0)) for j in range(4)], M.gunmetal, f)
    return g
def aerial(parent, loc, h=1.4, yagi=True, m=None):
    """Stayed mast with a small yagi and a whip."""
    x, y, z = loc; rod([(x, y, z), (x, y, z + h)], 0.014, m or M.steel, parent); [rod([(x, y, z + h * 0.7), (x + 0.42 * math.cos(D(a)), y + 0.42 * math.sin(D(a)), z)], 0.0035, M.steel, parent) for a in (20, 140, 260)]
    if yagi: t = D(28); ax, ay = math.cos(t), math.sin(t); rod([(x - ax * 0.22, y - ay * 0.22, z + h * 0.94), (x + ax * 0.34, y + ay * 0.34, z + h * 0.94)], 0.008, M.steel, parent); struts([((x + ax * q - ay * l, y + ay * q + ax * l, z + h * 0.94), (x + ax * q + ay * l, y + ay * q - ax * l, z + h * 0.94)) for q, l in ((-0.2, 0.17), (-0.08, 0.15), (0.04, 0.14), (0.16, 0.13), (0.30, 0.12))], 0.007, M.steel, parent)
    whip((x, y, z + h), 0.5, parent, None, -4)

# ---------------------------------------------------------------- dirt, people, clutter
def weeds(parent, loc, r=0.16, n=26, h=0.20, m=None):
    """Dead sea-blite and wire grass: a scrap of dry stalks."""
    v, f = [], []
    for i in range(n): a = U(0, 2 * math.pi); q = r * math.sqrt(U(0, 1)) * 0.5; x, y = loc[0] + q * math.cos(a), loc[1] + q * math.sin(a); l = h * U(0.5, 1.3); lean = r * U(0.1, 1.0) ** 1.5; w = U(0.0025, 0.0055); b = len(v); c, s = math.cos(a), math.sin(a); v += [(x - s * w, y + c * w, loc[2]), (x + s * w, y - c * w, loc[2]), (x + c * lean * 0.5 + s * w, y + s * lean * 0.5 - c * w, loc[2] + l * 0.7), (x + c * lean, y + s * lean, loc[2] + l * U(0.6, 1.0))]; f += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
    return mesh(v, f, m or pick((weedm(), weedm(), weedm('weed2', '#746848'))), parent)
def weedm(n='weed', c='#9A8760'): return simple(n, c, rough=1.0, spec=0.1, emit=0.10)
def weedline(parent, a, b, n, h=0.18, spread=0.05): [weeds(parent, (lerp(a[0], b[0], t) + U(-spread, spread), lerp(a[1], b[1], t) + U(-spread, spread), a[2] if len(a) > 2 else 0), U(0.07, 0.18), RNG.randrange(16, 34), h * U(0.5, 1.3)) for t in [RNG.random() for _ in range(n)]]
def rubble(parent, n, cx, cy, w, d, z=0.0, s=(0.03, 0.12), m=None, pile=0.0):
    """Broken lumps, angular, in one mesh per material."""
    ms = m or [Cdark(), C1()]; b = {i: [] for i in range(len(ms))}
    for _ in range(n): a = U(0, 6.28); q = math.sqrt(RNG.random()); e = U(*s); b[RNG.randrange(len(ms))].append(((e * U(0.7, 1.6), e * U(0.7, 1.3), e * U(0.5, 1.0)), (cx + w / 2 * q * math.cos(a), cy + d / 2 * q * math.sin(a), z + e * 0.2 + pile * (1 - q) * U(0.3, 1)), (U(-40, 40), U(-40, 40), U(0, 360))))
    for i, it in b.items():
        v, f = [], []
        for (sx, sy, sz), loc, rot in it:          # broken, not sawn: pushed corners, one or two knocked off
            R_ = Matrix.LocRotScale(Vector(loc), __import__('mathutils').Euler([D(q) for q in rot]), None); n0 = len(v); k_ = [U(.35, 1.0) for _ in range(8)]
            v += [tuple(R_ @ Vector((x * sx / 2 * k_[j] * U(.8, 1.1), y * sy / 2 * k_[j] * U(.8, 1.1), z_ * sz / 2 * U(.6, 1.1)))) for j, (x, y, z_) in enumerate([(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)])]; f += [tuple(n0 + q for q in t) for t in ((0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7))]
        if it: mesh(v, f, ms[i], parent)
def scraps(parent, n, cx, cy, w, d, z, mats, s=(0.2, 0.6), pile=0.3, tilt=38):
    """Torn sheet and buckled plate."""
    for _ in range(n): a = U(0, 6.28); q = math.sqrt(RNG.random()); plate((U(*s), U(*s) * 0.7, 0.016), (cx + w / 2 * q * math.cos(a), cy + d / 2 * q * math.sin(a), z + 0.04 + pile * (1 - q) * U(0.2, 1)), pick(mats), parent, rot=(U(-tilt, tilt), U(-tilt, tilt), U(0, 360)), amp=0.05)
def notices(parent, cx, y, z, w, h, n=7, rot=0):
    """Sheets of paper pasted over each other, corners lifting."""
    g = grp(parent, (cx, y, z), (0, 0, rot))
    for i in range(n): a, b = U(0.09, 0.14), U(0.12, 0.19); o = mesh([(-a / 2, 0, -b / 2), (a / 2, 0, -b / 2 + U(0, 0.02)), (a / 2, -U(0, 0.02), b / 2), (-a / 2, 0, b / 2)], [(0, 1, 2, 3)], paper(), g, (U(-w / 2, w / 2), -0.004 - i * 0.002, U(-h / 2, h / 2)), (0, U(-7, 7), 0)); tag(o, tint=U(0.3, 0.75)); many([((a * 0.7, 0.002, 0.008), (o.location.x, -0.010 - i * 0.002, o.location.z + b * q), (0, 0, 0)) for q in (0.28, 0.12, 0.0, -0.12)], M.amark, g) if i % 2 else None
def sandbags(parent, pts, rows=3, m=None, L=0.24, h=0.085, w=0.14):
    m = m or gcan(); P_ = [Vector(p) for p in pts]
    for a, b in zip(P_, P_[1:]):
        n = max(1, round((b - a).length / L)); ang = math.degrees(math.atan2((b - a).y, (b - a).x))
        for j in range(rows):
            for i in range(n - (j % 2)): p = a.lerp(b, (i + 0.5 + 0.5 * (j % 2)) / n); tag(ball(0.5, (p.x + U(-0.01, 0.01), p.y + U(-0.015, 0.015), p.z + h * (j + 0.45)), m, parent, scale=(L * 1.05, w * U(0.9, 1.1), h * 1.35), n=12, rot=(0, U(-6, 6), ang + U(-6, 6))), tint=U(0.35, 0.65))
def folk(parent, loc, coat=None, rot=0, trousers=None, head=None, sit=False, s=None):
    """Someone standing about, 0.88 tall."""
    s = s or M; g = grp(parent, loc, (0, 0, rot)); lg = 0.0 if sit else 0.40
    if not sit: [tag(tube([(U(-0.02, 0.02), y * 0.05, 0.0), (0.0, y * 0.045, 0.24), (0, y * 0.04, 0.46)], 0.040, trousers or s.leather, g), True) for y in (-1, 1)]
    person((0, 0, lg + 0.12), g, coat or s.canvas, head or s.leather, s=s); return g
def oildrum(parent, loc, m=None, rot=(0, 0, 0), r=0.145, h=0.44, open_=False):
    g = grp(parent, loc, rot); m = m or M.gunmetal; dent(lathe([(r, 0), (r * 1.03, 0.01), (r, 0.02), (r, h * 0.33), (r * 1.04, h * 0.345), (r, h * 0.36), (r, h * 0.65), (r * 1.04, h * 0.665), (r, h * 0.68), (r, h - 0.02), (r * 1.03, h - 0.01), (r * 1.02, h)] + ([(r * 0.95, h), (r * 0.95, h * 0.7)] if open_ else [(r * 0.94, h), (r * 0.93, h - 0.015)]), m, g, n=24), 0.005, 4, 1); cyl(0.016, 0.02, (r * 0.6, 0, h), M.steel, g, n=8) if not open_ else None; return g
def spool(parent, loc, r=0.22, w=0.24, rot=(0, 0, 0)):
    """Cable drum on its side or edge, half used."""
    g = grp(parent, loc, rot); [cyl(r, 0.03, (0, 0, s * w / 2), M.wood, g, n=24, bevel=0.004) for s in (-1, 1)]; rope = [(r * 0.66 * math.cos(i * 0.5), r * 0.66 * math.sin(i * 0.5), -w * 0.42 + w * 0.84 * i / 150) for i in range(151)]; rod(rope, 0.020, M.rubber, g); cyl(r * 0.6, w, (0, 0, 0), M.ink, g, n=18, bevel=0); return g
def pallet(parent, loc, rot=0, m=None, w=0.60, d=0.50): g = grp(parent, loc, (0, 0, rot)); many([((w, 0.07, 0.010), (0, -d / 2 + 0.035 + i * (d - 0.07) / 5, 0.066), (0, 0, U(-1, 1))) for i in range(6)] + [((0.05, d, 0.05), (x * (w / 2 - 0.03), 0, 0.034), (0, 0, 0)) for x in (-1, 0, 1)], m or M.wood, g, 0.003); return g
def plateno(parent, text, loc, size=0.12, rot=(0, 0, 0), m=None, back=None):
    """Number plate: enamelled sheet with stencilled characters, screwed on."""
    g = grp(parent, loc, rot); w = size * (0.62 * len(text) + 0.5); plate((w, size * 1.5, 0.010), (0, 0, 0), back or enam(), g, amp=0.002); stencil(text, size, (0, 0, 0.008), m or M.amark, g, bold=0.003); bolts([(x * (w / 2 - 0.02), y * size * 0.6, 0.009) for x in (-1, 1) for y in (-1, 1)], M.steel, g, r=0.007, h=0.008, n=6); return g
def band(parent, w, d, loc, m=None, rot=(0, 0, 0), n=None):
    """Cobalt recognition band laid on a roof: separate worn lengths."""
    n = n or max(1, round(max(w, d) / 0.9)); g = grp(parent, loc, rot)
    for i in range(n): (plate((w / n - 0.004, d, 0.006), (-w / 2 + w * (i + 0.5) / n, U(-0.004, 0.004), 0), m or M.cobalt, g, amp=0.003, rot=(0, 0, U(-0.3, 0.3))) if w >= d else plate((w, d / n - 0.004, 0.006), (U(-0.004, 0.004), -d / 2 + d * (i + 0.5) / n, 0), m or M.cobalt, g, amp=0.003, rot=(0, 0, U(-0.3, 0.3))))
def chevrons(parent, w, h, loc, rot=(0, 0, 0), m=None, step=0.16, lean=0.5, worn=0.40):
    """Hazard stripes half scraped away: only the paint that is left."""
    def inside(u, v): x = u * w / 1.0; return abs(v) <= 0.5 * h / w and abs(u) <= 0.5 and ((x + v * w * lean * 2) / step) % 1.0 < 0.5
    R = Euler([D(a) for a in rot]).to_matrix(); g = grp(parent, loc); res = max(60, min(260, int(w / 0.007))); return rk.decal(inside, w, m or yellow(), g, lambda u, v: R @ Vector((u, v, 0.004)), res=res, worn=worn)
def streak(parent, pts, w0, w1, color='#B4AC97', name='lime', dens=0.55, wet=False, off=0.02, n=10):
    """Stain or lime curtain following a profile: pts run from the leak downward. Fades at the sides and the foot."""
    key = f'st_{name}'; P_ = [Vector(p) for p in pts]; seg = [(b - a).length for a, b in zip(P_, P_[1:])]; L = sum(seg); N = max(6, int(L / 0.08)); v, f, at = [], [], []; W = 14; sd = U(0, 90)
    for i in range(N + 1):
        t = i / N; d = t * L; j = 0
        while j < len(seg) - 1 and d > seg[j]: d -= seg[j]; j += 1
        c = P_[j].lerp(P_[j + 1], min(1, d / max(1e-6, seg[j]))); u = (P_[j + 1] - P_[j]).normalized(); nrm = Vector((1, 0, 0)).cross(u); nrm = -nrm if nrm.y > 0 or (abs(nrm.y) < 1e-4 and nrm.z < 0) else nrm; hw = lerp(w0, w1, t ** 0.7) / 2
        for q in range(W + 1): e = q / W * 2 - 1; v.append(c + nrm * off + Vector((e * hw * (1 + 0.15 * mnoise.noise(Vector((t * 5, e, sd)))), 0, 0))); at.append((1 - abs(e) ** 2.2) * min(1, t * 14) * (1 - t ** 2.5 * 0.75))
    f = [(i * (W + 1) + q, i * (W + 1) + q + 1, (i + 1) * (W + 1) + q + 1, (i + 1) * (W + 1) + q) for i in range(N) for q in range(W)]
    if key not in bpy.data.materials:
        g = rk._Nodes(key); O = g.new('NewGeometry').outputs['Position']; a = g.new('Attribute', attribute_name='a').outputs['Fac']; st = g.noise(g.new('VectorMath', O, (11, 2.0, 0.55), operation='MULTIPLY').outputs[0], 1.0, 6, 0.65); fi = g.noise(O, 14, 6, 0.7); g.put(g.bsdf.inputs['Alpha'], g.math('MULTIPLY', g.ramp(g.math('ADD', a, g.math('MULTIPLY', g.math('SUBTRACT', st, 0.5), 2.4)), 0.95 - dens * 0.8, 1.20 - dens * 0.5), 0.92 if not wet else 0.80)); c = srgb(color); g.put(g.bsdf.inputs['Base Color'], g.mix(g.ramp(fi, 0.35, 0.65), tuple(x * 0.62 for x in c[:3]) + (1,), c)); g.bsdf.inputs['Roughness'].default_value = 0.12 if wet else 0.95; g.bsdf.inputs['Specular IOR Level'].default_value = 0.8 if wet else 0.2
    o = mesh(v, f, bpy.data.materials[key], parent); ab = o.data.attributes.new('a', 'FLOAT', 'POINT'); ab.data.foreach_set('value', np.array(at, np.float32)); o.visible_shadow = False; o['set'] = 1; o['soft'] = True; return o
def lime(parent, pts, w0, w1, **kw): return streak(parent, pts, w0, w1, '#B9B19B', 'lime', kw.pop('dens', 0.55), **kw)
def drip(parent, pts, w0, w1, **kw): return streak(parent, pts, w0, w1, '#312D27', 'drip', kw.pop('dens', 0.45), **kw)
def bleedr(parent, pts, w0, w1, **kw): return streak(parent, pts, w0, w1, '#4C3122', 'bleedr', kw.pop('dens', 0.42), **kw)
def weep(parent, pts, w0, w1, **kw): return streak(parent, pts, w0, w1, '#2C3836', 'weep', kw.pop('dens', 0.75), wet=True, **kw)
def soot(parent, cx, cy, rx, ry, z=0.012):
    """Scorched ground fading out raggedly."""
    v = [(cx, cy, z)]; at = [1.3]; n = 40; f = []
    for j in range(1, 13): v += [(cx + rx * 1.3 * j / 12 * math.cos(2 * math.pi * i / n), cy + ry * 1.3 * j / 12 * math.sin(2 * math.pi * i / n), z) for i in range(n)]; at += [1.3 - 1.35 * j / 12] * n
    f = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + j * n + i, 1 + (j + 1) * n + i, 1 + (j + 1) * n + (i + 1) % n, 1 + j * n + (i + 1) % n) for j in range(11) for i in range(n)]
    if 'sootg' not in bpy.data.materials: g = rk._Nodes('sootg'); O = g.new('NewGeometry').outputs['Position']; a = g.new('Attribute', attribute_name='a').outputs['Fac']; g.bsdf.inputs['Base Color'].default_value = srgb('#191512'); g.bsdf.inputs['Roughness'].default_value = 1; g.put(g.bsdf.inputs['Alpha'], g.math('MULTIPLY', g.ramp(g.math('ADD', a, g.math('MULTIPLY', g.math('SUBTRACT', g.noise(O, 2.2, 7, 0.72), 0.5), 1.6)), 0.2, 1.0), 0.85))
    o = mesh(v, f, bpy.data.materials['sootg'], parent); ab = o.data.attributes.new('a', 'FLOAT', 'POINT'); ab.data.foreach_set('value', np.array(at, np.float32)); o.visible_shadow = False; o['soft'] = True; o['set'] = 1; return o
SILT = '#B8A88F'        # exactly the ground texture: what is banked against a wall is what the wall stands on
def silt(parent, cx, cy, rx, ry, h, rot=0.0, s=0.0): return drift(parent, cx, cy, rx, ry, h, rot, SILT, s)
def bank(parent, w, d, n=12, h=0.14, spread=0.75, sy=1.0):
    """Wind-blown silt round a footprint, deepest on the lee side, with weeds caught in it."""
    for i in range(n):
        t = (i + U(-0.45, 0.45)) / n * 2 * math.pi; c, s = math.cos(t), math.sin(t); e = max(abs(c), abs(s)); q = lerp(1, 1 / e, 0.75); b = U(0.35, 1.2) * (1.2 if c - s > 0 else 0.7); x, y = c * q * w / 2 * 0.97, s * q * d / 2 * 0.97; silt(parent, x, y, b * 1.3 * spread, b * 0.55 * spread * sy, h * b, math.degrees(math.atan2(c * d, -s * w)) + U(-18, 18), i * 3.7)
        if RNG.random() < 0.45: weeds(parent, (x + U(-0.2, 0.2), y + U(-0.1, 0.1), h * b * 0.5), U(0.08, 0.17))
def burn(r, keep=()):
    """Scorch every paint under r."""
    for o in r.children_recursive:
        if o.type in {'MESH', 'CURVE'} and not o.get('soft'):
            for m in o.data.materials:
                if m and m.name not in keep and not m.name.startswith(('drift', 'weed', 'link', 'st_', 'sootg')) and not m.get('cold'):
                    rk.char(m); m['cold'] = 1; t = m.node_tree; i = t.nodes['Principled BSDF'].inputs['Base Color']; hs = t.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = .62; hs.inputs['Value'].default_value = .88        # fire scale that has had years of rain on it
                    if i.links: t.links.new(i.links[0].from_socket, hs.inputs['Color']); t.links.new(hs.outputs[0], i)
def ragged(parent, a, b, z0, h0, h1, t, m, step=0.16, rebar=True, seed=0):
    """Broken wall from ground point a to b: jagged top between h0 and h1 above z0, bars sticking out of the break."""
    a, b = Vector((*a, 0)), Vector((*b, 0)); L = (b - a).length; n = max(3, int(L / step)); top = [(L * i / n, h0 + (h1 - h0) * min(1, max(0, 0.5 + 0.95 * mnoise.noise(Vector((i * step * 1.1, seed * 7.7, 1))) + 0.35 * mnoise.noise(Vector((i * 1.7, seed, 4)))))) for i in range(n + 1)]
    v = []; f = []
    for x, z in top: v += [(x, -t / 2, 0), (x, -t / 2 * U(0.9, 1.05), z + U(-0.02, 0.02)), (x, t / 2 * U(0.8, 1.05), z + U(-0.05, 0.05)), (x, t / 2, 0)]
    for i in range(n): q = i * 4; f += [(q, q + 4, q + 5, q + 1), (q + 1, q + 5, q + 6, q + 2), (q + 2, q + 6, q + 7, q + 3)]
    f += [(0, 1, 2, 3), (n * 4 + 3, n * 4 + 2, n * 4 + 1, n * 4)]; o = mesh(v, f, m, parent, (a.x, a.y, z0), (0, 0, math.degrees(math.atan2((b - a).y, (b - a).x)))); dent(o, 0.010, 1.4, 2)
    if rebar: g = grp(parent, (a.x, a.y, z0), (0, 0, math.degrees(math.atan2((b - a).y, (b - a).x)))); [rod([(x, 0, z - 0.1), (x + U(-0.03, 0.03), U(-0.03, 0.03), z + 0.08), (x + U(-0.12, 0.12), U(-0.12, 0.12), z + U(0.14, 0.26))], 0.007, M.oxide, g) for x, z in top[1:-1] if RNG.random() < 0.55]
    return o
def ribbon(parent, pts, w, m, off=0.012):
    """Uneven flat strip smeared along a path on a south face: grout, tar, a crack."""
    v, f = [], []; P_ = [Vector(p) for p in pts]
    for i, p in enumerate(P_): d = (P_[min(i + 1, len(P_) - 1)] - P_[max(i - 1, 0)]).normalized(); n = Vector((-d.z, 0, d.x)); h = w / 2; a, b = h * (0.7 + 0.7 * abs(mnoise.noise(Vector((i * 0.45, 3, w))))), h * (0.7 + 0.7 * abs(mnoise.noise(Vector((i * 0.5, 9, w))))); v += [p + n * a - Vector((0, off, 0)), p - n * b - Vector((0, off, 0))]
    f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(P_) - 1)]; return mesh(v, f, m, parent)
