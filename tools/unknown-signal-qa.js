// THE LAST STARLIGHT, Stage 1-1 "The Caldera Signal" (tools/campaign-story-runtime.js + CampaignConfig.Story) and the
// global features that came with it (EN/ID localization, hidden Chapter 5, stage soundtracks). Run with --levels --story:
// PrologueDone is seeded, every story record starts sealed. Fast-clear fixture hits only shorten combat.
//   python -B tools/balance-browser.py tools/campaign-story-qa.js validation/stage-1-1-story.json --levels --story
//   ... --mode=id        the same run in Bahasa Indonesia (rendered text checked, untranslated text reported)
//   ... --mode=shot-intro | shot-field | shot-refinery | shot-comms | shot-cinematic | shot-clear   stop there (screenshot)
(async()=>{
 const G=testGame,I=G.getInputManager(),checks=[],info={},wait=ms=>new Promise(r=>setTimeout(r,ms)),mode=globalThis.BALANCE_MODE||'full';let S=G.getSceneStack().getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' | '+JSON.stringify(info).slice(0,600));checks.push(m);},step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){if(n>4)G.getSceneStack().getCurrentScene()?.renderAndStep(ms,{skipDrawing:true});else G.getSceneStack().step(ms);I.onFrameEnded();}};
 const move=(x,y,layer='CampaignUI')=>{I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step();};
 const click=(x,y,layer='CampaignUI')=>{move(x,y,layer);I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step();};
 const button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 const enter=async name=>{const previous=S;for(let i=0;i<5000;i++){step();const c=G.getSceneStack().getCurrentScene();if(c&&c!==previous&&c.getName()===name)break;await wait(5);}S=G.getSceneStack().getCurrentScene();step(4);ok(S!==previous&&S?.getName()===name,'native transition reaches '+name);};
 const shot=name=>mode==='shot-'+name,shown=t=>t._text;   // what PIXI draws (t.text returns the English source)
 step(4);const C=G.__campaign,L=G.__i18n,story=C.config.Story;
 // ------------------------------------------------------------------ 1. language: default English, persisted apart from the campaign save
 ok(L&&L.lang==='en'&&!localStorage.getItem(L.storageKey),'a new player starts in English (no language stored yet)');
 const save0=localStorage.getItem(C.config.StorageKey);
 if(mode==='id'){ok(L.set('id')&&L.lang==='id'&&localStorage.getItem(L.storageKey)==='id','choosing Bahasa Indonesia is stored as language = "id"');ok(localStorage.getItem(C.config.StorageKey)===save0,'changing language never touches the campaign save');}
 ok(L.t('story.emberfall_01_01.lines_01').startsWith(mode==='id'?'Selamat pagi, Tukang Tidur!':'Good morning, sleepyhead.'),'keyed story text follows the language');
 ok(L.tr('Need 450 More Gold')===(mode==='id'?'Butuh 450 Gold Lagi':'Need 450 More Gold'),'dynamic values survive translation ("Need {amount} More Gold")');
 // ------------------------------------------------------------------ 2. Chapter 5 hidden
 const U=S.__levelsUI;step(2);ok(!C.chapterVisible(5)&&C.chapterVisible(4)&&!C.available('5-1'),'Chapter 5 is hidden and not launchable');
 ok(U.tabs.filter(b=>b.container.visible).length===4&&!U.tabs.find(b=>b.chapterId===5).container.visible,'the chapter selection shows exactly four chapter cards');
 ok(C.config.Levels.filter(l=>l.Chapter===5).length===5,'Chapter 5 data is kept for the later reveal');
 C.devOpen=true;ok(C.chapterVisible(5),'DEV access can open Chapter 5 for the session');C.devOpen=false;step(2);
 // ------------------------------------------------------------------ 3. Stage 1-1 intro on first launch
 U.chooseLevel('1-1');step();button(U.launch);await enter('Game Scene');
 let R=S.__campaignRun,V=S.getVariables(),M=S.__missionStory;step(30);await wait(300);step(2);
 const def=M.def;ok(M.phase==='intro'&&M.d.root.visible&&M.title.text==='THE CALDERA SIGNAL'&&def.Lines.length===8,'first launch plays the 8-line pre-stage dialogue');
 if(mode==='id')ok(shown(M.title)==='SINYAL DARI KALDERA'&&M.d.full().startsWith('Selamat pagi'),'the intro is drawn in Bahasa Indonesia');
 ok(V.get('CampaignModal').getAsBoolean()&&V.get('Wave').getAsNumber()===0,'the intro is modal and no wave starts under it');
 ok(M.actors.Warden.sprite.parent&&M.actors.Astra.sprite.visible&&M.actors.Warden.sprite.texture.width>1,'Warden and Astra are on the battlefield');
 if(shot('intro')){step(60);return{checks,mode};}
 for(let n=0;n<60&&M.phase==='intro';n++)button(M.d.next);
 ok(M.phase==='shield'&&def.Shield.length===5,'arrival at the relay: the 5 shield lines follow');
 for(let n=0;n<40&&M.phase==='shield';n++){button(M.d.next);step(2);}
 ok(M.phase===''&&M.shieldOn&&!V.get('CampaignModal').getAsBoolean(),'the Celestial Defense Shield is up and control returns');
 // ------------------------------------------------------------------ 4. field: route, hub at the relay, characters inside its blocking hull
 const pts=S.__chapterMap.config.Points,end=pts.at(-1);let len=0,turns=0;for(let i=1;i<pts.length;i++)len+=Math.hypot(pts[i].X-pts[i-1].X,pts[i].Y-pts[i-1].Y);
 for(let i=1;i<pts.length-1;i++){const a=Math.atan2(pts[i].Y-pts[i-1].Y,pts[i].X-pts[i-1].X),b=Math.atan2(pts[i+1].Y-pts[i].Y,pts[i+1].X-pts[i].X);let d=Math.abs(b-a);if(d>Math.PI)d=2*Math.PI-d;if(d>.5)turns++;}
 info.route={length:Math.round(len),points:pts.length};ok(len>5300&&len<6200,'1-1 route is about 75% of the old 7687 px ('+Math.round(len)+' px)');
 const P=S.__freePlacement;ok(['Warden','Astra'].every(n=>!P.validate('StarCannonTower',M.actors[n].x,M.actors[n].y,{cost:0}).valid),'no tower can be placed on Warden or Astra (the shield dome blocks building)');
 ok(Math.hypot(M.hub.x-end.X,M.hub.y-end.Y)<90,'Warden and Astra stand at the Finish (the route end)');
 // TEST C (2026-12-08): the large relay structure is gone; the Finish point and its hidden marker are unchanged.
 const kindOf=o=>o.getVariables().get('Kind').getAsString();
 ok(!S.getObjects('Ground_Decoration').some(o=>kindOf(o)==='RouteBase'||/GUARDPOST_RELAY|ENV_BASE/.test(o.getAnimationName?.()||''))&&!S.__chapterMap.config.RouteEnds.Base,'the large relay / bastion structure is removed from the 1-1 battlefield');
 const bm=S.getObjects('BaseMarker')[0];ok(bm&&bm.isHidden()&&bm.getCenterXInScene()===end.X&&bm.getCenterYInScene()===end.Y&&V.get('MonsterPathPoints').toJSObject().at(-1).X===end.X,'the Finish endpoint (path end + BaseMarker, now hidden: no crystal structure) is unchanged');
 ok(['Warden','Astra'].every(n=>!P.pathOverlaps(M.actors[n].x,M.actors[n].y,8)),'Warden and Astra do not stand on the enemy road');
 ok(['Warden','Astra'].every(n=>{const a=M.actors[n],b=a.sprite.getBounds();return a.sprite.scale.y>=1.3&&b.height>=100*S.getLayer('').getCameraZoom()&&Math.abs(a.x-M.hub.cx)<M.hub.rx-20;}),'both are drawn at a readable size inside the shield dome');

 if(shot('field')){step(90);return{checks,mode};}
 // ------------------------------------------------------------------ 5. Refinery introduction: non-blocking, nothing bought, re-readable note
 const ref=S.__refinery,ro=M.refineryObject(),gold0=V.get('Money').getAsNumber();
 ok(M.talk&&M.d.root.visible&&M.talk.guide&&!V.get('CampaignModal').getAsBoolean()&&def.Refinery.length===9,'the 9-line Refinery talk starts with a highlight and does not pause the game');
 ok(C.save.Story[def.RefineryRecord]===true,'the Refinery field note is unlocked in the Archives');
 ok(ref.nextCost(ref.site(ro))===300&&ref.income(1)===60,'Refinery economy kept: Restore 300 / 60 Gold per wave');
 if(shot('refinery')){step(40);return{checks,mode};}
 for(let n=0;n<4;n++)button(M.d.next);ok(M.talk&&M.talk.i>=1,'the talk advances line by line');
 const g=ref.geo(ro);click(g.fx,g.fy,'');step(3);
 ok(V.get('SelectedObstacleId').getAsNumber()===ro.getUniqueId()&&!M.talk.guide,'selecting the Refinery opens its panel and ends the highlight');
 ok(V.get('Money').getAsNumber()===gold0&&ref.site(ro).tier===0,'nothing is bought for the player');
 for(let n=0;n<30&&M.talk;n++)button(M.d.next);ok(!M.talk&&!V.get('CampaignUIConsumesClick').getAsBoolean(),'the talk ends and input is free (no softlock)');
 V.get('SelectedObstacleId').setNumber(0);step(3);
 // ------------------------------------------------------------------ 6. comms and shield impacts during a real wave (no towers: every enemy leaks)
 const A=S.__audio;ok(A.config.LevelMusic?.['1-1']==='CalderaSignal'&&A.config.LevelMusic?.['P-1']==='WarmBeginning'&&A.desired==='CalderaSignal','Stage 1-1 requests The Caldera Signal (the Prologue uses A Warm Beginning)');
 R.pendingWave=true;step(3);ok(V.get('Wave').getAsNumber()===1,'wave 1 starts');step(40);
 ok(M.c.visible&&M.comm?.Wave===1&&!V.get('CampaignModal').getAsBoolean()&&!V.get('CampaignUIConsumesClick').getAsBoolean(),'early-wave comms show without pausing or taking input');
 const {W,H}=R.screen(),mapW=S.__towerShopUI?.gameArea?.sidebarX||S.__towerShopUI?.sidebarX||W,cb=M.c.getBounds();const hs=S.getLayer('').convertInverseCoords(M.hub.cx,M.hub.cy,0,[0,0]);ok(cb.y>H*.5&&cb.x+cb.width<=mapW&&(hs[0]<cb.x||hs[0]>cb.x+cb.width),'comms sit low, clear of the shop sidebar and of Warden and Astra');
 if(shot('comms'))return{checks,mode};
 const lives0=V.get('Lives').getAsNumber(),drops=[];let leaked=0,overlap=false,prevLives=lives0;
 for(let n=0;n<6000&&(V.get('WaveActive').getAsBoolean()||S.getObjects('Enemy').length);n++){step(1,33.3);
  const lv=V.get('Lives').getAsNumber();if(lv<prevLives){leaked++;drops.push({frame:n,lost:prevLives-lv,hits:M.stats.shieldHits,phase:M.phase,finished:R.finished,wave:V.get('Wave').getAsNumber()});}prevLives=lv;
  if(M.c.visible&&(S.__monsterDiscovery?.active||V.get('IndexOpen').getAsBoolean()||V.get('FusionActive').getAsBoolean()))overlap=true;}
 step(2);   // the shield reacts on the frame after the Lives change (event order)
 const lost=lives0-V.get('Lives').getAsNumber();info.leak={leaked,lost,shieldHits:M.stats.shieldHits,sightings:M.stats.sightings,comms:M.stats.comms,drops};
 ok(leaked>0&&lost===leaked&&M.stats.shieldHits===lost,'each leak costs exactly one Life and flashes the shield once ('+leaked+' leaks)');delete info.leak.drops;
 ok(M.stats.sightings.includes('NovaWisp')&&!overlap,'the first Nova Wisp sighting gets its comms, never on top of Discovery / Archives / Fusion');
 // ------------------------------------------------------------------ 7. clear the stage, final-wave comms, cinematic
 const clearWave=(keepOne=false)=>{const Wm=S.__waveManager;Wm.elapsed+=10000;step();const list=S.getObjects('Enemy');for(const e of (keepOne?list.slice(1):list))S.__starCannon.deal(null,e,1e9);step();for(const e of S.getObjects('Enemy').slice())if(e.getBehavior('Health').IsDead()&&e.getVariables().get('RewardPaid').getAsBoolean())e.deleteFromScene();for(const n of ['NovaWispDeathVisual','HoundDeathVisual'])for(const e of S.getObjects(n).slice())e.deleteFromScene();step(3);};
 V.get('Lives').setNumber(Math.max(V.get('Lives').getAsNumber(),5));M.lives=V.get('Lives').getAsNumber();
 const last=R.level.Waves.length;let finalComms=false;
 for(let loop=0;loop<80&&!R.finished;loop++){if(!V.get('WaveActive').getAsBoolean())R.pendingWave=true;step(3);
  if(V.get('Wave').getAsNumber()===last&&!R.finished){clearWave(true);step(10);clearWave();}else clearWave();
  if(V.get('Wave').getAsNumber()===last-1&&!V.get('WaveActive').getAsBoolean()&&!finalComms){for(let n=0;n<900&&!finalComms;n++){step();finalComms=M.comm?.BeforeWave===last&&M.c.visible;}}}

 ok(R.finished&&!C.save.Completed['1-1']&&!C.available('1-2'),'progress waits for cinematic');
 ok(M.phase==='cinematic'&&M.i===0&&M.wisp,'first dialogue starts at the Finish');
 const wisp=M.wisp,highlight=wisp.highlight;
 let highlightDestroyed=false;
 const destroy=highlight.destroy.bind(highlight);
 highlight.destroy=()=>{highlightDestroyed=true;destroy();};
 const noDark=()=>!M.spot.geometry.graphicsData.length&&!M.shade.geometry.graphicsData.length;
 step(4);
 ok(noDark()&&wisp.rim.filters[0]===highlight&&wisp.body.texture.valid&&wisp.body.tint===0xffffff&&wisp.rim.alpha>.65,'Only the colored Nova Wisp receives the white alpha outline; no screen overlay');
 const strength=wisp.rim.alpha;
 step(24);
 ok(Math.abs(wisp.rim.alpha-strength)>.01&&wisp.dust.geometry.graphicsData.length===7&&S.__cameraFocus.subjects.includes(wisp),'The outline pulses, seven motes follow the Wisp and the camera includes it');
 const lightingShot=()=>{
  M.d.finishTyping();step(3);
  const screen=S.getLayer('').convertInverseCoords(wisp.x,wisp.y,0,[0,0]);
  const [x,y]=screen,r=M.d.rect,view=S.__towerShopUI.gameArea;
  ok(x>0&&x<view.right&&y>0&&y<view.bottom&&(x<r.x||x>r.x+r.w||y<r.y||y>r.y+r.h),'The Wisp is visible outside the dialogue panel');
  return{checks,mode,screen,dialogue:r};
 };
 if(mode==='shot-highlight')return lightingShot();
 const atCave=()=>M.cave.departed&&Object.values(M.actors).every(a=>
  a.caveAlpha===0&&!a.sprite.visible&&!a.path.length&&Math.hypot(a.x-M.cave.inside.x,a.y-M.cave.inside.y)<.01);
 const checkSkip=()=>{step(180);ok(highlightDestroyed&&wisp.c.destroyed&&atCave()&&!S.__cameraFocus&&R.result.visible,'Skip applies both hidden cave anchors and cancels movement and camera');};
 const waitMotion=()=>{for(let n=0;n<2400&&(M.phase==='approach'||Object.values(M.actors).some(a=>a.path?.length));n++)step();};
 const frozen=JSON.stringify([V.get('Money').getAsNumber(),V.get('Lives').getAsNumber(),R.killCount]);
 for(let i=0;i<def.Cinematic.length;i++){
  waitMotion();ok(M.i===i&&M.phase==='cinematic','line order '+i);
  if(i===6){
   step(10);
   ok(noDark()&&wisp.corruption>0&&wisp.corruption<1&&wisp.rim.alpha>0&&wisp.red.alpha>0,'White light cross-fades locally into the violet/red corruption');
  }
  step(360);ok(M.i===i&&!R.result.visible&&noDark(),'manual dialogue without a screen overlay '+i);
  if(i===8){
   ok(wisp.rim.alpha===0&&wisp.body.tint!==0xffffff&&wisp.red.alpha>0,'Corruption fully replaces the white highlight');
   if(mode==='shot-corruption')return lightingShot();
  }
  if(M.d.typing())button(M.d.next);
  if(i===8)ok(M.d.name.text==='???'&&M.d.full()===(mode==='id'?'Aku menemukanmu.':'I found you.'),'one anonymous message');
  if(mode==='skip'&&i===8){button(M.d.skip);step(3);ok(M.released&&R.result.visible&&C.available('1-2')&&!M.wisp,'Skip cleans and commits');checkSkip();return{checks,mode};}
  button(M.d.next);
 }
 ok(M.phase==='dissolve'&&!R.result.visible,'challenge followed by Wisp rupture');
 for(let n=0;n<300&&M.phase==='dissolve';n++)step();
 ok(M.phase==='ending'&&!M.wisp&&highlightDestroyed&&wisp.c.destroyed,'Particle breakup and local filter clean up before aftermath');
 for(let i=0;i<def.Ending.length;i++){waitMotion();step(360);ok(M.i===i&&M.phase==='ending','manual aftermath '+i);
 if(i===0){ok(M.detector&&M.detectorAge>0&&S.__cameraFocus.cave,'Astra detector pulses and camera follows');if(mode==='shot'){step();return{checks,mode};}
 if(mode==='skip-detector'){button(M.d.skip);step(3);ok(M.released&&!M.detector&&!M.source&&!S.__cameraFocus&&R.result.visible,'Skip clears detector, camera and cinematic before result');checkSkip();return{checks,mode};}}
 if(i===1)ok(M.lookSource,'Warden investigates the signal');
if(M.d.typing())button(M.d.next);button(M.d.next);}
 let fade=false,leader=false;
 for(let n=0;n<2400&&!M.released;n++){
  step();
  if(mode==='shot-door'&&M.actors.Warden.caveAlpha===0){step();return{checks,mode};}
  if(mode==='skip-walk'&&n===100||mode==='skip-door'&&M.actors.Warden.caveCrossing){
   button(M.skip);checkSkip();return{checks,mode};
  }
  leader||=M.actors.Warden.caveAlpha===0&&M.actors.Astra.caveAlpha!==0;
  fade||=M.phase==='fade'&&M.shade.geometry.graphicsData.some(s=>s.fillStyle?.alpha===1);
 }
 step(3);
 const spawn=S.getObjects('SpawnMarker')[0];
 ok(M.cave.mouth.x===spawn.getCenterXInScene()&&M.cave.mouth.y===spawn.getCenterYInScene(),'Cave mouth is the original Enemy Spawn');
 ok(atCave()&&leader&&fade&&!M.destination&&M.released&&R.result.visible&&C.available('1-2'),'Warden enters first, then Astra; black fade precedes result without destination overlay');
 ok(C.save.Story['Mission1-1']&&C.save.Story.story_emberfall_01_01,'story records saved at completion');
 ok(frozen===JSON.stringify([V.get('Money').getAsNumber(),V.get('Lives').getAsNumber(),R.killCount]),'no extra combat rewards or Life changes');
 ok(def.Cinematic.filter(l=>l.Speaker==='UnknownSignal').length===1,'villain speaks once');
 return{checks,mode};
})()
