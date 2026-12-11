if(runtimeScene.__pauseUI?.frameBlocked)return; // Pause preserves the current owner and input state.
// Ember Hollow (scene.__outpost): Stage 1-3 THE FALLEN OUTPOST and Stage 1-4 LAST DEPARTURE (user, 2026-12-12).
// Data: scene variable OutpostConfig (tools/build-outpost.py from tools/outpost-config.json, the Blender anchors of
// tools/outpost-anchors.json and the survivor sheets of tools/civilian-sheets.json).
//  - The settlement burns: fire, smoke, embers, sparks, steam and blinking emergency lights drawn at the anchor points
//    each Blender model carries (fractions of its sprite), so the effects stay on the buildings at any map scale.
//  - Survivors are drawn sprites (PIXI), never Enemy objects: no targeting, collision, placement blocking, rewards,
//    Lives or wave logic ever sees them. Their own group: O.civs.
//    1-3 (Mode Rescue): they leave the burning buildings on a schedule, look around, flinch when a monster comes close,
//    run along the road to Astra (the road is the one open way across the outpost), are rescued at the shield and
//    wait beside the evacuation vessel.
//    1-4 (Mode Evacuation): they wait at the gathering area and board the vessel one by one, up the ramp.
//  - The evacuation vessel replaces its map decoration (which stays as the placement blocker, invisible): engines,
//    lights, smoke and sparks; in 1-3 it tries to launch and fails; in 1-4 the ramp opens, and after the countdown it
//    closes, the engines spool up, the thrusters ignite and the vessel lifts off into the sky.
//  - 1-4 has no waves: a 05:00 countdown on mission time (it stops whenever the game or a story scene pauses, never
//    resets, stops when the mission ends) and five one-minute phases of timed spawns from the Chapter 1 roster,
//    pushed into the existing wave queue (tools/nova-wave-manager.js / nova-spawn-runtime.js) so spawning, rewards,
//    pathing and Lives stay the native ones. The single configured wave is held open until the vessel has left, so
//    the victory (campaign-game-runtime r.validVictory) needs: countdown at zero, every survivor aboard, departure done.
//    States: MISSION STARTING, EVACUATION ACTIVE, FINAL EVACUATION, DEPARTURE SEQUENCE, MISSION COMPLETED, MISSION FAILED.
const scene=runtimeScene,game=scene.getGame(),run=scene.__campaignRun,sv=scene.getVariables();
if(!run||run.disposed||run.level.Prologue||!sv.has('OutpostConfig'))return;
let O=scene.__outpost;
if(!O){
 const cfg=sv.get('OutpostConfig').toJSObject(),L=cfg.Levels?.[run.level.Id];
 if(!L){scene.__outpost={none:true,spawnSpec:()=>null,ready:()=>true};return;}
 const images=game.getImageManager(),world=scene.getLayer('').getRenderer().getRendererObject();
 // textures load on demand (they are not used by any scene object): EMPTY until ready; survivor sheets stay crisp (nearest)
 const loaded=new Map(),tex=(path,crisp)=>{let x=loaded.get(path);if(x!==undefined)return x||PIXI.Texture.EMPTY;loaded.set(path,null);
  images.loadResource(path).then(()=>{const y=images.getPIXITexture(path);if(crisp&&y?.baseTexture){y.baseTexture.scaleMode=PIXI.SCALE_MODES.NEAREST;y.baseTexture.update?.();}loaded.set(path,y);}).catch(()=>{});return PIXI.Texture.EMPTY;};
 O=scene.__outpost={cfg,L,mode:L.Mode,level:run.level.Id,state:'MISSION STARTING',T:0,age:0,started:false,ready:()=>!!scene.__missionStory&&!scene.__missionStory.modal?.(),
  civs:[],parts:[],emitters:[],ship:null,rescued:0,aboard:0,halted:false,departed:false,departAge:-1,attemptAt:30,attempt:null,seed:20261212,phase:-1,oneShotAt:6,
  stats:{spawned:0,phaseSpawns:[0,0,0,0,0],boarded:[],rescued:[],halts:0,attempts:0,fails:0,maxT:0,states:['MISSION STARTING']}};
 O.rand=()=>{O.seed=(Math.imul(O.seed,1664525)+1013904223)>>>0;return O.seed/4294967296;};
 O.fire=new PIXI.Graphics();O.fire.zIndex=29350;O.back=new PIXI.Graphics();O.glow=new PIXI.Graphics();O.glow.blendMode=PIXI.BLEND_MODES.ADD;O.smoke=new PIXI.Graphics();O.top=new PIXI.Graphics();O.top.blendMode=PIXI.BLEND_MODES.ADD;
 O.back.zIndex=95;O.glow.zIndex=28000;O.smoke.zIndex=29400;O.top.zIndex=29410;world.addChild(O.back,O.glow,O.fire,O.smoke,O.top);
 // ---- survivor sheet frames
 const C=cfg.Civilians,cw=C.Cell[0],ch=C.Cell[1];O.frameCache={};
 O.frame=(type,dir,mode,i)=>{const key=type+dir+mode+i;let f=O.frameCache[key];if(f)return f;const base=tex(C.Types[type].Sheet,true);if(base===PIXI.Texture.EMPTY||!base.baseTexture?.valid)return PIXI.Texture.EMPTY;
  const row=C.Rows.indexOf(dir),col=C.Cols.find(c=>c.Mode===mode),x=(col.Start+i%col.Count)*cw;return O.frameCache[key]=new PIXI.Texture(base.baseTexture,new PIXI.Rectangle(x,Math.max(0,row)*ch,cw,ch));};
 O.civ=(type,x,y,extra)=>{const sp=new PIXI.Sprite(PIXI.Texture.EMPTY);sp.anchor.set(C.Anchor[0],C.Anchor[1]);sp.scale.set(cfg.CivilianScale);world.addChild(sp);
  const c=Object.assign({type,x,y,sprite:sp,face:'Down',mode:'Idle',anim:O.rand()*2,state:'idle',path:[],speed:(L.Speed||78)*(type==='Elder'?.7:1),scare:0,boost:0,alpha:1,look:O.rand()*3},extra||{});O.civs.push(c);return c;};
 // ---- the map: decorations by Kind, anchors by asset
 O.decos=()=>scene.getObjects('Ground_Decoration').filter(o=>o.getVariables().get('Kind').getAsString());
 // the drawn box of a map piece: island-render-runtime scales the 64 px object about its centre by style x LocalScale
 O.box=o=>{const v=o.getVariables(),k=(scene.__worldStyle?.props?.[v.get('Kind').getAsString()]||1)*(v.get('LocalScale').getAsNumber()||1),w=o.getWidth()*k,h=o.getHeight()*k;return{x:o.getCenterXInScene()-w/2,y:o.getCenterYInScene()-h/2,w,h};};
 O.asset=kind=>L.Kinds[kind];
 O.anchorsOf=(o,kind)=>{const id=O.asset(kind),A=id&&cfg.Anchors[id];if(!A)return null;const b=O.box(o),pxm=b.w/(A.Profile==='structure1024'?12.8:6.4),out={pxm,box:b};
  for(const k of ['fire','smoke','spark','ember','steam','light','engine','thruster','door','ramp'])out[k]=(A[k]||[]).map(([fx,fy,s])=>({x:b.x+fx*b.w,y:b.y+fy*b.h,s}));return out;};
 O.find=kind=>O.decos().find(o=>o.getVariables().get('Kind').getAsString()===kind);
 O.init=()=>{
  const decos=O.decos();if(!decos.length||!scene.__chapterMap?.config?.Points?.length||!scene.__missionStory?.actors)return false;
  for(const o of decos){const kind=o.getVariables().get('Kind').getAsString();if(kind===L.Ship)continue;const a=O.anchorsOf(o,kind);if(!a)continue;
   for(const k of ['fire','smoke','spark','ember','steam','light'])for(const p of a[k])O.emitters.push({kind:k,x:p.x,y:p.y,s:p.s*a.pxm,t:O.rand()*10,ph:O.rand()*6.28,depth:100+Math.round(a.box.y+a.box.h*.64)});
   O.doors=O.doors||{};O.doors[kind]=a.door[0]||{x:a.box.x+a.box.w/2,y:a.box.y+a.box.h*.7};}
  const so=O.find(L.Ship);if(so){const a=O.anchorsOf(so,L.Ship);
   const sp=new PIXI.Sprite(PIXI.Texture.EMPTY);for(const f of [cfg.ShipIdle,...cfg.ShipRamp])tex(f);world.addChild(sp);const sh=new PIXI.Graphics();world.addChild(sh);
   O.ship={o:so,a,sprite:sp,shadow:sh,ramp:0,rampTarget:0,get frames(){return cfg.ShipRamp.map(f=>tex(f));},get idle(){return tex(cfg.ShipIdle);},power:.15,shake:0,lift:0,alpha:1,thrust:0,flare:0};
   so.setOpacity(0);}
  O.road=scene.__chapterMap.config.Points.map(p=>({x:p.X,y:p.Y}));O.end=O.road[O.road.length-1];
  // 1-3 war aftermath: scorched ground, burning wreckage and ash, only on open ground (never on the road or a structure).
  // Ground fires are drawn under every object, so a tower built on a scar simply covers it; they never block placement.
  const A=L.Aftermath;if(A){const S=A.Bounds,boxes=decos.map(o=>O.box(o));O.scars=[];O.ash=[];
   O.scarG=new PIXI.Graphics();O.scarG.zIndex=94;O.ground=new PIXI.Graphics();O.ground.zIndex=96;world.addChild(O.scarG,O.ground);
   for(let k=0;k<A.Tries&&O.scars.length<A.Count;k++){const x=S.left+30+O.rand()*(S.right-S.left-60),y=S.top+30+O.rand()*(S.bottom-S.top-60);
    if(O.nearestOnRoad(x,y).d<A.RoadClear||boxes.some(b=>x>b.x-10&&x<b.x+b.w+10&&y>b.y-10&&y<b.y+b.h+10)||O.scars.some(q=>Math.hypot(q.x-x,q.y-y)<A.Spacing))continue;
    O.scars.push({x,y,r:14+O.rand()*20,fire:O.scars.filter(q=>q.fire).length<A.Fires,ph:O.rand()*6.28,ash:O.rand()<.35});}
   const G=O.scarG;
   for(const q of O.scars){const n=5+Math.floor(O.rand()*4);
    for(let i=0;i<n;i++){const a=O.rand()*6.28,d=O.rand()*q.r*.6;G.beginFill(q.ash?0x5d5552:0x120a09,q.ash?.22:.3).drawEllipse(q.x+Math.cos(a)*d,q.y+Math.sin(a)*d*.5,q.r*(.45+O.rand()*.5),q.r*(.22+O.rand()*.25)).endFill();}
    if(!q.ash)for(let i=0;i<4;i++){const a=O.rand()*6.28;G.lineStyle(1.5,0x0a0606,.35).moveTo(q.x,q.y).lineTo(q.x+Math.cos(a)*q.r*1.4,q.y+Math.sin(a)*q.r*.7).lineStyle(0);}
    if(q.fire)for(let i=0;i<3;i++){const a=O.rand()*3.14,l=q.r*.9,w=3,c=Math.cos(a)*l/2,sn=Math.sin(a)*l/4;   // charred beams of the wreckage
     G.beginFill(i%2?0x2a1a14:0x1c1210,1).drawPolygon([q.x-c-w*Math.sin(a)*.5,q.y-sn+w*.5,q.x+c-w*Math.sin(a)*.5,q.y+sn+w*.5,q.x+c,q.y+sn-w*.5,q.x-c,q.y-sn-w*.5]).endFill();}
    for(let i=0;i<5;i++)G.beginFill(0x2b2422,.8).drawRect(Math.round(q.x+(O.rand()-.5)*q.r*1.6),Math.round(q.y+(O.rand()-.5)*q.r*.8),2,2).endFill();}
   for(let i=0;i<A.Ash;i++)O.ash.push({x:S.left+O.rand()*(S.right-S.left),y:S.top+O.rand()*(S.bottom-S.top),v:8+O.rand()*14,ph:O.rand()*6.28,ember:O.rand()<.18});
   O.ashBounds=S;for(let i=0;i<A.Columns;i++)O.emitters.push({kind:'column',x:S.left+(i+.5+(O.rand()-.5)*.6)*(S.right-S.left)/A.Columns,y:S.top-6,s:46,t:0,ph:O.rand()*6.28});}
  if(O.mode==='Evacuation'){const g=O.find(L.Gather),b=g?O.box(g):{x:O.end.x+60,y:O.end.y-40,w:80,h:60};O.gather={x:b.x+b.w/2,y:b.y+b.h*.62};
   for(let i=0;i<L.Civilians;i++){const t=C.Order[i%C.Order.length],a=i*2.399,r=12+7*Math.sqrt(i);O.civ(t,O.gather.x+Math.cos(a)*r*1.4,O.gather.y+Math.sin(a)*r*.7,{state:'wait',id:i,face:['Down','Left','Right','Up'][i%4]});}}
  O.ready13=true;return true;
 };
 // ---- route helpers (survivors run along the road: the one open way across the outpost)
 O.nearestOnRoad=(x,y)=>{let best={d:1e9};for(let i=0;i<O.road.length-1;i++){const a=O.road[i],b=O.road[i+1],dx=b.x-a.x,dy=b.y-a.y,l=dx*dx+dy*dy||1,t=Math.max(0,Math.min(1,((x-a.x)*dx+(y-a.y)*dy)/l)),px=a.x+dx*t,py=a.y+dy*t,d=Math.hypot(px-x,py-y);if(d<best.d)best={d,i,x:px,y:py};}return best;};
 O.routeFrom=(x,y,goal)=>{const n=O.nearestOnRoad(x,y),path=[{x:n.x,y:n.y}];for(let i=n.i+1;i<O.road.length;i++)path.push(O.road[i]);path.push(goal);return path;};
 O.hubSpot=i=>{const M=scene.__missionStory,h=M.hub||{x:O.end.x,y:O.end.y},a=-Math.PI/2+(i%5-2)*.42;return{x:h.x+Math.cos(a)*44,y:h.y+12+Math.sin(a)*20};};
 O.shelterSpot=i=>{const s=O.ship?.a.ramp[0]||O.end,a=(i*2.399)%6.28,r=18+8*Math.sqrt(i);return{x:s.x+30+Math.cos(a)*r*1.3,y:s.y+12+Math.abs(Math.sin(a))*r*.6};};
 // ---- particles
 O.puff=(kind,x,y,s,vx=0,vy=0,life=1)=>{if(O.parts.length>520)O.parts.shift();O.parts.push({kind,x,y,s,vx,vy,life,age:0,r:O.rand()});};
 O.burst=(x,y,s,n=12,kind='spark')=>{for(let i=0;i<n;i++){const a=O.rand()*6.28,v=(40+O.rand()*90)*s;O.puff(kind,x,y,s,Math.cos(a)*v,Math.sin(a)*v*.6-40*s,.35+O.rand()*.4);}};
 O.sound=key=>scene.__audio?.play(key);
 O.say=(filter)=>{const M=scene.__missionStory;if(!M?.def?.Comms||M.none)return;for(const c of M.def.Comms.filter(filter))M.comms.push(c);};
 // ---- 1-4 spawning (the native wave queue)
 O.spawnSpec=()=>O.mode==='Evacuation'&&O.phase>=0?L.Phases[O.phase]:null;
 O.pick=ph=>{const mix=Object.entries(ph.Mix),tot=mix.reduce((n,[,w])=>n+w,0);let r=O.rand()*tot;for(const [t,w] of mix){if((r-=w)<0)return t;}return mix[0][0];};
 O.feed=()=>{const m=scene.__waveManager;if(!m||!sv.get('WaveActive').getAsBoolean())return;
  const ph=L.Phases[O.phase];if(O.T<L.Duration){
   if(!ph.__once){ph.__once=true;for(const t of ph.Once||[]){m.queue.push(t);O.stats.phaseSpawns[O.phase]++;}}
   if(O.interval!==ph.Interval){O.interval=ph.Interval;sv.get('SpawnInterval').setNumber(ph.Interval);}   /* set on each phase change only, so other scripts may adjust it */while(m.queue.length-m.index<2){m.queue.push(O.pick(ph));O.stats.phaseSpawns[O.phase]++;}
   sv.get('WaveSpawningFinished').setBoolean(false);sv.get('WaveEnemyCount').setNumber(m.queue.length);
  }else if(m.queue.length>m.index)m.queue.length=m.index;   // 00:00: spawning stops
  sv.get('EnemiesToSpawn').setNumber(Math.max(m.queue.length-m.index,O.departed?0:1));   // the wave stays open until the vessel has left
 };
 O.setState=s=>{if(O.state===s)return;O.state=s;O.stats.states.push(s);};
 // ---- the compact panel (top centre, under the HUD), drawn in the campaign UI layer
 O.ui=new PIXI.Container();run.root.addChild(O.ui);O.uiBg=new PIXI.Graphics();O.ui.addChild(O.uiBg);
 const T=(size,fill)=>{const t=run.text('',size,fill,true,O.ui);t.anchor.set(.5);return t;};
 O.uiMain=T(18,0xf2dca4);O.uiSub=T(11,0xc8d2e6);O.uiNote=T(10,0xffb08a);
 O.float=[];O.floatText=(s,x,y,col)=>{const t=new PIXI.Text(s,{fontFamily:'Arial',fontSize:13,fill:col||0xffe7a8,fontWeight:'bold',stroke:0x140a06,strokeThickness:3});t.anchor.set(.5,1);t.zIndex=29500;world.addChild(t);t.position.set(x,y);O.float.push({t,age:0});};
 O.dispose=()=>{for(const d of [O.back,O.glow,O.fire,O.smoke,O.top,O.ui,O.scarG,O.ground])d?.destroy({children:true});for(const c of O.civs)c.sprite.destroy();for(const f of O.float)f.t.destroy();if(O.ship){O.ship.sprite.destroy();O.ship.shadow.destroy();}};
 // ---- story beats (campaign-story-runtime: def.Finale 'outpost')
 O.beat=b=>{const s=O.ship;(O.stats.beats=O.stats.beats||[]).push(b);
  if(b==='launch'&&s){O.attempt={age:0,len:3.2,cinematic:true};O.sound('EngineStartup');}
  if(b==='fail'&&s){O.failBurst();}
  if((b==='tremor'||b==='quake')){O.quake=1.4;O.sound('Tremor');const M=scene.__missionStory;if(M)M.flash=Math.max(M.flash||0,.35);}
  if(b==='watch'){O.sound('RescueChime');}};
 O.failBurst=()=>{const s=O.ship;if(!s)return;O.stats.fails++;O.attempt=null;s.power=.15;s.shake=.8;O.sound('EngineFail');for(const p of s.a.engine)O.burst(p.x,p.y,s.a.pxm/40,16);for(const p of s.a.smoke)for(let i=0;i<4;i++)O.puff('smoke',p.x,p.y,p.s*s.a.pxm*1.4,(O.rand()-.5)*20,-30,2.4);};
}
if(O.none)return;
const L=O.L;
if(!O.ready13&&!O.init())return;
const M=scene.__missionStory,time=scene.getTimeManager(),dt=Math.min(.1,Math.max(0,time.getElapsedTime()/1000)),paused=scene.getLayer('').getTimeScale()===0||sv.get('CampaignCombatPaused').getAsBoolean(),
 step=paused?0:dt,defeat=sv.get('DefeatActive').getAsBoolean()||sv.get('Lives').getAsNumber()<=0,enemies=scene.getObjects('Enemy'),started=sv.get('Wave').getAsNumber()>=1;
