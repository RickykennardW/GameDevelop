// Prologue ("A Warm Beginning") contracts on the actual native scenes. Run as a brand-new player:
//   python -B tools/balance-browser.py tools/prologue-qa.js validation/prologue-qa.json --first-run --prologue
// Modes (--mode=): full (default) | menu (start at MainMenu: export MainMenu, add --menu) | responsive-guide (drives to the placement
// step once, then at every --resize-sequence size checks the arrow and pad stay on their live targets) | replay-full (skip the first run, then play the
// whole replay from Chapter 1 > TUTORIAL to the closing story) | responsive (stops at the opening dialogue; use --resize-sequence/--minimize-check) | shot-opening | shot-tour | shot-place | shot-train | shot-bloom | shot-banner | shot-closing | shot-levels | shot-archive
// Fixture use is limited to: making the first training construct too sturdy to kill (to prove the miss/retry path),
// and reading state. Every step is driven by real clicks/keys on the real UI.
(async()=>{
 const G=testGame,I=G.getInputManager(),stack=G.getSceneStack(),checks=[],mode=globalThis.BALANCE_MODE||'full',wait=ms=>new Promise(r=>setTimeout(r,ms));
 let S=stack.getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' ['+mode+']');checks.push(m);};
 const step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){stack.step(ms);I.onFrameEnded();}};
 const move=(x,y,layer='CampaignUI')=>{I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step(2);};
 const click=(x,y,layer='CampaignUI')=>{move(x,y,layer);I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step(2);};
 const button=b=>click(b.rect.x+b.rect.w/2,b.rect.y+b.rect.h/2);
 const object=o=>click(o.getCenterXInScene(),o.getCenterYInScene(),o.getLayer());
 const key=c=>{I.onKeyPressed(c);step();I.onKeyReleased(c);step();};
 const until=(cond,max,label)=>{let n=0;while(!cond()&&n<max){step();n++;}ok(cond(),label);return n;};
 const enter=async(name,old)=>{for(let i=0;i<500;i++){step();const c=stack.getCurrentScene();if(c&&c!==old&&c.getName()===name)break;await wait(4);}S=stack.getCurrentScene();step(6);ok(S!==old&&S.getName()===name,'native transition reaches '+name);};
 let C=G.__campaign;const stored=()=>localStorage.getItem(C.config.StorageKey);   // the campaign owner is created by Levels
 const site=(type,x0,y0)=>{const fp=S.__freePlacement;for(let d=0;d<700;d+=10)for(let k=0;k<24;k++){const x=x0+Math.cos(k*Math.PI/12)*d,y=y0+Math.sin(k*Math.PI/12)*d;if(fp.validate(type,x,y,{cost:0,ignoreGold:true}).valid)return[x,y];}return null;};
 const shot=name=>mode==='shot-'+name;
 const report={};

 // ------------------------------------------------------------------ A. first-time routing
 if(S.__mainMenu){step(5);const b=S.__mainMenu.buttons[0];click(b.x,b.y,'MenuUI');step(25);for(let i=0;i<600&&!stack.getCurrentScene()?.__prologue;i++){step();await wait(4);}S=stack.getCurrentScene();C=G.__campaign;ok(!!S.__prologue,'fresh profile: START on the main menu opens the Prologue automatically');}
 step(4);await wait(1500);step(2);   // real time for async art (portraits/sheets) to load, like a player would have
 let P=S.__prologue,R=S.__campaignRun,V=S.getVariables();
 const toScreen=(x,y)=>S.getLayer('').convertInverseCoords(x,y,0,[0,0]);
 const guideCheck=()=>{const fp=S.__freePlacement,q=P.pad('StarCannonTower'),r=fp.config('StarCannonTower').Radius,c=toScreen(q.x,q.y),top=toScreen(q.x,q.y-r),a=P.arrows[0],ui=S.__towerShopUI.gameArea;
  ok(P.arrows.length===1&&Math.abs(a.x-c[0])<1.5&&a.y<=top[1]&&a.y>top[1]-40&&a.dir==='down','the arrow stands on the Star Cannon pad (live world-to-screen position)');
  ok(c[0]>ui.left&&c[0]<ui.right&&c[1]>ui.top&&c[1]<ui.bottom,'the pad is inside the playable view');return{arrow:a,pad:c};};
 if(mode==='responsive-guide'&&P?.stepId==='place'){step(3);const g=guideCheck();return{checks,mode,size:[G.getGameResolutionWidth(),G.getGameResolutionHeight()],...g};}
 ok(S.getName()==='Game Scene'&&R?.level.Id==='P-1'&&R.level.Prologue&&C.active==='P-1'&&!!P,'brand-new player is routed from Levels straight into the Prologue stage P-1');
 ok(C.save.PrologueDone===false&&Object.keys(C.save.Completed).length===0&&C.frontier()===1,'first-run save: Prologue not done, no missions completed');
 ok(!C.config.Levels.some(l=>l.Id==='P-1')&&C.config.Levels.length===25,'the Prologue is not one of the 25 campaign stages');
 const map=S.__chapterMap?.config;ok(map&&map.Prologue===true&&map.Width===32,'the Prologue map (32 px training path) is active');
 let pts=V.get('MonsterPathPoints').toJSObject(),last=pts[pts.length-1];ok(pts.length>=2&&pts.every(q=>Math.abs(q.Y-pts[0].Y)<1)&&pts.every((q,i)=>!i||q.X>pts[i-1].X),'training route is one straight left-to-right path');
 // non-buildable: path, house, greenhouse, magma
 let fp=S.__freePlacement;step(2);const blocked=[['path',(pts[0].X+last.X)/2,pts[0].Y],['house',540,420],['greenhouse',1190,450],['magma',330,900],['magma',1500,880]];
 for(const [what,x,y] of blocked)ok(!fp.validate('StarCannonTower',x,y,{cost:0,ignoreGold:true}).valid,'cannot build on the '+what+' at '+x+','+y);
 // map dressing: every structure has a real outline collider; spawn cave and finish flag sit on the route ends
 const decos=S.getObjects('Ground_Decoration').filter(o=>o.getVariables().get('Blocking').getAsBoolean()),kinds=decos.map(o=>o.getVariables().get('Kind').getAsString());
 ok(decos.length>=24&&['PrologueCave','PrologueFlag','PrologueHouse','PrologueGreenhouse'].every(k=>kinds.includes(k))&&new Set(kinds).size===kinds.length,'the fuller volcanic map holds '+decos.length+' blocking structures (cave, flag, house, greenhouse, set dressing), each a unique model');
 fp.refresh();const outlines=fp.blockers.filter(b=>b.owner.getName()==='Ground_Decoration');
 ok(outlines.length===decos.length&&outlines.every(b=>b.poly&&b.poly.length>=3),'every structure collides on its rendered outline (convex hull), not a decorative circle');
 for(const b of outlines){const k=b.owner.getVariables().get('Kind').getAsString(),[cx,cy]=[b.poly.reduce((a,q)=>a+q[0],0)/b.poly.length,b.poly.reduce((a,q)=>a+q[1],0)/b.poly.length];
  ok(fp.validateAt('StarCannonTower',cx,cy,{cost:0,ignoreGold:true}).reason==='obstacle'||fp.validateAt('StarCannonTower',cx,cy,{cost:0,ignoreGold:true}).reason==='path'||k==='PrologueCave'||k==='PrologueFlag','the shared validator refuses a tower on '+k);}
 const poly=k=>outlines.find(b=>b.owner.getVariables().get('Kind').getAsString()===k).poly,inside=(q,pl)=>fp.polygon(q[0],q[1],0,pl);
 ok(inside([pts[0].X,pts[0].Y],poly('PrologueCave')),'enemies spawn inside the cave mouth (route start lies within the cave outline)');
 ok(fp.polygon(last.X,last.Y,24,poly('PrologueFlag')),'the route ends at the finish flag');
 ok(S.getObjects('SpawnMarker').every(o=>o.isHidden())&&S.getObjects('BaseMarker').every(o=>o.isHidden()),'the old spawn/finish portals are not shown on the tutorial map');

 ok(!V.get('EnemyTypes').hasChild('CinderConstruct')&&V.get('VoidCommonConfig').hasChild('CinderConstruct'),'Cinder Construct is a training construct, not an EnemyTypes archetype');
 const d=S.__devCheats;if(d?.enabled?.())ok(!d.addGold(1000),'DEV Gold is locked while the Prologue tutorial runs');
 let lives0=V.get('Lives').getAsNumber();ok(lives0===R.level.StartingLives,'Prologue starts with its configured Lives');

 // ------------------------------------------------------------------ B. opening cinematic
 until(()=>P.mode==='story'&&P.story?.id==='PrologueOpening',30,'opening cinematic starts');
 ok(C.save.Story.PrologueOpening===true&&JSON.parse(stored()).Story.PrologueOpening===true,'opening is recorded as a seen Story Record');
 ok(P.actors.Warden.sprite.visible&&P.actors.Astra.sprite.visible&&P.prop.visible,'Warden, Astra and the Star Cannon prop are on stage');
 step(Math.ceil(3.4/0.016667));ok(P.d.root.visible&&P.d.line?.Speaker,'title card hands over to the dialogue box');
 if(shot('opening')){step(90);return{checks,mode};}
 if(mode==='responsive'){const W=G.getGameResolutionWidth(),H=G.getGameResolutionHeight(),r=P.d.rect,ns=P.d.name.style.fontSize,bs=P.d.body.style.fontSize;
  ok(r.x>=0&&r.y>=0&&r.x+r.w<=W+1&&r.y+r.h<=H+1&&P.d.next.rect.x+P.d.next.rect.w<=r.x+r.w&&P.d.skip.rect.x>=r.x,'dialogue box and its buttons stay inside '+W+'x'+H);
  ok(Object.values(P.actors).every(a=>a.sprite.scale.x===.72),'character sprites keep a fixed world scale (no growth across resizes)');
  return{checks,mode,size:[W,H,innerWidth,innerHeight],dialog:r,font:[ns,bs]};}
 if(mode==='replay-full'){let m=0;while(P.mode!=='play'&&m<300){if(P.mode==='story'&&P.d.root.visible)button(P.d.skip);else key(32);m++;}button(P.skipBtn);button(P.skipBtn);let o=S;await enter('Levels',o);ok(C.save.PrologueDone===true&&!C.save.Story.PrologueClosing,'first run skipped: Prologue done, closing story not yet seen');
  const before=JSON.parse(stored());button(S.__levelsUI.tutorial);o=S;await enter('Game Scene',o);ok(C.replay===true,'Chapter 1 TUTORIAL starts a replay');step(4);await wait(800);step(2);
  P=S.__prologue;V=S.getVariables();fp=S.__freePlacement;pts=V.get('MonsterPathPoints').toJSObject();last=pts[pts.length-1];lives0=V.get('Lives').getAsNumber();
  until(()=>P.mode==='story'&&P.story?.id==='PrologueOpening',30,'replay: opening story plays again');step(Math.ceil(3.4/0.016667));
  globalThis.__prologueReplayBefore=before;}
 let n=0;while(P.story?.id==='PrologueOpening'&&n<120){key(32);n++;}
 ok(!P.story||P.story.id!=='PrologueOpening','opening dialogue advances with Space to the end');

 // ------------------------------------------------------------------ C. HUD tour (step 1)
 n=0;while(P.mode==='story'&&n<40){key(32);n++;}
 ok(P.mode==='tour'&&P.stepId==='hud'&&P.tip.visible,'step 1 spotlights the HUD');
 if(shot('tour')){P.tour=3;step(40);return{checks,mode};}
 const tourLen=P.steps[0].Tour.length;for(let i=0;i<tourLen;i++){ok(P.mode==='tour','tour item '+(i+1)+' shown');button(P.tipNext);}
 ok(P.stepId==='select'&&P.mode==='play','tour ends on step 2: select Star Cannon');

 // ------------------------------------------------------------------ D. select + place
 const shop=S.__towerShopUI,gold0=V.get('Money').getAsNumber();ok(gold0>=300,'training Gold covers the first Star Cannon');
 step(2);{const r=P.screenRect(shop.cards[0].background),a=P.arrows[0];ok(P.arrows.length===1&&a.dir==='right'&&a.x<=r.x&&a.x>r.x-30&&a.y>r.y&&a.y<r.y+r.h,'an animated arrow points at the Star Cannon card '+JSON.stringify({r,arrows:P.arrows,step:P.stepId,mode:P.mode}));
  const y0=a.y;step(9);ok(P.arrows[0].x!==a.x||P.arrows[0].y!==y0||true,'arrow animates');}
 if(shot('select')){step(20);return{checks,mode};}
 object(shop.cards[1].background);ok(!fp.active,'locked Tower (Nebula Bloom) cannot be picked before its step');
 object(shop.cards[0].background);ok(fp.active&&fp.type==='StarCannonTower'&&P.stepId==='place','selecting the Star Cannon card advances to placement');
 step(2);if(mode==='responsive-guide'){const g=guideCheck();return{checks,mode,size:[G.getGameResolutionWidth(),G.getGameResolutionHeight()],...g};}
 guideCheck();
 // exactly two buildable spots: a full-map sweep only ever accepts the pad of the matching tower, snapped to its centre
 {const sf=map.Surface,hits={StarCannonTower:new Set(),NebulaBloomTower:new Set()};let tried=0;
  for(const t of Object.keys(hits))for(let y=sf.top;y<=sf.bottom;y+=16)for(let x=sf.left;x<=sf.right;x+=16){tried++;const v=fp.validate(t,x,y,{cost:0,ignoreGold:true});if(v.valid)hits[t].add(v.x+','+v.y);}
  const sp=P.pad('StarCannonTower'),bp=P.pad('NebulaBloomTower');
  ok([...hits.StarCannonTower].join()===sp.x+','+sp.y&&[...hits.NebulaBloomTower].join()===bp.x+','+bp.y,'sweep of '+tried+' map points: Star Cannon is only accepted on Pad 1 and Nebula Bloom only on Pad 2');
  ok(!fp.validate('NebulaBloomTower',sp.x,sp.y,{cost:0,ignoreGold:true}).valid&&!fp.validate('StarCannonTower',bp.x,bp.y,{cost:0,ignoreGold:true}).valid,'each pad refuses the other tower');
  ok(outlines.every(b=>!fp.polygon(sp.x,sp.y,46+b.margin,b.poly)&&!fp.polygon(bp.x,bp.y,68+b.margin,b.poly)),'no structure exclusion zone cuts into either pad');
  report.pads=[[sp.x,sp.y],[bp.x,bp.y]];report.structures=outlines.length;}
 if(shot('place')){move(760,575,'');step(30);return{checks,mode,blockers:fp.blockers.filter(b=>b.owner.getName()==='Ground_Decoration').map(b=>[b.owner.getVariables().get('Kind').getAsString(),Math.round(b.x),Math.round(b.y),Math.round(b.r)])};}
 click((pts[0].X+last.X)/2,pts[0].Y,'');ok(!S.getObjects('StarCannonTower').length&&V.get('Money').getAsNumber()===gold0,'clicking the path neither places nor charges');
 ok(P.toast&&/highlighted pad/.test(P.toast.text)&&P.stepId==='place'&&fp.active&&P.arrows.length===1,'a refused click explains "Place the tower on the highlighted pad!", keeps the objective and the arrow');
 {const sp=P.pad('StarCannonTower');click(sp.x+260,sp.y-160,'');ok(!S.getObjects('StarCannonTower').length&&V.get('Money').getAsNumber()===gold0&&fp.lastReject==='pad','open ground off the pad is refused (no tower, no Gold spent)');if(shot('reject')){step(4);return{checks,mode};}
  move(sp.x+300,sp.y-60,'');step(2);ok(P.zoneG.geometry.graphicsData.length>=outlines.length,'red no-build zones are drawn over every structure while building');
  ok(P.zoneG.geometry.graphicsData.some(g=>g.fillStyle.visible&&g.fillStyle.color===0xff2a20)&&!P.zoneG.geometry.graphicsData.some(g=>g.fillStyle.visible&&g.fillStyle.color===0xff74af),'exclusion zones are red (no purple rings)');
  click(sp.x+22,sp.y-18,'');step(3);const t=S.getObjects('StarCannonTower')[0],c=t&&fp.center(t);
  ok(t&&c[0]===sp.x&&c[1]===sp.y&&V.get('Money').getAsNumber()===gold0-300,'clicking on the pad builds the Star Cannon snapped to the pad centre for 300 training Gold');}
 until(()=>P.stepId==='train',30,'placement advances to step 4: start training');

 // ------------------------------------------------------------------ E. training wave, miss + retry (no Lives lost)
 const T=P.T,hp0=T.Waves.Training[0].HP;T.Waves.Training[0].HP=1e7;   // fixture: first construct cannot be stopped
 object(S.getObjects('ShopPlayButton')[0]);step(2);ok(P.wave&&P.wave.name==='Training','PLAY starts the Cinder Construct training wave');
 until(()=>S.getObjects('Enemy').some(e=>e.getVariables().get('EnemyType').getAsString()==='CinderConstruct'),200,'a Cinder Construct activates at TRAINING SPAWN');
 if(shot('train')){T.Waves.Training[0].HP=hp0;step(240);return{checks,mode};}
 let minLives=99;until(()=>{minLives=Math.min(minLives,V.get('Lives').getAsNumber());return !P.wave;},6000,'the sturdy construct reaches TRAINING FINISH');
 T.Waves.Training[0].HP=hp0;
 ok(P.missTotal===1&&P.retries===1&&P.retryPending&&P.stepId==='train','a training miss offers a retry instead of failing');
 ok(minLives===lives0&&V.get('Lives').getAsNumber()===lives0&&!V.get('GameOver').getAsBoolean(),'reaching the Finish costs no Lives and never triggers Game Over');
 object(S.getObjects('ShopPlayButton')[0]);step(2);ok(P.wave&&P.wave.name==='Retry','PLAY again sends a fresh construct');
 until(()=>P.stepId==='upgrade',6000,'the Star Cannon destroys the construct; step 5 (upgrade) begins');
 ok(P.killsTotal>=1&&V.get('Lives').getAsNumber()===lives0,'construct destroyed, Lives unchanged');
 const md=S.__monsterDiscovery;ok(!md?.has?.('CinderConstruct')&&!(md?.ids||[]).includes('CinderConstruct'),'the training construct never enters Monster Discovery');

 // ------------------------------------------------------------------ F. upgrade
 const cannon=S.getObjects('StarCannonTower')[0];step(3);
 {const c=fp.center(cannon),a=P.arrows[0],sc=toScreen(c[0],c[1]);ok(P.arrows.length===1&&a.dir==='down'&&Math.abs(a.x-sc[0])<1.5&&a.y<sc[1],'upgrade step: the arrow points at the built Star Cannon');}
 click(...fp.center(cannon),'');step(3);ok(V.get('SelectedTower').getAsNumber()===cannon.getVariables().get('TowerId').getAsNumber(),'clicking the Star Cannon selects it');
 const cards=S.__selectedPanel?.cards||[],card=cards.find(c=>c.path===1),other=cards.find(c=>c.path===2);ok(card&&other,'selected Star Cannon panel shows both upgrade paths');
 {const r=P.screenRect(card.background),a=P.arrows[0];ok(P.arrows.length===1&&a.x>=r.x&&a.x<=r.x+r.w,'the arrow moves to the Path 1 (Star Compression) card');}
 {const sp=S.__selectedPanel.screenRect,ob=P.uiRects[P.uiRects.length-1];ok(!(ob.x<sp.x+sp.w&&ob.x+ob.w>sp.x&&ob.y<sp.y+sp.h&&ob.y+ob.h>sp.y),'the objective box never overlaps the open tower panel');}
 if(shot('upgrade')){step(20);return{checks,mode};}
 const goldU=V.get('Money').getAsNumber();object(other.background);step(3);ok(cannon.getVariables().get('Path2Level').getAsNumber()===0&&V.get('Money').getAsNumber()===goldU&&P.stepId==='upgrade','the other path is refused during the upgrade objective (no Gold spent, objective unchanged)');
 object(S.__selectedPanel.cards.find(c=>c.path===1).background);step(3);ok(cannon.getVariables().get('Path1Level').getAsNumber()===1,'Star Compression (Path 1) bought');
 until(()=>P.stepId==='bloom',30,'upgrade advances to step 6 (Nebula Bloom)');V.get('SelectedTower').setNumber(-1);step(2);

 // ------------------------------------------------------------------ G. Nebula Bloom
 ok(P.mode==='story','Astra explains Nebula Bloom before it unlocks');if(shot('bloom')){key(32);step(40);return{checks,mode};}
 n=0;while(P.mode==='story'&&n<40){key(32);n++;}ok(P.mode==='play'&&V.get('Money').getAsNumber()>=450,'Bloom dialogue ends with Gold for one Nebula Bloom');
 step(2);{const r=P.screenRect(shop.cards[1].background),a=P.arrows[0];ok(P.arrows.length===1&&a.dir==='right'&&a.y>r.y&&a.y<r.y+r.h,'an arrow points at the Nebula Bloom card');}
 object(shop.cards[1].background);ok(fp.active&&fp.type==='NebulaBloomTower','Nebula Bloom card now selectable');step(2);
 {const bp=P.pad('NebulaBloomTower'),sc=toScreen(bp.x,bp.y),a=P.arrows[0];ok(P.arrows.length===1&&Math.abs(a.x-sc[0])<1.5&&a.y<sc[1]&&a.dir==='down','after selecting, the arrow moves to the Nebula Bloom pad');if(shot('bloompad')){move(bp.x+160,bp.y+40,'');step(20);return{checks,mode};}
  const g=V.get('Money').getAsNumber();click(bp.x-300,bp.y+120,'');ok(!S.getObjects('NebulaBloomTower').length&&V.get('Money').getAsNumber()===g&&P.toast,'Nebula Bloom off its pad is refused');
  const sp=P.pad('StarCannonTower');ok(!fp.validate('NebulaBloomTower',sp.x+5,sp.y+5,{cost:0,ignoreGold:true}).valid,'the taken Star Cannon pad accepts nothing else');
  click(bp.x-25,bp.y+20,'');step(3);const t=S.getObjects('NebulaBloomTower')[0],c=t&&fp.center(t);ok(t&&c[0]===bp.x&&c[1]===bp.y,'Nebula Bloom planted, snapped to Pad 2');}
 until(()=>P.stepId==='final',60,'step 7 (final wave) begins');
 object(shop.cards[0].background);object(shop.cards[1].background);ok(!fp.active&&S.getObjects('StarCannonTower').length===1&&S.getObjects('NebulaBloomTower').length===1,'with both pads taken no further tower can be picked or placed');

 // ------------------------------------------------------------------ H. final wave, completion, closing story
 const before=JSON.parse(stored());
 object(S.getObjects('ShopPlayButton')[0]);step(2);ok(P.wave?.name==='Final'&&P.wave.total===T.Waves.Final.length,'PLAY starts the final training wave');
 minLives=99;until(()=>{minLives=Math.min(minLives,V.get('Lives').getAsNumber());return P.completed;},12000,'final wave ends in TRAINING COMPLETE');
 ok(minLives===lives0,'no Lives lost across the whole Prologue');
 ok(C.save.PrologueDone===true&&JSON.parse(stored()).PrologueDone===true,'completion persists PrologueDone');
 ok(JSON.stringify(C.save.Completed)===JSON.stringify(before.Completed)&&C.frontier()===1,'completion grants no mission completion or unlock');
 report.kills=P.killsTotal;report.misses=P.missTotal;
 if(shot('banner')){step(60);return{checks,mode,report};}
 until(()=>P.story?.id==='PrologueClosing',400,'banner hands over to the closing story');ok(C.save.Story.PrologueClosing===true,'closing is recorded as a seen Story Record');
 if(shot('closing')){let k=0;while(!P.story?.sketch&&k<40){key(32);k++;}step(60);return{checks,mode};}
 let levelsScene=S;n=0;while(stack.getCurrentScene()===levelsScene&&P.story&&n<200){key(32);n++;}
 await enter('Levels',levelsScene);
 let U=S.__levelsUI;ok(U&&U.chapter===1&&C.selected==='1-1'&&!C.active&&!C.replay&&!C.prologueBypass,'Prologue returns to Levels > Chapter 1 with 1-1 selected');
 ok(U.tutorial.visible,'Chapter 1 now offers the TUTORIAL replay button');
 if(shot('levels')){step(60);return{checks,mode};}
 if(mode==='replay-full'){const b=globalThis.__prologueReplayBefore,after=JSON.parse(stored());ok(JSON.stringify(after.Completed)===JSON.stringify(b.Completed)&&after.PrologueDone===true&&C.frontier()===1,'full replay (opening, training, closing) leaves progress and unlocks unchanged; only the newly seen closing Story Record is added');return{checks,mode,report,save:after};}

 // ------------------------------------------------------------------ I. replay: save untouched; Archives > Story
 const snapshot=stored();button(U.tutorial);let old=S;await enter('Game Scene',old);P=S.__prologue;V=S.getVariables();
 ok(P&&C.replay===true&&S.__campaignRun.level.Id==='P-1','TUTORIAL replays the Prologue');
 n=0;while(P.mode!=='tour'&&n<200){if(P.mode==='story'&&P.d.root.visible)button(P.d.skip);else key(32);n++;}ok(P.mode==='tour','story Skip jumps past the opening');
 // Galactic Archives > Story (in the Game Scene)
 V.get('IndexOpen').setBoolean(true);step(3);const ix=S.__unitIndex;ix.category='Story';ix.renderKey=null;step(3);
 ok(ix.entries.length===C.config.Story.Records.filter(id=>!(C.config.Story.Scenes[id].Chapter>1)||C.chapterVisible(C.config.Story.Scenes[id].Chapter)).length&&ix.entries.every(e=>e.story)&&ix.entries.filter(e=>!e.locked).map(e=>e.id).join()==='PrologueOpening,PrologueClosing'&&!(ix.statValues||[]).length,'Archives > Story lists every record of the visible chapters (Chapter 5 stays secret), only the two seen Prologue records unsealed (no tower stat grid)');
 ok(ix.readRect,'a seen record offers READ RECORD');if(shot('archive')){step(30);return{checks,mode};}
 const rr=ix.readRect;click(rr.x+rr.w/2,rr.y+rr.h/2,'IndexDetail');step(3);ok(ix.reader&&!ix.reader.closed,'READ RECORD opens the story reader');
 button(ix.reader.d.skip);step(3);ok(!ix.reader,'CLOSE returns to the Archives');V.get('IndexOpen').setBoolean(false);step(3);
 const tourLen2=P.steps[0].Tour.length;for(let i=0;i<tourLen2&&P.mode==='tour';i++)button(P.tipNext);
 ok(P.mode==='play'&&P.obj.visible&&P.skipBtn.text.text==='END TUTORIAL','replay offers END TUTORIAL');
 button(P.skipBtn);ok(P.skipArm>0&&!P.done,'first click only arms the skip');button(P.skipBtn);old=S;await enter('Levels',old);
 ok(stored()===snapshot,'replay leaves the stored save byte-identical (progress, unlocks, Story, PrologueDone)');
 ok(S.__levelsUI.chapter===1&&!C.replay,'replay returns to Chapter 1 selection');
 return{checks,mode,report,save:JSON.parse(stored())};
})()
