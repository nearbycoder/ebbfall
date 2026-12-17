"""Stills for the third act, and the key art."""
from story_sets import *
import story_kit as S

def front(cx, cy, r0, w, seed=3):
    """Broken water spreading from a breach: height and foam for sea(extra=...)."""
    def f(x, y): d = np.hypot(x - cx, y - cy) + 2.2 * noise(x * .22, y * .22, seed) + 1.0 * noise(x * .6, y * .6, seed + 1); k = np.exp(-np.maximum(d - r0, 0) / w); t = fbm(x * .45, y * .45, 6, .62, seed + 4); u = fbm(x * .16, y * .16, 5, .6, seed + 8); return k * (.55 * t + .5 * np.maximum(u, 0)), np.clip(k * (.55 + .8 * t) + .55 * k ** 2, 0, 1.1)
    return f

@panel
def flood():
    """Four in the morning: the first gate goes."""
    LIT['k'] = 34; GROUND['dry'] = '#7C6E5A'
    stage('flood', dict(sun=(75, -3.4), haze=2.4, clouds=[dict(cover=.42, size=2.2, base=1.8, top=2.8, density=18, stretch=2.0, wind=10, seed=103)]), air=dict(b0=.0055, H=12, b1=.0004), grade=dict(temp=-.1, tint=-1, sat=.62, ev=.25), beamair=dict(dens=.016, turb=.4, tf=.15))
    camera((-9, -15, 3.2), (3.0, 46, 10.6), 26.5); q = random.Random(5); D_ = OPT['detail']
    W_ = gates2(-7, 4, (6, 58, -1), -22, {0: 'torn', -2: 'ajar', 2: 'ajar'}); o = W_(0, -1, 3.2); n_ = (W_(0, -2, 3.2) - o).normalized(); sd = (W_(1, 0, 0) - W_(0, 0, 0)).normalized()
    N_ = np.array(n_); U_ = np.array(sd); O_ = np.array(W_(0, -1.0, 0)); up = np.array([0, 0, 1.0])
    spout(O_ + up * .4, U_ * 7.6, up * 12.0, N_ * 14 + up * .6, 4.2e7, T=2.7, spread=.15, turb=1.5, clump=.20, floor=0, splash=.95, drift=1.5, seed=3, age=1.1, mist=.8, k=2.2); spout(O_ + up * 2, U_ * 7.0, up * 12, N_ * 16 + up * 2.5, 2.0e7, T=2.5, spread=.32, turb=2.8, clump=.24, floor=0, splash=.8, drift=1.6, seed=9, mist=.6, k=.8)
    for x, w, z in ((-18, .5, 8), (18.4, .6, 8), (-9.2, .3, 12.4), (4.8, .5, 8.3), (-4.9, .4, 8.3), (27, .3, 12.3)): weep_sheet(W_, x, z, w, seed=int(x * 7 + 300), strength=1)
    for i, kx in ((2, 18), (-2, -18)): spout(np.array(W_(kx, -1.0, 0)) + up * .2, U_ * 7.4, up * 3.4, N_ * 8, 3e6, T=1.6, spread=.22, turb=1.2, clump=.4, floor=0, splash=.7, seed=20 + i, mist=.5)
    J['spray'].update(sigma=1.0, size=.011, cell=.35, amb=(.022, .027, .034), fill=.08, sub=3, slabs=40, keys=[dict(dir=(-.85, .10, .40), c=(.86, .74, .56), soft=1.0), dict(dir=(.8, .25, .35), c=(.20, .27, .34), soft=1.0)])
    crack(W_, (3.2, 8.2), (8.5, 15.8), .16, 6, .22, 240, 7); crack(W_, (-3.2, 8.4), (-7.4, 15.6), .13, 8, .24, 240, 6)
    f = Vector(o) + Vector(n_) * 20; sea(.0, wind=6, dirn=250, height=1.2, seed=6, foam=.6, chop=.8, extra=front(f.x, f.y, 10, 22), m=water_mat('flood', deep='#262A26', milk='#6C6250', silted=.7, small=.012), near=1.6)
    for x, y, z_, L in ((-41, 44, 9, W_(-2, -1, 9)), (36, 22, 10, W_(9, -1, 9))): floodlamp((x, y, z_), tuple(L), 60, 2600 if x < 0 else 1500, (1, .84, .60) if x < 0 else (.74, .88, 1), reach=90, outer=7, spread=70, r=.13)
    put('auth_floodlight', (-9.5, 21, -.8), 60, scale=1.2, roll=16); put('auth_pylon', (17, 27, -.9), 20, scale=1.2, roll=-17); put('hauler', (-8.2, 17.5, -.45), 205, roll=24, pitch=-14); put('bailiff', (6.8, 18.5, -.35), 140, roll=-30, pitch=10); kz = put('kestrel', (-3.4, 14.5, .02), 258); lamps(kz, 1.2, watts=60, reach=22, outer=14, air=4); put('crates', (1.2, 11.5, -.1), 40, roll=18); put('auth_crate', (-9.5, 12.5, -.25), 10, roll=-14, pitch=10); put('barrel', (2.6, 8.6, -.1), 0, roll=80); put('driftwood', (-2.8, 8.0, .02), 40); put('auth_office', (19, 37, -2.2), 190, roll=5)

