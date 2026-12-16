"""The cast. Each function models one sitter and returns everything needed to cut and print them."""
import math, os, random
import numpy as np
from sculpt import *


def S(k=0, a=0, b=0): return (k, a, b)                       # swatch: key, second, third ink coverage
def css(s): return "rgb(%d,%d,%d)" % tuple(int(round(c * 255)) for c in s)


def torso(s, w=1.0, y=0.0, z=0.0, mat="cloth", drop=0.0, depth=1.0, yoke=False):
    s.ell(0, -40 + y, -3 + z, 19 * w, 20, 11.5 * depth, mat=mat)
    if yoke: s.ell(0, -24.5 + y, -2.2 + z, 9.5, 6.0, 8.6 * depth, k=4, mat=mat)
    for x in (-1, 1):
        s.ell(x * 15.5 * w, -29.5 + y - drop, -3.5 + z, 7.5 * w, 6.5, 8 * depth, k=5, mat=mat)
        s.tube([(x * 5, -21 + y, -5 + z, 4.2), (x * 16 * w, -26.5 + y - drop, -4 + z, 5.0)], k=5, mat=mat)
        s.tube([(x * 18.5 * w, -30 + y - drop, -3 + z, 6.2), (x * 22 * w, -48 + y, -1 + z, 6.4)], k=2.5, mat=mat)


def folds(s, lines, k=1.2, mat="cloth", op=ADD):
    for ln in lines: s.tube(ln, k=k, mat=mat, op=op)


def face_ramps(hi, light, mid, dark=S(1), lims=(.13, .34, .80), lip=None, white=S(), iris=S(1)):
    """One skin, four flat tones. Lips sit half a step darker so the mouth reads without an outline."""
    a, b, c = lims
    return {"skin": [(a, dark), (b, mid), (c, light), (9, hi)],
            "lip": lip or [(a + .03, dark), (b + .16, mid), (9, light)],
            "eye": [(.055, dark), (.15, S(.34, .1, .1)), (9, white)], "iris": [(9, iris)], "glint": [(9, S())],
            "pupil+lash+mouth+brow+line": [(9, S(1))]}


FINE = [(-3.3, 0, 8, 2.9), (3.3, 0, 8, 2.9), (0, -6.6, 9, 3.4), (0, -4, 10, 2.2)]


def drape(s, mat="cloth", seed=1, amp=1.0, y=0.0):
    """Cloth hanging off the shoulders: sharp ridges fanning from neck and armpits rather than even wrinkles."""
    s.disp(STRAND, .85 * amp, .115, .030, .10, seed=seed, mat=mat, reach=3, M=T(0, 0, 0) @ Rz(6), ball=(1, -42 + y, 8, 17))
    s.disp(STRAND, .95 * amp, .135, .036, .12, seed=seed + 3, mat=mat, reach=3, M=Rz(-38), ball=(-15, -33 + y, 3, 15))
    s.disp(STRAND, .95 * amp, .135, .036, .12, seed=seed + 5, mat=mat, reach=3, M=Rz(36), ball=(15, -33 + y, 3, 15))
    s.disp(FBM, .30 * amp, .16, .12, .16, seed=seed + 7, mat=mat, reach=3)


def collar(s, y=-19.5, z=-1.5, r_top=6.2, r_bot=9.6, h=2.6, wall=.34, tilt=14, gap=34, yaw=0, spread=0.0, mat="cloth2", squash=.95, rnd=.2):
    """A folded collar: a flared band cut open at the throat."""
    with s.pose(T(0, y, z) @ Ry(yaw) @ Rx(tilt)):
        with s.group(k=0.0):
            s.cone(0, 0, 0, h, r_bot, r_top, wall=wall, rnd=rnd, squash=squash, mat=mat)
            for x in (-1, 1): s.box(x * spread, -h * .2, 14, math.tan(math.radians(gap / 2)) * 14 * .5, h * 3, 9, 0.1, yaw=x * gap * .5, roll=x * 10, op=SUB)
            s.disp(FBM, .22, .22, .5, .22, seed=yaw + 4, reach=1.5)


def hand(s, M, curls=((8, 20, 15),) * 4, mat="glove", spread=0.04, thumb=((4.4, -1.2, -.4, 1.25), (6.6, 1.4, -1.0, 1.1), (7.4, 4.0, -1.6, .95)), scale=1.0, cuff=True, nails=False):
    """Back of the hand towards +z, fingers up +y, thumb on +x."""
    with s.pose(M):
        with s.group(k=0.3):
            s.box(0, 0, 0, 3.9, 4.3, 1.35, 1.2, mat=mat, k=.5)
            s.ell(2.6, -1.6, -.7, 2.2, 3.0, 1.5, k=1.2, mat=mat)
            for i, (bx, L, r) in enumerate(((2.95, 1.0, .98), (1.0, 1.1, 1.0), (-1.0, 1.02, .96), (-2.85, .82, .86))):
                y, z, a = 3.6, .15, 0.0; pts = [(bx, 2.2, .1, r)]; pts.append((bx, y + .6, z + .25, r * 1.06))
                for ang, ln in zip(curls[i], (4.0, 2.7, 2.1)):
                    a += math.radians(ang); y += math.cos(a) * ln * L; z -= math.sin(a) * ln * L; bx += spread * (i - 1.5) * -2.0
                    pts.append((bx, y, z, r * (.97 if len(pts) < 4 else .84)))
                s.tube(pts, n=5, k=.45, mat=mat)
            s.tube(thumb, k=.9, mat=mat)
            if cuff: s.tube([(0, -4.4, 0, 2.6), (0, -7.5, 0, 3.0)], k=1.0, mat=mat)


def _gauge():
    """Oda's backdrop: the tide gauge in the Constancy's engine room, needle resting on empty."""
    o = ['<rect width="768" height="960" fill="{b}"/><circle cx="468" cy="372" r="300" fill="{g}"/>']
    for i in range(0, 61):
        a = math.radians(-220 + i * 260 / 60); L = 34 if i % 5 == 0 else 16; w = 7 if i % 5 == 0 else 3
        o.append(f'<line x1="{468 + 284 * math.cos(a):.1f}" y1="{372 + 284 * math.sin(a):.1f}" x2="{468 + (284 - L) * math.cos(a):.1f}" y2="{372 + (284 - L) * math.sin(a):.1f}" stroke="{{k}}" stroke-width="{w}"/>')
    a0, a1 = math.radians(-34), math.radians(40)
    o.append(f'<path d="M{468 + 232 * math.cos(a0):.1f} {372 + 232 * math.sin(a0):.1f} A232 232 0 0 1 {468 + 232 * math.cos(a1):.1f} {372 + 232 * math.sin(a1):.1f}" fill="none" stroke="{{r}}" stroke-width="18"/>')
    return "".join(o)


GAUGE = _gauge()
DUST = '<rect width="768" height="960" fill="{b}"/>' + "".join(f'<path d="M{x} {y} q{L*.3:.0f} {-h} {L*.6:.0f} {-h*.2:.0f} t{L*.4:.0f} {h*.1:.0f} q{-L*.35:.0f} {h*.9:.0f} {-L*.7:.0f} {h*.35:.0f} t{-L*.3:.0f} {-h*.25:.0f}z" fill="{{d}}"/>' for x, y, L, h in ((-60, 250, 330, 16), (420, 96, 420, 22), (500, 330, 380, 14), (-90, 520, 260, 18), (560, 520, 300, 20), (90, 70, 260, 10), (610, 210, 200, 9)))


