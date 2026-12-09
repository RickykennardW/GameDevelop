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
 step(4);const C=G.__campaign,L=G.__i18n,story=C.config.Story;
 if(mode==='id')ok(L.set('id')&&L.lang==='id','Bahasa Indonesia selected');
 C.save.Completed['1-1']=true;   // fixture: Stage 1-1 cleared, so 1-2 is open (Story records stay sealed)
 const saveStory0=JSON.stringify(C.save.Story);
 ok(!C.save.Story['Mission1-2']&&!C.save.Story['story_emberfall_01_02']&&C.available('1-2'),'1-2 is open and its story is still sealed');
 // ------------------------------------------------------------------ 1. intro: 11 lines, the scanner ping, the 2 shield lines
 const U=S.__levelsUI;U.chooseChapter(1);U.chooseLevel('1-2');step(2);button(U.launch);await enter('Game Scene');

 let R=S.__campaignRun,V=S.getVariables(),M=S.__missionStory,J=M.junction;step(5);
 ok(M.phase==='intro'&&M.def.Lines.length===3,'three arrival lines');
 ok(J.percent===0&&!J.started&&V.get('Wave').getAsNumber()===0,'download idle during intro');
 const distance=Object.values(M.actors).map(a=>Math.hypot(a.x-a.hx,a.y-a.hy));
 ok(distance.every(d=>d>100),'actors arrive at entrance');
 for(let n=0;n<12&&M.phase==='intro';n++)button(M.d.next);
 ok(M.phase==='junctionWalk','Warden and Astra start safe arrival walk');
 if(mode==='intro-skip'){step();button(M.skip);step(3);ok(J.ready&&!J.done&&M.phase===''&&J.percent===0,'Skip arrival leaves clean gameplay state');R.pendingWave=true;step(3);ok(V.get('Wave').getAsNumber()===1&&J.started,'wave starts after intro Skip');return{checks,mode};}
 let moved=0;
 for(let n=0;n<3000&&M.phase==='junctionWalk';n++){
  const before=Object.values(M.actors).map(a=>({x:a.x,y:a.y}));step();
  Object.values(M.actors).forEach((a,i)=>{if(Math.hypot(a.x-before[i].x,a.y-before[i].y)>.01){moved++;ok(J.nav.segment(before[i],a),'movement swept footprint safe');}});
 }
 ok(moved>0&&M.phase==='shield','actors reach transmitter without softlock');
 for(let i=0;i<M.def.Shield.length;i++){step(180);ok(M.i===i,'manual transmitter dialogue '+i);button(M.d.next);}
 step(2);ok(J.ready&&!J.started&&J.percent===0&&M.shieldOn,'shield ready and download still zero before first wave');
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
  step(240);ok(M.i===i&&M.phase==='cinematic','manual tremor line '+i);
  if(i===2)ok(J.tremor&&J.fx.geometry.graphicsData.length>0,'tremor effects active');
  if(M.d.typing())button(M.d.next);button(M.d.next);
 }
 for(let i=0;i<M.def.Ending.length;i++){
  for(let n=0;n<500&&Object.values(M.actors).some(a=>a.path?.length);n++)step();
  step(240);ok(M.i===i&&M.phase==='ending','manual return-to-Command line '+i);
  if(M.d.typing())button(M.d.next);button(M.d.next);
 }
 let fade=false;for(let n=0;n<3500&&!M.released;n++){step();fade||=M.phase==='junctionFade';}
 step(3);ok(fade&&M.released&&R.result.visible&&C.save.Completed['1-2']&&C.available('1-3'),'safe exit, fade, then result and unlock');
 ok(C.save.Story.story_emberfall_01_02&&J.completed&&!J.hud.visible,'The Great Tremor record and download completion saved, HUD cleaned');
 ok(progress===JSON.stringify([V.get('Money').getAsNumber(),V.get('Lives').getAsNumber(),R.killCount]),'story adds no extra kill income or damage');
 return{checks,mode,download:J.percent,spawned:types.length};
})()
