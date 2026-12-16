if(runtimeScene.__pauseUI?.frameBlocked)return; // Pause preserves the current owner and input state.
// Campaign story director (scene.__missionStory), THE LAST STARLIGHT. Data: CampaignConfig.Story (tools/story-config.json),
// Scenes['Mission<id>']; only stages that have a scene get a story (Stage 1-1 "The Caldera Signal", Stage 1-2 "The Whispering Ruins",
// Stage 1-3 "The Broken Frequency").
// Presentation only. It never changes waves, Gold, Lives, towers, prices or rewards; r.before() reads modal()/consumes().
//  - intro: pre-stage dialogue (Lines), then the arrival at the relay (Shield) while the story is still sealed and not
//    yet shown this session; replays get a short title card;
//  - field (def.Shield): Warden and Astra stand at the Celestial Defense Relay (the route end) inside the Celestial
//    Defense Shield: idle animation, pulse (faster while the Celestial Sonar is CRITICAL) and an impact flash + sound
//    whenever the existing Lives system takes a leak (Lives are never touched here);
//  - Refinery introduction (def.Refinery, first time on this device): a non-blocking dialogue panel and a highlight /
//    arrow on the Refinery ruin until the player opens it; the existing Restore / Clear panel does the rest. Nothing
//    is bought for the player and the panel can be closed, so the stage cannot softlock;
//  - comms: short lines on wave starts (Wave n), in the break before a wave (BeforeWave n) and on the first sighting of an enemy type (Sighting), queued and
//    held while the Discovery toast, Archives, Fusion UI or the Refinery talk are on screen;
//  - victory (after r.validVictory -> C.complete): every valid win plays (the first one also unlocks Story.Unlocks[level]): a scripted Nova
//    Wisp (a drawn sprite, never an Enemy: no targeting, damage, reward or Lives) lingers where the last enemy fell
//    and plays the Cinematic beats, then the Ending lines and STAGE CLEAR, then the existing result screen. SKIP jumps
//    to STAGE CLEAR with the same cleanup. Replays play the scene again (Skip is offered); rewards and records are never repeated. Defeat and retries never write story flags.
//  - def.Finale 'device' (Stage 1-2): no wisp. The authored communication device (map decoration def.Device) powers on,
//    Astra walks to it, a corrupted hologram recording plays and cuts out, then a star map; beats power / approach /
//    recording / cut / map. Drawn only (PIXI); the decoration itself is never changed. Intro lines with Scan: true ping
//    the device's position (Astra's scanner).
//  - def.Station (Stage 1-3): the transmission station's world-space life (dead core flicker, vent steam, embers over the
//    crack) and the comms cues (Cue / CueEnd / Display: focus, scanner pulse, the dish turning, crack pulses, the console
//    hologram, the station powering up, interference); a gentle camera focus (scene.__cameraFocus, read by
//    responsive-map-runtime) never runs while a wave is active. def.Finale 'station' plays the console scene, then
//    def.Transition (no voice: shutdown, the camera moves to the crack, a pulse sinks, fade to black) before MISSION COMPLETE.
// Every visible text goes through the localization layer (game.__i18n): line Text follows the current language.
const scene=runtimeScene,game=scene.getGame(),C=game.__campaign,run=scene.__campaignRun,kit=game.__storyKit;
if(!C||!run||!kit||run.level.Prologue||run.disposed)return;
let M=scene.__missionStory;
if(!M){
 const story=kit.story(),level=run.level,def=story?.Scenes?.['Mission'+level.Id];
 if(!def){scene.__missionStory={none:true,modal:()=>false,holding:()=>false,consumes:()=>false,bossTitle:''};return;}
 const SERIF=kit.SERIF,BODY=kit.BODY,u=game.__campaignWidgets(scene),sv=scene.getVariables(),images=game.getImageManager();
 const sealed=!C.save.Story['Mission'+level.Id];C.introShown=C.introShown||new Set();
 M=scene.__missionStory={def,u,phase:'',lines:null,i:0,age:0,comms:[],comm:null,commAge:0,wavesSeen:new Set(),sightings:new Set(),firstWin:sealed,log:[],
  bossTitle:def.BossTitle||'',released:false,talk:null,shieldOn:!sealed||C.introShown.has(level.Id),shieldFade:0,flash:0,impacts:[],lives:sv.get('Lives').getAsNumber(),
  stats:{shieldHits:0,comms:0,refineryGuide:false,cinematic:false,skipped:false,ending:false,clear:false,sightings:[]},wisp:null,stageClear:0};
 M.root=new PIXI.Container();u.root.addChild(M.root);M.root.zIndex=50;
 M.spot=new PIXI.Graphics();M.shade=new PIXI.Graphics();M.fx=new PIXI.Graphics();M.root.addChild(M.spot,M.shade,M.fx);
 const txt=(size,fill,font=SERIF,bold=true,spacing=2)=>{const t=new PIXI.Text('',{fontFamily:font,fontSize:size,fill,fontWeight:bold?'bold':'normal',letterSpacing:spacing,align:'center'});t.anchor.set(.5);M.root.addChild(t);return t;};
 M.kicker=txt(12,'#b9a6dc');M.title=txt(30,'#f2dca4');M.sub=txt(13,'#d8cdb4',BODY,false,1);
 M.big=txt(46,'#f2dca4');M.small=txt(18,'#e8dcc0',SERIF,true,4);
 M.d=kit.dialogue(u,M.root);M.d.caldera=level.Id==='1-1';M.d.root.visible=false;
 // Comms strip (non-blocking): portrait, name, one line.
 M.c=new PIXI.Container();M.cPlate=new PIXI.Graphics();M.cPortrait=new PIXI.Sprite(PIXI.Texture.EMPTY);M.cPortrait.anchor.set(.5);
 M.cName=new PIXI.Text('',{fontFamily:SERIF,fontSize:11,fill:'#f2dca4',fontWeight:'bold',letterSpacing:2});
 M.cText=new PIXI.Text('',{fontFamily:BODY,fontSize:15,fill:'#f1ebdd',fontWeight:'600',wordWrap:true,wordWrapWidth:300,lineHeight:18});
 M.cText.__i18nRaw=true;M.c.addChild(M.cPlate,M.cPortrait,M.cName,M.cText);u.root.addChild(M.c);M.c.visible=false;
 M.skip=u.button('story_scene_skip','SKIP',M.root);M.skip.text.style.fontFamily=SERIF;M.skip.visible=false;
 M.modal=()=>['intro','shield','approach','cinematic','ending','dissolve','depart','fade','transition','clear'].includes(M.phase);
 M.holding=()=>run.finished&&!M.released&&(M.victoryStarted||(run.validVictory?.()??true));
 M.over=r=>!!r&&M.mx>=r.x&&M.mx<r.x+r.w&&M.my>=r.y&&M.my<r.y+r.h;
 // The non-blocking Refinery talk panel and its buttons own the clicks that land on them.
 M.consumes=()=>!!M.talk&&M.d.root.visible&&M.over(M.d.rect);
 M.say=(phase,lines)=>{M.phase=phase;M.lines=lines;M.i=0;M.age=0;M.lineAge=0;M.d.root.visible=!!lines?.length;if(lines?.length)M.d.set(lines[0]);M.log.push(phase);M.onLine(lines?.[0]);};
 M.onLine=line=>{M.lineAge=0;if(!line)return;if(line.ShieldOn&&!M.shieldOn){M.shieldOn=true;M.shieldFade=0;scene.__audio?.play('ShieldActivate');}if(line.Scan&&!M.scan){M.scan={age:0};scene.__audio?.play('StoryChime');}if(line.Look==='station'&&M.st)M.focusOn(M.st.ring,2.8,1.1);if(line.Glitch&&M.st){M.st.glitch=1;M.st.interf=.8;scene.__audio?.play('SignalCorruption');}if(line.Beat&&def.Finale==='outpost')scene.__outpost?.beat?.(line.Beat);else if(line.Beat&&(M.wisp||M.dev||M.stc||level.Id==='1-1'))M.beat(line.Beat);};
 M.unlock=()=>{for(const id of story.Unlocks?.[level.Id]||[])if(story.Scenes[id])C.storySeen(id);};
 M.audioDuck=v=>{const a=scene.__audio;if(a)a.storyDuckTarget=v;};
 for(const l of [...def.Lines,...(def.Shield||[]),...(def.Refinery||[]),...(def.Cinematic||[]),...(def.Ending||[]),...(def.Comms||[])])kit.portrait(l.Speaker,l.Expression);
 // ---------------------------------------------------------------- field: Warden, Astra and the Celestial Defense Shield
 const map=scene.__chapterMap?.config,pts=map?.Points||[],end=pts.length?pts[pts.length-1]:{X:0,Y:0},worldRoot=scene.getLayer('').getRenderer().getRendererObject();
 M.field=!!def.Shield&&pts.length>1;
 if(M.field){
  // 2026-12-08: no finish structure on 1-1. Warden and Astra ARE the finish: they stand just past the road's end cap
  // (the path's last point is still the enemies' Finish), inside the dome, so they never stand on the road.
  const prev=pts[pts.length-2]||{X:end.X+1,Y:end.Y},dl=Math.hypot(end.X-prev.X,end.Y-prev.Y)||1,ux=(end.X-prev.X)/dl,uy=(end.Y-prev.Y)/dl;
  const hd=def.HubDistance??84,hx=end.X+ux*hd,hy=end.Y+uy*hd+20;M.hub={x:hx,y:hy,cx:hx,cy:hy-46,rx:80,ry:78,ux,uy};
  M.actors={};for(const [name,dx] of [['Warden',-25],['Astra',25]]){const sp=new PIXI.Sprite(PIXI.Texture.EMPTY);sp.anchor.set(.5,.94);sp.scale.set(1.35);worldRoot.addChild(sp);const sh=new PIXI.Graphics();worldRoot.addChild(sh);
   const x=hx+dx,face=-ux>=0?'Right':'Left';M.actors[name]={name,sprite:sp,shadow:sh,x,y:hy,hx:x,hy,tx:x,ty:hy,hop:0,face,home:face,anim:name==='Astra'?.3:0,frames:{}};}
  // The dome is a placement blocker so no tower is built on top of the two (the hidden BaseMarker still marks the Finish).
  M.block=()=>{const P=scene.__freePlacement,base=scene.getObjects('BaseMarker')[0];if(!P||!base||!P.refresh)return false;P.extraBlockers=[{owner:base,x:hx,y:hy-30,r:M.hub.rx}];P.refresh();return true;};
  M.domeBack=new PIXI.Graphics();M.domeFront=new PIXI.Graphics();M.domeFront.blendMode=PIXI.BLEND_MODES.ADD;worldRoot.addChild(M.domeBack,M.domeFront);
  M.motes=[];for(let k=0;k<14;k++)M.motes.push({a:k*.449,r:.55+(k*37%10)/22,s:.25+(k%5)*.07,ph:k*1.7});
  M.frame=(a,dt)=>{const sheet=story.Speakers[a.name]?.Sheet,tex=kit.tex(sheet);if(!tex)return;const row={Down:0,Left:1,Right:2,Up:3}[a.face]??0;a.anim+=dt;const talk=M.d.root.visible&&M.d.line?.Speaker===a.name&&M.d.typing(),moving=Math.hypot(a.tx-a.x,a.ty-a.y)>1.5,col=moving?2+Math.floor(a.anim/.14)%4:talk?6+Math.floor(a.anim/.16)%2:Math.floor(a.anim/.55)%2;
   const key=row*8+col;let f=a.frames[key];if(!f)f=a.frames[key]=new PIXI.Texture(tex.baseTexture,new PIXI.Rectangle(col*64,row*80,64,80));if(a.sprite.texture!==f)a.sprite.texture=f;};
 }
 // ---------------------------------------------------------------- Refinery introduction (first time on this device)
 M.refineryObject=()=>scene.__refinery?.objects?.()[0]||null;
 M.startRefinery=()=>{
  if(!def.Refinery?.length||!def.RefineryRecord||C.save.Story[def.RefineryRecord]||!M.refineryObject())return;
  C.storySeen(def.RefineryRecord);   // the field note is readable in the Archives from now on
  M.talk={lines:def.Refinery,i:0,guide:true};M.d.set(def.Refinery[0]);M.d.root.visible=true;M.stats.refineryGuide=true;scene.__audio?.play('StoryChime');
 };
 M.endTalk=()=>{M.talk=null;M.d.root.visible=false;};
 // ---------------------------------------------------------------- the scripted Nova Wisp (victory cinematic)
 M.texFor=dir=>{const path='assets/nova_wisp/NovaWisp_'+dir+'.png';try{return images.getPIXITexture(path);}catch(e){return PIXI.Texture.EMPTY;}};
 M.keepFinalWisp=e=>{
  const wm=scene.__waveManager;
  if(!wm||!run.started.has(level.Waves.length)||wm.pending()>0||e.__devDummy===e.getUniqueId()||
     scene.getObjects('Enemy').length!==1||sv.get('Lives').getAsNumber()<=0)return false;
  M.finalWisp={x:e.getCenterXInScene(),y:e.getCenterYInScene(),w:48*scene.__worldStyle.enemy*(scene.__worldStyle.enemyVisualMultiplier||1),dir:e.getVariables().get('Facing').getAsString()};
  return true;
 };
 // Ember Hollow (def.Finale 'outpost', Stages 1-3 and 1-4): no wisp; the cinematic lines play over the evacuation vessel and
 // each Beat goes to tools/outpost-runtime.js (1-3: launch / fail / tremor, the failed launch; 1-4: watch / quake, after the lift-off).
 M.outpostNavigation=()=>calderaWalkable(scene,{x:-10000,y:-10000});
 M.followOutpost=(dt,subjects)=>followCaveActors(scene,M,dt,null,0,subjects);
 M.startCinematic=()=>{
  // Prefer the exact combat handoff. The road fallback supports a missing last-known position.
  const fb={x:(end.X+pts[pts.length-2].X)/2,y:(end.Y+pts[pts.length-2].Y)/2,w:46};
  const p=M.finalWisp||M.lastWisp||fb;
  M.stats.wispFrom=M.finalWisp?'resolved':M.lastWisp?'lastWisp':'fallback';
  const c=new PIXI.Container();c.zIndex=29010;worldRoot.addChild(c);
  const glow=new PIXI.Graphics();glow.blendMode=PIXI.BLEND_MODES.ADD;const red=new PIXI.Sprite(PIXI.Texture.EMPTY),cyan=new PIXI.Sprite(PIXI.Texture.EMPTY),body=new PIXI.Sprite(PIXI.Texture.EMPTY);
  for(const s of [red,cyan,body])s.anchor.set(.5);red.tint=0xff3355;cyan.tint=0x55e0ff;red.blendMode=cyan.blendMode=PIXI.BLEND_MODES.ADD;red.alpha=cyan.alpha=0;
  const dust=new PIXI.Graphics();c.addChild(glow,red,cyan,body,dust);
  M.wisp={c,glow,red,cyan,body,dust,x:p.x,y:p.y,size:Math.max(34,Math.min(70,p.w||46)),age:0,beat:'linger',beatAge:0,dir:p.dir||'Left',fade:1,parts:[],gone:false,tx:p.x,ty:p.y};
  if(level.Id==='1-1'){
   const rim=new PIXI.Container(),white=new PIXI.filters.ColorMatrixFilter();
   white.matrix=[0,0,0,0,1, 0,0,0,0,1, 0,0,0,0,1, 0,0,0,1,0];
   rim.filters=[white];
   // Two rings of alpha silhouettes follow the active directional sprite.
   const copies=[1.25,3.2].flatMap((radius,ring)=>Array.from({length:8},(_,i)=>{
    const angle=i*Math.PI/4,sprite=new PIXI.Sprite(PIXI.Texture.EMPTY);
    sprite.anchor.set(.5);sprite.alpha=ring?.055:.24;rim.addChild(sprite);
    return {sprite,x:Math.cos(angle)*radius,y:Math.sin(angle)*radius};
   }));
   c.addChildAt(rim,c.getChildIndex(body));
   Object.assign(M.wisp,{highlight:white,rim,copies,corruption:0});
  }
  M.stats.cinematic=true;
  M.say('cinematic',def.Cinematic);M.audioDuck(.35);
  const nav=calderaWalkable(scene,M.wisp);
  M.planWalk=nav;
  let lead=null;
  const actors=Object.values(M.actors||{});
  const dx=M.hub.x-p.x,dy=M.hub.y-p.y,len=Math.hypot(dx,dy)||1;
  // Even when the Wisp reaches the shield, Astra should step closer.
  const nearest=Math.min(...actors.map(a=>Math.hypot(a.x-p.x,a.y-p.y)));
  const rear=Math.min(119,Math.max(55,nearest-8));
  for(const actor of actors){
   const front=actor.name==='Warden',distance=front?Math.min(76,rear-9):rear;
   const angle=front?-.46:.46,along=distance*Math.cos(angle),side=distance*Math.sin(angle);
   const goal={x:p.x+(dx*along-dy*side)/len,y:p.y+(dy*along+dx*side)/len};
   actor.approachGoal=goal;actor.approachPath=nav.route(actor,goal,front?null:lead);actor.path=[];actor.delay=front?0:.38;
   lead=actor.approachPath.at(-1)||actor;
  }
 };
 M.walk=(actor,target)=>{if(!M.planWalk)return;actor.path=M.planWalk.route(actor,target);actor.delay=0;};
 M.signalAction=b=>{
  const A=M.actors.Astra,Wd=M.actors.Warden,w=M.wisp;
  if(b==='strongSignal'){
   M.detector=true;M.detectorAge=0;scene.__audio?.play('ScannerDetection');A.hop=.5;
  }
  if(b==='investigate')M.lookSource=true;
  if(b==='rejoin'){M.walk(A,{x:Wd.x-32,y:Wd.y+12});M.detector=false;}
  if(!w)return;
  const toward=(actor,n)=>{const dx=w.x-actor.x,dy=w.y-actor.y,len=Math.hypot(dx,dy)||1;M.walk(actor,{x:actor.x+dx*n/len,y:actor.y+dy*n/len});};
  if(b==='step')toward(Wd,22);
  if(b==='follow')toward(A,18);
  if(b==='halt'){M.stopWalk();A.face=calderaFacing(Wd.x-A.x,Wd.y-A.y);}
  if(b==='tease')A.hop=.4;
  if(b==='lead')M.pendingApproach=true;
  if(b==='corrupt'){w.beat='gaze';scene.__audio?.play('SignalCorruption');}
  if(b==='protect'){toward(A,-30);toward(Wd,10);}
  if(b==='voice'){w.beat='gaze';M.audioDuck(0);scene.__audio?.play('SignalTransmission');}
  if(b==='challenge'){w.dir=calderaFacing(A.x-w.x,A.y-w.y);toward(A,-15);toward(Wd,10);M.pendingRupture=true;}
  if(b==='rejoin')M.walk(A,{x:Wd.x+30,y:Wd.y+12});
 };
 M.beat=b=>{const a=scene.__audio;
  if(level.Id==='1-1'&&b!=='rupture'){M.signalAction(b);return;}
  if(M.stc){const v=M.stc,st=M.st,A=M.actors?.Astra,Wd=M.actors?.Warden;if(v.beat===b)return;v.beat=b;v.beatAge=0;M.stats.beats=(M.stats.beats||[]).concat(b);
   if(b==='approach'){if(A&&Wd&&st?.con){const sx=st.con.x<A.hx?-1:1;A.tx=st.con.x-sx*30;A.ty=Math.max(st.con.foot+8,A.hy-30);A.face=sx<0?'Left':'Right';Wd.tx=A.hx;Wd.ty=A.hy+14;Wd.face=sx<0?'Right':'Left';}a?.play('ScannerDetection');}
   else if(b==='data'){if(st){st.consoleT=1;st.holoT=1;st.mode='data';}a?.play('SignalTransmission');}
   else if(b==='relay'){if(st){st.mode='relay';for(let n=0;n<3;n++)st.pulses.push({age:-n*.35,up:1});}a?.play('EnergyPulse');}
   else if(b==='coord'){if(st)st.mode='coord';a?.play('StoryChime');if(A)A.hop=.5;}
   else if(b==='below'){if(st){st.mode='below';st.crack=1;for(let n=0;n<3;n++)st.pulses.push({age:-n*.5,down:1});M.focusOn(st.crackP,4.5,1.08);}a?.play('EnergyPulse');}
   else if(b==='voice'){M.audioDuck(.12);a?.play('SignalTransmission');if(st){st.glitch=1;st.interf=1;}M.flashSoft=.7;}
   else if(b==='freeze'){M.audioDuck(.3);}
   else if(b==='off'){M.audioDuck(.45);a?.play('SignalCorruption');if(st){st.consoleT=0;st.holoT=0;st.glitch=1;}M.flashSoft=.5;if(A){A.tx=A.hx;A.ty=A.hy;}}
   else if(b==='look'){const k=st?.crackP;if(k)for(const x of [A,Wd])if(x)x.face=k.x<x.x?'Left':'Right';}
   return;}
  if(M.dev){const v=M.dev;if(v.beat===b)return;v.beat=b;v.beatAge=0;M.stats.beats=(M.stats.beats||[]).concat(b);
   if(b==='power')a?.play('CoreInstability');
   else if(b==='approach'){if(M.actors){const A=M.actors.Astra,Wd=M.actors.Warden,sx=v.x<A.hx?-1:1;A.tx=v.x-sx*26;A.ty=Math.max(v.foot+10,A.hy-40);A.face=sx<0?'Left':'Right';Wd.tx=A.tx-sx*52;Wd.ty=A.ty+10;Wd.face=A.face;}}
   else if(b==='recording'){M.audioDuck(.15);a?.play('SignalTransmission');}
   else if(b==='cut'){M.audioDuck(.35);a?.play('SignalCorruption');v.cut=1;M.flashSoft=.8;}
   else if(b==='map'){M.audioDuck(.5);a?.play('StoryChime');if(M.actors)M.actors.Astra.hop=.6;}
   return;}
  const w=M.wisp;if(!w||w.beat===b)return;w.beat=b;w.beatAge=0;
  if(b==='voice'){a?.play('SignalCorruption');M.audioDuck(.18);a?.play('SignalTransmission');}
  else if(b==='gaze'){M.audioDuck(0);if(M.actors){const target=M.actors.Astra;w.dir=calderaFacing(target.x-w.x,target.y-w.y);target.hop=1;}a?.play('CoreInstability');}
  else if(b==='rupture'){a?.play('CoreRupture');w.rupture=0;for(let k=0;k<46;k++){const ang=k*2.399,sp=40+(k*53%90);w.parts.push({x:w.x,y:w.y,vx:Math.cos(ang)*sp,vy:Math.sin(ang)*sp*.8-20,age:0,max:.9+(k%7)*.12,c:k%3?0x2a0f3d:0x9b5cff,r:1.6+(k%4)*.7});}if(level.Id!=='1-1')M.flashSoft=1;}
  else if(b==='after'){M.audioDuck(.45);a?.play('EnergyDissipate');if(M.actors)M.actors.Astra.hop=.6;}
 };
 M.clearWisp=()=>{
  const w=M.wisp;if(!w)return;
  if(w.highlight){w.rim.filters=null;w.highlight.destroy();}
  w.c.destroy({children:true});M.wisp=null;
 };
 // ---------------------------------------------------------------- the observatory device (def.Finale 'device', Stage 1-2)
 M.deco=kind=>{const q=(map?.Decorations||[]).find(d=>d[0]===kind);return q?{x:q[1],y:q[2],size:q[3]*64}:null;};
 M.devicePoint=()=>{const q=M.deco(def.Device);if(!q)return null;const [fx,fy]=def.DeviceLens||[.5,.5];return {x:q.x+(fx-.5)*q.size,y:q.y+(fy-.5)*q.size,foot:q.y+(.64-.5)*q.size,size:q.size};};
 M.startDevice=()=>{
  const p=M.devicePoint()||{x:M.hub?.x??end.X,y:(M.hub?.y??end.Y)-40,foot:M.hub?.y??end.Y,size:160};
  const g=new PIXI.Graphics(),add=new PIXI.Graphics();add.blendMode=PIXI.BLEND_MODES.ADD;g.zIndex=29000;add.zIndex=29001;worldRoot.addChild(g,add);
  M.dev={g,add,x:p.x,y:p.y,foot:p.foot,size:p.size,age:0,beat:'',beatAge:0,power:0,holo:0,cut:0,map:0,stars:[]};
  // a fixed constellation for the star map (deterministic), its target star marked
  for(let k=0;k<9;k++){const a=k*2.2+.4,r=30+(k*37%5)*10;M.dev.stars.push({x:Math.cos(a)*r*1.5,y:Math.sin(a)*r*.6-4,m:k===6?2.8:1.2+(k%3)*.45});}
  M.stats.cinematic=true;M.stats.device=true;scene.__audio?.play('ShieldActivate');
  M.say('cinematic',def.Cinematic||[]);
 };
 M.clearDevice=()=>{if(M.dev){M.dev.g.destroy();M.dev.add.destroy();M.dev=null;}};
 // ---------------------------------------------------------------- the transmission station (def.Station, Stage 1-3)
 // World-space effects only (PIXI): the decorations are never replaced; the dish decoration only turns a few degrees.
 M.lens=(kind,lens)=>{const q=M.deco(kind);if(!q)return null;const [fx,fy]=lens||[.5,.5];return {x:q.x+(fx-.5)*q.size,y:q.y+(fy-.5)*q.size,size:q.size,foot:q.y+.14*q.size};};
 if(def.Station){const S=def.Station,g=new PIXI.Graphics(),add=new PIXI.Graphics(),holoC=new PIXI.Container(),scr=new PIXI.Graphics();
  add.blendMode=PIXI.BLEND_MODES.ADD;g.zIndex=28990;add.zIndex=28991;holoC.zIndex=40000;worldRoot.addChild(g,add,holoC);u.root.addChild(scr);
  M.st={g,add,holoC,scr,age:0,power:0,powerT:0,dish:0,dishT:0,turn:0,console:0,consoleT:0,holo:0,holoT:0,mode:'',lines:[],glitch:0,interf:0,interfT:0,crack:0,pulses:[],pings:[],focus:null,puffs:[],embers:[],small:0,smallT:0,spawn:0,
   ring:M.lens(S.Ring,S.RingLens),con:M.lens(S.Console,S.ConsoleLens),dishP:M.lens(S.Dish,S.DishLens),crackP:M.lens(S.Crack,[.5,.5]),vents:(S.Vents||[]).map(k=>M.lens(k,[.5,.4])).filter(Boolean),
   dishObj:scene.getObjects('Ground_Decoration').find(o=>o.getVariables().get('Kind').getAsString()===S.Dish)||null};
  M.st.dishAngle=M.st.dishObj?M.st.dishObj.getAngle():0;}
 M.focusOn=(p,dur,zoom)=>{if(M.st&&p)M.st.focus={x:p.x,y:p.y,age:0,dur,zoom:zoom||1.12};};
 M.holoText=text=>{const st=M.st;if(!st)return;const t=new PIXI.Text(text,{fontFamily:SERIF,fontSize:11,fill:'#d6ecff',fontWeight:'bold',letterSpacing:1,align:'center'});t.anchor.set(.5);t.__age=0;st.holoC.addChild(t);st.lines.push(t);if(st.lines.length>3)st.lines.shift().destroy();};
 M.holoClear=()=>{const st=M.st;if(!st)return;for(const t of st.lines)t.destroy();st.lines=[];};
 // Comms cues (Cue at a line's start, CueEnd when it has been read). Stage 1-3 events 1-4.
 M.cue=c=>{const st=M.st,a=scene.__audio,A=M.actors?.Astra;if(!st||!c)return;(M.stats.cues=M.stats.cues||[]).push(c);
  if(c==='focus:station'){M.focusOn(st.ring,3.4,1.12);if(st.ring)st.pings.push({x:st.ring.x,y:st.ring.y,age:0,c:0xb48cff});}
  else if(c==='pulse'){a?.play('ScannerDetection');if(A)st.pings.push({x:A.x,y:A.y-34,age:0,c:0xe6c477,big:1});if(st.ring)st.pings.push({x:st.ring.x,y:st.ring.y,age:-.6,c:0xb48cff});}
  else if(c==='antenna'){a?.play('AntennaRotation');st.dishT=1;M.focusOn(st.dishP,3.0,1.14);}
  else if(c==='cracks'){a?.play('EnergyPulse');st.crack=1;M.focusOn(st.crackP,3.2,1.14);for(let n=0;n<3;n++)st.pulses.push({age:-n*.45,down:1});}
  else if(c==='console'){a?.play('MachineryActivation');st.consoleT=1;if(A&&st.con){const sx=st.con.x<A.hx?-1:1;A.tx=st.con.x-sx*30;A.ty=Math.max(st.con.foot+8,A.hy-30);A.face=sx<0?'Left':'Right';}}
  else if(c==='holo'){a?.play('ScannerDetection');st.holoT=1;st.mode='signature';}
  else if(c==='consoleOff'){a?.play('SignalCorruption');st.glitch=1;st.consoleT=0;st.holoT=0;M.home();}
  else if(c==='stationOn'){a?.play('MachineryActivation');st.powerT=1;M.focusOn(st.ring,3.4,1.1);}
  else if(c==='interference'){a?.play('ElectricalInterference');st.interf=1;st.interfT=.3;}
 };
 M.onComm=c=>{if(!c)return;if(c.Event)(M.stats.events=M.stats.events||[]).push(c.Event);if(c.Cue)M.cue(c.Cue);if(c.Display&&M.st){M.st.holoT=1;for(const t of c.Display)M.holoText(t);scene.__audio?.play('ScannerDetection');}};
 M.endComm=c=>{if(c?.CueEnd)M.cue(c.CueEnd);};
 // Victory (def.Finale 'station'): the station stays lit, Astra reads the console; beats approach / data / relay / coord /
 // below / voice / freeze / off / look. Then def.Transition: no voice, the station shuts down, the camera moves to the
 // glowing crack, a pulse sinks into the ground, fade to black, MISSION COMPLETE.
 M.startStation=()=>{const st=M.st;M.stc={beat:'',beatAge:0,age:0};if(st){st.powerT=1;st.consoleT=0;st.holoT=0;st.interfT=0;M.holoClear();}M.stats.cinematic=true;M.stats.station=true;M.say('cinematic',def.Cinematic||[]);};
 M.startTransition=()=>{M.stc=null;M.tr={age:0,pulsed:false};M.phase='transition';M.state='ENDING_TRANSITION';M.age=0;M.d.root.visible=false;M.log.push('transition');M.stats.transition=true;M.audioDuck(.55);
  const st=M.st;if(st){st.powerT=0;st.consoleT=0;st.holoT=0;st.interfT=0;st.smallT=1;M.holoClear();}scene.__audio?.play('StationShutdown');};
 M.stopWalk=()=>{for(const a of Object.values(M.actors||{})){a.path=[];a.tx=a.x;a.ty=a.y;}};
 M.home=()=>{for(const a of Object.values(M.actors||{})){a.tx=a.hx;a.ty=a.hy;a.face=a.home;}};
 M.toClear=()=>{if(level.Id==='1-1'){M.stopWalk();M.planWalk=null;}M.clearWisp();M.clearDevice();M.stc=null;M.tr=null;if(M.st&&M.phase!=='transition')M.st.focus=null;M.audioDuck(1);M.say('clear',null);M.d.root.visible=false;M.stageClear=0;M.stats.clear=true;scene.__audio?.play('StoryChime');if(level.Id!=='1-1')M.home();};
 M.release=()=>{if(M.released)return;if(level.Id==='1-1'){M.stopWalk();M.detector=false;M.lookSource=false;M.caveCamera=null;M.planWalk=null;M.lines=null;
 const audio=scene.__audio;
 for(const voice of audio?.voices||[])if(['SignalTransmission','SignalCorruption','CoreRupture','EnergyDissipate','ScannerDetection'].includes(voice.key)){voice.sound?.stop();voice.end=audio.now;}
M.signalFX?.clear();scene.getSoundManager().getSoundOnChannel(1078)?.stop();C.complete(run);M.unlock();}M.clearWisp();M.clearDevice();M.stc=null;M.tr=null;if(M.st)M.st.focus=null;scene.__cameraFocus=null;M.audioDuck(1);M.phase='';M.released=true;M.state='STAGE_CLEAR_DISPLAYED';M.d.root.visible=false;M.skip.visible=false;M.root.visible=false;};
 // After the intro: a stage with def.StartBanner shows a short non-blocking MISSION START card (Stage 1-3).
 M.afterIntro=()=>{if(def.StartBanner){M.phase='card';M.age=0;M.startCard=true;}else M.phase='';};
 M.next=()=>{
  if(M.phase==='intro'){if(M.field&&def.Shield?.length){M.say('shield',def.Shield);return;}M.afterIntro();M.d.root.visible=false;M.startRefinery();return;}
  if(M.phase==='shield'){M.phase='';M.d.root.visible=false;M.shieldOn=true;M.startRefinery();return;}
  if(M.phase==='cinematic'){M.clearWisp();M.audioDuck(1);if(def.Transition){M.startTransition();return;}if(def.Ending?.length){M.stats.ending=true;M.say('ending',def.Ending);if(M.actors){if(level.Id!=='1-1')M.home();M.actors.Astra.face='Left';M.actors.Warden.face='Right';}return;}M.toClear();return;}
  if(M.phase==='ending'){
   if(level.Id==='1-1'){
    M.phase='depart';M.d.root.visible=false;M.detector=false;M.lookSource=false;
    startCaveDeparture(M);
   }else M.toClear();
   return;
  }
  M.release();
 };
 M.dispose=()=>{M.clearWisp();M.clearDevice();scene.__cameraFocus=null;if(M.st){if(M.st.dishObj)M.st.dishObj.setAngle(M.st.dishAngle);for(const k of ['g','add','holoC','scr'])M.st[k].destroy({children:true});}if(M.ambOn)scene.getSoundManager().getSoundOnChannel(1078)?.stop();for(const a of Object.values(M.actors||{})){a.sprite.destroy();a.shadow.destroy();}M.domeBack?.destroy();M.domeFront?.destroy();M.guide?.destroy();if(scene.__audio)scene.__audio.storyDuckTarget=1;};
 if(!gdjs.__missionStoryCallbacks){gdjs.__missionStoryCallbacks=true;gdjs.callbacksRuntimeSceneUnloading.push(s=>s.__missionStory?.dispose?.());}
 // Owners that run later in the frame (Discovery toast, Archives, Fusion) can open after the comms were drawn: hide
 // the comms in that same frame so the two never share the screen.
 if(!gdjs.__missionStoryPostEvents){gdjs.__missionStoryPostEvents=true;gdjs.registerRuntimeScenePostEventsCallback(s=>{const m=s.__missionStory;if(!m?.c||m.none)return;const v=s.getVariables();
  if(m.c.visible&&(s.__monsterDiscovery?.active||v.get('IndexOpen').getAsBoolean()||v.get('FusionActive').getAsBoolean()))m.c.visible=false;});}
 M.guide=new PIXI.Graphics();M.guide.zIndex=28980;worldRoot.addChild(M.guide);

 if(level.Id==='1-2'||sealed&&!C.introShown.has(level.Id)){C.introShown.add(level.Id);M.say('intro',def.Lines);}
 else{M.phase='card';M.age=0;M.d.root.visible=false;M.startRefinery();}   // replay / retry: a short non-blocking title card
}
if(M.none)return;   // a stage without a story scene
const {u,def,d}=M,sv=scene.getVariables(),{W,H,s,display}=u.screen(),time=scene.getTimeManager();
const real=Math.min(.1,Math.max(0,time.getElapsedTime()/1000/Math.max(.01,time.getTimeScale()>0?time.getTimeScale():1)));
const f=(n,min)=>Math.max(n*s,min/display),mapW=scene.__towerShopUI?.gameArea?.sidebarX||scene.__towerShopUI?.sidebarX||W,layer=scene.getLayer('CampaignUI'),world=scene.getLayer('');
const toScreen=(x,y)=>world.convertInverseCoords(x,y,0,[0,0]);
// Story panels keep clear of the shield hub (Warden and Astra): they sit on the side of the map away from it.
const hubS=M.field?toScreen(M.hub.cx,M.hub.cy):null,awayRight=!!hubS&&hubS[0]<mapW/2;
M.mx=gdjs.evtTools.input.getCursorX(scene,'CampaignUI',0);M.my=gdjs.evtTools.input.getCursorY(scene,'CampaignUI',0);
layer.show(true);M.age+=real;M.lineAge=(M.lineAge||0)+real;
const defeat=sv.get('DefeatActive').getAsBoolean();
if(run.level.Id==='1-2'&&!M.junction&&scene.__freePlacement){configureSignalJunction(M,scene,run,kit,C);M.onLine(M.d.line);}
M.junction?.tick(real,W,H,s,mapW);
if(run.level.Id==='1-1'&&!M.cave&&scene.__freePlacement)M.cave=cavePassage(scene);
if(run.level.Id==='1-1'&&M.phase==='depart')advanceCaveDeparture(M,real);
// ---------------------------------------------------------------- music duck (story beats), eased; the mixer keeps the player's volume settings
{const a=scene.__audio;if(a){const t=a.storyDuckTarget??1;a.storyDuck=(a.storyDuck??1)+(t-(a.storyDuck??1))*Math.min(1,real*(t<(a.storyDuck??1)?1.6:.9));}}
// ---------------------------------------------------------------- field presentation
if(M.field){
 if(!M.blocked)M.blocked=M.block();
 // No finish structure on this map: the hidden BaseMarker keeps the Finish and its build block, the two characters are the visual.
 if(!scene.__chapterMap?.config?.RouteEnds?.Base)for(const bm of scene.getObjects('BaseMarker'))if(!bm.isHidden())bm.hide();
 const hub=M.hub,t=M.age,critical=scene.__celestialSonar?.state==='CRITICAL';
 for(const a of Object.values(M.actors)){
  if(run.level.Id==='1-1'&&M.phase!=='depart'&&a.path?.length){
   a.delay=Math.max(0,a.delay-real);
   if(!a.delay){
    const q=a.path[0],dx=q.x-a.x,dy=q.y-a.y,mv=Math.hypot(dx,dy),step=Math.min(mv,real*(a.name==='Warden'?170:161));
    a.tx=q.x;a.ty=q.y;a.face=calderaFacing(dx,dy);
    if(mv<=step){a.x=q.x;a.y=q.y;a.path.shift();}else{a.x+=dx*step/mv;a.y+=dy*step/mv;}
   }
  }
  if(!M.director&&!['1-1','1-2','1-3','1-4','1-5'].includes(run.level.Id)){const mv=Math.hypot(a.tx-a.x,a.ty-a.y);if(mv>.5){const st=Math.min(mv,60*real);a.x+=(a.tx-a.x)/mv*st;a.y+=(a.ty-a.y)/mv*st;}}
  a.hop=Math.max(0,a.hop-real*2.2);M.frame(a,real);a.sprite.position.set(a.x,a.y-Math.sin(Math.min(1,a.hop)*Math.PI)*10);a.sprite.zIndex=100+Math.round(a.y);
  a.sprite.alpha=a.caveAlpha??1;a.sprite.visible=a.sprite.alpha>0;
  a.shadow.clear().beginFill(0x000000,.28*(a.caveAlpha??1)).drawEllipse(a.x,a.y-1,19,6.5).endFill();a.shadow.zIndex=99+Math.round(a.y);}
 if(M.phase==='approach'&&Object.values(M.actors).every(a=>!a.path.length)){
  for(const a of Object.values(M.actors)){a.face=calderaFacing(M.wisp.x-a.x,M.wisp.y-a.y);a.tx=a.x;a.ty=a.y;}
  M.phase='cinematic';M.d.root.visible=true;M.onLine(M.lines[M.i]);
 }
 // Leak reaction: the existing Lives system already counted it; the shield only shows it.
 const lives=sv.get('Lives').getAsNumber();
 if(lives<M.lives&&!defeat){   // also the leak that ends the stage (the last enemy escaping into the Finish)
 const lost=M.lives-lives;M.stats.shieldHits+=lost;M.flash=1;M.impacts.push({age:0});if(M.impacts.length>4)M.impacts.shift();scene.__audio?.play('ShieldImpact');}
 M.lives=lives;
 if(M.shieldOn)M.shieldFade=Math.min(1,M.shieldFade+real/.8);M.flash=Math.max(0,M.flash-real*2.4);
 const on=M.shieldFade,rate=critical?3.4:1.7,pulse=.5+.5*Math.sin(t*rate),k=on*(1+.6*M.flash),cx=hub.cx,cy=hub.cy,rx=hub.rx,ry=hub.ry;
 const back=M.domeBack.clear(),front=M.domeFront.clear();back.zIndex=100+Math.round(hub.y)-2;front.zIndex=100+Math.round(hub.y)+2;
 if(on>0){
  back.beginFill(0x5a3aa8,.10*k).drawEllipse(cx,cy+ry*.62,rx*.98,ry*.32).endFill();   // floor glow
  back.lineStyle(1.5,0xe6c477,.55*k).drawEllipse(cx,cy+ry*.62,rx*.96,ry*.3);           // gold rune ring on the ground
  for(let n=0;n<12;n++){const ang=n/12*Math.PI*2+t*.25,x=cx+Math.cos(ang)*rx*.96,y=cy+ry*.62+Math.sin(ang)*ry*.3;back.lineStyle(0).beginFill(0xf3d68a,.7*k).drawRect(x-1.2,y-1.2,2.4,2.4).endFill();}
  // translucent dome: soft fill toward the rim, bright rim, thin cyan inner band; never over the faces at full strength
  for(let n=0;n<4;n++)front.beginFill(n%2?0x6fd8ff:0x9d7bff,(.035+.012*pulse)*k).drawEllipse(cx,cy,rx*(1-n*.04),ry*(1-n*.04)).endFill();
  front.lineStyle(2,0xb79cff,(.45+.25*pulse+.4*M.flash)*on).drawEllipse(cx,cy,rx,ry);
  front.lineStyle(1,0x7fe6ff,(.25+.2*pulse)*on).drawEllipse(cx,cy,rx*.86,ry*.86);
  for(const m of M.motes){const ang=m.a+t*m.s,y=cy+ry*(.5-((t*m.s*.4+m.ph)%1)),x=cx+Math.cos(ang)*rx*m.r*.8;front.lineStyle(0).beginFill(0xd8c8ff,.5*on*(.4+.6*pulse)).drawCircle(x,y,1.1).endFill();}
  for(const im of M.impacts){im.age+=real;const q=Math.min(1,im.age/.55);front.lineStyle(3*(1-q),0xffe2a6,.9*(1-q)).drawEllipse(cx+rx*.55,cy,rx*(.2+q*.6),ry*(.2+q*.6));}
  M.impacts=M.impacts.filter(im=>im.age<.55);
 }
}
// ---------------------------------------------------------------- stage ambience (magma + relay hum), follows SFX volume and the story duck
{const a=scene.__audio,set=a?.settings;if(def.Ambience&&a?.unlocked&&set){const sm=scene.getSoundManager();if(!M.ambOn){M.ambOn=true;sm.playSoundOnChannel(def.Ambience,1078,true,0,1);}
 const vol=(set.MuteSFX||M.released||defeat?0:set.Master*set.SFX/100*.3)*(a.storyDuck??1),snd=sm.getSoundOnChannel(1078);if(snd)snd.setVolume(vol/100);}}
