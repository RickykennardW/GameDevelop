"""Build the VANGUARD SQUIRE (Jack's own summoned troop, Chapter 1) from its Blender source into the game (idempotent, in place).

    python tools/build-jack-squire.py                 render with Blender into a temporary folder, then compose and register
    python tools/build-jack-squire.py --renders DIR   compose from an existing render folder (jack_squire.py --out DIR)

Writes (new files only):
    assets/enemies/jack_squire/JackSquire_{Down,Up,Left,Right}.png   4 rows (Idle Move Hit Death) x 4 frames, uniform cells
    assets/enemies/jack_squire/JackSquire_Portrait.png
Registers the image resources, Enemy animations JackSquire<Mode>_<Dir> (invisible logical hitbox, drawn by tools/jack-runtime.js),
IndexMonsterImage JackSquireIdle_Down, EnemyTypes.JackSquire, MonsterPortraitConfig.JackSquire, EnemyHPBarConfig.Types.JackSquire
and the JackSquireConfig scene variable, and points JackConfig.Summon.Troops (and tools/jack-config.json) at the squire.
"""
import copy, json, shutil, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DIRS = ['Down', 'Up', 'Left', 'Right']
MODES = ['Idle', 'Move', 'Hit', 'Death']
OUT = 'assets/enemies/jack_squire'
PIVOT = (0.5, 0.74)
TYPE = 'JackSquire'
ENEMY_TYPE = {
    'Name': 'Vanguard Squire',
    'Role': "Jack's Summoned Troop",
    'Hint': 'A card-marked soldier steps out of a crimson portal. Only a master of the cards commands them.',
    'Classification': 'Summoned',
    'SpecialAbility': 'None',
    'FirstAppearance': 'SUMMONED TROOP (ORIGIN UNKNOWN)',
    'DiscoverOn': 'Summon',
    'MinimumWave': 9999,
    'HP': 130, 'Armor': 6, 'Speed': 76, 'Reward': 3,
    'Scale': 1, 'Tint': '255;255;255',
}
RUNTIME = {'Type': TYPE, 'Modes': MODES, 'LogicalSize': 44, 'RenderSize': 128, 'IdleDuration': 1.2, 'MoveDuration': .7,
           'HitDuration': .18, 'DeathDuration': .9, 'EmergeDuration': .45}


def render(dst):
    blender = json.loads((ROOT / 'ArtSource/Tools/BlenderPipeline/pipeline_config.json').read_text())['blenderExecutable']
    r = subprocess.run([blender, '-b', '--factory-startup', '--python', str(ROOT / 'ArtSource/Blender/Tools/procedural/jack_squire.py'), '--', '--out', str(dst), '--save'], capture_output=True, text=True)
    if 'SQUIRE RENDER DONE' not in r.stdout: raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])


def compose(src):
    (ROOT / OUT).mkdir(parents=True, exist_ok=True); views = {}
    for d in DIRS:
        frames = {(m, f): Image.open(src / f'{d}_{m}_{f}.png').convert('RGBA') for m in MODES for f in range(4)}
        cell = next(iter(frames.values())).size; box = [cell[0], cell[1], 0, 0]
        for im in frames.values():
            b = im.getchannel('A').point(lambda a: 255 if a > 6 else 0).getbbox()
            if b: box = [min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3])]
        box = [max(0, box[0] - 4), max(0, box[1] - 4), min(cell[0], box[2] + 4), min(cell[1], box[3] + 4)]
        cw, ch = box[2] - box[0], box[3] - box[1]
        atlas = Image.new('RGBA', (cw * 4, ch * len(MODES)), (0, 0, 0, 0))
        for r, m in enumerate(MODES):
            for f in range(4): atlas.alpha_composite(frames[(m, f)].crop(box), (f * cw, r * ch))
        name = f'{OUT}/JackSquire_{d}.png'; atlas.save(ROOT / name, optimize=True)
        views[d] = {'Image': name, 'CellWidth': cw, 'CellHeight': ch, 'Columns': 4,
                    'Anchor': [round((PIVOT[0] * cell[0] - box[0]) / cw, 4), round((PIVOT[1] * cell[1] - box[1]) / ch, 4)]}
    Image.open(src / 'portrait.png').convert('RGBA').resize((256, 256), Image.LANCZOS).save(ROOT / f'{OUT}/JackSquire_Portrait.png', optimize=True)
    return views


def visual_bounds(path):
    """[left, top, width, height] of the portrait's visible pixels (alpha >= 8), as tools/validate-project.py checks."""
    a = Image.open(path).convert('RGBA').getchannel('A').point(lambda v: 255 if v >= 8 else 0); l, t, r, b = a.getbbox(); return [l, t, r - l, b - t]


