"""Original, gentle SFX for the Prologue (Cinder Construct training golem and story UI), synthesized to WAV with numpy.

    python tools/build-prologue-audio.py

assets/prologue/audio/
    cinder_step        small stone footstep (soft tap + grit)
    cinder_activate    core activation: warm rising hum and a soft chime (also the training spawn cue)
    cinder_move        soft stone movement: a short grinding scrape
    cinder_impact      damage impact: a dull stone knock, not threatening
    cinder_break       rock break: crumble of small pebbles
    cinder_shutdown    core shutdown: falling hum that fades to a click
    story_chime        dialogue / record cue: two soft glass notes
    training_complete  tutorial completion: a warm major arpeggio with sparkle
    magma_ambience     gentle magma ambience loop (low bubbling rumble with crackles), 8 s, seamless
Gains, groups and cooldowns are registered in AudioConfig.SFX by tools/build-prologue.py.
"""
import wave
from pathlib import Path
import numpy as np

SR = 44100
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'assets/prologue/audio'
RNG = np.random.default_rng(4242)


def t_of(sec): return np.arange(int(SR * sec)) / SR


def env(t, attack, release):
    total = t[-1]
    return np.clip(t / max(attack, 1e-4), 0, 1) * np.clip((total - t) / max(release, 1e-4), 0, 1)


def band_noise(n, lo, hi):
    spec = np.fft.rfft(RNG.standard_normal(n)); f = np.fft.rfftfreq(n, 1 / SR)
    spec[(f < lo) | (f > hi)] = 0
    x = np.fft.irfft(spec, n); return x / (np.abs(x).max() + 1e-9)


def glass(t, f0, decay=4.0):
    t = np.maximum(t, 0)
    return sum(np.sin(2 * np.pi * f0 * p * t) * np.exp(-t * decay * (1 + i * .8)) / (1 + i) for i, p in enumerate((1, 2.76, 5.4))) * (t > 0)


def write(name, x, gain=.8, fade=True):
    x = np.asarray(x, float); x = x / (np.abs(x).max() + 1e-9) * gain
    if fade:
        n = min(len(x) // 40, 300); x[-n:] *= np.linspace(1, 0, n); x[:24] *= np.linspace(0, 1, 24)
    OUT.mkdir(parents=True, exist_ok=True)
    with wave.open(str(OUT / f'{name}.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())


def knock(t, f, decay):
    return np.sin(2 * np.pi * f * t) * np.exp(-t * decay)


def main():
    t = t_of(.16)
    write('cinder_step', knock(t, 120, 38) + .5 * knock(t, 240, 60) + .35 * band_noise(len(t), 1500, 5000) * np.exp(-t * 55), .55)
    t = t_of(1.1)
    f = 90 + 160 * np.clip(t / .8, 0, 1) ** 1.5
    hum = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(t, .25, .35) + .4 * np.sin(2 * np.pi * np.cumsum(f * 2) / SR) * env(t, .3, .3)
    write('cinder_activate', hum + .5 * glass(t - .7, 660) + .35 * glass(t - .8, 990), .7)
    t = t_of(.35)
    write('cinder_move', band_noise(len(t), 120, 900) * env(t, .06, .12) * (1 + .5 * np.sin(2 * np.pi * 18 * t)) + .3 * knock(t, 70, 12), .45)
    t = t_of(.28)
    write('cinder_impact', knock(t, 160, 30) + .7 * knock(t, 95, 22) + .45 * band_noise(len(t), 600, 3000) * np.exp(-t * 40), .7)
    t = t_of(.9); x = .5 * knock(t, 85, 9)
    for k in range(14):
        d = .02 + RNG.uniform(0, .55); f0 = RNG.uniform(400, 1400); tt = np.maximum(t - d, 0)
        x += (t > d) * np.sin(2 * np.pi * f0 * tt) * np.exp(-tt * RNG.uniform(40, 70)) * RNG.uniform(.3, .7)
    write('cinder_break', x + .5 * band_noise(len(t), 300, 4000) * np.exp(-t * 6) * env(t, .01, .3), .75)
    t = t_of(.8)
    f = 260 * np.exp(-t * 2.2) + 50
    write('cinder_shutdown', np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.5) + .5 * knock(np.maximum(t - .62, 0), 900, 80) * (t > .62), .55)
    t = t_of(.9)
    write('story_chime', glass(t, 784, 5) + .8 * glass(t - .12, 1175, 5), .4)
    t = t_of(2.2); x = np.zeros_like(t)
    for i, f0 in enumerate((392, 494, 587, 784)):
        x += glass(t - i * .14, f0, 2.2) * (1 - i * .08)
    x += .35 * band_noise(len(t), 3000, 9000) * env(t, .5, 1.2) * (t > .45)
    write('training_complete', x, .6)
    # magma ambience: 8 s seamless loop (circular noise + phase-wrapped modulation)
    n = SR * 8; t = np.arange(n) / SR
    rumble = band_noise(n, 30, 140) * (0.7 + .3 * np.sin(2 * np.pi * t / 8))
    bubbles = np.zeros(n)
    for k in range(40):
        c = RNG.integers(0, n); f0 = RNG.uniform(160, 420); L = int(SR * .09); idx = (c + np.arange(L)) % n; tt = np.arange(L) / SR
        bubbles[idx] += np.sin(2 * np.pi * (f0 + 900 * tt) * tt) * np.exp(-tt * 45) * RNG.uniform(.15, .4)
    crackle = band_noise(n, 2500, 7000) * (RNG.random(n) > .9993) * 6
    write('magma_ambience', rumble + bubbles + .4 * crackle, .32, fade=False)
    print('prologue audio written to', OUT.relative_to(ROOT))


if __name__ == '__main__':
    main()
