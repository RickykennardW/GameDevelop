// ACE, THE FROST EXECUTIONER in real gameplay (Stage 4-5 boss wave through the native Levels launch, wave manager, shop and
// towers): intro, movement and animation; HAILSTORM (warning, the 4 most invested towers in reach slowed, measured fire rate
// drops to about 65% with damage per shot unchanged, slow expires, recasts refresh not stack); ICE RAIN (warning, frozen
// towers fire nothing, BREAK ICE 0/5..5/5 through real mouse clicks and real touch taps on the tower, one press never counts
// twice, UI clicks / empty ground / placement mode do not count, clicks never upgrade, sell or place, auto thaw, Hailstorm
// time resumes after the thaw, freeze never extends past its cap, never every tower on the map); upgrades and selling while
// frozen; Fusion sources and results; empty casts; empowered phase; death; Monster Index; victory.
//   python -B tools/balance-browser.py tools/ace-boss-qa.js validation/ace-boss-qa.json [png] --levels [--mode=shot-intro|shot-hail|shot-rainprep|shot-frozen|id]
(async()=>{
 const G=testGame,I=G.getInputManager(),checks=[],info={},wait=ms=>new Promise(r=>setTimeout(r,ms)),mode=globalThis.BALANCE_MODE||'full';let S=G.getSceneStack().getCurrentScene();G.pause(true);
 let pin=null;const ok=(v,m)=>{if(!v)throw Error(m+' | '+JSON.stringify(info).slice(-1800));checks.push(m);},step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){G.getSceneStack().step(ms);I.onFrameEnded();pin?.();}};
 const click=(x,y,layer='CampaignUI')=>{I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step();I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step();};
 const touch=(x,y,id=7)=>{const [sx,sy]=S.getLayer('').convertInverseCoords(x,y,0,[0,0]);I.onTouchStart(id,sx,sy);step();I.onTouchEnd(id);step();};
 const button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 const enter=async name=>{const old=S;for(let i=0;i<400;i++){step();const c=G.getSceneStack().getCurrentScene();if(c&&c!==old&&c.getName()===name)break;await wait(5);}S=G.getSceneStack().getCurrentScene();step(4);ok(S!==old&&S.getName()===name,'native transition reaches '+name);};
 step(4);const C=G.__campaign;if(mode==='id')G.__i18n.set('id');C.save.PrologueDone=true;
 const target=C.config.Levels.find(l=>l.Id==='4-5');C.save.Completed=Object.fromEntries(C.config.Levels.filter(l=>!l.Prologue&&l.Index<target.Index).map(l=>[l.Id,true]));C.persist();
 const U=S.__levelsUI;U.chooseChapter(4);U.chooseLevel('4-5');step(3);button(U.launch);await enter('Game Scene');await wait(400);step(6);
 const R=S.__campaignRun,V=S.getVariables(),A=S.__ace,cfg=A.config,H=cfg.Hailstorm,Rn=cfg.IceRain,last=R.level.Waves.length,IM=G.getImageManager(),tr=s=>s,trId=s=>G.__i18n?.tr?G.__i18n.tr(s):s,P=S.__freePlacement,star=S.__starCannon;
 info.launch={level:R.level.Id,type:R.chapter.Boss.Type};
 ok(R.level.Id==='4-5'&&R.chapter.Boss.Type==='Ace'&&R.chapter.Boss.Name==='Ace, the Frost Executioner','Stage 4-5 boss block selects Ace, the Frost Executioner');
 ok(!!S.__jack&&!!S.__queen&&!!S.__king,'Jack, Queen and King stay defined; none is used on Stage 4-5');
 const EV=S.__enemyVariant;info.variant=EV?.key?.();ok(EV&&EV.key()==='c4'&&EV.chapter().Sheets===false&&!!S.__creatures&&EV.locked('Basic'),'Frostvoid uses its own creatures (no recolour) on Stage 4-5 and Nova Wisp stays locked');
 V.get('IndexOpen').setBoolean(true);const index=S.__unitIndex;index.category='Monsters';step(3);index.select('Ace');step(3);
 const desc=d=>typeof d==='string'?d:d?.text??d?.getString?.()??'';
 ok(index.detail.id==='Ace'&&index.detail.locked&&!/Ace/.test(desc(index.detail.name)),'Monster Index lists Ace as a locked silhouette, no name before the fight');
 V.get('IndexOpen').setBoolean(false);step(3);
 // boss wave
 V.get('Wave').setNumber(last-1);R.started=new Set(Array.from({length:last-1},(_,i)=>i+1));R.pendingWave=true;step(2);
 const W=S.__waveManager;ok(W.queue[0]==='Ace','boss wave queue opens with Ace');W.elapsed=V.get('SpawnInterval').getAsNumber();step(2);
 const B=R.boss,e=B.enemy,h=e.getBehavior('Health'),st=e.__aceState;
 ok(B&&e.getVariables().get('EnemyType').getAsString()==='Ace'&&e.getVariables().get('CampaignBoss').getAsBoolean()&&h.MaxHealth()===R.chapter.Boss.HP,'Ace is the native boss enemy with the configured '+R.chapter.Boss.HP+' HP');
 ok(e.getWidth()===cfg.LogicalSize&&e.getHitBoxes().length>0&&e.getOpacity()===0,'Ace keeps an invisible logical hitbox of '+cfg.LogicalSize+' px');
 info.bar=[R.bossName.text,R.bossSub.text];
 ok(R.bossUI.visible&&R.bossName.text.includes(tr('Ace, the Frost Executioner').split(',')[0].toUpperCase())&&(!R.bossSub.visible||R.bossSub.text==='THE FROST EXECUTIONER'&&(mode!=='id'||trId('THE FROST EXECUTIONER')!=='THE FROST EXECUTIONER')),'boss bar shows Ace with his title');
 // intro
 ok(A.intro&&A.stats.intros===1&&st.introUntil>A.now,'boss intro starts with Ace');const p0=[e.getX(),e.getY()];
 let titleSeen=false,darkSeen=false,spire=false,burst=false,lit=false,raised=false,wave=false;
 for(let n=0;n<Math.ceil(cfg.Intro.Duration/.05)+4;n++){step(1,50);const q=(A.now-(A.intro?.start??0))/cfg.Intro.Duration;
  if(A.title?.visible&&A.title.alpha>.5&&A.title.name_.text===tr(cfg.Intro.Title)&&A.title.sub.text===tr(cfg.Intro.Subtitle)&&A.title.chap.text===tr(cfg.Intro.Chapter))titleSeen=true;
  if(A.shade.geometry.graphicsData.length>0)darkSeen=true;if(A.pool.some(s=>s.visible&&s.zIndex===29550))spire=true;if(A.intro?.burst)burst=true;if(A.intro&&q>.62&&q<.8&&e.__aceRig.body.alpha>.9)lit=true;if(st.mode==='Ready')raised=true;if(A.intro?.wave)wave=true;
  if(A.intro&&(e.getX()!==p0[0]||e.getY()!==p0[1]))info.introDrift=[e.getX()-p0[0],e.getY()-p0[1]];
  if(mode==='shot-intro'&&q>.62)return{checks,mode,info};}
 info.intro={darkSeen,spire,burst,lit,raised,wave,titleSeen};
 ok(darkSeen&&spire&&burst&&lit&&raised&&wave&&titleSeen,'intro: frost and darkness, an ice spire rises and shatters, Ace emerges lit, raises the glaive, cold shockwave; title ACE / THE FROST EXECUTIONER / '+cfg.Intro.Chapter);
 for(let n=0;n<20&&st.mode==='Ready';n++)step(1,50);
 ok(!A.intro&&!A.title&&!info.introDrift,'intro ends cleanly; Ace held his place during it');
 const resOf=t=>{const b=t?.baseTexture;for(const d of ['Down','Up','Left','Right']){const x=IM.getPIXITexture(cfg.Views[d].Image);if(x.baseTexture===b)return cfg.Views[d].Image;}return '';};
 const modes=new Set();let moved=0;for(let n=0;n<30;n++){step(1,50);modes.add(st.mode);moved=Math.hypot(e.getX()-p0[0],e.getY()-p0[1]);}
 info.walkModes=[...modes];ok(moved>15&&modes.has('Move')&&/assets\/enemies\/ace\/Ace_(Down|Up|Left|Right)\.png/.test(resOf(e.__aceRig.body.texture)),'Ace marches along the route with his Move animation from the Ace atlas');
 info.hint=R.bossHint.text;ok(new RegExp('^('+tr('HAILSTORM IN {n} S').replace('{n}','\\d+')+'|'+tr('ICE RAIN IN {n} S').replace('{n}','\\d+')+')$').test(R.bossHint.text),'boss bar shows the next ability countdown ('+R.bossHint.text+')');
 let guard=0;while(st.phase==='walk'&&st.nextHail-A.now>1.0&&guard++<900)step(1,50);
 ok(st.phase==='walk'&&guard<900&&st.nextHail<st.nextRain,'Hailstorm comes first ('+(st.nextHail-st.introUntil).toFixed(1)+' s after the intro), Ice Rain later ('+(st.nextRain-st.introUntil).toFixed(1)+' s)');
 st.nextHail=st.nextRain=A.now+1e5;   // the test triggers each cast itself once the defense is built and measured
 // a defense around him through the real shop; the test keeps him in place and at full HP while towers are measured
 // a little further along the road, where there is room for six towers (he walks slowly since 2026-12-17)
  {let best=null;for(let k=.05;k<.7;k+=.02){const q=S.__jack.pointAt(k),got=[];for(let y=q.y-190;y<=q.y+190;y+=12)for(let x=q.x-190;x<=q.x+190;x+=12){const d=Math.hypot(x-q.x,y-q.y);if(d>50&&d<190&&got.every(g=>Math.hypot(g[0]-x,g[1]-y)>104)&&P.validate('StarCannonTower',x,y,{cost:0}).valid)got.push([x,y]);}if(!best||got.length>best.n)best={q,n:got.length};if(got.length>7)break;}
   const q=best.q;e.setPosition(q.x-e.getWidth()/2,q.y-e.getHeight()/2);e.getVariables().get('Waypoint').setNumber(q.waypoint);}
 const hold={x:e.getX(),y:e.getY()},freeze=()=>{e.setPosition(hold.x,hold.y);if(h.Health()<h.MaxHealth()*.6)h.SetHealth(h.MaxHealth());};
 V.get('Money').setNumber(90000);const shop=S.__towerShopUI,cx=e.getCenterXInScene(),cy=e.getCenterYInScene();
 const sites=(lo,hi)=>{const out=[];for(let y=cy-hi;y<=cy+hi;y+=12)for(let x=cx-hi;x<=cx+hi;x+=12){const d=Math.hypot(x-cx,y-cy);if(d>=lo&&d<=hi)out.push([x,y,d]);}return out.sort((a,b)=>a[2]-b[2]);};
 const buy=(type,lo,hi)=>{V.get('SelectedTower').setNumber(0);P.stop?.();const spot=sites(lo,hi).find(([x,y])=>P.validate(type,x,y).valid);if(!spot)return null;const card=shop.cards.find(c=>c.item.Type===type).background;
  click(card.getCenterXInScene(),card.getCenterYInScene(),card.getLayer());click(spot[0],spot[1],'');const t=S.getObjects(type).find(t=>Math.hypot(P.center(t)[0]-spot[0],P.center(t)[1]-spot[1])<.1);V.get('SelectedTower').setNumber(0);P.stop?.();I.onMouseMove(1100,20);step(2);return t;};
 const near=[];for(let i=0;i<5;i++){const t=buy('StarCannonTower',50,200);if(t)near.push(t);freeze();}
 const far=buy('StarCannonTower',H.Radius+60,H.Radius+180);freeze();pin=freeze;
 info.placed={near:near.length,far:!!far};ok(near.length===5&&far,'five Star Cannons placed in his reach and one outside it, through the real shop');
 for(let i=0;i<4;i++)star.upgrade(near[i],2);   // the first four are worth more: Hailstorm should pick them
 const lvl=t=>[t.getVariables().get('Path1Level').getAsNumber(),t.getVariables().get('Path2Level').getAsNumber()],num=(t,n)=>t.getVariables().get(n).getAsNumber();
 const shots=t=>num(t,'ShotCounter'),statsOf=t=>JSON.stringify([lvl(t),num(t,'AttackRange'),num(t,'AttackInterval'),num(t,'Damage')]);
 const stats0=new Map(near.map(t=>[t,statsOf(t)]));
 // baseline fire rate (no status) over 6 s
 const s0=new Map(near.map(t=>[t,shots(t)]));step(120,50);const base=new Map(near.map(t=>[t,shots(t)-s0.get(t)]));info.base=near.map(t=>base.get(t));
 ok(near.every(t=>base.get(t)>=4),'every tower fires steadily before the Hailstorm ('+info.base.join(', ')+' shots in 6 s)');
 // HAILSTORM
 st.nextHail=A.now;guard=0;while(st.phase==='walk'&&guard++<100)step(1,50);
 ok(st.phase==='prep'&&st.kind==='hail'&&A.stats.hailCasts===1,'Hailstorm begins: Ace stops and draws the glaive back');
 const hailT=st.targets.slice();info.hailTargets=hailT.map(t=>near.indexOf(t));
 ok(hailT.length===H.MaxTowers&&!hailT.includes(far)&&!hailT.includes(near[4]),'he marks the '+H.MaxTowers+' most invested towers in reach (never the one outside)');
 info.hintHail=R.bossHint.text;ok(R.bossHint.text===tr('HAILSTORM - CASTING'),'boss bar warns HAILSTORM - CASTING');
 if(mode==='shot-hail'){while(st.phase==='prep')step(1,50);step(10,50);return{checks,mode,info};}
 const pPrep=[e.getX(),e.getY()];guard=0;while(st.phase==='prep'&&guard++<100)step(1,50);
 ok(st.phase==='cast'&&A.storms.length===H.MaxTowers&&Math.abs((A.now-st.castStart)-H.PrepDuration)<.11,'after '+H.PrepDuration+' s of warning the hailstorm falls on each marked tower');
 step(10,50);
 ok(hailT.every(t=>A.slowed(t)&&Math.abs(A.rate(t)-(1-H.SlowPercent))<1e-9)&&!A.slowed(near[4])&&!A.slowed(far),'marked towers are slowed by '+Math.round(H.SlowPercent*100)+'%; the others are not');
 ok(A.badgePool.filter(b=>b.c.visible).length===H.MaxTowers,'each slowed tower shows the Hailstorm badge with its timer');
 const s1=new Map(near.map(t=>[t,shots(t)]));step(120,50);const slow=new Map(near.map(t=>[t,shots(t)-s1.get(t)]));info.slow=near.map(t=>slow.get(t));
 const ratio=hailT.reduce((n,t)=>n+slow.get(t),0)/hailT.reduce((n,t)=>n+base.get(t),0),free=slow.get(near[4])/base.get(near[4]);info.ratio=[+ratio.toFixed(2),+free.toFixed(2)];
 ok(hailT.every(t=>slow.get(t)>0)&&ratio>.5&&ratio<.8&&free>.85,'slowed towers still fire, at '+Math.round(ratio*100)+'% of their earlier rate; the free tower keeps '+Math.round(free*100)+'%');
 ok(hailT.every(t=>statsOf(t)===stats0.get(t)),'damage per shot, range and interval stats are unchanged by the slow');
 ok(near.every(t=>t.__starCooldown>=0),'no negative attack cooldowns');
 const r0=A.slowLeft(hailT[0]);A.slow(hailT[0]);A.slow(hailT[0]);ok(A.slowLeft(hailT[0])<=H.Duration+1e-6&&A.rate(hailT[0])===1-H.SlowPercent&&A.stats.slowRefreshed>=2,'a recast refreshes the slow to '+H.Duration+' s, never stacking the reduction');
 guard=0;while(hailT.some(t=>A.slowed(t))&&guard++<400)step(1,50);
 ok(hailT.every(t=>!A.slowed(t)&&A.rate(t)===1)&&A.stats.slowExpired>=H.MaxTowers,'the slow expires on its own and the towers return to full speed');
 const s2=new Map(near.map(t=>[t,shots(t)]));step(120,50);const after=hailT.reduce((n,t)=>n+shots(t)-s2.get(t),0)/hailT.reduce((n,t)=>n+base.get(t),0);info.after=+after.toFixed(2);
 ok(after>.85,'released towers fire at '+Math.round(after*100)+'% of their earlier rate again');
 guard=0;while(st.phase!=='walk'&&guard++<100)step(1,50);
 // ICE RAIN: one target also carries a fresh Hailstorm slow (8 s) to check that the slow resumes after the ice
 st.lastCastEnd=-1e9;st.nextRain=A.now;guard=0;while(st.phase==='walk'&&guard++<100)step(1,50);
 ok(st.phase==='prep'&&st.kind==='rain'&&A.stats.rainCasts===1,'Ice Rain begins: Ace lifts the glaive to the sky');
 const rainT=st.targets.slice();info.rainTargets=rainT.map(t=>near.indexOf(t));
 ok(rainT.length===Rn.MaxTowers&&!rainT.includes(far),'he marks '+Rn.MaxTowers+' towers in reach for Ice Rain');
 info.hintRain=R.bossHint.text;ok(R.bossHint.text===tr('ICE RAIN - CASTING'),'boss bar warns ICE RAIN - CASTING');
 if(mode==='shot-rainprep'){step(Math.round(Rn.PrepDuration/.05)-8,50);return{checks,mode,info};}
 const [T1,T2]=rainT;A.slow(T1);
 guard=0;while(!(A.frozen(T1)&&A.frozen(T2))&&guard++<120)step(1,50);
 ok(A.frozen(T1)&&A.frozen(T2)&&Math.abs((A.now-st.castStart)-(Rn.PrepDuration+Rn.FallDuration*.8))<.15,'after '+Rn.PrepDuration+' s of warning the shards land and both towers are frozen');
 ok(A.rate(T1)===1&&!A.slowed(T1),'the freeze overrides the slow while the tower is frozen');
 if(mode==='shot-frozen'){step(8,50);click(...P.center(T1),'');step(4,50);click(...P.center(T1),'');step(6,50);return{checks,mode,info};}
 const d0=new Map(rainT.map(t=>[t,num(t,'DamageDealt')]));const sh0=new Map(rainT.map(t=>[t,shots(t)]));step(20,50);
 ok(rainT.every(t=>num(t,'DamageDealt')===d0.get(t)&&shots(t)===sh0.get(t)&&num(t,'TargetId')===0),'frozen towers fire nothing and hold no target');
 const label=b=>b.label.visible?b.label.text:'',badges=()=>A.badgePool.filter(b=>b.c.visible),need=Rn.ClicksToBreak;
 ok(badges().filter(b=>label(b)===tr('BREAK ICE: {n}/{n}').replace('{n}','0').replace('{n}',String(need))).length===2,'each frozen tower shows its freeze timer and BREAK ICE: 0/'+need);
 // inputs that must NOT count: the HUD, empty ground, placement mode, a second count in the same frame
 const money=V.get('Money').getAsNumber(),count=P.towers().length,lv=new Map(P.towers().map(t=>[t,JSON.stringify(lvl(t))]));
 const hud=S.getObjects('HUDPanel')[0];click(hud.getCenterXInScene(),hud.getCenterYInScene(),hud.getLayer());
 const [ex,ey]=P.center(T1);click(ex+120,ey+120,'');
 const card=shop.cards.find(c=>c.item.Type==='StarCannonTower').background;click(card.getCenterXInScene(),card.getCenterYInScene(),card.getLayer());click(ex,ey,'');P.stop?.();V.get('SelectedTower').setNumber(0);I.onMouseMove(1100,20);step(2);
 info.ignored=A.clicks(T1);ok(A.clicks(T1)===0,'clicks on the HUD, on empty ground and during tower placement do not chip the ice');
 ok(V.get('Money').getAsNumber()===money&&P.towers().length===count,'and they place, buy or sell nothing');
 ok(A.tap(T1)&&!A.tap(T1)&&A.clicks(T1)===1&&A.stats.ignoredTaps>=1,'one press counts once: a second count in the same frame is ignored');
 // four more real mouse clicks on the frozen tower: 2/5 .. 5/5, the fifth shatters it
 const seen=[A.clicks(T1)];for(let n=0;n<need-1;n++){click(...P.center(T1),'');step(2,50);seen.push(A.frozen(T1)?A.clicks(T1):need);
  if(A.frozen(T1))ok(badges().some(b=>label(b)===tr('BREAK ICE: {n}/{n}').replace('{n}',String(A.clicks(T1))).replace('{n}',String(need))),'the indicator reads BREAK ICE: '+A.clicks(T1)+'/'+need);}
 info.progress=seen;ok(JSON.stringify(seen)===JSON.stringify([1,2,3,4,5])&&!A.frozen(T1)&&A.stats.broken===1,'mouse clicks count 1/5 to 5/5 and the fifth shatters the ice early');
 ok(V.get('Money').getAsNumber()===money&&P.towers().length===count&&P.towers().every(t=>lv.get(t)===JSON.stringify(lvl(t))),'breaking the ice never upgrades, sells or places a tower');
 ok(A.slowed(T1)&&A.rate(T1)===1-H.SlowPercent,'the Hailstorm time left resumes after the ice breaks ('+A.slowLeft(T1).toFixed(1)+' s)');
 const fd=num(T1,'DamageDealt');step(30,50);ok(num(T1,'DamageDealt')>fd,'the freed tower fires again');
 // touch: a second Ice Rain on T2 is refreshed (capped), then three real touch taps chip it; it is upgraded while frozen; then it thaws
 A.freeze(T2);A.freeze(T2);ok(A.freezeLeft(T2)<=Rn.MaxFreezeDuration+1e-6&&A.stats.freezeRefreshed>=2,'repeated Ice Rain never extends a freeze past '+Rn.MaxFreezeDuration+' s');
 const tc=A.clicks(T2);for(let n=0;n<3;n++){touch(...P.center(T2));step(2,50);}
 info.touch=A.clicks(T2);ok(A.clicks(T2)===tc+3&&A.frozen(T2),'touch taps count the same way (3 taps: '+A.clicks(T2)+'/'+need+')');
 V.get('SelectedTower').setNumber(0);const up=lvl(T2);ok(star.upgrade(T2,1)&&lvl(T2)[0]===up[0]+1&&A.frozen(T2),'a frozen tower can still be upgraded and stays frozen');
 guard=0;while(A.frozen(T2)&&guard++<300)step(1,50);
 ok(!A.frozen(T2)&&A.stats.thawed>=1&&A.stats.maxFreeze<=Rn.MaxFreezeDuration+.06,'left alone, the ice thaws on its own after at most '+Rn.MaxFreezeDuration+' s');
 const fd2=num(T2,'DamageDealt');step(30,50);ok(num(T2,'DamageDealt')>fd2,'the thawed tower fires again');
 ok(near.filter(t=>t!==T2&&t!==near[0]).every(t=>statsOf(t)===stats0.get(t)||!rainT.includes(t)),'permanent stats are unchanged by the freeze');
 guard=0;while(st.phase!=='walk'&&guard++<100)step(1,50);
 // selling a frozen tower and fusing a frozen source leave no status behind
 const victim=near[4];A.freeze(victim);A.slow(victim);const vid=victim.getUniqueId();victim.deleteFromScene();step(3,50);
 ok(!A.freezes.has(vid)&&!A.slows.has(vid)&&A.stats.sold>=2,'selling a frozen, slowed tower removes both statuses and their badges');
 const F=S.__fusion;for(const t of P.towers().slice())if(t!==far)t.deleteFromScene();step(3,50);V.get('Money').setNumber(90000);
 const mk=(a,b)=>{const t=buy('StarCannonTower',60,170);for(let n=0;n<a;n++)star.upgrade(t,1);for(let n=0;n<b;n++)star.upgrade(t,2);return t;};
 const SA=mk(5,2),SB=mk(2,5);A.freeze(SA);const said=SA.getUniqueId();let fusion=null;
 const fb=SA&&SB&&F.begin(SA),fc=fb&&F.choose(SB);if(fc){const xy=P.center(SA);click(xy[0],xy[1],'');step(10,50);fusion=S.getObjects('StarCannonTower').find(t=>star.isFusion(t));}
 info.fusion={begin:!!fb,choose:!!fc,made:!!fusion};S.getTimeManager().setTimeScale(1);
 ok(!!fusion&&!A.freezes.has(said)&&!A.frozen(fusion),'fusing a frozen tower works and leaves no orphaned ice (the Starburst starts free)');
 A.freeze(fusion);step(16,50);const ffd=num(fusion,'DamageDealt'),ffs=shots(fusion);step(30,50);info.fusionFrozen=[num(fusion,'DamageDealt')-ffd,shots(fusion)-ffs];ok(A.frozen(fusion)&&num(fusion,'DamageDealt')===ffd&&shots(fusion)===ffs,'a frozen Fusion fires nothing (shots already in flight land first)');
 for(let n=0;n<need;n++){click(...P.center(fusion),'');step(2,50);}ok(!A.frozen(fusion)&&star.isFusion(fusion),'five clicks free the Fusion, still a Fusion');
 A.slow(fusion);ok(A.rate(fusion)===1-H.SlowPercent,'the Hailstorm slows a Fusion the same way');A.drop(A.slows,A.slows.get(fusion.getUniqueId()),null);
 // never every tower: with two towers on the map, Ice Rain freezes one
 for(const t of P.towers().slice())if(t!==fusion)t.deleteFromScene();step(3,50);const lone=buy('StarCannonTower',60,170);step(2,50);
 st.lastCastEnd=-1e9;st.nextRain=A.now;guard=0;while(st.phase==='walk'&&guard++<100)step(1,50);
 info.twoTowers=st.targets.length;ok(P.towers().length===2&&st.targets.length===1,'with two towers on the map Ice Rain freezes only one: never every tower');
 guard=0;while(st.phase!=='walk'&&guard++<200)step(1,50);for(const r of [...A.freezes.values()])A.drop(A.freezes,r,null);
 // nothing in reach: no storm, no status
 for(const t of P.towers().slice())t.deleteFromScene();step(3,50);const fz=A.stats.frozen,sl=A.stats.slowed;
 st.lastCastEnd=-1e9;st.nextHail=A.now;guard=0;while(st.phase!=='recover'&&guard++<120)step(1,50);guard=0;while(st.phase!=='walk'&&guard++<100)step(1,50);
 st.lastCastEnd=-1e9;st.nextRain=A.now;guard=0;while(st.phase!=='recover'&&guard++<120)step(1,50);guard=0;while(st.phase!=='walk'&&guard++<100)step(1,50);
 ok(A.stats.emptyHail>=1&&A.stats.emptyRain>=1&&A.stats.frozen===fz&&A.stats.slowed===sl&&A.storms.length===0,'with no tower in reach both casts create no storm and no status');
 ok(A.now-st.lastCastEnd<1&&st.nextHail-A.now>=cfg.MinimumGap-1e-6&&st.nextRain-A.now>=cfg.MinimumGap-1e-6,'the two abilities never start within '+cfg.MinimumGap+' s of each other');
 pin=null;
 // empowered phase
 h.SetHealth(h.MaxHealth()*.45);step(2,50);
 ok(st.empowered&&A.stats.empowered===1&&A.cooldown(st,H)===Math.max(H.MinimumCooldown,H.EmpoweredCooldown)&&A.cooldown(st,Rn)===Math.max(Rn.MinimumCooldown,Rn.EmpoweredCooldown)&&Rn.FreezeDuration<=Rn.MaxFreezeDuration,
  'below half HP Ace is empowered: cooldowns '+A.cooldown(st,H)+' s / '+A.cooldown(st,Rn)+' s, freeze still capped at '+Rn.MaxFreezeDuration+' s');
 guard=0;while(A.stats.sweeps<1&&guard++<200)step(1,50);ok(A.stats.sweeps>=1,'empowered Ace sweeps his glaive aggressively between casts');
 star.deal(null,e,50);step(1,50);ok(st.hitUntil>A.now&&e.__aceRig.body.tint!==0xffffff,'a hit flashes Ace');
 st.lastCastEnd=-1e9;st.nextRain=A.now;step(2,50);ok(st.phase==='prep','a test cast begins');const pay=V.get('Money').getAsNumber();
 star.deal(null,e,1e9);step(2,50);ok(R.bossKilled&&st.dying,'Ace can be defeated mid-cast');
 ok(V.get('Money').getAsNumber()>=pay+R.chapter.Boss.Reward,'boss defeat pays the configured '+R.chapter.Boss.Reward+' Gold');
 const deathModes=new Set();for(let n=0;n<Math.ceil(cfg.DeathDuration/.05)+6;n++){step(1,50);if(S.getObjects('Enemy').includes(e))deathModes.add(st.mode);}
 ok(!S.getObjects('Enemy').includes(e)&&deathModes.has('Death')&&A.freezes.size===0,'death animation plays, Ace is removed, no ice lands after death');
 ok(S.__monsterDiscovery.has('Ace'),'first defeat records Ace in the Monster Archive');
 V.get('IndexOpen').setBoolean(true);index.category='Monsters';step(3);index.select('Ace');step(3);info.unlockedName=desc(index.detail.name);
 ok(!index.detail.locked&&/ACE|Ace/.test(desc(index.detail.name)),'Monster Index now shows Ace, the Frost Executioner');V.get('IndexOpen').setBoolean(false);step(3);
 const req=S.__audio.stats.requested,cues=['AceAppear','AceStep','AceSwing','AceHailCharge','AceHailStorm','AceShards','AceSlow','AceRainCharge','AceRainImpact','AceFreeze','AceTap','AceShatter','AceThaw','AceEmpower','AceHit','AceDeath'];
 info.sounds=Object.fromEntries(cues.map(x=>[x,req[x]||0]));ok(Object.values(info.sounds).every(n=>n>0),'all '+cues.length+' Ace cues are requested through the audio owner');
 for(let n=0;n<1600&&!R.finished;n++){step(1,50);for(const x of S.getObjects('Enemy'))if(!x.getBehavior('Health').IsDead())star.deal(null,x,1e9);}
 ok(R.finished&&R.validVictory()&&C.save.Completed['4-5'],'boss wave completes and Stage 4-5 is won');
 info.stats=A.stats;return{checks,mode,info};
})()
