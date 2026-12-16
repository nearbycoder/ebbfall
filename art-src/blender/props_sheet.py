"""QA: composite exported props + shadows over silt at true game scale (64 px per unit is native), with a Bulwark parked among them to judge scale, light and colour.
python3 art-src/blender/props_sheet.py OUT.png ids|prefix*|all [--px 64] [--bg silt|salt|rock|...] [--width 2400] [--height 2400] [--unit bulwark|none]
Writes OUT.png, OUT2.png, ... when one page is not enough. Shadows are drawn the way the game draws them (alpha x 0.72)."""
import json, math, os, sys
from PIL import Image
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); D = os.path.join(ROOT, 'game/Assets/Ebbfall/Resources/Art/Props'); G = os.path.join(ROOT, 'game/Assets/Ebbfall/Resources/Art/Ground')
UN = os.path.join(ROOT, 'game/Assets/Ebbfall/Resources/Art/Units'); SH = .72
def tile(n, W, H, px): t = Image.open(f'{G}/{n}.png').convert('RGBA').resize((round(12 * px),) * 2, Image.LANCZOS); o = Image.new('RGBA', (W, H)); [o.paste(t, (x, y)) for x in range(0, W, t.width) for y in range(0, H, t.height)]; return o
def names(pid): j = json.load(open(f'{D}/{pid}.json')); return [pid] + [f'{pid}{i}' for i in range(2, j.get('variants', 1) + 1)] + [f'{pid}_{s}' for s in j['states']]
def size(pid, px): j = json.load(open(f'{D}/{pid}.json')); return math.ceil(j['w'] * px), math.ceil(j['h'] * px)
def shade(page, path, x, y, w, h):
    if not os.path.exists(path): return
    s = Image.open(path).convert('RGBA').resize((w, h), Image.BILINEAR); k = Image.new('RGBA', (w, h), (18, 15, 15, 255)); k.putalpha(s.split()[3].point(lambda v: int(v * SH))); page.alpha_composite(k, (x, y))
def draw(page, name, x, y, w, h, px):
    if name.startswith('@'):                                                    # a unit facing east: shadow, hull, then the turret on its mount
        u = name[1:]; j = json.load(open(f'{UN}/{u}.json')); hc, hl, mx, mz = j['hull']['cell'], j['hull']['lift'], j['mount'][0], j['mount'][2]; c = round(hc * px); ox, oy = x + c / 2, y + c / 2 + hl * px
        def cellof(q, n): im = Image.open(f'{UN}/{u}_{q}.png').convert('RGBA'); e = im.width // j['cols']; r_ = round(n * px); return im.crop((0, 0, e, e)).resize((r_, r_), Image.LANCZOS)
        s = cellof('shadow', hc); k = Image.new('RGBA', s.size, (18, 15, 15, 255)); k.putalpha(s.split()[3].point(lambda v: int(v * SH))); page.alpha_composite(k, (x, y)); page.alpha_composite(cellof('hull', hc), (x, y)); tc, tl = j['turret']['cell'], j['turret']['lift']; t = cellof('turret', tc); page.alpha_composite(t, (round(ox + mx * px - t.width / 2), round(oy - (mz * .7002 + tl) * px - t.height / 2))); return
    shade(page, f'{D}/{name}_shadow.png', x, y, w, h); page.alpha_composite(Image.open(f'{D}/{name}.png').convert('RGBA').resize((w, h), Image.LANCZOS), (x, y))
if __name__ == '__main__':
    a = sys.argv[1:]; opt = lambda k, d: a[a.index(k) + 1] if k in a else d; px = float(opt('--px', 64)); bg = opt('--bg', 'silt'); maxw, maxh = int(opt('--width', 2400)), int(opt('--height', 2400)); unit = opt('--unit', 'bulwark'); skip = {a.index(k) + 1 for k in ('--px', '--bg', '--width', '--height', '--unit') if k in a}; ids = [x for i, x in enumerate(a[1:], 1) if i not in skip and not x.startswith('--')]
    allp = sorted(f[:-5] for f in os.listdir(D) if f.endswith('.json')); ids = list(dict.fromkeys(p for p in (allp if 'all' in ids else [q for i in ids for q in allp if q == i or (i.endswith('*') and q.startswith(i[:-1]))])))
    cells = [(n,) + size(p, px) for p in ids for n in names(p) if os.path.exists(f'{D}/{n}.png')]; tank = []
    if unit != 'none': c = round(json.load(open(f'{UN}/{unit}.json'))['hull']['cell'] * px); tank = [('@' + unit, c, c)]
    pages = []; todo = list(cells); fresh = True
    while todo:                                                                 # shelf packing, biggest shelves first as they come; every page starts with the tank
        place = []; x = y = rowh = 0; line = tank + todo
        while line:
            n, w, h = line[0]
            if x and x + w > maxw: x = 0; y += rowh; rowh = 0
            if place and y + h > maxh and len(place) > len(tank): break
            place.append((n, x, y, w, h)); x += w; rowh = max(rowh, h); line = line[1:]
        todo = line; pages.append(place)
    for i, place in enumerate(pages):
        W, H = max(x + w for _, x, y, w, h in place), max(y + h for _, x, y, w, h in place); page = tile(bg, W, H, px); [draw(page, n, x, y, w, h, px) for n, x, y, w, h in place]; out = a[0] if not i else a[0].replace('.png', f'{i + 1}.png'); page.convert('RGB').save(out); print(out, page.size, ' '.join(n for n, *_ in place))
