// Solar Prism hybrid Fusions: Helios Lance (Star Cannon + Solar Prism, Kit "lance") and Aurora Bloom
// (Nebula Bloom + Solar Prism, Kit "aurora"). The native Fusion owner, rig, evolution tiers, materialization and
// selling stay in fusion-evolution-runtime.js. fusion-evolution-combat.js hands each rig whose Kit is "lance" or
// "aurora" to lf.tick on the scaled Fusion clock, calls lf.step once per combat step (poison pools) and lf.render /
// lf.reset from its render and reset hooks.
//  - Helios Lance charges, then fires an instant piercing lance along its facing. Every enemy within the lance's
//    width takes full damage (Star Cannon damage path, part of the armor ignored). It aims at the angle that crosses
//    the most enemies (ties: furthest along the route). E3: every Nth lance is a wide Zenith Lance with x2 damage.
//  - Aurora Bloom holds a refracted beam on the enemy furthest along the route (fixed 0.1 s damage ticks through the
//    Solar Prism Health adapter, like Prismatic Sovereign). The beam end sweeps side to side across the target and
//    leaves poison pools (Nebula Bloom poison). E3 Aurora Veil: the beam periodically splits into side rays.
//  - Six build-specific hybrids (Sunshard Cannon, Corona Repeater, Spectrum Barrage, Prism Blight, Solarflare Bloom,
//    Halo Cataclysm): see the kit section below. Every recipe is one build of each parent (5-2 or 2-5).
// Visuals reuse the Solar Prism beam textures (preloaded by SolarPrismArtSource), tinted per tower.
const scene = runtimeScene;
if (scene.__lightFusion) return;
const D2R = Math.PI/180, clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v)), wrap = a => ((a%360)+540)%360-180;
const lf = scene.__lightFusion = {visuals: new Map(), lances: [], pools: [], shots: [], firing: 0, disposed: false, progress: null,
 metrics: {lances: 0, lanceHits: 0, peakPierce: 0, zeniths: 0, beamStarts: 0, beamStops: 0, ticks: 0, damage: 0, sweepSpan: 0,
           poolsMade: 0, poolPoisons: 0, peakPools: 0, veils: 0, veilHits: 0, maxTicksInStep: 0,
           shells: 0, shards: 0, bolts: 0, heatPeak: 0, coronaFlares: 0, spectrumBolts: 0, spectrumHits: 0, peakBeams: 0, blightTicks: 0,
           blightPoisons: 0, pods: 0, solarflares: 0, markedHits: 0, seeds: 0, halos: 0, rayHits: 0, echoes: 0}};
const KITS = new Set(['lance', 'aurora', 'shard', 'corona', 'spectrum', 'blight', 'flare', 'halo']);
const MAX_LANCES = 24, MAX_POOLS = 64;
const point = e => [e.getCenterXInScene(), e.getCenterYInScene()];
const hex = v => typeof v === 'string' ? parseInt(v, 16) : v;
let roots = null;
function layer() {
 if (roots) return roots;
 const world = scene.getLayer('').getRenderer().getRendererObject();
 roots = {ground: new PIXI.Container(), fx: new PIXI.Container()};
 roots.ground.zIndex = 93; roots.fx.zIndex = 15002;
 for (const r of Object.values(roots)) { r.interactive = false; r.interactiveChildren = false; world.addChild(r); }
 return roots;
}
lf.owns = state => KITS.has(state?.stats?.Kit);
const progressOf = () => lf.progress || (lf.progress = scene.__solarPrism.progressFn());

// ------------------------------------------------------------------ Helios Lance
function lanceHits(x, y, angle, length, width, enemies, nb) {
 const dx = Math.cos(angle), dy = Math.sin(angle), half = width/2, out = [];
 for (const e of enemies) {
  if (!nb.alive(e)) continue;
  const [ex, ey] = point(e), along = (ex-x)*dx+(ey-y)*dy;
  if (along < 0 || along > length) continue;
  if (Math.abs((ex-x)*dy-(ey-y)*dx) <= half) out.push(e);
 }
 return out;
}

function lanceAim(state, s, x, y, enemies, nb) {
 // Candidate directions point at each enemy in range; keep the one whose lance crosses the most enemies.
 const progress = progressOf(), length = s.AttackRange*s.LanceReach, width = s.LanceWidth+2*s.HitPadding;
 let best = null, score = -1, lead = -Infinity;
 for (const e of enemies) {
  if (!nb.alive(e)) continue;
  const [ex, ey] = point(e);
  if (Math.hypot(ex-x, ey-y) > s.AttackRange) continue;
  const angle = Math.atan2(ey-y, ex-x), n = lanceHits(x, y, angle, length, width, enemies, nb).length, p = progress(e);
  if (n > score || n === score && p > lead) { best = {enemy: e, angle: angle/D2R, count: n}; score = n; lead = p; }
 }
 return best;
}

function lanceTick(state, dt, enemies) {
 const ev = scene.__fusionEvolution, nb = scene.__nebulaBloom, star = scene.__starCannon;
 const s = state.stats, tower = state.tower, vars = tower.getVariables(), id = state.id;
 const L = state.lf || (state.lf = {phase: 'Idle', charge: 0, cooldown: 0, count: 0, aim: null, nextAim: 0, firedAt: -9});
 const [x, y] = scene.__freePlacement.center(tower);
 L.cooldown = Math.max(0, L.cooldown-dt);
 if (ev.time >= L.nextAim || L.aim && !nb.alive(L.aim.enemy)) { L.aim = lanceAim(state, s, x, y, enemies, nb); L.nextAim = ev.time+.1; }
 const aim = L.aim;
 vars.get('TargetId').setNumber(aim ? aim.enemy.getUniqueId() : 0);
 let aligned = false;
 if (aim) {
  const cap = s.AimDegreesPerSecond*dt;
  state.facing = wrap(state.facing+clamp(wrap(aim.angle-state.facing), -cap, cap));
  vars.get('TurretFacing').setNumber(state.facing);
  aligned = Math.abs(wrap(aim.angle-state.facing)) <= ev.rules.FireToleranceDegrees;
 }
 if (L.phase === 'Charging' && !aim) L.phase = 'Idle';
 if (L.phase === 'Idle' && aim && aligned && L.cooldown <= 0) {
  L.phase = 'Charging'; L.charge = s.Windup;
  ev.sound(id, 'helios_charge', 'charge');
 }
 if (L.phase === 'Charging') {
  L.charge -= dt;
  if (L.charge <= 0) fireLance(state, s, L, x, y, enemies, ev, nb, star);
 }
 const firing = ev.time-L.firedAt < s.LanceSeconds;
 ev.motion(state, L.phase === 'Charging' ? 'Charge' : firing ? 'Firing' : aim ? 'AimReady' : 'Idle');
}

