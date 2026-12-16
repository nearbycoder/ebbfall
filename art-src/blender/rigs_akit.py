"""Extra parts for the light rigs (kestrel, sandpiper, petrel, anvil): sprung tube frames, rag binding, cut sheet, lashings, shells, earth.

Everything follows the gritkit scale rule: one unit is two metres of real machine. Frame tube is 0.013-0.020 in radius, sheet 0.010-0.020 thick.
"""
from gritkit import *
import grit

def cloth(name, target, scale=1.6, **kw):
    """Faded, oil-stained cloth or doped fabric: no rust, deep wrinkles."""
    c = dict(fail=0.0, rust=0.0, soot=0.55, salt=0.0, rough=1.0, dent=0.7, scale=scale, fade=0.5); c.update(kw); return grit.paint(name, target, **c)
def doped(n='red', **kw): return cloth('g_doped_' + n, dict(red='#703A2C', cream='#948B76', teal='#4A5D57', dark='#3B3A35')[n], scale=1.1, **kw)

def loosen(g):
    """Mark every part of a group as something a fire or a blast carries off."""
    for o in g.children_recursive: o['loose'] = True
    return g
def frame_(pts, r, m, parent, n=0):
    """Structural tube (survives the fire). n > 0 bends it smoothly through the points."""
    return tube(smooth(pts, n) if n else pts, r, m, parent)
def joints(pts, r, parent, m=None):
    """Lumpy weld beads where tubes meet."""
    for p in pts: o = ball(r, p, m or M.oxide, parent, scale=(RNG.uniform(0.9, 1.2), RNG.uniform(0.9, 1.2), RNG.uniform(0.8, 1.1)), n=8); o.rotation_euler = (RNG.random() * 3, RNG.random() * 3, 0)
def ragged(pts, r, parent, m=None, n=8, tail=True):
    """Rag binding wound round a bar: overlapping turns, a loose end hanging off."""
    p = smooth(pts, n); P = [Vector(p[0])]
    for a, b in zip(p, p[1:]):
        a, b = Vector(a), Vector(b); k_ = max(1, int((b - a).length / 0.011)); P += [a.lerp(b, (i + 1) / k_) for i in range(k_)]
    c = tag(tube([tuple(q + Vector([RNG.uniform(-1, 1) * r * 0.05 for _ in range(3)])) for q in P], r, m or M.canvas, parent), True)
    for i, q in enumerate(c.data.splines[0].points): q.radius = 0.86 + 0.22 * ((i % 4) / 3) + RNG.uniform(-0.04, 0.05)
    if tail: e = P[-1]; strip(tuple(e), RNG.uniform(0.06, 0.12), r * 1.3, parent, m or M.canvas, aim=RNG.uniform(120, 240), drop=0.7)
    return c
def spring(a, b, R, parent, r=0.0065, turns=8, m=None, s=None):
    """Coil-over damper between two points."""
    s = s or M; a, b = Vector(a), Vector(b); d = b - a; q = d.to_track_quat('Z', 'Y'); N = turns * 12; pts = []
    for i in range(N + 1): t = i / N; w = 2 * math.pi * turns * t; pts.append(tuple(a + d * (0.18 + 0.66 * t) + q @ Vector((R * math.cos(w), R * math.sin(w), 0))))
    tube(pts, r, m or s.oxide, parent); tube([tuple(a), tuple(b)], R * 0.42, s.dark, parent); tube([tuple(a + d * 0.5), tuple(b)], R * 0.60, s.steel, parent)
def strip(loc, L, W, parent, m, aim=180, drop=0.25, seed=None, wave=1.0, n=16, rip=0.35):
    """A torn strip of cloth streaming from a point. aim: heading of the free end. drop: how far it sags, as a share of its length."""
    sd = RNG.random() * 90 if seed is None else seed; c, s = math.cos(D(aim)), math.sin(D(aim)); v, f = [], []; J = 4
    for i in range(n + 1):
        t = i / n; side = wave * L * 0.10 * math.sin(t * 8 + sd) * t; z = -drop * L * t ** 1.5 + 0.03 * L * math.sin(t * 11 + sd * 2)
        for j in range(J + 1):
            q = j / J * 2 - 1; edge = 1 - rip * abs(mnoise.noise(Vector((t * 9, q * 2, sd)))) * t; tear = rip * L * 1.1 * max(0, t - 0.6) * 2.5 * mnoise.noise(Vector((q * 2.3, sd, 2))); x = L * t + tear; u = side + 0.18 * W * q * math.sin(t * 9 + sd)
            v.append((c * x - s * u, s * x + c * u, z + q * W / 2 * edge))
    for i in range(n):
        for j in range(J): a = i * (J + 1) + j; f.append((a, a + J + 1, a + J + 2, a + 1))
    o = mesh(v, f, m, parent, loc); o.modifiers.new('s', 'SOLIDIFY').thickness = 0.005; return tag(o, True)
