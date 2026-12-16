"""Original sound for THE LAST STARLIGHT, Chapter 2 to the epilogue: four boss battle themes, three story pieces, the nonverbal
voices of Queen, King, Ace, Joker, Warden and Astra, and the story sound effects. Synthesised here with numpy on the kit of
tools/compose-story-audio.py / compose-undead-audio.py and encoded by the local Chromium Opus encoder. No samples, downloads,
text to speech or external service. Voices are throat models (pulse train, moving formants, breath): laughs, growls, gasps and
sighs only, never a word.

Music (stereo, seamless loops: every note and the hall reverb wrap around the loop point)
    CrownOfTheAbyss     Queen, 2-5     C# minor, 84 BPM in rolling triplets: undertow, harp waves, wordless choir, regal horn
    ThroneOfTheAncients King, 3-5      E Phrygian, 92 BPM: log and skin drums, low chant, dark strings, heavy brass
    FrozenGambit        Ace, 4-5       B minor, 132 BPM: sharp staccato strings, low brass, icy bells, frozen wind
    LastLaugh           Joker, 5-5     G minor carnival waltz, 174 BPM: calliope, bent music box, laughing brass, boss drums
    StarlightPromise    2-4, 3-3, 4-3, 5-3 quiet scenes    F major, 66 BPM: harp, celesta (Starlight motif), strings
    LastGoodbye         5-5 sacrifice  D minor, 56 BPM: strings, lone celesta, choir
    GardenOfStarlight   epilogue       F major, 60 BPM: the promise again, slower and alone

    python tools/compose-saga-audio.py                      everything, then register
    python tools/compose-saga-audio.py --only=LastLaugh,joker_giggle_creepy      only these, then register
    python tools/compose-saga-audio.py --register           registration only
"""
import asyncio, hashlib, importlib.util, json, sys
from functools import lru_cache
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
def module(name, file):
    s = importlib.util.spec_from_file_location(name, ROOT / 'tools' / file); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
U = module('undead_audio', 'compose-undead-audio.py'); A, J = U.A, U.J
SR, band, hz, drum, add, tt, slow, points = A.SR, A.band, A.hz, A.drum, A.add, U.tt, U.slow, U.points
TAU = 2 * np.pi


@lru_cache(maxsize=4000)
def inst(kind, note, gate, ph=0.0):
    """The shared instruments plus the saga's own: calliope, musicbox, stac (sharp bow), brass, log, chant, ice."""
    f = hz(note)
    if kind == 'brass': return np.tanh(2.4 * (A.inst('horn', note, gate, ph) + .6 * A.inst('horn', note - 12, gate, ph + .7))) * .4
    if kind == 'stac':
        t = tt(gate + .22); x = sum(np.sin(TAU * f * h * (1 + d) * t + ph * h) / h ** 1.05 for d in (-.003, .003) for h in range(1, 14) if f * h < 7000)
        return (x * .22 * np.minimum(1, t / .006) * np.exp(-t * 3.5) * np.where(t < gate, 1, np.exp(-(t - gate) * 22)) + .05 * A.smooth_noise(len(t), 3) * np.exp(-t * 60)).astype(np.float32)
    if kind == 'calliope':     # steam organ: hollow odd pipes, a wheezing tremolo, air at the lip
        t = tt(gate + .16); wob = 1 + .006 * np.sin(TAU * 6.3 * t + ph); p = TAU * f * np.cumsum(wob) / SR
        x = np.sin(p) + .42 * np.sin(2 * p) + .3 * np.sin(3 * p) + .12 * np.sin(5 * p) + .07 * A.smooth_noise(len(t), 4)
        return (x * (.82 + .18 * np.sin(TAU * 6.3 * t + ph)) * np.minimum(1, t / .018) * np.where(t < gate, 1, np.exp(-(t - gate) * 34)) * .3).astype(np.float32)
    if kind == 'musicbox':     # a comb tooth, bent and slightly off pitch, as if the cylinder were warped
        t = tt(gate + 1.5); bend = 1 + .012 * np.sin(ph * 5) + .004 * np.sin(TAU * 3.1 * t + ph); p = TAU * f * np.cumsum(bend) / SR
        return ((np.sin(p) * np.exp(-t * 2.2) + .35 * np.sin(4.1 * p) * np.exp(-t * 9) + .12 * np.sin(9.4 * p) * np.exp(-t * 26)) * np.minimum(1, t / .0015) * .42).astype(np.float32)
    if kind == 'log':
        t = tt(.35); x = np.sin(TAU * f * t) * np.exp(-t * 26) + .5 * np.sin(TAU * f * 2.71 * t) * np.exp(-t * 44) + .25 * A.smooth_noise(len(t), 8) * np.exp(-t * 90)
        return (x * np.minimum(1, t / .0015) * .6).astype(np.float32)
    if kind == 'chant':        # low "oh" of many throats, short
        t = tt(gate + .5); x = np.zeros(len(t))
        for d in (-.011, -.004, .003, .009):
            for h in range(1, 18):
                fr = f * h * (1 + d); w = .06 / h + .5 * np.exp(-.5 * ((fr - 430) / 110) ** 2) + .24 * np.exp(-.5 * ((fr - 820) / 130) ** 2); x += w * np.sin(TAU * fr * t + ph * h + d * 900)
        return (x * .12 * np.minimum(1, t / .05) * np.where(t < gate, 1, np.exp(-(t - gate) * 7))).astype(np.float32)
    if kind == 'ice':
        t = tt(gate + 2); x = sum(a * np.sin(TAU * f * r * t + ph) * np.exp(-t / d) for r, a, d in ((1, 1, 1.3), (2.76, .5, .7), (5.4, .25, .35), (8.93, .12, .15)) if f * r < 13000)
        return (x * np.minimum(1, t / .001) * .26).astype(np.float32)
    return A.inst(kind, note, gate, ph)


def canvas(bpm, bars, beats=4):
    beat = 60 / bpm; bar = beats * beat; dur = bars * bar; mix = np.zeros((round(dur * SR), 2), np.float32); t = np.arange(len(mix), dtype=np.float64) / SR; return mix, t, beat, bar, dur
def bed(mix, t, dur, lo, hi, gain, cycles=3, depth=.5):
    for c in range(2): mix[:, c] += gain * band(len(mix), lo, hi) * (1 - depth / 2 + depth / 2 * np.sin(TAU * cycles * t / dur + c * .9))
def drone(mix, t, dur, note, gain):
    f = round(hz(note) * dur) / dur
    for c in range(2): mix[:, c] += gain * (np.sin(TAU * f * t + c * .3) + .35 * np.sin(TAU * (round(f * 2 * dur) / dur) * t + c))
def score(title, bpm, bars, dur, key, layers): return {'title': title, 'bpm': bpm, 'bars': bars, 'seconds': round(dur, 2), 'key': key, 'layers': layers + ['circular hall reverb']}


