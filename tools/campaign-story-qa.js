// THE LAST STARLIGHT, Stage 1-1 "The Caldera Signal" (tools/campaign-story-runtime.js + CampaignConfig.Story) and the
// global features that came with it (EN/ID localization, hidden Chapter 5, stage soundtracks). Run with --levels --story:
// PrologueDone is seeded, every story record starts sealed. Fast-clear fixture hits only shorten combat.
//   python -B tools/balance-browser.py tools/campaign-story-qa.js validation/stage-1-1-story.json --levels --story
//   ... --mode=id        the same run in Bahasa Indonesia (rendered text checked, untranslated text reported)
//   ... --mode=shot-intro | shot-field | shot-refinery | shot-comms | shot-cinematic | shot-clear   stop there (screenshot)
(async()=>{
 const G=testGame,I=G.getInputManager(),checks=[],info={},wait=ms=>new Promise(r=>setTimeout(r,ms)),mode=globalThis.BALANCE_MODE||'full';let S=G.getSceneStack().getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' | '+JSON.stringify(info).slice(0,600));checks.push(m);},step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){G.getSceneStack().step(ms);I.onFrameEnded();}};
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
 ok(['Warden','Astra'].every(n=>{const a=M.actors[n],b=a.sprite.getBounds();return a.sprite.scale.y>=1.3&&b.height>=60&&Math.abs(a.x-M.hub.cx)<M.hub.rx-20;}),'both are drawn at a readable size inside the shield dome');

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
 ok(R.finished&&C.save.Completed['1-1'],'native victory on 1-1');ok(finalComms,'comms play before the final wave');
 // TEST A: wave 10/10 resolved -> the result must stay hidden through the cinematic and the dialogue.
 let resultEarly=false;const states=new Set();const watch=()=>{states.add(M.state);if(R.result.visible&&!M.released)resultEarly=true;};
 step(1);watch();step(2);watch();ok(M.phase==='cinematic'&&M.wisp&&!R.result.visible,'wave 10/10 cleared: the Nova Wisp cinematic plays, the result screen is not shown');
 info.wispFrom=M.stats.wispFrom;
 ok(S.getObjects('Enemy').length===0&&R.validVictory(),'the lingering Nova Wisp is scripted (not an Enemy: no targeting, reward or Lives)');
 ok(C.save.Story['Mission1-1']===true&&C.save.Story['story_emberfall_01_01']===true&&C.save.Story['Mission1-2']!==true&&C.save.Story['story_emberfall_01_02']!==true,'first clear unlocks the 1-1 story and "The Unknown Signal"; the 1-2 story stays sealed');
 ok(C.available('1-2'),'Stage 1-2 unlocks normally');
 if(shot('cinematic')){step(150);return{checks,mode};}
 const beats=new Set();let simT=0,minDuck=1;
 let wardenFront=false;for(let n=0;n<60*60&&M.phase==='cinematic';n++){step();watch();simT+=1/60;if(M.wisp)beats.add(M.wisp.beat);minDuck=Math.min(minDuck,A.storyDuck??1);if(Math.sign(M.actors.Warden.x-M.actors.Astra.x)===Math.sign(M.wisp?.x-M.actors.Astra.x||1)&&M.wisp?.beat==='rupture')wardenFront=true;}
 info.cinematic={seconds:+simT.toFixed(1),beats:[...beats],minDuck:+minDuck.toFixed(2)};
 ok(simT>=25&&simT<=40,'the cinematic lasts 25-40 s on its own ('+simT.toFixed(1)+' s)');
 ok(['linger','voice','gaze','rupture'].every(b=>beats.has(b))&&minDuck<.05,'cinematic beats: linger, the voice, it faces Astra, core rupture; the music falls to silence');
 ok(wardenFront,'at the rupture Warden steps in front of Astra');
 ok(M.phase==='ending'&&!M.wisp&&!R.result.visible&&def.Ending.length===6,'the wisp is cleaned up and the 6 post-stage lines follow, still before the result');
 for(let n=0;n<60&&M.phase==='ending';n++){watch();button(M.d.next);}
 step(2);
 ok(M.phase==='clear'&&M.big.text==='STAGE CLEAR'&&M.small.text==='WESTERN CALDERA GUARD POST SECURED','STAGE CLEAR / WESTERN CALDERA GUARD POST SECURED');
 if(mode==='id')ok(shown(M.big)==='STAGE SELESAI'&&shown(M.small)==='POS PENJAGAAN KALDERA BARAT AMAN','stage clear is drawn in Bahasa Indonesia');
 if(shot('clear')){step(30);return{checks,mode};}
 for(let n=0;n<400&&!R.result.visible;n++){step();watch();}ok(R.result.visible&&(A.storyDuck??1)>.9,'the existing result screen follows and the music is restored');
 info.states=[...states];ok(!resultEarly&&['STORY_CINEMATIC','POST_STAGE_DIALOGUE','STAGE_CLEAR_READY','STAGE_CLEAR_DISPLAYED'].every(x=>states.has(x)),'Mission Complete appears only after the last dialogue line (state order kept)');
 ok(Math.abs(M.actors.Warden.x-M.actors.Warden.hx)<2&&Math.abs(M.actors.Astra.x-M.actors.Astra.hx)<2,'Warden and Astra are back at their places');
 // ------------------------------------------------------------------ 8. TEST B: replays (the story is already seen on this device: the 2026-12-08 bug)
 const relaunch=async()=>{button(R.resultButtons[1]);await enter('Levels');S.__levelsUI.chooseLevel('1-1');step();button(S.__levelsUI.launch);await enter('Game Scene');R=S.__campaignRun;V=S.getVariables();M=S.__missionStory;step(10);};
 await relaunch();const saveText=()=>JSON.stringify({c:C.save.Completed,s:C.save.Story});const before=saveText();
 ok(M.phase==='card'&&!V.get('CampaignModal').getAsBoolean()&&!M.talk&&M.shieldOn,'replay: short title card, shield already up, no Refinery talk');
 // B1: every enemy of the final wave dies in the same frame (no "last enemy" was ever tracked), then SKIP.
 for(let loop=0;loop<80&&!R.finished;loop++){if(!V.get('WaveActive').getAsBoolean())R.pendingWave=true;step(3);clearWave();}
 step(3);ok(R.finished&&M.phase==='cinematic'&&M.wisp&&!R.result.visible,'replay with the story already seen still plays the cinematic before the result');
 info.replayWispFrom=M.stats.wispFrom;ok(['fallback','lastWisp','lastEnemy'].includes(M.stats.wispFrom)&&Math.hypot(M.wisp.x-M.hub.cx,M.wisp.y-M.hub.cy)>M.hub.rx+40,'all enemies dying at once still gives a safe wisp position (never inside the shield)');
 step(30);ok(M.skip.visible,'SKIP is offered');button(M.skip);step(2);
 ok(M.phase==='clear'&&!M.wisp&&M.stats.skipped&&!R.result.visible&&(A.storyDuck??1)<=1,'SKIP ends the cinematic state, removes the wisp and goes to STAGE CLEAR');
 for(let n=0;n<400&&!R.result.visible;n++)step();ok(R.result.visible&&M.released&&M.state==='STAGE_CLEAR_DISPLAYED','after SKIP the result screen follows (no softlock)');
 ok(saveText()===before,'replays and SKIP add no reward, completion or duplicate story record');
 // B2: the last enemy escapes into the Finish: one Life is lost once, the scene still plays, the wisp is not in the shield.
 await relaunch();const livesB=()=>V.get('Lives').getAsNumber();
 for(let loop=0;loop<80&&!R.finished;loop++){if(!V.get('WaveActive').getAsBoolean())R.pendingWave=true;step(3);
  if(V.get('Wave').getAsNumber()===last&&!R.finished){clearWave(true);const l0=livesB();for(let n=0;n<4000&&S.getObjects('Enemy').length;n++)step(1,33.3);step(3);info.escape={lost:l0-livesB(),hits:M.stats.shieldHits};}else clearWave();}
 step(3);ok(R.finished&&info.escape?.lost===1&&info.escape.hits===1&&M.phase==='cinematic'&&!R.result.visible,'an escaping last enemy costs one Life once; the cinematic still plays');
 info.escapeWispFrom=M.stats.wispFrom;ok(M.wisp&&Math.hypot(M.wisp.x-M.hub.cx,M.wisp.y-M.hub.cy)>M.hub.rx+40,'the escaped enemy does not put the wisp inside the shield (fallback on the road)');
 for(let n=0;n<60*60&&!M.released;n++){step();if(M.phase==='ending')button(M.d.next);if(R.result.visible&&!M.released){resultEarly=true;break;}}
 ok(!resultEarly&&M.released&&R.result.visible,'the scene and its dialogue complete, then the result follows');
 // ------------------------------------------------------------------ 9. Archives
 V.get('IndexOpen').setBoolean(true);step(3);const ix=S.__unitIndex;ix.category='Story';ix.renderKey=null;step(3);
 const entry=id=>ix.entries.find(e=>e.id===id);ok(['story_emberfall_01_01','field_emberfall_refinery','Mission1-1'].every(id=>entry(id)&&!entry(id).locked),'Archives: The Unknown Signal, the Refinery field note and the 1-1 story are open');
 ok(!ix.entries.some(e=>/joker|bloodline|fusion/i.test(e.name+' '+e.summary)),'records carry no Joker / bloodline / Fusion spoilers');
 V.get('IndexOpen').setBoolean(false);step(3);
 if(mode==='id'){const miss=L.report().missing;info.untranslated=miss.filter(m=>m.kind==='text').map(m=>m.text).slice(0,40);ok(!miss.some(m=>m.kind!=='text'),'every keyed text has an Indonesian translation');}
 ok(localStorage.getItem(L.storageKey)===(mode==='id'?'id':null),'the language choice is unchanged by play');
 return{checks,mode,info};
})()
