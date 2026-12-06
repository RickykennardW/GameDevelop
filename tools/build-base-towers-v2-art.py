"""Install the Solar-Prism-style redesign (V2) of Star Cannon and Nebula Bloom, plus the new shop-card icons.

    python tools/build-base-towers-v2-art.py --render     # Blender: 27 states x rig layers per tower + hero shots
    python tools/build-base-towers-v2-art.py --install    # pack atlases, rewrite rig configs, register resources

Source: ArtSource/Blender/Tools/procedural/base_towers_v2.py (--views layers / hero). Renders are working files and
live outside the project (D:/GameDev/.gd-validation/base-towers-v2), like the other Blender intermediates.

Runs after tools/build-nova-spike.py and tools/build-nebula-bloom.py, which own every other part of the two towers
(gameplay config, projectiles, VFX, upgrade icons). Re-running either of them restores the old artwork; run this again
afterwards. The old atlases stay registered and on disk (nothing is deleted); only the rig configs stop using them.

Star Cannon rig (tools/star-cannon-runtime.js): 88-unit canvas, 4 px per unit. Each state gets its own kit atlas with
Base / Chassis (housing) / Barrel (muzzle 0) and a second kit '<key>_r' for the right-hand barrel (muzzle 1).
Nebula Bloom rig (tools/nebula-bloom-runtime.js): 128-unit canvas, 3 px per unit. Base (static petals), Head (inner
flower, turns to aim and pumps on fire) and Core (pulsing orb).
"""
import copy, json, math, os, runpy, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
GEN = ROOT / 'ArtSource/Blender/Tools/procedural/base_towers_v2.py'
POST = ROOT / 'ArtSource/Blender/Tools/procedural'
RENDERS = Path(os.environ.get('GD_VALIDATION_HOME', 'D:/GameDev/.gd-validation')) / 'base-towers-v2'
BLENDER = os.environ.get('BLENDER', 'D:/blender.exe')
STATES = [(a, b) for a in range(6) for b in range(6) if not (a >= 3 and b >= 3)]
SC_DIR, NB_DIR = 'assets/towers/star_cannon/v2', 'assets/towers/nebula_bloom/v2'
SHOP_DIR = 'assets/ui/shop'
finish = runpy.run_path(str(POST / 'solar_prism_post.py'))['finish']


def read(p): return json.loads((ROOT / p).read_text(encoding='utf-8-sig'))
def save(p, d): (ROOT / p).write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
def pack(name, x):
    if isinstance(x, dict): return dict(name=name, type='structure', children=[pack(k, v) for k, v in x.items()])
    if isinstance(x, list): return dict(name=name, type='array', children=[pack(str(i), v) for i, v in enumerate(x)])
    return dict(name=name, type='boolean' if isinstance(x, bool) else 'string' if isinstance(x, str) else 'number', value=x)
def unpack(v):
    if v['type'] == 'structure': return {c['name']: unpack(c) for c in v.get('children', [])}
    if v['type'] == 'array': return [unpack(c) for c in v.get('children', [])]
    return v.get('value')


def blender(*args):
    cmd = [BLENDER, '-b', '--factory-startup', '--python', str(GEN), '--', *args]
    r = subprocess.run(cmd, capture_output=True, text=True)
    done = r.stdout.count('BT2_DONE')
    if r.returncode or not done: raise SystemExit(f'Blender failed ({args}):\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}')
    return done


def render():
    (RENDERS / 'layers').mkdir(parents=True, exist_ok=True); (RENDERS / 'hero').mkdir(parents=True, exist_ok=True)
    keys = [f'{a}_{b}' for a, b in STATES]
    jobs = [('star', ','.join(keys[i::3]), '352') for i in range(3)] + [('nebula', ','.join(keys[i::2]), '384') for i in range(2)]
    with ThreadPoolExecutor(5) as ex:
        n = sum(ex.map(lambda j: blender('--tower', j[0], '--out', str(RENDERS / 'layers'), '--state', j[1],
                                         '--views', 'layers', '--samples', '64', '--size', j[2]), jobs))
        n += sum(ex.map(lambda t: blender('--tower', t, '--out', str(RENDERS / 'hero'), '--state', '0_0',
                                          '--views', 'hero', '--samples', '128'), ('star', 'nebula', 'prism')))
    print('rendered', n, 'images into', RENDERS)


def layer(prefix, key, name):
    """Painted finish + outline (Solar Prism's post pass), cropped to its alpha box. Returns (image, box) or None."""
    src = RENDERS / 'layers' / f'{prefix}_{key}_{name}.png'
    if not src.exists(): return None
    tmp = RENDERS / 'finished' / src.name; tmp.parent.mkdir(exist_ok=True)
    finish(src, tmp, 0 if prefix == 'NB' and name != 'base' else 2, 2, 0)   # Nebula's inner flower: Freestyle lines only, no halo
    im = Image.open(tmp).convert('RGBA'); bb = im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    return (im, im.crop(bb), bb) if bb else None


