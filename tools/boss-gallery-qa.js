// BOSS GALLERY: every chapter boss in real gameplay (native Levels launch, boss wave, native spawner). Checks that each is drawn from
// the fine pixel sheets at one shared pixel size with hard edges, that the eight walk frames play, that every ability pose uses its
// own row, and that the kneeling / dissolving death ends cleanly. Takes one screenshot per moment.
//   python -B tools/balance-browser.py tools/boss-gallery-qa.js validation/boss-gallery-qa.json --levels
(async()=>{
 const G=testGame,I=G.getInputManager(),checks=[],info={},shots={},wait=ms=>new Promise(r=>setTimeout(r,ms));let S=G.getSceneStack().getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' | '+JSON.stringify(info).slice(-900));checks.push(m);},step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){G.getSceneStack().step(ms);I.onFrameEnded();}};
 const click=(x,y,layer='CampaignUI')=>{I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step();I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step();},button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 const enter=async name=>{const old=S;for(let i=0;i<400;i++){step();const c=G.getSceneStack().getCurrentScene();if(c&&c!==old&&c.getName()===name)break;await wait(5);}S=G.getSceneStack().getCurrentScene();step(4);ok(S!==old&&S.getName()===name,'native transition reaches '+name);};
 step(4);const C=G.__campaign;C.save.PrologueDone=true;C.revealSecret?.();   // test fixture: hidden Chapter 5 is opened so its boss is covered too
 C.introShown=new Set(C.config.Levels.map(l=>l.Id));
 for(const [chapter,key,state,rig] of [[2,'Queen','__queenState','__queenRig'],[3,'King','__kingState','__kingRig'],[4,'Ace','__aceState','__aceRig'],[5,'Joker','__jokerState','__jokerRig']]){
  C.save.Completed=Object.fromEntries(C.config.Levels.filter(l=>l.Index<chapter*5).map(l=>[l.Id,true]));C.persist();const U=S.__levelsUI;U.chooseChapter(chapter);U.chooseLevel(chapter+'-5');step(3);button(U.launch);await enter('Game Scene');await wait(400);step(6);
  const R=S.__campaignRun,V=S.getVariables(),last=R.level.Waves.length,owner=S['__'+key.toLowerCase()],cfg=owner.config;
  V.get('Wave').setNumber(last-1);V.get('LastRewardedWave').setNumber(last-1);R.started=new Set(Array.from({length:last-1},(_,i)=>i+1));R.pendingWave=true;step(2);const W=S.__waveManager;W.elapsed=V.get('SpawnInterval').getAsNumber();step(2);
  const e=R.boss?.enemy;ok(e&&e[state],key+' is on the field');const h=e.getBehavior('Health');
  const others=()=>{for(const q of S.getObjects('Enemy'))if(q!==e&&!q.getBehavior('Health').IsDead())S.__starCannon.deal(null,q,1e9);};
  const shot=name=>{const cam=S.getLayer(''),z=cam.getCameraZoom(),x=cam.getCameraX(),y=cam.getCameraY();cam.setCameraZoom(1.5);cam.setCameraX(e.getCenterXInScene()+40);cam.setCameraY(e.getCenterYInScene()-20);G.getRenderer().getPIXIRenderer().render(S.getRenderer().getPIXIContainer());const c=G.getRenderer().getCanvas(),o=document.createElement('canvas');o.width=960;o.height=Math.round(960*c.height/c.width);o.getContext('2d').drawImage(c,0,0,o.width,o.height);shots[key+' '+name]=o.toDataURL('image/jpeg',.85);cam.setCameraZoom(z);cam.setCameraX(x);cam.setCameraY(y);};
  for(let n=0;n<160&&owner.intro;n++){step(1,50);if(n===44)shot('arrival');}step(30,50);
  const body=e[rig].body,frames=new Set(),modes={};ok(body.texture.valid&&body.texture.baseTexture.scaleMode===PIXI.SCALE_MODES.NEAREST,key+' is drawn with hard pixel edges');
  ok(Math.abs(body.scale.x*e[rig].container.scale.x-S.__jack.config.PixelScale)<1e-6,key+' shares the pixel size of Jack ('+S.__jack.config.PixelScale+')');
  const seen=()=>{const st=e[state],t=body.texture,row=t.frame.y/t.frame.height,mode=cfg.Modes[Math.round(row)];(modes[mode]??=new Set()).add(Math.round(t.frame.x/t.frame.width));return mode;};
  for(let n=0;n<60;n++){step(1,33);others();if(seen()==='Move')frames.add(Math.round(body.texture.frame.x/body.texture.frame.width));}info[key+'Walk']=[...frames];ok(frames.size===8,key+' walks with all eight frames');shot('walk');
  if(key==='Joker'){h.SetHealth(h.MaxHealth()*.6);}
  const t=S.createObject('StarCannonTower');t.setPosition(e.getCenterXInScene()+70-t.getWidth()/2,e.getCenterYInScene()+95-t.getHeight()/2);step(2);      // a target for the tower skills
  let shown=new Set();for(let n=0;n<1100;n++){step(1,50);if(n%4===0&&key!=='Queen')others();if(h.Health()<h.MaxHealth()*.4)h.SetHealth(h.MaxHealth()*.5);const m=seen();if(!['Idle','Move','Hit'].includes(m)&&!shown.has(m)&&body.texture.frame.x/body.texture.frame.width>=4){shown.add(m);shot(m);}
   if(V.get('Lives').getAsNumber()<5)V.get('Lives').setNumber(20);if(e.getVariables().get('Waypoint').getAsNumber()>3){const p=V.get('MonsterPathPoints').toJSObject();e.setPosition(p[1].X-e.getWidth()/2,p[1].Y-e.getHeight()/2);e.getVariables().get('Waypoint').setNumber(2);}if(shown.size>=cfg.Modes.length-5)break;}
  info[key]=[...shown];ok(shown.size>=2,key+' casts with its own poses: '+[...shown].join(', '));
  S.__starCannon.deal(null,e,1e9);step(1,50);let dead=false;for(let n=0;n<60&&S.getObjects('Enemy').includes(e);n++){step(1,50);if(!S.getObjects('Enemy').includes(e))break;if(seen()==='Death')dead=true;if(n===20||n===26)shot('defeat '+n);}ok(dead&&!S.getObjects('Enemy').includes(e),key+' falls and breaks apart');
  R.leave('Levels');await enter('Levels');
 }
 info.shots=shots;return{checks,info};
})()
