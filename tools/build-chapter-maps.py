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
MAX_PROPS = 32  # Game Scene authors 34 Ground_Decoration instances (28 until Stage 1-3, 2026-12-09)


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

def structure_hull(asset):
    """Normalised convex hull of an exported structure's solid pixels: the same outline drives the blocked circle."""
    from PIL import Image
    st = blender_states()[asset]   # a stateful model (the 1-3/1-4 vessel: idle, ramp) uses its first state
    im = Image.open(ROOT / st.get('default', next(iter(st.values())))).convert('RGBA').getchannel('A').resize((128, 128))
    w, h = im.size; px = im.load()
    pts = sorted({(x / w, y / h) for y in range(h) for x in range(w) if px[x, y] > 200})
    def cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for q in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], q) <= 0: lower.pop()
        lower.append(q)
    for q in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], q) <= 0: upper.pop()
        upper.append(q)
    return [[round(x, 4), round(y, 4)] for x, y in lower[:-1] + upper[:-1]]


def blocked_circle(kind, x, y, size, hull):
    """Mirror of free-placement-runtime blockedCircle for a structure whose sprite centre is (x, y)."""
    pts = [(x + (a - .5) * size, y + (b - .5) * size) for a, b in hull]
    cx = (min(p[0] for p in pts) + max(p[0] for p in pts)) / 2; cy = (min(p[1] for p in pts) + max(p[1] for p in pts)) / 2
    return cx, cy, max(math.dist((cx, cy), p) for p in pts) + 9


