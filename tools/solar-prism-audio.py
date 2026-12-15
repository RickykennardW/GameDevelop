"""Original Solar Prism SFX, synthesized directly to WAV (numpy only, no samples or third-party audio).

    python tools/solar-prism-audio.py

Writes 11 files to assets/towers/solar_prism/audio/. sp_beam_loop.wav is seamless: every partial completes an
integer number of cycles over the loop length and its noise bed is circular (filtered in the frequency domain),
so the runtime can loop one channel without clicks instead of retriggering a sound per damage tick.
Timbre: warm solar hum (low fifths) under glassy prism partials, to sit beside the crystalline Fusion palette.
"""
import wave
from pathlib import Path
import numpy as np

SR = 44100
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'assets/towers/solar_prism/audio'
RNG = np.random.default_rng(303)


def t_of(sec): return np.arange(int(SR * sec)) / SR


def env(t, attack, release, total=None):
    total = total or t[-1]
    a = np.clip(t / max(attack, 1e-4), 0, 1); r = np.clip((total - t) / max(release, 1e-4), 0, 1)
    return a * r


def band_noise(n, lo, hi, circular=False):
    spec = np.fft.rfft(RNG.standard_normal(n)); f = np.fft.rfftfreq(n, 1 / SR)
    spec[(f < lo) | (f > hi)] = 0
    x = np.fft.irfft(spec, n); return x / (np.abs(x).max() + 1e-9)


def glass(t, f0, partials=(1, 2.76, 5.4, 8.93), decay=3.0):
    """Struck-crystal tone: inharmonic partials with faster decay for higher modes."""
    return sum(np.sin(2 * np.pi * f0 * p * t) * np.exp(-t * decay * (1 + i * .8)) / (1 + i) for i, p in enumerate(partials))


def write(name, x, gain=.85):
    x = np.asarray(x, float); x = x / (np.abs(x).max() + 1e-9) * gain
    fade = min(len(x) // 50, 220)
    if not name.endswith('_loop'): x[-fade:] *= np.linspace(1, 0, fade)
    OUT.mkdir(parents=True, exist_ok=True)
    with wave.open(str(OUT / f'{name}.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
    return len(x) / SR


def main():
    lengths = {}
    t = t_of(.55)   # placement: low seat thump + prism chime
    lengths['sp_place'] = write('sp_place', .9 * np.sin(2 * np.pi * (70 - 25 * t) * t) * np.exp(-t * 11) + .55 * glass(t, 784, decay=4) + .3 * glass(np.maximum(0, t - .06), 1175, decay=5))
    t = t_of(.42)   # charge: rising focused whine + gathering shimmer
    f = 300 + 900 * (t / t[-1]) ** 1.6; ph = 2 * np.pi * np.cumsum(f) / SR
    lengths['sp_charge'] = write('sp_charge', (np.sin(ph) + .35 * np.sin(2 * ph) + .25 * band_noise(len(t), 3000, 9000) * (t / t[-1])) * env(t, .05, .03), .7)
    t = t_of(.3)    # beam start: bright ignition crack into the hum
    lengths['sp_beam_start'] = write('sp_beam_start', (band_noise(len(t), 1500, 12000) * np.exp(-t * 28) + .8 * np.sin(2 * np.pi * 220 * t + 3 * np.sin(2 * np.pi * 7 * t)) * np.exp(-t * 6) + .5 * glass(t, 1568, decay=9)) * env(t, .004, .05), .8)
    L = 2.0; t = t_of(L)  # seamless loop: all partials are multiples of 1/L Hz
    hz = lambda f: round(f * L) / L
    hum = sum(a * np.sin(2 * np.pi * hz(f) * t + p) for f, a, p in ((110, 1, 0), (165, .55, 1), (220, .45, 2), (330, .2, .5), (880, .08, 1.3)))
    wob = 1 + .18 * np.sin(2 * np.pi * hz(3) * t)
    lengths['sp_beam_loop'] = write('sp_beam_loop', hum * wob + .22 * band_noise(len(t), 2000, 6500, circular=True) * (1 + .5 * np.sin(2 * np.pi * hz(5.5) * t)), .6)
    t = t_of(.32)   # beam stop: falling power-down
    f = 420 * np.exp(-t * 5) + 60; ph = 2 * np.pi * np.cumsum(f) / SR
    lengths['sp_beam_stop'] = write('sp_beam_stop', (np.sin(ph) + .3 * np.sin(3 * ph)) * np.exp(-t * 7) + .3 * band_noise(len(t), 800, 4000) * np.exp(-t * 18), .65)
    t = t_of(.12)   # retarget: two-step servo chirp
    lengths['sp_retarget'] = write('sp_retarget', np.sin(2 * np.pi * np.where(t < .05, 1400, 2100) * t) * env(t, .003, .03) * np.where(t < .05, 1, .7), .5)
    t = t_of(.38)   # split: prismatic arpeggio fanning outward
    lengths['sp_split'] = write('sp_split', sum(glass(np.maximum(0, t - d), f, decay=7) * (t >= d) for d, f in ((0, 1319), (.04, 1661), (.08, 1976), (.12, 2637))), .6)
    t = t_of(.65)   # overcharge (ramp reached max): swelling bright fifth
    f = 330 + 110 * (t / t[-1]); ph = 2 * np.pi * np.cumsum(f) / SR
    lengths['sp_overcharge'] = write('sp_overcharge', (np.sin(ph) + .6 * np.sin(1.5 * ph) + .4 * np.sin(2 * ph)) * env(t, .3, .2) + .25 * band_noise(len(t), 4000, 11000) * env(t, .4, .1), .7)
    t = t_of(.42)   # sear: crackling sizzle of armour plates
    crack = (RNG.random(len(t)) < .012) * RNG.uniform(.4, 1, len(t))
    lengths['sp_sear'] = write('sp_sear', np.convolve(crack, np.exp(-np.arange(200) / 25), 'same') + .45 * band_noise(len(t), 2500, 8000) * env(t, .02, .2), .55)
    t = t_of(.85)   # upgrade: ascending solar chord
    lengths['sp_upgrade'] = write('sp_upgrade', sum(glass(np.maximum(0, t - d), f, decay=2.6) * (t >= d) for d, f in ((0, 523), (.07, 659), (.14, 784), (.21, 1047))) + .35 * np.sin(2 * np.pi * 131 * t) * env(t, .05, .4), .8)
    t = t_of(.7)    # destroy/sell: prism shatter and dimming
    shards = sum(glass(np.maximum(0, t - d), f, decay=9) * (t >= d) for d, f in ((0, 2093), (.03, 2794), (.05, 1760), (.09, 3136), (.13, 2349)))
    f = 260 * np.exp(-t * 3); ph = 2 * np.pi * np.cumsum(f) / SR
    lengths['sp_destroy'] = write('sp_destroy', shards + .6 * band_noise(len(t), 3000, 12000) * np.exp(-t * 14) + .5 * np.sin(ph) * np.exp(-t * 4), .8)
    for k, v in lengths.items(): print(f'{k}: {v:.3f}s')
    return lengths


if __name__ == '__main__':
    main()