def oda():
    s = Scene(); pose = T(1.5, 0, 0) @ Ry(-30) @ Rx(3) @ Rz(4)
    f = dict(skull_w=1.0, jaw_w=.93, jaw_r=1.0, chin_w=1.1, chin_r=.95, chin_y=.3, cheek=1.12, cheek_y=.1, flesh=1.08, jowl=.9, under=.75, brow=.85, brow_y=.15,
             open=.82, lower=.8, hood=.75, bag=.95, crow=.8, socket=.88, gaze=(.22, .02), tilt=.0, eye_r=1.2,
             nose_w=1.12, nose_l=.25, bump=1.0, tip=1.12, tip_y=-.25, nose_z=.25, bridge=.95, ala=1.05,
             mouth_w=1.05, upper=.72, lower_lip=.85, smile=.28, smirk=.22, nasolabial=.52, marion=.45, furrow=.8, frown=.12, mouth_line=.12,
             ear=1.05, neck=.9, tendon=1.0, apple=.2, brow_hair=.31, brow_arch=.5, brow_tilt=.25, lash=.10)
    with s.pose(pose):
        head(s, **f); neck(s, base=(0, -20, -4), **f)
        with s.group(k=.15):                                                   # grey hair dragged up into a knot
            s.ell(0, 4.7, -1.7, 8.1, 7.9, 9.9, mat="hair")
            s.ell(0, -1.7, 10.2, 7.2, 9.1, 8.6, op=SUB, k=.5)
            s.half(0, -3.2, 0, op=SUB, k=.6, pitch=-12)
            for x in (-1, 1): s.ell(x * 8.2, -2.6, .3, 2.2, 4.2, 3.0, op=SUB, k=.4)
            s.disp(POLAR, .42, 9.0, .10, .10, seed=2, reach=2.5, M=T(0, 12.5, -5.5) @ Rx(-14))
        with s.group(k=.3):
            s.ell(.6, 13.8, -5.2, 4.3, 3.6, 4.1, mat="hair"); s.ell(-1.8, 15.3, -4.6, 2.4, 2.0, 2.5, k=1.2, mat="hair"); s.ell(3.0, 12.6, -3.4, 2.0, 2.2, 2.2, k=1.2, mat="hair")
            s.disp(STRAND, .42, .35, 1.05, .9, seed=6, reach=2, M=T(0, 13, -5) @ Rz(28))
        for q in ([(-6.9, 4.2, 3.6, .22), (-7.9, 1.8, 3.8, .18), (-7.6, -1.8, 4.4, .12), (-8.3, -4.0, 4.2, .03)], [(-7.4, 5.0, 2.0, .2), (-8.9, 2.4, 2.4, .14), (-9.1, -.6, 2.6, .03)], [(5.0, 8.4, 5.6, .2), (6.9, 6.6, 6.0, .13), (7.6, 4.3, 6.4, .03)], [(-1.5, 16.2, -4, .25), (-3.4, 18.4, -3.4, .14), (-4.2, 19.4, -3, .03)], [(3.2, 14.2, -3, .25), (5.8, 15.6, -2.4, .14), (7.0, 15.3, -2.2, .03)]): s.tube(q, mat="hair", k=.2)
        s.tube([(-6.0, 15.4, -2.8, .42), (6.2, 12.0, -4.6, .42)], smooth=False, mat="prop"); s.tube([(-6.0, 15.4, -2.8, .42), (-7.0, 15.68, -2.65, .05)], smooth=False, mat="paper")   # pencil through the knot
        with s.pose(T(0, 8.1, 7.3) @ Rx(-38)):                                 # reading glasses, parked
            for x in (-1, 1):
                s.torus(x * 3.25, 0, 0, 2.55, .27, pitch=90, mat="metal"); s.cone(x * 3.25, 0, 0, .06, 2.5, 2.5, pitch=90, mat="lens")
                s.tube([(x * 5.8, .4, 0, .24), (x * 7.6, .9, -2.2, .24), (x * 8.7, -.4, -7.5, .22)], mat="metal")
            s.tube([(-.8, .5, .1, .24), (0, .95, .35, .24), (.8, .5, .1, .24)], mat="metal")
    torso(s, w=.98, y=2.8, mat="cloth")
    collar(s, y=-17.3, z=-2.2, r_top=6.1, r_bot=10.2, h=2.9, gap=46, yaw=-8, tilt=16, mat="cloth")
    s.tube([(-.2, -21, 7.4, .4), (-.6, -27, 9.6, .5), (-.6, -46, 10.5, .5)], k=.8, mat="cloth")                                 # placket
    drape(s, seed=12, y=2.5)
    with s.pose(T(0, 2.3, 0)), s.group(k=.2):                                  # oil rag over the shoulder
        s.tube([(14.6, -23.0, -9, 1.2), (14.0, -19.6, -2.5, 2.0), (11.8, -24.5, 6.0, 2.3), (11.3, -32, 8.6, 2.0), (12.4, -39, 8.8, 1.5)], mat="cloth3"); s.tube([(14.8, -20.2, 1, 1.3), (14.8, -26, 6.0, 1.7), (15.3, -33, 7.8, 1.3), (16.6, -37.5, 7.6, .6)], k=.8, mat="cloth3")
        s.tube([(9.8, -27, 7.4, .7), (9.2, -33.5, 9.2, .9), (8.8, -37.5, 9.4, .3)], k=.8, mat="cloth3")
        s.disp(STRAND, .55, .34, .06, .30, seed=3, reach=2.5)
    R = face_ramps(S(0, 0, .30), S(0, .40, .55), S(.30, .85, .6), lims=(.12, .35, .74), lip=[(.15, S(1)), (.5, S(.35, .95, .5)), (9, S(0, .75, .5))])
    R.update({"hair": [(.20, S(1)), (.42, S(.50, 0, .9)), (.56, S(0, 0, .5)), (9, S())], "prop": [(.2, S(1)), (9, S(0, 1, 0))], "paper": [(9, S(0, 0, .6))], "metal": [(9, S(1))], "lens": [(.25, S(.3)), (9, S(0, 0, .1))],
              "cloth": [(.15, S(1)), (.33, S(.55, 1)), (.78, S(0, 1)), (9, S(0, .62))], "cloth3": [(.15, S(1)), (.42, S(.4, 0, .5)), (9, S())]})
    return dict(scene=s, cam=(.8, -6.5, 150), ppu=18.2, light=(-.70, .33, .62), inks=("ink", "rust", "brass"), soft_mats={"hair": (.55, .45)}, lift=[(0, -5.0, 9.6, 2.6, .17)], ramps=R, rims={"cloth": ((.95, .25, -.2), .55, S(.3, 1, .2)), "skin": ((.98, .05, -.22), .62, S(0, 1, .4))}, fine=FINE, pose=pose,
        back=GAUGE, vars=dict(b=S(0, 0, 1), g=S(0, 0, .35), k=S(1), r=S(0, 1, 0)))


def jory():
    s = Scene(); pose = T(-1.0, 0, 0) @ Ry(24) @ Rx(-5) @ Rz(-9)
    f = dict(skull_w=.95, skull_h=1.0, jaw_w=.80, jaw_r=.82, chin_w=.82, chin_r=.92, chin_y=.5, cheek=.95, flesh=1.06, brow=.65, brow_y=.35, hollow=.0,
             open=.98, lower=.85, gaze=(-.16, .05), tilt=.10, eye_r=1.32, iris=.70, bag=.0, socket=.82,
             nose_w=.95, nose_l=-.15, bump=-.25, tip=.92, tip_y=.35, nose_z=.1, bridge=.85, ala=.92,
             mouth_w=1.0, upper=.48, lower_lip=.62, smile=.85, smirk=.2, gap=.95, teeth=1.15, nasolabial=.0,
             ear=1.08, ear_out=.9, neck=.80, tendon=.7, apple=.35, brow_hair=.28, brow_arch=.7, brow_tilt=-.1, lash=.13)
    with s.pose(pose):
        head(s, **f); neck(s, base=(0, -20, -4), **f)
        with s.group(k=.1):                                                    # hair with the wind in it
            s.ell(0, 5.0, -1.8, 7.9, 7.6, 9.5, mat="hair"); s.ell(0, -1.5, 10.3, 6.9, 8.4, 8.6, op=SUB, k=.5); s.half(0, -2.4, 0, op=SUB, k=.6, pitch=-14)
            for x in (-1, 1): s.ell(x * 7.9, -2.0, .6, 2.0, 4.2, 3.2, op=SUB, k=.4)
            rng = random.Random(5)
            for i in range(44):                                                # locks streaming to the right
                a = rng.uniform(-.2, 1.0); bx = -6.8 + 12.5 * rng.random(); bz = rng.uniform(-6, 5.5); by = 4.9 + 7.4 * math.sqrt(max(0.02, 1 - (bx / 8) ** 2 - ((bz + 1.8) / 9.8) ** 2))
                L = rng.uniform(5, 12.5); up = rng.uniform(.8, 6.5); r = rng.uniform(.7, 1.3)
                s.tube([(bx - 1.4, by - 1.2, bz, r * .9), (bx + L * .28, by + up * .75, bz + .4, r), (bx + L * .66, by + up * .9 - .3, bz + .6, r * .62), (bx + L, by + up * .45 + a, bz + .4, .04)], k=.35, mat="hair", n=7)
            for q in ([(-5.5, 7.6, 6.2, 1.0), (-2.6, 9.8, 8.4, 1.1), (1.2, 9.2, 9.6, .8), (4.4, 7.2, 9.6, .04)], [(-3.0, 9.0, 7.4, .9), (.8, 10.8, 8.8, 1.0), (4.6, 9.6, 8.8, .6), (7.8, 8.6, 8.4, .04)]): s.tube(q, k=.3, mat="hair")
            s.disp(STRAND, .24, .22, 1.35, 1.0, seed=4, reach=2, M=Rz(14))
        with s.pose(T(0, 6.1, 7.2) @ Rx(-27)):                                 # goggles on the brow
            for x in (-1, 1):
                with s.pose(T(x * 3.35, 0, 0) @ Ry(x * 17) @ Rx(90)):
                    s.cone(0, 0, 0, 1.15, 2.95, 2.6, rnd=.35, mat="strap", k=.2); s.torus(0, 1.1, 0, 2.5, .42, mat="metal"); s.cone(0, 1.0, 0, .25, 2.4, 2.4, rnd=.1, mat="lens")
            s.tube([(-.9, .1, .9, .42), (.9, .1, .9, .42)], mat="metal", smooth=False)
        s.tube([(-5.2, 5.6, 6.3, .95), (-7.5, 4.9, 2.4, 1.0), (-8.6, 3.9, -3, 1.0), (-6.5, 3.0, -9, 1.0)], mat="strap"); s.tube([(5.2, 5.6, 6.3, .95), (7.5, 4.9, 2.4, 1.0), (8.6, 3.9, -3, 1.0), (6.5, 3.0, -9, 1.0)], mat="strap")
        rng = random.Random(9)
        for i in range(26):
            x = rng.uniform(-4.9, 4.9); y = -2.5 + rng.gauss(0, .75) - abs(x) * .05; r = rng.uniform(.09, .17)
            s.ink([(x, y, 8, r), (x + .03, y, 8, r)], mat="stubble", only="skin", n=1)
    torso(s, w=.86, y=3.2, mat="cloth", drop=.5)
    with s.pose(T(0, 1.6, 0)), s.group(k=.2):                                                        # neckerchief, tail flying
        s.tube([(-7.5, -18.5, 3.2, 2.0), (-8.0, -16.6, -4, 2.2), (0, -15.2, -9.5, 2.2), (8.0, -16.6, -4, 2.2), (7.0, -18.8, 3.6, 2.1), (1.5, -21.6, 7.2, 1.9), (-4.5, -21.2, 6.4, 1.9), (-7.5, -18.5, 3.2, 2.0)], mat="cloth2")
        s.tube([(-6.6, -21.5, 4.4, 1.5), (0, -24.4, 7.4, 1.9), (7.2, -21.2, 4.6, 1.5)], k=1.4, mat="cloth2")
        s.tube([(7.0, -18.6, 1.0, 1.5), (13.0, -16.8, .5, 2.3), (19.5, -17.6, 1.0, 2.5), (27, -13.6, 0, 2.2), (33, -14.5, 0, 1.4)], k=1.2, mat="cloth2"); s.tube([(7.0, -19.8, 1.2, 1.2), (13.5, -20.6, 1.6, 1.9), (20, -21.2, 1.4, 1.8), (26.0, -18.2, 1, .6)], k=1.2, mat="cloth2")
        s.disp(STRAND, .5, .07, .42, .3, seed=8, reach=2.5, M=Rz(6))
    drape(s, seed=21, y=3, amp=.9)
    for x in (-1, 1): s.tube([(x * 7.8, -20, -2, 1.3), (x * 8.6, -25, 5.4, 1.3), (x * 8.8, -44, 9.2, 1.3)], k=.1, mat="trim", flat=1.7)
    R = face_ramps(S(), S(0, .30), S(.12, .85), dark=S(1), lims=(.12, .36, .80), lip=[(.14, S(1)), (.42, S(.12, .9)), (9, S(0, .5))], iris=S(.55, 0, 1))
    R.update({"stubble": [(.14, S(1)), (9, S(.1, .95))], "teeth": [(.05, S(.5)), (9, S())], "hair": [(.30, S(1)), (.60, S(.62, 1)), (9, S(0, .40))],
              "strap": [(.2, S(1)), (.5, S(.55, 0, 1)), (9, S(.1, 0, 1))], "metal": [(.16, S(1)), (.42, S(.4)), (9, S())], "lens": [(.30, S(.5, 0, 1)), (.62, S(0, 0, 1)), (9, S(0, 0, .25))],
              "cloth": [(.16, S(1)), (.4, S(.45, .1, .15)), (9, S(0, .06, .02))], "cloth2": [(.15, S(1)), (.36, S(.5, 0, 1)), (.8, S(0, 0, 1)), (9, S(0, 0, .45))], "trim": [(.2, S(1)), (9, S(.75, .4))]})
    return dict(scene=s, cam=(2.4, -4.6, 150), ppu=19.6, light=(-.60, .40, .66), inks=("ink", "rust", "tide"), ramps=R, lift=[(-2.5, -2.6, 8.6, 2.4, .16)], rims={"skin": ((.95, .1, -.2), .62, S(0, 1))}, fine=FINE, pose=pose,
        back=DUST, vars=dict(b=S(0, 1), w=S(), d=S(.0, .55)))


