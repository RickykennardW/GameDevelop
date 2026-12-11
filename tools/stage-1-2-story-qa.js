// THE LAST STARLIGHT, Stage 1-2 "Whispers Beneath the Ash": map (route, landmarks, building room, enemy movement), story
// (intro + scanner, shield, comms, the observatory device finale, ending, records) and replays. Run with --levels --story:
// PrologueDone is seeded and every story record starts sealed; 1-1 is marked complete here so 1-2 is open.
// Fast-clear fixture hits only shorten combat; they never change waves, Gold, Lives or prices.
//   python -B tools/balance-browser.py tools/stage-1-2-story-qa.js validation/stage-1-2-story.json --levels --story
//   ... --mode=id                      the same run in Bahasa Indonesia
//   ... --mode=shot-intro | shot-field | shot-recording | shot-map | shot-clear   stop there (screenshot)
(async()=>{
 const G=testGame,I=G.getInputManager(),checks=[],info={},wait=ms=>new Promise(r=>setTimeout(r,ms)),mode=globalThis.BALANCE_MODE||'full';let S=G.getSceneStack().getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' | '+JSON.stringify(info).slice(0,700));checks.push(m);},step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){if(n>4)S.renderAndStep(ms,{skipDrawing:true});else G.getSceneStack().step(ms);I.onFrameEnded();}};
 const move=(x,y,layer='CampaignUI')=>{I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step();};
 const click=(x,y,layer='CampaignUI')=>{move(x,y,layer);I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step();};
 const button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 const enter=async name=>{const previous=S;for(let i=0;i<5000;i++){step();const c=G.getSceneStack().getCurrentScene();if(c&&c!==previous&&c.getName()===name)break;await wait(5);}S=G.getSceneStack().getCurrentScene();step(4);ok(S!==previous&&S?.getName()===name,'native transition reaches '+name);};
 const shot=name=>mode==='shot-'+name,shown=t=>t._text;
 const inspectExit=()=>{
  const M=S.__missionStory,world=S.getLayer(''),area=S.__towerShopUI.gameArea;
  const actors=Object.values(M.actors).filter(a=>a.sprite.visible);
  const feet=actors.map(a=>world.convertInverseCoords(a.x,a.y,0,[0,0]));
  const image=S.__chapterMap.config.ImageRect;
  const [left]=world.convertInverseCoords(image.x,image.y,0,[0,0]);
  const [right]=world.convertInverseCoords(image.x+image.w,image.y,0,[0,0]);
  const empty=Math.max(0,left,area.right-right)/area.right;
  ok(M.phase==='junctionExit'&&S.__cameraFocus.cave&&feet.length===2&&feet.every(([x,y])=>x>=0&&x<area.right&&y>=0&&y<area.bottom)&&empty<.15,'Exit camera retains both actors and limits empty sides at the current viewport');
  return{checks,viewport:[innerWidth,innerHeight],feet,empty,phase:M.phase};
 };
 if(mode==='exit-resize'&&S.__missionStory?.phase==='junctionExit'){step(8);return inspectExit();}
 step(4);const C=G.__campaign,L=G.__i18n,story=C.config.Story;
 if(mode==='id')ok(L.set('id')&&L.lang==='id','Bahasa Indonesia selected');
 C.save.Completed['1-1']=true;   // fixture: Stage 1-1 cleared, so 1-2 is open (Story records stay sealed)
 const saveStory0=JSON.stringify(C.save.Story);
 ok(!C.save.Story['Mission1-2']&&!C.save.Story['story_emberfall_01_02']&&C.available('1-2'),'1-2 is open and its story is still sealed');
 // ------------------------------------------------------------------ 1. intro: 11 lines, the scanner ping, the 2 shield lines
 const U=S.__levelsUI;U.chooseChapter(1);U.chooseLevel('1-2');step(2);button(U.launch);await enter('Game Scene');

 let R=S.__campaignRun,V=S.getVariables(),M=S.__missionStory,J=M.junction;step(5);
 ok(M.phase==='junctionWalk'&&M.def.Lines.length===3,'opening starts walking from the cave before dialogue');
 ok(J.percent===0&&!J.started&&V.get('Wave').getAsNumber()===0&&!R.canStart(1),'download and waves wait for the arrival');
 const actors=Object.values(M.actors),orig=actors.map(a=>({x:a.x,y:a.y}));
 ok(actors.every(a=>Math.hypot(a.x-a.hx,a.y-a.hy)>100),'actors arrive at the cave entrance');
 const skipArrival=buttonToUse=>{
  button(buttonToUse);step(12);
  ok(J.ready&&M.phase===''&&J.percent===0&&!J.started&&!S.__cameraFocus,'Skip arrival restores clean gameplay and zero progress');
  ok(actors.every(a=>a.x===J.home[a.name].x&&a.y===J.home[a.name].y&&!a.path.length&&a.sprite.visible),'Skip puts both sprites at their transmitter anchors');
  R.pendingWave=true;step(3);ok(V.get('Wave').getAsNumber()===1&&J.started,'native wave starts after arrival Skip');
  return{checks,mode};
 };
 let moved=0,leader=false,screenSamples=0,maxEmpty=0;
 const frame=()=>{
  const world=S.getLayer(''),view=S.__towerShopUI.gameArea,img=S.__chapterMap.config.ImageRect;
  const [left]=world.convertInverseCoords(img.x,img.y,0,[0,0]),[right]=world.convertInverseCoords(img.x+img.w,img.y,0,[0,0]);
  maxEmpty=Math.max(maxEmpty,Math.max(0,left,view.right-right)/view.right);
  for(const a of actors)if(a.sprite.visible){const [x,y]=world.convertInverseCoords(a.x,a.y,0,[0,0]);
   if(!(x>=0&&x<view.right&&y>=0&&y<view.bottom))throw Error('Actor outside gameplay viewport '+JSON.stringify({x,y,phase:M.phase,actor:a.name}));
   screenSamples++;
  }
 };
 if(mode==='intro-skip-early')return skipArrival(M.skip);
 for(let n=0;n<3000&&M.phase==='junctionWalk';n++){
  const before=actors.map(a=>({x:a.x,y:a.y}));step(1,33.333);frame();
  leader||=Math.hypot(M.actors.Warden.x-orig[0].x,M.actors.Warden.y-orig[0].y)>10&&M.actors.Astra.caveAlpha===0;
  for(const [i,a] of actors.entries())if(Math.hypot(a.x-before[i].x,a.y-before[i].y)>.01){moved++;
   if(a.x>M.cave.mouth.x+250&&!J.nav.segment(before[i],a))throw Error('Outside movement crossed a footprint '+JSON.stringify({x:a.x,y:a.y}));
  }
  if(mode==='intro-skip-mid'&&n===85||mode==='intro-skip-late'&&M.actors.Astra.path.length===1&&Math.hypot(M.actors.Astra.x-M.actors.Astra.hx,M.actors.Astra.y-M.actors.Astra.hy)<85)return skipArrival(M.skip);
 }
 ok(moved>0&&leader&&M.phase==='intro','Warden leads Astra to the transmitter before investigation');
 if(mode==='intro-skip-dialogue')return skipArrival(M.d.skip);
 for(let i=0;i<M.def.Lines.length;i++){step(4);ok(M.phase==='intro'&&M.i===i,'manual investigation '+i);M.d.finishTyping();button(M.d.next);}
 for(let i=0;i<M.def.Shield.length;i++){step(180);ok(M.i===i,'manual transmitter dialogue '+i);button(M.d.next);}
 step(2);ok(J.card.parent===M.u.root&&Math.abs(J.cardRect.x+J.cardRect.w/2-S.__towerShopUI.gameArea.right/2)<.1,'single screen-space card centered over gameplay');ok(J.ready&&!J.started&&J.percent===0&&M.shieldOn,'shield ready and download still zero before first wave');
 const types=[],spawned=R.spawned;R.spawned=(e,t,i)=>{types.push(t);spawned(e,t,i);};
 for(const wave of R.level.Waves){
  R.pendingWave=true;step(3);ok(J.started,'download starts on native wave');
  S.__waveManager.elapsed+=10000;step(2);
  for(const e of S.getObjects('Enemy'))S.__starCannon.deal(null,e,1e9);
  step(4);
  ok(V.get('LastRewardedWave').getAsNumber()===wave.Number,'wave resolves '+wave.Number);
  if(mode==='download-shot'&&wave.Number===4){await wait(800);step(3);return{checks,mode,percent:J.percent};}
  ok(J.percent===(wave.Number===R.level.Waves.length?100:Math.floor(wave.Number/R.level.Waves.length*100)),'download follows completed wave '+wave.Number);
 }
 ok(types.length===R.level.Waves.reduce((n,w)=>n+w.Enemies.Basic,0)&&types.every(t=>t==='Basic'),'all configured enemies are Nova Wisp');
 ok(R.finished&&J.percent===100&&!R.result.visible&&!C.save.Completed['1-2']&&!C.available('1-3'),'download completed, result and unlock wait for story');
 if(mode==='skip'){button(M.d.skip);step(2);ok(M.released&&C.available('1-3')&&!J.hud.visible,'Skip cleans and unlocks');return{checks,mode};}
 const progress=JSON.stringify([V.get('Money').getAsNumber(),V.get('Lives').getAsNumber(),R.killCount]);
 for(let i=0;i<M.def.Cinematic.length;i++){
  for(let n=0;n<500&&Object.values(M.actors).some(a=>a.path?.length);n++)step();
  if(mode==='tremor-shot'&&i===2){await wait(800);step(35);return{checks,mode,shake:J.shake};}
  if(i===2){step(3);ok(J.tremor&&J.shake>.5&&J.fx.geometry.graphicsData.length>12,'earthquake starts camera shake and falling-rock effects before dialogue advances');}
  step(240);ok(M.i===i&&M.phase==='cinematic','manual tremor line '+i);
  if(M.d.typing())button(M.d.next);button(M.d.next);
 }
 for(let i=0;i<M.def.Ending.length;i++){
  for(let n=0;n<500&&Object.values(M.actors).some(a=>a.path?.length);n++)step();
  step(240);ok(M.i===i&&M.phase==='ending','manual return-to-Command line '+i);
  if(M.d.typing())button(M.d.next);button(M.d.next);
 }
 let fade=false,WardenFirst=false;
 for(let n=0;n<3500&&!M.released;n++){
  step(1,33.333);if(M.phase==='junctionExit')frame();
  if(mode==='exit-resize'&&n===100)return inspectExit();
  if(mode==='exit-skip-mid'&&n===85||mode==='exit-skip-late'&&M.actors.Warden.caveCrossing){
   button(M.skip);step(6);ok(M.cave.departed&&actors.every(a=>a.caveAlpha===0&&!a.sprite.visible&&!a.path.length)&&!S.__cameraFocus&&R.result.visible&&C.available('1-3'),'Exit Skip snaps both actors to doorway and clears camera');
   return{checks,mode};
  }
  WardenFirst||=M.actors.Warden.caveAlpha===0&&M.actors.Astra.caveAlpha!==0;
  fade||=M.phase==='junctionFade'&&M.shade.geometry.graphicsData.some(s=>s.fillStyle?.alpha===1);
 }
 ok(WardenFirst&&maxEmpty<.27,'Both actors remain framed and Warden leaves first; measured max empty side fraction '+maxEmpty.toFixed(3));
 step(3);ok(fade&&M.released&&R.result.visible&&C.save.Completed['1-2']&&C.available('1-3'),'safe exit, fade, then result and unlock');
 ok(C.save.Story.story_emberfall_01_02&&J.completed&&!J.hud.visible,'The Great Tremor record and download completion saved, HUD cleaned');
 ok(progress===JSON.stringify([V.get('Money').getAsNumber(),V.get('Lives').getAsNumber(),R.killCount]),'story adds no extra kill income or damage');
 const stored=JSON.parse(localStorage.getItem(C.config.StorageKey));
 ok(stored.Completed['1-2']&&stored.Story['Mission1-2']&&stored.Story['story_emberfall_01_02'],'Completion and both Story Records persist in native storage');
 ok(shown(R.resultTitle)===(mode==='id'?'MISI SELESAI':'MISSION COMPLETE'),'Mission Complete uses the selected language');
 button(R.resultButtons[2]);await enter('MainMenu');
 ok(J.card.destroyed&&!S.__missionStory?.junction,'Returning to Main Menu destroys the download card');
 return{checks,mode,download:J.percent,spawned:types.length,moved,screenSamples,maxEmpty};
})()
