"""Prismatic Sovereign: the Solar Prism 5-2 + Solar Prism 2-5 pure Fusion.

    python tools/build-prism-fusion.py [--render] [--art] [--register]      (no flag = --art --register)

--render    Blender renders (E1-E3 base/head/showcase) into ArtSource/Blender/Renders/SolarPrism/fusion.
--art       Painted finish, motion atlas, previews, shadow, Index portraits and effect atlases into
            assets/towers/prism_fusion/ (file names carry REV so GDevelop never shows a cached old image).
--register  Registers everything natively: resources, the PrismaticSovereign owner object, FusionCatalog recipe,
            FusionEvolutionConfig / FusionEvolutionArt entries (Kit "prism"), Index and preview animations,
            footprint, Fusion_* SFX and the prism-fusion-runtime.js event.

build-fusion-evolution.py rewrites FusionEvolutionConfig / FusionEvolutionArt from the original five-family
pack, so it calls register() again at its end. Sounds come from tools/prism-fusion-audio.py.
"""
import copy, json, math, runpy, subprocess, sys, uuid, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / 'tools/prism-fusion-config.json').read_text(encoding='utf-8-sig'))
ID, REV = CFG['Id'], 'r1'
SRC = ROOT / 'ArtSource/Blender/Renders/SolarPrism/fusion'
ART = ROOT / CFG['Art']['Folder']
F = CFG['Art']['Frame']; PX = F / 3.4            # frame pixels per Blender unit (ortho scale 3.4)
BARREL = [.5, .58, .64]                          # barrel length per tier (prism_fusion.py)
CLIPS = [('Idle', 8, 8), ('AimReady', 4, 10), ('Charge', 6, 14), ('Firing', 6, 18)]
EFFECTS = {'AscendToE2': (200, 22, 0x9fc8ff), 'AscendToE3': (230, 22, 0xffe2a0), 'Coronation': (170, 20, 0xfff1c8)}


def rel(p): return p.relative_to(ROOT).as_posix()
def read(p): return json.loads((ROOT / p).read_text(encoding='utf-8-sig'))
def save(p, d):
    text = json.dumps(d, ensure_ascii=False, indent=2) + '\n'
    if (ROOT / p).read_text(encoding='utf-8-sig') != text: (ROOT / p).write_text(text, encoding='utf-8')


def pack(name, x):
    if isinstance(x, dict): return dict(name=name, type='structure', children=[pack(k, v) for k, v in x.items()])
    if isinstance(x, list): return dict(name=name, type='array', children=[pack(str(i), v) for i, v in enumerate(x)])
    return dict(name=name, type='boolean' if isinstance(x, bool) else 'string' if isinstance(x, str) else 'number', value=x)


def unpack(v):
    if v['type'] == 'structure': return {c['name']: unpack(c) for c in v.get('children', [])}
    if v['type'] == 'array': return [unpack(c) for c in v.get('children', [])]
    return v.get('value')


def render():
    subprocess.run(['D:/blender.exe', '-b', '--factory-startup', '--python', str(ROOT / 'ArtSource/Blender/Tools/procedural/prism_fusion.py'),
                    '--', '--out', str(SRC), '--tier', '1,2,3', '--views', 'base,head,showcase', '--samples', '64', '--size', '512'], check=True)


def geometry(tier):
    """Muzzle and refractor lens points in frame pixels (head scaled x1.3 in the render)."""
    tip = (.5 + BARREL[tier - 1] + .012) * 1.3
    c = F / 2; lens = []
    for s in (-1, 1):
        a = math.radians(90 + s * 38); lens.append([round(c + math.cos(a) * .754 * PX), round(c - math.sin(a) * .754 * PX)])
    return [round(c), round(c - tip * PX)], lens


def glow_frame(head, amp):
    a = np.asarray(head, float); rgb, al = a[..., :3], a[..., 3:4] / 255
    lum = rgb @ [.299, .587, .114] / 255
    mask = (np.clip((rgb[..., 2] - rgb[..., 0]) / 255 * 1.6, 0, 1) + np.clip((lum - .82) * 5, 0, 1))[..., None] * al
    out = np.clip(rgb * (1 + mask * amp) + mask * amp * np.array([40, 75, 130]), 0, 255)
    return Image.fromarray(np.dstack([out, a[..., 3:4]]).astype(np.uint8), 'RGBA')


