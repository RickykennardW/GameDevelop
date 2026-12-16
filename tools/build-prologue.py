"""Wire the Prologue (tutorial) into the project. Direct, idempotent edits; no copies or backups.

    python tools/build-prologue-art.py      # pixel art (characters, portraits, Cinder Construct, sketch)
    python tools/build-prologue-audio.py    # SFX
    python tools/build-prologue.py          # this file

- tools/campaign-config.json + Levels > CampaignConfig: Prologue (pseudo-level P-1 and training data) and Story
  (speakers, scenes, records) from tools/prologue-config.json and tools/story-config.json.
- Game Scene: Cinder Construct as a VoidCommonConfig entry (NOT an EnemyTypes archetype, so it never enters the
  wave budget, Monster Index or Monster Discovery), its 16 Enemy animations, its HP bar entry and its SFX.
- Tower Defense.json: every new file is registered (pixel art with smoothed=false).
- tools/source-mapping.json: tools/prologue-runtime.js as one JsCode event in the scene's first group.
"""
import copy, json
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

prologue = load('tools/prologue-config.json'); story = load('tools/story-config.json')
DIRS = ['Down', 'Left', 'Right', 'Up']; MODES = {'Idle': 4, 'Move': 4, 'Hit': 2, 'Death': 6}
SFX = {   # key: (file, group, gain, duration, cooldown)
    'CinderStep': ('cinder_step', 'low', .35, .16, .22), 'CinderActivate': ('cinder_activate', 'medium', .6, 1.1, .3),
    'CinderMove': ('cinder_move', 'low', .3, .35, .5), 'CinderImpact': ('cinder_impact', 'low', .45, .28, .09),
    'CinderBreak': ('cinder_break', 'medium', .65, .9, .05), 'CinderShutdown': ('cinder_shutdown', 'medium', .5, .8, .05),
    'StoryChime': ('story_chime', 'ui', .45, .9, .1), 'TrainingComplete': ('training_complete', 'high', .7, 2.2, 1.0)}

STORY_SFX = {   # key: (file, group, gain, duration, cooldown), Stage 1-1 field and cinematic
    'ShieldActivate': ('shield_activate', 'medium', .55, 1.5, .5), 'ShieldImpact': ('shield_impact', 'medium', .5, .7, .25),
    'SignalCorruption': ('signal_corruption', 'medium', .5, 2.0, 1.0), 'SignalTransmission': ('signal_transmission', 'medium', .45, 2.6, 1.0),
    'CoreInstability': ('core_instability', 'medium', .55, 2.2, 1.0), 'CoreRupture': ('core_rupture', 'high', .7, 2.2, 1.0),
    'EnergyDissipate': ('energy_dissipate', 'medium', .45, 2.6, 1.0),
    # Stage 1-3 The Broken Frequency: the transmission station
    'MachineryActivation': ('machinery_activation', 'medium', .5, 2.4, 1.0), 'AntennaRotation': ('antenna_rotation', 'medium', .45, 2.0, 1.0),
    'ElectricalInterference': ('electrical_interference', 'medium', .35, 2.2, 1.0), 'EnergyPulse': ('energy_pulse', 'medium', .55, 2.4, .8),
    'StationShutdown': ('station_shutdown', 'medium', .5, 3.0, 1.0), 'ScannerDetection': ('scanner_detection', 'ui', .45, 1.2, .5)}
MUSIC = {'WarmBeginning': 'a_warm_beginning', 'CalderaSignal': 'the_caldera_signal'}
LEVEL_MUSIC = {'P-1': 'WarmBeginning', '1-1': 'CalderaSignal'}   # 1-5 and every other boss stage: the boss theme starts with the fight (AudioConfig.BossMusic, compose-saga-audio.py)

# ---------------------------------------------------------------- campaign config (Levels scene and source json)
campaign = load('tools/campaign-config.json')
campaign['Prologue'] = {**prologue['Level'], 'Training': {k: v for k, v in prologue.items() if k not in ('Level', 'Note', 'Version')}}
campaign['Story'] = {k: v for k, v in story.items() if k != 'Note'}
save('tools/campaign-config.json', campaign)
levels = load('layouts/levels.json')
levels['variables'] = [v for v in levels['variables'] if v['name'] != 'CampaignConfig'] + [var('CampaignConfig', campaign)]
save('layouts/levels.json', levels)

# ---------------------------------------------------------------- resources
project = load('Tower Defense.json'); resources = project['resources']['resources']
def register(path, kind='image', smoothed=True):
    assert (ROOT / path).is_file(), path
    if any(r['name'] == path for r in resources): return
    entry = {'file': path, 'kind': kind, 'metadata': '', 'name': path, 'userAdded': True}
    if kind == 'image': entry['smoothed'] = smoothed
    else: entry.update(preloadAsSound=True, preloadAsMusic=False, preloadInCache=False)
    resources.append(entry)
for sp in story['Speakers'].values():
    if sp.get('Sheet'): register(sp['Sheet'], smoothed=False)  # voice-only speakers (Silence, Archive) have no art
    for p in sp['Portraits'].values(): register(p, smoothed=False)
register(story['Art']['Sketch'], smoothed=False)
# Chapters 2 to 5 and the epilogue (tools/build-saga-art.py)
for f in [*story['Art']['StoryFiles'], *(v['Image'] for b in story['Art']['BossStory'].values() for v in b['Views'].values())]: register(f, smoothed=False)
for mode, n in MODES.items():
    for d in DIRS:
        for i in range(n): register(f'assets/prologue/cinder/{mode}_{d}_{i}.png', smoothed=False)
