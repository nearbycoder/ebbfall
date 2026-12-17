"""Stills for the opening and the first act."""
from story_sets import *
import story_kit as S

@panel
def ebb_a():
    """The day the sea left: a harbour with nothing in it, boats where the water put them down, the town standing on the quay to look."""
    LIT['k'] = 0; GROUND['dry'] = '#6E6250'
    stage('ebb_a', dict(sun=(46, 11), haze=2.0, clouds=[dict(cover=.34, size=1.5, base=1.8, top=2.6, density=18, stretch=2.0, wind=20, seed=8)], cirrus=dict(cover=.30, wind=40)), skylight=1.5, air=dict(b0=.0045, H=5, b1=.0005, shafts=.5), grade=dict(ev=.55, temp=-.25, sat=.78))
    cam = camera((1.0, 0, 1.15), (-1.6, 24, 2.6), 27); qx = -8.6; q = random.Random(4)
    # basin: mud sloping off toward the mouth, a drained channel, pools that hold the sky
    bed = Bed(seed=8, swell=.55, scale=.085, rough=.10, ripple=.012, wave=.10, wind=70, pool=-.20, wet=.82)
    def basin(x, y, h, a):
        ch = 3.2 + 3.2 * np.sin(y * .075 + .4) + 1.2 * noise(y * .12, y * 0 + 3, 5); g = np.exp(-((x - ch) / (1.6 + y * .03)) ** 2); h = h - .75 * g - .004 * np.clip(y - 20, 0, 400) + .55 * np.exp(-np.clip(x - qx, 0, 99) / 1.8); rill = np.abs(noise(x * .55 + .6 * noise(y * .5, x * .5, 4), y * .30, 9)); h = h - .10 * (1 - sst(0, .10, rill)) * (1 - g); return np.where(x < qx - .1, -2.0, h)
    bed.add(basin); sc = [(-4.6, 11.5, 2.4), (5.6, 15.5, 3.4), (-1.2, 6.8, 1.2), (3.4, 6.2, 1.1), (-5.2, 25, 2.5)]
    for x, y, r in sc: bed.mound(x, y, r * .8, -.16, sx=1.6, rot=20)
    bed.build(silt('mud', dry='#7A6C56', wet='#39332A', rough=.9), ny=2200, nx=1100)
    # quay: a long stone face, coping, the town on top
    qm = quay_mat(); H = 3.1; ny, nz = 500, 40; Y, Z = np.meshgrid(np.linspace(1, 92, ny), np.linspace(-1.2, H, nz)); X = qx - .10 * (Z / H) + .035 * fbm(Y * .7, Z * 1.5, 5, .55, 3)
    face = mesh(np.stack([Y, X * 0, Z], -1).reshape(-1, 3), gridfaces(nz, ny), qm, name='quay'); 
    v = np.stack([Y - 1, -(X - qx), Z], -1).reshape(-1, 3); face.data.vertices.foreach_set('co', v.astype(np.float32).ravel()); face.location = (qx, 1, 0); face.rotation_euler = (0, 0, D2(90)); face.data.flip_normals()
    cm = gconc('cope', target='#8B8474', crack=.4, rust=.1)
    for i in range(62): y = 1 + i * 1.5; slab(None, (.72, 1.47, .26), (qx - .20 + q.uniform(-.015, .015), y + .75, H + .06 + q.uniform(-.01, .01)), cm, cuts=4, amp=.012)
    mesh([(qx - .5, 0, H + .02), (qx - .5, 92, H + .02), (-60, 92, H + .02), (-60, 0, H + .02)], [(0, 1, 2, 3)], cm, smooth=False)
    y = 7.5; i = 0
    while y < 84: k_ = (i * 5 + 2) % 6; w = TH[k_][3]; put(f'th{k_}', (qx - 5.2 + q.uniform(-.15, .15), y + w / 2, H + .02), 90); y += w + (.02 if q.random() < .75 else 1.1); i += 1
    for i in range(10): yy = 10 + i * 7.5; rr = [(qx + .08, yy, z) for z in (H - .1, -.4)]; [rod([(p[0], p[1] + s_, p[2]) for p in rr], .02, M.rust2, None) for s_ in (-.15, .15)]; gk.many([((.02, .30, .02), (qx + .08, yy, z), (0, 0, 0)) for z in np.arange(-.2, H, .17)], M.rust2, None)
    for i in range(26): cyl(.11, .34, (qx - .35, 5 + i * 3.1, H + .34), M.gunmetal, None, n=14)
    many('lamp_post', [(qx - 1.6, yy, H, 0) for yy in (13, 25, 37, 50, 64)])
    mole = [put('pier_piling', (x, yy, -.1), a) for x, yy, a in ((qx + 4, 46, 0), (qx + 6.3, 46.4, 90), (12, 40, 20), (14.5, 41, 70))]
    put('light_tower', (8, 98, 2.2), 0); mesh([(qx, 92, H - .4), (26, 99, H - 1.2), (26, 108, H - 1.2), (qx, 108, H - .4), (qx, 90.5, -3), (26, 97.5, -3)], [(0, 1, 2, 3), (4, 5, 1, 0)], qm, smooth=False)
    # the fleet, put down where it floated
    put('wreck_trawler', (5.6, 15.5, .25), 226, roll=-17, pitch=3, bed=bed, sink=.1); put('boat_small', (-2.5, 8.0, .02), 148, roll=-20, bed=bed, sink=.03); put('boat_small__2', (-4.9, 12.2, .05), 118, roll=-19, bed=bed, sink=.05, scale=1.25); put('wreck_tug', (-4.2, 27, .3), 250, roll=13, bed=bed, sink=.1)
    for x, y, r, a, f, s_ in ((2.3, 33, 150, 18, 'boat_small__2', 1.5), (11.5, 30, 60, -20, 'boat_small__2', 1.7), (-5.6, 41, 80, 15, 'boat_small', 1.5), (8, 47, 200, -16, 'wreck_trawler', .9), (-3, 58, 110, 14, 'wreck_tug', 1), (4.4, 10.2, 320, -24, 'boat_small', .9), (14, 64, 30, 12, 'wreck_trawler', 1)): put(f, (x, y, .05), r, roll=a, bed=bed, sink=.05, scale=s_)
    for a, b in (((qx + .1, 10.5, H + .2), (-5.9, 13, .9)), ((qx + .1, 15, H + .2), (-5.6, 12.9, .9)), ((qx + .1, 21, H + .2), (-5.5, 24, 2.2)), ((qx + .1, 31, H + .2), (-4.6, 30, 2.2))): wire(a, b, .35, .014)
    wire((-1.2, 7.4, .35), (1.4, 5.0, -.05), .02, .012)
    crowd([(qx - .28 - abs(q.gauss(0, .5)), 9 + i * 1.45 + q.uniform(-.6, .6), q.uniform(-35, 35)) for i in range(34) if q.random() < .8], seed=2, z=H + .19)
    crowd([(1.15, 11.6, 100, 'child'), (.75, 11.75, 80, 'shawl'), (-2.2, 19, 60, 'cap')], bed=bed)
    stones(bed, 5000 * OPT['detail'], -8, 8, 1.5, 14, (.006, .035), seed=3); sunmap((0, 30, 2), 90)

