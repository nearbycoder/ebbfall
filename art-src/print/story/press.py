"""The press: turns a Blender plate set into an EBBFALL harbour-poster print.

story_scenes.py renders, per panel, an EXR holding a light pass plus ink separations ("which spot inks does this surface take when
lit, and when shaded") and a JSON job ticket (inks, thresholds, sky and overlay operations). This script does what a risograph does:
makes one plate per ink, screens the mid-tones, prints them slightly out of register on grainy paper and multiplies the result.
Only palette colours are ever used; every other colour in a panel is an overprint.

    python press.py <panel>|all [--out DIR] [--cache DIR] [--sheet FILE]        needs numpy, scipy, pillow, OpenEXR
"""
import argparse, json, math, os, zlib
import numpy as np, OpenEXR
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '../../..'))
OUT = os.path.join(ROOT, 'game/Assets/Ebbfall/Resources/Art/Story'); CACHE = os.path.join(ROOT, '.work/story/cache')
PAL = dict(ink='#14202B', deep='#0D1620', salt='#F1E9DA', bone='#D9CDB6', rust='#D9532C', brass='#E0A33A', tide='#1E8C8A', foam='#8FD3C8', cobalt='#3E5BD9', ceramic='#E8EDF2')
W, H, SS = 1920, 1080, 2; PW, PH = W * SS, H * SS
ANGLE = [15, 75, 33, 45]; PITCH = [13.0, 13.0, 13.0, 11.5]      # degrees and press pixels: three spots, then the key
rgb = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
sstep = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a + 1e-9), 0, 1))

V, U = np.mgrid[0:PH, 0:PW].astype(np.float32); U = (U + .5) / PH; V = (V + .5) / PH; ASPECT = PW / PH      # u: 0..1.778, v: 0..1 downward