def atlas(crops):
    """Pack crops left to right with a 2 px gutter. Returns the atlas and each crop's [x, y, w, h]."""
    w = sum(c.width + 2 for c in crops); h = max(c.height for c in crops)
    out = Image.new('RGBA', (w, h)); x = 0; frames = []
    for c in crops: out.alpha_composite(c, (x, 0)); frames.append([x, 0, c.width, c.height]); x += c.width + 2
    return out, frames


def hull(points):
    pts = sorted(set(points))
    def cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for q in pts:
        while len(lo) > 1 and cross(lo[-2], lo[-1], q) <= 0: lo.pop()
        lo.append(q)
    for q in reversed(pts):
        while len(up) > 1 and cross(up[-2], up[-1], q) <= 0: up.pop()
        up.append(q)
    return lo[:-1] + up[:-1]


def alpha_points(im, step=4):
    a = im.getchannel('A'); w, h = im.size
    return [(x, y) for y in range(0, h, step) for x in range(0, w, step) if a.getpixel((x, y)) > 40]


def install_star(project, scene, resources, objects):
    var = {v['name']: v for v in scene['variables']}; comp = unpack(var['StarComponentConfig'])
    out = ROOT / SC_DIR; out.mkdir(parents=True, exist_ok=True); sheet = []
    for a, b in STATES:
        key = f'{a}_{b}'; L = {n: layer('SC', key, n) for n in ('base', 'housing', 'barrel0', 'barrel1')}
        assert L['base'] and L['housing'] and L['barrel0'] and bool(L['barrel1']) == (b >= 3), key
        names = [n for n in ('base', 'housing', 'barrel0', 'barrel1') if L[n]]
        im, frames = atlas([L[n][1] for n in names]); f = dict(zip(names, frames))
        file = f'{SC_DIR}/SC_{key}_parts.png'; im.save(ROOT / file, optimize=True)
        kit, kit_r = 'v2_' + key, 'v2_' + key + '_r'
        comp['Kits'][kit] = {'Image': file, 'Frames': {'Base': f['base'], 'Chassis': f['housing'], 'Barrel': f['barrel0']}}
        if 'barrel1' in f: comp['Kits'][kit_r] = {'Image': file, 'Frames': {'Barrel': f['barrel1']}}
        rect = lambda n: [round(v / 4, 3) for v in (L[n][2][0], L[n][2][1], L[n][2][2] - L[n][2][0], L[n][2][3] - L[n][2][1])]
        parts = [{'Kit': kit, 'Slot': 'Chassis', 'Rect': rect('housing'), 'Role': 'Housing'},
                 {'Kit': kit, 'Slot': 'Barrel', 'Rect': rect('barrel0'), 'Role': 'Barrel0'}]
        if 'barrel1' in f: parts.append({'Kit': kit_r, 'Slot': 'Barrel', 'Rect': rect('barrel1'), 'Role': 'Barrel1'})
        barrels = [p['Rect'] for p in parts[1:]]
        muzzles = [[round((x + w / 2) / 88, 5), round((y + 1.5) / 88, 5)] for x, y, w, h in barrels]
        pts = [(x / 352, y / 352) for n in names[1:] for x, y in alpha_points(L[n][0])]
        turret_hull = [[round(x, 4), round(y, 4)] for x, y in hull(pts)]
        assert max(math.hypot((x - .5) * 88, (y - .5) * 88) for x, y in turret_hull) < 46, key
        for mx, my in muzzles: assert 30 < (.5 - my) * 88 and math.hypot((mx - .5) * 88, (my - .5) * 88) <= 46, key
        st = comp['States'][key]
        st.update(BaseKit=kit, BaseRect=rect('base'), Parts=parts)
        st['Turret'].update(Muzzles=muzzles, MuzzleFacing=[-90] * len(muzzles), Hull=turret_hull)
        # Full composite with the same name the shop, placement ghost, Index and upgrade icons already use.
        full = Image.new('RGBA', (352, 352))
        for n in names: full.alpha_composite(L[n][0])
        full.save(ROOT / f'assets/towers/star_cannon/nova_spike/states/SC_{key}.png', optimize=True); sheet.append((key, full))
    var['StarComponentConfig'].update(pack('StarComponentConfig', comp))
    base = objects['StarCannonBaseVisual']; template = base['animations'][0]
    base['animations'] = [x for x in base['animations'] if not x['name'].startswith('NovaKit_v2_')]
    for k in sorted({p['Kit'] for s in comp['States'].values() for p in s['Parts']} | {s.get('BaseKit') for s in comp['States'].values()}):
        if k and k.startswith('v2_') and not k.endswith('_r'):
            an = copy.deepcopy(template); an['name'] = 'NovaKit_' + k; an['directions'][0]['sprites'] = an['directions'][0]['sprites'][:1]
            an['directions'][0]['sprites'][0]['image'] = comp['Kits'][k]['Image']; base['animations'].append(an)
    return sheet


