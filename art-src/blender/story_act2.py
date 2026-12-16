"""Stills for the second act."""
from story_sets import *
import story_kit as S
TEX = WORK + '/tex'
def texture(name):
    """Painted sheets (the chart, the sea behind the glass) come from story_paint.py."""
    f = f'{TEX}/{name}.png'
    if not os.path.exists(f): subprocess.run([PY, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'story_paint.py'), name], check=True)
    return f

@panel
def marrow():
    """The bucket wheel: a horizon that eats."""
    LIT['k'] = 40; GROUND['dry'] = '#7E4A34'
    stage('marrow', dict(sun=(174, 11), haze=5.5, clouds=[dict(cover=.30, size=1.8, base=2.2, top=2.9, density=16, stretch=2.4, wind=30, seed=61)]), air=dict(b0=.0062, H=8, b1=.0007, shafts=.8, tint=(1.22, .80, .58), turb=.35, tf=.05, lift=.05), grade=dict(ev=.5, temp=.06, sat=.84, contrast=1.08), beamair=dict(dens=.02, turb=.4, tf=.2))
    camera((-1.2, 17, 1.9), (3.6, 60, 7.0), 27); q = random.Random(6)
    bed = Bed(seed=81, swell=.5, scale=.05, rough=.14, ripple=.006)
    def pit(x, y, h, a):
        w = 12 * noise(x * .014, y * .010, 3) + 4 * noise(x * .06, y * .05, 4); d = np.hypot((x - 4) / 1.35, (y - 62)) + w; t = np.clip((d - 64) / 4.2, 0, 7); s_ = terraces(t, 1.0, .9) * 3.4 * sst(40, 70, y); f = h - 1.6 * sst(6, 13, y + .12 * x + w * .1) ; return f + s_ + .25 * fbm(x * .22, y * .22, 4, .5, 8) * sst(8, 16, y)
    bed.add(pit); bed.tracks([(1.2, -1), (1.3, 5), (.2, 9), (-5, 16), (-11, 27), (-9, 44)], .62, .17, depth=.06).tracks([(1.9, -1), (2.0, 5), (.9, 9.6), (-4, 16.6), (-10, 27.6), (-8, 44)], .62, .17, depth=.05); bed.build(silt('iron', dry='#85503A', wet='#3A211A', salt='#A98A74'), far=1500)
    z = bed.z(8, 62); h = put('marrow', (9, 66, z - .6), 196, scale=3.3)
    for n, x, y, r in (('hauler', -9.6, 42, 112), ('tanker', -13.6, 49, 100), ('hauler', -12, 57, 80), ('bailiff', 8.6, 47, 160), ('usher', 19, 52, 200)): put(n, (x, y, 0), r, bed=bed)
    crowd([(-1.2, 43.2, 80, 'cap'), (-1.9, 43.6, 95, 'hood'), (-.1, 44.4, 70, 'walker'), (4.3, 47, 110, 'mechanic'), (5.0, 47.4, 80, 'cap')], bed=bed); many('auth_floodlight', [(-17, 36, bed.z(-17, 36), 130), (18.5, 38, bed.z(18.5, 38), 220)]); put('auth_pipe_h', (14, 31.5, bed.z(14, 31.5)), 20); put('auth_pipe_h', (25.5, 35.6, bed.z(25.5, 35.6)), 20)
    for i in range(9): mist((-14 + q.uniform(-7, 8), 60 + q.uniform(-6, 6), q.uniform(1, 10)), (q.uniform(4, 8), 4, q.uniform(3, 6)), q.uniform(.03, .075), (1.1, .72, .50), f=.16)
    stones(bed, 9000 * OPT['detail'], -13, 13, 18.5, 42, (.015, .18), seed=5, m=stone('istone', '#6A4232')); sunmap((2, 50, 8), 120)

