// THE LAST STARLIGHT, Stage 1-3 "The Broken Frequency" (Ashen Divide): map (route, gate, landmarks, footprints, building
// room, enemy movement, asset textures), story (intro + scanner + camera focus + MISSION START, the four station events,
// the console scene, the silent ending transition, MISSION COMPLETE, records, persistence) and replays.
// Run with --levels --story: PrologueDone is seeded and every story record starts sealed; 1-1 and 1-2 are marked complete
// here so 1-3 is open. Fast-clear fixture hits only shorten combat; they never change waves, Gold, Lives or prices.
//   python -B tools/balance-browser.py tools/stage-1-3-story-qa.js validation/stage-1-3-story.json --levels --story
//   ... --mode=id                      the same run in Bahasa Indonesia
//   ... --mode=shot-intro | shot-field | shot-event2 | shot-event3 | shot-event4 | shot-console | shot-voice | shot-transition | shot-clear
(async()=>{
 const G=testGame,I=G.getInputManager(),checks=[],info={},wait=ms=>new Promise(r=>setTimeout(r,ms)),mode=globalThis.BALANCE_MODE||'full';let S=G.getSceneStack().getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' | '+JSON.stringify(info).slice(-1600));checks.push(m);},step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){G.getSceneStack().step(ms);I.onFrameEnded();}};
 const move=(x,y,layer='CampaignUI')=>{I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step();};
 const click=(x,y,layer='CampaignUI')=>{move(x,y,layer);I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step();};
 const button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 const enter=async name=>{const previous=S;for(let i=0;i<300;i++){step();const c=G.getSceneStack().getCurrentScene();if(c&&c!==previous&&c.getName()===name)break;await wait(5);}S=G.getSceneStack().getCurrentScene();step(4);ok(S!==previous&&S?.getName()===name,'native transition reaches '+name);};
 const shot=name=>mode==='shot-'+name,shown=t=>t._text;
 step(4);const C=G.__campaign,L=G.__i18n,story=C.config.Story;
 if(mode==='id')ok(L.set('id')&&L.lang==='id','Bahasa Indonesia selected');
 C.save.Completed['1-1']=true;C.save.Completed['1-2']=true;   // fixture: 1-1 and 1-2 cleared, so 1-3 is open (Story records stay sealed)
 ok(!C.save.Story['Mission1-3']&&!C.save.Story['story_emberfall_01_03']&&C.available('1-3'),'1-3 is open and its story is still sealed');
 // ------------------------------------------------------------------ 1. intro: 17 lines, scanner + glitch, camera on the station, the shield, MISSION START
 const U=S.__levelsUI;U.chooseChapter(1);U.chooseLevel('1-3');step(2);button(U.launch);await enter('Game Scene');
 let R=S.__campaignRun,V=S.getVariables(),M=S.__missionStory;step(30);await wait(300);step(2);
 const def=M.def;
 ok(M.phase==='intro'&&M.title.text==='THE BROKEN FREQUENCY'&&def.Lines.length===17&&M.d.root.visible,'first launch plays the 17-line intro titled THE BROKEN FREQUENCY');
 if(mode==='id')ok(shown(M.title)==='FREKUENSI YANG RUSAK'&&M.d.full().startsWith('Koordinat ini'),'the intro is drawn in Bahasa Indonesia');
 ok(V.get('CampaignModal').getAsBoolean()&&V.get('Wave').getAsNumber()===0,'the intro is modal and no wave starts under it');
 ok(R.level.Name==='The Broken Frequency'&&S.__chapterMap.config.Name==='The Broken Frequency'&&R.level.Waves.length===14,'mission and map are The Broken Frequency (14 waves)');
 if(shot('intro')){step(60);return{checks,mode};}
 let scanSeen=false,focusIntro=0,glitch=0;
 for(let n=0;n<120&&M.phase==='intro';n++){button(M.d.next);step(3);if(M.scan&&M.scanG?.geometry?.graphicsData?.length)scanSeen=true;focusIntro=Math.max(focusIntro,S.__cameraFocus?.k||0);glitch=Math.max(glitch,M.st?.glitch||0);}
 info.intro={scanSeen,focusIntro:+focusIntro.toFixed(2),glitch:+glitch.toFixed(2)};
 ok(scanSeen&&glitch>0,'Astra\'s scanner pings the station and glitches on "Much stronger."');
 ok(focusIntro>0,'the camera eases toward the transmission station while they look at it');
 ok(M.phase==='card'&&M.kicker.text==='MISSION START'&&M.title.text==='THE BROKEN FREQUENCY'&&M.shieldOn&&!V.get('CampaignModal').getAsBoolean(),'MISSION START  -  THE BROKEN FREQUENCY; the shield is up and control returns');
 if(mode==='id')ok(shown(M.kicker)==='MISI DIMULAI','MISSION START drawn in Bahasa Indonesia');
 step(240);ok(M.phase===''&&!S.__cameraFocus,'the banner fades and the camera is back on the full map');
 // ------------------------------------------------------------------ 2. map: route, gate, finish, landmarks, footprints, building room, textures
 const cfg=S.__chapterMap.config,pts=cfg.Points,end=pts.at(-1),prev=pts.at(-2);let len=0;for(let i=1;i<pts.length;i++)len+=Math.hypot(pts[i].X-pts[i-1].X,pts[i].Y-pts[i-1].Y);
 info.route={length:Math.round(len),points:pts.length,turns:cfg.Turns};
 ok(len>4800&&len<5600&&cfg.Turns>=12&&cfg.Crossings===0,'a new winding canyon route: '+Math.round(len)+' px, '+cfg.Turns+' turns, no crossings');
 ok(end.Y<prev.Y&&Math.abs(end.X-prev.X)<1,'the road climbs north to the Primary Relay Station (Finish)');
 const deco=S.getObjects('Ground_Decoration').filter(o=>!o.isHidden()&&o.getVariables().get('Kind').getAsString()),kindOf=o=>o.getVariables().get('Kind').getAsString(),kinds=deco.map(kindOf);
 const canyon=cfg.Decorations.filter(d=>/^(Canyon|DecorCanyon)/.test(d[0])),assets=new Set(canyon.map(d=>cfg.PropAnimations[d[0]]));
 info.landmarks=canyon.length;ok(canyon.length>=25&&assets.size===canyon.length&&[...assets].every(a=>/^C01_ENV_CANYON_/.test(a)),'every landmark is its own new canyon model ('+canyon.length+' distinct, no Stage 1-2 assets)');
 ok(['CanyonStation','CanyonConsole','CanyonDish','CanyonTower','CanyonTowerBroken','CanyonAntenna','CanyonCliff','CanyonObsidian','CanyonVent','DecorCanyonFissure'].every(k=>kinds.includes(k)),'the relay station, console, dish, transmission spires, cliffs, obsidian, vent and magma fissure are on the battlefield');
 const spawnO=deco.find(o=>kindOf(o)==='RouteSpawn');
 ok(cfg.RouteEnds.Spawn&&!cfg.RouteEnds.Base&&cfg.PropAnimations.RouteSpawn==='C01_ENV_CANYON_GATE_001_default'&&spawnO&&spawnO.getAnimationName()==='C01_ENV_CANYON_GATE_001_default','the road leaves the damaged canyon gate (Start); no finish structure (Warden and Astra are the finish)');
 const tex=o=>{const t=o.getRendererObject?.()?.texture;return !!t&&t.valid!==false&&t.width>16;};
 const badTex=deco.filter(o=>/^(Canyon|DecorCanyon|RouteSpawn)/.test(kindOf(o))&&!tex(o)).map(kindOf);info.badTex=badTex;
 ok(!badTex.length,'every new asset renders with its own texture at gameplay scale');
 const P=S.__freePlacement,blocking=o=>o.getVariables().get('Blocking').getAsBoolean(),byKind=k=>deco.find(o=>kindOf(o)===k);
 const decor=deco.filter(o=>kindOf(o).startsWith('DecorCanyon')),solid=deco.filter(o=>/^Canyon/.test(kindOf(o)));
 ok(decor.length>=8&&decor.every(o=>!blocking(o))&&solid.every(blocking),'decorative ground pieces ('+decor.length+') never block; machinery, rocks and the station ('+solid.length+') do');
 const onRoad=deco.filter(blocking).filter(o=>kindOf(o)!=='RouteSpawn').filter(o=>{const c=P.blockedCircle(o);return P.pathOverlaps(c.x,c.y,0);}).map(kindOf);
 info.onRoad=onRoad;ok(!onRoad.length,'no structure footprint lies on the enemy road');
 // decorative pieces leave no invisible blocker: a tower stands on the platform, the walkway, the plates and the debris
 const decorSpots=['DecorCanyonPlatform','DecorCanyonWalkway','DecorCanyonPlates','DecorCanyonAsh'].map(k=>{const o=byKind(k);return {k,ok:!!o&&P.validate('StarCannonTower',o.getCenterXInScene(),o.getCenterYInScene()+8,{cost:0}).valid};});
 info.decorSpots=decorSpots;ok(decorSpots.every(d=>d.ok),'towers can stand on the decorative platform, walkway, plates and ash (no invisible blockers)');
 // solid structures really block where they stand
 const solidSpots=['CanyonGenerator','CanyonDish','CanyonCrystals','CanyonCore'].map(k=>{const o=byKind(k),c=P.blockedCircle(o);return !P.validate('StarCannonTower',c.x,c.y,{cost:0}).valid;});
 ok(solidSpots.every(Boolean),'solid structures keep their footprints (no tower inside the generator, dish, crystals or power core)');
 let sites=0;for(let y=120;y<1040;y+=40)for(let x=120;x<1740;x+=40)if(P.validate('StarCannonTower',x,y,{cost:0}).valid)sites++;
 info.sites=sites;ok(sites>=140,'room for towers between the structures ('+sites+' valid 40 px grid sites; 1-1 has about 265, 1-2 about 161)');
 // the finish: Warden and Astra below the station, the console beside them, off the road, unbuildable
 const st=M.st,dev=M.devicePoint();
 ok(st&&st.ring&&st.con&&st.dishP&&st.crackP&&st.vents.length&&st.dishObj,'the station core, console, dish, crack and vent are found on the map');
 ok(Math.hypot(M.hub.x-end.X,M.hub.y-end.Y)<80&&['Warden','Astra'].every(n=>!P.pathOverlaps(M.actors[n].x,M.actors[n].y,8)),'Warden and Astra stand at the Finish, off the road');
 ok(['Warden','Astra'].every(n=>!P.validate('StarCannonTower',M.actors[n].x,M.actors[n].y,{cost:0}).valid),'no tower can be placed on them');
 ok(dev&&Math.hypot(dev.x-M.hub.cx,dev.foot-M.hub.y)<130&&st.ring.y<M.hub.y,'the console stands beside them, the station towers behind them');
 const bm=S.getObjects('BaseMarker')[0];ok(bm&&bm.isHidden()&&bm.getCenterXInScene()===end.X&&bm.getCenterYInScene()===end.Y,'the Finish marker is the route end (hidden)');
 if(shot('field')){step(90);return{checks,mode};}
 // ------------------------------------------------------------------ 3. a real wave without towers: enemies follow the road, leaks cost Lives, the shield shows them
 const half=cfg.Width/2,dist=(x,y)=>{let d=1e9;for(let i=1;i<pts.length;i++){const a=pts[i-1],b=pts[i],dx=b.X-a.X,dy=b.Y-a.Y,L2=dx*dx+dy*dy||1,t=Math.max(0,Math.min(1,((x-a.X)*dx+(y-a.Y)*dy)/L2));d=Math.min(d,Math.hypot(x-a.X-t*dx,y-a.Y-t*dy));}return d;};
 R.pendingWave=true;step(3);ok(V.get('Wave').getAsNumber()===1,'wave 1 starts');
 const lives0=V.get('Lives').getAsNumber();let leaked=0,prevL=lives0,off=0,maxOff=0,focusInWave=0;
 for(let n=0;n<7000&&(V.get('WaveActive').getAsBoolean()||S.getObjects('Enemy').length);n++){step(1,33.3);
  for(const e of S.getObjects('Enemy')){const d=dist(e.getCenterXInScene(),e.getCenterYInScene());maxOff=Math.max(maxOff,d);if(d>half+6)off++;}
  if(V.get('WaveActive').getAsBoolean()&&S.__cameraFocus)focusInWave++;
  const lv=V.get('Lives').getAsNumber();if(lv<prevL)leaked+=prevL-lv;prevL=lv;}
 step(2);info.wave1={leaked,maxOff:+maxOff.toFixed(1),shieldHits:M.stats.shieldHits};
 ok(off===0,'every enemy stays on the road the whole way (max '+maxOff.toFixed(1)+' px from its centre line)');
 ok(leaked>0&&M.stats.shieldHits===leaked&&lives0-V.get('Lives').getAsNumber()===leaked,'each leak costs one Life and flashes the shield once ('+leaked+')');
 const heard=new Map(),eventAt={},texts=new Set();let dishTurned=false,holoMax=0,consoleMax=0,powerMax=0,interfMax=0,crackMax=0,astraAtConsole=false,lastComm=null,steamSeen=0,focusOutside=0;
 const watchComms=()=>{if(M.comm&&M.comm!==lastComm){lastComm=M.comm;heard.set(M.comm.Key,(heard.get(M.comm.Key)||0)+1);if(M.comm.Event)eventAt[M.comm.Event]={wave:V.get('Wave').getAsNumber(),active:V.get('WaveActive').getAsBoolean()};}
  if(!M.comm)lastComm=null;
  if(st.dishObj&&Math.abs(st.dishObj.getAngle()-st.dishAngle)>4)dishTurned=true;holoMax=Math.max(holoMax,st.holo);consoleMax=Math.max(consoleMax,st.console);powerMax=Math.max(powerMax,st.power);interfMax=Math.max(interfMax,st.interf);crackMax=Math.max(crackMax,st.crack);
  for(const t of st.lines)texts.add(shown(t));if(st.puffs.length)steamSeen++;
  const a=M.actors.Astra;if(Math.hypot(a.x-st.con.x,a.y-st.con.foot)<60)astraAtConsole=true;
  if(V.get('WaveActive').getAsBoolean()&&S.__cameraFocus&&!M.modal())focusOutside++;};
 // a tower can be bought and built at a roadside site (after the break's comms, which the QA also watches)
 for(let n=0;n<7000&&(M.comm||M.comms.length);n++){step();watchComms();}
 const shop=S.__towerShopUI,card=shop.cards.find(c=>c.item.Type==='StarCannonTower'),cost=card.item.Cost,money0=V.get('Money').getAsNumber();
 let site=null;for(let y=280;y<1000&&!site;y+=20)for(let x=300;x<1600&&!site;x+=20)if(P.validate('StarCannonTower',x,y).valid&&dist(x,y)<110)site={x,y};
 click(card.background.getCenterXInScene(),card.background.getCenterYInScene(),card.background.getLayer());click(site.x,site.y,'');step(3);info.buy={site,towers:P.towers().length,money0,money:V.get('Money').getAsNumber(),cost,sel:V.get('SelectedTower').getAsNumber(),comm:!!M.comm,modal:M.modal(),phase:M.phase,cam:S.getLayer('').getCameraX()+','+S.getLayer('').getCameraY()+','+S.getLayer('').getCameraZoom()};
 ok(P.towers().length===1&&V.get('Money').getAsNumber()===money0-cost,'a Star Cannon is built at a roadside site for its normal price');
 V.get('SelectedTower').setNumber(0);P.stop?.();step(2);
 // ------------------------------------------------------------------ 4. the four station events (in the breaks), then clear the stage
 const clearWave=()=>{const Wm=S.__waveManager;Wm.elapsed+=10000;step();for(const e of S.getObjects('Enemy'))S.__starCannon.deal(null,e,1e9);step();for(const e of S.getObjects('Enemy').slice())if(e.getBehavior('Health').IsDead()&&e.getVariables().get('RewardPaid').getAsBoolean())e.deleteFromScene();for(const n of ['NovaWispDeathVisual','HoundDeathVisual'])for(const e of S.getObjects(n).slice())e.deleteFromScene();step(3);};
 const last=R.level.Waves.length;let shotDone=false;
 for(let loop=0;loop<120&&!R.finished;loop++){if(!V.get('WaveActive').getAsBoolean())R.pendingWave=true;step(3);clearWave();
  // the player takes the break: wait until the comms have been read before the next wave (an event never gets cut short)
  for(let n=0;n<7000&&!R.finished&&!V.get('WaveActive').getAsBoolean();n++){step();watchComms();
   if(shot('event2')&&st.turn>.9&&!shotDone){return{checks,mode,info};}
   if(shot('event3')&&st.lines.length>=3&&st.holo>.9){return{checks,mode,info};}
   if(shot('event4')&&st.power>.9){return{checks,mode,info};}
   if(n>40&&!M.comm&&!M.comms.length)break;}}
 info.events=eventAt;info.cues=M.stats.cues;info.texts=[...texts];info.repeats=[...heard].filter(([,c])=>c>1).map(([k])=>k);
 info.station={dishTurned,holoMax:+holoMax.toFixed(2),consoleMax:+consoleMax.toFixed(2),powerMax:+powerMax.toFixed(2),interfMax:+interfMax.toFixed(2),crackMax:+crackMax.toFixed(2),astraAtConsole,steamSeen,focusInWave,focusOutside,cameraFocus:M.stats.cameraFocus};
 ok(last===14&&R.finished&&C.save.Completed['1-3'],'native victory on 1-3 (14 waves)');
 ok(['dead_station','first_response','unexpected_match','draws_them_in'].every(e=>M.stats.events?.includes(e)),'all four story events play: the dead station, the first response, the unexpected match, the station draws them in');
 ok(eventAt.dead_station?.wave===1&&eventAt.first_response?.wave===6&&eventAt.unexpected_match?.wave===9&&eventAt.draws_them_in?.wave===13&&Object.values(eventAt).every(e=>!e.active),'events fire in the breaks before waves 2, 7, 10 and 14 (early, middle, 64%, before the final wave), never mid-combat');
 ok(!info.repeats.length&&heard.size===def.Comms.length,'every event line is heard exactly once ('+heard.size+' lines, no repeats)');
 ok(['focus:station','pulse','antenna','cracks','console','holo','consoleOff','stationOn','interference'].every(c=>M.stats.cues.includes(c)),'event cues: the station focus, scanner pulse, the dish turning, the glowing cracks, the console, its hologram, shutdown, the station powering up, interference');
 ok(dishTurned,'the broken dish turns by itself (the decoration rotates a few degrees)');
 ok(holoMax>.9&&consoleMax>.9&&astraAtConsole,'Astra steps up to the console; it activates and shows its hologram');
 ok(['RESONANCE SIGNATURE DETECTED','MATCH CONFIRMED','IDENTITY: UNKNOWN'].every(t=>texts.has(mode==='id'?L.tr(t):t)),'the display reads RESONANCE SIGNATURE DETECTED, MATCH CONFIRMED, IDENTITY: UNKNOWN');
 ok(powerMax>.9&&interfMax>.25,'before the final wave the whole station powers up and the interference starts');
 ok(focusInWave===0&&focusOutside===0&&M.stats.cameraFocus>0,'the camera focus only moves between waves, never during combat');
 ok(steamSeen>0,'the geothermal vent breathes steam');
 // ------------------------------------------------------------------ 5. victory: the console scene, the silent transition, MISSION COMPLETE
 let resultEarly=false;const states=new Set(),watch=()=>{states.add(M.state);if(R.result.visible&&!M.released)resultEarly=true;};
 step(2);watch();ok(M.phase==='cinematic'&&M.stc&&!M.dev&&!M.wisp&&!R.result.visible,'final wave cleared: the station scene plays, the result is held');
 ok(C.save.Story['Mission1-3']===true&&C.save.Story['story_emberfall_01_03']===true&&C.available('1-4'),'first clear unlocks the 1-3 story and "The Broken Frequency"; 1-4 opens');
 const stored=JSON.parse(localStorage.getItem(C.config.StorageKey)||'{}');
 ok(stored.Story?.['Mission1-3']===true&&stored.Story?.['story_emberfall_01_03']===true&&stored.Completed?.['1-3']===true,'the story progress is written to storage (it survives a restart)');
 const A=S.__audio,beats=new Set();let simT=0,minDuck=1,astraNear=false,voiceSeen=false,holoC=0;
 for(let n=0;n<60*200&&M.phase==='cinematic';n++){step();watch();simT+=1/60;if(M.stc)beats.add(M.stc.beat);holoC=Math.max(holoC,st.holo);
  minDuck=Math.min(minDuck,A.storyDuck??1);const a=M.actors.Astra;if(Math.hypot(a.x-st.con.x,a.y-st.con.foot)<60)astraNear=true;
  if(M.d.line?.Speaker==='Unknown')voiceSeen=true;
  if(shot('console')&&M.stc?.beat==='coord'&&st.holo>.9)return{checks,mode,info};
  if(shot('voice')&&M.stc?.beat==='voice'&&M.stc.beatAge>.6)return{checks,mode,info};}
 info.scene={seconds:+simT.toFixed(1),beats:[...beats],minDuck:+minDuck.toFixed(2),holo:+holoC.toFixed(2)};
 ok(['approach','data','relay','coord','below','voice','freeze','off','look'].every(b=>beats.has(b)),'scene beats: Astra at the console, the data, the relay, the coordinate below, the voice, the freeze, the console off, the look at the canyon floor');
 ok(astraNear&&holoC>.9&&voiceSeen,'Astra reads the console hologram; the UNKNOWN VOICE says "...closer."');
 const voice=def.Cinematic.filter(l=>l.Speaker==='Unknown');ok(voice.length===1&&voice[0].Text===(mode==='id'?'...lebih dekat.':'...closer.'),'the unknown voice has a single line: "...closer."');
 ok(simT>=60&&simT<=160&&minDuck<.2,'the scene runs on its own in '+simT.toFixed(1)+' s; the music ducks under the voice');
 info.after={phase:M.phase,state:M.state,root:M.d.root.visible,result:R.result.visible,tr:!!M.tr};
 ok(M.phase==='transition'&&M.state==='ENDING_TRANSITION'&&!M.d.root.visible&&!R.result.visible,'then the silent ending transition (no dialogue), still before the result');
 let camMax=0,camOnCrack=false,pulsed=false,powerMin=1,smallMax=0,blackMax=0;
 for(let n=0;n<60*15&&M.phase==='transition';n++){step();watch();const cf=S.__cameraFocus;if(cf){camMax=Math.max(camMax,cf.k);if(cf.k>.9&&Math.hypot(cf.x-st.crackP.x,cf.y-st.crackP.y)<2)camOnCrack=true;}
  if(M.tr?.pulsed)pulsed=true;powerMin=Math.min(powerMin,st.power);smallMax=Math.max(smallMax,st.small);
  const g=M.spot.geometry?.graphicsData||[];for(const d of g)if(d.fillStyle?.color===0&&d.fillStyle.alpha>blackMax)blackMax=d.fillStyle.alpha;
  if(shot('transition')&&M.tr?.pulsed&&M.tr.age>5.2)return{checks,mode,info};}
 info.transition={camMax:+camMax.toFixed(2),camOnCrack,pulsed,powerMin:+powerMin.toFixed(2),smallMax:+smallMax.toFixed(2),blackMax:+blackMax.toFixed(2)};
 ok(powerMin<.15&&smallMax>.6,'the station shuts down; one small light stays on beneath the platform');
 ok(camOnCrack&&pulsed,'the camera moves to the glowing crack and a pulse travels deeper underground');
 ok(blackMax>.95,'fade to black');
 ok(M.phase==='clear'&&M.big.text==='MISSION COMPLETE'&&M.small.text==='STAGE 1-3  -  THE BROKEN FREQUENCY'&&!M.stc,'MISSION COMPLETE  /  STAGE 1-3  -  THE BROKEN FREQUENCY');
 if(mode==='id')ok(shown(M.big)==='MISI SELESAI'&&shown(M.small)==='STAGE 1-3  -  FREKUENSI YANG RUSAK','mission complete drawn in Bahasa Indonesia');
 if(shot('clear')){step(30);return{checks,mode};}
 for(let n=0;n<400&&!R.result.visible;n++){step();watch();}
 info.states=[...states];ok(R.result.visible&&!resultEarly&&['STORY_CINEMATIC','ENDING_TRANSITION','STAGE_CLEAR_READY','STAGE_CLEAR_DISPLAYED'].every(x=>states.has(x)),'the normal mission result appears only after the scene and the transition (state order kept)');
 step(3);ok(!S.__cameraFocus,'the camera focus is released under the result');
 // ------------------------------------------------------------------ 6. replay: no intro, the scene plays again, SKIP works, nothing is written twice
 button(R.resultButtons[1]);await enter('Levels');S.__levelsUI.chooseLevel('1-3');step();button(S.__levelsUI.launch);await enter('Game Scene');
 R=S.__campaignRun;V=S.getVariables();M=S.__missionStory;step(10);const saveText=()=>JSON.stringify({c:C.save.Completed,s:C.save.Story}),before=saveText();
 ok(M.phase==='card'&&!M.startCard&&M.shieldOn&&!V.get('CampaignModal').getAsBoolean(),'replay: short title card instead of the intro, shield already up');
 for(let loop=0;loop<120&&!R.finished;loop++){if(!V.get('WaveActive').getAsBoolean())R.pendingWave=true;step(3);clearWave();}
 step(3);ok(M.phase==='cinematic'&&M.stc&&!R.result.visible,'replay plays the station scene again before the result');
 step(30);ok(M.skip.visible,'SKIP is offered');button(M.skip);step(2);
 ok(M.phase==='clear'&&!M.stc&&M.stats.skipped&&!S.__cameraFocus,'SKIP goes to MISSION COMPLETE and clears the scene effects');
 for(let n=0;n<400&&!R.result.visible;n++)step();ok(R.result.visible&&M.released,'the result follows SKIP (no softlock)');
 ok(saveText()===before,'replays add no reward, completion or duplicate story record');
 // ------------------------------------------------------------------ 7. Archives
 V.get('IndexOpen').setBoolean(true);step(3);const ix=S.__unitIndex;ix.category='Story';ix.renderKey=null;step(3);
 const entry=id=>ix.entries.find(e=>e.id===id);ok(['Mission1-3','story_emberfall_01_03'].every(id=>entry(id)&&!entry(id).locked),'Archives: the 1-3 story and "The Broken Frequency" are open');
 if(mode!=='id')ok(story.Scenes.story_emberfall_01_03.Lines.at(-1).Text.includes("'Closer.'"),'the archive entry ends on the one word: Closer.');
 V.get('IndexOpen').setBoolean(false);step(3);
 if(mode==='id'){const miss=L.report().missing;ok(!miss.some(m=>m.kind!=='text'),'every keyed text has an Indonesian translation');}
 return{checks,mode,info};
})()
