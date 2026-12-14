// SPAWN GATE on every campaign map (native Levels launch): the entrance stands fully on the island, monsters start hidden under the
// vault and walk out of it, stair below and vault above them, and the road beside it stays buildable. One screenshot per map.
//   python -B tools/balance-browser.py tools/spawn-gate-qa.js validation/spawn-gate-qa.json --levels
(async()=>{
 const G=testGame,I=G.getInputManager(),checks=[],info={},shots={},wait=ms=>new Promise(r=>setTimeout(r,ms));let S=G.getSceneStack().getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' | '+JSON.stringify(info).slice(-700));checks.push(m);},step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){G.getSceneStack().step(ms);I.onFrameEnded();}};
 const enter=async name=>{const old=S;for(let i=0;i<400;i++){step();const c=G.getSceneStack().getCurrentScene();if(c&&c!==old&&c.getName()===name)break;await wait(5);}S=G.getSceneStack().getCurrentScene();step(4);if(S===old||S.getName()!==name)throw Error('no transition to '+name);};
 const click=(x,y)=>{I.onMouseMove(...S.getLayer('CampaignUI').convertInverseCoords(x,y,0,[0,0]));step();I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step();},button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 step(4);const C=G.__campaign;C.save.PrologueDone=true;C.revealSecret?.();C.introShown=new Set(C.config.Levels.map(l=>l.Id));
 for(const level of C.config.Levels){
  C.save.Completed=Object.fromEntries(C.config.Levels.filter(l=>l.Index<level.Index).map(l=>[l.Id,true]));C.persist();const U=S.__levelsUI;U.chooseChapter(level.Chapter);U.chooseLevel(level.Id);step(3);button(U.launch);await enter('Game Scene');await wait(350);step(8);
  const id=level.Id,ms=S.__missionStory;ms?.director?.skip?.();for(let n=0;n<900&&ms?.modal?.();n++){if(ms.skip?.visible)button(ms.skip);else if(ms.d?.root.visible)button(ms.d.skip);else step();}step(6);
  const R=S.__campaignRun,V=S.getVariables(),surface=S.__chapterMap.config.Surface,gate=S.getObjects('Ground_Decoration').find(o=>o.getVariables().get('Kind').getAsString()==='RouteSpawn'),g=S.__spawnGate,src=gate.getRendererObject(),own=/_ENV_SPAWN_/.test(S.__chapterMap.config.PropAnimations.RouteSpawn);
  // solid outline of the model in world pixels
  const hull=S.__chapterMap.config.Shapes.RouteSpawn,xs=hull.map(p=>src.position.x+(p[0]-.5)*src.texture.width*src.scale.x),ys=hull.map(p=>src.position.y+(p[1]-.5)*src.texture.height*src.scale.y),box=[Math.min(...xs),Math.min(...ys),Math.max(...xs),Math.max(...ys)].map(Math.round);
  info[id]={box,own};const P=V.get('MonsterPathPoints').toJSObject(),start=P[0];
  R.pendingWave=true;step(2);let mobs=[];for(let n=0;n<400&&!mobs.length;n++){step(1,33);mobs=S.getObjects('Enemy');}ok(mobs.length>0,id+': the wave starts');
  const cam=S.getLayer(''),shot=n=>{const z=cam.getCameraZoom(),x=cam.getCameraX(),y=cam.getCameraY();cam.setCameraZoom(1.6);cam.setCameraX(start.X+230);cam.setCameraY(start.Y+20);G.getRenderer().getPIXIRenderer().render(S.getRenderer().getPIXIContainer());const c=G.getRenderer().getCanvas(),o=document.createElement('canvas');o.width=800;o.height=Math.round(800*c.height/c.width);o.getContext('2d').drawImage(c,0,0,o.width,o.height);shots[n]=o.toDataURL('image/jpeg',.82);cam.setCameraZoom(z);cam.setCameraX(x);cam.setCameraY(y);};
  if(own){
   ok(box[0]>=surface.left+4&&box[1]>=surface.top-26&&box[3]<=surface.bottom,id+': the entrance stands on the island '+box.join(','));
   let end=0;while(end<P.length&&P[end].X<=box[2]-6)end++;ok(P.slice(0,end).every(p=>Math.abs(p.Y-start.Y)<1),id+': the road runs straight out of the stair');
   const m=mobs[0];ok(g.active&&g.sprite.visible&&g.sprite.zIndex>m.getZOrder()&&gate.getZOrder()<m.getZOrder(),id+': stair below, vault above the monsters');
   ok(m.getCenterXInScene()<g.sprite.position.x+g.sprite.width-8,id+': the first monster starts under the vault');
  }
  for(let n=0;n<26;n++)step(1,50);shot(id);
  R.leave('Levels');await enter('Levels');
 }
 info.shots=shots;return{checks,info};
})()