// ---------------------------------------------------------------- Refinery guidance (highlight + arrow, world space)
M.guide.clear();
if(M.talk?.guide){
 const o=M.refineryObject(),R=scene.__refinery,sel=o&&sv.get('SelectedObstacleId').getAsNumber()===o.getUniqueId(),site=o&&R?.sites.get(o.getUniqueId());
 if(!o||sel||site?.tier>0||run.finished)M.talk.guide=false;
 else{const g=R.geo(o),t=M.age,b=Math.abs(Math.sin(t*4.2))*8,x=g.x,y=g.top-34-b;
  M.guide.lineStyle(2.5,0xffc463,.55+.3*Math.sin(t*5)).drawEllipse(g.fx,g.fy,g.rx+14,g.ry+11).lineStyle(8,0xffb35c,.12).drawEllipse(g.fx,g.fy,g.rx+16,g.ry+13);
  M.guide.lineStyle(2,0x2a1606,.95).beginFill(0xffc463,1).drawPolygon([x,y+30,x+15,y+12,x+6,y+12,x+6,y-14,x-6,y-14,x-6,y+12,x-15,y+12]).endFill();}
}
// ---------------------------------------------------------------- comms (wave starts, first sightings)
const held=M.modal()||!!M.talk||!!scene.__monsterDiscovery?.active||sv.get('IndexOpen').getAsBoolean()||sv.get('FusionActive').getAsBoolean();
if(!M.modal()&&!run.finished&&!defeat){
 const w=sv.get('Wave').getAsNumber();
 // A wave called early still plays the line that belonged to the break before it.
 if(w>1&&run.started.has(w)&&!M.wavesSeen.has('before'+w)&&(def.Comms||[]).some(c=>c.BeforeWave===w)){M.wavesSeen.add('before'+w);M.comms.push(...def.Comms.filter(c=>c.BeforeWave===w));}
 if(run.started.has(w)&&!M.wavesSeen.has(w)){M.wavesSeen.add(w);M.comms.push(...(def.Comms||[]).filter(c=>c.Wave===w));}
 // BeforeWave n: in the break after wave n-1 is cleared, before the player starts wave n.
 if(w>0&&!sv.get('WaveActive').getAsBoolean()&&!run.started.has(w+1)&&!M.wavesSeen.has('before'+(w+1))&&(def.Comms||[]).some(c=>c.BeforeWave===w+1)){M.wavesSeen.add('before'+(w+1));M.comms.push(...def.Comms.filter(c=>c.BeforeWave===w+1));}
 for(const c of (def.Comms||[]))if(c.Sighting&&!M.sightings.has(c.Sighting)){
  const type=c.Sighting==='NovaWisp'?['Basic','NovaWisp']:[c.Sighting],e=scene.getObjects('Enemy').find(o=>type.includes(o.getVariables().get('EnemyType').getAsString()));
  if(e){e.__storySeenAt=e.__storySeenAt??M.age;if(M.age-e.__storySeenAt>=1.2){M.sightings.add(c.Sighting);M.stats.sightings.push(c.Sighting);M.comms.push(...def.Comms.filter(x=>x.Sighting===c.Sighting));}}
 }
 // The last enemy of the final wave: where the scripted wisp will linger.
 const wm=scene.__waveManager,enemies=scene.getObjects('Enemy');
 if(run.started.has(run.level.Waves.length)&&wm&&wm.pending()===0){
  // Prefer the last Nova Wisp of the final wave (its last known spot), else the last enemy standing.
  const pos=e=>({x:e.getCenterXInScene(),y:e.getCenterYInScene(),w:e.getWidth(),dir:e.getVariables().get('Facing').getAsString()}),wisps=enemies.filter(e=>['Basic','NovaWisp'].includes(e.getVariables().get('EnemyType').getAsString()));
  if(wisps.length)M.lastWisp=pos(wisps[0]);}
}
if(run.finished||defeat){M.comms.length=0;M.comm=null;}
if(!M.comm&&M.comms.length&&!held){M.comm=M.comms.shift();M.commAge=0;M.stats.comms++;M.onComm?.(M.comm);}
M.c.visible=!!M.comm&&!held;
if(M.comm&&!held){
 M.commAge+=real;const text=game.__i18n?game.__i18n.tr(M.comm.Text):M.comm.Text,life=Math.min(7.5,3.4+text.length*.045)+(M.comm.Pause||0),k=Math.min(1,M.commAge/.25,(life-M.commAge)/.4);
 if(M.commAge>=life){M.endComm?.(M.comm);M.comm=null;}
 else{
  const sp=kit.story().Speakers[M.comm.Speaker]||{},tex=kit.portrait(M.comm.Speaker,M.comm.Expression),pw=tex?46*s:0,w=Math.min(400*s,mapW*.46),x=awayRight?mapW-w-12*s:12*s,textW=w-pw-30*s;
  M.cText.text=text.slice(0,Math.ceil(M.commAge*60));M.cName.text=(sp.Name||M.comm.Speaker)+'  -  COMMS';M.cName.style.fill=sp.Color||'#f2dca4';
  const type=game.__typography,wText=Math.max(60,textW);
  const title=type.fit(M.cName,'caption',{width:wText,scale:s,display,rows:2}),full=type.fit(M.cText,'body',{width:wText,scale:s,display,rows:5,value:text,preserve:true});
  const h=Math.max(pw+14*s,full.height+title.height+22*s),y=H-h-14*s;
  M.cPlate.clear().beginFill(0x07050f,.86).lineStyle(1*s,0xc9a45e,.8).drawRoundedRect(x,y,w,h,6*s).endFill();
  M.cPortrait.visible=!!tex;if(tex){M.cPortrait.texture=tex;M.cPortrait.scale.set(pw/tex.height);M.cPortrait.position.set(x+8*s+pw/2,y+h/2);}
  M.cName.position.set(x+pw+18*s,y+8*s);M.cText.position.set(x+pw+18*s,y+12*s+title.height);M.c.alpha=Math.max(0,k);
 }
}
// ---------------------------------------------------------------- victory: unlock, then the cinematic (after C.complete)
// Stage state: PLAYING (phase '') -> FINAL_WAVE_RESOLVED (run.finished: the native victory, C.complete saved progress
// once) -> STORY_CINEMATIC ('cinematic') -> POST_STAGE_DIALOGUE ('ending') -> STAGE_CLEAR_READY ('clear' banner)
// -> STAGE_CLEAR_DISPLAYED (released: campaign-game-runtime shows the result only when M.holding() is false).
// 2026-12-08: the scene plays on EVERY valid Stage victory (first clear or replay); only the Story Record unlock is once.
if(run.finished&&!M.released&&!M.victoryStarted&&!defeat&&(run.validVictory?.()??true)){   // FINAL_WAVE_RESOLVED only on a verified victory (every wave started, none alive, Lives left)
 M.victoryStarted=true;M.state='FINAL_WAVE_RESOLVED';
 if(M.talk)M.endTalk();M.comms.length=0;M.comm=null;M.c.visible=false;
 if(!['1-1','1-2','1-3','1-4','1-5'].includes(run.level.Id))M.unlock();   // C.storySeen writes each record once; replays write nothing
 if(def.Cinematic?.length)(def.Finale==='device'?M.startDevice:def.Finale==='station'?M.startStation:def.Finale==='junction'?M.startJunction:def.Finale==='outpost'?M.startOutpost:def.Finale==='jack'?M.startJack:def.Finale==='chapter'?M.startChapter:M.startCinematic)();else if(def.Ending?.length)M.say('ending',def.Ending);else M.toClear();
 M.root.visible=true;
}
M.state=M.released?'STAGE_CLEAR_DISPLAYED':M.phase==='approach'?'CHARACTER_APPROACH':M.phase==='cinematic'?'STORY_CINEMATIC':M.phase==='transition'?'ENDING_TRANSITION':M.phase==='ending'?'POST_STAGE_DIALOGUE':M.phase==='clear'?'STAGE_CLEAR_READY':run.finished?'FINAL_WAVE_RESOLVED':'PLAYING';
// ---------------------------------------------------------------- scripted wisp
if(M.wisp){
 const w=M.wisp,t=(w.age+=real);w.beatAge+=real;
 w.x+=(w.tx-w.x)*Math.min(1,real*1.5);w.y+=(w.ty-w.y)*Math.min(1,real*1.5);
 const tex=M.texFor(w.dir);for(const sp of [w.body,w.red,w.cyan])if(sp.texture!==tex)sp.texture=tex;
 const sz=w.size,bob=w.beat==='linger'?Math.sin(t*2.2)*4:0,voice=w.beat==='voice'||w.beat==='gaze',rupt=w.beat==='rupture'||w.beat==='after';
 let fade=1;if(rupt){w.rupture=(w.rupture||0)+real;fade=Math.max(0,1-w.rupture/.6);}
 const jitter=!w.highlight&&voice&&((t*13)%1)<.16?((t*97)%1-.5)*6:0;
 for(const sp of [w.body,w.red,w.cyan]){sp.width=sp.height=sz*(1+(rupt?(1-fade)*.4:0));}
 w.body.position.set(w.x+jitter,w.y+bob);w.body.alpha=fade;w.body.tint=voice?0x9a7ab8:0xffffff;
 w.red.position.set(w.x+jitter-3,w.y+bob);w.cyan.position.set(w.x+jitter+3,w.y+bob);w.red.alpha=w.cyan.alpha=voice?.35*fade:0;
 // Core: violet, then dark violet with red flickers; a dark halo; drifting motes.
 const g=w.glow.clear(),flick=voice&&Math.sin(t*23)>.55,core=w.beat==='linger'?0x9b5cff:flick?0xff2a4a:0x4a1670,ph=.5+.5*Math.sin(t*(voice?7:3));
 g.beginFill(core,(.14+.12*ph)*fade).drawCircle(w.x,w.y+bob,sz*.62).endFill().beginFill(core,(.3+.25*ph)*fade).drawCircle(w.x,w.y+bob,sz*.22).endFill();
 if(voice)g.beginFill(0x1a0626,.18*fade).drawCircle(w.x,w.y+bob,sz*.95).endFill();
 const dg=w.dust.clear();if(!w.highlight)for(let n=0;n<10;n++){const a=n*.63+t*.6,r=sz*(.6+.25*Math.sin(t*1.3+n));dg.beginFill(n%2?0x3b1458:0xb48cff,.5*fade).drawCircle(w.x+Math.cos(a)*r,w.y+bob+Math.sin(a)*r*.6,1.3).endFill();}
 w.parts=w.parts.filter(p=>{p.age+=real;if(p.age>p.max)return false;p.vy+=30*real;p.x+=p.vx*real;p.y+=p.vy*real;const q=1-p.age/p.max;dg.beginFill(p.c,.9*q).drawCircle(p.x,p.y,p.r*q+.3).endFill();return true;});
 if(w.highlight){
  if(voice||rupt)w.corruption=Math.min(1,w.corruption+real/.8);
  const amount=w.corruption,white=(1-amount)*fade;
  const pulse=.5+.5*Math.sin(t*3);
  w.rim.alpha=white*(.75+.15*pulse);
  w.rim.position.copyFrom(w.body.position);
  for(const {sprite,x,y} of w.copies){
   if(sprite.texture!==tex)sprite.texture=tex;
   sprite.width=w.body.width;sprite.height=w.body.height;sprite.position.set(x,y);
  }
  w.body.tint=(Math.round(255-112*amount)<<16)|(Math.round(255-160*amount)<<8)|Math.round(255-80*amount);
  w.red.alpha=amount*(.15+.15*Math.pow(pulse,3))*fade;
  w.cyan.tint=0x501179;w.cyan.alpha=amount*.26*fade;
  g.clear().beginFill(0x422052,.23*amount*fade).drawCircle(w.x,w.y+bob,sz*.68).endFill();
  for(let n=0;n<7;n++){
   const angle=n*2.399+t*.64,radius=sz*(.48+.08*Math.sin(t*1.5+n));
   dg.beginFill(0xffffff,white*(.3+.38*pulse))
    .drawCircle(w.x+Math.cos(angle)*radius,w.y+bob+Math.sin(angle)*radius*.73,n%3===0?1.4:.85).endFill();
  }
  M.spot.clear();
 }else{
  // Legacy vignette for other story directors.
  const [sx,sy]=toScreen(w.x,w.y),spot=M.spot.clear(),dark=Math.min(1,M.age/1.2)*(rupt?Math.max(.3,fade):1);
  spot.beginFill(0x05030c,.5*dark).drawRect(0,0,W,H).beginHole().drawCircle(sx,sy,150*s).endHole().endFill();
  for(let n=1;n<=4;n++)spot.lineStyle(26*s,0x05030c,.11*dark*(n/4)).drawCircle(sx,sy,(150-n*24+12)*s);
  if(M.flashSoft){M.flashSoft=Math.max(0,M.flashSoft-real*2.5);spot.lineStyle(0).beginFill(0x9b7aff,.18*M.flashSoft).drawRect(0,0,W,H).endFill();}
 }
}else if(M.dev){
 // The observatory device: power-on glow and ground rings, the corrupted hologram, its collapse, then the star map.
 const v=M.dev,t=(v.age+=real);v.beatAge+=real;const on=['power','approach','recording','cut','map'].indexOf(v.beat);
 v.power=Math.min(1,v.power+real/1.4);if(v.beat==='recording')v.holo=Math.min(1,v.holo+real/.8);else if(v.beat==='cut'||v.beat==='map')v.holo=Math.max(0,v.holo-real/.35);
 v.cut=Math.max(0,v.cut-real*.9);if(v.beat==='map')v.map=Math.min(1,v.map+real/1.2);
 const g=v.g.clear(),ad=v.add.clear(),pw=v.power,pulse=.5+.5*Math.sin(t*3.1),x=v.x,y=v.y;
 // ground rings rolling out from the pedestal (the ruins answering)
 for(let n=0;n<3;n++){const q=((t*.45+n/3)%1);ad.lineStyle(2*(1-q),0x9b6cff,.45*pw*(1-q)).drawEllipse(x,v.foot,20+q*150,(20+q*150)*.42);}
 ad.lineStyle(0).beginFill(0x8f5cff,.16*pw*(.6+.4*pulse)).drawCircle(x,y,30).endFill().beginFill(0xc6a8ff,.5*pw*(.6+.4*pulse)).drawCircle(x,y,7).endFill().beginFill(0xffffff,.7*pw).drawCircle(x,y,2.4).endFill();
 if(v.holo>0){   // hologram: light cone up from the lens, a flickering projection with scanlines; never a face, never a name
  const h=v.holo,hy=y-100,fl=((t*17)%1)<.12?.35:1,jit=((t*61)%1-.5)*4*h;
  ad.beginFill(0x7fc8ff,.1*h).drawPolygon([x-5,y,x+5,y,x+44,hy+30,x-44,hy+30]).endFill();
  ad.beginFill(0x8fd0ff,.12*h*fl).drawEllipse(x+jit,hy,46,36).endFill();
  for(let k=-7;k<=7;k++){const ly=hy+k*4.6,w=Math.sqrt(Math.max(0,1-(k/8)**2))*44;if((k+Math.floor(t*9))%5===0)continue;ad.lineStyle(1.2,k%3?0x9fd8ff:0xd6b8ff,.5*h*fl).moveTo(x-w+jit,ly).lineTo(x+w+jit*(k%2?1:-1),ly);}
  ad.lineStyle(1.4,0xc8e8ff,.55*h*fl).drawCircle(x+jit,hy,22+2*Math.sin(t*5));ad.lineStyle(0);}
 if(v.cut>0){const c=v.cut;for(let k=0;k<26;k++){const sx=x+((k*53+Math.floor(t*40)*17)%110-55),sy=y-100+((k*31+Math.floor(t*40)*7)%80-40);ad.beginFill(k%2?0xffffff:0xff4a7a,.7*c).drawRect(sx,sy,3+k%4*3,1.5).endFill();}}
 if(v.map>0){const m=v.map,cy=y-104,tg=v.stars[6];
  ad.lineStyle(1,0xe6c477,.4*m);for(let k=0;k<v.stars.length-1;k++)if(k!==5)ad.moveTo(x+v.stars[k].x,cy+v.stars[k].y).lineTo(x+v.stars[k+1].x,cy+v.stars[k+1].y);
  ad.lineStyle(0);for(const st of v.stars)ad.beginFill(0xfff0c8,.85*m).drawCircle(x+st.x,cy+st.y,st.m).endFill();
  const r=8+4*Math.sin(t*4);ad.lineStyle(1.6,0xffd27a,.9*m).drawCircle(x+tg.x,cy+tg.y,r).lineStyle(0);
  // the direction the chart points: a dashed bearing toward the north-west, off this map
  for(let k=0;k<7;k++){const q=k/7,ex=x+tg.x-q*120*m,ey=cy+tg.y-q*70*m;ad.beginFill(0xffd27a,.6*m*(1-q)).drawCircle(ex,ey,1.6).endFill();}}
 // focus vignette (screen space), as the wisp scene does
 const [sx,sy]=toScreen(x,y-20),spot=M.spot.clear(),dark=Math.min(1,M.age/1.2)*.85;
 spot.beginFill(0x05030c,.45*dark).drawRect(0,0,W,H).beginHole().drawCircle(sx,sy,170*s).endHole().endFill();
 for(let n=1;n<=4;n++)spot.lineStyle(26*s,0x05030c,.1*dark*(n/4)).drawCircle(sx,sy,(170-n*24+12)*s);
 if(M.flashSoft){M.flashSoft=Math.max(0,M.flashSoft-real*2.5);spot.lineStyle(0).beginFill(0x9fd8ff,.16*M.flashSoft).drawRect(0,0,W,H).endFill();}
 void on;
}else if(M.stc||M.tr){
 // Station scenes (Stage 1-3): a focus vignette around the console; during the transition a hole over the crack that
 // closes, then black.
 const st=M.st,spot=M.spot.clear();
 if(M.stc){M.stc.age+=real;M.stc.beatAge+=real;const p=st?.con||st?.ring;if(p){const [sx,sy]=toScreen(p.x,p.y-30),dark=Math.min(1,M.stc.age/1.2)*.75;spot.beginFill(0x05030c,.42*dark).drawRect(0,0,W,H).beginHole().drawCircle(sx,sy,190*s).endHole().endFill();for(let n=1;n<=4;n++)spot.lineStyle(26*s,0x05030c,.1*dark*(n/4)).drawCircle(sx,sy,(190-n*24+12)*s);}}
 else{const tt=M.tr.age,T=def.Transition?.Seconds||9,p=st?.crackP,dark=Math.min(1,tt/1.5)*.55;
  if(p){const [sx,sy]=toScreen(p.x,p.y),r=Math.max(60,230-tt*18)*s;spot.beginFill(0x05030c,dark).drawRect(0,0,W,H).beginHole().drawCircle(sx,sy,r).endHole().endFill();}else spot.beginFill(0x05030c,dark).drawRect(0,0,W,H).endFill();
  const b=Math.max(0,Math.min(1,(tt-(T-2.6))/2.0));if(b>0)spot.lineStyle(0).beginFill(0x000000,b).drawRect(0,0,W,H).endFill();}
 if(M.flashSoft){M.flashSoft=Math.max(0,M.flashSoft-real*2.5);spot.lineStyle(0).beginFill(0x9b7aff,.16*M.flashSoft).drawRect(0,0,W,H).endFill();}
}else M.spot.clear();
// Intro scanner ping (lines with Scan: true): the signal's source on the map, screen space.
if(M.scan){M.scan.age+=real;const q=M.devicePoint(),sg=M.scanG||(M.scanG=(()=>{const g=new PIXI.Graphics();M.root.addChild(g);return g;})());sg.clear();
 const live=M.phase==='intro'&&M.lines?.[M.i]?.Scan;if(!live)M.scan.fade=Math.max(0,(M.scan.fade??1)-real*2);else M.scan.fade=1;
 if(q&&M.scan.fade>0){const [sx,sy]=toScreen(q.x,q.y),a=M.scan.fade;for(let n=0;n<3;n++){const k=((M.scan.age*.7+n/3)%1);sg.lineStyle(2*s*(1-k),0xb48cff,.8*a*(1-k)).drawCircle(sx,sy,(10+k*70)*s);}
  sg.lineStyle(1.5*s,0xe6c477,.9*a).moveTo(sx-14*s,sy).lineTo(sx-5*s,sy).moveTo(sx+5*s,sy).lineTo(sx+14*s,sy).moveTo(sx,sy-14*s).lineTo(sx,sy-5*s).moveTo(sx,sy+5*s).lineTo(sx,sy+14*s);}
 if(M.scan.fade<=0&&M.phase!=='intro'){sg.clear();}}
