"""Corrigal's Light and the things that measure the sea: the Tidewatch tower, its gauge pole, and the pin that jams sluice six.

blender -b --python-exit-code 1 --python props_tide.py -- all | ids... [--look OUT.png]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from props_freehold import *
import props_lib as P

def drumband(g, z0, z1, r0, r1, m, seed_=0):
    """One painted course of the tower: riveted plate, dented, slightly proud of its neighbours."""
    o = surf(lambda u, v: ((lerp(r0, r1, v) + .006 * np.sin(u * 6.283 * 9 + seed_)) * np.cos(u * 6.283), (lerp(r0, r1, v) + .006 * np.sin(u * 6.283 * 9 + seed_)) * np.sin(u * 6.283), lerp(z0, z1, v)), 72, 8, m, g, closed=True); G.dent(o, .016, 1.8, 1, seed_); torus(r0 + .004, .014, (0, 0, z0), L('dark'), g, seg=64, seg2=5)
    n = 26; dots([(math.cos(i * 6.283 / n) * (r0 + .012), math.sin(i * 6.283 / n) * (r0 + .012), z0 + .06) for i in range(n)], .014, L('dark'), g); return o

@prop('light_tower', states=['off'], solid={'boxes': [[0, 0, 4.0, 3.6], [3.3, -0.35, 2.9, 2.3]]}, hp=2600, samples=48)
def light_tower(r, v, st):
    """Corrigal's Light: a boiler-plate tower on a stone drum, painted every spring for forty-one years for ships that were not coming. Nan's house leans on it."""
    on = st != 'off'; dk, ox, stl, cr = L('dark'), L('oxide'), L('steel'), L('cream'); skirt(r, 8.6, 5.4, .16, 22, spread=1.0)
    # stone drum, stepped
    st_ = M('lightstone', '#78736A', rough=.96, var=.35, obj=.2, plates=(.42, .19), wear=.5, wear_color='#A69F90', streak=.6, streak_color='#2A2721', dust=.3, crust=.6, rust=0, soot=.8, raw=True, bump=.8, fade=.2)
    for z0, z1, a in ((-.05, .34, 1.98), (.34, .66, 1.80), (.66, .94, 1.66)): surf(lambda u, w, a=a, z0=z0, z1=z1: (a * np.cos(u * 6.283), a * np.sin(u * 6.283), lerp(z0, z1, w)), 64, 5, st_, r, closed=True); surf(lambda u, w, a=a, z1=z1: (a * w * np.cos(u * 6.283), a * w * np.sin(u * 6.283), z1 + .004 * w), 64, 4, st_, r, closed=True)
    Z, H = .94, 6.1; R = lambda z: lerp(1.42, .98, (z - Z) / H); bands = ['cream', 'rustp', 'cream', 'rustp', 'cream']; hh = H / 5
    for i, m in enumerate(bands): z0 = Z + i * hh; drumband(r, z0, z0 + hh, R(z0), R(z0 + hh), L(m, key='lt' + m, color={'cream': '#A9A08D', 'rustp': '#7E3426'}[m], raw=True, streak=.7), i * 3.1)
    [hullplate(r, w_, h_, (math.cos(q) * (R(z) + .012), math.sin(q) * (R(z) + .012), z), m, math.degrees(q) + 90, -4) for q, z, w_, h_, m in ((-1.9, 2.6, .5, .42, 'teal'), (-1.15, 4.4, .42, .5, 'oxide'), (-2.35, 5.2, .36, .36, 'steel'))]
    for q, z in ((-1.57, 2.15), (-1.30, 3.55), (-1.82, 4.95)): porthole(r, (math.cos(q) * (R(z) + .02), math.sin(q) * (R(z) + .02), z), .13, dk, on, (90, 0, math.degrees(q) + 90))
    ladder(r, (-.66, -1.66, .9), (-.50, -1.02, Z + H + .05), stl, .24, .011, .17)
    # gallery
    zt = Z + H; cyl(1.50, .07, (0, 0, zt + .02), dk, r, verts=48); surf(lambda u, w: (lerp(.5, 1.46, w) * np.cos(u * 6.283), lerp(.5, 1.46, w) * np.sin(u * 6.283), zt + .06 + 0 * u), 60, 4, L('plank_grey'), r, closed=True); [beam((math.cos(a) * .96, math.sin(a) * .96, zt - .52), (math.cos(a) * 1.44, math.sin(a) * 1.44, zt - .02), .05, .06, ox, r, .003) for a in np.arange(12) * math.pi / 6]
    rail(r, [(math.cos(a) * 1.43, math.sin(a) * 1.43, zt + .05) for a in np.linspace(0, 6.283, 21)], stl, .46, 2, .008, .6, .011)
    # lantern room: twelve panes round a lens, under a copper cap
    zl = zt + .08; cyl(.80, .26, (0, 0, zl + .13), L('teal'), r, verts=24); n = 12; gl = lit() if on else unlit()
    for i in range(n):
        a = i * 6.283 / n; b = a + 6.283 / n; m_ = (a + b) / 2; pw = 2 * .76 * math.sin(3.1416 / n); box((.012, pw - .03, .84), (math.cos(m_) * .735, math.sin(m_) * .735, zl + .70), gl, r, (0, 0, math.degrees(m_)), 0); rod((math.cos(a) * .77, math.sin(a) * .77, zl + .26), (math.cos(a) * .77, math.sin(a) * .77, zl + 1.14), .018, dk, r, verts=6)
    torus(.77, .016, (0, 0, zl + .70), dk, r, seg=40, seg2=5); torus(.80, .03, (0, 0, zl + 1.13), ox, r, seg=40, seg2=6)
    cu = M('lightcopper', '#4F6B62', rough=.6, metal=.3, var=.3, wear=.4, wear_color='#8A5A3C', streak=.5, streak_color='#1F2B27', rust=0, dust=.15, raw=True, plates=(.3, 5)); surf(lambda u, w: (.93 * np.cos(w * 1.45) * np.cos(u * 6.283), .93 * np.cos(w * 1.45) * np.sin(u * 6.283), zl + 1.14 + .60 * np.sin(w * 1.45)), 48, 12, cu, r, closed=True); sph(.12, (0, 0, zl + 1.80), cu, r); rod((0, 0, zl + 1.8), (0, 0, zl + 2.75), .010, stl, r); flag(r, (0, 0, zl + 2.5), .62, .30, cloth('nanflag', '#8A3A26', raw=True))
    # Nan's house
    h = group(r, (3.35, -.30, 0), (0, 0, 2)); sl = house(h, 0, 0, 2.7, 1.9, .05, 1.12, .62, wood(*'gwgtp'), 'ogrotg'); doorway(h, (.55, -.97, .05), wood('r')[0], h=.98, ajar=14); window(h, (-.45, -.975, .62), .40, .30, L('plank_dark'), on); window(h, (1.02, -.975, .62), .28, .28, L('plank_dark'), on); flue(h, (.75, .35, 1.5), .75); solar(sl[0], (-.55, .05, .16), .6, .42); tarpatch(sl[0], .55, .40, (.55, -.12, .05)); tyre(sl[0], (.9, .2, .075), .16, .08)
    beam((1.85, -1.02, .06), (4.1, -1.46, .06), .5, .06, L('plank_grey'), r, .004); openboat(group(r, (5.0, -1.55, .02), (3, 0, -58)), 1.7, .62, .30, 'teal'); clutter(r, [('butt', 2.15, -1.55, 0, 0), ('drum', -1.9, -1.35, 0, 0), ('drum', -2.15, -1.05, 0, 0), ('drum', -1.75, -1.75, 0, 20), ('crate', 1.45, -1.95, 0, 12), ('can', 1.85, -2.0, 0, 0), ('coil', .55, -2.2, 0, 0), ('net', -1.25, -2.15, 0, 0), ('stool', 4.35, -1.55, 0, 0), ('bucket', 3.35, -1.55, 0, 0), ('planks', -.4, -2.25, 0, 8)])
    for j in range(2): planter(r, (2.65 + j * .85, -1.62, 0), .7, .34, .14)
    p, q = pole(r, 4.95, -.4, 0, 1.25), (4.65, .3, 1.1); washing(r, p, (3.2, 1.1, 1.3), .10, clothes(), 4); lamp(r, (4.40, -1.28, .92), dk, on=on); bulbs(r, (1.3, -1.1, 1.9), (4.7, -1.25, 1.2), .22, 8); pebbles(r, 34, 9.0, 5.6, size=(.02, .06))

@prop('tide_gauge', solid={'circle': 0.6}, hp=0, samples=48)
def tide_gauge(r, v, st):
    """The board Corrigal read every hour. Black and white feet, red where the houses start."""
    dk, pd, ox = L('dark'), L('plank_dark'), L('oxide'); pl = L('pile'); skirt(r, 2.0, 1.6, .12, 6, spread=.5); H = 5.2
    for x, y, lx in ((-.34, .16, -.02), (.34, .16, .02), (0, .62, 0)): rod((x * 1.5 + (.22 if x > 0 else -.22 if x < 0 else 0), y * 1.3, 0), (x + lx + (.24 if x > 0 else -.24 if x < 0 else 0), y, H - .1), .085, pl, r, r2=.07, verts=12)
    [beam((-.74, .10, z), (.74, .12, z), .07, .10, pd, r, .006) for z in (.9, 2.7, 4.5)]; [torus(.11, .016, (x, .16, z), L('rope'), r, seg=16, seg2=5) for x in (-.60, .60) for z in (.93, 2.72, 4.52)]
    W_ = 1.02; paint = lambda n, c, e: glow(n, c, e)                          # the face looks south, into its own shade: paint that answers a lamp
    def mat_(n, c, e, w='#B9B1A0'): m = M(n, c, rough=.8, var=.16, wear=.35, wear_color=w, streak=.45, rust=0, dust=.1, raw=True); q = m.node_tree.nodes; b = [x for x in q if x.type == 'BSDF_PRINCIPLED'][0]; b.inputs['Emission Color'].default_value = C(c); b.inputs['Emission Strength'].default_value = e; return m
    wt, bk, rd = mat_('gw', '#D8CFB9', .34), mat_('gb', '#1B1D1F', 0, '#8F8677'), mat_('gr', '#A8321E', .30)
    n = 20; hz = (H - .35) / n
    for i in range(n): m = rd if i >= 15 else wt; box((W_, .05, hz - .005), (wob(.005), .02, .22 + (i + .5) * hz), m, r, (wob(.5), 0, wob(.4)), .003)
    for i in range(n):
        z = .22 + (i + .5) * hz; top = i >= 15; m = wt if top else bk; box((W_ * (.46 if i % 2 == 0 else .20), .014, hz * .52), (-W_ * (.27 if i % 2 == 0 else .40), -.014, z - hz * .22), m, r, bevel=0)
        if i % 4 == 0: box((W_, .016, .035), (0, -.016, .22 + i * hz), m, r, bevel=0)
    for i in range(5): label(str(i + 1), .66, (.24, -.03, .22 + (i * 4 + 2) * hz - .22), bk if i * 4 + 2 < 15 else wt, r, (90, 0, 0), .016)
    box((W_ + .10, .09, .07), (0, .01, H - .08), pd, r, bevel=.006); lamp(r, (0, -.10, H + .10), dk); rod((.56, -.06, .3), (.56, -.06, H - .3), .012, L('steel'), r); drum(r, (-1.12, -.35, 0), ox); coil(r, (.95, -.5, 0), .14); ladder(r, (.95, .30, 0), (.82, .16, H - .6), L('steel'), .18, .009, .16); pebbles(r, 12, 2.2, 1.8)

@prop('sluice_pin', states=['ruin'], solid={'box': [2.2, 1.0]}, hp=420, samples=48)
def sluice_pin(r, v, st):
    """Locking pin of the sixth sluice: a steel bar as thick as a man, through two cheeks, with forty years of rust holding it."""
    gone = st == 'ruin'; gm, dk, ox, cb = L('gunmetal'), L('dark'), L('oxide'), L('cobalt'); cn = L('concrete'); box((2.5, 1.15, .22), (0, 0, .08), cn, r, (0, 0, .6), .02)
    for s in (-1, 1): prism([(-.42, 0), (.42, 0), (.30, 1.05), (.12, 1.28), (-.12, 1.28), (-.30, 1.05)], .16, (s * .78, 0, .18), cb if s < 0 else gm, r, (90, 0, 90), .012); [cyl(.035, .05, (s * .88, y, z), ox, r, 'X', verts=8) for y in (-.26, 0, .26) for z in (.34, .62)]; torus(.25, .03, (s * .87, 0, .98), dk, r, 'X', seg=26, seg2=6)
    if not gone:
        cyl(.20, 2.45, (0, 0, .98), L('steel', key='pinsteel', color='#70706C', raw=True, rust=.6), r, 'X', verts=26, bevel=.02); [torus(.205, .022, (x, 0, .98), ox, r, 'X', seg=26, seg2=6) for x in (-.42, -.30, .30, .42)]; cyl(.27, .12, (1.20, 0, .98), L('red'), r, 'X', verts=24, bevel=.012); cyl(.27, .12, (-1.20, 0, .98), L('red'), r, 'X', verts=24, bevel=.012)
    else:
        for s, a in ((-1, 12), (1, -19)): cyl(.20, .62, (s * 1.02, 0, .90 - .05 * s), L('steel', key='pinsteel', color='#70706C', raw=True, rust=.6), r, 'X', (0, a, 0), verts=26, bevel=.03); cyl(.17, .03, (s * .72, 0, .95), L('burnt'), r, 'X', (0, a, 0), verts=16)
        pebbles(r, 22, 2.2, 1.2, L('steel'), (.03, .08)); sph(.5, (0, -.1, .16), L('burnt'), r, (1.2, .8, .10))
    G.chain((-.66, -.34, 1.05), (.66, -.36, 1.0), r, .24); beam((1.28, .42, .18), (1.28, .42, 1.75), .07, .07, dk, r, .004); box((.18, .16, .20), (1.28, .40, 1.82), dk, r, bevel=.01); cyl(.075, .05, (1.28, .30, 1.83), glow('redlamp', '#FF4A2E', 1.8) if not gone else L('glass'), r, 'Y', verts=16)
    pipe(r, [(-1.15, .45, .25), (-1.15, .45, .9), (-.4, .5, .9), (-.4, .5, .25)], .035, ox); box((.62, .02, .20), (0, -.52, .33), wood('r')[0], r, (-8, 0, 1), .003); label('6', .34, (0, -.585, .24), M('gw', '#B9B1A0', rough=.8, raw=True), r, (82, 0, 0), .012)
if __name__ == '__main__': main()
