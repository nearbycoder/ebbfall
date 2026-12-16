"""Puts the pictures of the pages between missions into the game.

python3 art-src/ui-shore/pack.py <renders> <parts> <chart work> game/Assets/Ebbfall/Resources/UI/Shore

renders: rig_*.png, chart.png, chart_objects.png, hull.png, deck.png, deck_z.npy from art-src/blender/ui_shore.py.   parts: its parts:<rig> layers.   chart work: ground.npy from chart.py
"""
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
R, P, C, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True); ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../game/Assets/Ebbfall/Resources/Art/Props/'); RIGS = ('kestrel', 'bulwark', 'sandpiper', 'anvil', 'lamprey', 'petrel')
def premul(im): a = np.asarray(im.convert('RGBA'), np.float32) / 255; a[..., :3] *= a[..., 3:]; return a
def unmul(a): q = a.copy(); q[..., :3] = np.where(a[..., 3:] > 1e-3, a[..., :3] / np.maximum(a[..., 3:], 1e-3), 0); return Image.fromarray((np.clip(q, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA')
def shrink(im, size):
    a = premul(im); return unmul(np.dstack([np.asarray(Image.fromarray(a[..., i]).resize(size, Image.LANCZOS)) for i in range(4)]))
def bleed(im, n=6):
    """Colour carried a little way into the clear, so compression and filtering never pull in black."""
    a = np.asarray(im, np.float32).copy(); solid = a[..., 3:] > 8; c = np.where(solid, a[..., :3], 0); w = solid.astype(np.float32)
    for _ in range(n):
        cs = c * w; s = sum(np.roll(cs, (dy, dx), (0, 1)) for dy in (-1, 0, 1) for dx in (-1, 0, 1)); k = sum(np.roll(w, (dy, dx), (0, 1)) for dy in (-1, 0, 1) for dx in (-1, 0, 1)); new = (w == 0) & (k > 0); c = np.where(new, s / np.maximum(k, 1e-3), c); w = np.where(new, 1, w)
    a[..., :3] = c; return Image.fromarray(a.astype(np.uint8), 'RGBA')
def lift(im, gain, gamma=1.0):
    a = np.asarray(im.convert('RGBA'), np.float32) / 255; a[..., :3] = np.clip(a[..., :3] ** gamma * gain, 0, 1); return Image.fromarray((a * 255).astype(np.uint8), 'RGBA')

info = dict(rigs=[])
for u in RIGS:
    if not os.path.exists(f'{R}/rig_{u}.png') or not os.path.exists(f'{P}/{u}.json'): print('no', u); continue
    bleed(Image.open(f'{R}/rig_{u}.png').convert('RGBA')).save(f'{OUT}/rig_{u}.png'); j = json.load(open(f'{P}/{u}.json')); ims = []
    for k, q in j.items():
        im = Image.open(f'{P}/{u}_{k}.png').convert('RGBA'); a = np.asarray(im)[..., 3]; ys, xs = np.where(a > 5); x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1; im = im.crop((x0, y0, x1, y1)); ims.append((k, im, q['x'] + int(x0), q['y'] + int(y0), q['ax'], q['ay']))
    ims.sort(key=lambda t: -t[1].height); best = None
    for S in ((1024, 512), (1024, 1024), (2048, 1024), (2048, 2048)):        # shelves, tallest first
        x = y = h = 4; spots = []; ok = True
        for k, im, *_ in ims:
            if x + im.width + 4 > S[0]: x = 4; y += h + 4; h = 0
            if im.width + 8 > S[0] or y + im.height + 4 > S[1]: ok = False; break
            spots.append((x, y)); x += im.width + 4; h = max(h, im.height)
        if ok: best = S; break
    sheet = Image.new('RGBA', best); parts = []
    for (k, im, px, py, ax, ay), (x, y) in zip(ims, spots): sheet.paste(im, (x, y)); parts.append(dict(key=k, x=px, y=py, w=im.width, h=im.height, u=x / best[0], v=1 - (y + im.height) / best[1], uw=im.width / best[0], vh=im.height / best[1], ax=ax, ay=ay))
    bleed(sheet, 3).save(f'{OUT}/parts_{u}.png'); info['rigs'].append(dict(id=u, parts=parts)); print(u, best)
json.dump(info, open(f'{OUT}/rigs.json', 'w'), separators=(',', ':'))

crew = Image.new('RGBA', (2048, 1024))
for i, u in enumerate(RIGS):
    if os.path.exists(f'{R}/rig_{u}.png'): s = shrink(Image.open(f'{R}/rig_{u}.png'), (594, 512)); crew.paste(s, ((i % 3) * 682 + 44, (i // 3) * 512))
bleed(crew).save(f'{OUT}/crew.png')
toys = Image.new('RGBA', (1024, 512)); s = Image.open(ART + 'ferry_constancy_float.png').convert('RGBA'); s = s.crop((218, 0, s.width, s.height)); s = lift(s.crop(s.getchannel('A').point(lambda v: 255 * (v > 40)).getbbox()), 1.55, .92); s.thumbnail((600, 400), Image.LANCZOS); toys.paste(s, (8, 8))
t = Image.open(ART + 'light_tower.png').convert('RGBA'); cut = Image.new('L', t.size, 0)        # the tower and its hut, without the sand they stand on
ImageDraw.Draw(cut).polygon([(345, 0), (545, 0), (543, 200), (520, 240), (530, 335), (560, 352), (756, 349), (800, 585), (770, 590), (700, 560), (560, 560), (520, 572), (440, 580), (360, 545), (314, 450), (316, 400), (352, 350), (366, 290), (374, 222), (345, 150)], fill=255)
t.putalpha(Image.fromarray((np.asarray(t.getchannel('A'), np.float32) * np.asarray(cut.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255).astype(np.uint8))); t = lift(t.crop(t.getchannel('A').point(lambda v: 255 * (v > 40)).getbbox()), 1.5, .92); t.thumbnail((400, 496), Image.LANCZOS); toys.paste(t, (616, 8)); bleed(toys).save(f'{OUT}/toys.png'); print('toys', s.size, t.size)

if os.path.exists(f'{R}/chart.png'):
    Image.open(f'{R}/chart.png').convert('RGB').save(f'{OUT}/chart.png'); g = np.load(f'{C}/ground.npy')[..., 0]; ob = Image.open(f'{R}/chart_objects.png').convert('L').resize((1290, 540), Image.BILINEAR).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.2)); g = np.maximum(g, np.asarray(ob, np.float32) / 255)
    Image.fromarray((np.clip(g, 0, 1) * 255 + .5).astype(np.uint8)).resize((1288, 540), Image.BILINEAR).save(f'{OUT}/ground.png')
if os.path.exists(f'{R}/hull.png'): Image.open(f'{R}/hull.png').convert('RGB').save(f'{OUT}/hull.png')
if os.path.exists(f'{R}/deck.png'):
    a = np.asarray(Image.open(f'{R}/deck.png').convert('RGB'), np.float32) / 255; z = np.load(f'{R}/deck_z.npy').astype(np.float32)[..., None]; haze = np.clip(z * 1.15 - .06, 0, 1) ** 0.75 * .55; a[:486, 1225:1355] = np.minimum(a[:486, 1225:1355], .20 + .22 * np.minimum(a[:486, 1225:1355], 1) * np.array([1.0, .92, .78], np.float32)); a = a * (1 - haze) + np.array([.60, .56, .47], np.float32) * haze; Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{OUT}/deck.png')