@panel
def ebb_b():
    """Decades on: the ferry where it settled, a town hung off it, lamps in the windows."""
    LIT['k'] = 14
    stage('ebb_b', dict(sun=(150, -4.3), haze=2.2, clouds=[dict(cover=.30, size=1.8, base=2.4, top=3.1, density=16, stretch=2.4, wind=5, seed=12)], cirrus=dict(cover=.35, wind=10), stars=.08), air=dict(b0=.006, H=3.5, b1=.0004), grade=dict(temp=-.34, tint=-1.2, sat=.46, ev=-.02, amber=1.0))
    camera((0, 0, .95), (1.3, 20, 2.9), 29)
    bed = Bed(seed=5, swell=.30, plates=.5, cell=.7, salt=.2, pool=-.10); bed.level(5, 30, 18, 9).level(-9, 13, 4, 3).level(-3.6, 12.2, 5.2, 2.5, .02).level(9, 13, 4, 3).mound(1.4, 5.2, 1.7, -.22, sx=1.7, rot=15); bed.tracks([(-2.2, 0), (-1.4, 6), (-2.6, 14), (-6, 22)], .55, .13); bed.build()
    f = put('ferry_constancy', (5.5, 30, 0), 197, roll=6); portholes(f, np.arange(-13, 12, 1.35), 4.05, 1, .62, seed=3, r=.095, k=6); portholes(f, np.arange(-12, 10.5, 1.35), 2.75, 1, .4, seed=5, r=.095, k=6); put('shack_b__2', (-.2, 21.2, 0), 200); put('shack_c', (6.4, 20.8, 0), 170); put('shack_a__3', (2.9, 22.0, 0), 185, scale=.95)
    many('shack_a', [(-10.2, 14.5, 0, 35)]); put('shack_b', (-13.5, 22, 0), 20); put('shack_c__2', (10.6, 13.2, 0), 205); put('shack_a', (14.5, 18.5, 0), 190); put('shack_a__2', (-5.8, 24, 0), 10); put('water_tower', (-16.5, 30, 0), 0); put('windmill', (19, 27, 0), 40); put('market_awning', (-7.0, 10.2, 0), 60); put('net_rack', (6.4, 9.4, 0), 25, bed=bed); put('barrel', (-4.9, 8.2, 0), 0, bed=bed); put('crates', (7.7, 7.4, 0), 40, bed=bed); put('flag_halyard', (-2.4, 19, 0), 0)
    lit_string((-9.0, 12.6, 2.5), (-3.2, 22.4, 4.3), 11, .7); lit_string((9.2, 11.6, 2.9), (2.6, 23.5, 4.8), 12, .8); lit_string((-5.4, 23.5, 2.7), (-2.0, 24.6, 3.4), 5, .2)
    for p, w in (((-9.3, 12.9, 1.5), 22), ((9.4, 11.9, 1.6), 22), ((-6.6, 9.9, 1.2), 14), ((1.5, 21.6, 1.7), 9), ((7.5, 22.0, 1.4), 9), ((12.8, 17, 1.5), 18), ((-4.6, 22.8, 1.5), 18)): lantern(p, 1, watts=w, reach=7)
    fire = (-1.9, 10.6); cyl(.17, .42, (fire[0], fire[1], .21), M.rust2, None, n=20); [setattr(glowdot((fire[0] + .12 * math.cos(i * 2.4) * (i % 3) / 2, fire[1] + .10 * math.sin(i * 2.4), .45 + .02 * (i % 4)), .040 - .0022 * i, (1, .36, .07), 4.5 - .3 * i), 'scale', (.75, .75, 2.1 + .5 * (i * 7 % 5) / 4)) for i in range(9)]; light('POINT', (fire[0], fire[1], .75), 11, (1, .46, .15), .12); beam((fire[0], fire[1], .6), None, (1, .5, .18), 1.0, reach=5); mist((fire[0] + .35, fire[1] + .5, 2.3), (.45, .45, 1.6), .5, (.5, .5, .5), (.05, .025, .01), 1.6)
    crowd([(-2.55, 10.35, 20, 'cap'), (-2.1, 11.3, -70, 'shawl'), (-1.15, 10.95, 200, 'hood'), (-1.45, 10.0, 125, 'child'), (3.0, 14.6, 200, 'walker'), (-3.9, 16.5, 100, 'shawl'), (-4.2, 16.9, 110, 'child'), (5.2, 19, 240, 'lantern'), (8.6, 12.0, 170, 'mechanic')], bed=bed); p = flame(COLSLAST('p_lantern')); lantern(p, 1, watts=5)
    stones(bed, 5000 * OPT['detail'], -5, 6, 1.5, 12, (.006, .05), seed=3)

