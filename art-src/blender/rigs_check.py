"""Contact sheet of exported unit sprites, put together the way the game does it (shadow at its game strength, hull, turret, rotor, muzzle and lamp points) on the real silt tile.
python3 art-src/blender/rigs_check.py <out.png> [--scale 0.8] [--marks] [--sheet] [--bg salt] <ids...>      (needs Pillow)
id+ shows the deployed sheet, id! the wreck."""
import sys, os, json, math
from PIL import Image, ImageDraw
ART = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../game/Assets/Ebbfall/Resources/Art')); U = ART + '/Units'; K = 0.7002; SILT = (0xB8, 0xA8, 0x8F, 255); GROUND = [None]

def ground(w, h, name='silt'):
    """Real ground at 64 px per unit: the tile covers 12 x 12 units."""
    t = GROUND[0]
    if t is None: t = GROUND[0] = Image.open(f'{ART}/Ground/{name}.png').convert('RGBA').resize((768, 768), Image.LANCZOS)
    o = Image.new('RGBA', (w, h)); [o.paste(t, (x, y)) for x in range(0, w, 768) for y in range(0, h, 768)]; return o
def cell(img, i, n): y, x = divmod(i, 8); return img.crop((x * n, y * n, (x + 1) * n, (y + 1) * n))
def tint(sh, a=0.72): r = Image.new('RGBA', sh.size, (18, 15, 16, 0)); r.putalpha(sh.getchannel('A').point(lambda v: int(v * a))); return r
def rot(p, d): c, s = math.cos(math.radians(d)), math.sin(math.radians(d)); return p[0] * c - p[1] * s, p[0] * s + p[1] * c

def compose(uid, hi, ti, size=7.0, marks=False, deployed=False, frame=0, air=0.0, wreck=False, base=None):
    """One machine on a size x size tile. base: an image to draw on instead of fresh ground."""
    m = json.load(open(f'{U}/{uid}.json')); P = m['ppu']; W = int(size * P); out = base or ground(W, W); cx = out.width / 2; cy = out.height / 2
    def put(im, x, y, lift):
        l = Image.new('RGBA', out.size, (0, 0, 0, 0)); l.paste(im, (round(cx + x * P - im.width / 2), round(cy - (y + lift) * P - im.height / 2))); out.alpha_composite(l)
    if wreck: w = m['wreck']; put(Image.open(f'{U}/{uid}_wreck.png').convert('RGBA'), 0, 0, w['lift']); return out
    n = round(m['hull']['cell'] * P); pre = f'{U}/{uid}_deployed' if deployed else f'{U}/{uid}_hull'; sh = f'{U}/{uid}_deployed_shadow.png' if deployed else f'{U}/{uid}_shadow.png'; l = m['hull']['lift']
    s = cell(Image.open(sh).convert('RGBA'), hi, n // 2).resize((n, n), Image.BILINEAR); put(tint(s), air * 0.65, -air * 0.62, l); put(cell(Image.open(pre + '.png').convert('RGBA'), hi, n), 0, air * K, l); h = hi * 11.25; d = ImageDraw.Draw(out)
    tx, ty, th = 0, air * K, h
    if 'turret' in m: nt = round(m['turret']['cell'] * P); r = rot(m['mount'], h); tx, ty = r[0], r[1] + m['mount'][2] * K; th = ti * 11.25; put(cell(Image.open(f'{U}/{uid}_turret.png').convert('RGBA'), ti, nt), tx, ty, m['turret']['lift'])
    if 'rotor' in m: q = m['rotor']; nr = round(q['cell'] * P); r = rot(q['mount'], h); put(Image.open(f'{U}/{uid}_rotor.png').convert('RGBA').crop((frame * nr, 0, frame * nr + nr, nr)), r[0], r[1] + q['mount'][2] * K + air * K, 0)
    if marks:
        pts = [(p, (255, 0, 255), tx, ty, th) for p in m['muzzles']] + [(p, (255, 255, 0), tx, ty, th) for p in m.get('muzzles2', [])] + [(p, (0, 255, 0), 0, air * K, h) for p in m.get('lamps', [])] + [(p, (0, 220, 255), 0, air * K, h) for p in m.get('exhausts', [])]
        for p, c, bx, by, a in pts: r = rot(p, a); x, y = cx + (bx + r[0]) * P, cy - (by + r[1] + p[2] * K) * P; d.ellipse((x - 3, y - 3, x + 3, y + 3), outline=c, width=2)
    return out

if __name__ == '__main__':
    a = sys.argv[1:]; out = a.pop(0); marks = '--marks' in a; sheet = '--sheet' in a; sc = 51 / 64
    if '--scale' in a: i = a.index('--scale'); sc = float(a[i + 1]); del a[i:i + 2]
    if '--bg' in a: i = a.index('--bg'); ground(1, 1, a[i + 1]); del a[i:i + 2]
    ids = [x for x in a if not x.startswith('--')]; rows = []
    for uid in ids:
        dep = uid.endswith('+'); wr = uid.endswith('!'); u = uid.rstrip('+!'); air = 3.2 if u == 'petrel' and not wr else 0; size = 8.0 if air else 6.2; n = 32 if sheet else 8
        tiles = [compose(u, (i if sheet else i * 4 + 1) % 32, (i if sheet else i * 4 + 3) % 32, size, marks, dep, i % 8, air)for i in range(n)] if not wr else [compose(u, 0, 0, size, wreck=True)]
        for r in range(0, len(tiles), 8): t = tiles[r:r + 8]; row = Image.new('RGBA', (t[0].width * len(t), t[0].height), SILT); [row.paste(x, (j * x.width, 0)) for j, x in enumerate(t)]; rows.append(row.resize((round(row.width * sc), round(row.height * sc)), Image.LANCZOS))
    o = Image.new('RGB', (max(r.width for r in rows), sum(r.height for r in rows)), SILT[:3]); y = 0
    for r in rows: o.paste(r.convert('RGB'), (0, y)); y += r.height
    o.save(out); print(out, o.size)
