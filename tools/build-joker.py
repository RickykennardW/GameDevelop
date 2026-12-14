"""Build JOKER, THE FINAL CONDUCTOR (Chapter 5 final boss) into the game (idempotent, in place).

    python tools/build-joker.py

The art is original pixel art drawn by tools/boss_pixel_art.py on the fine boss canvas (tools/boss_rig.py), written by tools/boss_sheets.py.

Writes (in place):
    assets/enemies/joker/Joker_{Down,Up,Left,Right}.png          Phase I sheets: 13 rows (Idle Move Cards JackPrep QueenPrep KingPrep
                                                                  HailPrep RainPrep Cast Transition Recover Hit Death) x 8 frames,
                                                                  uniform cells cropped to the union of every frame of both sets (pivot kept),
                                                                  pixelated (PIXEL, shared palette)
    assets/enemies/joker/Joker_Corrupt_{Down,Up,Left,Right}.png  Phases II-III sheets (violet fractures glow), same geometry
    assets/enemies/joker/Joker_Portrait.png, Joker_Icon.png
    assets/enemies/joker/Joker_Cards.png                         card strip: back + Jack, Queen, King, Ace faces (96 x 136 each),
                                                                  told apart by symbol as well as colour
Registers the image resources, Enemy animations Joker<Mode>_<Dir> (the logical, invisible hitbox sprite, like the Void Golem),
IndexMonsterImage JokerIdle_Down (Monster Index portrait), EnemyTypes.Joker, MonsterPortraitConfig.Joker and the JokerConfig
scene variable (tools/joker-config.json + atlas geometry). The Chapter 5 boss block in tools/campaign-config.json selects Joker.
"""
import copy, json, math, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import boss_sheets
from pixel_art import pixelate

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / 'tools/joker-config.json').read_text(encoding='utf-8'))
DIRS = ['Down', 'Up', 'Left', 'Right']
MODES = CFG['Modes']
OUT = 'assets/enemies/joker'
CARD_W, CARD_H = 96, 136
# Pixel look: tools/pixel_art.py. Joker's own palette accents: mask shadow, violets and the four Archon colours.
CARD_PIXEL = 4
ACCENTS = ['#b9a9c4', '#a24cff', '#e04cff', '#ff2a44', '#3fe6ff', '#5fe36a', '#8fd8ff', '#120720']


