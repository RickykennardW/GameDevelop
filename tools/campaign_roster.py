"""Chapter rosters for the campaign waves (user, 2026-12-11). Idempotent; used by build-creatures.py and build-campaign-balance.py.

1. Nova Wisp ('Basic') may only appear in the Prologue, 1-1, 1-2 and 1-3 ("Nova Wisp's last playable appearance is Chapter 1-3").
   From 1-4 on its share of a Chapter 1 wave goes to the other Chapter 1 scout, the Void Sentinel, at equal wave threat:
   a Sentinel is worth 1.237 Wisps in the balance model, so fewer bodies arrive over the same spawn time, and the change in
   kill Gold moves into the wave clear Gold. Mission Gold, wave length and wave threat stay what they were.
2. Chapters 2-5 spawn their own creatures (tools/creatures.json) instead of the Chapter 1 family. Only the type names change:
   counts, order (the spawn shuffle is seeded by position), scaling, rewards and timing are untouched.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = json.loads((ROOT / 'tools/creatures.json').read_text(encoding='utf-8'))
NOVA, HEIR = 'Basic', 'VoidSentinel'
# Bodies taken off after the swap where bots showed the boss mission had become harder for a weak player (1-5 waves 11 and 13:
# the Golem arrives among the Sentinels, so its armor covers more of them than it did of the Wisps). Gold is kept.
EASE = {('1-5', 11): 4, ('1-5', 13): 2}
NOVA_LEVELS = SPEC['NovaWispLevels']
ROLES = list(SPEC['Roles'])
OF_CHAPTER = {}
for _c in SPEC['Creatures']: OF_CHAPTER.setdefault(_c['Chapter'], {})[_c['Reference']] = _c['Id']


def threat(t): return t['HP'] * (t['Speed'] / 80) ** .5 * (1 + t['Armor'] / 40)


def retire_nova(level, types):
    ratio = threat(types[NOVA]) / threat(types[HEIR]); pay = level['EnemyRewards']
    for w in level['Waves']:
        n = w['Enemies'].get(NOVA, 0)
        if not n: continue
        add = max(1, round(n * ratio) - EASE.get((level['Id'], w['Number']), 0)); total = sum(w['Enemies'].values())
        out = {k: v for k, v in w['Enemies'].items() if k != NOVA}; out[HEIR] = out.get(HEIR, 0) + add
        w['Enemies'] = {k: out[k] for k in ROLES if k in out}
        w['SpawnInterval'] = round(w['SpawnInterval'] * total / sum(out.values()), 3)
        gold = add * pay[HEIR] - n * pay[NOVA]
        w['ExpectedGold'] += gold; w['CompletionGold'] -= gold
    pay.pop(NOVA, None); level['ExpectedKillGold'] = sum(w['ExpectedGold'] for w in level['Waves'])


def apply(cfg, types):
    """Rewrite campaign waves in place; returns the ids of the levels that changed."""
    changed = []
    for level in cfg['Levels']:
        before = json.dumps(level); names = OF_CHAPTER.get(level['Chapter'])
        if names:
            rename = lambda table: {names.get(k, k): v for k, v in table.items()}
            level['EnemyRewards'] = rename(level['EnemyRewards'])
            for w in level['Waves']: w['Enemies'] = rename(w['Enemies'])
            level['DefaultEnemy'] = names[NOVA]
        elif level['Id'] not in NOVA_LEVELS:
            if NOVA in level['EnemyRewards']: retire_nova(level, types)
            level['DefaultEnemy'] = HEIR
        else: level['DefaultEnemy'] = NOVA
        if json.dumps(level) != before: changed.append(level['Id'])
    return changed


def check(cfg):
    """Every wave uses only its own chapter's enemies, and Nova Wisp stays inside its allowed levels."""
    for level in cfg['Levels']:
        allowed = set(OF_CHAPTER.get(level['Chapter'], {}).values()) or set(ROLES)
        for w in level['Waves']:
            assert set(w['Enemies']) <= allowed, (level['Id'], w['Number'], set(w['Enemies']) - allowed)
            assert NOVA not in w['Enemies'] or level['Id'] in NOVA_LEVELS, ('Nova Wisp outside its levels', level['Id'], w['Number'])
    for c in cfg['Chapters']: assert NOVA not in c['Boss']['Reserves'], ('Nova Wisp in boss reserves', c['Id'])
