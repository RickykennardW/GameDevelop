// The 13 Gravity Spire Fusions (tools/gravity-fusion-config.json). Owner, purchase, four forms (Base, E1, E2, E3 = tiers 1-4),
// materialization and selling stay in fusion-evolution-runtime.js; fusion-evolution-combat.js hands every rig whose Kit starts
// with "g-" to gf.tick, and calls gf.step / gf.render / gf.reset from its own hooks.
// Slow, hold and vulnerability always go through gravity-status-runtime.js (shared caps: strongest source wins), damage through
// star.deal / sp.deal and poison through Nebula Bloom, so no rule is written twice. Pictures: base (native pedestal), then crown
// (orbits), head (native turret), the black hole and up to three rings, all added to the native rig here.
const scene = runtimeScene;
if (scene.__gravityFusion) return;
const D2R = Math.PI/180, TAU = Math.PI*2, clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v)), wrap = a => ((a%360)+540)%360-180;
let G, nb, star, sp, place;   // the other systems start in their own events, some after this one: bound on first use
const bind = () => { if (!place) { G = scene.__gravity; nb = scene.__nebulaBloom; star = scene.__starCannon; sp = scene.__solarPrism; place = scene.__freePlacement; } };
const gf = scene.__gravityFusion = {shots: [], tasks: [], lines: [], firing: 0, humming: 0, disposed: false,
 metrics: {damage: 0, peakShots: 0, peakLines: 0, specials: {}, kits: {}}};
const MAX_SHOTS = 160, MAX_TASKS = 240, MAX_LINES = 60;
const E = () => scene.__fusionEvolution, hex = v => typeof v === 'string' ? parseInt(v, 16) : v;
const at = e => [e.getCenterXInScene(), e.getCenterYInScene()], gap = (x, y, e) => Math.hypot(e.getCenterXInScene()-x, e.getCenterYInScene()-y);
const health = e => e.getBehavior('Health').Health(), alive = e => nb.alive(e);
const own = state => E().rigs.get(state.uid) === state ? state.tower : null;
const stopped = tower => !!(scene.__king?.stunned(tower) || scene.__ace?.frozen(tower));
gf.owns = state => !!state?.stats?.Kit?.startsWith('g-');
const brain = state => state.gf || (state.gf = {cool: 0, shots: 0, facing: 0, orbit: 0, spin: 0, auras: {}, clocks: {}, held: 0, hot: 0, kick: 0, beams: []});
const count = (state, name) => { const m = gf.metrics.specials; m[name] = (m[name] || 0)+1; };
const later = (seconds, run) => { if (gf.tasks.length < MAX_TASKS) gf.tasks.push({at: E().time+seconds, run}); };
const art = state => state.style.gravity;
const tex = (state, name) => art(state).vfx[name];
const ui = state => hex(art(state).tint), ui2 = state => hex(art(state).tint2);
const pale = c => [16, 8, 0].reduce((n, b) => n | Math.round(127+(c >> b & 255)/2) << b, 0);      // half way to white
const keyOf = (state, name) => state.uid+':'+name;

function hit(state, e, damage, pierce = 0) {
 if (!alive(e) || !(damage > 0)) return 0;
 const armor = pierce ? Math.max(0, e.getBehavior('Health').FlatDamageReduction())*pierce : 0;
 const dealt = star.deal(own(state), e, damage+armor, true); gf.metrics.damage += dealt; return dealt;
}
function burn(state, e, damage, sear = 0) {
 if (!alive(e)) return 0;
 const dealt = sp.deal(state.tower, e, damage, sear); own(state)?.getVariables().get('DamageDealt').add(dealt); gf.metrics.damage += dealt; return dealt;
}
const poison = (state, e, s) => nb.poison(e, {PoisonDamage: s.PoisonDamage, PoisonDuration: s.PoisonDuration, PoisonIcon: state.id}, state.tower, state.uid);
const near = (enemies, x, y, r) => enemies.filter(e => alive(e) && gap(x, y, e) <= r);
const lead = list => G.order(list);
const weakened = e => G.vulnOf(e) > 0 || G.slowOf(e) > 0 || nb.poisons.has(e.getUniqueId());
const sound = (state, cue, bus = '') => E().sound(state.id, art(state).voice+'_'+cue, bus);
const burst = (state, x, y, size, life = .45, alpha = .9, o = {}) => G.flash(tex(state, 'Impact'), x, y, size*.25, size, life, alpha, 0xffffff, {spin: 1.2, z: 15001, ...o});

// A clock that fires every `seconds` while it is being run.
function every(b, name, seconds, dt) { const c = (b.clocks[name] || 0)+dt; b.clocks[name] = c >= seconds ? c-seconds : c; return c >= seconds; }
function turn(state, s, e, dt, rate = 300) {
 const [x, y] = place.center(state.tower), [ex, ey] = at(e), wanted = Math.atan2(ey-y, ex-x)/D2R, cap = rate*dt;
 state.facing = wrap(state.facing+clamp(wrap(wanted-state.facing), -cap, cap)); state.tower.getVariables().get('TurretFacing').setNumber(state.facing);
 return Math.abs(wrap(wanted-state.facing)) <= 8;
}
// Standing field around the tower. It dies with the rig, with a change of form and while a boss disables the tower.
function aura(state, b, name, s, look = {}) {
 const old = b.auras[name], tower = state.tower;
 if (old && !old.ended && G.fields.includes(old)) return old;
 const tier = state.tier, [x, y] = place.center(tower);
 return b.auras[name] = G.field(tower, keyOf(state, name), x, y, {Targets: 200, Fusion: true, ...s}, 1e9,
  () => !gf.disposed && own(state) && state.tier === tier && !stopped(tower), {Texture: tex(state, 'Field'), Alpha: .5, Z: 2, ...look});
}
function zone(state, name, x, y, s, seconds, look = {}) {
 return G.field(state.tower, keyOf(state, name), x, y, {Targets: 200, Fusion: true, ...s}, seconds, () => !gf.disposed && !!own(state), {Texture: tex(state, 'Field'), Alpha: .75, Z: 3, ...look});
}
// World position of orbiting module k of n (picture radius r in model units).
function module_(state, b, k, n, r, off = 0) {
 const a = -(TAU*k/n+off)+b.orbit, [x, y] = place.center(state.tower), d = r*art(state).unit; return [x+Math.cos(a)*d, y+Math.sin(a)*d, a];
}
const muzzle = state => E().muzzle(state, 0, 'Firing', 0);