@panel
def thermals():
    """A gyrocopter over a canyon full of pumps, gold evening, the Gates shut across the far end."""
    GROUND['dry'] = '#9A7B56'
    stage('thermals', dict(sun=(146, 8), haze=2.4, clouds=[dict(cover=.20, size=1.3, base=2.3, top=3.0, density=18, stretch=2.2, wind=80, seed=71)], cirrus=dict(cover=.4, wind=60)), air=dict(b0=.0062, H=9, b1=.0008, shafts=.8, lift=.04, tint=(1.14, .96, .76)), grade=dict(temp=.25, sat=.95, ev=.5, contrast=1.08))
    camera((0, 0, 14.6), (1.2, 30, 10.8), 32); q = random.Random(3); cx = lambda y: 9 * np.sin(y * .017 + .25) + 5 * np.sin(y * .041)
    def canyon(x, y, h, a):
        u = x - cx(y); w = 5.5 * noise(x * .035, y * .035, 3) + 2.4 * noise(x * .11, y * .11, 5) + 1.0 * noise(x * .33, y * .33, 7); d = np.abs(u) + w; r = np.abs(noise(x * .05 + 4, y * .07, 11)); d = d - 7 * (1 - sst(0, .22, r)); t = sst(13, 36, d) * 1.0; H_ = 17.5 + 4.5 * noise(x * .012, y * .012, 6); s_ = terraces(t * 6, 1.0, .95) / 6; a['dark'][:] = 0; return h + s_ * H_ + .9 * fbm(x * .15, y * .15, 4, .55, 9) * t - .55 * np.exp(-((u - 1.5 * np.sin(y * .09)) / 1.3) ** 2)
    bed = Bed(seed=91, swell=.4, scale=.05, rough=.12, ripple=0); bed.add(canyon); bed.build(rock_mat(), near=3, far=900, ny=3400, nx=1700, margin=1.25, crag=.6)
    for i in range(15):
        y = 17 + i * 9.5
        for s_ in (-1, 1): x = float(cx(y)) + s_ * (4.2 + q.uniform(-.6, .6)); put('auth_pump_mast', (x, y + s_ * 2, bed.z(x, y + s_ * 2)), 90 + q.uniform(-6, 6))
        if i < 9: x = float(cx(y + 4)); put('auth_pipe_h', (x - 1.4, y + 4, bed.z(x - 1.4, y + 4) + .1), 90 + float(np.degrees(np.arctan2(1, 0)) * 0) - math.degrees(math.atan(float(cx(y + 6) - cx(y + 2)) / 4)))
    for y, n in ((30, 'auth_tank'), (49, 'auth_office'), (70, 'auth_tank')): x = float(cx(y)) + 8.6; put(n, (x, y, bed.z(x, y)), 180)
    for y in (24, 41, 58, 82): x = float(cx(y)) + .4; put('hauler', (x, y, 0), 88, bed=bed)
    g = gates2(-16, 17, (float(cx(330)) - 6, 620, -6), -4)
    h = put('petrel', (2.6, 8.6, 12.95), 96, pitch=6, roll=-14); r = put('petrel_rotor', spot(h, (-.05, 0, 1.40)), 32, pitch=8, roll=-12); p2 = put('petrel', (-9, 46, 17.5), 70, roll=10, pitch=4); put('petrel_rotor', spot(p2, (-.05, 0, 1.40)), 70, roll=8)
    sunmap((6, 60, 8), 170)