O.age+=step;
// ---------------------------------------------------------------- mission clock and states
if(defeat){if(O.state!=='MISSION FAILED')O.setState('MISSION FAILED');}
else if(O.mode==='Evacuation'){
 if(started&&!O.started){O.started=true;O.phase=0;O.setState('EVACUATION ACTIVE');O.sound('EvacAlarm');if(O.ship)O.ship.rampTarget=1;}
 if(O.started&&!O.departed){
  if(O.T<L.Duration){const before=Math.ceil(L.Duration-O.T);O.T=Math.min(L.Duration,O.T+step);O.stats.maxT=O.T;const left=Math.ceil(L.Duration-O.T);
   if(left<=10&&left<before&&left>0)O.sound('CountdownTick');
   const ph=Math.min(L.Phases.length-1,Math.floor(O.T/60));if(ph!==O.phase){O.phase=ph;if(ph>0)O.sound('EvacAlarm');}
   O.said=O.said||new Set();O.say(c=>c.At!=null&&O.T>=c.At&&!O.said.has(c.At)&&O.said.add(c.At));   // radio lines at fixed mission times (story-config Comms At)
   if(O.T>=L.Duration-60&&O.state==='EVACUATION ACTIVE'){O.setState('FINAL EVACUATION');O.sound('ShipInstability');}
   if(O.T>=L.Duration){O.setState('DEPARTURE SEQUENCE');O.sound('EvacAlarm');}}
  O.feed();
  // departure: countdown done, everyone aboard, the field clear
  if(O.T>=L.Duration&&O.departAge<0&&O.aboard>=L.Civilians&&!enemies.length){O.departAge=0;O.sound('RampMotor');if(O.ship)O.ship.rampTarget=0;}
 }
 if(O.departed){O.feed();if(O.state!=='MISSION COMPLETED')O.setState('MISSION COMPLETED');}   // the held wave is released: the native wave end and victory follow
}else{   // Rescue (1-3): the schedule runs on mission time from the first wave
 if(started&&!O.started){O.started=true;O.setState('EVACUATION ACTIVE');}
 if(O.started&&!run.finished)O.T+=step;
}
// ---------------------------------------------------------------- survivors
const hub=M?.hub,astra=M?.actors?.Astra,near=(x,y,r)=>enemies.some(e=>Math.hypot(e.getCenterXInScene()-x,e.getCenterYInScene()-y)<r);
if(O.mode==='Rescue'&&O.started){
 for(const [i,s] of (L.Schedule||[]).entries()){if(s.__done||run.finished||sv.get('Wave').getAsNumber()<s.Wave)continue;s.__t=(s.__t||0)+step;if(s.__t<s.Delay)continue;s.__done=true;const d=O.doors?.[s.From];if(!d)continue;
  const c=O.civ(s.Type,d.x,d.y,{state:'emerge',id:i,age:0,alpha:0});c.goal=O.hubSpot(i);c.path=O.routeFrom(d.x,d.y,c.goal);O.sound('CivilianPanic');}
}
if(O.mode==='Evacuation'&&O.started&&O.ship&&O.departAge<0){
 const s=O.ship,foot=s.a.ramp[0],door=s.a.door[0],walking=O.civs.find(c=>c.state==='toRamp'||c.state==='up');
 O.halted=!!foot&&(near(foot.x,foot.y,L.HaltRadius)||near(O.end.x,O.end.y,L.HaltRadius));   /* the landing zone: the ramp and the road end at the pad */if(O.halted&&!O.wasHalted){O.stats.halts++;O.sound('ShipInstability');if(!O.saidHalt){O.saidHalt=true;O.say(c=>c.Event==='halt');}}O.wasHalted=O.halted;
 O.boardClock=(O.boardClock||0)+(O.halted||s.ramp<.99?0:step);
 const every=O.T>=L.Duration?L.BoardEveryLate:L.BoardEvery,next=O.civs.find(c=>c.state==='wait');
 if(!walking&&next&&O.boardClock>=every&&!O.halted&&s.ramp>=.99){O.boardClock=0;next.state='toRamp';next.path=[{x:foot.x+10,y:foot.y+10},{x:foot.x,y:foot.y}];O.sound('BoardingChime');}
 if(!walking&&!next&&O.aboard>=L.Civilians&&!O.saidAll){O.saidAll=true;O.say(c=>c.Event==='all_aboard');}
 for(const c of O.civs)if(c.state==='up'&&!c.path.length){c.state='boarding';c.age=0;}
 for(const c of O.civs)if(c.state==='toRamp'&&!c.path.length){c.state='up';c.path=[{x:door.x,y:door.y+4}];c.speed*=.55;O.sound('BoardingStep');}
}
for(const c of O.civs){
 c.anim+=step;let mv=0;const frozen=step===0;
 if(c.state==='emerge'){c.age+=step;c.alpha=Math.min(1,c.age/.5);c.mode='Idle';c.face=['Left','Right','Down'][Math.floor(c.age*1.6)%3];if(c.age>1.3){c.state='run';O.sound('CivilianSteps');}}
 if(['run','toRamp','up','toShelter'].includes(c.state)&&c.path.length){
  const halt=O.mode==='Evacuation'&&O.halted&&c.state!=='up';
  if(!halt&&near(c.x,c.y,L.ScareRadius||90)&&c.scare<=0&&c.state==='run'){c.scare=.45;c.boost=2.2;O.sound('CivilianPanic');}
  if(c.scare>0){c.scare-=step;c.mode='Hit';}
  else if(halt){c.mode='Hit';}
  else{const p=c.path[0],dx=p.x-c.x,dy=p.y-c.y,d=Math.hypot(dx,dy),v=c.speed*(c.boost>0?1.35:1)*step;c.boost-=step;
   if(d<=v){c.x=p.x;c.y=p.y;c.path.shift();}else{c.x+=dx/d*v;c.y+=dy/d*v;mv=1;c.face=Math.abs(dx)>Math.abs(dy)?(dx>0?'Right':'Left'):(dy>0?'Down':'Up');}c.mode=mv||frozen?'Move':'Idle';}
  if(!c.path.length&&c.state==='run'){c.state='rescue';c.age=0;O.rescued++;O.stats.rescued.push({id:c.id,t:+O.T.toFixed(1)});O.sound('RescueChime');O.floatText('SURVIVOR RESCUED',c.x,c.y-62);if(astra&&!M.modal()){astra.face=c.x<astra.x?'Left':'Right';}O.ring={x:c.x,y:c.y,age:0};}
  if(!c.path.length&&c.state==='toShelter')c.state='wait';
 }
 if(c.state==='rescue'){c.age+=step;c.mode='Idle';c.face=astra?(astra.x<c.x?'Left':'Right'):'Up';if(c.age>1.4){c.state='toShelter';c.path=[O.shelterSpot(c.id)];c.speed*=.6;}}
 if(c.state==='wait'){c.mode=near(c.x,c.y,70)?'Hit':'Idle';c.look-=step;if(c.look<=0){c.look=2+O.rand()*3;c.face=['Down','Left','Right','Down'][Math.floor(O.rand()*4)];}}
 if(c.state==='boarding'){c.age+=step;c.mode='Idle';c.face='Up';c.alpha=Math.max(0,1-c.age/.5);if(c.age>=.5){c.state='aboard';O.aboard++;O.stats.boarded.push({id:c.id,t:+O.T.toFixed(1)});O.sound('BoardingRegister');const d=O.ship.a.door[0];O.floatText('EVACUATED '+O.aboard+' / '+L.Civilians,d.x,d.y-30,0xbfe8ff);}}
 const n=c.mode==='Move'?6:c.mode==='Hit'?2:4,rate=c.mode==='Move'?.1:c.mode==='Hit'?.16:.38,f=Math.floor(c.anim/rate)%n;
 const t=O.frame(c.type,c.face,c.mode,f);if(c.sprite.texture!==t)c.sprite.texture=t;
 c.sprite.visible=c.state!=='aboard';c.sprite.alpha=c.alpha;c.sprite.position.set(Math.round(c.x),Math.round(c.y));c.sprite.zIndex=100+Math.round(c.y);
}
// ---------------------------------------------------------------- the evacuation vessel
const s=O.ship;
if(s){
 const b=O.box(s.o);s.o.setOpacity(0);
 // 1-3: it keeps trying to launch and failing; 1-4: power rises with the core charge
 if(O.mode==='Rescue'&&O.started&&!run.finished&&!O.attempt&&O.T>=O.attemptAt){O.attemptAt=O.T+38+O.rand()*14;O.attempt={age:0,len:2.6};O.stats.attempts++;O.sound('EngineStartup');}
 if(O.attempt){O.attempt.age+=step;const k=O.attempt.age/O.attempt.len;s.power=.15+.75*Math.min(1,k);s.shake=Math.max(s.shake,k*.9);s.thrust=k>.55?(k-.55)*1.6:0;if(k>=1&&!O.attempt.cinematic)O.failBurst();}
 if(O.mode==='Evacuation'&&O.departAge<0)s.power=.18+.5*Math.min(1,O.T/L.Duration);
 if(O.departAge>=0&&!O.departed){
  const t=(O.departAge+=step);s.rampTarget=0;
  if(t>.8&&!s.spool){s.spool=true;O.sound('EngineStartup');}
  s.power=Math.min(1.25,.68+Math.max(0,t-.8)/3.2*.6);s.shake=Math.min(1.6,.3+t*.25);
  if(t>2.4&&!s.burst1){s.burst1=true;O.sound('ShipInstability');for(const p of s.a.smoke)for(let i=0;i<5;i++)O.puff('smoke',p.x,p.y,p.s*s.a.pxm*1.4,(O.rand()-.5)*30,-20,2.6);for(const p of s.a.spark)O.burst(p.x,p.y,s.a.pxm/40,14);}
  if(t>3.8){if(!s.ignite){s.ignite=true;O.sound('ThrusterIgnite');}s.thrust=Math.min(1.4,(t-3.8)*1.2);}
  if(t>5){if(!s.liftSound){s.liftSound=true;O.sound('ShipLiftoff');}const u=t-5;s.lift=u<1.4?u*u*14:27.4+(u-1.4)*(u-1.4)*210+(u-1.4)*60;s.alpha=Math.max(0,1-Math.max(0,u-2.2)/1.6);}
  if(t>9.2){O.departed=true;O.sound('RescueChime');}
 }
 s.ramp+=(s.rampTarget-s.ramp)*Math.min(1,step*3.2);if(Math.abs(s.rampTarget-s.ramp)<.01)s.ramp=s.rampTarget;
 const fi=Math.round(s.ramp*5),tx=s.ramp<=.02?s.idle:s.frames[fi];if(tx&&s.sprite.texture!==tx)s.sprite.texture=tx;
 s.shake=Math.max(0,s.shake-step*.5*(O.departAge>=0?0:1));const jx=(O.rand()-.5)*s.shake*2.4,jy=(O.rand()-.5)*s.shake*1.6,up=s.lift,sc=1+Math.min(.12,up/900)-Math.max(0,up-300)/2600;
 s.sprite.width=b.w*sc;s.sprite.height=b.h*sc;s.sprite.position.set(b.x-(b.w*sc-b.w)/2+jx,b.y-up-(b.h*sc-b.h)*.64+jy);s.sprite.alpha=s.alpha;s.sprite.zIndex=Math.max(s.o.getZOrder(),...O.decos().filter(o=>o.getVariables().get('Kind').getAsString().startsWith('DecorOutpostPad')).map(o=>o.getZOrder()))+1+(up>0?3000:0);   // above its landing pad
 s.shadow.clear().beginFill(0x000000,.3*Math.max(0,1-up/320)*s.alpha).drawEllipse(b.x+b.w/2,b.y+b.h*.64,b.w*.33,b.h*.09).endFill();s.shadow.zIndex=s.sprite.zIndex-(up>0?3000:0)-.5;
 s.offset={x:s.sprite.x-b.x+(b.w*sc-b.w)/2,y:-up+jy,sc};
}
// ---------------------------------------------------------------- effects
const fireG=O.fire.clear(),g=O.glow.clear(),sm=O.smoke.clear(),top=O.top.clear(),bk=O.back.clear(),age=O.age,wind=8;
// a fire: light on the ground and the walls (additive), then three ragged tongues in red, orange and yellow
const flame=(x,y,h,k,gfx)=>{const fl=.8+.2*Math.sin(age*11+k)+.12*Math.sin(age*27+k*3);
 for(const [r,a] of [[1.7,.035],[1.15,.05],[.7,.07]])g.beginFill(0xff6a1a,a*fl).drawEllipse(x,y-h*.3,h*r,h*r*.8).endFill();   // soft falloff, no hard disc
 g.beginFill(0xff8a2a,.12*fl).drawEllipse(x,y,h*.9,h*.3).endFill();
 for(let j=-1;j<=1;j++){const jx=x+j*h*.32,jh=h*(j?.72:1)*(.85+.15*Math.sin(age*9+k+j*2));
  for(let i=0;i<3;i++){const w=h*(.3-.08*i),hh=jh*(1.1-.28*i)*fl,ox=Math.sin(age*7+k+i+j)*h*.1;
   gfx.beginFill([0xc8301a,0xff7a1e,0xffd45e][i],.92).drawPolygon([jx-w,y,jx-w*.6+ox*.4,y-hh*.42,jx+ox,y-hh,jx+w*.7+ox*.6,y-hh*.5,jx+w,y]).endFill();}}};
