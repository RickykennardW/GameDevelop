// Exercises real GDevelop events from Levels. Lethal hits isolate the narrative from balance.
(async()=>{
 const G=testGame,I=G.getInputManager(),stack=G.getSceneStack(),mode=globalThis.BALANCE_MODE||'3';
 const stage=Number(mode[0]),checks=[],info={},wait=ms=>new Promise(r=>setTimeout(r,ms));
 let S=stack.getCurrentScene(),afterStep=()=>{};G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' '+JSON.stringify(info));checks.push(m);};
 const step=(n=1,ms=16.667,render=false)=>{
  for(let i=0;i<n;i++){stack.step(ms,render?undefined:{skipDrawing:true});I.onFrameEnded();afterStep();}
 };
 const click=(x,y,layer)=>{
  I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step();
  I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step(2);
 };
 const button=b=>{const {x,y,w,h}=b.rect;click(x+w/2,y+h/2,'CampaignUI');};
 const play=()=>{const o=S.getObjects('ShopPlayButton')[0];click(o.getCenterXInScene(),o.getCenterYInScene(),o.getLayer());};
 const key=code=>{I.onKeyPressed(code);step();I.onKeyReleased(code);step(3);};
 const typographyLayout=()=>{
  step(4);
  const run=S.__campaignRun,modeResult=mode.includes('result-layout'),outline=(object,rect,tag)=>{
   const b=object.getBounds();
   ok(b.x>=rect.x-1&&b.y>=rect.y-1&&b.right<=rect.x+rect.w+1&&b.bottom<=rect.y+rect.h+1,tag+' stays inside its panel');
  };
  const lang=G.__i18n.lang;
  for(const language of ['en','id']){
   G.__i18n.set(language);G.__i18n.refresh(S.getRenderer().getRendererObject());step(3);
   if(modeResult){
    ok(run.result.visible&&run.nextStageInfo.visible,'Victory uses a separate destination subtitle');
    const b=run.resultButtons[0];
    ok(b.text._text===(language==='id'?'STAGE BERIKUTNYA':'NEXT STAGE'),'Victory label is short and localized');
    for(const button of run.resultButtons.filter(b=>b.visible))outline(button.text,button.rect,button.id);
    outline(run.nextStageInfo,b.rect,'next stage subtitle');
    ok(b.text.getBounds().bottom<=run.nextStageInfo.getBounds().y+1,'Victory label and subtitle have separate lines');
    ok(run.resultProgress.getBounds().bottom<b.rect.y,'Victory information clears its buttons');
   }else{
    const o=S.__outpost,rect=o.evacHUD;
    ok(rect.evacuated+rect.waiting===12&&rect.ready>=0&&rect.ready<=100,'evacuation data is conserved');
    ok(Math.abs(rect.x+rect.w/2-S.__towerShopUI.gameArea.right/2)<1&&rect.x+rect.w<S.__towerShopUI.gameArea.right,'evacuation panel is centered in gameplay and clears the Tower Shop');
    for(const t of [o.uiClock,o.uiMain,...o.uiMetrics])outline(t,rect,t.text);
    const money=S.getVariables().get('Money'),old=money.getAsNumber(),label=S.getObjects('MoneyText')[0],hud=S.getObjects('HUDPanel')[0];
    money.setNumber(999999);step(2);
    ok(label.getString().replace(/\D/g,'')==='999999'&&label.getX()+label.getWidth()<=hud.getX()+hud.getWidth()+1,'six-digit Gold stays inside the native HUD');
    money.setNumber(old);step(2);
   }
  }
  G.__i18n.set(lang);G.__i18n.refresh(S.getRenderer().getRendererObject());step(3,16.667,true);
  return {checks,viewport:[innerWidth,innerHeight]};
 };
 if((mode.includes('hud-layout')&&S.__outpost?.evacHUD)||(mode.includes('result-layout')&&S.__campaignRun?.result.visible))return typographyLayout();
 const framing=()=>{
  step(8);const Q=S.__missionStory,world=S.getLayer(''),right=S.__towerShopUI.gameArea.right;
  const feet=Object.values(Q.actors).map(a=>world.convertInverseCoords(a.x,a.y,0,[0,0]));
  const okFeet=feet.every(([x,y])=>x>=0&&x<right&&y>=0&&y<=G.getGameResolutionHeight());
  ok(okFeet&&S.__cameraFocus.subjects.length>=2,'City walking camera keeps Warden and Astra in the gameplay viewport');
  step(1,16.667,true);return{checks,feet,viewport:[innerWidth,innerHeight]};
 };
 if(mode.includes('resize')&&S.__outpost?.plan?.phase==='cityWalk')return framing();
 step(5);const C=G.__campaign;C.save.PrologueDone=true;
 if(mode.includes('-id'))G.__i18n.set('id');
 for(let n=1;n<stage;n++)C.save.Completed['1-'+n]=true;
 const U=S.__levelsUI;U.chooseChapter(1);U.chooseLevel('1-'+stage);step(3);button(U.launch);
 for(let i=0;i<550;i++){
  step();const q=stack.getCurrentScene();if(q?.__missionStory&&(q.__outpost?.plan||stage===2&&q.__missionStory.junction)){S=q;break;}
  await wait(12);
 }
 ok(stack.getCurrentScene()?.__campaignRun?.level?.Id==='1-'+stage,'requested Game Scene opened from Levels');
 step(4);await wait(350);step(2);
 const M=S.__missionStory,O=S.__outpost,P=O?.plan,R=S.__campaignRun,V=S.getVariables();
 const num=k=>V.get(k).getAsNumber(),clear=()=>{
  for(const enemy of S.getObjects('Enemy').slice()){
   if(!enemy.getBehavior('Health').IsDead())enemy.getBehavior('Health').SetHealth(0);
   else if(enemy.getVariables().get('RewardPaid').getAsBoolean())enemy.deleteFromScene();
  }
 };
 const next=()=>{M.d.finishTyping();button(M.d.next);};
 const checkVocal=async k=>{
  if(!mode.includes('audio'))return;
  const audio=S.__audio;
  ok(audio.unlocked,'Native audio unlocked');
  for(let n=0;n<20&&!audio.voices.some(v=>v.key===k&&v.sound?.playing());n++)await wait(10);
  ok(audio.voices.some(v=>v.key===k&&v.sound?.playing()),'Native audio plays '+k);
 };
 const watch=()=>{info.phase=M.phase;info.shot=P?.phase;info.wave=num('Wave');info.elapsed=O?.T;info.done=R.finished;};
 const finishWave=()=>{
  R.pendingWave=true;step(3);
  S.__waveManager.elapsed+=10000;step();clear();step(3,33.333);
  for(let n=0;n<100&&V.get('WaveActive').getAsBoolean();n++){clear();step(1,33.333);}
 };
 const runUntil=(condition,n=1400)=>{for(let i=0;i<n&&!condition();i++)step(1,50);watch();return condition();};
 const shared=mode.includes('shared');
 const kit=G.__storyKit,commandPath='assets/prologue/portraits/command_portrait.png';
 const sharedTexture=()=>kit.tex(commandPath);
 const verifyPortrait=(dialogue,message)=>{
  const texture=sharedTexture();
  ok(dialogue.line?.Speaker==='Command'&&dialogue.portrait.visible&&texture?.valid&&texture.width===256&&texture.height===256&&dialogue.portrait.texture===texture,message);
 };
 const verifyLanguage=dialogue=>{
  const language=G.__i18n.lang,labels={},copy={};
  for(const lang of ['id','en']){
   G.__i18n.set(lang);G.__i18n.refresh(dialogue.root);step(3);
   labels[lang]=dialogue.name._text;copy[lang]=dialogue.full();
   verifyPortrait(dialogue,'Same loaded Command texture after switch to '+lang);
  }
  ok(labels.id==='KOMANDO'&&labels.en==='COMMAND'&&copy.id!==copy.en,'EN/ID refreshes name and text without changing the portrait');
  G.__i18n.set(language);G.__i18n.refresh(dialogue.root);step(3);
 };
 const heard=new Set();
 const observeRadio=()=>{
  if(!M.c.visible||M.comm?.Speaker!=='Command')return;
  if(!M.cPortrait.visible||M.cPortrait.texture!==sharedTexture()||!M.cPortrait.texture.valid)throw Error('Command radio showed a different portrait');
  heard.add(M.comm.Event||M.comm.At);
 };
 const verifyReadAndReplay=async()=>{
  afterStep=()=>{};
  const id='Mission1-'+stage;
  ok(C.save.Story[id]&&C.save.Completed['1-'+stage],'Mission Story Record and completion were saved');
  const reader=kit.reader(S,id);
  V.get('IndexOpen').setBoolean(true);S.__unitIndex.reader=reader;step(4);
  for(let i=0;i<reader.lines.length&&reader.d.line.Speaker!=='Command';i++){
   reader.d.finishTyping();button(reader.d.next);
  }
  verifyPortrait(reader.d,'Galactic Archives reader uses the shared Command portrait');
  button(reader.d.skip);V.get('IndexOpen').setBoolean(false);step(4);
  ok(reader.closed,'Story Record Close still works');
  const enter=async name=>{
   const previous=S;
   for(let i=0;i<500;i++){
    step();const current=stack.getCurrentScene();
    if(current!==previous&&current?.getName()===name){S=current;step(10);return;}
    await wait(5);
   }
   throw Error('Replay transition did not enter '+name);
  };
  R.leave('Levels');await enter('Levels');
  const levels=S.__levelsUI;levels.chooseChapter(1);levels.chooseLevel('1-'+stage);step(3);
  button(levels.launch);await enter('Game Scene');
  await wait(150);step(4);
  const story=S.__missionStory,plan=S.__outpost.plan;
  if(stage===3){
   for(let i=0;i<2;i++){story.d.finishTyping();button(story.d.next);}
   for(let i=0;i<600&&plan.phase!=='cityBriefing';i++)step(1,50);
   step(2);
  }
  verifyPortrait(story.d,'Replay through Chapter Selection uses the same Command portrait');
  button(story.d.skip);step(3);
  ok(plan.ready&&!story.d.root.visible&&C.save.Story[id],'Replay Skip keeps the story save and releases gameplay');
 };
 if(stage===2){
  ok(runUntil(()=>M.phase==='intro'),'Native opening walk reaches investigation');
  while(M.phase==='intro'||M.phase==='shield')next();
  for(let k=1;k<=R.level.Waves.length;k++)finishWave();
  step(3);
  watch();
  const J=M.junction,layer=S.getLayer(''),ui=S.getLayer('CampaignUI');
  ok(J.percent===100&&M.phase==='cinematic'&&!R.result.visible,'Verified final wave starts earthquake at 100%');
  const anchor=[ui.getCameraX(),ui.getCameraY()],first=J.shake;
  step(8,50);const peak=J.shake;info.quake=[first,peak,J.quakeAge];
  step(9,33.333);
  ok(peak>first&&J.fx.geometry.graphicsData.length>12&&Math.abs(S.__cameraFocus.shakeX)+Math.abs(S.__cameraFocus.shakeY)>2,'Earthquake grows and offsets the world camera while drawing debris');
  ok(anchor[0]===ui.getCameraX()&&anchor[1]===ui.getCameraY()&&Number.isFinite(layer.getCameraX()),'Campaign UI stays anchored');
  if(mode.includes('skip')){
   button(M.d.skip);step(3);ok(J.shake===0&&!S.__cameraFocus&&J.quakeAge===null&&R.result.visible,'Skip clears shake and shows result');return{checks,info};
  }
  step(80,50);ok(J.shake===0&&S.__cameraFocus.shakeX===0,'Earthquake eases to neutral framing');
  while(M.phase==='cinematic'||M.phase==='ending')next();
  ok(runUntil(()=>M.released)&&R.result.visible&&M.cave.departed,'Cave exit then Mission Complete');
  return{checks,info};
 }
 ok(O.command.sprite.texture.valid&&O.command.sprite.visible&&S.getObjects('Enemy').length===0,'Command asset renders as a friendly world sprite');
 if(stage===3){
  ok(await (async()=>{
   for(let i=0;i<120&&O.ship.sprite.texture===PIXI.Texture.EMPTY;i++){await wait(20);step();}
   info.ship=[O.ship.sprite.texture.width,O.ship.sprite.width,O.ship.sprite.zIndex,O.ship.o.getZOrder()];
   return O.ship.sprite.texture!==PIXI.Texture.EMPTY&&O.ship.sprite.texture.valid;
  })(),'Docked vessel uses loaded ship art');
  const crew=Object.values(M.actors);
  ok(crew.every(a=>a.x<420&&a.y>730)&&M.phase==='intro'&&!R.canStart(1),'Opening starts at lower left and locks wave input');
  const original=crew.map(a=>({x:a.x,y:a.y}));
  const movingCivilians=new Set(),locations=new Map(),speakers=[],spawned=[];
  let frames=0,minimumGap=Infinity;
  const world=S.getLayer(''),nav=M.outpostNavigation();
  afterStep=()=>{
   if(P.ready)return;
   if(num('Wave')||S.getObjects('Enemy').length||P.raiders)throw Error('Monster or wave entered the Stage 1-3 opening');
   frames++;
   const visible=P.preview.filter(c=>c.sprite.visible&&c.sprite.texture!==PIXI.Texture.EMPTY);
   for(const [i,c] of visible.entries()){
    const [x,y]=world.convertInverseCoords(c.x,c.y,0,[0,0]);
    const prior=locations.get(c);
    if(prior&&Math.hypot(c.x-prior.x,c.y-prior.y)>28&&x>0&&x<S.__towerShopUI.gameArea.right&&y>0&&y<G.getGameResolutionHeight()*.75)movingCivilians.add(c);
    if(!prior)locations.set(c,{x:c.x,y:c.y});
    if(!nav.safe(c.x,c.y))throw Error('Visible civilian entered a blocked footprint');
    for(const other of visible.slice(i+1))minimumGap=Math.min(minimumGap,Math.hypot(c.x-other.x,c.y-other.y));
   }
  };
  const checkFirstWave=()=>{
   ok(!P.preview.some(c=>c.sprite.visible)&&num('Wave')===0,'Opening civilians leave and Stage 1-3 waits for Play');
   const nativeSpawn=R.spawned;
   R.spawned=(enemy,type,index)=>{nativeSpawn(enemy,type,index);spawned.push(type);};
   play();
   ok(runUntil(()=>spawned.includes('Basic')&&spawned.includes('VoidHound'),650),'Native Play spawns Nova Wisp and Void Hound after opening');
   info.spawned=spawned;info.openingFrames=frames;info.visibleMovingCivilians=movingCivilians.size;
   if(Number.isFinite(minimumGap))info.minimumCivilianGap=minimumGap;
   ok(frames>0,'Every observed opening frame has zero live enemies and no enemy preview');
  };
  play();
  ok(num('Wave')===0&&M.phase==='intro','Play click during dialogue leaves wave and dialogue unchanged');
  if(mode.includes('open-skip')){
   button(M.d.skip);ok(P.ready&&crew.every(a=>Math.hypot(a.x-a.hx,a.y-a.hy)<60)&&nav.safe(O.command.x,O.command.y)&&!S.__cameraFocus,'Opening Skip restores guard and Command positions and camera');
   checkFirstWave();return{checks,info};
  }
  step(50,33.333);
  ok(movingCivilians.size>=2,'Multiple existing civilian sprites run in view while the city remains enemy-free');
  ok(M.d.full()===(mode.includes('-id')?'Warden... kota ini kacau sekali...':'Warden... the city is in chaos...'),'Localized opening dialogue is displayed');
  if(mode.includes('arrival-shot')){M.d.finishTyping();step(2,16.667,true);return{checks,info};}
  speakers.push(M.d.line.Speaker);next();speakers.push(M.d.line.Speaker);
  if(mode.includes('warden-shot')){M.d.finishTyping();step(2,16.667,true);return{checks,info};}
  next();
  step(30,33.333);
  ok(P.phase==='cityWalk'&&S.__cameraFocus.subjects.length===2&&crew.some((a,i)=>Math.hypot(a.x-original[i].x,a.y-original[i].y)>50),'Camera follows a continuous walk from the city edge');
  if(mode.includes('move-skip')){
   button(M.skip);
   ok(P.ready&&crew.every(a=>Math.hypot(a.x-a.hx,a.y-a.hy)<60)&&nav.safe(O.command.x,O.command.y)&&!S.__cameraFocus,'Skip during the walk restores guard and Command positions and camera');
   checkFirstWave();return{checks,info};
  }
  if(mode.includes('resize'))return framing();
  ok(runUntil(()=>P.phase==='cityBriefing'),'Guards reach the boarding area before they speak to Command');
  ok(M.lines[0].Speaker==='Command'&&O.command.sprite.visible,'Command meets the guards and opens the dock briefing');
  step(2);
  verifyPortrait(M.d,'Stage 1-3 briefing displays the shared Command portrait');
  if(shared)verifyLanguage(M.d);
  if(mode.includes('shot')){
   for(let i=0;i<12&&M.d.line.Speaker!=='Command';i++)next();
   M.d.finishTyping();step(2,16.667,true);return{checks,info};
  }
  if(mode.includes('audio')){await checkVocal('EmberCommand');info.vocal=true;}
  if(mode.includes('opening')){
   ok(runUntil(()=>P.preview.every(c=>c.arrived>=.45),400),'All civilian routes finish near the assembly area while dialogue is held');
   ok(P.phase==='cityBriefing'&&M.d.line.Speaker==='Command','Holding dialogue does not advance the briefing or release gameplay');
  }
  while(M.phase==='intro'){
   speakers.push(M.d.line.Speaker);
   next();
  }
  ok(P.ready&&M.shieldOn&&R.canStart(1),'Shield is active before defense control returns');
  ok(speakers.join()===['Astra','Warden','Command','Command','Warden','Astra'].join(),'Manual Next displays the six revised lines in order');
  ok(minimumGap>=28,'Opening civilians maintain spacing around one another');
  if(mode.includes('opening')){checkFirstWave();return{checks,info};}
  afterStep=shared?observeRadio:()=>{};
  const houses=new Map();
  for(let wave=1;wave<=R.level.Waves.length;wave++){
   finishWave();
   if(wave===1||wave===7||wave===11)for(let i=0;i<280&&!P.houses[Math.floor(wave/5)]?.used;i++)step(1,50);
   const event={1:'first',7:'middle',11:'last'}[wave];
   if(shared&&event)ok(runUntil(()=>heard.has(event),450),'Stage 1-3 '+event+' inspection radio renders the shared portrait');
   for(const h of P.houses)if(h.used&&!houses.has(h.id))houses.set(h.id,num('Wave'));
  }
  watch();ok(R.finished&&!R.result.visible&&!C.available('1-4'),'Native combat clear holds the result and progression');
  ok(runUntil(()=>P.phase==='cityFinal',1650),'Command returns to the ship before the ending dialogue');
  info.houses=[...houses];info.recovered=!!P.recoveredRoute;
  ok(P.events.size===3&&['first','middle','last'].every(k=>P.events.has(k)),'Each inspection milestone queues its comms once');
  ok(!P.recoveredRoute&&P.houses.every(h=>h.used)&&O.civs.length===12&&O.civs.every(c=>c.state==='wait'&&c.origin)&&P.fleet.length===0,'12 civilians depart inspected houses and gather without boarding, including a fast combat clear');
  ok(M.lines.some(l=>l.Speaker==='Command'&&/five minutes|lima menit/i.test(l.Text)),'Generator setup dialogue explains the five minutes');
  if(shared){
   const lastCommand=M.lines.findLastIndex(l=>l.Speaker==='Command');
   step(2);
   for(let i=0;i<=lastCommand;i++){
    ok(M.i===i,'Stage 1-3 ending Next advances exactly one line');
    if(M.d.line.Speaker==='Command')verifyPortrait(M.d,'Stage 1-3 ending Command line '+(i+1)+' displays the shared portrait');
    if(i<lastCommand)next();
   }
  }
  if(mode.includes('skip'))button(M.d.skip);
  else{while(M.phase==='cinematic')next();runUntil(()=>M.released);}
  step(3);ok(R.result.visible&&C.available('1-4')&&C.save.EmberfallGeneratorPrepared,'Ending commits the generator flag, Story Records and progression');
  if(shared){info.radio=[...heard];await verifyReadAndReplay();}
  return{checks,info};
 }
 for(let i=0;i<120&&P.fleet.some(v=>v.sprite.texture===PIXI.Texture.EMPTY);i++){await wait(20);step();}
 ok(O.L.Duration===300&&P.fleet.length===5&&P.fleet.every(v=>v.sprite.texture!==PIXI.Texture.EMPTY&&v.sprite.texture.valid)&&O.uiMain&&num('Wave')===0,'Five textured ships and a 300-second survival timeline initialize before combat');
 if(shared){verifyPortrait(M.d,'Stage 1-4 briefing displays the shared Command portrait');verifyLanguage(M.d);afterStep=observeRadio;}
 if(mode.includes('briefing-shot')){M.d.finishTyping();step(2,16.667,true);return{checks,info};}
 while(M.phase==='intro')next();
 step(4);
 ok(O.started&&O.T>0&&O.T<1&&S.getObjects('WaveText').every(o=>o.isHidden()),'Opening starts the timer from 05:00 with no wave counter');
 const guardXs=Object.values(M.actors).map(a=>a.hx);
 ok(P.personal.x-Math.max(...guardXs)>100&&P.personal!==P.fleet[4],'Personal ship is clear to the right of both guards and separate from the fleet');
 ok(O.evacHUD.evacuated+O.evacHUD.waiting===O.L.Civilians&&O.evacHUD.x+O.evacHUD.w<=S.__towerShopUI.gameArea.right,'Evacuation HUD counts all passengers in the gameplay viewport');
 if(mode.includes('hud-layout'))return typographyLayout();
 if(mode.includes('defeat')){
  S.__devCheats.selectSpeed(10);
  ok(runUntil(()=>num('Lives')===0),'Undefended evacuation reaches native defeat');
  step(45,50);
  ok(!R.finished&&!R.result.visible&&!C.available('1-5')&&!P.shots.includes('rift'),'Defeat never starts Jack’s cinematic or saves a clear');
  return{checks,info,lives:num('Lives'),departures:P.departures};
 }
 const spawned=R.spawned,types={};let resolved=0;const leaks=[];
 R.spawned=(enemy,type,index)=>{
  spawned(enemy,type,index);types[type]=(types[type]||0)+1;

  const cleanup=()=>{resolved++;const v=enemy.getVariables();if(v.get('PathFinished').getAsBoolean()&&leaks.length<8)leaks.push({type,index,health:enemy.getBehavior('Health').Health(),paid:v.get('RewardPaid').getAsBoolean()});enemy.unregisterDestroyCallback(cleanup);};
  enemy.registerDestroyCallback(cleanup);
 };
 // Preserve actual queue, time, and spawn, then remove combat objects after
 // engine events to isolate scripted departures. No fixture lives or gold.
 const despawn=s=>{if(s===S)for(const enemy of S.getObjects('Enemy').slice())enemy.deleteFromScene();};
 gdjs.callbacksRuntimeScenePostEvents.push(despawn);
 const speeds=[];
 for(const speed of [1,2,5,10]){
  S.__devCheats.selectSpeed(speed);step(4);
  const before=O.T;step(6,1000/60);speeds.push({speed,delta:O.T-before});
  ok(Math.abs(O.T-before-speed*.1)<.015,'Survival clock follows '+speed+'×');
 }
 let pause=false,frames=0,mark=50;
 while(!R.finished&&frames++<4500&&num('Lives')>0){
  step(1,50);clear();
  if(O.T>=mark){
   console.log('BALANCE PROGRESS '+JSON.stringify({timer:O.T,frames,scale:S.getTimeManager().getTimeScale(),life:num('Lives'),boards:O.aboard}));
   mark+=50;
  }
  if(!pause&&O.T>=70){
   key(27);const t=O.T;step(24,50);
   ok(O.T===t&&S.__pauseUI.active,'Escape freezes the actual Stage 1-4 timer');key(27);pause=true;
  }
 }
 gdjs.callbacksRuntimeScenePostEvents.splice(gdjs.callbacksRuntimeScenePostEvents.indexOf(despawn),1);
 watch();info.types=types;info.resolved=resolved;info.leaks=leaks;info.frames=frames;info.lives=num('Lives');info.paused=S.__pauseUI.active;info.scale=S.getTimeManager().getTimeScale();info.flags=[V.get('GameOver').getAsBoolean(),V.get('WaveActive').getAsBoolean()];info.boards=O.aboard;info.phaseSpawns=O.stats.phaseSpawns;info.fleet=P.departures;info.command=[O.command.x,O.command.y];
 ok(O.evacHUD.ready===100&&O.evacHUD.evacuated===12&&O.evacHUD.waiting===0,'Evacuation HUD reaches 100% and all 12 citizens are counted');
 ok(R.finished&&P.commandAboard&&O.aboard===O.L.Civilians&&O.departed&&!P.boardingRecovery,'All passengers and Command have departed before Jack, while victory remains hidden');
 ok(Object.values(types).reduce((sum,n)=>sum+n,0)===O.slots.length&&O.slots.length===161&&Object.keys(types).every(t=>['Basic','VoidHound'].includes(t)),'161 native spawn slots resolve with no duplicated or extra monster types');
 ok(P.departures.length===5&&P.departures.every((v,i)=>v.id===i+1&&Math.abs(v.elapsed-v.at)<.07),'Each threshold schedules exactly one departure at 60/120/180/240/300 simulation seconds');
 ok(!C.available('1-5')&&!R.result.visible&&M.phase==='cinematic'&&S.getTimeManager().getTimeScale()===1,'Cutscene owns normal speed and end-of-stage unlock');
 if(shared){
  info.radio=[...heard];
  ok([60,120,180,240,300].every(time=>heard.has(time)),'All five Stage 1-4 radio calls display the same Command portrait, including the final departure');
 }
 if(mode.includes('skip')&&!mode.includes('late-skip')){
  button(M.d.skip);step(4);
  ok(M.released&&P.closed&&P.personal.x>S.__chapterMap.config.Surface.right&&C.available('1-5')&&!S.__cameraFocus,'Skip resolves private vessel, portal, and campaign progression');return{checks,info,speeds};
 }
 if(mode.includes('blocked')){
  const surface=S.__chapterMap.config.Surface;
  P.personal.boarding={x:surface.right+300,y:surface.bottom+300};
  next();next();
  ok(runUntil(()=>P.phase==='privateDialogue')&&P.privateBoardRecovery&&P.personal.onboard,'An unreachable boarding route falls back to a safe cut');
  button(M.d.skip);step(4);
  ok(M.released&&C.available('1-5'),'A recovered boarding sequence can still complete');
  return{checks,info,speeds};
 }
 next();next();
 ok(runUntil(()=>P.phase==='privateDialogue')&&P.personal.onboard&&!P.privateBoardRecovery,'Both defenders walk to and board the same separate ship');
