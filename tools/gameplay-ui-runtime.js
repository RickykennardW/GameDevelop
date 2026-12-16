// Gameplay UI presentation layer (runs after the native shop refresh). Draws only: HUD compartment dividers and
// resource feedback, tower card states, primary-button glow and header ornaments. No input, no gameplay state.
const scene = runtimeScene, sv = scene.getVariables(), shop = scene.__towerShopUI;
const get = name => scene.getObjects(name), first = name => get(name)[0];
if (shop && first("HUDPanel")) {
  const uiLayer = scene.getLayer("UI").getRenderer().getRendererObject();
  const listLayer = scene.getLayer("TowerShopList").getRenderer().getRendererObject();
  let g = scene.__gameplayUI;
  if (!g || g.uiLayer !== uiLayer) {
    let family = "serif";
    try { family = scene.getGame().getFontManager().getFontFamily("assets/fonts/Inter.woff2") || family; } catch (e) {}
    g = scene.__gameplayUI = { uiLayer, listLayer, family, cards: [], last: null, pulse: { gold: 0, lives: 0, wave: 0 }, time: 0 };
    g.hud = new PIXI.Graphics(); g.hud.zIndex = 5.5; uiLayer.addChild(g.hud);
    g.list = new PIXI.Graphics(); g.list.zIndex = 1000; listLayer.addChild(g.list);
    const label = (text, size, fill) => { const t = new PIXI.Text(text, { fontFamily: family, fontSize: size * 2, fontWeight: "bold", fill, letterSpacing: 1 }); t.scale.set(.5); t.anchor.set(.5, .5); t.zIndex = 1001; t.visible = false; listLayer.addChild(t); return t; };
    g.controls = new PIXI.Graphics(); g.controls.zIndex = 8; uiLayer.addChild(g.controls);
    const uiText = (size, fill) => { const t = new PIXI.Text("", { fontFamily: family, fontSize: size * 2, fontWeight: "600", fill, letterSpacing: .6 }); t.scale.set(.5); t.zIndex = 61; t.visible = false; uiLayer.addChild(t); return t; };
    g.tipBox = new PIXI.Graphics(); g.tipBox.zIndex = 60; uiLayer.addChild(g.tipBox);
    g.tip = uiText(11, 0xece2cc); g.tip.style.wordWrap = true; g.tip.style.wordWrapWidth = 372; g.tip.style.lineHeight = 29;
    g.active = uiText(9, 0xe7dcff); g.active.zIndex = 9; g.active.anchor.set(.5); g.hover = { id: "", age: 0 };
    g.tags = [];
    g.tag = i => g.tags[i] || (g.tags[i] = { placing: label("PLACING", 8, 0xf3dfa8), locked: label("LOCKED", 8, 0xc9bfd6) });
    uiLayer.sortableChildren = true; listLayer.sortableChildren = true;
    if (!gdjs.__gameplayUICallbacks) { gdjs.__gameplayUICallbacks = true; gdjs.callbacksRuntimeSceneUnloading.push(s => { const u = s.__gameplayUI; if (u) { u.hud.destroy(); u.list.destroy(); for (const o of [u.controls, u.tipBox, u.tip, u.active]) o.destroy(); u.tags.forEach(t => { t.placing.destroy(); t.locked.destroy(); }); s.__gameplayUI = null; } }); }
  }
  // Text is rasterised at the UI scale (and device pixel ratio) so labels stay sharp on large windows.
  const resolution = Math.min(4, Math.ceil((shop.uiScale || 1) * (window.devicePixelRatio || 1) * 2) / 2 + .5);
  g.textCheck = (g.textCheck || 0) + 1;            // re-check every 30 frames: audio labels are created lazily
  if (g.resolution !== resolution || g.textCheck % 30 === 1) {
    g.resolution = resolution;
    for (const name of ["MoneyText", "LivesText", "WaveText", "AssetPanelTitle", "AssetPanelSubtitle", "ShopPlayLabel", "ShopSpeedBadge", "ShopIndexLabel", "AssetTowerLabel", "AssetTowerPrice", "AudioText"])
      for (const o of get(name)) { const r = o.getRendererObject && o.getRendererObject(); if (r && r.resolution !== resolution) { r.resolution = resolution; r.dirty = true; } }
    g.tags.forEach(t => { t.placing.resolution = resolution; t.locked.resolution = resolution; }); g.tip.resolution = g.active.resolution = Math.max(1, resolution / 2);
  }
  const time = scene.getTimeManager(), dt = Math.min(.1, time.getElapsedTime() / 1000 / Math.max(.001, time.getTimeScale()));
  g.time += dt;
  const ease = (value, target, rate) => value + (target - value) * Math.min(1, dt * rate);
  const GOLD = 0xc9a45c, GOLD_LIGHT = 0xf1d896, GOLD_DARK = 0x6f5630, VIOLET = 0x8d5cf0, RED = 0xe0464f;

  // ---------------------------------------------------------------- Resource HUD
  const money = sv.get("Money").getAsNumber(), lives = sv.get("Lives").getAsNumber(), wave = sv.get("Wave").getAsNumber();
  if (g.last) {
    if (money > g.last.money) g.pulse.gold = 1;
    if (lives < g.last.lives) g.pulse.lives = 1;
    if (wave !== g.last.wave) g.pulse.wave = 1;
  }
  g.last = { money, lives, wave };
  for (const k in g.pulse) g.pulse[k] = Math.max(0, g.pulse[k] - dt / (k === "lives" ? .7 : .55));
  const hud = first("HUDPanel"), h = g.hud;
  h.clear();
  const hx = hud.getX(), hy = hud.getY(), hw = hud.getWidth(), hh = hud.getHeight(), base = hx - 16;
  const cells = shop.hudColumns ? shop.hudColumns.map(([a, b]) => [base + a, hy, b - a, hh]) : [0, 1, 2].map(i => [hx, hy + 6 + i * 30, hw, 30]);
  const glow = (cell, color, strength) => {
    if (strength <= 0 || cell[2] <= 10) return;
    const [x, y, w, ch] = cell;
    for (let k = 0; k < 4; k++) h.beginFill(color, .07 * strength).drawRoundedRect(x + 5 + k * 2, y + 5 + k * 2, w - 10 - k * 4, ch - 10 - k * 4, 4).endFill();
    h.lineStyle(1, color, .55 * strength).drawRoundedRect(x + 4, y + 4, w - 8, ch - 8, 4).lineStyle(0);
  };
  glow(cells[0], GOLD_LIGHT, g.pulse.gold);
  glow(cells[1], RED, g.pulse.lives);
  glow(cells[2], VIOLET, g.pulse.wave);
  if (shop.hudColumns) {
    for (const [a, b] of shop.hudColumns.slice(1)) {
      if (b <= a) continue;
      const x = base + a;
      h.lineStyle(1, GOLD_DARK, .9).moveTo(x, hy + 9).lineTo(x, hy + hh - 9);
      h.lineStyle(1, GOLD, .35).moveTo(x + 1, hy + 9).lineTo(x + 1, hy + hh - 9).lineStyle(0);
      h.beginFill(GOLD, .9).drawPolygon([x + .5, hy + hh / 2 - 3, x + 3.5, hy + hh / 2, x + .5, hy + hh / 2 + 3, x - 2.5, hy + hh / 2]).endFill();
    }
  }
  // Values: gold reads warm, lives parchment (red while hurt or critical), wave silver-violet.
  const mix = (a, b, t) => a.map((v, i) => Math.round(v + (b[i] - v) * t)).join(";");
  const critical = lives > 0 && lives <= 5;
  const moneyColor = mix([246, 220, 150], [255, 248, 214], g.pulse.gold);
  const moneyText = first("MoneyText");
  const feedback = scene.__freePlacement?.feedback;
  if (feedback) feedback.moneyColor = moneyColor;               // the not-enough-gold flash restores to this colour
  if (!feedback || !feedback.remaining) moneyText.setColor(moneyColor);
  first("LivesText").setColor(mix(critical ? [255, 140, 136] : [236, 226, 212], [255, 92, 92], g.pulse.lives));
  first("WaveText").setColor(mix([214, 204, 236], [232, 214, 255], g.pulse.wave));
  get("HUDIcon").forEach((icon, i) => {
    if (i === 2) icon.hide(!!scene.__campaignRun?.level.Survival);   // the evacuation has a countdown, not waves
    const p = [g.pulse.gold, g.pulse.lives, g.pulse.wave][i] || 0;
    const size = 26 + 4 * Math.sin(Math.min(1, p) * Math.PI);   // the shop runtime re-lays the 26 px icon every frame
    icon.setPosition(icon.getX() - (size - 26) / 2, icon.getY() - (size - 26) / 2); icon.setWidth(size); icon.setHeight(size);
  });

  // ---------------------------------------------------------------- Shop header + primary button
  const fusion = sv.get("FusionActive").getAsBoolean(), geo = shop.geometry;
  const state = shop.playState, control = scene.__waveControl, ended = state.id === "ended";
  const play = first("ShopPlayButton");
  if (state.id === "play" && state.enabled) {   // ready to launch: one soft breathing halo
    const k = .5 + .5 * Math.sin(g.time * 3.2);
    h.lineStyle(2, GOLD_LIGHT, .06 + .18 * k).drawRoundedRect(play.getX() - 2.5, play.getY() - 2.5, play.getWidth() + 5, play.getHeight() + 5, 10).lineStyle(0);
  }
  const archive = first("ShopIndexButton");
  if (shop.overIndex && !fusion) h.lineStyle(1.5, GOLD_LIGHT, .3).drawRoundedRect(archive.getX() - 2, archive.getY() - 2, archive.getWidth() + 4, archive.getHeight() + 4, 9.5).lineStyle(0);

  // ---------------------------------------------------------------- Wave, speed and Auto controls
  const c = g.controls; c.clear(); c.alpha = fusion ? .4 : 1;   // Fusion mode pauses these buttons: dimmed, never empty
  const tri = (x, y, r, color) => c.beginFill(color).drawPolygon([x - r * .75, y - r, x + r * .85, y, x - r * .75, y + r]).endFill();
  const ink = state.enabled ? 0x34220a : state.id === "next" ? 0x5a4526 : 0x281e14, ix = shop.playIconX, iy = shop.playIconY;
  if (state.id === "play") tri(ix, iy, 7.5, ink);
  else if (state.id === "survival") c.lineStyle(2, ink).drawCircle(ix, iy, 7).moveTo(ix, iy - 4).lineTo(ix, iy).lineTo(ix + 3.4, iy + 2).lineStyle(0);
  else if (!ended) { tri(ix - 7, iy, 6.5, ink); tri(ix + 2, iy, 6.5, ink); c.beginFill(ink).drawRect(ix + 8.5, iy - 6.5, 2.6, 13).endFill(); }   // skip forward
  // Guard after a start: the button refills, so a short wait reads as a wait and not as a broken button.
  if (state.id === "next" && control.cooldown > 0) c.beginFill(0x34220a, .5).drawRect(play.getX() + 10, play.getY() + play.getHeight() - 6, (play.getWidth() - 20) * (1 - control.cooldown / control.config.CallCooldown), 2).endFill();
  shop.playPulse = Math.max(0, (shop.playPulse || 0) - dt * 2.6);
  if (shop.playPulse > 0) { const q = 1 - shop.playPulse; c.lineStyle(2, GOLD_LIGHT, shop.playPulse).drawRoundedRect(play.getX() - 2 - q * 6, play.getY() - 2 - q * 6, play.getWidth() + 4 + q * 12, play.getHeight() + 4 + q * 12, 10).lineStyle(0); }
  for (const o of shop.options || []) {
    if (!o.rect) continue;
    const [x, y, w, oh] = o.rect, cy = y + oh / 2, hot = shop.overOption === o.id;
    if (hot) c.lineStyle(1.5, GOLD_LIGHT, .3).drawRoundedRect(x - 2, y - 2, w + 4, oh + 4, 8).lineStyle(0);
    if (o.id === "Speed") {           // one, two or three chevrons for 1x, 2x, 4x
      const n = control.config.Speeds.indexOf(control.speed) + 1, left = x + w / 2 - 10 - n * 6;
      for (let i = 0; i < n; i++) c.lineStyle(2.2, i || n > 1 ? GOLD_LIGHT : GOLD, 1).moveTo(left + i * 6, cy - 5).lineTo(left + 5 + i * 6, cy).lineTo(left + i * 6, cy + 5).lineStyle(0);
    } else {                          // repeat arrows; lit, turning and framed while ON
      const on = control.auto, color = on ? GOLD_LIGHT : 0x8b8399, ax = x + 16, turn = on ? g.time * 1.6 : -.4;
      if (on) c.lineStyle(1.5, VIOLET, .85).drawRoundedRect(x + 2, y + 2, w - 4, oh - 4, 6).lineStyle(0).beginFill(VIOLET, .16).drawRoundedRect(x + 3, y + 3, w - 6, oh - 6, 5).endFill();
      for (const half of [0, Math.PI]) {
        const a = turn + half, b = a + 2.3, px = ax + Math.cos(b) * 6, py = cy + Math.sin(b) * 6;
        c.lineStyle(1.8, color).moveTo(ax + Math.cos(a) * 6, cy + Math.sin(a) * 6).arc(ax, cy, 6, a, b).lineStyle(0);
        const t = b + Math.PI / 2; c.beginFill(color).drawPolygon([px + Math.cos(t) * 4.4, py + Math.sin(t) * 4.4, px + Math.cos(b) * 3.2, py + Math.sin(b) * 3.2, px - Math.cos(b) * 3.2, py - Math.sin(b) * 3.2]).endFill();
      }
    }
  }
  // More than one wave on the field: a small tab hanging from the wave counter.
  const waves = control.active(); g.active.visible = waves > 1;
  if (waves > 1) {
    const cell = cells[2], text = waves + " ACTIVE WAVES"; if (g.active.text !== text) g.active.text = text;
    const tw = Math.max(cell[2] - 14, g.active.width + 16), tx = cell[0] + cell[2] / 2, ty = hy + hh + 1;
    h.lineStyle(1, GOLD, .9).beginFill(0x17122b, .94).drawPolygon([tx - tw / 2, ty, tx + tw / 2, ty, tx + tw / 2 - 5, ty + 17, tx - tw / 2 + 5, ty + 17]).endFill().lineStyle(0);
    g.active.position.set(tx, ty + 8);
  }
  // ---------------------------------------------------------------- Tooltips (real time, after a short hover)
  const audio = scene.__audio, over = shop.overIndex ? "Archive" : shop.overPlay ? "Play" : shop.overOption || (audio && !audio.ui.open && audio.ui.hover === "Settings" ? "Settings" : audio && !audio.ui.open && audio.ui.hover === "Speaker" ? "Audio" : "");
  const id = fusion || shop.wasDown || scene.__pauseUI?.active || sv.get("IndexOpen").getAsBoolean() ? "" : over;
  if (g.hover.id !== id) { g.hover.id = id; g.hover.age = 0; } else g.hover.age += dt;
  const tips = { Archive: "Open the Archive.", Speed: "Change game speed: 1x, 2x or 4x.", Auto: "Automatically start the next wave when combat ends.", Settings: "Pause and open gameplay settings.", Audio: "Music and sound volume.",
    Play: { play: "Start the next wave.", next: "Call the next wave early. Remaining enemies will stay on the battlefield.", limit: "Too many waves at once. Clear one before calling another.", boss: "The boss arrives once the battlefield is clear.", story: "Available when this scene ends.", final: "The final wave has started.", survival: "Hold the line until the evacuation ends.", ended: "" }[state.id] };
  const show = id && tips[id] && g.hover.age > .35; g.tip.visible = g.tipBox.visible = !!show; g.tipBox.clear();
  if (show) {
    if (g.tip.text !== tips[id]) g.tip.text = tips[id];
    const alpha = Math.min(1, (g.hover.age - .35) / .12), tw = g.tip.width + 20, th = g.tip.height + 14; let x, y;
    if (id === "Settings" || id === "Audio") {
      const b = audio.geometry()[id === "Settings" ? "settings" : "button"], at = scene.getLayer("UI").convertCoords(b.x, b.y + b.h, 0, [0, 0]); x = at[0]; y = at[1] + 8;
    } else {
      const r = id === "Play" ? [0, play.getY(), 0, play.getHeight()] : id === "Archive" ? [0, archive.getY(), 0, archive.getHeight()] : shop.options.find(o => o.id === id).rect;
      x = shop.root.getX() - tw - 10; y = r[1] + r[3] / 2 - th / 2;
    }
    const b = g.tipBox; b.alpha = g.tip.alpha = alpha;
    b.beginFill(0x000000, .35).drawRoundedRect(x + 2, y + 3, tw, th, 5).endFill().lineStyle(1, GOLD).beginFill(0x100e1f, .97).drawRoundedRect(x, y, tw, th, 5).endFill().lineStyle(0);
    g.tip.position.set(x + 10, y + 7);
  }

  // ---------------------------------------------------------------- Tower cards
  const list = g.list; list.clear();
  const indicator = first("TilePlacement_Indicator"), placing = indicator && !indicator.isHidden() ? indicator.getAnimationName() : "";
  const shopLock = scene.__prologue?.active() ? scene.__prologue.shopLocked : null; // the Prologue unlocks shop cards step by step
  shop.cards.forEach((card, i) => {
    const s = g.cards[i] || (g.cards[i] = { hover: 0, select: 0 });
    const type = card.item.Type, selected = placing === type, locked = !!shopLock && shopLock(type);
    const affordable = money >= card.item.Cost;
    s.hover = ease(s.hover, shop.hovered === i && !locked ? 1 : 0, 14);
    s.select = ease(s.select, selected ? 1 : 0, 12);
    const tags = g.tag(i);
    tags.placing.visible = false; tags.locked.visible = false;
    if (fusion) return;
    const x = card.background.getX(), y = card.background.getY(), w = card.background.getWidth(), ch = card.background.getHeight();
    if (!affordable || locked) list.beginFill(0x05040b, locked ? .62 : .5).drawRect(x + 2, y + 26, w - 4, 60).endFill();   // dims the artwork only; name and red price stay readable
    if (s.hover > .01) {
      for (let k = 0; k < 3; k++) list.lineStyle(1, GOLD_LIGHT, (.36 - k * .1) * s.hover).drawRoundedRect(x + 1.5 + k * 1.5, y + 1.5 + k * 1.5, w - 3 - k * 3, ch - 3 - k * 3, 6);
      list.lineStyle(0);
    }
    if (s.select > .01) {
      const k = .75 + .25 * Math.sin(g.time * 5);
      list.beginFill(VIOLET, .10 * s.select * k).drawRoundedRect(x + 4, y + 4, w - 8, ch - 8, 4).endFill();
      list.lineStyle(1.5, GOLD_LIGHT, .95 * s.select).drawRoundedRect(x + .75, y + .75, w - 1.5, ch - 1.5, 6);
      list.lineStyle(1, VIOLET, .7 * s.select * k).drawRoundedRect(x - 1.5, y - 1.5, w + 3, ch + 3, 7.5).lineStyle(0);
      list.beginFill(0x120c1c, .92 * s.select).lineStyle(1, GOLD, .9 * s.select).drawRoundedRect(x + w / 2 - 25, y + ch - 2, 50, 11, 3).endFill().lineStyle(0);
      tags.placing.position.set(x + w / 2, y + ch + 3.5); tags.placing.alpha = s.select; tags.placing.visible = true;
    }
    if (locked) {
      const cx = x + w / 2, cy = y + 52;
      list.lineStyle(2, 0xc9bfd6, .9).arc(cx, cy - 3, 6, Math.PI, 0).lineStyle(0);
      list.beginFill(GOLD, .95).drawRoundedRect(cx - 8, cy - 3, 16, 12, 2).endFill();
      list.beginFill(0x1a1222, 1).drawCircle(cx, cy + 2, 1.8).endFill();
      tags.locked.position.set(cx, y + 74); tags.locked.visible = true;
    }
  });
}
