// JACK, THE UNDEAD COMMANDER in real gameplay (Stage 1-5 boss wave through the native Levels launch, wave manager and spawner):
// arrival through the vertical portal, pixel sheets and glow, walking, fireball (staggered tower), Undead Hound Summon (two packs
// of ten, one second apart, places clear of towers, cooldown after the last hound, frozen by pause, cancelled by his death), fury,
// hits, defeat (he kneels and stays), Gold, Lives, Monster Index, sounds.
//   python -B tools/balance-browser.py tools/jack-boss-qa.js validation/jack-boss-qa.json --levels [--mode=full-shot]
(async()=>{
 const G=testGame,I=G.getInputManager(),checks=[],info={},shots={},wait=ms=>new Promise(r=>setTimeout(r,ms)),mode=globalThis.BALANCE_MODE||'full';let S=G.getSceneStack().getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' | '+JSON.stringify(info).slice(-1600));checks.push(m);},step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){G.getSceneStack().step(ms);I.onFrameEnded();}};
 const click=(x,y,layer='CampaignUI')=>{I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step();I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step();};
 const button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 const enter=async name=>{const old=S;for(let i=0;i<400;i++){step();const c=G.getSceneStack().getCurrentScene();if(c&&c!==old&&c.getName()===name)break;await wait(5);}S=G.getSceneStack().getCurrentScene();step(4);ok(S!==old&&S.getName()===name,'native transition reaches '+name);};
 const layout=()=>{
  const run=S.__campaignRun,dev=S.__devCheats.geometry().button,{display}=run.screen(),rect=run.jackBarRect,shop=S.__towerShopUI.gameArea.right;
  step(3);
  ok(rect.x+rect.w<=shop-19/display,'boss panel preserves the Tower Shop margin');
  const toast=S.__monsterDiscovery.geometry();
  ok(rect.x>=toast.x+toast.w||rect.x+rect.w<=toast.x||rect.y>=toast.y+toast.h||rect.y+rect.h<=toast.y,'discovery notifications clear the boss panel');
  if(rect.inline)ok(Math.abs((rect.x-dev.x-dev.w)*display-12)<.7&&Math.abs(rect.y-dev.y)<1,'boss panel starts 12 px to the right of DEV');
  else ok(rect.y>=dev.y+dev.h,'narrow panel fits below HUD without overlap');
  ok(run.bossHealth.text.includes('50,000')||run.bossHealth.text.includes('50.000'),'50,000 max HP appears in localized text');
  for(const t of [run.bossName,run.bossHealth,run.bossHint]){
   const b=t.getBounds();ok(b.x>=rect.x-1&&b.right<=rect.x+rect.w+1&&b.y>=rect.y-1&&b.bottom<=rect.y+rect.h+1,'boss text stays inside the panel');
  }
  info.layout={...rect,display,shop,dev};
  return {checks,mode,info};
 };
 if(mode.includes('layout')&&S.__campaignRun?.boss){step(5);return layout();}
 step(4);const C=G.__campaign;if(mode.includes('-id'))G.__i18n.set('id');C.save.PrologueDone=true;C.save.Completed=Object.fromEntries(C.config.Levels.filter(l=>l.Index<5).map(l=>[l.Id,true]));C.persist();
 const U=S.__levelsUI;U.chooseChapter(1);U.chooseLevel('1-5');step(3);button(U.launch);await enter('Game Scene');await wait(400);step(6);
 const R=S.__campaignRun,V=S.getVariables(),J=S.__jack,X=S.__rift,cfg=J.config,HS=cfg.HoundSummon,AT=cfg.Attack,last=R.level.Waves.length,IM=G.getImageManager(),P=S.__freePlacement;
 const shot=name=>{if(!mode.includes('shot'))return;const e=R.boss?.enemy,cam=S.getLayer(''),z=cam.getCameraZoom(),x=cam.getCameraX(),y=cam.getCameraY();if(e){cam.setCameraZoom(1.25);cam.setCameraX(e.getCenterXInScene()+60);cam.setCameraY(e.getCenterYInScene()+40);}G.getRenderer().getPIXIRenderer().render(S.getRenderer().getPIXIContainer());const c=G.getRenderer().getCanvas(),o=document.createElement('canvas');o.width=960;o.height=Math.round(960*c.height/c.width);o.getContext('2d').drawImage(c,0,0,o.width,o.height);shots[name]=o.toDataURL('image/jpeg',.82);cam.setCameraZoom(z);cam.setCameraX(x);cam.setCameraY(y);};
 ok(R.level.Id==='1-5'&&R.chapter.Boss.Type==='Jack'&&R.chapter.Boss.Name==='Jack, the Undead Commander','Stage 1-5 boss block selects Jack, the Undead Commander');
 ok(!R.canStart(1),'waves wait for the opening scene');S.__missionStory.director.skip();step(4);ok(R.canStart(1),'SKIP opens the stage');for(let n=0;n<60&&!X.ready();n++){await wait(25);step();}
 if(!mode.includes('layout')){
  const audio=S.__audio,{button:b,panel:p,scale:k}=audio.geometry();
  click(b.x+b.w/2,b.y+b.h/2,'AudioUI');ok(audio.ui.open,'Audio Settings opens in Stage 1-5 preparation');
  const muted=audio.settings.MuteSFX;
  for(let i=0;i<2;i++){click(p.x+212*k,p.y+225*k,'AudioUI');ok(audio.settings.MuteSFX===(i===0?!muted:muted),'native SFX mute toggle persists its actual value');}
  click(p.x+284*k,p.y+21*k,'AudioUI');ok(!audio.ui.open,'Audio Settings closes without starting the wave');
 }
 V.get('IndexOpen').setBoolean(true);const index=S.__unitIndex;index.category='Monsters';step(3);index.select('Jack');step(3);const desc=d=>typeof d==='string'?d:d?.text??d?.getString?.()??'';
 ok(index.detail.id==='Jack'&&index.detail.locked&&/CRYPTIC HINT/.test(desc(index.detail.description))&&!/Jack/.test(desc(index.detail.name)),'Monster Index lists Jack as a locked silhouette with a cryptic hint');V.get('IndexOpen').setBoolean(false);step(3);
 V.get('Wave').setNumber(last-1);V.get('LastRewardedWave').setNumber(last-1);R.started=new Set(Array.from({length:last-1},(_,i)=>i+1));R.pendingWave=true;step(2);
 const W=S.__waveManager;ok(W.queue[0]==='Jack','boss wave queue opens with Jack');W.elapsed=V.get('SpawnInterval').getAsNumber();step(2);
 const B=R.boss,e=B.enemy,h=e.getBehavior('Health'),st=e.__jackState,p=st.pup,x=()=>e.getCenterXInScene(),y=()=>e.getCenterYInScene();
 ok(h.MaxHealth()===50000&&h.Health()===50000&&e.getVariables().get('CampaignBoss').getAsBoolean(),'native Jack spawns at exactly 50,000 HP');
 ok(e.getVariables().get('MoveSpeed').getAsNumber()===34*.95,'Jack’s speed is 95% of 34');
 ok(e.getWidth()===cfg.LogicalSize&&e.getHitBoxes().length>0&&e.getOpacity()===0,'he keeps his invisible logical hitbox');
 ok(R.bossUI.visible&&R.bossName.text==='JACK'&&!R.bossSub.visible,'the compact panel only labels its boss JACK');
 if(mode.includes('layout')){step(140,50);return layout();}
 const reward=R.rewardFor('VoidHound'),moneyNow=()=>V.get('Money').getAsNumber();
 let normalHound;
 const hounds=()=>S.getObjects('Enemy').filter(q=>q.__jackTroop===st.id&&!q.getBehavior('Health').IsDead()),clearOthers=()=>{for(const q of S.getObjects('Enemy'))if(q!==e&&!q.__jackTroop&&!q.getBehavior('Health').IsDead())S.__starCannon.deal(null,q,1e9);};
 // arrival
 const p0=[x(),y()];let title=false,dark=false,cut=0,open=false;for(let n=0;n<Math.ceil(cfg.Intro.Duration/.05)+4;n++){step(1,50);
  if(!normalHound){
   const q=S.getObjects('Enemy').find(q=>q.getVariables().get('EnemyType').getAsString()==='VoidHound');
   if(q){const gold=moneyNow();normalHound=q.getVariables().get('GoldReward').getAsNumber();S.__starCannon.deal(null,q,1e9);step(1,50);
    ok(normalHound===reward&&moneyNow()===gold+reward,'a normal wave Void Hound pays the configured '+reward+' Gold');}
  }
  clearOthers();if(J.title?.name_.text==='JACK'&&!J.title.sub.visible&&J.title.alpha>.5)title=true;if(J.shade.geometry.graphicsData.length>0)dark=true;if(p.portal?.passers.has('jack'))cut++;if(X.portals.size)open=true;if(J.intro&&Math.hypot(x()-p0[0],y()-p0[1])>.5)info.drift=1;if(n===34)shot('arrival 1.7 s');if(n===48)shot('arrival 2.4 s');if(n===76)shot('arrival 3.8 s');}
 ok(open&&cut>10,'he arrives through the vertical portal, masked by it for '+cut+' frames');ok(title&&dark,'the field darkens and the name card JACK shows');step(20,50);ok(!J.intro&&!J.title&&!info.drift&&X.portals.size===0&&p.portal===null,'arrival ends cleanly; the portal is closed');
 // sheets and walking
 const sheet=t=>['Down','Up','Left','Right'].flatMap(d=>[[cfg.Views[d].Image,IM.getPIXITexture(cfg.Views[d].Image)],[cfg.Views[d].Glow,X.sheet(cfg.Views[d].Glow)]]).find(q=>q[1]?.baseTexture===t?.baseTexture)?.[0]||'';
 const frames=new Set();for(let n=0;n<30;n++){step(1,50);clearOthers();frames.add(p.mode+p.frame);}info.frames=[...frames];
 ok(Math.hypot(x()-p0[0],y()-p0[1])>20&&frames.has('Move0')&&frames.has('Move5'),'he walks the route with the Move animation');ok(/Jack_(Down|Up|Left|Right)\.png/.test(sheet(p.body.texture))&&/_Glow\.png/.test(sheet(p.glow.texture)),'body and burning cracks come from the pixel sheets');
 ok(p.body.scale.x===cfg.PixelScale&&p.body.texture.baseTexture.scaleMode===PIXI.SCALE_MODES.NEAREST,'drawn at the same pixel scale as Warden and Astra ('+cfg.PixelScale+', nearest)');ok(/NEXT SUMMON IN \d+ S|SUMMON IMMINENT/.test(R.bossHint.text),'boss bar counts down: '+R.bossHint.text);shot('walk');
 // a tower beside him is struck and staggered
 const towerAt=(tx,ty)=>{V.get('Money').setNumber(99999);const t=S.createObject('StarCannonTower');t.setPosition(tx-t.getWidth()/2,ty-t.getHeight()/2);t.setZOrder(100+Math.round(ty));return t;};
 let spot=null;for(let r=110;r<240&&!spot;r+=20)for(let a=0;a<16&&!spot;a++){const q=[x()+Math.cos(a*Math.PI/8)*r,y()+Math.sin(a*Math.PI/8)*r];if(J.route().pts.every(w=>Math.hypot(w.x-q[0],w.y-q[1])>70))spot=q;}
 const tower=towerAt(...spot);step(3);ok(P.towers().includes(tower),'a Star Cannon stands near the road');st.nextAttack=J.now;let g=0;while(!J.staggered(tower)&&g++<200){step(1,50);clearOthers();if(p.mode==='Cast'&&p.frame===4)shot('strike');}
 info.attacks=J.stats.attacks;
 ok(J.staggered(tower)&&S.__king.stunned(tower),'the fireball uses the existing tower stun check');
 const stun=J.staggers.get(tower.getUniqueId()),ui=S.__pauseUI;
 ok(stun.until-stun.start===3,'fireball adds precisely three simulation seconds');
 ui.open();step(2);const frozen=J.now;step(20,50);ok(J.now===frozen&&J.staggered(tower),'pause freezes the active stun');ui.resume();step(3);
 for(const speed of [5,10]){
  S.__devCheats.selectSpeed(speed);step(2);
  const before=J.now;step(3,1000/60);
  ok(Math.abs(J.now-before-.05*speed)<.02,'stun uses ×'+speed+' simulation time');
 }
 S.__devCheats.selectSpeed(1);step(3);
 while(J.now<stun.until+.06)step(1,50);
 ok(!S.__king.stunned(tower)&&P.towers().includes(tower),'the same tower recovers from stun without being replaced');
 // hound summon
 g=0;while(st.phase!=='summon'&&g++<600){step(1,50);clearOthers();}const start=J.now,count=V.get('WaveEnemyCount').getAsNumber(),hold=[e.getX(),e.getY()];ok(st.phase==='summon'&&/HOUNDS/.test(R.bossHint.text),'Undead Hound Summon begins, boss bar: '+R.bossHint.text);
 const hp0=h.Health();S.__starCannon.deal(null,e,120);step(1,50);ok(h.Health()<hp0,'he is not shielded while summoning');
 // pause freezes the sequence
 while(J.rifts.length<HS.BatchSize)step(1,50);const firstAt=J.now;info.spots=st.spots.map(s=>[Math.round(s.x),Math.round(s.y)]);shot('hounds tear');if(ui?.open){ui.open();step(2);const n0=J.now;step(20,50);info.paused=J.now-n0;ok(J.now-n0<.11,'pause stops the summon timer');ui.resume?.();ui.close?.();step(3);}
 let second=0;g=0;while(st.phase==='summon'&&g++<400){step(1,50);clearOthers();if(st.phase==='summon')info.held=Math.hypot(e.getX()-hold[0],e.getY()-hold[1]);if(!second&&st.batches===2)second=J.now;if(J.stats.hounds===10&&!shots['hounds ten'])shot('hounds ten');}
 ok(st.spots.length===20&&J.stats.hounds===20&&J.stats.batches===2,'twenty hounds in two packs of ten');ok(Math.abs(second-firstAt-HS.BatchDelay)<.2,'the second pack follows '+(second-firstAt).toFixed(2)+' s later');
 const H=hounds();ok(H.length===20&&H.every(q=>q.getVariables().get('EnemyType').getAsString()==='VoidHound'&&q.__houndState&&q.getVariables().get('GoldReward').getAsNumber()===reward),'all twenty are native Void Hounds with their own AI');ok(V.get('WaveEnemyCount').getAsNumber()===count+20,'the wave counts them');
 const [tx,ty]=P.center(tower);ok(st.spots.every(s=>Math.hypot(s.x-tx,s.y-ty)>P.radius(tower))&&st.spots.every(s=>s.progress>0&&s.progress<.93&&P.blockers.every(o=>o.poly?!P.polygon(s.x,s.y,24+o.margin,o.poly):Math.hypot(s.x-o.x,s.y-o.y)>24+o.r))&&st.spots.every((s,i)=>st.spots.every((q,k)=>i===k||Math.hypot(q.x-s.x,q.y-s.y)>20)),'no hound rises inside a tower or on another hound');ok(info.held<.5,'Jack stays in place while summoning');
 const cd=st.nextSummon-J.now;ok(cd>=HS.CooldownMin-.06&&cd<=HS.CooldownMax+.06,'cooldown after the sequence: '+cd.toFixed(2)+' s ('+HS.CooldownMin+'-'+HS.CooldownMax+')');shot('hounds run');
 if(mode.includes('reward')){
  ok(normalHound===reward&&reward>0,'the native wave supplied a nonzero reward reference');
  W.queue.length=W.index;V.get('EnemiesToSpawn').setNumber(0);
  clearOthers();step(8,50);
  const target=H[0],star=S.__starCannon;
  st.nextAttack=st.nextSummon=J.now+120;
  const [centerX,centerY]=P.center(tower),dx=target.getCenterXInScene()-centerX-85,dy=target.getCenterYInScene()-centerY;
  const moveTower=(dx,dy)=>{
   tower.setPosition(tower.getX()+dx,tower.getY()+dy);
   const vars=tower.getVariables();vars.get('FootprintX').add(dx);vars.get('FootprintY').add(dy);
  };
  moveTower(dx,dy);tower.__starFacing=star.bearing(tower,target);
  target.getBehavior('Health').SetHealth(1);
  const first=moneyNow();
  ok(star.fire(tower,target),'an actual tower projectile targets a summoned Hound');
  for(let i=0;i<45&&moneyNow()===first;i++)step(1,16.667);
  ok(moneyNow()===first+reward&&target.getVariables().get('RewardPaid').getAsBoolean(),'tower projectile pays normal Gold for a summoned Hound');
  moveTower(-dx,-dy);
  const groups=[H.slice(1,10),H.slice(10)],bySpeed={};
  for(const [i,speed] of [5,10].entries()){
   S.__devCheats.selectSpeed(speed);step(2);
   const before=moneyNow(),batch=groups[i];
   for(const q of batch)star.deal(tower,q,1e9);
   step(1,1000/60);
   const earned=moneyNow()-before;
   ok(earned===batch.length*reward&&batch.every(q=>q.getVariables().get('RewardPaid').getAsBoolean()),'all '+batch.length+' same-frame deaths pay normal Gold at x'+speed);
   step(18,1000/60);ok(moneyNow()===before+earned,'no duplicate payout after death cleanup at x'+speed);
   bySpeed[speed]={count:batch.length,gold:earned};
  }
  ok(moneyNow()-first===H.length*reward,'one complete cast pays '+(H.length*reward)+' Gold for '+H.length+' kills');
  return {checks,normalHound,summonedCount:H.length,gold:moneyNow()-first,bySpeed};
 }
 const pr=H.map(q=>J.progress(q));step(20,50);ok(H.every((q,i)=>!S.getObjects('Enemy').includes(q)||J.progress(q)>pr[i]),'the hounds run along the route');
 const money=V.get('Money').getAsNumber(),one=hounds()[0];S.__starCannon.deal(null,one,1e9);step(3,50);ok(V.get('Money').getAsNumber()===money+reward,'a killed hound pays '+reward+' Gold once');
 const leaker=hounds()[0],pts=V.get('MonsterPathPoints').toJSObject(),lives=V.get('Lives').getAsNumber(),end=pts[pts.length-1],prev=pts[pts.length-2];leaker.setPosition(end.X+(prev.X-end.X)*.02-24,end.Y+(prev.Y-end.Y)*.02-24);leaker.getVariables().get('Waypoint').setNumber(pts.length-1);for(let n=0;n<20&&S.getObjects('Enemy').includes(leaker);n++)step(1,50);ok(V.get('Lives').getAsNumber()<lives,'a hound that reaches the Finish costs Lives under the normal rule');
 for(const q of hounds())S.__starCannon.deal(null,q,1e9);step(3,50);
 // near the Finish hounds rise behind him
 const late=J.pointAt(.88),L=cfg.LogicalSize;e.setPosition(late.x-L/2,late.y-L/2);e.getVariables().get('Waypoint').setNumber(late.waypoint);step(1,50);st.nextSummon=J.now;step(2,50);ok(st.phase==='summon'&&st.spots.length>0&&st.spots.every(s=>s.progress<.88),'late on the route the pack rises behind him, never beside the Finish');
 const mid=J.pointAt(.4);while(st.phase==='summon')step(1,50);for(const q of hounds())S.__starCannon.deal(null,q,1e9);step(3,50);e.setPosition(mid.x-L/2,mid.y-L/2);e.getVariables().get('Waypoint').setNumber(mid.waypoint);
 // fury at half HP
 h.SetHealth(h.MaxHealth()*.5+30);st.nextAttack=st.nextSummon=J.now+60;step(2,50);S.__starCannon.deal(null,e,90);step(2,50);ok(p.mode==='Phase'&&st.phase==='fury'&&J.stats.furies===1,'at half HP he roars: phase transition');step(16,50);shot('fury');while(st.phase==='fury')step(1,50);ok(p.heat>.4,'his cracks stay brighter');
 // defeat in the middle of a summon
 st.nextSummon=J.now;step(1,50);while(st.batches<1)step(1,50);step(3,50);const emerged=J.stats.hounds,pay=V.get('Money').getAsNumber();S.__starCannon.deal(null,e,1e9);step(2,50);ok(R.bossKilled&&st.dying&&p.mode==='Defeat'&&J.stats.cancelled>0,'defeat starts the kneeling animation and cancels '+J.stats.cancelled+' pending hounds');
 ok(V.get('Money').getAsNumber()>=pay+R.chapter.Boss.Reward,'boss defeat pays '+R.chapter.Boss.Reward+' Gold');step(20,50);shot('defeat');step(Math.ceil(cfg.DeathDuration/.05),50);
 info.end=[J.stats.hounds,emerged,S.getObjects('Enemy').includes(e),!!J.fallen,S.__missionStory.director.plan.phase,p.mode,p.box.visible,p.dead];
 ok(J.stats.hounds===emerged&&!S.getObjects('Enemy').includes(e)&&(J.fallen?.pup===p||S.__missionStory.director.plan.jack===p)&&p.mode==='Kneel'&&p.box.visible&&!p.dead,'no hound emerges afterwards; Jack stays on the field, kneeling on his sword');
 ok(S.__monsterDiscovery.has('Jack'),'first defeat records Jack in the Monster Archive');V.get('IndexOpen').setBoolean(true);index.category='Monsters';step(3);index.select('Jack');step(3);ok(!index.detail.locked&&/JACK|Jack/.test(desc(index.detail.name)),'Monster Index now shows '+desc(index.detail.name));V.get('IndexOpen').setBoolean(false);step(3);
 const req=S.__audio.stats.requested,need=['JackAppear','JackStep','JackHit','JackDeath','JackSummonDone','JackLowGrowl','JackThreatGrowl','JackAngryRoar','JackAttackGrunt','JackSummonRoar','JackDamageGrunt','JackDefeatGroan','RiftOpen','RiftPass','RiftClose','RiftEmerge','GroundRumble','StoneCrack','HoundGrowl','FireGather','FireThrow','FireImpact'];info.missing=need.filter(k=>!(req[k]>0));ok(!info.missing.length,need.length+' voice, portal and skill cues are requested through the audio owner');
 for(let n=0;n<1500&&!R.finished;n++){step(1,50);W.elapsed+=1;for(const q of S.getObjects('Enemy'))if(!q.getBehavior('Health').IsDead())S.__starCannon.deal(null,q,1e9);}ok(R.finished&&R.validVictory(),'the boss wave ends as a verified victory');ok(!C.save.Completed['1-5']&&!R.result.visible,'the ending scene comes before Mission Complete');
 info.stats=J.stats;if(mode.includes('shot'))info.shots=shots;return{checks,mode,info};
})()
