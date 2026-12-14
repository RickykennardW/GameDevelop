// IN-GAME CONTROLS (2026-12-15): Settings gear and pause menu, damage-number preference, Restart Level, and the independent
// Play / Next Wave, Speed and Auto buttons with overlapping waves. Everything is clicked on the real buttons.
//   python -B tools/balance-browser.py tools/wave-controls-qa.js validation/wave-controls.json --levels
//   ... --mode=special  1-4 evacuation and the boss levels     ... --mode=stress  overlapping waves at 4x
//   ... --mode=shots | shots-id   pictures of the HUD and the menus
(async()=>{
 const G=testGame,I=G.getInputManager(),checks=[],info={},shots={},mode=globalThis.BALANCE_MODE||'controls',wait=ms=>new Promise(r=>setTimeout(r,ms));let S=G.getSceneStack().getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' | '+JSON.stringify(info).slice(-900));checks.push(m);},step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){G.getSceneStack().step(ms);I.onFrameEnded();}};
 const move=(x,y,layer='CampaignUI')=>{I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step();};
 const click=(x,y,layer='CampaignUI')=>{move(x,y,layer);I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step();},button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 const key=code=>{I.onKeyPressed(code);step();I.onKeyReleased(code);step(2);};
 const enter=async name=>{const old=S;for(let i=0;i<600;i++){step();const c=G.getSceneStack().getCurrentScene();if(c&&c!==old&&c.getName()===name)break;await wait(5);}S=G.getSceneStack().getCurrentScene();step(4);ok(S!==old&&S.getName()===name,'scene '+name);};
 const V=()=>S.getVariables(),num=n=>V().get(n).getAsNumber(),yes=n=>V().get(n).getAsBoolean(),W=()=>S.__waveManager,K=()=>S.__waveControl,E=()=>S.getObjects('Enemy'),T=()=>S.getTimeManager().getTimeScale();
 const rectOf=id=>id==='Play'||id==='Index'?(o=>[o.getX(),o.getY(),o.getWidth(),o.getHeight()])(S.getObjects(id==='Play'?'ShopPlayButton':'ShopIndexButton')[0]):S.__towerShopUI.options.find(o=>o.id===id).rect;
 const press=id=>{const r=rectOf(id);click(r[0]+r[2]/2,r[1]+r[3]/2,'UI');};
 const menu=id=>{step();const b=S.__pauseUI.buttons.find(b=>b.id===id);ok(!!b.rect,'pause menu shows '+id);click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2,'GameOverUI');step();};
 const gear=()=>{const r=S.__audio.geometry().settings;click(r.x+r.w/2,r.y+r.h/2,'AudioUI');};
 // Creatures play a short death before they leave the field.
 const kill=(filter=()=>true,after=2)=>{for(const e of E().slice())if(filter(e))for(let i=0;i<4&&!e.getBehavior('Health').IsDead();i++)S.__starCannon.deal(null,e,1e9);step(after);};
 const cool=()=>step(70),label=o=>o.getString(),count=w=>Object.values(S.__campaignRun.level.Waves[w-1].Enemies).reduce((x,y)=>x+y,0);
 const clear=(ms=16.667)=>{for(let i=0;i<9000&&yes('WaveActive')&&!yes('GameOver');i++){step(1,ms);if(i%40===0)kill();}};
 step(4);const C=G.__campaign,L=G.__i18n;C.save.PrologueDone=true;C.revealSecret?.();C.introShown=new Set(C.config.Levels.map(l=>l.Id));
 const skip=async()=>{for(let i=0;i<220&&S.__missionStory?.modal?.();i++){const M=S.__missionStory;if(M.d.root.visible&&M.d.next.rect)button(M.d.next);else if(M.skip?.visible&&M.skip.rect)button(M.skip);step(4,33);if(i%20===0)await wait(5);}step(5);};
 const ready=async()=>{for(let i=0;i<120&&!S.__campaignRun.canStart(1);i++){await skip();step(6,33);}};
 // 1-4: the crew intro hands over to the evacuation by itself (outpost-story-sequence.js).
 const evac=async()=>{for(let i=0;i<120&&!num('Wave');i++){await skip();step(3);}};
 const launch=async id=>{const lv=C.known.get(id);C.save.Completed=Object.fromEntries(C.config.Levels.filter(l=>l.Index<lv.Index).map(l=>[l.Id,true]));C.persist();const U=S.__levelsUI;U.chooseChapter(lv.Chapter);U.chooseLevel(id);step(3);button(U.launch);await enter('Game Scene');await wait(500);step(20);await skip();};
 const home=async()=>{if(!S.__pauseUI.active)key(27);menu('chapters');menu('return');await enter('Levels');};
 const shot=name=>{G.getRenderer().getPIXIRenderer().render(S.getRenderer().getPIXIContainer());const c=G.getRenderer().getCanvas(),o=document.createElement('canvas');o.width=1600;o.height=Math.round(1600*c.height/c.width);o.getContext('2d').drawImage(c,0,0,o.width,o.height);shots[name]=o.toDataURL('image/jpeg',.9);};
 const put=(type,n)=>{const P=S.__freePlacement,out=[];for(let y=200;y<960&&out.length<n;y+=36)for(let x=200;x<1700&&out.length<n;x+=36)if(P.validate(type,x,y,{cost:0,ignoreGold:true}).valid){const t=S.createObject(type);t.setLayer('');if(P.place)P.place(t,x,y);else t.setPosition(x-(P.center(t)[0]-t.getX()),y-(P.center(t)[1]-t.getY()));out.push(t);step();}return out;};
 const snapshot=()=>JSON.stringify({gold:num('Money'),lives:num('Lives'),wave:num('Wave'),reward:num('LastRewardedWave'),active:yes('WaveActive'),left:num('EnemiesToSpawn'),max:num('MaximumWave'),enemies:E().length,towers:S.__freePlacement.towers().length,auto:K().auto,speed:K().speed,scale:T(),earlier:W().earlier.length,tiers:[...(S.__refinery?.sites.values()||[])].map(s=>s.tier)});
 const toSpeed=n=>{for(let i=0;i<3&&K().speed!==n;i++)press('Speed');};

 if(mode==='controls'){
  await launch('2-1');const fresh=snapshot(),level=S.__campaignRun.level;info.fresh=fresh;
  // ---- settings gear, ESC, tooltips
  const a=S.__audio,sp=a.geometry().button,st=a.geometry().settings,p=S.__pauseUI;ok(st.w===sp.w&&st.h===sp.h&&st.y===sp.y&&st.x>sp.x+sp.w&&st.x-sp.x-sp.w<12*a.geometry().scale,'the gear sits right beside the Audio button, same size');
  move(st.x+st.w/2,st.y+st.h/2,'AudioUI');step(40);ok(S.__gameplayUI.tip.visible&&S.__gameplayUI.tip.text==='Pause and open gameplay settings.','gear tooltip');
  for(const [id,text]of [['Index','Open the Archive.'],['Play','Start the next wave.'],['Speed','Change game speed: 1x, 2x or 4x.'],['Auto','Automatically start the next wave when combat ends.']]){const r=rectOf(id);move(r[0]+r[2]/2,r[1]+r[3]/2,'UI');step(40);ok(S.__gameplayUI.tip.visible&&S.__gameplayUI.tip.text===text,id+' tooltip');}
  gear();ok(p.active&&p.root.visible&&T()===0,'the gear pauses and opens the menu');menu('resume');step(3);ok(!p.active&&T()===1,'CONTINUE resumes');
  key(27);ok(p.active&&p.title.text==='GAME PAUSED','ESC opens the same menu');ok(['damage','resume','restart','chapters'].every(id=>p.buttons.find(b=>b.id===id).rect),'damage numbers, continue, restart, return');key(27);ok(!p.active,'ESC closes it');
  ok(num('Wave')===0&&E().length===0,'nothing started by the menu');
  // ---- Play starts one wave
  ok(K().state().id==='play'&&!K().auto,'Play waits, Auto is off');
  press('Play');ok(num('Wave')===1&&yes('WaveActive')&&W().queue.length===count(1),'Play starts exactly wave 1');
  press('Play');step(2);ok(num('Wave')===1,'a double click does not call wave 2');
  ok(label(S.getObjects('ShopPlayLabel')[0])==='NEXT WAVE','the button becomes NEXT WAVE');
  // ---- overlapping waves
  for(let i=0;i<200&&E().length<3;i++)step(4);const before=E().map(e=>e.getUniqueId()),left1=W().queue.length-W().index,gold0=num('Money');ok(left1>0&&before.length>=3,'wave 1 is still spawning');
  press('Play');ok(num('Wave')===2&&W().earlier.length===1&&W().earlier[0].id===1,'NEXT WAVE calls wave 2');
  ok(before.every(id=>E().some(e=>e.getUniqueId()===id)),'the enemies of wave 1 stay');
  const keptSpawns=W().earlier[0].queue.length-W().earlier[0].index;ok(keptSpawns===left1||keptSpawns===left1-1,'wave 1 keeps its pending spawns');
  ok(num('Money')===gold0&&num('LastRewardedWave')===0,'no gold and no completion for calling early');
  step(3);ok(S.getObjects('WaveText')[0].getString()==='2/15'&&S.__gameplayUI.active.visible&&S.__gameplayUI.active.text==='2 ACTIVE WAVES','counter 2/15 and "2 ACTIVE WAVES"');
  press('Play');ok(num('Wave')===2,'the short guard blocks a second call');cool();press('Play');ok(num('Wave')===3&&K().active()===3,'a third wave can be called');cool();press('Play');ok(num('Wave')===3&&K().state().id==='limit','three active waves are the limit');
  // each wave spawns all of its own enemies; they are held on the road so that all three waves stay represented
  V().get('Lives').setNumber(1e6);const seen=new Map();for(let guard=0;W().pending()>0&&guard<9000;guard++){step();for(const e of E())if(!seen.has(e.getUniqueId())){seen.set(e.getUniqueId(),W().waveOf(e));e.getBehavior('Health').SetMaxHealth(1e6);e.getBehavior('Health').SetHealth(1e6);}for(const e of E())if(e.getVariables().get('Waypoint').getAsNumber()>4)e.getVariables().get('MoveSpeed').setNumber(0);}
  const per=id=>[...seen.values()].filter(v=>v===id).length;info.spawned=[1,2,3].map(per);ok([1,2,3].every(id=>per(id)===count(id)),'every scheduled enemy of the three waves spawned ('+info.spawned+')');
  // ---- resolve wave 3 first: paid once, out of order
  const rate=id=>level.Waves[id-1].CompletionGold||0,tags=id=>E().filter(e=>W().waveOf(e)===id).length;info.tags=[1,2,3].map(tags);ok(info.tags.every(n=>n>0),'all three waves are on the field');
  const gBefore=num('Money'),bounty=E().filter(e=>W().waveOf(e)===3).reduce((n,e)=>n+e.getVariables().get('GoldReward').getAsNumber(),0);
  kill(e=>W().waveOf(e)===3,150);ok(W().done&&W().completed.includes(3)&&num('LastRewardedWave')===0&&yes('WaveActive'),'wave 3 is resolved before waves 1 and 2');ok(num('Money')-gBefore===bounty+rate(3),'it pays its own kills and reward once ('+(num('Money')-gBefore)+')');
  step(30);ok(num('Money')-gBefore===bounty+rate(3),'and not again');
  kill(e=>W().waveOf(e)===1,150);ok(num('LastRewardedWave')===1&&num('Wave')===3&&yes('WaveActive')&&!yes('GameOver'),'wave 1 completes, the mission goes on');
  kill(()=>true,150);ok(!yes('WaveActive')&&num('LastRewardedWave')===3&&W().earlier.length===0,'all three waves are complete');ok([1,2,3].every(i=>W().completed.filter(x=>x===i).length===1),'each wave completed exactly once');
  step(400);ok(num('Wave')===3&&!yes('WaveActive'),'Auto off: the next wave waits for the player');
  // ---- refineries: snapshot and payout per wave
  const R=S.__refinery,sites=R.objects();V().get('Money').setNumber(1e5);R.restore(sites[0]);const s1=R.site(sites[0]);ok(s1.tier===1,'a refinery is restored');
  step(120);press('Play');for(let i=0;i<200&&E().length<2;i++)step(4);cool();const paid=s1.paidWaves;press('Play');ok(num('Wave')===5,'waves 4 and 5 overlap');
  ok(s1.paidWaves===paid,'calling the next wave pays no refinery income');
  clear();step(4);ok(s1.paidWaves===paid+2,'the refinery pays waves 4 and 5 once each');ok([4,5].every(w=>R.payouts.filter(q=>q.action==='payout'&&q.wave===w).length===1),'one payout event per wave');
  // ---- speed
  ok(T()===1,'speed starts at 1x');press('Speed');ok(T()===2&&K().speed===2,'2x');press('Speed');step();ok(K().speed===4&&T()===4,'4x');const t0=S.getTimeManager().getTimeFromStart();step(60);const passed=S.getTimeManager().getTimeFromStart()-t0;ok(Math.abs(passed-4000)<80,'4x advances exactly four times real time ('+Math.round(passed)+' ms per second)');
  gear();step(60);ok(T()===0,'pause at 4x');menu('resume');step(3);ok(T()===4&&K().speed===4,'CONTINUE restores 4x');ok(num('Wave')===5,'and starts no wave');
  press('Speed');ok(K().speed===1&&T()===1,'back to 1x');
  const walk=speed=>{toSpeed(speed);const e=S.createObject('Enemy'),v=e.getVariables();S.__novaWisp.ensure(e);v.get('MoveSpeed').setNumber(60);e.getBehavior('Health').SetMaxHealth(1e6);e.getBehavior('Health').SetHealth(1e6);const pts=S.__chapterMap.config.Points;e.setPosition(pts[0].X-e.getWidth()/2,pts[0].Y-e.getHeight()/2);v.get('Waypoint').setNumber(1);step();const g=S.getTimeManager().getTimeFromStart();let d=0,last=[e.getCenterXInScene(),e.getCenterYInScene()];for(let i=0;i<120/speed;i++){step();const q=[e.getCenterXInScene(),e.getCenterYInScene()];d+=Math.hypot(q[0]-last[0],q[1]-last[1]);last=q;}const r=d/(S.getTimeManager().getTimeFromStart()-g)*1000;e.deleteFromScene();step(2);return r;};
  const rates=[1,2,4].map(walk);info.walk=rates.map(x=>+x.toFixed(1));ok(rates[0]>0&&rates.every(r=>Math.abs(r/rates[0]-1)<.03),'enemies cover the same road per game second at 1x, 2x and 4x ('+info.walk+')');
  // Tactical Fusion slows down temporarily
  toSpeed(4);const pair=put('StarCannonTower',2);pair.forEach((t,i)=>{t.getVariables().get('Path1Level').setNumber(i?2:5);t.getVariables().get('Path2Level').setNumber(i?5:2);});step(2);ok(S.__fusion.begin(pair[0]),'Fusion opens');step(3);const slow=S.__fusion.config.FusionTimeScale;ok(T()===slow,'Tactical Fusion slows the battle');key(27);ok(p.active,'ESC in Fusion pauses without cancelling');key(27);step(3);ok(S.__fusion.active&&T()===slow,'and returns to Fusion');S.__fusion.cancel();step(3);ok(T()===4,'ending Fusion restores 4x');
  for(const t of pair)t.deleteFromScene();toSpeed(1);step(3);
  // ---- Auto
  press('Auto');ok(K().auto&&label(S.__towerShopUI.options[1].text)==='AUTO ON','AUTO ON is written on the button');ok(num('Wave')===5,'it does not start at once');step(30);ok(num('Wave')===5,'half a second: still waiting');press('Auto');step(200);ok(num('Wave')===5&&!K().auto,'switching it off cancels the pending start');
  press('Auto');step(66);ok(num('Wave')===6,'one second after combat Auto starts wave 6');for(let i=0;i<100&&E().length<2;i++)step(4);step(300);ok(num('Wave')===6,'Auto never calls a wave early');press('Play');ok(num('Wave')===7&&K().auto,'Next Wave works with Auto on and leaves it on');
  gear();menu('resume');step(2);ok(K().auto&&num('Wave')===7,'pausing keeps Auto');press('Auto');ok(!K().auto&&num('Wave')===7&&K().active()===2,'switching it off in combat changes no wave');
  clear();step(300);ok(num('Wave')===7,'it then waits');press('Play');for(let i=0;i<100&&E().length<2;i++)step(4);press('Auto');step(3);ok(num('Wave')===8,'switching it on in combat starts nothing');
  const keep=[K().auto,K().speed,num('Wave')].join();press('Index');step(3);ok(yes('IndexOpen'),'the Archive opens');key(27);ok(!yes('IndexOpen')&&[K().auto,K().speed,num('Wave')].join()===keep,'and changes neither wave, speed nor Auto');
  // ---- damage numbers
  const HN=S.__hitNumbers,dummy=E()[0];HN.add(dummy,25,null,'single');ok(HN.live.length>=1,'damage numbers are on by default');gear();menu('damage');step();ok(a.settings.DamageNumbers===false&&HN.live.length===0&&!HN.enabled,'OFF clears the numbers on screen');ok(p.value.text==='OFF'&&p.active,'the switch says OFF and the menu stays');menu('resume');step(2);HN.add(dummy,25,null,'single');ok(HN.live.length===0,'OFF creates none');
  const storageKey=a.config.StorageKey,raw=JSON.parse(localStorage.getItem(storageKey));ok(raw.DamageNumbers===false&&raw.Master===a.settings.Master,'saved with the other settings');
  // ---- restart: cancel, then confirm, in the middle of two waves at 4x with Auto on
  cool();press('Play');step(2);toSpeed(4);put('NebulaBloomTower',2);ok(K().active()>=2&&E().length>0,'restart is tried during overlapping waves');
  gear();menu('restart');ok(p.confirming==='restart'&&p.title.text==='RESTART LEVEL?'&&p.note.text==='Your current mission progress will be lost.','restart asks first');const held=num('Wave');menu('stay');ok(p.active&&!p.confirming&&num('Wave')===held,'CANCEL keeps the mission');
  menu('restart');const record=()=>JSON.stringify([C.save.Completed,[...S.__monsterDiscovery.found].sort()]),saved=record();menu('restartconfirm');await enter('Game Scene');await wait(400);step(20);await skip();
  const again=snapshot();info.again=again;ok(again===fresh,'the restarted mission equals a fresh entry');ok(record()===saved,'progress and discoveries are kept');ok(S.__audio.settings.DamageNumbers===false&&!S.__hitNumbers.enabled,'the damage-number choice survives the restart');
  // ---- same damage with numbers on and off
  const measure=on=>{S.__audio.setDamageNumbers(on);const pts=S.__chapterMap.config.Points,tw=['StarCannonTower','NebulaBloomTower','SolarPrismTower'].map(t=>put(t,1)[0]);for(const t of tw)t.getVariables().get('Path1Level').setNumber(3);const e=S.createObject('Enemy'),v=e.getVariables();S.__novaWisp.ensure(e);v.get('MoveSpeed').setNumber(0);e.getBehavior('Health').SetMaxHealth(1e6);e.getBehavior('Health').SetHealth(1e6);const c=S.__freePlacement.center(tw[0]);let near=pts[0],b=1e9;for(const q of pts){const d=Math.hypot(q.X-c[0],q.Y-c[1]);if(d<b){b=d;near=q;}}e.setPosition(near.X-e.getWidth()/2,near.Y-e.getHeight()/2);const shown=S.__hitNumbers.stats.shown;step(900);const r=[Math.round(1e6-e.getBehavior('Health').Health()),S.__hitNumbers.stats.shown-shown];e.deleteFromScene();for(const t of tw)t.deleteFromScene();step(120);return r;};
  const off=measure(false),onn=measure(true);info.damage={off,on:onn};ok(off[0]>0&&Math.abs(off[0]-onn[0])/onn[0]<.03&&off[1]===0&&onn[1]>0,'the same damage with numbers off and on ('+off[0]+' / '+onn[0]+')');
  press('Play');ok(num('Wave')===1,'the restarted mission plays');
  // ---- leave
  S.__audio.setDamageNumbers(false);gear();menu('chapters');ok(S.__pauseUI.title.text==='LEAVE LEVEL?','leaving asks first');menu('stay');ok(S.__pauseUI.active,'CANCEL stays');menu('chapters');menu('return');await enter('Levels');ok(G.__celestialAudioSettings.DamageNumbers===false,'the preference follows to the level menu');await launch('2-2');ok(S.__audio.settings.DamageNumbers===false&&!S.__hitNumbers.enabled,'and into the next level');
  delete G.__celestialAudioSettings;await home();ok(G.__celestialAudioSettings.DamageNumbers===false,'and is read back from storage');
  // ---- final wave: clearing it, not starting it, wins
  await launch('2-1');V().get('Lives').setNumber(500);const lastWave=num('MaximumWave');for(let n=0;num('Wave')<lastWave&&n<60;n++){cool();press('Play');if(K().active()>=3)for(let i=0;i<3000&&K().active()>1;i++){step(1,33);if(i%20===0)kill();}}
  ok(num('Wave')===lastWave&&!yes('GameOver'),'starting the last wave does not win');ok(K().state().id==='final','FINAL WAVE: no further wave');press('Play');step(2);ok(num('Wave')===lastWave,'the button does nothing now');press('Auto');
  clear(33);step(5);ok(S.__campaignRun.validVictory()&&S.__campaignRun.finished,'victory after every wave is resolved');ok(new Set(W().completed).size===W().completed.length&&num('LastRewardedWave')===lastWave,'no wave counted twice');step(400,33);ok(!K().auto&&E().length===0&&num('Wave')===lastWave,'Auto stops and nothing spawns after the mission');
 }
 if(mode==='special'){
  await launch('1-4');await evac();const O=S.__outpost,o=S.__towerShopUI.options;step(3);
  ok(!o[1].rect&&o[1].button.isHidden()&&o[0].rect[2]===192,'1-4: no Auto button');ok(S.getObjects('WaveText').every(t=>t.isHidden()),'no wave counter');
  step(30);ok(O.started&&num('Wave')===1,'the story starts the evacuation after the intro');ok(K().state().id==='survival'&&label(S.getObjects('ShopPlayLabel')[0])==='SURVIVE','Next Wave is unavailable');cool();press('Play');key(32);step(5);ok(num('Wave')===1&&W().earlier.length===0,'no second wave');ok(K().setAuto(true)===false&&!K().auto,'Auto cannot be switched on');
  const t0=O.T;step(60);const d1=O.T-t0;toSpeed(4);const t1=O.T;step(60);const d4=O.T-t1;ok(Math.abs(d1-1)<.05&&Math.abs(d4-4)<.1,'the countdown follows the battle clock: 1x '+d1.toFixed(2)+' s, 4x '+d4.toFixed(2)+' s');
  gear();const tp=O.T,n=W().index;step(200);ok(O.T===tp&&W().index===n,'pause freezes countdown and spawns');menu('resume');step(5);ok(O.T>tp&&T()===4,'and resumes at 4x');
  V().get('Lives').setNumber(999);for(let i=0;i<900;i++){step();if(i%30===0)kill();}const due=O.slots.filter(s=>s.at<=O.T).length;info.evac={T:+O.T.toFixed(1),spawned:W().index,due};ok(O.T>30&&Math.abs(W().index-due)<=2,'spawns keep to the countdown at 4x ('+W().index+' of '+due+' due)');ok(W().queue.every((t,i)=>t===O.slots[i].type),'the roster is the authored one');const civ=O.civs.length;
  gear();menu('restart');menu('restartconfirm');await enter('Game Scene');await wait(300);step(20);const N=S.__outpost;ok(N!==O&&N.T===0&&!N.started&&num('Wave')===0&&K().speed===1&&!K().auto,'restart begins before the evacuation');await evac();ok(N.T<1.5&&N.civs.length===civ&&W().index<=1&&num('Lives')<999,'restart resets the five minutes, the survivors and the speed');await home();
  for(const id of ['1-5','2-5','3-5','4-5','5-5']){
   await launch(id);await ready();const last=num('MaximumWave');V().get('Lives').setNumber(9999);V().get('Wave').setNumber(last-2);V().get('LastRewardedWave').setNumber(last-2);for(let w=1;w<last-1;w++)S.__campaignRun.started.add(w);step(3);
   press('Play');ok(num('Wave')===last-1,id+' wave before the boss');for(let i=0;i<100&&E().length<2;i++)step(4);cool();ok(K().state().id==='boss'&&!K().state().enabled,id+' the boss wave cannot be called early');press('Play');ok(num('Wave')===last-1,id+' and is not');press('Auto');
   clear(33);for(let i=0;i<900&&num('Wave')<last;i++){step(1,33);if(i%10===0&&S.__missionStory?.talk)S.__missionStory.next?.();}ok(num('Wave')===last,id+' Auto starts it on a clear field');for(let i=0;i<900&&!S.__campaignRun.boss;i++){step(1,33);if(i%10===0&&S.__missionStory?.talk)S.__missionStory.next?.();}ok(!!S.__campaignRun.boss&&K().state().id==='final',id+' the boss enters, FINAL WAVE');step(30);await skip();
   gear();menu('restart');menu('restartconfirm');await enter('Game Scene');await wait(300);step(20);ok(!S.__campaignRun.boss&&num('Wave')===0&&!K().auto&&E().length===0,id+' restart during the boss fight is clean');await skip();await home();
  }
 }
 if(mode==='stress'){
  for(const numbers of [true,false]){
   await launch('5-2');S.__audio.setDamageNumbers(numbers);V().get('Money').setNumber(1e6);V().get('Lives').setNumber(9999);
   let towers=0,fusions=0;for(const [t,n]of [['StarCannonTower',4],['NebulaBloomTower',4],['SolarPrismTower',4]])for(const o of put(t,n)){const v=o.getVariables();v.get('Path1Level').setNumber(5);v.get('Path2Level').setNumber(2);towers++;}for(const t of ['VenomCataclysm','SupernovaObliterator','PrismaticSovereign'])fusions+=put(t,1).length;
   for(const s of S.__refinery.objects().slice())S.__refinery.restore(s);V().get('Wave').setNumber(20);V().get('LastRewardedWave').setNumber(20);for(let w=1;w<=20;w++)S.__campaignRun.started.add(w);step(3);
   toSpeed(4);press('Play');for(let i=0;i<2;i++){cool();press('Play');}ok(num('Wave')===23&&K().active()===3,'three overlapping waves at 4x');
   const total=[21,22,23].reduce((n,w)=>n+count(w),0),seen=new Set(),ms=[];let most=0;for(const e of E())seen.add(e.getUniqueId());const missed=total-W().pending()-seen.size;
   for(let f=0;W().pending()>0&&f<4000;f++){const t=performance.now();step();ms.push(performance.now()-t);for(const e of E())seen.add(e.getUniqueId());most=Math.max(most,E().length);if(f%60===0)await wait(1);}
   ms.sort((x,y)=>x-y);info[numbers?'numbers_on':'numbers_off']={towers,fusions,refineries:S.__refinery.sites.size,enemiesAtOnce:most,scheduled:total,seen:seen.size+missed,frames:ms.length,medianMs:+ms[ms.length>>1].toFixed(2),p95Ms:+ms[Math.floor(ms.length*.95)].toFixed(2),maxMs:+ms[ms.length-1].toFixed(1),shown:S.__hitNumbers.stats.shown};
   ok(numbers?S.__hitNumbers.stats.shown>0:S.__hitNumbers.stats.shown===0,'damage numbers '+(numbers?'on':'off'));ok(seen.size+missed===total,'every scheduled enemy appears exactly once ('+(seen.size+missed)+' of '+total+')');
   clear();step(4);ok(num('LastRewardedWave')===23&&new Set(W().completed).size===W().completed.length,'all three waves end, each once');ok([21,22,23].every(w=>S.__refinery.payouts.filter(q=>q.action==='payout'&&q.wave===w).length===1),'one refinery payout per wave');
   S.__audio.setDamageNumbers(true);await home();
  }
 }
 if(mode.startsWith('shots')){
  if(mode==='shots-id')L.set('id');await launch('2-1');V().get('Lives').setNumber(500);const settle=async n=>{for(let i=0;i<n;i++){step();await wait(15);}};move(700,500);step(5);shot('ready');
  press('Play');for(let i=0;i<100&&E().length<4;i++)step(4);cool();press('Play');press('Speed');press('Auto');step(150);const r=rectOf('Play');cool();move(r[0]+40,r[1]+30,'UI');step(45);shot('two-waves');
  const q=S.__audio.geometry().settings;move(q.x+10,q.y+10,'AudioUI');step(45);shot('gear-tip');gear();await settle(20);shot('pause');const b=S.__pauseUI.buttons.find(b=>b.id==='resume').rect;move(b.x+20,b.y+10,'GameOverUI');menu('restart');await settle(10);shot('restart');menu('stay');menu('resume');
  for(const [w,h]of [[1024,768],[960,540],[1920,1080]]){G.setGameResolutionSize(w,h);step(12);shot('size-'+w);S.__pauseUI.open();await settle(16);shot('pause-'+w);S.__pauseUI.resume();step(3);}
  await home();await launch('1-4');await evac();step(200);shot('evac');info.missing=[...(L.missing?.keys?.()||[])].slice(0,30);L.set('en');
 }
 info.shots=shots;return{checks,mode,info};
})()
