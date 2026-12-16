"""EBBFALL's orchestra. Every player is synthesised here: strings under tension, air columns, reeds, and a lot of ship's steel.

An instrument is f(midi, dur_seconds, velocity 0..1, rng) -> mono (n,) or stereo (2, n). Tails are included, so the
returned array is usually longer than dur.
"""
import numpy as np
from dsp import *


def _vib(n, rng, rate=5.2, cents=9, delay=0.35, rise=0.5):
    """Vibrato that arrives after the note has settled, with human unevenness in rate and depth."""
    t = tt(n)
    r = rate * (1 + drift(n, rng, 1.5, 0.06))
    d = cents * np.clip((t - delay) / rise, 0, 1) * (1 + drift(n, rng, 1.2, 0.25))
    return d * np.sin(2 * np.pi * np.cumsum(r) / SR + rng.uniform(0, 6.28))


def _f(midi, n, cents):
    return float(hz(midi)) * 2.0 ** (cents / 1200)


def _ensemble(n, voices, rng, render, width=0.8):
    out = np.zeros((2, n))
    for i in range(voices):
        p = 0 if voices == 1 else width * (2 * i / (voices - 1) - 1)
        # Uneven levels: equal voices a few cents apart would cancel each other out completely now and then.
        out += stereo(render(i), p) * (1.0 if i == 0 else 0.55 if voices < 4 else 0.8)
    return out / np.sqrt(voices)


# ---------------------------------------------------------------- plucked and hammered strings
_WOOD = [(105, 4, 5), (212, 5, 4), (398, 4, 2.5), (2600, 1.0, -3)]


def cittern(midi, dur, vel, rng):
    """Double-course wire strings on a wooden body: the Freeholds' instrument. Melody and strum."""
    ring_t = min(3.4, 1.3 + dur)
    a = ks_string(midi, ring_t, vel, rng, t60=3.6 * 2 ** ((55 - midi) / 24), tone=0.52, pick=0.14)
    b = ks_string(midi + 0.055 + rng.uniform(-.015, .015), ring_t, vel * 0.9, rng, t60=3.1 * 2 ** ((55 - midi) / 24), tone=0.46, pick=0.17)
    n = len(a)
    k = secs(0.004 + rng.random() * 0.005)
    x = a + 0.8 * np.concatenate([np.zeros(k), b[:-k]])
    tick = band_noise(secs(0.012), rng, 3200, 1.2) * np.linspace(1, 0, secs(0.012)) ** 2 * 0.05 * vel
    x[:len(tick)] += tick
    x = filt(x, *[('peak', *p) for p in _WOOD], ('lp', 7600, 0.6))
    rel = secs(min(ring_t, dur + 0.05))
    e = np.ones(n)
    e[rel:] = np.exp(-np.arange(n - rel) / SR / 0.16)
    return fade(x * e, 0.0004, 0.05) * (0.35 + 0.65 * vel) * 0.5


def cittern_let(midi, dur, vel, rng):
    """The same, allowed to ring."""
    return cittern(midi, max(dur, 2.4), vel, rng)


def dulcimer(midi, dur, vel, rng):
    """Hammered wire: soft felt hammers, long shimmer, slight double-string beating."""
    n = secs(min(4.5, 1.6 + dur))
    f = float(hz(midi))
    k = np.arange(1, min(26, int(11000 / f)) + 1)
    B = 0.00022
    fr = k * f * np.sqrt(1 + B * k * k)
    amp = np.sin(np.pi * k * 0.11) / k ** 0.75 * np.exp(-(k * f) / (900 + 3200 * vel))
    t60 = 4.2 * (261 / f) ** 0.35 / (1 + (fr / 2600) ** 1.1)
    x = modal(n, fr, amp, t60, rng, split=0.9)
    x = x + 0.6 * modal(n, fr * 2 ** (3.2 / 1200), amp, t60 * 0.75, rng, split=0.5)
    x = strike(x, 0.75, 1.6)
    x = filt(x, ('peak', 190, 2, 3), ('peak', 420, 2, 2), ('hp', f * 0.7, 0.7))
    return fade(x, 0.0008, 0.2) / np.max(np.abs(x)) * (0.3 + 0.7 * vel)


