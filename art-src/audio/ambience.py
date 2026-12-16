"""Stereo beds. All of them are built from periodic noise and periodic modulation, so each loop closes exactly."""
import zlib

import numpy as np

import instruments as I
import sfx
import voices
from dsp import *


class Bed:
    def __init__(self, seconds, seed):
        self.n = sfft_len(int(seconds * SR))
        self.r = np.random.default_rng(seed)
        self.x = np.zeros((2, self.n))

    def slow(self, lo, hi, cycles=(1, 2, 3, 5, 8), gamma=1.0):
        """Random but periodic envelope between lo and hi."""
        t = np.arange(self.n) / self.n
        e = sum(np.sin(2 * np.pi * (c * t + self.r.random())) * self.r.uniform(.5, 1) / c ** .35 for c in cycles)
        e = (e - e.min()) / (e.max() - e.min())
        return lo + (hi - lo) * e ** gamma

    def air(self, level, *stages, env=1.0, width=1.0):
        """Filtered noise, partly shared between channels."""
        mid = ring(noise(self.n, self.r), *stages)
        for c in range(2):
            own = ring(noise(self.n, self.r), *stages)
            s = mid * (1 - width * .5) + own * width * .8
            self.x[c] += s / np.std(s) * level * (env if np.isscalar(env) else np.roll(env, secs(.35) * c))
        return self

    def put(self, at, sig, level=1.0, pan=0.0, far=0.0):
        """Place a one-shot anywhere; it wraps. far 0..1 darkens and adds distance."""
        s = np.asarray(sig, dtype=float)
        if far > 0:
            s = s if s.ndim == 1 else s.mean(0)
            s = sfx.space(filt(s, ('lp', 6500 * (1 - far) + 500, .6)), -10 + 8 * far, 2.4)
        s = stereo(s, pan) * level
        idx = (secs(at) + np.arange(s.shape[1])) % self.n
        for c in range(2):
            np.add.at(self.x[c], idx, s[c])
        return self

    def done(self, lufs=-24.0):
        x = ring(self.x, ('hp', 35, .7))
        x = x * db(lufs - loudness(x))
        return limit(x, -3).astype(F32)


