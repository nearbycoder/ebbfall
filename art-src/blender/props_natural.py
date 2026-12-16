"""Natural scenery: shattered basalt, dead reef, bones, salt. blender -b --python-exit-code 1 --python props_natural.py -- all | ids... [--look OUT.png]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from props_lib import *
import props_lib as P

# Basalt stays a cool grey on purpose: PropSprite tells the sand skirt from the rock by hue (1 - sqrt(b / r) over .18 is sand).
def basalt(): return M('basalt', '#626564', raw=True, rough=0.88, var=0.3, strata=0.6, fade=0.0, wear=0.45, wear_color='#8B8B88', grime=0.9, dust=0.12, crust=0.10, flecks=0.35, bump=0.8, bevel=0.03, streak=.3, streak_color='#252320', soot=.5)
def basalt2(): return M('basalt2', '#6F6E6C', raw=True, rough=0.88, var=0.3, strata=0.55, fade=0.0, wear=0.45, wear_color='#94918C', grime=0.9, dust=0.12, crust=0.10, flecks=0.35, bump=0.8, bevel=0.03, streak=.3, streak_color='#252320', soot=.5)
def scree(r, n, w, d, sizes=(0.12, 0.4), s0=0):
    for i in range(n):
        t = U(0, 2 * math.pi); q = U(.8, 1.12); z = U(*sizes); rock(r, (math.cos(t) * w / 2 * q, math.sin(t) * d / 2 * q, z * .1), (z * 1.3, z, z * .8), basalt() if i % 3 else basalt2(), s0 + i, 9, .05, .02, U(0, 360), res=26)
    pebbles(r, n * 3, w * 1.05, d * 1.05, basalt(), (.015, .06), .7)

@prop('rock_a', 3, solid={'circle': 1.25})
def rock_a(r, v, st):
    a, b = basalt(), basalt2(); skirt(r, 3.0, 2.3, .2, 8)
    if v == 1: rock(r, (-.15, .1, .35), (2.5, 1.9, 2.0), a, 11, rot=20); rock(r, (.95, -.55, .18), (1.3, 1.0, 1.0), b, 12, rot=-30); rock(r, (-1.1, -.6, .1), (.9, .8, .7), a, 13, res=32)
    if v == 2: rock(r, (.2, .1, .3), (2.2, 2.1, 1.7), b, 21, rot=70); rock(r, (-.85, .3, .25), (1.5, 1.3, 1.9), a, 22, rot=10, lean=(-.12, 0)); rock(r, (.7, -.75, .1), (1.0, .8, .6), b, 23, res=32)
    if v == 3: rock(r, (0, .1, .28), (2.8, 1.8, 1.35), a, 31, rot=-15, flat=.6); rock(r, (.25, .35, .9), (1.5, 1.1, .9), b, 32, rot=25); rock(r, (-1.05, -.55, .12), (1.0, .8, .6), b, 33, res=32)
    scree(r, 12, 3.0, 2.3, s0=v * 50)
@prop('rock_b', 3, solid={'box': [4.4, 2.8]})
def rock_b(r, v, st):
    a, b = basalt(), basalt2(); skirt(r, 5.0, 3.5, .3, 11, spread=.9)
    if v == 1: [rock(r, *q) for q in (((-.9, .3, .6), (3.2, 2.7, 3.3), a, 41, 18, .16), ((1.2, .1, .45), (2.6, 2.3, 2.3), b, 42, 16, .14), ((.2, -1.0, .2), (2.0, 1.3, 1.2), a, 43), ((-2.0, -.7, .2), (1.3, 1.1, 1.0), b, 44))]
    if v == 2: [rock(r, *q) for q in (((.9, .35, .6), (3.0, 2.5, 3.0), b, 51, 18, .16), ((-1.3, .2, .5), (2.4, 2.2, 2.6), a, 52, 16, .14), ((-.3, -.9, .3), (2.2, 1.4, 1.5), a, 53), ((2.0, -.8, .15), (1.2, 1.0, .8), b, 54))]
    if v == 3: rock(r, (0, .2, .5), (4.4, 2.9, 2.2), a, 61, 18, .18, flat=.55); rock(r, (-.7, .5, 1.35), (2.4, 1.8, 1.5), b, 62, flat=.6); rock(r, (1.5, -.75, .25), (1.8, 1.3, 1.1), b, 63); rock(r, (-1.9, -.7, .15), (1.3, 1.1, .8), a, 64)
    scree(r, 20, 5.0, 3.5, (.15, .5), v * 70)
@prop('rock_c', 3, solid={'box': [5.6, 2.2]})
def rock_c(r, v, st):
    """Low broken ledge: stacked sheets stepping down to the south."""
    a, b = basalt(), basalt2(); skirt(r, 6.2, 3.0, .2, 11, spread=.9); g = random.Random(v * 9)
    for i in range(6 + v): x = lerp(-2.5, 2.5, i / (5 + v)); rock(r, (x, g.uniform(-.2, .5), g.uniform(.1, .35)), (g.uniform(1.6, 2.4), g.uniform(1.5, 2.1), g.uniform(.8, 1.5)), a if i % 2 else b, v * 100 + i, 14, .1, .035, g.uniform(-25, 25), .5)
    for i in range(4): rock(r, (g.uniform(-2.4, 2.4), g.uniform(-1.0, -.7), .08), (g.uniform(.9, 1.6), g.uniform(.7, 1.0), g.uniform(.35, .6)), b if i % 2 else a, v * 100 + 40 + i, 12, .08, .03, g.uniform(0, 90), .5, 32)
    scree(r, 18, 6.0, 2.9, (.12, .4), v * 90)
@prop('rock_spire', 2, solid={'circle': 1.5})
def rock_spire(r, v, st):
    a, b = basalt(), basalt2(); skirt(r, 3.8, 3.2, .35, 10, spread=.9); z = 0; lean = (.10, .02) if v == 1 else (-.08, .04); n = 9 if v == 1 else 7; H = 7.2 if v == 1 else 5.4
    for i in range(n):
        q = i / n; w = lerp(2.9, 1.0, q ** .75) * (1 + .12 * math.sin(i * 2.3 + v)) * (1.18 if i == n - 2 else 1); h = H / n * 1.75; rock(r, (lean[0] * z + U(-.1, .1), lean[1] * z + U(-.08, .08), z + h * .28), (w, w * U(.8, .95), h), a if i % 3 else b, v * 200 + i, 15, .13, .05, U(0, 360), .78); z += H / n
    rock(r, (1.35, -.7, .25), (1.5, 1.3, 1.3), b, v * 200 + 30); rock(r, (-1.3, -.5, .2), (1.2, 1.1, 1.0), a, v * 200 + 31); scree(r, 16, 3.9, 3.2, (.15, .5), v * 300)
@prop('rock_arch', solid={'boxes': [[-3.5, 0, 2.6, 2.8], [3.55, 0, 2.4, 2.6]]})
def rock_arch(r, v, st):
    a, b = basalt(), basalt2()
    for sx in (-1, 1): [drift(r, sx * 3.5 + U(-1.2, 1.2), U(-1.2, .9), U(.9, 1.5), U(.6, .9), U(.15, .35), U(0, 180), s=i + sx) for i in range(5)]
    for i in range(15):                                                         # stones stepping up one leg, over, and down the other
        t = i / 14 * math.pi; x = -math.cos(t) * 3.4; z = math.sin(t) ** .7 * 3.7; w = lerp(2.5, 1.75, math.sin(t)) * (1 + .1 * math.sin(i * 2.1)); rock(r, (x + U(-.08, .08), U(-.12, .12), z + .25), (w * 1.05, w * .98, w * .95), a if i % 3 else b, 400 + i, 16, .14, .05, U(-20, 20), .72)
    rock(r, (-4.2, -.7, .4), (1.7, 1.4, 1.7), b, 430); rock(r, (4.3, -.6, .3), (1.5, 1.3, 1.3), a, 431); rock(r, (3.1, -1.1, .15), (1.2, .9, .8), b, 432); rock(r, (.5, -.3, .1), (.8, .7, .5), b, 433, res=32)
    for sx in (-1, 1): [rock(r, (sx * 3.5 + U(-1.6, 1.6), U(-1.6, 1.4), .05), (U(.25, .6),) * 2 + (U(.2, .4),), a, 440 + i, 9, .05, .02, res=16) for i in range(9)]

# ---------------------------------------------------------------- dead reef, bleached but not colourless
def reef(name, c, **kw): return M(name, c, rough=.92, var=.25, obj=.12, wear=.6, wear_color='#C9BDA6', grime=.8, fade=.2, crust=.35, bump=.7, streak=.20, streak_color='#4A3C2E', soot=.22, dust=.3, **kw)
def branch(r, p, d, l, rr, m, depth):
    """Staghorn: knuckled, tapering, some tips snapped to a pale stump."""
    q = p + d * l; side = Vector((U(-.12, .12), U(-.12, .12), U(0, .06))) * l; pts = [p, p + d * l * .33 + side, p + d * l * .66 + side * .6, q]; n = len(pts) - 1
    for i, (a, b) in enumerate(zip(pts, pts[1:])): rod(a, b, rr * lerp(1, .84, i / n), m, r, r2=rr * lerp(1, .84, (i + 1) / n), verts=8); sph(rr * lerp(1, .84, (i + 1) / n) * 1.06, tuple(b), m, r, seg=8)
    for i in range(2): t = U(.25, .9); e = (d * .5 + Vector((U(-1, 1), U(-1, 1), U(.0, .8)))).normalized(); o = p + (q - p) * t + side * .6; rod(o, o + e * U(.04, .09), rr * .52, m, r, r2=rr * .30, verts=6)
    if depth == 0 or RNG.random() < .12: return
    for i in range(2 if RNG.random() < .6 else 3): e = (d + Vector((U(-.80, .80), U(-.80, .80), U(-.05, .5)))).normalized(); e.z = max(e.z, .10); branch(r, q, e.normalized(), l * U(.62, .88), rr * .80, m, depth - 1)
@prop('coral_a', 3, solid={'circle': .75}, hp=30)
def coral_a(r, v, st):
    """Staghorn thickets."""
    m = M('staghorn%d' % v, ['#D6C9AF', '#C6A491', '#C9B68A'][v - 1], raw=True, rough=.92, var=.25, obj=.12, wear=.5, wear_color='#D8CBB2', grime=.45, fade=.1, crust=.25, bump=.6, streak=0, rust=0, soot=.1, dust=.25); rock(r, (0, 0, -.02), (1.7, 1.4, .62), basalt2(), 500 + v, flat=.7); skirt(r, 2.0, 1.7, .14, 6, spread=.6)
    for i in range(13): t = i * 2.4 + v; q = .08 + .045 * i; branch(r, Vector((math.cos(t) * q, math.sin(t) * q * .8, .22)), Vector((math.cos(t) * .75, math.sin(t) * .7, U(.7, 1.2))).normalized(), U(.24, .36), .043, m, 3)
    for i in range(34): t = U(0, 6.28); a = Vector((math.cos(t) * U(.65, 1.15), math.sin(t) * U(.55, .95), .02)); e = a + Vector((U(-.16, .16), U(-.16, .16), U(0, .03))); rod(a, e, U(.012, .028), m, r, verts=6); rod(a.lerp(e, .5), a.lerp(e, .5) + Vector((U(-.08, .08), U(-.08, .08), .02)), .012, m, r, verts=5)
@prop('coral_b', 3, solid={'circle': .95}, hp=60)
def coral_b(r, v, st):
    """Brain coral domes and table coral."""
    ms = [reef('brain%d' % v, ['#D9C199', '#CBA98A', '#B8B29A'][v - 1], flecks=.4), reef('table%d' % v, ['#D69F8A', '#E0CFB0', '#D9B878'][v - 1])]; skirt(r, 2.3, 1.9, .16, 7, spread=.7)
    def brain(x, y, R, h, s):
        nu, nv = 120, 44
        def fn(u, w): t = u * 2 * math.pi; a = w * math.pi * .56; X = np.cos(t) * np.sin(a); Y = np.sin(t) * np.sin(a); Z = np.cos(a); p = np.stack([X, Y, Z], -1) * R * 2.6 + s; n = noise3(p) + .55 * noise3(p * 1.9 + 5); g = np.abs(np.sin(n * 7.5)) ** .6; q = R * (1 + .07 * g + .07 * noise3(p * .4)); return x + X * q, y + Y * q, Z * q * h
        surf(fn, nu, nv, ms[0], r, closed=True, flip=True)
    def table(x, y, z, R, s):
        def fn(u, w): a = u * 6.283; n3 = lambda f, q=0.0: noise3(np.stack([np.cos(a) * w * R * f + s * 3 + q, np.sin(a) * w * R * f, w * 0], -1)); e = noise3(np.stack([np.cos(a) * 1.6 + s, np.sin(a) * 1.6, w * 0], -1)); f2 = noise3(np.stack([np.cos(a) * 9 + s, np.sin(a) * 9, w * 0], -1)); q = R * w * (1 + .30 * e + .10 * f2 * w ** 4); return x + np.cos(a) * q, y + np.sin(a) * q * .9, z + .15 * w ** 2 + .10 * n3(1.6) + .030 * np.abs(n3(9)) + .020 * n3(22) + .014 * np.abs(np.sin(w * 17 + 3 * e))
        surf(fn, 190, 46, ms[1], r, closed=True, solid=.030, cut=lambda X, Y, Z: np.maximum(noise3(np.stack([X * 2.6 + s * 9, Y * 2.6, Z * 0], -1)) - .72 + .52 * smooth(.50, 1.0, np.hypot(X - x, (Y - y) / .9) / R), -1)); [rod((x + math.cos(t) * .10 * R, y + math.sin(t) * .10 * R, z * .45), (x + math.cos(t) * .55 * R, y + math.sin(t) * .50 * R, z + .02), .035, ms[1], r, r2=.02, verts=6) for t in np.arange(7) * .9 + s]; cyl(.14 * R + .1, z, (x, y, z / 2), ms[1], r, r2=.2 * R + .1, verts=14)
    if v == 1: brain(-.25, .1, .85, .8, 1); brain(.75, -.4, .48, .8, 4); brain(-.95, -.55, .34, .8, 7); table(.75, .45, .75, .62, 1)
    if v == 2: table(-.35, .25, 1.05, .95, 2); table(.35, -.25, .62, .75, 5); table(.8, .4, .85, .5, 3); brain(-.75, -.6, .42, .8, 9); brain(.9, -.65, .28, .9, 12)
    if v == 3: brain(.3, .1, .78, .95, 15); brain(-.65, -.05, .6, .85, 18); brain(0, -.8, .36, .8, 21); brain(1.0, -.5, .26, .8, 22); brain(-1.15, .35, .3, .8, 25)
    pebbles(r, 12, 2.5, 2.0, ms[1], (.04, .09))
@prop('coral_c', 3, solid={'circle': .75}, hp=25)
def coral_c(r, v, st):
    """Sea fans and organ-pipe sponges."""
    fan = reef('fan%d' % v, ['#C98372', '#CDA058', '#B98C9C'][v - 1]); spo = M('sponge%d' % v, ['#D8C8A4', '#CDB89C', '#D6C294'][v - 1], raw=True, rough=.95, var=.2, obj=.18, wear=.3, wear_color='#E4D8BC', grime=.12, fade=0, crust=.2, streak=.1, rust=0, soot=.05, dust=.2, bump=.7); spo.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = 0; rock(r, (0, 0, -.02), (1.7, 1.3, .6), basalt(), 520 + v, flat=.7); skirt(r, 2.0, 1.6, .14, 6, spread=.6)
    def seafan(x, y, R, rot, tilt):
        g = group(r, (x, y, .15), (tilt, 0, rot))
        def grow(a, ang, l, w, d):
            b = (a[0] + math.sin(ang) * l, U(-.02, .02), a[2] + math.cos(ang) * l); rod(a, b, w, fan, g, r2=w * .8, verts=5)
            if d: [grow(b, ang + s * U(.14, .40), l * U(.74, .93), w * .76, d - 1) for s in (-1, 1) if d > 4 or RNG.random() > .10]
        grow((0, 0, 0), 0, R * .25, .030 * R + .006, 6)
    def pipes(x, y, n, h):
        for i in range(int(n * 2.2)):
            t = i * 2.4; q = .085 * math.sqrt(i); px, py = x + math.cos(t) * q, y + math.sin(t) * q; hh = h * U(.35, 1.0) * (1 - .022 * i) * .9; rr = U(.050, .085); s_ = U(0, 50); br = U(.0, .30) * (RNG.random() < .4)
            surf(lambda u, w: ((rr * (1 + .30 * w) * (1 + .10 * noise3(np.stack([np.cos(u * 6.283) * 2 + s_, np.sin(u * 6.283) * 2, w * 5], -1))) * np.where(w > .86, 1 - (w - .86) * 1.9, 1)) * np.cos(u * 6.283) + px + math.cos(t) * .16 * w * hh, (rr * (1 + .30 * w) * np.where(w > .86, 1 - (w - .86) * 1.9, 1)) * np.sin(u * 6.283) + py + math.sin(t) * .13 * w * hh, hh * np.minimum(w / .84, 1) * (1 - br * np.maximum(0, noise3(np.stack([np.cos(u * 6.283) * 1.5 + s_, np.sin(u * 6.283) * 1.5, u * 0], -1)))) - .14 * np.maximum(0, w - .86) / .14 * hh), 16, 22, spo, r, closed=True, flip=True)
    if v == 1: seafan(-.4, .25, 1.7, 14, 14); seafan(.55, .1, 1.2, -18, 10); pipes(.35, -.5, 6, .6)
    if v == 2: seafan(.4, .3, 1.65, -12, 14); pipes(-.5, -.05, 9, 1.0); seafan(.65, -.4, .85, 20, 8)
    if v == 3: pipes(.5, .05, 8, 1.1); pipes(-.55, -.4, 6, .55); seafan(-.5, .3, 1.6, 18, 14)
@prop('kelp_dry', 2)
def kelp_dry(r, v, st):
    ms = [M('kelp%d' % i, c, rough=.6, var=.35, obj=.2, wear=.3, wear_color='#C8B487', grime=.6, fade=.4) for i, c in enumerate(('#574A31', '#665537', '#443A2A'))]; rock(r, (0, 0, 0), (.9, .7, .5), basalt(), 540 + v); drift(r, .1, -.1, 1.1, .8, .12, s=v)
    for i in range(26 + v * 3):
        t = i * 2.4 + v; l = U(.6, 1.65); h = U(.04, .36) * (1 if i % 3 else 1.4); w = U(.030, .070); c, s = math.cos(t), math.sin(t); ph = U(0, 6)
        surf(lambda u, q: (c * l * u + .22 * np.sin(u * 4 + ph) * -s * u - s * (q - .5) * w * np.sin(u * 2.9 + .22) * 2, s * l * u * .85 + .22 * np.sin(u * 4 + ph) * c * u + c * (q - .5) * w * np.sin(u * 2.9 + .22) * 2, .22 + h * np.sin(np.minimum(u * 2.6, 2.75)) - .2 * u + .035 * np.sin(u * 16 + ph) * (q - .5) * 2), 22, 3, ms[i % 3], r, solid=.006, cut=lambda x, y, z: noise3(np.stack([x * 11, y * 11, z * 0], -1)) - .52)
        if i % 4 == 0: sph(.038, (c * l * .4, s * l * .34, .22 + h * .85), ms[1], r, (1.4, 1, 1), 10, (0, 0, math.degrees(t)))

# ---------------------------------------------------------------- remains
@prop('bones_leviathan', solid={'boxes': [[-4.3, 0, 3.4, 1.9], [1.2, 0, 7.4, 1.2]]})
def bones_leviathan(r, v, st):
    """Forty-year-old skeleton of something enormous: blunt plated skull, arching ribs, a tail wandering off into the silt."""
    m = M('bone_', '#A79B84', raw=True, rough=.9, var=.28, obj=.12, wear=.5, wear_color='#C3B8A0', grime=.8, fade=.1, crust=.35, bump=.6, streak=.3, streak_color='#4A3B2A', rust=0, soot=.35, dust=.3); dk = M('bone_dark', '#86775E', raw=True, rough=.9, var=.25, wear=.2, grime=.8, crust=.2, rust=0); [drift(r, x, y, rx, ry, h, a, s=x) for x, y, rx, ry, h, a in ((-4.2, -.5, 2.2, 1.1, .45, 5), (0, -.2, 2.6, 1.3, .35, 10), (2.8, .2, 2.0, 1.0, .3, -15), (5.0, -.4, 1.5, .7, .22, -20), (-2.3, 1.0, 1.4, .7, .25, 0), (.5, 1.5, 1.8, .7, .25, 5))]
    spine = [(-2.6 + i * .52 + U(-.05, .05), .12 * math.sin(i * .45) - .02 * i + U(-.03, .03) * (1 + i * .25), lerp(1.22, .12, (i / 17) ** 1.15)) for i in range(18)]
    def limb(pts, r0, r1, fx=1.25, s0=0.0, mt=None, knob=.25):
        """A worn bone along a bent line: oval, swollen at the near end, pitted, the far end snapped."""
        P_ = np.array(pts, float); tt = np.linspace(0, 1, len(P_)); at = lambda w: np.stack([np.interp(w, tt, P_[:, i]) for i in range(3)], -1)
        def fn(u, w): d = at(np.clip(w + .02, 0, 1)) - at(np.clip(w - .02, 0, 1)); d /= np.linalg.norm(d, axis=-1, keepdims=True) + 1e-9; e1 = np.cross(d, [0, 1.0, .25]); e1 /= np.linalg.norm(e1, axis=-1, keepdims=True) + 1e-9; e2 = np.cross(d, e1); a = u * 6.283; n = noise3(np.stack([np.cos(a) * .8 + s0, np.sin(a) * .8, w * 7], -1)); n2 = noise3(np.stack([np.cos(a) * 3 + s0, np.sin(a) * 3, w * 22], -1)); R = lerp(r0, r1, w) * (1 + .28 * n + .16 * n2 + knob * np.exp(-(w / .07) ** 2)) * np.sqrt(np.clip(w / .035, 0, 1)) * np.sqrt(np.clip((1 - w) / .030, 0, 1)); q = at(w) + (e1 * np.cos(a)[..., None] * fx + e2 * np.sin(a)[..., None] / fx) * R[..., None]; return q[..., 0], q[..., 1], q[..., 2]
        surf(fn, 14, max(14, len(pts) * 3), mt or m, r, closed=True)
    def vertebra(p, s, rot, spine_=1.0, wings=(1, 1), s0=0.0):
        g = group(r, p, rot); cap = lambda w: np.where((w < .001) | (w > .999), 0, 1 - .28 * np.sin(np.clip((w - .083) / .834, 0, 1) * math.pi)); surf(lambda u, w: ((np.clip((w - .083) / .834, 0, 1) - .5) * (.40 * s + .06), .21 * s * np.cos(u * 6.283) * cap(w) * (1 + .12 * noise3(np.stack([np.cos(u * 6.283) * 2 + s0, np.sin(u * 6.283) * 2, w * 3], -1))), .20 * s * np.sin(u * 6.283) * cap(w) * (1 + .12 * noise3(np.stack([np.cos(u * 6.283) * 2 + s0 + 4, np.sin(u * 6.283) * 2, w * 3], -1)))), 20, 12, m, g, closed=True)
        def fin(a, b, w0, w1, t): a, b = Vector(a), Vector(b); surf(lambda u, w: (lerp(a.x, b.x, w) + np.cos(u * 6.283) * lerp(w0, w1, w) * (1 + .25 * noise3(np.stack([u * 0 + s0, w * 5, u * 0 + a.y], -1))), lerp(a.y, b.y, w) + np.sin(u * 6.283) * t * (1 - .4 * w), lerp(a.z, b.z, w) + .05 * np.cos(u * 6.283 * 1) * w), 12, 9, m, g, closed=True, solid=0); sph(w1 * .9, tuple(b), m, g, (1, .5, .6), 8)
        if spine_ > .15: fin((-.02, 0, .10 * s), (-.24 * s * spine_, 0, (.12 + .56 * spine_) * s), .11 * s, .06 * s, .030)
        for q, sd in zip(wings, (-1, 1)):
            if q: g2 = group(g, (0, 0, 0), (sd * (90 - 14) * -1, 0, 0)); surf(lambda u, w: (np.cos(u * 6.283) * lerp(.085, .05, w) * s * np.sqrt(np.clip((1 - w) / .12, 0, 1)) - .05 * w, np.sin(u * 6.283) * .024 * np.sqrt(np.clip((1 - w) / .12, 0, 1)), (.12 + .34 * q * w) * s), 10, 7, m, g2, closed=True)
    for i, p in enumerate(spine):
        s = lerp(1, .42, i / 17); a = math.degrees(math.atan2(*(Vector(spine[min(17, i + 1)]) - Vector(spine[max(0, i - 1)])).xy.yx))
        if i == 14: continue
        vertebra(p, s, (wob(5) + (28 if i in (12, 16) else 0), 4 + wob(5), a + wob(5) * (1 + i * .12)), U(.75, 1.05) if i not in (3, 8, 13) else .35, (U(.8, 1.1) * (i not in (5, 11)), U(.8, 1.1) * (i != 9)), i * 1.7)
    vertebra((4.95, -1.05, .10), .55, (80, 10, 40), .8, (1, 0), 40); vertebra((-.6, -1.75, .10), .75, (70, 0, 120), .5, (0, 1), 41); vertebra((2.9, 1.35, .08), .5, (95, 0, 20), .9, (1, 1), 42)
    for i in range(11):                                                         # ribs: some whole, some snapped short, some gone
        p = spine[i]; R = 1.62 * math.sin((i + 2.4) / 13.8 * math.pi) ** .7
        for sd in (-1, 1):
            if (i, sd) in ((7, -1), (3, 1), (10, 1)): continue
            full = {(5, -1): .42, (9, 1): .5, (2, -1): .66, (6, 1): .72, (0, -1): .55}.get((i, sd), 1.0); zc = p[2] * .30; H_ = p[2] + .16 - zc; R_ = R * U(.92, 1.08); sw = U(.30, .55); t1 = lerp(82, -38, full); n = int(22 * full) + 4
            limb([(p[0] + sw * ((82 - t) / 120) ** 1.4 * 1.1 + .02 * math.sin(t * .1 + i), p[1] + sd * R_ * math.cos(rad(t)) ** .9 * (1 if t > 0 else 1), zc + H_ * math.sin(rad(t)) * (1 if t > 0 else 1.15)) for t in np.linspace(82, t1, n)], .078, .050 if full == 1 else .060, 1.3, i * 3.1 + sd)
    for x, y, l, a in ((1.0, -2.15, 1.5, 12), (4.4, 1.0, 1.1, 70), (-1.7, 1.75, 1.2, -24)): limb([(x + math.cos(rad(a + q * 46)) * l * (q - .5), y + math.sin(rad(a + q * 46)) * l * (q - .5), .05 + .05 * math.sin(q * 3.1)) for q in np.linspace(0, 1, 12)], .062, .040, 1.2, x)
    g = group(r, (-4.3, .05, .62), (0, -5, 4)); wid = lambda q: .98 * np.sin(np.clip(q * 1.02 + .13, 0, 1) * math.pi) ** .6 * (1 - .62 * smooth(.34, .62, q)) + .13 * (1 - q) + .06      # skull: broad braincase, long narrow beak
    eye = lambda x, y, s_=1.0: ((x - .12) / .42) ** 2 + ((np.abs(y) - .66) / .24) ** 2
    def skull(u, q): a = u * math.pi; c, n_ = np.cos(a), np.sin(a); x = 1.45 - 3.75 * q; hgt = .98 * np.sin(np.clip(q * .95 + .12, 0, 1) * math.pi) ** .75 * (1 - .5 * smooth(.3, .6, q)) + .1; y = wid(q) * np.sign(c) * np.abs(c) ** .85; z = .12 + hgt * n_ ** .8 + .13 * np.exp(-(c / .13) ** 2) * (1 - smooth(.45, .7, q)) + .1 * np.exp(-((eye(x, y) - 1.5) / .55) ** 2); return x, y, z
    surf(skull, 130, 150, m, g, solid=.08, cut=lambda x, y, z: np.maximum.reduce([1 - eye(x, y) + .22 * noise3(np.stack([x * 5, y * 5, z * 0], -1)), 1 - ((x + 1.35) / .34) ** 2 - ((np.abs(y) - .13) / .075) ** 2, 1 - ((x - 1.05) / .34) ** 2 - ((y - .30) / .26) ** 2 + .9 * noise3(np.stack([x * 4 + 3, y * 4, z * 0], -1)), .10 - np.abs(y - .05 + .05 * np.sin(x * 9) + .04 * noise3(np.stack([x * 12, y * 0, z * 0], -1))) * 9 - 9 * np.maximum(0, .25 - x), x - 1.38 + .22 * noise3(np.stack([y * 3, x * 0, z * 3], -1))]))
    sph(.8, (-.05, 0, .2), L('black', key='void'), g, (1.3, .85, .55)); [surf(lambda u, w, sd=sd: (1.15 - 3.3 * w + .05 * np.cos(u * 6.283), sd * ((.98 - .78 * w ** 1.5) + (.1 + .05 * (1 - w)) * np.cos(u * 6.283) * np.sqrt(np.clip(w / .05, 0, 1))) + sd * .16, -.3 + (.17 * (1 - .5 * w)) * np.sqrt(np.clip(w / .05, 0, 1)) * np.sin(u * 6.283) * (1 + .5 * np.exp(-((w - .08) / .1) ** 2))), 14, 30, m, g, closed=True) for sd in (-1, 1)]
    for i in range(13):
        for sd in (-1, 1):
            if (i, sd) in ((3, -1), (4, -1), (8, -1), (6, 1)): continue
            l = U(.14, .25); b_ = (-.35 - i * .150 + wob(.02), sd * (.98 - .78 * ((1.5 + i * .150) / 3.3) ** 1.5 + .1), -.16); rod(b_, (b_[0] + U(.02, .07), b_[1] + sd * .02, b_[2] + l), .046, m, g, r2=.010 if RNG.random() > .3 else .026, verts=8)
    for i in range(10): limb([(x, y, .03), (x + dx * .5, y + dy * .5 + .03, .05), (x + dx, y + dy, .02)], U(.025, .045), .02, 1.2, i, dk) if (q := (U(-3, 5), U(-2.0, 1.6), U(-.3, .3), U(-.2, .2))) and (x := q[0]) is not None and (y := q[1]) is not None and (dx := q[2]) is not None and (dy := q[3]) is not None else None
    pebbles(r, 26, 10, 3.6, dk, (.02, .07), .2)
@prop('shell_giant', 2, solid={'circle': 1.2})
def shell_giant(r, v, st):
    kw = dict(raw=True, rough=.8, var=.25, obj=.06, wear=.6, wear_color='#C9BCA6', grime=.75, fade=.15, crust=.4, streak=.2, rust=0, dust=.35, soot=.3, bump=.5); m = M('shellout%d' % v, ['#A28E76', '#9C8B72'][v - 1], **kw); inn = M('nacre%d' % v, ['#A5928A', '#A2948E'][v - 1], raw=True, rough=.45, var=.15, wear=0, grime=.6, fade=0, rust=0, dust=.3)
    drift(r, .5, -.55, 1.3, .7, .16, 8, s=1 + v); drift(r, -.9, -.35, .9, .6, .12, -14, s=2 + v); drift(r, .9, .4, .8, .6, .10, 30, s=3 + v); barn = M('barnacle', '#8E877B', raw=True, rough=1, var=.3, wear=.4, grime=.9, rust=0)
    def barnacles(at, n, sp):
        for _ in range(n): q = U(.018, .042); x, y, z = at; cyl(q, q * 1.1, (x + random.Random(_ * 7 + v).gauss(0, sp), y + random.Random(_ * 11 + v).gauss(0, sp * .8), z + q * .3), barn, r, r2=q * .55, verts=8, rot=(wob(25), wob(25), 0), bevel=0)
    if v == 1:                                                                  # coiled shell on its side: ribbed, chipped at the lip, a hole knocked through one whorl
        dkm = M('shellstripe', '#7A5644', **kw); g = group(r, (-.15, .1, .42), (18, -8, 12)); T = 2.6 * 2 * math.pi
        def fn(w0, w1, scale=1.0):
            def f(u, w): t = lerp(w0, w1, w) * T; R = 1.18 * np.exp(-(T - t) * .145); q = u * 2 * math.pi; n = noise3(np.stack([np.cos(q) * 1.4, np.sin(q) * 1.4, t * 1.3], -1)); rib = np.abs(np.sin(t * 6.5 + .35 * np.sin(q))) ** .55; a = R * .62 * scale * (1 + .065 * rib + .014 * np.sin(t * 61 + 2 * n) + .05 * n); cx = R * np.cos(t); cy = R * np.sin(t); return cx + a * np.cos(q) * np.cos(t), cy + a * np.cos(q) * np.sin(t), a * np.sin(q) * .95 + (T - t) * .028
            return f
        rg = random.Random(5); n = 46; hole_ = lambda x, y, z: np.maximum(.16 - np.hypot(x - .98, y - .52) + .13 * noise3(np.stack([x * 6, y * 6, z * 6], -1)), 0)
        lip = lambda x, y, z: np.where(x > .2, .0, -1) + .6 * noise3(np.stack([x * 5, y * 5, z * 5], -1)) - .12
        for i in range(n): surf(fn(i / n, (i + 1) / n), 44, 9, dkm if rg.random() < .30 else m, g, closed=True, solid=.02 if i > n - 8 else 0, cut=lip if i >= n - 2 else hole_ if i > n - 12 else None)
        surf(fn(.80, .985, .90), 30, 14, inn, g, closed=True, flip=True); barnacles((-.75, .55, .95), 22, .12); barnacles((.15, -.55, .72), 12, .09)
    else:                                                                       # two valves of a giant fan shell, one flat and silted, the other broken and leaning on it
        def valve_(g, mt, inside, bowl, cut=None):
            def fn(u, w): a = (u - .5) * 2.25; e = noise3(np.stack([a * 3 + 4, a * 0, a * 0 + bowl], -1)); e2 = noise3(np.stack([a * 14, a * 0, a * 0 + bowl], -1)); rr = w * 1.80 * (1 + .025 * np.cos(u * 2 * math.pi * 13)) * (1 - .07 * np.abs(a) ** 3) * (1 + .07 * np.minimum(0, e) * w + .03 * e2 * w); rib = .042 * np.cos(u * 2 * math.pi * 13) * np.minimum(1, w * 1.4); return rr * np.sin(a) * .98, bowl * (np.sin(np.clip(w, 0, 1) * math.pi * .62) ** .8 * .50 * np.cos(a * .9) + rib + .012 * np.sin(w * 75 + 3 * e) * w + .02 * e), rr * np.cos(a)
            surf(fn, 208, 60, mt, g, solid=.035, cut=cut)
            if inside: surf(lambda u, w: tuple(c - (bowl * .045 if i == 1 else 0) for i, c in enumerate(fn(u, w * .97))), 104, 26, inside, g, cut=cut)
        bite = lambda x, y, z: np.maximum(noise3(np.stack([x * 3.1, z * 3.1, z * 0 + 2], -1)) + .30 * smooth(1.2, 1.8, np.hypot(x, z)) - .52, 0)
        g = group(r, (-.12, .62, .34), (100, 4, 8)); valve_(g, m, None, 1, bite); g2 = group(r, (.62, .55, .02), (-24, 14, -20)); valve_(g2, m, inn, 1, lambda x, y, z: np.maximum(.55 * z + x * .9 - .95 + .45 * noise3(np.stack([x * 2.2, z * 2.2, z * 0 + 7], -1)), 0)); barnacles((-.55, -.10, .78), 26, .13); barnacles((.28, .18, .82), 10, .08); drift(r, -.15, -1.02, 1.15, .36, .20, 4, s=6); [surf(lambda u, w: ((u - .5) * .3 * (1 - .6 * w), w * .24, .02 + .03 * np.cos(u * 12) + .04 * np.sin(u * 3)), 14, 6, m, group(r, (U(-1.3, 1.4), U(-1.1, -.8), .03), (wob(16), wob(16), U(0, 360))), solid=.02) for _ in range(6)]
    pebbles(r, 16, 3.1, 2.3, m, (.03, .08))
@prop('salt_pillar', 3, solid={'circle': .85})
def salt_pillar(r, v, st):
    """Hoodoos of crystallised brine."""
    kw = dict(raw=True, rough=.85, var=.22, strata=.6, wear=.6, wear_color='#EDE5D3', grime=.30, fade=0, bump=.6, rust=0, streak=.15, streak_color='#8A7862', soot=0, dust=.2, crust=.1, emit=.05); m = M('saltrock', '#DFD0B8', **kw); pk = M('saltpink', '#CDB7A1', **kw)
    for i in range(7): t = i * .9; drift(r, math.cos(t) * 1.0, math.sin(t) * .8, U(.6, 1.0), U(.4, .7), U(.12, .25), U(0, 180), '#E3D9C8', i + v)
    def col(x, y, H, w, s, lean=0):
        n = max(3, int(H / .34)); z = 0
        for i in range(n): q = i / n; ww = w * (1 - .55 * q) * (1 + .2 * math.sin(i * 1.9 + s)) * (1.35 if i == n - 1 else 1); rock(r, (x + lean * z, y, z + .2), (ww, ww * .92, H / n * 2.0), pk if i % 4 == 2 else m, s * 10 + i, 12, .07, .07, U(0, 360), .8); z += H / n
    if v == 1: col(0, .1, 2.9, 1.5, 61, .05); col(-.75, -.35, 1.3, .9, 62); col(.8, -.25, .8, .8, 63)
    if v == 2: col(.25, .15, 2.1, 1.6, 64, -.04); col(-.65, .1, 2.5, 1.1, 65, -.08); col(.75, -.5, .7, .7, 66)
    if v == 3: col(-.1, .1, 1.5, 1.9, 67); col(.6, .2, 2.3, .9, 68, .08); col(-.8, -.3, .9, .8, 69); col(.4, -.7, .5, .7, 70)
    for i in range(26): t = U(0, 6.28); q = U(.75, 1.25); box((U(.06, .16),) * 2 + (U(.06, .14),), (math.cos(t) * q * 1.05, math.sin(t) * q * .85, .05), m, r, (U(0, 40), U(0, 40), U(0, 90)), .006)
def trunk(r, pts, rad0, rad1, m, s=0.0, twist=2.2, hollow=True, root=0.0):
    """Sea-worn timber: oval, fluted, twisted grain, knots, ends broken to splinters and worn hollow."""
    P_ = np.array(pts, float); tt = np.linspace(0, 1, len(P_)); at = lambda w: np.stack([np.interp(w, tt, P_[:, i]) for i in range(3)], -1); l = np.linalg.norm(np.diff(P_, axis=0), axis=1).sum()
    def fn(u, w):
        e = .004; c = (at(np.clip(w - .06, 0, 1)) + at(w) * 2 + at(np.clip(w + .06, 0, 1))) / 4; d = at(np.clip(w + e, 0, 1)) - at(np.clip(w - e, 0, 1)); d /= np.linalg.norm(d, axis=-1, keepdims=True) + 1e-9; sd = np.cross(d, [0, 0, 1.0]); sd /= np.linalg.norm(sd, axis=-1, keepdims=True) + 1e-9; up = np.cross(sd, d); a = u * 6.283 + twist * w
        n = noise3(np.stack([np.cos(u * 6.283) * 1.3 + s, np.sin(u * 6.283) * 1.3, w * l * 1.1], -1)); fl = np.abs(noise3(np.stack([np.cos(a) * 3.4 + s, np.sin(a) * 3.4, w * l * .35], -1))); fi = noise3(np.stack([np.cos(a) * 11 + s, np.sin(a) * 11, w * l * .7], -1)); kn = np.maximum(0, noise3(np.stack([np.cos(u * 6.283) * 2.2 + s + 9, np.sin(u * 6.283) * 2.2, w * l * 2.2], -1)) - .34)
        R = lerp(rad0, rad1, w ** .8) * (1 + .22 * n - .34 * np.minimum(fl, .35) + .10 * fi + .7 * kn) + root * np.exp(-(w * l / .16) ** 2); q = c + (sd * np.cos(u * 6.283)[..., None] * 1.12 + up * np.sin(u * 6.283)[..., None] * .86) * R[..., None]; end = ((w < .001) | (w > .999)); q = q + d * (np.where(w > .9, (w - .9) * 10, 0) - np.where(w < .1, (.1 - w) * 10, 0))[..., None] * (.22 * R * (fi * 1.6 + fl))[..., None]; return q[..., 0], q[..., 1], q[..., 2]
    surf(fn, 46, max(24, int(l * 46)), m, r, closed=True); inn = M('rotwood', '#2E2720', raw=True, rough=1, wear=0, rust=0, streak=0, dust=.2)
    for w0 in (0.0, 1.0):
        x, y, z = [c for c in fn(np.linspace(0, 1, 24), np.full(24, w0))]; c = np.stack([x, y, z], -1); m0 = c.mean(0); d = (P_[0] - P_[1]) if w0 == 0 else (P_[-1] - P_[-2]); d = d / np.linalg.norm(d); v_ = [tuple(p) for p in c] + [tuple(p * .55 + m0 * .45 - d * .03) for p in c] + [tuple(m0 - d * .10)]; P._mesh(v_, [(i, (i + 1) % 24, 24 + (i + 1) % 24, 24 + i) for i in range(24)] + [(24 + i, 24 + (i + 1) % 24, 48) for i in range(24)], inn, r)
@prop('driftwood', 3, solid={'box': [2.8, .6]}, hp=30)
def driftwood(r, v, st):
    """Whole trees the sea stripped and left."""
    m = M('bleachwood', '#857B6B', raw=True, rough=.97, var=.3, wear=.4, wear_color='#A09684', grime=.95, fade=.35, crust=.3, bump=.7, streak=.3, streak_color='#2B241D', soot=.5, dust=.35); [drift(r, U(-1.2, 1.2), U(-.35, .1), U(.6, 1.0), U(.22, .38), U(.05, .11), U(-12, 12), s=i + v) for i in range(5)]
    if v == 1: trunk(r, [(-1.42, -.06, .20), (-.8, .0, .19), (-.1, .08, .17), (.6, .05, .18), (1.15, -.06, .20), (1.50, -.12, .26)], .19, .085, m, 1, root=.09); trunk(r, [(.35, .07, .20), (.70, .26, .40), (1.05, .34, .46)], .065, .026, m, 4); trunk(r, [(-.2, .05, .22), (-.05, -.18, .46), (.05, -.26, .66)], .060, .024, m, 7); trunk(r, [(.9, 0, .2), (1.15, -.25, .30), (1.30, -.42, .22)], .045, .018, m, 9)
    if v == 2: trunk(r, [(1.45, .12, .17), (.7, .14, .16), (-.1, .10, .15), (-.9, .22, .15), (-1.42, .16, .17)], .155, .10, m, 11); trunk(r, [(-1.15, -.34, .10), (-.3, -.28, .11), (.6, -.42, .09), (1.1, -.36, .07)], .095, .045, m, 14); trunk(r, [(-.45, .12, .20), (-.70, -.02, .38), (-.82, -.06, .52)], .048, .020, m, 15); trunk(r, [(-.55, -.02, .24), (.10, .02, .28), (.55, -.10, .22)], .045, .030, m, 18)
    if v == 3: trunk(r, [(-1.30, .02, .24), (-.6, .06, .22), (.2, -.04, .20), (.9, .05, .18), (1.45, .16, .17)], .215, .10, m, 21, root=.16); trunk(r, [(.0, .0, .24), (.32, -.26, .40), (.62, -.40, .42), (.95, -.44, .30)], .075, .030, m, 24)
    if v != 2: [trunk(r, [(-1.36, .02, .22), (-1.50 - .10 * abs(math.cos(t)), .02 + .22 * math.cos(t), .20 + .22 * math.sin(t)), (-1.55 - .12 * (i % 2), .02 + U(.34, .50) * math.cos(t), max(.02, .18 + U(.34, .46) * math.sin(t)))], .060, .016, m, 30 + i) for i, t in enumerate(np.linspace(-.2, 5.6, 9))]
    [rod((x, y, .015), (x + U(-.25, .25), y + U(-.12, .12), U(.01, .04)), U(.006, .014), m, r, verts=6) for x, y in [(U(-1.5, 1.5), U(-.6, -.2)) for _ in range(12)]]; pebbles(r, 10, 3.2, 1.1)
if __name__ == '__main__': main()
