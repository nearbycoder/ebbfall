"""The website's picture house: a ship's mainsail pegged out flat on the salt, with people from the nearest hulls sat in front of it.

blender -b --python-exit-code 1 --python site_sail.py -- OUTDIR [--draft]      writes sail.png and sail_shadow.png (30 x 22 units, 64 px per unit)
The film itself is a video element that the page lays over the clear middle of the cloth: 21.6 x 12.15 units, centred 2.6 units above the picture's middle.
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from props_lib import *
import props_lib as P
W, H, CY = 24.0, 14.4, 2.6
a = k.args(); out = os.path.abspath(a[0]); draft = '--draft' in a
r = P.begin(14 if draft else 64); seed(77); rk.RNG.seed(5)

def edge(t, side):
    """A point on the pulled-in edge of the sail, t 0..1 along it. Same curve as sailcloth's scallop."""
    s = .006 * 4 * t * (1 - t); x, y = dict(s=(t, s), n=(t, 1 - s), w=(s, t), e=(1 - s, t))[side]; return ((x - .5) * W, CY + (y - .5) * H)
corners = [(-W / 2, CY - H / 2, .42), (W / 2, CY - H / 2, .42), (W / 2, CY + H / 2, .42), (-W / 2, CY + H / 2, .42)]
canvas = cloth('mainsail', '#A99A78', stain=1.0, fade=.35, raw=True)
sail = sailcloth(r, corners, canvas, drop=.20, s=3.1, nu=340, nv=210, scallop=.006, patches=0, belly=1.1)
EYE = [(*edge(i / 8, s),) for s in 'sn' for i in range(1, 8)] + [(*edge(i / 5, s),) for s in 'we' for i in range(1, 5)] + [c[:2] for c in corners]
v = np.empty(len(sail.data.vertices) * 3); sail.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); x, y = v[:, 0], v[:, 1]
z = .075 * fbm(np.stack([x * .42, y * .42, x * 0], -1), 5) + .05 * np.abs(noise3(np.stack([x * .25 + y * .55, y * .18 - x * .3, x * 0 + 4], -1)))
for n, (ex, ey) in enumerate(EYE): d = np.hypot(x - ex, y - ey); an = np.arctan2(y - ey, x - ex); z += .040 * np.sin(an * 13 + n * 1.7) * np.exp(-((d - .75) / .62) ** 2) + .014 * np.sin(an * 29 + n) * np.exp(-((d - .5) / .35) ** 2)
for fx in (-6.1, 0.2, 6.3): z += .050 * np.exp(-np.abs(x - fx - .05 * np.sin(y * 1.3)) / .05) - .02 * np.exp(-np.abs(x - fx) / .5)                                   # years spent folded in a locker
for fy in (CY - 2.3, CY + 2.5): z += .045 * np.exp(-np.abs(y - fy - .05 * np.sin(x * .9)) / .05)
v[:, 2] += z * np.clip(np.minimum(np.minimum(x + W / 2, W / 2 - x), np.minimum(y - CY + H / 2, CY + H / 2 - y)) / .25, 0, 1); sail.data.vertices.foreach_set('co', v.ravel()); sail.data.update(); SZ = v.copy()
def on(px, py): return float(SZ[np.argmin((SZ[:, 0] - px) ** 2 + (SZ[:, 1] - py) ** 2), 2])
# seams between the cloths it was sewn from, and the bolt rope round the edge
seam = cloth('seam', '#8C7D5E', stain=.5, raw=True)
for i in range(1, 12): x = -W / 2 + i * W / 12; [tube([(x + d, q, on(x + d, q) + .006) for q in np.linspace(CY - H / 2 + .12, CY + H / 2 - .12, 60)], .009, seam, r) for d in (-.045, .045)]
rope = L('rope')
for s in 'snwe': tube([(*edge(j / 40, s), .43) for j in range(41)], .042, rope, r)
iron = L('oxide'); stake = L('plank_dark')
def guy(x, y, dx, dy):
    """Eyelet, lashing, and a line down to a stake driven in at a lean."""
    n = math.hypot(dx, dy); dx, dy = dx / n, dy / n; l = U(.95, 1.2); ex, ey = x + dx * l, y + dy * l; torus(.10, .022, (x - dx * .16, y - dy * .16, .45), iron, r, seg=18)
    tube([(x - dx * .16, y - dy * .16, .46), (x + dx * .05, y + dy * .05, .47), (ex - dx * .05, ey - dy * .05, .14)], .020, rope, r); tube([(x - dx * .10, y - dy * .10 + .03, .44), (ex - dx * .03, ey - dy * .03 + .03, .12)], .014, rope, r)
    rod((ex - dx * .06, ey - dy * .06, -.1), (ex + dx * .16, ey + dy * .16, .40), .055, stake, r, r2=.045, verts=8); torus(.075, .020, (ex, ey, .13), rope, r, seg=14); drift(r, ex, ey, .26, .20, .07, U(0, 90))