@panel
def gates():
    """The wall at the edge of the world, split and weeping, with the sea on the other side."""
    GROUND['dry'] = '#8E8270'; LIT['k'] = 8
    stage('gates', dict(sun=(166, 19), haze=3.6, clouds=[dict(cover=.44, size=1.5, base=1.5, top=2.5, density=18, stretch=1.8, wind=150, seed=86)]), air=dict(b0=.0058, H=18, b1=.0005, shafts=.6), grade=dict(temp=-.16, sat=.72, ev=.1))
    camera((0, 0, 1.0), (-1.5, 60, 12.9), 23.5); q = random.Random(8)
    bed = Bed(seed=101, swell=.5, scale=.045, rough=.10, plates=.35, cell=1.1, salt=.2, pool=-.12); bed.add(lambda x, y, h, a: h - .35 * sst(20, 46, y + .6 * x)); bed.tracks([(1.8, 0), (1.6, 8), (.2, 18), (-3, 31), (-9, 44)], .55, .14); bed.build()
    W_ = gates2(-9, 4, (6, 74, -.6), -33, {-1: 'ajar'}); B_ = BAY
    out = crack(W_, (3.5, 15.8), (-8.5, 1.0), .26, 4, .20, 420, 12); crack(W_, (-12, 16.2), (-19, 6.5), .15, 9, .22, 240, 6); crack(W_, (12.5, 15.4), (6.5, 8.4), .14, 13, .22, 200, 5)
    L_ = crack_line((3.5, 15.8), (-8.5, 1.0), 4, .20, 420)
    for i in (70, 118, 150, 196, 236, 262, 305, 344, 380): weep_sheet(W_, L_[i][0], L_[i][1], q.uniform(.12, .40), seed=i, strength=q.uniform(.35, .6))
    for x, z, w in ((-14, 12.2, .25), (-16.5, 8.4, .4), (9.5, 10.5, .3), (-24, 8.2, .3), (-33, 12.4, .4), (14.5, 8.2, .5), (19, 12.5, .3)): weep_sheet(W_, x, z, w, seed=int(x * 3 + 400), strength=.55)
    for i, n_, v in ((196, 150000, 4.2), (262, 200000, 5.6), (344, 120000, 4.0)):
        if out[i]: p, nn = out[i]; V = np.array(nn) * v * 1.3 + np.array([0, 0, .8]); sd = np.cross(V, (0, 0, 1.0)); sd /= np.linalg.norm(sd); spout(p, sd * .10, (0, 0, .7), V, n_ * 14, T=3.6, spread=.14, turb=.45, clump=.8, floor=-.4, splash=.8, drift=.9, seed=i, age=1.0, mist=.8)
    J['spray'].update(sigma=1.0, size=.013, cell=.3, sub=3)
    h = put('kestrel', (-4.4, 36, 0), 108, 0, bed=bed); lamps(h, 1.0, watts=90, reach=24, outer=13); crowd([(-3.1, 34.8, 95, 'jory')], bed=bed)
    many('rock_a', [(13, 30, -.4, 40, 1.0), (19, 33, -.5, 150, 1.5), (-18, 48, -.7, 10, 1.5)]); many('rock_b', [(24, 40, -1.0, 60, 1.2)]); put('wreck_rowboat', (4.6, 11.5, 0), 200, bed=bed, sink=.05); put('driftwood', (-5.2, 9.0, 0), 20, bed=bed)
    stones(bed, 9000 * OPT['detail'], -12, 12, 2, 30, (.01, .12), seed=7); sunmap((0, 50, 15), 130)

