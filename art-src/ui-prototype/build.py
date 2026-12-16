"""Inline every image and font into one page. python3 build.py <folder with rendered pieces> <out.html>"""
import base64, io, json, os, sys
from PIL import Image
here = os.path.dirname(os.path.abspath(__file__)); src, out = sys.argv[1], sys.argv[2]; root = os.path.join(here, '..', '..'); art = os.path.join(root, 'game/Assets/Ebbfall/Resources/Art')
def enc(im, q=84, fmt='WEBP'): b = io.BytesIO(); im.save(b, fmt, quality=q, method=6); return f'data:image/{fmt.lower()};base64,' + base64.b64encode(b.getvalue()).decode()
def f(n, w=None, q=84): im = Image.open(n if os.path.isabs(n) else f'{src}/{n}.png'); im = im.convert('RGBA' if 'A' in im.mode else 'RGB'); im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS) if w and im.width > w else im; return enc(im, q)
def font(n): return 'data:font/woff2;base64,' + base64.b64encode(open(f'{here}/{n}', 'rb').read()).decode()
def rig(u, px=230):
    """16 headings of hull + turret in one strip, ready-composited."""
    import math
    m = json.load(open(f'{art}/Units/{u}.json')); h = Image.open(f'{art}/Units/{u}_hull.png').convert('RGBA'); n = h.width // 8; s = Image.open(f'{art}/Units/{u}_shadow.png').convert('RGBA').resize(h.size); t = None
    if 'turret' in m and os.path.exists(f'{art}/Units/{u}_turret.png'): t = Image.open(f'{art}/Units/{u}_turret.png').convert('RGBA'); tn = t.width // 8
    strip = Image.new('RGBA', (px * 16, px))
    for k in range(16):
        i = k * 2; box = lambda a, c: a.crop(((i % 8) * c, (i // 8) * c, (i % 8 + 1) * c, (i // 8 + 1) * c)); c = box(s, n); c.putalpha(c.split()[3].point(lambda v: int(v * .7))); c.alpha_composite(box(h, n))
        if t: A = i * math.pi / 16; mx, my, mz = m['mount']; ox = (mx * math.cos(A) - my * math.sin(A)) * 64; oy = -(mx * math.sin(A) + my * math.cos(A) + mz * .7002) * 64 + (m['hull']['lift'] - m['turret']['lift']) * 64; b = Image.new('RGBA', c.size); b.paste(box(t, tn), (round(ox + (n - tn) / 2), round(oy + (n - tn) / 2))); c.alpha_composite(b)
        strip.paste(c.resize((px, px), Image.LANCZOS), (k * px, 0))
    return enc(strip, 80)
im = {k: f(k) for k in ['porthole', 'float_net', 'rope', 'link', 'link_edge', 'link_cut', 'tally2', 'tally3', 'tally4', 'buoy', 'glass', 'crack', 'flag_toll', 'flag_tank', 'flag_light', 'flag_home', 'wear'] + [f'gull{i}' for i in range(8)]}
im['tape'] = f('tape', 1400, 70); im['silt'] = f(f'{art}/Ground/silt.png', 300, 70); im['foam'] = f(f'{art}/Ground/foam.png', 700, 60)
for k in ('bg1', 'bg2', 'key'): p = next(p for p in (f'{src}/{k}.png', f'{src}/{k}.jpg', f'{src}/bg1.png') if os.path.exists(p)); im[k] = f(os.path.abspath(p), 1600, 74)
for u in ('bulwark', 'sandpiper', 'anvil', 'lamprey'): im['u_' + u] = rig(u if os.path.exists(f'{art}/Units/{u}.json') else 'bulwark')
for p in ('jory',): im[p] = f(os.path.abspath(f'{art}/Portraits/{p}.png'), 480, 80)
s = open(f'{here}/index.src.html').read().replace('@@IMAGES@@', json.dumps(im)).replace('@@FONT_DISPLAY@@', font('BigShouldersDisplay-Black.woff2')).replace('@@FONT_TEXT@@', font('BarlowCondensed-SemiBold.woff2')); open(out, 'w').write(s); print(len(s) // 1024, 'KB')
