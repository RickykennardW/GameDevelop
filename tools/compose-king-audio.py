"""Compose and register the KING, THE CONQUEROR cues (Chapter 3 boss) as 16-bit WAV, then add them to AudioConfig.SFX
and the project resources (idempotent, in place; no intermediate files, no backups).

Original synthesis only (no samples): cosmic-fantasy armour and summoning sounds - low brass-like drones built from detuned
saw partials through a moving low-pass, struck dark-steel partials, filtered noise for cloth, stone and portal air,
inharmonic crystal shimmer for the card-marked portal. Not cartoon: no boings, chirps or pitched-up voices.
    python tools/compose-king-audio.py
"""
import hashlib, io, json, uuid, wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SR = 48000
# id, file, duration, gain, group, cooldown
CUES = [('KingAppear', 'assets/audio/gameplay/king_appear.wav', 3.2, .8, 'high', 2.0),
        ('KingStep', 'assets/audio/gameplay/king_step.wav', .42, .2, 'low', .3),
        ('KingSwing', 'assets/audio/gameplay/king_swing.wav', .6, .38, 'medium', .4),
        ('KingSlam', 'assets/audio/gameplay/king_slam.wav', 1.0, .7, 'medium', .6),
        ('KingCharge', 'assets/audio/gameplay/king_charge.wav', 1.5, .55, 'medium', .9),
        ('KingCrack', 'assets/audio/gameplay/king_crack.wav', .8, .5, 'medium', .5),
        ('KingErupt', 'assets/audio/gameplay/king_erupt.wav', 1.1, .62, 'medium', .6),
        ('KingWrap', 'assets/audio/gameplay/king_wrap.wav', .7, .4, 'medium', .2),
        ('KingStun', 'assets/audio/gameplay/king_stun.wav', .6, .4, 'medium', .2),
        ('KingWithdraw', 'assets/audio/gameplay/king_withdraw.wav', .6, .3, 'low', .25),
        ('KingEmpower', 'assets/audio/gameplay/king_empower.wav', 1.6, .6, 'high', 2.0),
        ('KingHit', 'assets/audio/gameplay/king_hit.wav', .34, .28, 'low', .32),
        ('KingDeath', 'assets/audio/gameplay/king_death.wav', 3.0, .85, 'high', 2.0)]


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

    if name == 'KingAppear':      # the ground groans and shakes, roots tear through stone, a deep violet chord, the crown wakes
        rumble(0, 2.2, .7); creak(.2, 1.6, 55, 70, .35); air(.4, 1.0, 100, 2500, .45, 1.2); thud(.9, 40, .5, .7)
        drone(.8, 2.3, 43.6, 49, .8, 6, 500); drone(1.4, 1.7, 65.4, 73.4, .4, 4, 800); shimmer(2.2, .9, 932, .3, 6); thud(2.7, 52, .4, .6)
    elif name == 'KingStep':      # a heavy armoured stride on root-bound earth
        thud(0, 50, .12, .9); air(0, .14, 150, 2000, .3, 1); creak(.02, .3, 90, 80, .12)
    elif name == 'KingSwing':     # the greatclub moves through the air: heavy whoosh and a wooden groan
        air(0, .5, 120, 2600, .6, 1.3); creak(.05, .45, 70, 60, .25)
    elif name == 'KingSlam':      # the greatclub strikes the ground: deep impact, stone crack, debris
        thud(0, 38, .6, 1.0); steel(0, 120, .25, .25); air(0, .5, 80, 3500, .6, .7); rumble(.05, .9, .5)
    elif name == 'KingCharge':    # violet energy gathering: rising resonant drone, creaking roots, low pulses
        drone(0, 1.45, 49, 98, .7, 5, 900); creak(.1, 1.3, 60, 85, .3); tremolo(3.0, .2)
        for k in range(4): thud(.25 + k * .3, 46, .18, .3)
    elif name == 'KingCrack':     # ground cracking: dry splintering clicks over a rumble
        rumble(0, .8, .5)
        for k in range(9): steel(k * .07 + rng.uniform(0, .03), 900 + rng.uniform(-200, 300), .03, .12)
        air(0, .6, 600, 6000, .3, 1)
    elif name == 'KingErupt':     # roots burst out of stone: a wash of debris, wood strain, deep pulse
        air(0, .9, 70, 3000, .7, .8); creak(.05, .8, 75, 110, .4); thud(0, 44, .45, .7); rumble(.0, 1.0, .5)
    elif name == 'KingWrap':      # vines coil around a tower base: tightening wood and fibre
        creak(0, .65, 110, 150, .55, 55); air(0, .6, 300, 2800, .3, 1.3)
    elif name == 'KingStun':      # the bind takes hold: a low violet resonance and a muted chime
        drone(0, .6, 82.4, 82.4, .45, 4, 700); shimmer(0, .5, 622, .3, 4); thud(0, 60, .2, .3)
    elif name == 'KingWithdraw':  # roots release and sink back: soft falling creak and dust
        creak(0, .5, 120, 70, .35); air(0, .5, 120, 1800, .3, 1)
    elif name == 'KingEmpower':   # below half HP: the chest crystal flares, a heavier root groan and a darker chord
        drone(0, 1.5, 38.9, 43.6, .85, 6, 450); creak(.1, 1.2, 50, 65, .35); shimmer(.6, .9, 830, .3, 6); thud(.05, 34, .5, .6)
    elif name == 'KingHit':       # a projectile on bark-bound plate: muted knock with a wooden edge
        steel(0, 240, .07, .45); thud(0, 110, .06, .35); air(0, .1, 300, 3000, .2, 1)
    else:                         # KingDeath: the club falls, the roots die back with a long groan, the violet drains
        thud(0, 46, .5, .9); steel(0, 150, .5, .35); creak(.2, 2.0, 70, 38, .45); rumble(.1, 1.8, .55)
        drone(.3, 2.6, 73.4, 32.7, .6, 5, 450); thud(1.3, 40, .45, .7); shimmer(.4, 1.6, 740, .22, 6)
    x -= x.mean(); target = .06 if name in ('KingStep', 'KingHit', 'KingWithdraw') else .1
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
                 'method': 'Original synthesis (King, the Conqueror): low rumble, stick-slip wood creaks, filtered stone and debris noise, deep violet drones and muted chimes; no samples or downloads'}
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
    print('Registered', len(CUES), 'King cues.')


if __name__ == '__main__':
    main()