<<<<<<< HEAD
 next();next();
 ok(runUntil(()=>P.phase==='jackDialogue')&&P.jack?.body.visible&&P.portal&&!P.portal.done&&P.personal.y<P.personal.pad.y,'Personal ship lifts; Jack walks out of the animated central portal');
 ok(M.d.full()===(mode.includes('-id')?'Aku menemukanmu.':'I found you.')&&M.def.Cinematic.filter(l=>l.Speaker==='Jack').length===1,'Jack has one localized dialogue line');
 if(shared){step(2);ok(M.d.portrait.texture===kit.portrait('Jack','neutral')&&M.d.portrait.texture!==sharedTexture(),'Stage 1-4 finale switches to Jack’s own portrait after Command departs');}
 await checkVocal('JackThreatGrowl');
 if(mode.includes('shot')){M.d.finishTyping();step(2,16.667,true);return{checks,info,speeds,shots:P.shots};}
 next();ok(M.d.full()==='!!!','Shared shocked reaction stays one line');next();
 ok(runUntil(()=>P.fireFrom),'Jack charges then launches a fireball');
 if(mode.includes('late-skip')){
  button(M.skip);step(4);
  ok(M.released&&P.closed&&P.personal.x>S.__chapterMap.config.Surface.right&&R.result.visible&&C.available('1-5'),'Skip during Fireball completes state and unlocks 1-5');
  return{checks,info,speeds,shots:P.shots};
 }
 ok(runUntil(()=>P.personal.knocked)&&P.personal.impact,'Fireball hits the private ship');
 ok(runUntil(()=>P.closed)&&P.personal.x>S.__chapterMap.config.Surface.right&&!P.personal.sprite.visible&&(!P.jack||!P.jack.body.visible),'Ship exits right and Jack returns before the portal finishes closing');
 ok(runUntil(()=>M.released)&&R.result.visible&&C.available('1-5')&&R.resultButtons[0].text.text==='NEXT STAGE'&&R.nextStageInfo.text.includes('1-5'),'Fade and Mission Complete unlock 1-5 after the cinematic');
 if(mode.includes('result-layout'))return typographyLayout();
 if(mode.includes('next-action')){
  button(R.resultButtons[0]);ok(C.active==='1-5'&&R.transition?.target===C.config.GameplayScene,'NEXT STAGE is clickable and starts Stage 1-5');
 }
 if(mode.includes('replay')){
  const enter=async name=>{
   for(let i=0;i<600;i++){
    step();const current=stack.getCurrentScene();
    if(current!==S&&current?.getName()===name){S=current;step(5);return;}
    await wait(8);
   }
   throw Error('Replay did not reach '+name);
  };
  button(R.resultButtons[1]);await enter('Levels');
  const levels=S.__levelsUI;levels.chooseChapter(1);levels.chooseLevel('1-4');step(3);
  button(levels.launch);await enter('Game Scene');
  ok(S.__outpost?.T===0&&S.__outpost?.plan?.departures.length===0,'Replay resets evacuation clock and ship departures');
  ok(G.__i18n.lang==='id'&&C.save.Completed['1-4'],'Replay preserves Indonesian language and saved completion');
 }
=======
 // From here Jack's new finale takes over (2026-12-14); tools/jack-story-qa.js --mode=4 covers it beat by beat. Here: it plays out and releases.
 if(mode.includes('late-skip')){step(60,33);for(let n=0;n<400&&!M.released;n++){if(M.skip?.visible)button(M.skip);else if(M.d.root.visible)button(M.d.skip);else step(1,33);}}
 else for(let n=0;n<9000&&!M.released;n++){if(M.d.root.visible)button(M.d.next);else step(1,33);}
 step(4);ok(M.released&&R.result.visible&&C.available('1-5')&&R.resultButtons[0].text.text.includes('THE RIFT COMMANDER'),'Jack\'s finale ends in Mission Complete and unlocks 1-5');
>>>>>>> f13e71e6c901d3436ef89ee69017f40fd29ee98a
 if(shared)await verifyReadAndReplay();
 return{checks,info,speeds,shots:P.shots,frames};
})()

