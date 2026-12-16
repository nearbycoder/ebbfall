"""Materials for the portraits: skin, eyes, hair, cloth, leather, metal, paper. Object units are metres."""
import bpy, math

def srgb(h, a=1.0):
    if not isinstance(h, str): return tuple(h[:3]) + (a,)
    c = [int(h.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)]; return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (a,)

class G:
    """Small node-graph helper."""
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.b = s.t.nodes['Principled BSDF']; s.out = s.t.nodes['Material Output']
    def put(s, k, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, k)
        elif v is not None: k.default_value = v
    def n(s, kind, *a, **p):
        x = s.t.nodes.new('ShaderNode' + kind)
        for k, v in p.items(): setattr(x, k, v)
        for i, v in enumerate(a): s.put(x.inputs[i], v)
        return x
    def math(s, op, a, b=0.0, clamp=False): x = s.n('Math', operation=op, use_clamp=clamp); s.put(x.inputs[0], a); s.put(x.inputs[1], b); return x.outputs[0]
    def mul(s, a, b): return s.math('MULTIPLY', a, b)
    def add(s, a, b): return s.math('ADD', a, b)
    def sub(s, a, b): return s.math('SUBTRACT', a, b)
    def ramp(s, v, a, b, lo=0.0, hi=1.0, smooth=False): x = s.n('MapRange', interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR'); [s.put(x.inputs[i], y) for i, y in enumerate((v, a, b, lo, hi))]; return x.outputs[0]
    def mix(s, f, a, b, blend='MIX'): x = s.n('Mix', data_type='RGBA', blend_type=blend, clamp_factor=True); s.put(x.inputs[0], f); s.put(x.inputs[6], a); s.put(x.inputs[7], b); return x.outputs[2]
    def noise(s, v, scale, detail=4, rough=0.6, dist=0.0): x = s.n('TexNoise'); s.put(x.inputs['Vector'], v); x.inputs['Scale'].default_value = scale; x.inputs['Detail'].default_value = detail; x.inputs['Roughness'].default_value = rough; x.inputs['Distortion'].default_value = dist; return x.outputs[0]
    def voro(s, v, scale, feature='F1', out='Distance', rand=1.0): x = s.n('TexVoronoi', feature=feature); s.put(x.inputs['Vector'], v); x.inputs['Scale'].default_value = scale; x.inputs['Randomness'].default_value = rand; return x.outputs[out]
    def vec(s, op, a, b): x = s.n('VectorMath', operation=op); s.put(x.inputs[0], a); s.put(x.inputs[1], b); return x.outputs[0] if op not in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE') else x.outputs['Value']
    def attr(s, name, vector=False): x = s.n('Attribute'); x.attribute_name = name; return x.outputs['Vector' if vector else 'Fac']
    def bump(s, h, strength, dist, normal=None): x = s.n('Bump'); x.inputs['Strength'].default_value = strength; x.inputs['Distance'].default_value = dist; s.put(x.inputs['Height'], h); s.put(x.inputs['Normal'], normal) if normal else None; return x.outputs[0]
    def set(s, **k):
        for a, v in k.items(): s.put(s.b.inputs[a.replace('_', ' ')], v)
        return s
    @property
    def obj(s): return s.n('TexCoord').outputs['Object']

def skin(name, tone, deep='#8A3A2A', lips='#8A4A40', red=0.5, rough=0.46, pores=1.0, fine=0.5, freckle=0.0, frk_col='#6E3E22', spots=0.0, grime='#1A1410', grime_amt=0.0, stubble='#3A3632', mottled=0.6, sss=1.0, scale=0.0027, sheen=0.0, spec=0.45, dust=0.0):
    """tone: clean skin. deep: colour of blood near the surface (nose, ears, cheeks, lids). Masks painted on the mesh: red, dark, lips, stub, grime, oil, frk, scar, crease, cav."""
    g = G(name); P = g.attr('base', True); base = srgb(tone); at = g.attr; nb, nm, nf = g.noise(P, 38, 4, 0.55), g.noise(P, 190, 5, 0.65), g.noise(P, 900, 3, 0.6)
    col = g.mix(g.mul(g.ramp(nb, 0.36, 0.66), 0.5 * mottled), base, g.mix(1, base, (0.86, 0.80, 0.70, 1), 'MULTIPLY')); col = g.mix(g.mul(g.ramp(nm, 0.48, 0.70), 0.35 * mottled), col, g.mix(0.55, col, srgb(deep)))
    col = g.mix(g.mul(g.mul(at('red'), g.ramp(nm, 0.25, 0.65, 0.45, 1.0)), red), col, srgb(deep)); col = g.mix(g.mul(at('dark'), 0.55), col, g.mix(1, col, (0.50, 0.40, 0.42, 1), 'MULTIPLY'))
    vein = g.mul(g.mul(g.ramp(g.voro(g.vec('ADD', P, g.n('CombineXYZ', g.mul(nm, 0.006), g.mul(nf, 0.003), g.mul(nm, 0.005)).outputs[0]), 260, 'DISTANCE_TO_EDGE'), 0.045, 0.0), at('red')), g.ramp(nb, 0.40, 0.60)); col = g.mix(g.mul(vein, red * 0.8), col, g.mix(1, srgb(deep), (0.9, 0.55, 0.5, 1), 'MULTIPLY'))
    if freckle: fr = g.mul(g.mul(g.ramp(g.voro(P, 330), 0.34, 0.20), g.ramp(g.noise(P, 160, 2), 0.42, 0.56)), at('frk')); fr2 = g.mul(g.mul(g.ramp(g.voro(P, 620), 0.30, 0.16), g.ramp(g.noise(P, 90, 2), 0.46, 0.6)), at('frk')); col = g.mix(g.mul(g.math('MAXIMUM', fr, fr2), freckle), col, srgb(frk_col))
    if spots: col = g.mix(g.mul(g.mul(g.ramp(g.voro(g.vec('ADD', P, g.n('CombineXYZ', g.mul(nm, 0.004), g.mul(nf, 0.003), 0).outputs[0]), 85), 0.40, 0.24), g.ramp(g.noise(P, 60, 2), 0.44, 0.54)), spots), col, g.mix(1, col, (0.55, 0.42, 0.32, 1), 'MULTIPLY'))
    lipc = g.mix(g.ramp(nf, 0.35, 0.7), srgb(lips), g.mix(1, srgb(lips), (0.72, 0.62, 0.62, 1), 'MULTIPLY')); col = g.mix(g.mul(at('lips'), 0.80), col, lipc)
    col = g.mix(g.mul(at('stub'), g.ramp(nf, 0.3, 0.7, 0.35, 0.62)), col, srgb(stubble)); col = g.mix(g.mul(at('scar'), 0.7), col, g.mix(0.5, base, (0.80, 0.52, 0.46, 1)))
    col = g.mix(g.mul(g.math('POWER', at('crease'), 1.2), 0.45), col, g.mix(1, col, (0.50, 0.34, 0.28, 1), 'MULTIPLY')); hollow = g.ramp(at('cav'), 0.52, 0.80)
    gr = g.math('MAXIMUM', g.mul(at('grime'), g.ramp(nm, 0.30, 0.62, 0.15, 1.0)), g.mul(g.math('MAXIMUM', g.mul(hollow, 0.8), at('crease')), grime_amt), True); col = g.mix(g.mul(gr, 0.86), col, srgb(grime))
    if dust: du = g.mul(g.mul(g.ramp(nm, 0.44, 0.66), g.ramp(nb, 0.35, 0.6)), dust); col = g.mix(g.mul(du, 0.45), col, srgb('#A89980'))
    g.set(Base_Color=col); r = g.add(g.ramp(nm, 0.3, 0.7, rough - 0.07, rough + 0.09), g.mul(at('oil'), -0.14)); r = g.add(r, g.mul(at('lips'), -0.08)); r = g.add(r, g.mul(gr, 0.10)); g.set(Roughness=r, IOR=1.40, Specular_IOR_Level=spec)
    g.b.subsurface_method = 'RANDOM_WALK_SKIN'; g.set(Subsurface_Weight=sss, Subsurface_Radius=(1.0, 0.34, 0.17), Subsurface_Scale=scale, Subsurface_Anisotropy=0.8, Subsurface_IOR=1.40)
    warp = g.vec('ADD', P, g.n('CombineXYZ', g.mul(nf, 0.0006), g.mul(nm, 0.0008), g.mul(nf, 0.0005)).outputs[0]); pore = g.ramp(g.voro(warp, 820), 0.0, 0.34); pore2 = g.ramp(g.voro(warp, 1500), 0.0, 0.40); lines = g.ramp(g.voro(warp, 620, 'DISTANCE_TO_EDGE'), 0.0, 0.10)
    # fine crepe: a net of lines, stronger with age
    wide = g.vec('ADD', P, g.n('CombineXYZ', g.mul(nm, 0.007), g.mul(nm, 0.006), g.mul(nb, 0.010)).outputs[0]); net = g.ramp(g.voro(g.vec('MULTIPLY', wide, (1, 1, 1.5)), 250, 'DISTANCE_TO_EDGE'), 0.0, 0.07, smooth=True); patch = g.ramp(g.noise(P, 46, 2), 0.36, 0.60)
    h = g.add(g.mul(pore, 0.9 * pores), g.add(g.mul(pore2, 0.35 * pores), g.mul(lines, fine))); h = g.add(h, g.mul(nf, 0.8)); nrm = g.bump(h, 0.55, 0.00016); nrm = g.bump(nm, 0.5, 0.0011, nrm); nrm = g.bump(g.mul(net, g.mul(patch, at('age'))), 1.0, 0.00024, nrm); g.set(Normal=nrm)
    if sheen: g.set(Sheen_Weight=sheen, Sheen_Roughness=0.4)
    return g.m

def eye_shell(name, white='#B9AFA6', blood=0.35, yellow=0.2):
    """Sclera with veins; clear wet cornea over the iris. Light must reach the iris, so the cornea is a mirror film on nothing rather than true glass."""
    g = G(name); P = g.obj; s = g.n('SeparateXYZ', P); rr = g.math('SQRT', g.add(g.mul(s.outputs[0], s.outputs[0]), g.mul(s.outputs[2], s.outputs[2]))); cover = g.ramp(rr, 0.00545, 0.0063, smooth=True); front = g.math('LESS_THAN', s.outputs[1], 0.0)
    wv = g.vec('ADD', P, g.n('CombineXYZ', g.mul(g.noise(P, 500, 3), 0.002), 0, g.mul(g.noise(P, 420, 3), 0.002)).outputs[0]); vein = g.mul(g.ramp(g.voro(g.vec('MULTIPLY', wv, (1, 1, 2.2)), 300, 'DISTANCE_TO_EDGE'), 0.035, 0.0), g.ramp(rr, 0.0066, 0.0110))
    col = g.mix(g.ramp(rr, 0.0065, 0.0115, 0, yellow), srgb(white), srgb('#A98D6C')); col = g.mix(g.mul(vein, blood), col, srgb('#8A2A20')); col = g.mix(g.ramp(rr, 0.0078, 0.0118, 0, 0.35 + 0.4 * blood), col, srgb('#9A4A3C')); col = g.mix(g.ramp(rr, 0.0069, 0.0058), col, srgb('#4C4A48'))
    g.set(Base_Color=col, Roughness=0.30, Subsurface_Weight=0.5, Subsurface_Radius=(1, 0.4, 0.25), Subsurface_Scale=0.002, Coat_Weight=1.0, Coat_Roughness=0.035, Coat_IOR=1.38); g.set(Normal=g.bump(g.noise(P, 380, 2), 0.35, 0.0004)); g.set(Coat_Normal=g.bump(g.noise(P, 260, 2), 0.2, 0.0003))
    film = g.n('MixShader', g.n('Fresnel', 1.40).outputs[0], g.n('BsdfTransparent').outputs[0], g.n('BsdfGlossy', None, 0.02).outputs[0]); m = g.n('MixShader', cover, film.outputs[0], g.b.outputs[0]); back = g.n('MixShader', front, g.n('BsdfTransparent').outputs[0], m.outputs[0]); g.put(g.out.inputs[0], back.outputs[0]); return g.m

def iris(name, colour, rim='#15110E', inner=None, pupil=0.0019):
    g = G(name); P = g.obj; s = g.n('SeparateXYZ', P); x, z = s.outputs[0], s.outputs[2]; rr = g.math('SQRT', g.add(g.mul(x, x), g.mul(z, z))); an = g.math('ARCTAN2', z, x)
    pol = g.n('CombineXYZ', g.mul(g.math('COSINE', an), 1.0), g.mul(g.math('SINE', an), 1.0), g.mul(rr, 60)).outputs[0]; fib = g.noise(pol, 16, 5, 0.7, 0.4); fib2 = g.noise(pol, 5, 3, 0.6)
    c = srgb(colour); col = g.mix(g.ramp(fib, 0.34, 0.66), g.mix(1, c, (0.30, 0.26, 0.24, 1), 'MULTIPLY'), g.mix(1, c, (1.9, 1.8, 1.6, 1), 'MULTIPLY')); col = g.mix(g.mul(g.ramp(rr, 0.0036, 0.0024), g.ramp(fib2, 0.3, 0.6)), col, srgb(inner or '#5A3A1C')); col = g.mix(g.ramp(rr, 0.0049, 0.0060), col, srgb(rim)); col = g.mix(g.ramp(rr, pupil + 0.00025, pupil - 0.0001), col, (0.0006, 0.0006, 0.0006, 1))
    g.set(Base_Color=col, Roughness=0.6, Specular_IOR_Level=0.2, Normal=g.bump(fib, 0.6, 0.0006)); return g.m

def wet(name='wet'):
    g = G(name); m = g.n('MixShader', g.n('Fresnel', 1.36).outputs[0], g.n('BsdfTransparent').outputs[0], g.n('BsdfGlossy', None, 0.03).outputs[0]); g.put(g.out.inputs[0], m.outputs[0]); return g.m

def hair(name, melanin=0.6, red=0.4, rough=0.32, random=0.25, tint=None, grey=0.0, radial=0.4):
    """Principled hair; grey: share of strands that have lost their colour."""
    g = G(name); t = g.n('HairInfo'); h = g.n('BsdfHairPrincipled'); 
    try: h.model = 'CHIANG'
    except Exception: pass
    h.parametrization = 'MELANIN'; rnd = t.outputs['Random']; mel = g.add(melanin, 0.0)
    if grey: mel = g.mix(g.math('LESS_THAN', rnd, grey), (melanin,) * 3 + (1,), (melanin * 0.10,) * 3 + (1,)); mel = g.n('RGBToBW', mel).outputs[0]
    g.put(h.inputs['Melanin'], mel); h.inputs['Melanin Redness'].default_value = red; h.inputs['Roughness'].default_value = rough; h.inputs['Radial Roughness'].default_value = radial; h.inputs['Random Color'].default_value = random; h.inputs['Random Roughness'].default_value = 0.3; g.put(h.inputs['Random'], rnd); h.inputs['IOR'].default_value = 1.5
    if tint: h.inputs['Tint'].default_value = srgb(tint)
    g.put(g.out.inputs[0], h.outputs[0]); return g.m

def fuzz(name, colour, rough=0.9):
    """Wool, felt and peach fuzz strands."""
    g = G(name); g.set(Base_Color=srgb(colour), Roughness=rough, Specular_IOR_Level=0.2, Subsurface_Weight=0.0); t = g.n('BsdfTranslucent', srgb(colour)); m = g.n('MixShader', 0.35, g.b.outputs[0], t.outputs[0]); g.put(g.out.inputs[0], m.outputs[0]); return g.m

def cloth(name, colour, weave=1.1, weave_h=0.00022, rough=0.82, worn=0.5, dirt=0.5, dirt_col='#1E1812', fade='#A89C86', stain=0.4, sheen=0.25, wax=0.0, twill=False, salt=0.0, folds=0.0, coat=0.0, seed=0.0):
    """Woven cloth in metres. weave: thread period in mm. wax: oilskin, darker and shinier in the folds. worn: pale rubbed ridges (uses the 'cav' attribute when the mesh has one)."""
    g = G(name); tc = g.n('TexCoord'); P = g.vec('ADD', tc.outputs['Object'], (seed, seed * 1.7, seed * 0.6)); c = srgb(colour); nb, nm, nf = g.noise(P, 9, 5, 0.6), g.noise(P, 55, 6, 0.7), g.noise(P, 420, 4, 0.7); cav = g.attr('cav')
    col = g.mix(g.ramp(nb, 0.35, 0.68), g.mix(1, c, (0.66, 0.66, 0.68, 1), 'MULTIPLY'), g.mix(1, c, (1.18, 1.15, 1.10, 1), 'MULTIPLY')); col = g.mix(g.mul(g.ramp(nm, 0.42, 0.70), 0.35), col, g.mix(1, c, (0.55, 0.53, 0.50, 1), 'MULTIPLY'))
    ridge = g.ramp(cav, 0.46, 0.20); hol = g.ramp(cav, 0.54, 0.82); col = g.mix(g.mul(g.mul(ridge, g.ramp(nf, 0.35, 0.62)), worn), col, g.mix(0.6, c, srgb(fade))); col = g.mix(g.mul(g.add(g.mul(hol, 0.8), g.mul(g.ramp(nm, 0.50, 0.72), 0.6)), dirt), col, srgb(dirt_col))
    if stain: sp = g.mul(g.ramp(g.noise(P, 17, 7, 0.72, 0.6), 0.56, 0.64), stain); col = g.mix(sp, col, g.mix(1, c, (0.30, 0.25, 0.20, 1), 'MULTIPLY'))
    if salt: col = g.mix(g.mul(g.mul(g.ramp(nb, 0.48, 0.62), g.ramp(nf, 0.42, 0.62)), salt), col, srgb('#B9AC94'))
    uv = tc.outputs['UV']; w1 = g.n('TexWave', bands_direction='X', wave_profile='SIN'); w2 = g.n('TexWave', bands_direction='Y', wave_profile='SIN')
    for w in (w1, w2): g.put(w.inputs['Vector'], uv); w.inputs['Scale'].default_value = 314 / weave; w.inputs['Distortion'].default_value = 0.6; w.inputs['Detail Scale'].default_value = 2
    wv = g.math('MAXIMUM', w1.outputs[0], w2.outputs[0]) if not twill else w1.outputs[0]; col = g.mix(g.ramp(wv, 0.35, 0.0, 0, 0.35 if weave_h else 0), col, g.mix(1, c, (0.4, 0.4, 0.4, 1), 'MULTIPLY'))
    g.set(Base_Color=col, Specular_IOR_Level=0.35, Sheen_Weight=sheen, Sheen_Roughness=0.5); r = g.ramp(nm, 0.3, 0.7, rough - 0.08, min(1, rough + 0.1))
    if wax: r = g.ramp(g.add(g.mul(nm, 0.6), g.mul(cav, 0.6)), 0.45, 0.85, rough, max(0.2, rough - 0.35 * wax))
    if coat: g.set(Coat_Weight=coat, Coat_Roughness=0.32)
    g.set(Roughness=r); nrm = g.bump(nf, 0.5, 0.00045); nrm = g.bump(nm, 0.6, 0.0022, nrm)
    if folds: nrm = g.bump(g.noise(g.vec('MULTIPLY', P, (1, 1, 0.45)), 34, 5, 0.6, 0.8), 0.8, 0.010 * folds, nrm)
    if weave_h: nrm = g.bump(wv, 0.8, weave_h, nrm)
    g.set(Normal=nrm); return g.m

def leather(name, colour, rough=0.46, worn=0.6, dirt=0.5, scale=1.0, under='#8A6A4A'):
    g = G(name); P = g.obj; c = srgb(colour); nb, nm, nf = g.noise(P, 14 * scale, 5), g.noise(P, 90 * scale, 6, 0.7), g.noise(P, 600 * scale, 3); cav = g.attr('cav'); cell = g.voro(P, 520 * scale, 'DISTANCE_TO_EDGE'); col = g.mix(g.ramp(nb, 0.35, 0.65), g.mix(1, c, (0.55, 0.52, 0.5, 1), 'MULTIPLY'), c)
    col = g.mix(g.mul(g.mul(g.ramp(cav, 0.47, 0.2), g.ramp(nm, 0.36, 0.58)), worn), col, srgb(under)); col = g.mix(g.mul(g.ramp(nm, 0.54, 0.74), worn * 0.5), col, srgb(under)); col = g.mix(g.mul(g.ramp(cav, 0.54, 0.8), dirt), col, srgb('#100C0A'))
    g.set(Base_Color=col, Roughness=g.ramp(nm, 0.3, 0.7, rough - 0.12, rough + 0.16), Specular_IOR_Level=0.5); n = g.bump(g.ramp(cell, 0, 0.09), 0.6, 0.00028 / scale); n = g.bump(nm, 0.5, 0.0012 / scale, n); n = g.bump(nf, 0.3, 0.0003, n); g.set(Normal=n); return g.m

def metal(name, colour, rough=0.35, metallic=1.0, tarnish='#2E2A20', amt=0.6, scale=1.0, paint=None, chips=0.5):
    g = G(name); P = g.obj; nm, nf, nb = g.noise(P, 120 * scale, 6, 0.7), g.noise(P, 700 * scale, 4), g.noise(P, 30 * scale, 4); t = g.mul(g.ramp(nm, 0.38, 0.66), amt); col = g.mix(t, srgb(colour), srgb(tarnish)); met = g.ramp(t, 0.2, 0.8, metallic, metallic * 0.4)
    if paint: gone = g.ramp(nm, 0.62 - 0.12 * chips, 0.65 - 0.12 * chips); col = g.mix(gone, g.mix(g.ramp(nb, 0.3, 0.7), srgb(paint), g.mix(1, srgb(paint), (0.6, 0.6, 0.6, 1), 'MULTIPLY')), col); met = g.mul(gone, met)
    g.set(Base_Color=col, Metallic=met, Roughness=g.ramp(nf, 0.3, 0.7, rough - 0.08, rough + 0.22), Normal=g.bump(g.add(nm, g.mul(nf, 0.4)), 0.35, 0.0008 / scale)); return g.m

def glass(name, tint='#C8CCC0', dirt=0.4, scale=1.0):
    g = G(name); P = g.obj; d = g.mul(g.ramp(g.noise(P, 60 * scale, 7, 0.72), 0.45, 0.72), dirt); film = g.n('MixShader', g.n('Fresnel', 1.5).outputs[0], g.n('BsdfTransparent', srgb(tint)).outputs[0], g.n('BsdfGlossy', None, 0.03).outputs[0]); dif = g.n('BsdfDiffuse', srgb('#8C8270')); m = g.n('MixShader', d, film.outputs[0], dif.outputs[0]); g.put(g.out.inputs[0], m.outputs[0]); return g.m

def plain(name, colour, rough=0.6, metallic=0.0, emit=0.0, **k):
    g = G(name); g.set(Base_Color=srgb(colour), Roughness=rough, Metallic=metallic, **k)
    if emit: g.set(Emission_Color=srgb(colour), Emission_Strength=emit)
    return g.m

def image(name, path, rough=0.8, translucent=0.0, uv='UVMap', bump=0.0):
    g = G(name); t = g.n('TexImage'); t.image = bpy.data.images.load(path); t.extension = 'EXTEND'; g.set(Base_Color=t.outputs[0], Roughness=rough, Specular_IOR_Level=0.2)
    if translucent: tr = g.n('BsdfTranslucent', t.outputs[0]); m = g.n('MixShader', translucent, g.b.outputs[0], tr.outputs[0]); g.put(g.out.inputs[0], m.outputs[0])
    if bump: g.set(Normal=g.bump(g.noise(g.obj, 130, 5), 0.5, bump))
    return g.m
