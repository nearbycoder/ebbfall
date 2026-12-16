"""Scenery toolkit on top of ebbkit: weathered materials in world space, parametric ship hulls, carpentry, clutter, and a registry that
frames every variant and state of a prop identically (one json describes them all).

Coordinates: x east, y north, z up, metres. Anything below z = 0 is hidden by an invisible ground, so hulls can be sunk and tilted freely.
"""
import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Matrix, Vector, Euler
import ebbkit as k
from ebbkit import PAL, srgb, prism, tube, meshes, root, _finish, PPU, K
import rigs_kit as rk, gritkit as G, grit      # G: realistic parts at true scale (G.M.rust, G.plate, G.rod...). Their tint and seed are set in build()

RNG = random.Random(1)
def seed(n): RNG.seed(n)
def U(a, b): return RNG.uniform(a, b)
def pick(seq): return seq[RNG.randrange(len(seq))]
def rad(a): return math.radians(a)
def lerp(a, b, t): return a + (b - a) * t
def smooth(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# ---------------------------------------------------------------- numpy noise (for shapes)
_perm = np.random.default_rng(7).permutation(512); _grad = np.random.default_rng(8).normal(size=(512, 3)); _grad /= np.linalg.norm(_grad, axis=1, keepdims=True)
def noise3(p):
    """Gradient noise, about -0.8..0.8. p: (..., 3)."""
    p = np.asarray(p, float); i = np.floor(p).astype(int); f = p - i; w = f * f * f * (f * (f * 6 - 15) + 10); out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = _perm[(_perm[(_perm[(i[..., 0] + dx) % 512] + i[..., 1] + dy) % 512] + i[..., 2] + dz) % 512]; d = f - np.array([dx, dy, dz]); c = (_grad[h] * d).sum(-1)
                out = out + c * (w[..., 0] if dx else 1 - w[..., 0]) * (w[..., 1] if dy else 1 - w[..., 1]) * (w[..., 2] if dz else 1 - w[..., 2])
    return out * 1.6
def fbm(p, octaves=4, gain=0.5):
    p = np.asarray(p, float); s = 0; a = 1; f = 1
    for o in range(octaves): s = s + a * noise3(p * f + o * 17.3); a *= gain; f *= 2.03
    return s

# ---------------------------------------------------------------- materials
class _Nodes:
    """Tiny expression builder for shader nodes: numbers, sockets and colours can be mixed freely."""
    def __init__(s, m): m.use_nodes = True; s.t = m.node_tree; s.N = s.t.nodes; s.L = s.t.links; s.b = s.N['Principled BSDF']
    def new(s, kind, **kw):
        n = s.N.new('ShaderNode' + kind)
        for a, v in kw.items(): setattr(n, a, v)
        return n
    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.L.new(v, sock)
        else: sock.default_value = v[:3] if sock.type == 'VECTOR' and hasattr(v, '__len__') else v
    def math(s, op, a, b=0.0, clamp=False): n = s.new('Math', operation=op, use_clamp=clamp); s.put(n.inputs[0], a); s.put(n.inputs[1], b); return n.outputs[0]
    def add(s, a, b): return s.math('ADD', a, b)
    def mul(s, a, b): return s.math('MULTIPLY', a, b)
    def rng(s, x, a, b, c=0.0, d=1.0): n = s.new('MapRange', interpolation_type='SMOOTHSTEP'); [s.put(n.inputs[i], v) for i, v in enumerate((x, a, b, c, d))]; return n.outputs[0]
    def mix(s, a, b, f, mode='MIX'): n = s.new('Mix', data_type='RGBA', blend_type=mode); s.put(n.inputs[0], f); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return n.outputs[2]
    def scale(s, c, f): n = s.new('VectorMath', operation='SCALE'); s.put(n.inputs[0], c); s.put(n.inputs[3], f); return n.outputs[0]
    def vmul(s, v, xyz): n = s.new('VectorMath', operation='MULTIPLY'); s.put(n.inputs[0], v); s.put(n.inputs[1], xyz); return n.outputs[0]
    def vadd(s, v, w): n = s.new('VectorMath', operation='ADD'); s.put(n.inputs[0], v); s.put(n.inputs[1], w); return n.outputs[0]
    def noise(s, v, scale, detail=5.0, rough=0.6): n = s.new('TexNoise'); s.put(n.inputs['Vector'], v); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough; return n.outputs[0]
    def sep(s, v): n = s.new('SeparateXYZ'); s.put(n.inputs[0], v); return n.outputs
    def comb(s, x, y, z): n = s.new('CombineXYZ'); s.put(n.inputs[0], x); s.put(n.inputs[1], y); s.put(n.inputs[2], z); return n.outputs[0]

def C(c): return PAL[c] if isinstance(c, str) and c in PAL else srgb(c) if isinstance(c, str) else c
def shade(c, f, toward=None, t=0.0):
    c = C(c); c = [min(1, x * f) for x in c[:3]]
    if toward is not None: w = C(toward); c = [lerp(a, b, t) for a, b in zip(c, w)]
    return tuple(c) + (1.0,)
def low(c, k=1.0):
    """Pull any identity colour down into the worn range of grit.LOW: bright paint loses light, strong paint loses hue. Colours already in that range pass through."""
    c = C(c); s = [max(0, x) for x in c[:3]]; s = [12.92 * x if x <= .0031308 else 1.055 * x ** (1 / 2.4) - .055 for x in s]; v, m = max(s), min(s); sat = (v - m) / max(v, 1e-4)
    t = min(1, max(0, (v - .46) / .36)); u = min(1, max(0, (sat - .30) / .35)); nv = v * lerp(1, .66, t * k); ns = sat * lerp(1, .66, u * k); q = ns / max(sat, 1e-4); s = [nv * (1 - (1 - x / max(v, 1e-4)) * q) for x in s]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in s) + (1.0,)

def M(name, color, rough=0.74, metal=0.0, var=0.2, obj=0.10, fade=0.35, streak=0.45, streak_color='#4A2717', rust=0.0, wear=0.4, wear_color=None, grime=0.7,
      crust=0.35, dust=0.5, plates=None, grain=0.0, bump=0.35, scale=1.0, emit=0.0, band=None, stripes=None, strata=0.0, flecks=0.0, bevel=0.03, soot=0.65, calm=0.0, raw=False):
    """Surface that has stood outside for forty years, matched to grit.paint (same rust, soot, silt and salt) but patterned in world space, so neighbouring
    parts of a building or hull age together. Colours are pulled into the worn range by low() unless raw=True.
    var/obj: tone variation over the surface / per object. fade: sun bleach on top faces. streak: runs down walls. rust: 0..1 paint gone to primer, rust and steel.
    wear: chipped edges. grime: dark corners. soot: oily drifts. crust: salt and dried mud climbing from the ground (0..1). dust: silt pooled on flats. plates: (w, h) welded seams.
    grain: wood fibre with open splits. band: [(z, colour)...] paint above local heights. stripes: (axis, period, colour). strata: sedimentary beds. flecks: dead barnacles.
    calm: 0..1 for big flat decks and roofs, where patchy paint would read as camouflage: rust keeps to seams and edges, silt to the corners."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    fix = (lambda c: C(c)) if raw else low; m = bpy.data.materials.new(name); n = _Nodes(m); b = n.b; base = fix(color); geo = n.new('NewGeometry'); pos = geo.outputs['Position']; nor = n.sep(geo.outputs['True Normal']); p = n.sep(pos); rnd = n.new('ObjectInfo').outputs['Random']; loc = n.new('TexCoord').outputs['Object']; lp = n.sep(loc)
    up = n.rng(nor[2], 0.45, 0.95); wall = n.math('SUBTRACT', 1.0, up); broad, mid, fine, gr = n.noise(pos, 1.1 * scale, 4, .55), n.noise(pos, 4.2 * scale, 8, .72), n.noise(pos, 13 * scale, 8, .75), n.noise(pos, 46 * scale, 4, .7); col = base; hb = None
    if band:
        zz = n.add(lp[2], n.mul(n.math('SUBTRACT', mid, .5), .05))
        for z, c in band: col = n.mix(col, fix(c), n.rng(zz, z - .006, z + .006))
    if stripes: ax, per, c = stripes; col = n.mix(col, fix(c), n.math('GREATER_THAN', n.math('FRACT', n.mul(lp['xyz'.index(ax)], 1.0 / per)), 0.5))
    if strata > 0:
        zz = n.add(p[2], n.mul(n.noise(pos, 0.6, 3), 0.9)); s1 = n.noise(n.comb(0.0, 0.0, zz), 3.2, 3, 0.7); s2 = n.noise(n.comb(0.0, 0.0, zz), 11, 2, 0.6); col = n.mix(col, shade(base, 0.55), n.mul(n.rng(s1, 0.5, 0.62), strata)); col = n.mix(col, shade(base, 1.25, '#8F8068', 0.3), n.mul(n.rng(s1, 0.46, 0.36), strata * 0.8)); col = n.mix(col, shade(base, 0.35), n.mul(n.rng(s2, 0.58, 0.64), strata * 0.55)); hb = n.mul(s2, strata)
    tone = n.mul(n.mul(n.rng(broad, .3, .7, 1 - var * 1.7, 1 + var * .8), n.rng(fine, .3, .7, .82, 1.1)), n.add(1.0, n.mul(n.math('SUBTRACT', rnd, 0.5), obj * 3.4))); col = n.scale(col, tone); split = None
    if grain > 0:                                                               # wood: long fibres along the local x axis, different on every board, silvered, with open splits
        off = n.scale(n.comb(rnd, rnd, rnd), 37.0); g1 = n.noise(n.vadd(n.vmul(loc, (1.3, 24.0, 24.0)), off), 1.5, 5, 0.7); g2 = n.noise(n.vadd(n.vmul(loc, (0.7, 34.0, 34.0)), off), 1.0, 3, 0.6); col = n.scale(col, n.rng(g1, 0.30, 0.66, 1.0 - 0.55 * grain, 1.0 + 0.30 * grain)); split = n.rng(g2, .60, .66); col = n.mix(col, shade(base, .16), n.mul(split, .8 * grain)); col = n.mix(col, shade('#857F74', 1.0), n.mul(n.mul(n.rng(g1, .42, .62), n.add(.35, n.mul(up, .65))), .42 * grain))
    seam = None
    if plates:                                                                  # welded plating, projected along the dominant axis
        ax_ = n.math('ABSOLUTE', nor[0]); ay_ = n.math('ABSOLUTE', nor[1]); top = n.math('GREATER_THAN', n.math('ABSOLUTE', nor[2]), 0.72); side = n.math('GREATER_THAN', ax_, ay_)
        h = n.mix(n.comb(lp[0], lp[2], 0.0), n.comb(lp[1], lp[2], 0.0), side); h = n.mix(h, n.comb(lp[0], lp[1], 0.0), top); br = n.new('TexBrick'); n.put(br.inputs['Vector'], h); br.inputs['Color1'].default_value = (0.80, 0.80, 0.80, 1); br.inputs['Color2'].default_value = (1.12, 1.12, 1.12, 1); br.inputs['Mortar'].default_value = (0.36, 0.33, 0.31, 1); br.inputs['Scale'].default_value = 1.0; br.inputs['Mortar Size'].default_value = 0.008; br.inputs['Mortar Smooth'].default_value = 0.4; br.inputs['Brick Width'].default_value = plates[0]; br.inputs['Row Height'].default_value = plates[1]; col = n.mix(col, br.outputs[0], 0.8, 'MULTIPLY'); seam = br.outputs[1]
    if fade > 0: col = n.mix(col, shade(base, 1.2, '#A79C88', 0.5), n.mul(n.mul(up, n.rng(mid, 0.42, 0.66)), fade))
    ao = n.new('AmbientOcclusion'); ao.samples = 6; ao.inputs['Distance'].default_value = 0.24; aov = ao.outputs['AO']; cav = n.rng(aov, 0.92, 0.35)
    edge = None
    if wear > 0 or rust > 0: bev = n.new('Bevel'); bev.samples = 4; bev.inputs['Radius'].default_value = bevel; dt = n.new('VectorMath', operation='DOT_PRODUCT'); n.put(dt.inputs[0], bev.outputs[0]); n.put(dt.inputs[1], geo.outputs['True Normal']); edge = n.mul(n.rng(dt.outputs['Value'], 0.998, 0.92), n.rng(aov, .38, .62))
    gone = None
    if rust > 0:                                                                # grit.paint's failing skin: primer halo, rust bloom, some bare steel
        lim = 0.72 - 0.27 * rust; src = n.add(mid, n.mul(n.math('SUBTRACT', broad, .5), .35)); src = n.add(src, n.mul(seam, .05 + .10 * calm)) if seam is not None else src; gone = n.mul(n.rng(src, lim + .03 * calm, lim + .03 + .09 * calm), 1 - .35 * calm)
        if wear > 0: gone = n.math('MAXIMUM', gone, n.mul(edge, n.rng(fine, .62 - .26 * rust, .68 - .24 * rust)))
        rc = n.mix(C('#3B2118'), C('#80492E'), n.rng(fine, .32, .68)); rc = n.mix(rc, C('#98603C'), n.rng(gr, .52, .72)); bare = n.mix(C('#454645'), C('#74736E'), n.rng(gr, .4, .6)); under = n.mix(n.mix(bare, rc, .85 * calm), rc, n.rng(mid, .36, .62 - .12 * rust)); under = n.mix(under, shade(base, .62), .40 * calm); col = n.mix(col, under, gone); col = n.mix(col, C('#5A2E1E'), n.mul(n.mul(n.math('SUBTRACT', n.rng(src, lim - .07, lim + .01), gone, True), rust), .75 - .55 * calm))
    if streak > 0: run = n.noise(n.vmul(pos, (15.0, 15.0, 0.7)), 1.0, 4, 0.6); col = n.mix(col, C(streak_color), n.mul(n.mul(wall, n.rng(run, 0.48, 0.66)), .2 + .55 * streak)); run2 = n.noise(n.vmul(pos, (5.0, 5.0, 0.35)), 1.0, 4, 0.6); col = n.scale(col, n.math('SUBTRACT', 1.0, n.mul(n.mul(wall, n.rng(run2, .5, .68)), .4 * streak)))
    if wear > 0: chip = n.mul(edge, n.rng(fine, 0.58 - 0.2 * wear, 0.66 - 0.18 * wear)); col = n.mix(col, low(wear_color) if wear_color else C('#857F74') if grain else C('#6E6D69') if rust or metal else shade(base, 1.3, '#A79C88', .3), n.mul(chip, min(.85, 0.3 + .6 * wear)))
    if flecks > 0:                                                              # dead barnacles: pale rings, thick near the old tide line
        vo = n.new('TexVoronoi'); n.put(vo.inputs['Vector'], pos); vo.inputs['Scale'].default_value = 15.0; spot = n.mul(n.rng(vo.outputs[0], 0.36, 0.26), n.rng(vo.outputs[0], 0.05, 0.14, .25, 1)); zone = n.mul(n.rng(n.noise(pos, 1.3, 4), 0.48, 0.60), n.rng(p[2], 2.6, 0.2)); col = n.mix(col, n.mix(C('#8F8674'), C('#B5AB97'), gr), n.mul(n.mul(spot, zone), flecks))
    if grime > 0: col = n.mix(col, C('#17130F'), n.mul(n.mul(cav, n.rng(fine, .2, .6, .5, 1)), min(1, .35 + grime * .7)))
    if soot > 0: col = n.mix(col, C('#241D18'), n.mul(n.rng(n.noise(pos, 2.3, 6, .65), .50, .74), soot * .7))
    if dust > 0: dst = n.mul(n.mul(up, n.rng(aov, 1.0, .78)), n.rng(fine, .40, .60)); col = n.mix(col, C('#93836B'), n.mul(dst, min(1, .9 * dust + .15))); pool = n.mul(n.mul(up, n.rng(n.noise(pos, 1.9, 7, .7), .60 - .22 * dust, .72 - .20 * dust)), n.rng(gr, .30, .62, .35, 1)); col = n.mix(col, C('#8A7A63'), n.mul(pool, min(.8, .25 + .75 * dust) * (1 - .62 * calm)))
    if crust > 0: col = n.mix(col, n.mix(C('#8B7B64'), C('#B8AC95'), n.rng(gr, .45, .6)), n.mul(n.mul(n.rng(p[2], .75, .03), n.rng(mid, .34, .62, .15, 1)), min(.9, crust * 1.2)))
    n.put(b.inputs['Base Color'], n.mix(col, C('#6B6459'), n.mul(n.new('LightPath').outputs['Is Diffuse Ray'], .85))); b.inputs['Metallic'].default_value = metal;    # seen by bounced light everything is dull sand-grey, or a rusty hull dyes the silt beside it pink n.put(b.inputs['Roughness'], n.rng(fine, 0.3, 0.7, max(0.05, rough - 0.14), min(1, rough + 0.14))); b.inputs['Specular IOR Level'].default_value = .35
    if bump > 0:
        h = n.add(n.add(n.mul(broad, .9), n.mul(mid, .6)), n.mul(gr, .16)); h = n.math('SUBTRACT', h, n.mul(gone, .3)) if gone is not None else h; h = n.math('SUBTRACT', n.add(h, n.mul(g1, .5)), n.mul(split, .8)) if grain > 0 else h; h = n.add(h, n.mul(hb, .8)) if hb is not None else h; h = n.add(h, n.mul(seam, .35)) if seam is not None else h
        bp = n.new('Bump'); bp.inputs['Strength'].default_value = min(1, .3 + bump * .6); bp.inputs['Distance'].default_value = 0.06; n.put(bp.inputs['Height'], h); n.L.new(bp.outputs[0], b.inputs['Normal'])
    if emit > 0: b.inputs['Emission Color'].default_value = C(color); b.inputs['Emission Strength'].default_value = emit
    return m
def cloth(name, color, rough=1.0, stain=.6, fade=.45, stripes=None, raw=False, panels=None):
    """Sun-rotted canvas, sacking or washing: tide marks, mildew, patches of bleached thread."""
    return M(name, color, rough=rough, var=.28, obj=.12, wear=0, rust=0, streak=.35, streak_color='#3A3026', grime=.75, fade=fade, dust=.25, crust=.25, soot=stain, bump=.5, stripes=stripes, raw=raw, plates=panels)

def glow(name, color, strength=1.5, halo=None):
    """Lamp lens: emission plus the colour itself so it stays saturated."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); n = _Nodes(m); n.b.inputs['Base Color'].default_value = C(color); n.b.inputs['Roughness'].default_value = 0.3; n.b.inputs['Emission Color'].default_value = C(color); n.b.inputs['Emission Strength'].default_value = strength; return m

