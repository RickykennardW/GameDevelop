// Gameplay UI screenshot rig (before/after comparisons). BALANCE_MODE:
//  hud      - fresh level, shop + HUD at rest, Star Cannon card hovered
//  audio    - audio panel open
//  place    - a tower card selected and the placement ghost over the battlefield
//  wave     - wave 1 running with towers placed
(async()=>{
 const G=testGame,S=G.getSceneStack().getCurrentScene(),V=S.getVariables(),I=G.getInputManager(),P=S.__freePlacement;G.pause(true);
 const step=(n=1)=>{for(let i=0;i<n;i++){S.renderAndStep(16.667);I.onFrameEnded();}},move=(x,y,l='')=>{I.onMouseMove(...S.getLayer(l).convertInverseCoords(x,y,0,[0,0]));step(2);},
  click=(x,y,l='')=>{move(x,y,l);I.onMouseButtonPressed(0);step(2);I.onMouseButtonReleased(0);step(2);};
 step(6);const mode=globalThis.BALANCE_MODE||'hud',ui=S.__towerShopUI,card=i=>ui.cards[i].background;
 const centre=o=>[o.getCenterXInScene(),o.getCenterYInScene(),o.getLayer()];
 if(mode==='audio'){const b=S.__audio.geometry().button;I.onMouseMove(b.x+16,b.y+16);step(2);I.onMouseButtonPressed(0);step(2);I.onMouseButtonReleased(0);step(20);}
 if(mode==='place'){click(...centre(card(0)));move(...S.getLayer('').convertCoords(ui.gameArea.right*.45,G.getGameResolutionHeight()*.5,0,[0,0]).map(Math.round),'');step(8);}
 if(mode==='wave'){const path=V.get('MonsterPathPoints').toJSObject();let n=0;
  for(let y=200;y<900&&n<2;y+=24)for(let x=200;x<1100&&n<2;x+=24){if(P.validate('StarCannonTower',x,y).valid){click(...centre(card(0)));click(x,y);n++;}}
  I.onKeyPressed(32);step();I.onKeyReleased(32);step(240);}
 if(mode==='hud'){move(...centre(card(0)));step(10);}
 return{mode,money:V.get('Money').getAsNumber(),size:[G.getGameResolutionWidth(),G.getGameResolutionHeight()]};
})()
