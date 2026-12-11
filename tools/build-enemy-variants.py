"""Chapter enemy variants: one original enemy sprite set -> five chapter material variants (user, 2026-12-10).

The regular mobs are painted 2D sprites (no Blender sources exist for them). Every frame has three material zones
that this builder separates per pixel and re-materials per chapter, keeping the exact silhouette, pose, frame
timing, pivots and size:
  * glow  - the saturated purple energy (eyes, cores, crystals, sparks), and its white-hot centres
  * plate - the pale armour / bone plates
  * body  - the dark carapace and flesh
Each chapter gives the plates and body new material ramps plus a texture (scorched cracks, shell ridges and
barnacles, bark and moss, frost, gilded trim), re-lights the glow in its own energy colour and adds a rim light.

Nova Wisp ('Basic') is permanently locked and is never read or written here (see tools/check-nova-lock.py).
Originals are never overwritten: variants go to assets/enemies/variants/<chapter>/<type>/.

  python tools/build-enemy-variants.py            render all variants, register resources, wire the Enemy object
  python tools/build-enemy-variants.py --preview  only write a comparison sheet to validation/enemy-variants.png
"""
import copy, hashlib, json, re, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / 'tools/enemy-variants.json').read_text(encoding='utf-8'))
LOCKED = set(CFG['Locked'])
OUT = 'assets/enemies/variants'


# ------------------------------------------------------------------------------------------------ noise helpers
def _hash(seed):
    return int(hashlib.md5(seed.encode()).hexdigest()[:8], 16)


