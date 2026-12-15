// Gravity Spire (Tower 04): crowd control. Charges while an enemy is in reach, then releases a gravitational wave.
// Path 1 SINGULARITY CONTROL adds a standing Gravity Well, then short collapses that hold enemies in place.
// Path 2 ORBITAL DISRUPTION makes affected enemies take more damage, then adds a weakening field and a major pulse.
// Every status goes through gravity-status-runtime.js; timers run on scene time, so pause, speed and slow motion all apply.
const scene=runtimeScene,sv=scene.getVariables(),get=n=>scene.getObjects(n);
if(!scene.__gravitySpire){
 const config=sv.get('GravitySpireConfig').toJSObject(),TYPE='GravitySpireTower',D2R=Math.PI/180;
 const gs=scene.__gravitySpire={config,time:0,rigs:new Map(),atlas:new Map(),ghosts:[],loop:null,lastAdvance:0,disposed:false,metrics:{pulses:0,majors:0,collapses:0,fields:0,charges:0,upgrades:0,destructions:0,empty:0}};
 gs.valid=(a,b)=>Number.isInteger(a)&&Number.isInteger(b)&&a>=0&&b>=0&&a<=config.MaxLevel&&b<=config.MaxLevel&&!(a>=3&&b>=3);
 gs.isFusion=()=>false;
 gs.stats=(a,b)=>{
  if(!gs.valid(a,b))return null;const c=config;
  return{Damage:c.Damage1[a]+c.Damage2[b],AttackRange:Math.round(c.BaseRange*c.Range1[a]*c.Range2[b]),AttackInterval:c.Interval1[a]*c.IntervalFactor2[b],ProjectileSpeed:0,Path1:a,Path2:b,
   Slow:c.Slow1[a],SlowSeconds:c.SlowSeconds1[a],Targets:c.Targets1[a]+c.Targets2[b],Vulnerability:c.Vulnerability2[b],VulnerabilitySeconds:c.VulnerabilitySeconds2[b],
   FieldSeconds:c.FieldSeconds1[a],FieldCooldown:c.FieldCooldown1[a],FieldSlow:c.FieldSlow1[a],Root:c.Root1[a],RootEvery:c.RootEvery1[a],RootTargets:c.RootTargets1[a],
   WeakenSeconds:c.WeakenSeconds2[b],WeakenCooldown:c.WeakenCooldown2[b],MajorEvery:c.MajorEvery2[b],MajorDamage:c.MajorDamage2[b],MajorVulnerability:c.MajorVulnerability2[b]};
 };
 gs.play=key=>scene.__audio?.play(key);
 gs.apply=tower=>{
  if(!get(TYPE).includes(tower))return false;const v=tower.getVariables(),a=v.get('Path1Level').getAsNumber(),b=v.get('Path2Level').getAsNumber(),s=gs.stats(a,b);if(!s)return false;
  for(const key of ['Damage','AttackRange','AttackInterval','ProjectileSpeed'])v.get(key).setNumber(s[key]);
  v.get('CurrentDamage').setNumber(s.Damage);v.get('CurrentRange').setNumber(s.AttackRange);v.get('CurrentAttackInterval').setNumber(s.AttackInterval);v.get('SlowPercent').setNumber(s.Slow);v.get('Vulnerability').setNumber(s.Vulnerability);
  v.get('VisualKey').setString(a+'_'+b);tower.setAnimationName(a+'_'+b);tower.setWidth(64);tower.setHeight(64);
  const [x,y]=scene.__freePlacement.center(tower);tower.setPosition(x-32,y-32);tower.setOpacity(0);tower.__gsStats=s;return true;
 };
 gs.upgrade=(tower,path)=>{
  if(!get(TYPE).includes(tower)||![1,2].includes(path)||sv.get('IndexBlocksInput').getAsBoolean()||scene.__fusion?.active)return false;
  const v=tower.getVariables(),a=v.get('Path1Level').getAsNumber(),b=v.get('Path2Level').getAsNumber(),level=path===1?a:b,other=path===1?b:a;
  if(!gs.valid(a,b)||level>=config.MaxLevel||level+1>=3&&other>=3)return false;
  const cost=config.Paths[path-1].Upgrades[level].Cost;if(sv.get('Money').getAsNumber()<cost)return false;
  sv.get('Money').sub(cost);v.get(path===1?'Path1Level':'Path2Level').setNumber(level+1);v.get('TotalInvestment').add(cost);gs.apply(tower);gs.metrics.upgrades++;return true;
 };
 gs.state=t=>{if(t.__gs?.id!==t.getUniqueId())t.__gs={id:t.getUniqueId(),phase:'Idle',cool:0,charge:0,count:0,field:0,weaken:0,spin:0,flash:0,surge:0,disabled:false};return t.__gs;};
 gs.disabled=t=>!!(scene.__king?.stunned(t)||scene.__ace?.frozen(t));
 gs.standing=(t,id)=>()=>!gs.disposed&&t.getUniqueId()===id&&get(TYPE).includes(t)&&!gs.disabled(t)&&!sv.get('GameOver').getAsBoolean();
 gs.release=(t,s,st,x,y)=>{
  const G=scene.__gravity;s.count++;
  const root=st.Root>0&&s.count%st.RootEvery===0,major=st.MajorEvery>0&&s.count%st.MajorEvery===0,key=(major?'gsm':'gs')+s.id;
  const hit={Damage:st.Damage*(major?st.MajorDamage:1),Slow:st.Slow,SlowSeconds:st.SlowSeconds,Vulnerability:major?st.MajorVulnerability:st.Vulnerability,VulnerabilitySeconds:st.VulnerabilitySeconds,
   Root:root?st.Root:0,RootTargets:st.RootTargets,Radius:st.AttackRange,Targets:st.Targets+(major?config.MajorExtraTargets:0)};
  const n=G.wave(t,key,x,y,hit,{Tint:root?0xffffff:st.Path2>=3?0xf0c4ff:0xd8c4ff,Alpha:root||major?1:.8});
  gs.metrics.pulses++;if(!n)gs.metrics.empty++;t.getVariables().get('ShotCounter').setNumber(s.count);s.flash=1;s.surge=root||major?1:.5;
  const c=gs.scaleOf()*256;
  if(root){gs.metrics.collapses++;gs.play('GravitySpireCollapse');G.flash('GS_Collapse',x,y,st.AttackRange*1.9,c*.5,.5,1,0xffffff,{spin:-4});}
  else if(major){gs.metrics.majors++;gs.play('GravitySpireDisrupt');G.flash('GS_Disrupt',x,y,c*.5,st.AttackRange*2.05,.6,1,0xffffff,{spin:1.6,ring:true});}
  else gs.play(st.Path2>=3?'GravitySpireResonance':'GravitySpirePulse');
  if(st.Path2>=3&&!major)G.flash('GS_Disrupt',x,y,c*.4,st.AttackRange*1.5,.45,.55,0xe2b0ff,{spin:-1.2,ring:true});
 };
 gs.tick=()=>{
  if(gs.disposed||!scene.__gravity)return;if(sv.get('GameOver').getAsBoolean())return;
  const dt=Math.min(.2,Math.max(0,scene.getTimeManager().getElapsedTime()/1000));gs.time+=dt;if(dt>0)gs.lastAdvance=performance.now();
  scene.__gravity.tick(dt);const G=scene.__gravity;
  for(const t of get(TYPE)){
   const v=t.getVariables(),s=gs.state(t);
   if(t.__gsLifetime!==t.getUniqueId()){t.__gsLifetime=t.getUniqueId();if(v.get('TotalInvestment').getAsNumber()<=0)v.get('TotalInvestment').setNumber(v.get('PurchasePrice').getAsNumber()||config.Cost);gs.apply(t);}
   const st=t.__gsStats;if(!st)continue;const [x,y]=scene.__freePlacement.center(t);s.disabled=gs.disabled(t);
   if(s.disabled){s.phase='Idle';s.charge=0;v.get('PulsePhase').setString('Disabled');continue;}   // Root Binding / Ice Rain: nothing is released, timers wait
   const k=dt*(scene.__ace?.rate(t)??1);s.cool=Math.max(0,s.cool-k);s.field=Math.max(0,s.field-k);s.weaken=Math.max(0,s.weaken-k);
   const target=G.near(x,y,st.AttackRange).length>0;
   if(target&&st.FieldSeconds>0&&s.field<=0){
    s.field=st.FieldCooldown+st.FieldSeconds;gs.metrics.fields++;gs.play('GravitySpireWell');
    G.field(t,'gsf'+s.id,x,y,{Radius:st.AttackRange,Targets:st.Targets,Slow:st.FieldSlow,Vulnerability:0},st.FieldSeconds,gs.standing(t,s.id),{Tint:0xb9a2ff,Alpha:.62});
   }
   if(target&&st.WeakenSeconds>0&&s.weaken<=0){
    s.weaken=st.WeakenCooldown+st.WeakenSeconds;gs.metrics.fields++;gs.play('GravitySpireWell');
    G.field(t,'gsw'+s.id,x,y,{Radius:st.AttackRange,Targets:st.Targets,Slow:0,Vulnerability:st.Vulnerability},st.WeakenSeconds,gs.standing(t,s.id),{Tint:0xff9be6,Alpha:.5});
   }
   if(s.phase==='Charging'){s.charge-=k;if(s.charge<=0){s.phase='Idle';s.cool=Math.max(0,st.AttackInterval-config.ChargeSeconds);gs.release(t,s,st,x,y);}}
   else if(target&&s.cool<=0){s.phase='Charging';s.charge=config.ChargeSeconds;gs.metrics.charges++;gs.play('GravitySpireCharge');}
   v.get('PulsePhase').setString(s.phase);
  }
 };
 // ---- presentation --------------------------------------------------------------------------------------
 gs.scaleOf=()=>64*config.RenderScale/256;                       // one 256-unit design canvas
 gs.parts=key=>{                                                  // atlas frames, cut once per state
  if(!gs.atlas.has(key)){const S=config.States[key],base=scene.__gravity.texture(S.Parts).baseTexture,out={};
   for(const [n,f]of Object.entries(S.Frames))out[n]={tex:new PIXI.Texture(base,new PIXI.Rectangle(f[0],f[1],f[2],f[3])),ax:f[4],ay:f[5]};gs.atlas.set(key,out);}
  return gs.atlas.get(key);
 };
 gs.rig=tower=>{
  const id=tower.getUniqueId(),key=tower.getVariables().get('VisualKey').getAsString();let r=gs.rigs.get(id);
  if(!r){
   const G=scene.__gravity,root=new PIXI.Container(),mk=()=>{const s=new PIXI.Sprite(PIXI.Texture.EMPTY);root.addChild(s);return s;};
   r={id,tower,root,key:'',pop:0,speed:1,spin:[0,0,0],crownSpin:0,part:{}};
   r.part.base=mk();r.part.crown=mk();r.glow=G.sprite('GS_Charge');root.addChild(r.glow);r.disc=G.sprite('GS_Disc');root.addChild(r.disc);r.hole=G.sprite('GS_Void',false);root.addChild(r.hole);r.streak=G.sprite('GS_Streak');root.addChild(r.streak);
   r.part.ring0=mk();r.part.ring1=mk();r.part.ring2=mk();r.motes=[...Array(6)].map(()=>{const m=G.sprite('GS_Mote');root.addChild(m);return m;});
   r.cleanup=()=>{if(tower.getUniqueId()===id)tower.unregisterDestroyCallback(r.cleanup);gs.rigs.delete(id);
    if(!gs.disposed&&!sv.get('GameOver').getAsBoolean()&&root.parent){gs.ghosts.push({r,age:0});gs.metrics.destructions++;gs.play('GravitySpireDestroy');scene.__gravity.flash('GS_Collapse',root.x,root.y,190,20,.45,1,0xffffff,{spin:-5});return;}
    root.destroy({children:true,texture:false,baseTexture:false});};
   tower.registerDestroyCallback(r.cleanup);gs.rigs.set(id,r);
  }
  if(r.key!==key){
   const P=gs.parts(key);for(const [n,s]of Object.entries(r.part)){const p=P[n];s.visible=!!p;if(p){s.texture=p.tex;s.anchor.set(p.ax,p.ay);}}
   if(r.key){r.pop=1;const [x,y]=scene.__freePlacement.center(tower);scene.__gravity.flash('GS_Pulse',x,y,40,190,.5,.9,0xffffff,{ring:true});gs.play('GravitySpireUpgrade');}
   r.key=key;r.hr=config.States[key].Hole;
  }
  return r;
 };
 gs.animate=(r,s,st,dt)=>{                                       // also used by the shrinking ghost of a sold tower
  const T=gs.time+r.id*.7,charging=s?.phase==='Charging',c=charging?1-s.charge/config.ChargeSeconds:0,off=!!s?.disabled;
  if(s){s.flash=Math.max(0,s.flash-dt*3);s.surge=Math.max(0,s.surge-dt*1.6);}
  const flash=s?.flash||0,surge=s?.surge||0;r.speed+=((off?.06:1+5*c+4*surge)-r.speed)*Math.min(1,dt*7);r.pop=Math.max(0,r.pop-dt*2.2);
  const w=config.RingSpeeds;for(let i=0;i<3;i++){r.spin[i]+=w[i]*r.speed*dt;r.part['ring'+i].rotation=r.spin[i];}
  r.crownSpin+=.22*r.speed*dt;r.part.crown.rotation=r.crownSpin;
  const beat=1+.02*Math.sin(T*2.2)-.14*c+.22*flash,h=r.hr*2*beat,dim=off?.35:1;
  r.hole.width=r.hole.height=h/.81;r.disc.width=r.disc.height=h*1.175/.36*(1+.12*c);r.disc.rotation+=-1.1*r.speed*dt;r.disc.alpha=dim*(.92+.08*Math.sin(T*5));
  r.streak.width=r.streak.height=h*1.1/.36;r.streak.rotation+=-2.3*r.speed*dt;r.streak.alpha=dim*.85;
  r.glow.alpha=c*.9;r.glow.visible=c>0;r.glow.width=r.glow.height=h*(5.2-3*c);r.glow.rotation-=dt*3;
  const bob=1+.018*Math.sin(T*1.7);for(let i=0;i<3;i++)r.part['ring'+i].scale.set((i%2?2-bob:bob)*(1+.05*flash)*r.px);r.part.crown.scale.set(r.px*(1+.04*Math.sin(T*1.3)+.06*flash));r.part.base.scale.set(r.px);
  r.motes.forEach((m,i)=>{const a=T*(.9+.17*i)*(i%2?1:.8)+i*1.9,d=r.hr*(1.75+.28*(i%3))*(1-.35*c);m.visible=!off;m.position.set(Math.cos(a)*d,Math.sin(a)*d*(.62+.08*i));m.width=m.height=5+3*Math.sin(a+i);m.alpha=.75;});
 };
 gs.render=()=>{
  if(gs.disposed||!scene.__gravity)return;const dt=scene.getTimeManager().getElapsedTime()/1000;
  if(sv.get('GameOver').getAsBoolean())scene.__gravity.reset();
  const live=new Set(get(TYPE).map(t=>t.getUniqueId()));for(const [id,r]of [...gs.rigs])if(!live.has(id))r.cleanup();
  for(const t of get(TYPE)){
   if(!config.States[t.getVariables().get('VisualKey').getAsString()]||!t.__gsStats)gs.apply(t);
   const r=gs.rig(t),parent=scene.getLayer(t.getLayer()).getRenderer().getRendererObject(),[x,y]=scene.__freePlacement.center(t);if(r.root.parent!==parent)parent.addChild(r.root);
   r.px=256/config.PartCanvas;r.root.position.set(x,y);r.root.zIndex=t.getZOrder()+.1;r.root.visible=!t.isHidden();gs.animate(r,gs.state(t),t.__gsStats,dt);r.root.scale.set(gs.scaleOf()*(1+.14*Math.sin(r.pop*Math.PI)));
  }
  for(const g of [...gs.ghosts]){g.age+=Math.max(dt,1/120);const p=Math.min(1,g.age/.45);gs.animate(g.r,null,null,dt);g.r.root.alpha=1-p;g.r.root.rotation+=dt*5*p;g.r.root.scale.set(gs.scaleOf()*(1-.8*p*p));if(p>=1){g.r.root.destroy({children:true,texture:false,baseTexture:false});gs.ghosts.splice(gs.ghosts.indexOf(g),1);}}
  scene.__gravity.render();gs.updateLoop();
 };
 // One quiet resonance for all Gravity Spires together; it never gets louder than its cap and stops with the game clock.
 gs.updateLoop=()=>{
  const a=scene.__audio,def=config.Audio?.GravitySpireIdle,manager=scene.getSoundManager();if(!def)return;const n=get(TYPE).filter(t=>!gs.state(t).disabled).length+(scene.__gravityFusion?.humming||0);
  const want=!gs.disposed&&a&&a.unlocked&&!a.disposed&&n>0&&performance.now()-gs.lastAdvance<250&&!sv.get('GameOver').getAsBoolean()&&sv.get('WaveActive').getAsBoolean();
  if(want){const volume=a.mixVolume('low',def.Gain*Math.min(1.3,.9+.1*n));if(!gs.loop||gs.loop.stopped()){manager.playSoundOnChannel(def.File,config.LoopChannel,true,volume*100,1);gs.loop=manager.getSoundOnChannel(config.LoopChannel);}else gs.loop.setVolume(volume);}
  else if(gs.loop){gs.loop.stop();gs.loop=null;}
 };
 gs.clearTransients=()=>{scene.__gravity?.reset();for(const t of get(TYPE)){const s=t.__gs;if(s){s.phase='Idle';s.charge=0;s.cool=0;s.field=0;s.weaken=0;}}};
 gs.dispose=()=>{if(gs.disposed)return;gs.disposed=true;if(gs.loop){gs.loop.stop();gs.loop=null;}for(const g of gs.ghosts)g.r.root.destroy({children:true,texture:false,baseTexture:false});gs.ghosts=[];for(const r of [...gs.rigs.values()])r.cleanup();for(const p of gs.atlas.values())for(const f of Object.values(p))f.tex.destroy(false);gs.atlas.clear();};
 if(!gdjs.__gravitySpireCleanup){gdjs.__gravitySpireCleanup=true;gdjs.callbacksRuntimeSceneUnloading.push(s=>s.__gravitySpire?.dispose());gdjs.callbacksRuntimeScenePostEvents.push(s=>{const g=s.__gravitySpire;if(g&&!g.disposed&&performance.now()-g.lastAdvance>=250)g.updateLoop();});}
}
