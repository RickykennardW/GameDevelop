"""Original SFX for the Solar Prism hybrid Fusions, synthesized to WAV with numpy only.

    python tools/light-fusion-audio.py

Helios Lance  -> assets/towers/helios_lance/audio/  (6 one-shots): Solar Prism glass partials over a Star Cannon style
                 low thump; the lance is a bright crack with a falling sub.
Aurora Bloom  -> assets/towers/aurora_bloom/audio/  (7 one-shots): glass partials with a soft, detuned shimmer and a
                 Nebula Bloom style wet bubbling layer. Its continuous hum reuses the Solar Prism loop channel.
Sunshard Cannon, Corona Repeater, Spectrum Barrage, Prism Blight, Solarflare Bloom, Halo Cataclysm -> their own
                 assets/towers/<name>/audio/ folders: materialization + ascension in each tower's key plus its attack cues.
Gain, repeat gap and purpose of each cue live in tools/light-fusion-config.json (Audio).
"""
import wave
from pathlib import Path
import numpy as np

SR = 44100
ROOT = Path(__file__).resolve().parent.parent
RNG = np.random.default_rng(606)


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


def sweep(t, f):
    return 2 * np.pi * np.cumsum(f) / SR


def write(folder, name, x, gain=.85):
    x = np.asarray(x, float); x = x / (np.abs(x).max() + 1e-9) * gain
    fade = min(len(x) // 50, 220); x[-fade:] *= np.linspace(1, 0, fade)
    out = ROOT / folder / 'audio'; out.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out / f'{name}.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
    return name


def helios():
    F = 'assets/towers/helios_lance'
    t = t_of(1.3)   # materialization: sub swell, rising brass-like fifth, glass sparkle
    swell = np.sin(2 * np.pi * (44 + 14 * t) * t) * env(t, .3, .5)
    fifth = (np.sin(2 * np.pi * 220 * t) + .6 * np.sin(2 * np.pi * 330 * t) + .3 * np.sin(2 * np.pi * 440 * t)) * env(t, .45, .6) * .5
    sparkle = sum(glass(t - d, f, decay=3) for d, f in ((.4, 880), (.52, 1320), (.64, 1760)))
    write(F, 'helios_materialization', .9 * swell + fifth + .45 * sparkle + .2 * band_noise(len(t), 2500, 9000) * env(t, .3, .6))
    t = t_of(1.1)   # ascension: rising major arpeggio with a gold shimmer
    arp = sum(glass(t - .08 * i, 330 * 2 ** ([0, 4, 7, 12, 16, 19][i] / 12), decay=3.2) for i in range(6))
    write(F, 'helios_ascension', arp + .45 * band_noise(len(t), 1200, 8000) * (t / t[-1]) ** 2 * env(t, .5, .12) + .5 * np.sin(2 * np.pi * 55 * t) * env(t, .05, .6))
    t = t_of(.5)    # charge: a tightening whine that climbs into a ring
    ph = sweep(t, 180 + 900 * (t / t[-1]) ** 2)
    write(F, 'helios_charge', (np.sin(ph) + .35 * np.sin(2 * ph) + .3 * band_noise(len(t), 3000, 9000) * (t / t[-1]) ** 2) * env(t, .04, .03), .7)
    t = t_of(.5)    # lance fire: hard crack, falling sub thump, bright tail
    crack = band_noise(len(t), 1500, 14000) * np.exp(-t * 40)
    thump = np.sin(sweep(t, 140 * np.exp(-t * 7) + 38)) * np.exp(-t * 7)
    write(F, 'helios_lance_fire', (1.1 * crack + thump + .5 * glass(t, 1568, decay=9)) * env(t, .002, .08), .85)
    t = t_of(.3)    # pierce: three quick glass ticks as the lance passes through a crowd
    write(F, 'helios_pierce', sum(glass(t - .035 * i, 2093 + 220 * i, decay=16) for i in range(3)) + .3 * band_noise(len(t), 4000, 12000) * np.exp(-t * 30), .6)
    t = t_of(.9)    # zenith: heavier double crack with a long solar roar
    roar = band_noise(len(t), 300, 5000) * np.exp(-t * 4)
    write(F, 'helios_zenith', (band_noise(len(t), 1000, 14000) * (np.exp(-t * 35) + .6 * np.exp(-np.maximum(t - .07, 0) * 35) * (t > .07))
                               + 1.2 * np.sin(sweep(t, 110 * np.exp(-t * 4) + 32)) * np.exp(-t * 4) + .7 * roar + .5 * glass(t - .05, 784, decay=3)) * env(t, .002, .3), .9)


def aurora():
    F = 'assets/towers/aurora_bloom'
    t = t_of(1.4)   # materialization: soft bloom of detuned glass over a wet low swell
    chord = sum(glass(t - d, f, decay=1.8) * (1 + .3 * np.sin(2 * np.pi * 5 * t)) for d, f in ((.15, 392), (.28, 494), (.4, 587), (.55, 784)))
    swell = np.sin(2 * np.pi * (52 + 8 * t) * t) * env(t, .4, .5)
    bubbles = band_noise(len(t), 300, 1600) * (np.sin(2 * np.pi * 9 * t) > .6) * env(t, .3, .5)
    write(F, 'aurora_materialization', .8 * swell + .6 * chord + .3 * bubbles)
    t = t_of(1.1)   # ascension: rising pentatonic shimmer
    arp = sum(glass(t - .09 * i, 392 * 2 ** ([0, 2, 4, 7, 9, 12][i] / 12), decay=3) * (1 + .25 * np.sin(2 * np.pi * 6 * t)) for i in range(6))
    write(F, 'aurora_ascension', arp + .4 * band_noise(len(t), 900, 6000) * (t / t[-1]) ** 2 * env(t, .5, .12) + .5 * np.sin(2 * np.pi * 62 * t) * env(t, .05, .6))
    t = t_of(.45)   # charge: chorused rising whine
    ph = sweep(t, 240 + 560 * (t / t[-1]) ** 1.5)
    write(F, 'aurora_charge', (np.sin(ph) + .6 * np.sin(ph * 1.007) + .3 * np.sin(1.5 * ph) + .2 * band_noise(len(t), 2000, 7000) * (t / t[-1])) * env(t, .05, .03), .65)
    t = t_of(.4)    # beam start: airy ignition into a soft chord
    write(F, 'aurora_beam_start', (band_noise(len(t), 800, 9000) * np.exp(-t * 18) + .8 * (np.sin(2 * np.pi * 196 * t) + .5 * np.sin(2 * np.pi * 294 * t)) * np.exp(-t * 5)
                                   + .5 * glass(t, 988, decay=7)) * env(t, .006, .06), .75)
    t = t_of(.32)   # beam stop: falling glass + soft release
    write(F, 'aurora_beam_stop', (np.sin(sweep(t, 760 * np.exp(-t * 6))) * np.exp(-t * 9) + .4 * band_noise(len(t), 500, 4000) * np.exp(-t * 14)) * env(t, .003, .06), .6)
    t = t_of(.4)    # pool: small wet fizz where the sweep leaves poison
    fizz = band_noise(len(t), 1500, 7000) * (RNG.random(len(t)) > .75) * np.exp(-t * 6)
    write(F, 'aurora_pool', fizz + .5 * np.sin(sweep(t, 300 + 200 * np.exp(-t * 12))) * np.exp(-t * 14), .5)
    t = t_of(1.0)   # veil: the beam fans out, a widening chord with shimmer
    ph = sweep(t, 147 + 147 * (1 - np.exp(-t * 4)))
    write(F, 'aurora_veil', (np.sin(ph) + .6 * np.sin(1.5 * ph) + .5 * np.sin(2.01 * ph)) * env(t, .03, .4) + .6 * glass(t - .06, 659, decay=2.4)
          + .5 * glass(t - .14, 988, decay=2.8) + .35 * band_noise(len(t), 1500, 9000) * np.exp(-t * 4), .9)


def common(F, prefix, root, steps, seed_noise=(1200, 8000)):
    """Materialization swell + ascension arpeggio in the tower's own key (every hybrid gets both)."""
    t = t_of(1.3)
    chord = sum(glass(t - d, root * 2 ** (n / 12), decay=2.2) for d, n in zip((.2, .32, .44, .58), steps[:4]))
    write(F, f'{prefix}_materialization', .85 * np.sin(2 * np.pi * (root / 8 + 10 * t) * t) * env(t, .3, .5) + .6 * chord
          + .25 * band_noise(len(t), *seed_noise) * env(t, .3, .6))
    t = t_of(1.1)
    arp = sum(glass(t - .08 * i, root * 2 ** (n / 12), decay=3.1) for i, n in enumerate(steps))
    write(F, f'{prefix}_ascension', arp + .45 * band_noise(len(t), *seed_noise) * (t / t[-1]) ** 2 * env(t, .5, .12) + .5 * np.sin(2 * np.pi * root / 6 * t) * env(t, .05, .6))


def sunshard():
    F = 'assets/towers/sunshard_cannon'; common(F, 'sunshard', 294, [0, 4, 7, 12, 16, 19])
    t = t_of(.55)   # fire: heavy mortar thump with a glassy ring
    write(F, 'sunshard_fire', (1.2 * np.sin(sweep(t, 120 * np.exp(-t * 9) + 40)) * np.exp(-t * 7) + .7 * band_noise(len(t), 600, 6000) * np.exp(-t * 30)
                               + .35 * glass(t, 1175, decay=8)) * env(t, .002, .1), .85)
    t = t_of(.45)   # shatter: burst of glass fragments
    frags = sum(glass(t - d, f, decay=14) for d, f in zip(RNG.uniform(0, .08, 7), RNG.uniform(1800, 4200, 7)))
    write(F, 'sunshard_shatter', frags + .8 * band_noise(len(t), 2500, 14000) * np.exp(-t * 22), .7)


def corona():
    F = 'assets/towers/corona_repeater'; common(F, 'corona', 330, [0, 5, 7, 12, 17, 19])
    t = t_of(.16)   # fire: short hot zap
    write(F, 'corona_fire', (np.sin(sweep(t, 1400 * np.exp(-t * 30) + 300)) * np.exp(-t * 26) + .5 * band_noise(len(t), 3000, 12000) * np.exp(-t * 50)) * env(t, .001, .03), .6)
    t = t_of(.7)    # flare: roaring solar burst
    write(F, 'corona_flare', (band_noise(len(t), 300, 6000) * np.exp(-t * 5) + 1.1 * np.sin(sweep(t, 160 * np.exp(-t * 5) + 45)) * np.exp(-t * 5)
                              + .5 * glass(t - .03, 880, decay=4)) * env(t, .003, .2), .9)


def spectrum():
    F = 'assets/towers/spectrum_barrage'; common(F, 'spectrum', 392, [0, 2, 4, 7, 9, 12], (2000, 10000))
    t = t_of(.22)   # fire: three quick prism chirps (a chord split into colours)
    write(F, 'spectrum_fire', sum(np.sin(sweep(t - .015 * i, (1300 + 260 * i) * np.exp(-t * 9))) * np.exp(-np.maximum(t - .015 * i, 0) * 22) * (t > .015 * i)
                                  for i in range(3)) * env(t, .001, .04), .6)


def blight():
    F = 'assets/towers/prism_blight'; common(F, 'blight', 233, [0, 3, 7, 10, 12, 15], (400, 3000))
    t = t_of(.45)
    ph = sweep(t, 200 + 420 * (t / t[-1]) ** 1.5)
    write(F, 'blight_charge', (np.sin(ph) + .7 * np.sin(ph * 1.012) + .25 * band_noise(len(t), 600, 3000) * (t / t[-1])) * env(t, .05, .03), .6)
    t = t_of(.45)   # beam start: sour detuned chord with a wet fizz
    write(F, 'blight_beam_start', ((np.sin(2 * np.pi * 185 * t) + .7 * np.sin(2 * np.pi * 262 * t) + .5 * np.sin(2 * np.pi * 277 * t)) * np.exp(-t * 4)
                                   + .6 * band_noise(len(t), 800, 5000) * (RNG.random(len(t)) > .7) * np.exp(-t * 8)) * env(t, .006, .08), .7)
    t = t_of(.32)
    write(F, 'blight_beam_stop', (np.sin(sweep(t, 600 * np.exp(-t * 7))) * np.exp(-t * 9) + .4 * band_noise(len(t), 400, 3000) * np.exp(-t * 14)) * env(t, .003, .06), .55)


def flare():
    F = 'assets/towers/solarflare_bloom'; common(F, 'flare', 262, [0, 4, 7, 11, 12, 16])
    t = t_of(.45)
    ph = sweep(t, 220 + 700 * (t / t[-1]) ** 2)
    write(F, 'flare_charge', (np.sin(ph) + .3 * np.sin(2 * ph) + .25 * band_noise(len(t), 2500, 8000) * (t / t[-1]) ** 2) * env(t, .04, .03), .65)
    t = t_of(.4)
    write(F, 'flare_beam_start', (band_noise(len(t), 1000, 9000) * np.exp(-t * 16) + .8 * (np.sin(2 * np.pi * 262 * t) + .5 * np.sin(2 * np.pi * 392 * t)) * np.exp(-t * 5)) * env(t, .006, .06), .7)
    t = t_of(.3)
    write(F, 'flare_beam_stop', (np.sin(sweep(t, 900 * np.exp(-t * 6))) * np.exp(-t * 10) + .3 * band_noise(len(t), 800, 5000) * np.exp(-t * 14)) * env(t, .003, .05), .55)
    t = t_of(.3)    # pod: soft hollow pop
    write(F, 'flare_pod', (np.sin(sweep(t, 500 * np.exp(-t * 18) + 160)) * np.exp(-t * 14) + .3 * band_noise(len(t), 600, 3000) * np.exp(-t * 30)) * env(t, .002, .05), .6)
    t = t_of(.9)    # burst: bright solar whoomph
    write(F, 'flare_burst', (1.1 * band_noise(len(t), 400, 9000) * np.exp(-t * 6) + 1.1 * np.sin(sweep(t, 130 * np.exp(-t * 4) + 40)) * np.exp(-t * 4.5)
                             + .6 * glass(t - .02, 1047, decay=3)) * env(t, .003, .25), .9)


def halo():
    F = 'assets/towers/halo_cataclysm'; common(F, 'halo', 220, [0, 7, 12, 14, 19, 24], (800, 7000))
    t = t_of(.45)   # fire: deep lob
    write(F, 'halo_fire', (np.sin(sweep(t, 220 * np.exp(-t * 10) + 70)) * np.exp(-t * 8) + .4 * band_noise(len(t), 500, 4000) * np.exp(-t * 25)) * env(t, .002, .08), .75)
    t = t_of(1.0)   # burst: heavy blast that opens into a bright choir of rays
    rays = sum(glass(t - .05 - .02 * i, 440 * 2 ** (n / 12), decay=2.5) for i, n in enumerate((0, 7, 12, 16)))
    write(F, 'halo_burst', (1.2 * np.sin(sweep(t, 110 * np.exp(-t * 4) + 32)) * np.exp(-t * 4) + .9 * band_noise(len(t), 200, 7000) * np.exp(-t * 7) + .7 * rays) * env(t, .003, .3), .9)
    t = t_of(.6)
    write(F, 'halo_echo', (.8 * np.sin(sweep(t, 90 * np.exp(-t * 4) + 30)) * np.exp(-t * 5) + .5 * band_noise(len(t), 200, 4000) * np.exp(-t * 8)
                           + .4 * glass(t, 660, decay=4)) * env(t, .01, .2), .7)


if __name__ == '__main__':
    helios(); aurora(); sunshard(); corona(); spectrum(); blight(); flare(); halo()
    print('wrote the Solar Prism hybrid sounds')