def harp_bass(midi, dur, vel, rng):
    """Big gut string on a hull: the walking bass."""
    n = secs(min(3.0, dur + 0.5))
    f = float(hz(midi))
    k = np.arange(1, 22)
    fr = k * f * np.sqrt(1 + 0.00012 * k * k)
    amp = np.sin(np.pi * k * 0.21) / k ** 0.9 * np.exp(-(k * f) / (420 + 900 * vel))
    t60 = 2.6 / (1 + (fr / 520) ** 0.9)
    x = modal(n, fr, amp, t60, rng, split=0.25)
    thumb = filt(noise(secs(0.03), rng), ('lp', 700, 0.7)) * np.linspace(1, 0, secs(0.03)) ** 2
    x[:len(thumb)] += thumb * 0.05 * vel
    e = np.ones(n)
    r = secs(min(dur, n / SR - 0.05))
    e[r:] = np.exp(-np.arange(n - r) / SR / 0.09)
    x = saturate(x / np.max(np.abs(x)) * e, 1.6)
    return fade(x, 0.001, 0.05) * (0.4 + 0.6 * vel)


# ---------------------------------------------------------------- driven bass
def winch(midi, dur, vel, rng):
    """Motor-driven bass: harmonics open on the attack and close like a belt taking load. Combat ostinatos."""
    n = secs(dur + 0.08)
    f = _f(midi, n, drift(n, rng, 2, 2))
    t = tt(n)
    br = 0.80 + (0.10 + 0.05 * vel) * np.exp(-t / 0.13)
    k = np.arange(1, 40)
    spec = k ** -0.45 * formant(k * float(hz(midi)), [(95, 120, .8), (340, 300, 1.0), (820, 600, 0.8)], 0.25)
    e = adsr(n, 0.003, 0.16, 0.62, 0.07)
    x = harmonic(f, spec, e, np.clip(br, 0, .97), rng.random())
    x += 0.35 * harmonic(f * 1.0045, spec, e, np.clip(br, 0, .95), rng.random())
    x = x / np.max(np.abs(x))
    return saturate(x, 1.8) * (0.45 + 0.55 * vel)


def sub(midi, dur, vel, rng):
    """Almost a sine: the weight of water."""
    n = secs(dur + 0.15)
    f = _f(midi, n, drift(n, rng, 1, 1.5))
    e = adsr(n, min(0.06, dur / 4), 0.3, 0.8, 0.14)
    return harmonic(f, np.array([1, 0.22, 0.10, 0.03]), e, None, 0) * (0.5 + 0.5 * vel)


# ---------------------------------------------------------------- brass
_HORN = [(330, 260, 0.9), (620, 420, 1.0), (1150, 700, 0.55), (2300, 1400, 0.16)]


def _brass(midi, dur, vel, rng, att, rel, peak, voices, peaks, swell=False, vib=5):
    n = secs(dur + rel)
    f0 = float(hz(midi))
    k = np.arange(1, min(48, int(9000 / f0)) + 1)
    t = tt(n)

    def one(i):
        r = np.random.default_rng(rng.integers(1 << 30))
        a = att * r.uniform(0.85, 1.2)
        if swell:
            x = np.clip(t / max(dur, 0.05), 0, 1)
            e = 0.12 + 0.88 * np.sin(np.pi * np.clip(x * 0.62 + 0.0, 0, 1)) ** 1.6
            e *= adsr(n, a, 0.1, 1.0, rel)
        else:
            e = adsr(n, a, 0.35, 0.74, rel)
        scoop = -45 * np.exp(-t / (0.03 + 0.05 * att)) * (0.5 + 0.5 * r.random())
        c = r.uniform(-5, 5) + scoop + drift(n, r, 2.5, 4) + _vib(n, r, 4.9, vib, 0.5, 0.8)
        br = np.clip((0.50 + 0.12 * f0 / 220) + (peak * (0.35 + 0.65 * vel)) * e ** 1.3, 0, 0.955)
        spec = formant(k * f0, peaks, 0.10) * np.exp(1j * r.uniform(-.4, .4, len(k)))
        s = harmonic(f0 * 2 ** (c / 1200), spec, e, br, r.random())
        air = band_noise(n, r, 1400, 0.8, 1) * e ** 2 * 0.012
        return s / (np.max(np.abs(s)) + 1e-9) + air
    return fade(_ensemble(n, voices, rng, one, 0.55), 0.001, 0.02) * (0.35 + 0.65 * vel)


