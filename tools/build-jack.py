"""Build JACK, THE VANGUARD (Chapter 1 boss) from his Blender source into the game (idempotent, in place).

    python tools/build-jack.py                 render with Blender into a temporary folder, then compose and register
    python tools/build-jack.py --renders DIR   compose from an existing render folder (ArtSource/Blender/Tools/procedural/jack_vanguard.py --out DIR)

Writes (new files only, never an existing original):
    assets/enemies/jack/Jack_{Down,Up,Left,Right}.png   7 rows (Idle Move Prep Summon Recover Hit Death) x 4 frames, uniform cells
                                                        cropped to the union of every frame of that view (pivot kept)
    assets/enemies/jack/Jack_Portrait.png, Jack_Icon.png
Registers the image resources, Enemy animations Jack<Mode>_<Dir> (the logical, invisible hitbox sprite, like the Void Golem),
IndexMonsterImage JackIdle_Down (Monster Index portrait), EnemyTypes.Jack, MonsterPortraitConfig.Jack and the JackConfig scene
variable (tools/jack-config.json + atlas geometry). The Chapter 1 boss block in tools/campaign-config.json selects Jack.
"""
import copy, json, shutil, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image
from pixel_art import ICON_PIXEL, PIXEL, PORTRAIT_PIXEL, make_palette, pixelate, snap_box

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / 'tools/jack-config.json').read_text(encoding='utf-8'))
DIRS = ['Down', 'Up', 'Left', 'Right']
MODES = CFG['Modes']
OUT = 'assets/enemies/jack'
PIVOT = (0.5, 0.74)


def render(dst):
    blender = json.loads((ROOT / 'ArtSource/Tools/BlenderPipeline/pipeline_config.json').read_text())['blenderExecutable']
    r = subprocess.run([blender, '-b', '--factory-startup', '--python', str(ROOT / 'ArtSource/Blender/Tools/procedural/jack_vanguard.py'), '--', '--out', str(dst), '--save'], capture_output=True, text=True)
    if 'JACK RENDER DONE' not in r.stdout: raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])


def compose(src):
    (ROOT / OUT).mkdir(parents=True, exist_ok=True); views = {}
    # pixel look (tools/pixel_art.py): one palette for every frame of the character
    pal = make_palette([Image.open(src / f'{d}_{m}_{f}.png') for d in DIRS for m in MODES for f in (0, 2)], [c for c in CFG.get('Colors', {}).values() if isinstance(c, str)])
    for d in DIRS:
        frames = {(m, f): Image.open(src / f'{d}_{m}_{f}.png').convert('RGBA') for m in MODES for f in range(4)}
        cell = next(iter(frames.values())).size; box = [cell[0], cell[1], 0, 0]
        for im in frames.values():
            b = im.getchannel('A').point(lambda a: 255 if a > 6 else 0).getbbox()
            if b: box = [min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3])]
        box = [max(0, box[0] - 4), max(0, box[1] - 4), min(cell[0], box[2] + 4), min(cell[1], box[3] + 4)]; box = snap_box(box, cell)
        cw, ch = box[2] - box[0], box[3] - box[1]
        atlas = Image.new('RGBA', (cw * 4, ch * len(MODES)), (0, 0, 0, 0))
        for r, m in enumerate(MODES):
            for f in range(4): atlas.alpha_composite(pixelate(frames[(m, f)].crop(box), PIXEL, pal), (f * cw, r * ch))
        name = f'{OUT}/Jack_{d}.png'; atlas.save(ROOT / name, optimize=True)
        views[d] = {'Image': name, 'CellWidth': cw, 'CellHeight': ch, 'Columns': 4,
                    'Anchor': [round((PIVOT[0] * cell[0] - box[0]) / cw, 4), round((PIVOT[1] * cell[1] - box[1]) / ch, 4)]}
    p = Image.open(src / 'portrait.png').convert('RGBA'); b = p.getchannel('A').getbbox()
    pixelate(p.resize((256, 256), Image.LANCZOS), PORTRAIT_PIXEL, pal).save(ROOT / f'{OUT}/Jack_Portrait.png', optimize=True)
    s = p.size[0]; icon = p.crop((int(s * .28), int(s * .05), int(s * .72), int(s * .49))).resize((128, 128), Image.LANCZOS)
    pixelate(icon, ICON_PIXEL, pal).save(ROOT / f'{OUT}/Jack_Icon.png', optimize=True)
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


