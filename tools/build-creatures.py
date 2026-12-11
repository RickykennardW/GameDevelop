"""Build the Chapter 2-5 creatures (Tidelands, Aethergrove, Frostvoid, Celestial Nexus) into the game. Idempotent, in place, no backups.

    python tools/build-creatures.py                  render every chapter with Blender, then compose and register
    python tools/build-creatures.py --renders DIR    compose from existing renders (creatures_*.py --out DIR)
    python tools/build-creatures.py --data-only      keep the sprites, refresh data, waves and texts only
    python tools/build-campaign.py; python tools/embed-free-placement.py      publish the waves to the scenes

Identity and text come from tools/creatures.json. Combat stats are copied from the reference enemy in EnemyTypes, never typed here.
Writes assets/enemies/<chapter>/<Id>_{Down,Up,Left,Right}.png (pixel art sheets, one row per animation), <Id>_Portrait.png and
<Id>_Icon.png; registers the resources, EnemyTypes, MonsterPortraitConfig, EnemyHPBarConfig, the EnemyVariantConfig types
(chapter particles, hit sparks, death bursts), CreatureConfig (read by tools/creature-runtime.js), the Archive portrait animations,
one invisible logical animation per creature, and the campaign waves (tools/campaign_roster.py).
The Chapter 1 and Nova Wisp locks are checked before and after.
"""
import copy, importlib.util, json, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageEnhance

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import campaign_roster
from pixel_art import ICON_PIXEL, PIXEL, PORTRAIT_PIXEL, make_palette, pixelate, snap_box

_s = importlib.util.spec_from_file_location('squire', ROOT / 'tools/build-jack-squire.py'); squire = importlib.util.module_from_spec(_s); _s.loader.exec_module(squire)
to_var, put_var, child, visual_bounds = squire.to_var, squire.put_var, squire.child, squire.visual_bounds
SPEC = campaign_roster.SPEC
ROWS = ['Idle', 'Move', 'Hit', 'Death', 'Skill']   # sheet rows, top to bottom
DIRS = ['Down', 'Up', 'Left', 'Right']
SHEET_SCALE = PIXEL / SPEC['WorldPixel']     # sheet pixels per world pixel


def locks():
    for f in ('check-nova-lock.py', 'check-chapter1-lock.py'):
        r = subprocess.run([sys.executable, str(ROOT / 'tools' / f)], capture_output=True, text=True)
        if r.returncode: raise SystemExit(f + ': ' + r.stdout + r.stderr)
        print(r.stdout.strip())


def value(v):
    if v.get('type') == 'structure': return {c['name']: value(c) for c in v['children']}
    if v.get('type') == 'array': return [value(c) for c in v['children']]
    return v.get('value')


def render(dst):
    blender = json.loads((ROOT / 'ArtSource/Tools/BlenderPipeline/pipeline_config.json').read_text())['blenderExecutable']
    for ch in SPEC['Chapters'].values():
        r = subprocess.run([blender, '-b', '--factory-startup', '--python', str(ROOT / 'ArtSource/Blender/Tools/procedural' / ch['Source']), '--', '--out', str(dst), '--save'], capture_output=True, text=True)
        if 'ROSTER RENDER DONE' not in r.stdout: raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])


def bbox(im, a=40): return im.getchannel('A').point(lambda v: 255 if v > a else 0).getbbox()


