// Native Stage 1-1 combat from Levels. The fixtures never grant Gold or deal damage.
(async()=>{
 const game=testGame,input=game.getInputManager(),stack=game.getSceneStack(),checks=[],rows=[];
 const control=globalThis.BALANCE_MODE==='base-only';
 const prioritizeArea=globalThis.BALANCE_MODE==='prioritize-area';
 let scene=stack.getCurrentScene();
 const ok=(condition,message)=>{if(!condition)throw Error(message);checks.push(message);};
 const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
 const step=(count=1)=>{for(let i=0;i<count;i++){stack.step(16.667);input.onFrameEnded();}};
 const click=(x,y,layer='CampaignUI')=>{
  input.onMouseMove(...scene.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step(2);
  input.onMouseButtonPressed(0);step();input.onMouseButtonReleased(0);step(2);
 };
 const button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 const object=o=>click(o.getCenterXInScene(),o.getCenterYInScene(),o.getLayer());
 game.pause(true);step(4);
 const levels=scene.__levelsUI;
 button(levels.launch);
 for(let i=0;i<450&&stack.getCurrentScene()?.getName()!=='Game Scene';i++){step();await wait(8);}
 scene=stack.getCurrentScene();step(5);
 const run=scene.__campaignRun,v=scene.getVariables(),level=run?.level;
 const get=name=>scene.getObjects(name),num=name=>v.get(name).getAsNumber(),flag=name=>v.get(name).getAsBoolean();
 ok(level?.Id==='1-1'&&num('Money')===level.StartingGold&&num('MaximumWave')===level.Waves.length&&level.Waves.length===10,'Levels launches the 10-wave stage with the configured Gold');
 ok(!level.Prologue&&!scene.__prologue,'1-1 starts with controls released (the tutorial is the separate Prologue stage)');
 const shop=scene.__towerShopUI,p=scene.__freePlacement;
 const types={star:'StarCannonTower',bloom:'NebulaBloomTower'};
 const select=type=>object(shop.cards.find(c=>c.item.Type===type).background);
 const close=()=>{v.get('SelectedTower').setNumber(0);p.stop();step(2);};
 const clearSite=(type,x,y)=>p.validate(type,x,y,{cost:0}).valid;
 // Sites come from the real baked route (MonsterPathPoints): valid free-placement spots beside the road, nearest to the
 // road first. The old fixed coordinates belonged to the pre-2026-12-05 lane layout and now sit on the road.
 const route=v.get('MonsterPathPoints').toJSObject();
 const roadDistance=(px,py)=>{let m=1e9;for(let i=1;i<route.length;i++){const a=route[i-1],b=route[i],dx=b.X-a.X,dy=b.Y-a.Y,l=dx*dx+dy*dy||1,s=Math.max(0,Math.min(1,((px-a.X)*dx+(py-a.Y)*dy)/l));m=Math.min(m,Math.hypot(a.X+dx*s-px,a.Y+dy*s-py));}return m;};
 const candidates=[];for(let y=150;y<1000;y+=16)for(let x=260;x<1680;x+=16){const d=roadDistance(x,y);if(d>=80&&d<=150)candidates.push([x,y,d]);}
 candidates.sort((a,b)=>a[2]-b[2]);
 const site=(type,preferred)=>{
  for(const [x,y] of preferred)if(clearSite(type,x,y))return[x,y];
  const hit=candidates.find(([x,y])=>clearSite(type,x,y));return hit&&[hit[0],hit[1]];
 };
 // 2026-12-08: 1-1 is the shorter Guard Post route. The old fixed bloom spots now sit beside the last lane, where the cannons have
 // already killed everything; the bloom goes beside the first lane instead (the valid road-side site earliest along the route).
 const progress=(px,py)=>{let best=1e9,at=0,walked=0;for(let i=1;i<route.length;i++){const a=route[i-1],b=route[i],dx=b.X-a.X,dy=b.Y-a.Y,l2=dx*dx+dy*dy||1,t=Math.max(0,Math.min(1,((px-a.X)*dx+(py-a.Y)*dy)/l2)),d=Math.hypot(a.X+dx*t-px,a.Y+dy*t-py);if(d<best-1){best=d;at=walked+t*Math.sqrt(l2);}walked+=Math.sqrt(l2);}return at;};
 const earlySites=candidates.map(([x,y])=>[x,y,progress(x,y)]).sort((a,b)=>a[2]-b[2]).slice(0,400).map(([x,y])=>[x,y]);
 let spent=0,purchases=[];
 const buy=(type,xy)=>{
  close();const before=num('Money'),cost=shop.cards.find(c=>c.item.Type===type).item.Cost;
  ok(!!xy&&before>=cost,'Earned Gold covers '+type+' before wave '+(num('Wave')+1));
  select(type);click(...xy,'');
  const tower=get(type).find(o=>Math.hypot(p.center(o)[0]-xy[0],p.center(o)[1]-xy[1])<.1);
  ok(tower&&num('Money')===before-cost,'Native purchase charges '+cost+' for '+type);
  spent+=cost;purchases.push({wave:num('Wave')+1,tower:type,cost,site:xy});return tower;
 };
 const upgrade=(tower,path)=>{
  const type=tower.getName(),config=type===types.star?scene.__starCannon.config:scene.__nebulaBloom.config;
  const tv=tower.getVariables(),level=tv.get('Path'+path+'Level'),previous=level.getAsNumber();
  const next=config.Paths[path-1].Upgrades[previous],cash=num('Money');
  ok(next&&cash>=next.Cost,'Earned Gold covers '+next?.Name+' before wave '+(num('Wave')+1));
  v.get('SelectedTower').setNumber(tv.get('TowerId').getAsNumber());step(2);
  object(scene.__selectedPanel.cards[path-1].background);
  ok(level.getAsNumber()===previous+1&&num('Money')===cash-next.Cost,'Native upgrade buys '+next.Name+' exactly once');
  spent+=next.Cost;purchases.push({wave:num('Wave')+1,tower:type,path,tier:previous+1,cost:next.Cost});close();
 };
 const star=buy(types.star,site(types.star,[[455,181],[300,355]]));
 if(!control){
  const before=num('Money'),xy=site(types.bloom,[[900,355]]);
  select(types.bloom);click(...xy,'');
  ok(num('Money')===before&&!get(types.bloom).length&&p.active&&p.type===types.bloom,'Unaffordable purchase keeps Gold and the placement ghost');
  ok(p.feedback.shown===1&&p.feedback.root.visible,'Existing insufficient-Gold feedback is active');
  close();
 }
 const samples=new Map(),rewardTypes=new Map();
 const spawned=run.spawned;
 run.spawned=(enemy,type,index)=>{
  spawned(enemy,type,index);
  const tv=enemy.getVariables(),reward=tv.get('GoldReward').getAsNumber();
  const wave=num('Wave');
  if(!samples.has(wave))samples.set(wave,[]);
  const record={type,reward,slot:index+1,dead:false,finished:false};samples.get(wave).push(record);rewardTypes.set(type,reward);
  const release=()=>{
   record.dead=enemy.getBehavior('Health').IsDead();record.finished=tv.get('PathFinished').getAsBoolean();
   enemy.unregisterDestroyCallback(release);
  };
  enemy.registerDestroyCallback(release);
 };
 const verifyIndex=()=>{
  ok(rewardTypes.size===1&&rewardTypes.has('Basic')&&[...rewardTypes.keys()].every(id=>scene.__monsterDiscovery.found.has(id)),'Real wave spawns discover every type the mission introduced ('+[...rewardTypes.keys()].join(', ')+')');
  v.get('IndexOpen').setBoolean(true);const index=scene.__unitIndex;index.category='Monsters';step(3);
  for(const [id,reward] of rewardTypes){
   index.select(id);step(3);
   ok(!index.detail.locked&&index.detail.id===id&&index.statValues.some(([label,value])=>label==='REWARD'&&value===reward+' Gold')&&index.objects.statValue3.getString()===reward+' Gold','Displayed per-kill reward matches native '+id+' spawn');
  }
  v.get('IndexOpen').setBoolean(false);step(3);
 };
 let bloom,extraStar,extraBloom,indexChecked=false;
 // Balance V2: 1-1 is a 10-wave tutorial. The bot spends only earned Gold, in a fixed priority order, buying every
 // step it can afford before each wave (each purchase still goes through the native shop / upgrade panel and is asserted).
 const plan=[
  ()=>[150,()=>upgrade(star,1)],
  ()=>prioritizeArea?[450,()=>{bloom=buy(types.bloom,site(types.bloom,earlySites));}]:[300,()=>{extraStar=buy(types.star,site(types.star,[[1380,181],[1550,181],[1360,355]]));}],
  ()=>[130,()=>upgrade(star,2)],
  ()=>prioritizeArea?[300,()=>{extraStar=buy(types.star,site(types.star,[[1380,181],[1550,181],[1360,355]]));}]:[450,()=>{bloom=buy(types.bloom,site(types.bloom,earlySites));}],
  ()=>[180,()=>upgrade(bloom,1)],
  ()=>[130,()=>upgrade(extraStar,2)],
  ()=>[400,()=>upgrade(bloom,1)],
  ()=>[300,()=>upgrade(star,1)],
  ()=>[270,()=>upgrade(star,2)],
  ()=>[270,()=>upgrade(extraStar,2)],
  ()=>[450,()=>{extraBloom=buy(types.bloom,site(types.bloom,[[1260,540],[1360,912]]));}],
  ()=>[200,()=>upgrade(extraBloom,2)],
  ()=>[440,()=>upgrade(extraBloom,2)],
  ()=>[700,()=>upgrade(star,1)]
 ];
 let next=0;
 const spend=wave=>{
  while(next<plan.length){const [cost,act]=plan[next]();if(num('Money')<cost)break;act();next++;}
  if(wave===level.Waves.length&&!indexChecked){indexChecked=true;verifyIndex();}
 };
 for(const spec of level.Waves){
  const wave=spec.Number;
  if(!control)spend(wave);
  const before=num('Money'),lives=num('Lives');
  object(get('ShopPlayButton')[0]);
  ok(num('Wave')===wave&&flag('WaveActive'),'Native Play starts wave '+wave);
  // Speed has its own button since the 2026-12-15 controls; it keeps 2x between waves.
  if(scene.__waveControl.speed!==2){const r=scene.__towerShopUI.options.find(o=>o.id==='Speed').rect;click(r[0]+r[2]/2,r[1]+r[3]/2,'UI');}
  ok(scene.getTimeManager().getTimeScale()===2,'Native speed button selects 2x for wave '+wave);
  if(wave===1){
   const beforePause=scene.__waveManager.elapsed;
   await wait(120);
   ok(scene.__waveManager.elapsed===beforePause,'Native game pause freezes wave scheduling');
  }
  let elapsed=0;
  for(let frames=0;frames<4600&&num('LastRewardedWave')<wave&&!flag('GameOver');frames++){
   scene.renderAndStep(50,{skipDrawing:true});input.onFrameEnded();
   elapsed+=scene.getTimeManager().getElapsedTime()/1000;
   if(frames%400===0)await wait(1);
  }
  const enemies=samples.get(wave)||[],killGold=enemies.filter(e=>e.dead&&!e.finished).reduce((sum,e)=>sum+e.reward,0);
  const completed=num('LastRewardedWave')===wave,clearGold=completed?spec.CompletionGold:0;
  const row={wave,spawned:enemies.length,kills:enemies.filter(e=>e.dead&&!e.finished).length,leaks:lives-num('Lives'),killGold,clearGold,spent,bank:num('Money'),lives:num('Lives'),elapsed,completed};
  rows.push(row);console.log('BALANCE PROGRESS '+JSON.stringify(row));
  ok(num('Money')===before+killGold+clearGold,'Kill Gold and one clear bonus reconcile for wave '+wave);
  if(flag('GameOver')&&num('Lives')<=0)break;
  ok(completed&&enemies.length===Object.values(spec.Enemies).reduce((a,b)=>a+b,0),'Entire authored wave '+wave+' spawns and resolves');
  ok(enemies.filter(e=>e.finished).length===row.leaks,'Only Finish arrivals deduct Lives in wave '+wave);
  if(spec.EliteSpawnSlots)ok(JSON.stringify(enemies.filter(e=>e.type==='VoidGolem').map(e=>e.slot))===JSON.stringify(spec.EliteSpawnSlots),'Elite arrives with the intended escorts in wave '+wave);
  step(10);ok(num('Money')===row.bank,'Waiting cannot repeat the bonus from wave '+wave);
 }
 if(control){
  ok(num('Lives')<=0&&!run.finished&&rows.at(-1).wave>=3,'One unupgraded Star Cannon reaches the introduction then fails the pressure curve');
 }else{
  // 1-1 is recorded as complete only when its closing scene ends (user decision 2026-12-10): play it through as a player does
  {const ms=scene.__missionStory;ok(run.finished&&!game.__campaign.save.Completed['1-1'],'1-1 is not recorded before its closing scene ends');
   for(let n=0;n<6000&&ms&&!ms.none&&ms.holding();n++){if(ms.skip.visible)button(ms.skip);else if(ms.d.root.visible&&ms.d.next?.rect)button(ms.d.next);else step();}}
  ok(run.finished&&num('Lives')>0&&num('LastRewardedWave')===level.Waves.length&&game.__campaign.save.Completed['1-1']&&game.__campaign.available('1-2'),'Earned-income defense wins all '+level.Waves.length+' waves and unlocks the next mission');
  {const m=scene.__nebulaBloom.metrics;console.log('BALANCE PROGRESS NEBULA '+JSON.stringify({m,purchases}));ok(m.directHits>0&&m.poisonsApplied>0&&m.poisonTicks>0,'Native Nebula splash and spore poison contribute during the strategy (Poison Zones start at Path 1 tier 3, beyond the 10-wave tutorial budget; covered by the Nebula suites)');}
 }
 return{checks,control,planStepsBought:next,nebulaMetrics:scene.__nebulaBloom.metrics,prioritizeArea,startingGold:level.StartingGold,initialStar:purchases[0].site,purchases,rows,finalGold:num('Money'),lives:num('Lives'),nativeCombatOnly:true};
})()