def to_var(name, value):
    if isinstance(value, dict): return {'folded': True, 'name': name, 'type': 'structure', 'children': [to_var(k, v) for k, v in value.items()]}
    if isinstance(value, list): return {'folded': True, 'name': name, 'type': 'array', 'children': [to_var('', v) for v in value]}
    if isinstance(value, bool): return {'name': name, 'type': 'boolean', 'value': value}
    if isinstance(value, (int, float)): return {'name': name, 'type': 'number', 'value': value}
    return {'name': name, 'type': 'string', 'value': value}


def strip_names(v):
    if v.get('name') == '': v.pop('name')
    for c in v.get('children', []): strip_names(c)
    return v


def put_var(container, var):
    strip_names(var); old = next((i for i, v in enumerate(container) if v.get('name') == var['name']), None)
    if old is None: container.append(var)
    else: container[old] = var


def child(var, name):
    return next(c for c in var['children'] if c.get('name') == name)


def main():
    lock = subprocess.run([sys.executable, str(ROOT / 'tools/check-nova-lock.py')], capture_output=True, text=True)
    if lock.returncode: raise SystemExit('Nova Wisp lock broken: ' + lock.stdout)
    if '--renders' in sys.argv: views = compose(Path(sys.argv[sys.argv.index('--renders') + 1]))
    else:
        tmp = Path(tempfile.mkdtemp(prefix='squire-render-'))
        try: render(tmp); views = compose(tmp)
        finally: shutil.rmtree(tmp, ignore_errors=True)
    portrait = f'{OUT}/JackSquire_Portrait.png'
    pp = ROOT / 'Tower Defense.json'; project = json.loads(pp.read_text(encoding='utf-8')); res = project['resources']['resources']
    for f in [v['Image'] for v in views.values()] + [portrait]:
        if not any(r['name'] == f for r in res):
            res.append({'file': f, 'kind': 'image', 'metadata': '', 'name': f, 'smoothed': True, 'userAdded': True})
    pp.write_text(json.dumps(project, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    sp = ROOT / 'layouts/game-scene.json'; scene = json.loads(sp.read_text(encoding='utf-8')); objects = {o['name']: o for o in scene['objects']}
    enemy = objects['Enemy']; template = next(a for a in enemy['animations'] if a['name'] == 'VoidGolemIdle_Down')
    enemy['animations'] = [a for a in enemy['animations'] if not a['name'].startswith(TYPE)]
    for d in DIRS:
        v = views[d]; W, H = v['CellWidth'] * 4, v['CellHeight'] * len(MODES)
        mask = [[{'x': W * .3, 'y': H * .3}, {'x': W * .7, 'y': H * .3}, {'x': W * .7, 'y': H * .95}, {'x': W * .3, 'y': H * .95}]]
        for m in MODES:
            a = copy.deepcopy(template); a['name'] = f'{TYPE}{m}_{d}'
            a['directions'][0]['looping'] = m in ('Idle', 'Move')
            for s in a['directions'][0]['sprites']: s['image'] = v['Image']; s['customCollisionMask'] = copy.deepcopy(mask)
            enemy['animations'].append(a)
    idx = objects['IndexMonsterImage']; t = next(a for a in idx['animations'] if a['name'] == 'VoidGolemIdle_Down')
    idx['animations'] = [a for a in idx['animations'] if a['name'] != f'{TYPE}Idle_Down']
    a = copy.deepcopy(t); a['name'] = f'{TYPE}Idle_Down'
    for s in a['directions'][0]['sprites']: s['image'] = portrait; s['hasCustomCollisionMask'] = False; s['customCollisionMask'] = []
    idx['animations'].append(a)
    variables = scene['variables']; byname = {v['name']: v for v in variables}
    put_var(byname['EnemyTypes']['children'], to_var(TYPE, dict(ENEMY_TYPE, Animation=f'{TYPE}Idle_Down', AnimationPrefix=TYPE)))
    put_var(byname['MonsterPortraitConfig']['children'], to_var(TYPE, {'Animation': f'{TYPE}Idle_Down', 'Image': portrait, 'VisualBounds': visual_bounds(ROOT / portrait)}))
    put_var(child(byname['EnemyHPBarConfig'], 'Types')['children'], to_var(TYPE, {'HeadOffset': 40, 'Width': 28}))
    put_var(variables, to_var('JackSquireConfig', dict(RUNTIME, Views=views, Portrait=portrait)))
    put_var(child(byname['JackConfig'], 'Summon')['children'], to_var('Troops', [TYPE]))
    sp.write_text(json.dumps(scene, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    jc = ROOT / 'tools/jack-config.json'; cfg = json.loads(jc.read_text(encoding='utf-8')); cfg['Summon']['Troops'] = [TYPE]
    jc.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    lock = subprocess.run([sys.executable, str(ROOT / 'tools/check-nova-lock.py')], capture_output=True, text=True)
    print(lock.stdout.strip())
    if lock.returncode: raise SystemExit('Nova Wisp lock broken after build')
    print('Squire built:', {d: (v['CellWidth'], v['CellHeight'], v['Anchor']) for d, v in views.items()})


if __name__ == '__main__':
    main()