def signal(loc, h, parent, m, L=0.36, W=0.10, at=0.80, lean=-10, s=None, seed=3, aim=176):
    """Whip aerial with a torn signal cloth knotted on."""
    s = s or M; x, y, z = loc; l = math.sin(D(lean)) * h; cyl(0.022, 0.05, (x, y, z + 0.02), s.dark, parent, n=12); P = [(x, y, z), (x + l * 0.3, y, z + h * 0.5), (x + l * at, y, z + h * at), (x + l * 1.05, y, z + h)]; rod(smooth(P, 5), 0.0055, s.steel, parent); q = P[2]
    tag(cyl(0.011, W * 1.1, q, m, parent, n=8), True); return strip(q, L, W, parent, m, aim=aim, drop=0.22, seed=seed)

def sheet(outline, th, loc, m, parent, rot=(0, 0, 0), amp=0.008, axis='Z', tint=None, rivets=0, cuts=3, s=None, seed=None):
    """Plate cut to any outline, buckled. rivets: spacing along the rim."""
    g = root('sheet'); g.parent = parent; g.location = loc; g.rotation_euler = [D(a) for a in rot]; a = sum(outline[i][0] * outline[(i + 1) % len(outline)][1] - outline[(i + 1) % len(outline)][0] * outline[i][1] for i in range(len(outline))); pts = list(outline) if a > 0 else list(outline)[::-1]
    o = prism(pts, th, (0, 0, 0), m, g, bevel=0, axis=axis); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bm.to_mesh(o.data); bm.free(); dent(o, amp, 2.6, cuts, RNG.random() * 50 if seed is None else seed); tag(o, tint=RNG.uniform(0.36, 0.64) if tint is None else tint); bm_fix(o)
    if rivets:
        cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts); q = []
        for i in range(len(pts)):
            A, B = Vector(pts[i]), Vector(pts[(i + 1) % len(pts)]); n = max(1, round((B - A).length / rivets)); nr = Vector((A.y - B.y, B.x - A.x)).normalized() * 0.026
            for j in range(n): u = A.lerp(B, (j + 0.5) / n) + nr; q.append((u.x, u.y))
        z = th / 2 + 0.003; bolts([(x, y, z) for x, y in q] if axis == 'Z' else [(x, sg * z, y) for x, y in q for sg in (-1, 1)], s or m, g, r=BOLT, h=0.012, axis='Z' if axis == 'Z' else 'Y', n=6)
    return g
def guard(x, y, z, r, w, a0, a1, m, parent, tint=None, stays=True, side=1, amp=0.012):
    """Rolled-sheet mudguard over a wheel. Angles in degrees from the front horizontal (0) over the top (90)."""
    o = lathe([(r, -w / 2), (r + 0.012, -w / 2), (r + 0.012, w / 2), (r, w / 2)], m, parent, (x, y, z), 'Y', n=10, closed=True, a0=-a1, a1=-a0); dent(o, amp, 3, 2, RNG.random() * 9); tag(o, tint=RNG.uniform(0.36, 0.62) if tint is None else tint)
    if stays:
        for a in (a0 + 12, a1 - 12): q = (x + (r + 0.004) * math.cos(D(a)), y - side * w * 0.5, z + (r + 0.004) * math.sin(D(a))); rod([q, (x + r * 0.4 * math.cos(D(a)), y - side * (w * 0.5 + 0.07), z + r * 0.35 * math.sin(D(a)))], 0.007, M.steel, parent)
    return o
def lash(pts, parent, r=0.006, m=None, n=6, s=None): return tag(hose(pts, r, m or (s or M).rope, parent, n), True)
def over(a, b, h, parent, r=0.006, m=None, s=None):
    """Lashing thrown over a load: up, across at height h, down, pulled tight."""
    a, b = Vector(a), Vector(b); up = Vector((0, 0, h)); return lash([tuple(a), tuple(a.lerp(b, 0.10) + up * 0.82), tuple(a.lerp(b, 0.5) + up * 1.02), tuple(a.lerp(b, 0.90) + up * 0.82), tuple(b)], parent, r, m, 5, s)
