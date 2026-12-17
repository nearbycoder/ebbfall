#!/usr/bin/env python3
"""The app icon taken apart for Android, which cuts its own shape out of two layers and lets them slide over each other.

Back: sky, sun and water. Front: the buoy on the mud, with nothing behind it. Same drawing and same press as app_icon.png, but printed past the
edges, because the launcher shows only the middle 72 of 108 units. The third layer is the same front in one colour, for phones that tint icons.
usage: build_android.py   writes android_back.png, android_front.png, android_tint.png beside app_icon.png."""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "portraits"))
import printkit as pk
from build_logo import buoy, emblem, wave
ICONS = os.path.join(pk.ROOT, "game/Assets/Ebbfall/Icons"); M, W = 256, 1536                 # the icon's 1024 are the 72 units that show; the rest is bleed
S = lambda k=0, a=0, b=0: "rgb(%d,%d,%d)" % (k * 255, a * 255, b * 255)                       # three ink coverages, see printkit

def back():
    wv = lambda y, a=13, wl=250, ph=0, **q: wave(y, a, wl, ph, -300, 1324, **q)
    return (f'<defs><linearGradient id="g" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="1024"><stop offset="0" stop-color="{S(.42, 1)}"/><stop offset=".55" stop-color="{S(0, 1)}"/></linearGradient><linearGradient id="h" x1="0" y1="0" x2="0" y2="1"><stop offset="0.35" stop-color="{S()}"/><stop offset="1" stop-color="{S(0, .62)}"/></linearGradient></defs>'
        f'<rect x="-{M}" y="-{M}" width="{W}" height="{W}" fill="url(#g)"/><circle cx="520" cy="420" r="338" fill="url(#h)"/><path d="M{wv(468)}L{wv(512, rev=True)}Z" fill="{S(0, 0, 1)}"/><path d="M{wv(546, 11, 220, 1.0)}" fill="none" stroke="{S(0, 0, 1)}" stroke-width="14"/>')

def front(ink, light, rust, mud):
    """The buoy and the mud it stands on. The cracks are the icon's own, run on past the edge."""
    top = "M-300 806L-20 800L180 786L330 806L560 780L760 800L1044 782L1324 796"; whole = emblem(("#000", "#000", ink, light, rust, "#000"), rx=0); cracks = whole[whole.index('stroke-width="12"/>') + len('stroke-width="12"/>'):].replace("</g>", "")
    run = "".join(f'<path d="{d}" fill="none" stroke="{ink}" stroke-width="{w}"/>' for d, w in (("M104 1040L86 1120L120 1200L96 1300", 30), ("M402 1040L440 1130L410 1300", 30), ("M690 1040L668 1130L720 1300", 30), ("M952 1040L990 1120L960 1300", 28), ("M1040 914L1130 890L1200 930L1300 900", 12), ("M-18 884L-90 900L-160 870L-280 890", 8), ("M1124 892L1110 980L1160 1080L1130 1300", 18), ("M-120 884L-90 980L-140 1080L-110 1300", 18)))
    return f'<ellipse cx="610" cy="806" rx="300" ry="22" fill="{ink}"/><g transform="translate(548 722) rotate(17) scale(.98)">{buoy((ink, light, rust))}</g><path d="{top}V1300H-300Z" fill="{mud}"/><path d="{top}" fill="none" stroke="{ink}" stroke-width="12"/>{cracks}{run}'

def draw(body, name): return pk.chrome_svg(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-{M} -{M} {W} {W}" width="{W}" height="{W}">{body}</svg>', W, W, os.path.join(pk.WORK, name), scale=2)
def ink(a, alpha=None): return pk.press(a[..., :3] * a[..., 3:], ("ink", "rust", "tide"), seed=41, pitch=15, reg=((0, 0), (4.5, -3), (-4, 4)), alpha=alpha)
def keep(im, name, size=864): im.resize((size, size), Image.LANCZOS).save(os.path.join(ICONS, name), optimize=True); print(name)

def main():
    b = draw(back(), "droid_b.png"); keep(ink(b).convert("RGB"), "android_back.png")
    f = draw(front(S(1), S(), S(0, 1), S(0, .16)), "droid_f.png"); keep(ink(f, pk.shift(f[..., 3], 0, 0)), "android_front.png")
    # One colour: ink where the drawing is ink, clear elsewhere, and the mud only as its cracks and its edge.
    t = draw(front("#fff", "#000", "#000", "#000"), "droid_t.png"); al = t[..., 0] * t[..., 3]; keep(Image.fromarray((np.dstack([np.ones_like(al)] * 3 + [al]) * 255 + .5).astype(np.uint8)), "android_tint.png", 432)

if __name__ == "__main__": main()