def install_nebula(project, scene, resources, objects):
    var = {v['name']: v for v in scene['variables']}; cfg = unpack(var['NebulaBloomConfig'])
    out = ROOT / NB_DIR; out.mkdir(parents=True, exist_ok=True); sheet = []
    for a, b in STATES:
        key = f'{a}_{b}'; L = {n: layer('NB', key, n) for n in ('base', 'head', 'core')}
        assert all(L.values()), key
        im, frames = atlas([L[n][1] for n in ('base', 'head', 'core')])
        file = f'{NB_DIR}/NB_{key}_parts.png'; im.save(ROOT / file, optimize=True)
        name = 'NBv2_' + key; cfg['Atlases'][name] = {'Image': file, 'Frames': frames}
        parts = []
        for i, (n, group) in enumerate((('base', 'Base'), ('head', 'Head'), ('core', 'Core'))):
            l, t, r, btm = L[n][2]
            parts.append({'Atlas': name, 'Frame': i, 'Group': group, 'X': round((l + r) / 6, 3), 'Y': round((t + btm) / 6, 3),
                          'Size': round(max(r - l, btm - t) / 3, 3), 'Angle': 0})
        cfg['States'][key]['Parts'] = parts
        full = Image.new('RGBA', (384, 384))
        for n in ('base', 'head', 'core'): full.alpha_composite(L[n][0])
        small = full.resize((128, 128), Image.Resampling.LANCZOS)
        small.save(ROOT / cfg['States'][key]['Image'], optimize=True); sheet.append((key, full))
    var['NebulaBloomConfig'].update(pack('NebulaBloomConfig', cfg))
    src = objects['NebulaBloomArtSource']; template = src['animations'][0]
    src['animations'] = [x for x in src['animations'] if not x['name'].startswith('NBv2_')]
    for name, at in cfg['Atlases'].items():
        if name.startswith('NBv2_'):
            an = copy.deepcopy(template); an['name'] = name; an['directions'][0]['sprites'][0]['image'] = at['Image']; src['animations'].append(an)
    return sheet


def install_shop(objects):
    icon = runpy.run_path(str(POST / 'shop_icon_post.py'))['icon']
    (ROOT / SHOP_DIR).mkdir(parents=True, exist_ok=True)
    anim = {'SC': 'StarCannonTower', 'NB': 'NB_Portrait', 'SP': 'SP_Portrait'}
    for prefix, name in anim.items():
        file = f'{SHOP_DIR}/{prefix}_ShopIcon.png'; icon(RENDERS / 'hero' / f'{prefix}_0_0_hero.png', ROOT / file, prefix, 512)
        an = next(a for a in objects['TileType_Button']['animations'] if a['name'] == name)
        for sp in an['directions'][0]['sprites']: sp['image'] = file


def contact_sheet(rows, file):
    C = 150; sheet = Image.new('RGB', (9 * C, 6 * C + 30), (24, 18, 40)); d = ImageDraw.Draw(sheet)
    for r, (title, items) in enumerate(rows):
        d.text((8, r * (3 * C) + 2), title, fill=(230, 215, 255))
        for i, (key, im) in enumerate(items):
            x, y = i % 9 * C, r * 3 * C + 14 + i // 9 * C
            t = im.resize((C - 10, C - 10), Image.Resampling.LANCZOS); sheet.paste(t, (x + 5, y + 5), t)
            d.text((x + 6, y + 4), key.replace('_', '-'), fill=(222, 197, 142))
    sheet.save(file)


def install():
    project = read('Tower Defense.json'); scene = read('layouts/game-scene.json')
    resources = project['resources']['resources']; objects = {o['name']: o for o in scene['objects']}
    sc = install_star(project, scene, resources, objects); nb = install_nebula(project, scene, resources, objects); install_shop(objects)
    have = {r['name'] for r in resources}
    for folder in (SC_DIR, NB_DIR, SHOP_DIR):
        for p in sorted((ROOT / folder).glob('*.png')):
            rel = p.relative_to(ROOT).as_posix()
            if rel not in have: resources.append({'name': rel, 'file': rel, 'kind': 'image', 'smoothed': True, 'userAdded': True, 'metadata': ''})
    save('Tower Defense.json', project); save('layouts/game-scene.json', scene)
    (ROOT / 'validation').mkdir(exist_ok=True)
    contact_sheet([('STAR CANNON V2 - 27 STATES', sc), ('NEBULA BLOOM V2 - 27 STATES', nb)], ROOT / 'validation/Base_Towers_V2_States.png')
    print('installed: Star Cannon', len(sc), 'states, Nebula Bloom', len(nb), 'states, 3 shop icons')


if __name__ == '__main__':
    if '--render' in sys.argv: render()
    if '--install' in sys.argv: install()
