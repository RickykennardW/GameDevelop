"""Original story soundtrack and story SFX for THE LAST STARLIGHT (Prologue, Stages 1-1 and 1-3). Final OGG Opus only.

    $env:GD_BROWSER='C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'
    python tools/compose-story-audio.py
    python tools/compose-story-audio.py --sfx=energy_pulse,station_shutdown   # only these SFX, no music re-encode

Note-level score rendered with numpy additive / modal synthesis (harp, celesta, flute, bowed strings, horn, choir,
pads, bells, drums), a circular convolution reverb (so every tail wraps over the loop point) and the local
Chromium WebCodecs Opus encoder (tools/audio-codec-browser.py). No samples, downloads or intermediate WAVs.

Music (stereo, seamless loops):
    WarmBeginning   assets/audio/music/a_warm_beginning.ogg     F major, 80 BPM, 48 bars (144 s)  Prologue P-1
    CalderaSignal   assets/audio/music/the_caldera_signal.ogg   D minor, 88 BPM, 48 bars (~131 s) Stage 1-1
Both carry the same Starlight motif (5th up to the tonic, then a falling line): bright in F major in the tutorial,
minor with a raised 7th at the caldera, and once, in the caldera's quiet middle, in its original major form.
SFX (mono) in assets/audio/story/: shield_activate, shield_impact, signal_corruption, signal_transmission,
core_instability, core_rupture, energy_dissipate; caldera_ambience (16 s loop: magma + Celestial Defense Relay hum).
Stage 1-3: machinery_activation, antenna_rotation, electrical_interference, energy_pulse, station_shutdown,
scanner_detection; canyon_ambience (16 s loop: canyon wind, distant magma, a weak station hum).
Registration (resources, AudioConfig.Music / LevelMusic / SFX) is done by tools/build-prologue.py.
"""
import asyncio, hashlib, importlib.util, json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent; SR = 48000
spec = importlib.util.spec_from_file_location('audio_codec', ROOT / 'tools/audio-codec-browser.py'); codec = importlib.util.module_from_spec(spec); spec.loader.exec_module(codec)
RNG = np.random.default_rng(20261207)


def hz(n): return 440 * 2 ** ((n - 69) / 12)
def tt(sec): return np.arange(round(sec * SR), dtype=np.float32) / SR
def env(t, gate, attack, release):
    return np.minimum(1, t / max(.001, attack)) ** .8 * np.where(t <= gate, 1, np.exp(-np.maximum(0, t - gate) / max(.001, release)))
def smooth_noise(n, width):
    x = RNG.normal(0, 1, n).astype(np.float32); return np.convolve(x, np.ones(width, np.float32) / width, mode='same')
def band(n, lo, hi):   # periodic band-limited noise (FFT domain): loops without a seam
    spec = np.fft.rfft(RNG.normal(0, 1, n)); f = np.fft.rfftfreq(n, 1 / SR); spec[(f < lo) | (f > hi)] = 0
    x = np.fft.irfft(spec, n).astype(np.float32); return x / (np.abs(x).max() + 1e-9)