for(const e of O.emitters){e.t+=step;const k=e.ph;
 if(e.kind==='fire'){const h=Math.max(12,e.s*1.05);flame(e.x,e.y,h,k,fireG);if(O.rand()<step*8)O.puff('ember',e.x+(O.rand()-.5)*h,e.y-h*.6,e.s/60,(O.rand()-.5)*14,-35-O.rand()*30,1.2+O.rand());if(O.rand()<step*3)O.puff('smoke',e.x+(O.rand()-.5)*h*.6,e.y-h,h*.55,wind,-24,3.6);}
 if(e.kind==='smoke'&&O.rand()<step*3)O.puff('smoke',e.x+(O.rand()-.5)*6,e.y,Math.max(10,e.s*.8),wind+(O.rand()-.5)*6,-18-O.rand()*10,3.6);
 if(e.kind==='column'&&O.rand()<step*1.4)O.puff('smoke',e.x+(O.rand()-.5)*20,e.y,e.s,wind*1.4,-14,7);
 if(e.kind==='steam'&&O.rand()<step*3)O.puff('steam',e.x,e.y,e.s*.35,wind*.5,-26,1.8);
 if(e.kind==='ember'){g.beginFill(0xff5a10,.12+.06*Math.sin(age*3+k)).drawEllipse(e.x,e.y,e.s*.7,e.s*.3).endFill();if(O.rand()<step*3)O.puff('ember',e.x+(O.rand()-.5)*e.s*.8,e.y,e.s/60,(O.rand()-.5)*10,-30,1.4);}
 if(e.kind==='spark'&&e.t>(e.next??=2+O.rand()*4)){e.t=0;e.next=1.5+O.rand()*5;O.burst(e.x,e.y,e.s/40,8);if(O.rand()<.35)O.sound('SparkCrackle');}
 if(e.kind==='light'){const on=Math.sin(age*3.2+k*5)>.1;if(on)g.beginFill(0xff3020,.55).drawCircle(e.x,e.y,2.2).endFill().beginFill(0xff3020,.16).drawCircle(e.x,e.y,8).endFill();}
}
if(s){const a=s.a,o=s.offset||{x:0,y:0,sc:1},P=p=>({x:p.x+o.x+(p.x-(s.sprite.x-o.x))*(o.sc-1)*0,y:p.y+o.y}),al=s.alpha;
 for(const [i,e] of a.engine.entries()){const p=P(e),dead=i===1&&O.departAge<0,fl=dead?(Math.sin(age*17)>.4?.5:.08):1,r=e.s*a.pxm*.32*(.6+s.power*.8)*fl;
  top.beginFill(0x9a5cff,.35*al).drawCircle(p.x,p.y,r*1.8).endFill().beginFill(0xd8b8ff,.6*al).drawCircle(p.x,p.y,r*.7).endFill();
  if(s.power>.8&&O.rand()<step*8)O.puff('trail',p.x-4,p.y,a.pxm/30,-60,(O.rand()-.5)*10,.5);}
 for(const e of a.light){const p=P(e),on=Math.sin(age*(O.departAge>=0?9:4)+e.x)>0;if(on)top.beginFill(0xff3a28,.7*al).drawCircle(p.x,p.y,2.4).endFill().beginFill(0xff3a28,.18*al).drawCircle(p.x,p.y,9).endFill();}
 if(s.thrust>0)for(const e of a.thruster){const p=P(e),h=a.pxm*(.3+s.thrust*1.1)*(.9+.1*Math.sin(age*31+e.x)),w=a.pxm*.28;
  top.beginFill(0xff7a2a,.18*al).drawEllipse(p.x,p.y+h*.4,w*1.6,h*.6).endFill().beginFill(0xffa040,.35*al).drawEllipse(p.x,p.y+h*.3,w*.9,h*.42).endFill().beginFill(0xfff0c8,.55*al).drawEllipse(p.x,p.y+h*.15,w*.45,h*.22).endFill();
  if(O.rand()<step*10*s.thrust)O.puff(s.lift>0?'trail':'smoke',p.x,p.y+h*.6,a.pxm*.3,(O.rand()-.5)*40,s.lift>0?60:10,s.lift>0?.8:2);}
 for(const e of a.smoke)if(O.departAge<0&&O.rand()<step*1.6)O.puff('smoke',P(e).x,P(e).y,e.s*a.pxm*.5,wind,-20,3.2);
 for(const e of a.spark)if(O.rand()<step*(.25+s.shake*.8))O.burst(P(e).x,P(e).y,a.pxm/40,6);
}
if(O.ring){O.ring.age+=step;const k=O.ring.age/.9;if(k>=1)O.ring=null;else g.lineStyle(3,0xffe3a0,.8*(1-k)).drawEllipse(O.ring.x,O.ring.y-4,14+46*k,6+18*k).lineStyle(0);}
if(O.quake>0){O.quake-=step;for(let i=0;i<2;i++){const e=O.emitters[Math.floor(O.rand()*O.emitters.length)];if(e)O.puff('dust',e.x,e.y,8,(O.rand()-.5)*30,-10,1.2);}}
for(const p of O.parts){p.age+=step;p.x+=p.vx*step;p.y+=p.vy*step;const k=p.age/p.life;
 if(p.kind==='smoke'){p.vx*=1-step*.2;const r=p.s*(.55+k*1.8),a=(1-k)*Math.min(1,p.age*3);sm.beginFill(0x6e625e,.3*a).drawCircle(p.x,p.y,r).endFill().beginFill(0x9c908a,.18*a).drawCircle(p.x-r*.25,p.y-r*.3,r*.62).endFill().beginFill(0x2c2422,.16*a).drawCircle(p.x+r*.2,p.y+r*.25,r*.55).endFill();}
 else if(p.kind==='steam'||p.kind==='dust'){const r=p.s*(.5+k*1.5);sm.beginFill(p.kind==='dust'?0x6a5a50:0xbfc4c8,.22*(1-k)).drawCircle(p.x,p.y,r).endFill();}
 else if(p.kind==='ember'){top.beginFill(0xffa040,.9*(1-k)).drawRect(p.x,p.y,1.6+p.s,1.6+p.s).endFill();p.vx+=Math.sin(age*4+p.r*9)*step*10;}
 else if(p.kind==='spark'){p.vy+=160*step;top.lineStyle(1.4,0xffe7a0,1-k).moveTo(p.x,p.y).lineTo(p.x-p.vx*.03,p.y-p.vy*.03).lineStyle(0);}
 else if(p.kind==='trail'){top.beginFill(0xffb060,.5*(1-k)).drawCircle(p.x,p.y,p.s*(1+k*3)).endFill();}
}
O.parts=O.parts.filter(p=>p.age<p.life);
if(O.scars){const gr=O.ground.clear();
 for(const q of O.scars)if(!q.fire){for(let i=0;i<3;i++){const ex=q.x+Math.cos(q.ph+i*2.1)*q.r*.45,ey=q.y+Math.sin(q.ph+i*2.1)*q.r*.22,pu=.45+.35*Math.sin(age*(1.6+i*.4)+q.ph+i);gr.beginFill(0xff5a10,.55*pu).drawRect(Math.round(ex),Math.round(ey),3,2).endFill();g.beginFill(0xff4a10,.1*pu).drawCircle(ex,ey,7).endFill();}}
 else{const h=Math.max(14,q.r*.9),fl=.8+.2*Math.sin(age*5+q.ph);gr.beginFill(0xff6a1a,.12*fl).drawEllipse(q.x,q.y,q.r*1.2,q.r*.55).endFill();flame(q.x,q.y,h,q.ph,gr);
  if(O.rand()<step*2.5)O.puff('ember',q.x+(O.rand()-.5)*h,q.y-h*.7,.6,(O.rand()-.5)*12,-30-O.rand()*25,1.2+O.rand());if(O.rand()<step*1.6)O.puff('smoke',q.x,q.y-h,q.r*.55,wind,-20,3.4);}
 const S=O.ashBounds;for(const a of O.ash){a.y+=a.v*step;a.x+=(wind*.8+Math.sin(age*.9+a.ph)*6)*step;if(a.y>S.bottom){a.y=S.top;a.x=S.left+O.rand()*(S.right-S.left);}if(a.x>S.right)a.x=S.left;
  if(a.ember)top.beginFill(0xff8a3a,.55+.3*Math.sin(age*6+a.ph)).drawRect(a.x,a.y,1.6,1.6).endFill();else sm.beginFill(0xa49a98,.45).drawRect(a.x,a.y,2,2).endFill();}}