// ---------------------------------------------------------------- the transmission station (Stage 1-3): idle life, event cues, scenes
if(M.st){
 const st=M.st,t=(st.age+=real),g=st.g.clear(),ad=st.add.clear(),scr=st.scr.clear(),waveOn=sv.get('WaveActive').getAsBoolean(),TAU=Math.PI*2;
 const ease=(v,tg,rate)=>v+(tg-v)*Math.min(1,real*rate);
 st.power=ease(st.power,st.powerT,st.powerT>st.power?.9:1.1);st.console=ease(st.console,st.consoleT,3);st.holo=ease(st.holo,st.holoT,st.holoT?2.5:4);st.small=ease(st.small,st.smallT,1.2);
 st.glitch=Math.max(0,st.glitch-real*1.6);st.interf=Math.max(st.interfT*st.power,st.interf-real*.5);st.crack=Math.max(0,st.crack-real*.3);
 if(st.holo<.03&&!st.holoT&&st.lines.length)M.holoClear();
 // ending transition timeline: the camera moves to the crack, a pulse sinks into the ground, fade to black
 if(M.phase==='transition'&&M.tr){const tt=(M.tr.age+=real),T=def.Transition?.Seconds||9;
  if(st.crackP){const k=Math.max(0,Math.min(1,(tt-1.4)/3.2));st.focus={x:st.crackP.x,y:st.crackP.y,age:0,dur:1e9,zoom:1.75,fixed:k*k*(3-2*k)};}
  if(!M.tr.pulsed&&tt>4.6){M.tr.pulsed=true;scene.__audio?.play('EnergyPulse');st.crack=1;for(let n=0;n<4;n++)st.pulses.push({age:-n*.4,down:1,deep:1});}
  if(tt>=T)M.toClear();}
 // camera focus: a short, gentle ease toward a point (never while a wave is running, except in the scripted scenes)
 let cf=null;const fo=st.focus;
 if(fo&&!M.released){fo.age+=real;let k=fo.fixed!=null?fo.fixed:Math.min(1,fo.age/.7,Math.max(0,(fo.dur-fo.age)/.7));if(fo.fixed==null&&fo.age>=fo.dur)st.focus=null;
  if(waveOn&&!M.modal()&&M.phase!=='transition')k=0;if(k>0)cf={x:fo.x,y:fo.y,zoom:fo.zoom,k:fo.fixed!=null?k:k*.55};}
 scene.__cameraFocus=cf;M.stats.cameraFocus=Math.max(M.stats.cameraFocus||0,cf?cf.k:0);
 // the relay ring's signal core: a faint flicker while dead, a pulsing violet core, turning comm rings and signal waves when powered
 const R=st.ring;
 if(R){const pw=st.power,pulse=.5+.5*Math.sin(t*2.6),fl=((t*5.3)%1)<.07?.45:1;
  ad.beginFill(0x8f5cff,(.05+.24*pw)*(.6+.4*pulse)*fl).drawCircle(R.x,R.y,12+30*pw).endFill().beginFill(0xd8c4ff,(.22+.5*pw)*fl).drawCircle(R.x,R.y,2.5+4*pw).endFill();
  if(pw>.02){
   for(let n=0;n<2;n++){const rot=t*(n?.9:-.6),rx=26+n*13,ry=rx*.55;ad.lineStyle(1.3,n?0xb48cff:0x7fd0ff,.5*pw);for(let k=0;k<16;k++){if(k%4===3)continue;const a0=rot+k/16*TAU,a1=a0+TAU/16*.8;ad.moveTo(R.x+Math.cos(a0)*rx,R.y+Math.sin(a0)*ry).lineTo(R.x+Math.cos(a1)*rx,R.y+Math.sin(a1)*ry);}}
   for(let n=0;n<3;n++){const q=((t*.42+n/3)%1),w=30+q*R.size*.85;ad.lineStyle(2*(1-q),0x9b6cff,.36*pw*(1-q)).drawEllipse(R.x,R.y+R.size*.12,w,w*.42);}
   ad.lineStyle(0).beginFill(0x6a3cff,.07*pw).drawEllipse(R.x,R.y+R.size*.2,R.size*.42,R.size*.16).endFill();}
  if(st.small>.01){const sy=R.y+R.size*.24,p2=.6+.4*Math.sin(t*1.7);ad.beginFill(0xb48cff,.5*st.small*p2).drawCircle(R.x,sy,2.4).endFill().beginFill(0x8f5cff,.12*st.small*p2).drawCircle(R.x,sy,10).endFill();}
 }
 // the dish: turns a few degrees once (Event 2), then drifts very slowly; its feed lights up
 if(st.dishT){st.turn=Math.min(1,st.turn+real/2.2);st.dish=ease(st.dish,1,1.5);}
 if(st.dishObj&&st.turn>0){const e=st.turn*st.turn*(3-2*st.turn);st.dishObj.setAngle(st.dishAngle-7*e+Math.sin(t*.3)*1.2*e);}
 if(st.dishP&&st.dish>.01){const D=st.dishP,fl=.75+.25*Math.sin(t*9);ad.beginFill(0xffc27a,.55*st.dish*fl).drawCircle(D.x,D.y,3.5).endFill().beginFill(0xb48cff,.16*st.dish).drawCircle(D.x,D.y,15).endFill();}
 // the console screen and its hologram
 const C=st.con;
 if(C&&st.console>.01){const cv=st.console*(((t*11)%1)<.06?.5:1);ad.beginFill(0x7fb8ff,.3*cv).drawRoundedRect(C.x-20,C.y-7,40,14,3).endFill().beginFill(0x9b7aff,.1*cv).drawCircle(C.x,C.y,26).endFill();}
 st.holoC.visible=!!C&&st.holo>.01;
 if(C&&st.holo>.01){const h=st.holo,hx=C.x,hy=C.y-128,jit=st.glitch>0?((t*61)%1-.5)*8*st.glitch:0,fl=((t*17)%1)<.1?.55:1,pw=Math.max(88,...st.lines.map(x=>x.width/2+14)),ph=40;
  ad.beginFill(0x7fc8ff,.07*h).drawPolygon([C.x-6,C.y-4,C.x+6,C.y-4,hx+pw*.8,hy+ph,hx-pw*.8,hy+ph]).endFill();
  ad.beginFill(0x2a4a8a,.2*h*fl).drawRoundedRect(hx-pw+jit,hy-ph,pw*2,ph*2,6).endFill();
  ad.lineStyle(1.2,0x9fd8ff,.6*h*fl).drawRoundedRect(hx-pw+jit,hy-ph,pw*2,ph*2,6).lineStyle(0);
  for(let k=-8;k<=8;k++){if((k+Math.floor(t*8))%6===0)continue;ad.lineStyle(.8,0x9fd8ff,.12*h).moveTo(hx-pw+4+jit,hy+k*4.6).lineTo(hx+pw-4+jit,hy+k*4.6);}ad.lineStyle(0);
  const mode=st.mode,top=hy+(st.lines.length?6:0);
  if(mode==='signature'||mode==='data'){ad.lineStyle(1.4,mode==='data'?0xe6c477:0xc8a8ff,.8*h*fl);for(let k=0;k<=40;k++){const x=hx-pw+8+k*(pw*2-16)/40,y=top+12+Math.sin(k*.7+t*(mode==='data'?9:4))*7*Math.sin(k*.19+t)+(mode==='data'?((k*37+Math.floor(t*12)*11)%9-4):0);if(k===0)ad.moveTo(x+jit,y);else ad.lineTo(x+jit,y);}ad.lineStyle(0);}
  if(mode==='relay'||mode==='coord'||mode==='below'){ad.lineStyle(1.4,0xffd27a,.85*h).drawCircle(hx+jit,top+10,9).moveTo(hx-16+jit,top+10).lineTo(hx+16+jit,top+10).moveTo(hx+jit,top-6).lineTo(hx+jit,top+26).lineStyle(0);
   if(mode!=='relay'){ad.beginFill(0xffd27a,.85*h).drawPolygon([hx-6+jit,top+30,hx+6+jit,top+30,hx+jit,top+38]).endFill();}}
  st.lines.forEach((tx,i)=>{tx.__age+=real;tx.alpha=h*Math.min(1,tx.__age/.35)*fl;tx.position.set(hx+jit,hy-ph+12+i*14);});
  if(mode==='below'&&st.crackP){const K=st.crackP;for(let k=0;k<14;k++){const q=k/14,x=C.x+(K.x-C.x)*q,y=C.y+(K.y-C.y)*q;ad.beginFill(0xffd27a,.5*h*(1-q*.5)).drawCircle(x,y,1.4).endFill();}}
  if(st.glitch>0){for(let k=0;k<14;k++){const sx=hx+((k*53+Math.floor(t*40)*17)%(pw*2))-pw,sy=hy+((k*31+Math.floor(t*40)*7)%(ph*2))-ph;ad.beginFill(k%2?0xffffff:0xff4a7a,.6*st.glitch).drawRect(sx,sy,3+k%4*3,1.4).endFill();}}
 }
 // the glowing crack: pulses that sink into the ground (or, during the relay beat, climb to the ring)
 const K=st.crackP;
 if(K){const base=.12+.1*Math.sin(t*1.3)+.5*st.crack;ad.beginFill(0xff7a2a,.12*base).drawEllipse(K.x,K.y,K.size*.32,K.size*.1).endFill();
  st.pulses=st.pulses.filter(p=>{p.age+=real;if(p.age<0)return true;const q=p.age/(p.deep?2.2:1.6);if(q>=1)return false;
   if(p.up&&R){const x=K.x+(R.x-K.x)*q,y=K.y+(R.y-K.y)*q;ad.beginFill(0xb48cff,.7*(1-q*.6)).drawCircle(x,y,4+3*(1-q)).endFill().beginFill(0x8f5cff,.15*(1-q)).drawCircle(x,y,16).endFill();}
   else{const w=(K.size*.3)*(1-q*.8),dy=q*(p.deep?46:26);ad.lineStyle(2*(1-q),p.deep?0x9b6cff:0xffa04a,.6*(1-q)).drawEllipse(K.x,K.y+dy,w,w*.34).lineStyle(0);}
   return true;});
  // a few embers drift up off the fissure
  st.spawn+=real;if(st.spawn>.32){st.spawn=0;st.embers.push({x:K.x+(Math.random()-.5)*K.size*.5,y:K.y+(Math.random()-.5)*8,age:0});if(st.embers.length>14)st.embers.shift();}
 }
 st.embers=st.embers.filter(e=>{e.age+=real;if(e.age>1.8)return false;const q=e.age/1.8;ad.beginFill(0xffb060,.7*(1-q)).drawCircle(e.x+Math.sin(e.age*3)*3,e.y-q*26,1.1).endFill();return true;});
 // geothermal vent steam (normal blend, soft grey)
 for(const v of st.vents){v.acc=(v.acc||0)+real;if(v.acc>.55){v.acc=0;st.puffs.push({x:v.x+(Math.random()-.5)*8,y:v.y,age:0,vx:(Math.random()-.3)*6});if(st.puffs.length>24)st.puffs.shift();}}
 st.puffs=st.puffs.filter(p=>{p.age+=real;if(p.age>2.6)return false;const q=p.age/2.6;g.beginFill(0xcfc8c0,.13*Math.sin(q*Math.PI)).drawCircle(p.x+p.vx*p.age,p.y-p.age*16,5+q*14).endFill();return true;});
 // scanner pings
 st.pings=st.pings.filter(p=>{p.age+=real;if(p.age<0)return true;const q=p.age/1.2;if(q>=1)return false;ad.lineStyle(2*(1-q),p.c,.8*(1-q)).drawEllipse(p.x,p.y,8+q*(p.big?110:70),(8+q*(p.big?110:70))*.55).lineStyle(0);return true;});
 // electrical interference: faint static bars across the screen
 if(st.interf>.02){for(let k=0;k<6;k++){const y=((k*197+Math.floor(t*24)*61)%1000)/1000*H;scr.beginFill(k%2?0xb48cff:0xffffff,.035*st.interf).drawRect(0,y,mapW,1+((k*7)%3)*s).endFill();}}
}
if(run.level.Id==='1-1'&&!M.released&&M.victoryStarted){
 const actors=Object.values(M.actors),w=M.wisp;
 if(M.phase==='dissolve'&&w?.rupture>=1.8){M.clearWisp();M.stats.ending=true;M.say('ending',def.Ending);M.audioDuck(.45);}
 if(M.phase==='depart'&&M.cave.departed){M.phase='fade';M.fadeAge=0;}
 if(M.phase==='fade'){M.fadeAge+=real;if(M.fadeAge>=1.35)M.release();}
 if(!M.released)followCaveActors(scene,M,real,M.wisp);

}
// ---------------------------------------------------------------- drawing: title card, intro bands, stage clear
M.root.visible=!!M.phase||!!M.talk;
const hideText=()=>{for(const t of [M.kicker,M.title,M.sub,M.big,M.small])t.visible=false;};
hideText();
if(run.level.Id==='1-1'){
 if(!M.signalFX){M.signalFX=new PIXI.Graphics();M.root.addChildAt(M.signalFX,0);}
 const fx=M.signalFX.clear();
 if(M.detector){
  M.detectorAge+=real;const A=M.actors.Astra,[x,y]=toScreen(A.x+12,A.y-35),pulse=.5+.5*Math.sin(M.detectorAge*8);
  fx.lineStyle(1.5*s,0xd9c18b).beginFill(0x101526,.98).drawRoundedRect(x-13*s,y-18*s,26*s,36*s,3*s).endFill();
  for(let i=0;i<4;i++)fx.lineStyle(0).beginFill(0xb68cff,.65+.3*pulse).drawRect(x-9*s+i*5*s,y+11*s-(i+1)*5*s,3*s,(i+1)*5*s).endFill();
  for(let i=0;i<3;i++){const q=(M.detectorAge*.6+i/3)%1;fx.lineStyle(2*s,0x9b6cff,.5*(1-q)).drawCircle(x,y,(20+q*45)*s);}
 }
 if(M.lookSource&&!Object.values(M.actors).some(a=>a.path?.length)){
  const mouth=M.cave?.mouth;if(mouth)for(const a of Object.values(M.actors))a.face=calderaFacing(mouth.x-a.x,mouth.y-a.y);
 }
}
M.shade.clear();const outpost=scene.__outpost?.plan||M.director?.plan;if(['fade','gatherRecovery','boardRecovery'].includes(outpost?.phase))M.shade.beginFill(0x000000,Math.min(1,outpost.age/(outpost.phase==='fade'?1.2:.58))).drawRect(0,0,W,H).endFill();if(M.phase==='junctionFade')M.shade.beginFill(0x000000,Math.min(1,M.junction.fade/1.2)).drawRect(0,0,W,H).endFill();if(M.phase==='fade')M.shade.beginFill(0x000000,Math.min(1,M.fadeAge/1.2)).drawRect(0,0,W,H).endFill();
if(M.director?.plan.phase==='wake'&&outpost.age<.85)M.shade.beginFill(0x000000,1-outpost.age/.85).drawRect(0,0,W,H).endFill();
if(M.director?.plan.flash>0)M.shade.beginFill(0xb06cf0,.7*outpost.flash).drawRect(0,0,W,H).endFill();
const panelW=Math.min(860*s,mapW-32*s,awayRight?Math.max(480*s,mapW-hubS[0]-(M.hub.rx+40)*s):1e9),panelH=Math.max(150*s,110/display),px=awayRight?mapW-panelW-16*s:(mapW-panelW)/2,py=H-panelH-22*s;
if(M.phase==='card'||M.phase==='intro'||M.phase==='shield'){
 const a=M.phase==='card'?Math.max(0,Math.min(1,M.age/.4,(3.4-M.age)/.6)):Math.min(1,M.age/.4);
 if(M.phase==='card'&&M.age>3.4){M.phase='';M.startCard=false;}
 if(M.phase==='intro'||M.phase==='shield'){for(let n=0;n<8;n++)M.shade.beginFill(0x040310,.5*a*(1-n/8)).drawRect(0,n*H*.025,W,H*.025).endFill();M.shade.beginFill(0x040310,.45*a).drawRect(0,py-14*s,W,H-py+14*s).endFill();}
 if(M.phase==='intro'&&M.untitled)M.kicker.visible=M.title.visible=M.sub.visible=false;
 else if(M.phase){M.kicker.visible=M.title.visible=M.sub.visible=true;M.kicker.text=M.startCard?def.StartBanner:'MISSION '+run.level.Id+'   /   '+String(def.Category||'').toUpperCase();M.title.text=def.Title;M.sub.text=def.Subtitle||'';
  M.kicker.style.fontSize=f(11,8);M.title.style.fontSize=f(30,16);M.sub.style.fontSize=f(14,10);
  const cy=Math.max(H*.085,100*s);/* below the HUD buttons */M.kicker.position.set(mapW/2,cy-24*s);M.title.position.set(mapW/2,cy+4*s);M.sub.position.set(mapW/2,cy+32*s);for(const t of [M.kicker,M.title,M.sub])t.alpha=a;}
}
if(M.phase==='ending')M.shade.beginFill(0x040310,Math.min(.55,M.age*.6)).drawRect(0,0,W,H).endFill();
if(M.phase==='clear'){
 M.stageClear+=real;const t=M.stageClear,a=Math.min(1,t/.5);if(def.Transition&&M.stats.transition&&!M.stats.skipped)M.shade.beginFill(0x000000,1).drawRect(0,0,W,H).endFill();else M.shade.beginFill(0x040310,.6*a).drawRect(0,0,W,H).endFill();
 M.big.visible=M.small.visible=true;M.big.text=def.StageClear||'STAGE CLEAR';M.small.text=def.Secured||'';M.big.style.fontSize=f(46,22);M.small.style.fontSize=f(17,11);
 M.big.style.wordWrap=M.small.style.wordWrap=true;M.big.style.wordWrapWidth=M.small.style.wordWrapWidth=W-40*s;
 M.big.position.set(W/2,H*.42);M.small.position.set(W/2,H*.42+50*s);M.big.alpha=a;M.small.alpha=Math.min(1,Math.max(0,(t-.4)/.5));
 const o=M.fx.clear(),hw=Math.min(W*.4,260*s)*a;o.lineStyle(Math.max(1,1.2*s),0xc9a45e,.9*a).moveTo(W/2-hw,H*.42+28*s).lineTo(W/2+hw,H*.42+28*s);

 if(run.level.Id!=='1-1'&&M.stageClear>=3.2)M.release();
}else M.fx.clear();
// ---------------------------------------------------------------- dialogue panels and input
const buttons=[];
const talking=M.talk&&M.d.root.visible,story=M.d.root.visible&&M.lines&&['intro','shield','cinematic','ending'].includes(M.phase);
if(story){
 d.update(real);d.layout(px,py,panelW,panelH,s,display,true);
 if(M.wisp||M.phase==='ending'){
  const subjects=[...Object.values(M.actors||{}),...(M.wisp?[M.wisp]:[])];
  const overlaps=subjects.some(q=>{const [x,y]=toScreen(q.x,q.y);return x>=d.rect.x-32*s&&x<=d.rect.x+d.rect.w+32*s&&y>=d.rect.y-16*s&&y<=d.rect.y+d.rect.h+80*s;});
  if(overlaps)d.layout(px,76*s+d.rect.h-panelH,panelW,panelH,s,display,true);
 }
 buttons.push(d.next,d.skip,{id:'story_panel',hit:(x,y)=>x>=d.rect.x&&x<d.rect.x+d.rect.w&&y>=d.rect.y&&y<d.rect.y+d.rect.h});}
