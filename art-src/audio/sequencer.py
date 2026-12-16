"""Score notation, harmony helpers, arrangement and mixdown for the EBBFALL soundtrack.

Melodies are written in scale degrees (0 = tonic, 7 = the octave, -1 = the note below), one string per phrase, with
bar lines that are checked, so a miscounted bar is a build error rather than a limp in the groove.
"""
import itertools
import re
import zlib

import numpy as np
from scipy import fft as sfft

import instruments as I
from dsp import *

MODES = {
    'dorian': [0, 2, 3, 5, 7, 9, 10], 'mixolydian': [0, 2, 4, 5, 7, 9, 10], 'aeolian': [0, 2, 3, 5, 7, 8, 10],
    'phrygian': [0, 1, 3, 5, 7, 8, 10], 'ionian': [0, 2, 4, 5, 7, 9, 11],
}

# name: level (LUFS on its own bus), pan, hall send dB, room send dB, EQ
MIX = {
    'cittern': (-21, -.28, -13, -14, [('hp', 130, .7), ('hs', 4500, .7, 2.5)]),
    'cittern_let': (-23, .25, -11, -14, [('hp', 130, .7), ('hs', 4500, .7, 3)]),
    'dulcimer': (-23, .32, -10, -14, [('hp', 170, .7), ('peak', 320, 1, -2), ('hs', 3500, .7, 4)]),
    'harp_bass': (-20, 0, -24, -16, [('hp', 34, .7), ('peak', 240, 1, -2), ('peak', 800, 1, 2)]),
    'winch': (-20, 0, -30, -20, [('hp', 36, .7), ('peak', 260, 1, -3), ('peak', 900, .8, 3)]),
    'sub': (-25, 0, -40, -40, [('lp', 400, .7)]),
    'low_brass': (-21, -.12, -9, -16, [('hp', 45, .7), ('peak', 280, .9, -2.5)]),
    'horn': (-18, .12, -9, -14, [('hp', 110, .7), ('peak', 300, 1, -2), ('hs', 3000, .7, 2)]),
    'muted': (-18, -.10, -11, -13, [('hp', 140, .7), ('peak', 2700, 1.2, -2)]),
    'stab': (-20, 0, -11, -13, [('hp', 80, .7), ('peak', 300, 1, -3)]),
    'fiddle': (-18, .18, -10, -13, [('hp', 190, .7), ('peak', 480, 1, -2), ('peak', 2900, 1.2, -1.5), ('hs', 6000, .7, 2)]),
    'cello': (-20, -.22, -11, -14, [('hp', 60, .7), ('peak', 260, 1, -3), ('hs', 2000, .7, 3)]),
    'strings': (-25, 0, -9, -18, [('hp', 110, .7), ('peak', 330, .9, -4), ('hs', 2600, .7, 3)]),
    'spicc': (-22, .1, -12, -13, [('hp', 110, .7), ('peak', 320, 1, -2), ('hs', 2500, .7, 4)]),
    'tremolo': (-25, 0, -9, -18, [('hp', 140, .7), ('peak', 330, 1, -3), ('hs', 2500, .7, 3)]),
    'concertina': (-18, .08, -12, -12, [('hp', 180, .7), ('peak', 420, 1, -1.5), ('hs', 4500, .7, 1)]),
    'whistle': (-19, .1, -9, -14, [('hp', 350, .7), ('hs', 5000, .7, 2)]),
    'choir': (-25, 0, -7, -20, [('hp', 110, .7), ('peak', 320, .9, -4), ('hs', 2200, .7, 4)]),
    'choir_ah': (-23, 0, -7, -20, [('hp', 110, .7), ('peak', 420, 1, -2)]),
    'choir_oh': (-23, 0, -7, -20, [('hp', 110, .7), ('peak', 420, 1, -3)]),
    'buoy': (-25, -.35, -8, -20, [('hp', 140, .7)]),
    'buoy_major': (-25, -.35, -8, -20, [('hp', 140, .7)]),
    'glass': (-21, .25, -8, -16, [('hp', 220, .7)]),
    'bowed_plate': (-25, 0, -8, -20, [('hp', 120, .7), ('hs', 2500, .7, 3)]),
    'hull_kick': (-19, 0, -26, -18, [('hp', 34, .7), ('peak', 260, 1, -4), ('peak', 2600, 1, 3)]),
    'hull_tom': (-21, .2, -16, -13, [('hp', 50, .7), ('peak', 320, 1, -2)]),
    'plate': (-21, -.05, -16, -11, [('hp', 130, .7), ('peak', 420, 1, -2)]),
    'chain': (-29, .3, -24, -16, [('hp', 1500, .7), ('hs', 8000, .7, -2)]),
    'chain_long': (-30, -.4, -14, -14, [('hp', 900, .7)]),
    'wood': (-25, .22, -15, -12, [('hp', 180, .7)]),
    'skin': (-22, -.1, -18, -12, [('hp', 45, .7)]),
    'anvil': (-25, .35, -11, -14, [('hp', 120, .7), ('peak', 2500, 1, -2)]),
    'groan': (-28, 0, -9, -18, [('hp', 45, .7)]),
    'surge': (-27, 0, -12, -20, [('hp', 180, .7)]),
}
SHORT = {'hull_kick', 'hull_tom', 'plate', 'chain', 'chain_long', 'wood', 'skin', 'anvil'}
TOK = re.compile(r'^(-?\d+)([#b]?)([!,.^]*)$')


