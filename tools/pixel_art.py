"""Shared pixel look for the Card Archon bosses (user, 2026-12-11: the smooth renders were "too HD for the game").

Every frame becomes a grid of square art pixels with hard edges and one palette per character. Sheets keep their full-size cells
(each art pixel is a PIXEL x PIXEL block), so anchors, hitboxes and the runtimes do not change. Raise PIXEL for a chunkier look.
Used by tools/build-{jack,queen,king,ace,joker}.py.
"""
import numpy as np
from PIL import Image

PIXEL, PORTRAIT_PIXEL, ICON_PIXEL, PALETTE_SIZE = 3, 4, 2, 40
COMMON = ['#c9a24a', '#7a5a22', '#efe6d6', '#8d8fa3']   # gold, dark gold, ivory, silver: thin trim the automatic palette would drop


def rgb(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def snap_box(box, cell, k=PIXEL):
    """Grow (or at the cell edge shrink) a crop box to whole art pixels."""
    for i in (0, 1):
        box[i + 2] += -(box[i + 2] - box[i]) % k
        if box[i + 2] > cell[i]: box[i + 2] -= k
    return box


def make_palette(images, accents=()):
    px = np.concatenate([a[a[..., 3] > 128][::7, :3] for a in (np.asarray(im.convert('RGBA')) for im in images)]); side = int(len(px) ** .5)
    q = Image.fromarray(px[:side * side].reshape(side, side, 3)).quantize(PALETTE_SIZE, method=Image.Quantize.MEDIANCUT)
    return np.vstack([np.array(q.getpalette()[:PALETTE_SIZE * 3]).reshape(-1, 3), [rgb(x) for x in (*COMMON, *accents)]]).astype(float)


def pixelate(im, k=PIXEL, pal=None, deepen=0, cover=.42):
    """One art pixel per k x k block: source pixels snap to the palette and vote, so blocks stay crisp instead of averaging to mush.
    Vivid pixels (gold trim, Archon gems, eyes) and the bright mask count more than dark armour. Output keeps the full size.
    cover: how much of a block must be filled for it to show (lower keeps thin spikes)."""
    pal = make_palette([im]) if pal is None else pal; a = np.asarray(im.convert('RGBA')).astype(float); h, w = a.shape[0] // k, a.shape[1] // k
    a = a[:h * k, :w * k].reshape(h, k, w, k, 4).transpose(0, 2, 1, 3, 4).reshape(h * w, k * k, 4); al = a[..., 3] / 255; out = np.zeros((h * w, 4), 'uint8')
    on = np.flatnonzero(al.mean(1) > cover); c, al = a[on, :, :3], al[on]
    # deepen: for a violet character whose thin gold, red, cyan, green and ice details render pale (Joker)
    grey = c.mean(-1, keepdims=True); violet = np.minimum(c[..., 0], c[..., 2]) - c[..., 1]; spread = c.max(-1) - c.min(-1)
    accent = np.clip((spread - 18) / 30, 0, 1) * np.clip((14 - violet) / 12, 0, 1) * (c.max(-1) > 90)
    c = np.clip(grey + (c - grey) * (1 + deepen * accent[..., None]), 0, 255); hi, lo = c.max(-1), c.min(-1)
    idx = (((c[:, :, None] - pal) ** 2) * [.9, 1.2, .9]).sum(-1).argmin(-1); weight = al * (.55 + 1.6 * np.clip((hi - lo - 70) / 185, 0, 1) + .5 * hi / 255 + deepen * accent)
    votes = np.zeros((len(on), len(pal))); np.add.at(votes, (np.arange(len(on))[:, None], idx), weight)
    near = np.exp(-((pal[:, None] - pal[None]) ** 2).sum(-1) / 900)   # neighbouring shades support each other: less speckle between frames
    out[on, :3] = pal[(votes @ near).argmax(1)]; out[on, 3] = 255
    return Image.fromarray(np.repeat(np.repeat(out.reshape(h, w, 4), k, 0), k, 1))
