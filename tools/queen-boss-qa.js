// QUEEN, THE DROWNED SOVEREIGN in real gameplay (Stage 2-5 boss wave through the native Levels launch, wave manager and spawner):
// intro, movement and animation, Royal Tide (prep / pulse / recover, heal capped at max HP, most-wounded-first target choice,
// MaxTargets, radius, never herself, never the dead, Royal Armor damage reduction with the enemy still damageable, status icon,
// refresh without stacking, expiry), cooldown and empowered phase, vulnerable while casting, death mid-cast, Monster Index, victory.
//   python -B tools/balance-browser.py tools/queen-boss-qa.js validation/queen-boss-qa.json [png] --levels [--mode=shot-intro|shot-cast|shot-armor|id]
(async()=>{
 const G=testGame,I=G.getInputManager(),checks=[],info={},wait=ms=>new Promise(r=>setTimeout(r,ms)),mode=globalThis.BALANCE_MODE||'full';let S=G.getSceneStack().getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' | '+JSON.stringify(info).slice(-1800));checks.push(m);},step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){G.getSceneStack().step(ms);I.onFrameEnded();}};
 const click=(x,y,layer='CampaignUI')=>{I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step();I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step();};
 const button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 const enter=async name=>{const old=S;for(let i=0;i<400;i++){step();const c=G.getSceneStack().getCurrentScene();if(c&&c!==old&&c.getName()===name)break;await wait(5);}S=G.getSceneStack().getCurrentScene();step(4);ok(S!==old&&S.getName()===name,'native transition reaches '+name);};
 step(4);const C=G.__campaign;if(mode==='id')G.__i18n.set('id');C.save.PrologueDone=true;
 const target=C.config.Levels.find(l=>l.Id==='2-5');C.save.Completed=Object.fromEntries(C.config.Levels.filter(l=>!l.Prologue&&l.Index<target.Index).map(l=>[l.Id,true]));C.persist();
 const U=S.__levelsUI;U.chooseChapter(2);U.chooseLevel('2-5');step(3);button(U.launch);await enter('Game Scene');await wait(400);step(6);
 const R=S.__campaignRun,V=S.getVariables(),Q=S.__queen,cfg=Q.config,T=cfg.RoyalTide,last=R.level.Waves.length,IM=G.getImageManager(),tr=s=>s,trId=s=>G.__i18n?.tr?G.__i18n.tr(s):s;
 info.launch={level:R.level.Id,type:R.chapter.Boss.Type,name:R.chapter.Boss.Name};
 ok(R.level.Id==='2-5'&&R.chapter.Boss.Type==='Queen'&&R.chapter.Boss.Name==='Queen, the Drowned Sovereign','Stage 2-5 boss block selects Queen, the Drowned Sovereign');
 ok(!!S.__jack&&R.chapter.Boss.Type!=='Jack','Jack stays defined for Chapter 1 and is not used on Stage 2-5');
 // Monster Index before the fight: locked silhouette with a cryptic hint, no name
 V.get('IndexOpen').setBoolean(true);const index=S.__unitIndex;index.category='Monsters';step(3);index.select('Queen');step(3);
 const desc=d=>typeof d==='string'?d:d?.text??d?.getString?.()??'';info.lockedDesc=desc(index.detail.description).slice(0,90);
 ok(index.detail.id==='Queen'&&index.detail.locked&&!/Queen/.test(desc(index.detail.name)),'Monster Index lists Queen as a locked silhouette, no name before the fight');
 V.get('IndexOpen').setBoolean(false);step(3);
 // boss wave through the native wave manager
 V.get('Wave').setNumber(last-1);R.started=new Set(Array.from({length:last-1},(_,i)=>i+1));R.pendingWave=true;step(2);
 const W=S.__waveManager;ok(W.queue[0]==='Queen','boss wave queue opens with Queen');W.elapsed=V.get('SpawnInterval').getAsNumber();step(2);
 const B=R.boss,e=B.enemy,h=e.getBehavior('Health'),st=e.__queenState;
 ok(B&&e.getVariables().get('EnemyType').getAsString()==='Queen'&&e.getVariables().get('CampaignBoss').getAsBoolean()&&h.MaxHealth()===R.chapter.Boss.HP,'Queen is the native boss enemy with the configured '+R.chapter.Boss.HP+' HP');
 ok(e.getWidth()===cfg.LogicalSize&&e.getHitBoxes().length>0&&e.getOpacity()===0,'Queen keeps an invisible logical hitbox of '+cfg.LogicalSize+' px');
 info.bar=[R.bossName.text,R.bossSub.text,R.bossSub.visible];
 ok(R.bossUI.visible&&R.bossName.text.includes(tr('QUEEN, THE DROWNED SOVEREIGN').split(',')[0])&&(!R.bossSub.visible||R.bossSub.text==='THE DROWNED SOVEREIGN'&&(mode!=='id'||trId('THE DROWNED SOVEREIGN')!=='THE DROWNED SOVEREIGN')),'boss bar shows Queen with her title');
 const mobs=()=>S.getObjects('Enemy').filter(x=>x!==e&&!x.getBehavior('Health').IsDead());
 // intro
 ok(Q.intro&&Q.stats.intros===1&&st.introUntil>Q.now,'boss intro starts with Queen');const p0=[e.getX(),e.getY()];
 let titleSeen=false,darkSeen=false,pool=false,lit=false;
 for(let n=0;n<Math.ceil(cfg.Intro.Duration/.05)+4;n++){step(1,50);for(const x of mobs())x.getVariables().get('MoveSpeed').setNumber(0);const q=(Q.now-(Q.intro?.start??0))/cfg.Intro.Duration;
  if(Q.title?.visible&&Q.title.alpha>.5&&Q.title.name_.text===tr(cfg.Intro.Title)&&Q.title.sub.text===tr(cfg.Intro.Subtitle)&&Q.title.chap.text===tr(cfg.Intro.Chapter))titleSeen=true;
  if(Q.shade.geometry.graphicsData.length>0)darkSeen=true;if(Q.fx.some(f=>f.kind==='introPool'))pool=true;if(Q.intro&&q>.6&&q<.8&&e.__queenRig.body.tint>0x101010)lit=true;
  if(Q.intro&&(e.getX()!==p0[0]||e.getY()!==p0[1]))info.introDrift=[e.getX()-p0[0],e.getY()-p0[1]];
  if(mode==='shot-intro'&&q>.55)return{checks,mode,info};}
 ok(darkSeen&&pool&&lit&&titleSeen,'intro darkens the field, a cyan pool opens, Queen rises and her crown lights, title QUEEN / THE DROWNED SOVEREIGN / '+cfg.Intro.Chapter);
 ok(!Q.intro&&!Q.title&&!info.introDrift,'intro ends cleanly; Queen held her place during it');
 // movement and animation from the atlas
 const resOf=t=>{const b=t?.baseTexture;for(const d of ['Down','Up','Left','Right']){const x=IM.getPIXITexture(cfg.Views[d].Image);if(x.baseTexture===b)return cfg.Views[d].Image;}return '';};
 const modes=new Set();let moved=0;for(let n=0;n<40;n++){step(1,50);modes.add(st.mode);moved=Math.hypot(e.getX()-p0[0],e.getY()-p0[1]);}
 info.walkModes=[...modes];ok(moved>15&&modes.has('Move')&&/assets\/enemies\/queen\/Queen_(Down|Up|Left|Right)\.png/.test(resOf(e.__queenRig.body.texture)),'Queen glides along the route with her Move animation from the Queen atlas');
 info.hint=R.bossHint.text;ok(R.bossHint.text===tr('ROYAL TIDE IMMINENT')||new RegExp(tr('ROYAL TIDE IN {n} S').replace('{n}','\\d+')).test(R.bossHint.text),'boss bar shows the Royal Tide countdown ('+R.bossHint.text+')');
 // gather troops: the wave's own enemies, topped up through the native queue if the wave is short
 const types=Object.keys(V.get('EnemyTypes').toJSObject()).filter(t=>V.get('EnemyTypes').getChild(t).toJSObject().Classification!=='Boss'&&V.get('EnemyTypes').getChild(t).toJSObject().DiscoverOn!=='Summon');
 if(mobs().length<9){const add=Array(9-mobs().length).fill(types.includes('VoidHound')?'VoidHound':types[0]);W.queue.push(...add);V.get('EnemiesToSpawn').setNumber(W.queue.length-W.index);V.get('WaveSpawningFinished').setBoolean(false);}
 for(let n=0;n<400&&mobs().length<9;n++){step(1,50);}
 ok(mobs().length>=9,'nine ordinary troops are on the field for the Royal Tide tests ('+mobs().length+')');
 // park troops around Queen while she waits for her cast
 const place=(t,dx,dy)=>{t.setPosition(e.getCenterXInScene()+dx-t.getWidth()/2,e.getCenterYInScene()+dy-t.getHeight()/2);t.getVariables().get('MoveSpeed').setNumber(0);};
 const freezeAll=()=>{for(const x of mobs())x.getVariables().get('MoveSpeed').setNumber(0);};
 let guard=0;while(st.phase==='walk'&&st.nextCast-Q.now>.4&&guard++<800){step(1,50);freezeAll();}
 ok(st.phase==='walk'&&guard<800,'Queen walks until the first Royal Tide is due ('+(st.nextCast-st.introUntil).toFixed(1)+' s after the intro)');
 const M=mobs().slice(0,9),[a1,a2,a3,a4,full,outside,corpse,...rest]=M,hpOf=t=>t.getBehavior('Health').Health(),maxOf=t=>t.getBehavior('Health').MaxHealth();
 const speeds=new Map(M.map(t=>[t,t.getVariables().get('MoveSpeed').getAsNumber()]));
 [a1,a2,a3,a4].forEach((t,i)=>{place(t,Math.cos(i*1.6)*70,Math.sin(i*1.6)*40);t.getBehavior('Health').SetHealth(maxOf(t)*.4);});
 place(full,30,-50);full.getBehavior('Health').SetHealth(maxOf(full)*.95);place(outside,T.Radius+90,0);outside.getBehavior('Health').SetHealth(maxOf(outside)*.4);
 place(corpse,-40,30);corpse.getBehavior('Health').SetHealth(maxOf(corpse)*.2);for(const t of rest)place(t,T.Radius+140,80);
 S.__starCannon.deal(null,e,600);const queenHP=hpOf(e);
 // prep: she stops, the circle and radius show, the charge sound plays; she stays damageable
 guard=0;while(st.phase==='walk'&&guard++<100){step(1,50);for(const t of M)if(S.getObjects('Enemy').includes(t))t.getVariables().get('MoveSpeed').setNumber(0);}
 const pPrep=[e.getX(),e.getY()];ok(st.phase==='prep'&&Q.stats.casts===1&&Q.fx.some(f=>f.kind==='circle'),'Royal Tide begins: Queen stops and the cyan circle opens at her feet');
 const before=hpOf(e);S.__starCannon.deal(null,e,120);ok(hpOf(e)<before&&!st.dying,'Queen takes damage while casting (not invulnerable)');
 const corpseId=corpse.getUniqueId();S.__starCannon.deal(null,corpse,1e9);const corpseGone=corpse.getBehavior('Health').IsDead();
 const hp0=new Map([a1,a2,a3,a4,full,outside].map(t=>[t,hpOf(t)])),eHP=hpOf(e);
 if(mode==='shot-cast'){step(Math.round(T.PrepDuration/.05)-2,50);return{checks,mode,info};}
 while(st.phase==='prep'){step(1,50);ok(Math.hypot(e.getX()-pPrep[0],e.getY()-pPrep[1])<.01,'Queen holds still during the prep');checks.pop();}
 ok(st.phase==='cast'&&Q.stats.pulses===1&&Q.fx.some(f=>f.kind==='wave'),'after '+T.PrepDuration+' s the tidal wave is released');
 info.heals=Q.stats.lastHeals;info.targets=Q.stats.lastTargets.length;
 const healed=t=>hpOf(t)-hp0.get(t);
 ok([a1,a2,a3,a4].every(t=>Math.abs(healed(t)-maxOf(t)*T.HealPercent)<.6),'wounded troops in range regain '+Math.round(T.HealPercent*100)+'% of their max HP');
 ok(hpOf(full)<=maxOf(full)+1e-6&&Math.abs(hpOf(full)-maxOf(full))<.6,'healing never exceeds max HP (95% troop capped at 100%)');
 ok(Math.abs(healed(outside))<1e-6&&Q.reduction(outside)===0,'a troop outside the '+T.Radius+' px radius is not healed or protected');
 ok(Math.abs(hpOf(e)-eHP)<1e-6&&Q.reduction(e)===0,'Queen never heals or protects herself');
 info.corpse={corpseGone,corpseId,targets:Q.stats.lastTargets};ok(corpseGone&&!Q.stats.lastTargets.includes(corpseId)&&!Q.buffs.has(corpseId),'a troop killed before the pulse is not revived or targeted');
 ok([a1,a2,a3,a4,full].every(t=>Q.reduction(t)===T.DamageReduction),'every target gains Royal Armor ('+Math.round(T.DamageReduction*100)+'% damage reduction)');
 const icons=S.getObjects('QueenArmorIcon');ok(icons.length===Q.stats.lastTargets.length&&icons.length>=5&&icons.every(i=>i.getAnimationName()==='RoyalArmor'&&i.isVisible?.()!==false),'each protected troop shows the Royal Armor status icon ('+icons.length+')');
 ok([a1,a2,a3,a4,full].every(t=>t.getVariables().get('StatusEffects').getChild('RoyalArmor').getChild('Active').getAsBoolean()),'Royal Armor is a temporary StatusEffects entry on each target');
 ok([a1,a2,a3,a4,full].every(t=>t.getVariables().get('MoveSpeed').getAsNumber()===speeds.get(t)||t.getVariables().get('MoveSpeed').getAsNumber()===0),'Royal Tide does not change any troop movement values');
 info.healNumbers=S.__hitNumbers?.stats.heal||0;ok(info.healNumbers>=4,'heals show "+N" numbers on the troops');
 // damage reduction: the protected troop still takes damage, less than it would unprotected
 const hpA=hpOf(a1),royalBefore=Q.stats.reduced;S.__starCannon.deal(null,a1,200);const dmgBuffed=hpA-hpOf(a1);
 ok(dmgBuffed>0&&Q.stats.reduced>royalBefore,'a protected troop still takes damage ('+dmgBuffed.toFixed(1)+' from a 200 hit)');
 if(mode==='shot-armor'){step(8,50);return{checks,mode,info};}
 while(st.phase!=='walk'){step(1,50);freezeAll();}
 const cd=st.nextCast-Q.now;ok(Math.abs(cd-T.Cooldown)<.12,'next Royal Tide in '+cd.toFixed(2)+' s (configured '+T.Cooldown+' s)');
 // refresh, no stacking: cast again early on the same troops
 const exp0=Q.buffs.get(a2.getUniqueId()).expires,buffCount=Q.buffs.size,refresh0=Q.stats.refreshed;step(20,50);freezeAll();
 st.nextCast=Q.now;guard=0;while(Q.stats.pulses<2&&guard++<200){step(1,50);freezeAll();}
 ok(Q.stats.refreshed>refresh0&&Q.buffs.size<=Math.max(buffCount,T.MaxTargets)&&Q.buffs.get(a2.getUniqueId()).expires>exp0&&Q.reduction(a2)===T.DamageReduction,'a recast refreshes the duration without stacking (still '+Math.round(T.DamageReduction*100)+'%, '+Q.buffs.size+' buffs)');
 while(st.phase!=='walk'){step(1,50);freezeAll();}
 // MaxTargets: bring every troop into range and wound them
 for(const [i,t] of mobs().entries()){place(t,Math.cos(i)*60,Math.sin(i)*35);t.getBehavior('Health').SetHealth(maxOf(t)*.5);}
 st.nextCast=Q.now;guard=0;while(Q.stats.pulses<3&&guard++<200){step(1,50);freezeAll();}
 info.third=Q.stats.lastTargets.length;ok(mobs().length>T.MaxTargets&&Q.stats.lastTargets.length===T.MaxTargets,'with '+mobs().length+' troops in range only '+T.MaxTargets+' are chosen');
 while(st.phase!=='walk'){step(1,50);freezeAll();}
 // expiry: the shell flickers, then the buff, icon and status entry are removed
 const tgt=Q.buffs.values().next().value.enemy;let flick=false;guard=0;
 while(Q.reduction(tgt)>0&&guard++<400){step(1,50);freezeAll();st.nextCast=Q.now+30;if(Q.buffs.get(tgt.getUniqueId())&&Q.buffs.get(tgt.getUniqueId()).expires-Q.now<T.ExpiryWarning)flick=true;}
 ok(flick&&Q.reduction(tgt)===0&&!tgt.getVariables().get('StatusEffects').getChild('RoyalArmor').getChild('Active').getAsBoolean()&&Q.stats.expired>0,'Royal Armor expires after its duration (expiry warning, status cleared)');
 guard=0;while(Q.buffs.size&&guard++<400){step(1,50);freezeAll();st.nextCast=Q.now+30;}
 ok(Q.buffs.size===0&&S.getObjects('QueenArmorIcon').length===0,'all Royal Armor icons are removed when the buffs expire');
 const hpB=hpOf(tgt);S.__starCannon.deal(null,tgt,200);const dmgPlain=hpB-hpOf(tgt);info.damage={buffed:dmgBuffed,plain:dmgPlain};
 ok(dmgPlain>dmgBuffed+1,'the same 200 hit deals more once Royal Armor is gone ('+dmgBuffed.toFixed(1)+' -> '+dmgPlain.toFixed(1)+')');
 // empowered phase below 50% HP: shorter cooldown, never under the minimum
 h.SetHealth(h.MaxHealth()*.45);step(2,50);
 ok(st.empowered&&Q.stats.empowered===1&&Q.cooldown(st)===Math.max(T.MinimumCooldown,T.EmpoweredCooldown),'below '+Math.round(T.EmpoweredThreshold*100)+'% HP Queen is empowered: cooldown '+Q.cooldown(st)+' s (minimum '+T.MinimumCooldown+')');
 st.nextCast=Q.now;guard=0;while(st.phase!=='walk'||Q.stats.pulses<4){step(1,50);freezeAll();if(guard++>300)break;}
 ok(Math.abs(st.nextCast-Q.now-Q.cooldown(st))<.12,'an empowered Royal Tide is followed by the shorter cooldown');
 // hit flash, then death in the middle of a cast: no pulse after death
 S.__starCannon.deal(null,e,50);step(1,50);ok(st.hitUntil>Q.now&&e.__queenRig.body.tint!==0xffffff,'a hit flashes Queen');
 st.nextCast=Q.now;step(2,50);ok(st.phase==='prep','a test cast begins');const pulses=Q.stats.pulses,pay=V.get('Money').getAsNumber();
 S.__starCannon.deal(null,e,1e9);step(2,50);ok(R.bossKilled&&st.dying,'killing Queen mid-cast ends the encounter');
 ok(V.get('Money').getAsNumber()>=pay+R.chapter.Boss.Reward,'boss defeat pays the configured '+R.chapter.Boss.Reward+' Gold');
 const deathModes=new Set();for(let n=0;n<Math.ceil(cfg.DeathDuration/.05)+6;n++){step(1,50);if(S.getObjects('Enemy').includes(e))deathModes.add(st.mode);}
 ok(Q.stats.pulses===pulses&&!S.getObjects('Enemy').includes(e)&&deathModes.has('Death'),'death animation plays, Queen is removed, no pulse after death');
 ok(S.__monsterDiscovery.has('Queen'),'first defeat records Queen in the Monster Archive');
 V.get('IndexOpen').setBoolean(true);index.category='Monsters';step(3);index.select('Queen');step(3);info.unlockedName=desc(index.detail.name);
 ok(!index.detail.locked&&/QUEEN|Queen/.test(desc(index.detail.name)),'Monster Index now shows Queen, the Drowned Sovereign');V.get('IndexOpen').setBoolean(false);step(3);
 const req=S.__audio.stats.requested;info.sounds=Object.fromEntries(['QueenAppear','QueenStep','QueenScepter','QueenCharge','QueenPulse','QueenArmor','QueenArmorFade','QueenEmpower','QueenHit','QueenDeath'].map(k=>[k,req[k]||0]));
 ok(Object.values(info.sounds).every(n=>n>0),'all ten Queen cues are requested through the audio owner');
 for(let n=0;n<1200&&!R.finished;n++){step(1,50);for(const x of S.getObjects('Enemy'))if(!x.getBehavior('Health').IsDead())S.__starCannon.deal(null,x,1e9);}
 ok(R.finished&&R.validVictory()&&C.save.Completed['2-5'],'boss wave completes and Stage 2-5 is won');
 info.stats=Q.stats;return{checks,mode,info};
})()