def brakka():
    s = Scene()
    pose = T(0.5, 0, 0) @ Ry(27) @ Rx(-6) @ Rz(-3)
    f = dict(skull_w=1.03, forehead=-0.2, jaw_w=1.08, jaw_r=1.12, chin_w=1.25, chin_r=1.1, chin_y=-0.2, cheek=1.05, brow=1.25, brow_y=0.15, frown=0.3,
             open=0.92, lower=0.85, hood=0.45, bag=0.7, gaze=(-0.30, 0.02), eye_r=1.2, tilt=0.05,
             nose_w=1.28, nose_l=-0.1, nose_z=-0.35, bump=0.9, tip=1.05, ala=1.2, crook=0.55, bridge=1.15,
             mouth_w=1.12, upper=1.0, lower_lip=1.15, mouth_y=-0.15, nasolabial=0.22, marion=0.35, smirk=-0.12, furrow=0.35, muzzle=1.03,
             ear=0.95, neck=1.22, tendon=1.2, brow_hair=0.36, lash=0.12)
    with s.pose(pose):
        head(s, **f); neck(s, base=(0, -20, -4), **f)
        # old split through the brow, healed badly
        s.ink([(-4.6, 4.9, 8, .03), (-4.1, 3.2, 8, .17), (-3.75, 1.5, 8, .13), (-3.7, .9, 8, .02)], mat="scar")
        s.ink([(-.75, -.25, 8, .03), (-.1, -.62, 8, .14), (.5, -.55, 8, .12), (1.1, -.9, 8, .02)], mat="scar")
    torso(s, w=1.22, y=1.0, mat="cloth", depth=1.15)
    s.ell(0, -18.5, -5.5, 9.5, 7.0, 6.5, mat="strap")                          # jersey behind the neck, always in shadow
    # storm collar: a padded roll standing up around the neck, open at the throat
    with s.group(k=0.6):
        s.tube([(-3.5, -24.5, 8.6, 2.2), (-8.6, -19.5, 6.0, 3.1), (-11.6, -14.6, -1.0, 3.3), (-8.0, -11.5, -8.5, 3.2), (0, -10.8, -11, 3.1), (8.0, -11.5, -8.5, 3.2), (11.6, -14.8, -1.0, 3.3), (8.2, -20.0, 6.2, 3.1), (2.5, -26.5, 9.2, 2.2)], mat="cloth2")
        s.tube([(-7.0, -27.0, 7.2, 2.6), (-12.5, -21.5, 3.2, 2.6), (-14.0, -17.5, -3.0, 2.6)], k=1.2, mat="cloth2")
        s.tube([(7.0, -28.0, 7.2, 2.6), (12.5, -21.8, 3.2, 2.6), (14.0, -17.5, -3.0, 2.6)], k=1.2, mat="cloth2")
        s.disp(FBM, 0.55, .22, .5, .22, seed=3, reach=2)
        s.disp(FBM, 0.62, .78, .78, .78, seed=5, reach=2)                      # fleece, matted into curls
    # quilted channels on the coat and the pull of the closure
    s.tube([(0.5, -26, 9.6, .28), (0.8, -32, 11.2, .28), (0.6, -44, 11.4, .28)], op=SUB, k=1.2)
    drape(s, seed=31, y=1, amp=1.15)
    for yy in (-30.5, -36.5):
        s.tube([(-2.6, yy, 11.6, .62), (2.6, yy - .4, 11.9, .62)], mat="button", smooth=False)
        s.tube([(-6.2, yy + .6, 10.8, .26), (-2.0, yy + .7, 12.1, .26), (0, yy - .2, 12.5, .26), (4.6, yy - .5, 11.6, .26), (7.0, yy + .2, 10.6, .26)], mat="trim")
    sk = [(0.13, S(1)), (0.34, S(.58, 1)), (0.80, S(.20, 1)), (9, S(0, .8))]
    return dict(scene=s, cam=(0.5, -9.5, 150), ppu=17.6, light=(-0.72, 0.50, 0.50), inks=("ink", "rust", "tide"),
        ramps={"skin": sk, "scar": [(.3, S(1)), (9, S(0, .3))], "lip": [(.18, S(1)), (.5, S(.62, 1)), (9, S(.25, 1))],
               "eye": [(.055, S(1)), (.15, S(.3, .2)), (9, S(0, .05, 0))], "iris": [(9, S(.8, 1))], "glint": [(9, S())], "pupil+lash+mouth+brow+line": [(9, S(1, 0, 0))],
               "cloth": [(.18, S(1, 0, 0)), (.38, S(.62, 0, 1)), (.74, S(.12, 0, .95)), (9, S(0, 0, .6))],
               "cloth2": [(.16, S(1, 0, 0)), (.34, S(.45, .35, .3)), (.66, S(.05, .28, .12)), (9, S(0, 0, 0))],
               "strap": [(9, S(1))], "button": [(.3, S(1, 0, 0)), (9, S(0, 1, 0))], "trim": [(.3, S(1, 0, 0)), (9, S(0, .25, 0))]},
        rims={"skin": ((0.95, 0.15, -0.25), 0.52, S(.30, .2, .95)), "cloth": ((0.95, 0.2, -0.2), .6, S(.45, 0, 1))},
        fine=[(-3.3, 0, 8, 2.9), (3.3, 0, 8, 2.9), (0, -6.6, 9, 3.4), (0, -4, 10, 2.2)], pose=pose,
        back='<rect width="768" height="960" fill="{b}"/><circle cx="500" cy="330" r="250" fill="{sun}"/>', vars=dict(b=S(0, 0, 1), sun=S(0, .9, 0)))


