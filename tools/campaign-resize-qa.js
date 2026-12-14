// The driver changes real Chrome viewports; one scene and UI owner are reused.
(async()=>{
 const G=testGame,S=G.getSceneStack().getCurrentScene(),I=G.getInputManager(),C=G.__campaign,U=S.__levelsUI,checks=[];G.pause(true);
 const step=(n=1)=>{for(let i=0;i<n;i++){G.getSceneStack().step(16.667);I.onFrameEnded();}},ok=(v,m)=>{if(!v)throw Error(m);checks.push(m);};step(4);
 let fixture=S.__campaignResize;
 if(!fixture){fixture=S.__campaignResize={root:U.root,nodeCount:U.root.children.length,bgs:[...U.bg]};C.save.Completed=Object.fromEntries(C.config.Levels.map(l=>[l.Id,true]));}
 if(globalThis.BALANCE_MODE?.startsWith('cards')){
  const L=G.__i18n,viewport=U.screen(),margin=2,correct=(test,message,context)=>ok(test,message+' / '+context);
  const bounds=o=>o.getBounds(),inside=(b,r,pad=0)=>b.x>=r.x+pad-margin&&b.right<=r.x+r.w-pad+margin&&b.y>=r.y+pad-margin&&b.bottom<=r.y+r.h-pad+margin;
  const overlap=(a,b)=>a.x<b.x+b.w&&a.x+a.w>b.x&&a.y<b.y+b.h&&a.y+a.h>b.y;
  C.save.SecretRevealed=false;step();
  ok(!U.tabs.at(-1).visible,'Chapter 5 stays hidden at startup');
  C.save.SecretRevealed=true;
  const checkCards=(language)=>{
   L.set(language);step(3);
   correct(U.title._text===(language==='id'?'KAMPANYE GALAKSI':'GALACTIC CAMPAIGN'),'Campaign heading follows live language',language);
   for(const chapter of C.config.Chapters){
    U.chooseChapter(chapter.Id);step(2);
    for(const level of C.config.Levels.filter(l=>l.Chapter===chapter.Id)){
     U.chooseLevel(level.Id);step(2);
     const key=language+' '+level.Id+' '+innerWidth+'x'+innerHeight,card=U.cardRect,map=U.thumbnailRect,launch=U.launch.rect;
     const id=bounds(U.missionId),title=bounds(U.mission),briefing=bounds(U.hint),values=U.stats.map(s=>bounds(s.value)),labels=U.stats.map(s=>bounds(s.label));
     correct(U.missionId.text===level.Id&&inside(id,card,12)&&inside(title,card,12)&&title.y>id.bottom&&title.bottom<map.y,'Title stays below the ornament and above the map',key);
     correct(inside({x:map.x,y:map.y,right:map.x+map.w,bottom:map.y+map.h},card,9)&&map.h*viewport.display>=20,'Thumbnail has a readable area',key+' '+Math.round(map.h*viewport.display)+' px tall');
     const aligned=values.every((v,i)=>v.y>=map.y+map.h&&inside(v,card,12)&&v.bottom<=labels[i].y+1&&labels[i].bottom<=U.cardLayout.dividerY&&inside(labels[i],card,10))&&new Set(U.stats.map(v=>v.value.y)).size===1;
     correct(aligned,'Stat columns align and clear the map and divider',aligned?key:key+JSON.stringify({labels,values,map,layout:U.cardLayout}));
     correct(U.stats[0].value.text===(level.Survival?'05:00':String(level.Waves.length))&&U.stats[1].value.text.replace(/\D/g,'')===String(level.StartingGold)&&U.stats[2].value.text===String(level.StartingLives),'Stats show live data',key);
     correct(U.hint.text===L.t('campaign.briefing.'+level.Id)&&U.hint.__typographyFit.result.fit&&U.hint.__typographyFit.result.lines<=3&&inside(briefing,card,12)&&briefing.y>U.cardLayout.dividerY&&briefing.bottom<=launch.y,'Story briefing fits within three lines',key);
     correct(U.launch.text._text===(language==='id'?'MULAI MISI':'LAUNCH MISSION')&&inside(bounds(U.launch.text),launch,3)&&title.height>0,'Localized launch label stays inside its button',key);
     correct(level.Boss?U.bossTag.visible&&inside(bounds(U.bossTag),map,2):!U.bossTag.visible,'Boss status stays inside the thumbnail',key);
     correct(U.nodes[0].state._text===(language==='id'?'SELESAI':'COMPLETED'),'Stage completion status follows live language',key);
     if(chapter.Id===1){
      const t=U.tutorial.rect,parts=[bounds(U.tutorial.text),bounds(U.tutorial.sub)];
      correct(t.y>bounds(U.description).bottom&&U.tutorial.visible&&U.nodes.every(n=>!overlap(n.rect,t))&&parts.every(b=>inside(b,t,2))&&parts[0].bottom<parts[1].y&&t.y+t.h<=viewport.H&&U.tutorial.sub.style.fontSize*viewport.display>=9.99,'Tutorial clears chapter description and nodes with both lines inside',key);
     }else correct(!U.tutorial.visible,'Tutorial is exclusive to Emberfall',key);
    }
   }
  };
  checkCards('en');checkCards('id');
  C.save.SecretRevealed=false;U.chooseChapter(1);U.chooseLevel('1-5');step(20);
  delete C.save.Completed['1-5'];step(2);
  ok(U.launch.enabled&&U.bossTag._text==='BOS','The unlocked but unbeaten Jack card shows BOS and stays launchable');
  C.save.Completed['1-5']=true;step(2);
  if(globalThis.BALANCE_MODE==='cards-shot'){
   C.save.Completed=Object.fromEntries(C.config.Levels.filter(l=>l.Chapter===1).map(l=>[l.Id,true]));step(4);
   for(let n=0;n<45&&!U.missionArt.visible;n++){await new Promise(r=>setTimeout(r,20));step(2);}
   ok(U.missionArt.visible&&U.missionArt.texture.valid,'Jack card loads the real map thumbnail');
  }
  ok(!U.tabs.at(-1).visible&&U.root===fixture.root&&U.root.children.length===fixture.nodeCount,'Layout reuses its objects and restores the hidden chapter fixture');
  return{checks,physical:[innerWidth,innerHeight],logical:[viewport.W,viewport.H],cardsPerLanguage:C.config.Levels.length};
 }
 if(globalThis.BALANCE_MODE==='id')G.__i18n.set('id');
 ok(!C.chapterVisible(5),'secret Chapter 5 stays hidden until unlocked');
 const {W,H,display}=U.screen();
 for(let chapter=1;chapter<=4;chapter++){
  U.chooseChapter(chapter);step(36);const b=U.bg[U.bgFront];ok(b.getAnimationName()==='Chapter'+chapter&&Math.abs(b.getWidth()/b.getHeight()-1280/720)<.001,'chapter background fits without stretch: '+chapter);
  ok(U.nodes.every((n,i)=>n.number.text===chapter+'-'+(i+1)&&n.container.x-n.style.r>=0&&n.container.x+n.style.r<=W&&n.container.y-n.style.r>=0&&n.container.y+n.style.r<H),'all five level pads remain bounded: '+chapter);
  for(const n of U.nodes){const before=[n.number.x,n.number.y,n.number.style.fontSize];I.onMouseMove(...S.getLayer('CampaignUI').convertInverseCoords(n.x,n.y,0,[0,0]));step(12);ok(before.join()=== [n.number.x,n.number.y,n.number.style.fontSize].join()&&n.number.anchor.x===.5,'hover never shifts hex label: '+n.levelId);}
  ok(U.nodes[4].boss.visible&&U.nodes[4].number.style.fontSize*display>=12.99,'boss label/number remain readable: '+chapter);
  ok(U.title.getBounds().bottom<U.tabs[0].rect.y&&U.tabs[0].rect.y+U.tabs[0].rect.h<U.chapterTitle.getBounds().y&&U.chapterTitle.getBounds().bottom<U.description.getBounds().y,'header, chapter tabs and text never overlap: '+chapter);
  ok(U.mission.getBounds().bottom<=U.details.getBounds().y&&U.launch.rect.y>=U.details.getBounds().bottom&&U.launch.rect.y+U.launch.rect.h<U.progress.getBounds().y,'mission details, launch and footer never overlap: '+chapter);
 }
 // The Chapter 1 TUTORIAL (Prologue replay) button stays on screen and clear of LAUNCH at every resize.
 U.chooseChapter(1);step(30);{const tb=U.tutorial.rect,lr=U.launch.rect;ok(U.tutorial.visible&&tb.x>=0&&tb.x+tb.w<=W&&tb.y>=0&&tb.y+tb.h<=H&&(tb.x+tb.w<=lr.x||tb.x>=lr.x+lr.w||tb.y+tb.h<=lr.y||tb.y>=lr.y+lr.h),'Chapter 1 TUTORIAL button stays inside the viewport, clear of LAUNCH');}
 step();ok(U.root===fixture.root&&U.root.children.length===fixture.nodeCount&&U.bg.every((b,i)=>b===fixture.bgs[i])&&S.getObjects('CampaignBackdrop').length===2,'all chapter switches/resize reuse UI and two backgrounds');
 const getW=gdjs.RuntimeGameRenderer.getWindowInnerWidth,getH=gdjs.RuntimeGameRenderer.getWindowInnerHeight;
 try{gdjs.RuntimeGameRenderer.getWindowInnerWidth=()=>0;gdjs.RuntimeGameRenderer.getWindowInnerHeight=()=>NaN;G.onWindowInnerSizeChanged();step(3);ok(G.getGameResolutionWidth()===W&&G.getGameResolutionHeight()===H,'invalid minimize-like viewport preserves last valid canvas');}finally{gdjs.RuntimeGameRenderer.getWindowInnerWidth=getW;gdjs.RuntimeGameRenderer.getWindowInnerHeight=getH;G.onWindowInnerSizeChanged();step();}
 return{checks,physical:[innerWidth,innerHeight],logical:[W,H],children:U.root.children.length,invalidSizeSimulation:true};
})()
