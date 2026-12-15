// KING, THE CONQUEROR: Chapter 3 boss, a battlefield controller (user, 2026-12-10). Data: scene variable KingConfig
// (tools/build-king.py from tools/king-config.json); HP / armour / speed / reward come from the Chapter 3 Boss block of
// tools/campaign-config.json. Like Jack and Queen he is a native Enemy (route, Health, hitbox, Gold, leaks) claimed through the
// Void Golem owner, so movement, death and render hooks reach this owner without a second dispatch path.
// ROOT BINDING (Sovereign's Grasp): every 22 s (configurable; a little faster below 50% HP, never under MinimumCooldown) he stops
// and raises his greatclub (Prep: a root rune at his feet, his reach drawn on the ground, a warning reticle on each chosen tower,
// a charging sound), then slams it down (Eruption): corrupted roots burst from the ground and run to up to MaxTowers towers
// inside Radius, wrapping their bases. A bound tower is stunned for StunDuration: it finds no target, so it cannot fire, aim or
// start a beam; its stats, upgrades, cooldowns, Fusion, selection, upgrading and selling are untouched. Every tower loop asks
// k.stunned(tower) (star-cannon, nebula-bloom, solar-prism, fusion-evolution-combat). A recast refreshes a stun to at most
// MaxStunDuration from now, never longer. Targets favour the most invested towers and avoid the ones bound by the last cast
// when others are available. Sold towers drop their stun at once. He stays damageable throughout; a death cancels roots in flight.
// Boss intro: the field darkens and shakes, roots break the ground, a root mound rises, King emerges, crown and chest light,
// he swings the greatclub, title card.
const scene=runtimeScene,sv=scene.getVariables();
let k=scene.__king;
if(!k&&sv.has('KingConfig')){
 const C=sv.get('KingConfig').toJSObject(),T=C.RootBinding,IM=scene.getGame().getImageManager();
 const hex=s=>parseInt(String(s).replace('#',''),16),COL={violet:hex(C.Colors.Violet),green:hex(C.Colors.Green),moss:hex(C.Colors.Moss),gold:hex(C.Colors.Gold),deep:hex(C.Colors.Deep)};
 k=scene.__king={config:C,now:0,actors:new Map(),textures:new Map(),stuns:new Map(),roots:[],fx:[],parts:[],intro:null,lastTargets:new Set(),
  stats:{casts:0,eruptions:0,stunned:0,refreshed:0,released:0,cancelled:0,sold:0,empty:0,empowered:0,intros:0,sounds:{},lastTargets:[],maxStun:0}};
 const TOWERS=['StarCannonTower','NebulaBloomTower','SolarPrismTower','GravitySpireTower'];
 const alive=e=>scene.getObjects('Enemy').includes(e)&&!e.getBehavior('Health').IsDead()&&!e.getVariables().get('PathFinished').getAsBoolean();
 const play=key=>{k.stats.sounds[key]=(k.stats.sounds[key]||0)+1;scene.__audio?.play(key);};
 const center=t=>scene.__freePlacement?.center?scene.__freePlacement.center(t):[t.getCenterXInScene(),t.getCenterYInScene()];
 k.has=e=>e.getVariables().get('EnemyType').getAsString()===C.Type;
 k.towers=()=>{if(scene.__freePlacement?.towers)return scene.__freePlacement.towers();const out=new Set();for(const n of TOWERS)for(const t of scene.getObjects(n))out.add(t);for(const s of scene.__fusionEvolution?.rigs?.values?.()||[])if(s.tower&&scene.getObjects(s.tower.getName()).includes(s.tower))out.add(s.tower);return [...out];};
 k.towerAlive=t=>!!t&&scene.getObjects(t.getName()).includes(t)&&!t.isHidden();
 // ---------------------------------------------------------------- tower stun (read by every tower loop)
 k.stunned=t=>{if(!t)return false;if(scene.__jack?.staggered?.(t))return true;   // Jack's fireball (tools/jack-runtime.js)
  const r=k.stuns.get(t.getUniqueId());return !!r&&r.tower===t&&k.now<r.until;};
 k.stunLeft=t=>{const r=t&&k.stuns.get(t.getUniqueId());return r&&r.tower===t?Math.max(0,r.until-k.now):0;};
 k.stun=t=>{
  if(scene.__ace?.frozen(t)){k.stats.skippedFrozen=(k.stats.skippedFrozen||0)+1;return null;}   // never two hard disables on one tower
  const id=t.getUniqueId();let r=k.stuns.get(id);const until=k.now+Math.min(T.StunDuration,T.MaxStunDuration);
  if(r&&r.tower===t&&!r.gone){r.until=Math.min(k.now+T.MaxStunDuration,Math.max(r.until,until));r.pulse=1;k.stats.refreshed++;return r;}
  r={id,tower:t,start:k.now,until,pulse:1,gone:false,releasing:0};k.stuns.set(id,r);k.stats.stunned++;
  r.cleanup=()=>{k.stats.sold++;k.drop(r,false);};t.registerDestroyCallback(r.cleanup);play('KingWrap');play('KingStun');return r;
 };
 k.drop=(r,released)=>{
  if(r.gone)return;r.gone=true;try{r.tower.unregisterDestroyCallback(r.cleanup);}catch(e){}
  if(k.stuns.get(r.id)===r)k.stuns.delete(r.id);
  if(released){k.stats.released++;const [x,y]=r.pos||[0,0];k.fx.push({kind:'withdraw',x,y,start:k.now,life:.6,scale:r.scale||1});for(let n=0;n<10;n++)k.spark(x,y+8,n%2?COL.green:COL.violet,60);play('KingWithdraw');}
 };
 // ---------------------------------------------------------------- native enemy owner
 k.ensure=e=>{
  if(e.__kingUid===e.getUniqueId())return e.__kingState;
  const id=e.getUniqueId(),v=e.getVariables(),h=e.getBehavior('Health'),cx=e.getCenterXInScene(),cy=e.getCenterYInScene(),L=C.LogicalSize;
  e.setAnimationName('KingIdle_'+(v.get('Facing').getAsString()||'Right'));e.setWidth(L);e.setHeight(L);e.setPosition(cx-L/2,cy-L/2);e.setAngle(0);e.flipX(false);e.setOpacity(0);
  const st=e.__kingState={id,phase:'walk',phaseStart:k.now,nextCast:k.now+T.FirstDelay,dying:false,deathStart:0,hitUntil:0,lastHP:h.Health(),castCount:0,releaseCount:0,casting:false,castStart:0,
   mode:'Idle',modeStart:k.now,direction:v.get('Facing').getAsString()||'Right',empowered:false,introUntil:0,hold:null,lastFrame:-1,lastCastEnd:null,warned:false,targets:[],attackUntil:0};
  e.__kingUid=id;k.actors.set(id,e);
  const cleanup=()=>{k.actors.delete(id);e.unregisterDestroyCallback(cleanup);};e.registerDestroyCallback(cleanup);
  v.get('EnemyState').setString('Moving');v.get('IsCasting').setBoolean(false);v.get('SkillCooldown').setNumber(T.FirstDelay);v.get('SkillCastTimer').setNumber(0);
  return st;
 };
 k.cooldown=st=>st.empowered?Math.max(T.MinimumCooldown,T.EmpoweredCooldown):Math.max(T.MinimumCooldown,T.Cooldown);
 k.hold=(e,st)=>{const v=e.getVariables();if(!st.hold)st.hold={x:e.getX(),y:e.getY(),waypoint:v.get('Waypoint').getAsNumber(),facing:v.get('Facing').getAsString()||'Right'};
  e.setPosition(st.hold.x,st.hold.y);v.get('Waypoint').setNumber(st.hold.waypoint);v.get('Facing').setString(st.hold.facing);v.get('IsMoving').setBoolean(false);};
 // Strategic targets: the most invested towers in reach first; towers bound by the previous cast only when nothing else qualifies.
 // o (Joker, tools/joker-runtime.js): radius / max / cap override and an exclude(tower) filter (no second hard disable).
 k.pick=(e,o={})=>{
  const x=e.getCenterXInScene(),y=e.getCenterYInScene(),list=[],R=o.radius||T.Radius;
  for(const t of k.towers()){
   if(!k.towerAlive(t)||o.exclude?.(t))continue;const [tx,ty]=center(t),d=Math.hypot(tx-x,ty-y);if(d>R)continue;
   const v=t.getVariables(),worth=(v.has('TotalInvestment')?v.get('TotalInvestment').getAsNumber():0)||(v.has('PurchasePrice')?v.get('PurchasePrice').getAsNumber():0)||100;
   list.push({t,d,score:worth*(k.lastTargets.has(t.getUniqueId())?T.RepeatPenalty:1)-d*.05});
  }
  const all=k.towers().filter(k.towerAlive).length;   // never bind every tower on the map
  return list.sort((a,b)=>b.score-a.score).slice(0,Math.max(0,Math.min(o.max??T.MaxTowers,o.cap??all-1,all-1))).map(o=>o.t);
 };
 k.begin=(e,st)=>{
  st.phase='prep';st.phaseStart=k.now;st.casting=true;st.castStart=k.now;st.castCount++;st.hold=null;k.hold(e,st);k.stats.casts++;
  st.targets=k.pick(e);k.stats.lastTargets=st.targets.map(t=>t.getUniqueId());
  const v=e.getVariables();v.get('IsCasting').setBoolean(true);v.get('EnemyState').setString('Casting');v.get('SkillAppliedThisCast').setBoolean(false);
  k.fx.push({kind:'rune',ref:e,id:st.id,start:k.now,life:T.PrepDuration+T.EruptionDuration});play('KingCharge');play('KingSwing');return true;
 };
 k.beforeMove=e=>{
  const st=k.ensure(e),v=e.getVariables();
  if(v.get('PathFinished').getAsBoolean()||v.get('Waypoint').getAsNumber()>=sv.get('MonsterPathPointCount').getAsNumber()){
   st.casting=false;v.get('IsCasting').setBoolean(false);v.get('EnemyState').setString('ReachedBase');v.get('PathFinished').setBoolean(true);return false;}
  if(sv.get('GameOver').getAsBoolean()||st.dying)return false;
  if(k.now<st.introUntil||k.now<st.attackUntil){k.hold(e,st);return false;}
  if(st.phase==='walk'){
   st.hold=null;v.get('SkillCooldown').setNumber(Math.max(0,st.nextCast-k.now));
   if(k.now+1e-8>=st.nextCast&&k.begin(e,st))return false;
   v.get('EnemyState').setString('Moving');return true;
  }
  k.hold(e,st);v.get('SkillCastTimer').setNumber(k.now-st.castStart);return false;
 };
 // ---------------------------------------------------------------- Root Binding
 k.erupt=(e,st)=>{
  const x=e.getCenterXInScene(),y=e.getCenterYInScene()+14,targets=st.targets.filter(k.towerAlive);st.releaseCount++;k.stats.eruptions++;
  e.getVariables().get('SkillAppliedThisCast').setBoolean(true);k.lastTargets=new Set(targets.map(t=>t.getUniqueId()));k.stats.lastTargets=[...k.lastTargets];
  const big=st.empowered?T.EmpoweredRootScale:1;k.fx.push({kind:'quake',x,y,start:k.now,life:.6,strong:st.empowered});play('KingSlam');play('KingCrack');
  for(let n=0;n<(st.empowered?34:22);n++)k.spark(x,y,n%3?COL.green:COL.violet,140);
  if(!targets.length){k.stats.empty++;return;}   // no tower in reach: the slam lands, no roots, no invisible status
  play('KingErupt');const travel=T.EruptionDuration*.55;
  for(const t of targets){
   const [tx,ty]=center(t),dist=Math.hypot(tx-x,ty-y),n=Math.max(3,Math.round(dist/30)),spikes=[];
   for(let i=1;i<=n;i++){const q=i/n,jx=(Math.random()-.5)*14,jy=(Math.random()-.5)*8;spikes.push({x:x+(tx-x)*q+jx,y:y+(ty-y)*q+jy,at:travel*q,flip:Math.random()<.5,scale:(.2+.1*Math.random())*big*(i===n?0:1)});}
   k.roots.push({owner:st.id,ownerAlive:st.ownerAlive,tower:t,towerId:t.getUniqueId(),x,y,tx,ty,start:k.now,travel,spikes,arrived:false,withdraw:-1,scale:big});
  }
 };
 k.update=()=>{
  for(const e of k.actors.values()){
   const st=e.__kingState,v=e.getVariables();if(st.dying||!alive(e))continue;const age=k.now-st.phaseStart,h=e.getBehavior('Health');
   if(!st.empowered&&h.Health()/h.MaxHealth()<=T.EmpoweredThreshold){st.empowered=true;k.stats.empowered++;st.nextCast=Math.min(st.nextCast,k.now+k.cooldown(st));
    k.fx.push({kind:'flash',x:e.getCenterXInScene(),y:e.getCenterYInScene()-40,start:k.now,life:.8,size:130});play('KingEmpower');}
   if(st.phase==='prep'&&age+1e-8>=T.PrepDuration){st.phase='erupt';st.phaseStart=k.now;k.erupt(e,st);}
   else if(st.phase==='erupt'&&age+1e-8>=T.EruptionDuration){st.phase='recover';st.phaseStart=k.now;}
   else if(st.phase==='recover'&&age+1e-8>=T.RecoverDuration){st.phase='walk';st.phaseStart=k.now;st.casting=false;st.hold=null;st.lastCastEnd=k.now;st.nextCast=k.now+k.cooldown(st);st.targets=[];v.get('IsCasting').setBoolean(false);v.get('EnemyState').setString('Moving');}
  }
  // roots reach their tower, bind it; a root whose tower was sold, or whose King died, withdraws without binding
  for(const r of k.roots){
   if(r.withdraw>=0)continue;const owner=[...k.actors.values()].find(e=>e.__kingState.id===r.owner),valid=r.tower.getUniqueId()===r.towerId&&k.towerAlive(r.tower);
   const caster=r.ownerAlive?r.ownerAlive():!!owner&&!owner.__kingState.dying;   // Joker casts Root Binding through this runtime
   if(!valid||!caster){if(!r.arrived)k.stats.cancelled++;r.withdraw=k.now;continue;}
   if(!r.arrived&&k.now-r.start>=r.travel){r.arrived=true;const s=k.stun(r.tower);if(!s){r.withdraw=k.now;continue;}s.pos=[r.tx,r.ty];s.scale=r.scale;s.root=r;r.stun=s;}
  }
  for(const s of [...k.stuns.values()]){
   const t=s.tower;if(t.getUniqueId()!==s.id||!k.towerAlive(t)){k.drop(s,false);continue;}
   k.stats.maxStun=Math.max(k.stats.maxStun,s.until-k.now);if(k.now>=s.until){k.drop(s,true);if(s.root&&s.root.withdraw<0)s.root.withdraw=k.now;}
  }
  for(const r of k.roots)if(r.withdraw<0&&r.arrived&&(!r.stun||r.stun.gone))r.withdraw=k.now;
  k.roots=k.roots.filter(r=>r.withdraw<0||k.now-r.withdraw<.7);
 };
 k.setAnimation=(e,requested)=>{
  const st=k.ensure(e),v=e.getVariables(),dir=st.hold?.facing||v.get('Facing').getAsString()||'Right';
  const ea=st.phase==='erupt'?k.now-st.phaseStart:0;
  const mode=st.dying?'Death':st.phase==='prep'?'Prep':st.phase==='erupt'?(ea<.4?'Slam':'Cast'):st.phase==='recover'?'Recover':k.now<st.attackUntil?'Attack':k.now<st.hitUntil?'Hit':(requested||'').includes('Move')?'Move':'Idle',name='King'+mode+'_'+dir;
  if(e.getAnimationName()!==name){const cx=e.getCenterXInScene(),cy=e.getCenterYInScene(),L=C.LogicalSize;e.setAnimationName(name);e.setWidth(L);e.setHeight(L);e.setPosition(cx-L/2,cy-L/2);e.setAnimationFrame(0);e.setAnimationElapsedTime(0);e.playAnimation();}
  if(st.mode!==mode){st.mode=mode;st.modeStart=k.now;}st.direction=dir;
 };
 k.beginDeath=e=>{
  const st=k.ensure(e);if(st.dying)return;st.dying=true;st.deathStart=k.now;st.casting=false;st.hitUntil=0;
  const v=e.getVariables();v.get('IsCasting').setBoolean(false);v.get('EnemyState').setString('Dying');v.get('IsMoving').setBoolean(false);k.setAnimation(e,'Death');
  for(let n=0;n<40;n++)k.spark(e.getCenterXInScene(),e.getCenterYInScene()-20,n%3?COL.violet:COL.green,110);k.fx.push({kind:'flash',x:e.getCenterXInScene(),y:e.getCenterYInScene()-10,start:k.now,life:.7,size:130});play('KingDeath');
 };
 k.postCombat=()=>{};
 // ---------------------------------------------------------------- boss integration (tools/campaign-game-runtime.js)
 k.bossSpawned=(e,boss)=>{const st=k.ensure(e);st.lastHP=boss.HP;st.nextCast=k.now+T.FirstDelay+C.Intro.Duration;k.startIntro(e);};
 k.startIntro=e=>{const st=k.ensure(e);st.introUntil=k.now+C.Intro.Duration;k.intro={id:st.id,e,start:k.now,x:e.getCenterXInScene(),y:e.getCenterYInScene(),swung:false};k.stats.intros++;play('KingAppear');
  k.fx.push({kind:'introMound',x:k.intro.x,y:k.intro.y+12,start:k.now,life:C.Intro.Duration*.9});};
 k.boundCount=()=>{let n=0;for(const s of k.stuns.values())if(!s.gone&&k.now<s.until)n++;return n;};
 k.hint=e=>{const st=e.__kingState;if(!st)return '';if(k.now<st.introUntil)return 'THE CONQUEROR AWAKENS';
  if(st.phase==='prep'||st.phase==='erupt')return 'ROOT BINDING - CASTING';const n=k.boundCount();
  if(n)return n+' TOWERS BOUND';const left=Math.max(0,Math.ceil(st.nextCast-k.now));if(st.phase==='walk'&&left<=T.WarningLead)return 'ROOT BINDING IMMINENT';
  return 'ROOT BINDING IN '+left+' S';};
 k.portraitTexture=()=>IM.getPIXITexture(C.Portrait);
 // ---------------------------------------------------------------- drawing
 k.texture=(dir,mode,frame)=>{
  const view=C.Views[dir],key=dir+':'+mode+':'+frame;if(k.textures.has(key))return k.textures.get(key);
  const row=C.Modes.indexOf(mode),base=IM.getPIXITexture(view.Image);if(!base.valid)return base;
  const t=new PIXI.Texture(base.baseTexture,new PIXI.Rectangle(frame*view.CellWidth,row*view.CellHeight,view.CellWidth,view.CellHeight));k.textures.set(key,t);return t;
 };
 // the root strips and the stun seal are not object animations, so they load on first use (like tools/enemy-variant-runtime.js)
 k.image=img=>{const r=IM._getImageResource?.(img);if(!r)return null;const t=IM._loadedTextures.get(r);if(t)return t.valid&&!t.destroyed&&t.baseTexture?.valid?t:null;const n=IM.getOrLoadPIXITexture(img);return n&&n!==IM._invalidTexture&&n.valid&&n.baseTexture?.valid?n:null;};
 k.rootTexture=(kind,frame)=>{
  const key='root:'+kind+':'+frame;if(k.textures.has(key))return k.textures.get(key);const base=k.image(C.Roots[kind]);if(!base)return PIXI.Texture.EMPTY;
  const S=C.Roots.FrameSize,t=new PIXI.Texture(base.baseTexture,new PIXI.Rectangle(frame*S,0,S,S));k.textures.set(key,t);return t;
 };
 k.rig=e=>{
  let rig=e.__kingRig;const id=e.getUniqueId();
  if(!rig||rig.id!==id||rig.container.destroyed){
   if(rig&&!rig.container.destroyed)rig.container.destroy({children:true,texture:false,baseTexture:false});
   const container=new PIXI.Container(),shadow=new PIXI.Graphics(),body=new PIXI.Sprite();container.addChild(shadow,body);rig=e.__kingRig={id,container,body,shadow};
   const cleanup=()=>{if(!container.destroyed)container.destroy({children:true,texture:false,baseTexture:false});e.unregisterDestroyCallback(cleanup);};e.registerDestroyCallback(cleanup);
  }
  const layer=scene.getLayer(e.getLayer()).getRenderer().getRendererObject();if(rig.container.parent!==layer){layer.sortableChildren=true;layer.addChild(rig.container);}
  rig.container.zIndex=e.getZOrder()+.25;rig.container.position.set(e.getCenterXInScene(),e.getCenterYInScene());rig.container.scale.set(scene.__worldStyle?.enemyVisualMultiplier||1);rig.container.visible=!e.isHidden();return rig;
 };
 k.spark=(x,y,color,speed)=>{const a=Math.random()*Math.PI*2,sp=speed*(.35+Math.random()*.65);k.parts.push({x,y,vx:Math.cos(a)*sp,vy:Math.sin(a)*sp*.6-speed*.25,age:0,life:.4+Math.random()*.55,size:1+Math.random()*2,color});};
 k.gfx=()=>{k.image(C.Roots.Spike);k.image(C.Roots.Wrap);k.image(C.StunIcon);
  if(k.g&&!k.g.destroyed)return;const root=scene.getLayer('').getRenderer().getRendererObject();root.sortableChildren=true;
  k.ground=new PIXI.Graphics();k.ground.zIndex=6;k.sprites=new PIXI.Container();k.sprites.zIndex=28400;k.g=new PIXI.Graphics();k.g.zIndex=28500;k.add=new PIXI.Graphics();k.add.blendMode=PIXI.BLEND_MODES.ADD;k.add.zIndex=28501;
  k.badges=new PIXI.Container();k.badges.zIndex=28600;k.shade=new PIXI.Graphics();k.shade.zIndex=29000;k.top=new PIXI.Graphics();k.top.blendMode=PIXI.BLEND_MODES.ADD;k.top.zIndex=29600;
  root.addChild(k.ground,k.sprites,k.g,k.add,k.badges,k.shade,k.top);k.pool=[];k.badgePool=[];
 };
 const diamond=(g,x,y,w,h,color,alpha)=>g.beginFill(color,alpha).drawPolygon([x,y-h,x+w,y,x,y+h,x-w,y]).endFill();
 const dashedEllipse=(g,x,y,rx,ry,color,alpha,width,spin)=>{g.lineStyle(width,color,alpha);const n=44;for(let i=0;i<n;i+=2){const a0=spin+i/n*Math.PI*2,a1=spin+(i+1)/n*Math.PI*2;g.moveTo(x+Math.cos(a0)*rx,y+Math.sin(a0)*ry).lineTo(x+Math.cos(a1)*rx,y+Math.sin(a1)*ry);}g.lineStyle(0);};
 const rune=(g,x,y,r,spin,a,strong)=>{ // ancient root rune: double ring, root branches, four club marks
  g.lineStyle(2.2,COL.violet,.85*a).drawEllipse(x,y,r,r*.5).lineStyle(1.3,COL.green,.7*a).drawEllipse(x,y,r*.72,r*.36).lineStyle(0);
  for(let i=0;i<8;i++){const t=spin+i*Math.PI/4,c=Math.cos(t),s=Math.sin(t);g.lineStyle(1.4,strong?COL.violet:COL.green,.6*a).moveTo(x+c*r*.3,y+s*r*.15).quadraticCurveTo(x+Math.cos(t+.25)*r*.6,y+Math.sin(t+.25)*r*.3,x+c*r*.94,y+s*r*.47);
   g.moveTo(x+Math.cos(t+.15)*r*.62,y+Math.sin(t+.15)*r*.31).lineTo(x+Math.cos(t+.32)*r*.8,y+Math.sin(t+.32)*r*.4).lineStyle(0);}
  for(let i=0;i<4;i++){const t=-spin*1.2+i*Math.PI/2,cx=x+Math.cos(t)*r*.86,cy=y+Math.sin(t)*r*.43;for(const [dx,dy] of [[0,-3],[-3,1],[3,1]])g.beginFill(COL.gold,.8*a).drawCircle(cx+dx,cy+dy,2.2).endFill();}
  g.beginFill(COL.deep,.25*a).drawEllipse(x,y,r*.7,r*.35).endFill();
 };
 k.sprite=(tex,x,y,sx,sy,alpha,tint,anchorY=.72)=>{let s=k.pool[k.poolUsed++];if(!s){s=new PIXI.Sprite();k.pool.push(s);k.sprites.addChild(s);}s.visible=true;s.texture=tex;s.anchor.set(.5,anchorY);s.position.set(x,y);s.scale.set(sx,sy);s.alpha=alpha;s.tint=tint;s.zIndex=y;return s;};
 k.badge=(x,y,left,total,pulse)=>{
  let b=k.badgePool[k.badgeUsed++];
  if(!b){b={c:new PIXI.Container(),icon:new PIXI.Sprite(),ring:new PIXI.Graphics(),text:new PIXI.Text('',{fontFamily:'Arial',fontSize:11,fontWeight:'bold',fill:0xeedcff,stroke:0x10061c,strokeThickness:3})};
   b.icon.anchor.set(.5);b.text.anchor.set(.5,1);b.text.resolution=3;b.c.addChild(b.ring,b.icon,b.text);k.badges.addChild(b.c);k.badgePool.push(b);}
  const z=Math.max(.3,scene.getLayer('').getCameraZoom()),u=1/z;b.c.visible=true;b.c.position.set(x,y);b.c.scale.set(u*(1+.25*pulse));
  b.icon.texture=k.image(C.StunIcon)||PIXI.Texture.EMPTY;b.icon.width=b.icon.height=20;const f=Math.max(0,Math.min(1,left/total));
  b.ring.clear().lineStyle(2.5,0x10061c,.85).drawCircle(0,0,13).lineStyle(2,COL.violet,.95).arc(0,0,13,-Math.PI/2,-Math.PI/2+f*Math.PI*2).lineStyle(0);
  b.text.text=left.toFixed(1)+' s';b.text.position.set(0,-14);
 };
 k.render=()=>{
  k.gfx();const dt=Math.min(.05,gdjs.evtTools.runtimeScene.getElapsedTimeInSeconds(scene)),paused=sv.get('CampaignCombatPaused').getAsBoolean()||(sv.has('PauseActive')&&sv.get('PauseActive').getAsBoolean()),fdt=paused?0:dt;
  const g=k.g,ad=k.add,gr=k.ground;g.clear();ad.clear();gr.clear();k.shade.clear();k.top.clear();
  k.poolUsed=0;k.badgeUsed=0;
  // roots: modular spikes along the path, a wrap at each bound tower base, violet energy running toward the tower
  for(const r of k.roots){
   const age=k.now-r.start,w=r.withdraw>=0?Math.min(1,(k.now-r.withdraw)/.6):0;
   gr.lineStyle(2.4,0x0a0805,.55*(1-w)).moveTo(r.x,r.y);const reach=Math.min(1,age/r.travel);
   for(let i=1;i<=8;i++){const q=i/8*reach;gr.lineTo(r.x+(r.tx-r.x)*q+Math.sin(q*9+r.towerId)*5,r.y+(r.ty-r.y)*q+Math.cos(q*7)*3);}gr.lineStyle(0);
   for(const s of r.spikes){if(s.scale<=0)continue;const a=age-s.at;if(a<0)continue;const grow=Math.min(3,Math.floor(a/.06)),fr=w>0?Math.max(0,3-Math.floor(w*4)):grow;
    k.sprite(k.rootTexture('Spike',fr),s.x,s.y+8,s.scale*(s.flip?-1:1),s.scale,1-w*w,0xffffff,.66);}
   if(r.arrived){const ga=k.now-r.start-r.travel,fr=w>0?Math.max(0,3-Math.floor(w*4)):Math.min(3,Math.floor(ga/.07)),sc=.42*r.scale,stun=r.stun,pulse=stun?stun.pulse:0;
    k.sprite(k.rootTexture('Wrap',fr),r.tx,r.ty+16,sc,sc,1-w*w,0xffffff,.55);
    if(w===0){const p=.5+.5*Math.sin(k.now*6+r.towerId);ad.beginFill(COL.violet,.1+.08*p).drawEllipse(r.tx,r.ty+10,40*r.scale,18*r.scale).endFill();ad.lineStyle(1.6,COL.violet,.5+.3*p).drawEllipse(r.tx,r.ty+10,36*r.scale,16*r.scale).lineStyle(0);
     for(let n=0;n<3;n++){const q=((k.now*.9+n/3)%1);ad.beginFill(n%2?COL.violet:COL.green,.85*(1-q*.3)).drawCircle(r.x+(r.tx-r.x)*q,r.y+(r.ty-r.y)*q-2,2.2).endFill();}}}
  }
  // stun indicator above each bound tower: the King's seal, a countdown ring and seconds
  for(const s of k.stuns.values()){if(s.gone||!k.towerAlive(s.tower))continue;const [x,y]=center(s.tower);s.pulse=Math.max(0,s.pulse-fdt*3);k.badge(x,y-46,Math.max(0,s.until-k.now),T.StunDuration,s.pulse);s.pos=[x,y];
   if(!paused&&Math.random()<.35)k.parts.push({x:x+(Math.random()-.5)*44,y:y+14,vx:(Math.random()-.5)*8,vy:-18-Math.random()*16,age:0,life:.8,size:1.2+Math.random(),color:Math.random()<.6?COL.violet:COL.green});}
  for(let i=k.poolUsed;i<k.pool.length;i++)k.pool[i].visible=false;for(let i=k.badgeUsed;i<k.badgePool.length;i++)k.badgePool[i].c.visible=false;
  for(const e of k.actors.values()){
   const st=e.__kingState,h=e.getBehavior('Health'),hp=h.Health();
   if(hp<st.lastHP&&hp>0){st.hitUntil=k.now+C.HitDuration;play('KingHit');}st.lastHP=hp;
   if(st.dying&&k.now-st.deathStart+1e-8>=C.DeathDuration){e.deleteFromScene();continue;}
   if(!st.dying)k.setAnimation(e,e.getVariables().get('IsMoving').getAsBoolean()?'Move':'Idle');
   const mode=st.mode,period={Idle:C.IdleDuration,Move:C.MoveDuration,Attack:C.AttackDuration,Hit:C.HitDuration,Death:C.DeathDuration,Prep:T.PrepDuration,Slam:.4,Cast:.8,Recover:T.RecoverDuration}[mode];
   const age=mode==='Death'?k.now-st.deathStart:['Prep','Recover'].includes(mode)?k.now-st.phaseStart:k.now-st.modeStart;
   const frame=Math.min(C.Views.Down.Columns-1,Math.floor((['Idle','Move','Cast'].includes(mode)?age%period:Math.max(0,age))/period*C.Views.Down.Columns));e.setAnimationFrame(frame);e.setOpacity(0);
   if(mode==='Move'&&frame!==st.lastFrame&&frame%2===0)play('KingStep');st.lastFrame=frame;
   const rig=k.rig(e),view=C.Views[st.direction]||C.Views.Right,cx=e.getCenterXInScene(),cy=e.getCenterYInScene();
   rig.body.texture=k.texture(st.direction,mode,frame);rig.body.anchor.set(view.Anchor[0],view.Anchor[1]);rig.body.scale.set(C.PixelScale/(scene.__worldStyle?.enemyVisualMultiplier||1));
   rig.shadow.clear().beginFill(0x000000,.34).drawEllipse(0,14,36,13).endFill();
   let tint=k.now<st.hitUntil?0xe6d2ff:0xffffff,alpha=st.dying?Math.max(0,1-Math.max(0,k.now-st.deathStart-C.DeathDuration*.55)/(C.DeathDuration*.45)):1,rise=0;
   if(k.intro&&k.intro.id===st.id){const p=(k.now-k.intro.start)/C.Intro.Duration;if(p<1){rig.container.zIndex=29500;const em=Math.max(0,Math.min(1,(p-.3)/.3)),lit=Math.max(0,Math.min(1,(p-.58)/.2));
    alpha*=em;rise=(1-em)*34;const v=Math.round(255*lit);tint=Math.max((v<<16)|(v<<8)|v,0x0a0612);
    if(lit>0&&lit<1){ad.beginFill(COL.violet,.6*(1-Math.abs(lit-.5)*2)).drawCircle(cx,cy-122,7+12*lit).endFill();ad.beginFill(COL.violet,.5*(1-Math.abs(lit-.5)*2)).drawCircle(cx,cy-64,5+8*lit).endFill();}
    if(p>.8&&!k.intro.swung){k.intro.swung=true;st.attackUntil=k.now+C.AttackDuration;st.modeStart=k.now;play('KingSwing');}}}   // crown and chest light, he swings the greatclub
   rig.body.tint=tint;rig.body.alpha=alpha;rig.body.position.set(0,14+rise);rig.shadow.alpha=alpha;
   if(st.dying)continue;
   if(st.empowered){const p=.5+.5*Math.sin(k.now*2.6);gr.beginFill(COL.moss,.12+.06*p).drawEllipse(cx,cy+14,54+6*p,20+2*p).endFill();ad.lineStyle(1.6,COL.violet,.35+.25*p).drawEllipse(cx,cy+14,58+6*p,22+2*p).lineStyle(0);
    ad.beginFill(COL.violet,.18+.18*p).drawCircle(cx,cy-64,6+3*p).endFill();
    if(!paused&&Math.random()<.5)k.parts.push({x:cx+(Math.random()-.5)*70,y:cy+12,vx:(Math.random()-.5)*6,vy:-26-Math.random()*22,age:0,life:.9,size:1.2+Math.random(),color:Math.random()<.5?COL.green:COL.violet});}
   // cooldown ring at his feet; the last seconds show his reach on the ground
   if(st.phase==='walk'&&k.now>=st.introUntil){
    const total=Math.max(.01,st.nextCast-(st.lastCastEnd??(st.introUntil||0))),left=Math.max(0,st.nextCast-k.now),f=1-Math.min(1,left/total),warn=left<=T.WarningLead;
    gr.lineStyle(2,0x0c1408,.7).drawEllipse(cx,cy+14,40,15).lineStyle(2.5,warn?COL.violet:COL.green,warn?.6+.4*Math.sin(k.now*12):.7);
    const steps=Math.max(2,Math.round(48*f));for(let i=0;i<=steps;i++){const t=-Math.PI/2+f*Math.PI*2*i/steps,x=cx+Math.cos(t)*40,y=cy+14+Math.sin(t)*15;i?gr.lineTo(x,y):gr.moveTo(x,y);}gr.lineStyle(0);
    if(warn){dashedEllipse(gr,cx,cy+8,T.Radius,T.Radius*.5,COL.violet,.3+.2*Math.sin(k.now*8),1.5,k.now*.3);if(!st.warned){st.warned=true;play('KingCharge');}}
   }
   if(st.phase!=='walk')st.warned=false;
   // prep: his reach, a pulsing reticle on each tower he has chosen, energy gathering at the raised club
   if(st.phase==='prep'){const p=(k.now-st.phaseStart)/T.PrepDuration;dashedEllipse(gr,cx,cy+8,T.Radius,T.Radius*.5,COL.violet,.45+.3*p,2,k.now*.7);
    for(const t of st.targets){if(!k.towerAlive(t))continue;const [tx,ty]=center(t),q=.5+.5*Math.sin(k.now*14),r=30-8*p;
     ad.lineStyle(2,COL.violet,.6+.35*q).drawEllipse(tx,ty+10,r,r*.5).lineStyle(0);for(let i=0;i<4;i++){const a=i*Math.PI/2+k.now*2;diamond(ad,tx+Math.cos(a)*(r+6),ty+10+Math.sin(a)*(r+6)*.5,2.5,4,COL.violet,.8);}
     g.lineStyle(1.2,COL.violet,.25+.25*p).moveTo(cx,cy+12).lineTo(tx,ty+10).lineStyle(0);}
    const tx=cx+(st.direction==='Left'?-32:st.direction==='Up'?50:st.direction==='Right'?32:-50),ty=cy-116-50*Math.min(1,p*1.6),big=st.empowered?1.4:1;
    ad.beginFill(COL.violet,.22+.4*p).drawCircle(tx,ty,(5+10*p)*big).endFill().beginFill(COL.green,.5+.3*p).drawCircle(tx,ty,2+3*p).endFill();
    if(!paused&&Math.random()<.85){const a=Math.random()*Math.PI*2,d=44+Math.random()*30;k.parts.push({x:tx+Math.cos(a)*d,y:ty+Math.sin(a)*d*.7,tx,ty,age:0,life:.45,size:1.4+Math.random(),color:Math.random()<.5?COL.violet:COL.green,seek:true});}}
  }
  k.fx=k.fx.filter(f=>{
   const age=k.now-f.start;if(age>=f.life)return false;const p=age/f.life;
   if(f.kind==='rune'){const e=f.ref;if(e.getUniqueId()!==f.id)return false;const a=Math.min(1,age/.25)*(p>.85?(1-p)/.15:1),st=e.__kingState,r=62*(.7+.3*Math.min(1,age/.4))*(st?.empowered?1.15:1);
    rune(gr,e.getCenterXInScene(),e.getCenterYInScene()+12,r,k.now*1.2,a,st?.empowered);rune(ad,e.getCenterXInScene(),e.getCenterYInScene()+12,r,k.now*1.2,a*.4,st?.empowered);}
   else if(f.kind==='quake'){const r=(f.strong?110:85)*Math.min(1,p*2),a=1-p;gr.lineStyle(3,0x0a0805,.6*a);for(let i=0;i<9;i++){const t=i*.7+f.x*.01,L=r*(.6+.4*((i*37)%10)/10);gr.moveTo(f.x,f.y).lineTo(f.x+Math.cos(t)*L*.5,f.y+Math.sin(t)*L*.25).lineTo(f.x+Math.cos(t+.2)*L,f.y+Math.sin(t+.2)*L*.5);}gr.lineStyle(0);
    ad.lineStyle(f.strong?4:3,COL.violet,.7*a).drawEllipse(f.x,f.y,r,r*.5).lineStyle(0);g.beginFill(0x6b5a40,.25*a).drawEllipse(f.x,f.y,r*.7,r*.3).endFill();}
   else if(f.kind==='flash'){ad.beginFill(COL.violet,.6*(1-p)).drawCircle(f.x,f.y,f.size*.22*(1+p)).endFill();ad.lineStyle(2,COL.green,.6*(1-p)).drawEllipse(f.x,f.y+8,f.size*(.3+p),f.size*(.15+p*.5)).lineStyle(0);}
   else if(f.kind==='withdraw'){for(let i=0;i<6;i++){const a=i*Math.PI/3+p;diamond(ad,f.x+Math.cos(a)*(18+16*p),f.y+10+Math.sin(a)*(9+8*p),2,3,i%2?COL.green:COL.violet,.7*(1-p));}}
   else if(f.kind==='introMound'){const kk=Math.min(1,age/.5)*(p>.82?Math.max(0,(1-p)/.18):1),quake=p>.05&&p<.5&&!(sv.get('CampaignCombatPaused').getAsBoolean())?(1-Math.abs(p-.27)/.23)*2.5:0,x=f.x+(Math.random()-.5)*quake,y=f.y+(Math.random()-.5)*quake,grow=Math.min(1,p/.5);
    k.top.lineStyle(2.5,0x0a0805,.7*kk);for(let i=0;i<10;i++){const t=i*.63,L=(60+(i*29)%50)*grow;k.top.moveTo(x,y).lineTo(x+Math.cos(t)*L*.5+(Math.random()-.5)*quake,y+Math.sin(t)*L*.25).lineTo(x+Math.cos(t+.15)*L,y+Math.sin(t+.15)*L*.5);}k.top.lineStyle(0);
    k.top.beginFill(COL.deep,.5*kk).drawEllipse(x,y,80*kk,32*kk).endFill();rune(k.top,x,y,84*kk,k.now*.9,.75*kk,false);
    for(let i=0;i<7;i++){const a=i*.9+.3,L=(26+((i*13)%20))*grow,fr=Math.min(3,Math.floor(grow*4)),sx=x+Math.cos(a)*(30+20*(i%3)),sy=y+Math.sin(a)*(14+8*(i%3));if(L>2)k.sprite(k.rootTexture('Spike',fr),sx,sy,.22*(i%2?-1:1),.22,kk,0xffffff,.66).zIndex=29400;}}
   return true;});
  // intro: darken and shake the field, then let the light return; title card on the campaign UI layer
  const I=k.intro;
  if(I){const p=(k.now-I.start)/C.Intro.Duration,R=scene.__campaignRun;
   if(p>=1){k.intro=null;if(k.title){k.title.destroy({children:true});k.title=null;}}
   else{const dark=C.Intro.Darken*Math.min(1,p/.14)*(p>.62?Math.max(0,1-(p-.62)/.3):1);k.shade.beginFill(0x030502,dark).drawRect(-20000,-20000,40000,40000).endFill();
    if(R&&!k.title){const t=k.title=new PIXI.Container();R.root.addChild(t);t.name_=R.text(C.Intro.Title,52,0xf0e6ff,true,t);t.sub=R.text(C.Intro.Subtitle,20,0xb689ff,true,t);t.chap=R.text(C.Intro.Chapter,13,0xc8d4b8,false,t);t.line=new PIXI.Graphics();t.addChild(t.line);
     for(const x of [t.name_,t.sub,t.chap]){x.style.letterSpacing=x===t.name_?14:4;x.style.dropShadow=true;x.style.dropShadowColor=0x000000;x.style.dropShadowBlur=6;x.style.dropShadowDistance=0;}}
    if(k.title&&R){const {W,H,s}=R.screen(),t=k.title,a=Math.min(1,Math.max(0,(p-.36)/.14))*(p>.84?Math.max(0,1-(p-.84)/.14):1);t.alpha=a;t.visible=a>0;
     t.name_.style.fontSize=Math.max(30,52*s);t.sub.style.fontSize=Math.max(13,20*s);t.chap.style.fontSize=Math.max(10,13*s);const y=H*.3;
     t.name_.position.set(W/2,y);t.sub.position.set(W/2,y+44*s);t.chap.position.set(W/2,y+74*s);t.line.clear().lineStyle(1,0xb689ff,.8).moveTo(W/2-150*s*Math.min(1,(p-.36)*4),y+59*s).lineTo(W/2+150*s*Math.min(1,(p-.36)*4),y+59*s);}}}
  k.parts=k.parts.filter(o=>{o.age+=fdt;if(o.age>=o.life)return false;const p=o.age/o.life;
   if(o.seek){o.x+=(o.tx-o.x)*Math.min(1,fdt*7);o.y+=(o.ty-o.y)*Math.min(1,fdt*7);}else{o.x+=o.vx*fdt;o.y+=o.vy*fdt;o.vx*=.93;o.vy*=.95;}
   ad.beginFill(o.color,.9*(1-p)).drawCircle(o.x,o.y,o.size*(1-p*.4)).endFill();return true;});
 };
 k.dispose=()=>{for(const s of [...k.stuns.values()])k.drop(s,false);for(const n of ['ground','sprites','g','add','badges','shade','top'])if(k[n]&&!k[n].destroyed)k[n].destroy({children:true});if(k.title&&!k.title.destroyed)k.title.destroy({children:true});};
 if(!gdjs.__celestialKingUnload){gdjs.__celestialKingUnload=true;gdjs.callbacksRuntimeSceneUnloading.push(s=>s.__king?.dispose());}
}
if(k&&!(sv.has('PauseActive')&&sv.get('PauseActive').getAsBoolean())&&!sv.get('CampaignCombatPaused').getAsBoolean()){k.now+=gdjs.evtTools.runtimeScene.getElapsedTimeInSeconds(scene);k.update();}
