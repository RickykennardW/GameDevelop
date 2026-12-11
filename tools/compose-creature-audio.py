"""Compose and register the Chapter 2-5 creature cues as 16-bit WAV (idempotent, in place; no samples, no backups).

Five cues per chapter, shared by that chapter's creatures: arrival, hit, death, elite cast, elite death. Each chapter has its own
material: Tidelands water and shell, Aethergrove wood and leaves, Frostvoid ice and wind, Celestial Nexus bells and choir glass.
Played by tools/creature-runtime.js (CreatureAppear_c2 ...) and tools/audio-runtime.js (deaths). Chapter 1 sounds are not touched.
    python tools/compose-creature-audio.py
"""
import hashlib, importlib.util, json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
_s = importlib.util.spec_from_file_location('jack_audio', ROOT / 'tools/compose-jack-audio.py'); jack = importlib.util.module_from_spec(_s); _s.loader.exec_module(jack)
SR = jack.SR
CHAPTERS = {'c2': 'tidelands', 'c3': 'aethergrove', 'c4': 'frostvoid', 'c5': 'nexus'}
# cue, file stem, duration, gain, group, cooldown, target rms
KINDS = [('Appear', 'appear', .7, .2, 'low', .45, .05), ('Hit', 'hit', .16, .16, 'low', .14, .05), ('Death', 'death', .6, .38, 'medium', .08, .08),
         ('Cast', 'cast', 1.1, .5, 'medium', .6, .09), ('EliteDeath', 'elite_death', 1.5, .62, 'high', .4, .1)]


def compose(chapter, kind, duration):
    t = np.arange(round(SR * duration)) / SR; x = np.zeros(len(t)); rng = np.random.default_rng(sum(map(ord, chapter + kind)))

    def low(sig, hz): k = max(1, int(SR / hz)); return np.convolve(sig, np.ones(k) / k, 'same')

    def air(at, length, lo, hi, gain, curve=1.5, peak=.5):
        n = rng.standard_normal(len(t)); n = low(n, hi) - low(n, lo); u = np.clip((t - at) / length, 0, 1)
        e = np.where(u < peak, u / peak, (1 - u) / (1 - peak)); x[:] += gain * n * np.clip(e, 0, 1) ** curve

    def ring(at, freq, decay, gain, partials):
        u = np.maximum(0, t - at); on = (t >= at) * np.minimum(1, u / .002)
        for r, g, d in partials: x[:] += gain * g * np.sin(2 * np.pi * freq * r * u) * np.exp(-u / (decay * d)) * on

    def glide(at, length, f0, f1, gain, curve=1.0):
        u = np.clip((t - at) / length, 0, 1); x[:] += gain * np.sin(2 * np.pi * np.cumsum(f0 * (f1 / f0) ** u) / SR) * np.sin(np.pi * u) ** curve

    def thud(at, freq, decay, gain):
        u = np.maximum(0, t - at); x[:] += gain * np.sin(2 * np.pi * freq * u * (1 - .3 * np.minimum(1, u / decay))) * np.exp(-u / decay) * (t >= at)

    bubble = lambda at, f, gain: glide(at, .07, f, f * 1.9, gain, .6)                     # rising chirp of a closing air pocket
    shell = ((1, 1, 1), (2.76, .5, .5), (5.4, .25, .3)); wood = ((1, 1, 1), (2.1, .6, .45), (3.6, .3, .25), (5.1, .15, .18))
    ice = ((1, 1, 1), (2.32, .7, .8), (4.25, .5, .55), (6.63, .35, .4)); bell = ((.5, .4, 1.4), (1, 1, 1), (1.19, .5, .9), (2, .6, .6), (2.74, .3, .5), (4.1, .2, .35))
    span = duration
    if chapter == 'c2':
        if kind == 'Appear': air(0, .65, 120, 1800, .5, 1.2); [bubble(.06 + k * .08, 260 + rng.uniform(0, 260), .3) for k in range(6)]
        elif kind == 'Hit': ring(0, 420, .04, .6, shell); air(0, .12, 300, 4000, .35, 1, .1)
        elif kind == 'Death': ring(0, 300, .07, .5, shell); air(.02, .55, 90, 1500, .8, 1.3, .2); [bubble(.14 + k * .06, 220 + k * 55, .28) for k in range(6)]; thud(0, 85, .12, .6)
        elif kind == 'Cast': glide(0, 1.05, 98, 196, .6); glide(0, 1.05, 147, 294, .3); air(0, 1.0, 80, 1400, .7, 1.2, .75); ring(.8, 523, .3, .25, bell)
        else: thud(0, 46, .4, 1); ring(.02, 170, .22, .6, shell); air(.05, 1.4, 70, 1600, .9, 1.4, .18); glide(.1, 1.2, 196, 65, .4); [bubble(.35 + k * .09, 180 + k * 40, .25) for k in range(10)]
    elif chapter == 'c3':
        creak = lambda at, n, f, gain: [ring(at + k * .028 + rng.uniform(0, .01), f * (1 + k * .05), .018, gain, wood) for k in range(n)]
        if kind == 'Appear': air(0, .6, 900, 7000, .3, 1.3); creak(.1, 8, 210, .3)
        elif kind == 'Hit': ring(0, 260, .03, .9, wood); air(0, .08, 700, 6000, .3, 1, .1)
        elif kind == 'Death': ring(0, 190, .05, .9, wood); creak(.05, 9, 240, .4); air(.1, .48, 800, 7000, .4, 1.4, .25); thud(0, 92, .1, .6)
        elif kind == 'Cast': creak(0, 16, 130, .28); glide(.05, 1.0, 110, 165, .5); glide(.05, 1.0, 165, 247, .25); air(.2, .85, 600, 6000, .3, 1.2, .7); ring(.8, 440, .25, .25, bell)
        else: thud(0, 42, .45, 1); ring(0, 95, .1, .9, wood); creak(.08, 22, 120, .4); ring(.75, 80, .12, .8, wood); thud(.76, 50, .25, .7); air(.5, .95, 700, 6500, .45, 1.4, .3)
    elif chapter == 'c4':
        crack = lambda at, gain: (air(at, .05, 1500, 12000, gain, 1, .05), ring(at, 1400 + rng.uniform(-250, 250), .03, gain * .4, ice))
        if kind == 'Appear': air(0, .7, 350, 3200, .45, 1.4); [ring(.1 + k * .09, 1500 + k * 170, .09, .14, ice) for k in range(5)]
        elif kind == 'Hit': ring(0, 1150, .03, .5, ice); crack(0, .8)
        elif kind == 'Death': crack(0, 1.2); crack(.05, .8); [ring(.06 + k * .045, 1000 + rng.uniform(0, 1300), .07, .22, ice) for k in range(9)]; thud(0, 100, .08, .5)
        elif kind == 'Cast': air(0, 1.05, 250, 2600, .6, 1.3, .7); glide(0, 1.0, 330, 392, .3); glide(0, 1.0, 494, 587, .18); [ring(.1 + k * .11, 880 + k * 120, .16, .16, ice) for k in range(7)]; crack(.78, .7)
        else: thud(0, 44, .4, 1); [crack(k * .07, 1.1 - k * .12) for k in range(6)]; [ring(.15 + k * .06, 700 + rng.uniform(0, 1500), .12, .2, ice) for k in range(16)]; air(.2, 1.25, 250, 2400, .5, 1.4, .25)
    else:
        if kind == 'Appear': ring(.0, 587, .22, .3, bell); ring(.1, 880, .2, .2, bell); glide(0, .65, 294, 440, .2)
        elif kind == 'Hit': ring(0, 740, .045, .7, bell); air(0, .06, 1200, 8000, .2, 1, .1)
        elif kind == 'Death': ring(0, 440, .16, .6, bell); ring(.07, 349, .18, .5, bell); ring(.15, 262, .2, .5, bell); air(.02, .5, 900, 7000, .25, 1.4, .2); thud(0, 88, .1, .5)
        elif kind == 'Cast':
            for f in (147, 220, 293.7, 349.2): glide(0, 1.08, f * .995, f, .24, .8); glide(0, 1.08, f * 1.005, f, .18, .8)
            ring(.78, 587, .3, .4, bell); ring(.8, 880, .25, .2, bell); air(.1, .9, 900, 6000, .15, 1.3, .75)
        else:
            thud(0, 41, .5, 1); ring(0, 147, .6, .7, bell); ring(.25, 220, .4, .4, bell); ring(.5, 175, .45, .45, bell); ring(.8, 131, .5, .5, bell)
            glide(.1, 1.35, 294, 110, .3); air(.05, 1.2, 700, 6000, .25, 1.5, .2)
    return x, span


