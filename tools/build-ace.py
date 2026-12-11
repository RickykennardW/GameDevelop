"""Build ACE, THE FROST EXECUTIONER (Chapter 4 boss) from his Blender source into the game (idempotent, in place).

    python tools/build-ace.py                 render with Blender into a temporary folder, then compose and register
    python tools/build-ace.py --renders DIR   compose from an existing render folder (ArtSource/Blender/Tools/procedural/ace_executioner.py --out DIR)

Writes (new files only, never an existing original):
    assets/enemies/ace/Ace_{Down,Up,Left,Right}.png   11 rows (Idle Move Attack Ready HailPrep HailCast RainPrep RainCast Recover Hit Death) x 4 frames, uniform cells
                                                        cropped to the union of every frame of that view (pivot kept)
    assets/enemies/ace/Ace_Portrait.png, Ace_Icon.png
Registers the image resources, Enemy animations Ace<Mode>_<Dir> (the logical, invisible hitbox sprite, like the Void Golem),
IndexMonsterImage AceIdle_Down (Monster Index portrait), EnemyTypes.Ace, MonsterPortraitConfig.Ace and the AceConfig scene
variable (tools/ace-config.json + atlas geometry). The Chapter 4 boss block in tools/campaign-config.json selects Ace. Also writes the modular ice sprites (Ace_IceShard.png: 4 falling
shard variants; Ace_IceShell.png: tower ice shell in 4 crack stages) and the status badges (Hailstorm_Icon.png, IceRain_Icon.png).
"""
import copy, json, shutil, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image
from pixel_art import ICON_PIXEL, PIXEL, PORTRAIT_PIXEL, make_palette, pixelate, snap_box

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / 'tools/ace-config.json').read_text(encoding='utf-8'))
DIRS = ['Down', 'Up', 'Left', 'Right']
MODES = CFG['Modes']
OUT = 'assets/enemies/ace'
PIVOT = (0.5, 0.74)


def status_icons(size=64):
    """Tower status badges, drawn flat for legibility at about 20 px and told apart by shape, not only colour:
    Hailstorm (slow) = three falling hailstones over two downward chevrons in a round seal; Ice Rain (frozen) = a six-armed
    ice crystal in a square ice block."""
    import math
    from PIL import ImageDraw
    k = 8; S = size * k; c = S / 2; out = {}
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for r, col in ((.48, (6, 10, 22, 255)), (.43, (120, 200, 255, 255)), (.36, (12, 24, 48, 255))): d.ellipse([c - S * r, c - S * r, c + S * r, c + S * r], fill=col)
    for dx, dy in ((-.13, -.16), (.0, -.2), (.13, -.16)):
        x, y = c + dx * S, c + dy * S; d.polygon([(x, y - S * .07), (x + S * .045, y + S * .02), (x, y + S * .07), (x - S * .045, y + S * .02)], fill=(225, 244, 255, 255))
    for j in range(2):
        y = c + S * (.03 + .12 * j); d.line([(c - S * .16, y), (c, y + S * .09), (c + S * .16, y)], fill=(225, 244, 255, 255), width=int(S * .045), joint='curve')
    out['Slow'] = im.resize((size, size), Image.LANCZOS)
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([S * .05, S * .05, S * .95, S * .95], radius=S * .14, fill=(6, 10, 22, 255))
    d.rounded_rectangle([S * .1, S * .1, S * .9, S * .9], radius=S * .11, fill=(160, 220, 255, 255))
    d.rounded_rectangle([S * .17, S * .17, S * .83, S * .83], radius=S * .08, fill=(30, 70, 120, 255))
    for i in range(6):
        a = i * math.pi / 3; x, y = c + math.cos(a) * S * .27, c + math.sin(a) * S * .27
        d.line([(c, c), (x, y)], fill=(240, 250, 255, 255), width=int(S * .05))
        for side in (-1, 1):
            q = a + side * .7; mx, my = c + math.cos(a) * S * .17, c + math.sin(a) * S * .17
            d.line([(mx, my), (mx + math.cos(q) * S * .08, my + math.sin(q) * S * .08)], fill=(240, 250, 255, 255), width=int(S * .035))
    out['Freeze'] = im.resize((size, size), Image.LANCZOS)
    return out