# ---------------------------------------------------------------- instruments
def inst(kind, note, gate, ph=0.0):
    f = hz(note)
    if kind == 'harp':      # plucked string: stretched partials, higher ones die first, pluck-position comb
        t = tt(gate + 2.6); x = np.zeros(len(t), np.float32)
        for h in range(1, 11):
            fh = f * h * (1 + .00035 * h * h)
            if fh > 9000: break
            x += abs(np.sin(np.pi * h * .19)) / h ** 1.15 * np.sin(2 * np.pi * fh * t + ph * h) * np.exp(-t * (.9 + .5 * h ** 1.1))
        return x * np.minimum(1, t / .003) * .5
    if kind == 'celesta':   # struck metal bar over a resonator: near-sine fundamental, quick upper partials, soft hammer
        t = tt(gate + 2.2); x = np.zeros(len(t), np.float32)
        for r, a, d in [(1, 1, 1.5), (2, .12, .5), (4, .30, .32), (6.97, .06, .14), (9.3, .025, .07)]:
            if f * r < 12000: x += a * np.sin(2 * np.pi * f * r * t + ph) * np.exp(-t / d)
        x += .25 * smooth_noise(len(t), 3) * np.exp(-t * 900)
        return x * np.minimum(1, t / .002) * .45
    if kind == 'bell':
        t = tt(gate + 3.5); x = np.zeros(len(t), np.float32)
        for r, a, d in [(.5, .35, 3.2), (1, 1, 2.4), (1.19, .32, 1.6), (1.5, .2, 1.2), (2.0, .25, 1.0), (2.74, .12, .6), (4.07, .05, .3)]:
            x += a * np.sin(2 * np.pi * f * r * t + ph) * np.exp(-t / d)
        return x * np.minimum(1, t / .004) * .22
    if kind == 'flute':     # breathy flute: soft harmonics, delayed vibrato, band of breath noise
        t = tt(gate + .5); vib = 1 + .0045 * np.sin(2 * np.pi * 5.1 * t + ph) * np.clip((t - .35) / .4, 0, 1)
        phase = 2 * np.pi * f * np.cumsum(vib) / SR; x = np.sin(phase) + .22 * np.sin(2 * phase) + .09 * np.sin(3 * phase) + .03 * np.sin(4 * phase)
        breath = smooth_noise(len(t), 5) - smooth_noise(len(t), 40); x += .06 * breath / (np.abs(breath).max() + 1e-9)
        return x * env(t, gate, .09, .22) * .4
    if kind in ('strings', 'lowstrings'):   # bowed ensemble: 3 detuned additive saws, vibrato, slow bow
        t = tt(gate + 1.4); x = np.zeros(len(t), np.float32); top = 5200 if kind == 'strings' else 2600
        for k, det in enumerate((-.004, 0, .0042)):
            vib = 2 * np.pi * f * (1 + det) * t + .0035 * f / 5.3 * np.sin(2 * np.pi * (5.3 + k * .3) * t + ph + k)
            for h in range(1, 12):
                if f * h > top: break
                x += np.sin(h * vib + ph * h) / h ** 1.25 * .2
        return x * env(t, gate, .45 if kind == 'strings' else .2, .9)
    if kind == 'horn':      # warm brass-like lead
        t = tt(gate + .9); vib = 2 * np.pi * f * t + .002 * f / 4.8 * np.sin(2 * np.pi * 4.8 * t + ph) * np.clip((t - .3) / .4, 0, 1)
        bright = np.clip(t / .25, 0, 1); x = np.zeros(len(t), np.float32)
        for h, a in [(1, 1), (2, .55), (3, .34), (4, .2), (5, .1), (6, .05)]:
            x += a * (bright if h > 2 else 1) * np.sin(h * vib)
        return x * env(t, gate, .12, .45) * .32
    if kind == 'pad':
        t = tt(gate + 3); x = np.zeros(len(t), np.float32)
        for det in (-.003, .003):
            for h, a in [(1, .28), (2, .085), (3, .04), (5, .01)]:
                x += a * np.sin(2 * np.pi * f * (1 + det) * h * t + .08 * np.sin(2 * np.pi * .19 * t + ph) + ph)
        return x * env(t, gate, 1.8, 2.6) * (.88 + .12 * np.sin(2 * np.pi * .13 * t + ph))
    if kind == 'choir':     # wordless "ah" via formant-weighted harmonics
        t = tt(gate + 2.4); x = np.zeros(len(t), np.float32)
        for h in range(1, 24):
            fr = f * h
            if fr > 8500: break
            w = .1 / h + sum(a * np.exp(-.5 * ((fr - c) / wd) ** 2) for (c, wd), a in zip([(650, 150), (1080, 180), (2650, 260)], [.42, .2, .07]))
            x += w * np.sin(2 * np.pi * fr * t + .04 * h * np.sin(2 * np.pi * .27 * t + ph) + ph)
        return x * env(t, gate, 1.2, 2.2) * .38
    if kind == 'bass':
        t = tt(gate + .8); return (np.sin(2 * np.pi * f * t) * .7 + .18 * np.sin(4 * np.pi * f * t)) * env(t, gate, .02, .35)
    raise ValueError(kind)


def drum(gate=.6, low=48, heavy=False):   # taiko-like low drum: pitch-dropping body + skin noise
    t = tt(gate); f0 = hz(low); body = np.sin(2 * np.pi * (f0 * t + f0 * 1.4 * (1 - np.exp(-t * 22)) / 22)) * np.exp(-t * (6 if heavy else 9))
    skin = smooth_noise(len(t), 25) * np.exp(-t * 24)
    x = .7 * body + .25 * skin; x *= np.minimum(1, t / .003); x[-200:] *= np.linspace(1, 0, 200); return x