function fireLance(state, s, L, x, y, enemies, ev, nb, star) {
 const tower = state.tower, id = state.id, zenith = !!s.ZenithEvery && L.count%s.ZenithEvery === s.ZenithEvery-1;
 const width = zenith ? s.ZenithWidth : s.LanceWidth, length = s.AttackRange*s.LanceReach, angle = state.facing*D2R;
 const hits = lanceHits(x, y, angle, length, width+2*s.HitPadding, enemies, nb);
 const raw = s.Damage*(zenith ? s.ZenithMultiplier : 1);
 let dealt = 0;
 for (const e of hits) {
  const armor = Math.max(0, e.getBehavior('Health').FlatDamageReduction());
  dealt += star.deal(tower, e, raw+armor*s.ArmorPierce);   // star.deal credits DamageDealt on the owner
 }
 L.phase = 'Idle'; L.count++; L.firedAt = ev.time; L.cooldown = Math.max(0, s.AttackInterval-s.Windup);
 lf.metrics.lances++; lf.metrics.lanceHits += hits.length; lf.metrics.damage += dealt; lf.metrics.peakPierce = Math.max(lf.metrics.peakPierce, hits.length);
 const [mx, my] = ev.muzzle(state, 0, 'Firing', 0);
 const ex = x+Math.cos(angle)*length, ey = y+Math.sin(angle)*length;
 if (lf.lances.length >= MAX_LANCES) dropLance(lf.lances[0]);
 lf.lances.push({uid: state.uid, x0: mx, y0: my, x1: ex, y1: ey, width, zenith, born: ev.time, life: s.LanceSeconds, beam: s.Beam, strips: null,
                 hits: hits.map(point)});
 ev.sound(id, zenith ? 'helios_zenith' : 'helios_lance_fire', 'fire');
 if (hits.length >= 3) ev.sound(id, 'helios_pierce', 'impact');
 if (zenith) { lf.metrics.zeniths++; ev.fx(id, 'Zenith', 0, 0, {attached: state, alpha: .85}); }
 const sp = scene.__solarPrism;
 sp.burst('SP_MuzzleFlare', mx, my, 30, zenith ? 110 : 80, .22, .95, hex(s.Beam.GlowTint), layer().fx);
 for (const [hx, hy] of lf.lances.at(-1).hits) sp.burst('SP_ImpactFlare', hx, hy, 18, zenith ? 70 : 52, .3, .9, hex(s.Beam.ZenithTint), layer().fx);
}

function dropLance(l) {
 for (const o of l.strips || []) o.destroy();
 lf.lances.splice(lf.lances.indexOf(l), 1);
}

// ------------------------------------------------------------------ Aurora Bloom
const beamState = state => state.lf || (state.lf = {phase: 'Idle', target: null, targetId: 0, charge: 0, hop: false, held: 0, acc: 0,
 veilClock: 0, veilUntil: -1, trailClock: 0, fade: null, beam: null, end: null});

function sweepEnd(b, s, x, y) {
 const [tx, ty] = point(b.target), len = Math.hypot(tx-x, ty-y) || 1;
 const off = s.SweepWidth*Math.sin(b.held*s.SweepHz*Math.PI*2);
 return [tx-(ty-y)/len*off, ty+(tx-x)/len*off, off];
}

function rayEnds(b, s, x, y, end) {
 // Aurora Veil side rays: the beam rotated +-VeilSpread around the tower, same length as the swept beam.
 const out = [], [ex, ey] = end, len = Math.hypot(ex-x, ey-y), base = Math.atan2(ey-y, ex-x);
 for (let i = 0; i < s.VeilRays; i++) {
  const a = base+(i%2 ? 1 : -1)*s.VeilSpread*D2R*(1+Math.floor(i/2));
  out.push([x+Math.cos(a)*len, y+Math.sin(a)*len]);
 }
 return out;
}

function endBeam(state, b) {
 const ev = scene.__fusionEvolution;
 if (b.phase === 'Firing') {
  lf.metrics.beamStops++;
  ev?.sound(state.id, 'aurora_beam_stop', 'fire');
  if (b.beam) b.fade = {age: 0, beam: b.beam};
 }
 // held (sweep phase), trailClock (pools), veilClock ("every 6 s of firing") and a running Veil carry across beams: at V2
 // damage a lone wave enemy dies in about 0.2 s, so resetting them would pin the sweep to one side and cancel pools and Veils.
 Object.assign(b, {phase: 'Idle', acc: 0, beam: null, end: null});
}

function pour(state, s, x, y) {
 const ev = scene.__fusionEvolution, mine = lf.pools.filter(p => p.uid === state.uid);
 if (mine.length >= s.MaxTrailsPerTower) dropPool(mine[0]);
 if (lf.pools.length >= MAX_POOLS) dropPool(lf.pools[0]);
 lf.pools.push({uid: state.uid, id: state.id, owner: state.tower, x, y, radius: s.TrailRadius, born: ev.time, expires: ev.time+s.TrailDuration,
                nextPulse: ev.time, poison: {PoisonDamage: s.PoisonDamage, PoisonDuration: s.PoisonDuration, PoisonIcon: state.id}, sprite: null});
 lf.metrics.poolsMade++; lf.metrics.peakPools = Math.max(lf.metrics.peakPools, lf.pools.length);
 ev.sound(state.id, 'aurora_pool', 'impact');
}

function dropPool(p) {
 p.sprite?.destroy();
 lf.pools.splice(lf.pools.indexOf(p), 1);
}