def render(dst):
    blender = json.loads((ROOT / 'ArtSource/Tools/BlenderPipeline/pipeline_config.json').read_text())['blenderExecutable']
    r = subprocess.run([blender, '-b', '--factory-startup', '--python', str(ROOT / 'ArtSource/Blender/Tools/procedural/ace_executioner.py'), '--', '--out', str(dst), '--save'], capture_output=True, text=True)
    if 'ACE RENDER DONE' not in r.stdout: raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])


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
            for f in range(4): atlas.alpha_composite(pixelate(frames[(m, f)].crop(box), PIXEL, pal, cover=.3), (f * cw, r * ch))
        name = f'{OUT}/Ace_{d}.png'; atlas.save(ROOT / name, optimize=True)
        views[d] = {'Image': name, 'CellWidth': cw, 'CellHeight': ch, 'Columns': 4,
                    'Anchor': [round((PIVOT[0] * cell[0] - box[0]) / cw, 4), round((PIVOT[1] * cell[1] - box[1]) / ch, 4)]}
    p = Image.open(src / 'portrait.png').convert('RGBA'); b = p.getchannel('A').getbbox()
    pixelate(p.resize((256, 256), Image.LANCZOS), PORTRAIT_PIXEL, pal, cover=.3).save(ROOT / f'{OUT}/Ace_Portrait.png', optimize=True)
    s = p.size[0]; icon = p.crop((int(s * .28), int(s * .05), int(s * .72), int(s * .49))).resize((128, 128), Image.LANCZOS)
    pixelate(icon, ICON_PIXEL, pal, cover=.3).save(ROOT / f'{OUT}/Ace_Icon.png', optimize=True)
    icons = status_icons(); icons['Slow'].save(ROOT / f'{OUT}/Hailstorm_Icon.png', optimize=True); icons['Freeze'].save(ROOT / f'{OUT}/IceRain_Icon.png', optimize=True)
    for kind in ('IceShard', 'IceShell'):   # modular ice strips: 4 frames side by side
        fr = [Image.open(src / f'{kind}_{f}.png').convert('RGBA') for f in range(4)]; w, h = fr[0].size
        strip = Image.new('RGBA', (w * 4, h), (0, 0, 0, 0))
        for f, im in enumerate(fr): strip.alpha_composite(im, (f * w, 0))
        strip.save(ROOT / f'{OUT}/Ace_{kind}.png', optimize=True)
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
        tmp = Path(tempfile.mkdtemp(prefix='ace-render-'))
        try: render(tmp); views = compose(tmp)
        finally: shutil.rmtree(tmp, ignore_errors=True)
    campaign = json.loads((ROOT / 'tools/campaign-config.json').read_text(encoding='utf-8'))
    boss = next(c for c in campaign['Chapters'] if c['Id'] == 4)['Boss']
    # resources
    pp = ROOT / 'Tower Defense.json'; project = json.loads(pp.read_text(encoding='utf-8')); res = project['resources']['resources']
    for f in [v['Image'] for v in views.values()] + [f'{OUT}/Ace_Portrait.png', f'{OUT}/Ace_Icon.png', f'{OUT}/Hailstorm_Icon.png', f'{OUT}/IceRain_Icon.png', f'{OUT}/Ace_IceShard.png', f'{OUT}/Ace_IceShell.png']:
        if not any(r['name'] == f for r in res):
            res.append({'file': f, 'kind': 'image', 'metadata': '', 'name': f, 'smoothed': True, 'userAdded': True})
    pp.write_text(json.dumps(project, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    # scene
    sp = ROOT / 'layouts/game-scene.json'; scene = json.loads(sp.read_text(encoding='utf-8')); objects = {o['name']: o for o in scene['objects']}
    enemy = objects['Enemy']; template = next(a for a in enemy['animations'] if a['name'] == 'VoidGolemIdle_Down')
    enemy['animations'] = [a for a in enemy['animations'] if not a['name'].startswith('Ace')]
    for d in DIRS:
        v = views[d]; W, H = v['CellWidth'] * 4, v['CellHeight'] * len(MODES)
        mask = [[{'x': W * .3, 'y': H * .3}, {'x': W * .7, 'y': H * .3}, {'x': W * .7, 'y': H * .95}, {'x': W * .3, 'y': H * .95}]]
        for m in MODES:
            a = copy.deepcopy(template); a['name'] = f'Ace{m}_{d}'
            a['directions'][0]['looping'] = m in ('Idle', 'Move')
            for s in a['directions'][0]['sprites']: s['image'] = v['Image']; s['customCollisionMask'] = copy.deepcopy(mask)
            enemy['animations'].append(a)
    idx = objects['IndexMonsterImage']; t = next(a for a in idx['animations'] if a['name'] == 'VoidGolemIdle_Down')
    idx['animations'] = [a for a in idx['animations'] if a['name'] != 'AceIdle_Down']
    a = copy.deepcopy(t); a['name'] = 'AceIdle_Down'
    for s in a['directions'][0]['sprites']: s['image'] = f'{OUT}/Ace_Portrait.png'; s['hasCustomCollisionMask'] = False; s['customCollisionMask'] = []
    idx['animations'].append(a)
    variables = scene['variables']; byname = {v['name']: v for v in variables}
    et = byname['EnemyTypes']
    jt = dict(CFG['EnemyType'], Animation='AceIdle_Down', AnimationPrefix='Ace', HP=boss['HP'], Armor=boss['Armor'], Speed=boss['Speed'], Reward=boss['Reward'])
    put_var(et['children'], to_var('Ace', jt))
    pc = byname['MonsterPortraitConfig']
    put_var(pc['children'], to_var('Ace', {'Animation': 'AceIdle_Down', 'Image': f'{OUT}/Ace_Portrait.png', 'VisualBounds': visual_bounds(ROOT / f'{OUT}/Ace_Portrait.png')}))
    data = {k: v for k, v in CFG.items() if k not in ('Note', 'EnemyType')}
    data.update(Views=views, Portrait=f'{OUT}/Ace_Portrait.png', Icon=f'{OUT}/Ace_Icon.png', SlowIcon=f'{OUT}/Hailstorm_Icon.png', FreezeIcon=f'{OUT}/IceRain_Icon.png',
                Ice={'Shard': f'{OUT}/Ace_IceShard.png', 'Shell': f'{OUT}/Ace_IceShell.png', 'Frames': 4, 'FrameSize': 256})
    put_var(variables, to_var('AceConfig', data))
    sp.write_text(json.dumps(scene, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    # the Chapter 4 boss block selects Ace (stats stay in campaign-config.json)
    cp = ROOT / 'tools/campaign-config.json'; cc = json.loads(cp.read_text(encoding='utf-8')); b = next(c for c in cc['Chapters'] if c['Id'] == 4)['Boss']
    b.update(Type='Ace', Name=CFG['EnemyType']['Name'], ShieldPercent=0, ShieldSeconds=0, SurgeMultiplier=1, Reserves=[],
             Pattern='Hailstorm: every 20 s a hailstorm slows up to 4 towers within his reach by 35% for 8 s (they still fire). Ice Rain: every 32 s ice falls on up to 2 towers and freezes them for 7 s; click or tap a frozen tower 5 times to break the ice early. Spread your towers and rescue the important ones first.')
    cp.write_text(json.dumps(cc, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    lock = subprocess.run([sys.executable, str(ROOT / 'tools/check-nova-lock.py')], capture_output=True, text=True)
    print(lock.stdout.strip())
    if lock.returncode: raise SystemExit('Nova Wisp lock broken after build')
    print('Ace built:', {d: (v['CellWidth'], v['CellHeight'], v['Anchor']) for d, v in views.items()})


if __name__ == '__main__':
    main()