for(const c of O.civs)if(c.sprite.visible&&c.alpha>0)bk.beginFill(0x000000,.26*c.alpha).drawEllipse(c.x,c.y-1,12,4.5).endFill();
for(const f of O.float){f.age+=step;f.t.y-=step*16;f.t.alpha=Math.max(0,1-Math.max(0,f.age-1.1)/.6);}
O.float=O.float.filter(f=>{if(f.age<1.8)return true;f.t.destroy();return false;});
// ambient one-shots of the burning outpost (1-3) and the spaceport (1-4)
if(O.started&&!run.finished&&step>0&&O.age>=O.oneShotAt){O.oneShotAt=O.age+6+O.rand()*8;const pool=O.mode==='Rescue'?['DistantExplosion','MetalCollapse','OutpostAlarm','FireFlare']:['DistantExplosion','MetalCollapse','ShipInstability'];O.sound(pool[Math.floor(O.rand()*pool.length)]);}
// ---------------------------------------------------------------- the compact panel
const {W,H,s:us,display}=run.screen(),font=(n,min=8)=>Math.max(n*us,min/display),hud=scene.getObjects('HUDPanel')[0],
 hudBottom=hud?scene.getLayer('UI').convertInverseCoords(hud.getX(),hud.getY()+hud.getHeight(),0,[0,0])[1]:56*us,mw=scene.__towerShopUI?.sidebarX||W;
