"""Assemble Gravity Spire (Tower 04) from its Blender renders and register it in the project.

    python tools/build-gravity-spire.py

Inputs: the 27 state layers and the hero shot made by ArtSource/Blender/Tools/procedural/gravity_spire.py and the textures of
tools/gravity-spire-vfx.py, all in GD_VALIDATION_HOME/gravity-spire (working files, outside the project), and the sounds already
written by tools/gravity-spire-audio.py. Writes only assets/towers/gravity_spire, assets/ui/gravity_spire and
assets/ui/shop/GS_ShopIcon.png, then the Gravity Spire entries of the Game Scene. Rerunning replaces Gravity Spire entries only.
"""
import copy, json, math, os, runpy, uuid
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
WORK = Path(os.environ.get('GD_VALIDATION_HOME', 'D:/GameDev/.gd-validation')) / 'gravity-spire'
KIT = runpy.run_path(str(ROOT / 'tools/build-solar-prism.py'), run_name='kit')
read, save, pack, unpack, STATES = (KIT[k] for k in ('read', 'save', 'pack', 'unpack', 'STATES'))
POST = ROOT / 'ArtSource/Blender/Tools/procedural'
finish = runpy.run_path(str(POST / 'solar_prism_post.py'))['finish']
ART = ROOT / 'assets/towers/gravity_spire'; PREFIX = ART.relative_to(ROOT).as_posix()
PORTRAIT = ROOT / 'assets/ui/gravity_spire/GravitySpire_Portrait.png'; SHOP = ROOT / 'assets/ui/shop/GS_ShopIcon.png'
TYPE, CANVAS, ORTHO = 'GravitySpireTower', 352, 2.95
LAYERS = ('base', 'crown', 'ring0', 'ring1', 'ring2')


def hole(a, b): return [.23, .24, .25, .29, .32, .37][a] + [0, 0, 0, .01, .015, .02][b]      # = gravity_spire.hole_radius


def icons():
    """Upgrade symbols in the same native SVG language as the other towers."""
    void = lambda r, x=64, y=64: f'<circle cx="{x}" cy="{y}" r="{r * 1.55}" fill="url(#disc)" stroke="none"/><circle cx="{x}" cy="{y}" r="{r}" fill="#05020c" stroke="#e7d4ff" stroke-width="3"/>'
    orbit = lambda rx, ry, rot, w=6: f'<ellipse cx="64" cy="64" rx="{rx}" ry="{ry}" transform="rotate({rot} 64 64)" fill="none" stroke="url(#gold)" stroke-width="{w}"/>'
    spike = lambda n, r0, r1, w, off=0: ''.join(f'<path d="M64 {64 - r1}L{64 + w} {64 - r0}H{64 - w}Z" transform="rotate({off + i * 360 / n} 64 64)" fill="url(#crystal)"/>' for i in range(n))
    arrows = lambda n, r: ''.join(f'<path d="M52 {64 - r}L64 {64 - r + 13}L76 {64 - r}" transform="rotate({i * 360 / n} 64 64)" fill="none" stroke="#c99bff" stroke-width="6"/>' for i in range(n))
    crack = '<path d="M64 20L56 46L70 58L52 78L62 108M56 46L34 38M70 58L98 50M52 78L28 88M58 92L84 100" fill="none" stroke="#f3a6ff" stroke-width="5"/>'
    lock = '<rect x="42" y="58" width="44" height="36" rx="6" fill="url(#ivory)"/><path d="M50 58V46a14 14 0 0 1 28 0v12" fill="none" stroke="url(#gold)" stroke-width="8"/><circle cx="64" cy="74" r="6" fill="#3a1276"/>'
    return {
        'GS_ControlPath': orbit(52, 22, -24) + void(20) + arrows(4, 56),
        'GS_DisruptPath': spike(8, 30, 58, 9) + void(18) + '<path d="M64 46L60 62L70 68L62 84" fill="none" stroke="#f3a6ff" stroke-width="4"/>',
        'GS_Control1': orbit(50, 20, -20, 9) + void(19) + arrows(3, 58),
        'GS_Control2': orbit(54, 54, 0, 5) + orbit(38, 16, 25) + void(15) + arrows(4, 54),
        'GS_Control3': '<path d="M64 12A52 52 0 1 1 12 64A40 40 0 1 1 64 104A28 28 0 1 1 92 64" fill="none" stroke="#a774ff" stroke-width="6"/>' + void(16),
        'GS_Control4': orbit(54, 22, 35) + orbit(54, 22, -35) + lock,
        'GS_Control5': orbit(56, 24, 0) + orbit(56, 24, 60) + orbit(56, 24, 120) + void(24),
        'GS_Disrupt1': ''.join(f'<circle cx="64" cy="64" r="{r}" fill="none" stroke="#b98aff" stroke-width="{w}" stroke-dasharray="{d}"/>' for r, w, d in ((52, 5, '14 8'), (38, 5, '10 6'))) + void(16),
        'GS_Disrupt2': orbit(52, 24, -30, 5) + void(16) + ''.join(f'<path d="M{x} {y - 10}L{x + 8} {y}L{x} {y + 10}L{x - 8} {y}Z" fill="url(#crystal)"/>' for x, y in ((20, 88), (106, 38), (84, 96))),
        'GS_Disrupt3': '<path d="M64 12L108 36V82L64 116L20 82V36Z" fill="url(#ivory)"/>' + crack,
        'GS_Disrupt4': void(17, 46, 50) + void(11, 92, 42) + void(13, 76, 92) + '<path d="M46 50L92 42L76 92Z" fill="none" stroke="url(#gold)" stroke-width="4"/>',
        'GS_Disrupt5': spike(6, 26, 62, 11) + spike(6, 28, 48, 8, 30) + void(21) + '<path d="M64 42L58 60L72 66L62 88" fill="none" stroke="#ffd3ff" stroke-width="5"/>',
    }