else if(talking){const tw=Math.min(620*s,mapW-32*s,awayRight?Math.max(420*s,mapW-hubS[0]-(M.hub.rx+40)*s):1e9),th=Math.max(128*s,96/display);d.update(real);d.layout(awayRight?mapW-tw-14*s:14*s,H-th-14*s,tw,th,s,display,true);buttons.push(d.next,d.skip,{id:'story_panel',hit:(x,y)=>x>=d.rect.x&&x<d.rect.x+d.rect.w&&y>=d.rect.y&&y<d.rect.y+d.rect.h});}
M.skip.visible=M.phase==='outpostAction'||(run.level.Id==='1-2'?['junctionWalk','junctionExit','junctionFade'].includes(M.phase):run.level.Id==='1-1'?['approach','dissolve','depart','fade'].includes(M.phase):M.phase==='cinematic'||M.phase==='ending'||M.phase==='transition');M.skip.container.visible=M.skip.visible;if(M.skip.visible){u.place(M.skip,mapW-90*s,48*s,140*s,Math.max(32*s,22/display),f(12,9));buttons.push(M.skip);}
if(M.phase==='clear'&&run.level.Id==='1-1'){u.place(M.skip,W/2,H*.42+102*s,140*s,Math.max(32*s,22/display),f(12,9));M.skip.text.text='NEXT';M.skip.visible=true;buttons.push(M.skip);}else{M.skip.text.text='SKIP';if(M.phase==='clear')buttons.push({id:'story_clear',hit:()=>true});}
const act=buttons.length?u.input(buttons):'';if(d.root.visible)d.paint(u.hover);if(M.skip.visible)u.paint(M.skip,u.hover===M.skip.id);
const heldKey=gdjs.evtTools.input.isKeyPressed(scene,'Space')||gdjs.evtTools.input.isKeyPressed(scene,'Return');
const key=(story||M.phase==='clear')&&!M.keyHeld&&(gdjs.evtTools.input.wasKeyJustPressed(scene,'Space')||gdjs.evtTools.input.wasKeyJustPressed(scene,'Return'));
M.keyHeld=heldKey;
if(M.director&&(act==='story_skip'||act==='story_scene_skip'))M.director.skip();
else if(scene.__outpost?.plan&&(act==='story_skip'||act==='story_scene_skip'))scene.__outpost.skip();
else if(M.junction&&(act==='story_skip'||act==='story_scene_skip'))M.junction.skip();
else if(run.level.Id==='1-1'&&M.victoryStarted&&(act==='story_skip'||act==='story_scene_skip')&&M.phase!=='clear'){
 M.stats.skipped=true;finishCaveDeparture(M);M.release();
}
else if(M.phase==='clear'&&(act==='story_scene_skip'||key||act==='story_clear'))M.release();
else if(act==='story_scene_skip'){M.stats.skipped=true;if(run.level.Id==='1-1')M.release();else M.toClear();}
else if(story){
 const auto=!M.director&&!['1-1','1-2','1-3','1-4','1-5'].includes(run.level.Id)&&M.phase==='cinematic'&&!d.typing()&&M.lineAge-d.full().length/46>3;
 if(act==='story_skip'){if(M.phase==='intro'||M.phase==='shield'){M.shieldOn=true;M.afterIntro();M.d.root.visible=false;M.startRefinery();}else{M.stats.skipped=true;if(run.level.Id==='1-1')M.release();else M.toClear();}}
 else if(act==='story_next'||act==='story_panel'||key||auto){
 if(['1-1','1-2'].includes(run.level.Id)&&Object.values(M.actors).some(a=>a.path?.length))return;
 if(run.level.Id==='1-1'&&!d.typing()&&M.pendingApproach){M.pendingApproach=false;let lead=null;for(const a of Object.values(M.actors)){a.path=M.planWalk.route(a,a.approachGoal,lead);lead=a.path.at(-1)||a;}M.phase='approach';M.d.root.visible=false;M.i++;d.set(M.lines[M.i]);return;}
 if(run.level.Id==='1-1'&&!d.typing()&&M.pendingRupture){M.pendingRupture=false;M.beat('rupture');M.phase='dissolve';M.d.root.visible=false;return;}
 if(d.typing())d.finishTyping();else if(++M.i>=M.lines.length)M.next();else{d.set(M.lines[M.i]);M.onLine(M.lines[M.i]);}}
}else if(talking){
 if(act==='story_skip')M.endTalk();
 else if(act==='story_next'||act==='story_panel'){if(d.typing())d.finishTyping();else if(++M.talk.i>=M.talk.lines.length)M.endTalk();else d.set(M.talk.lines[M.talk.i]);}
}


