// Prismatic Sovereign (Solar Prism 5-2 + Solar Prism 2-5 Fusion): the continuous-beam kit "prism".
// The native Fusion owner, rig, evolution tiers, materialization and selling stay in fusion-evolution-runtime.js.
// fusion-evolution-combat.js hands each rig whose Kit is "prism" to pf.tick on the scaled Fusion clock and calls
// pf.render / pf.reset from its render and reset hooks. Damage is applied on fixed 0.1 s ticks (independent of
// frame rate) through the Solar Prism Health adapter, so armor costs per second of contact and Armor Sear applies.
// Visuals reuse the Solar Prism beam textures (preloaded by SolarPrismArtSource): no projectiles, one strip set per tower.
const scene = runtimeScene;
if (scene.__prismFusion) return;
const D2R = Math.PI/180, clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v)), wrap = a => ((a%360)+540)%360-180;
const pf = scene.__prismFusion = {visuals: new Map(), firing: 0, disposed: false,
 metrics: {ticks: 0, damage: 0, chainHits: 0, beamStarts: 0, beamStops: 0, retargets: 0, coronations: 0, peakChains: 0, maxTicksInStep: 0}};
const point = e => [e.getCenterXInScene(), e.getCenterYInScene()];
const beamState = state => state.pf || (state.pf = {phase: 'Idle', target: null, targetId: 0, charge: 0, held: 0, acc: 0, chains: [],
 coronaClock: 0, coronaUntil: -1, fade: null, searedId: 0, beam: null});

function end(state, b) {
 const ev = scene.__fusionEvolution;
 if (b.phase === 'Firing') {
  pf.metrics.beamStops++;
  ev?.sound(state.id, 'sovereign_beam_stop', 'fire');
  if (b.beam) b.fade = {age: 0, beam: b.beam};
 }
 Object.assign(b, {phase: 'Idle', held: 0, chains: [], coronaClock: 0, coronaUntil: -1, beam: null, acc: 0});
}

function chainFrom(b, s, enemies, count, nb) {
 // Refraction hops from the primary target to the nearest unvisited enemy within ChainReach of the previous link.
 // Current links are kept while still valid so the chain does not flicker between equal candidates.
 const used = new Set([b.targetId]), links = [];
 let [px, py] = point(b.target);
 const keep = b.chains.filter(e => nb.alive(e));
 for (let i = 0; i < count; i++) {
  let pick = keep[i] && !used.has(keep[i].getUniqueId()) && Math.hypot(...point(keep[i]).map((v, k) => v-[px, py][k])) <= s.ChainReach ? keep[i] : null;
  if (!pick) {
   let best = s.ChainReach;
   for (const e of enemies) {
    if (used.has(e.getUniqueId()) || !nb.alive(e)) continue;
    const d = Math.hypot(e.getCenterXInScene()-px, e.getCenterYInScene()-py);
    if (d <= best) { best = d; pick = e; }
   }
  }
  if (!pick) break;
  used.add(pick.getUniqueId());
  links.push(pick);
  [px, py] = point(pick);
 }
 return links;
}

