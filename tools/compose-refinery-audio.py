"""Compose the four Astral Refinery cues (restore, upgrade, production, clear) as final 16-bit WAV, no intermediate files.

Original synthesis only: resonant metal partials, a low furnace breath and filtered stone noise. No samples.
Run: python tools/compose-refinery-audio.py   (then python tools/register-refinery.py)
"""
import hashlib, io, json, wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SR = 48000
ASSETS = [('RefineryRestore', 'assets/audio/gameplay/refinery_restore.wav', 1.25),
          ('RefineryUpgrade', 'assets/audio/gameplay/refinery_upgrade.wav', 1.0),
          ('RefineryProduce', 'assets/audio/gameplay/refinery_produce.wav', .62),
          ('RefineryClear', 'assets/audio/gameplay/refinery_clear.wav', .8)]


def compose(name, duration):
    t = np.arange(round(SR * duration)) / SR; x = np.zeros(len(t)); rng = np.random.default_rng(7 + len(name))

    def bell(at, freq, decay, gain):
        """Struck bronze: inharmonic partials with their own decays."""
        u = np.maximum(0, t - at); on = (t >= at) * np.minimum(1, u / .004)
        for ratio, g, d in ((1, 1, 1), (2.76, .42, .55), (5.4, .2, .3), (8.93, .08, .18)):
            x[:] += gain * g * np.sin(2 * np.pi * freq * ratio * u) * np.exp(-u / (decay * d)) * on

    def breath(at, length, lo, hi, gain):
        """Furnace roar: noise through a moving-average low-pass, swelling then settling."""
        n = rng.standard_normal(len(t)); k = max(1, int(SR / hi)); n = np.convolve(n, np.ones(k) / k, 'same')
        n -= np.convolve(n, np.ones(int(SR / lo)) / int(SR / lo), 'same')
        u = (t - at) / length; env = np.where((u >= 0) & (u <= 1), np.sin(np.pi * np.clip(u, 0, 1)) ** 1.5, 0)
        x[:] += gain * n * env

    def crumble(at, length, gain, grains=26):
        for _ in range(grains):
            g0 = at + rng.uniform(0, length) ** 1.4 / length ** .4; w = rng.uniform(.012, .05)
            u = t - g0; env = (u >= 0) * np.exp(-np.maximum(0, u) / w) * np.minimum(1, np.maximum(0, u) / .002)
            n = rng.standard_normal(len(t)); k = rng.integers(3, 14); n = np.convolve(n, np.ones(k) / k, 'same')
            x[:] += gain * rng.uniform(.4, 1) * n * env

    if name == 'RefineryRestore':      # stone settles, furnace ignites, three rising bronze strikes
        crumble(0, .18, .35, 14); breath(.12, .9, 60, 900, .9)
        bell(.28, 392, .9, .5); bell(.46, 523.3, .9, .5); bell(.64, 784, 1.1, .55)
    elif name == 'RefineryUpgrade':    # bright two-step chord over a short roar
        breath(0, .55, 80, 1400, .7); bell(.04, 587.3, .7, .45); bell(.04, 740, .7, .3); bell(.26, 880, .9, .5); bell(.26, 1174.7, .8, .22)
    elif name == 'RefineryProduce':    # quiet furnace breath and two small coin strikes (once per wave)
        breath(0, .5, 70, 700, .5); bell(.12, 1318.5, .22, .22); bell(.21, 1568, .25, .2)
    else:                              # ruin cleared: collapsing stone, dull thud
        crumble(0, .55, .9, 34); breath(0, .3, 40, 300, .8)
        u = t; x[:] += .8 * np.sin(2 * np.pi * 62 * u) * np.exp(-u / .12)
    x -= x.mean(); target = .07 if name == 'RefineryProduce' else .1
    x *= target / max(.001, np.sqrt(np.mean(x * x))); x = .42 * np.tanh(x / .42)
    fade = round(.012 * SR); x[:fade] *= np.linspace(0, 1, fade); x[-fade:] *= np.linspace(1, 0, fade)
    return x.astype(np.float32)


def encode(pcm):
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(pcm, -1, 1) * 32767).astype('<i2').tobytes())
    return buf.getvalue(), {'rms': round(float(np.sqrt(np.mean(pcm * pcm))), 4), 'peak': round(float(np.abs(pcm).max()), 4), 'duration': round(len(pcm) / SR, 4)}


def main():
    path = ROOT / 'assets/audio/manifest.json'; manifest = json.loads(path.read_text())
    for name, file, duration in ASSETS:
        data, metrics = encode(compose(name, duration))
        assert .02 < metrics['rms'] < .2 and metrics['peak'] < .65 and abs(metrics['duration'] - duration) < .001, metrics
        target = ROOT / file; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(data)
        entry = {'id': name, 'file': file, 'resourceName': file, 'kind': 'sfx', 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'decoded': metrics,
                 'method': 'Original synthesis: inharmonic bronze partials, filtered-noise furnace breath and stone grains; no samples or downloads'}
        manifest['assets'] = [a for a in manifest['assets'] if a['id'] != name] + [entry]
        print(name, json.dumps(metrics), flush=True)
    manifest['totalBytes'] = sum(a['bytes'] for a in manifest['assets']); path.write_text(json.dumps(manifest, indent=2) + '\n')


if __name__ == '__main__':
    main()
