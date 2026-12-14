"""Build JACK, THE UNDEAD COMMANDER (Chapter 1 boss) into the game. Idempotent, in place.

    python tools/build-jack.py

The art is original pixel art drawn by tools/jack_pixel_art.py (Jack) and tools/rift_pixel_art.py (vertical portal, fireball,
hound rift) on Warden's layout grid with pixels half that size (tools/boss_rig.py). Writes:
    assets/enemies/jack/Jack_{Down,Left,Right,Up}.png         12 rows (one per animation) x 8 frames of 192 x 192
    assets/enemies/jack/Jack_{...}_Glow.png                   the burning cracks, eyes and flames of the same frames
    assets/enemies/jack/Jack_Portrait*.png, Jack_Icon.png     six expressions, 256 x 256
    assets/enemies/jack/Rift_{Back,Front}.png, Jack_Fireball.png, Hound_Rift.png
Registers the image resources (no smoothing), the Enemy animations Jack{Idle,Move}_<Dir> (only the invisible logical hitbox
sprite), IndexMonsterImage JackIdle_Down, EnemyTypes.Jack, MonsterPortraitConfig.Jack and the JackConfig scene variable
(tools/jack-config.json + sheet geometry). The Chapter 1 boss block in tools/campaign-config.json selects Jack.
"""
import copy, json, subprocess, sys
from pathlib import Path
from PIL import Image
import boss_sheets, jack_pixel_art as art, rift_pixel_art as rift

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / 'tools/jack-config.json').read_text(encoding='utf-8'))
DIRS = ['Down', 'Up', 'Left', 'Right']
OUT = 'assets/enemies/jack'
PORTRAITS = {'neutral': 'Jack_Portrait.png', **{e: f'Jack_Portrait_{e.capitalize()}.png' for e in art.EXPRESSIONS[1:]}}


def save(im, name):
    (ROOT / OUT).mkdir(parents=True, exist_ok=True); im.save(ROOT / OUT / name, optimize=True); return f'{OUT}/{name}'


