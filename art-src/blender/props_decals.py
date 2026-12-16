"""Flat ground decals (scorch, crater, tracks, oil, salt, paint). Plain Python: python3 art-src/blender/props_decals.py [ids...]
They are rotated freely at runtime, so nothing here has a light direction: shading is radial or purely tonal."""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); OUT = os.path.join(ROOT, 'game/Assets/Ebbfall/Resources/Art/Props'); FONT = os.path.join(ROOT, 'game/Assets/Ebbfall/Resources/UI/Fonts/BigShouldersDisplay-Black.ttf'); PPU = 64; SS = 3

def lin(h): h = h.lstrip('#'); v = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]); return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
class Pad:
    """Canvas in world units, y up, origin in the centre. Colour is linear, alpha straight."""
    def __init__(s, w, h, seed): s.w, s.h, s.seed = w, h, seed; s.W, s.H = round(w * PPU * SS), round(h * PPU * SS); s.x = ((np.arange(s.W) + .5) / s.W - .5)[None] * w; s.y = -((np.arange(s.H) + .5) / s.H - .5)[:, None] * h; s.r = np.hypot(s.x, s.y); s.a = np.arctan2(s.y, s.x) + 0 * s.x; s.c = np.zeros((s.H, s.W, 3)); s.al = np.zeros((s.H, s.W)); s.k = 0
    def noise(s, wave, fall=1.5):
        s.k += 1; g = np.random.default_rng(s.seed * 97 + s.k); fy = np.fft.fftfreq(s.H, s.h / s.H)[:, None]; fx = np.fft.fftfreq(s.W, s.w / s.W)[None]; f = np.hypot(fx, fy); f0 = 1 / wave; flt = np.where(f < f0 * .35, 0, 1 / (1 + (f / f0) ** (2 * fall + 1)) ** .5 / (1 + (f0 / np.maximum(f, 1e-6)) ** 4)); n = np.real(np.fft.ifft2(np.fft.fft2(g.standard_normal((s.H, s.W))) * flt)); return n / n.std()
    def over(s, col, al):
        al = np.clip(al, 0, 1); col = lin(col) if isinstance(col, str) else col; out = al + s.al * (1 - al); s.c = (col * al[..., None] + s.c * (s.al * (1 - al))[..., None]) / np.maximum(out, 1e-6)[..., None]; s.al = out
    def mask(s, draw):
        """White-on-black drawing in world units through PIL. draw(d, P) where P maps world to pixels."""
        im = Image.new('L', (s.W, s.H)); d = ImageDraw.Draw(im); q = PPU * SS; draw(d, lambda x, y: ((x + s.w / 2) * q, (s.h / 2 - y) * q)); return np.asarray(im, float) / 255
    def save(s, pid, extra=None):
        e = np.minimum(np.minimum(s.x + s.w / 2, s.w / 2 - s.x), np.minimum(s.y + s.h / 2, s.h / 2 - s.y)); al = s.al * ss(0, .06, e); n = SS; H, W = s.H // n, s.W // n; A = al[:H * n, :W * n].reshape(H, n, W, n).mean((1, 3)); C = (s.c * al[..., None])[:H * n, :W * n].reshape(H, n, W, n, 3).mean((1, 3)) / np.maximum(A, 1e-5)[..., None]
        seen = A > .004; mean = C[seen].mean(0); C[~seen] = mean; C = np.where(C <= .0031308, C * 12.92, 1.055 * np.clip(C, 0, 1) ** (1 / 2.4) - .055); im = np.dstack([C, A]); Image.fromarray(np.uint8(np.clip(im, 0, 1) * 255 + .5)).save(f'{OUT}/{pid}.png', optimize=True); json.dump(dict(id=pid, ppu=PPU, w=s.w, h=s.h, lift=0.0, solid=None, hp=0, states=[], flat=True, **(extra or {})), open(f'{OUT}/{pid}.json', 'w'), indent=1); print('SAVED', pid, W, H)
def paint(p, col, m, wear=.5, seed=0):
    """Old road paint: worn through in lanes, cracked into scales, chipped at the edges, ground in with dirt."""
    n = p.noise(.5, 1.0) * .6 + p.noise(.07, 1.0) * .55 + .45 * p.noise(1.8); g = p.noise(.04, .8); scale_ = ss(.0, .10, np.abs(p.noise(.16, 2.2))); al = m * ss(-1.15 + wear * 1.7, -.55 + wear * 1.7, n) * (.35 + .65 * scale_) * ss(-2.2, -.8, g); p.over(lin(col) * (1 + .12 * p.noise(.3, 1) + .06 * g)[..., None], al * .84); p.over('#4A4036', al * .42 * ss(-.2, 1.4, p.noise(.7, 1.2)))
