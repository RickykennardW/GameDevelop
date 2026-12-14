// ACE, THE FROST EXECUTIONER: Chapter 4 boss, a tower debuffer (user, 2026-12-10). Data: scene variable AceConfig
// (tools/build-ace.py from tools/ace-config.json); HP / armour / speed / reward come from the Chapter 4 Boss block of
// tools/campaign-config.json. Like Jack, Queen and King he is a native Enemy claimed through the Void Golem owner.
// Two separate abilities, never cast together (MinimumGap seconds between the end of one cast and the start of the next):
//  HAILSTORM (Frostfall): he stops, draws the glaive back (frost reticle on up to MaxTowers towers in Radius, slight darkening,
//   charging sound), then a localized hailstorm falls on them: each is SLOWED for Duration s. A slowed tower still aims and
//   fires; its attack clock runs at (1 - SlowPercent), so shots come less often and damage per shot is unchanged
//   (a.rate(tower) is read where each tower ticks its cooldown: star-cannon, nebula-bloom, solar-prism beam ticks,
//   fusion-evolution-combat). Recasts refresh the duration, never stack the reduction.
//  ICE RAIN (Absolute Zero): he lifts the glaive to the sky (large warnings on up to MaxTowers towers, never every tower on the
//   map), then large shards fall and encase them in ice: FROZEN for FreezeDuration s. A frozen tower finds no target, so it
//   cannot aim, fire or hold a beam (a.frozen(tower), read beside King's stun gate). Five valid clicks / taps on a frozen tower
//   (tools/world-selection-runtime.js calls a.tap on the press edge of a click that reaches a tower, after its UI, placement and
//   Fusion guards) crack and shatter the ice early; otherwise it thaws on its own. While frozen the Hailstorm slow is hidden;
//   its own timer keeps running, so any remaining slow resumes after the thaw. Recasts never extend a freeze past
//   MaxFreezeDuration from now.
// Towers stay selectable, upgradable and sellable; stats are never written. Selling or fusing a tower drops its statuses
// (destroy callbacks). Empowered below 50% HP: brighter ice, bigger effects, cold glaive sweeps, shorter cooldowns.
// Boss intro: frost spreads and snow falls, the field darkens, an ice spire rises, Ace emerges from it as it shatters, his
// armour lights, he raises the glaive, a cold shockwave, title card.
const scene=runtimeScene,sv=scene.getVariables();
let a=scene.__ace;
if(!a&&sv.has('AceConfig')){
 const C=sv.get('AceConfig').toJSObject(),H=C.Hailstorm,Rn=C.IceRain,IM=scene.getGame().getImageManager();
 const hex=s=>parseInt(String(s).replace('#',''),16),COL={ice:hex(C.Colors.Ice),cyan:hex(C.Colors.Cyan),pale:hex(C.Colors.Pale),navy:hex(C.Colors.Navy),violet:hex(C.Colors.Violet)};
 a=scene.__ace={config:C,now:0,frame:0,actors:new Map(),textures:new Map(),slows:new Map(),freezes:new Map(),storms:[],fx:[],parts:[],intro:null,lastHail:new Set(),lastRain:new Set(),
  stats:{hailCasts:0,rainCasts:0,slowed:0,slowRefreshed:0,slowExpired:0,frozen:0,freezeRefreshed:0,thawed:0,broken:0,taps:0,ignoredTaps:0,sold:0,emptyHail:0,emptyRain:0,empowered:0,intros:0,sweeps:0,sounds:{},lastHail:[],lastRain:[],maxFreeze:0,maxSlow:0}};
 const alive=e=>scene.getObjects('Enemy').includes(e)&&!e.getBehavior('Health').IsDead()&&!e.getVariables().get('PathFinished').getAsBoolean();
 const play=key=>{a.stats.sounds[key]=(a.stats.sounds[key]||0)+1;scene.__audio?.play(key);};
 const center=t=>scene.__freePlacement?.center?scene.__freePlacement.center(t):[t.getCenterXInScene(),t.getCenterYInScene()];
 a.has=e=>e.getVariables().get('EnemyType').getAsString()===C.Type;
 a.towers=()=>scene.__freePlacement?.towers?scene.__freePlacement.towers():[];
 a.towerAlive=t=>!!t&&scene.getObjects(t.getName()).includes(t)&&!t.isHidden();
 // ---------------------------------------------------------------- tower statuses (read by every tower loop)
 const live=(m,t)=>{if(!t)return null;const r=m.get(t.getUniqueId());return r&&r.tower===t&&!r.gone&&a.now<r.until?r:null;};
 a.frozen=t=>!!live(a.freezes,t);
 a.slowed=t=>!!live(a.slows,t)&&!a.frozen(t);
 a.rate=t=>a.slowed(t)?Math.max(.05,1-H.SlowPercent):1;   // attack clock multiplier (never 0, never negative)
 a.ticks=(t,n)=>{const r=a.rate(t);if(r>=1){t.__aceTickAcc=0;return n;}t.__aceTickAcc=(t.__aceTickAcc||0)+n*r;const m=Math.floor(t.__aceTickAcc+1e-9);t.__aceTickAcc-=m;return m;};   // beam towers: fewer damage ticks, same damage per tick
 a.freezeLeft=t=>{const r=live(a.freezes,t);return r?r.until-a.now:0;};
 a.slowLeft=t=>{const r=live(a.slows,t);return r?r.until-a.now:0;};
 a.clicks=t=>{const r=live(a.freezes,t);return r?r.clicks:0;};
 const attachCleanup=(m,r)=>{r.cleanup=()=>{a.stats.sold++;a.drop(m,r,null);};r.tower.registerDestroyCallback(r.cleanup);};
 a.drop=(m,r,why)=>{
  if(r.gone)return;r.gone=true;try{r.tower.unregisterDestroyCallback(r.cleanup);}catch(e){}if(m.get(r.id)===r)m.delete(r.id);
  const [x,y]=r.pos||[0,0];
  if(why==='slow'){a.stats.slowExpired++;a.fx.push({kind:'slowEnd',x,y,start:a.now,life:.6});}
  else if(why==='thaw'){a.stats.thawed++;a.fx.push({kind:'thaw',x,y,start:a.now,life:.9,stage:r.stage||0});for(let n=0;n<12;n++)a.mist(x,y+10);play('AceThaw');}
  else if(why==='break'){a.stats.broken++;a.fx.push({kind:'shatter',x,y,start:a.now,life:.7});a.shards(x,y,18);play('AceShatter');}
 };
 a.slow=t=>{
  const id=t.getUniqueId();let r=a.slows.get(id);
  if(r&&r.tower===t&&!r.gone){r.until=a.now+H.Duration;r.pulse=1;a.stats.slowRefreshed++;return r;}   // refreshed, never stacked
  r={id,tower:t,start:a.now,until:a.now+H.Duration,pulse:1,gone:false,pos:center(t)};a.slows.set(id,r);attachCleanup(a.slows,r);a.stats.slowed++;play('AceSlow');return r;
 };
 a.freeze=t=>{
  if(scene.__king?.stunned(t)){a.stats.skippedStunned=(a.stats.skippedStunned||0)+1;return null;}   // never two hard disables on one tower
  const id=t.getUniqueId();let r=a.freezes.get(id);const want=a.now+Math.min(Rn.FreezeDuration,Rn.MaxFreezeDuration);
  if(r&&r.tower===t&&!r.gone){r.until=Math.min(a.now+Rn.MaxFreezeDuration,Math.max(r.until,want));r.pulse=1;a.stats.freezeRefreshed++;return r;}
  r={id,tower:t,start:a.now,until:want,clicks:0,need:Rn.ClicksToBreak,pulse:1,gone:false,lastTap:-1,crack:[],pos:center(t)};a.freezes.set(id,r);attachCleanup(a.freezes,r);a.stats.frozen++;play('AceFreeze');return r;
 };
 // one valid press on a frozen tower (mouse or touch, from tools/world-selection-runtime.js): returns true if it counted
 a.tap=t=>{
  const r=live(a.freezes,t);if(!r){return false;}
  if(r.lastTap===a.frame){a.stats.ignoredTaps++;return false;}   // one press can never count twice
  r.lastTap=a.frame;r.clicks++;a.stats.taps++;r.pulse=1;const [x,y]=center(t);
  r.crack.push({a:Math.random()*Math.PI*2,l:.5+.5*Math.random()});for(let n=0;n<6;n++)a.spark(x+(Math.random()-.5)*30,y-10+(Math.random()-.5)*24,n%2?COL.pale:COL.ice,70);
  a.fx.push({kind:'tap',x,y,start:a.now,life:.3});
  if(r.clicks>=r.need)a.drop(a.freezes,r,'break');else play('AceTap');
  return true;
 };
 // ---------------------------------------------------------------- native enemy owner
 a.ensure=e=>{
  if(e.__aceUid===e.getUniqueId())return e.__aceState;
  const id=e.getUniqueId(),v=e.getVariables(),h=e.getBehavior('Health'),cx=e.getCenterXInScene(),cy=e.getCenterYInScene(),L=C.LogicalSize;
  e.setAnimationName('AceIdle_'+(v.get('Facing').getAsString()||'Right'));e.setWidth(L);e.setHeight(L);e.setPosition(cx-L/2,cy-L/2);e.setAngle(0);e.flipX(false);e.setOpacity(0);
  const st=e.__aceState={id,phase:'walk',kind:'',phaseStart:a.now,nextHail:a.now+H.FirstDelay,nextRain:a.now+Rn.FirstDelay,dying:false,deathStart:0,hitUntil:0,lastHP:h.Health(),casting:false,castStart:0,
   mode:'Idle',modeStart:a.now,direction:v.get('Facing').getAsString()||'Right',empowered:false,introUntil:0,hold:null,lastFrame:-1,lastCastEnd:-1e9,warned:'',targets:[],attackUntil:0,readyUntil:0,nextSweep:0};
  e.__aceUid=id;a.actors.set(id,e);
  const cleanup=()=>{a.actors.delete(id);e.unregisterDestroyCallback(cleanup);};e.registerDestroyCallback(cleanup);
  v.get('EnemyState').setString('Moving');v.get('IsCasting').setBoolean(false);v.get('SkillCooldown').setNumber(H.FirstDelay);v.get('SkillCastTimer').setNumber(0);
  return st;
 };
 a.cooldown=(st,T)=>Math.max(T.MinimumCooldown,st.empowered?T.EmpoweredCooldown:T.Cooldown);
 a.hold=(e,st)=>{const v=e.getVariables();if(!st.hold)st.hold={x:e.getX(),y:e.getY(),waypoint:v.get('Waypoint').getAsNumber(),facing:v.get('Facing').getAsString()||'Right'};
  e.setPosition(st.hold.x,st.hold.y);v.get('Waypoint').setNumber(st.hold.waypoint);v.get('Facing').setString(st.hold.facing);v.get('IsMoving').setBoolean(false);};
 // strategic targets: most invested towers in reach; last cast's targets penalised; Ice Rain always leaves one tower on the map free
 a.pick=(e,T,last,cap,exclude)=>{   // exclude(tower): Joker keeps a second hard disable off a bound tower (tools/joker-runtime.js)
  const x=e.getCenterXInScene(),y=e.getCenterYInScene(),list=[];
  for(const t of a.towers()){
   if(!a.towerAlive(t)||exclude?.(t))continue;const [tx,ty]=center(t),d=Math.hypot(tx-x,ty-y);if(d>T.Radius)continue;
   const v=t.getVariables(),worth=(v.has('TotalInvestment')?v.get('TotalInvestment').getAsNumber():0)||(v.has('PurchasePrice')?v.get('PurchasePrice').getAsNumber():0)||100;
   list.push({t,score:worth*(last.has(t.getUniqueId())?T.RepeatPenalty:1)-d*.05});
  }
  return list.sort((p,q)=>q.score-p.score).slice(0,Math.max(0,Math.min(T.MaxTowers,cap))).map(o=>o.t);
 };
 a.begin=(e,st,kind)=>{
  const T=kind==='rain'?Rn:H;st.phase='prep';st.kind=kind;st.phaseStart=a.now;st.casting=true;st.castStart=a.now;st.hold=null;a.hold(e,st);
  const all=a.towers().filter(a.towerAlive).length;st.targets=kind==='rain'?a.pick(e,Rn,a.lastRain,all-1):a.pick(e,H,a.lastHail,H.MaxTowers);
  if(kind==='rain'){a.stats.rainCasts++;a.stats.lastRain=st.targets.map(t=>t.getUniqueId());play('AceRainCharge');}else{a.stats.hailCasts++;a.stats.lastHail=st.targets.map(t=>t.getUniqueId());play('AceHailCharge');}
  const v=e.getVariables();v.get('IsCasting').setBoolean(true);v.get('EnemyState').setString('Casting');v.get('SkillAppliedThisCast').setBoolean(false);play('AceSwing');return true;
 };
 a.due=st=>{
  if(a.now-st.lastCastEnd<C.MinimumGap)return '';
  if(a.now+1e-8>=st.nextRain)return 'rain';if(a.now+1e-8>=st.nextHail)return 'hail';return '';
 };
 a.beforeMove=e=>{
  const st=a.ensure(e),v=e.getVariables();
  if(v.get('PathFinished').getAsBoolean()||v.get('Waypoint').getAsNumber()>=sv.get('MonsterPathPointCount').getAsNumber()){
   st.casting=false;v.get('IsCasting').setBoolean(false);v.get('EnemyState').setString('ReachedBase');v.get('PathFinished').setBoolean(true);return false;}
  if(sv.get('GameOver').getAsBoolean()||st.dying)return false;
  if(a.now<st.introUntil||a.now<st.readyUntil){a.hold(e,st);return false;}
  if(st.phase==='walk'){
   st.hold=null;v.get('SkillCooldown').setNumber(Math.max(0,Math.min(st.nextHail,st.nextRain)-a.now));
   const kind=a.due(st);if(kind&&a.begin(e,st,kind))return false;
   v.get('EnemyState').setString('Moving');return true;
  }
  a.hold(e,st);v.get('SkillCastTimer').setNumber(a.now-st.castStart);return false;
 };
 // ---------------------------------------------------------------- casts
 a.release=(e,st)=>{
  const targets=st.targets.filter(a.towerAlive),big=st.empowered?1.25:1;e.getVariables().get('SkillAppliedThisCast').setBoolean(true);
  if(st.kind==='hail'){
   a.lastHail=new Set(targets.map(t=>t.getUniqueId()));if(!targets.length){a.stats.emptyHail++;return;}
   play('AceHailStorm');play('AceShards');
   for(const t of targets){const [x,y]=center(t);a.storms.push({kind:'hail',tower:t,towerId:t.getUniqueId(),x,y,start:a.now,life:H.StormDuration,hitAt:.35,hit:false,big,drops:[]});}
  }else{
   a.lastRain=new Set(targets.map(t=>t.getUniqueId()));if(!targets.length){a.stats.emptyRain++;return;}
   for(const t of targets){const [x,y]=center(t);a.storms.push({kind:'rain',tower:t,towerId:t.getUniqueId(),x,y,start:a.now,life:Rn.FallDuration+.5,hitAt:Rn.FallDuration*.8,hit:false,big,
    falls:[0,1,2].map(i=>({dx:(i-1)*16+(Math.random()-.5)*8,dy:(i-1)*4,at:i*.12,frame:Math.floor(Math.random()*4),flip:Math.random()<.5}))});}
  }
 };
 a.update=()=>{
  for(const e of a.actors.values()){
   const st=e.__aceState,v=e.getVariables();if(st.dying||!alive(e))continue;const age=a.now-st.phaseStart,h=e.getBehavior('Health');
   if(!st.empowered&&h.Health()/h.MaxHealth()<=C.EmpoweredThreshold){st.empowered=true;a.stats.empowered++;st.nextHail=Math.min(st.nextHail,a.now+a.cooldown(st,H));st.nextRain=Math.min(st.nextRain,a.now+a.cooldown(st,Rn));
    a.fx.push({kind:'nova',x:e.getCenterXInScene(),y:e.getCenterYInScene()+12,start:a.now,life:.9,size:150});play('AceEmpower');}
   if(st.empowered&&st.phase==='walk'&&a.now>=st.nextSweep&&a.now>=st.introUntil){st.nextSweep=a.now+5.5;st.attackUntil=a.now+C.AttackDuration;st.modeStart=a.now;a.stats.sweeps++;play('AceSwing');
    a.fx.push({kind:'sweep',ref:e,id:st.id,start:a.now,life:C.AttackDuration});}
   const T=st.kind==='rain'?Rn:H,castLen=st.kind==='rain'?Rn.FallDuration+.4:H.StormDuration;
   if(st.phase==='prep'&&age+1e-8>=T.PrepDuration){st.phase='cast';st.phaseStart=a.now;a.release(e,st);}
   else if(st.phase==='cast'&&age+1e-8>=castLen){st.phase='recover';st.phaseStart=a.now;}
   else if(st.phase==='recover'&&age+1e-8>=T.RecoverDuration){
    st.phase='walk';st.phaseStart=a.now;st.casting=false;st.hold=null;st.lastCastEnd=a.now;st.targets=[];v.get('IsCasting').setBoolean(false);v.get('EnemyState').setString('Moving');
    if(st.kind==='rain')st.nextRain=a.now+a.cooldown(st,Rn);else st.nextHail=a.now+a.cooldown(st,H);
    st.nextHail=Math.max(st.nextHail,a.now+C.MinimumGap);st.nextRain=Math.max(st.nextRain,a.now+C.MinimumGap);st.kind='';}
  }
  // storms land: hail slows, ice rain freezes; a storm whose tower was sold or whose caster died lands nothing
  for(const s of a.storms){
   if(s.hit)continue;const ok=s.tower.getUniqueId()===s.towerId&&a.towerAlive(s.tower);if(!ok){s.hit=true;s.void=true;continue;}
   if(a.now-s.start>=s.hitAt){s.hit=true;const r=s.kind==='hail'?a.slow(s.tower):a.freeze(s.tower);if(!r){s.void=true;continue;}r.pos=[s.x,s.y];r.big=s.big;
    if(s.kind==='rain'){play('AceRainImpact');a.fx.push({kind:'impact',x:s.x,y:s.y,start:a.now,life:.5,big:s.big});a.shards(s.x,s.y,8);}}
  }
  a.storms=a.storms.filter(s=>a.now-s.start<s.life);
  for(const r of [...a.freezes.values()]){if(r.tower.getUniqueId()!==r.id||!a.towerAlive(r.tower)){a.drop(a.freezes,r,null);continue;}a.stats.maxFreeze=Math.max(a.stats.maxFreeze,r.until-a.now);if(a.now>=r.until)a.drop(a.freezes,r,'thaw');}
  for(const r of [...a.slows.values()]){if(r.tower.getUniqueId()!==r.id||!a.towerAlive(r.tower)){a.drop(a.slows,r,null);continue;}a.stats.maxSlow=Math.max(a.stats.maxSlow,r.until-a.now);if(a.now>=r.until)a.drop(a.slows,r,'slow');}
 };
 a.setAnimation=(e,requested)=>{
  const st=a.ensure(e),v=e.getVariables(),dir=st.hold?.facing||v.get('Facing').getAsString()||'Right',R=st.kind==='rain';
  const mode=st.dying?'Death':st.phase==='prep'?(R?'RainPrep':'HailPrep'):st.phase==='cast'?(R?'RainCast':'HailCast'):st.phase==='recover'?'Recover':a.now<st.readyUntil?'Ready':a.now<st.attackUntil?'Attack':a.now<st.hitUntil?'Hit':(requested||'').includes('Move')?'Move':'Idle',name='Ace'+mode+'_'+dir;
  if(e.getAnimationName()!==name){const cx=e.getCenterXInScene(),cy=e.getCenterYInScene(),L=C.LogicalSize;e.setAnimationName(name);e.setWidth(L);e.setHeight(L);e.setPosition(cx-L/2,cy-L/2);e.setAnimationFrame(0);e.setAnimationElapsedTime(0);e.playAnimation();}
  if(st.mode!==mode){st.mode=mode;st.modeStart=a.now;}st.direction=dir;
 };
 a.beginDeath=e=>{
  const st=a.ensure(e);if(st.dying)return;st.dying=true;st.deathStart=a.now;st.casting=false;st.hitUntil=0;
  const v=e.getVariables();v.get('IsCasting').setBoolean(false);v.get('EnemyState').setString('Dying');v.get('IsMoving').setBoolean(false);a.setAnimation(e,'Death');
  a.shards(e.getCenterXInScene(),e.getCenterYInScene(),24);a.fx.push({kind:'nova',x:e.getCenterXInScene(),y:e.getCenterYInScene()+10,start:a.now,life:.8,size:130});play('AceDeath');
 };
 a.postCombat=()=>{};
 // ---------------------------------------------------------------- boss integration (tools/campaign-game-runtime.js)
 a.bossSpawned=(e,boss)=>{const st=a.ensure(e);st.lastHP=boss.HP;st.nextHail=a.now+H.FirstDelay+C.Intro.Duration;st.nextRain=a.now+Rn.FirstDelay+C.Intro.Duration;a.startIntro(e);};
 a.startIntro=e=>{const st=a.ensure(e);st.introUntil=a.now+C.Intro.Duration;a.intro={id:st.id,e,start:a.now,x:e.getCenterXInScene(),y:e.getCenterYInScene(),burst:false,raised:false,wave:false};a.stats.intros++;play('AceAppear');};
 a.count=m=>{let n=0;for(const r of m.values())if(!r.gone&&a.now<r.until)n++;return n;};
 a.hint=e=>{const st=e.__aceState;if(!st)return '';if(a.now<st.introUntil)return 'THE EXECUTIONER AWAKENS';
  if(st.phase==='prep'||st.phase==='cast')return st.kind==='rain'?'ICE RAIN - CASTING':'HAILSTORM - CASTING';
  const f=a.count(a.freezes);if(f)return f+' FROZEN - CLICK TO BREAK ICE';const s=a.count(a.slows);if(s)return s+' TOWERS SLOWED';
  const hl=Math.max(0,Math.ceil(st.nextHail-a.now)),rl=Math.max(0,Math.ceil(st.nextRain-a.now));
  return rl<=hl?'ICE RAIN IN '+rl+' S':'HAILSTORM IN '+hl+' S';};
 a.portraitTexture=()=>IM.getPIXITexture(C.Portrait);
 // ---------------------------------------------------------------- drawing
 a.texture=(dir,mode,frame)=>{
  const view=C.Views[dir],key=dir+':'+mode+':'+frame;if(a.textures.has(key))return a.textures.get(key);
  const row=C.Modes.indexOf(mode),base=IM.getPIXITexture(view.Image);if(!base.valid)return base;
  const t=new PIXI.Texture(base.baseTexture,new PIXI.Rectangle(frame*view.CellWidth,row*view.CellHeight,view.CellWidth,view.CellHeight));a.textures.set(key,t);return t;
 };
 // ice strips and status badges are not object animations: they load on first use (checked first, so nothing logs while loading)
 a.image=img=>{const r=IM._getImageResource?.(img);if(!r)return null;const t=IM._loadedTextures.get(r);if(t)return t.valid&&!t.destroyed&&t.baseTexture?.valid?t:null;const n=IM.getOrLoadPIXITexture(img);return n&&n!==IM._invalidTexture&&n.valid&&n.baseTexture?.valid?n:null;};
 a.iceTexture=(kind,frame)=>{
  const key='ice:'+kind+':'+frame;if(a.textures.has(key))return a.textures.get(key);const base=a.image(C.Ice[kind]);if(!base)return PIXI.Texture.EMPTY;
  const S=C.Ice.FrameSize,t=new PIXI.Texture(base.baseTexture,new PIXI.Rectangle(frame*S,0,S,S));a.textures.set(key,t);return t;
 };
 a.rig=e=>{
  let rig=e.__aceRig;const id=e.getUniqueId();
  if(!rig||rig.id!==id||rig.container.destroyed){
   if(rig&&!rig.container.destroyed)rig.container.destroy({children:true,texture:false,baseTexture:false});
   const container=new PIXI.Container(),shadow=new PIXI.Graphics(),body=new PIXI.Sprite();container.addChild(shadow,body);rig=e.__aceRig={id,container,body,shadow};
   const cleanup=()=>{if(!container.destroyed)container.destroy({children:true,texture:false,baseTexture:false});e.unregisterDestroyCallback(cleanup);};e.registerDestroyCallback(cleanup);
  }
  const layer=scene.getLayer(e.getLayer()).getRenderer().getRendererObject();if(rig.container.parent!==layer){layer.sortableChildren=true;layer.addChild(rig.container);}
  rig.container.zIndex=e.getZOrder()+.25;rig.container.position.set(e.getCenterXInScene(),e.getCenterYInScene());rig.container.scale.set(scene.__worldStyle?.enemyVisualMultiplier||1);rig.container.visible=!e.isHidden();return rig;
 };
 a.spark=(x,y,color,speed)=>{const q=Math.random()*Math.PI*2,sp=speed*(.35+Math.random()*.65);a.parts.push({x,y,vx:Math.cos(q)*sp,vy:Math.sin(q)*sp*.6-speed*.25,age:0,life:.4+Math.random()*.5,size:1+Math.random()*1.8,color});};
 a.mist=(x,y)=>a.parts.push({x:x+(Math.random()-.5)*40,y:y+(Math.random()-.5)*14,vx:(Math.random()-.5)*14,vy:-6-Math.random()*8,age:0,life:.9+Math.random()*.5,size:5+Math.random()*5,color:COL.pale,mist:true});
 a.shards=(x,y,n)=>{for(let i=0;i<n;i++){const q=Math.random()*Math.PI*2,sp=60+Math.random()*90;a.parts.push({x,y:y-8,vx:Math.cos(q)*sp,vy:Math.sin(q)*sp*.55-50,age:0,life:.55+Math.random()*.3,size:2+Math.random()*2.5,color:i%3?COL.pale:COL.ice,shard:true,rot:q,g:220});}};
 a.gfx=()=>{a.image(C.Ice.Shard);a.image(C.Ice.Shell);a.image(C.SlowIcon);a.image(C.FreezeIcon);
  if(a.g&&!a.g.destroyed)return;const root=scene.getLayer('').getRenderer().getRendererObject();root.sortableChildren=true;
  a.ground=new PIXI.Graphics();a.ground.zIndex=6;a.sprites=new PIXI.Container();a.sprites.sortableChildren=true;a.sprites.zIndex=28400;a.g=new PIXI.Graphics();a.g.zIndex=28500;a.add=new PIXI.Graphics();a.add.blendMode=PIXI.BLEND_MODES.ADD;a.add.zIndex=28501;
  a.badges=new PIXI.Container();a.badges.zIndex=28600;a.shade=new PIXI.Graphics();a.shade.zIndex=29000;a.top=new PIXI.Graphics();a.top.zIndex=29600;a.topAdd=new PIXI.Graphics();a.topAdd.blendMode=PIXI.BLEND_MODES.ADD;a.topAdd.zIndex=29601;
  root.addChild(a.ground,a.sprites,a.g,a.add,a.badges,a.shade,a.top,a.topAdd);a.pool=[];a.badgePool=[];
 };
 const dashedEllipse=(g,x,y,rx,ry,color,alpha,width,spin)=>{g.lineStyle(width,color,alpha);const n=44;for(let i=0;i<n;i+=2){const a0=spin+i/n*Math.PI*2,a1=spin+(i+1)/n*Math.PI*2;g.moveTo(x+Math.cos(a0)*rx,y+Math.sin(a0)*ry).lineTo(x+Math.cos(a1)*rx,y+Math.sin(a1)*ry);}g.lineStyle(0);};
 const flake=(g,x,y,r,spin,color,alpha,w=1.4)=>{g.lineStyle(w,color,alpha);for(let i=0;i<6;i++){const q=spin+i*Math.PI/3,c=Math.cos(q),s=Math.sin(q);g.moveTo(x,y).lineTo(x+c*r,y+s*r*.55);
  for(const side of [-1,1]){const b=q+side*.7,mx=x+c*r*.6,my=y+s*r*.33;g.moveTo(mx,my).lineTo(mx+Math.cos(b)*r*.28,my+Math.sin(b)*r*.15);}}g.lineStyle(0);};
 const sigil=(g,x,y,r,spin,al,strong)=>{ // frost sigil: double ring, six-armed crystal, four spade marks
  g.lineStyle(2,COL.cyan,.85*al).drawEllipse(x,y,r,r*.5).lineStyle(1.2,COL.pale,.6*al).drawEllipse(x,y,r*.74,r*.37).lineStyle(0);flake(g,x,y,r*.66,spin,strong?COL.pale:COL.ice,.6*al);
  for(let i=0;i<4;i++){const q=-spin*1.3+i*Math.PI/2,cx=x+Math.cos(q)*r*.87,cy=y+Math.sin(q)*r*.435;g.beginFill(COL.pale,.75*al).drawPolygon([cx,cy-4,cx+3,cy,cx,cy+3,cx-3,cy]).endFill();}
  g.beginFill(COL.navy,.22*al).drawEllipse(x,y,r*.7,r*.35).endFill();
 };
 a.sprite=(tex,x,y,sx,sy,alpha,anchorY,z,rot=0)=>{let s=a.pool[a.poolUsed++];if(!s){s=new PIXI.Sprite();a.pool.push(s);a.sprites.addChild(s);}s.visible=true;s.texture=tex;s.anchor.set(.5,anchorY);s.position.set(x,y);s.scale.set(sx,sy);s.alpha=alpha;s.rotation=rot;s.zIndex=z??y;return s;};
 a.badge=(x,y,icon,left,total,pulse,label,pips,clicks)=>{
  let b=a.badgePool[a.badgeUsed++];
  if(!b){const style={fontFamily:'Arial',fontSize:11,fontWeight:'bold',fill:0xe8f6ff,stroke:0x050b18,strokeThickness:3};b={c:new PIXI.Container(),icon:new PIXI.Sprite(),ring:new PIXI.Graphics(),text:new PIXI.Text('',style),label:new PIXI.Text('',{...style,fontSize:10}),pips:new PIXI.Graphics()};
   b.icon.anchor.set(.5);b.text.anchor.set(.5,1);b.label.anchor.set(.5,0);b.text.resolution=b.label.resolution=3;b.c.addChild(b.ring,b.icon,b.text,b.label,b.pips);a.badges.addChild(b.c);a.badgePool.push(b);}
  const z=Math.max(.3,scene.getLayer('').getCameraZoom()),u=1/z;b.c.visible=true;b.c.position.set(x,y);b.c.scale.set(u*(1+.2*pulse));
  b.icon.texture=a.image(icon)||PIXI.Texture.EMPTY;b.icon.width=b.icon.height=20;const f=Math.max(0,Math.min(1,left/total));
  b.ring.clear().lineStyle(2.5,0x050b18,.85).drawCircle(0,0,13).lineStyle(2,COL.ice,.95).arc(0,0,13,-Math.PI/2,-Math.PI/2+f*Math.PI*2).lineStyle(0);
  b.text.text=left.toFixed(1)+' s';b.text.position.set(0,-14);
  b.label.visible=!!label;b.label.text=label||'';b.label.position.set(0,15);b.pips.clear();
  if(pips){for(let i=0;i<pips;i++){const px=(i-(pips-1)/2)*8;b.pips.lineStyle(1.2,0x050b18,.9).beginFill(i<clicks?COL.pale:0x1c3456,1).drawPolygon([px,29,px+3,32,px,35,px-3,32]).endFill();}}
  return b;
 };
 a.render=()=>{
  a.gfx();a.frame++;const dt=Math.min(.05,gdjs.evtTools.runtimeScene.getElapsedTimeInSeconds(scene)),paused=sv.get('CampaignCombatPaused').getAsBoolean()||(sv.has('PauseActive')&&sv.get('PauseActive').getAsBoolean()),fdt=paused?0:dt;
  const g=a.g,ad=a.add,gr=a.ground;g.clear();ad.clear();gr.clear();a.shade.clear();a.top.clear();a.topAdd.clear();a.poolUsed=0;a.badgeUsed=0;
  // storms: hail = many small shards, mist and wind over each target; ice rain = three large shards crashing down
  for(const s of a.storms){
   const age=a.now-s.start,p=age/s.life,fade=p>.75?(1-p)/.25:Math.min(1,age/.2);if(s.void)continue;
   if(s.kind==='hail'){
    gr.beginFill(COL.pale,.16*fade).drawEllipse(s.x,s.y+10,52*s.big,22*s.big).endFill();ad.beginFill(COL.ice,.07*fade).drawEllipse(s.x,s.y-30,46*s.big,60*s.big).endFill();
    if(!paused)for(let n=0;n<(s.big>1?3:2);n++)s.drops.push({x:s.x+(Math.random()-.5)*90*s.big,y:s.y-130-Math.random()*40,vy:420+Math.random()*120,vx:-60,fr:Math.floor(Math.random()*4),ground:s.y+(Math.random()-.5)*30});
    s.drops=s.drops.filter(d=>{d.y+=d.vy*fdt;d.x+=d.vx*fdt;if(d.y>=d.ground){if(Math.random()<.5)a.spark(d.x,d.ground,COL.pale,30);return false;}a.sprite(a.iceTexture('Shard',d.fr),d.x,d.y,.09,.09,.95*fade,.43,28450,.14);return true;});
    g.lineStyle(1,COL.pale,.25*fade);for(let n=0;n<4;n++){const wy=s.y-70+n*22+Math.sin(a.now*3+n)*6,wx=s.x-60+((a.now*140+n*40)%120);g.moveTo(wx,wy).lineTo(wx+26,wy-4);}g.lineStyle(0);
    if(!paused&&Math.random()<.4)a.mist(s.x,s.y+8);
   }else{
    const fall=Rn.FallDuration*.8;
    for(const f of s.falls){const t=(age-f.at)/(fall-f.at);if(t<0||t>1.02)continue;const y=s.y+f.dy-260*(1-t)*(1-t);a.sprite(a.iceTexture('Shard',f.frame),s.x+f.dx,y,.3*s.big*(f.flip?-1:1),.3*s.big,1,.43,28455);
     ad.beginFill(COL.ice,.1+.25*t).drawEllipse(s.x+f.dx,s.y+12,18*t*s.big,8*t*s.big).endFill();}
   }
  }
  // ice rain warning (prep) and hail reticles are drawn per actor below; frozen towers: shell, cracks, frost, badge with break progress
  for(const r of a.freezes.values()){
   if(r.gone||!a.towerAlive(r.tower))continue;const [x,y]=center(r.tower);r.pos=[x,y];r.pulse=Math.max(0,r.pulse-fdt*4);const grow=Math.min(1,(a.now-r.start)/.25),big=r.big||1;
   r.stage=Math.min(3,Math.floor(r.clicks*4/r.need));const shake=r.pulse*3*(Math.random()-.5);
   gr.beginFill(COL.pale,.22).drawEllipse(x,y+12,46*big,20*big).endFill();
   a.sprite(a.iceTexture('Shell',r.stage),x+shake,y+16,.5*big*grow,.5*big*grow,.92,.55,28420+y*.001);
   g.lineStyle(1.4,0x0a1a30,.75);for(const c of r.crack){const cx=x+Math.cos(c.a)*10,cy=y-8+Math.sin(c.a)*12;g.moveTo(cx,cy).lineTo(cx+Math.cos(c.a+.5)*14*c.l,cy+Math.sin(c.a+.5)*10*c.l).lineTo(cx+Math.cos(c.a-.3)*24*c.l,cy+Math.sin(c.a-.3)*18*c.l);}g.lineStyle(0);
   ad.beginFill(COL.ice,.08+.06*Math.sin(a.now*4+r.id)).drawEllipse(x,y-6,34*big,30*big).endFill();
   a.badge(x,y-52,C.FreezeIcon,r.until-a.now,Rn.FreezeDuration,r.pulse,'BREAK ICE: '+r.clicks+'/'+r.need,r.need,r.clicks);
   if(!paused&&Math.random()<.15)a.mist(x,y+8);
  }
  for(const r of a.slows.values()){
   if(r.gone||!a.towerAlive(r.tower))continue;const [x,y]=center(r.tower);r.pos=[x,y];r.pulse=Math.max(0,r.pulse-fdt*3);if(a.frozen(r.tower))continue;   // the freeze overrides the slow display
   const q=.5+.5*Math.sin(a.now*3+r.id);gr.lineStyle(1.6,COL.ice,.45+.2*q).drawEllipse(x,y+10,36,15).lineStyle(0);dashedEllipse(gr,x,y+10,42,18,COL.pale,.3,1,-a.now*.8);
   a.badge(x,y-48,C.SlowIcon,r.until-a.now,H.Duration,r.pulse,'',0,0);
   if(!paused&&Math.random()<.3)a.parts.push({x:x+(Math.random()-.5)*50,y:y-50-Math.random()*20,vx:-8,vy:22+Math.random()*10,age:0,life:1.2,size:1+Math.random(),color:COL.pale});
  }
  for(let i=a.poolUsed;i<a.pool.length;i++)a.pool[i].visible=false;for(let i=a.badgeUsed;i<a.badgePool.length;i++)a.badgePool[i].c.visible=false;
  for(const e of a.actors.values()){
   const st=e.__aceState,h=e.getBehavior('Health'),hp=h.Health();
   if(hp<st.lastHP&&hp>0){st.hitUntil=a.now+C.HitDuration;play('AceHit');}st.lastHP=hp;
   if(st.dying&&a.now-st.deathStart+1e-8>=C.DeathDuration){e.deleteFromScene();continue;}
   if(!st.dying)a.setAnimation(e,e.getVariables().get('IsMoving').getAsBoolean()?'Move':'Idle');
   const mode=st.mode,T=st.kind==='rain'?Rn:H,period={Idle:C.IdleDuration,Move:C.MoveDuration,Attack:C.AttackDuration,Ready:.8,Hit:C.HitDuration,Death:C.DeathDuration,HailPrep:H.PrepDuration,RainPrep:Rn.PrepDuration,HailCast:.8,RainCast:.8,Recover:T.RecoverDuration}[mode];
   const age=mode==='Death'?a.now-st.deathStart:['HailPrep','RainPrep','Recover'].includes(mode)?a.now-st.phaseStart:a.now-st.modeStart;
   const frame=Math.min(C.Views.Down.Columns-1,Math.floor((['Idle','Move','HailCast','RainCast'].includes(mode)?age%period:Math.max(0,age))/period*C.Views.Down.Columns));e.setAnimationFrame(frame);e.setOpacity(0);
   if(mode==='Move'&&frame!==st.lastFrame&&frame%2===0)play('AceStep');st.lastFrame=frame;
   const rig=a.rig(e),view=C.Views[st.direction]||C.Views.Right,cx=e.getCenterXInScene(),cy=e.getCenterYInScene();
   rig.body.texture=a.texture(st.direction,mode,frame);rig.body.anchor.set(view.Anchor[0],view.Anchor[1]);rig.body.scale.set(C.PixelScale/(scene.__worldStyle?.enemyVisualMultiplier||1));
   rig.shadow.clear().beginFill(0x000000,.32).drawEllipse(0,14,30,11).endFill();
   let tint=a.now<st.hitUntil?0xd8f0ff:0xffffff,alpha=st.dying?Math.max(0,1-Math.max(0,a.now-st.deathStart-C.DeathDuration*.55)/(C.DeathDuration*.45)):1,rise=0;
   if(a.intro&&a.intro.id===st.id){const p=(a.now-a.intro.start)/C.Intro.Duration;if(p<1){rig.container.zIndex=29500;const em=p<.5?0:Math.min(1,(p-.5)/.12),lit=Math.max(0,Math.min(1,(p-.58)/.18));
    alpha*=em;rise=(1-em)*20;const v=Math.round(255*(.25+.75*lit));tint=(Math.round(v*.85)<<16)|(Math.round(v*.95)<<8)|v;
    if(lit>0&&lit<1){ad.beginFill(COL.ice,.6*(1-Math.abs(lit-.5)*2)).drawCircle(cx,cy-71,6+10*lit).endFill();ad.beginFill(COL.cyan,.5*(1-Math.abs(lit-.5)*2)).drawCircle(cx,cy-122,5+9*lit).endFill();}
    if(p>.72&&!a.intro.raised){a.intro.raised=true;st.readyUntil=a.now+C.Intro.Duration*.2;st.modeStart=a.now;play('AceSwing');}}}   // armour lights, he raises the glaive
   rig.body.tint=tint;rig.body.alpha=alpha;rig.body.position.set(0,14+rise);rig.shadow.alpha=alpha;
   if(st.dying)continue;
   if(st.empowered){const p=.5+.5*Math.sin(a.now*2.4);gr.beginFill(COL.pale,.1+.05*p).drawEllipse(cx,cy+14,50+6*p,19+2*p).endFill();ad.lineStyle(1.6,COL.cyan,.35+.25*p).drawEllipse(cx,cy+14,54+6*p,21+2*p).lineStyle(0);
    ad.beginFill(COL.ice,.15+.15*p).drawCircle(cx,cy-71,5+3*p).endFill();
    if(!paused&&Math.random()<.5)a.parts.push({x:cx+(Math.random()-.5)*60,y:cy-80-Math.random()*40,vx:(Math.random()-.5)*10,vy:18+Math.random()*12,age:0,life:1.1,size:1+Math.random(),color:COL.pale});}
   // cooldown ring at his feet (the next ability); the last seconds show his reach
   if(st.phase==='walk'&&a.now>=st.introUntil){
    const rain=st.nextRain<=st.nextHail,next=rain?st.nextRain:st.nextHail,total=Math.max(.01,next-Math.max(st.lastCastEnd,st.introUntil)),left=Math.max(0,next-a.now),f=1-Math.min(1,left/total),warn=left<=3,col=rain?COL.cyan:COL.ice;
    gr.lineStyle(2,0x050b18,.7).drawEllipse(cx,cy+14,36,14).lineStyle(2.5,col,warn?.6+.4*Math.sin(a.now*12):.7);
    const steps=Math.max(2,Math.round(48*f));for(let i=0;i<=steps;i++){const t=-Math.PI/2+f*Math.PI*2*i/steps,x=cx+Math.cos(t)*36,y=cy+14+Math.sin(t)*14;i?gr.lineTo(x,y):gr.moveTo(x,y);}gr.lineStyle(0);
    if(warn){dashedEllipse(gr,cx,cy+8,(rain?Rn:H).Radius,(rain?Rn:H).Radius*.5,col,.28+.2*Math.sin(a.now*8),1.5,a.now*.3);const key=rain?'rain':'hail';if(st.warned!==key){st.warned=key;}}
   }
   // prep: reach ring, a frost reticle on each chosen tower (Hailstorm: snowflake; Ice Rain: big pulsing warning and a gathering cloud)
   if(st.phase==='prep'){const R=st.kind==='rain',T2=R?Rn:H,p=(a.now-st.phaseStart)/T2.PrepDuration,big=st.empowered?1.25:1;dashedEllipse(gr,cx,cy+8,T2.Radius,T2.Radius*.5,R?COL.cyan:COL.ice,.45+.3*p,2,a.now*.7);
    a.shade.beginFill(0x020814,(R?.22:.1)*Math.min(1,p*2)).drawRect(-20000,-20000,40000,40000).endFill();
    for(const t of st.targets){if(!a.towerAlive(t))continue;const [tx,ty]=center(t),q=.5+.5*Math.sin(a.now*(R?16:10));
     if(R){const r=(48-14*p)*big;a.topAdd.lineStyle(3,COL.cyan,.6+.35*q).drawEllipse(tx,ty+10,r,r*.5).lineStyle(0);flake(a.topAdd,tx,ty+10,r*.8,a.now*1.5,COL.pale,.7+.3*q,2);
      a.top.beginFill(COL.navy,.35*p).drawEllipse(tx,ty-150,60*big,18*big).endFill();a.topAdd.beginFill(COL.ice,.25*p).drawEllipse(tx,ty-150,44*big*p,12*big).endFill();
      a.topAdd.lineStyle(1.5,COL.pale,.3+.4*p);for(let i=0;i<5;i++){const lx=tx+(i-2)*14;a.topAdd.moveTo(lx,ty-140).lineTo(lx,ty-140+120*p);}a.topAdd.lineStyle(0);}
     else{const r=34*big;ad.lineStyle(2,COL.ice,.55+.35*q).drawEllipse(tx,ty+10,r,r*.5).lineStyle(0);flake(ad,tx,ty+10,r*.7,a.now,COL.pale,.65);}
     g.lineStyle(1.2,R?COL.cyan:COL.ice,.2+.25*p).moveTo(cx,cy+12).lineTo(tx,ty+10).lineStyle(0);}
    sigil(gr,cx,cy+12,62*big*(.7+.3*Math.min(1,p*2)),a.now*1.2,Math.min(1,p*3),R);
    const gx=cx+(st.direction==='Left'?14:st.direction==='Right'?-14:30),gy=cy-(R?150:110)-20*p;
    ad.beginFill(COL.ice,.2+.4*p).drawCircle(gx,gy,(5+10*p)*big).endFill().beginFill(COL.pale,.55+.3*p).drawCircle(gx,gy,2+3*p).endFill();
    if(!paused&&Math.random()<.85){const q=Math.random()*Math.PI*2,d=44+Math.random()*30;a.parts.push({x:gx+Math.cos(q)*d,y:gy+Math.sin(q)*d*.7,tx:gx,ty:gy,age:0,life:.45,size:1.3+Math.random(),color:Math.random()<.5?COL.ice:COL.pale,seek:true});}}
  }
  a.fx=a.fx.filter(f=>{
   const age=a.now-f.start;if(age>=f.life)return false;const p=age/f.life;
   if(f.kind==='impact'){gr.beginFill(COL.pale,.4*(1-p)).drawEllipse(f.x,f.y+12,60*f.big*(.5+p),26*f.big*(.5+p)).endFill();ad.lineStyle(3,COL.ice,.8*(1-p)).drawEllipse(f.x,f.y+12,70*f.big*p,30*f.big*p).lineStyle(0);}
   else if(f.kind==='tap'){ad.lineStyle(2,COL.pale,.9*(1-p)).drawCircle(f.x,f.y-8,10+20*p).lineStyle(0);}
   else if(f.kind==='shatter'){ad.beginFill(COL.pale,.55*(1-p)).drawCircle(f.x,f.y-8,18+40*p).endFill();ad.lineStyle(2,COL.ice,.8*(1-p)).drawEllipse(f.x,f.y+10,40+50*p,18+22*p).lineStyle(0);}
   else if(f.kind==='thaw'){a.sprite(a.iceTexture('Shell',Math.min(3,f.stage||0)),f.x,f.y+16+8*p,.5,.5*(1-.5*p),.8*(1-p),.55,28420);gr.beginFill(0x5a7aa0,.25*(1-p)).drawEllipse(f.x,f.y+12,46,20).endFill();}
   else if(f.kind==='slowEnd'){for(let i=0;i<6;i++){const q=i*Math.PI/3+p;ad.beginFill(COL.pale,.7*(1-p)).drawCircle(f.x+Math.cos(q)*(18+16*p),f.y+10+Math.sin(q)*(8+7*p),1.8).endFill();}}
   else if(f.kind==='nova'){ad.beginFill(COL.ice,.5*(1-p)).drawCircle(f.x,f.y-40,f.size*.2*(1+p)).endFill();ad.lineStyle(3,COL.pale,.7*(1-p)).drawEllipse(f.x,f.y,f.size*(.3+p),f.size*(.14+p*.5)).lineStyle(0);gr.beginFill(COL.pale,.18*(1-p)).drawEllipse(f.x,f.y,f.size*(.3+p*.8),f.size*(.14+p*.4)).endFill();}
   else if(f.kind==='sweep'){const e=f.ref;if(e.getUniqueId()!==f.id)return false;const x=e.getCenterXInScene(),y=e.getCenterYInScene()-20;ad.lineStyle(3,COL.pale,.7*(1-p)).arc(x,y,48,-2.4+p*2.4,-1.2+p*2.6).lineStyle(0);}
   return true;});
  // intro: frost spreads, snow falls, the field darkens, an ice spire rises and shatters, a cold shockwave; title card
  const I=a.intro;
  if(I){const p=(a.now-I.start)/C.Intro.Duration,R=scene.__campaignRun;
   if(p>=1){a.intro=null;if(a.title){a.title.destroy({children:true});a.title=null;}}
   else{const dark=C.Intro.Darken*Math.min(1,p/.14)*(p>.62?Math.max(0,1-(p-.62)/.3):1);a.shade.beginFill(0x030816,dark).drawRect(-20000,-20000,40000,40000).endFill();
    const frost=Math.min(1,p/.4)*(p>.85?Math.max(0,(1-p)/.15):1);a.top.beginFill(COL.pale,.12*frost).drawEllipse(I.x,I.y+12,260*frost,110*frost).endFill();
    a.topAdd.lineStyle(1.2,COL.ice,.35*frost);for(let i=0;i<12;i++){const q=i*.52,L=(90+(i*37)%80)*frost;a.topAdd.moveTo(I.x,I.y+12).lineTo(I.x+Math.cos(q)*L*.6,I.y+12+Math.sin(q)*L*.25).lineTo(I.x+Math.cos(q+.12)*L,I.y+12+Math.sin(q+.12)*L*.45);}a.topAdd.lineStyle(0);
    if(!paused)for(let n=0;n<3;n++)a.parts.push({x:I.x+(Math.random()-.5)*700,y:I.y-260-Math.random()*80,vx:-14,vy:40+Math.random()*30,age:0,life:3,size:1+Math.random()*1.6,color:COL.pale,over:true});
    if(p<.55){const grow=Math.min(1,p/.4);a.sprite(a.iceTexture('Shell',p>.45?3:p>.35?1:0),I.x,I.y+16,.95*grow,1.25*grow,.95,.55,29550);sigil(a.topAdd,I.x,I.y+12,90*grow,a.now,.8*grow,true);}
    else if(!I.burst){I.burst=true;a.shards(I.x,I.y-20,30);a.fx.push({kind:'shatter',x:I.x,y:I.y,start:a.now,life:.7});play('AceShatter');}
    if(p>.8&&!I.wave){I.wave=true;a.fx.push({kind:'nova',x:I.x,y:I.y+12,start:a.now,life:1,size:220});play('AceHailStorm');}
    if(R&&!a.title){const t=a.title=new PIXI.Container();R.root.addChild(t);t.name_=R.text(C.Intro.Title,52,0xeef8ff,true,t);t.sub=R.text(C.Intro.Subtitle,20,0x8fd8ff,true,t);t.chap=R.text(C.Intro.Chapter,13,0xc4d2e4,false,t);t.line=new PIXI.Graphics();t.addChild(t.line);
     for(const x of [t.name_,t.sub,t.chap]){x.style.letterSpacing=x===t.name_?14:4;x.style.dropShadow=true;x.style.dropShadowColor=0x000000;x.style.dropShadowBlur=6;x.style.dropShadowDistance=0;}}
    if(a.title&&R){const {W,H:Hh,s}=R.screen(),t=a.title,al=Math.min(1,Math.max(0,(p-.36)/.14))*(p>.84?Math.max(0,1-(p-.84)/.14):1);t.alpha=al;t.visible=al>0;
     t.name_.style.fontSize=Math.max(30,52*s);t.sub.style.fontSize=Math.max(13,20*s);t.chap.style.fontSize=Math.max(10,13*s);const y=Hh*.3;
     t.name_.position.set(W/2,y);t.sub.position.set(W/2,y+44*s);t.chap.position.set(W/2,y+74*s);t.line.clear().lineStyle(1,0x8fd8ff,.8).moveTo(W/2-160*s*Math.min(1,(p-.36)*4),y+59*s).lineTo(W/2+160*s*Math.min(1,(p-.36)*4),y+59*s);}}}
  a.parts=a.parts.filter(o=>{o.age+=fdt;if(o.age>=o.life)return false;const p=o.age/o.life;
   if(o.seek){o.x+=(o.tx-o.x)*Math.min(1,fdt*7);o.y+=(o.ty-o.y)*Math.min(1,fdt*7);}else{o.x+=o.vx*fdt;o.y+=o.vy*fdt;if(o.g)o.vy+=o.g*fdt;else{o.vx*=.95;o.vy*=o.mist?.97:1;}}
   const gfx=o.over?a.topAdd:o.mist?a.g:a.add;
   if(o.shard){gfx.beginFill(o.color,.95*(1-p));const c=Math.cos(o.rot+o.age*8),s=Math.sin(o.rot+o.age*8),L=o.size*2;gfx.drawPolygon([o.x+c*L,o.y+s*L,o.x-s*o.size*.5,o.y+c*o.size*.5,o.x-c*L,o.y-s*L,o.x+s*o.size*.5,o.y-c*o.size*.5]).endFill();}
   else gfx.beginFill(o.color,(o.mist?.18:.85)*(1-p)).drawCircle(o.x,o.y,o.size*(o.mist?1+p:1-p*.4)).endFill();return true;});
 };
 a.dispose=()=>{for(const r of [...a.freezes.values()])a.drop(a.freezes,r,null);for(const r of [...a.slows.values()])a.drop(a.slows,r,null);
  for(const n of ['ground','sprites','g','add','badges','shade','top','topAdd'])if(a[n]&&!a[n].destroyed)a[n].destroy({children:true});if(a.title&&!a.title.destroyed)a.title.destroy({children:true});};
 if(!gdjs.__celestialAceUnload){gdjs.__celestialAceUnload=true;gdjs.callbacksRuntimeSceneUnloading.push(s=>s.__ace?.dispose());}
}
if(a&&!(sv.has('PauseActive')&&sv.get('PauseActive').getAsBoolean())&&!sv.get('CampaignCombatPaused').getAsBoolean()){a.now+=gdjs.evtTools.runtimeScene.getElapsedTimeInSeconds(scene);a.update();}