def low_brass(midi, dur, vel, rng):
    """Foghorn section: slow swells, the sound of something very large moving."""
    return _brass(midi, dur, vel, rng, 0.16 + 0.12 * (1 - vel), 0.35, 0.34, 3, _HORN, swell=dur > 1.6)


def horn(midi, dur, vel, rng):
    """Solo melodic horn, warm and round."""
    return _brass(midi, dur, vel, rng, 0.055, 0.22, 0.26, 2, [(390, 240, 1.0), (760, 420, 0.7), (1500, 900, 0.18)], vib=8)


def muted(midi, dur, vel, rng):
    """Officers' brass: nasal, pressed, a little smug."""
    return _brass(midi, dur, vel, rng, 0.028, 0.12, 0.40, 2, [(620, 300, 0.7), (1350, 520, 1.0), (2500, 900, 0.35)], vib=4)


def stab(midi, dur, vel, rng):
    """Short hard section chord tone."""
    return _brass(midi, min(dur, 0.6), vel, rng, 0.014, 0.16, 0.42, 3, _HORN + [(1900, 900, 0.3)], vib=0)


# ---------------------------------------------------------------- bowed strings
_FIDDLE = [(280, 90, 1.0), (460, 120, 1.1), (700, 180, .7), (1050, 350, .55), (2450, 900, .62), (4200, 1400, .12)]
_CELLO = [(110, 60, 1.0), (200, 90, 1.1), (330, 140, .8), (620, 300, .5), (1500, 700, .34), (2500, 900, .15)]


def _bow(midi, dur, vel, rng, voices, peaks, att, rel, vibc, width, scratch=0.02, detune=7):
    n = secs(dur + rel)
    f0 = float(hz(midi))
    k = np.arange(1, min(60, int(12000 / f0)) + 1)

    def one(i):
        r = np.random.default_rng(rng.integers(1 << 30))
        e = adsr(n, att * r.uniform(.8, 1.25), 0.3, 0.86, rel) * (1 + 0.08 * drift(n, r, 3, 1))
        c = r.uniform(-detune, detune) * (voices > 1) + drift(n, r, 3, 3) + _vib(n, r, r.uniform(5.0, 5.9), vibc, 0.12 + 0.1 * r.random(), 0.35)
        spec = k ** -0.55 * formant(k * f0, peaks, 0.14) * np.exp(1j * r.uniform(-.6, .6, len(k)))
        br = np.clip(0.895 + 0.075 * vel * e, 0, 0.985)
        s = harmonic(f0 * 2 ** (c / 1200), spec, e, br, r.random())
        s /= np.max(np.abs(s)) + 1e-9
        bite = np.exp(-tt(n) / 0.05) * 2.2 + 1
        return s + band_noise(n, r, min(5200, 2100 + f0), 0.7, 1) * e * scratch * bite
    return fade(_ensemble(n, voices, rng, one, width), 0.001, 0.02) * (0.35 + 0.65 * vel)


def fiddle(midi, dur, vel, rng):
    """One bow, close. Slides a little into longer notes."""
    return _bow(midi, dur, vel, rng, 1, _FIDDLE, 0.035, 0.09, 13, 0, 0.022)


def cello(midi, dur, vel, rng):
    return _bow(midi, dur, vel, rng, 2, _CELLO, 0.07, 0.2, 11, 0.25, 0.018, 4)


def strings(midi, dur, vel, rng):
    """Section sustain."""
    return _bow(midi, dur, vel, rng, 6, _FIDDLE if midi > 57 else _CELLO, 0.22, 0.45, 12, 0.9, 0.012, 9)


def spicc(midi, dur, vel, rng):
    """Short off-the-string section notes for ostinatos."""
    return _bow(midi, min(dur, 0.16), vel, rng, 4, _FIDDLE if midi > 57 else _CELLO, 0.008, 0.09, 0, 0.7, 0.05, 8)