def shell(loc, rot, r, L, parent, body=None, nose=None, s=None, fins=False, band=None):
    """Mortar bomb or rocket lying along +X, base at the origin."""
    s = s or M; g = root('shell'); g.parent = parent; g.location = loc; g.rotation_euler = [D(a) for a in rot]; body = body or s.tarp
    if fins: lathe([(r * 0.35, 0), (r * 0.42, L * 0.16), (r * 0.95, L * 0.30), (r, L * 0.36), (r, L * 0.74)], body, g, axis='X', n=18); many([((L * 0.15, 0.006, r * 2.1), (L * 0.08, 0, 0), (a, 0, 0)) for a in (0, 45, 90, 135)], s.dark, g)
    else: lathe([(r * 0.82, 0), (r, L * 0.03), (r, L * 0.70)], body, g, axis='X', n=18)
    if band: lathe([(r * 1.02, L * 0.60), (r * 1.02, L * 0.65)], band, g, axis='X', n=18, cap=False)
    lathe([(r, L * 0.70 if not fins else L * 0.74), (r * 0.90, L * 0.82), (r * 0.55, L * 0.93), (r * 0.30, L * 0.96), (r * 0.24, L)], nose or s.oxide, g, axis='X', n=18); return loosen(g)
def sector(loc, R, a0, a1, parent, m=None, w=0.018, s=None, teeth=2.6):
    """Toothed elevating arc in the XZ plane. Angles from +X upward."""
    s = s or T; m = m or s.steel; lathe([(R - 0.030, -w / 2), (R, -w / 2), (R, w / 2), (R - 0.030, w / 2)], m, parent, loc, 'Y', n=24, closed=True, a0=-a1, a1=-a0); x, y, z = loc; n = int((a1 - a0) / teeth); many([((0.014, w, 0.008), (x + (R + 0.004) * math.cos(D(a0 + i * teeth)), y, z + (R + 0.004) * math.sin(D(a0 + i * teeth))), (0, -(a0 + i * teeth), 0)) for i in range(n + 1)], m, parent)
def handwheel(loc, R, parent, axis='Y', s=None, rot=(0, 0, 0)):
    s = s or T; g = root('hw'); g.parent = parent; g.location = loc; g.rotation_euler = [D(a) for a in rot]; torus(R, 0.006, (0, 0, 0), s.steel, g, axis, n=20, seg=6)
    for a in (0, 60, 120): R_ = Matrix.Rotation(D(a), 3, axis); many([((R * 2, 0.006, 0.010) if axis != 'X' else (0.010, R * 2, 0.006), (0, 0, 0), R_)], s.steel, g)
    cyl(0.012, 0.05, (0, 0, 0), s.dark, g, axis, n=8); return g
def earth(): return grit.paint('g_earth', '#7C6B50', fail=0, rust=0, soot=0.45, salt=0.25, rough=1.0, dent=0.8, scale=3.0, fade=0.10)
def berm(loc, W, L, h, parent, seed=1, rot=0):
    """Low bank of broken ground heaped behind a blade at the origin, running out toward -X with ragged ends. W along Y."""
    v, f = [], []; A, B = 40, 18
    for i in range(A + 1):
        y = (i / A * 2 - 1); end = max(0, 1 - abs(y) ** 3)
        for j in range(B + 1):
            t = j / B; prof = min(1, (1 - t) * 9) * t ** 1.3; p = Vector((t * 3.2, y * 4.0, seed)); lump = 1 + 0.75 * mnoise.noise(p * 1.1) + 0.45 * mnoise.noise(p * 2.9); reach = 1 + 0.35 * mnoise.noise(Vector((y * 2.6, seed * 3, 0))); v.append((-(1 - t) * L * reach * (0.45 + 0.55 * end), y * W / 2, max(0.0, h * prof * end * lump) if 0 < i < A and j > 0 else 0))
    for i in range(A):
        for j in range(B): a = i * (B + 1) + j; f.append((a, a + B + 1, a + B + 2, a + 1))
    o = mesh(v, f, earth(), parent, loc, (0, 0, rot)); bm_fix(o); return tag(o, True)
