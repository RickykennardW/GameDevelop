"""Generate the 25 campaign wave tables from tools/balance-config.json (Campaign Balance V2).

    python tools/build-campaign-balance.py            # rewrite Levels/Waves and boss stats in tools/campaign-config.json
    python tools/build-campaign-balance.py --report   # print the plan only, change nothing

Then register: python tools/build-campaign.py && python tools/embed-free-placement.py

Model (one budget, no stacked exponentials):
  planned Gold before wave w    G(w) = StartGold + Income x share of waves 1..w-1 (linear ramp, late waves pay 2.5x)
  threat budget of wave w       B(w) = Threat x G(w) x SpawnSeconds(w) x Rhythm.Threat
  enemy threat                  HP x HealthScale x (Speed/80)^0.5 x (1 + Armor/40)
  HealthScale ramps linearly per mission; Rhythm.Count trades count for durability at equal threat.
Kill rewards are one per-mission table (EnemyRewards) scaled so kills pay KillShare of Income;
the rest is wave clear Gold (CompletionGold). Names, map ids and tutorials in campaign-config.json are kept.
Direct edit, no backup.
"""
import json, math, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
load = lambda f: json.loads((ROOT / f).read_text(encoding='utf-8-sig'))
B = load('tools/balance-config.json')
cfg = load('tools/campaign-config.json')


def var_value(v):
    if v.get('type') == 'structure': return {c['name']: var_value(c) for c in v['children']}
    if v.get('type') == 'array': return [var_value(c) for c in v['children']]
    return v.get('value')


scene = load('layouts/game-scene.json')
TYPES = var_value(next(v for v in scene['variables'] if v['name'] == 'EnemyTypes'))
ARC = B['Archetypes']
PROFILE = B['Difficulty']['Profiles'][B['Difficulty']['Active']]
ORDER = ['Basic', 'VoidHound', 'VoidSentinel', 'VoidGuard', 'VoidBrute']


def threat(t, hs):
    e = TYPES[t]
    return e['HP'] * hs * (e['Speed'] / 80) ** ARC['SpeedExponent'] * (1 + e['Armor'] / ARC['ArmorDivisor'])


def lerp(a, b, x): return a + (b - a) * x


def allocate(weights, n):
    """Largest-remainder split of n enemies over weights (deterministic)."""
    total = sum(weights.values())
    raw = {t: n * w / total for t, w in weights.items()}
    out = {t: int(v) for t, v in raw.items()}
    for t in sorted(raw, key=lambda t: (raw[t] - out[t], weights[t]), reverse=True)[:n - sum(out.values())]:
        out[t] += 1
    return {t: c for t, c in out.items() if c > 0}


