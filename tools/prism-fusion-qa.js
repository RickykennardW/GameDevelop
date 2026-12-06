// Prismatic Sovereign in the real exported Game Scene: two real Solar Prism shop purchases (upgraded to 5-2 and 2-5),
// the real Fusion flow (begin / choose / confirm), the original wave 1, beam tracking + refraction chains, E2/E3
// evolution, frame-rate independent damage ticks, then selling (beam visuals and rig must be cleaned up).
// BALANCE_MODE=shot stops while the E3 beam is live (screenshot).
(async()=>{
 const G=testGame,S=G.getSceneStack().getCurrentScene(),V=S.getVariables(),I=G.getInputManager(),P=S.__freePlacement,sp=S.__solarPrism,checks=[];G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m);checks.push(m);},step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){S.renderAndStep(ms);I.onFrameEnded();}},
  click=(x,y,l='')=>{I.onMouseMove(...S.getLayer(l).convertInverseCoords(x,y,0,[0,0]));step(2);I.onMouseButtonPressed(0);step(2);I.onMouseButtonReleased(0);step(2);};
 step(4);const F=S.__fusion,A=G.__fusionArchive,ev=S.__fusionEvolution,pf=S.__prismFusion;
 ok(pf&&ev.balance.Towers.PrismaticSovereign?.Kit==='prism','prism kit registered in FusionEvolutionConfig');
 ok(A.definition('PrismaticSovereign')?.Variants[0].Recipe.length===2,'Prism+Prism recipe in FusionCatalog');
 const path=V.get('MonsterPathPoints').toJSObject(),seg=(px,py)=>{let m=1e9;for(let i=1;i<path.length;i++){const a=path[i-1],b=path[i],dx=b.X-a.X,dy=b.Y-a.Y,l=dx*dx+dy*dy||1,t=Math.max(0,Math.min(1,((px-a.X)*dx+(py-a.Y)*dy)/l));m=Math.min(m,Math.hypot(a.X+dx*t-px,a.Y+dy*t-py));}return m;};
 const spots=[];for(let y=120;y<1080&&spots.length<2;y+=16)for(let x=120;x<1800&&spots.length<2;x+=16){const d=seg(x,y);if(d<85||d>150||!spots.every(s=>Math.hypot(s[0]-x,s[1]-y)>150&&Math.hypot(s[0]-x,s[1]-y)<260))continue;if(P.validate('SolarPrismTower',x,y,{ignoreGold:true}).valid)spots.push([x,y]);}
 ok(spots.length===2,'two neighbouring legal openings beside the route');
 const card=S.__towerShopUI.cards.find(c=>c.item.Type==='SolarPrismTower').background;
 for(const s of spots){click(card.getCenterXInScene(),card.getCenterYInScene(),card.getLayer());click(...s);}
 const [a,b]=S.getObjects('SolarPrismTower');ok(a&&b,'two real Solar Prism purchases');
 V.get('Money').setNumber(80000);for(let i=0;i<5;i++)sp.upgrade(a,1);for(let i=0;i<2;i++)sp.upgrade(a,2);for(let i=0;i<2;i++)sp.upgrade(b,1);for(let i=0;i<5;i++)sp.upgrade(b,2);
 const key=t=>t.getVariables().get('Path1Level').getAsNumber()+'-'+t.getVariables().get('Path2Level').getAsNumber();
 ok(key(a)==='5-2'&&key(b)==='2-5','sources upgraded to 5-2 and 2-5');
 ok(F.eligible(a)&&F.eligible(b),'both Solar Prisms are Fusion sources');
 ok(F.match(a,b)?.id==='PrismaticSovereign'&&F.match(b,a)?.id==='PrismaticSovereign','recipe resolves in either order');
 const sources=[a,b].map(t=>t.getUniqueId()),invest=[a,b].reduce((n,t)=>n+t.getVariables().get('TotalInvestment').getAsNumber(),0),gold=V.get('Money').getAsNumber();
 ok(F.begin(a),'fusion mode begins');ok(F.choose(b),'partner chosen');
 let place=null;const [cx,cy]=[(P.center(a)[0]+P.center(b)[0])/2,(P.center(a)[1]+P.center(b)[1])/2];
 for(let r=0;r<160&&!place;r+=8)for(let k=0;k<16&&!place;k++){const x=cx+Math.cos(k/16*6.283)*r,y=cy+Math.sin(k/16*6.283)*r;if(F.validate(x,y).valid)place=[x,y];}
 ok(place,'valid fusion placement found');const t=F.confirm(...place);step(2);
 ok(t&&t.getName()==='PrismaticSovereign','fusion created a PrismaticSovereign');
 ok(!S.getObjects('SolarPrismTower').some(o=>sources.includes(o.getUniqueId())),'both sources consumed');
 ok(V.get('Money').getAsNumber()===gold-ev.balance.Towers.PrismaticSovereign.FusionCost,'fusion cost charged once');
 ok(t.getVariables().get('TotalInvestment').getAsNumber()===invest+ev.balance.Towers.PrismaticSovereign.FusionCost,'investment carried over');
 const state=ev.rigs.get(t.getUniqueId());ok(state&&state.tier===1&&state.stats.Kit==='prism','E1 rig with prism kit');
 ok(A.hasVariant('PrismaticSovereign','fusion'),'discovery recorded');
 // Wave 1: the beam must fire, follow the moving target every frame and never spawn projectiles.
 I.onKeyPressed(32);step();I.onKeyReleased(32);step(2);
 const samples=[],shotsBefore=ev.metrics.shots;let fire=-1,f=0;
 for(;f<60*45;f++){step();const b=state.pf;if(b?.phase==='Firing'&&b.target&&b.beam){if(fire<0)fire=f;samples.push(Math.hypot(b.beam.tx-b.target.getCenterXInScene(),b.beam.ty-b.target.getCenterYInScene()));}if(fire>=0&&f>fire+90)break;}
 ok(fire>=0,'beam fired on a moving wave enemy');ok(samples.every(e=>e<.01),'beam end on the moving target every frame ('+samples.length+')');
 ok(ev.metrics.shots===shotsBefore,'no projectiles');ok(t.getVariables().get('DamageDealt').getAsNumber()>0,'damage recorded on the fused tower');
 for(let k=0;k<600&&state.pf.phase!=='Firing';k++)step();
 const v=pf.visuals.get(t.getUniqueId());ok(state.pf.phase==='Firing'&&v&&(v.core.visible||v.over.visible)&&v.glow.visible,'beam strip visible while firing');
 // Fixed-timestep damage: ticks per second of firing must stay 10 at 30 fps and at 120 fps.
 const rate=ms=>{let firing=0;const before=pf.metrics.ticks;for(let k=0;k<Math.round(2500/ms);k++){const was=state.pf.phase==='Firing';S.renderAndStep(ms);I.onFrameEnded();if(was&&state.pf.phase==='Firing')firing+=ms/1000;}return{ticks:pf.metrics.ticks-before,firing:+firing.toFixed(3),perSecond:firing?+((pf.metrics.ticks-before)/firing).toFixed(2):null};};
 const fps={at30:rate(1000/30),at120:rate(1000/120)};
 for(const [k,r]of Object.entries(fps))if(r.firing>.5)ok(Math.abs(r.perSecond-10)<=1.2,'10 damage ticks per firing second '+k);
 // Evolution E2/E3 through the native evolution purchase.
 ok(ev.upgrade(t)&&ev.tier(t)===2,'E2 evolution');ok(ev.upgrade(t)&&ev.tier(t)===3,'E3 evolution');
 ok(state.stats.Chains===4&&state.stats.CoronationEvery===7,'E3 stats applied');ok(t.getAnimationName()==='E3','E3 animation');
 if(globalThis.BALANCE_MODE==='shot'){for(let k=0;k<600;k++){step();if(state.pf.phase==='Firing'&&state.pf.chains.length)break;}return{checks,fps,metrics:pf.metrics,phase:state.pf.phase,chains:state.pf.chains.length};}
 // Selling: the native panel path deletes the owner; rig and beam visuals must go with it.
 const uid=t.getUniqueId();t.deleteFromScene();step(3);
 ok(!ev.rigs.has(uid),'rig removed on sell');ok(!pf.visuals.has(uid),'beam visuals removed on sell');ok(pf.firing===0,'no beam counted after sell');
 return{checks,fireFrame:fire,beamSamples:samples.length,fps,metrics:pf.metrics,spMetrics:{loopStarts:sp.metrics.loopStarts,loopStops:sp.metrics.loopStops}};
})()
