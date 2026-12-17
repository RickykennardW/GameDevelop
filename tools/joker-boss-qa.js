// JOKER, THE FINAL CONDUCTOR in real gameplay (Stage 5-5 final boss wave through the native Levels launch; Chapter 5 is
// revealed with C.revealSecret() first, as the campaign does): intro with the four Archon cards, floating movement, the
// Conductor's Repertoire (each card drawn, raised, revealed and cast through the Jack, Queen, King and Ace runtimes), the
// scheduler (deck, no repeat, cooldowns, global recovery), the three phases (thresholds, corrupted sprites, banner, combos,
// no cast interrupted, no HP reset), hard-control rules (no stun on a frozen tower, no freeze on a stunned tower, grace, never
// every tower), the five-click break, upgrades / selling / Fusion under his statuses, death mid-cast, Monster Index, victory.
//   python -B tools/balance-browser.py tools/joker-boss-qa.js validation/joker-boss-qa.json [png] --levels [--mode=id|shot-intro|shot-card|shot-final]
(async()=>{
 const G=testGame,I=G.getInputManager(),checks=[],info={},wait=ms=>new Promise(r=>setTimeout(r,ms)),mode=globalThis.BALANCE_MODE||'full';let S=G.getSceneStack().getCurrentScene();G.pause(true);
 let pin=null;const ok=(v,m)=>{if(!v)throw Error(m+' | '+JSON.stringify(info).slice(-2200));checks.push(m);},step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){G.getSceneStack().step(ms);I.onFrameEnded();pin?.();}};
 const click=(x,y,layer='CampaignUI')=>{I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step();I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step();};
 const touch=(x,y,id=7)=>{const [sx,sy]=S.getLayer('').convertInverseCoords(x,y,0,[0,0]);I.onTouchStart(id,sx,sy);step();I.onTouchEnd(id);step();};
 const button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 const enter=async name=>{const old=S;for(let i=0;i<400;i++){step();const c=G.getSceneStack().getCurrentScene();if(c&&c!==old&&c.getName()===name)break;await wait(5);}S=G.getSceneStack().getCurrentScene();step(4);ok(S!==old&&S.getName()===name,'native transition reaches '+name);};
 step(4);const C=G.__campaign;if(mode==='id')G.__i18n.set('id');C.save.PrologueDone=true;
 const target=C.config.Levels.find(l=>l.Id==='5-5');C.save.Completed=Object.fromEntries(C.config.Levels.filter(l=>!l.Prologue&&l.Index<target.Index).map(l=>[l.Id,true]));C.persist();
 ok(!C.chapterVisible(5),'Chapter 5 is still hidden in a normal save');C.revealSecret();
 const U=S.__levelsUI;U.chooseChapter(5);U.chooseLevel('5-5');step(3);button(U.launch);await enter('Game Scene');await wait(400);step(6);
 const R=S.__campaignRun,V=S.getVariables(),JK=S.__joker,cfg=JK.config,P0=cfg.Repertoire,last=R.level.Waves.length,IM=G.getImageManager(),tr=s=>s,P=S.__freePlacement,star=S.__starCannon;
 const Jk=S.__jack,Q=S.__queen,K=S.__king,A=S.__ace;
 if(mode==='id'){const T=G.__i18n,keys=[...P0.Phases.map(p=>p.Name),'A CARD IS DRAWN','ROOT DOMINION - CASTING','FROST CATASTROPHE: ICE RAIN - CASTING','NEXT CARD IN 5 S',cfg.Intro.Subtitle,cfg.EnemyType?.Name||'Joker, the Final Conductor'];info.idText=keys.map(k=>T.tr(k));
  ok(T.lang==='id'&&keys.every(k=>T.tr(k)!==k),'Bahasa Indonesia: every Joker bar, phase and title string is translated ('+info.idText.slice(0,3).join(' / ')+')');}
 info.launch={level:R.level.Id,type:R.chapter.Boss.Type,index:R.level.Index,of:C.config.Levels.length};
 ok(R.level.Id==='5-5'&&R.chapter.Boss.Type==='Joker'&&R.chapter.Boss.Name==='Joker, the Final Conductor','Stage 5-5 boss block selects Joker, the Final Conductor');
 ok(R.level.Index===C.config.Levels.length,'Stage 5-5 is the last campaign level');
 ok(!!Jk&&!!Q&&!!K&&!!A,'the Jack, Queen, King and Ace runtimes are loaded on Stage 5-5 (Joker casts through them)');
 const EV=S.__enemyVariant;info.variant=EV?.key?.();ok(EV&&EV.key()==='c5'&&EV.chapter().Sheets===false&&!!S.__creatures&&EV.locked('Basic'),'Celestial Nexus uses its own creatures (no recolour) on Stage 5-5 and Nova Wisp stays locked');
 V.get('IndexOpen').setBoolean(true);const index=S.__unitIndex;index.category='Monsters';step(3);index.select('Joker');step(3);
 const desc=d=>typeof d==='string'?d:d?.text??d?.getString?.()??'';
 ok(index.detail.id==='Joker'&&index.detail.locked&&!/Joker/i.test(desc(index.detail.name)),'Monster Index lists Joker as a locked silhouette, no name before the fight');
 V.get('IndexOpen').setBoolean(false);step(3);
 // boss wave
 V.get('Wave').setNumber(last-1);R.started=new Set(Array.from({length:last-1},(_,i)=>i+1));R.pendingWave=true;step(2);
 const W=S.__waveManager;ok(W.queue[0]==='Joker','boss wave queue opens with Joker');W.elapsed=V.get('SpawnInterval').getAsNumber();step(2);
 const B=R.boss,e=B.enemy,h=e.getBehavior('Health'),st=e.__jokerState;
 ok(B&&e.getVariables().get('EnemyType').getAsString()==='Joker'&&e.getVariables().get('CampaignBoss').getAsBoolean()&&h.MaxHealth()===R.chapter.Boss.HP,'Joker is the native boss enemy with the configured '+R.chapter.Boss.HP+' HP');
 ok(e.getWidth()===cfg.LogicalSize&&e.getHitBoxes().length>0&&e.getOpacity()===0,'Joker keeps an invisible logical hitbox of '+cfg.LogicalSize+' px');
 info.bar=[R.bossName.text,R.bossSub.text];
 ok(R.bossUI.visible&&R.bossName.text.includes('JOKER')&&R.bossSub.text===P0.Phases[0].Name,'boss bar shows Joker and PHASE I — THE ORCHESTRATOR');
 ok(R.chapter.Boss.ShieldPercent===0&&R.chapter.Boss.Reserves.length===0,'the old Chapter 5 shield and reserves are gone: Joker fights with his cards');
 // intro
 ok(JK.intro&&JK.stats.intros===1&&st.introUntil>JK.now,'boss intro starts with Joker');const p0=[e.getX(),e.getY()];
 let titleSeen=false,darkSeen=false,cards=0,portal=false,lit=false,raised=false,wave=false;
 for(let n=0;n<Math.ceil(cfg.Intro.Duration/.05)+4;n++){step(1,50);const q=(JK.now-(JK.intro?.start??0))/cfg.Intro.Duration;
  if(JK.title?.visible&&JK.title.alpha>.5&&JK.title.name_.text===cfg.Intro.Title&&JK.title.sub.text===cfg.Intro.Subtitle&&JK.title.chap.text===cfg.Intro.Chapter)titleSeen=true;
  if(JK.shade.geometry.graphicsData.length>0)darkSeen=true;if(JK.intro&&q<.75)cards=Math.max(cards,JK.pool.filter(s=>s.visible).length);if(JK.intro?.portal)portal=true;
  if(JK.intro&&q>.7&&q<.9&&e.__jokerRig.body.alpha>.9)lit=true;if(st.mode==='Cast'&&JK.intro)raised=true;if(JK.intro?.wave)wave=true;
  if(JK.intro&&(e.getX()!==p0[0]||e.getY()!==p0[1]))info.introDrift=[e.getX()-p0[0],e.getY()-p0[1]];
  if(mode==='shot-intro'&&q>.8)return{checks,mode,info};}
 info.intro={darkSeen,cards,portal,lit,raised,wave,titleSeen};
 ok(darkSeen&&cards>=4&&portal&&lit&&raised&&wave&&titleSeen,'intro: darkness, four Archon cards appear and turn, a purple portal, Joker rises lit, raises the scepter, four colours fold into one shockwave; title JOKER / THE FINAL CONDUCTOR / '+cfg.Intro.Chapter);
 for(let n=0;n<20&&JK.intro;n++)step(1,50);
 ok(!JK.intro&&!JK.title&&!info.introDrift,'intro ends cleanly; Joker held his place during it');
 const resOf=t=>{const b=t?.baseTexture;for(const set of ['Views','ViewsCorrupt'])for(const d of ['Down','Up','Left','Right']){const x=JK.image(cfg[set][d].Image)||IM.getPIXITexture(cfg[set][d].Image);if(x?.baseTexture===b)return cfg[set][d].Image;}return '';};
 const modes=new Set();let moved=0,bobs=new Set();for(let n=0;n<30;n++){step(1,50);modes.add(st.mode);moved=Math.hypot(e.getX()-p0[0],e.getY()-p0[1]);bobs.add(Math.round(e.__jokerRig.body.position.y*4));}
 info.walk={modes:[...modes],moved,img:resOf(e.__jokerRig.body.texture),bob:bobs.size};
 ok(moved>15&&modes.has('Move')&&/assets\/enemies\/joker\/Joker_(Down|Up|Left|Right)\.png/.test(info.walk.img)&&bobs.size>3,'Joker floats along the route (Move animation from the Phase I atlas, a gentle hover)');
 const orbit=e.__jokerRig.back.children.length+e.__jokerRig.front.children.length;info.orbit=orbit;ok(orbit===4,'four cards orbit him, split behind and in front of his body');
 info.hint=R.bossHint.text;ok(new RegExp('^'+tr('NEXT CARD IN {n} S').replace('{n}','\\d+')+'$').test(R.bossHint.text),'boss bar counts down to the next card ('+R.bossHint.text+')');
 let guard=0;while(st.phase==='walk'&&guard++<900)step(1,50);
 ok(st.phase==='select'&&JK.stats.selects===1&&Math.abs((st.castStart-st.introUntil)-P0.FirstDelay)<.2,'the first card is drawn '+P0.FirstDelay+' s after the intro');
 // abandon that natural first card: the test builds a defense first and triggers each card itself
 // the defense is measured a little further along the road, where there is room for six towers (he walks slowly since 2026-12-17)
 const hold={x:st.hold.x,y:st.hold.y},keep=()=>{e.setPosition(hold.x,hold.y);if(h.Health()<h.MaxHealth()*.75&&st.stage===0)h.SetHealth(h.MaxHealth());V.get('Lives').setNumber(99);};
 guard=0;while(st.phase!=='walk'&&guard++<200)step(1,50);st.next=JK.now+1e5;{const q=V.get('MonsterPathPoints').toJSObject()[e.getVariables().get('Waypoint').getAsNumber()],dx=q.X-e.getCenterXInScene(),dy=q.Y-e.getCenterYInScene(),d=Math.hypot(dx,dy),n=Math.min(120,Math.max(0,d-10));e.setPosition(e.getX()+dx/d*n,e.getY()+dy/d*n);}hold.x=e.getX();hold.y=e.getY();pin=keep;
 V.get('Money').setNumber(150000);const shop=S.__towerShopUI,cx=e.getCenterXInScene(),cy=e.getCenterYInScene();
 const sites=(lo,hi)=>{const out=[];for(let y=cy-hi;y<=cy+hi;y+=12)for(let x=cx-hi;x<=cx+hi;x+=12){const d=Math.hypot(x-cx,y-cy);if(d>=lo&&d<=hi)out.push([x,y,d]);}return out.sort((a,b)=>a[2]-b[2]);};
 const buy=(type,lo,hi)=>{V.get('SelectedTower').setNumber(0);P.stop?.();const spot=sites(lo,hi).find(([x,y])=>P.validate(type,x,y).valid);if(!spot)return null;const card=shop.cards.find(c=>c.item.Type===type).background;
  click(card.getCenterXInScene(),card.getCenterYInScene(),card.getLayer());click(spot[0],spot[1],'');const t=S.getObjects(type).find(t=>Math.hypot(P.center(t)[0]-spot[0],P.center(t)[1]-spot[1])<.1);V.get('SelectedTower').setNumber(0);P.stop?.();I.onMouseMove(1100,20);step(2);return t;};
 const near=[];for(let i=0;i<6;i++){const t=buy('StarCannonTower',50,200);if(t)near.push(t);}
 info.placed=near.length;ok(near.length===6,'six Star Cannons placed in his reach through the real shop');
 for(let i=0;i<3;i++)star.upgrade(near[i],2);
 const num=(t,n)=>t.getVariables().get(n).getAsNumber(),shots=t=>num(t,'ShotCounter'),lvl=t=>[num(t,'Path1Level'),num(t,'Path2Level')];
 // forcing helper: the next draw is this category (Ace: this ability); waits until the card is selected
 const force=async(cat,ab)=>{st.deck=[cat];st.lastCat='';if(cat==='Ace')st.aceNext=ab;for(const k in st.cool)st.cool[k]=0;st.next=JK.now;let g=0;while(st.phase==='walk'&&g++<100)step(1,50);return st.phase==='select'?st.seq:null;};
 const finish=()=>{let g=0;while(st.phase!=='walk'&&g++<400)step(1,50);st.next=JK.now+1e5;return g<400;};
 // ---------------------------------------------------------------- the card presentation (King first)
 const sel=await force('King');info.sel=sel&&{cat:sel.cat,ab:sel.ab,targets:sel.targets?.length};
 ok(sel&&sel.cat==='King'&&st.mode==='Cards'&&R.bossHint.text===tr('A CARD IS DRAWN'),'a card leaves the orbit: Joker draws it (card animation, A CARD IS DRAWN)');
 ok(e.__jokerRig.back.children.length+e.__jokerRig.front.children.length===3&&JK.pool.some(s=>s.visible),'the drawn card leaves the orbit and rises toward his head');
 step(Math.ceil(P0.SelectDuration/.05)+1,50);
 const shown=JK.pool.filter(s=>s.visible),face=shown.find(s=>s.texture===JK.card(cfg.Cards.King.Frame));info.prepPose=st.mode;
 ok(st.phase==='prep'&&!!face&&face.y<e.getCenterYInScene()-120&&face.scale.y>.3,'the card is revealed face up above his head (the King root symbol, larger than the orbit cards)');
 ok(st.mode==='KingPrep'&&R.bossHint.text===tr('ROOT DOMINION - CASTING'),'he takes the King casting pose; the bar names the card: ROOT DOMINION - CASTING');
 ok(K.fx.some(f=>f.kind==='rune'&&f.ref===e),"King's own root rune is drawn at Joker's feet during the warning");
 ok(JK.stats.sounds.JokerCardSelect>=1&&JK.stats.sounds.JokerCardReveal>=1&&JK.stats.sounds.JokerToKing>=1&&JK.stats.sounds.KingCharge>=1,'select, reveal and the purple-to-green transition play, then King\'s own charge');
 if(mode==='shot-card'){step(8,50);return{checks,mode,info};}
 // ---------------------------------------------------------------- KING: Root Dominion through tools/king-runtime.js
 const kingT=sel.targets.slice();const KT=K.config.RootBinding;info.kingT=kingT.map(t=>near.indexOf(t));
 ok(kingT.length===KT.MaxTowers&&kingT.slice(0,3).every(t=>near.indexOf(t)<3),'Root Dominion picks the '+KT.MaxTowers+' most invested towers in reach');
 guard=0;while(!kingT.every(t=>K.stunned(t))&&guard++<120)step(1,50);
 ok(kingT.every(t=>K.stunned(t))&&K.roots.length===kingT.length&&K.stats.eruptions>=1,"King's roots erupt from Joker and bind the towers (King's root sprites, King's stun)");
 const kd=new Map(kingT.map(t=>[t,num(t,'DamageDealt')]));step(12,50);
 ok(kingT.every(t=>num(t,'DamageDealt')===kd.get(t)&&num(t,'TargetId')===0),'stunned towers fire nothing');
 V.get('SelectedTower').setNumber(0);const ku=lvl(kingT[2]);ok(star.upgrade(kingT[2],1)&&lvl(kingT[2])[0]===ku[0]+1&&K.stunned(kingT[2]),'a stunned tower can still be upgraded and stays stunned');
 ok(A.freeze(kingT[0])===null&&!A.frozen(kingT[0]),'a stunned tower can never be frozen on top (one hard disable at a time)');
 guard=0;while(kingT.some(t=>K.stunned(t))&&guard++<200)step(1,50);
 ok(kingT.every(t=>!K.stunned(t))&&K.stats.maxStun<=KT.MaxStunDuration+.06,'the stun ends on its own after at most '+KT.MaxStunDuration+' s');
 ok(finish(),'the card resolves and Joker resumes');
 // grace: just-released towers are not hard-disabled again at once
 const recentPlan=JK.plan(e,st,'Rain');info.grace=recentPlan?.targets?.map(t=>near.indexOf(t));
 ok(recentPlan&&recentPlan.targets.every(t=>!kingT.includes(t)),'for '+P0.HardControlGrace+' s after a release those towers are left out of the next hard disable');
 step(Math.ceil(P0.HardControlGrace/.05)+2,50);
 // ---------------------------------------------------------------- ACE: Hailstorm and Ice Rain through tools/ace-runtime.js
 const s0=new Map(near.map(t=>[t,shots(t)]));step(100,50);const base=new Map(near.map(t=>[t,shots(t)-s0.get(t)]));info.base=near.map(t=>base.get(t));
 const hs=await force('Ace','Hail');ok(hs&&hs.ab==='Hail','the Ace card can bring the Hailstorm');step(Math.ceil(P0.SelectDuration/.05)+1,50);
 ok(st.mode==='HailPrep'&&R.bossHint.text===tr('FROST CATASTROPHE: HAILSTORM - CASTING'),'Hailstorm pose and warning: FROST CATASTROPHE: HAILSTORM - CASTING');
 const hailT=hs.targets.slice(),H=A.config.Hailstorm;guard=0;while(!hailT.every(t=>A.slowed(t))&&guard++<120)step(1,50);
 ok(hailT.length===H.MaxTowers&&hailT.every(t=>A.slowed(t)&&A.rate(t)===1-H.SlowPercent),"Ace's own hailstorm slows "+H.MaxTowers+' towers by '+Math.round(H.SlowPercent*100)+'%');
 const s1=new Map(near.map(t=>[t,shots(t)]));step(100,50);const ratio=hailT.reduce((n,t)=>n+shots(t)-s1.get(t),0)/hailT.reduce((n,t)=>n+base.get(t),0);info.hailRatio=+ratio.toFixed(2);
 ok(ratio>.5&&ratio<.8,'slowed towers still fire, at '+Math.round(ratio*100)+'% of their earlier rate');
 ok(near.every(t=>t.__starCooldown>=0),'no negative attack cooldowns');
 ok(finish(),'Hailstorm resolves');
 const rs=await force('Ace','Rain');ok(rs&&rs.ab==='Rain','the Ace card can bring Ice Rain');step(Math.ceil(P0.SelectDuration/.05)+1,50);
 ok(st.mode==='RainPrep'&&R.bossHint.text===tr('FROST CATASTROPHE: ICE RAIN - CASTING'),'Ice Rain pose and warning: FROST CATASTROPHE: ICE RAIN - CASTING');
 const rainT=rs.targets.slice(),Rn=A.config.IceRain;guard=0;while(!rainT.every(t=>A.frozen(t))&&guard++<120)step(1,50);
 ok(rainT.length===Rn.MaxTowers&&rainT.every(t=>A.frozen(t)),"Ace's own ice rain freezes "+Rn.MaxTowers+' towers');
 ok(K.stun(rainT[0])===null&&!K.stunned(rainT[0]),'a frozen tower can never be stunned on top');
 const [T1,T2]=rainT,need=Rn.ClicksToBreak,money=V.get('Money').getAsNumber(),count=P.towers().length;
 for(let n=0;n<need;n++){click(...P.center(T1),'');step(2,50);}
 ok(!A.frozen(T1)&&V.get('Money').getAsNumber()===money&&P.towers().length===count,'five real clicks break the ice early, buying or selling nothing');
 for(let n=0;n<3;n++){touch(...P.center(T2));step(2,50);}info.touch=A.clicks(T2);ok(A.clicks(T2)===3&&A.frozen(T2),'touch taps count too (3/'+need+')');
 guard=0;while(A.frozen(T2)&&guard++<300)step(1,50);ok(!A.frozen(T2)&&A.stats.maxFreeze<=Rn.MaxFreezeDuration+.06,'left alone, the ice thaws after at most '+Rn.MaxFreezeDuration+' s');
 ok(finish(),'Ice Rain resolves');step(Math.ceil(P0.HardControlGrace/.05)+2,50);
 // ---------------------------------------------------------------- JACK: Royal Reinforcement through tools/jack-runtime.js
 const troops0=new Set(Jk.troops.keys()),enemies0=S.getObjects('Enemy').length,count0=V.get('WaveEnemyCount').getAsNumber();
 const js=await force('Jack');ok(js&&js.count>=P0.Phases[0].Summon[0],'Royal Reinforcement plans '+js?.count+' troops');step(Math.ceil(P0.SelectDuration/.05)+1,50);
 ok(st.mode==='JackPrep'&&R.bossHint.text===tr('ROYAL REINFORCEMENT - CASTING')&&Jk.fx.some(f=>f.kind==='circle'&&f.owner===-st.id),"summoning pose and warning; Jack's own summoning circle marks the portal on the road");
 guard=0;while(st.phase!=='recover'&&guard++<120)step(1,50);
 const troops=[...Jk.troops.entries()].filter(([k])=>!troops0.has(k)).map(([,t])=>t);info.troops=troops.map(t=>[t.getVariables().get('EnemyType').getAsString(),t.getVariables().get('Waypoint').getAsNumber()]);
 ok(troops.length===js.count&&troops.every(t=>t.getVariables().get('EnemyType').getAsString()==='JackSquire'&&t.getVariables().get('Waypoint').getAsNumber()>=1),"Jack's portal opens and his Vanguard Squires step onto the route as native enemies");
 info.count=[count0,V.get('WaveEnemyCount').getAsNumber(),enemies0,S.getObjects('Enemy').length,W.queue.length];ok(V.get('WaveEnemyCount').getAsNumber()-count0>=js.count&&troops.every(t=>S.getObjects('Enemy').includes(t)),'the wave counts every summoned troop');
 ok(finish(),'the summon resolves and the portal closes');
 const q0=troops.map(t=>[t.getX(),t.getY()]);step(30,50);ok(troops.some((t,i)=>S.getObjects('Enemy').includes(t)&&Math.hypot(t.getX()-q0[i][0],t.getY()-q0[i][1])>10),'summoned troops walk the route');
 // the summon cap: never more than MaxSummoned summoned troops alive
 for(let n=0;n<4;n++){await force('Jack');finish();}info.cap=[Jk.activeTroops(),JK.stats.maxSummoned];
 ok(Jk.activeTroops()<=P0.MaxSummoned&&JK.stats.maxSummoned<=P0.MaxSummoned,'repeated summons never exceed '+P0.MaxSummoned+' summoned troops alive');
 if(Jk.activeTroops()>=Math.min(P0.MaxSummoned,Jk.config.Summon.MaxActive))ok(JK.plan(e,st,'Jack')===null,'at the cap the Jack card is not castable (no infinite spawning)');
 // ---------------------------------------------------------------- QUEEN: Sovereign Benediction through tools/queen-runtime.js
 await force('Jack');finish();
 const wounded=[...Jk.troops.values()].filter(t=>S.getObjects('Enemy').includes(t)&&!t.getBehavior('Health').IsDead());
 for(const t of wounded){const x=t.getBehavior('Health');x.SetHealth(x.MaxHealth()*.5);t.setPosition(e.getX()+20,e.getY()+10);}
 const dead=wounded.pop();dead.getBehavior('Health').SetHealth(0);step(1,50);
 const qs=await force('Queen');ok(qs&&qs.targets.length>=1,'Sovereign Benediction finds wounded troops near Joker');step(Math.ceil(P0.SelectDuration/.05)+1,50);
 ok(st.mode==='QueenPrep'&&R.bossHint.text===tr('SOVEREIGN BENEDICTION - CASTING')&&Q.fx.some(f=>f.kind==='circle'&&f.ref===e),"benediction pose and warning; Queen's own tide circle at his feet");
 guard=0;while(st.phase!=='recover'&&guard++<120)step(1,50);
 const healed=wounded.filter(t=>S.getObjects('Enemy').includes(t));info.heal=healed.map(t=>+(t.getBehavior('Health').Health()/t.getBehavior('Health').MaxHealth()).toFixed(2));
 ok(healed.length&&healed.every(t=>t.getBehavior('Health').Health()<=t.getBehavior('Health').MaxHealth()&&t.getBehavior('Health').Health()>t.getBehavior('Health').MaxHealth()*.5&&Q.reduction(t)===Q.config.RoyalTide.DamageReduction),"Queen's own pulse heals the troops (never above max HP) and grants Royal Armor");
 ok(Q.reduction(e)===0&&!Q.buffs.has(e.getUniqueId()),'Joker never buffs himself');
 ok(!S.getObjects('Enemy').includes(dead)||dead.getBehavior('Health').Health()<=0,'a dead troop is not revived');
 const buffs=Q.buffs.size;Q.buff(healed[0]);Q.buff(healed[0]);ok(Q.buffs.size===buffs&&Q.reduction(healed[0])===Q.config.RoyalTide.DamageReduction,'a recast refreshes Royal Armor, never stacks it');
 ok(finish(),'the benediction resolves');
 // ---------------------------------------------------------------- the scheduler, left to run on its own in Phase I
 for(const t of S.getObjects('Enemy'))if(t!==e)t.deleteFromScene();step(2,50);
 JK.stats.sequence.length=0;JK.stats.repeats=0;JK.stats.gapViolations=0;JK.stats.minGap=1e9;st.lastEnd=-1e9;st.lastCat='';st.deck=[];for(const k in st.cool)st.cool[k]=0;st.next=JK.now;
 pin=()=>{keep();for(const t of S.getObjects('Enemy'))if(t!==e&&!t.getBehavior('Health').IsDead()){t.setPosition(hold.x+30,hold.y+10);const x=t.getBehavior('Health');if(x.Health()>x.MaxHealth()*.7)x.SetHealth(x.MaxHealth()*.5);}};   // wounded troops stay near him so the Queen card is castable
 const castTimes={};const lastAt={},startAt=JK.now;let catSeq=[];const castLog=[];
 for(let n=0;n<2400&&castLog.length<9;n++){const before=st.phase;step(1,50);if(before==='prep'&&st.phase==='cast'){const ab=st.seq.ab;castLog.push([ab,+JK.now.toFixed(2)]);(info.probe=info.probe||[]).push([ab,JK.ready(st,'Hail'),JK.plan(e,st,'Hail')?.targets?.length??-1,JK.ready(st,'Rain'),JK.plan(e,st,'Rain')?.targets?.length??-1,P.towers().length,JK.disabled(),JK.plan(e,st,'Queen')?.targets?.length??-1]);catSeq.push(st.seq.cat);if(lastAt[ab]!=null)(castTimes[ab]=castTimes[ab]||[]).push(JK.now-lastAt[ab]);lastAt[ab]=JK.now;}}
 info.schedule={castLog,repeats:JK.stats.repeats,gaps:JK.stats.gapViolations,minGap:+JK.stats.minGap.toFixed(2),blocked:JK.stats.blocked};
 ok(castLog.length>=8,'left alone he keeps drawing cards ('+castLog.length+' casts in '+(JK.now-startAt).toFixed(0)+' s)');
 ok(catSeq.every((c,i)=>i===0||c!==catSeq[i-1])&&JK.stats.repeats===0,'never the same Archon twice in a row ('+catSeq.join(' > ')+')');
 ok(['Jack','Queen','King','Ace'].every(c=>catSeq.slice(0,8).includes(c)),'all four Archon cards appear within the first deals');
 ok(JK.stats.gapViolations===0&&JK.stats.minGap>=P0.Phases[0].Recovery-1e-3,'every sequence waits the global recovery ('+P0.Phases[0].Recovery+' s in Phase I)');
 pin=keep;ok(Object.entries(castTimes).every(([ab,ds])=>ds.every(d=>d>=JK.cooldown(st,ab)-1e-3)),'each ability respects its own cooldown');
 ok(JK.stats.combos===0,'Phase I casts one card at a time (no combinations)');
 ok(JK.stats.hardOverlap===0&&JK.stats.allDisabled===0,'no tower was ever stunned and frozen at once, and never every tower disabled');
 // ---------------------------------------------------------------- phases
 finish();for(const t of S.getObjects('Enemy'))if(t!==e)t.deleteFromScene();step(2,50);
 const P2=P0.Phases[1],P3=P0.Phases[2];await force('Jack');step(Math.ceil(P0.SelectDuration/.05)+2,50);ok(st.phase==='prep','a card is being cast');
 pin=()=>{e.setPosition(hold.x,hold.y);V.get('Lives').setNumber(99);};h.SetHealth(h.MaxHealth()*(P2.Threshold-.04));const hp2=h.Health();step(2,50);
 ok(st.pending===1&&st.phase!=='transition','below '+Math.round(P2.Threshold*100)+'% the phase change waits: the current card is never interrupted');
 guard=0;while(st.phase!=='transition'&&guard++<200)step(1,50);info.p2={phase:st.phase,stage:st.stage,hp:h.Health(),hp2,snd:JK.stats.sounds.JokerPhase};
 ok(st.phase==='transition'&&st.stage===1&&h.Health()<=hp2+1e-6&&JK.stats.sounds.JokerPhase>=1,'then PHASE II begins (transition pose, sound); HP is not reset');
 step(4,50);info.banner=JK.bannerText?.text;ok(JK.bannerText?.visible&&JK.bannerText.text===P2.Name&&R.bossSub.text===P2.Name&&R.bossHint.text===tr(P2.Name),'banner and boss bar read PHASE II — THE UNRAVELING');
 guard=0;while(st.phase==='transition'&&guard++<100)step(1,50);step(2,50);info.p2img=resOf(e.__jokerRig.body.texture);
 ok(/Joker_Corrupt_/.test(info.p2img),'from Phase II he is drawn with the corrupted sprites (glowing fractures)');
 // combos: Phase II chains a second, sequential card from the allowed list
 const pairs=P0.Combos.map(c=>c.join('+')),tmpChance=P2.ComboChance;P2.ComboChance=1;JK.stats.comboPairs.length=0;
 for(const k in st.cool)st.cool[k]=0;
 const linkSeen=[];for(const first of ['Jack','King']){await force(first,'Hail');let g=0,lastPhase='';while(g++<400){step(1,50);if(st.phase!==lastPhase){linkSeen.push(st.phase);lastPhase=st.phase;}if(st.phase==='walk')break;}for(const k in st.cool)st.cool[k]=0;
  for(const t of S.getObjects('Enemy'))if(t!==e&&Jk.isSquire(t))t.setPosition(e.getX()+20,e.getY()+10);}
 P2.ComboChance=tmpChance;info.combos=JK.stats.comboPairs.slice();info.link=linkSeen.join(',');
 const asCat=x=>x.replace(/Hail|Rain/,'Ace');
 ok(JK.stats.comboPairs.length>=2&&JK.stats.comboPairs.every(c=>pairs.includes(c)||pairs.includes(asCat(c))),'Phase II chains sequential combinations from the allowed list ('+JK.stats.comboPairs.join(', ')+')');
 ok(/recover,link,select,prep,cast,recover/.test(linkSeen.join(',')),'the second card waits for the first to resolve (recover, link, select, prep, cast)');
 ok(JK.stats.hardOverlap===0&&JK.stats.allDisabled===0,'combinations never stack a stun and a freeze on one tower, never disable every tower');
 // King + Hailstorm: the hail goes to towers the roots did not take
 finish();
 // Phase III
 h.SetHealth(h.MaxHealth()*(P3.Threshold-.04));const hp3=h.Health();guard=0;while(st.phase!=='transition'&&guard++<200)step(1,50);
 ok(st.stage===2&&h.Health()<=hp3+1e-6&&JK.stats.sounds.JokerFinalAct>=1,'below '+Math.round(P3.Threshold*100)+'% PHASE III — THE FINAL ACT erupts; HP is not reset');
 step(6,50);ok(R.bossSub.text===P3.Name&&JK.fx.some(f=>f.kind==='phase'&&f.stage===2),'the boss bar reads PHASE III — THE FINAL ACT; the chest eruption plays');
 if(mode==='shot-final'){guard=0;while(st.phase==='transition'&&guard++<100)step(1,50);step(20,50);return{checks,mode,info};}
 guard=0;while(st.phase==='transition'&&guard++<100)step(1,50);
 ok(JK.cooldown(st,'Rain')===Math.max(P0.MinimumCooldowns.Rain,P0.Cooldowns.Rain*P3.CooldownScale)&&P3.Recovery>0&&A.config.IceRain.FreezeDuration<=A.config.IceRain.MaxFreezeDuration,
  'Phase III quickens: recovery '+P3.Recovery+' s (never zero), cooldowns scaled but floored, freeze still capped at '+A.config.IceRain.MaxFreezeDuration+' s');
 ok(st.stage===2&&JK.stats.transitions===2&&JK.stats.stageAt.map(s=>s.stage).join()==='1,2','each phase happened once, in order');
 // selling and fusing towers under his statuses leave nothing behind
 const victim=near[5];K.stun(victim);A.slow(victim);const vid=victim.getUniqueId();victim.deleteFromScene();step(3,50);
 ok(!K.stuns.has(vid)&&!A.slows.has(vid)&&!A.freezes.has(vid),'selling a stunned, slowed tower removes every status');
 const F=S.__fusion;for(const t of P.towers().slice())t.deleteFromScene();step(3,50);V.get('Money').setNumber(150000);
 const mk=(a,b)=>{const t=buy('StarCannonTower',60,170);for(let n=0;n<a;n++)star.upgrade(t,1);for(let n=0;n<b;n++)star.upgrade(t,2);return t;};
 const SA=mk(5,2),SB=mk(2,5);K.stun(SA);const said=SA.getUniqueId();let fusion=null;
 const fb=SA&&SB&&F.begin(SA),fc=fb&&F.choose(SB);if(fc){const xy=P.center(SA);click(xy[0],xy[1],'');step(10,50);fusion=S.getObjects('StarCannonTower').find(t=>star.isFusion(t));}
 info.fusion={begin:!!fb,choose:!!fc,made:!!fusion};S.getTimeManager().setTimeScale(1);
 ok(!!fusion&&!K.stuns.has(said)&&!K.stunned(fusion),'fusing a root-bound tower works and leaves no orphaned stun');
 // death mid-cast: Jack's portal is cancelled, no troop arrives afterwards
 for(const t of S.getObjects('Enemy'))if(t!==e)t.deleteFromScene();step(2,50);const dj=await force('Jack');guard=0;while(st.phase!=='cast'&&guard++<200)step(1,50);step(2,50);info.deathCast={dj:!!dj,phase:st.phase,ab:st.seq?.ab,portal:!!st.seq?.rec?.portal};
 ok(st.phase==='cast'&&st.seq.rec.portal&&!st.seq.rec.portal.closing,'a summon portal is open');const portalRec=st.seq.rec,spawned=portalRec.spawned,pay=V.get('Money').getAsNumber();pin=null;
 star.deal(null,e,1e9);step(2,50);const scatter=JK.fx.some(f=>f.kind==='scatter');ok(R.bossKilled&&st.dying,'Joker can be defeated mid-cast');
 ok(portalRec.portal.closing&&JK.stats.cancelled>=1,'his death closes the open portal');const troopsAfter=Jk.stats.troops;step(30,50);ok(Jk.stats.troops===troopsAfter,'no troop arrives after his death');
 ok(V.get('Money').getAsNumber()>=pay+R.chapter.Boss.Reward,'final boss defeat pays the configured '+R.chapter.Boss.Reward+' Gold');const paid=V.get('Money').getAsNumber();
 const deathModes=new Set();for(let n=0;n<Math.ceil(cfg.DeathDuration/.05)+6;n++){step(1,50);if(S.getObjects('Enemy').includes(e))deathModes.add(st.mode);}
 ok(!S.getObjects('Enemy').includes(e)&&deathModes.has('Death')&&scatter,'death animation plays (the cards scatter) and Joker is removed');
 ok(V.get('Money').getAsNumber()<pay+2*R.chapter.Boss.Reward,'the reward is paid once');
 ok(S.__monsterDiscovery.has('Joker'),'first defeat records Joker in the Monster Archive');
 V.get('IndexOpen').setBoolean(true);index.category='Monsters';step(3);index.select('Joker');step(3);info.unlockedName=desc(index.detail.name);
 ok(!index.detail.locked&&/JOKER|Joker/.test(desc(index.detail.name)),'Monster Index now shows Joker, the Final Conductor');V.get('IndexOpen').setBoolean(false);step(3);
 const req=S.__audio.stats.requested,cues=['JokerAppear','JokerFloat','JokerCardShuffle','JokerCardSelect','JokerCardReveal','JokerCharge','JokerCast','JokerToJack','JokerToQueen','JokerToKing','JokerToAce','JokerPhase','JokerFinalAct','JokerHit','JokerDeath'];
 info.sounds=Object.fromEntries(cues.map(x=>[x,req[x]||0]));ok(cues.filter(x=>x!=='JokerHit').every(x=>info.sounds[x]>0),'Joker cues are requested through the audio owner ('+cues.filter(x=>info.sounds[x]>0).length+'/'+cues.length+')');
 const inherited=['JackCharge','JackPortal','JackEmerge','QueenCharge','QueenPulse','QueenArmor','KingCharge','KingSlam','KingErupt','KingStun','AceHailCharge','AceHailStorm','AceRainCharge','AceRainImpact','AceFreeze','AceTap','AceShatter','AceThaw'];
 info.inherited=Object.fromEntries(inherited.map(x=>[x,req[x]||0]));ok(Object.values(info.inherited).every(n=>n>0),'every inherited ability plays its own Archon sounds');
 for(let n=0;n<1600&&!R.finished;n++){step(1,50);for(const x of S.getObjects('Enemy'))if(!x.getBehavior('Health').IsDead())star.deal(null,x,1e9);}
 {const ms=S.__missionStory;for(let k=0;k<12&&ms?.director&&!R.result?.visible;k++){step(60,33.3);if(ms.skip.visible&&ms.skip.rect)button(ms.skip);}step(90,33.3);}   // the story ending holds the result screen: SKIP it like a player
 info.result=R.resultTitle?.text;ok(R.finished&&R.validVictory()&&C.save.Completed['5-5'],'the final wave completes and Stage 5-5 is won');
 ok(R.resultTitle?.text==='THE LAST STARLIGHT','the result screen reads THE LAST STARLIGHT');
 info.stats={...JK.stats,sequence:JK.stats.sequence.length};return{checks,mode,info};
})()
