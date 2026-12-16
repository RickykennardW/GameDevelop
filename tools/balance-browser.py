"""Run diagnostic/validation JavaScript in the actual exported GDevelop preview.

Fixture scripts operate a test scene only. They do not replace gameplay code.
Usage: python tools/balance-browser.py SCRIPT.js OUTPUT.json [SCREENSHOT.png]
"""
import asyncio, base64, hashlib, io, json, os, socket, subprocess, sys, tempfile, urllib.request
from pathlib import Path
import websockets

ROOT = Path(__file__).resolve().parent.parent
W = Path(os.environ.get('GD_VALIDATION_HOME', r'C:\Users\My ASUS\.codex\visualizations\2026\10\06\01a11249-1cf3-7f03-9834-01083d6fb50c\gdevelop-shop-rework-validation'))
sock = socket.socket(); sock.bind(('127.0.0.1', 0)); port = sock.getsockname()[1]; sock.close()
profile=tempfile.TemporaryDirectory(prefix='balance-browser-profile-',dir=W)
profile_path=Path(profile.name).resolve()
assert profile_path.parent==W.resolve() and profile_path.name.startswith('balance-browser-profile-')
def start_browser():
    page='clean-sidebar-release-check.html' if '--non-preview' in sys.argv else 'clean-sidebar-live.html'
    return subprocess.Popen([os.environ.get('GD_BROWSER','C:/Program Files/Google/Chrome/Application/chrome.exe'), '--headless', '--disable-extensions', '--disable-background-networking', '--disable-component-update', '--disable-sync', '--no-first-run', '--allow-file-access-from-files', '--remote-debugging-port='+str(port), '--user-data-dir='+profile.name, '--window-size=1920,1080', '--hide-scrollbars', (W/'preview'/page).as_uri()], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
proc = start_browser()

async def main():
    target = None
    for _ in range(50):
        try:
            target = next(t for t in json.load(urllib.request.urlopen(f'http://127.0.0.1:{port}/json', timeout=1)) if t['type']=='page'); break
        except Exception:
            if proc.poll() is not None: raise RuntimeError(proc.stderr.read().decode(errors='replace')[-3000:])
            await asyncio.sleep(.1)
    if not target: raise RuntimeError('Native Chrome debugging endpoint did not start')
    async with websockets.connect(target['webSocketDebuggerUrl'], max_size=40000000) as ws:
        count = 0; errors = []; progress = []
        async def call(method, params=None):
            nonlocal count
            count += 1; await ws.send(json.dumps(dict(id=count, method=method, params=params or {})))
            while True:
                r = json.loads(await ws.recv())
                if r.get('method')=='Runtime.consoleAPICalled':
                    for arg in r['params'].get('args',[]):
                        if isinstance(arg.get('value'),str) and arg['value'].startswith('BALANCE PROGRESS'):
                            progress.append(arg['value'])
                            print(arg['value'],flush=True)
                if r.get('method')=='Runtime.exceptionThrown' or (r.get('method')=='Runtime.consoleAPICalled' and r['params'].get('type')=='error') or (r.get('method')=='Log.entryAdded' and r['params']['entry'].get('level')=='error'): errors.append(r)
                if r.get('id')==count:
                    if 'error' in r: raise RuntimeError(r['error'])
                    return r.get('result', {})
        async def js(code):
            r = await call('Runtime.evaluate', dict(expression=code, returnByValue=True, awaitPromise=True))
            if 'exceptionDetails' in r: raise RuntimeError(r['exceptionDetails'])
            return r.get('result', {}).get('value')
        await call('Runtime.enable'); await call('Log.enable')
        # Suites start as a returning player (PrologueDone) so first-run routing into the Prologue does not hijack them.
        # Seeded once per tab (sessionStorage), so in-suite reloads and Fresh Start resets behave like a real player.
        # --first-run skips the seed: the profile is a brand-new player (tools/prologue-qa.js).
        # (The page already loaded once before this point, so the seed overwrites whatever that load stored.)
        # Gameplay suites also start with every story record seen (no mission intros/victory scenes in their way);
        # --story keeps the story sealed for tools/campaign-story-qa.js.
        story_ids = [] if '--story' in sys.argv else json.loads((Path(__file__).resolve().parent / 'story-config.json').read_text(encoding='utf-8-sig'))['Records']
        seed=("s.PrologueDone=true;s.StoryCutscenes='first';s.Story=Object.assign(s.Story||{},"+json.dumps({i: True for i in story_ids})+");localStorage.setItem(k,JSON.stringify(s));") if '--first-run' not in sys.argv else "localStorage.removeItem(k);"
        await call('Page.enable')
        await call('Page.addScriptToEvaluateOnNewDocument', dict(source="try{if(!sessionStorage.getItem('qaPrologueSeed')){sessionStorage.setItem('qaPrologueSeed','1');const k='starfallBastionCampaign.v1',s=JSON.parse(localStorage.getItem(k)||'{}')||{};"+seed+"}}catch(e){}"))
        await call('Page.reload')
        ready='__prologue' if '--prologue' in sys.argv else '__levelsUI' if '--levels' in sys.argv else '__mainMenu' if '--menu' in sys.argv else '__starCannon'
        for _ in range(300):
            if await js('!!(window.testGame&&testGame.getSceneStack().getCurrentScene()?.'+ready+')'): break
            await asyncio.sleep(.1)
        viewport=next((a.split('=',1)[1] for a in sys.argv[3:] if a.startswith('--viewport=')),'1920x1080')
        vw,vh=map(int,viewport.split('x'))
        dpr=float(next((a.split('=',1)[1] for a in sys.argv[3:] if a.startswith('--dpr=')),'1'))   # --dpr=2: emulate a Retina/HiDPI screen
        await call('Emulation.setDeviceMetricsOverride', dict(width=vw,height=vh,deviceScaleFactor=dpr,mobile=False))
        mode=next((a.split('=',1)[1] for a in sys.argv[3:] if a.startswith('--mode=')),None)
        if mode: await js('globalThis.BALANCE_MODE='+json.dumps(mode))
        if '--workspace-fixture' in sys.argv:
            await js('globalThis.TEST_WORKSPACE_URI='+json.dumps(ROOT.as_uri()+'/'))
        if '--gesture' in sys.argv:
            await js('globalThis.audioGateBeforeGesture=!!testGame.getSceneStack().getCurrentScene().__audio&&!testGame.getSceneStack().getCurrentScene().__audio.unlocked')
            await call('Input.dispatchMouseEvent',dict(type='mousePressed',x=10,y=10,button='left',clickCount=1))
            await call('Input.dispatchMouseEvent',dict(type='mouseReleased',x=10,y=10,button='left',clickCount=1))
        try:
            sequence=next((a.split('=',1)[1] for a in sys.argv[3:] if a.startswith('--resize-sequence=')),None)
            if sequence:
                result={'resizeSequence':[]}
                for dimensions in sequence.split(','):
                    rw,rh=map(int,dimensions.split('x'))
                    await call('Emulation.setDeviceMetricsOverride',dict(width=rw,height=rh,deviceScaleFactor=1,mobile=False))
                    await asyncio.sleep(.2)
                    result['resizeSequence'].append(await js(Path(sys.argv[1]).read_text(encoding='utf-8')))
            else: result = await js(Path(sys.argv[1]).read_text(encoding='utf-8'))
            followup=next((a.split('=',1)[1] for a in sys.argv[3:] if a.startswith('--then=')),None)
            if followup:result['followup']=await js(Path(followup).read_text(encoding='utf-8'))
        except Exception as exc:
            Path(sys.argv[2]).write_text(json.dumps(dict(failure=str(exc),progress=progress,consoleErrors=errors),indent=2),encoding='utf-8'); raise
        if '--minimize-check' in sys.argv:
            window = await call('Browser.getWindowForTarget')
            window_id = window['windowId']
            try:
                await call('Browser.setWindowBounds', dict(windowId=window_id,bounds={'windowState':'minimized'}))
                await asyncio.sleep(.2)
                minimized = await call('Browser.getWindowBounds',dict(windowId=window_id))
                hidden = await js('document.hidden')
            finally:
                await call('Browser.setWindowBounds',dict(windowId=window_id,bounds={'windowState':'normal'}))
            await asyncio.sleep(.2)
            restored = await call('Browser.getWindowBounds',dict(windowId=window_id))
            result['windowMinimize']={'minimized':minimized['bounds']['windowState'],
                'hidden':hidden,'restored':restored['bounds']['windowState'],
                'afterRestore':await js(Path(sys.argv[1]).read_text(encoding='utf-8'))}
        if '--dev-keyboard-check' in sys.argv:
            bounds=await js('(()=>{const d=testGame.getSceneStack().getCurrentScene().__devCheats;d.input.blur();const r=d.input.getBoundingClientRect();return{x:r.x+r.width/2,y:r.y+r.height/2};})()')
            await call('Input.dispatchMouseEvent',dict(type='mousePressed',x=bounds['x'],y=bounds['y'],button='left',clickCount=1))
            await call('Input.dispatchMouseEvent',dict(type='mouseReleased',x=bounds['x'],y=bounds['y'],button='left',clickCount=1))
            before=await js('(()=>{const s=testGame.getSceneStack().getCurrentScene();s.renderAndStep(16.667);testGame.getInputManager().onFrameEnded();return{gold:s.getVariables().get("Money").getAsNumber(),wave:s.getVariables().get("Wave").getAsNumber(),focused:document.activeElement===s.__devCheats.input};})()')
            if not before['focused']:raise RuntimeError('Native pointer did not focus developer input')
            await call('Input.insertText',dict(text='250000'))
            await call('Input.dispatchKeyEvent',dict(type='keyDown',key='Enter',code='Enter',windowsVirtualKeyCode=13))
            await call('Input.dispatchKeyEvent',dict(type='keyUp',key='Enter',code='Enter',windowsVirtualKeyCode=13))
            entered=await js('(()=>{const s=testGame.getSceneStack().getCurrentScene();s.renderAndStep(16.667);testGame.getInputManager().onFrameEnded();return{gold:s.getVariables().get("Money").getAsNumber(),hud:s.getObjects("MoneyText")[0].getString()};})()')
            if entered['gold']!=before['gold']+250000 or entered['hud']!=str(entered['gold']):raise RuntimeError('Native input / Enter failed developer Gold transaction')
            await call('Input.dispatchKeyEvent',dict(type='keyDown',key=' ',code='Space',windowsVirtualKeyCode=32))
            await call('Input.dispatchKeyEvent',dict(type='keyUp',key=' ',code='Space',windowsVirtualKeyCode=32))
            actual=await js('(()=>{const s=testGame.getSceneStack().getCurrentScene();s.renderAndStep(16.667);testGame.getInputManager().onFrameEnded();return{wave:s.getVariables().get("Wave").getAsNumber(),space:testGame.getInputManager().isKeyPressed(32)};})()')
            if actual['wave']!=before['wave'] or actual['space']:raise RuntimeError('Developer text field leaked gameplay Space input')
            result['nativeKeyboard']={'nativePointerFocus':True,'typedGold':250000,'enterAddedExactlyOnce':True,'hudImmediate':True,'spaceDidNotStartWave':True}
        if '--fullscreen-check' in sys.argv:
            window_id = (await call('Browser.getWindowForTarget'))['windowId']
            await call('Emulation.clearDeviceMetricsOverride')
            try:
                await call('Browser.setWindowBounds', dict(windowId=window_id, bounds={'windowState':'fullscreen'}))
                await asyncio.sleep(.3)
                state = (await call('Browser.getWindowBounds', dict(windowId=window_id)))['bounds']['windowState']
                if state != 'fullscreen': raise RuntimeError(f'Chrome did not enter fullscreen: {state}')
                result['fullscreen'] = await js(Path(sys.argv[1]).read_text(encoding='utf-8'))
            finally:
                await call('Browser.setWindowBounds', dict(windowId=window_id, bounds={'windowState':'normal'}))
        if '--language-reload-check' in sys.argv:
            language = await js('testGame.__i18n.lang')
            await call('Page.reload')
            for _ in range(300):
                if await js('!!window.testGame?.getSceneStack().getCurrentScene()?.__mainMenu'): break
                await asyncio.sleep(.1)
            actual = await js('testGame.__i18n.lang')
            if language != 'id' or actual != language:
                raise RuntimeError(f'Saved Indonesian language did not survive reload: {language} / {actual}')
            result['languageReload'] = actual
        if '--campaign-reload-check' in sys.argv:
            expected=await js('({campaign:testGame.__campaign.save,audio:testGame.__celestialAudioSettings,archive:localStorage.getItem("celestialVoidFusionDiscovery.v1")})')
            await call('Page.reload')
            for _ in range(300):
                if await js('!!(window.testGame&&testGame.getSceneStack().getCurrentScene()?.__levelsUI)'):break
                await asyncio.sleep(.1)
            actual=await js('({save:testGame.__campaign.save,audio:testGame.getSceneStack().getCurrentScene().__levelsUI.settings,archive:localStorage.getItem("celestialVoidFusionDiscovery.v1"),stage:testGame.getSceneStack().getCurrentScene().__levelsUI.stage,unrelated:localStorage.getItem("campaignUnrelatedCheck")})')
            if actual['save']!=expected['campaign'] or actual['audio']!=expected['audio'] or actual['archive']!=expected['archive'] or actual['stage']!=-1 or actual['unrelated']!='preserve':raise RuntimeError('Campaign save/tutorial/audio/archive reload check failed')
            result['pageReload']=actual
        if '--reload-check' in sys.argv:
            await call('Page.reload')
            for _ in range(300):
                if await js('!!(window.testGame&&testGame.getSceneStack().getCurrentScene()?.__audio)'): break
                await asyncio.sleep(.1)
            reloaded=await js('({settings:testGame.getSceneStack().getCurrentScene().__audio.settings,unlocked:testGame.getSceneStack().getCurrentScene().__audio.unlocked})')
            if reloaded['settings']!=result['saved'] or reloaded['unlocked']:raise RuntimeError('Audio settings/autoplay reload check failed')
            result['reload']=reloaded
        if '--fusion-relaunch-check' in sys.argv:
            await call('Page.reload')
            for _ in range(300):
                if await js('!!(window.testGame&&testGame.getSceneStack().getCurrentScene()?.__fusion&&testGame.__fusionArchive?.persistent)'): break
                await asyncio.sleep(.1)
            await js('globalThis.FUSION_PERSISTENCE_EXPECTATION='+json.dumps(result))
            result['pageReload']=await js((ROOT/'tools/fusion-persistence-qa.js').read_text(encoding='utf-8'))
        if '--pause-native-input' in sys.argv:
            # Real browser key events need the running application's frame loop.
            # A paused harness can clear its key edge before a later CDP step.
            await js('testGame.pause(false)')
            async def native_step():
                await asyncio.sleep(.1)
                return await js('(()=>{const s=testGame.getSceneStack().getCurrentScene();return{active:s.__pauseUI.active,visible:s.__pauseUI.root.visible&&s.getLayer("GameOverUI").isVisible(),speed:s.getTimeManager().getTimeScale()};})()')
            await call('Input.dispatchKeyEvent',dict(type='keyDown',key='Escape',code='Escape',windowsVirtualKeyCode=27))
            state=await native_step()
            if state['active'] or state['speed']!=1:raise RuntimeError('Native Escape did not resume: '+str(state)+' / '+str(await js('({key:testGame.getInputManager().isKeyPressed(27),focus:document.activeElement?.tagName,typing:testGame.getSceneStack().getCurrentScene().getVariables().get("DevGoldInputFocused").getAsBoolean()})')))
            for _ in range(4):
                await call('Input.dispatchKeyEvent',dict(type='keyDown',key='Escape',code='Escape',windowsVirtualKeyCode=27,autoRepeat=True))
                if (await native_step())['active']:raise RuntimeError('Native held Escape opened duplicate pause')
            await call('Input.dispatchKeyEvent',dict(type='keyUp',key='Escape',code='Escape',windowsVirtualKeyCode=27));await native_step()
            await call('Input.dispatchKeyEvent',dict(type='keyDown',key='Escape',code='Escape',windowsVirtualKeyCode=27))
            state=await native_step()
            if not state['active'] or not state['visible'] or state['speed']!=0:raise RuntimeError('Native Escape did not open visible pause')
            await call('Input.dispatchKeyEvent',dict(type='keyUp',key='Escape',code='Escape',windowsVirtualKeyCode=27));await native_step()
            result['nativeEscape']={'browserKeyEvents':True,'heldRepeatIgnored':True,'resumedAtOne':True,'reopenedVisibleMenu':True}
        screenshot_data=None
        screenshot=next((a for a in sys.argv[3:] if not a.startswith('--')),None)
        pixel_sha=next((a.split('=',1)[1] for a in sys.argv[3:] if a.startswith('--pixel-sha=')),None)
        if screenshot or pixel_sha:
            await asyncio.sleep(.2)
            r = await call('Page.captureScreenshot',dict(format='png'))
            screenshot_data=base64.b64decode(r['data'])
            if pixel_sha:
                from PIL import Image
                pixels=Image.open(io.BytesIO(screenshot_data)).convert('RGB')
                actual=hashlib.sha256(pixels.tobytes()).hexdigest()
                if actual!=pixel_sha:raise RuntimeError('Native gameplay pixel comparison failed: '+actual)
                result['pixelComparison']={'matchesPreviousPreview':True,'sha256':actual,'size':list(pixels.size)}
            if not screenshot:screenshot_data=None
        print('RESULT', json.dumps(result)[:3500]); print('CONSOLE ERRORS',len(errors))
        if '--discovery-relaunch-check' in sys.argv or '--fusion-relaunch-check' in sys.argv or '--fresh-start-relaunch-check' in sys.argv:
            await ws.send(json.dumps(dict(id=count+1,method='Browser.close')))
            await asyncio.sleep(.1)
        return dict(result=result,progress=progress,consoleErrors=errors),screenshot,screenshot_data
async def verify_fusion_relaunch(expected):
    target=None
    for _ in range(100):
        try:target=next(t for t in json.load(urllib.request.urlopen(f'http://127.0.0.1:{port}/json',timeout=1)) if t['type']=='page');break
        except Exception:await asyncio.sleep(.1)
    if not target:raise RuntimeError('Relaunched Fusion browser endpoint unavailable')
    async with websockets.connect(target['webSocketDebuggerUrl'],max_size=40000000) as ws:
        counter=0
        async def evaluate(code):
            nonlocal counter
            counter+=1;await ws.send(json.dumps(dict(id=counter,method='Runtime.evaluate',params=dict(expression=code,returnByValue=True,awaitPromise=True))))
            while True:
                r=json.loads(await ws.recv())
                if r.get('id')==counter:
                    if 'error' in r or 'exceptionDetails' in r.get('result',{}):raise RuntimeError(str(r))
                    return r.get('result',{}).get('result',{}).get('value')
        for _ in range(300):
            if await evaluate('!!(window.testGame&&testGame.getSceneStack().getCurrentScene()?.__fusion&&testGame.__fusionArchive?.persistent)'):break
            await asyncio.sleep(.1)
        await evaluate('globalThis.FUSION_PERSISTENCE_EXPECTATION='+json.dumps(expected))
        return await evaluate((ROOT/'tools/fusion-persistence-qa.js').read_text(encoding='utf-8'))
async def verify_discovery_relaunch():
    target=None
    for _ in range(100):
        try:target=next(t for t in json.load(urllib.request.urlopen(f'http://127.0.0.1:{port}/json',timeout=1)) if t['type']=='page');break
        except Exception:await asyncio.sleep(.1)
    if not target:raise RuntimeError('Relaunched browser endpoint unavailable')
    async with websockets.connect(target['webSocketDebuggerUrl'],max_size=40000000) as ws:
        counter=0
        async def evaluate(code):
            nonlocal counter
            counter+=1;await ws.send(json.dumps(dict(id=counter,method='Runtime.evaluate',params=dict(expression=code,returnByValue=True,awaitPromise=True))))
            while True:
                r=json.loads(await ws.recv())
                if r.get('id')==counter:
                    if 'exceptionDetails' in r.get('result',{}):raise RuntimeError(str(r))
                    return r.get('result',{}).get('result',{}).get('value')
        for _ in range(300):
            if await evaluate('!!(window.testGame&&testGame.getSceneStack().getCurrentScene()?.__monsterDiscovery?.ready)'):break
            await asyncio.sleep(.1)
        return await evaluate("""(()=>{const g=testGame,s=g.getSceneStack().getCurrentScene(),d=s.__monsterDiscovery,v=s.getVariables();g.pause(true);const before={found:[...d.found],queue:d.queue.length,active:d.active,scope:d.scope,legacy:localStorage.getItem('celestialVoidMonsterDiscovery.v1'),unrelated:localStorage.getItem('celestialVoidBetaUnrelatedCheck'),audio:{...s.__audio.settings}};v.get('Wave').setNumber(1);v.get('WaveActive').setBoolean(true);v.get('WaveMode').setString('Manual');const w=s.__waveManager;w.queue=['Basic'];w.index=0;w.elapsed=v.get('SpawnInterval').getAsNumber();v.get('EnemiesToSpawn').setNumber(1);s.renderAndStep(16.667);return{before,encounterAgain:d.has('Basic')&&d.stats.shown===1&&d.stats.unlocks===1};})()""")
async def verify_fresh_start_relaunch(expected):
    target=None
    for _ in range(100):
        try:target=next(t for t in json.load(urllib.request.urlopen(f'http://127.0.0.1:{port}/json',timeout=1)) if t['type']=='page');break
        except Exception:await asyncio.sleep(.1)
    if not target:raise RuntimeError('Fresh Start relaunch endpoint unavailable')
    async with websockets.connect(target['webSocketDebuggerUrl'],max_size=40000000) as ws:
        counter=0
        async def evaluate(code):
            nonlocal counter
            counter+=1;await ws.send(json.dumps(dict(id=counter,method='Runtime.evaluate',params=dict(expression=code,returnByValue=True,awaitPromise=True))))
            while True:
                r=json.loads(await ws.recv())
                if r.get('method')=='Runtime.exceptionThrown':raise RuntimeError(str(r))
                if r.get('id')==counter:
                    if 'error' in r or 'exceptionDetails' in r.get('result',{}):raise RuntimeError(str(r))
                    return r.get('result',{}).get('result',{}).get('value')
        await ws.send(json.dumps(dict(id=0,method='Runtime.enable')))
        for _ in range(300):
            if await evaluate('!!(window.testGame&&testGame.getSceneStack().getCurrentScene()?.__mainMenu)'):break
            await asyncio.sleep(.1)
        await evaluate('globalThis.FRESH_START_EXPECTATION='+json.dumps(expected))
        return await evaluate((ROOT/'tools/fresh-start-relaunch-qa.js').read_text(encoding='utf-8'))

try:
    report,screenshot,screenshot_data=asyncio.run(main())
    if '--discovery-relaunch-check' in sys.argv:
        proc.wait(timeout=15)
        proc=start_browser()
        relaunched=asyncio.run(verify_discovery_relaunch());before=relaunched['before']
        if before['found'] or before['queue'] or before['active'] or before['legacy'] is not None or before['scope']!='session' or before['unrelated']!='preserve' or before['audio']!=report['result']['sessionAudioSettings'] or not relaunched['encounterAgain']:raise RuntimeError('Discovery fresh-session/audio-preference relaunch check failed: '+str(relaunched))
        report['result']['applicationRelaunch']=relaunched
        print('APPLICATION RELAUNCH PASS: discovery reset; encounter announces again; audio/unrelated storage preserved')
    if '--fusion-relaunch-check' in sys.argv:
        proc.wait(timeout=15)
        proc=start_browser()
        report['result']['applicationRelaunch']=asyncio.run(verify_fusion_relaunch(report['result']))
        print('FUSION APPLICATION RELAUNCH PASS: unlock/recipe restored; no duplicate notification; other storage preserved')
    if '--fresh-start-relaunch-check' in sys.argv:
        proc.wait(timeout=15)
        proc=start_browser()
        report['result']['applicationRelaunch']=asyncio.run(verify_fresh_start_relaunch(report['result']))
        print('FRESH START APPLICATION RELAUNCH PASS: first tutorial, empty progression, preferences preserved')
finally:
    # Stop this uniquely profiled browser and its descendants before deleting cache.
    if proc.poll() is None:
        subprocess.run(['taskkill','/PID',str(proc.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    proc.wait(timeout=10)
    # Edge can hand the session to a detached browser process that the launcher's tree kill misses; sweep every
    # process still using this run's unique profile so suites never leave hidden browsers behind.
    subprocess.run(['powershell','-NoProfile','-Command',"Get-CimInstance Win32_Process -Filter \"Name='msedge.exe' OR Name='chrome.exe'\" | Where-Object { $_.CommandLine -like '*"+Path(profile.name).name+"*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try: profile.cleanup()
    except OSError: pass # A delayed Chromium child may still hold a cache file.
# Flush evidence after native Chrome releases memory/cache pressure on the drive.
Path(sys.argv[2]).write_text(json.dumps(report,indent=2),encoding='utf-8')
if screenshot_data:Path(screenshot).write_bytes(screenshot_data)
