"""Measure tools/perf-bench.js in a fresh browser per run and report GDevelop profiler times (ms per frame).

python -B tools/perf-bench.py OUT.json [--runs=5] [--preview=DIR,DIR..] [--cpu=FILE.cpuprofile]
"""
import asyncio, hashlib, json, os, socket, statistics, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
import websockets

ROOT = Path(__file__).resolve().parent.parent
W = Path(os.environ['GD_VALIDATION_HOME'])
arg = lambda k, d=None: next((a.split('=', 1)[1] for a in sys.argv[2:] if a.startswith(f'--{k}=')), d)
SEED = "try{localStorage.setItem('starfallBastionCampaign.v1',JSON.stringify({PrologueDone:true,Story:%s}))}catch(e){}" % json.dumps({i: True for i in json.loads((ROOT/'tools/story-config.json').read_text(encoding='utf-8-sig'))['Records']})

async def run(preview, cpu=None):
    with socket.socket() as s: s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]
    with tempfile.TemporaryDirectory(prefix='bench-profile-', dir=W, ignore_cleanup_errors=True) as profile:
        proc = subprocess.Popen([os.environ['GD_BROWSER'], '--headless=new', '--disable-extensions', '--disable-background-networking', '--disable-sync', '--no-first-run', '--mute-audio',
            '--allow-file-access-from-files', f'--remote-debugging-port={port}', f'--user-data-dir={profile}', '--window-size=1920,1080', 'about:blank'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(100):
                try: target = next(t for t in json.load(urllib.request.urlopen(f'http://127.0.0.1:{port}/json', timeout=1)) if t['type'] == 'page'); break
                except Exception: await asyncio.sleep(.1)
            async with websockets.connect(target['webSocketDebuggerUrl'], max_size=200000000) as ws:
                n = 0
                async def call(method, **params):
                    nonlocal n; n += 1; await ws.send(json.dumps(dict(id=n, method=method, params=params)))
                    while True:
                        r = json.loads(await ws.recv())
                        if r.get('id') == n:
                            if 'error' in r: raise RuntimeError(r['error'])
                            return r['result']
                async def js(code):
                    r = await call('Runtime.evaluate', expression=code, returnByValue=True, awaitPromise=True)
                    if 'exceptionDetails' in r: raise RuntimeError(json.dumps(r['exceptionDetails'])[:1500])
                    return r['result'].get('value')
                await call('Page.enable'); await call('Page.addScriptToEvaluateOnNewDocument', source=SEED)
                await call('Emulation.setDeviceMetricsOverride', width=1920, height=1080, deviceScaleFactor=1, mobile=False)
                await call('Page.navigate', url=(preview/'clean-sidebar-live.html').as_uri())
                for _ in range(600):
                    if await js('!!(window.testGame&&testGame.getSceneStack().getCurrentScene()?.__levelsUI)'): break
                    await asyncio.sleep(.1)
                info = (await js((ROOT/'tools/perf-bench.js').read_text(encoding='utf-8')))['info']
                if cpu:
                    await call('Profiler.enable'); await call('Profiler.setSamplingInterval', interval=200); await call('Profiler.start')
                result = await js('__PERF()')
                if cpu: Path(cpu).write_text(json.dumps((await call('Profiler.stop'))['profile']))
                try: await call('Browser.close')
                except Exception: pass
        finally:
            # Also after an error: end the browser started here and its helpers, found by their own profile folder, never another Edge.
            try: proc.wait(10)
            except subprocess.TimeoutExpired: pass
            subprocess.run(['powershell', '-NoProfile', '-Command', "Get-CimInstance Win32_Process -Filter \"Name='msedge.exe'\" | Where-Object { $_.CommandLine -like '*"
                + Path(profile).name + "*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"], capture_output=True)
        time.sleep(.3)
    result['state'] = hashlib.md5(result['state'].encode()).hexdigest()[:10]
    return dict(info, **result)

PREVIEWS = [Path(p) for p in arg('preview', str(W/'preview')).split(',')]
runs = {p: [] for p in PREVIEWS}
for i in range(int(arg('runs', '5'))):
    for p in PREVIEWS:                                  # versions take turns, so background load hits them all alike
        r = asyncio.run(run(p, arg('cpu'))); runs[p].append(r)
        print(f"{p.name} run {i+1}: avg {r['avg']} ms  p95 {r['p95']}  max {r['max']}  enemies {r['enemies']}  state {r['state']}", flush=True)
out = []
for p, rs in runs.items():
    mid = lambda f: round(statistics.median(f(r) for r in rs), 3)
    out.append(dict(preview=p.name, info={k: rs[0][k] for k in ('enemies', 'towers', 'fusions', 'wave', 'gpu')}, avg=mid(lambda r: r['avg']), p95=mid(lambda r: r['p95']),
                    sections={k: mid(lambda r: r['sections'].get(k, 0)) for k in rs[0]['sections']}, states=sorted({r['state'] for r in rs}), runs=[{k: r[k] for k in ('avg', 'p95', 'max')} for r in rs]))
Path(sys.argv[1]).write_text(json.dumps(out, indent=1), encoding='utf-8')
print(f"{'median ms per frame':52}" + ''.join(f"{o['preview'][-9:]:>10}" for o in out))
for k in ['avg', 'p95', *out[0]['sections']]:
    row = [o['sections'].get(k, 0) if k in out[0]['sections'] else o[k] for o in out]
    if max(row) >= .05: print(f'{k[:51]:52}' + ''.join(f'{v:10.3f}' for v in row))
print('same battle in every run:', len({s for o in out for s in o['states']}) == 1)
