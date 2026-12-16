"""EBBFALL audio: signal-processing core shared by the score, the sound effects, the voices and the ambience.

Everything that touches a looping bus is circular: FFT filters and reverbs wrap around the loop, and dynamics are
computed on a wrapped control signal. A loop rendered this way has no seam to hide.
"""
import numpy as np
from scipy import fft as sfft
from scipy import ndimage, signal

SR = 44100
F32, C64 = np.float32, np.complex64


def hz(midi):
    return 440.0 * 2.0 ** ((np.asarray(midi, dtype=float) - 69) / 12)


def db(x):
    return 10.0 ** (np.asarray(x, dtype=float) / 20)


def secs(t):
    return int(round(t * SR))


def tt(n):
    return np.arange(n, dtype=np.float64) / SR


def stereo(x, pan=0.0):
    """Equal-power pan of a mono signal, or a balance change of a stereo one. pan -1..1."""
    a = (pan + 1) * np.pi / 4
    l, r = np.cos(a), np.sin(a)
    if x.ndim == 1:
        return np.stack([x * l, x * r]).astype(F32)
    return np.stack([x[0] * min(1, l * 1.414), x[1] * min(1, r * 1.414)]).astype(F32)


# ---------------------------------------------------------------- envelopes
def adsr(n, a, d, s, r, curve=3.0):
    """Attack, decay and release in seconds inside n samples; the release ends exactly at n."""
    a, d, r = max(8, secs(a)), max(8, secs(d)), max(8, secs(r))
    r = min(r, n)
    e = np.full(n, s, dtype=np.float64)
    at = np.arange(min(a, n)) / a
    e[:len(at)] = np.sin(at * np.pi / 2) ** 1.5
    if n > a:
        m = min(n - a, n)
        e[a:a + m] = s + (1 - s) * np.exp(-curve * np.arange(m) / d)
    e[n - r:] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, r))
    return e


def pts(n, *xy):
    """Piecewise envelope from (seconds, value) points with smooth corners."""
    x, y = zip(*xy)
    return np.interp(tt(n), x, y)


def decay(n, t60):
    return np.exp(-6.9078 * tt(n) / t60)


def fade(x, fin=0.002, fout=0.01):
    x = np.array(x, dtype=np.float64)
    a, b = min(secs(fin), x.shape[-1]), min(secs(fout), x.shape[-1])
    if a > 1:
        x[..., :a] *= np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    if b > 1:
        x[..., -b:] *= np.cos(np.linspace(0, np.pi / 2, b)) ** 2
    return x


def drift(n, rng, rate=3.0, depth=1.0):
    """Slow random wander, about +-depth."""
    m = max(4, int(n / SR * rate) + 4)
    p = rng.standard_normal(m)
    x = np.linspace(0, m - 1, n)
    return depth * 0.6 * ndimage.map_coordinates(p, [x], order=3, mode='nearest')


# ---------------------------------------------------------------- oscillators
def harmonic(freq, spec, env, bright=None, phase=0.0):
    """Band-limited additive oscillator.

    freq   per-sample frequency in Hz
    spec   amplitude per harmonic (index 0 = fundamental), may be complex to fix phases
    bright per-sample geometric roll-off 0..1: harmonic k is scaled by bright**(k-1), the way a brass bell or a
           harder bow opens the spectrum as it gets louder
    """
    n = len(freq)
    ph = np.cumsum(freq) / SR + phase
    top = float(np.max(freq))
    kmax = max(1, min(len(spec), int(16000 / top)))
    z = np.exp(2j * np.pi * (ph % 1.0)).astype(C64)
    zb = z if bright is None else z * np.asarray(bright, dtype=F32)
    # Horner evaluation of sum spec_k * (bright*z)^(k-1), then times z
    acc = np.full(n, spec[kmax - 1], dtype=C64)
    for k in range(kmax - 2, -1, -1):
        acc *= zb
        acc += C64(spec[k])
    return (acc * z).imag.astype(np.float64) * env


