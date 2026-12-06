"""Command-line export for every Starfall Bastion Blender source.

    python ArtSource/Tools/BlenderPipeline/run_export.py                 # changed assets, register resources
    python ArtSource/Tools/BlenderPipeline/run_export.py --all           # re-render everything
    python ArtSource/Tools/BlenderPipeline/run_export.py --asset C01_ENV_DESTRUCTIBLE_ORE_001
    python ArtSource/Tools/BlenderPipeline/run_export.py --blend ArtSource/Blender/Environment/Chapter01/x.blend
    python ArtSource/Tools/BlenderPipeline/run_export.py --no-register   # render only

Blender runs headless once per .blend. The .blend files are opened read-only
(never saved). Resources are registered once, after all renders succeeded.
Exit code is non-zero if any asset failed; failures are printed, never ignored.
"""
import argparse, json, os, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gdevelop_resources  # noqa: E402


def main():
    cfg = json.loads((HERE / 'pipeline_config.json').read_text(encoding='utf-8'))
    root = (HERE / cfg['paths']['projectRoot']).resolve()
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    g.add_argument('--all', action='store_true', help='re-render every marked asset')
    g.add_argument('--asset', help='render one asset id')
    ap.add_argument('--blend', action='append', help='limit to these .blend files')
    ap.add_argument('--no-register', action='store_true')
    ap.add_argument('--blender', default=os.environ.get('BLENDER', cfg['blenderExecutable']))
    a = ap.parse_args()
    if not Path(a.blender).is_file():
        sys.exit(f'Blender not found at {a.blender} (set BLENDER or blenderExecutable in pipeline_config.json)')
    blends = [Path(b).resolve() for b in a.blend] if a.blend else sorted((root / cfg['paths']['sourceRoot']).rglob('*.blend'))
    if not blends:
        sys.exit('No .blend sources found under ' + cfg['paths']['sourceRoot'])
    mode = 'asset' if a.asset else 'all' if a.all else 'changed'
    files, failures, summary = [], [], []
    for blend in blends:
        with tempfile.TemporaryDirectory(prefix='sb_export_') as tmp:
            res_path = Path(tmp) / 'result.json'
            cmd = [a.blender, '-b', str(blend), '--python', str(HERE / 'export_starfall_assets.py'), '--',
                   '--mode', mode, '--result', str(res_path)] + (['--asset', a.asset] if a.asset else [])
            print('>>', blend, flush=True)
            proc = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
            for line in proc.stdout.splitlines():
                if line.startswith('  ') or line.startswith('SB_EXPORT') or 'Error' in line:
                    print(line)
            if not res_path.is_file():
                failures.append({'blend': str(blend), 'error': 'Blender exited without a result', 'log': (proc.stdout + proc.stderr)[-3000:]})
                continue
            out = json.loads(res_path.read_text(encoding='utf-8'))
        if a.asset and not out['results'] and not out['errors']:
            continue  # asset lives in another .blend
        failures += [dict(e, blend=str(blend)) for e in out['errors']]
        for r in out['results']:
            files += r['files']
            summary.append({'asset': r['asset'], 'skipped': r['skipped'], 'files': len(r['files']), 'stale': r.get('stale', [])})
    if a.asset and not summary and not failures:
        failures.append({'asset': a.asset, 'error': 'asset id not found in any .blend'})
    registration = None
    if files and not failures and not a.no_register:
        registration = gdevelop_resources.register_images(root / cfg['paths']['gdevelopProject'], files)
    print(json.dumps({'assets': summary, 'registration': registration,
                      'failures': [{k: v for k, v in f.items() if k != 'trace'} for f in failures]}, indent=1))
    if failures:
        for f in failures:
            if f.get('trace'): print(f['trace'], file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
