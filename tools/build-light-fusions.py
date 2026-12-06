"""The Solar Prism hybrid Fusions: Star Cannon + Solar Prism (Helios Lance, Sunshard Cannon, Corona Repeater, Spectrum
Barrage) and Nebula Bloom + Solar Prism (Aurora Bloom, Prism Blight, Solarflare Bloom, Halo Cataclysm). Each one is a
single build pair (config Builds: 5-2 or 2-5 of each parent).

    python tools/build-light-fusions.py [--render] [--art] [--register] [--only HeliosLance|AuroraBloom]
    (no flag = --art --register; --only takes any Id from the config)

--render    Blender renders (E1-E3 base/head/showcase) from ArtSource/Blender/Tools/procedural/light_fusion.py into
            ArtSource/Blender/Renders/LightFusion/<Id>.
--art       Painted finish, motion atlas, previews, shadow, Index portraits, effect atlases (and the poison
            pool / status icon where configured) into each tower's Art.Folder. File names carry REV so GDevelop never shows a stale image.
--register  Registers everything natively, like tools/build-prism-fusion.py does for Prismatic Sovereign: resources, the
            owner object + ArtSource preload object, a FusionCatalog entry with the tower's one build pair,
            FusionEvolutionConfig / Art entries (Kits lance, aurora, shard, corona, spectrum, blight, flare, halo), Index / preview animations, footprint, Fusion_* SFX and the
            light-fusion-runtime.js event.

Config: tools/light-fusion-config.json. Sounds: tools/light-fusion-audio.py. build-fusion-evolution.py rewrites the
Fusion pack variables, so it calls register() again at its end.
"""
import copy, json, math, runpy, subprocess, sys, uuid, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / 'tools/light-fusion-config.json').read_text(encoding='utf-8-sig'))
REV = 'r1'
CLIPS = [('Idle', 8, 8), ('AimReady', 4, 10), ('Charge', 6, 14), ('Firing', 6, 18)]
LABELS = {'StarCannonTower': 'Star Cannon', 'NebulaBloomTower': 'Nebula Bloom', 'SolarPrismTower': 'Solar Prism'}
RUNTIME = 'light-fusion-runtime.js'


def rel(p): return p.relative_to(ROOT).as_posix()
def read(p): return json.loads((ROOT / p).read_text(encoding='utf-8-sig'))
def save(p, d):
    text = json.dumps(d, ensure_ascii=False, indent=2) + '\n'
    if (ROOT / p).read_text(encoding='utf-8-sig') != text: (ROOT / p).write_text(text, encoding='utf-8')
def src(cfg): return ROOT / 'ArtSource/Blender/Renders/LightFusion' / cfg['Id']
def hexcol(h): v = int(h, 16); return (v >> 16) & 255, (v >> 8) & 255, v & 255


def pack(name, x):
    if isinstance(x, dict): return dict(name=name, type='structure', children=[pack(k, v) for k, v in x.items()])
    if isinstance(x, list): return dict(name=name, type='array', children=[pack(str(i), v) for i, v in enumerate(x)])
    return dict(name=name, type='boolean' if isinstance(x, bool) else 'string' if isinstance(x, str) else 'number', value=x)


def unpack(v):
    if v['type'] == 'structure': return {c['name']: unpack(c) for c in v.get('children', [])}
    if v['type'] == 'array': return [unpack(c) for c in v.get('children', [])]
    return v.get('value')


def render(cfg):
    subprocess.run(['D:/blender.exe', '-b', '--factory-startup', '--python', str(ROOT / 'ArtSource/Blender/Tools/procedural/light_fusion.py'),
                    '--', '--tower', cfg['BlenderTower'], '--out', str(src(cfg)), '--tier', '1,2,3', '--views', 'base,head,showcase',
                    '--samples', '64', '--size', '512'], check=True)


