// QUEEN, THE DROWNED SOVEREIGN: Chapter 2 boss, a support / healer (user, 2026-12-10). Data: scene variable QueenConfig
// (tools/build-queen.py from tools/queen-config.json); HP / armour / speed / reward come from the Chapter 2 Boss block of
// tools/campaign-config.json. Like Jack she is a native Enemy (route, Health, hitbox, Gold, leaks) claimed through the Void Golem
// owner (g.owner), so movement, death and render hooks reach this owner without a second dispatch path.
// ROYAL TIDE (Queen's Benediction): every 18 s (configurable; faster once she falls below 50% HP, never under MinimumCooldown)
// she stops, raises her scepter (Prep: cyan circle at her feet, the ability radius drawn on the ground, charging sound), then
// releases an expanding tidal wave (Cast). Up to MaxTargets living enemies inside the radius, most wounded first, are healed by
// HealPercent of their max HP (never above max, never the dead, never Queen or another boss) and gain Royal Armor for
// ArmorDuration: DamageReduction less damage from every tower (applied in star.deal / sp.deal through q.reduction), shown by a
// cyan shell around the enemy and a status icon in the shared enemy status row. A recast refreshes the duration, never stacks
// the strength. She stays fully vulnerable while casting.
// Boss intro: the battlefield darkens, a cyan tidal pool opens, Queen rises from it, her crown lights, title card.
const scene=runtimeScene,sv=scene.getVariables();
let q=scene.__queen;
if(!q&&sv.has('QueenConfig')){
 const C=sv.get('QueenConfig').toJSObject(),T=C.RoyalTide,IM=scene.getGame().getImageManager(),statusCfg=sv.get('EnemyStatusIconConfig').toJSObject();
 const hex=s=>parseInt(String(s).replace('#',''),16),COL={cyan:hex(C.Colors.Cyan),teal:hex(C.Colors.Teal),deep:hex(C.Colors.Deep),violet:hex(C.Colors.Violet),silver:hex(C.Colors.Silver)};
 q=scene.__queen={config:C,now:0,actors:new Map(),textures:new Map(),buffs:new Map(),fx:[],parts:[],intro:null,
  stats:{casts:0,pulses:0,buffed:0,refreshed:0,expired:0,healed:0,healHP:0,reduced:0,empowered:0,intros:0,sounds:{},lastTargets:[],lastHeals:[]}};
 const alive=e=>scene.getObjects('Enemy').includes(e)&&!e.getBehavior('Health').IsDead()&&!e.getVariables().get('PathFinished').getAsBoolean();
 const play=key=>{q.stats.sounds[key]=(q.stats.sounds[key]||0)+1;scene.__audio?.play(key);};
 const isBoss=e=>q.has(e)||!!scene.__jack?.has?.(e)||e.getVariables().get('CampaignBoss').getAsBoolean()||e.getVariables().get('EnemyType').getAsString()==='VoidGolem'||!!scene.__creatures?.isElite(e);
 q.has=e=>e.getVariables().get('EnemyType').getAsString()===C.Type;
 // ---------------------------------------------------------------- native enemy owner
 q.ensure=e=>{
  if(e.__queenUid===e.getUniqueId())return e.__queenState;
  const id=e.getUniqueId(),v=e.getVariables(),h=e.getBehavior('Health'),cx=e.getCenterXInScene(),cy=e.getCenterYInScene(),L=C.LogicalSize;
  e.setAnimationName('QueenIdle_'+(v.get('Facing').getAsString()||'Right'));e.setWidth(L);e.setHeight(L);e.setPosition(cx-L/2,cy-L/2);e.setAngle(0);e.flipX(false);e.setOpacity(0);
  v.get('EnemyName').setString(C.EnemyName||'Queen, the Drowned Sovereign');
  const st=e.__queenState={id,phase:'walk',phaseStart:q.now,nextCast:q.now+T.FirstDelay,dying:false,deathStart:0,hitUntil:0,lastHP:h.Health(),castCount:0,releaseCount:0,casting:false,castStart:0,
   mode:'Idle',modeStart:q.now,direction:v.get('Facing').getAsString()||'Right',empowered:false,introUntil:0,hold:null,lastFrame:-1,lastCastEnd:null,warned:false};
  e.__queenUid=id;q.actors.set(id,e);
  const cleanup=()=>{q.actors.delete(id);e.unregisterDestroyCallback(cleanup);};e.registerDestroyCallback(cleanup);
  v.get('EnemyState').setString('Moving');v.get('IsCasting').setBoolean(false);v.get('SkillCooldown').setNumber(T.FirstDelay);v.get('SkillCastTimer').setNumber(0);
  return st;
 };
 q.cooldown=st=>st.empowered?Math.max(T.MinimumCooldown,T.EmpoweredCooldown):Math.max(T.MinimumCooldown,T.Cooldown);
 q.hold=(e,st)=>{const v=e.getVariables();if(!st.hold)st.hold={x:e.getX(),y:e.getY(),waypoint:v.get('Waypoint').getAsNumber(),facing:v.get('Facing').getAsString()||'Right'};
  e.setPosition(st.hold.x,st.hold.y);v.get('Waypoint').setNumber(st.hold.waypoint);v.get('Facing').setString(st.hold.facing);v.get('IsMoving').setBoolean(false);};
 q.begin=(e,st)=>{
  st.phase='prep';st.phaseStart=q.now;st.casting=true;st.castStart=q.now;st.castCount++;st.hold=null;q.hold(e,st);q.stats.casts++;
  const v=e.getVariables();v.get('IsCasting').setBoolean(true);v.get('EnemyState').setString('Casting');v.get('SkillAppliedThisCast').setBoolean(false);
  q.fx.push({kind:'circle',ref:e,id:st.id,start:q.now,life:T.PrepDuration+T.PulseDuration});play('QueenScepter');play('QueenCharge');return true;
 };
 q.beforeMove=e=>{
  const st=q.ensure(e),v=e.getVariables();
  if(v.get('PathFinished').getAsBoolean()||v.get('Waypoint').getAsNumber()>=sv.get('MonsterPathPointCount').getAsNumber()){
   st.casting=false;v.get('IsCasting').setBoolean(false);v.get('EnemyState').setString('ReachedBase');v.get('PathFinished').setBoolean(true);return false;}
  if(sv.get('GameOver').getAsBoolean()||st.dying)return false;
  if(q.now<st.introUntil){q.hold(e,st);return false;}
  if(st.phase==='walk'){
   st.hold=null;v.get('SkillCooldown').setNumber(Math.max(0,st.nextCast-q.now));
   if(q.now+1e-8>=st.nextCast&&q.begin(e,st))return false;
   v.get('EnemyState').setString('Moving');return true;
  }
  q.hold(e,st);v.get('SkillCastTimer').setNumber(q.now-st.castStart);return false;
 };
 // ---------------------------------------------------------------- Royal Tide
 q.targets=e=>{
  const x=e.getCenterXInScene(),y=e.getCenterYInScene(),list=[];
  for(const t of scene.getObjects('Enemy')){
   if(t===e||!alive(t)||isBoss(t))continue;const d=Math.hypot(t.getCenterXInScene()-x,t.getCenterYInScene()-y);if(d>T.Radius)continue;
   const h=t.getBehavior('Health');list.push({t,d,ratio:h.Health()/Math.max(1,h.MaxHealth())});
  }
  // most wounded first, then nearest: the pulse restores the troops that need it
  return list.sort((a,b)=>a.ratio-b.ratio||a.d-b.d).slice(0,T.MaxTargets).map(o=>o.t);
 };
 q.statusVar=(t,on,expires)=>{const s=t.getVariables().get('StatusEffects').getChild('RoyalArmor');s.getChild('Active').setBoolean(on);s.getChild('ExpiresAt').setNumber(expires);s.getChild('DamageReduction').setNumber(on?T.DamageReduction:0);};
 q.buff=t=>{
  const id=t.getUniqueId();let b=q.buffs.get(id);
  if(b&&b.enemy===t&&!b.gone){b.expires=q.now+T.ArmorDuration;b.pulse=1;b.warned=false;q.stats.refreshed++;q.statusVar(t,true,b.expires);return b;}
  b={id,enemy:t,start:q.now,expires:q.now+T.ArmorDuration,pulse:1,gone:false,warned:false};q.buffs.set(id,b);q.stats.buffed++;
  b.cleanup=()=>{q.drop(b,false);};t.registerDestroyCallback(b.cleanup);
  const icon=scene.createObject('QueenArmorIcon');if(icon){icon.setAnimationName('RoyalArmor');b.icon=icon;scene.__enemyStatusIcons?.set(t,'RoyalArmor',icon,statusCfg.ArmorFractureSize||18,30);}
  q.statusVar(t,true,b.expires);return b;
 };
 q.drop=(b,expired)=>{
  if(b.gone)return;b.gone=true;const t=b.enemy;
  if(t.getUniqueId()===b.id){t.unregisterDestroyCallback(b.cleanup);scene.__enemyStatusIcons?.remove(t,'RoyalArmor',b.id);if(!t.getBehavior('Health').IsDead())q.statusVar(t,false,0);
   if(expired&&alive(t)){q.stats.expired++;q.fx.push({kind:'expire',x:t.getCenterXInScene(),y:t.getCenterYInScene(),start:q.now,life:.45});play('QueenArmorFade');}}
  if(b.icon&&b.icon.getVariables().get('OwnerEnemyId').getAsNumber()===b.id)b.icon.deleteFromScene();
  if(q.buffs.get(b.id)===b)q.buffs.delete(b.id);
 };
 // Fraction of incoming tower damage removed by Royal Armor (0 when unbuffed): read by star.deal and sp.deal.
 q.reduction=e=>{const b=q.buffs.get(e.getUniqueId());return b&&!b.gone&&b.enemy===e&&q.now<b.expires&&!e.getBehavior('Health').IsDead()?T.DamageReduction:0;};
 q.pulse=(e,st)=>{
  const x=e.getCenterXInScene(),y=e.getCenterYInScene(),targets=q.targets(e);q.stats.pulses++;st.releaseCount++;
  e.getVariables().get('SkillAppliedThisCast').setBoolean(true);q.stats.lastTargets=targets.map(t=>t.getUniqueId());q.stats.lastHeals=[];
  q.fx.push({kind:'wave',x,y,start:q.now,life:T.PulseDuration*1.4,strong:st.empowered});q.fx.push({kind:'flash',x,y:y-40,start:q.now,life:.4,size:60});
  for(let k=0;k<(st.empowered?40:26);k++)q.spark(x,y-10,k%3?COL.cyan:COL.violet,120);
  for(const t of targets){
   const h=t.getBehavior('Health');if(h.IsDead())continue;const max=h.MaxHealth(),hp=h.Health(),amount=Math.max(0,Math.min(max*T.HealPercent,max-hp));
   if(amount>0){h.SetHealth(Math.min(max,hp+amount));q.stats.healed++;q.stats.healHP+=amount;scene.__hitNumbers?.heal?.(t,amount);}
   q.stats.lastHeals.push(Math.round(amount));q.buff(t);
   const tx=t.getCenterXInScene(),ty=t.getCenterYInScene();for(let k=0;k<7;k++){const a=Math.random()*Math.PI*2,d=10+Math.random()*16;q.parts.push({x:x+Math.cos(a)*d,y:y-30+Math.sin(a)*d,tx,ty,age:0,life:.5+Math.random()*.25,size:1.3+Math.random(),color:k%2?COL.cyan:COL.silver,seek:true,delay:Math.random()*.15});}
   q.fx.push({kind:'grant',ref:t,id:t.getUniqueId(),start:q.now,life:.5});
  }
  play('QueenPulse');if(targets.length)play('QueenArmor');
 };
 q.update=()=>{
  for(const e of q.actors.values()){
   const st=e.__queenState,v=e.getVariables();if(st.dying||!alive(e))continue;const age=q.now-st.phaseStart,h=e.getBehavior('Health');
   if(!st.empowered&&h.Health()/h.MaxHealth()<=T.EmpoweredThreshold){st.empowered=true;q.stats.empowered++;st.nextCast=Math.min(st.nextCast,q.now+q.cooldown(st));
    q.fx.push({kind:'flash',x:e.getCenterXInScene(),y:e.getCenterYInScene()-30,start:q.now,life:.7,size:120});play('QueenEmpower');}
   if(st.phase==='prep'&&age+1e-8>=T.PrepDuration){st.phase='cast';st.phaseStart=q.now;q.pulse(e,st);}
   else if(st.phase==='cast'&&age+1e-8>=T.PulseDuration){st.phase='recover';st.phaseStart=q.now;}
   else if(st.phase==='recover'&&age+1e-8>=T.RecoverDuration){st.phase='walk';st.phaseStart=q.now;st.casting=false;st.hold=null;st.lastCastEnd=q.now;st.nextCast=q.now+q.cooldown(st);v.get('IsCasting').setBoolean(false);v.get('EnemyState').setString('Moving');}
  }
  for(const b of [...q.buffs.values()]){
   const t=b.enemy;if(t.getUniqueId()!==b.id||!scene.getObjects('Enemy').includes(t)||t.getBehavior('Health').IsDead()){q.drop(b,false);continue;}
   if(q.now>=b.expires)q.drop(b,true);
  }
 };
 q.setAnimation=(e,requested)=>{
  const st=q.ensure(e),v=e.getVariables(),dir=st.hold?.facing||v.get('Facing').getAsString()||'Right';
  const mode=st.dying?'Death':st.phase==='prep'?'Prep':st.phase==='cast'?'Cast':st.phase==='recover'?'Recover':q.now<st.hitUntil?'Hit':(requested||'').includes('Move')?'Move':'Idle',name='Queen'+mode+'_'+dir;
  if(e.getAnimationName()!==name){const cx=e.getCenterXInScene(),cy=e.getCenterYInScene(),L=C.LogicalSize;e.setAnimationName(name);e.setWidth(L);e.setHeight(L);e.setPosition(cx-L/2,cy-L/2);e.setAnimationFrame(0);e.setAnimationElapsedTime(0);e.playAnimation();}
  if(st.mode!==mode){st.mode=mode;st.modeStart=q.now;}st.direction=dir;
 };
 q.beginDeath=e=>{
  const st=q.ensure(e);if(st.dying)return;st.dying=true;st.deathStart=q.now;st.casting=false;st.hitUntil=0;
  const v=e.getVariables();v.get('IsCasting').setBoolean(false);v.get('EnemyState').setString('Dying');v.get('IsMoving').setBoolean(false);q.setAnimation(e,'Death');
  for(let k=0;k<40;k++)q.spark(e.getCenterXInScene(),e.getCenterYInScene()-20,k%3?COL.cyan:COL.violet,110);q.fx.push({kind:'flash',x:e.getCenterXInScene(),y:e.getCenterYInScene()-10,start:q.now,life:.7,size:120});play('QueenDeath');
 };
 q.postCombat=()=>{};
 // ---------------------------------------------------------------- boss integration (tools/campaign-game-runtime.js)
 q.bossSpawned=(e,boss)=>{const st=q.ensure(e);st.lastHP=boss.HP;st.nextCast=q.now+T.FirstDelay+C.Intro.Duration;q.startIntro(e);};
 q.startIntro=e=>{const st=q.ensure(e);st.introUntil=q.now+C.Intro.Duration;q.intro={id:st.id,e,start:q.now,x:e.getCenterXInScene(),y:e.getCenterYInScene()};q.stats.intros++;play('QueenAppear');
  q.fx.push({kind:'introPool',x:q.intro.x,y:q.intro.y,start:q.now,life:C.Intro.Duration*.92});};
 q.protectedCount=()=>{let n=0;for(const b of q.buffs.values())if(!b.gone&&q.now<b.expires)n++;return n;};
 q.hint=e=>{const st=e.__queenState;if(!st)return '';if(q.now<st.introUntil)return 'THE SOVEREIGN RISES';
  if(st.phase==='prep'||st.phase==='cast')return 'ROYAL TIDE - CASTING';const n=q.protectedCount();
  const left=Math.max(0,Math.ceil(st.nextCast-q.now));if(st.phase==='walk'&&left<=T.WarningLead)return 'ROYAL TIDE IMMINENT';
  return n?n+' TROOPS PROTECTED':'ROYAL TIDE IN '+left+' S';};
 q.portraitTexture=()=>IM.getPIXITexture(C.Portrait);
 // ---------------------------------------------------------------- drawing
 q.texture=(dir,mode,frame)=>{
  const view=C.Views[dir],key=dir+':'+mode+':'+frame;if(q.textures.has(key))return q.textures.get(key);
  const row=C.Modes.indexOf(mode),base=IM.getPIXITexture(view.Image);if(!base.valid)return base;
  const t=new PIXI.Texture(base.baseTexture,new PIXI.Rectangle(frame*view.CellWidth,row*view.CellHeight,view.CellWidth,view.CellHeight));q.textures.set(key,t);return t;
 };
 q.rig=e=>{
  let rig=e.__queenRig;const id=e.getUniqueId();
  if(!rig||rig.id!==id||rig.container.destroyed){
   if(rig&&!rig.container.destroyed)rig.container.destroy({children:true,texture:false,baseTexture:false});
   const container=new PIXI.Container(),shadow=new PIXI.Graphics(),body=new PIXI.Sprite();container.addChild(shadow,body);rig=e.__queenRig={id,container,body,shadow};
   const cleanup=()=>{if(!container.destroyed)container.destroy({children:true,texture:false,baseTexture:false});e.unregisterDestroyCallback(cleanup);};e.registerDestroyCallback(cleanup);
  }
  const layer=scene.getLayer(e.getLayer()).getRenderer().getRendererObject();if(rig.container.parent!==layer){layer.sortableChildren=true;layer.addChild(rig.container);}
  rig.container.zIndex=e.getZOrder()+.25;rig.container.position.set(e.getCenterXInScene(),e.getCenterYInScene());rig.container.scale.set(scene.__worldStyle?.enemyVisualMultiplier||1);rig.container.visible=!e.isHidden();return rig;
 };
 q.spark=(x,y,color,speed)=>{const a=Math.random()*Math.PI*2,sp=speed*(.35+Math.random()*.65);q.parts.push({x,y,vx:Math.cos(a)*sp,vy:Math.sin(a)*sp*.6-speed*.2,age:0,life:.4+Math.random()*.55,size:1+Math.random()*2,color});};
 q.gfx=()=>{
  if(q.g&&!q.g.destroyed)return;const root=scene.getLayer('').getRenderer().getRendererObject();root.sortableChildren=true;
  q.ground=new PIXI.Graphics();q.ground.zIndex=6;q.g=new PIXI.Graphics();q.g.zIndex=28500;q.add=new PIXI.Graphics();q.add.blendMode=PIXI.BLEND_MODES.ADD;q.add.zIndex=28501;
  q.shade=new PIXI.Graphics();q.shade.zIndex=29000;q.top=new PIXI.Graphics();q.top.blendMode=PIXI.BLEND_MODES.ADD;q.top.zIndex=29600;root.addChild(q.ground,q.g,q.add,q.shade,q.top);
 };
 const diamond=(g,x,y,w,h,color,alpha)=>g.beginFill(color,alpha).drawPolygon([x,y-h,x+w,y,x,y+h,x-w,y]).endFill();
 const tideCircle=(g,x,y,r,spin,a,strong)=>{ // royal tide sigil: double ring, wave glyphs, four crown points
  g.lineStyle(2,COL.cyan,.85*a).drawEllipse(x,y,r,r*.5).lineStyle(1.2,COL.teal,.75*a).drawEllipse(x,y,r*.74,r*.37).lineStyle(0);
  for(let k=0;k<18;k++){const t=spin+k*Math.PI/9,c=Math.cos(t),s=Math.sin(t);g.lineStyle(1,strong?COL.violet:COL.cyan,.5*a).moveTo(x+c*r*.78,y+s*r*.39).quadraticCurveTo(x+Math.cos(t+.12)*r*.9,y+Math.sin(t+.12)*r*.48,x+Math.cos(t+.2)*r*.94,y+Math.sin(t+.2)*r*.47).lineStyle(0);}
  for(let k=0;k<4;k++){const t=-spin*1.3+k*Math.PI/2;diamond(g,x+Math.cos(t)*r*.6,y+Math.sin(t)*r*.3,4,7,COL.silver,.75*a);}
  g.beginFill(COL.teal,.07*a).drawEllipse(x,y,r*.7,r*.35).endFill();
 };
 const dashedEllipse=(g,x,y,rx,ry,color,alpha,width,spin)=>{g.lineStyle(width,color,alpha);const n=40;for(let k=0;k<n;k+=2){const a0=spin+k/n*Math.PI*2,a1=spin+(k+1)/n*Math.PI*2;g.moveTo(x+Math.cos(a0)*rx,y+Math.sin(a0)*ry).lineTo(x+Math.cos(a1)*rx,y+Math.sin(a1)*ry);}g.lineStyle(0);};
 q.render=()=>{
  q.gfx();const dt=Math.min(.05,gdjs.evtTools.runtimeScene.getElapsedTimeInSeconds(scene)),paused=sv.get('CampaignCombatPaused').getAsBoolean()||(sv.has('PauseActive')&&sv.get('PauseActive').getAsBoolean()),fdt=paused?0:dt;
  const g=q.g,ad=q.add,gr=q.ground;g.clear();ad.clear();gr.clear();q.shade.clear();q.top.clear();
  // Royal Armor on buffed troops: a thin cyan shell and a small shield glyph; flickers before it expires
  for(const b of q.buffs.values()){
   const t=b.enemy;if(b.gone||t.getUniqueId()!==b.id||t.isHidden())continue;const x=t.getCenterXInScene(),y=t.getCenterYInScene(),left=b.expires-q.now;
   b.pulse=Math.max(0,b.pulse-fdt*2.5);const blink=left<T.ExpiryWarning?(.45+.55*Math.abs(Math.sin(q.now*14))):1,a=blink*(.55+.45*b.pulse),r=19+5*b.pulse;
   ad.lineStyle(1.6,COL.cyan,.75*a).drawEllipse(x,y,r,r*1.12).lineStyle(1,COL.silver,.35*a).drawEllipse(x,y,r-3,r*1.12-3).lineStyle(0);
   ad.beginFill(COL.cyan,.06*a).drawEllipse(x,y,r,r*1.12).endFill();diamond(ad,x+r*.72,y-r*.62,3,4.5,COL.cyan,.85*a);diamond(ad,x+r*.72,y-r*.62,1.4,2.2,COL.silver,.9*a);
  }
  for(const e of q.actors.values()){
   const st=e.__queenState,h=e.getBehavior('Health'),hp=h.Health();
   if(hp<st.lastHP&&hp>0){st.hitUntil=q.now+C.HitDuration;play('QueenHit');}st.lastHP=hp;
   if(st.dying&&q.now-st.deathStart+1e-8>=C.DeathDuration){e.deleteFromScene();continue;}
   if(!st.dying)q.setAnimation(e,e.getVariables().get('IsMoving').getAsBoolean()?'Move':'Idle');
   const mode=st.mode,period={Idle:C.IdleDuration,Move:C.MoveDuration,Hit:C.HitDuration,Death:C.DeathDuration,Prep:T.PrepDuration,Cast:T.PulseDuration,Recover:T.RecoverDuration}[mode];
   const age=mode==='Death'?q.now-st.deathStart:['Prep','Cast','Recover'].includes(mode)?q.now-st.phaseStart:q.now-st.modeStart;
   const frame=Math.min(C.Views.Down.Columns-1,Math.floor((['Idle','Move'].includes(mode)?age%period:Math.max(0,age))/period*C.Views.Down.Columns));e.setAnimationFrame(frame);e.setOpacity(0);
   if(mode==='Move'&&frame!==st.lastFrame&&frame===0)play('QueenStep');st.lastFrame=frame;
   const rig=q.rig(e),view=C.Views[st.direction]||C.Views.Right,cx=e.getCenterXInScene(),cy=e.getCenterYInScene();
   rig.body.texture=q.texture(st.direction,mode,frame);rig.body.anchor.set(view.Anchor[0],view.Anchor[1]);rig.body.scale.set(C.PixelScale/(scene.__worldStyle?.enemyVisualMultiplier||1));rig.body.position.set(0,14);
   rig.shadow.clear().beginFill(0x000000,.3).drawEllipse(0,14,30,11).endFill();
   let tint=q.now<st.hitUntil?0xc8f4ff:0xffffff,alpha=st.dying?Math.max(0,1-Math.max(0,q.now-st.deathStart-C.DeathDuration*.55)/(C.DeathDuration*.45)):1,rise=0;
   if(q.intro&&q.intro.id===st.id){const p=(q.now-q.intro.start)/C.Intro.Duration;if(p<1){rig.container.zIndex=29500;const em=Math.max(0,Math.min(1,(p-.2)/.32)),lit=Math.max(0,Math.min(1,(p-.55)/.25));
    alpha*=em;rise=(1-em)*30;const k=Math.round(255*lit);tint=(k<<16)|(k<<8)|k;if(lit<1)tint=Math.max(tint,0x041420);
    if(lit>0&&lit<1)ad.beginFill(COL.cyan,.6*(1-Math.abs(lit-.5)*2)).drawCircle(cx,cy-135,6+10*lit).endFill();}}   // her crown lights
   rig.body.tint=tint;rig.body.alpha=alpha;rig.body.position.y=14+rise;rig.shadow.alpha=alpha;
   if(st.dying)continue;
   // empowered phase (below 50% HP): a slow cyan-violet aura and rising motes
   if(st.empowered){const p=.5+.5*Math.sin(q.now*3);gr.beginFill(COL.teal,.08+.06*p).drawEllipse(cx,cy+14,46+6*p,18+2*p).endFill();ad.lineStyle(1.5,COL.violet,.35+.25*p).drawEllipse(cx,cy+14,50+6*p,20+2*p).lineStyle(0);
    if(!paused&&Math.random()<.5)q.parts.push({x:cx+(Math.random()-.5)*60,y:cy+10,vx:(Math.random()-.5)*6,vy:-30-Math.random()*25,age:0,life:.9,size:1.2+Math.random(),color:Math.random()<.5?COL.cyan:COL.violet});}
   // visible cooldown: a ring at her feet fills toward the next Royal Tide; the last seconds show the ability radius
   if(st.phase==='walk'&&q.now>=st.introUntil){
    const total=Math.max(.01,st.nextCast-(st.lastCastEnd??(st.introUntil||0))),left=Math.max(0,st.nextCast-q.now),f=1-Math.min(1,left/total),warn=left<=T.WarningLead;
    gr.lineStyle(2,0x062030,.7).drawEllipse(cx,cy+14,36,14).lineStyle(2.5,warn?COL.cyan:COL.teal,warn?.6+.4*Math.sin(q.now*12):.75);
    const steps=Math.max(2,Math.round(48*f));for(let k=0;k<=steps;k++){const t=-Math.PI/2+f*Math.PI*2*k/steps,x=cx+Math.cos(t)*36,y=cy+14+Math.sin(t)*14;k?gr.lineTo(x,y):gr.moveTo(x,y);}gr.lineStyle(0);
    if(warn){dashedEllipse(gr,cx,cy+8,T.Radius,T.Radius*.5,COL.cyan,.35+.25*Math.sin(q.now*8),1.5,q.now*.4);const p=.5+.5*Math.sin(q.now*10);diamond(ad,cx,cy-212,6+2*p,10+3*p,COL.cyan,.55+.4*p);diamond(ad,cx,cy-212,2.5,4,COL.silver,.9);
     if(!st.warned){st.warned=true;play('QueenScepter');}}
   }
   if(st.phase!=='walk')st.warned=false;
   // charge: energy gathers at the raised scepter during Prep; the ability radius is drawn on the ground
   if(st.phase==='prep'){const p=(q.now-st.phaseStart)/T.PrepDuration,tx=cx+(st.direction==='Left'?-35:st.direction==='Up'?43:st.direction==='Right'?35:-43),ty=cy-141-46*Math.min(1,p*1.6);
    dashedEllipse(gr,cx,cy+8,T.Radius,T.Radius*.5,COL.cyan,.5+.3*p,2,q.now*.8);
    ad.beginFill(COL.cyan,.22+.4*p).drawCircle(tx,ty,4+9*p*(st.empowered?1.4:1)).endFill().beginFill(COL.silver,.6+.3*p).drawCircle(tx,ty,2+3*p).endFill();
    if(!paused&&Math.random()<.85){const a=Math.random()*Math.PI*2,d=40+Math.random()*34;q.parts.push({x:tx+Math.cos(a)*d,y:ty+Math.sin(a)*d*.7,tx,ty,age:0,life:.45,size:1.4+Math.random(),color:Math.random()<.5?COL.cyan:COL.violet,seek:true});}}
  }
  // effects
  q.fx=q.fx.filter(f=>{
   const age=q.now-f.start;if(age>=f.life)return false;const p=age/f.life;
   if(f.kind==='circle'){const e=f.ref;if(e.getUniqueId()!==f.id)return false;const a=Math.min(1,age/.25)*(p>.85?(1-p)/.15:1),r=54*(0.7+.3*Math.min(1,age/.4)),st=e.__queenState;
    tideCircle(gr,e.getCenterXInScene(),e.getCenterYInScene()+12,r,q.now*1.4,a,st?.empowered);tideCircle(ad,e.getCenterXInScene(),e.getCenterYInScene()+12,r,q.now*1.4,a*.45,st?.empowered);}
   else if(f.kind==='wave'){const r=T.Radius*Math.min(1,p*1.25),a=1-p;ad.lineStyle(f.strong?5:3.5,COL.cyan,.85*a).drawEllipse(f.x,f.y+8,r,r*.5).lineStyle(2,f.strong?COL.violet:COL.silver,.6*a).drawEllipse(f.x,f.y+8,r*.86,r*.43).lineStyle(0);
    gr.beginFill(COL.teal,.12*a).drawEllipse(f.x,f.y+8,r,r*.5).endFill();if(f.strong)ad.lineStyle(2,COL.cyan,.5*a).drawEllipse(f.x,f.y+8,r*.7,r*.35).lineStyle(0);}
   else if(f.kind==='flash'){ad.beginFill(COL.cyan,.6*(1-p)).drawCircle(f.x,f.y,f.size*.22*(1+p)).endFill();ad.lineStyle(2,COL.silver,.7*(1-p)).drawEllipse(f.x,f.y+8,f.size*(.3+p),f.size*(.15+p*.5)).lineStyle(0);}
   else if(f.kind==='grant'){const t=f.ref;if(t.getUniqueId()!==f.id)return false;const x=t.getCenterXInScene(),y=t.getCenterYInScene();ad.lineStyle(2.5,COL.cyan,.9*(1-p)).drawEllipse(x,y,14+16*p,(14+16*p)*1.12).lineStyle(0);
    ad.beginFill(COL.silver,.35*(1-p)).drawEllipse(x,y,12*(1-p),13*(1-p)).endFill();}
   else if(f.kind==='expire'){ad.lineStyle(1.5,COL.teal,.7*(1-p)).drawEllipse(f.x,f.y,20+10*p,(20+10*p)*1.12).lineStyle(0);for(let k=0;k<6;k++){const a=k*Math.PI/3+p;diamond(ad,f.x+Math.cos(a)*(16+14*p),f.y+Math.sin(a)*(18+14*p),2,3,COL.cyan,.6*(1-p));}}
   else if(f.kind==='introPool'){const k=Math.min(1,age/.6)*(p>.8?Math.max(0,(1-p)/.2):1),x=f.x,y=f.y+10;
    q.top.beginFill(COL.deep,.55*k).drawEllipse(x,y,70*k,30*k).endFill();
    for(let n=0;n<4;n++){const rr=(((q.now*.7+n/4)%1)),a=k*(1-rr);q.top.lineStyle(2,n%2?COL.teal:COL.cyan,.8*a).drawEllipse(x,y,20+60*rr*k,(20+60*rr*k)*.45).lineStyle(0);}
    tideCircle(q.top,x,y,78*k,q.now*1.1,.8*k,false);}
   return true;});
  // intro: darken the battlefield, then let the light return; title card on the campaign UI layer
  const I=q.intro;
  if(I){const p=(q.now-I.start)/C.Intro.Duration,R=scene.__campaignRun;
   if(p>=1){q.intro=null;if(q.title){q.title.destroy({children:true});q.title=null;}}
   else{const dark=C.Intro.Darken*Math.min(1,p/.14)*(p>.62?Math.max(0,1-(p-.62)/.3):1);q.shade.beginFill(0x01040a,dark).drawRect(-20000,-20000,40000,40000).endFill();
    if(R&&!q.title){const t=q.title=new PIXI.Container();R.root.addChild(t);t.name_=R.text(C.Intro.Title,52,0xe6fbff,true,t);t.sub=R.text(C.Intro.Subtitle,20,0x5fe8ff,true,t);t.chap=R.text(C.Intro.Chapter,13,0xb9c8d8,false,t);t.line=new PIXI.Graphics();t.addChild(t.line);
     for(const x of [t.name_,t.sub,t.chap]){x.style.letterSpacing=x===t.name_?14:4;x.style.dropShadow=true;x.style.dropShadowColor=0x000000;x.style.dropShadowBlur=6;x.style.dropShadowDistance=0;}}
    if(q.title&&R){const {W,H,s}=R.screen(),t=q.title,a=Math.min(1,Math.max(0,(p-.32)/.14))*(p>.84?Math.max(0,1-(p-.84)/.14):1);t.alpha=a;t.visible=a>0;
     t.name_.style.fontSize=Math.max(30,52*s);t.sub.style.fontSize=Math.max(13,20*s);t.chap.style.fontSize=Math.max(10,13*s);const y=H*.3;
     t.name_.position.set(W/2,y);t.sub.position.set(W/2,y+44*s);t.chap.position.set(W/2,y+74*s);t.line.clear().lineStyle(1,0x5fe8ff,.8).moveTo(W/2-150*s*Math.min(1,(p-.32)*4),y+59*s).lineTo(W/2+150*s*Math.min(1,(p-.32)*4),y+59*s);}}}
  // particles
  q.parts=q.parts.filter(o=>{if(o.delay>0){o.delay-=fdt;return true;}o.age+=fdt;if(o.age>=o.life)return false;const p=o.age/o.life;
   if(o.seek){o.x+=(o.tx-o.x)*Math.min(1,fdt*7);o.y+=(o.ty-o.y)*Math.min(1,fdt*7);}else{o.x+=o.vx*fdt;o.y+=o.vy*fdt;o.vx*=.93;o.vy*=.95;}
   ad.beginFill(o.color,.9*(1-p)).drawCircle(o.x,o.y,o.size*(1-p*.4)).endFill();return true;});
 };
 q.dispose=()=>{for(const b of [...q.buffs.values()])q.drop(b,false);for(const k of ['ground','g','add','shade','top'])if(q[k]&&!q[k].destroyed)q[k].destroy();if(q.title&&!q.title.destroyed)q.title.destroy({children:true});};
 if(!gdjs.__celestialQueenUnload){gdjs.__celestialQueenUnload=true;gdjs.callbacksRuntimeSceneUnloading.push(s=>s.__queen?.dispose());}
}
if(q&&!(sv.has('PauseActive')&&sv.get('PauseActive').getAsBoolean())&&!sv.get('CampaignCombatPaused').getAsBoolean()){q.now+=gdjs.evtTools.runtimeScene.getElapsedTimeInSeconds(scene);q.update();}