@panel
def halyard():
    """Dawn: the rigs lined up beside the ferry, engines warming."""
    LIT['k'] = 9
    stage('halyard', dict(sun=(340, 6.0), haze=2.6, clouds=[dict(cover=.24, size=1.4, base=2.0, top=2.7, density=18, stretch=2.6, wind=0, seed=21)], cirrus=dict(cover=.4, wind=170)), air=dict(b0=.011, H=1.6, b1=.0005, shafts=.8), grade=dict(temp=-.22, sat=.78, ev=.2))
    camera((0, 0, .62), (1.5, 12, 1.30), 37)
    bed = Bed(seed=14, swell=.16, plates=.35, cell=.7, salt=.25, pool=-.075); P = [('kestrel', 3.3, 6.6), ('bulwark', 2.4, 10.4), ('sandpiper', 1.2, 14.4), ('anvil', -.1, 18.6), ('lamprey', -1.6, 23.2), ('hauler', -3.1, 28), ('petrel', -4.9, 33.5), ('tanker', -6.6, 39)]; [bed.level(x, y, 2.4, 2.0) for _, x, y in P]
    for i, (n, x, y) in enumerate(P): bed.tracks([(x - 7 - i * .3, y - 3.5), (x - 3, y - 1.5), (x + .3, y)], .55, .14, worn=.8)
    bed.tracks([(-2.4, .4), (-3.2, 5), (-4.8, 12), (-8, 24), (-12, 40)], .6, .14); bed.build()
    put('ferry_constancy', (17, 41, 0), 192, roll=5); put('flag_halyard', (6.2, 19.5, 0), 180); put('shack_a__2', (12, 28, 0), 200); put('water_tower', (9.5, 36, 0), 0); put('shack_c', (8.6, 22.5, 0), 190)
    for i, (n, x, y) in enumerate(P):
        h = put(n, (x, y, 0), 207 - i * .8, (8, -10, 0, 5, 0, 0, 0, 0)[i], bed=bed, sink=.02); (lamps(h, .5, watts=34, reach=16, outer=24) if i in (1, 2, 3, 5, 7) else None)
        if n == 'petrel': put('petrel_rotor', (x, y, 1.42), 20)
    crowd([(1.35, 8.1, 20, 'mechanic'), (4.9, 11.9, 200, 'cap'), (-.9, 12.4, 10, 'walker'), (-2.4, 17.2, 15, 'hood'), (-2.1, 17.7, 190, 'shawl'), (-4.3, 24.4, 30, 'cap'), (3.2, 18.4, 180, 'guard' if False else 'hood')], bed=bed)
    put('barrel', (5.4, 8.8, 0), 0, bed=bed); put('tyre_stack', (6.0, 13.0, 0), 30, bed=bed); put('crates__2', (5.1, 15.6, 0), 70, bed=bed)
    for n, x, y in P[:6]: mist((x + 1.5, y + .9, 1.3), (.5, .5, .8), .32, (.75, .75, .78), f=1.8)
    stones(bed, 6000 * OPT['detail'], -5, 5, .8, 10, (.005, .035), seed=5); sunmap((0, 24, 2), 70)

