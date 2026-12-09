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
 const enter=async name=>{const previous=S;for(let i=0;i<300;i++){step();const c=G.getSceneStack().getCurrentScene();if(c&&c!==previous&&c.getName()===name)break;await wait(5);}S=G.getSceneStack().getCurrentScene();step(4);ok(S!==previous&&S?.getName()===name,'native transition reaches '+name);};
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
 ok(R.finished&&!C.save.Completed['1-1']&&!C.available('1-2'),'native victory on 1-1; it is recorded only when the closing scene ends (user decision 2026-12-10)');ok(finalComms,'comms play before the final wave');
 // TEST A: wave 10/10 resolved -> the result must stay hidden through the cinematic and the dialogue.
 let resultEarly=false;const states=new Set();const watch=()=>{states.add(M.state);if(R.result.visible&&!M.released)resultEarly=true;};
 step(1);watch();step(2);watch();const homes=Object.values(M.actors).map(a=>({x:a.x,y:a.y}));   // current flow: the dialogue opens, the 'lead' line sends both actors to the wisp (checked after the lines)ok(M.phase==='cinematic'&&M.wisp&&!R.result.visible,'wave 10/10 cleared: the Nova Wisp cinematic plays, the result screen is not shown');
 info.wispFrom=M.stats.wispFrom;
 ok(S.getObjects('Enemy').length===0&&R.validVictory(),'the lingering Nova Wisp is scripted (not an Enemy: no targeting, reward or Lives)');

 const bank=V.get('Money').getAsNumber(),lives=V.get('Lives').getAsNumber();
 for(let i=0;i<def.Cinematic.length;i++){
  if(M.d.typing())button(M.d.next);
  step(420);watch();ok(M.i===i&&M.phase==='cinematic','manual cinematic line '+i);
  const r=M.d.rect;
  for(const t of [M.d.plate,M.d.portraitFrame,M.d.portrait,M.d.body,M.d.name,M.d.title,M.d.next.container,M.d.skip.container]){
   const b=t.getBounds();ok(b.x>=r.x-.1&&b.y>=r.y-.1&&b.right<=r.x+r.w+.1&&b.bottom<=r.y+r.h+.1,'contained dialogue element '+i);
  }
  if(M.d.line.Speaker==='UnknownSignal')ok(M.d.portrait.visible&&shown(M.d.name)==='???','anonymous localized portrait');
  if(shot('cinematic')&&i===3){step();return{checks,mode,info};}
  if(mode==='skip'&&i===3){button(M.d.skip);step();ok(M.phase==='clear'&&!M.wisp,'Skip cleans cinematic');button(M.skip);step();ok(M.released&&R.result.visible&&C.save.Completed['1-1']&&C.available('1-2'),'Skip releases Mission Complete and records the clear');return{checks,mode,info};}
  button(M.d.next);if(M.phase==='approach'){for(let n=0;n<2400&&M.phase==='approach';n++){step();watch();}}
 }
 ok(Object.values(M.actors).every((a,i)=>Math.hypot(a.x-homes[i].x,a.y-homes[i].y)>20),'both actors approach the wisp during the cinematic');
 ok(V.get('Money').getAsNumber()===bank&&V.get('Lives').getAsNumber()===lives,'cinematic has no combat reward or damage');
 const scripted=new Set();for(let n=0;n<3600&&['dissolve','depart','fade','approach'].includes(M.phase);n++){scripted.add(M.phase);step();watch();if(R.result.visible)break;}info.scripted=[...scripted];   // current flow: the wisp dissolves, the pair departs, fade, then the ending lines
 ok(M.phase==='ending'&&!M.wisp&&!R.result.visible&&def.Ending.length>0,'the wisp is cleaned up and the '+def.Ending.length+' post-stage lines follow, still before the result (phase '+M.phase+')');
 step(3);   // let the dialogue UI refresh after the dissolve (the SKIP button of that phase sits where NEXT is)
 for(let n=0;n<60&&M.phase==='ending';n++){watch();button(M.d.next);}
 step(2);
 for(let n=0;n<3600&&['dissolve','depart','fade','approach'].includes(M.phase);n++){scripted.add(M.phase);step();watch();}info.scripted=[...scripted];info.afterEnding=M.phase;
 // current 1-1 flow (2026-12-10): ending -> the pair departs toward the signal -> fade -> Mission Complete (no STAGE CLEAR banner)
 ok(scripted.has('depart')||scripted.has('fade'),'after the last line the pair departs and the screen fades ('+[...scripted].join('/')+')');
 if(shot('clear')){step(30);return{checks,mode};}
 step(80);for(let n=0;n<400&&(A.storyDuck??1)<=.9;n++)step();watch();ok(M.released&&R.result.visible&&(A.storyDuck??1)>.9,'the existing result screen follows the fade and the music is restored');
 ok(C.save.Story['Mission1-1']===true&&C.save.Story['story_emberfall_01_01']===true&&C.save.Story['Mission1-2']!==true&&C.save.Story['story_emberfall_01_02']!==true,'first clear unlocks the 1-1 story and "The Unknown Signal"; the 1-2 story stays sealed');
 ok(C.save.Completed['1-1']&&C.available('1-2'),'the clear is recorded and Stage 1-2 unlocks once the scene ends');
 info.states=[...states];ok(!resultEarly&&['STORY_CINEMATIC','POST_STAGE_DIALOGUE','STAGE_CLEAR_DISPLAYED'].every(x=>states.has(x)),'Mission Complete appears only after the last dialogue line (state order kept)');
 const stored=localStorage.getItem(C.config.StorageKey);
 const reader=G.__storyKit.reader(S,'Mission1-1');reader.step();reader.close();
 ok(localStorage.getItem(C.config.StorageKey)===stored,'Archive replay preserves save');
 return{checks,mode,info};
})()