def point_in_poly(q, poly):
    x, y = q; inside = False
    for (ax, ay), (bx, by) in zip(poly, poly[-1:] + poly[:-1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax: inside = not inside
    return inside


def place_structures(m, points, width):
    """Prologue: authored structures (house, greenhouse, cave, flag, volcanic set dressing). x, y is the footprint
    centre (model origin). An optional sixth field {"Route": true} marks the route's own end pieces (the spawn cave
    the road runs out of, the finish flag), which may meet the road; every other structure must stay clear of it."""
    placed, decorations, shapes = [], [], {}
    assert len(m['Structures']) <= MAX_PROPS + 2, (m['Id'], 'more structures than Ground_Decoration instances')
    for kind, asset, x, y, size, *opt in m['Structures']:
        opt = opt[0] if opt else {}
        shapes[kind] = shapes.get(kind) or structure_hull(asset)
        sy = y - (REF['Pivot'] - .5) * size          # exporter pivot 0.64: sprite centre above the footprint centre
        hull = [(x + (a - .5) * size, sy + (b - .5) * size) for a, b in shapes[kind]]
        edge = [(a[0] + (b[0] - a[0]) * t / 8, a[1] + (b[1] - a[1]) * t / 8) for a, b in zip(hull, hull[1:] + hull[:1]) for t in range(8)]
        road = min(G['distance_to_route'](q, points) for q in edge)
        inside = any(point_in_poly(q, hull) for q in points)
        assert opt.get('Route') or (road >= width / 2 + 2 and not inside), (m['Id'], kind, x, y, 'structure outline touches the route', round(road, 1))
        placed.append((kind, x, y, size, size * .3)); decorations.append([kind, round(x, 1), round(sy, 1), round(size / 64, 4)])
    return decorations, placed, shapes


def place_props(m, points, surface, width, econ, crossings):
    placed = []
    # 0. Authored landmarks (2026-12-07, Stage 1-1 Western Caldera Guard Post): named structures placed by hand with
    #    the Prologue rules (real outline clear of the road). Everything placed after them keeps its distance.
    land_deco, land_placed, land_shapes = place_structures(dict(m, Structures=m['Landmarks']), points, width) if m.get('Landmarks') else ([], [], {})
    # 1. No landmark centrepieces: the Blender island render carries the chapter identity.
    # 2-3. No rocks (2026-12-05, user): mineable veins, debris and permanent boulders are no longer placed on campaign
    #      maps. The ground is kept open and brought to life by the baked terrain plus the living layer (see life_meta).
    # 4. Astral Refinery sites (restorable ruins), from the widest open ground. x, y is the centre of the paved foundation baked into the level.
    for x, y in refinery_sites(m, points, surface, width, placed + land_placed):
        placed.append(('Refinery', x, y, REF['Display'], REF['PlazaRadius']))
    # 5. Chapter scenery (2026-12-07, user: "all chapters", but never so much that towers lose room): a few permanent
    #    props from the map's own chapter set, one model each, on the island rim far from the road (see place_scenery).
    # 6. Route ends (2026-12-07, user): the road runs out of a chapter spawn structure and ends in the chapter bastion.
    #    Not terrain pads (the terrain already clears the route ends), so they never force a level re-render.
    ends, end_shapes = route_end_structures(m, points, placed)
    scenery, shapes = place_scenery(m, points, surface, width, placed + ends + land_placed)
    placed += scenery; shapes.update(end_shapes); shapes.update(land_shapes)
    assert len(placed) + len(ends) + len(land_placed) <= MAX_PROPS
    def deco(k, x, y, size):
        if k == 'Refinery' or k in shapes:   # the sprite centre sits above the footprint centre (Blender pivot 0.64)
            return [k, round(x, 1), round(y - (REF['Pivot'] - .5) * size, 1), round(size / 64, 4)]
        return [k, round(x, 1), round(y, 1), round(size / 64, 4)]
    return land_deco + [deco(k, x, y, size) for k, x, y, size, _ in ends + placed], placed + land_placed, shapes


def route_end_structures(m, points, placed):
    """Spawn: C0N_ENV_SPAWN_001, a vaulted stair rising to +X; its origin (the vault's front edge) stands SpawnShift px east of the route start,
    so all of it is on the island. A map's own RouteSpawn model keeps its front edge (1.2 m east of its origin) at the route start;
    only where the route leaves its start heading east (all campaign maps today). Base: C0N_ENV_BASE_001 centred on the
    route end. Both are 12.8 m (structure1024) renders. Returns ([(kind, x, y, size, reach)], {kind: hull})."""
    E = read('tools/chapter-maps.json')['RouteEnds']; ch = m['Chapter']; out, shapes = [], {}
    (sx, sy), (nx, ny) = points[0], points[min(3, len(points) - 1)]
    spawn, base = m.get('RouteSpawn') or f'C0{ch}_ENV_SPAWN_001', m.get('RouteBase') or f'C0{ch}_ENV_BASE_001'   # a map may name its own start (1-3: the canyon gate) and finish
    if spawn in blender_states() and nx - sx > abs(ny - sy):
        size = m.get('RouteSpawnSize', E['SpawnSize'])
        shift = E['SpawnShift'] if '_ENV_SPAWN_' in spawn else -1.2 * size / 12.8   # the sunken gateway stands on the island, its vault over the route start
        if shift > 0:   # a road that curves at once (2-1, 3-1): centre the stair on the stretch of route it carries
            ys = [y for x, y in points[:12] if sx <= x <= sx + (72 if spawn.endswith('_002') else 120)]; sy = round((min(ys) + max(ys)) / 2, 1)
        out.append(('RouteSpawn', sx + shift, sy, size, size * .3)); shapes['RouteSpawn'] = structure_hull(spawn)
    if m.get('RouteBase') == 'none':   # 1-1 (2026-12-08): no finish structure; Warden and Astra in the Celestial Defense Shield mark the finish (campaign-story-runtime)
        base = None
    if base and base in blender_states():
        size = m.get('RouteBaseSize', E['BaseSize']); bx, by = m.get('RouteBaseShift', (0, 0))   # moves only the finish building, never the route end
        out.append(('RouteBase', points[-1][0] + bx, points[-1][1] + by, size, size * .26)); shapes['RouteBase'] = structure_hull(base)
    for kind, x, y, size, _ in out:   # never on a Refinery foundation
        for k, px, py, _, rad in placed:
            if k == 'Refinery': assert math.hypot(px - x, py - y) > rad + size * .22, (m['Id'], kind, 'route end structure on a Refinery site')
    return out, shapes


def scenery_kind(asset):
    return 'Scenery_' + asset


def place_scenery(m, points, surface, width, placed):
    """Deterministic rim placement. Each map takes Count[level] distinct models from its chapter's list (rotated per
    level, so neighbouring maps differ). A prop goes where the road is farthest, but only on the island rim (its centre
    within Rim px of the surface edge), so the open interior and the land beside the road stay buildable. The real
    outline must keep RoadGap px off the road edge and stay clear of Refinery plazas, the spawn/base and other props."""
    import numpy as np
    S = read('tools/chapter-maps.json')['Scenery']; pool = S['Sets'].get(m['Kit'], [])
    if not pool: return [], {}
    want = m.get('SceneryCount', S['Count'][m['Level'] - 1]); start = (m['Level'] - 1) * 2 % len(pool)
    order = pool[start:] + pool[:start]
    # Pass 1: full size on the rim. Pass 2 (tight maps): the models still unused, 80 % size, a little further in, but
    # never nearer the road than RoadGap * .7.
    passes = [(1.0, S['RoadGap'], S['Rim']), (.8, S['RoadGap'] * .7, S['Rim'] * 1.5)]
    l, t, r, b = (surface[k] for k in ('left', 'top', 'right', 'bottom'))
    gx, gy = np.meshgrid(np.arange(l + 20, r - 19, 8.0), np.arange(t + 20, b - 19, 8.0))
    px, py = gx.ravel(), gy.ravel()
    pts = np.array(points, float); d = np.full(px.shape, 1e9)
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy or 1
        u = np.clip(((px - ax) * dx + (py - ay) * dy) / L, 0, 1)
        d = np.minimum(d, np.hypot(px - ax - u * dx, py - ay - u * dy))
    edge = np.minimum.reduce([px - l, r - px, py - t, b - py])
    out, shapes, others = [], {}, [(x, y, rad) for _, x, y, _, rad in placed]
    for scale, gap, rim in passes:
      for asset, size in order:
        if len(out) >= want: break
        kind = scenery_kind(asset)
        if kind in shapes: continue
        size = round(size * scale); hull = structure_hull(asset)
        sy = -(REF['Pivot'] - .5) * size
        rel = [((a - .5) * size, sy + (bb - .5) * size) for a, bb in hull]   # outline relative to the footprint centre
        reach = max(math.hypot(*q) for q in rel); foot = reach * .62
        x0, x1 = min(q[0] for q in rel), max(q[0] for q in rel); y0, y1 = min(q[1] for q in rel), max(q[1] for q in rel)
        inside = (px + x0 >= l) & (px + x1 <= r) & (py + y0 >= t) & (py + y1 <= b)   # the whole outline stays on the island
        ok = (d - width / 2 - reach >= gap) & inside & (edge <= rim)
        for ex, ey in (points[0], points[-1]): ok &= np.hypot(px - ex, py - ey) >= reach + 130
        for ox, oy, orad in others: ok &= np.hypot(px - ox, py - oy) >= reach + orad + S['Spacing']
        if not ok.any(): continue
        k = int(np.argmax(np.where(ok, d, -1))); x, y = float(px[k]), float(py[k])
        poly = [(x + a, y + bb) for a, bb in rel]
        road = min(G['distance_to_route'](q, points) for q in poly)
        assert road >= width / 2 + gap * .8 and not any(point_in_poly(q, poly) for q in points), (m['Id'], asset, 'scenery outline near the route')
        shapes[kind] = hull; out.append((kind, x, y, size, foot)); others.append((x, y, reach))
    return out, shapes


REF = read('tools/chapter-maps.json')['Refinery']


def refinery_asset(kit):
    asset = REF['Assets'].get(kit)
    return asset if asset and {'ruin', 't1', 't2', 't3', 'cleared'} <= set(blender_states().get(asset, {})) else None


def refinery_sites(m, points, surface, width, placed):
    """Deterministic: the open spots farthest from the road, the island edge, other props and each other."""
    import numpy as np
    if not refinery_asset(m['Kit']): return []
    want = REF['Sites'][str(m['Chapter'])][m['Level'] - 1]
    if m.get('RefinerySites'):   # authored site(s): still checked against the road, the route ends and other props
        for x, y in m['RefinerySites']:
            road = G['distance_to_route']((x, y), points) - width / 2
            assert road >= REF['Clearance'], (m['Id'], 'authored Refinery site too close to the road', round(road))
            for _, px, py, _, rad in placed: assert math.hypot(px - x, py - y) >= rad + REF['PlazaRadius'], (m['Id'], 'Refinery site on a landmark')
        return [tuple(p) for p in m['RefinerySites']]
    l, t, r, b = (surface[k] for k in ('left', 'top', 'right', 'bottom'))
    gx, gy = np.meshgrid(np.arange(l + 70, r - 69, 10.0), np.arange(t + 70, b - 69, 10.0))
    px, py = gx.ravel(), gy.ravel()
    pts = np.array(points, float); a, q = pts[:-1], pts[1:]; d = np.full(px.shape, 1e9)
    for (ax, ay), (bx, by) in zip(a, q):
        dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy or 1
        u = np.clip(((px - ax) * dx + (py - ay) * dy) / L, 0, 1)
        d = np.minimum(d, np.hypot(px - ax - u * dx, py - ay - u * dy))
    clear = np.minimum(d - width / 2, np.minimum.reduce([px - l, r - px, py - t, b - py]))
    for x, y in (points[0], points[-1]):
        clear = np.minimum(clear, np.hypot(px - x, py - y) - 110)
    for _, x, y, _, rad in placed:
        clear = np.minimum(clear, np.hypot(px - x, py - y) - rad)
    sites = []
    for _ in range(want):
        k = int(np.argmax(clear))
        if clear[k] < REF['Clearance']: break
        x, y = float(px[k]), float(py[k]); sites.append((x, y))
        clear = np.minimum(clear, np.hypot(px - x, py - y) - REF['PlazaRadius'] - 160)
    if not sites: raise SystemExit(f'{m["Id"]}: no room for an Astral Refinery site')
    return sites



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


def first_state(asset):
    st = blender_states().get(asset, {}); return 'default' if 'default' in st or not st else next(iter(st))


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


def generator_bytes():
    """The level generator as hashed for re-render decisions. Map-specific terrain kits (the block between the
    '>>> map-specific kits' / '<<< map-specific kits' markers) are left out, so adding one for a single map never
    re-renders the other levels; that map's own kit source is hashed into its own job (kit_bytes)."""
    import re
    data = (ROOT / LEVEL_GEN).read_bytes()
    return re.sub(rb'\r?\n[ \t]*# >>> map-specific kits.*?# <<< map-specific kits[^\r\n]*', b'', data, flags=re.S)


def kit_bytes(kit):
    """The source of one map-specific terrain kit (empty for shared kits): a change to it re-renders only its map."""
    import re
    data = (ROOT / LEVEL_GEN).read_bytes()
    block = re.search(rb'# >>> map-specific kits(.*?)# <<< map-specific kits', data, flags=re.S)
    src = block and re.search(rb"\n    '" + re.escape(kit.encode()) + rb"': dict\(.*?\n    \),", block.group(1), flags=re.S)
    return src.group(0) if src else b''


def render_levels(jobs, only=None, scale=1.0, samples=96):
    """Render level islands in Blender; skip jobs whose inputs and generator are unchanged."""
    import subprocess, tempfile
    blender = json.loads((ROOT / 'ArtSource/Tools/BlenderPipeline/pipeline_config.json').read_text(encoding='utf-8'))['blenderExecutable']
    gen = generator_bytes()
    mpath = ROOT / 'tools/map-art-manifest.json'
    man = json.loads(mpath.read_text(encoding='utf-8')) if mpath.exists() else {}
    todo = []
    for job in jobs:
        rel = job['out']
        digest = hashlib.sha256(gen + kit_bytes(job.get('kit', '')) + json.dumps(job, sort_keys=True).encode() + f'{scale}/{samples}'.encode()).hexdigest()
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
        m = copy.deepcopy(src); kit = kits[m['Kit']]; width = src.get('PathWidth', cfg['Scale']['PathWidth'])
        points = G['sample'](m['Corners'], m['Radius'])
        crossings = check_route(m, points, surface, width)
        shapes = {}
        if m.get('Structures'): decorations, placed, shapes = place_structures(m, points, width)
        else: decorations, placed, shapes = place_props(m, points, surface, width, econ, crossings)
        base = f'{OUT}/{m["Kit"]}'
        compiled = dict(
            Id=m['Id'], Chapter=m['Chapter'], Level=m['Level'], Kit=m['Kit'], Name=m['Name'], Baked=True,
            Width=width, Surface=surface, MainRows=[], Points=[{'X': x, 'Y': y} for x, y in points],
            Length=round(G['length'](points), 4), Turns=G['turns'](points), Crossings=len(crossings),
            Decorations=decorations, Animation='Map_baked', Image=f'{base}/level_{m["Id"]}.png', ImageRect=image_rect(surface),
            Ground=f'{base}/ground.png', Glow=f'{base}/glow_{m["Id"]}.png', Ambient=kit['Ambient'],
            Badges={b: f'{OUT}/badges/badge_{b}.png' for b in ('gold', 'aether', 'debris', 'refinery_ruin', 'refinery_active')},
            Refinery={} if m.get('Prologue') else refinery_meta(m), Prologue=bool(m.get('Prologue')), Shapes=shapes,
            PropAnimations={**{k: blender_prop(m['Kit'], k, 'intact') or f'Prop_{m["Kit"]}_{k}' for k in KINDS},
                            **{s[0]: f'{s[1]}_{first_state(s[1])}' for s in m.get('Structures', []) + m.get('Landmarks', [])},
                            **{scenery_kind(a): f'{a}_default' for a, _ in cfg.get('Scenery', {}).get('Sets', {}).get(m['Kit'], []) if scenery_kind(a) in shapes},
                            **{k: f'C0{m["Chapter"]}_ENV_{k[5:].upper()}_001_default' for k in ('RouteSpawn', 'RouteBase') if k in shapes},
                            **({'RouteBase': m['RouteBase'] + '_default'} if m.get('RouteBase') and 'RouteBase' in shapes else {}),
                            **({'RouteSpawn': m['RouteSpawn'] + '_default'} if m.get('RouteSpawn') and 'RouteSpawn' in shapes else {})},
            RouteEnds={'Spawn': 'RouteSpawn' in shapes, 'Base': 'RouteBase' in shapes},
            PropStates={k: blender_states()[cfg['BlenderProps'][m['Kit']][k]] for k in KINDS if blender_prop(m['Kit'], k, 'intact')},
            BackdropAnimation='Backdrop_' + m['Kit'],
            Palette=dict(kit['Palette'], Prop='255;255;255', Stone='#000000', Ground='#000000', Road='#000000', Edge='#000000'),
            Description=kit['Description'], Challenge=kit['Challenge'], ChapterName=kit['Name'])
        maps.append(compiled)
        r = image_rect(surface)
        jobs.append(dict(id=m['Id'], kit=m.get('TerrainKit', m['Kit']), seed=m['Props']['Seed'], surface=list(sf), rect=[r['x'], r['y'], r['w'], r['h']], width=width,
                         points=[[round(x, 2), round(y, 2)] for x, y in points], pads=[[k, round(x, 1), round(y, 1), round(rad, 1)] for k, x, y, size, rad in placed],
                         out=f'{base}/level_{m["Id"]}.png', glow=f'{base}/glow_{m["Id"]}.png'))
    for kid in kits:
        base = f'{OUT}/{kid}'
        art += [(A['prop_svg'](kid, k), 256, 256, f'{base}/{k}.png') for k in KINDS]
        art += [(A['ground_tile_svg'](kid), 256, 256, f'{base}/ground.png'), (A['backdrop_svg'](kid), 1280, 720, f'{base}/backdrop.png')]
    art += [(A['badge_svg'](b), 128, 128, f'{OUT}/badges/badge_{b}.png') for b in ('gold', 'aether', 'debris')]
    art += [(A['refinery_badge_svg'](b), 128, 128, f'{OUT}/badges/badge_refinery_{b}.png') for b in ('ruin', 'active')]
    (ROOT / LEVEL_JOBS).parent.mkdir(parents=True, exist_ok=True)
    (ROOT / LEVEL_JOBS).write_text(json.dumps(jobs, indent=1) + '\n', encoding='utf-8')
    return cfg, maps, art, jobs


# ----------------------------------------------------------------------------- project wiring

def animation_from(template, name, image):
    a = copy.deepcopy(template); a['name'] = name; a['directions'] = a['directions'][:1]
    sprite = a['directions'][0]['sprites'][0]; sprite.update(image=image, hasCustomCollisionMask=False, customCollisionMask=[])
    a['directions'][0]['sprites'] = [sprite]
    return a


def refinery_meta(m):
    asset = refinery_asset(m['Kit'])
    if not asset: return {}
    eco = REF['Economy'][str(m['Chapter'])]
    return dict(Asset=asset, Family=REF['Families'][m['Kit']], TierNames=REF['TierNames'], Restore=eco['Restore'], Upgrade=eco['Upgrade'],
                Income=eco['Income'], Clear=eco['Clear'], States={st: f'{asset}_{st}' for st in ('ruin', 't1', 't2', 't3', 'cleared')},
                Files={st: blender_states()[asset][st] for st in ('ruin', 't1', 't2', 't3')}, Cleared=blender_states()[asset]['cleared'],
                Display=REF['Display'], Pivot=REF['Pivot'])


# ----------------------------------------------------------------------------- living layer

# Per kit: which baked features come alive. Masks are tested on the rendered level picture (RGB, 0-255).
LIFE_MASKS = {
    'emberfall': ('Hot', lambda r, g, b: (r > 170) & (g > 50) & (b < 100) & (r - b > 110)),      # lava cracks
    'tidelands': ('Pool', lambda r, g, b: (b - r > 22) & (g - r > 12) & (r + g + b < 200)),       # tide pools
    'verdant': ('Open', None),                                                                     # meadow: open ground only
    'frostvoid': ('Pool', lambda r, g, b: (b > 120) & (b - r > 55)),                               # ice pools
    'nexus': ('Hot', lambda r, g, b: (b > 140) & (r > 100) & (b - g > 60)),                        # eclipse veins
}


CHAPTER_KIT = {'emberwood': 'emberfall', **{k: kit for kit, names in {
    'tidelands': ('tideflats', 'tidelab', 'tidecity', 'tidetemple', 'tidepalace'),
    'verdant': ('grovegate', 'grovetown', 'grovegarden', 'groveblight', 'grovethrone'),
    'frostvoid': ('frosttown', 'frostpit', 'frostcity', 'frostdome', 'frostkeep'),
    'nexus': ('nexusgate', 'nexuscity', 'nexusrings', 'nexusheart', 'nexusthrone')}.items() for k in names}}   # map-specific terrain kits (TerrainKit) -> their chapter kit


def life_meta(m, job):
    """Spots the runtime animates: Hot (glowing cracks/veins), Pool (water/ice), Open (meadow ground for creatures).
    Deterministic, read from the baked level picture; never on the road, plazas, spawn or base. Visual only."""
    import numpy as np
    from PIL import Image
    im = np.asarray(Image.open(ROOT / job['out']).convert('RGB')).astype(np.int16)
    rx, ry, rw, rh = job['rect']; l, t, r, b = job['surface']; ih, iw = im.shape[:2]
    cell = 16
    xs = np.arange(l + 12, r - 12, cell) + cell / 2; ys = np.arange(t + 12, b - 12, cell) + cell / 2
    gx, gy = np.meshgrid(xs, ys)
    pts = np.array(job['points'], float); d = np.full(gx.shape, 1e9)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        vx, vy = bx - ax, by - ay; L = vx * vx + vy * vy or 1
        u = np.clip(((gx - ax) * vx + (gy - ay) * vy) / L, 0, 1)
        d = np.minimum(d, np.hypot(gx - ax - u * vx, gy - ay - u * vy))
    ok = d > job['width'] / 2 + 14
    for _, px, py, prad in job['pads']: ok &= np.hypot(gx - px, gy - py) > prad + 18
    for ex, ey in (pts[0], pts[-1]): ok &= np.hypot(gx - ex, gy - ey) > 120
    kit = CHAPTER_KIT.get(job['kit'], job['kit'])   # a map-specific terrain kit lives like its chapter kit
    kind, mask = LIFE_MASKS.get(kit, ('Open', None))
    def pick(score, n, spacing, minimum):
        order = np.argsort(-score.ravel()); out = []
        for k in order:
            if score.ravel()[k] < minimum or len(out) >= n: break
            x, y = gx.ravel()[k], gy.ravel()[k]
            if all((x - a) ** 2 + (y - c) ** 2 >= spacing ** 2 for a, c, _ in out): out.append((x, y, float(score.ravel()[k])))
        return out
    spots = []
    if mask is not None:
        m_ = mask(im[..., 0], im[..., 1], im[..., 2])
        frac = np.zeros(gx.shape)
        for j, y in enumerate(ys):
            for i, x in enumerate(xs):
                x0 = int((x - cell / 2 - rx) * iw / rw); y0 = int((y - cell / 2 - ry) * ih / rh)
                frac[j, i] = m_[max(0, y0):y0 + int(cell * ih / rh), max(0, x0):x0 + int(cell * iw / rw)].mean() if x0 < iw and y0 < ih else 0
        frac = np.where(ok, frac, 0)
        spots = pick(frac, 40, 46, .06) if kind == 'Hot' else pick(frac, 16, 80, .55)
    rng = np.random.default_rng(job['seed'])
    open_score = np.where(ok, np.minimum(d, 260) + rng.uniform(0, 60, d.shape), 0)
    opens = pick(open_score, 18, 120, job['width'] / 2 + 40)
    r1 = lambda v: round(float(v), 1)
    return dict(Kind=kind, Kit=kit, Spots=[[r1(x), r1(y), round(w, 3)] for x, y, w in spots], Open=[[r1(x), r1(y)] for x, y, _ in opens])


def refinery_hull():
    from PIL import Image
    pts = []
    for kit, asset in REF['Assets'].items():
        if not refinery_asset(kit): continue
        for st in ('ruin', 't1', 't2', 't3'):
            im = Image.open(ROOT / blender_states()[asset][st]).convert('RGBA').getchannel('A').resize((128, 128))
            w, h = im.size; px = im.load()
            pts += [(x / w, y / h) for y in range(h) for x in range(w) if px[x, y] > 200]   # solid structure only, not the soft cast shadow
    pts = sorted(set(pts))
    def cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0: lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0: upper.pop()
        upper.append(p)
    return [[round(x, 4), round(y, 4)] for x, y in lower[:-1] + upper[:-1]]


def build():
    cfg, maps, art, jobs = compile_maps()
    print('rendering art (cached by hash)...', flush=True)
    rendered = manifest_render(art)
    print('rendering level islands in Blender (cached by hash)...', flush=True)
    rendered += render_levels(jobs)
    for m, job in zip(maps, jobs): m['Life'] = life_meta(m, job)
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
    for b in ('gold', 'aether', 'debris', 'refinery_ruin', 'refinery_active'): register(f'{OUT}/badges/badge_{b}.png')
    # Astral Refinery hit area: convex hull of the largest tier's opaque pixels (normalised sprite coordinates).
    sel = next(v for v in scene['variables'] if v['name'] == 'SelectionGeometry')
    deco_geo = next(c for c in sel['children'] if c['name'] == 'Ground_Decoration')
    deco_geo['children'] = [c for c in deco_geo['children'] if c['name'] != 'Refinery'] + [var('Refinery', {'Hull': refinery_hull()})]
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
    by_id = {m['Id']: m for m in maps}; titles = {m['Id']: m.get('MissionName', m['Name']) for m in cfg['Maps']}   # story dialogue names the missions
    for ch in campaign['Chapters']:
        kit = next(k for k in kits.values() if k['Chapter'] == ch['Id'])
        ch.update(Name=kit['Name'], ShortName=kit['ShortName'], Description=kit['Description'], MapId=f'{ch["Id"]}-1', Status='IMPLEMENTED')
    for lv in campaign['Levels']:
        m = by_id[lv['Id']]; lv['MapId'] = m['Id']; lv['MapName'] = m['Name']
        if not lv.get('Boss'): lv['Name'] = titles[lv['Id']]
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
