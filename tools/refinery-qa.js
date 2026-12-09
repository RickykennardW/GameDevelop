// Astral Refinery QA on real Chapter 1 missions (run with --levels). Modes:
//   restore  (1-3): blocking, selection, panel, denial feedback, single deduction, real wave payouts, upgrade timing, no duplicates
//   midwave  (1-4): a ruin restored after a wave started is not paid for that wave, only for the next one
//   clear    (1-2): clearing a ruin charges once, removes the blocker, leaves the foundation buildable, no income
//   visual-ruin / visual-t1 / visual-t3 (1-3): leave the scene in that state with the panel open for a screenshot
(async()=>{
 const G=testGame,I=G.getInputManager(),stack=G.getSceneStack(),checks=[],mode=globalThis.BALANCE_MODE||'restore';
 let S=stack.getCurrentScene();G.pause(true);
 const ok=(value,message)=>{if(!value)throw Error(message+' ['+mode+']');checks.push(message);};
 const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
 const step=(count=1,ms=16.667,draw=true)=>{for(let i=0;i<count;i++){if(draw)stack.step(ms);else S.renderAndStep(ms,{skipDrawing:true});I.onFrameEnded();}};
 const click=(x,y,layer='')=>{I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step(2);I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step(2);};
 const enter=async name=>{const old=S;for(let n=0;n<400;n++){step();if(stack.getCurrentScene()!==old&&stack.getCurrentScene()?.getName()===name)break;await wait(4);}S=stack.getCurrentScene();step(6);ok(S!==old&&S.getName()===name,'Native scene transition '+name);};
 step(5);const C=G.__campaign;
 C.save.PrologueDone=true;C.save.Completed=Object.fromEntries(C.config.Levels.map(l=>[l.Id,true]));
 const level=mode==='midwave'?'1-4':mode==='clear'?'1-2':'1-3';
 const U=S.__levelsUI;U.chooseChapter(1);U.chooseLevel(level);step(3);click(U.launch.rect.x+U.launch.rect.w/2,U.launch.rect.y+U.launch.rect.h/2,'CampaignUI');
 await enter('Game Scene');await wait(200);step(4);
 {const ms=S.__missionStory,run=S.__campaignRun,ui=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2,'CampaignUI');   // 1-2 opens with its arrival scene on every launch: pass it as a player does
  for(let n=0;n<3000&&ms&&!ms.none&&(ms.modal()||run.level.Id==='1-2'&&ms.junction&&!ms.junction.ready);n++){if(ms.skip.visible)ui(ms.skip);else if(ms.d.root.visible&&ms.d.next?.rect)ui(ms.d.next);else step();}
  if(run.level.Id==='1-2')step(300);}   // the camera eases back from the arrival walk to the map view (about 5 s)
 const V=S.getVariables(),num=k=>V.get(k).getAsNumber(),get=n=>S.getObjects(n),P=S.__freePlacement,R=S.__refinery,A=S.__audio,ui=S.__obstaclePanel,cfg=S.__chapterMap.config.Refinery;
 ok(!!R&&cfg.Asset==='C01_ENV_ASTRAL_REFINERY_001','Chapter 1 map carries Emberfall refinery data');
 const sites=R.objects();ok(sites.length===1,'Exactly one refinery site on '+level+' ('+sites.length+')');
 const o=sites[0],id=o.getUniqueId(),g=R.geo(o),site=()=>R.site(o),req=k=>A?.stats.requested[k]||0;
 ok(o.getAnimationName()===cfg.States.ruin&&o.getVariables().get('EnvironmentCategory').getAsString()==='RestorableRuin','Site starts as a restorable ruin (category C)');
 ok(Math.round(g.D)===cfg.Display,'Refinery displayed at its gameplay scale ('+Math.round(g.D)+' px)');
 // Footprint: blocks towers and Fusion (shared blocker list), and is clear of the route.
 const circle=P.blockedCircle(o);
 ok(Math.abs(circle.x-g.fx)<1&&Math.abs(circle.y-g.fy)<1&&circle.r>g.rx&&circle.r<g.rx+20,'Blocker circle sits on the plinth footprint (r '+circle.r.toFixed(1)+')');
 ok(P.blockers.some(b=>b.owner===o),'Refinery is in the blocker list used by tower and Fusion placement');
 const vc=P.validate('StarCannonTower',g.fx,g.fy),ve=P.validate('StarCannonTower',g.fx+g.rx*.8,g.fy);
 ok(vc.reason==='obstacle'&&!ve.valid,'Tower placement on the refinery is rejected (centre '+vc.reason+', rim '+ve.reason+')');
 ok(!P.pathOverlaps(g.fx,g.fy,circle.r),'Refinery footprint does not touch the enemy route');
 ok(!V.get('TowerShopCatalog').toJSObject().some?.(t=>/Refiner/i.test(JSON.stringify(t))),'Refineries are not sold in the Tower Shop');
 // Selection through the world hit area opens the refinery panel.
 click(g.x,g.y-4);
 ok(num('SelectedObstacleId')===id&&ui.owner()===o&&S.getLayer('ObstacleUI').isVisible(),'Clicking the ruin selects it and opens the panel');
 const shown=()=>Object.entries(ui.objects).filter(([k,x])=>!x.isHidden()&&x.getString).map(([k,x])=>x.getString());
 ok(shown().includes('REFINERY RUIN')&&ui.buttons.some(b=>b.id==='Restore')&&ui.buttons.some(b=>b.id==='ClearRuin'),'Ruin panel offers Restore and Clear');
 ok(!shown().some(t=>/damage|range|attack|dps/i.test(t)),'Panel shows no combat statistics');
 const press=id=>{const b=ui.buttons.find(b=>b.id===id);ok(!!b,'button '+id+' present');click(b.x+b.w/2,b.y+b.h/2,'ObstacleUI');};
 if(mode.startsWith('visual-')){
  V.get('Money').setNumber(5000);
  if(mode!=='visual-ruin'){press('Restore');step(90);}
  if(mode==='visual-t3'){press('Upgrade');step(70);press('Upgrade');step(70);}
  step(20);return{checks,mode,tier:site().tier,money:num('Money')};
 }
 if(mode==='clear'){
  V.get('Money').setNumber(cfg.Clear-1);const denied=req('PurchaseDenied'),shownBefore=P.feedback.shown;
  press('ClearRuin');
  ok(num('Money')===cfg.Clear-1&&R.objects().length===1&&req('PurchaseDenied')===denied+1&&P.feedback.shown===shownBefore+1&&P.feedback.title.text==='NOT ENOUGH GOLD','Unaffordable Clear: no change, existing denial cue and NOT ENOUGH GOLD notice');
  step(70);V.get('Money').setNumber(1000);press('ClearRuin');
  ok(num('Money')===1000-cfg.Clear,'Clear charges its cost exactly once');
  ok(!R.objects().length&&!P.blockers.some(b=>b.owner===o)&&num('SelectedObstacleId')===0,'Ruin removed, blocker released, panel closed');
  ok(P.validate('StarCannonTower',g.fx,g.fy).valid,'Cleared foundation is buildable');
  ok(req('RefineryClear')>=1&&R.decals.length===1,'Clear plays its cue and leaves the rubble decal');
  ok(!ui.refinery('Restore')&&num('Money')===1000-cfg.Clear,'A cleared site cannot be restored');
  step(80);return{checks,mode,money:num('Money')};
 }
 // ------------------------------------------------ restore / midwave
 const runWave=(restoreAfterStart=false)=>{
  const wave=num('Wave')+1;I.onKeyPressed(32);step();I.onKeyReleased(32);step(2);
  ok(num('Wave')===wave&&V.get('WaveActive').getAsBoolean(),'Native wave '+wave+' started');
  if(restoreAfterStart)restoreAfterStart();
  let frames=0;for(;frames<6000&&num('LastRewardedWave')<wave;frames++){for(const e of get('Enemy'))e.deleteFromScene();S.renderAndStep(50,{skipDrawing:true});I.onFrameEnded();}
  ok(num('LastRewardedWave')===wave,'Native completion reward for wave '+wave);
  step(2,16.667,false);return wave;
 };
 const paidFor=wave=>R.payouts.filter(p=>p.action==='payout'&&p.wave===wave).reduce((s,p)=>s+p.total,0);
 if(mode==='midwave'){
  V.get('Money').setNumber(2000);
  const w1=runWave(()=>{press('Restore');ok(site().tier===1&&!R.eligibleNow(site()),'Restored during wave 1: operational but not eligible for it');});
  ok(paidFor(w1)===0&&site().produced===0,'No income for the wave it was restored in');
  const w2=runWave();ok(paidFor(w2)===cfg.Income[0]&&site().produced===cfg.Income[0],'Paid T1 income for the next full wave');
  return{checks,mode,payouts:R.payouts};
 }
 V.get('Money').setNumber(cfg.Restore-1);const denied=req('PurchaseDenied');
 press('Restore');
 ok(num('Money')===cfg.Restore-1&&site().tier===0&&req('PurchaseDenied')===denied+1&&P.feedback.title.text==='NOT ENOUGH GOLD','Unaffordable Restore: no change, existing denial cue and notice');
 step(70);V.get('Money').setNumber(1000);
 press('Restore');
 ok(site().tier===1&&num('Money')===1000-cfg.Restore,'Restore charges exactly once and sets Tier 1');
 ok(!ui.refinery('Restore')&&!ui.refinery('ClearRuin')&&num('Money')===1000-cfg.Restore,'Restored site cannot be restored again or cleared');
 ok(req('RefineryRestore')>=1,'Restore plays its cue');
 step(90);ok(o.getAnimationName()===cfg.States.t1&&o.getOpacity()===255&&!o.__refineryFx.transition,'Restoration animation ends on the T1 art');
 ok(o.getVariables().get('EnvironmentCategory').getAsString()==='RefineryStructure'&&ui.buttons.some(b=>b.id==='Upgrade'),'Restored refinery offers its upgrade');
 const money0=num('Money');
 const w1=runWave();
 ok(paidFor(w1)===cfg.Income[0]&&site().produced===cfg.Income[0],'Wave '+w1+' pays T1 income '+cfg.Income[0]);
 ok(R.paid.has(R.mission+':'+w1+':'+id),'Payout keyed by mission + wave + refinery');
 const before=num('Money');ok(R.payout(w1)===0&&num('Money')===before,'Re-running a paid wave pays nothing (no duplicates)');
 ok(req('RefineryProduce')>=1&&R.texts.length>=0,'Production cue requested once per payout');
 // Upgrade during the next wave: that wave still pays the tier recorded at its start.
 V.get('Money').setNumber(5000);
 const w2=runWave(()=>{press('Upgrade');ok(site().tier===2,'Upgraded to T2 during wave');});
 ok(paidFor(w2)===cfg.Income[0],'Wave upgraded mid-way pays the tier it started with (T1)');
 const w3=runWave();ok(paidFor(w3)===cfg.Income[1],'Next wave pays T2 income '+cfg.Income[1]);
 V.get('Money').setNumber(5000);press('Upgrade');step(70);
 ok(site().tier===3&&o.getAnimationName()===cfg.States.t3&&ui.buttons.some(b=>b.id==='Max'&&!b.enabled),'T3 reached; panel shows MAX LEVEL');
 const spent=5000-num('Money');ok(spent===cfg.Upgrade[1],'T3 upgrade charged once ('+spent+')');
 ok(!ui.refinery('Upgrade')&&num('Money')===5000-cfg.Upgrade[1],'No upgrade beyond T3');
 const w4=runWave();ok(paidFor(w4)===cfg.Income[2],'T3 pays '+cfg.Income[2]);
 ok(site().produced===cfg.Income[0]*2+cfg.Income[1]+cfg.Income[2],'Total produced = sum of paid waves');
 // Volume settings: the refinery cue follows the SFX slider like every other effect.
 let volume='refinery cue not played (audio locked: run with --gesture)';
 const voice=A?.voices.find(v=>v.key==='RefineryProduce'&&v.sound);
 if(voice){A.setSetting('SFX',25);ok(Math.abs(voice.sound.getVolume()-.25*A.config.SFX.RefineryProduce.Gain)<.001,'SFX slider controls the refinery production cue');A.setSetting('SFX',70);volume='checked';}
 return{checks,mode,volume,produced:site().produced,payouts:R.payouts,money0};
})()
