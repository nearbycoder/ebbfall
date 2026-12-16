"""Sound effects. Every sound is layered from the same toolkit as the score, so guns, hulls and bells share one world.

build: uv run --with numpy --with scipy --with soundfile --with matplotlib python build_sfx.py
"""
import zlib

import numpy as np

import instruments as I
from dsp import *

#                45   90  180  360  720 1.4k 2.9k 5.8k 11k
FLAT = np.array([0.0, 0, 0, 0, 0, 0, 0, 0, 0])


def outdoors(rt=1.1, seed=5, bright=.7):
    """Open basin: a couple of late slaps off distant hulls and a dark diffuse tail. Mono."""
    rng = np.random.default_rng(seed)
    n = secs(rt * 1.3)
    x = sweep_noise(n, rng, [-6, -2, 0, 0, -2, -5, -10, -17, -28], [rt * r for r in (1.2, 1.3, 1.2, 1, .8, .6, .4 * bright, .25 * bright, .12)], attack=.03)
    x /= np.sqrt(np.sum(x ** 2))
    for t, g in ((.071, .22), (.118, .16), (.213, .12)):
        x[secs(t)] += g
    return x


_OUT = {}


def space(x, wet_db=-12, rt=1.1):
    """Add the outdoors to a dry mono sound."""
    if rt not in _OUT:
        _OUT[rt] = outdoors(rt)
    ir = _OUT[rt]
    x = fade(x, 0, min(.16, len(x) / SR * .3))          # nothing dry is ever cut off square
    w = conv(np.concatenate([x, np.zeros(len(ir))]), ir)[:len(x) + len(ir)]
    w = filt(w, ('hp', 90, .7))
    # wet_db is tail loudness against the dry sound, whatever its spectrum, so a low gun does not drown in its own echo
    w *= np.sqrt(np.sum(x ** 2) / (np.sum(w ** 2) + 1e-12))
    y = np.zeros(len(x) + len(ir))
    y[:len(x)] = x
    return y + w * db(wet_db)


def punch(x, amount=1.4, ms=22):
    """Transient first, weight after."""
    return x * (1 + amount * np.exp(-tt(len(x)) * 1000 / ms))


def boom(n, rng, f0, f1, drop, t60, click=0.0):
    """Pressure wave: a sine falling from f0 to f1."""
    t = tt(n)
    f = f1 + (f0 - f1) * np.exp(-t / drop)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * decay(n, t60)
    a = max(2, secs(.0015))
    x[:a] *= np.linspace(0, 1, a)
    return x


def crack(n, rng, ms=6.0, hp=1400):
    t = tt(n)
    return filt(noise(n, rng), ('hp', hp, .7)) * np.exp(-t * 1000 / ms) * .5


def debris(n, rng, count, start, span, kind='dirt', level=.2):
    """Bits landing: dirt is soft low patter, metal is small plates, shard is broken ceramic."""
    x = np.zeros(n)
    for _ in range(count):
        k = secs(start + span * rng.random() ** 1.5)
        if kind == 'dirt':
            m = secs(rng.uniform(.012, .04))
            s = filt(noise(m, rng), ('bp', rng.uniform(250, 1600), 1.2)) * np.exp(-tt(m) / rng.uniform(.004, .012))
        elif kind == 'metal':
            m = secs(rng.uniform(.06, .22))
            f = rng.uniform(500, 2600)
            s = modal(m, f * np.array([1, 1.63, 2.41, 3.3]), [1, .7, .4, .2], [.16, .11, .07, .04], rng) * .7
        else:
            m = secs(rng.uniform(.02, .07))
            f = rng.uniform(2200, 5200)
            s = modal(m, f * np.array([1, 1.47, 2.13]), [1, .6, .3], [.05, .035, .02], rng) * .6
        if k + m < n:
            x[k:k + m] += s * rng.uniform(.25, 1) * (1 - .6 * (k / SR - start) / span)
    return x * level


def shot(rng, dur, body_db, body_t, thump=None, crack_ms=5, crack_g=.6, drive=3.0, wet=-13, rt=1.1, mech=None):
    n = secs(dur)
    x = sweep_noise(n, rng, body_db, body_t) * .35
    if thump:
        x += boom(n, rng, *thump[:4]) * thump[4]
    x += crack(n, rng, crack_ms) * crack_g
    if mech:
        f, g, at = mech
        m = modal(n, f * np.array([1, 1.71, 2.6, 3.9]) * rng.uniform(.96, 1.04), [1, .7, .5, .25], [.07, .05, .035, .02], rng) * g
        k = secs(at)
        x[k:] += m[:n - k]
    x = filt(x, ('ls', 130, .7, -5), ('hs', 1100, .6, 7))
    x = punch(saturate(x / np.max(np.abs(x)), drive))
    return space(x, wet, rt)


# ---------------------------------------------------------------- weapons
def fire_autocannon(r, v):
    p = r.uniform(.94, 1.06)
    return shot(r, .20, [-8, 0, 2, 2, 1, 0, -3, -8, -16], [.10, .12, .11, .09, .07, .06, .045, .03, .02], (210 * p, 74, .014, .12, .9), 4, .7, 3.4, -17, .7, (880, .22, .035))


def fire_mg(r, v):
    p = r.uniform(.93, 1.07)
    return shot(r, .13, [-20, -8, -1, 1, 2, 1, -1, -5, -13], [.06, .07, .06, .05, .045, .04, .03, .022, .015], (260 * p, 120, .009, .06, .55), 3, .8, 3.0, -19, .55, (1240, .16, .026))


def fire_cannon(r, v):
    p = r.uniform(.94, 1.05)
    x = shot(r, .9, [2, 5, 4, 2, 0, -2, -5, -9, -16], [.75, .7, .5, .34, .24, .17, .11, .07, .04], (165 * p, 41, .045, .62, 1.5), 9, 1.0, 4.2, -9, 1.6)
    clank = modal(secs(.35), 340 * np.array([1, 1.6, 2.3, 3.2, 4.4]), [.8, .6, .5, .3, .2], [.2, .16, .12, .08, .05], r) * .09
    k = secs(.26)
    x[k:k + len(clank)] += clank
    return x


def fire_cannon_light(r, v):
    p = r.uniform(.94, 1.06)
    return shot(r, .55, [-3, 3, 4, 3, 1, -1, -4, -8, -15], [.4, .42, .34, .24, .17, .12, .08, .05, .03], (220 * p, 58, .028, .34, 1.2), 7, .9, 3.8, -11, 1.2)


def fire_rocket(r, v):
    n = secs(.75)
    t = tt(n)
    hiss = sweep_noise(n, r, [-14, -7, -2, 1, 2, 2, 0, -4, -11], [.5, .55, .6, .62, .6, .55, .48, .4, .3], .006)
    f = 900 * np.exp(-t / .22) + 260
    tone = filt(noise(n, r), ('bp', 700, 1.2)) * np.exp(-t / .16)
    whoosh = np.sin(2 * np.pi * np.cumsum(f + 30 * noise(n, r) * 0) / SR) * np.exp(-t / .1) * .10
    x = hiss * .25 * np.clip(t / .02, 0, 1) + tone * .35 + whoosh + boom(n, r, 190, 66, .03, .18) * .8 + crack(n, r, 5) * .5
    return space(punch(saturate(filt(x, ('hs', 1500, .6, 4)) / np.max(np.abs(x)), 2.6), .9, 25), -12, 1.1)


