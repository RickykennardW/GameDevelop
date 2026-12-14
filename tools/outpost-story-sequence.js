runtimeScene.getGame().__installOutpostStory=installOutpostStory;
function installOutpostStory(O,M,scene,run,sv,world,tex){
 const game=scene.getGame(),C=game.__campaign,isCity=O.mode==='Rescue',L=O.L;
 const {Warden,Astra}=M.actors,crew=[Warden,Astra],surface=scene.__chapterMap.config.Surface;
 const graphic=new PIXI.Graphics();graphic.zIndex=29600;world.addChild(graphic);
 const sprite=()=>{const s=new PIXI.Sprite(PIXI.Texture.EMPTY);s.anchor.set(.5,.94);world.addChild(s);return s;};
 const command=O.command={sprite:sprite(),face:'Down',mode:'idle',x:0,y:0,path:[]};
 command.sprite.scale.set(O.cfg.CivilianScale);
 const home=crew.map(a=>({x:a.hx,y:a.hy}));
 const kindOf=o=>o.getVariables().get('Kind').getAsString();
 const generatorObject=O.decos().find(o=>kindOf(o)===(isCity?'OutpostGenerator':'OutpostControl'));
 const ramp=O.ship?.a.ramp[0]||O.end, genBox=generatorObject&&O.box(generatorObject);
 // The local power panel sits on the evacuation pad; the distant generator remains part of the original map.
 const generator={x:ramp.x+47,y:ramp.y+18};
 const assembly=O.gather||{x:ramp.x+48,y:ramp.y+112};
 const distance=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y);
 const face=(a,b)=>Math.abs(b.x-a.x)>Math.abs(b.y-a.y)?b.x<a.x?'Left':'Right':b.y<a.y?'Up':'Down';
 const snap=(a,p)=>{a.x=a.tx=p.x;a.y=a.ty=p.y;a.path=[];a.goal=null;a.delay=0;};
 let nav=M.outpostNavigation(),towerKey='';
 const nearest=(p,accept=()=>true)=>{
  let best=null,d=Infinity;
  for(let y=surface.top+18;y<=surface.bottom-18;y+=16)for(let x=surface.left+18;x<=surface.right-18;x+=16){
   const q={x,y},n=distance(q,p);
   if(n<d&&nav.safe(x,y)&&accept(q)){best=q;d=n;}
  }
  return best;
 };
 const route=(a,destination)=>{
  a.goal=destination;a.path=nav.route(a,destination);
  a.reachable=distance(a.path.at(-1)||a,destination)<1;
 };
 const walk=(a,dt,speed)=>{
  if((a.delay||0)>0){a.delay-=dt;return false;}
  const p=a.path?.[0];if(!p)return false;
  a.tx=p.x;a.ty=p.y;a.face=face(a,p);
  const d=distance(a,p),ratio=d?Math.min(1,dt*speed/d):1;
  a.x+=(p.x-a.x)*ratio;a.y+=(p.y-a.y)*ratio;
  if(ratio===1)a.path.shift();
  return true;
 };
 const commandHome=nearest(generator)||home[0];
 snap(command,commandHome);
 const guardHomes=isCity?home.map(p=>nearest(p)||p):[
  nearest({x:O.end.x-65,y:O.end.y-12})||home[0],
  nearest({x:O.end.x-100,y:O.end.y+24})||home[1]
 ];
 const meeting=nearest({x:guardHomes[0].x+40,y:guardHomes[0].y-34})||commandHome;
 const endingGuard=guardHomes.map((p,i)=>nearest({x:commandHome.x-56+i*44,y:commandHome.y+37})||p);
 const shelterCount=isCity?L.Houses.reduce((count,h)=>count+h.Types.length,0):L.Civilians;
 const shelter=Array.from({length:shelterCount},(_,i)=>nearest({x:assembly.x+(i%4-1.5)*28,y:assembly.y+Math.floor(i/4)*23})||guardHomes[1]);
 O.plan={phase:'intro',age:0,ready:false,shots:[],fleet:[],houses:[],departures:[]};
 const P=O.plan;
 const setPhase=name=>{P.phase=name;P.age=0;P.shots.push(name);};
 const cin=name=>{M.phase='outpostAction';M.d.root.visible=false;setPhase(name);};
 const align=(actors,positions)=>actors.forEach((a,i)=>snap(a,positions[i]));
 const cueKeys=new Set(['OutpostAlarm','EmberCommand','EmberAstra','EmberWarden','EmberJack','EngineStartup','RampMotor','ThrusterIgnite','ShipLiftoff','DistantExplosion','MetalCollapse','EngineFail','Tremor','FireFlare','SignalCorruption','JackLowGrowl','JackThreatGrowl','JackAngryRoar','JackFireballCast','JackStep','RiftCharge','RiftOpen','RiftHum','RiftPass','RiftClose','FireGather','FireThrow','FireImpact','GroundRumble']);
 const quiet=()=>{
  const audio=scene.__audio;
  for(const v of audio?.voices||[])if(cueKeys.has(v.key)){v.sound?.stop();v.end=audio.now;}
 };
 const playVoice=(line,isRadio=false)=>{
  if(!line)return;
  // Jack never speaks: a line of his carries one nonverbal cue (Voice), played once when the line appears.
  const key=line.Voice||'Ember'+line.Speaker;
  if(line.Voice||cueKeys.has(key)&&line.Speaker!=='Jack')O.sound(key);
  if(isRadio&&line.Speaker==='Command')command.radio=.7;
 };
 const dispatch=event=>{if(!P.events.has(event)){P.events.add(event);O.say(c=>c.Event===event);}};
 P.events=new Set();
 const oldLine=M.onLine,oldComm=M.onComm,oldModal=M.modal,oldRelease=M.release,oldDispose=M.dispose;
 M.onLine=line=>{oldLine(line);playVoice(line);};
 M.onComm=line=>{oldComm?.(line);playVoice(line,true);};
 M.modal=()=>oldModal()||M.phase==='outpostAction';
 O.ready=()=>P.ready&&!M.modal();
 O.beat=beat=>{
  if(beat==='city'){O.sound('OutpostAlarm');O.sound('DistantExplosion');}
  if(beat==='orders')command.orders=.9;
  if(beat==='generator'){command.inspect=.8;O.sound('EngineStartup');}
 };
 const enable=(skipped=false)=>{
  if(skipped)align(crew,guardHomes);
  if(skipped)snap(command,commandHome);
  for(const a of crew){a.caveAlpha=1;a.path=[];}
  for(const civilian of P.preview||[])civilian.sprite.visible=false;
  quiet();M.phase='';M.d.root.visible=false;M.shieldOn=true;O.sound('ShieldActivate');
  P.ready=true;setPhase('play');M.caveCamera=null;scene.__cameraFocus=null;
  if(!isCity)run.pendingWave=true;
 };
 const lineGroup=(phase,lines,name)=>{setPhase(name);M.say(phase,lines);};

 if(isCity){
  const arrivals=[nearest({x:275,y:875}),nearest({x:215,y:906})];
  align(crew,arrivals.map((p,i)=>p||guardHomes[i]));
  for(const a of crew)a.face='Right';
  let id=0;
  P.houses=L.Houses.map((h,i)=>{
   const door=O.doors[h.Kind],point=nearest(door,q=>distance(q,door)<135)||nearest(door);
   return {id:h.Kind,door,point,used:false,types:h.Types.map(type=>({type,id:id++})),pace:i/Math.max(1,L.Houses.length-1)};
  });
  P.house=0;
  P.preview=Array.from({length:4},(_,i)=>{
   const actor=sprite();actor.scale.set(O.cfg.CivilianScale*.85);actor.visible=false;
   const start=nearest({x:250+i*83,y:744-i*50})||guardHomes[0];
   const end=nearest({x:assembly.x-96+i*48,y:assembly.y+42+(i%2)*38})||shelter[i+4];
   const civilian={...start,sprite:actor,type:O.cfg.Civilians.Order[i],face:'Right',delay:i*.62,
    speed:[122,111,102,117][i],arrived:0};
   route(civilian,end);
   return civilian;
  });
  lineGroup('intro',M.def.Lines.slice(0,2),'cityArrival');
 }else{
  const box=O.ship.a.box;
  align(crew,guardHomes);
  for(const [i,a] of crew.entries()){a.hx=guardHomes[i].x;a.hy=guardHomes[i].y;}
  M.hub.cx=(guardHomes[0].x+guardHomes[1].x)/2;M.hub.cy=guardHomes[0].y-40;
  for(const c of O.civs)snap(c,nearest(c)||guardHomes[0]);
  const lands=[{x:1300,y:147},{x:1450,y:203},{x:1650,y:150},{x:1420,y:340},{x:box.x+box.w/2,y:box.y+box.h*.64}];
  P.fleet=lands.map((pad,i)=>{
   const vessel=i===4?O.ship.sprite:sprite();vessel.anchor.set(.5,.64);
   return {id:i+1,at:L.Departures[i],pad,gate:nearest({x:pad.x,y:pad.y+49})||commandHome,
    width:i===4?box.w:225,angle:(i%2?-1:1)*.035,sprite:vessel,passengers:O.civs.filter((_,n)=>n%5===i),lift:0,departed:false};
  });
  const personalPad={x:surface.right-82,y:O.end.y-17};
  const boarding=nearest({x:personalPad.x-32,y:personalPad.y+32})||guardHomes[0];
  P.personal={sprite:sprite(),pad:personalPad,boarding,x:personalPad.x,y:personalPad.y,onboard:false};P.personal.sprite.anchor.set(.5,.64);P.personal.sprite.tint=0x8feaff;
  P.gate={x:(surface.left+surface.right)/2,y:(surface.top+surface.bottom)/2+70};P.portal=null;P.jack=null;   // the vertical portal and Jack appear only in the ending
  lineGroup('intro',M.def.Lines,'departureIntro');
 }

 const gatherFrom=house=>{
  if(house.used)return;
  house.used=true;
  for(const {type,id} of house.types){
   const c=O.civ(type,house.point.x,house.point.y,{id,state:'emerge',delay:(id%4)*.29,origin:house.id,age:0,alpha:0});
   route(c,shelter[id]);
  }
  if(P.house===0)dispatch('first');
  if(P.house===P.houses.length-1)dispatch('last');
 };
 const allGathered=()=>P.houses.every(h=>h.used)&&O.civs.every(c=>c.state==='wait');
 const citySkipFinal=()=>{
  for(const house of P.houses)gatherFrom(house);
  for(const c of O.civs){snap(c,shelter[c.id]);c.state='wait';c.alpha=1;}
  O.rescued=O.civs.length;P.prepared=true;snap(command,commandHome);align(crew,endingGuard);
 };
 const clearJack=()=>{P.portal?.destroy();P.portal=null;P.jack?.destroy();P.jack=null;};
 const finish=()=>{
  if(M.released)return;
  clearJack();quiet();P.ready=false;M.comms.length=0;M.comm=null;graphic.clear();M.caveCamera=null;
  for(const a of crew){a.path=[];a.delay=0;}
  command.sprite.visible=false;
  if(C.complete(run)){
   M.unlock();
   const flag=isCity?'EmberfallGeneratorPrepared':'EmberfallPersonalShipStranded';
   if(!C.save[flag]){C.save[flag]=true;C.persist();}
  }
  oldRelease();
 };
 // All final positions are applied before showing the result, including the Skip path.
 O.skip=()=>{
  M.stats.skipped=true;
  if(!run.finished){enable(true);return;}
  if(isCity)citySkipFinal();
  else{
   P.personal.onboard=true;P.personal.x=surface.right+P.personal.sprite.width;
   P.personal.knocked=true;P.personal.sprite.visible=false;clearJack();P.closed=true;
   for(const a of crew){snap(a,P.personal);a.caveAlpha=0;a.sprite.visible=false;}
  }
  finish();
 };
 M.startOutpost=()=>{
  M.stats.cinematic=true;P.ready=false;
  if(isCity)cin('finishGather');
  else lineGroup('cinematic',M.def.Cinematic.slice(0,2),'everyoneSafe');
 };
 M.next=()=>{
  switch(P.phase){
   case 'cityArrival':
    crew.forEach((a,i)=>{route(a,guardHomes[i]);a.delay=i*.4;});
    cin('cityWalk');break;
   case 'cityBriefing':case 'departureIntro':enable();break;
   case 'cityFinal':P.prepared=true;cin('fade');break;
   case 'everyoneSafe':
    crew.forEach((a,i)=>{boardRoute(a,P.personal.boarding);a.delay=i*.38;});P.privateBoardFrom=null;
    cin('boardPrivate');break;
   case 'privateDialogue':cin('liftoff');O.sound('EngineStartup');break;
   case 'jackDialogue':lineGroup('cinematic',M.def.Cinematic.slice(5),'shipReaction');break;
   case 'shipReaction':cin('fireball');P.jack.play('Cast',true);O.sound('JackFireballCast');O.sound('FireGather');break;
  }
 };
 M.dispose=()=>{
  clearJack();graphic.destroy();command.sprite.destroy();
  for(const a of [...(P.preview||[]).map(c=>c.sprite),P.personal?.sprite,P.fireball,...P.fleet.slice(0,4).map(v=>v.sprite)])a?.destroy();
  O.dispose();oldDispose();
 };

 const refreshNav=()=>{
  const key=scene.__freePlacement.towers().map(t=>[t.getUniqueId(),t.getX(),t.getY()].join(':')).join(',');
  if(key===towerKey)return;
  towerKey=key;nav=M.outpostNavigation();
  for(const a of [command,...crew,...O.civs])if(a.goal&&!['aboard','wait'].includes(a.state))route(a,a.goal);
 };
 const advanceGather=(dt,wave)=>{
  const current=P.houses[P.house];
  if(current&&!P.returning){
   if(!P.inspecting&&command.goal!==current.point){
    route(command,current.point);
    if(!command.reachable){
     const alternative=nearest(current.door,q=>distance(q,current.door)<145&&distance(nav.route(command,q).at(-1)||command,q)<1);
     if(alternative){current.point=alternative;route(command,alternative);}
    }
   }
   if(command.path.length){command.mode='walk';walk(command,dt,145);}
   else if(command.reachable&&distance(command,current.point)<1){
    const threshold=Math.max(1,Math.ceil(current.pace*run.level.Waves.length*.75));
    if(run.finished||wave>=threshold){
     if(!P.inspecting){P.inspecting=true;P.inspectionAge=0;if(P.house===1)dispatch('middle');}
     command.mode='inspect';command.face=face(command,current.door);P.inspectionAge+=dt;
     if(P.inspectionAge>=1.25){gatherFrom(current);P.house++;P.inspecting=false;}
    }
   }
  }
  for(const c of O.civs){
   if(c.state==='emerge'){
    c.delay-=dt;if(c.delay<=0){c.age+=dt;c.alpha=Math.min(1,c.age/.45);if(c.age>=.45)c.state='run';}
   }
   if(c.state==='run'){
    c.mode=walk(c,dt,c.speed*1.3)?'Move':'Idle';
    if(!c.path.length&&c.reachable){c.state='wait';c.mode='Idle';O.rescued++;O.stats.rescued.push({id:c.id,t:O.T});}
   }
  }
  if(run.finished&&allGathered()&&!P.returning){
   P.returning=true;route(command,commandHome);
   crew.forEach((a,i)=>route(a,endingGuard[i]));
  }
  if(P.returning&&P.phase==='finishGather'){
   if(walk(command,dt,151))command.mode='walk';
   crew.forEach(a=>walk(a,dt,157));
   if(distance(command,commandHome)<1&&crew.every((a,i)=>distance(a,endingGuard[i])<1))lineGroup('cinematic',M.def.Cinematic,'cityFinal');
  }
 };
 const announce=time=>O.say(c=>c.At===time);
 const boardRoute=(a,destination)=>{
  route(a,destination);
  if(a.reachable)return;
  const alternative=nearest(destination,q=>distance(q,destination)<80&&distance(nav.route(a,q).at(-1)||a,q)<1);
  if(alternative)route(a,alternative);
 };
 const launch=v=>{
  if(v.departed)return;
  v.departed=true;v.flight=0;P.departures.push({id:v.id,at:v.at,elapsed:O.T});O.sound('ShipLiftoff');
  if(v.id!==5)announce(v.at);
 };
 const advanceFleet=(real,step)=>{
  for(const v of P.fleet){
   if(!v.departed&&O.started&&O.T>=v.at-30){
    for(const [i,c] of v.passengers.entries()){
     if(c.state==='wait'&&O.T>=v.at-30+i*1.4){c.state='toRamp';boardRoute(c,v.gate);}
     if(c.state==='toRamp'){
      c.mode=walk(c,step,115)?'Move':'Idle';
      if(!c.path.length&&!c.reachable&&O.T>=v.at-1){
       // Only a fully enclosed pad uses this fallback. The occupant remains
       // at the last clear tile while the boarding transition occludes it.
       P.boardingRecovery=(P.boardingRecovery||0)+1;c.reachable=true;
      }
      if(!c.path.length&&c.reachable){c.state='boarding';c.age=0;O.sound('BoardingStep');}
     }
     if(c.state==='boarding'){
      c.age+=step;c.alpha=Math.max(0,1-c.age/.9);
      if(c.age>=.9){c.state='aboard';O.aboard++;O.stats.boarded.push({id:c.id,t:O.T});}
     }
    }
    const full=v.passengers.every(c=>c.state==='aboard');
    if(O.T+1e-6>=v.at&&full){
     if(v.id===5){
      if(!P.finalCall){P.finalCall=true;announce(300);boardRoute(command,v.gate);}
      if(!P.commandAboard){
       command.mode='run';walk(command,real,205);
       if(!command.path.length){
        command.mode='board';P.commandBoard=(P.commandBoard||0)+real;
        if(!P.commandBoardFrom)P.commandBoardFrom={x:command.x,y:command.y};
        const q=Math.min(1,P.commandBoard/.8),from=P.commandBoardFrom;
        if(command.reachable){command.x=from.x+(v.pad.x-from.x)*q;command.y=from.y+(v.pad.y-from.y)*q;}
        else if(q>=1){P.boardingRecovery=(P.boardingRecovery||0)+1;snap(command,v.pad);}
        command.sprite.alpha=1-q*.7;
        if(q>=1){P.commandAboard=true;command.sprite.visible=false;}
       }
      }
      if(P.commandAboard)launch(v);
     }else launch(v);
    }
   }
   if(v.departed)v.flight+=step;
   const charging=O.started?Math.max(.08,Math.min(1,(O.T-v.at+18)/18)):.14;
   const lift=v.departed?(v.flight*v.flight*142+v.flight*34):0;
   const art=v.passengers.some(c=>['toRamp','boarding'].includes(c.state))?O.ship.frames[5]:O.ship.idle;
   if(art?.valid)v.sprite.texture=art;
   if(v.sprite.texture.valid){v.sprite.width=v.width;v.sprite.height=v.width*v.sprite.texture.height/v.sprite.texture.width;}
   v.sprite.rotation=v.angle;v.sprite.position.set(v.pad.x+lift*.25,v.pad.y-lift);
   const padDepth=v.id===5?(O.ship.pad?.getZOrder()||0):0;
   v.sprite.zIndex=Math.max(100+Math.round(v.pad.y),padDepth)+1+(v.departed?3000:0);
   v.sprite.visible=lift<480;
   if(v.sprite.visible){
    const px=v.sprite.x-33,py=v.sprite.y+19,glow=charging*(.44+.18*Math.sin(P.clock*7+v.id));
    graphic.beginFill(0xaf80ff,glow).drawEllipse(px,py,(v.departed?24:7)*charging,5).endFill();
    if(v.departed)for(let i=1;i<=5;i++){
     graphic.beginFill(i<3?0xd3a8ff:0x7562b9,glow*(1-i*.14))
      .drawEllipse(px-i*2,py+i*8,9+i*2,4+i).endFill();
    }
   }
  }
  if(P.fleet.every(v=>v.departed&&!v.sprite.visible)){O.departed=true;O.setState('MISSION COMPLETED');}
 };
 const animateCommand=()=>{
  if(!command.sprite.visible)return;
  const talk=M.d.root.visible&&M.d.line?.Speaker==='Command';
  const mode=command.mode==='board'?'board':talk?P.phase==='departureIntro'?'radio':'talk':command.orders>0?'orders':command.inspect>0?'inspect':command.radio>0?'radio':command.mode;
  const group=['idle','walk','run','talk','radio','inspect','orders','board'].indexOf(mode);
  const base=tex('assets/prologue/characters/command_sheet.png',true),row=['Down','Left','Right','Up'].indexOf(command.face);
  const key=(group*4+Math.floor(P.clock*(mode==='run'?15:mode==='walk'?9:8))%4)+row*32;
  P.frames ||= new Map();
  if(base.valid&&!P.frames.has(key))P.frames.set(key,new PIXI.Texture(base.baseTexture,new PIXI.Rectangle((key%32)*64,row*80,64,80)));
  if(P.frames.has(key))command.sprite.texture=P.frames.get(key);
  command.sprite.position.set(command.x,command.y);command.sprite.zIndex=100+Math.round(command.y);
 };

 const progress=(age,a,b)=>Math.max(0,Math.min(1,(age-a)/(b-a)));
 const finishPrivateBoarding=()=>{
  for(const a of crew){a.caveAlpha=0;a.sprite.visible=false;}
  P.personal.onboard=true;O.sound('RampMotor');
  lineGroup('cinematic',M.def.Cinematic.slice(2,4),'privateDialogue');
 };
 // q 0 = still inside the void, 1 = clear of the disc; way -1 walks back in (the portal cuts him, tools/rift-portal-runtime.js)
 const cross=(q,way)=>{const p=P.jack;p.portal=P.portal;p.x=P.gate.x-88+176*q;p.y=P.gate.y-6+4*q;p.depth=Math.max(0,Math.min(1,q*2.6));p.dir=way>0?'Right':'Left';p.play('Move');};
 const finale4=dt=>{
  const t=P.age,privateShip=P.personal,j=P.jack;
  if(P.phase==='boardPrivate'){
   const walking=crew.map(a=>walk(a,dt,154));
   if(!walking.some(Boolean)&&crew.every(a=>a.reachable&&!a.path.length)){
    P.privateBoard=(P.privateBoard||0)+dt;
    P.privateBoardFrom||=crew.map(a=>({x:a.x,y:a.y}));
    for(const [i,a] of crew.entries()){
     const q=progress(P.privateBoard,i*.24,i*.24+.5),from=P.privateBoardFrom[i];
     a.tx=privateShip.x;a.ty=privateShip.y+6;
     a.x=from.x+(a.tx-from.x)*q;a.y=from.y+(a.ty-from.y)*q;
     a.caveAlpha=1-q;
    }
    if(P.privateBoard<.75)return;
    finishPrivateBoarding();
   }else if(t>32||!walking.some(Boolean)&&crew.every(a=>!a.path.length)){
    P.privateBoardRecovery=true;cin('boardRecovery');
   }
  }else if(P.phase==='boardRecovery'){
   if(t>=.65){align(crew,[privateShip.pad,privateShip.pad]);finishPrivateBoarding();}
  }else if(P.phase==='liftoff'){
   privateShip.y=privateShip.pad.y-49*progress(t,0,1.8);
   if(t>=1.8){cin('rift');O.sound('GroundRumble');O.sound('RiftCharge');}
  }else if(P.phase==='rift'){
   // the portal opens, he steps through it with one foot first, stands, raises his head and ignites
   if(!P.portal&&t>=.7){P.portal=scene.__rift.open({x:P.gate.x,y:P.gate.y,side:1,z:29560});P.portal.story=true;}
   if(t>=2.1&&!j)P.jack=scene.__jack.puppet({x:P.gate.x,y:P.gate.y,dir:'Right',z:29570});
   if(P.jack){
    const q=progress(t,2.1,4);
    if(q<1)cross(q,1);
    else if(!P.rose){P.rose=true;P.jack.portal=null;P.jack.x=P.gate.x+88;P.jack.y=P.gate.y-2;P.jack.play('Entrance',true);O.sound('JackLowGrowl');}
    if(!P.stepped&&q>.35){P.stepped=true;O.sound('RiftPass');O.sound('JackStep');}
    P.jack.heat=q<1?.2:.8;
    if(t>=4.1+scene.__jack.config.Animations.Entrance.Duration)lineGroup('cinematic',M.def.Cinematic.slice(4,5),'jackDialogue');
   }
  }else if(P.phase==='jackDialogue'||P.phase==='shipReaction'){
   if(j)j.heat=.35;
  }else if(P.phase==='fireball'){
   // Cast (1.9 s): the hand comes up, fire gathers in the palm, he throws at 1.25 s, then the hand drops again
   const R=scene.__rift,source=scene.__jack.palm(j),charge=progress(t,.15,1.15),flight=progress(t,1.25,2.25),hit=progress(t,2.25,4.1);
   if(!P.fireball){P.fireball=sprite();P.fireball.anchor.set(.5);P.fireball.zIndex=29590;P.fireball.scale.set(1.35);}
   const ball=P.fireball;j.heat=t<1.3?charge:Math.max(.2,1-(t-1.3));
   if(t>=1.25&&!P.fireLaunched){P.fireLaunched=true;P.fireFrom={...source};O.sound('FireThrow');}
   if(t<1.25){const f=R.fireball('Grow',charge*.999);ball.visible=t>.15&&!!f;if(f)ball.texture=f;ball.rotation=0;ball.position.set(source.x,source.y);}
   else if(t<2.25){
    const from=P.fireFrom,k=flight*flight*.35+flight*.65,x=from.x+(privateShip.x-from.x)*k,y=from.y+(privateShip.y-from.y)*k-Math.sin(flight*Math.PI)*26,f=R.fireball('Fly',t*2.2);
    if(f)ball.texture=f;ball.visible=true;ball.scale.set(1.35*1.25);ball.rotation=Math.atan2(privateShip.y-from.y,privateShip.x-from.x);ball.position.set(x,y);
    for(let i=1;i<16;i++){const b=Math.max(0,k-i*.018),s=Math.sin(i*2.4+t*20)*(3+i);graphic.beginFill([0xffb240,0xff621c,0xba1e1a][Math.min(2,Math.floor(i/5))],.9-i*.05).drawRect(Math.round((from.x+(privateShip.x-from.x)*b)/2.7)*2.7,Math.round((from.y+(privateShip.y-from.y)*b-Math.sin(b*Math.PI)*26+s)/2.7)*2.7,5.4,2.7).endFill();}
   }else{
    if(!privateShip.knocked){privateShip.knocked=true;privateShip.impact={x:privateShip.x,y:privateShip.y};O.sound('FireImpact');O.sound('EngineFail');}
    const impact=privateShip.impact,q=progress(t,2.25,2.85),f=R.fireball('Burst',Math.min(.999,q));
    ball.visible=q<1&&!!f;if(f)ball.texture=f;ball.rotation=0;ball.scale.set(1.35*2.1);ball.position.set(impact.x,impact.y);
    // knocked back hard, then tumbling off the right side of the map, trailing pixel smoke and fire
    const push=1-Math.pow(1-hit,1.7);
    privateShip.x=impact.x+(surface.right+220-impact.x)*push;privateShip.y=impact.y-Math.sin(Math.min(1,hit*2.2)*Math.PI)*16+hit*hit*92;privateShip.sprite.rotation=hit*3.8;
    P.trail=P.trail||[];if(hit<1)for(let i=0;i<2;i++)P.trail.push({x:privateShip.x-20+Math.sin(t*50+i)*14,y:privateShip.y+Math.cos(t*41+i)*12,age:0,hot:i===0});
    if(hit>=1)cin('jackReturns');
   }
  }else if(P.phase==='jackReturns'){
   // the hand is down again; he turns, walks into the disc, and it closes only after he is completely inside
   const q=progress(t,.6,2.5);j.heat=.2;
   if(t<.6)j.play('Idle');else if(q<1)cross(1-q,-1);
   else if(!P.collapse){P.collapse=true;j.visible=false;j.portal=null;P.portal.close();}
   if(!P.returnStep&&q>.4){P.returnStep=true;O.sound('RiftPass');}
   if(P.collapse&&P.portal.done){P.closed=true;clearJack();cin('fade');}
  }
  if(P.trail){P.trail=P.trail.filter(s=>{s.age+=dt;const k=s.age/(s.hot?.5:1.1);if(k>=1)return false;const n=(s.hot?2:3+Math.floor(k*4))*2.7;graphic.beginFill(s.hot?(k<.4?0xffb240:0xff621c):0x4a424c,(s.hot?.95:.6)*(1-k)).drawRect(Math.round(s.x/2.7)*2.7,Math.round((s.y-s.age*24)/2.7)*2.7,n,n).endFill();return true;});}
  const shipArt=privateShip.onboard||P.phase!=='boardPrivate'?O.ship.idle:O.ship.frames[5];
  if(shipArt?.valid){privateShip.sprite.texture=shipArt;privateShip.sprite.width=165;privateShip.sprite.height=165*shipArt.height/shipArt.width;}
  privateShip.sprite.position.set(privateShip.x,privateShip.y);privateShip.sprite.zIndex=29580;
  privateShip.sprite.visible=privateShip.x<=surface.right+80;
  if(privateShip.onboard&&privateShip.sprite.visible)graphic.beginFill(0x81ddff,.62).drawEllipse(privateShip.x-32,privateShip.y+11,12,5).endFill();
  if(P.portal&&!P.portal.done)P.portal.tick(dt);
  if(P.jack&&!P.jack.dead){P.jack.tick(dt);P.jack.draw();}
 };
 const camera=dt=>{
  if(M.released)return;
  if(!M.modal()){
   const departing=P.fleet[4];
   if(!isCity&&departing?.departed&&departing.sprite.visible){
    M.followOutpost(dt,[{x:departing.sprite.x,y:Math.max(surface.top+65,departing.sprite.y)}]);
   }else if(departing?.departed){M.caveCamera=null;scene.__cameraFocus=null;}
   return;
  }
  let actors=isCity?crew:[command,generator];
  if(['cityFinal','finishGather','commandApproach'].includes(P.phase))actors=[command,...crew];
  if(['everyoneSafe','boardPrivate','boardRecovery','privateDialogue','liftoff','shipReaction'].includes(P.phase))actors=[P.personal,...(P.personal.onboard?[]:crew)];
  if(['rift','jackDialogue','jackReturns'].includes(P.phase))actors=[{x:P.gate.x,y:P.gate.y-55},...(P.jack?.visible?[P.jack]:[])];
  if(P.phase==='fireball')actors=P.personal.knocked?[{x:Math.min(surface.right-32,P.personal.x),y:P.personal.y}]:[P.jack||P.gate,P.personal];
  M.cameraReach=['rift','jackDialogue','shipReaction','fireball','jackReturns'].includes(P.phase)?1.9:0;   // Jack's scene may come closer
  if(P.phase==='fade'&&!isCity){M.caveCamera=null;scene.__cameraFocus=null;return;}
  M.followOutpost(dt,actors);
 };

 O.revisionTick=(real,step,defeat)=>{
  if(M.released)return;
  graphic.clear();P.clock=(P.clock||0)+real;P.age+=real;
  command.mode='idle';command.radio=Math.max(0,(command.radio||0)-real);command.orders=Math.max(0,(command.orders||0)-real);command.inspect=Math.max(0,(command.inspect||0)-real);
  if(defeat){quiet();return;}
  refreshNav();
  if(isCity){
   const opening=['cityArrival','cityWalk','commandApproach','cityBriefing'].includes(P.phase);
   for(const [i,c] of P.preview.entries()){
    const s=c.sprite;s.visible=opening&&c.delay<=0&&c.arrived<.45;if(!opening)continue;
    const ahead=c.path[0];
    const yieldToCivilian=ahead&&P.preview.some(other=>other!==c&&other.sprite.visible&&distance(c,other)<38&&distance(ahead,other)<distance(ahead,c));
    const moving=!yieldToCivilian&&walk(c,real,c.speed);
    if(!ahead)c.arrived+=real;
    const t=O.frame(c.type,c.face,moving?'Move':'Idle',Math.floor(P.clock*(moving?12:4)+i));
    if(t.valid)s.texture=t;s.position.set(Math.round(c.x),Math.round(c.y));
    s.zIndex=100+s.y;s.alpha=Math.max(0,1-c.arrived/.45);
   }
   if(P.phase==='cityWalk'){
    crew.forEach(a=>walk(a,real,167));
    if(crew.every((a,i)=>distance(a,guardHomes[i])<1)){
     route(command,meeting);cin('commandApproach');
    }
   }
   if(P.phase==='commandApproach'){
    if(walk(command,real,145))command.mode='walk';
    if(distance(command,meeting)<1)lineGroup('intro',M.def.Lines.slice(2),'cityBriefing');
   }
   if(P.ready||P.phase==='finishGather'){
    advanceGather(run.finished?real:step,sv.get('Wave').getAsNumber());
    // A player can enclose a doorway with towers. Once combat is over, complete
    // that exceptional rescue under a fade instead of hanging the victory sequence.
    if(P.phase==='finishGather'&&P.age>45){
     P.recoveredRoute=true;cin('gatherRecovery');
    }
   }
   if(P.phase==='gatherRecovery'&&P.age>=.65){
    citySkipFinal();lineGroup('cinematic',M.def.Cinematic,'cityFinal');
   }
  }else{
   advanceFleet(real,step);
   finale4(real);
  }
  if(!isCity||P.prepared||command.inspect>0){
   const power=isCity?(P.prepared?.35:.16):Math.min(1,.18+O.T/300);
   const y=generator.y-11;
   graphic.lineStyle(2,0xaa8b61,.85).beginFill(0x25263b,.95).drawRoundedRect(generator.x-13,y-13,26,21,3).endFill();
   graphic.lineStyle(0).beginFill(0xb986ff,power).drawRect(generator.x-8,y-9,16,7).endFill();
   if(genBox&&!isCity)for(const ship of P.fleet.filter(v=>!v.departed)){
    graphic.lineStyle(2,0xb78aff,.2*power).moveTo(genBox.x+genBox.w/2,genBox.y+genBox.h*.64).lineTo(ship.pad.x,ship.pad.y).lineStyle(0);
   }
  }
  animateCommand();camera(real);
  if(P.phase==='fade'&&P.age>1.35)finish();
 };
}

