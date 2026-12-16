"""The press: cuts maquette measurements into flat shapes, rasterises SVG artwork in separation space through
headless Chrome, and prints the plates with halftone, misregistration, ink texture and paper grain.

Separation space: a colour rgb(k, a, b) is not a colour but three ink coverages (key ink, second ink, third ink), 0-255.
One opaque shape therefore knocks out all three plates below it, exactly as a cut stencil would.
"""
import math, os, subprocess, tempfile, time
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WORK = os.path.join(ROOT, ".work", "portraits")
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
os.makedirs(WORK, exist_ok=True)

PAL = dict(ink="#14202B", deep="#0D1620", salt="#F1E9DA", bone="#D9CDB6", rust="#D9532C", brass="#E0A33A", tide="#1E8C8A", foam="#8FD3C8", cobalt="#3E5BD9", ceramic="#E8EDF2")
def rgb(h): h = PAL.get(h, h).lstrip("#"); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


# ---------------------------------------------------------------- small image maths (no scipy on purpose)
def blur(a, s):
    """Gaussian-ish blur: three box passes, float, edge-clamped."""
    if s <= 0: return a
    r = max(1, int(round(s * 0.97)))
    for ax in (0, 1):
        for _ in range(3):
            pad = [(0, 0)] * a.ndim; pad[ax] = (r + 1, r)
            c = np.cumsum(np.pad(a, pad, mode="edge"), axis=ax, dtype=np.float64)
            n = a.shape[ax]; w = 2 * r + 1
            hi = np.take(c, np.arange(w, w + n), axis=ax); lo = np.take(c, np.arange(0, n), axis=ax)
            a = ((hi - lo) / w).astype(np.float32)
    return a

def noise(h, w, cell, seed, octaves=3):
    rng = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); amp = 1; tot = 0
    for o in range(octaves):
        c = max(1, cell / 2 ** o); gh, gw = int(h / c) + 3, int(w / c) + 3
        g = Image.fromarray(rng.random((gh, gw), np.float32)).resize((int(gw * c) + 1, int(gh * c) + 1), Image.BICUBIC)
        out += amp * np.asarray(g)[:h, :w]; tot += amp; amp *= 0.55
    return out / tot


# ---------------------------------------------------------------- stencil cutting
def tones(r, light, amb=0.10, wrap=0.0):
    L = np.array(light, float); L /= np.linalg.norm(L)
    nl = np.clip(((r["n"] * L).sum(-1) + wrap) / (1 + wrap), 0, 1)
    return (nl * r["sh"] * (0.55 + 0.45 * r["ao"]) + amb * r["ao"]).astype(np.float32)

def within(mask, v, s):
    """Blur v without letting anything outside the mask bleed in."""
    m = mask.astype(np.float32); return blur(v * m, s) / np.maximum(blur(m, s), 1e-3)

def cut(r, v, ramps, smooth=5.0, fine=None, rims=None, edge=2.2):
    """Map every material through its ramp [(upper tone limit, swatch), ...] into separation space with knife-smooth contours.
    fine: boolean map where detail is kept (eyes, mouth). rims: {mat: (value map, threshold, swatch)} painted over shadow."""
    from sculpt import MATS
    h, w = v.shape; out = np.zeros((h, w, 3), np.float32)
    for name, ramp in ramps.items():
        ids = [MATS[n] for n in name.split("+")]; mk = np.isin(r["mat"], ids)
        if not mk.any(): continue
        vs = within(mk, v, smooth)
        if fine is not None: vf = within(mk, v, 1.4); vs = np.where(fine, vf, vs)
        col = np.zeros((h, w, 3), np.float32); col[:] = ramp[-1][1]
        for lim, sw in reversed(ramp[:-1]):
            m = (vs < lim).astype(np.float32); s1 = within(mk, m, smooth * 0.9)
            m2 = s1 > 0.5
            if fine is not None: m2 = np.where(fine, within(mk, m, edge * 0.6) > 0.5, m2)
            col[m2] = sw
        if rims and name in rims:
            rv, th, sw = rims[name]; rs = within(mk, rv, smooth) > th; rs = within(mk, rs.astype(np.float32), smooth) > 0.5; col[rs] = sw
        out[mk] = col[mk]
    return out

def outline(r, width=3.0, jump=1.2):
    """Ink where one form passes in front of another."""
    z = np.where(r["mat"] > 0, r["pos"][..., 2], -60).astype(np.float32)
    k = max(1, int(width)); e = np.zeros(z.shape, bool); m = r["mat"]
    for dx, dy in ((k, 0), (-k, 0), (0, k), (0, -k)):
        dz = np.roll(np.roll(z, dy, 0), dx, 1) - z; other = np.roll(np.roll(m, dy, 0), dx, 1) != m
        e |= (dz > jump) & (other | (dz > jump * 2.2))
    return e & (r["mat"] > 0)


