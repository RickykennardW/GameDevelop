// Galactic Campaign: five chapters / one persistent service; all UI nodes are allocated once.
// Presentation only: unlocks, saves and launching stay in campaign-service.js (game.__campaign).
const scene=runtimeScene,game=scene.getGame(),C=game.__campaign,input=game.getInputManager();
let ui=scene.__levelsUI;
// First-time players (no PrologueDone) go straight into the Prologue training stage. Leaving it unfinished sets the
// in-memory prologueBypass, so Levels stays usable for the rest of the session (it is offered again next launch).
if(!ui&&!C.save.PrologueDone&&!C.prologueBypass&&C.startPrologue(false)){gdjs.evtTools.runtimeScene.replaceScene(scene,C.config.GameplayScene,false);return;}
if(!ui&&(!C.available(C.selected)||C.known.get(C.selected)?.Prologue)){const f=C.defaultLevel();C.selected=f.Id;C.chapter=f.Chapter;}   // the Prologue is never a Levels selection
if(!ui){
 const u=game.__campaignWidgets(scene),destroyUI=u.dispose;ui=scene.__levelsUI=Object.assign(u,{age:0,chapter:C.chapter,selected:C.selected,transition:null,disposed:false,bgMix:1,notice:'',noticeAge:0,panelAge:1,shown:''});C.active=null;C.replay=false;
 ui.bg=[scene.createObject('CampaignBackdrop'),scene.createObject('CampaignBackdrop')];ui.bg.forEach((o,i)=>{o.setLayer('');o.setZOrder(i);o.setAnimationName('Chapter'+ui.chapter);});ui.bgFront=0;
 const images=game.getImageManager(),tex={},art={medal_available:'assets/ui/campaign/blender/ui_medal_available.png',medal_locked:'assets/ui/campaign/blender/ui_medal_locked.png',medal_boss:'assets/ui/campaign/blender/ui_medal_boss.png',lock:'assets/ui/campaign/blender/ui_lock.png',emblem_c1:'assets/ui/campaign/blender/ui_emblem_c1.png',emblem_c2:'assets/ui/campaign/blender/ui_emblem_c2.png',emblem_c3:'assets/ui/campaign/blender/ui_emblem_c3.png',emblem_c4:'assets/ui/campaign/blender/ui_emblem_c4.png',emblem_c5:'assets/ui/campaign/blender/ui_emblem_c5.png',icon_waves:'assets/ui/campaign/blender/ui_icon_waves.png',icon_gold:'assets/ui/campaign/blender/ui_icon_gold.png',icon_lives:'assets/ui/campaign/blender/ui_icon_lives.png',plate_launch:'assets/ui/campaign/blender/ui_plate_launch.png',plate_back:'assets/ui/campaign/blender/ui_plate_back.png',frame_panel:'assets/ui/campaign/blender/ui_frame_panel.png',frame_card:'assets/ui/campaign/blender/ui_frame_card.png',banner:'assets/ui/campaign/blender/ui_banner.png'};if(scene.getVariables().has('CampaignUIArt'))Object.assign(art,scene.getVariables().get('CampaignUIArt').toJSObject());for(const ch of C.config.Chapters)art['chapter'+ch.Id]='assets/ui/campaign/chapter_'+ch.Id+'.svg';ui.tex=tex;ui.artReady=false;
 const SERIF="'Cinzel','Palatino Linotype',Georgia,serif",SANS=SERIF,BODY="'Cormorant Garamond','Palatino Linotype',Georgia,serif";
 const GOLD=['#fff1c9','#e7c47c','#b38943'],gold=(size,extra={})=>({fontFamily:SERIF,fontSize:size,fill:GOLD,fillGradientStops:[0,.55,1],fontWeight:'bold',dropShadow:true,dropShadowColor:'#000000',dropShadowBlur:6,dropShadowDistance:2,dropShadowAlpha:.75,...extra});
 const T=(value,style,parent=ui.root,ax=.5)=>{const t=new PIXI.Text(value,style);t.anchor.set(ax,.5);parent.addChild(t);t.base=style.fontSize;return t;};
 const caps=(size,color,spacing,parent,ax)=>T('',{fontFamily:SANS,fontSize:size,fill:color,letterSpacing:spacing,fontWeight:'600',dropShadow:true,dropShadowColor:'#000000',dropShadowBlur:4,dropShadowDistance:1,dropShadowAlpha:.8},parent,ax);
 const S=(key,parent=ui.root)=>{const s=new PIXI.Sprite(PIXI.Texture.EMPTY);s.anchor.set(.5);s.artKey=key;parent.addChild(s);(ui.sprites||(ui.sprites=[])).push(s);return s;};
 const nine=(key,parent=ui.root,b=40)=>{const n=new PIXI.NineSlicePlane(PIXI.Texture.WHITE,b,b,b,b);n.artKey=key;n.visible=false;parent.addChild(n);(ui.nines||(ui.nines=[])).push(n);return n;};
 // soft radial glow texture, generated once
 const glowCanvas=document.createElement('canvas');glowCanvas.width=glowCanvas.height=128;const gx=glowCanvas.getContext('2d'),rg=gx.createRadialGradient(64,64,0,64,64,64);rg.addColorStop(0,'rgba(255,255,255,1)');rg.addColorStop(.35,'rgba(255,255,255,.45)');rg.addColorStop(1,'rgba(255,255,255,0)');gx.fillStyle=rg;gx.fillRect(0,0,128,128);ui.glowTex=PIXI.Texture.from(glowCanvas);
 const glow=(parent,tint)=>{const g=new PIXI.Sprite(ui.glowTex);g.anchor.set(.5);g.blendMode=PIXI.BLEND_MODES.ADD;g.tint=tint;parent.addChild(g);return g;};
 // backdrop shading: vignette + calm bands behind text and panels
 ui.shade=new PIXI.Graphics();ui.root.addChild(ui.shade);ui.stars=new PIXI.Graphics();ui.stars.blendMode=PIXI.BLEND_MODES.ADD;ui.root.addChild(ui.stars);ui.motes=Array.from({length:70},()=>({x:Math.random(),y:Math.random(),r:.6+Math.random()*1.6,ph:Math.random()*6.28,sp:.004+Math.random()*.012}));
 // header
 ui.back=u.button('back','');ui.back.frame.visible=false;ui.back.plate=S('plate_back',ui.back.container);ui.back.container.addChildAt(ui.back.plate,0);ui.back.text.destroy();ui.back.text=T('BACK',{fontFamily:SERIF,fontSize:17,fill:'#efe3c4',fontWeight:'bold',letterSpacing:1},ui.back.container);ui.back.chev=new PIXI.Graphics();ui.back.container.addChild(ui.back.chev);
 ui.kicker=caps(12,'#d9bf86',7);ui.kicker.text='STARFALL BASTION';ui.ornament=new PIXI.Graphics();ui.root.addChild(ui.ornament);
 ui.title=T('GALACTIC CAMPAIGN',gold(42,{letterSpacing:3}));ui.subtitle=caps(12,'#c9cbe0',8);ui.subtitle.text='CELESTIAL DEFENSE COMMAND';
 // chapter cards
 ui.tabs=C.config.Chapters.map(ch=>{const container=new PIXI.Container();ui.root.addChild(container);const b={id:'chapter'+ch.Id,container,enabled:true,visible:true,chapterId:ch.Id};
  b.mask=new PIXI.Graphics();container.addChild(b.mask);b.art=new PIXI.Sprite(PIXI.Texture.EMPTY);b.art.anchor.set(.5);b.art.mask=b.mask;container.addChild(b.art);
  b.fade=new PIXI.Graphics();container.addChild(b.fade);b.glow=glow(container,0xffc56a);b.frame=nine('frame_card',container,34);b.emblem=S('emblem_c'+ch.Id,container);b.lock=S('lock',container);
  b.text=caps(11,'#d8b874',2,container,0);b.text.text='CHAPTER 0'+ch.Id;b.name=T(ch.ShortName.toUpperCase(),{fontFamily:SERIF,fontSize:21,fill:'#f3ead2',fontWeight:'bold',letterSpacing:1,dropShadow:true,dropShadowBlur:5,dropShadowAlpha:.9,dropShadowDistance:1},container,0);
  try{b.gray=new PIXI.ColorMatrixFilter();b.gray.desaturate();}catch(e){b.gray=null;}return b;});
 // chapter briefing
 ui.banner=S('banner');ui.bannerEmblem=S('emblem_c1');ui.chapterLabel=caps(13,'#d8bc80',6,ui.root,0);ui.chapterRule=new PIXI.Graphics();ui.root.addChild(ui.chapterRule);
 ui.chapterTitle=T('',gold(36,{letterSpacing:1}),ui.root,0);ui.description=T('',{fontFamily:BODY,fontWeight:'500',fontSize:19,fill:'#d6d3e4',fontStyle:'italic',wordWrap:true,wordWrapWidth:640,dropShadow:true,dropShadowBlur:4,dropShadowAlpha:.9,dropShadowDistance:1},ui.root,0);
 // level path
 ui.links=new PIXI.Graphics();ui.root.addChild(ui.links);ui.sparks=new PIXI.Graphics();ui.sparks.blendMode=PIXI.BLEND_MODES.ADD;ui.root.addChild(ui.sparks);ui.orbit=new PIXI.Graphics();ui.orbit.blendMode=PIXI.BLEND_MODES.ADD;ui.root.addChild(ui.orbit);
 ui.nodes=C.config.Levels.slice(0,5).map((_,i)=>{const container=new PIXI.Container();ui.root.addChild(container);const halo=glow(container,0xffbf5a),medal=S(i===4?'medal_boss':'medal_available',container),lock=S('lock',container);
  const number=T('',{fontFamily:SERIF,fontSize:30,fill:GOLD,fillGradientStops:[0,.55,1],fontWeight:'bold',dropShadow:true,dropShadowBlur:4,dropShadowAlpha:.9,dropShadowDistance:1},container),tag=new PIXI.Graphics();container.addChild(tag);
  const state=caps(10,'#d9d4e8',2,container),boss=T('BOSS',gold(13,{letterSpacing:2}),container);return{id:'level'+(i+1),container,halo,medal,lock,number,tag,state,boss,frame:tag,enabled:true,visible:true};});
 // mission briefing panel
 ui.detailPanel=new PIXI.Graphics();ui.root.addChild(ui.detailPanel);ui.panelFrame=nine('frame_panel',ui.root,56);ui.panel=new PIXI.Container();ui.root.addChild(ui.panel);
 ui.missionId=caps(12,'#e8bf78',3,ui.panel);ui.mission=T('',gold(23,{letterSpacing:.7,align:'center'}),ui.panel);ui.missionArtMask=new PIXI.Graphics();ui.panel.addChild(ui.missionArtMask);ui.missionArtBg=new PIXI.Sprite(PIXI.Texture.EMPTY);ui.missionArtBg.anchor.set(.5);ui.missionArtBg.alpha=.4;try{ui.missionArtBg.filters=[new PIXI.BlurFilter(6)];}catch(e){}ui.panel.addChild(ui.missionArtBg);ui.missionArt=new PIXI.Sprite(PIXI.Texture.EMPTY);ui.missionArt.anchor.set(.5);ui.missionArt.mask=ui.missionArtMask;ui.missionArtBg.mask=ui.missionArtMask;ui.panel.addChild(ui.missionArt);
 ui.missionArtFrame=new PIXI.Graphics();ui.panel.addChild(ui.missionArtFrame);ui.bossBadge=new PIXI.Graphics();ui.panel.addChild(ui.bossBadge);ui.bossTag=caps(12,'#ffda9a',1,ui.panel);
 ui.details=new PIXI.Container();ui.panel.addChild(ui.details);ui.stats=['waves','gold','lives'].map(k=>({
  icon:S('icon_'+k,ui.details),
  value:T('',{fontSize:18,fill:'#fff0ce'},ui.details),
  label:T('',{fontSize:12,fill:'#d7cde6'},ui.details)
 }));
 ui.divider=new PIXI.Graphics();ui.panel.addChild(ui.divider);ui.hint=T('',{fontFamily:BODY,fontWeight:'500',fontSize:17,fill:'#d4d0e2',fontStyle:'italic',align:'center',wordWrap:true,wordWrapWidth:300,lineHeight:21},ui.panel);ui.hint.__i18nRaw=true;
 ui.launch={id:'launch',container:new PIXI.Container(),enabled:true,visible:true};ui.root.addChild(ui.launch.container);ui.launch.halo=glow(ui.launch.container,0xffc463);ui.launch.plate=S('plate_back',ui.launch.container);ui.launch.shine=S('plate_back',ui.launch.container);ui.launch.shine.blendMode=PIXI.BLEND_MODES.ADD;ui.launch.shine.alpha=0;
 ui.launch.text=T('LAUNCH MISSION',gold(22,{letterSpacing:3}),ui.launch.container);
 // footer progress
 ui.progress=caps(12,'#d8d1e6',5);ui.progressLine=new PIXI.Graphics();ui.root.addChild(ui.progressLine);ui.noticeText=T('',{fontFamily:BODY,fontWeight:'600',fontSize:18,fill:'#ffcf9a',fontStyle:'italic',dropShadow:true,dropShadowBlur:4,dropShadowAlpha:1,dropShadowDistance:1});
 // Chapter 1 > TUTORIAL: replays the whole Prologue (opening story, training, closing story) in replay mode.
 ui.tutorial={id:'tutorial',container:new PIXI.Container(),enabled:true,visible:true};ui.root.addChild(ui.tutorial.container);ui.tutorial.halo=glow(ui.tutorial.container,0xffb35c);ui.tutorial.plate=new PIXI.Graphics();ui.tutorial.container.addChild(ui.tutorial.plate);
 ui.tutorial.text=T('TUTORIAL',{fontFamily:SERIF,fontSize:15,fill:GOLD,fillGradientStops:[0,.55,1],fontWeight:'bold',letterSpacing:3,dropShadow:true,dropShadowBlur:3,dropShadowAlpha:.9,dropShadowDistance:1},ui.tutorial.container);
 ui.tutorial.sub=T('PROLOGUE',{fontFamily:SERIF,fontSize:9,fill:'#cdb8ef',letterSpacing:3},ui.tutorial.container);
// DEV (preview builds only): UNLOCK ALL LEVELS for this session. C.devOpen lives in memory only, so the saved campaign is never changed.
ui.dev={id:'devUnlock',container:new PIXI.Container(),enabled:true,visible:game.isPreview?.()===true};ui.root.addChild(ui.dev.container);ui.dev.plate=new PIXI.Graphics();ui.dev.container.addChild(ui.dev.plate);
ui.dev.text=T('DEV: UNLOCK ALL',{fontFamily:SERIF,fontSize:12,fill:'#9fe3c9',fontWeight:'bold',letterSpacing:2},ui.dev.container);
 // art: Blender-rendered pieces listed in CampaignConfig.UIArt, loaded on demand
 game.__starfallFonts||=(()=>{const v=scene.getVariables().has('UIFonts')?scene.getVariables().get('UIFonts').toJSObject():{},url=f=>{const r=game.getGameData().resources.resources.find(x=>x.name===f),file=r?r.file:f;return game.getResourceLoader?.().getFullUrl?.(file)||file;},faces=[['Cinzel',v.Title,{weight:'400 900'}],['Cormorant Garamond',v.Body,{weight:'300 700'}],['Cormorant Garamond',v.Italic,{weight:'300 700',style:'italic'}]].filter(f=>f[1]&&typeof FontFace!=='undefined').map(([n,f,d])=>new FontFace(n,'url("'+url(f)+'")',d).load().then(face=>{document.fonts.add(face);}).catch(()=>{}));return Promise.all(faces);})();
 game.__starfallFonts.then(()=>{if(ui.disposed)return;const visit=n=>{if(n instanceof PIXI.Text)n.dirty=true;for(const c of n.children||[])visit(c);};visit(ui.root);ui.key='';});
 const apply=()=>{for(const s of ui.sprites)if(tex[s.artKey])s.texture=tex[s.artKey];for(const n of ui.nines)if(tex[n.artKey]){n.texture=tex[n.artKey];n.visible=true;}ui.key='';};
 Promise.all(Object.entries(art).map(([k,path])=>images.loadResource(path).then(()=>{tex[k]=images.getPIXITexture(path);}).catch(()=>{}))).then(()=>{if(ui.disposed)return;ui.artReady=true;apply();});
 const gameplay=game.getSceneAndExtensionsData(C.config.GameplayScene).sceneData,vars=new gdjs.VariablesContainer(gameplay.variables),conf=vars.get('AudioConfig').toJSObject();ui.audioConfig=conf;ui.sound=scene.getSoundManager();ui.music=null;ui.unlocked=false;
 const maps=vars.has('ChapterMaps')?vars.get('ChapterMaps').getChild('Maps'):null;ui.missionImage=id=>{const m=maps&&maps.hasChild(id)?maps.getChild(id):null;return m&&m.hasChild('Image')?m.getChild('Image').getAsString():'';};
 ui.mapTex={};ui.loadMission=id=>{const path=ui.missionImage(C.known.get(id)?.MapId||id);if(!path||ui.mapTex[path]!==undefined)return;ui.mapTex[path]=null;images.loadResource(path).then(()=>{if(ui.disposed)return;ui.mapTex[path]=images.getPIXITexture(path);ui.key='';}).catch(()=>{});};
 let saved=game.__celestialAudioSettings;try{if(!saved)saved=JSON.parse(localStorage.getItem(conf.StorageKey)||'null');}catch(e){}ui.settings=game.__celestialAudioSettings={Master:conf.Master,Music:conf.MusicVolume,UI:conf.UIVolume,SFX:conf.SFXVolume,MuteMusic:false,MuteSFX:false,...saved};
 ui.unlock=()=>{if(ui.disposed||ui.unlocked)return;if(typeof Howler!=='undefined')Howler.volume();const ctx=typeof Howler!=='undefined'?Howler.ctx:null;Promise.resolve(ctx?.state==='suspended'?ctx.resume():null).then(()=>{if(ui.disposed||!ctx||ctx.state!=='running')return;ui.unlocked=true;const s=ui.settings;if(!s.MuteMusic){ui.sound.playSoundOnChannel(conf.Music.SacredVoidTemple.File,1000,true,s.Master*s.Music/100,1);ui.music=ui.sound.getSoundOnChannel(1000);}}).catch(()=>{});};
 ui.cue=key=>{const s=ui.settings,d=conf.SFX[key];if(ui.unlocked&&!s.MuteSFX&&d)ui.sound.playSoundOnChannel(d.File,1020,false,s.Master*(key==='UIClick'?s.UI:s.SFX)/100*d.Gain,1);};
 document.addEventListener('pointerdown',ui.unlock);document.addEventListener('touchstart',ui.unlock,{passive:true});document.addEventListener('keydown',ui.unlock);if(game.__starfallMenuAudioReady)ui.unlock();
 ui.go=(target,id)=>{if(ui.transition)return false;if(id&&!C.launch(id))return false;ui.cue('UIClick');ui.transition={target,age:0};return true;};
 ui.chooseChapter=n=>{if(!C.chapterUnlocked(n)){ui.notice='Complete '+(n-1)+'-5 to unlock Chapter '+n;ui.noticeAge=3;ui.cue('InvalidAction');return false;}if(ui.chapter!==n){ui.chapter=C.chapter=n;ui.selected=C.config.Levels.find(l=>l.Chapter===n&&C.available(l.Id))?.Id||n+'-1';ui.bgFront=1-ui.bgFront;const o=ui.bg[ui.bgFront];o.setAnimationName('Chapter'+n);o.setZOrder(1);ui.bg[1-ui.bgFront].setZOrder(0);ui.bgMix=0;}return true;};
 ui.chooseLevel=id=>{if(!C.available(id)){ui.notice='Complete the previous mission to unlock '+id;ui.noticeAge=3;ui.cue('InvalidAction');return false;}ui.selected=C.selected=id;ui.cue('UIClick');return true;};
 ui.dispose=()=>{if(ui.disposed)return;ui.disposed=true;if(ui.transition)game.__starfallMenuAudioReady=ui.unlocked;document.removeEventListener('pointerdown',ui.unlock);document.removeEventListener('touchstart',ui.unlock);document.removeEventListener('keydown',ui.unlock);ui.music?.stop();for(const b of ui.tabs){b.art.mask=null;}ui.missionArt.mask=null;ui.missionArtBg.mask=null;destroyUI();ui.glowTex.destroy(true);const canvas=game.getRenderer().getCanvas();if(canvas)canvas.style.cursor='default';};
 if(!gdjs.__campaignSceneCallbacks){gdjs.__campaignSceneCallbacks=true;gdjs.callbacksRuntimeSceneUnloading.push(s=>{s.__levelsUI?.dispose();s.__campaignRun?.dispose();});}
}
const dt=Math.min(.1,Math.max(0,scene.getTimeManager().getElapsedTime()/1000));ui.age+=dt;ui.noticeAge=Math.max(0,ui.noticeAge-dt);ui.bgMix=Math.min(1,ui.bgMix+dt/.5);ui.panelAge=Math.min(1,ui.panelAge+dt/.28);
const vw=Math.round(gdjs.RuntimeGameRenderer.getWindowInnerWidth()),vh=Math.round(gdjs.RuntimeGameRenderer.getWindowInnerHeight());if(game.getAdaptGameResolutionAtRuntime())game.setAdaptGameResolutionAtRuntime(false);
if(Number.isFinite(vw)&&Number.isFinite(vh)&&vw>=64&&vh>=64&&!document.hidden){const factor=Math.max(1,960/vw,540/vh),w=Math.round(vw*factor),h=Math.round(vh*factor);if(game.getGameResolutionWidth()!==w||game.getGameResolutionHeight()!==h){game.setGameResolutionSize(w,h);scene.onGameResolutionResized();}}
{const R=game.getRenderer(),pr=R.getPIXIRenderer(),tr=R.getThreeRenderer?.(),dpr=Math.min(2,Math.max(1,window.devicePixelRatio||1));if(pr&&pr.resolution!==dpr){pr.resolution=dpr;const w=game.getGameResolutionWidth(),h=game.getGameResolutionHeight();if(tr){tr.setPixelRatio(dpr);tr.setSize(w,h,false);}pr.resize(w,h);}const root=scene.getRenderer().getRendererObject();if(root.scale.x!==1||root.scale.y!==1)root.scale.set(1);} // HiDPI: draw at the screen's pixel density (max 2x) so art stays sharp; input stays in CSS pixels. GDevelop scales the scene root by canvas pixels / game width, so it is reset to 1 (PIXI already applies the resolution).
// One 1280x720 design canvas, scaled uniformly and centred; the backdrop alone covers the full window.
const {W,H,s,display}=ui.screen(),ox=(W-1280*s)/2,oy=(H-720*s)/2,X=x=>ox+x*s,Y=y=>oy+y*s,font=(n,min=9)=>Math.max(n*s,min/display),chapter=C.config.Chapters[ui.chapter-1],level=C.known.get(ui.selected),visibleLevels=C.visibleLevels(),done=visibleLevels.filter(l=>C.save.Completed[l.Id]).length,total=visibleLevels.length;
if(ui.shown!==ui.selected){ui.shown=ui.selected;ui.panelAge=0;ui.loadMission(ui.selected);}
const language=game.__i18n.lang;
if(ui.language!==language){ui.language=language;game.__i18n.refresh(ui.root);}
const key=[W,H,display,ui.chapter,ui.selected,C.frontier(),ui.artReady,!!C.devOpen,language,!!C.save.Completed[level.Id]].join(':');
for(const name of ['','CampaignUI']){const l=scene.getLayer(name);l.setCameraZoom(1);l.setCameraX(W/2);l.setCameraY(H/2);}
for(const [i,o]of ui.bg.entries()){o.setScale(1);o.setScale(Math.max(W/o.getWidth(),H/o.getHeight())*1.03);o.setPosition((W-o.getWidth())/2+Math.sin(ui.age*.05)*6*s,(H-o.getHeight())/2+Math.cos(ui.age*.04)*3*s);o.setOpacity(255*(i===ui.bgFront?ui.bgMix:1));}
const fit=(sprite,w,h)=>{const t=sprite.texture;if(t&&t.width>1){const k=Math.min(w/t.width,h/t.height);sprite.scale.set(k);}else sprite.scale.set(0);};
const setText=(t,value,size,min,maxW)=>{
 if(t.text!==value)t.text=value;t.scale.set(1);
 if(maxW)game.__typography.fit(t,size>=16?'card':'caption',{width:maxW,size,scale:s,display,min,rows:2,preserve:true});
 else t.style.fontSize=font(size,min);
};
const mapPath=ui.missionImage(level.MapId||level.Id),mapTex=ui.mapTex[mapPath];
const ACC=[0xff8a3d,0x3fd6e0,0x8be06a,0x8fc8ff,0xb48cff],acc=ACC[(ui.chapter-1)%5];ui.acc=acc;
if(ui.key!==key||ui.mapShown!==mapTex){
 ui.key=key;ui.mapShown=mapTex;
 // shading: vignette, calm bands behind the header, briefing and footer
 const g=ui.shade.clear();g.beginFill(0x04030a,.38).drawRect(0,0,W,H).endFill();g.beginFill(0x05040c,.55).drawRect(0,0,W,Y(122)).endFill();
 for(let k=0;k<10;k++){g.beginFill(0x020107,.05).drawRect(0,Y(122)+k*4*s,W,4*s).endFill();}
 for(let k=0;k<16;k++){const x0=X(560+k*20);g.beginFill(0x030208,.5*(1-k/16)).drawRect(k?x0:0,Y(232),k?20*s:x0+20*s,160*s).endFill();}for(let k=1;k<8;k++)g.beginFill(0x030208,.5*(1-k/8)).drawRect(0,Y(392+(k-1)*6),X(560),6*s).endFill();g.beginFill(0x030208,.62).drawRect(0,Y(660),W,H-Y(660)).endFill();
 for(let k=0;k<12;k++){const a=.06;g.beginFill(0x000000,a).drawRect(0,0,(12-k)*W*.012,H).drawRect(W-(12-k)*W*.012,0,(12-k)*W*.012,H).endFill();}
 // header
 ui.back.container.position.set(X(98),Y(50));ui.back.rect={x:X(26),y:Y(30),w:150*s,h:42*s};ui.back.plate.width=150*s;ui.back.plate.height=47*s;if(ui.back.plate.texture===PIXI.Texture.EMPTY)ui.back.plate.scale.set(0);
 setText(ui.back.text,'BACK',17,11,100*s);ui.back.text.position.set(14*s,0);ui.back.chev.clear().lineStyle(2.4*s,0xe0c27e,1).moveTo(-41*s,-7*s).lineTo(-49*s,0).lineTo(-41*s,7*s);
 setText(ui.kicker,'STARFALL BASTION',12,8);ui.kicker.position.set(X(640),Y(22));setText(ui.title,'GALACTIC CAMPAIGN',42,20);ui.title.position.set(X(640),Y(60));setText(ui.subtitle,'CELESTIAL DEFENSE COMMAND',12,8);ui.subtitle.position.set(X(640),Y(98));
 const o=ui.ornament.clear(),kw=ui.kicker.width/2+16*s;o.lineStyle(1*s,0xb48f4c,.8);for(const sg of [-1,1]){o.moveTo(X(640)+sg*kw,Y(22)).lineTo(X(640)+sg*(kw+230*s),Y(22));o.beginFill(0xe0bd78).drawPolygon([X(640)+sg*kw,Y(22)-3*s,X(640)+sg*(kw+5*s),Y(22),X(640)+sg*kw,Y(22)+3*s,X(640)+sg*(kw-5*s),Y(22)]).endFill();}
 o.lineStyle(1*s,0x8e7547,.6).moveTo(X(400),Y(80)).lineTo(X(880),Y(80));
 // chapter cards
 // Only player-visible chapters get a card (the secret chapter has no slot, silhouette or placeholder).
 const shown=ui.tabs.filter(b=>C.chapterVisible(b.chapterId)),gap=12.5,cw=(1200-(shown.length-1)*gap)/shown.length,ch=92;
 for(const b of ui.tabs){b.visible=shown.includes(b);b.container.visible=b.visible;}
 shown.forEach((b,i)=>{const n=b.chapterId,unlocked=C.chapterUnlocked(n),sel=n===ui.chapter,cx=40+cw/2+i*(cw+gap),cy=172;b.container.position.set(X(cx),Y(cy));b.rect={x:X(cx-cw/2),y:Y(cy-ch/2),w:cw*s,h:ch*s};b.w=cw*s;b.h=ch*s;b.unlocked=unlocked;b.sel=sel;
  b.mask.clear().beginFill(0xffffff).drawRect(-cw/2*s,-ch/2*s,cw*s,ch*s).endFill();
  const base=ui.tex['chapter'+n];
  if(base&&base.width>1){if(!b.artTex||b.artTex.baseTexture!==base.baseTexture){const fw=base.width*.5,fh=fw*ch/cw;b.artTex=new PIXI.Texture(base.baseTexture,new PIXI.Rectangle(base.width*.27,base.height*.3,fw,fh));}b.art.texture=b.artTex;b.art.width=cw*s;b.art.height=ch*s;}
  b.art.filters=!unlocked&&b.gray?[b.gray]:null;b.art.alpha=unlocked?(sel?1:.78):.4;
  const f=b.fade.clear();f.beginFill(0x05040b,unlocked?.15:.45).drawRect(-cw/2*s,-ch/2*s,cw*s,ch*s).endFill();for(let k=0;k<8;k++)f.beginFill(0x05040b,.09).drawRect(-cw/2*s,(-ch/2+ch*.35+k*ch*.08)*s,cw*s,ch*.08*s).endFill();
  if(b.frame.visible||ui.tex.frame_card){b.frame.width=(cw+10)*s;b.frame.height=(ch+10)*s;b.frame.scale.set(1);b.frame.width=(cw+10)*s/1;b.frame.position.set(-(cw+10)/2*s,-(ch+10)/2*s);}
  b.frame.alpha=sel?1:unlocked?.55:.35;b.frame.tint=sel?0xffffff:0xb8a888;
  b.glow.width=(cw+60)*s;b.glow.height=(ch+40)*s;b.glow.visible=sel;b.glow.tint=ACC[i];
  b.emblem.position.set((-cw/2+36)*s,10*s);fit(b.emblem,46*s,46*s);b.emblem.alpha=unlocked?1:.45;
  b.lock.position.set((cw/2-24)*s,(-ch/2+22)*s);fit(b.lock,26*s,26*s);b.lock.visible=!unlocked;
  b.text.text='CHAPTER 0'+n;b.text.style.fontSize=font(10.5,7);b.text.position.set((-cw/2+68)*s,4*s);b.text.alpha=unlocked?1:.6;
  b.name.style.fontSize=font(20,10);b.name.position.set((-cw/2+67)*s,25*s);b.name.alpha=unlocked?1:.55;b.name.scale.set(Math.min(1,(cw-80)*s/Math.max(1,b.name.width/b.name.scale.x)));});
 // chapter briefing
 ui.banner.position.set(X(76),Y(296));fit(ui.banner,64*s,128*s);ui.banner.artKey='banner_c'+ui.chapter;if(ui.tex[ui.banner.artKey])ui.banner.texture=ui.tex[ui.banner.artKey];ui.bannerEmblem.artKey='emblem_c'+ui.chapter;if(ui.tex[ui.bannerEmblem.artKey])ui.bannerEmblem.texture=ui.tex[ui.bannerEmblem.artKey];ui.bannerEmblem.position.set(X(76),Y(290));fit(ui.bannerEmblem,42*s,42*s);
 setText(ui.chapterLabel,'CHAPTER 0'+ui.chapter,13,8,200*s);ui.chapterLabel.position.set(X(130),Y(250));
 ui.chapterRule.clear().lineStyle(1*s,0xb48f4c,.8).moveTo(ui.chapterLabel.x+ui.chapterLabel.width+12*s,Y(250)).lineTo(ui.chapterLabel.x+ui.chapterLabel.width+150*s,Y(250));
 setText(ui.chapterTitle,chapter.Name.toUpperCase(),36,16);ui.chapterTitle.position.set(X(128),Y(280));ui.chapterTitle.scale.set(Math.min(1,700*s/Math.max(1,ui.chapterTitle.width/ui.chapterTitle.scale.x)));
 setText(ui.description,chapter.Description,19,11);ui.description.style.wordWrapWidth=700*s;ui.description.anchor.set(0,0);ui.description.position.set(X(130),Y(316));
 // level medallions on a gentle celestial path
 const P=[[150,522],[296,456],[442,532],[588,456],[738,512]];ui.links.clear();
 ui.path=[];ui.nodes.forEach((n,i)=>{const [dx,dy]=P[i],x=X(dx),y=Y(dy),id=ui.chapter+'-'+(i+1),available=C.available(id),isDone=!!C.save.Completed[id],selected=ui.selected===id,boss=i===4,size=(boss?168:146)*s,r=size/2;
  n.x=x;n.y=y;n.levelId=id;n.container.position.set(x,y);n.rect={x:x-r,y:y-r,w:2*r,h:2*r};const hr=r*.62;n.hit=(a,b)=>(a-x)**2+(b-y)**2<=hr*hr;n.enabled=true;n.style={r,available,done:isDone,selected,boss};
  const mk=boss?'medal_boss':available?'medal_available':'medal_locked';n.medal.artKey=mk;if(ui.tex[mk])n.medal.texture=ui.tex[mk];n.medal.width=n.medal.height=size;if(n.medal.texture===PIXI.Texture.EMPTY)n.medal.scale.set(0);n.medal.baseScale=n.medal.scale.x;
  n.medal.filters=boss&&!available&&ui.tabs[0].gray?[ui.tabs[0].gray]:null;n.medal.alpha=available?1:.85;
  n.halo.width=n.halo.height=size*1.25;n.halo.visible=available&&n.medal.texture!==PIXI.Texture.EMPTY;n.halo.tint=boss?0xff7a4a:selected?acc:0xffbf5a;
  setText(n.number,id,boss?30:28,13);n.number.position.set(0,boss?3*s:0);n.number.alpha=available?1:.5;
  n.lock.visible=!available;n.lock.position.set(0,(boss?-24:-22)*s);fit(n.lock,(boss?22:20)*s,(boss?22:20)*s);if(!available)n.number.y=boss?12*s:9*s;
  n.boss.visible=boss;if(boss)n.boss.text=isDone?'BOSS  /  CLEARED':'BOSS';n.boss.style.fontSize=font(13,13/display);n.boss.position.set(0,r*.86);
  const label=isDone?'COMPLETED':available?'AVAILABLE':'LOCKED';setText(n.state,label,10,7);n.state.position.set(0,r*.86);n.state.visible=!boss;
  const tw=(boss?n.boss.width:n.state.width)+22*s,th=(boss?21:17)*s;n.tag.clear().lineStyle(1*s,boss?0xc9883f:isDone?0xd8bb76:available?0xa98a52:0x4a475e,.9).beginFill(0x07060e,.9).drawRoundedRect(-tw/2,r*.86-th/2,tw,th,3*s).endFill();n.tag.visible=true;
  n.state.style.fill=isDone?'#f3d58e':available?'#e9e0c8':'#8d8aa2';
  ui.path.push({x,y,available,r});});
 // connection paths: smooth curves between medallion rims
 for(let i=1;i<ui.path.length;i++){const a=ui.path[i-1],b=ui.path[i],ang=Math.atan2(b.y-a.y,b.x-a.x),sx=a.x+Math.cos(ang)*a.r*.66,sy=a.y+Math.sin(ang)*a.r*.66,ex=b.x-Math.cos(ang)*b.r*.66,ey=b.y-Math.sin(ang)*b.r*.66,mx=(sx+ex)/2,my=(sy+ey)/2-(i%2?14:-14)*s;
  b.seg={sx,sy,mx,my,ex,ey,lit:b.available};ui.links.lineStyle(7*s,0x000000,.5).moveTo(sx,sy).quadraticCurveTo(mx,my,ex,ey);if(b.available){ui.links.lineStyle(10*s,acc,.16).moveTo(sx,sy).quadraticCurveTo(mx,my,ex,ey);ui.links.lineStyle(4*s,0xffcf7a,.35).moveTo(sx,sy).quadraticCurveTo(mx,my,ex,ey);}ui.links.lineStyle(1.6*s,b.available?0xd9b467:0x4c4862,b.available?.95:.75).moveTo(sx,sy).quadraticCurveTo(mx,my,ex,ey);}
 // A shared briefing card lays out measured text before allocating the remaining height to the map.
 const compactCard=s*display<.65,pw=compactCard?384:370,px=1240-pw,py=232,ph=compactCard?423:416;
 const pad=compactCard?17:22,center=X(px+pw/2),type=game.__typography;
 const width=(pw-2*pad)*s,cardFit=(text,role,options={})=>type.fit(text,role,{width,scale:s,display,...options});
 const top=Y(py),bottom=Y(py+ph),cardGap=(compactCard?6:10)*s;
 ui.cardRect={x:X(px),y:top,w:pw*s,h:ph*s};
 ui.detailPanel.clear().beginFill(0x0b0916,.94).drawRect(X(px),top,pw*s,ph*s).endFill();
 for(let k=0;k<8;k++)ui.detailPanel.beginFill(acc,.028*(8-k)/8).drawRect(X(px),top+k*10*s,pw*s,10*s).endFill();
 ui.panelFrame.position.set(X(px-8),Y(py-8));ui.panelFrame.width=(pw+16)*s;ui.panelFrame.height=(ph+16)*s;
 ui.panel.position.set(0,0);
 ui.missionId.text=level.Id;ui.mission.text=level.Name.toUpperCase();
 ui.mission.style.letterSpacing=.7*s;ui.missionId.style.letterSpacing=2*s;
 const idSize=cardFit(ui.missionId,'caption',{preserve:true,min:10});
 const title=cardFit(ui.mission,'section',{rows:2,preserve:true});
 ui.missionId.position.set(center,top+(compactCard?18:24)*s+idSize.height/2);
 ui.mission.position.set(center,ui.missionId.y+idSize.height/2+(compactCard?2:4)*s+title.height/2);
 const mapY=ui.mission.y+title.height/2+cardGap;

 const L=ui.launch,buttonW=(pw-2*pad-18)*s,buttonH=Math.max(44*s,24/display);
 L.enabled=C.available(level.Id);L.container.position.set(center,bottom-(compactCard?12:16)*s-buttonH/2);
 L.rect={x:center-buttonW/2,y:L.container.y-buttonH/2,w:buttonW,h:buttonH};
 for(const sp of [L.plate,L.shine]){sp.width=buttonW+12*s;sp.height=buttonH+10*s;if(sp.texture===PIXI.Texture.EMPTY)sp.scale.set(0);}
 L.halo.width=buttonW+52*s;L.halo.height=buttonH+40*s;
 L.text.text='LAUNCH MISSION';L.text.style.letterSpacing=1.3*s;cardFit(L.text,'button',{width:buttonW-36*s,preserve:true});L.text.position.set(0,0);

 ui.hint.text=game.__i18n.t('campaign.briefing.'+level.Id);
 const hint=cardFit(ui.hint,'body',{size:17,rows:3,preserve:true});
 ui.hint.position.set(center,L.rect.y-cardGap-hint.height/2);
 const dividerY=ui.hint.y-hint.height/2-cardGap;
 const d=ui.divider.clear();d.lineStyle(1*s,0x9c7d45,.78).moveTo(X(px+pad),dividerY).lineTo(X(px+pw-pad),dividerY);
 const diamond=3.5*s;d.lineStyle(0).beginFill(0xe2c27c).drawPolygon([center,dividerY-diamond,center+diamond,dividerY,center,dividerY+diamond,center-diamond,dividerY]).endFill();

 const time=level.Survival?.Duration,locale=game.__i18n.lang==='id'?'id-ID':'en-US';
 const format=n=>n.toLocaleString(locale),clock=n=>[Math.floor(n/60),n%60].map(x=>String(x).padStart(2,'0')).join(':');
 const values=[time?clock(time):format(level.Waves.length),format(level.StartingGold),format(level.StartingLives)];
 const labels=[time?'campaign.stat.survival':'campaign.stat.waves','campaign.stat.gold','tutorial.lives'],column=width/3,icon=22*s,iconGap=5*s;
 const measures=ui.stats.map((st,i)=>{
  st.value.text=values[i];st.label.__i18nRaw=true;const caption=game.__i18n.t(labels[i]);st.label.text=caption[0]+caption.slice(1).toLowerCase();
  return {
   value:cardFit(st.value,'numeric',{width:column-icon-iconGap-8*s,min:12}),
   label:cardFit(st.label,'caption',{width:column-8*s,min:10})
  };
 });
 const labelHeight=Math.max(...measures.map(m=>m.label.height)),valueHeight=Math.max(icon,...measures.map(m=>m.value.height));
 const statLabelY=dividerY-cardGap-labelHeight/2,statValueY=statLabelY-labelHeight/2-3*s-valueHeight/2;
 for(const [i,st] of ui.stats.entries()){
  const cx=center+(i-1)*column,v=measures[i].value,group=(st.icon.texture!==PIXI.Texture.EMPTY?icon+iconGap:0)+v.width;
  st.icon.position.set(cx-group/2+icon/2,statValueY);fit(st.icon,icon,icon);st.value.position.set(cx+group/2-v.width/2,statValueY);
  st.label.position.set(cx,statLabelY);
 }

 const x=X(px+pad),mapHeight=Math.max(1,statValueY-valueHeight/2-cardGap-mapY);
 ui.thumbnailRect={x,y:mapY,w:width,h:mapHeight};
 ui.missionArtMask.clear().beginFill(0xffffff).drawRect(x,mapY,width,mapHeight).endFill();
 if(mapTex){
  ui.missionArt.texture=ui.missionArtBg.texture=mapTex;
  fit(ui.missionArt,width,mapHeight);ui.missionArtBg.scale.set(Math.max(width/mapTex.width,mapHeight/mapTex.height));
 }
 ui.missionArt.visible=ui.missionArtBg.visible=!!mapTex;
 ui.missionArt.position.set(center,mapY+mapHeight/2);ui.missionArtBg.position.copyFrom(ui.missionArt.position);
 const mf=ui.missionArtFrame.clear();
 if(!mapTex)mf.beginFill(0x0a0912,.9).drawRect(x,mapY,width,mapHeight).endFill();
 mf.lineStyle(1*s,0xc9a45e,.82).drawRect(x,mapY,width,mapHeight);
 const badge=ui.bossBadge.clear();
 ui.bossTag.visible=!!level.Boss;
 if(level.Boss){
  ui.bossTag.text=C.save.Completed[level.Id]?'BOSS  /  CLEARED':'BOSS';
  const metric=cardFit(ui.bossTag,'caption',{width:width-28*s,preserve:true});
  const w=metric.width+18*s,h=metric.height+8*s,y=mapY+mapHeight-h-5*s;
  badge.lineStyle(1*s,0xc99056,.9).beginFill(0x100b1a,.94).drawRoundedRect(center-w/2,y,w,h,4*s).endFill();
  ui.bossTag.position.set(center,y+h/2);
 }
 ui.cardLayout={mapY,statValueY,statLabelY,dividerY};
 {
  const B=ui.tutorial,w=252,x=X(40),y=Y(600);
  B.visible=ui.chapter===1;B.container.visible=B.visible;
  B.text.text='TUTORIAL';B.sub.text='PROLOGUE  /  REPLAY';B.text.style.letterSpacing=1.3*s;
  const a=cardFit(B.text,'button',{width:(w-16)*s,size:15,preserve:true});
  const b=cardFit(B.sub,'caption',{width:(w-12)*s,size:11,rows:2});
  const inset=6*s,rowGap=6*s,h=2*inset+rowGap+a.height+b.height;
  B.container.position.set(x+w*s/2,y+h/2);B.rect={x,y,w:w*s,h};
  B.plate.clear().lineStyle(1*s,0xb89c69,.9).beginFill(0x100c1b,.94).drawRoundedRect(-w/2*s,-h/2,w*s,h,6*s).endFill();
  const rule=-h/2+inset+a.height+rowGap/2;
  B.plate.lineStyle(1*s,0x776096,.68).moveTo(-w/2*s+10*s,rule).lineTo(w/2*s-10*s,rule);
  B.text.position.set(0,-h/2+inset+a.height/2);B.sub.position.set(0,h/2-inset-b.height/2);
  B.halo.width=(w+28)*s;B.halo.height=h+18*s;
 }
 {const B=ui.dev,w=190,h=32,cx=1160,cy=690;B.container.visible=B.visible;B.container.position.set(X(cx),Y(cy));B.rect={x:X(cx-w/2),y:Y(cy-h/2),w:w*s,h:h*s};
  B.plate.clear().lineStyle(1.2*s,C.devOpen?0x7fe0b8:0x4f8f7a,.95).beginFill(C.devOpen?0x123528:0x0c1a18,.92).drawRoundedRect(-w/2*s,-h/2*s,w*s,h*s,5*s).endFill();
  setText(B.text,C.devOpen?'DEV: ALL UNLOCKED':'DEV: UNLOCK ALL',12,8,(w-16)*s);B.text.position.set(0,0);}
 // footer: real completion count and bar
 setText(ui.progress,done+' / '+total+' MISSIONS COMPLETE'+(C.save.Completed[C.config.Levels.at(-1).Id]?'   /   CAMPAIGN COMPLETE':''),12,8);ui.progress.position.set(X(640),Y(680));
 const bw=440,bx=640-bw/2,by=699,pl=ui.progressLine.clear();pl.beginFill(0x0b0a14,.9).lineStyle(1*s,0x5a4a2e,.9).drawRect(X(bx),Y(by),bw*s,5*s).endFill();pl.lineStyle(0).beginFill(0xd6b066,1).drawRect(X(bx)+1*s,Y(by)+1*s,(bw-2)*s*done/total,3*s).endFill();
 for(let i=1;i<total;i++)pl.beginFill(0x000000,.55).drawRect(X(bx+bw*i/total)-.5*s,Y(by),1*s,5*s).endFill();
 for(const sg of [-1,1])pl.beginFill(0xe0bd78).drawPolygon([X(640+sg*(bw/2+10)),Y(by+2.5)-3*s,X(640+sg*(bw/2+15)),Y(by+2.5),X(640+sg*(bw/2+10)),Y(by+2.5)+3*s,X(640+sg*(bw/2+5)),Y(by+2.5)]).endFill();
 ui.noticeText.position.set(X(445),Y(632));ui.noticeText.style.fontSize=font(15,10);
}
// per-frame animation: gentle pulses, hover emphasis, moving energy, panel transition
const buttons=[ui.back,...ui.tabs,...ui.nodes,ui.launch,ui.tutorial,ui.dev];
const notice=ui.noticeAge>0?ui.notice:'';if(ui.noticeText.text!==notice)ui.noticeText.text=notice;ui.noticeText.visible=!!notice;ui.noticeText.alpha=Math.min(1,ui.noticeAge*2);
const allowed=ui.transition?[]:buttons;const action=ui.input(allowed);
const t=ui.age,pulse=.5+.5*Math.sin(t*2.2);
for(const b of ui.tabs){const hot=ui.hover===b.id;b.glow.alpha=b.sel?.22+.1*pulse:0;b.frame.alpha=b.sel?1:hot&&b.unlocked?.85:b.unlocked?.55:.35;if(b.unlocked)b.art.alpha+=((b.sel||hot?1:.78)-b.art.alpha)*Math.min(1,dt*8);}
ui.back.plate.alpha=ui.hover==='back'?1:.88;ui.back.text.style.fill=ui.hover==='back'?'#fff3d2':'#efe3c4';
for(const n of ui.nodes){const a=n.style;if(!a)continue;const hot=ui.hover===n.id&&a.available,k=n.medal.baseScale*(hot?1.05:1);n.medal.scale.x+=(k-n.medal.scale.x)*Math.min(1,dt*12);n.medal.scale.y=n.medal.scale.x;
 n.halo.alpha=a.available?(a.selected?.32+.18*pulse:.1+.06*pulse)+(hot?.12:0):0;}
{const g=ui.stars.clear();for(const m of ui.motes){m.y-=m.sp*dt*.6;if(m.y<0){m.y=1;m.x=Math.random();}const a=.25+.35*(.5+.5*Math.sin(t*1.3+m.ph));g.beginFill(m.r>1.6?ui.acc:0xfff3d6,a).drawCircle(m.x*W,m.y*H,m.r*s).endFill();}}
{const o=ui.orbit.clear(),n=ui.nodes.find(n=>n.style&&n.style.selected);if(n){const R=n.style.r*.78;for(let k=0;k<3;k++){const a0=t*.8+k*2.094;o.lineStyle(2*s,ui.acc,.55).moveTo(n.x+R*Math.cos(a0),n.y+R*Math.sin(a0)).arc(n.x,n.y,R,a0,a0+1.1);}o.lineStyle(1*s,0xffe2a0,.18).drawCircle(n.x,n.y,R+6*s);}}
// energy motes travel along unlocked path segments
const sp=ui.sparks.clear();for(const p of ui.path||[]){const g=p.seg;if(!g||!g.lit)continue;for(let k=0;k<3;k++){const u=((t*.28+k/3)%1),q=1-u,x=q*q*g.sx+2*q*u*g.mx+u*u*g.ex,y=q*q*g.sy+2*q*u*g.my+u*u*g.ey,al=Math.sin(Math.PI*u);sp.beginFill(0xffd27a,.55*al).drawCircle(x,y,2.4*s).endFill();sp.beginFill(ui.acc,.18*al).drawCircle(x,y,8*s).endFill();}}
// launch button: hover sheen, press, disabled
{const L=ui.launch,hot=ui.hover==='launch'&&L.enabled,pressed=hot&&ui.pressed==='launch'&&input.isMouseButtonPressed(0),k=pressed?.96:hot?1.025:1;L.container.scale.x+=(k-L.container.scale.x)*Math.min(1,dt*14);L.container.scale.y=L.container.scale.x;
 L.shine.alpha+=((hot?.28:0)-L.shine.alpha)*Math.min(1,dt*10);L.halo.alpha=L.enabled?.16+.08*pulse+(hot?.14:0):0;L.plate.tint=L.enabled?0xffffff:0x5c5a66;L.text.alpha=L.enabled?1:.55;}
