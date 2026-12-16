"""Wear for flat stencil masks: warped edges, flaked gaps, scratches, thin paint. numpy only.

All lengths are in output pixels; `k` is the supersampling the mask was drawn at. Every field is periodic and seeded,
so a rebuild gives the same file."""
import numpy as np

def ss(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def field(shape, wl, rng, oct=3, gain=.55):
    """Fractal noise with mean 0 and unit deviation; wl is the longest wavelength in samples."""
    h, w = shape; fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]; f = np.hypot(fy, fx); out = np.zeros(shape)
    for o in range(oct):
        c = 2 ** o / wl; band = np.exp(-((f - c * .75) / (c * .38)) ** 2); z = np.fft.irfft2(np.fft.rfft2(rng.normal(size=shape)) * band, s=shape); out += z / (z.std() + 1e-9) * gain ** o
    return out / out.std()

def blur(a, s):
    h, w = a.shape; p = int(s * 3) + 1; b = np.pad(a, p); fy, fx = np.fft.fftfreq(b.shape[0])[:, None], np.fft.rfftfreq(b.shape[1])[None]
    return np.fft.irfft2(np.fft.rfft2(b) * np.exp(-2 * (np.pi * s) ** 2 * (fy ** 2 + fx ** 2)), s=b.shape)[p:p + h, p:p + w]

def sample(a, y, x):
    """Bilinear lookup with clamped borders."""
    h, w = a.shape; y = np.clip(y, 0, h - 1.001); x = np.clip(x, 0, w - 1.001); i, j = y.astype(int), x.astype(int); u, v = y - i, x - j
    return (a[i, j] * (1 - u) + a[i + 1, j] * u) * (1 - v) + (a[i, j + 1] * (1 - u) + a[i + 1, j + 1] * u) * v

def chips(shape, size, rng):
    """Random value per cell of a jittered grid (angular, like paint that lets go in flakes); cell borders are roughened."""
    h, w = shape; gy, gx = int(h / size) + 3, int(w / size) + 3; py, px = rng.random((gy, gx)), rng.random((gy, gx)); val = rng.random((gy, gx)); y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    y = y + field(shape, size * 1.1, rng, 2) * size * .16; x = x + field(shape, size * 1.1, rng, 2) * size * .16; y, x = y / size + 1, x / size + 1; iy, ix = np.floor(y).astype(int), np.floor(x).astype(int); best = np.full(shape, 9.0); out = np.zeros(shape)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            a, b = np.clip(iy + dy, 0, gy - 1), np.clip(ix + dx, 0, gx - 1); d = (y - a - py[a, b]) ** 2 + (x - b - px[a, b]) ** 2; m = d < best; best[m] = d[m]; out[m] = val[a, b][m]
    return out

def scratch(shape, rng, n, width, k):
    """Long shallow scores, each slightly bent and lifting off towards its ends."""
    h, w = shape; y, x = np.mgrid[0:h, 0:w].astype(np.float32); out = np.zeros(shape); lean = rng.uniform(-.6, .6)
    for _ in range(n):
        a = lean + rng.normal(0, .18) + (np.pi / 2 if rng.random() < .2 else 0); cx, cy = rng.uniform(.1, .9) * w, rng.uniform(.1, .9) * h; L = rng.uniform(.18, .55) * w; c, s = np.cos(a), np.sin(a); u = (x - cx) * c + (y - cy) * s; v = -(x - cx) * s + (y - cy) * c + (u / L) ** 2 * rng.normal(0, 4) * k
        out = np.maximum(out, np.clip(1.2 - np.abs(v) / (width * k * rng.uniform(.35, .6)), 0, 1) * ss(1 - np.abs(u) / L, 0, .35))
    return out

def stencil(a, seed, k=4, amount=1.0, edge=.40):
    """a: crisp coverage 0..1 at k samples per output pixel. Returns worn coverage at the same size."""
    rng = np.random.default_rng(seed); sh = a.shape; y, x = np.mgrid[0:sh[0], 0:sh[1]].astype(np.float32)
    a = sample(a, y + (field(sh, 17 * k, rng, 3) * .62 + field(sh, 4 * k, rng, 2) * .26) * k * edge, x + (field(sh, 17 * k, rng, 3) * .62 + field(sh, 4 * k, rng, 2) * .26) * k * edge)   # hand-held stencil, paint creeping under it
    b = blur(a, .50 * k); a = ss(b + .07 * field(sh, 3.2 * k, rng, 3) * (4 * b * (1 - b)), .5 - .20, .5 + .20) if edge else a
    deep = ss(blur(a, 3.2 * k), .52, 1.0)                                                         # 0 at the edge, 1 well inside a solid area
    patch = field(sh, 46 * k, rng, 2); p = (.006 + .17 * ss(patch, .55, 2.3)) * (1.45 - .75 * deep) * amount * (.30 + .70 * ss(blur(a, 4.5 * k), .18, .55)); nick = .075 * (1 - ss(deep, .0, .35)) * ss(patch, -1.2, 1.2) * amount
    lost = np.maximum(chips(sh, 4.2 * k, rng) < p, chips(sh, 1.8 * k, rng) < p * 1.3 + nick).astype(float); fine = ss(field(sh, 2.6 * k, rng, 3) + .45 * patch, 2.5, 2.9) * amount; lost = np.maximum(blur(lost, .22 * k), fine)
    sc = scratch(sh, rng, int(round(3 * amount)), .95, k) * ss(field(sh, 7 * k, rng, 2), -1.1, .2)
    tooth = field(sh, 1.7 * k, rng, 2); rub = ss(field(sh, 34 * k, rng, 4), -.2, 2.2); thin = 1 - amount * (.42 * rub * ss(tooth, .1, 1.5) + .06 * ss(tooth, .4, 2))      # paint rubbed thin: the tooth of the plate comes through
    dust = (chips(sh, 1.05 * k, rng) < .028 * ss(blur(a, 2.4 * k), .02, .40) * amount) * .34 * (a < .1)                          # a little overspray just outside
    return np.clip(a * (1 - lost) * (1 - .80 * sc) * thin + blur(dust, .25 * k), 0, 1)
