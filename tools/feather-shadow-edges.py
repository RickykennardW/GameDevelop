"""Fade ground shadows that reach the border of an exported Blender sprite (Chapters 2-5 environment libraries).

    python tools/feather-shadow-edges.py        # after run_export.py; sprites without a cut shadow are left alone

Only near-black translucent pixels (the shadow pass) fade; the model itself is never touched. Safe to run again.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
FADE = 60


def main():
    n = 0
    for f in sorted((ROOT / 'assets/environment').glob('chapter0[2-5]/*/*.png')):
        if not any(k in f.name for k in ('_TIDE_', '_GROVE_', '_FROST_', '_NEX_', '_BASE_10')): continue
        im = np.asarray(Image.open(f).convert('RGBA')).astype(float); a = im[..., 3]
        if max(a[0].max(), a[-1].max(), a[:, 0].max(), a[:, -1].max()) <= 25: continue
        h, w = a.shape; y, x = np.mgrid[:h, :w]; d = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) / FADE
        k = np.clip(d, 0, 1); k = k * k * (3 - 2 * k); shadow = np.clip((34 - im[..., :3].max(-1)) / 14, 0, 1) * np.clip((232 - a) / 20, 0, 1)
        im[..., 3] = a * (1 - shadow * (1 - k)); Image.fromarray(im.round().astype('uint8')).save(f, optimize=True); n += 1
    # keep the exporter's hashes true, so --changed does not re-render the faded sprites
    p = ROOT / 'ArtSource/Tools/BlenderPipeline/asset_manifest.json'; raw = p.read_bytes(); data = json.loads(raw); fixed = 0

    def walk(v):
        nonlocal fixed
        if isinstance(v, dict):
            f = v.get('file') or v.get('path') or v.get('output')
            if 'sha256' in v and isinstance(f, str) and f.startswith('assets/environment/chapter0') and (ROOT / f).is_file():
                h = hashlib.sha256((ROOT / f).read_bytes()).hexdigest()
                if h != v['sha256'] and any(k in f for k in ('_TIDE_', '_GROVE_', '_FROST_', '_NEX_', '_BASE_10')): v['sha256'] = h; fixed += 1
            for q in v.values(): walk(q)
        elif isinstance(v, list):
            for q in v: walk(q)
    walk(data)
    if fixed: p.write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + '\n').replace('\n', '\r\n' if b'\r\n' in raw else '\n').encode('utf-8'))
    print(n, 'sprites feathered;', fixed, 'manifest hashes updated')


if __name__ == '__main__': main()
