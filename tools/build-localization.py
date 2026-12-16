"""Build the EN/ID localization table (project global variable `Localization`, read by tools/localization-runtime.js).

Sources (edit these, then run this script, then tools/embed-free-placement.py):
    tools/locale/en.json   {key: English text}       UI, menus, configs, records
    tools/locale/id.json   {key: Bahasa Indonesia}   same keys; a missing key falls back to English at runtime
    tools/story-config.json  dialogue lines: English text stays in the story data. Each line gets a stable Key
                             (story.<scene>.<section>_<nn>), written back here the first time; its Indonesian text
                             lives in id.json under that key.
Placeholders: {name} for keyed text, {n} (or {n1}, {n2}.. to reorder) for numbers found in displayed strings.
Direct edits only, no backups.  Prints the keys still missing an Indonesian text.
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCALE = ROOT / 'tools/locale'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def var(name, value):
    if isinstance(value, dict):
        return {'name': name, 'type': 'structure', 'children': [var(k, v) for k, v in value.items()]}
    if isinstance(value, list):
        return {'name': name, 'type': 'array', 'children': [var(str(i), v) for i, v in enumerate(value)]}
    return {'name': name, 'type': 'boolean' if isinstance(value, bool) else 'number' if isinstance(value, (int, float)) else 'string', 'value': value}


def scene_slug(sid):
    m = re.match(r'Mission(\d)-(\d)$', sid)
    if m:
        kits = {1: 'emberfall', 2: 'tidelands', 3: 'aethergrove', 4: 'frostvoid', 5: 'nexus'}
        return f'{kits[int(m[1])]}_{int(m[1]):02d}_{int(m[2]):02d}'
    return re.sub(r'(?<!^)(?=[A-Z])', '_', sid).lower().replace('-', '_')


LINE_FIELDS = ('Lines', 'Victory', 'Comms', 'Cinematic', 'Ending', 'Refinery', 'Shield')
SCENE_TEXT = ('Title', 'Subtitle', 'RecordTitle', 'RecordSummary', 'StageClear', 'Secured', 'BossTitle', 'Card1', 'Card2', 'Card3', 'Card4', 'Objective', 'EchoLabel')


def story_entries():
    path = ROOT / 'tools/story-config.json'
    story = read(path); out = {}; changed = False
    for sid, d in story['Scenes'].items():
        slug = scene_slug(sid)
        for field in LINE_FIELDS:
            for i, line in enumerate(d.get(field) or [], 1):
                if not isinstance(line, dict) or 'Text' not in line: continue
                key = f'story.{slug}.{field.lower()}_{i:02d}'
                if line.get('Key') != key: line['Key'] = key; changed = True
                out[key] = line['Text']
        for field in SCENE_TEXT:
            if isinstance(d.get(field), str) and d[field]: out[f'story.{slug}.{field[0].lower() + field[1:]}'] = d[field]
    for name, sp in story.get('Speakers', {}).items():
        if sp.get('Title'): out[f'story.speaker.{name.lower()}.title'] = sp['Title']
    for i, c in enumerate(story.get('Categories') or []):
        out[f'story.category.{re.sub(r"[^a-z0-9]+", "_", c.lower()).strip("_")}'] = c
    if changed:
        path.write_text(json.dumps(story, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return out


def build():
    en = read(LOCALE / 'en.json'); idn = read(LOCALE / 'id.json')
    story = story_entries()
    clash = [k for k in story if k in en and en[k] != story[k]]
    assert not clash, ('story keys also in en.json with different text', clash[:5])
    en = {**en, **story}
    unknown = sorted(set(idn) - set(en))
    assert not unknown, ('id.json keys with no English source', unknown[:10])
    missing = sorted(k for k in en if not idn.get(k))
    # The same English text must not map to two different translations (the display hook matches by text).
    seen = {}
    for k, v in en.items():
        if idn.get(k):
            if v in seen and idn.get(seen[v]) and idn[seen[v]] != idn[k]:
                print(f'  note: "{v[:50]}" has two translations ({seen[v]}, {k}); the first is used for text matching')
            seen.setdefault(v, k)
    for k in en:
        for ph in set(re.findall(r'\{\w+\}', en[k])):
            if idn.get(k) and ph not in idn[k] and not re.fullmatch(r'\{n\d*\}', ph):
                raise SystemExit(f'{k}: placeholder {ph} missing in Indonesian text')
    data = {'Version': 1, 'Default': 'en', 'Languages': ['en', 'id'], 'StorageKey': 'starfallBastion.language',
            'Entries': [{'K': k, 'E': en[k], 'I': idn.get(k, '')} for k in sorted(en)]}
    project_path = ROOT / 'Tower Defense.json'
    project = read(project_path)
    project['variables'] = [v for v in project.get('variables', []) if v.get('name') != 'Localization'] + [var('Localization', data)]
    project_path.write_text(json.dumps(project, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'keys': len(en), 'story_keys': len(story), 'translated': len(en) - len(missing), 'missing_id': len(missing)}))
    if missing and '--list' in sys.argv:
        for k in missing: print('  missing', k, '=', en[k][:80])


if __name__ == '__main__':
    build()
