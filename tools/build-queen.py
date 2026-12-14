"""Build QUEEN, THE DROWNED SOVEREIGN (Chapter 2 boss) into the game (idempotent, in place).

    python tools/build-queen.py

The art is original pixel art drawn by tools/boss_pixel_art.py on the fine boss canvas (tools/boss_rig.py), written by tools/boss_sheets.py.

Writes (in place):
    assets/enemies/queen/Queen_{Down,Up,Left,Right}.png   7 rows (Idle Move Prep Summon Recover Hit Death) x 8 frames, uniform cells
                                                        cropped to the union of every frame of that view (pivot kept)
    assets/enemies/queen/Queen_Portrait.png, Queen_Icon.png
Registers the image resources, Enemy animations Queen<Mode>_<Dir> (the logical, invisible hitbox sprite, like the Void Golem),
IndexMonsterImage QueenIdle_Down (Monster Index portrait), EnemyTypes.Queen, MonsterPortraitConfig.Queen and the QueenConfig scene
variable (tools/queen-config.json + atlas geometry). The Chapter 2 boss block in tools/campaign-config.json selects Queen. Also adds the QueenArmorIcon status sprite (Royal Armor),
cloned from the NebulaPoisonIcon object so it joins the shared enemy status-icon row.
"""
import copy, json, subprocess, sys
from pathlib import Path
from PIL import Image
import boss_sheets

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / 'tools/queen-config.json').read_text(encoding='utf-8'))
DIRS = ['Down', 'Up', 'Left', 'Right']
MODES = CFG['Modes']
OUT = 'assets/enemies/queen'


def royal_armor_icon(size=64):
    """Royal Armor status badge, drawn flat for legibility at 18 px: a shell shield, bright cyan rim, silver four-point star."""
    from PIL import ImageDraw
    k = 8; S = size * k; im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = S / 2; shield = lambda r: [(c, c - r), (c + r * .86, c - r * .55), (c + r * .8, c + r * .25), (c, c + r), (c - r * .8, c + r * .25), (c - r * .86, c - r * .55)]
    d.polygon(shield(S * .47), fill=(4, 14, 26, 255)); d.polygon(shield(S * .42), fill=(95, 240, 255, 255)); d.polygon(shield(S * .34), fill=(10, 70, 104, 255))
    d.polygon(shield(S * .27), fill=(26, 150, 184, 255))
    r1, r2 = S * .2, S * .055; star = []
    for j in range(8):
        import math
        a = -math.pi / 2 + j * math.pi / 4; r = r1 if j % 2 == 0 else r2; star.append((c + math.cos(a) * r, c + S * .01 + math.sin(a) * r))
    d.polygon(star, fill=(238, 252, 255, 255))
    return im.resize((size, size), Image.LANCZOS)