function calderaFacing(dx,dy){
 return Math.abs(dx)>Math.abs(dy)?(dx>0?'Right':'Left'):(dy>0?'Down':'Up');
}

// The frozen field supplies exactly the live placement footprints. The hidden finish
// marker and its own shield are traversable by the two inhabitants of that shield.
function calderaWalkable(scene,wisp,{doorway=false}={}){
 const p=scene.__freePlacement,{left,right,top,bottom}=scene.__chapterMap.config.Surface;
 const radius=12,cell=22,cols=Math.ceil((right-left)/cell),rows=Math.ceil((bottom-top)/cell);
 p.refresh();
 const obstacles=p.blockers.filter(b=>{
  const owner=b.owner;
  return !(p.extraBlockers||[]).includes(b)&&!(owner?.getName()==='BaseMarker'&&owner.isHidden())&&
   !(doorway&&(owner?.getName()==='SpawnMarker'||owner?.getVariables().get('Kind').getAsString()==='RouteSpawn'));
 });
 for(const o of p.towers()){const [x,y]=p.center(o);obstacles.push({x,y,r:p.radius(o)});}
 obstacles.push({x:wisp.x,y:wisp.y,r:32});
 for(const poly of scene.__islandRockRegions||[]){
  const x=poly[0][0],y=poly[0][1],r=Math.max(...poly.map(q=>Math.hypot(q[0]-x,q[1]-y)));
  obstacles.push({x,y,r,poly,margin:0});
 }
 // Segment checks use samples no more than four units apart. Two extra units of
 // clearance cover the entire swept foot disc between samples, including corners.
 const safe=(x,y)=>{
  const r=radius+2;
  if(x<left+r||x>right-r||y<top+r||y>bottom-r)return false;
  for(const b of obstacles){
   if(Math.abs(x-b.x)>r+b.r||Math.abs(y-b.y)>r+b.r)continue;
   if(b.poly?p.polygon(x,y,r+(b.margin||0),b.poly):Math.hypot(x-b.x,y-b.y)<=r+b.r)return false;
  }
  return true;
 };
 const segment=(a,b)=>{
  const n=Math.max(1,Math.ceil(Math.hypot(b.x-a.x,b.y-a.y)/4));
  for(let i=0;i<=n;i++)if(!safe(a.x+(b.x-a.x)*i/n,a.y+(b.y-a.y)*i/n))return false;
  return true;
 };
 const point=i=>({x:left+(i%cols+.5)*cell,y:top+(Math.floor(i/cols)+.5)*cell});
 const route=(start,goal,lead)=>{
  const spaced=q=>!lead||Math.hypot(q.x-lead.x,q.y-lead.y)>=36;
  if(spaced(goal)&&segment(start,goal))return [goal];
  const parent=new Int32Array(rows*cols).fill(-2),queue=[];
  let best=-1,score=spaced(start)?Math.hypot(start.x-goal.x,start.y-goal.y):Infinity,join=false;
  const visit=(i,from,a)=>{
   if(i<0||i>=parent.length||parent[i]!==-2)return;
   const b=point(i);if(!segment(a,b))return;
   parent[i]=from;queue.push(i);
  };
  const sx=Math.floor((start.x-left)/cell),sy=Math.floor((start.y-top)/cell);
  for(let y=Math.max(0,sy-1);y<=Math.min(rows-1,sy+1);y++)
   for(let x=Math.max(0,sx-1);x<=Math.min(cols-1,sx+1);x++)visit(y*cols+x,-1,start);
  for(let k=0;k<queue.length;k++){
   const i=queue[k],q=point(i),d=Math.hypot(q.x-goal.x,q.y-goal.y);
   if(spaced(goal)&&d<2*cell&&segment(q,goal)){best=i;join=true;break;}
   if(spaced(q)&&d<score){score=d;best=i;}
   if(i%cols>0)visit(i-1,i,q);if(i%cols<cols-1)visit(i+1,i,q);
   visit(i-cols,i,q);visit(i+cols,i,q);
  }
  const path=join?[goal]:[];
  for(let i=best;i>=0;i=parent[i])path.push(point(i));
  path.reverse();
  const smooth=[];let a=start;
  for(let i=0;i<path.length;){let j=i;while(j+1<path.length&&segment(a,path[j+1]))j++;a=path[j];smooth.push(a);i=j+1;}
  return smooth;
 };
 return {route,segment,safe};
}