@panel
def toll():
    """The queue at the checkpoint: it says double this morning."""
    LIT['k'] = 1.5
    stage('toll', dict(sun=(24, 7.5), haze=3.2, clouds=[dict(cover=.22, size=1.1, base=2.2, top=2.9, density=18, stretch=3, wind=30, seed=31)], cirrus=dict(cover=.5, wind=100)), air=dict(b0=.011, H=2.4, b1=.0006, shafts=.7), grade=dict(ev=.75, temp=-.06, sat=.76, contrast=1.08))
    camera((-1.2, 0, 3.5), (.4, 20, 1.45), 34)
    bed = Bed(seed=41, swell=.14, plates=.5, cell=.8, salt=.35); R_ = [(1.6, -1), (1.3, 6), (.7, 14), (.3, 24), (.1, 40), (0, 90)]; [bed.tracks([(x + o, y) for x, y in R_], .55, .15, worn=w) for o, w in ((0, 1.2), (.35, .9), (-.5, .7))]; bed.build()
    gy = 23.5; put('auth_toll_booth', (3.9, gy, 0), 180); [put('auth_wall_h', (x, gy + .6, 0), 0) for x in (13.6, 26.4, 39, -9.4, -22, -35, -48)]; [put('auth_wall_post', (x, gy + .6, 0), 0) for x in (7.3, 20, 32.6, -3.1, -15.8, -28.6)]; put('auth_barrier', (-1.6, gy - 1.2, 0), 0); put('auth_floodlight', (-4.2, gy - .9, 0), 180); put('auth_floodlight', (8.6, gy - .9, 0), 180); put('tollgun', (-5.6, gy + 2.8, 1.6), 270, 5); put('auth_bunker', (-7.6, gy + 5.5, 0), 180); put('auth_office', (12.5, gy + 7, 0), 180); put('auth_pylon', (21, 48, 0), 0); put('auth_pylon', (21, 78, 0), 0); put('auth_pylon', (21, 112, 0), 0); put('radio_mast', (15, gy + 14, 0), 0)
    h = put('bailiff', (6.1, gy - 4.4, 0), 205, -25, bed=bed); put('bailiff', (-6.0, gy - 5.2, 0), 320, 20, bed=bed)
    for n, x, y, r in (('tanker', .5, 18.4, 92), ('hauler', .75, 13.6, 95), ('sandpiper', 1.15, 9.5, 94), ('hauler', 1.55, 5.2, 96)): put(n, (x, y, 0), r, bed=bed, sink=.02)
    board('WATER TOLL|DOUBLE', 2.1, 1.05, (-3.0, gy - 4.2, 1.55), 0, '#14181C', '#D8D4C4', .29)
    crowd([(1.75, 20.3, 90, 'clerk'), (2.6, 21.2, 240, 'guard'), (-1.1, 21.4, 265, 'guard'), (.3, 20.9, 270, 'clerk'), (-.55, 18.9, 88, 'walker'), (-.95, 17.4, 80, 'shawl'), (-1.3, 17.15, 85, 'child'), (-.75, 15.9, 95, 'cap'), (-.4, 14.5, 100, 'hood'), (-1.05, 13.2, 92, 'walker'), (-.7, 11.8, 85, 'shawl'), (-.35, 11.0, 80, 'mechanic'), (-.9, 9.4, 95, 'cap'), (-1.3, 8.9, 70, 'child'), (-.55, 7.7, 92, 'hood'), (2.6, 12.2, 120, 'cap'), (2.45, 7.2, 130, 'walker')], bed=bed)
    put('crates', (-3.6, 14.8, 0), 20, bed=bed); put('barrel', (3.6, 16.2, 0), 0, bed=bed); put('sandbags', (-3.0, gy - 2.6, 0), 0, bed=bed); put('sandbags', (6.3, gy - 2.1, 0), 5, bed=bed); stones(bed, 8000 * OPT['detail'], -9, 9, 2, 20, (.008, .06), seed=5); sunmap((0, 18, 2), 60)