def fire_missile(r, v):
    n = secs(1.25)
    t = tt(n)
    e = np.clip(t / .07, 0, 1) * np.exp(-t / .5)
    b = sweep_noise(n, r, [-8, -2, 1, 2, 1, 0, -2, -6, -13], [1.1, 1.2, 1.1, 1.0, .9, .8, .65, .5, .4], .04) * .3 * np.clip(t / .07, 0, 1)
    flut = 1 + .25 * np.sin(2 * np.pi * 31 * t) * np.exp(-t / .3)
    pop = np.zeros(n)
    k = secs(.05)
    pop[k:] = boom(n - k, r, 150, 52, .05, .3)
    latch = modal(n, np.array([720, 1180, 1960, 3050]) * r.uniform(.97, 1.03), [.5, .4, .3, .15], [.05, .04, .03, .02], r) * .35
    x = b * flut + pop * .9 + latch + filt(noise(n, r), ('bp', 1500, 1)) * e * .12
    return space(punch(saturate(filt(x, ('ls', 120, .7, -4), ('hs', 900, .6, 6)) / np.max(np.abs(x)), 2.4), .6, 30), -10, 1.4)


def fire_flak(r, v):
    p = r.uniform(.94, 1.06)
    a = shot(r, .28, [-8, 0, 3, 4, 2, 0, -3, -8, -15], [.2, .22, .2, .16, .12, .09, .06, .04, .02], (240 * p, 88, .016, .16, 1.0), 4, .8, 3.4, -14, .9, (640, .3, .05))
    return a


def fire_mortar(r, v):
    """Hollow tube thump, then the air closing behind the round."""
    n = secs(.95)
    t = tt(n)
    tube = modal(n, 92 * np.array([1, 3.02, 5.05, 7.1]) * r.uniform(.96, 1.04), [1, .5, .26, .12], [.42, .22, .14, .08], None) * .9
    air = filt(noise(n, r), ('bp', 420, 1.1)) * np.exp(-t / .07) * .55
    suck = filt(noise(n, r), ('bp', 1500, .8)) * np.clip((t - .05) / .12, 0, 1) * np.exp(-np.clip(t - .17, 0, None) / .09) * .12
    x = tube + air + suck + boom(n, r, 130, 45, .05, .5) * 1.1 + crack(n, r, 4, 900) * .35
    return space(punch(saturate(filt(x, ('ls', 110, .7, -4), ('hs', 800, .6, 6)) / np.max(np.abs(x)), 2.8), 1.0, 30), -9, 1.5)


def fire_arc(r, v):
    """Welder bite: mains buzz chopped by irregular sparks."""
    n = secs(.26)
    t = tt(n)
    f0 = 100 * r.uniform(.97, 1.03)
    buzz = harmonic(np.full(n, f0), np.arange(1, 60) ** -.35 * formant(np.arange(1, 60) * f0, [(900, 700, 1), (2600, 1200, .9), (4300, 1600, .4)], .1), np.ones(n), None, r.random())
    gate = np.repeat(r.random(int(n / 90) + 1) > .35, 90)[:n].astype(float)
    gate = signal.lfilter([.04], [1, -.96], gate)
    sparks = np.zeros(n)
    for _ in range(14):
        k = r.integers(0, n - 400)
        sparks[k:k + 300] += filt(noise(300, r), ('hp', 2200, .7)) * np.exp(-np.arange(300) / 40) * r.uniform(.2, 1)
    x = (buzz / np.max(np.abs(buzz)) * .5 * gate + sparks * .35) * np.exp(-t / .12) * np.clip(t / .003, 0, 1)
    x = filt(x, ('lp', 7800, .7), ('peak', 3300, 1, -3))
    return space(saturate(x, 2.2), -20, .5)


def mine_drop(r, v):
    n = secs(.5)
    x = modal(n, 310 * np.array([1, 1.74, 2.51, 3.6, 5.1]) * r.uniform(.96, 1.04), [.8, .7, .5, .3, .15], [.16, .13, .1, .07, .04], r) * .5
    k = secs(.10)
    x[k:] += boom(n - k, r, 130, 62, .02, .16) * .9 + debris(n - k, r, 12, 0, .12, 'dirt', .35)
    return space(saturate(x, 1.6), -18, .6)


def bomb_drop(r, v):
    """Shackle release and a short falling breath."""
    n = secs(.62)
    t = tt(n)
    x = modal(n, np.array([820, 1390, 2210, 3400]) * r.uniform(.95, 1.05), [.6, .5, .3, .15], [.06, .05, .03, .02], r) * .8
    f = 1150 * np.exp(-t / .65) + 220
    fall = np.sin(2 * np.pi * np.cumsum(f * (1 + .006 * np.sin(2 * np.pi * 17 * t))) / SR) * np.clip((t - .05) / .12, 0, 1) * np.exp(-np.clip(t - .25, 0, None) / .13) * .16
    air = filt(noise(n, r), ('bp', 900, 1)) * np.clip((t - .05) / .2, 0, 1) * np.exp(-np.clip(t - .25, 0, None) / .12) * .16
    return space(x * .6 + fall + air, -17, .7)


def deck_gun_far(r, v):
    """The Constancy's gun from a mile off: no crack left, just weight and echo."""
    n = secs(1.6)
    b = sweep_noise(n, r, [4, 5, 2, -3, -10, -18, -30, -50, -99], [1.3, 1.1, .8, .5, .3, .2, .1, .05, .05], .012) * .4
    x = b + boom(n, r, 78 * r.uniform(.95, 1.05), 33, .11, 1.2) * 1.4
    y = space(saturate(x / np.max(np.abs(x)), 2.0), -4, 2.4)
    return filt(y, ('lp', 1500, .6))


# ---------------------------------------------------------------- explosions and impacts
def _blast(r, dur, lv, t60, th, th_g, drive, wet, rt, bits, second=0.0):
    n = secs(dur)
    x = sweep_noise(n, r, lv, t60, .0012) * .38
    x *= 1 + .35 * drift(n, r, 26, 1)           # turbulence, so the fireball boils instead of hissing
    x += boom(n, r, *th) * th_g + crack(n, r, 8) * .9
    if second:
        k = secs(second)
        y = sweep_noise(n - k, r, np.array(lv) - 4, np.array(t60) * .8, .01) * .3 + boom(n - k, r, th[0] * .7, th[1], th[2], th[3]) * th_g * .6
        x[k:] += y
    x = filt(x, ('ls', 120, .7, -5), ('hs', 900, .6, 8))
    x = punch(saturate(x / np.max(np.abs(x)), drive), 1.1, 35)
    for count, start, span, kind, g in bits:
        x += debris(n, r, count, start, span, kind, g)
    return space(x, wet, rt)


def explosion_small(r, v):
    p = r.uniform(.9, 1.1)
    return _blast(r, .75, [-2, 3, 4, 3, 1, -1, -4, -8, -15], [.5, .5, .42, .32, .24, .18, .12, .08, .05], (170 * p, 50, .035, .42), 1.1, 3.6, -12, 1.2, [(16, .06, .45, 'dirt', .16), (3, .1, .35, 'metal', .05)])


def explosion_medium(r, v):
    p = r.uniform(.92, 1.08)
    return _blast(r, 1.3, [2, 5, 4, 3, 1, -1, -4, -9, -16], [.95, .9, .75, .55, .4, .28, .19, .12, .07], (150 * p, 40, .055, .8), 1.3, 4.0, -9, 1.7, [(30, .08, .8, 'dirt', .15), (8, .14, .75, 'metal', .06)], .07 + .03 * v)


def explosion_large(r, v):
    p = r.uniform(.92, 1.08)
    return _blast(r, 2.2, [4, 6, 5, 3, 1, -2, -5, -10, -18], [1.8, 1.6, 1.2, .85, .6, .42, .28, .17, .1], (135 * p, 32, .085, 1.4), 1.5, 4.6, -7, 2.4, [(60, .1, 1.5, 'dirt', .13), (14, .2, 1.4, 'metal', .06)], .11 + .04 * v)