const show=O.started&&!(run.finished&&M?.released)&&!(M?.modal?.()&&run.finished);O.ui.visible=show||O.mode==='Evacuation'&&!O.started&&!M?.modal?.();
if(O.mode==='Evacuation')for(const o of scene.getObjects('WaveText'))o.hide();
if(O.ui.visible){
 let main,sub='',note='';
 if(O.mode==='Evacuation'){
  const clk=O.T<L.Duration?String(Math.floor(Math.ceil(L.Duration-O.T)/60)).padStart(2,'0')+':'+String(Math.ceil(L.Duration-O.T)%60).padStart(2,'0'):'00:00';
  main=!O.started?'05:00  -  MISSION STARTING':clk+'  -  '+(O.state==='EVACUATION ACTIVE'?'EVACUATION IN PROGRESS':O.state);
  sub='EVACUATED '+O.aboard+' / '+L.Civilians+'     WAITING '+O.civs.filter(c=>c.state==='wait').length+'     SHIP READINESS '+Math.round(Math.min(1,O.T/L.Duration)*100)+'%';
  note=!O.started?'PRESS PLAY TO BEGIN THE EVACUATION':O.halted?'BOARDING HALTED  -  CLEAR THE LANDING ZONE':O.T>=L.Duration&&O.aboard<L.Civilians?'FINAL BOARDING':O.T>=L.Duration&&enemies.length&&O.departAge<0?'CLEAR THE FIELD FOR LIFT-OFF':'';
 }else{main='SURVIVORS RESCUED '+O.rescued+' / '+(L.Schedule||[]).length;sub='';note=O.attempt&&!run.finished?'EVACUATION SHIP: LAUNCH ATTEMPT':'';}
 O.uiMain.text=main;O.uiSub.text=sub;O.uiNote.text=note;O.uiNote.visible=!!note;O.uiSub.visible=!!sub;
 const fit=(t,max,size,min)=>{t.style.fontSize=size;while(t.width>max&&t.style.fontSize>min)t.style.fontSize=Math.max(min,t.style.fontSize-.5);};
 const maxW=Math.min(520*us,mw*.62);fit(O.uiMain,maxW-24*us,font(O.mode==='Evacuation'?17:14,10),font(9,7));fit(O.uiSub,maxW-24*us,font(10.5,8),font(7.5,6));fit(O.uiNote,maxW-24*us,font(10,8),font(7.5,6));
 const w=Math.max(O.uiMain.width,O.uiSub.visible?O.uiSub.width:0,O.uiNote.visible?O.uiNote.width:0)+30*us,h=O.uiMain.height+(O.uiSub.visible?O.uiSub.height+3*us:0)+(O.uiNote.visible?O.uiNote.height+3*us:0)+12*us,cx=mw/2,y=hudBottom+10*us;
 O.uiBg.clear().beginFill(0x000000,.3).drawRoundedRect(cx-w/2+2*us,y+3*us,w,h,7*us).endFill().lineStyle(1.3*us,O.halted||O.state==='MISSION FAILED'?0xd8604a:0xc9a96a,.9).beginFill(0x0b0e22,.9).drawRoundedRect(cx-w/2,y,w,h,7*us).endFill().lineStyle(0);
 let yy=y+6*us+O.uiMain.height/2;O.uiMain.position.set(cx,yy);yy+=O.uiMain.height/2+3*us;
 if(O.uiSub.visible){O.uiSub.position.set(cx,yy+O.uiSub.height/2);yy+=O.uiSub.height+3*us;}
 if(O.uiNote.visible){O.uiNote.position.set(cx,yy+O.uiNote.height/2);O.uiNote.alpha=O.halted?.7+.3*Math.sin(O.age*8):1;}
 O.uiMain.style.fill=O.state==='MISSION FAILED'?0xff9a86:O.state==='FINAL EVACUATION'||O.state==='DEPARTURE SEQUENCE'?0xffd08a:0xf2dca4;
}