def cracks(p, wave, width, al, col='#2B2723'): p.over(col, al * (1 - ss(width * .5, width, np.abs(p.noise(wave, 2.4)))) * ss(-.5, .5, p.noise(wave * 2.2, 2)))

def rays(p, counts, seed=0):
    """Star-burst profile around the centre, 0..1, seamless in angle."""
    out = 0
    for n in counts: g = np.random.default_rng(n + seed).random(n); t = np.mod(p.a / (2 * math.pi) * n, n); i = t.astype(int) % n; f = t - np.floor(t); f = f * f * (3 - 2 * f); out = out + (g[i] * (1 - f) + g[(i + 1) % n] * f) / len(counts)
    return out
def scorch():
    p = Pad(4, 4, 3); ray = rays(p, (11, 23, 47)); fine = p.noise(.1, .9); R = 1.15 + 1.5 * (ray - .42) + .08 * p.noise(.5, 2.5); d = p.r / np.maximum(R, .35); p.over('#3A2E24', .7 * (1 - ss(.55, 1.15, d)) * ss(-2.2, .4, fine + .5)); p.over('#15110F', .93 * (1 - ss(.28, .98, d + .05 * fine))); p.over('#75675A', .6 * (1 - ss(.0, .42, p.r + .12 * p.noise(.3))) * ss(-.4, 1.0, p.noise(.16))); sp = p.noise(.045, .8); p.over('#14100E', .8 * ss(2.2, 2.7, sp) * (1 - ss(1.3, 1.9, p.r))); p.save('decal_scorch')
def crater():
    """Shell hole: slumped dark bowl, burnt throat, clods and powder thrown out along the blast rays."""
    p = Pad(4.5, 4.5, 5); n, fi = p.noise(.16, 1.2), p.noise(.05, .8); R = 1.12 * (1 + .07 * p.noise(1.0, 2.2) + .025 * p.noise(.3, 1.5)); d = p.r / R; ray = rays(p, (9, 19, 41)); far = np.clip(ray - .28, 0, 1)
    p.over(lin('#9F8F77') * (1 + .10 * n)[..., None], (1 - ss(1.0, 1.15 + 1.5 * far, d)) * .70 * ss(-1.7, .2, n + 1.1 - .7 * d)); p.over('#3A2F26', .62 * ss(.50, .72, ray) * (1 - ss(1.1, 1.95, d)) * ss(.9, 1.1, d) * ss(-1.6, .4, n))
    p.over(lin('#62513E') * (1 + .20 * n + .10 * fi)[..., None], (1 - ss(.92, 1.02, d + .035 * n)) * .96); step = np.mod(d * 4.2 + .35 * p.noise(.7, 2) + .2 * n, 1); p.over('#3A2D22', .45 * np.exp(-((step - .5) / .16) ** 2) * ss(.35, .6, d) * (1 - ss(.9, 1.0, d))); p.over('#83705A', .35 * np.exp(-((step - .78) / .12) ** 2) * ss(.40, .65, d) * (1 - ss(.9, 1.0, d))); p.over('#3B2E23', .60 * ss(.52, .78, rays(p, (17, 37), 3)) * (1 - ss(.85, 1.0, d))); p.over('#211A15', (1 - ss(.12, .72, d + .10 * n + .25 * (ray - .5))) * .90); p.over('#14100E', (1 - ss(.0, .38, d + .06 * n)) * .85)
    lip = np.exp(-((d - 1.04 - .02 * n) / .055) ** 2); p.over('#A99A81', .65 * lip * ss(-.9, .7, n + p.noise(.35))); p.over('#231B15', .70 * np.exp(-((d - .94 - .015 * n) / .035) ** 2) * ss(-1.2, .5, p.noise(.4)))
    for wave, lo, hi, reach in ((.13, 1.25, 1.45, 1.75), (.065, 1.55, 1.8, 2.0)):                        # clods: broken lumps with a dark foot, no two alike
        c = p.noise(wave, 1.1) + .35 * p.noise(wave * .4, .9) + 1.1 * (far - .22); zone = ss(.98, 1.08, d) * (1 - ss(reach * .72, reach, d)); p.over('#2A211A', .60 * ss(lo - .30, hi - .15, c) * zone); p.over(lin('#7A6A55') * (1 + .16 * fi)[..., None], ss(lo, hi, c) * zone * .95)
    p.save('decal_crater')