@panel
def lyle_office():
    """The Comptroller at her desk. Behind the glass, higher than her head, the sea."""
    LIT['k'] = 1
    stage('lyle_office', dict(sun=(90, -20), haze=1), sun=0, skylight=0, noSky=True, bounces=8, air=dict(b0=.011, H=40, color=(.30, .42, .42), gz=0), grade=dict(exposure=1.0, temp=-.12, sat=.85, contrast=1.05))
    camera((-1.05, -3.75, .80), (.26, 4, 1.42), 29, fstop=2.0, focus=(-.28, 0, .5)); cm = gconc('office', target='#6E6D68', board=.14, stain=.5, rust=.12, mineral=.25, joints=(1.6, .9)); fl = A.conc('ofloor', target='#4A4946', board=0, stain=.4, rust=.1, mineral=.1, joints=(2.0, 2.0)) if False else simple('ofloor', '#2C2D2C', rough=.22, spec=.5)
    W2, HW, HH = 5.6, 2.05, 4.75; z0 = .16
    for x, w in ((-(HW + (W2 - HW) / 2), W2 - HW), (HW + (W2 - HW) / 2, W2 - HW)): slab(None, (w, 1.1, 10), (x, 4.55, 5), cm, cuts=20, amp=.01)
    slab(None, (2 * HW, 1.1, z0), (0, 4.55, z0 / 2), cm, cuts=10, amp=.008); slab(None, (2 * HW, 1.1, 2), (0, 4.55, HH + 1), cm, cuts=10, amp=.008)
    bk = [[], [], [], []]
    for s_ in (-1, 1):
        slab(None, (.5, 18, 10), (s_ * (W2 + .25), -4, 5), cm, cuts=20, amp=.01)
        for y in (-5.5, -1.8, 1.9): slab(None, (.8, .62, 10), (s_ * (W2 - .4), y, 5), cm, cuts=16, amp=.008)
        for y, n in ((-3.6, 9), (.1, 9)):                              # ledger shelves between the piers
            for j in range(9):
                box((.62, 2.9, .035), (s_ * (W2 - .32), y, .12 + j * .52), M.gunmetal, None, bevel=.003); t = y - 1.38
                while t < y + 1.36:
                    w = RNG.uniform(.045, .085); hh = RNG.uniform(.34, .44)
                    if RNG.random() < .94: bk[RNG.randrange(4)].append(((.30, w, hh), (s_ * (W2 - .30 + RNG.uniform(-.02, .02)), t + w / 2, .14 + j * .52 + hh / 2), (RNG.uniform(-3, 3), 0, 0)))
                    t += w + .004
    for i, it in enumerate(bk): gk.many(it, simple(f'led{i}', ('#3B2A1F', '#2C3A44', '#4A2A22', '#57513F')[i], rough=.8), None)
    box((14, 19, .1), (0, -4, -.05), fl, None, bevel=0); slab(None, (14, 19, .4), (0, -4, 10.1), cm, cuts=10, amp=.01)
    fm = grit.paint('wframe', '#3A3F42', fail=.2, rust=.5, soot=.6, salt=.2)
    for x in np.linspace(-HW, HW, 4): box((.11, .26, HH - z0), (x, 4.15, (z0 + HH) / 2), fm, None, bevel=.01)
    for z in np.linspace(z0, HH, 5): box((2 * HW, .22, .10), (0, 4.15, z), fm, None, bevel=.01)
    gk.many([((.035, .03, .035), (x + dx, 4.005, z), (0, 0, 0)) for x in np.linspace(-HW, HW, 4) for dx in (-.03, .03) for z in np.arange(z0 + .1, HH, .16)], M.gunmetal, None)
    card((0, 5.0, 2.36), (HW + .2, 0, 0), (0, 0, 2.60), image_mat('seaglass', texture('seaglass'), 2.2)); gl = simple('pane', '#0A1211', rough=.05, spec=.5); gl.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .10; mesh([(-HW, 4.12, z0), (HW, 4.12, z0), (HW, 4.12, HH), (-HW, 4.12, HH)], [(0, 1, 2, 3)], gl, smooth=False)
    light('AREA', (0, 3.95, 4.3), 260, (.80, .93, .98), look=(0, -5, 1.0), size=(3.9, .8)); light('AREA', (0, 3.95, 2.0), 130, (.42, .70, .62), look=(0, -6, .2), size=(3.9, 3.4))
    # the desk, its papers, its one lamp, and her
    wd = grit.paint('desk', '#3A2A20', fail=.1, rust=0, soot=.4, salt=0, rough=.45); box((1.62, .82, .045), (.68, .05, .34), wd, None, bevel=.008); box((1.50, .70, .05), (.68, .05, .295), wd, None, bevel=.006); box((.50, .70, .27), (1.18, .05, .135), wd, None, bevel=.008); [box((.06, .06, .29), (.02, .05 + b * .32, .145), wd, None, bevel=.006) for b in (-1, 1)]
    for i in range(6): box((.15, .21, .003 + .002 * i), (.16 + i * .135 + RNG.uniform(-.02, .02), .02 + RNG.uniform(-.1, .1), .362), simple('sheet', '#BDB6A2', rough=.9), None, rot=(0, 0, RNG.uniform(-12, 12)), bevel=0)
    for i in range(4): box((.30, .22, .05), (1.15, .18, .385 + i * .052), simple(f'led{i % 3 + 1}', '#4A2A22', rough=.8), None, rot=(0, 0, RNG.uniform(-9, 9)), bevel=.005)
    lp = (.36, .30); cyl(.055, .015, (*lp, .368), M.gunmetal, None, n=24); rod([(*lp, .37), (lp[0], lp[1], .60), (lp[0] - .10, lp[1] - .04, .64)], .007, M.gunmetal, None); cyl(.075, .04, (lp[0] - .12, lp[1] - .05, .63), simple('shade', '#233A30', rough=.35), None, n=28); light('SPOT', (lp[0] - .12, lp[1] - .05, .615), 5, (1, .70, .38), .03, look=(lp[0] - .22, lp[1] - .15, 0), angle=135, blend=.8); sphere((lp[0] - .12, lp[1] - .05, .608), .022, emitter((1, .72, .40), 60))
    h = put('p_lyle', (-.28, .04, -.175), 0); box((.26, .28, .03), (-.28, .04, .245), M.wood, None, bevel=.008); [rod([(-.405, .04 + b * .13, 0), (-.415, .04 + b * .13, .26), (-.455, .04 + b * .13, .64)], .011, M.wood, None) for b in (-1, 1)]; [box((.014, .26, .05), (-.43 - j * .009, .04, .40 + j * .085), M.wood, None, rot=(0, -6, 0), bevel=.005) for j in range(3)]; [rod([(-.28 + a * .11, .04 + b * .13, .24), (-.28 + a * .12, .04 + b * .14, 0)], .010, M.wood, None) for a in (1,) for b in (-1, 1)]
    beam((0, 4.3, 5.0), (0, -5, -1.2), (.72, .95, .92), 3.2, outer=34, inner=10, reach=22, g=.3, size=2.0)