def add(mix, x, start, gain, pan=0.0):   # circular add: material past the end continues at the start (seamless loop)
    start = round(start * SR) % len(mix); x = x.astype(np.float32, copy=False); p = (pan + 1) * np.pi / 4
    for c, g in ((0, np.cos(p) * gain), (1, np.sin(p) * gain)):
        rem = len(x); off = 0; pos = start
        while rem:
            n = min(rem, len(mix) - pos); mix[pos:pos + n, c] += x[off:off + n] * g; off += n; rem -= n; pos = 0


def finish(mix, target_rms, size=4.0, decay=.8, wet=.2):
    dry = mix.copy()
    for c in range(2):
        n = round(size * SR); it = np.arange(n) / SR
        ir = RNG.normal(0, 1, n) * np.exp(-it / decay); ir = np.convolve(ir, np.ones(37) / 37, mode='same'); ir /= np.sqrt(np.sum(ir ** 2)); ir *= wet
        for d, g in ((.097, .1), (.181, .065), (.347, .035)): ir[round(d * SR)] += g
        mix[:, c] += np.fft.irfft(np.fft.rfft(dry[:, c]) * np.fft.rfft(ir, n=len(mix)), n=len(mix)).astype(np.float32) + .04 * np.roll(dry[:, 1 - c], round(.223 * SR))
    mix -= mix.mean(axis=0); mix *= target_rms / np.sqrt(np.mean(mix.astype(np.float64) ** 2))
    return (.55 * np.tanh(mix / .55)).astype(np.float32)


# ---------------------------------------------------------------- the shared Starlight motif: (beat, semitones above the tonic, beats)
MOTIF = [(0, 7, 1), (1, 12, 1.5), (2.5, 11, .5), (3, 9, 1), (4, 7, 2), (6, 4, 2)]        # major: 5 1' 7 6 5 3
MOTIF_MINOR = [(0, 7, 1), (1, 12, 1.5), (2.5, 11, .5), (3, 8, 1), (4, 7, 2), (6, 3, 2)]  # minor, raised 7th: 5 1' #7 b6 5 b3
def motif(mix, beat, tonic, at, kind, gain, pan=0.0, shape=MOTIF):
    for b, st, d in shape: add(mix, inst(kind, tonic + st, d * beat * .95, at * .3), at + b * beat, gain, pan)