def tremolo(midi, dur, vel, rng):
    """Nervous unmeasured bowing."""
    x = strings(midi, dur, vel, rng)
    n = x.shape[-1]
    r = 11.5 * (1 + drift(n, rng, 3, 0.07))
    m = 0.55 + 0.45 * np.abs(np.sin(np.pi * np.cumsum(r) / SR))
    return x * m


# ---------------------------------------------------------------- air
def concertina(midi, dur, vel, rng):
    """Two reeds a few cents apart, pushed by a bellows."""
    n = secs(dur + 0.07)
    f0 = float(hz(midi))
    k = np.arange(1, min(30, int(9000 / f0)) + 1)
    t = tt(n)
    bell = 1 + 0.06 * drift(n, rng, 2, 1) + 0.10 * np.sin(np.pi * np.clip(t / max(dur, .1), 0, 1))
    e = adsr(n, 0.028, 0.2, 0.9, 0.06) * bell
    src = np.where(k % 2 == 1, 1.0, 0.7) / k ** 0.25
    spec = src * formant(k * f0, [(480, 400, .8), (1150, 600, 1.0), (2300, 1000, .42), (3600, 1200, .12)], .16)
    out = np.zeros((2, n))
    for d, p in ((-3.2, -0.35), (3.6, 0.35)):
        c = d + drift(n, rng, 1.5, 1.2) - 14 * np.exp(-t / 0.025)
        s = harmonic(f0 * 2 ** (c / 1200), spec * np.exp(1j * rng.uniform(-.5, .5, len(k))), e, np.clip(.80 + .09 * vel * e, 0, .95), rng.random())
        out += stereo(s / (np.max(np.abs(s)) + 1e-9), p)
    clack = band_noise(secs(0.014), rng, 1900, 1.5) * np.linspace(1, 0, secs(0.014)) ** 2 * 0.02
    out[:, :len(clack)] += clack
    return fade(out, 0.001, 0.01) * (0.4 + 0.6 * vel) * 0.75


def whistle(midi, dur, vel, rng, grace=0):
    """Wooden whistle with breath and a small chiff; longer notes bloom into vibrato."""
    n = secs(dur + 0.06)
    f0 = float(hz(midi))
    t = tt(n)
    e = adsr(n, 0.03, 0.25, 0.88, 0.055)
    c = _vib(n, rng, 5.0, 16, 0.28, 0.5) + drift(n, rng, 3, 3) - 35 * np.exp(-t / 0.018)
    if grace:
        c = c + grace * 100 * (t < 0.055)
    trem = 1 + 0.10 * np.sin(2 * np.pi * 5.0 * t + 1) * np.clip((t - .3) / .5, 0, 1)
    s = harmonic(f0 * 2 ** (c / 1200), np.array([1, .30 + .15 * vel, .13, .05, .025]), e * trem, None, rng.random())
    br = band_noise(n, rng, f0 * 2.0, 3.0, 1) * 0.035 + band_noise(n, rng, 3800, .8, 1) * 0.012
    chiff = band_noise(n, rng, f0 * 3, 2.5, 1) * np.exp(-t / 0.02) * 0.10
    return fade(s + (br + chiff) * e, 0.001, 0.01) * (0.4 + 0.6 * vel) * 0.8