@panel
def ridge():
    """From the ridge they watch it cover the road, and the wells, and the school."""
    LIT['k'] = 22; GROUND['dry'] = '#85755C'
    stage('ridge', dict(sun=(78, -2.4), haze=2.4, clouds=[dict(cover=.34, size=1.7, base=2.2, top=2.9, density=17, stretch=2.6, wind=10, seed=113)], cirrus=dict(cover=.5, wind=150)), air=dict(b0=.0055, H=4, b1=.0004, gz=-5), skyk=.72, grade=dict(temp=-.36, tint=-1, sat=.55, ev=.2, amber=.5))
    camera((.4, 0, 1.75), (-.2, 14, .72), 33); q = random.Random(7); lvl = -5.2
    bed = Bed(seed=121, swell=.35, rough=.14, ripple=.006)
    def rd(x, y, h, a): c = 8.2 + 1.6 * noise(x * .12, x * 0 + 2, 3) - .02 * x * x * .6; e = y - c; return h * .5 + .42 * np.exp(-((e + .6) / 2.2) ** 2) - 6.8 * sst(.4, 15, e) + .5 * noise(x * .3, y * .3, 9) * sst(0, 5, e) + .22 * np.maximum(-x - 2, 0) ** .9 * np.exp(-((e) / 6) ** 2)
    bed.add(rd); bed.build(silt('ridge', dry='#85755C', rough=.95), ny=2400, far=320)
    sea(lvl, wind=4.0, dirn=265, height=.7, foam=.15, seed=9, near=14, calm=lambda x, y: .35 + .65 * sst(0, 1, noise(x * .012, y * .02, 5) + .5), extra=lambda x, y: (0, .75 * sst(.62, .80, 1 - np.abs(noise(x * .035 + .3 * noise(y * .05, x * .05, 3), y * .012, 8))) * np.exp(-((y - 90) / 70) ** 2)))
    for n, x, y, z, r, s_ in (('water_tower', -9, 46, -7.6, 20, 1.15), ('shack_a__2', -15, 50, -7.0, 10, 1.2), ('shack_b', -4.5, 57, -7.1, 200, 1.2), ('shack_c__2', 7.5, 52, -7.2, 170, 1.2), ('auth_pylon', 20, 66, -7.5, 30, 1.25), ('auth_pylon', 10, 92, -7.5, 30, 1.25), ('auth_pylon', 0, 120, -7.5, 30, 1.25), ('auth_pylon', -11, 150, -7.5, 30, 1.25), ('windmill', 16, 46, -8.0, 0, 1.1), ('shack_a', 24, 48, -7.0, 0, 1.2), ('radio_mast', -24, 74, -8, 0, 1.2), ('stilt_house_b', 3, 70, -6.6, 0, 1.1), ('wreck_trawler', -26, 60, -6.5, 30, 1.1)): put(n, (x, y, z), r, scale=s_, roll=q.uniform(-3, 3))
    L_ = [(-2.9, 7.0, 80, 'shawl'), (-2.5, 7.2, 95, 'child'), (-1.55, 7.6, 85, 'lantern'), (-.7, 7.3, 100, 'hood'), (1.15, 6.9, 75, 'cap'), (1.75, 7.2, 110, 'shawl'), (2.15, 7.0, 100, 'child'), (3.1, 7.7, 92, 'walker'), (4.3, 7.4, 85, 'lantern'), (5.0, 7.9, 95, 'hood'), (-4.4, 7.9, 70, 'cap'), (-5.2, 8.3, 85, 'mechanic'), (6.6, 8.3, 100, 'shawl'), (-.1, 8.4, 90, 'cap'), (2.6, 8.5, 80, 'mechanic')]
    C = crowd(L_, bed=bed, seed=3)
    for h in C:
        if h['fid'] == 'p_lantern': lantern(flame(h), 1.2, watts=7)
    for x, y in ((-2.72, 6.75), (-1.05, 7.15), (2.45, 6.85), (3.75, 7.3), (5.3, 7.6)): z = bed.z(x, y); hand_lamp((x, y, z)); lantern((x, y, z + .085), .55, watts=5, r=.017)
    put('hauler', (8.6, 10.2, 0), 200, bed=bed); put('crates', (-6.6, 6.8, 0), 20, bed=bed); stones(bed, 7000 * OPT['detail'], -8, 8, 1, 11, (.008, .09), seed=4)

