// Visual check: real shop purchase of Solar Prisms beside the route, then the original wave 1 moving through.
// BALANCE_MODE picks the build: base (0-0 / 0-0), focus (5-2 beside 2-5). Returns beam tracking samples.
(async()=>{
 const G=testGame,S=G.getSceneStack().getCurrentScene(),V=S.getVariables(),I=G.getInputManager(),sp=S.__solarPrism,P=S.__freePlacement,checks=[];G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m);checks.push(m);},step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){S.renderAndStep(ms);I.onFrameEnded();}},
  click=(x,y,l='')=>{I.onMouseMove(...S.getLayer(l).convertInverseCoords(x,y,0,[0,0]));step(2);I.onMouseButtonPressed(0);step(2);I.onMouseButtonReleased(0);step(2);};
 step(4);const card=S.__towerShopUI.cards.find(c=>c.item.Type==='SolarPrismTower');ok(card&&card.item.Cost===450,'Solar Prism shop card costs 450');
 const path=V.get('MonsterPathPoints').toJSObject(),spots=[];
 // Legal openings 80-170px from the route (grid scan), at least 300px apart.
 const seg=(px,py)=>{let m=1e9;for(let i=1;i<path.length;i++){const a=path[i-1],b=path[i],dx=b.X-a.X,dy=b.Y-a.Y,l=dx*dx+dy*dy||1,t=Math.max(0,Math.min(1,((px-a.X)*dx+(py-a.Y)*dy)/l));m=Math.min(m,Math.hypot(a.X+dx*t-px,a.Y+dy*t-py));}return m;};
 const why={};for(let y=100;y<1100&&spots.length<2;y+=20)for(let x=100;x<1900&&spots.length<2;x+=20){const d=seg(x,y);if(d<80||d>170||!spots.every(s=>Math.hypot(s[0]-x,s[1]-y)>300))continue;const v=P.validate('SolarPrismTower',x,y,{ignoreGold:true});if(v.valid)spots.push([x,y]);else why[v.reason]=(why[v.reason]||0)+1;}
 if(spots.length<2)throw Error('openings '+JSON.stringify({why,path:path.length,spots}));
 ok(spots.length===2,'found two legal openings beside the route');
 for(const [x,y]of spots){click(card.background.getCenterXInScene(),card.background.getCenterYInScene(),card.background.getLayer());click(x,y);}
 const towers=S.getObjects('SolarPrismTower');ok(towers.length===2,'two real Solar Prism purchases');
 if((globalThis.BALANCE_MODE||'base')==='focus'){
  const up=(t,p,n)=>{for(let i=0;i<n;i++)ok(sp.upgrade(t,p),'upgrade path '+p);};V.get('Money').setNumber(60000);up(towers[0],1,5);up(towers[0],2,2);up(towers[1],1,2);up(towers[1],2,5);
 }
 I.onKeyPressed(32);step();I.onKeyReleased(32);step(2);ok(V.get('Wave').getAsNumber()===1,'native wave 1 starts');
 const samples=[];let firstFire=-1;
 for(let f=0;f<60*40&&V.get('LastRewardedWave').getAsNumber()<1;f++){step();
  for(const t of towers){const s=t.__sp;if(s?.phase==='Firing'&&s.target&&s.beam){if(firstFire<0)firstFire=f;
   const err=Math.hypot(s.beam.tx-s.target.getCenterXInScene(),s.beam.ty-s.target.getCenterYInScene());samples.push({f,err,facing:s.facing});}}
  if(firstFire>=0&&f===firstFire+50)break;}
 ok(firstFire>=0,'a beam fired on a moving wave enemy');ok(samples.every(s=>s.err<.01),'beam end sits on the moving target every frame');
 let maxTurn=0;for(let i=1;i<samples.length;i++)maxTurn=Math.max(maxTurn,Math.abs((samples[i].facing-samples[i-1].facing+540)%360-180));
 const r=sp.rigs.get(towers[0].getUniqueId());
 return{checks,firstFireFrame:firstFire,beamSamples:samples.length,maxHeadTurnPerFrameDeg:maxTurn,beamVisible:!!r&&(r.core.visible||r.over.visible),splitVisible:r?r.splits.filter(g=>g.beam.visible).length:0,metrics:sp.metrics,towers:towers.map(t=>[t.getVariables().get('VisualKey').getAsString(),t.__sp?.phase])};
})()
