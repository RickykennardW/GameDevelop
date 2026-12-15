"""The 13 Gravity Spire Fusions: pictures, effects, sounds and native registration.

    python tools/build-gravity-fusions.py [--render] [--art] [--audio] [--register] [--only <Id>]     (no flag = art, audio, register)

--render    all 52 forms from ArtSource/Blender/Tools/procedural/gravity_fusion.py into WORK (outside the project).
--art       per form: base, layer sheet (head, crown, rings), preview, Archive portrait; per tower: shadow, accretion disc, and its own
            Shot / Impact / Field / Special / Ascend textures.
--audio     five cues per tower, synthesised (no samples).
--register  resources, owner + preload objects, FusionCatalog (13 recipes), FusionEvolutionConfig / Art, Index and panel animations,
            footprints, Fusion_* sounds and the gravity-fusion-runtime.js event.
Config: tools/gravity-fusion-config.json. Internal tiers 1-4 are shown to the player as BASE, E1, E2, E3 (DisplayBase).
build-fusion-evolution.py rewrites the Fusion variables, so it calls register() again at its end.
"""
import copy, json, math, runpy, subprocess, sys, uuid, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageChops, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
WORK = Path('D:/GameDev/.gd-validation/gravity-fusion/final')
GSV = ROOT / 'assets/towers/gravity_spire/effects'
CONFIG = json.loads((ROOT / 'tools/gravity-fusion-config.json').read_text(encoding='utf-8'))
LF = runpy.run_path(str(ROOT / 'tools/build-light-fusions.py'), run_name='light')
rel, read, save, pack, unpack, hexcol, muzzle_of, flare = (LF[k] for k in ('rel', 'read', 'save', 'pack', 'unpack', 'hexcol', 'muzzle_of', 'flare'))
POST = ROOT / 'ArtSource/Blender/Tools/procedural'
REV, F, ORTHO, SCALE, RUNTIME = 'r1', 320, 3.9, .656, 'gravity-fusion-runtime.js'
LAYERS = ('head', 'crown', 'ring0', 'ring1', 'ring2')
CELL = {n: [(i % 3) * F, (i // 3) * F, F, F] for i, n in enumerate((*LAYERS, 'blank'))}
LABELS = {'StarCannonTower': 'Star Cannon', 'NebulaBloomTower': 'Nebula Bloom', 'SolarPrismTower': 'Solar Prism', 'GravitySpireTower': 'Gravity Spire'}
VFX = ('Shot', 'Impact', 'Field', 'Special')
ASCEND = ((2, 210), (3, 235), (4, 270))
_src = (POST / 'gravity_fusion.py').read_text(encoding='utf-8'); _ns = {}
exec(_src[_src.index('HOLE = {'):_src.index('def mats')], _ns); HOLE = _ns['HOLE']


def folder(cfg): return ROOT / 'assets/towers' / ''.join(('_' + c.lower() if c.isupper() else c) for c in cfg['Id']).strip('_')
def voice(cfg): return cfg['Prefix'].lower()


# ---------------------------------------------------------------- effects: every tower has its own figure
def grid(n): y, x = np.mgrid[0:n, 0:n] + .5 - n / 2; return np.hypot(x, y) / (n / 2), np.arctan2(y, x)
def band(r, c, w): return np.exp(-((r - c) / w) ** 2)


def image(light, white, c1, c2, mix):
    """light 0-1 -> additive picture: colour from c1 to c2 (mix), highlights to white."""
    c = np.array(c1) / 255 * (1 - mix[..., None]) + np.array(c2) / 255 * mix[..., None]
    c = c + (1 - c) * np.clip(white, 0, 1)[..., None]
    return Image.fromarray((np.dstack([np.clip(c, 0, 1), np.clip(light, 0, 1)]) * 255).astype(np.uint8), 'RGBA')


def dots(r, th, spots):
    return sum(np.exp(-((r * np.cos(th) - d * math.cos(a)) ** 2 + (r * np.sin(th) - d * math.sin(a)) ** 2) / s) for a, d, s in spots)


def figure(kind, r, th):
    """The motif that makes the 13 towers' effects different: value over polar coordinates."""
    rays = lambda n, p, off=0: np.abs(np.cos(th * n / 2 + off)) ** p
    fall = np.clip(1 - r, 0, 1)
    tri = lambda off: r * np.cos((th + off) % (math.tau / 3) - math.pi / 3)
    return {
        'bronze': lambda: band(r, .55, .03) + band(r, .72, .02) + rays(8, 60) * fall,
        'cannon': lambda: band(r, .74, .06) + rays(4, 30) * fall * 1.4 + rays(4, 90, math.pi / 4) * fall,
        'orbit': lambda: band(r * np.cos((th + math.pi / 6) % (math.pi / 3) - math.pi / 6), .62, .03) + dots(r, th, [(a, .72, .004) for a in np.arange(6) * math.tau / 6]),
        'rail': lambda: rays(2, 400) * fall * 1.6 + rays(2, 160, math.pi / 2) * np.clip(.6 - r, 0, 1) * 1.6 + band(r, .5, .015),
        'rapid': lambda: rays(5, 14) * np.clip(.95 - r, 0, 1) * 1.5 + band(r, .34, .05),
        'ooze': lambda: band(r, .58 + .14 * np.sin(th * 7) * np.sin(th * 3 + 1), .09) + dots(r, th, ((.4, .82, .003), (1.9, .78, .005), (3.1, .85, .002), (4.2, .8, .004), (5.5, .84, .003))),
        'swirl': lambda: (.5 + .5 * np.sin(th * 3 + 9 * np.log(r + .08))) ** 3 * np.clip((.98 - r) * 3, 0, 1) * np.clip(r * 4, 0, 1),
        'boom': lambda: band(r, .62 + .1 * np.sin(th * 11) * np.cos(th * 4), .07) + rays(22, 10) * np.clip(.9 - r, 0, 1) * .8,
        'whisper': lambda: (.5 + .5 * np.cos(th * 5 + 4 * np.sin(r * 7))) ** 10 * np.clip((.95 - r) * 2, 0, 1) + band(r, .3, .03),
        'sun': lambda: band(r, .5, .035) + rays(16, 12) * np.clip((r - .48) * 8, 0, 1) * np.clip((.98 - r) * 2.4, 0, 1),
        'needle': lambda: rays(6, 220) * fall * 1.5 + band(r, .2, .03),
        'glass': lambda: band(r, .86, .012) + band(r, .66, .012) + band(r, .46, .012) + rays(12, 200) * np.clip((r - .42) * 6, 0, 1) * np.clip((.88 - r) * 6, 0, 1) * .8,
        'spectrum': lambda: band(tri(math.pi / 3), .42, .035) + band(tri(2 * math.pi / 3), .42, .02) * .7,
    }[kind]()


def effects(cfg, out):
    kind, c1, c2 = cfg['Voice'][2], hexcol(cfg['Tint']), hexcol(cfg['Tint2']); made = {}
    r, th = grid(256); f = figure(kind, r, th); edge = np.clip((1 - r) * 8, 0, 1); core = np.exp(-(r / .2) ** 2)
    mix = .5 + .5 * np.sin(th * 2) if kind == 'spectrum' else np.clip(r * 1.1 + .2 * np.sin(th * 3), 0, 1)
    made['Impact'] = image((f * .85 + core + .3 * np.exp(-(r / .5) ** 2)) * edge, core + .35 * np.clip(f - .7, 0, 1), c1, c2, mix)
    special = (figure(kind, r * 1.08, th) + .7 * figure(kind, r * 1.75, th + .4) + band(r, .93, .015) + .5 * core) * edge
    made['Special'] = image(special, np.clip(special - .75, 0, 1), c2, c1, mix)
    r, th = grid(512); f = figure(kind, r, th); swirl = .5 + .5 * np.sin(th * 4 + 7 * np.log(r + .1))
    rim = band(r, .955, .012) + .5 * band(r, .9, .006); body = np.clip((1 - r) * 6, 0, 1) * np.clip(r * 2.2, 0, 1)
    made['Field'] = image((.1 * body + .16 * swirl * body + .26 * np.clip(f, 0, 1) * body + .8 * rim) * np.clip((1 - r) * 30, 0, 1), .25 * rim, c1, c2, np.clip(swirl * .7, 0, 1))
    r, th = grid(96); dark = np.clip((.46 - r) * 14, 0, 1)        # projectiles: a tiny black hole with the tower's motif as its halo
    glow = np.clip(band(r, .5, .12) + .75 * np.clip(figure(kind, r, th), 0, 1) * np.clip((1 - r) * 3, 0, 1) + .35 * np.exp(-(r / .6) ** 2), 0, 1) * np.clip((1 - r) * 8, 0, 1)
    shot = np.asarray(image(glow, band(r, .5, .05), c1, c2, np.clip(r, 0, 1)), float).copy()
    shot[..., :3] = shot[..., :3] * (1 - dark[..., None]) + np.array([10, 4, 20]) * dark[..., None]; shot[..., 3] = np.maximum(shot[..., 3], dark * 255)
    made['Shot'] = Image.fromarray(shot.astype(np.uint8), 'RGBA')
    disc = Image.open(GSV / 'GS_Disc.png').convert('RGBA')        # the base tower's accretion disc in the fusion's own colour
    if cfg['Id'] != 'InfiniteSingularity':
        a = np.asarray(disc, float); lum = a[..., :3].max(-1) / 255; white = np.clip((a[..., :3].min(-1) / 255 - .35) * 1.6, 0, 1)[..., None]
        disc = Image.fromarray(np.dstack([np.clip((np.array(c1) / 255 * (1 - white) + white) * lum[..., None], 0, 1) * 255, a[..., 3]]).astype(np.uint8), 'RGBA')
    made['Disc'] = disc
    for n, im in made.items(): out(f'vfx/{n}_{REV}.png', im)
    return made


def art(cfg):
    finish = runpy.run_path(str(POST / 'solar_prism_post.py'))['finish']
    ART = folder(cfg); ID = cfg['Id']; keep = set(); tmp = WORK.parent / f'post_{ID}.png'; meta = {'tiers': []}

    def out(name, im):
        p = ART / name; p.parent.mkdir(parents=True, exist_ok=True); im.save(p, optimize=True); keep.add(p.resolve())

    def light(canvas, im, d, add):
        d = max(2, int(d)); l = Image.new('RGBA', canvas.size); l.paste(im.resize((d, d), Image.Resampling.LANCZOS), ((F - d) // 2, (F - d) // 2))
        if not add: return Image.alpha_composite(canvas, l)
        g = Image.new('RGB', canvas.size); g.paste(l.convert('RGB'), mask=l.getchannel('A'))
        return Image.merge('RGBA', (*ImageChops.add(canvas.convert('RGB'), g).split(), ImageChops.lighter(canvas.getchannel('A'), l.getchannel('A').point(lambda v: v // 2))))

    made = effects(cfg, out); void = Image.open(GSV / 'GS_Void.png').convert('RGBA')
    for t in (1, 2, 3, 4):
        L = {}
        for n in ('base', *LAYERS):
            s = WORK / f'{ID}_{t}_{n}.png'
            if s.exists(): finish(str(s), str(tmp), 2 if n in ('base', 'head') else 1, 2, F); L[n] = Image.open(tmp).convert('RGBA')
        sheet = Image.new('RGBA', (F * 3, F * 2))
        for n in LAYERS:
            if n in L: sheet.paste(L[n], CELL[n][:2])
        out(f'e{t}/base_{REV}.png', L['base']); out(f'e{t}/layers_{REV}.png', sheet)
        sh = Image.new('RGBA', (F, F), (12, 6, 22, 0)); sh.putalpha(L['base'].getchannel('A').filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * .55)))
        shadow = Image.new('RGBA', (F, F)); shadow.paste(sh, (8, 12))
        if t == 4: out(f'shadow_{REV}.png', shadow)
        hole = HOLE[ID][t - 1] * F / ORTHO; full = Image.alpha_composite(shadow, L['base'])
        for n in ('crown', 'head'):
            if n in L: full.alpha_composite(L[n])
        full = light(full, made['Disc'], hole * 2.35 / .36, True); full = light(full, void, hole * 2 / .81, False)
        for n in ('ring0', 'ring1', 'ring2'):
            if n in L: full.alpha_composite(L[n])
        out(f'e{t}/preview_{REV}.png', full); x0, y0, x1, y1 = full.getchannel('A').point(lambda v: 255 if v > 40 else 0).getbbox(); half = min(F // 2, max(F // 2 - x0, F // 2 - y0, x1 - F // 2, y1 - F // 2) + 2)
        out(f'e{t}/panel_{REV}.png', full.crop((F // 2 - half, F // 2 - half, F // 2 + half, F // 2 + half)))       # tight crop for the tower panel
        finish(str(WORK / f'{ID}_{t}_hero.png'), str(tmp), 5, 3, 0); show = Image.open(tmp).convert('RGBA')
        show = show.crop(show.getchannel('A').point(lambda v: 255 if v > 10 else 0).getbbox()); k = 464 / max(show.size)
        show = show.resize((round(show.width * k), round(show.height * k)), Image.Resampling.LANCZOS)
        portrait = Image.new('RGBA', (512, 512)); portrait.alpha_composite(show, ((512 - show.width) // 2, (512 - show.height) // 2))
        out(f'index/e{t}_portrait_{REV}.png', portrait); box = portrait.getchannel('A').point(lambda v: 255 if v >= 12 else 0).getbbox()
        meta['tiers'].append({'muzzle': muzzle_of(L['head'], F) if 'head' in L else [F // 2, F // 2], 'layers': {n: CELL[n] for n in LAYERS if n in L and n != 'head'},
                              'head': 'head' in L, 'hole': round(hole, 2), 'bounds': [box[0], box[1], box[2] - box[0], box[3] - box[1]]})
    for t, _ in ASCEND: out(f'vfx/AscendToE{t}_{REV}.png', flare(192, 8, hexcol(cfg['Tint' if t < 4 else 'Tint2']), 40 + t, 0))
    for p in ART.rglob('*.png'):
        if p.resolve() not in keep: p.unlink()                # superseded revisions of this tower's own generated images
    tmp.unlink(missing_ok=True); (WORK / f'{ID}-meta.json').write_text(json.dumps(meta), encoding='utf-8'); print('art', ID, flush=True)


# ---------------------------------------------------------------- sounds
def audio(cfg):
    A = runpy.run_path(str(ROOT / 'tools/gravity-spire-audio.py'), run_name='gs')
    K, t_of, env, noise, glass, sweep, bronze, later = (A[k] for k in ('K', 't_of', 'env', 'band_noise', 'glass', 'sweep', 'bronze', 'later'))
    (folder(cfg) / 'audio').mkdir(parents=True, exist_ok=True); K['write'].__globals__['OUT'] = folder(cfg) / 'audio'
    write = K['write']; f0, pitch, kind = cfg['Voice']; v = voice(cfg); tone = f0 * 4; pi2 = 2 * np.pi
    drop = lambda t, lo, hi, d: np.sin(sweep(lo + hi * np.exp(-t * 10))) * np.exp(-t * d)
    bubble = lambda t: sum(np.sin(sweep(260 * pitch + 90 * i + 900 * later(t, .05 * i))) * np.exp(-later(t, .05 * i) * 22) * (t >= .05 * i) for i in range(5))
    layer = {
        'bronze': lambda t: .4 * bronze(t, tone, 5), 'cannon': lambda t: .5 * noise(len(t), 60, 700) * np.exp(-t * 8),
        'orbit': lambda t: .3 * glass(t, tone * 2, decay=9) + .2 * np.sin(pi2 * tone * t + 3 * np.sin(pi2 * 40 * t)) * np.exp(-t * 9),
        'rail': lambda t: .6 * noise(len(t), 1500, 7000) * np.exp(-t * 16) + .5 * np.sin(sweep(2400 * np.exp(-t * 14) + 60)) * np.exp(-t * 7),
        'rapid': lambda t: .35 * np.sin(sweep(tone * (1 + 3 * np.exp(-t * 40)))) * np.exp(-t * 24), 'ooze': lambda t: .3 * bubble(t),
        'swirl': lambda t: .4 * noise(len(t), 200, 1500) * env(t, .12, .3) * (1 + .6 * np.sin(pi2 * 6 * t)), 'boom': lambda t: .8 * noise(len(t), 40, 420) * np.exp(-t * 4.5) + .2 * bubble(t),
        'whisper': lambda t: .5 * noise(len(t), 1800, 5200) * env(t, .1, .25) * (1 + .7 * np.sin(pi2 * 9 * t)), 'sun': lambda t: .3 * sum(np.sin(pi2 * tone * m * t) for m in (1, 1.25, 1.5)) * env(t, .05, .3),
        'needle': lambda t: .3 * np.sin(sweep(tone * 5 - tone * 1.5 * np.exp(-t * 6))) * env(t, .02, .3), 'glass': lambda t: .5 * glass(t, tone * 2.5, decay=5) + .3 * glass(later(t, .07), tone * 3.33, decay=6) * (t >= .07),
        'spectrum': lambda t: .35 * sum(glass(later(t, .045 * i), tone * 2 * m, decay=8) * (t >= .045 * i) for i, m in enumerate((1, 1.25, 1.5, 1.875))),
    }[kind]
    body = {'rapid': .25, 'glass': .3, 'needle': .35, 'spectrum': .35, 'sun': .4}.get(kind, 1)
    sec = {'rapid': .16, 'orbit': .28, 'cannon': .55, 'rail': .7, 'boom': .75, 'bronze': .7}.get(kind, .5)
    t = t_of(sec); write(f'{v}_fire', (body * drop(t, f0, 170 * pitch, 7) + layer(t)) * env(t, .003, .05), .8)
    t = t_of(min(.8, sec * 1.2)); write(f'{v}_impact', (body * .8 * drop(t, f0 * .8, 110 * pitch, 9) + .7 * layer(t) + .12 * glass(t, tone * 3, decay=12)) * env(t, .003, .06), .7)
    t = t_of(1.3); u = np.clip(t / .35, 0, 1); boom = later(t, .35); on = t >= .35      # inhale, then release
    write(f'{v}_special', .5 * np.sin(sweep(f0 + 420 * pitch * u ** 3)) * u ** 2 * ~on + on * (drop(boom, f0 * .7, 160 * pitch, 3.6) + .35 * bronze(boom, tone, 3) + np.roll(layer(t), int(.35 * 44100))), .9)
    t = t_of(1.6); write(f'{v}_materialization', .5 * np.sin(sweep(f0 * (1 + t))) * env(t, .5, .6) + sum(.45 * bronze(later(t, d), tone * m, 2.6) * (t >= d) for d, m in ((.1, 1), (.35, 1.5), (.6, 2), (.8, 3))) + .6 * layer(t), .85)
    t = t_of(1.2); write(f'{v}_ascension', sum(.5 * glass(later(t, d), tone * m * 2, decay=3.4) * (t >= d) for d, m in ((0, 1), (.1, 1.25), (.2, 1.5), (.32, 2))) + .5 * np.sin(sweep(f0 * (1 + .8 * t))) * env(t, .1, .5), .85)
    print('audio', cfg['Id'], flush=True)


CUES = {'fire': (.5, 'low', .09), 'impact': (.42, 'low', .16), 'special': (.8, 'medium', .8), 'materialization': (.9, 'medium', 1), 'ascension': (.85, 'medium', .8)}


def register_one(cfg, project, scene, objects, variables, setvar):
    ID = cfg['Id']; ART = folder(cfg); meta = json.loads((WORK / f'{ID}-meta.json').read_text(encoding='utf-8')); img = lambda p: rel(ART / p)
    resources = project['resources']['resources']; resources[:] = [r for r in resources if not r['name'].startswith(rel(ART) + '/')]
    for f in sorted(ART.rglob('*.png')): resources.append({'name': rel(f), 'file': rel(f), 'kind': 'image', 'smoothed': True, 'userAdded': True, 'metadata': ''})
    for f in sorted((ART / 'audio').glob('*.wav')):
        resources.append({'name': rel(f), 'file': rel(f), 'kind': 'audio', 'metadata': '', 'preloadAsSound': True, 'preloadAsMusic': False, 'preloadInCache': False, 'userAdded': True})

    def animation(name, image_):
        e = copy.deepcopy(objects['StarburstGhost']['animations'][0]); e['name'] = name; e['directions'][0]['sprites'][0]['image'] = image_; return e

    def use(obj, name, image_): a = objects[obj]['animations']; a[:] = [x for x in a if x['name'] != name] + [animation(name, image_)]

    tiers = [{'Cost': CONFIG['Costs'][i] if i else 0, 'Name': cfg['TierNames'][i], 'Description': cfg['Text'][i], **{k: s[i] for k, s in cfg['Stats'].items()}} for i in range(4)]
    spec = {'Kit': cfg['Kit'], 'FusionCost': cfg.get('Cost', CONFIG['Costs'][0]), 'Radius': 60, 'SafetyGap': 8, 'DisplayBase': True, 'AimDegreesPerSecond': 260, 'ProjectileSpeed': 0, 'Tiers': tiers}
    balance = unpack(variables['FusionEvolutionConfig']); balance['Towers'][ID] = spec; setvar('FusionEvolutionConfig', balance)
    sfx = next(c for c in variables['AudioConfig']['children'] if c['name'] == 'SFX')['children']; sound = {}
    for cue, (gain, group, gap) in CUES.items():
        f = ART / 'audio' / f'{voice(cfg)}_{cue}.wav'
        with wave.open(str(f)) as w: duration = round(w.getnframes() / w.getframerate(), 3)
        key = f'Fusion_{voice(cfg)}_{cue}'; sound[f'{voice(cfg)}_{cue}'] = key; quiet = .6 if cfg['Voice'][2] == 'rapid' and group == 'low' else 1
        sfx[:] = [c for c in sfx if c['name'] != key] + [pack(key, {'File': rel(f), 'Group': group, 'Gain': round(gain * quiet, 3), 'Duration': duration, 'Cooldown': gap, 'VaryPitch': group == 'low'})]
    effects_ = {f'AscendToE{t}': {'file': img(f'vfx/AscendToE{t}_{REV}.png'), 'frames': [[k * 192, 0, 192, 192] for k in range(8)], 'fps': 22, 'loop': False, 'origin': [96, 96], 'size': size} for t, size in ASCEND}
    style = {'scale': SCALE, 'shadow': img(f'shadow_{REV}.png'), 'projectiles': {}, 'sound': sound, 'effects': effects_, 'tiers': [],
             'gravity': {'unit': round(F / ORTHO * SCALE, 3), 'tint': cfg['Tint'], 'tint2': cfg['Tint2'], 'voice': voice(cfg), 'hum': bool(cfg.get('Hum')), 'beam': bool(cfg.get('Beam')),
                         'head': meta['tiers'][0]['head'], 'disc': img(f'vfx/Disc_{REV}.png'), 'vfx': {n: img(f'vfx/{n}_{REV}.png') for n in VFX}}}
    for t, m in enumerate(meta['tiers'], 1):
        clip = {'file': img(f'e{t}/layers_{REV}.png'), 'frames': [CELL['head' if m['head'] else 'blank']], 'fps': 8, 'loop': True, 'origin': [F // 2, F // 2], 'muzzles': [[m['muzzle']]]}
        style['tiers'].append({'name': f'E{t}', 'base': img(f'e{t}/base_{REV}.png'), 'pivot': [F // 2, F // 2], 'facing': -90, 'muzzles': [m['muzzle']], 'layers': m['layers'], 'hole': m['hole'],
                               'clips': {n: clip for n in ('Idle', 'AimReady', 'Charge', 'Firing')}})
    data = json.loads(unpack(variables['FusionEvolutionArt'])); data['towers'][ID] = style; setvar('FusionEvolutionArt', json.dumps(data, separators=(',', ':')))

    (a, b), (pa, pb) = cfg['Pair'], cfg['Builds']
    recipe = [{'Type': t, 'Path1': p[0], 'Path2': p[1], 'Label': f'{LABELS[t]} {p[0]}-{p[1]}'} for t, p in ((a, pa), (b, pb))]
    catalog = variables['FusionCatalog']['children']; catalog[:] = [r for r in catalog if unpack(r).get('Id') != ID]
    for i, r in enumerate(catalog): r['name'] = str(i)
    catalog.append(pack(str(len(catalog)), {'Id': ID, 'Name': cfg['Name'], 'Kind': cfg['Kind'], 'Animation': ID + '_E1', 'Hint': cfg['Hint'], 'Description': cfg['Text'][0], 'AdaptiveVariants': False,
                                            'Variants': [{'Id': f'{voice(cfg)}_{pa[0]}{pa[1]}_{pb[0]}{pb[1]}', 'Name': cfg['Name'], 'Recipe': recipe}]}))
    portraits = variables['IndexPortraitCatalog']['children']
    for t, m in enumerate(meta['tiers'], 1):
        anim, image_, pid = f'{ID}_E{t}', img(f'index/e{t}_portrait_{REV}.png'), ID if t == 1 else f'{ID}_E{t}'
        use('IndexShowcase', anim, image_); use('SelectedTowerPreview', anim, img(f'e{t}/panel_{REV}.png'))
        portraits[:] = [p for p in portraits if p['name'] != pid] + [pack(pid, {'Animation': anim, 'Image': image_, 'VisualBounds': m['bounds']})]
    use('StarburstGhost', ID, img(f'e1/preview_{REV}.png')); use('IndexTowerImage', ID + '_E1', img(f'index/e1_portrait_{REV}.png'))
    if 'PoisonDamage' in cfg['Stats']:                           # poison shows Nebula Bloom's own status icon
        plain = next(x for x in objects['NebulaPoisonIcon']['animations'] if x['name'] == 'Poison'); use('NebulaPoisonIcon', ID, plain['directions'][0]['sprites'][0]['image'])
    foot = variables['TowerFootprints']['children']
    foot[:] = [c for c in foot if c['name'] != ID] + [pack(ID, {'AnchorX': .5, 'AnchorY': .5, 'Height': 64, 'Width': 64, 'Radius': 60, 'SafetyGap': 8, 'RenderScale': 1})]
    fields = {n: 0 for n in ('TowerId', 'PurchasePrice', 'TotalInvestment', 'DamageDealt', 'Damage', 'AttackRange', 'AttackInterval', 'ProjectileSpeed', 'CurrentDamage', 'CurrentRange', 'CurrentAttackInterval',
                             'CurrentProjectileSpeed', 'SellValue', 'FootprintX', 'FootprintY', 'FootprintRadius', 'FootprintOffsetX', 'FootprintOffsetY', 'TargetId', 'ShotCounter', 'TurretFacing', 'RampBonus')}
    fields.update(TowerType=ID, TowerName=cfg['Name'], EvolutionTier=1, EvolutionPhase='Idle')
    files = [img(f'e{t}/{n}_{REV}.png') for t in (1, 2, 3, 4) for n in ('base', 'layers')] + [style['shadow'], style['gravity']['disc'], *style['gravity']['vfx'].values()] + [e['file'] for e in effects_.values()]
    for name, anims, vars_ in ((ID, [(f'E{t}', img(f'e{t}/preview_{REV}.png')) for t in (1, 2, 3, 4)], fields), (ID + 'ArtSource', [(f'Atlas_{i:02}', p) for i, p in enumerate(files)], {})):
        obj = copy.deepcopy(objects['StarburstGhost'])
        obj.update(name=name, persistentUuid=str(uuid.uuid5(uuid.NAMESPACE_URL, 'starfall-bastion/' + name)), variables=[pack(k, v) for k, v in vars_.items()], animations=[animation(n, i) for n, i in anims])
        scene['objects'][:] = [o for o in scene['objects'] if o['name'] != name] + [obj]; objects[name] = obj
    place = next(f for f in scene['objectsFolderStructure']['children'] if f.get('folderName') == 'GRAVITY SPIRE'); have = {c.get('objectName') for c in place['children']}
    place['children'] += [{'objectName': n} for n in (ID, ID + 'ArtSource') if n not in have]
    print('registered', ID, '=', recipe[0]['Label'], '+', recipe[1]['Label'])


def register(only=None):
    project, scene = read('Tower Defense.json'), read('layouts/game-scene.json')
    objects = {o['name']: o for o in scene['objects']}; variables = {v['name']: v for v in scene['variables']}

    def setvar(name, value): i = scene['variables'].index(variables[name]); variables[name] = scene['variables'][i] = pack(name, value)
    for cfg in CONFIG['Towers']:
        if not only or cfg['Id'] == only: register_one(cfg, project, scene, objects, variables, setvar)
    mapping = read('tools/source-mapping.json')
    if not any(m[2] == RUNTIME for m in mapping):
        init = scene['events'][0]['events']; mapping.append([0, [len(init)], RUNTIME])
        init.append({'type': 'BuiltinCommonInstructions::JsCode', 'parameterObjects': '', 'useStrict': True, 'inlineCode': (ROOT / 'tools' / RUNTIME).read_text(encoding='utf-8').splitlines()})
    save('Tower Defense.json', project); save('layouts/game-scene.json', scene); save('tools/source-mapping.json', mapping)


if __name__ == '__main__':
    args = sys.argv[1:]; only = args[args.index('--only') + 1] if '--only' in args else None
    flags = {a for a in args if a.startswith('--') and a != '--only'} or {'--art', '--audio', '--register'}
    for cfg in CONFIG['Towers']:
        if only and cfg['Id'] != only: continue
        if '--render' in flags:
            for view, samples in (('layers', 64), ('hero', 128)):
                subprocess.run(['D:/blender.exe', '-b', '--factory-startup', '--python', str(POST / 'gravity_fusion.py'), '--', '--out', str(WORK), '--tower', cfg['Id'], '--views', view, '--samples', str(samples)], check=True)
        if '--art' in flags: art(cfg)
        if '--audio' in flags: audio(cfg)
    if '--register' in flags: register(only)