// ---------------------------------------------------------------- projectiles
// o: {speed, size, arc, flight, spin, trail, done(enemy|null, x, y, enemies)}. A homing shot follows its enemy; an arc shot lands on a point.
function shoot(state, from, target, o) {
 if (gf.shots.length >= MAX_SHOTS) return null;
 const [tx, ty] = o.point || at(target), d = Math.hypot(tx-from[0], ty-from[1]);
 const q = {state, x: from[0], y: from[1], from, to: [tx, ty], e: o.point ? null : target, id: target?.getUniqueId(), age: 0, angle: Math.atan2(ty-from[1], tx-from[0]),
            flight: o.point ? o.flight || clamp(d/o.speed, .35, 1.5) : 0, size: 26, arc: 0, ...o};
 gf.shots.push(q); gf.metrics.peakShots = Math.max(gf.metrics.peakShots, gf.shots.length); return q;
}
function dropShot(q) { q.view?.destroy(); gf.shots.splice(gf.shots.indexOf(q), 1); }
function moveShot(q, dt, enemies) {
 q.age += dt;
 if (!own(q.state) || q.age > 4) return dropShot(q);
 if (q.flight) {
  const p = Math.min(1, q.age/q.flight); q.x = q.from[0]+(q.to[0]-q.from[0])*p; q.y = q.from[1]+(q.to[1]-q.from[1])*p-4*q.arc*p*(1-p);
  if (p >= 1) { dropShot(q); q.done(null, q.to[0], q.to[1], enemies); }
  return;
 }
 if (!q.e || q.e.getUniqueId() !== q.id || !alive(q.e)) {       // the target died on the way: take the next enemy close by
  const next = near(enemies, q.x, q.y, 110)[0]; if (!next) { burst(q.state, q.x, q.y, 26, .2, .5); return dropShot(q); }
  q.e = next; q.id = next.getUniqueId();
 }
 const [x, y] = at(q.e), dx = x-q.x, dy = y-q.y, d = Math.hypot(dx, dy), step = q.speed*dt;
 if (d <= step+9) { dropShot(q); q.done(q.e, x, y, enemies); return; }
 q.angle = Math.atan2(dy, dx); q.x += dx/d*step; q.y += dy/d*step;
}
// A straight flash of light that thins out (rails, discharges).
function line(state, x0, y0, x1, y1, width, life = .28) {
 if (gf.lines.length >= MAX_LINES) gf.lines.shift().views?.forEach(v => v.destroy());
 gf.lines.push({x0, y0, x1, y1, width, life, age: 0, a: ui(state), b: ui2(state)}); gf.metrics.peakLines = Math.max(gf.metrics.peakLines, gf.lines.length);
}
function onLine(enemies, x, y, angle, length, width) {
 const dx = Math.cos(angle), dy = Math.sin(angle);
 return enemies.filter(e => { if (!alive(e)) return false; const [ex, ey] = at(e), along = (ex-x)*dx+(ey-y)*dy; return along >= 0 && along <= length && Math.abs((ex-x)*dy-(ey-y)*dx) <= width/2+12; });
}
// Keep the current target while it lives and stays in reach; otherwise pick the best one.
function hold(b, state, s, enemies, x, y, score, slot = 'target') {
 const old = b[slot];
 if (old && old.e.getUniqueId() === old.id && alive(old.e) && enemies.includes(old.e) && gap(x, y, old.e) <= s.AttackRange) return old.e;
 let best = null, top = -Infinity; const progress = score ? null : sp.progressFn();
 for (const e of enemies) { if (!alive(e) || gap(x, y, e) > s.AttackRange) continue; const v = score ? score(e) : progress(e); if (v > top) { top = v; best = e; } }
 b[slot] = best ? {e: best, id: best.getUniqueId()} : null; b.held = 0; return best;
}
// Fixed 0.1 s beam ticks.
function ticks(b, s, dt) { b.acc = Math.min((b.acc || 0)+dt, .4); let n = 0; while (b.acc >= s.AttackInterval-1e-9) { b.acc -= s.AttackInterval; n++; } return n; }
const beam = (b, x0, y0, x1, y1, w = 1, o = {}) => { b.beams.push({x0, y0, x1, y1, w, ...o}); };