def ilse():
    s = Scene(); pose = T(1.5, .8, 0) @ Ry(-50) @ Rx(2) @ Rz(2)
    f = dict(skull_w=.96, skull_h=1.02, forehead=.35, jaw_w=.84, jaw_r=.88, chin_w=.82, chin_r=.90, chin_z=.1, cheek=1.15, cheek_y=.3, flesh=.95, hollow=.0, brow=.60, brow_y=.35,
             open=.98, lower=.80, hood=.15, bag=.3, gaze=(-.04, .06), tilt=.13, eye_r=1.30,
             nose_w=.98, nose_l=.0, bump=-.05, tip=.88, nose_z=.0, bridge=.74, ala=.95,
             mouth_w=.98, upper=1.12, lower_lip=1.12, muzzle=1.05, smile=-.06, nasolabial=.22, frown=.35, marion=.15,
             ear=.95, neck=.80, tendon=1.15, apple=.0, brow_hair=.23, brow_arch=.75, lash=.18)
    with s.pose(pose):
        head(s, **f); neck(s, base=(-1.0, -20, -4), **f)
        with s.group(k=.05):                                                   # close natural hair, a little grown out on the road
            s.ell(0, 5.1, -1.9, 8.2, 8.3, 10.1, mat="hair"); s.ell(0, 2.4, -6.6, 6.6, 7.2, 5.6, k=1.5, mat="hair")
            s.ell(0, -1.6, 10.4, 7.5, 9.5, 8.6, op=SUB, k=.25); s.half(0, -4.2, 0, op=SUB, k=.6, pitch=-16)
            for x in (-1, 1): s.ell(x * 8.2, -2.5, .2, 2.4, 4.4, 3.1, op=SUB, k=.3)
            s.disp(FBM, .50, 1.5, 1.5, 1.5, seed=3, reach=2); s.disp(FBM, .22, 3.4, 3.4, 3.4, seed=4, reach=2)
        s.ell(-8.3, -4.1, -1.6, .42, .42, .42, mat="metal")
    torso(s, w=.90, y=3.0, mat="cloth")
    drape(s, seed=44, y=3, amp=.8)
    with s.pose(T(0, -16.6, -2.4) @ Ry(-22) @ Rx(11)):                         # Authority storm collar, unbuttoned
        with s.group(k=0):
            s.cone(0, .3, 0, 4.0, 8.4, 7.6, wall=.42, rnd=.3, mat="cloth2"); s.box(0, 1, 11, 2.6, 8, 8, .1, op=SUB)
            s.disp(FBM, .25, .2, .3, .2, seed=2, reach=2)
        for yy in (-2.4, -1.2): s.torus(0, yy, 0, 8.45 - .1 * yy, .16, mat="trim")
    s.box(1.5, -33, 9.8, 3.2, 12, 1.0, .8, yaw=10, pitch=8, k=.3, mat="cloth")  # storm flap
    for yy in (-25.5, -31.5): s.ell(3.0, yy, 11.0 + (-25.5 - yy) * .12, .75, .75, .5, mat="button")
    # where the badge was: unfaded cloth, stitch holes, a corner still hanging
    B = T(-11.6, -27.6, 0) @ Rz(5)
    with s.pose(B):
        for yy in (-2.2, -.9, .4, 1.7): s.ink([(-2.1, yy, 0, .85), (2.1, yy, 0, .85)], mat="badge", only="cloth", n=1)
        for i in range(7):
            x = -2.9 + i * .97
            for yy in (2.75, -3.2): s.ink([(x, yy, 0, .09), (x + .5, yy + .08, 0, .09)], mat="line", n=1)
        for i in range(6):
            y = -2.8 + i * .98
            for xx in (-3.2, 3.15): s.ink([(xx, y, 0, .09), (xx + .05, y + .5, 0, .09)], mat="line", n=1)
        for q in ([(2.2, 2.3, 0, .10), (3.6, 1.2, 0, .09), (3.3, -.4, 0, .07), (4.3, -1.3, 0, .02)], [(-2.6, -2.8, 0, .10), (-3.3, -4.2, 0, .08), (-2.6, -5.2, 0, .02)], [(.4, -2.8, 0, .1), (.9, -4.6, 0, .08), (.3, -5.8, 0, .02)]): s.ink(q, mat="line")
    # chart tube across the back, strap over the chest
    with s.pose(T(12.5, -12, -10.5) @ Rz(-24)):
        s.cone(0, 0, 0, 22, 3.1, 3.1, rnd=.2, mat="prop"); s.cone(0, 20.4, 0, 2.2, 3.5, 3.5, rnd=.35, mat="prop2"); s.torus(0, 13.5, 0, 3.15, .28, mat="prop2"); s.torus(0, 4.5, 0, 3.15, .28, mat="prop2"); s.torus(0, 22.6, 0, 1.1, .3, pitch=90, mat="metal")
    s.tube([(14.5, -17.5, -6, .95), (10.5, -19.2, .5, .95), (4.5, -26.5, 8.6, .95), (-4, -35, 11.0, .95), (-13, -45, 9, .95)], mat="strap", k=.1)
    R = face_ramps(S(0, .72), S(.16, 1), S(.60, 1), lims=(.12, .36, .76), lip=[(.15, S(1)), (.40, S(.66, 1)), (9, S(.30, 1))], white=S())
    R.update({"hair": [(.50, S(1)), (.74, S(.80, .7)), (9, S(.45, 1))], "metal": [(.25, S(1)), (9, S())],
              "cloth": [(.14, S(1)), (.34, S(.52, 0, .9)), (.62, S(0, 0, .55)), (9, S())], "cloth2": [(.14, S(1)), (.36, S(.48, 0, .8)), (.60, S(0, 0, .5)), (9, S())], "trim": [(.2, S(1)), (9, S(.85, 0, .4))],
              "badge": [(.2, S(1)), (9, S(.42, 0, 1))], "button": [(.3, S(1)), (9, S(0, 1))], "prop": [(.18, S(1)), (.44, S(.45, 1)), (9, S(0, 1))], "prop2": [(.2, S(1)), (9, S(.12, 0, .1))], "strap": [(.18, S(1)), (.4, S(.66, 1)), (9, S(.15, 1))]})
    return dict(scene=s, cam=(1.6, -7.4, 150), ppu=18.2, light=(-.66, .42, .62), inks=("ink", "rust", "foam"), ramps=R, soft_mats={"hair": (.6, .2), "prop": (.35, .35)}, lift=[(0, -5.2, 9.6, 2.6, .20), (0, -8.4, 8.8, 2.4, .15), (4.6, -5.6, 5.0, 3.4, .10)],
        rims={"skin": ((.95, .1, -.3), .58, S(.0, .2, 1)), "cloth": ((.95, .25, -.2), .6, S(.2, 0, 1)), "hair": ((.9, .35, -.25), .60, S(.1, 0, 1))}, fine=[(q[0], q[1], q[2], q[3]) for q in FINE] + [(-8, -1, -1, 3.2)], pose=pose,
        back=CHART, vars=dict(b=S(0, 0, 1), c=S(0, 0, 0), d=S(0, 0, .45), k=S(1), r=S(0, 1)))


def _chart():
    """Ilse's backdrop: the Meridin Basin as a tide chart, depths shoaling to the Sill."""
    rng = random.Random(12); o = ['<rect width="768" height="960" fill="{b}"/>']
    for i in range(13):
        pts = []; r = 70 + i * 46; cx, cy = 560 - i * 8, 250 + i * 8
        for k in range(48):
            a = 2 * math.pi * k / 48
            w = 1 + .13 * math.sin(2 * a + i * .22) + .09 * math.sin(3 * a + 1.3 - i * .15) + .05 * math.sin(5 * a + i * .4)
            pts.append((cx + r * w * math.cos(a) * 1.05, cy + r * w * math.sin(a)))
        d = "M%.1f %.1f" % pts[0]
        for k in range(48):
            p0, p1, p2, p3 = pts[k - 1], pts[k], pts[(k + 1) % 48], pts[(k + 2) % 48]
            d += " C%.1f %.1f %.1f %.1f %.1f %.1f" % (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6, p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6, p2[0], p2[1])
        o.append(f'<path d="{d}Z" fill="none" stroke="{{c}}" stroke-width="{6 if i % 4 == 0 else 2.6}"/>')
    for _ in range(26):
        x, y = rng.uniform(20, 748), rng.uniform(20, 600); o.append(f'<text x="{x:.0f}" y="{y:.0f}" font-family="BarlowI" font-size="20" fill="{{k}}">{rng.randint(2, 96)}</text>')
    o.append('<path d="M640 60v96M592 108h96" stroke="{k}" stroke-width="3"/><circle cx="640" cy="108" r="30" fill="none" stroke="{k}" stroke-width="3"/><path d="M640 52l9 26h-18z" fill="{r}"/>')
    return "".join(o)


CHART = _chart()


def nan():
    s = Scene(); pose = T(-.5, 0, 0) @ Ry(-17) @ Rx(-1) @ Rz(-4)
    f = dict(skull_w=1.04, skull_h=.97, jaw_w=.98, jaw_r=.95, chin_w=1.15, chin_r=1.05, chin_z=.35, chin_y=.7, cheek=1.42, cheek_y=.25, flesh=.92, hollow=.35, jowl=.95, under=.6, brow=.95, brow_y=-.15,
             open=.50, lower=.62, hood=1.0, bag=1.1, crow=1.2, gaze=(.16, -.02), tilt=.09, eye_r=1.18, lash=.11,
             nose_w=1.30, nose_l=.15, bump=-.1, tip=1.15, nose_z=-.2, bridge=.95, ala=1.12,
             mouth_w=1.05, upper=.35, lower_lip=.50, muzzle=.93, smile=.10, smirk=-.28, nasolabial=.75, marion=.7, furrow=1.25, frown=.3, mouth_line=.13, mouth_y=.35,
             ear=1.15, neck=1.02, tendon=1.6, apple=.2, brow_hair=.34, brow_tilt=.3, brow_len=.9)
    with s.pose(pose):
        head(s, **f); neck(s, base=(0, -20, -4), **f)
        for x in (-1, 1):                                                      # deep weathering on cheeks and mouth
            for a in range(4): s.ink([(x * (4.2 + a * .55), -3.4 - a * .2, 0, .01), (x * (4.9 + a * .45), -5.2 - a * .1, 0, .06), (x * (4.6 + a * .42), -7.4 + a * .25, 0, .01)], only="skin")
        with s.group(k=.1):                                                    # knitted cap, rolled brim
            s.ell(0, 6.2, -1.6, 8.7, 8.6, 10.2, mat="knit"); s.ell(.8, 12.6, -4.2, 4.6, 3.4, 5.0, k=2.5, mat="knit"); s.half(0, 4.6, 0, op=SUB, k=.3, pitch=-11)
            s.disp(WEAVE, .26, 17, 3.6, 0, reach=2, M=T(0, 0, -1.5))
        with s.group(k=.1):
            with s.pose(T(0, 6.1, -1.5) @ Rx(11)): s.cone(0, 0, 0, 1.75, 8.7, 8.5, rnd=.9, squash=.84, mat="cap"); s.torus(0, 0, 0, 8.6, 1.15, squash=.75, mat="cap", k=.6); s.disp(WEAVE, .30, 22, 1.2, 0, reach=2)
        for x in (-1, 1):                                                      # white hair escaping at the sides
            with s.group(k=.2):
                s.tube([(x * 7.6, 4.2, 2.6, .9), (x * 8.3, 1.2, 1.6, 1.15), (x * 8.6, -2.4, .4, 1.1), (x * 9.4, -6.2, .4, .6), (x * 9.0, -9.0, .8, .05)], mat="hair"); s.tube([(x * 7.4, 3.8, 3.6, .6), (x * 7.9, .6, 3.2, .6), (x * 8.3, -2.2, 3.0, .04)], mat="hair")
                s.disp(STRAND, .28, 1.3, .12, 1.0, seed=3, reach=2)
        # pipe, clenched
        s.tube([(1.9, -6.35, 8.4, .30), (3.6, -6.9, 10.4, .33), (5.4, -8.4, 12.0, .40), (6.6, -9.6, 12.8, .6)], mat="prop"); s.tube([(6.7, -9.6, 12.9, 1.0), (7.1, -8.4, 13.1, 1.22), (7.3, -6.9, 13.3, 1.12)], mat="prop", k=.5); s.cone(7.35, -6.05, 13.4, .35, .95, .95, rnd=.1, roll=-9, mat="prop2")
    torso(s, w=1.08, y=3.2, mat="cloth", depth=1.05)
    drape(s, seed=63, y=3, amp=1.0)
    with s.pose(T(0, -15.6, -2.6) @ Ry(-10) @ Rx(13)):                         # oilskin: big stiff collar and cape
        with s.group(k=0):
            s.cone(0, -.6, 0, 3.8, 12.6, 8.6, wall=.42, rnd=.3, mat="cloth2"); s.box(1.2, -1, 14, 3.4, 8, 8, .1, op=SUB, yaw=6)
            s.disp(FBM, .55, .16, .3, .16, seed=12, reach=2)
    with s.group(k=.3):                                                        # jersey neck under it
        s.cone(0, -16.8, -2.6, 2.9, 7.2, 6.2, wall=.9, rnd=.8, pitch=8, mat="knit"); s.disp(WEAVE, .24, 20, 2.0, 0, reach=2, M=T(0, 0, -2.6))
    s.tube([(1.6, -22, 8.4, .5), (2.0, -30, 11.0, .6), (2.0, -46, 11.2, .6)], k=.5, mat="cloth")
    for yy in (-25.5, -32.5): s.box(1.7, yy, 11.0 + (-25 - yy) * .05, 2.6, .55, .5, .25, roll=-4, mat="trim"); s.torus(-1.1, yy, 11.3, .8, .25, pitch=90, mat="metal")
    R = face_ramps(S(), S(0, .42), S(.34, .85), lims=(.13, .36, .72), lip=[(.16, S(1)), (.5, S(.46, .9)), (9, S(.12, .8))])
    R.update({"hair": [(.18, S(1)), (.38, S(.45)), (9, S())], "knit": [(.18, S(1)), (.40, S(.55, 0, 1)), (.86, S(0, 0, 1)), (9, S(0, 0, .55))], "cap": [(.18, S(1)), (.42, S(.6, 0, 1)), (.80, S(.08, 0, .95)), (9, S(0, 0, .45))],
              "prop": [(.3, S(1)), (.62, S(.7, .5)), (9, S(.2, .8))], "prop2": [(9, S(0, 1))], "metal": [(.3, S(1)), (9, S())], "trim": [(.4, S(1)), (9, S(.6, .6))],
              "cloth": [(.15, S(1)), (.34, S(.52, 1)), (.84, S(0, 1)), (9, S(0, .45))], "cloth2": [(.15, S(1)), (.36, S(.45, 1)), (.80, S(0, 1)), (9, S(0, .35))]})
    return dict(scene=s, cam=(-.4, -6.6, 150), ppu=19.0, light=(-.62, .42, .64), inks=("ink", "brass", "tide"), ramps=R, soft_mats={"hair": (.5, .5)}, lift=[(0, -5.0, 9.4, 2.8, .15)],
        rims={"skin": ((.97, .05, -.2), .64, S(0, .9, .0)), "cloth": ((.95, .25, -.2), .55, S(.25, 1))}, fine=FINE, pose=pose,
        back=PIERS, front=SMOKE, vars=dict(b=S(.0, 0, .42), m=S(0, .70, 0), k=S(1), h=S(.22, 0, 1), w=S(), l=S(0, 0, .95), s=S(), t=S(0, 0, .22)))


