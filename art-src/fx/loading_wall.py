"""The inside of a ferry's hull, face on: backdrop of the web loading screen. The porthole and the painted words are laid over it by the page.

blender -b --python-exit-code 1 --python art-src/fx/loading_wall.py -- <out.png> [px width]
"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'blender'))
import ui_objects as U
from ui_objects import *
W, H = 8.0, 4.5
# Built standing up (X across, Z up, facing -Y) so rust and wet run down the plates. Helpers take (across, up, out).
def bx(size, at, m, r, **kw): w, h, t = size; x, y, z = at; return box((w, t, h), (x, -z, y), m, r, **kw)
def P(x, y, z): return (x, -z, y)
def rivets(x0, x1, y0, y1, step, m, r, z):
    n = max(1, round(max(abs(x1 - x0), abs(y1 - y0)) / step))
    for i in range(n + 1): ball(0.030, P(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, z), m, r, scale=(1, 0.55, 1), n=12)
def wall(r):
    hull = [grit.paint(f'w{i}', c, fail=0.42, rust=0.95, soot=0.45, salt=0, rough=0.42, scale=0.75, dent=1.2, fade=0) for i, c in enumerate(('#2F5C62', '#28525A', '#356163'))]; rib = grit.paint('wrib', '#284B50', fail=0.58, rust=1.0, soot=0.5, salt=0, rough=0.45, scale=1.2, fade=0)
    for row, (y, h, z) in enumerate(((-1.75, 1.45, 0.0), (-0.42, 1.45, 0.045), (0.92, 1.45, 0.0), (2.2, 1.3, 0.045))):      # strakes lapped, each a little proud of the one below
        for c in range(-1, 3):
            x = c * 3.5 - 1.7 + (row % 2) * 1.6; m = hull[(row + c) % 3]; o = bx((3.5, h, 0.06), (x, y, z), m, r, bevel=0.012); dent(o, 0.026, 0.9, 5, row * 7 + c)
            rivets(x - 1.66, x - 1.66, y - h / 2 + .1, y + h / 2 - .1, 0.155, m, r, z + 0.035)
        rivets(-4.2, 4.2, y - h / 2 + 0.07, y - h / 2 + 0.07, 0.17, rib, r, z + 0.035)
    for x in (-3.72, 3.72): bx((0.26, 5, 0.10), (x, 0, 0.14), rib, r, bevel=0.012); bx((0.05, 5, 0.34), (x, 0, 0.28), rib, r, bevel=0.01); rivets(x - .09, x - .09, -2.3, 2.3, 0.21, rib, r, 0.195); rivets(x + .09, x + .09, -2.3, 2.3, 0.21, rib, r, 0.195)
    cp = grit.paint('wpipe', '#9A4B32', fail=0.5, rust=0.9, soot=0.5, salt=0, rough=0.5, scale=1.5, fade=0); tube([P(-4.3, 2.08, 0.30), P(4.3, 2.08, 0.30)], 0.105, cp, r)
    for x in (-1.9, 2.55):
        for d in (-0.035, 0.035): cyl(0.19, 0.05, P(x + d, 2.08, 0.30), cp, r, 'X', n=28, bevel=0.006)
        for a in range(6): cyl(0.022, 0.16, P(x, 2.08 + 0.15 * math.sin(a * 1.047 + .5), 0.30 + 0.15 * math.cos(a * 1.047 + .5)), M.steel, r, 'X', n=8)
    for j, (c, sag) in enumerate((('#1C1D1E', 0.10), ('#26221E', 0.16), ('#4A3A2A', 0.06))):
        m = grit.paint(f'wc{j}', c, fail=0, rust=0, soot=0.5, salt=0, rough=0.8, fade=0); xs = [-4.4, -2.6, -0.6, 1.4, 3.1, 4.4]
        for a, b in zip(xs, xs[1:]): tube([P(a + (b - a) * t / 10, 1.86 - j * 0.052 - sag * 4 * (t / 10) * (1 - t / 10), 0.14 + j * .01) for t in range(11)], 0.021, m, r)
    for x in (-2.6, -0.6, 1.4, 3.1): bx((0.05, 0.24, 0.04), (x, 1.81, 0.17), M.steel, r, bevel=0.008)
def main():
    a = k.args(); out = os.path.abspath(a[0]); px = int(a[1]) if len(a) > 1 else 1920; r = U.studio(96); RNG.seed(5); wall(r); s = bpy.context.scene; s.world.node_tree.nodes['Background'].inputs[1].default_value = 0.14
    for o in list(s.collection.objects):
        if o.type == 'LIGHT': bpy.data.objects.remove(o)
    # a low lamp to the left rakes across the plates; daylight from the porthole side is colder
    for at, to, e, c, sz in ((P(-3.0, 2.6, 1.5), P(-0.6, 0, 0), 150, (1.0, .74, .45), .7), (P(3.2, 1.9, 3.0), P(1.0, -0.2, 0), 80, (.62, .80, 1.0), 2.4)):
        l = bpy.data.lights.new('lamp', 'AREA'); l.energy = e; l.color = c; l.size = sz; o = bpy.data.objects.new('lamp', l); s.collection.objects.link(o); o.location = at; o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    s.render.resolution_x, s.render.resolution_y = px * 2, round(px * 2 * H / W); s.render.pixel_aspect_x = s.render.pixel_aspect_y = 1; c = s.camera; c.data.sensor_fit = 'HORIZONTAL'; c.data.ortho_scale = W; c.location = (0, -60, 0); c.rotation_euler = (math.pi / 2, 0, 0)
    settle(r); im = k.downscale(k._render(), 2); k.save_png(grit.grade(im, 1.0, 1.05), out)
if __name__ == '__main__': main()
