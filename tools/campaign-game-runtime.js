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
 r.result=new PIXI.Container();u.root.addChild(r.result);r.resultShade=new PIXI.Graphics();r.result.addChild(r.resultShade);r.resultTitle=u.text('',33,0xf0e1b3,true,r.result);r.resultInfo=u.text('',15,0xbdcce1,false,r.result);r.resultProgress=u.text('',12,0xc8ba94,false,r.result);r.resultButtons=[u.button('nextmission','NEXT MISSION',r.result),u.button('levels','RETURN TO LEVELS',r.result),u.button('menu','MAIN MENU',r.result)];
 r.bossUI=new PIXI.Container();u.root.addChild(r.bossUI);r.bossPanel=new PIXI.Graphics();r.bossUI.addChild(r.bossPanel);r.bossName=u.text('',14,0xe9cb97,true,r.bossUI);r.bossHealth=u.text('',10,0xcdd6ed,false,r.bossUI);r.bossHint=u.text('',11,0xc0c4dc,false,r.bossUI);r.bossRing=new PIXI.Graphics();r.bossRing.zIndex=11980;scene.getLayer('').getRenderer().getRendererObject().addChild(r.bossRing);
 r.rewardFor=(type,boss=false)=>boss?chapter.Boss.Reward:level.EnemyRewards?.[type]??sv.get('EnemyTypes').getChild(type).getChild('Reward').getAsNumber();
 r.wavePlan=wave=>{
  const spec=level.Waves[wave-1];if(!spec)throw Error('Campaign wave outside mission configuration');const queue=[];for(const [type,count]of Object.entries(spec.Enemies))for(let i=0;i<count;i++)queue.push(type);
  let seed=level.Index*777+wave;for(let i=queue.length-1;i>0;i--){seed=(Math.imul(seed,1664525)+1013904223)>>>0;const j=seed%(i+1);[queue[i],queue[j]]=[queue[j],queue[i]];}
  if(spec.EliteSpawnSlots){
   const ordinary=queue.filter(type=>type!=='VoidGolem');
   for(const slot of spec.EliteSpawnSlots)ordinary.splice(slot-1,0,'VoidGolem');
   queue.splice(0,queue.length,...ordinary);
  }
  if(spec.Boss)queue.unshift('VoidGolem');r.started.add(wave);const budget=queue.reduce((n,t,i)=>n+r.rewardFor(t,spec.Boss&&i===0),0);return{wave,queue,budget,spent:budget,unused:0,milestone:spec.Boss||wave%5===0,bossIndex:spec.Boss?0:-1,campaign:true,expectedIncome:spec.ExpectedGold};
 };
 // The Prologue owns its training waves (tools/prologue-runtime.js); the native wave manager never starts one there.
 r.canStart=wave=>!level.Prologue;
 r.spawned=(enemy,type,index)=>{
  const spec=level.Waves[sv.get('Wave').getAsNumber()-1];if(!spec)return;const v=enemy.getVariables(),health=enemy.getBehavior('Health'),stats=sv.get('EnemyTypes').getChild(type).toJSObject();
  const isBoss=spec.Boss&&index===0,hp=Math.ceil(stats.HP*spec.HealthScale);
  v.get('GoldReward').setNumber(r.rewardFor(type,isBoss));v.get('CampaignBoss').setBoolean(isBoss);
  health.SetMaxHealth(hp);health.SetHealth(hp);v.get('MoveSpeed').setNumber(stats.Speed*spec.SpeedScale);for(const key of ['__novaState','__houndState','__voidCommonState','__golemState'])if(enemy[key])enemy[key].lastHP=hp;
  if(!isBoss)return;
  const boss=chapter.Boss;health.SetMaxHealth(boss.HP);health.SetHealth(boss.HP);health.SetFlatDamageReduction(boss.Armor);v.get('MoveSpeed').setNumber(boss.Speed);v.get('EnemyName').setString(boss.Name);v.get('BaseArmor').setNumber(boss.Armor);v.get('Armor').setNumber(boss.Armor);
  const rec=scene.__voidGolem.fort.members.get(enemy.getUniqueId());if(rec){rec.baseArmor=boss.Armor;scene.__voidGolem.fort.armor(rec);}const state=enemy.__golemState;state.lastHP=boss.HP;state.nextCast=scene.__voidGolem.frameTime+boss.CastCooldown;
  r.boss={id:enemy.getUniqueId(),enemy,config:boss,shieldUntil:0,surgeUntil:0,castCount:0,releaseCount:0,reservesQueued:false,age:0};
  const cleanup=()=>{if(!health.IsDead()&&v.get('PathFinished').getAsBoolean()){r.bossEscaped=true;sv.get('Lives').setNumber(0);}enemy.unregisterDestroyCallback(cleanup);};enemy.registerDestroyCallback(cleanup);
  // Existing milestone-wave audio introduces the encounter once.
  if(!r.bossPortrait){r.bossPortrait=new PIXI.Sprite(scene.__voidGolem.texture('Down','Idle',0));r.bossPortrait.anchor.set(.5);r.bossUI.addChild(r.bossPortrait);}
 };
 r.defeated=enemy=>{r.killCount++;if(enemy.getUniqueId()===r.boss?.id&&enemy.getVariables().get('CampaignBoss').getAsBoolean())r.bossKilled=true;};
 r.validVictory=()=>sv.get('GameOver').getAsBoolean()&&sv.get('Lives').getAsNumber()>0&&sv.get('Wave').getAsNumber()>=level.Waves.length&&sv.get('LastRewardedWave').getAsNumber()>=level.Waves.length&&r.started.size===level.Waves.length&&!scene.getObjects('Enemy').length&&scene.__waveManager?.index>=scene.__waveManager?.queue.length&&(!level.Boss||r.bossKilled)&&!r.bossEscaped;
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
  const b=r.boss;r.bossRing.clear();if(!b||b.enemy.getUniqueId()!==b.id)return;const e=b.enemy,h=e.getBehavior('Health'),state=e.__golemState,c=b.config;if(h.IsDead()||!scene.getObjects('Enemy').includes(e)){if(h.IsDead())r.bossKilled=true;return;}
  b.age+=dt;if(state.castCount>b.castCount){b.castCount=state.castCount;state.nextCast=state.castStart+c.CastCooldown;}
  if(state.releaseCount>b.releaseCount){b.releaseCount=state.releaseCount;b.shieldUntil=r.now+c.ShieldSeconds;b.surgeUntil=r.now+c.SurgeSeconds;}
  h.SetPercentDamageReduction(r.now<b.shieldUntil?c.ShieldPercent/100:0);e.getVariables().get('MoveSpeed').setNumber(c.Speed*(r.now<b.surgeUntil?c.SurgeMultiplier:1));
  if(!b.reservesQueued&&c.Reserves.length&&h.Health()/h.MaxHealth()<=c.ReserveThreshold){b.reservesQueued=true;b.reservesNoticeUntil=r.now+3;const m=scene.__waveManager,price=c.Reserves.reduce((n,t)=>n+r.rewardFor(t),0);m.queue.push(...c.Reserves);m.elapsed=0;m.composition.budget+=price;m.composition.spent+=price;sv.get('WaveBudget').add(price);sv.get('WaveBudgetSpent').add(price);sv.get('EnemiesToSpawn').setNumber(m.queue.length-m.index);sv.get('WaveSpawningFinished').setBoolean(false);sv.get('WaveEnemyCount').add(c.Reserves.length);}
  if(state.casting||r.now<b.shieldUntil||b.age<1.3){const x=e.getCenterXInScene(),y=e.getCenterYInScene(),entrance=b.age<1.3;r.bossRing.lineStyle(2,state.casting?0xd4a3ed:0x91cce4,entrance?1-b.age/1.3:.75).beginFill(0x8d6bc9,.05).drawCircle(x,y,entrance?30+75*b.age/1.3:state.casting?100:74).endFill();}
 };
 r.after=()=>{
  if(r.disposed)return;const time=scene.getTimeManager(),dt=Math.min(.2,Math.max(0,time.getElapsedTime()/1000)),real=time.getTimeScale()>0?dt/time.getTimeScale():0;r.realAge+=real;
  if(r.bossEscaped){sv.get('Lives').setNumber(0);scene.getObjects('LivesText')[0]?.setString('0');}
  if(sv.get('CampaignCombatPaused').getAsBoolean()){scene.getObjects('MoneyText')[0]?.setString(String(sv.get('Money').getAsNumber()));scene.getObjects('LivesText')[0]?.setString(String(sv.get('Lives').getAsNumber()));}
  if(sv.get('DefeatActive').getAsBoolean()){r.bossUI.visible=false;r.result.visible=false;r.bossRing.clear();return;}
  if(!sv.get('CampaignCombatPaused').getAsBoolean()){r.now+=dt;r.bossTick(dt);}
  if(!level.Prologue&&!r.finished&&r.validVictory()){r.finished=true;if(!['1-1','1-2'].includes(level.Id))C.complete(r);scene.__fusion?.finish();scene.__freePlacement?.stop();sv.get('SelectedTower').setNumber(0);sv.get('IndexOpen').setBoolean(false);for(const o of scene.getObjects('MessageText'))o.hide();r.before();}
  const {W,H,s,display}=r.screen(),font=(n,min=9)=>Math.max(n*s,min/display),layer=scene.getLayer('CampaignUI');layer.show(true);layer.setCameraZoom(1);layer.setCameraX(W/2);layer.setCameraY(H/2);
  r.bossUI.visible=!!r.boss&&!r.bossKilled&&!r.finished&&r.boss.enemy.getUniqueId()===r.boss.id;r.result.visible=r.finished&&!scene.__missionStory?.holding?.();
  if(r.bossUI.visible){const b=r.boss,e=b.enemy,h=e.getBehavior('Health'),mw=scene.__towerShopUI?.sidebarX||W,bw=Math.min(400*s,mw*.55),cx=mw/2,hud=scene.getObjects('HUDPanel')[0],hudBottom=hud?scene.getLayer('UI').convertInverseCoords(hud.getX(),hud.getY()+hud.getHeight(),0,[0,0])[1]:56,notices=[scene.__monsterDiscovery?.root,scene.__fusionDiscovery?.root].filter(n=>n?.visible).map(n=>n.getBounds().bottom).filter(Number.isFinite),y=Math.max(83*s,hudBottom+28*s,...notices.map(bottom=>bottom+32*s));const ratio=Math.max(0,h.Health()/h.MaxHealth());r.bossPanel.clear().lineStyle(1,0xb59c69,.75).beginFill(0x0c1025,.92).drawRoundedRect(cx-bw/2-14*s,y-24*s,bw+28*s,70*s,6*s).endFill().beginFill(0x332b47).drawRoundedRect(cx-bw/2,y+6*s,bw,9*s,3*s).endFill().beginFill(0xb59bda).drawRoundedRect(cx-bw/2,y+6*s,Math.max(1,bw*ratio),9*s,3*s).endFill();r.bossName.text=(scene.__missionStory?.bossTitle||b.config.Name).toUpperCase();r.bossName.style.fontSize=font(14,10);r.bossName.position.set(cx,y-9*s);r.bossHealth.text=Math.max(0,Math.ceil(h.Health()))+' / '+h.MaxHealth();r.bossHealth.style.fontSize=font(10,8);r.bossHealth.position.set(cx,y+11*s);r.bossHint.text=e.__golemState.casting?'VOID PULSE - CASTING':r.now<b.shieldUntil?'NEBULA SHIELD ACTIVE':r.now<b.surgeUntil&&b.config.SurgeMultiplier>1?'HORIZON SURGE':b.age<3?'BOSS INBOUND - HOLD THE FINISH':r.now<(b.reservesNoticeUntil||0)?'REINFORCEMENTS INBOUND':b.config.Reserves.length&&!b.reservesQueued?'REINFORCEMENTS AT 50% HP':'DESTROY BEFORE IT REACHES THE FINISH';r.bossHint.style.fontSize=font(10,8);r.bossHint.position.set(cx,y+31*s);r.bossPortrait.position.set(cx-bw/2-35*s,y);r.bossPortrait.scale.set(52*s/r.bossPortrait.texture.height);}
  const allowed=[];
  if(r.result.visible){
   r.resultAge+=real;r.result.alpha=Math.min(1,r.resultAge/.4);r.resultShade.clear().beginFill(0x050719,.78).drawRect(0,0,W,H).endFill();r.resultTitle.text=level.Index===C.config.Levels.length?'CAMPAIGN COMPLETE':level.Boss?'BOSS DEFEATED':'MISSION COMPLETE';r.resultTitle.position.set(W/2,H/2-133*s);r.resultTitle.style.fontSize=font(32,18);r.resultInfo.text=level.Id+'  /  '+level.Name;r.resultInfo.position.set(W/2,H/2-85*s);r.resultInfo.style.fontSize=font(16,11);r.resultProgress.text=sv.get('Lives').getAsNumber()+' LIVES REMAINING  /  '+C.visibleLevels().filter(l=>C.save.Completed[l.Id]).length+' OF '+C.visibleLevels().length+' MISSIONS COMPLETE';r.resultProgress.position.set(W/2,H/2-48*s);r.resultProgress.style.fontSize=font(12,9);r.resultButtons.forEach((b,i)=>{r.place(b,W/2,H/2+(20+72*i)*s,300*s,Math.max(48*s,28/display),font(14,10));b.visible=i!==0||level.Index<C.config.Levels.length&&C.chapterVisible(C.config.Levels[level.Index].Chapter);b.enabled=i!==0||C.available(C.config.Levels[level.Index]?.Id);if(b.visible)allowed.push(b);});
  }
  if(level.Prologue&&scene.__prologue)scene.__prologue.after(real,dt);
  const action=r.input(r.transition?[]:allowed);for(const b of r.resultButtons)r.paint(b,r.hover===b.id);
  if(action==='levels')r.leave(C.config.LevelsScene);else if(action==='menu')r.leave(C.config.MenuScene);else if(action==='nextmission')r.leave(C.config.GameplayScene,C.config.Levels[level.Index].Id);
  if(r.transition){r.transition.age+=real;r.root.alpha=Math.max(0,1-r.transition.age/.3);if(r.transition.age>=.3&&!r.transition.requested){r.transition.requested=true;gdjs.evtTools.runtimeScene.replaceScene(scene,r.transition.target,false);}}
  r.before();
 };
 r.dispose=()=>{if(r.disposed)return;r.disposed=true;if(r.transition)game.__starfallMenuAudioReady=!!scene.__audio?.unlocked;r.bossRing.destroy();destroyUI();};
}
r.before();
