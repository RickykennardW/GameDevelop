// JACK, THE VANGUARD: Chapter 1 boss, a summoner (user, 2026-12-10). Data: scene variable JackConfig (tools/build-jack.py
// from tools/jack-config.json); HP / armour / speed / reward come from the Chapter 1 Boss block of tools/campaign-config.json.
// Jack is a native Enemy (route, Health, hitbox, Gold, leaks): the Void Golem owner claims the 'Jack' type and hands
// ensure / beforeMove / setAnimation / beginDeath / render / postCombat to this owner, so no movement or death system is duplicated.
// SPAWN TROOP: every 18-22 s (configurable) Jack stops, raises his glaive (Prep: summoning circle, charge), opens a crimson
// card-marked portal (Summon) from which 2-3 of his own Vanguard Squires emerge, then recovers and marches on. Troops are
// ordinary Enemy objects on the road (targetable, damageable, counted by the wave, leak Lives as usual) worth a small
// configured Gold reward. At most 6 summoned troops are alive at once. When Jack is past 70% of the route the portal opens
// at a point near the route start instead, never beside the Finish. He is never shielded while summoning.
// Boss intro: the battlefield darkens, a crimson portal opens, Jack rises from it as a silhouette, light returns, title card.
const scene=runtimeScene,sv=scene.getVariables();
let j=scene.__jack;
if(!j&&sv.has('JackConfig')){
 const C=sv.get('JackConfig').toJSObject(),S=C.Summon,types=sv.get('EnemyTypes').toJSObject(),IM=scene.getGame().getImageManager();
 const hex=s=>parseInt(String(s).replace('#',''),16),COL={crimson:hex(C.Colors.Crimson),ember:hex(C.Colors.Ember),violet:hex(C.Colors.Violet),card:hex(C.Colors.Card)};
 j=scene.__jack={config:C,now:0,actors:new Map(),textures:new Map(),troops:new Map(),fx:[],parts:[],intro:null,
  stats:{summons:0,troops:0,blocked:0,fallback:0,portals:0,closed:0,cancelled:0,intros:0,charges:0,sounds:{},spots:[]}};
 const alive=e=>scene.getObjects('Enemy').includes(e)&&!e.getBehavior('Health').IsDead()&&!e.getVariables().get('PathFinished').getAsBoolean();
 const play=key=>{j.stats.sounds[key]=(j.stats.sounds[key]||0)+1;scene.__audio?.play(key);};
 const rand=st=>{st.seed=(Math.imul(st.seed,1664525)+1013904223)>>>0;return st.seed/4294967296;};
 j.has=e=>e.getVariables().get('EnemyType').getAsString()===C.Type;
 // VANGUARD SQUIRE (user, 2026-12-10): Jack summons his own soldier, not one of the regular mobs. Data: scene variable
 // JackSquireConfig (tools/build-jack-squire.py). Claimed through the Void Golem owner like Jack: an invisible logical hitbox
 // with its own drawn rig, a crimson marker ring under its feet so summoned troops read apart from the wave, a short rise
 // out of the portal, hit flash and a death fall.
 const Q=sv.has('JackSquireConfig')?sv.get('JackSquireConfig').toJSObject():null;j.squires=new Map();j.sqTextures=new Map();
 j.isSquire=e=>!!Q&&e.getVariables().get('EnemyType').getAsString()===Q.Type;
 j.claims=e=>j.has(e)||j.isSquire(e);
 j.sqEnsure=e=>{
  if(e.__sqUid===e.getUniqueId())return e.__sqState;
  const id=e.getUniqueId(),v=e.getVariables(),cx=e.getCenterXInScene(),cy=e.getCenterYInScene(),L=Q.LogicalSize,dir=v.get('Facing').getAsString()||'Right';
  e.setAnimationName(Q.Type+'Move_'+dir);e.setWidth(L);e.setHeight(L);e.setPosition(cx-L/2,cy-L/2);e.setAngle(0);e.flipX(false);e.setOpacity(0);
  const st=e.__sqState={id,born:j.now,mode:'Move',modeStart:j.now,direction:dir,dying:false,deathStart:0,hitUntil:0,lastHP:e.getBehavior('Health').Health(),lastFrame:-1};
  e.__sqUid=id;j.squires.set(id,e);const cleanup=()=>{j.squires.delete(id);e.unregisterDestroyCallback(cleanup);};e.registerDestroyCallback(cleanup);
  v.get('EnemyState').setString('Moving');return st;
 };
 j.sqSetAnimation=(e,requested)=>{
  const st=j.sqEnsure(e),v=e.getVariables(),dir=v.get('Facing').getAsString()||'Right';
  const mode=st.dying?'Death':j.now<st.hitUntil?'Hit':(requested||'').includes('Move')?'Move':'Idle',name=Q.Type+mode+'_'+dir;
  if(e.getAnimationName()!==name){const cx=e.getCenterXInScene(),cy=e.getCenterYInScene(),L=Q.LogicalSize;e.setAnimationName(name);e.setWidth(L);e.setHeight(L);e.setPosition(cx-L/2,cy-L/2);e.setAnimationFrame(0);e.playAnimation();}
  if(st.mode!==mode){st.mode=mode;st.modeStart=j.now;}st.direction=dir;
 };
 j.sqBeforeMove=e=>{
  const st=j.sqEnsure(e),v=e.getVariables();
  if(v.get('PathFinished').getAsBoolean()||v.get('Waypoint').getAsNumber()>=sv.get('MonsterPathPointCount').getAsNumber()){v.get('EnemyState').setString('ReachedBase');v.get('PathFinished').setBoolean(true);return false;}
  if(sv.get('GameOver').getAsBoolean()||st.dying)return false;
  if(j.now-st.born<Q.EmergeDuration){v.get('IsMoving').setBoolean(false);return false;}   // rising out of the portal
  v.get('EnemyState').setString('Moving');return true;
 };
 j.sqBeginDeath=e=>{
  const st=j.sqEnsure(e);if(st.dying)return;st.dying=true;st.deathStart=j.now;st.hitUntil=0;
  const v=e.getVariables();v.get('EnemyState').setString('Dying');v.get('IsMoving').setBoolean(false);j.sqSetAnimation(e,'Death');
  for(let k=0;k<14;k++)j.spark(e.getCenterXInScene(),e.getCenterYInScene()-10,k%3?COL.crimson:COL.card,70);
 };
 j.sqTexture=(dir,mode,frame)=>{
  const view=Q.Views[dir],key=dir+':'+mode+':'+frame;if(j.sqTextures.has(key))return j.sqTextures.get(key);
  const base=IM.getPIXITexture(view.Image);if(!base.valid)return base;
  const t=new PIXI.Texture(base.baseTexture,new PIXI.Rectangle(frame*view.CellWidth,Q.Modes.indexOf(mode)*view.CellHeight,view.CellWidth,view.CellHeight));j.sqTextures.set(key,t);return t;
 };
 j.sqRender=(gr,ad)=>{
  for(const e of [...j.squires.values()]){
   const st=e.__sqState,h=e.getBehavior('Health'),hp=h.Health();
   if(hp<st.lastHP&&hp>0)st.hitUntil=j.now+Q.HitDuration;st.lastHP=hp;
   if(st.dying&&j.now-st.deathStart+1e-8>=Q.DeathDuration){e.deleteFromScene();continue;}
   if(!st.dying)j.sqSetAnimation(e,e.getVariables().get('IsMoving').getAsBoolean()?'Move':'Idle');e.setOpacity(0);
   const mode=st.mode,period={Idle:Q.IdleDuration,Move:Q.MoveDuration,Hit:Q.HitDuration,Death:Q.DeathDuration}[mode],age=mode==='Death'?j.now-st.deathStart:j.now-st.modeStart;
   const frame=Math.min(3,Math.floor((['Idle','Move'].includes(mode)?age%period:Math.max(0,age))/period*4));e.setAnimationFrame(frame);
   const rig=j.rig(e),view=Q.Views[st.direction]||Q.Views.Right,cx=e.getCenterXInScene(),cy=e.getCenterYInScene();
   rig.body.texture=j.sqTexture(st.direction,mode,frame);rig.body.anchor.set(view.Anchor[0],view.Anchor[1]);rig.body.scale.set(Q.RenderSize/320);
   const em=Math.min(1,(j.now-st.born)/Q.EmergeDuration),fade=st.dying?Math.max(0,1-Math.max(0,j.now-st.deathStart-Q.DeathDuration*.5)/(Q.DeathDuration*.5)):1;
   rig.body.position.set(0,10+(1-em)*12);rig.body.alpha=em*fade;rig.body.tint=j.now<st.hitUntil?0xffb0b8:em<1?0xff8a90:0xffffff;
   rig.shadow.clear().beginFill(0x000000,.3*fade).drawEllipse(0,10,16,6).endFill();
   if(!st.dying){const p=.5+.5*Math.sin(j.now*5+st.id);gr.beginFill(COL.crimson,.16*em).drawEllipse(cx,cy+10,21,8).endFill().lineStyle(2.4,COL.crimson,(.7+.3*p)*em).drawEllipse(cx,cy+10,21,8).lineStyle(0);diamond(ad,cx,cy+10,3,2,COL.card,(.5+.4*p)*em);
    diamond(ad,cx,cy-44-2*p,4.5,7,COL.crimson,.85*em);diamond(ad,cx,cy-44-2*p,2,3.2,COL.card,.95*em);}   // Jack's card mark over every squire
  }
 };
 // ---------------------------------------------------------------- route geometry (arc length)
 j.route=()=>{
  const n=sv.get('MonsterPathPointCount').getAsNumber();if(j._route?.n===n&&j._route.ver===sv.get('MonsterPathPoints').getChildrenCount())return j._route;
  const pts=sv.get('MonsterPathPoints').toJSObject().map(p=>({x:p.X,y:p.Y})),cum=[0];for(let i=1;i<pts.length;i++)cum.push(cum[i-1]+Math.hypot(pts[i].x-pts[i-1].x,pts[i].y-pts[i-1].y));
  return j._route={n,ver:pts.length,pts,cum,total:cum[cum.length-1]||1};
 };
 j.progress=e=>{const R=j.route(),w=Math.max(1,Math.min(R.pts.length-1,e.getVariables().get('Waypoint').getAsNumber())),a=R.pts[w-1];return (R.cum[w-1]+Math.hypot(e.getCenterXInScene()-a.x,e.getCenterYInScene()-a.y))/R.total;};
 j.pointAt=q=>{const R=j.route(),d=q*R.total;let i=1;while(i<R.pts.length-1&&R.cum[i]<d)i++;const a=R.pts[i-1],b=R.pts[i],L=Math.max(1e-6,R.cum[i]-R.cum[i-1]),t=Math.max(0,Math.min(1,(d-R.cum[i-1])/L));return{x:a.x+(b.x-a.x)*t,y:a.y+(b.y-a.y)*t,waypoint:i};};
 j.portalSpot=e=>{
  const q=j.progress(e);
  // the portal opens a short step ahead of Jack on the road, so the troops lead their commander and he stays visible
  if(q<=S.MaxRouteProgress){const a=Math.min(q+(S.PortalAhead||48)/j.route().total,.995),p=j.pointAt(a);return{...p,progress:a,fallback:false};}
  j.stats.fallback++;const p=j.pointAt(S.FallbackProgress);return{...p,progress:S.FallbackProgress,fallback:true};
 };
 j.activeTroops=()=>{let n=0;for(const e of j.troops.values())if(alive(e))n++;return n;};
 // ---------------------------------------------------------------- native enemy owner
 j.ensure=e=>{
  if(j.isSquire(e))return j.sqEnsure(e);
  if(e.__jackUid===e.getUniqueId())return e.__jackState;
  const id=e.getUniqueId(),v=e.getVariables(),h=e.getBehavior('Health'),cx=e.getCenterXInScene(),cy=e.getCenterYInScene(),L=C.LogicalSize;
  e.setAnimationName('JackIdle_'+(v.get('Facing').getAsString()||'Right'));e.setWidth(L);e.setHeight(L);e.setPosition(cx-L/2,cy-L/2);e.setAngle(0);e.flipX(false);e.setOpacity(0);
  v.get('EnemyName').setString(types[C.Type].Name);
  const st=e.__jackState={id,phase:'walk',phaseStart:j.now,nextSummon:j.now+S.FirstDelay,dying:false,deathStart:0,hitUntil:0,lastHP:h.Health(),castCount:0,releaseCount:0,casting:false,castStart:0,
   mode:'Idle',modeStart:j.now,direction:v.get('Facing').getAsString()||'Right',seed:(Math.imul(id+17,2654435761)>>>0)||1,spawned:0,planned:0,spot:null,portal:null,introUntil:0,hold:null,lastFrame:-1};
  e.__jackUid=id;j.actors.set(id,e);
  const cleanup=()=>{j.actors.delete(id);if(st.portal&&!st.portal.closing)j.closePortal(st,true);e.unregisterDestroyCallback(cleanup);};e.registerDestroyCallback(cleanup);
  v.get('EnemyState').setString('Moving');v.get('IsCasting').setBoolean(false);v.get('SkillCooldown').setNumber(S.FirstDelay);v.get('SkillCastTimer').setNumber(0);
  return st;
 };
 j.cooldown=st=>S.CooldownMin+(S.CooldownMax-S.CooldownMin)*rand(st);
 j.hold=(e,st)=>{const v=e.getVariables();if(!st.hold)st.hold={x:e.getX(),y:e.getY(),waypoint:v.get('Waypoint').getAsNumber(),facing:v.get('Facing').getAsString()||'Right'};
  e.setPosition(st.hold.x,st.hold.y);v.get('Waypoint').setNumber(st.hold.waypoint);v.get('Facing').setString(st.hold.facing);v.get('IsMoving').setBoolean(false);};
 j.begin=(e,st)=>{
  const active=j.activeTroops();
  if(active>=S.MaxActive){st.nextSummon=j.now+S.RetryDelay;j.stats.blocked++;return false;}
  const want=S.CountMin+Math.floor(rand(st)*(S.CountMax-S.CountMin+1));
  st.planned=Math.max(1,Math.min(want,S.MaxActive-active,S.EmergeTimes.length));st.spawned=0;st.phase='prep';st.phaseStart=j.now;st.casting=true;st.castStart=j.now;st.castCount++;st.hold=null;j.hold(e,st);
  st.spot=j.portalSpot(e);j.stats.spots.push({fallback:st.spot.fallback,progress:+j.progress(e).toFixed(3),spot:+st.spot.progress.toFixed(3)});
  const v=e.getVariables();v.get('IsCasting').setBoolean(true);v.get('EnemyState').setString('Summoning');v.get('SkillAppliedThisCast').setBoolean(false);
  j.fx.push({kind:'circle',x:st.spot.x,y:st.spot.y,start:j.now,life:S.PrepDuration+S.PortalDuration,owner:st.id});
  if(st.spot.fallback)j.fx.push({kind:'circle',x:e.getCenterXInScene(),y:e.getCenterYInScene(),start:j.now,life:S.PrepDuration,owner:st.id,small:true});
  j.stats.charges++;play('JackCharge');return true;
 };
 j.openPortal=st=>{st.portal={x:st.spot.x,y:st.spot.y,start:j.now,closing:false,closeStart:0};j.fx.push({kind:'portal',ref:st.portal,start:j.now,life:999});j.fx.push({kind:'flash',x:st.spot.x,y:st.spot.y,start:j.now,life:.45,size:70});
  for(let k=0;k<26;k++)j.spark(st.spot.x,st.spot.y-10,k%3?COL.crimson:COL.violet,90);j.stats.portals++;play('JackPortal');j.fx.push({kind:'callout',x:st.spot.x,y:st.spot.y-70,start:j.now,life:1.8,count:st.planned});};
 j.closePortal=(st,cancel=false)=>{const p=st.portal;if(!p||p.closing)return;p.closing=true;p.closeStart=j.now;j.stats.closed++;if(cancel)j.stats.cancelled++;
  j.fx.push({kind:'residue',x:p.x,y:p.y,start:j.now,life:3.2});for(let k=0;k<12;k++)j.spark(p.x,p.y,COL.ember,45);};
 j.spawnTroop=(st,k)=>{
  const type=S.Troops[Math.floor(rand(st)*S.Troops.length)],stats=types[type],e=scene.createObject('Enemy'),v=e.getVariables(),prefix=stats.AnimationPrefix||(type==='VoidHound'?'Hound':'Nova'),own=!!Q&&type===Q.Type;
  v.get('EnemyType').setString(type);v.get('EnemyName').setString(stats.Name);v.get('Armor').setNumber(stats.Armor);v.get('Facing').setString(st.hold?.facing||'Right');
  v.get('MovementAnimation').setString(prefix+'Move_Right');v.get('IdleAnimation').setString(prefix+'Idle_Right');v.get('AnimationReferenceSpeed').setNumber(stats.Speed);
  e.setAnimationName(prefix+'Move_Right'+(own?'':scene.__enemyVariant?.suffix(type)||''));e.setWidth(48);e.setHeight(48);e.setAngle(0);e.flipX(false);e.setColor('255;255;255');
  // single file on the road's centre line: each troop emerges a step further back along the route, never beside it
  const at=k?j.pointAt(Math.max(0,st.spot.progress-k*(S.TroopSpacing||22)/j.route().total)):st.spot;e.setPosition(at.x-24,at.y-24);v.get('Waypoint').setNumber(Math.max(1,at.waypoint));
  const h=e.getBehavior('Health');h.SetMaxHealth(stats.HP);h.SetHealth(stats.HP);h.SetFlatDamageReduction(stats.Armor);h.SetPercentDamageReduction(0);
  scene.__novaWisp.ensure(e);scene.__voidGolem.fort.ensure(e);
  // Same wave scaling as a native campaign spawn; the reward is the configured troop bounty, never the full enemy reward.
  const spec=scene.__campaignRun?.level.Waves[sv.get('Wave').getAsNumber()-1],hp=Math.ceil(stats.HP*(spec?.HealthScale??1));
  h.SetMaxHealth(hp);h.SetHealth(hp);v.get('MoveSpeed').setNumber(stats.Speed*(spec?.SpeedScale??1));v.get('GoldReward').setNumber(S.TroopReward);v.get('RewardPaid').setBoolean(false);
  for(const key of ['__novaState','__houndState','__voidCommonState','__sqState'])if(e[key])e[key].lastHP=hp;if(own)scene.__monsterDiscovery?.onSummon?.(e,type);
  e.__jackTroop=st.id;const uid=e.getUniqueId();j.troops.set(uid,e);const gone=()=>{j.troops.delete(uid);e.unregisterDestroyCallback(gone);};e.registerDestroyCallback(gone);
  // The wave owns every enemy on the field: count and budget the troop like the boss reserves do.
  const m=scene.__waveManager;sv.get('WaveEnemyCount').add(1);sv.get('WaveBudget').add(S.TroopReward);sv.get('WaveBudgetSpent').add(S.TroopReward);if(m?.composition){m.composition.budget+=S.TroopReward;m.composition.spent+=S.TroopReward;}
  j.fx.push({kind:'flash',x:at.x,y:at.y,start:j.now,life:.35,size:34});for(let n=0;n<12;n++)j.spark(at.x,at.y-8,n%2?COL.crimson:COL.card,70);
  j.stats.troops++;play('JackEmerge');return e;
 };
 j.beforeMove=e=>{
  if(j.isSquire(e))return j.sqBeforeMove(e);
  const st=j.ensure(e),v=e.getVariables();
  if(v.get('PathFinished').getAsBoolean()||v.get('Waypoint').getAsNumber()>=sv.get('MonsterPathPointCount').getAsNumber()){
   if(st.portal&&!st.portal.closing)j.closePortal(st,true);st.casting=false;v.get('IsCasting').setBoolean(false);v.get('EnemyState').setString('ReachedBase');v.get('PathFinished').setBoolean(true);return false;}
  if(sv.get('GameOver').getAsBoolean()||st.dying)return false;
  if(j.now<st.introUntil){j.hold(e,st);return false;}
  if(st.phase==='walk'){
   st.hold=null;v.get('SkillCooldown').setNumber(Math.max(0,st.nextSummon-j.now));
   if(j.now+1e-8>=st.nextSummon&&j.begin(e,st))return false;
   v.get('EnemyState').setString('Moving');return true;
  }
  j.hold(e,st);v.get('SkillCastTimer').setNumber(j.now-st.castStart);return false;
 };
 j.update=()=>{
  for(const e of j.actors.values()){
   const st=e.__jackState,v=e.getVariables();if(st.dying||!alive(e))continue;const age=j.now-st.phaseStart;
   if(st.phase==='prep'&&age+1e-8>=S.PrepDuration){st.phase='summon';st.phaseStart=j.now;j.openPortal(st);}
   else if(st.phase==='summon'){
    while(st.spawned<st.planned&&age+1e-8>=S.EmergeTimes[st.spawned]){j.spawnTroop(st,st.spawned);st.spawned++;if(st.spawned===1){st.releaseCount++;j.stats.summons++;v.get('SkillAppliedThisCast').setBoolean(true);}}
    if(age+1e-8>=S.PortalDuration){st.phase='recover';st.phaseStart=j.now;j.closePortal(st);play('JackSummonDone');}
   }
   else if(st.phase==='recover'&&age+1e-8>=S.RecoverDuration){st.phase='walk';st.phaseStart=j.now;st.casting=false;st.hold=null;st.nextSummon=j.now+j.cooldown(st);v.get('IsCasting').setBoolean(false);v.get('EnemyState').setString('Moving');}
  }
 };
 j.setAnimation=(e,requested)=>{
  if(j.isSquire(e))return j.sqSetAnimation(e,requested);
  const st=j.ensure(e),v=e.getVariables(),dir=st.hold?.facing||v.get('Facing').getAsString()||'Right';
  const mode=st.dying?'Death':st.phase==='prep'?'Prep':st.phase==='summon'?'Summon':st.phase==='recover'?'Recover':j.now<st.hitUntil?'Hit':(requested||'').includes('Move')?'Move':'Idle',name='Jack'+mode+'_'+dir;
  if(e.getAnimationName()!==name){const cx=e.getCenterXInScene(),cy=e.getCenterYInScene(),L=C.LogicalSize;e.setAnimationName(name);e.setWidth(L);e.setHeight(L);e.setPosition(cx-L/2,cy-L/2);e.setAnimationFrame(0);e.setAnimationElapsedTime(0);e.playAnimation();}
  if(st.mode!==mode){st.mode=mode;st.modeStart=j.now;}st.direction=dir;
 };
 j.beginDeath=e=>{
  if(j.isSquire(e))return j.sqBeginDeath(e);
  const st=j.ensure(e);if(st.dying)return;st.dying=true;st.deathStart=j.now;st.casting=false;st.hitUntil=0;if(st.portal&&!st.portal.closing)j.closePortal(st,true);
  const v=e.getVariables();v.get('IsCasting').setBoolean(false);v.get('EnemyState').setString('Dying');v.get('IsMoving').setBoolean(false);j.setAnimation(e,'Death');
  for(let k=0;k<40;k++)j.spark(e.getCenterXInScene(),e.getCenterYInScene()-20,k%3?COL.crimson:COL.violet,110);j.fx.push({kind:'flash',x:e.getCenterXInScene(),y:e.getCenterYInScene()-10,start:j.now,life:.6,size:110});play('JackDeath');
 };
 j.postCombat=()=>{};
 // ---------------------------------------------------------------- boss integration (tools/campaign-game-runtime.js)
 j.bossSpawned=(e,boss)=>{const st=j.ensure(e);st.lastHP=boss.HP;st.nextSummon=j.now+S.FirstDelay+C.Intro.Duration;j.startIntro(e);};
 j.startIntro=e=>{const st=j.ensure(e);st.introUntil=j.now+C.Intro.Duration;j.intro={id:st.id,e,start:j.now,x:e.getCenterXInScene(),y:e.getCenterYInScene()};j.stats.intros++;play('JackAppear');
  j.fx.push({kind:'introPortal',x:j.intro.x,y:j.intro.y,start:j.now,life:C.Intro.Duration*.92});};
 j.hint=e=>{const st=e.__jackState;if(!st)return '';if(j.now<st.introUntil)return 'THE VANGUARD ARRIVES';
  if(st.phase==='prep'||st.phase==='summon')return 'SUMMONING TROOPS - KEEP FIRING';if(st.phase==='recover')return 'TROOPS ON THE ROAD';
  const left=Math.max(0,Math.ceil(st.nextSummon-j.now));return j.activeTroops()>=S.MaxActive?'TROOP LIMIT REACHED':left<=S.WarningLead?'SUMMON IMMINENT':'NEXT SUMMON IN '+left+' S';};
 j.portraitTexture=()=>IM.getPIXITexture(C.Portrait);
 // ---------------------------------------------------------------- drawing
 j.texture=(dir,mode,frame)=>{
  const view=C.Views[dir],key=dir+':'+mode+':'+frame;if(j.textures.has(key))return j.textures.get(key);
  const row=C.Modes.indexOf(mode),base=IM.getPIXITexture(view.Image);if(!base.valid)return base;
  const t=new PIXI.Texture(base.baseTexture,new PIXI.Rectangle(frame*view.CellWidth,row*view.CellHeight,view.CellWidth,view.CellHeight));j.textures.set(key,t);return t;
 };
 j.rig=e=>{
  let rig=e.__jackRig;const id=e.getUniqueId();
  if(!rig||rig.id!==id||rig.container.destroyed){
   if(rig&&!rig.container.destroyed)rig.container.destroy({children:true,texture:false,baseTexture:false});
   const container=new PIXI.Container(),shadow=new PIXI.Graphics(),body=new PIXI.Sprite();container.addChild(shadow,body);rig=e.__jackRig={id,container,body,shadow};
   const cleanup=()=>{if(!container.destroyed)container.destroy({children:true,texture:false,baseTexture:false});e.unregisterDestroyCallback(cleanup);};e.registerDestroyCallback(cleanup);
  }
  const layer=scene.getLayer(e.getLayer()).getRenderer().getRendererObject();if(rig.container.parent!==layer){layer.sortableChildren=true;layer.addChild(rig.container);}
  rig.container.zIndex=e.getZOrder()+.25;rig.container.position.set(e.getCenterXInScene(),e.getCenterYInScene());rig.container.scale.set(scene.__worldStyle?.enemyVisualMultiplier||1);rig.container.visible=!e.isHidden();return rig;
 };
 j.spark=(x,y,color,speed)=>{const a=Math.random()*Math.PI*2,sp=speed*(.35+Math.random()*.65);j.parts.push({x,y,vx:Math.cos(a)*sp,vy:Math.sin(a)*sp*.6-speed*.25,age:0,life:.35+Math.random()*.55,size:1+Math.random()*2,color});};
 j.gfx=()=>{
  if(j.g&&!j.g.destroyed)return;const root=scene.getLayer('').getRenderer().getRendererObject();root.sortableChildren=true;
  j.ground=new PIXI.Graphics();j.ground.zIndex=6;j.g=new PIXI.Graphics();j.g.zIndex=28500;j.add=new PIXI.Graphics();j.add.blendMode=PIXI.BLEND_MODES.ADD;j.add.zIndex=28501;
  j.shade=new PIXI.Graphics();j.shade.zIndex=29000;j.top=new PIXI.Graphics();j.top.blendMode=PIXI.BLEND_MODES.ADD;j.top.zIndex=29600;root.addChild(j.ground,j.g,j.add,j.shade,j.top);
 };
 const diamond=(g,x,y,w,h,color,alpha)=>g.beginFill(color,alpha).drawPolygon([x,y-h,x+w,y,x,y+h,x-w,y]).endFill();
 const circle=(g,x,y,r,q,spin,a)=>{ // summoning circle: double ring, runic ticks, four card diamonds
  g.lineStyle(2,COL.crimson,.85*a).drawEllipse(x,y,r,r*.5).lineStyle(1.2,COL.violet,.7*a).drawEllipse(x,y,r*.74,r*.37).lineStyle(0);
  for(let k=0;k<24;k++){const t=spin+k*Math.PI/12,c=Math.cos(t),s=Math.sin(t),r0=r*(k%2?.8:.86);g.lineStyle(1,COL.crimson,.55*a).moveTo(x+c*r0,y+s*r0*.5).lineTo(x+c*r*.95,y+s*r*.95*.5).lineStyle(0);}
  for(let k=0;k<4;k++){const t=-spin*1.4+k*Math.PI/2;diamond(g,x+Math.cos(t)*r*.62,y+Math.sin(t)*r*.31,5+3*q,8+4*q,COL.card,.8*a);}
  g.beginFill(COL.crimson,.08*a).drawEllipse(x,y,r*.7,r*.35).endFill();
 };
 j.render=()=>{
  j.gfx();const dt=Math.min(.05,gdjs.evtTools.runtimeScene.getElapsedTimeInSeconds(scene)),paused=sv.get('CampaignCombatPaused').getAsBoolean()||(sv.has('PauseActive')&&sv.get('PauseActive').getAsBoolean()),fdt=paused?0:dt;
  const g=j.g,ad=j.add,gr=j.ground;g.clear();ad.clear();gr.clear();j.shade.clear();j.top.clear();
  if(Q)j.sqRender(gr,ad);
  for(const e of j.actors.values()){
   const st=e.__jackState,h=e.getBehavior('Health'),hp=h.Health();
   if(hp<st.lastHP&&hp>0){st.hitUntil=j.now+C.HitDuration;play('JackHit');}st.lastHP=hp;
   if(st.dying&&j.now-st.deathStart+1e-8>=C.DeathDuration){e.deleteFromScene();continue;}
   if(!st.dying)j.setAnimation(e,e.getVariables().get('IsMoving').getAsBoolean()?'Move':'Idle');
   const mode=st.mode,period={Idle:C.IdleDuration,Move:C.MoveDuration,Hit:C.HitDuration,Death:C.DeathDuration,Prep:S.PrepDuration,Summon:S.PortalDuration,Recover:S.RecoverDuration}[mode];
   const age=mode==='Death'?j.now-st.deathStart:['Prep','Summon','Recover'].includes(mode)?j.now-st.phaseStart:j.now-st.modeStart;
   const frame=Math.min(3,Math.floor((['Idle','Move'].includes(mode)?age%period:Math.max(0,age))/period*4));e.setAnimationFrame(Math.min(frame,3));e.setOpacity(0);
   if(mode==='Move'&&frame!==st.lastFrame&&frame%2===0)play('JackStep');st.lastFrame=frame;
   const rig=j.rig(e),view=C.Views[st.direction]||C.Views.Right,cx=e.getCenterXInScene(),cy=e.getCenterYInScene();
   rig.body.texture=j.texture(st.direction,mode,frame);rig.body.anchor.set(view.Anchor[0],view.Anchor[1]);rig.body.scale.set(C.RenderSize/320);rig.body.position.set(0,14);
   rig.shadow.clear().beginFill(0x000000,.32).drawEllipse(0,14,30,11).endFill();
   let tint=j.now<st.hitUntil?0xffb8c2:0xffffff,alpha=st.dying?Math.max(0,1-Math.max(0,j.now-st.deathStart-C.DeathDuration*.55)/(C.DeathDuration*.45)):1,rise=0;
   if(j.intro&&j.intro.id===st.id){const q=(j.now-j.intro.start)/C.Intro.Duration;if(q<1){rig.container.zIndex=29500;const em=Math.max(0,Math.min(1,(q-.18)/.3)),lit=Math.max(0,Math.min(1,(q-.55)/.25));
    alpha*=em;rise=(1-em)*26;const k=Math.round(255*lit);tint=(k<<16)|(k<<8)|k;if(lit<1)tint=Math.max(tint,0x1a0508);}}
   rig.body.tint=tint;rig.body.alpha=alpha;rig.body.position.y=14+rise;rig.shadow.alpha=alpha;
   // visible cooldown: a ring at his feet fills toward the next summon; the last seconds pulse with a card warning
   if(!st.dying&&st.phase==='walk'&&j.now>=st.introUntil){
    const total=Math.max(.01,st.nextSummon-(st.lastSummonEnd??(st.introUntil||0))),left=Math.max(0,st.nextSummon-j.now),f=1-Math.min(1,left/total),warn=left<=S.WarningLead;
    gr.lineStyle(2,0x2a1020,.7).drawEllipse(cx,cy+14,36,14).lineStyle(2.5,warn?COL.crimson:0xb04050,warn?.6+.4*Math.sin(j.now*12):.75);
    const steps=Math.max(2,Math.round(48*f));for(let k=0;k<=steps;k++){const t=-Math.PI/2+f*Math.PI*2*k/steps,x=cx+Math.cos(t)*36,y=cy+14+Math.sin(t)*14;k?gr.lineTo(x,y):gr.moveTo(x,y);}gr.lineStyle(0);
    if(warn){const p=.5+.5*Math.sin(j.now*10);diamond(ad,cx,cy-82,7+2*p,11+3*p,COL.crimson,.55+.4*p);diamond(ad,cx,cy-82,3,5,COL.card,.9);if(!st.warned){st.warned=true;play('JackCharge');}}
   }
   if(st.phase!=='walk')st.warned=false;if(st.phase==='recover')st.lastSummonEnd=j.now;
   // charge: energy gathers at the raised glaive during Prep
   if(!st.dying&&st.phase==='prep'&&!paused){const q=(j.now-st.phaseStart)/S.PrepDuration,tx=cx+(st.direction==='Left'?-14:st.direction==='Right'?14:-20),ty=cy-62-30*q;
    ad.beginFill(COL.crimson,.25+.4*q).drawCircle(tx,ty,4+9*q).endFill().beginFill(COL.card,.6+.3*q).drawCircle(tx,ty,2+3*q).endFill();
    if(Math.random()<.8){const a=Math.random()*Math.PI*2,d=40+Math.random()*30;j.parts.push({x:tx+Math.cos(a)*d,y:ty+Math.sin(a)*d*.7,tx,ty,age:0,life:.45,size:1.4+Math.random(),color:Math.random()<.5?COL.crimson:COL.violet,seek:true});}}
  }
  // effects
  j.fx=j.fx.filter(f=>{
   const age=j.now-f.start;
   if(f.kind==='portal'){const p=f.ref;const open=Math.min(1,(j.now-p.start)/.35),close=p.closing?Math.max(0,1-(j.now-p.closeStart)/.45):1,k=open*close;if(k<=0&&p.closing)return false;
    const x=p.x,y=p.y-6,w=34*k,hh=46*k,spin=j.now*3;
    gr.beginFill(0x000000,.35*k).drawEllipse(x,y+14,w*1.3,w*.55).endFill();
    g.beginFill(0x120318,.9*k).drawEllipse(x,y-hh*.35,w*.8,hh*.62).endFill();
    ad.lineStyle(3,COL.crimson,.9*k).drawEllipse(x,y-hh*.35,w*.82,hh*.64).lineStyle(1.5,COL.violet,.8*k).drawEllipse(x,y-hh*.35,w*.62,hh*.5).lineStyle(0);
    for(let n=0;n<6;n++){const t=spin+n*Math.PI/3;diamond(ad,x+Math.cos(t)*w*.95,y-hh*.35+Math.sin(t)*hh*.72,3,5,n%2?COL.card:COL.crimson,.8*k);}
    if(!paused&&Math.random()<.6*k)j.spark(x+(Math.random()-.5)*w,y-hh*.35+(Math.random()-.5)*hh,Math.random()<.5?COL.violet:COL.crimson,30);
    return true;}
   if(age>=f.life)return false;const q=age/f.life;
   if(f.kind==='circle'){const a=Math.min(1,age/.25)*(q>.85?(1-q)/.15:1),r=(f.small?30:46)*(0.7+.3*Math.min(1,age/.4));circle(gr,f.x,f.y+10,r,Math.min(1,age/.6),j.now*1.6,a);circle(ad,f.x,f.y+10,r,Math.min(1,age/.6),j.now*1.6,a*.45);}
   else if(f.kind==='callout'){if(!f.text){f.text=new PIXI.Text((Q?'SQUIRES':'TROOPS')+' SUMMONED  x'+f.count,{fontFamily:'Arial',fontSize:10,fontWeight:'bold',fill:0xffd0d6,stroke:0x2a0610,strokeThickness:3,letterSpacing:1});f.text.resolution=3;f.text.anchor.set(.5);j.stats.callouts=(j.stats.callouts||0)+1;j.lastCallout=f.text.text;f.text.zIndex=29650;scene.getLayer('').getRenderer().getRendererObject().addChild(f.text);}
    const a=Math.min(1,age/.15)*(q>.7?(1-q)/.3:1);f.text.alpha=a;f.text.scale.set((1+.4*Math.max(0,1-age*6))*1.2/Math.max(.2,scene.getLayer('').getCameraZoom()));f.text.position.set(f.x,f.y-10*q);if(age+.05>=f.life){f.text.destroy();f.text=null;return false;}}
   else if(f.kind==='flash'){ad.beginFill(COL.card,.7*(1-q)).drawCircle(f.x,f.y,f.size*.25*(1+q)).endFill();ad.lineStyle(2,COL.crimson,.8*(1-q)).drawEllipse(f.x,f.y+6,f.size*(.3+q),f.size*(.15+q*.5)).lineStyle(0);}
   else if(f.kind==='residue'){gr.beginFill(0x1a0608,.4*(1-q)).drawEllipse(f.x,f.y+12,30,12).endFill();gr.lineStyle(1,COL.ember,.5*(1-q)).drawEllipse(f.x,f.y+12,24+6*q,9+2*q).lineStyle(0);if(!paused&&Math.random()<.35*(1-q)){j.parts.push({x:f.x+(Math.random()-.5)*40,y:f.y+8+(Math.random()-.5)*12,vx:0,vy:-14-Math.random()*10,age:0,life:.8,size:1.2,color:COL.ember});}}
   else if(f.kind==='introPortal'){const k=Math.min(1,age/.5)*(q>.78?Math.max(0,(1-q)/.22):1),x=f.x,y=f.y-4;
    j.top.lineStyle(4,COL.crimson,.95*k).drawEllipse(x,y-20,46*k,62*k).lineStyle(2,COL.violet,.85*k).drawEllipse(x,y-20,34*k,48*k).lineStyle(0);
    for(let n=0;n<8;n++){const t=j.now*2+n*Math.PI/4;diamond(j.top,x+Math.cos(t)*56*k,y-20+Math.sin(t)*72*k,4,7,n%2?COL.card:COL.crimson,.85*k);}
    circle(j.top,x,y+12,70*k,1,j.now*1.2,.8*k);}
   return true;});
  // intro: darken the battlefield, then let the light return; title card on the campaign UI layer
  const I=j.intro;
  if(I){const q=(j.now-I.start)/C.Intro.Duration,R=scene.__campaignRun;
   if(q>=1){j.intro=null;if(j.title){j.title.destroy({children:true});j.title=null;}}
   else{const dark=C.Intro.Darken*Math.min(1,q/.14)*(q>.62?Math.max(0,1-(q-.62)/.3):1);j.shade.beginFill(0x05010a,dark).drawRect(-20000,-20000,40000,40000).endFill();
    if(R&&!j.title){const t=j.title=new PIXI.Container();R.root.addChild(t);t.name_=R.text(C.Intro.Title,52,0xffe4e8,true,t);t.sub=R.text(C.Intro.Subtitle,20,0xff5a6e,true,t);t.chap=R.text(C.Intro.Chapter,13,0xc8b9d8,false,t);t.line=new PIXI.Graphics();t.addChild(t.line);
     for(const x of [t.name_,t.sub,t.chap]){x.style.letterSpacing=x===t.name_?14:4;x.style.dropShadow=true;x.style.dropShadowColor=0x000000;x.style.dropShadowBlur=6;x.style.dropShadowDistance=0;}}
    if(j.title&&R){const {W,H,s}=R.screen(),t=j.title,a=Math.min(1,Math.max(0,(q-.32)/.14))*(q>.84?Math.max(0,1-(q-.84)/.14):1);t.alpha=a;t.visible=a>0;
     t.name_.style.fontSize=Math.max(30,52*s);t.sub.style.fontSize=Math.max(13,20*s);t.chap.style.fontSize=Math.max(10,13*s);const y=H*.3;
     t.name_.position.set(W/2,y);t.sub.position.set(W/2,y+44*s);t.chap.position.set(W/2,y+74*s);t.line.clear().lineStyle(1,0xff5a6e,.8).moveTo(W/2-150*s*Math.min(1,(q-.32)*4),y+59*s).lineTo(W/2+150*s*Math.min(1,(q-.32)*4),y+59*s);}}}
  // particles
  j.parts=j.parts.filter(p=>{p.age+=fdt;if(p.age>=p.life)return false;const q=p.age/p.life;
   if(p.seek){p.x+=(p.tx-p.x)*Math.min(1,fdt*7);p.y+=(p.ty-p.y)*Math.min(1,fdt*7);}else{p.x+=p.vx*fdt;p.y+=p.vy*fdt;p.vx*=.93;p.vy*=.93;}
   ad.beginFill(p.color,.9*(1-q)).drawCircle(p.x,p.y,p.size*(1-q*.4)).endFill();return true;});
 };
 j.dispose=()=>{for(const k of ['ground','g','add','shade','top'])if(j[k]&&!j[k].destroyed)j[k].destroy();if(j.title&&!j.title.destroyed)j.title.destroy({children:true});};
}
if(j){j.now+=gdjs.evtTools.runtimeScene.getElapsedTimeInSeconds(scene);j.update();}