function cavePassage(scene){
 const [first,next]=scene.__chapterMap.config.Points;
 const length=Math.hypot(next.X-first.X,next.Y-first.Y)||1;
 const direction={x:(next.X-first.X)/length,y:(next.Y-first.Y)/length};
 const mouth={x:first.X,y:first.Y};
 const at=offset=>({x:mouth.x+direction.x*offset,y:mouth.y+direction.y*offset});
 return {scene,mouth,direction,at,inside:at(-36)};
}

function cavePath(cave){
 const empty={x:-10000,y:-10000},nav=calderaWalkable(cave.scene,empty);
 const passage=calderaWalkable(cave.scene,empty,{doorway:true});
 // The only collision exception is the entrance decoration and marker on the
 // short, straight tunnel aligned with the existing Spawn lane.
 for(let offset=60;offset<=240;offset+=8){
  const outside=cave.at(offset);
  if(nav.safe(outside.x,outside.y)&&passage.segment(outside,cave.inside))return {nav,outside};
 }
 return {nav,outside:null};
}

function moveCaveActor(actor,dt){
 actor.delay=Math.max(0,(actor.delay||0)-dt);
 if(actor.delay||!actor.path.length)return;
 const next=actor.path[0],dx=next.x-actor.x,dy=next.y-actor.y,distance=Math.hypot(dx,dy);
 const step=dt*(actor.name==='Warden'?170:161);
 actor.tx=next.x;actor.ty=next.y;actor.face=calderaFacing(dx,dy);
 if(distance<=step){actor.x=next.x;actor.y=next.y;actor.path.shift();}
 else{actor.x+=dx*step/distance;actor.y+=dy*step/distance;}
}

