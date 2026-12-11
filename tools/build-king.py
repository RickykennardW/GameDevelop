"""Build KING, THE CONQUEROR (Chapter 3 boss) from his Blender source into the game (idempotent, in place).

    python tools/build-king.py                 render with Blender into a temporary folder, then compose and register
    python tools/build-king.py --renders DIR   compose from an existing render folder (ArtSource/Blender/Tools/procedural/king_conqueror.py --out DIR)

Writes (new files only, never an existing original):
    assets/enemies/king/King_{Down,Up,Left,Right}.png   9 rows (Idle Move Attack Slam Prep Cast Recover Hit Death) x 4 frames, uniform cells
                                                        cropped to the union of every frame of that view (pivot kept)
    assets/enemies/king/King_Portrait.png, King_Icon.png
Registers the image resources, Enemy animations King<Mode>_<Dir> (the logical, invisible hitbox sprite, like the Void Golem),
IndexMonsterImage KingIdle_Down (Monster Index portrait), EnemyTypes.King, MonsterPortraitConfig.King and the KingConfig scene
variable (tools/king-config.json + atlas geometry). The Chapter 3 boss block in tools/campaign-config.json selects King. Also writes the modular Root Binding sprites
(King_RootSpike.png, King_RootWrap.png: 4 growth frames each) and the tower stun badge (RootStun_Icon.png), drawn by the runtime.
"""
import copy, json, shutil, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image
from pixel_art import ICON_PIXEL, PIXEL, PORTRAIT_PIXEL, make_palette, pixelate, snap_box

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / 'tools/king-config.json').read_text(encoding='utf-8'))
DIRS = ['Down', 'Up', 'Left', 'Right']
MODES = CFG['Modes']
OUT = 'assets/enemies/king'
PIVOT = (0.5, 0.74)


def root_stun_icon(size=64):
    """Root Binding tower stun badge, drawn flat for legibility at about 20 px: a dark round seal, a violet rim and a green
    club-suit sigil (the King's card mark) bound by a root band."""
    import math
    from PIL import ImageDraw
    k = 8; S = size * k; im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = S / 2
    d.ellipse([c - S * .48, c - S * .48, c + S * .48, c + S * .48], fill=(8, 6, 14, 255))
    d.ellipse([c - S * .43, c - S * .43, c + S * .43, c + S * .43], fill=(168, 92, 255, 255))
    d.ellipse([c - S * .36, c - S * .36, c + S * .36, c + S * .36], fill=(20, 30, 16, 255))
    g = (120, 236, 120, 255); r = S * .1
    for dx, dy in ((0, -.12), (-.12, .02), (.12, .02)): d.ellipse([c + dx * S - r, c + dy * S - r, c + dx * S + r, c + dy * S + r], fill=g)
    d.polygon([(c - S * .04, c), (c + S * .04, c), (c + S * .09, c + S * .24), (c - S * .09, c + S * .24)], fill=g)
    d.line([(c - S * .3, c + S * .12), (c - S * .1, c + S * .06), (c + S * .1, c + S * .14), (c + S * .3, c + S * .06)], fill=(110, 74, 40, 255), width=int(S * .05))
    return im.resize((size, size), Image.LANCZOS)


def render(dst):
    blender = json.loads((ROOT / 'ArtSource/Tools/BlenderPipeline/pipeline_config.json').read_text())['blenderExecutable']
    r = subprocess.run([blender, '-b', '--factory-startup', '--python', str(ROOT / 'ArtSource/Blender/Tools/procedural/king_conqueror.py'), '--', '--out', str(dst), '--save'], capture_output=True, text=True)
    if 'KING RENDER DONE' not in r.stdout: raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])