pf.tick = (state, dt, enemies) => {
 const ev = scene.__fusionEvolution, sp = scene.__solarPrism, nb = scene.__nebulaBloom;
 if (pf.disposed || !ev || !sp || !nb || dt <= 0) return;
 const s = state.stats, b = beamState(state), tower = state.tower, vars = tower.getVariables();
 const [x, y] = scene.__freePlacement.center(tower);
 const reach = e => Math.hypot(e.getCenterXInScene()-x, e.getCenterYInScene()-y) <= s.AttackRange;
 // Targeting: FIRST (furthest along the route), sticky while alive and in range.
 if (!(b.target && b.target.getUniqueId() === b.targetId && nb.alive(b.target) && reach(b.target))) {
  const progress = sp.progressFn();
  let best = null, lead = -Infinity;
  for (const e of enemies) {
   if (!nb.alive(e) || !reach(e)) continue;
   const p = progress(e);
   if (p > lead) { lead = p; best = e; }
  }
  if (best && b.phase === 'Firing') {           // quick hop: short recharge, ramp resets on a new target
   b.phase = 'Charging'; b.charge = s.HopChargeSeconds; b.hop = true; b.held = 0; pf.metrics.retargets++;
  } else if (!best && b.phase !== 'Idle') end(state, b);
  b.target = best; b.targetId = best?.getUniqueId() || 0; b.chains = [];
  vars.get('TargetId').setNumber(b.targetId);
 }
 const t = b.target;
 let aligned = false;
 if (t) {
  const [tx, ty] = point(t), wanted = Math.atan2(ty-y, tx-x)/D2R, cap = s.AimDegreesPerSecond*dt;
  state.facing = wrap(state.facing+clamp(wrap(wanted-state.facing), -cap, cap));
  vars.get('TurretFacing').setNumber(state.facing);
  aligned = Math.abs(wrap(wanted-state.facing)) <= ev.rules.FireToleranceDegrees;
 }
 if (t && b.phase === 'Idle') {
  b.phase = 'Charging'; b.charge = s.Windup; b.hop = false;
  ev.sound(state.id, 'sovereign_charge', 'charge');
 }
 if (b.phase === 'Charging' && aligned) {
  b.charge -= dt;
  if (b.charge <= 0) {
   b.phase = 'Firing'; b.acc = 0;
   if (!b.hop) { pf.metrics.beamStarts++; ev.sound(state.id, 'sovereign_beam_start', 'fire'); }
  }
 }
 if (b.phase === 'Firing' && t) {
  b.held += dt;
  if (s.CoronationEvery) {
   b.coronaClock += dt;
   if (b.coronaClock >= s.CoronationEvery) {
    b.coronaClock = 0; b.coronaUntil = ev.time+s.CoronationSeconds; pf.metrics.coronations++;
    ev.sound(state.id, 'sovereign_coronation');
    ev.fx(state.id, 'Coronation', 0, 0, {attached: state, alpha: .85});
   }
  }
  b.acc = Math.min(b.acc+dt, s.TickSeconds*s.MaxTicksPerStep);
  let ticks = 0;
  while (b.acc >= s.TickSeconds-1e-9 && nb.alive(t)) {
   b.acc -= s.TickSeconds; ticks++;
   const corona = ev.time < b.coronaUntil, ramp = Math.min(s.RampMax, s.RampPerSecond*b.held), surge = corona ? s.CoronationMultiplier : 1;
   const h = t.getBehavior('Health');
   if (s.ArmorSear > 0 && h.FlatDamageReduction() > 0 && b.searedId !== b.targetId) { b.searedId = b.targetId; ev.sound(state.id, 'sovereign_sear', 'impact'); }
   let dealt = sp.deal(tower, t, s.Damage*(1+ramp)*surge, s.ArmorSear);
   const before = new Set(b.chains.map(e => e.getUniqueId()));
   b.chains = chainFrom(b, s, enemies, s.Chains+(corona ? s.CoronationChains || 0 : 0), nb);
   if (b.chains.some(e => !before.has(e.getUniqueId()))) ev.sound(state.id, 'sovereign_refract', 'impact');
   for (const e of b.chains) { dealt += sp.deal(tower, e, s.Damage*s.ChainRatio*surge, s.ArmorSear); pf.metrics.chainHits++; }
   pf.metrics.peakChains = Math.max(pf.metrics.peakChains, b.chains.length);
   vars.get('DamageDealt').add(dealt); pf.metrics.damage += dealt;
   vars.get('RampBonus').setNumber(Math.round(ramp*100));
  }
  pf.metrics.ticks += ticks; pf.metrics.maxTicksInStep = Math.max(pf.metrics.maxTicksInStep, ticks);
  if (!nb.alive(t)) { b.target = null; b.targetId = 0; }  // next step picks a new target (quick hop) or ends the beam
 }
 ev.motion(state, b.phase === 'Firing' ? 'Firing' : b.phase === 'Charging' ? 'Charge' : t ? 'AimReady' : 'Idle');
};

function visualsFor(state) {
 const sp = scene.__solarPrism;
 let v = pf.visuals.get(state.uid);
 if (v) return v;
 const fx = new PIXI.Container();
 fx.zIndex = 15002; fx.interactive = false; fx.interactiveChildren = false;
 scene.getLayer('').getRenderer().getRendererObject().addChild(fx);
 const spr = name => sp.sprite(sp.effect(name), fx, true);
 v = {fx, glow: sp.strip('SP_BeamGlow', fx), core: sp.strip('SP_BeamCore', fx), over: sp.strip('SP_BeamOvercharge', fx),
      chains: Array.from({length: 6}, () => ({beam: sp.strip('SP_BeamRefract', fx), hit: spr('SP_ImpactFlare')})),
      lenses: [spr('SP_MuzzleFlare'), spr('SP_MuzzleFlare')], muzzle: spr('SP_MuzzleFlare'), impact: spr('SP_ImpactFlare'),
      sear: spr('SP_SearEmbers'), charge: spr('SP_ChargeOrb')};
 for (const g of v.chains) g.beam.tint = 0xd2bcff;
 pf.visuals.set(state.uid, v);
 return v;
}

function hide(v) {
 for (const o of [v.glow, v.core, v.over, v.muzzle, v.impact, v.sear, v.charge, ...v.lenses]) o.visible = false;
 for (const g of v.chains) g.beam.visible = g.hit.visible = false;
}

