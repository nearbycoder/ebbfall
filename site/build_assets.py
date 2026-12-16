"""Turns game art into small web files for the site. Run from anywhere:
    uv run --with numpy --with pillow --with fonttools --with brotli python site/build_assets.py [ground|units|fx|cloth|props|sail|fonts|story|all]
The seabed strips come from the game itself: <dev player> -batchmode -siteground .work/siteground   (see Scripts/Dev/SiteGround.cs)
"""
import os, sys, glob, json, subprocess
import numpy as np
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ART = ROOT + '/game/Assets/Ebbfall/Resources/Art/'; OUT = ROOT + '/site/img/'; what = sys.argv[1:] or ['all']
def want(k): return k in what or 'all' in what
def save(im, name, q=80, **kw): im.save(OUT + name, 'WEBP', quality=q, method=6, **kw); print(f'{name:28s}{os.path.getsize(OUT + name) // 1024:6d} KB')

def fill(im, k):
    """The same light off the sand that the game's shaders add (Shaders/EbbFill.hlsl)."""
    a = np.asarray(im).astype(np.float32) / 255; c = np.where(a[..., :3] <= .04045, a[..., :3] / 12.92, ((a[..., :3] + .055) / 1.055) ** 2.4); l = c @ np.array([.2126, .7152, .0722])
    c = np.clip(c * (1 + k * np.exp(-l * 9)[..., None] * np.array([1.05, 1, .92])), 0, 1); c = np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055); return Image.fromarray((np.dstack([c, a[..., 3]]) * 255 + .5).astype('uint8'))

if want('ground'):
    for f in sorted(glob.glob(ROOT + '/.work/siteground/ground_*.png')): save(Image.open(f).convert('RGB'), os.path.basename(f)[:-4] + '.webp', 74)

RIGS = ['kestrel', 'bulwark', 'lamprey', 'sandpiper', 'anvil', 'petrel']; FOES = ['bailiff', 'assessor', 'tollgun']; info = {}
if want('units'):
    for u in RIGS + FOES + ['old_marrow']:
        d = json.load(open(f'{ART}Units/{u}.json')); info[u] = {k: d[k] for k in ('ppu', 'cols', 'hull', 'turret', 'shadow', 'mount', 'muzzles', 'rotor', 'wheel', 'wreck') if k in d}
        for part, q in (('hull', 82), ('turret', 82), ('shadow', 50), ('rotor', 70), ('wheel', 74), ('wreck', 78)):
            p = f'{ART}Units/{u}_{part}.png'
            if not os.path.exists(p) or (u in RIGS and part == 'wreck'): continue
            im = Image.open(p).convert('RGBA'); info[u].setdefault('size', {})[part] = im.size; save(im if part == 'shadow' else fill(im, .75), f'{u}_{part}.webp', q, alpha_quality=80)
    json.dump(info, open(ROOT + '/site/units.json', 'w'), separators=(',', ':'))