def formant(freqs, peaks, floor=0.02):
    """Magnitude response of parallel resonances. peaks: (centre Hz, bandwidth Hz, gain)."""
    f = np.asarray(freqs, dtype=float)
    m = np.full(f.shape, floor, dtype=float)
    for c, b, g in peaks:
        m = m + g / np.sqrt(1 + ((f - c) / (b / 2)) ** 2)
    return m


def noise(n, rng):
    return rng.standard_normal(n)


# ---------------------------------------------------------------- filters
def _biquad(kind, f, q=0.707, gain=0.0):
    f = min(f, SR * 0.49)
    w = 2 * np.pi * f / SR
    c, s = np.cos(w), np.sin(w)
    al = s / (2 * q)
    A = 10 ** (gain / 40)
    if kind == 'lp':
        b, a = [(1 - c) / 2, 1 - c, (1 - c) / 2], [1 + al, -2 * c, 1 - al]
    elif kind == 'hp':
        b, a = [(1 + c) / 2, -(1 + c), (1 + c) / 2], [1 + al, -2 * c, 1 - al]
    elif kind == 'bp':
        b, a = [al, 0, -al], [1 + al, -2 * c, 1 - al]
    elif kind == 'peak':
        b, a = [1 + al * A, -2 * c, 1 - al * A], [1 + al / A, -2 * c, 1 - al / A]
    elif kind in ('ls', 'hs'):
        k = 2 * np.sqrt(A) * al
        g = 1 if kind == 'ls' else -1
        b = [A * ((A + 1) - g * (A - 1) * c + k), g * 2 * A * ((A - 1) - g * (A + 1) * c), A * ((A + 1) - g * (A - 1) * c - k)]
        a = [(A + 1) + g * (A - 1) * c + k, -g * 2 * ((A - 1) + g * (A + 1) * c), (A + 1) + g * (A - 1) * c - k]
    b, a = np.array(b) / a[0], np.array(a) / a[0]
    return b, a


def filt(x, *stages):
    """Causal biquads for one-shots. Stages: ('lp', hz[, q]), ('hp', ...), ('bp', hz, q), ('peak', hz, q, dB), ('ls'|'hs', hz, q, dB)."""
    for st in stages:
        b, a = _biquad(*st)
        x = signal.lfilter(b, a, x, axis=-1)
    return x


def ring(x, *stages):
    """The same biquads applied circularly, in the frequency domain, for loop buses."""
    n = x.shape[-1]
    X = sfft.rfft(x, axis=-1, workers=2)
    zi = np.exp(-2j * np.pi * np.arange(X.shape[-1]) / n)
    H = np.ones(X.shape[-1], dtype=complex)
    for st in stages:
        b, a = _biquad(*st)
        H *= (b[0] + zi * (b[1] + zi * b[2])) / (a[0] + zi * (a[1] + zi * a[2]))
    return sfft.irfft(X * H, n, axis=-1, workers=2)


def band_noise(n, rng, centre, q=1.0, order=2):
    x = noise(n + 2000, rng)
    for _ in range(order):
        x = filt(x, ('bp', centre, q))
    x = x[2000:]
    return x / (np.std(x) + 1e-12)


_BANDS = [45, 90, 180, 360, 720, 1440, 2880, 5760, 11520]


def sweep_noise(n, rng, levels_db, t60s, attack=0.0006):
    """Noise split into octave bands that each have their own level and decay: a blast whose top dies first."""
    X = sfft.rfft(noise(n + 4096, rng))
    f = np.fft.rfftfreq(n + 4096, 1 / SR)
    lf = np.log2(np.maximum(f, 1))
    out = np.zeros(n)
    t = tt(n)
    for c, lv, t60 in zip(_BANDS, levels_db, t60s):
        if lv <= -90:
            continue
        w = np.clip(1 - np.abs(lf - np.log2(c)), 0, 1)
        w = np.sin(w * np.pi / 2)
        band = sfft.irfft(X * w, n + 4096)[4096:]
        band /= np.std(band) + 1e-12
        out += band * db(lv) * np.exp(-6.9078 * t / t60)
    a = max(2, secs(attack))
    out[:a] *= np.linspace(0, 1, a)
    return out