# the shared material library, created on demand so every script gets the same Freehold and Authority look. Colours are grit.LOW's, used as they are.
LIB = dict(
    plank=dict(color='#7B6F5D', rough=0.95, grain=1.0, obj=0.22, wear=0.3, fade=0.25, streak=.3, streak_color='#2B221B'), plank_grey=dict(color='#8A857A', rough=0.95, grain=1.0, obj=0.22, wear=0.3, fade=0.2, streak=.3, streak_color='#2E2A26'),
    plank_dark=dict(color='#51453A', rough=0.95, grain=1.0, obj=0.22, wear=0.35, fade=0.25, streak=.2, streak_color='#1E1814'), pile=dict(color='#564C41', rough=0.95, grain=0.9, obj=0.18, wear=0.25, fade=0.3, crust=0.7, flecks=0.6, streak=.3, streak_color='#1F1A16'),
    rustp=dict(color='#7C412F', rust=0.72), cream=dict(color='#968E7D', rust=0.6, streak=.55), teal=dict(color='#3E5552', rust=0.62),
    brass=dict(color='#7C643A', rust=0.5), oxide=dict(color='#5C3020', rough=0.88, var=0.3, rust=0.85, fade=0.2),
    steel=dict(color='#6B6E6D', rough=0.5, metal=0.5, rust=0.45, fade=0.1), dark=dict(color='#2F3233', rough=0.55, metal=0.4, rust=0.4, fade=0.15), black=dict(color='#17191B', rough=0.85, wear=0.2, fade=0.1, streak=.1, dust=.25),
    rubber=dict(color='#26262A', rough=0.95, wear=0.1, fade=0.25, dust=0.4, streak=.1, crust=.6, soot=.3), rope=dict(color='#746650', rough=0.98, var=0.3, wear=0, streak=.1, dust=.2), canvas=dict(color='#7F7860', rough=1.0, var=0.25, wear=0, fade=0.35, streak=0.35, streak_color='#3A3026', bump=.5, soot=.6),
    ceramic=dict(color='#A3A6A3', rough=0.6, var=0.14, obj=0.06, fade=0.2, rust=0.40, streak=0.5, soot=.55), ceramic_in=dict(color='#7F8482', rough=0.65, var=0.14, fade=0.15, rust=0.40, streak=0.5, soot=.6),
    cobalt=dict(color='#3A466A', rough=0.6, var=0.2, fade=0.45, rust=0.5, streak=0.35), gunmetal=dict(color='#3B3F42', rough=0.5, metal=0.45, rust=0.35, fade=0.1), concrete=dict(color='#7C7A73', rough=0.96, var=0.25, streak=0.6, streak_color='#2E2A25', wear=0.35, wear_color='#A9A498', fade=0.25, bump=0.6, soot=.7),
    salt=dict(color='#C9C0B0', rough=0.8, var=0.16, wear=0, grime=0.4, fade=0, bump=0.6, streak=.15, soot=.15, dust=.2, crust=0), bone=dict(color='#A79D88', rough=0.85, var=0.25, wear=0.3, wear_color='#C9C0AC', fade=0.2, grime=0.85, crust=0.5, bump=0.5, streak=.35, streak_color='#4A3D2E', soot=.35), leaf=dict(color='#4E5A38', rough=0.85, var=0.3, obj=0.3, wear=0, fade=0.2, grime=0.5), soil=dict(color='#3A2F25', rough=1, var=0.3, wear=0, streak=0),
    glass=dict(color='#1B2A2F', rough=0.12, var=0.1, wear=0, fade=0, grime=0.2, dust=.3, streak=.2, soot=.3, bump=0, crust=0), red=dict(color='#7A2A20', rust=0.5), burnt=dict(color='#26211D', rough=0.95, var=0.4, wear=0.3, wear_color='#6C6258', rust=0.4, dust=0.45, fade=0.1, bump=0.5, soot=.8),
    net=dict(color='#434A42', rough=1.0, var=0.3, obj=0.2, wear=0, fade=0.3, streak=.2), silt=dict(color='#8B7E6A', rough=1.0, var=0.12, wear=0, fade=0, grime=0.3, bump=0.4, streak=0, soot=.12, dust=0, crust=0), pebble=dict(color='#6A645A', rough=.95, obj=.3, wear=.2, streak=0, dust=.3))
for _d in LIB.values(): _d['raw'] = True
def L(name, **over):
    """Library material, optionally with overrides (then pass a distinct `key`). An overridden colour goes through low()."""
    key = over.pop('key', None); d = dict(LIB[name]); d.update(over)
    if 'color' in over and 'raw' not in over: d['raw'] = False
    return M(key or name, d.pop('color'), **d)
def lit():
    """An oil lamp behind dirty glass: warm low in the pane, smoked and dim at the edges. The bright core must stay this pale yellow: PropSprite finds lit Freehold glass by it (linear g over .62-.78, r - b over .50-.66) and makes it glow at night."""
    if 'lit' in bpy.data.materials: return bpy.data.materials['lit']
    m = bpy.data.materials.new('lit'); n = _Nodes(m); tc = n.new('TexCoord'); g = n.sep(tc.outputs['Generated']); pos = n.new('NewGeometry').outputs['Position']; d = n.math('SQRT', n.add(n.math('POWER', n.math('SUBTRACT', g[0], .55), 2.0), n.math('POWER', n.math('SUBTRACT', g[2], .38), 2.0))); k_ = n.mul(n.mul(n.rng(d, .64, .20, .16, 1.0), n.rng(n.noise(pos, 11, 4, .7), .30, .48, .62, 1.0)), n.rng(n.new('ObjectInfo').outputs['Random'], .0, .6, .80, 1.0)); col = n.mix(C('#9A4E16'), C('#FFDC84'), k_)
    n.b.inputs['Base Color'].default_value = C('#3A2A1A'); n.b.inputs['Roughness'].default_value = .3; n.put(n.b.inputs['Emission Color'], col); n.put(n.b.inputs['Emission Strength'], n.rng(k_, 0, 1, .12, 1.12)); return m
def unlit(): return M('unlit', '#1E2322', rough=0.25, wear=0, rust=0, dust=.35, bump=0, crust=0, raw=True)
def cool(): return glow('cool', '#BFE4FF', 1.2)
def amber(): return glow('amber', '#FFA62B', 1.6)

# ---------------------------------------------------------------- fast primitives (same signatures as ebbkit, no operators)
def _mesh(v, f, m, parent, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, smooth_=True, seg=2):
    me = bpy.data.meshes.new('m'); me.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(map(int, q)) for q in f]); me.update(); o = bpy.data.objects.new('m', me); bpy.context.scene.collection.objects.link(o); _finish(o, m, parent, loc, rot, bevel, seg)
    if not smooth_: [setattr(p, 'use_smooth', False) for p in me.polygons]
    return o
def _orient(loc, rot, base):
    """World matrix for a primitive first turned onto its axis, then rotated, then moved."""
    return Matrix.Translation(loc) @ Euler([rad(a) for a in rot]).to_matrix().to_4x4() @ Euler([rad(a) for a in base]).to_matrix().to_4x4()
def box(size, loc, m, parent, rot=(0, 0, 0), bevel=0.008, taper=(1, 1)): return k.box(size, loc, m, parent, rot, min(bevel, min(size) * 0.4), taper)
def cyl(r, h, loc, m, parent, axis='Z', rot=(0, 0, 0), bevel=0.006, verts=20, r2=None, caps=True):
    r2 = r if r2 is None else r2; a = np.arange(verts) * 2 * math.pi / verts; v = [(r * math.cos(t), r * math.sin(t), -h / 2) for t in a] + [(r2 * math.cos(t), r2 * math.sin(t), h / 2) for t in a]; f = [(i, (i + 1) % verts, verts + (i + 1) % verts, verts + i) for i in range(verts)]
    if caps: f += [tuple(reversed(range(verts))), tuple(range(verts, 2 * verts))]
    o = _mesh(v, f, m, parent, bevel=min(bevel, r * 0.4, h * 0.4)); o.matrix_basis = _orient(loc, rot, {'Z': (0, 0, 0), 'X': (0, 90, 0), 'Y': (-90, 0, 0)}[axis]); return o
