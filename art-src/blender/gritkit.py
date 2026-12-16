"""Realistic vehicle parts (art direction v2). Use this instead of rigs_kit for every new model: `from gritkit import *`.

THE SCALE RULE. A rig is drawn about 3.6 units long but stands for a machine about 7 m long, so ONE UNIT IS TWO METRES OF REAL MACHINE.
Everything a person touches is therefore half size: hatch radius 0.13, rope radius 0.012-0.02, rivet radius 0.008-0.012, handrail radius 0.007,
jerrycan 0.17 tall, helmet radius 0.06, plate thickness 0.015-0.03. Big parts next to small ones is what reads as real; fat details read as a toy.
Bevels: 0.006-0.015, never more. Plates meet at welds and lap joints, not at rounded corners.
"""
from rigs_kit import *
import rigs_kit as rk, grit, ebbkit as k, bmesh, random
grit.apply(rk.M); M, T = rk.M, rk.T
BOLT = 0.011

def dent(o, amp=0.018, scale=2.6, cuts=5, seed=0, keep_edges=False):
    """Real unevenness: subdivide a plate and push its skin in and out so highlights wobble and edges stop being ruler-straight."""
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True); s = Vector((seed * 3.1 + o.location.x, seed * 1.7 + o.location.y, o.location.z * 2))
    for v in bm.verts: n = mnoise.noise_vector(v.co * scale + s); f = mnoise.noise(v.co * scale * 0.45 + s * 2); v.co += n * amp * (0.45 + abs(f))
    bm.to_mesh(me); bm.free(); me.update(); [setattr(p, 'use_smooth', True) for p in me.polygons]; me.set_sharp_from_angle(angle=math.radians(34)); return o
def plate(size, loc, m, parent, rot=(0, 0, 0), amp=0.010, tint=None, rivets=0, bevel=0.006, seed=None, s=None):
    """A dented steel sheet. rivets: spacing along the rim on the top face (0 = welded)."""
    g = root('plate'); g.parent = parent; g.location = loc; g.rotation_euler = [D(a) for a in rot]; o = box(size, (0, 0, 0), m, g, bevel=bevel); dent(o, amp, seed=RNG.random() * 50 if seed is None else seed, cuts=4); tag(o, tint=RNG.uniform(0.34, 0.66) if tint is None else tint)
    if rivets: nx, ny = max(2, round(size[0] / rivets)), max(2, round(size[1] / rivets)); bolts(rect(0, 0, size[0], size[1], size[2] / 2 + 0.004, nx, ny, 0.028), s or m, g, r=BOLT, h=0.012, n=6)
    return g
def weld(a, b, parent, r=0.011, m=None):
    """A lumpy bead run between two points."""
    a, b = Vector(a), Vector(b); n = max(4, int((b - a).length / 0.035)); pts = [tuple(a.lerp(b, i / n) + Vector([RNG.uniform(-1, 1) * r * 0.35 for _ in range(3)])) for i in range(n + 1)]; c = tube(pts, r, m or M.oxide, parent)
    for i, p in enumerate(c.data.splines[0].points): p.radius = RNG.uniform(0.7, 1.35)
    return c
