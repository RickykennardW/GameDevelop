"""Original environment audio of Chapters 2-5 (2026-12-15): one 16 s loop and five soft accents per chapter. OGG Opus.

    $env:GD_BROWSER='C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'
    python tools/compose-map-ambience-audio.py [--sfx=tide_loop,...]

numpy synthesis with the helpers of tools/compose-story-audio.py and tools/compose-outpost-audio.py, local Chromium Opus
encoder; no samples or downloads. Written to assets/audio/ambience/; registered and wired by tools/build-map-ambience.py.
"""
import asyncio, hashlib, importlib.util, json, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
_s = importlib.util.spec_from_file_location('outpost_audio', ROOT / 'tools/compose-outpost-audio.py'); O = importlib.util.module_from_spec(_s); _s.loader.exec_module(O)
SR, tt, env, band, codec, at, boom, crackle = O.SR, O.tt, O.env, O.band, O.codec, O.at, O.boom, O.crackle
RNG = np.random.default_rng(20261215); TAU = 2 * np.pi; N = 16 * SR


def lfo(t, cycles, lo, hi, ph=0.0): return lo + (hi - lo) * (.5 + .5 * np.sin(TAU * cycles * t / 16 + ph))   # whole cycles: the loop stays seamless
def tone(t, f, k=1.0): return np.sin(TAU * np.round(f * 16) / 16 * t) * k
def bell(sec, f, ratios=(1, 2.76, 5.4), decay=2.2): t = tt(sec); return sum(np.sin(TAU * f * r * t) * np.exp(-t * decay * (1 + .6 * i)) / (1 + i) for i, r in enumerate(ratios))
def creak(sec, f0, f1, rough=9): t = tt(sec); f = np.linspace(f0, f1, len(t)) * (1 + .12 * np.sin(TAU * rough * t)); return np.tanh(3 * np.sin(TAU * np.cumsum(f) / SR)) * band(len(t), 150, 1800) * np.sin(np.pi * t / sec) ** .7
def glide(sec, pts): t = tt(sec); f = np.interp(t / sec, [p[0] for p in pts], [p[1] for p in pts]); return np.sin(TAU * np.cumsum(f) / SR) * np.sin(np.pi * t / sec) ** 1.4