@panel
def storm():
    """Four tankers, sixty kilometres, and weather."""
    LIT['k'] = 5; GROUND['dry'] = '#8A6F50'
    stage('storm', dict(sun=(75, 24), haze=5, clouds=[dict(cover=.75, size=2.2, base=1.2, top=2.6, density=20, seed=3)]), sun=.3, skylight=.7, air=dict(b0=.040, H=7, b1=.004, turb=.95, tf=.085, tint=(1.0, .74, .48), gain=.8, lift=.18, seed=12, steps=70), grade=dict(ev=.15, temp=.0, sat=.82, contrast=1.1), beamair=dict(dens=.055, turb=.75, tf=.55, steps=32), streaks=[dict(n=2600, len=46, ang=-9, w=.7, k=.42, spread=7, seed=3), dict(n=170, len=150, ang=-8, w=2.6, blur=3, k=.35, spread=5, seed=8)])
    camera((-1.0, 0, .72), (.9, 12, 1.22), 33, fstop=2.0, focus=(1.2, 8.4, 1))
    bed = Bed(seed=51, swell=.22, ripple=.016, wind=15); R_ = [(1.9, 1), (2.0, 6), (1.2, 12), (-.6, 20), (-3.8, 31)]; bed.tracks(R_, .55, .14, worn=1.2); bed.build(silt('dust', dry='#8A6F50'))
    for i, (n, x, y, r) in enumerate((('kestrel', 2.05, 7.4, 262), ('tanker', 1.0, 13.0, 282), ('tanker', -.8, 19.2, 290), ('tanker', -3.4, 26, 296), ('tanker', -6.8, 33.4, 300))): h = put(n, (x, y, 0), r, bed=bed, roll=(0, 3, -2, 1, 0)[i]); lamps(h, 1.2, watts=260, reach=30, outer=13, drop=.12, air=9)
    crowd([(-1.75, 5.2, 55, 'lantern')], bed=bed); lantern(flame(COLSLAST('p_lantern')), 2.2, watts=9, reach=7)
    for i in range(12): x, y = U(-12, 12), U(9, 40); mist((x, y, U(.3, 1.4)), (U(2.5, 5), U(1.5, 3), U(.6, 1.6)), U(.10, .26), (.95, .66, .40), f=.5)
    for i in range(16): a = i / 15; mist((-70 + 140 * a + U(-6, 6), U(62, 95), U(6, 20)), (U(14, 22), 12, U(10, 17)), U(.035, .07), (1.15, .80, .52) if i % 3 else (.45, .32, .22), f=.07)
    put('driftwood', (-5.6, 15.5, 0), 60, bed=bed); put('barrel', (5.6, 12.4, 0), 0, bed=bed, roll=70)