def rod(pts, r, m, parent): return tag(tube(pts, r, m, parent), True)
def cable(pts, r, m, parent, n=8): return tag(hose(pts, r, m, parent, n), True)
def chain(a, b, parent, sag=0.08, r=0.010, link=0.055, m=None):
    """Hanging chain of real links."""
    a, b = Vector(a), Vector(b); L = (b - a).length; n = max(3, int(L / (link * 0.72))); p = [a.lerp(b, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]
    for i in range(n): d = p[i + 1] - p[i]; q = d.to_track_quat('X', 'Z').to_euler(); o = torus(link * 0.36, r, (0, 0, 0), m or M.steel, parent, n=10, seg=5); o.scale = (1.5, 0.9, 1); o.location = (p[i] + p[i + 1]) / 2; o.rotation_euler = (q.x + (math.pi / 2 if i % 2 else 0), q.y, q.z); tag(o, True)
def slats(x0, x1, y, z0, z1, parent, n=6, m=None, stand=0.08, side=1):
    """Bar armour standing off a side."""
    m = m or M.steel
    for i in range(n): z = z0 + (z1 - z0) * i / (n - 1); many([((x1 - x0, 0.010, 0.028), ((x0 + x1) / 2, y, z), (side * RNG.uniform(-9, 9), RNG.uniform(-0.8, 0.8), RNG.uniform(-0.6, 0.6)))], m, parent)
    for x in row((x0 + 0.04, 0, 0), (x1 - 0.04, 0, 0), max(2, round((x1 - x0) / 0.4))): many([((0.022, 0.02, z1 - z0 + 0.04), (x[0], y, (z0 + z1) / 2), (0, 0, 0)), ((0.02, stand * 1.6, 0.02), (x[0], y - side * stand * 0.8, z1 - 0.04), (0, 0, 0)), ((0.02, stand * 1.6, 0.02), (x[0], y - side * stand * 0.8, z0 + 0.04), (0, 0, 0))], m, parent)
def _lay(path, y, w, s, parent, link, side=None):
    """String crawler shoes along a path of (x, z) points. side(distance) shifts them sideways, for a track lying loose on the ground."""
    seg = [(path[i + 1] - path[i]).length for i in range(len(path) - 1)]; L = sum(seg); n = round(L / link); shoe, bar, pins, horn = [], [], [], []; y0 = y
    for i in range(n):
        d = L * (i + 0.5) / n; j = 0; y = y0 + (side(d) if side else 0)
        while d > seg[j]: d -= seg[j]; j += 1
        u = (path[j + 1] - path[j]).normalized(); p = path[j] + u * d; R = Matrix.Rotation(D(-math.degrees(math.atan2(u.y, u.x))), 3, 'Y'); nrm = Vector((-u.y, u.x)); l = L / n
        if side: R = Matrix.Rotation(math.atan2(side(L * (i + 0.5) / n + 0.02) - side(L * (i + 0.5) / n - 0.02), 0.04 * (1 if u.x >= 0 else -1) or 0.04) if abs(u.x) > 0.7 else 0, 3, 'Z') @ R
        for sd in (-1, 1): shoe.append(((l * 0.80, w * 0.46, 0.022), (p.x, y + sd * w * 0.245, p.y), R))
        q = p + nrm * 0.020; bar += [((l * 0.20, w * 0.43, 0.026), (q.x, y + sd * w * 0.25, q.y), R) for sd in (-1, 1)]; e = p + u * l * 0.5; pins += [((l * 0.42, 0.030, 0.030), (e.x, y + sd * w * 0.5, e.y), R) for sd in (-1, 1)]; q = p - nrm * 0.035; horn.append(((l * 0.3, 0.018, 0.055), (q.x, y, q.y), R))
    for o in (many(shoe, s.dark, parent, bevel=0.004), many(bar, s.steel, parent), many(pins, s.steel, parent), many(horn, s.dark, parent)): o['shoe'] = round(y0, 3)
def _track_wreck(parent, a, thrown):
    """Re-hang a track after a fire: slack on its wheels, or broken and run out on the ground ahead of the machine."""
    y, length, h, w, z0, link = a; r = h * 0.40; A = length / 2 - r - 0.03; low = A * 0.80; zc = z0 + h - r - 0.03; V = Vector; aft = [V((-A + r * math.cos(D(240 - 150 * i / 12)), zc + r * math.sin(D(240 - 150 * i / 12)))) for i in range(13)]
    if not thrown:
        path = [V((A + r * math.cos(D(90 - 150 * i / 12)), zc + r * math.sin(D(90 - 150 * i / 12)))) for i in range(13)] + [V((low, z0 + 0.025)), V((-low, z0 + 0.025))] + aft + [V((-A + 2 * A * i / 24, zc + r - 0.13 * abs(math.sin(i / 24 * math.pi * 3)) ** 0.7)) for i in range(1, 24)]; path.append(path[0].copy()); return _lay(path, y, w, M, parent, link)
    out = length / 2 + 0.95; sgn = 1 if y > 0 else -1; g = 0.06; pts = [V((out, g)), V((out - 0.2, g + 0.03)), V((out - 0.45, g)), V((low, z0 + 0.025)), V((-low, z0 + 0.025))] + aft + [V((-A + 1.15 * A * i / 14, zc + r - 0.16 * abs(math.sin(i / 14 * math.pi * 1.6)) ** 0.7)) for i in range(1, 15)]; e = pts[-1]; pts += [V((e.x + 0.05, e.y - 0.06)), V((e.x + 0.07, e.y - 0.20))]
    _lay(pts, y, w, M, parent, link, lambda d: sgn * 0.22 * max(0, 1 - d / 1.0) ** 2 * math.sin(2.2 - d * 2.0))
rk.TRACK_WRECK = _track_wreck
def track(parent, y, length, h, w, z0=0.0, s=None, wheels=6, link=0.085, sag=0.03):
    """Crawler track: steel shoes with grousers and end connectors, sprung road wheels with rubber rims, toothed sprocket aft, idler forward, return rollers, top run sagging between them."""
    s = s or M; r = h * 0.40; a = length / 2 - r - 0.03; rr = min(h * 0.30, a * 0.80 / wheels); low = a * 0.80; top = z0 + h - 0.035; zc = z0 + h - r - 0.03; path = []
    for i in range(13): t = D(90 - 150 * i / 12); path.append(Vector((a + r * math.cos(t), zc + r * math.sin(t))))
    path += [Vector((low, z0 + 0.025)), Vector((-low, z0 + 0.025))]
    for i in range(13): t = D(240 - 150 * i / 12); path.append(Vector((-a + r * math.cos(t), zc + r * math.sin(t))))
    roll = 3
    for i in range(1, 24): t = i / 24; path.append(Vector((-a + 2 * a * t, zc + r - sag * abs(math.sin(t * math.pi * roll)))))
    path.append(path[0].copy()); _lay(path, y, w, s, parent, link)
    if s.low: e = root('trk'); e.parent = parent; e['trk'] = [y, length, h, w, z0, link]
    def disc(x, z, R, m, rim=None, spokes=0):
        if rim: lathe([(R * 0.80, -w * 0.40), (R, -w * 0.38), (R, w * 0.38), (R * 0.80, w * 0.40)], rim, parent, (x, y, z), 'Y', n=26)
        lathe([(R * 0.82, w * 0.36), (R * 0.74, w * 0.30), (R * 0.40, w * 0.27), (R * 0.36, w * 0.42), (0.001, w * 0.44)], m, parent, (x, y, z), 'Y', n=22); lathe([(R * 0.82, w * 0.36), (R * 0.74, w * 0.30), (R * 0.40, w * 0.27), (R * 0.36, w * 0.42), (0.001, w * 0.44)], m, parent, (x, y, z), 'Y', rot=(0, 0, 180), n=22)
        cyl(R * 0.84, w * 0.5, (x, y, z), s.ink, parent, 'Y', n=20); bolts([(x + R * 0.56 * math.cos(t * math.pi / 4), y + sd * w * 0.305, z + R * 0.56 * math.sin(t * math.pi / 4)) for t in range(8) for sd in (-1, 1)], s.steel, parent, r=0.010, h=0.016, axis='Y', n=6)
    for i in range(wheels): disc(-low + 2 * low * i / (wheels - 1), z0 + rr + 0.045 + RNG.uniform(0, 0.008), rr, s.oxide if i % 3 == 1 else s.rust2, s.rubber)
    disc(a, zc, r * 0.90, s.rust2); disc(-a, zc, r * 0.80, s.dark); many([((r * 2.0, w * 0.2, 0.035), (-a, y, zc), (0, t * 30, 0)) for t in range(6)], s.steel, parent)
    for x in (-a * 0.5, 0, a * 0.5): cyl(h * 0.09, w * 0.6, (x, y, zc + r - h * 0.09 - 0.04), s.dark, parent, 'Y', n=12)
    box((2 * a, w * 0.36, h * 0.34), (0, y, z0 + h * 0.52), s.ink, parent, bevel=0.006)
def wheel_tyre(r, w, loc, parent, hubm=None, s=None, side=1, lugs=22, nuts=8, dish=0.45, worn=1.0):
    """Off-road truck tyre with true tread blocks, sidewall ribs, steel split rim and lug nuts. worn: 1 fresh lugs, 0 bald."""
    s = s or M; g = root('wheel'); g.parent = parent; g.location = loc; g['wheel'] = r; h = w / 2; ri = r * 0.54; hb = hubm or s.oxide
    lathe([(ri, -h * 0.80), (r * 0.62, -h * 0.94), (r * 0.80, -h), (r * 0.90, -h * 0.96), (r * 0.955, -h * 0.80), (r * 0.965, 0), (r * 0.955, h * 0.80), (r * 0.90, h * 0.96), (r * 0.80, h), (r * 0.62, h * 0.94), (ri, h * 0.80)], s.rubber, g, axis='Y', n=40, cap=False)
    for sd in (-1, 1): torus(r * 0.70, 0.005, (0, sd * h * 0.975, 0), s.rubber, g, 'Y', n=36, seg=5); torus(r * 0.84, 0.006, (0, sd * h * 0.99, 0), s.rubber, g, 'Y', n=36, seg=5)
    it = []; c = 2 * math.pi * r / lugs; th = r * 0.055 * worn + 0.004
    for i in range(lugs):
        for sd in (-1, 1): R = Matrix.Rotation(D(-360 / lugs * (i + (0.5 if sd > 0 else 0))), 3, 'Y'); it += [((c * 0.44, h * 0.62, th * 2), R @ Vector((0, sd * h * 0.33, r * 0.965)), R @ Matrix.Rotation(D(sd * 22), 3, 'Z')), ((c * 0.50, h * 0.30, th * 2), R @ Vector((c * 0.18, sd * h * 0.80, r * 0.945)), R @ Matrix.Rotation(D(-sd * 24), 3, 'X'))]
    many(it, s.rubber, g, bevel=0.003); cyl(ri * 1.02, w * 0.74, (0, 0, 0), s.ink, g, 'Y', bevel=0.006)
    for sd in (-1, 1):
        q = (0, 0, 180) if sd < 0 else (0, 0, 0); lathe([(ri, h * 0.78), (ri * 1.03, h * 0.86), (ri * 0.97, h * 0.88), (ri * 0.90, h * 0.76), (ri * 0.84, h * dish), (ri * 0.40, h * (dish - 0.06)), (ri * 0.36, h * (dish + 0.22)), (0.001, h * (dish + 0.25))], hb, g, axis='Y', rot=q, n=30)
        bolts([(ri * 0.56 * math.cos(t * 2 * math.pi / nuts), sd * h * (dish + 0.0), ri * 0.56 * math.sin(t * 2 * math.pi / nuts)) for t in range(nuts)], s.steel, g, r=0.011, h=0.022, axis='Y', n=6)
    return g
def old_tyre(loc, R, parent, axis='Y', s=None, rot=(0, 0, 0)):
    """Worn car tyre hung as a fender or lashed down as stowage."""
    s = s or M; g = root('ot'); g.parent = parent; g.location = loc; g.rotation_euler = [D(a) for a in rot]; w = R * 0.52; lathe([(R * 0.60, -w * 0.38), (R * 0.78, -w * 0.5), (R * 0.95, -w * 0.42), (R, -w * 0.2), (R, w * 0.2), (R * 0.95, w * 0.42), (R * 0.78, w * 0.5), (R * 0.60, w * 0.38), (R * 0.68, w * 0.30), (R * 0.68, -w * 0.30)], s.rubber, g, axis=axis, n=28, closed=True); tag(g, True); return g
def can(loc, parent, m=None, rot=(0, 0, 0), s=None, size=(0.075, 0.15, 0.19)):
    """Pressed-steel jerrycan with ribs, handle and cap."""
    s = s or M; m = m or s.oxide; g = root('can'); g.parent = parent; g.location = loc; g.rotation_euler = [D(a) for a in rot]; x, y, z = size; dent(tag(box(size, (0, 0, z / 2), m, g, bevel=0.014), True, RNG.uniform(0.3, 0.7)), 0.004, 9); tag(many([((x * 1.06, y * 0.75, 0.010), (0, 0, z * 0.5), (a, 0, 0)) for a in (38, -38)], m, g), True)
    for d in (-0.018, 0, 0.018): rod([(d, -y * 0.22, z - 0.004), (d, -y * 0.20, z + 0.022), (d, y * 0.14, z + 0.022), (d, y * 0.16, z - 0.004)], 0.005, m, g)
    tag(cyl(0.016, 0.024, (0, y * 0.34, z + 0.006), s.steel, g, rot=(-25, 0, 0), n=10), True); return g
def roll(a, b, r, parent, m=None, s=None, straps=3):
    """Lashed bedroll or tarpaulin, lumpy, sagging in the middle."""
    s = s or M; a, b = Vector(a), Vector(b); n = 12; pts = [tuple(a.lerp(b, i / n) + Vector((RNG.uniform(-1, 1), RNG.uniform(-1, 1), RNG.uniform(-1, 1))) * r * 0.10 - Vector((0, 0, r * 0.18 * math.sin(math.pi * i / n)))) for i in range(n + 1)]; c = tag(tube(pts, r, m or s.canvas, parent), True)
    for i, p in enumerate(c.data.splines[0].points): p.radius = RNG.uniform(0.86, 1.10)
    for i in range(straps): q = a.lerp(b, (i + 0.5) / straps); t = torus(r * 1.06, r * 0.10, (0, 0, 0), s.leather, parent, n=16, seg=5); t.location = q - Vector((0, 0, r * 0.15)); t.rotation_euler = (b - a).to_track_quat('Z', 'Y').to_euler(); tag(t, True)
    return c
def tarp(size, loc, parent, m=None, s=None, rot=0, seed=1, folds=1.0):
    """Cloth thrown over a load: drapes, wrinkles and hangs at the rim."""
    s = s or M; w, d, h = size; N = 22; v, f = [], []
    for i in range(N + 1):
        for j in range(N + 1):
            a, b = i / N * 2 - 1, j / N * 2 - 1; e = max(abs(a), abs(b)); z = h * (1 - max(0, (e - 0.62) / 0.38) ** 2.2); p = Vector((a * 3, b * 3, seed)); z += mnoise.noise(p * 1.4) * h * 0.22 * folds * (1 - 0.4 * e) + abs(mnoise.noise(p * 2.7)) * h * 0.13 * folds; wob = 1 + 0.07 * mnoise.noise(p * 1.9); v.append((a * w / 2 * wob, b * d / 2 * wob, max(0.002, z)))
    for i in range(N):
        for j in range(N): q = i * (N + 1) + j; f.append((q, q + N + 1, q + N + 2, q + 1))
    o = mesh(v, f, m or s.tarp, parent, loc, (0, 0, rot)); sd = o.modifiers.new('s', 'SOLIDIFY'); sd.thickness = 0.008; return tag(o, True)
def box_ammo(size, loc, parent, m=None, rot=0, s=None, seed=0):
    """Steel or timber chest with lid lip, latches and end handles."""
    s = s or M; g = root('bx'); g.parent = parent; g.location = loc; g.rotation_euler = (0, 0, D(rot)); x, y, z = size; mm = m or s.tarp; tag(box((x, y, z * 0.78), (0, 0, z * 0.39), mm, g, bevel=0.006), True, RNG.uniform(0.35, 0.6)); tag(box((x * 1.03, y * 1.05, z * 0.22), (0, 0, z * 0.89), mm, g, bevel=0.008), True, RNG.uniform(0.35, 0.65)); tag(many([((0.02, 0.012, z * 0.3), (sx * x * 0.3, sd * y * 0.53, z * 0.76), (0, 0, 0)) for sx in (-1, 1) for sd in (-1, 1)], s.steel, g), True); return g
def rope_coil(loc, R, parent, m=None, turns=4, r=0.0115, s=None, rot=(0, 0, 0), layers=2, tail=True):
    """Rope flaked down flat: a tight spiral lying on the deck, a second smaller one on top of it, and the bitter end trailing off."""
    s = s or M; m = m or s.rope; g = root('coil'); g.parent = parent; g.location = loc; g.rotation_euler = [D(a) for a in rot]; ph = RNG.uniform(0, 6.28); turns = min(turns + 1, max(2, int(R * 0.80 / (2.05 * r))))
    for L in range(layers):
        R0 = R - L * r * 1.1; n = turns * 22 if L == 0 else int(turns * 22 * 0.62); ox, oy = (RNG.uniform(-1, 1) * r * 0.7 * L for _ in range(2)); p = []
        if L == 0 and tail: p += [(R0 * 1.75 * math.cos(ph - 0.9), R0 * 1.75 * math.sin(ph - 0.9), r * 0.9), (R0 * 1.35 * math.cos(ph - 0.55), R0 * 1.35 * math.sin(ph - 0.55), r * 0.9)]
        for i in range(n + 1): a = ph + i / 22 * 2 * math.pi; q = R0 - (i / 22) * r * 2.05 + r * 0.30 * math.sin(a * 2.3 + L); p.append((ox + q * math.cos(a), oy + q * math.sin(a), r * (0.95 + L * 1.75) + r * 0.12 * math.sin(a * 5)))
        tag(tube(p, r, m, g), True)
    return g
def flaked(loc, L, W, parent, m=None, runs=6, r=0.016, s=None, rot=(0, 0, 0), layers=2):
    """Hawser faked down in long bights, the way a deckhand leaves a line ready to run."""
    s = s or M; g = root('fl'); g.parent = parent; g.location = loc; g.rotation_euler = [D(a) for a in rot]; pts = []
    for k_ in range(layers):
        for i in range(runs): y = -W / 2 + W * (i + 0.5) / runs; y = -y if k_ % 2 else y; e = 1 if i % 2 else -1; jit = RNG.uniform(-0.05, 0.05) * L; z = r * (0.95 + 1.75 * k_); pts += [(-e * L / 2 * 0.80 + jit, y, z), (0, y + RNG.uniform(-.2, .2) * r, z), (e * L / 2 * 0.80 + jit, y, z), (e * L / 2 * 0.98 + jit, y + (W / runs) * 0.5 * (-1 if k_ % 2 else 1), z + r * 0.15)]
    tag(hose(pts, r, m or s.rope, g, 5), True); return g
def bitts(loc, parent, s=None, rot=0, r=0.045, h=0.15, gap=0.20, rope=True, m=None):
    """Twin mooring bollards on a bolted bed, hawser turned up in figures of eight."""
    s = s or M; g = root('bitts'); g.parent = parent; g.location = loc; g.rotation_euler = (0, 0, D(rot)); m = m or s.oxide; box((gap + r * 4.2, r * 3.4, 0.016), (0, 0, 0.008), m, g, bevel=0.005); bolts(rect(0, 0, gap + r * 4.2, r * 3.4, 0.018, 4, 2, 0.02), s.steel, g, r=0.009, h=0.010, n=6)
    for sd in (-1, 1): lathe([(r * 1.15, 0), (r, 0.02), (r, h * 0.80), (r * 1.28, h * 0.84), (r * 1.28, h * 0.94), (r * 1.05, h), (0.001, h * 1.02)], m, g, (sd * gap / 2, 0, 0.012), n=20); cyl(0.010, r * 3.6, (sd * gap / 2, 0, h * 0.55), m, g, 'Y', n=8)
    if rope:
        rr, p = 0.014, []
        for k_ in range(4):
            z = 0.030 + k_ * 0.021; q = r + rr
            p += [(gap / 2 + q * math.cos(D(a)), q * math.sin(D(a)), z + 0.004) for a in range(-120, 121, 30)] + [(0, 0, z + 0.014)] + [(-gap / 2 + q * math.cos(D(a)), q * math.sin(D(a)), z + 0.010) for a in range(60, 301, 30)] + [(0, 0, z + 0.022)]
        tag(tube(p, rr, s.rope, g), True)
    return g
def bell(loc, parent, s=None, rot=0, r=0.042):
    """Ship's bell on a bent-iron bracket, verdigris over bronze."""
    s = s or M; g = root('bell'); g.parent = parent; g.location = loc; g.rotation_euler = (0, 0, D(rot)); bz = grit.paint('g_bell', '#8A6A34', fail=0.25, rust=0.15, soot=0.55, salt=0, metal=0.6, rough=0.42, under='#4F6B58', fade=0.15, bleach='#6F8A78')
    rod([(0, -r * 1.7, 0), (0, -r * 1.7, r * 3.3), (0, r * 1.7, r * 3.3), (0, r * 1.7, 0)], 0.008, s.dark, g); lathe([(r * 1.18, 0), (r * 1.10, r * 0.14), (r * 0.80, r * 0.55), (r * 0.66, r * 1.2), (r * 0.58, r * 1.55), (r * 0.30, r * 1.78), (0.001, r * 1.85)], bz, g, (0, 0, r * 1.15), n=22); cyl(0.010, r * 0.5, (0, 0, r * 3.1), s.steel, g, n=8); tag(tube([(0, 0, r * 1.2), (0.01, 0.004, r * 0.55), (0.004, 0.012, r * 0.15)], 0.005, s.rope, g), True); return g

# ---------------------------------------------------------------- stains: thin transparent layers laid a hair above a surface
def _stain_mat(kind):
    n_ = 'stain_' + kind
    if n_ in bpy.data.materials: return bpy.data.materials[n_]
    g = rk._Nodes(n_); tc = g.new('TexCoord').outputs['Object']; info = g.new('ObjectInfo'); sep = g.new('SeparateColor', info.outputs['Color']); sd = g.new('CombineXYZ', *[g.math('MULTIPLY', sep.outputs[1], f) for f in (41.0, 67.0, 29.0)]); P = g.new('VectorMath', g.new('NewGeometry').outputs['Position'] if False else tc, sd.outputs[0], operation='ADD').outputs[0]
    uv = g.new('SeparateXYZ', g.new('UVMap').outputs[0]); u, v = uv.outputs[0], uv.outputs[1]; av = g.math('ABSOLUTE', g.math('SUBTRACT', g.math('MULTIPLY', v, 2.0), 1.0)); big, small, grain = g.noise(P, 5, 5, 0.6), g.noise(P, 20, 5, 0.7), g.noise(P, 60, 3, 0.6)
    def soft(x, a, b, lo=0.0, hi=1.0): n = g.new('MapRange', interpolation_type='SMOOTHSTEP'); [g.put(n.inputs[j], q) for j, q in enumerate((x, a, b, lo, hi))]; return n.outputs[0]
    if kind == 'soot':     # fan: u runs away from the source, the plume widens and thins
        half = g.ramp(u, 0, 1, 0.22, 0.95); e = g.math('DIVIDE', av, half); a = g.math('MULTIPLY', g.math('MULTIPLY', soft(e, 1.05, 0.25), soft(u, 1.0, 0.25)), g.ramp(big, 0.3, 0.65, 0.60, 1.25)); a = g.math('MULTIPLY', g.math('MULTIPLY', a, soft(u, 0.0, 0.05)), 1.5, True); col = g.mix(soft(small, 0.4, 0.7), srgb('#080706'), srgb('#171311')); ro = 0.95
    elif kind in ('run', 'lime', 'bleed'):      # water running down a side from its source at u = 0: dark wet track, pale scale, or rust
        ln = g.noise(g.new('CombineXYZ', g.math('MULTIPLY', u, 1.3), g.math('ADD', g.math('MULTIPLY', v, 9.0), g.math('MULTIPLY', sep.outputs[1], 50.0)), 0.0).outputs[0], 1.6, 4, 0.6); a = g.math('MULTIPLY', g.math('MULTIPLY', g.math('MULTIPLY', soft(av, 1.0, 0.35), soft(g.math('ADD', u, g.math('MULTIPLY', g.math('SUBTRACT', ln, 0.5), 1.5)), 1.0, 0.35)), soft(ln, 0.36, 0.56)), g.ramp(small, 0.3, 0.6, 0.65, 1.0)); lo, hi, ro = dict(run=('#1B1A17', '#33302A', 0.45), lime=('#8F8A7C', '#B5AF9F', 0.9), bleed=('#4E2818', '#7E4727', 0.9))[kind]; col = g.mix(soft(grain, 0.35, 0.65), srgb(lo), srgb(hi)); a = g.math('MULTIPLY', a, dict(run=0.80, lime=0.72, bleed=0.85)[kind])
    else:
        rad = g.math('SQRT', g.math('ADD', g.math('POWER', g.math('SUBTRACT', g.math('MULTIPLY', u, 2.0), 1.0), 2.0), g.math('MULTIPLY', av, av)))
        if kind == 'oil': a = g.math('MULTIPLY', soft(g.math('ADD', rad, g.math('ADD', g.math('MULTIPLY', g.math('SUBTRACT', big, 0.5), 2.8), g.math('MULTIPLY', g.math('SUBTRACT', small, 0.5), 1.1))), 0.66, 0.44), g.ramp(grain, 0.3, 0.6, 0.60, 0.88)); a = g.math('MULTIPLY', a, soft(rad, 1.0, 0.7)); col = g.mix(soft(small, 0.4, 0.7), srgb('#0B0907'), srgb('#1C1510')); ro = 0.34
        else:              # feet and gloves: paint worn through to steel and primer in scuffs
            scr = g.noise(g.new('VectorMath', P, (70, 9, 20), operation='MULTIPLY').outputs[0], 1.0, 4, 0.6); a = g.math('MULTIPLY', g.math('MULTIPLY', soft(g.math('ADD', rad, g.math('MULTIPLY', g.math('SUBTRACT', big, 0.5), 1.3)), 1.0, 0.35), g.math('MAXIMUM', soft(small, 0.50, 0.60), soft(scr, 0.54, 0.62))), 0.88); col = g.mix(soft(grain, 0.42, 0.62), srgb('#4A4641'), srgb('#8B867B')); ro = 0.48; g.bsdf.inputs['Metallic'].default_value = 0.35
    g.put(g.bsdf.inputs['Base Color'], col); g.put(g.bsdf.inputs['Alpha'], a); g.bsdf.inputs['Roughness'].default_value = ro; g.bsdf.inputs['Specular IOR Level'].default_value = 0.5 if kind == 'oil' else 0.25; return g.m
def stain(kind, loc, w, l, parent, rot=0, pitch=0, roll_=0, clip=None):
    """kind 'soot' (fan running along +X from loc), 'oil' or 'wear' (patch centred on loc). l along X, w along Y. Lay it 0.012-0.016 above dented plate.
    clip: (x0, x1, y0, y1) in the parent's space, so a stain never hangs out past the edge of the deck it lies on."""
    x0 = 0 if kind == 'soot' else -l / 2; M4 = Matrix.Translation(loc) @ Euler([D(a) for a in (roll_, pitch, rot)]).to_matrix().to_4x4(); N = 28 if clip else 1
    def ok(i, j): p = M4 @ Vector((x0 + l * (i + 0.5) / N, w * ((j + 0.5) / N - 0.5), 0)); return not clip or (clip[0] < p.x < clip[1] and clip[2] < p.y < clip[3])
    return stain_patch(kind, lambda u, v: (x0 + l * u, w * (v - 0.5), 0), parent, loc, (roll_, pitch, rot), N, ok)
def stain_patch(kind, place, parent, loc=(0, 0, 0), rot=(0, 0, 0), N=16, ok=None):
    """A stain on any surface: place(u, v) -> (x, y, z), u along the run, v across it."""
    v = [place(i / N, j / N) for i in range(N + 1) for j in range(N + 1)]; c = [(i, j) for i in range(N) for j in range(N) if not ok or ok(i, j)]; q = lambda i, j: i * (N + 1) + j; o = mesh(v, [(q(i, j), q(i + 1, j), q(i + 1, j + 1), q(i, j + 1)) for i, j in c], _stain_mat(kind), parent, loc, rot); uv = o.data.uv_layers.new(name='UVMap')
    for n, l in enumerate(o.data.loops): uv.data[n].uv = (l.vertex_index // (N + 1) / N, l.vertex_index % (N + 1) / N)
    o.visible_shadow = False; o['stain'] = True; return tag(o, True)

# ---------------------------------------------------------------- shared stowage and plant
def lattice(a, b, w0, w1, parent, m, n=10, r=0.011, r2=0.006, up=(0, 0, 1), head=0.0):
    """Four-chord crane jib from a to b, square section w0 tapering to w1, laced on all four faces, a few laces bent or gone."""
    a, b = Vector(a), Vector(b); u = (b - a).normalized(); s_ = u.cross(Vector(up)).normalized(); t = s_.cross(u); P = []
    for i in range(n + 1): q = i / n; c = a.lerp(b, q); w = (w0 + (w1 - w0) * max(0, (q - 0.55) / 0.45)) / 2 * (1 if q > 0.10 else 0.55 + 4.5 * q); P.append([c + s_ * sx * w + t * sy * w for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for j in range(4): tube([tuple(p[j]) for p in P], r, m, parent)
    for j in range(4):
        k_ = (j + 1) % 4
        for i in range(n):
            if RNG.random() < 0.05: continue
            p, q = (P[i][j], P[i + 1][k_]) if (i + j) % 2 else (P[i][k_], P[i + 1][j]); mid = p.lerp(q, 0.5) + Vector((RNG.uniform(-1, 1), RNG.uniform(-1, 1), RNG.uniform(-1, 1))) * 0.006; tube([tuple(p), tuple(mid), tuple(q)], r2, m, parent); tube([tuple(P[i][j]), tuple(P[i][k_])], r2, m, parent)
    return P
def bottle(loc, r, h, parent, m, s=None, rot=(0, 0, 0), valve=True):
    """Gas cylinder: rounded shoulder, neck ring, brass valve, painted collar worn by handling."""
    s = s or M; g = root('gas'); g.parent = parent; g.location = loc; g.rotation_euler = [D(a) for a in rot]; tag(lathe([(r * 0.86, 0), (r, r * 0.10), (r, h - r * 1.5), (r * 0.93, h - r * 1.0), (r * 0.72, h - r * 0.5), (r * 0.42, h - r * 0.18), (r * 0.36, h), (0.001, h)], m, g, n=20), tint=RNG.uniform(0.35, 0.65)); torus(r * 1.005, 0.004, (0, 0, h * 0.30), s.steel, g, n=20, seg=5)
    if valve: cyl(r * 0.26, r * 0.8, (0, 0, h + r * 0.3), s.brass, g, n=10, bevel=0.002); cyl(r * 0.15, r * 0.6, (r * 0.3, 0, h + r * 0.35), s.brass, g, 'X', n=8, bevel=0); handwheel((0, 0, h + r * 0.85), r * 0.42, g, s.steel, spokes=3)
    return g
def handwheel(loc, R, parent, m, axis='Z', spokes=4, r=None, rot=0):
    """Valve wheel: thin rim, flat spokes, spindle."""
    g = root('hw'); g.parent = parent; g.location = loc; q = {'Z': (0, 0, rot), 'X': (0, 90, 0), 'Y': (90, 0, 0)}[axis]; g.rotation_euler = [D(a) for a in q]; torus(R, r or R * 0.11, (0, 0, 0), m, g, n=22, seg=6); many([((R * 1.9, R * 0.14, R * 0.10), (0, 0, 0), (0, 0, i * 180 / max(1, spokes // 2 if spokes % 2 == 0 else spokes))) for i in range(spokes // 2 if spokes % 2 == 0 else spokes)], m, g); cyl(R * 0.20, R * 0.7, (0, 0, -R * 0.2), m, g, n=8, bevel=0); return g
def bucket(loc, parent, m=None, r=0.062, h=0.11, s=None, fill=None):
    s = s or M; g = root('bkt'); g.parent = parent; g.location = loc; g.rotation_euler = (D(RNG.uniform(-5, 5)), D(RNG.uniform(-5, 5)), RNG.uniform(0, 6)); tag(lathe([(r * 0.72, 0.004), (r * 0.70, 0), (r * 0.98, h), (r * 1.04, h), (r * 1.03, h * 0.95), (r, h * 0.94)], m or s.steel, g, n=20, cap=False), True); tag(cyl(r * 0.72, 0.004, (0, 0, 0.006), m or s.steel, g, n=18, bevel=0), True); tag(cyl(r * 0.88, 0.004, (0, 0, h * 0.66), fill or s.gap, g, n=18, bevel=0), True); rod([(0, -r, h), (r * 0.9, -r * 0.6, h * 1.05), (r * 1.25, 0, h * 1.02), (r * 0.9, r * 0.6, h * 1.05), (0, r, h)], 0.004, s.steel, g); return g
def ticking(name='tick', base='#8C8371', stripe='#4A5560', n=34.0):
    """Striped mattress cloth, stained."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = fabric(name, base, 0.6, 0.15); g = rk._Nodes.__new__(rk._Nodes); g.m, g.t = m, m.node_tree; g.bsdf = g.t.nodes['Principled BSDF']; src = g.bsdf.inputs['Base Color'].links[0].from_socket; tc = g.new('TexCoord').outputs['Object']; y = g.new('SeparateXYZ', tc).outputs[1]; f = g.math('FRACT', g.math('MULTIPLY', y, n)); col = g.mix(g.math('MULTIPLY', g.math('LESS_THAN', f, 0.28), 0.75), src, srgb(stripe)); g.put(g.bsdf.inputs['Base Color'], col); return m
def mattress(loc, size, parent, rot=(0, 0, 0), m=None, bend=0.0, seed=0):
    """Thin stuffed mattress, quilted, sagging. bend: height of the hump in the middle when it is thrown over something."""
    g = root('mat'); g.parent = parent; g.location = loc; g.rotation_euler = [D(a) for a in rot]; L, W, H = size; N, K_ = 20, 12; v, f = [], []
    for side in (1, -1):
        for i in range(N + 1):
            for j in range(K_ + 1): a, b = i / N * 2 - 1, j / K_ * 2 - 1; e = (1 - abs(a) ** 8) * (1 - abs(b) ** 6); q = 0.5 + 0.5 * abs(math.cos(a * 2.5 * math.pi) * math.cos(b * 1.5 * math.pi)) ** 0.5; z = side * H / 2 * e * (0.72 + 0.28 * q) + bend * (1 - a * a) + 0.010 * mnoise.noise(Vector((a * 2, b * 2, seed))); v.append((a * L / 2, b * W / 2 * (1 + 0.03 * mnoise.noise(Vector((a * 3, seed, 0)))), z))
    o = (N + 1) * (K_ + 1); q = lambda i, j: i * (K_ + 1) + j
    for i in range(N):
        for j in range(K_): f += [(q(i, j), q(i + 1, j), q(i + 1, j + 1), q(i, j + 1)), (o + q(i, j), o + q(i, j + 1), o + q(i + 1, j + 1), o + q(i + 1, j))]
    return tag(mesh(v, f, m or ticking(), g), True)
def sack(loc, size, parent, m=None, rot=(0, 0, 0), ties=2, seed=None, s=None):
    """A household in a bedsheet: soft bundle, lumpy, corded."""
    s = s or M; seed = RNG.uniform(0, 90) if seed is None else seed; g = root('sack'); g.parent = parent; g.location = loc; g.rotation_euler = [D(a) for a in rot]; L, W, H = size; N, K_ = 18, 18; v, f = [], []
    for i in range(N + 1):
        t = i / N; e = math.sin(math.pi * min(0.985, max(0.015, t))) ** 0.45; pin = 1 - sum(0.16 * math.exp(-((t - (j + 1) / (ties + 1)) * 17) ** 2) for j in range(ties))
        for j in range(K_): a = 2 * math.pi * j / K_; c, sn = math.cos(a), math.sin(a); w = 1 + 0.20 * mnoise.noise(Vector((t * 3.4, c * 1.6 + seed, sn * 1.6))) + 0.09 * mnoise.noise(Vector((t * 10, c * 4 + seed, sn * 4))); v.append((L * (t - 0.5), W / 2 * math.copysign(abs(c) ** 0.8, c) * e * pin * w, max(-H * 0.42, H / 2 * math.copysign(abs(sn) ** 0.8, sn) * e * pin * w)))
    for i in range(N):
        for j in range(K_): a, b = i * K_ + j, i * K_ + (j + 1) % K_; f.append((a, b, b + K_, a + K_))
    f += [tuple(reversed(range(K_))), tuple(range(N * K_, (N + 1) * K_))]; tag(mesh(v, f, m or cloth('canvas'), g), True)
    for j in range(ties): o = tag(torus(W / 2 * 0.86, 0.006, (L * ((j + 1) / (ties + 1) - 0.5), 0, 0), s.rope, g, 'X', n=18, seg=5), True); o.scale = (H / W, 1, 1)
    return g
def case(size, loc, parent, m=None, rot=(0, 0, 0), s=None):
    """Battered suitcase lying flat: corner caps, straps, handle."""
    s = s or M; g = root('case'); g.parent = parent; g.location = loc; g.rotation_euler = [D(a) for a in rot]; x, y, z = size; m = m or s.leather; dent(tag(box(size, (0, 0, z / 2), m, g, bevel=0.008), True), 0.006, 6); tag(many([((0.012, y * 1.02, z * 1.03), (sd * x * 0.27, 0, z / 2), (0, 0, 0)) for sd in (-1, 1)] + [((0.022, 0.022, z * 1.04), (sx * (x / 2 - 0.008), sy * (y / 2 - 0.008), z / 2), (0, 0, 0)) for sx in (-1, 1) for sy in (-1, 1)], cloth('leather'), g, bevel=0.002), True); rod([(-0.03, -y / 2, z * 0.5), (-0.025, -y / 2 - 0.022, z * 0.5), (0.025, -y / 2 - 0.022, z * 0.5), (0.03, -y / 2, z * 0.5)], 0.005, cloth('leather'), g); return g
def slatbox(size, loc, parent, rot=0, m=None, s=None):
    """Fish crate of thin boards with gaps between them."""
    s = s or M; g = root('sbx'); g.parent = parent; g.location = loc; g.rotation_euler = (0, 0, D(rot)); x, y, z = size; m = m or s.wood; n = 3; it = []
    for sd in (-1, 1):
        for i in range(n): h_ = z / n; it += [((x, 0.009, h_ * 0.80), (0, sd * y / 2, h_ * (i + 0.5)), (RNG.uniform(-2, 2), RNG.uniform(-1, 1), 0)), ((0.009, y, h_ * 0.80), (sd * x / 2, 0, h_ * (i + 0.5)), (0, RNG.uniform(-2, 2), 0))]
        it += [((0.020, 0.020, z), (sd * (x / 2 - 0.012), q * (y / 2 - 0.012), z / 2), (0, 0, 0)) for q in (-1, 1)]
    it += [((x, y / 4 * 0.86, 0.008), (0, -y / 2 + y * (i + 0.5) / 4, 0.01), (0, 0, 0)) for i in range(4)]; tag(many(it, m, g, bevel=0.002), True, RNG.uniform(0.35, 0.62)); return g
def lantern(loc, parent, s=None, lit=True, r=0.030):
    """Hurricane lamp. Small, weak, warm."""
    s = s or M; g = root('lant'); g.parent = parent; g.location = loc; lathe([(r, 0), (r * 1.1, r * 0.3), (r, r * 0.9), (r * 0.5, r * 1.1)], s.brass, g, n=16); tag(ball(r * 0.80, (0, 0, r * 1.9), simple('g_flame', '#D9A860', rough=0.3, emit=1.6, spec=0.6) if lit else s.glass, g, scale=(1, 1, 1.15), n=14), True); lathe([(r * 0.8, r * 2.7), (r * 0.9, r * 2.9), (r * 0.5, r * 3.3), (0.001, r * 3.4)], s.brass, g, n=14); [rod([(0, sd * r, r * 0.6), (0, sd * r * 1.2, r * 1.9), (0, sd * r * 0.8, r * 3.0)], 0.003, s.steel, g) for sd in (-1, 1)]; rod([(0, -r * 0.7, r * 3.1), (0, -r * 0.5, r * 4.3), (0, r * 0.5, r * 4.3), (0, r * 0.7, r * 3.1)], 0.003, s.steel, g); return g
def studs(pts, m, parent, r=0.009):
    """Rivet heads on a curved skin, merged: small domes that need no orientation."""
    v, f = [], []; ring = [(math.cos(D(60 * i)), math.sin(D(60 * i))) for i in range(6)]
    for p in pts:
        b = len(v); P = Vector(p); v += [P + Vector((0, 0, r))] + [P + Vector((c * r * 0.82, s_ * r * 0.82, r * 0.57)) for c, s_ in ring] + [P + Vector((c * r * 0.82, s_ * r * 0.82, -r * 0.57)) for c, s_ in ring] + [P - Vector((0, 0, r))]
        f += [(b, b + 1 + i, b + 1 + (i + 1) % 6) for i in range(6)] + [(b + 1 + i, b + 7 + i, b + 7 + (i + 1) % 6, b + 1 + (i + 1) % 6) for i in range(6)] + [(b + 13, b + 7 + (i + 1) % 6, b + 7 + i) for i in range(6)]
    return mesh(v, f, m, parent)
def pane(loc, w, h_, parent, rot=(0, 0, 0), frame=None, shut=None, s=None, bar=False, t=0.014):
    """Window lying in its local XY plane (x = up, y = across, z = outward): dark glass in a thin frame, or a plate shutter with a vision slit."""
    s = s or M; g = root('pane'); g.parent = parent; g.location = loc; g.rotation_euler = [D(a) for a in rot]; fm = frame or s.dark; box((h_, w, 0.008), (0, 0, 0.001), s.gap, g, bevel=0)
    if shut: plate((h_ * 1.02, w * 1.02, 0.012), (0, 0, 0.010), shut, g, rivets=0.05, amp=0.005, tint=RNG.uniform(0.4, 0.6)); box((h_ * 0.16, w * 0.66, 0.005), (h_ * 0.12, 0, 0.018), s.gap, g, bevel=0)
    else: box((h_ * 0.97, w * 0.97, 0.006), (0, 0, 0.005), s.glass, g, bevel=0)
    many([((h_ + t * 2, t, 0.020), (0, sd * (w / 2 + t / 2), 0.008), (0, 0, 0)) for sd in (-1, 1)] + [((t, w, 0.020), (sd * (h_ / 2 + t / 2), 0, 0.008), (0, 0, 0)) for sd in (-1, 1)] + ([((h_, t * 0.7, 0.018), (0, 0, 0.008), (0, 0, 0))] if bar else []), fm, g, bevel=0.002); return g
def lash(pts, parent, r=0.006, m=None, s=None): s = s or M; return tag(hose(pts, r, m or s.rope, parent, 4), True)

# ---------------------------------------------------------------- people
def fabric(name, hex_, grime=0.55, fade=0.18, rough=0.96, skin=False):
    """Worn cloth or weathered skin: no dust layer, so a face or a coat keeps its own colour from above."""
    if name in bpy.data.materials: return bpy.data.materials[name]
    g = rk._Nodes(name); base = srgb(hex_); tc = g.new('TexCoord').outputs['Object']; geo = g.new('NewGeometry'); sep = g.new('SeparateColor', g.new('ObjectInfo').outputs['Color']); P = g.new('VectorMath', tc, g.new('CombineXYZ', *[g.math('MULTIPLY', sep.outputs[1], f) for f in (37.0, 71.0, 53.0)]).outputs[0], operation='ADD').outputs[0]
    n1, n2 = g.noise(P, 9, 5, 0.6), g.noise(P, 34, 5, 0.7); up = g.ramp(g.new('SeparateXYZ', geo.outputs['Normal']).outputs[2], 0.1, 0.95); ao = g.new('AmbientOcclusion', samples=6); ao.inputs['Distance'].default_value = 0.07
    t = g.math('MULTIPLY', g.ramp(n1, 0.3, 0.7, 0.72, 1.18), g.ramp(sep.outputs[0], 0, 1, 0.6, 1.4)); col = g.mix(1.0, base, g.new('CombineColor', t, t, t).outputs[0], 'MULTIPLY'); col = g.mix(g.math('MULTIPLY', g.math('MULTIPLY', up, g.ramp(n2, 0.35, 0.65)), fade), col, srgb('#8F8470'))
    col = g.mix(g.math('MULTIPLY', g.ramp(ao.outputs['AO'], 0.95, 0.35), grime + 0.25, True), col, srgb('#140F0C') if not skin else srgb('#2A140C')); col = g.mix(g.math('MULTIPLY', g.ramp(n1, 0.55, 0.75), grime * 0.5), col, srgb('#2A221A')); g.put(g.bsdf.inputs['Base Color'], col); g.bsdf.inputs['Roughness'].default_value = 0.6 if skin else rough; g.bsdf.inputs['Specular IOR Level'].default_value = 0.3 if skin else 0.12
    if not skin: b = g.new('Bump'); b.inputs['Strength'].default_value = 0.45; b.inputs['Distance'].default_value = 0.02; g.put(b.inputs['Height'], g.math('ADD', g.math('MULTIPLY', n1, 1.4), g.math('MULTIPLY', n2, 0.35))); g.put(g.bsdf.inputs['Normal'], b.outputs[0])
    return g.m
SKIN = ['#8F634A', '#704A35', '#A17660', '#553A2B']
CLOTH = dict(blue='#454E56', brown='#54402F', ochre='#75623F', brick='#6C4036', green='#4B5543', grey='#5E5F5C', bone='#8E8572', black='#24262A', yellow='#957A36', plum='#4C3A43', canvas='#77705A', leather='#46301F', navy='#2B3540')
def cloth(n): return fabric('cl_' + n, CLOTH[n])
def skin(i): return fabric(f'sk_{i % 4}', SKIN[i % 4], 0.35, 0.05, skin=True)
def shell(sections, m, parent, n=16, wr=0.006, seed=0, power=2.3):
    """Body form from rings: (z, centre x, half depth, half width), with a little cloth wrinkle."""
    v, f = [], []; e = 2 / power
    for z, cx, d, w in sections:
        for j in range(n): a = 2 * math.pi * j / n; c, s_ = math.cos(a), math.sin(a); q = 1 + wr / max(d, 0.01) * mnoise.noise(Vector((c * 2.5, s_ * 2.5, z * 22 + seed))); v.append((cx + d * q * math.copysign(abs(c) ** e, c), w * q * math.copysign(abs(s_) ** e, s_), z))
    for i in range(len(sections) - 1):
        for j in range(n): a, b = i * n + j, i * n + (j + 1) % n; f.append((a, b, b + n, a + n))
    f += [tuple(reversed(range(n))), tuple(range((len(sections) - 1) * n, len(sections) * n))]; return tag(mesh(v, f, m, parent), True)
def limb(pts, r0, r1, m, parent, n=5):
    c = tag(hose(pts, 1.0, m, parent, n), True); c.data.bevel_depth = 1.0; P = c.data.splines[0].points; [setattr(p, 'radius', r0 + (r1 - r0) * i / (len(P) - 1)) for i, p in enumerate(P)]; return c
def human(loc, parent, coat='canvas', hat=('helmet', 'leather'), rot=0, pose='hatch', sk=0, scale=1.0, lean=0, legs='brown', hair='black', s=None, hold=None, look_=0):
    """A person at true scale (2 m of world per unit): shoulders 0.24 across, head 0.12 tall. Origin at the hips, facing +X.
    pose: hatch (hands on the coaming), lap, knees (hugging them), hold (arms round `hold`, a callable drawing something at the chest), wave, oars (hands forward on a wheel).
    hat: (kind, cloth or None). kinds: helmet, cap, wool, brim, shawl, hood, hair, bun."""
    s = s or M; mc = cloth(coat) if isinstance(coat, str) else coat; g = root('fig'); g.parent = parent; g.location = loc; g.rotation_euler = (0, D(lean), D(rot)); g.scale = (scale,) * 3; ms = skin(sk); q = RNG.uniform(0, 50)
    shell([(-0.03, 0, 0.070, 0.088), (0.05, 0.0, 0.072, 0.088), (0.12, 0.006, 0.072, 0.098), (0.175, 0.002, 0.064, 0.116), (0.205, -0.004, 0.052, 0.108), (0.228, -0.004, 0.036, 0.062), (0.245, 0.0, 0.030, 0.036)], mc, g, seed=q); tag(lathe([(0.030, 0), (0.042, 0.006), (0.040, 0.026), (0.030, 0.030)], cloth('grey') if coat != 'grey' else cloth('brown'), g, (0.004, 0, 0.226), n=14), True)
    tag(many([((0.018, 0.006, 0.20), (0.066, 0, 0.10), (0, 4, 0))], s.leather if not isinstance(coat, str) else cloth('leather'), g), True)
    H = root('head'); H.parent = g; H.location = (0.012, 0, 0.262); H.rotation_euler = (0, D(8), D(look_)); tag(cyl(0.026, 0.05, (-0.004, 0, 0.0), ms, H, n=12), True); t = lambda o: tag(o, True)
    t(ball(0.050, (0.002, 0, 0.056), ms, H, scale=(1.08, 0.88, 1.16), n=18)); t(ball(0.034, (0.024, 0, 0.022), ms, H, scale=(0.98, 0.86, 0.85), n=14)); t(box((0.020, 0.013, 0.026), (0.060, 0, 0.042), ms, H, rot=(0, -20, 0), bevel=0.005, taper=(0.6, 0.6))); t(many([((0.010, 0.030, 0.008), (0.052, sd * 0.020, 0.062), (0, 0, sd * 8)) for sd in (-1, 1)], ms, H, bevel=0.003)); t(many([((0.007, 0.013, 0.007), (0.0545, sd * 0.019, 0.0535), (0, 0, sd * 14)) for sd in (-1, 1)] + [((0.006, 0.020, 0.004), (0.0555, 0, 0.018), (0, 0, 0))], cloth('black'), H)); [t(ball(0.013, (-0.004, sd * 0.044, 0.048), ms, H, scale=(0.9, 0.5, 1.3), n=8)) for sd in (-1, 1)]
    kind, hc = hat; hm = cloth(hc or 'black'); hr = fabric('hair_' + hair, dict(black='#1C1714', grey='#77736B', brown='#3A281B', white='#A39E94', fair='#6E5636')[hair])
    if kind == 'helmet':
        t(ball(0.058, (-0.004, 0, 0.066), hm, H, scale=(1.10, 0.97, 1.02), cut=4, n=20, rot=(0, -10, 0))); [t(torus(0.0590, 0.0045, (-0.004, sd * 0.024, 0.066), hm, H, 'Y', n=26, seg=5, rot=(sd * -8, -10, 0))) for sd in (-1, 0, 1)]; t(many([((0.034, 0.012, 0.054), (-0.008, sd * 0.050, 0.044), (0, 0, 0)) for sd in (-1, 1)], hm, H, bevel=0.006))
        t(torus(0.0575, 0.005, (-0.002, 0, 0.078), s.ink, H, n=22, seg=5, rot=(0, -16, 0))); [t(cyl(0.017, 0.014, (0.052, sd * 0.019, 0.092), s.dark, H, 'X', n=12, rot=(0, -14, sd * 14))) for sd in (-1, 1)]; [t(cyl(0.0125, 0.004, (0.060, sd * 0.020, 0.094), s.glass, H, 'X', n=10, rot=(0, -14, sd * 14), bevel=0)) for sd in (-1, 1)]
    elif kind == 'cap': t(ball(0.061, (-0.004, 0, 0.066), hm, H, scale=(1.12, 1.0, 0.98), cut=8, n=18)); t(cyl(0.066, 0.012, (-0.006, 0, 0.100), hm, H, rot=(0, 6, 0), n=20, bevel=0.005)); t(box((0.046, 0.072, 0.007), (0.062, 0, 0.070), hm, H, rot=(0, 10, 0), bevel=0.003)); t(ball(0.050, (-0.012, 0, 0.048), hr, H, scale=(0.98, 0.95, 0.9), n=14))
    elif kind == 'wool': t(ball(0.056, (-0.004, 0, 0.062), hm, H, scale=(1.08, 0.98, 1.12), cut=6, n=18)); t(torus(0.053, 0.008, (-0.003, 0, 0.066), hm, H, n=20, seg=6, rot=(0, -8, 0)))
    elif kind == 'brim': t(lathe([(0.098, 0.0), (0.095, 0.006), (0.056, 0.010), (0.052, 0.040), (0.040, 0.050), (0.001, 0.046)], hm, H, (-0.004, 0, 0.070), n=22, rot=(3, -6, 0))); t(torus(0.055, 0.004, (-0.004, 0, 0.084), cloth('black'), H, n=20, seg=5, rot=(3, -6, 0)))
    elif kind in ('shawl', 'hood'): t(ball(0.061, (-0.010, 0, 0.058), hm, H, scale=(1.02, 0.96, 1.10), cut=-60, n=20)); t(torus(0.044, 0.011, (0.030, 0, 0.050), hm, H, 'X', n=20, seg=7, rot=(0, -8, 0))).scale = (1.18, 1, 1); t(ball(0.085, (-0.012, 0, -0.030), hm, H, scale=(0.95, 1.12, 0.55), cut=-40, n=18))
    if kind in ('hair', 'bun'): t(ball(0.055, (-0.006, 0, 0.060), hr, H, scale=(1.04, 0.95, 1.10), cut=12, n=18, rot=(0, -22, 0))); t(ball(0.050, (-0.016, 0, 0.044), hr, H, scale=(0.9, 1.0, 1.05), n=14))
    if kind == 'bun': t(ball(0.026, (-0.058, 0, 0.074), hr, H, n=12))
    A = dict(hatch=((0.055, 0.150, 0.095), (0.125, 0.105, 0.085)), lap=((0.035, 0.140, 0.085), (0.130, 0.040, 0.045)), knees=((0.09, 0.145, 0.105), (0.205, 0.035, 0.075)), hold=((0.06, 0.145, 0.085), (0.130, 0.030, 0.110)), wave=((0.03, 0.165, 0.18), (0.06, 0.185, 0.30)), oars=((0.07, 0.150, 0.10), (0.185, 0.090, 0.125)))[pose]
    for sd in (-1, 1):
        e, hnd = A if not (pose == 'wave' and sd < 0) else ((0.035, 0.140, 0.085), (0.130, 0.040, 0.045)); limb([(-0.004, sd * 0.098, 0.190), (e[0] * 0.5, sd * (e[1] + 0.098) / 2, (0.19 + e[2]) / 2 + 0.01), (e[0], sd * e[1], e[2]), hnd[:1] + (sd * hnd[1],) + hnd[2:]], 0.034, 0.020, mc, g); t(ball(0.0375, (-0.004, sd * 0.094, 0.187), mc, g, scale=(1.05, 1.0, 1.0), n=12)); t(ball(0.020, (hnd[0] + 0.010, sd * hnd[1], hnd[2]), ms, g, scale=(1.2, 0.8, 0.7), n=10))
    if pose != 'hatch' and legs:
        ml = cloth(legs)
        for sd in (-1, 1):
            k_ = (0.185, sd * (0.055 + RNG.uniform(0, 0.02)), 0.055 if pose != 'knees' else 0.135); ft = (0.215 + RNG.uniform(-0.03, 0.03), sd * 0.055, -0.155) if pose != 'knees' else (0.235, sd * 0.05, 0.0); limb([(0.0, sd * 0.045, 0.02), (k_[0] * 0.55, (0.045 * sd + k_[1]) / 2, (0.03 + k_[2]) / 2 + 0.01), k_, ((k_[0] + ft[0]) / 2 + 0.008, ft[1], (k_[2] + ft[2]) / 2), ft], 0.047, 0.026, ml, g, 4); t(box((0.085, 0.040, 0.034), (ft[0] + 0.022, ft[1], ft[2] - 0.004), cloth('leather'), g, bevel=0.010))
    if hold: hold(g)
    return g
def port(x, y, z, r, m, parent, s=None, rot=0, open_=False):
    """Crew hatch: thin ring, hinged lid with a grab handle, periscope block."""
    s = s or M; g = root('port'); g.parent = parent; g.location = (x, y, z); g.rotation_euler = (0, 0, D(rot)); lathe([(r * 0.92, 0), (r * 1.12, 0), (r * 1.10, 0.030), (r * 0.96, 0.034), (r * 0.94, 0.0)], s.dark, g, n=30); bolts([(r * 1.04 * math.cos(D(a)), r * 1.04 * math.sin(D(a)), 0.036) for a in range(0, 360, 30)], s.steel, g, r=0.007, h=0.008, n=6)
    if open_: cyl(r * 0.93, 0.01, (0, 0, 0.004), s.gap, g, bevel=0); L = cyl(r, 0.022, (-r * 1.45, 0, r * 0.82), m, g, rot=(0, -68, 0), n=28, bevel=0.006); tag(L, tint=0.4)
    else: lathe([(r * 0.95, 0.028), (r * 0.95, 0.044), (r * 0.82, 0.052), (0.001, 0.058)], m, g, n=28); rod([(-r * 0.3, -r * 0.35, 0.05), (-r * 0.3, -r * 0.35, 0.082), (-r * 0.3, r * 0.35, 0.082), (-r * 0.3, r * 0.35, 0.05)], 0.006, s.steel, g)
    many([((0.05, 0.05, 0.026), (-r * 1.14, sd * r * 0.4, 0.028), (0, 0, 0)) for sd in (-1, 1)], s.steel, g, bevel=0.005); return g
def periscope(x, y, z, parent, rot=0, s=None): s = s or M; g = root('pe'); g.parent = parent; g.location = (x, y, z); g.rotation_euler = (0, 0, D(rot)); box((0.055, 0.085, 0.05), (0, 0, 0.025), s.dark, g, bevel=0.008, taper=(0.7, 0.92)); box((0.012, 0.064, 0.026), (0.024, 0, 0.032), s.glass, g, rot=(0, -12, 0), bevel=0.002); return g
def exhaust(pts, r, parent, s=None): s = s or M; hose(pts, r, s.oxide, parent, 6); p, q = Vector(pts[-1]), Vector(pts[-2]); u = (p - q).normalized(); o = cyl(r * 0.82, 0.01, tuple(p + u * 0.002), s.gap, parent, bevel=0, n=14); o.rotation_euler = u.to_track_quat('Z', 'Y').to_euler(); return tuple(p)
def person(loc, parent, coat=None, head=None, rot=0, s=None, lean=0, hood=False, sk=0):
    """Crew standing in a hatch at true scale, padded helmet, goggles pushed up, face showing."""
    return human((loc[0], loc[1], loc[2]), parent, coat or 'canvas', ('hood', 'leather') if hood else ('helmet', 'leather'), rot, 'hatch', sk, 1.0, lean, s=s or M)
def whip(loc, h, parent, s=None, lean=-9): s = s or M; x, y, z = loc; l = math.sin(D(lean)) * h; cyl(0.022, 0.05, (x, y, z + 0.02), s.dark, parent, n=12); rod([(x, y, z), (x + l * 0.3, y, z + h * 0.5), (x + l, y, z + h)], 0.0055, s.steel, parent)
def barrel(parts_, parent, loc, s=None):
    """Gun tube as a list of (material name, [(radius, x)...]) sections along +X from loc."""
    s = s or T
    for name, prof in parts_: lathe(prof, getattr(s, name), parent, loc, 'X', n=28)
