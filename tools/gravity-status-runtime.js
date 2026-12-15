// Gravity status effects (Gravity Spire and its fusions): one owner for slow, immobilise and vulnerability on enemies.
//  - Slow: every source keeps its own timer; only the strongest active slow counts, under its cap. MoveSpeed itself is never
//    written: nova-movement-runtime.js multiplies it by G.speed(enemy), so the right speed returns the moment an effect ends.
//  - Immobilise: regular enemies only (elites at half length, bosses never), then a recovery window, and every repeat on the
//    same enemy is shorter, so no number of towers can hold an enemy for good.
//  - Vulnerability: only the strongest active one counts (never added up), capped. star.deal and sp.deal, the only two places
//    that damage enemies, multiply by G.damage(enemy) exactly once per hit.
// Waves and fields used by the towers live here too, so every Gravity fusion shares the same rules and the same pools.
const scene=runtimeScene,sv=scene.getVariables(),game=scene.getGame(),get=n=>scene.getObjects(n);
if(!scene.__gravity){
 const C=sv.get('GravitySpireConfig').toJSObject(),L=C.Status,FX=C.Effects;
 const G=scene.__gravity={config:L,time:0,records:new Map(),waves:[],fields:[],fx:[],textures:new Map(),marks:new Map(),disposed:false,
  stats:{slows:0,roots:0,rootsRefused:0,vulnerable:0,waves:0,hits:0,maxWaves:0,maxFields:0}};
 G.texture=path=>{if(!G.textures.has(path))G.textures.set(path,game.getImageManager().getPIXITexture(path));return G.textures.get(path);};
 G.alive=e=>!!e&&!e.getBehavior('Health').IsDead()&&!e.getVariables().get('PathFinished').getAsBoolean();
 G.isBoss=e=>!!(e.getVariables().get('CampaignBoss')?.getAsBoolean?.()||e.__jackState||e.__queenState||e.__kingState||e.__aceState||e.__jokerState);
 const types=sv.get('EnemyTypes').toJSObject();
 G.isElite=e=>!!e.__golemState||types[e.getVariables().get('EnemyType').getAsString()]?.Classification==='Elite';
 G.rec=(enemy,create)=>{
  const id=enemy.getUniqueId();let r=G.records.get(id);if(r&&r.enemy!==enemy){G.drop(r);r=null;}
  if(!r&&create){r={id,enemy,slows:new Map(),vulns:new Map(),rootUntil:0,immuneUntil:0,roots:0,boss:G.isBoss(enemy),elite:G.isElite(enemy)};
   r.cleanup=()=>G.drop(r);enemy.registerDestroyCallback(r.cleanup);G.records.set(id,r);}
  return r;
 };
 G.drop=r=>{
  if(G.records.get(r.id)===r)G.records.delete(r.id);if(r.enemy.getUniqueId()===r.id){r.enemy.unregisterDestroyCallback(r.cleanup);scene.__enemyStatusIcons?.remove(r.enemy,'Gravity',r.id);}
  if(r.view){r.view.destroy({children:true,texture:false,baseTexture:false});r.view=null;}
  if(r.icon){if(r.icon.getUniqueId()===r.iconId&&get('GravityStatusIcon').includes(r.icon))r.icon.deleteFromScene();r.icon=null;}
 };
 const strongest=(map,at)=>{let best=0;for(const [k,x]of map)if(x.until<=at)map.delete(k);else if(x.amount>best)best=x.amount;return best;};
 const put=(map,key,amount,until)=>{const old=map.get(key);map.set(key,old&&old.until>G.time&&old.amount>amount+1e-9?{amount:old.amount,until:old.until}:{amount,until:Math.max(until,old&&old.amount>=amount-1e-9?old.until:0)});};
 G.slow=(enemy,key,amount,seconds,fusion=false)=>{
  if(!G.alive(enemy)||!(amount>0)||!(seconds>0))return false;const r=G.rec(enemy,true);
  put(r.slows,key,Math.min(amount,r.boss?L.BossSlowCap:fusion?L.FusionSlowCap:L.SlowCap,r.elite?L.EliteSlowCap:1),G.time+seconds);G.stats.slows++;return true;
 };
 G.vulnerable=(enemy,key,amount,seconds)=>{
  if(!G.alive(enemy)||!(amount>0)||!(seconds>0))return false;const r=G.rec(enemy,true);
  put(r.vulns,key,Math.min(L.VulnerabilityCap,r.boss?Math.min(L.BossVulnerabilityCap,amount*L.BossVulnerabilityFactor):amount),G.time+seconds);G.stats.vulnerable++;return true;
 };
 G.root=(enemy,seconds)=>{
  if(!G.alive(enemy)||!(seconds>0))return false;const r=G.rec(enemy,true);
  if(r.boss||G.time<r.immuneUntil){G.stats.rootsRefused++;return false;}
  const t=Math.min(L.RootMax,seconds)*(r.elite?L.EliteRootFactor:1)*Math.pow(L.RootDiminish,r.roots);
  if(t<L.RootMin){G.stats.rootsRefused++;return false;}
  r.roots++;r.rootUntil=G.time+t;r.immuneUntil=r.rootUntil+L.RootRecovery;G.stats.roots++;return true;
 };
 G.slowOf=e=>{const r=G.rec(e);return r?strongest(r.slows,G.time):0;};
 G.vulnOf=e=>{const r=G.rec(e);return r?strongest(r.vulns,G.time):0;};
 G.rooted=e=>{const r=G.rec(e);return !!r&&r.rootUntil>G.time;};
 G.speed=e=>G.records.size?G.rooted(e)?0:1-G.slowOf(e):1;
 G.damage=e=>G.records.size?1+G.vulnOf(e):1;
 // Effects of one hit. s: {Damage,Slow,SlowSeconds,Vulnerability,VulnerabilitySeconds,Root,Fusion}. Damage lands first.
 G.affect=(owner,key,e,s)=>{
  if(s.Damage>0){scene.__starCannon.deal(owner,e,s.Damage,false,'stack');}
  if(!G.alive(e))return;G.slow(e,key,s.Slow,s.SlowSeconds,s.Fusion);G.vulnerable(e,key,s.Vulnerability,s.VulnerabilitySeconds);if(s.Root>0)G.root(e,s.Root);G.stats.hits++;
 };
 G.near=(x,y,radius)=>get('Enemy').filter(e=>G.alive(e)&&Math.hypot(e.getCenterXInScene()-x,e.getCenterYInScene()-y)<=radius);
 G.order=list=>{const p=scene.__solarPrism.progressFn();return list.map(e=>[e,p(e)]).sort((a,b)=>b[1]-a[1]).map(q=>q[0]);};
 // Expanding ring: targets are chosen when it is released, each is affected when the front reaches it.
 G.wave=(owner,key,x,y,s,look={})=>{
  // Enemies without this tower's effect come first, then the ones furthest along the road.
  const list=G.order(G.near(x,y,s.Radius)),fresh=e=>{const r=G.rec(e);return r&&((r.slows.get(key)?.until||0)>G.time+.4||(r.vulns.get(key)?.until||0)>G.time+.4)?1:0;};
  const targets=list.map((e,i)=>[e,fresh(e),i]).sort((a,b)=>a[1]-b[1]||a[2]-b[2]).slice(0,s.Targets).map(q=>({e:q[0],id:q[0].getUniqueId(),d:Math.hypot(q[0].getCenterXInScene()-x,q[0].getCenterYInScene()-y)}));
  if(s.Root>0&&s.RootTargets<targets.length)targets.forEach((t,i)=>t.noRoot=i>=s.RootTargets);
  const w={owner,key,x,y,s,targets,age:0,life:s.TravelSeconds||L.WaveSeconds,look};G.waves.push(w);G.stats.waves++;G.stats.maxWaves=Math.max(G.stats.maxWaves,G.waves.length);
  G.flash(look.Texture||'GS_Pulse',x,y,s.Radius*.25,s.Radius*2.1,w.life+.12,look.Alpha??.85,look.Tint??0xffffff,{spin:.5,ring:true,z:look.Z});return targets.length;
 };
 // Standing field: refreshed every quarter second while keep() is true. One draw per field, none per enemy.
 G.field=(owner,key,x,y,s,seconds,keep,look={})=>{
  const f={owner,key,x,y,s,left:seconds,tick:0,keep,age:0,look,damage:0};G.fields.push(f);G.stats.maxFields=Math.max(G.stats.maxFields,G.fields.length);return f;
 };
 G.tick=dt=>{
  if(G.disposed)return;G.time+=dt;
  for(const w of [...G.waves]){
   w.age+=dt;const front=w.s.Radius*Math.min(1,w.age/w.life);
   for(const t of w.targets)if(!t.done&&t.d<=front){t.done=true;if(t.e.getUniqueId()===t.id&&get('Enemy').includes(t.e)&&G.alive(t.e))G.affect(w.owner,w.key,t.e,t.noRoot?{...w.s,Root:0}:w.s);}
   if(w.age>=w.life)G.waves.splice(G.waves.indexOf(w),1);
  }
  for(const f of [...G.fields]){
   f.left-=dt;f.age+=dt;if(f.left<=0||!f.keep()){f.ended=true;G.fields.splice(G.fields.indexOf(f),1);G.fadeField(f);continue;}
   f.tick-=dt;if(f.tick>0)continue;f.tick+=L.FieldTick;
   const list=G.near(f.x,f.y,f.s.Radius),hit=list.length>f.s.Targets?G.order(list).slice(0,f.s.Targets):list;
   for(const e of hit)G.affect(f.owner,f.key,e,{...f.s,Damage:(f.s.DPS||0)*L.FieldTick,SlowSeconds:L.FieldLinger,VulnerabilitySeconds:L.FieldLinger,Root:0});
  }
  const live=new Set(get('Enemy'));
  for(const r of [...G.records.values()])if(!live.has(r.enemy)||r.enemy.getUniqueId()!==r.id||!G.alive(r.enemy))G.drop(r);
 };
 // ---- drawing: additive sprites on the world layer, all pooled here
 G.root0=()=>scene.getLayer('').getRenderer().getRendererObject();
 G.sprite=(name,add=true)=>{const s=new PIXI.Sprite(G.texture(FX[name]||name));s.anchor.set(.5);if(add)s.blendMode=PIXI.BLEND_MODES.ADD;return s;};
 G.flash=(name,x,y,from,to,life,alpha=1,tint=0xffffff,o={})=>{
  const s=G.sprite(name);s.tint=tint;s.position.set(x,y);s.zIndex=o.z??14990;s.rotation=o.angle??Math.random()*6.28;G.root0().addChild(s);G.fx.push({s,from,to,life,alpha,age:0,spin:o.spin||0,ring:o.ring});
  if(G.fx.length>L.MaxFlashes)G.fx.shift().s.destroy();return s;
 };
 G.fadeField=f=>{if(f.view){f.fade=1;(G.fading=G.fading||[]).push(f);}};
 const iconOf=r=>r.rootUntil>G.time?'Rooted':strongest(r.vulns,G.time)>0?(strongest(r.slows,G.time)>0?'SlowVulnerable':'Vulnerable'):strongest(r.slows,G.time)>0?'Slowed':'';
 G.render=()=>{
  if(G.disposed)return;const dt=scene.getTimeManager().getElapsedTime()/1000,T=G.time,root=G.root0();
  for(const f of [...G.fx]){f.age+=dt;const p=f.age/f.life;if(p>=1||f.s.destroyed){if(!f.s.destroyed)f.s.destroy();G.fx.splice(G.fx.indexOf(f),1);continue;}
   const k=f.ring?p:1-Math.pow(1-p,2);f.s.width=f.s.height=Math.max(2,f.from+(f.to-f.from)*k);f.s.alpha=f.alpha*(f.ring?Math.min(1,(1-p)*2.2):1-p);f.s.rotation+=f.spin*dt;}
  for(const f of [...G.fields,...(G.fading||[])]){
   if(!f.view){f.view=new PIXI.Container();f.a=G.sprite(f.look.Texture||'GS_Field');f.b=G.sprite(f.look.Texture||'GS_Field');f.a.tint=f.b.tint=f.look.Tint??0xffffff;f.view.addChild(f.a,f.b);f.view.zIndex=f.look.Z??2;root.addChild(f.view);}
   if(f.fade!==undefined){f.fade-=dt*2.5;if(f.fade<=0){f.view.destroy({children:true,texture:false,baseTexture:false});G.fading.splice(G.fading.indexOf(f),1);continue;}}
   const k=Math.min(1,f.age*2.5),d=f.s.Radius*2.06*(1-Math.pow(1-k,3));f.view.position.set(f.x,f.y);f.a.width=f.a.height=d;f.b.width=f.b.height=d*.72;f.a.rotation=-T*.35;f.b.rotation=-T*.8;f.view.alpha=(f.look.Alpha??.6)*(f.fade??1)*(.9+.1*Math.sin(T*3));
  }
  for(const r of G.records.values()){
   const e=r.enemy,slow=strongest(r.slows,T),vuln=strongest(r.vulns,T),held=r.rootUntil>T,on=(slow>0||vuln>0||held)&&!e.isHidden();
   if(!r.view&&on){const v=r.view=new PIXI.Container();r.ring=G.sprite('GS_SlowRing');r.cage=G.sprite('GS_RootCage');r.crack=G.sprite('GS_Cracks');v.addChild(r.ring,r.cage,r.crack);root.addChild(v);}
   if(!r.view)continue;r.view.visible=on;
   const icon=on?iconOf(r):'';
   if(icon&&!r.icon){const o=scene.createObject('GravityStatusIcon');if(o){o.setLayer('');r.icon=o;r.iconId=o.getUniqueId();}}
   if(r.icon&&!icon){scene.__enemyStatusIcons?.remove(e,'Gravity',r.id);r.icon.deleteFromScene();r.icon=null;r.shown='';}
   if(r.icon&&icon!==r.shown){r.shown=icon;r.icon.setAnimationName(icon);}
   if(r.icon)scene.__enemyStatusIcons?.set(e,'Gravity',r.icon,L.IconSize,40);
   if(!on)continue;
   const size=Math.max(34,Math.min(120,Math.max(e.getWidth(),e.getHeight())*.82)),x=e.getCenterXInScene(),y=e.getCenterYInScene(),foot=y+e.getHeight()*.3;
   r.view.zIndex=e.getZOrder()+.05;
   r.ring.visible=slow>0&&!held;if(r.ring.visible){r.ring.position.set(x,foot);r.ring.width=size;r.ring.height=size*.5;r.ring.alpha=.5+.45*Math.min(1,slow/.5);}
   r.cage.visible=held;if(held){r.cage.position.set(x,y+e.getHeight()*.12);const q=size*(1.12+.05*Math.sin(T*14));r.cage.width=q;r.cage.height=q*.82;r.cage.alpha=.95;}
   r.crack.visible=vuln>0;if(vuln>0){r.crack.position.set(x,y);r.crack.width=r.crack.height=size*.72;r.crack.alpha=(.4+.45*Math.min(1,vuln/.25))*(.8+.2*Math.sin(T*6+r.id));}
  }
 };
 G.reset=()=>{for(const r of [...G.records.values()])G.drop(r);G.waves=[];for(const f of [...G.fields,...(G.fading||[])])f.view?.destroy({children:true,texture:false,baseTexture:false});G.fields=[];G.fading=[];for(const f of G.fx)if(!f.s.destroyed)f.s.destroy();G.fx=[];};
 G.dispose=()=>{if(G.disposed)return;G.reset();G.disposed=true;};
 if(!gdjs.__gravityCleanup){gdjs.__gravityCleanup=true;gdjs.callbacksRuntimeSceneUnloading.push(s=>s.__gravity?.dispose());}
}
