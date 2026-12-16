// Chapter 2-5 creatures and the Nova Wisp level limit, in the real game (native spawner, route, damage, deaths, Gold, lives).
//   python -B tools/balance-browser.py tools/creatures-qa.js validation/creatures-qa.json --levels            chapters 1-5
//   ... --mode=nova      all 25 missions: what each wave plan holds, and every spawn path that could produce a Nova Wisp
//   ... --mode=shot-c3   leaves Chapter 3's creatures on the road for a screenshot (add a .png path); shot-cast-c3 the elite cast
(async()=>{
 const G=testGame,I=G.getInputManager(),checks=[],info={},wait=ms=>new Promise(r=>setTimeout(r,ms)),mode=globalThis.BALANCE_MODE||'full';let S=G.getSceneStack().getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' | '+JSON.stringify(info).slice(-1500));checks.push(m);},step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){G.getSceneStack().step(ms);I.onFrameEnded();}};
 const click=(x,y,layer='CampaignUI')=>{I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step();I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step();};
 const button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 const enter=async name=>{const old=S,t0=performance.now();for(let i=0;i<3000;i++){step();const c=G.getSceneStack().getCurrentScene();if(c&&c!==old&&c.getName()===name)break;await wait(5);}S=G.getSceneStack().getCurrentScene();info.load=Math.max(info.load||0,Math.round(performance.now()-t0));step(4);if(S===old||S.getName()!==name)throw Error('no transition to '+name);};
 step(4);const C=G.__campaign;C.save.PrologueDone=true;C.devOpen=true;C.save.Completed=Object.fromEntries(C.config.Levels.map(l=>[l.Id,true]));
 const launch=async id=>{const level=C.config.Levels.find(l=>l.Id===id),U=S.__levelsUI;U.chooseChapter(level.Chapter);U.chooseLevel(id);step(3);button(U.launch);await enter('Game Scene');await wait(200);step(10);const ms=S.__missionStory;for(let n=0;n<600&&ms?.modal?.();n++){if(ms.skip?.visible)button(ms.skip);else if(ms.d?.root.visible)button(ms.d.skip);else step();}if(S.__campaignRun.level.Id!==id)throw Error('launched '+S.__campaignRun.level.Id+' instead of '+id);};
 const back=async()=>{S.getVariables().get('Lives').setNumber(0);for(let n=0;n<200&&!S.__campaignRun.result?.visible;n++)step();G.getSceneStack().replace('Levels');await enter('Levels');};
 const typeOf=e=>e.getVariables().get('EnemyType').getAsString(),enemies=()=>S.getObjects('Enemy');
 const spawn=async(types,frames=90)=>{const V=S.getVariables(),R=S.__campaignRun;if(!V.get('WaveActive').getAsBoolean()){R.pendingWave=true;step(2);}const W=S.__waveManager,seen=new Set(enemies());W.queue=types.slice();W.index=0;W.elapsed=0;V.get('EnemiesToSpawn').setNumber(types.length);V.get('SpawnInterval').setNumber(.3);
  const made=[];for(let n=0;n<frames;n++){step();for(const e of enemies())if(!seen.has(e)){seen.add(e);made.push(e);}if(n%30===0)await wait(30);}return made;};
 const ORDER=['Basic','VoidHound','VoidSentinel','VoidGuard','VoidBrute','VoidGolem'],NOVA=['1-1','1-2','1-3','1-4'];   // NovaWispLevels in tools/creatures.json (1-4 since 2026-12-13)

 if(mode==='nova'){
  for(const level of C.config.Levels){
   await launch(level.Id);const R=S.__campaignRun,V=S.getVariables(),K=S.__creatures,allowed=NOVA.includes(level.Id),names=new Set();
   for(let w=1;w<=level.Waves.length;w++){const plan=R.wavePlan(w),spec=level.Waves[w-1],boss=spec.Boss?1:0;plan.queue.slice(boss).forEach(t=>names.add(t));
    if(!level.Survival&&plan.queue.length!==boss+Object.values(spec.Enemies).reduce((a,b)=>a+b,0))throw Error('wave size '+level.Id+' '+w);}
   R.started.clear();info[level.Id]=[...names];
   const legal=[...names].every(t=>level.Chapter===1?ORDER.includes(t):K.config.Types[t]?.Chapter===level.Chapter);
   ok(legal&&names.has('Basic')===allowed,level.Id+': waves hold only this chapter\'s enemies, Nova Wisp '+(allowed?'present':'absent')+' ('+[...names].join(', ')+')');
   ok(K.novaAllowed()===allowed&&K.defaultEnemy()===(allowed?'Basic':level.Chapter===1?'VoidSentinel':K.roster[level.Chapter-1].ids[0]),level.Id+': fallback enemy is '+K.defaultEnemy());
   // developer test targets
   {const d=S.__developerCheats||S.__devCheats;if(!level.Survival&&d?.spawn('dummy')){step(2);const t=enemies().filter(e=>e.__devDummy);if(!t.length)throw Error(level.Id+': no test target appeared; enemies '+enemies().map(typeOf)+' finished '+R.finished+' phase '+S.__missionStory?.phase);ok(t.length===1&&(typeOf(t[0])==='Basic')===allowed,level.Id+': a developer test target is a '+typeOf(t[0]));const hp=t[0].getBehavior('Health');if(hp.FlatDamageReduction()!==0||hp.Health()!==hp.MaxHealth())throw Error('dummy stats');t[0].deleteFromScene();step(2);}else info.noDummy=(info.noDummy||0)+1;}
   // a queue filled with Nova Wisps by anything else (timed spawn, boss reserves, scripts)
   if(level.Survival){await back();continue;}   // the 1-4 evacuation owns its spawns (tools/outpost-runtime.js)
   const made=await spawn(['Basic','Basic'],50);ok(made.length===2&&made.every(e=>(typeOf(e)==='Basic')===allowed&&!!e.__novaState===allowed),level.Id+': a forced Nova Wisp queue spawns '+made.map(typeOf).join(', '));
   // enemies created directly, without a type, by a script (the native default is a Nova Wisp)
   const raw=S.createObject('Enemy');raw.setPosition(900,500);S.__novaWisp.ensure(raw);ok((typeOf(raw)==='Basic')===allowed,level.Id+': an untyped enemy becomes '+typeOf(raw));raw.deleteFromScene();
   const boss=level.Boss?R.chapter.Boss:null;if(boss)ok(!boss.Reserves.includes('Basic')&&boss.Type!=='Basic',level.Id+': boss reserves hold no Nova Wisp');
   if(!allowed)ok(!enemies().some(e=>typeOf(e)==='Basic'),level.Id+': no Nova Wisp on the field');
   await back();
  }
  return{checks,mode,info};
 }

 const shot=mode.match(/^shot-(cast-)?c(\d)$/),only=shot?[Number(shot[2])]:[1,2,3,4,5],reference=S.getGame().getSceneAndExtensionsData('Game Scene').sceneData.variables.find(v=>v.name==='EnemyTypes');
 const plain=v=>v.type==='structure'?Object.fromEntries(v.children.map(c=>[c.name,plain(c)])):v.type==='array'?v.children.map(plain):v.value,T=plain(reference);
 for(const chapter of only){
  // the first mission of the chapter that really uses every role of its roster
  const level=C.config.Levels.filter(l=>l.Chapter===chapter).sort((a,b)=>new Set(b.Waves.flatMap(w=>Object.keys(w.Enemies))).size-new Set(a.Waves.flatMap(w=>Object.keys(w.Enemies))).size)[0];await launch(level.Id);
  const R=S.__campaignRun,V=S.getVariables(),K=S.__creatures,g=S.__voidGolem,tag='C'+chapter+' ';
  if(chapter===1){
   const ids=K.roster[0].ids.filter(id=>T[id].Classification!=='Boss'&&T[id].Classification!=='Summoned'),made=await spawn(['VoidHound','VoidSentinel','VoidGuard','VoidGolem'],110);info.c1={roster:K.roster[0].ids,made:made.map(typeOf),actors:K.actors.size};
   ok(ids.join()==='Basic,VoidHound,VoidSentinel,VoidGuard,VoidGolem'&&!K.actors.size&&made.length===4&&!made.some(e=>e.__creatureState),tag+level.Id+': the original family spawns through its original owners');
   ok(made[0].__houndState&&made[1].__voidCommonState&&made[2].__voidCommonState&&made[3].__golemState,tag+'Hound, Sentinel, Guard and Golem keep their own runtimes');await back();continue;
  }
  const ids=K.roster[chapter-1].ids.filter(id=>K.is(id));ok(ids.length===6&&ids.every((id,i)=>T[id].Reference===ORDER[i]&&T[id].Chapter===chapter),tag+'roster covers all six roles: '+ids.join(', '));
  const made=await spawn(ids,150);ok(made.map(typeOf).join()===ids.join(),tag+level.Id+': all six creatures spawn natively');
  for(let n=0;n<100&&!made.every(e=>e.__creatureRig?.ready);n++){step();await wait(20);}
  const spec=level.Waves[V.get('Wave').getAsNumber()-1],anims=S._objects.get('Enemy').animations;
  for(const [i,e]of made.entries()){
   const id=ids[i],ref=T[ORDER[i]],v=e.getVariables(),h=e.getBehavior('Health'),elite=ORDER[i]==='VoidGolem',size=elite?64:48,box=e.getAABB();
   ok(['HP','Armor','Speed','Reward'].every(k=>T[id][k]===ref[k]),tag+id+': base stats equal '+ref.Name);
   ok(h.MaxHealth()===Math.ceil(ref.HP*spec.HealthScale)&&h.FlatDamageReduction()===ref.Armor&&Math.abs(v.get('MoveSpeed').getAsNumber()-ref.Speed*spec.SpeedScale)<1e-6&&v.get('GoldReward').getAsNumber()===level.EnemyRewards[id]&&v.get('EnemyName').getAsString()===T[id].Name,tag+id+': live HP '+h.MaxHealth()+', armor '+h.FlatDamageReduction()+', speed, Gold '+v.get('GoldReward').getAsNumber()+' and name are right');
   ok(e.getWidth()===size&&e.getHeight()===size&&Math.abs(box.max[0]-box.min[0]-size)<.5&&Math.abs(box.max[1]-box.min[1]-size)<.5&&e.getAnimationName()===id+'Idle_Down',tag+id+': hitbox '+size+' px');
   ok(e.__creatureRig.ready&&e.__creatureRig.body.visible&&e.getOpacity()===0&&e.__creatureState.mode==='Move',tag+id+': drawn from its own sheet and walking');
   const bar=S.__enemyHealthBars?.bars?.get(e.getUniqueId());if(bar)info['bar'+id]=bar.width;
  }
  ok(S.__monsterDiscovery&&ids.every(id=>S.__monsterDiscovery.has(id)),tag+'real spawns recorded all six in the Archive');
  if(shot){const cam=S.getLayer('');for(let n=0;n<40;n++)step();const k=shot[1]?made[5]:made[3];if(shot[1]){k.__creatureState.nextCast=g.frameTime;for(let n=0;n<34;n++)step();}cam.setCameraX(k.getCenterXInScene());cam.setCameraY(k.getCenterYInScene());cam.setCameraZoom(cam.getCameraZoom()*2);step(2);return{checks,mode,info};}
  // frames, directions and route
  const pts=V.get('MonsterPathPoints').toJSObject(),dist=(x,y)=>{let d=1e9;for(let i=1;i<pts.length;i++){const a=pts[i-1],b=pts[i],dx=b.X-a.X,dy=b.Y-a.Y,L=dx*dx+dy*dy||1,q=Math.max(0,Math.min(1,((x-a.X)*dx+(y-a.Y)*dy)/L));d=Math.min(d,Math.hypot(x-a.X-q*dx,y-a.Y-q*dy));}return d;};
  const frames=new Map(made.map(e=>[e,new Set()])),dirs=new Set();let off=0;V.get('Lives').setNumber(99);
  for(let n=0;n<60*5;n++){step();for(const e of made)if(enemies().includes(e)&&e.__creatureState){frames.get(e).add(e.__creatureState.frame);dirs.add(e.__creatureState.direction);off=Math.max(off,dist(e.getCenterXInScene(),e.getCenterYInScene()));}}
  ok([...frames.values()].every(s=>s.size===6),tag+'every creature plays its six walk frames');ok(off<34,tag+'all stay on the road (max '+off.toFixed(1)+' px)');info['dirs'+chapter]=[...dirs];
  for(let n=0;n<200&&!ids.every(id=>Object.values(K.config.Types[id].Views).map(v=>K.base(v.Image)).every(Boolean));n++)await wait(20);   // sheets of types outside this mission's waves load on demand
  for(const id of ids)for(const d of ['Down','Up','Left','Right'])for(const [m,n]of Object.entries(K.config.Types[id].Frames))for(let f=0;f<n;f++){const t=K.texture(id,d,m,f);if(!t||!t.valid||t.frame.x+t.frame.width>t.baseTexture.width||t.frame.y+t.frame.height>t.baseTexture.height)throw Error('bad frame '+id+d+m+f);}
  ok(true,tag+'all frames of all directions load inside their sheets ('+ids.map(id=>Object.values(K.config.Types[id].Frames).reduce((a,b)=>a+b,0)*4).join('/')+')');
  // elite ability: same numbers and timing as Void Fortification
  const elite=made[5],es=elite.__creatureState,guard=made[3],skill=V.get('VoidGolemConfig').toJSObject().Skill;ok(K.isElite(elite)&&Math.abs(es.nextCast-es.born-skill.Cooldown)<.05,tag+ids[5]+': first cast waits the full '+skill.Cooldown+' s cooldown');
  guard.setPosition(elite.getCenterXInScene()-24+20,elite.getCenterYInScene()-24);guard.getVariables().get('Waypoint').setNumber(elite.getVariables().get('Waypoint').getAsNumber());
  es.nextCast=g.frameTime;step(2);const x=elite.getX(),y=elite.getY(),armor=guard.getBehavior('Health').FlatDamageReduction();ok(es.casting&&es.mode==='Skill'&&elite.getVariables().get('EnemyState').getAsString()==='Casting',tag+ids[5]+' stops to cast '+T[ids[5]].SpecialAbility);
  const castFrames=new Set();let released=false;for(let n=0;n<60&&es.casting;n++){castFrames.add(es.frame);if(Math.hypot(elite.getX()-x,elite.getY()-y)>.01)throw Error('moved while casting');step();if(es.releaseCount&&!released){released=true;info['release'+chapter]=+(g.frameTime-es.castStart).toFixed(2);}}
  ok(released&&!es.casting&&castFrames.size===4&&Math.abs(info['release'+chapter]-skill.ReleaseTime)<.05,tag+'cast holds position, plays four frames, releases at '+info['release'+chapter]+' s');
  ok(guard.getBehavior('Health').FlatDamageReduction()===armor+skill.ArmorBonus,tag+'nearby ally gains +'+skill.ArmorBonus+' armor');
  for(let n=0;n<60*(skill.Duration+.5);n++)step();ok(!enemies().includes(guard)||guard.getBehavior('Health').FlatDamageReduction()===T[ids[3]].Armor,tag+'the armor expires after '+skill.Duration+' s');
  // hit, death, Gold
  const fresh=await spawn(ids,150),money=()=>V.get('Money').getAsNumber(),played=()=>({...S.__audio?.stats.requested}),E=S.__enemyVariant,before={...E.stats},snd=played();ok(fresh.length===6,tag+'a second group spawns');
  for(const e of fresh){const hp=e.getBehavior('Health').Health();S.__starCannon.deal(null,e,30);step(2);if(!(e.getBehavior('Health').Health()<hp&&e.__creatureState.mode==='Hit'&&e.__creatureRig.body.tint!==0xffffff))throw Error('no hit reaction '+typeOf(e)+' '+e.__creatureState.mode);}
  ok(true,tag+'each creature flashes and plays its hit frames');ok(E.stats.sparks>before.sparks,tag+'chapter hit sparks appear');
  const cash=money(),due=fresh.reduce((n,e)=>n+e.getVariables().get('GoldReward').getAsNumber(),0)+made.filter(e=>enemies().includes(e)).reduce((n,e)=>n+e.getVariables().get('GoldReward').getAsNumber(),0),alive=enemies().slice(),deathFrames=new Map(fresh.map(e=>[e,new Set()]));
  V.get('EnemiesToSpawn').setNumber(1);   // keep the wave open so its clear Gold does not mix into the kill Gold
  for(const e of alive)S.__starCannon.deal(null,e,1e9);step();ok(fresh.every(e=>e.__creatureState.dying&&e.__creatureState.mode==='Death'),tag+'lethal damage starts the death animation');
  for(let n=0;n<70;n++){for(const e of fresh)if(enemies().includes(e))deathFrames.get(e).add(e.__creatureState.frame);step();}
  ok([...deathFrames.values()].every(s=>s.size===5)&&!enemies().some(e=>alive.includes(e))&&!K.actors.size,tag+'five death frames play, then the bodies leave the scene');
  ok(money()-cash===due,tag+'kills pay exactly '+due+' Gold');ok(E.stats.bursts>=before.bursts+6,tag+'chapter death bursts appear');
  const now=played(),key='_c'+chapter;info['sound'+chapter]=Object.fromEntries(Object.entries(now).filter(([k])=>k.startsWith('Creature')));ok(['CreatureAppear','CreatureHit','CreatureDeath','CreatureEliteDeath'].every(k=>(now[k+key]||0)>(snd[k+key]||0)||k==='CreatureAppear'&&now[k+key]>0)&&now['CreatureCast'+key]>0,tag+'arrival, hit, cast, death and elite death sounds are requested');
  // leaks cost the same as the original family: one creature, then its reference enemy would cost one life each
  V.get('Lives').setNumber(50);const [leak]=await spawn([ids[0]],30),last=pts.at(-1);leak.setPosition(last.X-24,last.Y-24);leak.getVariables().get('Waypoint').setNumber(pts.length-1);for(let n=0;n<120&&enemies().includes(leak);n++)step();
  info['leak'+chapter]=50-V.get('Lives').getAsNumber();ok(!enemies().includes(leak)&&info['leak'+chapter]===1,tag+'a leaked creature leaves and costs '+info['leak'+chapter]+' life');
  ok(!enemies().some(e=>ORDER.includes(typeOf(e))),tag+'no Chapter 1 enemy appeared');
  await back();
 }
 return{checks,mode,info};
})()
