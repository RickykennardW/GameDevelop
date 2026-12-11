// Native GDevelop speed, clock and input regression on Stage 1-2.
// Uses an ordinary tower purchase; a high-HP Wisp and a Void Golem are test encounters.
(async()=>{
 const G=testGame,I=G.getInputManager(),stack=G.getSceneStack(),checks=[],samples=[];
 let S=stack.getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' '+JSON.stringify(samples.at(-1)||{}));checks.push(m);};
 const step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){stack.step(ms,n>4?{skipDrawing:true}:undefined);I.onFrameEnded();}};
 const click=(x,y,layer='CampaignUI')=>{
  I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step();
  I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step();
 };
 const button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 const object=o=>click(o.getCenterXInScene(),o.getCenterYInScene(),o.getLayer());
 const key=code=>{I.onKeyPressed(code);step();I.onKeyReleased(code);step();};
 step(5);const C=G.__campaign;C.save.Completed['1-1']=true;
 S.__levelsUI.chooseLevel('1-2');step(2);button(S.__levelsUI.launch);
 const old=S;
 for(let n=0;n<500;n++){
  step();const q=stack.getCurrentScene();if(q!==old&&q?.__missionStory?.junction){S=q;break;}
  await new Promise(r=>setTimeout(r,5));
 }
 step(5);
 const D=S.__devCheats,M=S.__missionStory,V=S.getVariables(),T=S.getTimeManager(),R=S.__campaignRun;
 const select=speed=>{
  if(!D.open){const b=D.g.button;click(b.x+b.w/2,b.y+b.h/2,'DeveloperUI');}
  ok(D.open,'Native DEV panel opens');
  D.scroll=D.maxScroll;D.layout();step(2);
  const b=D.speedButtons.find(b=>b.id==='speed'+speed),{unit,panel,body}=D.g;
  click(panel.x+(b.r.x+b.r.w/2)*unit,body.y+(b.r.y+b.r.h/2-D.scroll)*unit,'DeveloperUI');step(2);
  ok(D.speed===speed&&D.speedLabel.text.endsWith(T.getTimeScale()+'×'),'Native DEV speed button selects '+speed+'×');
  const close=D.exit.r;click(panel.x+(close.x+close.w/2)*unit,panel.y+(close.y+close.h/2)*unit,'DeveloperUI');
 };
 if(globalThis.BALANCE_MODE==='release'){
  ok(G.isPreview()===false&&!D&&!S.__resolveSimulationSpeed&&T.getTimeScale()===1,'Release never initializes DEV speed or its accelerated frame runner');
  return{checks};
 }
 select(10);
 const a=M.actors.Warden,beforeX=a.x,before=T.getTimeFromStart();
 step(18);
 ok(T.getTimeScale()===1&&Math.abs(T.getTimeFromStart()-before-300)<2&&a.x-beforeX<65&&M.phase==='junctionWalk','10× selection leaves cave walking and clock at 1×');
 button(M.skip);step(3);
 ok(T.getTimeScale()===10&&M.junction.ready&&M.junction.percent===0,'Opening Skip recovers selected 10× and leaves download at zero');
 for(const speed of [1,2,5,10]){
  select(speed);
  const begin=T.getTimeFromStart(),attack=S.__starCannon.time,boss=S.__voidGolem.frameTime;
  let totalSteps=0,maxDelta=0;
  const measure=s=>{if(s===S){totalSteps++;maxDelta=Math.max(maxDelta,T.getElapsedTime());}};
  gdjs.callbacksRuntimeScenePostEvents.push(measure);
  step(12,1000/60);
  gdjs.callbacksRuntimeScenePostEvents.pop();
  const row={speed,clock:T.getTimeFromStart()-begin,tower:(S.__starCannon.time-attack)*1000,boss:(S.__voidGolem.frameTime-boss)*1000,totalSteps,maxDelta};
  samples.push(row);
  ok(Math.abs(row.clock-200*speed)<.1&&Math.abs(row.tower-row.clock)<.1&&Math.abs(row.boss-row.clock)<.1,'Scene, tower cooldown and boss clock share the '+speed+'× scale');
  if(speed>=5)ok(maxDelta<=1000/60+1e-5&&totalSteps>=12*speed,'Fast gameplay uses bounded engine updates');
 }
 if(globalThis.BALANCE_MODE==='timer'){
  T.addTimer('CaveQaSurvival');const timer=T.getTimer('CaveQaSurvival');
  step(300,50);
  ok(Math.abs(timer.getTime()-150000)<.01,'15 nominal host seconds produce 150 native gameplay seconds');
  key(27);const stopped=timer.getTime();step(10,50);
  ok(T.getTimeScale()===0&&timer.getTime()===stopped,'Native timer holds while paused at 10×');
  key(27);step(2);
  const remaining=300000-timer.getTime(),batches=Math.floor(remaining/500);
  step(batches,50);step(1,Math.max(0,(300000-timer.getTime())/10));
  ok(Math.abs(timer.getTime()-300000)<.01,'Native gameplay timer reaches 300 seconds after pause and resume');
  return{checks,samples,gameplaySeconds:timer.getTime()/1000,nominalHostSeconds:30,fixtureTimer:true};
 }
 V.get('WaveMode').setString('Waiting');
 const P=S.__freePlacement,card=S.__towerShopUI.cards.find(c=>c.item.Type==='StarCannonTower').background;
 const points=V.get('MonsterPathPoints').toJSObject();
 let spot;
 for(let y=105;y<287&&!spot;y+=8)for(let x=218;x<475;x+=8){
  if(Math.abs(y-points[0].Y)<130&&P.validate('StarCannonTower',x,y).valid){spot=[x,y];break;}
 }
 ok(!!spot,'Legal Star Cannon site near the incoming lane');
 object(card);click(...spot,'');const tower=P.towers().at(-1);
 ok(!!tower,'Tower purchase uses native shop at 10×');
 const spawns=[],native=R.spawned;
 R.spawned=(e,type,index)=>{native(e,type,index);spawns.push({id:e.getUniqueId(),index});e.getBehavior('Health').SetMaxHealth(1000);e.getBehavior('Health').SetHealth(1000);};
 object(S.getObjects('ShopPlayButton')[0]);step(4);
 const position=e=>[e.getCenterXInScene(),e.getCenterYInScene()];
 let enemy,enemyTravel=0,projectileTravel=0,damage=0,shots=tower.getVariables().get('ShotCounter').getAsNumber();
 const previous=new Map();const watch=s=>{
  if(s!==S)return;
  for(const p of S.getObjects('StarCannonProjectile')){
   const [x,y]=position(p),before=previous.get(p.getUniqueId());
   if(before)projectileTravel+=Math.hypot(x-before[0],y-before[1]);
   previous.set(p.getUniqueId(),[x,y]);
  }
  const current=S.getObjects('Enemy')[0];
  if(current){const [x,y]=position(current);
   if(enemy?.id===current.getUniqueId())enemyTravel+=Math.hypot(x-enemy.x,y-enemy.y);
   enemy={id:current.getUniqueId(),x,y};
   damage=Math.max(damage,1000-current.getBehavior('Health').Health());
  }
 };
 gdjs.callbacksRuntimeScenePostEvents.push(watch);
 step(45);
 gdjs.callbacksRuntimeScenePostEvents.pop();
 ok(enemyTravel>100&&projectileTravel>0&&damage>0&&tower.getVariables().get('ShotCounter').getAsNumber()>shots,'10× moves enemies and real projectiles, advances attacks, and lands collision damage');
 const expected=Object.values(R.level.Waves[0].Enemies).reduce((a,b)=>a+b,0);
 ok(spawns.length===expected&&new Set(spawns.map(s=>s.index)).size===expected&&new Set(spawns.map(s=>s.id)).size===expected,'10× visits each native wave slot exactly once');
 const clock=T.getTimeFromStart();key(27);const stopped=T.getTimeFromStart();step(15);
 ok(S.__pauseUI.active&&T.getTimeFromStart()===stopped&&T.getTimeScale()===0,'Escape freezes the native simulation clock');
 key(27);step(5);ok(!S.__pauseUI.active&&T.getTimeScale()===10&&T.getTimeFromStart()>clock,'Escape restores selected 10×');
 const golem=S.createObject('Enemy'),golemVars=golem.getVariables();
 golemVars.get('EnemyType').setString('VoidGolem');S.__novaWisp.ensure(golem);
 golem.setPosition(1300,700);golemVars.get('MoveSpeed').setNumber(0);step();
 const g=S.__voidGolem,gs=golem.__golemState;
 gs.nextCast=g.frameTime+.25;
 for(let n=0;n<75&&!gs.releaseCount;n++)step();
 ok(gs.castCount===1&&gs.releaseCount===1&&Math.abs(gs.nextCast-gs.castStart-g.config.Skill.Cooldown)<.01,'10× Golem cast applies exactly one release and schedules its native cooldown');
 const status=g.fort.members.get(golem.getUniqueId());
 ok(status?.active&&golem.getBehavior('Health').FlatDamageReduction()>g.config.Armor,'Golem status effect applies in the 10× simulation');
 for(let n=0;n<180&&status.active;n++)step();
 ok(!status.active&&golem.getBehavior('Health').FlatDamageReduction()===g.config.Armor,'10× simulation expires the status and restores base armor');
 const campaign=JSON.stringify(C.save);
 V.get('DEV_CHEATS_ENABLED').setBoolean(false);step(5);
 ok(!D.root.visible&&D.speed===null&&T.getTimeScale()<=2&&!D.selectSpeed(5)&&JSON.stringify(C.save)===campaign,'Disabling DEV removes accelerated speed without saving a preference or progression');
 return{checks,samples,spawned:spawns.length,enemyTravel,projectileTravel,damage};
})()