def finish(x, target):
    x = x - x.mean(); x *= target / max(.001, np.sqrt(np.mean(x * x))); x = .45 * np.tanh(x / .45)
    a, b = round(.003 * SR), round(.02 * SR); x[:a] *= np.linspace(0, 1, a); x[-b:] *= np.linspace(1, 0, b); return x.astype(np.float32)


def main():
    mpath = ROOT / 'assets/audio/manifest.json'; manifest = json.loads(mpath.read_text(encoding='utf-8'))
    sp, pp = ROOT / 'layouts/game-scene.json', ROOT / 'Tower Defense.json'
    scene = json.loads(sp.read_text(encoding='utf-8')); project = json.loads(pp.read_text(encoding='utf-8')); res = project['resources']['resources']
    sfx = next(v for v in next(v for v in scene['variables'] if v['name'] == 'AudioConfig')['children'] if v['name'] == 'SFX')['children']
    for key, folder in CHAPTERS.items():
        for kind, stem, duration, gain, group, cooldown, target in KINDS:
            name, file = f'Creature{kind}_{key}', f'assets/audio/gameplay/creature_{folder}_{stem}.wav'
            data, metrics = jack.encode(finish(compose(key, kind, duration)[0], target))
            assert .015 < metrics['rms'] < .2 and metrics['peak'] < .7 and abs(metrics['duration'] - duration) < .001, (name, metrics)
            (ROOT / file).write_bytes(data)
            entry = {'id': name, 'file': file, 'resourceName': file, 'kind': 'sfx', 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'decoded': metrics,
                     'method': f'Original synthesis (Chapter creatures, {folder}): struck partials, filtered noise and gliding tones; no samples or downloads'}
            manifest['assets'] = [a for a in manifest['assets'] if a['id'] != name] + [entry]
            sfx[:] = [v for v in sfx if v['name'] != name]
            sfx.append(jack.pack(name, {'File': file, 'Duration': duration, 'Gain': gain, 'Group': group, 'Cooldown': cooldown, 'VaryPitch': kind in ('Hit', 'Death')}))
            if not any(r['name'] == file for r in res):
                res.append({'file': file, 'kind': 'audio', 'metadata': '', 'name': file, 'preloadAsMusic': False, 'preloadAsSound': True, 'preloadInCache': False, 'userAdded': True})
            print(name, json.dumps(metrics))
    manifest['totalBytes'] = sum(a['bytes'] for a in manifest['assets']); mpath.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    sp.write_text(json.dumps(scene, ensure_ascii=False, indent=2) + '\n', encoding='utf-8'); pp.write_text(json.dumps(project, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__': main()
