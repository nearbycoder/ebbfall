"""Finish the rendered and painted pieces, then pack them into the interface atlas.   python3 pack.py <pieces dir> <game/Assets/Ebbfall/Resources/UI/Sea>
Rows that run the whole width of the atlas (rope, hawser, tape) repeat sideways; everything else keeps GAP clear pixels around it so its small mips stay clean."""
import json, sys
import numpy as np
from PIL import Image, ImageFilter
src, out = sys.argv[1:3]; W, H, GAP = 2048, 4096, 18
rd = lambda n: np.asarray(Image.open(f'{src}/{n}.png').convert('RGBA'), np.float32) / 255
img = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
def blur(m, r): return np.asarray(img(m).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def lantern():
    """Light the lamp: warm the glass from the inside and paint a real wick flame, blue at the root and soft at the tip."""
    a = rd('lantern_off'); h, w = a.shape[:2]; c, al = a[..., :3].copy(), a[..., 3]; y, x = np.mgrid[0:h, 0:w].astype(np.float32); cool = (c[..., 2] > c[..., 0] * 1.02) & (al > .9); ys, xs = np.nonzero(blur(cool, 3) > .6); cy0, cy1, cx = ys.min(), ys.max(), (xs.min() + xs.max()) / 2; gw = (xs.max() - xs.min()) / 2; solid = blur(cool, 2) > .5; full = np.zeros_like(cool)      # part of the glass is warmed by the sun, so fill each row from edge to edge
    for r in range(cy0, cy1 + 1):
        q = np.nonzero(solid[r])[0]
        if q.size > 6: m = max(cx - q.min(), q.max() - cx); full[r, int(cx - m):int(cx + m) + 1] = True
    g = blur(full, 1.2); base = cy1 - (cy1 - cy0) * .10; top = cy0 + (cy1 - cy0) * .36; t = (base - y) / (base - top)     # 0 at the wick, 1 at the tip
    fy = base - (base - top) * .42; d = np.hypot((x - cx) / gw, (y - fy) / gw); warm = np.array([1., .60, .22]) * np.exp(-(d / .62) ** 2)[..., None] + np.array([.62, .25, .07]) * np.exp(-(d / 1.25) ** 2)[..., None] + np.array([.10, .05, .03]); warm *= (.86 + .20 * blur(np.random.default_rng(3).random((h, w)), 5)[..., None]); soot = smooth(.34, .02, (y - cy0) / (cy1 - cy0)); warm *= (1 - .55 * soot)[..., None]
    c = c * (1 - g[..., None]) + (warm + np.clip(c - .84, 0, 1) * 3) * g[..., None]; half = gw * .19 * np.clip(np.sin(np.clip(t, 0, 1) ** .62 * np.pi), 0, 1) ** .8 * (1 - .35 * np.clip(t, 0, 1)); off = np.abs(x - cx - np.sin(t * 2.6) * 2.2); f = blur(smooth(1.0, .35, off / np.maximum(half, .6)) * (t > 0) * (t < 1), 2.0); core = blur(smooth(1.0, .2, off / np.maximum(half * .55, .5)) * (t > .12) * (t < .72), 2.4)
    flame = np.array([1., .74, .34]) * (f * (1 - .5 * np.exp(-(t / .16) ** 2)))[..., None] + np.array([.10, .16, .5]) * (f * np.exp(-(t / .13) ** 2))[..., None] + np.array([.55, .5, .42]) * core[..., None]; c = 1 - (1 - np.clip(c, 0, 1)) * (1 - np.clip(flame, 0, 1) * g[..., None])
    spill = np.exp(-(np.hypot(x - cx, (y - fy) * .9) / (gw * 1.9)) ** 2)[..., None]; c = c * (1 + spill * np.array([.75, .30, .06]) * (1 - g[..., None])); return np.dstack([c, al])

def glassy(n):
    """Bottle glass is clear in the middle and heavy at its edges; the render came out as one even tint."""
    a = rd(n); e = rd('bottle_empty'); c, al = a[..., :3].copy(), a[..., 3].copy(); body = e[..., 3]; h, w = al.shape; y, x = np.mgrid[0:h, 0:w].astype(np.float32); cov = body > .5; top = np.where(cov.any(0), cov.argmax(0), h / 2); bot = np.where(cov.any(0), h - 1 - cov[::-1].argmax(0), h / 2); k = np.ones(9) / 9; top, bot = [np.convolve(np.pad(q, 4, 'edge'), k, 'valid') for q in (top, bot)]
    v = np.clip((y - top) / np.maximum(bot - top, 1), 0, 1); r = np.abs(v * 2 - 1); endl = smooth(0, 34, x - np.nonzero(cov.any(0))[0].min()); rim = np.maximum(smooth(.62, 1.0, r), 1 - endl * .999); plain = np.abs(c - e[..., :3]).sum(2) + np.abs(c - blur(c, 3)).sum(2) * 1.2; solid = blur(smooth(.10, .22, plain), .8)      # crust and the note keep their own paint
    tint = np.array([.46, .62, .50]) * (1 - .78 * rim[..., None]) + np.array([.02, .07, .05]); n1 = blur(np.random.default_rng(8).random((h, w)), 9); n1 = (n1 - n1.min()) / (n1.max() - n1.min()); cover = .20 + .62 * rim + .10 * n1
    line = np.exp(-((v - .155) / .030) ** 2) * smooth(26, 70, x) * smooth(w * .97, w * .72, x) * (.55 + .75 * n1) + .5 * np.exp(-((v - .80) / .05) ** 2) * smooth(40, 120, x) * smooth(w * .60, w * .40, x) * n1; line = blur(line, .7)
    gl = tint * (1 - line[..., None]) + np.array([.95, 1., .93]) * line[..., None]; ga = np.clip(np.maximum(cover, line * .92), 0, 1) * body; m = solid[..., None]; note = np.clip(c * np.array([1.32, 1.08, 1.02]), 0, 1); c = gl * (1 - m) + (note * (1 - .30 * rim[..., None]) + line[..., None] * .55) * m; return np.dstack([c, np.where(al > body + .2, al, ga * (1 - solid) + al * solid)])

def twine(n, seed):       # tarred whipping twine: turns across the rope, round like the rope under it. n: (h, w) array of -1..1 across the rope
    h, w = n.shape; x = np.mgrid[0:h, 0:w][1]; r = np.random.default_rng(seed); lay = .70 + .30 * np.sin((x + n * 1.6) * 2 * np.pi / 4.6) ** 2; k = lay * (.30 + .70 * np.sqrt(np.clip(1 - (n * .92 + .22) ** 2, 0, 1))) * (.86 + .28 * r.random((h, w))); return k[..., None] * np.array([.50, .39, .28])
def whip(a, x0, x1, cut, seed):
    """Bind a cut rope end with twine and let the strands beyond it fray. Rope runs to the right; x0..x1 is bound, strands end about cut."""
    a = a.copy(); h, w = a.shape[:2]; r = np.random.default_rng(seed); y, x = np.mgrid[0:h, 0:w].astype(np.float32); on = a[..., 3] > .5; top = np.where(on.any(0), on.argmax(0), 0); bot = np.where(on.any(0), h - 1 - on[::-1].argmax(0), 0); seg = slice(x0, x1); t0, b0 = np.median(top[seg]), np.median(bot[seg])
    mid = np.where(on.any(0), (top + bot) / 2, (t0 + b0) / 2); half = (b0 - t0) / 2 + 1.5; n = (y - mid[None]) / half; bound = (x >= x0) & (x < x1) & (np.abs(n) < 1); a[..., :3][bound] = twine(n, seed)[bound]; a[..., 3][bound] = 1
    strand = np.repeat(r.random(h // 3 + 2), 3)[:h]; fine = r.random(h); end = x1 + (cut - x1) * (.35 + .75 * (strand * .7 + fine * .3)); tail = x >= x1; a[..., 3] *= np.where(tail, np.clip(end[:, None] - x + .5, 0, 1), 1); a[..., :3] *= np.where(tail, .62 + .38 * np.repeat(fine[:, None], w, 1) - .20 * np.exp(-(x - x1) / 4), 1)[..., None]; return a

def lift(a, k=1.0, con=1.0, sat=1.0, gain=1.0):      # the interface is the bright thing in a grimy world: exposure up, colour a little richer
    c = a[..., :3] * gain; g = c.mean(2, keepdims=True); c = g + (c - g) * sat; return np.dstack([np.clip((c - .42) * con + .42, 0, 1) ** (1 / k), a[..., 3]])
SPECKS = ('cleat', 'cleat_rope')
METAL = dict(gain=1.30, con=1.06, sat=1.12)
P = {'rope': lift(rd('rope'), gain=1.35, sat=1.1), 'hawser': lift(rd('hawser'), gain=1.40, sat=1.1), 'tape': lift(rd('tape'), gain=1.12)}
def add(n, scale=1.0, art=None, **k):
    a = lift(rd(n) if art is None else art, **k); i = img(np.dstack([a[..., :3] * a[..., 3:], a[..., 3]])); s = np.asarray(i, np.float32) / 255
    if scale != 1: i = i.resize((round(i.width * scale), round(i.height * scale)), Image.LANCZOS); s = np.asarray(i, np.float32) / 255
    if n.startswith('link'): s[..., 2] = np.minimum(s[..., 2], s[..., 1] * .84)      # the rust render has violet patches
    if n in SPECKS: s[..., 3] *= blur(s[..., 3], 7) > .10
    P[n] = np.dstack([np.clip(s[..., :3] / np.maximum(s[..., 3:], 1 / 255), 0, 1), s[..., 3]])
add('porthole', .86, gain=1.42, con=1.06, sat=1.12); add('glass'); add('crack'); add('crack2')
for n in 'toll tank home hold find kill move light spare dare'.split(): add('flag_' + n, 1, gain=1.06, sat=1.05)
for i in range(8): add(f'gull{i}', .86, gain=1.16)
for n, s in dict(float_net=1, tally1=1, tally2=1, tally3=1, tally4=1, link=1, link_edge=1, link_cut=1, bell=.80, buoy=.74, shell=.9, cleat=.75, cleat_rope=.75, lead=.9, knot=.9, hook=.9, ring=.9, block=.9, lantern_off=.74).items(): add(n, s, whip(rd(n), 588, 612, 640, 3) if n == 'cleat_rope' else None, **METAL)
add('lantern', .74, lantern(), gain=1.12, sat=1.06); add('paper', .9); add('form', .88); add('scrap'); add('tag', .84, gain=1.06); add('tag2', .84, gain=1.06); add('tag3', .84, gain=1.06); add('cork', gain=1.25); add('rope_end', 1, whip(np.dstack([rd('hawser')[:, :96, :3], rd('hawser')[:, :96, 3]]), 24, 50, 92, 5), gain=1.40, sat=1.1)
for n in ('bottle', 'bottle_open', 'bottle_empty'): add(n, .84, glassy(n), gain=1.08)

sheet = np.zeros((H, W, 4), np.float32); y = GAP; rects = {}
for n in ('rope', 'hawser', 'tape'):
    a = P.pop(n); h = a.shape[0]; sheet[y:y + h] = a; rects[n] = (0, y, W, h); y += h + GAP
# the rest: skyline packing, biggest first
y0 = y; sky = np.full(W, y0)
for n, a in sorted(P.items(), key=lambda kv: (-max(kv[1].shape[:2]), -kv[1].shape[0], kv[0])):
    h, w = a.shape[:2]; best = min(((int(sky[x:x + w + GAP].max()), x) for x in range(GAP, W - w - GAP + 1, 2)), default=None); yy, xx = best; assert yy + h + GAP <= H, n
    sheet[yy:yy + h, xx:xx + w] = a; rects[n] = (xx, yy, w, h); sky[xx:xx + w + GAP] = yy + h + GAP
y = int(sky.max()); print('fill', sum(r[2] * r[3] for r in rects.values()) / W / y)
print('used', y, 'of', H); assert y <= H
# bleed colour outwards from the solid parts, so neither a filtered edge nor a nearly clear pixel ever carries black or white fringe
c, al = sheet[..., :3], sheet[..., 3]; sure = al > .6; acc, wt = c * sure[..., None], sure.astype(np.float32); fill, have = c.copy(), sure.copy()
for r in (1.2, 3, 12):
    b, k = np.dstack([blur(acc[..., i], r) for i in range(3)]), blur(wt, r); m = ~have & (k > .02); fill[m] = (b / np.maximum(k, .02)[..., None])[m]; have |= m
t = smooth(.25, .6, al)[..., None]; far = blur(wt, 3) < .02; t[far] = 1      # glass and other thin things keep their own colour
sheet[..., :3] = c * t + fill * (1 - t); img(sheet).save(f'{out}/atlas.png')
names = sorted(rects); json.dump({'width': W, 'height': H, 'pieces': [dict(name=n, x=int(rects[n][0]), y=int(rects[n][1]), w=int(rects[n][2]), h=int(rects[n][3])) for n in names]}, open(f'{out}/atlas.json', 'w')); Image.open(f'{src}/noise.png').save(f'{out}/noise.png'); print(len(names), 'pieces')