@panel
def pylons():
    """The first machine switched off: arcs, sparks, and the lamps going out one after another."""
    LIT['k'] = 3
    stage('pylons', dict(sun=(128, -2.0), haze=3.0, clouds=[dict(cover=.52, size=2.4, base=1.7, top=2.9, density=18, stretch=2.0, wind=25, seed=95)]), air=dict(b0=.0085, H=4.5, b1=.0005), grade=dict(temp=-.22, sat=.7, ev=.1, halation=.35, glow=.22), beamair=dict(dens=.03, turb=.5, tf=.5))
    camera((0, 0, .85), (.8, 18, 3.15), 31); bed = Bed(seed=111, swell=.22, plates=.4, cell=.9, salt=.2, pool=-.095); bed.level(5.6, 15.5, 7, 5); bed.tracks([(-2.6, -1), (-2.2, 4), (-2.4, 8.5), (-5.2, 15), (-10, 26)], .55, .14); bed.build(); q = random.Random(5)
    put('auth_substation', (5.4, 16.0, 0), 200, scale=1.15); put('auth_substation__ruin', (12.8, 24, 0), 170, scale=1.1); put('auth_wall_h', (17, 18, 0), 100); put('auth_office', (17, 34, 0), 200)
    P = [(1.2, 24.5), (-3.4, 36), (-8.6, 50), (-14.6, 67), (-21.8, 88), (-30.4, 114), (-41, 146), (-54, 186), (-70, 236)]; prev = None
    for i, (x, y) in enumerate(P):
        put('auth_pylon', (x, y, 0), 22, scale=1.25); top = [(x + s_ * 1.9, y - .3 * s_, 7.6) for s_ in (-1, 1)]
        if i >= 4: glowdot((x, y - .2, 9.9), .10 + .012 * i, (1, .78, .50), 60); beam((x, y, 9.6), None, (1, .75, .45), 3, reach=12, size=.5)
        if i == 3: glowdot((x, y - .2, 9.9), .08, (1, .35, .12), 10)
        if prev: [wire(a, b, .05 * (y - P[i - 1][1]), .016) for a, b in zip(prev, top)]
        prev = top
    [wire((1.2 + s_ * 1.9, 24.2, 7.6), (5.2 + s_ * 1.2, 16.5, 4.2), .4, .016) for s_ in (-1, 1)]
    for a, b, s_, r_ in (((4.4, 14.4, 4.1), (6.3, 14.2, 3.4), 3, .020), ((6.3, 14.2, 3.4), (7.5, 14.5, 3.9), 5, .012), ((4.4, 14.4, 4.1), (3.1, 14.6, 3.1), 8, .010)): arc(a, b, s_, r_ * .7, k=260)
    light('POINT', (5.5, 13.9, 3.9), 480, (.62, .78, 1), .10); beam((5.5, 14, 3.8), None, (.62, .78, 1), 4, reach=12, size=.35); sparks((5.2, 14.2, 3.5), 680, 2.6, 4, k=24, r=.0016, c=(1, .58, .22)); sparks((3.2, 14.5, 3.0), 280, 1.7, 6, k=26, r=.0016, c=(1, .5, .18)); light('POINT', (4.8, 13.6, 2.2), 60, (1, .55, .22), .5)
    for i in range(7): mist((5.9 + i * .55 + q.uniform(-.4, .4), 16.5 + i * .5, 4.2 + i * 1.05), (.8 + i * .25, .9 + i * .2, .9 + i * .15), .75 - i * .05, (.28, .28, .30), (.016, .020, .028) if i < 2 else None, .8)
    h = put('kestrel', (-2.35, 8.0, 0), 62, 24, bed=bed, sink=.02); crowd([(-.95, 8.2, 60, 'jory'), (-3.9, 9.9, 60, 'cap'), (-4.3, 10.2, 50, 'hood')], bed=bed); put('auth_barrier', (1.4, 11.8, 0), 25, bed=bed); put('barrel', (2.8, 10.2, 0), 0, bed=bed, roll=82)
    for i in range(80): x, y = q.uniform(-60, -8), q.uniform(90, 170); glowdot((x, y, q.uniform(.4, 2)), q.uniform(.05, .09), (1, .66, .34), q.uniform(5, 20))
    stones(bed, 6000 * OPT['detail'], -6, 7, 1.5, 14, (.006, .06), seed=3); put('crates', (-5.6, 7.2, 0), 70, bed=bed)