def mound(loc, R, h, parent, m=None, seed=1, sx=1.0, hole=0.35):
    """Ring of earth pushed up round something driven into the ground."""
    m = m or earth(); v, f = [], []; A, B = 26, 7
    for i in range(A):
        a = 2 * math.pi * i / A
        for j in range(B): t = j / (B - 1); q = hole + (1 - hole) * t; hh = h * math.sin(math.pi * min(1, (t * 0.92 + 0.22))) ** 1.2; nz = mnoise.noise(Vector((math.cos(a) * 2.2, math.sin(a) * 2.2, seed + t * 1.7))); rr = R * q * (1 + 0.22 * nz * t); v.append((rr * math.cos(a) * sx, rr * math.sin(a), max(0.0, hh * (1 + 0.9 * nz)) if t < 1 else 0))
    for i in range(A):
        for j in range(B - 1): a, b = i * B + j, ((i + 1) % A) * B + j; f.append((a, a + 1, b + 1, b))
    o = mesh(v, f, m, parent, loc); bm_fix(o); return tag(o, True)
def legs(loc, parent, m, reach=0.24, spread=0.09, drop=0.0, rot=0, s=None, boot=None):
    """Seated thighs and shins for crew in the open."""
    s = s or M; x, y, z = loc; g = root('legs'); g.parent = parent; g.location = loc; g.rotation_euler = (0, 0, D(rot))
    for sd in (-1, 1): tag(tube(smooth([(0, sd * 0.05, 0.02), (reach * 0.55, sd * spread, 0.075 - drop * 0.3), (reach * 0.95, sd * spread, 0.02 - drop), (reach * 1.12, sd * spread * 0.9, -0.15 - drop)], 5), 0.036, m, g), True); tag(box((0.12, 0.05, 0.05), (reach * 1.18, sd * spread * 0.9, -0.19 - drop), boot or s.leather, g, bevel=0.012), True)
    return g
def bare():
    """Gun barrels and slides: worn bright where hands and heat have been, so weapons read against the paint."""
    return grit.paint('g_bare', '#7F7F7A', fail=0.25, rust=0.45, soot=0.42, salt=0, rough=0.42, metal=0.45, dent=0.1, scale=2)
def mortar(): return grit.paint('g_mortar', '#676B64', fail=0.62, rust=0.7, soot=0.45, salt=0, rough=0.6, metal=0.25, dent=0.25, scale=1.3)
def murk(): return rk.simple('g_murk', '#23282A', rough=0.22, spec=0.6)
def tail_lens(): return grit.paint('g_taillens', '#6E1E16', fail=0.1, rust=0.1, soot=0.5, salt=0.2, rough=0.35, dent=0)
def wheel(r, w, loc, parent, hubm=None, side=1, lugs=22, nuts=6, dish=0.30, worn=1.0, holes=8, s=None):
    """Truck tyre on a pressed steel rim: deep bar lugs, buttressed shoulder, hand holes in the disc, hub and nuts. Less caked than the ground paint so the rim still reads."""
    s = s or M; g = root('wheel'); g.parent = parent; g.location = loc; g['wheel'] = r; h = w / 2; ri = r * 0.58; hb = hubm or s.oxide
    rub = grit.paint('rubber_road', '#2A2928', fail=0, rust=0, soot=0.4, salt=0.42, rough=0.95, dent=0.25, fade=0.3, scale=1.6); tread = grit.paint('rubber_tread', '#363330', fail=0, rust=0, soot=0.2, salt=0.62, rough=0.97, dent=0.2, fade=0.5, bleach='#7C705D', scale=2)
    lathe([(ri, -h * 0.80), (r * 0.64, -h * 0.94), (r * 0.80, -h), (r * 0.90, -h * 0.95), (r * 0.945, -h * 0.80), (r * 0.955, 0), (r * 0.945, h * 0.80), (r * 0.90, h * 0.95), (r * 0.80, h), (r * 0.64, h * 0.94), (ri, h * 0.80), (ri * 0.99, 0)], rub, g, axis='Y', n=40, closed=True)
    for sd in (-1, 1): torus(r * 0.72, 0.004, (0, sd * h * 0.98, 0), rub, g, 'Y', n=36, seg=5)
    it = []; c = 2 * math.pi * r / lugs; th = r * 0.06 * worn + 0.003
    for i in range(lugs):
        for sd in (-1, 1): R = Matrix.Rotation(D(-360 / lugs * (i + (0.5 if sd > 0 else 0))), 3, 'Y'); it += [((c * 0.40, h * 0.66, th * 2), R @ Vector((0, sd * h * 0.34, r * 0.955)), R @ Matrix.Rotation(D(sd * 24), 3, 'Z')), ((c * 0.44, h * 0.32, th * 2), R @ Vector((c * 0.16, sd * h * 0.80, r * 0.935)), R @ Matrix.Rotation(D(-sd * 26), 3, 'X')), ((c * 0.34, h * 0.10, r * 0.13), R @ Vector((c * 0.20, sd * h * 0.985, r * 0.855)), R)]
    many(it, tread, g, bevel=0.003); cyl(ri * 0.96, w * 0.30, (0, 0, 0), s.gap, g, 'Y', bevel=0)
    for sd in (-1, 1):
        q = (0, 0, 180) if sd < 0 else (0, 0, 0); lathe([(ri * 0.99, h * 0.70), (ri * 1.035, h * 0.86), (ri * 1.02, h * 0.92), (ri * 0.94, h * 0.90), (ri * 0.90, h * 0.72), (ri * 0.87, h * dish), (ri * 0.80, h * (dish - 0.05)), (ri * 0.50, h * (dish + 0.10)), (ri * 0.46, h * (dish + 0.05)), (ri * 0.34, h * (dish + 0.05)), (ri * 0.32, h * (dish + 0.40)), (ri * 0.26, h * (dish + 0.48)), (0.001, h * (dish + 0.48))], hb, g, axis='Y', rot=q, n=32, cap=False)
        z = h * (dish + 0.02); bolts([(ri * 0.66 * math.cos(t * 2 * math.pi / holes), sd * z, ri * 0.66 * math.sin(t * 2 * math.pi / holes)) for t in range(holes)], s.gap, g, r=ri * 0.105, h=0.020, axis='Y', n=10); bolts([(ri * 0.41 * math.cos((t + .5) * 2 * math.pi / nuts), sd * h * (dish + 0.08), ri * 0.41 * math.sin((t + .5) * 2 * math.pi / nuts)) for t in range(nuts)], s.steel, g, r=0.010, h=0.020, axis='Y', n=6)
    return g
