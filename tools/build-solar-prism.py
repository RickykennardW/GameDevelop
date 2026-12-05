"""Assemble Solar Prism (Tower 03) art from the Blender renders and register it in the project.

    python tools/build-solar-prism.py

Inputs: ArtSource/Blender/Renders/SolarPrism/production/ (made by solar_prism.py: SP_<a>_<b>_head.png for
the 27 legal states, SP_0_0_base.png, SP_3_0_base.png, SP_0_0_showcase.png) and the VFX written by
tools/solar-prism-vfx.py. Writes only Solar Prism files under assets/towers/solar_prism and
assets/ui/solar_prism, then adds Solar Prism objects/config/catalog entries/events to the Game Scene.
Idempotent: rerunning replaces Solar Prism entries only. Never touches Star Cannon or Nebula Bloom assets.
"""
import copy, json, math, sys, uuid
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'ArtSource/Blender/Tools/procedural'))
from solar_prism_post import finish  # noqa: E402

RENDERS = ROOT / 'ArtSource/Blender/Renders/SolarPrism/production'
ART = ROOT / 'assets/towers/solar_prism'; PREFIX = ART.relative_to(ROOT).as_posix()
# Revision tag in every published file name: GDevelop and its preview browser cache images by path, so a
# rebuilt sprite under an old name can keep showing the previous art until the editor is restarted.
REV = 'r2'
VFX = ROOT / 'ArtSource/Blender/Renders/SolarPrism/vfx'
PORTRAIT = ROOT / f'assets/ui/solar_prism/SolarPrism_Portrait_{REV}.png'
STATES = [(a, b) for a in range(6) for b in range(6) if not (a >= 3 and b >= 3)]


def read(p): return json.loads((ROOT / p).read_text(encoding='utf-8-sig'))
def save(p, d): (ROOT / p).write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def pack(name, x):
    if isinstance(x, dict): return dict(name=name, type='structure', children=[pack(k, v) for k, v in x.items()])
    if isinstance(x, list): return dict(name=name, type='array', children=[pack(str(i), v) for i, v in enumerate(x)])
    return dict(name=name, type='boolean' if isinstance(x, bool) else 'string' if isinstance(x, str) else 'number', value=x)


def unpack(v):
    if v['type'] == 'structure': return {c['name']: unpack(c) for c in v.get('children', [])}
    if v['type'] == 'array': return [unpack(c) for c in v.get('children', [])]
    return v.get('value')