def flare(size, frames, tint, seed):
    """Expanding gold ring + blue prism rays + white core flash, one frame per column."""
    rng = np.random.default_rng(seed); col = np.array([(tint >> 16) & 255, (tint >> 8) & 255, tint & 255]) / 255
    y, x = np.mgrid[0:size, 0:size] + .5 - size / 2; r = np.hypot(x, y) / (size / 2); th = np.arctan2(y, x)
    rays = np.zeros_like(r)
    for _ in range(14): rays += np.exp(-((np.angle(np.exp(1j * (th - rng.uniform(0, math.tau))))) / .045) ** 2) * rng.uniform(.4, 1)
    strip = Image.new('RGBA', (size * frames, size))
    for k in range(frames):
        p = (k + 1) / frames; fade = (1 - p) ** 1.3
        ring = np.exp(-((r - .2 - .72 * p) / (.05 + .04 * p)) ** 2) * fade
        ray = rays * np.clip(1 - r / (.35 + .65 * p), 0, 1) * fade * .8
        core = np.exp(-(r / (.28 * (1 - p) + .04)) ** 2) * fade
        a = np.clip(ring + ray + core, 0, 1)
        c = np.clip(core[..., None] * 1.0 + ring[..., None] * np.array([1, .78, .38]) + ray[..., None] * col, 0, None)
        c = c / np.maximum(c.max(-1, keepdims=True), 1)
        strip.paste(Image.fromarray((np.dstack([c, a]) * 255).astype(np.uint8), 'RGBA'), (k * size, 0))
    return strip