def compose(c, src):
    """Pixel sheets for one creature. All creatures share one art pixel size; their world size comes from the role."""
    ch, role = SPEC['Chapters'][str(c['Chapter'])], SPEC['Roles'][c['Reference']]; folder = f"assets/enemies/{ch['Folder']}"
    (ROOT / folder).mkdir(parents=True, exist_ok=True); src = src / c['Id']; meta = json.loads((src / 'meta.json').read_text()); modes = meta['frames']; assert list(modes) == ROWS[:len(modes)]
    frames = {(d, m, f): Image.open(src / f'{d}_{m}_{f}.png').convert('RGBA') for d in DIRS for m, n in modes.items() for f in range(n)}
    frames = {k: ImageEnhance.Brightness(im).enhance(ch['Light']) for k, im in frames.items()}      # readable on the dark roads
    size = lambda im: ((b := bbox(im))[2] - b[0]) * (b[3] - b[1])
    measured = float(np.mean([size(frames[(d, 'Idle', 0)]) ** .5 for d in DIRS])); k = role['Size'] * SHEET_SCALE / measured
    cell = round(meta['cell'] * k); frames = {key: im.resize((cell, cell), Image.LANCZOS) for key, im in frames.items()}
    pal = make_palette([im for (d, m, f), im in frames.items() if f % 2 == 0], ch['Accents'])
    cols, views = max(modes.values()), {}
    for d in DIRS:
        box = [cell, cell, 0, 0]
        for (dd, _, _), im in frames.items():
            b = bbox(im, 6) if dd == d else None
            if b: box = [min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3])]
        box = snap_box([max(0, box[0] - 3), max(0, box[1] - 3), min(cell, box[2] + 3), min(cell, box[3] + 3)], (cell, cell)); cw, hh = box[2] - box[0], box[3] - box[1]
        atlas = Image.new('RGBA', (cw * cols, hh * len(modes)), (0, 0, 0, 0))
        for r, (m, n) in enumerate(modes.items()):
            for f in range(n): atlas.alpha_composite(pixelate(frames[(d, m, f)].crop(box), PIXEL, pal, cover=.3), (f * cw, r * hh))
        name = f"{folder}/{c['Id']}_{d}.png"; atlas.save(ROOT / name, optimize=True)
        views[d] = {'Image': name, 'CellWidth': cw, 'CellHeight': hh, 'Anchor': [round((meta['pivot'][0] * cell - box[0]) / cw, 4), round((meta['pivot'][1] * cell - box[1]) / hh, 4)]}
    files = {}
    for kind, px, art in (('portrait', 256, PORTRAIT_PIXEL), ('icon', 128, ICON_PIXEL)):
        im = Image.open(src / f'{kind}.png').convert('RGBA').resize((px, px), Image.LANCZOS); files[kind] = f"{folder}/{c['Id']}_{kind.title()}.png"
        pixelate(im, art, make_palette([im], ch['Accents']), cover=.3).save(ROOT / files[kind], optimize=True)
    top = min(bbox(frames[(d, 'Idle', 0)])[1] for d in DIRS); wide = float(np.mean([(b := bbox(frames[(d, 'Idle', 0)]))[2] - b[0] for d in DIRS]))
    return {'Views': views, 'Frames': modes, 'Portrait': files['portrait'], 'Icon': files['icon'],
            'Height': round((meta['pivot'][1] * cell - top) / SHEET_SCALE, 1), 'Width': round(wide / SHEET_SCALE, 1)}


def animation(name, image):
    with Image.open(ROOT / image) as im: w, h = im.size
    sprite = {'hasCustomCollisionMask': True, 'image': image, 'points': [], 'originPoint': {'name': 'origine', 'x': 0, 'y': 0}, 'centerPoint': {'automatic': True, 'name': 'centre', 'x': 0, 'y': 0},
              'customCollisionMask': [[{'x': 0, 'y': 0}, {'x': w, 'y': 0}, {'x': w, 'y': h}, {'x': 0, 'y': h}]]}
    return {'name': name, 'useMultipleDirections': False, 'directions': [{'looping': False, 'timeBetweenFrames': .1, 'sprites': [sprite]}]}