def icons():
    """Native SVG symbols in the Nebula Bloom icon language (ivory/gold strokes, violet/cyan cores)."""
    sun = lambda r, n, long: ''.join(f'<path d="M64 {64 - r}L{64 + 5} {64 - r + 12}L64 {64 - r - long}L{64 - 5} {64 - r + 12}Z" transform="rotate({i * 360 / n} 64 64)" fill="url(#gold)"/>' for i in range(n))
    prism = '<path d="M64 22L104 92H24Z" fill="url(#ivory)"/><path d="M64 40L88 84H40Z" fill="url(#core)"/>'
    beam = lambda y, w: f'<path d="M14 {y}H114" stroke="url(#beam)" stroke-width="{w}" fill="none"/>'
    return {
        'SP_FocusPath': sun(26, 8, 22) + '<circle cx="64" cy="64" r="22" fill="url(#core)"/><circle cx="64" cy="64" r="9" fill="#fff8e6"/>',
        'SP_ScatterPath': prism + '<path d="M88 70L118 54M88 72L120 74M88 76L116 96" stroke="#9fe6ff" stroke-width="5" fill="none"/>',
        'SP_Focus1': '<ellipse cx="64" cy="64" rx="34" ry="44" fill="url(#core)"/><ellipse cx="56" cy="50" rx="10" ry="16" fill="#f4fbff" opacity=".85"/><circle cx="64" cy="64" r="44" fill="none" stroke="#e6c27a" stroke-width="7"/>',
        'SP_Focus2': '<path d="M24 50H70L104 64L70 78H24Z" fill="url(#ivory)"/><path d="M70 50L104 64L70 78Z" fill="url(#gold)"/>' + beam(64, 6) + '<circle cx="108" cy="64" r="10" fill="#fff6dc"/>',
        'SP_Focus3': '<path d="M18 96L44 72L64 84L104 30" fill="none" stroke="url(#beam)" stroke-width="10"/><path d="M92 26L110 24L106 42Z" fill="url(#gold)"/><circle cx="44" cy="72" r="7" fill="#9fe6ff"/><circle cx="64" cy="84" r="7" fill="#c4a0ff"/>',
        'SP_Focus4': '<path d="M30 24H98V66Q98 98 64 112Q30 98 30 66Z" fill="url(#ivory)"/><path d="M64 34L74 62L64 96L54 62Z" fill="#ff9a3a"/><path d="M44 50L54 60M84 50L74 60M46 84L56 76M82 84L72 76" stroke="#ffcf73" stroke-width="5"/>',
        'SP_Focus5': sun(30, 12, 22) + '<circle cx="64" cy="64" r="28" fill="url(#gold)"/><circle cx="64" cy="64" r="16" fill="#fff8e6"/><path d="M64 40L70 58L88 64L70 70L64 88L58 70L40 64L58 58Z" fill="#ffe3a0"/>',
        'SP_Scatter1': prism + '<path d="M20 30Q64 2 108 30" stroke="#9fe6ff" stroke-width="6" fill="none"/><path d="M102 20L112 32L98 36Z" fill="#9fe6ff"/>',
        'SP_Scatter2': prism + '<circle cx="64" cy="64" r="50" fill="none" stroke="#c4a0ff" stroke-width="4" stroke-dasharray="10 8"/><circle cx="110" cy="40" r="7" fill="#9fe6ff"/>',
        'SP_Scatter3': prism + '<path d="M86 66L120 60M86 72L118 96" stroke="#9fe6ff" stroke-width="6" fill="none"/>',
        'SP_Scatter4': prism + '<path d="M86 66L120 46M86 70L122 72M86 74L116 100" stroke="#9fe6ff" stroke-width="5" fill="none"/>',
        'SP_Scatter5': '<path d="M64 14L110 96H18Z" fill="url(#ivory)"/><path d="M64 34L94 88H34Z" fill="url(#core)"/><path d="M64 60L20 22M64 60L108 22M64 60L8 64M64 60L120 64" stroke="#9fe6ff" stroke-width="5" fill="none"/><circle cx="64" cy="62" r="9" fill="#fff8e6"/>',
    }


def write_icons(folder):
    defs = ('<defs><linearGradient id="ivory" x2="100%" y2="100%"><stop stop-color="#fff4d7"/><stop offset=".5" stop-color="#e4d9ed"/><stop offset="1" stop-color="#a28ec5"/></linearGradient>'
            '<linearGradient id="gold" x2="100%" y2="100%"><stop stop-color="#ffe7a8"/><stop offset=".5" stop-color="#e0a645"/><stop offset="1" stop-color="#a5661f"/></linearGradient>'
            '<linearGradient id="beam" x2="100%"><stop stop-color="#ffd27a"/><stop offset=".5" stop-color="#fff8e6"/><stop offset="1" stop-color="#c4a0ff"/></linearGradient>'
            '<radialGradient id="core"><stop stop-color="#f0fdff"/><stop offset=".3" stop-color="#9adeff"/><stop offset=".65" stop-color="#6a4ee8"/><stop offset="1" stop-color="#2a1a78"/></radialGradient></defs>')
    for name, body in icons().items():
        (folder / (name + '.svg')).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">{defs}<g stroke="#dec28b" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round">{body}</g></svg>', encoding='utf-8')


def post(src, dst, outline, paint=2, size=256):
    finish(str(src), str(dst), outline, paint, size)
    return Image.open(dst).convert('RGBA')


def head_shadow(head, offset=(4, 6)):
    a = head.getchannel('A').filter(ImageFilter.GaussianBlur(3)).point(lambda v: int(v * .42))
    sh = Image.new('RGBA', head.size, (8, 4, 20, 0)); sh.putalpha(a)
    out = Image.new('RGBA', head.size); out.alpha_composite(sh, offset); return out


