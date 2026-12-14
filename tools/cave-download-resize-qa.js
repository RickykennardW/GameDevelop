(async()=>{
 const G=testGame,I=G.getInputManager(),stack=G.getSceneStack();
 let S=stack.getCurrentScene();G.pause(true);
 const step=(n=1)=>{for(let i=0;i<n;i++){stack.step(16.667);I.onFrameEnded();}};
 const btn=b=>{
  const r=b.rect;
  I.onMouseMove(...S.getLayer('CampaignUI').convertInverseCoords(r.x+r.w/2,r.y+r.h/2,0,[0,0]));step();
  I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step();
 };
 if(!S.__missionStory?.junction){
  step(3);G.__campaign.save.Completed['1-1']=true;G.__i18n.set('id');
  const U=S.__levelsUI;U.chooseLevel('1-2');step(3);btn(U.launch);
  for(let i=0;i<700;i++){
   step();const q=stack.getCurrentScene();if(q?.__missionStory?.junction){S=q;break;}
   await new Promise(r=>setTimeout(r,5));
  }
  step(4);btn(S.__missionStory.skip);
 }
 step(4);
 const M=S.__missionStory,J=M.junction,shop=S.__towerShopUI.gameArea,box=J.cardRect;
 const hud=S.getObjects('HUDPanel')[0],ui=S.getLayer('UI');
 const bottom=ui.convertInverseCoords(hud.getX(),hud.getY()+hud.getHeight(),0,[0,0])[1];
 if(!J.card.visible||box.x<0||Math.abs(box.x+box.w/2-shop.right/2)>.15||box.x+box.w>=shop.sidebarX||box.y<bottom||box.y+box.h>=shop.bottom*.35||J.hud.text!=='UNDUHAN DATA — 0%')throw Error('Incorrect download card placement '+JSON.stringify({box,shop,bottom,label:J.hud.text}));
 const previous=JSON.stringify(box);
 const world=S.getLayer(''),cameraX=world.getCameraX(),before=J.card.getBounds().clone();
 world.setCameraX(cameraX+150);
 const after=J.card.getBounds().clone();world.setCameraX(cameraX);step();
 if(JSON.stringify(J.cardRect)!==previous||Math.abs(after.x-before.x)>.1||Math.abs(after.y-before.y)>.1)throw Error('Camera moved the screen-space card '+JSON.stringify({box,updated:J.cardRect,before,after}));
 const label=J.hud.getBounds();
 if(label.x<box.x||label.right>box.x+box.w||label.y<box.y||label.bottom>box.y+box.h)throw Error('Download label exceeds its allocated area');
 return{viewport:[innerWidth,innerHeight],resolution:[G.getGameResolutionWidth(),G.getGameResolutionHeight()],box,shop:shop.sidebarX,label:J.hud.text};
})()

