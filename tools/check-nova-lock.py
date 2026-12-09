"""Nova Wisp is permanently locked (user, 2026-12-10: "Nova Wisp must NEVER be remodeled or modified").

Fingerprints every Nova Wisp file, object animation, config and gameplay stat, so a variant build, export or edit that
touches any of them fails loudly. Chapter variants, Jack and every other enemy work must leave this unchanged.

  python tools/check-nova-lock.py          check against tools/nova-wisp-lock.json (exit 1 on any change)
  python tools/check-nova-lock.py --record write the fingerprint (only when the user explicitly changes Nova Wisp)
"""
import hashlib, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCK = ROOT / 'tools/nova-wisp-lock.json'
FILES = [
    'assets/enemies/nova_wisp/animations/NovaWisp_Down.png',
    'assets/enemies/nova_wisp/animations/NovaWisp_Left.png',
    'assets/enemies/nova_wisp/animations/NovaWisp_Right.png',
    'assets/enemies/nova_wisp/animations/NovaWisp_Up.png',
    'tools/nova-wisp-runtime.js',
    'tools/nova-death-runtime.js',
]
# Resource names (GDevelop resource name -> file) that only Nova Wisp uses.
RESOURCES = ['assets/nova_wisp/NovaWisp_Down.png', 'assets/nova_wisp/NovaWisp_Left.png',
             'assets/nova_wisp/NovaWisp_Right.png', 'assets/nova_wisp/NovaWisp_Up.png']


def digest(data):
    return hashlib.sha256(data if isinstance(data, bytes) else json.dumps(data, sort_keys=True).encode()).hexdigest()


def fingerprint():
    scene = json.loads((ROOT / 'layouts/game-scene.json').read_text(encoding='utf-8'))
    project = json.loads((ROOT / 'Tower Defense.json').read_text(encoding='utf-8'))
    objects = {o['name']: o for o in scene['objects']}
    variables = {v['name']: v for v in scene['variables']}
    enemy_types = next(c for c in variables['EnemyTypes']['children'] if c['name'] == 'Basic')
    res = {r['name']: r for r in project['resources']['resources'] if r['name'] in RESOURCES}
    return {
        'files': {f: digest((ROOT / f).read_bytes()) for f in FILES},
        'resources': digest([res.get(n) for n in RESOURCES]),
        'enemyAnimations': digest([a for a in objects['Enemy']['animations'] if a['name'].startswith('Nova')]),
        'deathVisual': digest(objects['NovaWispDeathVisual']),
        'indexImage': digest([a for a in objects['IndexMonsterImage']['animations'] if a['name'].startswith('Nova')]),
        'config': digest(variables['NovaWispConfig']),
        'stats': digest(enemy_types),
    }


if __name__ == '__main__':
    now = fingerprint()
    if '--record' in sys.argv:
        LOCK.write_text(json.dumps(now, indent=1, sort_keys=True) + '\n', encoding='utf-8')
        print('Nova Wisp lock recorded')
        sys.exit(0)
    want = json.loads(LOCK.read_text(encoding='utf-8'))
    bad = [k for k in want if want[k] != now.get(k)]
    if bad:
        print('NOVA WISP LOCK BROKEN:', bad)
        sys.exit(1)
    print('Nova Wisp lock OK (%d files, animations, death visual, index image, config, stats unchanged)' % len(FILES))
