"""Compose and register the JOKER, THE FINAL CONDUCTOR cues (Chapter 5 final boss) as 16-bit WAV, then add them to
AudioConfig.SFX and the project resources (idempotent, in place; no intermediate files, no backups).

Original synthesis only (no samples): dark orchestral minor chords from detuned saw voices through a low-pass, mysterious card
shuffles from short filtered noise bursts, deep celestial resonance, metallic magical impacts, and one short colour motif for
each Archon (Jack crimson brass, Queen tide shimmer, King root crack, Ace frost ping) used for the card transitions.
No circus music, no comic sounds. The inherited abilities keep their own cues (Jack*, Queen*, King*, Ace*).
    python tools/compose-joker-audio.py
"""
import hashlib, io, json, uuid, wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SR = 48000
# id, file, duration, gain, group, cooldown
CUES = [('JokerAppear', 'assets/audio/gameplay/joker_appear.wav', 4.6, .85, 'high', 3.0),
        ('JokerFloat', 'assets/audio/gameplay/joker_float.wav', .9, .16, 'low', .8),
        ('JokerCardShuffle', 'assets/audio/gameplay/joker_card_shuffle.wav', .7, .3, 'medium', .5),
        ('JokerCardSelect', 'assets/audio/gameplay/joker_card_select.wav', .6, .45, 'high', .3),
        ('JokerCardReveal', 'assets/audio/gameplay/joker_card_reveal.wav', .8, .5, 'high', .3),
        ('JokerCharge', 'assets/audio/gameplay/joker_charge.wav', 1.5, .5, 'medium', .8),
        ('JokerCast', 'assets/audio/gameplay/joker_cast.wav', .8, .5, 'medium', .3),
        ('JokerToJack', 'assets/audio/gameplay/joker_to_jack.wav', .9, .45, 'medium', .3),
        ('JokerToQueen', 'assets/audio/gameplay/joker_to_queen.wav', .9, .45, 'medium', .3),
        ('JokerToKing', 'assets/audio/gameplay/joker_to_king.wav', .9, .45, 'medium', .3),
        ('JokerToAce', 'assets/audio/gameplay/joker_to_ace.wav', .9, .45, 'medium', .3),
        ('JokerPhase', 'assets/audio/gameplay/joker_phase.wav', 2.2, .75, 'high', 2.0),
        ('JokerFinalAct', 'assets/audio/gameplay/joker_final_act.wav', 2.6, .85, 'high', 2.0),
        ('JokerHit', 'assets/audio/gameplay/joker_hit.wav', .3, .26, 'low', .32),
        ('JokerDeath', 'assets/audio/gameplay/joker_death.wav', 3.6, .9, 'high', 3.0)]



