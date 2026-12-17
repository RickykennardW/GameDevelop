if(runtimeScene.__pauseUI?.frameBlocked)return; // Pause preserves the current owner and input state.
// Initialized only for a mission launched by Levels. Direct gameplay preview
// retains the existing 45-wave sandbox and its authored starting values.
const scene=runtimeScene,game=scene.getGame(),C=game.__campaign,sv=scene.getVariables();
if(!C?.active||!C.available(C.active))return;
let r=scene.__campaignRun;
if(!r){
 const level=C.known.get(C.active),chapter=C.config.Chapters[level.Chapter-1],u=game.__campaignWidgets(scene),destroyUI=u.dispose;
 r=scene.__campaignRun=Object.assign(u,{scene,level,chapter,now:0,realAge:0,killCount:0,started:new Set(),pendingWave:false,boss:null,bossKilled:false,bossEscaped:false,finished:false,resultAge:0,transition:null,disposed:false});
 sv.get('Money').setNumber(level.StartingGold);sv.get('Lives').setNumber(level.StartingLives);sv.get('MaximumWave').setNumber(level.Waves.length);sv.get('CampaignLevelId').setString(level.Id);sv.get('WaveMode').setString('Waiting');
 r.result=new PIXI.Container();u.root.addChild(r.result);r.resultShade=new PIXI.Graphics();r.result.addChild(r.resultShade);r.resultTitle=u.text('',32,0xf0e1b3,true,r.result);r.resultInfo=u.text('',18,0xbdcce1,false,r.result);r.resultProgress=u.text('',13,0xc8ba94,false,r.result);r.resultButtons=[u.button('nextmission','NEXT STAGE',r.result),u.button('levels','RETURN TO STAGES',r.result),u.button('menu','MAIN MENU',r.result)];
 r.nextStageInfo=u.text('',13,0xc8ba94,false,r.resultButtons[0].container);
 r.bossUI=new PIXI.Container();u.root.addChild(r.bossUI);r.bossPanel=new PIXI.Graphics();r.bossUI.addChild(r.bossPanel);r.bossBar=new PIXI.Graphics();r.bossUI.addChild(r.bossBar);r.bossMask=new PIXI.Graphics();r.bossUI.addChild(r.bossMask);r.bossSub=u.text('',9,0x9aa0c0,true,r.bossUI);r.bossBurst=u.text('',13,0xffe2a8,true,r.bossUI);r.bossFx={trail:1,hold:0,flash:0,shake:0,lastHP:-1,burst:0,burstAge:9,shown:0};r.bossName=u.text('',14,0xe9cb97,true,r.bossUI);r.bossHealth=u.text('',10,0xcdd6ed,false,r.bossUI);r.bossHint=u.text('',11,0xc0c4dc,false,r.bossUI);r.bossRing=new PIXI.Graphics();r.bossRing.zIndex=11980;scene.getLayer('').getRenderer().getRendererObject().addChild(r.bossRing);
 r.rewardFor=(type,boss=false)=>boss?chapter.Boss.Reward:level.EnemyRewards?.[type]??sv.get('EnemyTypes').getChild(type).getChild('Reward').getAsNumber();
 r.wavePlan=wave=>{
  const spec=level.Waves[wave-1];if(!spec)throw Error('Campaign wave outside mission configuration');const queue=[];// Chapter creatures are dealt in the order of the enemy whose role they fill, so every seeded spawn order stays what it was.
  const roleOf=type=>{const t=sv.get('EnemyTypes').getChild(type);return t.hasChild('Reference')?t.getChild('Reference').getAsString():type;};
  for(const [type,count]of Object.entries(spec.Enemies).sort((a,b)=>roleOf(a[0])<roleOf(b[0])?-1:1))for(let i=0;i<count;i++)queue.push(type);
  let seed=level.Index*777+wave;for(let i=queue.length-1;i>0;i--){seed=(Math.imul(seed,1664525)+1013904223)>>>0;const j=seed%(i+1);[queue[i],queue[j]]=[queue[j],queue[i]];}
  if(spec.EliteSpawnSlots){
   const elites=queue.filter(type=>sv.get('EnemyTypes').getChild(type).hasChild('Classification')&&sv.get('EnemyTypes').getChild(type).getChild('Classification').getAsString()==='Elite'),ordinary=queue.filter(type=>!elites.includes(type));
   for(const slot of spec.EliteSpawnSlots)ordinary.splice(slot-1,0,elites[0]);
   queue.splice(0,queue.length,...ordinary);
  }
  // chapter.Boss.Type picks the boss archetype (Chapter 1: Jack, the Undead Commander; Chapter 2: Queen, the Drowned Sovereign; Chapter 3: King, the Conqueror; Chapter 4: Ace, the Frost Executioner; Chapter 5: Joker, the Final Conductor); default is the Void Golem.
  if(level.Survival&&scene.__outpost?.slots)queue.splice(0,queue.length,...scene.__outpost.slots.map(slot=>slot.type));
  if(spec.Boss)queue.unshift(chapter.Boss.Type||'VoidGolem');r.started.add(wave);const budget=queue.reduce((n,t,i)=>n+r.rewardFor(t,spec.Boss&&i===0),0);return{wave,queue,budget,spent:budget,unused:0,milestone:spec.Boss||wave%5===0,bossIndex:spec.Boss?0:-1,campaign:true,expectedIncome:spec.ExpectedGold};
 };
 // The Prologue owns its training waves (tools/prologue-runtime.js); the native wave manager never starts one there.
 // Stage 1-4 Last Departure (level.Survival): its one wave starts with PLAY once the intro is over (tools/outpost-runtime.js runs the evacuation).
 r.canStart=wave=>!level.Prologue&&(level.Id!=='1-2'||!!scene.__missionStory?.junction?.ready&&!scene.__missionStory.modal())&&(!['1-3','1-4'].includes(level.Id)||!!scene.__outpost?.ready?.())&&(scene.__missionStory?.def?.Finale!=='jack'||!!scene.__missionStory.director?.ready)&&(scene.__missionStory?.def?.Finale!=='chapter'||!!scene.__missionStory.director&&!scene.__missionStory.director.holds(wave));
 r.spawned=(enemy,type,index,wave=sv.get('Wave').getAsNumber())=>{
  const spec=(level.Survival&&scene.__outpost?.spawnSpec?.(index))||level.Waves[wave-1];if(!spec)return;const v=enemy.getVariables(),health=enemy.getBehavior('Health'),stats=sv.get('EnemyTypes').getChild(type).toJSObject();
  const isBoss=spec.Boss&&index===0,hp=Math.ceil(stats.HP*spec.HealthScale);
  v.get('GoldReward').setNumber(r.rewardFor(type,isBoss));v.get('CampaignBoss').setBoolean(isBoss);
  health.SetMaxHealth(hp);health.SetHealth(hp);v.get('MoveSpeed').setNumber(stats.Speed*spec.SpeedScale);for(const key of ['__novaState','__houndState','__voidCommonState','__golemState','__creatureState'])if(enemy[key])enemy[key].lastHP=hp;
  if(!isBoss)return;
  const boss=chapter.Boss;health.SetMaxHealth(boss.HP);health.SetHealth(boss.HP);health.SetFlatDamageReduction(boss.Armor);v.get('MoveSpeed').setNumber(boss.Speed);v.get('EnemyName').setString(boss.Name);v.get('BaseArmor').setNumber(boss.Armor);v.get('Armor').setNumber(boss.Armor);
  const rec=scene.__voidGolem.fort.members.get(enemy.getUniqueId());if(rec){rec.baseArmor=boss.Armor;scene.__voidGolem.fort.armor(rec);}
  if(enemy.__jackState)scene.__jack.bossSpawned(enemy,boss);else if(enemy.__queenState)scene.__queen.bossSpawned(enemy,boss);else if(enemy.__kingState)scene.__king.bossSpawned(enemy,boss);else if(enemy.__aceState)scene.__ace.bossSpawned(enemy,boss);else if(enemy.__jokerState)scene.__joker.bossSpawned(enemy,boss);else{const state=enemy.__golemState;state.lastHP=boss.HP;state.nextCast=scene.__voidGolem.frameTime+boss.CastCooldown;}
  r.boss={id:enemy.getUniqueId(),enemy,config:boss,shieldUntil:0,surgeUntil:0,castCount:0,releaseCount:0,reservesQueued:false,age:0};
  const cleanup=()=>{if(!health.IsDead()&&v.get('PathFinished').getAsBoolean()){r.bossEscaped=true;sv.get('Lives').setNumber(0);}enemy.unregisterDestroyCallback(cleanup);};enemy.registerDestroyCallback(cleanup);
  // Existing milestone-wave audio introduces the encounter once.
  if(!r.bossPortrait){r.bossPortrait=new PIXI.Sprite(enemy.__jackState?scene.__jack.portraitTexture():enemy.__queenState?scene.__queen.portraitTexture():enemy.__kingState?scene.__king.portraitTexture():enemy.__aceState?scene.__ace.portraitTexture():enemy.__jokerState?scene.__joker.portraitTexture():scene.__voidGolem.texture('Down','Idle',0));r.bossPortrait.anchor.set(.5);r.bossUI.addChild(r.bossPortrait);}
 };
 r.defeated=enemy=>{r.killCount++;if(enemy.getUniqueId()===r.boss?.id&&enemy.getVariables().get('CampaignBoss').getAsBoolean()){r.bossKilled=true;scene.__monsterDiscovery?.onDefeat?.(enemy,enemy.getVariables().get('EnemyType').getAsString());}};
 r.validVictory=()=>sv.get('GameOver').getAsBoolean()&&sv.get('Lives').getAsNumber()>0&&sv.get('Wave').getAsNumber()>=level.Waves.length&&sv.get('LastRewardedWave').getAsNumber()>=level.Waves.length&&r.started.size===level.Waves.length&&!scene.getObjects('Enemy').length&&scene.__waveManager?.pending()===0&&(!level.Boss||r.bossKilled)&&!r.bossEscaped&&(!level.Survival||!!scene.__outpost?.departed);
 r.leave=(target,id)=>{if(r.transition)return false;if(id&&!C.launch(id))return false;scene.__audio?.play('UIClick');r.transition={target,age:0};return true;};
 r.before=()=>{
  // The Prologue (scene.__prologue) reports its own modal/click state; missions only block input on the result screen.
  // Mission story scenes (tools/campaign-story-runtime.js, scene.__missionStory) are modal while an intro, victory or ending plays.
  const pro=level.Prologue?scene.__prologue:null,story=!!pro&&!r.finished&&!sv.get('DefeatActive').getAsBoolean()&&pro.active(),ms=level.Prologue?null:scene.__missionStory,scripted=!!ms&&!sv.get('DefeatActive').getAsBoolean()&&ms.modal(),modal=r.finished||story&&pro.modal()||scripted,paused=r.finished||scripted;
  sv.get('CampaignTutorialActive').setBoolean(story);sv.get('CampaignModal').setBoolean(modal);sv.get('CampaignCombatPaused').setBoolean(paused&&!!scene.__starCannon);sv.get('MaximumWave').setNumber(level.Waves.length);
  sv.get('CampaignUIConsumesClick').setBoolean(r.finished||story&&pro.consumes()||scripted||!!ms&&!r.finished&&!!ms.consumes?.());
  if(modal||sv.get('CampaignUIConsumesClick').getAsBoolean()){const down=game.getInputManager().isMouseButtonPressed(0);if(scene.__freePlacement)scene.__freePlacement.wasDown=down;sv.get('TowerPointerWasDown').setBoolean(down);}
  if(!sv.get('DefeatActive').getAsBoolean())scene.getLayer('').setTimeScale(paused?0:1);
  if(story)pro.before();
 };
 r.bossTick=dt=>{
  const b=r.boss;r.bossRing.clear();if(!b||b.enemy.getUniqueId()!==b.id)return;const e=b.enemy,h=e.getBehavior('Health'),state=e.__golemState||e.__jackState||e.__queenState||e.__kingState||e.__aceState||e.__jokerState,c=b.config,jack=!!e.__jackState||!!e.__queenState||!!e.__kingState||!!e.__aceState||!!e.__jokerState;if(h.IsDead()||!scene.getObjects('Enemy').includes(e)){if(h.IsDead())r.bossKilled=true;return;}
  b.age+=dt;if(state.castCount>b.castCount){b.castCount=state.castCount;if(!jack)state.nextCast=state.castStart+c.CastCooldown;}
  if(state.releaseCount>b.releaseCount){b.releaseCount=state.releaseCount;b.shieldUntil=r.now+c.ShieldSeconds;b.surgeUntil=r.now+c.SurgeSeconds;}
  h.SetPercentDamageReduction(r.now<b.shieldUntil?c.ShieldPercent/100:0);e.getVariables().get('MoveSpeed').setNumber(c.Speed*(r.now<b.surgeUntil?c.SurgeMultiplier:1));
  if(!b.reservesQueued&&c.Reserves.length&&h.Health()/h.MaxHealth()<=c.ReserveThreshold){b.reservesQueued=true;b.reservesNoticeUntil=r.now+3;const m=scene.__waveManager,price=c.Reserves.reduce((n,t)=>n+r.rewardFor(t),0);m.queue.push(...c.Reserves);m.elapsed=0;m.composition.budget+=price;m.composition.spent+=price;sv.get('WaveBudget').add(price);sv.get('WaveBudgetSpent').add(price);sv.get('EnemiesToSpawn').setNumber(m.queue.length-m.index);sv.get('WaveSpawningFinished').setBoolean(false);sv.get('WaveEnemyCount').add(c.Reserves.length);}
  if(!jack&&(state.casting||r.now<b.shieldUntil||b.age<1.3)){const x=e.getCenterXInScene(),y=e.getCenterYInScene(),entrance=b.age<1.3;r.bossRing.lineStyle(2,state.casting?0xd4a3ed:0x91cce4,entrance?1-b.age/1.3:.75).beginFill(0x8d6bc9,.05).drawCircle(x,y,entrance?30+75*b.age/1.3:state.casting?100:74).endFill();}
 };
 r.drawJackPanel=(W,display)=>{
  const unit=1/Math.max(.01,display),cheats=scene.__devCheats;
  const dev=cheats?.enabled()?cheats.geometry().button:scene.__audio.geometry().settings;
  const shop=scene.__towerShopUI?.gameArea.right??W,right=shop-20*unit;
  const next=dev.x+dev.w+12*unit,inline=right-next>=230*unit;
  const x=inline?next:12*unit,y=inline?dev.y:dev.y+dev.h+10*unit;
  const w=Math.max(1,Math.min((inline?416:310)*unit,right-x)),h=72*unit;
  r.jackBarRect={x,y,w,h,inline};
  const e=r.boss.enemy,health=e.getBehavior('Health'),max=health.MaxHealth(),hp=Math.max(0,health.Health());
  const ratio=Math.min(1,hp/max),locale=game.__i18n?.lang==='id'?'id-ID':'en-US';
  const px=x+32*unit,py=y+h/2,rx=x+65*unit,rw=Math.max(1,x+w-10*unit-rx),barY=y+34*unit;
  const panel=r.bossPanel.clear(),bar=r.bossBar.clear();
  panel.lineStyle(unit,0xb98c57).beginFill(0x0d1023,.97).drawRoundedRect(x,y,w,h,7*unit).endFill();
  panel.lineStyle(unit,0xbe715e).beginFill(0x39152a).drawCircle(px,py,25*unit).endFill();
  bar.lineStyle(unit,0xb98c57).beginFill(0x25152a).drawRoundedRect(rx,barY,rw,18*unit,3*unit).endFill().lineStyle(0);
  if(ratio>0)bar.beginFill(ratio<=.5?0xbe3d34:0xa02843).drawRoundedRect(rx,barY,rw*ratio,18*unit,3*unit).endFill();
  bar.lineStyle(unit,0xffe1b4,.7).moveTo(rx+rw*.5,barY).lineTo(rx+rw*.5,barY+3*unit).lineStyle(0);
  const text=(node,value,row,size,center=false)=>{
   node.text=value;node.visible=true;node.alpha=1;node.scale.set(1);node.anchor.set(center?.5:0,.5);
   node.style.fontSize=size*unit;node.position.set(center?rx+rw/2:rx,y+row*unit);
   if(node.width>rw)node.scale.x=rw/node.width;
  };
  text(r.bossName,'JACK',19,17);
  r.bossSub.visible=false;
  text(r.bossHealth,Math.ceil(hp).toLocaleString(locale)+' / '+max.toLocaleString(locale)+'  •  '+Math.floor(ratio*100)+'%',43,11,true);
  text(r.bossHint,scene.__jack.hint(e),61,10);
  r.bossSub.style.fill=0xe3a39b;r.bossHint.style.fill=ratio<=.5?0xffb08a:0xc9cce4;r.bossBurst.visible=false;
  const portrait=r.bossPortrait;
  portrait.position.set(px,py);portrait.scale.set(52*unit/portrait.texture.height);
  r.bossMask.clear().beginFill(0xffffff).drawCircle(px,py,24*unit).endFill();portrait.mask=r.bossMask;
  r.bossUI.addChild(portrait);
 };
 // Boss supplies (Chapters[].Boss.Supply in tools/balance-config.json): the last wave before a boss pays a large extra clear reward, so
 // the player can build for a Jack-sized fight. It is part of that wave's CompletionGold; this notice only tells the player.
 r.drawSupply=(real,W,s)=>{
  const gold=level.Boss&&chapter.Boss.Supply||0;if(!gold||r.supplyDone)return;
  if(!r.supply){if(sv.get('LastRewardedWave').getAsNumber()!==level.Waves.length-1||sv.get('CampaignModal').getAsBoolean()||!r.boss&&scene.getObjects('WaveBannerPanel').some(o=>!o.isHidden()))return;   // after the wave-cleared box
   const c=new PIXI.Container();u.root.addChild(c);r.supply={age:0,c,g:new PIXI.Graphics()};c.addChild(r.supply.g);r.supply.title=u.text('BOSS SUPPLIES  +'+gold+' GOLD',16,0xffe2a8,true,c);r.supply.info=u.text('Build and upgrade now: the boss comes next.',12,0xd5d9ee,false,c);scene.__audio?.play('StoryChime');}
  const q=r.supply;q.age+=real;if(q.age>9||r.boss||r.finished){r.supplyDone=true;q.c.destroy({children:true});r.supply=null;return;}
  const mw=scene.__towerShopUI?.sidebarX||W,hud=scene.getObjects('HUDPanel')[0],bottom=hud?scene.getLayer('UI').convertInverseCoords(hud.getX(),hud.getY()+hud.getHeight(),0,[0,0])[1]:56,notices=[scene.__monsterDiscovery?.root,scene.__fusionDiscovery?.root,scene.__missionStory?.c].filter(n=>n?.visible).map(n=>n.getBounds().bottom).filter(v=>Number.isFinite(v)&&v<W*.4),y=Math.max(bottom,...notices)+14*s;
  q.title.style.fontSize=16*s;q.info.style.fontSize=12*s;for(const x of [q.title,q.info])x.anchor.set(.5,0);const w=Math.max(q.title.width,q.info.width)+36*s,x=mw/2;q.title.position.set(x,y+9*s);q.info.position.set(x,y+31*s);q.c.alpha=Math.min(1,q.age*4,(9-q.age)*1.5);
  q.rect={x:x-w/2,y,w,h:56*s};q.g.clear().lineStyle(1.5*s,0xc9a96a,.95).beginFill(0x0b0e22,.95).drawRoundedRect(x-w/2,y,w,56*s,8*s).endFill();
 };
 r.after=()=>{
  if(r.disposed)return;const time=scene.getTimeManager(),dt=Math.min(.2,Math.max(0,time.getElapsedTime()/1000)),real=time.getTimeScale()>0?dt/time.getTimeScale():0;r.realAge+=real;
  if(r.bossEscaped){sv.get('Lives').setNumber(0);scene.getObjects('LivesText')[0]?.setString('0');}
  if(sv.get('CampaignCombatPaused').getAsBoolean()){scene.getObjects('MoneyText')[0]?.setString(String(sv.get('Money').getAsNumber()));scene.getObjects('LivesText')[0]?.setString(String(sv.get('Lives').getAsNumber()));}
  if(sv.get('DefeatActive').getAsBoolean()){r.bossUI.visible=false;r.result.visible=false;r.bossRing.clear();return;}
  if(!sv.get('CampaignCombatPaused').getAsBoolean()){r.now+=dt;r.bossTick(dt);}
  if(!level.Prologue&&!r.finished&&r.validVictory()){r.finished=true;if(!['1-1','1-2','1-3','1-4','1-5'].includes(level.Id))C.complete(r);scene.__fusion?.finish();scene.__freePlacement?.stop();sv.get('SelectedTower').setNumber(0);sv.get('IndexOpen').setBoolean(false);for(const o of scene.getObjects('MessageText'))o.hide();r.before();}
  const {W,H,s,display}=r.screen(),font=(n,min=9)=>Math.max(n*s,min/display),layer=scene.getLayer('CampaignUI');layer.show(true);layer.setCameraZoom(1);layer.setCameraX(W/2);layer.setCameraY(H/2);
  r.drawSupply(real,W,s);
  r.bossUI.visible=!!r.boss&&!r.bossKilled&&!r.finished&&r.boss.enemy.getUniqueId()===r.boss.id;r.result.visible=r.finished&&!scene.__missionStory?.holding?.();
  if(r.bossUI.visible&&level.Id==='1-5')r.drawJackPanel(W,display);
  else if(r.bossUI.visible){
   // Boss bar (user, 2026-12-10): framed portrait, thick bar with a lagging damage trail, hit flash and shake,
   // 10% notches, fill-up on arrival, low-HP pulse and a running damage counter beside the bar.
   const b=r.boss,e=b.enemy,h=e.getBehavior('Health'),F=r.bossFx,jack=!!e.__jackState,queen=!!e.__queenState,king=!!e.__kingState,ace=!!e.__aceState,joker=!!e.__jokerState,mw=scene.__towerShopUI?.sidebarX||W,bw=Math.min(360*s,mw*.46),hud=scene.getObjects('HUDPanel')[0],hudBottom=hud?scene.getLayer('UI').convertInverseCoords(hud.getX(),hud.getY()+hud.getHeight(),0,[0,0])[1]:56,notices=[scene.__monsterDiscovery?.root,scene.__fusionDiscovery?.root].filter(n=>n?.visible).map(n=>n.getBounds().bottom).filter(Number.isFinite),y0=Math.max(83*s,hudBottom+28*s,...notices.map(bottom=>bottom+32*s));
   const max=h.MaxHealth(),hp=Math.max(0,h.Health()),ratio=Math.max(0,Math.min(1,hp/max)),fresh=F.id!==b.id;
   if(fresh){Object.assign(F,{id:b.id,trail:1,hold:0,flash:0,shake:0,lastHP:hp,burst:0,burstAge:9,shown:0});}
   if(hp<F.lastHP){const lost=F.lastHP-hp;F.flash=1;F.hold=.45;F.burst=(F.burstAge<1.4?F.burst:0)+lost;F.burstAge=0;F.shake=Math.min(1,F.shake+lost/max*25);}
   F.lastHP=hp;F.flash=Math.max(0,F.flash-real*5);F.shake=Math.max(0,F.shake-real*4);F.burstAge+=real;F.shown=Math.min(1,F.shown+real/1.1);
   const shown=Math.min(ratio,F.shown);if(F.hold>0)F.hold-=real;else F.trail=Math.max(shown,F.trail-real*.55);if(F.trail<shown)F.trail=shown;
   const sx=(Math.random()-.5)*7*s*F.shake,sy=(Math.random()-.5)*4*s*F.shake,cx=mw/2+sx+22*s,y=y0+sy,bh=16*s,bx=cx-bw/2,by=y+4*s;
   const main=joker?0xa24cff:ace?0x6fb6ff:king?0x7fcf4a:queen?0x23c6e0:jack?0xd8263f:0x9b74d6,light=joker?0xf0d2ff:ace?0xe2f3ff:king?0xd2f59a:queen?0x9ff4ff:jack?0xff7a5a:0xcdb3f2,deep=joker?0x1e0b36:ace?0x0d2148:king?0x1d3510:queen?0x07324a:jack?0x5a0d1c:0x3a2862,low=ratio<.25,pulse=low?.5+.5*Math.sin(r.realAge*9):0,gold=0xc9a96a;
   const P=r.bossPanel.clear(),px=bx-78*s,pw=bw+96*s,py=y-30*s,ph=78*s;
   P.lineStyle(0).beginFill(0x000000,.35).drawRoundedRect(px+3*s,py+4*s,pw,ph,8*s).endFill();
   P.lineStyle(1.5*s,gold,.9).beginFill(0x0b0e22,.94).drawRoundedRect(px,py,pw,ph,8*s).endFill();
   P.lineStyle(1*s,joker?0x5a2c8a:ace?0x2c4a78:king?0x3a5a22:queen?0x1a5a70:jack?0x6b1a2a:0x46386e,.8).drawRoundedRect(px+4*s,py+4*s,pw-8*s,ph-8*s,6*s).lineStyle(0);
   for(const [qx,qy]of[[px,py],[px+pw,py],[px,py+ph],[px+pw,py+ph]])P.beginFill(gold).drawPolygon([qx,qy-6*s,qx+6*s,qy,qx,qy+6*s,qx-6*s,qy]).endFill();
   const ox=bx-40*s,oy=y+2*s,orad=29*s;
   P.beginFill(deep).drawCircle(ox,oy,orad+4*s).endFill().lineStyle(2.5*s,gold,1).drawCircle(ox,oy,orad+3*s).lineStyle(1.5*s,main,.9+.1*pulse).drawCircle(ox,oy,orad).lineStyle(0);
   const B=r.bossBar.clear();
   B.beginFill(0x05060f,.95).drawRoundedRect(bx-2*s,by-2*s,bw+4*s,bh+4*s,4*s).endFill().beginFill(0x1a1530).drawRoundedRect(bx,by,bw,bh,3*s).endFill();
   if(F.trail>shown)B.beginFill(0xfff0d0,.85).drawRoundedRect(bx,by,bw*F.trail,bh,3*s).endFill();
   if(shown>0){const fw=Math.max(2*s,bw*shown);B.beginFill(low?(pulse>.5?light:main):main).drawRoundedRect(bx,by,fw,bh,3*s).endFill().beginFill(light,.55).drawRect(bx+2*s,by+2*s,fw-4*s,bh*.3).endFill().beginFill(deep,.45).drawRect(bx,by+bh*.72,fw,bh*.28).endFill();
    if(F.flash>0)B.beginFill(0xffffff,.55*F.flash).drawRoundedRect(bx,by,fw,bh,3*s).endFill();}
   for(let k=1;k<10;k++)B.lineStyle(k%5?1*s:1.6*s,0x05060f,k%5?.55:.8).moveTo(bx+bw*k/10,by+(k%5?bh*.45:0)).lineTo(bx+bw*k/10,by+bh).lineStyle(0);
   if(joker)for(const q of scene.__joker.config.Repertoire.Phases.slice(1).map(p=>p.Threshold)){const qx=bx+bw*q;B.lineStyle(1.6*s,gold,.95).moveTo(qx,by-4*s).lineTo(qx,by+bh+4*s).lineStyle(0).beginFill(ratio<=q?0xe04cff:gold).drawPolygon([qx,by-8*s,qx+3.5*s,by-4*s,qx,by,qx-3.5*s,by-4*s]).endFill();}   // Joker's phase marks (70% / 30%)
   B.lineStyle(1.2*s,gold,.85).drawRoundedRect(bx-2*s,by-2*s,bw+4*s,bh+4*s,4*s).lineStyle(0);
   r.bossName.text=(scene.__missionStory?.bossTitle||b.config.Name).toUpperCase();r.bossName.style.fontSize=font(16,11);r.bossName.anchor.set(0,.5);r.bossName.position.set(bx,y-16*s);
   r.bossSub.text=joker?scene.__joker.phaseName(e):ace?'THE FROST EXECUTIONER':king?'THE CONQUEROR':queen?'THE DROWNED SOVEREIGN':jack?'THE RIFT COMMANDER':'CHAPTER '+level.Chapter+' BOSS';r.bossSub.style.fontSize=font(9,7);r.bossSub.style.fill=joker?0xd8a8ff:jack?0xff8f86:0xb6a3e6;r.bossSub.anchor.set(1,.5);r.bossSub.position.set(bx+bw,by+bh+12*s);
   r.bossHealth.text=Math.ceil(hp)+' / '+max+'   '+Math.ceil(ratio*100)+'%';r.bossHealth.style.fontSize=font(10,8);r.bossHealth.style.fontWeight='bold';r.bossHealth.style.fill=0xffffff;r.bossHealth.style.stroke=0x05060f;r.bossHealth.style.strokeThickness=3*s;r.bossHealth.position.set(bx+bw/2,by+bh/2);
   r.bossHint.text=e.__jackState?scene.__jack.hint(e):e.__queenState?scene.__queen.hint(e):e.__kingState?scene.__king.hint(e):e.__aceState?scene.__ace.hint(e):e.__jokerState?scene.__joker.hint(e):e.__golemState.casting?'VOID PULSE - CASTING':r.now<b.shieldUntil?'NEBULA SHIELD ACTIVE':r.now<b.surgeUntil&&b.config.SurgeMultiplier>1?'HORIZON SURGE':b.age<3?'BOSS INBOUND - HOLD THE FINISH':r.now<(b.reservesNoticeUntil||0)?'REINFORCEMENTS INBOUND':b.config.Reserves.length&&!b.reservesQueued?'REINFORCEMENTS AT 50% HP':'DESTROY BEFORE IT REACHES THE FINISH';
   const urgent=/IMMINENT|SUMMON|CASTING|SHIELD|INBOUND/.test(r.bossHint.text);r.bossHint.style.fontSize=font(10,8);r.bossHint.style.fill=urgent?0xffb08a:0xc0c4dc;r.bossHint.alpha=urgent?.75+.25*Math.sin(r.realAge*8):1;r.bossHint.anchor.set(0,.5);r.bossHint.position.set(bx,by+bh+12*s);
   const ba=F.burstAge<1.2?1:Math.max(0,1-(F.burstAge-1.2)/.4);r.bossBurst.visible=F.burst>0&&ba>0&&scene.__hitNumbers?.enabled!==false;r.bossBurst.text='-'+Math.round(F.burst);r.bossBurst.style.fontSize=font(14,10);r.bossBurst.anchor.set(1,.5);r.bossBurst.style.fill=jack?0xffb4a0:0xe6d2ff;r.bossBurst.alpha=ba;r.bossBurst.scale.set(1+.35*Math.max(0,1-F.burstAge*6));r.bossBurst.position.set(bx+bw,y-15*s);
   // No text may overlap (user, 2026-12-10). Widths are measured after translation: the name shrinks to leave room for the
   // running damage counter (reserved at its largest pop scale); the subtitle takes what the hint leaves, shrinks, and hides
   // rather than touch it; the HP readout shrinks to the bar.
   const fit=(t,max,size,min)=>{t.style.fontSize=size;while(t.width>max&&t.style.fontSize>min)t.style.fontSize=Math.max(min,t.style.fontSize-.5);return t.width<=max+.5;},gap=14*s;
   const burstRoom=r.bossBurst.visible?r.bossBurst.width/r.bossBurst.scale.x*1.4+gap:0;fit(r.bossName,bw-burstRoom,font(16,11),font(10,7));
   fit(r.bossHint,bw*.62,font(10,8),font(8,6));r.bossSub.visible=fit(r.bossSub,bw-r.bossHint.width-gap,font(9,7),font(7,6));
   fit(r.bossHealth,bw-8*s,font(10,8),font(8,6));
   r.bossPortrait.position.set(ox,oy);r.bossPortrait.scale.set(orad*2.15/r.bossPortrait.texture.height);r.bossPortrait.tint=F.flash>.3?0xffc4c4:0xffffff;r.bossMask.clear().beginFill(0xffffff).drawCircle(ox,oy,orad).endFill();r.bossPortrait.mask=r.bossMask;r.bossUI.addChild(r.bossPortrait);
  }
  const allowed=[];
  if(r.result.visible){
   r.resultAge+=real;r.result.alpha=Math.min(1,r.resultAge/.4);r.resultShade.clear().beginFill(0x050719,.78).drawRect(0,0,W,H).endFill();
   const next=C.config.Levels[level.Index],last=level.Id==='5-5',chapterEnd=level.Id==='1-5'||!!level.Boss,closing=C.config.Chapters[level.Chapter-1]?.Name||'',tr=t=>game.__i18n?.tr(t)||t;
   r.resultTitle.text=last?'THE LAST STARLIGHT':chapterEnd?'CHAPTER 0'+level.Chapter+' COMPLETE':'MISSION COMPLETE';
   r.resultInfo.text=chapterEnd?['EMBERFALL','TIDELANDS','AETHERGROVE','FROSTVOID','CELESTIAL NEXUS'][level.Chapter-1]:level.Id+'  /  '+tr(level.Name);
   r.resultProgress.text=last?'Some promises bloom, even after the last goodbye.':chapterEnd?'TO BE CONTINUED...':sv.get('Lives').getAsNumber()+' LIVES REMAINING  /  '+C.visibleLevels().filter(l=>C.save.Completed[l.Id]).length+' OF '+C.visibleLevels().length+' MISSIONS COMPLETE';
   r.resultButtons[0].text.text=chapterEnd?'RETURN TO CHAPTERS':'NEXT STAGE';
   r.nextStageInfo.text=next?chapterEnd?tr(['CHAPTER 2 — TIDELANDS','CHAPTER 3 — AETHERGROVE','CHAPTER 4 — FROSTVOID','CHAPTER 5 — CELESTIAL NEXUS'][level.Chapter-1]):next.Id+' · '+tr(next.Name):'';
   const type=game.__typography,headingWidth=Math.min(W-32/display,640*s),column=Math.min(W-36/display,Math.max(330*s,258/display));
   const gap=Math.max(10*s,8/display),bh=Math.max(56*s,44/display);
   const headings=[[r.resultTitle,'screen'],[r.resultInfo,'card'],[r.resultProgress,'caption']];
   const metrics=headings.map(([t,role])=>type.fit(t,role,{width:headingWidth,scale:s,display,rows:2}));
   for(const [i,b] of r.resultButtons.entries()){
    b.visible=i!==0||!!next&&C.chapterVisible(next.Chapter);
    b.enabled=i!==0||C.available(next?.Id);
    if(b.visible)allowed.push(b);
   }
   const height=metrics.reduce((sum,m)=>sum+m.height,0)+gap*(headings.length+allowed.length)+allowed.length*bh;
   let y=Math.max(12/display,(H-height)/2);
   for(const [i,[t]] of headings.entries()){t.position.set(W/2,y+metrics[i].height/2);y+=metrics[i].height+gap;}
   y+=gap;
   for(const b of allowed){r.place(b,W/2,y+bh/2,column,bh,font(16,11));y+=bh+gap;}
   r.nextStageInfo.visible=!!next;
   type.fit(r.nextStageInfo,'caption',{width:column-24,height:bh/2,display,scale:s,rows:2});
   r.nextStageInfo.position.set(0,bh*.2);
   if(next)r.resultButtons[0].text.position.y=-bh*.18;
  }
  if(level.Prologue&&scene.__prologue)scene.__prologue.after(real,dt);
  const action=r.input(r.transition?[]:allowed);for(const b of r.resultButtons)r.paint(b,r.hover===b.id);
  if(action==='levels')r.leave(C.config.LevelsScene);else if(action==='menu')r.leave(C.config.MenuScene);else if(action==='nextmission'){
   if(level.Boss){C.chapter=level.Chapter+1;C.selected=C.chapter+'-1';r.leave(C.config.LevelsScene);}
   else r.leave(C.config.GameplayScene,C.config.Levels[level.Index].Id);
  }
  if(r.transition){r.transition.age+=real;r.root.alpha=Math.max(0,1-r.transition.age/.3);if(r.transition.age>=.3&&!r.transition.requested){r.transition.requested=true;gdjs.evtTools.runtimeScene.replaceScene(scene,r.transition.target,false);}}
  r.before();
 };
 r.dispose=()=>{if(r.disposed)return;r.disposed=true;if(r.transition)game.__starfallMenuAudioReady=!!scene.__audio?.unlocked;r.bossRing.destroy();destroyUI();};
}
r.before();
