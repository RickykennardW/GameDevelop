"""Original SFX and ambience for Ember Hollow, Stage 1-3 THE FALLEN OUTPOST and Stage 1-4 LAST DEPARTURE. OGG Opus only.

    $env:GD_BROWSER='C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'
    python tools/compose-outpost-audio.py                       # everything
    python tools/compose-outpost-audio.py --sfx=tremor,ship_liftoff

numpy synthesis with the helpers of tools/compose-story-audio.py (band-limited noise, envelopes, circular adds) and the
local Chromium WebCodecs Opus encoder (tools/audio-codec-browser.py). No samples, downloads or intermediate WAVs.
Written to assets/audio/story/; registered (resources, AudioConfig.SFX) by tools/build-outpost.py.

1-3: outpost_ambience (16 s loop: crackling fires, wind, distant sirens, creaking timber), outpost_explosion, metal_collapse,
     fire_flare, outpost_alarm, civilian_panic, civilian_steps, rescue_chime, spark_crackle, engine_fail, tremor.
1-4: spaceport_ambience (16 s loop: idling engines, a warning tone, wind), evac_alarm, engine_startup, boarding_chime,
     boarding_step, boarding_register, ramp_motor, ship_instability, thruster_ignite, ship_liftoff, countdown_tick.
"""
import asyncio, hashlib, importlib.util, json, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
_s = importlib.util.spec_from_file_location('story_audio', ROOT / 'tools/compose-story-audio.py'); A = importlib.util.module_from_spec(_s); _s.loader.exec_module(A)
SR, tt, env, band, smooth_noise, hz, codec = A.SR, A.tt, A.env, A.band, A.smooth_noise, A.hz, A.codec
RNG = np.random.default_rng(20261212)


def at(x, n, start):   # place x at sample start inside an n-sample buffer (clipped)
    out = np.zeros(n, np.float32); s = int(start * SR); e = min(n, s + len(x))
    if s < n: out[s:e] += x[:e - s]
    return out


def boom(t, f0=42, drop=60, decay=3.0):
    return np.sin(2 * np.pi * (f0 * t + drop * (1 - np.exp(-t * 16)) / 16)) * np.exp(-t * decay)


def crackle(n, rate=40, sharp=.004):   # fire: random pops of filtered noise
    x = np.zeros(n, np.float32)
    for _ in range(int(rate * n / SR)):
        k = RNG.integers(0, n); L = int(SR * RNG.uniform(.002, .012)); s = np.arange(L) / SR
        pop = RNG.normal(0, 1, L) * np.exp(-s / sharp) * RNG.uniform(.2, 1)
        e = min(n, k + L); x[k:e] += pop[:e - k]
    return x


def voice_cry(t, f0, vowel=(700, 1200)):   # breathy formant 'ah' shout (panic): no words
    ph = 2 * np.pi * np.cumsum(f0) / SR; v = np.zeros(len(t))
    for h in range(1, 24):
        fr = f0 * h; w = sum(a * np.exp(-.5 * ((fr - c) / 110) ** 2) for c, a in ((vowel[0], 1), (vowel[1], .55), (2600, .18)))
        v += w * np.sin(h * ph)
    return np.tanh(v * 1.5) * .6 + .25 * band(len(t), 1500, 5000)