for i in range(1, 8): t = i / 8; [guy(*edge(t, s), wob(.16), dy) for s, dy in (('s', -1), ('n', 1))]
for i in range(1, 5): t = i / 5; [guy(*edge(t, s), dx, wob(.16)) for s, dx in (('w', -1), ('e', 1))]
for sx in (-1, 1):
    for sy in (-1, 1): guy(sx * W / 2, CY + sy * H / 2, sx, sy * .9)
# mended all over
PATCH = [cloth('mend%d' % i, c, stain=.8, raw=True) for i, c in enumerate(('#5E5748', '#6E5A44', '#54605C', '#7A4836', '#88795A'))]
for i, (px, py, pw, ph, ro) in enumerate([(-11.0, 6.2, 1.1, 1.5, 4), (-11.2, -1.0, .9, 1.2, -5), (11.2, 5.0, 1.0, 1.7, 3), (11.1, 8.9, 1.2, .8, -6), (-4.5, 9.25, 1.6, .7, 2), (3.4, -4.0, 1.5, .7, -3), (-8.2, -4.05, 1.0, .7, 5), (6.9, 9.2, 1.0, .8, 4), (-11.2, 2.6, .7, .7, 12), (11.3, .9, .7, .9, -8)]):
    ca, sa = math.cos(rad(ro)), math.sin(rad(ro)); f = lambda u, w_: (px + (u - .5) * pw * ca - (w_ - .5) * ph * sa, py + (u - .5) * pw * sa + (w_ - .5) * ph * ca)
    surf(lambda u, w_: (f(u, w_)[0], f(u, w_)[1], np.vectorize(on)(*f(u, w_)) + .010), 12, 12, PATCH[i % 5], r, solid=.004)
    ring = [(u_, 0) for u_ in np.linspace(0, 1, 9)] + [(1, u_) for u_ in np.linspace(0, 1, 9)] + [(u_, 1) for u_ in np.linspace(1, 0, 9)] + [(0, u_) for u_ in np.linspace(1, 0, 9)]; tube([(*f(.03 + .94 * u_, .03 + .94 * w_), on(*f(u_, w_)) + .020) for u_, w_ in ring], .007, rope, r)

# ---- the house seats: crates, drums, a bench off a boat, somebody's best chair
COATS = ['canvas', 'green', 'ochre', 'brick', 'blue', 'bone', 'plum', 'brown']; HATS = [('cap', 'brown'), ('wool', 'blue'), ('shawl', 'brick'), ('hair', None), ('bun', None), ('brim', 'canvas'), ('hood', 'green'), ('wool', 'ochre'), ('helmet', 'leather')]
y0 = CY - H / 2 - 2.9
def who(i, x, y, z, pose=None, sc=1.0): sc *= 1.3; G.human((x, y, z), r, COATS[i % 8], HATS[i % 9], rot=90 + wob(16), pose=pose or pick(('lap', 'knees', 'lap')), sk=i % 4, scale=sc, legs=pick(('brown', 'grey', 'blue')), hair=pick(('black', 'grey', 'brown', 'white', 'fair')), look_=wob(14))
def bench(x, y, l, rot=0):
    g = group(r, (x, y, 0), (0, 0, rot)); boards(g, -l / 2, l / 2, -.13, .13, .24, L('plank_grey'), w=.085); [box((.07, .22, .22), (s * (l / 2 - .22), 0, .11), L('plank_dark'), g) for s in (-1, 1)]
