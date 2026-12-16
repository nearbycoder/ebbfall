"""Radio murmurs. Formant-synthesised babble from an invented phoneme set: the cadence of a person talking two rooms away.

Every character has a throat (pitch, tract length, breath, tremor), a way of talking (rate, melody, how sentences end) and a
radio. Nothing here is language, in any language.
"""
import zlib

import numpy as np

from dsp import *

# (F1, F2, F3) for an average adult tract; scaled per character
VOWELS = dict(a=(730, 1150, 2500), e=(530, 1750, 2500), i=(320, 2150, 2900), o=(500, 900, 2450), u=(340, 820, 2300), y=(470, 1300, 2450), w=(620, 1400, 2500))
CLOSED = dict(stop=(280, 1500, 2600), nasal=(260, 1150, 2250), fric=(330, 1650, 2700), glide=(300, 900, 2300), none=None)

# base Hz, melody range in semitones, syllables per second, tract scale, breath, tremor, clip length, cadence, radio band, radio dirt
CAST = dict(
    oda=dict(f0=158, span=4.5, rate=4.0, tract=1.06, breath=.16, trem=.15, length=1.25, cadence='dry', band=(360, 3000), dirt=1.0, fry=.35, vowels='ayoewy'),
    jory=dict(f0=176, span=8.5, rate=7.2, tract=1.10, breath=.10, trem=.05, length=1.0, cadence='lift', band=(420, 3300), dirt=1.35, fry=0, vowels='aieyae'),
    brakka=dict(f0=84, span=2.6, rate=2.7, tract=.86, breath=.12, trem=.05, length=1.05, cadence='drop', band=(260, 2500), dirt=1.2, fry=.5, vowels='ouoawu'),
    ilse=dict(f0=208, span=4.2, rate=5.4, tract=1.16, breath=.18, trem=.04, length=1.15, cadence='clipped', band=(380, 3400), dirt=.8, fry=0, vowels='ieyeai'),
    nan=dict(f0=182, span=6.0, rate=3.4, tract=1.08, breath=.30, trem=1.0, length=1.35, cadence='roll', band=(340, 2700), dirt=1.1, fry=.3, vowels='aowaey'),
    lyle=dict(f0=192, span=2.2, rate=4.3, tract=1.12, breath=.22, trem=.02, length=1.35, cadence='level', band=(240, 4200), dirt=.35, fry=.05, vowels='yeoeay'),
    stroud=dict(f0=112, span=8.0, rate=4.2, tract=.92, breath=.08, trem=.06, length=1.3, cadence='parade', band=(280, 3300), dirt=.7, fry=.1, vowels='aoaewo'),
    dispatch=dict(f0=224, span=3.0, rate=5.8, tract=1.18, breath=.06, trem=0, length=1.1, cadence='steps', band=(520, 2800), dirt=1.6, fry=0, vowels='eiyiea'),
)
CR = 400            # control rate


def _contour(cad, k, n, r):
    """Melody target for syllable k of n, in -1..1."""
    u = k / max(1, n - 1)
    if cad == 'dry':
        return .35 - .9 * u + .15 * (k % 2) + r.uniform(-.15, .15)
    if cad == 'lift':
        return r.uniform(-.7, .7) + .5 * (u > .75)
    if cad == 'drop':
        return .4 - 1.2 * u + r.uniform(-.1, .1)
    if cad == 'clipped':
        return (.45 if k % 3 == 0 else -.1) - .35 * u + r.uniform(-.1, .1)
    if cad == 'roll':
        return .7 * np.sin(u * np.pi * 1.6 + r.uniform(0, .6)) - .3 * u
    if cad == 'level':
        return .15 - .3 * u + r.uniform(-.08, .08)
    if cad == 'parade':
        return .8 * np.sin(u * np.pi) - .5 * (u > .85) + .3 * (k % 2) + r.uniform(-.1, .1)
    return (.5, .5, -.5, 0, 0, -.5)[k % 6]


