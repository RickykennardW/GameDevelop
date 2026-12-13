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
 const guardHomes=home.map(p=>nearest(p)||p);
 const meeting=nearest({x:guardHomes[0].x+40,y:guardHomes[0].y-34})||commandHome;
 const endingGuard=guardHomes.map((p,i)=>nearest({x:commandHome.x-56+i*44,y:commandHome.y+37})||p);
 const shelterCount=isCity?L.Houses.reduce((count,h)=>count+h.Types.length,0):L.Civilians;
 const shelter=Array.from({length:shelterCount},(_,i)=>nearest({x:assembly.x+(i%4-1.5)*28,y:assembly.y+Math.floor(i/4)*23})||guardHomes[1]);
 O.plan={phase:'intro',age:0,ready:false,shots:[],fleet:[],houses:[],departures:[]};
 const P=O.plan;
 const setPhase=name=>{P.phase=name;P.age=0;P.shots.push(name);};
 const cin=name=>{M.phase='outpostAction';M.d.root.visible=false;setPhase(name);};
 const align=(actors,positions)=>actors.forEach((a,i)=>snap(a,positions[i]));
 const cueKeys=new Set(['OutpostAlarm','EmberCommand','EmberAstra','EmberWarden','EmberJack','EngineStartup','RampMotor','ThrusterIgnite','ShipLiftoff','DistantExplosion','MetalCollapse','EngineFail','Tremor','FireFlare','SignalCorruption','JackPortal','JackCharge']);
 const quiet=()=>{
  const audio=scene.__audio;
  for(const v of audio?.voices||[])if(cueKeys.has(v.key)){v.sound?.stop();v.end=audio.now;}
 };
 const playVoice=(line,isRadio=false)=>{
  if(!line)return;
  const key='Ember'+line.Speaker;
  if(cueKeys.has(key))O.sound(key);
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
  P.raiders=Array.from({length:4},(_,i)=>({sprite:sprite(),hound:i%2===1,index:i}));
  P.preview=Array.from({length:4},(_,i)=>{
   const actor=sprite();actor.scale.set(O.cfg.CivilianScale*.85);
   const start=nearest({x:240+i*71,y:720-i*54}),end=nearest({x:540+i*31,y:680-i*38});
   const path=[start,...nav.route(start,end)],segments=[];
   let length=0;
   for(const [j,from] of path.slice(0,-1).entries()){
    const to=path[j+1],span=distance(from,to);
    if(span){segments.push({from,to,start:length,end:length+span});length+=span;}
   }
   return {sprite:actor,segments,length};
  });
  lineGroup('intro',M.def.Lines.slice(0,2),'cityArrival');
 }else{
  const box=O.ship.a.box;
  for(const c of O.civs)snap(c,nearest(c)||guardHomes[0]);
  const lands=[{x:1300,y:147},{x:1450,y:203},{x:1650,y:150},{x:1420,y:340},{x:box.x+box.w/2,y:box.y+box.h*.64}];
  P.fleet=lands.map((pad,i)=>{
   const vessel=i===4?O.ship.sprite:sprite();vessel.anchor.set(.5,.64);
   return {id:i+1,at:L.Departures[i],pad,gate:nearest({x:pad.x,y:pad.y+49})||commandHome,
    width:i===4?box.w:225,angle:(i%2?-1:1)*.035,sprite:vessel,passengers:O.civs.filter((_,n)=>n%5===i),lift:0,departed:false};
  });
  const personalPad=nearest({x:surface.right-167,y:O.end.y+120})||guardHomes[0];
  P.personal={sprite:sprite(),pad:personalPad,x:personalPad.x,y:personalPad.y,onboard:false};P.personal.sprite.anchor.set(.5,.64);P.personal.sprite.tint=0x8feaff;
  P.portal={x:(surface.left+surface.right)/2,y:(surface.top+surface.bottom)/2};
  P.jack={sprite:sprite(),x:P.portal.x,y:P.portal.y};P.jack.sprite.visible=false;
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
 const finish=()=>{
  if(M.released)return;
  quiet();P.ready=false;M.comms.length=0;M.comm=null;graphic.clear();M.caveCamera=null;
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
   P.personal.knocked=true;P.personal.sprite.visible=false;P.jack.sprite.visible=false;P.jack.alpha=0;P.closed=true;P.rift=0;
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
    crew.forEach((a,i)=>{boardRoute(a,P.personal.pad);a.delay=i*.38;});
    cin('boardPrivate');break;
   case 'privateDialogue':cin('liftoff');O.sound('EngineStartup');break;
   case 'jackDialogue':lineGroup('cinematic',M.def.Cinematic.slice(5),'shipReaction');break;
   case 'shipReaction':cin('fireball');O.sound('EmberJack');O.sound('FireFlare');break;
  }
 };
 M.dispose=()=>{
  graphic.destroy();command.sprite.destroy();
  for(const a of [...(P.raiders||[]).map(r=>r.sprite),...(P.preview||[]).map(c=>c.sprite),P.personal?.sprite,P.jack?.sprite,...P.fleet.slice(0,4).map(v=>v.sprite)])a?.destroy();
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

 const drawRift=(amount,t)=>{
  const {x,y}=P.portal,r=amount*(68+4*Math.sin(t*8));
  if(r<=0)return;
  for(let i=0;i<8;i++){
   const a=i*Math.PI/4,length=r*(1.3+(i%3)*.17);
   const dx=Math.cos(a)*length,dy=Math.sin(a)*length*.52;
   graphic.lineStyle(2,0x49205a,.75*amount).moveTo(x,y).lineTo(x+dx*.47,y+dy*.26)
    .lineTo(x+dx*.69,y+dy*.77).lineTo(x+dx,y+dy);
  }
  graphic.lineStyle(0).beginFill(0x1a0628,.93).drawEllipse(x,y,r,r*.68).endFill();
  if(amount<.98)graphic.lineStyle(2,0xab73ed,(1-amount)*.75).drawEllipse(x,y,r*1.6,r*.88).lineStyle(0);
  for(let layer=0;layer<3;layer++){
   const rr=r*(1+layer*.17);
   for(let i=0;i<11;i++){
    const angle=t*(layer%2?-2.8:2.1)+i*2*Math.PI/11;
    graphic.lineStyle(2+layer*.5,layer===1?0xe16fca:0x9261ff,.85*amount)
     .moveTo(x+Math.cos(angle)*rr,y+Math.sin(angle)*rr*.61)
     .lineTo(x+Math.cos(angle+.3)*rr,y+Math.sin(angle+.3)*rr*.61);
   }
  }
  graphic.lineStyle(0);
  for(let i=0;i<25;i++){
   const a=i*2.399+t*.4,k=(t*.6+i*.11)%1;
   graphic.beginFill(i%3?0x833bb5:0xf3a1fb,amount*(1-k)*.72)
    .drawRect(x+Math.cos(a)*(r+50*k),y+Math.sin(a)*(r*.65+20*k),3,3).endFill();
  }
 };
 const progress=(age,a,b)=>Math.max(0,Math.min(1,(age-a)/(b-a)));
 const finishPrivateBoarding=()=>{
  for(const a of crew){a.caveAlpha=0;a.sprite.visible=false;}
  P.personal.onboard=true;O.sound('RampMotor');
  lineGroup('cinematic',M.def.Cinematic.slice(2,4),'privateDialogue');
 };
 const finale4=dt=>{
  const t=P.age,privateShip=P.personal,j=P.jack,portal=P.portal;
  if(P.phase==='boardPrivate'){
   const walking=crew.map(a=>walk(a,dt,154));
   if(!walking.some(Boolean)&&crew.every(a=>a.reachable&&!a.path.length)){
    P.privateBoard=(P.privateBoard||0)+dt;
    for(const [i,a] of crew.entries())a.caveAlpha=1-progress(P.privateBoard,i*.24,i*.24+.5);
    if(P.privateBoard<.75)return;
    finishPrivateBoarding();
   }else if(t>32||!walking.some(Boolean)&&crew.every(a=>!a.path.length)){
    P.privateBoardRecovery=true;cin('boardRecovery');
   }
  }else if(P.phase==='boardRecovery'){
   if(t>=.65){align(crew,[privateShip.pad,privateShip.pad]);finishPrivateBoarding();}
  }else if(P.phase==='liftoff'){
   privateShip.y=privateShip.pad.y-49*progress(t,0,1.8);
   if(t>=1.8){cin('rift');O.sound('Tremor');O.sound('JackCharge');O.sound('JackPortal');}
  }else if(P.phase==='rift'){
   P.rift=progress(t,0,2);
   const reveal=progress(t,1.4,3.3);
   j.x=portal.x+reveal*78;j.y=portal.y+reveal*54;j.alpha=reveal;j.pose='Move';
   if(t>=3.3){j.pose='Idle';lineGroup('cinematic',M.def.Cinematic.slice(4,5),'jackDialogue');}
  }else if(P.phase==='fireball'){
   j.pose=t<1.15?'Prep':'Summon';
   const source={x:j.x+22,y:j.y-55},flight=progress(t,1.15,2.25),charge=progress(t,0,1.1);
   if(t>=1.15&&!P.fireLaunched){P.fireLaunched=true;O.sound('ThrusterIgnite');}
   if(t<2.25){
    const x=source.x+(privateShip.x-source.x)*flight,y=source.y+(privateShip.y-source.y)*flight;
    const rad=8+21*charge;
    for(let i=1;i<8;i++){
     const k=Math.max(0,flight-i*.025),tx=source.x+(privateShip.x-source.x)*k,ty=source.y+(privateShip.y-source.y)*k;
     graphic.beginFill(0xe94419,(1-i/9)*.5*charge).drawCircle(tx,ty,rad*(1-i*.08)).endFill();
     const drift=Math.sin(t*12+i*2.4)*(2+i*2);
     graphic.beginFill(0xff903a,(1-i/9)*charge).drawRect(tx-3-i,ty+drift,4,3).endFill();
    }
    graphic.beginFill(0xef551b,.66).drawCircle(x,y,rad).endFill().beginFill(0xffdd78,1).drawCircle(x,y,rad*.66).endFill();
   }else{
    if(!privateShip.knocked){privateShip.knocked=true;privateShip.impact={x:privateShip.x,y:privateShip.y};O.sound('DistantExplosion');O.sound('EngineFail');}
    const impact=privateShip.impact,hit=progress(t,2.25,4.1);
    privateShip.x=impact.x+(surface.right+220-impact.x)*hit;
    privateShip.y=impact.y+hit*72;
    privateShip.sprite.rotation=hit*3.8;
    for(let i=0;i<24;i++){
     const a=i*2.399,r=hit*95;
     graphic.beginFill(i%3?0xff8032:0x5a515c,.8*(1-hit)).drawCircle(impact.x+Math.cos(a)*r,impact.y+Math.sin(a)*r,3+hit*7).endFill();
    }
    for(let i=0;i<6;i++)graphic.beginFill(0x514452,.28*(1-hit))
     .drawCircle(impact.x+hit*i*15,impact.y-hit*(18+i*8),7+hit*i*6).endFill();
    if(hit>=1)cin('jackReturns');
   }
  }else if(P.phase==='jackReturns'){
   const returning=progress(t,0,1.75);j.x=portal.x+78*(1-returning);j.y=portal.y+54*(1-returning);
   j.pose='Move';j.alpha=1-progress(t,1.2,1.75);P.rift=1-progress(t,1.75,3.05);
   if(t>=1.75&&!P.collapse){P.collapse=true;O.sound('JackPortal');}
   if(t>=3.05){P.closed=true;cin('fade');}
  }
  const shipArt=privateShip.onboard||P.phase!=='boardPrivate'?O.ship.idle:O.ship.frames[5];
  if(shipArt?.valid){privateShip.sprite.texture=shipArt;privateShip.sprite.width=165;privateShip.sprite.height=165*shipArt.height/shipArt.width;}
  privateShip.sprite.position.set(privateShip.x,privateShip.y);privateShip.sprite.zIndex=29580;
  privateShip.sprite.visible=privateShip.x<=surface.right+80;
  if(privateShip.onboard&&privateShip.sprite.visible)graphic.beginFill(0x81ddff,.62).drawEllipse(privateShip.x-32,privateShip.y+11,12,5).endFill();
  drawRift(P.rift||0,P.clock*(P.collapse?1.8:1));
  if(j.alpha>0&&scene.__jack){
   const direction=P.phase==='jackReturns'?'Left':'Right';
   const own=sv.get('JackConfig').toJSObject(),pose=own.Modes.includes(j.pose)?j.pose:'Idle';
   const frame=scene.__jack.texture(direction,pose,Math.floor(P.clock*9)%Math.min(4,own.Views[direction].Columns||4));
   if(frame?.valid){j.sprite.texture=frame;j.sprite.scale.set(.60);j.sprite.anchor.set(...own.Views[direction].Anchor);}
   j.sprite.position.set(j.x,j.y);j.sprite.alpha=j.alpha;j.sprite.zIndex=29570;j.sprite.visible=true;
  }else j.sprite.visible=false;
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
  if(['rift','jackDialogue','jackReturns'].includes(P.phase))actors=[P.portal,P.jack];
  if(P.phase==='fireball')actors=P.personal.knocked?[{x:Math.min(surface.right-32,P.personal.x),y:P.personal.y}]:[P.jack,P.personal];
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
   for(const r of P.raiders){
    r.sprite.visible=opening;if(!opening)continue;
    const q=(P.clock*(r.hound?.48:.25)+r.index*.21)%1;
    const t=r.hound?scene.__voidHound?.texture('Right',1,Math.floor(P.clock*12)%4):tex('assets/nova_wisp/NovaWisp_Right.png');
    if(t?.valid){r.sprite.texture=t;r.sprite.width=r.hound?68:48;r.sprite.height=r.hound?48:48;}
    r.sprite.position.set(175+q*505,820-r.index*70+22*Math.sin(q*6.28));r.sprite.zIndex=990;r.sprite.alpha=Math.min(1,q*12,(1-q)*12);
   }
   for(const [i,preview] of P.preview.entries()){
    const s=preview.sprite;s.visible=opening&&preview.length>0;if(!s.visible)continue;
    const phase=(P.clock*.22+i*.23)%1;
    const d=phase*preview.length,segment=preview.segments.find(q=>q.end>=d);
    const f=(d-segment.start)/(segment.end-segment.start),{from,to}=segment;
    const t=O.frame(O.cfg.Civilians.Order[i],face(from,to),'Move',Math.floor(P.clock*11)%6);
    if(t.valid)s.texture=t;s.position.set(from.x+(to.x-from.x)*f,from.y+(to.y-from.y)*f);
    s.zIndex=100+s.y;s.alpha=Math.min(1,phase*12,(1-phase)*12);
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

