// JACK, THE VANGUARD in real gameplay (Stage 1-5 boss wave through the native Levels launch, wave manager and spawner):
// intro, movement and animation states, Spawn Troop (prep / portal / emergence / recovery, troops on the route with hitboxes,
// damage, Gold, chapter variants, wave count, Lives), cooldown range, 6-troop cap, route-start fallback, not invulnerable
// while summoning, hit and death, Monster Index (locked silhouette + cryptic hint, discovery on first defeat), wave completion.
//   python -B tools/balance-browser.py tools/jack-boss-qa.js validation/jack-boss-qa.json [png] --levels [--mode=shot-intro|shot-summon]
(async()=>{
 const G=testGame,I=G.getInputManager(),checks=[],info={},wait=ms=>new Promise(r=>setTimeout(r,ms)),mode=globalThis.BALANCE_MODE||'full';let S=G.getSceneStack().getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' | '+JSON.stringify(info).slice(-1600));checks.push(m);},step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){G.getSceneStack().step(ms);I.onFrameEnded();}};
 const click=(x,y,layer='CampaignUI')=>{I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step();I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step();};
 const button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 const enter=async name=>{const old=S;for(let i=0;i<400;i++){step();const c=G.getSceneStack().getCurrentScene();if(c&&c!==old&&c.getName()===name)break;await wait(5);}S=G.getSceneStack().getCurrentScene();step(4);ok(S!==old&&S.getName()===name,'native transition reaches '+name);};
 step(4);const C=G.__campaign;C.save.PrologueDone=true;C.save.Completed=Object.fromEntries(C.config.Levels.filter(l=>l.Index<5).map(l=>[l.Id,true]));C.persist();
 const U=S.__levelsUI;U.chooseChapter(1);U.chooseLevel('1-5');step(3);button(U.launch);await enter('Game Scene');await wait(400);step(6);
 const R=S.__campaignRun,V=S.getVariables(),J=S.__jack,cfg=J.config,SM=cfg.Summon,last=R.level.Waves.length,IM=G.getImageManager();
 ok(R.level.Id==='1-5'&&R.chapter.Boss.Type==='Jack'&&R.chapter.Boss.Name==='Jack, the Vanguard','Stage 1-5 boss block selects Jack, the Vanguard');
 // Monster Index before the fight: locked silhouette with a cryptic hint, no name
 V.get('IndexOpen').setBoolean(true);const index=S.__unitIndex;index.category='Monsters';step(3);index.select('Jack');step(3);
 const desc=d=>typeof d==='string'?d:d?.text??d?.getString?.()??'';info.lockedDesc=desc(index.detail.description).slice(0,90);
 ok(index.detail.id==='Jack'&&index.detail.locked&&/CRYPTIC HINT/.test(desc(index.detail.description))&&!/Jack/.test(desc(index.detail.name)),'Monster Index lists Jack as a locked silhouette with a cryptic hint');
 V.get('IndexOpen').setBoolean(false);step(3);
 // boss wave through the native wave manager
 V.get('Wave').setNumber(last-1);R.started=new Set(Array.from({length:last-1},(_,i)=>i+1));R.pendingWave=true;step(2);
 const W=S.__waveManager;ok(W.queue[0]==='Jack','boss wave queue opens with Jack');W.elapsed=V.get('SpawnInterval').getAsNumber();step(2);
 const B=R.boss,e=B.enemy,h=e.getBehavior('Health'),st=e.__jackState;
 ok(B&&e.getVariables().get('EnemyType').getAsString()==='Jack'&&e.getVariables().get('CampaignBoss').getAsBoolean()&&h.MaxHealth()===R.chapter.Boss.HP,'Jack is the native boss enemy with the configured HP');
 ok(e.getWidth()===cfg.LogicalSize&&e.getHitBoxes().length>0&&e.getOpacity()===0,'Jack keeps an invisible logical hitbox of '+cfg.LogicalSize+' px');
 ok(R.bossUI.visible&&R.bossName.text.includes('JACK, THE VANGUARD'),'boss bar shows JACK, THE VANGUARD');
 // ordinary wave enemies are cleared as they appear so the test isolates Jack (they are not what is under test)
 const troops=()=>S.getObjects('Enemy').filter(x=>x.__jackTroop===st.id&&!x.getBehavior('Health').IsDead());
 const clearOthers=()=>{for(const x of S.getObjects('Enemy'))if(x!==e&&!x.__jackTroop&&!x.getBehavior('Health').IsDead())S.__starCannon.deal(null,x,1e9);};
 // intro
 ok(J.intro&&J.stats.intros===1&&st.introUntil>J.now,'boss intro starts with Jack');const p0=[e.getX(),e.getY()];
 let titleSeen=false,darkSeen=false,silhouette=false;
 for(let n=0;n<Math.ceil(cfg.Intro.Duration/.05)+4;n++){step(1,50);clearOthers();const q=(J.now-(J.intro?.start??0))/cfg.Intro.Duration;
  if(J.title?.visible&&J.title.alpha>.5&&J.title.name_.text==='JACK'&&J.title.sub.text==='THE VANGUARD'&&J.title.chap.text===cfg.Intro.Chapter)titleSeen=true;
  if(J.shade.geometry.graphicsData.length>0)darkSeen=true;if(J.intro&&q>.25&&q<.5&&e.__jackRig.body.tint<0x303030)silhouette=true;
  if(J.intro&&(e.getX()!==p0[0]||e.getY()!==p0[1]))info.introDrift=[e.getX()-p0[0],e.getY()-p0[1]];
  if(mode==='shot-intro'&&q>.5){return{checks,mode,info};}}
 ok(darkSeen&&silhouette&&titleSeen,'intro darkens the field, Jack rises as a silhouette, title JACK / THE VANGUARD / '+cfg.Intro.Chapter+' shows');
 ok(!J.intro&&!J.title&&!info.introDrift,'intro ends cleanly; Jack held his place during it');
 // movement and animation from the atlas
 const resOf=t=>{const b=t?.baseTexture;for(const d of ['Down','Up','Left','Right']){const x=IM.getPIXITexture(cfg.Views[d].Image);if(x.baseTexture===b)return cfg.Views[d].Image;}return '';};
 const modes=new Set();let moved=0;for(let n=0;n<40;n++){step(1,50);clearOthers();modes.add(st.mode);moved=Math.hypot(e.getX()-p0[0],e.getY()-p0[1]);}
 info.walkModes=[...modes];ok(moved>20&&modes.has('Move')&&/assets\/enemies\/jack\/Jack_(Down|Up|Left|Right)\.png/.test(resOf(e.__jackRig.body.texture)),'Jack marches along the route with his Move animation from the Jack atlas');
 // the boss bar shows the cooldown
 info.hint=R.bossHint.text;ok(/NEXT SUMMON IN \d+ S|SUMMON IMMINENT/.test(R.bossHint.text),'boss bar shows the summon countdown ('+R.bossHint.text+')');
 // first summon
 let guard=0;while(st.phase==='walk'&&guard++<600){step(1,50);clearOthers();}
 ok(st.phase==='prep'&&J.stats.charges===1,'Spawn Troop begins after the configured first delay ('+(st.castStart-st.introUntil).toFixed(1)+' s after the intro)');
 ok(Math.abs(st.castStart-st.introUntil-SM.FirstDelay)<.2,'first summon timing matches FirstDelay');
 const hold=JSON.stringify([e.getX(),e.getY(),e.getVariables().get('Waypoint').getAsNumber()]),countBefore=V.get('WaveEnemyCount').getAsNumber(),hp0=h.Health();
 ok(J.fx.some(f=>f.kind==='circle')&&/SUMMONING TROOPS/.test(R.bossHint.text),'preparation: summoning circle drawn and boss bar warns SUMMONING TROOPS');
 S.__starCannon.deal(null,e,120);step(1,50);ok(h.Health()<hp0&&h.PercentDamageReduction()===0,'Jack is not invulnerable while summoning');
 const prepModes=new Set();while(st.phase==='prep'){step(1,50);if(st.phase==='prep')prepModes.add(st.mode+':'+e.__jackRig.body.texture.frame.x);}
 ok(prepModes.size>=3&&[...prepModes].every(m=>m.startsWith('Prep')),'preparation plays the raise-weapon frames ('+prepModes.size+' distinct)');
 ok(st.phase==='summon'&&st.portal&&J.stats.portals===1,'summoning portal opens after preparation');
 if(mode==='shot-summon'){step(12,50);const cam=S.getLayer('');cam.setCameraX(e.getCenterXInScene());cam.setCameraY(e.getCenterYInScene());cam.setCameraZoom(1.6);step(1,1);return{checks,mode,info};}
 while(st.phase==='summon'){step(1,50);}
 const T=troops(),n1=T.length;info.troops=T.map(t=>t.getVariables().get('EnemyType').getAsString()+'@'+t.getVariables().get('Waypoint').getAsNumber());
 ok(n1>=SM.CountMin&&n1<=SM.CountMax&&n1===st.spawned,'portal emits '+n1+' troops ('+SM.CountMin+'-'+SM.CountMax+')');
 ok(T.every(t=>SM.Troops.includes(t.getVariables().get('EnemyType').getAsString())&&!t.getVariables().get('CampaignBoss').getAsBoolean()&&t.getVariables().get('GoldReward').getAsNumber()===SM.TroopReward),'troops are the Vanguard Squires of Jack, his own Vanguard Squires ('+SM.Troops.join()+') with the configured '+SM.TroopReward+' Gold bounty');
 ok(V.get('WaveEnemyCount').getAsNumber()===countBefore+n1,'wave enemy count includes the summoned troops');
 ok(JSON.stringify([e.getX(),e.getY(),e.getVariables().get('Waypoint').getAsNumber()])===hold,'Jack stays in place while summoning');
 step(10,50);const QV=S.getVariables().get('JackSquireConfig').toJSObject().Views,sqRes=t=>{for(const d of ['Down','Up','Left','Right'])if(IM.getPIXITexture(QV[d].Image).baseTexture===t?.baseTexture)return QV[d].Image;return '';};
 ok(SM.Troops.length===1&&SM.Troops[0]==='JackSquire'&&T.every(t=>t.getVariables().get('EnemyType').getAsString()==='JackSquire'&&t.__sqState&&t.getOpacity()===0&&t.getHitBoxes().length>0&&/assets\/enemies\/jack_squire\/JackSquire_(Down|Up|Left|Right)\.png/.test(sqRes(t.__jackRig.body.texture))&&t.__jackRig.body.alpha>.5),'troops are drawn from the Vanguard Squire atlas over an invisible hitbox (not a regular mob)');
 ok(J.stats.callouts>=1&&/^SQUIRES SUMMONED  x\d$/.test(J.lastCallout||''),'a SQUIRES SUMMONED callout marks the portal');
 ok(S.__monsterDiscovery.has('JackSquire'),'the first summon records the Vanguard Squire in the Monster Index');
 ok(st.phase==='recover'&&st.portal.closing&&J.fx.some(f=>f.kind==='residue'),'portal closes and leaves residue; Jack recovers');
 while(st.phase==='recover'){step(1,50);clearOthers();}
 const cd=st.nextSummon-J.now;ok(st.phase==='walk'&&cd>=SM.CooldownMin-.06&&cd<=SM.CooldownMax+.06,'next summon in '+cd.toFixed(2)+' s (configured '+SM.CooldownMin+'-'+SM.CooldownMax+')');
 // troops follow the route, are targetable, pay the bounty once
 const pts=V.get('MonsterPathPoints').toJSObject(),off=(x,y)=>{let d=1e9;for(let i=1;i<pts.length;i++){const a=pts[i-1],b=pts[i],dx=b.X-a.X,dy=b.Y-a.Y,L=dx*dx+dy*dy||1,q=Math.max(0,Math.min(1,((x-a.X)*dx+(y-a.Y)*dy)/L));d=Math.min(d,Math.hypot(x-a.X-q*dx,y-a.Y-q*dy));}return d;};
 const prog0=T.map(t=>J.progress(t));let maxOff=0;for(let n=0;n<40;n++){step(1,50);clearOthers();for(const t of troops())maxOff=Math.max(maxOff,off(t.getCenterXInScene(),t.getCenterYInScene()));}
 ok(maxOff<34&&T.every((t,i)=>!S.getObjects('Enemy').includes(t)||J.progress(t)>prog0[i]),'troops advance along the road (max '+maxOff.toFixed(1)+' px off its line)');
 const money=V.get('Money').getAsNumber(),victim=troops()[0];S.__starCannon.deal(null,victim,1e9);step(3,50);
 ok(V.get('Money').getAsNumber()===money+SM.TroopReward,'a killed troop pays exactly its '+SM.TroopReward+' Gold bounty');
 // a troop that reaches the Finish costs a Life like any enemy
 const leaker=troops()[0],lives=V.get('Lives').getAsNumber(),endPt=pts[pts.length-1],prev=pts[pts.length-2];
 leaker.setPosition(endPt.X+(prev.X-endPt.X)*.02-24,endPt.Y+(prev.Y-endPt.Y)*.02-24);leaker.getVariables().get('Waypoint').setNumber(pts.length-1);for(let n=0;n<20&&S.getObjects('Enemy').includes(leaker);n++)step(1,50);
 ok(!S.getObjects('Enemy').includes(leaker)&&V.get('Lives').getAsNumber()<lives,'a troop reaching the Finish costs Lives under the normal rule ('+lives+' -> '+V.get('Lives').getAsNumber()+')');
 // cap: force summons back to back while troops stay alive
 for(const t of troops())t.getVariables().get('MoveSpeed').setNumber(0);
 let maxActive=0;for(let k=0;k<6;k++){st.nextSummon=J.now;let g=0;step(1,50);while(st.phase!=='walk'&&g++<200){step(1,50);for(const t of troops())t.getVariables().get('MoveSpeed').setNumber(0);maxActive=Math.max(maxActive,J.activeTroops());}maxActive=Math.max(maxActive,J.activeTroops());}
 info.cap={maxActive,blocked:J.stats.blocked,summons:J.stats.summons};ok(maxActive===SM.MaxActive&&J.stats.blocked>0,'never more than '+SM.MaxActive+' summoned troops alive; further summons wait');
 for(const t of troops())S.__starCannon.deal(null,t,1e9);step(3,50);
 // late in the route the portal opens near the start, never beside the Finish
 const late=J.pointAt(.86);e.setPosition(late.x-cfg.LogicalSize/2,late.y-cfg.LogicalSize/2);e.getVariables().get('Waypoint').setNumber(late.waypoint);step(1,50);
 st.nextSummon=J.now;let g2=0;step(1,50);while(st.phase!=='walk'&&g2++<200)step(1,50);
 const T2=troops();info.fallback={spot:st.spot,progress:T2.map(t=>+J.progress(t).toFixed(3))};
 ok(st.spot.fallback&&T2.length>0&&T2.every(t=>J.progress(t)<.35),'at '+Math.round(.86*100)+'% of the route the portal opens near the route start ('+Math.round(SM.FallbackProgress*100)+'%)');
 for(const t of troops())S.__starCannon.deal(null,t,1e9);step(3,50);
 // hit flash, then death in the middle of a summon (portal must close, no troop after death)
 S.__starCannon.deal(null,e,50);step(1,50);ok(st.hitUntil>J.now&&e.__jackRig.body.tint!==0xffffff,'a hit flashes Jack');
 st.nextSummon=J.now;step(1,50);while(st.phase==='prep')step(1,50);ok(st.phase==='summon','second test summon reaches the portal');
 const pay=V.get('Money').getAsNumber(),spawnedAt=st.spawned;S.__starCannon.deal(null,e,1e9);step(2,50);
 ok(R.bossKilled&&st.dying&&st.portal.closing,'killing Jack mid-summon closes his portal');
 ok(V.get('Money').getAsNumber()>=pay+R.chapter.Boss.Reward,'boss defeat pays the configured '+R.chapter.Boss.Reward+' Gold');
 const deathModes=new Set();for(let n=0;n<Math.ceil(cfg.DeathDuration/.05)+6;n++){step(1,50);if(S.getObjects('Enemy').includes(e))deathModes.add(st.mode);}
 ok(st.spawned===spawnedAt&&!S.getObjects('Enemy').includes(e)&&deathModes.has('Death'),'death animation plays, Jack is removed, no troop emerges after death');
 ok(S.__monsterDiscovery.has('Jack'),'first defeat records Jack in the Monster Archive');
 V.get('IndexOpen').setBoolean(true);index.category='Monsters';step(3);index.select('Jack');step(3);info.unlockedName=desc(index.detail.name);
 ok(!index.detail.locked&&/JACK|Jack/.test(desc(index.detail.name)),'Monster Index now shows Jack, the Vanguard');V.get('IndexOpen').setBoolean(false);step(3);
 // sounds were requested through the audio owner
 const req=S.__audio.stats.requested;info.sounds=Object.fromEntries(['JackAppear','JackStep','JackCharge','JackPortal','JackEmerge','JackSummonDone','JackHit','JackDeath'].map(k=>[k,req[k]||0]));
 ok(Object.values(info.sounds).every(n=>n>0),'all eight Jack cues are requested through the audio owner');
 // finish the wave: everything left dies, the mission completes as a boss victory
 for(let n=0;n<1200&&!R.finished;n++){step(1,50);for(const x of S.getObjects('Enemy'))if(!x.getBehavior('Health').IsDead())S.__starCannon.deal(null,x,1e9);}
 ok(R.finished&&R.validVictory()&&C.save.Completed['1-5'],'boss wave completes and Stage 1-5 is won');
 info.stats=J.stats;return{checks,mode,info};
})()