@panel
def sluices():
    """Nine gates, in order, by hand."""
    LIT['k'] = 6
    stage('sluices', dict(sun=(40, 11), haze=2.4, clouds=[dict(cover=.34, size=1.6, base=1.9, top=2.7, density=18, stretch=2.2, wind=80, seed=123)], cirrus=dict(cover=.3, wind=90)), skylight=1.4, air=dict(b0=.0042, H=14, b1=.0005, shafts=.6), grade=dict(temp=-.2, sat=.78, ev=.25))
    camera((11.6, -9.0, 23.5), (13.2, 60, 11.0), 27); q = random.Random(5); D_ = OPT['detail']; N = 9
    kinds = {i: 'open' for i in range(1, N + 1)}; kinds.update({7: 'ajar', 8: 'ajar'}); W_ = gates2(-1, 17, (0, -11.25, 0), 90, kinds)
    up = np.array([0, 0, 1.0])
    for i in range(1, N + 1):
        y = i * 22.5 - 11.25; k_ = 1.0 if i <= 6 else (.72, .45, .2)[i - 7]; f_ = 1 if i < 4 else .6 if i < 6 else .35
        spout((2.2, y, .3), (0, 5.8, 0), up * 12 * (.4 + .6 * k_), (11.5 * (.5 + .5 * k_), 0, .6), 9e6 * f_, T=2.7, spread=.15, turb=1.35, clump=.22, floor=0, splash=.9, drift=1.0, seed=i * 7, age=1.15, mist=.8, k=1 / f_); spout((2.2, y, 1), (0, 5.5, 0), up * 13 * (.4 + .6 * k_), (15 * (.5 + .5 * k_), 0, 2), 4e6 * f_, T=2.6, spread=.34, turb=3.0, clump=.24, floor=0, splash=.8, drift=1.5, seed=i * 7 + 3, mist=.6, k=.5 / f_)
    J['spray'].update(sigma=1.0, size=.022, cell=.6, slabs=60, sub=6, fill=.08)
    fr = lambda x, y: (lambda k, t, u: (k * (.6 * t + .8 * np.maximum(u, 0)), np.clip(k * (.45 + .9 * t) + .35 * k ** 2, 0, 1.1)))(np.exp(-np.maximum(np.abs(x - 26) - 14 + 3 * noise(x * .1, y * .1, 4), 0) / 22) * sst(230, 170, y), fbm(x * .35, y * .35, 6, .62, 5), fbm(x * .12, y * .12, 5, .6, 8))
    sea(0, wind=6, dirn=0, height=1.4, foam=.7, seed=12, extra=fr, near=14, far=3500, m=water_mat('race', deep='#2E3A36', milk='#7C735F', silted=.6, small=.012))
    crowd([(6.3, 1.2, 25, 'mechanic'), (6.45, 2.2, 5, 'jory'), (5.9, -.2, 50, 'hood'), (6.4, 21.4, 10, 'cap'), (6.45, 23.2, -20, 'shawl'), (6.4, 45.4, 0, 'hood')], z=21.27); sunmap((15, 60, 10), 150)

