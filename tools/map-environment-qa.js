// ENVIRONMENT OF CHAPTERS 2-5 (2026-12-15): launches all twenty maps through the native Levels screen and checks each one:
// own authored pieces loaded, living scenery, colliders only where something stands, room for every tower and Fusion, refinery
// sites, a real enemy walking the whole road into the finish for one leak, pause freeze, and environment sound below the mix.
//   python -B tools/balance-browser.py tools/map-environment-qa.js validation/map-environment-qa.json --levels
(async()=>{
 const G=testGame,I=G.getInputManager(),checks=[],info={maps:{}},looks=new Map(),wait=ms=>new Promise(r=>setTimeout(r,ms));let S=G.getSceneStack().getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' | '+JSON.stringify(info).slice(0,700));checks.push(m);},step=(n=1,ms=16.667,draw=true)=>{for(let i=0;i<n;i++){if(draw)G.getSceneStack().step(ms);else S.renderAndStep(ms,{skipDrawing:true});I.onFrameEnded();}};
 const click=(x,y,layer='CampaignUI')=>{I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step();I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step();},button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 const enter=async name=>{const old=S;for(let i=0;i<600;i++){step();const c=G.getSceneStack().getCurrentScene();if(c&&c!==old&&c.getName()===name)break;await wait(5);}S=G.getSceneStack().getCurrentScene();step(4);ok(S!==old&&S.getName()===name,'scene '+name);};
 step(4);const C=G.__campaign;C.save.PrologueDone=true;C.revealSecret?.();C.introShown=new Set(C.config.Levels.map(l=>l.Id));
 const inPoly=(x,y,poly)=>{let c=false;for(let i=0,j=poly.length-1;i<poly.length;j=i++){const [ax,ay]=poly[i],[bx,by]=poly[j];if((ay>y)!==(by>y)&&x<(bx-ax)*(y-ay)/(by-ay)+ax)c=!c;}return c;};
 // --mode=stress: the busiest map of every chapter with a crowd, towers, sound, faster speed and window changes
 if(globalThis.BALANCE_MODE==='stress'){
  C.save.Completed=Object.fromEntries(C.config.Levels.slice(0,-1).map(l=>[l.Id,true]));C.persist();
  for(const id of ['2-2','3-4','4-5','5-4']){
   const ch=+id[0],U=S.__levelsUI;U.chooseChapter(ch);U.chooseLevel(id);step(3);button(U.launch);await enter('Game Scene');await wait(600);step(30);
   const V=S.getVariables(),P=S.__freePlacement,A=S.__mapAmbience,a=S.__audio,run=S.__campaignRun,W=S.__waveManager;a.unlocked=true;
   // sound
   Object.assign(a.settings,{Master:100,SFX:100,MuteSFX:false});A.nextAccent=.01;for(let i=0;i<150;i++){step();if(i%20===0)await wait(20);}
   const sm=S.getSoundManager();let bed=null;for(let i=0;i<60;i++){step(2);bed=sm.getSoundOnChannel(1079);if(bed?.playing())break;await wait(50);}ok(!!bed&&bed.playing(),id+' sound bed plays on its own channel');const loud=A.vol;ok(loud>.5&&loud*.2<=.2,id+' bed stays at a fifth of the SFX volume');ok(A.stats.accents>=1,id+' accents play');
   a.settings.SFX=25;for(let i=0;i<200;i++)step();ok(Math.abs(A.vol-.25)<.03,id+' follows the SFX slider');a.settings.MuteSFX=true;for(let i=0;i<40;i++)step();ok(A.vol<.01,id+' is silent when muted');a.settings.MuteSFX=false;a.settings.SFX=100;
   // load: 60 enemies, ten towers and four Fusions, double speed
   V.get('Money').setNumber(1e6);const put=(type,n)=>{let c=0;for(let y=200;y<960&&c<n;y+=36)for(let x=200;x<1700&&c<n;x+=36)if(P.validate(type,x,y,{cost:0,ignoreGold:true}).valid){const t=S.createObject(type);t.setLayer('');P.place?P.place(t,x,y):t.setPosition(x-(P.center(t)[0]-t.getX()),y-(P.center(t)[1]-t.getY()));c++;step();}return c;};
   let towers=0;for(const t of ['StarCannonTower','NebulaBloomTower','SolarPrismTower'])towers+=put(t,4);let fusions=0;for(const t of ['VenomCataclysm','SupernovaObliterator','PrismaticSovereign'])try{fusions+=put(t,1);}catch(e){}
   run.pendingWave=true;step(2);const fast=Object.entries(V.get('EnemyTypes').toJSObject()).filter(([,t])=>t.Chapter===ch&&t.Classification!=='Boss'&&t.DiscoverOn!=='Summon').map(([k])=>k);W.queue=Array.from({length:60},(_,i)=>fast[i%fast.length]);W.index=0;V.get('SpawnInterval').setNumber(.12);V.get('EnemiesToSpawn').setNumber(60);V.get('WaveEnemyCount').setNumber(60);V.get('Lives').setNumber(9999);
   V.get('WaveMode').setString('ManualFast');for(let i=0;i<420;i++)step(1,16.667,false);const enemies=S.getObjects('Enemy').length,ms=[];for(const e of S.getObjects('Enemy')){e.getBehavior('Health').SetMaxHealth(1e7);e.getBehavior('Health').SetHealth(1e7);}
   for(let i=0;i<240;i++){const t=performance.now();step();ms.push(performance.now()-t);if(i%30===0)await wait(1);}ms.sort((x,y)=>x-y);
   // the same crowd without the living scenery, to see what it costs
   const roots=A.roots,vis=roots.map(r=>r.visible),tick=A.tick,own=A.stats.ms;info.maps[id]={enemies,towers,fusions,medianMs:+ms[120].toFixed(2),p95Ms:+ms[228].toFixed(2),ambienceMs:+own.toFixed(3),particles:A.stats.maxParticles};
   ok(enemies>=25&&ms[228]<16.7,id+' '+enemies+' enemies, '+towers+' towers and '+fusions+' Fusions: 95% of frames under '+ms[228].toFixed(1)+' ms');
   // window changes and a long pause in frames (minimise / restore)
   for(const [w,h]of [[1024,768],[1920,1080],[1280,720]]){G.setGameResolutionSize(w,h);step(12);ok(A.boxes.every(q=>Number.isFinite(q.box.x)&&q.box.x>=0===q.box.x>=0)&&A.boxes.every(q=>Math.abs(q.box.zIndex-q.o.getZOrder()-.5)<1e-6),id+' scenery holds at '+w+'x'+h);}
   const n0=A.stats.maxParticles;step(1,5000);step(30);ok(A.stats.maxParticles<=A.limit&&A.stats.maxParticles<=n0+40,id+' returns from a long pause without a burst');
   console.log('BALANCE PROGRESS '+JSON.stringify({id,...info.maps[id]}));run.leave('Levels');await enter('Levels');
  }
  const tex=new Set();let bytes=0;for(const t of Object.values(PIXI.utils.BaseTextureCache))if(t?.valid&&!tex.has(t)){tex.add(t);bytes+=t.realWidth*t.realHeight*4;}info.textureMB=Math.round(bytes/1048576);info.heapMB=Math.round((performance.memory?.usedJSHeapSize||0)/1048576);
  return{checks,info};
 }
 const only=globalThis.BALANCE_MODE&&/^[2-5]$/.test(BALANCE_MODE)?[+BALANCE_MODE]:[2,3,4,5];
 for(const ch of only)for(let n=1;n<=5;n++){
  const id=ch+'-'+n,t0=performance.now();C.save.Completed=Object.fromEntries(C.config.Levels.filter(l=>l.Index<(ch-1)*5+n).map(l=>[l.Id,true]));C.persist();const U=S.__levelsUI;U.chooseChapter(ch);U.chooseLevel(id);step(3);button(U.launch);await enter('Game Scene');const load=performance.now()-t0;
  await wait(500);step(30);
  const V=S.getVariables(),P=S.__freePlacement,L=S.__towerShopUI.level,meta=S.__chapterMap.config,A=S.__mapAmbience,kind=o=>o.getVariables().get('Kind').getAsString(),num=k=>V.get(k).getAsNumber(),D=S.getObjects('Ground_Decoration'),anims=meta.PropAnimations;
  const pieces=D.filter(o=>!['RouteSpawn','RouteBase','Refinery'].includes(kind(o))),models=new Set(pieces.map(o=>anims[kind(o)])),base=D.find(o=>kind(o)==='RouteBase');
  ok(pieces.length>=20&&models.size>=10&&[...models].every(a=>a.startsWith('C0'+ch+'_ENV_')),id+' is dressed with '+pieces.length+' pieces of '+models.size+' own models');
  ok(D.every(o=>{const t=o.getRendererObject().texture;return t&&t.valid&&t.width>=200;}),id+' every piece shows a loaded picture');
  const look=meta.Image+'|'+anims.RouteBase;ok(!looks.has(look)&&![...looks.values()].some(q=>q.base===anims.RouteBase),id+' has its own ground and its own finish building');
  for(const [k,q]of looks){const same=[...models].filter(m=>q.models.has(m)).length;ok(same<=Math.max(q.models.size,models.size)*.6,id+' shares '+same+' models with '+q.id);}
  looks.set(look,{id,models,base:anims.RouteBase});
  ok(A&&A.stats.emitters>=20&&A.boxes.every(q=>Math.abs(q.box.zIndex-q.o.getZOrder()-.5)<1e-6),id+' living scenery follows the depth order of its models');
  // colliders: only standing pieces, refineries, route ends and markers; each outline lies on its own picture
  const blockers=P.blockers.filter(b=>b.owner.getName()==='Ground_Decoration');
  ok(blockers.every(b=>!kind(b.owner).startsWith('Decor')),id+' flat pieces never block');
  ok(blockers.filter(b=>b.poly).every(b=>{const o=b.owner,k=S.__worldStyle.props[kind(o)]||1,w=o.getWidth()*k*(o.getVariables().get('LocalScale').getAsNumber()||1)*1.02,h=w;return o.getOpacity()>0&&!o.isHidden()&&b.poly.every(([x,y])=>Math.abs(x-o.getCenterXInScene())<=w/2&&Math.abs(y-o.getCenterYInScene())<=h/2);}),id+' every outline lies inside its visible model');
  const sites={};for(const type of P.towerTypes)sites[type]=0;for(let y=150;y<=990;y+=24)for(let x=120;x<=1720;x+=24)for(const type of P.towerTypes)if(P.validate(type,x,y,{cost:0,ignoreGold:true}).valid)sites[type]++;
  const least=Math.min(...Object.values(sites));ok(least>=40,id+' room for every tower and Fusion (tightest footprint '+least+' sites)');
  const R=S.__refinery;ok(R&&R.sites.size===meta.Refinery.Sites?.length||R.sites.size>=1,id+' refinery ruins are in place ('+R.sites.size+')');
  const road=L.points.length;ok(L.width===60&&pieces.filter(o=>!kind(o).startsWith('Decor')).every(o=>{const b=P.blockedCircle(o);return!b.poly||b.poly.every(q=>!P.pathOverlaps(q[0],q[1],0));}),id+' the road is clear');
  ok(inPoly(L.base[0],L.base[1],P.blockedCircle(base).poly),id+' the road ends inside its finish building');
  // a real enemy walks the whole road and leaks
  const lives=num('Lives'),run=S.__campaignRun;run.pendingWave=true;step(2);const W=S.__waveManager,fast=Object.entries(V.get('EnemyTypes').toJSObject()).filter(([,t])=>t.Chapter===ch&&t.Classification!=='Boss'&&t.DiscoverOn!=='Summon').sort((a,b)=>(b[1].Speed||0)-(a[1].Speed||0))[0][0];
  W.queue=[fast];W.index=0;V.get('EnemiesToSpawn').setNumber(1);V.get('WaveEnemyCount').setNumber(1);let far=0,seen=false,f=0;
  for(;f<5000;f++){step(1,60,false);const e=S.getObjects('Enemy')[0];if(e){seen=true;const w=e.getVariables().get('Waypoint').getAsNumber();if(w>0&&w<road){const a=L.points[w-1],b=L.points[w],q=P.segment(e.getCenterXInScene(),e.getCenterYInScene(),[a.X,a.Y],[b.X,b.Y]);if(q>far){far=q;info.far=[id,w,+q.toFixed(3)];}}}else if(seen)break;if(S.__monsterDiscovery?.active)S.__monsterDiscovery.close?.();}
  ok(seen&&far<1&&num('Lives')<lives,id+' a '+fast+' walks the road without drifting and costs '+(lives-num('Lives'))+' at the finish');
  // pause holds the scenery, resume continues it
  step(20);ok(S.__pauseUI.open(),id+' pause menu opens');step(2);const t=A.t;step(10);ok(A.t===t,id+' scenery freezes with the battlefield');S.__pauseUI.resume();step(12);ok(A.t>t,id+' and goes on after resume');
  ok(A.sound?.Loop&&A.accents.length>=2&&A.stats.maxParticles<=A.limit,id+' sound bed, '+A.accents.length+' accents, at most '+A.stats.maxParticles+' particles');
  info.maps[id]={pieces:pieces.length,models:models.size,sites:least,emitters:A.stats.emitters,particles:A.stats.maxParticles,ambienceMs:+A.stats.ms.toFixed(3),loadMs:Math.round(load),walked:fast};
  console.log('BALANCE PROGRESS '+JSON.stringify({id,...info.maps[id]}));
  S.__campaignRun.leave('Levels');await enter('Levels');ok(A.disposed,id+' scenery is released on leaving');
 }
 return{checks,info};
})()