def sph(r, loc, m, parent, scale=(1, 1, 1), seg=20, rot=(0, 0, 0)): o = surf(lambda u, v: (r * np.cos(u * 2 * math.pi) * np.sin(v * math.pi), r * np.sin(u * 2 * math.pi) * np.sin(v * math.pi), -r * np.cos(v * math.pi)), seg, seg // 2, m, parent, loc, rot, closed=True); o.scale = scale; return o
def torus(R, r, loc, m, parent, axis='Z', rot=(0, 0, 0), seg=26, seg2=8): o = surf(lambda u, v: ((R + r * np.cos(v * 2 * math.pi)) * np.cos(u * 2 * math.pi), (R + r * np.cos(v * 2 * math.pi)) * np.sin(u * 2 * math.pi), r * np.sin(v * 2 * math.pi)), seg, seg2, m, parent, closed=True); o.matrix_basis = _orient(loc, rot, {'Z': (0, 0, 0), 'X': (0, 90, 0), 'Y': (90, 0, 0)}[axis]); return o
def surf(fn, nu, nv, m, parent, loc=(0, 0, 0), rot=(0, 0, 0), closed=False, solid=0.0, cut=None, flip=False):
    """Surface from fn(u, v) -> (x, y, z) with arrays in 0..1. closed: u wraps. cut(x, y, z) -> field, positive where material is gone (torn plating)."""
    us = np.arange(nu) / nu if closed else np.linspace(0, 1, nu + 1); vs = np.linspace(0, 1, nv + 1); u, v = np.meshgrid(us, vs); x, y, z = [np.broadcast_to(np.asarray(a, float), u.shape) for a in fn(u, v)]; n = len(us); P = np.stack([x, y, z], -1).reshape(-1, 3); f = []; c = P.reshape(nv + 1, n, 3)
    quads = [((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)) for j in range(nv) for i in range(nu)]
    if cut is not None:                                                         # clip along the zero line of the field, so torn edges are smooth at any resolution
        F = np.broadcast_to(np.asarray(cut(P[:, 0], P[:, 1], P[:, 2]), float), (len(P),)); pts = [tuple(p) for p in P]; made = {}; out = []
        def edge(a, b):
            key = (min(a, b), max(a, b))
            if key not in made: t = F[a] / (F[a] - F[b]); made[key] = len(pts); pts.append(tuple(P[a] + (P[b] - P[a]) * t))
            return made[key]
        for q in quads:
            g = [F[c] > 0 for c in q]
            if not any(g): out.append(q); continue
            if all(g): continue
            poly = []
            for a, b in zip(q, q[1:] + q[:1]):
                if F[a] <= 0: poly.append(a)
                if (F[a] > 0) != (F[b] > 0): poly.append(edge(a, b))
            if len(set(poly)) > 2: out.append(tuple(dict.fromkeys(poly)))
        P, quads = pts, out
    f = [q[::-1] if flip else q for q in quads]
    o = _mesh(P, f, m, parent, loc, rot)
    if cut is None: at = o.data.attributes.new('st', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', np.stack([u, v, u * 0], -1).reshape(-1).astype(np.float32))      # for patterns that follow the surface
    if solid: s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = solid; s.offset = 0
    return o
def beam(a, b, w, h, m, parent, bevel=0.006, roll=0.0):
    """Rectangular bar between two points."""
    a, b = Vector(a), Vector(b); d = b - a; o = k.box((d.length, w, h), (0, 0, 0), m, parent, bevel=min(bevel, w * 0.3, h * 0.3)); q = d.to_track_quat('X', 'Z'); o.matrix_basis = Matrix.Translation((a + b) / 2) @ q.to_matrix().to_4x4() @ Matrix.Rotation(rad(roll), 4, 'X'); return o
def rbox(size, loc, m, parent, r=0.2, rot=(0, 0, 0), taper=(1, 1), seg=4): o = k.box(size, loc, m, parent, rot, min(r, min(size) * .48), taper); o.modifiers['b'].segments = seg; return o
def rod(a, b, r, m, parent, r2=None, verts=10): a, b = Vector(a), Vector(b); d = b - a; o = cyl(r, d.length, (0, 0, 0), m, parent, bevel=0, verts=verts, r2=r2); o.matrix_basis = Matrix.Translation((a + b) / 2) @ d.to_track_quat('Z', 'X').to_matrix().to_4x4(); return o
def group(parent, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0): e = root('g'); e.parent = parent; e.location = loc; e.rotation_euler = [rad(a) for a in rot]; e.scale = (scale,) * 3 if not hasattr(scale, '__len__') else scale; return e
def dots(points, r, m, parent, normal=(0, 0, 1), flat=0.6):
    """Many rivets or bolts as one mesh. points in local space, domes facing `normal`."""
    q = Vector(normal).to_track_quat('Z', 'X').to_matrix(); ring = [(math.cos(t), math.sin(t)) for t in np.arange(6) * math.pi / 3]; tpl = [Vector((x * r, y * r, 0)) for x, y in ring] + [Vector((x * r * 0.6, y * r * 0.6, r * flat)) for x, y in ring]; v = []; f = []
    for p in points: o = len(v); v += [Vector(p) + q @ t for t in tpl]; f += [(o + i, o + (i + 1) % 6, o + 6 + (i + 1) % 6, o + 6 + i) for i in range(6)] + [tuple(o + 6 + i for i in range(6))]
    return _mesh(v, f, m, parent)
def line(a, b, n): return [tuple(lerp(p, q, i / max(1, n - 1)) for p, q in zip(a, b)) for i in range(n)]
def sag(a, b, drop, n=12): return [(lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t) - drop * 4 * t * (1 - t)) for t in [i / n for i in range(n + 1)]]
def cable(pts, r, m, parent, n=7):
    """Slack rope or hose: smooth curve through the points."""
    P_ = [Vector(p) for p in pts]; P_ = [P_[0]] + P_ + [P_[-1]]; out = []
    for a, b, c, d in zip(P_, P_[1:], P_[2:], P_[3:]): out += [tuple(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)) for t in (i / n for i in range(n))]
    tube([(x, y, max(z, r * .6) if min(q[2] for q in pts) >= 0 else z) for x, y, z in out + [tuple(P_[-1])]], r, m, parent)
FONT = None
def label(text, size, loc, m, parent, rot=(0, 0, 0), depth=0.01):
    """Painted lettering. Uses the game's own display font when present."""
    c = bpy.data.curves.new('t', 'FONT'); c.body = text; c.size = size; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = depth; d = os.path.join(k.ROOT, 'game/Assets/Ebbfall/Resources/UI/Fonts'); fs = sorted(f for f in (os.listdir(d) if os.path.isdir(d) else []) if f.lower().startswith('bigshoulders') and f.endswith('.ttf'))
    if fs: c.font = bpy.data.fonts.load(os.path.join(d, fs[0]), check_existing=True)
    o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); n = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(n); me.materials.clear(); me.materials.append(m); n.location = loc; n.rotation_euler = [rad(a) for a in rot]; n.parent = parent; return n

# ---------------------------------------------------------------- ground contact
GROUND_GAIN = (0.970, 1.038, 1.150)      # set so a flat sunlit patch comes out of the render and the grade at the brightness of the real ground texture
GROUND_LIFT = (0.022, 0.004, 0.0)      # part of it given back as light, so banked sand in shade is as dark as the game draws shaded ground, no darker
GROUND_LOST = (0.085, 0.060, 0.0)      # skylight given back where a hull or wall hides the sky
def _ground_tex(n, pos, name='silt'):
    """The game's own ground texture laid in world space (12 x 12 units a tile): sand banked on a prop is then the same sand it stands on."""
    im = bpy.data.images.load(f'{k.ART}/Ground/{name}.png', check_existing=True); t = n.new('TexImage'); t.image = im; t.extension = 'REPEAT'; n.put(t.inputs[0], n.vmul(pos, (1 / 12, 1 / 12, 0))); return n.vmul(t.outputs[0], GROUND_GAIN)
def _drift_mat(color, deep=False):
    key = 'drift' + str(color) + ('deep' if deep else '')
    if key in bpy.data.materials: return bpy.data.materials[key]
    m = bpy.data.materials.new(key); n = _Nodes(m); pos = n.new('NewGeometry').outputs['Position']; at = n.new('Attribute', attribute_name='a').outputs['Fac']; nz = n.noise(pos, 5, 8, 0.75); fine = n.noise(pos, 34, 4, .7); al = n.rng(n.add(at, n.add(n.mul(n.math('SUBTRACT', nz, 0.5), 1.0), n.mul(n.math('SUBTRACT', fine, .5), .55))), 0.10, 0.34)
    tex = _ground_tex(n, pos); col = tex if color == '#B8A88F' else n.mix(tex, C(color), .6); col = n.scale(col, n.add(.82, n.mul(n.add(nz, fine), .18))); n.put(n.b.inputs['Base Color'], col); n.b.inputs['Roughness'].default_value = 1.0; n.b.inputs['Specular IOR Level'].default_value = .0; n.put(n.b.inputs['Alpha'], al); ao = n.new('AmbientOcclusion'); ao.samples = 10; ao.inputs['Distance'].default_value = 4.0; lost = n.math('SUBTRACT', 1.0, ao.outputs['AO']); n.put(n.b.inputs['Emission Color'], n.vadd(n.vmul(col, GROUND_LIFT), n.vadd(n.scale(n.vmul(col, GROUND_LOST), lost), n.scale(n.vmul(col, (.03, .05, .10)), n.math('POWER', lost, 3.0))))); n.b.inputs['Emission Strength'].default_value = 0.0 if deep else 1.0      # the game's flat shadow knows nothing of a hull blocking the sky, so give that light back
    bp = n.new('Bump'); bp.inputs['Strength'].default_value = 0.8; bp.inputs['Distance'].default_value = 0.05; n.put(bp.inputs['Height'], n.add(nz, n.mul(fine, .6))); n.L.new(bp.outputs[0], n.b.inputs['Normal']); return m
def drift(parent, cx, cy, rx, ry, h, rot=0.0, color='#B8A88F', s=0.0):
    """Windblown silt banked against something, with a rippled crust. Breaks up into grains at the rim, casts no shadow."""
    h = h * .72; nu, nv = 48, 14; t = np.linspace(0, 2 * math.pi, nu, endpoint=False); v = [(0, 0, h)]; a = [1.0]
    for j in range(1, nv + 1):
        q = j / nv; wob = 1 + 0.30 * noise3(np.stack([np.cos(t) * 1.6 + s, np.sin(t) * 1.6 - s, np.full(nu, cx + cy * 1.7 + s)], -1)); x = np.cos(t) * rx * q * wob; y = np.sin(t) * ry * q * wob; rip = .012 * (1 - q) * np.sin((x * .8 + y * 1.1) * 15 + 2 * noise3(np.stack([x * 2, y * 2, np.full(nu, s)], -1))); z = h * (1 - q * q) ** 1.5 * (1 + 0.16 * noise3(np.stack([x * 1.6, y * 1.6, np.full(nu, s + 3.1)], -1))) + rip + 0.004; v += list(zip(x, y, z)); a += [1 - q] * nu
    f = [(0, 1 + i, 1 + (i + 1) % nu) for i in range(nu)] + [(1 + j * nu + i, 1 + (j + 1) * nu + i, 1 + (j + 1) * nu + (i + 1) % nu, 1 + j * nu + (i + 1) % nu) for j in range(nv - 1) for i in range(nu)]
    o = _mesh(v, f, _drift_mat(color), parent, (cx, cy, 0), (0, 0, rot)); at = o.data.attributes.new('a', 'FLOAT', 'POINT'); at.data.foreach_set('value', np.array(a, np.float32)); o.visible_shadow = False; o.visible_diffuse = False; o['soft'] = True; return o
def heap(o):
    """Give a surface the very sand of the ground texture: silt lying inside a hull or on a deck."""
    o.data.materials.clear(); o.data.materials.append(_drift_mat('#B8A88F', True)); at = o.data.attributes.new('a', 'FLOAT', 'POINT'); at.data.foreach_set('value', np.full(len(o.data.vertices), 2.0, np.float32)); return o
def skirt(parent, w, d, h=0.28, n=9, color='#B8A88F', spread=0.7):
    """Ring of small drifts round a w x d footprint."""
    for i in range(n):
        t = (i + U(-.45, .45)) / n * 2 * math.pi; c, s = math.cos(t), math.sin(t); e = max(abs(c), abs(s)); sq = lerp(1, 1 / e, 0.6); big = U(.35, 1.25) * (1.15 if c - s > 0 else .8)           # the lee side collects more
        drift(parent, c * sq * w / 2 * .88, s * sq * d / 2 * .88, big * 1.45 * spread, big * .72 * spread, h * big * 1.15, math.degrees(math.atan2(c * d, -s * w)) + U(-24, 24), color, i * 3.7)
def pebbles(parent, n, w, d, m=None, size=(0.02, 0.06), inner=0.8):
    """Broken stone and shingle kicked up round a footprint."""
    for i in range(n): t = U(0, 2 * math.pi); q = U(inner, 1.15); r = U(*size); o = box((r * 2, r * U(1.0, 1.7), r * U(.7, 1.2)), (math.cos(t) * w / 2 * q, math.sin(t) * d / 2 * q, r * .3), m or L('pebble'), parent, (U(-30, 30), U(-30, 30), U(0, 180)), r * .4, (U(.5, .9), U(.5, .9)))

# ---------------------------------------------------------------- construction at true scale: one unit is two metres, so a plank is 0.09 wide, a door 1.05 tall
def wob(a): return U(-a, a)
def boards(parent, x0, x1, y0, y1, z, m, w=0.10, t=0.022, along='x', gap=0.010, missing=0.0, jitter=0.006, rag=.05):
    """Plank floor: uneven ends, sprung boards, gaps."""
    a0, a1, b0, b1 = (x0, x1, y0, y1) if along == 'x' else (y0, y1, x0, x1); n = max(1, round((b1 - b0) / w)); w = (b1 - b0) / n; ms = m if isinstance(m, (list, tuple)) else [m]
    for i in range(n):
        if RNG.random() < missing: continue
        c = b0 + (i + .5) * w; e0, e1 = a0 + U(-rag, .03), a1 + U(-.03, rag); cuts = [e0, e1]
        if e1 - e0 > 1.7: cuts = [e0, lerp(e0, e1, U(.3, .7)), e1]                                                      # nobody owns planks that long: butt joints
        for a, b in zip(cuts, cuts[1:]):
            if RNG.random() < missing * .6: continue
            sz = (b - a - .008, w - gap * U(.5, 1.8), t); p = ((a + b) / 2, c, z + wob(jitter)) if along == 'x' else (c, (a + b) / 2, z + wob(jitter)); box(sz, p, pick(ms), parent, (wob(2.0), wob(.6), (0 if along == 'x' else 90) + wob(.7)), 0.004)
