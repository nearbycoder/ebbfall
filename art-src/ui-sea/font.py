"""Distance-field lettering for the painted words. python3 font.py <Resources/UI/Sea> [preview.png]

One texture for every face. R = tight signed distance (crisp edges), G = wide outside distance (the stain and the glow behind a word), so
one quad per letter can draw both without a second font texture. 'huge' repeats the stencil face at a larger size for titles on 4K screens.
"""
import json, os, sys
import numpy as np
from PIL import Image
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
here = os.path.dirname(os.path.abspath(__file__)); fonts = os.path.join(here, '../../game/Assets/Ebbfall/Resources/UI/Fonts')
ALL = ''.join(map(chr, range(32, 127))) + '“”‘’–—…·•×°é½'; BIG = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 .,-&!?:\'’'
FACES = [('stencil', 'BigShouldersDisplay-Black', 88, 30, 6, ALL), ('plain', 'BarlowCondensed-SemiBold', 66, 22, 6, ALL), ('form', 'SplineSansMono-Medium', 52, 12, 5, ALL), ('huge', 'BigShouldersDisplay-Black', 208, 9, 8, BIG)]
W = 2048

def segments(gs, name, k):
    pen = DecomposingRecordingPen(gs); gs[name].draw(pen); out, cur, start = [], None, None
    def q(a, b, c, n=12):
        p = a
        for i in range(1, n + 1): t = i / n; r = (1 - t) ** 2 * a + 2 * (1 - t) * t * b + t * t * c; out.append((p, r)); p = r
    for op, args in pen.value:
        P = [np.array(a, float) * k for a in args if a is not None]
        if op == 'moveTo': cur = start = P[0]
        elif op == 'lineTo': out.append((cur, P[0])); cur = P[0]
        elif op == 'qCurveTo':
            off, end = P[:-1], P[-1]
            for i, c in enumerate(off): e = end if i == len(off) - 1 else (c + off[i + 1]) / 2; q(cur, c, e); cur = e
        elif op == 'curveTo':
            a, (b, c, d) = cur, P; p = a
            for i in range(1, 17): t = i / 16; r = (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d; out.append((p, r)); p = r
            cur = d
        elif op == 'closePath' and np.abs(cur - start).sum() > 1e-6: out.append((cur, start)); cur = start
    return np.array(out) if out else None

def field(seg, x0, y1, w, h):
    """Signed distance in texels, positive inside, for texel centres of a w x h cell whose top-left corner is (x0, y1)."""
    X = x0 + np.arange(w) + .5; Y = y1 - np.arange(h) - .5; px, py = np.meshgrid(X, Y); px, py = px.ravel(), py.ravel(); best = np.full(px.shape, 1e9); wind = np.zeros(px.shape, int)
    for (ax, ay), (bx, by) in seg:
        dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
        if L < 1e-9: continue
        t = np.clip(((px - ax) * dx + (py - ay) * dy) / L, 0, 1); d = (px - ax - t * dx) ** 2 + (py - ay - t * dy) ** 2; best = np.minimum(best, d)
        up = (ay <= py) & (by > py); dn = (by <= py) & (ay > py); side = dx * (py - ay) - (px - ax) * dy; wind += (up & (side > 0)).astype(int) - (dn & (side < 0)).astype(int)
    return (np.sqrt(best) * np.where(wind != 0, 1, -1)).reshape(h, w)

def kerning(f, cmap, chars):
    names = {cmap[ord(c)]: c for c in chars if ord(c) in cmap}; out = {}; gpos = f['GPOS'].table; want = set()
    for fr in gpos.FeatureList.FeatureRecord:
        if fr.FeatureTag == 'kern': want |= set(fr.Feature.LookupListIndex)
    for li in sorted(want):
        for st in gpos.LookupList.Lookup[li].SubTable:
            st = getattr(st, 'ExtSubTable', st)
            if st.LookupType != 2: continue
            cov = st.Coverage.glyphs
            if st.Format == 1:
                for g, ps in zip(cov, st.PairSet):
                    if g in names:
                        for r in ps.PairValueRecord:
                            if r.SecondGlyph in names and r.Value1: out.setdefault((names[g], names[r.SecondGlyph]), r.Value1.XAdvance or 0)
            else:
                c1, c2 = st.ClassDef1.classDefs, st.ClassDef2.classDefs; cs = set(cov)
                for a in names:
                    if a not in cs: continue
                    for b in names:
                        v = st.Class1Record[c1.get(a, 0)].Class2Record[c2.get(b, 0)].Value1
                        if v and getattr(v, 'XAdvance', 0): out.setdefault((names[a], names[b]), v.XAdvance)
    return out

def main():
    out = sys.argv[1]; cells = []; meta = dict(width=W, height=0, faces=[])
    for fi, (name, file, px, pad, tight, chars) in enumerate(FACES):
        f = TTFont(f'{fonts}/{file}.ttf'); em = f['head'].unitsPerEm; k = px / em; cmap = f.getBestCmap(); gs = f.getGlyphSet(); face = dict(name=name, px=px, pad=pad, tight=tight, ascent=f['hhea'].ascent / em, descent=-f['hhea'].descent / em, cap=f['OS/2'].sCapHeight / em, x=f['OS/2'].sxHeight / em, glyphs=[], kerns=[]); meta['faces'].append(face)
        for c in chars:
            if ord(c) not in cmap: print('missing', name, c); continue
            g = cmap[ord(c)]; adv = f['hmtx'][g][0] / em; seg = segments(gs, g, k); rec = dict(c=ord(c), adv=round(adv, 5), x=0, y=0, w=0, h=0, ox=0, oy=0); face['glyphs'].append(rec)
            if seg is None: continue
            lo, hi = seg.reshape(-1, 2).min(0), seg.reshape(-1, 2).max(0); x0, y0 = np.floor(lo) - pad, np.floor(lo[1]) - pad; x0 = int(np.floor(lo[0])) - pad; y0 = int(np.floor(lo[1])) - pad; x1 = int(np.ceil(hi[0])) + pad; y1 = int(np.ceil(hi[1])) + pad
            rec.update(w=x1 - x0, h=y1 - y0, ox=round(x0 / px, 5), oy=round(-y1 / px, 5)); cells.append((y1 - y0, x1 - x0, rec, seg, x0, y1, pad, tight))
        ks = kerning(f, cmap, chars); face['kerns'] = [v for (a, b), u in sorted(ks.items()) if abs(u / em) > .006 for v in (ord(a), ord(b), round(u / em * 10000))]; print(name, len(face['glyphs']), 'glyphs', len(face['kerns']) // 3, 'pairs')
    cells.sort(key=lambda c: (-c[0], -c[1])); x = y = row = 2
    for h, w, rec, *_ in cells:
        if x + w + 2 > W: x = 2; y += row + 2; row = 0
        rec['x'], rec['y'] = x, y; x += w + 2; row = max(row, h)
    H = (y + row + 2 + 127) // 128 * 128; meta['height'] = H; tex = np.zeros((H, W, 3), np.uint8)
    for h, w, rec, seg, x0, y1, pad, tight in cells:
        d = field(seg, x0, y1, w, h); r = np.clip(.5 + d / (2 * tight), 0, 1); g = np.clip(1 + d / pad, 0, 1); tex[rec['y']:rec['y'] + h, rec['x']:rec['x'] + w, 0] = np.round(r * 255); tex[rec['y']:rec['y'] + h, rec['x']:rec['x'] + w, 1] = np.round(g * 255)
    Image.fromarray(tex).save(f'{out}/letters.png', optimize=True); json.dump(meta, open(f'{out}/letters.json', 'w'), separators=(',', ':')); print(W, H, os.path.getsize(f'{out}/letters.png') // 1024, 'KB')
main()