# ---------------------------------------------------------------- modal synthesis
def modal(n, freqs, amps, t60s, rng=None, phases=None, split=0.0):
    """Sum of decaying sines. split (Hz) makes every mode a slightly detuned pair, which is what makes metal shimmer."""
    out = np.zeros(n)
    for i, (f, a, t) in enumerate(zip(freqs, amps, t60s)):
        if f >= 18000 or a == 0:
            continue
        m = min(n, max(64, int(SR * t * 1.15)))
        tm = tt(m)
        p = phases[i] if phases is not None else (rng.uniform(0, 2 * np.pi) if rng is not None else 0.0)
        e = np.exp(-6.9078 * tm / t) * a
        if split > 0:
            d = split * (0.5 + (rng.random() if rng is not None else 0.5)) * 0.5
            s = 0.7 * np.sin(2 * np.pi * (f - d * .4) * tm + p) + 0.3 * np.sin(2 * np.pi * (f + d * 1.6) * tm + p * 0.7)
        else:
            s = np.sin(2 * np.pi * f * tm + p)
        k = min(m, 256)
        if m < n:
            e[-k:] *= np.linspace(1, 0, k)
        out[:m] += s * e
    return out


def strike(x, hardness, ms=1.0):
    """Soften a modal attack: a soft mallet cannot excite modes faster than its contact time."""
    k = max(2, secs(ms / 1000 * (1.2 - hardness)))
    w = np.hanning(k + 2)
    return signal.fftconvolve(x, w / w.sum())[..., :x.shape[-1]]


# ---------------------------------------------------------------- Karplus-Strong
def ks_string(midi, dur, vel, rng, t60=4.0, tone=0.5, pick=0.17, stiff=0.0):
    """Extended Karplus-Strong: shaped noise burst, pick-position comb, third-order Lagrange tuning, per-pitch loop loss."""
    f = float(hz(midi))
    n = secs(dur)
    period = SR / f
    exc = rng.uniform(-1, 1, int(np.ceil(period)))
    cut = 500 + (9000 * tone + 3500) * vel
    x = np.zeros(n)
    x[:len(exc)] = exc - exc.mean()
    x = filt(x, ('lp', cut, 0.6))
    c = int(round(period * pick))
    comb = x.copy()
    comb[c:] -= x[:-c] if c > 0 else 0
    x = comb
    s = 0.5 - 0.42 * tone                     # loop averaging weight
    g = 10 ** (-3.0 * period / SR / t60)
    delay = period - s                        # the two-tap average itself delays by s samples
    N = int(np.floor(delay)) - 1
    d = delay - N
    lag = np.array([-(d - 1) * (d - 2) * (d - 3) / 6, d * (d - 2) * (d - 3) / 2, -d * (d - 1) * (d - 3) / 2, d * (d - 1) * (d - 2) / 6])
    tap = np.convolve(lag, [1 - s, s]) * g
    a = np.zeros(N + len(tap))
    a[0] = 1
    a[N:N + len(tap)] -= tap
    y = signal.lfilter([1.0], a, x)
    y = y / (np.max(np.abs(y)) + 1e-9)
    return filt(y, ('hp', max(30, f * 0.6), 0.7))