def compose(name, duration):
    t = np.arange(round(SR * duration)) / SR; x = np.zeros(len(t)); rng = np.random.default_rng(sum(map(ord, name)))

    def lowpass(sig, hz):
        k = max(1, int(SR / hz)); return np.convolve(sig, np.ones(k) / k, 'same')

    def env(at, attack, length, curve=1.0):
        u = t - at; e = np.where(u < 0, 0, np.minimum(1, u / max(attack, 1e-4)))
        return e * np.where(u < attack, 1, np.clip(1 - (u - attack) / max(length, 1e-4), 0, 1) ** curve)

    def drone(at, length, f0, f1, gain, voices=5, bright=900):
        """Dark brass swell: detuned saws gliding f0 -> f1, low-passed."""
        u = np.clip((t - at) / length, 0, 1); f = f0 * (f1 / f0) ** u; ph = np.cumsum(f) / SR; sig = np.zeros(len(t))
        for v in range(voices):
            d = 1 + (v - voices / 2) * .006; sig += 2 * ((ph * d + v * .13) % 1) - 1
        x[:] += gain * lowpass(sig / voices, bright) * np.sin(np.pi * u) ** 1.2 * ((t >= at) & (t <= at + length))

    def steel(at, freq, decay, gain):
        u = np.maximum(0, t - at); on = (t >= at) * np.minimum(1, u / .002)
        for ratio, g, d in ((1, 1, 1), (2.41, .5, .6), (3.87, .3, .4), (6.2, .14, .22)):
            x[:] += gain * g * np.sin(2 * np.pi * freq * ratio * u) * np.exp(-u / (decay * d)) * on

    def air(at, length, lo, hi, gain, curve=1.5):
        n = rng.standard_normal(len(t)); n = lowpass(n, hi) - lowpass(n, lo)
        u = (t - at) / length; e = np.where((u >= 0) & (u <= 1), np.sin(np.pi * np.clip(u, 0, 1)) ** curve, 0); x[:] += gain * n * e

    def shimmer(at, length, base, gain, n=7):
        for k in range(n):
            f = base * (1 + k * .37 + rng.uniform(-.02, .02)); s = at + rng.uniform(0, length * .5)
            u = np.maximum(0, t - s); x[:] += gain / n * np.sin(2 * np.pi * f * u) * np.exp(-u / (length * .5)) * (t >= s) * np.minimum(1, u / .01)

    def thud(at, freq, decay, gain):
        u = np.maximum(0, t - at); x[:] += gain * np.sin(2 * np.pi * freq * u * (1 - .3 * np.minimum(1, u / decay))) * np.exp(-u / decay) * (t >= at)

    def tremolo(rate, depth):   # slow underwater pressure swell
        x[:] *= 1 - depth * (.5 + .5 * np.sin(2 * np.pi * rate * t))

    def creak(at, length, f0, f1, gain, rate=38):
        """Ancient wood under strain: a pulsed, gliding resonant buzz (stick-slip), low-passed."""
        u = np.clip((t - at) / length, 0, 1); f = f0 * (f1 / f0) ** u; ph = np.cumsum(f) / SR
        pulse = (np.sin(2 * np.pi * np.cumsum(rate * (1 + .3 * rng.standard_normal(len(t)) * .05)) / SR) > .6).astype(float)
        sig = (2 * (ph % 1) - 1) * lowpass(pulse, 400)
        x[:] += gain * lowpass(sig, 1600) * np.sin(np.pi * u) * ((t >= at) & (t <= at + length))

    def rumble(at, length, gain):
        n = lowpass(rng.standard_normal(len(t)), 120); u = (t - at) / length
        x[:] += gain * n * np.where((u >= 0) & (u <= 1), np.sin(np.pi * np.clip(u, 0, 1)) ** .8, 0) * 6

    def crackle(at, length, density, lo, hi, gain):
        """Ice under strain: a scatter of sharp, bright clicks (each a tiny resonant ping)."""
        for k in range(int(length * density)):
            steel(at + rng.uniform(0, length), rng.uniform(lo, hi), rng.uniform(.006, .02), gain * rng.uniform(.4, 1))

    def wind(at, length, gain, lo=200, hi=2200):
        air(at, length, lo, hi, gain, 1.2); u = np.clip((t - at) / length, 0, 1)
        x[:] *= 1 + .25 * np.sin(2 * np.pi * (1.3 + .7 * u) * t) * ((t >= at) & (t <= at + length))

    def cards(at, length, gain, n=10):
        """Mysterious card shuffling: quick, papery riffles with a faint metallic edge."""
        for k in range(n):
            s = at + length * k / n + rng.uniform(0, length / n * .5); air(s, .05, 1800, 9000, gain * rng.uniform(.6, 1), .5)
            steel(s, rng.uniform(3200, 5200), .008, gain * .2)

    def chord(at, length, root, gain, steps=(0, 3, 7, 10), bright=1200):
        """A dark minor-seventh resonance: detuned saw voices per chord tone, low-passed."""
        for st in steps: drone(at, length, root * 2 ** (st / 12), root * 2 ** (st / 12) * 1.003, gain / len(steps), 4, bright)

    def archon(kind, at, gain):
        """Each Archon's colour as sound: Jack a crimson brass portal, Queen a tide shimmer, King a root crack, Ace a frost ping."""
        if kind == 'Jack': drone(at, .7, 73.4, 98, gain, 5, 1400); thud(at + .05, 60, .25, gain * .6); air(at, .6, 200, 2500, gain * .4, 1)
        elif kind == 'Queen': shimmer(at, .8, 880, gain * .8, 6); air(at, .7, 400, 3000, gain * .5, 1.2); drone(at, .7, 110, 130.8, gain * .4, 3, 900)
        elif kind == 'King': creak(at, .45, 120, 180, gain * .6, 34); thud(at, 48, .3, gain * .8); rumble(at, .6, gain * .4)
        else: crackle(at, .5, 60, 2000, 5500, gain * .5); shimmer(at + .05, .6, 1319, gain * .6, 5); wind(at, .7, gain * .4, 300, 3000)

    if name == 'JokerAppear':      # the field falls silent, energy is drawn in, four cards ring out, a portal tears open, he speaks in chords
        air(0, 1.2, 100, 1200, .35, 1.6); drone(0, 1.4, 27.5, 36.7, .5, 6, 400)
        for k, kind in enumerate(('Jack', 'Queen', 'King', 'Ace')): archon(kind, .5 + .32 * k, .35); steel(.5 + .32 * k, 1568 * (1 + .12 * k), .3, .12)
        cards(1.8, .6, .25, 8); rumble(2.0, 1.2, .5); chord(2.1, 2.3, 41.2, 1.0, bright=700); shimmer(2.4, 1.6, 622, .3, 7)
        thud(3.55, 36, .6, .9); air(3.55, .9, 200, 6000, .55, .6); chord(3.55, 1.0, 55, .5, (0, 7, 12), 1500)
    elif name == 'JokerFloat':     # a soft celestial hover: a low swell of air and a faint glassy tone
        air(0, .9, 120, 900, .3, 1.5); drone(0, .9, 55, 58, .15, 3, 300); shimmer(.2, .6, 740, .05, 3)
    elif name == 'JokerCardShuffle':  # the orbiting cards riffle
        cards(0, .6, .4, 12)
    elif name == 'JokerCardSelect':   # a card is drawn from the orbit: a flick, a rising metallic shimmer
        air(0, .2, 1500, 9000, .45, .8); steel(.02, 2637, .15, .18); shimmer(.08, .5, 1175, .25, 5); drone(.05, .5, 110, 165, .2, 3, 1500)
    elif name == 'JokerCardReveal':   # the card turns: a bright arcane chime over a dark pulse
        thud(0, 70, .2, .4); shimmer(0, .75, 932, .35, 7); steel(0, 1865, .4, .15); air(0, .4, 800, 6000, .2, 1)
    elif name == 'JokerCharge':       # purple energy gathers in the scepter: a swelling dark chord with a pulse
        chord(0, 1.45, 55, .7, bright=900); tremolo(6.0, .3); shimmer(.6, .8, 1245, .15, 5)
    elif name == 'JokerCast':         # the conductor's downbeat: a metallic magical impact
        thud(0, 52, .3, .8); steel(0, 740, .35, .25); air(0, .5, 300, 7000, .5, .7); shimmer(.02, .6, 1480, .2, 5)
    elif name.startswith('JokerTo'):  # purple turns into an Archon's colour: a short chord bridge into that power
        kind = name[7:]; drone(0, .5, 61.7, 82.4, .4, 4, 800); archon(kind, .25, .55)
    elif name == 'JokerPhase':        # Phase II: the mask fractures, a deep dissonant swell, glass cracking, a release
        rumble(0, 1.4, .45); chord(0, 1.9, 36.7, .9, (0, 1, 6, 10), 600); crackle(.6, 1.0, 40, 1500, 5000, .12); thud(1.7, 40, .5, .8); air(1.7, .5, 300, 7000, .5, .6)
    elif name == 'JokerFinalAct':     # Phase III: the chest erupts; all four Archon colours at once, then a towering purple chord
        rumble(0, 2.0, .55)
        for k, kind in enumerate(('Jack', 'Queen', 'King', 'Ace')): archon(kind, .1 + .18 * k, .3)
        chord(.8, 1.8, 27.5, 1.1, (0, 3, 6, 10, 12), 650); thud(.85, 34, .7, 1.0); shimmer(1.0, 1.4, 554, .3, 8); air(.85, 1.0, 200, 6000, .5, .7)
    elif name == 'JokerHit':          # a projectile on obsidian plate: a dark glassy knock
        steel(0, 700, .05, .45); thud(0, 110, .05, .35); shimmer(0, .15, 1661, .06, 3)
    else:                             # JokerDeath: the float fails, cards scatter, the four colours tear loose, the last chord collapses
        cards(0, .9, .35, 14); chord(.1, 2.4, 55, .9, (0, 3, 7, 10), 900); drone(.4, 2.8, 55, 27.5, .7, 6, 500)
        for k, kind in enumerate(('Jack', 'Queen', 'King', 'Ace')): archon(kind, .9 + .3 * k, .28)
        crackle(1.0, 1.6, 50, 1500, 6000, .14); thud(2.6, 32, .8, 1.0); air(2.6, 1.0, 200, 5000, .5, 1)
    x -= x.mean(); target = .06 if name in ('JokerFloat', 'JokerHit', 'JokerCardShuffle') else .1
    x *= target / max(.001, np.sqrt(np.mean(x * x))); x = .45 * np.tanh(x / .45)
    fade = round(.01 * SR); x[:fade] *= np.linspace(0, 1, fade); x[-fade:] *= np.linspace(1, 0, fade)
    return x.astype(np.float32)