def choir(midi, dur, vel, rng, vowel='oo'):
    """Wordless crew. Seven voices, none of them trained."""
    n = secs(dur + 0.5)
    f0 = float(hz(midi))
    low = midi < 60
    V = {'oo': [(320, 90, 1), (800, 130, .35), (2300, 300, .06)], 'ah': [(650, 120, 1), (1080, 150, .65), (2450, 260, .16), (3300, 300, .08)],
         'oh': [(450, 100, 1), (820, 120, .6), (2400, 280, .09)]}[vowel]
    if not low:
        V = [(a * 1.15, b, g) for a, b, g in V]
    k = np.arange(1, min(40, int(7000 / f0)) + 1)

    def one(i):
        r = np.random.default_rng(rng.integers(1 << 30))
        e = adsr(n, 0.28 * r.uniform(.7, 1.4), 0.4, 0.9, 0.5)
        c = r.uniform(-11, 11) + drift(n, r, 4, 6) + _vib(n, r, r.uniform(4.6, 5.8), 14, 0.2, 0.6) - 40 * np.exp(-tt(n) / 0.07)
        w = [(a * r.uniform(.95, 1.05), b, g) for a, b, g in V]
        s = harmonic(f0 * 2 ** (c / 1200), k ** -0.75 * formant(k * f0, w, 0.02) * np.exp(1j * r.uniform(-1, 1, len(k))), e, np.clip(.86 + .1 * vel * e, 0, .97), r.random())
        return s / (np.max(np.abs(s)) + 1e-9) + band_noise(n, r, 2600, .7, 1) * e * .006
    return fade(_ensemble(n, 7, rng, one, 0.95), 0.001, 0.02) * (0.35 + 0.65 * vel)


def choir_ah(midi, dur, vel, rng):
    return choir(midi, dur, vel, rng, 'ah')


def choir_oh(midi, dur, vel, rng):
    return choir(midi, dur, vel, rng, 'oh')


# ---------------------------------------------------------------- tuned steel
def buoy(midi, dur, vel, rng):
    """Channel-marker bell. Minor-third tierce sits inside Dorian harmony; slow beating from an uneven casting."""
    n = secs(5.5)
    f = float(hz(midi))
    ratio = np.array([0.5, 1.0, 1.2, 1.5, 2.0, 2.52, 2.67, 3.01, 4.1, 5.3])
    amp = np.array([.55, .85, .42, .16, .9, .16, .2, .34, .18, .08]) * np.exp(-np.arange(10) * (1 - vel) * .28)
    t60 = np.array([6.0, 4.2, 3.4, 2.2, 2.8, 1.3, 1.2, 1.0, .6, .35]) * (440 / f) ** .3
    x = strike(modal(n, f * ratio, amp, t60, rng, split=1.1), 0.6, 1.2)
    return fade(x / np.max(np.abs(x)), 0.0005, 0.4) * (0.3 + 0.7 * vel)


def buoy_major(midi, dur, vel, rng):
    """Same bell recast with a major tierce, for the bright modes."""
    n = secs(5.5)
    f = float(hz(midi))
    ratio = np.array([0.5, 1.0, 1.26, 1.5, 2.0, 2.52, 3.0, 4.1, 5.3])
    amp = np.array([.5, .85, .30, .2, .9, .14, .34, .18, .08]) * np.exp(-np.arange(9) * (1 - vel) * .28)
    t60 = np.array([6.0, 4.2, 2.8, 2.2, 2.8, 1.2, 1.0, .6, .35]) * (440 / f) ** .3
    x = strike(modal(n, f * ratio, amp, t60, rng, split=1.0), 0.6, 1.2)
    return fade(x / np.max(np.abs(x)), 0.0005, 0.4) * (0.3 + 0.7 * vel)


def glass(midi, dur, vel, rng):
    """Lamp-glass struck with a fingernail: near-sine with a short bright edge. Night work."""
    n = secs(min(5, 1.8 + dur))
    f = float(hz(midi))
    x = modal(n, f * np.array([1, 2.0, 2.76, 5.40, 8.2]), np.array([1, .12, .22 * vel, .10 * vel, .03]), np.array([3.4, 1.6, 1.1, .35, .15]) * (500 / f) ** .3, rng, split=.7)
    return fade(strike(x, .5, 1.0), 0.0008, .3) / np.max(np.abs(x)) * (.3 + .7 * vel)


