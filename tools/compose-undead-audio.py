"""Original sound for JACK, THE UNDEAD COMMANDER: his nonverbal voice, the vertical portal, his skills and the Stage 1-5
soundtrack "The Fallen Commander". Everything is synthesised here with numpy on the kit of tools/compose-story-audio.py and
encoded by the local Chromium Opus encoder. No samples, downloads, text to speech or external service.

Voice: a throat model. A rough, jittering low pulse train is shaped by moving mouth formants, broken up by a slower growl
rattle, mixed with breath noise, then rung through the hollow of his armour. There are no words and no syllables.

Music: D minor, 96 BPM, 56 bars (140 s). Eight bars of intro tension, main theme, a hollow choir break, the theme again with
brass and full drums. Every note and the hall reverb wrap around the loop point, so the loop has no seam.

    python tools/compose-undead-audio.py                 everything, then register
    python tools/compose-undead-audio.py --only=a,b      only these files ("music" for the soundtrack), then register
"""
import asyncio, hashlib, importlib.util, json, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
def module(name, file):
    s = importlib.util.spec_from_file_location(name, ROOT / 'tools' / file); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
A = module('story_audio', 'compose-story-audio.py'); J = module('jack_audio', 'compose-jack-audio.py')
SR, env, band, hz, inst, drum, add = A.SR, A.env, A.band, A.hz, A.inst, A.drum, A.add
def tt(sec): return np.arange(round(sec * SR)) / SR   # 64-bit: in 32-bit sin(pi) is slightly negative and breaks the power curves

# AudioConfig id: (file, duration, gain, group, cooldown). Voice cues hold a long cooldown: one line, one growl.
VOICE = {'JackIdleBreath': ('jack_idle_breath', 2.2, .3, 'low', 4), 'JackLowGrowl': ('jack_low_growl', 1.9, .6, 'medium', 1.5),
         'JackThreatGrowl': ('jack_threat_growl', 2.3, .7, 'medium', 1.5), 'JackAngryRoar': ('jack_angry_roar', 2.5, .85, 'high', 2),
         'JackLaughShort': ('jack_laugh_short', 1.7, .7, 'medium', 1.5), 'JackLaughSinister': ('jack_laugh_sinister', 3.6, .8, 'high', 3),
         'JackAttackGrunt': ('jack_attack_grunt', .75, .55, 'medium', .6), 'JackFireballCast': ('jack_fireball_cast', 1.7, .7, 'medium', 1),
         'JackSummonRoar': ('jack_summon_roar', 2.7, .85, 'high', 2), 'JackDamageGrunt': ('jack_damage_grunt', .6, .42, 'medium', 2.5),
         'JackDefeatGroan': ('jack_defeat_groan', 3.0, .85, 'high', 2), 'JackPortalLaugh': ('jack_portal_laugh', 4.4, .9, 'high', 4)}
FX = {'RiftCharge': ('rift_charge', 1.6, .55, 'medium', 1), 'RiftOpen': ('rift_open', 1.9, .75, 'high', .8), 'RiftHum': ('rift_hum', 3.0, .3, 'low', 2),
      'RiftPass': ('rift_pass', 1.2, .6, 'medium', .4), 'RiftSuction': ('rift_suction', 3.6, .75, 'high', 2), 'RiftClose': ('rift_close', 1.6, .7, 'medium', .8),
      'FireGather': ('fire_gather', 1.5, .6, 'medium', 1), 'FireThrow': ('fire_throw', .9, .65, 'medium', .4), 'FireImpact': ('fire_impact', 1.7, .85, 'high', .6),
      'GroundRumble': ('ground_rumble', 2.4, .65, 'medium', 1), 'StoneCrack': ('stone_crack', .9, .55, 'medium', .5), 'RiftEmerge': ('rift_emerge', 1.3, .5, 'medium', .5),
      'HoundGrowl': ('hound_growl', 1.1, .5, 'medium', .6), 'SwordSwing': ('sword_swing', .55, .55, 'medium', .3), 'SwordImpact': ('sword_impact', .9, .55, 'medium', .2)}
