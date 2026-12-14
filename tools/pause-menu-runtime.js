// Pause menu: ESC and the Settings gear call the same p.open(). Simulation and UI use separate clocks.
// Escape owns one modal at a time.
const scene=runtimeScene,game=scene.getGame(),sv=scene.getVariables();
if(scene.__pauseUI)return;
const input=game.getInputManager(),layer=scene.getLayer('GameOverUI');
// confirming: false, 'leave' (return to the level menu) or 'restart'.
const p=scene.__pauseUI={active:false,confirming:false,leaving:false,disposed:false,frameBlocked:false,age:0,down:input.isMouseButtonPressed(0),pressed:'',saved:null,escapeOwner:'',requests:0};
const root=p.root=new PIXI.Container();root.visible=false;root.interactive=false;root.interactiveChildren=false;root.zIndex=2;layer.getRenderer().getRendererObject().addChild(root);
const shade=p.shade=new PIXI.Graphics(),panel=p.panel=new PIXI.Graphics();root.addChild(shade,panel);
const text=(value,color)=>{const t=new PIXI.Text(value,{fontFamily:'Arial',fontSize:14,fill:color,align:'center'});t.anchor.set(.5);root.addChild(t);return t;};
p.title=text('GAME PAUSED',0xf1dfb4);p.note=text('',0xb9b2c9);p.section=text('GAMEPLAY SETTINGS',0xc9a45c);p.hint=text('ESC  /  CONTINUE',0x8f88a4);
p.buttons=[['damage','Damage Numbers'],['resume','CONTINUE'],['restart','RESTART LEVEL'],['chapters','RETURN TO LEVEL MENU'],['stay','CANCEL'],['return','LEAVE'],['restartconfirm','RESTART']]
 .map(([id,label])=>{const g=new PIXI.Graphics();root.addChild(g);return{id,g,t:text(label,0xefe6d2),rect:null,hover:0,press:0};});