def bowed_plate(midi, dur, vel, rng):
    """A bow drawn down the edge of a steel plate: slow bloom, singing upper modes, gentle beating."""
    n = secs(dur + 1.6)
    f = float(hz(midi))
    t = tt(n)
    out = np.zeros((2, n))
    for r, a, p, lag in ((1, 1, 0, 0), (2.0, .34, -.5, .12), (2.756, .20, .6, .25), (4.0, .09, -.7, .4), (5.404, .05, .5, .55)):
        if f * r > 7000:
            continue
        at = min(.9, dur * .45) * (1 + lag)
        e = np.clip(t / at, 0, 1) ** 1.7
        e *= np.where(t < dur, 1, np.exp(-(t - dur) / .5))
        for d in (-1, 1):
            c = d * 1.8 + drift(n, rng, 1, 2)
            s = np.sin(2 * np.pi * np.cumsum(f * r * 2 ** (c / 1200)) / SR + rng.uniform(0, 6.28))
            out += stereo(s * e * a * .5 * (1 + .12 * drift(n, rng, 2, 1)), np.clip(p + d * .25, -1, 1))
        rosin = band_noise(n, rng, f * r, 28, 1) * e * a * .05
        out += stereo(rosin, p)
    return fade(out, .005, .25) * (.35 + .65 * vel)


# ---------------------------------------------------------------- hull percussion. midi is ignored unless noted
_HULL = np.array([1, 1.58, 2.14, 2.65, 3.16, 3.6, 4.23, 5.1, 6.4, 7.9, 9.7])


def hull_kick(midi, dur, vel, rng):
    """Boot on the keel: low thump with a pitch drop and a little plate."""
    n = secs(.55)
    t = tt(n)
    f = 46 + 62 * np.exp(-t / .028)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * decay(n, .42)
    plate = modal(n, 118 * _HULL[:7] * rng.uniform(.99, 1.01), [.22, .2, .14, .1, .08, .05, .04], [.22, .18, .15, .12, .1, .08, .06], rng)
    click = filt(noise(n, rng), ('bp', 1900, .7)) * np.exp(-t / .004) * .25
    return fade(saturate(body + plate + click * vel, 1.5), .0005, .05) * (.3 + .7 * vel)


def hull_tom(midi, dur, vel, rng):
    """Fist on a tank side. midi picks the size."""
    n = secs(.9)
    t = tt(n)
    f0 = float(hz(midi))
    f = f0 * (1 + .35 * np.exp(-t / .03))
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * decay(n, .55)
    plate = modal(n, f0 * _HULL * rng.uniform(.992, 1.008), [.0, .30, .24, .20, .13, .10, .08, .05, .035, .02, .012], [.5, .42, .36, .3, .25, .2, .17, .13, .1, .07, .05], rng, split=2)
    slap = filt(noise(n, rng), ('bp', 1200, .6)) * np.exp(-t / .008) * .22
    return fade(saturate(body * .8 + plate + slap * vel, 1.3), .0005, .05) * (.3 + .7 * vel)


def plate(midi, dur, vel, rng):
    """Slack deck plate: the backbeat. Clang is damped quickly so it reads as a snare."""
    n = secs(.6)
    t = tt(n)
    fr = 186 * np.array([1, 1.71, 2.32, 3.05, 3.9, 4.7, 5.9, 7.3, 9.1, 11.2]) * rng.uniform(.985, 1.015, 10)
    m = modal(n, fr, [.5, .42, .36, .28, .24, .18, .14, .1, .07, .05], [.22, .2, .17, .15, .13, .11, .09, .07, .06, .05], rng, split=3)
    rattle = filt(noise(n, rng), ('hp', 900, .7), ('lp', 5800, .7), ('peak', 2300, 1, 4)) * (np.exp(-t / .045) * .34 + np.exp(-t / .006) * .35)
    x = m * .7 + rattle
    return fade(saturate(x, 1.4), .0004, .04) * (.25 + .75 * vel)


def chain(midi, dur, vel, rng):
    """Chain shaken once: a cluster of tiny link impacts. The hi-hat."""
    n = secs(.16)
    x = np.zeros(n)
    for _ in range(9):
        k = int(abs(rng.normal(0, .016)) * SR)
        m = secs(.03)
        if k + m >= n:
            continue
        fr = rng.uniform(2600, 7800, 3)
        x[k:k + m] += modal(m, fr, rng.uniform(.3, 1, 3), [.022, .018, .012], rng) * rng.uniform(.3, 1)
    x += filt(noise(n, rng), ('hp', 5200, .7), ('lp', 10500, .7)) * np.exp(-tt(n) / .018) * .30
    return fade(x / (np.max(np.abs(x)) + 1e-9), .0006, .03) * (.2 + .8 * vel)


