"""Original Gravity Spire SFX, synthesised to WAV (numpy only, no samples or third-party audio).

    python tools/gravity-spire-audio.py

Timbre: deep cosmic resonance, low gravitational drops and struck ancient bronze. gs_idle_loop.wav is seamless (every partial
completes whole cycles) and is played once for all Gravity Spires together.
"""
import runpy
from pathlib import Path
import numpy as np

K = runpy.run_path(str(Path(__file__).with_name('solar-prism-audio.py')), run_name='kit')
t_of, env, band_noise, glass, SR = (K[k] for k in ('t_of', 'env', 'band_noise', 'glass', 'SR'))
K['write'].__globals__['OUT'] = Path(__file__).resolve().parent.parent / 'assets/towers/gravity_spire/audio'
write = K['write']


def sweep(f): return 2 * np.pi * np.cumsum(f) / SR
def bronze(t, f0, decay): return glass(t, f0, partials=(1, 1.51, 2.44, 3.87, 5.1), decay=decay)
def later(t, d): return np.maximum(0, t - d)


def main():
    L = {}
    t = t_of(.6); L['place'] = write('gs_place', np.sin(sweep(85 * np.exp(-t * 4) + 32)) * np.exp(-t * 6) + .5 * bronze(t, 196, 6) + .25 * bronze(later(t, .09), 294, 7) * (t >= .09))
    n = 4.0; t = t_of(n); hz = lambda f: round(f * n) / n
    hum = sum(a * np.sin(2 * np.pi * hz(f) * t + p) for f, a, p in ((49, 1, 0), (73.5, .5, 1.1), (98.25, .35, 2), (147, .12, .4)))
    x = hum * (1 + .25 * np.sin(2 * np.pi * hz(.5) * t)) + .12 * band_noise(len(t), 250, 900, circular=True) * (1 + .6 * np.sin(2 * np.pi * hz(.75) * t))
    L['idle'] = write('gs_idle_loop', x, .6)
    t = t_of(.45); u = t / t[-1]; L['charge'] = write('gs_charge', (np.sin(sweep(70 + 260 * u ** 2)) + .3 * band_noise(len(t), 600, 3500) * u ** 2) * env(t, .12, .02), .6)
    t = t_of(.7); drop = np.sin(sweep(38 + 120 * np.exp(-t * 11))) * np.exp(-t * 5)
    L['pulse'] = write('gs_pulse', drop + .3 * band_noise(len(t), 120, 900) * np.exp(-t * 9) + .12 * bronze(t, 220, 7), .85)
    L['resonance'] = write('gs_resonance', .8 * drop + .35 * np.sin(2 * np.pi * 330 * t + 4 * np.sin(2 * np.pi * 23 * t)) * np.exp(-t * 6) + .2 * glass(t, 988, decay=7), .8)
    t = t_of(.9); L['well'] = write('gs_well', (np.sin(sweep(52 + 22 * np.sin(2 * np.pi * 1.2 * t))) + .35 * np.sin(sweep(104 + 40 * t)) + .2 * band_noise(len(t), 200, 1400)) * env(t, .3, .45), .7)
    t = t_of(1.0); hit = .28
    suck = (np.sin(sweep(60 + 500 * np.clip(t / hit, 0, 1) ** 3)) + .6 * band_noise(len(t), 400, 5000)) * np.clip(t / hit, 0, 1) ** 2 * (t < hit)
    boom = later(t, hit); L['collapse'] = write('gs_collapse', .55 * suck + (t >= hit) * (1.1 * np.sin(sweep(30 + 110 * np.exp(-boom * 9))) * np.exp(-boom * 4.5) + .4 * band_noise(len(t), 80, 1200) * np.exp(-boom * 10) + .25 * bronze(boom, 147, 4)), .9)
    t = t_of(.9); shards = sum(glass(later(t, d), f, decay=8) * (t >= d) for d, f in ((0, 1245), (.05, 1760), (.09, 932), (.15, 2093), (.22, 1397)))
    L['disrupt'] = write('gs_disrupt', .45 * shards + np.sin(sweep(45 + 170 * np.exp(-t * 8))) * np.exp(-t * 4.5) + .35 * np.sin(2 * np.pi * 185 * t + 6 * np.sin(2 * np.pi * 31 * t)) * np.exp(-t * 5), .85)
    t = t_of(.9); L['upgrade'] = write('gs_upgrade', sum(bronze(later(t, d), f, 3.2) * (t >= d) for d, f in ((0, 196), (.08, 294), (.16, 392), (.25, 587))) + .4 * np.sin(sweep(45 + 40 * t)) * env(t, .1, .4), .8)
    t = t_of(.75); L['destroy'] = write('gs_destroy', np.sin(sweep(40 + 300 * (1 - t / t[-1]) ** 2)) * env(t, .01, .4) + .4 * bronze(t, 165, 5) + .3 * band_noise(len(t), 300, 4000) * (t / t[-1]) ** 2 * env(t, .4, .05), .8)
    for k, v in L.items(): print(f'{k}: {v:.3f}s')


if __name__ == '__main__':
    main()