def siding(parent, a, b, z0, z1, m, w=0.095, t=0.018, vertical=True, missing=0.0, gap=0.010, ragged=.035):
    """Plank wall from ground point a to b between heights z0 and z1. Boards are separate, split, lapped and crooked. m may be a list to mix timbers."""
    ax, ay = a; bx, by = b; Lw = math.hypot(bx - ax, by - ay); ang = math.degrees(math.atan2(by - ay, bx - ax)); ms = m if isinstance(m, (list, tuple)) else [m]; nx, ny = (by - ay) / Lw, -(bx - ax) / Lw
    if vertical:
        n = max(1, round(Lw / w)); ww = Lw / n
        for i in range(n):
            if RNG.random() < missing: continue
            q = (i + .5) / n; top = z1 + wob(ragged); bot = z0 + U(-.01, ragged); out = wob(.006); o = box((top - bot, ww - gap * U(.3, 2.0), t), (0, 0, 0), pick(ms), parent, bevel=0.004); o.matrix_basis = Matrix.Translation((lerp(ax, bx, q) + nx * out, lerp(ay, by, q) + ny * out, (bot + top) / 2)) @ Matrix.Rotation(rad(ang), 4, 'Z') @ Matrix.Rotation(rad(90 + wob(1.2)), 4, 'X') @ Matrix.Rotation(rad(90 + wob(1.3)), 4, 'Z')
    else:
        n = max(1, round((z1 - z0) / w)); hh = (z1 - z0) / n
        for i in range(n):
            cuts = [0, 1] if Lw < 1.4 else [0, U(.3, .7), 1]
            for c0, c1 in zip(cuts, cuts[1:]):
                if RNG.random() < missing: continue
                q = (c0 + c1) / 2; out = wob(.005); box((Lw * (c1 - c0) + wob(.02), t, hh + .012), (lerp(ax, bx, q) + nx * out, lerp(ay, by, q) + ny * out, z0 + (i + .5) * hh), pick(ms), parent, (9 + wob(3), wob(.7), ang), 0.004)
def sheet(parent, w, d, loc, m, rot=(0, 0, 0), wave=0.062, amp=0.010, holes=0.0, bend=.03, lift=.03):
    """Corrugated iron, ridges running along local y: dented, kinked, a corner lifted, rusted through where holes > 0."""
    s = U(0, 90); nu = max(8, round(w / wave * 5)); nv = max(5, round(d / .11)); cu, cv = pick((-1, 1)), pick((-1, 1)); lf = U(.2, 1) * lift
    def fn(u, v): x, y = (u - .5) * w, (v - .5) * d; dn = noise3(np.stack([x * 1.5, y * 1.5, np.full_like(x, s)], -1)); flat = 1 - .75 * np.clip(noise3(np.stack([x * 2.7, y * 2.7, np.full_like(x, s + 5)], -1)) * 2.4 - .5, 0, 1); return x, y + .012 * noise3(np.stack([x * 5, y * 0, np.full_like(x, s)], -1)), amp * flat * np.sin(u * w / wave * 2 * math.pi) + bend * dn + lf * np.clip((2 * u - 1) * cu, 0, 1) ** 3 * np.clip((2 * v - 1) * cv, 0, 1) ** 3
    cut = None
    if holes: cut = lambda x, y, z: fbm(np.stack([x * 4.2, y * 3.0, np.full_like(x, s + 9)], -1), 3) - (.95 - .55 * holes) - 1.1 * np.minimum(np.minimum(w / 2 - np.abs(x), d / 2 - np.abs(y)), .28)
    o = surf(fn, nu, nv, m, parent, solid=0.006, cut=cut); o.matrix_basis = _orient(loc, rot, (0, 0, 0)); return o
def tin_roof(parent, w, d, loc, rot, mats, sw=0.40, over=0.05, rows=None, holes=.35, missing=.0, battens=True, sag_=0.0):
    """Roof of scavenged corrugated sheets on battens, ridges down the slope (local y): lapped rows, mismatched lengths, rust holes, the odd gap showing the laths."""
    g = group(parent, loc, rot); n = max(1, round(w / sw)); s = w / n; rows = rows or max(1, round(d / .85)); ld = d / rows
    if battens: [beam((-w / 2 + .03, y + wob(.01), -.035), (w / 2 - .03, y + wob(.01), -.035 + wob(.008)), .035, .025, L('plank_dark'), g, .004) for y in np.linspace(-d / 2 + .05, d / 2 - .05, rows * 2 + 1)]; [beam((x, -d / 2 - .03, -.075), (x, d / 2, -.075), .04, .05, L('plank_dark'), g, .004) for x in np.linspace(-w / 2 + .05, w / 2 - .05, max(2, round(w / .6)))]
    for r_ in range(rows):
        for i in range(n):
            if RNG.random() < missing: continue
            x, y = (i + .5) * s - w / 2, (r_ + .5) * ld - d / 2; sheet(g, s + over + wob(.02), ld + .10 + wob(.05), (x + wob(.012), y + wob(.03), .006 + .010 * (i % 2) + .014 * r_ + U(0, .006)), pick(mats), (wob(.9) + .7, wob(.8), wob(1.6)), holes=holes * U(0, 1.3) if RNG.random() < .6 else 0)
    return g
def rail(parent, pts, m, h=0.5, bars=2, r=0.008, post=.62, pr=0.010, rope=None):
    """Hand rail. Steel by default; rope=True hangs the top line slack, rope='all' hangs every line. Posts lean."""
    for a, b in zip(pts, pts[1:]):
        a, b = Vector(a), Vector(b); n = max(1, round((b - a).length / post)); ps = [a.lerp(b, i / n) for i in range(n + 1)]; tp = [p + Vector((wob(.02), wob(.02), h * U(.97, 1.04))) for p in ps]
        for p, q in zip(ps, tp): rod(p, q, pr, m, parent, verts=6, r2=pr * .9)
        for j in range(bars):
            q = (j + 1) / bars * (1 if bars > 1 else 1) * .96; P_ = [p.lerp(t, q) for p, t in zip(ps, tp)]
            if rope and j == bars - 1 or rope == 'all': [tube(sag(tuple(u), tuple(v), U(.02, .07), 6), r, L('rope'), parent) for u, v in zip(P_, P_[1:])]
            else: [rod(u, v, r, m, parent, verts=6) for u, v in zip(P_, P_[1:])]
def ladder(parent, a, b, m, w=0.22, r=0.013, step=0.15, side=(1, 0, 0)):
    a, b, s = Vector(a), Vector(b), Vector(side).normalized() * w / 2; rod(a - s, b - s, r, m, parent, verts=6); rod(a + s, b + s, r, m, parent, verts=6); n = int((b - a).length / step)
    for i in range(1, n): p = a.lerp(b, i / n); rod(p - s * 1.08 + Vector((0, 0, wob(.012))), p + s * 1.08 + Vector((0, 0, wob(.012))), r * 0.8, m, parent, verts=6)
def lattice(parent, a, b, w, m, r=0.02, bays=6, w2=None, brace=0.6, square=True):
    """Four-legged lattice boom or mast from a to b."""
    a, b = Vector(a), Vector(b); d = (b - a).normalized(); q = d.to_track_quat('Z', 'Y').to_matrix(); w2 = w if w2 is None else w2; cs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    P = [[a.lerp(b, i / bays) + q @ Vector((x * lerp(w, w2, i / bays) / 2, y * lerp(w, w2, i / bays) / 2, 0)) for x, y in cs] for i in range(bays + 1)]
    for c in range(4): rod(P[0][c], P[-1][c], r, m, parent, verts=8)
    for i in range(bays):
        for c in range(4):
            c2 = (c + 1) % 4; rod(P[i + 1][c], P[i + 1][c2], r * brace, m, parent, verts=6); rod(P[i][c], P[i + 1][c2], r * brace, m, parent, verts=6) if (i + c) % 2 else rod(P[i][c2], P[i + 1][c], r * brace, m, parent, verts=6)
    return P
def window(parent, loc, w, h, frame, on=True, rot=0, bars=1, rows=2, odd=.25):
    """Small-paned window on a wall whose outside faces -y before rotation. Some panes are cracked out and boarded."""
    g = group(parent, loc, (0, 0, rot)); box((w, 0.03, h), (0, .005, 0), L('black', key='void', dust=0), g, bevel=0); t = min(0.022, w * .12)
    for s in (-1, 1): box((t, 0.04, h + 2 * t), (s * (w + t) / 2, -0.012, 0), frame, g, (0, wob(1), 0), 0.003); box((w + 2.6 * t, 0.04 if s < 0 else 0.055, t), (0, -0.012, s * (h + t) / 2), frame, g, (0, wob(1), 0), 0.003)
    nb = bars + 1
    for i in range(nb):
        for j in range(rows): c = RNG.random(); box((w / nb - .008, .008, h / rows - .008), ((i + .5) / nb * w - w / 2, -.014, (j + .5) / rows * h - h / 2), L('plank') if c < odd * .5 else (lit() if on and c > odd * .5 else unlit()), g, bevel=0)
    [box((0.010, 0.02, h), ((i + 1) / nb * w - w / 2, -0.022, 0), frame, g, bevel=0) for i in range(bars)]; [box((w, 0.02, .010), (0, -0.022, (j + 1) / rows * h - h / 2), frame, g, bevel=0) for j in range(rows - 1)]; return g
def porthole(parent, loc, r, frame, on=True, rot=(90, 0, 0)):
    """Deadlight: thin bolted ring, recessed glass."""
    g = group(parent, loc, rot); G.lathe([(r * .86, -.01), (r * .88, .022), (r * 1.18, .018), (r * 1.2, 0)], frame, g, n=22); cyl(r * 0.9, 0.012, (0, 0, 0.002), lit() if on else unlit(), g, verts=20, bevel=0); dots([(r * 1.06 * math.cos(a), r * 1.06 * math.sin(a), .02) for a in np.arange(8) * math.pi / 4], .007, L('dark'), g); return g
def lamp(parent, loc, m, r=0.045, on=True, hang=0.0, cage=True):
    """Caged bulkhead lamp or hurricane lantern."""
    r = min(r, .05); x, y, z = loc; rod((x, y, z + (hang or r * 2)), (x, y, z + r), 0.005, m, parent, verts=5); sph(r * .62, loc, lit() if on else unlit(), parent, (1, 1, 1.25), 10); cyl(r * 1.15, r * 0.5, (x, y, z + r * 1.0), m, parent, r2=r * 0.35, verts=12, bevel=0); cyl(r * .8, r * .4, (x, y, z - r * .95), m, parent, verts=10, bevel=0)
    if cage: [rod((x + math.cos(a) * r * .8, y + math.sin(a) * r * .8, z - r * .9), (x + math.cos(a) * r * .8, y + math.sin(a) * r * .8, z + r * .9), .004, m, parent, verts=4) for a in (.8, 2.4, 3.9, 5.5)]
def bulbs(parent, a, b, drop, n, wire=None, r=0.018, colors=None):
    """A few weak bulbs on a bare wire."""
    pts = sag(a, b, drop, 14); tube(pts, 0.005, wire or L('black'), parent)
    for i in range(n): q = (i + 1) / (n + 1) + wob(.02); p = (lerp(a[0], b[0], q), lerp(a[1], b[1], q), lerp(a[2], b[2], q) - drop * 4 * q * (1 - q) - .02); sph(min(r, .02), p, lit() if RNG.random() > .3 else unlit(), parent, seg=8); cyl(.012, .02, (p[0], p[1], p[2] + .02), L('black'), parent, verts=6, bevel=0)
WASH = ('#8F8A7B', '#6E5148', '#56605F', '#7E7768', '#6B6F72', '#75604A', '#9A9484')
def clothes(): return [cloth('wash%d' % i, c, stain=.3, fade=.5) for i, c in enumerate(WASH)]
def hang(parent, w, h, m, kind='sheet', sway=.05):
    """One piece of washing hanging from the local origin along x, with real folds."""
    ph = U(0, 9); f = lambda u, v, a=.014: a * np.sin(u * w * 42 + ph + 2 * v) * (1.1 - v) + a * .7 * np.sin(u * w * 17 + ph * 2) + sway * (1 - v) ** 2 + .02 * np.sin(v * 5 + ph)
    if kind == 'sheet': return surf(lambda u, v: ((u - .5) * w * (1 - .05 * np.sin(v * 3)), f(u, v), (v - 1) * h * (1 + .06 * np.sin(u * 9 + ph))), 26, 10, m, parent, solid=.004)
    if kind == 'shirt': surf(lambda u, v: ((u - .5) * w * (.62 + .10 * (1 - v)), f(u, v, .010), (v - 1) * h), 16, 9, m, parent, solid=.004); [surf(lambda u, v, s=s: (s * (w * .29 + u * w * .15 + .02 * (1 - v)), f(u, v, .008) + .01, (v - 1) * h * .78 - u * .03), 5, 8, m, parent, solid=.004) for s in (-1, 1)]
    if kind == 'trousers': [surf(lambda u, v, s=s: (s * (w * .04 + u * w * .30), f(u, v, .010) + s * .006, (v - 1) * h), 9, 9, m, parent, solid=.004) for s in (-1, 1)]; surf(lambda u, v: ((u - .5) * w * .68, f(u, v, .006), (v - 1) * h * .22), 10, 3, m, parent, solid=.006)
def washing(parent, a, b, drop, mats, n=5, size=(0.22, 0.42)):
    """Laundry on a sagging line."""
    tube(sag(a, b, drop, 16), 0.006, L('rope'), parent); a_, b_ = Vector(a), Vector(b); d = b_ - a_; ang = math.degrees(math.atan2(d.y, d.x)); q = U(.03, .08)
    for i in range(n):
        kind = pick(('sheet', 'shirt', 'shirt', 'trousers', 'sheet')); W = U(*size) * (1.15 if kind == 'sheet' else .95); w = W / max(.3, d.length); c = q + w / 2
        if c + w / 2 > 0.98: break
        p = a_.lerp(b_, c); p.z -= drop * 4 * c * (1 - c); g = group(parent, tuple(p), (0, wob(3), ang + wob(2))); hang(g, W, {'sheet': U(.28, .5), 'shirt': U(.30, .38), 'trousers': U(.42, .52)}[kind], pick(mats), kind, U(.02, .09)); q = c + w / 2 + U(.01, .07) / max(1, d.length)
def flag(parent, base, L_, h, m, wave=0.05, swallow=0.25, droop=0.35, phase=0.0, dirx=1):
    """Rag of cloth lifting from a pole point, frayed at the fly. Built at the top edge."""
    nz = lambda v: noise3(np.stack([v * 9, v * 0 + phase, v * 0], -1)); return surf(lambda u, v: (dirx * u * L_ * (1 - .18 * u * np.abs(nz(v)) * 2 - swallow * u ** 6 * (1 - np.abs(v - .5) * 2)), wave * np.sin(u * 8 + phase + v * 2) * (.3 + u) - .22 * u * L_, (v - 1) * h * (1 - .22 * u) - droop * L_ * u ** 1.4 + .02 * np.sin(u * 13 + v * 4)), 30, 12, m, parent, loc=base, solid=0.004)