def folded(x, y, z, r, w, a0, a1, m, parent, side=1, tint=None, n=4, amp=0.010, torn=False):
    """Mudguard folded from flat sheet on a bench edge: facets, a rolled lip, rivets, and a corner gone where it caught something."""
    v, f = [], []; A = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
    for a in A: c, sn = math.cos(D(a)), math.sin(D(a)); v += [(r * c, -side * w / 2, r * sn), (r * c, side * w / 2, r * sn), (r * c * 0.965, side * (w / 2 + 0.012), r * sn - 0.030)]
    if torn: v[1] = tuple(Vector(v[1]).lerp(Vector(v[4]), 0.55)); v[2] = tuple(Vector(v[2]).lerp(Vector(v[5]), 0.62)); v[0] = tuple(Vector(v[0]) + Vector((0.02, 0, -0.02)))
    for i in range(n): b = i * 3; f += [(b, b + 3, b + 4, b + 1), (b + 1, b + 4, b + 5, b + 2)]
    o = mesh(v, f, m, parent, (x, y, z)); bm_fix(o); dent(o, amp, 3.0, 2, RNG.random() * 9); sd = o.modifiers.new('s', 'SOLIDIFY'); sd.thickness = 0.010; sd.offset = 0; tag(o, tint=RNG.uniform(0.38, 0.62) if tint is None else tint)
    for i in range(1, n): c, sn = math.cos(D(A[i])), math.sin(D(A[i])); bolts([(x + r * c, y + q * w, z + r * sn + 0.007) for q in (-0.36, 0, 0.36)], M.steel, parent, r=0.0085, h=0.010, n=6)
    for a in (a0 + (a1 - a0) / n, a1 - (a1 - a0) / n): c, sn = math.cos(D(a)), math.sin(D(a)); frame_([(x + r * c, y - side * w * 0.5, z + r * sn - 0.01), (x + r * 0.5 * c, y - side * (w * 0.5 + 0.09), z + r * 0.45 * sn)], 0.007, M.dark, parent)
    return o
