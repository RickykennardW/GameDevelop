// Each removable prop owns its native visual, blocker, shadow and stable runtime ID.
// Astral Refinery sites (Kind 'Refinery') share this panel: Restore or Clear a ruin, then upgrade it (refinery-runtime.js).
const scene=runtimeScene,sv=scene.getVariables(),get=n=>scene.getObjects(n),p=scene.__freePlacement;
let ui=scene.__obstaclePanel;
if(!ui){
 ui=scene.__obstaclePanel={objects:{},wasDown:false,pressed:'',pressedOwner:0,message:'',buttons:[],size:{w:284,h:222}};
 ui.ensure=(key,name,z)=>{if(!ui.objects[key]){const o=scene.createObject(name);o.setLayer('ObstacleUI');o.setZOrder(z);ui.objects[key]=o;}return ui.objects[key];};
 ui.selectable=['RemovableObstacle','RestorableRuin','RefineryStructure'];
 ui.owner=()=>get('Ground_Decoration').find(o=>o.getUniqueId()===sv.get('SelectedObstacleId').getAsNumber()&&ui.selectable.includes(o.getVariables().get('EnvironmentCategory').getAsString()));
 ui.close=()=>{sv.get('SelectedObstacleId').setNumber(0);ui.message='';ui.screenRect=null;scene.getLayer('ObstacleUI').show(false);};
 ui.select=o=>{sv.get('SelectedTower').setNumber(0);sv.get('SelectedObstacleId').setNumber(o.getUniqueId());ui.message='';ui.render();};
 // Campaign maps price each kind: mining costs gold up front and pays the vein's reward.
 // Authored map scenery (kinds with a map outline: campaign set dressing, Prologue structures) is permanent, never sold as clearable.
 ui.spec=kind=>scene.__chapterMap?.economy?.[kind]||(scene.__chapterMap?.config.Shapes?.[kind]?{Cost:0,Reward:0,Removable:false}:{Cost:250,Reward:0,Removable:true});
 ui.classify=()=>{
  const placement=scene.__freePlacement,outline=scene.__islandSurfacePolygon;if(!placement||!outline)return;
  const left=outline[0],top=outline[1],right=outline[2],bottom=outline[5];
  for(const o of get('Ground_Decoration')){
   const v=o.getVariables(),c=placement.blockedCircle(o),interior=c.x-c.r>=left+8&&c.x+c.r<=right-8&&c.y-c.r>=top+8&&c.y+c.r<=bottom-8;
   v.get('ObstacleId').setNumber(o.getUniqueId());
   const kind=v.get('Kind').getAsString();
   if(kind==='Refinery'){const site=scene.__refinery?.site(o);v.get('EnvironmentCategory').setString(!site?'PermanentEnvironment':site.tier?'RefineryStructure':'RestorableRuin');continue;}
   const spec=ui.spec(kind);
   v.get('EnvironmentCategory').setString(v.get('Blocking').getAsBoolean()&&interior&&spec.Removable!==false?'RemovableObstacle':'PermanentEnvironment');
  }
  for(const name of ['SpawnMarker','BaseMarker','Monster_Path','IslandCliffFrame','VoidBackdrop','Ground_Map'])for(const o of get(name))o.getVariables().get('EnvironmentCategory').setString('PermanentEnvironment');
 };
 ui.clear=()=>{
  const o=ui.owner();if(!o)return false;
  const spec=ui.spec(o.getVariables().get('Kind').getAsString()),cost=spec.Cost??250,reward=spec.Reward||0;
  if(sv.get('Money').getAsNumber()<cost){ui.message='INSUFFICIENT GOLD';return false;}
  const id=o.getUniqueId();sv.get('Money').sub(cost);if(reward)sv.get('Money').add(reward);ui.close();
  scene.__mapFx?.burst?.(o.getCenterXInScene(),o.getCenterYInScene(),reward,spec.Badge==='aether'?0xc89bff:spec.Badge==='debris'?0xffc99a:0xffd45a);
  scene.__mapFx?.shatter?.(o);
  o.deleteFromScene();const ring=scene.__blockedBuildRings?.get(id);if(ring){ring.deleteFromScene();scene.__blockedBuildRings.delete(id);}
  // Other owners' circles remain in the fresh blocker list, including overlaps.
  scene.__freePlacement.refresh();return true;
 };
 // Refinery actions: validation and the single Gold deduction live in refinery-runtime.js.
 ui.refinery=action=>{
  const o=ui.owner(),R=scene.__refinery;if(!o||!R)return false;
  const ok=action==='Restore'?R.restore(o):action==='Upgrade'?R.upgrade(o):action==='ClearRuin'?R.clear(o):false;
  if(ok&&action==='ClearRuin')ui.close();
  ui.message=ok?'':sv.get('Money').getAsNumber()<(action==='ClearRuin'?R.cfg.Clear:R.nextCost(R.site(o)))?'NOT ENOUGH GOLD':'';
  return ok;
 };
 ui.thumb=(path,x,y,size)=>{
  const layer=scene.getLayer('ObstacleUI').getRenderer().getRendererObject();
  if(!ui.thumbSprite){
   ui.thumbSprite=new PIXI.Sprite();ui.thumbSprite.zIndex=4;ui.thumbSprite.interactive=false;layer.addChild(ui.thumbSprite);layer.sortableChildren=true;
   ui.thumbMask=new PIXI.Graphics();layer.addChild(ui.thumbMask);ui.thumbSprite.mask=ui.thumbMask;
   if(!gdjs.__obstacleThumbCleanup){gdjs.__obstacleThumbCleanup=true;gdjs.callbacksRuntimeSceneUnloading.push(sc=>{const u=sc.__obstaclePanel;if(u?.thumbSprite){u.thumbSprite.destroy();u.thumbMask.destroy();}});}
  }
  const s=ui.thumbSprite;s.visible=!!path;if(!path)return;
  const tex=scene.getGame().getImageManager().getPIXITexture(path);if(s.texture!==tex)s.texture=tex;
  // The structure occupies the central ~78% of its 512 px frame; scale to that and clip to the preview box.
  s.anchor.set(.5,.56);s.position.set(x+size/2,y+size/2);s.scale.set(size/(tex.width*.8||1));
  ui.thumbMask.clear().beginFill(0xffffff).drawRoundedRect(x,y,size,size,4).endFill();
 };
 ui.render=()=>{
  Object.values(ui.objects).forEach(o=>o.hide());if(ui.thumbSprite)ui.thumbSprite.visible=false;
  const owner=ui.owner(),layer=scene.getLayer('ObstacleUI');
  layer.show(!!owner);ui.buttons=[];if(!owner){ui.screenRect=null;return;}
  const kind=owner.getVariables().get('Kind').getAsString(),R=kind==='Refinery'?scene.__refinery:null;
  const w=R?300:284,h=R?262:222,margin=8;ui.size={w,h};
  const game=scene.getGame(),area=scene.__towerShopUI.gameArea;
  const hud=get('HUDPanel')[0],hl=scene.getLayer('UI'),hudBottom=hl.convertInverseCoords(hud.getX(),hud.getY()+hud.getHeight(),0,[0,0])[1];
  const s=Math.max(.01,Math.min(1,(area.right-area.left-2*margin)/w,(game.getGameResolutionHeight()-hudBottom-3*margin)/h));
  const [ox,oy]=scene.getLayer('').convertInverseCoords(owner.getCenterXInScene(),owner.getCenterYInScene(),0,[0,0]);
  // Keep the panel beside the selection: a refinery is much wider than a rock, so step past its footprint.
  const gap=R?Math.abs(scene.getLayer('').convertInverseCoords(owner.getCenterXInScene()+R.geo(owner).rx,owner.getCenterYInScene(),0,[0,0])[0]-ox)+14:20;
  const x=Math.max(area.left+margin,Math.min(area.right-margin-w*s,ox+gap+w*s<area.right-margin?ox+gap:ox-gap-w*s));
  const y=Math.max(hudBottom+margin,Math.min(game.getGameResolutionHeight()-margin-h*s,oy-h*s/2));
  layer.setCameraZoom(s);layer.setCameraX(game.getGameResolutionWidth()/2/s-x/s);layer.setCameraY(game.getGameResolutionHeight()/2/s-y/s);
  ui.screenRect={x,y,w:w*s,h:h*s};
  const panel=(k,x,y,w,h,name='SelectedPanelPlaque',color='255;255;255',z=2)=>{const o=ui.ensure(k,name,z);o.setPosition(x,y);o.setWidth(w);o.setHeight(h);o.setColor(color);o.hide(false);};
  const text=(k,t,x,y,w,size,color='234;224;255',bold=false,align='left')=>{const o=ui.ensure(k,'SelectedPanelText',5);o.setPosition(x,y);o.setWrapping(true);o.setWrappingWidth(w);if(o.getString()!==t)o.setString(t);if(o.getCharacterSize()!==size)o.setCharacterSize(size);if(o.isBold()!==bold)o.setBold(bold);o.setColor(color);if(o.getTextAlignment()!==align)o.setTextAlignment(align);o.hide(false);};
  const button=(id,x,y,w,h,label,tone,enabled=true)=>{
   const hover=ui.hover===id&&enabled;ui.buttons.push({id,x,y,w,h,enabled});
   panel(id,x,y,w,h,'SelectedPanelPlaque',!enabled?'110;102;128':tone==='gold'?(hover?'255;244;214':'255;230;176'):(hover?'211;230;255':'176;164;204'));
   text(id+'Label',label,x+6,y+h/2-7,w-12,12,!enabled?'170;160;190':tone==='gold'?'255;220;140':'236;228;255',true,'center');
  };
  panel('frame',0,0,w,h,'SelectedPanelBackground');panel('header',10,10,w-20,38);
  text('close','X',w-34,22,18,13,'185;167;214',true);ui.buttons.push({id:'Close',x:w-38,y:10,w:28,h:38,enabled:true});
  if(!R){
   const spec=ui.spec(kind),cost=spec.Cost??250,reward=spec.Reward||0,title=spec.Title||{Crystal:'ANCIENT CRYSTAL',Rock:'CELESTIAL ROCK',Ruin:'BROKEN RUINS'}[kind]||'SOLID OBSTACLE';
   text('title',title,20,22,w-60,14,'236;225;255',true);
   text('description',reward?'Mining clears this spot and returns '+reward+' gold (net +'+(reward-cost)+').':'This obstacle blocks tower placement.',20,60,w-40,13);
   text('message',ui.message||(reward?'Clear the vein to build here.':'Clear this space for your defenses.'),20,106,w-40,11,ui.message?'255;127;160':'174;161;199');
   panel('clear',16,132,w-32,38,'SelectedPanelPlaque',ui.hover==='Clear'?'211;230;255':'255;255;255');ui.buttons.push({id:'Clear',x:16,y:132,w:w-32,h:38,enabled:true});
   text('clearLabel',(reward?'MINE':'CLEAR')+'  -  '+cost+' GOLD',24,145,w-48,13,'236;228;255',true,'center');
   panel('cancel',16,180,w-32,28,'SelectedPanelPlaque','166;151;194');ui.buttons.push({id:'Cancel',x:16,y:180,w:w-32,h:28,enabled:true});
   text('cancelLabel','CANCEL',24,188,w-48,11,'235;222;255',true,'center');
   return;
  }
  // ------------------------------------------------ Astral Refinery: no combat statistics, only production.
  const c=R.cfg,site=R.site(owner),tier=site.tier,money=sv.get('Money').getAsNumber(),muted='160;148;190',value='240;230;210';
  text('title',tier?c.TierNames[tier-1].toUpperCase():'REFINERY RUIN',20,22,w-60,14,'244;232;206',true);
  text('family',c.Family+(tier?'  -  Tier '+tier+' / 3':''),20,54,w-40,10,muted);
  panel('thumbBox',16,72,104,104,'SelectedPanelPlaque','92;80;116');
  ui.thumb(c.Files?.[tier<3?'t'+(tier+1):'t3'],18,74,100);
  const col=132,cw=w-col-16,eligible=R.eligibleNow(site);
  const status=!tier?'Restorable ruin':scene.getVariables().get('WaveActive').getAsBoolean()&&!eligible?'Producing from next wave':'Operational';
  text('statusLabel','STATUS',col,74,cw,9,muted,true);text('status',status,col,86,cw,12,tier?'176;236;170':'214;190;255',true);
  const now=R.income(tier),next=tier<3?R.income(tier+1):0;
  text('incomeLabel','GOLD PER WAVE',col,110,cw,9,muted,true);
  text('income',!tier?'Restore for '+next+' G':next?now+' G   >   '+next+' G':now+' G',col,122,cw,12,value,true);
  text('producedLabel','TOTAL PRODUCED',col,146,cw,9,muted,true);
  text('produced',site.produced+' G'+(site.paidWaves?'  ('+site.paidWaves+' wave'+(site.paidWaves>1?'s':'')+')':''),col,158,cw,12,value,true);
  const hint=!tier?'Restore it to earn Gold after every completed wave, or clear it for building space. The choice is permanent.'
   :tier<3?'Upgrade to '+c.TierNames[tier]+'. Paid after each completed wave it was running for.':'Fully upgraded. Paid after each completed wave.';
  text('message',ui.message||hint,16,184,w-32,10,ui.message?'255;127;160':'174;161;199');
  if(!tier){
   button('Restore',16,214,164,36,'RESTORE  '+c.Restore+' G','gold');
   button('ClearRuin',188,214,w-204,36,'CLEAR  '+c.Clear+' G','dark');
  }else if(tier<3)button('Upgrade',16,214,w-32,36,'UPGRADE  '+c.Upgrade[tier-1]+' G','gold');
  else button('Max',16,214,w-32,36,'MAX LEVEL','gold',false);
  for(const id of ['Restore','Upgrade']){const o=ui.objects[id+'Label'];if(o&&!o.isHidden()&&money<(id==='Restore'?c.Restore:R.nextCost(site)))o.setColor('255;128;140');}
  const clearLabel=ui.objects.ClearRuinLabel;if(clearLabel&&!clearLabel.isHidden()&&money<c.Clear)clearLabel.setColor('255;150;160');
 };
}
ui.classify();
const ghost=get('TilePlacement_Indicator')[0],input=scene.getGame().getInputManager(),down=input.isMouseButtonPressed(0);
if(!ui.owner()||sv.get('IndexBlocksInput').getAsBoolean()||(ghost&&!ghost.isHidden())||sv.get('TowerShopRequestedType').getAsString()||gdjs.evtTools.input.wasKeyJustPressed(scene,'Escape'))ui.close();
ui.render();const mx=gdjs.evtTools.input.getCursorX(scene,'ObstacleUI',0),my=gdjs.evtTools.input.getCursorY(scene,'ObstacleUI',0),inside=(x,y,w,h)=>mx>=x&&mx<x+w&&my>=y&&my<y+h;
const owner=ui.owner(),pointer=!!owner&&inside(0,0,ui.size.w,ui.size.h);
sv.get('ObstaclePanelPointerInside').setBoolean(pointer);
sv.get('TowerUIConsumesClick').setBoolean(sv.get('TowerUIConsumesClick').getAsBoolean()||pointer);
ui.hover=!pointer?'':ui.buttons.find(b=>b.enabled&&inside(b.x,b.y,b.w,b.h))?.id||'Panel';
if(down&&!ui.wasDown){ui.pressed=ui.hover;ui.pressedOwner=owner?owner.getUniqueId():0;}
if(!sv.get('AudioUIConsumesClick').getAsBoolean()&&!down&&ui.wasDown&&owner&&ui.pressed===ui.hover&&ui.pressedOwner===owner.getUniqueId()){
 if(ui.hover==='Clear')ui.clear();else if(['Restore','Upgrade','ClearRuin'].includes(ui.hover))ui.refinery(ui.hover);else if(['Cancel','Close'].includes(ui.hover))ui.close();
 ui.render();
}
if(!down)ui.pressed='';ui.wasDown=down;
