// THE LAST STARLIGHT, Stage 1-4 "Last Departure" (Ember Hollow spaceport, 2026-12-12): the five-minute evacuation.
// Intro and EVACUATION START; no waves (one held wave, no wave counter); the 05:00 countdown on mission time (it stops in
// pause, never resets); five one-minute spawn phases from the Chapter 1 roster only, stopping at 00:00; 12 survivors who
// board one by one up the ramp (no teleport), boarding halted while monsters threaten the landing zone; the departure
// (ramp closes, engines, thrusters, lift-off); completion only after timer 0 + everyone aboard + departure; the result.
// The QA plays it for real without towers: it removes monsters near the landing zone like a defence would (except in a
// window where it lets them through to test the halt), so Lives, Gold and pathing stay the native ones.
//   python -B tools/balance-browser.py tools/stage-1-4-evacuation-qa.js validation/stage-1-4-evacuation.json --levels --story
//   ... --mode=id        the same run in Bahasa Indonesia
//   ... --mode=fail      Lives run out mid-evacuation: MISSION FAILED, the countdown stops
//   ... --mode=shot-board | shot-halt | shot-depart
(async()=>{
 const G=testGame,I=G.getInputManager(),checks=[],info={},wait=ms=>new Promise(r=>setTimeout(r,ms)),mode=globalThis.BALANCE_MODE||'full';let S=G.getSceneStack().getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' | '+JSON.stringify(info).slice(-1800));checks.push(m);},step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){G.getSceneStack().step(ms);I.onFrameEnded();}};
 const move=(x,y,layer='CampaignUI')=>{I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step();};
 const click=(x,y,layer='CampaignUI')=>{move(x,y,layer);I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step();};
 const button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2),key=code=>{I.onKeyPressed(code);step();I.onKeyReleased(code);step(2);};
 const enter=async name=>{const previous=S;for(let i=0;i<300;i++){step();const c=G.getSceneStack().getCurrentScene();if(c&&c!==previous&&c.getName()===name)break;await wait(5);}S=G.getSceneStack().getCurrentScene();step(4);ok(S!==previous&&S?.getName()===name,'native transition reaches '+name);};
 const shot=name=>mode==='shot-'+name,shown=t=>t._text;
 step(4);const C=G.__campaign,L=G.__i18n;
 if(mode==='id')ok(L.set('id')&&L.lang==='id','Bahasa Indonesia selected');
 for(const id of ['1-1','1-2','1-3'])C.save.Completed[id]=true;
 ok(C.available('1-4')&&!C.save.Story['Mission1-4'],'1-4 is open after 1-3 and its story is sealed');
 // ------------------------------------------------------------------ 1. intro
 const U=S.__levelsUI;U.chooseChapter(1);U.chooseLevel('1-4');step(2);button(U.launch);await enter('Game Scene');
 let R=S.__campaignRun,V=S.getVariables(),M=S.__missionStory;step(30);await wait(300);step(2);const O=S.__outpost,Lv=O.L;
 ok(M.phase==='intro'&&M.title.text==='LAST DEPARTURE'&&M.def.Lines.length===7,'first launch plays the 7-line intro titled LAST DEPARTURE');
 if(mode==='id')ok(shown(M.title)==='KEBERANGKATAN TERAKHIR','the intro is drawn in Bahasa Indonesia');
 ok(R.level.Name==='Last Departure'&&R.level.Survival&&R.level.Waves.length===1&&V.get('MaximumWave').getAsNumber()===1,'Last Departure is a survival level: one held wave, no wave sequence');
 ok(O.mode==='Evacuation'&&Lv.Duration===300&&Lv.Civilians===12&&Lv.Phases.length===5,'evacuation mode: 05:00, 12 survivors, five one-minute phases');
 const roster=new Set(['VoidHound','VoidSentinel','VoidGuard','VoidBrute','VoidGolem']);
 ok(Lv.Phases.every(p=>Object.keys(p.Mix).concat(p.Once||[]).every(t=>roster.has(t))),'every phase uses the existing Chapter 1 roster only');
 for(let n=0;n<80&&M.phase==='intro';n++){button(M.d.next);step(3);}
 ok(M.phase==='card'&&M.kicker.text==='EVACUATION START'&&!V.get('CampaignModal').getAsBoolean(),'EVACUATION START; control returns');
 step(240);
 // ------------------------------------------------------------------ 2. before PLAY
 const waveText=S.getObjects('WaveText');
 ok(waveText.every(o=>o.isHidden()),'the wave counter is hidden');
 info.ui0={main:O.uiMain.text,sub:O.uiSub.text,note:O.uiNote.text};
 ok(O.ui.visible&&O.uiMain.text==='05:00  -  MISSION STARTING'&&/^EVACUATED 0 \/ 12/.test(O.uiSub.text)&&O.uiNote.text==='PRESS PLAY TO BEGIN THE EVACUATION','panel: 05:00  -  MISSION STARTING, EVACUATED 0 / 12, press PLAY');
 if(mode==='id')ok(shown(O.uiMain)==='05:00  -  MISI DIMULAI'&&/^DIEVAKUASI 0 \/ 12/.test(shown(O.uiSub)),'the panel is drawn in Bahasa Indonesia');
 ok(O.civs.length===12&&O.civs.every(c=>c.state==='wait')&&O.civs.every(c=>Math.hypot(c.x-O.gather.x,c.y-O.gather.y)<80),'12 survivors wait at the gathering area');
 ok(O.ship&&O.ship.ramp===0&&O.ship.sprite.visible,'the vessel waits with its ramp closed');
 const gather=O.find(Lv.Gather),P=S.__freePlacement;ok(gather&&!gather.getVariables().get('Blocking').getAsBoolean(),'the gathering area is a ground marking (never blocks)');
 step(120);ok(O.T===0&&V.get('Wave').getAsNumber()===0,'the countdown does not run before PLAY');
 // ------------------------------------------------------------------ 3. the evacuation
 const kill=near=>{for(const e of S.getObjects('Enemy'))if(!near||Math.hypot(e.getCenterXInScene()-O.end.x,e.getCenterYInScene()-O.end.y)<near)S.__starCannon.deal(null,e,1e9);step();for(const e of S.getObjects('Enemy').slice())if(e.getBehavior('Health').IsDead()&&e.getVariables().get('RewardPaid').getAsBoolean())e.deleteFromScene();for(const n of ['NovaWispDeathVisual','HoundDeathVisual'])for(const e of S.getObjects(n).slice())e.deleteFromScene();};
 R.pendingWave=true;step(3);
 ok(V.get('Wave').getAsNumber()===1&&O.started&&O.state==='EVACUATION ACTIVE','PLAY starts the evacuation (EVACUATION ACTIVE)');
 const types=new Map(),spawnT=[],seen=new Map(),jumps=[],boardGaps=[],states=new Set([O.state]),mainSeen=new Set();let lastT=0,timerBack=false,lastAboard=0,lastBoardT=null,haltSeen=false,haltBoardFrozen=true,rampOpen=false,pauseOk=null,doubleBoard=false,maxWave=1,wasEnemies=0,afterZero=0,departSeen=new Set(),lives0=V.get('Lives').getAsNumber();
 const enemyIds=new WeakSet();
 const Wm=S.__waveManager;let idxAtZero=null;   // spawns are read from the native wave queue (GDevelop recycles Enemy objects)
 const watch=()=>{if(O.T>=Lv.Duration&&idxAtZero==null)idxAtZero=Wm.index;
  if(O.T<lastT)timerBack=true;lastT=O.T;states.add(O.state);mainSeen.add(O.uiMain.text.replace(/^\d\d:\d\d/,'mm:ss'));maxWave=Math.max(maxWave,V.get('Wave').getAsNumber());
  if(O.ship.ramp>.99)rampOpen=true;
  for(const c of O.civs){const s=seen.get(c);if(s&&c.state!=='aboard'&&c.state!=='boarding'){const d=Math.hypot(c.x-s.x,c.y-s.y);if(d>12)jumps.push({id:c.id,d:+d.toFixed(1),st:c.state});}seen.set(c,{x:c.x,y:c.y});}
  if(O.aboard>lastAboard){if(O.aboard-lastAboard>1)doubleBoard=true;if(lastBoardT!=null)boardGaps.push(+(O.T-lastBoardT).toFixed(1));lastBoardT=O.T;lastAboard=O.aboard;}
  if(O.halted){haltSeen=true;haltFrames++;if(prevHalt&&O.boardClock>prevClock)haltBoardFrozen=false;if(O.civs.some(c=>c.state==='toRamp'&&!c.__seenHalt&&(c.__seenHalt=true)&&c.__startedInHalt))haltBoardFrozen=false;}prevHalt=O.halted;prevClock=O.boardClock;
  if(O.departAge>=0)departSeen.add(O.ship.ramp<.05?'rampClosed':'closing'),O.ship.thrust>0&&departSeen.add('thrust'),O.ship.lift>0&&departSeen.add('lift'),O.ship.power>1&&departSeen.add('maxPower');};
 let frames=0,haltT=null,clockAtHalt=null,prevHalt=false,prevClock=0,haltFrames=0;
 for(;frames<60*30*20&&!O.departed&&!R.finished&&V.get('Lives').getAsNumber()>0;frames++){
  step(1,33.3);watch();
  if(mode==='fail'&&O.T>40){V.get('Lives').setNumber(1);for(let n=0;n<4000&&V.get('Lives').getAsNumber()>0;n++){step(1,33.3);watch();}break;}
  const letThrough=O.T>95&&O.T<135&&!haltT;   // let the monsters reach the landing zone once, to test the halt
  if(!letThrough&&frames%8===7)kill(520);if(frames%600===599&&!letThrough)kill();
  if(O.halted&&haltT==null){haltT=O.T;for(let n=0;n<45;n++){step(1,33.3);watch();}if(shot('halt'))return{checks,mode,info};kill();}
  // pause: the countdown stops and never resets
  if(pauseOk==null&&O.T>70){const t0=O.T;key(27);const pa=S.__pauseUI.active;step(120,33.3);const t1=O.T;key(27);step(2);pauseOk={pa,t0:+t0.toFixed(2),t1:+t1.toFixed(2),resumed:!S.__pauseUI.active};}
  if(shot('board')&&O.civs.some(c=>c.state==='up'))return{checks,mode,info};
  if(shot('depart')&&O.ship.lift>30)return{checks,mode,info};}
 for(const t of Wm.queue.slice(0,Wm.index))types.set(t,(types.get(t)||0)+1);afterZero=idxAtZero==null?0:Wm.index-idxAtZero;
 info.run={spawned:Wm.index,T:+O.T.toFixed(1),frames,state:O.state,aboard:O.aboard,types:Object.fromEntries(types),spawns:spawnT.length,afterZero,boardGaps,jumps:jumps.slice(0,4),halts:O.stats.halts,haltT,pauseOk,maxWave,states:[...states],depart:[...departSeen],lives:V.get('Lives').getAsNumber(),phaseSpawns:O.stats.phaseSpawns};
 if(mode==='fail'){
  for(let n=0;n<200;n++)step(1,33.3);
  ok(V.get('Lives').getAsNumber()<=0&&O.state==='MISSION FAILED'&&!O.departed,'Lives run out: MISSION FAILED, the vessel does not leave');
  const t=O.T;for(let n=0;n<300;n++)step(1,33.3);ok(O.T===t&&!C.save.Completed['1-4'],'the countdown stops when the mission ends and nothing is saved as cleared');
  ok(/MISSION FAILED/.test(O.uiMain.text)||!O.ui.visible,'the panel reports the failure');
  return{checks,mode,info};}
 ok(pauseOk&&pauseOk.pa&&pauseOk.t0===pauseOk.t1&&pauseOk.resumed,'pause freezes the countdown ('+pauseOk?.t0+' s before and after 4 s of pause) and it continues afterwards');
 ok(!timerBack,'the countdown never goes back or resets');
 ok(maxWave===1&&waveText.every(o=>o.isHidden()),'no wave counter and no second wave during the evacuation');
 ok([...types.keys()].every(t=>roster.has(t))&&types.size>=4&&(types.get('VoidGolem')||0)===1,'timed spawns use the Chapter 1 roster ('+[...types].map(([k,v])=>k+' '+v).join(', ')+'); one Golem in the final minute');
 ok(O.stats.phaseSpawns.every(n=>n>=15)&&O.stats.phaseSpawns[4]>O.stats.phaseSpawns[0],'all five phases spawn, pressure rising ('+O.stats.phaseSpawns.join(' / ')+')');
 ok(afterZero===0,'spawning stops at 00:00');
 info.run.haltFrames=haltFrames;ok(haltSeen&&haltFrames>3&&O.stats.halts>=1&&haltBoardFrozen&&O.saidHalt,'boarding halts while monsters threaten the landing zone (the boarding clock stops)');
 ok(rampOpen,'the ramp opens for boarding');
 ok(!doubleBoard&&boardGaps.length===11&&boardGaps.filter(g=>g>=2.5).length===11,'survivors board one at a time (11 gaps, every one >= 2.5 s: '+boardGaps.join(', ')+')');
 ok(!jumps.length,'survivors walk to the ramp and up it (no teleport)');
 ok(O.stats.boarded.length===12&&O.civs.every(c=>c.state==='aboard'),'EVACUATED 12 / 12');
 ok(['mm:ss  -  EVACUATION IN PROGRESS','mm:ss  -  FINAL EVACUATION'].every(s=>mainSeen.has(s)),'the panel shows the countdown with the state');
 ok(['rampClosed','thrust','lift','maxPower'].every(s=>departSeen.has(s))&&O.departed,'departure: the ramp closes, engines at full power, thrusters ignite, the vessel lifts off');
 ok(O.ship.alpha<.05,'the vessel disappears into the sky');
 // completion only after the departure
 for(let n=0;n<600&&!R.finished;n++){step(1,33.3);states.add(O.state);}
 ok(['EVACUATION ACTIVE','FINAL EVACUATION','DEPARTURE SEQUENCE','MISSION COMPLETED'].every(s=>states.has(s)),'states: EVACUATION ACTIVE, FINAL EVACUATION, DEPARTURE SEQUENCE, MISSION COMPLETED');
 ok(R.finished&&C.save.Completed['1-4']&&V.get('Lives').getAsNumber()>0,'then the mission is complete (Lives '+V.get('Lives').getAsNumber()+'/'+lives0+')');
 ok(info.run.T>=300,'the mission ran its full five minutes first');
 step(2);ok(M.phase==='cinematic'&&!M.wisp,'the closing scene plays (no Nova Wisp)');
 for(let n=0;n<60*120&&M.phase==='cinematic';n++)step();
 ok(['watch','quake'].every(b=>O.stats.beats?.includes(b)),'scene beats: they watch the vessel go, the ground shakes beneath them');
 for(let n=0;n<60*60&&M.phase==='ending';n++){if(n%240===0&&M.d.next?.rect)button(M.d.next);step();}
 info.clear={phase:M.phase,big:M.big.text,small:M.small.text};
 ok(M.phase==='clear'&&M.big.text==='MISSION COMPLETE'&&M.small.text==='EMBER HOLLOW EVACUATED','MISSION COMPLETE  /  EMBER HOLLOW EVACUATED');
 for(let n=0;n<400&&!R.result.visible;n++)step();ok(R.result.visible,'the normal result follows');
 ok(C.save.Story['Mission1-4']&&C.save.Story['story_emberfall_01_04'],'the 1-4 story and "Last Departure" are recorded');
 if(mode==='id'){const miss=L.report().missing;ok(!miss.some(m=>m.kind!=='text'),'every keyed text has an Indonesian translation');}
 return{checks,mode,info};
})()
