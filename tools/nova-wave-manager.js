// WAVE MANAGER (scene.__waveManager). The newest wave lives in queue / index / elapsed. When the next wave is called while
// it is still being fought it moves to `earlier` with its own queue, clock, interval and reward, and keeps spawning.
// A wave is resolved once: every spawn is out and none of its enemies is left (state.settle, after combat).
const sv = runtimeScene.getVariables();
const num = n => sv.get(n).getAsNumber();
const yes = n => sv.get(n).getAsBoolean();
const enemies = runtimeScene.getObjects("Enemy");
const dt = gdjs.evtTools.runtimeScene.getElapsedTimeInSeconds(runtimeScene);
const mission=runtimeScene.__campaignRun,control=runtimeScene.__waveControl;
if(mission)sv.get('MaximumWave').setNumber(mission.level.Waves.length);
const auto = control.auto;
const intermission=control.config.AutoDelay;
control.cooldown=Math.max(0,control.cooldown-dt/Math.max(.001,runtimeScene.getTimeManager().getTimeScale()));
let state = runtimeScene.__waveManager;
if (!state) {
  state = runtimeScene.__waveManager = { queue: [], index: 0, elapsed: 0, wait: intermission, earlier: [], done: false, completed: [], spawning: null };
  state.pending = () => state.earlier.reduce((n, r) => n + r.queue.length - r.index, Math.max(0, state.queue.length - state.index));
  // An enemy belongs to the wave that spawned it. Boss summons arrive without a tag and join the newest wave.
  state.tag = (enemy, id) => { enemy.__wave = { id, uid: enemy.getUniqueId() }; return id; };
  state.waveOf = enemy => enemy.__wave?.uid === enemy.getUniqueId() ? enemy.__wave.id : state.tag(enemy, num("Wave"));
  state.settle = () => {
    if (!yes("WaveActive")) return;
    const left = new Map();
    for (const enemy of runtimeScene.getObjects("Enemy")) { const id = state.waveOf(enemy); left.set(id, (left.get(id) || 0) + 1); }
    state.left = left;
    // With a single wave the native reward and victory events do all the work.
    if (!state.earlier.length && !state.done || yes("GameOver") || num("Lives") <= 0) return;
    const wave = num("Wave"), complete = (id, reward) => { sv.get("Money").add(reward); state.completed.push(id); };
    state.earlier = state.earlier.filter(r => {
      if (r.index < r.queue.length || left.get(r.id)) return true;
      complete(r.id, r.reward); return false;
    });
    if (state.earlier.length && !state.done && state.index >= state.queue.length && !left.get(wave)) { complete(wave, num("WaveCompletionReward")); state.done = true; }
    // LastRewardedWave: everything up to this wave is finished, whatever order the waves were resolved in.
    const cleared = state.earlier.length ? state.earlier[0].id - 1 : state.done ? wave : wave - 1;
    if (cleared > num("LastRewardedWave")) sv.get("LastRewardedWave").setNumber(cleared);
    sv.get("EnemiesToSpawn").setNumber(state.pending());
  };
}
if (!num("Wave")) { state.earlier = []; state.done = false; }
const message = runtimeScene.getObjects("MessageText")[0];
const idle = !yes("WaveActive") && num("EnemiesToSpawn") === 0 && enemies.every(e=>e.__devDummy===e.getUniqueId()) && state.pending() === 0;
if (!auto || !idle) state.wait = intermission;
else if (num("Wave") > 0 && num("Wave") < num("MaximumWave") && !yes("GameOver")) {
  state.wait = Math.max(0, state.wait - dt);
  message.setString("Wave " + num("Wave") + " Complete\nNext Wave\n" + Math.ceil(state.wait)); message.hide(false);
}
if (idle && !auto && num("Wave") > 0 && !yes("GameOver")) { message.setString("Wave " + num("Wave") + " Complete! Press PLAY"); message.hide(false); }
sv.get("IntermissionRemaining").setNumber(state.wait);
const listening = !yes("IndexBlocksInput") && !yes('DevGoldInputFocused'), requested = listening && yes("PlayWaveRequested");
const manual = requested || listening && gdjs.evtTools.input.wasKeyJustPressed(runtimeScene, "Space");
const open = !yes("GameOver") && num("Lives") > 0 && num("Wave") < num("MaximumWave") && (!mission||mission.canStart(num('Wave')+1));
const called = !idle && requested && open && control.state().id === 'next' && control.state().enabled;
if (called || open && idle && (manual || mission?.pendingWave || (auto && num("Wave") > 0 && state.wait <= 0))) {
  runtimeScene.__devCheats?.clearDummies();
  if (called) {
    control.stats.called++;
    if (!state.done) state.earlier.push({ id: num("Wave"), queue: state.queue, index: state.index, elapsed: state.elapsed, interval: num("SpawnInterval"), reward: num("WaveCompletionReward") });
  }
  control.cooldown = control.config.CallCooldown;
  const wave = num("Wave") + 1;
  const config=sv.get('NovaWispConfig').toJSObject();
  const generated=mission?mission.wavePlan(wave):runtimeScene.__goldBudget.generate(wave);
  runtimeScene.__goldBudget.generations++;
  state.queue=generated.queue;state.index=0;state.elapsed=0;state.wait=intermission;state.composition=generated;state.done=false;
  if(mission)mission.pendingWave=false;
  sv.get('WaveBudget').setNumber(generated.budget);sv.get('WaveBudgetSpent').setNumber(generated.spent);sv.get('WaveBudgetUnused').setNumber(generated.unused);
  sv.get('WaveEnemyCount').setNumber(generated.queue.length);sv.get('WaveIsMilestone').setBoolean(generated.milestone);
  const pacing=sv.get('WavePacing').toJSObject();
  const interval=mission?mission.level.Waves[wave-1].SpawnInterval:Math.max(pacing.MinimumInterval,config.SpawnInterval-Math.max(0,wave-pacing.SpeedUpAfterWave)*pacing.IntervalReductionPerWave);
  if(mission)sv.get('WaveCompletionReward').setNumber(mission.level.Waves[wave-1].CompletionGold??0);
  sv.get("Wave").setNumber(wave);sv.get("SpawnInterval").setNumber(interval);
  sv.get("EnemiesToSpawn").setNumber(state.pending());sv.get("WaveActive").setBoolean(true);message.hide();
  control.sync();
}
