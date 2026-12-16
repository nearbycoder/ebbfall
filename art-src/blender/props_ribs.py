"""The Ribs, landmark of The Long Haul: a leviathan big enough to drive through. blender -b --python-exit-code 1 --python props_ribs.py -- all | ids... [--look OUT.png]"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from props_lib import *
import props_lib as P

def bone(): return M('bone_big', '#A3967E', raw=True, rough=.92, var=.42, obj=.12, wear=.6, wear_color='#C9BEA6', grime=1.0, fade=.1, crust=.5, bump=1.0, streak=.6, streak_color='#3E3022', rust=0, soot=.5, dust=.35, flecks=.3)
def bone_dark(): return M('bone_dark', '#86775E', raw=True, rough=.9, var=.25, wear=.2, grime=.8, crust=.2, rust=0)
def limb(r, pts, r0, r1, fx=1.25, s0=0.0, mt=None, knob=.2, snap=False, nu=22):
    """A worn bone along a bent line: oval, swollen at the near end, pitted, cracked lengthways; a snapped end is ragged."""
    P_ = np.array(pts, float); tt = np.linspace(0, 1, len(P_)); at = lambda w: np.stack([np.interp(w, tt, P_[:, i]) for i in range(3)], -1)
    def fn(u, w):
        d = at(np.clip(w + .02, 0, 1)) - at(np.clip(w - .02, 0, 1)); d /= np.linalg.norm(d, axis=-1, keepdims=True) + 1e-9; e1 = np.cross(d, [0, 1.0, .02]); e1 /= np.linalg.norm(e1, axis=-1, keepdims=True) + 1e-9; e2 = np.cross(d, e1); a = u * 6.283
        n = noise3(np.stack([np.cos(a) * .8 + s0, np.sin(a) * .8, w * 9], -1)); n2 = noise3(np.stack([np.cos(a) * 3 + s0, np.sin(a) * 3, w * 34], -1)); n3 = noise3(np.stack([np.cos(a) * 7 + s0, np.sin(a) * 7, w * 8], -1)); end = np.sqrt(np.clip((1 - w) / .02, 0, 1)) if not snap else np.where(w > .985 - .05 * np.abs(noise3(np.stack([np.cos(a) * 2.5 + s0, np.sin(a) * 2.5, w * 0], -1))), .55, 1)
        R = lerp(r0, r1, w) * (1 + .22 * n + .15 * n2 - .10 * np.clip(n3 - .2, 0, 1) + knob * np.exp(-(w / .05) ** 2)) * np.sqrt(np.clip(w / .02, 0, 1)) * end; q = at(w) + (e1 * np.cos(a)[..., None] / fx + e2 * np.sin(a)[..., None] * fx) * R[..., None]; return q[..., 0], q[..., 1], q[..., 2]
    surf(fn, nu, max(40, len(pts) * 4), mt or bone(), r, closed=True)
def curve(side, full=1.0, lean=0.0, n=30):
    """One rib seen from in front: out from the spine, round, and in again to the ground."""
    out = []
    for i in range(n): t = i / (n - 1) * full; a = lerp(96, -26, t); x = 4.95 * math.cos(rad(a)) * (1.0 if a < 60 else 1 - .05 * (a - 60) / 36); z = 1.75 + 3.95 * math.sin(rad(a)) * (1 if a > 0 else .98 * 1.12); out.append((side * max(.12, x + .18), lean * math.sin(t * 3.1) + .16 * math.sin(i * .5), z))
    return out
def knuckle(r, p, s, rot=(0, 0, 0), s0=0.0):
    """One vertebra, the size of a car engine: drum, spine, two stubs."""
    m = bone(); g = group(r, p, rot); surf(lambda u, w: (.62 * s * np.cos(u * 6.283) * (1 - .18 * np.sin(w * math.pi)) * np.sqrt(np.clip(np.minimum(w, 1 - w) / .05, 0, 1)) * (1 + .1 * noise3(np.stack([np.cos(u * 6.283) * 2 + s0, np.sin(u * 6.283) * 2, w * 3], -1))), (w - .5) * 1.25 * s, .56 * s * np.sin(u * 6.283) * (1 - .18 * np.sin(w * math.pi)) * np.sqrt(np.clip(np.minimum(w, 1 - w) / .05, 0, 1)) * (1 + .1 * noise3(np.stack([np.cos(u * 6.283) * 2 + s0 + 5, np.sin(u * 6.283) * 2, w * 3], -1)))), 34, 22, m, g, closed=True)
    limb(g, [(0, -.1 * s, .3 * s), (.03 * s, .02, .9 * s), (.02, .22 * s, 1.5 * s)], .26 * s, .15 * s, 1.5, s0 + 2, knob=0, snap=True); [limb(g, [(sd * .4 * s, 0, .1 * s), (sd * .95 * s, .06, .22 * s), (sd * 1.4 * s, .12, .16 * s)], .20 * s, .12 * s, 1.3, s0 + sd, knob=0, snap=True) for sd in (-1, 1)]
def feet(r, s0):
    for sd in (-1, 1): [drift(r, sd * (4.7 + U(-.5, .7)), U(-.8, .5), U(.8, 1.5), U(.55, .9), U(.15, .42), U(0, 180), s=s0 + i * 1.7 + sd) for i in range(4)]
    pebbles(r, 18, 11, 1.8, bone_dark(), (.03, .09), .2)

@prop('bones_rib', 3, solid={'boxes': [[-4.75, 0, 1.3, 1.1], [4.75, 0, 1.3, 1.1]]})
def bones_rib(r, v, st):
    feet(r, v * 9.1); m = bone()
    if v == 1: [limb(r, curve(sd, 1, sd * .1), .36, .22, 1.35, sd * 3 + 1) for sd in (-1, 1)]; knuckle(r, (0, 0, 5.75), .92, (4, 3, 0), 1.3)
    if v == 2: limb(r, curve(-1, 1, .12), .37, .22, 1.35, 7); up = curve(1, 1, -.1); limb(r, list(reversed(up))[:15], .25, .31, 1.35, 8, knob=0, snap=True); knuckle(r, (-.25, .05, 5.65), .92, (-6, 9, 4), 5.1)
    if v == 3:
        limb(r, curve(1, 1, .1), .36, .22, 1.35, 12); knuckle(r, (.15, 0, 5.7), .9, (5, -8, -6), 8.8); up = curve(-1, 1, .1); limb(r, list(reversed(up))[:9], .25, .30, 1.35, 13, knob=0, snap=True); limb(r, [(-6.6 + i * .28, -1.15 + .5 * math.sin(i * .34) ** 2, .12 + .10 * math.sin(i * .5)) for i in range(9)], .25, .30, 1.2, 14, knob=0, snap=True)

@prop('bones_fallen', solid={'box': [7.2, 1.3]})
def bones_fallen(r, v, st):
    """One rib that came down, lying across the road where it fell."""
    [drift(r, x, y, rx, ry, h, a, s=x * 3 + y) for x, y, rx, ry, h, a in ((-3.0, -.5, 1.2, .6, .22, 12), (.2, -.75, 1.5, .5, .2, -5), (2.8, .35, 1.1, .55, .25, 20))]
    limb(r, [(-3.75 + 7.5 * i / 23, .62 * math.sin(i / 23 * math.pi) - .25 + .05 * math.sin(i * .9), .34 + .42 * math.sin(i / 23 * math.pi) ** 1.5) for i in range(24)], .40, .24, 1.35, 31, snap=True)
    limb(r, [(2.2 + i * .22, -1.0 + .03 * i, .14 + .04 * math.sin(i)) for i in range(7)], .2, .15, 1.3, 33, knob=0, snap=True); pebbles(r, 22, 8, 2.2, bone_dark(), (.03, .10), .25)

@prop('bones_skull', solid={'boxes': [[0, -1.1, 6.0, 3.8], [0, 2.9, 2.4, 4.2]]})
def bones_skull(r, v, st):
    """The head, beak to the north, the cheek bones a lane wide."""
    m = bone(); dk = bone_dark(); [drift(r, x, y, rx, ry, h, a, s=x + y) for x, y, rx, ry, h, a in ((-2.9, -1.6, 2.0, 1.4, .6, 20), (2.9, -1.4, 2.1, 1.3, .55, -15), (0, -3.2, 2.6, 1.0, .5, 0), (-1.5, 2.2, 1.0, 2.2, .35, 8), (1.5, 2.4, 1.0, 2.0, .35, -8))]
    S = 2.75; g = group(r, (0, -1.0, 1.3), (0, 0, -90)); g.scale = (S, S, S * .92); wid = lambda q: .98 * np.sin(np.clip(q * 1.02 + .13, 0, 1) * math.pi) ** .6 * (1 - .62 * smooth(.34, .62, q)) + .13 * (1 - q) + .06
    eye = lambda x, y: ((x - .12) / .42) ** 2 + ((np.abs(y) - .66) / .24) ** 2
    def skull(u, q):
        a = u * math.pi; c, n_ = np.cos(a), np.sin(a); x = 1.45 - 3.75 * q; hgt = .98 * np.sin(np.clip(q * .95 + .12, 0, 1) * math.pi) ** .75 * (1 - .5 * smooth(.3, .6, q)) + .1; y = wid(q) * np.sign(c) * np.abs(c) ** .85; f = .022 * noise3(np.stack([x * 6, y * 6, n_ * 4], -1)) + .012 * noise3(np.stack([x * 17, y * 17, n_ * 9], -1))
        return x, y * (1 + f), .12 + hgt * (n_ ** .8) * (1 + f) + .13 * np.exp(-(c / .13) ** 2) * (1 - smooth(.45, .7, q)) + .1 * np.exp(-((eye(x, y) - 1.5) / .55) ** 2)
    surf(skull, 220, 260, m, g, solid=.05, cut=lambda x, y, z: np.maximum.reduce([1 - eye(x, y) + .22 * noise3(np.stack([x * 5, y * 5, z * 0], -1)), 1 - ((x + 1.35) / .34) ** 2 - ((np.abs(y) - .13) / .075) ** 2, 1 - ((x - 1.05) / .34) ** 2 - ((y - .30) / .26) ** 2 + .9 * noise3(np.stack([x * 4 + 3, y * 4, z * 0], -1)), .06 - np.abs(y - .05 + .05 * np.sin(x * 9) + .04 * noise3(np.stack([x * 12, y * 0, z * 0], -1))) * 9 - 9 * np.maximum(0, .25 - x), x - 1.38 + .22 * noise3(np.stack([y * 3, x * 0, z * 3], -1))]))
    sph(.8, (-.05, 0, .2), L('black', key='void'), g, (1.3, .85, .55)); [surf(lambda u, w, sd=sd: (1.15 - 3.3 * w + .05 * np.cos(u * 6.283), sd * ((.98 - .78 * w ** 1.5) + (.1 + .05 * (1 - w)) * np.cos(u * 6.283) * np.sqrt(np.clip(w / .05, 0, 1))) + sd * .16, -.3 + (.17 * (1 - .5 * w)) * np.sqrt(np.clip(w / .05, 0, 1)) * np.sin(u * 6.283) * (1 + .5 * np.exp(-((w - .08) / .1) ** 2))), 20, 60, m, g, closed=True) for sd in (-1, 1)]
    for i in range(15):
        for sd in (-1, 1):
            if (i, sd) in ((3, -1), (4, -1), (8, -1), (6, 1), (11, 1)): continue
            l = U(.12, .21); b_ = (-.35 - i * .132 + wob(.02), sd * (.98 - .78 * ((1.5 + i * .132) / 3.3) ** 1.5 + .1), -.16); rod(b_, (b_[0] + U(.02, .07), b_[1] + sd * .02, b_[2] + l), .040, m, g, r2=.008 if RNG.random() > .3 else .022, verts=10)
    knuckle(r, (.4, -5.1, .55), .85, (30, 12, 25), 21); pebbles(r, 34, 8, 9, dk, (.03, .10), .3)
if __name__ == '__main__': main()
