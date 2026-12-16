"""The nine EBBFALL portraits, rendered as film stills.

  blender -b --python-exit-code 1 --python art-src/blender/portraits.py -- [ids...] [--final] [--scale 0.5] [--spp 64] [--crop x0 x1 y0 y1]

Without --final a preview goes to .work/gportraits/<id>.png. --final renders at twice the size and writes <id>.png (768 x 960, soft alpha edge) and
<id>_sm.png (256 x 320, face crop) into Resources/Art/Portraits. Anatomy: portraits_people. Each person's clothes, set and light: portraits_cast."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np, time
import portraits_stage as S, portraits_cast as C

def arg(a, name, n, d): return [float(x) for x in a[a.index(name) + 1:a.index(name) + 1 + n]] if name in a else d
def spot(a, marks):
    """Print spotting: hold back a stray glint. marks: (x, y, radius, darkest share of light left, tint) on the 768 x 960 image."""
    a = a.copy(); k = a.shape[0] / 960; y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    for X, Y, R, top, tint in marks: w = np.clip(1.6 - np.hypot(x / k - X, (y / k - Y) * 1.3) / R, 0, 1)[..., None]; lum = a[..., :3].max(-1, keepdims=True); t = np.array(tint) * top; a[..., :3] += (np.minimum(a[..., :3], t * (.75 + .25 * lum)) - a[..., :3]) * w * np.clip((lum - top * .7) / .2, 0, 1)
    return a

def small(a, cid):
    """Face crop for the radio: 4:5, box-filtered."""
    x, y, w = C.CROP[cid]; h = w * 1.25; H, W = a.shape[:2]; out = np.empty((320, 256, 4)); xs, ys = np.linspace(x, x + w, 257), np.linspace(y, y + h, 321); I = np.zeros((H + 1, W + 1, 4)); I[1:, 1:] = np.cumsum(np.cumsum(a, 0), 1)
    def at(yy, xx): yi, xi = np.clip(yy, 0, H), np.clip(xx, 0, W); y0, x0 = np.minimum(yi.astype(int), H - 1), np.minimum(xi.astype(int), W - 1); fy, fx = (yi - y0)[:, None, None], (xi - x0)[None, :, None]; return I[y0][:, x0] * (1 - fy) * (1 - fx) + I[y0 + 1][:, x0] * fy * (1 - fx) + I[y0][:, x0 + 1] * (1 - fy) * fx + I[y0 + 1][:, x0 + 1] * fy * fx
    G = at(ys, xs); out = (G[1:, 1:] - G[:-1, 1:] - G[1:, :-1] + G[:-1, :-1]) / ((w / 256) * (h / 320)); return np.clip(out, 0, 1)

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; ids = [x for x in a if x in C.SCENE] or list(C.SCENE); final = '--final' in a; spp = int(arg(a, '--spp', 1, [220 if final else 48])[0]); k = arg(a, '--scale', 1, [2.0 if final else 1.0])[0]; crop = arg(a, '--crop', 4, None)
    for cid in ids:
        t = time.time(); S.reset(spp); fin = C.SCENE[cid]() or {}; print('built', cid, round(time.time() - t, 1), 's'); raw = os.path.join(S.WORK, f'{cid}_raw.png'); S.render(raw, k, region=crop)
        if crop: continue
        im = S.finish(spot(S.load(raw), C.SPOT.get(cid, ())), seed=sum(map(ord, cid)), **fin)
        if final:
            im = S.down(im, int(k)) if k > 1 else im; os.makedirs(S.OUT, exist_ok=True); S.save(im, os.path.join(S.OUT, f'{cid}.png')); solid = im.copy(); S.save(small(solid, cid), os.path.join(S.OUT, f'{cid}_sm.png'))
        S.save(im, os.path.join(S.WORK, f'{cid}.png'))
