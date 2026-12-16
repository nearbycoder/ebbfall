"""Render the score: uv run --with numpy --with scipy --with soundfile --with matplotlib python build_music.py [track ...]

Writes OGG Vorbis into the game's Resources/Audio/Music and a quality report (loudness, peaks, DC, loop-seam continuity,
stem length match, melody lint) plus a picture per track into .work/audio. libsndfile's libvorbis is used for encoding
because stock ffmpeg builds only ship the weak built-in Vorbis encoder.
"""
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault('OMP_NUM_THREADS', '2')
import numpy as np
import soundfile as sf

from dsp import *
from score import TRACKS

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'game/Assets/Ebbfall/Resources/Audio/Music')
WORK = os.path.join(ROOT, '.work/audio')
QUALITY = 0.66           # libsndfile scale, 0 best .. 1 smallest: about 118 kbit/s, which keeps 28 minutes of stems under 25 MB


def seam(x):
    """Is the wrap point any rougher than the music around it? Ratio of the jump at the seam to the 99.9th percentile step, and
    of high-passed energy in the 5 ms across the seam to the loudest 5 ms nearby."""
    j = np.max(np.abs(x[:, 0] - x[:, -1])) / (np.percentile(np.abs(np.diff(x, axis=1)), 99.9) + 1e-9)
    y = np.concatenate([x[:, -SR:], x[:, :SR]], axis=1).mean(0)
    y = filt(y, ('hp', 6000, .7))
    e = np.sqrt(np.convolve(y ** 2, np.ones(220) / 220, 'same'))
    return float(j), float(e[SR - 110:SR + 110].max() / (np.percentile(e, 99.5) + 1e-9))


def render(name):
    t = time.time()
    song, stems = TRACKS[name]()
    info = dict(track=name, bpm=round(60 / song.spb, 2), seconds=round(song.n / SR, 2), lint=song.lint(), stems={})
    audio = {}
    for stem, lufs, seat, arc in stems:
        x = song.mixdown(stem, lufs=lufs, arc=arc, tune_db=seat)
        path = os.path.join(OUT, name + ('' if stem == 'main' else '_' + stem) + '.ogg')
        write_ogg(path, x)
        y, sr = sf.read(path, always_2d=True)
        y = y.T
        audio[stem] = y
        j, e = seam(y)
        info['stems'][stem] = dict(samples=y.shape[1], exact=y.shape[1] == song.n, kb=os.path.getsize(path) // 1024, lufs=round(loudness(y), 1), true_peak=round(true_peak_db(y), 2),
                                   dc=float(np.abs(y.mean(1)).max()), seam_step=round(j, 2), seam_hf=round(e, 2), parts=len(song.report), seat=song.seat, eq=song.eq_moves)
    if len(audio) == 2:
        full = audio['calm'] * .6 + audio['combat']
        info['sum_full'] = dict(lufs=round(loudness(full), 1), peak=round(true_peak_db(full), 2))
    info['render_s'] = round(time.time() - t, 1)
    picture(name, audio, info)
    return info


def write_ogg(path, x):
    """Vorbis in chunks: libsndfile overflows its stack when handed minutes of audio in one call."""
    tmp = path + '.tmp.ogg'
    with sf.SoundFile(tmp, 'w', SR, x.shape[0], format='OGG', subtype='VORBIS', compression_level=QUALITY) as f:
        for i in range(0, x.shape[1], 65536):
            f.write(x[:, i:i + 65536].T)
    os.replace(tmp, path)


def picture(name, audio, info):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(len(audio), 3, figsize=(24, 4.6 * len(audio)), squeeze=False, gridspec_kw=dict(width_ratios=[4, 4, 1.5]))
    for i, (stem, y) in enumerate(audio.items()):
        m = y.mean(0)
        k = len(m) // 3000
        e = np.abs(m[:k * 3000]).reshape(3000, k)
        ax[i][0].fill_between(np.linspace(0, len(m) / SR, 3000), -e.max(1), e.max(1), color='#1E8C8A')
        r = np.sqrt((e ** 2).mean(1))
        ax[i][0].fill_between(np.linspace(0, len(m) / SR, 3000), -r, r, color='#14202B')
        ax[i][0].set_ylim(-1, 1)
        s = info['stems'][stem]
        ax[i][0].set_title(f"{name}/{stem}  {s['lufs']} LUFS  tp {s['true_peak']}  seam {s['seam_step']}/{s['seam_hf']}  {s['kb']} KB")
        f, t, S = signal.spectrogram(m, SR, nperseg=4096, noverlap=2048)
        ax[i][1].pcolormesh(t, f, 10 * np.log10(S + 1e-12), vmin=-105, vmax=-45, cmap='magma')
        ax[i][1].set_yscale('log')
        ax[i][1].set_ylim(30, 16000)
        c, l = thirds(y)
        ax[i][2].semilogx(c, l, color='#D9532C')
        ax[i][2].semilogx(c, balance(c), '--', color='#14202B', lw=1)
        ax[i][2].set_ylim(-50, 0)
        ax[i][2].set_title('third-octave vs target')
    plt.tight_layout()
    os.makedirs(WORK, exist_ok=True)
    plt.savefig(os.path.join(WORK, f'music_{name}.png'), dpi=50)
    plt.close()


if __name__ == '__main__':
    names = sys.argv[1:] or list(TRACKS)
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(WORK, exist_ok=True)
    rep = {}
    with ProcessPoolExecutor(min(6, len(names))) as ex:
        for info in ex.map(render, names):
            rep[info['track']] = info
            l = info['lint']
            print(f"{info['track']:9s} {info['bpm']:6.1f} bpm {info['seconds']:6.1f}s chordtones {l['strong_chord_tones']:.2f} range {l['low']}-{l['high']} clashes {l['clashes'][:6]}")
            for k, v in info['stems'].items():
                print('    ', k, v)
            if 'sum_full' in info:
                print('     full', info['sum_full'], 'render', info['render_s'], 's')
    p = os.path.join(WORK, 'music_report.json')
    old = json.load(open(p)) if os.path.exists(p) else {}
    old.update(rep)
    json.dump(old, open(p, 'w'), indent=1)
    tot = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT) if f.endswith('.ogg'))
    print(f'Music folder: {tot / 1e6:.1f} MB')