@panel
def tide():
    """It came in at walking pace."""
    stage('tide', disk=dict(on=1, r=.30, power=260, bloom=8), sky=dict(sun=(101, 6.5), haze=2.2, clouds=[dict(cover=.26, size=1.6, base=2.2, top=2.9, density=17, stretch=2.6, wind=0, seed=133)], cirrus=dict(cover=.5, wind=10)), skylight=1.3, air=dict(b0=.0095, H=2.2, b1=.0004, shafts=.4), grade=dict(temp=-.28, sat=.7, ev=.5))
    camera((0, 0, 1.25), (.2, 14, .60), 31); q = random.Random(4)
    bed = Bed(seed=131, swell=.10, scale=.09, rough=.035, ripple=.012, wave=.095, wind=78, wet=.35); bed.add(lambda x, y, h, a: h + .10 - .030 * np.clip(y - 3.3 - 1.3 * noise(x * .22, y * .05, 4) - .22 * x, -8, 60)); bed.build(silt('strand', dry='#9A8B70', wet='#403729'))
    sea(-.02, wind=2.6, dirn=268, height=.9, longest=3, seed=8, foam=0, near=2.2, shore=bed, nx=1900, ny=1900, m=water_mat('lip', deep='#232B28', milk='#6B6351', silted=.5, small=.004, rough=.03, scale=1.6))
    put('boat_small', (3.9, 11.0, -.10), 222, roll=-5); put('tide_gauge', (-13, 34, -1.0), 12, roll=3); put('wreck_trawler', (13, 44, -.9), 130, roll=-13); put('pier_piling', (-8.5, 22, -.9), 0); put('pier_piling__2', (-9.5, 26, -.9), 40); put('auth_pylon', (20, 60, -1), 20); put('auth_pylon', (33, 96, -1), 20); put('driftwood', (3.0, 3.6, 0), 30, bed=bed, scale=.7)
    crowd([(.35, 8.0, 95, 'shawl'), (.68, 7.85, 85, 'child')], z=-.12); crowd([(6.8, 24, 130, 'cap'), (7.5, 24.5, 110, 'hood')], z=-.22)
    stones(bed, 5000 * OPT['detail'], -4, 4, .8, 7, (.004, .022), seed=6); sunmap((0, 18, 1), 50)

@panel
def float():
    """The Constancy remembers what she is."""
    LIT['k'] = 12
    stage('float', dict(sun=(336, 6.5), haze=2.4, clouds=[dict(cover=.30, size=1.7, base=2.1, top=2.9, density=18, stretch=2.2, wind=30, seed=143)], cirrus=dict(cover=.45, wind=60)), air=dict(b0=.0055, H=3, b1=.0005, shafts=.7), grade=dict(temp=-.12, sat=.8, ev=.35))
    camera((.6, 2.6, 1.05), (2.2, 26, 3.9), 30); q = random.Random(9)
    h = put('ferry_constancy:float', (4.8, 31, .0), 202, roll=2.0); fx, fy = 4.8, 31; a = math.radians(202)
    def wake(x, y):
        u = (x - fx) * math.cos(a) + (y - fy) * math.sin(a); v = -(x - fx) * math.sin(a) + (y - fy) * math.cos(a); d = np.hypot(np.maximum(np.abs(u) - 12.5, 0), np.maximum(np.abs(v) - 3.6, 0)); ring = .085 * np.sin(d * 2.6 - 1) * np.exp(-d / 9) * (1 + .4 * noise(x * .2, y * .2, 3)); fo = .78 * np.exp(-d / .5) * (.5 + .8 * noise(x * .7, y * .7, 5)) + .50 * sst(.35, .75, noise(x * .25, y * .25, 6)) * np.exp(-d / 7); return ring, np.clip(fo, 0, 1)
    portholes(h, np.arange(-12, 11, 1.35), 3.6, 1, .35, seed=3, r=.095, k=7); sea(.0, wind=4.2, dirn=230, height=.6, seed=14, foam=.2, extra=wake, near=1.2, nx=1800, ny=1800, m=water_mat('afloat', deep='#1F2A28', milk='#675E4C', silted=.6))
    for x, y, r, n, p in ((-3.9, 10.2, 20, 'boat_small', 2), (7.8, 12.5, 160, 'boat_small__2', 1), (-9.5, 22, 60, 'boat_small', 2), (14, 21, 190, 'boat_small', 1)): put(n, (x, y, -.16), r, roll=q.uniform(-4, 4)); crowd([(x + .35 * (j - .5) * math.cos(math.radians(r)), y + .35 * (j - .5) * math.sin(math.radians(r)), r + q.uniform(-40, 60)) for j in range(p)], seed=int(x * 3 + 60), z=-.06)
    put('water_tower', (-17, 33, -1.8), 0, roll=4); put('shack_a__2', (-13, 30, -1.9), 10, roll=-7); put('shack_c__2', (17, 24, -2.1), 200, roll=6); put('lamp_post', (-5.8, 17.5, -1.5), 0, roll=5); put('crates', (5.2, 10.9, -.42), 60, roll=12, pitch=6)
    deck = [(u, v) for u in np.linspace(-12, 12, 19) for v in (3.1, 3.4)]; dg = bpy.context.evaluated_depsgraph_get(); bpy.context.view_layer.update()
    for i, (u, v) in enumerate(deck):
        if q.random() < .35: continue
        P = spot(h, (u, v, 9.6)); ok, loc, nn, *_ = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector(P), Vector((0, 0, -1)), distance=8)
        if ok and nn.z > .8: crowd([(loc.x, loc.y, 290 + q.uniform(-40, 40))], seed=i * 7, z=loc.z)
    sunmap((2, 28, 3), 70)