def plant(parent, loc, r=0.12, n=11, m=None, flower=None):
    """Salt-burnt greens in a pot."""
    m = m or L('leaf')
    for i in range(n):
        t = U(0, 2 * math.pi); l = r * U(.6, 1.3); up_ = U(.4, 1.2) * r; w = r * .20; c, s = math.cos(t), math.sin(t)
        surf(lambda u, v: (loc[0] + c * l * u - s * (v - .5) * w * np.sin(u * 3.0 + .14), loc[1] + s * l * u + c * (v - .5) * w * np.sin(u * 3.0 + .14), loc[2] + up_ * np.sin(u * 2.4)), 5, 2, m, parent, solid=0.004)
def planter(parent, loc, w, d, h=0.14, m=None, rot=0, n=5, flower=None): g = group(parent, loc, (0, 0, rot)); box((w, d, h), (0, 0, h / 2), m or L('plank'), g, bevel=.006); box((w - .04, d - .04, .02), (0, 0, h - .004), L('soil'), g, bevel=0); [plant(g, (lerp(-w / 2 + .08, w / 2 - .08, (i + .5) / n), wob(.1) * d, h), min(w / n, d) * U(.4, .7), 8) for i in range(n)]; return g

def deckhouse(g, loc, w, d, h, wall, roof, n=3, win=(.22, .22), on=False, over=.05, door=True, zwin=.66, sides=True, broken=.4, rot=0, rows=1, port=False):
    """Welded steel superstructure with a flat roof: thin plate, framed lights, a dogged door, rivets, drip rails. The front faces -y. Returns its frame (z = 0 at the sill)."""
    e = group(g, loc, (0, 0, rot)); st = L('dark'); void = L('black', key='void', dust=0); G.dent(box((w, d, h), (0, 0, h / 2), wall, e, bevel=.008), .010, 2.2, 5, U(0, 40)); box((w + .03, d + .03, .035), (0, 0, .018), roof, e, bevel=.004); G.dent(box((w + over * 2, d + over * 2, .022), (0, 0, h + .012), roof, e, bevel=.004), .010, 2.0, 5, U(0, 40))
    [box((w + over * 2 + .01, .012, .035), (0, sy * (d / 2 + over), h + .018), roof, e, bevel=.002) for sy in (-1, 1)]; [box((.012, d + over * 2, .035), (sx * (w / 2 + over), 0, h + .018), roof, e, bevel=.002) for sx in (-1, 1)]
    for x in np.arange(-w / 2 + .5, w / 2 - .1, .62): box((.008, .006, h - .04), (x, -d / 2 - .004, h / 2), L('oxide'), e, bevel=0)
    dots([(x, -d / 2 - .006, h - .05) for x in np.arange(-w / 2 + .04, w / 2, .075)], .008, st, e, (0, -1, 0)); dots([(x, y, h + .025) for x in np.arange(-w / 2, w / 2 + .01, .10) for y in (-d / 2 - over * .3, d / 2 + over * .3)], .007, st, e)
    def light(x, y, z, a):
        q = group(e, (x, y, z), (0, 0, a)); bad = RNG.random() < broken
        if port: porthole(q, (0, -.006, 0), win[0] * .42, st, (on is True or bool(on and RNG.random() < on)) and not bad); return
        box((win[0] + .03, .02, win[1] + .03), (0, -.002, 0), st, q, bevel=.004); box((win[0], .016, win[1]), (0, -.008, 0), void if bad else lit() if on is True or (on and RNG.random() < on) else L('glass'), q, bevel=.002); box((win[0] + .07, .035, .010), (0, -.016, win[1] / 2 + .035), roof, q, (wob(3), wob(2), 0), .002)
        if bad and not on: [box((U(.02, .07), .006, U(.02, .08)), (wob(win[0] * .4), -.010, win[1] * pick((-.4, .4))), L('glass'), q, (0, U(0, 90), 0), 0) for _ in range(3)]
    slots = n + (1 if door else 0); dr = pick(range(slots)) if door == 'any' else slots - 1
    for i in range(slots):
        px = -w / 2 + (i + .5) * w / slots
        if door and i == dr: dh = min(.96, h * .86); box((.46, .012, dh + .05), (px, -d / 2 - .004, dh / 2 + .04), st, e, bevel=.004); box((.42, .022, dh), (px + (.03 if RNG.random() < .5 else 0), -d / 2 - .012, dh / 2 + .04), wall, e, (0, 0, wob(2)), .012); [box((.05, .02, .016), (px + sx * .20, -d / 2 - .028, .04 + dh * q), st, e, (0, wob(30), 0), .002) for sx in (-1, 1) for q in (.2, .5, .8)]; box((.5, .05, .03), (px, -d / 2 - .02, .03), st, e, bevel=.004)
        elif n: light(px, -d / 2 - .004, h * zwin, 0)
    if sides: m_ = max(1, round(d / .62)); [light(sx * (w / 2 + .004), (j + .5) / m_ * d - d / 2, h * zwin, 90 * sx) for sx in (-1, 1) for j in range(m_)]
    return e
def container(g, L_=3.0, w=1.2, h=1.28, m='rustp', loc=(0, 0, 0), rot=0, doors=1, skip=()):
    """Twenty-foot shipping box at true scale: pressed side panels, corner castings, rail and post frame, barred doors. doors: +1 east end, -1 west end, 0 none."""
    e = group(g, loc, (0, 0, rot)); c = L(m, key='box_' + m, rust=.75) if isinstance(m, str) else m; dk = L('dark'); z0 = .05; box((L_ - .08, w - .08, h - .08), (0, 0, h / 2), L('black', key='void', dust=0), e, bevel=0); pw = lambda t: np.clip(np.sin(t) * 2.2, -1, 1)
    for sy in (-1, 1):
        if sy in skip: continue
        s = U(0, 50); surf(lambda u, v: ((u - .5) * (L_ - .10), sy * (w / 2 - .022 + .013 * pw((u * (L_ - .1)) / .14 * 6.283) - .035 * np.clip(noise3(np.stack([u * 4 + s, v * 2, u * 0], -1)) * 2 - .35, 0, 1)), z0 + v * (h - .09)), round(L_ / .14 * 6), 7, c, e, solid=.006)
    s = U(0, 50); surf(lambda u, v: ((u - .5) * (L_ - .06), (v - .5) * (w - .06), h - .012 + .006 * pw(u * L_ / .16 * 6.283) - .028 * np.clip(noise3(np.stack([u * 3 + s, v * 2, u * 0], -1)) * 2 - .2, 0, 1)), round(L_ / .16 * 6), 10, c, e, solid=.006)
    for sy in (-1, 1): [box((L_, .05, .055), (0, sy * (w / 2 - .025), z), c, e, bevel=.004) for z in (.05, h - .025)]
    for sx in (-1, 1): [box((.06, .06, h), (sx * (L_ / 2 - .03), sy * (w / 2 - .03), h / 2), c, e, bevel=.004) for sy in (-1, 1)]; [box((.05, w, .055), (sx * (L_ / 2 - .025), 0, z), c, e, bevel=.004) for z in (.05, h - .025)]; [box((.088, .075, .06), (sx * (L_ / 2 - .040), sy * (w / 2 - .034), z), dk, e, bevel=.006) for sy in (-1, 1) for z in (.03, h - .026)]
    for sx in (-1, 1):
        if sx == doors: [box((.018, w / 2 - .06, h - .12), (sx * (L_ / 2 - .015), sy * (w / 4 - .014), h / 2), c, e, bevel=.004) for sy in (-1, 1)]; [rod((sx * (L_ / 2 + .010), y, .08), (sx * (L_ / 2 + .010), y, h - .07), .009, L('steel'), e, verts=6) for y in (-w * .36, -w * .12, w * .12, w * .36)]
        else: surf(lambda u, v: (sx * (L_ / 2 - .020 + .012 * pw(u * w / .14 * 6.283)), (u - .5) * (w - .10), z0 + v * (h - .09)), 40, 3, c, e, solid=.006)
    return e

TIN = dict(g=dict(color='#777A77', rust=.62, metal=.35, rough=.55, streak=.5), o=dict(color='#5A3524', rust=.95, streak=.4), r=dict(color='#74412F', rust=.75), t=dict(color='#45554F', rust=.7), w=dict(color='#8D8778', rust=.62, streak=.6), k=dict(color='#2E2D2B', rust=.35, rough=.8))
def tins(keys):
    """Corrugated iron by letter: g galvanised, o rusted out, r old red lead, t bilge green, w dirty white, k tarred."""
    return [M('tin_' + q, TIN[q]['color'], raw=True, dust=.45, **{a: b for a, b in TIN[q].items() if a != 'color'}) for q in keys]
# ---- pieces of a Freehold house
def doorway(g, loc, m=None, w=.46, h=1.03, rot=0, ajar=0, frame=None):
    """Ledged plank door, 1.05 units tall, in a crooked frame with a dark gap behind it. Faces -y before rotation."""
    e = group(g, loc, (0, 0, rot)); f = frame or L('plank_dark'); m = m or L('plank'); box((w + .02, .03, h + .01), (0, .01, h / 2), L('black', key='void', dust=0), e, bevel=0); [box((.05, .05, h + .05), (s * (w / 2 + .025), -.005, h / 2 + .01), f, e, (0, wob(1.2), 0), .005) for s in (-1, 1)]; box((w + .14, .055, .055), (0, -.005, h + .045), f, e, (0, wob(1.5), 0), .005)
    d = group(e, (-w / 2 + .01, -.012, 0), (0, wob(.7), -ajar)); n = 5; [box((w / n - .010, .018, h - .03 + wob(.012)), ((i + .5) * w / n, -.006 + wob(.003), h / 2), m, d, bevel=.003) for i in range(n)]; [box((w - .03, .014, .055), (w / 2, -.022, h * q), f, d, (0, wob(.8), 0), .003) for q in (.18, .80)]; beam((.04, -.022, h * .22), (w - .05, -.022, h * .76), .012, .05, f, d, .003); [box((w * .55, .008, .022), (w * .28, -.032, h * q), L('oxide'), d, bevel=0) for q in (.18, .80)]; box((.03, .02, .012), (w * .86, -.03, h * .48), L('steel'), d, bevel=.002)
    box((w + .10, .12, .035), (0, -.06, .0), f, e, (wob(2), wob(1), 0), .006); return e
def flue(g, base, h=.55, r=.034, lean=(0, 0), m=None, guys=True):
    """Stovepipe in jointed lengths with a tin cowl, tar flashing and wire stays."""
    m = m or L('oxide'); x, y, z = base; n = 3; p = [(x + lean[0] * q ** 1.5 + wob(.006) * (q > 0), y + lean[1] * q ** 1.5, z + h * q) for q in np.linspace(0, 1, n + 1)]; tube(p, r, m, g); [torus(r * 1.08, .005, q, L('dark'), g, seg=14, seg2=5) for q in p[1:-1]]; t = p[-1]; cyl(r * .85, .01, (t[0], t[1], t[2] + .002), L('black'), g, verts=12, bevel=0); [rod((t[0] + math.cos(a) * r, t[1] + math.sin(a) * r, t[2] - .01), (t[0] + math.cos(a) * r * 1.5, t[1] + math.sin(a) * r * 1.5, t[2] + .05), .004, L('dark'), g, verts=4) for a in (0, 2.1, 4.2)]; cyl(r * 2.0, .035, (t[0], t[1], t[2] + .065), m, g, r2=.01, verts=12, bevel=0, rot=(wob(8), wob(8), 0)); cyl(r * 2.4, .03, (x, y, z), L('black', key='tar', rough=.7), g, r2=r * 1.2, verts=12, bevel=0)
    if guys: q = p[-2]; [tube([q, (x + math.cos(a) * h * .6, y + math.sin(a) * h * .6, z + .02)], .0035, L('dark'), g) for a in (.5, 2.6, 4.6)]
def butt(parent, loc, r=.16, h=.46, m=None, full=True, rot=0):
    """Coopered water butt: bulged staves, rusty hoops, black water, a dipper."""
    g = group(parent, loc, (0, 0, rot)); m = m or L('plank_grey'); n = 14
    for i in range(n):
        a = (i + .5) / n * 2 * math.pi; w = 2 * math.pi * r / n - .004; surf(lambda u, v, a=a: ((r * (1 + .13 * np.sin(v * math.pi))) * np.cos(a + (u - .5) * .42), (r * (1 + .13 * np.sin(v * math.pi))) * np.sin(a + (u - .5) * .42), v * (h + wob(.006))), 2, 6, m, g, solid=.014)
    [torus(r * q, .006, (0, 0, h * z), L('oxide'), g, seg=22, seg2=5) for z, q in ((.10, 1.05), (.36, 1.125), (.66, 1.125), (.92, 1.05))]; cyl(r * .95, .01, (0, 0, h * .84), M('stillwater', '#1A2426', rough=.06, wear=0, streak=0, dust=.15, bump=0, crust=0, raw=True) if full else L('black'), g, verts=18, bevel=0); return g
def watertank(g, loc, r_=.2, h=.4, m=None): return butt(g, loc, r_, h, m)
def solar(g, loc, w=.5, d=.34, rot=(24, 0, 0)):
    """Cracked salvaged panel on angle iron."""
    s = group(g, loc, rot); pv = M('pv', '#161D2B', rough=.18, var=.15, wear=0, fade=0, grime=.3, dust=.6, plates=(.085, .085), bump=0, raw=True, crust=0, rust=0); box((w, d, .016), (0, 0, 0), L('steel'), s, bevel=.003); box((w - .03, d - .03, .006), (0, 0, .009), pv, s, bevel=0); [rod((sx * w * .4, d * .4, 0), (sx * w * .4, d * .3, -d * .42), .007, L('dark'), s, verts=5) for sx in (-1, 1)]