def _piers():
    """Nan's backdrop: Pilings at first light."""
    o = ['<rect width="768" height="960" fill="{b}"/><circle cx="180" cy="250" r="148" fill="{m}"/>']
    for y, h in ((470, 8), (492, 5), (512, 4)): o.append(f'<rect x="0" y="{y}" width="768" height="{h}" fill="{{l}}"/>')
    for x, t, w in ((24, 380, 14), (74, 372, 10), (132, 376, 14), (196, 384, 10), (560, 356, 14), (618, 350, 10), (676, 354, 14), (736, 346, 12)): o.append(f'<path d="M{x} {t}h{w}l3 {620 - t}h{-w - 6}z" fill="{{h}}"/>')
    o.append('<path d="M-10 366h238l8 14H-10zM536 342h250v14H530z" fill="{h}"/><path d="M6 366v-58l36-30 36 30v58zM92 366v-40h62v-34l20-14 20 14v74zM566 342v-76l44-34 44 34v76zM668 342v-48h30v-40h12v40h60v48z" fill="{h}"/><path d="M28 330h12v18H28zM116 338h10v14h-10zM590 290h14v20h-14zM622 290h14v20h-14zM716 310h12v14h-12z" fill="{m}"/>')
    return "".join(o)


PIERS = _piers()


def ribbon(pts, fill, n=10):
    """A tapering band through (x, y, half-width) points."""
    P = catmull([(x, y, 0, w) for x, y, w in pts], n); L, R = [], []
    for i in range(len(P)):
        a, b = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]; dx, dy = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dy) + 1e-6; x, y, _, w = P[i]
        L.append((x - dy / l * w, y + dx / l * w)); R.append((x + dy / l * w, y - dx / l * w))
    return '<path d="M' + "L".join("%.1f %.1f" % q for q in L + R[::-1]) + f'Z" fill="{fill}"/>'


SMOKE = (ribbon([(437, 462, 3), (456, 440, 7), (504, 424, 11), (562, 404, 16), (606, 354, 20), (590, 290, 20), (606, 228, 25), (670, 182, 29), (702, 112, 30), (676, 34, 32), (694, -30, 34)], "{s}")
    + ribbon([(600, 384, 1), (616, 350, 9), (602, 306, 11), (598, 270, 8), (610, 244, 1)], "{t}") + ribbon([(626, 228, 1), (676, 198, 11), (714, 140, 14), (714, 80, 11), (696, 20, 4)], "{t}")
    + ribbon([(520, 420, 1), (548, 388, 8), (544, 350, 9), (526, 326, 6), (530, 302, 1)], "{s}") + ribbon([(650, 262, 1), (694, 256, 9), (730, 232, 11), (754, 240, 6), (780, 226, 1)], "{s}"))


def lyle():
    s = Scene(); pose = T(0, .5, 0) @ Ry(9) @ Rx(1) @ Rz(0)
    f = dict(skull_w=.97, skull_h=1.02, forehead=.3, jaw_w=.86, jaw_r=.86, chin_w=.84, chin_r=.92, chin_y=-.1, cheek=1.10, cheek_y=.3, flesh=.84, hollow=.0, brow=.70, brow_y=.2,
             open=.74, lower=.66, hood=.45, bag=.4, crow=.0, socket=.80, gaze=(-.14, .0), tilt=.05, eye_r=1.22, lash=.14,
             nose_w=.86, nose_l=.4, bump=.45, tip=.82, tip_y=.05, nose_z=.2, bridge=.78, ala=.86,
             mouth_w=.95, upper=.55, lower_lip=.72, smile=.05, nasolabial=.16, marion=.35, mouth_line=.11,
             ear=.95, neck=.84, tendon=1.2, apple=.0, brow_hair=.24, brow_arch=.45, brow_len=1.05)
    with s.pose(pose):
        head(s, **f); neck(s, base=(0, -20, -6), **f)
        with s.group(k=.05):                                                   # silver hair, set once in the morning and not consulted again
            s.ell(0, 5.2, -1.7, 8.35, 8.1, 10.0, mat="hair"); s.ell(0, 2.0, -5.5, 8.2, 7.6, 6.6, k=1.5, mat="hair")
            s.ell(0, -2.0, 10.4, 7.0, 9.2, 8.8, op=SUB, k=.35); s.half(0, -5.2, 0, op=SUB, k=.6, pitch=-18)
            for x in (-1, 1): s.ell(x * 7.6, -3.4, 2.6, 2.2, 4.2, 3.2, op=SUB, k=.4)
            s.tube([(2.6, 11.0, 4.8, 1.3), (-2.5, 10.6, 5.8, 1.4), (-6.0, 7.4, 4.8, 1.3), (-7.6, 2.8, 2.0, 1.0), (-7.9, -1.0, -1.5, .7)], k=1.4, mat="hair"); s.tube([(3.2, 11.0, 4.8, 1.3), (6.4, 7.6, 4.8, 1.4), (7.9, 2.8, 1.8, 1.1), (8.2, -1.0, -1.5, .7)], k=1.2, mat="hair")
            s.disp(POLAR, .55, 13, .05, .05, seed=8, reach=2, M=T(2.8, 9, -4) @ Rx(64))
        with s.group(k=.3): s.ell(-5.6, -5.4, -8.2, 4.4, 3.6, 3.6, roll=20, mat="hair"); s.disp(POLAR, .40, 5, .5, .2, seed=5, reach=2, M=T(-5.6, -5.4, -8) @ Rz(20) @ Rx(80))
    torso(s, w=.86, y=2.6, mat="cloth", drop=.4, yoke=True)
    with s.pose(T(0, -15.4, -2.3) @ Ry(4) @ Rx(8)):                            # the collar: high, seamless, exact
        with s.group(k=.5):
            s.cone(0, 0, 0, 4.6, 8.0, 6.5, wall=.40, rnd=.3, mat="cloth2"); s.box(0, 4.4, 9, .9, 4.4, 5, .3, op=SUB, k=.3)
    for x in (-1, 1): s.tube([(x * 1.0, -14.4, 5.4, .16), (x * .9, -19.4, 6.9, .16), (x * 1.6, -23, 8.0, .16), (x * 4.4, -30, 9.2, .16), (x * 4.8, -46, 9.6, .16)], mat="trim", k=.05)
    for x in (-1, 1): s.tube([(x * 7.5, -20.4, 1.5, .14), (x * 14.0, -24.0, 1.2, .14), (x * 17.5, -29, 1.5, .14), (x * 17, -46, 3.0, .14)], mat="trim", k=.02)
    s.disp(STRAND, .35, .10, .03, .1, seed=4, mat="cloth", reach=3)
    with s.pose(T(-9.4, -28.2, 7.4) @ Ry(-18) @ Rx(-14)):                      # gate pin
        for i in range(3): s.box(-1.1 + i * 1.1, .3, .3, .33, 1.5, .25, .1, mat="badge")
        s.box(0, -1.75, .3, 1.75, .30, .25, .1, mat="badge")
    R = face_ramps(S(), S(0, .16), S(.10, .80), lims=(.12, .30, .46), lip=[(.14, S(1)), (.42, S(.3, 1)), (9, S(0, .75))], iris=S(.3, 1))
    R.update({"eye": [(.02, S(1)), (.19, S(0, 1)), (9, S())], "hair": [(.22, S(1)), (.42, S(.35, 1)), (.66, S(0, .55)), (9, S())], "cloth": [(.15, S(1)), (.30, S(.60, 1)), (.72, S(0, 1)), (9, S(0, .72))], "cloth2": [(.14, S(1)), (.30, S(.60, 1)), (.66, S(0, 1)), (9, S(0, .7))],
              "trim": [(.10, S(1)), (9, S())], "badge": [(9, S())]})
    return dict(scene=s, cam=(.0, -7.6, 150), ppu=17.6, light=(-.86, .22, .40), amb=.07, lift0=[(-2.6, -2.0, 8.5, 2.4, .30)], inks=("ink", "cobalt", "foam"), ramps=R, soft_mats={"hair": (.85, .15)},
        rims={"skin": ((.92, .0, -.40), .52, S(.0, 1, 0)), "hair": ((.90, .15, -.40), .50, S(.0, 1, 0)), "cloth": ((.92, .3, -.25), .62, S(.30, 1)), "cloth2": ((.92, .05, -.40), .52, S(0, 1))}, fine=FINE, pose=pose,
        back=WINDOW, vars=dict(b=S(1), w=S(), p=S(0, 0, 1), q=S(0, .30, 1), c=S(.25, .55, 1), d=S(.70, 1)))


