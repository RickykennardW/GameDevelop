if(runtimeScene.__pauseUI?.frameBlocked)return; // Pause preserves the current owner and input state.
// Campaign story director (scene.__missionStory), THE LAST STARLIGHT. Data: CampaignConfig.Story (tools/story-config.json),
// Scenes['Mission<id>']; only stages that have a scene get a story (today: Stage 1-1, "The Caldera Signal").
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
 M.modal=()=>['intro','shield','approach','cinematic','ending','clear'].includes(M.phase);
 M.holding=()=>run.finished&&!M.released&&(M.victoryStarted||(run.validVictory?.()??true));
 M.over=r=>!!r&&M.mx>=r.x&&M.mx<r.x+r.w&&M.my>=r.y&&M.my<r.y+r.h;
 // The non-blocking Refinery talk panel and its buttons own the clicks that land on them.
 M.consumes=()=>!!M.talk&&M.d.root.visible&&M.over(M.d.rect);
 M.say=(phase,lines)=>{M.phase=phase;M.lines=lines;M.i=0;M.age=0;M.lineAge=0;M.d.root.visible=!!lines?.length;if(lines?.length)M.d.set(lines[0]);M.log.push(phase);M.onLine(lines?.[0]);};
 M.onLine=line=>{M.lineAge=0;if(!line)return;if(line.ShieldOn&&!M.shieldOn){M.shieldOn=true;M.shieldFade=0;scene.__audio?.play('ShieldActivate');}if(line.Beat&&M.wisp)M.beat(line.Beat);};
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
  const hx=end.X+ux*84,hy=end.Y+uy*84+20;M.hub={x:hx,y:hy,cx:hx,cy:hy-46,rx:80,ry:78,ux,uy};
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
  if(!wm||!run.started.has(level.Waves.length)||wm.index<wm.queue.length||e.__devDummy===e.getUniqueId()||
     scene.getObjects('Enemy').length!==1||sv.get('Lives').getAsNumber()<=0)return false;
  M.finalWisp={x:e.getCenterXInScene(),y:e.getCenterYInScene(),w:48*scene.__worldStyle.enemy*(scene.__worldStyle.enemyVisualMultiplier||1),dir:e.getVariables().get('Facing').getAsString()};
  return true;
 };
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
  M.stats.cinematic=true;
  M.say('approach',null);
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
   actor.path=nav.route(actor,goal,front?null:lead);actor.delay=front?0:.38;
   lead=actor.path.at(-1)||actor;
  }
 };
 M.beat=b=>{const w=M.wisp;if(!w||w.beat===b)return;w.beat=b;w.beatAge=0;const a=scene.__audio;
  if(b==='voice'){a?.play('SignalCorruption');M.audioDuck(.18);a?.play('SignalTransmission');}
  else if(b==='gaze'){M.audioDuck(0);if(M.actors){const target=M.actors.Astra;w.dir=calderaFacing(target.x-w.x,target.y-w.y);target.hop=1;}a?.play('CoreInstability');}
  else if(b==='rupture'){a?.play('CoreRupture');w.rupture=0;for(let k=0;k<46;k++){const ang=k*2.399,sp=40+(k*53%90);w.parts.push({x:w.x,y:w.y,vx:Math.cos(ang)*sp,vy:Math.sin(ang)*sp*.8-20,age:0,max:.9+(k%7)*.12,c:k%3?0x2a0f3d:0x9b5cff,r:1.6+(k%4)*.7});}M.flashSoft=1;}
  else if(b==='after'){M.audioDuck(.45);a?.play('EnergyDissipate');if(M.actors)M.actors.Astra.hop=.6;}
 };
 M.clearWisp=()=>{if(M.wisp){M.wisp.c.destroy({children:true});M.wisp=null;}};
 M.stopWalk=()=>{for(const a of Object.values(M.actors||{})){a.path=[];a.tx=a.x;a.ty=a.y;}};
 M.toClear=()=>{M.stopWalk();M.planWalk=null;M.clearWisp();M.audioDuck(1);M.say('clear',null);M.d.root.visible=false;M.stageClear=0;M.stats.clear=true;scene.__audio?.play('StoryChime');};
 M.release=()=>{M.clearWisp();M.audioDuck(1);M.phase='';M.released=true;M.state='STAGE_CLEAR_DISPLAYED';M.d.root.visible=false;M.skip.visible=false;M.root.visible=false;};
 M.next=()=>{
  if(M.phase==='intro'){if(M.field&&def.Shield?.length){M.say('shield',def.Shield);return;}M.phase='';M.d.root.visible=false;M.startRefinery();return;}
  if(M.phase==='shield'){M.phase='';M.d.root.visible=false;M.shieldOn=true;M.startRefinery();return;}
  if(M.phase==='cinematic'){M.clearWisp();M.audioDuck(1);if(def.Ending?.length){M.stats.ending=true;M.say('ending',def.Ending);if(M.actors){const {Warden,Astra}=M.actors;Warden.face=calderaFacing(Astra.x-Warden.x,Astra.y-Warden.y);Astra.face=calderaFacing(Warden.x-Astra.x,Warden.y-Astra.y);}return;}M.toClear();return;}
  if(M.phase==='ending'){M.toClear();return;}
  M.release();
 };
 M.dispose=()=>{M.clearWisp();if(M.ambOn)scene.getSoundManager().getSoundOnChannel(1078)?.stop();for(const a of Object.values(M.actors||{})){a.sprite.destroy();a.shadow.destroy();}M.domeBack?.destroy();M.domeFront?.destroy();M.guide?.destroy();if(scene.__audio)scene.__audio.storyDuckTarget=1;};
 if(!gdjs.__missionStoryCallbacks){gdjs.__missionStoryCallbacks=true;gdjs.callbacksRuntimeSceneUnloading.push(s=>s.__missionStory?.dispose?.());}
 // Owners that run later in the frame (Discovery toast, Archives, Fusion) can open after the comms were drawn: hide
 // the comms in that same frame so the two never share the screen.
 if(!gdjs.__missionStoryPostEvents){gdjs.__missionStoryPostEvents=true;gdjs.registerRuntimeScenePostEventsCallback(s=>{const m=s.__missionStory;if(!m?.c||m.none)return;const v=s.getVariables();
  if(m.c.visible&&(s.__monsterDiscovery?.active||v.get('IndexOpen').getAsBoolean()||v.get('FusionActive').getAsBoolean()))m.c.visible=false;});}
 M.guide=new PIXI.Graphics();M.guide.zIndex=28980;worldRoot.addChild(M.guide);
 if(sealed&&!C.introShown.has(level.Id)){C.introShown.add(level.Id);M.say('intro',def.Lines);}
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
// ---------------------------------------------------------------- music duck (story beats), eased; the mixer keeps the player's volume settings
{const a=scene.__audio;if(a){const t=a.storyDuckTarget??1;a.storyDuck=(a.storyDuck??1)+(t-(a.storyDuck??1))*Math.min(1,real*(t<(a.storyDuck??1)?1.6:.9));}}
// ---------------------------------------------------------------- field presentation
if(M.field){
 if(!M.blocked)M.blocked=M.block();
 // No finish structure on this map: the hidden BaseMarker keeps the Finish and its build block, the two characters are the visual.
 if(!scene.__chapterMap?.config?.RouteEnds?.Base)for(const bm of scene.getObjects('BaseMarker'))if(!bm.isHidden())bm.hide();
 const hub=M.hub,t=M.age,critical=scene.__celestialSonar?.state==='CRITICAL';
 for(const a of Object.values(M.actors)){
  if(M.phase==='approach'&&a.path?.length){
   a.delay=Math.max(0,a.delay-real);
   if(!a.delay){
    const q=a.path[0],dx=q.x-a.x,dy=q.y-a.y,mv=Math.hypot(dx,dy),step=Math.min(mv,real*(a.name==='Warden'?170:161));
    a.tx=q.x;a.ty=q.y;a.face=calderaFacing(dx,dy);
    if(mv<=step){a.x=q.x;a.y=q.y;a.path.shift();}else{a.x+=dx*step/mv;a.y+=dy*step/mv;}
   }
  }
  a.hop=Math.max(0,a.hop-real*2.2);M.frame(a,real);a.sprite.position.set(a.x,a.y-Math.sin(Math.min(1,a.hop)*Math.PI)*10);a.sprite.zIndex=100+Math.round(a.y);a.sprite.visible=!defeat||true;
  a.shadow.clear().beginFill(0x000000,.28).drawEllipse(a.x,a.y-1,19,6.5).endFill();a.shadow.zIndex=99+Math.round(a.y);}
 if(M.phase==='approach'&&Object.values(M.actors).every(a=>!a.path.length)){
  for(const a of Object.values(M.actors)){a.face=calderaFacing(M.wisp.x-a.x,M.wisp.y-a.y);a.tx=a.x;a.ty=a.y;}
  M.say('cinematic',def.Cinematic);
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
 if(run.started.has(w)&&!M.wavesSeen.has(w)){M.wavesSeen.add(w);M.comms.push(...(def.Comms||[]).filter(c=>c.Wave===w));}
 // BeforeWave n: in the break after wave n-1 is cleared, before the player starts wave n.
 if(w>0&&!sv.get('WaveActive').getAsBoolean()&&!run.started.has(w+1)&&!M.wavesSeen.has('before'+(w+1))&&(def.Comms||[]).some(c=>c.BeforeWave===w+1)){M.wavesSeen.add('before'+(w+1));M.comms.push(...def.Comms.filter(c=>c.BeforeWave===w+1));}
 for(const c of (def.Comms||[]))if(c.Sighting&&!M.sightings.has(c.Sighting)){
  const type=c.Sighting==='NovaWisp'?['Basic','NovaWisp']:[c.Sighting],e=scene.getObjects('Enemy').find(o=>type.includes(o.getVariables().get('EnemyType').getAsString()));
  if(e){e.__storySeenAt=e.__storySeenAt??M.age;if(M.age-e.__storySeenAt>=1.2){M.sightings.add(c.Sighting);M.stats.sightings.push(c.Sighting);M.comms.push(...def.Comms.filter(x=>x.Sighting===c.Sighting));}}
 }
 // The last enemy of the final wave: where the scripted wisp will linger.
 const wm=scene.__waveManager,enemies=scene.getObjects('Enemy');
 if(run.started.has(run.level.Waves.length)&&wm&&wm.index>=wm.queue.length){
  // Prefer the last Nova Wisp of the final wave (its last known spot), else the last enemy standing.
  const pos=e=>({x:e.getCenterXInScene(),y:e.getCenterYInScene(),w:e.getWidth(),dir:e.getVariables().get('Facing').getAsString()}),wisps=enemies.filter(e=>['Basic','NovaWisp'].includes(e.getVariables().get('EnemyType').getAsString()));
  if(wisps.length)M.lastWisp=pos(wisps[0]);}
}
if(run.finished||defeat){M.comms.length=0;M.comm=null;}
if(!M.comm&&M.comms.length&&!held){M.comm=M.comms.shift();M.commAge=0;M.stats.comms++;}
M.c.visible=!!M.comm&&!held;
if(M.comm&&!held){
 M.commAge+=real;const text=game.__i18n?game.__i18n.tr(M.comm.Text):M.comm.Text,life=Math.min(7.5,3.4+text.length*.045),k=Math.min(1,M.commAge/.25,(life-M.commAge)/.4);
 if(M.commAge>=life)M.comm=null;
 else{
  const sp=kit.story().Speakers[M.comm.Speaker]||{},tex=kit.portrait(M.comm.Speaker,M.comm.Expression),pw=tex?46*s:0,w=Math.min(400*s,mapW*.46),x=awayRight?mapW-w-12*s:12*s,textW=w-pw-30*s;
  M.cText.style.fontSize=f(14,10);M.cText.style.lineHeight=f(14,10)*1.2;M.cText.style.wordWrapWidth=Math.max(60,textW);
  M.cText.text=text.slice(0,Math.ceil(M.commAge*60));M.cName.text=(sp.Name||M.comm.Speaker)+'  -  COMMS';M.cName.style.fill=sp.Color||'#f2dca4';M.cName.style.fontSize=f(10,8);
  const full=PIXI.TextMetrics.measureText(text,M.cText.style),h=Math.max(pw+14*s,full.height+34*s),y=H-h-14*s;
  M.cPlate.clear().beginFill(0x07050f,.86).lineStyle(1*s,0xc9a45e,.8).drawRoundedRect(x,y,w,h,6*s).endFill();
  M.cPortrait.visible=!!tex;if(tex){M.cPortrait.texture=tex;M.cPortrait.scale.set(pw/tex.height);M.cPortrait.position.set(x+8*s+pw/2,y+h/2);}
  M.cName.position.set(x+pw+18*s,y+8*s);M.cText.position.set(x+pw+18*s,y+24*s);M.c.alpha=Math.max(0,k);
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
 M.unlock();   // C.storySeen writes each record once; replays write nothing
 if(def.Cinematic?.length)M.startCinematic();else if(def.Ending?.length)M.say('ending',def.Ending);else M.toClear();
 M.root.visible=true;
}
M.state=M.released?'STAGE_CLEAR_DISPLAYED':M.phase==='approach'?'CHARACTER_APPROACH':M.phase==='cinematic'?'STORY_CINEMATIC':M.phase==='ending'?'POST_STAGE_DIALOGUE':M.phase==='clear'?'STAGE_CLEAR_READY':run.finished?'FINAL_WAVE_RESOLVED':'PLAYING';
// ---------------------------------------------------------------- scripted wisp
if(M.wisp){
 const w=M.wisp,t=(w.age+=real);w.beatAge+=real;
 w.x+=(w.tx-w.x)*Math.min(1,real*1.5);w.y+=(w.ty-w.y)*Math.min(1,real*1.5);
 const tex=M.texFor(w.dir);for(const sp of [w.body,w.red,w.cyan])if(sp.texture!==tex)sp.texture=tex;
 const sz=w.size,bob=Math.sin(t*2.2)*4,voice=w.beat==='voice'||w.beat==='gaze',rupt=w.beat==='rupture'||w.beat==='after';
 let fade=1;if(rupt){w.rupture=(w.rupture||0)+real;fade=Math.max(0,1-w.rupture/.6);}
 const jitter=voice&&((t*13)%1)<.16?((t*97)%1-.5)*6:0;
 for(const sp of [w.body,w.red,w.cyan]){sp.width=sp.height=sz*(1+(rupt?(1-fade)*.4:0));}
 w.body.position.set(w.x+jitter,w.y+bob);w.body.alpha=fade;w.body.tint=voice?0x9a7ab8:0xffffff;
 w.red.position.set(w.x+jitter-3,w.y+bob);w.cyan.position.set(w.x+jitter+3,w.y+bob);w.red.alpha=w.cyan.alpha=voice?.35*fade:0;
 // Core: violet, then dark violet with red flickers; a dark halo; drifting motes.
 const g=w.glow.clear(),flick=voice&&Math.sin(t*23)>.55,core=w.beat==='linger'?0x9b5cff:flick?0xff2a4a:0x4a1670,ph=.5+.5*Math.sin(t*(voice?7:3));
 g.beginFill(core,(.14+.12*ph)*fade).drawCircle(w.x,w.y+bob,sz*.62).endFill().beginFill(core,(.3+.25*ph)*fade).drawCircle(w.x,w.y+bob,sz*.22).endFill();
 if(voice)g.beginFill(0x1a0626,.18*fade).drawCircle(w.x,w.y+bob,sz*.95).endFill();
 const dg=w.dust.clear();for(let n=0;n<10;n++){const a=n*.63+t*.6,r=sz*(.6+.25*Math.sin(t*1.3+n));dg.beginFill(n%2?0x3b1458:0xb48cff,.5*fade).drawCircle(w.x+Math.cos(a)*r,w.y+bob+Math.sin(a)*r*.6,1.3).endFill();}
 w.parts=w.parts.filter(p=>{p.age+=real;if(p.age>p.max)return false;p.vy+=30*real;p.x+=p.vx*real;p.y+=p.vy*real;const q=1-p.age/p.max;dg.beginFill(p.c,.9*q).drawCircle(p.x,p.y,p.r*q+.3).endFill();return true;});
 // Camera focus without moving the camera: a soft vignette around the wisp (screen space).
 const [sx,sy]=toScreen(w.x,w.y),spot=M.spot.clear(),dark=Math.min(1,M.age/1.2)*(rupt?Math.max(.3,fade):1);
 spot.beginFill(0x05030c,.5*dark).drawRect(0,0,W,H).beginHole().drawCircle(sx,sy,150*s).endHole().endFill();
 for(let n=1;n<=4;n++)spot.lineStyle(26*s,0x05030c,.11*dark*(n/4)).drawCircle(sx,sy,(150-n*24+12)*s);
 if(M.flashSoft){M.flashSoft=Math.max(0,M.flashSoft-real*2.5);spot.lineStyle(0).beginFill(0x9b7aff,.18*M.flashSoft).drawRect(0,0,W,H).endFill();}
}else M.spot.clear();
// ---------------------------------------------------------------- drawing: title card, intro bands, stage clear
M.root.visible=!!M.phase||!!M.talk;
const hideText=()=>{for(const t of [M.kicker,M.title,M.sub,M.big,M.small])t.visible=false;};
hideText();M.shade.clear();
const panelW=Math.min(860*s,mapW-32*s,awayRight?Math.max(480*s,mapW-hubS[0]-(M.hub.rx+40)*s):1e9),panelH=Math.max(150*s,110/display),px=awayRight?mapW-panelW-16*s:(mapW-panelW)/2,py=H-panelH-22*s;
if(M.phase==='card'||M.phase==='intro'||M.phase==='shield'){
 const a=M.phase==='card'?Math.max(0,Math.min(1,M.age/.4,(3.4-M.age)/.6)):Math.min(1,M.age/.4);
 if(M.phase==='card'&&M.age>3.4){M.phase='';}
 if(M.phase==='intro'||M.phase==='shield'){for(let n=0;n<8;n++)M.shade.beginFill(0x040310,.5*a*(1-n/8)).drawRect(0,n*H*.025,W,H*.025).endFill();M.shade.beginFill(0x040310,.45*a).drawRect(0,py-14*s,W,H-py+14*s).endFill();}
 if(M.phase){M.kicker.visible=M.title.visible=M.sub.visible=true;M.kicker.text='MISSION '+run.level.Id+'   /   '+String(def.Category||'').toUpperCase();M.title.text=def.Title;M.sub.text=def.Subtitle||'';
  M.kicker.style.fontSize=f(11,8);M.title.style.fontSize=f(30,16);M.sub.style.fontSize=f(14,10);
  const cy=Math.max(H*.085,100*s);/* below the HUD buttons */M.kicker.position.set(mapW/2,cy-24*s);M.title.position.set(mapW/2,cy+4*s);M.sub.position.set(mapW/2,cy+32*s);for(const t of [M.kicker,M.title,M.sub])t.alpha=a;}
}
if(M.phase==='ending')M.shade.beginFill(0x040310,Math.min(.55,M.age*.6)).drawRect(0,0,W,H).endFill();
if(M.phase==='clear'){
 M.stageClear+=real;const t=M.stageClear,a=Math.min(1,t/.5);M.shade.beginFill(0x040310,.6*a).drawRect(0,0,W,H).endFill();
 M.big.visible=M.small.visible=true;M.big.text=def.StageClear||'STAGE CLEAR';M.small.text=def.Secured||'';M.big.style.fontSize=f(46,22);M.small.style.fontSize=f(17,11);
 M.big.style.wordWrap=M.small.style.wordWrap=true;M.big.style.wordWrapWidth=M.small.style.wordWrapWidth=W-40*s;
 M.big.position.set(W/2,H*.42);M.small.position.set(W/2,H*.42+50*s);M.big.alpha=a;M.small.alpha=Math.min(1,Math.max(0,(t-.4)/.5));
 const o=M.fx.clear(),hw=Math.min(W*.4,260*s)*a;o.lineStyle(Math.max(1,1.2*s),0xc9a45e,.9*a).moveTo(W/2-hw,H*.42+28*s).lineTo(W/2+hw,H*.42+28*s);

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
M.skip.visible=M.phase==='approach';M.skip.container.visible=M.skip.visible;if(M.skip.visible){u.place(M.skip,mapW-90*s,48*s,140*s,Math.max(32*s,22/display),f(12,9));buttons.push(M.skip);}
if(M.phase==='clear'){u.place(M.skip,W/2,H*.42+102*s,140*s,Math.max(32*s,22/display),f(12,9));M.skip.text.text='NEXT';M.skip.visible=true;buttons.push(M.skip);}else M.skip.text.text='SKIP';
const act=buttons.length?u.input(buttons):'';if(d.root.visible)d.paint(u.hover);if(M.skip.visible)u.paint(M.skip,u.hover===M.skip.id);
const heldKey=gdjs.evtTools.input.isKeyPressed(scene,'Space')||gdjs.evtTools.input.isKeyPressed(scene,'Return');
const key=(story||M.phase==='clear')&&!M.keyHeld&&(gdjs.evtTools.input.wasKeyJustPressed(scene,'Space')||gdjs.evtTools.input.wasKeyJustPressed(scene,'Return'));
M.keyHeld=heldKey;
if(M.phase==='clear'&&(act==='story_scene_skip'||key))M.release();
else if(act==='story_scene_skip'){M.stats.skipped=true;M.toClear();}
else if(story){
 if(act==='story_skip'){if(M.phase==='intro'||M.phase==='shield'){M.shieldOn=true;M.phase='';M.d.root.visible=false;M.startRefinery();}else{M.stats.skipped=true;M.toClear();}}
 else if(act==='story_next'||act==='story_panel'||key){if(d.typing())d.finishTyping();else if(++M.i>=M.lines.length)M.next();else{d.set(M.lines[M.i]);M.onLine(M.lines[M.i]);}}
}else if(talking){
 if(act==='story_skip')M.endTalk();
 else if(act==='story_next'||act==='story_panel'){if(d.typing())d.finishTyping();else if(++M.talk.i>=M.talk.lines.length)M.endTalk();else d.set(M.talk.lines[M.talk.i]);}
}

function calderaFacing(dx,dy){
 return Math.abs(dx)>Math.abs(dy)?(dx>0?'Right':'Left'):(dy>0?'Down':'Up');
}

// The frozen field supplies exactly the live placement footprints. The hidden finish
// marker and its own shield are traversable by the two inhabitants of that shield.
function calderaWalkable(scene,wisp){
 const p=scene.__freePlacement,{left,right,top,bottom}=scene.__chapterMap.config.Surface;
 const radius=12,cell=22,cols=Math.ceil((right-left)/cell),rows=Math.ceil((bottom-top)/cell);
 p.refresh();
 const obstacles=p.blockers.filter(b=>!(b.owner?.getName()==='BaseMarker'&&b.owner.isHidden()));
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
