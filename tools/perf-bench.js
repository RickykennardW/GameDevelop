// Performance bench: one fixed, crowded battle measured with GDevelop's own profiler (the same gdjs.Profiler the Debugger tab shows).
//   python -B tools/perf-bench.py OUT.json [--runs=5] [--preview=DIR] [--cpu=FILE.cpuprofile]
// Mission 4-3 (Frostvoid), waves 21-23 called together, 16 maxed towers and 6 evolved Fusions. Random numbers are seeded and
// the game is stepped by hand at 1/60 s, so every run and every version plays the same 600 frames. Enemies get 1000x health
// and lives are unlimited only here, so the crowd stays on the road while it is measured.
(async()=>{
 const G=testGame,I=G.getInputManager(),checks=[],info={},shots={},mode=globalThis.BALANCE_MODE||'core',wait=ms=>new Promise(r=>setTimeout(r,ms));let S=G.getSceneStack().getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' | '+JSON.stringify(info).slice(-900));checks.push(m);},step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){G.getSceneStack().step(ms);I.onFrameEnded();}};
 const move=(x,y,layer='CampaignUI')=>{I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step();};
 const click=(x,y,layer='CampaignUI')=>{move(x,y,layer);I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step();},button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 const key=code=>{I.onKeyPressed(code);step();I.onKeyReleased(code);step(2);};
 const enter=async name=>{const old=S;for(let i=0;i<600;i++){step();const c=G.getSceneStack().getCurrentScene();if(c&&c!==old&&c.getName()===name)break;await wait(5);}S=G.getSceneStack().getCurrentScene();step(4);ok(S!==old&&S.getName()===name,'scene '+name);};
 const V=()=>S.getVariables(),num=n=>V().get(n).getAsNumber(),yes=n=>V().get(n).getAsBoolean(),W=()=>S.__waveManager,K=()=>S.__waveControl,E=()=>S.getObjects('Enemy'),T=()=>S.getTimeManager().getTimeScale();
 const rectOf=id=>id==='Play'||id==='Index'?(o=>[o.getX(),o.getY(),o.getWidth(),o.getHeight()])(S.getObjects(id==='Play'?'ShopPlayButton':'ShopIndexButton')[0]):S.__towerShopUI.options.find(o=>o.id===id).rect;
 const press=id=>{const r=rectOf(id);click(r[0]+r[2]/2,r[1]+r[3]/2,'UI');};
 step(4);const C=G.__campaign,L=G.__i18n;C.save.PrologueDone=true;C.revealSecret?.();C.introShown=new Set(C.config.Levels.map(l=>l.Id));
 const skip=async()=>{for(let i=0;i<220&&S.__missionStory?.modal?.();i++){const M=S.__missionStory;if(M.d.root.visible&&M.d.next.rect)button(M.d.next);else if(M.skip?.visible&&M.skip.rect)button(M.skip);step(4,33);if(i%20===0)await wait(5);}step(5);};
 const launch=async id=>{const lv=C.known.get(id);C.save.Completed=Object.fromEntries(C.config.Levels.filter(l=>l.Index<lv.Index).map(l=>[l.Id,true]));C.persist();const U=S.__levelsUI;U.chooseChapter(lv.Chapter);U.chooseLevel(id);step(3);button(U.launch);await enter('Game Scene');await wait(500);step(20);await skip();};
 const GS=()=>S.__gravitySpire,TYPE='GravitySpireTower';
 const site=(type,range,skip=[])=>{const P=S.__freePlacement,path=V().get('MonsterPathPoints').toJSObject(),pts=[];for(let i=1;i<path.length;i++){const a=path[i-1],b=path[i],n=Math.ceil(Math.hypot(b.X-a.X,b.Y-a.Y)/12);for(let k=0;k<n;k++)pts.push([a.X+(b.X-a.X)*k/n,a.Y+(b.Y-a.Y)*k/n]);}
  let best=null;for(let y=180;y<960;y+=20)for(let x=200;x<1700;x+=20){if(skip.some(q=>Math.hypot(q[0]-x,q[1]-y)<140)||!P.validate(type,x,y,{cost:0,ignoreGold:true}).valid)continue;const n=pts.filter(p=>Math.hypot(p[0]-x,p[1]-y)<range).length;if(!best||n>best.n)best={x,y,n};}return best;};
 const make=(type,a=0,b=0,skip=[])=>{const q=site(type,type===TYPE?170:200,skip),P=S.__freePlacement,before=new Set(S.getObjects(type)),gold=num('Money');V().get('Money').setNumber(1e7);
  const card=S.__towerShopUI.cards.find(c=>c.item.Type===type);click(card.background.getX()+40,card.background.getY()+50,'UI');ok(P.active&&P.type===type,'shop card selects '+type);click(q.x,q.y,'');step(2);
  const t=S.getObjects(type).find(o=>!before.has(o));ok(!!t,'placed '+type+' at '+q.x+','+q.y);const sys=type===TYPE?GS():type==='StarCannonTower'?S.__starCannon:type==='NebulaBloomTower'?S.__nebulaBloom:S.__solarPrism;
  for(let i=0;i<a;i++)ok(sys.upgrade(t,1),'up1');for(let i=0;i<b;i++)ok(sys.upgrade(t,2),'up2');V().get('Money').setNumber(gold);t.__site=[q.x,q.y];step();return t;};
 let seed=7;Math.random=()=>{seed=seed*1664525+1013904223>>>0;return seed/4294967296;};
 await launch('4-3');V().get('Lives').setNumber(1e6);V().get('DEV_CHEATS_ENABLED').setBoolean(true);
 const EV=()=>S.__fusionEvolution,P=()=>S.__freePlacement,used=[],types=['StarCannonTower','NebulaBloomTower','SolarPrismTower',TYPE];
 for(const id of ['SupernovaObliterator','PrismBlight','SpectrumBarrage','AbyssalPlague','AstralLens','EntropyVortex']){
  let spot=null;for(let y=180;y<960&&!spot;y+=24)for(let x=200;x<1700&&!spot;x+=24)if(!used.some(q=>Math.hypot(q[0]-x,q[1]-y)<150)&&P().validate(id,x,y,{cost:0,ignoreGold:true}).valid)spot=[x,y];ok(!!spot,'room for '+id);
  const t=S.createObject(id);t.setLayer('');t.setPosition(spot[0]-(P().center(t)[0]-t.getX()),spot[1]-(P().center(t)[1]-t.getY()));t.getVariables().get('TowerId').setNumber(900+used.length);EV().apply(t,EV().maxTier(id));used.push(spot);step();}
 let towers=0;for(let k=0;k<16;k++){const type=types[k%4],q=site(type,200,used);if(!q)continue;const t=make(type,k%8<4?5:2,k%8<4?2:5,used);used.push(t.__site);towers++;}
 V().get('Wave').setNumber(20);V().get('LastRewardedWave').setNumber(20);V().get('SelectedTower').setNumber(0);P().stop();step(5);
 const strong=()=>{for(const e of E())if(!e.__perf){e.__perf=1;const h=e.getBehavior('Health');h.SetMaxHealth(h.MaxHealth()*1000);h.SetHealth(h.MaxHealth());}};
 for(let w=0;w<3;w++){press('Play');for(let i=0;i<90;i++){step();strong();}}
 for(let i=0;i<1300;i++){step();strong();if(i%100===0)await wait(0);}
 info.enemies=E().length;info.towers=towers;info.fusions=6;info.wave=num('Wave');
 const ext=S.getGame().getRenderer().getPIXIRenderer().gl?.getExtension('WEBGL_debug_renderer_info');info.gpu=ext?G.getRenderer().getPIXIRenderer().gl.getParameter(ext.UNMASKED_RENDERER_WEBGL):'';
 globalThis.__PERF=()=>{let p=null;S.startProfiler(x=>p=x);for(let i=0;i<600;i++){step();strong();}S.stopProfiler();const t=p.getFrameTimes().slice().sort((a,b)=>a-b);
  const flat=(m,d=0,o={})=>{for(const k in m.subsections){o[(d?'  ':'')+k]=+m.subsections[k].time.toFixed(3);if(d<1)flat(m.subsections[k],d+1,o);}return o;};
  const avg=p.getFramesAverageMeasures();return{avg:+avg.time.toFixed(3),p95:+t[570].toFixed(3),max:+t[599].toFixed(3),enemies:E().length,sections:flat(avg),
   state:E().map(e=>[Math.round(e.getX()*100),Math.round(e.getY()*100),Math.round(e.getBehavior('Health').Health())]).join('|')};};
 return{info};
})()