FOLDER = 'assets/audio/undead'


def slow(n, hertz):   # smooth random curve, -1..1
    k = max(4, int(n / SR * hertz) + 3); return np.interp(np.arange(n), np.linspace(0, n, k), A.RNG.uniform(-1, 1, k))
def points(t, *p): return np.interp(t, [a for a, _ in p], [b for _, b in p])
def hollow(x, wet=.5):   # the ring of an empty suit of armour around the throat
    t = tt(.32); ir = sum(g * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, g, d in ((138, 1, .07), (226, .8, .06), (371, .55, .05), (604, .3, .035), (987, .14, .02)))
    ir[int(.041 * SR)] += 6; ir[int(.073 * SR)] += 4; y = np.convolve(x, ir)[:len(x)]; return x + wet * y / (np.abs(y).max() + 1e-9) * np.abs(x).max()


def voice(t, pitch, amp, mouth, rough=.6, breath=.25):
    """pitch Hz, amp 0..1 and mouth 0 (closed) .. 1 (open) are curves over t."""
    n = len(t); f0 = pitch * (1 + .035 * slow(n, 24) + .02 * slow(n, 70)); ph = 2 * np.pi * np.cumsum(f0) / SR; x = np.zeros(n)
    F = [(290 + 360 * mouth, 95 + 40 * mouth, 1), (720 + 360 * mouth, 120, .55), (2050 + 420 * mouth, 230, .16 + .12 * mouth), (3100, 320, .05)]
    for h in range(1, 64):
        f = f0 * h
        if f.min() > 4200: break
        w = .05 / h + sum(a * np.exp(-.5 * ((f - c) / b) ** 2) for c, b, a in F); x += w * h ** -.25 * np.sin(h * ph + .5 * np.sin(ph * .5) * rough)
    rattle = 1 - rough * .55 * (.5 + .5 * np.sin(ph * .5)) - rough * .25 * (.5 + .5 * np.sin(2 * np.pi * np.cumsum(23 + 5 * slow(n, 6)) / SR))
    x = np.tanh(2.2 * x * rattle / (np.abs(x).max() + 1e-9)); air = band(n, 250, 1500) + .6 * band(n, 1500, 4200) * mouth
    return hollow((x + breath * air * (.6 + .4 * rattle)) * amp)


def laugh(sec, bursts, base, deep=1.0):
    """bursts: (start, length, loudness, pitch factor)."""
    t = tt(sec); amp = np.zeros(len(t)); pitch = np.full(len(t), base); mouth = np.full(len(t), .25)
    for s, d, g, k in bursts:
        u = (t - s) / d; on = (u >= 0) & (u <= 1); e = np.where(on, np.sin(np.pi * np.clip(u, 0, 1) ** .55) ** .8, 0); amp += g * e
        pitch = np.where(on, base * k * (1.18 - .34 * u), pitch); mouth = np.where(on, .3 + .65 * e, mouth)
    return voice(t, pitch * deep, np.clip(amp + .05 * np.sin(np.pi * t / sec), 0, 1), mouth, .62, .34)


