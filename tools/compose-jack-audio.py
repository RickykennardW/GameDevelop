"""Compose and register the JACK, THE VANGUARD cues (Chapter 1 boss) as 16-bit WAV, then add them to AudioConfig.SFX
and the project resources (idempotent, in place; no intermediate files, no backups).

Original synthesis only (no samples): cosmic-fantasy armour and summoning sounds - low brass-like drones built from detuned
saw partials through a moving low-pass, struck dark-steel partials, filtered noise for cloth, stone and portal air,
inharmonic crystal shimmer for the card-marked portal. Not cartoon: no boings, chirps or pitched-up voices.
    python tools/compose-jack-audio.py
"""
import hashlib, io, json, uuid, wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SR = 48000
# id, file, duration, gain, group, cooldown
CUES = [('JackAppear', 'assets/audio/gameplay/jack_appear.wav', 2.6, .8, 'high', 2.0),
        ('JackStep', 'assets/audio/gameplay/jack_step.wav', .34, .22, 'low', .28),
        ('JackCharge', 'assets/audio/gameplay/jack_charge.wav', 1.35, .55, 'medium', .9),
        ('JackPortal', 'assets/audio/gameplay/jack_portal.wav', 1.6, .62, 'medium', .8),
        ('JackEmerge', 'assets/audio/gameplay/jack_emerge.wav', .62, .45, 'medium', .12),
        ('JackSummonDone', 'assets/audio/gameplay/jack_summon_done.wav', .9, .45, 'medium', .8),
        ('JackHit', 'assets/audio/gameplay/jack_hit.wav', .36, .3, 'low', .32),
        ('JackDeath', 'assets/audio/gameplay/jack_death.wav', 2.4, .85, 'high', 2.0)]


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

    if name == 'JackAppear':      # a rift tears open, a low crimson horn swells, armour settles
        air(0, 1.4, 60, 2400, .5); drone(.15, 2.2, 55, 49, .9, 6, 700); drone(.5, 1.9, 82.4, 73.4, .45, 4, 1100)
        shimmer(.3, 1.4, 880, .35); steel(1.55, 110, .5, .35); thud(1.55, 48, .35, .8)
    elif name == 'JackStep':      # heavy sabaton on basalt, a faint plate rattle
        thud(0, 62, .09, .9); air(0, .12, 200, 3000, .35, 1); steel(.03, 420, .05, .08)
    elif name == 'JackCharge':    # energy gathering at the raised glaive: rising filtered drone and crystal ticks
        drone(0, 1.3, 70, 140, .7, 5, 1400); air(0, 1.3, 400, 5000, .25, 2.5)
        for k in range(6): shimmer(.15 + k * .17, .25, 1200 + k * 160, .12, 3)
    elif name == 'JackPortal':    # card-marked portal opening: whoosh, inharmonic bell cluster, deep pulse
        air(0, .9, 80, 4000, .6, 1.2); shimmer(.05, 1.3, 620, .5, 9); thud(.08, 40, .5, .7); drone(.1, 1.4, 98, 92, .35, 4, 800)
    elif name == 'JackEmerge':    # a troop steps out: short burst and stone scrape
        air(0, .35, 150, 3500, .55, 1); thud(0, 75, .12, .6); steel(.05, 300, .12, .12)
    elif name == 'JackSummonDone':  # portal collapses: reversed-feel swell into a soft click and air fall
        air(0, .55, 90, 2000, .45, .6); shimmer(.0, .5, 520, .25, 5); thud(.5, 55, .2, .5)
    elif name == 'JackHit':       # projectile on obsidian plate
        steel(0, 330, .1, .55); air(0, .1, 600, 6000, .3, 1)
    else:                         # JackDeath: armour buckles, glaive falls, the crimson light drains away
        steel(0, 140, .6, .45); thud(0, 50, .4, .9); air(0, 1.0, 70, 1800, .5); drone(.1, 2.2, 110, 41, .6, 5, 600)
        steel(1.05, 210, .45, .35); thud(1.1, 44, .3, .6); shimmer(.3, 1.6, 700, .25, 7)
    x -= x.mean(); target = .06 if name in ('JackStep', 'JackHit') else .1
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
                 'method': 'Original synthesis (Jack, the Vanguard): detuned low brass drones, struck dark-steel partials, filtered noise air and stone, inharmonic crystal shimmer; no samples or downloads'}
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
    print('Registered', len(CUES), 'Jack cues.')


if __name__ == '__main__':
    main()