def value_noise(h, w, cell, seed):
    rng = np.random.default_rng(_hash(seed))
    gh, gw = h // cell + 3, w // cell + 3
    grid = rng.random((gh, gw)).astype(np.float32)
    y = np.arange(h, dtype=np.float32)[:, None] / cell
    x = np.arange(w, dtype=np.float32)[None, :] / cell
    y0, x0 = np.floor(y).astype(int), np.floor(x).astype(int)
    fy, fx = y - y0, x - x0
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    a, b = grid[y0, x0], grid[y0, x0 + 1]
    c, d = grid[y0 + 1, x0], grid[y0 + 1, x0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(h, w, cell, seed, octaves=4):
    out, amp, tot = np.zeros((h, w), np.float32), 1.0, 0.0
    for o in range(octaves):
        out += amp * value_noise(h, w, max(2, cell >> o), f'{seed}/{o}')
        tot += amp
        amp *= .5
    return out / tot


def ss(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def ramp(stops, t):
    """stops: [(pos, (r,g,b)), ...] sorted; t: HxW in 0..1 -> HxWx3."""
    t = np.clip(t, 0, 1)
    out = np.zeros(t.shape + (3,), np.float32)
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        m = (t >= p0) & (t <= p1)
        k = ((t - p0) / max(1e-6, p1 - p0))[..., None]
        out[m] = (np.array(c0, np.float32) * (1 - k) + np.array(c1, np.float32) * k)[m]
    out[t < stops[0][0]] = stops[0][1]
    out[t > stops[-1][0]] = stops[-1][1]
    return out


def blur(a, r):
    im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255


# ------------------------------------------------------------------------------------------------ material split
def split(rgb, a):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx, mn = rgb.max(-1), rgb.min(-1)
    v, s = mx, np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0)
    # purple/magenta energy: blue dominant over green, red mid; plus white-hot centres inside it
    purple = ss(.05, .2, b - g) * ss(.04, .14, b - .35 * r - .25 * g - .05)
    glow = np.clip(ss(.32, .55, s) * ss(.3, .62, v) * purple, 0, 1)
    halo = blur(glow, 2.0)
    core = ss(.86, .97, v) * ss(.25, .6, halo)
    glow = np.maximum(glow, core)
    plate = (1 - glow) * ss(.36, .56, v) * (1 - ss(.32, .5, s) * purple)
    body = np.clip(1 - glow - plate, 0, 1)
    return glow, plate, body, v, s


# ------------------------------------------------------------------------------------------------ chapter materials
def material(rgb, a, chapter, seed, unit):
    h, w = a.shape
    glow, plate, body, v, s = split(rgb, a)
    P = CFG['Chapters'][chapter]
    n1 = fbm(h, w, max(8, unit // 6), seed + chapter + 'a')
    n2 = fbm(h, w, max(4, unit // 16), seed + chapter + 'b')
    lum = v  # original shading drives the new ramps, so form and lighting are kept
    body_c = ramp(P['Body'], lum * 1.35 + (n1 - .5) * .12)
    plate_t = ss(.36, .98, lum)
    plate_c = ramp(P['Plate'], plate_t + (n2 - .5) * P.get('PlateNoise', .1))
    kind = P['Texture']
    emit = np.zeros((h, w, 3), np.float32)
    rid = np.abs(fbm(h, w, max(6, unit // 9), seed + chapter + 'c', 3) - .5)
    if kind == 'scorched':
        crack = ss(.035, .0, rid) * (plate + body * .7) * ss(.3, .7, n1)
        ash = ss(.62, .8, n2) * plate
        plate_c = plate_c * (1 - .35 * ash[..., None]) + np.array([.32, .3, .3]) * .35 * ash[..., None]
        emit += crack[..., None] * np.array(P['Glow'], np.float32) * 1.5
    elif kind == 'shell':
        ridges = .5 + .5 * np.sin((np.arange(h)[:, None] * .9 + n1 * 18) / max(1.5, unit / 60))
        plate_c *= (.86 + .18 * ridges)[..., None]
        rng = np.random.default_rng(_hash(seed + chapter + 'barn'))
        bar = np.zeros((h, w), np.float32)
        for _ in range(int(h * w / 900 * (128 / unit) ** 2)):
            cy, cx, rr = rng.integers(0, h), rng.integers(0, w), rng.uniform(.8, 2.2) * unit / 128
            yy, xx = np.ogrid[:h, :w]
            bar = np.maximum(bar, ss(rr, rr * .4, np.sqrt((yy - cy) ** 2 + (xx - cx) ** 2)))
        bar *= plate * ss(.45, .7, n1)
        plate_c = plate_c * (1 - .6 * bar[..., None]) + np.array([.62, .7, .68]) * .6 * bar[..., None]
        emit += (ss(.7, .9, n2) * body * .35)[..., None] * np.array(P['Glow'], np.float32)
    elif kind == 'bark':
        streak = np.repeat(fbm(h, w // 3 + 1, max(3, unit // 40), seed + chapter + 'st', 3), 3, axis=1)[:, :w]
        plate_c *= (.78 + .3 * streak)[..., None]
        moss = ss(.5, .68, n1) * plate * ss(.2, .8, 1 - np.arange(h)[:, None] / h)
        plate_c = plate_c * (1 - .7 * moss[..., None]) + np.array(P['Moss'], np.float32) * .7 * moss[..., None]
        spores = ss(.82, .9, n2) * (plate + body) * .6
        emit += spores[..., None] * np.array(P['Glow'], np.float32)
    elif kind == 'frost':
        frost = ss(.55, .75, n2) * (plate + body * .5)
        plate_c = plate_c * (1 - .45 * frost[..., None]) + np.array([.9, .95, 1.0]) * .45 * frost[..., None]
        body_c = body_c * (1 - .25 * frost[..., None]) + np.array([.55, .68, .85]) * .25 * frost[..., None]
        sparkle = ss(.93, .97, fbm(h, w, max(2, unit // 40), seed + chapter + 'sp', 2)) * (plate + body)
        emit += sparkle[..., None] * np.array([.8, .9, 1.0], np.float32) * .8
    elif kind == 'gilded':
        pe = np.abs(plate - blur(plate, 1.2 * unit / 128)) * 3.2
        trim = np.clip(pe, 0, 1) * (plate + body * .4)
        gold = ramp([(0, (.35, .22, .06)), (.6, (.85, .62, .22)), (1, (1.0, .9, .6))], lum)
        plate_c = plate_c * (1 - trim[..., None]) + gold * trim[..., None]
        yy, xx = np.mgrid[:h, :w].astype(np.float32) * (128 / unit)
        glyph = (np.abs(((xx + yy) % 22) - 11) < .55) | (np.abs(((xx - yy) % 22) - 11) < .55)
        marks = glyph * plate * ss(.55, .75, n1) * .55
        emit += marks[..., None] * np.array(P['Glow'], np.float32)
    # energy: keep its intensity, re-light it in the chapter colour; white-hot centres stay near white
    g_int = ss(.25, 1.0, v)[..., None]
    gc = np.array(P['Glow'], np.float32) * (.55 + .9 * g_int) + np.array(P.get('GlowCore', [1, 1, 1]), np.float32) * ss(.82, 1, v)[..., None] * .7
    if 'Accent' in P:  # a subtle violet at the edge of the energy keeps the corruption's common origin
        k = (.35 * (1 - ss(.35, .85, v)))[..., None]
        gc = gc * (1 - k) + np.array(P['Accent'], np.float32) * k
    out = body_c * body[..., None] + plate_c * plate[..., None] + gc * glow[..., None] + emit
    # rim light from the upper left, in the chapter's ambient colour
    aa = a.astype(np.float32)
    edge = np.clip(aa - blur(aa, 1.6 * unit / 128), 0, 1)
    shift = np.roll(np.roll(aa, 2, 0), 2, 1)
    rim = edge * np.clip(aa - shift + .5, 0, 1) * 1.2
    out += rim[..., None] * np.array(P['Rim'], np.float32) * P.get('RimStrength', .5)
    # keep a little of the original colour so painted detail survives
    out = out * (1 - P.get('Keep', .12)) + rgb * P.get('Keep', .12)
    return np.clip(out, 0, 1)


def variant_image(src, chapter, seed, unit=128):
    im = Image.open(src).convert('RGBA')
    arr = np.asarray(im, np.float32) / 255
    rgb, a = arr[..., :3], arr[..., 3]
    out = material(rgb, a, chapter, seed, unit)
    return Image.fromarray(np.dstack([np.clip(out * 255, 0, 255), arr[..., 3:] * 255]).astype(np.uint8), 'RGBA')


# ------------------------------------------------------------------------------------------------ sources
def sources():
    """(type, source file, variant-relative path) for every non-locked enemy frame/atlas."""
    project = json.loads((ROOT / 'Tower Defense.json').read_text(encoding='utf-8'))
    byname = {r['name']: r['file'] for r in project['resources']['resources']}
    out = []
    for t, spec in CFG['Types'].items():
        assert t not in LOCKED, t
        for name in spec_resources(t, spec, byname):
            f = byname[name]
            assert 'nova_wisp' not in f.lower(), f
            out.append((t, name, f))
    return out


def spec_resources(t, spec, byname):
    if spec['Kind'] == 'frames':
        scene = json.loads((ROOT / 'layouts/game-scene.json').read_text(encoding='utf-8'))
        enemy = next(o for o in scene['objects'] if o['name'] == 'Enemy')
        names = []
        for a in enemy['animations']:
            if a['name'].startswith(spec['Prefix']) and not a['name'].startswith('Nova') and not re.search(r'_c\d+$', a['name']):  # skip built variants
                for d in a['directions']:
                    for s in d['sprites']:
                        if s['image'] not in names: names.append(s['image'])
        return names
    return list(spec['Atlases'])


def variant_name(chapter, name):
    return f'{OUT}/{chapter}/' + name.split('assets/', 1)[1]


def variant_file(chapter, f):
    return f'{OUT}/{chapter}/' + f.split('assets/enemies/', 1)[1]


def preview():
    picks = CFG['Preview']
    project = json.loads((ROOT / 'Tower Defense.json').read_text(encoding='utf-8'))
    byname = {r['name']: r['file'] for r in project['resources']['resources']}
    cell = 150
    chapters = [c for c, P in CFG['Chapters'].items() if P.get('Sheets', True)]
    sheet = Image.new('RGBA', (cell * (len(chapters) + 1), cell * len(picks)), (34, 32, 38, 255))
    for row, (t, name, crop) in enumerate(picks):
        src = ROOT / byname[name]
        base = Image.open(src).convert('RGBA')
        imgs = [base] + [variant_image(src, c, t, CFG['Types'][t]['Unit']) for c in chapters]
        for col, im in enumerate(imgs):
            if crop: im = im.crop(tuple(crop))
            im = im.copy(); im.thumbnail((cell - 6, cell - 6), Image.LANCZOS)
            sheet.alpha_composite(im, (col * cell + (cell - im.width) // 2, row * cell + (cell - im.height) // 2))
    out = ROOT / 'validation/enemy-variants.png'
    sheet.save(out)
    print('preview', out)


if __name__ == '__main__':
    if '--preview' in sys.argv:
        preview(); sys.exit(0)
    import runpy
    runpy.run_path(str(ROOT / 'tools/wire-enemy-variants.py'), run_name='__main__')