def sound(name):
    d = next(v[1] for v in {**VOICE, **FX}.values() if v[0] == name); t = tt(d); n = len(t); u = t / d
    if name == 'jack_idle_breath':
        inh = np.where(t < .95, np.sin(np.pi * np.clip(t / .95, 0, 1)) ** 1.4, 0); out = np.where(t > 1, np.sin(np.pi * np.clip((t - 1) / 1.2, 0, 1)) ** 1.1, 0)
        return hollow(.5 * band(n, 500, 1900) * inh + .7 * band(n, 180, 900) * out) + .5 * voice(t, points(t, (0, 46), (d, 40)), out, .2 + 0 * t, .8, .2)
    if name == 'jack_low_growl': return voice(t, points(t, (0, 50), (.7, 58), (d, 43)), np.sin(np.pi * u) ** .7, .15 + .25 * np.sin(np.pi * u), .85, .2)
    if name == 'jack_threat_growl': return voice(t, points(t, (0, 46), (1.3, 74), (d, 52)), points(t, (0, 0), (.4, .6), (1.4, 1), (1.8, .7), (d, 0)), points(t, (0, .1), (1.4, .75), (d, .2)), .9, .28)
    if name == 'jack_angry_roar': return voice(t, points(t, (0, 60), (.25, 112), (1.2, 98), (d, 48)), points(t, (0, 0), (.1, .9), (.5, 1), (1.6, .75), (d, 0)), points(t, (0, .3), (.2, 1), (1.5, .9), (d, .2)), .8, .45) + .25 * np.exp(-t * 3) * np.sin(2 * np.pi * 41 * t)
    if name == 'jack_summon_roar': return voice(t, points(t, (0, 44), (.7, 66), (1.0, 104), (1.9, 92), (d, 40)), points(t, (0, 0), (.6, .5), (1.0, 1), (1.9, .85), (d, 0)), points(t, (0, .1), (.8, .4), (1.1, 1), (d, .25)), .88, .42)
    if name == 'jack_laugh_short': return laugh(d, [(.05, .3, .85, 1.1), (.42, .3, 1, 1.0), (.82, .5, .85, .86)], 72)
    if name == 'jack_laugh_sinister': return laugh(d, [(.05, .42, .5, .84), (.55, .27, .75, 1.02), (.86, .27, .9, 1.1), (1.17, .27, 1, 1.12), (1.48, .28, .95, 1.06), (1.82, .32, .85, .98), (2.22, .38, .75, .9), (2.7, .75, .6, .76)], 70)
    if name == 'jack_portal_laugh':
        x = laugh(d, [(.05, .55, .6, .8), (.7, .3, .8, 1.0), (1.05, .3, .95, 1.12), (1.4, .3, 1, 1.2), (1.75, .3, 1, 1.16), (2.1, .32, .95, 1.08), (2.5, .36, .9, 1.0), (2.95, .42, .8, .9), (3.45, .85, .65, .74)], 66)
        y = x.copy()                                                  # heard through the open rift: dark echoes
        for k, g in ((.17, .4), (.31, .28), (.52, .18)): s = int(k * SR); y[s:] += g * x[:-s]
        return y
    if name == 'jack_attack_grunt': return voice(t, points(t, (0, 92), (.12, 108), (d, 56)), np.minimum(1, t / .03) * np.exp(-np.maximum(0, t - .16) * 7), points(t, (0, .9), (d, .2)), .7, .5)
    if name == 'jack_damage_grunt': return voice(t, points(t, (0, 84), (d, 50)), np.minimum(1, t / .02) * np.exp(-np.maximum(0, t - .1) * 8), points(t, (0, .55), (d, .1)), .85, .4)
    if name == 'jack_fireball_cast': return voice(t, points(t, (0, 48), (1.0, 78), (1.12, 118), (d, 60)), points(t, (0, 0), (.9, .5), (1.12, 1), (1.3, .8), (d, 0)), points(t, (0, .1), (1.0, .4), (1.12, 1), (d, .3)), .85, .4)
    if name == 'jack_defeat_groan': return voice(t, points(t, (0, 88), (.5, 70), (1.6, 52), (d, 34)), points(t, (0, 0), (.08, 1), (.8, .7), (1.8, .5), (d, 0)), points(t, (0, .8), (1.0, .45), (d, .08)), .8, .45) + .3 * np.exp(-np.maximum(0, t - 1.5) * 9) * (t > 1.5) * np.sin(2 * np.pi * 52 * t)
    swirl = lambda lo, hi, rate: band(n, lo, hi) * (.62 + .38 * np.sin(2 * np.pi * np.cumsum(rate + 0 * t) / SR))
    glide = lambda a, b, k=1: np.sin(2 * np.pi * np.cumsum(a * (b / a) ** (u ** k)) / SR)
    if name == 'rift_charge': return (.5 * glide(38, 120, 1.6) + .3 * glide(57, 184, 1.6) + .5 * swirl(200, 2600, 3 + 11 * u)) * u ** 1.4 * np.clip((1 - u) / .04, 0, 1)
    if name == 'rift_open':
        hit = np.exp(-t * 5); x = .9 * np.sin(2 * np.pi * (34 * t + 60 * (1 - np.exp(-t * 14)) / 14)) * np.exp(-t * 2.4) + .6 * band(n, 500, 7000) * hit * np.minimum(1, t / .004) + .5 * swirl(90, 900, 6 - 3 * u) * np.sin(np.pi * u) ** .6
        for f, g in ((311, .16), (466, .12), (659, .08), (932, .05)): x += g * np.sin(2 * np.pi * f * t + 3 * np.sin(2 * np.pi * 3.1 * t)) * np.exp(-t * 1.9)
        return x
    if name == 'rift_hum': return (np.sin(2 * np.pi * 46 * t) + .5 * np.sin(2 * np.pi * 69.3 * t + 2 * np.sin(2 * np.pi * .9 * t)) + .28 * np.sin(2 * np.pi * 139 * t + np.sin(2 * np.pi * 1.7 * t)) + .4 * swirl(120, 700, 2.2)) * np.sin(np.pi * u) ** .5
    if name == 'rift_pass': return (swirl(250, 3800, 13 - 8 * u) + .7 * glide(150, 52)) * np.sin(np.pi * u ** .6) ** 1.2
    if name == 'rift_suction':
        rise = u ** .8; return (band(n, 90, 700) * (.5 + .5 * rise) + .8 * swirl(700, 5200, 4 + 12 * u) * rise + .7 * glide(44, 96) + .3 * glide(66, 151)) * np.minimum(1, t / .5) * np.clip((1 - u) / .06, 0, 1)
    if name == 'rift_close': return (swirl(200, 3600, 5 + 16 * u) * u ** 1.1 + .6 * glide(60, 170, 2)) * np.clip((.74 - u) / .03, 0, 1) + (t > .74 * d) * (np.sin(2 * np.pi * 39 * t) + .6 * band(n, 300, 5000)) * np.exp(-np.maximum(0, t - .74 * d) * 13)
    crackle = np.zeros(n)
    for k in range(int(d * 34)):
        i = A.RNG.integers(0, max(1, n - 2200)); crackle[i:i + 2200] += A.RNG.uniform(.2, 1) * np.exp(-np.arange(2200) / SR * 420) * A.RNG.normal(0, 1, 2200)
    if name == 'fire_gather': return (band(n, 70, 800) * .8 + swirl(800, 5000, 9 + 6 * u) * .5 + .25 * crackle + .4 * glide(50, 130)) * u ** 1.1 * np.clip((1 - u) / .05, 0, 1)
    if name == 'fire_throw': return (band(n, 200, 4200) + .6 * glide(240, 60) + .2 * crackle) * np.minimum(1, t / .03) * np.exp(-t * 4.2)
    if name == 'fire_impact': return .95 * np.sin(2 * np.pi * (36 * t + 95 * (1 - np.exp(-t * 17)) / 17)) * np.exp(-t * 3.4) + .8 * band(n, 120, 5000) * np.exp(-t * 6) * np.minimum(1, t / .003) + .35 * band(n, 60, 500) * np.exp(-t * 2) + .18 * crackle * np.exp(-t * 1.6)
    if name == 'ground_rumble': return (band(n, 22, 95) * 1.2 + band(n, 95, 320) * .4 * (.5 + .5 * slow(n, 9))) * np.sin(np.pi * u ** .7) ** .8 + .07 * crackle * np.sin(np.pi * u)
    if name == 'stone_crack':
        x = np.zeros(n)
        for s, g in ((0, 1), (.07, .6), (.16, .8), (.29, .5), (.38, .35)): v = np.maximum(0, t - s); x += (t >= s) * g * (band(n, 500, 6500) * np.exp(-v * 46) + .6 * np.sin(2 * np.pi * 105 * v) * np.exp(-v * 24))
        return x + .16 * crackle * np.exp(-t * 4)
    if name == 'rift_emerge': return (swirl(150, 2400, 8) * .7 + .6 * glide(52, 118)) * np.sin(np.pi * u ** .5) ** 1.3 + .12 * crackle * (1 - u)
    if name == 'hound_growl': return voice(t, points(t, (0, 96), (.4, 128), (d, 82)), np.sin(np.pi * u ** .7), .3 + .4 * np.sin(np.pi * u), .95, .4)
    if name == 'sword_swing': return (band(n, 400, 3600) + .4 * glide(420, 120)) * np.sin(np.pi * u ** .8) ** 2.4
    if name == 'sword_impact': return .8 * np.sin(2 * np.pi * (48 * t + 70 * (1 - np.exp(-t * 26)) / 26)) * np.exp(-t * 8) + .5 * band(n, 300, 5200) * np.exp(-t * 12) + sum(g * np.sin(2 * np.pi * f * t) * np.exp(-t * q) for f, g, q in ((233, .25, 7), (587, .14, 10), (1129, .08, 14))) + .1 * crackle * np.exp(-t * 3)
    raise ValueError(name)


