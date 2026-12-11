"""Chapter 1 (Emberfall) enemies are locked (user, 2026-12-11: "Treat its enemy roster as LOCKED").

Fingerprints every Chapter 1 enemy file (originals, the Emberfall c1 material set, Jack and his Squire), their animations,
portraits, health bars, runtime configs and gameplay stats. Building the Chapter 2-5 creatures must leave all of it unchanged.
Nova Wisp has its own stricter lock too: tools/check-nova-lock.py.

  python tools/check-chapter1-lock.py          check against tools/chapter1-lock.json (exit 1 on any change)
  python tools/check-chapter1-lock.py --record write the fingerprint (only when the user explicitly changes Chapter 1)
"""
import hashlib, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCK = ROOT / 'tools/chapter1-lock.json'
TYPES = ['Basic', 'VoidHound', 'VoidSentinel', 'VoidGuard', 'VoidBrute', 'VoidGolem', 'Jack', 'JackSquire']
PREFIX = ('Nova', 'Hound', 'VoidSentinel', 'VoidGuard', 'VoidBrute', 'VoidGolem', 'Jack')
DIRS = ['nova_wisp', 'void_hound', 'void_sentinel', 'void_guard', 'void_brute', 'void_golem', 'jack', 'jack_squire', 'variants/c1']
CONFIGS = ['NovaWispConfig', 'VoidHoundConfig', 'VoidCommonConfig', 'VoidGolemConfig', 'JackConfig', 'JackSquireConfig']


def digest(data):
    return hashlib.sha256(data if isinstance(data, bytes) else json.dumps(data, sort_keys=True).encode()).hexdigest()


def child(var, name):
    return next(c for c in var['children'] if c['name'] == name)


def fingerprint():
    scene = json.loads((ROOT / 'layouts/game-scene.json').read_text(encoding='utf-8'))
    objects = {o['name']: o for o in scene['objects']}
    v = {x['name']: x for x in scene['variables']}
    out = {'files': {}}
    for d in DIRS:
        files = sorted(p for p in (ROOT / 'assets/enemies' / d).rglob('*') if p.is_file())
        out['files'][d] = [len(files), digest([[p.relative_to(ROOT).as_posix(), digest(p.read_bytes())] for p in files])]
    anims = [a for a in objects['Enemy']['animations'] if a['name'].startswith(PREFIX)]
    out['animations'] = [len([a for a in anims if not a['name'].endswith(('_c2', '_c3', '_c4', '_c5'))]),
                         digest([a for a in anims if not a['name'].endswith(('_c2', '_c3', '_c4', '_c5'))])]
    out['indexImages'] = digest([a for a in objects['IndexMonsterImage']['animations'] if a['name'].startswith(PREFIX)])
    out['stats'] = {t: digest(child(v['EnemyTypes'], t)) for t in TYPES}
    out['portraits'] = {t: digest(child(v['MonsterPortraitConfig'], t)) for t in TYPES}
    out['healthBars'] = digest([c for c in child(v['EnemyHPBarConfig'], 'Types')['children'] if c['name'] in TYPES])
    out['configs'] = {c: digest(v[c]) for c in CONFIGS}
    out['emberfallMaterial'] = digest(child(child(v['EnemyVariantConfig'], 'Chapters'), 'c1'))
    return out


if __name__ == '__main__':
    now = fingerprint()
    if '--record' in sys.argv:
        LOCK.write_text(json.dumps(now, indent=1, sort_keys=True) + '\n', encoding='utf-8'); print('Chapter 1 lock recorded'); sys.exit(0)
    want = json.loads(LOCK.read_text(encoding='utf-8'))
    bad = [k + ('.' + s if s else '') for k in want for s in (want[k] if isinstance(want[k], dict) else ['']) if
           (want[k][s] != now[k].get(s) if s else want[k] != now.get(k))]
    if bad: print('CHAPTER 1 LOCK BROKEN:', bad); sys.exit(1)
    print('Chapter 1 lock OK (%d files, %d animations, %d stat blocks unchanged)' % (sum(n for n, _ in now['files'].values()), now['animations'][0], len(TYPES)))
