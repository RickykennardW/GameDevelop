if(runtimeScene.__pauseUI?.frameBlocked)return; // Pause preserves the current owner and input state.
// Shared validator for free world-space placement. Rendering tiles never snap towers.
const scene=runtimeScene,sv=scene.getVariables(),get=n=>scene.getObjects(n);
let p=scene.__freePlacement;
if(!p){
 p=scene.__freePlacement={wasDown:false,active:false,type:'',rightWasDown:false};
 const feedback=p.feedback={config:sv.get('PlacementFeedbackConfig').toJSObject(),now:0,next:0,remaining:0,cost:0,shown:0,sounds:0};
 // external: the notice is shown outside tower placement (Astral Refinery restore/upgrade/clear).
 p.rejectGold=(cost,external=false)=>{
  feedback.cost=cost;if(feedback.now<feedback.next)return false;feedback.external=external;
  feedback.next=feedback.now+feedback.config.Cooldown;feedback.remaining=feedback.config.Duration;feedback.shown++;
  if(scene.__audio?.play(feedback.config.Sound))feedback.sounds++;return true;
 };
 p.paintGold=()=>{
  const scale=scene.getTimeManager().getTimeScale(),dt=scale>0?Math.max(0,scene.getTimeManager().getElapsedTime()/scale/1000):0;feedback.now+=dt;feedback.remaining=Math.max(0,feedback.remaining-dt);
  if((!p.active&&!feedback.external)||sv.get('Money').getAsNumber()>=feedback.cost||sv.get('FusionActive').getAsBoolean())feedback.remaining=0;
  if(!feedback.remaining)feedback.external=false;
  const money=get('MoneyText')[0],hud=get('HUDPanel')[0];
  if(feedback.root)feedback.root.visible=false;
  if(money&&feedback.moneyColor!==undefined)money.setColor(feedback.moneyColor);
  if(!feedback.remaining||!money||!hud)return;
  if(feedback.moneyColor===undefined)feedback.moneyColor=money.getColor();
  if(!feedback.root){
   const root=feedback.root=new PIXI.Container();root.interactive=false;root.interactiveChildren=false;root.zIndex=30010;scene.getLayer('UI').getRenderer().getRendererObject().addChild(root);
   const title=feedback.title=new PIXI.Text('NOT ENOUGH GOLD',{fontFamily:'Arial',fontSize:10,fontWeight:'bold',fill:0xffa1a8,stroke:0x100c24,strokeThickness:2}),detail=feedback.detail=new PIXI.Text('',{fontFamily:'Arial',fontSize:10,fill:0xffd1d5,stroke:0x100c24,strokeThickness:2});title.position.set(0,0);detail.position.set(0,13);root.addChild(title,detail);
  }
  feedback.detail.text='Need '+Math.max(0,Math.ceil(feedback.cost-sv.get('Money').getAsNumber()))+' More Gold';
  const age=feedback.config.Duration-feedback.remaining,smooth=x=>{x=Math.max(0,Math.min(1,x));return x*x*(3-2*x);};
  // Follow the native HUD, never the shop list or a fixed screen coordinate.
  const x=money.getX(),y=hud.getY()+hud.getHeight()+4;
  feedback.root.position.set(x,y);feedback.root.scale.set(1);feedback.root.alpha=smooth(age/.10)*smooth(feedback.remaining/.22);feedback.root.visible=true;
  money.setColor(Math.sin(age*26)>0?'255;140;152':feedback.moneyColor);
  const corner=scene.getLayer('UI').convertInverseCoords(x,y,0,[0,0]);feedback.screenRect={x:corner[0],y:corner[1],w:feedback.root.width,h:feedback.root.height};
 };
 if(!gdjs.__placementGoldFeedbackCallbacks){gdjs.__placementGoldFeedbackCallbacks=true;gdjs.callbacksRuntimeScenePostEvents.push(s=>s.__freePlacement?.paintGold());gdjs.callbacksRuntimeSceneUnloading.push(s=>s.__freePlacement?.feedback.root?.destroy({children:true}));}
 p.stop=()=>{
  p.active=false;p.type='';get('TilePlacement_Indicator').forEach(o=>o.hide());
  if(scene.__placementBaseRing)scene.__placementBaseRing.hide();
  if(scene.__placementRange)scene.__placementRange.hide();
  if(scene.__towerBaseRings)for(const ring of scene.__towerBaseRings.values())ring.hide();
  if(scene.__blockedBuildRings)for(const ring of scene.__blockedBuildRings.values())ring.hide();
  sv.get('PlacementValid').setBoolean(false);sv.get('MapPlacementFits').setBoolean(false);
  sv.get('TowerCost').setNumber(0);sv.get('TowerShopRequestedType').setString('');sv.get('PlacementBlockReason').setString('');
  if(p.preview){p.preview.valid=false;p.preview.type='';}
  feedback.remaining=0;if(feedback.root)feedback.root.visible=false;
  get('TileType_Button').forEach(o=>{if(o.hasBehavior('Effect'))o.getBehavior('Effect').enableEffect('Outline',false);});
 };
 p.types=sv.get('TowerShopCatalog').toJSObject().map(item=>item.Type);
 p.towerTypes=[...p.types,...Object.keys(sv.get('FusionEvolutionConfig').getChild('Towers').toJSObject())];
 p.config=type=>p.towerTypes.includes(type)?sv.get('TowerFootprints').getChild(type).toJSObject():{};
 p.towers=()=>p.towerTypes.flatMap(get);
 p.offsets=type=>{const c=p.config(type);return [(c.AnchorX-.5)*c.Width*c.RenderScale,(c.AnchorY-.5)*c.Height*c.RenderScale];};
 // Persisted world placement center is authoritative; image centers never drive circles.
 p.center=o=>[o.getVariables().get('FootprintX').getAsNumber(),o.getVariables().get('FootprintY').getAsNumber()];
 p.positionSprite=(o,type,x,y)=>{const c=p.config(type),[ox,oy]=p.offsets(type);o.setWidth(c.Width);o.setHeight(c.Height);o.setPosition(x-c.Width/2-ox,y-c.Height/2-oy);};
 p.radius=o=>{const stored=o.getVariables().get('FootprintRadius').getAsNumber(),configured=p.config(o.getName()).Radius;return o.getName()==='NebulaBloomTower'?Math.max(stored,configured):stored||configured;};
 // A type-specific gap applies symmetrically; Star/Star keeps its original gap.
 p.gap=(type,other)=>Math.max(sv.get('TowerFootprintPadding').getAsNumber(),p.config(type).SafetyGap||0,p.config(other.getName()).SafetyGap||0);
 p.minimumDistance=(type,other)=>p.config(type).Radius+p.radius(other)+p.gap(type,other);
 p.segment=(x,y,a,b)=>{const dx=b[0]-a[0],dy=b[1]-a[1],d=dx*dx+dy*dy,t=d?Math.max(0,Math.min(1,((x-a[0])*dx+(y-a[1])*dy)/d)):0;return Math.hypot(x-a[0]-t*dx,y-a[1]-t*dy);};
 p.polygon=(x,y,r,points)=>{
  let inside=false;
  for(let i=0,j=points.length-1;i<points.length;j=i++){
   const a=points[j],b=points[i];if(p.segment(x,y,a,b)<=r+0.04)return true;
   if((a[1]>y)!==(b[1]>y)&&x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0])inside=!inside;
  }return inside;
 };
 // A round SVG stroke is the union of the swept circles along its centerline.
 const {points,width}=scene.__towerShopUI.level;
 p.roadSegments=points.slice(1).map(({X,Y},i)=>{
  const a=[points[i].X,points[i].Y],b=[X,Y];
  return {a,b,left:Math.min(a[0],X),right:Math.max(a[0],X),top:Math.min(a[1],Y),bottom:Math.max(a[1],Y)};
 });
 p.pathOverlaps=(x,y,r)=>{
  const clearance=width/2+r;
  return p.roadSegments.some(s=>x>=s.left-clearance&&x<=s.right+clearance&&
   y>=s.top-clearance&&y<=s.bottom+clearance&&p.segment(x,y,s.a,s.b)<=clearance);
 };
 // Normalised opaque contours follow each generated prop, including transparent corners.
 p.obstacleShapes={
  // Painted campaign props: footprint ellipse around the planted base of each sprite.
  GoldSmall:[[0.840,0.640],[0.794,0.770],[0.670,0.865],[0.500,0.900],[0.330,0.865],[0.206,0.770],[0.160,0.640],[0.206,0.510],[0.330,0.415],[0.500,0.380],[0.670,0.415],[0.794,0.510]],
  GoldLarge:[[0.840,0.640],[0.794,0.770],[0.670,0.865],[0.500,0.900],[0.330,0.865],[0.206,0.770],[0.160,0.640],[0.206,0.510],[0.330,0.415],[0.500,0.380],[0.670,0.415],[0.794,0.510]],
  Aether:[[0.840,0.640],[0.794,0.770],[0.670,0.865],[0.500,0.900],[0.330,0.865],[0.206,0.770],[0.160,0.640],[0.206,0.510],[0.330,0.415],[0.500,0.380],[0.670,0.415],[0.794,0.510]],
  Debris:[[0.840,0.640],[0.794,0.770],[0.670,0.865],[0.500,0.900],[0.330,0.865],[0.206,0.770],[0.160,0.640],[0.206,0.510],[0.330,0.415],[0.500,0.380],[0.670,0.415],[0.794,0.510]],
  // Astral Refinery: the round plinth (R 2.0 m in a 6.4 m frame) seen 60 degrees from above.
  Refinery:Array.from({length:16},(_,i)=>[.5+.3125*Math.cos(i*Math.PI/8),.64+.2706*Math.sin(i*Math.PI/8)]),
  Boulder:[[0.840,0.640],[0.794,0.770],[0.670,0.865],[0.500,0.900],[0.330,0.865],[0.206,0.770],[0.160,0.640],[0.206,0.510],[0.330,0.415],[0.500,0.380],[0.670,0.415],[0.794,0.510]],
  Landmark:[[0.840,0.600],[0.794,0.730],[0.670,0.825],[0.500,0.860],[0.330,0.825],[0.206,0.730],[0.160,0.600],[0.206,0.470],[0.330,0.375],[0.500,0.340],[0.670,0.375],[0.794,0.470]],
  Crystal:[[.55,.065],[.71,.26],[.72,.51],[.81,.49],[.90,.65],[.94,.77],[.85,.86],[.63,.94],[.40,.91],[.21,.83],[.09,.73],[.12,.63],[.16,.34],[.25,.29],[.40,.48],[.42,.21]],
  Rock:[[.18,.44],[.30,.38],[.32,.28],[.52,.24],[.64,.28],[.72,.43],[.79,.34],[.85,.50],[.93,.55],[.93,.65],[.80,.70],[.63,.76],[.42,.73],[.29,.69],[.11,.68],[.065,.60],[.11,.48]],
  Ruin:[[.5,.06],[.75,.16],[.9,.35],[.97,.55],[.86,.82],[.58,.96],[.29,.89],[.045,.62],[.12,.37],[.3,.16]]
 };
 // One authoritative circle definition drives validation and the displayed outline.
 p.blockedCircle=o=>{
  let x=o.getCenterXInScene(),y=o.getCenterYInScene(),r;
  if(o.getName()==='Ground_Decoration'){
   const kind=o.getVariables().get('Kind').getAsString(),own=p.obstacleShapes[kind],mapShape=scene.__chapterMap?.config.Shapes?.[kind],shape=own||mapShape||[[0,0],[1,0],[1,1],[0,1]],scale=(scene.__worldStyle.props[kind]||1)*(o.getVariables().get("LocalScale").getAsNumber()||1);
   const points=shape.map(([a,b])=>[x+(a-.5)*o.getWidth()*scale,y+(b-.5)*o.getHeight()*scale]);
   const minX=Math.min(...points.map(v=>v[0])),maxX=Math.max(...points.map(v=>v[0])),minY=Math.min(...points.map(v=>v[1])),maxY=Math.max(...points.map(v=>v[1]));
   x=(minX+maxX)/2;y=(minY+maxY)/2;r=Math.max(...points.map(v=>Math.hypot(v[0]-x,v[1]-y)))+9;
   // Authored map structures (Prologue) collide on their real outline: the convex hull of the rendered sprite,
   // tested against the tower radius plus a safety margin (no bounding circle that reaches into open ground).
   if(!own&&mapShape)return {owner:o,x,y,r,poly:points,margin:p.footprintMargin};
  }else r=o.getWidth()*(o.getName()==='SpawnMarker'?scene.__worldStyle.spawn:scene.__worldStyle.base)/2+11;
  return {owner:o,x,y,r};
 };
 p.refresh=()=>{
  const baseMarkers=scene.__campaignRun?.level.Id==='1-5'?[]:get('BaseMarker');
  p.blockers=[...get('Ground_Decoration').filter(o=>o.getVariables().get('Blocking').getAsBoolean()),...get('SpawnMarker'),...baseMarkers].map(p.blockedCircle).concat(p.extraBlockers||[]);   // extraBlockers: story actors' shield (1-1)

 };
 p.footprintMargin=6;
 // Optional whitelist (the Prologue): p.pads=[{type,x,y,snap}]. A build of that type is only possible on its pad;
 // the cursor snaps to the pad centre, everywhere else is invalid (reason 'pad'). Every other check still applies.
 p.pads=null;
 p.padFor=(type,x,y)=>p.pads?.find(q=>q.type===type&&Math.hypot(x-q.x,y-q.y)<=q.snap)||null;
 p.validate=(type,x,y,options={})=>{
  let pad=null;
  if(p.pads){pad=p.padFor(type,x,y);if(!pad)return {valid:false,reason:'pad',x,y};x=pad.x;y=pad.y;}
  return {...p.validateAt(type,x,y,options),x,y,pad};
 };
 p.validateAt=(type,x,y,options={})=>{
  const conf=p.config(type);if(!conf||!conf.Radius)return {valid:false,reason:'type'};
  const r=conf.Radius,ground=get('Ground_Map')[0],map=scene.getLayer(''),ui=scene.__towerShopUI.gameArea;
  if(x-r<ground.getX()||x+r>ground.getX()+ground.getWidth()||y-r<ground.getY()||y+r>ground.getY()+ground.getHeight())return {valid:false,reason:'bounds'};
  if((scene.__islandRockRegions||[]).some(poly=>p.polygon(x,y,r,poly)))return {valid:false,reason:'rocky-edge'};
  // The inner top-surface boundary excludes the rocky perimeter underlay.
  const outline=scene.__islandSurfacePolygon;
  if(outline){const points=[];for(let i=0;i<outline.length;i+=2)points.push([outline[i],outline[i+1]]);
   if(!p.polygon(x,y,0,points)||points.some((a,i)=>p.segment(x,y,a,points[(i+1)%points.length])<=r))return {valid:false,reason:'bounds'};
  }
  const screen=map.convertInverseCoords(x,y,0,[0,0]),z=map.getCameraZoom(),sr=r*z;
  if(screen[0]-sr<ui.left||screen[0]+sr>ui.right||screen[1]-sr<ui.top||screen[1]+sr>ui.bottom)return {valid:false,reason:'bounds'};
  if(p.pathOverlaps(x,y,r))return {valid:false,reason:'path'};
  if(p.towers().some(o=>{if(options.ignoreTowers?.has(o))return false;const c=p.center(o);return Math.hypot(x-c[0],y-c[1])<p.minimumDistance(type,o)-1e-6;}))return {valid:false,reason:'tower'};
  if(p.blockers.some(o=>o.poly?p.polygon(x,y,r+o.margin,o.poly):Math.hypot(x-o.x,y-o.y)<=r+o.r+1e-6))return {valid:false,reason:'obstacle'};
  const cost=options.cost??sv.get('TowerShopCatalog').toJSObject().find(i=>i.Type===type)?.Cost;
  if(!Number.isFinite(cost)||cost<0)return {valid:false,reason:'type'};
  const obstaclePanel=scene.__obstaclePanel?.screenRect,panel=scene.__selectedPanel&&scene.__selectedPanel.screenRect,hud=get('HUDPanel')[0],layer=scene.getLayer('UI');
  const a=layer.convertInverseCoords(hud.getX(),hud.getY(),0,[0,0]),b=layer.convertInverseCoords(hud.getX()+hud.getWidth(),hud.getY()+hud.getHeight(),0,[0,0]);
  const rectHit=(a,b,c,d)=>{const nx=Math.max(a,Math.min(a+c,screen[0])),ny=Math.max(b,Math.min(b+d,screen[1]));return Math.hypot(screen[0]-nx,screen[1]-ny)<=sr;};
  if(sv.get('CampaignModal').getAsBoolean()||sv.get('CampaignUIConsumesClick').getAsBoolean()||sv.get('AudioUIConsumesClick').getAsBoolean()||sv.get('IndexBlocksInput').getAsBoolean()||sv.get('TowerUIConsumesClick').getAsBoolean()||sv.get('SelectedPanelPointerInside').getAsBoolean()||screen[0]>=ui.sidebarX||rectHit(a[0],a[1],b[0]-a[0],b[1]-a[1])||(panel&&rectHit(panel.x,panel.y,panel.w,panel.h))||(obstaclePanel&&rectHit(obstaclePanel.x,obstaclePanel.y,obstaclePanel.w,obstaclePanel.h)))return {valid:false,reason:'ui'};
  if(!options.ignoreGold&&sv.get('Money').getAsNumber()<cost)return {valid:false,reason:'gold',cost,radius:r};
  return {valid:true,reason:'',cost,radius:r,affordable:sv.get('Money').getAsNumber()>=cost};
 };
 p.cursor=()=>[gdjs.evtTools.input.getCursorX(scene,'',0),gdjs.evtTools.input.getCursorY(scene,'',0)];
}
// Legacy Nebula occupancy is widened without moving, deleting or charging its owner.
// Existing crowded towers remain; only subsequent placement is validated anew.
for(const o of p.towers()){
 const stored=o.getVariables().get('FootprintRadius').getAsNumber(),configured=p.config(o.getName()).Radius;
 if(!stored){
  o.getVariables().get('FootprintRadius').setNumber(configured);const [ox,oy]=p.offsets(o.getName());o.getVariables().get('FootprintOffsetX').setNumber(ox);o.getVariables().get('FootprintOffsetY').setNumber(oy);o.getVariables().get('FootprintX').setNumber(o.getCenterXInScene()+ox);o.getVariables().get('FootprintY').setNumber(o.getCenterYInScene()+oy);
 }else if(o.getName()==='NebulaBloomTower'&&stored<configured)o.getVariables().get('FootprintRadius').setNumber(configured);
}
p.refresh();
const indicator=get('TilePlacement_Indicator')[0],type=indicator.getAnimationName(),conf=p.config(type),[x,y]=p.cursor();
if(conf&&conf.Radius)p.positionSprite(indicator,type,x,y);
// Shop selection shows the indicator; every exit clears the actual build state.
if(indicator.isHidden()){if(p.active)p.stop();p.preview={x,y,type:'',valid:false};sv.get('PlacementValid').setBoolean(false);sv.get('MapPlacementFits').setBoolean(false);return;}
p.active=true;p.type=type;
const result=p.validate(type,x,y,{ignoreGold:true});p.preview={x,y,type,...result};
if(result.pad)p.positionSprite(indicator,type,result.x,result.y);   // the builder snaps onto its pad
sv.get('PlacementValid').setBoolean(!indicator.isHidden()&&result.valid);sv.get('MapPlacementFits').setBoolean(result.valid);sv.get('TowerCost').setNumber(result.cost||sv.get('TowerShopCatalog').toJSObject().find(i=>i.Type===type)?.Cost||0);
sv.get('PlacementBlockReason').setString(result.reason);