function auroraTick(state, dt, enemies) {
 const ev = scene.__fusionEvolution, sp = scene.__solarPrism, nb = scene.__nebulaBloom;
 const s = state.stats, b = beamState(state), tower = state.tower, vars = tower.getVariables();
 const [x, y] = scene.__freePlacement.center(tower);
 const reach = e => Math.hypot(e.getCenterXInScene()-x, e.getCenterYInScene()-y) <= s.AttackRange;
 if (!(b.target && b.target.getUniqueId() === b.targetId && nb.alive(b.target) && reach(b.target))) {
  const progress = progressOf();
  let best = null, lead = -Infinity;
  for (const e of enemies) {
   if (!nb.alive(e) || !reach(e)) continue;
   const p = progress(e);
   if (p > lead) { lead = p; best = e; }
  }
  if (best && b.phase === 'Firing') { b.phase = 'Charging'; b.charge = s.HopChargeSeconds; b.hop = true; }
  else if (!best && b.phase !== 'Idle') endBeam(state, b);
  b.target = best; b.targetId = best?.getUniqueId() || 0;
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
 if (t && b.phase === 'Idle') { b.phase = 'Charging'; b.charge = s.Windup; b.hop = false; ev.sound(state.id, 'aurora_charge', 'charge'); }
 if (b.phase === 'Charging' && aligned) {
  b.charge -= dt;
  if (b.charge <= 0) {
   b.phase = 'Firing'; b.acc = 0;
   if (!b.hop) { lf.metrics.beamStarts++; ev.sound(state.id, 'aurora_beam_start', 'fire'); }
  }
 }
 if (b.phase === 'Firing' && t) {
  b.held += dt;
  b.end = sweepEnd(b, s, x, y);
  lf.metrics.sweepSpan = Math.max(lf.metrics.sweepSpan, Math.abs(b.end[2]));
  if (s.VeilEvery) {
   b.veilClock += dt;
   if (b.veilClock >= s.VeilEvery) {
    b.veilClock = 0; b.veilUntil = ev.time+s.VeilSeconds; lf.metrics.veils++;
    ev.sound(state.id, 'aurora_veil');
    ev.fx(state.id, 'Veil', 0, 0, {attached: state, alpha: .85});
   }
  }
  const veil = ev.time < b.veilUntil, rays = veil ? rayEnds(b, s, x, y, b.end) : [];
  b.trailClock += dt;
  if (b.trailClock >= s.TrailEvery) {
   b.trailClock -= s.TrailEvery;
   pour(state, s, b.end[0], b.end[1]);
   for (const [rx, ry] of rays) pour(state, s, rx, ry);
  }
  b.acc = Math.min(b.acc+dt, s.TickSeconds*s.MaxTicksPerStep);
  let ticks = 0;
  while (b.acc >= s.TickSeconds-1e-9 && nb.alive(t)) {
   b.acc -= s.TickSeconds; ticks++;
   let dealt = sp.deal(tower, t, s.Damage, 0);
   for (const [rx, ry] of rays) {          // each side ray burns the nearest enemy at its end
    let pick = null, near = s.TrailRadius+14;
    for (const e of enemies) { if (e === t || !nb.alive(e)) continue; const d = Math.hypot(e.getCenterXInScene()-rx, e.getCenterYInScene()-ry); if (d < near) { near = d; pick = e; } }
    if (pick) { dealt += sp.deal(tower, pick, s.Damage*s.VeilRatio, 0); lf.metrics.veilHits++; }
   }
   vars.get('DamageDealt').add(dealt); lf.metrics.damage += dealt;
  }
  lf.metrics.ticks += ticks; lf.metrics.maxTicksInStep = Math.max(lf.metrics.maxTicksInStep, ticks);
  if (!nb.alive(t)) { b.target = null; b.targetId = 0; }
 }
 ev.motion(state, b.phase === 'Firing' ? 'Firing' : b.phase === 'Charging' ? 'Charge' : t ? 'AimReady' : 'Idle');
}

// ------------------------------------------------------------------ build-specific hybrids (approved 2026-12-06)
// Star + Prism: Sunshard Cannon (shard), Corona Repeater (corona), Spectrum Barrage (spectrum).
// Bloom + Prism: Prism Blight (blight), Solarflare Bloom (flare), Halo Cataclysm (halo).
// Projectiles live in lf.shots and move in lf.step; damage goes through star.deal (credits DamageDealt) or, for the
// held beams, sp.deal on the Solar Prism tick (DamageDealt added here, like Aurora Bloom).
const MAX_SHOTS = 220;
const kitState = state => state.lf || (state.lf = {phase: 'Idle', cooldown: 0, charge: 0, target: null, firedAt: -9, count: 0, heat: 0, heatId: 0,
 lastHit: -9, acc: 0, held: 0, podClock: 0, pulse: 0, targets: [], glow: 0});

function inRange(e, x, y, range) { const [ex, ey] = point(e); return Math.hypot(ex-x, ey-y) <= range; }

function pick(mode, x, y, range, enemies, nb, keep, radius = 0) {
 if (keep && nb.alive(keep) && inRange(keep, x, y, range)) return keep;
 const progress = progressOf();
 let best = null, score = -Infinity;
 for (const e of enemies) {
  if (!nb.alive(e) || !inRange(e, x, y, range)) continue;
  let v = progress(e);
  if (mode === 'tough') v = e.getBehavior('Health').Health()*1e4+v*1e-3;
  else if (mode === 'cluster') {
   const [ex, ey] = point(e); let n = 0;
   for (const o of enemies) if (nb.alive(o) && Math.hypot(o.getCenterXInScene()-ex, o.getCenterYInScene()-ey) <= radius) n++;
   v = n*1e7+v;
  }
  if (v > score) { score = v; best = e; }
 }
 return best;
}

function aimAt(state, s, dt, e, x, y) {
 const ev = scene.__fusionEvolution, [tx, ty] = point(e), wanted = Math.atan2(ty-y, tx-x)/D2R, cap = s.AimDegreesPerSecond*dt;
 state.facing = wrap(state.facing+clamp(wrap(wanted-state.facing), -cap, cap));
 state.tower.getVariables().get('TurretFacing').setNumber(state.facing);
 return Math.abs(wrap(wanted-state.facing)) <= ev.rules.FireToleranceDegrees;
}

function shoot(shot) {
 if (lf.shots.length >= MAX_SHOTS) dropShot(lf.shots[0]);
 lf.shots.push(shot); return shot;
}
function dropShot(sh) { sh.sprite?.destroy(); const i = lf.shots.indexOf(sh); if (i >= 0) lf.shots.splice(i, 1); }

function nearestOthers(x, y, radius, enemies, nb, skip, n) {
 const out = [];
 for (const e of enemies) {
  if (!nb.alive(e) || skip.has(e)) continue;
  const d = Math.hypot(e.getCenterXInScene()-x, e.getCenterYInScene()-y);
  if (d <= radius) out.push([d, e]);
 }
 return out.sort((a, b) => a[0]-b[0]).slice(0, n).map(p => p[1]);
}

function motionFor(state, L, s, busy) {
 const ev = scene.__fusionEvolution, firing = ev.time-L.firedAt < .22;
 ev.motion(state, L.phase === 'Charging' ? 'Charge' : busy || firing ? 'Firing' : L.target ? 'AimReady' : 'Idle');
}

// Sunshard Cannon: a heavy shell that shatters into shards which jump to the nearest other enemies.
function shardTick(state, dt, enemies) {
 const ev = scene.__fusionEvolution, nb = scene.__nebulaBloom, s = state.stats, L = kitState(state);
 const [x, y] = scene.__freePlacement.center(state.tower);
 L.cooldown = Math.max(0, L.cooldown-dt);
 L.target = pick('first', x, y, s.AttackRange, enemies, nb, L.target);
 state.tower.getVariables().get('TargetId').setNumber(L.target ? L.target.getUniqueId() : 0);
 const aligned = L.target && aimAt(state, s, dt, L.target, x, y);
 if (aligned && L.cooldown <= 0) {
  const [mx, my] = ev.muzzle(state, 0, 'Firing', 0);
  shoot({kind: 'shell', uid: state.uid, id: state.id, owner: state.tower, s, x: mx, y: my, target: L.target, tx: 0, ty: 0, speed: s.ShellSpeed, damage: s.Damage, gen: 0, hit: new Set()});
  L.cooldown = s.AttackInterval; L.firedAt = ev.time; lf.metrics.shells++;
  ev.sound(state.id, 'sunshard_fire', 'fire');
  scene.__solarPrism.burst('SP_MuzzleFlare', mx, my, 26, 70, .2, .95, hex(s.Beam.GlowTint), layer().fx);
 }
 L.glow = Math.max(0, 1-L.cooldown/Math.max(.01, s.AttackInterval))*.6;
 motionFor(state, L, s, false);
}

// Corona Repeater: rapid twin bolts; every hit on the same target adds heat (+damage), reset on a new target.
function coronaTick(state, dt, enemies) {
 const ev = scene.__fusionEvolution, nb = scene.__nebulaBloom, s = state.stats, L = kitState(state);
 const [x, y] = scene.__freePlacement.center(state.tower);
 L.cooldown = Math.max(0, L.cooldown-dt);
 L.target = pick('first', x, y, s.AttackRange, enemies, nb, L.target);
 const tid = L.target ? L.target.getUniqueId() : 0;
 if (tid !== L.heatId) { L.heatId = tid; L.heat = 0; }                 // heat belongs to one target
 if (ev.time-L.lastHit > s.HeatDecaySeconds) L.heat = 0;
 state.tower.getVariables().get('TargetId').setNumber(tid);
 const aligned = L.target && aimAt(state, s, dt, L.target, x, y);
 if (aligned && L.cooldown <= 0) {
  const [mx, my] = ev.muzzle(state, 0, 'Firing', 0), side = L.count%2 ? 1 : -1, a = state.facing*D2R;
  const ox = -Math.sin(a)*s.TwinOffset*side, oy = Math.cos(a)*s.TwinOffset*side;
  const flare = !!s.FlareEvery && L.heat >= s.MaxHeat && L.count%s.FlareEvery === s.FlareEvery-1;
  shoot({kind: 'bolt', uid: state.uid, id: state.id, owner: state.tower, s, x: mx+ox, y: my+oy, target: L.target, tx: 0, ty: 0, speed: s.BoltSpeed,
         damage: s.Damage*(1+L.heat*s.HeatPerHit), flare, heatOwner: L, heatTarget: tid});
  L.count++; L.cooldown = s.AttackInterval; L.firedAt = ev.time; lf.metrics.bolts++;
  ev.sound(state.id, flare ? 'corona_flare' : 'corona_fire', 'fire');
 }
 L.glow = L.heat/Math.max(1, s.MaxHeat);
 motionFor(state, L, s, false);
}

// Spectrum Barrage: every shot splits through the prism into a fan of bolts that fly straight and splash on contact.
function spectrumTick(state, dt, enemies) {
 const ev = scene.__fusionEvolution, nb = scene.__nebulaBloom, s = state.stats, L = kitState(state);
 const [x, y] = scene.__freePlacement.center(state.tower);
 L.cooldown = Math.max(0, L.cooldown-dt);
 L.target = pick('first', x, y, s.AttackRange, enemies, nb, L.target);
 state.tower.getVariables().get('TargetId').setNumber(L.target ? L.target.getUniqueId() : 0);
 const aligned = L.target && aimAt(state, s, dt, L.target, x, y);
 if (aligned && L.cooldown <= 0) {
  const [mx, my] = ev.muzzle(state, 0, 'Firing', 0);
  for (let i = 0; i < s.Bolts; i++) {
   const a = (state.facing+s.Spread*(i-(s.Bolts-1)/2))*D2R;
   shoot({kind: 'ray', uid: state.uid, id: state.id, owner: state.tower, s, x: mx, y: my, vx: Math.cos(a)*s.BoltSpeed, vy: Math.sin(a)*s.BoltSpeed,
          travel: 0, max: s.AttackRange*1.15, damage: s.Damage, hue: i});
  }
  L.cooldown = s.AttackInterval; L.firedAt = ev.time; lf.metrics.spectrumBolts += s.Bolts;
  ev.sound(state.id, 'spectrum_fire', 'fire');
  scene.__solarPrism.burst('SP_MuzzleFlare', mx, my, 22, 56, .16, .9, hex(s.Beam.GlowTint), layer().fx);
 }
 motionFor(state, L, s, false);
}

// Held-beam kits share the Aurora Bloom phases: Idle -> Charging (Windup) -> Firing (0.1 s Solar Prism ticks).
function beamPhase(state, s, L, dt, has, aligned, startCue) {
 const ev = scene.__fusionEvolution;
 if (!has) { if (L.phase === 'Firing') ev.sound(state.id, startCue.replace('start', 'stop'), 'fire'); L.phase = 'Idle'; L.acc = 0; L.held = 0; return false; }
 if (L.phase === 'Idle') { L.phase = 'Charging'; L.charge = s.Windup; ev.sound(state.id, startCue.replace('_start', '_charge'), 'charge'); }
 if (L.phase === 'Charging' && aligned) { L.charge -= dt; if (L.charge <= 0) { L.phase = 'Firing'; L.acc = 0; ev.sound(state.id, startCue, 'fire'); } }
 if (L.phase !== 'Firing') return false;
 L.held += dt; L.acc = Math.min(L.acc+dt, s.TickSeconds*s.MaxTicksPerStep);
 return true;
}

// Prism Blight: the beam splits onto several enemies and poisons every enemy any split beam touches.
function blightTick(state, dt, enemies) {
 const ev = scene.__fusionEvolution, nb = scene.__nebulaBloom, sp = scene.__solarPrism, s = state.stats, L = kitState(state);
 const tower = state.tower, [x, y] = scene.__freePlacement.center(tower), progress = progressOf();
 L.targets = enemies.filter(e => nb.alive(e) && inRange(e, x, y, s.AttackRange)).sort((a, b) => progress(b)-progress(a)).slice(0, s.Beams);
 L.target = L.targets[0] || null;
 tower.getVariables().get('TargetId').setNumber(L.target ? L.target.getUniqueId() : 0);
 const aligned = L.target && aimAt(state, s, dt, L.target, x, y);
 if (beamPhase(state, s, L, dt, !!L.target, aligned, 'blight_beam_start')) {
  lf.metrics.peakBeams = Math.max(lf.metrics.peakBeams, L.targets.length);
  let dealt = 0;
  while (L.acc >= s.TickSeconds-1e-9) {
   L.acc -= s.TickSeconds; lf.metrics.blightTicks++;
   for (const e of L.targets) if (nb.alive(e)) dealt += sp.deal(tower, e, s.Damage, 0);
  }
  tower.getVariables().get('DamageDealt').add(dealt); lf.metrics.damage += dealt;
  L.pulse -= dt;
  if (L.pulse <= 0) {
   L.pulse = nb.config.CloudApplyIntervalSeconds;
   const [mx, my] = ev.muzzle(state, 0, 'Firing', 0), segs = L.targets.map(point), half = s.TouchWidth/2;
   const snap = {PoisonDamage: s.PoisonDamage, PoisonDuration: s.PoisonDuration, PoisonIcon: state.id};
   for (const e of enemies) {
    if (!nb.alive(e)) continue;
    const [ex, ey] = point(e);
    const touched = segs.some(([tx, ty]) => { const dx = tx-mx, dy = ty-my, l2 = dx*dx+dy*dy || 1, t = clamp(((ex-mx)*dx+(ey-my)*dy)/l2, 0, 1);
     return Math.hypot(mx+dx*t-ex, my+dy*t-ey) <= half; });
    if (touched && nb.poison(e, snap, tower, state.uid)) lf.metrics.blightPoisons++;
   }
  }
 }
 L.glow = L.phase === 'Firing' ? .7 : 0;
 ev.motion(state, L.phase === 'Firing' ? 'Firing' : L.phase === 'Charging' ? 'Charge' : L.target ? 'AimReady' : 'Idle');
}

// Solarflare Bloom: a beam marks the toughest enemy in range; seed pods lobbed at it burst into a solar flare.
function flareTick(state, dt, enemies) {
 const ev = scene.__fusionEvolution, nb = scene.__nebulaBloom, sp = scene.__solarPrism, s = state.stats, L = kitState(state);
 const tower = state.tower, [x, y] = scene.__freePlacement.center(tower);
 L.target = pick('tough', x, y, s.AttackRange, enemies, nb, L.target);
 tower.getVariables().get('TargetId').setNumber(L.target ? L.target.getUniqueId() : 0);
 const aligned = L.target && aimAt(state, s, dt, L.target, x, y);
 if (beamPhase(state, s, L, dt, !!L.target, aligned, 'flare_beam_start')) {
  let dealt = 0;
  while (L.acc >= s.TickSeconds-1e-9 && nb.alive(L.target)) { L.acc -= s.TickSeconds; dealt += sp.deal(tower, L.target, s.Damage, 0); }
  tower.getVariables().get('DamageDealt').add(dealt); lf.metrics.damage += dealt;
  L.podClock += dt;
  if (L.podClock >= s.PodEvery) {
   L.podClock -= s.PodEvery;
   const [mx, my] = ev.muzzle(state, 0, 'Firing', 0);
   for (let i = 0; i < s.Pods; i++) {
    shoot({kind: 'pod', uid: state.uid, id: state.id, owner: tower, s, x: mx, y: my, x0: mx, y0: my, t: -i*.18, flight: s.PodFlight, target: L.target, mark: L.target,
           tx: L.target.getCenterXInScene(), ty: L.target.getCenterYInScene(), arc: 46});
    lf.metrics.pods++;
   }
   L.firedAt = ev.time; ev.sound(state.id, 'flare_pod', 'fire');
  }
 } else L.podClock = Math.min(L.podClock, s.PodEvery*.6);
 L.glow = L.phase === 'Firing' ? .5+.5*Math.min(1, L.podClock/s.PodEvery) : 0;
 ev.motion(state, L.phase === 'Firing' ? 'Firing' : L.phase === 'Charging' ? 'Charge' : L.target ? 'AimReady' : 'Idle');
}

// Halo Cataclysm: a big seed lobbed at the densest group bursts, then a ring of light rays races outward.
function haloTick(state, dt, enemies) {
 const ev = scene.__fusionEvolution, nb = scene.__nebulaBloom, s = state.stats, L = kitState(state);
 const [x, y] = scene.__freePlacement.center(state.tower);
 L.cooldown = Math.max(0, L.cooldown-dt);
 if (L.cooldown <= .2 || !L.target || !nb.alive(L.target)) L.target = pick('cluster', x, y, s.AttackRange, enemies, nb, null, s.BlastRadius);
 state.tower.getVariables().get('TargetId').setNumber(L.target ? L.target.getUniqueId() : 0);
 const aligned = L.target && aimAt(state, s, dt, L.target, x, y);
 if (aligned && L.cooldown <= 0) {
  const [mx, my] = ev.muzzle(state, 0, 'Firing', 0);
  shoot({kind: 'seed', uid: state.uid, id: state.id, owner: state.tower, s, x: mx, y: my, x0: mx, y0: my, t: 0, flight: s.SeedFlight, target: L.target,
         tx: L.target.getCenterXInScene(), ty: L.target.getCenterYInScene(), arc: 70});
  L.cooldown = s.AttackInterval; L.firedAt = ev.time; lf.metrics.seeds++;
  ev.sound(state.id, 'halo_fire', 'fire');
 }
 L.glow = Math.max(0, 1-L.cooldown/Math.max(.01, s.AttackInterval))*.7;
 motionFor(state, L, s, false);
}

function blast(sh, x, y, enemies, nb, star, ev, delay = 0) {
 // Halo Cataclysm impact: full damage near the centre, falloff to the edge, then the ring of rays.
 const s = sh.s, hit = new Set(); let n = 0;
 for (const e of enemies) {
  if (!nb.alive(e)) continue;
  const d = Math.hypot(e.getCenterXInScene()-x, e.getCenterYInScene()-y);
  if (d > s.BlastRadius) continue;
  star.deal(sh.owner, e, sh.damage*(d <= s.BlastRadius*.4 ? 1 : s.BlastFalloff)); hit.add(e); n++;
 }
 if (sh.echo) return;
 const phase = Math.random()*Math.PI*2, r0 = s.BlastRadius*.45, struck = new Set();
 for (let k = 0; k < s.Rays; k++) {
  const a = phase+k*Math.PI*2/s.Rays, dx = Math.cos(a), dy = Math.sin(a);
  for (const e of enemies) {
   if (!nb.alive(e) || struck.has(e)) continue;
   const ex = e.getCenterXInScene()-x, ey = e.getCenterYInScene()-y, along = ex*dx+ey*dy;
   if (along < r0 || along > r0+s.RayLength || Math.abs(ex*dy-ey*dx) > s.RayWidth/2) continue;
   star.deal(sh.owner, e, sh.damage*s.RayRatio); struck.add(e); lf.metrics.rayHits++;
  }
  if (lf.lances.length >= MAX_LANCES) dropLance(lf.lances[0]);
  lf.lances.push({uid: sh.uid, x0: x+dx*r0*.6, y0: y+dy*r0*.6, x1: x+dx*(r0+s.RayLength), y1: y+dy*(r0+s.RayLength), width: s.RayWidth, zenith: false,
                  born: ev.time, life: .32, beam: s.Beam, strips: null, hits: []});
 }
 lf.metrics.halos++;
 if (s.EchoDelay) shoot({kind: 'echo', uid: sh.uid, id: sh.id, owner: sh.owner, s, x, y, wait: s.EchoDelay, damage: sh.damage*s.EchoRatio, echo: true});
}

function impact(sh, enemies) {
 const ev = scene.__fusionEvolution, nb = scene.__nebulaBloom, star = scene.__starCannon, sp = scene.__solarPrism, s = sh.s;
 const tint = hex(s.Beam.GlowTint), fx = layer().fx;
 if (sh.kind === 'shell' || sh.kind === 'shard') {
  const t = sh.target && nb.alive(sh.target) ? sh.target : null;
  if (t) { star.deal(sh.owner, t, sh.damage); sh.hit.add(t); }
  if (sh.kind === 'shell') {
   ev.fx(sh.id, 'Shatter', sh.x, sh.y, {alpha: .9}); ev.sound(sh.id, 'sunshard_shatter', 'impact');
   for (const e of nearestOthers(sh.x, sh.y, s.ShardJump, enemies, nb, sh.hit, s.Shards))
    { shoot({...sh, kind: 'shard', target: e, speed: s.ShardSpeed, damage: s.Damage*s.ShardRatio, gen: 1, hit: new Set(sh.hit), sprite: null}); lf.metrics.shards++; }
  } else if (s.Resplit && sh.gen === 1) {
   for (const e of nearestOthers(sh.x, sh.y, s.ShardJump*.8, enemies, nb, sh.hit, 2))
    { shoot({...sh, kind: 'shard', target: e, damage: s.Damage*s.ResplitRatio, gen: 2, hit: new Set(sh.hit), sprite: null}); lf.metrics.shards++; }
  }
  sp.burst('SP_ImpactFlare', sh.x, sh.y, sh.kind === 'shell' ? 30 : 14, sh.kind === 'shell' ? 90 : 40, .26, .9, tint, fx);
 } else if (sh.kind === 'bolt') {
  const t = sh.target && nb.alive(sh.target) ? sh.target : null;
  if (t) {
   star.deal(sh.owner, t, sh.damage);
   const L = sh.heatOwner;
   if (L && t.getUniqueId() === L.heatId) { L.heat = Math.min(sh.s.MaxHeat, L.heat+1); L.lastHit = ev.time; lf.metrics.heatPeak = Math.max(lf.metrics.heatPeak, L.heat); }
  }
  if (sh.flare) {
   lf.metrics.coronaFlares++;
   for (const e of nearestOthers(sh.x, sh.y, s.FlareRadius, enemies, nb, new Set(), 64)) star.deal(sh.owner, e, sh.damage*s.FlareRatio);
   ev.fx(sh.id, 'CoronaFlare', sh.x, sh.y, {alpha: .9});
  }
  sp.burst('SP_ImpactFlare', sh.x, sh.y, 10, sh.flare ? 80 : 30, .18, .85, tint, fx);
 } else if (sh.kind === 'pod') {
  lf.metrics.solarflares++;
  for (const e of nearestOthers(sh.x, sh.y, s.FlareRadius, enemies, nb, new Set(), 64)) {
   const marked = e === sh.mark; if (marked) lf.metrics.markedHits++;
   star.deal(sh.owner, e, s.FlareDamage*(marked ? s.MarkMultiplier : s.FlareFalloff));
  }
  ev.fx(sh.id, 'Solarflare', sh.x, sh.y, {alpha: .95, size: s.FlareRadius*2.3}); ev.sound(sh.id, 'flare_burst', 'impact');
 } else if (sh.kind === 'seed' || sh.kind === 'echo') {
  if (sh.kind === 'seed') sh.damage = s.Damage;
  blast(sh, sh.x, sh.y, enemies, nb, star, ev);
  if (sh.echo) lf.metrics.echoes++;
  ev.fx(sh.id, 'Halo', sh.x, sh.y, {alpha: sh.echo ? .6 : .95, size: s.BlastRadius*2.4*(sh.echo ? .8 : 1)}); ev.sound(sh.id, sh.echo ? 'halo_echo' : 'halo_burst', 'impact');
 }
}

function stepShots(dt, enemies) {
 const ev = scene.__fusionEvolution, nb = scene.__nebulaBloom, star = scene.__starCannon;
 for (const sh of lf.shots.slice()) {
  if (!ev.rigs.has(sh.uid)) { dropShot(sh); continue; }
  if (sh.kind === 'echo') { sh.wait -= dt; if (sh.wait <= 0) { impact(sh, enemies); dropShot(sh); } continue; }
  if (sh.kind === 'ray') {
   const step = Math.hypot(sh.vx, sh.vy)*dt; sh.x += sh.vx*dt; sh.y += sh.vy*dt; sh.travel += step;
   let hit = null;
   for (const e of enemies) if (nb.alive(e) && Math.hypot(e.getCenterXInScene()-sh.x, e.getCenterYInScene()-sh.y) <= sh.s.HitRadius) { hit = e; break; }
   if (hit) {
    star.deal(sh.owner, hit, sh.damage); lf.metrics.spectrumHits++;
    for (const e of nearestOthers(sh.x, sh.y, sh.s.SplashRadius, enemies, nb, new Set([hit]), 32)) star.deal(sh.owner, e, sh.damage*sh.s.SplashRatio);
    scene.__solarPrism.burst('SP_ImpactFlare', sh.x, sh.y, 10, 34, .16, .85, hex(SPECTRUM[sh.hue%SPECTRUM.length]), layer().fx);
    dropShot(sh);
   } else if (sh.travel >= sh.max) dropShot(sh);
   continue;
  }
  if (sh.target && nb.alive(sh.target)) { sh.tx = sh.target.getCenterXInScene(); sh.ty = sh.target.getCenterYInScene(); }
  if (sh.kind === 'pod' || sh.kind === 'seed') {
   sh.t += dt/sh.flight;
   if (sh.t < 0) continue;
   const t = Math.min(1, sh.t); sh.x = sh.x0+(sh.tx-sh.x0)*t; sh.y = sh.y0+(sh.ty-sh.y0)*t; sh.alt = 4*sh.arc*t*(1-t);
   if (sh.t >= 1) { impact(sh, enemies); dropShot(sh); }
   continue;
  }
  const dx = sh.tx-sh.x, dy = sh.ty-sh.y, d = Math.hypot(dx, dy), move = sh.speed*dt;
  if (d <= move+6) { sh.x = sh.tx; sh.y = sh.ty; impact(sh, enemies); dropShot(sh); continue; }
  sh.x += dx/d*move; sh.y += dy/d*move; sh.dir = Math.atan2(dy, dx);
 }
}
const SPECTRUM = ['0xff7a7a', '0xffd36a', '0x8dff9a', '0x7ad8ff', '0xc99bff'];

function renderShots() {
 const sp = scene.__solarPrism, fx = layer().fx;
 for (const sh of lf.shots) {
  if (sh.kind === 'echo') continue;
  if (!sh.sprite) {
   if (sh.kind === 'pod' || sh.kind === 'seed' || sh.kind === 'shell') {
    sh.sprite = sp.sprite(sp.effect('SP_ChargeOrb'), fx, true);
    sh.sprite.tint = hex(sh.kind === 'shell' ? sh.s.Beam.CoreTint : sh.s.Beam.GlowTint);
   } else {
    sh.sprite = sp.strip('SP_BeamCore', fx);
    sh.sprite.tint = hex(sh.kind === 'ray' ? SPECTRUM[sh.hue%SPECTRUM.length] : sh.flare ? sh.s.Beam.ZenithTint : sh.s.Beam.GlowTint);
   }
  }
  if (sh.kind === 'pod' || sh.kind === 'seed') { if (sh.t < 0) { sh.sprite.visible = false; continue; } sp.place(sh.sprite, sh.x, sh.y-(sh.alt || 0), sh.kind === 'seed' ? 30 : 22, .95, sh.t*6); }
  else if (sh.kind === 'shell') sp.place(sh.sprite, sh.x, sh.y, 26, 1, 0);
  else {
   const a = sh.kind === 'ray' ? Math.atan2(sh.vy, sh.vx) : sh.dir ?? 0, len = sh.kind === 'shard' ? 16 : sh.kind === 'ray' ? 22 : 20;
   sp.drawStrip(sh.sprite, sh.x-Math.cos(a)*len, sh.y-Math.sin(a)*len, sh.x, sh.y, sh.kind === 'shard' ? 7 : sh.flare ? 12 : 8, 1);
  }
 }
}

const TICKS = {lance: lanceTick, aurora: auroraTick, shard: shardTick, corona: coronaTick, spectrum: spectrumTick, blight: blightTick, flare: flareTick, halo: haloTick};

lf.tick = (state, dt, enemies) => {
 const ev = scene.__fusionEvolution, sp = scene.__solarPrism, nb = scene.__nebulaBloom;
 if (lf.disposed || !ev || !sp || !nb || dt <= 0) return;
 TICKS[state.stats.Kit]?.(state, dt, enemies);
};

// Pools: poison pulses on the Nebula Bloom cloud cadence; pools of a sold tower go with it.
lf.step = (dt, enemies) => {
 const ev = scene.__fusionEvolution, nb = scene.__nebulaBloom;
 if (lf.disposed || !ev || !nb) return;
 stepShots(dt, enemies);
 for (let i = lf.pools.length-1; i >= 0; i--) {
  const p = lf.pools[i];
  if (ev.time >= p.expires || !ev.rigs.has(p.uid)) { dropPool(p); continue; }
  if (ev.time+1e-8 < p.nextPulse) continue;
  p.nextPulse = ev.time+nb.config.CloudApplyIntervalSeconds;
  for (const e of enemies) if (nb.alive(e) && Math.hypot(e.getCenterXInScene()-p.x, e.getCenterYInScene()-p.y) <= p.radius && nb.poison(e, p.poison, p.owner, p.uid)) lf.metrics.poolPoisons++;
 }
};

// ------------------------------------------------------------------ rendering
function visualsFor(state) {
 const sp = scene.__solarPrism, fx = layer().fx;
 let v = lf.visuals.get(state.uid);
 if (v) return v;
 const c = new PIXI.Container(); fx.addChild(c);
 const spr = name => sp.sprite(sp.effect(name), c, true), beam = state.stats.Beam;
 v = {c, charge: spr('SP_ChargeOrb')};
 v.charge.tint = hex(beam.GlowTint);
 const pair = () => { const g = sp.strip('SP_BeamGlow', c), k = sp.strip('SP_BeamCore', c), h = spr('SP_ImpactFlare');
  g.tint = hex(beam.GlowTint); k.tint = hex(beam.CoreTint); h.tint = hex(beam.GlowTint); return {glow: g, core: k, hit: h}; };
 if (state.stats.Kit === 'blight') v.beams = Array.from({length: 8}, pair);
 if (state.stats.Kit === 'flare') v.beams = [pair()];
 if (state.stats.Kit === 'aurora') {
  Object.assign(v, {glow: sp.strip('SP_BeamGlow', c), core: sp.strip('SP_BeamCore', c), muzzle: spr('SP_MuzzleFlare'), impact: spr('SP_ImpactFlare'),
                    rays: Array.from({length: 4}, () => ({beam: sp.strip('SP_BeamRefract', c), hit: spr('SP_ImpactFlare')}))});
  v.glow.tint = hex(beam.GlowTint); v.core.tint = hex(beam.CoreTint); v.impact.tint = hex(beam.GlowTint); v.muzzle.tint = hex(beam.CoreTint);
  for (const r of v.rays) { r.beam.tint = hex(beam.RayTint); r.hit.tint = hex(beam.RayTint); }
 }
 lf.visuals.set(state.uid, v);
 return v;
}

function hideAurora(v) {
 for (const o of [v.glow, v.core, v.muzzle, v.impact]) o.visible = false;
 for (const r of v.rays) r.beam.visible = r.hit.visible = false;
}

lf.render = () => {
 const ev = scene.__fusionEvolution, sp = scene.__solarPrism, nb = scene.__nebulaBloom;
 if (lf.disposed || !ev || !sp || !nb) return;
 for (const [uid, v] of lf.visuals) if (!lf.owns(ev.rigs.get(uid))) { v.c.destroy({children: true}); lf.visuals.delete(uid); }
 const T = ev.time, frameSeconds = scene.getTimeManager().getElapsedTime()/1000;
 let firing = 0;
 for (const state of ev.rigs.values()) {
  if (!lf.owns(state)) continue;
  const s = state.stats, v = visualsFor(state), beam = s.Beam, b = state.lf || {};
  v.c.visible = !state.tower.isHidden();
  const motion = state.motion, frame = ev.frameAt(state.art.clips[motion], T-state.motionAt), [mx, my] = ev.muzzle(state, 0, motion, frame);
  const full = s.Kit === 'lance' ? s.Windup : b.hop ? s.HopChargeSeconds : s.Windup;
  const charge = b.phase === 'Charging' ? 1-Math.max(0, b.charge)/Math.max(.01, full) : s.Kit === 'lance' || s.Kit === 'aurora' ? 0 : (b.glow || 0)*.8;
  sp.place(v.charge, mx, my, (26+34*charge)*(1+.08*Math.sin(T*24)), charge*.95, T*3);
  if (v.beams) {                                  // Prism Blight split beams / Solarflare Bloom marking beam
   const live = b.phase === 'Firing' && !state.tower.isHidden() ? (s.Kit === 'blight' ? b.targets : [b.target]).filter(e => e && nb.alive(e)) : [];
   const flick = .88+.12*Math.sin(T*29);
   v.beams.forEach((p, i) => {
    const e = live[i];
    if (!e) { p.glow.visible = p.core.visible = p.hit.visible = false; return; }
    const [ex, ey] = point(e), w = s.Kit === 'blight' ? .7 : 1;
    sp.drawStrip(p.glow, mx, my, ex, ey, beam.GlowWidth*w*(1+.12*Math.sin(T*6+i)), .55*flick);
    sp.drawStrip(p.core, mx, my, ex, ey, beam.CoreWidth*w, flick);
    sp.place(p.hit, ex, ey, (s.Kit === 'flare' ? 44 : 26)*flick, .9, T*2+i);
   });
   if (live.length) firing++;
  }
  if (s.Kit !== 'aurora') continue;
  const t = b.target;
  if (b.phase === 'Firing' && t && nb.alive(t) && b.end) {
   firing++;
   const [x, y] = scene.__freePlacement.center(state.tower), [ex, ey] = b.end, veil = T < b.veilUntil;
   const flick = .88+.12*Math.sin(T*31)+.06*Math.sin(T*11), shimmer = .5+.5*Math.sin(T*5);
   b.beam = {mx, my, ex, ey, rays: []};
   sp.drawStrip(v.glow, mx, my, ex, ey, beam.GlowWidth*(1+.15*shimmer+(veil ? .3 : 0)), .6*flick);
   sp.drawStrip(v.core, mx, my, ex, ey, beam.CoreWidth*(veil ? 1.3 : 1), flick);
   sp.place(v.muzzle, mx, my, 34*flick, .9, T*1.7);
   sp.place(v.impact, ex, ey, 36*flick, .9, -T*2.3);
   const ends = veil ? rayEnds(b, s, x, y, b.end) : [];
   v.rays.forEach((r, i) => {
    const q = ends[i];
    if (!q) { r.beam.visible = r.hit.visible = false; return; }
    sp.drawStrip(r.beam, mx, my, q[0], q[1], beam.RayWidth, .85*flick);
    sp.place(r.hit, q[0], q[1], 26*flick, .8, T*2);
    b.beam.rays.push(q);
   });
  } else {
   const f = b.fade, p = f ? f.age/s.EndFadeSeconds : 1, last = f?.beam;
   hideAurora(v);
   if (f && last && p < 1) {
    const a = (1-p)*(1-p);
    sp.drawStrip(v.glow, last.mx, last.my, last.ex, last.ey, beam.GlowWidth*(1-p*.6), .5*a);
    sp.drawStrip(v.core, last.mx, last.my, last.ex, last.ey, beam.CoreWidth*(1-p*.8), a);
    last.rays.forEach((q, i) => sp.drawStrip(v.rays[i].beam, last.mx, last.my, q[0], q[1], beam.RayWidth*(1-p), a));
    if (!f.puffed) { f.puffed = true; sp.burst('SP_Dissipate', last.ex, last.ey, 18, 72, .35, .7, hex(beam.GlowTint), layer().fx); }
   }
   if (f) { f.age += frameSeconds; if (p >= 1) b.fade = null; }
  }
 }
 lf.firing = firing;
 renderShots();
 // Lances: a bright strip that thins and fades over LanceSeconds.
 for (let i = lf.lances.length-1; i >= 0; i--) {
  const l = lf.lances[i], p = (T-l.born)/l.life;
  if (p >= 1) { dropLance(l); continue; }
  if (!l.strips) {
   l.strips = [sp.strip('SP_BeamGlow', layer().fx), sp.strip('SP_BeamCore', layer().fx)];
   l.strips[0].tint = hex(l.zenith ? l.beam.ZenithTint : l.beam.GlowTint); l.strips[1].tint = hex(l.beam.CoreTint);
  }
  const a = 1-p*p, w = l.zenith ? l.width/l.beam.CoreWidth : 1;
  sp.drawStrip(l.strips[0], l.x0, l.y0, l.x1, l.y1, l.beam.GlowWidth*w*(1-.4*p), .75*a);
  sp.drawStrip(l.strips[1], l.x0, l.y0, l.x1, l.y1, l.beam.CoreWidth*w*(1-.7*p), a);
 }
 // Pools under the enemies: looping aurora glow, fading in and out.
 for (const p of lf.pools) {
  const clip = ev.art.towers[p.id]?.effects?.Pool;
  if (!clip) continue;
  if (!p.sprite) { p.sprite = new PIXI.Sprite(); p.sprite.blendMode = PIXI.BLEND_MODES.ADD; layer().ground.addChild(p.sprite); }
  const age = T-p.born;
  p.sprite.position.set(p.x, p.y);
  p.sprite.alpha = .78*Math.min(1, age/.2, (p.expires-T)/.4);
  p.sprite.visible = true;
  ev.paintFrame(p.sprite, clip, ev.frameAt(clip, age), p.radius*2.1);
 }
};

lf.reset = () => {
 const ev = scene.__fusionEvolution;
 for (const state of ev?.rigs.values() || []) if (state.lf) {
  if (!['lance', 'aurora'].includes(state.stats.Kit)) { state.lf = null; continue; }
  if (state.stats.Kit === 'aurora') Object.assign(state.lf, {phase: 'Idle', target: null, targetId: 0, fade: null, beam: null, end: null, held: 0, acc: 0, veilUntil: -1});
  else Object.assign(state.lf, {phase: 'Idle', aim: null});
 }
 while (lf.lances.length) dropLance(lf.lances[0]);
 while (lf.pools.length) dropPool(lf.pools[0]);
 while (lf.shots.length) dropShot(lf.shots[0]);
 for (const v of lf.visuals.values()) { v.charge.visible = false; if (v.glow) hideAurora(v); for (const p of v.beams || []) p.glow.visible = p.core.visible = p.hit.visible = false; }
 lf.firing = 0;
};
lf.dispose = () => {
 if (lf.disposed) return;
 lf.disposed = true; lf.firing = 0;
 for (const v of lf.visuals.values()) v.c.destroy({children: true});
 lf.visuals.clear();
 for (const l of lf.lances) for (const o of l.strips || []) o.destroy();
 for (const p of lf.pools) p.sprite?.destroy();
 for (const sh of lf.shots) sh.sprite?.destroy();
 lf.lances.length = lf.pools.length = lf.shots.length = 0;
 if (roots) for (const r of Object.values(roots)) r.destroy({children: true});
};
if (!gdjs.__lightFusionCleanup) {
 gdjs.__lightFusionCleanup = true;
 gdjs.callbacksRuntimeSceneUnloading.push(s => s.__lightFusion?.dispose());
}