@panel
def pilings():
    """The stilt town at dusk, over the only water it has left."""
    LIT['k'] = 18; GROUND['dry'] = '#5E5240'
    stage('pilings', dict(sun=(96, -2.4), haze=2.4, clouds=[dict(cover=.30, size=1.3, base=2.4, top=3.1, density=16, stretch=2.6, wind=0, seed=45)], cirrus=dict(cover=.55, wind=20), stars=.12), air=dict(b0=.0075, H=3.5, b1=.0004), skyk=.48, grade=dict(temp=-.20, tint=-.5, sat=.56, ev=.0, amber=1.0))
    camera((-.6, 0, 1.0), (.5, 18, 2.35), 30); q = random.Random(9)
    bed = Bed(seed=61, swell=.25, pool=-.06, ripple=.008); bed.add(lambda x, y, h, a: h - .34 * np.exp(-((x - .8 * np.sin(y * .12)) / (5.5 + .22 * y)) ** 4) + .10 * fbm(x * .35, y * .35, 4, .5, 2)); bed.build(silt('tidal', dry='#5E5240', wet='#26221C', chop=.0018))
    H = [('a', -6.2, 10.5, 25), ('c', 6.0, 9.6, 150), ('b', -5.4, 17.5, 10), ('a', 6.9, 16.6, 175), ('b', 2.6, 24, 200), ('c', -9.5, 24, 0), ('b', 10.5, 24.5, 160), ('a', -3.6, 28.5, 20), ('c', 5.6, 33, 190), ('b', -9, 36, 10), ('a', 12, 36, 200), ('c', .2, 41, 0), ('b', 7, 46, 170), ('a', -6, 48, 10), ('c', -14, 46, 0), ('b', 17, 50, 180), ('a', 1.5, 58, 0), ('b', -10, 62, 0), ('c', 11, 63, 0)]
    for n, x, y, r in H: put('stilt_house_' + n, (x, y, -.1), r); put('pier_piling' + ('' if q.random() < .5 else '__2'), (x + q.uniform(-3.6, 3.6), y - q.uniform(2.4, 3.6), -.3), q.uniform(0, 360)); lantern((x + q.uniform(-1.5, 1.5), y - 2.3, 1.75), 1, watts=9 if y < 30 else 16, reach=5, shadow=y < 30)
    for x, y, v in ((-3.2, 13.6, 0), (-3.2, 21.6, 0), (3.6, 20.4, 0)): put('walkway_h', (x, y, 1.05), 8 * q.uniform(-1, 1))
    for x, y in ((-1.2, 27.5), (3.2, 14.5), (-7.6, 14)): put('walkway_v', (x, y, 1.02), q.uniform(-8, 8))
    for i, (n, x, y, r) in enumerate(H[:15]):
        n2, x2, y2, _ = H[(i + 2) % 15]
        if abs(x - x2) + abs(y - y2) < 24: lit_string((x, y - 1.5, 3.1), (x2, y2 - 1.5, 3.1), 12, .6, watts=.9)
    for i in range(260): x, y = q.uniform(-42, 42), q.uniform(52, 130); glowdot((x, y, q.uniform(.7, 3.2)), q.uniform(.02, .05), (1, q.uniform(.5, .7), .28), q.uniform(14, 45))
    put('boat_small', (-1.9, 6.0, -.05), 70, roll=2); put('boat_small__2', (2.9, 11.4, -.05), 130, scale=1.1); put('boat_small', (4.0, 17.8, -.05), 20); put('water_tower', (-15, 33, 0), 0); put('radio_mast', (15.5, 40, 0), 0); put('tide_gauge', (-11.5, 27, -.6), 20, scale=.8)
    crowd([(-4.4, 13.6, 10, 'shawl'), (-2.9, 13.7, 185, 'cap'), (-.5, 13.5, 0, 'walker'), (4.2, 20.5, 200, 'hood'), (3.1, 12.2, 260, 'lantern'), (-1.2, 25, 270, 'mechanic'), (-4.0, 21.7, 0, 'child')], z=1.30); lantern(flame(COLSLAST('p_lantern')), 1, watts=6)

