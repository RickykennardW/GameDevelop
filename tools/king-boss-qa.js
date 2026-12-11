// KING, THE CONQUEROR in real gameplay (Stage 3-5 boss wave through the native Levels launch, wave manager, shop and towers):
// intro, movement and animation, Root Binding (prep warning with reticles on the chosen towers, eruption, roots reaching the
// towers, stun badge with countdown), stunned towers really stop firing while an unbound tower keeps firing, the stun ends and the
// towers fire again, stun never exceeds its cap, recasts refresh without stacking and rotate away from the last targets, upgrades
// and stats survive, a sold tower drops its stun, a Fusion tower is bound the same way, no-target casts create nothing,
// empowered phase, death, Monster Index, victory.
//   python -B tools/balance-browser.py tools/king-boss-qa.js validation/king-boss-qa.json [png] --levels [--mode=shot-intro|shot-prep|shot-bound|id]
(async()=>{
 const G=testGame,I=G.getInputManager(),checks=[],info={},wait=ms=>new Promise(r=>setTimeout(r,ms)),mode=globalThis.BALANCE_MODE||'full';let S=G.getSceneStack().getCurrentScene();G.pause(true);
 let pin=null;const ok=(v,m)=>{if(!v)throw Error(m+' | '+JSON.stringify(info).slice(-1800));checks.push(m);},step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){G.getSceneStack().step(ms);I.onFrameEnded();pin?.();}};
 const click=(x,y,layer='CampaignUI')=>{I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step();I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step();};
 const button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 const enter=async name=>{const old=S;for(let i=0;i<400;i++){step();const c=G.getSceneStack().getCurrentScene();if(c&&c!==old&&c.getName()===name)break;await wait(5);}S=G.getSceneStack().getCurrentScene();step(4);ok(S!==old&&S.getName()===name,'native transition reaches '+name);};
 step(4);const C=G.__campaign;if(mode==='id')G.__i18n.set('id');C.save.PrologueDone=true;
 const target=C.config.Levels.find(l=>l.Id==='3-5');C.save.Completed=Object.fromEntries(C.config.Levels.filter(l=>!l.Prologue&&l.Index<target.Index).map(l=>[l.Id,true]));C.persist();
 const U=S.__levelsUI;U.chooseChapter(3);U.chooseLevel('3-5');step(3);button(U.launch);await enter('Game Scene');await wait(400);step(6);
 const R=S.__campaignRun,V=S.getVariables(),K=S.__king,cfg=K.config,T=cfg.RootBinding,last=R.level.Waves.length,IM=G.getImageManager(),tr=s=>s,trId=s=>G.__i18n?.tr?G.__i18n.tr(s):s,P=S.__freePlacement,star=S.__starCannon;
 info.launch={level:R.level.Id,type:R.chapter.Boss.Type};
 ok(R.level.Id==='3-5'&&R.chapter.Boss.Type==='King'&&R.chapter.Boss.Name==='King, the Conqueror','Stage 3-5 boss block selects King, the Conqueror');
 ok(!!S.__jack&&!!S.__queen,'Jack and Queen stay defined; neither is used on Stage 3-5');
 // Chapter 3 mob variants (existing Aethergrove set) apply here; Nova Wisp is locked to its single form
 const EV=S.__enemyVariant;info.variant=EV?.key?.();ok(EV&&EV.key()==='c3'&&EV.chapter().Sheets===false&&!!S.__creatures&&EV.locked('Basic'),'Aethergrove uses its own creatures (no recolour) on Stage 3-5 and Nova Wisp stays locked');
 V.get('IndexOpen').setBoolean(true);const index=S.__unitIndex;index.category='Monsters';step(3);index.select('King');step(3);
 const desc=d=>typeof d==='string'?d:d?.text??d?.getString?.()??'';
 ok(index.detail.id==='King'&&index.detail.locked&&!/King/.test(desc(index.detail.name)),'Monster Index lists King as a locked silhouette, no name before the fight');
 V.get('IndexOpen').setBoolean(false);step(3);
 // boss wave
 V.get('Wave').setNumber(last-1);R.started=new Set(Array.from({length:last-1},(_,i)=>i+1));R.pendingWave=true;step(2);
 const W=S.__waveManager;ok(W.queue[0]==='King','boss wave queue opens with King');W.elapsed=V.get('SpawnInterval').getAsNumber();step(2);
 const B=R.boss,e=B.enemy,h=e.getBehavior('Health'),st=e.__kingState;
 ok(B&&e.getVariables().get('EnemyType').getAsString()==='King'&&e.getVariables().get('CampaignBoss').getAsBoolean()&&h.MaxHealth()===R.chapter.Boss.HP,'King is the native boss enemy with the configured '+R.chapter.Boss.HP+' HP');
 ok(e.getWidth()===cfg.LogicalSize&&e.getHitBoxes().length>0&&e.getOpacity()===0,'King keeps an invisible logical hitbox of '+cfg.LogicalSize+' px');
 info.bar=[R.bossName.text,R.bossSub.text,R.bossSub.visible];
 ok(R.bossUI.visible&&R.bossName.text.includes(tr('KING, THE CONQUEROR').split(',')[0])&&(!R.bossSub.visible||R.bossSub.text==='THE CONQUEROR'&&(mode!=='id'||trId('THE CONQUEROR')!=='THE CONQUEROR')),'boss bar shows King with his title');
 const mobs=()=>S.getObjects('Enemy').filter(x=>x!==e&&!x.getBehavior('Health').IsDead());
 // intro
 ok(K.intro&&K.stats.intros===1&&st.introUntil>K.now,'boss intro starts with King');const p0=[e.getX(),e.getY()];
 let titleSeen=false,darkSeen=false,mound=false,lit=false,swing=false;
 for(let n=0;n<Math.ceil(cfg.Intro.Duration/.05)+4;n++){step(1,50);const q=(K.now-(K.intro?.start??0))/cfg.Intro.Duration;
  if(K.title?.visible&&K.title.alpha>.5&&K.title.name_.text===tr(cfg.Intro.Title)&&K.title.sub.text===tr(cfg.Intro.Subtitle)&&K.title.chap.text===tr(cfg.Intro.Chapter))titleSeen=true;
  if(K.shade.geometry.graphicsData.length>0)darkSeen=true;if(K.fx.some(f=>f.kind==='introMound'))mound=true;if(K.intro&&q>.62&&q<.8&&e.__kingRig.body.tint>0x202020)lit=true;if(st.mode==='Attack')swing=true;
  if(K.intro&&(e.getX()!==p0[0]||e.getY()!==p0[1]))info.introDrift=[e.getX()-p0[0],e.getY()-p0[1]];
  if(mode==='shot-intro'&&q>.6)return{checks,mode,info};}
 ok(darkSeen&&mound&&lit&&swing&&titleSeen,'intro darkens the field, roots and a rune break the ground, King emerges, lights up, swings his greatclub; title KING / THE CONQUEROR / '+cfg.Intro.Chapter);
 for(let n=0;n<20&&st.mode==='Attack';n++)step(1,50);
 ok(!K.intro&&!K.title&&!info.introDrift,'intro ends cleanly; King held his place during it');
 const resOf=t=>{const b=t?.baseTexture;for(const d of ['Down','Up','Left','Right']){const x=IM.getPIXITexture(cfg.Views[d].Image);if(x.baseTexture===b)return cfg.Views[d].Image;}return '';};
 const modes=new Set();let moved=0;for(let n=0;n<40;n++){step(1,50);modes.add(st.mode);moved=Math.hypot(e.getX()-p0[0],e.getY()-p0[1]);}
 info.walkModes=[...modes];ok(moved>15&&modes.has('Move')&&/assets\/enemies\/king\/King_(Down|Up|Left|Right)\.png/.test(resOf(e.__kingRig.body.texture)),'King marches along the route with his Move animation from the King atlas');
 info.hint=R.bossHint.text;ok(R.bossHint.text===tr('ROOT BINDING IMMINENT')||new RegExp(tr('ROOT BINDING IN {n} S').replace('{n}','\\d+')).test(R.bossHint.text),'boss bar shows the Root Binding countdown ('+R.bossHint.text+')');
 // walk until the first cast is close, then build a defense around him through the real shop
 let guard=0;while(st.phase==='walk'&&st.nextCast-K.now>1.2&&guard++<900)step(1,50);
 ok(st.phase==='walk'&&guard<900,'King walks until the first Root Binding is due ('+(st.nextCast-st.introUntil).toFixed(1)+' s after the intro)');
 const hold={x:e.getX(),y:e.getY()},freeze=()=>{e.setPosition(hold.x,hold.y);};
 V.get('Money').setNumber(60000);const shop=S.__towerShopUI,cx=e.getCenterXInScene(),cy=e.getCenterYInScene();
 const sites=(lo,hi)=>{const out=[];for(let y=cy-hi;y<=cy+hi;y+=12)for(let x=cx-hi;x<=cx+hi;x+=12){const d=Math.hypot(x-cx,y-cy);if(d>=lo&&d<=hi)out.push([x,y,d]);}return out.sort((a,b)=>a[2]-b[2]);};
 const buy=(type,lo,hi)=>{V.get('SelectedTower').setNumber(0);P.stop?.();const spot=sites(lo,hi).find(([x,y])=>P.validate(type,x,y).valid);if(!spot)return null;const card=shop.cards.find(c=>c.item.Type===type).background;
  click(card.getCenterXInScene(),card.getCenterYInScene(),card.getLayer());click(spot[0],spot[1],'');const t=S.getObjects(type).find(t=>Math.hypot(P.center(t)[0]-spot[0],P.center(t)[1]-spot[1])<.1);V.get('SelectedTower').setNumber(0);P.stop?.();I.onMouseMove(1100,20);step(2);return t;};
 const near=[];for(let i=0;i<4;i++){const t=buy('StarCannonTower',50,T.Radius-15);if(t)near.push(t);freeze();}
 const far=buy('StarCannonTower',T.Radius+60,T.Radius+180);freeze();
 pin=freeze;   // the tower checks keep King next to the cluster he is binding
 info.placed={near:near.length,far:!!far};ok(near.length===4&&far,'four Star Cannons placed inside his reach and one outside it, through the real shop');
 star.upgrade(near[0],1);star.upgrade(near[0],1);star.upgrade(near[1],1);const lvl=t=>[t.getVariables().get('Path1Level').getAsNumber(),t.getVariables().get('Path2Level').getAsNumber()];
 const dmg=t=>t.getVariables().get('DamageDealt').getAsNumber(),stats0=new Map(near.map(t=>[t,JSON.stringify([lvl(t),t.getVariables().get('AttackRange').getAsNumber(),t.getVariables().get('AttackInterval').getAsNumber(),t.getVariables().get('Damage').getAsNumber()])]));
 // prep: warning, chosen towers marked, King holds still
 guard=0;while(st.phase==='walk'&&guard++<100){step(1,50);}
 ok(st.phase==='prep'&&K.stats.casts===1&&K.fx.some(f=>f.kind==='rune'),'Root Binding begins: King stops and the root rune opens at his feet');
 const chosen=st.targets.slice();info.chosen=chosen.map(t=>near.indexOf(t));
 ok(chosen.length===T.MaxTowers&&!chosen.includes(far)&&chosen.includes(near[0])&&chosen.includes(near[1]),'he marks the '+T.MaxTowers+' most invested towers in reach (never the one outside)');
 info.hintPrep=R.bossHint.text;ok(R.bossHint.text===tr('ROOT BINDING - CASTING'),'boss bar warns ROOT BINDING - CASTING during the prep');
 if(mode==='shot-prep'){step(Math.round(T.PrepDuration/.05)-6,50);return{checks,mode,info};}
 const pPrep=[e.getX(),e.getY()];while(st.phase==='prep')step(1,50);
 ok(Math.hypot(e.getX()-pPrep[0],e.getY()-pPrep[1])<.01&&st.phase==='erupt'&&K.stats.eruptions===1,'after '+T.PrepDuration+' s of warning the greatclub slams down (King held still)');
 ok(K.roots.length===T.MaxTowers&&K.roots.every(r=>chosen.includes(r.tower)),'roots erupt toward each chosen tower');
 guard=0;while(K.boundCount()<chosen.length&&guard++<40)step(1,50);
 const free=near.find(t=>!chosen.includes(t));
 ok(chosen.every(t=>K.stunned(t))&&!K.stunned(free)&&!K.stunned(far),'the roots bind the chosen towers; the others stay free');
 ok(S.getObjects('StarCannonTower').length===5,'no tower is destroyed or removed by the bind');
 if(mode==='shot-bound'){step(6,50);return{checks,mode,info};}
 // stunned towers cannot fire; the free tower keeps firing (King and his wave are in range)
 const bound0=K.now;step(10,50);const d0=new Map(near.map(t=>[t,dmg(t)])),shot0=new Map(near.map(t=>[t,t.getVariables().get('TargetId').getAsNumber()]));
 for(let n=0;n<24;n++)step(1,50);
 info.during=near.map(t=>+(dmg(t)-d0.get(t)).toFixed(1));
 ok(chosen.every(t=>dmg(t)===d0.get(t)&&t.getVariables().get('TargetId').getAsNumber()===0),'bound towers deal no damage and hold no target while stunned');
 ok(dmg(free)>d0.get(free),'the unbound tower keeps firing during the stun');
 const badge=K.badgePool.filter(b=>b.c.visible);ok(badge.length===chosen.length&&badge.every(b=>/\d/.test(b.text.text)),'each bound tower shows the stun badge with a countdown ('+badge.map(b=>b.text.text).join(', ')+')');
 // upgrade a bound tower: allowed, stays bound, permanent stats change only through the upgrade
 const up=chosen.find(t=>t!==near[0]);const before=lvl(up);ok(star.upgrade(up,2)&&lvl(up)[1]===before[1]+1&&K.stunned(up),'a bound tower can still be upgraded and stays bound');
 // the cap: a refresh never pushes a stun beyond MaxStunDuration from now
 K.stun(chosen[0]);K.stun(chosen[0]);ok(K.stunLeft(chosen[0])<=T.MaxStunDuration+1e-6,'repeated binds refresh the stun to at most '+T.MaxStunDuration+' s, never stacking');
 // release
 guard=0;while(chosen.some(t=>K.stunned(t))&&guard++<200)step(1,50);info.stunFor=+(K.now-bound0).toFixed(2);
 ok(chosen.every(t=>!K.stunned(t))&&K.stats.released>=chosen.length&&K.stats.maxStun<=T.MaxStunDuration+.06,'every stun ends on its own (longest '+K.stats.maxStun.toFixed(2)+' s)');
 const d1=new Map(chosen.map(t=>[t,dmg(t)]));for(let n=0;n<40;n++)step(1,50);info.after=chosen.map(t=>+(dmg(t)-d1.get(t)).toFixed(1));
 ok(chosen.filter(t=>dmg(t)>d1.get(t)).length>=1,'released towers fire again');
 ok(near.filter(t=>t!==up).every(t=>stats0.get(t)===JSON.stringify([lvl(t),t.getVariables().get('AttackRange').getAsNumber(),t.getVariables().get('AttackInterval').getAsNumber(),t.getVariables().get('Damage').getAsNumber()])),'levels, range, interval and damage are unchanged after the stun');
 while(st.phase!=='walk')step(1,50);
 const cd=st.nextCast-st.lastCastEnd;ok(Math.abs(cd-T.Cooldown)<.12,'next Root Binding in '+cd.toFixed(2)+' s (configured '+T.Cooldown+' s)');
 // second cast: the tower left free last time is now preferred over a repeat; then sell a bound tower mid-stun
 for(const t of near)t.getVariables();
 st.nextCast=K.now;guard=0;while(st.phase!=='erupt'&&guard++<100){step(1,50);freeze();}
 info.second=st.targets.map(t=>near.indexOf(t));ok(st.targets.includes(free),'the next cast rotates to the tower that was spared last time');
 guard=0;while(K.boundCount()<st.targets.length&&guard++<40){step(1,50);freeze();}
 const victim=st.targets[0],vid=victim.getUniqueId(),money=V.get('Money').getAsNumber(),inv=victim.getVariables().get('TotalInvestment').getAsNumber();
 V.get('Money').setNumber(money+Math.floor(inv*V.get('SellRefundRate').getAsNumber()+1e-8));victim.deleteFromScene();step(3,50);   // the Selected panel's Sell action
 ok(!K.stuns.has(vid)&&K.stats.sold>=1&&K.badgePool.filter(b=>b.c.visible).length===K.boundCount(),'selling a bound tower removes its stun and badge at once');
 guard=0;while((K.boundCount()||st.phase!=='walk')&&guard++<200){step(1,50);freeze();}
 // a Fusion tower is bound like any other: build a Starburst next to him through the real Fusion flow
 const F=S.__fusion;const mk=(a,b)=>{const t=buy('StarCannonTower',60,T.Radius-60);for(let n=0;n<a;n++)star.upgrade(t,1);for(let n=0;n<b;n++)star.upgrade(t,2);return t;};
 for(const t of S.getObjects('StarCannonTower').slice())if(t!==far){t.deleteFromScene();}step(3,50);
 V.get('Money').setNumber(60000);const A=mk(5,2),Bt=mk(2,5);let fusion=null;info.fuse={A:A&&lvl(A),B:Bt&&lvl(Bt)};
 const fb=A&&Bt&&F.begin(A),fc=fb&&F.choose(Bt);info.fuse.begin=!!fb;info.fuse.choose=!!fc;info.fuse.why=F.reason?.(A,Bt)||F.lastError||'';
 if(fc){const xy=P.center(A);click(xy[0],xy[1],'');step(10,50);fusion=S.getObjects('StarCannonTower').find(t=>star.isFusion(t));}
 info.fusion=!!fusion;ok(!!fusion,'a Starburst Fusion is built in his reach through the real Fusion flow');
 S.getTimeManager().setTimeScale(1);st.nextCast=K.now;guard=0;while(!K.stunned(fusion)&&guard++<120){step(1,50);freeze();}
 const fd=dmg(fusion);step(20,50);freeze();
 ok(K.stunned(fusion)&&dmg(fusion)===fd,'the Fusion tower is bound and cannot fire while stunned');
 guard=0;while(K.stunned(fusion)&&guard++<200){step(1,50);freeze();}const fd2=dmg(fusion);for(let n=0;n<40;n++){step(1,50);freeze();}
 ok(!K.stunned(fusion)&&dmg(fusion)>fd2&&star.isFusion(fusion),'the Fusion is released and fires again, still a Fusion');
 while(st.phase!=='walk'){step(1,50);freeze();}
 // nothing in reach: the slam lands, no roots and no invisible stun
 for(const t of P.towers().slice())t.deleteFromScene();step(3,50);const empty0=K.stats.empty,stun0=K.stats.stunned;st.nextCast=K.now;guard=0;while(st.phase!=='recover'&&guard++<100)step(1,50);
 ok(K.stats.empty===empty0+1&&K.stats.stunned===stun0&&K.roots.length===0&&K.stuns.size===0,'with no tower in reach the slam creates no roots and no status');
 while(st.phase!=='walk')step(1,50);
 pin=null;
 // empowered phase
 h.SetHealth(h.MaxHealth()*.45);step(2,50);
 ok(st.empowered&&K.stats.empowered===1&&K.cooldown(st)===Math.max(T.MinimumCooldown,T.EmpoweredCooldown)&&T.StunDuration<=T.MaxStunDuration,'below '+Math.round(T.EmpoweredThreshold*100)+'% HP King is empowered: cooldown '+K.cooldown(st)+' s, stun still capped at '+T.MaxStunDuration+' s');
 // hit, then death mid-cast
 star.deal(null,e,50);step(1,50);ok(st.hitUntil>K.now&&e.__kingRig.body.tint!==0xffffff,'a hit flashes King');
 st.nextCast=K.now;step(2,50);ok(st.phase==='prep','a test cast begins');const pay=V.get('Money').getAsNumber(),er=K.stats.eruptions;
 star.deal(null,e,1e9);step(2,50);ok(R.bossKilled&&st.dying,'King can be defeated mid-cast');
 ok(V.get('Money').getAsNumber()>=pay+R.chapter.Boss.Reward,'boss defeat pays the configured '+R.chapter.Boss.Reward+' Gold');
 const deathModes=new Set();for(let n=0;n<Math.ceil(cfg.DeathDuration/.05)+6;n++){step(1,50);if(S.getObjects('Enemy').includes(e))deathModes.add(st.mode);}
 ok(K.stats.eruptions===er&&!S.getObjects('Enemy').includes(e)&&deathModes.has('Death'),'death animation plays, King is removed, no eruption after death');
 ok(S.__monsterDiscovery.has('King'),'first defeat records King in the Monster Archive');
 V.get('IndexOpen').setBoolean(true);index.category='Monsters';step(3);index.select('King');step(3);info.unlockedName=desc(index.detail.name);
 ok(!index.detail.locked&&/KING|King/.test(desc(index.detail.name)),'Monster Index now shows King, the Conqueror');V.get('IndexOpen').setBoolean(false);step(3);
 const req=S.__audio.stats.requested;info.sounds=Object.fromEntries(['KingAppear','KingStep','KingSwing','KingSlam','KingCharge','KingCrack','KingErupt','KingWrap','KingStun','KingWithdraw','KingEmpower','KingHit','KingDeath'].map(x=>[x,req[x]||0]));
 ok(Object.values(info.sounds).every(n=>n>0),'all thirteen King cues are requested through the audio owner');
 for(let n=0;n<1600&&!R.finished;n++){step(1,50);for(const x of S.getObjects('Enemy'))if(!x.getBehavior('Health').IsDead())star.deal(null,x,1e9);}
 ok(R.finished&&R.validVictory()&&C.save.Completed['3-5'],'boss wave completes and Stage 3-5 is won');
 info.stats=K.stats;return{checks,mode,info};
})()