def fallen_commander():
    bpm, bars = 96, 56; beat = 60 / bpm; bar = 4 * beat; dur = bars * bar; mix = np.zeros((round(dur * SR), 2), np.float32); n = len(mix); t = np.arange(n, dtype=np.float32) / SR
    # Dm - Bb - Gm - A, with the Phrygian E flat leaning on the tonic before each return
    chords = [(26, [50, 53, 57]), (34, [50, 53, 58]), (31, [50, 55, 58]), (33, [49, 52, 57]), (26, [50, 53, 57]), (29, [48, 53, 57]), (27, [51, 55, 58]), (33, [49, 52, 57])]
    ost = [0, 0, 7, 0, 8, 7, 3, 2]                                    # relentless low-string figure, semitones above the root
    fd = round(hz(26) * dur) / dur; bed = band(n, 24, 110)
    for c in range(2): mix[:, c] += .035 * np.sin(2 * np.pi * fd * t + c * .3) + .012 * np.sin(2 * np.pi * fd * 3 * t + c) + .02 * bed * (.7 + .3 * np.sin(2 * np.pi * 5 * t / dur))
    def brass(note, gate):
        x = inst('horn', note, gate) + .6 * inst('horn', note - 12, gate, .7); return np.tanh(2.4 * x) * .4
    for b in range(bars):
        at = b * bar; bass, notes = chords[(b // 2) % 8]; intro, brk = b < 8, 28 <= b < 36; full = 36 <= b or 16 <= b < 28; last = b % 8 == 7
        if b % 2 == 0:
            for i, nn in enumerate(notes):
                add(mix, inst('choir', nn - 12, 2 * bar, i + .4), at, .13 if brk or intro else .085, -.6 + i * .6)
                if full or brk: add(mix, inst('choir', nn, 2 * bar, i + 1.4), at, .06 if brk else .05, .5 - i * .5)
                add(mix, inst('pad', nn - 12, 2 * bar, i * .8), at, .07, -.4 + i * .4)
            add(mix, inst('lowstrings', bass + 12, 1.95 * bar, .3), at, .1, 0); add(mix, inst('lowstrings', bass + 19, 1.95 * bar, .9), at, .055, .25)
        if intro:                                                     # heartbeats, then a slow build
            add(mix, drum(1.1, 33, True), at, .3, 0); add(mix, drum(.9, 33, True), at + .75 * beat, .17, 0)
            if b >= 4:
                for s in range(8): add(mix, inst('lowstrings', bass + 12 + ost[s], .4 * beat, s * .5), at + s * .5 * beat, .03 + .012 * (b - 4), -.3 if s % 2 else .3)
            if b == 7:
                for s in range(12): add(mix, drum(.5, 38 + s // 4), at + (1 + s * .25) * beat, .06 + s * .018, -.4 + s * .07)
        elif not brk:
            for s in range(16):                                       # sixteenth pulse: low strings and muted bass
                k = ost[(s // 2) % 8] if s % 2 == 0 else 0
                add(mix, inst('lowstrings', bass + 12 + k, .2 * beat if s % 2 else .38 * beat, s * .37), at + s * .25 * beat, .075 if s % 4 == 0 else .05 if s % 2 == 0 else .026, -.4 if s % 2 else .4)
            for p in (0, 1.5, 2, 3, 3.5): add(mix, inst('bass', bass + 12, .35 * beat), at + p * beat, .14, 0)
            for p, g, lo in ((0, .36, 33), (.75, .16, 38), (1.5, .2, 36), (2, .3, 33), (2.75, .15, 40), (3.5, .2, 36)): add(mix, drum(.9, lo, p in (0, 2)), at + p * beat, g * (1.1 if full else .85), .12 if lo > 35 else 0)
            if full:
                for p in (1, 3): add(mix, A.smooth_noise(round(.2 * SR), 4) * np.exp(-tt(.2) * 20), at + p * beat, .22, -.2)          # dry rim of skin
            if last:
                for s in range(8): add(mix, drum(.45, 36 + s), at + (2 + s * .25) * beat, .11 + .02 * s, -.5 + s * .13)
        else:                                                         # the hollow break: lone drum, bell, breathing choir
            if b % 2 == 0: add(mix, drum(1.4, 31, True), at, .32, 0); add(mix, inst('bell', 38 + 12, 2), at, .1, -.3)
            if b >= 34:
                for s in range(8 * (b - 33)): add(mix, drum(.5, 36), at + s * bar / (8 * (b - 33)), .07 + .012 * s / (b - 33), 0)
        if b in (8, 16, 24, 36, 44, 52): add(mix, inst('bell', 50, 3, b), at, .09, .35); add(mix, drum(1.6, 28, True), at, .34, 0)
    # The Emberfall motif, minor and an octave down, carried by dark brass; the second half answers itself in the strings.
    theme = [(0, 7, 1.5), (1.5, 12, 1.5), (3, 11, 1), (4, 8, 2), (6, 7, 2), (8, 5, 1.5), (9.5, 8, 1.5), (11, 7, 1), (12, 3, 2), (14, 1, 1), (15, 0, 1)]
    for start, g, octave in ((8, .16, 0), (12, .17, 0), (20, .2, 0), (24, .2, 0), (36, .24, 0), (40, .24, 0), (44, .25, 0), (48, .26, 0), (52, .22, 0)):
        for p, st, d in theme: add(mix, brass(38 + st + 12 * octave, d * beat * .9), start * bar + p * beat, g, -.15)
        if start >= 36:
            for p, st, d in theme: add(mix, inst('strings', 62 + st, d * beat * .95, p), start * bar + p * beat, .075, .3)
    for start in (2, 28, 32): A.motif(mix, beat, 62, start * bar, 'bell', .075, .3, A.MOTIF_MINOR)
    for start in (30, 34): A.motif(mix, beat, 50, start * bar, 'choir', .11, -.2, A.MOTIF_MINOR)
    out = A.finish(mix, .085, 4.2, .85, .2)
    return out, {'title': 'The Fallen Commander', 'bpm': bpm, 'bars': bars, 'seconds': round(dur, 2), 'key': 'D minor with Phrygian E flat',
                 'layers': ['low string ostinato', 'dark brass (Emberfall motif)', 'wordless choir', 'taiko-like deep drums', 'dark pads', 'bells', 'bass pulse', 'circular hall reverb']}


def register():
    table = {**VOICE, **FX}; sp = ROOT / 'layouts/game-scene.json'; scene = json.loads(sp.read_text(encoding='utf-8'))
    audio = next(v for v in scene['variables'] if v['name'] == 'AudioConfig'); group = {v['name']: v for v in audio['children']}
    def put(name, key, value):
        old = next((v for v in group[name]['children'] if v['name'] == key), None); new = J.pack(key, value)
        if old: new['persistentUuid'] = old.get('persistentUuid', new['persistentUuid']); group[name]['children'][group[name]['children'].index(old)] = new
        else: group[name]['children'].append(new)
    for key, (f, d, gain, g, cool) in table.items(): put('SFX', key, {'File': f'{FOLDER}/{f}.ogg', 'Duration': d, 'Gain': gain, 'Group': g, 'Cooldown': cool, 'VaryPitch': key in ('JackAttackGrunt', 'JackDamageGrunt', 'HoundGrowl', 'SwordSwing')})
    put('Music', 'FallenCommander', {'Duration': 140, 'File': 'assets/audio/music/the_fallen_commander.ogg'})   # played by the fight: AudioConfig.BossMusic (compose-saga-audio.py)
    sp.write_text(json.dumps(scene, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    pp = ROOT / 'Tower Defense.json'; project = json.loads(pp.read_text(encoding='utf-8')); res = project['resources']['resources']; have = {r['name'] for r in res}
    for f, sound_ in [(f'{FOLDER}/{v[0]}.ogg', True) for v in table.values()] + [('assets/audio/music/the_fallen_commander.ogg', False)]:
        if f not in have: res.append({'file': f, 'kind': 'audio', 'metadata': '', 'name': f, 'preloadAsMusic': False, 'preloadAsSound': sound_, 'preloadInCache': False, 'userAdded': True})
    pp.write_text(json.dumps(project, ensure_ascii=False, indent=2) + '\n', encoding='utf-8'); print('Registered', len(table), 'cues and the soundtrack')


async def main(only):
    (ROOT / FOLDER).mkdir(parents=True, exist_ok=True); path = ROOT / 'ArtSource/Audio/undead-audio-manifest.json'; done = {a['id']: a for a in json.loads(path.read_text(encoding='utf-8'))['assets']} if path.is_file() else {}
    async with A.codec.Codec() as c:
        for f, d, *_ in {**VOICE, **FX}.values():
            if only and f not in only: continue
            x = np.asarray(sound(f), np.float64); x -= x.mean(); x /= np.abs(x).max() + 1e-9; x = np.tanh(1.3 * x) * .62; x[-600:] *= np.linspace(1, 0, 600); x[:96] *= np.linspace(0, 1, 96)
            assert np.isfinite(x).all(), f
            data, m = await c.encode(x.astype(np.float32), 64000); target = ROOT / FOLDER / f'{f}.ogg'; target.write_bytes(data); assert m['peak'] < .85 and m['rms'] > .02, (f, m)
            done[f] = {'id': f, 'file': f'{FOLDER}/{f}.ogg', 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'decoded': m}; print(f, len(data), round(m['rms'], 3), round(m['peak'], 3), flush=True)
        if not only or 'music' in only:
            pcm, info = fallen_commander(); data, m = await c.encode(pcm, 112000); target = ROOT / 'assets/audio/music/the_fallen_commander.ogg'; target.write_bytes(data); print('music', len(data), m, flush=True)
            assert m['peak'] < .85 and m['rms'] > .04 and m['loopJump'] < .05 and m['edgeRMS'] > .005, m
            done['music'] = {'id': 'music', 'file': target.relative_to(ROOT).as_posix(), 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'decoded': m, 'score': info}
    path.write_text(json.dumps({'method': 'numpy synthesis (tools/compose-undead-audio.py), local Chromium WebCodecs Opus; no samples, speech synthesis or downloads', 'sampleRate': SR, 'assets': list(done.values())}, indent=1) + '\n', encoding='utf-8')
    register()


if __name__ == '__main__':
    asyncio.run(main(next((a.split('=', 1)[1].split(',') for a in sys.argv[1:] if a.startswith('--only=')), None)))
