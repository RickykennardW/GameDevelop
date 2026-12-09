// HIT FEEDBACK in real gameplay (user, 2026-12-10): Stage 1-5 boss wave through the native Levels launch, with a Star Cannon,
// a Nebula Bloom and a Solar Prism firing for real. Checks the small hit numbers on the mob being hit (Star Cannon: one number
// per shell; mortar, beam and poison: one number per mob and source that keeps adding up), the new boss bar (trail, flash,
// running damage counter, hint) and Jack's own Vanguard Squires.
//   python -B tools/balance-browser.py tools/hit-feedback-qa.js validation/hit-feedback-qa.json [png] --levels [--mode=shot|shot-bar]
(async()=>{
 const G=testGame,I=G.getInputManager(),checks=[],info={},wait=ms=>new Promise(r=>setTimeout(r,ms)),mode=globalThis.BALANCE_MODE||'full';let S=G.getSceneStack().getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' | '+JSON.stringify(info).slice(-1600));checks.push(m);},step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){G.getSceneStack().step(ms);I.onFrameEnded();}};
 const click=(x,y,layer='CampaignUI')=>{I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step();I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step();};
 const button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 const enter=async name=>{const old=S;for(let i=0;i<400;i++){step();const c=G.getSceneStack().getCurrentScene();if(c&&c!==old&&c.getName()===name)break;await wait(5);}S=G.getSceneStack().getCurrentScene();step(4);ok(S!==old&&S.getName()===name,'native transition reaches '+name);};
 step(4);if(mode==='id'){const L=G.__i18n;ok(L.set('id')&&L.lang==='id','Bahasa Indonesia selected');}const C=G.__campaign;C.save.PrologueDone=true;C.save.Completed=Object.fromEntries(C.config.Levels.filter(l=>l.Index<5).map(l=>[l.Id,true]));C.persist();
 const U=S.__levelsUI;U.chooseChapter(1);U.chooseLevel('1-5');step(3);button(U.launch);await enter('Game Scene');await wait(400);step(6);
 const R=S.__campaignRun,V=S.getVariables(),J=S.__jack,HN=S.__hitNumbers,last=R.level.Waves.length,P=S.__freePlacement;
 ok(!!HN&&HN.enabled,'hit number system is live in the campaign scene');
 // boss wave through the native wave manager
 V.get('Wave').setNumber(last-1);R.started=new Set(Array.from({length:last-1},(_,i)=>i+1));R.pendingWave=true;step(2);
 const W=S.__waveManager;W.elapsed=V.get('SpawnInterval').getAsNumber();step(2);
 const B=R.boss,e=B.enemy,h=e.getBehavior('Health');ok(B&&e.__jackState,'Jack is on the field');
 while(J.now<e.__jackState.introUntil)step(1,50);
 // three real towers beside the road a little ahead of Jack
 const ahead=J.pointAt(Math.min(.9,J.progress(e)+.06)),before=J.pointAt(Math.min(.9,J.progress(e)+.02)),dx=ahead.x-before.x,dy=ahead.y-before.y,L=Math.hypot(dx,dy)||1,nx=-dy/L,ny=dx/L;
 const make=(type,x,y)=>{const t=S.createObject(type),v=t.getVariables();P.positionSprite(t,type,x,y);for(const [k,z]of Object.entries({TowerId:950000+t.getUniqueId(),FootprintX:x,FootprintY:y,FootprintRadius:40}))v.get(k).setNumber(z);step();return t;};
 const cannon=make('StarCannonTower',ahead.x+nx*70,ahead.y+ny*70),prism=make('SolarPrismTower',ahead.x-nx*70,ahead.y-ny*70),bloom=make('NebulaBloomTower',before.x+nx*75,before.y+ny*75);
 S.__starCannon.apply?.(cannon);step(2);
 info.towers=[cannon,prism,bloom].map(t=>t.getName()+'@'+Math.round(t.getX())+','+Math.round(t.getY()));
 // record what the hit-number system draws while the towers fight
 const seen={single:[],stackKinds:new Set(),stackGrowth:0,maxFont:0,onMob:0,offMob:0,maxStacksPerKey:0},prevTotal=new Map();
 const overlaps=new Set();let barFrames=0;
 const textClash=()=>{if(!R.bossUI.visible)return;barFrames++;const T=[R.bossName,R.bossSub,R.bossHealth,R.bossHint,R.bossBurst].filter(t=>t.visible&&t.alpha>0&&t.text);
  for(let i=0;i<T.length;i++)for(let k=i+1;k<T.length;k++){const a=T[i].getBounds(),b=T[k].getBounds();if(a.x<b.x+b.width-.5&&b.x<a.x+a.width-.5&&a.y<b.y+b.height-.5&&b.y<a.y+a.height-.5){const pair=[T[i],T[k]].map(t=>t===R.bossName?'name':t===R.bossSub?'sub':t===R.bossHealth?'hp':t===R.bossHint?'hint':'burst').join('/');overlaps.add(pair+':'+T[i].text+' | '+T[k].text);}}};
 const sample=()=>{
 textClash();
  const keys=new Map();
  for(const n of HN.live){
   seen.maxFont=Math.max(seen.maxFont,n.t.style.fontSize*n.t.scale.y*S.getLayer('').getCameraZoom()/(n.kind==='single'&&n.age<.1?1.6:1.3));
   if(n.kind==='single'){if(!seen.single.includes(n))seen.single.push(n);if(n.first===undefined)n.first=n.t.text;else if(n.first!==n.t.text)seen.singleChanged=(seen.singleChanged||0)+1;}
   else{seen.stackKinds.add(n.kind);keys.set(n.key,(keys.get(n.key)||0)+(HN.stacks.get(n.key)===n?1:0));if(prevTotal.has(n)&&n.total>prevTotal.get(n))seen.stackGrowth++;prevTotal.set(n,n.total);}
   if(n.enemy.getUniqueId()===n.id&&S.getObjects('Enemy').includes(n.enemy)&&n.t.visible){const d=Math.hypot(n.t.x-n.enemy.getCenterXInScene(),n.t.y-n.enemy.getCenterYInScene())*S.getLayer('').getCameraZoom();d<=40?seen.onMob++:seen.offMob++;}
  }
  for(const c of keys.values())seen.maxStacksPerKey=Math.max(seen.maxStacksPerKey,c);
 };
 const s0={...HN.stats};let barHit=null,shotTaken=false;
 for(let n=0;n<600&&!(HN.stats.single-s0.single>6&&seen.stackKinds.has('beam')&&(seen.stackKinds.has('bloom')||seen.stackKinds.has('poison'))&&seen.stackGrowth>4&&barHit);n++){
  const hp=h.Health();step(1,33);sample();
  const F=R.bossFx;if(!barHit&&h.Health()<hp&&F.trail>h.Health()/h.MaxHealth()+1e-4&&F.flash>.5)barHit={trail:F.trail,ratio:h.Health()/h.MaxHealth(),flash:F.flash,burst:R.bossBurst.text};
  if(mode==='shot'&&n>120&&HN.live.length>=4){const cam=S.getLayer('');cam.setCameraX(e.getCenterXInScene());cam.setCameraY(e.getCenterYInScene());cam.setCameraZoom(2.2);step(1,1);shotTaken=true;break;}
 }
 if(mode==='shot')return{checks,mode,info:{...info,live:HN.live.length,shot:shotTaken}};
 info.stats={...HN.stats};info.kinds=[...seen.stackKinds];info.growth=seen.stackGrowth;info.onMob=seen.onMob;info.offMob=seen.offMob;info.font=seen.maxFont;info.bar=barHit;
 ok(HN.stats.single-s0.single>6&&cannon.getVariables().get('DamageDealt').getAsNumber()>0,'Star Cannon shells each pop their own number ('+(HN.stats.single-s0.single)+' hits)');
 ok(seen.single.length>=3&&seen.single.every(n=>n.total===undefined&&!n.key),'Star Cannon numbers come out one by one as separate popups');
 ok(!seen.singleChanged,'a Star Cannon number never merges with the next hit');
 ok(seen.stackKinds.has('beam')&&prism.getVariables().get('DamageDealt').getAsNumber()>0,'Solar Prism beam damage shows as a stacked number');
 ok(seen.stackKinds.has('bloom')||seen.stackKinds.has('poison'),'Nebula Bloom mortar / poison damage shows as a stacked number');
 ok(seen.stackGrowth>4,'stacked numbers keep adding up while the damage continues ('+seen.stackGrowth+' increases seen)');
 ok(seen.maxStacksPerKey<=1,'one stacked number per mob and source, never a pile of duplicates');
 ok(seen.maxFont>=8&&seen.maxFont<=14,'hit numbers stay small but readable on screen (max '+seen.maxFont.toFixed(1)+' px)');
 ok(seen.onMob>0&&seen.onMob>=seen.offMob*4,'numbers appear on the mob being hit ('+seen.onMob+' on / '+seen.offMob+' off)');
 // boss bar
 ok(R.bossUI.visible&&R.bossBar&&R.bossName.text.includes('JACK'),'boss bar shows Jack');
 ok(!!barHit&&barHit.trail>barHit.ratio&&barHit.flash>.5,'a hit on Jack flashes the bar and leaves a lagging damage trail');
 ok(!!barHit&&/^-\d+$/.test(barHit.burst),'a running damage counter ('+barHit?.burst+') sits beside the bar');
 info.overlaps=[...overlaps];ok(barFrames>50&&!overlaps.size,'no boss bar text overlaps another over '+barFrames+' frames (name, subtitle, HP, hint, damage counter)');
 ok(/\d+ \/ \d+ +\d+%/.test(R.bossHealth.text),'HP readout shows current / max and percent ('+R.bossHealth.text+')');
 if(mode==='shot-bar'){step(2);return{checks,mode,info};}
 // pool and cleanup: the system never leaks text objects
 const box=HN.box.children.length;for(let n=0;n<60;n++)step(1,50);ok(HN.live.length<=HN.max&&HN.box.children.length<=HN.max,'live hit numbers stay under the cap ('+HN.live.length+' live, '+box+' drawn at peak)');
 // Jack's own troop
 for(let n=0;n<900&&!J.squires.size;n++){step(1,50);if(h.Health()<h.MaxHealth()*.2)h.SetHealth(h.MaxHealth()*.6);}
 ok(J.squires.size>0&&[...J.squires.values()].every(t=>t.getVariables().get('EnemyType').getAsString()==='JackSquire'),'Jack summons his own Vanguard Squires');
 if(mode==='shot-squires'){for(let n=0;n<40;n++){step(1,50);if(h.Health()<h.MaxHealth()*.2)h.SetHealth(h.MaxHealth()*.6);}return{checks,mode,info};}
 return{checks,mode,info};
})()
