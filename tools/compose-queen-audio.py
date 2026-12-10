"""Compose and register the QUEEN, THE DROWNED SOVEREIGN cues (Chapter 2 boss) as 16-bit WAV, then add them to AudioConfig.SFX
and the project resources (idempotent, in place; no intermediate files, no backups).

Original synthesis only (no samples): cosmic-fantasy armour and summoning sounds - low brass-like drones built from detuned
saw partials through a moving low-pass, struck dark-steel partials, filtered noise for cloth, stone and portal air,
inharmonic crystal shimmer for the card-marked portal. Not cartoon: no boings, chirps or pitched-up voices.
    python tools/compose-queen-audio.py
"""
import hashlib, io, json, uuid, wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SR = 48000
# id, file, duration, gain, group, cooldown
CUES = [('QueenAppear', 'assets/audio/gameplay/queen_appear.wav', 3.0, .8, 'high', 2.0),
        ('QueenStep', 'assets/audio/gameplay/queen_glide.wav', .5, .16, 'low', .4),
        ('QueenScepter', 'assets/audio/gameplay/queen_scepter.wav', .7, .4, 'medium', .6),
        ('QueenCharge', 'assets/audio/gameplay/queen_charge.wav', 1.25, .55, 'medium', .9),
        ('QueenPulse', 'assets/audio/gameplay/queen_pulse.wav', 1.4, .65, 'medium', .8),
        ('QueenArmor', 'assets/audio/gameplay/queen_armor.wav', .8, .42, 'medium', .5),
        ('QueenArmorFade', 'assets/audio/gameplay/queen_armor_fade.wav', .45, .22, 'low', .25),
        ('QueenEmpower', 'assets/audio/gameplay/queen_empower.wav', 1.6, .6, 'high', 2.0),
        ('QueenHit', 'assets/audio/gameplay/queen_hit.wav', .34, .28, 'low', .32),
        ('QueenDeath', 'assets/audio/gameplay/queen_death.wav', 2.8, .85, 'high', 2.0)]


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

    if name == 'QueenAppear':     # deep water parts, a low resonant choir-like swell, crown chimes as she rises
        air(0, 1.6, 40, 900, .55, 1.1); drone(.1, 2.7, 49, 55, .8, 6, 500); drone(.6, 2.2, 73.4, 82.4, .4, 4, 800)
        tremolo(1.3, .25); shimmer(1.5, 1.4, 1046, .4, 8); shimmer(1.9, 1.0, 1568, .22, 5); thud(.2, 38, .6, .5)
    elif name == 'QueenStep':     # her gown gliding over wet stone: soft low swash
        air(0, .5, 60, 900, .5, 1.4); thud(.05, 55, .15, .25)
    elif name == 'QueenScepter':  # the scepter raised: one clear bell over a low hum
        shimmer(0, .6, 988, .45, 4); drone(0, .7, 98, 98, .25, 3, 600)
    elif name == 'QueenCharge':   # tide drawing in toward the orb: rising filtered drone, water air, chime ticks
        drone(0, 1.2, 62, 124, .7, 5, 1000); air(0, 1.2, 80, 1800, .4, 2.2); tremolo(4, .2)
        for k in range(5): shimmer(.2 + k * .18, .22, 1320 + k * 110, .1, 3)
    elif name == 'QueenPulse':    # the royal tide released: deep pressure wave, wash, resonant chord
        thud(0, 36, .55, .9); air(0, 1.1, 50, 1400, .6, .9); drone(.02, 1.3, 65.4, 61.7, .5, 5, 700); shimmer(.05, 1.0, 784, .35, 7)
    elif name == 'QueenArmor':    # shells of tide close around her troops: glassy chime and soft clasp
        shimmer(0, .7, 1175, .45, 6); steel(.04, 520, .08, .12); air(0, .3, 300, 3000, .2, 1)
    elif name == 'QueenArmorFade':  # a protection dissolves: falling soft chime
        shimmer(0, .4, 880, .3, 3); air(0, .35, 200, 2400, .2, 1.2)
    elif name == 'QueenEmpower':  # below half HP: a darker, heavier swell and a widening chord
        drone(0, 1.5, 41, 46, .85, 6, 500); drone(.2, 1.3, 61.7, 69.3, .45, 4, 900); tremolo(2.2, .3); shimmer(.6, .9, 1244, .3, 6); thud(.05, 34, .5, .6)
    elif name == 'QueenHit':      # projectile on abyssal plate: muted metallic knock with a water edge
        steel(0, 290, .08, .5); air(0, .12, 300, 3000, .25, 1)
    else:                         # QueenDeath: the crown cracks, the scepter falls, she sinks back into the tide
        steel(0, 180, .5, .4); shimmer(0, 1.0, 1397, .3, 6); thud(.05, 42, .5, .8); air(.1, 2.3, 40, 1000, .55, .9)
        drone(.2, 2.5, 82.4, 36.7, .6, 5, 500); steel(1.2, 240, .4, .25); tremolo(.9, .2)
    x -= x.mean(); target = .06 if name in ('QueenStep', 'QueenHit', 'QueenArmorFade') else .1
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
                 'method': 'Original synthesis (Queen, the Drowned Sovereign): deep underwater drones with slow pressure tremolo, filtered water noise, resonant bell and chime partials; no samples or downloads'}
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
    print('Registered', len(CUES), 'Queen cues.')


if __name__ == '__main__':
    main()
