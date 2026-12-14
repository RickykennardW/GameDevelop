if(runtimeScene.__pauseUI?.frameBlocked)return; // Pause preserves the current owner and input state.
// Astral Refineries: restorable, non-combat map structures that pay Gold after each COMPLETED wave.
// Owners: Ground_Decoration objects of Kind 'Refinery' (native blocker, selection and depth sorting).
// Income rule: a refinery is paid for wave N only if it was operational when wave N started AND when it was
// rewarded (LastRewardedWave reached N), at the tier recorded at wave start. Each mission+wave+refinery pays once.
const scene=runtimeScene,sv=scene.getVariables(),meta=scene.__chapterMap?.config,cfg=meta?.Refinery;
if(!cfg||!cfg.Asset)return;
const get=n=>scene.getObjects(n),num=n=>sv.get(n).getAsNumber();
let R=scene.__refinery;
if(!R){
 const game=scene.getGame(),images=game.getImageManager(),parent=scene.getLayer('').getRenderer().getRendererObject();
 R=scene.__refinery={cfg,mission:String(game.__campaign?.active||meta.Id),sites:new Map(),paid:new Set(),waveStart:null,starts:new Map(),settled:0,
  lastWave:num('Wave'),lastReward:num('LastRewardedWave'),payouts:[],disposed:false,t:0,roots:[],tex:{},fx:[],texts:[],decals:[]};
 const root=z=>{const c=new PIXI.Container();c.zIndex=z;c.interactive=false;c.interactiveChildren=false;parent.addChild(c);R.roots.push(c);return c;};
 R.decalRoot=root(-0.42);R.top=root(19000);
 for(const path of [cfg.Cleared,meta.Badges?.refinery_ruin,meta.Badges?.refinery_active].filter(Boolean))
  images.loadResource(path).then(()=>{if(!R.disposed)R.tex[path]=images.getPIXITexture(path);});
 let seed=meta.Chapter*7919+meta.Level*104729;R.rnd=()=>(seed=(seed*16807)%2147483647)/2147483647;
 R.objects=()=>get('Ground_Decoration').filter(o=>o.getVariables().get('Kind').getAsString()==='Refinery');
 R.site=o=>{const id=o.getUniqueId();let s=R.sites.get(id);if(!s){s={id,tier:0,produced:0,paidWaves:0,restoredAt:0};R.sites.set(id,s);}return s;};
 R.byId=id=>R.objects().find(o=>o.getUniqueId()===id);
 R.state=s=>s.tier?'t'+s.tier:'ruin';
 R.income=tier=>tier>0?cfg.Income[tier-1]:0;
 R.nextCost=s=>s.tier===0?cfg.Restore:s.tier<3?cfg.Upgrade[s.tier-1]:0;
 R.tierName=tier=>tier>0?cfg.TierNames[tier-1]:'Ruined Refinery';
 // Geometry of the rendered structure (512 px Blender frame shown at cfg.Display world px, pivot 0.64).
 R.geo=o=>{const D=64*(o.getVariables().get('LocalScale').getAsNumber()||1),x=o.getCenterXInScene(),y=o.getCenterYInScene();
  return {D,x,y,fx:x,fy:y+(cfg.Pivot-.5)*D,rx:.3125*D,ry:.2706*D,core:[x,y+.03*D],top:y-.24*D};};
 // Eligible for the wave in progress: operational when it started.
 R.eligibleNow=s=>!!R.waveStart&&R.waveStart.tiers.has(s.id);
 R.spend=cost=>{
  if(num('Money')<cost){scene.__freePlacement?.rejectGold(cost,true);return false;}   // existing denial cue + NOT ENOUGH GOLD notice
  sv.get('Money').sub(cost);return true;
 };
 R.visual=o=>{const v=o.__refineryFx;if(v)return v;
  const under=new PIXI.Graphics(),over=new PIXI.Graphics();over.blendMode=PIXI.BLEND_MODES.ADD;
  for(const g of [under,over]){g.interactive=false;parent.addChild(g);R.roots.push(g);}
  return o.__refineryFx={under,over,pulse:0,glow:0,sparks:[],transition:null};
 };
 // Old state stays visible on top while the new tier materialises: ruin -> violet hologram -> restored art.
 R.transition=(o,toState,kind)=>{
  o.updatePreRender(scene);const src=o.getRendererObject(),old=new PIXI.Sprite(src.texture);
  o.setAnimationName(cfg.States[toState]);o.updatePreRender(scene);
  const holo=new PIXI.Sprite(src.texture);
  for(const s of [old,holo]){s.anchor.copyFrom(src.anchor);s.pivot.copyFrom(src.pivot);s.position.copyFrom(src.position);s.scale.copyFrom(src.scale);s.interactive=false;parent.addChild(s);R.roots.push(s);}
  holo.blendMode=PIXI.BLEND_MODES.ADD;holo.tint=kind==='restore'?0x9a6cff:0xffc46a;holo.alpha=0;
  old.zIndex=o.getZOrder()+.3;holo.zIndex=o.getZOrder()+.35;o.setOpacity(0);
  const v=R.visual(o);v.transition={kind,age:0,old,holo};
 };
 R.restore=o=>{
  const s=R.site(o);if(s.tier!==0||!R.spend(cfg.Restore))return false;
  s.tier=1;s.restoredAt=num('Wave');R.transition(o,'t1','restore');scene.__audio?.play('RefineryRestore');R.log('restore',s);return true;
 };
 R.upgrade=o=>{
  const s=R.site(o);if(s.tier<1||s.tier>=3)return false;const cost=cfg.Upgrade[s.tier-1];if(!R.spend(cost))return false;
  s.tier++;R.transition(o,'t'+s.tier,'upgrade');scene.__audio?.play('RefineryUpgrade');R.log('upgrade',s);return true;
 };
 // Clearing is the permanent alternative to restoring: the plinth is removed and its paved foundation becomes buildable.
 R.clear=o=>{
  const s=R.site(o);if(s.tier!==0||!R.spend(cfg.Clear))return false;
  const g=R.geo(o);o.updatePreRender(scene);const src=o.getRendererObject(),old=new PIXI.Sprite(src.texture);
  old.anchor.copyFrom(src.anchor);old.pivot.copyFrom(src.pivot);old.position.copyFrom(src.position);old.scale.copyFrom(src.scale);old.zIndex=o.getZOrder();parent.addChild(old);R.roots.push(old);
  const decal=R.tex[cfg.Cleared]?new PIXI.Sprite(R.tex[cfg.Cleared]):null;
  if(decal){decal.anchor.set(.5,cfg.Pivot);decal.position.set(g.fx,g.fy);decal.width=decal.height=g.D;decal.alpha=0;R.decalRoot.addChild(decal);R.decals.push(decal);}
  R.fx.push({kind:'dust',age:0,old,decal,g});
  for(let i=0;i<40;i++){const a=R.rnd()*6.283,r=R.rnd()*g.rx;R.fx.push({kind:'mote',age:0,max:.8+R.rnd()*.7,x:g.fx+Math.cos(a)*r,y:g.fy+Math.sin(a)*r*.8,vx:Math.cos(a)*20,vy:-25-R.rnd()*45,c:0x8a7a70,r:1.5+R.rnd()*3});}
  R.sites.delete(o.getUniqueId());
  const v=o.__refineryFx;if(v){v.under.destroy();v.over.destroy();R.roots=R.roots.filter(r=>r!==v.under&&r!==v.over);}
  o.deleteFromScene();scene.__freePlacement?.refresh();
  scene.__audio?.play('RefineryClear');R.log('clear',s);return true;
 };
 R.log=(action,s)=>R.payouts.push({action,id:s.id,tier:s.tier,wave:num('Wave'),money:num('Money')});
 R.float=(x,y,text,color)=>{
  let family='Arial';try{family=game.getFontManager().getFontFamily('assets/fonts/Inter.woff2')||family;}catch(e){}
  const t=new PIXI.Text(text,{fontFamily:family,fontWeight:'800',fontSize:30,fill:color,stroke:0x2a1600,strokeThickness:6,letterSpacing:1});
  t.anchor.set(.5,1);t.scale.set(.5);t.position.set(x,y);R.top.addChild(t);R.texts.push({t,age:0,y});
 };
 // The single authoritative payout: called once per newly rewarded wave.
 R.payout=wave=>{
  const start=R.starts.get(wave)||(R.waveStart?.wave===wave?R.waveStart:null);if(!start)return 0;
  let total=0;
  for(const [id,tier] of start.tiers){
   const o=R.byId(id),s=R.sites.get(id),key=R.mission+':'+wave+':'+id;
   if(!o||!s||s.tier<1||R.paid.has(key))continue;
   R.paid.add(key);const amount=R.income(tier);sv.get('Money').add(amount);s.produced+=amount;s.paidWaves++;total+=amount;
   const g=R.geo(o),v=R.visual(o);v.pulse=1;R.float(g.x,g.top-4,'+'+amount+' G',0xffd76a);
   for(let i=0;i<10+tier*4;i++){const a=-Math.PI/2+(R.rnd()-.5)*1.6,sp=50+R.rnd()*80;R.fx.push({kind:'mote',age:0,max:.7+R.rnd()*.5,x:g.core[0],y:g.core[1],vx:Math.cos(a)*sp,vy:Math.sin(a)*sp,c:R.rnd()<.5?0xffd76a:0xffa040,r:1.6+R.rnd()*2.2,grav:160});}
  }
  if(total){scene.__audio?.play('RefineryProduce');R.payouts.push({action:'payout',wave,total,money:num('Money')});}
  return total;
 };
 R.dispose=()=>{if(R.disposed)return;R.disposed=true;for(const r of R.roots)r.destroy({children:true,texture:false,baseTexture:false});R.roots=[];};
 if(!gdjs.__refineryCleanup){gdjs.__refineryCleanup=true;gdjs.callbacksRuntimeSceneUnloading.push(s=>s.__refinery?.dispose());}
}
const objects=R.objects();
for(const o of objects){const s=R.site(o),name=cfg.States[R.state(s)];if(!o.__refineryFx?.transition&&o.getAnimationName()!==name)o.setAnimationName(name);}
// ---------------------------------------------------------------- wave start snapshot / completed-wave payout
const wave=num('Wave'),rewarded=num('LastRewardedWave');
if(wave>R.lastWave)R.waveStart={wave,tiers:new Map([...R.sites.values()].filter(s=>s.tier>0&&R.byId(s.id)).map(s=>[s.id,s.tier]))};
if(wave>R.lastWave)R.starts.set(wave,R.waveStart);   // waves can overlap: each keeps its own snapshot
if(wave<R.lastWave){R.waveStart=null;R.starts.clear();}   // sandbox / developer reset: never pay a stale snapshot
R.lastWave=wave;
if(rewarded>R.lastReward)for(let w=R.lastReward+1;w<=rewarded;w++)R.payout(w);
R.lastReward=rewarded;
// A wave resolved before an older one is paid at once; R.paid keeps every wave to one payout.
const done=scene.__waveManager?.completed||[];while(R.settled<done.length)R.payout(done[R.settled++]);
// ---------------------------------------------------------------- presentation (visual only)
const time=scene.getTimeManager(),dt=Math.min(.1,time.getElapsedTime()/1000/Math.max(.001,time.getTimeScale())),t=R.t+=dt;
const selected=sv.get('SelectedObstacleId').getAsNumber();
const top=R.top;for(const b of top.children)if(b.__badge)b.visible=false;
for(const o of objects){
 const s=R.site(o),g=R.geo(o),v=R.visual(o),z=o.getZOrder();
 v.under.zIndex=z-.5;v.over.zIndex=z+.5;v.under.clear();v.over.clear();
 const u=v.under,a=v.over;
 // Selection: a gold ring on the plinth footprint.
 if(selected===o.getUniqueId()){
  const k=.6+.4*Math.sin(t*4);
  u.beginFill(0xf1d896,.07+.04*k).drawEllipse(g.fx,g.fy,g.rx+8,g.ry+7).endFill();
  u.lineStyle(2,0xf1d896,.55+.35*k).drawEllipse(g.fx,g.fy,g.rx+8,g.ry+7).lineStyle(1,0x8d5cf0,.5*k).drawEllipse(g.fx,g.fy,g.rx+12,g.ry+10).lineStyle(0);
 }
 // Transition (restore / upgrade): hologram flicker, cross-fade, expanding ring.
 const tr=v.transition;
 if(tr){
  tr.age+=dt;const T=tr.kind==='restore'?1.25:.9,q=tr.age/T,sm=x=>{x=Math.max(0,Math.min(1,x));return x*x*(3-2*x);};
  tr.holo.alpha=(q<.7?sm(q/.25):1-sm((q-.7)/.3))*(.55+.25*Math.sin(tr.age*40));
  tr.old.alpha=1-sm((q-.3)/.4);o.setOpacity(Math.round(255*sm((q-.4)/.45)));
  const ring=sm(q/.8);a.lineStyle(3*(1-ring)+.5,tr.kind==='restore'?0xb48cff:0xffd76a,.8*(1-ring)).drawEllipse(g.fx,g.fy,g.rx*(.4+ring*.9),g.ry*(.4+ring*.9)).lineStyle(0);
  if(q<.75&&R.rnd()<.6)R.fx.push({kind:'mote',age:0,max:.7,x:g.fx+(R.rnd()-.5)*g.rx*1.6,y:g.fy+(R.rnd()-.5)*g.ry*1.4,vx:0,vy:-60-R.rnd()*60,c:tr.kind==='restore'?0xc9a8ff:0xffe0a0,r:1.4+R.rnd()*1.8});
  if(q>=1){tr.old.destroy();tr.holo.destroy();R.roots=R.roots.filter(r=>r!==tr.old&&r!==tr.holo);o.setOpacity(255);v.transition=null;v.pulse=1;}
 }
 // Idle: molten core breathing, rising embers; a dormant ruin shows only faint violet motes.
 v.pulse=Math.max(0,v.pulse-dt*.9);
 if(s.tier>0){
  const k=.5+.5*Math.sin(t*2.1+s.id),r=g.D*(.05+.012*s.tier),[cx,cy]=g.core;
  for(let i=3;i>0;i--)a.beginFill(0xff9a3c,(.05+.03*k+.12*v.pulse)/i).drawEllipse(cx,cy,r*i*.8,r*i*.55).endFill();
  if(R.rnd()<dt*(2+s.tier*1.5))v.sparks.push({x:cx+(R.rnd()-.5)*r*1.6,y:cy,vy:-18-R.rnd()*22,age:0,max:1+R.rnd()*.8});
  if(s.tier>=2){for(let i=0;i<s.tier-1;i++){const ph=t*(1.1+.3*i)+i*3.1,ox=Math.cos(ph)*g.D*.19,oy=Math.sin(ph)*g.D*.07;a.beginFill(0xffe6a8,.5+.3*Math.sin(ph*3)).drawCircle(cx+ox,cy-g.D*.1+oy,1.6).endFill();}}
 }else if(R.rnd()<dt*1.2)v.sparks.push({x:g.core[0]+(R.rnd()-.5)*g.D*.12,y:g.core[1],vy:-10-R.rnd()*10,age:0,max:1.4,violet:true});
 v.sparks=v.sparks.filter(p=>{p.age+=dt;if(p.age>p.max)return false;p.y+=p.vy*dt;const f=Math.sin(Math.PI*p.age/p.max);
  a.beginFill(p.violet?0xb48cff:p.age<.3?0xffe2a0:0xff8a30,.75*f).drawCircle(p.x+Math.sin(p.age*5+p.max)*2,p.y,p.violet?1.2:1.4).endFill();return true;});
 // Badge: violet pin while restorable, small warm pin while producing.
 const path=s.tier?meta.Badges?.refinery_active:meta.Badges?.refinery_ruin,tex=R.tex[path];
 if(tex){let b=o.__refineryBadge;if(!b||b.texture!==tex){if(b)b.destroy();b=o.__refineryBadge=new PIXI.Sprite(tex);b.anchor.set(.5,114/128);b.__badge=true;top.addChild(b);}
  const w=s.tier?34:52;b.width=b.height=w*(1+.04*Math.sin(t*3.2+s.id));b.position.set(g.x,g.top-6+Math.sin(t*2.4+s.id)*3);b.alpha=s.tier?.82:1;b.visible=!tr;}
}
// Badges of cleared sites.
for(const b of top.children.slice())if(b.__badge&&!objects.some(o=>o.__refineryBadge===b)){b.destroy();}
// Clearing dust, production coins, floating Gold text.
const air=R.air||(R.air=(()=>{const g=new PIXI.Graphics();g.blendMode=PIXI.BLEND_MODES.NORMAL;top.addChildAt(g,0);return g;})());air.clear();
R.fx=R.fx.filter(p=>{p.age+=dt;
 if(p.kind==='dust'){const q=Math.min(1,p.age/1.1);p.old.alpha=1-q;p.old.y=p.old.y+dt*6;if(p.decal)p.decal.alpha=Math.min(1,q*1.4);
  air.beginFill(0x9a8c80,.25*(1-q)).drawEllipse(p.g.fx,p.g.fy-q*12,p.g.rx*(1+q*.4),p.g.ry*(1+q*.4)).endFill();
  if(q>=1){p.old.destroy();R.roots=R.roots.filter(r=>r!==p.old);return false;}return true;}
 if(p.age>p.max)return false;p.vy+=(p.grav||0)*dt;p.x+=p.vx*dt;p.y+=p.vy*dt;const k=1-p.age/p.max;air.beginFill(p.c,.9*k).drawCircle(p.x,p.y,p.r*k+.4).endFill();return true;});
R.texts=R.texts.filter(o=>{o.age+=dt;if(o.age>1.5){o.t.destroy();return false;}o.t.y=o.y-o.age*30;o.t.alpha=Math.min(1,(1.5-o.age)*2.5);o.t.scale.set(.5*(1+.18*Math.max(0,.18-o.age)/.18));return true;});
