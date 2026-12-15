// The 13 Gravity Spire FUSIONS, in the real game scene through the real shop, upgrades and Tactical Fusion flow.
//   python -B tools/balance-browser.py tools/gravity-fusion-qa.js validation/gravity-fusion.json --levels [--mode=..]
//   recipes   every maxed pair of the four towers resolves to the expected one of 28 Fusions (or to none), both orders; cancel keeps everything
//   kits[:Id,Id]   buy, upgrade, fuse, fight in all four forms, special moves, status caps, sale leaves nothing behind (default: all 13)
//   ref:Id,Id the same damage measurement for older Fusions (balance reference)
//   boss      the Fusions against a boss: caps, and a stunned or frozen Fusion stops completely
//   load      all 13 at E3 firing together: frame cost, pool limits, restart
//   shots[:Id,Id] pictures of every form      panel / panel-id   selected tower panel and Archive pages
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
 const menu=id=>{step();const b=S.__pauseUI.buttons.find(b=>b.id===id);ok(!!b.rect,'pause menu shows '+id);click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2,'GameOverUI');step();};
 const gear=()=>{const r=S.__audio.geometry().settings;click(r.x+r.w/2,r.y+r.h/2,'AudioUI');};
 // Creatures play a short death before they leave the field.
 const kill=(filter=()=>true,after=2)=>{for(const e of E().slice())if(filter(e))for(let i=0;i<4&&!e.getBehavior('Health').IsDead();i++)S.__starCannon.deal(null,e,1e9);step(after);};
 const cool=()=>step(70),label=o=>o.getString(),count=w=>Object.values(S.__campaignRun.level.Waves[w-1].Enemies).reduce((x,y)=>x+y,0);
 const clear=(ms=16.667)=>{for(let i=0;i<9000&&yes('WaveActive')&&!yes('GameOver');i++){step(1,ms);if(i%40===0)kill();}};
 step(4);const C=G.__campaign,L=G.__i18n;C.save.PrologueDone=true;C.revealSecret?.();C.introShown=new Set(C.config.Levels.map(l=>l.Id));
 const skip=async()=>{for(let i=0;i<220&&S.__missionStory?.modal?.();i++){const M=S.__missionStory;if(M.d.root.visible&&M.d.next.rect)button(M.d.next);else if(M.skip?.visible&&M.skip.rect)button(M.skip);step(4,33);if(i%20===0)await wait(5);}step(5);};
 const ready=async()=>{for(let i=0;i<120&&!S.__campaignRun.canStart(1);i++){await skip();step(6,33);}};
 // 1-4: the crew intro hands over to the evacuation by itself (outpost-story-sequence.js).
 const evac=async()=>{for(let i=0;i<120&&!num('Wave');i++){await skip();step(3);}};
 const launch=async id=>{const lv=C.known.get(id);C.save.Completed=Object.fromEntries(C.config.Levels.filter(l=>l.Index<lv.Index).map(l=>[l.Id,true]));C.persist();const U=S.__levelsUI;U.chooseChapter(lv.Chapter);U.chooseLevel(id);step(3);button(U.launch);await enter('Game Scene');await wait(500);step(20);await skip();};
 const home=async()=>{if(!S.__pauseUI.active)key(27);menu('chapters');menu('return');await enter('Levels');};
 const shot=name=>{G.getRenderer().getPIXIRenderer().render(S.getRenderer().getPIXIContainer());const c=G.getRenderer().getCanvas(),o=document.createElement('canvas');o.width=1600;o.height=Math.round(1600*c.height/c.width);o.getContext('2d').drawImage(c,0,0,o.width,o.height);shots[name]=o.toDataURL('image/jpeg',.9);};
 const put=(type,n)=>{const P=S.__freePlacement,out=[];for(let y=200;y<960&&out.length<n;y+=36)for(let x=200;x<1700&&out.length<n;x+=36)if(P.validate(type,x,y,{cost:0,ignoreGold:true}).valid){const t=S.createObject(type);t.setLayer('');if(P.place)P.place(t,x,y);else t.setPosition(x-(P.center(t)[0]-t.getX()),y-(P.center(t)[1]-t.getY()));out.push(t);step();}return out;};
 const snapshot=()=>JSON.stringify({gold:num('Money'),lives:num('Lives'),wave:num('Wave'),reward:num('LastRewardedWave'),active:yes('WaveActive'),left:num('EnemiesToSpawn'),max:num('MaximumWave'),enemies:E().length,towers:S.__freePlacement.towers().length,auto:K().auto,speed:K().speed,scale:T(),earlier:W().earlier.length,tiers:[...(S.__refinery?.sites.values()||[])].map(s=>s.tier)});
 const toSpeed=n=>{for(let i=0;i<3&&K().speed!==n;i++)press('Speed');};

 const GV=()=>S.__gravity,GS=()=>S.__gravitySpire,TYPE='GravitySpireTower',near=(a,b,e=1e-6)=>Math.abs(a-b)<=e;
 // Best legal place beside the road, through the same validator the player uses.
 const site=(type,range,skip=[])=>{const P=S.__freePlacement,path=V().get('MonsterPathPoints').toJSObject(),pts=[];for(let i=1;i<path.length;i++){const a=path[i-1],b=path[i],n=Math.ceil(Math.hypot(b.X-a.X,b.Y-a.Y)/12);for(let k=0;k<n;k++)pts.push([a.X+(b.X-a.X)*k/n,a.Y+(b.Y-a.Y)*k/n]);}
  let best=null;for(let y=180;y<960;y+=20)for(let x=200;x<1700;x+=20){if(skip.some(q=>Math.hypot(q[0]-x,q[1]-y)<140)||!P.validate(type,x,y,{cost:0,ignoreGold:true}).valid||!P.validate('InfiniteSingularity',x,y,{cost:0,ignoreGold:true}).valid)continue;const n=pts.filter(p=>Math.hypot(p[0]-x,p[1]-y)<range).length;if(!best||n>best.n)best={x,y,n};}return best;};
 const make=(type,a=0,b=0,skip=[])=>{const q=site(type,type===TYPE?170:200,skip),P=S.__freePlacement,before=new Set(S.getObjects(type)),gold=num('Money');V().get('Money').setNumber(1e7);
  const card=S.__towerShopUI.cards.find(c=>c.item.Type===type);click(card.background.getX()+40,card.background.getY()+50,'UI');ok(P.active&&P.type===type,'shop card selects '+type);click(q.x,q.y,'');step(2);
  const t=S.getObjects(type).find(o=>!before.has(o));ok(!!t,'placed '+type+' at '+q.x+','+q.y);const sys=type===TYPE?GS():type==='StarCannonTower'?S.__starCannon:type==='NebulaBloomTower'?S.__nebulaBloom:S.__solarPrism;
  for(let i=0;i<a;i++)ok(sys.upgrade(t,1),'up1');for(let i=0;i<b;i++)ok(sys.upgrade(t,2),'up2');V().get('Money').setNumber(gold);t.__site=[q.x,q.y];step();return t;};
 const unmake=t=>{const p=GS().state;t.deleteFromScene();step(40);};
 const strong=e=>{const h=e.getBehavior('Health');h.SetMaxHealth(1e7);h.SetHealth(1e7);};
 const travel=(e,n)=>{let d=0;for(let i=0;i<n;i++){const x=e.getCenterXInScene(),y=e.getCenterYInScene();step();d+=Math.hypot(e.getCenterXInScene()-x,e.getCenterYInScene()-y);}return d;};
 const hold=e=>GV().drop(GV().rec(e,true));

 const F=()=>S.__fusion,EV=()=>S.__fusionEvolution,GF=()=>S.__gravityFusion,A=new Proxy({},{get:(_,k)=>G.__fusionArchive[k]}),ALL=V=>V.filter(d=>d.Variants.some(v=>v.Recipe.some(r=>r.Type===TYPE)));
 const pick=mode.includes(':')?mode.split(':')[1].split(','):null,kind=mode.split(':')[0],var_=(t,n)=>t.getVariables().get(n).getAsNumber();
 const SPECIAL={InfiniteSingularity:['Nexus','Dominion'],GravitonArtillery:['Detonation','MassDriver'],EventHorizonArray:['Crossfire','Lockdown'],GravitonDestroyer:['Rift','Worldbreaker'],OrbitalBarrage:['Ricochet','Bombardment'],AbyssalPlague:['Eruption'],EntropyVortex:['Pod','Tide'],ToxicSupernova:['Ember','Scatter','Hypernova'],DecayHorizon:['Ruin'],GravitationalEclipse:['Refraction','TotalEclipse'],SingularityLance:['Collapse','Needle'],AstralLens:['Convergence'],PrismaticVortex:['Hop','Maelstrom']};
 const recipeOf=id=>A.catalog.find(d=>d.Id===id).Variants[0].Recipe;
 const pair=(id,skip=[])=>{const [p,q]=recipeOf(id),a=make(p.Type,p.Path1,p.Path2,skip),b=make(q.Type,q.Path1,q.Path2,[...skip,a.__site]);return[a,b];};
 const fuse=(id,skip=[])=>{const [a,b]=pair(id,skip);V().get('Money').setNumber(1e6);ok(F().begin(a)&&F().choose(b),id+': both towers chosen');ok(F().result.id===id,'preview shows '+id);const gold=num('Money'),cost=EV().balance.Towers[id].FusionCost;
  let spot=null;for(let d=0;d<=160&&!spot;d+=8)for(let k=0;k<(d?16:1)&&!spot;k++){const x=a.__site[0]+Math.cos(k*.3927)*d,y=a.__site[1]+Math.sin(k*.3927)*d;const v=F().validate(x,y);if(v.valid)spot=[x,y];else (info.why=info.why||{})[v.reason]=(info.why[v.reason]||0)+1;}info.stage=[F().active,F().stage,F().error,T()];ok(!!spot,id+' has a legal place next to its sources');const t=F().confirm(...spot);step(40);ok(!!t&&t.getName()===id,id+' created');ok(num('Money')===gold-cost,'cost '+cost+' taken once');ok(!P().towers().includes(a)&&!P().towers().includes(b),'both source towers are gone');ok(!GV().fields.some(f=>f.owner===a||f.owner===b),'no field left from the sources');t.__site=spot;return t;};
 const P=()=>S.__freePlacement,dummies=(t,hp=1e8,...kinds)=>{const D=S.__devCheats;D.clearDummies();V().get('SelectedTower').setNumber(var_(t,'TowerId'));for(const k of kinds)ok(D.spawn(k),'test target '+k);const es=E().filter(e=>e.__devDummy===e.getUniqueId());es.forEach((e,i)=>{const h=e.getBehavior('Health');h.SetMaxHealth(hp*(1+i));h.SetHealth(hp*(1+i));});return es;};
 const total=es=>es.reduce((n,e)=>n+e.getBehavior('Health').Health(),0);
 const evolve=t=>{V().get('Money').setNumber(1e6);const id=t.getName(),n=EV().tier(t),cost=EV().stats(id,n+1).Cost,g=num('Money');ok(EV().upgrade(t)&&EV().tier(t)===n+1&&num('Money')===g-cost,id+' reaches '+EV().tierLabel(id,n+1));step(2);ok(t.getAnimationName()==='E'+(n+1),'own picture');};
 const cam=()=>S.getLayer(''),zoom=(t,z)=>{const [x,y]=P().center(t);cam().setCameraZoom(z);cam().setCameraX(x);cam().setCameraY(y);};
 const crop=(name,t,w=430)=>{EV().render();const c=G.getRenderer().getCanvas();G.getRenderer().getPIXIRenderer().render(S.getRenderer().getPIXIContainer());const [x,y]=cam().convertInverseCoords(...P().center(t),0,[0,0]),k=c.width/G.getGameResolutionWidth(),o=document.createElement('canvas');o.width=o.height=420;o.getContext('2d').drawImage(c,(x-w/2)*k,(y-w/2)*k,w*k,w*k,0,0,420,420);shots[name]=o.toDataURL('image/jpeg',.88);};
 const ids=()=>pick||ALL(A.catalog).map(d=>d.Id);

 if(kind==='core'||kind==='recipes'){
  await launch('3-1');const types=['StarCannonTower','NebulaBloomTower','SolarPrismTower',TYPE],reached=new Map();ok(A.catalog.length===28&&new Set(A.catalog.map(d=>d.Id)).size===28,'the Fusion catalogue holds 28');ok(ALL(A.catalog).length===13,'13 use the Gravity Spire');
  for(let i=0;i<4;i++)for(let j=i;j<4;j++)for(const p of[[5,2],[2,5]])for(const q of[[5,2],[2,5]]){const a={Type:types[i],Path1:p[0],Path2:p[1]},b={Type:types[j],Path1:q[0],Path2:q[1]},r=A.resolve([a,b]),r2=A.resolve([b,a]);ok((r?.id||0)===(r2?.id||0),'order does not matter');if(i===j&&p[0]===q[0])ok(!r,'two identical builds never fuse');else{ok(!!r,types[i]+' '+p+' + '+types[j]+' '+q);reached.set(r.id,1);}}
  ok(reached.size===28,'all 28 are reachable');ok(!A.resolve([{Type:TYPE,Path1:5,Path2:1},{Type:TYPE,Path1:2,Path2:5}]),'unfinished builds do not fuse');
  const names=A.catalog.map(d=>d.Name),hints=A.catalog.map(d=>d.Hint);ok(new Set(names).size===28&&new Set(hints).size===28,'every name and hint is its own');
  const [a,b]=pair('InfiniteSingularity');V().get('Money').setNumber(5000);ok(F().begin(a),'begin');step(3);info.slow=T();ok(T()<1,'the game slows down while choosing');ok(F().choose(b),'choose');step(3);F().cancel();step(3);info.after={active:F().active,gold:num('Money'),scale:T(),pause:S.__pauseUI.active,n:P().towers().length};ok(!F().active&&P().towers().includes(a)&&P().towers().includes(b)&&num('Money')===5000&&var_(a,'Path1Level')===5&&T()===1,'cancel keeps both towers, their upgrades, the gold and the speed');ok(!A.has?.('InfiniteSingularity'),'cancel discovers nothing');
  V().get('Money').setNumber(10);F().begin(a);F().choose(b);const r=F().confirm(...a.__site);step(3);ok(!r&&P().towers().includes(a)&&num('Money')===10,'not enough gold: nothing happens');F().cancel();step(3);
 }
 if(kind==='kits'){
  await launch('3-1');V().get('Lives').setNumber(1e6);V().get('DEV_CHEATS_ENABLED').setBoolean(true);info.table={};
  for(const id of ids()){
   const t=fuse(id),uid=t.getUniqueId(),rows=[];for(let tier=1;tier<=4;tier++){
    if(tier>1)evolve(t);const row={},st=EV().rigs.get(uid);ok(st.tier===tier&&st.stats.Name===EV().stats(id,tier).Name,'form '+tier+' active');
    for(const k of['heavy','pack']){const es=dummies(t,1e8,k);step(180);const h=total(es);let slow=0,vuln=0;for(let i=0;i<60;i++){step(10);for(const e of es){slow=Math.max(slow,GV().slowOf(e));vuln=Math.max(vuln,GV().vulnOf(e));}}row[k]=Math.round((h-total(es))/10);row.slow=Math.max(row.slow||0,+slow.toFixed(2));row.vuln=Math.max(row.vuln||0,+vuln.toFixed(2));}
    ok(row.heavy>0&&row.pack>0,id+' deals damage in form '+tier);ok(row.slow<=.75&&row.vuln<=.3,'status caps hold');ok(row.slow>0||row.vuln>0,'gravity is part of it');rows.push(row);}
   const es=dummies(t,9e3,'pack','pack','heavy');step(1500);const m=GF().metrics.specials;for(const s of SPECIAL[id])ok(m[s]>0,id+' uses '+s+' ('+JSON.stringify(m)+')');if(id==='DecayHorizon')ok(m.Contagion>0,'Contagion');ok(var_(t,'DamageDealt')>0,'damage is credited to the tower');
   dummies(t,1e8,'pack');step(90);t.deleteFromScene();step(4);ok(!EV().rigs.has(uid),'rig gone');ok(!GV().fields.some(f=>f.owner===t),'fields gone');step(240);ok(!GF().shots.length&&!GF().lines.length&&E().every(e=>GV().speed(e)===1&&GV().damage(e)===1),'no shots or status left');S.__devCheats.clearDummies();info.table[id]=rows;console.log('GF '+id+' '+JSON.stringify(rows));await wait(0);}
  info.metrics=GF().metrics;
 }
 if(kind==='ref'){                                                      // the older Fusions, measured the same way
  await launch('3-1');V().get('Lives').setNumber(1e6);V().get('DEV_CHEATS_ENABLED').setBoolean(true);info.table={};
  for(const id of ids()){const t=fuse(id),rows=[];for(let tier=1;tier<=EV().maxTier(id);tier++){if(tier>1)evolve(t);const row={};for(const k of['heavy','pack']){const es=dummies(t,1e8,k);step(180);const h=total(es);step(600);row[k]=Math.round((h-total(es))/10);}rows.push(row);}S.__devCheats.clearDummies();t.deleteFromScene();step(60);info.table[id]=rows;await wait(0);}
 }
 if(kind==='boss'){
  const stage=pick&&/^\d-\d$/.test(pick[0])?pick[0]:'3-5';await launch(stage);V().get('Lives').setNumber(1e6);const made=[];for(const id of ['InfiniteSingularity','SingularityLance','AbyssalPlague']){let t;try{t=fuse(id,made.map(q=>q.__site));}catch(e){if(!made.length)throw e;(info.noRoom??=[]).push(id);if(F().active)F().cancel();continue;}while(EV().tier(t)<4)evolve(t);made.push(t);}
  press('Play');const bossOf=()=>E().find(e=>GV().isBoss(e));let guard=0;while(!bossOf()&&guard++<60000){if(guard%30===0){kill(e=>!GV().isBoss(e),1);const r=K().state();if(r.id==='play'||r.id==='next')press('Play');}step(1,33);if(guard%400===0)await wait(1);}
  const b=bossOf();ok(!!b,'the boss came');info.boss=b.getVariables().get('EnemyType').getAsString();let slow=0,vuln=0,off=0,seen=false,lost=0;const h=b.getBehavior('Health');h.SetMaxHealth(3e6);h.SetHealth(3e6);const uid=b.getUniqueId();
  for(let i=0;i<5400&&E().includes(b);i++){step();if(GV().rooted(b))ok(false,'a boss is never held');slow=Math.max(slow,GV().slowOf(b));vuln=Math.max(vuln,GV().vulnOf(b));for(const t of made){const d=S.__king?.stunned(t)||S.__ace?.frozen(t);if(d){off++;seen=true;ok(!GV().fields.some(f=>f.owner===t)||EV().rigs.get(t.getUniqueId()).gf.beams.length===0,'disabled tower does nothing');}}}
  info.boss2={slow,vuln,off,hp:E().includes(b)?h.Health()/3e6:0};ok(slow<=.18+1e-9&&vuln<=.15+1e-9,'boss caps 18% slow and 15% vulnerability');ok(info.boss2.hp<1,'the boss takes damage');
 }
 if(kind==='load'){
  await launch('2-1');V().get('Lives').setNumber(1e6);V().get('DEV_CHEATS_ENABLED').setBoolean(true);const made=[],rest=[];for(const id of ids()){let t;try{t=fuse(id,made.map(q=>q.__site));}catch(e){rest.push(id+': '+e.message.slice(0,200));if(F().active)F().cancel();if(rest.length>3)break;continue;}while(EV().tier(t)<4)evolve(t);made.push(t);await wait(0);}info.towers=made.length;info.noRoom=rest;for(const id of ALL(A.catalog).map(d=>d.Id))if(!made.some(t=>t.getName()===id)){const t=put(id,1)[0];if(t){t.getVariables().get('TowerId').setNumber(900+made.length);EV().apply(t,4);made.push(t);}}info.placed=made.length;ok(made.length>=6,made.length+' E3 Fusions side by side');
  for(const t of made){V().get('SelectedTower').setNumber(var_(t,'TowerId'));S.__devCheats.spawn('pack');}for(const e of E()){const h=e.getBehavior('Health');h.SetMaxHealth(1e9);h.SetHealth(1e9);}info.enemies=E().length;step(120);const times=[];for(let i=0;i<900;i++){const a=performance.now();step();times.push(performance.now()-a);}times.sort((a,b)=>a-b);info.ms={median:+times[450].toFixed(2),p95:+times[855].toFixed(2),max:+times[899].toFixed(2)};info.pools={shots:GF().metrics.peakShots,lines:GF().metrics.peakLines,fx:GV().fx.length,fields:GV().fields.length};
  for(const e of E())if(GV().speed(e)<.25-1e-9&&!GV().rooted(e))ok(false,'slow cap');ok(GV().fx.length<=GV().config.MaxFlashes&&GF().shots.length<=160,'pools stay bounded');shot('load');key(27);const a=GV().time;step(30);ok(GV().time===a,'pause stops everything');key(27);step(3);S.__pauseUI.open();step(10);info.buttons=S.__pauseUI.buttons.map(b=>b.id);menu('restart');step(10);
 }
 if(kind==='shots'){
  await launch('3-1');V().get('Lives').setNumber(1e6);V().get('DEV_CHEATS_ENABLED').setBoolean(true);const z0=cam().getCameraZoom(),cx=cam().getCameraX(),cy=cam().getCameraY();
  for(const id of ids()){const t=fuse(id);for(let tier=1;tier<=4;tier++){if(tier>1)evolve(t);dummies(t,1e8,'pack','heavy');V().get('SelectedTower').setNumber(0);step(150);let g=0;const b=EV().rigs.get(t.getUniqueId()).gf;while(g++<240&&!(b.kick>.5||b.beams.length))step();step(9);zoom(t,1.9);crop(id+'-'+tier,t);cam().setCameraZoom(z0);cam().setCameraX(cx);cam().setCameraY(cy);}
   S.__devCheats.clearDummies();t.deleteFromScene();step(60);await wait(0);}
 }
 if(kind==='panel'||kind==='panel-id'){
  if(kind==='panel-id')L.set('id');await launch('3-1');V().get('Lives').setNumber(1e6);const a=fuse('InfiniteSingularity'),b=fuse('PrismaticVortex',[a.__site]);for(let i=0;i<3;i++)evolve(b);const sel=t=>{V().get('Money').setNumber(90000);V().get('SelectedTower').setNumber(t?var_(t,'TowerId'):0);step(4);};sel(a);shot('base');sel(b);shot('e3');
  evolve(a);sel(a);shot('e1');sel(null);const [p,q]=pair('GravitonArtillery',[a.__site,b.__site]);sel(p);F().begin(p);step(6);shot('partner');F().choose(q);step(6);shot('placement');F().cancel();step(5);
  press('Index');step(20);const it=S.__unitIndex;info.entries=it.entries.map(e=>e.id);info.tabs=it.tabRects.map(t=>t.name);const tab=info.tabs.find(t=>/fus/i.test(t));it.category=tab;it.renderKey=null;step(4);it.select('InfiniteSingularity');step(6);info.fusions=it.entries.map(e=>e.id);shot('index-open');it.scroll=330;step(4);shot('index-tiers');it.select('AbyssalPlague');step(6);shot('index-locked');info.missing=[...(L.missing?.keys?.()||[])].slice(0,90);L.set('en');
 }
 info.shots=shots;return{checks,mode,info};
})()