def main():
    locks(); sp, pp = ROOT / 'layouts/game-scene.json', ROOT / 'Tower Defense.json'
    scene = json.loads(sp.read_text(encoding='utf-8')); variables = scene['variables']; byname = {v['name']: v for v in variables}
    if '--data-only' in sys.argv: built = {k: {f: v[f] for f in ('Views', 'Frames', 'Portrait', 'Icon', 'Height', 'Width')} for k, v in value(byname['CreatureConfig'])['Types'].items()}
    elif '--renders' in sys.argv: src = Path(sys.argv[sys.argv.index('--renders') + 1]); built = {c['Id']: compose(c, src) for c in SPEC['Creatures']}
    else:
        with tempfile.TemporaryDirectory(prefix='creatures-') as tmp: render(tmp); built = {c['Id']: compose(c, Path(tmp)) for c in SPEC['Creatures']}

    types = value(byname['EnemyTypes']); golem = value(byname['VoidGolemConfig'])
    campaign = json.loads((ROOT / 'tools/campaign-config.json').read_text(encoding='utf-8')); changed = campaign_roster.apply(campaign, types); campaign_roster.check(campaign)
    first = {}
    for level in campaign['Levels']:
        for w in level['Waves']:
            for t in w['Enemies']: first.setdefault(t, level['Id'])

    portraits, bars, variant = byname['MonsterPortraitConfig'], child(byname['EnemyHPBarConfig'], 'Types'), child(byname['EnemyVariantConfig'], 'Types')
    objects = {o['name']: o for o in scene['objects']}; enemy, idx = objects['Enemy'], objects['IndexMonsterImage']; ids = [c['Id'] for c in SPEC['Creatures']]
    scale = value(byname['ChapterMaps'])['Scale']['EnemyVisualMultiplier']
    for o in (enemy, idx): o['animations'] = [a for a in o['animations'] if a['name'].rsplit('Idle_', 1)[0] not in ids]
    config = {}
    for c in SPEC['Creatures']:
        cid, ref, b = c['Id'], c['Reference'], built[c['Id']]; base, role, elite = types[ref], SPEC['Roles'][ref], ref == 'VoidGolem'
        skill = SPEC['Chapters'][str(c['Chapter'])]['Skill']
        entry = {'Name': c['Name'], 'Role': c['Title'], 'Description': c['Description'], 'Hint': c['Hint'], 'Chapter': c['Chapter'], 'Reference': ref,
                 'SpecialAbility': skill if elite else 'None', 'FirstAppearance': 'STAGE ' + first[cid], 'MinimumWave': 9999,
                 **{k: base[k] for k in ('HP', 'Armor', 'Speed', 'Reward')}, 'Scale': 1, 'Tint': '255;255;255', 'Animation': cid + 'Idle_Down', 'AnimationPrefix': cid}
        if elite: entry['Classification'] = 'Elite'
        put_var(byname['EnemyTypes']['children'], to_var(cid, entry))
        put_var(portraits['children'], to_var(cid, {'Animation': cid + 'Idle_Down', 'Image': b['Portrait'], 'VisualBounds': visual_bounds(ROOT / b['Portrait']), 'Icon': b['Icon'], 'IconBounds': visual_bounds(ROOT / b['Icon'])}))
        ground = 14 if elite else 10                                           # feet below the route centre, like Jack and his Squire
        put_var(bars['children'], to_var(cid, {'HeadOffset': round((b['Height'] - ground) * scale + 5), 'Width': next(value(x) for x in bars['children'] if x['name'] == ref)['Width']}))
        put_var(variant['children'], to_var(cid, 'creature'))
        config[cid] = {'Chapter': c['Chapter'], 'Reference': ref, 'Logical': role['Logical'], 'Ground': ground, **b, 'Durations': SPEC['Durations'][ref]}
        enemy['animations'].append(animation(cid + 'Idle_Down', b['Icon'])); a = animation(cid + 'Idle_Down', b['Portrait']); a['directions'][0]['sprites'][0].update(hasCustomCollisionMask=False, customCollisionMask=[]); idx['animations'].append(a)
    put_var(variables, to_var('CreatureConfig', {'NovaWisp': campaign_roster.NOVA, 'NovaWispLevels': SPEC['NovaWispLevels'], 'SheetScale': SHEET_SCALE, 'AppearDuration': .45,
                                                 'Archive': SPEC['ArchiveChapters'], 'RoleOrder': list(SPEC['Roles']), 'Rows': ROWS,   # arrays: GDevelop sorts structure keys by name
                                                 'Roles': {k: v['Label'] for k, v in SPEC['Roles'].items()},
                                                 'Chapters': {k: {f: v[f] for f in ('Key', 'Glow', 'Accent', 'Deep', 'Skill')} for k, v in SPEC['Chapters'].items()}, 'Types': config}))

    project = json.loads(pp.read_text(encoding='utf-8')); res = project['resources']['resources']; have = {r['name'] for r in res}
    for b in built.values():
        for f in [v['Image'] for v in b['Views'].values()] + [b['Portrait'], b['Icon']]:
            if f not in have: res.append({'file': f, 'kind': 'image', 'metadata': '', 'name': f, 'smoothed': True, 'userAdded': True})
    pp.write_text(json.dumps(project, indent=2, ensure_ascii=False) + '\n', encoding='utf-8'); sp.write_text(json.dumps(scene, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    (ROOT / 'tools/campaign-config.json').write_text(json.dumps(campaign, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    locks(); print('Creatures built:', len(built), '| waves rewritten:', changed or 'already current')
    for k, b in built.items(): print(f"  {k:20} {b['Width']:>6} x {b['Height']} world px, cell {b['Views']['Down']['CellWidth']}x{b['Views']['Down']['CellHeight']}")


if __name__ == '__main__': main()