def sfx(name):
    t = tt(16)
    if name == 'tide_loop':     # moving water over a deep resonance
        return .6 * band(N, 120, 700) * lfo(t, 2, .25, 1) ** 1.6 + .3 * band(N, 900, 3200) * lfo(t, 3, .05, .7, 1.1) ** 2 + .3 * tone(t, 55) * lfo(t, 1, .4, 1) + .16 * tone(t, 82.5) * lfo(t, 2, 0, 1, 2)
    if name == 'grove_loop':    # leaves in slow wind, a warm low hum, tiny insects
        return .5 * band(N, 500, 3800) * lfo(t, 2, .2, 1) ** 1.8 + .25 * band(N, 80, 350) * lfo(t, 1, .4, 1) + .05 * tone(t, 3900) * (np.sin(TAU * 11 * t) > .4) * lfo(t, 4, 0, 1, .7) ** 3 + .14 * tone(t, 110) * lfo(t, 1, .4, 1, 2)
    if name == 'frost_loop':    # hollow wind with a whistling edge
        return .75 * band(N, 180, 900) * lfo(t, 2, .2, 1) ** 1.5 + .35 * band(N, 1400, 2100) * lfo(t, 3, 0, .9, .8) ** 2.4 + .25 * band(N, 3500, 8000) * lfo(t, 5, .05, .5, 2) ** 2 + .14 * tone(t, 49)
    if name == 'nexus_loop':    # beating cosmic chord, slow mechanical turn
        x = sum(a * tone(t, f) * lfo(t, c, .3, 1, c) for f, a, c in ((55, .4, 1), (55.25, .4, 2), (82.4, .25, 3), (110.2, .18, 2), (164.9, .1, 5), (220.4, .07, 4)))
        return x + .22 * band(N, 60, 260) * lfo(t, 8, .2, 1) ** 2 + .06 * band(N, 3000, 7000) * lfo(t, 3, 0, 1) ** 3
    if name == 'tide_drops':
        y = tt(1.6); x = np.zeros(len(y))
        for s0, f in ((.0, 900), (.31, 1250), (.62, 760), (1.0, 1120)): d = tt(.3); x += at(np.sin(TAU * np.cumsum(f * (1 + .9 * np.exp(-d * 40) + .35 * d)) / SR) * np.exp(-d * 22), len(y), s0) * .7
        return x + .25 * np.roll(x, int(.12 * SR))
    if name == 'tide_deep': return glide(3.4, ((0, 70), (.5, 92), (1, 58))) + .4 * glide(3.4, ((0, 140), (.5, 186), (1, 115))) + .12 * band(len(tt(3.4)), 60, 300) * np.sin(np.pi * tt(3.4) / 3.4)   # distant, slow
    if name == 'tide_machine':
        y = tt(2.2); pump = np.maximum(0, np.sin(TAU * 1.8 * y)) ** 6; return (.6 * band(len(y), 90, 500) * pump + .3 * band(len(y), 1500, 5000) * np.roll(pump, int(.1 * SR)) + .2 * np.sin(TAU * 47 * y) * pump) * env(y, 1.9, .15, .25)
    if name == 'tide_bell': return bell(3.2, 196, (1, 2.0, 2.76, 5.4), 1.3)
    if name == 'tide_bubbles':
        y = tt(1.4); x = np.zeros(len(y))
        for k in range(14): d = tt(.09); f = RNG.uniform(350, 900); x += at(np.sin(TAU * np.cumsum(f * (1 + 4 * d)) / SR) * np.sin(np.pi * d / .09), len(y), RNG.uniform(0, 1.25)) * RNG.uniform(.3, .8)
        return x
    if name == 'grove_creak': return creak(1.9, 130, 85, 7) + .4 * creak(1.9, 210, 160, 11)
    if name == 'grove_call': y = glide(1.5, ((0, 620), (.3, 880), (.6, 700), (1, 540))); return y + .3 * np.roll(y, int(.16 * SR)) + .15 * glide(1.5, ((0, 1240), (.3, 1760), (.6, 1400), (1, 1080)))
    if name == 'grove_bloom':
        y = tt(2.4); x = np.zeros(len(y))
        for k, f in enumerate((523.3, 659.3, 784, 1046.5)): d = np.maximum(y - k * .16, 0); x += (y >= k * .16) * np.sin(TAU * f * d) * np.minimum(1, d / .05) * np.exp(-d * 2) * .4
        return x
    if name == 'grove_rustle': y = tt(1.6); return band(len(y), 1200, 6500) * np.sin(np.pi * y / 1.6) ** 2 * (.5 + .5 * np.sin(TAU * 9 * y) * np.sin(TAU * 2.3 * y))
    if name == 'grove_blight': y = tt(2.2); b = np.sin(np.pi * y / 2.2) ** 2; return (.6 * np.sin(TAU * np.cumsum(62 + 9 * np.sin(TAU * 4 * y)) / SR) + .35 * band(len(y), 120, 620) * (.5 + .5 * np.sin(TAU * 5 * y))) * b
    if name == 'frost_crack':
        y = tt(1.7); x = np.zeros(len(y))
        for s0, g in ((0, 1), (.09, .5), (.22, .75), (.7, .35)): d = tt(.4); x += at((band(len(d), 900, 7000) * np.exp(-d * 55) + .5 * np.sin(TAU * np.cumsum(1500 * np.exp(-d * 18) + 180) / SR) * np.exp(-d * 14)) * g, len(y), s0)
        return x
    if name == 'frost_glacier': y = tt(3.4); return (.9 * band(len(y), 28, 130) * (1 + .5 * np.sin(TAU * 3.1 * y)) + .16 * creak(3.4, 95, 60, 5)[:len(y)]) * np.sin(np.pi * y / 3.4) ** 1.2
    if name == 'frost_gust': y = tt(3.0); return (band(len(y), 300, 1400) + .5 * band(len(y), 2000, 5200)) * np.sin(np.pi * y / 3.0) ** 2.4
    if name == 'frost_machine': y = tt(1.8); g = (np.sin(TAU * 6.5 * y) > .1) * (np.sin(TAU * 1.7 * y + 1) > -.4); return (.5 * np.tanh(2 * np.sin(TAU * 98 * y)) + .3 * band(len(y), 1500, 5000)) * g * env(y, 1.4, .03, .3) * .8
    if name == 'frost_chime': return sum(at(bell(1.6, f, (1, 2.76, 5.1), 3), len(tt(2.4)), s0) * .6 for f, s0 in ((1318, 0), (1760, .22), (1567, .5)))
    if name == 'nexus_arc': y = tt(1.1); g = (RNG.random(22) > .4).repeat(int(len(y) / 22) + 1)[:len(y)]; return (.5 * np.tanh(4 * np.sin(TAU * 120 * y)) * band(len(y), 400, 5200) + .4 * crackle(len(y), 160, .0015)) * g * env(y, .8, .005, .25)
    if name == 'nexus_pulse': y = tt(2.6); p = np.exp(-((y - .5) / .28) ** 2) + .6 * np.exp(-((y - 1.4) / .35) ** 2); return (.7 * np.sin(TAU * np.cumsum(52 + 30 * p) / SR) + .3 * np.sin(TAU * 156 * y) + .12 * band(len(y), 500, 1800)) * p
    if name == 'nexus_gears':
        y = tt(2.0); x = np.zeros(len(y))
        for k in range(8): d = tt(.2); x += at((bell(.2, 640 + 90 * (k % 2), (1, 2.3, 3.9), 18) * .6 + band(len(d), 1000, 6000) * np.exp(-d * 70) * .5), len(y), .05 + k * .22)
        return x + .15 * band(len(y), 80, 300) * env(y, 1.8, .1, .2)
    if name == 'nexus_stars': return sum(at(bell(2.2, f, (1, 1.5, 2.01), 1.7), len(tt(3.2)), s0) * .5 for f, s0 in ((440, 0), (659.3, .35), (587.3, .8)))
    if name == 'nexus_warp': y = tt(2.4); x = glide(2.4, ((0, 180), (.45, 520), (.55, 480), (1, 120))); return (x + .5 * np.roll(x, int(.03 * SR))) * (.7 + .3 * np.sin(TAU * 17 * y)) + .12 * band(len(y), 900, 3000) * np.sin(np.pi * y / 2.4) ** 3
    raise ValueError(name)