def sfx(name):
    if name == 'outpost_ambience':
        n = 16 * SR; t = tt(16); x = .55 * band(n, 60, 900) * (.6 + .4 * np.sin(2 * np.pi * t / 16) ** 2)          # wind and roar of fires
        x += .5 * crackle(n, 55); x += .18 * band(n, 120, 400) * (.5 + .5 * np.sin(2 * np.pi * 3 * t / 16))
        for k, s0 in enumerate((2.5, 9.0)):   # two distant sirens, each rising and falling once
            d = tt(4.2); f = 520 + 160 * np.sin(np.pi * d / 4.2); siren = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * d / 4.2) ** 2
            x += .07 * np.roll(at(siren, n, 0), int(s0 * SR))
        for k in range(5):   # creaking timber
            d = tt(.7); f = RNG.uniform(90, 160) * (1 + .3 * np.sin(2 * np.pi * 7 * d)); c = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * env(d, .5, .05, .15)
            x += .05 * np.roll(at(c * band(len(d), 300, 1800), n, 0), int(RNG.uniform(0, 15) * SR))
        return x
    if name == 'spaceport_ambience':
        n = 16 * SR; t = tt(16); x = .35 * band(n, 50, 700)
        idle = 82 * (1 + .01 * np.sin(2 * np.pi * t / 4)); x += .28 * (np.sin(2 * np.pi * np.cumsum(idle) / SR) + .5 * np.sin(2 * np.pi * np.cumsum(idle * 2.01) / SR))
        x += .12 * band(n, 2000, 6000) * (.5 + .5 * np.sin(2 * np.pi * 2 * t / 16))
        beep = np.zeros(n)
        for s0 in (1, 5, 9, 13):
            d = tt(.35); beep += at(np.sin(2 * np.pi * 988 * d) * env(d, .25, .01, .05), n, s0)
        return x + .08 * beep + .25 * crackle(n, 18)
    if name == 'outpost_explosion':
        t = tt(2.2); x = 1.0 * boom(t, 36, 70, 2.4) + .6 * band(len(t), 200, 3000) * np.exp(-t * 5) + .3 * crackle(len(t), 90) * np.exp(-t * 2)
        return x * .9
    if name == 'metal_collapse':
        t = tt(2.4); x = .6 * boom(t, 50, 30, 4) * (t < 2.4)
        for k in range(9):   # clanks: inharmonic metal partials
            s0 = .15 + k * .22 + RNG.uniform(-.05, .05); d = tt(.6); f = RNG.uniform(180, 520)
            c = sum(np.sin(2 * np.pi * f * r * d) * np.exp(-d * (6 + 3 * r)) for r in (1, 2.76, 5.4)) * RNG.uniform(.3, .7)
            x += at(c, len(t), s0)
        return x + .4 * band(len(t), 300, 4000) * np.exp(-((t - 1.2) ** 2) / .4)
    if name == 'fire_flare':
        t = tt(1.6); x = .8 * band(len(t), 80, 1600) * env(t, .5, .12, .6) + .6 * crackle(len(t), 120) * env(t, .8, .05, .5)
        return x
    if name == 'outpost_alarm':
        t = tt(2.6); f = np.where((t * 2.5) % 1 < .5, 660, 520); x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * .35 + np.sin(2 * np.pi * np.cumsum(f) / SR) * .5
        return x * env(t, 2.2, .05, .3) * .7
    if name == 'civilian_panic':   # two distant cries and hurried breath, no words
        t = tt(1.4); x = np.zeros(len(t))
        for s0, f0, v in ((.0, 310, (750, 1150)), (.45, 240, (650, 1050))):
            d = tt(.7); f = f0 * (1 + .25 * np.sin(np.pi * d / .7)); x += at(voice_cry(d, f, v) * np.sin(np.pi * d / .7) ** 1.5, len(t), s0) * .6
        return x + .25 * band(len(t), 600, 3000) * env(t, 1.2, .1, .2)
    if name == 'civilian_steps':
        t = tt(1.2); x = np.zeros(len(t))
        for k in range(7):
            d = tt(.08); x += at(band(len(d), 150, 2500) * np.exp(-d * 60) * (1 if k % 2 else .8), len(t), .05 + k * .16)
        return x
    if name == 'rescue_chime':
        t = tt(1.4); x = np.zeros(len(t))
        for k, nn in enumerate((76, 81, 85)):
            d = np.maximum(t - k * .09, 0); x += (t >= k * .09) * (np.sin(2 * np.pi * hz(nn) * d) + .3 * np.sin(2 * np.pi * hz(nn) * 2 * d)) * np.exp(-d * 3.2) * .5
        return x + .06 * band(len(t), 4000, 9000) * np.exp(-t * 4)
    if name == 'spark_crackle':
        t = tt(.7); x = crackle(len(t), 220, .0015) * env(t, .4, .005, .2); return x + .2 * band(len(t), 3000, 9000) * np.exp(-t * 9)
    if name == 'engine_fail':   # spool up, cough, sputter, die
        t = tt(2.4); f = 70 + 160 * np.clip(t / 1.1, 0, 1) ** 1.4 * np.where(t < 1.1, 1, np.exp(-(t - 1.1) * 3)); ph = 2 * np.pi * np.cumsum(f) / SR
        gate = np.where(t < 1.1, 1, (np.sin(2 * np.pi * 11 * t) > .2).astype(float))
        x = (np.sin(ph) + .5 * np.sin(2 * ph) + .3 * band(len(t), 400, 3000)) * gate * env(t, 1.9, .2, .4)
        return x + at(1.0 * boom(tt(.9), 60, 40, 7), len(t), 1.12) + .5 * crackle(len(t), 60) * (t > 1.1)
    if name == 'tremor':
        t = tt(3.0); rum = band(len(t), 20, 120) * (1 + .5 * np.sin(2 * np.pi * 5 * t)); x = 1.3 * rum * env(t, 2.2, .6, .7)
        return x + .3 * band(len(t), 300, 2500) * env(t, 2.0, .8, .5) * (np.sin(2 * np.pi * 13 * t) > .3)
    if name == 'evac_alarm':   # two-tone klaxon
        t = tt(2.4); f = np.where((t * 1.6) % 1 < .5, 466, 349); ph = 2 * np.pi * np.cumsum(f) / SR
        return (np.tanh(2.5 * np.sin(ph)) * .6 + .3 * np.sin(3 * ph)) * env(t, 2.1, .03, .2)
    if name == 'engine_startup':   # turbine whine climbing over a deep rumble
        t = tt(3.2); f = 90 + 900 * np.clip(t / 3.0, 0, 1) ** 1.8; ph = 2 * np.pi * np.cumsum(f) / SR
        return (.45 * np.sin(ph) + .25 * np.sin(2.01 * ph) + .6 * band(len(t), 30, 200) * np.clip(t / 2, 0, 1) + .2 * band(len(t), 1500, 6000) * np.clip(t / 3, 0, 1)) * env(t, 3.0, .4, .2)
    if name == 'boarding_chime':
        t = tt(1.4); x = np.zeros(len(t))
        for k, nn in enumerate((79, 74, 79)):
            d = np.maximum(t - k * .28, 0); x += (t >= k * .28) * np.sin(2 * np.pi * hz(nn) * d) * np.exp(-d * 4) * .6
        return x
    if name == 'boarding_step':   # footsteps on a metal ramp
        t = tt(1.0); x = np.zeros(len(t))
        for k in range(5):
            d = tt(.18); f = RNG.uniform(320, 420); x += at((np.sin(2 * np.pi * f * d) + .5 * np.sin(2 * np.pi * f * 2.7 * d)) * np.exp(-d * 30) + .4 * band(len(d), 1000, 5000) * np.exp(-d * 80), len(t), .04 + k * .18)
        return x
    if name == 'boarding_register':
        t = tt(.8); d = np.maximum(t - .12, 0); return np.sin(2 * np.pi * 1318 * t) * env(t, .08, .004, .03) * .6 + (t >= .12) * np.sin(2 * np.pi * 1760 * d) * np.minimum(1, d / .004) * np.exp(-d * 6) * .6
    if name == 'ramp_motor':
        t = tt(1.8); f = 140 + 30 * np.sin(2 * np.pi * 1.2 * t); ph = 2 * np.pi * np.cumsum(f) / SR
        x = (np.sign(np.sin(ph)) * .25 + np.sin(ph) * .4 + .3 * band(len(t), 200, 1500)) * env(t, 1.5, .08, .2)
        return x + at(.8 * boom(tt(.4), 80, 20, 12), len(t), 1.55)
    if name == 'ship_instability':
        t = tt(2.2); rat = (np.sin(2 * np.pi * 23 * t) > 0).astype(float) * band(len(t), 200, 2000); x = .6 * rat * env(t, 1.8, .1, .3)
        f = 60 * (1 + .2 * np.sin(2 * np.pi * 3 * t)); x += .5 * np.sin(2 * np.pi * np.cumsum(f) / SR) * env(t, 2, .2, .2)
        return x + .4 * crackle(len(t), 80, .002)
    if name == 'thruster_ignite':
        t = tt(2.0); x = 1.0 * boom(t, 45, 50, 2.2) + .9 * band(len(t), 80, 4000) * env(t, 1.6, .02, .4)
        return x
    if name == 'ship_liftoff':   # long roar, rising, then fading into the sky (Doppler drop)
        t = tt(5.0); roar = band(len(t), 40, 3000); lvl = np.clip(t / 1.2, 0, 1) * np.exp(-np.maximum(0, t - 2.4) * .9)
        f = 120 * (1 + .6 * np.clip(t / 2.5, 0, 1)) * (1 - .35 * np.clip((t - 2.5) / 2.5, 0, 1)); tone = np.sin(2 * np.pi * np.cumsum(f) / SR)
        return (roar * .9 + tone * .35 + .6 * band(len(t), 20, 90)) * lvl
    if name == 'countdown_tick':
        t = tt(.4); return np.sin(2 * np.pi * 1046 * t) * np.exp(-t * 18) * .7
    raise ValueError(name)


