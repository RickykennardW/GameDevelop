"""Build KING, THE CONQUEROR (Chapter 3 boss) into the game (idempotent, in place).

    python tools/build-king.py

The art is original pixel art drawn by tools/boss_pixel_art.py on the fine boss canvas (tools/boss_rig.py), written by tools/boss_sheets.py.

Writes (in place):
    assets/enemies/king/King_{Down,Up,Left,Right}.png   9 rows (Idle Move Attack Slam Prep Cast Recover Hit Death) x 8 frames, uniform cells
                                                        cropped to the union of every frame of that view (pivot kept)
    assets/enemies/king/King_Portrait.png, King_Icon.png
Registers the image resources, Enemy animations King<Mode>_<Dir> (the logical, invisible hitbox sprite, like the Void Golem),
IndexMonsterImage KingIdle_Down (Monster Index portrait), EnemyTypes.King, MonsterPortraitConfig.King and the KingConfig scene
variable (tools/king-config.json + atlas geometry). The Chapter 3 boss block in tools/campaign-config.json selects King. Also writes the modular Root Binding sprites
(King_RootSpike.png, King_RootWrap.png: 4 growth frames each) and the tower stun badge (RootStun_Icon.png), drawn by the runtime.
"""
import copy, json, subprocess, sys
from pathlib import Path
from PIL import Image
import boss_sheets

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / 'tools/king-config.json').read_text(encoding='utf-8'))
DIRS = ['Down', 'Up', 'Left', 'Right']
MODES = CFG['Modes']
OUT = 'assets/enemies/king'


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


def compose():
    views, = boss_sheets.compose('King', OUT, MODES)
    root_stun_icon().save(ROOT / f'{OUT}/RootStun_Icon.png', optimize=True)
    K = boss_sheets.art.King
    for kind in ('RootSpike', 'RootWrap'): boss_sheets.pixel_strip(f'{OUT}/King_{kind}.png', [K.BARK_D, K.BARK, K.BARK_L, K.ROBE, K.VIO, K.VIO_L, boss_sheets.art.LINE])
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
    views = compose()
    campaign = json.loads((ROOT / 'tools/campaign-config.json').read_text(encoding='utf-8'))
    boss = next(c for c in campaign['Chapters'] if c['Id'] == 3)['Boss']
    # resources
    pp = ROOT / 'Tower Defense.json'; project = json.loads(pp.read_text(encoding='utf-8')); res = project['resources']['resources']
    for f in [v['Image'] for v in views.values()] + [f'{OUT}/King_Portrait.png', f'{OUT}/King_Icon.png', f'{OUT}/RootStun_Icon.png', f'{OUT}/King_RootSpike.png', f'{OUT}/King_RootWrap.png']:
        r = next((r for r in res if r['name'] == f), None); sharp = not f.endswith(('Armor_Icon.png', 'Stun_Icon.png', 'storm_Icon.png', 'Rain_Icon.png'))   # pixel art stays sharp; the flat status badges stay smooth
        if r: r['smoothed'] = not sharp
        else: res.append({'file': f, 'kind': 'image', 'metadata': '', 'name': f, 'smoothed': not sharp, 'userAdded': True})
    pp.write_text(json.dumps(project, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    # scene
    sp = ROOT / 'layouts/game-scene.json'; scene = json.loads(sp.read_text(encoding='utf-8')); objects = {o['name']: o for o in scene['objects']}
    enemy = objects['Enemy']; template = next(a for a in enemy['animations'] if a['name'] == 'VoidGolemIdle_Down')
    enemy['animations'] = [a for a in enemy['animations'] if not a['name'].startswith('King')]
    for d in DIRS:
        v = views[d]; W, H = v['CellWidth'] * v['Columns'], v['CellHeight'] * len(MODES)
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
    boss_sheets.health_bars(variables, put_var, to_var, 'King')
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
