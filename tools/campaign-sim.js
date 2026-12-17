// Campaign balance simulator: plays real missions in the exported game with natural combat, normal starting Gold and
// legitimate purchases only (shop, upgrades, refineries, Tactical Fusion, Evolution). No DEV Gold, no invulnerability.
// BALANCE_MODE = "<strategy>@<id>,<id>..."   e.g. "mixed@1-1,2-3"  (ids default to all 25)
// Strategies:
//   low2     two Star Cannons, never upgraded (the "two basic turrets" exploit check)
//   low2u    two Star Cannons, upgraded freely (cheap single-type turtle)
//   beginner few mixed towers (2 + chapter), upgrades only to tier 2, no refinery, no Fusion
//   mixed    standard mixed defense without refineries: all three towers, crosspath 2 then main path
//   mixedref mixed + restores refineries early and upgrades them while they can still pay back
//   star | bloom | prism   one tower type only
//   spam     un-upgraded Star Cannons only, as many as Gold and space allow (are upgrades worth their price?)
//   upgrade  few towers (3), pushed hard into upgrades
//   gravity  Gravity Spires only;  mixedgravity  Star + Gravity + Prism;  gravityfusion  like fusion, Star 5-2 + Gravity 2-5 = Graviton Destroyer
//   mixedsupport / beginnersupport   the same policy with exactly one Gravity Spire (as tower 4 / tower 3)
//   fusion   mixed defense that grooms a Fusion pair (Star 5-2 + Prism 2-5 = Sunshard Cannon), fuses, then evolves (E2/E3);
//            from 30% of the mission it saves for the pair instead of pushing other towers past tier 2
// Records per mission: win, waves, lives, active seconds, Gold by source, spending by category, towers, upgrade
// levels, Fusions, Evolution tiers, leaks, boss time-to-kill and damage by tower.
(async()=>{
 const G=testGame,I=G.getInputManager(),stack=G.getSceneStack(),results=[];let S=stack.getCurrentScene();G.pause(true);
 const wait=ms=>new Promise(r=>setTimeout(r,ms));
 const STEP=Number(globalThis.SIM_STEP_MS)||50;
 const step=(n=1,ms=16.667,draw=true)=>{for(let i=0;i<n;i++){if(draw)stack.step(ms);else S.renderAndStep(ms,{skipDrawing:true});I.onFrameEnded();}};
 const click=(x,y,layer='CampaignUI')=>{I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step(2);I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step(2);};
 const enter=async name=>{const old=S;for(let k=0;k<3000;k++){step();if(stack.getCurrentScene()!==old&&stack.getCurrentScene()?.getName()===name)break;await wait(3);}S=stack.getCurrentScene();step(6);if(S.getName()!==name)throw Error('transition '+name);};
 step(4);const C=G.__campaign;C.save.PrologueDone=true;C.revealSecret?.();C.save.Completed=Object.fromEntries(C.config.Levels.map(l=>[l.Id,true]));
 const [strategy,list]=(globalThis.BALANCE_MODE||'mixed').split('@');
 const ids=list?list.split(','):C.config.Levels.map(l=>l.Id);
 const T={star:'StarCannonTower',bloom:'NebulaBloomTower',prism:'SolarPrismTower',gravity:'GravitySpireTower'};
 // Main path per tower for the generic policies (Star P1 heavy, Bloom P2 area, Prism P1 focus); "alt" flips them.
 const MAIN={StarCannonTower:1,NebulaBloomTower:2,SolarPrismTower:1,GravitySpireTower:1};
 for(const id of ids){
  const U=S.__levelsUI,level=C.config.Levels.find(l=>l.Id===id);U.chooseChapter(level.Chapter);U.chooseLevel(id);step(3);
  click(U.launch.rect.x+U.launch.rect.w/2,U.launch.rect.y+U.launch.rect.h/2);await enter('Game Scene');await wait(60);
  // Story stages hold the waves until their scene is over: pass it as a player does (SKIP / NEXT).
  const pass=()=>{const ms=S.__missionStory;for(let n=0;n<4000&&ms&&!ms.none&&!S.__campaignRun.canStart(1)&&!S.__campaignRun.finished;n++){const b=ms.skip?.visible&&ms.skip.rect?ms.skip:ms.d?.root.visible&&ms.d.next?.rect?ms.d.next:null;if(b)click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);else step();}};pass();
  const R=S.__campaignRun,V=S.getVariables(),P=S.__freePlacement,shop=S.__towerShopUI,F=S.__fusion,ev=S.__fusionEvolution,RF=S.__refinery;
  const sys={StarCannonTower:S.__starCannon,NebulaBloomTower:S.__nebulaBloom,SolarPrismTower:S.__solarPrism,GravitySpireTower:S.__gravitySpire};
  const get=n=>S.getObjects(n),num=k=>V.get(k).getAsNumber(),waves=R.level.Waves.length,chapter=R.level.Chapter;
  const gold={start:num('Money'),kill:0,clear:0,refinery:0,sold:0},spend={tower:0,upgrade:0,refinery:0,fusion:0,evolution:0};
  const log=[],bossLog={spawned:-1,died:-1};let leaks=0,active=0,observed=0;
  const spawn=R.spawned;
  R.spawned=(e,t,i)=>{spawn(e,t,i);observed++;const h=e.getBehavior('Health'),ev2=e.getVariables(),boss=ev2.get('CampaignBoss').getAsBoolean();if(boss)bossLog.spawned=active;
   const release=()=>{if(boss){bossLog.hpLeft=+(Math.max(0,h.Health())/h.MaxHealth()).toFixed(3);bossLog.maxHP=h.MaxHealth();}if(h.IsDead()&&!ev2.get('PathFinished').getAsBoolean()){gold.kill+=ev2.get('GoldReward').getAsNumber();if(boss)bossLog.died=active;}e.unregisterDestroyCallback(release);};e.registerDestroyCallback(release);};
  // Placement sites ranked by road coverage for each tower type's base range.
  const pts=V.get('MonsterPathPoints').toJSObject(),samples=[];
  for(let i=1;i<pts.length;i++){const a=pts[i-1],b=pts[i],d=Math.hypot(b.X-a.X,b.Y-a.Y);for(let f=0;f<d;f+=30)samples.push([a.X+(b.X-a.X)*f/d,a.Y+(b.Y-a.Y)*f/d]);}
  const routeLength=samples.length*30,rangeOf=t=>sys[t].stats(0,0).AttackRange,sites={};
  for(const t of Object.values(T)){sites[t]=[];const r=rangeOf(t);
   for(let y=150;y<1000;y+=24)for(let x=240;x<1680;x+=28)if(P.validate(t,x,y,{cost:0}).valid){
    const s=samples.reduce((n,[a,b],i)=>n+(Math.hypot(a-x,b-y)<r?1+.15*(1-i/samples.length):0),0);if(s>0)sites[t].push({x,y,score:s});}
   sites[t].sort((a,b)=>b.score-a.score);}
  const bestCover=Object.fromEntries(Object.entries(sites).map(([t,l])=>[t,l[0]?+(l[0].score*30/routeLength).toFixed(3):0]));
  const close=()=>{V.get('SelectedTower').setNumber(0);P.stop();I.onMouseMove(1100,20);step(2);};
  const towers=()=>Object.values(T).flatMap(t=>get(t)).filter(t=>!sys[t.getName()].isFusion?.(t));
  const fusions=()=>[...ev.rigs.values()].map(s=>s.tower);
  const price=t=>shop.cards.find(c=>c.item.Type===t).item.Cost;
  const buy=t=>{close();const cost=price(t);if(num('Money')<cost)return false;const all=[...towers(),...fusions()];
   const spot=sites[t].filter(s=>P.validate(t,s.x,s.y).valid).sort((a,b)=>{const sc=s=>t===T.gravity?s.score*(1+all.reduce((n,o)=>n+(Math.hypot(P.center(o)[0]-s.x,P.center(o)[1]-s.y)<200?.6:0),0)):s.score/(1+all.reduce((n,o)=>n+(Math.hypot(P.center(o)[0]-s.x,P.center(o)[1]-s.y)<240?.5:0),0));return sc(b)-sc(a);})[0];
   if(!spot)return false;const before=num('Money'),card=shop.cards.find(c=>c.item.Type===t).background;click(card.getCenterXInScene(),card.getCenterYInScene(),card.getLayer());click(spot.x,spot.y,'');close();
   if(num('Money')!==before-cost)return false;spend.tower+=cost;log.push({w:num('Wave')+1,a:'buy',t});return true;};
  const nextCost=(tw,path)=>{const s=sys[tw.getName()],lv=tw.getVariables().get('Path'+path+'Level').getAsNumber();return s.config.Paths[path-1].Upgrades[lv]?.Cost;};
  const up=(tw,path)=>{const c=nextCost(tw,path);if(c===undefined||num('Money')<c)return false;const before=num('Money');if(!sys[tw.getName()].upgrade(tw,path))return false;
   if(num('Money')!==before-c)return false;spend.upgrade+=c;log.push({w:num('Wave')+1,a:'up',t:tw.getName(),path});return true;};
  const lv=(tw,p)=>tw.getVariables().get('Path'+p+'Level').getAsNumber();
  // Strategy parameters.
  const cfg={spam:{types:[T.star],cap:60,upgrades:false},beginner:{types:[T.star,T.prism,T.bloom],cap:2+chapter,maxTier:2},low2:{types:[T.star],cap:2,upgrades:false},low2u:{types:[T.star],cap:2},mixed:{types:[T.star,T.bloom,T.prism],cap:4+chapter*2},
   mixedref:{types:[T.star,T.bloom,T.prism],cap:4+chapter*2,refinery:true},star:{types:[T.star],cap:4+chapter*2},bloom:{types:[T.bloom],cap:4+chapter*2},
   prism:{types:[T.prism],cap:4+chapter*2},upgrade:{types:[T.star,T.prism,T.bloom],cap:3},fusion:{types:[T.star,T.bloom,T.prism],cap:3+chapter,fusion:true,refinery:true},
   gravity:{types:[T.gravity],cap:4+chapter*2},mixedgravity:{types:[T.star,T.gravity,T.prism],cap:4+chapter*2},gravityfusion:{types:[T.star,T.gravity,T.bloom],cap:3+chapter,fusion:true,refinery:true},
   mixedsupport:{types:[T.star,T.bloom,T.prism],cap:4+chapter*2,support:3},beginnersupport:{types:[T.star,T.prism,T.bloom],cap:2+chapter,maxTier:2,support:2}}[strategy];
  if(!cfg)throw Error('unknown strategy '+strategy);
  const pair={want:null,a:null,b:null,done:false};
  const refineries=()=>RF?RF.objects().map(o=>({o,s:RF.site(o)})):[];
  const groomFusion=()=>{
   // Pick a pair: two Star Cannons (Starburst) early, else any two maxable towers of the most common types.
   if(pair.done||!cfg.fusion)return false;
   const ts=towers();
   if(!pair.a||!ts.includes(pair.a)){pair.a=ts.find(t=>t.getName()===T.star)||ts[0];pair.b=null;}
   if(!pair.a)return false;
   if(!pair.b||!ts.includes(pair.b)){pair.b=ts.find(t=>t!==pair.a&&t.getName()===(strategy==='gravityfusion'?T.gravity:T.prism))||ts.find(t=>t!==pair.a);}
   if(!pair.b)return false;
   for(const [tw,main] of [[pair.a,true],[pair.b,false]]){
    // 5-2 for A (Path 1 maxed), 2-5 for B (Path 2 maxed): cheapest next step first.
    const goals=main?{1:5,2:2}:{1:2,2:5},order=[1,2].filter(p=>lv(tw,p)<goals[p]).sort((x,y)=>(nextCost(tw,x)||1e9)-(nextCost(tw,y)||1e9));
    for(const p of order)if(up(tw,p))return true;
   }
   if([1,2].every(p=>lv(pair.a,p)===({1:5,2:2})[p])&&[1,2].every(p=>lv(pair.b,p)===({1:2,2:5})[p])){
    const m=F.match(pair.a,pair.b);if(!m||num('Money')<m.cost)return false;
    const before=num('Money');if(!F.begin(pair.a)||!F.choose(pair.b)){F.cancel?.();return false;}
    const [ax,ay]=P.center(pair.a),[bx,by]=P.center(pair.b);let spot=null;
    for(const [cx,cy] of [[ax,ay],[bx,by]])for(let r=0;r<150&&!spot;r+=10)for(let k=0;k<16&&!spot;k++){const x=cx+Math.cos(k/16*6.283)*r,y=cy+Math.sin(k/16*6.283)*r;if(F.validate(x,y).valid)spot=[x,y];}
    if(!spot){F.cancel?.();return false;}
    const t=F.confirm(...spot);step(2);if(!t){F.cancel?.();return false;}
    spend.fusion+=before-num('Money');pair.done=true;pair.result=m.id;log.push({w:num('Wave')+1,a:'fuse',id:m.id});return true;
   }
   return false;
  };
  const evolve=()=>{for(const tw of fusions()){const id=ev.type(tw),next=ev.tier(tw)+1,st=next<=ev.maxTier(id)&&ev.stats(id,next);if(st&&num('Money')>=st.Cost){const b=num('Money');if(ev.upgrade(tw)){spend.evolution+=b-num('Money');log.push({w:num('Wave')+1,a:'evolve',tier:next});return true;}}}return false;};
  let refWave=-1;const wantTowers=()=>strategy==='spam'?60:Math.min(cfg.cap,Math.max(1,Math.ceil(cfg.cap*(.3+.75*num('Wave')/waves))));
  const refine=()=>{
   if(!cfg.refinery||!RF)return false;const w=num('Wave'),left=waves-w;
   for(const {o,s} of refineries()){
    const c=RF.nextCost(s);if(!c||num('Money')<c)continue;
    const gain=s.tier===0?RF.income(1):RF.income(s.tier+1)-RF.income(s.tier);
    // Buy only if it pays back with a margin before the mission ends (one wave is lost to the start-of-wave rule).
    if(gain<=0||c/gain>left-1.5)continue;
    // A sensible player secures this wave's defense first and invests in one refinery step per wave.
    if(towers().length+fusions().length<wantTowers()||refWave===w)continue;
    const before=num('Money');if(s.tier===0?RF.restore(o):RF.upgrade(o)){refWave=w;spend.refinery+=before-num('Money');log.push({w:w+1,a:'refinery',tier:s.tier});return true;}
   }return false;
  };
  const invest=()=>{if(R.level.Boss&&num('Wave')>=waves-1&&!cfg.late){cfg.late=true;if(!strategy.startsWith('low2'))cfg.cap=strategy.startsWith('beginner')?cfg.cap*2:60;} // the boss supplies buy more towers
   for(let n=0;n<60;n++){
    const ts=towers(),w=num('Wave'),progress=w/waves;
    if(cfg.fusion&&pair.done&&evolve())continue;
    const want=wantTowers();
    if(ts.length+fusions().length<want){const needSpire=cfg.support&&ts.length>=cfg.support&&!get(T.gravity).length,t=needSpire?T.gravity:cfg.types[ts.length%cfg.types.length];if(buy(t))continue;if(cfg.types.some(x=>x!==t&&buy(x)))continue;if(num('Money')<300)break;}
    if(refine())continue;
    if(cfg.upgrades===false)break;
    if(cfg.fusion&&ts.length>=2&&groomFusion())continue;
    // Upgrades: crosspath to 2 first, then the main path tier by tier, cheapest first.
    let did=false;const options=[];
    for(const tw of ts){if(cfg.fusion&&(tw===pair.a||tw===pair.b)&&!pair.done)continue;const main=MAIN[tw.getName()],other=3-main;
     for(const p of [main,other]){const cap=Math.min(p===main?5:2,cfg.maxTier??5,cfg.fusion&&!pair.done&&progress>=.3?2:5),l=lv(tw,p);if(l<cap){const c=nextCost(tw,p);if(c!==undefined)options.push({tw,p,c,prio:l+(p===main?0:.5)});}}}
    options.sort((a,b)=>a.prio-b.prio||a.c-b.c);
    for(const o of options)if(up(o.tw,o.p)){did=true;break;}
    if(did)continue;
    if(ts.length+fusions().length<cfg.cap){const t=cfg.types[ts.length%cfg.types.length];if(buy(t))continue;}
    break;
   }close();
  };
  const rows=[];let won=false;
  for(const spec of R.level.Waves){
   invest();for(let n=0;n<3000&&!R.canStart(spec.Number);n++){const ms=S.__missionStory,k=ms?.skip?.visible&&ms.skip.rect?ms.skip:ms?.d?.root.visible&&ms.d.next?.rect?ms.d.next:null;if(k)click(k.rect.x+k.rect.w/2,k.rect.y+k.rect.h/2);else step();}const lives0=num('Lives'),money0=num('Money'),kill0=gold.kill;R.pendingWave=true;step(2);
   let t=0;for(let k=0;k<40000&&num('LastRewardedWave')<spec.Number&&!V.get('GameOver').getAsBoolean();k++){step(1,STEP,false);const d=S.getTimeManager().getElapsedTime()/1000;t+=d;active+=d;if(R.boss&&S.getObjects('Enemy').includes(R.boss.enemy)){const bh=R.boss.enemy.getBehavior('Health');bossLog.last={hp:Math.round(bh.Health()),max:bh.MaxHealth(),t:Math.round(active-bossLog.spawned)};}if(k%400===0)await wait(0);}
   step(4,STEP,false); // let same-wave payouts (refinery income lands one frame after the clear reward) settle before investing
   const paid=num('LastRewardedWave')>=spec.Number;
   gold.clear+=paid?(spec.CompletionGold||0):0;leaks+=lives0-num('Lives');
   rows.push({w:spec.Number,t:+t.toFixed(1),lives:num('Lives'),bank:num('Money'),towers:towers().length+fusions().length});
   if(num('Lives')<=0||V.get('GameOver').getAsBoolean()&&!R.finished)break;
  }
  step(5);won=!!R.finished&&num('Lives')>0;gold.refinery=RF?[...RF.sites.values()].reduce((n,s)=>n+s.produced,0):0;
  const levels=towers().map(t=>t.getName().replace('Tower','')+' '+lv(t,1)+'-'+lv(t,2));
  const dmg=[...towers(),...fusions()].map(t=>({t:(ev.type(t)||t.getName()).replace('Tower',''),d:Math.round(t.getVariables().get('DamageDealt').getAsNumber())})).sort((a,b)=>b.d-a.d);
  const res={id,strategy,won,waves,survived:rows.length,lives:num('Lives'),startLives:R.level.StartingLives,active:+active.toFixed(0),
   gold:{...gold,final:num('Money')},spend,towers:levels,fusions:fusions().map(t=>ev.type(t)+' E'+ev.tier(t)),leaks,
   boss:R.level.Boss?{spawnedAt:+bossLog.spawned.toFixed?.(0),killSeconds:bossLog.died>=0?+(bossLog.died-bossLog.spawned).toFixed(1):null,hpLeft:bossLog.hpLeft??null,maxHP:bossLog.maxHP??null,last:bossLog.last}:null,
   routeLength:Math.round(routeLength),bestCover,observed,damage:dmg.slice(0,8),actions:log.length,firstFusionWave:log.find(l=>l.a==='fuse')?.w||null,
   evolutions:log.filter(l=>l.a==='evolve').map(l=>l.w),rows:rows.map(r=>[r.w,r.t,r.lives,r.bank,r.towers])};
  results.push(res);console.log('BALANCE PROGRESS '+JSON.stringify({...res,rows:undefined,damage:undefined}));
  if(!won){step(170);click(10,10,'GameOverUI');step(65);const b=S.__gameOverUI?.buttons.find(b=>b.id==='Levels');if(b)click(b.x,b.y,'GameOverUI');else R.leave('Levels');}
  else R.leave('Levels');
  await enter('Levels');
 }
 return{strategy,stepMs:STEP,results};
})()