def hand_at(tip, aim, curl, per, tone='#8A5E44', deep='#6A2E22', left=False, seed=1, cloth='#4A4034', roll=0.0, tipf='index', thumb=(30, 22, 26), grime=.7, length=.34):
    """A real hand whose named finger touches tip, coming along aim, in a worn sleeve that runs out of the picture. Metres in, half-scale out."""
    import portraits_cloth as C, portraits_mat as Q, portraits_face as Fc
    m = Q.skin(f'hand{seed}', tone=tone, deep=deep, rough=.5, pores=1.1, fine=.9, grime_amt=grime, grime='#120C08', red=.6, spec=.42); h = C.hand(f'h{seed}', m, curl=curl, thumb=thumb, left=left, per=per); n = len(h.data.vertices); v = np.empty(n * 3, np.float32); h.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
    for k_, x in (('red', np.clip(sst(-.05, -.18, v[:, 2]) * .7 + .25, 0, 1)), ('grime', np.clip(.25 + .6 * noise(v[:, 0] * 60, v[:, 2] * 60, seed), 0, .8)), ('crease', np.zeros(n))): a = h.data.attributes.get(k_) or h.data.attributes.new(k_, 'FLOAT', 'POINT'); a.data.foreach_set('value', x.astype(np.float32))
    a = h.data.attributes.get('base') or h.data.attributes.new('base', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', v.ravel())
    aim = Vector(aim).normalized(); Zl = -aim; Yl = Vector((0, 0, -1)); Yl = (Yl - Zl * Yl.dot(Zl)).normalized(); Yl = Matrix.Rotation(D2(roll), 3, Zl) @ Yl; Xl = Yl.cross(Zl).normalized(); R_ = Matrix((Xl, Yl, Zl)).transposed(); fx, fz = C.FINGERS[tipf][3]; sg = -1 if left else 1; near_ = v[(np.abs(v[:, 0] - sg * fx) < .03)]; lowest = near_[near_[:, 2].argmin()] if per else v[v[:, 2].argmin()]
    h.matrix_world = Matrix.Scale(.5, 4) @ Matrix.Translation(Vector(tip) - R_ @ Vector(lowest)) @ R_.to_4x4(); T = h.matrix_world.copy(); nz_, nu = 150, 120; t = np.linspace(0, 1, nz_)[:, None]; u = np.linspace(0, 2 * np.pi, nu, endpoint=False)[None]; z = .018 + length * t; r0 = .040 + .020 * t ** .8; w = noise(np.cos(u) * 1.4 + t * 9, np.sin(u) * 1.4 + t * 5, seed) * .0055 + .0045 * np.sin(t * 62 + 2.2 * np.cos(u + seed) + 3 * noise(np.cos(u) * 1.2 + seed, np.sin(u) * 1.2 + t * 3, 4)) * np.exp(-t * 2.2) + .0022 * noise(np.cos(u) * 5 + t * 30, np.sin(u) * 5, seed + 5); r_ = r0 + w; r_[:3] *= np.array([.90, .985, 1])[:, None]; P = np.stack([np.cos(u) * r_ * 1.02, np.sin(u) * r_ * .80 + .004, np.broadcast_to(z, r_.shape) + .006 * noise(np.cos(u) * 1.5, np.sin(u) * 1.5, seed) * (1 - t)], -1); s_ = mesh(P.reshape(-1, 3), gridfaces(nz_, nu, True), gk.fabric(f'slv{seed}', cloth, .5, .25), name='sleeve'); s_.matrix_world = T; a = s_.modifiers.new('t', 'SOLIDIFY'); a.thickness = .003; return h

@panel
def chart():
    """Lamplight, the old tide chart, everyone's hands on it."""
    LIT['k'] = 1
    stage('chart', dict(sun=(90, -9), haze=1.5), sun=0, skylight=.5, noSky=True, bounces=6, air=dict(b0=0, b1=0), grade=dict(exposure=1.25, temp=-.14, sat=.84, contrast=1.0, vignette=.4, glow=.15, halation=.4))
    camera((.03, -.545, .715), (.015, .030, .440), 41, fstop=2.2, focus=(.075, .012, .42), near=.02); z = .42
    wd = grit.paint('tabletop', '#4A3828', fail=.1, rust=0, soot=.5, salt=0, rough=.6); [box((.152, 1.3, .03), (x, 0, z - .016), wd, None, bevel=.003) for x in np.arange(-.62, .7, .155)]
    n = 220; U_, V_ = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n)); X, Y = U_ * .285, V_ * .196; Z = .0016 * fbm(X * 9, Y * 9, 4, .5, 3) + .0030 * np.exp(-np.abs(X + .1425) / .006) + .0030 * np.exp(-np.abs(X - .1425) / .006) - .002 * np.exp(-np.abs(X) / .006) + .0022 * np.exp(-np.abs(Y) / .006) + .030 * sst(.86, 1.0, U_) * sst(.3, 1, V_) + .022 * sst(.88, 1, -U_) * sst(.2, 1, -V_) + .0025; o = mesh(np.stack([X, Y, Z], -1).reshape(-1, 3), gridfaces(n, n), image_mat('chartpaper', texture('chart'), rough=.8), name='chart'); l = o.data.uv_layers.new(); w = np.stack([U_ * .5 + .5, V_ * .5 + .5], -1).reshape(-1, 2).astype(np.float32); i = np.empty(len(o.data.loops), np.int32); o.data.loops.foreach_get('vertex_index', i); l.data.foreach_set('uv', w[i].ravel()); o.location = (0, 0, z); o.rotation_euler = (0, 0, D2(-5)); o.modifiers.new('t', 'SOLIDIFY').thickness = .0006
    pt = lambda u, v, dz=.0: (lambda p: (2 * p.x, 2 * p.y, 2 * (z + .004 + dz)))(Matrix.Rotation(D2(-5), 3, 'Z') @ Vector(((u - .5) * .57, (.5 - v) * .392, 0)))
    hand_at(pt(.684, .255), (-.72, .50, -.40), (58, 74, 46), dict(index=(10, 12, 8)), '#7C523B', seed=1, cloth='#4B3A2C', roll=-12)
    hand_at(pt(.262, .46, .004), (.80, -.28, -.20), (14, 16, 12), dict(index=(12, 14, 10)), '#A77A5E', left=True, seed=2, cloth='#39434B', tipf='middle', roll=8)
    hand_at(pt(.86, .80, .004), (-.45, .80, -.22), (16, 20, 14), dict(index=(14, 18, 12)), '#6A4532', seed=3, cloth='#5A5546', tipf='middle', roll=10)
    lx, ly = -.135, .150; gk.lantern((lx, ly, z), None, r=.030) if False else None
    cyl(.034, .026, (lx, ly, z + .013), M.gunmetal, None, n=40); cyl(.026, .012, (lx, ly, z + .032), M.gunmetal, None, n=40); cyl(.012, .012, (lx, ly, z + .043), M.gunmetal, None, n=24); g = bpy.data.materials.new('chimney'); g.use_nodes = True; b = g.node_tree.nodes['Principled BSDF']; b.inputs['Transmission Weight'].default_value = 1; b.inputs['Roughness'].default_value = .04; b.inputs['IOR'].default_value = 1.12; g['mine'] = 1
    p_ = np.array([(.0155, .048), (.021, .058), (.0235, .070), (.020, .088), (.0145, .105), (.0125, .130), (.0135, .138)]); a_ = np.linspace(0, 6.2832, 49)[:-1]; gl = mesh(np.concatenate([np.stack([lx + r * np.cos(a_), ly + r * np.sin(a_), np.full(48, z + h)], 1) for r, h in p_]), gridfaces(len(p_), 48, True), g, name='glass'); gl.visible_shadow = False; gl.modifiers.new('s', 'SUBSURF').render_levels = 2
    fl = sphere((lx, ly, z + .066), .0058, emitter((1, .40, .09), 2.4), 3, (.62, .5, 2.5)); fl.visible_shadow = False; light('POINT', (lx, ly, z + .075), 2.2, (1, .62, .28), .010); light('AREA', (.7, .9, .95), 7, (.62, .78, 1), look=(0, .1, .42), size=(.5, .5))
    brass = simple('brass', '#8A6A34', rough=.35); brass.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = .9; hub = Vector((.052, -.072, z + .040)); [rod([tuple(hub), tuple(hub.lerp(Vector(q_), .5) + Vector((0, 0, .002))), q_], .0019, brass, None) for q_ in ((.012, -.030, z + .005), (.010, -.088, z + .005))]; sphere(tuple(hub), .0048, brass)
    rod([(-.060, -.092, z + .0066), (.006, -.128, z + .0066)], .0021, simple('pencil', '#6A241C', rough=.5), None); cyl(.024, .050, (.205, .135, z + .028), simple('enamelmug', '#B8B4A6', rough=.3), None, n=40); cyl(.0215, .002, (.205, .135, z + .050), simple('tea', '#20120A', rough=.05), None, n=40); tube([(.205 + .024, .135, z + .044), (.205 + .040, .128, z + .040), (.205 + .040, .128, z + .020), (.205 + .024, .135, z + .012)], .0030, simple('enamelmug', '#B8B4A6', rough=.3), None)
    for i in range(3): box((.11, .16, .016), (-.262, -.03 + .01 * i, z + .010 + .017 * i), simple(f'bk{i}', ('#2A3A40', '#4A2620', '#4F4834')[i], rough=.8), None, rot=(0, 0, 8 - 9 * i), bevel=.002); box((.106, .156, .012), (-.261, -.03 + .01 * i, z + .010 + .017 * i), simple('pages', '#B4A888', rough=.95), None, rot=(0, 0, 8 - 9 * i), bevel=0)
    for x, y, s_ in ((-.02, .176, .012), (.245, -.125, .014), (-.245, -.165, .013)): stone_ = sphere((x, y, z + .008), s_, stone('pebble', '#5A564E'), 4, (1.2, .9, .6)); dent(stone_, .004, 60, 0, 3)
    put('p_shawl', (-.11, .50, 0), 270); put('p_cap', (.20, .56, 0), 255); put('p_mechanic', (-.50, .36, 0), 320)