def muzzle_of(head, F):
    """Beam origin = the foremost opaque pixel of the head on the centre line (forward is up in the top view)."""
    a = np.asarray(head.getchannel('A'))
    col = a[:, F // 2 - 3:F // 2 + 4].max(1)
    ys = np.nonzero(col >= 96)[0]
    return [F // 2, int(ys[0]) + 3 if len(ys) else 6]


def glow_frame(head, amp, hue, tint):
    """Pulse the tower's own emissive colour: warm sun/amber for Helios, toxin green for Aurora, plus the hot highlights."""
    a = np.asarray(head, float); rgb, al = a[..., :3], a[..., 3:4] / 255
    lum = rgb @ [.299, .587, .114] / 255
    if hue == 'warm': key = np.clip((rgb[..., 0] - rgb[..., 2]) / 255 * 1.4 - .25, 0, 1)
    elif hue == 'cool': key = np.clip((rgb[..., 2] - rgb[..., 0]) / 255 * 1.8 - .1, 0, 1)
    elif hue == 'violet': key = np.clip(((rgb[..., 0] + rgb[..., 2]) / 2 - rgb[..., 1]) / 255 * 2.0 - .1, 0, 1)
    else: key = np.clip((rgb[..., 1] - rgb[..., 0]) / 255 * 2.2 - .1, 0, 1)
    mask = (key + np.clip((lum - .82) * 5, 0, 1))[..., None] * al
    out = np.clip(rgb * (1 + mask * amp) + mask * amp * np.array(tint), 0, 255)
    return Image.fromarray(np.dstack([out, a[..., 3:4]]).astype(np.uint8), 'RGBA')


def flare(size, frames, tint, seed, warm):
    """Expanding ring + light rays + white core flash, one frame per column (tinted per tower)."""
    rng = np.random.default_rng(seed); col = np.array(tint) / 255
    ring_col = np.array([1, .78, .38]) if warm is True else np.array([.55, 1, .75]) if warm is False else np.clip(col * 1.15, 0, 1)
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
        c = np.clip(core[..., None] + ring[..., None] * ring_col + ray[..., None] * col, 0, None)
        c = c / np.maximum(c.max(-1, keepdims=True), 1)
        strip.paste(Image.fromarray((np.dstack([c, a]) * 255).astype(np.uint8), 'RGBA'), (k * size, 0))
    return strip


def pool(size, frames, seed):
    """Aurora Bloom poison pool: a soft green glow with drifting violet aurora bands and sparkles. Loops seamlessly."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:size, 0:size] + .5 - size / 2; r = np.hypot(x, y) / (size / 2); th = np.arctan2(y, x)
    sparks = [(rng.uniform(0, math.tau), rng.uniform(.1, .8), rng.uniform(0, math.tau)) for _ in range(14)]
    strip = Image.new('RGBA', (size * frames, size))
    for k in range(frames):
        w = math.tau * k / frames
        edge = np.clip((1 - r) / .35, 0, 1) ** 1.4
        bands = .5 + .5 * np.sin(th * 3 + w + 4 * r) * np.sin(th * 2 - w * 2 + 2)
        body = edge * (.42 + .25 * bands)
        rim = np.exp(-((r - .8 - .04 * math.sin(w)) / .08) ** 2) * .55
        spark = np.zeros_like(r)
        for a0, rr, ph in sparks:
            sx, sy = math.cos(a0 + w * .25) * rr * size / 2, math.sin(a0 + w * .25) * rr * size / 2
            spark += np.exp(-((x - sx) ** 2 + (y - sy) ** 2) / 6) * (.5 + .5 * math.sin(w * 2 + ph))
        a = np.clip(body + rim + spark * .9, 0, 1)
        green = np.array([.3, 1, .6]); violet = np.array([.72, .5, 1])
        c = body[..., None] * (green * (1 - bands[..., None] * .55) + violet * bands[..., None] * .55) + rim[..., None] * green + spark[..., None]
        c = np.clip(c / np.maximum(a[..., None], 1e-3), 0, 1)
        strip.paste(Image.fromarray((np.dstack([c, a]) * 255).astype(np.uint8), 'RGBA'), (k * size, 0))
    return strip


def status_icon():
    """48 px poison status icon for Aurora Bloom (a green crystal flower with a violet rim)."""
    S = 192; im = Image.new('RGBA', (S, S)); d = ImageDraw.Draw(im); c = S / 2
    for k in range(6):
        a = math.tau * k / 6 - math.pi / 2; tip = (c + math.cos(a) * 82, c + math.sin(a) * 82)
        l = (c + math.cos(a - .42) * 34, c + math.sin(a - .42) * 34); rr = (c + math.cos(a + .42) * 34, c + math.sin(a + .42) * 34)
        d.polygon([(c, c), l, tip, rr], fill=(150, 90, 230, 255) if k % 2 else (110, 60, 200, 255), outline=(30, 12, 50, 255), width=6)
    d.ellipse((c - 34, c - 34, c + 34, c + 34), fill=(70, 230, 140, 255), outline=(20, 60, 30, 255), width=6)
    d.ellipse((c - 14, c - 18, c + 6, c + 2), fill=(220, 255, 230, 255))
    glow = im.getchannel('A').filter(ImageFilter.GaussianBlur(8))
    halo = Image.new('RGBA', (S, S), (90, 255, 160, 0)); halo.putalpha(glow.point(lambda v: int(v * .6)))
    return Image.alpha_composite(halo, im).resize((48, 48), Image.Resampling.LANCZOS)


def art(cfg):
    finish = runpy.run_path(str(ROOT / 'ArtSource/Blender/Tools/procedural/solar_prism_post.py'))['finish']
    S, A = src(cfg), cfg['Art']; ART = ROOT / A['Folder']; F = A['Frame']; P = cfg['Prefix']
    tmp = S / 'post'; tmp.mkdir(parents=True, exist_ok=True)
    for folder in ('e1', 'e2', 'e3', 'index', 'vfx'): (ART / folder).mkdir(parents=True, exist_ok=True)
    keep = set()

    def out(path, im):
        im.save(path); keep.add(path.resolve()); return path

    meta = {'tiers': [], 'effects': {}}
    for tier in (1, 2, 3):
        d = ART / f'e{tier}'
        for view in ('base', 'head'): finish(S / f'{P}_E{tier}_{view}.png', tmp / f'E{tier}_{view}.png', 3, 2, F)
        base = Image.open(tmp / f'E{tier}_base.png').convert('RGBA'); head = Image.open(tmp / f'E{tier}_head.png').convert('RGBA')
        out(d / f'base_{REV}.png', base)
        atlas = Image.new('RGBA', (F * 8, F * len(CLIPS))); muzzle = muzzle_of(head, F); clips = {}
        for row, (name, n, fps) in enumerate(CLIPS):
            rects = []
            for k in range(n):
                w = k / n * math.tau
                amp = {'Idle': .1 + .1 * math.sin(w), 'AimReady': .2 + .08 * math.sin(w), 'Charge': .25 + .5 * k / (n - 1),
                       'Firing': .6 + .15 * math.sin(w * 2)}[name]
                atlas.paste(glow_frame(head, amp, A['GlowHue'], A['Glow']), (k * F, row * F)); rects.append([k * F, row * F, F, F])
            clips[name] = {'frames': rects, 'fps': fps, 'loop': True, 'origin': [F // 2, F // 2], 'muzzles': [[muzzle]] * n}
        out(d / f'motion_{REV}.png', atlas)
        shadow_a = base.getchannel('A').filter(ImageFilter.GaussianBlur(7)).point(lambda v: int(v * .55))
        sh = Image.new('RGBA', (F, F), (12, 6, 22, 0)); sh.putalpha(shadow_a)
        shadow = Image.new('RGBA', (F, F)); shadow.paste(sh, (7, 10))      # cast toward lower right (key light upper left)
        if tier == 3: out(ART / f'shadow_{REV}.png', shadow)
        out(d / f'preview_{REV}.png', Image.alpha_composite(Image.alpha_composite(shadow, base), head))
        finish(S / f'{P}_E{tier}_showcase.png', tmp / f'E{tier}_showcase.png', 5, 3, 0)
        show = Image.open(tmp / f'E{tier}_showcase.png').convert('RGBA'); show = show.crop(show.getchannel('A').getbbox())
        k = 464 / max(show.size); show = show.resize((round(show.width * k), round(show.height * k)), Image.Resampling.LANCZOS)
        portrait = Image.new('RGBA', (512, 512)); portrait.alpha_composite(show, ((512 - show.width) // 2, (512 - show.height) // 2))
        out(ART / 'index' / f'e{tier}_portrait_{REV}.png', portrait)
        box = portrait.getchannel('A').point(lambda v: 255 if v >= 12 else 0).getbbox()
        meta['tiers'].append({'muzzle': muzzle, 'clips': clips, 'bounds': [box[0], box[1], box[2] - box[0], box[3] - box[1]]})
    warm = {'warm': True, 'toxin': False}.get(A['GlowHue'])          # cool / violet rings take the effect's own tint
    for i, (name, (world, fps, tint)) in enumerate(cfg['Effects'].items()):
        out(ART / 'vfx' / f'{name}_{REV}.png', flare(192, 8, hexcol(tint), 90 + i + 10 * (warm is True), warm))
        meta['effects'][name] = {'frames': [[k * 192, 0, 192, 192] for k in range(8)], 'fps': fps, 'loop': False, 'origin': [96, 96], 'size': world}
    if 'Pool' in cfg:
        p = cfg['Pool']; s = p['Size']
        out(ART / 'vfx' / f'Pool_{REV}.png', pool(s, p['Frames'], 7))
        meta['effects']['Pool'] = {'frames': [[k * s, 0, s, s] for k in range(p['Frames'])], 'fps': p['Fps'], 'loop': True, 'origin': [s // 2, s // 2],
                                   'size': s, 'layer': 'Below enemies'}
    if 'Pool' in cfg or cfg.get('StatusIcon'): out(ART / 'vfx' / f'PoisonStatus_{REV}.png', status_icon())
    for p in ART.rglob('*.png'):           # superseded revisions of this tower's own generated images
        if p.resolve() not in keep: p.unlink()
    (S / 'atlas-meta.json').write_text(json.dumps(meta, indent=1), encoding='utf-8')
    print(cfg['Id'], 'art written to', rel(ART))


def recipes(cfg):
    """The tower's own build pair (Builds: one 5-2 or 2-5 build of each parent). Each pair of builds is a different Fusion."""
    (a, b), (pa, pb) = cfg['Pair'], cfg['Builds']
    recipe = [{'Type': t, 'Path1': p[0], 'Path2': p[1], 'Label': f'{LABELS[t]} {p[0]}-{p[1]}'} for t, p in ((a, pa), (b, pb))]
    return [{'Id': f'{cfg["Prefix"].lower()}_{pa[0]}{pa[1]}_{pb[0]}{pb[1]}', 'Name': cfg['Name'], 'Recipe': recipe}]


def register_one(cfg, project, scene, objects, variables, setvar):
    ID, A = cfg['Id'], cfg['Art']; ART = ROOT / A['Folder']; F = A['Frame']
    meta = json.loads((src(cfg) / 'atlas-meta.json').read_text(encoding='utf-8'))
    resources = project['resources']['resources']; prefix = rel(ART) + '/'
    resources[:] = [r for r in resources if not r['name'].startswith(prefix)]
    for f in sorted(ART.rglob('*.png')):
        resources.append({'name': rel(f), 'file': rel(f), 'kind': 'image', 'smoothed': True, 'userAdded': True, 'metadata': ''})
    for f in sorted((ART / 'audio').glob('*.wav')):
        resources.append({'name': rel(f), 'file': rel(f), 'kind': 'audio', 'metadata': '', 'preloadAsSound': True, 'preloadAsMusic': False, 'preloadInCache': False, 'userAdded': True})
    img = lambda p: rel(ART / p)

    def animation(name, image):
        entry = copy.deepcopy(objects['StarburstGhost']['animations'][0]); entry['name'] = name
        entry['directions'][0]['sprites'][0]['image'] = image; return entry

    def use(obj, name, image):
        anims = objects[obj]['animations']; anims[:] = [a for a in anims if a['name'] != name] + [animation(name, image)]

    balance = unpack(variables['FusionEvolutionConfig']); spec = copy.deepcopy(cfg['Balance'])
    for tier, name in zip(spec['Tiers'], cfg['TierNames']): tier['Name'] = name
    spec['Beam'] = cfg['Beam']; balance['Towers'][ID] = spec; setvar('FusionEvolutionConfig', balance)
    sfx = next(c for c in variables['AudioConfig']['children'] if c['name'] == 'SFX')['children']
    sound = {}
    for cue, a in cfg['Audio'].items():
        f = ART / 'audio' / f'{cue}.wav'
        with wave.open(str(f)) as w: duration = round(w.getnframes() / w.getframerate(), 3)
        key = 'Fusion_' + cue; prominent = cue.endswith(('materialization', 'ascension', 'zenith', 'veil'))
        sfx[:] = [c for c in sfx if c['name'] != key] + [pack(key, {'File': rel(f), 'Group': 'medium' if prominent else 'low', 'Gain': a['Gain'],
                                                                   'Duration': duration, 'Cooldown': a['Repeat'], 'VaryPitch': not prominent})]
        sound[cue] = key
    effects = {}
    for n, e in meta['effects'].items():
        effects[n] = {'file': img(f'vfx/{n}_{REV}.png'), **e}
    style = {'scale': A['ScaleWorldPerPixel'], 'shadow': img(f'shadow_{REV}.png'), 'projectiles': {}, 'sound': sound, 'tiers': [], 'effects': effects}
    for t, m in enumerate(meta['tiers'], 1):
        style['tiers'].append({'name': f'E{t}', 'base': img(f'e{t}/base_{REV}.png'), 'pivot': [F // 2, F // 2], 'facing': -90,
                               'muzzles': [m['muzzle']], 'clips': {n: {'file': img(f'e{t}/motion_{REV}.png'), **c} for n, c in m['clips'].items()}})
    art = json.loads(unpack(variables['FusionEvolutionArt'])); art['towers'][ID] = style
    setvar('FusionEvolutionArt', json.dumps(art, separators=(',', ':')))

    variants = recipes(cfg)
    catalog = variables['FusionCatalog']['children']
    catalog[:] = [r for r in catalog if unpack(r).get('Id') != ID]
    for i, r in enumerate(catalog): r['name'] = str(i)
    catalog.append(pack(str(len(catalog)), {'Id': ID, 'Name': cfg['Name'], 'Kind': cfg['Kind'], 'Animation': ID + '_E1', 'Hint': cfg['Hint'],
                                            'Description': spec['Tiers'][0]['Description'], 'AdaptiveVariants': False, 'Variants': variants}))
    portraits = variables['IndexPortraitCatalog']['children']
    for t, m in enumerate(meta['tiers'], 1):
        anim, image, pid = f'{ID}_E{t}', img(f'index/e{t}_portrait_{REV}.png'), ID if t == 1 else f'{ID}_E{t}'
        use('IndexShowcase', anim, image); use('SelectedTowerPreview', anim, img(f'e{t}/preview_{REV}.png'))
        portraits[:] = [p for p in portraits if p['name'] != pid] + [pack(pid, {'Animation': anim, 'Image': image, 'VisualBounds': m['bounds']})]
    use('StarburstGhost', ID, img(f'e1/preview_{REV}.png')); use('IndexTowerImage', ID + '_E1', img(f'index/e1_portrait_{REV}.png'))
    if 'Pool' in cfg or cfg.get('StatusIcon'): use('NebulaPoisonIcon', ID, img(f'vfx/PoisonStatus_{REV}.png'))
    foot = variables['TowerFootprints']['children']
    foot[:] = [c for c in foot if c['name'] != ID] + [pack(ID, {'AnchorX': .5, 'AnchorY': .5, 'Height': 64, 'Width': 64, 'Radius': spec['Radius'],
                                                                'SafetyGap': spec['SafetyGap'], 'RenderScale': 1})]

    fields = {n: 0 for n in ('TowerId', 'PurchasePrice', 'TotalInvestment', 'DamageDealt', 'Damage', 'AttackRange', 'AttackInterval', 'ProjectileSpeed',
                             'CurrentDamage', 'CurrentRange', 'CurrentAttackInterval', 'CurrentProjectileSpeed', 'SellValue', 'FootprintX', 'FootprintY',
                             'FootprintRadius', 'FootprintOffsetX', 'FootprintOffsetY', 'TargetId', 'ShotCounter', 'TurretFacing', 'RampBonus')}
    fields.update(TowerType=ID, TowerName=cfg['Name'], EvolutionTier=1, EvolutionPhase='Idle')
    atlas = [img(f'e{t}/motion_{REV}.png') for t in (1, 2, 3)] + [img(f'e{t}/base_{REV}.png') for t in (1, 2, 3)] + [style['shadow']] + [e['file'] for e in effects.values()]
    for name, anims, vars_ in ((ID, [(f'E{t}', img(f'e{t}/preview_{REV}.png')) for t in (1, 2, 3)], fields),
                               (ID + 'ArtSource', [(f'Atlas_{i:02}', p) for i, p in enumerate(atlas)], {})):
        obj = copy.deepcopy(objects['StarburstGhost'])
        obj.update(name=name, persistentUuid=str(uuid.uuid5(uuid.NAMESPACE_URL, 'starfall-bastion/' + name)),
                   variables=[pack(k, v) for k, v in vars_.items()], animations=[animation(a, i) for a, i in anims])
        scene['objects'][:] = [o for o in scene['objects'] if o['name'] != name] + [obj]
        objects[name] = obj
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
    print(f'Registered {ID}: {len(list(ART.rglob("*.png")))} images, {len(sound)} sounds, {len(variants)} recipes '
          + ' | '.join(' + '.join(r['Label'] for r in v['Recipe']) for v in variants))


def register(only=None):
    project, scene = read('Tower Defense.json'), read('layouts/game-scene.json')
    objects = {o['name']: o for o in scene['objects']}
    variables = {v['name']: v for v in scene['variables']}

    def setvar(name, value):
        i = scene['variables'].index(variables[name]); variables[name] = scene['variables'][i] = pack(name, value)
    for cfg in CONFIG['Towers']:
        if not only or cfg['Id'] == only: register_one(cfg, project, scene, objects, variables, setvar)
    # Runtime: one init event (after the other Fusion runtimes) holding the lance and aurora kits.
    mapping = read('tools/source-mapping.json')
    if not any(m[2] == RUNTIME for m in mapping):
        init = scene['events'][0]['events']; mapping.append([0, [len(init)], RUNTIME])
        init.append({'type': 'BuiltinCommonInstructions::JsCode', 'parameterObjects': '', 'useStrict': True, 'inlineCode': []})
    for index, children, file in mapping:
        if file != RUNTIME: continue
        event = scene['events'][index]
        for c in children: event = event['events'][c]
        event['inlineCode'] = (ROOT / 'tools' / RUNTIME).read_text(encoding='utf-8-sig').splitlines()
    save('Tower Defense.json', project); save('layouts/game-scene.json', scene); save('tools/source-mapping.json', mapping)


if __name__ == '__main__':
    args = sys.argv[1:]
    only = args[args.index('--only') + 1] if '--only' in args else None
    flags = {a for a in args if a.startswith('--') and a != '--only'} or {'--art', '--register'}
    for cfg in CONFIG['Towers']:
        if only and cfg['Id'] != only: continue
        if '--render' in flags: render(cfg)
        if '--art' in flags: art(cfg)
    if '--register' in flags: register(only)
