if(runtimeScene.__pauseUI?.frameBlocked)return; // Pause preserves the current owner and input state.
// Prologue - "A Warm Beginning". The tutorial stage P-1 (outside the 25 campaign missions):
//  - game.__storyKit: reusable story presentation (pre-stage dialogue, 2D cinematic, in-game comms, record reader),
//    data-driven from CampaignConfig.Story (tools/story-config.json). Galactic Archives > Story uses its reader.
//  - scene.__prologue: Warden/Astra actors, the 7 training steps on the real shop/placement/upgrade/PLAY controls,
//    Cinder Construct training waves. Training never costs Lives, never writes Gold/discovery/unlocks, and a missed
//    construct is replaced (bounded retries) so the tutorial cannot softlock.
//  - Guided placement: the map allows exactly two builds, on whitelisted pads (Training.Pads) enforced by the shared
//    validator (free-placement-runtime p.pads); persistent animated arrows follow every objective; every structure
//    collides on its real outline and is shown as a red no-build zone while building.
const scene=runtimeScene,game=scene.getGame(),sv=scene.getVariables();
if(!game.__storyKit){
 const SERIF="'Cinzel','Palatino Linotype',Georgia,serif",BODY="'Cormorant Garamond','Palatino Linotype',Georgia,serif";
 const kit=game.__storyKit={SERIF,BODY,textures:new Map()};
 // Config-held art is loaded on demand through the native resource manager; pixel art keeps hard edges.
 kit.tex=path=>{
  if(!path)return null;let t=kit.textures.get(path);if(t!==undefined)return t;kit.textures.set(path,null);
  const images=game.getImageManager();images.loadResource(path).then(()=>{const tex=images.getPIXITexture(path);if(tex?.baseTexture){tex.baseTexture.scaleMode=PIXI.SCALE_MODES.NEAREST;tex.baseTexture.update?.();}kit.textures.set(path,tex);}).catch(()=>{});
  return null;
 };
 // Story lines carry a stable Key (tools/build-localization.py): their Text follows the current language, live.
 kit.story=()=>{const st=game.__campaign?.config.Story||null,I=game.__i18n;
  if(st&&I&&!st.__i18n){st.__i18n=true;for(const d of Object.values(st.Scenes||{}))for(const v of Object.values(d))if(Array.isArray(v))for(const l of v)if(l&&typeof l==='object'&&l.Key&&typeof l.Text==='string'){const en=l.Text,k=l.Key;Object.defineProperty(l,'Text',{configurable:true,enumerable:true,get(){return I.has(k)?I.t(k):en;}});}}
  return st;};
 kit.portrait=(speaker,expr)=>{const sp=kit.story()?.Speakers[speaker];return sp?kit.tex(sp.Portraits[expr]||sp.Portraits.neutral||sp.Portraits.happy):null;};
 // Dialogue box: portrait, name plate, typewriter text, NEXT and SKIP. Layout is recomputed from the live screen
 // every frame (no accumulated scaling across minimize/restore).
 kit.dialogue=(u,parent)=>{
  const d={u,root:new PIXI.Container(),line:null,chars:0,age:0};parent.addChild(d.root);
  d.plate=new PIXI.Graphics();d.portraitFrame=new PIXI.Graphics();d.portrait=new PIXI.Sprite(PIXI.Texture.EMPTY);d.portrait.anchor.set(.5,1);
  d.name=new PIXI.Text('',{fontFamily:SERIF,fontSize:16,fill:'#f2dca4',fontWeight:'bold',letterSpacing:2});
  d.title=new PIXI.Text('',{fontFamily:SERIF,fontSize:10,fill:'#b9a6dc',letterSpacing:2});
  d.body=new PIXI.Text('',{fontFamily:BODY,fontSize:20,fill:'#f1ebdd',fontWeight:'600',wordWrap:true,wordWrapWidth:400,lineHeight:24});d.body.__i18nRaw=true;   // the typewriter slices a line already translated as a whole
  d.hint=new PIXI.Text('',{fontFamily:SERIF,fontSize:9,fill:'#9f92bf',letterSpacing:2});d.hint.anchor.set(1,.5);
  d.root.addChild(d.plate,d.portraitFrame,d.portrait,d.name,d.title,d.body,d.hint);
  d.next=u.button('story_next','NEXT',d.root);d.skip=u.button('story_skip','SKIP',d.root);
  for(const b of [d.next,d.skip])b.text.style.fontFamily=SERIF;
  d.set=line=>{d.line=line;d.chars=0;d.age=0;const sp=kit.story()?.Speakers[line.Speaker]||{Name:line.Speaker,Title:'',Color:'#f2dca4'};d.name.text=sp.Name||line.Speaker;d.name.style.fill=sp.Color||'#f2dca4';d.title.text=(sp.Title||'').toUpperCase();
   if(d.caldera){d.body.text='';const tex=kit.portrait(line.Speaker,line.Expression);d.portrait.visible=!!tex;if(tex)d.portrait.texture=tex;}
  };
  d.full=()=>d.line?(game.__i18n?game.__i18n.tr(d.line.Text):d.line.Text):'';   // the line in the current language
  d.typing=()=>!!d.line&&d.chars<d.full().length;
  d.finishTyping=()=>{if(d.line)d.chars=d.full().length;};
  d.update=dt=>{if(!d.line)return;d.age+=dt;const full=d.full();d.chars=Math.min(full.length,d.chars+dt*46);const shown=full.slice(0,Math.floor(d.chars));if(d.body.text!==shown)d.body.text=shown;
   const tex=kit.portrait(d.line.Speaker,d.line.Expression);if(tex&&d.portrait.texture!==tex)d.portrait.texture=tex;d.portrait.visible=!!tex;d.hint.text=d.typing()?'':'CLICK  /  SPACE';d.hint.alpha=.55+.45*Math.sin(d.age*4);};
  // rect: {x,y,w,h} panel; s: UI scale; display: CSS px per game px.
  d.layout=(x,y,w,h,s,display,canSkip=true)=>{
   if(d.caldera){
    // All three bands (heading, full translated line, controls) share the inner rectangle.
    const pad=12*s,gap=8*s,pw=Math.min(138*s,h-2*pad,w*.22),tx=x+2*pad+pw,tw=x+w-pad-tx;
    const fs=(size,min)=>Math.max(size*s,min/display),bh=fs(28,21);
    d.name.style.fontSize=fs(16,11);d.title.style.fontSize=fs(10,8);
    const stack=d.name.width+d.title.width+gap>tw;
    d.body.style.fontSize=fs(19,13);d.body.style.lineHeight=d.body.style.fontSize*1.16;d.body.style.wordWrapWidth=tw;
    const top=d.name.height+(stack?d.title.height:0)+gap;
    const bodyH=PIXI.TextMetrics.measureText(d.full(),d.body.style).height;
    const height=Math.max(h,2*pad+top+bodyH+gap+bh);y-=height-h;h=height;
    d.rect={x,y,w,h};d.name.position.set(tx,y+pad);
    d.title.position.set(stack?tx:tx+d.name.width+gap,stack?y+pad+d.name.height:y+pad+(d.name.height-d.title.height)/2);
    d.body.position.set(tx,y+pad+top);d.hint.visible=false;
    d.plate.clear().lineStyle(1.4*s,0xc9a45e,.95).beginFill(0x07050f,.96).drawRoundedRect(x+s,y+s,w-2*s,h-2*s,8*s).endFill();
    d.plate.lineStyle(s,0x7c5cc0,.45).drawRoundedRect(x+5*s,y+5*s,w-10*s,h-10*s,5*s);
    const cy=y+h/2,cx=x+pad+pw/2;
    d.portraitFrame.clear().lineStyle(s,0xc9a45e,.85).beginFill(0x1b1233).drawRoundedRect(x+pad,cy-pw/2,pw,pw,6*s).endFill();
    if(d.portrait.texture.width>1)d.portrait.scale.set((pw-8*s)/Math.max(d.portrait.texture.width,d.portrait.texture.height));
    d.portrait.position.set(cx,cy+d.portrait.height/2);
    const bw=Math.min(104*s,(tw-gap)/2),right=x+w-pad,by=y+h-pad-bh/2;
    u.place(d.next,right-bw/2,by,bw,bh,fs(12,9));u.place(d.skip,right-1.5*bw-gap,by,bw,bh,fs(12,9));
    d.skip.visible=canSkip;d.next.text.text='NEXT';return;
   }
   const f=(n,min)=>Math.max(n*s,min/display),pw=Math.min(h*1.25,170*s),ph=pw;
   d.plate.clear().beginFill(0x07050f,.94).lineStyle(1.4*s,0xc9a45e,.95).drawRoundedRect(x,y,w,h,8*s).endFill();
   d.plate.lineStyle(1*s,0x7c5cc0,.45).drawRoundedRect(x+5*s,y+5*s,w-10*s,h-10*s,5*s);
   d.plate.lineStyle(0).beginFill(0xff8a3d,.5).drawRect(x+18*s,y+h-3*s,w*.28,1.5*s).endFill().beginFill(0xc9a45e,.9).drawPolygon([x+w/2,y-5*s,x+w/2+6*s,y,x+w/2,y+5*s,x+w/2-6*s,y]).endFill();
   const px=x+14*s+pw/2,py=y+h-10*s;d.portraitFrame.clear().beginFill(0x1b1233,.95).lineStyle(1.2*s,0xc9a45e,.9).drawRoundedRect(px-pw/2,py-ph,pw,ph,8*s).endFill();
   d.portraitFrame.lineStyle(0).beginFill(0x8a6bc4,.18).drawEllipse(px,py-ph*.45,pw*.42,ph*.38).endFill();
   if(d.portrait.texture&&d.portrait.texture.width>1){const k=(ph-6*s)/d.portrait.texture.height;d.portrait.scale.set(k);}d.portrait.position.set(px,py-3*s);
   const tx=px+pw/2+18*s,tw=x+w-tx-18*s;d.name.style.fontSize=f(17,12);d.name.position.set(tx,y+12*s);d.title.style.fontSize=f(9.5,8);d.title.position.set(tx+d.name.width+12*s,y+17*s);
   d.body.style.fontSize=f(20,13);d.body.style.lineHeight=f(20,13)*1.22;d.body.style.wordWrapWidth=Math.max(60,tw);d.body.position.set(tx,y+40*s);
   d.hint.style.fontSize=f(9,7);d.hint.position.set(x+w-20*s,y+h-46*s);
   const bh=Math.max(30*s,22/display);u.place(d.next,x+w-74*s,y+h-bh/2-12*s,110*s,bh,f(12,9));u.place(d.skip,x+w-196*s,y+h-bh/2-12*s,96*s,bh,f(11,8));d.skip.visible=canSkip;
   d.rect={x,y,w,h};d.next.text.text=d.typing()?'...':'NEXT';
  };
  d.paint=hover=>{u.paint(d.next,hover===d.next.id);u.paint(d.skip,hover===d.skip.id);};
  return d;
 };
 // Story record reader for Galactic Archives (reading only; never starts training).
 kit.reader=(scene,id)=>{
  const story=kit.story(),def=story?.Scenes[id];if(!def)return null;
  const u=game.__campaignWidgets(scene),R={u,id,def,i:0,closed:false,lines:[...(def.Lines||[]),...(def.Shield||[]),...(def.Refinery||[]),...(def.Cinematic||[]),...(def.Ending||[]),...(def.Victory||[])]};R.shade=new PIXI.Graphics();u.root.addChild(R.shade);R.head=new PIXI.Text('',{fontFamily:SERIF,fontSize:22,fill:'#f2dca4',fontWeight:'bold',letterSpacing:3});R.head.anchor.set(.5);u.root.addChild(R.head);
  R.sub=new PIXI.Text('',{fontFamily:SERIF,fontSize:11,fill:'#b9a6dc',letterSpacing:3});R.sub.anchor.set(.5);u.root.addChild(R.sub);
  R.d=kit.dialogue(u,u.root);R.d.caldera=id==='Mission1-1';R.d.skip.text.text='CLOSE';R.d.set(R.lines[0]);R.sketch=new PIXI.Sprite(PIXI.Texture.EMPTY);R.sketch.anchor.set(.5);u.root.addChild(R.sketch);
  R.step=()=>{if(R.closed)return true;const {W,H,s,display}=u.screen(),layer=scene.getLayer('CampaignUI');layer.show(true);layer.setCameraZoom(1);layer.setCameraX(W/2);layer.setCameraY(H/2);
   const dt=Math.min(.1,scene.getTimeManager().getElapsedTime()/1000/Math.max(.01,scene.getTimeManager().getTimeScale()));R.d.update(dt);
   R.shade.clear().beginFill(0x040310,.86).drawRect(0,0,W,H).endFill();R.head.text=(def.RecordTitle||def.Title).toUpperCase();R.head.style.fontSize=Math.max(22*s,14/display);R.head.position.set(W/2,H*.16);R.sub.text=(R.i+1)+' / '+R.lines.length+'   -   '+(def.Category||'STORY RECORD').toUpperCase();R.sub.style.fontSize=Math.max(11*s,8/display);R.sub.position.set(W/2,H*.16+30*s);
   const line=R.lines[R.i],sk=line.Sketch?kit.tex(story.Art?.Sketch):null;R.sketch.visible=!!sk;if(sk){R.sketch.texture=sk;const k=Math.min(W*.32/sk.width,H*.3/sk.height);R.sketch.scale.set(k);R.sketch.position.set(W/2,H*.4);}
   const w=Math.min(860*s,W-40*s),h=Math.max(150*s,110/display);R.d.layout((W-w)/2,H-h-30*s,w,h,s,display);
   const act=u.input([R.d.next,R.d.skip,{id:'story_panel',hit:(x,y)=>x>=R.d.rect.x&&x<R.d.rect.x+R.d.rect.w&&y>=R.d.rect.y&&y<R.d.rect.y+R.d.rect.h}]);R.d.paint(u.hover);
   const key=gdjs.evtTools.input.wasKeyJustPressed(scene,'Space')||gdjs.evtTools.input.wasKeyJustPressed(scene,'Return');
   if(act==='story_skip'||gdjs.evtTools.input.wasKeyJustPressed(scene,'Escape')){R.close();return true;}
   if(act==='story_next'||act==='story_panel'||key){if(R.d.typing())R.d.finishTyping();else if(++R.i>=R.lines.length){R.close();return true;}else R.d.set(R.lines[R.i]);}
   return false;};
  R.close=()=>{if(R.closed)return;R.closed=true;u.dispose();};
  return R;
 };
}
const C=game.__campaign,level=C?.active?C.known.get(C.active):null,run=scene.__campaignRun;
if(!level?.Prologue||!run)return;
let P=scene.__prologue;
if(!P){
 const kit=game.__storyKit,story=C.config.Story,T=level.Training,u=game.__campaignWidgets(scene),destroyUI=u.dispose,get=n=>scene.getObjects(n);
 P=scene.__prologue=Object.assign(u,{kit,story,T,level,step:-1,stepId:'',mode:'intro',tour:0,now:0,realNow:0,lives:level.StartingLives,wave:null,retries:0,missTotal:0,killsTotal:0,
  comm:null,cinders:new Map(),particles:[],floaters:[],completed:false,done:false,disposed:false,replay:!!C.replay,skipArm:0,dusk:0,sky:0,focus:null,story:null,banner:0});
 sv.get('Lives').setNumber(P.lives);sv.get('Wave').setNumber(0);sv.get('MaximumWave').setNumber(level.Waves.length);
 // ---------------------------------------------------------- presentation nodes
 P.dim=new PIXI.Graphics();P.ui=new PIXI.Container();u.root.addChild(P.dim,P.ui);
 P.hl=new PIXI.Graphics();P.ui.addChild(P.hl);
 P.d=kit.dialogue(u,P.ui);
 P.cardTitle=new PIXI.Text('',{fontFamily:kit.SERIF,fontSize:34,fill:['#fff1c9','#e7c47c','#b38943'],fillGradientStops:[0,.55,1],fontWeight:'bold',letterSpacing:6,dropShadow:true,dropShadowBlur:8,dropShadowAlpha:.9,dropShadowDistance:2});P.cardTitle.anchor.set(.5);
 P.cardSub=new PIXI.Text('',{fontFamily:kit.SERIF,fontSize:13,fill:'#d7c7f2',letterSpacing:4});P.cardSub.anchor.set(.5);P.ui.addChild(P.cardTitle,P.cardSub);
 P.sketch=new PIXI.Sprite(PIXI.Texture.EMPTY);P.sketch.anchor.set(.5);P.sketch.alpha=0;P.ui.addChild(P.sketch);
 // tour caption / continue
 P.tip=new PIXI.Container();P.ui.addChild(P.tip);P.tipPlate=new PIXI.Graphics();P.tipTitle=new PIXI.Text('',{fontFamily:kit.SERIF,fontSize:15,fill:'#f2dca4',fontWeight:'bold',letterSpacing:2});P.tipBody=new PIXI.Text('',{fontFamily:kit.BODY,fontSize:17,fill:'#efe8da',fontWeight:'600',wordWrap:true,wordWrapWidth:300});P.tip.addChild(P.tipPlate,P.tipTitle,P.tipBody);P.tipNext=u.button('tour_next','CONTINUE',P.tip);P.tipNext.text.style.fontFamily=kit.SERIF;
 // objective chip (+ skip tutorial)
 P.obj=new PIXI.Container();P.ui.addChild(P.obj);P.objPlate=new PIXI.Graphics();P.objLabel=new PIXI.Text('OBJECTIVE',{fontFamily:kit.SERIF,fontSize:9,fill:'#ffb35c',letterSpacing:3,fontWeight:'bold'});P.objText=new PIXI.Text('',{fontFamily:kit.BODY,fontSize:17,fill:'#f4ecda',fontWeight:'700',wordWrap:true,wordWrapWidth:300});P.obj.addChild(P.objPlate,P.objLabel,P.objText);
 P.skipBtn=u.button('skip_tutorial','SKIP TUTORIAL',P.obj);P.skipBtn.text.style.fontFamily=kit.SERIF;
 // in-game comms (non-modal, auto-hide)
 P.cm=new PIXI.Container();P.ui.addChild(P.cm);P.cmPlate=new PIXI.Graphics();P.cmPortrait=new PIXI.Sprite(PIXI.Texture.EMPTY);P.cmPortrait.anchor.set(.5,1);P.cmName=new PIXI.Text('',{fontFamily:kit.SERIF,fontSize:12,fill:'#f2dca4',fontWeight:'bold',letterSpacing:2});P.cmText=new PIXI.Text('',{fontFamily:kit.BODY,fontSize:16,fill:'#efe8da',fontWeight:'600',wordWrap:true,wordWrapWidth:240,lineHeight:19});P.cm.addChild(P.cmPlate,P.cmPortrait,P.cmName,P.cmText);P.cm.alpha=0;
 // completion banner
 P.bannerTitle=new PIXI.Text('TRAINING COMPLETE',{fontFamily:kit.SERIF,fontSize:40,fill:['#fff1c9','#e7c47c','#b38943'],fillGradientStops:[0,.55,1],fontWeight:'bold',letterSpacing:6,dropShadow:true,dropShadowBlur:10,dropShadowAlpha:1,dropShadowDistance:2});P.bannerTitle.anchor.set(.5);
 P.bannerSub=new PIXI.Text('',{fontFamily:kit.SERIF,fontSize:13,fill:'#ffcf9a',letterSpacing:4});P.bannerSub.anchor.set(.5);P.ui.addChild(P.bannerTitle,P.bannerSub);P.bannerTitle.alpha=P.bannerSub.alpha=0;
 // rejected-placement notice and the guide arrows (drawn every frame from the live position of their target)
 P.toastText=new PIXI.Text('',{fontFamily:kit.SERIF,fontSize:15,fill:'#ffd9d2',fontWeight:'bold',letterSpacing:2,stroke:'#2a0606',strokeThickness:4});P.toastText.anchor.set(.5);P.toastText.alpha=0;P.ui.addChild(P.toastText);
 P.arrowG=new PIXI.Graphics();P.ui.addChild(P.arrowG);P.arrows=[];
 // world layer: actors, prop cannon, labels, effects (depth-sorted with props through zIndex)
 const worldRoot=scene.getLayer('').getRenderer().getRendererObject();
 P.fxWorld=new PIXI.Graphics();P.fxWorld.zIndex=29000;worldRoot.addChild(P.fxWorld);
 P.zoneG=new PIXI.Graphics();P.zoneG.zIndex=28970;worldRoot.addChild(P.zoneG);   // red no-build zones (over the structures they belong to)
 P.padG=new PIXI.Graphics();P.padG.zIndex=1;worldRoot.addChild(P.padG);           // gold build pads, on the ground under towers
 P.pads=(T.Pads||[]).map(q=>({id:q.Id,type:q.Type,x:q.X,y:q.Y,snap:q.Snap}));P.rejectsSeen=0;P.flash=0;P.toast=null;
 P.labels=['TRAINING CAVE','TRAINING FINISH'].map(t=>{const x=new PIXI.Text(t,{fontFamily:kit.SERIF,fontSize:13,fill:'#ffcf9a',fontWeight:'bold',letterSpacing:3,dropShadow:true,dropShadowBlur:4,dropShadowAlpha:1,dropShadowDistance:1});x.anchor.set(.5);x.zIndex=28990;worldRoot.addChild(x);return x;});
 P.actors={};
 for(const name of ['Warden','Astra']){const sp=new PIXI.Sprite(PIXI.Texture.EMPTY);sp.anchor.set(.5,.94);worldRoot.addChild(sp);const sh=new PIXI.Graphics();sh.zIndex=150;worldRoot.addChild(sh);P.actors[name]={name,sprite:sp,shadow:sh,x:0,y:0,face:'Down',target:null,anim:0,talk:false,frames:{}};}
 const cannonData=game.getSceneAndExtensionsData(scene.getName()).sceneData.objects.find(o=>o.name==='StarCannonTower');
 P.propImage=cannonData?.animations?.[0]?.directions?.[0]?.sprites?.[0]?.image||'';P.prop=new PIXI.Sprite(PIXI.Texture.EMPTY);P.prop.anchor.set(.5,.72);P.prop.visible=false;worldRoot.addChild(P.prop);
 // ---------------------------------------------------------- audio
 for(const sp of Object.values(story.Speakers||{})){kit.tex(sp.Sheet);for(const f of Object.values(sp.Portraits||{}))kit.tex(f);}kit.tex(story.Art?.Sketch);   // preload dialogue art
 P.sfx=key=>scene.__audio?.play(key);
 P.ambience=()=>{const a=scene.__audio,set=a?.settings;if(!T.Ambience||!a?.unlocked||P.ambienceOn||!set)return;P.ambienceOn=true;const vol=set.MuteSFX?0:set.Master*set.SFX/100*.32;scene.getSoundManager().playSoundOnChannel(T.Ambience,1077,true,vol,1);};
 // ---------------------------------------------------------- helpers
 P.points=()=>sv.get('MonsterPathPoints').toJSObject();
 P.screenRect=o=>{if(!o)return null;const l=scene.getLayer(o.getLayer()),a=l.convertInverseCoords(o.getX(),o.getY(),0,[0,0]),b=l.convertInverseCoords(o.getX()+o.getWidth(),o.getY()+o.getHeight(),0,[0,0]);return{x:a[0],y:a[1],w:b[0]-a[0],h:b[1]-a[1]};};
 P.ensureGold=n=>{if(sv.get('Money').getAsNumber()<n)sv.get('Money').setNumber(n);};   // isolated tutorial Gold (scene-only)
 P.towers=type=>get(type);
 P.comms=(entry,dur)=>{if(!entry)return;const [speaker,expr,text]=Array.isArray(entry)?entry:[entry.Speaker,entry.Expression,entry.Line||entry.Text];P.comm={speaker,expr,text,age:0,dur:dur||Math.max(4.5,text.length*.075)};P.sfx('StoryChime');const a=P.actors[speaker];if(a)a.talkUntil=P.realNow+Math.min(3.5,text.length*.05);};
 P.objective='';
 // ---------------------------------------------------------- story player (cinematic + pre-stage dialogue)
 P.play=(id,done)=>{
  const def=story.Scenes[id];if(!def){done?.();return;}
  C.storySeen(id);P.story={id,def,i:-1,done,card:def.Kind==='Cinematic'?3.2:0,cinematic:def.Kind==='Cinematic'};P.mode='story';
  for(const [name,[x,y,face]] of Object.entries(def.Actors||{})){const a=P.actors[name];if(P.story.cinematic&&id==='PrologueOpening'||!a.placed){a.x=x;a.y=y;a.placed=true;a.target=null;}else a.target=[x,y];a.face=face;}
  if(def.Props?.length){const [,x,y]=def.Props[0];P.prop.position.set(x,y);P.prop.zIndex=100+Math.round(y);P.prop.visible=true;P.prop.alpha=1;P.propFade=false;}
  P.focus=def.Focus?[...def.Focus]:null;P.d.line=null;
  if(!P.story.card)P.nextLine();else P.sfx('CinderActivate');
 };
 P.dialogue=(lines,done)=>{P.story={id:'',def:{Kind:'Dialogue',Lines:lines},i:-1,done,card:0,cinematic:false};P.mode='story';P.nextLine();};
 P.nextLine=()=>{const st=P.story;st.i++;const line=st.def.Lines[st.i];if(!line){P.endStory();return;}
  P.d.set(line);P.sfx('StoryChime');
  for(const [name,to] of Object.entries(line.Move||{}))P.actors[name].target=[...to];
  for(const [name,face] of Object.entries(line.Face||{}))P.actors[name].face=face;
  if(line.Focus)P.focus=[...line.Focus];st.sky=!!line.Sky;st.sketch=!!line.Sketch;
  for(const a of Object.values(P.actors))a.talk=a.name===line.Speaker;};
 P.endStory=()=>{const st=P.story;if(!st)return;for(const a of Object.values(P.actors)){if(a.target){[a.x,a.y]=a.target;a.target=null;}a.talk=false;}
  // A skipped scene still applies its remaining stage directions so the world stays consistent.
  for(let k=Math.max(0,st.i);k<st.def.Lines.length;k++){const l=st.def.Lines[k];for(const [n,to] of Object.entries(l.Move||{})){[P.actors[n].x,P.actors[n].y]=to;}for(const [n,f] of Object.entries(l.Face||{}))P.actors[n].face=f;}
  P.story=null;P.d.line=null;P.mode='play';st.done?.();};
 // ---------------------------------------------------------- training steps
 P.steps=T.Steps;
 P.enter=i=>{
  P.step=i;const st=P.steps[i];if(!st){P.complete();return;}P.stepId=st.Id;P.objective=st.Objective;P.mode='play';P.stepAge=0;
  if(st.Id==='hud')P.dialogue([{Speaker:st.Speaker,Expression:st.Expression,Text:st.Line}],()=>{P.mode='tour';P.tour=0;});
  else if(st.Id==='bloom')P.dialogue(st.Lines,()=>{P.ensureGold(T.Gold.Bloom);P.objective=st.Objective;});
  else{P.comms(st);if(st.Id==='select')P.ensureGold(T.Gold.Place);if(st.Id==='upgrade')P.ensureGold(T.Gold.Upgrade);}
 };
 P.next=()=>P.enter(P.step+1);
 // A pad is taken while any tower stands on it; only the current objective's tower may be bought, and only while
 // its pad is free, so the map never holds more than its two training towers.
 P.pad=type=>P.pads.find(q=>q.type===type);
 P.padTaken=q=>!!q&&!!scene.__freePlacement&&scene.__freePlacement.towers().some(o=>{const c=scene.__freePlacement.center(o);return Math.hypot(c[0]-q.x,c[1]-q.y)<8;});
 P.allowed={hud:[],select:['StarCannonTower'],place:['StarCannonTower'],train:[],upgrade:[],bloom:['NebulaBloomTower'],final:['StarCannonTower','NebulaBloomTower']};
 P.allowedTypes=()=>(P.allowed[P.stepId]||[]).filter(t=>!P.padTaken(P.pad(t)));
 P.shopLocked=type=>P.mode!=='play'||!P.allowedTypes().includes(type);
 // Upgrade objective: only the highlighted path completes it; the other path is refused (no Gold spent).
 P.allowUpgrade=(tower,path)=>{if(P.stepId!=='upgrade'||tower.getName()==='StarCannonTower'&&path===(T.UpgradePath||1))return true;P.comms(T.Comms.WrongPath);P.flash=.5;return false;};
 // ---------------------------------------------------------- Cinder Construct training waves
 P.startWave=name=>{
  const list=T.Waves[name]||[];P.wave={name,queue:list.map(x=>({...x})),timer:0,spawned:0,killed:0,missed:0,total:list.length};
  sv.get('Wave').setNumber(name==='Final'?2:1);sv.get('WaveEnemyCount').setNumber(list.length);P.sfx('WaveStart');P.objective=name==='Final'?'Destroy the training constructs':'Destroy the Cinder Construct';
 };
 P.spawn=spec=>{
  const pts=P.points(),p0=pts[0],e=scene.createObject('Enemy'),v=e.getVariables();if(!p0||!e)return;
  v.get('EnemyType').setString('CinderConstruct');e.setWidth(48);e.setHeight(48);e.setPosition(p0.X-24,p0.Y-24);e.setAngle(0);e.flipX(false);
  v.get('Waypoint').setNumber(0);v.get('PathFinished').setBoolean(false);v.get('Facing').setString('Right');
  const state=scene.__voidCommon.ensure(e),h=e.getBehavior('Health');h.SetMaxHealth(spec.HP);h.SetHealth(spec.HP);h.SetFlatDamageReduction(0);h.SetPercentDamageReduction(0);if(state)state.lastHP=spec.HP;
  v.get('MovementAnimation').setString('CinderConstructMove_Right');v.get('IdleAnimation').setString('CinderConstructIdle_Right');v.get('GoldReward').setNumber(T.Cinder.Reward);
  e.setOpacity(0);if(spec.Strong)e.setColor('255;222;176');
  const id=e.getUniqueId(),rec={e,id,spec,lastHP:spec.HP,born:P.now,step:0,dead:false,missed:false};P.cinders.set(id,rec);
  const cleanup=()=>{rec.gone=true;e.unregisterDestroyCallback(cleanup);};e.registerDestroyCallback(cleanup);
  P.sfx('CinderActivate');P.ring(p0.X,p0.Y,0xffb35c,14,58,.8);P.ring(p0.X,p0.Y,0xe0bd78,8,40,1.1,true);
 };
 P.ring=(x,y,color,r0,r1,dur,runes=false)=>P.particles.push({ring:true,x,y,color,r0,r1,dur,age:0,runes});
 P.debris=(x,y,n,strong)=>{for(let k=0;k<n;k++){const a=Math.random()*Math.PI*2,sp=40+Math.random()*90;P.particles.push({x,y,vx:Math.cos(a)*sp,vy:Math.sin(a)*sp*.6-50,g:220,age:0,dur:.7+Math.random()*.5,size:2+Math.random()*(strong?4:3),color:k%3?0x2c2436:0x4a3f5c});}
  for(let k=0;k<6;k++){const a=Math.random()*Math.PI*2;P.particles.push({x,y,vx:Math.cos(a)*30,vy:Math.sin(a)*30-20,g:-10,age:0,dur:.9,size:1.6,color:0xffc463,rune:true});}};
 P.float=(x,y,text,color)=>{const t=new PIXI.Text(text,{fontFamily:kit.SERIF,fontSize:14,fill:color,fontWeight:'bold',letterSpacing:2,dropShadow:true,dropShadowBlur:4,dropShadowAlpha:1,dropShadowDistance:1});t.anchor.set(.5);t.zIndex=29010;worldRoot.addChild(t);P.floaters.push({t,x,y,age:0});};
 P.waveTick=dt=>{
  const w=P.wave;if(!w)return;
  w.timer-=dt;if(w.queue.length&&w.timer<=0){P.spawn(w.queue.shift());w.spawned++;w.timer=T.Waves.Spacing;}
  const pts=P.points(),end=pts[pts.length-1];
  for(const rec of P.cinders.values()){
   const e=rec.e;if(rec.gone){P.cinders.delete(rec.id);continue;}
   const h=e.getBehavior('Health'),hp=h.Health(),x=e.getCenterXInScene(),y=e.getCenterYInScene();
   if(e.getOpacity()<255&&!h.IsDead())e.setOpacity(Math.min(255,e.getOpacity()+dt*420));
   if(!rec.dead&&h.IsDead()){rec.dead=true;w.killed++;P.killsTotal++;P.sfx('CinderBreak');P.sfx('CinderShutdown');P.debris(x,y,rec.spec.Strong?16:10,rec.spec.Strong);P.ring(x,y,0xffb35c,6,30,.5);P.float(x,y-30,'+'+T.Cinder.Reward+' GOLD','#ffd27a');if(w.killed===1&&w.name!=='Final')P.comms(T.Comms.Destroyed);continue;}
   if(rec.dead)continue;
   if(hp<rec.lastHP){P.sfx('CinderImpact');P.particles.push({x,y:y-6,vx:(Math.random()-.5)*60,vy:-60,g:120,age:0,dur:.35,size:2,color:0xffd27a});}
   rec.lastHP=hp;
   rec.step+=dt;if(rec.step>.42){rec.step=0;P.sfx('CinderStep');}
   // Training rule: a construct reaching the Finish is a "training miss". It is retired here, before native movement
   // can complete the route, so no Lives are lost and no base-damage cue plays.
   if(end&&Math.hypot(x-end.X,y-end.Y)<30){rec.missed=true;w.missed++;P.missTotal++;P.float(end.X,end.Y-34,'TRAINING MISS','#cdb8ef');P.ring(end.X,end.Y,0x9f86e0,8,36,.6);P.sfx('CinderShutdown');e.deleteFromScene();P.cinders.delete(rec.id);}
  }
  if(!w.queue.length&&w.spawned===w.total&&[...P.cinders.values()].every(r=>r.dead)){
   const done=P.wave;P.wave=null;P.onWave(done);
  }
 };
 P.onWave=w=>{
  if(w.name==='Final'){if(w.missed)P.comms(T.Comms.FinalMiss);P.complete();return;}
  if(w.killed>0){P.next();return;}
  // every construct of this attempt escaped: offer a fresh one (bounded), then move on so the tutorial never stalls
  P.retries++;if(P.retries>T.Waves.MaxRetries){P.next();return;}
  P.comms(T.Comms.Miss);P.retryPending=true;P.objective='Press PLAY to try again';
 };
 P.complete=()=>{if(P.completed)return;P.completed=true;P.mode='banner';P.banner=0;P.objective='';sv.get('Wave').setNumber(level.Waves.length);
  if(!P.replay)C.finishPrologue();P.sfx('TrainingComplete');P.comms(T.Comms.Complete,4);
  for(const rec of P.cinders.values())if(!rec.dead&&!rec.gone)rec.e.deleteFromScene();P.cinders.clear();};
 P.finish=()=>{if(P.done)return;P.done=true;P.mode='leaving';C.chapter=1;if(!P.replay||!C.available(C.selected))C.selected=C.config.Levels[0].Id;run.leave(C.config.LevelsScene);};
 P.skip=()=>{if(!P.replay)C.finishPrologue();P.completed=true;P.finish();};
 // ---------------------------------------------------------- owner hooks (called by campaign-game-runtime)
 P.active=()=>!P.disposed;
 P.modal=()=>['intro','story','tour','banner','leaving'].includes(P.mode);
 P.uiRects=[];
 P.consumes=()=>{const mx=gdjs.evtTools.input.getCursorX(scene,'CampaignUI',0),my=gdjs.evtTools.input.getCursorY(scene,'CampaignUI',0);return P.uiRects.some(r=>r&&mx>=r.x&&mx<r.x+r.w&&my>=r.y&&my<r.y+r.h);};
 P.before=()=>{
  const request=sv.get('TowerShopRequestedType').getAsString();if(request&&P.shopLocked(request))sv.get('TowerShopRequestedType').setString('');
  if(P.modal())scene.__obstaclePanel?.close?.();
  if(sv.get('Lives').getAsNumber()!==P.lives)sv.get('Lives').setNumber(P.lives);   // training never costs Lives
 };
 P.dispose=()=>{if(P.disposed)return;P.disposed=true;if(!P.completed&&!P.replay&&C.active===level.Id)C.prologueBypass=true;   // not after a Fresh Start (it clears active)
  scene.getSoundManager().getSoundOnChannel(1077)?.stop?.();
  for(const a of Object.values(P.actors)){a.sprite.destroy();a.shadow.destroy();}for(const f of P.floaters)f.t.destroy(true);P.labels.forEach(l=>l.destroy(true));P.prop.destroy();P.fxWorld.destroy();destroyUI();};
 if(!gdjs.__prologueSceneCallbacks){gdjs.__prologueSceneCallbacks=true;gdjs.callbacksRuntimeSceneUnloading.push(s=>{s.__prologue?.dispose();});}
 // ---------------------------------------------------------- per-frame presentation (after native combat)
 P.frame=(a,dt)=>{
  const sheet=story.Speakers[a.name]?.Sheet,tex=kit.tex(sheet);if(!tex)return;
  const rows={Down:0,Left:1,Right:2,Up:3},row=rows[a.face]??0;let col;
  const moving=!!a.target;a.anim+=dt;
  if(moving)col=2+Math.floor(a.anim/.14)%4;else if(a.talk&&P.d.typing()||P.realNow<(a.talkUntil||0))col=6+Math.floor(a.anim/.16)%2;else col=Math.floor(a.anim/.55)%2;
  const key=row*8+col;let f=a.frames[key];if(!f){f=a.frames[key]=new PIXI.Texture(tex.baseTexture,new PIXI.Rectangle(col*64,row*80,64,80));}
  if(a.sprite.texture!==f)a.sprite.texture=f;
 };
 P.arrow=(g,x,y,dir,s,t)=>{   // gold arrow whose tip is at (x,y); dir: down | up | right | left
  const bob=Math.abs(Math.sin(t*4.2))*10*s,L=42*s,hw=15*s,sw=6*s,rot={down:0,up:Math.PI,right:-Math.PI/2,left:Math.PI/2}[dir]||0;
  const pt=(px,py)=>{const c=Math.cos(rot),n=Math.sin(rot);py-=bob;return [x+px*c-py*n,y+px*n+py*c];};
  const shape=[[0,0],[hw,-hw*1.15],[sw,-hw*1.15],[sw,-L],[-sw,-L],[-sw,-hw*1.15],[-hw,-hw*1.15]].map(([a,b])=>pt(a,b)).flat();
  g.lineStyle(10*s,0xffb35c,.16+.08*Math.sin(t*6)).drawPolygon(shape);g.lineStyle(2.2*s,0x2a1606,.95).beginFill(0xffc463,1).drawPolygon(shape).endFill();
  const hi=[[0,-3*s],[hw*.55,-hw*.85],[0,-hw*.85]].map(([a,b])=>pt(a,b)).flat();g.lineStyle(0).beginFill(0xfff1c9,.85).drawPolygon(hi).endFill();
 };
 // Points the arrow at a screen rect from the side that has room: shop/sidebar targets from the left, the rest from above.
 P.arrowAt=(r,s,gameRight)=>{if(!r||!(r.w>0))return null;
  if(r.x>=gameRight-4*s)return [r.x-8*s,r.y+r.h/2,'right'];
  if(r.y<90*s)return [r.x+r.w/2,r.y+r.h+8*s,'up'];
  return [r.x+r.w/2,r.y-8*s,'down'];};
 P.drawGuide=(on,real,toScreen,zoom,s,W,H,gameRight,hl)=>{
  const fp=scene.__freePlacement,ag=P.arrowG.clear(),zg=P.zoneG.clear(),pg=P.padG.clear();P.arrows=[];P.flash=Math.max(0,P.flash-real);
  if(fp&&fp.pads!==P.pads)fp.pads=P.pads;
  if(!on)return;
  const t=P.realNow,pulse=.55+.45*Math.sin(t*5),box=r=>{if(r&&r.w>0)hl.lineStyle(2.5*s,0xffc463,pulse).drawRoundedRect(r.x-5*s,r.y-5*s,r.w+10*s,r.h+10*s,8*s);};
  const point=(x,y,dir)=>{P.arrow(ag,x,y,dir,s,t);P.arrows.push({x,y,dir});};
  const side=scene.__towerShopUI?.gameArea?.sidebarX??gameRight,at=r=>{const a=P.arrowAt(r,s,side);if(a)point(...a);};   // the shop sidebar's live left edge
  const card=i=>P.screenRect(scene.__towerShopUI?.cards?.[i]?.background);
  const building=!!fp?.active,type=building?fp.type:'';
  // pads: the target pad glows; while its tower is being placed it pulses brighter and the arrow stands on it
  const target=P.stepId==='select'||P.stepId==='place'?P.pad('StarCannonTower'):P.stepId==='bloom'?P.pad('NebulaBloomTower'):P.stepId==='final'?P.pads.find(q=>q.type===type):null;
  for(const q of P.pads){if(q!==target||P.padTaken(q))continue;const r=fp?.config(q.type).Radius||46,live=building&&type===q.type,k=live?1:.6;
   pg.lineStyle(0).beginFill(0x7dffb0,(.10+.08*pulse)*k).drawCircle(q.x,q.y,r).endFill();
   pg.lineStyle(3,0xffc463,(.55+.4*pulse)*k).drawCircle(q.x,q.y,r);pg.lineStyle(1.5,0xfff1c9,.5*k).drawCircle(q.x,q.y,r*(.62+.08*Math.sin(t*3)));
   for(let i=0;i<8;i++){const an=i/8*Math.PI*2+t*.6;pg.lineStyle(0).beginFill(0xffd27a,.85*k).drawRect(q.x+Math.cos(an)*(r+7)-2,q.y+Math.sin(an)*(r+7)-2,4,4).endFill();}
   if(live){const sp=toScreen(q.x,q.y-r);point(sp[0],sp[1]-6*s,'down');}}
  // red no-build zones while a tower is being placed: every structure outline and the road
  if(building){const hit=fp.preview&&!fp.preview.valid?fp.preview:null,r=fp.config(type).Radius||46,f=P.flash>0?.22:0;
   for(const b of fp.blockers||[]){if(!b.poly||b.owner.isHidden())continue;const over=hit&&fp.polygon(hit.x,hit.y,r+b.margin,b.poly);
    zg.lineStyle(over?3:2,0xff3b30,over?.95:.62+f).beginFill(0xff2a20,over?.34:.13+f).drawPolygon(b.poly.flat()).endFill();}
   const pp=P.points(),w=(scene.__chapterMap?.config.Width||32);if(pp.length){zg.lineStyle(w,0xff2a20,.14+f);pp.forEach((p,i)=>i?zg.lineTo(p.X,p.Y):zg.moveTo(p.X,p.Y));}}
  switch(P.stepId){
   case 'select':if(!building){const r=card(0);box(r);at(r);}break;
   case 'bloom':if(!building&&!P.padTaken(P.pad('NebulaBloomTower'))){const r=card(1);box(r);at(r);}break;
   case 'train':case 'final':if(!P.wave){const r=P.screenRect(get('ShopPlayButton')[0]);box(r);at(r);}break;
   case 'upgrade':{const tw=P.towers('StarCannonTower')[0],sel=tw&&sv.get('SelectedTower').getAsNumber()===tw.getVariables().get('TowerId').getAsNumber(),cards=scene.__selectedPanel?.cards;
    if(sel&&cards?.length){const c=cards.find(c=>c.path===(T.UpgradePath||1))||cards[0],r=P.screenRect(c?.background);box(r);at(r);P.objective='Buy Star Compression (the glowing card)';}
    else if(tw){const c=fp.center(tw),rr=(fp.config('StarCannonTower').Radius||46),a=toScreen(c[0]-rr,c[1]-rr),b=toScreen(c[0]+rr,c[1]+rr);const r={x:a[0],y:a[1],w:b[0]-a[0],h:b[1]-a[1]};box(r);point(r.x+r.w/2,r.y-6*s,'down');P.objective='Click your Star Cannon';}
    break;}
  }
 };
 P.after=(real,dt)=>{
  if(P.disposed)return;P.realNow+=real;
  const {W,H,s,display}=u.screen(),f=(n,min)=>Math.max(n*s,min/display),layer=scene.getLayer('CampaignUI');layer.show(true);layer.setCameraZoom(1);layer.setCameraX(W/2);layer.setCameraY(H/2);
  const map=scene.getLayer(''),toScreen=(x,y)=>map.convertInverseCoords(x,y,0,[0,0]),zoom=map.getCameraZoom();
  P.ambience();
  if(sv.get('Lives').getAsNumber()!==P.lives){sv.get('Lives').setNumber(P.lives);}get('LivesText')[0]?.setString(String(P.lives));
  for(const o of get('MessageText'))o.hide();
  const archive=sv.get('IndexOpen').getAsBoolean()||sv.get('AudioPanelOpen').getAsBoolean();P.ui.visible=P.dim.visible=!archive;
  // ---- actors
  for(const a of Object.values(P.actors)){
   if(a.target){const dx=a.target[0]-a.x,dy=a.target[1]-a.y,dist=Math.hypot(dx,dy),step=58*real;if(dist<=step){a.x=a.target[0];a.y=a.target[1];a.target=null;}else{a.x+=dx/dist*step;a.y+=dy/dist*step;a.face=Math.abs(dx)>=Math.abs(dy)?(dx>0?'Right':'Left'):(dy>0?'Down':'Up');}}
   P.frame(a,real);a.sprite.visible=a.placed;a.sprite.position.set(a.x,a.y);a.sprite.scale.set(.72);a.sprite.zIndex=100+Math.round(a.y);
   a.shadow.clear();if(a.placed)a.shadow.beginFill(0x0a0612,.35).drawEllipse(a.x,a.y-1,12,4).endFill();
  }
  if(P.prop.visible){const t=kit.tex(P.propImage);if(t&&P.prop.texture!==t){P.prop.texture=t;P.prop.scale.set(70/Math.max(1,t.width));}if(P.propFade){P.prop.alpha-=real/1.2;if(P.prop.alpha<=0)P.prop.visible=false;}}
  // ---- route labels and world effects
  // The cave and the finish flag (map structures) replace the native spawn/base portals on this map.
  for(const o of [...get('SpawnMarker'),...get('BaseMarker')])if(!o.isHidden())o.hide();
  const pts=P.points();if(pts.length){const a=T.Labels?.[0]||[pts[0].X,pts[0].Y-86],b=T.Labels?.[1]||[pts[pts.length-1].X,pts[pts.length-1].Y-92];P.labels[0].position.set(a[0],a[1]);P.labels[1].position.set(b[0],b[1]);P.labels.forEach(l=>{l.alpha=.75+.25*Math.sin(P.realNow*2);});}
  const g=P.fxWorld.clear();
  for(const p of P.particles){p.age+=real;const k=p.age/p.dur;if(k>=1)continue;
   if(p.ring){const r=p.r0+(p.r1-p.r0)*k;g.lineStyle(2,p.color,(1-k)*.9).drawEllipse(p.x,p.y,r,r*.55);if(p.runes)for(let i=0;i<6;i++){const an=i/6*Math.PI*2+k*2;g.lineStyle(0).beginFill(0xffd27a,(1-k)).drawRect(p.x+Math.cos(an)*r-1.5,p.y+Math.sin(an)*r*.55-1.5,3,3).endFill();}continue;}
   p.vy+=p.g*real;p.x+=p.vx*real;p.y+=p.vy*real;g.lineStyle(0).beginFill(p.color,(1-k)*(p.rune?1:.95)).drawRect(p.x-p.size/2,p.y-p.size/2,p.size,p.size).endFill();}
  P.particles=P.particles.filter(p=>p.age<p.dur);
  for(const fl of P.floaters){fl.age+=real;fl.t.position.set(fl.x,fl.y-fl.age*22);fl.t.alpha=Math.max(0,1-fl.age/1.4);}
  P.floaters=P.floaters.filter(fl=>{if(fl.age>=1.4){fl.t.destroy(true);return false;}return true;});
  // ---- screen UI
  const gameRight=scene.__towerShopUI?.sidebarX||W,hud=get('HUDPanel')[0],hudBottom=hud?scene.getLayer('UI').convertInverseCoords(hud.getX(),hud.getY()+hud.getHeight(),0,[0,0])[1]:56*s;
  const dim=P.dim.clear(),hl=P.hl.clear(),allowed=[];P.uiRects=[];
  const st=P.story,cinematic=!!st?.cinematic;
  // dusk for the closing story, letterbox for cinematics
  P.dusk+=((P.stepId==='closing'?1:0)-P.dusk)*Math.min(1,real*.8);P.sky+=((st?.sky?1:0)-P.sky)*Math.min(1,real*1.2);
  if(P.dusk>.01)dim.beginFill(0x2a1150,.42*P.dusk).drawRect(0,0,W,H).endFill();
  if(P.sky>.01){dim.beginFill(0x07041a,.55*P.sky).drawRect(0,0,W,H*.62).endFill();for(let i=0;i<70;i++){const x=(i*397.3%W),y=(i*211.7%(H*.58)),tw=.5+.5*Math.sin(P.realNow*(1.3+i%5*.4)+i);dim.beginFill(i%7?0xfff3d6:0xd7b8ff,P.sky*(.25+.6*tw)).drawCircle(x,y,(i%9?1:1.8)*s).endFill();}}
  if(cinematic){const bar=Math.round(H*.09);dim.beginFill(0x000000,.92).drawRect(0,0,W,bar).drawRect(0,H-bar,W,bar).endFill();
   for(let k=0;k<10;k++){const e=(10-k)*W*.012,a=.045;dim.beginFill(0x05030c,a).drawRect(0,bar,e,H-2*bar).drawRect(W-e,bar,e,H-2*bar).endFill();}}   // soft side vignette
  // title card
  if(st&&st.card>0){st.card-=real;const k=Math.min(1,(3.2-st.card)/.6)*Math.min(1,st.card/.6);P.cardTitle.text=st.def.Title||'';P.cardSub.text=(st.def.Subtitle||'').toUpperCase();P.cardTitle.alpha=P.cardSub.alpha=k;P.cardTitle.style.fontSize=f(34,18);P.cardSub.style.fontSize=f(13,9);P.cardTitle.position.set(W/2,H*.42);P.cardSub.position.set(W/2,H*.42+34*s);if(st.card<=0)P.nextLine();}
  else{P.cardTitle.alpha=P.cardSub.alpha=0;}
  // sketch (closing story)
  {const want=st?.sketch?1:0;P.sketch.alpha+=(want-P.sketch.alpha)*Math.min(1,real*4);const t=kit.tex(story.Art?.Sketch);if(t){P.sketch.texture=t;const k=Math.min(W*.28/t.width,H*.3/t.height);P.sketch.scale.set(k);P.sketch.position.set(W/2,H*.3);P.sketch.rotation=-.03;}}
  // dialogue box (modal story)
  P.d.root.visible=!!st&&st.card<=0&&!!P.d.line;
  if(P.d.root.visible){P.d.update(real);const w=Math.min(860*s,W-32*s),h=Math.max(156*s,112/display),y=cinematic?H-Math.round(H*.09)-h-10*s:H-h-18*s;P.d.layout((W-w)/2,y,w,h,s,display);allowed.push(P.d.next,P.d.skip,{id:'story_panel',hit:(x,yy)=>x>=P.d.rect.x&&x<P.d.rect.x+P.d.rect.w&&yy>=P.d.rect.y&&yy<P.d.rect.y+P.d.rect.h});P.uiRects.push(P.d.rect);}
  // tour (step 1): spotlight each HUD element in turn
  P.tip.visible=P.mode==='tour';
  if(P.tip.visible){
   const item=P.steps[P.step].Tour[P.tour],kind=item[0],r=o=>P.screenRect(o);let target=null;
   if(kind==='Gold'){const t=r(get('MoneyText')[0]);if(t)target={x:t.x-34*s,y:t.y-4*s,w:t.w+40*s,h:t.h+8*s};}
   else if(kind==='Lives'){const t=r(get('LivesText')[0]);if(t)target={x:t.x-34*s,y:t.y-4*s,w:t.w+40*s,h:t.h+8*s};}
   else if(kind==='Wave'){const t=r(get('WaveText')[0]);if(t)target={x:t.x-34*s,y:t.y-4*s,w:t.w+40*s,h:t.h+8*s};}
   else if(kind==='Shop')target=r(get('TowerShopBox')[0]);
   else{const m=scene.__towerShopUI;if(m)target={x:m.left,y:m.top,w:m.right-m.left,h:m.bottom-m.top};}
   dim.beginFill(0x030512,.58).drawRect(0,0,W,H);if(target&&target.w>0)dim.beginHole().drawRoundedRect(target.x-6*s,target.y-6*s,target.w+12*s,target.h+12*s,8*s).endHole();dim.endFill();
   if(target){hl.lineStyle(2*s,0xffc463,.6+.4*Math.sin(P.realNow*5)).drawRoundedRect(target.x-6*s,target.y-6*s,target.w+12*s,target.h+12*s,8*s);}
   if(kind==='Field'){const pp=P.points().map(p=>toScreen(p.X,p.Y));hl.lineStyle(3*s,0xffb35c,.75);pp.forEach((p,i)=>i?hl.lineTo(p[0],p[1]):hl.moveTo(p[0],p[1]));}
   const tw=Math.min(340*s,W-40*s),th=Math.max(120*s,90/display);let tx=target?target.x+target.w/2-tw/2:W/2-tw/2,ty=target?target.y+target.h+16*s:H/2-th/2;
   if(ty+th>H-12*s)ty=target?target.y-th-16*s:H-th-12*s;if(kind==='Shop'||kind==='Field'){tx=Math.max(12*s,(target?target.x:W)-tw-20*s);ty=H/2-th/2;if(kind==='Field'){tx=W*.06;ty=H*.12+hudBottom;}}
   tx=Math.max(12*s,Math.min(W-tw-12*s,tx));ty=Math.max(12*s,ty);
   P.tipPlate.clear().beginFill(0x07050f,.95).lineStyle(1.3*s,0xc9a45e,.95).drawRoundedRect(tx,ty,tw,th,8*s).endFill();
   P.tipTitle.text=item[1];P.tipTitle.style.fontSize=f(15,11);P.tipTitle.position.set(tx+16*s,ty+12*s);P.tipBody.text=item[2];P.tipBody.style.fontSize=f(17,12);P.tipBody.style.wordWrapWidth=tw-32*s;P.tipBody.position.set(tx+16*s,ty+36*s);
   u.place(P.tipNext,tx+tw-74*s,ty+th-22*s,120*s,Math.max(28*s,22/display),f(11,9));P.tipNext.text.text=P.tour===P.steps[P.step].Tour.length-1?'BEGIN':'CONTINUE';allowed.push(P.tipNext);P.uiRects.push({x:tx,y:ty,w:tw,h:th});
  }
  // gameplay guidance for the current objective: highlight box + persistent animated arrow on the live target
  P.drawGuide(P.mode==='play'&&!archive,real,toScreen,zoom,s,W,H,gameRight,hl);
  // objective chip + skip
  P.obj.visible=!!P.objective&&P.mode==='play'&&!archive;
  if(P.obj.visible){const ow=Math.min(380*s,gameRight*.46),sp=scene.__selectedPanel?.screenRect,oy=hudBottom+10*s;
   let ox=14*s;if(sp&&sp.w>0&&sp.x<ox+ow&&sp.x+sp.w>ox&&sp.y<oy+140*s)ox=sp.x+sp.w+12*s;/* never cover the open tower panel (upgrade step) */P.objText.text=P.objective;P.objText.style.fontSize=f(17,12);P.objText.style.wordWrapWidth=ow-28*s;const oh=34*s+P.objText.height+40*s;
   P.objPlate.clear().beginFill(0x07050f,.88).lineStyle(1.2*s,0xc9a45e,.85).drawRoundedRect(ox,oy,ow,oh,7*s).endFill().lineStyle(0).beginFill(0xff8a3d,.9).drawRect(ox,oy+8*s,3*s,oh-16*s).endFill();
   P.objLabel.style.fontSize=f(9,7);P.objLabel.position.set(ox+14*s,oy+9*s);P.objText.position.set(ox+14*s,oy+24*s);
   P.skipArm=Math.max(0,P.skipArm-real);u.place(P.skipBtn,ox+ow-74*s,oy+oh-18*s,128*s,Math.max(24*s,20/display),f(9,7.5));P.skipBtn.text.text=P.skipArm>0?'CONFIRM SKIP?':P.replay?'END TUTORIAL':'SKIP TUTORIAL';allowed.push(P.skipBtn);P.uiRects.push({x:ox,y:oy,w:ow,h:oh});}
  // comms panel (non-modal; bottom-left, clear of shop, discovery and boss UI)
  if(P.comm){P.comm.age+=real;const c=P.comm,k=Math.min(1,c.age/.25)*Math.min(1,(c.dur-c.age)/.4);P.cm.alpha=Math.max(0,k);if(c.age>=c.dur)P.comm=null;
   const cw=Math.min(400*s,gameRight*.5),pw=64*s,cx=14*s;P.cmText.text=c.text;P.cmText.style.fontSize=f(16,11.5);P.cmText.style.lineHeight=f(16,11.5)*1.2;P.cmText.style.wordWrapWidth=cw-pw-34*s;const ch=Math.max(pw+14*s,P.cmText.height+40*s),cy=H-ch-16*s;
   P.cmPlate.clear().beginFill(0x07050f,.9).lineStyle(1.2*s,0xc9a45e,.85).drawRoundedRect(cx,cy,cw,ch,7*s).endFill().lineStyle(0).beginFill(0x1b1233,1).drawRoundedRect(cx+8*s,cy+8*s,pw,ch-16*s,5*s).endFill();
   const tex=kit.portrait(c.speaker,c.expr);if(tex){P.cmPortrait.texture=tex;P.cmPortrait.scale.set((ch-20*s)/tex.height);}P.cmPortrait.position.set(cx+8*s+pw/2,cy+ch-9*s);P.cmPortrait.visible=!!tex;
   const sp=story.Speakers[c.speaker];P.cmName.text=sp?.Name||c.speaker;P.cmName.style.fill=sp?.Color||'#f2dca4';P.cmName.style.fontSize=f(12,9);P.cmName.position.set(cx+pw+22*s,cy+9*s);P.cmText.position.set(cx+pw+22*s,cy+27*s);}
  else P.cm.alpha=0;
  // banner
  if(P.mode==='banner'){P.banner+=real;const k=Math.min(1,P.banner/.5)*Math.min(1,(3.4-P.banner)/.5);P.bannerTitle.alpha=P.bannerSub.alpha=Math.max(0,k);P.bannerTitle.style.fontSize=f(40,20);P.bannerSub.style.fontSize=f(13,9);P.bannerTitle.position.set(gameRight/2,H*.4);P.bannerSub.position.set(gameRight/2,H*.4+38*s);P.bannerSub.text=P.killsTotal+' CONSTRUCTS STOPPED   /   0 LIVES LOST';
   for(let i=0;i<3;i++){const an=P.realNow*1.7+i*2.1;hl.beginFill(0xffd27a,.6*k).drawCircle(gameRight/2+Math.cos(an)*260*s,H*.4+Math.sin(an*1.3)*40*s,2.2*s).endFill();}
   if(P.banner>=3.4){P.bannerTitle.alpha=P.bannerSub.alpha=0;P.stepId='closing';P.objective='';P.play('PrologueClosing',()=>P.finish());}}
  else{P.bannerTitle.alpha=P.bannerSub.alpha=0;}
  if(P.toast){P.toast.age+=real;const k=Math.min(1,P.toast.age/.15)*Math.min(1,(2.2-P.toast.age)/.4);P.toastText.text=P.toast.text;P.toastText.style.fontSize=f(15,11);P.toastText.position.set(gameRight/2,hudBottom+30*s+Math.max(0,.15-P.toast.age)*40*s);P.toastText.alpha=Math.max(0,k);if(P.toast.age>=2.2)P.toast=null;}
  else P.toastText.alpha=0;
  // ---- input
  const action=P.mode==='leaving'||archive?u.input([]):u.input(allowed);P.d.paint(u.hover);u.paint(P.tipNext,u.hover==='tour_next');u.paint(P.skipBtn,u.hover==='skip_tutorial');
  const key=gdjs.evtTools.input.wasKeyJustPressed(scene,'Space')||gdjs.evtTools.input.wasKeyJustPressed(scene,'Return');
  const wasTour=P.mode==='tour';   // one key press never both closes a dialogue and advances the tour
  if(P.mode==='story'&&st&&st.card<=0){if(action==='story_skip'){scene.__audio?.play('UIClick');P.endStory();}else if(action==='story_next'||action==='story_panel'||key){if(P.d.typing())P.d.finishTyping();else P.nextLine();}}
  else if(P.mode==='story'&&st&&st.card>0&&(key||action==='story_panel')){st.card=0;P.nextLine();}
  if(wasTour&&(action==='tour_next'||key)){scene.__audio?.play('UIClick');if(++P.tour>=P.steps[P.step].Tour.length)P.next();}
  if(action==='skip_tutorial'){scene.__audio?.play('UIClick');if(P.skipArm>0)P.skip();else P.skipArm=3;}
};
 // ---------------------------------------------------------- training logic (before native combat each frame)
 P.tick=()=>{
  const time=scene.getTimeManager(),dt=Math.min(.2,Math.max(0,time.getElapsedTime()/1000));P.now+=dt;P.stepAge=(P.stepAge||0)+dt;
  if(P.mode==='intro'){P.mode='story';P.stepId='opening';P.play('PrologueOpening',()=>{P.propFade=true;P.enter(0);});}
  P.waveTick(dt);
  if(P.mode!=='play')return;
  const fp=scene.__freePlacement,stars=P.towers('StarCannonTower'),blooms=P.towers('NebulaBloomTower');
  if(fp&&fp.pads!==P.pads)fp.pads=P.pads;
  // A refused build click (off the pad, or anything else on the map): nothing is bought, the arrow stays, and the
  // player is told where to build; the red zones flash.
  if(fp&&(fp.rejects||0)>P.rejectsSeen){P.rejectsSeen=fp.rejects;if(!['ui','gold'].includes(fp.lastReject)){P.toast={text:T.PadHint||'Place the tower on the highlighted pad!',age:0};P.flash=.6;}}
  const playPressed=()=>{const want=sv.get('PlayWaveRequested').getAsBoolean()||!sv.get('IndexBlocksInput').getAsBoolean()&&gdjs.evtTools.input.wasKeyJustPressed(scene,'Space');if(want)sv.get('PlayWaveRequested').setBoolean(false);return want;};
  // Selling the Star Cannon mid-training returns to the placement steps instead of stalling.
  if(['train','upgrade'].includes(P.stepId)&&!stars.length&&!P.wave){P.comms(['Warden','worried','Meriamnya hilang? Pasang lagi Star Cannon dulu.']);P.enter(P.steps.findIndex(s=>s.Id==='select'));return;}
  switch(P.stepId){
   case 'select':if(fp?.active&&fp.type==='StarCannonTower')P.next();else if(stars.length){P.enter(P.steps.findIndex(s=>s.Id==='train'));}break;
   case 'place':if(sv.get('PlacementCommitted').getAsBoolean()&&stars.length||stars.length&&!fp?.active)P.next();else if(!fp?.active&&P.stepAge>.3){P.enter(P.steps.findIndex(s=>s.Id==='select'));}break;
   case 'train':if(!P.wave&&playPressed()){P.retryPending=false;P.startWave(P.retries?'Retry':'Training');}break;
   case 'upgrade':{const t=stars.find(o=>o.getVariables().get('Path'+(T.UpgradePath||1)+'Level').getAsNumber()>0);if(t){P.comms(T.Comms.Upgraded);P.next();}break;}
   case 'bloom':if(blooms.length&&!fp?.active){P.comms(T.Comms.Bloomed);P.next();}break;
   case 'final':if(!P.wave&&!P.completed&&playPressed())P.startWave('Final');break;
  }
 };
}
P.tick();