def compose():
    views, = boss_sheets.compose('Queen', OUT, MODES)
    royal_armor_icon().save(ROOT / f'{OUT}/RoyalArmor_Icon.png', optimize=True)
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
    boss = next(c for c in campaign['Chapters'] if c['Id'] == 2)['Boss']
    # resources
    pp = ROOT / 'Tower Defense.json'; project = json.loads(pp.read_text(encoding='utf-8')); res = project['resources']['resources']
    for f in [v['Image'] for v in views.values()] + [f'{OUT}/Queen_Portrait.png', f'{OUT}/Queen_Icon.png', f'{OUT}/RoyalArmor_Icon.png']:
        r = next((r for r in res if r['name'] == f), None); sharp = not f.endswith(('Armor_Icon.png', 'Stun_Icon.png', 'storm_Icon.png', 'Rain_Icon.png'))   # pixel art stays sharp; the flat status badges stay smooth
        if r: r['smoothed'] = not sharp
        else: res.append({'file': f, 'kind': 'image', 'metadata': '', 'name': f, 'smoothed': not sharp, 'userAdded': True})
    pp.write_text(json.dumps(project, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    # scene
    sp = ROOT / 'layouts/game-scene.json'; scene = json.loads(sp.read_text(encoding='utf-8')); objects = {o['name']: o for o in scene['objects']}
    enemy = objects['Enemy']; template = next(a for a in enemy['animations'] if a['name'] == 'VoidGolemIdle_Down')
    enemy['animations'] = [a for a in enemy['animations'] if not a['name'].startswith('Queen')]
    for d in DIRS:
        v = views[d]; W, H = v['CellWidth'] * v['Columns'], v['CellHeight'] * len(MODES)
        mask = [[{'x': W * .3, 'y': H * .3}, {'x': W * .7, 'y': H * .3}, {'x': W * .7, 'y': H * .95}, {'x': W * .3, 'y': H * .95}]]
        for m in MODES:
            a = copy.deepcopy(template); a['name'] = f'Queen{m}_{d}'
            a['directions'][0]['looping'] = m in ('Idle', 'Move')
            for s in a['directions'][0]['sprites']: s['image'] = v['Image']; s['customCollisionMask'] = copy.deepcopy(mask)
            enemy['animations'].append(a)
    idx = objects['IndexMonsterImage']; t = next(a for a in idx['animations'] if a['name'] == 'VoidGolemIdle_Down')
    idx['animations'] = [a for a in idx['animations'] if a['name'] != 'QueenIdle_Down']
    a = copy.deepcopy(t); a['name'] = 'QueenIdle_Down'
    for s in a['directions'][0]['sprites']: s['image'] = f'{OUT}/Queen_Portrait.png'; s['hasCustomCollisionMask'] = False; s['customCollisionMask'] = []
    idx['animations'].append(a)
    variables = scene['variables']; byname = {v['name']: v for v in variables}
    et = byname['EnemyTypes']
    jt = dict(CFG['EnemyType'], Animation='QueenIdle_Down', AnimationPrefix='Queen', HP=boss['HP'], Armor=boss['Armor'], Speed=boss['Speed'], Reward=boss['Reward'])
    put_var(et['children'], to_var('Queen', jt))
    pc = byname['MonsterPortraitConfig']
    put_var(pc['children'], to_var('Queen', {'Animation': 'QueenIdle_Down', 'Image': f'{OUT}/Queen_Portrait.png', 'VisualBounds': visual_bounds(ROOT / f'{OUT}/Queen_Portrait.png')}))
    data = {k: v for k, v in CFG.items() if k not in ('Note', 'EnemyType')}
    data.update(Views=views, Portrait=f'{OUT}/Queen_Portrait.png', Icon=f'{OUT}/Queen_Icon.png')
    put_var(variables, to_var('QueenConfig', data))
    boss_sheets.health_bars(variables, put_var, to_var, 'Queen')
    # Royal Armor status icon: a sprite object cloned from NebulaPoisonIcon (same OwnerEnemyId variable and layering)
    scene['objects'] = [o for o in scene['objects'] if o['name'] != 'QueenArmorIcon']
    icon = copy.deepcopy(objects['NebulaPoisonIcon']); icon['name'] = 'QueenArmorIcon'
    a = copy.deepcopy(icon['animations'][0]); a['name'] = 'RoyalArmor'
    for s in a['directions'][0]['sprites']: s['image'] = f'{OUT}/RoyalArmor_Icon.png'; s['hasCustomCollisionMask'] = False; s['customCollisionMask'] = []
    a['directions'][0]['sprites'] = a['directions'][0]['sprites'][:1]; icon['animations'] = [a]
    scene['objects'].append(icon)
    def folder_of(node):   # keep the editor folder tree in step: QueenArmorIcon sits beside NebulaPoisonIcon
        for c in node.get('children', []):
            if c.get('objectName') == 'NebulaPoisonIcon': return node
            f = folder_of(c)
            if f: return f
    def strip(node):
        node['children'] = [c for c in node.get('children', []) if c.get('objectName') != 'QueenArmorIcon']
        for c in node['children']: strip(c) if 'children' in c else None
    strip(scene['objectsFolderStructure']); folder_of(scene['objectsFolderStructure'])['children'].append({'objectName': 'QueenArmorIcon'})
    sp.write_text(json.dumps(scene, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    # the Chapter 2 boss block selects Queen (stats stay in campaign-config.json)
    cp = ROOT / 'tools/campaign-config.json'; cc = json.loads(cp.read_text(encoding='utf-8')); b = next(c for c in cc['Chapters'] if c['Id'] == 2)['Boss']
    b.update(Type='Queen', Name=CFG['EnemyType']['Name'], ShieldPercent=0, ShieldSeconds=0,
             Pattern='Royal Tide: Queen stops, raises her scepter and releases a healing wave: up to 6 nearby troops regain 12% HP and take 20% less damage for 7 s (18 s cooldown, faster below 50% HP). She never heals herself and stays vulnerable while casting: focus her down.')
    cp.write_text(json.dumps(cc, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    lock = subprocess.run([sys.executable, str(ROOT / 'tools/check-nova-lock.py')], capture_output=True, text=True)
    print(lock.stdout.strip())
    if lock.returncode: raise SystemExit('Nova Wisp lock broken after build')
    print('Queen built:', {d: (v['CellWidth'], v['CellHeight'], v['Anchor']) for d, v in views.items()})


if __name__ == '__main__':
    main()
