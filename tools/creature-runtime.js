// CHAPTER 2-5 CREATURES (user, 2026-12-11): 24 enemies that fill the Chapter 1 roles with the same stats and their own bodies.
// Data: scene variable CreatureConfig (tools/build-creatures.py from tools/creatures.json); stats live in EnemyTypes.
// A creature is a native Enemy (route, Health, hitbox, Gold, leaks). The Void Golem owner claims the type and hands ensure /
// beforeMove / setAnimation / beginDeath / postCombat / render to this owner, exactly as it does for the Card Archons, so there
// is no second movement, damage or death system. Each one is an invisible logical hitbox with a drawn rig: Idle, Move, Hit,
// Death and (elites) Skill frames in four directions, a chapter-coloured arrival, hit flash and cast effect.
// Elites cast the same Void Fortification as the Void Golem (VoidGolemConfig.Skill) under their chapter's own name and colours.
// NOVA WISP LIMIT: Nova Wisp may only appear in CreatureConfig.NovaWispLevels. Every spawn path ends in
// __novaWisp.ensure, which turns an unclaimed enemy into a Nova Wisp, so that one call is guarded here for every later level.
const scene=runtimeScene,sv=scene.getVariables();
let cr=scene.__creatures;
if(!cr&&sv.has('CreatureConfig')){
 const C=sv.get('CreatureConfig').toJSObject(),types=sv.get('EnemyTypes').toJSObject(),skill=sv.get('VoidGolemConfig').toJSObject().Skill,hex=s=>parseInt(String(s).replace('#',''),16),IM=scene.getGame().getImageManager();
 cr=scene.__creatures={config:C,actors:new Map(),textures:new Map(),parts:[],fx:[],stats:{appeared:0,casts:0,releases:0,deaths:0,hits:0,novaBlocked:0}};
 const own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k),typeOf=e=>e.getVariables().get('EnemyType').getAsString(),golem=()=>scene.__voidGolem,play=key=>scene.__audio?.play(key);
 for(const c of Object.values(C.Chapters)){c.glow=hex(c.Glow);c.accent=hex(c.Accent);c.deep=hex(c.Deep);}
 cr.is=type=>own(C.Types,type);
 cr.has=e=>cr.is(typeOf(e));
 cr.claims=cr.has;
 cr.chapterOf=type=>C.Chapters[String(C.Types[type]?.Chapter)]||null;
 cr.isElite=e=>types[typeOf(e)]?.Classification==='Elite';
 // ---------------------------------------------------------------- Nova Wisp level limit
 cr.level=()=>scene.__campaignRun?.level||null;
 cr.novaAllowed=()=>{const l=cr.level();return !l||C.NovaWispLevels.includes(l.Id);};
 cr.defaultEnemy=()=>cr.novaAllowed()?C.NovaWisp:cr.level().DefaultEnemy;
 cr.spawnType=type=>{if(type!==C.NovaWisp||cr.novaAllowed())return type;cr.stats.novaBlocked++;return cr.defaultEnemy();};
 cr.convert=e=>{
  const type=cr.spawnType(C.NovaWisp),s=types[type],v=e.getVariables(),h=e.getBehavior('Health');v.get('EnemyType').setString(type);v.get('EnemyName').setString(s.Name);
  v.get('Armor').setNumber(s.Armor);v.get('MoveSpeed').setNumber(s.Speed);v.get('AnimationReferenceSpeed').setNumber(s.Speed);v.get('GoldReward').setNumber(s.Reward);
  h.SetMaxHealth(s.HP);h.SetHealth(s.HP);h.SetFlatDamageReduction(s.Armor);h.SetPercentDamageReduction(0);
 };
 const ensureNova=scene.__novaWisp.ensure;
 scene.__novaWisp.ensure=function(e){
  if(!cr.novaAllowed()&&!golem()?.has(e)&&!scene.__voidCommon?.has(typeOf(e))&&typeOf(e)!=='VoidHound')cr.convert(e);
  return ensureNova.call(this,e);
 };
 // ---------------------------------------------------------------- native enemy owner
 const place=(e,L)=>{const cx=e.getCenterXInScene(),cy=e.getCenterYInScene();e.setWidth(L);e.setHeight(L);e.setPosition(cx-L/2,cy-L/2);};
 cr.ensure=e=>{
  if(e.__creatureUid===e.getUniqueId())return e.__creatureState;
  const id=e.getUniqueId(),v=e.getVariables(),type=typeOf(e),cfg=C.Types[type],now=golem().frameTime,elite=cr.isElite(e);
  e.setAnimationName(type+'Idle_Down');place(e,cfg.Logical);e.setAngle(0);e.flipX(false);e.setOpacity(0);
  v.get('EnemyName').setString(types[type].Name);v.get('RewardPaid').setBoolean(false);v.get('Facing').setString(v.get('Facing').getAsString()||'Right');v.get('EnemyState').setString('Moving');v.get('IsCasting').setBoolean(false);
  const st=e.__creatureState={id,type,cfg,elite,born:now,mode:'Move',modeStart:now,phase:(id*.618)%1,direction:v.get('Facing').getAsString(),dying:false,deathStart:0,hitUntil:0,lastHP:e.getBehavior('Health').Health(),
   casting:false,castStart:0,nextCast:now+skill.Cooldown,applied:false,castCount:0,releaseCount:0};
  if(elite){v.get('SkillCooldown').setNumber(skill.Cooldown);v.get('SkillCastTimer').setNumber(0);v.get('SkillAppliedThisCast').setBoolean(false);}
  e.__creatureUid=id;cr.actors.set(id,e);const cleanup=()=>{golem().fort.remove(e);cr.actors.delete(id);e.unregisterDestroyCallback(cleanup);};e.registerDestroyCallback(cleanup);
  golem().fort.ensure(e);cr.stats.appeared++;const ch=cr.chapterOf(type);cr.fx.push({kind:'appear',e,id,ch,start:now,life:C.AppearDuration+.25,size:elite?34:20});play('CreatureAppear_'+ch.Key);return st;
 };
 cr.setAnimation=(e,requested)=>{
  const st=cr.ensure(e),now=golem().frameTime,mode=st.dying?'Death':st.casting?'Skill':now<st.hitUntil?'Hit':(requested||'').includes('Move')?'Move':'Idle';
  if(st.mode!==mode){st.mode=mode;st.modeStart=now;}st.direction=st.casting?st.facing:e.getVariables().get('Facing').getAsString()||'Right';
 };
 cr.beforeMove=e=>{
  const st=cr.ensure(e),v=e.getVariables(),now=golem().frameTime;
  if(v.get('PathFinished').getAsBoolean()||v.get('Waypoint').getAsNumber()>=sv.get('MonsterPathPointCount').getAsNumber()){
   st.casting=false;v.get('IsCasting').setBoolean(false);v.get('EnemyState').setString('ReachedBase');v.get('PathFinished').setBoolean(true);golem().fort.remove(e);return false;}
  if(sv.get('GameOver').getAsBoolean()||st.dying)return false;
  if(st.elite){
   if(!st.casting&&now+1e-8>=st.nextCast){
    Object.assign(st,{casting:true,castStart:now,nextCast:now+skill.Cooldown,applied:false,facing:v.get('Facing').getAsString()||'Right',x:e.getX(),y:e.getY(),waypoint:v.get('Waypoint').getAsNumber()});st.castCount++;cr.stats.casts++;
    v.get('IsCasting').setBoolean(true);v.get('EnemyState').setString('Casting');v.get('SkillAppliedThisCast').setBoolean(false);const ch=cr.chapterOf(st.type);cr.fx.push({kind:'cast',e,id:st.id,ch,start:now,life:skill.CastDuration+.5,size:44});play('CreatureCast_'+ch.Key);}
   v.get('SkillCooldown').setNumber(Math.max(0,st.nextCast-now));
   if(st.casting){e.setPosition(st.x,st.y);v.get('Waypoint').setNumber(st.waypoint);v.get('Facing').setString(st.facing);v.get('IsMoving').setBoolean(false);v.get('SkillCastTimer').setNumber(now-st.castStart);cr.setAnimation(e,'Skill');return false;}
  }
  v.get('EnemyState').setString('Moving');return true;
 };
 cr.beginDeath=e=>{
  const st=cr.ensure(e);if(st.dying)return;st.dying=true;st.deathStart=golem().frameTime;st.casting=false;st.hitUntil=0;cr.stats.deaths++;
  const v=e.getVariables();v.get('IsCasting').setBoolean(false);v.get('EnemyState').setString('Dying');v.get('IsMoving').setBoolean(false);golem().fort.remove(e);cr.setAnimation(e,'Death');
 };
 cr.deathSound=e=>(cr.isElite(e)?'CreatureEliteDeath_':'CreatureDeath_')+cr.chapterOf(typeOf(e)).Key;
 cr.postCombat=()=>{
  const now=golem().frameTime;                                                // damage resolves first: a lethal hit cancels the cast
  for(const e of cr.actors.values()){
   const st=e.__creatureState,v=e.getVariables();if(!st.casting||st.dying||e.getBehavior('Health').IsDead())continue;const t=now-st.castStart;v.get('SkillCastTimer').setNumber(t);
   if(!st.applied&&t+1e-8>=skill.ReleaseTime){
    st.applied=true;st.releaseTargets=golem().fort.apply(e);st.releaseCount++;cr.stats.releases++;v.get('SkillAppliedThisCast').setBoolean(true);const ch=cr.chapterOf(st.type);
    for(const p of golem().fort.pulses.values())if(p.casterId===st.id)p.object.setColor([ch.glow>>16,(ch.glow>>8)&255,ch.glow&255].join(';'));
    cr.fx.push({kind:'release',x:e.getCenterXInScene(),y:e.getCenterYInScene()+st.cfg.Ground,ch,start:now,life:.7,size:skill.Radius});}
   if(t+1e-8>=skill.CastDuration){st.casting=false;v.get('IsCasting').setBoolean(false);v.get('EnemyState').setString('Moving');cr.setAnimation(e,'Idle');}
  }
 };
 // ---------------------------------------------------------------- drawing
 // Sheets are named only in CreatureConfig, so GDevelop does not preload them: load this mission's creatures when it starts.
 cr.base=img=>scene.__enemyVariant?scene.__enemyVariant.texture(img):IM.getPIXITexture(img);
 cr.preload=()=>{const l=cr.level();if(!l||cr.preloaded===l.Id)return;cr.preloaded=l.Id;for(const t of new Set((l.Waves||[]).flatMap(w=>Object.keys(w.Enemies||{}))))if(cr.is(t))for(const view of Object.values(C.Types[t].Views))cr.base(view.Image);};
 cr.texture=(type,dir,mode,frame)=>{
  const key=type+dir+mode+frame;if(cr.textures.has(key))return cr.textures.get(key);const cfg=C.Types[type],view=cfg.Views[dir],base=cr.base(view.Image);if(!base?.valid)return null;
  const t=new PIXI.Texture(base.baseTexture,new PIXI.Rectangle(frame*view.CellWidth,C.Rows.indexOf(mode)*view.CellHeight,view.CellWidth,view.CellHeight));cr.textures.set(key,t);return t;
 };
 cr.rig=e=>{
  let rig=e.__creatureRig;const id=e.getUniqueId();
  if(!rig||rig.id!==id||rig.container.destroyed){
   if(rig&&!rig.container.destroyed)rig.container.destroy({children:true,texture:false,baseTexture:false});
   const container=new PIXI.Container(),shadow=new PIXI.Graphics(),body=new PIXI.Sprite();container.addChild(shadow,body);rig=e.__creatureRig={id,container,shadow,body};const st=e.__creatureState;
   shadow.beginFill(0x000000,.3).drawEllipse(0,st.cfg.Ground,Math.max(12,st.cfg.Width*.36),Math.max(4.5,st.cfg.Width*.13)).endFill();
   const cleanup=()=>{if(!container.destroyed)container.destroy({children:true,texture:false,baseTexture:false});e.unregisterDestroyCallback(cleanup);};e.registerDestroyCallback(cleanup);
  }
  const layer=scene.getLayer(e.getLayer()).getRenderer().getRendererObject();if(rig.container.parent!==layer){layer.sortableChildren=true;layer.addChild(rig.container);}
  rig.container.zIndex=e.getZOrder()+.25;rig.container.position.set(e.getCenterXInScene(),e.getCenterYInScene());rig.container.scale.set(scene.__worldStyle?.enemyVisualMultiplier||1);rig.container.visible=!e.isHidden();return rig;
 };
 cr.gfx=()=>{
  if(cr.ground&&!cr.ground.destroyed)return;const root=scene.getLayer('').getRenderer().getRendererObject();root.sortableChildren=true;
  cr.ground=new PIXI.Graphics();cr.ground.zIndex=6;cr.add=new PIXI.Graphics();cr.add.blendMode=PIXI.BLEND_MODES.ADD;cr.add.zIndex=28400;root.addChild(cr.ground,cr.add);
 };
 const square=(g,x,y,s,color,a)=>g.beginFill(color,a).drawRect(x-s,y-s,s*2,s*2).endFill();   // square motes match the pixel art
 cr.mote=(x,y,ch,up,spread)=>{if(cr.parts.length<260)cr.parts.push({x:x+(Math.random()-.5)*spread,y:y+(Math.random()-.5)*spread*.4,vx:(Math.random()-.5)*12,vy:-up*(.5+Math.random()*.8),age:0,life:.45+Math.random()*.45,size:.75+Math.random()*.9,color:Math.random()<.3?ch.accent:ch.glow});};
 cr.render=()=>{
  cr.preload();cr.gfx();const now=golem().frameTime,paused=sv.get('CampaignCombatPaused').getAsBoolean()||(sv.has('PauseActive')&&sv.get('PauseActive').getAsBoolean()),dt=paused?0:Math.min(.05,gdjs.evtTools.runtimeScene.getElapsedTimeInSeconds(scene));
  const g=cr.ground.clear(),ad=cr.add.clear();
  for(const e of [...cr.actors.values()]){
   const st=e.__creatureState,cfg=st.cfg,D=cfg.Durations,hp=e.getBehavior('Health').Health(),ch=cr.chapterOf(st.type);
   if(hp<st.lastHP&&hp>0){if(now>=st.hitUntil)st.hitStart=now;st.hitUntil=now+D.Hit;cr.stats.hits++;play('CreatureHit_'+ch.Key);}st.lastHP=hp;
   if(st.dying&&now-st.deathStart+1e-8>=D.Death){e.deleteFromScene();continue;}
   if(!st.dying)cr.setAnimation(e,e.getVariables().get('IsMoving').getAsBoolean()?'Move':'Idle');
   const mode=st.mode,n=cfg.Frames[mode];let frame;
   if(mode==='Idle'||mode==='Move'){const rate=mode==='Move'?e.getVariables().get('MoveSpeed').getAsNumber()*(scene.__gravity?.speed(e)??1)/types[st.type].Speed:1;st.phase=(st.phase+dt*rate/D[mode])%1;frame=Math.floor(st.phase*n);}
   else{const start=mode==='Death'?st.deathStart:mode==='Skill'?st.castStart:st.hitStart||now,span=mode==='Death'?D.Death*.7:mode==='Skill'?skill.CastDuration:D.Hit;frame=Math.floor((now-start)/span*n);}
   frame=Math.max(0,Math.min(n-1,frame));st.frame=frame;e.setOpacity(0);
   const rig=cr.rig(e),view=cfg.Views[st.direction]||cfg.Views.Right,tex=cr.texture(st.type,st.direction,mode,frame),q=Math.min(1,(now-st.born)/C.AppearDuration),ease=1-(1-q)*(1-q),fade=st.dying?Math.max(0,1-Math.max(0,now-st.deathStart-D.Death*.55)/(D.Death*.45)):1;
   rig.ready=!!tex;if(tex){rig.body.texture=tex;rig.body.anchor.set(view.Anchor[0],view.Anchor[1]);}rig.body.visible=!!tex;
   const s=1/C.SheetScale*(.72+.28*ease);rig.body.scale.set(s);rig.body.position.set(0,cfg.Ground);rig.body.alpha=ease*fade;rig.shadow.alpha=ease*fade;
   rig.body.tint=now<st.hitUntil?scene.__enemyVariant?.hitTint(st.type)??0xffd0d0:q<1?ch.glow:0xffffff;
   if(st.casting&&!paused)for(let k=0;k<2;k++)cr.mote(e.getCenterXInScene(),e.getCenterYInScene()+cfg.Ground,ch,70,64);
  }
  cr.fx=cr.fx.filter(f=>{
   const t=now-f.start;if(t>=f.life||f.e&&f.e.getUniqueId()!==f.id)return false;const q=t/f.life,x=f.e?f.e.getCenterXInScene():f.x,y=f.e?f.e.getCenterYInScene()+(f.e.__creatureState?.cfg.Ground||0):f.y,{glow,accent}=f.ch;
   if(f.kind==='appear'){const r=f.size*(1.25-.5*q),a=Math.sin(Math.PI*q);g.lineStyle(1.5,glow,.8*a).beginFill(glow,.16*a).drawEllipse(x,y,r,r*.42).endFill().lineStyle(1.5,accent,.6*a).drawEllipse(x,y,r*.62,r*.26).lineStyle(0);if(!paused&&Math.random()<.7)cr.mote(x,y,f.ch,46,f.size*1.6);}
   else if(f.kind==='cast'){const r=f.size,a=Math.min(1,t/.2)*(1-Math.max(0,q-.7)/.3),spin=now*1.5;g.lineStyle(2,glow,.85*a).beginFill(glow,.1*a).drawEllipse(x,y,r,r*.44).endFill().lineStyle(1.5,accent,.8*a).drawEllipse(x,y,r*.74,r*.33).lineStyle(0);
    for(let k=0;k<8;k++){const u=spin+k*Math.PI/4;square(ad,x+Math.cos(u)*r*.87,y+Math.sin(u)*r*.385,k%2?1.5:2.25,k%2?accent:glow,.9*a);}}
   else{const r=f.size*(1-(1-q)*(1-q)),a=1-q;g.lineStyle(3*a+.5,glow,.8*a).drawEllipse(x,y,r,r*.5).lineStyle(1.5,accent,.6*a).drawEllipse(x,y,r*.86,r*.43).lineStyle(0);for(let k=0;k<16;k++){const u=k*Math.PI/8;square(ad,x+Math.cos(u)*r*.93,y+Math.sin(u)*r*.465,1.5,k%2?accent:glow,.9*a);}}
   return true;});
  cr.parts=cr.parts.filter(p=>{p.age+=dt;if(p.age>=p.life)return false;p.x+=p.vx*dt;p.y+=p.vy*dt;const a=1-p.age/p.life;square(ad,p.x,p.y,p.size,p.color,.9*a);return true;});
 };
 // ---------------------------------------------------------------- Archive roster: which enemies a chapter really uses
 // Derived from the campaign itself (waves, boss, summoned troops), so the Archive never lists an enemy that cannot be met.
 const campaign=scene.getGame().__campaign?.config,order=C.RoleOrder,refOf=t=>C.Types[t]?.Reference||t;
 cr.role=id=>types[id]?.Classification==='Boss'?'Boss':types[id]?.Classification==='Summoned'?'Summoned':C.Roles[refOf(id)]||'';
 cr.roster=campaign?campaign.Chapters.map(chapter=>{
  const met=new Map();for(const l of campaign.Levels)if(l.Chapter===chapter.Id)for(const w of l.Waves)for(const t of Object.keys(w.Enemies))if(!met.has(t))met.set(t,l.Id);
  const ids=[...met.keys()].sort((a,b)=>order.indexOf(refOf(a))-order.indexOf(refOf(b))),summoned=Object.keys(types).filter(t=>types[t].DiscoverOn==='Summon'&&new RegExp('^STAGE '+chapter.Id+'-').test(types[t].FirstAppearance||'')),boss=chapter.Boss.Type&&types[chapter.Boss.Type]?[chapter.Boss.Type]:[];
  return{chapter:chapter.Id,name:C.Archive[chapter.Id].Name,glow:hex(C.Archive[chapter.Id].Glow),ids:[...ids,...summoned,...boss],first:Object.fromEntries(met)};
 }):null;
 // The stats an enemy really has in battle: base value x the wave's HP / speed scale (tools/campaign-game-runtime.js spawned()),
 // boss values from the chapter, Gold from the mission. Lowest and highest in the mission being played when the
 // enemy is in it, over the whole campaign otherwise (`mission` is null then); `now` = the wave in play, when it is in it.
 cr.combat=id=>cr.battleStats(id,scene.__campaignRun?.level.Id)||cr.battleStats(id);
 cr.battleStats=(id,only)=>{
  const t=types[id];if(!campaign||!t)return null;const run=scene.__campaignRun,chapter=campaign.Chapters.find(c=>c.Boss?.Type===id);
  if(chapter)return{HP:[chapter.Boss.HP,chapter.Boss.HP],Speed:[chapter.Boss.Speed,chapter.Boss.Speed],Armor:chapter.Boss.Armor,Reward:[chapter.Boss.Reward,chapter.Boss.Reward],mission:null,now:null};
  const summoned=t.Classification==='Summoned',outpost=sv.has('OutpostConfig')?sv.get('OutpostConfig').toJSObject().Levels||{}:{},hp=[],speed=[],gold=[];let now=null;
  const add=(level,spec)=>{const r={HP:Math.ceil(t.HP*spec.HealthScale),Speed:t.Speed*spec.SpeedScale,Reward:summoned?t.Reward:level.EnemyRewards?.[id]??t.Reward};hp.push(r.HP);speed.push(r.Speed);gold.push(r.Reward);return r;};
  for(const level of campaign.Levels){
   if(only&&level.Id!==only)continue;
   if(summoned){if(level.Boss&&new RegExp('^STAGE '+level.Id+'\\b').test(t.FirstAppearance||''))add(level,level.Waves.at(-1));continue;}
   const phases=level.Survival&&outpost[level.Id]?.Phases;
   if(phases){for(const p of phases)if(p.Pattern.includes(id))add(level,p);continue;}
   for(const w of level.Waves)if(w.Enemies[id]||w.Boss&&id==='VoidHound'&&campaign.Chapters.find(c=>c.Id===level.Chapter)?.Boss.Type==='Jack'){const r=add(level,w);if(run?.level.Id===level.Id&&w.Number===sv.get('Wave').getAsNumber())now={wave:w.Number,...r};}
  }
  if(!hp.length)return null;const span=l=>[Math.min(...l),Math.max(...l)];return{HP:span(hp),Speed:span(speed),Armor:t.Armor,Reward:span(gold),mission:only||null,now};
 };
 cr.dispose=()=>{for(const t of cr.textures.values())t.destroy(false);cr.textures.clear();for(const k of ['ground','add'])if(cr[k]&&!cr[k].destroyed)cr[k].destroy();};
 if(!gdjs.__creatureCallbacks){gdjs.__creatureCallbacks=true;gdjs.callbacksRuntimeSceneUnloading.push(s=>s.__creatures?.dispose());}
}