pf.render = () => {
 const ev = scene.__fusionEvolution, sp = scene.__solarPrism, nb = scene.__nebulaBloom;
 if (pf.disposed || !ev || !sp || !nb) return;
 for (const [uid, v] of pf.visuals) if (ev.rigs.get(uid)?.stats.Kit !== 'prism') { v.fx.destroy({children: true}); pf.visuals.delete(uid); }
 const T = ev.time;
 const frameSeconds = scene.getTimeManager().getElapsedTime()/1000;
 let firing = 0;
 for (const state of ev.rigs.values()) {
  if (state.stats.Kit !== 'prism') continue;
  const s = state.stats, b = beamState(state), v = visualsFor(state), beam = s.Beam;
  v.fx.visible = !state.tower.isHidden();
  const motion = state.motion, frame = ev.frameAt(state.art.clips[motion], T-state.motionAt);
  const [ex, ey] = ev.muzzle(state, 0, motion, frame);
  const charge = b.phase === 'Charging' ? 1-Math.max(0, b.charge)/Math.max(.01, b.hop ? s.HopChargeSeconds : s.Windup) : 0;
  sp.place(v.charge, ex, ey, (30+30*charge)*(1+.08*Math.sin(T*24)), charge*.95, T*3);
  const t = b.target;
  if (b.phase === 'Firing' && t && nb.alive(t)) {
   firing++;
   const [tx, ty] = point(t), corona = T < b.coronaUntil, ramp = s.RampMax > 0 ? Math.min(1, s.RampPerSecond*b.held/s.RampMax) : 0;
   const flick = .88+.12*Math.sin(T*37)+.06*Math.sin(T*13), w = beam.CoreWidth*(1+.35*ramp+(corona ? .5 : 0));
   b.beam = {ex, ey, tx, ty, w, corona, links: []};
   sp.drawStrip(v.glow, ex, ey, tx, ty, beam.GlowWidth*(1+.4*ramp+(corona ? .45 : 0)), .58*flick);
   sp.drawStrip(corona ? v.over : v.core, ex, ey, tx, ty, w, flick);
   (corona ? v.core : v.over).visible = false;
   sp.place(v.muzzle, ex, ey, (38+16*ramp+(corona ? 18 : 0))*flick, .92, T*1.7);
   sp.place(v.impact, tx, ty, (34+18*ramp+(corona ? 20 : 0))*flick, .92, -T*2.3);
   sp.place(v.sear, tx, ty, 42+10*Math.sin(T*9), s.ArmorSear > 0 && t.getBehavior('Health').FlatDamageReduction() > 0 ? .85 : 0, T*.8);
   let [px, py] = [tx, ty];
   v.chains.forEach((g, i) => {
    const e = b.chains[i];
    if (!e || !nb.alive(e)) { g.beam.visible = g.hit.visible = false; return; }
    const [cx, cy] = point(e);
    sp.drawStrip(g.beam, px, py, cx, cy, beam.ChainWidth*(corona ? 1.4 : 1), .9*flick);
    sp.place(g.hit, cx, cy, 22*flick, .85, T*2);
    b.beam.links.push([px, py, cx, cy]);
    [px, py] = [cx, cy];
   });
   const lit = b.chains.length > 0;
   v.lenses.forEach((o, i) => { const [lx, ly] = ev.muzzle(state, i+1, motion, frame); sp.place(o, lx, ly, 18*flick, lit ? .8 : 0, -T*2); });
  } else {
   // Smooth termination: the last beam and its refractions thin and fade; damage stopped on the tick that ended it.
   const f = b.fade, p = f ? f.age/s.EndFadeSeconds : 1, last = f?.beam;
   hide(v);
   sp.place(v.charge, ex, ey, (30+30*charge)*(1+.08*Math.sin(T*24)), charge*.95, T*3);
   if (f && last && p < 1) {
    const a = (1-p)*(1-p);
    sp.drawStrip(v.glow, last.ex, last.ey, last.tx, last.ty, beam.GlowWidth*(1-p*.6), .5*a);
    sp.drawStrip(last.corona ? v.over : v.core, last.ex, last.ey, last.tx, last.ty, last.w*(1-p*.8), a);
    sp.place(v.impact, last.tx, last.ty, 34*(1-p), a);
    last.links.forEach((q, i) => sp.drawStrip(v.chains[i].beam, ...q, beam.ChainWidth*(1-p), a));
    if (!f.puffed) { f.puffed = true; sp.burst('SP_Dissipate', last.tx, last.ty, 18, 72, .35, .7); }
   }
   if (f) { f.age += frameSeconds; if (p >= 1) b.fade = null; }
  }
 }
 pf.firing = firing;
};

pf.reset = () => {
 const ev = scene.__fusionEvolution;
 for (const state of ev?.rigs.values() || []) if (state.pf) Object.assign(state.pf, {phase: 'Idle', target: null, targetId: 0, chains: [], fade: null, beam: null, held: 0, acc: 0});
 for (const v of pf.visuals.values()) hide(v);
 pf.firing = 0;
};
pf.dispose = () => {
 if (pf.disposed) return;
 pf.disposed = true; pf.firing = 0;
 for (const v of pf.visuals.values()) v.fx.destroy({children: true});
 pf.visuals.clear();
};
if (!gdjs.__prismFusionCleanup) {
 gdjs.__prismFusionCleanup = true;
 gdjs.callbacksRuntimeSceneUnloading.push(s => s.__prismFusion?.dispose());
}