def draw():
    assert {k: v['Frames'] for k, v in CFG['Animations'].items()} == art.MODES, 'animation table does not match the drawn sheet'
    cw, ch = art.W * art.SCALE, art.H * art.SCALE; views, files = {}, []
    for d, (body, glow) in art.sheets().items():
        views[d] = {'Image': save(body, f'Jack_{d}.png'), 'Glow': save(glow, f'Jack_{d}_Glow.png'), 'CellWidth': cw, 'CellHeight': ch, 'Columns': 8,
                    'Anchor': [round(((art.W - 1 - art.GX if d == 'Right' else art.GX) + .5) / art.W, 5), round((art.GY + 1) / art.H, 5)]}
        files += [views[d]['Image'], views[d]['Glow']]
    portraits = {e: save(art.portrait(e).image(4), f) for e, f in PORTRAITS.items()}
    icon = art.portrait('neutral').image(2).crop((16, 0, 112, 96)).resize((192, 192), Image.NEAREST); icon = save(icon, 'Jack_Icon.png')
    fx = {name: save(im, f'{name}.png') for name, im in rift.sheets().items()}
    return views, portraits, icon, fx, files + list(portraits.values()) + [icon] + list(fx.values())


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
    def nova():
        r = subprocess.run([sys.executable, str(ROOT / 'tools/check-nova-lock.py')], capture_output=True, text=True)
        if r.returncode: raise SystemExit('Nova Wisp lock broken: ' + r.stdout)
        return r.stdout.strip()
    campaign = json.loads((ROOT / 'tools/campaign-config.json').read_text(encoding='utf-8'))
    boss = next(c for c in campaign['Chapters'] if c['Id'] == 1)['Boss']
    sp = ROOT / 'layouts/game-scene.json'
    scene = json.loads(sp.read_text(encoding='utf-8'))
    variables = scene['variables']; byname = {v['name']: v for v in variables}
    def update_attributes():
        put_var(byname['EnemyTypes']['children'], to_var('Jack', dict(CFG['EnemyType'], Animation='JackIdle_Down', AnimationPrefix='Jack', HP=boss['HP'], Armor=boss['Armor'], Speed=boss['Speed'], Reward=boss['Reward'])))
    if '--stats-only' in sys.argv:
        update_attributes()
        for name, value in CFG.items():
            if name not in ('Note', 'EnemyType'):
                put_var(byname['JackConfig']['children'], to_var(name, value))
        sp.write_text(json.dumps(scene, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        return
    nova(); views, portraits, icon, fx, files = draw()
    pp = ROOT / 'Tower Defense.json'; project = json.loads(pp.read_text(encoding='utf-8')); res = project['resources']['resources']
    for f in files:
        r = next((r for r in res if r['name'] == f), None)
        if r: r['smoothed'] = False
        else: res.append({'file': f, 'kind': 'image', 'metadata': '', 'name': f, 'smoothed': False, 'userAdded': True})
    pp.write_text(json.dumps(project, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    objects = {o['name']: o for o in scene['objects']}
    enemy = objects['Enemy']; template = next(a for a in enemy['animations'] if a['name'] == 'VoidGolemIdle_Down')
    enemy['animations'] = [a for a in enemy['animations'] if not a['name'].startswith('Jack') or a['name'].startswith('JackSquire')]   # the Squire belongs to build-jack-squire.py
    for d in DIRS:
        v = views[d]; W, H = v['CellWidth'] * 8, v['CellHeight'] * len(art.MODES)
        mask = [[{'x': W * .3, 'y': H * .3}, {'x': W * .7, 'y': H * .3}, {'x': W * .7, 'y': H * .95}, {'x': W * .3, 'y': H * .95}]]
        for m in ('Idle', 'Move'):
            a = copy.deepcopy(template); a['name'] = f'Jack{m}_{d}'; a['directions'][0]['looping'] = True
            for s in a['directions'][0]['sprites']: s['image'] = v['Image']; s['customCollisionMask'] = copy.deepcopy(mask)
            enemy['animations'].append(a)
    idx = objects['IndexMonsterImage']; t = next(a for a in idx['animations'] if a['name'] == 'VoidGolemIdle_Down')
    idx['animations'] = [a for a in idx['animations'] if a['name'] != 'JackIdle_Down']
    a = copy.deepcopy(t); a['name'] = 'JackIdle_Down'
    for s in a['directions'][0]['sprites']: s['image'] = portraits['neutral']; s['hasCustomCollisionMask'] = False; s['customCollisionMask'] = []
    idx['animations'].append(a)
    update_attributes()
    put_var(byname['MonsterPortraitConfig']['children'], to_var('Jack', {'Animation': 'JackIdle_Down', 'Image': portraits['neutral'], 'VisualBounds': visual_bounds(ROOT / portraits['neutral'])}))
    data = {k: v for k, v in CFG.items() if k not in ('Note', 'EnemyType')}
    data.update(Views=views, Rows=list(art.MODES), Portrait=portraits['neutral'], Portraits=portraits, Icon=icon, Rift={
        'Back': fx['Rift_Back'], 'Front': fx['Rift_Front'], 'Fireball': fx['Jack_Fireball'], 'Hound': fx['Hound_Rift'],
        'CellWidth': rift.PW * 2, 'CellHeight': rift.PH * 2, 'Rows': rift.ROWS, 'CentreY': rift.CY * 2, 'RadiusX': rift.RX * 2, 'RadiusY': rift.RY * 2, 'GroundY': (rift.CY + rift.RY + 1) * 2})
    put_var(variables, to_var('JackConfig', data))
    boss_sheets.health_bars(variables, put_var, to_var, 'Jack')
    sp.write_text(json.dumps(scene, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(nova()); print('Jack built:', len(files), 'images,', sum(art.MODES.values()), 'frames per view')


if __name__ == '__main__':
    main()
