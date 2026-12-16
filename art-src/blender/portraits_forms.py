#!/usr/bin/env python3
"""Cordon Authority paperwork for the Dispatch portrait (plain python3 + Pillow). Writes PNG sheets into the folder given as argv[1]."""
import sys, os, random, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
HERE = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(HERE, '..', '..', 'game', 'Assets', 'Ebbfall', 'Resources', 'UI', 'Fonts'); OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
font = lambda n, s: ImageFont.truetype(os.path.join(F, n), s)
HEAD, COND, MONO = 'BigShouldersDisplay-Black.ttf', 'BarlowCondensed-SemiBold.ttf', 'SplineSansMono-Regular.ttf'
def pick(*names):
    have = os.listdir(F)
    for n in names:
        for h in have:
            if h.lower().startswith(n.lower()) and h.lower().endswith(('.ttf', '.otf')): return h
    return [h for h in have if h.lower().endswith(('.ttf', '.otf'))][0]
HEAD, COND, MONO = pick('BigShouldersDisplay-Black', 'BigShoulders'), pick('BarlowCondensed-SemiBold', 'BarlowCondensed'), pick('SplineSansMono', 'SplineSans')
INK, COB, RED = (38, 40, 46), (52, 66, 118), (140, 52, 40)
W, H = 840, 1180
def noise(w, h, cell, rng, lo, hi): im = Image.new('L', (w // cell + 2, h // cell + 2)); im.putdata([rng.randint(lo, hi) for _ in range(im.width * im.height)]); return im.resize((w, h), Image.BICUBIC)
def sheet(i, code, title, lines, stamp=None, tint=(206, 198, 178), boxes=3):
    r = random.Random(i * 7 + 3); im = Image.new('RGB', (W, H), tint); d = ImageDraw.Draw(im); d.rectangle((44, 44, W - 44, 150), fill=INK); d.text((62, 50), code, font=font(HEAD, 84), fill=tint); d.text((W - 60, 62), 'IN TRIPLICATE', font=font(COND, 34), fill=tint, anchor='ra'); d.text((W - 60, 102), f'COPY {1 + i % 3} OF 3', font=font(COND, 30), fill=tint, anchor='ra'); k = 58
    while font(COND, k).getlength(title) > W - 96: k -= 2
    d.text((46, 172), title, font=font(COND, k), fill=COB); y = 260
    for k, t in enumerate(lines):
        d.rectangle((48, y + 4, 80, y + 36), outline=INK, width=4); d.text((98, y - 2), t, font=font(COND, 36), fill=INK)
        if r.random() < .55: d.line([(54, y + 18), (64, y + 32), (92, y - 8)], fill=COB, width=6)
        y += 50
    y += 16
    for b in range(boxes):
        h = r.choice((90, 120)); d.rectangle((46, y, W - 46, y + h), outline=INK, width=3); xs = [46 + (W - 92) * q for q in sorted(r.sample([.2, .3, .45, .6, .75], 2))]; [d.line([(x, y), (x, y + h)], fill=INK, width=3) for x in xs]
        for x, x1, t in zip([46] + xs, xs + [W - 46], r.sample(['VEHICLE', 'BEARER', 'LITRES', 'OFFENCE', 'SECTOR', 'RATE', 'OFFICER', 'TIME', 'ARREARS'], 3)): d.text((x + 8, y + 4), t, font=font(COND, 22), fill=COB); d.text((x + 10, y + 34), ''.join(r.choice('0123456789-/') for _ in range(max(3, min(8, int((x1 - x - 18) / 21))))), font=font(MONO, 34), fill=(70, 64, 60))
        y += h + 14
    while y < H - 170: d.line([(48, y), (W - 48 - r.randint(0, 260), y)], fill=(120, 116, 108), width=5); y += 24
    d.line([(W - 360, H - 92), (W - 60, H - 92)], fill=INK, width=3); d.text((W - 360, H - 86), 'SIGNED FOR THE AUTHORITY', font=font(COND, 24), fill=INK); px, py = W - 340, H - 110; pts = [(px + t * 2.2, py + 18 * math.sin(t * .31 + i) * math.cos(t * .11)) for t in range(110)]; d.line(pts, fill=(44, 52, 92), width=4)
    for x in (W // 2 - 180, W // 2 + 180): d.ellipse((x - 14, 10, x + 14, 38), fill=(70, 62, 52))
    if stamp:
        s = Image.new('L', (520, 170), 0); q = ImageDraw.Draw(s); q.rounded_rectangle((8, 8, 512, 162), 16, outline=255, width=12); q.text((260, 82), stamp, font=font(HEAD, 112), fill=255, anchor='mm'); s = ImageChops.multiply(s, noise(520, 170, 9, r, 90, 330 if False else 255)); s = s.rotate(r.uniform(-16, 10), expand=True, resample=Image.BICUBIC); im.paste(Image.new('RGB', s.size, RED if i % 2 else COB), (r.randint(140, 230), r.randint(560, 700)), s)
    # age: tone, tea, folds, thumb marks
    n = noise(W, H, 170, r, 205, 255); im = ImageChops.multiply(im, Image.merge('RGB', (n, n, n.point(lambda v: int(v * .97))))); n = noise(W, H, 5, r, 226, 255); im = ImageChops.multiply(im, Image.merge('RGB', (n, n, n))); m = Image.new('L', (W, H), 255); q = ImageDraw.Draw(m)
    if i % 2 == 0: cx, cy = r.randint(200, 640), r.randint(700, 1000); q.ellipse((cx - 105, cy - 105, cx + 105, cy + 105), outline=150, width=11)
    for fy in (H // 3, 2 * H // 3): q.line([(0, fy + r.randint(-4, 4)), (W, fy + r.randint(-4, 4))], fill=176, width=4)
    m = m.filter(ImageFilter.GaussianBlur(2.4)); im = ImageChops.multiply(im, Image.merge('RGB', (m, m.point(lambda v: int(v * .97)), m.point(lambda v: int(v * .90))))); im.save(os.path.join(OUT, f'form{i}.png'))
sheet(0, 'FORM 7-C', 'NOTICE OF FINE DURING DISCHARGE OF FIRE', ['Vehicle was moving without a permit', 'Vehicle was standing without a permit', 'Return fire exceeds quota', 'Noise after hours', 'Other (attach Form 7-D)'], 'OVERDUE')
sheet(1, 'FORM 7-D', 'OTHER (SEE FORM 7-C)', ['Bearer disputes the fine', 'Bearer disputes the sea', 'Bearer is on fire (attach receipt)', 'Applies in duplicate'], None, (190, 196, 194))
sheet(2, 'FORM 22', 'CLAIM AGAINST THE CORDON', ['Claim received', 'Claim regretted', 'Claim returned to sender', 'Sender returned to Basin'], 'REFUSED')
sheet(3, 'FORM 3-A', 'WATER METER, MONTHLY', ['Litres issued', 'Litres spilled', 'Litres wept (estimate)', 'Arrears carried forward'], 'PAID', (204, 186, 168))
sheet(4, 'FORM 91', 'LOSS OF A DRONE BY THE PUBLIC', ['Drone was provoked', 'Drone was not provoked', 'Remains enclosed'], None)
sheet(5, 'FORM 12-F', 'PERMISSION TO LEAVE (DRAFT)', ['On foot', 'By road', 'By sea (struck out)'], 'VOID', (196, 190, 176))

def pennant():
    """Halyard Company house flag: faded red, dirty white band, a sheet bend in a ring. Swallow tail, alpha outside."""
    w, h = 1200, 760; r = random.Random(12); im = Image.new('RGB', (w, h), (112, 50, 36)); d = ImageDraw.Draw(im); d.rectangle((0, 285, w, 475), fill=(158, 148, 128)); cx, cy = 400, 380; d.ellipse((cx - 178, cy - 178, cx + 178, cy + 178), fill=(158, 148, 128), outline=(34, 32, 32), width=22)
    ink = (34, 32, 32); d.arc((cx - 112, cy - 64, cx + 40, cy + 74), 40, 330, fill=ink, width=30); d.arc((cx - 40, cy - 74, cx + 112, cy + 64), 220, 150, fill=ink, width=30); d.line([(cx - 120, cy + 96), (cx + 120, cy - 96)], fill=ink, width=30); d.line([(cx - 118, cy + 94), (cx + 118, cy - 94)], fill=(158, 148, 128), width=6)
    for c, lo in ((240, 190), (70, 205), (9, 215)): n = noise(w, h, c, r, lo, 255); im = ImageChops.multiply(im, Image.merge('RGB', (n, n, n)))
    a = Image.new('L', (w, h), 255); q = ImageDraw.Draw(a); q.polygon([(w, 0), (w, h), (w - 250, h // 2)], fill=0); q.polygon([(w, 0), (w - 330, 0), (w, 120)], fill=0); q.polygon([(w, h), (w - 330, h), (w, h - 120)], fill=0)
    for _ in range(60): x = w - r.randint(0, 330); y = r.choice((r.randint(0, 110), r.randint(h - 110, h))); q.line([(x, y), (x - r.randint(10, 60), y + r.randint(-8, 8))], fill=0, width=r.randint(2, 6))
    for x, y, s in ((700, 560, 20), (860, 210, 13)): q.ellipse((x - s, y - s, x + s, y + s * .7), fill=0)
    im.putalpha(a); im.save(os.path.join(OUT, 'pennant.png'))
pennant()