def encode(pcm):
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(pcm, -1, 1) * 32767).astype('<i2').tobytes())
    return buf.getvalue(), {'rms': round(float(np.sqrt(np.mean(pcm * pcm))), 4), 'peak': round(float(np.abs(pcm).max()), 4), 'duration': round(len(pcm) / SR, 4)}


def pack(name, value):
    v = {'name': name, 'persistentUuid': str(uuid.uuid4())}
    if isinstance(value, dict): return {**v, 'type': 'structure', 'children': [pack(k, x) for k, x in value.items()]}
    return {**v, 'type': 'boolean' if isinstance(value, bool) else 'number' if isinstance(value, (int, float)) else 'string', 'value': value}


def main():
    mpath = ROOT / 'assets/audio/manifest.json'; manifest = json.loads(mpath.read_text())
    for name, file, duration, *_ in CUES:
        data, metrics = encode(compose(name, duration))
        assert .02 < metrics['rms'] < .2 and metrics['peak'] < .7 and abs(metrics['duration'] - duration) < .001, (name, metrics)
        target = ROOT / file; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(data)
        entry = {'id': name, 'file': file, 'resourceName': file, 'kind': 'sfx', 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'decoded': metrics,
                 'method': 'Original synthesis (Joker, the Final Conductor): dark minor chords from detuned saw voices, card riffles from filtered noise bursts, metallic arcane impacts and the four Archon colour motifs; no samples or downloads'}
        manifest['assets'] = [a for a in manifest['assets'] if a['id'] != name] + [entry]
        print(name, json.dumps(metrics), flush=True)
    manifest['totalBytes'] = sum(a['bytes'] for a in manifest['assets']); mpath.write_text(json.dumps(manifest, indent=2) + '\n')
    sp = ROOT / 'layouts/game-scene.json'; scene = json.loads(sp.read_text(encoding='utf-8'))
    audio = next(v for v in scene['variables'] if v['name'] == 'AudioConfig'); sfx = next(v for v in audio['children'] if v['name'] == 'SFX')['children']
    for name, file, duration, gain, group, cooldown in CUES:
        sfx[:] = [v for v in sfx if v['name'] != name]
        sfx.append(pack(name, {'File': file, 'Duration': duration, 'Gain': gain, 'Group': group, 'Cooldown': cooldown, 'VaryPitch': False}))
    sp.write_text(json.dumps(scene, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    pp = ROOT / 'Tower Defense.json'; project = json.loads(pp.read_text(encoding='utf-8')); res = project['resources']['resources']
    for _, file, *_ in CUES:
        if not any(r['name'] == file for r in res):
            res.append({'file': file, 'kind': 'audio', 'metadata': '', 'name': file, 'preloadAsMusic': False, 'preloadAsSound': True, 'preloadInCache': False, 'userAdded': True})
    pp.write_text(json.dumps(project, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('Registered', len(CUES), 'Joker cues.')


if __name__ == '__main__':
    main()
