// Side-by-side look check: one real shop purchase of each tower (Star Cannon, Nebula Bloom, Solar Prism)
// in neighbouring legal openings, then wave 1 until a Solar Prism beam is live. Screenshot is the deliverable.
(async()=>{
 const G=testGame,S=G.getSceneStack().getCurrentScene(),V=S.getVariables(),I=G.getInputManager(),P=S.__freePlacement,checks=[];G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m);checks.push(m);},step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){S.renderAndStep(ms);I.onFrameEnded();}},
  click=(x,y,l='')=>{I.onMouseMove(...S.getLayer(l).convertInverseCoords(x,y,0,[0,0]));step(2);I.onMouseButtonPressed(0);step(2);I.onMouseButtonReleased(0);step(2);};
 step(4);const path=V.get('MonsterPathPoints').toJSObject();
 const seg=(px,py)=>{let m=1e9;for(let i=1;i<path.length;i++){const a=path[i-1],b=path[i],dx=b.X-a.X,dy=b.Y-a.Y,l=dx*dx+dy*dy||1,t=Math.max(0,Math.min(1,((px-a.X)*dx+(py-a.Y)*dy)/l));m=Math.min(m,Math.hypot(a.X+dx*t-px,a.Y+dy*t-py));}return m;};
 const built={};
 for(const type of ['StarCannonTower','NebulaBloomTower','SolarPrismTower']){
  let spot=null;for(let y=180;y<1000&&!spot;y+=16)for(let x=200;x<1500&&!spot;x+=16){const d=seg(x,y);if(d<70||d>190)continue;if(Object.values(built).some(s=>Math.hypot(s[0]-x,s[1]-y)<200))continue;if(P.validate(type,x,y,{ignoreGold:true}).valid)spot=[x,y];}
  ok(spot,'opening for '+type);const card=S.__towerShopUI.cards.find(c=>c.item.Type===type).background;click(card.getCenterXInScene(),card.getCenterYInScene(),card.getLayer());click(...spot);built[type]=spot;
 }
 ok(S.getObjects('SolarPrismTower').length===1&&S.getObjects('StarCannonTower').length===1&&S.getObjects('NebulaBloomTower').length===1,'one of each tower bought');
 if((globalThis.BALANCE_MODE||'')==='upgraded'){V.get('Money').setNumber(60000);const t=S.getObjects('SolarPrismTower')[0];for(let i=0;i<5;i++)S.__solarPrism.upgrade(t,1);for(let i=0;i<2;i++)S.__solarPrism.upgrade(t,2);}
 I.onKeyPressed(32);step();I.onKeyReleased(32);step(2);
 let f=0;for(;f<60*60;f++){step();const s=S.getObjects('SolarPrismTower')[0].__sp;if(s?.phase==='Firing'&&s.held>.6)break;}
 return{checks,built,frames:f,phase:S.getObjects('SolarPrismTower')[0].__sp?.phase};
})()
