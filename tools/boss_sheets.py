"""Shared by build-queen.py, build-king.py, build-ace.py and build-joker.py: writes the pixel-art sheets, portrait and icon drawn by
tools/boss_pixel_art.py, and gives the bosses their place in the overhead health-bar table."""
from pathlib import Path
import numpy as np
from PIL import Image
import boss_pixel_art as art
from pixel_art import make_palette, pixelate

ROOT = Path(__file__).resolve().parent.parent
HEAD = {'Jack': 168, 'Queen': 196, 'King': 182, 'Ace': 190, 'Joker': 184}      # world units from the route centre to just above the crown


def compose(name, out, modes, sets=((False, ''),)):
    """Sheets for every (corrupt, suffix) set, all cropped to one shared cell per view. Returns a list of Views tables."""
    assert list(modes) == art.MODES[name], f'{name}: config Modes do not match the drawn rows'
    (ROOT / out).mkdir(parents=True, exist_ok=True); cw = art.W * art.SCALE; views = [{} for _ in sets]; n = len(modes)
    left = [art.sheet(name, 'Left', c) for c, _ in sets]
    for d in ('Down', 'Up', 'Left', 'Right'):
        if d in ('Left', 'Right'): raw = left
        else: raw = [art.sheet(name, d, c) for c, _ in sets]
        cells = [np.array(im).reshape(n, cw, art.COLS, cw, 4).transpose(0, 2, 1, 3, 4) for im in raw]      # row, column, y, x, rgba
        if d == 'Right': cells = [c[:, :, :, ::-1] for c in cells]
        hit = np.any([(c[..., 3] > 0).any((0, 1)) for c in cells], 0); ys, xs = np.nonzero(hit)
        x0, y0, x1, y1 = max(0, (xs.min() - 2) // 2 * 2), max(0, (ys.min() - 2) // 2 * 2), min(cw, (xs.max() + 4) // 2 * 2), min(cw, (ys.max() + 4) // 2 * 2); w, h = int(x1 - x0), int(y1 - y0)
        gx = (cw - art.GX * art.SCALE - 1 if d == 'Right' else art.GX * art.SCALE + 1)
        for (c, suffix), cell, v in zip(sets, cells, views):
            im = Image.fromarray(cell[:, :, y0:y1, x0:x1].transpose(0, 2, 1, 3, 4).reshape(n * h, art.COLS * w, 4).copy(), 'RGBA'); f = f'{out}/{name}_{suffix}{d}.png'; im.save(ROOT / f, optimize=True)
            v[d] = {'Image': f, 'CellWidth': w, 'CellHeight': h, 'Columns': art.COLS, 'Anchor': [round((gx - float(x0)) / w, 5), round(((art.GY + 1) * art.SCALE - float(y0)) / h, 5)]}
    p = art.portrait(name); p.image(4).save(ROOT / f'{out}/{name}_Portrait.png', optimize=True)
    p.image(2).crop((16, 0, 112, 96)).resize((192, 192), Image.NEAREST).save(ROOT / f'{out}/{name}_Icon.png', optimize=True)
    return views


def pixel_strip(path, colours, size=4):
    """Turn a smooth rendered effect strip into pixel art in the boss's own colours, once (a strip already on the grid is kept)."""
    im = Image.open(ROOT / path).convert('RGBA'); small = im.resize((im.width // size, im.height // size), Image.NEAREST)
    if np.array_equal(np.array(small.resize(im.size, Image.NEAREST)), np.array(im)): return
    pixelate(im, size, make_palette([im], ['#%02x%02x%02x' % c for c in colours]), cover=.3).save(ROOT / path, optimize=True)


def health_bars(variables, put_var, to_var, name):
    """Overhead bar above the crown instead of across the chest."""
    cfg = next(v for v in variables if any(c.get('name') == 'Types' and any(t.get('name') == 'VoidGolem' for t in c.get('children', [])) and any(k.get('name') == 'HeadOffset' for t in c['children'] for k in t.get('children', [])) for c in v.get('children', [])))
    put_var(next(c for c in cfg['children'] if c['name'] == 'Types')['children'], to_var(name, {'HeadOffset': HEAD[name], 'Width': 64}))
