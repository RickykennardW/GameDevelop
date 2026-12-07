// Campaign story contracts (tools/campaign-story-runtime.js + CampaignConfig.Story). Run with --levels --story:
// PrologueDone is seeded, every story record starts sealed. Fast-clear fixture hits only shorten combat.
// Modes: full (default); shot-intro / shot-comms / shot-victory / shot-finale / shot-epilogue / shot-end / shot-archive stop there.
(async()=>{
 const G=testGame,I=G.getInputManager(),checks=[],wait=ms=>new Promise(r=>setTimeout(r,ms)),mode=globalThis.BALANCE_MODE||'full';let S=G.getSceneStack().getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m);checks.push(m);},step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){G.getSceneStack().step(ms);I.onFrameEnded();}};
 const move=(x,y,layer='CampaignUI')=>{I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step();};
 const click=(x,y,layer='CampaignUI')=>{move(x,y,layer);I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step();};
 const button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 const enter=async name=>{const previous=S;for(let i=0;i<300;i++){step();const current=G.getSceneStack().getCurrentScene();if(current&&current!==previous&&current.getName()===name)break;await wait(5);}S=G.getSceneStack().getCurrentScene();step(4);ok(S!==previous&&S?.getName()===name,'native transition reaches '+name);};
 const shot=name=>mode==='shot-'+name;
 step(4);const C=G.__campaign,story=C.config.Story,stored=()=>JSON.parse(localStorage.getItem(C.config.StorageKey)||'{}');
 // ------------------------------------------------------------------ A. data
 const missions=C.config.Levels.map(l=>story.Scenes['Mission'+l.Id]);
 ok(missions.every(Boolean)&&missions.length===25,'all 25 missions have a story scene');
 ok(missions.every(m=>m.Lines.length>=6&&m.Lines.length<=12&&m.Victory.length>=5&&m.Victory.length<=10&&m.Comms.length>=2&&m.Comms.length<=4&&m.Title&&m.Subtitle&&m.RecordSummary),'every mission has an intro (6-12), victory (5-10), 2-4 comms and a record summary');
 ok(missions.every((m,i)=>m.Comms.every(c=>c.Boss?C.config.Levels[i].Boss:c.Wave>=1&&c.Wave<=C.config.Levels[i].Waves.length)),'comms trigger only on configured waves or a real boss');
 const allLines=Object.values(story.Scenes).flatMap(s=>[...s.Lines,...(s.Victory||[]),...(s.Comms||[])]);
 ok(allLines.every(l=>story.Speakers[l.Speaker]&&l.Text&&(!Object.keys(story.Speakers[l.Speaker].Portraits).length||story.Speakers[l.Speaker].Portraits[l.Expression])),'every line has a known speaker and an existing expression portrait ('+allLines.length+' lines)');
 ok(!/[ÀàáäèéêìíòóöùúüÑñ]|sayang|kamu|aku\b/i.test(JSON.stringify(story)),'story text is English');
 const unlockIds=Object.values(story.Unlocks).flat();
 ok(story.Records.length===Object.keys(story.Scenes).length&&story.Records.every(id=>story.Scenes[id]&&story.Categories.includes(story.Scenes[id].Category))&&unlockIds.every(id=>story.Records.includes(id))&&story.Records.every(id=>id.startsWith('Prologue')||unlockIds.includes(id)),'every record is categorized and unlocked by exactly a mission win (or the Prologue)');
 ok(story.Scenes['Mission1-4'].Victory.some(l=>l.Text==='WHEN THE LAST LIGHT FALLS, THE SILENCE SHALL REMEMBER.'),'1-4 carries the Lumenari warning');
 ok(missions.slice(0,20).every(m=>!JSON.stringify(m).includes('Hollow Star')),'the Hollow Star is foreshadowed, never named before Chapter 5');
 ok(story.Scenes['Mission5-5'].BossTitle==='The Hollow Star'&&story.Scenes['Mission5-5'].Finale.Beacons.length===4,'5-5 is the Hollow Star with four beacons');
 ok(['Well... the stars are beautiful tonight.','You would\'ve loved this.','I kept my promise.','I just wish you were here to see it.'].every((t,i)=>story.Scenes.Epilogue.Lines[i].Text===t),'epilogue closes on the four final lines');
 ok(Object.keys(C.save.Story).every(id=>id.startsWith('Prologue')),'--story profile starts with every campaign record sealed');
 // ------------------------------------------------------------------ B. intro on first launch
 const U=S.__levelsUI;U.chooseLevel('1-1');step();button(U.launch);await enter('Game Scene');
 let R=S.__campaignRun,V=S.getVariables(),M=S.__missionStory;const writes0=C.writes;step(30);await wait(400);step(2);
 ok(M&&M.phase==='intro'&&M.d.root.visible&&M.title.text==='ASHES THAT ANSWER'&&M.sub.text.includes('Scorched Gate'),'first launch plays the 1-1 intro with title and location');
 ok(V.get('CampaignModal').getAsBoolean()&&V.get('CampaignUIConsumesClick').getAsBoolean(),'intro is modal and consumes clicks');
 R.pendingWave=true;step(20);ok(V.get('Wave').getAsNumber()===0&&!V.get('WaveActive').getAsBoolean()&&V.get('Money').getAsNumber()===R.level.StartingGold&&V.get('Lives').getAsNumber()===R.level.StartingLives,'no wave, gold or lives change while the intro plays');R.pendingWave=false;
 const {W,H}=R.screen(),mapW=S.__towerShopUI?.sidebarX||W;ok(M.d.portrait.visible&&M.d.portrait.texture.width>1,'speaker portrait is shown on the first intro line');ok(M.d.rect.x>=0&&M.d.rect.x+M.d.rect.w<=mapW+1&&M.d.rect.y>H*.5,'dialogue panel sits low and left of the shop sidebar');
 if(shot('intro')){step(60);return{checks,mode};}
 const first=M.d.line;button(M.d.next);if(M.d.line===first)button(M.d.next);ok(M.i===1&&M.d.line===M.def.Lines[1],'NEXT finishes typing, then advances one line');
 button(M.d.skip);step(2);ok(M.phase===''&&!V.get('CampaignModal').getAsBoolean()&&!M.root.visible,'SKIP ends the intro and returns control');
 ok(C.writes===writes0&&!C.save.Story['Mission1-1'],'watching or skipping the intro writes no story flag');
 // ------------------------------------------------------------------ C. comms (non-blocking)
 const clearWave=()=>{const W=S.__waveManager;W.elapsed+=10000;step();for(const e of S.getObjects('Enemy'))S.__starCannon.deal(null,e,1e9);step();for(const e of S.getObjects('Enemy').slice())if(e.getBehavior('Health').IsDead()&&e.getVariables().get('RewardPaid').getAsBoolean())e.deleteFromScene();for(const n of ['NovaWispDeathVisual','HoundDeathVisual'])for(const e of S.getObjects(n).slice())e.deleteFromScene();step(3);};
 R.pendingWave=true;step(3);ok(V.get('Wave').getAsNumber()===1,'wave 1 starts after the intro');step(30);
 ok(M.c.visible&&M.comm?.Wave===1&&!V.get('CampaignModal').getAsBoolean()&&!V.get('CampaignUIConsumesClick').getAsBoolean(),'wave 1 comms show without blocking play');
 const cb=M.c.getBounds();ok(cb.y>H*.5&&cb.x<mapW*.5&&cb.x+cb.width<=mapW,'comms panel stays bottom-left, off the boss bar and the sidebar');
 if(shot('comms'))return{checks,mode};
 // ------------------------------------------------------------------ D. defeat writes nothing; retry has no forced intro
 V.get('Lives').setNumber(0);step(160);ok(V.get('DefeatActive').getAsBoolean()&&!M.c.visible&&!C.save.Story['Mission1-1']&&!stored().Story?.['Mission1-1'],'defeat hides comms and writes no story flag');
 const retry=S.__gameOverUI.buttons.find(b=>b.id==='Levels');click(10,10,'GameOverUI');step(60);click(retry.x,retry.y,'GameOverUI');await enter('Levels');
 S.__levelsUI.chooseLevel('1-1');step();button(S.__levelsUI.launch);await enter('Game Scene');R=S.__campaignRun;V=S.getVariables();M=S.__missionStory;step(10);
 ok(M.phase==='card'&&!V.get('CampaignModal').getAsBoolean()&&M.title.text==='ASHES THAT ANSWER','a retry in the same session shows only the non-blocking mission card');
 // ------------------------------------------------------------------ E. first win: victory scene, unlock, then result
 const clearMission=()=>{for(let loop=0;loop<60&&!R.finished;loop++){if(!V.get('WaveActive').getAsBoolean())R.pendingWave=true;step(2);clearWave();}ok(R.finished&&C.save.Completed[R.level.Id],'native victory: '+R.level.Id);};
 clearMission();step(5);
 ok(M.phase==='victory'&&M.d.root.visible&&!R.result.visible&&V.get('CampaignModal').getAsBoolean(),'first win plays the victory scene before the result screen');
 ok(C.save.Story['Mission1-1']===true&&stored().Story['Mission1-1']===true&&!C.save.Story['Mission1-2'],'first win unlocks and persists only the 1-1 record');
 if(shot('victory')){step(40);return{checks,mode};}
 for(let n=0;n<80&&M.phase==='victory';n++)button(M.d.next);step(30);ok(M.phase===''&&R.result.visible&&R.resultTitle.text==='MISSION COMPLETE','reading every victory line hands over to the result screen');
 // ------------------------------------------------------------------ F. replay: no intro, no victory scene, no extra writes
 button(R.resultButtons[1]);await enter('Levels');S.__levelsUI.chooseLevel('1-1');step();button(S.__levelsUI.launch);await enter('Game Scene');R=S.__campaignRun;V=S.getVariables();M=S.__missionStory;step(5);
 ok(M.phase==='card'&&!V.get('CampaignModal').getAsBoolean(),'replay of a seen mission skips the intro');
 const replayWrites=C.writes;clearMission();step(5);
 ok(M.phase===''&&R.result.visible&&C.writes===replayWrites+0,'replay win goes straight to the result, no story or completion rewrite');
 // ------------------------------------------------------------------ G. Archives: sealed records stay spoiler-free
 V.get('IndexOpen').setBoolean(true);step(3);const ix=S.__unitIndex;ix.category='Story';ix.renderKey=null;step(3);
 const entry=id=>ix.entries.find(e=>e.id===id);
 ok(ix.entries.length===story.Records.length&&!entry('Mission1-1').locked&&entry('Mission1-2').locked&&entry('LoreLumenari').locked,'Archives list every record; only seen ones are open');
 ok(entry('Mission1-1').category.startsWith('Chronicle I')&&entry('LoreHollowStar').category==='The Silence'&&entry('MemFirstBloom').category==='Character Memories','records carry their Archives category');
 ix.select('LoreHollowStar');step(3);ok(ix.objects.detailName.getString()==='???'&&!Object.values(ix.objects).filter(o=>o.getString&&!o.isHidden()).map(o=>o.getString()).join('|').includes('Hollow Star'),'a sealed record shows neither its title nor its text');
 ix.select('Mission1-1');step(3);ok(ix.readRect,'an open mission record offers READ RECORD');if(shot('archive')){step(20);return{checks,mode};}
 const rr=ix.readRect;click(rr.x+rr.w/2,rr.y+rr.h/2,'IndexDetail');step(3);ok(ix.reader&&ix.reader.lines.length===story.Scenes['Mission1-1'].Lines.length+story.Scenes['Mission1-1'].Victory.length,'the record replays intro and victory lines');
 button(ix.reader.d.skip);step(3);ok(!ix.reader&&JSON.stringify(stored().Completed)===JSON.stringify(C.save.Completed),'closing the record changes no progress');V.get('IndexOpen').setBoolean(false);step(3);
 // ------------------------------------------------------------------ H. 5-5: boss title, finale beacons, epilogue, THE END, credits
 for(const l of C.config.Levels.slice(0,24))C.save.Completed[l.Id]=true;C.persist();
 button(R.resultButtons[1]);await enter('Levels');ok(C.available('5-5'),'fixture opens 5-5');S.__levelsUI.chooseChapter(5);S.__levelsUI.chooseLevel('5-5');step();button(S.__levelsUI.launch);await enter('Game Scene');
 R=S.__campaignRun;V=S.getVariables();M=S.__missionStory;step(10);await wait(400);ok(M.phase==='intro'&&M.title.text==='THE LAST BLOOM','5-5 intro plays');button(M.d.skip);step(2);
 let bossLabel='',bossComms=0;
 for(let loop=0;loop<60&&!R.finished;loop++){if(!V.get('WaveActive').getAsBoolean())R.pendingWave=true;step(2);S.__waveManager.elapsed+=10000;step(3);if(R.boss&&!R.bossKilled){step(2);bossLabel=R.bossName.text;bossComms=Math.max(bossComms,(M.comm?.Boss?1:0)+M.comms.filter(c=>c.Boss).length);}clearWave();}
 ok(R.finished&&R.bossKilled,'5-5 native victory with the boss killed');
 ok(bossLabel==='THE HOLLOW STAR'&&R.chapter.Boss.Name!=='The Hollow Star','boss bar names the Hollow Star (display only; boss data unchanged)');
 ok(bossComms>=1,'boss arrival triggers boss comms');
 step(5);ok(M.phase==='victory'&&!R.result.visible,'5-5 victory scene holds the result');
 for(const id of story.Unlocks['5-5'])ok(C.save.Story[id]===true,'5-5 unlocks '+id);
 step(60*7);ok([0,1,2,3].every(n=>M['beaconLabel'+n]?.visible&&M['beaconLabel'+n].alpha===1),'the four beacons light in sequence');
 if(shot('finale'))return{checks,mode};
 for(let n=0;n<80&&M.phase==='victory';n++)button(M.d.next);ok(M.phase==='epilogue','the last victory line leads into the epilogue');
 const audioSettings=JSON.stringify(S.__audio?.settings);step(60*2);ok(!S.__audio||S.__audio.duckUntil>S.__audio.now&&JSON.stringify(S.__audio.settings)===audioSettings,'the epilogue asks the mixer to duck music and leaves player audio settings untouched (headless: no audible check)');
 let sawCups=false,sawLines=[];for(let n=0;n<60*60&&M.phase==='epilogue';n++){step();if(M.beat===3)sawCups=true;if(M.small.visible&&M.small.text&&!sawLines.includes(M.small.text))sawLines.push(M.small.text);if(shot('epilogue')&&M.beat===4+story.Scenes.Epilogue.Lines.length&&M.beatAge>2)return{checks,mode};}
 ok(sawCups&&story.Scenes.Epilogue.Lines.every(l=>sawLines.includes(l.Text)),'epilogue shows the two cups and every final line');
 ok(M.phase==='end','epilogue ends on the title card');step(60*3);ok(M.big.text==='STARFALL BASTION'&&M.small.text==='THE END'&&M.small.visible,'STARFALL BASTION / THE END');
 if(shot('end'))return{checks,mode};
 step(60*4);ok(M.credits.visible&&M.credits.children.length>0,'credits roll');
 button(M.skip);step(30);ok(M.phase===''&&R.result.visible&&R.resultTitle.text==='CAMPAIGN COMPLETE','SKIP leaves the credits for the campaign result');
 ok(Object.keys(stored().Completed).length===25&&story.Unlocks['5-5'].every(id=>stored().Story[id]===true)&&!stored().Story['Mission4-5'],'save holds the full campaign and the ending records, and nothing from missions not won here');
 return{checks,mode,records:story.Records.length,lines:allLines.length};
})()
