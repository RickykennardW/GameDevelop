"""Render and wire the chapter enemy variants (called by tools/build-enemy-variants.py).

* Renders every non-locked enemy frame / atlas once per chapter that has "Sheets" (c1 only since 2-5 got their own creatures) into assets/enemies/variants/<chapter>/...
  (cached by source bytes + chapter material, so re-runs only redo what changed).
* Registers each variant as an image resource (same smoothing as its original).
* Enemy object: copies each common-enemy animation as '<name>_<chapter>' with the variant frames; collision masks,
  timing, origins and looping are copied unchanged, so hitboxes and animation timing stay identical.
* Scene variable EnemyVariantConfig: per chapter the atlas images for the atlas enemies (Void Hound, Void Golem),
  particles, hit tint and death colour, read by tools/enemy-variant-runtime.js.
Nova Wisp is never touched: the lock is checked before and after.
"""
import copy, hashlib, json, runpy, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
B = runpy.run_path(str(ROOT / 'tools/build-enemy-variants.py'), run_name='variants')
CFG = B['CFG']
CACHE = ROOT / 'tools/enemy-variants-manifest.json'


def lock_ok():
    r = subprocess.run([sys.executable, str(ROOT / 'tools/check-nova-lock.py')], capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode: raise SystemExit('Nova Wisp lock broken: refusing to continue')


def job(args):
    src, dst, chapter, seed, unit = args
    B2 = runpy.run_path(str(ROOT / 'tools/build-enemy-variants.py'), run_name='variants')
    out = ROOT / dst
    out.parent.mkdir(parents=True, exist_ok=True)
    B2['variant_image'](ROOT / src, chapter, seed, unit).save(out, optimize=True)
    return dst


def main():
    lock_ok()
    project_path = ROOT / 'Tower Defense.json'
    project = json.loads(project_path.read_text(encoding='utf-8'))
    resources = project['resources']['resources']
    byname = {r['name']: r for r in resources}
    srcs = B['sources']()
    man = json.loads(CACHE.read_text(encoding='utf-8')) if CACHE.exists() else {}
    todo, plan = [], []
    for chapter, P in CFG['Chapters'].items():
        if not P.get('Sheets', True): continue  # effects-only chapter (its own creatures carry the art)
        cdig = hashlib.sha256(json.dumps(P, sort_keys=True).encode() + (ROOT / 'tools/build-enemy-variants.py').read_bytes()).hexdigest()
        for t, name, f in srcs:
            vname, vfile = B['variant_name'](chapter, name), B['variant_file'](chapter, f)
            plan.append((t, chapter, name, vname, vfile))
            d = hashlib.sha256((ROOT / f).read_bytes()).hexdigest() + cdig
            if man.get(vfile) == d and (ROOT / vfile).exists(): continue
            todo.append(((f, vfile, chapter, t, CFG['Types'][t]['Unit']), vfile, d))
    print(f'variants: {len(plan)} total, {len(todo)} to render')
    if todo:
        with ProcessPoolExecutor(max_workers=6) as ex:
            for k, done in enumerate(ex.map(job, [a for a, _, _ in todo], chunksize=4)):
                pass
        for _, vfile, d in todo: man[vfile] = d
        CACHE.write_text(json.dumps(man, indent=1, sort_keys=True) + '\n', encoding='utf-8')
    # resources
    added = 0
    for t, chapter, name, vname, vfile in plan:
        orig = byname[name]
        if vname in byname:
            byname[vname]['file'] = vfile
            continue
        r = copy.deepcopy(orig); r['name'] = vname; r['file'] = vfile
        resources.append(r); byname[vname] = r; added += 1
    project_path.write_text(json.dumps(project, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    # Enemy object animations for the frame-based enemies
    scene_path = ROOT / 'layouts/game-scene.json'
    scene = json.loads(scene_path.read_text(encoding='utf-8'))
    objects = {o['name']: o for o in scene['objects']}
    enemy = objects['Enemy']
    chapters = list(CFG['Chapters'])
    sheets = [c for c in chapters if CFG['Chapters'][c].get('Sheets', True)]
    suffixes = tuple('_' + c for c in chapters)
    base = [a for a in enemy['animations'] if not a['name'].endswith(suffixes)]
    keep_variants = {a['name']: a for a in enemy['animations'] if a['name'].endswith(suffixes)}
    new = list(base)
    for t, spec in CFG['Types'].items():
        if spec['Kind'] != 'frames': continue
        for chapter in sheets:
            for a in base:
                if not a['name'].startswith(spec['Prefix']): continue
                v = copy.deepcopy(a); v['name'] = a['name'] + '_' + chapter
                for d in v['directions']:
                    for s in d['sprites']:
                        s['image'] = B['variant_name'](chapter, s['image'])
                new.append(v)
    enemy['animations'] = new
    # EnemyVariantConfig (structure) for the runtime
    atlas = {c: {t: {Path(n).stem.split('_')[1]: B['variant_name'](c, n) for n in spec['Atlases']}
                 for t, spec in CFG['Types'].items() if spec['Kind'] == 'atlas'} if c in sheets else {} for c in chapters}
    data = {'Locked': CFG['Locked'], 'Types': {t: s['Kind'] for t, s in CFG['Types'].items()},
            'Chapters': {c: {'Key': c, **({} if c in sheets else {'Sheets': False}), 'Name': P['Name'], 'Theme': P['Theme'], 'Atlas': atlas[c], 'Particles': P['Particles'],
                             'Hit': P['Hit'], 'Death': P['Death'], 'Glow': '#%02x%02x%02x' % tuple(int(min(1, x) * 255) for x in P['Glow'])}
                         for c, P in CFG['Chapters'].items()},
            'ChapterKeys': {str(i + 1): c for i, c in enumerate(chapters)}}

    def to_var(name, value):
        if isinstance(value, dict):
            return {'folded': True, 'name': name, 'type': 'structure', 'children': [to_var(k, v) for k, v in value.items()]}
        if isinstance(value, list):
            return {'folded': True, 'name': name, 'type': 'array', 'children': [to_var('', v) for v in value]}
        if isinstance(value, bool): return {'name': name, 'type': 'boolean', 'value': value}
        if isinstance(value, (int, float)): return {'name': name, 'type': 'number', 'value': value}
        return {'name': name, 'type': 'string', 'value': value}

    var = to_var('EnemyVariantConfig', data)
    old = next((i for i, v in enumerate(scene['variables']) if v['name'] == 'EnemyVariantConfig'), None)
    if old is None: scene['variables'].append(var)
    else:
        var['persistentUuid'] = scene['variables'][old].get('persistentUuid')
        if var['persistentUuid'] is None: var.pop('persistentUuid')
        scene['variables'][old] = var
    scene_path.write_text(json.dumps(scene, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'resources +{added}; Enemy animations {len(base)} base + {len(new) - len(base)} chapter variants')
    lock_ok()


if __name__ == '__main__':
    main()