@panel
def night_station():
    """Station Nine: searchlights over a drowned survey station, no moon."""
    LIT['k'] = 7; GROUND['dry'] = '#4E4A42'
    stage('night_station', dict(sun=(70, -8.5), haze=1.6, clouds=[dict(cover=.22, size=2.2, base=2.6, top=3.4, density=14, stretch=2.5, wind=0, seed=51)], stars=1.0), skylight=1.0, air=dict(b0=.010, H=2.6, b1=.0006, tint=(.7, .85, 1.1)), grade=dict(exposure=16.64, ev=-1.2, temp=-.1, sat=.8), beamair=dict(dens=.05, turb=.5, tf=.3))
    camera((0, 0, .72), (1.0, 22, 2.7), 32); q = random.Random(2)
    bed = Bed(seed=71, swell=.3, pool=-.06, ripple=.008); bed.add(lambda x, y, h, a: h * (1 - .7 * sst(4, 9, y)) - .30 * sst(3.2, 8, y + 1.4 * noise(x * .3, y * .3, 4)) + .55 * sst(46, 70, y) + .22 * np.exp(-((x + 4.2) ** 2 + (y - 5) ** 2) / 3)); bed.build(silt('lake', dry='#35322B', wet='#171511', chop=.0022))
    put('survey_dome', (2.2, 27, -.15), 200, scale=1.5); put('survey_station', (-5.2, 30, -.1), 200, scale=1.25); put('radio_mast', (9.2, 31, -.3), 0, scale=1.25); put('auth_dish', (-11.5, 29, -.2), 210); put('tide_gauge', (-3.6, 19.5, -.6), 16, scale=.8); put('walkway_h', (6.6, 20.6, .05), 100); put('pier_piling', (9.5, 17, -.3), 0); put('auth_tank', (13.5, 33, -.2), 0); put('lamp_post', (-2.4, 24.4, 0), 0)
    light('POINT', (2.2, 27, 2.0), 60, (.75, .92, 1), .9); light('AREA', (2.2, 25.4, 3.6), 24, (.75, .92, 1), look=(2.2, 18, 0), size=(3, 2)); beam((2.2, 26, 2.6), None, (.7, .9, 1), 6, reach=22, size=1.2)
    for x, y, L in ((-15.5, 24, (3.0, 15, 0)), (14.2, 25, (-3.5, 13.5, 0)), (24, 46, (-30, 60, 26)), (-22, 48, (60, 75, 34))): h = put('ledger', (x, y, -.1), 0, 0, scale=1.25); p = (x, y - .3, 4.9); floodlamp(p, L, 420, 40 if y < 30 else 60, reach=80, outer=3.2, spread=10, dot=7500)
    k_ = put('sandpiper', (-3.1, 8.4, -.02), 62, 20, scale=1.0); put('kestrel', (-5.9, 6.4, .05), 55, 10, bed=bed)
    reeds(bed, 2600, [(-6.2, 5.6, 2.6, 1.5), (5.2, 4.6, 1.8, 1.2), (-2.2, 10.8, 1.0, .6), (7.5, 9, 2, 1)], seed=3)
    crowd([(-1.75, 7.3, 80, 'hood')], bed=bed)