class Song:
    def __init__(self, name, bpm, bars, bpb, root, mode, loop=True, tail=0.0, hall=2.6, seed=0, bright=1.0, balance=.6):
        self.name, self.bpb, self.bars, self.root, self.mode, self.loop = name, bpb, bars, root, MODES[mode], loop
        self.beats = bars * bpb
        ideal = self.beats * 60 / bpm
        # Nudge the tempo by a hair so the loop is FFT-friendly and a whole number of 10 ms steps: browsers are given loop points in
        # milliseconds, and a fraction lost there would be a tick at every wrap.
        self.n = 441 * sfft.next_fast_len(int(round(ideal * SR / 441)), real=True) if loop else secs(ideal + tail)
        self.spb = (self.n / SR if loop else ideal) / self.beats
        self.parts, self.chords, self.hall, self.seed, self.bright = {}, [], hall, zlib.crc32(name.encode()) + seed, bright
        self.lead, self.balance, self.eq_moves = [], balance, None

    # ---- pitch
    def deg(self, d, acc=0, octave=0):
        return self.root + 12 * (d // 7 + octave) + self.mode[d % 7] + acc

    # ---- melody
    def line(self, text, bar=0, octave=0, vel=.7, unit=1.0, shift=0):
        """'0:1.5 1:.5 4:2 | r:4'. Suffixes: # b accidentals, ! accent, , softer, . staccato, ^ grace note from above."""
        out, t, last = [], bar * self.bpb, None
        for i, b in enumerate(text.split('|')):
            t0 = t
            for tok in b.split():
                head, dur = tok.split(':')
                late = dur[len(dur.rstrip('!,^')):]          # articulation may follow the duration: 2:1^
                dur = float(dur.rstrip('!,^')) * unit
                if head != 'r':
                    for one in head.split('+'):
                        m = TOK.match(one + late)
                        if not m:
                            raise ValueError(f'{self.name}: bad token {tok}')
                        d, acc, art = int(m[1]) + shift, {'#': 1, 'b': -1, '': 0}[m[2]], m[3]
                        v = vel + .14 * art.count('!') - .16 * art.count(',')
                        p = self.deg(d, acc, octave)
                        if '^' in art:
                            out.append((t - .085 / self.spb, .1 / self.spb, self.deg(d + 1, 0, octave), v * .7))
                        out.append((t, dur * (.45 if '.' in art else 1), p, v))
                t += dur
            if abs(t - t0 - self.bpb) > 1e-6:
                raise ValueError(f'{self.name}: bar {i} of "{text[:40]}..." has {t - t0} beats, wants {self.bpb}')
        return out

    def grid(self, text, midi=48, bar=0, step=.25, vel=.75, times=1):
        """Drum grid: X accent, x hit, o ghost, . rest. Spaces ignored. Repeats to fill `times`."""
        g = text.replace(' ', '').replace('|', '')
        out = []
        for r in range(times):
            for i, c in enumerate(g):
                if c in 'Xxo':
                    out.append((bar * self.bpb + (r * len(g) + i) * step, step, midi, {'X': min(1, vel + .2), 'x': vel, 'o': vel * .5}[c]))
        return out

    def kit(self, stem, a, b, step=.25, **parts):
        """Percussion for bars a..b. Each part is 'grid', or (grid, velocity[, midi]); grids loop to fill."""
        for inst, v in parts.items():
            g, vel, midi = (tuple(v) + (.7, 48))[:3] if isinstance(v, tuple) and len(v) == 3 else (v[0], v[1], 48) if isinstance(v, tuple) else (v, .7, 48)
            per = len(g.replace(' ', '').replace('|', '')) * step / self.bpb
            assert abs((b - a) / per - round((b - a) / per)) < 1e-6, f'{self.name}: {inst} pattern of {per} bars does not fill {b - a}'
            self.play(stem, inst, self.grid(g, midi, a, step, vel, int(round((b - a) / per))))
        return self

    # ---- harmony
    def harmony(self, text):
        """'0:4 3/0:4 4M:4 0.s4:4'. degree, M/m force third, .5 power .s4 .s2 .7 .9 colour, /d slash bass."""
        t = sum(c[1] for c in self.chords)
        for tok in text.replace('|', ' ').split():
            head, dur = (tok.split(':') + [str(self.bpb)])[:2]
            head, bass = (head.split('/') + [None])[:2]
            head, ext = (head.split('.') + [''])[:2]
            m = re.match(r'(\d+)([Mm]?)', head)
            d, q = int(m[1]), m[2]
            r = self.deg(d)
            third, fifth = self.deg(d + 2), self.deg(d + 4)
            if q:
                third = r + (4 if q == 'M' else 3)
                fifth = r + 7
            tones = [r, third, fifth]
            if ext == '5':
                tones = [r, fifth]
            elif ext == 's4':
                tones = [r, self.deg(d + 3), fifth]
            elif ext == 's2':
                tones = [r, self.deg(d + 1), fifth]
            elif ext == '7':
                tones += [self.deg(d + 6)]
            elif ext == '9':
                tones += [self.deg(d + 8)]
            b = self.deg(int(bass)) if bass is not None else r
            self.chords.append((t, float(dur), [x % 12 for x in tones], b % 12, r % 12, fifth % 12))
            t += float(dur)
        return self

    def check(self):
        tot = sum(c[1] for c in self.chords)
        assert abs(tot - self.beats) < 1e-6, f'{self.name}: harmony covers {tot} of {self.beats} beats'

    def _span(self, bars):
        a, b = bars
        return [c for c in self.chords if c[0] >= a * self.bpb - 1e-6 and c[0] < b * self.bpb - 1e-6]

    def pad(self, bars, lo, hi, voices=4, vel=.6, gate=1.0):
        """Closest-motion voicing between lo and hi."""
        out, prev = [], None
        for t, d, pcs, _, _, _ in self._span(bars):
            cand = [m for m in range(lo, hi + 1) if m % 12 in pcs]
            best, bc = None, 1e9
            for c in itertools.combinations(cand, min(voices, len(cand))):
                gaps = [y - x for x, y in zip(c, c[1:])]
                mud = sum(9 if x < 50 and g < 7 else 5 if x < 56 and g < 4 else 0 for x, g in zip(c, gaps))   # keep thirds out of the bass
                cost = mud + 14 * len(set(pcs) - {m % 12 for m in c}) + sum(9 for g in gaps if g < 3) + sum(max(0, g - 9) for g in gaps)
                cost += sum(abs(x - y) for x, y in zip(c, prev)) if prev and len(prev) == len(c) else abs(np.mean(c) - (lo + hi) / 2) * 2
                if cost < bc:
                    best, bc = c, cost
            prev = best
            out += [(t, d * gate, m, vel) for m in best]
        return out

    def arp(self, bars, pattern, step, lo, vel=.6, dur=None):
        """Pattern of chord-tone indexes counted up from lo ('.' rests), restarted with every chord."""
        pat = pattern.split()
        out = []
        for t, d, pcs, *_ in self._span(bars):
            tones = [m for m in range(lo, lo + 48) if m % 12 in pcs]
            for i in range(int(round(d / step))):
                c = pat[i % len(pat)]
                if c == '.':
                    continue
                a = c.endswith('!')
                out.append((t + i * step, dur or step, tones[int(c.rstrip('!'))], min(1, vel + (.15 if a else 0))))
        return out

    def bass(self, bars, pattern, lo=33, vel=.75, gate=.95):
        """'r:1.5 r:.5 5:1 o:1'. r bass note, 5 fifth, o octave, a step approach into the next chord, '-' rest. Restarts per chord."""
        pat = [(p.split(':')[0] + '!' * p.endswith('!'), float(p.split(':')[1].rstrip('!'))) for p in pattern.split()]
        span = self._span(bars)
        out = []
        for i, (t, d, pcs, b, r, f) in enumerate(span):
            root = next(m for m in range(lo, lo + 12) if m % 12 == b)
            nxt = span[(i + 1) % len(span)][3]
            x, k = 0, 0
            while x < d - 1e-6:
                c, l = pat[k % len(pat)]
                l = min(l, d - x)
                acc = c.endswith('!')
                c = c.rstrip('!')
                if c != '-':
                    if c == 'r':
                        m = root
                    elif c == 'o':
                        m = root + 12
                    elif c == '5':
                        m = next(q for q in range(root + 1, root + 13) if q % 12 == f % 12) if f != b else root + 7
                    elif c == 'a':
                        tgt = min((q for q in range(lo - 3, lo + 15) if q % 12 == nxt), key=lambda q: abs(q - root))
                        scale = [q for q in range(tgt - 4, tgt + 5) if (q - self.root) % 12 in self.mode and q != tgt]
                        m = min(scale, key=lambda q: abs(q - tgt) + (0 if (q < tgt) == (root < tgt) else .5))
                    out.append((t + x, l * gate, m, min(1, vel + (.12 if acc or x == 0 else 0))))
                x += l
                k += 1
        return out

    # ---- arrangement
    def play(self, stem, inst, notes, name=None, level=0.0, human=.006, lay=0.0, swing=0.0, role=None, gate=1.0, **mix):
        """Queue notes on a bus. level trims the instrument's default loudness in dB; mix overrides pan/hall/room/eq/delay."""
        key = (stem, name or inst)
        p = self.parts.setdefault(key, dict(inst=inst, notes=[], level=level, mix=mix))
        rng = np.random.default_rng(self.seed + zlib.crc32(repr(key).encode()) + len(p['notes']))
        ps = [m for *_, m, _ in notes]
        mean = np.mean(ps) if ps else 0
        perc = inst in SHORT
        for t, d, m, v in notes:
            b = t % self.bpb
            frac = b % 1
            acc = .05 if b < .01 else -.04 if abs(frac - .5) < .01 else -.07 if frac > .01 else 0
            if not perc:
                acc = acc * .6 + .006 * np.clip(m - mean, -8, 8)
            sw = swing * (1 if abs(frac - .5) < .01 else .5 if abs(b % .5 - .25) < .01 else 0)
            jt = np.clip(rng.normal(0, human), -2.2 * human, 2.2 * human) + lay
            p['notes'].append((t + sw, d * gate, m, float(np.clip(v + acc + rng.normal(0, .035), .12, 1)), jt))
        if role == 'lead':
            p['lead'] = True
        if role:
            self.lead += [(role, t, d, m) for t, d, m, _ in notes]
        return self

    # ---- mixdown
    def _bus(self, key, p):
        fn = getattr(I, p['inst'])
        rng = np.random.default_rng(self.seed + zlib.crc32(repr(key).encode()))
        buf = np.zeros((2, self.n))
        cache, turn = {}, {}
        for t, d, m, v, jt in p['notes']:
            vb = round(v * 10) / 10
            k = (m, round(d * self.spb, 2), vb)
            turn[k] = turn.get(k, -1) + 1
            k2 = k + (turn[k] % 4,)           # four takes of every note, played in rotation
            if k2 not in cache:
                x = fn(m, max(.05, d * self.spb), vb, np.random.default_rng(rng.integers(1 << 31)))
                cache[k2] = x if x.ndim == 2 else np.stack([x, x]) * .7071
            x = cache[k2] * (v / vb if vb else 1)
            at = int(round(t * self.spb * SR + jt * SR))
            if self.loop:
                at %= self.n
                while x.shape[1] > 0:
                    m2 = min(x.shape[1], self.n - at)
                    buf[:, at:at + m2] += x[:, :m2]
                    x, at = x[:, m2:], 0
            else:
                at = max(0, at)
                m2 = min(x.shape[1], self.n - at)
                if m2 > 0:
                    buf[:, at:at + m2] += x[:, :m2]
        return buf

    def mixdown(self, stem, lufs=-18.0, arc=None, peak=-2.0, glue=2.0, drive=1.15, solo=None, tune_db=0.0):
        hall_ir = impulse(self.hall, predelay=.022, bright=self.bright, seed=11, early=10, early_gain=.5, build=.05)
        room_ir = impulse(.55, predelay=.004, bright=1.1, seed=12, early=14, early_gain=1.1, build=.004, width=.8)
        self.report, buses = {}, []
        for key, p in self.parts.items():
            if key[0] != stem or (solo and key[1] not in solo):
                continue
            lv, pan, h, r, eq = MIX[p['inst']]
            mx = p['mix']
            pan, h, r, eq = mx.get('pan', pan), mx.get('hall', h), mx.get('room', r), eq + mx.get('eq', [])
            b = ring(self._bus(key, p), *eq)
            if pan:
                b = stereo(b, pan).astype(np.float64)
            g = db(lv + p['level'] - loudness(b))
            b *= g
            if 'delay' in mx:
                beats, amt = mx['delay']
                b = b + ring_delay(b, beats * self.spb, .42) * db(amt)
            self.report[key[1]] = [lv + p['level'], len(p['notes'])]
            buses.append((key[1], bool(p.get('lead')), b.astype(F32), db(h), db(r)))
        fix = self._seat(buses, tune_db)
        dry, hall, room = (np.zeros((2, self.n)) for _ in range(3))
        for name, lead, b, h, r in buses:
            b = b * (fix if lead else 1.0)
            dry += b
            hall += b * h
            room += b * r
        hall = ring(hall, ('hp', 170, .7), ('lp', 7500, .6))
        room = ring(room, ('hp', 120, .7))
        x = dry + ring_conv(hall, hall_ir) * 1.0 + ring_conv(room, room_ir) * .9
        x = ring(x, ('hp', 30, .7), ('peak', 300, .8, -1.2), ('hs', 7000, .7, 1.2))
        if stem != 'combat':                       # the quiet layers are all wood and felt; give them some morning
            x = ring(x, ('hs', 2800, .6, 3.5), ('ls', 110, .7, 2.0))
        x = self._master_eq(x)
        # Keep the very bottom in the middle: wide bass smears on small speakers.
        side = ring((x[0] - x[1]) / 2, ('hp', 140, .7))
        mid = (x[0] + x[1]) / 2
        x = np.stack([mid + side, mid - side])
        x *= db(-18 - loudness(x))
        x = compress(x, -17, glue, .02, .22, loop=self.loop)
        x = saturate(x, drive, loop=self.loop)
        if arc:                                   # the shape of the piece, drawn after the glue so it survives it
            xs, ys = zip(*arc)
            x = x * db(np.interp(np.arange(self.n) / SR / self.spb / self.bpb, xs, ys))
        for _ in range(2):
            x = limit(x * db(lufs - loudness(x)), peak, loop=self.loop)
        if not self.loop:
            x = fade(x, .005, .5)
        return x.astype(F32)

    def _master_eq(self, x):
        """The mastering engineer's pass, by measurement. Broad strokes: go `balance` of the way from what the mix is towards TARGET,
        never more than 4.5 dB. Fine strokes: any third-octave above 400 Hz that stands 3 dB proud of its neighbours is a ring, not a
        tone colour; shave it."""
        c, now = thirds(x)
        want = balance(c)
        use = (c >= 63) & (c <= 8000)
        diff = want - now
        diff -= diff[use].mean()
        wide = np.convolve(np.pad(diff, 2, mode='edge'), [.1, .2, .4, .2, .1], 'valid')
        corr = np.clip(wide * self.balance, -4.5, 4.5)
        proud = now - np.array([np.median(now[max(0, i - 3):i + 4]) for i in range(len(c))])
        corr -= np.where(c >= 400, np.clip((proud - 3) * .75, 0, 5), 0)
        corr = np.where(c < 45, np.minimum(corr, 0), corr)
        self.eq_moves = [round(float(corr.min()), 1), round(float(corr.max()), 1)]
        f = np.fft.rfftfreq(x.shape[-1], 1 / SR)
        g = db(np.interp(np.log2(np.maximum(f, 1)), np.log2(c), corr))
        return np.fft.irfft(np.fft.rfft(x, axis=-1) * g, x.shape[-1], axis=-1)

    def _seat(self, buses, want):
        """Sit the tune in the mix by measurement: where the lead plays, its 500-4000 Hz energy should be `want` dB against everything else."""
        lead, rest = np.zeros((2, self.n), F32), np.zeros((2, self.n), F32)
        for _, is_lead, b, _, _ in buses:
            if is_lead:
                lead += b
            else:
                rest += b
        self.seat = None
        if not lead.any() or not rest.any():
            return 1.0
        k = SR // 10
        m = self.n // k
        e = [np.mean(ring(x, ('hp', 500, .7), ('lp', 4000, .7))[:, :m * k].reshape(2, m, k) ** 2, axis=(0, 2)) for x in (lead, rest)]
        on = e[0] > e[0].max() * 1e-3
        now = 10 * np.log10(e[0][on].mean() / (e[1][on].mean() + 1e-15))
        self.seat = (round(float(now), 1), round(float(np.clip(want - now, -7, 7)), 1))
        return db(self.seat[1])

    # ---- proof-reading
    def lint(self):
        """How well do the tunes sit on the chords? Returns share of strong-beat chord tones, held clashes, and range."""
        strong = good = 0
        clashes = []
        for role, t, d, m in self.lead:
            if d < .2:
                continue
            c = next((c for c in self.chords if c[0] - 1e-6 <= (t % self.beats) < c[0] + c[1] - 1e-6), None)
            if c is None:
                continue
            ok = m % 12 in c[2] or m % 12 == c[3]
            if abs(t % 1) < .01:
                strong += 1
                good += ok
            if d * self.spb >= .55 and not ok and any((m - p) % 12 in (1, 11) for p in c[2]):
                clashes.append((role, round(t / self.bpb, 2), m, d))
        ms = [m for _, _, d, m in self.lead if d >= .2]
        return dict(strong_chord_tones=round(good / max(1, strong), 2), clashes=clashes, low=min(ms, default=0), high=max(ms, default=0))