def rgb(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def cards():
    """Five card faces drawn flat for legibility at 20-60 px: a dark celestial card with a muted gold frame; the back carries
    Joker's violet diamond, each face its Archon's symbol in that Archon's colour (Jack: a glaive through a summoning ring;
    Queen: a crown over a healing drop; King: branching roots under a crown point; Ace: a six-armed ice crystal)."""
    k = 6; W, H = CARD_W * k, CARD_H * k; strip = Image.new('RGBA', (CARD_W * 5, CARD_H), (0, 0, 0, 0))
    gold, deep, violet = (201, 162, 74, 255), (16, 8, 30, 255), (162, 76, 255, 255)
    for f in range(5):
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([2 * k, 2 * k, W - 2 * k, H - 2 * k], radius=10 * k, fill=(6, 3, 12, 255))
        d.rounded_rectangle([4 * k, 4 * k, W - 4 * k, H - 4 * k], radius=9 * k, fill=deep, outline=gold, width=3 * k)
        d.rounded_rectangle([10 * k, 10 * k, W - 10 * k, H - 10 * k], radius=6 * k, outline=(120, 92, 40, 255), width=k)
        for cx, cy in ((14, 16), (W / k - 14, 16), (14, H / k - 16), (W / k - 14, H / k - 16)):
            d.polygon([(cx * k, (cy - 5) * k), ((cx + 4) * k, cy * k), (cx * k, (cy + 5) * k), ((cx - 4) * k, cy * k)], fill=gold)
        cx, cy = W / 2, H / 2
        if f == 0:   # back: violet diamond lattice, a central gold diamond with a violet gem
            lat = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lat)
            for i in range(-6, 7):
                ld.line([(cx + i * 14 * k - 60 * k, 14 * k), (cx + i * 14 * k + 60 * k, H - 14 * k)], fill=(52, 22, 84, 255), width=k)
                ld.line([(cx + i * 14 * k + 60 * k, 14 * k), (cx + i * 14 * k - 60 * k, H - 14 * k)], fill=(52, 22, 84, 255), width=k)
            mask = Image.new('L', (W, H), 0); ImageDraw.Draw(mask).rounded_rectangle([10 * k, 10 * k, W - 10 * k, H - 10 * k], radius=6 * k, fill=255)
            im.paste(lat, (0, 0), Image.composite(lat.getchannel('A'), Image.new('L', (W, H), 0), mask)); d = ImageDraw.Draw(im)
            d.rounded_rectangle([10 * k, 10 * k, W - 10 * k, H - 10 * k], radius=6 * k, outline=(120, 92, 40, 255), width=k)
            d.polygon([(cx, cy - 34 * k), (cx + 24 * k, cy), (cx, cy + 34 * k), (cx - 24 * k, cy)], fill=gold)
            d.polygon([(cx, cy - 24 * k), (cx + 16 * k, cy), (cx, cy + 24 * k), (cx - 16 * k, cy)], fill=violet)
            d.polygon([(cx, cy - 12 * k), (cx + 7 * k, cy), (cx, cy + 12 * k), (cx - 7 * k, cy)], fill=(236, 214, 255, 255))
        else:
            cat = ['Jack', 'Queen', 'King', 'Ace'][f - 1]; c = rgb(CFG['Cards'][cat]['Color']) + (255,); dark = tuple(int(v * .35) for v in c[:3]) + (255,)
            glow = Image.new('RGBA', (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow); gd.ellipse([cx - 36 * k, cy - 40 * k, cx + 36 * k, cy + 40 * k], fill=c[:3] + (90,))
            im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(14 * k))); d = ImageDraw.Draw(im)
            w = 4 * k
            if cat == 'Jack':   # a glaive rising through a summoning ring
                d.ellipse([cx - 30 * k, cy + 6 * k, cx + 30 * k, cy + 30 * k], outline=c, width=w)
                d.line([(cx, cy + 34 * k), (cx, cy - 22 * k)], fill=c, width=w)
                d.polygon([(cx, cy - 42 * k), (cx + 10 * k, cy - 22 * k), (cx, cy - 16 * k), (cx - 10 * k, cy - 22 * k)], fill=c)
                d.line([(cx - 14 * k, cy - 12 * k), (cx + 14 * k, cy - 12 * k)], fill=c, width=w)
            elif cat == 'Queen':   # a crown over a healing drop
                d.polygon([(cx - 26 * k, cy - 8 * k), (cx - 26 * k, cy - 34 * k), (cx - 13 * k, cy - 20 * k), (cx, cy - 40 * k), (cx + 13 * k, cy - 20 * k), (cx + 26 * k, cy - 34 * k), (cx + 26 * k, cy - 8 * k)], fill=c)
                d.polygon([(cx, cy + 2 * k), (cx + 15 * k, cy + 22 * k), (cx, cy + 38 * k), (cx - 15 * k, cy + 22 * k)], fill=c)
                d.ellipse([cx - 15 * k, cy + 12 * k, cx + 15 * k, cy + 40 * k], fill=c)
                d.line([(cx, cy + 16 * k), (cx, cy + 34 * k)], fill=dark, width=w); d.line([(cx - 9 * k, cy + 25 * k), (cx + 9 * k, cy + 25 * k)], fill=dark, width=w)
            elif cat == 'King':   # roots branching down from a stem under a crown point
                d.polygon([(cx - 12 * k, cy - 26 * k), (cx - 6 * k, cy - 40 * k), (cx, cy - 30 * k), (cx + 6 * k, cy - 40 * k), (cx + 12 * k, cy - 26 * k)], fill=c)
                d.line([(cx, cy - 24 * k), (cx, cy + 4 * k)], fill=c, width=w + k)
                for sx, ex, ey in ((-1, -30, 36), (1, 30, 36), (-1, -12, 40), (1, 12, 40)):
                    d.line([(cx, cy + 2 * k), (cx + ex * .5 * k, cy + ey * .5 * k), (cx + ex * k, cy + ey * k)], fill=c, width=w, joint='curve')
                for sx in (-1, 1): d.line([(cx, cy - 8 * k), (cx + sx * 20 * k, cy + 4 * k)], fill=c, width=3 * k)
            else:   # Ace: a six-armed ice crystal
                for i in range(6):
                    a = i * math.pi / 3 + math.pi / 2; ex, ey = cx + math.cos(a) * 34 * k, cy + math.sin(a) * 34 * k
                    d.line([(cx, cy), (ex, ey)], fill=c, width=w)
                    for side in (-1, 1):
                        q = a + side * .7; mx, my = cx + math.cos(a) * 20 * k, cy + math.sin(a) * 20 * k
                        d.line([(mx, my), (mx + math.cos(q) * 11 * k, my + math.sin(q) * 11 * k)], fill=c, width=3 * k)
                d.ellipse([cx - 6 * k, cy - 6 * k, cx + 6 * k, cy + 6 * k], fill=(236, 248, 255, 255))
            for cx2, cy2 in ((18, 26), (W / k - 18, H / k - 26)):   # corner pips in the Archon colour
                d.polygon([(cx2 * k, (cy2 - 6) * k), ((cx2 + 4) * k, cy2 * k), (cx2 * k, (cy2 + 6) * k), ((cx2 - 4) * k, cy2 * k)], fill=c)
        strip.alpha_composite(im.resize((CARD_W, CARD_H), Image.LANCZOS), (f * CARD_W, 0))
    return strip


