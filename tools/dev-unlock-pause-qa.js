// DEV unlock-all (Levels, preview only, session only) and the in-mission ESC pause menu, through native input.
(async()=>{
 const G=testGame,I=G.getInputManager(),stack=G.getSceneStack(),checks=[];let S=stack.getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m);checks.push(m);},wait=ms=>new Promise(r=>setTimeout(r,ms));
 const step=(n=1)=>{for(let i=0;i<n;i++){stack.step(16.667);I.onFrameEnded();}};
 const click=(x,y,layer)=>{I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step(2);I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step(2);};
 const button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2,'CampaignUI');
 const pauseButton=id=>{const b=S.__pauseUI.buttons.find(b=>b.id===id);ok(!!b.rect,'visible pause control '+id);click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2,'GameOverUI');};
 const key=code=>{I.onKeyPressed(code);step();I.onKeyReleased(code);step(2);};
 const enter=async name=>{const old=S;for(let i=0;i<500;i++){step();if(stack.getCurrentScene()!==old&&stack.getCurrentScene()?.getName()===name)break;await wait(3);}S=stack.getCurrentScene();step(8);ok(S!==old&&S.getName()===name,'scene change to '+name);};
 step(6);const C=G.__campaign;C.save.PrologueDone=true;C.save.Completed={};const saved=JSON.stringify(C.save);let U=S.__levelsUI;
 ok(!C.available('3-2')&&!C.chapterUnlocked(2),'fresh save: only 1-1 is open');
 ok(U.dev.visible&&U.dev.container.visible&&!!U.dev.rect,'DEV: UNLOCK ALL button is shown in the preview build');
 button(U.dev);step(3);
 ok(C.devOpen&&C.available('5-5')&&[2,3,4,5].every(n=>C.chapterUnlocked(n)&&C.chapterVisible(n)),'one click opens every level and chapter');
 ok(JSON.stringify(C.save)===saved,'the saved campaign is not changed by the cheat');
 ok(U.chooseChapter(3)&&U.chooseLevel('3-2'),'a locked level (3-2) can now be selected');step(3);
 button(U.launch);await enter('Game Scene');ok(S.__campaignRun.level.Id==='3-2','3-2 launches');
 const V=S.getVariables();step(20);
 key(27);ok(S.__pauseUI.active&&S.__pauseUI.root.visible&&S.getTimeManager().getTimeScale()===0,'ESC pauses the mission and shows the pause menu');
 pauseButton('resume');step(3);ok(!S.__pauseUI.active&&S.getTimeManager().getTimeScale()>0,'RESUME continues the mission');
 key(27);ok(S.__pauseUI.active,'ESC pauses again');key(27);ok(!S.__pauseUI.active,'ESC again resumes');
 key(27);pauseButton('chapters');ok(S.__pauseUI.confirming,'RETURN TO CHAPTERS asks to confirm');pauseButton('return');await enter('Levels');
 U=S.__levelsUI;ok(C.devOpen&&C.available('5-5')&&U.dev.container.visible,'back on the level screen; unlocks stay for the session');
 button(U.dev);step(3);ok(!C.devOpen&&!C.available('3-2')&&C.available(U.selected),'clicking again restores the saved unlocks');
 ok(JSON.stringify(C.save)===saved,'save still unchanged');
 return{checks};
})()
