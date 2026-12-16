// The story of Chapters 2 to 5 in the real game, started from Levels: opening, mid-stage event, boss theme, ending, flags, result.
//   python -B tools/balance-browser.py tools/chapter-story-qa.js validation/chapter-story-2-5.json --levels --story --mode=2-5
// Add -id for Indonesian, -skip to press SKIP in every scene, -open to stop after the opening, -shot for JPEG frames in shots,
// -song to log the music through a boss fight.
(async()=>{
 const shots=[];try{return await play();}catch(e){if(!shots.length)throw e;return{failed:String(e.message).slice(0,3000),shots};}
 async function play(){
 const G=testGame,I=G.getInputManager(),stack=G.getSceneStack(),mode=globalThis.BALANCE_MODE||'2-1',stage=mode.slice(0,3),has=w=>mode.includes('-'+w),checks=[],info={steps:0,lines:[],log:[]},wait=ms=>new Promise(r=>setTimeout(r,ms));let S=stack.getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' | '+JSON.stringify(info).slice(-1400));checks.push(m);};
 const step=(n=1,ms=16.667,render=false)=>{for(let i=0;i<n;i++){stack.step(ms,render?undefined:{skipDrawing:true});I.onFrameEnded();}};
 const click=(x,y)=>{I.onMouseMove(...S.getLayer('CampaignUI').convertInverseCoords(x,y,0,[0,0]));step();I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step(2);},button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 const shot=name=>{if(!has('shot')||shots.length>150)return;step(1,1,true);const c=G.getRenderer().getCanvas(),o=document.createElement('canvas');o.width=800;o.height=Math.round(800*c.height/c.width);o.getContext('2d').drawImage(c,0,0,o.width,o.height);shots.push([name,o.toDataURL('image/jpeg',.8)]);};
 step(5);const C=G.__campaign,levels=C.config.Levels,index=levels.findIndex(l=>l.Id===stage);if(has('id'))G.__i18n.set('id');C.save.PrologueDone=true;for(const l of levels.slice(0,index))C.save.Completed[l.Id]=true;if(stage[0]==='5')C.save.SecretRevealed=true;
 const U=S.__levelsUI;ok(C.chapterVisible(5)===(stage[0]==='5'),'Chapter 5 is hidden before the reveal');
 U.chooseChapter(+stage[0]);U.chooseLevel(stage);step(3);button(U.launch);
 for(let i=0;i<900;i++){step();const q=stack.getCurrentScene();if(q?.__missionStory?.director){S=q;break;}await wait(6);}
 const M=S.__missionStory,R=S.__campaignRun,V=S.getVariables(),D=M?.director,A=S.__audio;ok(D&&R.level.Id===stage,'Stage '+stage+' opens from Levels with its story');
 const art=C.config.Story.Art;for(const f of [...art.StoryFiles,...Object.values(art.BossStory).flatMap(b=>Object.values(b.Views).map(v=>v.Image))]){for(let i=0;i<200&&!G.__storyKit.tex(f);i++)await wait(8);}
 const requested=[],req=A.requestMusic;A.requestMusic=function(id){requested.push([id,D.phase,+(V.get('Wave').getAsNumber())]);return req.apply(this,arguments);};
 const surface=S.__chapterMap.config.ImageRect,view=()=>{const l=S.getLayer(''),z=l.getCameraZoom(),w=l.getCameraWidth(),h=l.getCameraHeight();return{l:l.getCameraX()-w/2,r:l.getCameraX()+w/2,t:l.getCameraY()-h/2,b:l.getCameraY()+h/2,z};};
 const advance=async(until,limit=9000)=>{
  let since=0,last='',walked={};
  for(let i=0;i<limit&&!until();i++){
   step(1,33.333);if(i%4===0)await wait(0);since+=.0333;
   if(D.step!==last){last=D.step;info.steps++;}
   if(until())break;
   if(M.phase==='outpostAction'&&since>1.25&&!D.veil.v){shot(D.step);since=0;}
   else if(D.veil.v>0&&since>2&&D.card){shot('card');since=0;}
   if(M.d.root.visible&&['intro','cinematic'].includes(M.phase)){
    step(10,33.333);if(M.d.typing())M.d.finishTyping();step(1,33.333);const text=M.d.body.text,full=M.d.full();info.lines.push(M.d.line.Speaker+': '+full);ok(text===full&&full.length>0,'the whole line is shown');checks.pop();if(has('id')&&M.d.line.Key)ok(G.__i18n.has(M.d.line.Key)&&full!=='','line has Indonesian '+M.d.line.Key),checks.pop();
    const r=M.d.rect,b=M.d.body;ok(b.y+b.height<=M.d.next.rect.y+2&&r.y>=0&&r.x>=0,'the text clears the buttons');checks.pop();shot('line');since=0;button(M.d.next);
   }
  }
  ok(until(),'reached the next part (phase '+D.phase+', step '+D.step+')');checks.pop();
 };
 const clean=name=>{info.stats={missing:D.stats.missing,late:D.stats.late,blocked:D.stats.blockedAt};ok(!D.stats.missing.length,name+': every place exists');ok(!D.stats.late.length,name+': no step ran into its time limit');ok(!D.stats.blocked,name+': every walk reaches its goal');};
 // ---------------------------------------------------------------- opening
 ok(D.phase==='opening'&&!D.ready&&!R.canStart(1)&&M.modal(),'waves wait for the opening');
 if(has('skip')){step(40,33.333);button(M.d.root.visible?M.d.skip:M.skip);step(3);}else await advance(()=>D.ready);
 ok(D.ready&&!D.pups.size&&!D.mobs.size&&!D.holos.size&&!D.vortex.size&&!D.duo&&!S.__cameraFocus,'the opening leaves nothing behind');clean('opening');
 const crew=Object.values(M.actors);step(30,33.333);ok(!M.modal()&&R.canStart(1)&&crew.every(a=>a.sprite.visible&&a.sprite.rotation===0&&Math.hypot(a.x-a.hx,a.y-a.hy)<2),'both stand at their posts and wave 1 can be called');
 ok(!requested.some(q=>Object.values(A.config?.BossMusic||{}).includes(q[0])),'no boss theme during the opening');shot('play');
 if(has('open'))return{checks,mode,info,shots};
 // ---------------------------------------------------------------- event
 const W=S.__waveManager,kill=x=>S.__starCannon.deal(null,x,1e9),jump=n=>{V.get('Wave').setNumber(n-1);V.get('LastRewardedWave').setNumber(n-1);R.started=new Set(Array.from({length:n-1},(_,i)=>i+1));};
 const ev=M.def.Script.Event;
 if(ev){
  jump(ev.Before);ok(!R.canStart(ev.Before),'the next wave waits for the discovery');
  if(has('skip')){step(30,33.333);button(M.skip.visible?M.skip:M.d.skip);step(3);}else{await advance(()=>D.phase==='event');await advance(()=>D.eventDone);}
  ok(D.eventDone&&C.save[ev.Flag]===true&&D.phase==='play','the discovery is saved');step(3,33.333);ok(R.canStart(ev.Before),'and the wave can be called');
 }
 // ---------------------------------------------------------------- last wave
 const last=R.level.Waves.length;jump(last);R.pendingWave=true;step(3);W.elapsed=V.get('SpawnInterval').getAsNumber();step(2);let e=null;
 if(R.level.Boss){
  e=R.boss.enemy;const type=e.getVariables().get('EnemyType').getAsString(),theme=S.getVariables().get('AudioConfig').toJSObject().BossMusic[type],owner=S['__'+type.toLowerCase()];
  ok(requested.every(q=>q[0]!==theme),type+': the theme has not started when the wave is called');let introLen=0;
  for(let i=0;i<400&&!R.boss.fighting;i++){step(1,33.333);introLen+=.0333;for(const x of S.getObjects('Enemy'))if(x!==e&&!x.getBehavior('Health').IsDead())kill(x);}
  ok(R.boss.fighting&&A.desired===theme&&introLen>1,type+': the theme starts when its entrance is over ('+introLen.toFixed(1)+' s after it appears)');
  const n=requested.filter(q=>q[0]===theme).length;ok(n===1,'it is asked for once');S.getTimeManager().setTimeScale(5);step(120,33.333);S.getTimeManager().setTimeScale(1);for(let i=0;i<5;i++){S.__starCannon.deal(null,e,50);step(20,33.333);}
  ok(requested.filter(q=>q[0]===theme).length===1&&A.desired===theme,'skills, damage and dev speed never restart it');
  const name=R.bossName.text;ok(name===type.toUpperCase(),'the HP bar shows only '+name);shot('boss fight');
  info.voice=S.__bossVoice?.log?.slice(-12);
  kill(e);step(4,33.333);ok(R.bossKilled&&A.desired!==theme,'the theme is released when '+type+' falls');
 }
 for(let i=0;i<4000&&!R.finished;i++){step(1,33.333);W.elapsed+=1;for(const x of S.getObjects('Enemy'))if(x!==e&&!x.getBehavior('Health').IsDead())kill(x);if(i%20===0)await wait(0);}
 ok(R.finished&&!R.result.visible,'the last wave is cleared and no result screen covers the ending');
 // ---------------------------------------------------------------- ending
 for(let i=0;i<120&&D.phase!=='closing';i++)step(1,33.333);ok(D.phase==='closing','the ending starts');
 if(has('skip')){for(let k=0;k<4&&!M.released;k++){step(30,33.333);if(D.phase==='closing')button(M.d.root.visible?M.d.skip:M.skip);step(3,33.333);}step(5,33.333);}else await advance(()=>M.released,30000);
 clean('ending');step(5,33.333);
 ok(M.released&&!D.pups.size&&!D.holos.size&&!D.vortex.size&&!S.__cameraFocus&&!M.root.visible,'the ending leaves nothing behind');
 ok(C.save.Completed[stage]===true&&C.save.Story['Mission'+stage]===true,'progress and the story record are saved');
 for(const f of M.def.Flags||[])ok(C.save[f]===true,'saved: '+f);
 if(stage==='4-5')ok(C.chapterVisible(5),'Chapter 5 is revealed');else if(stage[0]!=='5')ok(!C.chapterVisible(5),'Chapter 5 is still hidden');
 ok(JSON.parse(localStorage.getItem(C.config.StorageKey)).Completed[stage]===true,'the save is on disk');
 step(30,33.333);ok(R.result.visible,'the result screen follows');info.result=[R.resultTitle.text,R.resultInfo.text,R.resultProgress.text,R.nextStageInfo.text];shot('result');
 info.music=requested;return{checks,mode,info,shots};
 }
})()