# ---------------------------------------------------------------- space
def impulse(rt, length=None, predelay=0.012, bright=1.0, seed=1, width=1.0, early=8, early_gain=0.5, build=0.02):
    """Stereo reverb impulse: sparse early reflections plus noise whose octave bands decay at their own rates.

    rt is the mid-band decay time; lows hang on a little longer and highs die early, scaled by bright.
    """
    rng = np.random.default_rng(seed)
    length = length or rt * 1.25
    n = secs(length)
    ratio = [0.9, 1.15, 1.2, 1.1, 1.0, 0.85 * bright ** 0.3, 0.62 * bright, 0.38 * bright, 0.2 * bright]
    level = [-8, -3, 0, 0, 0, -1, -2 - 2 / bright, -5 - 4 / bright, -11 - 6 / bright]
    ch = []
    common = None
    for c in range(2):
        tail = sweep_noise(n, rng, level, [rt * r for r in ratio], attack=build)
        ch.append(tail)
    ch = np.stack(ch)
    mid = ch.mean(0)
    ch = mid + (ch - mid) * width
    ch /= np.sqrt(np.sum(ch ** 2) / 2)
    pre = secs(predelay)
    out = np.zeros((2, n + pre))
    out[:, pre:] = ch
    for i in range(early):
        t = 0.004 + predelay * 0.4 + 0.052 * rng.random() ** 1.3
        k = secs(t)
        p = rng.uniform(-0.8, 0.8)
        g = early_gain * 0.35 * (1 - t / 0.08) * rng.choice([-1, 1])
        out[0, k] += g * np.sqrt((1 - p) / 2)
        out[1, k] += g * np.sqrt((1 + p) / 2)
    return fade(out, 0, 0.05)


def ring_conv(x, ir):
    """Circular convolution of a (2, n) bus with a (2, m) impulse."""
    n = x.shape[-1]
    if ir.shape[-1] > n:
        ir = ir[:, :n]
    return sfft.irfft(sfft.rfft(x, axis=-1, workers=2) * sfft.rfft(ir, n, axis=-1, workers=2), n, axis=-1, workers=2)


def conv(x, ir):
    """Linear convolution, result keeps the tail. Mono in, mono ir, or stereo pairs."""
    if x.ndim == 1 and ir.ndim == 2:
        x = np.stack([x, x])
    return signal.fftconvolve(x, ir, axes=-1)


def ring_delay(x, time, feedback=0.35, lp=3500, pingpong=True, taps=6):
    """Tempo delay on a circular bus, each repeat darker than the last."""
    out = np.zeros_like(x)
    cur = x
    d = secs(time)
    for i in range(taps):
        cur = ring(np.roll(cur, d, axis=-1), ('lp', lp, 0.6), ('hp', 180, 0.6)) * feedback if i else ring(np.roll(cur, d, axis=-1), ('lp', lp, 0.6), ('hp', 180, 0.6))
        if pingpong:
            cur = cur[::-1]
        out = out + cur
    return out


# ---------------------------------------------------------------- dynamics and tone
def saturate(x, drive=1.0, asym=0.0, loop=False):
    """Tape-like soft clip at 2x oversampling. drive is linear gain into the curve; output gain is compensated for small signals."""
    n = x.shape[-1]
    pad = 0 if loop else 512
    if pad:
        x = np.concatenate([x, np.zeros(x.shape[:-1] + (pad,))], axis=-1)
    m = x.shape[-1]
    up = signal.resample(x, m * 2, axis=-1)
    y = np.tanh(up * drive + asym) - np.tanh(asym)
    y = signal.resample(y, m, axis=-1) / drive
    y = y[..., :n]
    return y - (np.mean(y, axis=-1, keepdims=True) if loop else 0)


_BLOCK = 64


def compress(x, thresh_db=-18.0, ratio=2.5, attack=0.012, release=0.18, knee=6.0, makeup=0.0, loop=True, key=None):
    """Feed-forward bus compressor, control signal at 1/64 rate. For loops the detector runs twice round so it has no start-up."""
    k = x if key is None else key
    n = x.shape[-1]
    m = int(np.ceil(n / _BLOCK))
    p = np.max(np.abs(np.atleast_2d(k)), axis=0)
    p = np.pad(p, (0, m * _BLOCK - n))
    rms = np.sqrt(np.mean(p.reshape(m, _BLOCK) ** 2, axis=1)) + 1e-9
    lv = 20 * np.log10(rms) + 3
    over = lv - thresh_db
    gr = np.where(over <= -knee / 2, 0, np.where(over >= knee / 2, over, (over + knee / 2) ** 2 / (2 * knee))) * (1 - 1 / ratio)
    ca, cr = np.exp(-_BLOCK / SR / attack), np.exp(-_BLOCK / SR / release)
    g = np.zeros(m)
    s = 0.0
    for _ in range(2 if loop else 1):
        for i in range(m):
            t = gr[i]
            s = t + (s - t) * (ca if t > s else cr)
            g[i] = s
    centres = (np.arange(m) + 0.5) * _BLOCK
    gain = np.interp(np.arange(n), np.concatenate([[centres[-1] - m * _BLOCK], centres, [centres[0] + m * _BLOCK]]), np.concatenate([[g[-1]], g, [g[0]]]) if loop else np.concatenate([[g[0]], g, [g[-1]]]))
    return x * db(makeup - gain)


