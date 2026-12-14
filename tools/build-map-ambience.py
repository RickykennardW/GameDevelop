"""Write the MapAmbience scene variable (Game Scene) from the anchors Blender saved in tools/ambience/chapterN.json.

    python tools/build-map-ambience.py          # after run_export.py and build-chapter-maps.py

Only assets that a map of Chapters 2-5 places are written. tools/map-ambience-runtime.js draws lights, water, snow, leaves
and the moving astral parts at these anchors. Chapter 1 has none. Run tools/embed-free-placement.py afterwards.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
B = __import__('runpy').run_path(str(ROOT / 'tools/build-chapter-maps.py'), run_name='lib')
# Parts drawn as moving sprites: size of the render frame in metres, bob (m), spin (rad/s), sway drift (m)
PARTS = {
    'RING': dict(Spin=.35), 'GEAR': dict(Spin=.8),
    'SHARD': dict(Bob=.16, Speed=.6, Drift=.06), 'ISLET': dict(Bob=.2, Speed=.45, Drift=.08), 'CARD': dict(Bob=.22, Speed=.8, Spin=.18, Drift=.1),
}

# Sound bed of each chapter and the accents each of its five maps draws from (tools/compose-map-ambience-audio.py)
AUDIO = {
    2: ('tide_loop', [['drops', 'bubbles', 'bell'], ['machine', 'drops', 'bubbles'], ['deep', 'drops', 'bell'], ['bell', 'deep', 'drops'], ['deep', 'bell', 'bubbles']]),
    3: ('grove_loop', [['creak', 'call', 'rustle'], ['creak', 'rustle', 'call'], ['bloom', 'call', 'rustle'], ['blight', 'creak'], ['creak', 'blight', 'bloom']]),
    4: ('frost_loop', [['gust', 'crack', 'machine'], ['machine', 'crack', 'glacier'], ['glacier', 'crack', 'chime'], ['machine', 'chime', 'gust'], ['crack', 'gust', 'chime']]),
    5: ('nexus_loop', [['warp', 'arc', 'stars'], ['stars', 'pulse', 'gears'], ['gears', 'stars', 'pulse'], ['arc', 'pulse', 'warp'], ['pulse', 'gears', 'stars', 'warp']]),
}


def sound(name): return f'assets/audio/ambience/{name}.ogg'


def main():
    maps = json.loads((ROOT / 'tools/chapter-maps.json').read_text(encoding='utf-8'))['Maps']
    used = {l[1] for m in maps if m['Chapter'] > 1 for l in m.get('Landmarks', [])} | {m['RouteBase'] for m in maps if m['Chapter'] > 1 and m.get('RouteBase')}
    data, kinds = {}, set()
    for f in sorted((ROOT / 'tools/ambience').glob('chapter[2-5].json')):
        for asset, spec in json.loads(f.read_text(encoding='utf-8'))['Assets'].items():
            if asset in used and len(spec) > 1:
                data[asset] = spec; kinds |= {k[5:] for k in spec if k.startswith('part_')}
    states = B['blender_states'](); parts = {}
    for k in sorted(kinds):
        path = next(iter(states[f'C05_ENV_NEX_PART{k}_001'].values())); parts[k] = {'File': path, 'Ortho': 3.2, **PARTS[k]}
    data['Parts'] = parts
    data['Audio'] = {str(c): {'Loop': sound(loop), 'Levels': [[sound(loop.split('_')[0] + '_' + a) for a in lv] for lv in levels]} for c, (loop, levels) in AUDIO.items()}
    files = sorted({v['Loop'] for v in data['Audio'].values()} | {f for v in data['Audio'].values() for lv in v['Levels'] for f in lv})
    q = ROOT / 'Tower Defense.json'; project = json.loads(q.read_text(encoding='utf-8-sig')); have = {r['name'] for r in project['resources']['resources']}; new = 0
    for f in files:
        assert (ROOT / f).is_file(), f
        if f not in have: project['resources']['resources'].append({'file': f, 'kind': 'audio', 'metadata': '', 'name': f, 'preloadAsMusic': False, 'preloadAsSound': True, 'preloadInCache': False, 'userAdded': True}); new += 1
    if new: q.write_text(json.dumps(project, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    p = ROOT / 'layouts/game-scene.json'; scene = json.loads(p.read_text(encoding='utf-8-sig'))
    scene['variables'] = [v for v in scene['variables'] if v['name'] != 'MapAmbience'] + [B['var']('MapAmbience', data)]
    p.write_text(json.dumps(scene, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(len(files), 'sounds;', len(data) - 2, 'assets with anchors;', sum(len(x) for a, s in data.items() if a not in ('Audio', 'Parts') for x in s.values() if isinstance(x, list)), 'anchors; parts', list(parts))


if __name__ == '__main__': main()