def compose(src):
    (ROOT / OUT).mkdir(parents=True, exist_ok=True); views = {}
    # pixel look (tools/pixel_art.py): one palette for every frame of the character
    pal = make_palette([Image.open(src / f'{d}_{m}_{f}.png') for d in DIRS for m in MODES for f in (0, 2)], [c for c in CFG.get('Colors', {}).values() if isinstance(c, str)] + ['#c9a2ff', '#b07cff'])   # lit violet gems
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
            for f in range(4): atlas.alpha_composite(pixelate(frames[(m, f)].crop(box), PIXEL, pal, cover=.3), (f * cw, r * ch))
        name = f'{OUT}/King_{d}.png'; atlas.save(ROOT / name, optimize=True)
        views[d] = {'Image': name, 'CellWidth': cw, 'CellHeight': ch, 'Columns': 4,
                    'Anchor': [round((PIVOT[0] * cell[0] - box[0]) / cw, 4), round((PIVOT[1] * cell[1] - box[1]) / ch, 4)]}
    p = Image.open(src / 'portrait.png').convert('RGBA'); b = p.getchannel('A').getbbox()
    pixelate(p.resize((256, 256), Image.LANCZOS), PORTRAIT_PIXEL, pal, cover=.3).save(ROOT / f'{OUT}/King_Portrait.png', optimize=True)
    s = p.size[0]; icon = p.crop((int(s * .28), int(s * .05), int(s * .72), int(s * .49))).resize((128, 128), Image.LANCZOS)
    pixelate(icon, ICON_PIXEL, pal, cover=.3).save(ROOT / f'{OUT}/King_Icon.png', optimize=True)
    root_stun_icon().save(ROOT / f'{OUT}/RootStun_Icon.png', optimize=True)
    for kind in ('RootSpike', 'RootWrap'):   # modular Root Binding strips: 4 growth frames side by side
        fr = [Image.open(src / f'{kind}_{f}.png').convert('RGBA') for f in range(4)]; w, h = fr[0].size
        strip = Image.new('RGBA', (w * 4, h), (0, 0, 0, 0))
        for f, im in enumerate(fr): strip.alpha_composite(im, (f * w, 0))
        strip.save(ROOT / f'{OUT}/King_{kind}.png', optimize=True)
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
        tmp = Path(tempfile.mkdtemp(prefix='king-render-'))
        try: render(tmp); views = compose(tmp)
        finally: shutil.rmtree(tmp, ignore_errors=True)
    campaign = json.loads((ROOT / 'tools/campaign-config.json').read_text(encoding='utf-8'))
    boss = next(c for c in campaign['Chapters'] if c['Id'] == 3)['Boss']
    # resources
    pp = ROOT / 'Tower Defense.json'; project = json.loads(pp.read_text(encoding='utf-8')); res = project['resources']['resources']
    for f in [v['Image'] for v in views.values()] + [f'{OUT}/King_Portrait.png', f'{OUT}/King_Icon.png', f'{OUT}/RootStun_Icon.png', f'{OUT}/King_RootSpike.png', f'{OUT}/King_RootWrap.png']:
        if not any(r['name'] == f for r in res):
            res.append({'file': f, 'kind': 'image', 'metadata': '', 'name': f, 'smoothed': True, 'userAdded': True})
    pp.write_text(json.dumps(project, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    # scene
    sp = ROOT / 'layouts/game-scene.json'; scene = json.loads(sp.read_text(encoding='utf-8')); objects = {o['name']: o for o in scene['objects']}
    enemy = objects['Enemy']; template = next(a for a in enemy['animations'] if a['name'] == 'VoidGolemIdle_Down')
    enemy['animations'] = [a for a in enemy['animations'] if not a['name'].startswith('King')]
    for d in DIRS:
        v = views[d]; W, H = v['CellWidth'] * 4, v['CellHeight'] * len(MODES)
        mask = [[{'x': W * .3, 'y': H * .3}, {'x': W * .7, 'y': H * .3}, {'x': W * .7, 'y': H * .95}, {'x': W * .3, 'y': H * .95}]]
        for m in MODES:
            a = copy.deepcopy(template); a['name'] = f'King{m}_{d}'
            a['directions'][0]['looping'] = m in ('Idle', 'Move')
            for s in a['directions'][0]['sprites']: s['image'] = v['Image']; s['customCollisionMask'] = copy.deepcopy(mask)
            enemy['animations'].append(a)
    idx = objects['IndexMonsterImage']; t = next(a for a in idx['animations'] if a['name'] == 'VoidGolemIdle_Down')
    idx['animations'] = [a for a in idx['animations'] if a['name'] != 'KingIdle_Down']
    a = copy.deepcopy(t); a['name'] = 'KingIdle_Down'
    for s in a['directions'][0]['sprites']: s['image'] = f'{OUT}/King_Portrait.png'; s['hasCustomCollisionMask'] = False; s['customCollisionMask'] = []
    idx['animations'].append(a)
    variables = scene['variables']; byname = {v['name']: v for v in variables}
    et = byname['EnemyTypes']
    jt = dict(CFG['EnemyType'], Animation='KingIdle_Down', AnimationPrefix='King', HP=boss['HP'], Armor=boss['Armor'], Speed=boss['Speed'], Reward=boss['Reward'])
    put_var(et['children'], to_var('King', jt))
    pc = byname['MonsterPortraitConfig']
    put_var(pc['children'], to_var('King', {'Animation': 'KingIdle_Down', 'Image': f'{OUT}/King_Portrait.png', 'VisualBounds': visual_bounds(ROOT / f'{OUT}/King_Portrait.png')}))
    data = {k: v for k, v in CFG.items() if k not in ('Note', 'EnemyType')}
    data.update(Views=views, Portrait=f'{OUT}/King_Portrait.png', Icon=f'{OUT}/King_Icon.png', StunIcon=f'{OUT}/RootStun_Icon.png',
                Roots={'Spike': f'{OUT}/King_RootSpike.png', 'Wrap': f'{OUT}/King_RootWrap.png', 'Frames': 4, 'FrameSize': 256})
    put_var(variables, to_var('KingConfig', data))
    sp.write_text(json.dumps(scene, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    # the Chapter 3 boss block selects King (stats stay in campaign-config.json)
    cp = ROOT / 'tools/campaign-config.json'; cc = json.loads(cp.read_text(encoding='utf-8')); b = next(c for c in cc['Chapters'] if c['Id'] == 3)['Boss']
    b.update(Type='King', Name=CFG['EnemyType']['Name'], ShieldPercent=0, ShieldSeconds=0, Reserves=[],
             Pattern='Root Binding: King stops, raises his greatclub and slams it down. Corrupted roots erupt toward up to 3 of your towers within his reach and stun them for 3 s (22 s cooldown, a little faster below 50% HP). Spread your towers so one cast cannot bind your whole defense.')
    cp.write_text(json.dumps(cc, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    lock = subprocess.run([sys.executable, str(ROOT / 'tools/check-nova-lock.py')], capture_output=True, text=True)
    print(lock.stdout.strip())
    if lock.returncode: raise SystemExit('Nova Wisp lock broken after build')
    print('King built:', {d: (v['CellWidth'], v['CellHeight'], v['Anchor']) for d, v in views.items()})


if __name__ == '__main__':
    main()
