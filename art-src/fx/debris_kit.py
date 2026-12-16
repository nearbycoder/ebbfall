"""Loose round things that roll away from a wreck: a road wheel and an oil drum, drawn for 16 headings.

blender -b --python-exit-code 1 --python art-src/fx/debris_kit.py -- [out.png]

Sheet of 16 x 6 cells, 80 px each (1.25 units at 64 px per unit), pivot at the point under the middle of the thing.
Rows 0-3: the wheel upright, then leaning 32, 62 and 90 degrees (flat on its side). Rows 4-5: the drum on its side, 8 headings over half a turn x 4 stages of roll.
"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'blender'))
from gritkit import *
CELL, COLS, ROWS, LIFT = 1.25, 16, 6, 0.20
def spot(i): y, x = divmod(i, COLS); return ((x + 0.5) * CELL - COLS * CELL / 2, ROWS * CELL / 2 - (y + 0.5) * CELL, 0)
def main():
    out = os.path.abspath(k.args()[0]) if k.args() else os.path.join(k.ART, 'FX', 'debris_kit.png'); k.reset(64); r = root('kit'); R, W = 0.40, 0.26
    for t, tilt in enumerate((0, 32, 62, 90)):
        for h in range(16):
            g = root('w'); g.parent = r; g.location = spot(t * 16 + h); g.rotation_euler = (0, 0, D(h * 22.5)); q = root('t'); q.parent = g; a = D(tilt); q.location = (0, 0, R * math.cos(a) + W / 2 * math.sin(a)); q.rotation_euler = (a, 0, 0)
            RNG.seed(3); w = wheel_tyre(R, W, (0, 0, 0), q, worn=0.6); w.rotation_euler = (0, D(h * 37), 0)
    drum = grit.paint('kit_drum', '#8A3F2B', fail=0.5, rust=0.85, soot=0.6, scale=2.0, rough=0.5); rim = grit.paint('kit_rim', '#5A4A3C', fail=0.7, rust=0.9, soot=0.6, metal=0.4)
    for p in range(4):
        for h in range(8):
            g = root('d'); g.parent = r; g.location = spot(64 + p * 8 + h); g.rotation_euler = (0, 0, D(h * 22.5)); b = root('b'); b.parent = g; b.location = (0, 0, 0.25); b.rotation_euler = (0, D(p * 90 + 20), 0)
            cyl(0.245, 0.72, (0, 0, 0), drum, b, 'Y', n=36, bevel=0.015)
            for y in (-0.36, -0.12, 0.12, 0.36): torus(0.247, 0.012, (0, y, 0), rim if abs(y) > 0.3 else drum, b, 'Y', n=36, seg=6)
            for y in (-0.361, 0.361): cyl(0.222, 0.004, (0, y, 0), drum, b, 'Y', n=36, bevel=0); cyl(0.034, 0.016, (0.12, y, 0.05), rim, b, 'Y', n=12)
            box((0.010, 0.30, 0.25), (0.243, 0.0, 0), M.cream, b, bevel=0.002)
    settle(r); k.frame(COLS * CELL, ROWS * CELL, lift=LIFT, ppu=k.PPU * 2); a = k.bleed(k.downscale(k._render(), 2)); k.save_png(grit.grade(a, 0.92, 1.0), out)
if __name__ == '__main__': main()