def sfft_len(n):
    from scipy import fft
    return 441 * fft.next_fast_len(-(-n // 441), real=True)      # whole 10 ms steps, see Song in sequencer.py


def amb_wind():
    b = Bed(28, 1)
    g = b.slow(.25, 1, gamma=1.3)
    b.air(.9, ('lp', 190, .6), env=.5 + .5 * g).air(.55, ('bp', 420, .6), env=g).air(.26, ('bp', 1050, .7), env=g ** 1.8)
    b.air(.07, ('hp', 3200, .7), ('lp', 8000, .7), env=g ** 2.5)
    b.air(.05, ('bp', 690, 22), env=b.slow(0, 1, (2, 3, 7), 3)).air(.03, ('bp', 1034, 26), env=b.slow(0, 1, (3, 4, 5), 4))   # a stay wire, humming
    return b.done(-25)


def amb_storm():
    b = Bed(30, 2)
    g = b.slow(.35, 1, (2, 3, 5, 8, 13), 1.1)
    b.air(1.0, ('lp', 130, .6), env=.6 + .4 * g).air(.8, ('bp', 360, .5), env=g).air(.5, ('bp', 950, .6), env=g ** 1.5)
    b.air(.22, ('bp', 2400, .7), env=g ** 2.2).air(.14, ('hp', 4500, .7), ('lp', 9500, .7), env=b.slow(0, 1, (5, 9, 17, 23), 2.2))   # salt on glass
    b.air(.07, ('bp', 840, 16), env=b.slow(0, 1, (3, 5, 7), 3))
    for at, pan in ((6.2, -.5), (21.5, .6)):
        b.put(at, sfx.thunder(b.r, 1), .55, pan, .8)
    for at in (3.1, 3.34, 11.2, 17.9, 18.2, 26.4):
        b.put(at, I.chain_long(0, .5, .7, b.r), .05, b.r.uniform(-.8, .8), .35)
    for at in (9.0, 24.3):
        b.put(at, I.groan(36, 2.0, .6, b.r), .10, b.r.uniform(-.5, .5), .4)
    return b.done(-22)


def amb_night():
    b = Bed(32, 3)
    g = b.slow(.2, 1, gamma=1.5)
    b.air(.8, ('lp', 150, .6), env=.6 + .4 * g).air(.22, ('bp', 480, .6), env=g).air(.02, ('hp', 5000, .7), env=.6)
    t = tt(b.n)
    for f, a in ((50, .10), (100, .085), (150, .03), (300, .016)):        # station mains, a long way off
        w = np.round(f * b.n / SR) * SR / b.n
        b.x += a * np.sin(2 * np.pi * w * t) * (.8 + .2 * np.sin(2 * np.pi * 3 * t * SR / b.n))
    for _ in range(26):                                                    # salt crust ticking as it cools
        s = modal(secs(.06), b.r.uniform(1600, 3600) * np.array([1, 1.6, 2.4]), [.6, .4, .2], [.03, .02, .012], b.r)
        b.put(b.r.uniform(0, 31), s, b.r.uniform(.02, .07), b.r.uniform(-.9, .9), .25)
    for at in (4.5, 13.2, 14.1, 23.8):
        b.put(at, sfx._drops(secs(.4), b.r, 2, 0, .2, 700, 1500, 1), .10, b.r.uniform(-.7, .7), .5)
    b.put(9.0, I.buoy(62, 3, .4, b.r), .09, -.6, .85).put(25.5, I.buoy(62, 3, .35, b.r), .07, -.6, .9)
    b.put(18.0, I.groan(40, 2.2, .5, b.r), .07, .5, .7)
    return b.done(-28)


def amb_town():
    b = Bed(32, 4)
    g = b.slow(.3, 1)
    b.air(.5, ('lp', 170, .6), env=.6 + .4 * g).air(.18, ('bp', 520, .6), env=g)
    for i in range(34):                                                    # neighbours
        who = b.r.choice(['oda', 'nan', 'brakka', 'ilse', 'jory', 'stroud'])
        b.put(b.r.uniform(0, 31), voices.babble(who, 50 + i, dry=True), b.r.uniform(.03, .09), b.r.uniform(-.9, .9), .72)
    for base in (5.0, 19.5):                                               # somebody is fixing something
        for k in range(5):
            b.put(base + k * .62 + b.r.normal(0, .02), I.anvil(72, .3, .5, b.r), .055, .55, .6)
    for _ in range(12):
        b.put(b.r.uniform(0, 31), I.wood(b.r.integers(52, 66), .2, .6, b.r), b.r.uniform(.05, .12), b.r.uniform(-.8, .8), .4)
    for at in (2.4, 11.6, 16.8, 27.2):                                     # boards and rope
        b.put(at, I.groan(b.r.integers(43, 50), .8, .5, b.r), .07, b.r.uniform(-.7, .7), .35)
    b.put(14.2, I.buoy_major(74, 2, .4, b.r), .05, -.5, .75)
    return b.done(-26)


def amb_water():
    b = Bed(28, 5)
    t = np.arange(b.n) / b.n
    for cyc, ph, lev in ((7, 0, 1.0), (5, .37, .8)):
        u = (t * cyc + ph) % 1
        sw = np.clip(u / .35, 0, 1) ** 2 * np.exp(-np.clip(u - .35, 0, None) / .22)
        b.air(.35 * lev, ('bp', 420, .6), env=.15 + sw).air(.28 * lev, ('bp', 1300, .6), env=.08 + sw ** 1.5).air(.10 * lev, ('bp', 3800, .7), env=.05 + np.roll(sw, secs(.25)) ** 2)
    b.air(.35, ('lp', 140, .6), env=b.slow(.5, 1))
    for _ in range(70):
        b.put(b.r.uniform(0, 27), sfx._drops(secs(.25), b.r, 3, 0, .12, 260, 1500, 1), b.r.uniform(.04, .16), b.r.uniform(-.9, .9))
    return b.done(-26)


def amb_rain():
    b = Bed(24, 6)
    g = b.slow(.6, 1, (2, 3, 5))
    b.air(.40, ('bp', 1500, .4), env=g).air(.34, ('hp', 2800, .6), ('lp', 9000, .7), env=g).air(.5, ('lp', 260, .6), env=.8)
    n = b.n
    for c in range(2):                                                     # individual drops on canvas and plate
        for _ in range(1500):
            k = b.r.integers(0, n)
            m = secs(b.r.uniform(.004, .014))
            f = b.r.uniform(900, 4200)
            tm = tt(m)
            s = np.sin(2 * np.pi * f * tm) * np.exp(-tm / b.r.uniform(.001, .004)) * b.r.uniform(.1, 1) ** 2 * 1.1
            np.add.at(b.x[c], (k + np.arange(m)) % n, s)
    for _ in range(40):
        b.put(b.r.uniform(0, 23), modal(secs(.12), b.r.uniform(500, 1200) * np.array([1, 1.6, 2.5]), [.6, .4, .2], [.07, .05, .03], b.r), b.r.uniform(.03, .10), b.r.uniform(-.8, .8))
    return b.done(-25)


def amb_machinery():
    b = Bed(24, 7)
    n, t = b.n, tt(b.n)
    f = lambda q: np.round(q * n / SR) * SR / n
    for q, a in ((49, .22), (98, .16), (147, .07), (196, .05), (294, .02)):
        b.x += a * np.sin(2 * np.pi * f(q) * t + q)
    stroke = f(.75)                                                        # the pump: lift, seat, sigh
    u = (stroke * t) % 1
    b.air(.30, ('bp', 300, .7), env=.2 + np.exp(-((u - .25) / .12) ** 2)).air(.12, ('bp', 2300, .7), env=np.exp(-np.clip(u - .55, 0, None) / .08) * (u > .55) + .05)
    b.air(.4, ('lp', 120, .6), env=.8)
    k = int(round(stroke * n / SR))
    for i in range(k):
        at = (i + .02) / stroke
        b.put(at, I.hull_tom(38, .4, .7, b.r), .20, -.2, .3).put(at + .5 / stroke, I.wood(48, .2, .6, b.r), .16, .25, .3)
        if i % 4 == 3:
            b.put(at + .25 / stroke, modal(secs(.25), 640 * np.array([1, 1.7, 2.6]), [.5, .4, .2], [.14, .1, .06], b.r), .08, .6, .4)
    b.put(13.0, I.groan(33, 3, .6, b.r), .10, 0, .5)
    return b.done(-25)


BEDS = dict(amb_wind=amb_wind, amb_storm=amb_storm, amb_night=amb_night, amb_town=amb_town, amb_water=amb_water, amb_rain=amb_rain, amb_machinery=amb_machinery)