SFX = ['tide_loop', 'tide_drops', 'tide_deep', 'tide_machine', 'tide_bell', 'tide_bubbles', 'grove_loop', 'grove_creak', 'grove_call', 'grove_bloom', 'grove_rustle', 'grove_blight',
       'frost_loop', 'frost_crack', 'frost_glacier', 'frost_gust', 'frost_machine', 'frost_chime', 'nexus_loop', 'nexus_arc', 'nexus_pulse', 'nexus_gears', 'nexus_stars', 'nexus_warp']


async def main(only=None):
    out = []; folder = ROOT / 'assets/audio/ambience'; folder.mkdir(parents=True, exist_ok=True)
    async with codec.Codec() as c:
        for name in (only or SFX):
            x = np.asarray(sfx(name), np.float64); x -= x.mean(); loop = name.endswith('_loop'); x = x / (np.abs(x).max() + 1e-9) * (.5 if loop else .55)
            if not loop: k = int(.02 * SR); x[-k:] *= np.linspace(1, 0, k); x[:200] *= np.linspace(0, 1, 200)
            data, m = await c.encode(x.astype(np.float32), 64000); target = folder / f'{name}.ogg'; target.write_bytes(data)
            assert m['peak'] < .8 and m['rms'] > .01, (name, m)
            out.append({'id': name, 'file': target.relative_to(ROOT).as_posix(), 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'decoded': m}); print(name, len(data), round(m['peak'], 2), round(m['rms'], 3), flush=True)
    path = ROOT / 'ArtSource/Audio/map-ambience-audio-manifest.json'
    if only and path.is_file(): out = [a for a in json.loads(path.read_text(encoding='utf-8'))['assets'] if a['id'] not in only] + out
    path.write_text(json.dumps({'method': 'numpy synthesis (tools/compose-map-ambience-audio.py), local Chromium WebCodecs Opus 64k mono; no samples or downloads', 'sampleRate': SR, 'assets': out}, indent=1) + '\n', encoding='utf-8')


if __name__ == '__main__':
    picked = [a.split('=', 1)[1].split(',') for a in sys.argv[1:] if a.startswith('--sfx=')]
    asyncio.run(main(picked[0] if picked else None))