def explosion_boss(r, v):
    """A landship coming apart: three blasts, tearing plate, a long fall of steel."""
    n = secs(5.2)
    x = np.zeros(n + secs(4))
    for at, g in ((0, .75), (.42, .6), (1.15, 1.0), (1.32, .5)):
        y = explosion_large(np.random.default_rng(r.integers(1 << 30)), v) * g
        k = secs(at)
        m = min(len(y), len(x) - k)
        x[k:k + m] += y[:m]
    g = I.groan(31, 2.4, .9, r) * .5
    k = secs(1.5)
    x[k:k + len(g)] += g
    x[:n] += debris(n, r, 40, 1.2, 3.4, 'metal', .12)
    for at, m in ((2.1, 40), (2.9, 35), (3.6, 33)):
        h = I.hull_tom(m, .5, .8, r) * .5
        k = secs(at)
        x[k:k + len(h)] += h
    return saturate(filt(x / np.max(np.abs(x)), ('hs', 900, .6, 4)), 1.7)


def flak_puff(r, v):
    p = r.uniform(.9, 1.1)
    return _blast(r, .45, [-12, -2, 2, 3, 2, 0, -3, -7, -14], [.2, .24, .24, .2, .16, .12, .08, .05, .03], (210 * p, 92, .02, .16), .7, 3.0, -11, 1.0, [(6, .05, .2, 'shard', .06)])


def impact_metal(r, v):
    n = secs(.4)
    f = r.uniform(480, 760)
    x = modal(n, f * np.array([1, 1.59, 2.27, 2.93, 3.87, 5.2, 6.9]), [.8, .9, .7, .5, .35, .2, .1], np.array([.2, .17, .13, .1, .07, .05, .03]) * r.uniform(.8, 1.2), r, split=4)
    x = strike(x, .95, .5) * .5 + crack(n, r, 2.5) * .8 + boom(n, r, 190, 110, .01, .05) * .4
    return space(saturate(x, 2), -20, .5)


def impact_dirt(r, v):
    n = secs(.34)
    x = sweep_noise(n, r, [-16, -2, 2, 2, 0, -3, -8, -14, -24], [.1, .12, .12, .1, .08, .06, .04, .03, .02], .001) * .4
    return space(saturate(x + boom(n, r, 170, 80, .012, .07) * .6 + debris(n, r, 12, .02, .2, 'dirt', .4), 1.8), -22, .5)


def impact_ceramic(r, v):
    """Cordon armour: stoneware tick, then glaze flaking off."""
    n = secs(.45)
    f = r.uniform(1250, 1700)
    x = modal(n, f * np.array([1, 1.52, 2.24, 2.9, 3.7]), [1, .8, .5, .3, .15], [.085, .06, .045, .03, .02], r) * .6
    x += crack(n, r, 2.5, 2000) * .5 + boom(n, r, 260, 150, .008, .04) * .5 + debris(n, r, 14, .015, .28, 'shard', .28)
    return space(filt(saturate(x, 1.7), ('lp', 9000, .7)), -21, .5)


def impact_arc(r, v):
    x = fire_arc(r, v)
    n = len(x)
    ping = modal(n, np.array([1480, 2230, 3610]) * r.uniform(.93, 1.07), [.3, .22, .1], [.12, .08, .05], r)
    return x * .8 + ping * .5


