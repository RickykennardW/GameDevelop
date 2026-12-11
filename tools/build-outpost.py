"""Wire Ember Hollow (Stage 1-3 THE FALLEN OUTPOST, Stage 1-4 LAST DEPARTURE) into the project. Idempotent, in place, no backups.

    blender -b --factory-startup --python ArtSource/Blender/Tools/procedural/fallen_outpost_structures.py   (models + tools/outpost-anchors.json)
    python ArtSource/Tools/BlenderPipeline/run_export.py --blend ArtSource/Blender/Environment/Chapter01/C01_ENV_OUTPOST_001.blend
    python tools/build-civilians.py           (survivor sheets + tools/civilian-sheets.json)
    python tools/compose-outpost-audio.py     (SFX and the two ambience loops)
    python tools/build-outpost.py             (this file)
    python tools/build-chapter-maps.py; python tools/build-localization.py; python tools/build-prologue.py; python tools/embed-free-placement.py

Writes:
- layouts/game-scene.json: OutpostConfig (levels, map kinds -> Blender assets, anchors, survivor sheets, ship art) and the
  new AudioConfig.SFX keys (so every sound follows the Master / SFX settings and mute).
- tools/campaign-config.json: 1-3 renamed The Fallen Outpost; 1-4 becomes Last Departure, a Survival level: one wave
  held open by tools/outpost-runtime.js for the five-minute evacuation (the phases live in tools/outpost-config.json).
- Tower Defense.json: the audio resources.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
load = lambda f: json.loads((ROOT / f).read_text(encoding='utf-8-sig'))
def save(f, v): (ROOT / f).write_text(json.dumps(v, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
def var(name, value):
    base = {'name': name}
    if isinstance(value, dict): return {**base, 'type': 'structure', 'children': [var(k, v) for k, v in value.items()]}
    if isinstance(value, list): return {**base, 'type': 'array', 'children': [var(str(i), v) for i, v in enumerate(value)]}
    return {**base, 'type': 'boolean' if isinstance(value, bool) else 'number' if isinstance(value, (int, float)) else 'string', 'value': value}
def child(structure, name, value):
    structure['children'] = [c for c in structure.get('children', []) if c['name'] != name] + [var(name, value)]

cfg = load('tools/outpost-config.json'); anchors = load('tools/outpost-anchors.json')['Assets']; civ = load('tools/civilian-sheets.json')
maps = {m['Id']: m for m in load('tools/chapter-maps.json')['Maps']}
levels = {}
for lid, L in cfg['Levels'].items():
    m = maps[lid]; kinds = {k: a for k, a, *_ in m['Landmarks']}
    if m.get('RouteSpawn'): kinds['RouteSpawn'] = m['RouteSpawn']
    assert L['Ship'] in kinds and kinds[L['Ship']] == 'C01_ENV_OUTPOST_SHIP_001', (lid, 'ship landmark')
    for s in L.get('Schedule', []): assert s['From'] in kinds and anchors[kinds[s['From']]].get('door') or s['From'] in kinds, (lid, s)
    levels[lid] = {k: v for k, v in L.items()} | {'Kinds': kinds}
    if 'Aftermath' in L: levels[lid]['Aftermath'] = {k: v for k, v in L['Aftermath'].items() if k != 'Note'} | {'Bounds': load('tools/chapter-maps.json')['Surface']}
used = {a for L in levels.values() for a in L['Kinds'].values()}
missing = sorted(a for a in used if a.startswith('C01_ENV_OUTPOST') and a not in anchors); assert not missing, missing
for a in used:
    st = load('ArtSource/Tools/BlenderPipeline/asset_manifest.json')['assets'].get(a) if a.startswith('C01_ENV_OUTPOST') else True
    assert st, ('not exported', a)
for f in ['_idle.png'] + [f'_ramp_000{i}.png' for i in range(1, 7)]: assert (ROOT / (cfg['ShipArt'] + f)).is_file(), f
outpost = {'CivilianScale': cfg['CivilianScale'], 'ShipIdle': cfg['ShipArt'] + '_idle.png', 'ShipRamp': [cfg['ShipArt'] + f'_ramp_000{i}.png' for i in range(1, 7)], 'Levels': levels,
           'Anchors': {a: anchors[a] for a in sorted(used) if a in anchors},
           'Civilians': {k: civ[k] for k in ('Cell', 'Anchor', 'Rows', 'Cols', 'Order', 'Types')}}

# ---------------------------------------------------------------- Game Scene
scene = load('layouts/game-scene.json'); V = {v['name']: v for v in scene['variables']}
scene['variables'] = [v for v in scene['variables'] if v['name'] != 'OutpostConfig'] + [var('OutpostConfig', outpost)]
audio = next(ch for ch in V['AudioConfig']['children'] if ch['name'] == 'SFX')
for key, spec in cfg['Sounds'].items():
    if key == 'Note': continue
    f, group, gain, dur, cool = spec
    child(audio, key, {'Cooldown': cool, 'Duration': dur, 'File': f'assets/audio/story/{f}.ogg', 'Gain': gain, 'Group': group, 'VaryPitch': key in ('CivilianSteps', 'SparkCrackle', 'BoardingStep')})
save('layouts/game-scene.json', scene)

# ---------------------------------------------------------------- resources
project = load('Tower Defense.json'); resources = project['resources']['resources']; added = 0
for f in [v[0] for k, v in cfg['Sounds'].items() if k != 'Note'] + cfg['Ambience']:
    path = f'assets/audio/story/{f}.ogg'; assert (ROOT / path).is_file(), path
    if not any(r['name'] == path for r in resources):
        resources.append({'file': path, 'kind': 'audio', 'metadata': '', 'name': path, 'preloadAsMusic': False, 'preloadAsSound': True, 'preloadInCache': False, 'userAdded': True}); added += 1
if added: save('Tower Defense.json', project)

# ---------------------------------------------------------------- campaign levels
campaign = load('tools/campaign-config.json'); by = {lv['Id']: lv for lv in campaign['Levels']}
by['1-3']['Identity'] = 'The Fallen Outpost: hold the road through burning Ember Hollow while its survivors run to the shield.'
lv = by['1-4']; L = cfg['Levels']['1-4']
lv['Survival'] = {'Duration': L['Duration'], 'Civilians': L['Civilians'], 'Note': 'No waves: tools/outpost-runtime.js feeds this one wave for the whole evacuation (OutpostConfig.Levels.1-4.Phases).'}
first = L['Phases'][0]
lv['Waves'] = [{'Number': 1, 'Enemies': {'VoidHound': 1, 'VoidSentinel': 1}, 'SpawnInterval': first['Interval'], 'HealthScale': first['HealthScale'], 'SpeedScale': first['SpeedScale'],
                'Boss': False, 'Rhythm': 'Survival', 'ExpectedGold': 18, 'CompletionGold': 150}]
rate = sum(60 / p['Interval'] for p in L['Phases']); pay = lv['EnemyRewards']
mean = lambda p: sum(pay[t] * w for t, w in p['Mix'].items()) / sum(p['Mix'].values())
lv['ExpectedKillGold'] = round(sum(60 / p['Interval'] * mean(p) for p in L['Phases']) + sum(pay[t] for p in L['Phases'] for t in p.get('Once', [])))
lv['Identity'] = 'Last Departure: five minutes, no waves. Hold the landing pad while the survivors board the evacuation vessel.'
lv['DefaultEnemy'] = 'VoidSentinel'
save('tools/campaign-config.json', campaign)
print(f"Outpost wired: {len(levels)} levels, {len(outpost['Anchors'])} anchored assets, {len([k for k in cfg['Sounds'] if k != 'Note'])} SFX, {added} audio resources added; "
      f"1-4 timed spawns ~{round(rate)} over {L['Duration']} s, expected kill gold {lv['ExpectedKillGold']}")
