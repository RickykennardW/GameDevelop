"""Original Prismatic Sovereign SFX (Solar Prism + Solar Prism fusion), synthesized to WAV with numpy only.

    python tools/prism-fusion-audio.py

Writes 8 one-shots to assets/towers/prism_fusion/audio/. The continuous hum reuses the Solar Prism
seamless loop channel (one looping channel for every prism beam), so no loop file is needed here.
Gain, repeat gap and purpose of each cue live in tools/prism-fusion-config.json (Audio).
Timbre: the Solar Prism glass partials pitched a fourth lower with a heavier solar sub layer, so the fused
tower reads as the same family but larger.
"""
import wave
from pathlib import Path
import numpy as np

SR = 44100
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'assets/towers/prism_fusion/audio'
RNG = np.random.default_rng(505)


def t_of(sec): return np.arange(int(SR * sec)) / SR


def env(t, attack, release):
    total = t[-1]
    return np.clip(t / max(attack, 1e-4), 0, 1) * np.clip((total - t) / max(release, 1e-4), 0, 1)


def band_noise(n, lo, hi):
    spec = np.fft.rfft(RNG.standard_normal(n)); f = np.fft.rfftfreq(n, 1 / SR)
    spec[(f < lo) | (f > hi)] = 0
    x = np.fft.irfft(spec, n); return x / (np.abs(x).max() + 1e-9)


def glass(t, f0, partials=(1, 2.76, 5.4, 8.93), decay=3.0):
    t = np.maximum(t, 0)
    return sum(np.sin(2 * np.pi * f0 * p * t) * np.exp(-t * decay * (1 + i * .8)) / (1 + i) for i, p in enumerate(partials)) * (t > 0)


def write(name, x, gain=.85):
    x = np.asarray(x, float); x = x / (np.abs(x).max() + 1e-9) * gain
    fade = min(len(x) // 50, 220); x[-fade:] *= np.linspace(1, 0, fade)
    OUT.mkdir(parents=True, exist_ok=True)
    with wave.open(str(OUT / f'{name}.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
    return round(len(x) / SR, 3)


def main():
    out = {}
    t = t_of(1.3)   # materialization: sub swell, then a descending-then-resolving glass chord
    swell = np.sin(2 * np.pi * (48 + 10 * t) * t) * env(t, .35, .5)
    chord = sum(glass(t - d, f, decay=2.2) for d, f in ((.18, 523), (.3, 659), (.42, 784), (.55, 1046)))
    out['sovereign_materialization'] = (write('sovereign_materialization', .9 * swell + .55 * chord + .25 * band_noise(len(t), 2000, 9000) * env(t, .3, .6)))
    t = t_of(1.1)   # ascension: rising arpeggio with a bright whoosh
    arp = sum(glass(t - .09 * i, 392 * 2 ** (i * 4 / 12), decay=3.5) for i in range(6))
    whoosh = band_noise(len(t), 800, 7000) * (t / t[-1]) ** 2 * env(t, .5, .12)
    out['sovereign_ascension'] = (write('sovereign_ascension', arp + .5 * whoosh + .6 * np.sin(2 * np.pi * 65 * t) * env(t, .05, .6)))
    t = t_of(.45)   # charge: heavier rising whine
    f = 200 + 640 * (t / t[-1]) ** 1.5; ph = 2 * np.pi * np.cumsum(f) / SR
    out['sovereign_charge'] = (write('sovereign_charge', (np.sin(ph) + .4 * np.sin(2 * ph) + .3 * np.sin(.5 * ph) + .25 * band_noise(len(t), 2500, 8000) * (t / t[-1])) * env(t, .05, .03), .7))
    t = t_of(.38)   # beam start: ignition crack into a low fifth
    out['sovereign_beam_start'] = (write('sovereign_beam_start', (band_noise(len(t), 1200, 11000) * np.exp(-t * 24) + .9 * (np.sin(2 * np.pi * 147 * t) + .5 * np.sin(2 * np.pi * 220 * t)) * np.exp(-t * 5) + .5 * glass(t, 1175, decay=8)) * env(t, .004, .06), .8))
    t = t_of(.32)   # beam stop: falling glass + soft air release
    f = 900 * np.exp(-t * 6); ph = 2 * np.pi * np.cumsum(f) / SR
    out['sovereign_beam_stop'] = (write('sovereign_beam_stop', (np.sin(ph) * np.exp(-t * 9) + .4 * band_noise(len(t), 600, 5000) * np.exp(-t * 14)) * env(t, .003, .06), .65))
    t = t_of(.26)   # refract: quick split ping when a chain jumps to a new enemy
    out['sovereign_refract'] = (write('sovereign_refract', glass(t, 1568, decay=10) + .6 * glass(t - .03, 2093, decay=12), .6))
    t = t_of(1.0)   # coronation: big surge for the E3 Solar Coronation window
    f = 110 + 220 * (1 - np.exp(-t * 5)); ph = 2 * np.pi * np.cumsum(f) / SR
    out['sovereign_coronation'] = (write('sovereign_coronation', (np.sin(ph) + .5 * np.sin(1.5 * ph) + .35 * np.sin(3 * ph)) * env(t, .02, .4) + .6 * glass(t - .05, 784, decay=2.5) + .5 * band_noise(len(t), 1500, 10000) * np.exp(-t * 5), .9))
    t = t_of(.35)   # sear: crackling sizzle when armor sear engages
    crackle = band_noise(len(t), 3000, 12000) * (RNG.random(len(t)) > .7)
    out['sovereign_sear'] = (write('sovereign_sear', (crackle + .4 * band_noise(len(t), 400, 2000)) * env(t, .01, .12), .55))
    print('wrote', len(out), 'sounds to', OUT)


if __name__ == '__main__':
    main()