def ricochet(r, v):
    n = secs(.62)
    t = tt(n)
    f = (r.uniform(1500, 2100)) * (1 + .9 * np.exp(-t / .16)) * (1 + .012 * np.sin(2 * np.pi * r.uniform(24, 38) * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    whine = (np.sin(ph) + .25 * np.sin(2.01 * ph)) * np.clip(t / .012, 0, 1) * np.exp(-t / .15) * .32
    air = filt(noise(n, r), ('bp', 2600, 2)) * np.exp(-t / .1) * .1
    x = whine + air + crack(n, r, 2) * .7 + modal(n, np.array([900, 1600, 2500]) * r.uniform(.9, 1.1), [.4, .3, .2], [.07, .05, .03], r) * .5
    return space(x, -13, 1.0)


def _drops(n, r, count, start, span, lo, hi, level):
    x = np.zeros(n)
    for _ in range(count):
        k = secs(start + span * r.random() ** 1.4)
        m = secs(r.uniform(.02, .07))
        f = np.exp(r.uniform(np.log(lo), np.log(hi)))
        t = tt(m)
        s = np.sin(2 * np.pi * f * (t + 3.0 * t * t * r.uniform(.5, 3))) * np.exp(-t / r.uniform(.006, .02)) * np.clip(t / .001, 0, 1)
        if k + m < n:
            x[k:k + m] += s * r.uniform(.2, 1)
    return x * level


def splash_small(r, v):
    n = secs(.6)
    t = tt(n)
    x = sweep_noise(n, r, [-30, -10, -3, 0, 1, 1, -1, -5, -12], [.1, .12, .16, .2, .24, .26, .22, .16, .1], .004) * .3 * (1 + .4 * drift(n, r, 40, 1))
    x += boom(n, r, 210, 95, .02, .09) * .5 + _drops(n, r, 34, .05, .42, 500, 2800, .22)
    return space(x, -18, .7)


def splash_large(r, v):
    n = secs(1.7)
    t = tt(n)
    x = sweep_noise(n, r, [-10, -1, 2, 3, 2, 1, -2, -6, -13], [.5, .6, .7, .75, .8, .8, .65, .45, .3], .006) * .3 * (1 + .4 * drift(n, r, 24, 1))
    fall = filt(noise(n, r), ('bp', 1900, .5)) * np.exp(-((t - .62) / .3) ** 2) * .22
    x += boom(n, r, 150, 46, .05, .4) * 1.0 + fall + _drops(n, r, 90, .12, 1.3, 350, 2600, .16)
    return space(saturate(x, 1.5), -13, 1.3)


def drown(r, v):
    """A rig going under: hull groan, air escaping, and then not much."""
    n = secs(2.6)
    t = tt(n)
    x = splash_large(r, v)[:n] * .6
    x = np.pad(x, (0, max(0, n - len(x))))
    x += _drops(n, r, 130, .2, 2.0, 90, 620, .34) * np.exp(-t / 1.3)
    hiss = filt(noise(n, r), ('bp', 2600, .6)) * np.clip((t - .25) / .2, 0, 1) * np.exp(-np.clip(t - .5, 0, None) / .4) * .10
    g = I.groan(40, 1.5, .8, r)[:n - secs(.3)] * .16
    x += hiss
    x[secs(.3):secs(.3) + len(g)] += g
    lp = filt(x, ('lp', 520, .7))
    w = np.clip((t - .5) / 1.2, 0, 1)
    return space(x * (1 - w) + lp * w * 1.3, -15, 1.0)


# ---------------------------------------------------------------- engines: exact loops
def _cyc(n, f):
    """Nearest frequency that completes a whole number of cycles in n samples."""
    return max(1, round(f * n / SR)) * SR / n


def _firing(n, r, rate, cyl, tone, rough=.12, burst=.010, uneven=.2):
    """Pulse train wrapped round the loop: every firing a little different, every cylinder consistently so."""
    k = int(round(rate * n / SR))
    k -= k % cyl
    x = np.zeros(n)
    g = 1 + uneven * r.uniform(-1, 1, cyl)
    off = .06 * r.uniform(-1, 1, cyl)
    m = min(n, secs(burst * 7))
    t = tt(m)
    for i in range(k):
        c = i % cyl
        s = np.zeros(m)
        for f, a, d in tone:
            s += np.sin(2 * np.pi * f * (1 + .01 * r.standard_normal()) * t) * np.exp(-t / d) * a
        s += filt(noise(m, r), ('lp', 2200, .7)) * np.exp(-t / (burst * .6)) * .35
        s[:20] *= np.linspace(0, 1, 20)
        at = int((i + off[c]) * n / k + r.normal(0, rough * .001 * SR)) % n
        idx = (at + np.arange(m)) % n
        np.add.at(x, idx, s * g[c] * (1 + rough * r.standard_normal()))
    return x / np.std(x) * .2, k * SR / n


def _loopnoise(n, r, *stages):
    return (lambda y: y / np.std(y))(ring(noise(n, r), *stages))


def _whine(n, f, spec, wob=0.0, wr=1.0):
    t = tt(n)
    w = wob * np.sin(2 * np.pi * _cyc(n, wr) * t)
    ph = 2 * np.pi * _cyc(n, f) * t + w
    return sum(a * np.sin(k * ph) for k, a in enumerate(spec, 1))


def _grit(x, corner, tilt, top):
    """Exhaust note that survives a laptop speaker: tilt up, overdrive, tidy."""
    y = ring(x, ('hp', 45, .7), ('hs', corner, .6, tilt))
    y = saturate(y / np.std(y) * .5, 1.8, loop=True)
    return ring(y, ('hp', 42, .7), ('lp', top, .7))


def engine_light(r, v):
    n = secs(2.4)
    x, rate = _firing(n, r, 66, 4, [(150, 1, .012), (330, .6, .008), (720, .28, .004)])
    rasp = _loopnoise(n, r, ('bp', 1300, .7)) * (.5 + .5 * np.sin(2 * np.pi * rate * tt(n))) ** 2
    x = x + rasp * .022 + _whine(n, 1180, [1, .3], 1.5, 2) * .006 + _loopnoise(n, r, ('bp', 3800, 1)) * .004
    return _grit(x, 620, 9, 5600)


def engine_medium(r, v):
    n = secs(2.8)
    x, rate = _firing(n, r, 47, 6, [(95, 1, .018), (205, .7, .012), (470, .3, .006)], burst=.013)
    knock, _ = _firing(n, r, 47, 6, [(1250, .6, .0025), (1900, .4, .0018)], burst=.003, uneven=.5)
    tread = _loopnoise(n, r, ('bp', 700, .8)) * (.4 + .6 * np.abs(np.sin(np.pi * _cyc(n, 9) * tt(n)))) ** 3
    x = x + knock * .22 + tread * .016 + _loopnoise(n, r, ('lp', 260, .7)) * .03
    return _grit(x, 480, 9, 4800)


def engine_heavy(r, v):
    n = secs(3.2)
    x, rate = _firing(n, r, 33, 8, [(58, 1, .028), (128, .8, .018), (290, .42, .009)], burst=.018)
    clank = np.zeros(n)
    for i in range(int(round(5.0 * n / SR))):
        m = secs(.14)
        s = modal(m, r.uniform(420, 560) * np.array([1, 1.7, 2.5, 3.4]), [.7, .5, .35, .2], [.09, .07, .05, .03], r)
        idx = (int((i + r.uniform(-.08, .08)) * SR / 5.0) + np.arange(m)) % n
        np.add.at(clank, idx, s * r.uniform(.5, 1))
    x = x + clank * .035 + _whine(n, 1750, [1, .25], 2.2, 1.0) * .005 + _loopnoise(n, r, ('lp', 180, .7)) * .05 + _loopnoise(n, r, ('bp', 1500, .6)) * .006
    return _grit(x, 380, 10, 4400)


def engine_hover(r, v):
    n = secs(3.0)
    t = tt(n)
    f = _cyc(n, 92)
    fan = sum(np.sin(2 * np.pi * f * k * t + r.uniform(0, 6)) * a for k, a in ((1, 1), (2, .6), (3, .42), (4, .25), (6, .15), (8, .08)))
    flut = 1 + .22 * np.sin(2 * np.pi * _cyc(n, 11) * t) + .12 * np.sin(2 * np.pi * _cyc(n, 7.3) * t + 1)
    air = _loopnoise(n, r, ('bp', 520, .5)) * .10 + _loopnoise(n, r, ('bp', 1700, .7)) * .045 + _loopnoise(n, r, ('hp', 3500, .7), ('lp', 8000, .7)) * .012
    return ring(fan * .07 + air * flut, ('hp', 45, .7), ('lp', 7000, .7))


def engine_rotor(r, v):
    n = secs(2.4)
    t = tt(n)
    k = int(round(12.5 * n / SR))
    slap = np.zeros(n)
    for i in range(k):
        m = secs(.085)
        s = filt(noise(m, r), ('bp', 190, .8)) * np.hanning(m) * .9 + np.sin(2 * np.pi * 62 * tt(m)) * np.hanning(m) * .7
        idx = (int(i * n / k) + np.arange(m)) % n
        np.add.at(slap, idx, s * (1.0 if i % 2 == 0 else .82))
    eng, _ = _firing(n, r, 88, 4, [(240, 1, .007), (520, .5, .005)], burst=.006)
    wash = _loopnoise(n, r, ('bp', 800, .5)) * (.6 + .4 * np.sin(2 * np.pi * k * SR / n * t)) * .03
    return ring(slap * .4 + eng * .28 + wash + _whine(n, 1460, [1, .2], 1.2, 2) * .008, ('hp', 45, .7), ('hs', 500, .6, 6), ('lp', 5000, .7))


def engine_drone(r, v):
    """Four little motors that never quite agree."""
    n = secs(2.4)
    x = np.zeros(n)
    for f, g in ((206, 1), (214, .9), (221, .8), (233, .7)):
        ph = r.uniform(0, 6.28)
        base = 2 * np.pi * _cyc(n, f) * tt(n) + .5 * np.sin(2 * np.pi * _cyc(n, r.uniform(2, 5)) * tt(n)) + ph
        x += g * sum(np.sin(k * base) * a for k, a in ((1, 1), (2, .7), (3, .5), (4, .34), (5, .22), (6, .14), (8, .07)))
    x = x / np.std(x) * .16 + _loopnoise(n, r, ('bp', 2600, .6)) * .018
    return ring(x, ('hp', 150, .7), ('peak', 640, 1, 2), ('lp', 5200, .7))


def engine_boss(r, v):
    """Something that should have been scrapped: slow pistons, gear teeth, a relief valve, plates complaining."""
    n = secs(6.0)
    t = tt(n)
    x, _ = _firing(n, r, 14, 4, [(38, 1, .07), (82, .8, .045), (170, .5, .02), (410, .16, .008)], burst=.04, uneven=.35)
    teeth = np.abs(np.sin(np.pi * _cyc(n, 22) * t)) ** 6 * _loopnoise(n, r, ('bp', 620, 1.2))
    sweep = .5 + .5 * np.sin(2 * np.pi * _cyc(n, 1 / 3) * t)
    valve = _loopnoise(n, r, ('bp', 3200, .7)) * np.clip(np.sin(2 * np.pi * _cyc(n, .5) * t) - .82, 0, 1) * 5
    k = np.arange(1, 14)
    moan = sum(np.sin(2 * np.pi * _cyc(n, 47) * q * t + .7 * np.sin(2 * np.pi * _cyc(n, .5) * t) * q * .3) * a for q, a in zip(k, formant(k * 47, [(140, 50, 1), (390, 80, .5)], .03) / k ** .4))
    return _grit(x + teeth * .05 * (.4 + sweep) + valve * .016 + moan * .04 + _loopnoise(n, r, ('lp', 120, .7)) * .04, 300, 9, 4600)


# ---------------------------------------------------------------- abilities
def _sweep_engine(n, r, f0, f1, spec_peaks, shape=1.0):
    t = np.linspace(0, 1, n)
    f = f0 + (f1 - f0) * t ** shape
    k = np.arange(1, 40)
    return harmonic(f, k ** -.5 * formant(k * (f0 + f1) / 2, spec_peaks, .2), np.ones(n), np.full(n, .9), r.random())


def _norm(x):
    return x / (np.max(np.abs(x)) + 1e-9)


def ability_dash(r, v):
    n = secs(.95)
    t = tt(n)
    e = np.clip(t / .03, 0, 1) * np.exp(-np.clip(t - .42, 0, None) / .14)
    rev = _norm(_sweep_engine(n, r, 85, 270, [(260, 200, 1), (700, 400, .8), (1500, 800, .4)], .55)) * e
    air = sweep_noise(n, r, [-20, -6, 0, 2, 2, 1, -1, -5, -12], [.5, .6, .7, .7, .7, .65, .55, .4, .3], .03) * .22
    return space(saturate(rev * .55 + air + boom(n, r, 180, 60, .03, .2) * .7, 2), -15, .9)


def ability_brace(r, v):
    n = secs(1.0)
    t = tt(n)
    hyd = filt(noise(n, r), ('bp', 2100, .8)) * np.clip(t / .02, 0, 1) * np.exp(-t / .13) * .28
    servo = _norm(_sweep_engine(n, r, 120, 78, [(420, 200, 1), (1100, 400, .6)])) * np.clip(t / .04, 0, 1) * np.where(t < .26, 1, np.exp(-(t - .26) / .03)) * .16
    x = hyd + servo
    for at, f, g in ((.26, 148, 1.0), (.38, 121, .7)):
        k = secs(at)
        m = n - k
        x[k:] += (modal(m, f * np.array([1, 1.6, 2.2, 2.9, 3.8, 5.3]), [.7, .6, .5, .4, .25, .12], [.42, .34, .26, .2, .13, .08], r, split=2) * .5 + boom(m, r, 120, 52, .03, .28) * .9 + crack(m, r, 3) * .35) * g
    return space(saturate(x, 1.8), -15, .8)


def ability_skip(r, v):
    n = secs(1.1)
    t = tt(n)
    puff = sweep_noise(n, r, [-8, 0, 3, 3, 2, 0, -3, -7, -14], [.25, .3, .32, .3, .26, .22, .18, .14, .1], .004) * .4
    lift = filt(noise(n, r), ('bp', 700, 1)) * np.clip(t / .15, 0, 1) * np.exp(-np.clip(t - .2, 0, None) / .22) * .25
    k = secs(.07)
    foil = np.zeros(n)
    c = I.chain_long(0, .6, 1, r)
    foil[k:k + min(len(c), n - k)] = c[:n - k]
    return space(saturate(puff + boom(n, r, 200, 70, .03, .18) * .8 + lift, 2) + foil * .16, -14, 1.0)


def ability_dig_in(r, v):
    n = secs(1.3)
    t = tt(n)
    x = _norm(_sweep_engine(n, r, 95, 62, [(330, 200, 1), (900, 400, .5)])) * np.clip(t / .05, 0, 1) * np.where(t < .5, 1, np.exp(-(t - .5) / .05)) * .2
    for at, g in ((.14, .6), (.36, .7), (.58, 1.0)):
        k = secs(at)
        m = n - k
        x[k:] += (boom(m, r, 140, 46, .03, .26) + debris(m, r, 18, .01, .3, 'dirt', .35) + modal(m, 205 * np.array([1, 1.66, 2.4, 3.3]), [.4, .35, .25, .12], [.2, .16, .12, .08], r) * .6 + crack(m, r, 4, 800) * .3) * g
    hiss = filt(noise(n, r), ('bp', 2500, .8)) * np.clip((t - .62) / .02, 0, 1) * np.exp(-np.clip(t - .64, 0, None) / .16) * .2
    return space(saturate(x + hiss, 1.8), -15, .8)


def ability_weld(r, v):
    n = secs(1.5)
    t = tt(n)
    x = np.zeros(n)
    for at in (0, .17, .31):
        a = fire_arc(np.random.default_rng(r.integers(1 << 30)), 0)
        k = secs(at)
        x[k:k + len(a)] += a * .5
    for i, (m, at) in enumerate(((62, .05), (69, .16), (74, .27), (81, .38))):
        g = I.glass(m, .8, .7, r)
        k = secs(at)
        q = min(len(g), n - k)
        x[k:k + q] += g[:q] * .34
    hum = _norm(harmonic(np.full(n, float(hz(50))), np.array([1, .5, .4, .2, .15, .1]), np.ones(n))) * np.sin(np.pi * np.clip(t / 1.2, 0, 1)) ** 2 * .07
    return space(x + hum, -14, 1.0)


def ability_updraft(r, v):
    n = secs(1.5)
    t = tt(n)
    u = np.clip(t / .9, 0, 1)
    wind = np.zeros(n)
    for c, a in ((350, 1), (800, .9), (1700, .6), (3400, .3)):
        wind += filt(noise(n, r), ('bp', c, .9)) * u ** (1 + c / 1500) * a
    wind *= np.exp(-np.clip(t - .8, 0, None) / .22) * .3
    rate = 11 + 13 * u
    rot = np.abs(np.sin(np.pi * np.cumsum(rate) / SR)) ** 5 * filt(noise(n, r), ('bp', 190, .8)) * 1.1 * np.exp(-np.clip(t - .95, 0, None) / .2)
    sing = np.sin(2 * np.pi * np.cumsum(300 + 320 * u ** 1.5) / SR) * u * np.exp(-np.clip(t - .8, 0, None) / .15) * .06
    return space(saturate(wind + rot + sing, 1.5), -13, 1.1)


# ---------------------------------------------------------------- cues. Pitches stay on D E G A: common to nearly every track's mode
def _seq(r, dur, *events):
    n = secs(dur)
    x = np.zeros(n)
    for at, fn, m, d, vel, g in events:
        s = getattr(I, fn)(m, d, vel, r)
        s = s.mean(0) * 1.41 if s.ndim == 2 else s
        k = secs(at)
        q = min(len(s), n - k)
        x[k:k + q] += s[:q] * g
    return x


def swap_rig(r, v):
    n = secs(.5)
    x = modal(n, np.array([410, 690, 1120, 1840]), [.5, .5, .35, .2], [.08, .07, .05, .03], r) * .5 + crack(n, r, 2) * .25
    return space(x + _seq(r, .5, (.03, 'cittern', 62, .3, .8, .8), (.10, 'cittern', 69, .3, .9, .9)), -18, .6)


def order(r, v):
    return space(_seq(r, .42, (0, 'concertina', 74, .07, .8, .6), (.11, 'concertina', 81, .12, .9, .6)), -18, .6)


def pickup_salvage(r, v):
    n = secs(.55)
    x = debris(n, r, 4, 0, .07, 'metal', .5)
    a = [(69, 76), (74, 81), (76, 81)][v % 3]
    return space(x + _seq(r, .55, (.02, 'glass', a[0] + 12, .2, .8, .45), (.09, 'glass', a[1] + 12, .3, .9, .5)), -18, .6)


def repair(r, v):
    n = secs(.8)
    x = np.zeros(n)
    for i in range(6):
        k = secs(.035 * i + .004 * r.random())
        m = secs(.03)
        x[k:k + m] += modal(m, np.array([1350, 2240, 3100]) * (1 + .03 * i), [.5, .4, .2], [.018, .014, .01], r) * .6
    return space(x + _seq(r, .8, (.22, 'glass', 74, .3, .8, .5), (.30, 'glass', 81, .4, .8, .45)), -17, .7)


def checkpoint(r, v):
    x = _seq(r, 2.6, (0, 'buoy', 69, 2, .8, .7), (.02, 'harp_bass', 38, 1.2, .8, .5), (.24, 'cittern', 69, .4, .7, .6), (.36, 'cittern', 74, .4, .75, .6), (.48, 'cittern', 81, 1.2, .8, .6))
    return space(x, -12, 1.5)


def objective_new(r, v):
    return space(_seq(r, 1.2, (0, 'cittern', 62, .3, .8, .8), (.0, 'cittern', 69, .3, .7, .6), (.17, 'cittern', 64, .9, .8, .7), (.17, 'cittern', 71 + 3, .9, .75, .6)), -14, 1.1)


def objective_done(r, v):
    return space(_seq(r, 2.0, (0, 'cittern', 62, .2, .8, .7), (.11, 'cittern', 64, .2, .8, .7), (.22, 'cittern', 69, .9, .95, .8), (.22, 'buoy_major', 81, 1.5, .7, .4), (.22, 'horn', 69, .5, .7, .28), (.22, 'horn', 62, .5, .7, .25)), -12, 1.3)


def objective_fail(r, v):
    return space(_seq(r, 2.0, (0, 'low_brass', 57, .34, .8, .6), (.34, 'low_brass', 55, 1.0, .7, .65), (.34, 'low_brass', 50, 1.0, .7, .5), (.34, 'hull_tom', 38, .5, .7, .6)), -12, 1.3)


def mission_win(r, v):
    """The motif's first four notes, then home. It still does not fall; that waits for the ending."""
    b = .30
    ev = []
    for i, (m, at, d) in enumerate(((62, 0, 1.4), (64, 1.5, .5), (69, 2, 1.9), (72, 4, 1.4), (74, 5.5, 5))):
        ev += [(at * b, 'horn', m, d * b, .9, .5), (at * b, 'stab' if d < 2 else 'low_brass', m - 12, d * b, .85, .4), (at * b, 'cittern', m + 12, d * b, .8, .5)]
    for m in (50, 57, 66, 69):
        ev.append((5.5 * b, 'low_brass', m, 1.7, .8, .28))
    ev += [(0, 'hull_tom', 38, .5, .8, .6), (2 * b, 'hull_tom', 38, .5, .8, .6), (5.5 * b, 'hull_kick', 38, .5, 1, .8), (5.5 * b, 'buoy_major', 74, 3, .9, .55), (5.5 * b + .3, 'buoy_major', 81, 3, .6, .35), (4 * b, 'plate', 60, .2, .6, .3), (4.5 * b, 'plate', 60, .2, .7, .35), (5 * b, 'plate', 60, .2, .8, .4)]
    return space(_seq(r, 5.6, *ev), -10, 2.2)


def mission_lose(r, v):
    ev = [(0, 'horn', 62, .55, .7, .5), (.6, 'horn', 64, .25, .65, .45), (.9, 'horn', 69, .9, .7, .5), (1.8, 'horn', 67, .5, .6, .45), (2.3, 'horn', 62, 1.9, .5, .45),
          (.9, 'low_brass', 45, 1.3, .6, .4), (2.3, 'low_brass', 38, 2.1, .6, .5), (2.3, 'low_brass', 45, 2.1, .5, .35), (2.3, 'hull_tom', 36, .6, .6, .5), (2.4, 'groan', 38, 2, .6, .25), (3.0, 'buoy', 69, 2, .4, .35)]
    return space(_seq(r, 6.0, *ev), -9, 2.4)


def alarm(r, v):
    """Cordon procedure: two tones, three times, perfectly level. Someone designed this to be reasonable."""
    n = secs(2.3)
    x = np.zeros(n)
    k = np.arange(1, 24)
    for i in range(3):
        for j, f in ((0, 622.25), (1, 466.16)):
            at, d = i * .72 + j * .30, .27
            m = secs(d + .05)
            e = adsr(m, .012, .1, .85, .05)
            s = harmonic(np.full(m, f), k ** -.5 * formant(k * f, [(700, 400, 1), (1500, 600, .8), (2700, 900, .35)], .1), e, np.full(m, .86), 0)
            s2 = harmonic(np.full(m, f * 1.006), k ** -.5 * formant(k * f, [(700, 400, 1), (1500, 600, .8)], .1), e, np.full(m, .8), .3)
            q = secs(at)
            x[q:q + m] += _norm(s) * .55 + _norm(s2) * .3
    return space(saturate(x, 1.8), -9, 1.8)


def deck_gun_whistle(r, v):
    n = secs(1.25)
    t = tt(n)
    u = t / t[-1]
    f = 1750 - 1050 * u ** 1.5
    ph = 2 * np.pi * np.cumsum(f * (1 + .004 * np.sin(2 * np.pi * 19 * t) + .002 * drift(n, r, 30, 1))) / SR
    tone = np.sin(ph) + .18 * np.sin(2 * ph)
    air = filt(noise(n, r), ('bp', 1300, 1.2)) * .7
    return space((tone * .35 + air * .4) * u ** 1.6 * np.where(u < .97, 1, (1 - u) / .03), -16, 1.0)


def mine_arm(r, v):
    x = np.zeros(secs(.75))
    for i, at in enumerate((0, .17, .30, .40)):
        m = secs(.07)
        s = harmonic(np.full(m, 988.0 if i < 3 else 1318.5), np.array([1, .25, .2, .08]), adsr(m, .003, .03, .7, .02))
        k = secs(at)
        x[k:k + m] += s * .5
    c = modal(secs(.1), np.array([900, 1500, 2600]), [.4, .3, .2], [.03, .025, .015], r)
    x[:len(c)] += c * .5
    return space(x, -21, .5)


def missile_lock(r, v):
    x = np.zeros(secs(.62))
    for i in range(3):
        m = secs(.075)
        f = np.linspace(1100, 1290, m)
        k = secs(i * .15)
        x[k:k + m] += harmonic(f, np.array([1, .5, .34, .2, .12, .07]), adsr(m, .003, .05, .8, .015)) * .42
    return space(filt(x, ('peak', 2300, 1, -3)), -22, .5)


def reload_ready(r, v):
    n = secs(.4)
    x = modal(n, np.array([520, 890, 1440, 2350]) , [.6, .5, .35, .2], [.07, .06, .04, .03], r) * .5 + crack(n, r, 2) * .3
    k = secs(.085)
    x[k:] += modal(n - k, np.array([350, 610, 1010, 1700]), [.8, .6, .4, .2], [.12, .09, .06, .04], r) * .6 + boom(n - k, r, 150, 80, .01, .06) * .5 + crack(n - k, r, 2) * .4
    return space(saturate(x, 1.5), -19, .6)


def empty_click(r, v):
    n = secs(.14)
    x = modal(n, np.array([1150, 1900, 3050]) * r.uniform(.95, 1.05), [.5, .4, .25], [.03, .024, .016], r) + crack(n, r, 1.5) * .4
    k = secs(.04)
    x[k:] += modal(n - k, np.array([780, 1360]), [.3, .2], [.03, .02], r)
    return x


# ---------------------------------------------------------------- interface: paper, brass latches, wood
def ui_hover(r, v):
    n = secs(.06)
    return modal(n, np.array([1180, 2360, 3900]) * (1 + .06 * v), [.6, .25, .1], [.022, .014, .008], r) * np.clip(tt(n) / .0015, 0, 1)


def ui_click(r, v):
    n = secs(.13)
    x = modal(n, np.array([640, 1180, 2100, 3300]) * (1 + .04 * v), [.8, .6, .35, .15], [.045, .035, .022, .012], r) + crack(n, r, 1.5, 2500) * .25
    return x + boom(n, r, 240, 130, .006, .03) * .5


def ui_back(r, v):
    n = secs(.16)
    x = modal(n, np.array([430, 790, 1400, 2300]), [.8, .6, .3, .12], [.055, .04, .024, .014], r) + crack(n, r, 1.5, 1800) * .2
    return x + boom(n, r, 180, 95, .008, .04) * .6


def ui_open(r, v):
    """A chart being unrolled and weighted down."""
    n = secs(.5)
    t = tt(n)
    e = np.sin(np.pi * np.clip(t / .30, 0, 1)) ** 1.4
    crumple = np.repeat(r.random(int(n / 260) + 1), 260)[:n]
    paper = filt(noise(n, r), ('bp', 2600, .6), ('lp', 7500, .7)) * e * (.35 + .65 * signal.lfilter([.02], [1, -.98], crumple))
    k = secs(.30)
    x = paper * .55
    x[k:] += I.wood(60, .2, .8, r)[:n - k] * .6
    return space(x, -22, .4)


def ui_buy(r, v):
    n = secs(.75)
    x = np.zeros(n)
    for i in range(4):
        k = secs(.045 * i)
        x[k:] += modal(n - k, np.array([980, 1620, 2500]) * (1 + .05 * i), [.4, .3, .2], [.03, .022, .015], r) * .6
    k = secs(.2)
    x[k:] += modal(n - k, 240 * np.array([1, 1.7, 2.4, 3.3]), [.7, .5, .4, .2], [.16, .12, .08, .05], r) * .6 + boom(n - k, r, 160, 75, .012, .08) * .7
    return space(x + _seq(r, .75, (.22, 'glass', 86, .3, .9, .4), (.29, 'glass', 93, .3, .8, .3)), -18, .6)


def ui_deny(r, v):
    n = secs(.32)
    x = np.zeros(n)
    for at in (0, .11):
        k = secs(at)
        x[k:] += boom(n - k, r, 170, 105, .01, .07) * .7 + modal(n - k, np.array([210, 370, 610]), [.6, .4, .2], [.06, .05, .03], r) * .7
    k = np.arange(1, 14)
    buzz = harmonic(np.full(n, 116.5), k ** -.4, np.exp(-tt(n) / .09), np.full(n, .8)) * .12
    return x + buzz


def _bell(m, big):
    def f(r, v):
        x = _seq(r, 3.2, (0, 'buoy_major', m, 3, .95, .8), *([(.0, 'buoy_major', m + 12, 2, .6, .3), (.07, 'glass', m + 19, 1, .6, .2)] if big else []))
        return space(x, -11, 1.6)
    return f


bell_1, bell_2, bell_3 = _bell(74, False), _bell(81, False), _bell(86, True)


def radio_on(r, v):
    n = secs(.19)
    t = tt(n)
    sq = filt(noise(n, r), ('bp', 1700, .8), ('hp', 500, .7), ('lp', 3400, .7)) * np.clip(t / .004, 0, 1) * np.where(t < .07, 1, np.exp(-(t - .07) / .012))
    x = sq * .7 + modal(n, np.array([820, 1500]), [.3, .2], [.02, .015], r)
    return filt(saturate(x, 2.5), ('hp', 380, .7), ('lp', 3600, .7))


def radio_off(r, v):
    n = secs(.24)
    t = tt(n)
    sq = filt(noise(n, r), ('bp', 1500, .8), ('hp', 450, .7), ('lp', 3200, .7)) * np.where(t < .10, .8, np.exp(-(t - .10) / .01) * .8)
    x = sq * .6
    k = secs(.11)
    x[k:] += modal(n - k, np.array([600, 1130]), [.5, .3], [.025, .018], r)
    return filt(saturate(x, 2.5), ('hp', 380, .7), ('lp', 3400, .7))


def thunder(r, v):
    """Dry lightning over salt. For the weather system."""
    n = secs(4.5)
    x = np.zeros(n)
    for _ in range(9):
        k = secs(.05 + 1.6 * r.random() ** 1.7)
        m = n - k
        x[k:] += sweep_noise(m, r, [3, 4, 2, -2, -7, -14, -24, -40, -99], [1.6, 1.4, 1.0, .6, .35, .2, .1, .05, .05], .02 + .05 * r.random()) * r.uniform(.15, .5)
    x[:] += sweep_noise(n, r, [-20, -8, -2, 0, 0, -2, -5, -10, -18], [.3, .3, .25, .2, .16, .12, .09, .06, .04], .002) * .12 * (v == 0)
    return space(saturate(x / np.max(np.abs(x)), 1.8), -6, 2.6)


# ---------------------------------------------------------------- extra ids the game modules asked for
def ui_tick(r, v):
    n = secs(.07)
    return modal(n, np.array([980, 1730, 2900]) * (1 + .05 * v), [.7, .4, .15], [.022, .015, .008], r) + crack(n, r, 1, 3000) * .12


def ui_count(r, v):
    """One notch of a brass counter. Plays very fast, so it is almost nothing."""
    n = secs(.035)
    return modal(n, np.array([1560, 2700]) * (1 + .07 * v), [.6, .3], [.010, .007], r)


def ui_page(r, v):
    """A sheet turned over."""
    n = secs(.42)
    t = tt(n)
    e = np.exp(-((t - .12) / .07) ** 2) + .55 * np.exp(-((t - .27) / .045) ** 2)
    grain = np.repeat(r.random(int(n / 200) + 1), 200)[:n]
    x = filt(noise(n, r), ('bp', 1900, .5), ('lp', 6500, .7)) * e * (.3 + .7 * signal.lfilter([.03], [1, -.97], grain))
    return space(x, -22, .4)


def ui_stamp(r, v):
    """Rubber stamp on a ledger on a steel desk."""
    n = secs(.34)
    x = boom(n, r, 190, 72, .012, .13) * 1.1 + filt(noise(n, r), ('bp', 950, .7)) * np.exp(-tt(n) / .012) * .7
    x += modal(n, 240 * np.array([1, 1.62, 2.5, 3.7]), [.3, .25, .15, .08], [.14, .1, .07, .04], r) * .45
    return space(saturate(x, 1.8), -18, .5)


def ui_launch(r, v):
    """Head out: brake off, two firm notes."""
    n = secs(1.0)
    t = tt(n)
    hiss = filt(noise(n, r), ('bp', 2200, .7)) * np.clip(t / .01, 0, 1) * np.exp(-t / .12) * .22
    k = secs(.10)
    x = hiss
    x[k:] += (modal(n - k, 170 * np.array([1, 1.6, 2.3, 3.1]), [.6, .5, .3, .2], [.25, .2, .14, .1], r) * .5 + boom(n - k, r, 130, 52, .03, .2) * .9)
    return space(saturate(x, 1.5) + _seq(r, 1.0, (.10, 'cittern', 62, .5, .9, .6), (.10, 'cittern', 69, .5, .8, .5), (.24, 'cittern', 74, .7, .95, .7)), -15, .9)


def ui_note(r, v):
    return space(_seq(r, .5, (0, 'glass', 81, .2, .7, .6)), -18, .6)


def ui_good(r, v):
    return space(_seq(r, .7, (0, 'glass', 76, .15, .7, .55), (.085, 'glass', 81, .3, .85, .6)), -17, .7)


def ui_bad(r, v):
    return space(_seq(r, .6, (0, 'concertina', 57, .12, .8, .5), (.13, 'concertina', 55, .2, .8, .5), (.0, 'wood', 55, .1, .8, .3)), -18, .6)


def land_thud(r, v):
    n = secs(.5)
    x = boom(n, r, 140, 48, .025, .22) + sweep_noise(n, r, [-8, 0, 2, 1, -1, -5, -10, -16, -26], [.2, .2, .18, .14, .1, .07, .05, .03, .02], .002) * .25
    x += modal(n, r.uniform(150, 200) * np.array([1, 1.63, 2.4, 3.4]), [.4, .35, .25, .12], [.2, .16, .12, .07], r, split=3) * .5 + debris(n, r, 14, .03, .3, 'dirt', .3)
    return space(saturate(x, 1.7), -17, .7)


def bump(r, v):
    """Bodywork against something that will not move."""
    n = secs(.36)
    f = r.uniform(170, 250)
    x = modal(n, f * np.array([1, 1.55, 2.2, 3.05, 4.3]), [.7, .6, .45, .25, .12], [.14, .11, .08, .06, .035], r, split=4) * .6 + boom(n, r, 150, 70, .012, .09) * .7 + crack(n, r, 2.5, 900) * .35
    return space(saturate(x, 1.7), -19, .5)


def ram(r, v):
    """The Kestrel going through something lighter than itself."""
    n = secs(.85)
    x = bump(r, v)[:n]
    x = np.pad(x, (0, n - len(x))) if len(x) < n else x
    x = x * .9 + boom(n, r, 170, 46, .03, .3) * 1.1 + sweep_noise(n, r, [-6, 1, 3, 3, 2, 0, -3, -8, -15], [.25, .28, .26, .22, .16, .12, .08, .05, .03]) * .3
    x += debris(n, r, 12, .04, .5, 'metal', .14) + debris(n, r, 10, .03, .4, 'shard', .12)
    return space(punch(saturate(x / np.max(np.abs(x)), 2.4), .8, 25), -13, 1.0)


def smoke_pop(r, v):
    n = secs(1.5)
    t = tt(n)
    x = boom(n, r, 200, 85, .02, .13) * .9 + crack(n, r, 5, 800) * .6
    hiss = (filt(noise(n, r), ('bp', 1500, .5)) + .5 * filt(noise(n, r), ('hp', 3500, .7), ('lp', 8000, .7))) * np.clip((t - .03) / .08, 0, 1) * np.exp(-np.clip(t - .1, 0, None) / .42) * .34
    return space(saturate(x, 1.8) + hiss, -15, .9)


def shockwave(r, v):
    """Everything the brace plate soaked up, handed back."""
    n = secs(1.5)
    t = tt(n)
    suck = filt(noise(n, r), ('bp', 600, .7)) * np.where(t < .09, (t / .09) ** 2, 0) * .5
    k = secs(.09)
    x = suck
    x[k:] += boom(n - k, r, 210, 34, .09, .8) * 1.4 + sweep_noise(n - k, r, [0, 3, 4, 3, 1, -2, -5, -9, -16], [.6, .6, .5, .42, .32, .24, .17, .12, .08], .002) * .34
    x[k:] += modal(n - k, 148 * np.array([1, 1.6, 2.2, 2.9, 3.8, 5.3]), [.5, .45, .4, .3, .2, .1], [.8, .65, .5, .35, .22, .14], r, split=2) * .45
    return space(punch(saturate(filt(x, ('hs', 900, .6, 5)) / np.max(np.abs(x)), 2.4), .5, 60), -11, 1.7)


def horn(r, v):
    """Tanker air horn: two pipes, one of them dented."""
    f = (233.08, 293.66) if v == 0 else (207.65, 261.63)
    n = secs(1.05)
    t = tt(n)
    e = np.clip(t / .05, 0, 1) * np.where(t < .62, 1, np.exp(-(t - .62) / .06))
    k = np.arange(1, 34)
    x = np.zeros(n)
    for q in f:
        c = 1 - .03 * np.exp(-t / .05) + .002 * drift(n, r, 9, 1)
        x += _norm(harmonic(q * c, k ** -.35 * formant(k * q, [(620, 400, 1), (1300, 600, .8), (2400, 900, .35)], .08), e, np.clip(.78 + .1 * e, 0, .93), r.random()))
    x += filt(noise(n, r), ('bp', 1800, .7)) * e * .05
    return space(saturate(x * .5, 1.8), -12, 1.5)


def gun_ready(r, v):
    """Authority turret settling on you: servo whirr into a hard stop. A warning first, a sound second."""
    n = secs(.5)
    t = tt(n)
    f = np.where(t < .2, 340 + 420 * (t / .2), 760)
    s = _norm(harmonic(f, np.array([1, .5, .35, .2, .14, .1]), np.ones(n), np.full(n, .85))) * np.where(t < .2, np.clip(t / .02, 0, 1), np.exp(-(t - .2) / .012)) * .28
    k = secs(.205)
    s[k:] += modal(n - k, np.array([430, 730, 1210, 2050]), [.8, .6, .4, .25], [.1, .075, .05, .03], r) * .75 + crack(n - k, r, 2) * .4
    return space(s, -17, .6)


def gunship_dive(r, v):
    """Rotor pitch dropping as it tips its nose at you."""
    n = secs(1.9)
    t = tt(n)
    u = np.clip(t / 1.3, 0, 1)
    rate = 12 + 9 * u
    slap = np.abs(np.sin(np.pi * np.cumsum(rate) / SR)) ** 6 * filt(noise(n, r), ('bp', 210, .8)) * 1.5
    f = 520 + 330 * u ** 1.6 - 260 * np.clip((t - 1.3) / .5, 0, 1)
    k = np.arange(1, 12)
    turbine = _norm(harmonic(f, k ** -.8, np.ones(n), np.full(n, .82), 0)) * .2
    air = filt(noise(n, r), ('bp', 900, .6)) * .5 * u ** 1.5
    e = np.clip(t / .25, 0, 1) * np.exp(-np.clip(t - 1.3, 0, None) / .2)
    return space(saturate((slap + turbine + air) * e, 1.7), -12, 1.4)


def marrow_throw(r, v):
    """Old Marrow's wheel flinging a street's worth of rock: chain haul, groan, release."""
    n = secs(2.0)
    t = tt(n)
    x = np.zeros(n)
    for i in range(9):
        k = secs(.055 * i + .01 * r.random())
        x[k:] += modal(n - k, r.uniform(260, 340) * np.array([1, 1.6, 2.4, 3.3]), [.5, .4, .3, .15], [.09, .07, .05, .03], r) * .35
    g = I.groan(35, .7, .9, r)[:n]
    x[:len(g)] += g * .35
    k = secs(.55)
    x[k:] += boom(n - k, r, 120, 36, .07, .7) * 1.2 + sweep_noise(n - k, r, [2, 4, 4, 3, 1, -2, -6, -11, -18], [.8, .75, .6, .48, .36, .26, .18, .1, .06], .02) * .32 + debris(n - k, r, 50, .03, 1.1, 'dirt', .22)
    return space(saturate(x / np.max(np.abs(x)), 2.4), -10, 1.8)


# id -> (function name, variants)
CATALOG = dict(
    fire_autocannon=4, fire_mg=4, fire_cannon=3, fire_cannon_light=3, fire_rocket=4, fire_missile=3, fire_flak=3, fire_mortar=3, fire_arc=4,
    mine_drop=2, bomb_drop=3, deck_gun_far=3,
    explosion_small=4, explosion_medium=3, explosion_large=3, explosion_boss=2, flak_puff=3,
    impact_metal=4, impact_dirt=4, impact_ceramic=4, impact_arc=3, ricochet=4, splash_small=3, splash_large=3, drown=2,
    engine_light=1, engine_medium=1, engine_heavy=1, engine_hover=1, engine_rotor=1, engine_drone=1, engine_boss=1,
    ability_dash=2, ability_brace=1, ability_skip=2, ability_dig_in=1, ability_weld=2, ability_updraft=1,
    swap_rig=2, order=1, pickup_salvage=3, repair=2, checkpoint=1, objective_new=1, objective_done=1, objective_fail=1, mission_win=1, mission_lose=1,
    alarm=1, deck_gun_whistle=2, mine_arm=1, missile_lock=1, reload_ready=1, empty_click=2,
    ui_hover=2, ui_click=2, ui_back=1, ui_open=1, ui_buy=1, ui_deny=1, bell_1=1, bell_2=1, bell_3=1, radio_on=2, radio_off=2, thunder=3,
    ui_tick=2, ui_count=2, ui_page=2, ui_stamp=1, ui_launch=1, ui_note=1, ui_good=1, ui_bad=1,
    land_thud=3, bump=3, ram=3, smoke_pop=2, shockwave=1, horn=2, gun_ready=2, gunship_dive=2, marrow_throw=2,
)


def render(name, variant):
    r = np.random.default_rng(zlib.crc32(name.encode()) + 1000 * variant)
    return globals()[name](r, variant)