# ---------------------------------------------------------------- Chrome
def chrome_svg(svg, w, h, out, scale=1):
    """Rasterise an SVG string at w x h CSS px with a transparent page."""
    d = tempfile.mkdtemp(dir=WORK); f = os.path.join(d, "a.html")
    fonts = os.path.join(ROOT, "game/Assets/Ebbfall/Resources/UI/Fonts")
    face = "".join(f'@font-face{{font-family:"{n}";src:url("file://{fonts}/{p}.ttf")}}' for n, p in (("Shoulders", "BigShouldersDisplay-Black"), ("Cond", "BarlowCondensed-Bold"), ("BarlowI", "Barlow-MediumItalic"), ("Mono", "SplineSansMono-Medium")))
    open(f, "w").write(f'<!doctype html><meta charset="utf8"><style>{face}html,body{{margin:0;background:transparent;overflow:hidden}}svg{{display:block}}</style>{svg}')
    cmd = [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--force-color-profile=srgb", "--allow-file-access-from-files", f"--user-data-dir={d}/p",
           f"--force-device-scale-factor={scale}", f"--window-size={w},{h}", "--default-background-color=00000000", "--virtual-time-budget=3000", f"--screenshot={out}", "file://" + f]
    if os.path.exists(out): os.remove(out)
    for attempt in range(4):                                                   # Chrome sometimes loses the race on a loaded machine
        try: subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired): pass
        if os.path.exists(out): break
        time.sleep(2)
    subprocess.run(["rm", "-rf", d])
    return np.asarray(Image.open(out).convert("RGBA")).astype(np.float32) / 255


# ---------------------------------------------------------------- printing
def screen(cov, pitch, angle, seed=0):
    """Round-dot halftone that leaves solids solid and paper clean. cov 0..1."""
    h, w = cov.shape; a = math.radians(angle); y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u = (x * math.cos(a) + y * math.sin(a)) / pitch; v = (-x * math.sin(a) + y * math.cos(a)) / pitch
    t = 0.5 - 0.25 * (np.cos(2 * np.pi * u) + np.cos(2 * np.pi * v))          # 0 at dot centres, 1 between
    # equalise so that coverage in = coverage out
    s = np.sort(t[: min(h, 600), : min(w, 600)].ravel()); rank = np.interp(t, s[:: max(1, s.size // 2048)], np.linspace(0, 1, s[:: max(1, s.size // 2048)].size)).astype(np.float32)
    soft = 0.9 / pitch
    dots = np.clip((cov - rank) / (2 * soft) + 0.5, 0, 1)
    return np.where(cov > 0.955, 1.0, np.where(cov < 0.03, 0.0, dots)).astype(np.float32)

def shift(a, dx, dy, rot=0.0):
    im = Image.fromarray(a.astype(np.float32))
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot)); h, w = a.shape; cx, cy = w / 2, h / 2
    m = (c, s, cx - c * (cx + dx) - s * (cy + dy), -s, c, cy + s * (cx + dx) - c * (cy + dy))
    z = 1.012  # a hair of bleed so shifted plates still reach the trim
    m = (m[0] / z, m[1] / z, m[2] + (1 - 1 / z) * cx, m[3] / z, m[4] / z, m[5] + (1 - 1 / z) * cy)
    return np.asarray(im.transform((w, h), Image.AFFINE, m, Image.BICUBIC)).clip(0, 1)

def press(sep, inks, paper="salt", seed=1, pitch=15.0, angles=(45, 75, 15), reg=((0, 0), (4.2, -2.6), (-3.4, 3.6)), rough=1.0, flat=False, alpha=None, out=None, size=None):
    """sep: h x w x 3 coverages at 2x. inks: (key, second, third) colours. flat: solid tints instead of dots, for thumbnails."""
    h, w, _ = sep.shape; P = rgb(paper)
    img = np.ones((h, w, 3), np.float32) * P
    fibre = noise(h, w, 5, seed + 9, 2) - 0.5; mott = noise(h, w, 240, seed + 10, 4) - 0.5
    img *= (1 + 0.045 * rough * fibre + 0.05 * rough * mott)[..., None]
    order = (1, 2, 0)                                                               # colours first, key last
    for i in order:
        c = sep[..., i]
        if c.max() < 0.02: continue
        c = shift(c, *reg[i], rot=(0, 0.10, -0.08)[i])
        d = c if flat else screen(c, pitch, angles[i])
        n = noise(h, w, 3.2, seed + 20 + i, 2); m = noise(h, w, 130, seed + 30 + i, 4)
        hole = np.clip((n - (0.80 - 0.10 * (m - 0.5))) * 9, 0, 1) * rough          # pinholes where the drum ran dry
        dens = (0.965 + 0.07 * (m - 0.5) * rough + 0.05 * (n - 0.5) * rough) * (1 - 0.55 * hole)
        T = rgb(inks[i]) / P
        img *= 1 - (d * dens)[..., None] * (1 - T)
    img = img.clip(0, 1)
    if alpha is not None: img = np.dstack([img, alpha])
    im = Image.fromarray((img * 255 + 0.5).astype(np.uint8))
    if size: im = im.resize(size, Image.LANCZOS)
    if out: im.save(out, optimize=True)
    return im
