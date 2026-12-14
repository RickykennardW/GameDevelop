(async()=>{
 const G=testGame,S=G.getSceneStack().getCurrentScene(),M=S.__mainMenu,I=G.getInputManager(),checks=[],mode=globalThis.BALANCE_MODE||'full';G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m);checks.push(m);},wait=ms=>new Promise(r=>setTimeout(r,ms));
 const step=(n=1)=>{for(let i=0;i<n;i++){G.getSceneStack().step(16.667);I.onFrameEnded();}};
 const move=(x,y)=>{I.onMouseMove(x,y);step();};const click=(b)=>{move(b.x,b.y);I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step();};
 step(35);const W=G.getGameResolutionWidth(),H=G.getGameResolutionHeight(),O=M.objects;
 ok(S.getName()==='MainMenu'&&G.getGameData().firstLayout==='MainMenu','MainMenu is configured startup scene');
 ok(!S.__starCannon&&!G.__fusionArchive&&!G.__celestialMonsterDiscoverySession,'gameplay does not run behind menu');
 ok(S.getObjects('MenuStart').length===1&&S.getObjects('MenuExit').length===1,'exactly one native button per action');
 {const L=M.ui.title.getBounds(),B=M.ui.title2.getBounds(),T=M.ui.tagline.getBounds();ok(Math.abs(M.ui.title.x-M.columnX)<.1&&L.x>=0&&L.y>=0&&B.bottom<T.y&&T.bottom<M.buttons[0].rect.y,'logo, tagline and buttons stack in the command column without overlap');}
 for(const b of M.buttons){ok(Math.abs(b.x-M.columnX)<.1&&b.rect.x>=0&&b.rect.y>=0&&b.rect.x+b.rect.w<=W&&b.rect.y+b.rect.h<=H,'button centered in the command column inside viewport: '+b.id);if(b.frame)ok(Math.abs(b.frame.getScaleX()-b.frame.getScaleY())<.00001,'button artwork keeps aspect ratio: '+b.id);/* Settings is drawn only (no native frame) */}
 ok(O.MenuBackground.getWidth()>=W-.1&&O.MenuBackground.getHeight()>=H-.1,'background covers viewport without stretching');
 const physical=G.getRenderer().getCanvas().getBoundingClientRect().width/W;
 ok(O.MenuStartLabel.getCharacterSize()*O.MenuStartLabel.getScaleX()*physical>=11.99&&O.MenuExitLabel.getCharacterSize()*O.MenuExitLabel.getScaleX()*physical>=10.99,'action labels preserve readable minimum font in small windows');
 ok(Math.abs(O.MenuBackground.getWidth()/O.MenuBackground.getHeight()-16/9)<.002,'title key art aspect ratio preserved');
 const layout=M.layoutCount;step(10);ok(M.layoutCount===layout,'unchanged viewport does not rebuild layout');
 const vw=gdjs.RuntimeGameRenderer.getWindowInnerWidth,vh=gdjs.RuntimeGameRenderer.getWindowInnerHeight;
 try{gdjs.RuntimeGameRenderer.getWindowInnerWidth=()=>0;gdjs.RuntimeGameRenderer.getWindowInnerHeight=()=>0;G.onWindowInnerSizeChanged();step(3);ok(G.getGameResolutionWidth()===W&&G.getGameResolutionHeight()===H&&M.layoutCount===layout,'zero/minimized viewport retains last valid layout');}finally{gdjs.RuntimeGameRenderer.getWindowInnerWidth=vw;gdjs.RuntimeGameRenderer.getWindowInnerHeight=vh;G.onWindowInnerSizeChanged();step();}
 if(mode==='settings-layout'){
  const P=M.settingsUI;
  if(!P.open)click(M.buttons.find(b=>b.id==='Settings'));
  for(const language of ['en','id']){
   const r=P.options.find(o=>o.lang===language).rect;click({x:r.x+r.w/2,y:r.y+r.h/2});step(12);
   ok(P.open&&G.__i18n.lang===language,'language option stays clickable: '+language);
   const text=[P.title,P.label,...P.options.map(o=>o.tx),P.note,P.close.tx];
   for(const [i,t] of text.entries()){
    const b=t.getBounds(),next=text[i+1]?.getBounds();
    ok(b.x>=0&&b.y>=0&&b.right<=W&&b.bottom<=H&&(!next||b.bottom<=next.y+1),'Settings text remains bounded and separated: '+i);
   }
  }
  return {checks,viewport:[innerWidth,innerHeight],language:G.__i18n.lang};
 }
 if(mode==='screenshot'||mode==='resize')return{checks,viewport:[innerWidth,innerHeight],logical:[W,H],title:[O.MenuTitle.getX(),O.MenuTitle.getY(),O.MenuTitle.getWidth(),O.MenuTitle.getHeight()],buttons:M.buttons.map(b=>b.rect),layoutCount:M.layoutCount,invalidSizeSimulation:true};
 for(const b of M.buttons){
  move(b.x,b.y);ok(b.scale>1&&b.scale<M.config.HoverScale,'hover interpolates smoothly from base: '+b.id);step(25);
  ok(b.scale>=1.05&&b.scale<=1.0601&&(!b.frame||b.frame.getAnimationName()==='Hover')&&G.getRenderer().getCanvas().style.cursor==='pointer','hover reaches stable1.06 and highlights: '+b.id);
  for(let i=0;i<20;i++){move(0,0);step(25);move(b.x,b.y);step(25);}move(0,0);step(35);
  ok(Math.abs(b.scale-1)<.0001&&(!b.frame||b.frame.getAnimationName()==='Normal'),'twenty hover cycles restore exact base: '+b.id);
 }
 ok(M.audio.starts<=1,'menu music is started at most once per scene');
 if(M.audio.music){await wait(60);ok(M.audio.music.playing()&&Math.abs(M.audio.music.getVolume()-M.settings.Master/100*M.settings.Music/100)<.005,'native Sacred Void Temple plays at saved mix level');}
 // Settings > Language / Bahasa (2026-12-08): opens from the menu, switches EN/ID live, persists apart from saves, Close returns.
 {const L=G.__i18n,S2=M.settingsUI,key=L.storageKey,start=O.MenuStartLabel;ok(L.lang==='en','default language is English');
  click(M.buttons.find(b=>b.id==='Settings'));step(15);ok(S2.open&&S2.root.visible&&S2.options.length===2,'Settings opens the Language / Bahasa panel');
  const opt=l=>S2.options.find(o=>o.lang===l),pick=o=>{const r=o.rect;move(r.x+r.w/2,r.y+r.h/2);I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step(3);};
  const enStart=start.getRendererObject().text;pick(opt('id'));step(3);
  ok(L.lang==='id'&&localStorage.getItem(key)==='id','choosing Bahasa Indonesia switches at once and saves the language key');
  ok(start.getRendererObject().text!==enStart&&S2.title.text!=='SETTINGS'||S2.title._text!=='SETTINGS','visible menu text re-renders in Indonesian without a restart');
  const campaignKey=G.__campaign?.config?.StorageKey;ok(!campaignKey||!(localStorage.getItem(campaignKey)||'').includes('"language"'),'language is stored apart from the campaign save');
  pick(opt('en'));step(3);ok(L.lang==='en'&&localStorage.getItem(key)==='en'&&start.getRendererObject().text===enStart,'switching back restores English text and saves en');
  const c=S2.close.rect;move(c.x+c.w/2,c.y+c.h/2);I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step(5);ok(!S2.open&&!S2.root.visible,'Close returns to the main menu');}
 const renderer=G.getRenderer(),stop=renderer.stopGame;let quits=0;renderer.stopGame=function(...args){quits++;return stop.apply(this,args);};
 try{click(M.buttons.find(b=>b.id==='Exit'));step(12);ok(quits===1&&M.exitAttempts===1,'Exit invokes actual supported GDevelop quit path once');ok(G.getSceneStack().getCurrentScene()===S&&M.exitPlatform==='browser'&&O.MenuStatus.getString().includes('cannot close'),'browser no-op quit stays on menu with honest close-tab message');}finally{renderer.stopGame=stop;}
 localStorage.setItem('starfallMenuUnrelatedCheck','preserve');
 if(mode!=='regression')localStorage.setItem('celestialVoidFusionDiscovery.v1',JSON.stringify({version:1,entries:{StarburstCannon:{discovered:true,variants:{pure_52_25:true}}}}));
 click(M.buttons.find(b=>b.id==='Start'));ok(!!M.transition&&M.sceneRequests===0,'Start enters one guarded fade transition');I.onMouseButtonPressed(0);step(5);I.onMouseButtonReleased(0);step();G.pause(false);
 for(let i=0;i<200;i++){if(G.getSceneStack().getCurrentScene()?.__levelsUI)break;await wait(25);}G.pause(true);
 const levels=G.getSceneStack().getCurrentScene();ok(levels.getName()==='Levels'&&!levels.__starCannon,'Start opens Levels without bypassing mission selection');await wait(350);
 let U=levels.__levelsUI;click({x:U.back.rect.x+U.back.rect.w/2,y:U.back.rect.y+U.back.rect.h/2});G.pause(false);for(let i=0;i<200;i++){if(G.getSceneStack().getCurrentScene()?.__mainMenu)break;await wait(25);}G.pause(true);
 const returned=G.getSceneStack().getCurrentScene();ok(returned.getName()==='MainMenu'&&Object.keys(G.__campaign.save.Completed).length===0,'Back returns to MainMenu without changing campaign progress');await wait(350);click(returned.__mainMenu.buttons[0]);G.pause(false);for(let i=0;i<200;i++){if(G.getSceneStack().getCurrentScene()?.__levelsUI)break;await wait(25);}G.pause(true);U=G.getSceneStack().getCurrentScene().__levelsUI;ok(!!U&&G.__campaign.frontier()===1,'next Start safely reopens Levels with no extra unlocks');await wait(350);
 step(2);ok(U.tutorial.visible&&G.__campaign.frontier()===1,'Chapter 1 offers the TUTORIAL (Prologue replay) without unlocking anything');click({x:U.launch.rect.x+U.launch.rect.w/2,y:U.launch.rect.y+U.launch.rect.h/2});G.pause(false);
 for(let i=0;i<200;i++){if(G.getSceneStack().getCurrentScene()?.__campaignRun)break;await wait(25);}G.pause(true);
 const next=G.getSceneStack().getCurrentScene();ok(next.getName()==='Game Scene'&&next.__campaignRun?.level.Id==='1-1','explicit Launch Mission enters configured gameplay');
 next.renderAndStep(16.667);I.onFrameEnded();await wait(30);
 ok(M.disposed&&M.fade.destroyed&&M.particles.destroyed&&M.sceneRequests===1,'menu nodes/audio/listeners released and transition requested once');
 ok(next.getObjects('Monster_Path').length===1&&next.__towerShopUI.level.width===60&&next.__towerShopUI.cards.length===3&&next.getObjects('StarCannonTower').length===0,'Labyrinth and the three Tower cards (Star Cannon, Nebula Bloom, Solar Prism) initialize once');
 ok(next.getVariables().get('Money').getAsNumber()===next.__campaignRun.level.StartingGold&&next.getVariables().get('Lives').getAsNumber()===next.__campaignRun.level.StartingLives&&next.getVariables().get('Wave').getAsNumber()===0,'gameplay uses chosen mission Gold/Lives/Wave initialization');
 ok(G.__fusionArchive.has('StarburstCannon')===(mode!=='regression')&&localStorage.getItem('starfallMenuUnrelatedCheck')==='preserve','Start preserves archive and unrelated saved progress');
 ok(next.__audio.unlocked,'trusted menu audio gesture transfers to existing gameplay mixer');
 return{checks,exit:{nativeQuitCalls:quits,actualPlatform:M.exitPlatform,desktopCloseNotTested:true},transition:{scene:next.getName(),requests:M.sceneRequests},audio:{menuStarts:M.audio.starts,clicks:M.audio.clicks,gameplayUnlocked:next.__audio.unlocked},nodes:M.particles.children?.length||0};
})()