for f, *_ in SFX.values(): register(f'assets/prologue/audio/{f}.wav', 'audio')
register('assets/prologue/audio/magma_ambience.wav', 'audio')
# Story soundtrack and Stage 1-1 SFX (tools/compose-story-audio.py). Music streams (not preloaded), like the other tracks.
for f in MUSIC.values():
    path = f'assets/audio/music/{f}.ogg'; assert (ROOT / path).is_file(), path
    if not any(r['name'] == path for r in resources):
        resources.append({'file': path, 'kind': 'audio', 'metadata': '', 'name': path, 'preloadAsMusic': False, 'preloadAsSound': False, 'preloadInCache': False, 'userAdded': True})
for f, *_ in STORY_SFX.values(): register(f'assets/audio/story/{f}.ogg', 'audio')
register('assets/audio/story/caldera_ambience.ogg', 'audio')
register('assets/audio/story/canyon_ambience.ogg', 'audio')   # Stage 1-3 (Mission1-3.Ambience)
save('Tower Defense.json', project)

# ---------------------------------------------------------------- Game Scene
scene = load('layouts/game-scene.json'); V = {v['name']: v for v in scene['variables']}
c = prologue['Cinder']
child(V['VoidCommonConfig'], 'CinderConstruct', {'DeathDuration': c['DeathDuration'], 'HitDuration': c['HitDuration'], 'IdleDuration': c['IdleDuration'],
      'MoveDuration': c['MoveDuration'], 'RenderScale': c['RenderScale'], 'Name': c['Name'], 'HP': prologue['Waves']['Training'][0]['HP'],
      'Speed': c['Speed'], 'Armor': c['Armor'], 'Reward': c['Reward'], 'Training': True})
hp = next(ch for ch in V['EnemyHPBarConfig']['children'] if ch['name'] == 'Types')
child(hp, 'CinderConstruct', {'HeadOffset': 46, 'Width': 26})
audio = next(ch for ch in V['AudioConfig']['children'] if ch['name'] == 'SFX')
for key, (f, group, gain, dur, cool) in SFX.items():
    child(audio, key, {'Cooldown': cool, 'Duration': dur, 'File': f'assets/prologue/audio/{f}.wav', 'Gain': gain, 'Group': group, 'VaryPitch': key in ('CinderStep', 'CinderImpact')})
for key, (f, group, gain, dur, cool) in STORY_SFX.items():
    child(audio, key, {'Cooldown': cool, 'Duration': dur, 'File': f'assets/audio/story/{f}.ogg', 'Gain': gain, 'Group': group, 'VaryPitch': key == 'ShieldImpact'})
music = next(ch for ch in V['AudioConfig']['children'] if ch['name'] == 'Music')
for key, f in MUSIC.items(): child(music, key, {'Duration': 144 if key == 'WarmBeginning' else 131, 'File': f'assets/audio/music/{f}.ogg'})
child(V['AudioConfig'], 'LevelMusic', LEVEL_MUSIC)   # read by tools/audio-runtime.js: a stage that owns its soundtrack
enemy = next(o for o in scene['objects'] if o['name'] == 'Enemy')
template = next(a for a in enemy['animations'] if a['name'] == 'VoidGuardIdle_Down')
frame = copy.deepcopy(template['directions'][0]['sprites'][0])
enemy['animations'] = [a for a in enemy['animations'] if not a['name'].startswith('CinderConstruct')]
for mode, n in MODES.items():
    seconds = c[mode + 'Duration'] if mode + 'Duration' in c else (c['HitDuration'] if mode == 'Hit' else c['DeathDuration'])
    for d in DIRS:
        sprites = []
        for i in range(n):
            s = copy.deepcopy(frame); s['image'] = f'assets/prologue/cinder/{mode}_{d}_{i}.png'; sprites.append(s)
        enemy['animations'].append({'name': f'CinderConstruct{mode}_{d}', 'useMultipleDirections': False,
                                    'directions': [{'looping': mode in ('Idle', 'Move'), 'timeBetweenFrames': round(seconds / n, 4), 'sprites': sprites}]})
save('layouts/game-scene.json', scene)

# ---------------------------------------------------------------- runtime source mapping (embedded by embed-free-placement.py)
mapping = load('tools/source-mapping.json')
if not any(e[2] == 'prologue-runtime.js' for e in mapping):
    scene = load('layouts/game-scene.json')
    index = len(scene['events'][0]['events'])
    scene['events'][0]['events'].append({'type': 'BuiltinCommonInstructions::JsCode', 'parameterObjects': '', 'useStrict': True, 'inlineCode': []})
    mapping.append([0, [index], 'prologue-runtime.js'])
    save('layouts/game-scene.json', scene)
    (ROOT / 'tools/source-mapping.json').write_text(json.dumps(mapping, indent=2) + '\n', encoding='utf-8')
mapping = load('tools/source-mapping.json')
if not any(e[2] == 'campaign-story-runtime.js' for e in mapping):
    # Campaign story director, after prologue-runtime.js (needs game.__storyKit) and before campaign-game-after.js.
    scene = load('layouts/game-scene.json')
    index = len(scene['events'][0]['events'])
    scene['events'][0]['events'].append({'type': 'BuiltinCommonInstructions::JsCode', 'parameterObjects': '', 'useStrict': True, 'inlineCode': []})
    mapping.append([0, [index], 'campaign-story-runtime.js'])
    save('layouts/game-scene.json', scene)
    (ROOT / 'tools/source-mapping.json').write_text(json.dumps(mapping, indent=2) + '\n', encoding='utf-8')
print('prologue wired:', len(prologue['Steps']), 'steps,', len(story['Scenes']), 'scenes,', sum(MODES.values()) * 4, 'Cinder frames')
