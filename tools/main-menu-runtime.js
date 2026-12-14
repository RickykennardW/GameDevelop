// Starfall Bastion title scene. The gameplay scene remains its own initializer.
const scene=runtimeScene,game=scene.getGame(),input=game.getInputManager();
game.__starfallHoverStep ||= ((current,target,dt)=>current+(target-current)*(1-Math.exp(-dt*16)));
let menu=scene.__mainMenu;
if(!menu){
 const config=scene.getVariables().get('MenuConfig').toJSObject();
 menu=scene.__mainMenu={config,age:0,down:false,pressed:'',hover:'',focus:'',transition:null,disposed:false,layoutCount:0,exitAttempts:0,sceneRequests:0};
 menu.objects=Object.fromEntries(['MenuBackground','MenuTitle','MenuStart','MenuExit','MenuStartLabel','MenuExitLabel','MenuSubtitle','MenuStatus'].map(n=>[n,scene.getObjects(n)[0]||scene.createObject(n)]));
 // Settings is drawn only (no native frame/label objects); Start and Exit mirror their native objects.
 menu.buttons=['Start','Settings','Exit'].map(id=>({id,frame:menu.objects['Menu'+id]||null,label:menu.objects['Menu'+id+'Label']||null,scale:1}));
 const gameplay=game.getSceneAndExtensionsData(config.GameplayScene).sceneData;
 const audio=new gdjs.VariablesContainer(gameplay.variables.filter(v=>v.name==='AudioConfig')).get('AudioConfig').toJSObject();
 let saved=game.__celestialAudioSettings;try{if(!saved)saved=JSON.parse(localStorage.getItem(audio.StorageKey)||'null');}catch(e){}
 menu.settings={Master:audio.Master,Music:audio.MusicVolume,SFX:audio.SFXVolume,UI:audio.UIVolume,MuteMusic:false,MuteSFX:false,...saved};
 menu.audioConfig=audio;menu.audio={music:null,unlocked:false,starts:0,clicks:0,gain:0};
 const sound=scene.getSoundManager();
 menu.unlock=()=>{
  if(menu.disposed||menu.audio.unlocked)return;
  if(typeof Howler!=='undefined')Howler.volume();
  const ctx=typeof Howler!=='undefined'?Howler.ctx:null;
  Promise.resolve(ctx?.state==='suspended'?ctx.resume():null).then(()=>{
   if(menu.disposed||!ctx||ctx.state!=='running')return;
   menu.audio.unlocked=true;game.__starfallMenuAudioReady=true;
   const s=menu.settings;
   if(s.MuteMusic||!s.Master||!s.Music)return;
   sound.playSoundOnChannel(audio.Music.SacredVoidTemple.File,1000,true,0,1);menu.audio.music=sound.getSoundOnChannel(1000);menu.audio.starts++;
  }).catch(()=>{});
 };
 menu.clickSound=()=>{const s=menu.settings,d=audio.SFX.UIClick;if(!menu.audio.unlocked||s.MuteSFX||!s.Master)return;sound.playSoundOnChannel(d.File,1020,false,s.Master/100*s.UI/100*d.Gain*100,1);menu.audio.clicks++;};
 document.addEventListener('pointerdown',menu.unlock);document.addEventListener('keydown',menu.unlock);document.addEventListener('touchstart',menu.unlock,{passive:true});
 if(game.__starfallMenuAudioReady)menu.unlock();
 const parent=scene.getLayer('MenuUI').getRenderer().getRendererObject();
 menu.fade=new PIXI.Graphics();menu.fade.interactive=false;menu.fade.zIndex=100;parent.addChild(menu.fade);
 menu.particles=new PIXI.Container();menu.particles.interactive=false;menu.particles.interactiveChildren=false;menu.particles.zIndex=1;parent.addChild(menu.particles);
 for(let i=0;i<18;i++){const star=new PIXI.Graphics();star.beginFill(i%3?0xc1b8ec:0xc4e5ff).drawCircle(0,0,i%4?1:1.5).endFill();menu.particles.addChild(star);}

 // Title presentation: Blender key art (MenuBackground) + PIXI logo, command plates and starfall, in bundled fonts.
 const TITLE="'Cinzel','Palatino Linotype',Georgia,serif",BODY="'Cormorant Garamond','Palatino Linotype',Georgia,serif";
 const ui=menu.ui=new PIXI.Container();ui.interactive=false;ui.interactiveChildren=false;ui.zIndex=2;parent.addChild(ui);parent.sortableChildren=true;
 const T=(style,ax=.5)=>{const t=new PIXI.Text('',style);t.anchor.set(ax,.5);ui.addChild(t);return t;};
 const gold=(size,extra={})=>({fontFamily:TITLE,fontSize:size,fontWeight:'700',fill:['#fff4d2','#ecc97f','#a97b36'],fillGradientStops:[0,.5,1],dropShadow:true,dropShadowColor:'#000000',dropShadowBlur:10,dropShadowDistance:3,dropShadowAlpha:.85,...extra});
 const glowCanvas=document.createElement('canvas');glowCanvas.width=glowCanvas.height=128;{const g=glowCanvas.getContext('2d'),r=g.createRadialGradient(64,64,0,64,64,64);r.addColorStop(0,'rgba(255,255,255,1)');r.addColorStop(.4,'rgba(255,255,255,.35)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,128,128);}
 ui.glowTex=PIXI.Texture.from(glowCanvas);
 try{const lift=new PIXI.ColorMatrixFilter();lift.brightness(1.3,false);const sat=new PIXI.ColorMatrixFilter();sat.saturate(.15,true);menu.objects.MenuBackground.getRendererObject().filters=[lift,sat];}catch(e){}
 ui.shade=new PIXI.Graphics();ui.addChild(ui.shade);
 ui.streaks=new PIXI.Graphics();ui.streaks.blendMode=PIXI.BLEND_MODES.ADD;ui.addChild(ui.streaks);ui.falling=[];ui.nextStar=1.2;
 ui.logoGlow=new PIXI.Sprite(ui.glowTex);ui.logoGlow.anchor.set(.5);ui.logoGlow.tint=0xb07cff;ui.logoGlow.blendMode=PIXI.BLEND_MODES.ADD;ui.addChild(ui.logoGlow);
 ui.kicker=T({fontFamily:TITLE,fontSize:13,fontWeight:'600',fill:'#d8bd85',letterSpacing:9,dropShadow:true,dropShadowBlur:4,dropShadowAlpha:.9,dropShadowDistance:1});ui.kicker.text='CELESTIAL DEFENSE COMMAND';
 ui.title=T(gold(96,{fontWeight:'900',letterSpacing:4}));ui.title.text='STARFALL';
 ui.title2=T(gold(44,{letterSpacing:26}));ui.title2.text='BASTION';
 ui.sheenMask=new PIXI.Text('STARFALL',gold(96,{fontWeight:'900',letterSpacing:4,dropShadow:false}));ui.sheenMask.anchor.set(.5);ui.addChild(ui.sheenMask);
 ui.sheen=new PIXI.Graphics();ui.sheen.blendMode=PIXI.BLEND_MODES.ADD;ui.sheen.mask=ui.sheenMask;ui.addChild(ui.sheen);
 ui.ornament=new PIXI.Graphics();ui.addChild(ui.ornament);
 ui.tagline=T({fontFamily:BODY,fontSize:22,fontStyle:'italic',fontWeight:'500',fill:'#e4dcf0',dropShadow:true,dropShadowBlur:6,dropShadowAlpha:1,dropShadowDistance:1});
 ui.plates=menu.buttons.map(b=>{const c=new PIXI.Container();ui.addChild(c);const halo=new PIXI.Sprite(ui.glowTex);halo.anchor.set(.5);halo.tint=b.id==='Start'?0xffc463:b.id==='Settings'?0x8fc8ff:0xb48cff;halo.blendMode=PIXI.BLEND_MODES.ADD;c.addChild(halo);
  const plate=new PIXI.Sprite(PIXI.Texture.EMPTY);plate.anchor.set(.5);c.addChild(plate);const shine=new PIXI.Sprite(PIXI.Texture.EMPTY);shine.anchor.set(.5);shine.blendMode=PIXI.BLEND_MODES.ADD;shine.alpha=0;c.addChild(shine);
  const marks=new PIXI.Graphics();c.addChild(marks);const label=new PIXI.Text('',gold(b.id==='Start'?24:19,{letterSpacing:5,dropShadowBlur:4,dropShadowDistance:1}));label.anchor.set(.5);c.addChild(label);return{button:b,c,halo,plate,shine,marks,label};});
 ui.status=T({fontFamily:BODY,fontSize:18,fontStyle:'italic',fontWeight:'600',fill:'#ffd9a0',align:'center',wordWrap:true,wordWrapWidth:520,dropShadow:true,dropShadowBlur:4,dropShadowAlpha:1,dropShadowDistance:1});
 ui.footer=T({fontFamily:TITLE,fontSize:10,fontWeight:'600',fill:'#8f87a8',letterSpacing:4},1);ui.footer.text='STARFALL BASTION';
 const images=game.getImageManager(),plateArt='assets/ui/campaign/blender/ui_plate_back.png';
 images.loadResource(plateArt).then(()=>{if(menu.disposed)return;const t=images.getPIXITexture(plateArt);for(const p of ui.plates){p.plate.texture=t;p.shine.texture=t;}menu.layoutKey='';}).catch(()=>{});
 game.__starfallFonts||=(()=>{const v=scene.getVariables().has('UIFonts')?scene.getVariables().get('UIFonts').toJSObject():{},url=f=>{const r=game.getGameData().resources.resources.find(x=>x.name===f),file=r?r.file:f;return game.getResourceLoader?.().getFullUrl?.(file)||file;},faces=[['Cinzel',v.Title,{weight:'400 900'}],['Cormorant Garamond',v.Body,{weight:'300 700'}],['Cormorant Garamond',v.Italic,{weight:'300 700',style:'italic'}]].filter(f=>f[1]&&typeof FontFace!=='undefined').map(([n,f,d])=>new FontFace(n,'url("'+url(f)+'")',d).load().then(face=>{document.fonts.add(face);}).catch(()=>{}));return Promise.all(faces);})();
 game.__starfallFonts.then(()=>{if(menu.disposed)return;const visit=n=>{if(n instanceof PIXI.Text)n.dirty=true;for(const c of n.children||[])visit(c);};visit(ui);menu.layoutKey='';});
 // Settings: Language / Bahasa (English, Bahasa Indonesia). The choice is a device preference (game.__i18n), saved
 // at once; every visible text is re-rendered in the new language without a restart.
 {const S=menu.settingsUI={open:false,age:0,pressed:'',hover:''},root=new PIXI.Container();root.zIndex=90;root.visible=false;parent.addChild(root);S.root=root;
  S.shade=new PIXI.Graphics();S.panel=new PIXI.Graphics();root.addChild(S.shade,S.panel);
  const t=(style,ax=.5)=>{const x=new PIXI.Text('',style);x.anchor.set(ax,.5);root.addChild(x);return x;};
  S.title=t(gold(30,{letterSpacing:6}));S.title.text='SETTINGS';
  S.label=t({fontFamily:TITLE,fontSize:13,fontWeight:'700',fill:'#d8bd85',letterSpacing:4});
  S.note=t({fontFamily:BODY,fontSize:16,fontStyle:'italic',fontWeight:'600',fill:'#cfc6e4',align:'center',wordWrap:true,wordWrapWidth:380});
  S.options=['en','id'].map(lang=>{const c=new PIXI.Container();root.addChild(c);const g=new PIXI.Graphics();c.addChild(g);const tx=new PIXI.Text('',{fontFamily:TITLE,fontSize:18,fontWeight:'700',fill:'#f2e2bc',letterSpacing:2});tx.anchor.set(0,.5);c.addChild(tx);return{id:'lang_'+lang,lang,c,g,tx};});
  S.close={id:'close',c:new PIXI.Container(),g:new PIXI.Graphics()};S.close.c.addChild(S.close.g);S.close.tx=new PIXI.Text('',gold(16,{letterSpacing:4,dropShadowBlur:3,dropShadowDistance:1}));S.close.tx.anchor.set(.5);S.close.c.addChild(S.close.tx);root.addChild(S.close.c);
  menu.openSettings=()=>{if(menu.transition)return;menu.clickSound();S.open=true;S.age=0;S.pressed='';};
  menu.closeSettings=()=>{S.open=false;S.pressed='';menu.clickSound();};
  menu.setLanguage=lang=>{const I=game.__i18n;if(!I)return;if(I.set(lang)){I.refresh(scene.getRenderer().getRendererObject());I.refresh(parent);menu.layoutKey='';}menu.clickSound();};
  menu.settingsFrame=(mx,my,down,dt)=>{
   S.age+=dt;const a=S.open?Math.min(1,S.age/.18):0;root.visible=S.open;if(!S.open)return;
   const W=game.getGameResolutionWidth(),H=game.getGameResolutionHeight(),s=Math.min(W/1280,H/720,1.5),I=game.__i18n,lang=I?I.lang:'en';
   const type=game.__typography,display=game.getRenderer().getCanvas().getBoundingClientRect().width/W||1;
   const pad=Math.max(22*s,12/display),gap=Math.max(11*s,6/display),pw=Math.min(W-2*pad,Math.max(520*s,290/display));
   const px=(W-pw)/2,in_=r=>mx>=r.x&&mx<r.x+r.w&&my>=r.y&&my<r.y+r.h,ow=pw-2*pad;
   S.label.text='LANGUAGE  /  BAHASA';
   S.note.text='Applies to menus, story and battle text. Your choice is saved on this device.';
   S.close.tx.text='CLOSE';
   const fit=(t,role,size,width=ow,rows=1)=>type.fit(t,role,{size,width,rows,scale:s,display,preserve:true});
   const title=fit(S.title,'screen',30),label=fit(S.label,'caption',13),note=fit(S.note,'body',15,ow,3);
   const cw=200*s+pad,ch=Math.max(44*s,30/display),hits=[];
   fit(S.close.tx,'button',16,cw-2*gap);
   const oh=Math.max(46*s,30/display),ph=2*pad+5*gap+title.height+label.height+2*oh+note.height+ch,py=(H-ph)/2;
   S.shade.clear().beginFill(0x030510,.72*a).drawRect(0,0,W,H).endFill();
   S.panel.clear().beginFill(0x0b0918,.96*a).lineStyle(Math.max(1,2*s),0xc9a45e,.9*a).drawRoundedRect(px,py,pw,ph,10*s).endFill().lineStyle(Math.max(1,s),0x6d5a9a,.6*a).drawRoundedRect(px+6*s,py+6*s,pw-12*s,ph-12*s,7*s);
   let y=py+pad;
   S.title.position.set(W/2,y+title.height/2);S.title.alpha=a;y+=title.height+gap;
   S.label.position.set(W/2,y+label.height/2);S.label.alpha=a;y+=label.height+gap;
   for(const o of S.options){
    const x=px+pad,r={x,y,w:ow,h:oh},sel=o.lang===lang,hot=in_(r);o.rect=r;hits.push(o);
    o.g.clear().beginFill(sel?0x2a2148:hot?0x1c1730:0x120f22,a).lineStyle(Math.max(1,(sel?2:1)*s),sel?0xf0d08a:hot?0xb48cff:0x5a4b7c,a).drawRoundedRect(x,y,ow,oh,6*s).endFill();
    o.g.lineStyle(Math.max(1,1.5*s),sel?0xf0d08a:0x7f70a0,a).drawCircle(x+24*s,y+oh/2,8*s);if(sel)o.g.lineStyle(0).beginFill(0xf0d08a,a).drawCircle(x+24*s,y+oh/2,4.5*s).endFill();
    I?.rawSet?I.rawSet.call(o.tx,I.name(o.lang)):(o.tx.text=o.lang==='en'?'English':'Bahasa Indonesia');o.tx.__i18nSrc=undefined;
    fit(o.tx,'button',18,ow-44*s-gap);o.tx.position.set(x+44*s,y+oh/2);o.tx.alpha=a;y+=oh+gap;
   }
   S.note.position.set(W/2,y+note.height/2);S.note.alpha=a;y+=note.height+gap;
   const cr={x:W/2-cw/2,y,w:cw,h:ch},chot=in_(cr);S.close.rect=cr;hits.push(S.close);
   S.close.g.clear().beginFill(chot?0x3a2b16:0x221a10,a).lineStyle(Math.max(1,1.5*s),chot?0xf7dc9a:0xc9a45e,a).drawRoundedRect(cr.x,cr.y,cw,ch,6*s).endFill();
   S.close.tx.position.set(W/2,cr.y+ch/2);S.close.tx.alpha=a;
   const hit=hits.find(o=>in_(o.rect))?.id||'';S.hover=hit;
   const pressed=down&&!menu.down,released=!down&&menu.down;
   if(pressed){S.pressed=hit;if(!hit&&!in_({x:px,y:py,w:pw,h:ph}))S.pressed='outside';}
   if(released&&S.pressed){const p=S.pressed;S.pressed='';if(p==='outside'&&!hit)menu.closeSettings();else if(p===hit){if(p==='close')menu.closeSettings();else menu.setLanguage(p.slice(5));}}
   if(gdjs.evtTools.input.wasKeyJustPressed(scene,'Escape'))menu.closeSettings();
   const canvas=game.getRenderer().getCanvas();if(canvas&&hit)canvas.style.cursor='pointer';
  };
 }
 menu.begin=()=>{if(menu.transition)return;menu.clickSound();menu.transition={age:0};};
 menu.exit=()=>{
  if(menu.age<(menu.nextExit||0)||menu.transition)return;
  menu.nextExit=menu.age+.5;menu.exitAttempts++;menu.clickSound();
  const renderer=game.getRenderer();let native=false;
  try{native=!!renderer.getElectronRemote?.()||!!(typeof navigator!=='undefined'&&navigator.app?.exitApp);}catch(e){}
  menu.exitPlatform=native?'native':'browser';
  menu.objects.MenuStatus.setString(native?'Closing Starfall Bastion...':'This browser cannot close the game tab. You can close this tab.');
  gdjs.evtTools.runtimeScene.stopGame(scene);
 };
 menu.dispose=()=>{
  if(menu.disposed)return;menu.disposed=true;
  document.removeEventListener('pointerdown',menu.unlock);document.removeEventListener('keydown',menu.unlock);document.removeEventListener('touchstart',menu.unlock);
  menu.audio.music?.stop();menu.fade.destroy();menu.particles.destroy({children:true});menu.ui.sheen.mask=null;menu.ui.destroy({children:true});menu.ui.glowTex.destroy(true);
  const canvas=game.getRenderer().getCanvas();if(canvas)canvas.style.cursor='default';
 };
 if(!gdjs.__starfallMenuCallbacks){gdjs.__starfallMenuCallbacks=true;gdjs.callbacksRuntimeSceneUnloading.push(s=>s.__mainMenu?.dispose());
  // A trusted menu gesture already resumed Howler. Hand it to the existing
  // gameplay audio owner once, without modifying its mixer or saved settings.
  gdjs.callbacksRuntimeScenePostEvents.push(s=>{const g=s.getGame();if(g.__starfallMenuAudioReady&&s.__audio){delete g.__starfallMenuAudioReady;s.__audio.unlock();}});
 }
}
const dt=Math.min(.1,Math.max(0,scene.getTimeManager().getElapsedTime()/1000));menu.age+=dt;
const vw=Math.round(gdjs.RuntimeGameRenderer.getWindowInnerWidth()),vh=Math.round(gdjs.RuntimeGameRenderer.getWindowInnerHeight());
if(game.getAdaptGameResolutionAtRuntime())game.setAdaptGameResolutionAtRuntime(false);
if(Number.isFinite(vw)&&Number.isFinite(vh)&&vw>=64&&vh>=64&&!document.hidden){
 menu.viewport={w:vw,h:vh};
 const factor=Math.max(1,960/vw,540/vh),w=Math.round(vw*factor),h=Math.round(vh*factor);
 if(game.getGameResolutionWidth()!==w||game.getGameResolutionHeight()!==h){game.setGameResolutionSize(w,h);scene.onGameResolutionResized();}
{const R=game.getRenderer(),pr=R.getPIXIRenderer(),tr=R.getThreeRenderer?.(),dpr=Math.min(2,Math.max(1,window.devicePixelRatio||1));if(pr&&pr.resolution!==dpr){pr.resolution=dpr;const w=game.getGameResolutionWidth(),h=game.getGameResolutionHeight();if(tr){tr.setPixelRatio(dpr);tr.setSize(w,h,false);}pr.resize(w,h);}const root=scene.getRenderer().getRendererObject();if(root.scale.x!==1||root.scale.y!==1)root.scale.set(1);} // HiDPI: draw at the screen's pixel density (max 2x) so art stays sharp; input stays in CSS pixels. GDevelop scales the scene root by canvas pixels / game width, so it is reset to 1 (PIXI already applies the resolution).
}
const W=game.getGameResolutionWidth(),H=game.getGameResolutionHeight(),scale=Math.min(W/1280,H/720,1.5),key=[W,H,menu.viewport?.w,menu.viewport?.h].join(':');
const layer=scene.getLayer('MenuUI');layer.setCameraZoom(1);layer.setCameraX(W/2);layer.setCameraY(H/2);
scene.getLayer('').setCameraZoom(1);scene.getLayer('').setCameraX(W/2);scene.getLayer('').setCameraY(H/2);
const O=menu.objects;
function layoutTitle(W,H,s,X,Y,CX){
 const ui=menu.ui,min=(n,m)=>Math.max(n*s,m),g=ui.shade.clear();
 // readability: darken the command column and the screen edges, keep the bastion bright
 for(let k=0;k<24;k++){const x=X(760)*(k/24);g.beginFill(0x05030c,.03*(1-k/24)*1.6).drawRect(0,0,X(760)-x,H).endFill();}
 for(let k=0;k<10;k++){g.beginFill(0x020108,.03).drawRect(0,H-(k+1)*H*.03,W,H*.03*(1+k)).endFill();g.beginFill(0x020108,.02).drawRect(0,0,W,H*.018*(10-k)).endFill();}
 ui.kicker.style.fontSize=min(13,9);ui.kicker.position.set(CX,Y(142));
 ui.title.style.fontSize=ui.sheenMask.style.fontSize=min(96,40);ui.title.position.set(CX,Y(214));ui.sheenMask.position.copyFrom(ui.title.position);
 ui.title2.style.fontSize=min(44,18);ui.title2.style.letterSpacing=26*s;ui.title2.position.set(CX+13*s,Y(286));
 ui.logoGlow.position.set(CX,Y(240));ui.logoGlow.width=760*s;ui.logoGlow.height=300*s;
 const o=ui.ornament.clear(),hw=250*s,yy=Y(328);o.lineStyle(Math.max(1,1.2*s),0xc9a45e,.9);
 for(const sg of [-1,1]){o.moveTo(CX+sg*18*s,yy).lineTo(CX+sg*hw,yy);o.lineStyle(0).beginFill(0xe6c47e).drawPolygon([CX+sg*hw,yy-3*s,CX+sg*(hw+7*s),yy,CX+sg*hw,yy+3*s,CX+sg*(hw-7*s),yy]).endFill();o.lineStyle(Math.max(1,1.2*s),0xc9a45e,.9);}
 o.lineStyle(0).beginFill(0xf1d590).drawPolygon([CX,yy-7*s,CX+8*s,yy,CX,yy+7*s,CX-8*s,yy]).endFill();
 {const kw=ui.kicker.width/2+16*s;for(const sg of [-1,1])o.lineStyle(Math.max(1,s),0x8e7547,.8).moveTo(CX+sg*kw,Y(142)).lineTo(CX+sg*(kw+70*s),Y(142));}
 ui.tagline.text=O.MenuSubtitle.getString();ui.tagline.style.fontSize=min(22,14);ui.tagline.style.wordWrap=true;ui.tagline.style.wordWrapWidth=520*s;ui.tagline.style.align='center';ui.tagline.position.set(CX,Y(366));
 for(const p of ui.plates){const b=p.button;p.c.position.set(b.x,b.y);const w=(b.id==='Start'?340:290)*s,h=(b.id==='Start'?66:56)*s;b.rect={x:b.x-w/2,y:b.y-h/2,w,h};
  for(const sp of [p.plate,p.shine]){if(sp.texture.width>1){sp.width=w;sp.height=h;}else sp.scale.set(0);}
  p.halo.width=w*1.35;p.halo.height=h*2.2;p.label.text=b.label?b.label.getString().toUpperCase():'SETTINGS';p.label.style.letterSpacing=2*s;
  game.__typography.fit(p.label,'button',{size:b.id==='Start'?22:18,width:w*.83,height:h*.8,scale:s,rows:2,preserve:true});p.w=w;p.h=h;}
 ui.status.style.fontSize=min(18,12);ui.status.style.wordWrapWidth=560*s;ui.status.position.set(CX,Y(636));
 ui.footer.style.fontSize=min(10,8);ui.footer.position.set(W-24*s,H-20*s);
}
if(menu.layoutKey!==key){
 menu.layoutKey=key;menu.layoutCount++;menu.geometry={w:W,h:H,scale};
 const displayScale=Math.min((menu.viewport?.w||W)/W,(menu.viewport?.h||H)/H);
 // Keep action labels readable even when the renderer scales a small window.
 O.MenuStartLabel.setCharacterSize(Math.max(18,Math.ceil(12/(scale*displayScale))));
 O.MenuExitLabel.setCharacterSize(Math.max(15,Math.ceil(11/(scale*displayScale))));
 O.MenuSubtitle.setCharacterSize(Math.max(10,Math.ceil(8/(scale*displayScale))));
 O.MenuStatus.setCharacterSize(Math.max(12,Math.ceil(11/(scale*displayScale))));
 O.MenuBackground.setScale(1);const fit=Math.max(W/O.MenuBackground.getWidth(),H/O.MenuBackground.getHeight());O.MenuBackground.setScale(fit);O.MenuBackground.setPosition((W-O.MenuBackground.getWidth())/2,(H-O.MenuBackground.getHeight())/2);
 const ox=(W-1280*scale)/2,oy=(H-720*scale)/2,X=x=>ox+x*scale,Y=y=>oy+y*scale,CX=X(370);menu.columnX=CX;
 O.MenuTitle.setScale(scale);O.MenuTitle.setPosition(CX-O.MenuTitle.getWidth()/2,Y(222)-O.MenuTitle.getHeight()/2);
 for(const button of menu.buttons){button.x=CX;button.y=Y({Start:436,Settings:506,Exit:570}[button.id]);button.baseScale=scale;button.rect={x:button.x-160*scale,y:button.y-36*scale,w:320*scale,h:72*scale};}
 for(const name of ['MenuSubtitle','MenuStatus']){const o=O[name];o.setScale(scale);o.setWrapping(true);o.setWrappingWidth(name==='MenuStatus'?600:500);o.setTextAlignment('center');}
 O.MenuSubtitle.setPosition(CX-250*scale,Y(360));
 O.MenuStatus.setPosition(CX-300*scale,Y(640));
 for(const o of [O.MenuTitle,O.MenuStart,O.MenuExit,O.MenuStartLabel,O.MenuExitLabel,O.MenuSubtitle,O.MenuStatus])o.setOpacity(0);
 layoutTitle(W,H,scale,X,Y,CX);
 menu.fade.clear().beginFill(0x030510).drawRect(0,0,W,H).endFill();
}
const mx=gdjs.evtTools.input.getCursorX(scene,'MenuUI',0),my=gdjs.evtTools.input.getCursorY(scene,'MenuUI',0),down=input.isMouseButtonPressed(0);
const hit=menu.buttons.find(b=>mx>=b.rect.x&&mx<b.rect.x+b.rect.w&&my>=b.rect.y&&my<b.rect.y+b.rect.h)?.id||'';
menu.hover=menu.transition?'':hit;
if(down&&!menu.down&&!menu.transition)menu.pressed=hit;
const settingsOpen=!!menu.settingsUI?.open;
if(!settingsOpen){
 if(!down&&menu.down&&!menu.transition&&menu.pressed&&menu.pressed===hit){if(hit==='Start')menu.begin();else if(hit==='Settings')menu.openSettings();else menu.exit();}
 if(!down)menu.pressed='';
 if(!menu.transition&&gdjs.evtTools.input.wasKeyJustPressed(scene,'Return'))menu.begin();
}else{menu.hover='';menu.pressed='';}
menu.settingsFrame(mx,my,down,dt);
menu.down=down;
for(const b of menu.buttons){
 const target=menu.hover===b.id?menu.config.HoverScale:1;b.scale=game.__starfallHoverStep(b.scale,target,dt);
 if(!b.frame)continue;
 b.frame.setAnimationName(menu.hover===b.id?'Hover':'Normal');b.frame.setScale(b.baseScale*b.scale);b.frame.setPosition(b.x-b.frame.getWidth()/2,b.y-b.frame.getHeight()/2);
 // Native wrapped Text centers in its unscaled wrapping width. Keep labels at
 // the viewport's base scale; only the frame receives animated hover scale.
 b.label.setWrapping(true);b.label.setWrappingWidth(320*b.baseScale);b.label.setTextAlignment('center');b.label.setScale(b.baseScale);b.label.setPosition(b.x-b.label.getWidth()/2,b.y-b.label.getHeight()/2);
}

{const ui=menu.ui,s=scale,t=menu.age,reduced2=typeof matchMedia==='function'&&matchMedia('(prefers-reduced-motion: reduce)').matches,intro=k=>{const e=Math.min(1,Math.max(0,(t-k)/.9));return 1-Math.pow(1-e,3);};
 const a1=intro(.15),a2=intro(.45),a3=intro(.75);
 for(const [o,a,dy] of [[ui.kicker,a1,10],[ui.title,a1,18],[ui.title2,a1,14],[ui.ornament,a2,0],[ui.tagline,a2,8]]){o.alpha=a;o.pivot.y=-(1-a)*dy*s;}
 ui.logoGlow.alpha=a1*(.16+.05*Math.sin(t*.9));ui.sheenMask.pivot.y=ui.title.pivot.y;
 const cyc=(t%7)/7,sx=ui.title.x+(cyc*2.2-1.1)*ui.title.width,sh=ui.sheen.clear();if(cyc<.45&&!reduced2){for(let k=0;k<6;k++)sh.beginFill(0xffffff,.09).drawPolygon([sx-60*s+k*8*s,ui.title.y-80*s,sx-20*s+k*8*s,ui.title.y-80*s,sx-60*s+k*8*s,ui.title.y+80*s,sx-100*s+k*8*s,ui.title.y+80*s]).endFill();}
 ui.plates.forEach((p,i)=>{const b=p.button,hot=menu.hover===b.id,pressed=hot&&menu.pressed===b.id&&menu.down,a=intro(.75+i*.15),k=b.scale*(pressed?.97:1);
  p.c.alpha=a;p.c.pivot.y=-(1-a)*14*s;p.c.scale.set(k);p.shine.alpha+=((hot?.32:0)-p.shine.alpha)*Math.min(1,dt*10);p.halo.alpha=(hot?.34:b.id==='Start'?.12+.06*Math.sin(t*2.1):0)*a;
  p.label.style.fill=hot?['#fffbe9','#f7dc9a','#c79a4a']:['#fff4d2','#ecc97f','#a97b36'];
  const m=p.marks.clear(),off=p.w/2+(hot?18:26)*s,al=hot?1:0;if(al){for(const sg of [-1,1]){m.beginFill(0xf0d08a,al).drawPolygon([sg*off,-6*s,sg*(off+9*s),0,sg*off,6*s,sg*(off-4*s),0]).endFill();}}});
 const st=O.MenuStatus.getString();if(ui.status.text!==st)ui.status.text=st;ui.footer.alpha=a3*.8;
 // falling stars: a few bright streaks crossing the sky toward the bastion
 if(!reduced2){ui.nextStar-=dt;if(ui.nextStar<=0){ui.nextStar=1.6+Math.random()*2.6;ui.falling.push({x:W*(.25+Math.random()*.75),y:-20*s,vx:-(260+Math.random()*180)*s,vy:(170+Math.random()*120)*s,life:0,max:1.3+Math.random()*.6,len:(90+Math.random()*80)*s});}}
 const g=ui.streaks.clear();ui.falling=ui.falling.filter(f=>{f.life+=dt;f.x+=f.vx*dt;f.y+=f.vy*dt;const k=Math.sin(Math.PI*Math.min(1,f.life/f.max)),n=Math.hypot(f.vx,f.vy),ux=f.vx/n,uy=f.vy/n;
  for(let j=0;j<8;j++){const a=(1-j/8)*k;g.lineStyle(Math.max(1,(2.6-j*.25)*s),j<2?0xfff2d8:0xd8b8ff,.55*a).moveTo(f.x-ux*f.len*j/8,f.y-uy*f.len*j/8).lineTo(f.x-ux*f.len*(j+1)/8,f.y-uy*f.len*(j+1)/8);}
  g.lineStyle(0).beginFill(0xffffff,.9*k).drawCircle(f.x,f.y,2.2*s).endFill().beginFill(0xffd9a0,.2*k).drawCircle(f.x,f.y,8*s).endFill();return f.life<f.max;});
}
const canvas=game.getRenderer().getCanvas();if(canvas)canvas.style.cursor=(menu.hover&&!menu.transition)||menu.settingsUI?.hover?'pointer':'default';
const reduced=typeof matchMedia==='function'&&matchMedia('(prefers-reduced-motion: reduce)').matches;
menu.particles.children.forEach((star,i)=>{star.position.set(((i*137+71)%1280)/1280*W,((i*79+31)%720)/720*H+(reduced?0:Math.sin(menu.age*.12+i)*5*scale));star.alpha=.08+(reduced?.12:.16*(.5+.5*Math.sin(menu.age*.4+i)));});
menu.fade.alpha=Math.max(0,1-menu.age/.5);
if(menu.transition){menu.transition.age+=dt;menu.fade.alpha=Math.min(1,menu.transition.age/menu.config.TransitionSeconds);if(menu.transition.age>=menu.config.TransitionSeconds&&!menu.transition.requested){menu.transition.requested=true;menu.sceneRequests++;gdjs.evtTools.runtimeScene.replaceScene(scene,menu.config.StartScene||menu.config.GameplayScene,false);}}
if(menu.audio.music){const s=menu.settings,target=s.MuteMusic?0:s.Master/100*s.Music/100;menu.audio.gain+=(target-menu.audio.gain)*(1-Math.exp(-dt*2));menu.audio.music.setVolume(menu.audio.gain*(menu.transition?1-menu.fade.alpha:1));}
