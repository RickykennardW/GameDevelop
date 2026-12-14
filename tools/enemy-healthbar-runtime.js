// One native track/fill pair per living Enemy lifetime, after movement/combat.
// Detach cleanup at logical death: pooled bars can be reused before corpses expire.
const scene=runtimeScene;
let bars=scene.__enemyHealthBars;
if(!bars)bars=scene.__enemyHealthBars=new Map();
let state=scene.__enemyHealthBarState;
if(!state)state=scene.__enemyHealthBarState={config:scene.getVariables().get('EnemyHPBarConfig').toJSObject(),createdPairs:0};
// Status owners retain their own durations/icons. This registry only arranges
// every registered buff/debuff in one centered row above the native HP track.
if(!scene.__enemyStatusIcons){
 const cfg=scene.getVariables().get('EnemyStatusIconConfig').toJSObject();
 const row=scene.__enemyStatusIcons={config:cfg,owners:new Map()};
 row.removeOwner=record=>{
  if(record.enemy.getUniqueId()===record.id)record.enemy.unregisterDestroyCallback(record.cleanup);
  if(row.owners.get(record.id)===record)row.owners.delete(record.id);
 };
 row.set=(enemy,key,icon,size,order=100)=>{
  const id=enemy.getUniqueId();let owner=row.owners.get(id);
  if(!owner){owner={id,enemy,icons:new Map()};owner.cleanup=()=>row.removeOwner(owner);enemy.registerDestroyCallback(owner.cleanup);row.owners.set(id,owner);}
  let item=owner.icons.get(key);if(!item){item={key};owner.icons.set(key,item);}
  item.icon=icon;item.uid=icon.getUniqueId();item.size=size;item.order=order;icon.getVariables().get('OwnerEnemyId').setNumber(id);
  return item;
 };
 row.remove=(enemy,key,ownerId=enemy.getUniqueId())=>{
  const owner=row.owners.get(ownerId);if(!owner||owner.enemy!==enemy)return;owner.icons.delete(key);if(!owner.icons.size)row.removeOwner(owner);
 };
 row.render=()=>{
  const live=new Set(scene.getObjects('Enemy')),objects=new Map();
  const present=icon=>{const name=icon.getName();if(!objects.has(name))objects.set(name,new Set(scene.getObjects(name)));return objects.get(name).has(icon);};
  for(const owner of [...row.owners.values()]){
   const enemy=owner.enemy,pair=scene.__enemyHealthBars.get(owner.id);
   if(enemy.getUniqueId()!==owner.id||!live.has(enemy)||enemy.getBehavior('Health').IsDead()||!pair){row.removeOwner(owner);continue;}
   for(const [key,item]of owner.icons)if(item.icon.getUniqueId()!==item.uid||!present(item.icon)||item.icon.getVariables().get('OwnerEnemyId').getAsNumber()!==owner.id)owner.icons.delete(key);
   const items=[...owner.icons.values()].sort((a,b)=>a.order-b.order||a.key.localeCompare(b.key));
   if(!items.length){row.removeOwner(owner);continue;}
   const total=items.reduce((sum,item)=>sum+item.size,0)+(items.length-1)*cfg.HorizontalSpacing;
   const center=pair.background.getCenterXInScene(),bottom=pair.background.getY()-cfg.GapAboveHealthBar;let x=center-total/2;
   owner.layout={center,bottom,width:total,count:items.length};
   for(const [i,item]of items.entries()){
    const icon=item.icon;icon.setLayer(enemy.getLayer());icon.setWidth(item.size);icon.setHeight(item.size);icon.setPosition(x,bottom-item.size);
    icon.setZOrder(pair.fill.getZOrder()+cfg.ZOrderOffset+i);icon.hide(enemy.isHidden());x+=item.size+cfg.HorizontalSpacing;
   }
  }
 };
 row.dispose=()=>{for(const owner of [...row.owners.values()])row.removeOwner(owner);};
 if(!gdjs.__celestialStatusLayoutCallback){gdjs.__celestialStatusLayoutCallback=true;gdjs.callbacksRuntimeSceneUnloading.push(s=>s.__enemyStatusIcons?.dispose());}
}
const backgrounds=new Set(scene.getObjects('HealthBarBackground'));
const fills=new Set(scene.getObjects('HealthBarFill'));
const living=new Set();
const dispose=pair=>{
 if(pair.disposed)return;pair.disposed=true;
 if(pair.enemy.getUniqueId()===pair.id)pair.enemy.unregisterDestroyCallback(pair.cleanup);
 // References alone are insufficient: GDevelop reinitializes pooled object instances.
 for(const [object,uid]of [[pair.background,pair.backgroundId],[pair.fill,pair.fillId]])
  if(object.getUniqueId()===uid&&object.getVariables().get('OwnerEnemyId').getAsNumber()===pair.id)object.deleteFromScene();
 if(bars.get(pair.id)===pair)bars.delete(pair.id);
};
for(const enemy of scene.getObjects('Enemy')){
 const id=enemy.getUniqueId(),health=enemy.getBehavior('Health');let pair=bars.get(id);
 if(health.IsDead()) {if(pair)dispose(pair);continue;}
 living.add(id);
 if(pair&&(pair.enemy!==enemy||pair.background.getUniqueId()!==pair.backgroundId||pair.fill.getUniqueId()!==pair.fillId||!backgrounds.has(pair.background)||!fills.has(pair.fill))){dispose(pair);pair=null;}
 if(!pair){
  const background=scene.createObject('HealthBarBackground'),fill=scene.createObject('HealthBarFill');
  pair={id,enemy,background,fill,backgroundId:background.getUniqueId(),fillId:fill.getUniqueId(),width:-1,height:-1,ratio:-1,color:'',disposed:false};
  pair.cleanup=()=>dispose(pair);enemy.registerDestroyCallback(pair.cleanup);bars.set(id,pair);state.createdPairs++;
  background.getVariables().get('OwnerEnemyId').setNumber(id);fill.getVariables().get('OwnerEnemyId').setNumber(id);
  background.setColor('255;255;255');background.setOpacity(255);fill.setOpacity(255);
 }
 const type=enemy.getVariables().get('EnemyType').getAsString(),cfg=state.config.Types[type]||state.config.Types.Basic;
 const width=cfg.Width,height=state.config.Height,current=health.Health(),maximum=health.MaxHealth();
 const ratio=Number.isFinite(current)&&Number.isFinite(maximum)&&maximum>0?Math.max(0,Math.min(1,current/maximum)):0;
 // Stable world dimensions/offsets, independent of HP, atlas size and render-only scale.
 const x=enemy.getCenterXInScene()-width/2,y=enemy.getCenterYInScene()-cfg.HeadOffset-height;
 const layer=enemy.getLayer();
 for(const object of [pair.background,pair.fill])if(object.getLayer()!==layer)object.setLayer(layer);
 pair.background.setZOrder(state.config.ZOrder);pair.fill.setZOrder(state.config.ZOrder+1);
 pair.background.setPosition(x,y);pair.fill.setPosition(x+1,y+1);
 if(pair.width!==width||pair.height!==height){
  pair.background.setWidth(width);pair.background.setHeight(height);pair.fill.setHeight(height-2);
  pair.width=width;pair.height=height;pair.ratio=-1;
 }
 if(pair.ratio!==ratio){pair.fill.setWidth((width-2)*ratio);pair.ratio=ratio;}
 const color=ratio>.6?'93;203;123':ratio>=.3?'239;192;70':'235;84;96';
 if(pair.color!==color){pair.fill.setColor(color);pair.color=color;}
 pair.background.hide(enemy.isHidden());pair.fill.hide(enemy.isHidden()||ratio<=0);
}
// Also recover from unusual external deletions without accumulating orphan owners.
for(const [id,pair]of bars)if(!living.has(id))dispose(pair);
// HIT NUMBERS (user, 2026-12-10): small damage numbers drawn on the mob being hit.
// 'single' (Star Cannon shells): one number per hit, popping on the mob and drifting up a little.
// 'stack' (Nebula Bloom mortar, Solar Prism beam, poison ticks, fusions): one number per mob and source that keeps
// adding up while the damage continues, then fades shortly after the last tick. Fed by star.deal and sp.deal.
if(!scene.__hitNumbers){
 const root=scene.getLayer('').getRenderer().getRendererObject();root.sortableChildren=true;
 const box=new PIXI.Container();box.zIndex=29700;root.addChild(box);
 const COL={single:0xfff1c9,beam:0xffc35a,bloom:0xe39bff,poison:0x9ff07a,fusion:0x8fe3ff};
 const hn=scene.__hitNumbers={enabled:true,box,live:[],stacks:new Map(),pool:[],stats:{single:0,stack:0,shown:0},max:90};
 const make=()=>hn.pool.pop()||new PIXI.Text('',{fontFamily:'Arial',fontSize:12,fontWeight:'bold',fill:0xffffff,stroke:0x120a18,strokeThickness:3,lineJoin:'round'});
 const take=(value,color,boss)=>{const t=make();t.resolution=3;t.anchor.set(.5);t.text=value;t.style.fill=color;t.alpha=1;t.visible=true;box.addChild(t);return t;};
 const drop=n=>{n.t.parent?.removeChild(n.t);n.t.visible=false;if(hn.pool.length<120)hn.pool.push(n.t);else n.t.destroy();if(n.key&&hn.stacks.get(n.key)===n)hn.stacks.delete(n.key);};
 const fmt=v=>v>=10||v<=0?String(Math.round(v)):v>=1?String(Math.round(v)):v.toFixed(1);
 hn.kind=(owner,tick)=>{if(tick)return'poison';const n=owner?.getName?.()||'';const f=scene.__fusionEvolution?.type?.(owner);if(f)return'fusion';return n==='SolarPrismTower'?'beam':n==='NebulaBloomTower'?'bloom':'fusion';};
 hn.add=(enemy,amount,owner,style='stack',tick=false)=>{
  if(!hn.enabled||!enemy||!(amount>0))return;const id=enemy.getUniqueId(),boss=enemy.getVariables().get('CampaignBoss')?.getAsBoolean?.()||!!enemy.__jackState||!!enemy.__golemState||!!enemy.__queenState||!!enemy.__kingState||!!enemy.__aceState||!!enemy.__jokerState,royal=(scene.__queen?.reduction(enemy)||0)>0;
  if(style==='single'){
   if(hn.live.length>=hn.max)drop(hn.live.shift());
   const n={kind:'single',enemy,id,age:0,life:.62,dx:(Math.random()-.5)*12,dy:-4-Math.random()*6,t:take(fmt(amount),royal?0xbff6ff:COL.single,boss),boss};hn.live.push(n);hn.stats.single++;hn.stats.shown++;return;
  }
  const kind=hn.kind(owner,tick),key=id+':'+kind;let n=hn.stacks.get(key);
  if(!n||n.enemy.getUniqueId()!==id){if(hn.live.length>=hn.max)drop(hn.live.shift());
   const slot={beam:-1,bloom:1,poison:0,fusion:0}[kind];n={kind,key,enemy,id,total:0,age:0,idle:0,pulse:0,dx:slot*10,dy:kind==='poison'?6:-2,t:take('',COL[kind],boss),boss};hn.stacks.set(key,n);hn.live.push(n);hn.stats.shown++;}
  n.total+=amount;n.idle=0;n.pulse=1;n.t.text=fmt(n.total);n.t.style.fill=royal?0xbff6ff:COL[kind];hn.stats.stack++;if(royal)hn.stats.royal=(hn.stats.royal||0)+1;
 };
 // Royal Tide heal (tools/queen-runtime.js): a green-cyan "+N" that rises like a single hit.
 hn.heal=(enemy,amount)=>{
  if(!hn.enabled||!enemy||!(amount>0))return;if(hn.live.length>=hn.max)drop(hn.live.shift());
  const n={kind:'single',enemy,id:enemy.getUniqueId(),age:0,life:.9,dx:(Math.random()-.5)*8,dy:-10,t:take('+'+fmt(amount),0x6fffd2,false),boss:false};hn.live.push(n);hn.stats.heal=(hn.stats.heal||0)+1;hn.stats.shown++;
 };
 // Sized in screen pixels (about 11 px, 13 px on a boss) whatever the camera zoom, so they stay small but readable.
 hn.tick=dt=>{
  const live=new Set(scene.getObjects('Enemy')),z=Math.max(.2,scene.getLayer('').getCameraZoom()),u=1/z;
  hn.live=hn.live.filter(n=>{
   const here=n.enemy.getUniqueId()===n.id&&live.has(n.enemy)&&!n.enemy.isHidden();
   if(here){n.x=n.enemy.getCenterXInScene();n.y=n.enemy.getCenterYInScene()-(n.boss?30:6);}
   if(n.x===undefined){drop(n);return false;}
   const sc=(n.boss?13:11)/12*u;
   if(n.kind==='single'){
    n.age+=dt;const q=n.age/n.life;if(q>=1){drop(n);return false;}
    const pop=q<.14?1.55-3.9*q:1;n.t.scale.set(pop*sc);n.t.position.set(n.x+(n.dx-0)*u*.8,n.y+(n.dy-22*q)*u);n.t.alpha=q<.55?1:1-(q-.55)/.45;return true;
   }
   n.idle+=dt;if(!here&&hn.stacks.get(n.key)===n)hn.stacks.delete(n.key); // a dead mob's total drifts off and fades
   const hold=.55,fade=.4;if(n.idle>=hold+fade){drop(n);return false;}
   n.pulse=Math.max(0,n.pulse-dt*7);const out=Math.max(0,(n.idle-hold)/fade);
   n.t.scale.set((1+.28*n.pulse)*sc);n.t.position.set(n.x+n.dx*u,n.y+(n.dy-14*out)*u);n.t.alpha=1-out;return true;
  });
 };
 // Player preference (pause menu): OFF creates no number objects at all and clears the ones on screen.
 hn.enable=on=>{hn.enabled=on;if(!on){for(const n of hn.live.slice())drop(n);hn.live=[];hn.stacks.clear();}};
 hn.enabled=(scene.__audio?.settings||scene.getGame().__celestialAudioSettings)?.DamageNumbers!==false;
 hn.dispose=()=>{for(const n of hn.live)n.t.destroy();for(const t of hn.pool)t.destroy();hn.live=[];hn.pool=[];hn.stacks.clear();if(!box.destroyed)box.destroy();};
 if(!gdjs.__celestialHitNumberCallback){gdjs.__celestialHitNumberCallback=true;gdjs.callbacksRuntimeSceneUnloading.push(s=>s.__hitNumbers?.dispose());}
}
{const tm=scene.getTimeManager(),paused=scene.getVariables().has('PauseActive')&&scene.getVariables().get('PauseActive').getAsBoolean();scene.__hitNumbers.tick(paused?0:Math.min(.1,tm.getElapsedTime()/1000));}
