// GRAVITY SPIRE: base tower, both upgrade paths, the status rules and the pictures.
//   python -B tools/balance-browser.py tools/gravity-spire-qa.js validation/gravity-spire.json --levels
//   ... --mode=shots   pictures     ... --mode=boss   boss limits and tower-disabling skills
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
  let best=null;for(let y=180;y<960;y+=20)for(let x=200;x<1700;x+=20){if(skip.some(q=>Math.hypot(q[0]-x,q[1]-y)<140)||!P.validate(type,x,y,{cost:0,ignoreGold:true}).valid)continue;const n=pts.filter(p=>Math.hypot(p[0]-x,p[1]-y)<range).length;if(!best||n>best.n)best={x,y,n};}return best;};
 const make=(type,a=0,b=0,skip=[])=>{const q=site(type,type===TYPE?170:200,skip),P=S.__freePlacement,before=new Set(S.getObjects(type)),gold=num('Money');V().get('Money').setNumber(1e7);
  const card=S.__towerShopUI.cards.find(c=>c.item.Type===type);click(card.background.getX()+40,card.background.getY()+50,'UI');ok(P.active&&P.type===type,'shop card selects '+type);click(q.x,q.y,'');step(2);
  const t=S.getObjects(type).find(o=>!before.has(o));ok(!!t,'placed '+type+' at '+q.x+','+q.y);const sys=type===TYPE?GS():type==='StarCannonTower'?S.__starCannon:type==='NebulaBloomTower'?S.__nebulaBloom:S.__solarPrism;
  for(let i=0;i<a;i++)ok(sys.upgrade(t,1),'up1');for(let i=0;i<b;i++)ok(sys.upgrade(t,2),'up2');V().get('Money').setNumber(gold);t.__site=[q.x,q.y];step();return t;};
 const unmake=t=>{const p=GS().state;t.deleteFromScene();step(40);};
 const strong=e=>{const h=e.getBehavior('Health');h.SetMaxHealth(1e7);h.SetHealth(1e7);};
 const travel=(e,n)=>{let d=0;for(let i=0;i<n;i++){const x=e.getCenterXInScene(),y=e.getCenterYInScene();step();d+=Math.hypot(e.getCenterXInScene()-x,e.getCenterYInScene()-y);}return d;};
 const hold=e=>GV().drop(GV().rec(e,true));

 if(mode==='core'){
  await launch('2-1');V().get('Lives').setNumber(1e6);const A=V().get('GravitySpireConfig').toJSObject();
  ok(S.__towerShopUI.cards.length===4&&S.__towerShopUI.cards[3].item.Type===TYPE&&S.__towerShopUI.cards[3].item.Cost===650,'fourth shop card, 650 Gold');
  // not affordable: still selectable, refused on click with the gold notice
  V().get('Money').setNumber(100);const card=S.__towerShopUI.cards[3];click(card.background.getX()+40,card.background.getY()+50,'UI');ok(S.__freePlacement.active,'can preview without the gold');const q=site(TYPE,170);click(q.x,q.y,'');step(2);
  ok(!S.getObjects(TYPE).length&&num('Money')===100&&S.__freePlacement.feedback.shown===1,'not enough gold: refused with the notice');key(27);S.__pauseUI.active&&S.__pauseUI.resume();S.__freePlacement.stop();step(3);
  V().get('Money').setNumber(800);const c2=S.__towerShopUI.cards[3];click(c2.background.getX()+40,c2.background.getY()+50,'UI');click(q.x,q.y,'');step(2);let t=S.getObjects(TYPE)[0];ok(t&&num('Money')===150,'bought for exactly 650');
  ok(t.getVariables().get('AttackRange').getAsNumber()===A.BaseRange&&t.getVariables().get('TotalInvestment').getAsNumber()===650,'base stats');
  ok(GS().rigs.size===1&&GS().metrics.pulses===0,'idle: no pulse without enemies');step(60);ok(GS().metrics.charges===0,'never charges without enemies');
  press('Play');let guard=0;while(GS().metrics.pulses===0&&guard++<6000)step();ok(GS().metrics.pulses===1,'first pulse when an enemy arrives');step(30);
  const hit=E().find(e=>GV().slowOf(e)>0);ok(!!hit&&near(GV().slowOf(hit),.2),'pulse slows by 20%');const base=hit.getVariables().get('MoveSpeed').getAsNumber();
  ok(near(travel(hit,20),base*.8*20*.016667,base*.02),'it really walks 20% slower');ok(hit.getVariables().get('MoveSpeed').getAsNumber()===base,'MoveSpeed itself is untouched');
  ok(S.getObjects('GravityStatusIcon').length>0,'status icon is shown');
  t.deleteFromScene();step(130);ok(near(GV().slowOf(hit),0)&&near(travel(hit,20),base*20*.016667,base*.02),'full speed again after the effect ends');ok(!S.getObjects('GravityStatusIcon').length&&GS().rigs.size===0,'icons and rig are gone');
  // status rules on one tough enemy
  const e=hit;strong(e);hold(e);GV().slow(e,'a',.3,1);GV().slow(e,'b',.5,.4);ok(near(GV().speed(e),.5),'strongest slow wins, no adding');step(30);ok(near(GV().speed(e),.7),'the weaker slow remains when the strong one ends');step(40);ok(GV().speed(e)===1,'both ended');
  GV().slow(e,'a',.99,1);ok(near(GV().speed(e),.35),'slow cap 65%');hold(e);GV().slow(e,'a',.99,1,true);ok(near(GV().speed(e),.25),'fusion slow cap 75%');hold(e);
  ok(GV().root(e,1)&&GV().speed(e)===0,'hold stops the enemy');const wp=e.getVariables().get('Waypoint').getAsNumber();ok(travel(e,30)===0,'it stands still');ok(!GV().root(e,1),'no refresh during the hold');step(35);ok(GV().speed(e)===1&&!GV().root(e,1),'released, and immune at first');ok(e.getVariables().get('Waypoint').getAsNumber()>=wp,'no waypoint lost');
  let heldFrames=0,frames=2400;for(let i=0;i<frames;i++){if(!S.getObjects('Enemy').includes(e))break;GV().root(e,9);if(GV().rooted(e))heldFrames++;if(i%60===0)e.getVariables().get('Waypoint').setNumber(Math.min(2,e.getVariables().get('Waypoint').getAsNumber()));step();}info.heldShare=heldFrames/frames;ok(info.heldShare<.2,'endless hold attempts keep an enemy under 20% of the time ('+info.heldShare.toFixed(2)+')');
  hold(e);const deal=()=>{const h=e.getBehavior('Health'),b=h.Health();S.__starCannon.deal(null,e,1000);return b-h.Health();},plain=deal();GV().vulnerable(e,'a',.2,5);GV().vulnerable(e,'b',.1,5);const armor=e.getBehavior('Health').FlatDamageReduction();ok(near(deal(),1200-armor,.5)&&near(plain,1000-armor,.5),'vulnerability +20% once, strongest only');GV().vulnerable(e,'c',5,5);ok(near(GV().damage(e),1.3),'vulnerability cap 30%');hold(e);
  kill(()=>true,200);
  // 27 builds
  t=make(TYPE);const seen=new Set();for(let a=0;a<=5;a++)for(let b=0;b<=5;b++){const st=GS().stats(a,b);if(a>=3&&b>=3){ok(st===null,'locked '+a+'-'+b);continue;}t.getVariables().get('Path1Level').setNumber(a);t.getVariables().get('Path2Level').setNumber(b);ok(GS().apply(t),'apply '+a+b);step(2);const r=GS().rigs.get(t.getUniqueId());ok(r.key===a+'_'+b&&r.part.base.texture.valid&&r.part.ring0.visible,'rig '+a+'-'+b);seen.add(JSON.stringify(st));}ok(seen.size===27,'27 builds, all different');
  ok(GS().stats(5,2).Root>0&&GS().stats(5,2).Vulnerability>0&&GS().stats(5,2).WeakenSeconds===0&&GS().stats(2,5).WeakenSeconds>0&&GS().stats(2,5).Root===0&&GS().stats(2,5).Slow>GS().stats(0,5).Slow,'5-2 and 2-5 have different jobs');
  t.deleteFromScene();step(40);t=make(TYPE,5,2);ok(!GS().upgrade(t,2),'crosspath limit');
  // field, hold and cleanup of a 5-2
  if(!yes('WaveActive'))press('Play');guard=0;while(GS().metrics.collapses===0&&guard++<9000){step();for(const x of E())if(x.getBehavior('Health').MaxHealth()<1e6)strong(x);}ok(GS().metrics.collapses>0&&GS().metrics.fields>0,'5-2 opens its field and collapses');step(24);ok(E().some(x=>GV().rooted(x)),'regular enemies are held');ok(E().some(x=>near(GV().slowOf(x),.6)),'field slow 60%');
  const f=GV().fields.length;ok(f>=1,'field alive');t.deleteFromScene();step(4);ok(GV().fields.length===0,'selling the tower ends its field');step(200);ok(E().every(x=>GV().speed(x)===1),'all enemies free again');
  // pause and speed
  t=make(TYPE,0,5);guard=0;while(GV().waves.length===0&&guard++<4000)step();key(27);const time=GV().time;for(let i=0;i<30;i++)step();ok(GV().time===time,'pause stops every timer');key(27);step(5);ok(GV().time>time,'and they go on');
  guard=0;while(GS().metrics.majors===0&&guard++<6000)step();ok(GS().metrics.majors>0,'2-5 path releases its major pulse');step(30);ok(E().some(x=>near(GV().vulnOf(x),.28)),'major pulse +28%');info.metrics=GS().metrics;info.stats=GV().stats;
  // several towers: no adding up
  const u=make(TYPE,5,0,[t.__site]),w=make(TYPE,5,0,[t.__site,u.__site]);let min=1,maxd=1;for(let i=0;i<1500;i++){step();for(const x of E()){if(x.getBehavior('Health').MaxHealth()<1e6)strong(x);if(!GV().rooted(x))min=Math.min(min,GV().speed(x));maxd=Math.max(maxd,GV().damage(x));}}info.min=min;info.maxd=maxd;ok(min>=.35-1e-9&&maxd<=1.3+1e-9,'three maxed towers stay inside the caps');
  // restart clears
  S.__pauseUI.open();step(10);menu('restart');step(10);const rb=S.__pauseUI.buttons.map(b=>b.id);info.buttons=rb;
 }
 if(mode==='boss'){
  await launch('3-5');V().get('Lives').setNumber(1e6);const t=make(TYPE,5,2),u=make(TYPE,0,5,[t.__site]);
  for(const [id,fn]of [['King',()=>S.__king.stun?.(t)],['Ace',()=>S.__ace.freeze?.(t)]]){const r=fn();info[id]=!!r;step(2);if(!r)continue;ok(GS().disabled(t),id+' disables the tower');const n=GS().metrics.pulses,c=GS().state(t).count;step(60);ok(GS().state(t).count===c,id+': no pulses while disabled');ok(!GV().fields.some(f=>f.owner===t),id+': no field while disabled');}
  press('Play');const lv=S.__campaignRun.level;info.waves=lv.Waves.length;
  const bossOf=()=>E().find(e=>GV().isBoss(e));let guard=0;while(!bossOf()&&guard++<60000){if(guard%30===0){kill(e=>!GV().isBoss(e),1);const r=K().state();if(r.id==='play'||r.id==='next')press('Play');}step(1,33);if(guard%400===0)await wait(1);}
  const b=bossOf();ok(!!b,'the boss came');GV().drop(GV().rec(b,true));GV().slow(b,'x',.9,3);ok(near(GV().speed(b),.82),'boss slow cap 18%');ok(!GV().root(b,1),'a boss cannot be held');GV().vulnerable(b,'x',.3,3);ok(near(GV().damage(b),1.15),'boss vulnerability cap 15%');info.boss=b.getVariables().get('EnemyType').getAsString();
 }
 if(mode==='shots'||mode==='shots-id'){
  if(mode==='shots-id')L.set('id');await launch('2-1');V().get('Lives').setNumber(1e6);V().get('Money').setNumber(9e5);step(3);shot('shop');const cam=S.getLayer(''),a=make(TYPE),zoom=(t,z=2.4)=>{const [x,y]=S.__freePlacement.center(t);cam.setCameraZoom(z);cam.setCameraX(x);cam.setCameraY(y);};
  const z0=cam.getCameraZoom(),cx=cam.getCameraX(),cy=cam.getCameraY(),b=make(TYPE,5,2,[a.__site]),c=make(TYPE,2,5,[a.__site,b.__site]);press('Play');let guard=0;while(E().length<5&&guard++<3000){step();for(const e of E())if(e.getBehavior('Health').MaxHealth()<1e6)strong(e);}
  const go=async(t,name,test)=>{let g=0;while(g++<5000&&!test(GS().state(t)))step();zoom(t);GS().render();shot(name);cam.setCameraZoom(z0);cam.setCameraX(cx);cam.setCameraY(cy);};
  for(const [t,n]of [[a,'base'],[b,'52'],[c,'25']]){await go(t,n+'-charge',s=>s.phase==='Charging'&&s.charge<.15);for(let g=0;g<200&&GS().state(t).phase==='Charging';g++)step();step(8);await go(t,n+'-pulse',()=>true);step(25);await go(t,n+'-after',()=>true);}
  shot('wide');V().get('SelectedTower').setNumber(b.getVariables().get('TowerId').getAsNumber());step(3);shot('panel-52');V().get('SelectedTower').setNumber(a.getVariables().get('TowerId').getAsNumber());step(3);shot('panel-base');V().get('SelectedTower').setNumber(c.getVariables().get('TowerId').getAsNumber());step(3);shot('panel-25');V().get('SelectedTower').setNumber(0);step(2);
  press('Index');step(20);const it=S.__unitIndex;info.entries=it.entries.map(e=>e.id);it.selected.Towers=TYPE;step(5);shot('index');info.missing=[...(L.missing?.keys?.()||[])].slice(0,60);L.set('en');
 }
 info.shots=shots;return{checks,mode,info};
})()