// Mission briefing fades in when the selection changes.
ui.panel.alpha=1-Math.pow(1-ui.panelAge,3);
{const B=ui.tutorial,hot=ui.hover==='tutorial';B.halo.alpha=B.visible?.1+.06*pulse+(hot?.16:0):0;const k=hot?1.03:1;B.container.scale.x+=(k-B.container.scale.x)*Math.min(1,dt*14);B.container.scale.y=B.container.scale.x;}
if(action==='back'||!ui.transition&&gdjs.evtTools.input.wasKeyJustPressed(scene,'Escape'))ui.go(C.config.MenuScene);
else if(action==='devUnlock'){C.devOpen=!C.devOpen;ui.notice=C.devOpen?'DEV: every level and chapter is open for this session (save unchanged)':'DEV: unlocks restored to your saved progress';ui.noticeAge=3;ui.cue('UIClick');if(!C.devOpen&&!C.available(ui.selected)){const f=C.defaultLevel();ui.chooseChapter(f.Chapter);ui.chooseLevel(f.Id);}}
else if(action==='tutorial'){if(!ui.transition&&C.startPrologue(true))ui.go(C.config.GameplayScene);}
else if(action==='launch')ui.go(C.config.GameplayScene,ui.selected);
else if(action.startsWith('chapter')){ui.chooseChapter(Number(action.slice(7)));ui.cue('UIClick');}
else if(action.startsWith('level'))ui.chooseLevel(ui.nodes[Number(action.slice(5))-1].levelId);
if(ui.transition){ui.transition.age+=dt;ui.root.alpha=Math.max(0,1-ui.transition.age/.3);if(ui.music)ui.music.setVolume(ui.settings.Music/100*ui.settings.Master/100*ui.root.alpha);if(ui.transition.age>=.3&&!ui.transition.requested){ui.transition.requested=true;gdjs.evtTools.runtimeScene.replaceScene(scene,ui.transition.target,false);}}
const canvas=game.getRenderer().getCanvas();if(canvas)canvas.style.cursor=ui.hover&&!ui.transition?'pointer':'default';
