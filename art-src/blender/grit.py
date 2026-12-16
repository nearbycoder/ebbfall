"""The realistic, worn look shared by every vehicle and building (art direction v2).

Paint is a thin, failing layer over steel: primer shows at the edges, rust blooms and bleeds downward, salt crusts the lower
third, soot sits behind exhausts and muzzles, oil darkens the seams. Nothing is clean and nothing is saturated.
"""
import bpy, math, numpy as np
import ebbkit as k
from ebbkit import srgb
from rigs_kit import _Nodes, _blend, _scale

def paint(name, target, fail=0.5, rust=0.5, soot=0.4, salt=0.4, rough=0.72, metal=0.0, dent=0.5, scale=1.0, under='#5A2E1E', fade=0.4, bleach='#A79C88'):
    """fail: how much paint is gone. rust: how much of what is under it has bloomed. soot: dark grime in corners and on flats. salt: pale crust near the ground."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    g = _Nodes(name); base = srgb(target); tc = g.new('TexCoord'); geo = g.new('NewGeometry'); info = g.new('ObjectInfo'); sep = g.new('SeparateColor', info.outputs['Color'])
    seed = g.new('CombineXYZ', *[g.math('MULTIPLY', sep.outputs[1], f) for f in (37.0, 71.0, 53.0)]); P = g.new('VectorMath', tc.outputs['Object'], seed.outputs[0], operation='ADD').outputs[0]
    up = g.ramp(g.new('SeparateXYZ', geo.outputs['True Normal']).outputs[2], 0.45, 0.95); side = g.math('SUBTRACT', 1.0, up); pz = g.new('SeparateXYZ', geo.outputs['Position']).outputs[2]
    broad, mid, fine, grain = g.noise(P, 1.3 * scale, 4, 0.55), g.noise(P, 4.2 * scale, 8, 0.72), g.noise(P, 13 * scale, 8, 0.75), g.noise(P, 46 * scale, 4, 0.7)
    ao = g.new('AmbientOcclusion', samples=6); ao.inputs['Distance'].default_value = 0.22; cav = g.ramp(ao.outputs['AO'], 0.92, 0.35)
    bev = g.new('Bevel', samples=6); bev.inputs['Radius'].default_value = 0.035; edge = g.ramp(g.new('VectorMath', bev.outputs[0], geo.outputs['True Normal'], operation='DOT_PRODUCT').outputs['Value'], 0.998, 0.92)
    # paint: uneven, sun-bleached on top, darker by plate
    tone = g.math('MULTIPLY', g.ramp(broad, 0.3, 0.7, 0.62, 1.15), g.math('MULTIPLY', g.ramp(fine, 0.3, 0.7, 0.82, 1.1), g.ramp(sep.outputs[0], 0, 1, 0.5, 1.5))); col = g.mix(1.0, base, g.new('CombineColor', tone, tone, tone).outputs[0], 'MULTIPLY')
    col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', up, g.ramp(mid, 0.42, 0.66)), fade), col, _blend(_scale(base, 1.25), srgb(bleach), 0.55))
    # failed paint -> primer -> rust, worst along edges and in patches
    lim = 0.70 - 0.20 * fail; gone = g.math('MAXIMUM', g.ramp(mid, lim, lim + 0.03), g.math('MULTIPLY', edge, g.ramp(fine, 0.60 - 0.26 * fail, 0.66 - 0.24 * fail)))
    rustc = g.mix(g.ramp(fine, 0.32, 0.68), srgb('#3B1E15'), srgb('#8A4A28')); rustc = g.mix(g.ramp(grain, 0.52, 0.72), rustc, srgb('#B0693A')); bare = g.mix(g.ramp(grain, 0.4, 0.6), srgb('#4A4B4A'), srgb('#7C7B76'))
    under_c = g.mix(g.ramp(mid, 0.40, 0.40 + 0.55 * (1.05 - rust)), bare, rustc); col = g.mix(gone, col, under_c)
    halo = g.math('MULTIPLY', g.math('SUBTRACT', g.ramp(mid, lim - 0.07, lim + 0.01), gone, True), rust); col = g.mix(g.math('MULTIPLY', halo, 0.75), col, srgb(under))
    # rust and water stains running down the sides
    run = g.noise(g.new('VectorMath', P, (15, 15, 0.7), operation='MULTIPLY').outputs[0], 1.0, 4, 0.6); col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', g.ramp(run, 0.50, 0.66), side), 0.25 + 0.6 * rust), col, srgb('#4A2717'))
    # oily soot in the corners and drifting over flats
    col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', cav, g.ramp(fine, 0.2, 0.6, 0.5, 1)), min(1, 0.5 + soot * 0.6)), col, srgb('#17130F')); col = g.mix(g.math('MULTIPLY', g.ramp(g.noise(P, 2.3, 6, 0.65), 0.50, 0.74), soot * 0.75), col, srgb('#241D18'))
    # dust on flats, salt and dried mud climbing from the ground
    dst = g.math('MULTIPLY', g.math('MULTIPLY', up, g.ramp(ao.outputs['AO'], 1.0, 0.78)), g.ramp(fine, 0.40, 0.60)); col = g.mix(g.math('MULTIPLY', dst, 0.62), col, srgb('#93836B')); pool = g.math('MULTIPLY', g.math('MULTIPLY', up, g.ramp(g.noise(P, 1.9, 7, 0.7), 0.47, 0.60)), g.ramp(grain, 0.30, 0.62, 0.35, 1.0)); col = g.mix(g.math('MULTIPLY', pool, 0.50), col, srgb('#8A7A63')); scuff = g.noise(g.new('VectorMath', P, (3, 30, 8), operation='MULTIPLY').outputs[0], 1.0, 5, 0.7); col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', g.ramp(scuff, 0.60, 0.68), up), 0.45), col, srgb('#6E5F50'))
    if salt: col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', g.ramp(pz, 0.85, 0.05), g.ramp(mid, 0.34, 0.62, 0.2, 1)), salt), col, g.mix(g.ramp(grain, 0.45, 0.6), srgb('#8B7B64'), srgb('#C3B79F')))
    g.put(g.bsdf.inputs['Base Color'], col); g.put(g.bsdf.inputs['Roughness'], g.math('ADD', g.ramp(fine, 0.3, 0.7, rough - 0.16, rough + 0.14), g.math('MULTIPLY', gone, 0.12), True)); g.bsdf.inputs['Metallic'].default_value = metal; g.bsdf.inputs['Specular IOR Level'].default_value = 0.35
    h = g.math('ADD', g.math('ADD', g.math('MULTIPLY', broad, 1.4 * dent), g.math('MULTIPLY', mid, 0.5)), g.math('SUBTRACT', g.math('MULTIPLY', grain, 0.16), g.math('MULTIPLY', gone, 0.30)))
    b = g.new('Bump'); b.inputs['Strength'].default_value = 0.55; b.inputs['Distance'].default_value = 0.06; g.put(b.inputs['Height'], h); g.put(g.bsdf.inputs['Normal'], b.outputs[0]); return g.m

LOW = dict(      # Halyard: faded red-lead, grey-green and dirty white over scavenged steel
    rust=dict(target='#82402C', fail=0.72, rust=0.8, soot=0.72, fade=0.55), rust2=dict(target='#5E3226', fail=0.82, rust=0.85, soot=0.8), cream=dict(target='#9C9482', fail=0.66, rust=0.8, soot=0.7), teal=dict(target='#3C5653', fail=0.68, rust=0.75, soot=0.65), tank=dict(target='#456A70', fail=0.45, rust=0.6, soot=0.45), foam=dict(target='#7C948B', fail=0.5), brass=dict(target='#8E6E38', fail=0.4, rust=0.4, soot=0.6),
    steel=dict(target='#6B6E6D', fail=0.45, rust=0.65, metal=0.55, rough=0.5), dark=dict(target='#2F3233', fail=0.3, rust=0.6, metal=0.45, rough=0.55), ink=dict(target='#17191B', fail=0.15, rust=0.4, soot=0.2), oxide=dict(target='#5C3020', fail=0.9, rust=1.0), copper=dict(target='#75492F', fail=0.2, metal=0.5, rough=0.45), rubber=dict(target='#26262A', fail=0.0, rust=0.0, soot=0.35, salt=0.75, rough=0.92, dent=0.2, fade=0.25),
    rope=dict(target='#7E6B4B', fail=0.0, rust=0.0, soot=0.6, rough=0.98, dent=0.1, scale=2.5), wood=dict(target='#6B5740', fail=0.1, rust=0.0, soot=0.5, rough=0.95, dent=0.2), canvas=dict(target='#7F7860', fail=0.0, rust=0.0, soot=0.6, rough=1.0, dent=0.8), tarp=dict(target='#4B5A4C', fail=0.0, rust=0.0, soot=0.6, rough=0.95, dent=0.9), leather=dict(target='#4C3424', fail=0.0, rust=0.0, soot=0.5, rough=0.8), red=dict(target='#7A2A20', fail=0.5), mark=dict(target='#B5AC98', fail=0.8, rust=0.5, soot=0.35, dent=0), markink=dict(target='#1A1C1D', fail=0.6, dent=0),
    # Cordon Authority: issued enamel, long in the field
    enamel=dict(target='#A3A6A3', fail=0.42, rust=0.55, soot=0.62, fade=0.25, bleach='#B9B6AA'), enamel2=dict(target='#7F8482', fail=0.45, rust=0.55, soot=0.7, fade=0.2), cobalt=dict(target='#37466F', fail=0.55, rust=0.5, soot=0.6, fade=0.4, bleach='#6C7690'), gunmetal=dict(target='#3B3F42', fail=0.3, rust=0.45, metal=0.5, rough=0.5, soot=0.5), concrete=dict(target='#7C7A73', fail=0.0, rust=0.0, soot=0.75, rough=0.96, fade=0.3, dent=0.6), amark=dict(target='#23272B', fail=0.6, rust=0.2, soot=0.3, dent=0))
def apply(mats):
    """Re-skin a rigs_kit.Mats paint shop with the worn palette."""
    cls = type(mats)
    def get(s, n):
        if n.startswith('_') or (n not in LOW and n not in cls._S): raise AttributeError(n)
        c = dict(LOW.get(n) or dict(target=cls._S[n]['target'])); t = c.pop('target'); c['salt'] = c.get('salt', 0.5) if s.low else 0; return paint('g_' + n + ('' if s.low else '_t'), t, **c)
    cls.__getattr__ = get
    cls.hazard = property(lambda s: paint('g_hazard' + ('' if s.low else '_t'), '#7C6335', fail=0.75, rust=0.8, soot=0.6, salt=0.5 if s.low else 0))
    cls.lens = property(lambda s: __import__('rigs_kit').simple('g_lens', '#CDBE98', rough=0.18, emit=0.25, spec=0.9))
def grade(a, sat=0.88, con=1.0):
    """Film-like finish: pull colour back, deepen shadows, keep a warm edge on the highlights."""
    c = np.clip(a[..., :3], 0, 1); l = (c * np.array([0.3, 0.59, 0.11], np.float32)).sum(-1, keepdims=True); c = l + (c - l) * sat; c = np.where(c < 0.5, 0.5 * (2 * c) ** (1.14 * con), 1 - 0.5 * (2 * (1 - c)) ** (1.08 * con)); c = c * (1 + (l - 0.5) * np.array([0.05, 0.015, -0.05], np.float32)); return np.dstack([np.clip(c, 0, 1), a[..., 3]])