def tarpatch(g, w, d, loc, rot=(0, 0, 0), m=None, battens=2):
    """Tarred canvas tacked over a leak and held with laths."""
    e = group(g, loc, rot); s = U(0, 50); m = m or cloth('tarcloth', '#2A2825', stain=.8, fade=.2, raw=True); surf(lambda u, v: ((u - .5) * w * (1 + .05 * np.sin(v * 9 + s)), (v - .5) * d * (1 + .05 * np.sin(u * 8 + s)), (.004 + .008 * noise3(np.stack([u * 5, v * 5, u * 0 + s], -1))) - .03 * np.maximum(0, np.maximum(np.abs(u - .5), np.abs(v - .5)) - .44) * 6), 16, 14, m, e, solid=.004); [box((w * .96, .022, .010), (wob(.02), (i + .5) / battens * d - d / 2, .016), L('plank'), e, (0, 0, wob(3)), .003) for i in range(battens)]; return e
def sailcloth(g, c, m, drop=.10, s=0.0, nu=34, nv=22, scallop=.05, ties=True, patches=0, belly=1.0):
    """Cloth stretched between four corner points (sw, se, ne, nw): belly, creases running from the corners, pulled-in edges, rope ties."""
    P_ = [np.array(q, float) for q in c]
    def fn(u, v):
        eu, ev = 4 * u * (1 - u), 4 * v * (1 - v); uu = u + scallop * (.5 - u) * 2 * ev * np.abs(2 * u - 1) ** 3; vv = v + scallop * (.5 - v) * 2 * eu * np.abs(2 * v - 1) ** 3; p = [P_[0][i] * (1 - uu) * (1 - vv) + P_[1][i] * uu * (1 - vv) + P_[2][i] * uu * vv + P_[3][i] * (1 - uu) * vv for i in range(3)]; z = p[2] - drop * belly * (eu * ev) ** .8 - drop * .25 * (eu + ev) * (1 - np.abs(eu - ev))
        for cu, cv in ((0, 0), (1, 0), (1, 1), (0, 1)): a = np.arctan2(np.abs(v - cv) + 1e-4, np.abs(u - cu) + 1e-4); rr = np.hypot(u - cu, v - cv); z = z + .016 * np.sin(a * 17 + s + cu * 2) * np.exp(-((rr - .22) / .20) ** 2)
        return p[0], p[1], z + .014 * noise3(np.stack([u * 6 + s, v * 5, u * 0], -1)) + .004 * np.sin(u * 60 + 4 * noise3(np.stack([u * 3, v * 3, u * 0 + s], -1)))
    o = surf(fn, nu, nv, m, g, solid=.005)
    for i in range(patches):                                                    # mends: odd scraps, each cut and turned its own way, close to the colour of the sail
        a, b = (i + U(.15, .75)) / patches, U(.14, .72); w, h, t = U(.08, .18), U(.12, .28), U(-.16, .16); j = [(wob(.18), wob(.18)) for _ in range(4)]; asp = max(.4, np.linalg.norm(P_[1] - P_[0]) / max(.2, np.linalg.norm(P_[3] - P_[0]))); mm = pick([cloth('patch_dk', '#5A5446', stain=.6, raw=True), cloth('patch_br', '#665443', stain=.6, raw=True), cloth('patch_gy', '#6B6A5F', stain=.6, raw=True)])
        def pf(u, v): x = (u - .5) + (j[0][0] * (1 - u) + j[1][0] * u) * (v - .5); y = (v - .5) + (j[2][1] * (1 - v) + j[3][1] * v) * (u - .5); x, y = x * math.cos(t) - y * math.sin(t), x * math.sin(t) + y * math.cos(t); q = fn(np.clip(a + x * w, .02, .98), np.clip(b + y * h, .02, .98)); return q[0], q[1], q[2] + .0035
        surf(pf, 9, 9, mm, g); ring = [(u_, v_) for a_, b_ in (((0, 0), (1, 0)), ((1, 0), (1, 1)), ((1, 1), (0, 1)), ((0, 1), (0, 0))) for u_, v_ in [(a_[0] + (b_[0] - a_[0]) * q_, a_[1] + (b_[1] - a_[1]) * q_) for q_ in (0, .25, .5, .75)]]; tube([tuple(float(c_) for c_ in pf(np.float64(x_), np.float64(y_))) for x_, y_ in ring + ring[:1]], .0035, L('rope'), g)
    return o