if want('fx'):
    A = np.asarray(Image.open(ART + 'FX/fx_atlas.png').convert('RGBA')).astype(np.float32) / 255; R = {r['id']: r for r in json.load(open(ART + 'FX/fx_atlas.json'))['regions']}
    ramp = np.array([[0, 0, 0], [.30, .045, .01], [.86, .20, .03], [1, .50, .10], [1, .82, .42], [1, .97, .86]])
    def region(n): r = R[n]; rows = -(-r['frames'] // r['cols']); return A[r['y']:r['y'] + rows * r['h'], r['x']:r['x'] + r['cols'] * r['w']], r
    def bake(a, tint, lit=1.0): h = np.clip(a[..., 1], 0, 1) * 5; i = np.clip(h.astype(int), 0, 4); f = (h - i)[..., None]; fire = ramp[i] * (1 - f) + ramp[i + 1] * f; rgb = np.clip(a[..., :1] * np.array(tint) * lit + fire * 1.1, 0, 1); return Image.fromarray((np.dstack([rgb, a[..., 3]]) * 255).astype('uint8'))
    def half(im, k): return im.resize((im.width // k, im.height // k), Image.LANCZOS)
    for n, tint, k, q in (('fireball', (.34, .30, .27), 1, 72), ('smoke_a', (.62, .58, .53), 2, 60), ('dust', (.86, .76, .61), 2, 60), ('muzzle', (0, 0, 0), 1, 80), ('splash', (.86, .92, .90), 1, 60)):
        a, r = region(n); save(half(bake(a, tint), k), f'fx_{n}.webp', q)
    a, r = region('splash'); k = r['frames'] * 2 // 3; foam = a[k // r['cols'] * r['h']:(k // r['cols'] + 1) * r['h'], k % r['cols'] * r['w']:(k % r['cols'] + 1) * r['w']]; save(bake(foam, (.90, .95, .92)), 'fx_foam.webp', 70)
    a, r = region('crater'); save(half(bake(a, (.72, .62, .50)), 1), 'fx_crater.webp', 80)
    a, r = region('scorch0'); save(half(bake(a, (.2, .17, .15)), 1), 'fx_scorch.webp', 70)
    a, r = region('shard_ceramic'); save(bake(a, (.86, .87, .85)), 'fx_shard.webp', 80)
    a, r = region('shard_metal'); save(bake(a, (.52, .34, .25)), 'fx_scrap.webp', 80)
    a, r = region('gull'); save(bake(a, (1, 1, 1)), 'fx_gull.webp', 80)

if want('cloth'):
    import tempfile; src = open(ROOT + '/art-src/ui-prototype/cloth.py').read().split("flag('flag_toll'")[0]; tmp = tempfile.mkdtemp(); argv, sys.argv = sys.argv, ['cloth.py', tmp]; ns = {}; exec(src, ns); sys.argv = argv
    solid = lambda a, b=None, lo=.0, hi=.0: (lambda U, V: (ns['P'](a, b or a), ((V < lo) | (V > 1 - hi)).astype(int)))
    ns['flag']('play', 1180, 400, 'swallow', solid('#D2442A', '#F3E8CE', .0, .10), 11, (.70, .10, .80, .34, '#8A3A26')); ns['flag']('get', 900, 320, 'square', solid('#F3E8CE', '#1C8F88', .0, .12), 24, (.06, .60, .16, .80, '#B9A988'))
    for n in ('play', 'get'): save(Image.open(f'{tmp}/{n}.png'), f'cloth_{n}.webp', 84)

if want('props'):
    meta = {}
    for n in ('barrel', 'crates', 'crates2', 'auth_crate', 'auth_crate2', 'auth_barrier', 'tyre_stack', 'ferry_constancy_float'):
        base = n.rstrip('23') if not os.path.exists(f'{ART}Props/{n}.json') else n; base = 'ferry_constancy' if n.startswith('ferry') else base; d = json.load(open(f'{ART}Props/{base}.json')); im = Image.open(f'{ART}Props/{n}.png').convert('RGBA')
        meta[n] = dict(w=im.width / 64, h=im.height / 64, lift=d.get('lift', 0)); save(fill(im, 1.45), f'p_{n}.webp', 80)
        if n != 'ferry_constancy_float': sh = Image.open(f'{ART}Props/{n}_shadow.png').convert('RGBA'); meta[n]['sw'] = sh.width / 32; meta[n]['sh'] = sh.height / 32; save(sh, f'p_{n}_shadow.webp', 50)
    json.dump(meta, open(ROOT + '/site/props.json', 'w'), separators=(',', ':'))

if want('sail'):
    # needs: blender -b --python art-src/blender/site_sail.py -- .work/sail
    for n, q in (('sail', 82), ('sail_shadow', 50)): save(Image.open(f'{ROOT}/.work/sail/{n}.png').convert('RGBA'), n + '.webp', q, alpha_quality=80)
    # where the light falls on the cloth: soft, slightly uneven edges, thinner where the weave is worn
    w, h = 864, 486; y, x = np.mgrid[0:h, 0:w].astype(np.float32); rng = np.random.default_rng(4); n = np.zeros((h, w), np.float32)
    for k, a in ((4, .5), (9, .3), (22, .2)): n += np.asarray(Image.fromarray(rng.random((k, k * 2)).astype(np.float32)).resize((w, h), Image.BICUBIC)) * a
    d = np.minimum(np.minimum(x, w - x), np.minimum(y, h - y)) + (n - .5) * 22; al = np.clip((d - 4) / 12, 0, 1); al = al * al * (3 - 2 * al) * (1 - .06 * np.clip((n - .55) * 5, 0, 1))
    save(Image.fromarray((np.dstack([np.ones((h, w, 3)), al]) * 255).astype('uint8')), 'sail_film.webp', 80, alpha_quality=90)

if want('fonts'):
    F = ROOT + '/game/Assets/Ebbfall/Resources/UI/Fonts/'
    if not os.path.isdir(F): F = os.path.dirname(subprocess.check_output(['find', ROOT + '/game/Assets/Ebbfall', '-name', 'Barlow-Medium.ttf'], text=True).split('\n')[0]) + '/'
    for n in ('BigShouldersDisplay-Black', 'Barlow-Medium', 'Barlow-SemiBold'):
        subprocess.check_call([sys.executable, '-m', 'fontTools.subset', F + n + '.ttf', '--unicodes=U+0020-007E,U+00A0,U+00A9,U+2013,U+2014,U+2018-201D,U+2026,U+00D7', '--flavor=woff2', f'--output-file={ROOT}/site/fonts/{n}.woff2', '--layout-features=*'])
        print(n, os.path.getsize(f'{ROOT}/site/fonts/{n}.woff2') // 1024, 'KB')

if want('story'):
    for n in ('title_key_wide', 'title_key'):
        p = f'{ART}Story/{n}.png'
        if os.path.exists(p): im = Image.open(p).convert('RGB'); save(im, n + '.webp', 80)
    for p in glob.glob(ROOT + '/.work/uiobj/../../art-src/ui-prototype/pieces/*.png'):
        n = os.path.basename(p)[:-4]
        if n in ('wear', 'flag_toll', 'flag_home', 'flag_tank', 'rope', 'bell', 'buoy', 'tape'): im = Image.open(p).convert('RGBA'); im.thumbnail((1400, 1400)); save(im, f'ui_{n}.webp', 80)
    ico = ROOT + '/game/Assets/Ebbfall/Icons/app_icon.png'
    if os.path.exists(ico): im = Image.open(ico).convert('RGBA'); im.resize((180, 180), Image.LANCZOS).save(OUT + 'icon.png'); im.resize((32, 32), Image.LANCZOS).save(OUT + 'favicon.png')
