"""Compile 25 per-level campaign maps (5 chapter kits x 5 levels) from tools/chapter-maps.json.

Geometry: tools/chapter-map-geometry.py   Art: tools/map-art.py   Raster: tools/render-svg.py
Writes PNG art under assets/map/campaign/, the ChapterMaps scene variable, object animations,
resource registrations and the campaign MapId/Name links. Direct edits only, no backups.
Re-render is skipped for art whose SVG source hash is unchanged (tools/map-art-manifest.json).
"""
import base64, copy, hashlib, json, math, random, runpy, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
G = runpy.run_path(str(ROOT / 'tools/chapter-map-geometry.py'))
A = runpy.run_path(str(ROOT / 'tools/map-art.py'))
OUT = 'assets/map/campaign'
KINDS = ['GoldSmall', 'GoldLarge', 'Aether', 'Debris', 'Boulder', 'Landmark']
REMOVABLE = {'GoldSmall', 'GoldLarge', 'Aether', 'Debris'}
MAX_PROPS = 26  # Game Scene authors 28 Ground_Decoration instances


def var(name, value):
    if isinstance(value, dict):
        return {'name': name, 'type': 'structure', 'children': [var(k, v) for k, v in value.items()]}
    if isinstance(value, list):
        return {'name': name, 'type': 'array', 'children': [var(str(i), v) for i, v in enumerate(value)]}
    return {'name': name, 'type': 'boolean' if isinstance(value, bool) else 'number' if isinstance(value, (int, float)) else 'string', 'value': value}


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8-sig'))