@panel
def shore():
    """Jory stood in it up to the ankles."""
    stage('shore', dict(sun=(150, 9), haze=2.0, clouds=[dict(cover=.22, size=1.5, base=2.2, top=2.9, density=17, stretch=2.4, wind=20, seed=153)], cirrus=dict(cover=.5, wind=40)), skylight=1.3, air=dict(b0=.0055, H=2.5, b1=.0004, shafts=.4), grade=dict(temp=-.2, sat=.76, ev=.35))
    camera((-.35, 0, .95), (.15, 8, .50), 40, fstop=2.0, focus=(-.5, 4.9, .6)); q = random.Random(4)
    bed = Bed(seed=141, swell=.07, scale=.09, rough=.03, ripple=.011, wave=.09, wind=60, wet=.45); bed.add(lambda x, y, h, a: h + .03 - .032 * np.clip(y - 1.35 - 1.7 * (x + .5) - .6 * noise(x * .35, y * .1, 4), -6, 60)); bed.tracks([(4.6, -.6), (3.7, 2.4), (2.3, 6.2)], .55, .14, depth=.03); bed.build(silt('strand2', dry='#9E8F74', wet='#423A2C'))
    sea(-.03, wind=2.4, dirn=255, height=.8, longest=2.6, seed=18, near=1.0, shore=bed, nx=1900, ny=1900, m=water_mat('lap', deep='#22302D', milk='#6B6655', silted=.45, small=.003, rough=.025, scale=1.8))
    put('p_jory', (-.66, 4.9, bed.z(-.66, 4.9) - .004), 84); put('kestrel', (2.35, 6.6, 0), 118, 14, bed=bed, sink=.02); put('auth_pylon', (-19, 58, -1.4), 30, roll=4); put('auth_pylon', (-34, 84, -1.4), 30, roll=-3); put('wreck_tug', (14, 46, -1.0), 200, roll=9); put('boat_small', (-8.5, 22, -.25), 40)
    stones(bed, 3000 * OPT['detail'], -2, 4, .6, 5, (.004, .02), seed=6); sunmap((0, 10, 1), 40)

def keyart(wide=False):
    LIT['k'] = 3.0
    stage('title_key_wide' if wide else 'title_key', dict(sun=(154, 6.5), haze=2.8, clouds=[dict(cover=.26, size=1.6, base=2.4, top=3.2, density=18, stretch=2.2, wind=15, seed=5)], cirrus=dict(cover=.22, wind=20)), size=(5120, 2160) if wide else (3840, 2160), air=dict(b0=.0085, H=2.2, b1=.0004, shafts=.75), skylight=1.6, grade=dict(ev=.52, temp=-.12, sat=.84))
    S.fill(222, 22, .12)
    bed = Bed(seed=3, swell=.35, plates=.8, cell=.8, salt=.25, pool=-.085)
    camera((0, 0, .85), (1.2, 20, 2.1), 32 * (3 / 4 if wide else 1))
    put('ferry_constancy', (13.6, 29, -.2), 205, roll=12)
    bed.level(-21, 30, 9, 5, .03).level(5.2, 10.6, 4, 3).level(.2, 15, 4, 3)
    bed.tracks([(8.5, 1.5), (7.2, 6), (5.2, 10.6)], .55, .16).tracks([(-5, 1), (-2.6, 8), (.2, 15)], .6, .11)
    bed.build(); gates2(-34, 14, (-120, 1150, -9), 5)
    put('bulwark', (5.0, 10.6, 0), 206, 10, bed=bed, sink=.02); put('kestrel', (.75, 14.4, 0), 204, 12, bed=bed); put('anvil', (8.6, 15.6, 0), 208, 0, bed=bed); put('lamprey', (3.6, 19.4, 0), 200, 0, bed=bed)
    crowd([(1.9, 13.0, 200, 'mechanic'), (3.0, 12.2, 100, 'hood'), (2.75, 12.5, 350, 'cap'), (6.9, 13.1, 170, 'walker')], bed=bed); stones(bed, 6000 * OPT['detail'], -7, 8, .8, 12, (.005, .045), seed=3)
    sunmap((2, 24, 2), 70)
@panel
def title_key(): keyart()
@panel
def title_key_wide(): keyart(True)
