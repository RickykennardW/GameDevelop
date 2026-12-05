"""Register the Astral Refinery runtime event, its four sound cues and their audio resources (idempotent, in place)."""
import json, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def pack(name, value):
    v = {'name': name, 'persistentUuid': str(uuid.uuid4())}
    if isinstance(value, dict): return {**v, 'type': 'structure', 'children': [pack(k, x) for k, x in value.items()]}
    return {**v, 'type': 'boolean' if isinstance(value, bool) else 'number' if isinstance(value, (int, float)) else 'string', 'value': value}


CUES = [  # id, file, duration, gain, group, cooldown: production is quiet and plays at most once per wave payout
    ('RefineryRestore', 'assets/audio/gameplay/refinery_restore.wav', 1.25, .62, 'medium', .3),
    ('RefineryUpgrade', 'assets/audio/gameplay/refinery_upgrade.wav', 1.0, .6, 'medium', .3),
    ('RefineryProduce', 'assets/audio/gameplay/refinery_produce.wav', .62, .34, 'low', 1.5),
    ('RefineryClear', 'assets/audio/gameplay/refinery_clear.wav', .8, .55, 'medium', .3)]

scene_path = ROOT / 'layouts/game-scene.json'; scene = json.loads(scene_path.read_text(encoding='utf-8'))
audio = next(v for v in scene['variables'] if v['name'] == 'AudioConfig')
sfx = next(v for v in audio['children'] if v['name'] == 'SFX')['children']
for name, file, duration, gain, group, cooldown in CUES:
    if not any(v['name'] == name for v in sfx):
        sfx.append(pack(name, {'File': file, 'Duration': duration, 'Gain': gain, 'Group': group, 'Cooldown': cooldown, 'VaryPitch': False}))

mapping_path = ROOT / 'tools/source-mapping.json'; mapping = json.loads(mapping_path.read_text(encoding='utf-8'))
if not any(entry[2] == 'refinery-runtime.js' for entry in mapping):
    # Runs in the per-frame setup group after environment-runtime.js (map FX) so its sprites and FX layer exist.
    index = len(scene['events'][0]['events'])
    scene['events'][0]['events'].append({'type': 'BuiltinCommonInstructions::JsCode', 'parameterObjects': '', 'useStrict': True, 'inlineCode': []})
    mapping.append([0, [index], 'refinery-runtime.js'])
    mapping_path.write_text(json.dumps(mapping, indent=2) + '\n', encoding='utf-8')
scene_path.write_text(json.dumps(scene, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

project_path = ROOT / 'Tower Defense.json'; project = json.loads(project_path.read_text(encoding='utf-8')); resources = project['resources']['resources']
for _, file, *_ in CUES:
    if not any(r['name'] == file for r in resources):
        resources.append({'file': file, 'kind': 'audio', 'metadata': '', 'name': file, 'preloadAsMusic': False, 'preloadAsSound': True, 'preloadInCache': False, 'userAdded': True})
project_path.write_text(json.dumps(project, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('Registered refinery-runtime.js event, 4 refinery cues and their audio resources.')