def write(path, data):
    (ROOT / path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


# ----------------------------------------------------------------------------- geometry

def check_route(m, points, surface, width):
    l, t, r, b = (surface[k] for k in ('left', 'top', 'right', 'bottom'))
    for x, y in points:
        assert l + width / 2 <= x <= r - width / 2 and t + width / 2 <= y <= b - width / 2, (m['Id'], 'route leaves surface', x, y)
    crossings = A['find_crossings'](points, width)
    assert len(crossings) == m['Crossings'], (m['Id'], 'unexpected crossings', len(crossings), m['Crossings'])
    # Outside declared crossings, separate passes keep a tower-sized gap.
    cum = G['cumulative'](points)
    for i in range(0, len(points), 2):
        for j in range(i + 1, len(points), 2):
            if cum[j] - cum[i] < 260: continue
            d = math.dist(points[i], points[j])
            if d < width + 70 and not any(math.dist(points[i], c) < 150 for c in crossings):
                raise AssertionError((m['Id'], 'lanes too close', points[i], points[j], round(d)))
    return crossings


# ----------------------------------------------------------------------------- props

def place_props(m, points, surface, width, econ, crossings):
    rng = random.Random(m['Props']['Seed'])
    l, t, r, b = (surface[k] for k in ('left', 'top', 'right', 'bottom'))
    c, lv = m['Chapter'], m['Level']
    seg = list(zip(points, points[1:]))
    def dist(p):
        return min(G['point_segment'](p, a, q) for a, q in seg)
    cands = []
    for y in range(t + 60, b - 59, 20):
        for x in range(l + 60, r - 59, 20):
            if math.dist((x, y), points[0]) < 200 or math.dist((x, y), points[-1]) < 200: continue
            d = dist((x, y))
            if d < width / 2 + 30: continue
            cov = sum(1 for p in points[::2] if math.dist(p, (x, y)) < 210)
            cands.append((x, y, d, cov))
    placed = []
    def room(x, y, rad, spacing):
        if min(x - l, r - x, y - t, b - y) < rad + 8: return False
        return all(math.dist((x, y), (px, py)) >= rad + pr + spacing for _, px, py, _, pr in placed)
    def add(kind, x, y, size, rad):
        placed.append((kind, x, y, size, rad))
    # 1. No landmark centrepieces: the Blender island render carries the chapter identity.
    # 2. Removable resource rocks on prime tower spots near the road.
    want = ['GoldLarge'] * (1 + (c >= 3)) + ['GoldSmall'] * 2 + ['Aether'] * (1 if (c >= 2 and lv >= 3) or c >= 4 else 0) + ['Debris'] * (1 + (c >= 3))
    prime = sorted(cands, key=lambda cd: -cd[3] + rng.uniform(0, 3))
    for kind in want:
        size = econ[kind]['Size']; rad = size * .50 + 9  # runtime ellipse (.34 wide) sits .14 below centre
        for x, y, d, cov in prime:
            if width / 2 + rad + 6 <= d <= width / 2 + rad + 60 and room(x, y, rad, 150 if kind != 'Debris' else 110):
                add(kind, x, y, size, rad); break
    # 3. Permanent boulders that shape lanes without filling pockets.
    for _ in range(2 + (lv % 2)):
        size = econ['Boulder']['Size'] * rng.uniform(.85, 1.1); rad = size * .50 + 9
        opts = [cd for cd in cands if width / 2 + rad + 14 <= cd[2] <= width / 2 + rad + 120 and room(cd[0], cd[1], rad, 120)]
        if not opts: break
        x, y, d, cov = rng.choice(opts[: max(1, len(opts))])
        add('Boulder', x, y, size, rad)
    assert len(placed) <= MAX_PROPS
    return [[k, round(x, 1), round(y, 1), round(size / 64, 4)] for k, x, y, size, _ in placed], placed



# ----------------------------------------------------------------------------- Blender pipeline props

_MANIFEST = None


def blender_states():
    """{asset_id: {state: resource path}} from ArtSource/Tools/BlenderPipeline/asset_manifest.json."""
    global _MANIFEST
    if _MANIFEST is None:
        p = ROOT / 'ArtSource/Tools/BlenderPipeline/asset_manifest.json'
        data = json.loads(p.read_text(encoding='utf-8')) if p.exists() else {'assets': {}}
        _MANIFEST = {aid: {st: v['outputs'][0]['file'] for st, v in a['states'].items()} for aid, a in data['assets'].items()}
    return _MANIFEST


def blender_prop(kit, kind, state):
    asset = read('tools/chapter-maps.json').get('BlenderProps', {}).get(kit, {}).get(kind)
    if not asset: return None
    if state not in blender_states().get(asset, {}):
        raise SystemExit(f'BlenderProps {kit}/{kind} -> {asset} has no exported state {state}; run the Blender pipeline first')
    return f'{asset}_{state}'

# ----------------------------------------------------------------------------- art

def manifest_render(jobs):
    """Render only jobs whose SVG changed since the last build."""
    mpath = ROOT / 'tools/map-art-manifest.json'
    man = json.loads(mpath.read_text(encoding='utf-8')) if mpath.exists() else {}
    todo = []
    for svg, w, h, rel in jobs:
        digest = hashlib.sha256(svg.encode('utf-8')).hexdigest()
        if man.get(rel) == digest and (ROOT / rel).exists(): continue
        todo.append((svg, w, h, str(ROOT / rel), rel, digest))
    if todo:
        render = runpy.run_path(str(ROOT / 'tools/render-svg.py'))['render_many']
        for k in range(0, len(todo), 12):
            chunk = todo[k:k + 12]
            render([(s, w, h, out) for s, w, h, out, _, _ in chunk])
            for *_, rel, digest in chunk: man[rel] = digest
            mpath.write_text(json.dumps(man, indent=1, sort_keys=True) + '\n', encoding='utf-8')
            print(f'  rendered {min(k + 12, len(todo))}/{len(todo)}', flush=True)
    return len(todo)


LEVEL_JOBS = 'ArtSource/Blender/Levels/level_jobs.json'
LEVEL_GEN = 'ArtSource/Blender/Tools/procedural/level_terrain.py'
RECT_MARGIN = dict(left=44, top=40, right=44, bottom=120)  # island lip + cliff skirt around the play surface


def image_rect(surface):
    m = RECT_MARGIN
    return dict(x=surface['left'] - m['left'], y=surface['top'] - m['top'],
                w=surface['right'] - surface['left'] + m['left'] + m['right'], h=surface['bottom'] - surface['top'] + m['top'] + m['bottom'])


def render_levels(jobs, only=None, scale=1.0, samples=96):
    """Render level islands in Blender; skip jobs whose inputs and generator are unchanged."""
    import subprocess, tempfile
    blender = json.loads((ROOT / 'ArtSource/Tools/BlenderPipeline/pipeline_config.json').read_text(encoding='utf-8'))['blenderExecutable']
    gen = (ROOT / LEVEL_GEN).read_bytes()
    mpath = ROOT / 'tools/map-art-manifest.json'
    man = json.loads(mpath.read_text(encoding='utf-8')) if mpath.exists() else {}
    todo = []
    for job in jobs:
        rel = job['out']
        digest = hashlib.sha256(gen + json.dumps(job, sort_keys=True).encode() + f'{scale}/{samples}'.encode()).hexdigest()
        if only and job['id'] not in only: continue
        if not only and man.get(rel) == digest and (ROOT / rel).exists() and (ROOT / job['glow']).exists(): continue
        todo.append((job, digest))
    for job, digest in todo:
        absjob = dict(job, out=str(ROOT / job['out']), glow=str(ROOT / job['glow']))
        with tempfile.TemporaryDirectory(prefix='sb_level_') as tmp:
            jp = Path(tmp) / 'job.json'; jp.write_text(json.dumps([absjob]), encoding='utf-8')
            proc = subprocess.run([blender, '-b', '--factory-startup', '--python', str(ROOT / LEVEL_GEN), '--', '--jobs', str(jp),
                                   '--scale', str(scale), '--samples', str(samples)], capture_output=True, text=True, encoding='utf-8', errors='replace')
        if f'SB_LEVEL_DONE {job["id"]}' not in proc.stdout:
            raise SystemExit(f'Blender failed on level {job["id"]}:\n' + (proc.stdout + proc.stderr)[-4000:])
        print('  ' + next(l for l in proc.stdout.splitlines() if l.startswith('SB_LEVEL_DONE')), flush=True)
        man[job['out']] = digest
        mpath.write_text(json.dumps(man, indent=1, sort_keys=True) + '\n', encoding='utf-8')
    return len(todo)


def compile_maps():
    cfg = read('tools/chapter-maps.json'); surface = cfg['Surface']; width = cfg['Scale']['PathWidth']; econ = cfg['Economy']
    kits = {k['Id']: k for k in cfg['Kits']}
    maps, art, jobs = [], [], []
    sf = tuple(surface[k] for k in ('left', 'top', 'right', 'bottom'))
    for src in cfg['Maps']:
        m = copy.deepcopy(src); kit = kits[m['Kit']]
        points = G['sample'](m['Corners'], m['Radius'])
        crossings = check_route(m, points, surface, width)
        decorations, placed = place_props(m, points, surface, width, econ, crossings)
        base = f'{OUT}/{m["Kit"]}'
        compiled = dict(
            Id=m['Id'], Chapter=m['Chapter'], Level=m['Level'], Kit=m['Kit'], Name=m['Name'], Baked=True,
            Width=width, Surface=surface, MainRows=[], Points=[{'X': x, 'Y': y} for x, y in points],
            Length=round(G['length'](points), 4), Turns=G['turns'](points), Crossings=len(crossings),
            Decorations=decorations, Animation='Map_baked', Image=f'{base}/level_{m["Id"]}.png', ImageRect=image_rect(surface),
            Ground=f'{base}/ground.png', Glow=f'{base}/glow_{m["Id"]}.png', Ambient=kit['Ambient'],
            Badges={b: f'{OUT}/badges/badge_{b}.png' for b in ('gold', 'aether', 'debris')},
            PropAnimations={k: blender_prop(m['Kit'], k, 'intact') or f'Prop_{m["Kit"]}_{k}' for k in KINDS},
            PropStates={k: blender_states()[cfg['BlenderProps'][m['Kit']][k]] for k in KINDS if blender_prop(m['Kit'], k, 'intact')},
            BackdropAnimation='Backdrop_' + m['Kit'],
            Palette=dict(kit['Palette'], Prop='255;255;255', Stone='#000000', Ground='#000000', Road='#000000', Edge='#000000'),
            Description=kit['Description'], Challenge=kit['Challenge'], ChapterName=kit['Name'])
        maps.append(compiled)
        r = image_rect(surface)
        jobs.append(dict(id=m['Id'], kit=m['Kit'], seed=m['Props']['Seed'], surface=list(sf), rect=[r['x'], r['y'], r['w'], r['h']], width=width,
                         points=[[round(x, 2), round(y, 2)] for x, y in points], pads=[[k, round(x, 1), round(y, 1), round(rad, 1)] for k, x, y, size, rad in placed],
                         out=f'{base}/level_{m["Id"]}.png', glow=f'{base}/glow_{m["Id"]}.png'))
    for kid in kits:
        base = f'{OUT}/{kid}'
        art += [(A['prop_svg'](kid, k), 256, 256, f'{base}/{k}.png') for k in KINDS]
        art += [(A['ground_tile_svg'](kid), 256, 256, f'{base}/ground.png'), (A['backdrop_svg'](kid), 1280, 720, f'{base}/backdrop.png')]
    art += [(A['badge_svg'](b), 128, 128, f'{OUT}/badges/badge_{b}.png') for b in ('gold', 'aether', 'debris')]
    (ROOT / LEVEL_JOBS).parent.mkdir(parents=True, exist_ok=True)
    (ROOT / LEVEL_JOBS).write_text(json.dumps(jobs, indent=1) + '\n', encoding='utf-8')
    return cfg, maps, art, jobs


# ----------------------------------------------------------------------------- project wiring

def animation_from(template, name, image):
    a = copy.deepcopy(template); a['name'] = name; a['directions'] = a['directions'][:1]
    sprite = a['directions'][0]['sprites'][0]; sprite.update(image=image, hasCustomCollisionMask=False, customCollisionMask=[])
    a['directions'][0]['sprites'] = [sprite]
    return a


def build():
    cfg, maps, art, jobs = compile_maps()
    print('rendering art (cached by hash)...', flush=True)
    rendered = manifest_render(art)
    print('rendering level islands in Blender (cached by hash)...', flush=True)
    rendered += render_levels(jobs)
    scene = read('layouts/game-scene.json'); project = read('Tower Defense.json'); campaign = read('tools/campaign-config.json'); levels = read('layouts/levels.json')
    kits = {k['Id']: k for k in cfg['Kits']}
    resources = project['resources']['resources']
    def register(path):
        if not any(r['name'] == path for r in resources):
            resources.append({'name': path, 'file': path, 'kind': 'image', 'metadata': '', 'smoothed': True, 'userAdded': True})
    data = {'Version': cfg['Version'], 'Scale': cfg['Scale'], 'Economy': cfg['Economy'], 'Maps': {m['Id']: m for m in maps}}
    scene['variables'] = [v for v in scene['variables'] if v['name'] != 'ChapterMaps'] + [var('ChapterMaps', data)]
    obj = {o['name']: o for o in scene['objects']}
    road, decor, back, cliff = obj['Monster_Path'], obj['Ground_Decoration'], obj['VoidBackdrop'], obj['IslandCliffFrame']
    template = copy.deepcopy(road['animations'][0])
    road['animations'] = [a for a in road['animations'] if not a['name'].startswith(('Chapter_', 'Map_'))]
    decor['animations'] = [a for a in decor['animations'] if not a['name'].startswith(('Chapter_', 'Prop_', 'C0'))]
    back['animations'] = [a for a in back['animations'] if not a['name'].startswith(('Chapter_Env_', 'Backdrop_'))]
    cliff['animations'] = [a for a in cliff['animations'] if not a['name'].startswith('Chapter_Env_')]
    # Level pictures are loaded on demand by the runtime (not object animations), so the
    # scene does not preload all 25. The road object keeps one small placeholder frame.
    road['animations'].append(animation_from(template, 'Map_baked', f'{OUT}/emberfall/ground.png'))
    for m in maps:
        register(m['Image']); register(m['Glow'])
    # Blender pipeline props (ArtSource/Tools/BlenderPipeline): every state becomes an animation.
    for asset, states in blender_states().items():
        for state, path in states.items():
            register(path); decor['animations'].append(animation_from(template, f'{asset}_{state}', path))
    for kid in kits:
        for k in KINDS:
            path = f'{OUT}/{kid}/{k}.png'; register(path); decor['animations'].append(animation_from(template, f'Prop_{kid}_{k}', path))
        register(f'{OUT}/{kid}/ground.png'); register(f'{OUT}/{kid}/backdrop.png')
        back['animations'].append(animation_from(template, 'Backdrop_' + kid, f'{OUT}/{kid}/backdrop.png'))
    for b in ('gold', 'aether', 'debris'): register(f'{OUT}/badges/badge_{b}.png')
    # Level-select backdrops keep their resource names; content becomes the chapter painting.
    for kid, kit in kits.items():
        blender = ROOT / f'ArtSource/Blender/Renders/Campaign/C0{kit["Chapter"]}_campaign.png'
        if blender.is_file():  # Blender campaign painting (campaign_backdrops.py); shading is drawn by levels-runtime.js
            import io
            from PIL import Image
            buf = io.BytesIO(); Image.open(blender).convert('RGB').save(buf, 'JPEG', quality=88, optimize=True)
            svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080"><image href="data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()
                   + '" width="1920" height="1080"/></svg>\n')
        else:
            png = (ROOT / f'{OUT}/{kid}/backdrop.png').read_bytes()
            svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720"><image href="data:image/png;base64,' + base64.b64encode(png).decode()
                   + '" width="1280" height="720"/><rect width="1280" height="720" fill="#050b14" opacity=".35"/></svg>\n')
        (ROOT / f'assets/ui/campaign/chapter_{kit["Chapter"]}.svg').write_text(svg, encoding='utf-8')
    # Campaign links: each mission selects its own map.
    by_id = {m['Id']: m for m in maps}
    for ch in campaign['Chapters']:
        kit = next(k for k in kits.values() if k['Chapter'] == ch['Id'])
        ch.update(Name=kit['Name'], ShortName=kit['ShortName'], Description=kit['Description'], MapId=f'{ch["Id"]}-1', Status='IMPLEMENTED')
    for lv in campaign['Levels']:
        m = by_id[lv['Id']]; lv['MapId'] = m['Id']; lv['MapName'] = m['Name']
        if not lv.get('Boss'): lv['Name'] = m['Name']
    campaign.update(ChapterCapacity=8, ReleasedChapters=5, FutureChapters=cfg['FutureChapters'])
    levels['variables'] = [v for v in levels['variables'] if v['name'] != 'CampaignConfig'] + [var('CampaignConfig', campaign)]
    # Drop registrations of the retired chapter art that nothing references any more (files stay on disk).
    text = json.dumps(scene) + json.dumps(levels) + json.dumps(read('layouts/main-menu.json'))
    before = len(resources)
    project['resources']['resources'] = [r for r in resources if not r['name'].startswith(('assets/map/chapters/', 'assets/map/campaign/')) or json.dumps(r['name']) in text]
    write('layouts/game-scene.json', scene); write('Tower Defense.json', project); write('tools/campaign-config.json', campaign); write('layouts/levels.json', levels)
    print(json.dumps({'rendered': rendered, 'unregistered_old': before - len(project['resources']['resources']),
                      'maps': [{'id': m['Id'], 'length': round(m['Length']), 'turns': m['Turns'], 'x': m['Crossings'], 'props': len(m['Decorations'])} for m in maps]}, indent=0))


if __name__ == '__main__':
    if '--jobs-only' in sys.argv:
        print(len(compile_maps()[3]), 'level jobs written to', LEVEL_JOBS)
    else:
        build()