def tracks():
    p = Pad(6, 2.5, 7); wob = .06 * np.sin(p.x * .9 + .5) + .03 * np.sin(p.x * 2.1); fade = ss(0, 1.1, p.x + 3) * ss(0, 1.1, 3 - p.x) * (.55 + .45 * ss(-1.2, .6, p.noise(1.4, 4)))
    for s in (-1, 1): v = p.y - wob - s * .78; strip = 1 - ss(.2, .24, np.abs(v)); cl = ss(.1, .3, np.abs(np.mod((p.x + np.abs(v) * .55) / .17, 1) - .5)); n = p.noise(.12, 1); p.over('#6A5845', strip * fade * (.5 + .3 * cl) * ss(-2.6, -.6, n)); p.over('#B5A68B', fade * .42 * np.exp(-((np.abs(v) - .265) / .035) ** 2) * ss(-1.2, .6, n)); p.over('#3E3228', strip * fade * .5 * ss(.28, .4, np.abs(np.mod((p.x + np.abs(v) * .55) / .17, 1) - .5)))
    p.save('decal_tracks')
def oil():
    p = Pad(3.5, 3.5, 9); f = 1.12 - p.r + .24 * p.noise(1.2, 5) + .012 * p.noise(.2, 3); al = ss(.0, .045, f); p.over('#3A3026', ss(-.3, .03, f + .07 * p.noise(.15)) * .55); p.over('#141418', al * .95); hue = .55 * p.noise(1.4, 5) + f * 1.6; sheen = al * ss(.12, .5, f) * ss(-.6, .9, p.noise(1.2, 5)); [p.over(c, sheen * .2 * np.exp(-((np.mod(hue, 2.0) - h) / .35) ** 2)) for c, h in (('#4A3C58', .4), ('#2E5358', .95), ('#6E5A34', 1.5))]
    p.over('#8D9494', al * .32 * np.exp(-((f - .13) / .022) ** 2) * ss(.1, 1.2, p.noise(.9, 4))); g = np.random.default_rng(2)
    for a, q in zip(g.random(9) * 6.28, g.uniform(1.12, 1.6, 9)): x, y, r = math.cos(a) * q, math.sin(a) * q, g.uniform(.015, .050); p.over('#17161A', .85 * (1 - ss(r * .6, r, np.hypot((p.x - x) * math.cos(a) + (p.y - y) * math.sin(a), 1.9 * ((p.y - y) * math.cos(a) - (p.x - x) * math.sin(a))) * .72 + .006 * p.noise(.06, 1))))
    p.save('decal_oil')
def salt_ring():
    p = Pad(5.5, 5.5, 11); w = p.r + .2 * p.noise(1.8, 2.6) + .04 * p.noise(.3, 1.5); n = p.noise(.1, .9); p.over('#8F8069', .38 * (1 - ss(1.7, 2.15, w)));
    for R, wd, a in ((2.1, .09, .95), (1.84, .045, .7), (1.5, .07, .8), (1.22, .035, .55), (.85, .05, .6), (.4, .1, .5)): p.over(lin('#D2C9B7') * (1 + .06 * n)[..., None], a * np.exp(-((w - R - .03 * np.sin(p.a * 7 + R * 9)) / wd) ** 2) * ss(-1.9, -.1, n + .6 * p.noise(.7)))
    p.over('#C9BFAC', .62 * (1 - ss(.2, 2.1, w)) * ss(.2, 1.5, p.noise(.4, 1.2))); p.over('#DAD1C0', .85 * ss(1.9, 2.6, p.noise(.06, .8)) * (1 - ss(1.9, 2.5, w))); p.save('decal_salt_ring')
def arrow():
    p = Pad(3.5, 2.25, 13); m = p.mask(lambda d, P: d.polygon([P(*q) for q in ((-1.5, -.26), (.35, -.26), (.35, -.8), (1.5, 0), (.35, .8), (.35, .26), (-1.5, .26))], fill=255)); cut = p.mask(lambda d, P: [d.polygon([P(*q) for q in ((x, -.3), (x + .12, -.3), (x + .32, .3), (x + .2, .3))], fill=255) for x in (-1.15, -.5)]); paint(p, '#8F8673', ss(.02, .4, np.maximum.reduce([np.roll(np.roll(m * (1 - cut), dy, 0), dx, 1) for dx in (-14, 0, 14) for dy in (-14, 0, 14)])), .3); paint(p, '#79402E', m * (1 - cut), .25); p.over('#9C8D74', p.al * .40 * ss(.2, 1.6, p.noise(.5, 1.2))); p.save('decal_paint_arrow')