# ---------------------------------------------------------------- noise
def vnoise(cells_x, cells_y, seed, order=3):
    """Smooth noise over the sheet, about 0..1, with the given number of cells across and down."""
    r = np.random.default_rng(seed); gx, gy = int(math.ceil(cells_x)) + 4, int(math.ceil(cells_y)) + 4; g = r.random((gy, gx)).astype(np.float32)
    s = max(1, int(min(PW / cells_x, PH / cells_y) // 6)); s = min(s, 8); ys = np.linspace(1, 1 + cells_y, PH // s); xs = np.linspace(1, 1 + cells_x, PW // s)
    a = ndi.map_coordinates(g, np.meshgrid(ys, xs, indexing='ij'), order=order, mode='reflect').astype(np.float32); return a if s == 1 else big(a)
def big(a): return np.asarray(Image.fromarray(a).resize((PW, PH), Image.BICUBIC))
def fbm(cx, cy, seed, octaves=4, gain=.5):
    t = np.zeros((PH, PW), np.float32); n = 0; amp = 1
    for i in range(octaves): t += vnoise(cx * 2 ** i, cy * 2 ** i, seed + i * 17) * amp; n += amp; amp *= gain
    return t / n
def speck(sigma, seed):
    a = np.random.default_rng(seed).standard_normal((PH, PW)).astype(np.float32); a = ndi.gaussian_filter(a, sigma) if sigma else a; return a / a.std()

# ---------------------------------------------------------------- plate set from Blender
def load(pid, cache):
    job = json.load(open(f'{cache}/{pid}.json')); ch = {k: v for p in OpenEXR.File(f'{cache}/{pid}.exr').parts for k, v in p.channels.items()}; d = {}
    def get(tag):
        k = [c for c in ch if c.endswith('.' + tag)]
        if k: return np.asarray(ch[k[0]].pixels, np.float32)
        return np.dstack([np.asarray(ch[next(c for c in ch if c.endswith(f'.{tag}.{x}'))].pixels, np.float32) for x in ('XYZ' if tag == 'Normal' else 'RGB')])
    def up(a, nearest=False):
        a = a[..., None] if a.ndim == 2 else a
        if a.shape[0] != PH: a = np.dstack([np.asarray(Image.fromarray(a[..., i]).resize((PW, PH), Image.NEAREST if nearest else Image.BICUBIC)) for i in range(a.shape[2])])
        return a[..., 0] if a.shape[2] == 1 else a
    c = up(get('Combined')); al = np.clip(c[..., 3], 0, 1); d['a'] = al
    d['L'] = np.clip(c[..., :3].mean(-1) / np.maximum(al, .02), 0, 4) ** (1 / 2.2)
    for k in ('lit', 'shd', 'aux'): d[k] = np.clip(up(get(k))[..., :3] / np.maximum(al, .02)[..., None], 0, 1)
    z = get('Depth.Z'); z = z[..., 0] if z.ndim == 3 else z; d['z'] = up(z, True); n = get('Normal'); d['n'] = up(n[..., :3]); return job, d

# ---------------------------------------------------------------- sky and overlay operations
class Sheet:
    """Coverage 0..1 for spots 0..2 and key 3, over the whole sheet."""
    def __init__(self, job, d):
        self.job, self.d = job, d; self.c = np.zeros((4, PH, PW), np.float32); self.an = job['anchors']; self.wire = np.zeros((PH, PW), np.float32)
    def ix(self, ink): return 3 if ink == 'key' else self.job['spots'].index(ink)
    def pt(self, p): return self.an[p] if isinstance(p, str) else list(p) + ([0] if len(p) == 2 else [])
    def put(self, o, m):
        """Print mask m. ink+cov adds ink (max); knock 0..1 first removes other inks there; `only` limits what is knocked out."""
        if o.get('clip'): x0, y0, x1, y1 = o['clip']; m = m * sstep(U, x0, x0 + .002) * sstep(-U, -x1, -x1 + .002) * sstep(V, y0, y0 + .002) * sstep(-V, -y1, -y1 + .002)
        k = o.get('knock', 0); base = self.c.copy() if 'where' in o else None
        if k:
            for i in range(4):
                if 'only' not in o or any(self.ix(x) == i for x in o['only']): self.c[i] *= 1 - k * m
            if 'only' not in o or 'key' in o['only']: self.wire = self.wire * (1 - k * m)
        inks = o.get('ink') or {}
        if isinstance(inks, str): inks = {inks: o.get('cov', 1)}
        w = base[self.ix(o['where'])] if 'where' in o else 1      # `where`: only over areas that already carry that ink
        for n, v in inks.items(): i = self.ix(n); self.c[i] = np.maximum(self.c[i], v * m * w)
    def put_wire(self, w): self.wire = w      # drawn key lines: printed solid, never screened
    def run(self, ops):
        for o in ops: self.put(o, getattr(self, 'op_' + o['op'])(o))
    # --- masks
    def op_fill(self, o): return np.ones((PH, PW), np.float32)
    def op_grad(self, o):
        """Vertical ramp between v0 (value a) and v1 (value b), optionally bent around an anchor (radial: distance instead of height)."""
        if 'at' in o: x, y, _ = self.pt(o['at']); t = np.hypot((U - x) * o.get('sx', 1), (V - y) * o.get('sy', 1))
        else: t = V
        w = o.get('wob', 0); t = t + w * (fbm(5, 4, o.get('seed', 1), 3) - .5) if w else t
        g = np.clip((t - o['v0']) / (o['v1'] - o['v0']), 0, 1) * (o['b'] - o['a']) + o['a']; s = o.get('steps', 0)
        return np.round(g * s) / s if s else g
    def op_disc(self, o): x, y, _ = self.pt(o['at']); return sstep(-np.hypot(U - x, V - y), -o['r'], -o['r'] + .0015)
    def op_ring(self, o): x, y, _ = self.pt(o['at']); r = np.hypot(U - x, V - y); return sstep(-np.abs(r - o['r']), -o['w'], -o['w'] + .0015)
    def op_bars(self, o):
        """Flat-bottomed cloud banks: noise stretched along the horizon and cut hard. thr may drift from v0 to v1 so banks thin out."""
        n = fbm(o.get('cx', 3), o.get('cy', 14), o.get('seed', 3), 4, .45); t = np.clip((V - o['v0']) / (o['v1'] - o['v0']), 0, 1); thr = o['t0'] + (o['t1'] - o['t0']) * t; e = o.get('soft', .012)
        return sstep(n, thr - e, thr + e) * (V >= o['v0'] - .02) * (V <= o['v1'] + (.02 if o['v1'] < 1 else 0))
    def op_iso(self, o):
        """Isobar / depth-contour lines, the series' signature texture."""
        f = fbm(o.get('cx', 2.2), o.get('cy', 1.6), o.get('seed', 5), 2, .35) + o.get('tilt', 0) * V
        if 'at' in o: x, y, _ = self.pt(o['at']); f = f * o.get('mix', .25) + np.hypot(U - x, V - y)
        f = f * o.get('n', 14); gy, gx = np.gradient(f); g = np.hypot(gx, gy) + 1e-6; dist = np.abs(f - np.round(f)) / g; w = o.get('w', 1.6) * SS / 2
        m = sstep(-dist, -w - .8, -w + .8); fa = o.get('fade')      # fade: [v0, a, v1, b]
        return m * (np.interp(V, [fa[0], fa[2]], [fa[1], fa[3]]).astype(np.float32) if fa else 1)
    def op_stars(self, o):
        r = np.random.default_rng(o.get('seed', 9)); m = np.zeros((PH, PW), np.float32)
        for _ in range(o.get('n', 160)):
            x, y = r.random() * ASPECT, r.random() ** 1.3 * o.get('v1', .6); s = r.choice([1.2, 1.2, 1.7, 2.6]) * SS / 2; cx, cy = int(x * PH), int(y * PH); b = int(s + 3); ys, xs = slice(max(0, cy - b), cy + b + 1), slice(max(0, cx - b), cx + b + 1)
            m[ys, xs] = np.maximum(m[ys, xs], np.clip(s + .5 - np.hypot(U[ys, xs] * PH - cx, V[ys, xs] * PH - cy), 0, 1))
        return m
    def op_rays(self, o):
        """Poster sun rays: alternate wedges around an anchor."""
        x, y, _ = self.pt(o['at']); a = np.arctan2(V - y, U - x) + o.get('rot', 0); r = np.hypot(U - x, V - y); f = (a / (2 * math.pi) * o.get('n', 36)) % 1; w = o.get('duty', .42)
        edge = .003 * o.get('n', 36) / np.maximum(r, .02) / 6; return sstep(f, 0, edge) * sstep(-f, -w, -w + edge) * np.interp(r, [o.get('r0', 0), o.get('r1', 1)], [o.get('a', 1), o.get('b', 0)]).astype(np.float32) * (r >= o.get('r0', 0)) * (r <= o.get('r2', 9))
    def _front(self, z, o): return (self.d['z'] > z * o.get('zk', .985)) if o.get('depth', True) and z > 0 else 1.0
    def op_halo(self, o):
        """Stepped glow round a lamp, as if cut from tissue paper. Hidden where something stands in front of the lamp."""
        x, y, z = self.pt(o['at']); r = np.hypot((U - x) * o.get('sx', 1), V - y) / o['r']; n = o.get('steps', 3); m = np.zeros_like(U)
        for i in range(n): q = (i + 1) / n; m += sstep(-r, -q, -q + .012 * .08 / o['r']) / n
        g = o.get('smooth', 0); m = m * (1 - g) + g * np.clip(1 - r, 0, 1) ** 1.5; return m * self._front(z, o)
    def op_beam(self, o):
        """Light beam from anchor `at` towards `to`, half-widths w0 -> w1, fading along its length."""
        x, y, z = self.pt(o['at']); x2, y2, _ = self.pt(o['to']) if 'dir' not in o else (x + math.cos(math.radians(o['dir'][0])) * o['dir'][1], y - math.sin(math.radians(o['dir'][0])) * o['dir'][1], 0); L = math.hypot(x2 - x, y2 - y); dx, dy = (x2 - x) / L, (y2 - y) / L; t = ((U - x) * dx + (V - y) * dy) / L; s = np.abs(-(U - x) * dy + (V - y) * dx); w = o['w0'] + (o['w1'] - o['w0']) * np.clip(t, 0, None)
        m = sstep(-s, -w, -w + o.get('edge', .002)) * (t >= 0) * np.interp(t, [0, o.get('hold', .3), 1], [o.get('a', 1), o.get('a', 1), o.get('b', 0)]).astype(np.float32)
        if o.get('core'): m = np.maximum(m * o.get('body', .55), sstep(-s, -w * o['core'], -w * o['core'] + .002) * (t >= 0) * np.interp(t, [0, 1], [1, o.get('b', 0)]).astype(np.float32))
        return m * self._front(z, o)
    def op_streaks(self, o):
        """Wind-driven salt, rain or spray: long thin noise along an angle. zmin keeps it out of the foreground."""
        a = math.radians(o.get('angle', 15)); r = np.random.default_rng(o.get('seed', 4)); g = r.random((int(PH * 1.1 / (o.get('thick', 3) * SS / 2)) + 4, 420)).astype(np.float32); g = ndi.gaussian_filter(g, (.55, 0)); g = (g - g.mean()) / g.std() * .29 + .5
        x = U * math.cos(a) + V * math.sin(a); y = -U * math.sin(a) + V * math.cos(a); y = (y - y.min()) / 1.9 * (g.shape[0] - 2); x = (x - x.min()) / 2.2 / o.get('len', .12) * 20
        row = np.clip(y, 0, g.shape[0] - 1); n = ndi.map_coordinates(g, [row, (x + 37 * np.sin(row.astype(int) * 12.9898)) % 416], order=1).astype(np.float32); n += o.get('gust', .25) * (fbm(3, 5, o.get('seed', 4) + 50, 3) - .5); t = o.get('thr', .82)
        m = sstep(n, t, t + .05)
        if 'v0' in o: m = m * np.interp(V, [o['v0'], o['v1']], [o.get('a', 1), o.get('b', 1)]).astype(np.float32)
        return m * (self.d['z'] > o['zmin']) if 'zmin' in o else m
    def op_blots(self, o):
        """Torn-edged patches (dust, smoke, spray): fbm cut hard inside an ellipse round an anchor."""
        x, y, z = self.pt(o['at']); r = np.hypot((U - x) / o['rx'], (V - y) / o['ry']); n = fbm(o.get('cx', 12), o.get('cy', 7), o.get('seed', 6), 5, .55); f = (1 - r) * o.get('bite', .9) + (n - .5) * 1.6
        return sstep(f, o.get('thr', .1), o.get('thr', .1) + o.get('soft', .03)) * self._front(z, o)
    def op_spatter(self, o):
        """Thrown water: drops stretched along their flight from an anchor, thinning with distance. a0..a1: degrees, 90 = up."""
        x, y, z = self.pt(o['at']); r = np.random.default_rng(o.get('seed', 2)); m = np.zeros((PH, PW), np.float32)
        for _ in range(o.get('n', 400)):
            a = math.radians(r.uniform(o.get('a0', 0), o.get('a1', 180))); q = o.get('r0', .05) + r.exponential(o.get('r', .1)); cx, cy = x + math.cos(a) * q * o.get('sx', 1), y - math.sin(a) * q + o.get('fall', .6) * q * q; s = r.uniform(.2, 1) ** 2 * o.get('size', .007) * math.exp(-q * .8) + .0008; l = s * r.uniform(1, o.get('stretch', 3)); b = l + .003
            ys, xs = slice(max(0, int((cy - b) * PH)), max(0, int((cy + b) * PH) + 1)), slice(max(0, int((cx - b) * PH)), max(0, int((cx + b) * PH) + 1)); u, v = U[ys, xs] - cx, V[ys, xs] - cy
            if not u.size: continue
            t = math.atan2(-math.sin(a) + 2 * o.get('fall', .6) * q, math.cos(a) * o.get('sx', 1)); p, w = u * math.cos(t) + v * math.sin(t), -u * math.sin(t) + v * math.cos(t); m[ys, xs] = np.maximum(m[ys, xs], sstep(-np.hypot(p / l, w / s), -1, -.75))
        return m * self._front(z, o)
    def op_bolt(self, o):
        """Electric arc between two anchors."""
        x, y, z = self.pt(o['at']); x2, y2, _ = self.pt(o['to']); r = np.random.default_rng(o.get('seed', 1)); m = np.zeros_like(U)
        for k in range(o.get('n', 3)):
            p = np.array([[x, y], [x2, y2]])
            for i in range(5): mid = (p[1:] + p[:-1]) / 2 + r.normal(0, .055 * o.get('jag', 1) * .55 ** i, (len(p) - 1, 2)) * np.hypot(x2 - x, y2 - y) * 2; q = np.empty((2 * len(p) - 1, 2)); q[::2] = p; q[1::2] = mid; p = q
            w = o.get('w', .004) * (1 if k == 0 else .5)
            for a, b in zip(p[:-1], p[1:]):
                l2 = max(((b - a) ** 2).sum(), 1e-9); x0, x1 = sorted((a[0], b[0])); y0, y1 = sorted((a[1], b[1])); ys = slice(max(0, int((y0 - .01) * PH)), int((y1 + .01) * PH) + 1); xs = slice(max(0, int((x0 - .01) * PH)), int((x1 + .01) * PH) + 1)
                if ys.stop <= ys.start or xs.stop <= xs.start: continue
                u, v = U[ys, xs], V[ys, xs]; t = np.clip(((u - a[0]) * (b[0] - a[0]) + (v - a[1]) * (b[1] - a[1])) / l2, 0, 1); dd = np.hypot(u - a[0] - t * (b[0] - a[0]), v - a[1] - t * (b[1] - a[1])); m[ys, xs] = np.maximum(m[ys, xs], sstep(-dd, -w, -w * .5))
        return m

# ---------------------------------------------------------------- separations
def separate(job, d):
    """Light pass + recipes -> coverage for each plate. Tones are cut into flat steps with a short screened ramp between them.
    Surfaces shaded with a screened tint climb a ladder (tint, solid spot, then key); saturated ones take a key screen before the key floods."""
    t = job['tone']; sh = job['spots'].index(job['shadow']); seed = zlib.crc32(job['id'].encode()) & 0xffff; rough = speck(1.6, seed) * .010 + speck(5, seed + 1) * .008 + (fbm(60, 34, seed + 2, 2) - .5) * .05 * t.get('rough', 1); L = d['L'] + rough
    s = sstep(L, t['lit'] - t['soft'], t['lit'] + t['soft'])[..., None]; sp = d['shd'] * (1 - s) + d['lit'] * s; glow = d['aux'][..., 0]
    k0, k1, mid = t['solid'], t['half'], t['mid']; e = t['ksoft']; m = 1 - sstep(L, k1 - e, k1 + e); lad = sstep(1 - np.abs(d['shd'][..., sh] * 2 - 1), .1, .5) * t.get('ladder', 1)
    key = mid * m * (1 - lad) + (1 - mid * (1 - lad)) * (1 - sstep(L, k0 - e, k0 + e)); key *= 1 - sstep(glow, .3, .6); sp[..., sh] = np.maximum(sp[..., sh], m * lad * (1 - glow))
    far = np.clip((d['z'] - job['haze']['near']) / max(job['haze']['far'] - job['haze']['near'], 1e-3), 0, 1) ** job['haze'].get('pow', 1); z = job['haze']
    # cut lines: where two shapes meet inside a shadow mass the knife leaves a sliver of light; in the light areas the key draws a line
    ln = job['line']; g = np.zeros((PH, PW), np.float32); a = d['a']; b = ln.get('w', 1)
    iz = 1 / np.clip(d['z'], .1, 1e6); idn = d['aux'][..., 1]
    for ax in (0, 1): g = np.maximum(g, np.abs(np.roll(iz, b, ax) + np.roll(iz, -b, ax) - 2 * iz) / iz * ln.get('z', 6)); g = np.maximum(g, np.abs(np.roll(idn, b, ax) - np.roll(idn, -b, ax)) * ln.get('id', 1.2)); g = np.maximum(g, np.abs(np.roll(d['n'], b, ax) - np.roll(d['n'], -b, ax)).sum(-1) * ln.get('n', .55))
    for q in (np.s_[:3], np.s_[-3:], np.s_[:, :3], np.s_[:, -3:]): g[q] = 0
    g = ndi.gaussian_filter(sstep(g, .35, .8), .7) * np.clip(1 - far * 1.3, 0, 1) * (1 - sstep(glow, .3, .6)); key = key * (1 - g * ln['dark'] * sstep(key, .5, .95)) ; key = np.maximum(key, d['aux'][..., 2]); wire = g * ln['light'] * (1 - sstep(key, .3, .6))
    if z.get('ink'):      # distance: the key plate thins out and a spot colour takes over the silhouettes
        i = job['spots'].index(z['ink']); sp[..., i] = np.maximum(sp[..., i] * (1 - far * z.get('wash', 0)), key * far * z.get('cov', 1)); rest = [j for j in range(3) if j != i]; sp[..., rest] *= (1 - far * z.get('wash', 0))[..., None]
    key = key * (1 - far * z.get('key', 1)); return np.stack([sp[..., 0], sp[..., 1], sp[..., 2], key]), wire

# ---------------------------------------------------------------- printing
def screen(c, i, kind='dot'):
    """Halftone. Flat 0 and 1 stay clean; everything between becomes dots (or engraved lines for the key when asked)."""
    a = math.radians(ANGLE[i]); p = PITCH[i] * SS / 2; x, y = U * PH, V * PH; u = (x * math.cos(a) + y * math.sin(a)) * 2 * math.pi / p; v = (-x * math.sin(a) + y * math.cos(a)) * 2 * math.pi / p
    s = .5 + .5 * np.cos(v) if kind == 'line' else .5 + .25 * (np.cos(u) + np.cos(v)); s = .04 + .92 * s; w = .11; return sstep(c, s - w, s + w) * (c > .015)
def press(pid, cache=CACHE, out=OUT):
    job, d = load(pid, cache); seed = zlib.crc32(pid.encode()) & 0xffff; r = np.random.default_rng(seed)
    sky = Sheet(job, d); sky.run(job['sky']); obj = Sheet(job, d); obj.c, wire = separate(job, d); a = sstep(d['a'], .35, .65); sky.c = sky.c * (1 - a) + obj.c * a; wire = wire * a; sky.put_wire(wire); sky.run(job['over'])
    paper = rgb(PAL['salt']); img = np.ones((PH, PW, 3), np.float32) * paper; fibre = speck(.9, 11) * .010 + speck(3.5, 12) * .008 + (fbm(9, 6, 13, 4) - .5) * .05; img *= (1 + fibre)[..., None]
    for i in range(4):
        c = np.clip(sky.c[i], 0, 1)
        if c.max() < .01: continue
        ang, mag = r.random() * 6.283, (r.uniform(3.2, 5.2) if i < 3 else 0); tw = r.uniform(-1, 1) * .0006 if i < 3 else 0      # register error in press pixels, plus a hair of skew
        if mag: c = ndi.affine_transform(c, [[1, tw], [-tw, 1]], offset=[mag * math.sin(ang) - tw * PW / 2, mag * math.cos(ang) + tw * PH / 2], order=1, mode='nearest')
        p = screen(c, i, job.get('kscreen', 'dot') if i == 3 else 'dot'); p = np.maximum(p, sstep(sky.wire, .3, .6)) if i == 3 else p
        mott = 1 - .07 * np.clip(fbm(26, 15, seed + 31 * i, 4) * 2 - .75, 0, 1) - .035 * np.clip(speck(1.1, seed + 5 * i), 0, 3); void = sstep(speck(1.25, seed + 77 + i) + .9 * (fbm(14, 8, seed + 99 + i, 3) - .5), 2.9 if i == 3 else 2.65, 3.3)      # roller mottle and pinholes
        p = p * mott * (1 - .75 * void); ink = rgb(PAL[job['spots'][i]] if i < 3 else PAL[job.get('key', 'ink')]); img *= 1 - p[..., None] * (1 - ink / paper)
    img = np.clip(img, 0, 1).reshape(H, SS, W, SS, 3).mean((1, 3)); im = Image.fromarray((img * 255 + .5).astype(np.uint8)); os.makedirs(out, exist_ok=True); indexed(im).save(f'{out}/{pid}.png', optimize=True); print('PRINTED', pid, os.path.getsize(f'{out}/{pid}.png') // 1024, 'KB'); return im

def indexed(im):
    """256-colour file without losing a spot ink that covers only a few pixels: colours vote with the square root of their count."""
    a = np.asarray(im); q = (a >> 2).astype(np.int32); key = (q[..., 0] << 12 | q[..., 1] << 6 | q[..., 2]).ravel(); u, n = np.unique(key, return_counts=True); c = (np.stack([u >> 12, u >> 6 & 63, u & 63], -1) * 4 + 2).astype(np.uint8); w = np.ceil(n ** .6).astype(int); c = np.repeat(c, w, 0); side = math.ceil(math.sqrt(len(c))); c = np.resize(c, (side, side, 3))
    return im.quantize(palette=Image.fromarray(c).quantize(256, Image.MEDIANCUT), dither=Image.NONE)

def sheet(ids, out, path, cols=4, cell=480):
    ims = [Image.open(f'{out}/{i}.png').convert('RGB').resize((cell, cell * 9 // 16), Image.LANCZOS) for i in ids]; rows = -(-len(ims) // cols); g = 8; s = Image.new('RGB', (cols * (cell + g) + g, rows * (cell * 9 // 16 + g) + g), (40, 44, 50))
    for n, im in enumerate(ims): s.paste(im, (g + n % cols * (cell + g), g + n // cols * (cell * 9 // 16 + g)))
    s.save(path)
ORDER = 'ebb_a ebb_b halyard toll storm pilings night_station chart marrow thermals gates lyle_office pylons flood ridge sluices tide float shore title_key'.split()
if __name__ == '__main__':
    q = argparse.ArgumentParser(); q.add_argument('ids', nargs='*'); q.add_argument('--out', default=OUT); q.add_argument('--cache', default=CACHE); q.add_argument('--sheet'); o = q.parse_args(); ids = ORDER if o.ids == ['all'] else o.ids
    for i in ids: press(i, o.cache, o.out)
    if o.sheet: sheet([i for i in ORDER if os.path.exists(f'{o.out}/{i}.png')], o.out, o.sheet)
