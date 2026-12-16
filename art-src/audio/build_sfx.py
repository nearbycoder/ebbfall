"""Render effects, voices and ambience: uv run --with numpy --with scipy --with soundfile --with matplotlib python build_sfx.py [filter ...]

One-shots are mono 16-bit WAV, trimmed, peak -3 dBFS. Engine loops are levelled by loudness. Ambience is stereo OGG.
Contact sheets and a JSON report land in .work/audio.
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault('OMP_NUM_THREADS', '2')
import numpy as np
import soundfile as sf

import ambience
import sfx
import voices
from build_music import write_ogg
from dsp import *

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'game/Assets/Ebbfall/Resources/Audio/Sfx')
WORK = os.path.join(ROOT, '.work/audio')


def trim(x, floor_db=-54, fout=.02):
    e = np.abs(x) / (np.max(np.abs(x)) + 1e-12)
    k = np.nonzero(e > db(floor_db))[0]
    a, b = max(0, k[0] - 24), min(len(x), k[-1] + secs(.01))
    return fade(x[a:b], .0003, min(fout, (b - a) / SR * .25))


def jobs():
    for n, v in sfx.CATALOG.items():
        for i in range(v):
            yield ('sfx', n, i, n if v == 1 else f'{n}_{i + 1}')
    for n in voices.NAMES:
        for i in range(1, 7):
            yield ('voice', n, i, f'voice_{n}_{i}')
    for n in ambience.BEDS:
        yield ('amb', n, 0, n)


def do(job):
    kind, name, i, out = job
    if kind == 'amb':
        x = ambience.BEDS[name]()
        p = os.path.join(OUT, out + '.ogg')
        write_ogg(p, x)
        y, _ = sf.read(p, always_2d=True)
        m = y.T
        j = float(np.max(np.abs(m[:, 0] - m[:, -1])) / np.percentile(np.abs(np.diff(m, axis=1)), 99.9))
        return dict(id=out, s=round(m.shape[1] / SR, 2), lufs=round(loudness(m), 1), peak=round(20 * np.log10(np.abs(m).max()), 1), dc=float(np.abs(m.mean(1)).max()), seam=round(j, 2), kb=os.path.getsize(p) // 1024, cen=0)
    x = voices.render(name, i) if kind == 'voice' else sfx.render(name, i)
    if name.startswith('engine_'):
        x = x - x.mean()
        x = x * db(-21 - loudness(x))
        x = limit(x[None], -3)[0]
    else:
        x = trim(x - 0)
        x = x / np.max(np.abs(x)) * db(-3)
    p = os.path.join(OUT, out + '.wav')
    sf.write(p, x, SR, subtype='PCM_16')
    X = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1 / SR)
    j = float(abs(x[0] - x[-1]) / (np.percentile(np.abs(np.diff(x)), 99.9) + 1e-9)) if name.startswith('engine_') else 0
    harsh = float(X[(f > 2500) & (f < 5500)].sum() / X.sum())
    return dict(id=out, s=round(len(x) / SR, 2), lufs=round(loudness(x), 1), peak=round(20 * np.log10(np.abs(x).max()), 1), dc=float(abs(x.mean())), seam=round(j, 2), kb=os.path.getsize(p) // 1024, cen=int((X * f).sum() / X.sum()), harsh=round(harsh, 2))


def sheet(ids, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    cols = 8
    rows = int(np.ceil(len(ids) / cols))
    fig, ax = plt.subplots(rows * 2, cols, figsize=(cols * 3, rows * 3.2), gridspec_kw=dict(height_ratios=[1, 2] * rows), squeeze=False)
    for a in ax.ravel():
        a.axis('off')
    for i, n in enumerate(ids):
        p = os.path.join(OUT, n + '.wav')
        p = p if os.path.exists(p) else p[:-3] + 'ogg'
        x, _ = sf.read(p, always_2d=True)
        x = x[:, 0]
        r, c = i // cols * 2, i % cols
        ax[r][c].plot(np.linspace(0, len(x) / SR, len(x))[::max(1, len(x) // 2000)], x[::max(1, len(x) // 2000)], lw=.5, color='#14202B')
        ax[r][c].set_ylim(-1, 1)
        ax[r][c].set_title(f'{n} {len(x) / SR:.2f}s', fontsize=8)
        w = 512 if len(x) > 4000 else 256
        f, t, S = signal.spectrogram(x, SR, nperseg=w, noverlap=w * 3 // 4, nfft=1024)
        ax[r + 1][c].pcolormesh(t, f[1:], 10 * np.log10(S[1:] + 1e-12), vmin=-100, vmax=-35, cmap='magma')
        ax[r + 1][c].set_yscale('log')
        ax[r + 1][c].set_ylim(45, 18000)
    plt.tight_layout()
    plt.savefig(path, dpi=60)
    plt.close()


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    want = sys.argv[1:]
    js = [j for j in jobs() if not want or any(w in j[3] for w in want)]
    with ProcessPoolExecutor(8) as ex:
        rep = list(ex.map(do, js, chunksize=2))
    for r in rep:
        print(' '.join(f'{k}={v:.1e}' if k == 'dc' else f'{k}={v}' for k, v in r.items()))
    ids = [r['id'] for r in rep]
    for i in range(0, len(ids), 48):
        sheet(ids[i:i + 48], os.path.join(WORK, f'sfx_{i // 48}.png'))
    p = os.path.join(WORK, 'sfx_report.json')
    old = {r['id']: r for r in json.load(open(p))} if os.path.exists(p) else {}
    old.update({r['id']: r for r in rep})
    json.dump(list(old.values()), open(p, 'w'))
    tot = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT) if not f.endswith('.meta'))
    print(f'{len(rep)} files, Sfx folder {tot / 1e6:.1f} MB')
