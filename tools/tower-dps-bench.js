// Tower DPS bench (Balance V2): every base build and every Fusion tier against the developer test targets.
//   python -B tools/balance-browser.py tools/tower-dps-bench.js OUT.json --levels [--mode=base|fusionA|fusionB]
// base: every base build. fusionA: recipes 1-5, fusionB: recipes 6-9, fusionC: recipes 10-15 (the build-specific Solar
// Prism hybrids), only:Id,Id: just those Fusions, fusionD|fusionE: the 13 Gravity Spire Fusions (each mode also measures the parent builds it needs).
// No mode runs everything in one browser session (long; the split modes are safer).
// Runs inside mission 3-1 (entered through the real Levels screen). Towers are bought through the real shop, upgraded with
// the real upgrade functions, fused with the real Tactical Fusion flow and evolved with the real Evolution call.
// Targets are the DEV cheat dummies (stationary on the road next to the tower): one high-HP target (armor 0 and armor 15)
// and the 9-target AoE pack. Measured as HP actually removed per second after a 3 s warm-up.
// Gold for the bench is set directly: this measures power, it is not a mission balance claim.
(async()=>{
 const G=testGame,I=G.getInputManager(),stack=G.getSceneStack();let S=stack.getCurrentScene();G.pause(true);
 const wait=ms=>new Promise(r=>setTimeout(r,ms)),step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){stack.step(ms);I.onFrameEnded();}};
 const click=(x,y,l='')=>{I.onMouseMove(...S.getLayer(l).convertInverseCoords(x,y,0,[0,0]));step(2);I.onMouseButtonPressed(0);step(2);I.onMouseButtonReleased(0);step(2);};
 step(4);const C=G.__campaign;C.save.PrologueDone=true;C.save.Completed=Object.fromEntries(C.config.Levels.map(l=>[l.Id,true]));
 const U=S.__levelsUI;U.chooseChapter(3);U.chooseLevel('3-1');step(3);click(U.launch.rect.x+U.launch.rect.w/2,U.launch.rect.y+U.launch.rect.h/2,'CampaignUI');
 for(let k=0;k<400&&stack.getCurrentScene()?.getName()!=='Game Scene';k++){step();await wait(3);}S=stack.getCurrentScene();step(6);await wait(60);
 const V=S.getVariables(),P=S.__freePlacement,F=S.__fusion,ev=S.__fusionEvolution,D=S.__devCheats;
 const T={star:'StarCannonTower',bloom:'NebulaBloomTower',prism:'SolarPrismTower',gravity:'GravitySpireTower'},sys={StarCannonTower:S.__starCannon,NebulaBloomTower:S.__nebulaBloom,SolarPrismTower:S.__solarPrism,GravitySpireTower:S.__gravitySpire};
 const path=V.get('MonsterPathPoints').toJSObject();
 const seg=(px,py)=>{let m=1e9;for(let i=1;i<path.length;i++){const a=path[i-1],b=path[i],dx=b.X-a.X,dy=b.Y-a.Y,l=dx*dx+dy*dy||1,t=Math.max(0,Math.min(1,((px-a.X)*dx+(py-a.Y)*dy)/l));m=Math.min(m,Math.hypot(a.X+dx*t-px,a.Y+dy*t-py));}return m;};
 // Two neighbouring sites next to the road; the first pair on this route where both a tower and its Fusion fit.
 const free=[],spots=[];for(let y=160;y<1000;y+=12)for(let x=300;x<1600;x+=12){const d=seg(x,y);if(d>=70&&d<=135&&Object.values(T).every(t=>P.validate(t,x,y,{cost:0}).valid))free.push([x,y]);}
 for(const a of free){const b=free.find(q=>{const d=Math.hypot(q[0]-a[0],q[1]-a[1]);return d>=130&&d<=260;});if(b){spots.push(a,b);break;}}
 if(spots.length<2)throw Error('no bench spots');
 const buy=(type,xy)=>{V.get('Money').setNumber(1e6);const card=S.__towerShopUI.cards.find(c=>c.item.Type===type).background;click(card.getCenterXInScene(),card.getCenterYInScene(),card.getLayer());click(...xy);return S.getObjects(type).at(-1);};
 const lv=(t,p)=>t.getVariables().get('Path'+p+'Level').getAsNumber();
 const build=(type,xy,a,b)=>{const t=buy(type,xy);for(const [p,n] of [[1,Math.min(a,2)],[2,Math.min(b,2)],[1,a],[2,b]])while(lv(t,p)<n)if(!sys[type].upgrade(t,p))throw Error('upgrade '+type);return t;};
 const clear=()=>{for(const t of P.towers().slice())t.deleteFromScene();D.clearDummies?.();for(const e of S.getObjects('Enemy').slice())e.deleteFromScene();step(3);};
 const measure=(tower)=>{
  const out={};V.get('SelectedTower').setNumber(tower.getVariables().get('TowerId').getAsNumber());step(2);
  for(const [kind,armor,label] of [['heavy',0,'single'],['heavy',15,'armored'],['pack',0,'pack']]){
   D.clearDummies?.();for(const e of S.getObjects('Enemy').slice())e.deleteFromScene();step(2);
   V.get('SelectedTower').setNumber(tower.getVariables().get('TowerId').getAsNumber());
   if(!D.spawn(kind))throw Error('dummy spawn '+kind);
   const es=S.getObjects('Enemy').filter(e=>e.__devDummy===e.getUniqueId());for(const e of es){const h=e.getBehavior('Health');h.SetMaxHealth(1e7);h.SetHealth(1e7);h.SetFlatDamageReduction(armor);}
   step(180);const hp=()=>es.reduce((n,e)=>n+e.getBehavior('Health').Health(),0),h0=hp();step(600);out[label]=+((h0-hp())/10).toFixed(1);
  }
  D.clearDummies?.();return out;
 };
 const rows=[];
 const mode=globalThis.BALANCE_MODE||'all',builds=mode==='base'||mode==='all'?[[0,0],[2,2],[3,2],[5,2],[2,5]]:[[5,2],[2,5]];
 for(const [name,type] of Object.entries(T))for(const [a,b] of builds){
  clear();const t=build(type,spots[0],a,b);const invest=t.getVariables().get('TotalInvestment').getAsNumber();
  rows.push({build:name+' '+a+'-'+b,invest,...measure(t)});console.log('BALANCE PROGRESS '+JSON.stringify(rows.at(-1)));await wait(0);
 }
 const recipes=[['StarburstCannon',[T.star,5,2],[T.star,2,5]],['VenomCataclysm',[T.bloom,5,2],[T.bloom,2,5]],['PlaguebreakerCannon',[T.star,5,2],[T.bloom,5,2]],
  ['SupernovaObliterator',[T.star,5,2],[T.bloom,2,5]],['ToxicConstellation',[T.star,2,5],[T.bloom,5,2]],['MeteorStormArray',[T.star,2,5],[T.bloom,2,5]],
  ['PrismaticSovereign',[T.prism,5,2],[T.prism,2,5]],['HeliosLance',[T.star,5,2],[T.prism,5,2]],['AuroraBloom',[T.bloom,5,2],[T.prism,5,2]],
  ['SunshardCannon',[T.star,5,2],[T.prism,2,5]],['CoronaRepeater',[T.star,2,5],[T.prism,5,2]],['SpectrumBarrage',[T.star,2,5],[T.prism,2,5]],
  ['PrismBlight',[T.bloom,5,2],[T.prism,2,5]],['SolarflareBloom',[T.bloom,2,5],[T.prism,5,2]],['HaloCataclysm',[T.bloom,2,5],[T.prism,2,5]]];
 const gravity=[['InfiniteSingularity','g52','g25'],['GravitonArtillery','s52','g52'],['EventHorizonArray','s25','g52'],['GravitonDestroyer','s52','g25'],['OrbitalBarrage','s25','g25'],['AbyssalPlague','b25','g52'],['EntropyVortex','b52','g52'],['ToxicSupernova','b25','g25'],['DecayHorizon','b52','g25'],['GravitationalEclipse','p52','g52'],['SingularityLance','p52','g25'],['AstralLens','p25','g25'],['PrismaticVortex','p25','g52']]
  .map(([id,...p])=>[id,...p.map(s=>[{s:T.star,b:T.bloom,p:T.prism,g:T.gravity}[s[0]],+s[1],+s[2]])]);
 const chosen=mode==='base'?[]:mode==='fusionA'?recipes.slice(0,5):mode==='fusionB'?recipes.slice(5,9):mode==='fusionC'?recipes.slice(9):mode==='fusionD'?gravity.slice(0,7):mode==='fusionE'?gravity.slice(7):mode.startsWith('only:')?[...recipes,...gravity].filter(r=>mode.slice(5).split(',').includes(r[0])):recipes;
 for(const [id,A,B] of chosen){
  clear();const a=build(A[0],spots[0],A[1],A[2]),b=build(B[0],spots[1],B[1],B[2]);
  const parents=[A,B].map(([type,x,y])=>rows.find(r=>r.build===Object.keys(T).find(k=>T[k]===type)+' '+x+'-'+y));
  const m=F.match(a,b);if(!m||m.id!==id)throw Error('recipe '+id+' got '+(m&&m.id));
  V.get('Money').setNumber(1e6);if(!F.begin(a)||!F.choose(b))throw Error('fusion flow '+id);
  const t=F.confirm(...spots[0]);step(30);if(!t)throw Error('fusion confirm '+id);
  for(let tier=1;tier<=ev.maxTier(id);tier++){
   if(tier>1){V.get('Money').setNumber(1e6);if(!ev.upgrade(t))throw Error('evolve '+id);step(30);}
   const invest=t.getVariables().get('TotalInvestment').getAsNumber();
   const r={build:id+' '+ev.tierLabel(id,tier),invest,...measure(t)};
   if(tier===1)r.parents={single:parents[0].single+parents[1].single,armored:parents[0].armored+parents[1].armored,pack:parents[0].pack+parents[1].pack};
   rows.push(r);console.log('BALANCE PROGRESS '+JSON.stringify(r));await wait(0);
  }
 }
 return{mode,spots,rows};
})()
