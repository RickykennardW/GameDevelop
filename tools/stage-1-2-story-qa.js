// THE LAST STARLIGHT, Stage 1-2 "The Whispering Ruins": map (route, landmarks, building room, enemy movement), story
// (intro + scanner, shield, comms, the observatory device finale, ending, records) and replays. Run with --levels --story:
// PrologueDone is seeded and every story record starts sealed; 1-1 is marked complete here so 1-2 is open.
// Fast-clear fixture hits only shorten combat; they never change waves, Gold, Lives or prices.
//   python -B tools/balance-browser.py tools/stage-1-2-story-qa.js validation/stage-1-2-story.json --levels --story
//   ... --mode=id                      the same run in Bahasa Indonesia
//   ... --mode=shot-intro | shot-field | shot-recording | shot-map | shot-clear   stop there (screenshot)
(async()=>{
 const G=testGame,I=G.getInputManager(),checks=[],info={},wait=ms=>new Promise(r=>setTimeout(r,ms)),mode=globalThis.BALANCE_MODE||'full';let S=G.getSceneStack().getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' | '+JSON.stringify(info).slice(0,700));checks.push(m);},step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){G.getSceneStack().step(ms);I.onFrameEnded();}};
 const move=(x,y,layer='CampaignUI')=>{I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step();};
 const click=(x,y,layer='CampaignUI')=>{move(x,y,layer);I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step();};
 const button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 const enter=async name=>{const previous=S;for(let i=0;i<300;i++){step();const c=G.getSceneStack().getCurrentScene();if(c&&c!==previous&&c.getName()===name)break;await wait(5);}S=G.getSceneStack().getCurrentScene();step(4);ok(S!==previous&&S?.getName()===name,'native transition reaches '+name);};
 const shot=name=>mode==='shot-'+name,shown=t=>t._text;
 step(4);const C=G.__campaign,L=G.__i18n,story=C.config.Story;
 if(mode==='id')ok(L.set('id')&&L.lang==='id','Bahasa Indonesia selected');
 C.save.Completed['1-1']=true;   // fixture: Stage 1-1 cleared, so 1-2 is open (Story records stay sealed)
 const saveStory0=JSON.stringify(C.save.Story);
 ok(!C.save.Story['Mission1-2']&&!C.save.Story['story_emberfall_01_02']&&C.available('1-2'),'1-2 is open and its story is still sealed');
 // ------------------------------------------------------------------ 1. intro: 11 lines, the scanner ping, the 2 shield lines
 const U=S.__levelsUI;U.chooseChapter(1);U.chooseLevel('1-2');step(2);button(U.launch);await enter('Game Scene');
 let R=S.__campaignRun,V=S.getVariables(),M=S.__missionStory;step(30);await wait(300);step(2);
 const def=M.def;
 ok(M.phase==='intro'&&M.title.text==='THE WHISPERING RUINS'&&def.Lines.length===11&&M.d.root.visible,'first launch plays the 11-line intro titled THE WHISPERING RUINS');
 if(mode==='id')ok(shown(M.title)==='RERUNTUHAN YANG BERBISIK'&&M.d.full().startsWith('Suara itu'),'the intro is drawn in Bahasa Indonesia');
 ok(V.get('CampaignModal').getAsBoolean()&&V.get('Wave').getAsNumber()===0,'the intro is modal and no wave starts under it');
 ok(R.level.Name==='The Whispering Ruins'&&S.__chapterMap.config.Name==='The Whispering Ruins','mission and map are The Whispering Ruins');
 if(shot('intro')){step(60);return{checks,mode};}
 let scanSeen=false,scanAt=-1;
 for(let n=0;n<80&&M.phase==='intro';n++){button(M.d.next);step(3);if(M.scan&&M.scanG&&M.scanG.geometry?.graphicsData?.length&&!scanSeen){scanSeen=true;scanAt=M.i;}}
 info.scanAt=scanAt;ok(scanSeen&&def.Lines[4].Scan&&def.Lines[5].Scan,'"Wait. Look at the signal." pings the signal source on the map (Astra\'s scanner)');
 const dev=M.devicePoint();ok(dev&&dev.size>=150,'the communication device is placed on the map (the signal source)');
 ok(M.phase==='shield'&&def.Shield.length===2,'arrival: 2 shield lines at the observatory');
 for(let n=0;n<30&&M.phase==='shield';n++){button(M.d.next);step(2);}
 ok(M.phase===''&&M.shieldOn&&!V.get('CampaignModal').getAsBoolean(),'the shield is up and control returns');
 // ------------------------------------------------------------------ 2. map: route, finish, landmarks, building room
 const cfg=S.__chapterMap.config,pts=cfg.Points,end=pts.at(-1),prev=pts.at(-2);let len=0;for(let i=1;i<pts.length;i++)len+=Math.hypot(pts[i].X-pts[i-1].X,pts[i].Y-pts[i-1].Y);
 info.route={length:Math.round(len),points:pts.length,turns:cfg.Turns};
 ok(len>4700&&len<5600&&cfg.Turns>=10&&cfg.Crossings===0,'a new winding route: '+Math.round(len)+' px, '+cfg.Turns+' turns, no crossings');
 ok(end.Y<prev.Y&&Math.abs(end.X-prev.X)<1,'the road climbs north into the observatory (Finish)');
 const deco=S.getObjects('Ground_Decoration').filter(o=>!o.isHidden()&&o.getVariables().get('Kind').getAsString()),kinds=deco.map(o=>o.getVariables().get('Kind').getAsString());
 const ruins=cfg.Decorations.filter(d=>/^(Ruins|DecorRuins)/.test(d[0])),assets=new Set(ruins.map(d=>cfg.PropAnimations[d[0]]));
 info.landmarks=ruins.length;ok(ruins.length>=20&&assets.size===ruins.length,'every ruin landmark is its own model ('+ruins.length+' distinct)');
 ok(['RuinsObservatory','RuinsCommDevice','RuinsTemple','RuinsAncientTree','RuinsArch'].every(k=>kinds.includes(k)),'the observatory, device, temple, ancient tree and archway are on the battlefield');
 ok(!cfg.RouteEnds.Base&&cfg.RouteEnds.Spawn,'no finish structure (Warden and Astra are the finish); the chapter spawn is at the start');
 const P=S.__freePlacement,blocking=o=>o.getVariables().get('Blocking').getAsBoolean(),byKind=k=>deco.find(o=>o.getVariables().get('Kind').getAsString()===k);
 ok(!blocking(byKind('DecorRuinsPlatform'))&&blocking(byKind('RuinsTemple'))&&blocking(byKind('RuinsObservatory')),'the ceremonial platform is decorative (buildable); ruins and trees block building');
 // landmark blockers never sit on the road (the build-time outline check, seen from the runtime blocker circles)
 const onRoad=deco.filter(blocking).filter(o=>{const c=P.blockedCircle(o);return P.pathOverlaps(c.x,c.y,0);}).map(o=>o.getVariables().get('Kind').getAsString());
 info.onRoad=onRoad;ok(!onRoad.length,'no landmark centre lies on the enemy road');
 let sites=0;const plat=byKind('DecorRuinsPlatform');for(let y=120;y<1040;y+=40)for(let x=120;x<1740;x+=40)if(P.validate('StarCannonTower',x,y,{cost:0}).valid)sites++;
 info.sites=sites;ok(sites>=140,'room for towers between the ruins ('+sites+' valid 40 px grid sites; 1-1 has about 265 on the same grid)');
 const pc=P.blockedCircle?{x:plat.getCenterXInScene(),y:plat.getCenterYInScene()}:null;ok(pc&&P.validate('StarCannonTower',pc.x,pc.y,{cost:0}).valid,'a tower can stand on the ceremonial platform');
 // the finish: Warden and Astra on the observatory platform beside the device, off the road, unbuildable
 ok(Math.hypot(M.hub.x-end.X,M.hub.y-end.Y)<80&&['Warden','Astra'].every(n=>!P.pathOverlaps(M.actors[n].x,M.actors[n].y,8)),'Warden and Astra stand at the Finish, off the road');
 ok(['Warden','Astra'].every(n=>!P.validate('StarCannonTower',M.actors[n].x,M.actors[n].y,{cost:0}).valid),'no tower can be placed on them');
 ok(Math.hypot(dev.x-M.hub.cx,dev.foot-M.hub.y)<120,'the communication device stands beside them');
 const bm=S.getObjects('BaseMarker')[0];ok(bm&&bm.isHidden()&&bm.getCenterXInScene()===end.X&&bm.getCenterYInScene()===end.Y,'the Finish marker is the route end (hidden)');
 if(shot('field')){step(90);return{checks,mode};}
 // ------------------------------------------------------------------ 3. a real wave without towers: enemies follow the road, leaks cost Lives, the shield shows them
 const half=cfg.Width/2,dist=(x,y)=>{let d=1e9;for(let i=1;i<pts.length;i++){const a=pts[i-1],b=pts[i],dx=b.X-a.X,dy=b.Y-a.Y,L2=dx*dx+dy*dy||1,t=Math.max(0,Math.min(1,((x-a.X)*dx+(y-a.Y)*dy)/L2));d=Math.min(d,Math.hypot(x-a.X-t*dx,y-a.Y-t*dy));}return d;};
 R.pendingWave=true;step(3);ok(V.get('Wave').getAsNumber()===1,'wave 1 starts');step(40);
 ok(M.c.visible&&M.comm?.Wave===1&&!V.get('CampaignModal').getAsBoolean(),'wave 1 comms ("the ruins are reacting to the signal") without pausing');
 const lives0=V.get('Lives').getAsNumber();let leaked=0,prevL=lives0,off=0,maxOff=0;
 for(let n=0;n<6000&&(V.get('WaveActive').getAsBoolean()||S.getObjects('Enemy').length);n++){step(1,33.3);
  for(const e of S.getObjects('Enemy')){const d=dist(e.getCenterXInScene(),e.getCenterYInScene());maxOff=Math.max(maxOff,d);if(d>half+6)off++;}
  const lv=V.get('Lives').getAsNumber();if(lv<prevL)leaked+=prevL-lv;prevL=lv;}
 step(2);info.wave1={leaked,maxOff:+maxOff.toFixed(1),shieldHits:M.stats.shieldHits,sightings:M.stats.sightings};
 ok(off===0,'every enemy stays on the road the whole way (max '+maxOff.toFixed(1)+' px from its centre line)');
 ok(leaked>0&&M.stats.shieldHits===leaked&&lives0-V.get('Lives').getAsNumber()===leaked,'each leak costs one Life and flashes the shield once ('+leaked+')');
 ok(M.stats.sightings.includes('VoidHound'),'the first Void Hound gets its comms ("movement between the trees")');
 // a tower can be bought and built at a roadside site
 const shop=S.__towerShopUI,card=shop.cards.find(c=>c.item.Type==='StarCannonTower'),cost=card.item.Cost,money0=V.get('Money').getAsNumber();
 let site=null;for(let y=250;y<1000&&!site;y+=20)for(let x=200;x<1600&&!site;x+=20)if(P.validate('StarCannonTower',x,y).valid&&dist(x,y)<110)site={x,y};
 click(card.background.getCenterXInScene(),card.background.getCenterYInScene(),card.background.getLayer());click(site.x,site.y,'');step(3);
 ok(P.towers().length===1&&V.get('Money').getAsNumber()===money0-cost,'a Star Cannon is built at a roadside site for its normal price');
 V.get('SelectedTower').setNumber(0);P.stop?.();step(2);
 // ------------------------------------------------------------------ 4. clear the stage; late comms; the observatory finale
 const clearWave=()=>{const Wm=S.__waveManager;Wm.elapsed+=10000;step();for(const e of S.getObjects('Enemy'))S.__starCannon.deal(null,e,1e9);step();for(const e of S.getObjects('Enemy').slice())if(e.getBehavior('Health').IsDead()&&e.getVariables().get('RewardPaid').getAsBoolean())e.deleteFromScene();for(const n of ['NovaWispDeathVisual','HoundDeathVisual'])for(const e of S.getObjects(n).slice())e.deleteFromScene();step(3);};
 const last=R.level.Waves.length,heard=new Set();
 for(let loop=0;loop<80&&!R.finished;loop++){if(!V.get('WaveActive').getAsBoolean())R.pendingWave=true;step(3);clearWave();
  for(let n=0;n<700&&!R.finished&&!V.get('WaveActive').getAsBoolean();n++){step();if(M.comm)heard.add(M.comm.Key);if(n>40&&!M.comm&&!M.comms.length)break;}}
 info.heard=[...heard].map(k=>k.split('.').pop());
 ok(last===12&&R.finished&&C.save.Completed['1-2'],'native victory on 1-2 (12 waves)');
 ok(['comms_07','comms_09','comms_10'].every(k=>info.heard.includes(k)),'late comms play: the gathering at the observatory, the familiar signature, the last push');
 let resultEarly=false;const states=new Set(),watch=()=>{states.add(M.state);if(R.result.visible&&!M.released)resultEarly=true;};
 step(2);watch();ok(M.phase==='cinematic'&&M.dev&&!M.wisp&&!R.result.visible,'final wave cleared: the observatory finale plays (no wisp), the result is held');
 ok(C.save.Story['Mission1-2']===true&&C.save.Story['story_emberfall_01_02']===true&&C.available('1-3'),'first clear unlocks the 1-2 story and "The Silent Observatory"; 1-3 opens');
 const A=S.__audio,beats=new Set();let simT=0,minDuck=1,astraNear=false,holo=0,mapShown=0,cutSeen=false;
 for(let n=0;n<60*80&&M.phase==='cinematic';n++){step();watch();simT+=1/60;const v=M.dev;if(v){beats.add(v.beat);holo=Math.max(holo,v.holo);mapShown=Math.max(mapShown,v.map);if(v.cut>0)cutSeen=true;}
  minDuck=Math.min(minDuck,A.storyDuck??1);const a=M.actors.Astra;if(Math.hypot(a.x-(v?.x??0),a.y-(v?.foot??0))<45)astraNear=true;
  if(shot('recording')&&v?.beat==='recording'&&v.holo>.9)return{checks,mode,info};
  if(shot('map')&&v?.map>.95)return{checks,mode,info};}
 info.finale={seconds:+simT.toFixed(1),beats:[...beats],minDuck:+minDuck.toFixed(2),holo:+holo.toFixed(2),map:+mapShown.toFixed(2)};
 ok(['power','approach','recording','cut','map'].every(b=>beats.has(b)),'finale beats: the observatory powers on, Astra approaches, the recording, the cut, the star map');
 ok(astraNear,'Astra walks to the communication device');
 ok(holo>.9&&cutSeen&&mapShown>.9,'the hologram recording plays, cuts out in static, then the star map appears');
 ok(def.Cinematic.filter(l=>l.Speaker==='Recording').every(l=>!/Astra|Warden|[A-Z][a-z]+ here/.test(l.Text))&&story.Speakers.Recording.Name==='CORRUPTED RECORDING','the recording never names its sender');
 ok(simT>=25&&simT<=50&&minDuck<.2,'the finale runs on its own in '+simT.toFixed(1)+' s and the music ducks under the recording');
 ok(M.phase==='ending'&&def.Ending.length===5&&!R.result.visible,'the 5 closing lines follow, still before the result');
 if(mode!=='id'){const rec=def.Cinematic.filter(l=>l.Speaker==='Recording').map(l=>l.Text),next=story.Scenes['Mission1-3'];ok(rec.join('|')==='...if the signal returns...|...do not let it reach...'&&def.Ending.some(l=>/transmission station in the Ashen Divide/.test(l.Text))&&/coordinates/.test(next.Lines[0].Text)&&/recording/.test(next.Lines[1].Text),'continuity: the recording matches the 1-3 recap, and the ending sends them to the Ashen Divide station where 1-3 opens');}
 for(let n=0;n<40&&M.phase==='ending';n++){watch();button(M.d.next);}step(2);
 ok(M.phase==='clear'&&M.big.text==='STAGE CLEAR'&&M.small.text==='ANCIENT OBSERVATORY SECURED'&&!M.dev,'STAGE CLEAR / ANCIENT OBSERVATORY SECURED (device effects cleaned up)');
 if(mode==='id')ok(shown(M.small)==='OBSERVATORIUM KUNO AMAN','stage clear drawn in Bahasa Indonesia');
 if(shot('clear')){step(30);return{checks,mode};}
 for(let n=0;n<400&&!R.result.visible;n++){step();watch();}
 info.states=[...states];ok(R.result.visible&&!resultEarly&&['STORY_CINEMATIC','POST_STAGE_DIALOGUE','STAGE_CLEAR_READY','STAGE_CLEAR_DISPLAYED'].every(x=>states.has(x)),'Mission Complete appears only after the last line (state order kept)');
 // ------------------------------------------------------------------ 5. replay: the scene plays again, SKIP works, nothing is written twice
 button(R.resultButtons[1]);await enter('Levels');S.__levelsUI.chooseLevel('1-2');step();button(S.__levelsUI.launch);await enter('Game Scene');
 R=S.__campaignRun;V=S.getVariables();M=S.__missionStory;step(10);const saveText=()=>JSON.stringify({c:C.save.Completed,s:C.save.Story}),before=saveText();
 ok(M.phase==='card'&&M.shieldOn&&!V.get('CampaignModal').getAsBoolean(),'replay: short title card, shield already up');
 for(let loop=0;loop<80&&!R.finished;loop++){if(!V.get('WaveActive').getAsBoolean())R.pendingWave=true;step(3);clearWave();}
 step(3);ok(M.phase==='cinematic'&&M.dev&&!R.result.visible,'replay plays the finale again before the result');
 step(30);ok(M.skip.visible,'SKIP is offered');button(M.skip);step(2);
 ok(M.phase==='clear'&&!M.dev&&M.stats.skipped,'SKIP goes to STAGE CLEAR and removes the device effects');
 for(let n=0;n<400&&!R.result.visible;n++)step();ok(R.result.visible&&M.released,'the result follows SKIP (no softlock)');
 ok(saveText()===before,'replays add no reward, completion or duplicate story record');
 // ------------------------------------------------------------------ 6. Archives
 V.get('IndexOpen').setBoolean(true);step(3);const ix=S.__unitIndex;ix.category='Story';ix.renderKey=null;step(3);
 const entry=id=>ix.entries.find(e=>e.id===id);ok(['Mission1-2','story_emberfall_01_02'].every(id=>entry(id)&&!entry(id).locked),'Archives: the 1-2 story and "The Silent Observatory" are open');
 V.get('IndexOpen').setBoolean(false);step(3);
 info.saveStoryBefore=saveStory0.length;
 if(mode==='id'){const miss=L.report().missing;ok(!miss.some(m=>m.kind!=='text'),'every keyed text has an Indonesian translation');}
 return{checks,mode,info};
})()