SFX = ['outpost_ambience', 'outpost_explosion', 'metal_collapse', 'fire_flare', 'outpost_alarm', 'civilian_panic', 'civilian_steps', 'rescue_chime',
       'spark_crackle', 'engine_fail', 'tremor', 'spaceport_ambience', 'evac_alarm', 'engine_startup', 'boarding_chime', 'boarding_step',
       'boarding_register', 'ramp_motor', 'ship_instability', 'thruster_ignite', 'ship_liftoff', 'countdown_tick']
LOOPS = ('outpost_ambience', 'spaceport_ambience'); GAIN = {**{k: .5 for k in LOOPS}, 'outpost_alarm': .5, 'evac_alarm': .5, 'ramp_motor': .6}   # square-ish tones overshoot after encoding


async def main(only=None):
    out = []; folder = ROOT / 'assets/audio/story'; folder.mkdir(parents=True, exist_ok=True)
    async with codec.Codec() as c:
        for name in (only or SFX):
            x = np.asarray(sfx(name), np.float64); x -= x.mean(); x = x / (np.abs(x).max() + 1e-9) * GAIN.get(name, .64)
            if name not in LOOPS: x[-300:] *= np.linspace(1, 0, 300); x[:48] *= np.linspace(0, 1, 48)
            data, m = await c.encode(x.astype(np.float32), 64000); target = folder / f'{name}.ogg'; target.write_bytes(data)
            assert m['peak'] < .8 and m['rms'] > .01, (name, m)
            out.append({'id': name, 'file': target.relative_to(ROOT).as_posix(), 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'decoded': m}); print('SFX', name, len(data), flush=True)
    path = ROOT / 'ArtSource/Audio/outpost-audio-manifest.json'
    if only and path.is_file(): out = [a for a in json.loads(path.read_text(encoding='utf-8'))['assets'] if a['id'] not in only] + out
    path.write_text(json.dumps({'method': 'numpy synthesis (tools/compose-outpost-audio.py), local Chromium WebCodecs Opus 64k mono; no samples or downloads', 'sampleRate': SR, 'assets': out}, indent=1) + '\n', encoding='utf-8')


if __name__ == '__main__':
    picked = [a.split('=', 1)[1].split(',') for a in sys.argv[1:] if a.startswith('--sfx=')]
    asyncio.run(main(picked[0] if picked else None))