def warm_beginning():
    bpm, bars = 80, 48; beat = 60 / bpm; mix = np.zeros((round(bars * 4 * beat * SR), 2), np.float32)
    chords = [(41, [53, 57, 60, 64]), (38, [53, 57, 60, 64]), (46, [50, 53, 57, 60]), (48, [52, 55, 60, 62]),
              (45, [52, 55, 60, 64]), (38, [53, 57, 60, 62]), (43, [53, 57, 58, 62]), (48, [53, 55, 58, 62])]
    melody = [(0, 0, 77, 2), (0, 2, 79, 1), (0, 3, 81, 1), (1, 0, 79, 3), (1, 3, 77, 1), (2, 0, 76, 2), (2, 2, 77, 1), (2, 3, 74, 1), (3, 0, 72, 4),
              (4, 0, 74, 1.5), (4, 1.5, 77, .5), (4, 2, 81, 2), (5, 0, 79, 2), (5, 2, 77, 2), (6, 0, 76, 2), (6, 2, 74, 2), (7, 0, 72, 4),
              (8, 0, 76, 2), (8, 2, 79, 2), (9, 0, 84, 3), (9, 3, 81, 1), (10, 0, 81, 2), (10, 2, 79, 1), (10, 3, 77, 1), (11, 0, 76, 2), (11, 2, 74, 2),
              (12, 0, 74, 1), (12, 1, 77, 1), (12, 2, 82, 2), (13, 0, 81, 2), (13, 2, 79, 2), (14, 0, 77, 2), (14, 2, 76, 1), (14, 3, 74, 1), (15, 0, 72, 4)]
    for bar in range(0, bars, 2):
        cyc, local = bar // 16, bar % 16; bass, notes = chords[local // 2]; at = bar * 4 * beat
        for i, n in enumerate(notes): add(mix, inst('pad', n, 8 * beat, i * .7), at, .1, -.7 + i * .45)
        add(mix, inst('pad', bass, 8 * beat, .3), at, .09, 0)
        if cyc >= 1 or local >= 8:   # strings swell in from the second half of the first pass
            for i, n in enumerate(notes[1:]): add(mix, inst('strings', n, 7.8 * beat, i + .2), at, .03 if cyc == 0 else .045, -.5 + i * .5)
            add(mix, inst('lowstrings', bass + 12, 7.8 * beat, .4), at, .05, .1)
        arp = [notes[0], notes[1], notes[2], notes[3], notes[2] + 12, notes[3], notes[2], notes[1]]   # harp, gentle eighths, ascending and back
        for k in range(16):
            n = arp[k % 8] + (12 if (k // 8) % 2 and cyc == 2 else 0)
            add(mix, inst('harp', n, .5 * beat, k * .37), at + k * .5 * beat, .16 if k % 8 == 0 else .11, -.35 + (k % 8) * .1)
        if local in (0, 8): add(mix, inst('bell', notes[0] + 24, 1, cyc), at, .06, .35)
    for cyc in range(3):
        base = cyc * 16
        motif(mix, beat, 65 + 12, (base + 4) * 4 * beat, 'celesta', .2, .25)      # F5 tonic: C6 F6 E6 D6 C6 A5
        motif(mix, beat, 65 + 12, (base + 12) * 4 * beat, 'celesta', .17, .3)
        if cyc >= 1:
            for b, bt, n, d in melody:
                if cyc == 2 and b < 8: continue
                add(mix, inst('flute', n, d * beat * .97, b), (base + b) * 4 * beat + bt * beat, .17, -.15)
        if cyc == 2:
            for b, bt, n, d in melody[:17]: add(mix, inst('strings', n - 12, d * beat, b), (base + b) * 4 * beat + bt * beat, .035, .2)
    return finish(mix, .07, 4.4, .9, .2), {'bpm': bpm, 'bars': bars, 'seconds': round(bars * 4 * beat, 2), 'key': 'F major',
        'layers': ['harp arpeggios', 'celesta (Starlight motif)', 'flute melody', 'bowed strings', 'warm pads', 'bells', 'circular hall reverb']}


def caldera_signal():
    bpm, bars = 88, 48; beat = 60 / bpm; dur = bars * 4 * beat; mix = np.zeros((round(dur * SR), 2), np.float32); n = len(mix)
    chords = [(38, [50, 53, 57, 64]), (34, [50, 53, 58, 62]), (43, [50, 55, 58, 62]), (45, [52, 57, 61, 64]),
              (38, [50, 53, 57, 64]), (41, [53, 57, 60, 65]), (48, [52, 55, 60, 64]), (45, [52, 57, 62, 64])]
    # Bed: D drone (integer cycles over the loop) and periodic magma rumble.
    t = np.arange(n, dtype=np.float32) / SR; fd = round(hz(26) * dur) / dur
    rumble = band(n, 25, 140) * (.75 + .25 * np.sin(2 * np.pi * 3 * t / dur))
    for c in range(2): mix[:, c] += .03 * np.sin(2 * np.pi * fd * t + c * .2) + .014 * np.sin(2 * np.pi * fd * 2 * t) + .02 * rumble
    for bar in range(0, bars, 2):
        cyc, local = bar // 16, bar % 16; bass, notes = chords[local // 2]; at = bar * 4 * beat; brk = cyc == 2 and local < 8
        for i, nn in enumerate(notes): add(mix, inst('choir', nn - 12 if i < 2 else nn, 8 * beat, i + .5), at, .1 if not brk else .07, -.6 + i * .4)
        add(mix, inst('pad', bass + 12, 8 * beat, .2), at, .08, 0)
        if cyc >= 1 and not brk:
            for i, nn in enumerate(notes[:3]): add(mix, inst('lowstrings', nn - 12, 7.8 * beat, i), at, .05, -.4 + i * .4)
        for lb in range(2):
            b0 = at + lb * 4 * beat
            if cyc == 0 and local + lb >= 4: add(mix, drum(.8, 41, True), b0, .2, 0)
            if cyc == 1:
                for p, g in ((0, .26), (1.5, .14), (2, .2), (3.5, .12)): add(mix, drum(.7, 41 if p in (0, 2) else 46, p == 0), b0 + p * beat, g, .05 if p else 0)
                for s in range(8): add(mix, inst('lowstrings', notes[[0, 2, 1, 2, 0, 3, 1, 2][s]] - 12, .45 * beat, s * .4), b0 + s * .5 * beat, .045, -.35 if s % 2 else .35)
                for p in (0, 1.5, 2, 3.5): add(mix, inst('bass', bass, .35 * beat), b0 + p * beat, .12, 0)
            if cyc == 2 and not brk:
                add(mix, drum(.9, 41, True), b0, .16 * (1 - (local - 8) / 10), 0)
                add(mix, inst('bass', bass, 1.5 * beat), b0, .09, 0)
        if local in (0, 8) and not brk: add(mix, inst('bell', notes[0] + 24, 1.2, cyc), at, .045, -.3)
    # Starlight motif: distant bells, then the horn (minor), then, in the quiet break, the celesta in its tutorial (major) form.
    for b in (8, 12): motif(mix, beat, 62, b * 4 * beat, 'bell', .12, .3, MOTIF_MINOR)
    for b in (16, 20, 24): motif(mix, beat, 50, b * 4 * beat, 'horn', .22, -.1, MOTIF_MINOR)
    motif(mix, beat, 62, 28 * 4 * beat, 'horn', .2, -.1, MOTIF_MINOR)
    motif(mix, beat, 74, 34 * 4 * beat, 'celesta', .16, .25, MOTIF)
    motif(mix, beat, 74, 38 * 4 * beat, 'celesta', .13, .3, MOTIF_MINOR)
    for b in (42, 46): motif(mix, beat, 62, b * 4 * beat, 'bell', .1, .3, MOTIF_MINOR)
    # The signal: a high, slightly detuned three-pulse call (bars 14, 32-39), ring-modulated, very quiet.
    def ping(f, d=.22):
        s = tt(d + .6); return np.sin(2 * np.pi * f * s) * np.sin(2 * np.pi * (f * 1.006) * s + .3) * np.exp(-s * 6) * np.minimum(1, s / .004)
    for b in (14, 32, 34, 36, 38):
        for k, f in enumerate((1568, 1568, 2093)): add(mix, ping(f), (b * 4 + 2) * beat + k * .2, .05, .6 if k % 2 else -.6)
    # Lava crackles throughout (small, sparse, circular).
    for k in range(140):
        s = tt(.05); c = smooth_noise(len(s), 2) * np.exp(-s * 160); add(mix, c, RNG.uniform(0, dur), RNG.uniform(.01, .03), RNG.uniform(-.8, .8))
    return finish(mix, .075, 3.4, .7, .19), {'bpm': bpm, 'bars': bars, 'seconds': round(dur, 2), 'key': 'D minor (harmonic)',
        'layers': ['D drone', 'magma rumble bed', 'wordless choir', 'low bowed strings + ostinato', 'taiko-like low drums', 'horn (Starlight motif, minor)',
                   'celesta (motif, tutorial major form)', 'distant bells', 'signal pings', 'lava crackles', 'circular hall reverb']}


# ---------------------------------------------------------------- story SFX (mono)
def sfx(name):
    if name == 'shield_activate':   # rising shimmer into a soft major chord of glass
        t = tt(1.5); f = 220 + 660 * np.clip(t / .8, 0, 1) ** 1.6; x = .5 * np.sin(2 * np.pi * np.cumsum(f) / SR) * env(t, .8, .3, .4)
        for k, nn in enumerate((74, 78, 81, 86)): s = np.maximum(t - .55 - k * .06, 0); x += (t > .55 + k * .06) * np.sin(2 * np.pi * hz(nn) * s) * np.exp(-s * 2.6) * .35
        return x + .12 * band(len(t), 3000, 9000) * env(t, .9, .5, .3)
    if name == 'shield_impact':     # dull thump on the dome, a glassy ring and a few sparks
        t = tt(.7); x = .9 * np.sin(2 * np.pi * (70 * t + 60 * (1 - np.exp(-t * 30)) / 30)) * np.exp(-t * 14)
        x += .35 * (np.sin(2 * np.pi * 1320 * t) + .6 * np.sin(2 * np.pi * 1980 * t)) * np.exp(-t * 7)
        return x + .3 * band(len(t), 2500, 8000) * np.exp(-t * 30)
    if name == 'signal_corruption':  # a clean tone that breaks into stuttering, bit-crushed glitches
        t = tt(2.0); f = 880 * (1 + .02 * np.sin(2 * np.pi * 7 * t)); x = np.sin(2 * np.pi * np.cumsum(f) / SR)
        gate = (np.sin(2 * np.pi * (6 + 14 * t) * t) > -.2).astype(np.float32); crush = np.round(x * (8 - 6 * np.clip(t / 1.6, 0, 1))) / 8
        return (x * (1 - np.clip(t / 1.2, 0, 1)) + crush * np.clip(t / 1.2, 0, 1) * gate) * env(t, 1.6, .02, .3) * .6 + .15 * band(len(t), 1500, 7000) * gate * np.clip(t / 1.2, 0, 1)
    if name == 'signal_transmission':  # distorted radio carrier with a voice-like formant warble under static
        t = tt(2.6); f0 = 140 + 25 * np.sin(2 * np.pi * 1.3 * t); ph = 2 * np.pi * np.cumsum(f0) / SR; v = np.zeros(len(t))
        for h in range(1, 30):
            fr = f0 * h; w = sum(a * np.exp(-.5 * ((fr - c) / 120) ** 2) for c, a in ((700 + 200 * np.sin(2 * np.pi * 2.1 * t), 1), (1200, .5), (2500, .2)))
            v += w * np.sin(h * ph)
        v = np.tanh(v * 2.2) * (np.sin(2 * np.pi * 3.2 * t) > -.6); static = band(len(t), 800, 6000)
        return (v * .5 + .35 * static * (.5 + .5 * np.sin(2 * np.pi * 9 * t))) * env(t, 2.2, .05, .3)
    if name == 'core_instability':  # throbbing low core, the pulse accelerates and climbs
        t = tt(2.2); rate = 3 + 9 * (t / 2.2) ** 2; puls = .5 + .5 * np.sin(2 * np.pi * np.cumsum(rate) / SR)
        f = 55 * (1 + .5 * (t / 2.2) ** 2); x = (np.sin(2 * np.pi * np.cumsum(f) / SR) + .4 * np.sin(2 * np.pi * np.cumsum(f * 2.02) / SR)) * puls
        return x * env(t, 2.0, .1, .2) + .1 * band(len(t), 200, 2000) * puls * (t / 2.2)
    if name == 'core_rupture':      # short reverse swell, crack, deep boom, shattered crystal
        t = tt(2.2); sw = np.clip(t / .35, 0, 1) ** 3 * (t < .35); x = .5 * band(len(t), 300, 5000) * sw
        s = np.maximum(t - .35, 0); on = t >= .35
        x += on * (1.0 * np.sin(2 * np.pi * (38 * s + 70 * (1 - np.exp(-s * 18)) / 18)) * np.exp(-s * 3.2) + .7 * band(len(t), 1500, 9000) * np.exp(-s * 18))
        for k in range(18):
            d = .4 + RNG.uniform(0, .9); f0 = RNG.uniform(1800, 5200); s2 = np.maximum(t - d, 0); x += (t > d) * np.sin(2 * np.pi * f0 * s2) * np.exp(-s2 * RNG.uniform(14, 30)) * RNG.uniform(.08, .2)
        return x
    if name == 'energy_dissipate':  # soft descending shimmer that thins into air
        t = tt(2.6); x = np.zeros(len(t))
        for k, nn in enumerate((86, 81, 78, 74, 69)): s = np.maximum(t - k * .22, 0); x += (t > k * .22) * np.sin(2 * np.pi * hz(nn) * s) * np.exp(-s * 2.2) * .3
        return x + .2 * band(len(t), 4000, 10000) * np.exp(-t * 1.6) * np.minimum(1, t / .2)
    if name == 'caldera_ambience':  # 16 s seamless: magma rumble and bubbles + the relay's low hum with slow beating
        d = 16.0; n = round(d * SR); t = np.arange(n) / SR; x = .55 * band(n, 25, 160) * (.8 + .2 * np.sin(2 * np.pi * 2 * t / d))
        hum = round(55 * d) / d; x += .16 * np.sin(2 * np.pi * hum * t) * (.7 + .3 * np.sin(2 * np.pi * 4 * t / d)) + .06 * np.sin(2 * np.pi * (hum * 2 + 1 / d) * t)
        mono = np.zeros((n, 2), np.float32)
        for k in range(22):
            s = tt(.12); f0 = RNG.uniform(90, 220); b = np.sin(2 * np.pi * f0 * (1 + 1.5 * s) * s) * np.exp(-s * 30); add(mono, b, RNG.uniform(0, d), RNG.uniform(.1, .25))
        for k in range(30):
            s = tt(.04); add(mono, smooth_noise(len(s), 2) * np.exp(-s * 200), RNG.uniform(0, d), RNG.uniform(.04, .1))
        return x + mono[:, 0] * 1.4
    # ---- Stage 1-3 The Broken Frequency (2026-12-09): the transmission station of Ashen Divide
    if name == 'machinery_activation':   # heavy relay clunk, a motor spinning up, a rising electrical whine
        t = tt(2.4); x = 1.0 * np.sin(2 * np.pi * (48 * t + 50 * (1 - np.exp(-t * 25)) / 25)) * np.exp(-t * 9) + .5 * band(len(t), 200, 2500) * np.exp(-t * 30)
        f = 40 + 160 * np.clip((t - .25) / 1.8, 0, 1) ** 1.4; spin = np.sin(2 * np.pi * np.cumsum(f) / SR) + .35 * np.sin(2 * np.pi * np.cumsum(f * 3.01) / SR)
        x += .55 * spin * env(t, 2.1, .3, .3) * (t > .25)
        whine = np.sin(2 * np.pi * np.cumsum(600 + 900 * np.clip((t - .5) / 1.6, 0, 1)) / SR) * env(t, 2.2, .8, .4) * (t > .5)
        return x + .18 * whine + .08 * band(len(t), 3000, 8000) * env(t, 2.2, .5, .5)
    if name == 'antenna_rotation':      # an old bearing grinding through a few degrees, metal groan and a seat clank
        t = tt(2.0); grind = band(len(t), 300, 2200) * (.6 + .4 * np.sin(2 * np.pi * 11 * t)) * env(t, 1.5, .15, .3)
        groan = np.sin(2 * np.pi * np.cumsum(90 + 30 * np.sin(2 * np.pi * .9 * t)) / SR) * env(t, 1.6, .2, .4)
        s = np.maximum(t - 1.55, 0); clank = (t > 1.55) * (np.sin(2 * np.pi * 520 * s) + .6 * np.sin(2 * np.pi * 1310 * s)) * np.exp(-s * 18)
        return .5 * grind + .45 * groan + .5 * clank
    if name == 'electrical_interference':  # buzzing mains hum chopped by crackles and dropouts
        t = tt(2.2); hum = sum(np.sin(2 * np.pi * 60 * k * t) / k for k in (1, 2, 3, 5)) * .4
        crack = band(len(t), 1500, 9000) * (np.sin(2 * np.pi * (5 + 30 * t) * t) > .3)
        gate = (smooth_noise(len(t), 400) > -.4).astype(np.float32)
        return (hum * gate + .5 * crack) * env(t, 2.0, .05, .3)
    if name == 'energy_pulse':          # one deep resonant throb that sinks away, as if travelling down into rock
        t = tt(2.4); f = 70 * np.exp(-t * .6); x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.6) * np.minimum(1, t / .05)
        x += .35 * np.sin(2 * np.pi * np.cumsum(f * 2.5) / SR) * np.exp(-t * 3.0) * np.minimum(1, t / .05)
        return x + .1 * band(len(t), 60, 400) * np.exp(-t * 1.2)
    if name == 'station_shutdown':      # power-down: a falling whine, relays dropping out, the hum dying
        t = tt(3.0); f = 900 * np.exp(-t * 1.4) + 40; x = .4 * np.sin(2 * np.pi * np.cumsum(f) / SR) * env(t, 2.6, .02, .4)
        x += .5 * np.sin(2 * np.pi * 55 * t) * np.clip(1 - t / 2.6, 0, 1) ** 2
        for d in (.35, .9, 1.6):
            s = np.maximum(t - d, 0); x += (t > d) * .45 * np.sin(2 * np.pi * (60 * s + 30 * (1 - np.exp(-s * 30)) / 30)) * np.exp(-s * 14)
        return x
    if name == 'scanner_detection':     # Astra's scanner: two soft pings and a short rising data chirp
        t = tt(1.2); x = np.zeros(len(t))
        for d, nn in ((0, 88), (.22, 93)):
            s = np.maximum(t - d, 0); x += (t > d) * np.sin(2 * np.pi * hz(nn) * s) * np.exp(-s * 9) * .5
        s = np.maximum(t - .48, 0); chirp = np.sin(2 * np.pi * np.cumsum(1200 + 2600 * np.clip(s / .3, 0, 1)) / SR) * (t > .48) * (s < .32) * (((s * 40) % 1) < .6)
        return x + .25 * chirp
    if name == 'canyon_ambience':       # 16 s seamless: deep canyon wind, distant magma, a weak electrical hum with dropouts
        d = 16.0; n = round(d * SR); t = np.arange(n) / SR
        x = .5 * band(n, 30, 260) * (.75 + .25 * np.sin(2 * np.pi * 3 * t / d)) + .18 * band(n, 300, 1400) * (.5 + .5 * np.sin(2 * np.pi * 2 * t / d + 1.3)) ** 2
        hum = round(60 * d) / d; x += .07 * np.sin(2 * np.pi * hum * t) * (.6 + .4 * np.sin(2 * np.pi * 5 * t / d))
        mono = np.zeros((n, 2), np.float32)
        for k in range(16):
            s = tt(.1); f0 = RNG.uniform(80, 180); b = np.sin(2 * np.pi * f0 * (1 + 1.2 * s) * s) * np.exp(-s * 28); add(mono, b, RNG.uniform(0, d), RNG.uniform(.08, .2))
        for k in range(10):
            s = tt(.03); add(mono, smooth_noise(len(s), 2) * np.exp(-s * 160), RNG.uniform(0, d), RNG.uniform(.03, .07))
        return x + mono[:, 0] * 1.3
    raise ValueError(name)


SFX = ['shield_activate', 'shield_impact', 'signal_corruption', 'signal_transmission', 'core_instability', 'core_rupture', 'energy_dissipate', 'caldera_ambience',
       'machinery_activation', 'antenna_rotation', 'electrical_interference', 'energy_pulse', 'station_shutdown', 'scanner_detection', 'canyon_ambience']
GAIN = {'caldera_ambience': .5, 'canyon_ambience': .5}
LOOPS = ('caldera_ambience', 'canyon_ambience')


async def main(only=None):
    """only: render just these SFX names (no music); the manifest keeps every other entry as it was."""
    out = []
    async with codec.Codec() as c:
        for key, file, fn in [] if only else (('WarmBeginning', 'a_warm_beginning.ogg', warm_beginning), ('CalderaSignal', 'the_caldera_signal.ogg', caldera_signal)):
            print('COMPOSING', key, flush=True); pcm, score = fn(); data, m = await c.encode(pcm, 112000)
            assert m['peak'] < .8 and m['rms'] > .025 and m['edgeRMS'] > .01 and m['loopJump'] < .05, m
            target = ROOT / 'assets/audio/music' / file; target.write_bytes(data)
            out.append({'id': key, 'file': target.relative_to(ROOT).as_posix(), 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'score': score, 'decoded': m}); print(key, len(data), m, flush=True)
        folder = ROOT / 'assets/audio/story'; folder.mkdir(parents=True, exist_ok=True)
        for name in (only or SFX):
            x = np.asarray(sfx(name), np.float64); x -= x.mean(); x = x / (np.abs(x).max() + 1e-9) * GAIN.get(name, .7)
            if name not in LOOPS: x[-300:] *= np.linspace(1, 0, 300); x[:48] *= np.linspace(0, 1, 48)
            data, m = await c.encode(x.astype(np.float32), 64000); target = folder / f'{name}.ogg'; target.write_bytes(data)
            assert m['peak'] < .8 and m['rms'] > .01, (name, m)
            out.append({'id': name, 'file': target.relative_to(ROOT).as_posix(), 'bytes': len(data), 'decoded': m}); print('SFX', name, len(data), flush=True)
    (ROOT / 'ArtSource/Audio').mkdir(parents=True, exist_ok=True); path = ROOT / 'ArtSource/Audio/story-audio-manifest.json'
    if only and path.is_file():   # keep the entries that were not re-rendered
        keep = [a for a in json.loads(path.read_text(encoding='utf-8'))['assets'] if a['id'] not in only]; out = keep + out
    path.write_text(json.dumps({'method': 'Original note-level score, numpy additive/modal synthesis, circular convolution reverb, local Chromium WebCodecs Opus (112k stereo music, 64k mono SFX); no samples or downloads', 'sampleRate': SR, 'assets': out}, indent=2), encoding='utf-8')


if __name__ == '__main__':
    import sys
    picked = [a.split('=', 1)[1].split(',') for a in sys.argv[1:] if a.startswith('--sfx=')]
    asyncio.run(main(picked[0] if picked else None))