def chain_long(midi, dur, vel, rng):
    """Chain let go: half a second of links settling."""
    n = secs(.7)
    x = np.zeros(n)
    for _ in range(46):
        k = int(rng.random() ** 1.6 * .5 * SR)
        m = secs(.04)
        fr = rng.uniform(1900, 7000, 3)
        x[k:k + m] += modal(m, fr, rng.uniform(.3, 1, 3), [.03, .022, .014], rng) * rng.uniform(.2, 1) * (1 - k / n)
    return fade(x / (np.max(np.abs(x)) + 1e-9), .001, .1) * (.2 + .8 * vel)


def wood(midi, dur, vel, rng):
    """Knuckles on a piling. midi picks the post."""
    n = secs(.22)
    f = float(hz(midi))
    x = modal(n, f * np.array([1, 2.42, 4.1, 6.3]), [1, .42, .2, .08], [.14, .07, .04, .025], rng)
    x += filt(noise(n, rng), ('bp', 1600, 1)) * np.exp(-tt(n) / .003) * .3
    return fade(x, .0005, .02) * (.25 + .75 * vel)


def skin(midi, dur, vel, rng):
    """Frame drum: tight rim partials over a soft round centre."""
    n = secs(.7)
    t = tt(n)
    f0 = float(hz(midi))
    f = f0 * (1 + .18 * vel * np.exp(-t / .045))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * decay(n, .5)
    x += modal(n, f0 * np.array([1.59, 2.14, 2.30, 2.65, 2.92, 3.5]), [.35, .24, .2, .15, .1, .07], [.24, .19, .17, .14, .11, .08], rng)
    x += filt(noise(n, rng), ('bp', 900, .6)) * np.exp(-t / .012) * .22 * vel
    return fade(x, .0007, .05) * (.25 + .75 * vel) * .8


def anvil(midi, dur, vel, rng):
    """Rail section struck with a sledge. Upper modes are shaved so it speaks without ringing in the ears."""
    n = secs(1.8)
    f = float(hz(midi))
    x = modal(n, f * np.array([1, 2.03, 2.71, 3.62, 4.91, 6.2]), np.array([.9, .6, .5, .26, .15, .07]), [1.4, 1.0, .7, .45, .28, .18], rng, split=1.6)
    thud = np.sin(2 * np.pi * 88 * tt(n)) * decay(n, .16) * .7
    return fade(strike(x + thud, .7, .8), .0004, .2) * (.25 + .75 * vel) * .6


def groan(midi, dur, vel, rng):
    """Hull plates taking load: a low metal sustain that slides a little flat."""
    n = secs(dur + .8)
    t = tt(n)
    f0 = float(hz(midi))
    e = np.clip(t / (dur * .5), 0, 1) ** 1.5 * np.where(t < dur, 1, np.exp(-(t - dur) / .25))
    c = -60 * t / dur + drift(n, rng, 5, 16)
    k = np.arange(1, 24)
    s = harmonic(f0 * 2 ** (c / 1200), k ** -.6 * formant(k * f0, [(170, 60, 1), (410, 90, .9), (760, 130, .6), (1400, 300, .22)], .05), e, np.clip(.82 + .1 * e, 0, .95), 0)
    s *= 1 + .35 * np.sin(2 * np.pi * 13 * t + drift(n, rng, 3, 3))
    return fade(s / np.max(np.abs(s)), .01, .2) * (.3 + .7 * vel)


def surge(midi, dur, vel, rng):
    """Wave drawn back up a beach, reversed into the downbeat. A riser without the cliche whoop."""
    n = secs(dur)
    t = np.linspace(0, 1, n)
    out = np.zeros((2, n))
    for c in range(2):
        x = noise(n, rng)
        lo, mid, hi = filt(x, ('bp', 320, .6)), filt(x, ('bp', 1100, .6)), filt(x, ('bp', 3600, .6))
        out[c] = lo * t ** 1.4 + mid * t ** 2.4 * .9 + hi * t ** 4 * .7
    return fade(out / np.max(np.abs(out)), .01, .012) * (.3 + .7 * vel)