def helipad():
    p = Pad(7.5, 7.5, 15); R = p.r; n = p.noise(.8, 1.4); g = p.noise(.06, .9); p.over(lin('#716F69') * (1 + .07 * n + .035 * g)[..., None], (1 - ss(3.5, 3.56, R)) * .96); seam = np.minimum(np.abs(np.mod(p.x + .9, 1.8) - .9) + 0 * p.y, np.abs(np.mod(p.y + .9, 1.8) - .9) + 0 * p.x); p.over('#3A3935', (1 - ss(.012, .03, np.abs(seam - 0.0))) * (1 - ss(3.5, 3.55, R)) * .75); p.over('#4B4A45', .6 * np.exp(-((R - 3.5) / .05) ** 2)); paint(p, '#3D4868', ss(2.72, 2.75, R) * (1 - ss(3.2, 3.23, R)), .18); paint(p, '#A09E95', ss(3.25, 3.27, R) * (1 - ss(3.36, 3.38, R)), .25); paint(p, '#A09E95', ss(2.56, 2.58, R) * (1 - ss(2.67, 2.69, R)), .25)
    f = lambda d, P: [d.rectangle([P(-1.25, 1.5), P(-.65, -1.5)], fill=255), d.rectangle([P(.65, 1.5), P(1.25, -1.5)], fill=255), d.rectangle([P(-1.0, .3), P(1.0, -.3)], fill=255)]; paint(p, '#A09E95', p.mask(f), .22); tick = p.mask(lambda d, P: [d.polygon([P(math.cos(t + o) * r, math.sin(t + o) * r) for o, r in ((-.04, 2.75), (.04, 2.75), (.04, 3.2), (-.04, 3.2))], fill=255) for t in np.arange(8) * math.pi / 4]); paint(p, '#A09E95', tick, .2); p.over('#2A2724', .4 * ss(.2, 1.6, p.noise(1.3)) * (1 - ss(1.0, 2.2, R))); wind = p.noise(1.9, 1.5); lee = .5 + .5 * (p.x - p.y) / np.maximum(R, .4) * .7; p.over('#9C8D74', .88 * ss(1.15, 2.35, .55 * wind + 1.9 * ss(1.6, 3.6, R) * (.45 + .75 * lee) + .28 * g) * (1 - ss(3.4, 3.6, R))); p.over('#9C8D74', .30 * ss(-.2, 1.8, p.noise(1.2, 1.3) + .5 * g) * (1 - ss(3.4, 3.6, R))); cracks(p, 1.5, .022, .85 * (1 - ss(3.4, 3.55, R))); cracks(p, .5, .03, .35 * (1 - ss(3.4, 3.55, R))); sp = p.noise(1.1, 1.8); p.over('#1F1B18', .50 * ss(1.6, 2.6, sp) * (1 - ss(3.3, 3.5, R))); p.over('#5A3A28', .35 * ss(1.0, 2.2, p.noise(.35, 1.2)) * (1 - ss(3.3, 3.5, R))); p.al *= 1 - ss(3.40, 3.50, R + .10 * np.maximum(0, p.noise(.35, 1.2))); p.save('decal_helipad')
def cordon():
    p = Pad(4, 4, 17); rr = lambda x, y, w, h: (lambda d, P: d.rounded_rectangle([P(x - w / 2, y + h / 2), P(x + w / 2, y - h / 2)], radius=.07 * PPU * SS, fill=255)); cob, wh = '#3D4868', '#9D9B92'; ring = p.mask(lambda d, P: d.rounded_rectangle([P(-1.8, 1.8), P(1.8, -1.8)], radius=.2 * PPU * SS, fill=255)) - p.mask(lambda d, P: d.rounded_rectangle([P(-1.68, 1.68), P(1.68, -1.68)], radius=.12 * PPU * SS, fill=255)); paint(p, wh, ring, .22)
    for i, (x, y) in enumerate(((-.36, .22), (-.02, .45), (.32, .68))): m = p.mask(rr(x, y, 1.0, 1.24)); paint(p, (cob, wh, cob)[i], m, .22)
    lines = sum(p.mask(rr(.32, .68 + q, .64, .09)) for q in (.34, .1, -.14)); paint(p, wh, lines, .2); fo = ImageFont.truetype(FONT, round(.82 * PPU * SS)); m = p.mask(lambda d, P: d.text(P(0, -1.12), 'CORDON', font=fo, fill=255, anchor='mm')); paint(p, wh, m, .12); p.over('#9C8D74', p.al * .45 * ss(.2, 1.6, p.noise(.6, 1.2))); p.save('decal_cordon_mark')
ALL = dict(decal_scorch=scorch, decal_crater=crater, decal_tracks=tracks, decal_oil=oil, decal_salt_ring=salt_ring, decal_paint_arrow=arrow, decal_helipad=helipad, decal_cordon_mark=cordon)
if __name__ == '__main__': [ALL[i]() for i in (sys.argv[1:] or ALL)]