// ---------------------------------------------------------------- the 13 kits: (state, stats, brain, dt, enemies in reach order, x, y)
const K = {
 'g-infinite'(state, s, b, dt, enemies, x, y) {
  aura(state, b, 'field', {Radius: s.AttackRange, Slow: s.Slow}, {Alpha: .42});
  if (s.InnerSlow) aura(state, b, 'horizon', {Radius: s.InnerRadius, Slow: s.InnerSlow}, {Alpha: .7, Tint: ui2(state)});
  const list = near(enemies, x, y, s.AttackRange); b.cool -= dt; b.hot = list.length ? 1-Math.max(0, b.cool)/s.AttackInterval : 0;
  if (b.cool > 0 || !list.length) { b.cool = Math.max(0, b.cool); return; }
  b.cool = s.AttackInterval; b.shots++; b.kick = 1;
  const crown = s.DominionEvery && b.shots%s.DominionEvery === 0, pulse = {Radius: s.AttackRange, Targets: s.Targets, Damage: s.Damage*(crown ? s.DominionRatio : 1), Vulnerability: s.Vulnerability, VulnerabilitySeconds: 2.4, Root: crown ? s.Root : 0, RootTargets: 12, Fusion: true};
  G.wave(state.tower, keyOf(state, 'pulse'), x, y, pulse, {Texture: tex(state, crown ? 'Special' : 'Impact'), Alpha: crown ? 1 : .7, Z: 2});
  sound(state, crown ? 'special' : 'fire', 'fire'); if (crown) { count(state, 'Dominion'); G.flash('GS_Collapse', x, y, s.AttackRange*2, 60, .5, .9, ui(state), {spin: 4}); }
  if (!s.NexusRatio) return;
  let best = null, most = -1; for (const e of list) { const [ex, ey] = at(e), n = near(list, ex, ey, s.NexusRadius).length; if (n > most) { most = n; best = [ex, ey]; } }
  later(.3, () => { if (!own(state)) return; G.wave(state.tower, keyOf(state, 'nexus'), ...best, {...pulse, Root: 0, Radius: s.NexusRadius, Damage: s.Damage*s.NexusRatio}, {Texture: tex(state, 'Impact'), Alpha: .95}); line(state, x, y, ...best, 10, .3); count(state, 'Nexus'); sound(state, 'impact', 'impact'); });
 },

 'g-artillery'(state, s, b, dt, enemies, x, y) {
  b.cool -= dt; const t = hold(b, state, s, enemies, x, y, health); b.hot = t ? clamp(1-b.cool/.45, 0, 1) : 0;
  if (!t || !turn(state, s, t, dt, 220) || b.cool > 0) return;
  b.cool = s.AttackInterval; b.shots++; b.kick = 1; const driver = s.DriverEvery && b.shots%s.DriverEvery === 0, from = muzzle(state);
  burst(state, ...from, 70, .25); sound(state, driver ? 'special' : 'fire', 'fire');
  if (driver) {                                                          // Stellar Mass Driver: an instant round through the whole line
   count(state, 'MassDriver'); const a = state.facing*D2R, L = s.AttackRange*1.25; line(state, ...from, x+Math.cos(a)*L, y+Math.sin(a)*L, 44, .4);
   for (const e of onLine(enemies, x, y, a, L, 34)) { hit(state, e, s.Damage*s.DriverRatio, s.ArmorPierce); G.slow(e, keyOf(state, 'shell'), s.Slow, s.SlowSeconds, true); burst(state, ...at(e), 80, .3); }
   return;
  }
  shoot(state, from, t, {speed: s.ProjectileSpeed, size: 40, done: (e, ex, ey, list) => {
   hit(state, e, s.Damage, s.ArmorPierce); burst(state, ex, ey, s.BlastRadius*2.1); sound(state, 'impact', 'impact');
   for (const o of near(list, ex, ey, s.BlastRadius)) { if (o !== e) hit(state, o, s.Damage*s.BlastRatio, s.ArmorPierce); G.slow(o, keyOf(state, 'shell'), s.Slow, s.SlowSeconds, true); }
   if (s.DetonateRatio) { G.flash('GS_Collapse', ex, ey, s.BlastRadius*2.4, 30, .42, .9, ui(state), {spin: 6});
    later(.42, now => { count(state, 'Detonation'); burst(state, ex, ey, s.BlastRadius*2.6, .4); for (const o of near(now, ex, ey, s.BlastRadius*1.25)) hit(state, o, s.Damage*s.DetonateRatio, s.ArmorPierce); }); }
  }});
 },

 'g-array'(state, s, b, dt, enemies, x, y) {
  aura(state, b, 'field', {Radius: s.AttackRange, Slow: s.Slow}, {Alpha: .5});
  const list = lead(near(enemies, x, y, s.AttackRange)), marks = b.marks || (b.marks = new Map()), now = E().time; b.hot = list.length ? .5 : 0;
  for (const [id, m] of marks) if (now-m.at > 1.2) marks.delete(id);
  const fire = (k, e) => { const [mx, my] = module_(state, b, k, s.Modules, 1.35); burst(state, mx, my, 26, .14);
   shoot(state, [mx, my], e, {speed: s.ProjectileSpeed, size: 18, done: (q, ex, ey) => { const id = q.getUniqueId(), m = marks.get(id), cross = s.CrossfireBonus && m && m.gun !== k && now < E().time+9 && E().time-m.at < .8;
    if (cross) { count(state, 'Crossfire'); burst(state, ex, ey, 58, .25); } else burst(state, ex, ey, 30, .18, .7); marks.set(id, {gun: k, at: E().time}); hit(state, q, s.Damage*(1+(cross ? s.CrossfireBonus : 0))); sound(state, 'impact', 'impact'); }}); };
  if (s.LockEvery && list.length && every(b, 'lock', s.LockEvery, dt)) {  // Celestial Lockdown
   count(state, 'Lockdown'); sound(state, 'special'); G.wave(state.tower, keyOf(state, 'lock'), x, y, {Radius: s.AttackRange, Targets: s.RootTargets, RootTargets: s.RootTargets, Root: s.Root, Fusion: true, TravelSeconds: .25}, {Texture: tex(state, 'Special'), Alpha: 1, Z: 2});
   for (let v = 0; v < 3; v++) later(.25+v*.16, live => { const l = lead(near(live, x, y, s.AttackRange)); if (l.length && own(state) && !stopped(state.tower)) for (let k = 0; k < s.Modules; k++) fire(k, l[k%Math.min(l.length, s.RootTargets)]); });
  }
  for (let k = 0; k < s.Modules; k++) {                                   // every gun keeps its own rhythm
   const c = 'gun'+k; b.clocks[c] = (b.clocks[c] ?? s.AttackInterval*k/s.Modules)-dt; if (b.clocks[c] > 0) continue; if (!list.length) { b.clocks[c] = 0; continue; }
   b.clocks[c] += s.AttackInterval; fire(k, list[k%Math.min(list.length, 3)]); if (k%2 === 0) sound(state, 'fire', 'fire');
  }
 },

 'g-destroyer'(state, s, b, dt, enemies, x, y) {
  b.cool -= dt; const before = b.target?.id, t = hold(b, state, s, enemies, x, y, health); if (b.target?.id !== before) b.pressure = 0; b.hot = t ? clamp(1-b.cool/.8, 0, 1) : 0;
  if (t && b.cool <= .8 && !b.charged) { b.charged = true; sound(state, 'impact', 'charge'); }
  if (!t || !turn(state, s, t, dt, 150) || b.cool > 0) return;
  b.cool = s.AttackInterval; b.charged = false; b.shots++; b.kick = 1.6;
  const from = muzzle(state), [tx, ty] = at(t), a = Math.atan2(ty-y, tx-x), L = s.AttackRange*1.2, ex = x+Math.cos(a)*L, ey = y+Math.sin(a)*L, big = s.BreakEvery && b.shots%s.BreakEvery === 0;
  const struck = onLine(enemies, x, y, a, L, s.LanceWidth); line(state, ...from, ex, ey, s.LanceWidth*(big ? 2.6 : 1.7), .42); burst(state, ...from, 90, .25); sound(state, big ? 'special' : 'fire', 'fire');
  for (const e of struck) { hit(state, e, s.Damage*(e === t ? 1+(b.pressure || 0) : s.LineRatio), .5); G.vulnerable(e, keyOf(state, 'slug'), s.Vulnerability, s.VulnerabilitySeconds); burst(state, ...at(e), e === t ? 110 : 60, .35); }
  if (s.Pressure) b.pressure = Math.min(s.PressureMax, (b.pressure || 0)+s.Pressure);
  if (s.RiftRatio) for (let k = 1; k <= 4; k++) later(k*.3, now => { if (k === 1) count(state, 'Rift'); line(state, ...from, ex, ey, s.LanceWidth*.8, .3); for (const e of onLine(now, x, y, a, L, s.LanceWidth)) hit(state, e, s.Damage*s.RiftRatio, .5); });
  if (big) { count(state, 'Worldbreaker'); G.wave(state.tower, keyOf(state, 'break'), tx, ty, {Radius: s.BreakRadius, Targets: 20, Damage: s.Damage*s.BreakRatio, Vulnerability: s.Vulnerability, VulnerabilitySeconds: s.VulnerabilitySeconds, Fusion: true, TravelSeconds: .22}, {Texture: tex(state, 'Special'), Alpha: 1}); }
 },

 'g-barrage'(state, s, b, dt, enemies, x, y) {
  const list = near(enemies, x, y, s.AttackRange); b.hot = list.length ? .6 : 0; b.drive = Math.max(0, (b.drive || 0)-dt);
  if (!list.length) { b.cool = Math.max(0, b.cool-dt); return; }
  if (s.DriveEvery && every(b, 'drive', s.DriveEvery, dt)) { b.drive = s.DriveSeconds; count(state, 'Bombardment'); sound(state, 'special'); G.flash(tex(state, 'Special'), x, y, 40, 260, .6, .9, 0xffffff, {spin: 3}); }
  b.cool -= dt*(b.drive > 0 ? s.DriveRate : 1); let guard = 0;
  while (b.cool <= 0 && guard++ < 4) {
   b.cool += s.AttackInterval; b.shots++; const soft = list.filter(weakened), pool = lead(soft.length ? soft : list), bolts = s.TwinEvery && b.shots%s.TwinEvery === 0 ? 2 : 1;
   for (let k = 0; k < bolts; k++) {
    const e = pool[(b.shots+k)%Math.min(pool.length, 3)], from = module_(state, b, (b.shots+k)%s.Modules, s.Modules, 1.05, .3);
    const strike = (q, ex, ey, live, ratio) => { const weak = weakened(q); hit(state, q, s.Damage*ratio*(weak ? 1+s.WeakBonus : 1)); G.vulnerable(q, keyOf(state, 'bolt'), s.Vulnerability, 1.4); burst(state, ex, ey, weak ? 34 : 24, .16, .75);
     if (ratio < 1 || !s.RicochetRatio) return; const n = near(live, ex, ey, 120).find(o => o !== q); if (n) { count(state, 'Ricochet'); shoot(state, [ex, ey], n, {speed: s.ProjectileSpeed, size: 12, done: (r, rx, ry, l) => strike(r, rx, ry, l, s.RicochetRatio)}); } };
    shoot(state, from, e, {speed: s.ProjectileSpeed, size: 15, done: (q, ex, ey, live) => strike(q, ex, ey, live, 1)});
   }
   if (b.shots%2 === 0) sound(state, 'fire', 'fire'); if (b.shots%9 === 0) sound(state, 'impact', 'impact');
  }
 },

 'g-plague'(state, s, b, dt, enemies, x, y) {
  b.cool -= dt; const t = hold(b, state, s, enemies, x, y); b.hot = t ? clamp(1-b.cool/.5, 0, 1) : 0;
  b.zones = (b.zones || []).filter(z => { if (G.fields.includes(z)) return true; if (s.EruptRatio && z.age > 1 && own(state)) { count(state, 'Eruption'); burst(state, z.x, z.y, s.BlastRadius*2.6, .5, 1); sound(state, 'special', 'impact'); for (const e of near(enemies, z.x, z.y, s.BlastRadius*1.2)) { hit(state, e, s.Damage*s.EruptRatio); poison(state, e, s); } } return false; });
  if (every(b, 'soak', .5, dt)) for (const z of b.zones) for (const e of near(enemies, z.x, z.y, s.BlastRadius)) poison(state, e, s);
  if (!t || !turn(state, s, t, dt, 180) || b.cool > 0) return;
  b.cool = s.AttackInterval; b.shots++; b.kick = 1; const from = muzzle(state), flight = clamp(Math.hypot(at(t)[0]-x, at(t)[1]-y)/s.ProjectileSpeed, .4, .95);
  burst(state, ...from, 60, .25); sound(state, 'fire', 'fire');
  shoot(state, from, t, {point: nb.predict(t, flight), flight, arc: 60, speed: s.ProjectileSpeed, size: 34, done: (_, ex, ey, live) => {
   burst(state, ex, ey, s.BlastRadius*2.2, .5); sound(state, 'impact', 'impact'); for (const e of near(live, ex, ey, s.BlastRadius)) { hit(state, e, s.Damage); poison(state, e, s); }
   if (b.zones.length >= s.ZoneLimit) { const z = b.zones[0]; z.left = 0; }
   b.zones.push(zone(state, 'zone', ex, ey, {Radius: s.BlastRadius, Slow: s.Slow, Vulnerability: s.ZoneVulnerability}, s.ZoneSeconds)); gf.metrics.zones = (gf.metrics.zones || 0)+1;
  }});
 },

 'g-vortex'(state, s, b, dt, enemies, x, y) {
  aura(state, b, 'field', {Radius: s.AttackRange, Slow: s.Slow, Vulnerability: s.FieldVulnerability}, {Alpha: .72});
  const list = near(enemies, x, y, s.AttackRange); b.hot = list.length ? .6 : 0; if (!list.length) return;
  if (every(b, 'soak', s.AttackInterval, dt)) for (const e of list) { hit(state, e, s.Damage); poison(state, e, s); }
  if (every(b, 'swirl', 1.6, dt)) sound(state, 'fire', 'fire');
  if (s.PodEvery && every(b, 'pod', s.PodEvery, dt)) { b.shots++; const e = lead(list)[0], n = [3, 4, 6, 8][state.tier-1]; count(state, 'Pod');
   shoot(state, module_(state, b, b.shots%n, n, .84), e, {speed: 560, size: 26, done: (q, ex, ey, live) => { burst(state, ex, ey, 70, .3); sound(state, 'impact', 'impact'); hit(state, q, s.PodDamage); for (const o of near(live, ex, ey, 46)) if (o !== q) hit(state, o, s.PodDamage*.4); }}); }
  if (s.TideEvery && every(b, 'tide', s.TideEvery, dt)) { count(state, 'Tide'); sound(state, 'special'); b.kick = 1.5; G.flash('GS_Collapse', x, y, s.AttackRange*2.1, 80, .5, 1, ui(state), {spin: 5}); G.wave(state.tower, keyOf(state, 'tide'), x, y, {Radius: s.AttackRange, Targets: 40, RootTargets: 12, Damage: s.TideDamage, Root: s.Root, Fusion: true, TravelSeconds: .3}, {Texture: tex(state, 'Special'), Alpha: 1, Z: 2}); }
 },

 'g-supernova'(state, s, b, dt, enemies, x, y) {
  const crowd = e => near(enemies, ...at(e), s.BlastRadius).length; b.cool -= dt; if (b.cool <= .2 && b.cool+dt > .2) b.target = null;
  const t = hold(b, state, s, enemies, x, y, crowd); b.hot = t ? clamp(1-b.cool/.7, 0, 1) : 0;
  if (!t || !turn(state, s, t, dt, 160) || b.cool > 0) return;
  b.cool = s.AttackInterval; b.shots++; b.kick = 1.5; const nova = s.NovaEvery && b.shots%s.NovaEvery === 0, k = nova ? s.NovaRatio : 1, R = s.BlastRadius*(nova ? 1.35 : 1), from = muzzle(state), flight = clamp(Math.hypot(at(t)[0]-x, at(t)[1]-y)/s.ProjectileSpeed, .5, 1.05);
  burst(state, ...from, 90, .3); sound(state, 'fire', 'fire'); if (nova) count(state, 'Hypernova');
  const blast = (ex, ey, live, radius, damage, main) => { burst(state, ex, ey, radius*2.2, .5, 1); for (const e of near(live, ex, ey, radius)) { hit(state, e, damage); poison(state, e, s); G.vulnerable(e, keyOf(state, 'nova'), s.Vulnerability, 3); }
   if (main && s.EmberRatio) { count(state, 'Ember'); zone(state, 'ember', ex, ey, {Radius: radius*.8, DPS: s.Damage*s.EmberRatio}, 2.5); } };
  shoot(state, from, t, {point: nb.predict(t, flight+.25), flight, arc: 110, speed: s.ProjectileSpeed, size: nova ? 64 : 46, done: (_, ex, ey, live) => {
   G.flash('GS_Collapse', ex, ey, R*2.3, 24, .3, 1, ui(state), {spin: 8}); for (const e of near(live, ex, ey, R*1.1)) G.slow(e, keyOf(state, 'inhale'), s.Slow, 1.2, true);
   later(.3, now => { sound(state, nova ? 'special' : 'impact', 'impact'); if (nova) G.flash(tex(state, 'Special'), ex, ey, 60, R*2.8, .7, 1, 0xffffff, {spin: 1}); blast(ex, ey, now, R, s.Damage*k, true);
    for (let i = 0; i < s.Shards; i++) { const a = TAU*i/s.Shards+b.shots, px = ex+Math.cos(a)*R*.95, py = ey+Math.sin(a)*R*.95; shoot(state, [ex, ey], null, {point: [px, py], flight: .35, arc: 34, speed: 1, size: 24, done: (_q, qx, qy, l) => { if (i === 0) count(state, 'Scatter'); blast(qx, qy, l, R*.55, s.Damage*s.ShardRatio, false); }}); } });
  }});
 },

 'g-decay'(state, s, b, dt, enemies, x, y) {
  const cores = b.cores || (b.cores = []); while (cores.length < s.Modules) cores.push({held: 0}); const list = near(enemies, x, y, s.AttackRange), taken = new Set(), now = E().time; b.beams = []; b.hot = list.length ? .6 : 0;
  for (const c of cores) if (c.e) {
   if (c.e.getUniqueId() === c.id && alive(c.e) && list.includes(c.e)) { taken.add(c.e); continue; }
   if (s.BurstDamage && c.at && !(c.e.getUniqueId() === c.id && alive(c.e))) { count(state, 'Contagion'); burst(state, ...c.at, s.BurstRadius*2.1, .4, 1); sound(state, 'impact', 'impact'); for (const e of near(enemies, ...c.at, s.BurstRadius)) { hit(state, e, s.BurstDamage); poison(state, e, s); } }
   c.e = null; c.held = 0;
  }
  const free = list.filter(e => !taken.has(e)).sort((p, q) => health(q)-health(p)), n = ticks(b, s, dt);
  cores.forEach((c, k) => {
   if (!c.e) { c.e = free.shift() || list[k%Math.max(1, list.length)] || null; if (!c.e) return; c.id = c.e.getUniqueId(); c.held = 0; sound(state, 'fire', 'fire'); }
   c.held += dt; c.at = at(c.e); const ramp = 1+s.RampMax*Math.min(1, c.held/s.RampSeconds), from = module_(state, b, k, s.Modules, .86, .6);
   beam(b, from[0], from[1], ...c.at, .35+.4*(ramp-1), {wave: 10});
   for (let i = 0; i < n; i++) burn(state, c.e, s.Damage*ramp);             // armor counts per second of contact, like every beam
   if (n) { G.vulnerable(c.e, keyOf(state, 'core'), s.Vulnerability, .5); if (!c.next || now >= c.next) { c.next = now+.5; poison(state, c.e, s); } }
  });
  if (s.RuinEvery && list.length && every(b, 'ruin', s.RuinEvery, dt)) { count(state, 'Ruin'); sound(state, 'special'); const done = new Set(); for (const c of cores) if (c.e && c.at) { G.flash(tex(state, 'Special'), ...c.at, 30, 210, .5, 1, 0xffffff, {spin: 2}); for (const e of near(enemies, ...c.at, 95)) if (!done.has(e)) { done.add(e); hit(state, e, s.RuinDamage); } } }
 },

 'g-eclipse'(state, s, b, dt, enemies, x, y) {
  const t = hold(b, state, s, enemies, x, y); b.beams = []; b.total = Math.max(0, (b.total || 0)-dt);
  if (!t) { b.on = false; b.hot = 0; return; }
  if (!turn(state, s, t, dt, 260)) return; if (!b.on) { b.on = true; sound(state, 'fire', 'fire'); }
  b.held += dt; const p = Math.min(1, b.held/s.RampSeconds); b.hot = .5+.5*p;
  if (s.EclipseEvery && every(b, 'total', s.EclipseEvery, dt)) { b.total = s.EclipseSeconds; count(state, 'TotalEclipse'); sound(state, 'special'); G.flash(tex(state, 'Special'), x, y, 60, 320, .7, 1, 0xffffff, {spin: 1}); }
  const n = ticks(b, s, dt), from = muzzle(state), [tx, ty] = at(t), total = b.total > 0, dmg = s.Damage*(1+s.RampMax*p)*(total ? s.EclipseRatio : 1), a = Math.atan2(ty-y, tx-x), L = s.AttackRange*1.15;
  if (total) beam(b, ...from, x+Math.cos(a)*L, y+Math.sin(a)*L, 3.4); else beam(b, ...from, tx, ty, .9+.5*p, {end: true});
  const bends = []; if (!total) { let cx = tx, cy = ty; for (let i = 0; i < s.Bends; i++) { const e = near(enemies, cx, cy, 130).filter(o => o !== t && !bends.includes(o)).sort((q, r) => gap(cx, cy, q)-gap(cx, cy, r))[0]; if (!e) break; const [ex, ey] = at(e); beam(b, cx, cy, ex, ey, .6, {bow: 18*(i%2 ? -1 : 1), end: true}); bends.push(e); cx = ex; cy = ey; } if (bends.length && n) count(state, 'Refraction'); }
  for (let i = 0; i < n; i++) { if (total) for (const e of onLine(enemies, x, y, a, L, s.EclipseWidth)) burn(state, e, dmg, .3); else { burn(state, t, dmg, .2); for (const e of bends) burn(state, e, dmg*s.BendRatio, .2); } }
  if (n) for (const e of [t, ...bends]) G.slow(e, keyOf(state, 'beam'), s.Slow, .5, true);
 },

 'g-lance'(state, s, b, dt, enemies, x, y) {
  const t = hold(b, state, s, enemies, x, y, e => e.getBehavior('Health').MaxHealth()*1e3+health(e)); b.beams = [];
  if (!t) { b.on = false; b.hot = 0; return; }
  if (!turn(state, s, t, dt, 200)) return; if (!b.on) { b.on = true; sound(state, 'fire', 'fire'); }
  b.held += dt; const p = Math.min(1, b.held/s.RampSeconds), n = ticks(b, s, dt), from = muzzle(state), [tx, ty] = at(t), a = Math.atan2(ty-y, tx-x), L = s.AttackRange*1.15, dmg = s.Damage*(1+s.RampMax*p); b.hot = p;
  if (s.PierceRatio) beam(b, tx, ty, x+Math.cos(a)*L, y+Math.sin(a)*L, .35); beam(b, ...from, tx, ty, .4+.45*p, {end: true, sharp: true});
  const behind = s.PierceRatio ? onLine(enemies, x, y, a, L, 14).filter(e => e !== t && gap(x, y, e) > gap(x, y, t)) : []; if (behind.length && n) count(state, 'Needle');
  for (let i = 0; i < n; i++) { burn(state, t, dmg, s.ArmorSear); for (const e of behind) burn(state, e, dmg*s.PierceRatio, s.ArmorSear); }
  if (n) G.vulnerable(t, keyOf(state, 'needle'), s.Vulnerability, .5);
  if (s.CollapseEvery && p >= 1 && every(b, 'collapse', s.CollapseEvery, dt)) { count(state, 'Collapse'); sound(state, 'special', 'impact'); G.flash('GS_Collapse', tx, ty, 120, 14, .28, 1, ui(state), {spin: 7}); later(.28, () => { if (alive(t)) { const [ex, ey] = at(t); burst(state, ex, ey, 110, .4, 1); hit(state, t, s.CollapseDamage, s.ArmorSear); } }); }
 },

 'g-lens'(state, s, b, dt, enemies, x, y) {
  aura(state, b, 'field', {Radius: s.AttackRange, Slow: s.Slow, Vulnerability: s.Vulnerability}, {Alpha: .55});
  const list = lead(near(enemies, x, y, s.AttackRange)); b.beams = []; b.conv = Math.max(0, (b.conv || 0)-dt); b.hot = list.length ? .5 : 0; if (!list.length) { b.on = false; return; }
  if (!b.on) { b.on = true; sound(state, 'fire', 'fire'); }
  if (s.ConvergeEvery && every(b, 'conv', s.ConvergeEvery, dt)) { b.conv = s.ConvergeSeconds; b.prey = null; count(state, 'Convergence'); sound(state, 'special'); G.flash(tex(state, 'Special'), x, y, 300, 50, .6, 1, 0xffffff, {spin: 2}); }
  const n = ticks(b, s, dt), prey = b.conv > 0 ? hold(b, state, s, enemies, x, y, health, 'prey') : null, share = new Map(), aims = [];
  for (let k = 0; k < s.Modules; k++) { const e = prey || list[k%list.length]; aims.push(e); share.set(e, (share.get(e) || 0)+1); }
  aims.forEach((e, k) => { const from = module_(state, b, k, s.Modules, 1.0, Math.PI/2), [ex, ey] = at(e); beam(b, x, y, from[0], from[1], .22); beam(b, from[0], from[1], ex, ey, prey ? .7 : .4, {end: true});
   for (let i = 0; i < n; i++) burn(state, e, s.Damage*(1+s.ConvergeBonus*(share.get(e)-1))*(prey ? s.ConvergeRatio : 1), .2); });
 },

 'g-prismatic'(state, s, b, dt, enemies, x, y) {
  aura(state, b, 'field', {Radius: s.AttackRange, Slow: s.Slow}, {Alpha: .5});
  const list = lead(near(enemies, x, y, s.AttackRange)), n = ticks(b, s, dt); b.beams = []; b.storm = Math.max(0, (b.storm || 0)-dt); b.hot = list.length ? .6 : 0; if (!list.length && !b.storm) { b.on = false; return; }
  if (!b.on) { b.on = true; sound(state, 'fire', 'fire'); }
  if (s.StormEvery && every(b, 'storm', s.StormEvery, dt)) { b.storm = s.StormSeconds; count(state, 'Maelstrom'); sound(state, 'special'); G.flash(tex(state, 'Special'), x, y, 60, 320, .7, 1, 0xffffff, {spin: 4}); }
  const hues = [0xff8fe0, 0x8fe6ff, 0xffe08a, 0xb79bff, 0x9dffb8, 0xffa98a];
  if (b.storm > 0) {                                                      // the six beams turn with the prism wheel
   for (let k = 0; k < s.Modules; k++) { const [mx, my, a] = module_(state, b, k, s.Modules, .86), L = s.AttackRange; beam(b, mx, my, x+Math.cos(a)*L, y+Math.sin(a)*L, .9, {tint: hues[k]}); if (n) for (const e of onLine(enemies, x, y, a, L, 26)) burn(state, e, s.Damage*s.StormRatio*n*2, .2); }
   return;
  }
  for (let k = 0; k < s.Modules; k++) {
   let e = list[k%list.length], from = module_(state, b, k, s.Modules, .86), ratio = 1; const seen = new Set();
   for (let h = 0; h <= s.Hops && e; h++) { seen.add(e); const [ex, ey] = at(e); beam(b, from[0], from[1], ex, ey, .6*Math.sqrt(ratio), {tint: hues[(k+h)%6], end: true, bow: h ? 14 : 0}); for (let i = 0; i < n; i++) burn(state, e, s.Damage*ratio, .2); if (h && n) count(state, 'Hop');
    ratio *= s.HopRatio; from = [ex, ey]; e = s.Hops ? near(enemies, ex, ey, s.HopReach).find(o => !seen.has(o)) : null; }
  }
 },
};

