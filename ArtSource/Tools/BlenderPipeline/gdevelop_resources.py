"""Safe GDevelop image-resource registration for the Starfall Bastion Blender pipeline.

Plain Python (stdlib only), so it runs both inside Blender and from the command line.

The schema is the one every image resource in `Tower Defense.json` already uses
(700+ entries checked on 2026-12-05):

    {"file": <path>, "kind": "image", "metadata": "", "name": <path>, "smoothed": true, "userAdded": true}

Rules:
* Only image resources are added; existing entries are never modified or removed.
* An existing entry with the same name is reused when it points at the same file.
* A name that already points at a DIFFERENT file is an error (no silent overwrite).
* Two resources whose files differ only by case are rejected: the exporter flattens
  file names on Windows and such pairs overwrite each other in exported builds.
* The project is written only when something was added, with the project's own
  formatting (indent 2, UTF-8, platform newlines), and no copy is kept.

If GDevelop has the project open while this runs, GDevelop will not see the change
until the project is reloaded, and saving from the old editor state would drop it.
Close the project in GDevelop (or reload it) after registering.
"""
import json
from pathlib import Path


class RegistrationError(RuntimeError):
    pass


def _entry(path):
    return {'file': path, 'kind': 'image', 'metadata': '', 'name': path, 'smoothed': True, 'userAdded': True}


def register_images(project_file, rel_paths, dry_run=False):
    """Register project-relative image paths. Returns {'added': [...], 'existing': [...]}."""
    project_file = Path(project_file)
    root = project_file.parent
    data = json.loads(project_file.read_text(encoding='utf-8-sig'))
    resources = data['resources']['resources']
    by_name = {r['name']: r for r in resources}
    by_file_lower = {}
    for r in resources:
        if r.get('file'):
            by_file_lower.setdefault(r['file'].replace('\\', '/').lower(), r)
    added, existing = [], []
    for raw in rel_paths:
        path = raw.replace('\\', '/')
        if path.startswith('/') or '..' in path.split('/'):
            raise RegistrationError(f'Resource path must be project relative: {raw}')
        if not (root / path).is_file():
            raise RegistrationError(f'Resource file does not exist: {path}')
        if not path.lower().endswith('.png'):
            raise RegistrationError(f'Only PNG images are registered by the pipeline: {path}')
        current = by_name.get(path)
        if current:
            if current.get('file', '').replace('\\', '/') != path or current.get('kind') != 'image':
                raise RegistrationError(f'Resource name {path} already points at {current.get("file")} ({current.get("kind")})')
            existing.append(path)
            continue
        clash = by_file_lower.get(path.lower())
        if clash:
            raise RegistrationError(f'{path} differs only by case from registered file {clash["file"]}')
        entry = _entry(path)
        resources.append(entry)
        by_name[path] = entry
        by_file_lower[path.lower()] = entry
        added.append(path)
    if added and not dry_run:
        project_file.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return {'added': added, 'existing': existing}


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description='Register PNG files as GDevelop image resources.')
    ap.add_argument('project', help='Path to Tower Defense.json')
    ap.add_argument('paths', nargs='+', help='Project-relative PNG paths')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    print(json.dumps(register_images(a.project, a.paths, a.dry_run), indent=1))