def build_art(cfg):
    for folder in ['heads', 'bases', 'states', 'effects', 'ui']: (ART / folder).mkdir(parents=True, exist_ok=True)
    PORTRAIT.parent.mkdir(parents=True, exist_ok=True)
    bases = {}
    for key, src in (('Base', 'SP_0_0_base.png'), ('BaseMilestone', 'SP_3_0_base.png')):
        im = post(RENDERS / src, ART / f'bases/SP_{key}_{REV}.png', 2)
        # Soft ground shadow baked under the pedestal (light from the upper left), like the painted towers.
        a = im.getchannel('A').filter(ImageFilter.GaussianBlur(6)).point(lambda v: int(v * .55))
        sh = Image.new('RGBA', im.size, (6, 3, 14, 0)); sh.putalpha(a)
        out = Image.new('RGBA', im.size); out.alpha_composite(sh, (7, 10)); out.alpha_composite(im)
        out.save(ART / f'bases/SP_{key}_{REV}.png', optimize=True); bases[key] = out
    cfg['Bases'] = {k: f'{PREFIX}/bases/SP_{k}_{REV}.png' for k in bases}
    cfg['States'] = {}
    for a, b in STATES:
        key = f'{a}_{b}'; head = post(RENDERS / f'SP_{key}_head.png', ART / f'heads/SP_Head_{key}_{REV}.png', 2)
        base_key = 'BaseMilestone' if max(a, b) >= 3 else 'Base'
        comp = bases[base_key].copy(); comp.alpha_composite(head_shadow(head)); comp.alpha_composite(head)
        comp.save(ART / f'states/SP_{key}_{REV}.png', optimize=True)
        cfg['States'][key] = {'Image': f'{PREFIX}/states/SP_{key}_{REV}.png', 'Head': f'{PREFIX}/heads/SP_Head_{key}_{REV}.png', 'Base': cfg['Bases'][base_key]}
    shot = post(RENDERS / 'SP_0_0_showcase.png', RENDERS / 'SP_0_0_showcase_final.png', 5, 3, 0)
    shot = shot.crop(shot.getchannel('A').point(lambda v: 255 if v > 10 else 0).getbbox())
    pad = int(max(shot.size) * .06); side = max(shot.size) + 2 * pad
    sq = Image.new('RGBA', (side, side)); sq.alpha_composite(shot, ((side - shot.width) // 2, (side - shot.height) // 2))
    sq.thumbnail((768, 768), Image.Resampling.LANCZOS); sq.save(PORTRAIT, optimize=True)
    cfg['Effects'] = {}
    for src in sorted(VFX.glob('*.png')):
        dst = ART / f'effects/{src.stem}_{REV}.png'; dst.write_bytes(src.read_bytes()); cfg['Effects'][src.stem] = dst.relative_to(ROOT).as_posix()
    assert len(cfg['Effects']) == 9, cfg['Effects']
    write_icons(ART / 'ui')
    # Drop superseded Solar Prism images (earlier revisions of these same generated files) so every file
    # under assets/ stays a registered resource. Only Solar Prism's own generated folders are touched.
    keep = {ROOT / p for p in [*cfg['Bases'].values(), *cfg['Effects'].values()] + [v for s in cfg['States'].values() for v in (s['Image'], s['Head'])]} | {PORTRAIT}
    for folder in [ART / f for f in ('heads', 'bases', 'states', 'effects')] + [PORTRAIT.parent]:
        for f in folder.glob('*.png'):
            if f not in keep: f.unlink()
    cfg['ArtSourceObject'] = 'SolarPrismArtSource'


def register(cfg):
    project = read('Tower Defense.json'); scene = read('layouts/game-scene.json')
    resources = project['resources']['resources']
    # Solar Prism owns these two folders: replace its entries wholesale so reruns stay idempotent.
    owned = (PREFIX + '/', PORTRAIT.parent.relative_to(ROOT).as_posix() + '/')
    resources[:] = [r for r in resources if not r['name'].startswith(owned)]
    for file in sorted([p for p in ART.rglob('*') if p.is_file() and p.suffix in ('.png', '.svg')] + [PORTRAIT]):
        path = file.relative_to(ROOT).as_posix()
        resources.append({'name': path, 'file': path, 'kind': 'image', 'smoothed': True, 'userAdded': True, 'metadata': ''})
    for file in sorted((ART / 'audio').glob('*.wav')):
        path = file.relative_to(ROOT).as_posix()
        resources.append({'name': path, 'file': path, 'kind': 'audio', 'metadata': '', 'preloadAsSound': True, 'preloadAsMusic': False, 'preloadInCache': False, 'userAdded': True})

    originals = {o['name']: o for o in scene['objects']}

    def animation(name, image):
        frame = copy.deepcopy(originals['StarCannonTower']['animations'][0]['directions'][0]['sprites'][0]); frame['image'] = image
        return {'name': name, 'useMultipleDirections': False, 'directions': [{'looping': True, 'timeBetweenFrames': .1, 'sprites': [frame]}]}

    def set_animation(obj, name, image):
        obj['animations'] = [a for a in obj['animations'] if a['name'] != name] + [animation(name, image)]

    common = {'TowerId': 0, 'PurchasePrice': cfg['Cost'], 'TotalInvestment': cfg['Cost'], 'DamageDealt': 0, 'Damage': round(cfg['BaseDPS'] * cfg['TickSeconds'], 4),
              'AttackRange': cfg['BaseRange'], 'AttackInterval': cfg['TickSeconds'], 'ProjectileSpeed': 0, 'Path1Level': 0, 'Path2Level': 0,
              'CurrentDamage': round(cfg['BaseDPS'] * cfg['TickSeconds'], 4), 'CurrentRange': cfg['BaseRange'], 'CurrentAttackInterval': cfg['TickSeconds'], 'CurrentProjectileSpeed': 0,
              'SellValue': math.floor(cfg['Cost'] * .7), 'TowerName': cfg['Name'], 'TowerType': 'SolarPrism', 'VisualKey': '0_0', 'ShotCounter': 0, 'SplashRadius': 0,
              'BeamPhase': 'Idle', 'BeamDPS': cfg['BaseDPS'], 'RampBonus': 0}
    preload = [(n, p) for n, p in cfg['Bases'].items()] + [('Head_' + k, s['Head']) for k, s in cfg['States'].items()] + list(cfg['Effects'].items())
    definitions = [('SolarPrismTower', [(k, s['Image']) for k, s in cfg['States'].items()], common), ('SolarPrismArtSource', preload, {})]
    for name, animations, variables in definitions:
        obj = next((o for o in scene['objects'] if o['name'] == name), None)
        if obj is None:
            obj = copy.deepcopy(originals['StarCannonTower']); obj.update(name=name, persistentUuid=str(uuid.uuid4()), effects=[], behaviors=[]); scene['objects'].append(obj)
        obj['variables'] = [pack(n, v) for n, v in variables.items()]; obj['animations'] = [animation(n, image) for n, image in animations]
    for a, b in STATES: set_animation(originals['SelectedTowerPreview'], f'SP_{a}_{b}', cfg['States'][f'{a}_{b}']['Image'])
    portrait = PORTRAIT.relative_to(ROOT).as_posix()
    set_animation(originals['TilePlacement_Indicator'], 'SolarPrismTower', cfg['States']['0_0']['Image'])
    set_animation(originals['TileType_Button'], 'SP_Portrait', portrait); set_animation(originals['IndexShowcase'], 'SP_Portrait', portrait)
    for path in sorted((ART / 'ui').glob('*.svg')): set_animation(originals['StarUpgradeIcon'], path.stem, path.relative_to(ROOT).as_posix())

    variables = {v['name']: v for v in scene['variables']}
    if 'SolarPrismConfig' in variables: scene['variables'][scene['variables'].index(variables['SolarPrismConfig'])] = pack('SolarPrismConfig', cfg)
    else: scene['variables'].append(pack('SolarPrismConfig', cfg))
    catalog = variables['TowerShopCatalog']; entry = {'Cost': cfg['Cost'], 'IconAnimation': 'SP_Portrait', 'Name': 'SOLAR PRISM', 'Type': 'SolarPrismTower'}
    current = next((v for v in catalog['children'] if unpack(v).get('Type') == 'SolarPrismTower'), None)
    if current: catalog['children'][catalog['children'].index(current)] = pack(current['name'], entry)
    else: catalog['children'].append(pack(str(len(catalog['children'])), entry))
    footprint = {'AnchorX': .5, 'AnchorY': .5, 'Height': 64, 'Radius': cfg['FootprintRadius'], 'SafetyGap': cfg['FootprintSafetyGap'], 'RenderScale': cfg['RenderScale'], 'Width': 64}
    box = Image.open(PORTRAIT).convert('RGBA').getchannel('A').point(lambda v: 255 if v >= 12 else 0).getbbox()
    for key, val in [('TowerFootprints', footprint), ('IndexPortraitCatalog', {'Animation': 'SP_Portrait', 'Image': portrait, 'VisualBounds': [box[0], box[1], box[2] - box[0], box[3] - box[1]]})]:
        owner = variables[key]; owner['children'] = [c for c in owner['children'] if c['name'] != 'SolarPrismTower'] + [pack('SolarPrismTower', val)]
    audio = variables['AudioConfig']; sfx = next(c for c in audio['children'] if c['name'] == 'SFX')
    sfx['children'] = [c for c in sfx['children'] if not c['name'].startswith('SolarPrism')] + [pack(k, v) for k, v in cfg.get('Audio', {}).items()]
    placeables = next(g for g in scene['objectsGroups'] if g['name'] == 'PlaceableTile')['objects']
    if not any(o['name'] == 'SolarPrismTower' for o in placeables): placeables.append({'name': 'SolarPrismTower'})
    names = set()

    def walk(f):
        if 'objectName' in f: names.add(f['objectName'])
        else:
            for c in f['children']: walk(c)
    walk(scene['objectsFolderStructure']); new = [{'objectName': n} for n, _, _ in definitions if n not in names]
    if new: scene['objectsFolderStructure']['children'].append({'folderName': 'SOLAR PRISM', 'children': new})

    mapping = read('tools/source-mapping.json')

    def event(file): return {'type': 'BuiltinCommonInstructions::JsCode', 'parameterObjects': '', 'useStrict': True, 'inlineCode': (ROOT / 'tools' / file).read_text(encoding='utf-8').splitlines()}
    if not any(m[2] == 'solar-prism-runtime.js' for m in mapping):
        index = len(scene['events'][0]['events']); scene['events'][0]['events'].append(event('solar-prism-runtime.js')); mapping.append([0, [index], 'solar-prism-runtime.js'])
    if not any(m[2] == 'solar-prism-combat.js' for m in mapping):
        # Straight after Nebula Bloom's tick, before the existing death/reward event.
        at = next(m[1][1] for m in mapping if m[2] == 'nebula-bloom-combat.js') + 1
        scene['events'][10]['events'][0]['events'].insert(at, event('solar-prism-combat.js'))
        for m in mapping:
            if m[0] == 10 and len(m[1]) >= 2 and m[1][0] == 0 and m[1][1] >= at: m[1][1] += 1
        mapping.append([10, [0, at], 'solar-prism-combat.js'])
    if not any(m[2] == 'solar-prism-render.js' for m in mapping):
        index = len(scene['events'][14]['events']); scene['events'][14]['events'].append(event('solar-prism-render.js')); mapping.append([14, [index], 'solar-prism-render.js'])
    save('Tower Defense.json', project); save('layouts/game-scene.json', scene); save('tools/source-mapping.json', mapping)
    return len(resources)


def sheet():
    """Visual QA artifact (validation/), not a gameplay resource."""
    out = Image.new('RGB', (6 * 150, 6 * 166), (15, 16, 35)); d = ImageDraw.Draw(out)
    for a in range(6):
        for b in range(6):
            x, y = b * 150, a * 166; d.text((x + 64, y + 143), f'{a}-{b}', fill=(220, 210, 240))
            if (a, b) in STATES:
                im = Image.open(ART / f'states/SP_{a}_{b}_{REV}.png').convert('RGBA'); im.thumbnail((134, 134), Image.Resampling.LANCZOS); out.paste(im, (x + 8, y + 4), im)
            else: d.text((x + 52, y + 60), 'LOCKED', fill=(94, 84, 110))
    out.save(ROOT / 'validation/Solar_Prism_27_States.png')


def main():
    cfg = read('tools/solar-prism-config.json')
    build_art(cfg); total = register(cfg); sheet()
    print('Solar Prism registered:', len(STATES), 'states;', len(cfg['Effects']), 'effects;', total, 'total resources')


if __name__ == '__main__':
    main()
