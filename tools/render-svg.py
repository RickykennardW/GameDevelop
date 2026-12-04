"""Rasterise SVG art to transparent PNG through one headless Chromium (Edge/Chrome) via CDP.

Usage from Python:  render = runpy.run_path('tools/render-svg.py')['render_many']
                    render_many([(svg_text, width, height, out_path), ...])
Browser: GD_BROWSER env var, else Chrome, else Edge. No project copies are made.
"""
import asyncio, base64, json, os, socket, subprocess, tempfile, time, urllib.request
from pathlib import Path
import websockets

CANDIDATES = [os.environ.get('GD_BROWSER', ''), 'C:/Program Files/Google/Chrome/Application/chrome.exe',
              'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe']


def browser():
    for c in CANDIDATES:
        if c and Path(c).is_file():
            return c
    raise RuntimeError('No Chromium browser found; set GD_BROWSER')


async def _run(jobs):
    sock = socket.socket(); sock.bind(('127.0.0.1', 0)); port = sock.getsockname()[1]; sock.close()
    profile = tempfile.TemporaryDirectory(prefix='svg-render-')
    proc = subprocess.Popen([browser(), '--headless', '--disable-gpu', '--hide-scrollbars', '--no-first-run', '--disable-extensions',
                             '--remote-debugging-port=' + str(port), '--user-data-dir=' + profile.name, 'about:blank'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        target = None
        for _ in range(150):
            try:
                target = next(t for t in json.load(urllib.request.urlopen(f'http://127.0.0.1:{port}/json', timeout=1)) if t['type'] == 'page'); break
            except Exception:
                await asyncio.sleep(.1)
        assert target, 'browser debugging endpoint unavailable'
        async with websockets.connect(target['webSocketDebuggerUrl'], max_size=200_000_000) as ws:
            seq = 0

            async def call(method, **params):
                nonlocal seq
                seq += 1; my = seq
                await ws.send(json.dumps({'id': my, 'method': method, 'params': params}))
                while True:
                    msg = json.loads(await ws.recv())
                    if msg.get('id') == my:
                        if 'error' in msg: raise RuntimeError(msg['error'])
                        return msg.get('result', {})

            await call('Page.enable')
            await call('Emulation.setDefaultBackgroundColorOverride', color={'r': 0, 'g': 0, 'b': 0, 'a': 0})
            for svg, w, h, out in jobs:
                await call('Emulation.setDeviceMetricsOverride', width=w, height=h, deviceScaleFactor=1, mobile=False)
                page = ('<!doctype html><html><head><style>html,body{margin:0;padding:0;background:transparent;overflow:hidden}'
                        'svg{display:block}</style></head><body>' + svg + '</body></html>')
                # setDocumentContent has no data-URL size cap (large SVGs exceed 2 MB).
                tree = await call('Page.getFrameTree')
                await call('Page.setDocumentContent', frameId=tree['frameTree']['frame']['id'], html=page)
                # Wait until the document (and any filters) settle.
                for _ in range(200):
                    r = await call('Runtime.evaluate', expression='document.readyState', returnByValue=True)
                    if r['result']['value'] == 'complete': break
                    await asyncio.sleep(.05)
                await call('Runtime.evaluate', expression='new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))', awaitPromise=True)
                shot = await call('Page.captureScreenshot', format='png', clip={'x': 0, 'y': 0, 'width': w, 'height': h, 'scale': 1}, captureBeyondViewport=True)
                Path(out).parent.mkdir(parents=True, exist_ok=True)
                Path(out).write_bytes(base64.b64decode(shot['data']))
    finally:
        proc.terminate()
        try: proc.wait(10)
        except Exception: proc.kill()
        time.sleep(.3)
        try: profile.cleanup()
        except Exception: pass


def render_many(jobs):
    jobs = list(jobs)
    if jobs:
        asyncio.run(_run(jobs))


if __name__ == '__main__':
    import sys
    src, w, h, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    render_many([(Path(src).read_text(encoding='utf-8'), w, h, out)])
