// 5-4: the Rift echoes of JACK, QUEEN, KING and ACE walk in with waves 6, 12, 18 and 24, look like them, and change nothing else.
//   python -B tools/balance-browser.py tools/rift-echo-qa.js validation/rift-echo-qa.json --levels --story
(async()=>{
 const G=testGame,I=G.getInputManager(),stack=G.getSceneStack(),mode=globalThis.BALANCE_MODE||'5-4',stage=mode.slice(0,3),loss=mode.includes('-loss'),checks=[],info={log:[]},wait=ms=>new Promise(r=>setTimeout(r,ms));let S=stack.getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' | '+JSON.stringify(info).slice(-1500));checks.push(m);};
 const step=(n=1,ms=33.333)=>{for(let i=0;i<n;i++){stack.step(ms,{skipDrawing:true});I.onFrameEnded();}};
 const click=(x,y)=>{I.onMouseMove(...S.getLayer('CampaignUI').convertInverseCoords(x,y,0,[0,0]));step();I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step(2);},button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 step(5);const C=G.__campaign,levels=C.config.Levels,index=levels.findIndex(l=>l.Id===stage);C.save.PrologueDone=true;for(const l of levels.slice(0,index))C.save.Completed[l.Id]=true;if(stage[0]==='5')C.save.SecretRevealed=true;
 const U=S.__levelsUI;U.chooseChapter(+stage[0]);U.chooseLevel(stage);step(3);button(U.launch);
 for(let i=0;i<900;i++){step();const q=stack.getCurrentScene();if(q?.__missionStory?.director){S=q;break;}await wait(6);}
 const M=S.__missionStory,R=S.__campaignRun,V=S.getVariables(),D=M.director,W=S.__waveManager,A=S.__audio,shots=[];step(40);
 for(let i=0;i<6&&!D.ready;i++){button(M.d.root.visible?M.d.skip:M.skip);step(30);await wait(30);}ok(D.ready,'the opening is skipped');
 const shot=async n=>{stack.step(33,{skipDrawing:false});I.onFrameEnded();const c=G.getRenderer().getCanvas(),o=document.createElement('canvas');o.width=960;o.height=Math.round(960*c.height/c.width);o.getContext('2d').drawImage(c,0,0,o.width,o.height);shots.push([n,o.toDataURL('image/jpeg',.85)]);};
 for(const [n,who] of [[6,'Jack'],[12,'Queen'],[18,'King'],[24,'Ace']]){
  V.get('Lives').setNumber(500);V.get('Wave').setNumber(n-1);V.get('LastRewardedWave').setNumber(n-1);R.started=new Set(Array.from({length:n-1},(_,i)=>i+1));R.pendingWave=true;step(3);
  let m=null;for(let i=0;i<1500&&!m;i++){step(1);m=(D.masks||[]).find(q=>q.who===who);if(i%40===0)await wait(1);}
  info.state={wave:V.get('Wave').getAsNumber(),active:V.get('WaveActive').getAsBoolean(),started:[...R.started].slice(-3),pending:R.pendingWave,on:S.getObjects('Enemy').map(e=>e.getVariables().get('EnemyType').getAsString()+e.getBehavior('Health').MaxHealth()+(e.__creatureState?.dying?'d':'')),plan:R.level.Waves[n-1].Enemies,modal:M.modal()};
  ok(m,'wave '+n+': the echo of '+who+' comes in');const type=m.e.getVariables().get('EnemyType').getAsString(),hp=V.get('EnemyTypes').getChild(type).getChild('HP').getAsNumber(),h=m.e.getBehavior('Health');
  info[who]={type,hp,max:h.MaxHealth(),name:m.name.text};ok(h.MaxHealth()>=hp&&!/^(Jack|Queen|King|Ace|Joker)$/.test(type),who+' is only an echo: a '+type+' with its own stats');ok(!R.boss,'it is no boss: no boss bar');ok(!Object.values(A.config.BossMusic).includes(A.desired),'and no boss theme');
  const x0=m.e.getX(),y0=m.e.getY();step(60);await wait(20);ok(Math.hypot(m.e.getX()-x0,m.e.getY()-y0)>5,'it walks the road');step(40);await shot(who);
  ok(Math.hypot(m.p.x-m.e.getCenterXInScene(),m.p.y-m.e.getCenterYInScene())<120,'the figure stays on it');
  S.__starCannon.deal(null,m.e,1e9);step(60);ok(!D.masks.includes(m)&&m.gone,'and the figure is gone when it falls');
  if(n<24){for(let i=0;i<6000&&V.get('WaveActive').getAsBoolean();i++){for(const x of S.getObjects('Enemy'))if(!x.getBehavior('Health').IsDead())S.__starCannon.deal(null,x,1e9);W.elapsed+=1;step(1);if(i%40===0)await wait(0);}ok(!V.get('WaveActive').getAsBoolean(),'wave '+n+' is cleared as usual');step(10);}
 }
 ok(D.stats.masks.length===4,'each echo came once');return{checks,info,shots};
})()