def build_level(level, chapter):
    if level.get('Survival'):                                             # 1-4 has no waves: tools/build-outpost.py owns it
        return None
    lid = level['Id']; c = str(level['Chapter']); i = level['Number'] - 1
    ch = B['Chapters'][c]; L = B['Levels'][lid]
    W = ch['Waves'][i]
    start = round(ch['StartGold'][i] * PROFILE['StartGold'])
    income = ch['Income'][i] * PROFILE['Income']
    boss = level['Boss']
    weight = [1 + 1.5 * (w / max(1, W - 1)) for w in range(W)]
    share = [x / sum(weight) for x in weight]
    pattern = L['Pattern']
    unlock = L.get('Unlock', {})
    waves = []
    planned = start
    for w in range(1, W + 1):
        x = (w - 1) / max(1, W - 1)
        last = w == W
        letter = pattern[(w - 1) % len(pattern)]
        if W - w in (1, 2) or (last and not boss): letter = 'p'          # crescendo into the finale
        R = B['Rhythm'][letter]
        spawn = lerp(*ch['Spawn'], x)
        budget = ch['Threat'][i] * PROFILE['Threat'] * planned * spawn * R['Threat']
        if last and boss: budget *= 0.55                                  # light escort; the boss is the test
        hs = lerp(*ch['HealthScale'], x)
        roster = {t: v for t, v in L['Roster'].items() if w >= unlock.get(t, 1)}
        mix = {t: v for t, v in R.get('Mix', {}).items() if t in roster} or roster
        counts = {}
        elites = R.get('Elites', 0) and ch['Elites'] if w >= unlock.get('VoidGolem', 1) and level['Chapter'] >= 1 else 0
        if lid in ('1-1', '1-2', '1-3', '1-4'): elites = 0                 # no elites before the first boss mission
        if elites:
            counts['VoidGolem'] = elites; budget -= elites * threat('VoidGolem', hs)
        hs_wave = hs / R['Count'] ** 0.5                                   # more bodies => each a bit lighter
        avg = sum(threat(t, hs_wave) * v for t, v in mix.items()) / sum(mix.values())
        n = max(3, round(budget / avg))
        if spawn / n < 0.32:                                               # too dense: make bodies tougher instead
            hs_wave *= n / (spawn / 0.32); n = int(spawn / 0.32)
        if level.get('Tutorial') and w == 1: n = 6
        for t, k in allocate(mix, n).items(): counts[t] = counts.get(t, 0) + k
        counts = {t: counts[t] for t in ORDER + ['VoidGolem'] if t in counts}
        waves.append({'Number': w, 'Enemies': counts, 'SpawnInterval': round(min(2.0, max(0.3, spawn / max(1, sum(counts.values())))), 3),
                      'HealthScale': round(min(3.0, max(0.5, hs_wave)) * ch.get('Toughness', [1] * 5)[i], 3), 'SpeedScale': round(ch['SpeedScale'], 3), 'Boss': boss and last,
                      'Rhythm': R['Name']})
        planned += income * share[w - 1]
    # Rewards: one per-mission table so kills pay KillShare of income; the rest is clear Gold.
    bc = ch['Boss']
    boss_gold = (bc['Reward'] + sum(TYPES[t]['Reward'] for t in bc['Reserves'])) if boss else 0
    base_kill = sum(TYPES[t]['Reward'] * k for wv in waves for t, k in wv['Enemies'].items())
    m = max(0.5, (ch['KillShare'] * income - boss_gold) / base_kill)
    rewards = {t: max(1, round(TYPES[t]['Reward'] * m)) for t in ORDER + ['VoidGolem']}
    kill_total = 0
    for wv in waves:
        wv['ExpectedGold'] = sum(rewards[t] * k for t, k in wv['Enemies'].items())
        if wv['Boss']: wv['ExpectedGold'] += bc['Reward'] + sum(rewards[t] for t in bc['Reserves'])
        kill_total += wv['ExpectedGold']
    clear_total = max(0, income - kill_total)
    for wv, s in zip(waves, share):
        wv['CompletionGold'] = int(round(clear_total * s / 5) * 5)
    if boss: waves[-2]['CompletionGold'] += bc.get('Supply', 0)              # building Gold for the boss fight
    level.update(StartingGold=start, StartingLives=round(ch['Lives'] * PROFILE['Lives']), Waves=waves, EnemyRewards=rewards,
                 ExpectedKillGold=sum(wv['ExpectedGold'] for wv in waves), Identity=L['Identity'])
    level.pop('EliteSpawnSlots', None)
    est = sum(lerp(*ch['Spawn'], (w - 1) / max(1, W - 1)) + 45 + level['Intermission'] for w in range(1, W + 1)) / 60
    return {'id': lid, 'waves': W, 'start': start, 'kill': level['ExpectedKillGold'], 'clear': sum(wv['CompletionGold'] for wv in waves),
            'total': start + level['ExpectedKillGold'] + sum(wv['CompletionGold'] for wv in waves), 'enemies': sum(sum(wv['Enemies'].values()) for wv in waves),
            'estMinutes': round(est, 1), 'rewards': rewards}


rows = []
for chapter in cfg['Chapters']:
    bc = dict(B['Chapters'][str(chapter['Id'])]['Boss'])
    bc['HP'] = round(bc['HP'] * PROFILE['BossHP'])
    if '--report' not in sys.argv:
        chapter['Boss'].update(bc)
for level in cfg['Levels']:
    chapter = next(c for c in cfg['Chapters'] if c['Id'] == level['Chapter'])
    row = build_level(level, chapter)
    if row: rows.append(row)
print(f"{'id':5} {'waves':>5} {'start':>6} {'kill':>6} {'clear':>6} {'total':>6} {'enemies':>7} {'~min':>5}  rewards")
for r in rows:
    print(f"{r['id']:5} {r['waves']:>5} {r['start']:>6} {r['kill']:>6} {r['clear']:>6} {r['total']:>6} {r['enemies']:>7} {r['estMinutes']:>5}  " + ' '.join(f"{k[:5]}{v}" for k, v in r['rewards'].items()))
import campaign_roster                                                     # chapter creatures and the Nova Wisp level limit
campaign_roster.apply(cfg, TYPES); campaign_roster.check(cfg)
if '--report' not in sys.argv:
    (ROOT / 'tools/campaign-config.json').write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    # The boss archetypes carry the same numbers as the chapter (the Archive and the boss runtimes read both).
    for chapter in cfg['Chapters']:
        entry = next(c for c in next(v for v in scene['variables'] if v['name'] == 'EnemyTypes')['children'] if c['name'] == chapter['Boss']['Type'])
        for field in entry['children']:
            if field['name'] in ('HP', 'Armor', 'Speed', 'Reward'): field['value'] = chapter['Boss'][field['name']]
    (ROOT / 'layouts/game-scene.json').write_text(json.dumps(scene, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('Wrote 25 generated missions to tools/campaign-config.json. No backup created.')
