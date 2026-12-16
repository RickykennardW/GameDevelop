// The five boss themes in the real game: when they start, that they are never doubled or restarted, and when they stop.
//   python -B tools/balance-browser.py tools/boss-music-qa.js validation/boss-music-5-5.json --levels --story --mode=5-5
// Stages 1-5, 2-5, 3-5, 4-5, 5-5; add -loss to lose the fight instead of winning it, -play to leave the openings unskipped.
(async()=>{
 const G=testGame,I=G.getInputManager(),stack=G.getSceneStack(),mode=globalThis.BALANCE_MODE||'2-5',stage=mode.slice(0,3),loss=mode.includes('-loss'),checks=[],info={log:[]},wait=ms=>new Promise(r=>setTimeout(r,ms));let S=stack.getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' | '+JSON.stringify(info).slice(-1500));checks.push(m);};
 const step=(n=1,ms=33.333)=>{for(let i=0;i<n;i++){stack.step(ms,{skipDrawing:true});I.onFrameEnded();}};
 const click=(x,y)=>{I.onMouseMove(...S.getLayer('CampaignUI').convertInverseCoords(x,y,0,[0,0]));step();I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step(2);},button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 step(5);const C=G.__campaign,levels=C.config.Levels,index=levels.findIndex(l=>l.Id===stage);C.save.PrologueDone=true;for(const l of levels.slice(0,index))C.save.Completed[l.Id]=true;if(stage[0]==='5')C.save.SecretRevealed=true;
 const U=S.__levelsUI;U.chooseChapter(+stage[0]);U.chooseLevel(stage);step(3);button(U.launch);
 for(let i=0;i<900;i++){step();const q=stack.getCurrentScene();if(q?.__missionStory?.director){S=q;break;}await wait(6);}
 const M=S.__missionStory,R=S.__campaignRun,V=S.getVariables(),D=M.director,A=S.__audio,themes=A.config.BossMusic,type={1:'Jack',2:'Queen',3:'King',4:'Ace',5:'Joker'}[stage[0]],theme=themes[type],file=A.config.Music[theme].File,all=Object.values(themes);
 A.unlocked=true;const on=()=>A.music.filter(s=>s.started&&s.sound&&s.target===1),bosses=()=>A.music.filter(s=>s.started&&all.some(t=>A.config.Music[t].File===s.file)),starts=()=>A.stats.bgmStarts[theme]||0;
 // every frame: at most one theme, and never before its boss stands on the field
 const watch=(n,ms=33.333)=>{for(let i=0;i<n;i++){step(1,ms);const b=bosses();if(b.length>1)throw Error('two boss themes at once');if(all.includes(A.desired)){if(A.desired!==theme)throw Error('wrong theme '+A.desired);const e=R.boss?.enemy;if(!e||!S.getObjects('Enemy').includes(e)||M.modal()||!R.boss.fighting)throw Error('theme outside the fight: '+JSON.stringify({e:!!e,modal:M.modal()}));}}};
 ok(D.phase==='opening'||M.modal(),'the opening is on screen');watch(40);ok(!bosses().length,'no boss theme at stage start or in the opening');
 for(let i=0;i<6&&!D.ready;i++){button(M.d.root.visible?M.d.skip:M.skip);watch(30);await wait(30);}ok(D.ready,'the opening is skipped');
 watch(60);await wait(60);ok(!all.includes(A.desired),'SKIP does not start the theme early');
 const last=R.level.Waves.length;V.get('Wave').setNumber(last-1);V.get('LastRewardedWave').setNumber(last-1);R.started=new Set(Array.from({length:last-1},(_,i)=>i+1));R.pendingWave=true;step(3);ok(!all.includes(A.desired),'not when the boss wave is called');
 const W=S.__waveManager;W.elapsed=V.get('SpawnInterval').getAsNumber();step(1);for(let i=0;i<300&&!R.boss;i++)watch(1);ok(R.boss,type+' is on the battlefield');ok(!all.includes(A.desired),'nor on the frame it appears');
 const e=R.boss.enemy,kill=x=>S.__starCannon.deal(null,x,1e9),clear=()=>{for(const x of S.getObjects('Enemy'))if(x!==e&&!x.getBehavior('Health').IsDead())kill(x);};let t=0;
 for(;t<20&&A.desired!==theme;t+=.0333){watch(1);clear();}info.intro=+t.toFixed(2);ok(A.desired===theme&&t>1,type+': '+theme+' starts '+t.toFixed(1)+' s after the spawn, when the entrance is over');
 for(let i=0;i<200&&!bosses().some(s=>s.file===file);i++){watch(1);clear();await wait(15);}
 for(let i=0;i<80;i++){watch(1);clear();await wait(4);}
 const s=bosses()[0];ok(s&&s.sound&&s.target===1,'it really plays on a music channel');const rate=s.sound.getRate?.()??1,loop=s.sound.getLoop?.()??true;info.rate=rate;ok(rate===1&&loop,'looping at its own pitch');ok(on().length===1,'and it is the only music on');
 const n=starts();V.get('Lives').setNumber(500);
 for(const speed of [5,10]){S.getTimeManager().setTimeScale(speed);watch(45);await wait(20);ok(bosses()[0]?.sound&&(bosses()[0].sound.getRate?.()??1)===1&&starts()===n&&A.desired===theme,'same pitch and no restart at x'+speed);}S.getTimeManager().setTimeScale(1);
 for(let i=0;i<10;i++){S.__starCannon.deal(null,e,30);watch(15);}ok(starts()===n,'damage and skills do not restart it');
 const was={...A.settings},snd=bosses()[0].sound,set=snd.setVolume;let vol=-1;snd.setVolume=function(v){vol=v;return set.call(this,v);};   // the headless browser has no audio device: read the volume the game asks for
 A.settings.MuteMusic=true;A.applyMix();ok(vol===0,'Mute music silences it');A.settings.MuteMusic=false;A.settings.Music=40;A.applyMix();const low=vol;A.settings.Music=80;A.applyMix();const high=vol;info.vol=[low,high];ok(Math.abs(high-2*low)<.02*high+.01&&high>0,'and follows the Music slider');Object.assign(A.settings,was);A.applyMix();
 if(S.__pauseUI?.open){info.pause=true;S.__pauseUI.open();step(20);ok(starts()===n&&bosses().length<=1,'the pause menu does not restart it');(S.__pauseUI.close||S.__pauseUI.resume)?.call(S.__pauseUI);step(5);ok(starts()===n,'nor does resuming');}
 info.voice=(S.__bossVoice?.log||[]).slice(0,40);
 if(loss){
  V.get('Lives').setNumber(0);for(let i=0;i<400&&bosses().some(q=>q.file===file&&q.target===1);i++){step(1);await wait(4);}for(let i=0;i<120;i++){step(1);await wait(4);}
  info.flow=A.flow;info.desired=A.desired;ok(A.flow==='GAME_OVER'||V.get('DefeatActive').getAsBoolean(),'the fight is lost');ok(A.desired!==theme&&!bosses().length,'the theme is gone and the defeat takes over');return{checks,mode,info};
 }
 kill(e);const gain=()=>A.music.find(q=>q.file===file)?.gain||0;watch(2);ok(A.desired!==theme,type+' falls: the theme is let go at once');for(let i=0;i<43;i++){step(1);clear();await wait(2);}info.half=gain();ok(info.half<.75,'1.5 s later it is clearly fading');
 let fade=45;for(;fade<240&&bosses().length;fade++){step(1);clear();await wait(6);}ok(!bosses().length,'and it is gone '+(fade/30).toFixed(1)+' s after the fall');
 for(let i=0;i<4000&&!R.finished;i++){step(1);W.elapsed+=1;clear();if(i%20===0)await wait(0);}ok(R.finished,'the last wave is cleared');
 for(let i=0;i<400;i++){step(1);if(A.desired)info.song=A.desired;if(bosses().length)throw Error('the theme came back in the ending');if(i%10===0)await wait(8);}info.ending=info.song||'silence';
 for(let k=0;k<6&&!M.released;k++){step(30);if(!M.released)button(M.d.root.visible?M.d.skip:M.skip);step(3);await wait(20);}for(let i=0;i<120;i++){step(1);if(i%10===0)await wait(8);}
 info.after=A.desired;ok(M.released&&!bosses().length&&starts()===n,'SKIP in the ending leaves no boss theme behind');
 return{checks,mode,info};
})()
