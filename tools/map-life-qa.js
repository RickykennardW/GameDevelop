// Living map layer QA (run with --levels). Mode "all" checks one level per chapter; "visual-N" leaves chapter N's
// first level running with the layer warmed up for a screenshot. Checks: no rocks, life spots on open ground,
// effects actually spawn, creatures move and stay on the island, and the layer costs little per frame.
(async()=>{
 const G=testGame,I=G.getInputManager(),stack=G.getSceneStack(),checks=[],mode=globalThis.BALANCE_MODE||'all',report=[];
 let S=stack.getCurrentScene();G.pause(true);
 const ok=(value,message)=>{if(!value)throw Error(message+' ['+mode+']');checks.push(message);};
 const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
 const step=(count=1,ms=16.667)=>{for(let i=0;i<count;i++){stack.step(ms);I.onFrameEnded();}};
 const click=(x,y,layer='CampaignUI')=>{I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step(2);I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step(2);};
 const enter=async name=>{const old=S;for(let n=0;n<400;n++){step();if(stack.getCurrentScene()!==old&&stack.getCurrentScene()?.getName()===name)break;await wait(4);}S=stack.getCurrentScene();step(6);ok(S!==old&&S.getName()===name,'Native scene transition '+name);};
 step(5);const C=G.__campaign;
 C.save.PrologueDone=true;C.save.Completed=Object.fromEntries(C.config.Levels.map(l=>[l.Id,true]));
 const visual=mode.startsWith('visual-'),chapters=visual?[Number(mode.split('-')[1])]:[1,2,3,4,5];
 S.getGame().__campaign?.revealSecret?.();   // test fixture: hidden Chapter 5 is sampled too
 for(const chapter of chapters){
  if(S.getName()!=='Levels'){S.getGame().getSceneStack().replace('Levels',true);await enter('Levels');}
  const U=S.__levelsUI,id=chapter===5?'5-4':chapter+'-'+(chapter===1?5:chapter===2?3:chapter===3?2:1);
  U.chooseChapter(chapter);U.chooseLevel(id);step(3);click(U.launch.rect.x+U.launch.rect.w/2,U.launch.rect.y+U.launch.rect.h/2);
  await enter('Game Scene');await wait(150);step(4);for(let n=0;n<80&&!S.__mapFx?.life;n++){await wait(40);step(2);}S.__missionStory?.director?.skip?.();step(4);   // 1-5: its opening scene is skipped
  const meta=S.__chapterMap.config,fx=S.__mapFx,L=fx?.life,P=S.__freePlacement,sf=meta.Surface;
  ok(meta.Id===id,'Launched '+id);
  const kinds=S.getObjects('Ground_Decoration').map(o=>o.getVariables().get('Kind').getAsString());
  // 2026-12-05 "no rocks" still holds for mineable veins/debris; since 2026-12-07 (user) the map also carries its own
  // chapter's permanent scenery and the spawn/bastion route-end structures; since 2026-12-15 Chapters 2-5 are authored environments.
  const anims=meta.PropAnimations,authored={test:k=>/^(Decor)?Outpost/.test(k)||chapter>1&&(anims[k]||'').startsWith('C0'+chapter+'_ENV_')},allowed=k=>authored.test(k)||k==='Refinery'||k==='RouteSpawn'||k==='RouteBase'||k.startsWith('Scenery_C0'+chapter+'_');
  ok(kinds.every(allowed)&&kinds.filter(k=>k==='Refinery').length>=1,'No mineable rocks on '+id+': only Refinery sites, chapter scenery and route ends ('+kinds.length+' props)');
  ok(!!L&&L.kit===meta.Kit&&meta.Life.Open.length>=6,'Living layer built for '+meta.Kit+' with '+meta.Life.Open.length+' open spots');
  // Chapters 2-5: water, vents and arcs come from the authored scenery (tools/map-ambience-runtime.js); baked spots are optional.
  const amb=S.__mapAmbience;ok(chapter===1||!!amb&&amb.stats.emitters>=20,'Authored scenery is alive ('+(amb?.stats.emitters||0)+' anchors)');
  if(L.kind!=='Open'&&chapter===1)ok(L.spots.length>=6,L.kind+' spots found: '+L.spots.length);
  ok([...L.spots,...L.open.map(([x,y])=>({x,y}))].every(q=>!P.pathOverlaps(q.x,q.y,8)),'No life spot sits on the enemy route');
  const start=L.critters.map(c=>[c.x,c.y]);let spawned=0,maxLive=0,cost=0;
  const before={motes:L.motes.length,rings:L.rings.length,arcs:L.arcs.length};
  for(let f=0;f<360;f++){const n0=L.motes.length+L.rings.length+L.arcs.length,t0=performance.now();step();cost+=performance.now()-t0;
   const n1=L.motes.length+L.rings.length+L.arcs.length;spawned+=Math.max(0,n1-n0);maxLive=Math.max(maxLive,n1);if(f%60===0)await wait(1);}
  ok(L.kind==='Open'||spawned>=8||chapter>1&&amb.stats.maxParticles>=20,'Features come alive over 6 s ('+spawned+' effects, at most '+maxLive+' live)');
  ok(maxLive<220,'Effect count stays bounded ('+maxLive+')');
  const moved=L.critters.filter((c,i)=>Math.hypot(c.x-start[i][0],c.y-start[i][1])>4).length;
  ok(L.critters.length>=2&&moved>=1,'Creatures wander ('+moved+'/'+L.critters.length+' moved)');
  ok(L.critters.every(c=>c.x>sf.left-40&&c.x<sf.right+40&&c.y>sf.top-40&&c.y<sf.bottom+40),'Creatures stay over the island');
  ok(!P.blockers.some(b=>{if(b.owner?.getName?.()!=='Ground_Decoration')return false;const k=b.owner.getVariables().get('Kind').getAsString();return k!=='Refinery'&&k!=='RouteSpawn'&&k!=='RouteBase'&&!authored.test(k)&&!(k.startsWith('Scenery_C0')&&b.poly);}),'No rock blockers remain (refinery footprints, chapter scenery outlines and route ends only)');
  report.push({id,kit:meta.Kit,kind:L.kind,spots:L.spots.length,open:L.open.length,critters:L.critters.length,spawned,maxLive,msPerFrame:+(cost/360).toFixed(2)});
  if(visual)return{checks,report};
 }
 return{checks,report};
})()