p.value=text('ON',0xf1dfb4);
p.block=()=>{p.frameBlocked=true;sv.get('PauseActive').setBoolean(p.active);sv.get('PauseFrameBlocked').setBoolean(true);scene.getTimeManager().setTimeScale(0);scene.getLayer('').setTimeScale(0);};
p.alignInputs=()=>{
 const down=input.isMouseButtonPressed(0);p.down=down;p.pressed='';
 for(const owner of [scene.__towerShopUI,scene.__freePlacement,scene.__worldSelection,scene.__unitIndex,scene.__fusion,scene.__selectedPanel,scene.__obstaclePanel])if(owner){owner.wasDown=down;owner.pressed='';owner.pressedControl='';owner.pressedCard=-1;}
 if(scene.__audio){scene.__audio.ui.down=down;scene.__audio.ui.pressed='';}
 sv.get('TowerPointerWasDown').setBoolean(down);sv.get('PlayWaveRequested').setBoolean(false);
};
p.open=()=>{
 if(p.active||p.leaving||p.disposed||sv.get('Lives').getAsNumber()<=0||sv.get('GameOver').getAsBoolean()||sv.get('DefeatActive').getAsBoolean()||scene.__campaignRun?.transition||scene.__campaignRun?.finished||scene.__devCheats?.resetting||scene.__freshStart?.transition)return false;
 p.saved={sceneScale:scene.getTimeManager().getTimeScale(),worldScale:scene.getLayer('').getTimeScale(),waveMode:sv.get('WaveMode').getAsString(),layerVisible:layer.isVisible()};
 if(scene.__audio)scene.__audio.ui.open=false;
 p.active=true;p.confirming=false;p.age=0;p.openedAt=typeof performance!=='undefined'?performance.now():Date.now();root.visible=true;layer.show(true);p.alignInputs();p.block();return true;
};
p.resume=()=>{
 if(!p.active||p.leaving)return false;
 p.active=false;p.confirming=false;root.visible=false;layer.show(p.saved.layerVisible);sv.get('PauseActive').setBoolean(false);
 scene.getTimeManager().setTimeScale(p.saved.sceneScale);scene.getLayer('').setTimeScale(p.saved.worldScale);
 // The closing input edge is shielded for the remainder of this frame.
 p.frameBlocked=true;sv.get('PauseFrameBlocked').setBoolean(true);p.alignInputs();p.releaseShield=true;return true;
};
// replaceScene unloads all native instances and invokes maintained owners' cleanup.
p.leave=target=>{
 if(!p.active||p.leaving||p.disposed)return false;
 p.leaving=true;p.confirming=false;p.requests++;p.block();p.alignInputs();
 game.__starfallMenuAudioReady=!!scene.__audio?.unlocked;
 gdjs.evtTools.runtimeScene.replaceScene(scene,target,false);return true;
};
p.returnToChapters=()=>{
 const C=game.__campaign;if(p.active&&C&&scene.__campaignRun){C.chapter=scene.__campaignRun.level.Chapter;C.selected=scene.__campaignRun.level.Id;}
 return p.leave(C?.config.LevelsScene||'Levels');
};
// A restart is a fresh entry: the mission is launched again through the campaign service and the scene is rebuilt.
p.restartLevel=()=>{
 if(!p.active||p.leaving)return false;
 const run=scene.__campaignRun;if(run&&!game.__campaign.launch(run.level.Id))return false;
 return p.leave(scene.getName());
};
p.pre=()=>{
 if(p.disposed)return;
 p.frameBlocked=p.active||p.leaving;sv.get('PauseFrameBlocked').setBoolean(p.frameBlocked);sv.get('PauseActive').setBoolean(p.active);p.escapeOwner='';
 const element=typeof document!=='undefined'?document.activeElement:null;
 const typing=!!element&&(element.isContentEditable||['INPUT','TEXTAREA','SELECT'].includes(element.tagName));
 if(gdjs.evtTools.input.wasKeyJustPressed(scene,'Escape')){
  if(typing)p.escapeOwner='text';
  else if(p.active){p.escapeOwner='pause';if(p.confirming){p.confirming=false;p.alignInputs();}else p.resume();}
  else if(scene.__devCheats?.open&&!scene.__devCheats.obscured())p.escapeOwner='developer';
  else if(sv.get('IndexOpen').getAsBoolean())p.escapeOwner='index';
  else if(scene.__audio?.ui.open)p.escapeOwner='audio';
  else {p.escapeOwner='pause';p.open();}
 }
 if(p.active||p.leaving)p.block();
};
// Icons are drawn around (0,0) on a 16 px grid.
const ICON={
 damage:(g,c)=>g.lineStyle(1.6,c).drawCircle(0,0,5.2).moveTo(0,-8).lineTo(0,-3).moveTo(0,8).lineTo(0,3).moveTo(-8,0).lineTo(-3,0).moveTo(8,0).lineTo(3,0),
 resume:(g,c)=>g.lineStyle(0).beginFill(c).drawPolygon([-5,-7,7,0,-5,7]).endFill(),
 restart:(g,c)=>g.lineStyle(2,c).arc(0,0,6,-.9,4.2).lineStyle(0).beginFill(c).drawPolygon([1.6,-8.6,7.6,-6.6,3.2,-1.8]).endFill(),
 chapters:(g,c)=>{g.lineStyle(0).beginFill(c);for(const [x,y]of [[-6.5,-6.5],[1,-6.5],[-6.5,1],[1,1]])g.drawRect(x,y,5.5,5.5);g.endFill();},
 stay:(g,c)=>g.lineStyle(2,c).moveTo(-5,-5).lineTo(5,5).moveTo(5,-5).lineTo(-5,5),
 return:(g,c)=>g.lineStyle(2,c).moveTo(1,-7).lineTo(-6,-7).lineTo(-6,7).lineTo(1,7).moveTo(-2,0).lineTo(7,0).moveTo(3.5,-3.5).lineTo(7,0).lineTo(3.5,3.5)};