# ---------------------------------------------------------------- QUEEN: Crown of the Abyss
def crown_of_the_abyss():
    bpm, bars = 84, 48; mix, t, beat, bar, dur = canvas(bpm, bars); tri = beat / 3
    chords = [(25, [49, 52, 56, 61]), (33, [49, 52, 57, 61]), (30, [49, 54, 57, 61]), (32, [48, 51, 56, 60]), (25, [49, 52, 56, 64]), (28, [52, 56, 59, 64]), (26, [50, 54, 57, 62]), (32, [48, 51, 56, 63])]
    drone(mix, t, dur, 25, .035); bed(mix, t, dur, 30, 190, .03, 12, .8); bed(mix, t, dur, 500, 2600, .014, 24, 1)      # undertow, and surf that breaks every two bars
    for b in range(bars):
        at = b * bar; bass, notes = chords[(b // 2) % 8]; deep = b < 6 or 24 <= b < 30; full = 14 <= b < 24 or b >= 36
        if b % 2 == 0:
            for i, n in enumerate(notes):
                add(mix, inst('choir', n, 2 * bar, i + .5), at, .1 if deep else .075, -.6 + i * .4)
                if full: add(mix, inst('choir', n + 12, 2 * bar, i + 1.5), at, .035, .5 - i * .33)
                add(mix, inst('pad', n - 12, 2 * bar, i * .8), at, .055, -.4 + i * .3)
            add(mix, inst('lowstrings', bass + 12, 1.95 * bar, .4), at, .12, 0); add(mix, inst('lowstrings', bass + 19, 1.95 * bar, 1.1), at, .05, .3)
        roll = [0, 1, 2, 3, 2, 1, 0, 2, 3, 3, 2, 1]                    # harp rolling like a swell, twelve triplets to the bar
        for s, k in enumerate(roll): add(mix, inst('harp', notes[k] + (12 if 3 <= s <= 8 else 0), tri, s * .31), at + s * tri, (.05 if deep else .085) * (1 + .35 * np.sin(np.pi * s / 11)), -.55 + s * .1)
        if b >= 4 and not 24 <= b < 28:
            for p, g, lo, hv in ((0, .36, 32, True), (1 + 2 / 3, .15, 36, False), (2, .26, 33, True), (3, .13, 38, False), (3 + 2 / 3, .18, 36, False)): add(mix, drum(1., lo, hv), at + p * beat, g * (1.15 if full else .85), .1 if not hv else 0)
            for p in (0, 2 / 3, 2, 3 + 1 / 3): add(mix, inst('bass', bass + 12, .4 * beat), at + p * beat, .13, 0)
        if full:
            for s in range(12): add(mix, inst('stac', notes[(s * 2) % 4] - 12, .1, s * .4), at + s * tri, .05 if s % 3 == 0 else .03, .35 if s % 2 else -.35)
        if b % 8 == 7:
            for s in range(6): add(mix, drum(.5, 36 + s), at + (2 + s / 3) * beat, .1 + .025 * s, -.5 + s * .2)
        if b % 8 == 0: add(mix, inst('bell', 61, 3, b), at, .1, .3); add(mix, drum(1.8, 28, True), at, .33, 0)
        if b % 4 == 2: add(mix, inst('ice', 80 + [0, 3, 7, 3][b // 4 % 4], 1, b), at + 2 * beat, .07, -.5)
    theme = [(0, 0, 2), (2, 3, 1), (3, 7, 1), (4, 8, 3), (7, 7, 1), (8, 5, 2), (10, 3, 1), (11, 1, 1), (12, 0, 4), (16, 7, 2), (18, 12, 2), (20, 11, 3), (23, 8, 1), (24, 10, 2), (26, 7, 2), (28, 8, 1), (29, 7, 1), (30, -1, 2)]
    for start, kind, oc, g in ((6, 'horn', 49, .17), (14, 'brass', 49, .2), (28, 'flute', 73, .17), (36, 'brass', 49, .24)):
        for p, st, d in theme: add(mix, inst(kind, oc + st, d * beat * .95, p * .2), start * bar + p * beat, g, -.12)
        if start >= 14:
            for p, st, d in theme: add(mix, inst('strings', 61 + st, d * beat * .95, p), start * bar + p * beat, .07, .3)
    return A.finish(mix, .085, 4.6, 1.05, .25), score('Crown of the Abyss', bpm, bars, dur, 'C# minor', ['undertow and surf', 'harp waves', 'wordless choir', 'horn and brass theme', 'deep triplet drums', 'bells'])


# ---------------------------------------------------------------- KING: Throne of the Ancients
def throne_of_the_ancients():
    bpm, bars = 92, 52; mix, t, beat, bar, dur = canvas(bpm, bars)
    chords = [(28, [52, 55, 59]), (29, [53, 57, 60]), (28, [52, 55, 59]), (26, [50, 53, 57]), (33, [48, 52, 57]), (31, [50, 55, 59]), (29, [53, 57, 60]), (28, [52, 56, 59])]
    drone(mix, t, dur, 28, .04); bed(mix, t, dur, 180, 900, .013, 9, 1); bed(mix, t, dur, 24, 90, .03, 5, .6)            # wind in old wood
    logs = [(0, 55), (.5, 50), (.75, 50), (1.5, 57), (2, 55), (2.25, 50), (2.75, 60), (3.25, 50), (3.5, 57), (3.75, 52)]
    for b in range(bars):
        at = b * bar; bass, notes = chords[(b // 2) % 8]; rite = b < 8 or 28 <= b < 34; full = 18 <= b < 28 or b >= 38
        for p, n in logs: add(mix, inst('log', n + (5 if b % 4 == 3 else 0), .2, n), at + p * beat, .13 if rite else .1, -.6 if n < 53 else .6)
        for p, g, lo in (((0, .36, 30), (1.5, .16, 36), (2, .3, 31), (3, .14, 38)) if rite else ((0, .4, 30), (.75, .17, 36), (1.5, .2, 35), (2, .34, 30), (2.5, .14, 38), (3, .2, 35), (3.5, .24, 33))): add(mix, drum(1.1, lo, lo < 34), at + p * beat, g * (1.12 if full else .95), 0 if lo < 34 else .2)
        if b >= 2:                                                     # the chant: HOH - hoh hoh
            for p, g, d in ((0, .2, .5), (2.5, .12, .22), (3, .15, .3)): add(mix, inst('chant', bass + 12, d, p), at + p * beat, g * (1.2 if rite else .9), 0); add(mix, inst('chant', bass + 19, d, p + 1), at + p * beat, g * .5, .3)
        if not rite:
            if b % 2 == 0:
                for i, n in enumerate(notes): add(mix, inst('lowstrings', n - 12, 1.95 * bar, i), at, .07, -.4 + i * .4); add(mix, inst('pad', n - 12, 2 * bar, i), at, .05, .4 - i * .4)
            for s in range(8): add(mix, inst('stac', bass + 24 + [0, 0, 1, 0, 7, 5, 3, 1][s], .16, s * .5), at + s * .5 * beat, .085 if s % 4 == 0 else .055, -.3 if s % 2 else .3)
            for p in (0, .75, 2, 2.5, 3.5): add(mix, inst('bass', bass + 12, .3 * beat), at + p * beat, .14, 0)
        if full and b % 2 == 0:
            for i, n in enumerate(notes): add(mix, inst('choir', n, 2 * bar, i + .7), at, .055, -.5 + i * .5)
        if b % 8 == 7:
            for s in range(8): add(mix, drum(.6, 34 + s % 4 * 2), at + (2 + s * .25) * beat, .12 + .02 * s, -.5 + s * .13)
        if b in (8, 18, 34, 38, 46): add(mix, drum(2, 26, True), at, .42, 0); add(mix, inst('bell', 40, 3, b), at, .16, 0)
    theme = [(0, 0, 3), (3, 1, 1), (4, 3, 2), (6, 1, 1), (7, 0, 1), (8, -2, 3), (11, 0, 1), (12, 0, 4), (16, 7, 3), (19, 8, 1), (20, 7, 2), (22, 5, 2), (24, 3, 2), (26, 1, 2), (28, 0, 4)]
    for start, g in ((10, .22), (18, .24), (38, .27), (44, .24)):
        for p, st, d in theme:
            if (start * 4 + p) < bars * 4: add(mix, inst('brass', 40 + st, d * beat * .92, p * .3), start * bar + p * beat, g, -.1); add(mix, inst('strings', 64 + st, d * beat * .92, p), start * bar + p * beat, .05 if start < 38 else .075, .35)
    for p, st, d in theme: add(mix, inst('flute', 64 + st, d * beat * .95, p), 26 * bar + (8 + p) * beat, .12, .3)                        # a lone wooden flute over the rite
    return A.finish(mix, .088, 4.2, .9, .19), score('Throne of the Ancients', bpm, bars, dur, 'E Phrygian', ['log drums', 'great skin drums', 'low wordless chant', 'heavy brass theme', 'dark strings', 'wooden flute'])


# ---------------------------------------------------------------- ACE: The Frozen Gambit
def frozen_gambit():
    bpm, bars = 132, 72; mix, t, beat, bar, dur = canvas(bpm, bars)
    chords = [(23, [47, 50, 54]), (23, [47, 50, 54]), (31, [47, 50, 55]), (30, [46, 49, 54]), (28, [47, 52, 55]), (24, [48, 52, 55]), (31, [47, 50, 55]), (30, [46, 49, 52])]
    drone(mix, t, dur, 23, .035); bed(mix, t, dur, 900, 5200, .017, 11, 1); bed(mix, t, dur, 26, 120, .022, 7, .7)       # blizzard air
    figure = [0, 12, 7, 12, 8, 12, 7, 12, 0, 12, 11, 12, 8, 7, 3, 2]
    for b in range(bars):
        at = b * bar; bass, notes = chords[(b // 2) % 8]; cold = b < 8 or 32 <= b < 40; full = 20 <= b < 32 or b >= 48
        for s in range(16):
            if cold and s % 2 and b % 8 < 4: continue
            add(mix, inst('stac', bass + 24 + figure[s], .07, s * .21), at + s * .25 * beat, (.095 if s % 4 == 0 else .06) * (.7 if cold else 1), -.45 if s % 2 else .45)
        if b % 2 == 0:
            for i, n in enumerate(notes): add(mix, inst('choir', n - 12 if cold else n, 2 * bar, i + .9), at, .06, -.5 + i * .5); add(mix, inst('lowstrings', n - 12, 1.9 * bar, i), at, .05, .4 - i * .4)
        if not cold:
            for p, g, lo in ((0, .4, 31), (.75, .15, 38), (1, .22, 36), (1.75, .15, 38), (2.25, .3, 31), (3, .25, 36), (3.5, .17, 40), (3.75, .15, 38)): add(mix, drum(.7, lo, lo < 33), at + p * beat, g * (1.1 if full else .88), 0 if lo < 33 else (-.25 if lo == 38 else .25))
            for p in (0, .75, 1.5, 2.25, 3): add(mix, inst('bass', bass + 12, .25 * beat), at + p * beat, .15, 0)
            for p in (1, 3): add(mix, (A.smooth_noise(round(.16 * SR), 3) * np.exp(-tt(.16) * 26)).astype(np.float32), at + p * beat, .2, .1)
            if b % 2 == 1: add(mix, inst('brass', bass + 12, .9 * beat, .2), at + 2.5 * beat, .16, -.2); add(mix, inst('brass', bass + 13, .45 * beat, .4), at + 3.5 * beat, .15, -.2)
        for k, (p, st) in enumerate(((0, 0), (1.5, 7), (2.5, 8)) if b % 2 == 0 else ((.5, 3), (2, 2))): add(mix, inst('ice', 83 + st - (12 if b % 8 > 3 else 0), .4, b + k), at + p * beat, .06 if not cold else .09, .6 if k % 2 else -.6)
        if b % 8 == 7:
            for s in range(12): add(mix, drum(.4, 34 + s // 3 * 2), at + (1 + s * .25) * beat, .08 + .015 * s, -.5 + s * .09)
        if b % 16 == 8 or b in (20, 48): add(mix, drum(1.8, 25, True), at, .42, 0); add(mix, inst('bell', 47, 2.5, b), at, .12, -.2)
    theme = [(0, 0, 1.5), (1.5, 0, .5), (2, 3, 2), (4, 2, 1.5), (5.5, 0, .5), (6, -1, 2), (8, 0, 1.5), (9.5, 3, .5), (10, 7, 2), (12, 8, 2), (14, 7, 2), (16, 12, 3), (19, 11, 1), (20, 8, 2), (22, 7, 2), (24, 5, 1.5), (25.5, 3, .5), (26, 2, 2), (28, -1, 4)]
    for start, g in ((12, .2), (20, .23), (40, .2), (48, .25), (56, .26), (64, .24)):
        for p, st, d in theme: add(mix, inst('brass', 35 + st, d * beat * .85, p * .3), start * bar + p * beat, g, -.1)
        if start >= 20:
            for p, st, d in theme: add(mix, inst('strings', 71 + st, d * beat * .9, p), start * bar + p * beat, .06, .35)
    return A.finish(mix, .087, 3.6, .75, .18), score('The Frozen Gambit', bpm, bars, dur, 'B minor (harmonic)', ['staccato string figure', 'low brass theme', 'icy bells', 'epic drums', 'blizzard air', 'cold choir'])


# ---------------------------------------------------------------- JOKER: The Last Laugh
def last_laugh():
    bpm, bars = 174, 144; mix, t, beat, bar, dur = canvas(bpm, bars, 3)
    chords = [(31, [50, 55, 58]), (31, [50, 55, 58]), (26, [48, 54, 57]), (26, [48, 54, 57]), (31, [50, 55, 58]), (32, [51, 56, 60]), (26, [48, 54, 57]), (31, [50, 55, 58]),
              (36, [51, 55, 60]), (36, [51, 55, 60]), (31, [50, 55, 58]), (31, [50, 55, 58]), (32, [51, 56, 60]), (37, [49, 53, 56]), (26, [48, 54, 57]), (26, [48, 54, 60])]
    drone(mix, t, dur, 31, .02); bed(mix, t, dur, 24, 100, .02, 7, .8)
    # The tune: a merry-go-round turn that keeps tripping over its tritone (bars of three beats).
    tune = [(0, 7, 1), (1, 6, 1), (2, 7, 1), (3, 12, 2), (5, 10, 1), (6, 9, 1), (7, 8, 1), (8, 9, 1), (9, 6, 3), (12, 7, 1), (13, 6, 1), (14, 7, 1), (15, 13, 2), (17, 12, 1), (18, 9, 1), (19, 6, 1), (20, 2, 1), (21, 0, 3),
            (24, 12, 1), (25, 11, 1), (26, 12, 1), (27, 15, 2), (29, 12, 1), (30, 10, 1), (31, 9, 1), (32, 10, 1), (33, 7, 3), (36, 8, 1), (37, 12, 1), (38, 8, 1), (39, 6, 1), (40, 13, 1), (41, 6, 1), (42, 5, 1), (43, 3, 1), (44, 1, 1), (45, 2, 3)]
    # sections of 16 bars: 0 box alone, 1 carnival, 2 full, 3 full + strings, 4 broken box, 5 hammer, 6 full, 7 furore, 8 furore
    for b in range(bars):
        at = b * bar; sec = b // 16; bass, notes = chords[b % 16]; box = sec in (0, 4); war = sec in (2, 3, 6, 7, 8)
        if not box or b % 16 >= 8:                                      # oom - pah - pah
            add(mix, inst('bass', bass + 12 if b % 2 == 0 else bass + 19, .55 * beat), at, .2, 0); add(mix, inst('brass', bass + 12 if b % 2 == 0 else bass + 7, .3 * beat, .1), at, .11, -.15)
            for p in (1, 2):
                for i, n in enumerate(notes): add(mix, inst('calliope', n + 12, .28 * beat, i), at + p * beat, .075, -.3 + i * .3)
        if box:
            for i, n in enumerate(notes[:2]): add(mix, inst('choir', n - 12, bar, i), at, .05, -.4 + i * .8)
        if sec == 5:                                                    # the hammer: four against three
            for k in range(4): add(mix, drum(.9, 30 + k % 2 * 2, True), at + k * .75 * beat, .34 if k == 0 else .22, 0); add(mix, inst('stac', bass + 24 + [0, 1, 6, 7][k], .12, k), at + k * .75 * beat, .13, .3 if k % 2 else -.3)
        elif war:
            for p, g, lo in ((0, .38, 31), (1, .16, 38), (1.5, .12, 40), (2, .18, 36)) + (((2.5, .16, 34),) if b % 2 else ()): add(mix, drum(.6, lo, lo < 33), at + p * beat, g * (1.12 if sec >= 7 else .95), 0 if lo < 33 else .2)
            for s in range(6): add(mix, inst('stac', notes[s % 3] + (12 if s % 2 else 0), .08, s), at + s * .5 * beat, .05 if sec < 7 else .075, -.5 if s % 2 else .5)
            if b % 2 == 0:
                for i, n in enumerate(notes): add(mix, inst('lowstrings', n - 12, 1.9 * bar, i), at, .05, .3 - i * .3)
        if sec in (3, 7, 8) and b % 2 == 0:
            for i, n in enumerate(notes): add(mix, inst('choir', n, 2 * bar, i + .4), at, .06, -.5 + i * .5)
        if b % 16 == 0: add(mix, drum(1.8, 25, True), at, .42 if not box else .25, 0); add(mix, inst('bell', 55, 2.5, b), at, .13, .3)
        if b % 8 == 7 and not box:
            for s in range(6): add(mix, drum(.4, 34 + s), at + s * .5 * beat, .12 + .02 * s, -.5 + s * .2)
        # the laugh in the orchestra: ha - ha - ha - ha, muted brass and wood falling by semitones
        if b % 16 in (7, 15) and sec:
            for k in range(5): q = at + (k * .5 + .5) * beat; add(mix, inst('brass', 67 - k * (1 + sec % 2), .2 * beat, k), q, .2 - .02 * k, .5); add(mix, inst('chant', 62 - k, .1, k), q, .2, -.3); add(mix, inst('log', 79 - k * 2, .1, k), q, .15, .5)
        if sec == 4 and b % 4 == 3: add(mix, inst('musicbox', 55 + 6, 1.5, b), at + 1.5 * beat, .14, -.6)
    for sec in range(9):
        start = sec * 16 * bar
        lead = {0: ('musicbox', 67, .3), 1: ('calliope', 67, .2), 2: ('calliope', 67, .24), 3: ('calliope', 67, .24), 4: ('musicbox', 66, .26), 5: None, 6: ('calliope', 67, .24), 7: ('brass', 55, .26), 8: ('calliope', 67, .26)}[sec]
        for k, (p, st, d) in enumerate(tune):
            if lead and not (sec == 4 and k % 7 == 5): add(mix, inst(lead[0], lead[1] + st, d * beat * .8, k * .37), start + p * beat, lead[2], .15)      # in section 4 the cylinder has lost teeth
            if sec in (2, 6, 8): add(mix, inst('musicbox', 79 + st, d * beat * .8, k * .53), start + p * beat, .1, -.4)
            if sec in (3, 7, 8): add(mix, inst('strings', 67 + st, d * beat * .95, k), start + p * beat, .08, -.3)
            if sec == 5 and p % 3 == 0: add(mix, inst('brass', 43 + st % 12, 1.6 * beat, k), start + p * beat, .24, -.1)
    for b in range(64, 80): add(mix, inst('log', 88 if b % 2 else 81, .1, b), b * bar, .06, .7)                                        # the clock of the broken box
    return A.finish(mix, .086, 3.4, .62, .17), score('The Last Laugh', bpm, bars, dur, 'G minor with a tritone (waltz)', ['calliope', 'bent music box', 'oom-pah-pah brass and bass', 'laughing brass and chant accents', 'theatrical strings', 'boss drums', 'four-against-three hammer'])


# ---------------------------------------------------------------- the quiet pieces
def starlight_promise():
    bpm, bars = 66, 32; mix, t, beat, bar, dur = canvas(bpm, bars)
    chords = [(41, [53, 57, 60, 65]), (40, [52, 55, 60, 64]), (38, [50, 53, 57, 62]), (36, [52, 55, 60, 64]), (34, [53, 58, 62, 65]), (33, [52, 57, 60, 65]), (43, [53, 55, 58, 62]), (36, [52, 55, 58, 60])]
    bed(mix, t, dur, 1500, 5000, .004, 8, 1)
    for b in range(bars):
        at = b * bar; bass, notes = chords[b % 8]; rich = 16 <= b < 28
        for s in range(8): k = [0, 1, 2, 3, 2, 3, 2, 1][s]; add(mix, inst('harp', notes[k] + (12 if s in (3, 5) else 0), .5 * beat, s * .4), at + s * .5 * beat, .13 if s == 0 else .085, -.3 + s * .08)
        add(mix, inst('bass', bass, 3 * beat), at, .07, 0)
        for i, n in enumerate(notes[:3]):
            add(mix, inst('pad', n, bar, i), at, .05, -.4 + i * .4)
            if b >= 8: add(mix, inst('strings', n, bar * .95, i + b), at, .035 if not rich else .055, .4 - i * .4)
    for b in (2, 10, 26): A.motif(mix, beat, 77, b * bar, 'celesta', .17, .25)
    song = [(0, 72, 2), (2, 69, 1), (3, 70, 1), (4, 72, 3), (7, 74, 1), (8, 77, 2), (10, 76, 1), (11, 74, 1), (12, 72, 4), (16, 70, 2), (18, 74, 2), (20, 72, 2), (22, 69, 2), (24, 67, 2), (26, 70, 1), (27, 69, 1), (28, 67, 2), (30, 64, 2)]
    for start, kind, g, o in ((8, 'flute', .15, 0), (16, 'strings', .1, 0), (16, 'flute', .13, 0), (16, 'horn', .06, -12)):
        for p, n, d in song: add(mix, inst(kind, n + o, d * beat * .97, p), start * bar + p * beat, g, -.12)
    return A.finish(mix, .062, 4.8, 1.1, .26), score('Starlight Promise', bpm, bars, dur, 'F major', ['harp', 'celesta (Starlight motif)', 'flute and strings melody', 'warm pads'])


def last_goodbye():
    bpm, bars = 56, 32; mix, t, beat, bar, dur = canvas(bpm, bars)
    chords = [(38, [50, 53, 57, 62]), (36, [52, 55, 60, 64]), (34, [53, 58, 62, 65]), (41, [53, 57, 60, 65]), (43, [50, 55, 58, 62]), (38, [50, 53, 57, 62]), (40, [52, 55, 58, 64]), (33, [49, 52, 57, 61])]
    bed(mix, t, dur, 40, 160, .009, 5, 1)
    for b in range(bars):
        at = b * bar; bass, notes = chords[b % 8]; swell = 16 <= b < 26
        add(mix, inst('lowstrings', bass, bar * .97, b), at, .09, 0)
        for i, n in enumerate(notes[:3]):
            add(mix, inst('strings', n, bar * .97, i + b), at, .05 if not swell else .085, -.4 + i * .4)
            if b >= 8: add(mix, inst('choir', n if swell else n - 12, bar, i + b), at, .04 if not swell else .075, .4 - i * .4)
        for s in (0, 2, 3, 5): add(mix, inst('harp', notes[s % 4] + 12, beat, s), at + s * .5 * beat, .07, .3)
        if swell and b % 2 == 0: add(mix, drum(1.6, 30, True), at, .16, 0)
    song = [(0, 69, 3), (3, 65, 1), (4, 67, 2), (6, 64, 2), (8, 65, 2), (10, 70, 2), (12, 69, 4), (16, 70, 2), (18, 74, 2), (20, 69, 2), (22, 65, 2), (24, 64, 2), (26, 67, 2), (28, 64, 2), (30, 61, 2)]
    for start, kind, g, o in ((0, 'celesta', .15, 12), (8, 'flute', .13, 0), (16, 'strings', .12, 12), (16, 'horn', .12, 0), (24, 'celesta', .16, 12)):
        for p, n, d in song: add(mix, inst(kind, n + o, d * beat * .97, p), start * bar + p * beat, g, -.1)
    for b in (4, 12, 28): A.motif(mix, beat, 74, b * bar + 2 * beat, 'celesta', .1, .35, A.MOTIF_MINOR)
    return A.finish(mix, .066, 5.0, 1.2, .28), score('Last Goodbye', bpm, bars, dur, 'D minor', ['bowed strings', 'lone celesta', 'flute and horn', 'wordless choir'])


def garden_of_starlight():
    bpm, bars = 60, 32; mix, t, beat, bar, dur = canvas(bpm, bars)
    chords = [(41, [53, 57, 60, 64]), (38, [53, 57, 60, 62]), (34, [53, 58, 62, 65]), (36, [52, 55, 60, 62]), (45, [52, 57, 60, 64]), (38, [50, 53, 57, 65]), (43, [53, 55, 58, 62]), (36, [53, 55, 60, 64])]
    bed(mix, t, dur, 250, 1500, .006, 6, 1); bed(mix, t, dur, 2500, 7000, .003, 9, 1)                                    # night wind
    for b in range(bars):
        at = b * bar; bass, notes = chords[b % 8]
        add(mix, inst('bass', bass, 3.5 * beat), at, .05, 0)
        for i, n in enumerate(notes[:3]): add(mix, inst('pad', n, bar, i + b * .2), at, .06, -.4 + i * .4)
        if 12 <= b < 30:
            for i, n in enumerate(notes[:3]): add(mix, inst('strings', n, bar * .97, i + b), at, .045, .4 - i * .4)
        for s, k in ((0, 0), (1, 2), (2, 3), (3, 1)): add(mix, inst('harp', notes[k] + 12, beat, s + b), at + s * beat, .1 if s == 0 else .07, -.2 + s * .15)
    for b, k in ((0, 'celesta'), (4, 'celesta'), (16, 'flute'), (20, 'celesta'), (28, 'celesta')): A.motif(mix, beat, 77 if k == 'celesta' else 65, b * bar, k, .16, .2)
    song = [(0, 72, 2), (2, 69, 1), (3, 70, 1), (4, 72, 4), (8, 77, 2), (10, 76, 1), (11, 74, 1), (12, 72, 4)]
    for start, kind, g in ((8, 'celesta', .13), (12, 'flute', .11), (24, 'strings', .1)):
        for p, n, d in song: add(mix, inst(kind, n, d * beat * .97, p), start * bar + p * beat, g, -.15)
    return A.finish(mix, .058, 5.4, 1.35, .3), score('Garden of Starlight', bpm, bars, dur, 'F major', ['harp', 'celesta (Starlight motif)', 'flute', 'strings', 'night wind'])


MUSIC = {'CrownOfTheAbyss': ('crown_of_the_abyss', crown_of_the_abyss), 'ThroneOfTheAncients': ('throne_of_the_ancients', throne_of_the_ancients), 'FrozenGambit': ('the_frozen_gambit', frozen_gambit), 'LastLaugh': ('the_last_laugh', last_laugh),
         'StarlightPromise': ('starlight_promise', starlight_promise), 'LastGoodbye': ('last_goodbye', last_goodbye), 'GardenOfStarlight': ('garden_of_starlight', garden_of_starlight)}
BOSS_MUSIC = {'Jack': 'FallenCommander', 'Queen': 'CrownOfTheAbyss', 'King': 'ThroneOfTheAncients', 'Ace': 'FrozenGambit', 'Joker': 'LastLaugh'}


# ---------------------------------------------------------------- voices
def ring(x, modes, wet, taps=()):
    """The space around a throat: water, wood, ice or an empty theatre."""
    t = tt(.5); ir = sum(g * np.sin(TAU * f * t) * np.exp(-t / d) for f, g, d in modes); n = len(x)
    y = np.fft.irfft(np.fft.rfft(x, 2 * n) * np.fft.rfft(ir, 2 * n), 2 * n)[:n]; out = x + wet * y / (np.abs(y).max() + 1e-9) * np.abs(x).max()
    for d, g in taps: s = int(d * SR); out[s:] += g * x[:-s] if s < n else 0
    return out
WATER = ((196, 1, .16), (311, .8, .14), (523, .6, .1), (880, .35, .07)); WOOD = ((87, 1, .09), (146, .8, .07), (232, .5, .05)); ICE = ((1240, .6, .06), (2110, .5, .05), (3330, .4, .04), (170, 1, .08)); STAGE = ((410, .5, .05), (940, .35, .035))


def throat(t, pitch, amp, mouth, size=1., rough=.4, breath=.2, vib=0., shimmer=0.):
    """pitch Hz, amp 0..1, mouth 0 (hum) .. 1 (wide) over t; size > 1 = smaller throat (higher formants)."""
    n = len(t); f0 = pitch * (1 + .02 * slow(n, 22) * (.4 + rough) + .012 * slow(n, 70) * rough + vib * np.sin(TAU * 5.4 * t)); ph = TAU * np.cumsum(f0) / SR; x = np.zeros(n)
    F = [((300 + 480 * mouth) * size, 100 + 50 * mouth, 1), ((820 + 480 * mouth) * size, 140, .6), ((2350 + 300 * mouth) * size, 240, .2 + .16 * mouth), (3400 * size, 320, .08)]
    for h in range(1, 60):
        f = f0 * h
        if f.min() > 7000: break
        w = .05 / h + sum(a * np.exp(-.5 * ((f - c) / b) ** 2) for c, b, a in F); x += w * h ** -.2 * np.sin(h * ph + rough * .5 * np.sin(ph * .5))
    x /= np.abs(x).max() + 1e-9; rattle = 1 - rough * .5 * (.5 + .5 * np.sin(ph * .5)) - rough * .22 * (.5 + .5 * np.sin(TAU * np.cumsum(24 + 6 * slow(n, 6)) / SR))
    x = np.tanh((1.2 + 1.8 * rough) * x * rattle); air = band(n, 350 * size, 2000 * size) + .7 * band(n, 2000, 6500) * mouth
    if shimmer: x += shimmer * np.sin(3 * ph + 2 * np.sin(ph * .25)) * .4
    return (x + breath * air) * amp


def bursts(t, parts, base, fall=.3, open_=.7):
    """A laugh: parts = (start, length, loudness, pitch factor, openness). Each one opens on breath and drops in pitch."""
    amp = np.zeros(len(t)); pitch = np.full(len(t), float(base)); mouth = np.full(len(t), .2); puff = np.zeros(len(t))
    for q in parts:
        s, d, g, k = q[:4]; o = q[4] if len(q) > 4 else open_; u = (t - s) / d; on = (u >= 0) & (u <= 1); e = np.where(on, np.sin(np.pi * np.clip(u, 0, 1) ** .6) ** .75, 0); amp = np.maximum(amp, g * e)
        pitch = np.where(on, base * k * (1 + fall * (.55 - u)), pitch); mouth = np.where(on, .2 + o * e, mouth); puff = np.maximum(puff, np.where((t >= s - .045) & (t <= s + .04), g * .5, 0))
    return amp, pitch, mouth, puff


def laugh(t, parts, base, size=1.12, rough=.35, breath=.28, fall=.3, open_=.7, double=.0):
    a, p, m, puff = bursts(t, parts, base, fall, open_); x = throat(t, p, a, m, size, rough, breath) + .35 * puff * band(len(t), 900, 5200)
    if double: x += double * throat(t, p * .5, a, m * .8, size * .8, .85, .1)      # something larger laughing underneath
    return x


def joker(name, t, d):
    u = t / d; n = len(t); P = lambda *q: points(t, *q)
    run_ = lambda s, step, k, g, f0, df, length=.75, **kw: [(s + i * step, step * length, g(i), f0 + df * i) for i in range(k)]
    if name == 'laugh_short': return laugh(t, [(.04, .17, .85, 1.15), (.25, .17, 1, 1.05), (.46, .3, .85, .88)], 208)
    if name == 'laugh_medium': return laugh(t, [(.04, .2, .7, 1.0), (.28, .16, .9, 1.28), (.48, .16, 1, 1.3), (.68, .16, 1, 1.22), (.88, .17, .9, 1.1), (1.1, .2, .8, .98), (1.38, .42, .7, .82)], 204)
    if name == 'laugh_long':
        q = [(.04, .38, .6, .86)] + [(.5 + i * .185, .145, .72 + .28 * np.sin(np.pi * i / 13), 1.0 + .36 * np.sin(np.pi * i / 12) + (.06 if i % 3 == 0 else 0)) for i in range(14)] + [(3.16, .22, .75, .95), (3.46, .24, .65, .86), (3.8, .62, .55, .7)]
        return laugh(t, q, 206, double=.25)
    if name == 'laugh_sinister': return laugh(t, [(.06, .5, .7, .78, .35), (.72, .34, .8, .86, .4), (1.2, .32, .85, .84, .4), (1.66, .32, .85, .8, .4), (2.14, .36, .8, .74, .35), (2.66, .85, .7, .6, .25)], 128, .92, .62, .42, .18, .4, .5)
    if name == 'laugh_maniac':
        q = [(.03, .55, .8, 1.55)] + [(.66 + i * .118, .096, .8 + .2 * np.sin(i * 1.7), 1.5 + .32 * np.sin(i * .9) + .02 * i) for i in range(16)] + [(2.62, .5, 1, 2.1)] + [(3.2 + i * .14, .11, .9 - i * .05, 1.6 - i * .09) for i in range(7)]
        return laugh(t, q, 214, 1.2, .6, .34, .4, .85, .4)
    if name == 'chuckle_mocking': return laugh(t, [(.05, .13, .7, 1.1, .15), (.22, .13, .8, 1.16, .15), (.39, .13, .75, 1.1, .15), (.62, .13, .7, 1.2, .15), (.79, .13, .7, 1.12, .15), (.98, .3, .6, .9, .12)], 170, 1.05, .25, .3, .2)
    if name == 'giggle_creepy': return laugh(t, [(.05 + i * .115 + (.3 if i > 4 else 0) + (.26 if i > 8 else 0), .085, .55 + .2 * np.sin(i * 2.1), 1.0 + .11 * (i % 5) - .05 * (i // 5), .25) for i in range(13)] + [(2.2, .5, .4, .8, .15)], 345, 1.34, .12, .4, .25)
    if name == 'scoff': return throat(t, P((0, 190), (.1, 235), (d, 120)), np.minimum(1, t / .012) * np.exp(-np.maximum(0, t - .1) * 9), P((0, .8), (d, .2)), 1.1, .35, .9) + .7 * band(n, 900, 4800) * np.exp(-t * 11) * np.minimum(1, t / .01)
    if name == 'clap_laugh':
        x = laugh(t, [(.5, .17, .8, 1.1), (.72, .17, .9, 1.2), (.94, .17, .9, 1.14), (1.5, .16, .85, 1.22), (1.7, .16, .95, 1.26), (1.9, .18, .9, 1.1), (2.14, .4, .7, .86)], 206)
        for k, s in enumerate((.06, .62, 1.2, 1.78, 2.4)): x += clap(t, s, .8 - .05 * k)
        return x
    if name == 'low_growl': return throat(t, P((0, 62), (.8, 78), (d, 52)), np.sin(np.pi * u) ** .6, .2 + .3 * np.sin(np.pi * u), .86, .95, .25) + .3 * throat(t, P((0, 124), (.8, 156), (d, 104)), np.sin(np.pi * u) ** 1.2, .2 + 0 * t, 1.1, .7, .2)
    if name == 'angry_roar': return throat(t, P((0, 105), (.2, 230), (1.2, 190), (d, 70)), P((0, 0), (.08, .9), (.4, 1), (1.4, .8), (d, 0)), P((0, .3), (.2, 1), (1.4, .9), (d, .2)), 1.0, .95, .5) + .45 * throat(t, P((0, 52), (.2, 110), (d, 36)), P((0, 0), (.1, 1), (1.4, .8), (d, 0)), P((0, .4), (.3, 1), (d, .2)), .85, 1, .2)
    if name == 'furious_roar':
        x = throat(t, P((0, 90), (.35, 180), (.6, 320), (1.5, 280), (2.2, 170), (d, 60)), P((0, 0), (.2, .7), (.6, 1), (2.0, .95), (d, 0)), P((0, .2), (.5, 1), (2.0, 1), (d, .15)), 1.05, 1, .6) + .7 * throat(t, P((0, 44), (.6, 128), (1.8, 104), (d, 32)), P((0, 0), (.4, 1), (2.0, .9), (d, 0)), P((0, .3), (.5, 1), (d, .2)), .8, 1, .25)
        return x * (1 - .25 * (np.sin(TAU * np.cumsum(27 + 9 * slow(n, 5)) / SR) > .3)) + .4 * np.exp(-np.maximum(0, t - .5) * 3) * (t > .5) * np.sin(TAU * 38 * t)
    if name == 'attack_grunt': return throat(t, P((0, 250), (.07, 290), (d, 120)), np.minimum(1, t / .015) * np.exp(-np.maximum(0, t - .12) * 8), P((0, .9), (d, .2)), 1.1, .7, .5)
    if name == 'cast_grunt': return throat(t, P((0, 120), (.5, 190), (.62, 330), (d, 160)), P((0, 0), (.4, .45), (.6, 1), (.8, .7), (d, 0)), P((0, .05), (.5, .25), (.62, 1), (d, .3)), 1.1, .6, .4) + .2 * laugh(t, [(.86, .12, .7, 1.2), (1.02, .16, .6, 1.05)], 210)
    if name == 'phase_transition':
        x = laugh(t, [(.03 + i * .15, .12, .5 + .05 * i, 1.0 + .07 * i) for i in range(9)] + [(1.45, .5, 1, 1.9)], 190, 1.12, .5, .34, .35, .8, .3)
        return x + throat(t, P((0, 60), (1.7, 70), (1.95, 260), (2.6, 230), (d, 56)), P((0, 0), (1.75, 0), (1.95, 1), (2.7, .9), (d, 0)), P((0, .3), (1.9, 1), (d, .2)), .95, 1, .5)
    if name == 'damage_grunt': return throat(t, P((0, 270), (.05, 300), (d, 150)), np.minimum(1, t / .01) * np.exp(-np.maximum(0, t - .07) * 10), P((0, .7), (d, .15)), 1.15, .55, .55)
    if name == 'defeat_groan':
        x = throat(t, P((0, 260), (.3, 190), (1.1, 140), (2.0, 96), (d, 58)), P((0, 0), (.04, 1), (.6, .75), (1.5, .5), (2.4, .35), (d, 0)), P((0, .9), (1.2, .45), (d, .08)), 1.05, .75, .5)
        return x + .6 * laugh(t, [(2.0, .16, .5, .9, .3), (2.28, .18, .42, .8, .3), (2.62, .22, .34, .7, .25), (3.02, .4, .24, .56, .2)], 190, 1.05, .6, .6)
    raise ValueError(name)


def clap(t, at, g=1.):   # two gloved hands in a large dark hall
    v = np.maximum(0, t - at); n = len(t); on = t >= at
    x = on * (band(n, 600, 3400) * np.exp(-v * 62) + .7 * band(n, 250, 1100) * np.exp(-v * 38) + .5 * np.sin(TAU * 190 * v) * np.exp(-v * 46))
    for d, k in ((.011, .6), (.12, .2), (.23, .12)): w = np.maximum(0, t - at - d); x += k * (t >= at + d) * band(n, 500, 2600) * np.exp(-w * 55)
    return g * x


def voice(name):
    """One nonverbal cue (mono)."""
    d = next(v[1] for v in VOICE.values() if v[0] == name); t = tt(d); n = len(t); u = t / d; P = lambda *q: points(t, *q); arc = np.sin(np.pi * np.clip(u, 0, 1)); who, _, what = name.partition('_')
    if who == 'joker': return ring(joker(what, t, d), STAGE, .35, ((.085, .16), (.19, .1), (.34, .05)))
    if who == 'queen':
        if what == 'hum': x = throat(t, P((0, 330), (.9, 392), (1.9, 370), (d, 294)), arc ** .6, .06 + .12 * arc, 1.25, .04, .12, .012, .12)
        if what == 'laugh_cold': x = laugh(t, [(.05, .3, .65, .95, .3), (.42, .2, .85, 1.16, .4), (.68, .2, .9, 1.1, .4), (.94, .2, .85, 1.02, .4), (1.22, .55, .7, .86, .3)], 372, 1.28, .08, .3, .22)
        if what == 'resonance': x = sum(g * np.sin(TAU * f * t + 2 * np.sin(TAU * r * t)) for f, g, r in ((73.4, 1, .7), (110, .7, .9), (146.8, .5, 1.3), (220, .3, 1.7), (370, .16, 2.3))) * arc ** .7 + .5 * band(n, 120, 900) * arc * (.6 + .4 * np.sin(TAU * 2.2 * t)) + .3 * throat(t, 220 + 8 * np.sin(TAU * .6 * t), arc, .2 + 0 * t, 1.2, .05, .1, .01)
        if what == 'shriek': x = throat(t, P((0, 420), (.18, 900), (.8, 820), (1.3, 700), (d, 380)), P((0, 0), (.06, .9), (.3, 1), (1.2, .7), (d, 0)), P((0, .4), (.2, 1), (d, .4)), 1.35, .5, .45, .02, .35) + .35 * band(n, 2200, 7000) * arc ** 2
        if what == 'attack': x = throat(t, P((0, 480), (.08, 620), (d, 330)), np.minimum(1, t / .02) * np.exp(-np.maximum(0, t - .16) * 7), P((0, .9), (d, .3)), 1.3, .2, .4)
        if what == 'defeat': x = .8 * band(n, 900, 5200) * np.exp(-((t - .12) / .09) ** 2) + throat(t, P((0, 520), (.3, 470), (1.2, 330), (d, 220)), P((0, 0), (.12, 0), (.22, .9), (.9, .5), (d, 0)), P((0, .8), (1, .4), (d, .1)), 1.28, .12, .5, .014)
        if what == 'hurt': x = throat(t, P((0, 560), (d, 380)), np.minimum(1, t / .012) * np.exp(-np.maximum(0, t - .08) * 10), P((0, .7), (d, .2)), 1.3, .12, .5)
        return ring(x, WATER, .55, ((.13, .22), (.27, .14)))
    if who == 'king':
        if what == 'growl': x = throat(t, P((0, 38), (.9, 48), (d, 34)), arc ** .6, .12 + .25 * arc, .68, 1, .16)
        if what == 'command': x = throat(t, P((0, 82), (.1, 92), (.5, 70), (d, 52)), P((0, 0), (.04, 1), (.45, .8), (d, 0)), P((0, .5), (.12, .75), (d, .15)), .74, .7, .25)
        if what == 'roar': x = throat(t, P((0, 46), (.35, 88), (1.5, 76), (d, 38)), P((0, 0), (.25, .9), (.6, 1), (1.8, .8), (d, 0)), P((0, .2), (.4, 1), (1.7, .9), (d, .2)), .72, .95, .35) + .3 * band(n, 200, 1400) * arc * (.5 + .5 * np.sin(TAU * 9 * t)) + .4 * np.sin(TAU * 41 * t) * np.exp(-t * 1.6)
        if what == 'cast': x = throat(t, P((0, 44), (.7, 62), (.85, 104), (d, 54)), P((0, 0), (.6, .5), (.85, 1), (1.05, .7), (d, 0)), P((0, .05), (.7, .3), (.85, .95), (d, .2)), .74, .85, .3) + .25 * creak(t, .1, d * .7)
        if what == 'rage': x = throat(t, P((0, 60), (.2, 124), (1.4, 108), (d, 44)), P((0, 0), (.1, 1), (1.6, .9), (d, 0)), P((0, .4), (.2, 1), (1.6, 1), (d, .2)), .74, 1, .45) + .45 * throat(t, P((0, 30), (.2, 62), (d, 26)), P((0, 0), (.1, 1), (1.6, .9), (d, 0)), .6 + 0 * t, .6, 1, .1)
        if what == 'attack': x = throat(t, P((0, 96), (.1, 108), (d, 56)), np.minimum(1, t / .025) * np.exp(-np.maximum(0, t - .18) * 6.5), P((0, .85), (d, .2)), .74, .75, .35)
        if what == 'defeat': x = throat(t, P((0, 92), (.5, 72), (1.8, 48), (d, 30)), P((0, 0), (.06, 1), (.9, .7), (2.1, .45), (d, 0)), P((0, .8), (1.2, .4), (d, .05)), .72, .8, .35) + .3 * creak(t, .9, 1.8)
        if what == 'hurt': x = throat(t, P((0, 88), (d, 54)), np.minimum(1, t / .015) * np.exp(-np.maximum(0, t - .1) * 8), P((0, .55), (d, .12)), .74, .8, .3)
        return ring(x, WOOD, .6, ((.1, .12),))
    if who == 'ace':
        cold = lambda x: x * (.78 + .22 * np.sin(TAU * 63 * t))         # a throat full of frost: ring modulation
        if what == 'breath': x = cold(band(n, 700, 4200) * (np.where(t < 1, np.sin(np.pi * np.clip(t, 0, 1)) ** 1.3, 0) * .7 + np.where(t > 1.1, np.sin(np.pi * np.clip((t - 1.1) / (d - 1.1), 0, 1)) ** 1.2, 0)) + .25 * throat(t, 78 - 8 * u, np.where(t > 1.1, arc, 0), .15 + 0 * t, .9, .9, .3))
        if what == 'hum': x = cold(throat(t, P((0, 70), (1.1, 76), (d, 66)), arc ** .5, .05 + .06 * arc, .9, .25, .12, .004, .2))
        if what == 'grunt': x = cold(throat(t, P((0, 150), (.06, 168), (d, 92)), np.minimum(1, t / .012) * np.exp(-np.maximum(0, t - .1) * 9), P((0, .9), (d, .25)), .95, .6, .5))
        if what == 'roar': x = cold(throat(t, P((0, 78), (.22, 150), (1.2, 132), (d, 60)), P((0, 0), (.1, .9), (.4, 1), (1.5, .8), (d, 0)), P((0, .3), (.2, 1), (1.4, .9), (d, .2)), .92, .85, .55)) + .22 * band(n, 2500, 8000) * arc ** 1.5
        if what == 'rage': x = cold(throat(t, P((0, 90), (.3, 210), (1.4, 176), (d, 66)), P((0, 0), (.15, 1), (1.6, .95), (d, 0)), P((0, .4), (.25, 1), (1.7, 1), (d, .2)), .95, 1, .6)) + .4 * throat(t, P((0, 45), (.3, 104), (d, 34)), P((0, 0), (.15, 1), (1.6, .9), (d, 0)), .7 + 0 * t, .8, 1, .2)
        if what == 'defeat': x = cold(throat(t, P((0, 150), (.4, 118), (1.6, 80), (d, 48)), P((0, 0), (.05, 1), (.8, .7), (1.9, .45), (d, 0)), P((0, .8), (1.1, .4), (d, .08)), .94, .7, .6)) + .3 * band(n, 1500, 6000) * np.exp(-((t - 2.2) / .5) ** 2)
        if what == 'hurt': x = cold(throat(t, P((0, 148), (d, 96)), np.minimum(1, t / .01) * np.exp(-np.maximum(0, t - .07) * 10), P((0, .6), (d, .15)), .95, .5, .5))
        return ring(x, ICE, .35, ((.07, .16), (.15, .1)))
    # Warden (low, warm) and Astra (high, light): small human sounds, no words
    f, s = (128, 1.0) if who == 'warden' else (262, 1.24)
    T = lambda pitch, amp, mouth, rough=.06, br=.25, vib=.004: throat(t, np.asarray(pitch) * f, amp, mouth, s, rough, br, vib)
    if what == 'surprise': return T(P((0, 1.1), (.1, 1.5), (d, 1.28)), P((0, 0), (.03, 1), (.2, .6), (d, 0)), P((0, .5), (d, .25)), .05, .4)
    if what == 'concern': return T(P((0, 1.05), (.25, .96), (d, .84)), P((0, 0), (.08, .8), (.4, .6), (d, 0)), .04 + .04 * arc, .05, .15)
    if what == 'hurt': return T(P((0, 1.35), (.08, 1.25), (d, .85)), np.minimum(1, t / .015) * np.exp(-np.maximum(0, t - .12) * 8), P((0, .6), (d, .12)), .35, .45)
    if what == 'chuckle': return laugh(t, [(.04, .13, .65, 1.1, .25), (.21, .13, .8, 1.16, .3), (.38, .13, .7, 1.08, .25), (.56, .24, .5, .94, .2)], f * 1.12, s * 1.04, .04, .35, .2)
    if what == 'sigh': return .8 * band(n, 500 * s, 2600 * s) * P((0, 0), (.12, .35), (.32, .1), (.45, .9), (d, 0)) + .35 * T(P((0, 1), (.45, 1.02), (d, .78)), P((0, 0), (.42, 0), (.55, .6), (d, 0)), .1 + 0 * t, .04, .4)
    if what == 'cry':
        x = np.zeros(n)
        for k, (q, g) in enumerate(((.05, .7), (.3, .9), (.52, .7), (1.05, .6))): v = (t - q) / .17; e = np.where((v >= 0) & (v <= 1), np.sin(np.pi * np.clip(v, 0, 1)), 0); x += g * e * (.8 * band(n, 800 * s, 3600) + 0)
        return x + T(P((0, 1.3), (1.2, 1.34), (1.5, 1.2), (d, .96)), P((0, 0), (1.18, 0), (1.35, .5), (1.8, .35), (d, 0)), .12 + 0 * t, .12, .55, .018)
    if what == 'distress': return T(P((0, 1.3), (.15, 1.85), (.7, 1.7), (d, 1.1)), P((0, 0), (.05, .9), (.3, 1), (.8, .6), (d, 0)), P((0, .5), (.2, 1), (d, .4)), .3, .4, .012)
    raise ValueError(name)


def creak(t, at, length):   # old wood under strain
    v = np.clip((t - at) / length, 0, 1); rate = 16 + 34 * v; p = np.cumsum(rate) / SR; k = (p % 1); return np.where((t >= at) & (t <= at + length), np.exp(-k * 9) * (np.sin(TAU * 240 * k / 20) + .5 * np.sin(TAU * 610 * k / 20)), 0) * np.sin(np.pi * v)


VOICE = {  # AudioConfig id: (file, duration, gain, group, cooldown)
    'QueenHum': ('queen_hum', 2.8, .5, 'medium', 3), 'QueenLaughCold': ('queen_laugh_cold', 2.0, .62, 'medium', 2), 'QueenResonance': ('queen_resonance', 3.2, .55, 'medium', 3), 'QueenShriek': ('queen_shriek', 1.8, .6, 'high', 4), 'QueenAttackVocal': ('queen_attack', .7, .42, 'medium', 1.2), 'QueenDefeatGasp': ('queen_defeat', 2.4, .7, 'high', 2), 'QueenHurt': ('queen_hurt', .45, .34, 'low', 2.4),
    'KingGrowl': ('king_growl', 2.2, .68, 'medium', 2), 'KingCommand': ('king_command', .95, .7, 'medium', 1.2), 'KingForestRoar': ('king_roar', 2.8, .85, 'high', 3), 'KingRootGrunt': ('king_cast', 1.5, .6, 'medium', 1.5), 'KingRage': ('king_rage', 2.4, .88, 'high', 4), 'KingAttackVocal': ('king_attack', .8, .55, 'medium', 1.2), 'KingDefeatGroan': ('king_defeat', 3.2, .85, 'high', 2), 'KingHurt': ('king_hurt', .55, .42, 'low', 2.4),
    'AceBreath': ('ace_breath', 2.6, .42, 'medium', 3), 'AceHum': ('ace_hum', 2.4, .55, 'medium', 3), 'AceGrunt': ('ace_grunt', .6, .52, 'medium', 1.2), 'AceRoar': ('ace_roar', 2.2, .8, 'high', 3), 'AceRage': ('ace_rage', 2.4, .86, 'high', 4), 'AceDefeatGroan': ('ace_defeat', 3.0, .82, 'high', 2), 'AceHurt': ('ace_hurt', .45, .38, 'low', 2.4),
    'JokerLaughShort': ('joker_laugh_short', 1.0, .66, 'medium', 2), 'JokerLaughMedium': ('joker_laugh_medium', 2.0, .7, 'medium', 3), 'JokerLaughLong': ('joker_laugh_long', 4.6, .78, 'high', 5), 'JokerLaughSinister': ('joker_laugh_sinister', 3.8, .8, 'high', 4), 'JokerLaughManiac': ('joker_laugh_maniac', 4.4, .8, 'high', 6),
    'JokerChuckle': ('joker_chuckle_mocking', 1.5, .56, 'medium', 2.5), 'JokerGiggle': ('joker_giggle_creepy', 2.9, .5, 'medium', 4), 'JokerScoff': ('joker_scoff', .6, .5, 'medium', 2), 'JokerClapLaugh': ('joker_clap_laugh', 3.0, .74, 'high', 4), 'JokerGrowl': ('joker_low_growl', 2.2, .7, 'medium', 3), 'JokerAngryRoar': ('joker_angry_roar', 2.4, .86, 'high', 4), 'JokerFuriousRoar': ('joker_furious_roar', 3.4, .92, 'high', 6),
    'JokerAttackGrunt': ('joker_attack_grunt', .6, .5, 'medium', 1.4), 'JokerCastGrunt': ('joker_cast_grunt', 1.3, .56, 'medium', 2), 'JokerPhaseVoice': ('joker_phase_transition', 3.4, .88, 'high', 4), 'JokerDamageGrunt': ('joker_damage_grunt', .42, .38, 'low', 2.6), 'JokerDefeatGroan': ('joker_defeat_groan', 4.0, .86, 'high', 3),
    **{f'{who.title()}{what.title()}': (f'{who}_{what}', dur, g, 'medium', 1) for who, k in (('warden', 1.), ('astra', .92)) for what, dur, g in (('surprise', .45, .34), ('concern', .75, .3), ('hurt', .55, .36), ('chuckle', .95, .32), ('sigh', 1.3, .3), ('cry', 2.3, .34), ('distress', 1.1, .42))}}

FX = {'SlowClap': ('slow_clap', .7, .8, 'high', .3), 'BodyFall': ('body_fall', .8, .62, 'medium', .2), 'StoneDoor': ('stone_door', 3.6, .72, 'high', 2), 'WaterSurge': ('water_surge', 2.6, .6, 'medium', 1), 'WaveWash': ('wave_wash', 4.0, .36, 'low', 2), 'RootsGrow': ('roots_grow', 2.6, .6, 'medium', 1.5), 'IceBreak': ('ice_break', 1.4, .6, 'medium', .6), 'SeedChime': ('seed_chime', 3.2, .46, 'medium', 1.5),
      'HologramOn': ('hologram_on', 1.6, .42, 'medium', 1), 'FusionReaction': ('fusion_reaction', 2.6, .6, 'high', 2), 'GateOpen': ('gate_open', 4.4, .85, 'high', 3), 'CelestialSwell': ('celestial_swell', 5.0, .6, 'high', 3), 'CelestialRelease': ('celestial_release', 6.0, .8, 'high', 4), 'GateImplode': ('gate_implode', 3.0, .8, 'high', 3), 'SealCrack': ('seal_crack', 2.2, .66, 'medium', 1), 'CloakBow': ('cloak_bow', .9, .36, 'medium', .6), 'Teleport': ('teleport', .9, .5, 'medium', .4), 'FlowerRest': ('flower_rest', .9, .34, 'medium', 1), 'GardenWind': ('garden_wind', 6.0, .34, 'low', 3), 'BlizzardGust': ('blizzard_gust', 3.6, .42, 'medium', 2)}


def fx(name):
    d = next(v[1] for v in FX.values() if v[0] == name); t = tt(d); n = len(t); u = t / d; arc = np.sin(np.pi * u); P = lambda *q: points(t, *q); bell = lambda note, at, dec=2., g=.3: (t >= at) * g * np.sin(TAU * hz(note) * np.maximum(0, t - at)) * np.exp(-np.maximum(0, t - at) * dec) * np.minimum(1, np.maximum(0, t - at) / .006)
    glide = lambda a, b, k=1.: np.sin(TAU * np.cumsum(a * (b / a) ** (u ** k)) / SR)
    if name == 'slow_clap': return clap(t, .01)
    if name == 'body_fall': return np.sin(TAU * (52 * t + 40 * (1 - np.exp(-t * 26)) / 26)) * np.exp(-t * 11) + .5 * band(n, 200, 2400) * np.exp(-t * 16) + .25 * band(n, 1200, 5200) * np.exp(-np.maximum(0, t - .06) * 9) * (t > .06)
    if name == 'stone_door': return (band(n, 40, 260) * (.7 + .3 * slow(n, 12)) + .5 * band(n, 260, 1600) * (.5 + .5 * slow(n, 22)) ** 2) * P((0, 0), (.15, 1), (2.8, .9), (3.05, 0), (d, 0)) + (t > 3.0) * np.exp(-np.maximum(0, t - 3.0) * 8) * (1.4 * np.sin(TAU * 44 * t) + .6 * band(n, 200, 1800))
    if name == 'water_surge': return band(n, 150, 3200) * P((0, 0), (.5, 1), (1.1, .7), (d, 0)) * (.8 + .2 * slow(n, 14)) + .6 * glide(60, 110) * arc + sum(bell(60 + k * 5 % 17, .4 + k * .13, 14, .12) for k in range(9))
    if name == 'wave_wash': return band(n, 300, 5200) * P((0, 0), (1.2, 1), (1.7, .7), (d, 0)) ** 1.4 + .5 * band(n, 60, 300) * P((0, 0), (1, 1), (d, 0))
    if name == 'roots_grow': return .8 * creak(t, 0, 1.5) + .7 * creak(t, .5, 1.8) + .5 * band(n, 120, 900) * arc * (.5 + .5 * slow(n, 16)) + .5 * glide(46, 92) * arc
    if name == 'ice_break':
        x = np.zeros(n)
        for s, g in ((0, 1), (.05, .6), (.13, .8), (.27, .5), (.5, .4)): v = np.maximum(0, t - s); x += (t >= s) * g * (band(n, 1800, 9000) * np.exp(-v * 40) + .5 * np.sin(TAU * 1730 * v) * np.exp(-v * 30) + .4 * np.sin(TAU * 130 * v) * np.exp(-v * 18))
        return x
    if name == 'seed_chime': return sum(bell(n_, k * .16, 1.5, .32) for k, n_ in enumerate((77, 81, 84, 89, 93))) + .1 * band(n, 4000, 9000) * arc ** 2
    if name == 'hologram_on': return .5 * glide(300, 1400, .5) * np.exp(-t * 3.4) + bell(88, .16, 5, .3) + bell(95, .3, 5, .22) + .18 * band(n, 2500, 8000) * (np.sin(TAU * 31 * t) > 0) * np.exp(-t * 3)
    if name == 'fusion_reaction': return .6 * glide(110, 440, 1.6) * P((0, 0), (1.3, 1), (1.45, 0), (d, 0)) + .4 * glide(165, 660, 1.6) * P((0, 0), (1.3, 1), (1.45, 0), (d, 0)) + (t > 1.4) * np.exp(-np.maximum(0, t - 1.4) * 2.2) * (.8 * np.sin(TAU * 55 * t) + .4 * band(n, 800, 6000) * np.exp(-np.maximum(0, t - 1.4) * 5)) + sum(bell(k, 1.42, 2, .2) for k in (74, 81, 86))
    if name == 'gate_open': return .9 * glide(30, 64) * P((0, 0), (1.6, .8), (2.2, 1), (d, 0)) + .5 * glide(45.3, 97) * arc + .6 * band(n, 120, 1600) * (.6 + .4 * np.sin(TAU * np.cumsum(3 + 6 * u) / SR)) * arc + (t > 1.7) * np.exp(-np.maximum(0, t - 1.7) * 1.8) * (np.sin(TAU * 36 * t) + .4 * band(n, 400, 5000))
    if name == 'celestial_swell': return sum(.22 * np.sin(TAU * hz(k) * t + j) * P((0, 0), (2.6, 1), (d, 0)) ** 1.5 for j, k in enumerate((57, 64, 69, 73, 76, 81))) + .16 * band(n, 3000, 9000) * arc ** 2
    if name == 'celestial_release': return sum(.22 * np.sin(TAU * hz(k) * t + j + .8 * np.sin(TAU * .4 * t)) * P((0, 0), (2.8, 1), (3.6, .9), (d, 0)) for j, k in enumerate((50, 57, 62, 66, 69, 74, 78, 86))) + .3 * band(n, 1500, 9000) * P((0, 0), (2.9, 1), (3.4, .6), (d, 0)) ** 1.6 + .7 * np.sin(TAU * 41 * t) * P((0, 0), (2.8, 0), (2.95, 1), (d, 0))
    if name == 'gate_implode': return (.8 * glide(150, 30, .7) + .7 * band(n, 200, 3600) * (.5 + .5 * np.sin(TAU * np.cumsum(5 + 22 * u) / SR))) * P((0, 0), (1.5, 1), (1.9, 0), (d, 0)) + (t > 1.9) * np.exp(-np.maximum(0, t - 1.9) * 4) * (np.sin(TAU * 35 * t) + .5 * band(n, 200, 2600))
    if name == 'seal_crack': return (.9 * band(n, 700, 7000) * np.exp(-t * 22) + .6 * np.sin(TAU * 88 * t) * np.exp(-t * 7)) + sum(bell(k, at, 5, .24) for k, at in ((90, .1), (86, .28), (81, .5), (77, .8), (70, 1.15)))
    if name == 'cloak_bow': return band(n, 300, 2600) * arc ** 1.6 * (.8 + .2 * slow(n, 18))
    if name == 'teleport': return (.7 * glide(900, 120, .6) + .6 * band(n, 600, 6000)) * np.sin(np.pi * u ** .5) ** 1.5 + .5 * np.sin(TAU * 60 * t) * np.exp(-t * 7)
    if name == 'flower_rest': return .5 * band(n, 900, 5200) * arc ** 2 + bell(84, .25, 5, .1)
    if name == 'garden_wind': return band(n, 180, 1200) * arc ** 1.3 * (.7 + .3 * slow(n, 1.2)) + .25 * band(n, 2500, 7000) * arc ** 2 * (.5 + .5 * slow(n, 3))
    if name == 'blizzard_gust': return (band(n, 250, 1800) + .5 * band(n, 1800, 6000)) * arc ** 1.4 * (.7 + .3 * slow(n, 3)) + .25 * np.sin(TAU * np.cumsum(520 + 160 * slow(n, 1.5)) / SR) * arc ** 3
    raise ValueError(name)


FOLDERS = {**{v[0]: 'assets/audio/voices' for v in VOICE.values()}, **{v[0]: 'assets/audio/story' for v in FX.values()}}
MANIFEST = ROOT / 'ArtSource/Audio/saga-audio-manifest.json'


def register():
    table = {**VOICE, **FX}; sp = ROOT / 'layouts/game-scene.json'; scene = json.loads(sp.read_text(encoding='utf-8'))
    audio = next(v for v in scene['variables'] if v['name'] == 'AudioConfig')
    group = lambda name: next((v for v in audio['children'] if v['name'] == name), None)
    def put(name, key, value):
        g = group(name)
        if not g: g = J.pack(name, {}); audio['children'].append(g)
        old = next((v for v in g['children'] if v['name'] == key), None); new = J.pack(key, value)
        if old: new['persistentUuid'] = old.get('persistentUuid', new['persistentUuid']); g['children'][g['children'].index(old)] = new
        else: g['children'].append(new)
    for key, (f, d, gain, g, cool) in table.items(): put('SFX', key, {'File': f'{FOLDERS[f]}/{f}.ogg', 'Duration': d, 'Gain': gain, 'Group': g, 'Cooldown': cool, 'VaryPitch': key.endswith(('Grunt', 'Hurt', 'Vocal', 'Chuckle', 'LaughShort')) or key == 'SlowClap'})
    for key, (f, _) in MUSIC.items():
        if key in done(): put('Music', key, {'Duration': round(done()[key]['decoded']['duration']), 'File': f'assets/audio/music/{f}.ogg'})
    for boss, key in BOSS_MUSIC.items(): put('BossMusic', boss, key)
    level = group('LevelMusic'); level['children'] = [v for v in level['children'] if v['name'] != '1-5']      # the boss rule owns Jack's theme now
    sp.write_text(json.dumps(scene, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    pp = ROOT / 'Tower Defense.json'; project = json.loads(pp.read_text(encoding='utf-8')); res = project['resources']['resources']; have = {r['name'] for r in res}
    for f, sound_ in [(f'{FOLDERS[v[0]]}/{v[0]}.ogg', True) for v in table.values()] + [(f'assets/audio/music/{v[0]}.ogg', False) for v in MUSIC.values()]:
        if f not in have and (ROOT / f).is_file(): res.append({'file': f, 'kind': 'audio', 'metadata': '', 'name': f, 'preloadAsMusic': False, 'preloadAsSound': sound_, 'preloadInCache': False, 'userAdded': True})
    pp.write_text(json.dumps(project, ensure_ascii=False, indent=2) + '\n', encoding='utf-8'); print('Registered', len(table), 'cues and', len(MUSIC), 'pieces')


def done(): return {a['id']: a for a in json.loads(MANIFEST.read_text(encoding='utf-8'))['assets']} if MANIFEST.is_file() else {}
def keep(table): MANIFEST.write_text(json.dumps({'method': 'numpy synthesis (tools/compose-saga-audio.py), local Chromium WebCodecs Opus; no samples, speech synthesis or downloads', 'sampleRate': SR, 'assets': list(table.values())}, indent=1) + '\n', encoding='utf-8')


async def main(only):
    for f in set(FOLDERS.values()): (ROOT / f).mkdir(parents=True, exist_ok=True)
    table = done()
    async with A.codec.Codec() as c:
        for f, d, *_ in {**VOICE, **FX}.values():
            if only and f not in only: continue
            A.RNG = np.random.default_rng(int(hashlib.sha256(f.encode()).hexdigest()[:8], 16))
            x = np.asarray(voice(f) if f in {v[0] for v in VOICE.values()} else fx(f), np.float64); x -= x.mean(); x /= np.abs(x).max() + 1e-9; x = np.tanh(1.3 * x) * .62; x[-900:] *= np.linspace(1, 0, 900); x[:96] *= np.linspace(0, 1, 96)
            assert np.isfinite(x).all(), f
            data, m = await c.encode(x.astype(np.float32), 64000); target = ROOT / FOLDERS[f] / f'{f}.ogg'; target.write_bytes(data); assert m['peak'] < .85 and m['rms'] > .015, (f, m)
            table[f] = {'id': f, 'file': target.relative_to(ROOT).as_posix(), 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'decoded': m}; print(f, len(data), round(m['rms'], 3), round(m['peak'], 3), flush=True)
        for key, (f, compose) in MUSIC.items():
            if only and key not in only: continue
            A.RNG = np.random.default_rng(20261216); pcm, info = compose(); data, m = await c.encode(pcm, 112000); target = ROOT / f'assets/audio/music/{f}.ogg'; target.write_bytes(data)
            print(key, len(data), {k: round(v, 4) for k, v in m.items()}, flush=True); assert m['peak'] < .85 and m['rms'] > .035 and m['loopJump'] < .06 and m['edgeRMS'] > .004, m
            table[key] = {'id': key, 'file': target.relative_to(ROOT).as_posix(), 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'decoded': m, 'score': info}; inst.cache_clear()
    keep(table); register()


if __name__ == '__main__':
    if '--register' in sys.argv: register()
    else: asyncio.run(main(next((a.split('=', 1)[1].split(',') for a in sys.argv[1:] if a.startswith('--only=')), None)))