def babble(name, variant, dry=False):
    c = CAST[name]
    r = np.random.default_rng(zlib.crc32(name.encode()) + 977 * variant)
    total = c['length'] * r.uniform(.82, 1.2)
    syl = max(2, int(round(total * c['rate'])))
    d = r.uniform(.7, 1.3, syl)
    if c['cadence'] in ('dry', 'drop', 'roll', 'parade'):
        d[-1] *= 1.6                               # lean on the last syllable
    if c['cadence'] == 'steps':
        d[:] = 1
    d *= total / d.sum()
    m = int(total * CR) + int(.12 * CR)
    F = np.zeros((4, m))
    amp, fr, f0, cut = np.zeros(m), np.zeros(m), np.zeros(m), np.zeros(m)
    t = 0.0
    prev = VOWELS[r.choice(list(c['vowels']))]
    keys_t, keys_F, keys_a, keys_p = [0], [prev], [0], [_contour(c['cadence'], 0, syl, r)]
    bursts = []
    for k in range(syl):
        v = VOWELS[r.choice(list(c['vowels']))]
        kind = r.choice(['stop', 'nasal', 'fric', 'glide', 'none'], p=[.30, .22, .16, .20, .12])
        L = d[k]
        p = _contour(c['cadence'], k, syl, r)
        hold = min({'stop': .052, 'nasal': .055, 'fric': .070, 'glide': .020, 'none': 0}[kind], L * .34)   # how long the mouth stays closed
        on = hold + min(.040, L * .22)
        if kind != 'none':
            for q in (.006, hold):
                keys_t.append(t + q)
                keys_F.append(tuple(.6 * np.array(CLOSED[kind]) + .4 * np.array(prev)))
                keys_a.append({'stop': .0, 'nasal': .30, 'fric': .05, 'glide': .40}[kind])
                keys_p.append(p * .6 + keys_p[-1] * .4)
            if kind == 'stop':
                bursts.append((t + hold - .006, kind, L))
            elif kind == 'fric':
                bursts.append((t + .004, kind, L))
        stress = 1.0 if k % 2 == 0 else .72
        for q, a in ((on, .95), (max(on + .01, L * .6), 1.0), (max(on + .02, L * .9), .5)):
            keys_t.append(t + q)
            keys_F.append(v)
            keys_a.append(a * stress * r.uniform(.85, 1.05))
            keys_p.append(p + (.12 if q == on else 0))
        prev = v
        t += L
        if r.random() < .12 and 0 < k < syl - 1:     # a breath between thoughts
            keys_t.append(t)
            keys_F.append(prev)
            keys_a.append(.05)
            keys_p.append(p)
    keys_t.append(t + .05)
    keys_F.append(prev)
    keys_a.append(0)
    keys_p.append(keys_p[-1] - .25)
    tc = np.arange(m) / CR
    kt = np.maximum.accumulate(np.array(keys_t) + np.arange(len(keys_t)) * 1e-6)
    kF = np.array(keys_F)
    smooth = signal.windows.hann(int(CR * .035) | 1)
    smooth /= smooth.sum()
    sm = lambda x: np.convolve(np.pad(x, len(smooth) // 2, mode='edge'), smooth, 'valid')
    lips = np.hanning(7)[1:-1] / np.hanning(7).sum()          # loudness moves faster than the tongue
    for i in range(3):
        F[i] = sm(np.interp(tc, kt, kF[:, i])) * c['tract']
    F[3] = 3500 * c['tract']
    amp = np.convolve(np.interp(tc, kt, keys_a), lips, 'same')
    melody = np.interp(tc, kt, keys_p)
    if c['cadence'] != 'steps':
        melody = sm(sm(melody))
    f0 = c['f0'] * 2 ** (melody * c['span'] / 12 / 1.0 * .5)
    f0 *= 1 + .006 * sm(r.standard_normal(m)) * 3
    f0 *= 1 + .028 * c['trem'] * np.sin(2 * np.pi * 5.6 * tc + r.uniform(0, 6))
    amp *= 1 + .18 * c['trem'] * np.sin(2 * np.pi * 5.6 * tc)
    # additive voice: each harmonic follows the moving formants
    n = int(m * SR / CR)
    ta = np.arange(n) / SR
    up = lambda x: np.interp(ta, tc, x)
    fa = up(f0)
    ph = 2 * np.pi * np.cumsum(fa) / SR
    if c['fry']:                                    # creak: every other glottal pulse weaker toward the end
        creak = c['fry'] * np.clip((ta / (n / SR) - .55) / .4, 0, 1)
    else:
        creak = 0
    x = np.zeros(n)
    BW = (90, 120, 170, 260)
    G = (1.0, .95, .62, .3)
    for h in range(1, min(60, int(4600 / f0.min())) + 1):
        fk = h * f0
        a = np.zeros(m)
        for i in range(4):
            a += G[i] / np.sqrt(1 + ((fk - F[i]) / (BW[i] / 2 * (1 + c['breath']))) ** 2)
        a += .012
        a *= h ** -.42 * np.clip((4800 - fk) / 800, 0, 1)
        x += np.sin(h * ph + .4 * h % 6.28) * up(a * amp)
    x *= 1 - creak * .7 * (np.sin(ph / 2) > 0)
    nz = noise(n, r)
    breath = filt(nz, ('bp', 1500 * c['tract'], .6)) * up(amp) * c['breath'] * .16 * (1 + .6 * np.sin(ph))
    x = x / np.max(np.abs(x)) + breath
    for at, kind, L in bursts:
        k = int(at * SR)
        if kind == 'stop':
            b = int(.014 * SR)
            s = filt(noise(b, r), ('bp', r.choice([900, 1800, 3000]), 1.1)) * np.exp(-np.arange(b) / SR / .005) * 1.1
        else:
            b = int(min(.085, L * .5) * SR)
            s = filt(noise(b, r), ('bp', r.choice([2300, 3400]), .9)) * np.hanning(b) * .42
        e = min(b, n - k)
        x[k:k + e] += s[:e]
    if dry:
        return _n(x)
    return _n(radio(x, r, *c['band'], c['dirt']))


def radio(x, r, lo, hi, dirt):
    """Handset: narrow band, hard-working microphone, carrier noise that only exists while somebody is talking."""
    y = filt(x, ('hp', lo, .7), ('hp', lo, .7), ('lp', hi, .8), ('lp', hi, .7), ('peak', (lo * hi) ** .5 * 1.25, .9, 4))
    y = filt(y, ('hs', 1500, .7, 4))
    y = y / np.max(np.abs(y))
    y = saturate(y, 1.2 + 1.5 * dirt)
    env = signal.filtfilt(*signal.butter(1, 12 / (SR / 2)), np.abs(y))
    env = np.clip(env / (env.max() + 1e-9), 0, 1)
    hiss = filt(noise(len(x), r), ('bp', 1900, .5), ('hp', lo, .7), ('lp', hi, .7))
    y = y + hiss * (.010 + .035 * dirt * (1 - env) * (env > .015))
    for _ in range(r.poisson(2.2 * dirt)):           # static ticks
        k = r.integers(0, len(x) - 200)
        y[k:k + 120] += filt(noise(120, r), ('hp', 900, .7)) * np.exp(-np.arange(120) / 20) * .10 * dirt
    y = filt(y, ('hp', lo, .7), ('lp', hi, .7), ('lp', hi * 1.15, .7))
    return fade(y, .004, .03)


def clicks(variant):
    """The Marshal never speaks on air. They key the handset: a click, two clicks, a held breath of carrier."""
    r = np.random.default_rng(4242 + variant)
    pattern = [(0,), (0, .16), (0, .13, .26), (0, .30), (0, .11), (0, .2, .31)][variant - 1]
    n = secs(.55)
    x = np.zeros(n)
    for at in pattern:
        k = secs(at)
        m = secs(.075)
        s = filt(noise(m, r), ('bp', 1600, .8)) * np.concatenate([np.linspace(0, 1, 60), np.ones(m - 60)]) * np.where(np.arange(m) < m * .7, 1, np.exp(-(np.arange(m) - m * .7) / 180)) * .35
        s[:700] += modal(700, np.array([760, 1420, 2300]), [.7, .5, .25], [.02, .014, .01], r)
        x[k:k + m] += s
    return _n(filt(saturate(x, 2.4), ('hp', 380, .7), ('lp', 3200, .7)))


def _n(x):
    return x / (np.max(np.abs(x)) + 1e-9)


def render(name, variant):
    return clicks(variant) if name == 'marshal' else babble(name, variant)


NAMES = ['marshal'] + list(CAST)