def crew(loc, parent, coat, hat, rot=0, s=None, lean=0, hatkind='helmet', scarf=None, reach=0.15, hands=0.05, drop=0.0, strap=True, vest=None):
    """Person from the waist up at true scale (shoulders 0.24): a coat with folds, sloped shoulders, bent sleeves, gloved hands held at `reach`, `hands` apart."""
    s = s or M; g = root('crew'); g.parent = parent; g.location = loc; g.rotation_euler = (0, D(lean), D(rot)); v, f = [], []; n = 18; S = [(0.0, 0.070, 0.094, 0), (0.05, 0.064, 0.084, 0), (0.11, 0.072, 0.100, 0.002), (0.152, 0.074, 0.118, 0.0), (0.180, 0.062, 0.114, -0.004), (0.200, 0.044, 0.078, -0.004), (0.214, 0.030, 0.036, 0.0)]
    for z, a, b, dx in S:
        for j in range(n): t = 2 * math.pi * j / n; w = 1 + 0.07 * mnoise.noise(Vector((math.cos(t) * 2, math.sin(t) * 2, z * 16 + loc[0] * 9))); v.append((dx + a * math.cos(t) * w, b * math.sin(t) * w, z))
    for i in range(len(S) - 1):
        for j in range(n): a, b = i * n + j, i * n + (j + 1) % n; f.append((a, b, b + n, a + n))
    f += [tuple(reversed(range(n))), tuple(range((len(S) - 1) * n, len(S) * n))]; o = mesh(v, f, vest or s.leather, g); dent(o, 0.006, 11, 1, loc[1] * 9); tag(o, True)
    for sd in (-1, 1):
        tag(ball(0.042, (-0.004, sd * 0.098, 0.168), coat, g, scale=(1.0, 1.0, 0.9), n=12), True); q = smooth([(-0.005, sd * 0.106, 0.172), (0.012, sd * 0.148, 0.110), (0.055 + reach * 0.15, sd * 0.150, 0.050 - drop * 0.4), (reach, sd * hands, 0.085 - drop)], 5); c = tag(tube(q, 0.032, coat, g), True)
        for i, p in enumerate(c.data.splines[0].points): p.radius = 1.12 - 0.42 * i / (len(q) - 1) + 0.10 * (i % 3 == 1)
        tag(ball(0.020, (reach + 0.012, sd * hands, 0.085 - drop), s.leather, g, scale=(1.3, 0.9, 0.9), n=9), True)
    tag(ball(0.047, (0.016, 0, 0.250), s.skin, g, scale=(1.08, 0.86, 1.18), n=14), True); tag(torus(0.036, 0.016, (0.004, 0, 0.217), scarf or coat, g, n=14, seg=6), True)
    if hatkind == 'helmet': tag(lathe([(0.061, -0.012), (0.059, 0.004), (0.051, 0.026), (0.032, 0.043), (0.001, 0.049)], hat, g, (-0.006, 0, 0.270), rot=(0, -4, 0), n=18), True); tag(torus(0.0565, 0.005, (-0.004, 0, 0.270), s.ink, g, n=18, seg=5), True); tag(box((0.016, 0.072, 0.022), (0.056, 0, 0.262), murk(), g, bevel=0.005), True)
    elif hatkind == 'cap': tag(ball(0.054, (-0.002, 0, 0.264), hat, g, scale=(1.05, 0.95, 0.85), cut=0, n=14), True); tag(box((0.045, 0.070, 0.006), (0.062, 0, 0.268), hat, g, rot=(0, 10, 0), bevel=0.002), True)
    elif hatkind == 'wrap': o = tag(ball(0.058, (-0.004, 0, 0.260), hat, g, scale=(1.05, 0.95, 1.0), cut=-35, n=16), True); dent(o, 0.006, 14, 1, 3)
    if hatkind == 'goggles' or hatkind == 'wrap': tag(box((0.018, 0.074, 0.024), (0.052, 0, 0.258), s.leather, g, bevel=0.006), True); [tag(cyl(0.011, 0.006, (0.062, sd * 0.018, 0.258), murk(), g, 'X', n=10, bevel=0), True) for sd in (-1, 1)]
    if strap:       # webbing and a satchel worn on the back
        for sd in (-1, 1): tag(tube([(0.070, sd * 0.045, 0.02), (0.079, sd * 0.052, 0.12), (0.052, sd * 0.060, 0.190), (0.0, sd * 0.062, 0.200), (-0.058, sd * 0.052, 0.175), (-0.074, sd * 0.030, 0.04)], 0.0075, s.leather, g), True)
        tag(box((0.045, 0.10, 0.085), (-0.088, 0.0, 0.085), s.tarp, g, rot=(0, -6, 0), bevel=0.012), True); tag(torus(0.073, 0.008, (0, 0, 0.022), s.leather, g, n=18, seg=5), True).scale = (1, 1.3, 1)
    return g