bench(-6.4, y0 + .4, 2.6, 2); [who(i, -7.35 + i * .62, y0 + .42 + wob(.04), .27) for i in range(4)]
bench(5.9, y0 + .15, 2.2, -3); [who(i + 4, 5.2 + i * .66, y0 + .17, .27) for i in range(3)]
for i, (x, y, kind) in enumerate([(-3.6, y0 - .1, 'crate'), (-2.6, y0 + .25, 'drum'), (3.4, y0 + .3, 'crate'), (8.6, y0 - .2, 'drum'), (-9.6, y0 - .3, 'tyre'), (-4.6, y0 - 1.2, 'crate'), (4.4, y0 - 1.1, 'crate')]):
    if kind == 'crate': crate(r, (x, y, 0), (.46, .36, .26), L('plank'), wob(20)); z = .28
    elif kind == 'drum': drum(r, (x, y, 0), L(pick(('oxide', 'teal'))), .17, .34); z = .36
    else: tyre(r, (x, y, .06), .24, .12); tyre(r, (x + .03, y, .18), .23, .12); z = .25
    who(i + 8, x, y, z, 'lap')
for i, (x, y, l) in enumerate([(-8.6, y0 - 1.0, 2.0), (-1.0, y0 - .7, 2.8), (2.2, y0 - 1.7, 2.2), (8.0, y0 - 1.3, 2.4), (-5.4, y0 - 2.3, 2.6), (5.6, y0 - 2.4, 2.0)]):
    ro = wob(5); bench(x, y, l, ro); n = int(l / .52); [who(30 + i * 7 + j, x + (j - (n - 1) / 2) * .58 + wob(.06), y + .02 + (j - n / 2) * .58 * math.sin(rad(ro)), .27) for j in range(n) if U(0, 1) < .86]
[who(20 + i, x, y, .03, 'knees', .74) for i, (x, y) in enumerate([(-1.2, y0 + .95), (-.65, y0 + .85), (1.5, y0 + .95), (2.05, y0 + .9), (7.6, y0 + 1.1)])]      # the children have the best seats
blanket = cloth('rug', '#6E4436', stain=.5, raw=True); sheet_ = lambda x, y, w, d, m: surf(lambda u, v: ((u - .5) * w, (v - .5) * d, .012 + .012 * noise3(np.stack([u * 5, v * 5, u * 0 + x], -1))), 18, 14, m, r, loc=(x, y, 0), rot=(0, 0, wob(8)), solid=.004)
sheet_(-.92, y0 + .9, 1.5, .9, blanket); sheet_(1.8, y0 + .92, 1.5, .9, cloth('rug2', '#4C5A58', stain=.5, raw=True))
# popcorn is not a thing any more. Kettle, stove, a lamp on a pole, the projectionist's kit
g = group(r, (9.9, y0 + .9, 0)); drum(g, (0, 0, 0), L('oxide'), .19, .30); lamp(g, (.55, .2, .62), L('dark')); rod((.55, .2, 0), (.55, .2, .62), .02, stake, g); crate(g, (-.6, -.3, 0), (.5, .36, .3), L('plank_grey'), 12); coil(g, (.4, -.5, 0), .16)
g = group(r, (-10.4, y0 + 1.0, 0)); jerrycan(g, (0, 0, 0), L('teal'), (0, 0, 20)); sack(g, (.5, .1, .06)); crate(g, (-.4, .5, 0), (.6, .42, .34), L('plank'), -8); planks(g, (.6, -.5, 0), 5, 1.1, 14)
drift(r, -11.6, CY - H / 2 + .2, 1.1, .5, .22, 12); drift(r, 11.8, CY + H / 2 - 1.2, .8, 1.2, .20, 5); pebbles(r, 90, 29, 20, inner=.86)
rk.settle(r)

ss = 1 if draft else 2; k.frame(30, 22, lift=0, ppu=64 * ss // (2 if draft else 1)); im = k._render(); im = P.finish(k.bleed(k.downscale(im, 1 if draft else 2))); k.save_png(im, out + '/sail.png')
sh = k.downscale(k.shadow_pass(k.meshes(r)), 2 if draft else 4); sh[..., 3] = np.clip((sh[..., 3] - .10) / .90, 0, 1); k.save_png(sh, out + '/sail_shadow.png'); print('DONE')