gf.tick = (state, dt, enemies) => {
 bind();
 const b = brain(state), [x, y] = place.center(state.tower), off = stopped(state.tower);
 b.beams = []; if (off) { b.hot = 0; b.on = false; return; }                // stunned / frozen: fields drop, nothing fires
 b.orbit += dt*(.35+.5*b.hot)*(b.drive > 0 || b.storm > 0 ? 3 : 1);
 K[state.stats.Kit](state, state.stats, b, dt, enemies, x, y); gf.metrics.kits[state.id] = (gf.metrics.kits[state.id] || 0)+1;
 state.tower.getVariables().get('TargetId').setNumber(b.target?.id || 0); state.tower.getVariables().get('ShotCounter').setNumber(b.shots);
 const want = b.hot > .9 || b.beams.length ? 'Firing' : b.hot > .05 ? 'AimReady' : 'Idle'; E().motion(state, want);
};
gf.step = (dt, enemies) => {
 const now = E().time; for (const t of [...gf.tasks]) if (now >= t.at) { gf.tasks.splice(gf.tasks.indexOf(t), 1); t.run(enemies); }
 for (const q of [...gf.shots]) moveShot(q, dt, enemies);
};

// ---------------------------------------------------------------- pictures
function sprite(path, add) { const s = new PIXI.Sprite(G.texture(path)); s.anchor.set(.5); if (add) s.blendMode = PIXI.BLEND_MODES.ADD; return s; }
function dress(state) {                                                    // crown under the head, void and rings above it
 const v = state.gfView = {tier: state.tier, rings: []}, A = art(state), cell = n => { const r = state.art.layers[n]; if (!r) return null; const s = new PIXI.Sprite(E().texture({file: state.art.clips.Idle.file, frames: [r]}, 0)); s.anchor.set(.5); return s; };
 const root = state.root; v.crown = cell('crown'); v.hole = new PIXI.Container(); v.disc = sprite(A.disc, true); v.core = sprite(FXV.Void, false); v.hole.addChild(v.disc, v.core); v.hole.scale.set(1);
 if (v.crown) root.addChildAt(v.crown, root.getChildIndex(state.turret)); root.addChild(v.hole); for (const n of ['ring0', 'ring1', 'ring2']) { const s = cell(n); if (s) { root.addChild(s); v.rings.push(s); } }
 v.list = [v.crown, v.hole, ...v.rings].filter(Boolean); const p = state.art.hole; v.disc.width = v.disc.height = p*2.35/.36; v.core.width = v.core.height = p*2/.81; v.d = v.disc.scale.x; v.c = v.core.scale.x; return v;
}
const FXV = {Void: scene.getVariables().get('GravitySpireConfig').toJSObject().Effects.GS_Void || 'GS_Void'};
const SPIN = [.5, -.38, .24];
gf.render = () => {
 bind();
 const ev = E(), dt = scene.getTimeManager().getElapsedTime()/1000, T = ev.time; gf.firing = gf.humming = 0;
 for (const state of ev.rigs.values()) {
  if (!gf.owns(state)) continue; const b = brain(state), A = art(state);
  let v = state.gfView; if (v && v.tier !== state.tier) { for (const s of v.list) s.destroy({children: true, texture: false, baseTexture: false}); v = null; } v = v || dress(state);
  const off = stopped(state.tower), live = off ? .25 : 1; b.kick = Math.max(0, b.kick-dt*3.2); b.spin += dt*live*(1+1.6*b.hot);
  if (v.crown) v.crown.rotation = b.orbit; v.rings.forEach((r, i) => { r.rotation = b.spin*SPIN[i]; });
  const a = state.facing*D2R, back = b.kick*7; state.turret.position.set(A.head ? -Math.cos(a)*back : 0, A.head ? -Math.sin(a)*back : 0);
  const beat = 1+.035*Math.sin(b.spin*2.2)+.14*b.kick+.1*b.hot; v.disc.rotation = -b.spin*1.1; v.disc.scale.set(v.d*beat); v.disc.alpha = off ? .35 : .85+.15*b.hot; v.core.scale.set(v.c*(1+.05*b.kick));
  if (A.hum && !off) gf.humming++;
  // beams: pooled strips per tower
  const pool = b.strips || (b.strips = []), show = state.tower.isHidden() ? [] : b.beams; if (A.beam && show.length) gf.firing++;
  if (!b.cleanup) { b.cleanup = () => { for (const p of pool) for (const s of [p.glow, p.core, p.end]) if (!s.destroyed) s.destroy(); pool.length = 0; }; state.tower.registerDestroyCallback(b.cleanup); }
  for (let i = 0; i < Math.max(pool.length, show.length); i++) {
   let p = pool[i]; const q = show[i]; if (!p) { p = pool[i] = {glow: sp.strip('SP_BeamGlow', layer()), core: sp.strip('SP_BeamCore', layer()), end: sprite(A.vfx.Impact, true)}; layer().addChild(p.end); }
   p.glow.visible = p.core.visible = p.end.visible = !!q; if (!q) continue; const f = .88+.12*Math.sin(T*29+i);
   p.glow.tint = q.tint || ui(state); p.core.tint = q.tint || pale(ui(state)); const sway = (q.wave || 0)*Math.sin(T*7+i*2)*.2;
   sp.drawStrip(p.glow, q.x0, q.y0, q.x1+sway, q.y1+sway, 52*q.w*(1+.12*Math.sin(T*6+i)), .62*f); sp.drawStrip(p.core, q.x0, q.y0, q.x1, q.y1, (q.sharp ? 13 : 19)*q.w, f);
   p.end.visible = !!q.end; if (q.end) { p.end.position.set(q.x1, q.y1); p.end.width = p.end.height = (30+26*q.w)*f; p.end.rotation = T*2+i; p.end.alpha = .9; }
  }
 }
 for (const q of gf.shots) {
  if (!q.view) { q.view = sprite(tex(q.state, 'Shot'), false); layer().addChild(q.view); }
  q.view.position.set(q.x, q.y); q.view.width = q.view.height = q.size*(q.flight ? 1+.5*Math.sin(Math.PI*Math.min(1, q.age/q.flight)) : 1); q.view.rotation = q.flight ? q.age*5 : q.angle+Math.PI/2;
 }
 for (const l of [...gf.lines]) {
  l.age += dt; const p = l.age/l.life; if (p >= 1) { l.views?.forEach(v => v.destroy()); gf.lines.splice(gf.lines.indexOf(l), 1); continue; }
  if (!l.views) { l.views = [sp.strip('SP_BeamGlow', layer()), sp.strip('SP_BeamCore', layer())]; l.views[0].tint = l.a; l.views[1].tint = l.b; }
  sp.drawStrip(l.views[0], l.x0, l.y0, l.x1, l.y1, l.width*2.4*(1-.5*p), .85*(1-p)); sp.drawStrip(l.views[1], l.x0, l.y0, l.x1, l.y1, l.width*(1-.8*p), 1-p*p);
 }
};
let root = null;
function layer() { if (!root) { root = new PIXI.Container(); root.zIndex = 15001; root.interactive = false; root.interactiveChildren = false; scene.getLayer('').getRenderer().getRendererObject().addChild(root); } return root; }
gf.reset = () => {
 for (const q of [...gf.shots]) dropShot(q); gf.tasks.length = 0; for (const l of gf.lines) l.views?.forEach(v => v.destroy()); gf.lines.length = 0;
 for (const state of E()?.rigs.values() || []) if (state.gf) Object.assign(state.gf, {beams: [], clocks: {}, target: null, prey: null, cores: null, zones: [], marks: null, cool: 0, held: 0, hot: 0, drive: 0, storm: 0, total: 0, conv: 0, pressure: 0, on: false});
 gf.firing = gf.humming = 0;
};
gf.dispose = () => { if (gf.disposed) return; gf.reset(); gf.disposed = true; root?.destroy({children: true, texture: false, baseTexture: false}); root = null; };
if (!gdjs.__gravityFusionCleanup) { gdjs.__gravityFusionCleanup = true; gdjs.callbacksRuntimeSceneUnloading.push(s => s.__gravityFusion?.dispose()); }
