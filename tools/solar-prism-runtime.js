// Solar Prism: continuous solar beam tower. Damage is applied on a fixed timestep of scene (game) time,
// so frame rate, pause, 2x speed and Tactical Fusion slow-down all scale it exactly like other towers.
// Beams, flares and rig animation are PIXI display objects owned per tower: no per-tick GDevelop objects.
const scene=runtimeScene,sv=scene.getVariables(),game=scene.getGame(),get=n=>scene.getObjects(n);
if(!scene.__solarPrism){
 const config=sv.get('SolarPrismConfig').toJSObject(),D2R=Math.PI/180;
 const sp=scene.__solarPrism={config,time:0,acc:0,rigs:new Map(),textures:new Map(),bursts:[],ghosts:[],firing:0,lastAdvance:0,loop:null,disposed:false,
  metrics:{ticks:0,primaryHits:0,secondaryHits:0,damage:0,charges:0,hops:0,beamStarts:0,beamStops:0,splits:0,overcharges:0,sears:0,maxSecondaries:0,maxTicksInFrame:0,loopStarts:0,loopStops:0,upgrades:0,destructions:0}};
 sp.valid=(a,b)=>Number.isInteger(a)&&Number.isInteger(b)&&a>=0&&b>=0&&a<=config.MaxLevel&&b<=config.MaxLevel&&!(a>=3&&b>=3);
 sp.isFusion=()=>false;
 sp.stats=(a,b)=>{
  if(!sp.valid(a,b))return null;const dps=config.BaseDPS*config.DamageMultiplier1[a]*config.DamageMultiplier2[b];
  return{DPS:dps,Damage:dps*config.TickSeconds,AttackRange:config.BaseRange*config.RangeMultiplier1[a],AttackInterval:config.TickSeconds,ProjectileSpeed:0,
   RampPerSecond:config.RampPerSecond[a],RampMax:config.RampMax[a],ArmorSear:config.ArmorSear[a],Responsiveness:config.Responsiveness2[b],QuickHop:!!config.QuickHop2[b],
   Secondaries:config.SecondaryBeams[b],SecondaryRatio:config.SecondaryRatio[b],Overcharged:a>=5,Path1:a,Path2:b,Emitter:config.EmitterOffset[a>=2?1:0]};
 };
 sp.play=key=>scene.__audio?.play(key);
 sp.texture=path=>{if(!sp.textures.has(path))sp.textures.set(path,game.getImageManager().getPIXITexture(path));return sp.textures.get(path);};
 sp.effect=name=>sp.texture(config.Effects[name]);
 sp.alive=e=>!!e&&(sp.liveSet?sp.liveSet.has(e):get('Enemy').includes(e))&&!e.getBehavior('Health').IsDead()&&!e.getVariables().get('PathFinished').getAsBoolean();
 sp.apply=tower=>{
  if(!get('SolarPrismTower').includes(tower))return false;const v=tower.getVariables(),a=v.get('Path1Level').getAsNumber(),b=v.get('Path2Level').getAsNumber(),s=sp.stats(a,b);if(!s)return false;
  for(const key of ['Damage','AttackRange','AttackInterval','ProjectileSpeed'])v.get(key).setNumber(s[key]);
  v.get('CurrentDamage').setNumber(s.Damage);v.get('CurrentRange').setNumber(s.AttackRange);v.get('CurrentAttackInterval').setNumber(s.AttackInterval);v.get('CurrentProjectileSpeed').setNumber(0);
  v.get('BeamDPS').setNumber(s.DPS);v.get('VisualKey').setString(a+'_'+b);tower.setAnimationName(a+'_'+b);tower.setWidth(64);tower.setHeight(64);
  const [x,y]=scene.__freePlacement.center(tower);tower.setPosition(x-32,y-32);tower.setOpacity(0);tower.__spStats=s;return true;
 };
 sp.upgrade=(tower,path)=>{
  if(!get('SolarPrismTower').includes(tower)||![1,2].includes(path)||sv.get('IndexBlocksInput').getAsBoolean()||scene.__fusion?.active)return false;
  const v=tower.getVariables(),a=v.get('Path1Level').getAsNumber(),b=v.get('Path2Level').getAsNumber(),level=path===1?a:b,other=path===1?b:a;
  if(!sp.valid(a,b)||level>=config.MaxLevel||level+1>=3&&other>=3)return false;
  const cost=config.Paths[path-1].Upgrades[level].Cost;if(sv.get('Money').getAsNumber()<cost)return false;
  sv.get('Money').sub(cost);v.get(path===1?'Path1Level':'Path2Level').setNumber(level+1);v.get('TotalInvestment').add(cost);sp.apply(tower);sp.metrics.upgrades++;return true;
 };
 // FIRST = furthest along the route: cumulative length to the next waypoint minus the distance still to cover.
 sp.progressFn=()=>{
  const path=sv.get('MonsterPathPoints').toJSObject(),cum=[0];for(let i=1;i<path.length;i++)cum.push(cum[i-1]+Math.hypot(path[i].X-path[i-1].X,path[i].Y-path[i-1].Y));
  return e=>{const w=Math.max(0,Math.min(path.length-1,e.getVariables().get('Waypoint').getAsNumber())),p=path[w];return p?cum[w]-Math.hypot(p.X-e.getCenterXInScene(),p.Y-e.getCenterYInScene()):0;};
 };
 sp.inRange=(e,x,y,range)=>Math.hypot(e.getCenterXInScene()-x,e.getCenterYInScene()-y)<=range;
 sp.state=t=>{if(t.__sp?.id!==t.getUniqueId())t.__sp={id:t.getUniqueId(),phase:'Idle',target:null,targetId:0,charge:0,held:0,facing:-90,sway:0,secondaries:[],secondaryWait:0,lastEnd:-10,lostWhileFiring:false,overcharged:false,beam:null,fade:null,splitSince:-1};return t.__sp;};
 // Native Health damage with armor applied per second of contact, not per tick: flat armor would otherwise
 // erase small beam ticks. ArmorPerSecond=1 removes `armor` DPS, close to what armor costs Star Cannon per second.
 sp.deal=(tower,enemy,raw,sear)=>{
  const h=enemy.getBehavior('Health');if(h.IsDead()||!(raw>0))return 0;
  raw*=scene.__gravity?.damage(enemy)??1;   // Gravity vulnerability: once per beam tick
  const armor=Math.max(0,h.FlatDamageReduction())*(1-sear),royal=scene.__queen?.reduction(enemy)||0,amount=Math.max(config.MinimumDPS*config.TickSeconds,raw*(1-royal)-armor*config.ArmorPerSecond*config.TickSeconds);if(royal&&scene.__queen)scene.__queen.stats.reduced++;
  const before=Math.max(0,h.Health());h.Hit(amount,false,false);const actual=Math.max(0,before-Math.max(0,h.Health()));
  if(get('SolarPrismTower').includes(tower))tower.getVariables().get('DamageDealt').add(actual);sp.metrics.damage+=actual;scene.__hitNumbers?.add(enemy,actual,tower,'stack');return actual;
 };
 sp.endBeam=(t,s,reason)=>{
  if(s.phase==='Firing'){sp.metrics.beamStops++;sp.play('SolarPrismBeamStop');s.fade={age:0,beam:s.beam,reason};}
  s.phase='Idle';s.lastEnd=sp.time;s.secondaries=[];s.held=0;s.overcharged=false;s.splitSince=-1;
 };
 sp.tick=()=>{
  if(sp.disposed||sv.get('GameOver').getAsBoolean())return;
  const dt=Math.min(.2,Math.max(0,scene.getTimeManager().getElapsedTime()/1000));sp.time+=dt;if(dt>0)sp.lastAdvance=performance.now();
  const all=get('Enemy');sp.liveSet=new Set(all);const enemies=all.filter(sp.alive),progress=sp.progressFn(),order=enemies.map(e=>[e,progress(e)]).sort((a,b)=>b[1]-a[1]).map(p=>p[0]);
  sp.acc=Math.min(sp.acc+dt,config.TickSeconds*config.MaxTicksPerFrame);let ticks=0;while(sp.acc>=config.TickSeconds-1e-9){sp.acc-=config.TickSeconds;ticks++;}
  sp.metrics.ticks+=ticks;sp.metrics.maxTicksInFrame=Math.max(sp.metrics.maxTicksInFrame,ticks);let firing=0;
  for(const t of get('SolarPrismTower')){
   const v=t.getVariables(),s=sp.state(t);
   if(t.__spLifetime!==t.getUniqueId()){t.__spLifetime=t.getUniqueId();if(v.get('TotalInvestment').getAsNumber()<=0)v.get('TotalInvestment').setNumber(v.get('PurchasePrice').getAsNumber()||config.Cost);sp.apply(t);}
   const st=t.__spStats||(sp.apply(t),t.__spStats);if(!st)continue;const [x,y]=scene.__freePlacement.center(t),range=st.AttackRange;
   if(scene.__king?.stunned(t)||scene.__ace?.frozen(t)){if(s.target){sp.endBeam(t,s,'stunned');s.target=null;s.targetId=0;}v.get('BeamPhase').setString(s.phase);continue;} // Root Binding: the beam drops, no new target
   if(s.target&&!(s.target.getUniqueId()===s.targetId&&sp.alive(s.target)&&sp.inRange(s.target,x,y,range))){s.lostWhileFiring=s.phase==='Firing';sp.endBeam(t,s,'lost');s.target=null;s.targetId=0;}
   if(!s.target){
    const next=order.find(e=>sp.inRange(e,x,y,range));
    if(next){
     const hop=st.QuickHop&&s.lostWhileFiring&&sp.time-s.lastEnd<.5;s.target=next;s.targetId=next.getUniqueId();s.phase='Charging';s.held=0;s.overcharged=false;
     s.charge=(hop?config.HopChargeSeconds:config.ChargeSeconds)/st.Responsiveness;if(hop){sp.metrics.hops++;sp.play('SolarPrismRetarget');}else{sp.metrics.charges++;sp.play('SolarPrismCharge');}
    }
    s.lostWhileFiring=false;
   }
   v.get('BeamPhase').setString(s.phase);v.get('RampBonus').setNumber(0);
   if(!s.target){s.secondaries=[];continue;}
   const tx=s.target.getCenterXInScene(),ty=s.target.getCenterYInScene(),want=Math.atan2(ty-y,tx-x)/D2R,diff=(want-s.facing+540)%360-180,turn=config.AimDegreesPerSecond*st.Responsiveness*dt;
   s.facing+=Math.max(-turn,Math.min(turn,diff));const aligned=Math.abs((want-s.facing+540)%360-180)<=config.AimToleranceDegrees;
   if(s.phase==='Charging'&&aligned){s.charge-=dt;if(s.charge<=0){s.phase='Firing';s.held=0;sp.metrics.beamStarts++;sp.play('SolarPrismBeamStart');
    if(st.ArmorSear>0&&s.target.getBehavior('Health').FlatDamageReduction()>0){sp.metrics.sears++;sp.play('SolarPrismSear');}}}
   if(s.phase!=='Firing'){v.get('BeamPhase').setString(s.phase);continue;}
   firing++;s.held+=dt;const ramp=Math.min(st.RampMax,st.RampPerSecond*s.held);v.get('RampBonus').setNumber(ramp);v.get('BeamPhase').setString('Firing');
   if(st.RampMax>0&&ramp>=st.RampMax-1e-9&&!s.overcharged){s.overcharged=true;sp.metrics.overcharges++;if(st.Overcharged)sp.play('SolarPrismOvercharge');}
   // Split beams: sticky while valid, refilled in FIRST order; they never replace or pause the primary.
   s.secondaries=s.secondaries.filter(r=>r.enemy.getUniqueId()===r.id&&sp.alive(r.enemy)&&r.enemy!==s.target&&sp.inRange(r.enemy,x,y,range));
   if(s.secondaries.length<st.Secondaries){
    if(st.QuickHop||sp.time>=s.secondaryWait){const used=new Set([s.target,...s.secondaries.map(r=>r.enemy)]);let added=0;
     for(const e of order){if(s.secondaries.length>=st.Secondaries)break;if(!used.has(e)&&sp.inRange(e,x,y,range)){s.secondaries.push({enemy:e,id:e.getUniqueId(),born:sp.time});added++;}}
     if(added){sp.metrics.splits+=added;sp.play('SolarPrismSplit');}
     if(s.secondaries.length<st.Secondaries)s.secondaryWait=sp.time+config.SecondaryReacquireSeconds;
    }
   }else s.secondaryWait=sp.time+config.SecondaryReacquireSeconds;
   sp.metrics.maxSecondaries=Math.max(sp.metrics.maxSecondaries,s.secondaries.length);
   const tk=scene.__ace?scene.__ace.ticks(t,ticks):ticks;   // Hailstorm: fewer beam ticks, same damage per tick
   for(let k=0;k<tk;k++){
    if(!sp.alive(s.target))break;sp.deal(t,s.target,st.Damage*(1+ramp),st.ArmorSear);sp.metrics.primaryHits++;
    for(const r of s.secondaries)if(sp.alive(r.enemy)){sp.deal(t,r.enemy,st.Damage*st.SecondaryRatio,st.ArmorSear);sp.metrics.secondaryHits++;}
   }
  }
  sp.firing=firing;sp.liveSet=null;
 };
 // ---- presentation -------------------------------------------------------------------------------------
 sp.scaleOf=()=>64*config.RenderScale/config.TextureSize;
 sp.sprite=(tex,parent,additive=false,anchor=.5)=>{const s=new PIXI.Sprite(tex);s.anchor.set(anchor);if(additive)s.blendMode=PIXI.BLEND_MODES.ADD;parent.addChild(s);return s;};
 sp.strip=(name,parent)=>{const tex=sp.effect(name),s=new PIXI.TilingSprite(tex,tex.width,tex.height);s.anchor.set(0,.5);s.blendMode=PIXI.BLEND_MODES.ADD;parent.addChild(s);return s;};
 sp.burst=(name,x,y,size0,size1,life,alpha,tint=0xffffff,parent)=>{
  const target=parent||sp.layerRoot();if(!target)return;const s=sp.sprite(sp.effect(name),target,true);s.tint=tint;s.zIndex=15004;s.position.set(x,y);
  sp.bursts.push({s,age:0,life,size0,size1,alpha});if(sp.bursts.length>96){const old=sp.bursts.shift();old.s.destroy();}
 };
 sp.layerRoot=()=>scene.getLayer('').getRenderer().getRendererObject();
 sp.emitter=(t,s)=>{const [x,y]=scene.__freePlacement.center(t),st=t.__spStats,d=(st?.Emitter||config.EmitterOffset[0])*sp.scaleOf(),a=s.facing*D2R;return[x+Math.cos(a)*d,y+Math.sin(a)*d];};
 sp.rig=tower=>{
  const id=tower.getUniqueId(),key=tower.getVariables().get('VisualKey').getAsString();let r=sp.rigs.get(id);
  if(!r){
   const root=new PIXI.Container(),fx=new PIXI.Container();fx.sortableChildren=false;
   const base=sp.sprite(PIXI.Texture.EMPTY,root),shadow=sp.sprite(PIXI.Texture.EMPTY,root),head=sp.sprite(PIXI.Texture.EMPTY,root);shadow.tint=0x080414;shadow.alpha=.4;shadow.position.set(4,6);
   const glow=sp.strip('SP_BeamGlow',fx),core=sp.strip('SP_BeamCore',fx),over=sp.strip('SP_BeamOvercharge',fx),impact=sp.sprite(sp.effect('SP_ImpactFlare'),fx,true),sear=sp.sprite(sp.effect('SP_SearEmbers'),fx,true),
    muzzle=sp.sprite(sp.effect('SP_MuzzleFlare'),fx,true),charge=sp.sprite(sp.effect('SP_ChargeOrb'),fx,true);
   const splits=[...Array(config.MaxSecondaryBeams)].map(()=>({beam:sp.strip('SP_BeamRefract',fx),impact:sp.sprite(sp.effect('SP_ImpactFlare'),fx,true)}));
   for(const s of splits)s.impact.tint=0xd2bcff;
   r={id,tower,root,fx,base,shadow,head,glow,core,over,impact,sear,muzzle,charge,splits,pop:0};
   r.cleanup=()=>{
    if(tower.getUniqueId()===id)tower.unregisterDestroyCallback(r.cleanup);sp.rigs.delete(id);
    // Destruction animation (sell): the detached rig shrinks and fades while the prism shatters into motes.
    if(!sp.disposed&&!sv.get('GameOver').getAsBoolean()&&r.root.parent){const [x,y]=[r.root.x,r.root.y];r.fx.visible=false;sp.ghosts.push({r,age:0});sp.metrics.destructions++;sp.play('SolarPrismDestroy');
     sp.burst('SP_MuzzleFlare',x,y,40,150,.35,.95,0xe4f2ff);sp.burst('SP_Dissipate',x,y,50,190,.5,.9);sp.burst('SP_Dissipate',x,y,30,130,.45,.7,0xffc070);return;}
    root.destroy({children:true,texture:false,baseTexture:false});fx.destroy({children:true,texture:false,baseTexture:false});
   };
   tower.registerDestroyCallback(r.cleanup);sp.rigs.set(id,r);
  }
  if(r.key!==key){
   const state=config.States[key]||config.States['0_0'];r.base.texture=sp.texture(state.Base);r.head.texture=sp.texture(state.Head);r.shadow.texture=r.head.texture;
   if(r.key!==undefined){r.pop=1;const [x,y]=scene.__freePlacement.center(tower);sp.burst('SP_Dissipate',x,y,40,170,.55,.95,0xbfe4ff);sp.burst('SP_MuzzleFlare',x,y,30,120,.3,.9);sp.play('SolarPrismUpgrade');}
   r.key=key;
  }
  return r;
 };
 sp.drawStrip=(s,x0,y0,x1,y1,width,alpha)=>{
  const len=Math.hypot(x1-x0,y1-y0);if(len<1||alpha<=0){s.visible=false;return;}
  s.visible=true;s.position.set(x0,y0);s.rotation=Math.atan2(y1-y0,x1-x0);s.width=len;s.height=width;
  const k=width/s.texture.height;s.tileScale.set(k,k);s.tilePosition.x=-sp.time*config.BeamScrollSpeed;s.alpha=alpha;
 };
 sp.place=(s,x,y,size,alpha,rot=0)=>{if(alpha<=0){s.visible=false;return;}s.visible=true;s.position.set(x,y);s.width=s.height=size;s.alpha=alpha;s.rotation=rot;};
 sp.render=()=>{
  if(sp.disposed)return;if(sv.get('GameOver').getAsBoolean())sp.clearTransients();
  const live=new Set(get('SolarPrismTower').map(t=>t.getUniqueId()));for(const [id,r]of [...sp.rigs])if(!live.has(id))r.cleanup();
  const T=sp.time,scale=sp.scaleOf();
  for(const t of get('SolarPrismTower')){
   if(!config.States[t.getVariables().get('VisualKey').getAsString()])sp.apply(t);
   const r=sp.rig(t),s=sp.state(t),st=t.__spStats,parent=scene.getLayer(t.getLayer()).getRenderer().getRendererObject(),[x,y]=scene.__freePlacement.center(t);
   if(r.root.parent!==parent)parent.addChild(r.root);if(r.fx.parent!==parent)parent.addChild(r.fx);
   r.root.position.set(x,y);r.root.scale.set(scale);r.root.zIndex=t.getZOrder()+.1;r.fx.zIndex=15002;r.root.visible=r.fx.visible=!t.isHidden();
   // Idle: slow scanning sway and breathing. Targeting: the head turns (facing comes from tick). Charging: lift + orb.
   const idle=s.phase==='Idle';s.sway+=((idle?16*Math.sin(T*.7):0)-s.sway)*Math.min(1,(scene.getTimeManager().getElapsedTime()/1000)*4);
   const charge=s.phase==='Charging'?Math.max(0,1-s.charge/Math.max(.01,config.ChargeSeconds)):0,fire=s.phase==='Firing';r.pop=Math.max(0,r.pop-(scene.getTimeManager().getElapsedTime()/1000)*2.2);
   const rot=(s.facing+s.sway+90)*D2R,breath=1+.012*Math.sin(T*2.1)+charge*.035+r.pop*.12*Math.sin(r.pop*Math.PI),jit=fire?(Math.sin(T*61)*.5):0;
   for(const o of [r.head,r.shadow]){o.rotation=rot;o.scale.set(breath);}r.head.position.set(jit,jit*.6);
   const [ex,ey]=sp.emitter(t,{facing:s.facing+s.sway});
   sp.place(r.charge,ex,ey,(46-24*charge)*(1+.08*Math.sin(T*24)),charge*.95,T*3);
   if(fire&&s.target){
    const tx=s.target.getCenterXInScene(),ty=s.target.getCenterYInScene(),ramp=st.RampMax>0?Math.min(1,st.RampPerSecond*s.held/st.RampMax):0,over=st.Overcharged,flick=.88+.12*Math.sin(T*37)+.06*Math.sin(T*13);
    const w=config.BeamWidth*(1+.35*ramp+(over?.3:0));s.beam={ex,ey,tx,ty,w,over,splits:[]};
    sp.drawStrip(r.glow,ex,ey,tx,ty,config.GlowWidth*(1+.4*ramp+(over?.35:0)),.55*flick);sp.drawStrip(over?r.over:r.core,ex,ey,tx,ty,w,flick);(over?r.core:r.over).visible=false;
    sp.place(r.muzzle,ex,ey,(34+16*ramp+(over?14:0))*flick,.9,T*1.7);sp.place(r.impact,tx,ty,(30+18*ramp+(over?16:0))*flick,.92,-T*2.3);
    sp.place(r.sear,tx,ty,40+10*Math.sin(T*9),st.ArmorSear>0&&s.target.getBehavior('Health').FlatDamageReduction()>0?.85:0,T*.8);
    r.splits.forEach((g,i)=>{const sec=s.secondaries[i];if(!sec){g.beam.visible=g.impact.visible=false;return;}const k=Math.min(1,(T-sec.born)/.12),sx=sec.enemy.getCenterXInScene(),sy=sec.enemy.getCenterYInScene();
     const px=x+(ex-x)*.25,py=y+(ey-y)*.25,mx=px+(sx-px)*k,my=py+(sy-py)*k;sp.drawStrip(g.beam,px,py,mx,my,config.RefractWidth,.9*flick);sp.place(g.impact,mx,my,20*flick,k*.85,T*2);s.beam.splits.push([px,py,mx,my]);});
   }else{
    // Smooth termination: the last beam thins and fades out; damage already stopped on the tick that ended it.
    const f=s.fade,p=f?f.age/config.EndFadeSeconds:1,b=f?.beam;
    if(f&&b&&p<1){const a=(1-p)*(1-p);sp.drawStrip(r.glow,b.ex,b.ey,b.tx,b.ty,config.GlowWidth*(1-p*.6),.5*a);sp.drawStrip(b.over?r.over:r.core,b.ex,b.ey,b.tx,b.ty,b.w*(1-p*.8),a);(b.over?r.core:r.over).visible=false;
     sp.place(r.impact,b.tx,b.ty,30*(1-p),a);sp.place(r.muzzle,b.ex,b.ey,30*(1-p*.5),a);r.splits.forEach((g,i)=>{const q=b.splits[i];if(q){sp.drawStrip(g.beam,...q,config.RefractWidth*(1-p),a);g.impact.visible=false;}else g.beam.visible=g.impact.visible=false;});r.sear.visible=false;}
    else{for(const o of [r.glow,r.core,r.over,r.impact,r.sear,r.muzzle])o.visible=false;for(const g of r.splits)g.beam.visible=g.impact.visible=false;}
    if(f){if(p<1&&!f.puffed&&b){f.puffed=true;sp.burst('SP_Dissipate',b.tx,b.ty,16,64,.35,.7);}f.age+=scene.getTimeManager().getElapsedTime()/1000;if(p>=1)s.fade=null;}
   }
  }
  const dt=scene.getTimeManager().getElapsedTime()/1000;
  for(const b of [...sp.bursts]){b.age+=dt;const p=b.age/b.life;if(p>=1||b.s.destroyed){if(!b.s.destroyed)b.s.destroy();sp.bursts.splice(sp.bursts.indexOf(b),1);continue;}const k=1-Math.pow(1-p,2);b.s.width=b.s.height=b.size0+(b.size1-b.size0)*k;b.s.alpha=b.alpha*(1-p);}
  for(const g of [...sp.ghosts]){g.age+=Math.max(dt,1/120);const p=Math.min(1,g.age/.45);g.r.root.alpha=1-p;g.r.root.scale.set(sp.scaleOf()*(1-.35*p));g.r.head.rotation+=dt*6*p;if(p>=1){g.r.root.destroy({children:true,texture:false,baseTexture:false});g.r.fx.destroy({children:true,texture:false,baseTexture:false});sp.ghosts.splice(sp.ghosts.indexOf(g),1);}}
  sp.updateLoop();
 };
 // One looping hum channel for all Solar Prisms, Prismatic Sovereign and Aurora Bloom fusions: started when the first beam fires, stopped when the last
 // ends, the game pauses (scene time stops advancing) or the scene unloads. Never retriggered per tick.
 sp.updateLoop=()=>{
  const a=scene.__audio,def=config.Audio?.SolarPrismBeamLoop,manager=scene.getSoundManager();if(!def)return;
  const want=!sp.disposed&&a&&a.unlocked&&!a.disposed&&sp.firing+(scene.__prismFusion?.firing||0)+(scene.__lightFusion?.firing||0)+(scene.__gravityFusion?.firing||0)>0&&performance.now()-sp.lastAdvance<250&&!sv.get('GameOver').getAsBoolean();
  if(want){const volume=a.mixVolume('low',def.Gain*Math.min(1.6,.8+.2*(sp.firing+(scene.__prismFusion?.firing||0)+(scene.__lightFusion?.firing||0)+(scene.__gravityFusion?.firing||0))));
   if(!sp.loop||sp.loop.stopped()){manager.playSoundOnChannel(def.File,config.LoopChannel,true,volume*100,1);sp.loop=manager.getSoundOnChannel(config.LoopChannel);sp.metrics.loopStarts++;}else sp.loop.setVolume(volume);}
  else if(sp.loop){sp.loop.stop();sp.loop=null;sp.metrics.loopStops++;}
 };
 sp.activeBeams=()=>sp.firing;
 sp.clearTransients=()=>{for(const t of get('SolarPrismTower')){const s=t.__sp;if(s){s.phase='Idle';s.target=null;s.secondaries=[];s.fade=null;}}for(const r of sp.rigs.values()){for(const o of [r.glow,r.core,r.over,r.impact,r.sear,r.muzzle,r.charge])o.visible=false;for(const g of r.splits)g.beam.visible=g.impact.visible=false;}
  for(const b of sp.bursts)if(!b.s.destroyed)b.s.destroy();sp.bursts=[];sp.firing=0;sp.updateLoop();};
 sp.dispose=()=>{if(sp.disposed)return;sp.disposed=true;sp.firing=0;if(sp.loop){sp.loop.stop();sp.loop=null;sp.metrics.loopStops++;}
  for(const b of sp.bursts)if(!b.s.destroyed)b.s.destroy();sp.bursts=[];for(const g of sp.ghosts){g.r.root.destroy({children:true,texture:false,baseTexture:false});g.r.fx.destroy({children:true,texture:false,baseTexture:false});}sp.ghosts=[];
  for(const r of [...sp.rigs.values()])r.cleanup();sp.textures.clear();};
 if(!gdjs.__solarPrismCleanup){gdjs.__solarPrismCleanup=true;gdjs.callbacksRuntimeSceneUnloading.push(s=>s.__solarPrism?.dispose());gdjs.callbacksRuntimeScenePostEvents.push(s=>{const p=s.__solarPrism;if(p&&!p.disposed&&performance.now()-p.lastAdvance>=250)p.updateLoop();});}
}
