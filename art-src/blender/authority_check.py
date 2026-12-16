"""Judge exported Authority sheets the way the game shows them: shadow (alpha x 0.72) + hull + turret + rotors on real silt at 64 px per unit, next to the Bulwark.

  python3 art-src/blender/authority_check.py [--out=sheet.png] [--units=dir with trial exports] [--rows=n headings per machine] [id ...]      default .work/authority/check.png
"""
import json, math, os, sys
import numpy as np
from PIL import Image
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); ART = os.path.join(ROOT, 'game/Assets/Ebbfall/Resources/Art'); U = [os.path.join(ART, 'Units')]; K = 0.7002; PPU = 64
IDS = 'bailiff assessor collector auditor usher notary summons tollgun tariff ledger foreclosure'.split(); AIR = dict(notary=2.2, summons=4.0, petrel=3.2)
def find(f): return next((os.path.join(d, f) for d in U if os.path.exists(os.path.join(d, f))), None)
def load(f): p = find(f); return Image.open(p).convert('RGBA') if p else None
def cell(img, cols, i, rows): w, h = img.width // cols, img.height // rows; return img.crop(((i % cols) * w, (i // cols) * h, (i % cols) * w + w, (i // cols) * h + h))
def rot(p, deg): a = math.radians(deg); return p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a)
class Stage:
    """Silt in world units, origin bottom left."""
    def __init__(s, w, h):
        g = Image.open(os.path.join(ART, 'Ground/silt.png')).convert('RGB').resize((12 * PPU, 12 * PPU), Image.LANCZOS); s.im = Image.new('RGBA', (round(w * PPU), round(h * PPU))); s.w, s.h = w, h
        for x in range(0, s.im.width, g.width): [s.im.paste(g, (x, y)) for y in range(0, s.im.height, g.height)]
    def put(s, spr, c, lift, x, y, alpha=1.0):
        n = round(c * PPU); spr = spr if spr.width == n else spr.resize((n, n), Image.LANCZOS)
        if alpha < 1: a = np.array(spr); a[..., 3] = (a[..., 3] * alpha).astype(np.uint8); spr = Image.fromarray(a)
        t = Image.new('RGBA', s.im.size); t.paste(spr, (round((x - c / 2) * PPU), round((s.h - y - lift - c / 2) * PPU))); s.im.alpha_composite(t)
def draw(st, uid, x, y, frame, rel=0):
    j = json.load(open(find(uid + '.json'))); h = j['hull']; n = h.get('headings', 32); cols = h.get('cols', 8 if n == 32 else 1); rows = -(-n // cols); i = frame if n == 32 else 0; deg = frame * 11.25 if n == 32 else 0; z = AIR.get(uid, 0); sh = j.get('shadow', h)
    im = load(uid + '_shadow.png')
    if im: st.put(cell(im, cols, i, rows), sh['cell'], sh['lift'], x + 0.72 * 0.9 * z, y - 0.69 * 0.9 * z, 0.72)
    y += z * K; st.put(cell(load(uid + '_hull.png'), cols, i, rows), h['cell'], h['lift'], x, y)
    if 'turret' in j: m = j['mount']; mx, my = rot(m, deg); st.put(cell(load(uid + '_turret.png'), 8, (frame + rel) % 32, 4), j['turret']['cell'], j['turret']['lift'], x + mx, y + my + m[2] * K)
    if 'rotor' in j and 'mounts' in j['rotor']: [st.put(cell(load(uid + '_rotor.png'), 8, (q * 3) % 8, 1), j['rotor']['cell'], 0, x + rot(m, deg)[0], y + rot(m, deg)[1] + m[2] * K) for q, m in enumerate(j['rotor']['mounts'])]
def wreck(st, uid, x, y):
    j = json.load(open(find(uid + '.json'))).get('wreck'); im = load(uid + '_wreck.png')
    if j and im: st.put(im, j['cell'], j['lift'], x, y)
if __name__ == '__main__':
    opt = {a[2:].split('=')[0]: a.split('=')[1] for a in sys.argv[1:] if a.startswith('--')}; ids = [a for a in sys.argv[1:] if not a.startswith('--')] or [i for i in IDS if find(i + '.json')]; out = opt.get('out', os.path.join(ROOT, '.work/authority/check.png')); n = int(opt.get('rows', 5))
    if 'units' in opt: U.insert(0, os.path.abspath(opt['units']))
    if 'bulwark' not in ids: ids = ids + ['bulwark']
    size = lambda u: max(json.load(open(find(u + '.json')))['hull']['cell'] * 1.02, 3.2); heads = [2, 11, 19, 27, 7, 15, 30, 23][:n]; turn = [1, 30, 0, 3, 28, 5, 0, 2]; W = max(size(u) for u in ids) * n + 5.6; W = min(W, 30); H = sum(size(u) for u in ids) + 0.4; st = Stage(W, H); y = H - 0.2
    for u in ids:
        c = size(u); y -= c; step = (W - 5.6) / n; l = json.load(open(find(u + '.json')))['hull']['lift']
        for q in range(n): draw(st, u, step * (q + 0.5), y + c / 2 - l * 0.6, heads[q], turn[q])
        wreck(st, u, W - 2.8, y + c / 2)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); st.im.convert('RGB').save(out); print('CHECK', out, st.im.size)