def art():
    finish = runpy.run_path(str(ROOT / 'ArtSource/Blender/Tools/procedural/solar_prism_post.py'))['finish']
    tmp = SRC / 'post'; tmp.mkdir(parents=True, exist_ok=True)
    for folder in ('e1', 'e2', 'e3', 'index', 'vfx'): (ART / folder).mkdir(parents=True, exist_ok=True)
    keep = set()

    def out(path, im):
        im.save(path); keep.add(path.resolve()); return path

    meta = {'tiers': [], 'effects': {}}
    for tier in (1, 2, 3):
        d = ART / f'e{tier}'
        for view in ('base', 'head'): finish(SRC / f'PF_E{tier}_{view}.png', tmp / f'E{tier}_{view}.png', 3, 2, F)
        base = Image.open(tmp / f'E{tier}_base.png').convert('RGBA'); head = Image.open(tmp / f'E{tier}_head.png').convert('RGBA')
        out(d / f'base_{REV}.png', base)
        atlas = Image.new('RGBA', (F * 8, F * len(CLIPS))); muzzle, lens = geometry(tier); clips = {}
        for row, (name, n, fps) in enumerate(CLIPS):
            rects = []
            for k in range(n):
                w = k / n * math.tau
                amp = {'Idle': .1 + .1 * math.sin(w), 'AimReady': .2 + .08 * math.sin(w), 'Charge': .25 + .5 * k / (n - 1),
                       'Firing': .6 + .15 * math.sin(w * 2)}[name]
                atlas.paste(glow_frame(head, amp), (k * F, row * F)); rects.append([k * F, row * F, F, F])
            clips[name] = {'frames': rects, 'fps': fps, 'loop': True, 'origin': [F // 2, F // 2], 'muzzles': [[muzzle, *lens]] * n}
        out(d / f'motion_{REV}.png', atlas)
        shadow_a = base.getchannel('A').filter(ImageFilter.GaussianBlur(7)).point(lambda v: int(v * .55))
        sh = Image.new('RGBA', (F, F), (12, 6, 22, 0)); sh.putalpha(shadow_a)
        shadow = Image.new('RGBA', (F, F)); shadow.paste(sh, (7, 10))      # cast toward lower right (key light upper left)
        if tier == 3: out(ART / f'shadow_{REV}.png', shadow)
        preview = Image.alpha_composite(Image.alpha_composite(shadow, base), head)
        out(d / f'preview_{REV}.png', preview)
        finish(SRC / f'PF_E{tier}_showcase.png', tmp / f'E{tier}_showcase.png', 5, 3, 0)
        show = Image.open(tmp / f'E{tier}_showcase.png').convert('RGBA'); show = show.crop(show.getchannel('A').getbbox())
        k = 464 / max(show.size); show = show.resize((round(show.width * k), round(show.height * k)), Image.Resampling.LANCZOS)
        portrait = Image.new('RGBA', (512, 512)); portrait.alpha_composite(show, ((512 - show.width) // 2, (512 - show.height) // 2))
        out(ART / 'index' / f'e{tier}_portrait_{REV}.png', portrait)
        box = portrait.getchannel('A').point(lambda v: 255 if v >= 12 else 0).getbbox()
        meta['tiers'].append({'muzzle': muzzle, 'lens': lens, 'clips': clips, 'bounds': [box[0], box[1], box[2] - box[0], box[3] - box[1]]})
    for i, (name, (world, fps, tint)) in enumerate(EFFECTS.items()):
        out(ART / 'vfx' / f'{name}_{REV}.png', flare(192, 8, tint, 70 + i))
        meta['effects'][name] = {'frames': [[k * 192, 0, 192, 192] for k in range(8)], 'fps': fps, 'loop': False, 'origin': [96, 96], 'size': world}
    for p in ART.rglob('*.png'):           # superseded revisions of this tower's own generated images
        if p.resolve() not in keep: p.unlink()
    (SRC / 'atlas-meta.json').write_text(json.dumps(meta, indent=1), encoding='utf-8')
    print('art written to', rel(ART))


def register():
    meta = json.loads((SRC / 'atlas-meta.json').read_text(encoding='utf-8'))
    project, scene = read('Tower Defense.json'), read('layouts/game-scene.json')
    resources = project['resources']['resources']; prefix = rel(ART) + '/'
    resources[:] = [r for r in resources if not r['name'].startswith(prefix)]
    for f in sorted(ART.rglob('*.png')):
        resources.append({'name': rel(f), 'file': rel(f), 'kind': 'image', 'smoothed': True, 'userAdded': True, 'metadata': ''})
    for f in sorted((ART / 'audio').glob('*.wav')):
        resources.append({'name': rel(f), 'file': rel(f), 'kind': 'audio', 'metadata': '', 'preloadAsSound': True, 'preloadAsMusic': False, 'preloadInCache': False, 'userAdded': True})
    img = lambda p: rel(ART / p)
    objects = {o['name']: o for o in scene['objects']}
    variables = {v['name']: v for v in scene['variables']}

    def animation(name, image):
        entry = copy.deepcopy(objects['StarburstGhost']['animations'][0]); entry['name'] = name
        entry['directions'][0]['sprites'][0]['image'] = image; return entry

    def use(obj, name, image):
        anims = objects[obj]['animations']; anims[:] = [a for a in anims if a['name'] != name] + [animation(name, image)]

    def setvar(name, value):
        i = scene['variables'].index(variables[name]); variables[name] = scene['variables'][i] = pack(name, value)

    # Balance (Kit "prism") and compact art, merged into the Fusion pack variables.
    balance = unpack(variables['FusionEvolutionConfig']); spec = copy.deepcopy(CFG['Balance'])
    for tier, name in zip(spec['Tiers'], CFG['TierNames']): tier['Name'] = name
    spec['Beam'] = CFG['Beam']; balance['Towers'][ID] = spec; setvar('FusionEvolutionConfig', balance)
    sfx = next(c for c in variables['AudioConfig']['children'] if c['name'] == 'SFX')['children']
    sound = {}
    for cue, a in CFG['Audio'].items():
        f = ART / 'audio' / f'{cue}.wav'
        with wave.open(str(f)) as w: duration = round(w.getnframes() / w.getframerate(), 3)
        key = 'Fusion_' + cue; prominent = cue.endswith(('materialization', 'ascension', 'coronation'))
        sfx[:] = [c for c in sfx if c['name'] != key] + [pack(key, {'File': rel(f), 'Group': 'medium' if prominent else 'low', 'Gain': a['Gain'],
                                                                   'Duration': duration, 'Cooldown': a['Repeat'], 'VaryPitch': not prominent})]
        sound[cue] = key
    style = {'scale': CFG['Art']['ScaleWorldPerPixel'], 'shadow': img(f'shadow_{REV}.png'), 'projectiles': {}, 'sound': sound, 'tiers': [],
             'effects': {n: {'file': img(f'vfx/{n}_{REV}.png'), **e} for n, e in meta['effects'].items()}}
    for t, m in enumerate(meta['tiers'], 1):
        style['tiers'].append({'name': f'E{t}', 'base': img(f'e{t}/base_{REV}.png'), 'pivot': [F // 2, F // 2], 'facing': -90,
                               'muzzles': [m['muzzle'], *m['lens']],
                               'clips': {n: {'file': img(f'e{t}/motion_{REV}.png'), **c} for n, c in m['clips'].items()}})
    art = json.loads(unpack(variables['FusionEvolutionArt'])); art['towers'][ID] = style
    setvar('FusionEvolutionArt', json.dumps(art, separators=(',', ':')))

    # Recipe, Index portraits, previews.
    labels = {'SolarPrismTower': 'Solar Prism'}
    recipe = [{**p, 'Label': f"{labels[p['Type']]} {p['Path1']}-{p['Path2']}"} for p in CFG['Recipe']]
    catalog = variables['FusionCatalog']['children']
    catalog[:] = [r for r in catalog if unpack(r).get('Id') != ID]
    for i, r in enumerate(catalog): r['name'] = str(i)
    catalog.append(pack(str(len(catalog)), {'Id': ID, 'Name': CFG['Name'], 'Kind': CFG['Kind'], 'Animation': ID + '_E1', 'Hint': CFG['Hint'],
                                            'Description': spec['Tiers'][0]['Description'], 'AdaptiveVariants': False,
                                            'Variants': [{'Id': 'fusion', 'Name': CFG['Name'], 'Recipe': recipe}]}))
    portraits = variables['IndexPortraitCatalog']['children']
    for t, m in enumerate(meta['tiers'], 1):
        anim, image, pid = f'{ID}_E{t}', img(f'index/e{t}_portrait_{REV}.png'), ID if t == 1 else f'{ID}_E{t}'
        use('IndexShowcase', anim, image); use('SelectedTowerPreview', anim, img(f'e{t}/preview_{REV}.png'))
        portraits[:] = [p for p in portraits if p['name'] != pid] + [pack(pid, {'Animation': anim, 'Image': image, 'VisualBounds': m['bounds']})]
    use('StarburstGhost', ID, img(f'e1/preview_{REV}.png')); use('IndexTowerImage', ID + '_E1', img(f'index/e1_portrait_{REV}.png'))
    foot = variables['TowerFootprints']['children']
    foot[:] = [c for c in foot if c['name'] != ID] + [pack(ID, {'AnchorX': .5, 'AnchorY': .5, 'Height': 64, 'Width': 64, 'Radius': spec['Radius'],
                                                                'SafetyGap': spec['SafetyGap'], 'RenderScale': 1})]

    # Native owner object (same shape as the other Fusion owners) + a preload registry for atlas-only images.
    fields = {n: 0 for n in ('TowerId', 'PurchasePrice', 'TotalInvestment', 'DamageDealt', 'Damage', 'AttackRange', 'AttackInterval', 'ProjectileSpeed',
                             'CurrentDamage', 'CurrentRange', 'CurrentAttackInterval', 'CurrentProjectileSpeed', 'SellValue', 'FootprintX', 'FootprintY',
                             'FootprintRadius', 'FootprintOffsetX', 'FootprintOffsetY', 'TargetId', 'ShotCounter', 'TurretFacing', 'RampBonus')}
    fields.update(TowerType=ID, TowerName=CFG['Name'], EvolutionTier=1, EvolutionPhase='Idle')
    for name, anims, variables_ in ((ID, [(f'E{t}', img(f'e{t}/preview_{REV}.png')) for t in (1, 2, 3)], fields),
                                    (ID + 'ArtSource', [(f'Atlas_{i:02}', p) for i, p in enumerate([img(f'e{t}/motion_{REV}.png') for t in (1, 2, 3)] +
                                     [img(f'e{t}/base_{REV}.png') for t in (1, 2, 3)] + [style['shadow']] + [e['file'] for e in style['effects'].values()])], {})):
        obj = copy.deepcopy(objects['StarburstGhost'])
        obj.update(name=name, persistentUuid=str(uuid.uuid5(uuid.NAMESPACE_URL, 'starfall-bastion/' + name)),
                   variables=[pack(k, v) for k, v in variables_.items()], animations=[animation(a, i) for a, i in anims])
        scene['objects'][:] = [o for o in scene['objects'] if o['name'] != name] + [obj]
    names = set()

    def walk(f):
        if 'objectName' in f: names.add(f['objectName'])
        for c in f.get('children', []): walk(c)
    walk(scene['objectsFolderStructure'])
    new = [{'objectName': n} for n in (ID, ID + 'ArtSource') if n not in names]
    if new:
        folder = next((f for f in scene['objectsFolderStructure']['children'] if f.get('folderName') == 'SOLAR PRISM'), None)
        if folder: folder['children'] += new
        else: scene['objectsFolderStructure']['children'].append({'folderName': 'SOLAR PRISM', 'children': new})

    # Runtime: one init event (after the Fusion runtimes) holding the prism beam kit.
    mapping = read('tools/source-mapping.json'); name = 'prism-fusion-runtime.js'
    if not any(m[2] == name for m in mapping):
        init = scene['events'][0]['events']; mapping.append([0, [len(init)], name])
        init.append({'type': 'BuiltinCommonInstructions::JsCode', 'parameterObjects': '', 'useStrict': True, 'inlineCode': []})
    for index, children, file in mapping:
        if file != name: continue
        event = scene['events'][index]
        for c in children: event = event['events'][c]
        event['inlineCode'] = (ROOT / 'tools' / name).read_text(encoding='utf-8-sig').splitlines()
    save('Tower Defense.json', project); save('layouts/game-scene.json', scene); save('tools/source-mapping.json', mapping)
    print(f'Registered {ID}: {len(list(ART.rglob("*.png")))} images, {len(sound)} sounds, recipe ' + ' + '.join(r['Label'] for r in recipe))


if __name__ == '__main__':
    flags = set(sys.argv[1:]) or {'--art', '--register'}
    if '--render' in flags: render()
    if '--art' in flags: art()
    if '--register' in flags: register()