WINDOW = ('<rect width="768" height="960" fill="{b}"/>'                        # one tall window, and the Basin a long way down
    '<path d="M-20 -20H352V700H-20z" fill="{p}"/><path d="M-20 430 L60 418 140 426 220 412 352 422V700H-20z" fill="{q}"/><path d="M-20 520 L90 508 200 524 352 512V700H-20z" fill="{c}"/>'
    '<path d="M150 -20h14v720h-14zM-20 196h372v12H-20zM-20 470h372v12H-20zM346 -20h16v740h-16z" fill="{b}"/>'
    '<path d="M430 -20 L520 -20 L768 420V540z" fill="{d}"/><path d="M560 -20 L600 -20 L768 278V340z" fill="{d}"/>')


def stroud():
    s = Scene(); pose = T(0, 1.6, 0) @ Ry(31) @ Rx(-9) @ Rz(2)
    f = dict(skull_w=1.0, jaw_w=.97, jaw_r=1.05, chin_w=1.12, chin_r=1.12, chin_z=.3, cleft=.6, cheek=1.08, flesh=.92, hollow=.0, jowl=.35, brow=1.05, brow_y=.05,
             open=.82, lower=.70, hood=.40, bag=.6, crow=.55, gaze=(-.24, -.06), tilt=.02, eye_r=1.22, lash=.11,
             nose_w=.98, nose_l=.45, bump=1.0, tip=.98, tip_y=-.1, nose_z=.45, bridge=1.0, ala=1.0,
             mouth_w=1.0, upper=.5, lower_lip=.85, smile=.15, smirk=.1, nasolabial=.35, furrow=0, frown=.2,
             ear=1.05, neck=1.02, tendon=1.2, apple=.7, brow_hair=.46, brow_arch=.35, brow_tilt=-.15)
    with s.pose(pose):
        head(s, **f); neck(s, base=(0, -20, -6), **f)
        with s.group(k=.1):                                                    # moustache, waxed for sport
            for x in (-1, 1): s.tube([(x * .25, -5.25, 10.0, .50), (x * 1.5, -5.55, 9.75, .85), (x * 2.9, -6.15, 8.75, .72), (x * 4.1, -6.1, 7.9, .44), (x * 5.0, -5.1, 7.5, .22), (x * 5.35, -4.2, 7.5, .03)], mat="hair", k=.2)
            s.disp(STRAND, .16, .35, 1.9, .8, seed=3, reach=1.5)
        with s.group(k=.1):                                                    # cropped sides
            s.ell(0, 4.3, -1.8, 7.95, 7.8, 9.9, mat="hair2"); s.ell(0, -2, 10.0, 7.2, 10.0, 8.4, op=SUB, k=.3); s.half(0, -3.8, 0, op=SUB, k=.5, pitch=-14)
            for x in (-1, 1): s.ell(x * 8.0, -3.2, -.6, 2.2, 4.2, 2.9, op=SUB, k=.3); s.tube([(x * 7.3, 2.0, 2.8, .9), (x * 7.3, -2.8, 2.6, .8), (x * 6.9, -5.2, 3.2, .3)], k=.4, mat="hair2")
            s.disp(FBM, .18, 2.2, .7, 2.2, seed=5, reach=2)
        with s.pose(T(0, 6.6, -.6) @ Rx(-9)):                                  # peaked cap
            s.cone(0, .2, 0, 2.0, 8.5, 8.7, rnd=.3, squash=.86, mat="cap")
            s.ell(0, 4.6, -.6, 11.6, 3.3, 12.4, pitch=-7, k=1.2, mat="cloth2")
            s.torus(0, 2.35, 0, 8.75, .28, mat="trim"); s.torus(0, 4.9, -.6, 11.65, .22, pitch=-7, mat="trim")
            with s.group(k=.1):
                s.ell(0, -2.0, 7.6, 8.1, 3.4, 7.6, pitch=26, mat="peak"); s.ell(0, -2.75, 7.2, 8.1, 3.4, 7.6, pitch=26, op=SUB); s.cone(0, 0, 0, 6, 8.2, 8.2, squash=.86, op=SUB)
            s.tube([(-8.0, -1.2, 5.6, .30), (-4.6, -.9, 8.9, .34), (0, -.8, 10.4, .34), (4.6, -.9, 8.9, .34), (8.0, -1.2, 5.6, .30)], mat="strap")
            with s.pose(T(0, 2.4, 10.4) @ Rx(-8)):
                s.cone(0, .5, 0, .25, 2.7, 2.7, rnd=.1, pitch=90, mat="badge")
                for i in range(3): s.box(-1.1 + i * 1.1, .95, .35, .30, 1.2, .2, .08, mat="paper")
                s.box(0, -.85, .35, 1.6, .26, .2, .08, mat="paper")
    torso(s, w=1.06, y=3.4, mat="cloth", depth=1.05, yoke=True)
    drape(s, seed=73, y=3, amp=.75)
    with s.pose(T(0, -15.2, -2.4) @ Ry(12) @ Rx(10)):
        with s.group(k=.2): s.cone(0, 0, 0, 3.9, 8.8, 7.5, wall=.45, rnd=.3, mat="cloth3"); s.box(0, 0, 10, .25, 6, 5, .1, op=SUB)
        s.torus(0, 3.7, 0, 7.75, .24, mat="trim")
        for x in (-1, 1): s.box(x * 3.6, .2, 7.7, 1.5, 1.2, .3, .2, yaw=x * 25, mat="badge")
    for x in (-1, 1):                                                          # shoulder boards
        with s.pose(T(x * 14.6, -17.5, -3.0) @ Rz(x * -27) @ Rx(10)): s.box(0, 0, 0, 5.2, .55, 2.6, .4, mat="trim"); s.box(0, .35, 0, 4.6, .5, 1.9, .3, mat="cloth3")
    s.tube([(2.0, -22, 8.6, .4), (2.6, -30, 11.2, .4), (2.6, -46, 11.4, .4)], k=.5, mat="cloth")
    for yy in (-25, -31, -37): s.ell(4.8, yy, 10.6, .85, .85, .6, mat="button")
    # field glasses on their strap, one gloved hand over them
    s.tube([(-8.6, -17.6, 2.6, .5), (-8.2, -24, 9.6, .5), (-6.4, -29.5, 13.4, .5)], mat="strap"); s.tube([(8.6, -17.6, 2.6, .5), (6.4, -24, 9.8, .5), (2.2, -29.5, 13.4, .5)], mat="strap")
    with s.pose(T(-2.2, -33.2, 14.6) @ Rz(-6) @ Ry(-8)):
        for x in (-1, 1): s.cone(x * 3.3, -1.2, 0, 4.6, 3.0, 2.3, rnd=.4, mat="prop"); s.cone(x * 3.3, 4.2, 0, 1.0, 1.75, 2.0, rnd=.3, mat="prop"); s.torus(x * 3.3, 2.6, 0, 2.45, .22, mat="trim"); s.torus(x * 3.3, -5.4, 0, 3.05, .25, mat="trim")
        s.box(0, .6, 0, 2.2, 1.2, 1.0, .5, mat="prop")
    hand(s, T(-9.4, -36.0, 18.4) @ Rz(-68) @ Ry(8) @ Rx(6), curls=((22, 38, 30), (20, 36, 30), (22, 36, 28), (26, 38, 28)), thumb=((-3.2, -1.2, -.6, 1.3), (-5.2, 1.6, -1.2, 1.15), (-5.3, 4.4, -1.8, 1.0)), cuff=False)
    s.tube([(-13.2, -37.4, 18.0, 2.7), (-17.4, -39.2, 16.6, 3.2)], k=.4, mat="glove"); s.torus(-17.8, -39.4, 16.5, 3.5, .55, roll=68, mat="trim"); s.tube([(-18.5, -39.8, 16, 3.5), (-30, -46, 9, 5.0)], mat="cloth")
    R = face_ramps(S(0, 0, .10), S(0, 0, .52), S(.22, 0, 1), lims=(.12, .34, .76), lip=[(.15, S(1)), (.5, S(.3, 0, 1)), (9, S(0, 0, .85))])
    R.update({"hair": [(.22, S(1)), (.46, S(.66, 0, .2)), (9, S(.22))], "hair2": [(.25, S(1)), (.55, S(.62, 0, .3)), (9, S(.25, 0, .1))], "cap": [(.16, S(1)), (.36, S(.6, 1)), (9, S(0, 1))], "peak": [(.55, S(1)), (.80, S(.75, .6)), (9, S(0, .2))],
              "trim": [(.2, S(1)), (9, S(0, 1))], "strap": [(.4, S(1)), (9, S(.6, 0, .6))], "paper": [(.12, S(.5, .3)), (9, S())], "badge": [(.2, S(1)), (9, S(0, 0, 1))], "button": [(.25, S(1)), (9, S(0, 0, 1))],
              "cloth": [(.14, S(1)), (.34, S(.50, .60)), (.60, S(0, .26)), (9, S())], "cloth2": [(.14, S(1)), (.34, S(.50, .60)), (.58, S(0, .26)), (9, S())], "cloth3": [(.15, S(1)), (.34, S(.6, 1)), (.82, S(0, 1)), (9, S(0, .6))],
              "prop": [(.34, S(1)), (.66, S(.82, .5)), (9, S(.2, .4))], "glove": [(.15, S(1)), (.36, S(.46, .3)), (.6, S(.1, .1)), (9, S())]})
    return dict(scene=s, cam=(-1.6, -8.5, 150), ppu=16.5, light=(-.66, .30, .66), soft_mats={"hair": (.55, .35)}, inks=("ink", "cobalt", "rust"), ramps=R,
        rims={"skin": ((.96, .1, -.2), .60, S(0, .3, 1)), "cloth": ((.95, .25, -.2), .58, S(.1, 1))}, fine=FINE, pose=pose,
        back=BEAMS, vars=dict(b=S(0, 1), w=S(), d=S(.5, 1), l=S(0, .45), k=S(1), r=S(0, 0, 1)))