def main():
    lock = subprocess.run([sys.executable, str(ROOT / 'tools/check-nova-lock.py')], capture_output=True, text=True)
    if lock.returncode: raise SystemExit('Nova Wisp lock broken: ' + lock.stdout)
    if '--renders' in sys.argv: views = compose(Path(sys.argv[sys.argv.index('--renders') + 1]))
    else:
        tmp = Path(tempfile.mkdtemp(prefix='jack-render-'))
        try: render(tmp); views = compose(tmp)
        finally: shutil.rmtree(tmp, ignore_errors=True)
    campaign = json.loads((ROOT / 'tools/campaign-config.json').read_text(encoding='utf-8'))
    boss = next(c for c in campaign['Chapters'] if c['Id'] == 1)['Boss']
    # resources
    pp = ROOT / 'Tower Defense.json'; project = json.loads(pp.read_text(encoding='utf-8')); res = project['resources']['resources']
    for f in [v['Image'] for v in views.values()] + [f'{OUT}/Jack_Portrait.png', f'{OUT}/Jack_Icon.png']:
        if not any(r['name'] == f for r in res):
            res.append({'file': f, 'kind': 'image', 'metadata': '', 'name': f, 'smoothed': True, 'userAdded': True})
    pp.write_text(json.dumps(project, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    # scene
    sp = ROOT / 'layouts/game-scene.json'; scene = json.loads(sp.read_text(encoding='utf-8')); objects = {o['name']: o for o in scene['objects']}
    enemy = objects['Enemy']; template = next(a for a in enemy['animations'] if a['name'] == 'VoidGolemIdle_Down')
    enemy['animations'] = [a for a in enemy['animations'] if not a['name'].startswith('Jack') or a['name'].startswith('JackSquire')]   # the Squire belongs to build-jack-squire.py
    for d in DIRS:
        v = views[d]; W, H = v['CellWidth'] * 4, v['CellHeight'] * len(MODES)
        mask = [[{'x': W * .3, 'y': H * .3}, {'x': W * .7, 'y': H * .3}, {'x': W * .7, 'y': H * .95}, {'x': W * .3, 'y': H * .95}]]
        for m in MODES:
            a = copy.deepcopy(template); a['name'] = f'Jack{m}_{d}'
            a['directions'][0]['looping'] = m in ('Idle', 'Move')
            for s in a['directions'][0]['sprites']: s['image'] = v['Image']; s['customCollisionMask'] = copy.deepcopy(mask)
            enemy['animations'].append(a)
    idx = objects['IndexMonsterImage']; t = next(a for a in idx['animations'] if a['name'] == 'VoidGolemIdle_Down')
    idx['animations'] = [a for a in idx['animations'] if a['name'] != 'JackIdle_Down']
    a = copy.deepcopy(t); a['name'] = 'JackIdle_Down'
    for s in a['directions'][0]['sprites']: s['image'] = f'{OUT}/Jack_Portrait.png'; s['hasCustomCollisionMask'] = False; s['customCollisionMask'] = []
    idx['animations'].append(a)
    variables = scene['variables']; byname = {v['name']: v for v in variables}
    et = byname['EnemyTypes']
    jt = dict(CFG['EnemyType'], Animation='JackIdle_Down', AnimationPrefix='Jack', HP=boss['HP'], Armor=boss['Armor'], Speed=boss['Speed'], Reward=boss['Reward'])
    put_var(et['children'], to_var('Jack', jt))
    pc = byname['MonsterPortraitConfig']
    put_var(pc['children'], to_var('Jack', {'Animation': 'JackIdle_Down', 'Image': f'{OUT}/Jack_Portrait.png', 'VisualBounds': visual_bounds(ROOT / f'{OUT}/Jack_Portrait.png')}))
    data = {k: v for k, v in CFG.items() if k not in ('Note', 'EnemyType')}
    data.update(Views=views, Portrait=f'{OUT}/Jack_Portrait.png', Icon=f'{OUT}/Jack_Icon.png')
    put_var(variables, to_var('JackConfig', data))
    sp.write_text(json.dumps(scene, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    lock = subprocess.run([sys.executable, str(ROOT / 'tools/check-nova-lock.py')], capture_output=True, text=True)
    print(lock.stdout.strip())
    if lock.returncode: raise SystemExit('Nova Wisp lock broken after build')
    print('Jack built:', {d: (v['CellWidth'], v['CellHeight'], v['Anchor']) for d, v in views.items()})


if __name__ == '__main__':
    main()