def netmat(name, color='#4B5046', n=(34, 20), line=.22):
    """Knotted mesh: a see-through grid that follows the surface's own u, v."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = cloth(name, color, stain=.4); q = _Nodes(m); at = q.new('Attribute', attribute_name='st').outputs['Vector']; s = q.sep(at); w = q.mul(q.math('SUBTRACT', q.noise(at, 7, 3), .5), 1.6); a = q.add(q.mul(s[0], n[0]), w); b = q.add(q.mul(s[1], n[1]), w); f = lambda x: q.math('LESS_THAN', q.math('ABSOLUTE', q.math('SUBTRACT', q.math('FRACT', x), .5)), line / 2); al = q.math('MAXIMUM', f(q.add(a, b)), f(q.math('SUBTRACT', a, b))); al = q.math('MAXIMUM', al, q.math('LESS_THAN', q.math('ABSOLUTE', q.math('SUBTRACT', s[1], .5)), -.1)); q.put(m.node_tree.nodes['Principled BSDF'].inputs['Alpha'], al); return m
def netheap(g, loc, r=.3, h=.14, m=None, floats=6, sy=.75):
    """Net dumped in a pile, corks and all."""
    m = m or cloth('netpile', '#454B41', stain=.7); s = U(0, 90); surf(lambda u, v: (loc[0] + np.cos(u * 6.283) * r * v * (1 + .16 * np.sin(u * 6.283 * 3 + s)), loc[1] + np.sin(u * 6.283) * r * sy * v * (1 + .16 * np.sin(u * 6.283 * 4 + s)), loc[2] + np.maximum(.004, h * (1 - v ** 2.4) * (1 + .5 * noise3(np.stack([np.cos(u * 6.283) * v * 3, np.sin(u * 6.283) * v * 3, v * 0 + s], -1))) + .020 * np.sin(u * 50 + v * 23 + s) * v * (1 - v) * 2)), 60, 16, m, g, closed=True)
    for i in range(4): a = U(0, 6.28); cable([(loc[0] + math.cos(a + j * .55) * r * U(.35, .95), loc[1] + math.sin(a + j * .55) * r * sy * U(.35, .95), loc[2] + h * U(.3, 1.0)) for j in range(6)], .008, L('rope'), g, 4)
    [sph(.022, (loc[0] + math.cos(a) * r * q, loc[1] + math.sin(a) * r * sy * q, loc[2] + h * (1.02 - q * .7)), L('plank') if i % 3 else L('rustp'), g, (1, 1, .8), 8) for i, (a, q) in enumerate([(U(0, 6.28), U(.3, .9)) for _ in range(floats)])]
def pallet(g, loc, w=.6, d=.5, rot=0, m=None): e = group(g, loc, (0, 0, rot)); m = m or L('plank_grey'); [box((.05, d, .045), (x, 0, .025), L('plank_dark'), e, bevel=.004) for x in (-w / 2 + .03, 0, w / 2 - .03)]; n = round(d / .085); [box((w + wob(.02), .06, .012), (wob(.006), (i + .5) / n * d - d / 2, .054), m, e, (0, 0, wob(1.5)), .003) for i in range(n) if RNG.random() > .1]; return e
def planks(g, loc, n=5, L_=1.0, rot=0, m=None, w=.08, t=.018):
    """Loose stack of salvaged boards."""
    e = group(g, loc, (0, 0, rot)); [box((L_ * U(.6, 1.1), w * U(.7, 1.2), t), (wob(.08), wob(w * .8) * (1 + n / 8), t * (.5 + i * .75)), m or pick([L('plank'), L('plank_grey'), L('plank_dark')]), e, (wob(2), wob(1.5), wob(7)), .004) for i in range(n)]; return e
def bricks(g, loc, n, r, m=None, s=(.11, .053, .035)): [box(s, (loc[0] + wob(r), loc[1] + wob(r), loc[2] + .018 + U(0, .02)), m or brickm(), g, (wob(14), wob(14), U(0, 180)), .004) for _ in range(n)]
def brickm(): return M('loosebrick', '#6A4436', rough=.95, var=.3, obj=.3, wear=.5, raw=True)
def sack(g, loc, s=(.30, .20, .10), m=None, rot=(0, 0, 0), sd=0):
    """Filled sack: a pillow with squared corners, stitched ears, a slumped belly and creases pulling in from the seams."""
    a, b, c = [x / 2 for x in s]; q = U(0, 80); pw = lambda t, e: np.sign(t) * np.abs(t) ** e; slump = U(-.10, .10)
    def fn(u, v):
        t, ph = u * 6.283, (v - .5) * math.pi; cx, cy = pw(np.cos(t), .42), pw(np.sin(t), .50); ring = np.cos(ph) ** .30; x, y = cx * ring, cy * ring; z = np.sin(ph); n = noise3(np.stack([x * 1.6 + q, y * 1.6, z * .8], -1)); w = noise3(np.stack([x * 7 + q, y * 5, z * 4], -1)); ear = np.abs(x) ** 6; side = 1 - .10 * np.abs(x) ** 2 + .05 * ear
        crease = .05 * np.sin(y * 13 + q) * np.abs(x) ** 2 + .035 * np.sin(x * 17 + q) * np.abs(y) ** 3; thick = (1 - .62 * np.abs(x) ** 5) * (1 - .45 * np.abs(y) ** 5) * (1 + .22 * n + slump * x); return x * a * (1 + .05 * n), y * b * side * (1 + .06 * n), c * pw(z, .75) * thick + c * crease + c * .06 * w - c * .12 * (np.abs(x) < .3) * (z > 0)
    return surf(fn, 44, 18, m or cloth('sacking', '#6F634C', stain=.7), g, loc, rot, closed=True)

# ---------------------------------------------------------------- clutter (also props in their own right)
def tyre(parent, loc, r=0.18, w=0.09, axis='Z', rot=(0, 0, 0)):
    """Bald truck tyre: hollow carcass, worn blocks, sidewall rib."""
    g = group(parent); g.matrix_basis = _orient(loc, rot, {'Z': (0, 0, 0), 'X': (0, 90, 0), 'Y': (90, 0, 0)}[axis]); m = L('rubber'); h = w / 2; sq = U(.94, 1.0)
    o = G.lathe([(r * .60, -h * .72), (r * .66, -h * .92), (r * .82, -h), (r * .93, -h * .86), (r * .975, -h * .5), (r * .985, 0), (r * .975, h * .5), (r * .93, h * .86), (r * .82, h), (r * .66, h * .92), (r * .60, h * .72), (r * .66, h * .62), (r * .84, h * .5), (r * .88, 0), (r * .84, -h * .5), (r * .66, -h * .62)], m, g, n=36, closed=True); o.scale = (1, sq, 1); n = 34; G.many([((r * .07, r * .05, h * .66), (math.cos(t) * r * .962, math.sin(t) * r * .962 * sq, sd * h * .42), (0, 0, math.degrees(t) + sd * 12)) for i in range(n) for sd in (-1, 1) for t in [(i + (sd > 0) * .5) / n * 2 * math.pi]], m, g, bevel=0); G.torus(r * .74, r * .012, (0, 0, h * .97), m, g, n=30, seg=5); return g
def drum(parent, loc, m, r=0.145, h=0.44, rot=(0, 0, 0), lid=None, band=None, dent=.010, open_=False):
    """200 litre drum: rolled rims, two swages, bungs, dents."""
    g = group(parent, loc, rot); e = r * .045; prof = [(0.001, 0), (r * .97, 0), (r * 1.02, e), (r, e * 2), (r, h * .33 - e), (r * 1.035, h * .33), (r, h * .33 + e), (r, h * .66 - e), (r * 1.035, h * .66), (r, h * .66 + e), (r, h - e * 2), (r * 1.02, h - e), (r * .99, h), (r * .95, h), (r * .95, h - e * 2), (0.001, h - e * 2 if not open_ else h * .3)]; o = G.lathe(prof, m, g, n=30)
    if dent: G.dent(o, dent * r / .145, 4.5 / (r / .145), 1, U(0, 60))
    if lid and not open_: cyl(r * .93, .006, (0, 0, h - e * 1.6), lid, g, verts=24, bevel=0)
    if not open_: cyl(r * .15, .016, (r * .55, r * .2, h - e * 1.2), L('steel'), g, verts=8, bevel=.003); cyl(r * .09, .012, (-r * .6, -r * .1, h - e * 1.4), L('steel'), g, verts=8, bevel=.002)
    if band: G.lathe([(r * 1.004, h * .37), (r * 1.004, h * .62)], band, g, n=30, cap=False)
    return g
def jerrycan(parent, loc, m, rot=(0, 0, 0)): g = group(parent, loc, rot); G.can((0, 0, 0), g, m, size=(.075, .16, .20)); return g
def crate(parent, loc, s=(0.40, 0.32, 0.28), m=None, rot=0, lid=True, strap=None, frame=None, gap=.010):
    """Slatted fish or stores box with corner battens, a sprung slat or two."""
    g = group(parent, loc, (0, 0, rot)); w, d, h = s; m = m or L('plank'); f = frame or m; t = .014; box((w - .05, d - .05, h * (.94 if lid else .35)), (0, 0, h * (.47 if lid else .18)), L('black'), g, bevel=0); n = max(2, round(h / .085))
    for i in range(n): z = (i + .5) * h / n; hh = h / n - gap; [box((w + wob(.008), t, hh), (wob(.004), sy * (d / 2 - t / 2), z), m, g, (wob(1), wob(1), 0), .003) for sy in (-1, 1)]; [box((d, t, hh), (sx * (w / 2 - t / 2), 0, z), m, g, (0, wob(1), 90), .003) for sx in (-1, 1)]
    for sx in (-1, 1):
        for sy in (-1, 1): box((.036, .012, h + .01), (sx * (w / 2 - .03), sy * (d / 2 + .005), h / 2), f, g, bevel=.003); box((.012, .036, h + .01), (sx * (w / 2 + .005), sy * (d / 2 - .03), h / 2), f, g, bevel=.003)
    if lid: n = max(3, round(d / .085)); [box((w + wob(.012), d / n - gap, t), (wob(.005), (i + .5) * d / n - d / 2, h + t / 2), m, g, (wob(1.2), wob(1), wob(1.2)), .003) for i in range(n) if RNG.random() > .04]; [box((.040, d + .006, t), (sx * w * .36, 0, h + t * 1.5), f, g, (0, 0, wob(1.5)), .003) for sx in (-1, 1)]
    if strap: [cable([(sx * w * .2, -d / 2 - .012, .02), (sx * w * .2 + wob(.01), -d / 2 - .010, h), (sx * w * .2, 0, h + .042), (sx * w * .2 + wob(.01), d / 2 + .010, h), (sx * w * .2, d / 2 + .012, .02)], .008, strap, g, 4) for sx in (-1, 1)]
    return g
def coil(parent, loc, r=0.13, m=None, turns=4, t=0.011): t = min(t, .016); g = group(parent, loc, (wob(5), wob(5), U(0, 360))); G.rope_coil((0, 0, 0), r, g, m or L('rope'), turns, t); return g
def lifebuoy(parent, loc, r=0.15, rot=(0, 0, 0)):
    """Sun-cracked cork ring, its red bands nearly gone."""
    g = group(parent, loc, rot); w, c = cloth('buoyw', '#8A8372', stain=.5, raw=True), cloth('buoyr', '#6B3A2D', stain=.5, raw=True); q = r * .22; [G.torus(r, q * (1.04 if j % 2 else 1), (0, 0, 0), c if j % 2 else w, g, n=5, a0=j * 45 - (12 if j % 2 else 32), a1=j * 45 + (12 if j % 2 else 32), seg=9) for j in range(8)]; G.torus(r + q, .006, (0, 0, 0), L('rope'), g, n=22, seg=5); return g
def fender(parent, loc, m=None, h=0.26, r=0.055): r = min(r, .07); sph(r, loc, m or L('rustp'), parent, (1, 1, h / r / 2), 12); rod((loc[0], loc[1], loc[2] + h / 2), (loc[0], loc[1], loc[2] + h / 2 + .2), .006, L('rope'), parent, verts=5)
def bollard(parent, loc, m, s=1.0):
    """Mooring bitts: two short posts with a lip on a bed plate, rope-polished."""
    s *= .62; x, y, z = loc; [G.lathe([(.085 * s, 0), (.078 * s, .05 * s), (.072 * s, .24 * s), (.10 * s, .27 * s), (.10 * s, .31 * s), (.04 * s, .335 * s), (.001, .335 * s)], m, parent, (x + dx * s, y, z), n=16) for dx in (-.16, .16)]; box((.55 * s, .24 * s, .025 * s), (x, y, z + .01 * s), m, parent, bevel=.004); dots([(x + a * .24 * s, y + b * .09 * s, z + .024 * s) for a in (-1, 0, 1) for b in (-1, 1)], .011 * s + .003, m, parent)
def vent(parent, loc, m, h=0.4, r=0.07, face=0):
    """Cowl ventilator: rolled sheet trunk, bell mouth, dark throat."""
    g = group(parent, loc, (0, wob(4), face)); r = min(r, .10); n = 12; path = [(0, 0, 0), (0, 0, h * .55), (0, 0, h * .80)] + [(r * 1.3 * (1 - math.cos(a)), 0, h * .80 + r * 1.3 * math.sin(a)) for a in np.linspace(.2, 1.35, 5)]; o = G.tube(path, r, m, g); [setattr(p, 'radius', 1 + .75 * max(0, (i - 2) / 5) ** 1.5) for i, p in enumerate(o.data.splines[0].points)]; e = Vector(path[-1]); d = (e - Vector(path[-2])).normalized(); q = d.to_track_quat('Z', 'Y'); R = r * 1.75
    c = G.lathe([(R * .96, -.01), (R * 1.04, .006), (R * .92, .010), (R * .80, -.02), (.001, -.05)], m, g, n=18); c.matrix_basis = Matrix.Translation(e) @ q.to_matrix().to_4x4(); c2 = cyl(R * .84, .004, (0, 0, 0), L('black', key='void', dust=0), g, bevel=0, verts=18); c2.matrix_basis = Matrix.Translation(e + d * .004) @ q.to_matrix().to_4x4(); cyl(r * 1.25, .02, (0, 0, .01), m, g, verts=14, bevel=.004)
def hatch(parent, loc, s, m, lid=None, h=0.09): g = group(parent, loc); [box((s[0], .018, h), (0, sy * s[1] / 2, h / 2), m, g, bevel=.004) for sy in (-1, 1)]; [box((.018, s[1], h), (sx * s[0] / 2, 0, h / 2), m, g, bevel=.004) for sx in (-1, 1)]; box((s[0] + .03, s[1] + .03, .018), (wob(.01), wob(.01), h + .012), lid or m, g, (wob(1), wob(1), wob(1.5)), .005); [box((.05, .03, .03), (sx * s[0] / 2, sy * s[1] * .3, h + .01), L('dark'), g, bevel=.005) for sx in (-1, 1) for sy in (-1, 1)]; return g
def pipe(parent, pts, r, m, flanges=True, bend=0.25):
    """Pipe with rounded elbows, thin bolted flanges at the ends and at every joint."""
    P = [Vector(p) for p in pts]; out = [P[0]]; bend = min(bend, r * 3.2)
    for a, b, c in zip(P, P[1:], P[2:]):
        d1 = (a - b).normalized(); d2 = (c - b).normalized(); t = min(bend, (a - b).length * .45, (c - b).length * .45); p0 = b + d1 * t; p1 = b + d2 * t; out += [(p0 * (1 - q) ** 2 + b * 2 * q * (1 - q) + p1 * q * q) for q in (0, .2, .4, .6, .8, 1)]
    out.append(P[-1]); tube([tuple(p) for p in out], r, m, parent)
    def fl(p, d):
        g = group(parent); g.matrix_basis = Matrix.Translation(p) @ d.to_track_quat('Z', 'X').to_matrix().to_4x4(); [G.lathe([(r * .98, z), (r * 1.42, z), (r * 1.42, z + .014), (r * .98, z + .014)], m, g, n=18) for z in (-.016, .002)]; dots([(r * 1.22 * math.cos(a), r * 1.22 * math.sin(a), .016) for a in np.arange(8) * math.pi / 4], max(.006, r * .09), L('dark'), g)
    if flanges:
        fl(P[0] + (P[1] - P[0]).normalized() * .02, (P[1] - P[0]).normalized()); fl(P[-1] + (P[-2] - P[-1]).normalized() * .02, (P[-2] - P[-1]).normalized())
        for a, b in zip(P, P[1:]):
            l = (b - a).length
            if l > 5 * r + .5: [fl(a.lerp(b, (i + 1) / (int(l / .9) + 1)), (b - a).normalized()) for i in range(int(l / .9))]
def valve(parent, loc, m, r=0.10, rot=(0, 0, 0)): g = group(parent, loc, rot); torus(r, r * .07, (0, 0, 0), m, g, seg=22, seg2=6); [rod((math.cos(a) * r, math.sin(a) * r, 0), (-math.cos(a) * r, -math.sin(a) * r, 0), r * .055, m, g, verts=5) for a in (0, 1.05, 2.1)]; rod((0, 0, -r * 1.2), (0, 0, .02), r * .10, L('steel'), g, verts=6); cyl(r * .16, r * .12, (0, 0, .01), m, g, verts=8, bevel=0); return g

# ---------------------------------------------------------------- ship hulls
class Hull:
    """Parametric hull. Bow at +x. u: 0 stern .. 1 bow, v: 0 keel .. 1 rail. Build parts under self.g, which can be tilted and sunk."""
    def __init__(s, parent, L_, B, D, bow=0.32, stern=0.16, transom=0.78, sheer=0.35, flare=0.35, rake=0.5, bilge=0.32, pw=0.62, loc=(0, 0, 0), rot=(0, 0, 0)): s.L, s.B, s.D, s.bow, s.stern, s.tr, s.sheer, s.flare, s.rake, s.bilge, s.pw = L_, B, D, bow, stern, transom, sheer, flare, rake, bilge, pw; s.g = group(parent, loc, rot)
    def half(s, u): u = np.asarray(u, float); a = np.where(u < s.stern, lerp(s.tr, 1, np.sin(np.clip(u / s.stern, 0, 1) * math.pi / 2)), 1.0); q = np.clip((1 - u) / s.bow, 0, 1); return s.B / 2 * a * np.where(u > 1 - s.bow, (1 - (1 - q) ** 2) ** (s.pw + .1), 1)
    def top(s, u): u = np.asarray(u, float); return s.D + s.sheer * (np.clip((u - .45) / .55, 0, 1) ** 2 + .35 * np.clip((.3 - u) / .3, 0, 1) ** 2)
    def at(s, u, v, side=1, inset=0.0):
        u = np.asarray(u, float); v = np.asarray(v, float); bw = np.clip((u - (1 - s.bow)) / s.bow, 0, 1); z = s.top(u) * v; f = np.clip(v, 0, 1) ** s.bilge; y = s.half(u) * f * (1 - s.flare * bw * (1 - v)); x = (u - .5) * s.L + s.rake * bw ** 2 * (v - .6) + (-.12 * s.L * .1 * (1 - v)) * (u < .02); return x, side * np.maximum(0, y - inset), z
    def skin(s, m, u0=0.0, u1=1.0, v0=0.0, v1=1.0, cut=None, solid=0.05, nu=60, nv=12, dish=0.0, pitch=.36, seed_=0.0):
        """dish: how far the plating has sunk in between the frames (the hungry look of an old steel hull), with knocks and dents on top."""
        def sag_(u, v): x = (u - .5) * s.L; a = np.abs(np.sin(x / pitch * math.pi)) ** .7 * np.abs(np.sin(v * s.D / (pitch * 1.7) * math.pi)) ** .5; n = noise3(np.stack([x * .9 + seed_, v * s.D * .9, v * 0 + seed_], -1)); n2 = noise3(np.stack([x * 2.3 + seed_, v * s.D * 2.3, v * 0 + 5 + seed_], -1)); return dish * (a + 2.6 * np.maximum(0, n - .18) + 1.6 * np.maximum(0, n2 - .22))
        for sd in (-1, 1): surf(lambda u, v: s.at(lerp(u0, u1, u), lerp(v0, v1, v), sd, sag_(lerp(u0, u1, u), lerp(v0, v1, v)) if dish else 0.0), nu, nv, m, s.g, solid=solid, cut=cut, flip=sd > 0)
        if u0 <= 0.001: surf(lambda u, v: (s.at(0 * u, lerp(v0, v1, v))[0], s.at(0 * u, lerp(v0, v1, v))[1] * (u * 2 - 1), s.at(0 * u, lerp(v0, v1, v))[2]), 12, nv, m, s.g, solid=solid, cut=cut)
    def deck(s, m, drop=0.35, u0=0.0, u1=1.0, inset=0.04, nu=50, cut=None, solid=0.04): surf(lambda u, v: ((lerp(u0, u1, u) - .5) * s.L + s.rake * .4 * np.clip((lerp(u0, u1, u) - (1 - s.bow)) / s.bow, 0, 1) ** 2, np.maximum(0, s.half(lerp(u0, u1, u)) - inset) * (v * 2 - 1), s.top(lerp(u0, u1, u)) - drop), nu, 12, m, s.g, solid=solid, cut=cut)
    def edge(s, u, side=1, dz=0.0, inset=0.0): x, y, z = s.at(u, 1.0, side, inset); return (float(x), float(y), float(z) + dz)
    def gunwale(s, m, r=0.05, u0=0.0, u1=1.0, n=40, dz=0.0, v=1.0): [tube([tuple(float(c) for c in s.at(lerp(u0, u1, i / n), v, sd)[:2]) + (float(s.at(lerp(u0, u1, i / n), v, sd)[2]) + dz,) for i in range(n + 1)], r, m, s.g) for sd in (-1, 1)]
    def frames(s, m, n=12, u0=0.0, u1=1.0, inset=0.05, r=0.035, v1=1.0): [tube([tuple(float(c) for c in s.at(u, v, sd, inset)) for v in np.linspace(.02, v1, 9)], r, m, s.g) for u in np.linspace(u0, u1, n) for sd in (-1, 1)]

# ---------------------------------------------------------------- rocks
_BALL = {}
def ball(n):
    """Unit directions and quads of an even ball (a blown-up cube: no poles, so nothing pinches)."""
    if n not in _BALL:
        t = np.tan(np.linspace(-1, 1, n + 1) * math.pi / 4); a, b = np.meshgrid(t, t); o = np.ones_like(a); V_ = []; F_ = []; c = 0
        for q in ((o, a, b), (-o, -a, b), (-a, o, b), (a, -o, b), (a, b, o), (a, -b, -o)):
            V_.append(np.stack(q, -1).reshape(-1, 3)); i, j = np.meshgrid(np.arange(n), np.arange(n)); k0 = (j * (n + 1) + i).ravel() + c; F_.append(np.stack([k0, k0 + 1, k0 + n + 2, k0 + n + 1], 1)); c += (n + 1) ** 2
        v = np.concatenate(V_); v /= np.linalg.norm(v, axis=1, keepdims=True); _, first, inv = np.unique(np.round(v, 5) + 0.0, axis=0, return_index=True, return_inverse=True); _BALL[n] = (v[first], inv.reshape(-1)[np.concatenate(F_)])
    return _BALL[n]
def rock(parent, loc, size, m, sd=0, planes=15, strata=0.12, rough=0.05, rot=0.0, flat=0.0, res=None, lean=(0, 0), facets=None, joint=1.0):
    """Broken stone: a ball cut by random planes, stepped into beds, then shattered: every facet is a plane of its own, knocked in or out and tilted, with open joints between."""
    g = np.random.default_rng(sd + 1000); big = max(size); n_ = int(np.clip(big * 30, 9, 92)); n_ = min(n_, max(8, res // 3)) if res and big < .5 else n_; d, F_ = ball(n_); acc = np.zeros(len(d)); N_ = g.normal(size=(planes, 3)); N_[:, 2] *= .6; N_ /= np.linalg.norm(N_, axis=1, keepdims=True); kk = 52.0
    if flat: N_ = np.vstack([N_, [[0, 0, 1], [.15, .1, .98]]])
    for i, n in enumerate(N_): o = g.uniform(.66, 1.0) if i < planes else flat; c = d @ n; acc += np.where(c > .05, np.exp(-kk * np.minimum(o / np.maximum(c, .05), 3)), 0)
    rr = np.minimum(-np.log(acc + np.exp(-kk * 1.16)) / kk, 1.16); sx, sy, sz = size; P = d * rr[:, None] * np.array([sx, sy, sz]) / 2
    if strata:                                                                  # beds: some courses stand proud, some have weathered back
        bed = P[:, 2] / (strata * 2.2) + .30 * noise3(P * .9 + sd); fl = np.floor(bed); fr = bed - fl; h_ = lambda q: _grad[(q.astype(int) * 7 + sd) % 512, 0]; off = lerp(h_(fl), h_(fl + 1), smooth(.70, 1, fr)) * strata * .55 - strata * .14 * np.exp(-((fr - .86) / .12) ** 2); P[:, :2] *= (1 + off / max(.5, min(sx, sy)) * 1.5)[:, None]; P[:, 2] = lerp(P[:, 2], (fl + smooth(.70, 1, fr)) * strata * 2.2, .30)
    cell = big / n_ * .8; Q = P * np.array([1, 1, 1.7])                                               # blocks lie flatter than they are tall, like bedded stone
    for kn, amp, tl, jw in ((facets or int(8 + 8 * big), .030, .13, .016), (int(30 + 45 * big), .0085, .11, .007)):
        kn = min(kn, 220); S = Q[g.integers(0, len(Q), kn)] + g.normal(size=(kn, 3)) * .03 * big; best = np.full(len(Q), 9e9); sec = np.full(len(Q), 9e9); idx = np.zeros(len(Q), int); id2 = idx.copy(); W_ = Q + .05 * big ** .5 * np.stack([noise3(Q * 2.1 + sd + i * 7) for i in range(3)], -1)
        for j in range(kn): e = ((W_ - S[j]) ** 2).sum(1); m1 = e < best; m2 = ~m1 & (e < sec); id2 = np.where(m1, idx, np.where(m2, j, id2)); sec = np.where(m1, best, np.where(m2, e, sec)); idx = np.where(m1, j, idx); best = np.where(m1, e, best)
        gap = np.sqrt(sec) - np.sqrt(best); o = g.normal(size=kn) * amp * big ** .7; T = g.normal(size=(kn, 3)) * tl; open_ = np.clip(noise3(Q * 1.1 + sd + 40) * 3 + .55, 0, 1); lev = lambda i_: o[i_] + np.clip(((Q - S[i_]) * T[i_]).sum(1), -amp * 1.8 * big ** .7, amp * 1.8 * big ** .7); t_ = smooth(-1, 1, gap / (4.5 * cell)); jw_ = max(jw * big ** .5, 1.6 * cell); dv = lev(idx) * t_ + lev(id2) * (1 - t_) - joint * amp * 1.0 * open_ * np.exp(-(gap / jw_) ** 2); P = P + d * dv[:, None]
    P = P + d * (rough * .70 * fbm(P * 2.6 + sd * 3.1, 5) + .014 * noise3(P * 15 + sd) + .009 * noise3(P * 34 + sd))[:, None]; P[:, 0] += lean[0] * np.maximum(0, P[:, 2]); P[:, 1] += lean[1] * np.maximum(0, P[:, 2]); o = _mesh(P, [tuple(map(int, f)) for f in F_], m, parent, loc, (0, 0, rot)); o.data.set_sharp_from_angle(angle=rad(26)); return o

# ---------------------------------------------------------------- registry and export
PROPS = {}
def prop(pid, variants=1, states=(), solid=None, hp=0, flat=False, extra=None, sink=True, ss=2, pad=0.1, frame=None, samples=40, tile=None):
    """tile: (4, 0) repeats along x, (0, 4) along y. The builder also makes the neighbours (under ghosts()) so light and shadow join up."""
    def deco(fn): PROPS[pid] = dict(fn=fn, variants=variants, states=list(states), solid=solid, hp=hp, flat=flat, extra=extra, ss=ss, pad=pad, frame=frame, samples=samples, tile=tile); return fn
    return deco
def begin(samples=40):
    k.reset(samples); k._catcher = None; bpy.ops.mesh.primitive_plane_add(size=160, location=(0, 0, -.004)); a = bpy.context.object; a.is_holdout = True; a.visible_shadow = a.visible_diffuse = a.visible_glossy = False; bpy.ops.mesh.primitive_plane_add(size=160, location=(0, 0, -.006)); b = bpy.context.object; b.visible_camera = False; b.visible_shadow = False
    m = bpy.data.materials.new('bounce'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = C('#B8A88F'); b.data.materials.append(m); return root()
def ghosts(g):
    """Neighbouring tiles: they cast light and shadow but are not drawn."""
    for o in meshes(g): o['ghost'] = True; o.visible_camera = False
def bounds(r):
    """Screen-space box of everything under r including its shadow, in ground units."""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); lo = np.array([9e9, 9e9]); hi = -lo
    for o in meshes(r):
        if o.get('ghost'): continue
        e = o.evaluated_get(dg); me = e.to_mesh(); n = len(me.vertices)
        if n:
            c = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', c); c = c.reshape(-1, 3); w = np.array(o.matrix_world); c = c @ w[:3, :3].T + w[:3, 3]; z = np.maximum(c[:, 2], 0); keep = c[:, 2] > -.02
            if keep.any():
                c, z = c[keep], z[keep]; pts = [np.stack([c[:, 0], c[:, 1] + K * z], 1)] + ([] if o.get('soft') else [np.stack([c[:, 0] + .66 * z, c[:, 1] - .63 * z], 1)]); pts = np.concatenate(pts); lo = np.minimum(lo, pts.min(0)); hi = np.maximum(hi, pts.max(0))
        e.to_mesh_clear()
    return lo, hi
def finish(a):
    """The one finish every exported picture gets."""
    return grit.grade(a).astype(np.float32)
def export_one(pid, r, w, h, lift, solid, hp, states, flat, ss, extra, variant=''):
    """ebbkit.export_prop with the shared grade, and the shadow catcher's faint wide halo trimmed off."""
    import json
    d = os.path.join(k.ART, 'Props'); k.frame(w, h, lift=lift, ppu=PPU * ss); a = finish(k.bleed(k.downscale(k._render(), ss))); e = max(a[0, :, 3].max(), a[-1, :, 3].max(), a[:, 0, 3].max(), a[:, -1, 3].max()); k.save_png(a, f'{d}/{pid}{variant}.png')
    if e > .3 and not (extra or {}).get('tile'): print('WARNING', pid + variant, 'touches the picture border', round(float(e), 2))
    if not flat: sh = k.downscale(k.shadow_pass(meshes(r)), 2 * ss); sh[..., 3] = np.clip((sh[..., 3] - .10) / .90, 0, 1); k.save_png(sh, f'{d}/{pid}{variant}_shadow.png')
    if not variant: json.dump(dict(id=pid, ppu=PPU, w=w, h=h, lift=lift, solid=solid, hp=hp, states=states or [], flat=flat, **(extra or {})), open(f'{d}/{pid}.json', 'w'), indent=1)
