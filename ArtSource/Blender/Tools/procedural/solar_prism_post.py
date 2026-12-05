"""Painted finish for Solar Prism renders, matching the hand-painted Star Cannon / Nebula Bloom sprites.

    python solar_prism_post.py <in.png> <out.png> [--outline 3] [--no-outline] [--paint 2] [--size 256]

--paint R   Kuwahara filter of radius R (oil-paint smoothing: flattens render noise into brush-like patches
            while keeping edges sharp). Best on a 2x render that is then reduced with --size.
--size N    Final square size after painting (LANCZOS).
Then: saturation/contrast lift, unsharp pass and the solid dark outer outline the existing tower art has.
Transparent background is preserved. Requires Pillow + numpy.
"""
import sys
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter


def _box(img, r):
    """Mean over a (r+1)x(r+1) window whose bottom-right corner is each pixel, via an integral image."""
    k = r + 1; pad = np.pad(img, ((k, 0), (k, 0)) + ((0, 0),) * (img.ndim - 2))
    c = pad.cumsum(0).cumsum(1)
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)


def kuwahara(rgba, r):
    a = np.asarray(rgba, float) / 255; rgb = a[..., :3] * a[..., 3:4]; lum = rgb @ [.299, .587, .114]
    h, w = lum.shape; best = np.full((h, w), np.inf); out = np.zeros_like(a)
    m_rgba, m_l, m_l2 = _box(np.dstack([rgb, a[..., 3:4]]), r), _box(lum, r), _box(lum * lum, r)
    for dy in (0, r):            # the four quadrants: shift the corner-anchored window so it covers each one
        for dx in (0, r):
            sl = lambda x: np.pad(x, ((0, dy), (0, dx)) + ((0, 0),) * (x.ndim - 2), mode='edge')[dy:, dx:]
            var = sl(m_l2) - sl(m_l) ** 2; pick = var < best; best = np.where(pick, var, best)
            out = np.where(pick[..., None], sl(m_rgba), out)
    alpha = a[..., 3]; col = out[..., :3] / np.maximum(out[..., 3:4], 1e-6)
    return Image.fromarray((np.dstack([np.clip(col, 0, 1), alpha]) * 255).astype(np.uint8), 'RGBA')


def finish(src, dst, outline=3, paint=0, size=0):
    im = Image.open(src).convert('RGBA')
    if paint: im = kuwahara(im, paint)
    if size and im.width != size: im = im.resize((size, size), Image.Resampling.LANCZOS)
    rgb = Image.merge('RGB', im.split()[:3]); a = im.split()[3]
    rgb = ImageEnhance.Color(rgb).enhance(1.12); rgb = ImageEnhance.Contrast(rgb).enhance(1.06)
    rgb = rgb.filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=2))
    body = Image.merge('RGBA', (*rgb.split(), a))
    if outline:
        mask = a.point(lambda v: 255 if v > 40 else 0)
        grown = mask.filter(ImageFilter.MaxFilter(outline * 2 + 1)).filter(ImageFilter.GaussianBlur(.7))
        line = Image.new('RGBA', im.size, (22, 15, 30, 0)); line.putalpha(grown)
        body = Image.alpha_composite(line, body)
    body.save(dst)


if __name__ == '__main__':
    args = sys.argv[1:]
    opt = lambda k, d: int(args[args.index(k) + 1]) if k in args else d
    finish(args[0], args[1], 0 if '--no-outline' in args else opt('--outline', 3), opt('--paint', 0), opt('--size', 0))