function caveVisibility(cave,actor){
 const depth=(actor.x-cave.mouth.x)*cave.direction.x+(actor.y-cave.mouth.y)*cave.direction.y;
 actor.caveAlpha=Math.max(0,Math.min(1,(depth+36)/44));
}

function startCaveDeparture(M){
 const cave=M.cave,{nav,outside}=cavePath(cave);
 cave.outside=outside;cave.departed=false;
 const {Warden,Astra}=M.actors;
 for(const a of [Warden,Astra]){
  a.path=outside?nav.route(a,outside):[];
  a.delay=a===Astra?.58:0;
  a.caveCrossing=false;
 }
}

function advanceCaveDeparture(M,dt){
 const cave=M.cave,{Warden,Astra}=M.actors;
 if(!cave.outside)return;
 for(const a of [Warden,Astra]){
  const atDoor=Math.hypot(a.x-cave.outside.x,a.y-cave.outside.y)<1;
  if(!a.caveCrossing&&!a.path.length&&atDoor&&(a===Warden||Warden.caveAlpha===0)){
   a.path=[cave.inside];a.caveCrossing=true;
  }
  moveCaveActor(a,dt);
  if(a.caveCrossing)caveVisibility(cave,a);
 }
 cave.departed=Warden.caveAlpha===0&&Astra.caveAlpha===0;
}

