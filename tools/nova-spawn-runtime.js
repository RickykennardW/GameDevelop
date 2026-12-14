const sv=runtimeScene.getVariables(), state=runtimeScene.__waveManager;
if (state && sv.get("WaveActive").getAsBoolean() && !sv.get("GameOver").getAsBoolean() && sv.get("Lives").getAsNumber()>0) {
  const newest=sv.get("Wave").getAsNumber(),dt=gdjs.evtTools.runtimeScene.getElapsedTimeInSeconds(runtimeScene);
  // Every unresolved wave keeps its own schedule (tools/nova-wave-manager.js).
  for(const wave of [...state.earlier,state]){
  const id=wave.id??newest;
  wave.elapsed += dt;
  const interval=wave.interval??sv.get("SpawnInterval").getAsNumber();
  const outpost=runtimeScene.__outpost,survival=outpost?.slots;
  let capacity=survival?outpost.L.ActiveLimit-runtimeScene.getObjects('Enemy').length:Infinity;
  while (wave.index<wave.queue.length && (survival?capacity>0&&outpost.T<outpost.L.Duration&&outpost.T>=survival[wave.index].at:wave.elapsed>=interval)) {
    if(survival){capacity--;outpost.stats.phaseSpawns[survival[wave.index].phase]++;}
    else wave.elapsed-=interval;
    // Respect the authored Nova Wisp stage list for this queue.
    const type=runtimeScene.__creatures?.spawnType(wave.queue[wave.index++])??wave.queue[wave.index-1];wave.queue[wave.index-1]=type;state.spawning=wave;
    const stats=sv.get("EnemyTypes").getChild(type).toJSObject();
    const enemy=runtimeScene.createObject("Enemy"), vars=enemy.getVariables();state.tag(enemy,id);
    vars.get("EnemyType").setString(type);vars.get("MoveSpeed").setNumber(stats.Speed);vars.get("GoldReward").setNumber(stats.Reward);
    enemy.setWidth(48);enemy.setHeight(48);enemy.setAngle(0);enemy.flipX(false);enemy.setColor("255;255;255");
    const prefix=stats.AnimationPrefix||(type==="VoidHound"?"Hound":"Nova");vars.get("EnemyName").setString(stats.Name);vars.get("Armor").setNumber(stats.Armor);vars.get("Facing").setString("Right");vars.get("MovementAnimation").setString(prefix+"Move_Right");vars.get("IdleAnimation").setString(prefix+"Idle_Right");vars.get("AnimationReferenceSpeed").setNumber(stats.Speed);
    const point=sv.get("MonsterPathPoints").getChild(0);
    enemy.setAnimationName(vars.get("MovementAnimation").getAsString()+(runtimeScene.__enemyVariant?.suffix(type)||""));
    const size=type==='VoidGolem'?runtimeScene.__voidGolem.config.LogicalSize:type==='Jack'&&runtimeScene.__jack?runtimeScene.__jack.config.LogicalSize:type==='Queen'&&runtimeScene.__queen?runtimeScene.__queen.config.LogicalSize:type==='King'&&runtimeScene.__king?runtimeScene.__king.config.LogicalSize:type==='Ace'&&runtimeScene.__ace?runtimeScene.__ace.config.LogicalSize:type==='Joker'&&runtimeScene.__joker?runtimeScene.__joker.config.LogicalSize:runtimeScene.__creatures?.config.Types[type]?.Logical||48;
    enemy.setWidth(size);enemy.setHeight(size);
    enemy.setPosition(point.getChild("X").getAsNumber()-size/2,point.getChild("Y").getAsNumber()-size/2);
    enemy.getBehavior("Health").SetMaxHealth(stats.HP);enemy.getBehavior("Health").SetHealth(stats.HP);enemy.getBehavior("Health").SetFlatDamageReduction(stats.Armor);enemy.getBehavior("Health").SetPercentDamageReduction(0);
    runtimeScene.__novaWisp.ensure(enemy);runtimeScene.__voidGolem.fort.ensure(enemy);
    runtimeScene.__campaignRun?.spawned(enemy,type,wave.index-1,id);
    runtimeScene.__monsterDiscovery?.onWaveSpawn(enemy,type);
    sv.get("EnemiesToSpawn").setNumber(state.pending());
  }
  }
  state.spawning=null;
}
