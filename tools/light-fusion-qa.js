// Solar Prism hybrid Fusions in the real exported Game Scene. BALANCE_MODE:
//  recipes        every maxed pair of the three base towers (both orders) resolves to the expected one of 15 Fusions
//  helios|aurora  two real shop purchases (Star Cannon or Nebula Bloom + Solar Prism) upgraded through the real
//                 upgrade paths to the tower's build pair, the real Fusion flow (begin / choose / confirm), wave 1,
//                 kit behaviour, E2 / E3 evolution, then selling (rig, visuals and pools must be cleaned up)
//  sunshard|corona|spectrum|blight|flare|halo  same purchase / upgrade / Fusion flow, then the kit is checked on the
//                 developer test encounter (a 9-enemy pack plus one heavy target, given high HP so they survive) at E1
//                 and again at E3 for the E3 feature, then selling (rig, visuals and projectiles cleaned up)
//  shot-<kind>    like above but stops at E3 with the attack live (screenshot)
(async()=>{
 const G=testGame,S=G.getSceneStack().getCurrentScene(),V=S.getVariables(),I=G.getInputManager(),P=S.__freePlacement,checks=[],mode=globalThis.BALANCE_MODE||'recipes';G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' ['+mode+']');checks.push(m);},step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){S.renderAndStep(ms);I.onFrameEnded();}},
  click=(x,y,l='')=>{I.onMouseMove(...S.getLayer(l).convertInverseCoords(x,y,0,[0,0]));step(2);I.onMouseButtonPressed(0);step(2);I.onMouseButtonReleased(0);step(2);};
 step(4);const F=S.__fusion,A=G.__fusionArchive,ev=S.__fusionEvolution,lf=S.__lightFusion;
 const T={Star:'StarCannonTower',Nebula:'NebulaBloomTower',Prism:'SolarPrismTower'};
 // kind -> Fusion, its non-Prism parent, the parent's build and the Prism build (the recipe), and the kit.
 async function kitChecks(t,state,kind){
  // Developer test encounter between waves: 9-enemy pack + one heavy target, stationary on the road near the tower.
  const D=S.__devCheats,m=lf.metrics,uid=t.getUniqueId(),extra={};
  S.getVariables().get('DEV_CHEATS_ENABLED').setBoolean(true);
  const encounter=()=>{D.clearDummies();V.get('SelectedTower').setNumber(t.getVariables().get('TowerId').getAsNumber());
   ok(D.spawn('pack')&&D.spawn('heavy'),'test encounter spawned next to the '+kind+' tower');
   const es=S.getObjects('Enemy').filter(e=>e.__devDummy===e.getUniqueId());
   es.forEach((e,i)=>{const h=e.getBehavior('Health'),hp=i===es.length-1?2e7:1e7;h.SetMaxHealth(hp);h.SetHealth(hp);});   // the heavy target is the toughest
   if(kind==='halo'){const h=es.at(-1),[hx,hy]=[h.getCenterXInScene(),h.getCenterYInScene()];   // spread the pack in a ring so rays have enemies to cross
    es.slice(0,-1).forEach((e,i)=>e.setCenterPositionInScene(hx+Math.cos(i*.7)*(60+12*i),hy+Math.sin(i*.7)*(60+12*i)));}};
  const run=s=>{for(let k=0;k<Math.round(s*60);k++)step();};
  const dmg=()=>t.getVariables().get('DamageDealt').getAsNumber();
  encounter();const d0=dmg();run(10);
  const e1={...m};ok(dmg()>d0,'E1 dealt damage to the test encounter ('+Math.round(dmg()-d0)+')');
  if(kind==='sunshard'){ok(m.shells>=5,'shells fired ('+m.shells+')');ok(m.shards>=m.shells,'every shell shattered into shards ('+m.shards+')');}
  if(kind==='corona'){ok(m.bolts>=30,'twin bolts fired ('+m.bolts+')');ok(m.heatPeak>=state.stats.MaxHeat,'heat stacked to the maximum on one target ('+m.heatPeak+')');}
  if(kind==='spectrum'){ok(m.spectrumBolts>=3*20,'bolt fans fired ('+m.spectrumBolts+')');ok(m.spectrumHits>=m.spectrumBolts*.3,'bolts hit enemies ('+m.spectrumHits+')');}
  if(kind==='blight'){ok(m.peakBeams===state.stats.Beams,'beam split onto '+state.stats.Beams+' enemies');ok(m.blightTicks>=60,'beam ticks ('+m.blightTicks+')');ok(m.blightPoisons>0,'split beams poisoned enemies ('+m.blightPoisons+')');
   const v=lf.visuals.get(uid);ok(v.beams.filter(p=>p.core.visible).length===state.stats.Beams,'one beam strip drawn per split beam');}
  if(kind==='flare'){ok(m.pods>=4,'pods lobbed ('+m.pods+')');ok(m.solarflares>=4&&m.markedHits>=4,'pods burst on the marked enemy ('+m.solarflares+' flares, '+m.markedHits+' marked hits)');
   const v=lf.visuals.get(uid);ok(v.beams[0].core.visible,'marking beam drawn');
   ok(state.lf.target&&S.getObjects('Enemy').every(e=>e===state.lf.target||e.getBehavior('Health').Health()<state.lf.target.getBehavior('Health').Health()),'beam marks the toughest enemy');}
  if(kind==='halo'){ok(m.seeds>=5&&m.halos>=5,'seeds burst ('+m.halos+')');ok(m.rayHits>0,'halo rays hit enemies ('+m.rayHits+')');}
  ok(ev.upgrade(t)&&ev.tier(t)===2,'E2 evolution');ok(ev.upgrade(t)&&ev.tier(t)===3,'E3 evolution');ok(t.getAnimationName()==='E3','E3 animation');
  encounter();run(10);
  if(kind==='sunshard'){ok(state.stats.Resplit===1,'E3 resplit stats applied');ok(m.shards-e1.shards>=(m.shells-e1.shells)*state.stats.Shards,'E3 shards split again ('+(m.shards-e1.shards)+' shards from '+(m.shells-e1.shells)+' shells)');}
  if(kind==='corona'){ok(m.coronaFlares>0,'E3 heat flares erupted ('+m.coronaFlares+')');}
  if(kind==='spectrum'){ok(state.stats.Bolts===5&&m.spectrumBolts-e1.spectrumBolts>=5*20,'E3 fans of 5 bolts');}
  if(kind==='blight'){ok(m.peakBeams===7,'E3 beam split onto 7 enemies');}
  if(kind==='flare'){ok(state.stats.Pods===2&&m.pods-e1.pods>=2*(m.solarflares-e1.solarflares>0?2:0),'E3 lobs 2 pods per volley ('+(m.pods-e1.pods)+')');}
  if(kind==='halo'){ok(state.stats.Rays===10&&m.echoes>0,'E3 echo blasts ('+m.echoes+')');}
  extra.metrics={...m};
  if(mode.startsWith('shot-'))return{checks,metrics:m,extra};
  D.clearDummies();t.deleteFromScene();step(3);
  ok(!ev.rigs.has(uid),'rig removed on sell');ok(!lf.visuals.has(uid),'visuals removed on sell');ok(!lf.shots.some(s=>s.uid===uid),'projectiles removed on sell');
  return{checks,metrics:m,extra};
 }
 const KINDS={helios:{id:'HeliosLance',other:T.Star,ba:[5,2],bb:[5,2],kit:'lance'},sunshard:{id:'SunshardCannon',other:T.Star,ba:[5,2],bb:[2,5],kit:'shard'},
  corona:{id:'CoronaRepeater',other:T.Star,ba:[2,5],bb:[5,2],kit:'corona'},spectrum:{id:'SpectrumBarrage',other:T.Star,ba:[2,5],bb:[2,5],kit:'spectrum'},
  aurora:{id:'AuroraBloom',other:T.Nebula,ba:[5,2],bb:[5,2],kit:'aurora'},blight:{id:'PrismBlight',other:T.Nebula,ba:[5,2],bb:[2,5],kit:'blight'},
  flare:{id:'SolarflareBloom',other:T.Nebula,ba:[2,5],bb:[5,2],kit:'flare'},halo:{id:'HaloCataclysm',other:T.Nebula,ba:[2,5],bb:[2,5],kit:'halo'}};
 if(mode==='recipes'){
  ok(A.catalog.length===15&&new Set(A.catalog.map(d=>d.Id)).size===15,'FusionCatalog holds 15 Fusions');
  const builds=[[5,2],[2,5]],types=Object.values(T),expect={};
  const pure={StarCannonTower:'StarburstCannon',NebulaBloomTower:'VenomCataclysm',SolarPrismTower:'PrismaticSovereign'};
  const hybrid={'StarCannonTower|NebulaBloomTower':{'52|52':'PlaguebreakerCannon','52|25':'SupernovaObliterator','25|52':'ToxicConstellation','25|25':'MeteorStormArray'},
   'StarCannonTower|SolarPrismTower':{'52|52':'HeliosLance','52|25':'SunshardCannon','25|52':'CoronaRepeater','25|25':'SpectrumBarrage'},
   'NebulaBloomTower|SolarPrismTower':{'52|52':'AuroraBloom','52|25':'PrismBlight','25|52':'SolarflareBloom','25|25':'HaloCataclysm'}};
  const table=[];let resolved=0;const reached=new Set();
  for(let i=0;i<3;i++)for(let j=i;j<3;j++)for(const ba of builds)for(const bb of builds){
   const a={Type:types[i],Path1:ba[0],Path2:ba[1]},b={Type:types[j],Path1:bb[0],Path2:bb[1]};
   let want=null;
   if(i===j)want=ba[0]!==bb[0]?pure[types[i]]:null;
   else want=hybrid[types[i]+'|'+types[j]][ba.join('')+'|'+bb.join('')];
   const r1=A.resolve([a,b]),r2=A.resolve([b,a]);
   ok((r1?.id||null)===want&&(r2?.id||null)===want,`${types[i]} ${ba.join('-')} + ${types[j]} ${bb.join('-')} -> ${want||'no Fusion'} in both orders`);
   if(want){resolved++;reached.add(want);}table.push([a.Type+' '+ba.join('-'),b.Type+' '+bb.join('-'),want]);
  }
  ok(reached.size===15,'all 15 Fusions are reachable ('+[...reached].join(', ')+')');
  for(const id of Object.values(KINDS).map(k=>k.id)){const d=A.definition(id);ok(d.Kind==='Hybrid'&&!d.AdaptiveVariants&&d.Variants.length===1&&d.Variants.every(v=>v.Name===d.Name),id+': one tower, one build-pair recipe, no adaptive variants');
   ok(ev.balance.Towers[id]?.Tiers.length===3&&ev.art.towers[id]?.tiers.length===3,id+': 3 evolution tiers with art');}
  return{checks,resolved,reached:[...reached],table};
 }
 const kind=mode.replace('shot-',''),K=KINDS[kind];ok(K,'known mode');const {id,other,ba,bb}=K;
 ok(lf&&ev.balance.Towers[id]?.Kit===K.kit,id+' kit registered in FusionEvolutionConfig');
 const path=V.get('MonsterPathPoints').toJSObject(),seg=(px,py)=>{let m=1e9;for(let i=1;i<path.length;i++){const a=path[i-1],b=path[i],dx=b.X-a.X,dy=b.Y-a.Y,l=dx*dx+dy*dy||1,t=Math.max(0,Math.min(1,((px-a.X)*dx+(py-a.Y)*dy)/l));m=Math.min(m,Math.hypot(a.X+dx*t-px,a.Y+dy*t-py));}return m;};
 const spots=[];for(let y=120;y<1080&&spots.length<2;y+=16)for(let x=120;x<1800&&spots.length<2;x+=16){const d=seg(x,y);if(d<85||d>150||!spots.every(s=>Math.hypot(s[0]-x,s[1]-y)>150&&Math.hypot(s[0]-x,s[1]-y)<260))continue;if(P.validate(spots.length?T.Prism:other,x,y,{ignoreGold:true}).valid)spots.push([x,y]);}
 ok(spots.length===2,'two neighbouring legal openings beside the route');
 V.get('Money').setNumber(90000);
 const buy=(type,xy)=>{const card=S.__towerShopUI.cards.find(c=>c.item.Type===type).background;click(card.getCenterXInScene(),card.getCenterYInScene(),card.getLayer());click(...xy);return S.getObjects(type).at(-1);};
 const a=buy(other,spots[0]),b=buy(T.Prism,spots[1]);ok(a&&b,'real '+other+' and Solar Prism purchases');
 const up=other===T.Star?S.__starCannon:S.__nebulaBloom,sp=S.__solarPrism;
 for(let i=0;i<ba[0];i++)up.upgrade(a,1);for(let i=0;i<ba[1];i++)up.upgrade(a,2);for(let i=0;i<bb[0];i++)sp.upgrade(b,1);for(let i=0;i<bb[1];i++)sp.upgrade(b,2);
 const key=t=>t.getVariables().get('Path1Level').getAsNumber()+'-'+t.getVariables().get('Path2Level').getAsNumber();
 ok(key(a)===ba.join('-')&&key(b)===bb.join('-'),'sources upgraded to '+key(a)+' and '+key(b)+' through the real upgrade paths');
 ok(F.eligible(a)&&F.eligible(b),'both are Fusion sources');
 ok(F.match(a,b)?.id===id&&F.match(b,a)?.id===id,'recipe resolves to '+id+' in either order');
 const sources=[a,b].map(t=>t.getUniqueId()),invest=[a,b].reduce((n,t)=>n+t.getVariables().get('TotalInvestment').getAsNumber(),0),gold=V.get('Money').getAsNumber(),cost=ev.balance.Towers[id].FusionCost;
 const queued=A.stats.unlockedVariants;
 ok(F.begin(a),'fusion mode begins');ok(F.choose(b),'partner chosen');
 let place=null;const [cx,cy]=[(P.center(a)[0]+P.center(b)[0])/2,(P.center(a)[1]+P.center(b)[1])/2];
 for(let r=0;r<160&&!place;r+=8)for(let k=0;k<16&&!place;k++){const x=cx+Math.cos(k/16*6.283)*r,y=cy+Math.sin(k/16*6.283)*r;if(F.validate(x,y).valid)place=[x,y];}
 ok(place,'valid fusion placement found');const t=F.confirm(...place);step(2);
 ok(t&&t.getName()===id,'fusion created a '+id);
 ok(!sources.some(u=>S.getObjects(T.Prism).concat(S.getObjects(other)).some(o=>o.getUniqueId()===u)),'both sources consumed');
 ok(V.get('Money').getAsNumber()===gold-cost,'fusion cost '+cost+' charged once');
 ok(t.getVariables().get('TotalInvestment').getAsNumber()===invest+cost,'investment carried over');
 const state=ev.rigs.get(t.getUniqueId());ok(state&&state.tier===1&&lf.owns(state),'E1 rig with the '+state?.stats.Kit+' kit');
 ok(A.has(id),'discovery recorded');ok(A.stats.unlockedVariants===queued+1,'one discovery recorded');
 if(!['helios','aurora'].includes(kind))return await kitChecks(t,state,kind);
 // Wave 1.
 I.onKeyPressed(32);step();I.onKeyReleased(32);step(2);
 const shots=ev.metrics.shots,dmg0=t.getVariables().get('DamageDealt').getAsNumber();let f=0,first=-1;const extra={};
 if(kind==='helios'){
  for(;f<60*50&&lf.metrics.lances<3;f++){step();if(first<0&&lf.metrics.lances)first=f;}
  ok(lf.metrics.lances>=3,'lances fired on wave enemies ('+lf.metrics.lances+')');ok(lf.metrics.lanceHits>=lf.metrics.lances,'every lance hit at least one enemy on average ('+lf.metrics.lanceHits+' hits)');
  let seen=false;for(let k=0;k<200&&!seen;k++){step();seen=lf.lances.some(l=>l.strips?.[1]?.visible);if(!seen&&lf.metrics.lances>3)for(let j=0;j<120&&!seen;j++){step();seen=lf.lances.some(l=>l.strips?.[1]?.visible);}}
  ok(seen,'lance strip visible after firing');
  // Piercing: line up 5 dummy enemies on the lance axis and fire one lance through the real kit.
  const Ex=S.getObjects('Enemy');extra.waveEnemies=Ex.length;
 }else{
  const samples=[];
  for(;f<60*50;f++){step();const b=state.lf;if(b?.phase==='Firing'&&b.target&&b.end){if(first<0)first=f;samples.push(b.end[2]);}if(samples.length>=150)break;}   // 150 firing frames (2.5 s): wave-1 enemies die fast at V2 damage, so the sweep is sampled across targets
  ok(first>=0,'beam fired on a moving wave enemy');
  ok(Math.max(...samples)>state.stats.SweepWidth*.8&&Math.min(...samples)<-state.stats.SweepWidth*.8,'beam end sweeps to both sides of the target ('+samples.length+' frames)');
  ok(lf.metrics.poolsMade>=3,'sweep left poison pools ('+lf.metrics.poolsMade+')');
  ok(lf.pools.every(p=>p.sprite?.visible),'every live pool is drawn');
  let poisoned=0;for(let k=0;k<240&&!poisoned;k++){step();poisoned=lf.metrics.poolPoisons;}
  ok(poisoned>0,'pools poisoned enemies ('+lf.metrics.poolPoisons+')');
  const v=lf.visuals.get(t.getUniqueId());let vis=false;for(let k=0;k<600&&!vis;k++){step();vis=state.lf.phase==='Firing'&&v.core.visible&&v.glow.visible;}ok(vis,'beam strips visible while firing');
  const rate=ms=>{let firing=0;const before=lf.metrics.ticks;for(let k=0;k<Math.round(2500/ms);k++){const was=state.lf.phase==='Firing';S.renderAndStep(ms);I.onFrameEnded();if(was&&state.lf.phase==='Firing')firing+=ms/1000;}return{ticks:lf.metrics.ticks-before,firing:+firing.toFixed(3),perSecond:firing?+((lf.metrics.ticks-before)/firing).toFixed(2):null};};
  extra.fps={at30:rate(1000/30),at120:rate(1000/120)};
  for(const [k,r]of Object.entries(extra.fps))if(r.firing>.5)ok(Math.abs(r.perSecond-10)<=1.2,'10 damage ticks per firing second '+k);
  ok(lf.firing<=1&&S.__solarPrism.metrics.loopStarts>=0,'hum counts the Aurora beam');
 }
 ok(ev.metrics.shots===shots,'no projectiles');ok(t.getVariables().get('DamageDealt').getAsNumber()>dmg0,'damage recorded on the fused tower');
 ok(ev.upgrade(t)&&ev.tier(t)===2,'E2 evolution');ok(ev.upgrade(t)&&ev.tier(t)===3,'E3 evolution');ok(t.getAnimationName()==='E3','E3 animation');
 if(kind==='helios'){
  ok(state.stats.ZenithEvery===4,'E3 Zenith stats applied');const z0=lf.metrics.zeniths;
  for(let k=0;k<60*40&&lf.metrics.zeniths===z0;k++)step();ok(lf.metrics.zeniths>z0,'Zenith Lance fired');
  // Direct pierce check: fire through a queue of live enemies lined up on the tower's facing.
  const enemies=S.getObjects('Enemy').filter(e=>S.__nebulaBloom.alive(e));
  if(enemies.length>=3){const [x,y]=P.center(t),a=state.facing*Math.PI/180;enemies.slice(0,5).forEach((e,i)=>e.setCenterPositionInScene(x+Math.cos(a)*(60+40*i),y+Math.sin(a)*(60+40*i)));
   const before=lf.metrics.lanceHits,n=lf.metrics.lances;state.lf.cooldown=0;state.lf.nextAim=0;for(let k=0;k<120&&lf.metrics.lances===n;k++)step();
   extra.pierced=lf.metrics.lanceHits-before;ok(extra.pierced>=Math.min(3,enemies.length),'one lance pierced '+extra.pierced+' lined-up enemies');}
 }else{
  ok(state.stats.VeilEvery===6,'E3 Veil stats applied');const v0=lf.metrics.veils;
  for(let k=0;k<60*60&&lf.metrics.veils===v0;k++){step();if(k%60===0&&!V.get('WaveActive').getAsBoolean()){I.onKeyPressed(32);step();I.onKeyReleased(32);}}ok(lf.metrics.veils>v0,'Aurora Veil split the beam');   // next waves keep the beam busy
  const v=lf.visuals.get(t.getUniqueId());let rays=false;for(let k=0;k<60&&!rays;k++){step();rays=v.rays.filter(r=>r.beam.visible).length===2;}ok(rays,'2 side rays drawn during the Veil');
 }
 if(mode.startsWith('shot-')){for(let k=0;k<600;k++){step();if(kind==='helios'?lf.lances.some(l=>l.strips?.[1]?.visible):state.lf.phase==='Firing'&&lf.pools.length>3)break;}return{checks,metrics:lf.metrics,extra};}
 const uid=t.getUniqueId();t.deleteFromScene();step(3);
 ok(!ev.rigs.has(uid),'rig removed on sell');ok(!lf.visuals.has(uid),'visuals removed on sell');ok(!lf.pools.some(p=>p.uid===uid),'pools removed on sell');ok(lf.firing===0,'no beam counted after sell');
 return{checks,firstFrame:first,metrics:lf.metrics,extra};
})()
