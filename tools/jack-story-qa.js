// Jack's story scenes in the real game, started from Levels: the Stage 1-4 ending and the Stage 1-5 opening and ending.
//   python -B tools/balance-browser.py tools/jack-story-qa.js validation/jack-story-5.json --levels --mode=5
// modes: 4 (ending of 1-4 from the moment both heroes are aboard), 5 (opening), 5skip, 5end (opening skipped, boss killed, ending), 5endskip.
// Add -id for Indonesian, -shot to return JPEG frames of every phase in info.shots.
(async()=>{
 const G=testGame,I=G.getInputManager(),stack=G.getSceneStack(),mode=globalThis.BALANCE_MODE||'5',stage=mode[0],checks=[],info={phases:[]},shots={},wait=ms=>new Promise(r=>setTimeout(r,ms));let S=stack.getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' | '+JSON.stringify(info).slice(-1500));checks.push(m);};
 const step=(n=1,ms=16.667,render=false)=>{for(let i=0;i<n;i++){stack.step(ms,render?undefined:{skipDrawing:true});I.onFrameEnded();}};
 const click=(x,y)=>{I.onMouseMove(...S.getLayer('CampaignUI').convertInverseCoords(x,y,0,[0,0]));step();I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step(2);},button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 const shot=name=>{if(!mode.includes('-shot')||shots[name])return;step(1,1,true);const c=G.getRenderer().getCanvas(),o=document.createElement('canvas');o.width=960;o.height=Math.round(960*c.height/c.width);o.getContext('2d').drawImage(c,0,0,o.width,o.height);shots[name]=o.toDataURL('image/jpeg',.82);};
 step(5);const C=G.__campaign;if(mode.includes('-id'))G.__i18n.set('id');C.save.PrologueDone=true;for(let n=1;n<Number(stage);n++)C.save.Completed['1-'+n]=true;
 const U=S.__levelsUI;U.chooseChapter(1);U.chooseLevel('1-'+stage);step(3);button(U.launch);
 for(let i=0;i<600;i++){step();const q=stack.getCurrentScene(),m=q?.__missionStory;if(m&&(stage==='4'?q.__outpost?.plan:m.director)){S=q;break;}await wait(6);}
 const M=S.__missionStory,R=S.__campaignRun,V=S.getVariables(),J=S.__jack,X=S.__rift,T=x=>G.__i18n.tr(x);ok(M&&R.level.Id==='1-'+stage,'Stage 1-'+stage+' opens from Levels with its story');
 for(let i=0;i<80&&!X.ready();i++){await wait(25);step();}ok(X.ready(),'portal, fireball and hound sheets are loaded');
 const P=stage==='4'?S.__outpost.plan:M.director.plan,next=()=>{M.d.finishTyping();button(M.d.next);},sounds=()=>S.__audio.stats.requested;
 let last='';const seen={crossOut:0,crossIn:0,cut:false,feet:0};
 const advance=(until,limit=2400)=>{   // play in real steps, pressing NEXT on every line
  for(let i=0;i<limit&&!until();i++){
   step(1,33.333);if(P.phase!==last){last=P.phase;info.phases.push(last);}
   const p=P.portal,j=P.jack;if(p&&!p.done&&j&&!j.dead&&j.portal){const w=p.passers.get('jack');if(w){const s=(j.x-p.x)*p.side;if(Math.abs(s)<8)seen.cut=true;if(/rift/.test(P.phase))seen.crossOut++;else seen.crossIn++;ok(j.body.visible===false&&w.a.length===2&&w.b.length===2,'Jack is drawn in two masked halves while he crosses the portal')&&0;checks.pop();}}
   const t=P.age;for(const [ph,at] of SHOTS)if(P.phase===ph&&t>=at)shot(ph+'@'+at);
   if(until())break;
   if(M.d.root.visible&&['intro','cinematic'].includes(M.phase)&&!P.hold){if(M.d.typing())M.d.finishTyping();step(2,33.333);shot('line '+M.i+' '+P.phase);next();}
  }
  ok(until(),'reached the next part ('+P.phase+', t='+P.age.toFixed(1)+')');checks.pop();
 };
 const SHOTS=[['wake',.9],['wake',2.6],['wake',3.3],['lookAround',1.4],['rift',1.5],['rift',2.7],['rift',3.1],['rift',3.6],['rift',4.5],['rift',5.4],['reveal',1.4],['withdraw',1],['withdraw',1.5],['withdraw',2.4],['posts',.8],['gather',.6],['cast',1],['cast',1.7],['cast',3.2],['suction',.9],['suction',1.8],['suction',2.4],['suction',3],['rise',.6],['rise',3.2],['rise',4.1],['fade',.3],
  ['liftoff',1.2],['fireball',.7],['fireball',1.1],['fireball',1.7],['fireball',2.4],['fireball',3],['jackReturns',.4],['jackReturns',1.5],['jackReturns',1.9],['jackReturns',3]];
 const art=p=>/Jack_(Down|Up|Left|Right)\.png/.test(['Down','Up','Left','Right'].map(d=>J.config.Views[d]).find(v=>G.getImageManager().getPIXITexture(v.Image).baseTexture===p.body.texture.baseTexture)?.Image||'');
 if(stage==='4'){
  const O=S.__outpost;O.skip();step(4);ok(!P.portal&&!P.jack,'no portal or Jack on the field before the ending');
  for(const v of P.fleet){v.departed=true;v.flight=9;v.sprite.visible=false;}for(const a of Object.values(M.actors)){a.caveAlpha=0;a.sprite.visible=false;}O.command.sprite.visible=false;P.personal.onboard=true;M.phase='outpostAction';P.phase='privateDialogue';M.next();
  ok(P.phase==='liftoff','Warden and Astra lift off in their own small ship');
  advance(()=>P.phase==='jackDialogue');ok(seen.cut&&seen.crossOut>20,'Jack crosses the upright portal, cut by its plane ('+seen.crossOut+' masked frames)');
  ok(P.jack&&art(P.jack)&&P.jack.body.visible&&P.jack.alpha===1&&P.jack.y>P.portal.y-10,'Jack stands in front of the portal with the pixel sheet');
  ok(M.d.line.Speaker==='Jack'&&T(M.d.line.Text)===(mode.includes('-id')?'Aku menemukanmu.':'I found you.'),'Jack: '+T(M.d.line.Text));ok(sounds().JackThreatGrowl===1,'one growl for the line');
  advance(()=>P.phase==='fireball'&&P.age>.6);const ship=P.personal,x0=ship.x;ok(P.jack.mode==='Cast'&&P.fireball.visible,'he raises his hand and the fireball grows in it');
  advance(()=>ship.knocked);ok(sounds().FireGather===1&&sounds().FireThrow===1&&sounds().FireImpact===1,'gather, throw and impact sounds follow the animation');
  advance(()=>P.phase==='jackReturns');const right=S.__chapterMap.config.Surface.right;ok(ship.x>right+100&&ship.x>x0,'the ship is knocked off the right side of the map');
  advance(()=>P.collapse);ok(seen.crossIn>20&&P.portal&&P.portal.closing,'Jack walks back inside and only then the portal closes ('+seen.crossIn+' masked frames)');
  advance(()=>P.phase==='fade');ok(P.closed&&!P.portal&&!P.jack&&X.portals.size===0,'portal and Jack are cleaned up');
 }else if(!mode.includes('end')){
  const D=M.director;ok(!D.ready&&!R.canStart(1)&&!D.music,'waves and the soundtrack wait for the opening');
<<<<<<< HEAD
  advance(()=>P.phase==='wakeTalk');
  ok(M.actors.Astra.down===0&&M.actors.Astra.sprite.rotation===0,'Warden helps Astra stand beside the wreck');
  advance(()=>P.phase==='ruinTalk'&&M.i>=4);
  ok(M.lines.some(l=>l.Key==='story.emberfall_01_05.lines_09')&&!P.jack&&!P.portal&&!S.getObjects('Enemy').length&&!R.canStart(1),'the defenders discuss preparations with no Jack, portal or enemies');
  if(mode.includes('skip')){button(M.d.skip);step(4);}
  else advance(()=>D.ready,4000);
  ok(D.ready&&!D.music&&!P.portal&&!P.jack&&X.portals.size===0&&!J.title&&M.shieldOn,'shield comes up and preparation starts before Jack');
=======
  if(mode.includes('skip')){
   advance(()=>P.phase==='rift'&&P.age>3);ok(P.portal&&P.jack,'skipping in the middle of the portal scene');button(M.skip);step(4);ok(D.ready&&D.music&&!P.portal&&!P.jack&&X.portals.size===0&&!J.title,'SKIP clears Jack, portal and name card and opens the stage');
  }else{
   advance(()=>P.phase==='wakeTalk');ok(M.actors.Astra.down===0&&M.actors.Astra.sprite.rotation===0,'Warden helps Astra back on her feet beside the wreck');
   advance(()=>P.phase==='jackTalk');ok(seen.cut&&seen.crossOut>20&&art(P.jack),'Jack comes out of the upright portal ('+seen.crossOut+' masked frames)');
   advance(()=>P.phase==='reveal'&&P.age>1);info.title=[J.title?.name_.text,J.title?.sub.text,T('THE UNDEAD COMMANDER'),!!D.music];ok(J.title?.name_.text==='JACK'&&J.title.sub._text===T('THE UNDEAD COMMANDER')&&D.music,'name card JACK / '+J.title.sub.text+' with the soundtrack');step(4,33);ok(S.__audio.desired==='FallenCommander','The Fallen Commander is the requested music');
   advance(()=>D.ready,4000);ok(seen.crossIn>20&&X.portals.size===0&&!P.jack,'he goes back through the portal and it closes');
   ok(['JackLowGrowl','JackThreatGrowl','JackLaughShort','JackAngryRoar','RiftOpen','RiftClose','RiftPass'].every(k=>sounds()[k]>0),'voice and portal cues were played');
  }
>>>>>>> f13e71e6c901d3436ef89ee69017f40fd29ee98a
  step(20,33);ok(!M.modal()&&R.canStart(1),'the stage can start');const a=Object.values(M.actors);ok(a.every(q=>q.sprite.visible&&Math.hypot(q.x-q.hx,q.y-q.hy)<2&&q.sprite.rotation===0),'both heroes stand at their posts');
  const base=S.getObjects('BaseMarker')[0],point=S.__chapterMap.config.Points.at(-1);
  ok(base.isHidden()&&base.getCenterXInScene()===point.X&&base.getCenterYInScene()===point.Y&&!S.__freePlacement.blockers.some(o=>o.owner===base)&&!S.getObjects('Ground_Decoration').some(o=>o.getVariables().get('Kind').getAsString()==='RouteBase'),'Finish keeps its endpoint and removes the building and its collider');
  ok(!(S.__freePlacement.extraBlockers||[]).length,'the crash site and the heroes block no tower placement');shot('play');
 }else{
  const D=M.director;D.skip();step(4);const last=R.level.Waves.length;V.get('Wave').setNumber(last-1);V.get('LastRewardedWave').setNumber(last-1);R.started=new Set(Array.from({length:last-1},(_,i)=>i+1));R.pendingWave=true;step(3);
  const W=S.__waveManager;W.elapsed=V.get('SpawnInterval').getAsNumber();step(2);const e=R.boss.enemy;ok(e.getVariables().get('EnemyType').getAsString()==='Jack','Jack is the boss of the last wave');
  const kill=x=>S.__starCannon.deal(null,x,1e9);for(let n=0;n<Math.ceil(J.config.Intro.Duration/.033)+60;n++){step(1,33.333);for(const x of S.getObjects('Enemy'))if(x!==e&&!x.getBehavior('Health').IsDead())kill(x);}
  kill(e);step(3,33);ok(R.bossKilled&&!D.music,'the soundtrack is released when Jack falls');
  for(let n=0;n<3000&&!R.finished;n++){step(1,33.333);W.elapsed+=1;for(const x of S.getObjects('Enemy'))if(x!==e&&!x.getBehavior('Health').IsDead())kill(x);}
  ok(R.finished,'the last wave is cleared');ok(!R.result.visible&&!C.save.Completed['1-5'],'no Mission Complete before the ending');ok(P.jack||J.fallen,'Jack is still kneeling on the field');
  advance(()=>P.phase==='fallenLook');const corpse=P.jack,at=[corpse.x,corpse.y];
  ok(corpse.mode==='Kneel'&&corpse.box.visible,'Jack remains kneeling in Emberfall at zero HP');
  advance(()=>P.phase==='fallenTalk'&&M.i===1);
  ok(M.d.full()===(mode.includes('-id')?'Jika aku tak bisa membawamu...':'If I cannot take you...'),'Jack gives his first dying line manually');
  advance(()=>P.phase==='fallenTalk'&&M.i===2);
  ok(M.d.full()===(mode.includes('-id')?'...mungkin dia bisa.':'...perhaps he can.'),'the second line leaves his superior unidentified');
  advance(()=>P.phase==='cast'&&P.age>1.2);
  ok(P.portal&&P.portal.ry>P.portal.rx&&P.jack.mode==='PortalCast','existing vertical portal opens by the guards while Jack remains at his fall position');
  advance(()=>P.phase==='suction'&&P.age>1.7);
  ok(P.gripped&&Object.values(M.actors).every(a=>P.portal.passers.has(a.name))&&P.portal.inside.mask&&P.portal.outside.mask,'both guards hold hands and pass through the depth masks');
  ok(!P.jackDead&&M.d.line.Key!=='story.emberfall_01_05.cinematic_10','Jack has not delivered the final line during suction');
  if(mode.includes('portal-view')){step(1,16.667,true);return{checks,mode,info};}
  if(mode.includes('skip')){button(M.skip);step(3);}
  else{
   advance(()=>P.phase==='lastWords');
   ok(Object.values(M.actors).every(a=>a.gone&&!a.sprite.visible)&&P.portal.passers.size===0&&!P.portal.closing,'both guards are invisible before Jack speaks and the portal is still open');
   info.finalLine={text:M.d.full(),language:G.__i18n.lang,raw:M.d.line?.Text,dead:!!P.jackDead,laugh:!!P.laughed};
   ok(M.d.full()===(mode.includes('-id')?'Yang Mulia pasti senang.':'His Majesty will be pleased.')&&!P.jackDead&&!P.laughed,'Jack says the final line after absorption and waits for Next');
   advance(()=>P.phase==='fade');
   ok(P.laughed&&sounds().JackLaughSinister>0&&P.jackDead&&corpse.unlit&&corpse.glow.alpha===0&&P.closed&&X.portals.size===0,'Jack laughs and dies on the field before the portal closes');
   if(mode.includes('corpse-view')){step(1,16.667,true);return{checks,mode,info};}
   advance(()=>M.released);
  }
  step(6,33);
  ok(M.released&&C.save.Completed['1-5']&&C.save.JackDiedInEmberfall&&C.save.EmberfallDefendersInRift&&X.portals.size===0,'save records Jack’s death and both guards in the Rift');
  ok(P.jack===corpse&&corpse.x===at[0]&&corpse.y===at[1]&&corpse.box.visible&&!corpse.dead&&corpse.portal===null,'the same lifeless body stays where Jack fell');
  ok(C.chapterUnlocked(2)&&!C.chapterVisible(5)&&R.level.Id==='1-5'&&R.resultTitle.text==='CHAPTER 01 COMPLETE','Chapter 2 unlocks, Chapter 5 stays hidden and the result does not launch another scene');
  const writes=C.writes,gold=V.get('Money').getAsNumber();D.skip();step(6);
  ok(C.writes===writes&&V.get('Money').getAsNumber()===gold,'repeating cinematic finalization cannot save or reward twice');

  ok(C.save.Story['Mission1-5']&&C.save.Story['story_emberfall_01_05'],'the 1-5 story record is unlocked');step(30,33);ok(R.result.visible,'the result screen follows');shot('result');
 }
 info.seen=seen;info.stats=X.stats;if(mode.includes('-shot'))info.shots=shots;return{checks,mode,info};
})()