function finishCaveDeparture(M){
 M.stopWalk();M.pendingApproach=M.pendingRupture=false;
 for(const a of Object.values(M.actors)){
  const {x,y}=M.cave.inside;
  a.x=a.tx=x;a.y=a.ty=y;a.delay=0;a.hop=0;a.caveAlpha=0;
  a.face=calderaFacing(-M.cave.direction.x,-M.cave.direction.y);
  a.sprite.position.set(x,y);a.sprite.visible=false;a.shadow.clear();
 }
 M.cave.departed=true;
}

function followCaveActors(scene,M,dt,subject=null,shake=0,actors=Object.values(M.actors)){
 const subjects=actors.filter(a=>a.caveAlpha!==0);
 if(!subjects.length)subjects.push(M.cave?.mouth||M.hub);
 if(subject)subjects.push(subject);
 const x=(Math.min(...subjects.map(a=>a.x))+Math.max(...subjects.map(a=>a.x)))/2;
 const y=(Math.min(...subjects.map(a=>a.y))+Math.max(...subjects.map(a=>a.y)))/2-28;
 const camera=M.caveCamera||(M.caveCamera={x,y,k:0});
 const ease=1-Math.exp(-dt*5);
 camera.x+=(x-camera.x)*ease;camera.y+=(y-camera.y)*ease;
 camera.k+=(1-camera.k)*ease;
 scene.__cameraFocus={x:camera.x,y:camera.y,shakeX:Math.sin((M.junction?.age||M.age)*83)*shake*18,shakeY:Math.cos((M.junction?.age||M.age)*71)*shake*13,
  k:camera.k,subjects,cave:true,reach:M.cameraReach||0,dialogue:M.d.root.visible};
}

function configureSignalJunction(M,scene,run,kit,C){
 const J=M.junction={percent:0,started:false,completed:false,shake:0,age:0,ready:false};
 const {Warden,Astra}=M.actors,actors=[Warden,Astra],surface=scene.__chapterMap.config.Surface;
 const cave=M.cave=cavePassage(scene),{nav,outside}=cavePath(cave);
 J.nav=nav;J.entry=cave.mouth;J.device=M.devicePoint?.()||{x:M.hub.x,y:M.hub.y-90};
 const point=J.device;
 J.fx=new PIXI.Graphics();scene.getLayer('').getRenderer().getRendererObject().addChild(J.fx);J.fx.zIndex=30000;
 J.card=new PIXI.Container();J.card.visible=false;M.u.root.addChild(J.card);
 J.hudPanel=new PIXI.Graphics();
 J.hud=new PIXI.Text('',{fontFamily:kit.SERIF,fontSize:13,fill:'#e7dbff',letterSpacing:1});
 J.hud.anchor.set(.5);J.hud.__i18nRaw=true;J.card.addChild(J.hudPanel,J.hud);
 const safeNear=(goal,other)=>{
  let best=null,distance=Infinity;
  for(let y=surface.top+16;y<surface.bottom-16;y+=18)for(let x=surface.left+16;x<surface.right-16;x+=18){
   const d=Math.hypot(x-goal.x,y-goal.y);
   if(d<distance&&(!other||Math.hypot(x-other.x,y-other.y)>36)&&nav.safe(x,y)){
    best={x,y};distance=d;
   }
  }
  return best;
 };
 J.home={Warden:safeNear({x:Warden.hx,y:Warden.hy})};
 J.home.Astra=safeNear({x:point.x-25,y:(point.foot??point.y)+38},J.home.Warden);
 const setHome=a=>{
  const {x,y}=J.home[a.name];
  a.x=a.tx=a.hx=x;a.y=a.ty=a.hy=y;a.caveAlpha=1;
  a.face=a.name==='Astra'?calderaFacing(point.x-x,point.y-y):a.home;
  a.delay=0;a.hop=0;a.sprite.position.set(x,y);a.sprite.alpha=1;a.sprite.visible=true;
 };
 for(const a of actors){
  const home=J.home[a.name];a.hx=home.x;a.hy=home.y;
  a.x=a.tx=cave.inside.x;a.y=a.ty=cave.inside.y;a.caveAlpha=0;
  a.path=outside?[outside,...nav.route(outside,home)]:[];
  a.delay=a===Astra?.62:0;
 }
 const modal=M.modal,onLine=M.onLine,next=M.next,release=M.release,dispose=M.dispose;
 M.d.caldera=true;M.phase='junctionWalk';M.d.root.visible=false;M.shieldOn=false;
 M.modal=()=>modal()||['junctionWalk','junctionExit','junctionFade'].includes(M.phase);
 M.onLine=line=>{
  onLine(line);if(!line)return;J.cue=line.Beat||'';
  const audio=scene.__audio;
  if(J.cue==='scanner'||J.cue==='panel')audio?.play('ScannerDetection');
  if(J.cue==='spawn'){J.spawnCue=1;audio?.play('StoryChime');}
  if(J.cue==='saved'){
   J.quakeAge=0;J.tremor=true;J.dataClosed=true;
   audio?.play('Tremor');
  }
  if(J.cue==='steady'&&J.quakeAge<2.6){
   J.quakeAge=Math.max(1.25,J.quakeAge);Warden.hop=.24;Astra.hop=.36;
   Warden.face=calderaFacing(Astra.x-Warden.x,Astra.y-Warden.y);
  }
  if(M.phase==='cinematic'||M.phase==='ending')audio?.play('Ember'+line.Speaker);
  if(J.cue==='close')J.dataClosed=true;
 };
 const stopEffects=()=>{
  J.shake=0;J.quakeAge=null;J.spawnCue=0;J.cue='';J.fx.clear();M.caveCamera=null;scene.__cameraFocus=null;
  for(const voice of scene.__audio?.voices||[])if(['CoreRupture','CoreInstability','ScannerDetection','SignalTransmission','Tremor','MetalCollapse','EmberWarden','EmberAstra'].includes(voice.key)){
   voice.sound?.stop();voice.end=scene.__audio.now;
  }
 };
 J.enable=(skipped=false)=>{
  if(J.ready||M.released)return;
  M.stopWalk();if(skipped)for(const a of actors)setHome(a);
  stopEffects();M.phase='';M.lines=null;M.d.root.visible=false;
  M.shieldOn=true;J.ready=true;J.percent=0;
 };
 M.next=()=>{
  if(M.phase==='intro'){M.say('shield',M.def.Shield);return;}
  if(M.phase==='shield'){J.enable();return;}
  if(M.phase==='cinematic'){M.stats.ending=true;M.say('ending',M.def.Ending);return;}
  if(M.phase==='ending'){
   M.phase='junctionExit';M.d.root.visible=false;
   startCaveDeparture(M);return;
  }
  next();
 };
 M.startJunction=()=>{
  J.percent=100;J.completed=true;J.started=true;M.stats.cinematic=true;
  M.say('cinematic',M.def.Cinematic);M.audioDuck(.4);
 };
 M.release=()=>{
  if(M.released)return;
  if(run.finished){C.complete(run);M.unlock();}
  J.ready=false;J.card.visible=J.hud.visible=false;J.hudPanel.clear();
  stopEffects();M.stopWalk();M.lines=null;
  scene.getSoundManager().getSoundOnChannel(1078)?.stop();release();
 };
 J.skip=()=>{
  M.stats.skipped=true;
  if(run.finished){finishCaveDeparture(M);M.release();}
  else J.enable(true);
 };
 M.dispose=()=>{J.fx.destroy();J.card.destroy({children:true});dispose();};
 J.tick=(dt,W,H,s,mapW)=>{
  J.age+=dt;
  const v=scene.getVariables(),wave=v.get('Wave').getAsNumber(),rewarded=v.get('LastRewardedWave').getAsNumber();
  if(J.ready&&wave>0)J.started=true;
  if(!J.completed)J.percent=J.started?Math.max(0,Math.min(99,Math.floor(rewarded/run.level.Waves.length*100))):0;
  if(M.phase==='junctionWalk'){
   for(const a of actors){moveCaveActor(a,dt);caveVisibility(cave,a);}
   if(outside&&actors.every(a=>Math.hypot(a.x-a.hx,a.y-a.hy)<1&&!a.path.length)){
    for(const a of actors)a.face=calderaFacing(point.x-a.x,point.y-a.y);
    M.say('intro',M.def.Lines);
   }
  }
  if(M.phase==='junctionExit'){
   advanceCaveDeparture(M,dt);
   if(cave.departed){M.phase='junctionFade';J.fade=0;}
  }
  if(M.phase==='junctionFade'){J.fade+=dt;if(J.fade>=1.35)M.release();}
  if(J.quakeAge!=null){
   const previous=J.quakeAge;J.quakeAge+=dt;
   const age=J.quakeAge;
   if(previous<.52&&age>=.52){scene.__audio?.play('MetalCollapse');Warden.hop=.35;Astra.hop=.64;}
   J.shake=age<.76?age/.76:Math.max(0,1-(age-.76)/2.1);
   if(age>=2.86)J.quakeAge=null;
  }
  if(M.modal()&&!M.released)followCaveActors(scene,M,dt,null,J.shake);
  const g=J.fx.clear(),pulse=.5+.5*Math.sin(J.age*(2+J.percent/15));
  if(!M.released){
   g.beginFill(0x9a55ff,.12+pulse*.14).drawCircle(point.x,point.y,25+pulse*10).endFill();
   if(J.started&&!J.dataClosed||['data','panel','scanner'].includes(J.cue)){
    g.lineStyle(1,0xb99aff,.8).beginFill(0x121329,.7).drawRoundedRect(point.x-42,point.y-82,84,48,4).endFill();
    for(let i=0;i<6;i++)g.lineStyle(1,0xb99aff,.5).moveTo(point.x-34,point.y-72+i*6).lineTo(point.x-34+(Math.sin(J.age*2+i)+1)*25,point.y-72+i*6);
   }
   if(J.spawnCue>0){
    J.spawnCue=Math.max(0,J.spawnCue-dt);
    for(let i=0;i<4;i++)g.beginFill(0x9b67ff,.4*J.spawnCue).drawCircle(cave.mouth.x+i*18,cave.mouth.y+Math.sin(J.age+i)*16,4).endFill();
   }
   if(J.shake>0){
    for(const sign of [-1,1]){
     const flicker=.5+.5*Math.sin(J.age*19+sign);
     g.lineStyle(3,0xb76dff,(.40+.45*flicker)*J.shake)
      .moveTo(point.x+sign*18,point.y+17).lineTo(point.x+sign*43,point.y+43)
      .lineTo(point.x+sign*65,point.y+39).lineTo(point.x+sign*113,point.y+63);
     g.lineStyle(0).beginFill(0xccb3a9,.19*J.shake).drawEllipse(point.x+sign*62,point.y+52,14+15*flicker,8).endFill();
    }
    for(let i=0;i<12;i++){
     const t=(J.age*.9+i/12)%1;
     g.beginFill(i%2?0x4d3b51:0xac79ff,.7*(1-t)*J.shake).drawCircle(point.x+Math.sin(i*17)*60,point.y-65+t*100,2+i%3).endFill();
    }
   }
  }
  J.card.visible=J.hud.visible=J.ready&&!M.released&&!['junctionExit','junctionFade'].includes(M.phase);
  J.hudPanel.clear();if(!J.card.visible)return;
  const area=scene.__towerShopUI?.gameArea;
  const right=area?.right||mapW,ui=scene.getLayer('UI'),hud=scene.getObjects('HUDPanel')[0];
  const hudBottom=hud?ui.convertInverseCoords(hud.getX(),hud.getY()+hud.getHeight(),0,[0,0])[1]:50*s;
  const audio=scene.__audio?.geometry?.().button,dev=scene.__devCheats?.g?.button;
  const game=scene.getGame(),{display}=run.screen(),inset=Math.max(12*s,8/display);
  const width=Math.min(Math.max(244*s,192/display),right-2*inset);
  J.hud.text=game.__i18n.t('story.download',{percent:J.percent});
  const label=game.__typography.fit(J.hud,'numeric',{size:13,width:width-2*inset,scale:s,display,rows:2});
  const barHeight=Math.max(5*s,3/display),barY=label.height+1.5*inset,height=barY+barHeight+inset*.65;
  const y=Math.max(hudBottom,audio?audio.y+audio.h:0,dev?dev.y+dev.h:0)+8*s;
  J.cardRect={x:(right-width)/2,y,w:width,h:height};
  J.card.position.set(J.cardRect.x,y);
  J.hud.position.set(width/2,inset+label.height/2);
  const barWidth=width-inset*2,fill=barWidth*J.percent/100;
  const plate=J.hudPanel;
  plate.lineStyle(s,0xc5a171,.95).beginFill(0x100d24,.94).drawRoundedRect(0,0,width,height,5*s).endFill();
  plate.lineStyle(0).beginFill(0x302640).drawRoundedRect(inset,barY,barWidth,barHeight,2*s).endFill();
  if(fill>0)plate.beginFill(0xbca0f0,.83+.13*pulse).drawRoundedRect(inset,barY,fill,barHeight,2*s).endFill();
 };
}