# Stroud's backdrop: searchlights over the flats, the Foreclosure hull-down on the skyline
BEAMS = ('<rect width="768" height="960" fill="{b}"/><path d="M690 560 L250 -40 H470z" fill="{l}"/><path d="M690 560 L690 -40 H860 V300z" fill="{l}"/>'
    '<path d="M-20 560 H800 V980 H-20z" fill="{d}"/><path d="M548 560v-18h26v-22h60l8-26h44v-30h12v30h26l10 26h60v40z" fill="{k}"/><path d="M574 528l-92-9v-8l94 5z" fill="{k}"/><circle cx="691" cy="476" r="7" fill="{w}"/>')


def dispatch():
    s = Scene(); pose = T(1.0, 0, 0) @ Ry(8) @ Rx(6) @ Rz(5)
    f = dict(skull_w=.98, jaw_w=.9, open=.80, lower=.62, hood=.7, bag=.9, gaze=(-.10, .05), tilt=.0, eye_r=1.28, brow=.8, brow_y=.3, nose_w=1.1, ear=1.0, neck=.9, brow_hair=.40, brow_arch=.9, brow_tilt=.35, furrow=.9, lash=.12, apple=0)
    with s.pose(pose):
        head(s, **f); neck(s, base=(0, -20, -4), **f)
        with s.group(k=.1):                                                    # dark curls squashed by the headset
            s.ell(0, 5.8, -1.7, 8.8, 8.6, 10.2, mat="hair"); s.ell(0, -1.4, 10.4, 7.0, 8.6, 8.4, op=SUB, k=.3); s.half(0, -4.0, 0, op=SUB, k=.5, pitch=-14)
            rng = random.Random(3)
            for i in range(110):
                a = rng.uniform(-1.5, 1.5); e = rng.uniform(.1, 1.5); x = math.sin(a) * math.cos(e) * 8.6; y = 5.6 + math.sin(e) * 8.2; z = -1.6 + math.cos(a) * math.cos(e) * 9.6
                if y > 7.0 or z < 3: s.ell(x, y, z, *[rng.uniform(.95, 1.6) for _ in range(3)], k=.22, mat="hair")
            s.disp(STRAND, .25, .7, .5, .7, seed=9, reach=2)
        s.tube([(-8.9, -.4, -1.2, .75), (-10.0, 5.2, -.9, .62), (-7.6, 12.2, -.4, .62), (0, 15.4, 0, .62), (7.6, 12.2, -.4, .62), (10.0, 5.2, -.9, .62), (8.9, -.4, -1.2, .75)], mat="metal")
        for x in (-1, 1): s.cone(x * 9.0, -.8, -.8, 1.1, 3.3, 3.3, rnd=.6, roll=90, mat="strap"); s.cone(x * 10.4, -.8, -.8, .5, 2.4, 2.1, rnd=.3, roll=x * -90, mat="prop"); s.torus(x * 10.8, -.8, -.8, 1.5, .2, roll=90, mat="metal")
        s.tube([(-10.4, -2.0, .4, .3), (-11.2, -6.0, 5.5, .3), (-9.6, -8.6, 11, .3)], mat="metal"); s.ell(-8.8, -8.9, 12.4, 1.5, 1.1, 1.3, mat="strap")
    torso(s, w=.92, y=2.6, mat="cloth", yoke=True); drape(s, seed=81, y=2.6, amp=.8)
    collar(s, y=-17.4, z=-2.0, r_top=6.3, r_bot=9.6, h=2.4, gap=40, mat="cloth2")
    # the form, held up in both hands
    P = T(1.0, -13.6, 17.0) @ Rz(-4) @ Rx(-9) @ Ry(3)
    with s.pose(P):
        s.box(0, 0, 0, 12.2, 9.6, .16, .1, mat="paper"); s.box(.7, -.5, -.5, 12.2, 9.6, .14, .1, roll=-2.5, mat="paper"); s.box(-.5, -.8, -1.0, 12.2, 9.6, .14, .1, roll=2, mat="paper")
    for x in (-1, 1):
        with s.pose(P @ T(x * 12.3, -2.6, .2) @ Rz(x * 10)), s.group(k=.0):
            s.ell(x * 1.7, -2.4, -.7, 2.3, 3.3, 1.7, mat="scar")               # heel of the hand, fingers out of sight behind the form
            s.tube([(x * 1.9, -2.2, .2, 1.45), (x * .5, .2, .95, 1.22), (x * -1.3, 1.5, 1.05, 1.08), (x * -2.5, 1.95, .85, .86)], k=.6, mat="scar"); s.ell(x * -2.15, 2.05, 1.62, .72, .52, .3, roll=x * -16, mat="teeth")
            s.tube([(x * 1.6, 1.2, -1.2, 1.0), (x * 1.9, -1.2, -1.2, 1.3)], k=.6, mat="scar")
            s.tube([(x * 2.0, -4.2, -1.2, 2.2), (x * 3.4, -8.4, -2.6, 2.3), (x * 5.6, -14, -5, 2.7)], k=1.2, mat="scar"); s.cone(x * 4.5, -10.8, -3.6, 2.0, 3.5, 3.1, rnd=.4, roll=x * 22, pitch=14, mat="cloth2"); s.tube([(x * 5.2, -13, -4.4, 3.3), (x * 9, -24, -9, 4.6)], mat="cloth")
    R = face_ramps(S(0, 0, .22), S(0, .30, .62), S(.38, .55, .7), lims=(.13, .34, .74), lip=[(9, S(1))])
    R.update({"scar": R["skin"], "teeth": [(.2, S(1)), (9, S())], "hair": [(.46, S(1)), (.70, S(.55, 1)), (9, S(0, .62))], "metal": [(.2, S(1)), (.4, S(.4, .4)), (9, S())], "strap": [(.3, S(1)), (.6, S(.75, 1)), (9, S(0, .9))], "prop": [(.22, S(1)), (.5, S(.4, 1)), (9, S(0, 1))],
              "paper": [(.12, S(.85, .5)), (.34, S(.18, .5)), (9, S())], "cloth": [(.15, S(1)), (.34, S(.55, .9)), (.66, S(0, .55)), (9, S(0, .22))], "cloth2": [(.15, S(1)), (.36, S(.45, .7)), (9, S())]})
    return dict(scene=s, cam=(0, -7.0, 150), ppu=16.8, light=(-.58, .44, .68), inks=("ink", "cobalt", "brass"), ramps=R, soft_mats={"hair": (.5, .2)}, fine=FINE, pose=pose, rims={"cloth": ((.95, .2, -.2), .6, S(.2, 1)), "skin": ((.95, .1, -.2), .62, S(0, 1)), "hair": ((.95, .2, -.2), .72, S(0, 1))},
        layers={"FIG": None, "HANDS": ["scar", "teeth"]}, svg=DESK + "{FIG}" + FORM + "{HANDS}" + STACKS,
        vars=dict(b=S(1), l=S(0, 0, 1), m=S(0, 0, .45), c=S(0, 1), s=S(.62, 1), w=S(), k=S(1), g=S(0, .30), h=S(0, .62)))


def _desk():
    """Dispatch's backdrop: pigeonholes to the ceiling and one lamp."""
    rng = random.Random(6); o = ['<rect width="768" height="960" fill="{b}"/>']
    for j in range(7):
        for i in range(6):
            x, y = 12 + i * 128, -30 + j * 96; o.append(f'<rect x="{x}" y="{y}" width="112" height="82" fill="{{s}}"/>')
            k = rng.random(); yb = y + 82
            if k < .42:
                for q in range(rng.randint(2, 5)): h = 11; o.append(f'<rect x="{x + 8 + rng.randint(0, 10)}" y="{yb - (q + 1) * h}" width="{rng.randint(74, 92)}" height="{h - 3}" fill="{{{rng.choice("ggh")}}}"/>')
            elif k < .78:
                for q in range(rng.randint(2, 4)): o.append(f'<circle cx="{x + 24 + q * 27}" cy="{yb - 14}" r="13" fill="{{g}}"/><circle cx="{x + 24 + q * 27}" cy="{yb - 14}" r="5" fill="{{k}}"/>')
    o.append('<path d="M118 96 L206 60 L660 980 L-140 980z" fill="{l}"/>')
    o.append('<path d="M-20 -30 L92 22" stroke="{k}" stroke-width="22"/><path d="M-20 -30 L92 22" stroke="{w}" stroke-width="10"/><path d="M62 92 C64 34 120 -4 176 12 L236 62 L84 128z" fill="{c}" stroke="{k}" stroke-width="6" stroke-linejoin="round"/><path d="M84 128 L236 62 l-6 -8 L78 118z" fill="{w}"/><path d="M84 66 C92 44 112 30 134 26" stroke="{g}" stroke-width="9" fill="none" stroke-linecap="round"/>')
    return "".join(o)


