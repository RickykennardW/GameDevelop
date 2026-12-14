"""Build ACE, THE FROST EXECUTIONER (Chapter 4 boss) into the game (idempotent, in place).

    python tools/build-ace.py

The art is original pixel art drawn by tools/boss_pixel_art.py on the fine boss canvas (tools/boss_rig.py), written by tools/boss_sheets.py.

Writes (in place):
    assets/enemies/ace/Ace_{Down,Up,Left,Right}.png   11 rows (Idle Move Attack Ready HailPrep HailCast RainPrep RainCast Recover Hit Death) x 8 frames, uniform cells
                                                        cropped to the union of every frame of that view (pivot kept)
    assets/enemies/ace/Ace_Portrait.png, Ace_Icon.png
Registers the image resources, Enemy animations Ace<Mode>_<Dir> (the logical, invisible hitbox sprite, like the Void Golem),
IndexMonsterImage AceIdle_Down (Monster Index portrait), EnemyTypes.Ace, MonsterPortraitConfig.Ace and the AceConfig scene
variable (tools/ace-config.json + atlas geometry). The Chapter 4 boss block in tools/campaign-config.json selects Ace. Also writes the modular ice sprites (Ace_IceShard.png: 4 falling
shard variants; Ace_IceShell.png: tower ice shell in 4 crack stages) and the status badges (Hailstorm_Icon.png, IceRain_Icon.png).
"""
import copy, json, subprocess, sys
from pathlib import Path
from PIL import Image
import boss_sheets

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / 'tools/ace-config.json').read_text(encoding='utf-8'))
DIRS = ['Down', 'Up', 'Left', 'Right']
MODES = CFG['Modes']
OUT = 'assets/enemies/ace'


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


def compose():
    views, = boss_sheets.compose('Ace', OUT, MODES)
    icons = status_icons(); icons['Slow'].save(ROOT / f'{OUT}/Hailstorm_Icon.png', optimize=True); icons['Freeze'].save(ROOT / f'{OUT}/IceRain_Icon.png', optimize=True)
    A = boss_sheets.art.Ace
    for kind in ('IceShard', 'IceShell'): boss_sheets.pixel_strip(f'{OUT}/Ace_{kind}.png', [A.ICE_D, A.ICE, A.ICE_L, A.WHITE, A.STEEL, A.NAVY])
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
    boss = next(c for c in campaign['Chapters'] if c['Id'] == 4)['Boss']
    # resources
    pp = ROOT / 'Tower Defense.json'; project = json.loads(pp.read_text(encoding='utf-8')); res = project['resources']['resources']
    for f in [v['Image'] for v in views.values()] + [f'{OUT}/Ace_Portrait.png', f'{OUT}/Ace_Icon.png', f'{OUT}/Hailstorm_Icon.png', f'{OUT}/IceRain_Icon.png', f'{OUT}/Ace_IceShard.png', f'{OUT}/Ace_IceShell.png']:
        r = next((r for r in res if r['name'] == f), None); sharp = not f.endswith(('Armor_Icon.png', 'Stun_Icon.png', 'storm_Icon.png', 'Rain_Icon.png'))   # pixel art stays sharp; the flat status badges stay smooth
        if r: r['smoothed'] = not sharp
        else: res.append({'file': f, 'kind': 'image', 'metadata': '', 'name': f, 'smoothed': not sharp, 'userAdded': True})
    pp.write_text(json.dumps(project, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    # scene
    sp = ROOT / 'layouts/game-scene.json'; scene = json.loads(sp.read_text(encoding='utf-8')); objects = {o['name']: o for o in scene['objects']}
    enemy = objects['Enemy']; template = next(a for a in enemy['animations'] if a['name'] == 'VoidGolemIdle_Down')
    enemy['animations'] = [a for a in enemy['animations'] if not a['name'].startswith('Ace')]
    for d in DIRS:
        v = views[d]; W, H = v['CellWidth'] * v['Columns'], v['CellHeight'] * len(MODES)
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
    boss_sheets.health_bars(variables, put_var, to_var, 'Ace')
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