def limit(x, ceiling_db=-1.0, hold=0.004, loop=True):
    """Look-ahead peak limiter with a smooth gain curve."""
    c = db(ceiling_db)
    p = np.max(np.abs(np.atleast_2d(x)), axis=0)
    need = np.minimum(1.0, c / np.maximum(p, 1e-9))
    if need.min() >= 1:
        return x
    k = secs(hold) * 2 + 1
    mode = 'wrap' if loop else 'nearest'
    g = ndimage.minimum_filter1d(need, k, mode=mode)
    g = ndimage.uniform_filter1d(ndimage.uniform_filter1d(g, k // 2, mode=mode), k // 2, mode=mode)
    g = np.minimum(g, 1)
    return np.clip(x * g, -c, c)


# ---------------------------------------------------------------- measurement (ITU-R BS.1770)
def _k_weight(x):
    b1, a1 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585]
    b2, a2 = [1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621]
    # Coefficients are specified at 48 kHz; resampling keeps them exact.
    y = signal.resample_poly(x, 160, 147, axis=-1)
    return signal.lfilter(b2, a2, signal.lfilter(b1, a1, y, axis=-1), axis=-1)


def loudness(x, gate=True):
    """Integrated loudness in LUFS. Short sounds are measured over their whole length."""
    x = np.atleast_2d(x)
    if x.shape[0] == 1:
        x = np.repeat(x, 2, axis=0) * 0.7071
    y = _k_weight(x)
    w, h = int(48000 * 0.4), int(48000 * 0.1)
    if y.shape[-1] < w:
        return float(-0.691 + 10 * np.log10(np.sum(np.mean(y ** 2, axis=-1)) + 1e-12))
    c = np.concatenate([np.zeros((y.shape[0], 1)), np.cumsum(y ** 2, axis=-1)], axis=-1)
    i = np.arange(0, y.shape[-1] - w + 1, h)
    p = np.sum((c[:, i + w] - c[:, i]) / w, axis=0) + 1e-12
    l = -0.691 + 10 * np.log10(p)
    if not gate:
        return float(-0.691 + 10 * np.log10(p.mean()))
    k = l > -70
    if not k.any():
        return -99.0
    rel = -0.691 + 10 * np.log10(p[k].mean()) - 10
    k &= l > rel
    return float(-0.691 + 10 * np.log10(p[k].mean()))


def true_peak_db(x):
    y = signal.resample_poly(x, 4, 1, axis=-1)
    return float(20 * np.log10(np.max(np.abs(y)) + 1e-12))


def thirds(x):
    X = np.mean(np.abs(np.fft.rfft(x, axis=-1)) ** 2, axis=0)
    f = np.fft.rfftfreq(x.shape[-1], 1 / SR)
    c = 1000 * 2.0 ** (np.arange(-14, 13) / 3)
    p = np.array([X[(f >= a * 2 ** (-1 / 6)) & (f < a * 2 ** (1 / 6))].sum() for a in c])
    return c, 10 * np.log10(p / p.sum() + 1e-12)


def balance(c):
    """Rough long-term balance of well-liked orchestral/folk hybrid masters: flat to 200 Hz, then about -4 dB per octave, steeper above 8k."""
    o = np.log2(c / 200)
    t = np.where(o > 0, -9 - 2.6 * o, -9 + 1.0 * o)
    t = np.where(c > 6000, t - 5 * np.log2(c / 6000), t)
    return np.where(c < 50, t - 14 * np.log2(50 / c), t)
