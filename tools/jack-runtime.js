// JACK, THE UNDEAD COMMANDER: Chapter 1 boss (user, 2026-12-14). Data: scene variable JackConfig (tools/build-jack.py from
// tools/jack-config.json); HP / armour / speed / reward come from the Chapter 1 Boss block of tools/campaign-config.json.
// Jack is a native Enemy (route, Health, hitbox, Gold, leaks): the Void Golem owner claims the 'Jack' type and hands
// ensure / beforeMove / setAnimation / beginDeath / render / postCombat to this owner, so no movement or death system is duplicated.
// Art: a pixel sheet per view plus a glow sheet (burning cracks, eyes, fire) drawn on top with a pulse. j.puppet() is the one
// actor that draws him, in combat and in the Stage 1-4 / 1-5 story scenes; scene.__rift (rift-portal-runtime.js) cuts him at the portal.
// ARRIVAL: the vertical portal opens on the road, he steps through it, raises his head and ignites; name card.
// FIREBALL: one tower is staggered for three simulation seconds through scene.__king.stunned.
// UNDEAD HOUND SUMMON: ten hounds rise at a time, one second apart; cooldown starts after recovery.
// FURY: at half HP he roars and his cracks burn brighter (looks only; no stat changes).
// DEFEAT: he kneels on his sword and stays on the field (j.fallen) until the ending scene (tools/jack-story-runtime.js) takes him.
// The card portal and Vanguard Squires below (config.Summon) are no longer Jack's: the Chapter 5 Joker still calls them.
const scene=runtimeScene,sv=scene.getVariables();
let j=scene.__jack;
if(!j&&sv.has('JackConfig')){
 const C=sv.get('JackConfig').toJSObject(),S=C.Summon,HS=C.HoundSummon,AT=C.Attack,types=sv.get('EnemyTypes').toJSObject(),IM=scene.getGame().getImageManager();
 const hex=s=>parseInt(String(s).replace('#',''),16),COL=Object.fromEntries(Object.entries(C.Colors).map(([k,v])=>[k.toLowerCase(),hex(v)])),SC=C.PixelScale,PX=SC*2;
 j=scene.__jack={config:C,now:0,dt:0,actors:new Map(),textures:new Map(),troops:new Map(),fx:[],parts:[],intro:null,rifts:[],slashes:[],staggers:new Map(),fallen:null,
  stats:{summons:0,troops:0,hounds:0,batches:0,blocked:0,fallback:0,portals:0,closed:0,cancelled:0,intros:0,charges:0,attacks:0,staggers:0,furies:0,sounds:{},spots:[],houndSpots:[]}};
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
 j.openPortal=st=>{st.portal={x:st.spot.x,y:st.spot.y,start:j.now,closing:false,closeStart:0};j.fx.push({kind:'portal',ref:st.portal,start:j.now,life:999});j.fx.push({kind:'flash',x:st.spot.x,y:st.spot.y,start:j.now,life:.45,size:70});
  for(let k=0;k<26;k++)j.spark(st.spot.x,st.spot.y-10,k%3?COL.crimson:COL.violet,90);j.stats.portals++;play('JackPortal');j.fx.push({kind:'callout',x:st.spot.x,y:st.spot.y-70,start:j.now,life:1.8,count:st.planned});};
 j.closePortal=(st,cancel=false)=>{const p=st.portal;if(!p||p.closing)return;p.closing=true;p.closeStart=j.now;j.stats.closed++;if(cancel)j.stats.cancelled++;
  j.fx.push({kind:'residue',x:p.x,y:p.y,start:j.now,life:3.2});for(let k=0;k<12;k++)j.spark(p.x,p.y,COL.ember,45);};
 // One enemy placed on the road by a boss skill: native type, native AI, the wave's HP / speed scaling and the caller's reward,
 // counted by the wave like the boss reserves.
 j.fieldEnemy=(type,at,facing,reward,owner)=>{
  const stats=types[type],e=scene.createObject('Enemy'),v=e.getVariables(),prefix=stats.AnimationPrefix||(type==='VoidHound'?'Hound':'Nova'),own=!!Q&&type===Q.Type;
  v.get('EnemyType').setString(type);v.get('EnemyName').setString(stats.Name);v.get('Armor').setNumber(stats.Armor);v.get('Facing').setString(facing);
  v.get('MovementAnimation').setString(prefix+'Move_Right');v.get('IdleAnimation').setString(prefix+'Idle_Right');v.get('AnimationReferenceSpeed').setNumber(stats.Speed);
  e.setAnimationName(prefix+'Move_Right'+(own?'':scene.__enemyVariant?.suffix(type)||''));e.setWidth(48);e.setHeight(48);e.setAngle(0);e.flipX(false);e.setColor('255;255;255');
  e.setPosition(at.x-24,at.y-24);v.get('Waypoint').setNumber(Math.max(1,at.waypoint));
  const h=e.getBehavior('Health');h.SetMaxHealth(stats.HP);h.SetHealth(stats.HP);h.SetFlatDamageReduction(stats.Armor);h.SetPercentDamageReduction(0);
  scene.__novaWisp.ensure(e);scene.__voidGolem.fort.ensure(e);
  const spec=scene.__campaignRun?.level.Waves[sv.get('Wave').getAsNumber()-1],hp=Math.ceil(stats.HP*(spec?.HealthScale??1));
  h.SetMaxHealth(hp);h.SetHealth(hp);v.get('MoveSpeed').setNumber(stats.Speed*(spec?.SpeedScale??1));v.get('GoldReward').setNumber(reward);v.get('RewardPaid').setBoolean(false);
  for(const key of ['__novaState','__houndState','__voidCommonState','__sqState'])if(e[key])e[key].lastHP=hp;if(own)scene.__monsterDiscovery?.onSummon?.(e,type);
  e.__jackTroop=owner;const uid=e.getUniqueId();j.troops.set(uid,e);const gone=()=>{j.troops.delete(uid);e.unregisterDestroyCallback(gone);};e.registerDestroyCallback(gone);
  const m=scene.__waveManager;sv.get('WaveEnemyCount').add(1);sv.get('WaveBudget').add(reward);sv.get('WaveBudgetSpent').add(reward);if(m?.composition){m.composition.budget+=reward;m.composition.spent+=reward;}
  return e;
 };
 j.spawnTroop=(st,k)=>{
  const type=S.Troops[Math.floor(rand(st)*S.Troops.length)];
  // single file on the road's centre line: each troop emerges a step further back along the route, never beside it
  const at=k?j.pointAt(Math.max(0,st.spot.progress-k*(S.TroopSpacing||22)/j.route().total)):st.spot,e=j.fieldEnemy(type,at,st.hold?.facing||'Right',S.TroopReward,st.id);
  j.fx.push({kind:'flash',x:at.x,y:at.y,start:j.now,life:.35,size:34});for(let n=0;n<12;n++)j.spark(at.x,at.y-8,n%2?COL.crimson:COL.card,70);
  j.stats.troops++;play('JackEmerge');return e;
 };
 // ---------------------------------------------------------------- the one actor that draws Jack (combat and story)
 j.texture=(dir,mode,frame,glow=false)=>{
  const view=C.Views[dir]||C.Views.Right,key=dir+mode+frame+glow;if(j.textures.has(key))return j.textures.get(key);
  const base=glow?scene.__rift?.sheet(view.Glow):IM.getPIXITexture(view.Image);if(!base?.valid)return null;
  const t=new PIXI.Texture(base.baseTexture,new PIXI.Rectangle(frame*view.CellWidth,C.Rows.indexOf(mode)*view.CellHeight,view.CellWidth,view.CellHeight));j.textures.set(key,t);return t;
 };
 // After a one-shot animation: what follows, or which tail frames keep looping while he holds the pose.
 const NEXT={Defeat:'Kneel',Rise:'Idle',Entrance:'Idle',Attack:'Idle',Cast:'Idle',Hit:'Idle'},TAIL={PortalCast:[3,.7],Summon:[5,.36],Phase:[4,.4]};
 j.puppet=({x,y,dir='Down',z=null})=>{
  const root=scene.getLayer('').getRenderer().getRendererObject();root.sortableChildren=true;
  const box=new PIXI.Container(),shadow=new PIXI.Graphics(),body=new PIXI.Sprite(PIXI.Texture.EMPTY),glow=new PIXI.Sprite(PIXI.Texture.EMPTY),haze=new PIXI.Sprite(PIXI.Texture.EMPTY),fire=new PIXI.Graphics();
  for(const s of [glow,haze,fire])s.blendMode=PIXI.BLEND_MODES.ADD;box.addChild(shadow,body,haze,glow,fire);root.addChild(box);for(const s of [body,glow,haze])s.scale.set(SC);
  const p={x,y,dir,z,mode:'Idle',age:0,clock:Math.random()*9,heat:0,alpha:1,tint:0xffffff,depth:1,portal:null,box,body,glow,frame:0,parts:[],visible:true,dead:false};
  p.play=(mode,restart=false)=>{if(p.mode===mode&&!restart)return p;p.mode=mode;p.age=0;return p;};
  p.finished=()=>!C.Animations[p.mode].Loop&&p.age>=C.Animations[p.mode].Duration;
  p.destroy=()=>{if(p.dead)return;p.dead=true;if(p.portal&&!p.portal.done)p.portal.leave('jack');box.destroy({children:true,texture:false,baseTexture:false});};
  p.tick=dt=>{
   if(p.dead)return;p.age+=dt;p.clock+=dt;let A=C.Animations[p.mode];
   if(p.finished()&&NEXT[p.mode]){p.age-=A.Duration;p.mode=NEXT[p.mode];A=C.Animations[p.mode];}
   const tail=TAIL[p.mode];p.frame=A.Loop?Math.floor(p.age/A.Duration*A.Frames)%A.Frames:p.age>=A.Duration&&tail?tail[0]+Math.floor((p.age-A.Duration)/tail[1]*(A.Frames-tail[0]))%(A.Frames-tail[0]):Math.min(A.Frames-1,Math.floor(p.age/A.Duration*A.Frames));
   const low=['Defeat','Kneel'].includes(p.mode);p.emit=Math.min(12,(p.emit||0)+dt*(low?3:7+16*p.heat));
   while(p.emit>1){p.emit--;if(p.visible&&p.depth>.6&&p.alpha>.5)p.parts.push({x:p.x+(Math.random()-.5)*88,y:p.y-Math.random()*(low?60:130),vx:(Math.random()-.5)*16,vy:-22-Math.random()*34,age:0,life:.5+Math.random()*.8,c:[COL.fire,COL.amber,COL.blood][Math.floor(Math.random()*3)]});}
   p.parts=p.parts.filter(q=>{q.age+=dt;q.x+=q.vx*dt;q.y+=q.vy*dt;return q.age<q.life;});
  };
  p.draw=()=>{
   if(p.dead)return;const v=C.Views[p.dir],t=j.texture(p.dir,p.mode,p.frame),g=j.texture(p.dir,p.mode,p.frame,true),low=['Defeat','Kneel'].includes(p.mode);
   // the lava breathes: the glow sheet is added on top with a slow pulse, stronger while he casts, rages or roars
   const pulse=.5+.5*Math.sin(p.clock*(low?1.6:2.8)),lit=p.unlit?0:Math.min(1,(low?.1:.3)+(low?.2:.34)*pulse+.4*p.heat)*(p.dyingGlow??1);
   box.zIndex=p.z??100+Math.round(p.y);box.position.set(p.x,p.y);box.visible=p.visible;box.alpha=p.alpha;
   const P=p.portal&&!p.portal.done?p.portal:null,out=P?Math.max(0,Math.min(1,((p.x-P.x)*P.side+40)/90)):1;
   for(const s of [body,glow,haze])s.anchor.set(v.Anchor[0],v.Anchor[1]);
   if(t)body.texture=t;if(g){glow.texture=g;haze.texture=g;}body.tint=p.tint;glow.alpha=lit;haze.alpha=.22*lit;haze.position.set(Math.round(Math.sin(p.clock*7))*PX,-PX*(1+Math.round(.5+.5*Math.sin(p.clock*5))));
   body.visible=glow.visible=haze.visible=!P;shadow.clear().beginFill(0x000000,.34*out).drawEllipse(0,1,46,13).endFill();if(!low)shadow.beginFill(COL.fire,(.05+.05*pulse+.06*p.heat)*out).drawEllipse(0,2,66,20).endFill();
   if(P&&p.visible)P.pass('jack',{layers:[{texture:t,tint:p.tint},{texture:g,add:true,alpha:lit}],ax:v.Anchor[0],ay:v.Anchor[1],px:p.x,py:p.y,depth:p.depth,alpha:p.alpha});
   fire.clear();for(const q of p.parts){const a=1-q.age/q.life;fire.beginFill(q.c,.9*a).drawRect(Math.round((q.x-p.x)/PX)*PX,Math.round((q.y-p.y)/PX)*PX,PX,PX).endFill();}
  };
  return p;
 };
 // Where his raised palm is, for the fireball of the story scene (measured on the sheets).
 j.palm=p=>({x:p.x+(p.dir==='Left'?-14:p.dir==='Right'?14:15)*PX,y:p.y-52*PX});
 // ---------------------------------------------------------------- native enemy owner
 j.ensure=e=>{
  if(j.isSquire(e))return j.sqEnsure(e);
  if(e.__jackUid===e.getUniqueId())return e.__jackState;
  const id=e.getUniqueId(),v=e.getVariables(),h=e.getBehavior('Health'),cx=e.getCenterXInScene(),cy=e.getCenterYInScene(),L=C.LogicalSize,dir=v.get('Facing').getAsString()||'Right';
  e.setAnimationName('JackIdle_'+dir);e.setWidth(L);e.setHeight(L);e.setPosition(cx-L/2,cy-L/2);e.setAngle(0);e.flipX(false);e.setOpacity(0);
  v.get('EnemyName').setString(types[C.Type].Name);
  const st=e.__jackState={id,phase:'walk',phaseStart:j.now,nextSummon:j.now+HS.FirstDelay,nextAttack:j.now+AT.FirstDelay,dying:false,deathStart:0,hitUntil:0,lastHP:h.Health(),castCount:0,releaseCount:0,casting:false,castStart:0,
   mode:'Idle',direction:dir,seed:(Math.imul(id+17,2654435761)>>>0)||1,batches:0,spots:[],fury:false,introUntil:0,hold:null,lastFrame:-1,pup:j.puppet({x:cx,y:cy+C.FootOffset,dir})};
  e.__jackUid=id;j.actors.set(id,e);
  const cleanup=()=>{j.actors.delete(id);j.cancelRifts(id);if(st.pup!==j.fallen?.pup)st.pup.destroy();e.unregisterDestroyCallback(cleanup);};e.registerDestroyCallback(cleanup);
  v.get('EnemyState').setString('Moving');v.get('IsCasting').setBoolean(false);v.get('SkillCooldown').setNumber(HS.FirstDelay);v.get('SkillCastTimer').setNumber(0);
  return st;
 };
 j.cooldown=st=>HS.CooldownMin+(HS.CooldownMax-HS.CooldownMin)*rand(st);
 j.hold=(e,st)=>{const v=e.getVariables();if(!st.hold)st.hold={x:e.getX(),y:e.getY(),waypoint:v.get('Waypoint').getAsNumber(),facing:v.get('Facing').getAsString()||'Right'};
  e.setPosition(st.hold.x,st.hold.y);v.get('Waypoint').setNumber(st.hold.waypoint);v.get('Facing').setString(st.hold.facing);v.get('IsMoving').setBoolean(false);};
 const enter=(e,st,phase)=>{st.phase=phase;st.phaseStart=j.now;st.hold=null;j.hold(e,st);};
 const resume=(e,st)=>{st.phase='walk';st.phaseStart=j.now;st.hold=null;st.casting=false;const v=e.getVariables();v.get('IsCasting').setBoolean(false);v.get('EnemyState').setString('Moving');};
 // ---------------------------------------------------------------- Undead Hound Summon
 // Reserve both packs before casting. Route samples keep every hound on a native waypoint.
 j.houndSpots=e=>{
  const R=j.route(),q=j.progress(e),late=q>HS.MaxRouteProgress,P=scene.__freePlacement,towers=P?P.towers().map(t=>[...P.center(t),P.radius(t)]):[],out=[],want=HS.BatchSize*HS.Batches;if(late)j.stats.fallback++;
  const surface=scene.__chapterMap.config.Surface,clearance=HS.TowerClearance;
  const clear=(x,y)=>x>=surface.left+clearance&&x<=surface.right-clearance&&y>=surface.top+clearance&&y<=surface.bottom-clearance&&
   towers.every(([a,b,r])=>Math.hypot(a-x,b-y)>r+clearance)&&
   (P?.blockers||[]).every(o=>o.poly?!P.polygon(x,y,clearance+o.margin,o.poly):Math.hypot(x-o.x,y-o.y)>clearance+o.r)&&
   out.every(o=>Math.hypot(o.x-x,o.y-y)>=HS.Spacing*.85);
  for(let k=2;k<=Math.ceil(R.total/(HS.Spacing*.6))&&out.length<want;k++)for(const s of late?[-1]:[1,-1])for(const side of [1,-1]){
   if(out.length>=want)break;const at=q+s*(k*HS.Spacing*.6+10)/R.total;if(at<.004||at>.93)continue;const p=j.pointAt(at),a=R.pts[p.waypoint-1],b=R.pts[p.waypoint],L=Math.hypot(b.x-a.x,b.y-a.y)||1;
   const x=p.x-(b.y-a.y)/L*HS.Lateral*side,y=p.y+(b.x-a.x)/L*HS.Lateral*side;
   if(clear(x,y))out.push({x,y,waypoint:p.waypoint,progress:at,dir:Math.abs(b.x-a.x)>Math.abs(b.y-a.y)?b.x<a.x?'Left':'Right':b.y<a.y?'Up':'Down'});}
  return out;
 };
 j.beginSummon=(e,st)=>{
  const spots=j.houndSpots(e);
  if(spots.length!==HS.BatchSize*HS.Batches){st.nextSummon=j.now+2;return false;}
  enter(e,st,'summon');st.casting=true;st.castStart=j.now;st.castCount++;st.batches=0;st.spots=spots;st.rumbled=false;
  const v=e.getVariables();v.get('IsCasting').setBoolean(true);v.get('EnemyState').setString('Summoning');v.get('SkillAppliedThisCast').setBoolean(false);j.stats.charges++;play('JackSummonRoar');return true;
 };
 j.riseBatch=(e,st)=>{
  const batch=st.spots.slice(st.batches*HS.BatchSize,(st.batches+1)*HS.BatchSize);st.batches++;j.stats.batches++;
  batch.forEach((s,k)=>j.rifts.push({...s,owner:st.id,start:j.now+k*.025,out:false}));play('RiftEmerge');play('StoneCrack');
  if(st.batches===1){st.releaseCount++;j.stats.summons++;e.getVariables().get('SkillAppliedThisCast').setBoolean(true);j.fx.push({kind:'callout',x:e.getCenterXInScene(),y:e.getCenterYInScene()-165,start:j.now,life:1.9,label:'VOID HOUNDS RISING  x',count:st.spots.length});}
 };
 j.cancelRifts=id=>{for(const r of j.rifts)if(r.owner===id&&!r.out&&!r.cancelled){r.cancelled=j.now;j.stats.cancelled++;}};
 // ---------------------------------------------------------------- Fireball: the existing one-tower target and stagger contract
 j.staggered=t=>{const r=t&&j.staggers.get(t.getUniqueId());return !!r&&r.tower===t&&j.now<r.until;};
 j.target=e=>{const P=scene.__freePlacement;if(!P)return null;const x=e.getCenterXInScene(),y=e.getCenterYInScene();let best=null,d=AT.Range;
  for(const t of P.towers()){const [a,b]=P.center(t),n=Math.hypot(a-x,b-y);if(n<d&&!j.staggered(t)){best=t;d=n;}}return best;};
 j.beginAttack=(e,st,tower)=>{
  const [tx,ty]=scene.__freePlacement.center(tower),dx=tx-e.getCenterXInScene(),dy=ty-e.getCenterYInScene();enter(e,st,'attack');st.facing=Math.abs(dx)>Math.abs(dy)?dx<0?'Left':'Right':dy<0?'Up':'Down';
  st.target=tower;st.struck=false;st.pup.play('Cast',true);j.stats.attacks++;play('JackAttackGrunt');play('FireGather');
 };
 j.strike=(e,st)=>{
  st.struck=true;const P=scene.__freePlacement,t=st.target;if(!P.towers().includes(t))return;const [tx,ty]=P.center(t),{x,y}=j.palm(st.pup);
  play('FireThrow');j.slashes.push({x,y,tx,ty:ty-14,tower:t,owner:st.id,start:j.now,dur:Math.max(.12,Math.hypot(tx-x,ty-y)/AT.SlashSpeed),hit:false});
 };
 // ---------------------------------------------------------------- one frame of behaviour
 j.beforeMove=e=>{
  if(j.isSquire(e))return j.sqBeforeMove(e);
  const st=j.ensure(e),v=e.getVariables(),h=e.getBehavior('Health');
  if(v.get('PathFinished').getAsBoolean()||v.get('Waypoint').getAsNumber()>=sv.get('MonsterPathPointCount').getAsNumber()){
   j.cancelRifts(st.id);st.casting=false;v.get('IsCasting').setBoolean(false);v.get('EnemyState').setString('ReachedBase');v.get('PathFinished').setBoolean(true);return false;}
  if(sv.get('GameOver').getAsBoolean()||st.dying)return false;
  if(j.now<st.introUntil){j.hold(e,st);return false;}
  if(st.phase==='walk'){
   st.hold=null;v.get('SkillCooldown').setNumber(Math.max(0,st.nextSummon-j.now));
   if(!st.fury&&h.Health()<=h.MaxHealth()*C.Fury.Threshold){st.fury=true;j.stats.furies++;enter(e,st,'fury');play('JackAngryRoar');v.get('EnemyState').setString('Enraged');return false;}
   if(j.now+1e-8>=st.nextSummon&&j.beginSummon(e,st))return false;
   if(j.now+1e-8>=st.nextAttack&&st.nextSummon-j.now>1.2){const t=j.target(e);if(t){j.beginAttack(e,st,t);v.get('EnemyState').setString('Attacking');return false;}}
   v.get('EnemyState').setString('Moving');return true;
  }
  j.hold(e,st);if(st.phase==='summon')v.get('SkillCastTimer').setNumber(j.now-st.castStart);return false;
 };
 j.update=()=>{
  for(const e of j.actors.values()){
   const st=e.__jackState;
   if(st.dying||!alive(e)){j.cancelRifts(st.id);continue;}
   const age=j.now-st.phaseStart+1e-8;
   if(st.phase==='summon'){
    if(!st.rumbled&&age>=HS.Windup*.55){st.rumbled=true;play('GroundRumble');}
    while(st.batches<HS.Batches&&age>=HS.Windup+st.batches*HS.BatchDelay)j.riseBatch(e,st);
    if(st.batches>=HS.Batches&&!j.rifts.some(r=>r.owner===st.id)&&age>=HS.Windup+(HS.Batches-1)*HS.BatchDelay+HS.RiseDuration+HS.RecoverDuration){st.nextSummon=j.now+j.cooldown(st);st.nextAttack=Math.max(st.nextAttack,j.now+3);st.warned=false;play('JackSummonDone');resume(e,st);}
   }else if(st.phase==='attack'){
    if(!st.struck&&age>=C.Animations.Cast.Duration*AT.ImpactAt)j.strike(e,st);
    if(age>=C.Animations.Cast.Duration){st.nextAttack=j.now+AT.Cooldown;resume(e,st);}
   }else if(st.phase==='fury'&&age>=C.Fury.Duration)resume(e,st);
  }
  for(const r of j.rifts){
   if(r.out||r.cancelled||j.now-r.start<HS.RiseDuration*HS.EmergeAt)continue;
   r.out=true;
   const reward=scene.__campaignRun?.rewardFor(HS.Type)??types[HS.Type].Reward;
   const e=j.fieldEnemy(HS.Type,r,r.dir,reward,r.owner);j.stats.hounds++;
   j.stats.houndSpots.push([Math.round(e.getCenterXInScene()),Math.round(e.getCenterYInScene())]);
   if(j.stats.hounds%5===1)play('HoundGrowl');
  }
  j.rifts=j.rifts.filter(r=>{const gone=r.cancelled?j.now-r.cancelled>.35:j.now-r.start>=HS.RiseDuration;if(gone&&r.art){r.hound.mask=null;r.art.destroy({children:true,texture:false,baseTexture:false});r.art=null;}return !gone;});
  for(const s of j.slashes)if(!s.hit&&j.now-s.start>=s.dur){s.hit=true;play('FireImpact');if(scene.__freePlacement?.towers().includes(s.tower)){j.staggers.set(s.tower.getUniqueId(),{tower:s.tower,start:j.now,until:j.now+AT.Stagger});j.stats.staggers++;}}
  j.slashes=j.slashes.filter(s=>{const gone=j.now-s.start>=s.dur+.5;if(gone)s.art?.destroy();return !gone;});
  if(j.staggers.size){const standing=new Set(scene.__freePlacement?.towers()||[]);for(const [id,r] of j.staggers)if(j.now>=r.until||!standing.has(r.tower))j.staggers.delete(id);}
 };
 j.setAnimation=(e,requested)=>{
  if(j.isSquire(e))return j.sqSetAnimation(e,requested);
  const st=j.ensure(e),v=e.getVariables(),dir=st.phase==='attack'?st.facing:st.hold?.facing||v.get('Facing').getAsString()||'Right';
  const moving=(requested||'').includes('Move'),mode=st.dying?'Defeat':st.phase==='summon'?'Summon':st.phase==='attack'?'Cast':st.phase==='fury'?'Phase':moving?'Move':j.now<st.hitUntil?'Hit':'Idle',name='Jack'+(moving?'Move_':'Idle_')+(v.get('Facing').getAsString()||'Right');
  if(e.getAnimationName()!==name){const cx=e.getCenterXInScene(),cy=e.getCenterYInScene(),L=C.LogicalSize;e.setAnimationName(name);e.setWidth(L);e.setHeight(L);e.setPosition(cx-L/2,cy-L/2);}
  st.mode=mode;st.direction=dir;
 };
 j.beginDeath=e=>{
  if(j.isSquire(e))return j.sqBeginDeath(e);
  const st=j.ensure(e);if(st.dying)return;st.dying=true;st.deathStart=j.now;st.casting=false;st.hitUntil=0;st.introUntil=0;j.cancelRifts(st.id);if(j.intro){j.intro.portal?.close();j.intro=null;j.dropTitle();}
  j.slashes=j.slashes.filter(s=>{if(s.owner!==st.id||s.hit)return true;s.art?.destroy();return false;});
  const v=e.getVariables();v.get('IsCasting').setBoolean(false);v.get('EnemyState').setString('Dying');v.get('IsMoving').setBoolean(false);j.setAnimation(e,'Death');st.pup.portal=null;st.pup.play('Defeat',true);
  play('JackDefeatGroan');play('JackDeath');
 };
 j.postCombat=()=>{};
 // ---------------------------------------------------------------- boss integration (tools/campaign-game-runtime.js)
 j.bossSpawned=(e,boss)=>{
  const st=j.ensure(e),L=C.LogicalSize,I=C.Intro,at=j.pointAt(I.StepForward/j.route().total);e.setPosition(at.x-L/2,at.y-L/2);e.getVariables().get('Waypoint').setNumber(at.waypoint);   // his place on the road just past the portal
  st.hold=null;st.lastHP=boss.HP;st.nextSummon=j.now+HS.FirstDelay+I.Duration;st.nextAttack=j.now+AT.FirstDelay+I.Duration;j.startIntro(e);
 };
 j.startIntro=e=>{const st=j.ensure(e),left=(st.hold?.facing||e.getVariables().get('Facing').getAsString())==='Left',side=left?-1:1,x=e.getCenterXInScene(),y=e.getCenterYInScene()+C.FootOffset;
  const lift=48;
  st.introUntil=j.now+C.Intro.Duration;j.intro={id:st.id,e,start:j.now,x,y,side,lift,portal:scene.__rift?.open({x:x-side*78,y:y+lift,side,z:29490})};j.stats.intros++;st.pup.visible=false;st.pup.dir=left?'Left':'Right';play('JackAppear');play('RiftCharge');};
 j.hint=e=>{const st=e.__jackState;if(!st)return '';if(j.now<st.introUntil)return 'THE RIFT COMMANDER ARRIVES';
  if(st.phase==='summon')return 'VOID HOUNDS RISING - KEEP FIRING';if(st.phase==='fury')return 'THE COMMANDER BURNS WITH FURY';if(st.phase==='attack')return 'FIREBALL CHARGING';
  const left=Math.max(0,Math.ceil(st.nextSummon-j.now));return left<=HS.WarningLead?'SUMMON IMMINENT':'NEXT SUMMON IN '+left+' S';};
 j.portraitTexture=()=>IM.getPIXITexture(C.Portrait);
 j.dropTitle=()=>{if(j.title&&!j.title.destroyed)j.title.destroy({children:true});j.title=null;};
 // Name card on the campaign UI layer during the boss-wave arrival.
 j.nameCard=q=>{
  const R=scene.__campaignRun;if(!R)return;if(q>=1){j.dropTitle();return;}
  if(!j.title){const t=j.title=new PIXI.Container();R.root.addChild(t);t.zIndex=60;t.name_=R.text(C.Intro.Title,56,0xffe7c4,true,t);t.sub=R.text(C.Intro.Subtitle,22,0xff7a3a,true,t);t.chap=R.text(C.Intro.Chapter,13,0xc8a8ff,false,t);t.line=new PIXI.Graphics();t.addChildAt(t.line,0);
   for(const x of [t.name_,t.sub,t.chap]){x.anchor.set(.5);x.style.letterSpacing=x===t.name_?16:5;x.style.dropShadow=true;x.style.dropShadowColor=0x000000;x.style.dropShadowBlur=6;x.style.dropShadowDistance=0;}}
  const {W,H,s}=R.screen(),mw=scene.__towerShopUI?.sidebarX||W,t=j.title,a=Math.min(1,q/.16)*Math.min(1,(1-q)/.18),y=H*.24,w=230*s*Math.min(1,q*4);t.alpha=Math.max(0,a);
  t.name_.style.fontSize=Math.max(30,56*s);t.sub.style.fontSize=Math.max(14,22*s);t.chap.style.fontSize=Math.max(10,13*s);
  t.sub.visible=false;t.name_.position.set(mw/2,y);t.chap.position.set(mw/2,y+58*s);t.line.clear();for(let k=0;k<5;k++)t.line.beginFill(0x07040c,.2).drawRect(mw/2-w*(1.5-k*.12),y-(48-k*4)*s,w*2*(1.5-k*.12),(126-k*8)*s).endFill();t.line.lineStyle(1.5*s,0xff621c,.85).moveTo(mw/2-w,y+41*s).lineTo(mw/2+w,y+41*s);
 };
 // ---------------------------------------------------------------- drawing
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
 const layer=()=>scene.getLayer('').getRenderer().getRendererObject();
 j.drawRift=r=>{   // one hound climbing out of the ground: tear and dust below, the animal rises from behind the ground line
  const R=scene.__rift,H=scene.__voidHound,q=Math.max(0,(r.cancelled||j.now)-r.start)/HS.RiseDuration;
  if(!r.art){r.art=new PIXI.Container();r.tear=new PIXI.Sprite(PIXI.Texture.EMPTY);r.tear.anchor.set(.5,26.5/40);r.tear.scale.set(SC);r.hound=new PIXI.Sprite(PIXI.Texture.EMPTY);r.cut=new PIXI.Graphics();r.cut.beginFill(0xffffff).drawRect(-90,-160,180,172).endFill();r.art.addChild(r.tear,r.hound,r.cut);r.hound.mask=r.cut;r.art.zIndex=100+Math.round(r.y);layer().addChild(r.art);}
  r.art.position.set(r.x,r.y);const t=R?.houndRift(Math.min(.999,q));if(t)r.tear.texture=t;r.art.alpha=r.cancelled?Math.max(0,1-(j.now-r.cancelled)/.35):1;
  const up=Math.max(0,Math.min(1,(q-.25)/(HS.EmergeAt-.25)));r.hound.visible=!r.out&&up>0&&!!H;
  if(r.hound.visible){const m=H.config.Views[r.dir],f=Math.floor(j.now*9)%4;r.hound.texture=H.texture(r.dir,1,f);r.hound.anchor.set(...m.Anchors[H.config.Columns+f]);r.hound.scale.set(H.config.RenderSize/m.CellWidth*(scene.__worldStyle?.enemyVisualMultiplier||1));r.hound.position.set(0,(1-up)*(1-up)*46);r.hound.tint=up<.8?0x9a6a78:0xffffff;}
 };
 j.render=()=>{
  j.gfx();const dt=Math.min(.05,gdjs.evtTools.runtimeScene.getElapsedTimeInSeconds(scene)),paused=sv.get('CampaignCombatPaused').getAsBoolean()||(sv.has('PauseActive')&&sv.get('PauseActive').getAsBoolean()),fdt=paused?0:dt;
  const g=j.g,ad=j.add,gr=j.ground;g.clear();ad.clear();gr.clear();j.shade.clear();j.top.clear();
  if(Q)j.sqRender(gr,ad);
  for(const p of [...(scene.__rift?.portals||[])])if(!p.story)p.tick(j.dt);   // story portals are moved by their own director
  for(const e of [...j.actors.values()]){
   const st=e.__jackState,h=e.getBehavior('Health'),hp=h.Health(),p=st.pup;
   if(hp<st.lastHP&&hp>0){st.hitUntil=j.now+C.HitDuration;st.hurt=(st.hurt||0)+st.lastHP-hp;play('JackHit');if(st.hurt>h.MaxHealth()*.06){st.hurt=0;play('JackDamageGrunt');}}st.lastHP=hp;
   if(st.dying&&j.now-st.deathStart+1e-8>=C.DeathDuration){p.play('Kneel');j.fallen={x:p.x,y:p.y,pup:p,story:false};e.deleteFromScene();continue;}
   if(!st.dying)j.setAnimation(e,e.getVariables().get('IsMoving').getAsBoolean()?'Move':'Idle');e.setOpacity(0);
   p.x=e.getCenterXInScene();p.y=e.getCenterYInScene()+C.FootOffset;p.z=e.getZOrder()+.25;p.visible=!e.isHidden();p.alpha=1;p.depth=1;
   p.tint=j.now<st.hitUntil?0xffc9b0:0xffffff;const want=st.phase==='summon'||st.phase==='fury'?1:st.phase==='attack'?.6:st.fury?.5:.1;p.heat+=(want-p.heat)*Math.min(1,j.dt*4);
   const I=j.intro;
   if(I&&I.id===st.id){const t=j.now-I.start,q=t/C.Intro.Duration,walk=Math.max(0,Math.min(1,(t-1.1)/1.5)),s=I.side;
    p.z=29495;p.dir=s<0?'Left':'Right';p.visible=t>1.05;p.portal=t<3.1?I.portal:null;p.x=I.x-s*(1-walk)*168;p.y=I.y+(1-walk)*I.lift;p.depth=Math.min(1,walk*2.4);
    if(t<2.2)p.play('Move');else if(!I.up){I.up=true;p.play('Entrance',true);play('JackLowGrowl');}
    if(!I.step&&walk>.35){I.step=true;play('RiftPass');play('JackStep');}if(t>3.1&&!I.closed){I.closed=true;I.portal?.close();}p.heat=t>3.4?1:.2;
    const dark=C.Intro.Darken*Math.min(1,q/.12)*Math.min(1,Math.max(0,(1-q)/.2));j.shade.beginFill(0x05010a,dark).drawRect(-20000,-20000,40000,40000).endFill();
    if(t>2.4)j.nameCard((t-2.4)/(C.Intro.Duration-2.4));if(q>=1){j.intro=null;j.dropTitle();p.portal=null;}
   }else{p.portal=null;p.dir=st.direction;if(!st.dying)p.play(st.mode);}
   p.tick(j.dt);p.draw();
   if(p.mode==='Move'&&p.frame!==st.lastFrame&&p.frame%4===0)play('JackStep');st.lastFrame=p.frame;
   const idle=st.phase==='walk'&&!st.dying&&j.now>=st.introUntil;
   if(idle&&j.now-(st.breath||0)>6.5){st.breath=j.now;play('JackIdleBreath');}
   // visible cooldown: a ring at his feet fills toward the next summon; the last seconds pulse
   if(idle){
    const cx=p.x,cy=p.y,left=Math.max(0,st.nextSummon-j.now),f=1-Math.min(1,left/HS.CooldownMax),warn=left<=HS.WarningLead;
    gr.lineStyle(2,0x2a1020,.7).drawEllipse(cx,cy,52,17).lineStyle(3,warn?COL.amber:COL.blood,warn?.6+.4*Math.sin(j.now*12):.8);
    const steps=Math.max(2,Math.round(48*f));for(let k=0;k<=steps;k++){const t=-Math.PI/2+f*Math.PI*2*k/steps,x=cx+Math.cos(t)*52,y=cy+Math.sin(t)*17;k?gr.lineTo(x,y):gr.moveTo(x,y);}gr.lineStyle(0);
    if(warn&&!st.warned){st.warned=true;play('JackThreatGrowl');}
   }
   // planted sword: fire spreads over the ground in broken pixel rings while the pack rises
   if(st.phase==='summon'){const t=j.now-st.phaseStart-HS.Windup;if(t>0)for(let w=0;w<3;w++){const q=(t*.7+w/3)%1,r=30+q*190;for(let k=0;k<30;k++){if((k*7+w*3)%5<2)continue;const a=k/30*Math.PI*2+w,x=p.x+Math.cos(a)*r,y=p.y+Math.sin(a)*r*.42;gr.beginFill(k%3?COL.fire:COL.rift,.75*(1-q)).drawRect(Math.round(x/PX)*PX,Math.round(y/PX)*PX,PX*2,PX).endFill();}}}
  }
  if(j.fallen&&!j.fallen.story&&!j.fallen.pup.dead){const p=j.fallen.pup;p.heat=0;p.z=null;p.tint=0xffffff;p.tick(j.dt);p.draw();}
  for(const r of j.rifts)j.drawRift(r);
  for(const s of j.slashes){const q=(j.now-s.start)/s.dur,R=scene.__rift;if(!s.art){s.art=new PIXI.Sprite(PIXI.Texture.EMPTY);s.art.anchor.set(.5);s.art.zIndex=28490;layer().addChild(s.art);}
   const t=s.hit?R?.fireball('Burst',Math.min(.999,(j.now-s.start-s.dur)/.5)):R?.fireball('Fly',j.now*2.4);if(t)s.art.texture=t;s.art.scale.set(SC*(s.hit?.9:.75));s.art.rotation=s.hit?0:Math.atan2(s.ty-s.y,s.tx-s.x);const k=Math.min(1,q);s.art.position.set(s.x+(s.tx-s.x)*k,s.y+(s.ty-s.y)*k);}
  for(const r of j.staggers.values()){const [x,y]=scene.__freePlacement.center(r.tower),q=(r.until-j.now)/AT.Stagger;   // staggered tower: embers circle it, a bar counts down
   for(let k=0;k<8;k++){const a=j.now*5+k*Math.PI/4;ad.beginFill(k%2?COL.fire:COL.amber,.9).drawRect(Math.round((x+Math.cos(a)*26)/PX)*PX,Math.round((y-34+Math.sin(a)*8)/PX)*PX,PX*1.5,PX*1.5).endFill();}
   g.beginFill(0x12060a,.85).drawRect(x-20,y-64,40,7).endFill().beginFill(COL.fire,.95).drawRect(x-18,y-62,36*q,3).endFill();}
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
   else if(f.kind==='callout'){if(!f.text){f.text=new PIXI.Text((f.label||(Q?'SQUIRES':'TROOPS')+' SUMMONED  x')+f.count,{fontFamily:'Arial',fontSize:10,fontWeight:'bold',fill:0xffd0d6,stroke:0x2a0610,strokeThickness:3,letterSpacing:1});f.text.resolution=3;f.text.anchor.set(.5);j.stats.callouts=(j.stats.callouts||0)+1;j.lastCallout=f.text.text;f.text.zIndex=29650;scene.getLayer('').getRenderer().getRendererObject().addChild(f.text);}
    const a=Math.min(1,age/.15)*(q>.7?(1-q)/.3:1);f.text.alpha=a;f.text.scale.set((1+.4*Math.max(0,1-age*6))*1.2/Math.max(.2,scene.getLayer('').getCameraZoom()));f.text.position.set(f.x,f.y-10*q);if(age+.05>=f.life){f.text.destroy();f.text=null;return false;}}
   else if(f.kind==='flash'){ad.beginFill(COL.card,.7*(1-q)).drawCircle(f.x,f.y,f.size*.25*(1+q)).endFill();ad.lineStyle(2,COL.crimson,.8*(1-q)).drawEllipse(f.x,f.y+6,f.size*(.3+q),f.size*(.15+q*.5)).lineStyle(0);}
   else if(f.kind==='residue'){gr.beginFill(0x1a0608,.4*(1-q)).drawEllipse(f.x,f.y+12,30,12).endFill();gr.lineStyle(1,COL.ember,.5*(1-q)).drawEllipse(f.x,f.y+12,24+6*q,9+2*q).lineStyle(0);if(!paused&&Math.random()<.35*(1-q)){j.parts.push({x:f.x+(Math.random()-.5)*40,y:f.y+8+(Math.random()-.5)*12,vx:0,vy:-14-Math.random()*10,age:0,life:.8,size:1.2,color:COL.ember});}}
   return true;});
  // particles
  j.parts=j.parts.filter(p=>{p.age+=fdt;if(p.age>=p.life)return false;const q=p.age/p.life;
   if(p.seek){p.x+=(p.tx-p.x)*Math.min(1,fdt*7);p.y+=(p.ty-p.y)*Math.min(1,fdt*7);}else{p.x+=p.vx*fdt;p.y+=p.vy*fdt;p.vx*=.93;p.vy*=.93;}
   ad.beginFill(p.color,.9*(1-q)).drawCircle(p.x,p.y,p.size*(1-q*.4)).endFill();return true;});
 };
 j.dispose=()=>{for(const k of ['ground','g','add','shade','top'])if(j[k]&&!j[k].destroyed)j[k].destroy();j.dropTitle();if(j.fallen)j.fallen.pup.destroy();};
}
if(j){j.dt=gdjs.evtTools.runtimeScene.getElapsedTimeInSeconds(scene);j.now+=j.dt;j.update();}