def compose():
    calm, corrupt = boss_sheets.compose('Joker', OUT, MODES, ((False, ''), (True, 'Corrupt_')))
    pixelate(cards(), CARD_PIXEL, None, 1.6).save(ROOT / f'{OUT}/Joker_Cards.png', optimize=True)
    return {'Calm': calm, 'Corrupt': corrupt}


def visual_bounds(path):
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
    boss = next(c for c in campaign['Chapters'] if c['Id'] == 5)['Boss']
    files = [v['Image'] for s in views.values() for v in s.values()] + [f'{OUT}/Joker_Portrait.png', f'{OUT}/Joker_Icon.png', f'{OUT}/Joker_Cards.png']
    pp = ROOT / 'Tower Defense.json'; project = json.loads(pp.read_text(encoding='utf-8')); res = project['resources']['resources']
    for f in files:
        r = next((r for r in res if r['name'] == f), None); sharp = not f.endswith(('Armor_Icon.png', 'Stun_Icon.png', 'storm_Icon.png', 'Rain_Icon.png'))   # pixel art stays sharp; the flat status badges stay smooth
        if r: r['smoothed'] = not sharp
        else: res.append({'file': f, 'kind': 'image', 'metadata': '', 'name': f, 'smoothed': not sharp, 'userAdded': True})
    pp.write_text(json.dumps(project, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    sp = ROOT / 'layouts/game-scene.json'; scene = json.loads(sp.read_text(encoding='utf-8')); objects = {o['name']: o for o in scene['objects']}
    enemy = objects['Enemy']; template = next(a for a in enemy['animations'] if a['name'] == 'VoidGolemIdle_Down')
    enemy['animations'] = [a for a in enemy['animations'] if not a['name'].startswith('Joker')]
    for d in DIRS:
        v = views['Calm'][d]; W, H = v['CellWidth'] * v['Columns'], v['CellHeight'] * len(MODES)
        mask = [[{'x': W * .3, 'y': H * .3}, {'x': W * .7, 'y': H * .3}, {'x': W * .7, 'y': H * .95}, {'x': W * .3, 'y': H * .95}]]
        for m in MODES:
            a = copy.deepcopy(template); a['name'] = f'Joker{m}_{d}'
            a['directions'][0]['looping'] = m in ('Idle', 'Move')
            for s in a['directions'][0]['sprites']: s['image'] = v['Image']; s['customCollisionMask'] = copy.deepcopy(mask)
            enemy['animations'].append(a)
    idx = objects['IndexMonsterImage']; t = next(a for a in idx['animations'] if a['name'] == 'VoidGolemIdle_Down')
    idx['animations'] = [a for a in idx['animations'] if a['name'] != 'JokerIdle_Down']
    a = copy.deepcopy(t); a['name'] = 'JokerIdle_Down'
    for s in a['directions'][0]['sprites']: s['image'] = f'{OUT}/Joker_Portrait.png'; s['hasCustomCollisionMask'] = False; s['customCollisionMask'] = []
    idx['animations'].append(a)
    variables = scene['variables']; byname = {v['name']: v for v in variables}
    jt = dict(CFG['EnemyType'], Animation='JokerIdle_Down', AnimationPrefix='Joker', HP=boss['HP'], Armor=boss['Armor'], Speed=boss['Speed'], Reward=boss['Reward'])
    put_var(byname['EnemyTypes']['children'], to_var('Joker', jt))
    put_var(byname['MonsterPortraitConfig']['children'], to_var('Joker', {'Animation': 'JokerIdle_Down', 'Image': f'{OUT}/Joker_Portrait.png', 'VisualBounds': visual_bounds(ROOT / f'{OUT}/Joker_Portrait.png')}))
    data = {k: v for k, v in CFG.items() if k not in ('Note', 'EnemyType')}
    data.update(Views=views['Calm'], ViewsCorrupt=views['Corrupt'], Portrait=f'{OUT}/Joker_Portrait.png', Icon=f'{OUT}/Joker_Icon.png',
                CardStrip={'Image': f'{OUT}/Joker_Cards.png', 'FrameWidth': CARD_W, 'FrameHeight': CARD_H, 'Frames': 5})
    put_var(variables, to_var('JokerConfig', data))
    boss_sheets.health_bars(variables, put_var, to_var, 'Joker')
    sp.write_text(json.dumps(scene, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    # the Chapter 5 boss block selects Joker (stats stay in campaign-config.json; the old shield, surge and reserves go, as for every Archon)
    cp = ROOT / 'tools/campaign-config.json'; cc = json.loads(cp.read_text(encoding='utf-8')); b = next(c for c in cc['Chapters'] if c['Id'] == 5)['Boss']
    b.update(Type='Joker', Name=CFG['EnemyType']['Name'], ShieldPercent=0, ShieldSeconds=0, SurgeMultiplier=1, Reserves=[],
             Pattern="The Conductor's Repertoire: before every ability Joker draws one of four floating cards and shows it above his head: Jack summons troops, Queen heals and armours nearby troops, King's roots stun up to 3 towers, Ace slows towers with hail or freezes them with ice rain (click or tap a frozen tower 5 times to break it). Below 70% HP he chains two cards in a row; below 30% the rotation quickens. Watch the card, then answer it.")
    cp.write_text(json.dumps(cc, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    lock = subprocess.run([sys.executable, str(ROOT / 'tools/check-nova-lock.py')], capture_output=True, text=True)
    print(lock.stdout.strip())
    if lock.returncode: raise SystemExit('Nova Wisp lock broken after build')
    print('Joker built:', {d: (v['CellWidth'], v['CellHeight'], v['Anchor']) for d, v in views['Calm'].items()})


if __name__ == '__main__':
    main()