def jobs(p): return [(v, None) for v in range(1, p['variants'] + 1)] + [(1, s) for s in p['states']]
def build(pid, v, state, samples=None): p = PROPS[pid]; r = begin(samples or p['samples']); seed(sum(ord(c) * (i + 3) for i, c in enumerate(pid)) + v * 101); rk.RNG.seed(v * 7 + len(pid)); p['fn'](r, v, state); rk.settle(r); return r
def export(pid, only=None):
    import time; T = time.time()
    p = PROPS[pid]; js = jobs(p); f = p['frame']
    if f is None:
        lo = np.array([9e9, 9e9]); hi = -lo
        for j in js: a, b = bounds(build(pid, *j)); lo = np.minimum(lo, a); hi = np.maximum(hi, b)
        up = lambda x: math.ceil(x * 8 - 1e-6) / 8; w = up(2 * max(abs(lo[0]), abs(hi[0])) + 2 * p['pad']); h = up(hi[1] - lo[1] + 2 * p['pad']); f = (w, h, round(float(hi[1] + lo[1]) / 2, 3))
        if p['tile'] and p['tile'][0]: f = (p['tile'][0], h, f[2])
    sol = p['solid']; ex = dict(p['extra'] or {})
    if p['tile']: ex['tile'] = list(p['tile'])
    if p['variants'] > 1: ex['variants'] = p['variants']
    if only:                                                                    # partial re-render only while the shared frame still fits
        import json; jp = f'{k.ART}/Props/{pid}.json'; j = json.load(open(jp)) if os.path.exists(jp) else {}
        if max(abs(j.get(a, -99) - b) for a, b in zip(('w', 'h', 'lift'), f)) > .02 or j.get('states') != p['states'] or j.get('variants', 1) != p['variants']: print('frame changed, exporting every picture of', pid); only = None
    for v, st in js:
        if only and (st or str(v)) not in only: continue
        r = build(pid, v, st); export_one(pid, r, f[0], f[1], f[2], solid=sol, hp=p['hp'], states=p['states'], flat=p['flat'], ss=p['ss'], extra=ex, variant='_' + st if st else '' if v == 1 else str(v))
        name = f"{k.ART}/Props/{pid}{'_' + st if st else '' if v == 1 else v}"
        if p['tile'] and p['tile'][1] and not p['flat']:                                          # shadows of stacked tiles must abut, not overlap
            a = k._pixels(name + '_shadow.png'); y = f[2] + f[1] / 2 - (np.arange(a.shape[0]) + .5) * f[1] / a.shape[0]; a[np.abs(y) > p['tile'][1] / 2] = 0; k.save_png(a, name + '_shadow.png')
        if ex.get('bakedShadow'):                                               # decal-like platforms carry their own soft shadow
            k.frame(f[0], f[1], lift=f[2], ppu=PPU * p['ss']); sh = k.downscale(k.shadow_pass(meshes(r)), p['ss'])[..., 3] * .6; a = k._pixels(name + '.png'); al = a[..., 3]; out = al + sh * (1 - al); rgb = a[..., :3] * (al / np.maximum(out, 1e-4))[..., None] + np.array([.08, .07, .1]) * (1 - al / np.maximum(out, 1e-4))[..., None]; k.save_png(np.dstack([rgb, out]).astype(np.float32), name + '.png')
    print('DONE', pid, f, 'in %.0f s' % (time.time() - T))
def ground_tile(name, W, H, ppu, ox=0.0, oy=0.0):
    """Nearest-neighbour crop of a ground texture, W x H pixels at ppu."""
    t = k._pixels(f'{k.ART}/Ground/{name}.png')[..., :3]; n = t.shape[0] / 12.0; x = ((np.arange(W) / ppu + ox) * n).astype(int) % t.shape[1]; y = ((np.arange(H) / ppu + oy) * n).astype(int) % t.shape[0]; return t[y][:, x]
def look(jobs_, out, ppu=110, samples=16, ground='silt', width=2400, pad=.15, game=False):
    """Contact sheet of models straight from Blender: graded, shadow at game strength, on real ground. jobs_: [(id, variant, state)...]"""
    cells = []
    for i, v, st in jobs_:
        r = build(i, v, st, samples); lo, hi = bounds(r); w = 2 * max(abs(lo[0]), abs(hi[0])) + 2 * pad; h = hi[1] - lo[1] + 2 * pad
        if PROPS[i]['frame']: w, h = PROPS[i]['frame'][:2]; lo[1], hi[1] = -h / 2, h / 2
        k.frame(w, h, lift=float(hi[1] + lo[1]) / 2, ppu=ppu); x = finish(k._render()); sh = k.shadow_pass(meshes(r))[..., 3]; sh = np.clip((sh - .1) / .9, 0, 1) * .72; keep = np.where((np.maximum(sh, x[..., 3]) > .02).any(0))[0]; a, b = max(0, keep[0] - 6), keep[-1] + 6; x, sh = x[:, a:b], sh[:, a:b]
        g = ground_tile(ground, x.shape[1], x.shape[0], ppu, len(cells) * 2.3, len(cells) * 1.1) * (1 - sh[..., None]) + np.array([.07, .06, .06]) * sh[..., None]; cells.append(x[..., :3] * x[..., 3:4] + g * (1 - x[..., 3:4])); print('LOOK', i, v, st, 'units %.2f x %.2f' % (w, h))
    rows = [[]]; W = 0
    for c in cells:
        if rows[-1] and W + c.shape[1] > width: rows.append([]); W = 0
        rows[-1].append(c); W += c.shape[1] + 6
    W = max(sum(c.shape[1] + 6 for c in q) for q in rows); H = sum(max(c.shape[0] for c in q) + 6 for q in rows); o = np.full((H, W, 4), .2, np.float32); o[..., 3] = 1; y = 0
    for q in rows:
        x = 0
        for c in q: o[y:y + c.shape[0], x:x + c.shape[1], :3] = c; x += c.shape[1] + 6
        y += max(c.shape[0] for c in q) + 6
    k.save_png(o, out)
def main(argv=None):
    """ids (or prefixes ending in *), or 'all'. id:state or id:2 picks one picture.
    --look OUT.png [--ppu 110] [--samples 16]: contact sheet on silt instead of exporting."""
    a = list(argv if argv is not None else k.args()); opt = {}
    for key, d in (('--look', None), ('--ppu', 110), ('--samples', 16), ('--ground', 'silt'), ('--width', 2400)):
        if key in a: i = a.index(key); opt[key[2:]] = type(d)(a[i + 1]) if d is not None else a[i + 1]; del a[i:i + 2]
    mine = [i for i in PROPS if PROPS[i]['fn'].__module__ == '__main__']; ids = [i for i in mine if 'all' in a or i in a or any(x.endswith('*') and i.startswith(x[:-1]) for x in a)]; part = {}
    for x in a:
        if ':' in x: i, q = x.split(':'); part.setdefault(i, []).append(q); ids += [i] if i not in ids else []
    if 'look' in opt: out = opt.pop('look'); return look([(i, v, st) for i in ids for v, st in jobs(PROPS[i]) if i not in part or (st or str(v)) in part[i]], os.path.abspath(out), **opt)
    for i in ids: export(i, part.get(i))
