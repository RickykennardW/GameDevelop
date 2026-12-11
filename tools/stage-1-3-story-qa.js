// THE LAST STARLIGHT, Stage 1-3 "The Fallen Outpost" (Ember Hollow, 2026-12-12): intro, the burning settlement map
// (outpost models, footprints, building room, textures, the war-aftermath ground), the survivors (separate from combat:
// never Enemy objects, never blocking, rescued at the shield, scared by monsters), the evacuation vessel (failed launch
// attempts), victory scene (launch / fail / tremor beats), MISSION COMPLETE, records, persistence, replay.
// Run with --levels --story: PrologueDone is seeded and every story record starts sealed; 1-1 and 1-2 are marked complete
// here so 1-3 is open. The QA plays the waves for real (no towers): it removes the monsters every few seconds like a
// defence would, so the survivors have the time they would have in a normal game.
//   python -B tools/balance-browser.py tools/stage-1-3-story-qa.js validation/stage-1-3-story.json --levels --story
//   ... --mode=id                       the same run in Bahasa Indonesia
//   ... --mode=shot-intro | shot-field | shot-rescue | shot-launch
(async()=>{
 const G=testGame,I=G.getInputManager(),checks=[],info={},wait=ms=>new Promise(r=>setTimeout(r,ms)),mode=globalThis.BALANCE_MODE||'full';let S=G.getSceneStack().getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' | '+JSON.stringify(info).slice(-1800));checks.push(m);},step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){G.getSceneStack().step(ms);I.onFrameEnded();}};
 const move=(x,y,layer='CampaignUI')=>{I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step();};
 const click=(x,y,layer='CampaignUI')=>{move(x,y,layer);I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step();};
 const button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 const enter=async name=>{const previous=S;for(let i=0;i<300;i++){step();const c=G.getSceneStack().getCurrentScene();if(c&&c!==previous&&c.getName()===name)break;await wait(5);}S=G.getSceneStack().getCurrentScene();step(4);ok(S!==previous&&S?.getName()===name,'native transition reaches '+name);};
 const shot=name=>mode==='shot-'+name,shown=t=>t._text;
 step(4);const C=G.__campaign,L=G.__i18n,story=C.config.Story;
 if(mode==='id')ok(L.set('id')&&L.lang==='id','Bahasa Indonesia selected');
 C.save.Completed['1-1']=true;C.save.Completed['1-2']=true;
 ok(!C.save.Story['Mission1-3']&&!C.save.Story['story_emberfall_01_03']&&C.available('1-3'),'1-3 is open and its story is still sealed');
 // ------------------------------------------------------------------ 1. intro
 const U=S.__levelsUI;U.chooseChapter(1);U.chooseLevel('1-3');step(2);button(U.launch);await enter('Game Scene');
 let R=S.__campaignRun,V=S.getVariables(),M=S.__missionStory,O=S.__outpost;step(30);await wait(300);step(2);
 const def=M.def;O=S.__outpost;
 ok(M.phase==='intro'&&M.title.text==='THE FALLEN OUTPOST'&&def.Lines.length===8&&M.d.root.visible,'first launch plays the 8-line intro titled THE FALLEN OUTPOST');
 if(mode==='id')ok(shown(M.title)==='POS YANG RUNTUH'&&M.d.full().startsWith('Ember Hollow tepat'),'the intro is drawn in Bahasa Indonesia');
 ok(V.get('CampaignModal').getAsBoolean()&&V.get('Wave').getAsNumber()===0,'the intro is modal and no wave starts under it');
 ok(R.level.Name==='The Fallen Outpost'&&S.__chapterMap.config.Name==='The Fallen Outpost'&&R.level.Waves.length===14,'mission and map are The Fallen Outpost (14 waves, the balanced 1-3 route)');
 ok(O&&O.mode==='Rescue'&&O.ready13,'the outpost runtime runs in Rescue mode');
 if(shot('intro')){step(60);return{checks,mode};}
 for(let n=0;n<80&&M.phase==='intro';n++){button(M.d.next);step(3);}
 ok(M.phase==='card'&&M.kicker.text==='MISSION START'&&M.shieldOn&&!V.get('CampaignModal').getAsBoolean(),'MISSION START; the shield is up and control returns');
 step(240);
 // ------------------------------------------------------------------ 2. the burning settlement
 const cfg=S.__chapterMap.config,pts=cfg.Points,P=S.__freePlacement;
 const deco=S.getObjects('Ground_Decoration').filter(o=>!o.isHidden()&&o.getVariables().get('Kind').getAsString()),kindOf=o=>o.getVariables().get('Kind').getAsString(),kinds=deco.map(kindOf),byKind=k=>deco.find(o=>kindOf(o)===k);
 const outpost=cfg.Decorations.filter(d=>/^(Outpost|DecorOutpost)/.test(d[0]));info.landmarks=outpost.length;
 ok(outpost.length>=25&&outpost.every(d=>/^C01_ENV_OUTPOST_/.test(cfg.PropAnimations[d[0]])),'the settlement is built from the outpost models ('+outpost.length+' pieces)');
 ok(['OutpostHouseBurning','OutpostHouseHalf','OutpostHouseRubble','OutpostHall','OutpostRover','OutpostHauler','OutpostGenerator','OutpostComms','OutpostTreeBurning','OutpostTreeFelled','OutpostWall','OutpostShip','DecorOutpostCrater','DecorOutpostWreck'].every(k=>kinds.includes(k)),'burning and collapsed homes, the hall, wrecked vehicles, generator, comms, burning and felled trees, broken wall, craters and the evacuation vessel are on the map');
 ok(cfg.PropAnimations.RouteSpawn==='C01_ENV_OUTPOST_GATE_001_default','the road enters through the breached outpost gate');
 const tex=o=>{const t=o.getRendererObject?.()?.texture;return !!t&&t.valid!==false&&t.width>16;};
 const badTex=deco.filter(o=>/^(Outpost|DecorOutpost|RouteSpawn)/.test(kindOf(o))&&!tex(o)).map(kindOf);info.badTex=badTex;ok(!badTex.length,'every outpost model renders with its texture');
 const blocking=o=>o.getVariables().get('Blocking').getAsBoolean(),decor=deco.filter(o=>kindOf(o).startsWith('DecorOutpost')),solid=deco.filter(o=>/^Outpost/.test(kindOf(o)));
 ok(decor.length>=8&&decor.every(o=>!blocking(o))&&solid.every(blocking),'ground pieces ('+decor.length+') never block; buildings and wrecks ('+solid.length+') do');
 const onRoad=deco.filter(blocking).filter(o=>kindOf(o)!=='RouteSpawn').filter(o=>{const c=P.blockedCircle(o);return P.pathOverlaps(c.x,c.y,0);}).map(kindOf);info.onRoad=onRoad;ok(!onRoad.length,'no structure footprint lies on the enemy road');
 let sites=0;for(let y=120;y<1040;y+=40)for(let x=120;x<1740;x+=40)if(P.validate('StarCannonTower',x,y,{cost:0}).valid)sites++;
 info.sites=sites;ok(sites>=140,'room for towers between the ruins ('+sites+' valid 40 px grid sites)');
 // the war aftermath on the open ground
 const dist=(x,y)=>{let d=1e9;for(let i=1;i<pts.length;i++){const a=pts[i-1],b=pts[i],dx=b.X-a.X,dy=b.Y-a.Y,L2=dx*dx+dy*dy||1,t=Math.max(0,Math.min(1,((x-a.X)*dx+(y-a.Y)*dy)/L2));d=Math.min(d,Math.hypot(x-a.X-t*dx,y-a.Y-t*dy));}return d;};
 const fires=O.emitters.filter(e=>e.kind==='fire').length,smokes=O.emitters.filter(e=>e.kind==='smoke').length;info.fx={fires,smokes,emitters:O.emitters.length,scars:O.scars.length,groundFires:O.scars.filter(q=>q.fire).length,ash:O.ash.length};
 ok(fires>=10&&smokes>=8,'the buildings burn: '+fires+' fires and '+smokes+' smoke plumes on the models');
 ok(O.scars.length>=18&&O.scars.filter(q=>q.fire).length===10&&O.ash.length===90&&O.emitters.filter(e=>e.kind==='column').length===4,'war aftermath: '+O.scars.length+' scorch scars, 10 burning wrecks, falling ash and 4 smoke columns on the horizon');
 ok(O.scars.every(q=>dist(q.x,q.y)>=60),'no scar or ground fire lies on the road');
 const scarBuild=O.scars.filter(q=>P.validate('StarCannonTower',q.x,q.y,{cost:0}).valid).length;info.scarBuild=scarBuild;info.scarWhy=O.scars.map(q=>{const v=P.validate('StarCannonTower',q.x,q.y,{cost:0});return v.valid?'ok':(v.reason||JSON.stringify(v).slice(0,60))+'@'+Math.round(q.x)+','+Math.round(q.y);});
 ok(scarBuild>=5&&info.scarWhy.every(w=>w==='ok'||/^(path|obstacle|rocky-edge)@/.test(w))&&O.ground.zIndex<100,'scars never block: towers stand on '+scarBuild+'/'+O.scars.length+' of them; the others are refused only for the map\'s own reasons (road, a building, the island edge); towers draw over them');
 // the vessel
 const ship=O.ship,shipO=byKind('OutpostShip');ok(ship&&shipO.getOpacity()===0&&blocking(shipO)&&ship.sprite.visible&&ship.sprite.texture.width>16&&ship.frames.every(t=>t.width>16),'the evacuation vessel is drawn (idle and 6 ramp frames), its map piece keeps the footprint');
 ok(Math.hypot(M.hub.x-pts.at(-1).X,M.hub.y-pts.at(-1).Y)<90,'Warden and Astra stand at the end of the road, before the vessel');
 ok(!O.civs.length,'no survivor appears before the first wave');
 info.ship={anim:shipO.getAnimationName(),ow:shipO.getWidth(),oh:shipO.getHeight(),sc:shipO.getScale?.(),aabb:shipO.getAABB(),padW:byKind('DecorOutpostPad').getWidth(),pa:cfg.PropAnimations.OutpostShip,z:ship.sprite.zIndex,parent:ship.sprite.parent===shipO.getRendererObject().parent,x:Math.round(ship.sprite.x),y:Math.round(ship.sprite.y),w:Math.round(ship.sprite.width),h:Math.round(ship.sprite.height),alpha:ship.sprite.alpha,visible:ship.sprite.visible,tex:ship.sprite.texture.width,padZ:byKind('DecorOutpostPad').getZOrder(),padRZ:byKind('DecorOutpostPad').getRendererObject().zIndex,shipZ:shipO.getZOrder(),astraZ:M.actors.Astra.zIndex,sortable:ship.sprite.parent?.sortableChildren};
 if(shot('field')){step(90);return{checks,mode,info};}
 // ------------------------------------------------------------------ 3. play the 14 waves
 const kill=(near)=>{for(const e of S.getObjects('Enemy'))if(!near||Math.hypot(e.getCenterXInScene()-M.hub.x,e.getCenterYInScene()-M.hub.y)<near)S.__starCannon.deal(null,e,1e9);step();for(const e of S.getObjects('Enemy').slice())if(e.getBehavior('Health').IsDead()&&e.getVariables().get('RewardPaid').getAsBoolean())e.deleteFromScene();for(const n of ['NovaWispDeathVisual','HoundDeathVisual'])for(const e of S.getObjects(n).slice())e.deleteFromScene();};
 const lives0=V.get('Lives').getAsNumber(),seen=new Map(),jumps=[];let scared=false,looked=new Set(),waveEndWithRunner=false,enemyIsCiv=false,blockByCiv=false,attemptMax=0,powerMax=0,frames=0;
 const watch=()=>{for(const c of O.civs){const s=seen.get(c);if(s&&c.state!=='aboard'){const d=Math.hypot(c.x-s.x,c.y-s.y);if(d>12)jumps.push({id:c.id,d:+d.toFixed(1),state:c.state});}seen.set(c,{x:c.x,y:c.y});
   if(c.state==='run'&&c.mode==='Hit')scared=true;if(c.state==='emerge')looked.add(c.face);}
  if(O.civs.length&&S.getObjects('Enemy').some(e=>O.civs.some(c=>c.sprite===e.getRendererObject?.())))enemyIsCiv=true;
  attemptMax=Math.max(attemptMax,O.stats.attempts);powerMax=Math.max(powerMax,O.ship.power);frames++;};
 for(let wave=1;wave<=14&&!R.finished;wave++){
  for(let n=0;n<2000&&(M.comm||M.comms.length)&&!V.get('WaveActive').getAsBoolean();n++){step(1,33.3);watch();}
  R.pendingWave=true;step(3);ok(V.get('Wave').getAsNumber()===wave,'wave '+wave+' starts');
  for(let n=0;n<4000;n++){step(1,33.3);watch();if(n%10===9)kill(380);if(n%1800===1799)kill();   // the defence holds near the shield; monsters share the road with the survivors
   if(n>900&&!V.get('WaveActive').getAsBoolean()&&!S.getObjects('Enemy').length)break;
   if(shot('rescue')&&O.civs.some(c=>c.state==='rescue'))return{checks,mode,info};
   if(shot('launch')&&O.attempt&&O.attempt.age>1.8)return{checks,mode,info};}
  if(!R.finished&&O.civs.some(c=>c.state==='run'))waveEndWithRunner=true;
  // a survivor on a buildable spot never blocks a tower
  for(const c of O.civs.filter(c=>c.state==='wait')){const v1=P.validate('StarCannonTower',c.x,c.y,{cost:0}).valid,x=c.x;c.x=-9999;c.sprite.x=-9999;const v2=P.validate('StarCannonTower',x,c.y,{cost:0}).valid;c.x=x;if(v1!==v2)blockByCiv=true;}}
 info.civs=O.civs.map(c=>({id:c.id,type:c.type,state:c.state}));info.rescued=O.stats.rescued;info.jumps=jumps.slice(0,5);info.attempts=O.stats.attempts;info.fails=O.stats.fails;info.scared=scared;
 ok(O.civs.length===8&&new Set(O.civs.map(c=>c.type)).size===5,'8 survivors left the burning buildings over the battle (5 different people)');
 ok(O.stats.rescued.length===8&&O.civs.every(c=>['wait','toShelter','rescue'].includes(c.state)),'all 8 reached Astra and were rescued; they wait beside the vessel');
 ok(!jumps.length,'survivors walk the whole way (no teleport: never more than 12 px in one frame)');
 ok(looked.size>=2,'survivors look around when they come out ('+[...looked].join(', ')+')');
 ok(scared,'a survivor flinches when a monster comes close');
 ok(!enemyIsCiv&&S.getObjects('Enemy').every(e=>!O.civs.some(c=>c.sprite===e.getRendererObject?.())),'survivors are never Enemy objects (never targeted, never counted)');
 ok(waveEndWithRunner,'a wave can end while a survivor is still running (they never hold or trigger wave completion)');
 ok(!blockByCiv,'a survivor never blocks tower placement');
 ok(V.get('Lives').getAsNumber()===lives0,'survivors never cost Lives (Lives '+lives0+' kept)');
 ok(O.stats.attempts>=2&&O.stats.fails>=2,'the vessel tried to launch '+O.stats.attempts+' times during the battle and failed');
 // ------------------------------------------------------------------ 4. victory scene
 ok(R.finished&&C.save.Completed['1-3'],'native victory on 1-3 (14 waves)');
 step(2);ok(M.phase==='cinematic'&&!M.wisp&&!R.result.visible,'the outpost scene plays (no Nova Wisp), the result is held');
 ok(C.save.Story['Mission1-3']===true&&C.save.Story['story_emberfall_01_03']===true&&C.available('1-4'),'first clear unlocks the 1-3 story and "The Fallen Outpost"; 1-4 opens');
 const stored=JSON.parse(localStorage.getItem(C.config.StorageKey)||'{}');ok(stored.Completed?.['1-3']===true&&stored.Story?.['story_emberfall_01_03']===true,'progress is written to storage');
 let simT=0,thrust=0,quake=0;for(let n=0;n<60*120&&M.phase==='cinematic';n++){step();simT+=1/60;thrust=Math.max(thrust,O.ship.thrust);quake=Math.max(quake,O.quake||0);}
 info.scene={t:+simT.toFixed(1),beats:O.stats.beats,thrust,quake};
 ok(['launch','fail','tremor'].every(b=>O.stats.beats?.includes(b))&&thrust>0&&quake>0,'scene beats: the engines ignite, the launch fails in sparks and smoke, the ground shakes again');
 ok(M.phase==='ending'||M.phase==='clear','then the closing lines');
 for(let n=0;n<60*60&&M.phase==='ending';n++){if(n%240===0&&M.d.next?.rect)button(M.d.next);step();}
 info.clear={phase:M.phase,big:M.big.text,small:M.small.text,line:M.d.full?.()};
 ok(M.phase==='clear'&&M.big.text==='MISSION COMPLETE'&&M.small.text==='EMBER HOLLOW SURVIVORS SECURED','MISSION COMPLETE  /  EMBER HOLLOW SURVIVORS SECURED');
 if(mode==='id')ok(shown(M.big)==='MISI SELESAI'&&shown(M.small)==='PENYINTAS EMBER HOLLOW AMAN','mission complete drawn in Bahasa Indonesia');
 for(let n=0;n<400&&!R.result.visible;n++)step();ok(R.result.visible,'the normal result follows');
 // ------------------------------------------------------------------ 5. replay: no intro, nothing written twice
 const saveText=()=>JSON.stringify({c:C.save.Completed,s:C.save.Story}),before=saveText();
 button(R.resultButtons[1]);await enter('Levels');S.__levelsUI.chooseLevel('1-3');step();button(S.__levelsUI.launch);await enter('Game Scene');
 R=S.__campaignRun;V=S.getVariables();M=S.__missionStory;step(10);
 ok(M.phase==='card'&&M.shieldOn&&!V.get('CampaignModal').getAsBoolean()&&S.__outpost?.mode==='Rescue','replay: title card instead of the intro; the outpost burns again');
 ok(saveText()===before,'a replay adds no completion or duplicate story record');
 V.get('IndexOpen').setBoolean(true);step(3);const ix=S.__unitIndex;ix.category='Story';ix.renderKey=null;step(3);
 ok(['Mission1-3','story_emberfall_01_03'].every(id=>ix.entries.find(e=>e.id===id&&!e.locked)),'Archives: the 1-3 story and "The Fallen Outpost" are open');
 V.get('IndexOpen').setBoolean(false);step(3);
 if(mode==='id'){const miss=L.report().missing;ok(!miss.some(m=>m.kind!=='text'),'every keyed text has an Indonesian translation');}
 return{checks,mode,info};
})()