def status_icons():
    ring = '<circle cx="64" cy="64" r="56" fill="#170a30"/>'
    chev = '<path d="M34 34L64 58L94 34M34 66L64 90L94 66" fill="none" stroke="#c9a0ff" stroke-width="13"/>'
    down = '<path d="M64 24L52 50L72 62L54 84L64 106M52 50L30 44M72 62L98 54M54 84L34 92" fill="none" stroke="#ff93d8" stroke-width="10"/>'
    return {'GS_StatusSlowed': ring + chev, 'GS_StatusRooted': ring + '<path d="M36 28V100M64 22V106M92 28V100M28 46H100M28 82H100" fill="none" stroke="#b98aff" stroke-width="10"/>',
            'GS_StatusVulnerable': ring + down, 'GS_StatusSlowVulnerable': ring + '<path d="M22 40L42 58L62 40M22 66L42 84L62 66" fill="none" stroke="#c9a0ff" stroke-width="11"/><path d="M88 26L78 50L96 62L80 84L90 104" fill="none" stroke="#ff93d8" stroke-width="10"/>'}


def write_icons(folder):
    folder.mkdir(parents=True, exist_ok=True)
    defs = ('<defs><linearGradient id="ivory" x2="100%" y2="100%"><stop stop-color="#fff4d7"/><stop offset=".5" stop-color="#e4d9ed"/><stop offset="1" stop-color="#a28ec5"/></linearGradient>'
            '<linearGradient id="gold" x2="100%" y2="100%"><stop stop-color="#ffe7a8"/><stop offset=".5" stop-color="#e0a645"/><stop offset="1" stop-color="#a5661f"/></linearGradient>'
            '<linearGradient id="crystal" x2="100%" y2="100%"><stop stop-color="#ead2ff"/><stop offset=".5" stop-color="#9a4dff"/><stop offset="1" stop-color="#3c1290"/></linearGradient>'
            '<radialGradient id="disc"><stop offset=".6" stop-color="#f4e6ff"/><stop offset=".75" stop-color="#a04dff"/><stop offset="1" stop-color="#3a0f9a" stop-opacity="0"/></radialGradient></defs>')
    for name, body in {**icons(), **status_icons()}.items():
        (folder / (name + '.svg')).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">{defs}<g stroke="#dec28b" stroke-width="3" stroke-linejoin="round" stroke-linecap="round">{body}</g></svg>', encoding='utf-8')