def _form():
    """Form 7-C. Coordinates are the sheet's own; the group sits it on the modelled paper."""
    o = ['<g transform="translate(403 609) rotate(4) skewX(-1)">', '<path d="M-212 -160H212V-112H-212z" fill="{k}"/><text x="-200" y="-123" font-family="Shoulders" font-size="38" fill="{w}" textLength="242">FORM 7-C (REV. 41)</text><text x="200" y="-128" text-anchor="end" font-family="Cond" font-size="22" fill="{w}">IN TRIPLICATE</text>',
         '<text x="-208" y="-74" font-family="Shoulders" font-size="33" fill="{c}" textLength="412" lengthAdjust="spacingAndGlyphs">NOTICE OF FINE DURING DISCHARGE OF FIRE</text>']
    rng = random.Random(4)
    for i, y in enumerate((-48, -20, 8)):
        o.append(f'<path d="M-208 {y}h26v20h-26z" fill="none" stroke="{{k}}" stroke-width="3"/><path d="M-170 {y + 18}H200" stroke="{{k}}" stroke-width="2.5"/>')
        x = -166
        while x < 120: L = rng.randint(18, 66); o.append(f'<path d="M{x} {y + 8}h{L}" stroke="{{k}}" stroke-width="6"/>'); x += L + 9
    o.append('<path d="M-204 -38l7 8 15-20M-204 18l7 8 15-20" fill="none" stroke="{c}" stroke-width="6"/>')
    o.append('<path d="M-206 44H-34V122H-206z" fill="none" stroke="{k}" stroke-width="3"/><path d="M-206 70H-34M-150 44V122M-92 44V122" stroke="{k}" stroke-width="2"/>')
    o.append('<g transform="translate(86 78) rotate(-13)"><rect x="-104" y="-36" width="208" height="72" rx="8" fill="none" stroke="{c}" stroke-width="8"/><text x="0" y="22" text-anchor="middle" font-family="Shoulders" font-size="62" fill="{c}" textLength="180" lengthAdjust="spacingAndGlyphs">OVERDUE</text></g></g>')
    return "".join(o)


def _stacks():
    rng = random.Random(21); o = []
    for x0, w, top, n in ((-40, 196, 742, 26), (618, 190, 690, 32)):
        for i in range(n, -1, -1):
            y = top + i * 9.4; dx = rng.uniform(-9, 9)
            o.append(f'<path d="M{x0 + dx:.0f} {y:.1f}h{w + rng.uniform(-8, 8):.0f}l3 9h{-w}z" fill="{{{"w" if rng.random() < .72 else rng.choice("gl")}}}" stroke="{{k}}" stroke-width="1.6"/>')
        o.append(f'<path d="M{x0} {top}l34 -20h{w - 20}l-14 20z" fill="{{w}}" stroke="{{k}}" stroke-width="2"/>')
    o.append('<path d="M664 672h92l10 18H654z" fill="{k}"/><path d="M690 672c0-20 8-24 8-44 0-8-8-12-8-24 0-16 40-16 40 0 0 12-8 16-8 24 0 20 8 24 8 44z" fill="{c}" stroke="{k}" stroke-width="3"/>')
    return "".join(o)


DESK, FORM, STACKS = _desk(), _form(), _stacks()


# ---------------------------------------------------------------- the Marshal is a flag, not a face
PENNANT = '''<rect width="2400" height="1500" fill="#f00"/><rect y="520" width="2400" height="460" fill="#0f0"/><rect y="470" width="2400" height="26" fill="#0f0"/><rect y="1004" width="2400" height="26" fill="#0f0"/>
<circle cx="760" cy="750" r="470" fill="#00f"/><circle cx="760" cy="750" r="430" fill="#0f0"/>
<clipPath id="d"><circle cx="760" cy="750" r="446"/></clipPath><g clip-path="url(#d)"><g transform="translate(760 750) rotate(-24)"><path d="M-412 -14C-412 -62 -350 -76 -280 -66C-190 -56 -140 -78 -92 -92H92C140 -78 190 -56 280 -62C350 -76 412 -62 412 -14C412 34 350 54 280 46C190 38 140 62 92 78H-92C-140 62 -190 38 -280 44C-350 54 -412 34 -412 -14z" fill="#00f"/>
<g fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="M-190 -470C-120 -250 10 -150 110 -118C210 -90 246 -40 226 6C204 58 130 50 60 14L-70 -56C-140 -94 -210 -90 -232 -34C-250 20 -200 66 -120 58C-20 46 60 -30 130 -84" stroke="#00f" stroke-width="112"/><path d="M-190 -470C-120 -250 10 -150 110 -118C210 -90 246 -40 226 6C204 58 130 50 60 14L-70 -56C-140 -94 -210 -90 -232 -34C-250 20 -200 66 -120 58C-20 46 60 -30 130 -84" stroke="#f00" stroke-width="66"/>
<path d="M-74 -58L64 16" stroke="#00f" stroke-width="112"/><path d="M-110 -78L100 36" stroke="#f00" stroke-width="66"/><path d="M-100 70C-110 160 -70 250 -60 470" stroke="#00f" stroke-width="112"/><path d="M-112 58C-108 160 -70 250 -60 470" stroke="#f00" stroke-width="66"/></g></g></g>'''


def _pennant_field(w, h, scale):
    """The Halyard pennant as a cloth surface: sampled, lit and handed to the same knife as the faces."""
    import printkit as pk
    from PIL import Image
    f = os.path.join(WORK, "pennant_tex.png"); tex = pk.chrome_svg(f'<svg xmlns="http://www.w3.org/2000/svg" width="2400" height="1500" viewBox="0 0 2400 1500">{PENNANT}</svg>', 2400, 1500, f)
    nu, nv = 2600, 1700; u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(-.5, .5, nv))
    Hh = 360 - 120 * u; ph = 2 * np.pi * 1.22 * (u - .10 * v - .30)
    amp = 54 * np.minimum(1, u * 2.6) * (1 + .25 * v)
    x = 196 + 520 * u - 10 * np.sin(2 * ph) * u; y = 300 + v * Hh + 26 * np.sin(ph * .92 + .6) * np.minimum(1, u * 1.6) + 46 * u ** 1.5 + 10 * np.sin(2 * np.pi * u * 4 + v * 5) * .25
    z = amp * np.sin(ph) + 9 * np.sin(2 * np.pi * (3.1 * u + 1.1 * v)) * u
    keep = u < 1 - .30 * np.clip(1 - np.abs(v) / .5, 0, 1)                      # swallowtail
    P = np.stack([x, -y, z], -1); du = np.gradient(P, axis=1); dv = np.gradient(P, axis=0); n = np.cross(dv, du); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9; n *= np.sign(n[..., 2:3] + 1e-9)
    tx = tex[np.clip(((v + .5) * 1499).astype(int), 0, 1499), np.clip((u * 2399).astype(int), 0, 2399)]
    m = np.where(tx[..., 0] > .5, MATS["cloth"], np.where(tx[..., 1] > .5, MATS["cloth2"], MATS["line"]))
    xi, yi = (x * scale).astype(int), (y * scale).astype(int); ok = keep & (xi >= 0) & (xi < w) & (yi >= 0) & (yi < h)
    o = np.argsort(z[ok]); xi, yi = xi[ok][o], yi[ok][o]
    mat = np.zeros((h, w), int); pos = np.zeros((h, w, 3), np.float32); nn = np.zeros((h, w, 3), np.float32)
    mat[yi, xi] = m[ok][o]; pos[yi, xi] = (P[ok][o] * .06); nn[yi, xi] = n[ok][o]
    return dict(mat=mat, pos=pos, n=nn, sh=np.ones((h, w), np.float32), ao=np.clip(1 + pos[..., 2] / 12, .35, 1).astype(np.float32))


def marshal():
    ramps = {"cloth": [(.17, S(1)), (.42, S(.46, 1)), (.88, S(0, 1)), (9, S(0, .62))], "cloth2": [(.17, S(1)), (.40, S(.40, .2)), (.60, S(0, .14)), (9, S())], "line": [(9, S(1))]}
    rope = "M150 -20V150M176 -20C186 80 168 150 190 196"
    back = ('<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t}"/><stop offset=".72" stop-color="{u}"/></linearGradient></defs><rect width="768" height="960" fill="url(#sky)"/>'
        '<circle cx="470" cy="690" r="176" fill="{br}"/>'
        + "".join(f'<path d="M{x} {y}q{s*.5:.0f} {-s*.5:.0f} {s} {s*.08:.0f}q{s*.45:.0f} {-s*.62:.0f} {s*1.05:.0f} {-s*.12:.0f}q{-s*.6:.0f} {-s*.1:.0f} {-s*1.0:.0f} {s*.42:.0f}q{-s*.5:.0f} {-s*.42:.0f} {-s*1.05:.0f} {-s*.30:.0f}z" fill="{{k}}"/>' for x, y, s in ((560, 590, 34), (628, 560, 24), (520, 548, 18))))
    front = ('<path d="M138 -20h30V980h-30z" fill="{w}" stroke="{k}" stroke-width="5"/><path d="M156 -20h12V980h-12z" fill="{k}"/><path d="M200 120C206 260 196 420 204 490 C212 620 182 720 190 980" fill="none" stroke="{k}" stroke-width="11"/><path d="M200 120C206 260 196 420 204 490 C212 620 182 720 190 980" fill="none" stroke="{w}" stroke-width="5"/>'
        '<path d="M130 104h84v20h-84zM130 476h84v20h-84z" fill="{k}"/><circle cx="203" cy="114" r="15" fill="{r}" stroke="{k}" stroke-width="5"/><circle cx="203" cy="486" r="15" fill="{r}" stroke="{k}" stroke-width="5"/>'
        # the Constancy's bridge, seen from the flats
        '<path d="M-20 980V836h92v-46h196v26h60v-64h96v64h22v-104h22v104h74v30h246v134z" fill="{k}"/><path d="M96 808h24v14H96zM132 808h24v14h-24zM168 808h24v14h-24zM204 808h24v14h-24z" fill="{w}"/><path d="M328 772h96v10h-96z" fill="{r}"/>'
        '<text x="560" y="890" font-family="Shoulders" font-size="33" letter-spacing="4" fill="{w}">CONSTANCY</text><path d="M-20 900h808" stroke="{w}" stroke-width="5"/><path d="M-20 918h808" stroke="{r}" stroke-width="9"/><path d="M540 846v-96M540 752l150 92M540 768l-104 -30" stroke="{k}" stroke-width="5" fill="none"/>')
    return dict(field=_pennant_field, light=(-.55, .42, .55), amb=.12, ramps=ramps, inks=("ink", "rust", "tide"), pose=np.eye(4), lift0=[], line_w=1.8, jump=2.0, smooth=4.0, back=back, front=front,
        vars=dict(t=S(0, 0, .95), u=S(0, 0, .0), w=S(), k=S(1), r=S(0, 1), br=S(0, .5)))


CAST = dict(marshal=marshal, oda=oda, jory=jory, brakka=brakka, ilse=ilse, nan=nan, lyle=lyle, stroud=stroud, dispatch=dispatch)
