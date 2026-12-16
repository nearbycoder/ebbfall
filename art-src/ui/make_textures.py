"""Interface print textures for EBBFALL: paper grain, halftones, wear, contour backdrop, vignette, minimap blips.

Usage: python3 art-src/ui/make_textures.py [out dir]     (needs numpy, scipy, pillow)
Everything is synthesised here; nothing is sampled from photographs.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "../../game/Assets/Ebbfall/Resources/UI/Tex")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(41)

def save(name, rgb, alpha):
    h, w = alpha.shape
    im = np.zeros((h, w, 4), np.uint8)
    im[..., :3] = np.clip(np.broadcast_to(rgb, (h, w, 3)), 0, 255)
    im[..., 3] = np.clip(alpha * 255, 0, 255)
    Image.fromarray(im, "RGBA").save(os.path.join(OUT, name + ".png")); print(name, im.shape)

def blur(a, s): return gaussian_filter(a, s, mode="wrap")
def norm(a): return (a - a.mean()) / (a.std() + 1e-9)

def grain():
    """Tileable paper tooth: dark ink flecks and long pale fibres over a soft mottling. Alpha only, laid over any flat colour."""
    n = 512
    tooth = norm(blur(rng.standard_normal((n, n)), 0.7)); mottle = norm(blur(rng.standard_normal((n, n)), 22)); mid = norm(blur(rng.standard_normal((n, n)), 4))
    fibre = np.zeros((n, n))
    for _ in range(150):
        x, y, a, l = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(0, np.pi), rng.uniform(8, 34); bend = rng.uniform(-0.03, 0.03)
        for _s in range(int(l * 2)):
            fibre[int(y) % n, int(x) % n] = max(fibre[int(y) % n, int(x) % n], 1); x += np.cos(a) * 0.5; y += np.sin(a) * 0.5; a += bend
    fibre = np.clip(blur(fibre, 0.6) * 1.6, 0, 1)
    flecks = np.clip(blur((rng.random((n, n)) > 0.9985).astype(float), 0.75) * 4, 0, 1)
    v = 0.030 * tooth + 0.020 * mid + 0.022 * mottle + 0.34 * flecks - 0.10 * fibre
    dark = np.clip(v, 0, 1); light = np.clip(-v, 0, 1)
    a = np.maximum(dark, light * 0.9); rgb = np.where((dark > light)[..., None], np.array([44, 34, 26]), np.array([255, 252, 244]))
    save("grain", rgb, a)

def dots(h, w, cell, level, angle=45.0):
    """Antialiased halftone: level 0..1 per pixel sets the dot radius."""
    y, x = np.mgrid[0:h, 0:w].astype(float); t = np.deg2rad(angle); u = (x * np.cos(t) + y * np.sin(t)) / cell; v = (-x * np.sin(t) + y * np.cos(t)) / cell
    du = u - np.floor(u) - 0.5; dv = v - np.floor(v) - 0.5; r = np.sqrt(du * du + dv * dv) * cell
    rad = np.sqrt(np.clip(level, 0, 1) / np.pi) * cell * 1.28
    return np.clip(rad - r + 0.5, 0, 1) * (level > 0.004)

def halftones():
    c = 8 * np.sqrt(2); h, w = 384, 512   # 45 degree screen repeats every 8*k px horizontally
    ramp = np.linspace(0, 1, h)[:, None] ** 1.25 * np.ones((1, w)); save("halftone_fade", (255, 255, 255), dots(h, w, c, ramp * 0.78))
    n = 256; save("halftone_flat", (255, 255, 255), dots(n, n, c, np.full((n, n), 0.16)))

def wear():
    """Missing ink on a rubber stamp: laid over the stamp in the colour of the paper underneath."""
    h, w = 512, 1024; big = norm(blur(rng.standard_normal((h, w)), 26)); mid = norm(blur(rng.standard_normal((h, w)), 5)); fine = norm(blur(rng.standard_normal((h, w)), 1.1))
    v = 0.55 * big + 0.5 * mid + 0.75 * fine
    save("wear", (255, 255, 255), np.clip((v - 1.15) * 1.6, 0, 1) * 0.92)

def field(h, w, seed, scale):
    """Smooth sea-bed relief: band-limited noise, so contours flow like sediment rather than following a lattice."""
    r = np.random.default_rng(seed); out = np.zeros((h, w))
    for sigma, amp in ((scale, 1.0), (scale * 0.45, 0.34), (scale * 0.2, 0.07)): out += norm(gaussian_filter(r.standard_normal((h, w)), sigma, mode="wrap")) * amp
    return out

def lines(f, step, width):
    """Contour lines of constant width, antialiased from the field gradient."""
    gy, gx = np.gradient(f); g = np.sqrt(gx * gx + gy * gy) + 1e-6; d = np.abs((f / step) - np.round(f / step)) * step / g
    return np.clip(width / 2 + 0.5 - d, 0, 1)

def contours():
    h, w = 1152, 2048; f = field(h, w, 12, 120)
    a = lines(f, 0.16, 1.3) * 0.50; a = np.maximum(a, lines(f, 0.80, 2.4) * 0.95); save("contours", (255, 255, 255), a)

def vignette():
    """Halftone that thickens toward the edges: used for low hull warnings."""
    h, w = 720, 1280; y, x = np.mgrid[0:h, 0:w]; nx = np.abs(x / w * 2 - 1); ny = np.abs(y / h * 2 - 1)
    d = (nx ** 5 + ny ** 4) ** (1 / 4.5); lvl = np.clip((d - 0.72) / 0.36, 0, 1) ** 1.35
    a = np.maximum(dots(h, w, 11.0, lvl * 0.85), np.clip((d - 0.80) / 0.5, 0, 1) ** 1.2 * 0.55); save("vignette", (255, 255, 255), a)

def blips():
    """4 x 2 atlas of 64 px shapes for the plotting table: arrowhead, square, diamond, ring, cross, dot, triangle up, chevron."""
    s, k = 64, 4; n = s * k; y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
    def tri(px, py): return (py < 0.62) & (py > -0.72) & (np.abs(px) < (0.62 - py) * 0.46 + 0.0)
    r = np.hypot(x, y); shapes = [
        (x < 0.74) & (np.abs(y) < (0.74 - x) * 0.5) & (x > -0.62 + 0.38 * (1 - np.abs(y) / 0.68)),
        (np.abs(x) < 0.5) & (np.abs(y) < 0.5), (np.abs(x) + np.abs(y)) < 0.78, (r < 0.8) & (r > 0.58),
        ((np.abs(x - y) < 0.24) | (np.abs(x + y) < 0.24)) & (np.abs(x) < 0.62) & (np.abs(y) < 0.62), r < 0.52,
        tri(x, -y), (np.abs(np.abs(x) - (0.35 - y) * 0.9) < 0.2) & (np.abs(x) < 0.75)]
    atlas = np.zeros((2 * s, 4 * s))
    for i, m in enumerate(shapes): atlas[(i // 4) * s:(i // 4 + 1) * s, (i % 4) * s:(i % 4 + 1) * s] = m.reshape(s, k, s, k).mean((1, 3))
    save("blips", (255, 255, 255), atlas)

def glow():
    n = 256; y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1; save("glow", (255, 255, 255), np.clip(1 - np.hypot(x, y), 0, 1) ** 2)

def scrim():
    """Left-to-right shade behind the title menu: solid under the type, gone before it reaches the subject of the key art."""
    h, w = 8, 512; x = np.linspace(0, 1, w); a = np.where(x < 0.45, 1, 0.5 + 0.5 * np.cos(np.clip((x - 0.45) / 0.55, 0, 1) * np.pi)) ; save("scrim", (255, 255, 255), np.tile(a, (h, 1)))

for f in (scrim, grain, halftones, wear, contours, vignette, blips, glow): f()