ICON.restartconfirm=ICON.restart;
p.after=()=>{
 if(p.disposed)return;
 if(p.releaseShield){p.releaseShield=false;scene.getTimeManager().setTimeScale(p.saved.sceneScale);scene.getLayer('').setTimeScale(p.saved.worldScale);}
 if(!p.active){root.visible=false;return;}
 p.block();
 const W=game.getGameResolutionWidth(),H=game.getGameResolutionHeight(),canvas=game.getRenderer().getCanvas(),display=canvas.getBoundingClientRect().width/W||1;
 const area=scene.__towerShopUI?.gameArea,cx=area?(area.left+area.right)/2:W/2,cy=H/2,type=game.__typography;
 const ask=p.confirming,k=Math.min((H-24)/(ask?250:374),Math.max(.78/Math.min(1,display),Math.min(1.35,H/720)));
 const w=Math.min(372*k,(area?area.right-area.left:W)-24),h=(ask?222:350)*k,x=cx-w/2,y=cy-h/2;
 const now=typeof performance!=='undefined'?performance.now():Date.now(),real=Math.min(.1,(now-(p.frameAt??now))/1000);p.frameAt=now;
 p.age=Math.max(0,(now-p.openedAt)/1000);const ease=1-Math.pow(1-Math.min(1,p.age/.18),3);root.visible=true;root.alpha=ease;root.position.y=(1-ease)*10*k;
 layer.show(true);layer.setCameraZoom(1);layer.setCameraX(W/2);layer.setCameraY(H/2);
 shade.clear().beginFill(0x05040c,.7).drawRect(0,-20*k,W,H+40*k).endFill();
 // Dark metal plate, antique gold edge and corner studs (same language as the HUD).
 const cut=(g,X,Y,a,b,c)=>g.drawPolygon([X+c,Y,X+a-c,Y,X+a,Y+c,X+a,Y+b-c,X+a-c,Y+b,X+c,Y+b,X,Y+b-c,X,Y+c]);
 panel.clear().lineStyle(0).beginFill(0x000000,.4);cut(panel,x+3*k,y+5*k,w,h,12*k);panel.endFill().lineStyle(2*k,0xc9a45c).beginFill(0x0f0f20,.98);cut(panel,x,y,w,h,12*k);panel.endFill();
 panel.lineStyle(1*k,0x6f5630,.9);cut(panel,x+5*k,y+5*k,w-10*k,h-10*k,9*k);panel.lineStyle(0).beginFill(0x1a1830,.9).drawRect(x+6*k,y+14*k,w-12*k,38*k).endFill();
 const rule=Y=>panel.lineStyle(1*k,0x6f5630,.9).moveTo(x+24*k,Y).lineTo(x+w-24*k,Y).lineStyle(0).beginFill(0xf1d896).drawPolygon([cx-4*k,Y,cx,Y-3*k,cx+4*k,Y,cx,Y+3*k]).endFill();
 rule(y+52*k);
 const fit=(t,role,size,width,X,Y,rows=1)=>{type.fit(t,role,{width,scale:k,display,size,min:7,rows});t.position.set(X,Y);t.visible=true;};
 p.title.text=ask==='restart'?'RESTART LEVEL?':ask?'LEAVE LEVEL?':'GAME PAUSED';fit(p.title,'section',21,w-40*k,cx,y+33*k);
 p.note.visible=!!ask;if(ask){p.note.text='Your current mission progress will be lost.';fit(p.note,'caption',14,w-48*k,cx,y+92*k,2);}
 p.section.visible=!ask;if(!ask)fit(p.section,'caption',11,w-60*k,cx,y+71*k);
 p.hint.text=ask?'ESC  /  CANCEL':'ESC  /  CONTINUE';fit(p.hint,'caption',10,w-60*k,cx,y+h-17*k);
 const mx=gdjs.evtTools.input.getCursorX(scene,'GameOverUI',0),my=gdjs.evtTools.input.getCursorY(scene,'GameOverUI',0),down=input.isMouseButtonPressed(0);let hover='';
 const pad=24*k,half=(w-pad*2-12*k)/2,rows=ask?{stay:[x+pad,y+134*k,half],[ask==='restart'?'restartconfirm':'return']:[x+pad+half+12*k,y+134*k,half]}
  :{damage:[x+pad,y+87*k,w-pad*2],resume:[x+pad,y+154*k,w-pad*2],restart:[x+pad,y+208*k,w-pad*2],chapters:[x+pad,y+262*k,w-pad*2]};
 if(!ask)rule(y+142*k);
 const on=scene.__audio?scene.__audio.settings.DamageNumbers!==false:true;p.value.visible=!ask;
 for(const b of p.buttons){
  const at=rows[b.id];b.g.visible=b.t.visible=!!at;b.rect=null;if(!at){b.hover=b.press=0;continue;}
  const r=b.rect={x:at[0],y:at[1],w:at[2],h:44*k},hit=mx>=r.x&&mx<r.x+r.w&&my>=r.y&&my<r.y+r.h;if(hit)hover=b.id;
  b.hover+=((hit?1:0)-b.hover)*Math.min(1,real*16);b.press+=((hit&&down&&p.pressed===b.id?1:0)-b.press)*Math.min(1,real*30);
  const main=b.id==='resume'||b.id==='restartconfirm'||b.id==='return',ink=main?0x2c1c08:hit?0xfff0cc:0xe6dcc6,s=b.press*1.5*k,g=b.g.clear();
  g.lineStyle(0).beginFill(main?hit?0xe3c27c:0xc9a45c:hit?0x2b2746:0x1a1a30);cut(g,r.x+s,r.y+s,r.w-2*s,r.h-2*s,7*k);g.endFill();
  g.beginFill(0xffffff,main?.16:.05).drawRect(r.x+8*k,r.y+3*k+s,r.w-16*k,r.h*.36).endFill();
  g.lineStyle((1+b.hover)*k,main||hit?0xf1d896:0x8a6d3d);cut(g,r.x+s,r.y+s,r.w-2*s,r.h-2*s,7*k);g.lineStyle(0);
  // Icon, then label: one group, centred on commands and left-aligned on the settings row.
  const row=b.id==='damage',room=row?r.w-124*k:r.w-64*k;type.fit(b.t,'button',{width:room,scale:k,display,size:row?14:15,min:7});b.t.style.fill=ink;
  const tw=b.t.width,ix=row?r.x+24*k:r.x+(r.w-tw-26*k)/2+8*k,iy=r.y+r.h/2+s*.5;b.t.position.set(ix+18*k+tw/2,iy);
  const icon=b.icon||(b.icon=b.g.addChild(new PIXI.Graphics()));icon.clear();ICON[b.id](icon,ink);icon.scale.set(k*.95);icon.position.set(ix,iy);
  if(row){ // a labelled switch: the word and the knob position both say ON or OFF
   const sw=34*k,sh=16*k,sx=r.x+r.w-sw-14*k,sy=r.y+(r.h-sh)/2;
   g.lineStyle(1.2*k,on?0xb79cf5:0x6c6678).beginFill(on?0x5a3fa8:0x15131f).drawRoundedRect(sx,sy,sw,sh,sh/2).endFill().lineStyle(0).beginFill(on?0xf1d896:0x8c8698).drawCircle(on?sx+sw-sh/2:sx+sh/2,sy+sh/2,sh*.34).endFill();
   p.value.text=on?'ON':'OFF';type.fit(p.value,'button',{width:44*k,scale:k,display,size:13,min:7});p.value.style.fill=on?0xf1d896:0x9a94a8;p.value.position.set(sx-26*k,sy+sh/2);root.addChild(p.value);
  }
 }
 p.hover=hover;
 if(down&&!p.down)p.pressed=hover;
 if(!down&&p.down){
  const action=p.pressed===hover?hover:'';p.pressed='';if(action)scene.__audio?.play('UIClick');
  if(action==='resume')p.resume();else if(action==='damage')scene.__audio?.setDamageNumbers(!on);
  else if(action==='chapters'||action==='restart'){p.confirming=action==='restart'?'restart':'leave';p.alignInputs();}
  else if(action==='stay'){p.confirming=false;p.alignInputs();}else if(action==='return')p.returnToChapters();else if(action==='restartconfirm')p.restartLevel();
 }
 p.down=down;
};
p.dispose=()=>{if(p.disposed)return;p.disposed=true;const labels=[p.title,p.note,p.section,p.hint,p.value,...p.buttons.map(b=>b.t)],textures=labels.map(t=>t.texture);for(const t of labels)t.destroy({texture:true,baseTexture:true});p.texturesReleased=textures.every(t=>!t.baseTexture||t.baseTexture.destroyed);root.destroy({children:true,texture:false,baseTexture:false});};
if(!gdjs.__celestialPauseCallbacks){gdjs.__celestialPauseCallbacks=true;gdjs.callbacksRuntimeScenePreEvents.unshift(s=>s.__pauseUI?.pre());gdjs.callbacksRuntimeScenePostEvents.push(s=>s.__pauseUI?.after());gdjs.callbacksRuntimeSceneUnloading.push(s=>s.__pauseUI?.dispose());}
p.pre();