def light(canvas, name, d, add=True):
    im = Image.open(WORK / f'vfx/{name}.png').convert('RGBA').resize((int(d), int(d)), Image.Resampling.LANCZOS); l = Image.new('RGBA', canvas.size); l.paste(im, ((canvas.width - im.width) // 2, (canvas.height - im.height) // 2))
    if not add: return Image.alpha_composite(canvas, l)
    glow = Image.new('RGB', canvas.size); glow.paste(l.convert('RGB'), mask=l.getchannel('A'))
    return Image.merge('RGBA', (*ImageChops.add(canvas.convert('RGB'), glow).split(), ImageChops.lighter(canvas.getchannel('A'), l.getchannel('A'))))


def build_art(cfg):
    for d in ('parts', 'states', 'effects', 'ui'): (ART / d).mkdir(parents=True, exist_ok=True)
    PORTRAIT.parent.mkdir(parents=True, exist_ok=True); cfg['States'] = {}; tmp = WORK / 'finish.png'; sheet = []
    for a, b in STATES:
        key = f'{a}_{b}'; L = {}
        for n in LAYERS:
            src = WORK / f'layers/GS_{key}_{n}.png'
            if not src.exists(): continue
            finish(str(src), str(tmp), 2 if n == 'base' else 1, 2, 0); im = Image.open(tmp).convert('RGBA')
            if n == 'base':                                   # soft ground shadow under the pedestal
                al = im.getchannel('A').filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * .5)); sh = Image.new('RGBA', im.size, (6, 3, 14, 0)); sh.putalpha(al)
                out = Image.new('RGBA', im.size); out.alpha_composite(sh, (9, 13)); out.alpha_composite(im); im = out
            L[n] = im
        assert 'base' in L and 'ring0' in L, key
        crops, frames, x = [], {}, 0
        for n, im in L.items():
            bb = im.getchannel('A').point(lambda v: 255 if v > 6 else 0).getbbox(); c = im.crop(bb); crops.append((c, x))
            frames[n] = [x, 0, c.width, c.height, round((CANVAS / 2 - bb[0]) / c.width, 5), round((CANVAS / 2 - bb[1]) / c.height, 5)]; x += c.width + 2
        atlas = Image.new('RGBA', (x, max(c.height for c, _ in crops)))
        for c, px in crops: atlas.paste(c, (px, 0))
        atlas.save(ART / f'parts/GS_{key}_parts.png', optimize=True)
        r = hole(a, b) * CANVAS / ORTHO; full = L['base'].copy()
        if 'crown' in L: full.alpha_composite(L['crown'])
        full = light(full, 'GS_Disc', r * 2.35 / .36); full = light(full, 'GS_Void', r * 2 / .81, False); full = light(full, 'GS_Streak', r * 2.2 / .36)
        for n in ('ring0', 'ring1', 'ring2'):
            if n in L: full.alpha_composite(L[n])
        full = full.resize((256, 256), Image.Resampling.LANCZOS); full.save(ART / f'states/GS_{key}.png', optimize=True); sheet.append((a, b, full))
        cfg['States'][key] = {'Image': f'{PREFIX}/states/GS_{key}.png', 'Parts': f'{PREFIX}/parts/GS_{key}_parts.png', 'Frames': frames, 'Hole': round(hole(a, b) * 256 / ORTHO, 3)}
    cfg['PartCanvas'] = CANVAS; cfg['Effects'] = {}
    for src in sorted((WORK / 'vfx').glob('GS_*.png')):
        (ART / f'effects/{src.name}').write_bytes(src.read_bytes()); cfg['Effects'][src.stem] = f'{PREFIX}/effects/{src.name}'
    finish(str(WORK / 'hero/GS_0_0_hero.png'), str(tmp), 5, 3, 0); shot = Image.open(tmp).convert('RGBA')
    shot = shot.crop(shot.getchannel('A').point(lambda v: 255 if v > 10 else 0).getbbox()); side = int(max(shot.size) * 1.12)
    sq = Image.new('RGBA', (side, side)); sq.alpha_composite(shot, ((side - shot.width) // 2, (side - shot.height) // 2)); sq.thumbnail((768, 768), Image.Resampling.LANCZOS); sq.save(PORTRAIT, optimize=True)
    runpy.run_path(str(POST / 'shop_icon_post.py'))['icon'](WORK / 'hero/GS_0_0_hero.png', SHOP, 'GS', 512)
    write_icons(ART / 'ui'); cfg['ArtSourceObject'] = 'GravitySpireArtSource'
    out = Image.new('RGB', (6 * 150, 6 * 166), (34, 31, 42)); d = ImageDraw.Draw(out)
    for a, b, im in sheet: t = im.resize((146, 146), Image.Resampling.LANCZOS); out.paste(t, (b * 150 + 2, a * 166), t); d.text((b * 150 + 64, a * 166 + 148), f'{a}-{b}', fill=(220, 210, 240))
    (ROOT / 'validation').mkdir(exist_ok=True); out.save(ROOT / 'validation/Gravity_Spire_27_States.png')


def register(cfg):
    project = read('Tower Defense.json'); scene = read('layouts/game-scene.json'); resources = project['resources']['resources']
    owned = (PREFIX + '/', PORTRAIT.parent.relative_to(ROOT).as_posix() + '/', SHOP.relative_to(ROOT).as_posix())
    resources[:] = [r for r in resources if not r['name'].startswith(owned)]
    for file in sorted([p for p in ART.rglob('*') if p.suffix in ('.png', '.svg')] + [PORTRAIT, SHOP]):
        path = file.relative_to(ROOT).as_posix(); resources.append({'name': path, 'file': path, 'kind': 'image', 'smoothed': True, 'userAdded': True, 'metadata': ''})
    for file in sorted((ART / 'audio').glob('*.wav')):
        path = file.relative_to(ROOT).as_posix(); resources.append({'name': path, 'file': path, 'kind': 'audio', 'metadata': '', 'preloadAsSound': True, 'preloadAsMusic': False, 'preloadInCache': False, 'userAdded': True})
    originals = {o['name']: o for o in scene['objects']}

    def animation(name, image):
        frame = copy.deepcopy(originals['StarCannonTower']['animations'][0]['directions'][0]['sprites'][0]); frame['image'] = image
        return {'name': name, 'useMultipleDirections': False, 'directions': [{'looping': True, 'timeBetweenFrames': .1, 'sprites': [frame]}]}

    def set_animation(obj, name, image): obj['animations'] = [a for a in obj['animations'] if a['name'] != name] + [animation(name, image)]

    common = {'TowerId': 0, 'PurchasePrice': cfg['Cost'], 'TotalInvestment': cfg['Cost'], 'DamageDealt': 0, 'Damage': cfg['Damage1'][0], 'AttackRange': cfg['BaseRange'], 'AttackInterval': cfg['Interval1'][0], 'ProjectileSpeed': 0,
              'Path1Level': 0, 'Path2Level': 0, 'CurrentDamage': cfg['Damage1'][0], 'CurrentRange': cfg['BaseRange'], 'CurrentAttackInterval': cfg['Interval1'][0], 'CurrentProjectileSpeed': 0, 'SellValue': math.floor(cfg['Cost'] * .7),
              'TowerName': cfg['Name'], 'TowerType': 'GravitySpire', 'VisualKey': '0_0', 'ShotCounter': 0, 'SplashRadius': 0, 'PulsePhase': 'Idle', 'SlowPercent': cfg['Slow1'][0], 'Vulnerability': 0}
    ui = f'{PREFIX}/ui/'; preload = [('Parts_' + k, s['Parts']) for k, s in cfg['States'].items()] + list(cfg['Effects'].items())
    status = [(n, f'{ui}GS_Status{n}.svg') for n in ('Slowed', 'Rooted', 'Vulnerable', 'SlowVulnerable')]
    definitions = [(TYPE, [(k, s['Image']) for k, s in cfg['States'].items()], common), ('GravitySpireArtSource', preload, {}), ('GravityStatusIcon', status, {'OwnerEnemyId': 0})]
    for name, animations, variables in definitions:
        obj = next((o for o in scene['objects'] if o['name'] == name), None)
        if obj is None: obj = copy.deepcopy(originals['StarCannonTower']); obj.update(name=name, persistentUuid=str(uuid.uuid4()), effects=[], behaviors=[]); scene['objects'].append(obj)
        obj['variables'] = [pack(n, v) for n, v in variables.items()]; obj['animations'] = [animation(n, image) for n, image in animations]
    for a, b in STATES: set_animation(originals['SelectedTowerPreview'], f'GS_{a}_{b}', cfg['States'][f'{a}_{b}']['Image'])
    portrait = PORTRAIT.relative_to(ROOT).as_posix()
    set_animation(originals['TilePlacement_Indicator'], TYPE, cfg['States']['0_0']['Image']); set_animation(originals['TileType_Button'], 'GS_Portrait', SHOP.relative_to(ROOT).as_posix()); set_animation(originals['IndexShowcase'], 'GS_Portrait', portrait)
    for name in icons(): set_animation(originals['StarUpgradeIcon'], name, f'{ui}{name}.svg')

    variables = {v['name']: v for v in scene['variables']}
    if 'GravitySpireConfig' in variables: scene['variables'][scene['variables'].index(variables['GravitySpireConfig'])] = pack('GravitySpireConfig', cfg)
    else: scene['variables'].append(pack('GravitySpireConfig', cfg))
    catalog = variables['TowerShopCatalog']; entry = {'Cost': cfg['Cost'], 'IconAnimation': 'GS_Portrait', 'Name': 'GRAVITY SPIRE', 'Type': TYPE}
    current = next((v for v in catalog['children'] if unpack(v).get('Type') == TYPE), None)
    if current: catalog['children'][catalog['children'].index(current)] = pack(current['name'], entry)
    else: catalog['children'].append(pack(str(len(catalog['children'])), entry))
    footprint = {'AnchorX': .5, 'AnchorY': .5, 'Height': 64, 'Radius': cfg['FootprintRadius'], 'SafetyGap': cfg['FootprintSafetyGap'], 'RenderScale': cfg['RenderScale'], 'Width': 64}
    box = Image.open(PORTRAIT).getchannel('A').point(lambda v: 255 if v >= 12 else 0).getbbox()
    for key, val in [('TowerFootprints', footprint), ('IndexPortraitCatalog', {'Animation': 'GS_Portrait', 'Image': portrait, 'VisualBounds': [box[0], box[1], box[2] - box[0], box[3] - box[1]]})]:
        owner = variables[key]; owner['children'] = [c for c in owner['children'] if c['name'] != TYPE] + [pack(TYPE, val)]
    sfx = next(c for c in variables['AudioConfig']['children'] if c['name'] == 'SFX')
    sfx['children'] = [c for c in sfx['children'] if not c['name'].startswith('GravitySpire')] + [pack(k, v) for k, v in cfg['Audio'].items()]
    placeables = next(g for g in scene['objectsGroups'] if g['name'] == 'PlaceableTile')['objects']
    if not any(o['name'] == TYPE for o in placeables): placeables.append({'name': TYPE})
    folder = next((c for c in scene['objectsFolderStructure']['children'] if c.get('folderName') == 'GRAVITY SPIRE'), None)
    if folder is None: folder = {'folderName': 'GRAVITY SPIRE', 'children': []}; scene['objectsFolderStructure']['children'].append(folder)
    have = {c.get('objectName') for c in folder['children']}; folder['children'] += [{'objectName': n} for n, _, _ in definitions if n not in have]

    mapping = read('tools/source-mapping.json')
    def event(file): return {'type': 'BuiltinCommonInstructions::JsCode', 'parameterObjects': '', 'useStrict': True, 'inlineCode': (ROOT / 'tools' / file).read_text(encoding='utf-8').splitlines()}
    known = {m[2] for m in mapping}
    for root, file in ((0, 'gravity-status-runtime.js'), (0, 'gravity-spire-runtime.js'), (14, 'gravity-spire-render.js')):
        if file not in known: scene['events'][root]['events'].append(event(file)); mapping.append([root, [len(scene['events'][root]['events']) - 1], file])
    if 'gravity-spire-combat.js' not in known:                # straight after Solar Prism's tick, before the death/reward event
        at = next(m[1][1] for m in mapping if m[2] == 'solar-prism-combat.js') + 1
        scene['events'][10]['events'][0]['events'].insert(at, event('gravity-spire-combat.js'))
        for m in mapping:
            if m[0] == 10 and len(m[1]) >= 2 and m[1][0] == 0 and m[1][1] >= at: m[1][1] += 1
        mapping.append([10, [0, at], 'gravity-spire-combat.js'])
    save('Tower Defense.json', project); save('layouts/game-scene.json', scene); save('tools/source-mapping.json', mapping)


if __name__ == '__main__':
    cfg = read('tools/gravity-spire-config.json'); build_art(cfg); register(cfg)
    print('Gravity Spire registered:', len(cfg['States']), 'states,', len(cfg['Effects']), 'effects,', len(cfg['Audio']), 'sounds')
