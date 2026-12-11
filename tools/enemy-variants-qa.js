// Chapters 2-5 use their own creatures since 2026-12-11 (tools/creatures-qa.js), so this covers Chapter 1's material look.
// Chapter enemy variants in real gameplay: for each chapter, launch its first level, spawn every enemy type through
// the native wave spawner and check: chapter animations / atlases are used, Nova Wisp keeps its original asset,
// hitboxes, size, speed and HP are unchanged, enemies stay on the route, chapter particles / hit sparks / death
// bursts appear, and no other chapter's asset is shown.
//   python -B tools/balance-browser.py tools/enemy-variants-qa.js validation/enemy-variants-qa.json --levels
//   ... --mode=shot-c3       screenshot of chapter 3's enemies on the road
(async()=>{
 const G=testGame,I=G.getInputManager(),checks=[],info={},wait=ms=>new Promise(r=>setTimeout(r,ms)),mode=globalThis.BALANCE_MODE||'full';let S=G.getSceneStack().getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' | '+JSON.stringify(info).slice(-1500));checks.push(m);},step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){G.getSceneStack().step(ms);I.onFrameEnded();}};
 const click=(x,y,layer='CampaignUI')=>{I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step();I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step();};
 const button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 const enter=async name=>{const old=S;for(let i=0;i<400;i++){step();const c=G.getSceneStack().getCurrentScene();if(c&&c!==old&&c.getName()===name)break;await wait(5);}S=G.getSceneStack().getCurrentScene();step(4);ok(S!==old&&S.getName()===name,'native transition reaches '+name);};
 step(4);const C=G.__campaign;C.save.PrologueDone=true;C.devOpen=true;C.save.Completed=Object.fromEntries(C.config.Levels.map(l=>[l.Id,true]));
 const types=['Basic','VoidHound','VoidSentinel','VoidGuard','VoidBrute','VoidGolem'],only=mode.startsWith('shot-c')?[Number(mode.slice(6))]:[1];
 const url=t=>t?.baseTexture?.resource?.url||t?.baseTexture?.cacheId||'';
 // the exporter flattens file names, so textures are identified by their GDevelop resource name instead of URL
 const IM=G.getImageManager(),resNames=G._data.resources.resources.map(r=>r.name).filter(n=>/enemies\/|void_hound|nova_wisp/.test(n));
 const resOf=t=>{const b=t?.baseTexture;if(!b)return '';for(const n of resNames){const x=IM._loadedTextures.getFromName(n);if(x&&x.baseTexture===b)return n;}return '';};
 const all=(o,out=[])=>{if(o?.texture)out.push(resOf(o.texture));for(const c of o?.children||[])all(c,out);return out;};
 for(const chapter of only){
  const level=C.config.Levels.find(l=>l.Chapter===chapter&&l.Number===1),U=S.__levelsUI;U.chooseChapter(chapter);U.chooseLevel(level.Id);step(3);button(U.launch);await enter('Game Scene');await wait(300);step(10);
  const R=S.__campaignRun,V=S.getVariables(),E=S.__enemyVariant,key='c'+chapter;
  ok(E&&E.key()===key,'chapter '+chapter+' ('+level.Id+') selects variant set '+key);
  // native spawner, every enemy type once
  R.pendingWave=true;step(2);const W=S.__waveManager;W.queue=types.slice();W.index=0;W.elapsed=0;V.get('EnemiesToSpawn').setNumber(types.length);V.get('SpawnInterval').setNumber(.35);
  for(let n=0;n<60*3;n++){step();if(n%30===0)await wait(60);}
  await wait(500);step(3);
  const enemies=S.getObjects('Enemy'),byType=Object.fromEntries(types.map(t=>[t,enemies.find(e=>e.getVariables().get('EnemyType').getAsString()===t)]));
  ok(types.every(t=>byType[t]),'all six enemy types spawned natively in '+level.Id);
  const nova=byType.Basic,novaTex=all(nova.getRendererObject()).filter(Boolean);info.nova=novaTex.slice(0,4);
  ok(nova.getAnimationName().startsWith('Nova')&&!/_c\d$/.test(nova.getAnimationName())&&novaTex.some(t=>/nova/i.test(t))&&!novaTex.some(t=>/variants/.test(t)),'Nova Wisp keeps its original animation and texture ('+nova.getAnimationName()+')');
  for(const t of ['VoidSentinel','VoidGuard','VoidBrute']){const e=byType[t],n=e.getAnimationName(),tex=resOf(e.getRendererObject().texture);info[t+key]=tex;
   ok(n.endsWith('_'+key)&&tex.includes('/variants/'+key+'/'),t+' wears its '+key+' animation ('+n+')');
   const stats=V.get('EnemyTypes').getChild(t).toJSObject(),spec=R.level.Waves[V.get('Wave').getAsNumber()-1];
   ok(e.getWidth()===48&&e.getHeight()===48&&e.getBehavior('Health').MaxHealth()===Math.ceil(stats.HP*spec.HealthScale)&&Math.abs(e.getVariables().get('MoveSpeed').getAsNumber()-stats.Speed*spec.SpeedScale)<1e-6,t+' size, campaign HP and speed unchanged by the variant');
   const anims=S._objects.get('Enemy').animations,A=nm=>anims.find(x=>x.name===nm),masks=nm=>JSON.stringify(A(nm).directions.map(d=>d.sprites.map(f=>[f.customCollisionMask,f.originPoint,f.centerPoint,d.timeBetweenFrames,d.looping])));
   ok(A(n)&&masks(n)===masks(n.slice(0,-3)),t+' variant animation has the original hitboxes, origins and timing');}
  for(const [t,owner] of [['VoidHound',S.__voidHound],['VoidGolem',S.__voidGolem]]){const e=byType[t],rig=(owner.rig?owner.rig(e):null),tex=resOf(rig?.body?.texture);info[t+key]=tex;
   ok(tex.includes('/variants/'+key+'/'),t+' draws its '+key+' atlas');}
  const otherChapter=enemies.flatMap(e=>all(e.getRendererObject())).concat(['VoidHound','VoidGolem'].map(t=>resOf((t==='VoidHound'?S.__voidHound:S.__voidGolem).rig(byType[t]).body.texture))).some(n=>/\/variants\/c\d\//.test(n)&&!n.includes('/variants/'+key+'/'));
  ok(!otherChapter,'no other chapter\'s variant appears in '+level.Id);
  // movement on the route
  const pts=V.get('MonsterPathPoints').toJSObject(),dist=(x,y)=>{let d=1e9;for(let i=1;i<pts.length;i++){const a=pts[i-1],b=pts[i],dx=b.X-a.X,dy=b.Y-a.Y,L=dx*dx+dy*dy||1,q=Math.max(0,Math.min(1,((x-a.X)*dx+(y-a.Y)*dy)/L));d=Math.min(d,Math.hypot(x-a.X-q*dx,y-a.Y-q*dy));}return d;};
  let maxOff=0;for(let n=0;n<60*4;n++){step();for(const e of S.getObjects('Enemy'))maxOff=Math.max(maxOff,dist(e.getCenterXInScene(),e.getCenterYInScene()));}
  info['off'+key]=+maxOff.toFixed(1);ok(maxOff<34,'variant enemies stay on the road (max '+maxOff.toFixed(1)+' px from its line)');
  const P=E.parts.length,stats0={...E.stats};ok(P>0&&E.parts.some(p=>p.kind===E.chapter().Particles.Kind||p.kind==='mist'),'chapter particles ('+E.chapter().Particles.Kind+') drift off the variant enemies');
  if(mode.startsWith('shot-c')){const cam=S.getLayer('');const g=byType.VoidGuard;cam.setCameraX(g.getCenterXInScene());cam.setCameraY(g.getCenterYInScene());step(2);return{checks,mode,info};}
  // hit and death effects
  const target=byType.VoidGuard;S.__starCannon.deal(null,target,30);step(3);ok(E.stats.sparks>stats0.sparks,'a hit throws chapter-coloured sparks');
  const hitColor=target.getColor();ok(hitColor===E.chapter().Hit,'hit flash uses the chapter tint ('+hitColor+')');
  for(const e of S.getObjects('Enemy'))S.__starCannon.deal(null,e,1e9);for(let n=0;n<60;n++)step();
  ok(E.stats.bursts>=stats0.bursts+5,'variant enemies die in a chapter death burst ('+(E.stats.bursts-stats0.bursts)+')');
  info['chapter'+chapter]={particles:E.stats.particles,bursts:E.stats.bursts,sparks:E.stats.sparks,suffix:E.stats.suffix,atlas:E.stats.atlas};
  // back to the level select
  V.get('Lives').setNumber(0);for(let n=0;n<200&&!S.__campaignRun.result?.visible;n++)step();
  G.getSceneStack().replace('Levels');await enter('Levels');
 }
 return{checks,mode,info};
})()
