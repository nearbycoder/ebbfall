"""Tileable data texture used by the terrain, water and weather shaders.

R: soft fractal noise   G: caustic light web   B: lacy foam bubbles   A: fine grain
Stored as a PNG inside a .bytes file so Unity loads it verbatim (linear, uncompressed) instead of importing it as colour art.
Run: python3 art-src/fx/noise.py
"""
import os, io
import numpy as np
from PIL import Image

N = 512
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../game/Assets/Ebbfall/Resources/Art/FX/noise.bytes')
rng = np.random.default_rng(41)

def spectral(beta, lo=1, hi=N // 2, seed=0):
    """Periodic noise with a 1/f^beta spectrum, rank-equalised so every value is equally common."""
    r = np.random.default_rng(seed); f = np.fft.fft2(r.standard_normal((N, N)))
    k = np.hypot(*np.meshgrid(np.fft.fftfreq(N) * N, np.fft.fftfreq(N) * N)); k[0, 0] = 1
    f *= np.where((k >= lo) & (k <= hi), k ** -beta, 0)
    v = np.real(np.fft.ifft2(f)); return (v - v.min()) / (v.max() - v.min())

def equalise(v):
    o = np.argsort(v.ravel()); r = np.empty(N * N, np.float32); r[o] = np.linspace(0, 1, N * N); return r.reshape(N, N)

def worley(points, warp=None):
    """Distance to nearest and second nearest periodic feature point, in units of mean spacing."""
    y, x = np.mgrid[0:N, 0:N].astype(np.float32) / N
    if warp is not None: x = x + warp[0]; y = y + warp[1]
    d1 = np.full((N, N), 9., np.float32); d2 = d1.copy()
    for px, py in points:
        dx = np.abs((x - px + .5) % 1 - .5); dy = np.abs((y - py + .5) % 1 - .5); d = np.sqrt(dx * dx + dy * dy)
        m = d < d1; d2 = np.where(m, d1, np.minimum(d2, d)); d1 = np.where(m, d, d1)
    s = np.sqrt(len(points)); return d1 * s, d2 * s

def jitter(n, seed):
    r = np.random.default_rng(seed); g = (np.stack(np.meshgrid(np.arange(n), np.arange(n)), -1).reshape(-1, 2) + r.random((n * n, 2))) / n; return g

soft = equalise(spectral(1.55, 1, 90, 1)) * .75 + equalise(spectral(1.1, 6, 200, 2)) * .25
w = (spectral(1.8, 1, 20, 3) - .5, spectral(1.8, 1, 20, 4) - .5)

# Caustics: light gathers on the borders between wave lenses; two lens sizes, bent by slow swell.
a1, a2 = worley(jitter(7, 5), (w[0] * .12, w[1] * .12)); b1, b2 = worley(jitter(11, 6), (w[1] * .10, -w[0] * .10))
web = np.exp(-((a2 - a1) * 5.5) ** 1.15) + .6 * np.exp(-((b2 - b1) * 5.0) ** 1.15); web = np.clip(web / web.max() * 1.25, 0, 1) ** 1.2

# Foam: bubbles of three sizes; the film between them is what stays white.
foam = np.zeros((N, N), np.float32)
for n, wt, s in ((9, .55, 7), (20, .75, 8), (44, .6, 9)):
    d1, d2 = worley(jitter(n, s), (w[0] * .05, w[1] * .05)); foam = np.maximum(foam, wt * np.clip(1 - (d2 - d1) * 2.6, 0, 1) ** 1.6)
foam = foam * (.45 + .8 * equalise(spectral(1.5, 2, 60, 10))); foam = np.clip(foam / np.percentile(foam, 99.7), 0, 1)

grain = equalise(spectral(.25, 8, 256, 11))
img = np.stack([soft, web, foam, grain], -1); img = (np.clip(img, 0, 1) * 255 + .5).astype(np.uint8)
buf = io.BytesIO(); Image.fromarray(img, 'RGBA').save(buf, 'PNG', optimize=True); open(OUT, 'wb').write(buf.getvalue())
print('noise', len(buf.getvalue()) // 1024, 'KB')
if os.environ.get('PREVIEW'): Image.fromarray(np.concatenate([img[..., i] for i in range(4)], 1)).save(os.environ['PREVIEW'])
