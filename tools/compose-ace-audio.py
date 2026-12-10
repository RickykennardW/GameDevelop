"""Compose and register the ACE, THE FROST EXECUTIONER cues (Chapter 4 boss) as 16-bit WAV, then add them to AudioConfig.SFX
and the project resources (idempotent, in place; no intermediate files, no backups).

Original synthesis only (no samples): cosmic-fantasy armour and summoning sounds - low brass-like drones built from detuned
saw partials through a moving low-pass, struck dark-steel partials, filtered noise for cloth, stone and portal air,
inharmonic crystal shimmer for the card-marked portal. Not cartoon: no boings, chirps or pitched-up voices.
    python tools/compose-ace-audio.py
"""
import hashlib, io, json, uuid, wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SR = 48000
# id, file, duration, gain, group, cooldown
CUES = [('AceAppear', 'assets/audio/gameplay/ace_appear.wav', 3.4, .8, 'high', 2.0),
        ('AceStep', 'assets/audio/gameplay/ace_step.wav', .36, .2, 'low', .3),
        ('AceSwing', 'assets/audio/gameplay/ace_swing.wav', .55, .36, 'medium', .4),
        ('AceHailCharge', 'assets/audio/gameplay/ace_hail_charge.wav', 1.3, .5, 'medium', .9),
        ('AceHailStorm', 'assets/audio/gameplay/ace_hailstorm.wav', 1.6, .6, 'medium', .8),
        ('AceShards', 'assets/audio/gameplay/ace_shards.wav', 1.2, .45, 'medium', .6),
        ('AceSlow', 'assets/audio/gameplay/ace_slow.wav', .6, .35, 'medium', .2),
        ('AceRainCharge', 'assets/audio/gameplay/ace_rain_charge.wav', 2.0, .6, 'high', 1.2),
        ('AceRainImpact', 'assets/audio/gameplay/ace_rain_impact.wav', .9, .65, 'medium', .3),
        ('AceFreeze', 'assets/audio/gameplay/ace_freeze.wav', .9, .55, 'medium', .2),
        ('AceTap', 'assets/audio/gameplay/ace_tap.wav', .28, .5, 'high', .05),
        ('AceShatter', 'assets/audio/gameplay/ace_shatter.wav', 1.0, .65, 'high', .15),
        ('AceThaw', 'assets/audio/gameplay/ace_thaw.wav', .9, .35, 'low', .25),
        ('AceEmpower', 'assets/audio/gameplay/ace_empower.wav', 1.6, .6, 'high', 2.0),
        ('AceHit', 'assets/audio/gameplay/ace_hit.wav', .3, .28, 'low', .32),
        ('AceDeath', 'assets/audio/gameplay/ace_death.wav', 3.0, .85, 'high', 2.0)]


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

    if name == 'AceAppear':        # freezing wind rises, ice groans and grows, a glacial chord, the spire shatters, a cold boom
        wind(0, 3.0, .5); rumble(0, 1.8, .4); crackle(.3, 1.4, 30, 1800, 4200, .09); drone(.4, 2.6, 41.2, 55, .7, 6, 600)
        shimmer(1.0, 2.0, 1245, .25, 7); crackle(1.85, .3, 90, 2200, 6000, .2); air(1.85, .6, 400, 7000, .6, .6); thud(2.9, 42, .5, .7)
    elif name == 'AceStep':        # a measured armoured step on packed snow
        thud(0, 70, .08, .6); air(0, .16, 500, 4500, .35, 1); crackle(.0, .08, 60, 2500, 5000, .05)
    elif name == 'AceSwing':       # the glaive cuts the cold air: thin, fast whoosh with a crystalline ring
        air(0, .42, 300, 5200, .6, 1.4); shimmer(.08, .4, 1568, .2, 4)
    elif name == 'AceHailCharge':  # cold energy gathering: rising wind and a tight glacial drone, faint crackle
        wind(0, 1.3, .45, 300, 3000); drone(0, 1.25, 55, 110, .55, 5, 1100); crackle(.4, .9, 22, 2000, 4500, .07); tremolo(5.0, .2)
    elif name == 'AceHailStorm':   # the storm breaks: a gust and a rattling burst of hail
        wind(0, 1.5, .55, 250, 4000); crackle(.1, 1.3, 70, 1500, 5000, .14); thud(0, 55, .2, .4)
    elif name == 'AceShards':      # ice fragments falling and pattering on stone
        crackle(0, 1.1, 50, 2500, 6500, .16); air(0, 1.0, 1500, 8000, .25, 1)
    elif name == 'AceSlow':        # the debuff takes hold: a descending frosted chime and a soft hiss
        shimmer(0, .55, 988, .3, 4); air(0, .45, 2000, 8000, .25, 1.4); drone(0, .5, 110, 82.4, .25, 3, 900)
    elif name == 'AceRainCharge':  # Ice Rain gathers: a deep howling wind grows, glacial resonance swells, the sky creaks
        wind(0, 2.0, .65, 150, 2500); drone(0, 1.95, 36.7, 73.4, .8, 6, 700); creak(.3, 1.5, 200, 320, .2, 60); crackle(1.0, .9, 25, 1500, 4000, .08)
    elif name == 'AceRainImpact':  # large shards crash into the ground: a heavy crystalline crunch
        thud(0, 46, .3, .9); crackle(0, .25, 160, 1200, 5500, .25); air(0, .6, 300, 6000, .6, .7); shimmer(.05, .7, 784, .25, 5)
    elif name == 'AceFreeze':      # a tower is encased: ice grows and locks with a creak and a sealing ring
        creak(0, .55, 300, 520, .35, 70); crackle(.05, .5, 60, 2000, 5000, .12); steel(.5, 1320, .35, .25)
    elif name == 'AceTap':         # one break click: a short, dry ice crack
        steel(0, 2400, .02, .5); steel(0, 3600, .012, .35); thud(0, 160, .03, .35); air(0, .08, 2000, 9000, .4, 1)
    elif name == 'AceShatter':     # the shell bursts: a bright shatter, fragments, a released ring
        crackle(0, .3, 220, 1800, 7000, .3); air(0, .7, 600, 9000, .7, .6); thud(0, 90, .08, .5); shimmer(.02, .8, 1047, .3, 6)
    elif name == 'AceThaw':        # the ice gives up on its own: soft melting creak, dripping hiss
        creak(0, .7, 260, 160, .2, 40); air(0, .8, 800, 5000, .25, 1.2); crackle(.2, .6, 12, 1500, 3000, .05)
    elif name == 'AceEmpower':     # below half HP: a deeper glacial chord, the wind turns violent, the core flares
        drone(0, 1.5, 32.7, 41.2, .85, 6, 500); wind(0, 1.5, .55, 150, 3000); shimmer(.5, 1.0, 1397, .3, 6); thud(.05, 36, .5, .6)
    elif name == 'AceHit':         # a projectile on frosted plate: a cold metallic knock
        steel(0, 820, .06, .45); thud(0, 120, .05, .35); crackle(0, .05, 80, 3000, 6000, .06)
    else:                          # AceDeath: the glaive falls, the ice armour cracks apart, the cold drains away
        thud(0, 50, .5, .9); steel(0, 620, .6, .3); crackle(.2, 1.4, 60, 1500, 6000, .16); air(.2, 1.6, 300, 6000, .5, 1)
        drone(.3, 2.6, 61.7, 30.9, .6, 5, 450); shimmer(.5, 1.8, 932, .22, 6); thud(1.4, 40, .45, .7)
    x -= x.mean(); target = .06 if name in ('AceStep', 'AceHit', 'AceThaw', 'AceSlow') else .1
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
                 'method': 'Original synthesis (Ace, the Frost Executioner): filtered freezing wind, resonant ice crackle and shatter pings, glacial drones and cold chimes; no samples or downloads'}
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
    print('Registered', len(CUES), 'Ace cues.')


if __name__ == '__main__':
    main()
