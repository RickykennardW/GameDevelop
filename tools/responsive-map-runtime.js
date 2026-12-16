// Responsive two-column shop with one official Star Cannon. All purchase and wave actions stay in the native events below.
const scene = runtimeScene;
const variables = scene.getVariables();
// Independent world presentation controls; combat stats are deliberately separate.
const style=scene.__worldStyle || (scene.__worldStyle={star:2.5,
 enemy:1.55,spawn:5.2,base:2.15,
 props:{Crystal:1.65,Rock:1.75,Ruin:2.30,Shrub:1.65,GoldSmall:1,GoldLarge:1,Aether:1,Debris:1,Boulder:1,Landmark:1},
 footprints:{StarCannonTower:46},cliffUnit:.32});
if(!scene.__worldStyleInitialized){
 for(const [name,radius] of Object.entries(style.footprints)){
  const v=variables.get('TowerFootprints').getChild(name);v.getChild('Radius').setNumber(radius);
  v.getChild('RenderScale').setNumber(style.star);
 }
 scene.__worldStyleInitialized=true;
}
const get = name => scene.getObjects(name);
const first = name => get(name)[0];
const number = name => variables.get(name).getAsNumber();
const boolean = name => variables.get(name).getAsBoolean();
// Auto, speed and the Play state have one owner: tools/wave-control-runtime.js.
const control = scene.__waveControl, syncWaveControl = () => control.sync();
syncWaveControl();
const modal = boolean("IndexOpen") || boolean("AudioUIConsumesClick") || boolean("FusionActive") || boolean('DefeatActive') || boolean('CampaignModal') || boolean('CampaignUIConsumesClick');
let ui = scene.__towerShopUI;
if (!ui || ui.root !== first("TowerShopBox")) {
  ui = scene.__towerShopUI = { root: first("TowerShopBox"), cards: [], wasDown: false, pressedCard: -1, pressedControl: "", dragging: false };
  ui.ensure = (name, index) => {
    let object = get(name).find(object => object.getVariables().get("ShopIndex").getAsNumber() === index);
    if (!object) { object = scene.createObject(name); object.getVariables().get("ShopIndex").setNumber(index); }
    object.setLayer("TowerShopList");
    return object;
  };
  const container = scene.getLayer("TowerShopList").getRenderer().getRendererObject();
  ui.mask = new PIXI.Graphics();
  container.addChild(ui.mask);
  container.mask = ui.mask;
}
// One resize owner. A bounded design canvas scales once through the renderer,
// never from an object's previous size or zoom. Retain the last valid canvas
// while minimized/hidden: native adaptWidth otherwise divides by window height.
const game = scene.getGame();
const viewportWidth = Math.round(gdjs.RuntimeGameRenderer.getWindowInnerWidth());
const viewportHeight = Math.round(gdjs.RuntimeGameRenderer.getWindowInnerHeight());
const viewport = game.__celestialViewport || (game.__celestialViewport = {minWidth:960,minHeight:540,revision:0});
if(game.getAdaptGameResolutionAtRuntime())game.setAdaptGameResolutionAtRuntime(false);
const validViewport=Number.isFinite(viewportWidth)&&Number.isFinite(viewportHeight)&&viewportWidth>=64&&viewportHeight>=64&&!(typeof document!=='undefined'&&document.hidden);
if (validViewport && (viewport.width!==viewportWidth || viewport.height!==viewportHeight)) {
  const factor=Math.max(1,viewport.minWidth/viewportWidth,viewport.minHeight/viewportHeight);
  viewport.width=viewportWidth;viewport.height=viewportHeight;
  viewport.logicalWidth=Math.round(viewportWidth*factor);viewport.logicalHeight=Math.round(viewportHeight*factor);
  viewport.revision++;
}
if(viewport.logicalWidth && (game.getGameResolutionWidth()!==viewport.logicalWidth || game.getGameResolutionHeight()!==viewport.logicalHeight)){
  game.setGameResolutionSize(viewport.logicalWidth,viewport.logicalHeight);
  scene.onGameResolutionResized();
}
{const R=game.getRenderer(),pr=R.getPIXIRenderer(),tr=R.getThreeRenderer?.(),dpr=Math.min(2,Math.max(1,window.devicePixelRatio||1));if(pr&&pr.resolution!==dpr){pr.resolution=dpr;const w=game.getGameResolutionWidth(),h=game.getGameResolutionHeight();if(tr){tr.setPixelRatio(dpr);tr.setSize(w,h,false);}pr.resize(w,h);}const root=scene.getRenderer().getRendererObject();if(root.scale.x!==1||root.scale.y!==1)root.scale.set(1);} // HiDPI: draw at the screen's pixel density (max 2x) so art stays sharp; input stays in CSS pixels. GDevelop scales the scene root by canvas pixels / game width, so it is reset to 1 (PIXI already applies the resolution).
const width = game.getGameResolutionWidth();
const height = game.getGameResolutionHeight();
// UI scale: the HUD and shop are designed on a 1280x720 canvas and grow with larger windows (capped so the
// battlefield keeps its space). UI layer units stay fixed, so every hit area keeps its logical geometry.
const uiScale = viewport.uiScale = Math.max(1, Math.min(1.35, width / 1280, height / 720));
const uiWidth = width / uiScale, uiHeight = height / uiScale;
// UI uses a stable logical shop X outside the buildable world area. Its camera anchors it to screen right.
const sidebarMargin = 8, mapSidebarGap = 10;
const sidebarScreenX = width - (224 + sidebarMargin) * uiScale;
const gameAreaRight = Math.max(1, sidebarScreenX - mapSidebarGap);
const offsetX = 1376 + sidebarMargin - uiWidth;   // UI-layer x shown at the left screen edge
for (const layerName of ["UI", "TowerShopList"]) {
  const layer = scene.getLayer(layerName);
  layer.setCameraZoom(uiScale, 0);
  layer.setCameraX(uiWidth / 2 + offsetX, 0);
  layer.setCameraY(uiHeight / 2, 0);
}
// One reference world, independent of monitor resolution. Fullscreen changes the
// world camera, not route density. World units, footprints and combat ranges stay intact.
const map = scene.getLayer("");
const survivalHUD = !!scene.__campaignRun?.level.Survival, hudFullWidth = survivalHUD ? 236 : 356;   // 1-4 has a countdown instead of waves: no empty third cell
const compactHUD = gameAreaRight < (hudFullWidth + 32) * uiScale;
const hudHeight = (compactHUD ? 104 : 44) * uiScale;
const safeTop = 16 * uiScale + hudHeight + 20;
// HUD overlays the empty upper cliff margin; its input guard remains authoritative.
// On narrow portrait windows reserve the taller HUD band explicitly.
const frameTop = compactHUD ? safeTop : 16;
const mapFrame = { left: 16, top: frameTop, right: Math.max(17,gameAreaRight-16), bottom: Math.max(frameTop+1,height-24) };
if (!ui.level) {
  const campaign=game.__campaign,mission=campaign?.known.get(campaign.active);
  const chapter=mission&&campaign.config.Chapters.find(c=>c.Id===mission.Chapter);
  const maps=variables.get('ChapterMaps').toJSObject();
  const selected=maps.Maps[mission?.MapId||chapter?.MapId||'1-1'];
  const layout=selected||variables.get("LabyrinthMap").toJSObject();
  if(selected){
    scene.__chapterMap={config:selected,scale:maps.Scale,economy:maps.Economy||{}};
    style.enemyVisualMultiplier=maps.Scale.EnemyVisualMultiplier;
    const road=first('Monster_Path');road.setAnimationName(selected.Animation);
    road.setPosition(layout.Surface.left,layout.Surface.top);road.setWidth(layout.Surface.right-layout.Surface.left);road.setHeight(layout.Surface.bottom-layout.Surface.top);
    const ground=first('Ground_Map'),owner=scene.__chapterMap;
    // Config-held textures are not inferred by GDevelop's per-scene preloader.
    // Load just the selected terrain through its native resource manager, keeping
    // the existing valid terrain visible until the asynchronous load completes.
    game.getImageManager().loadResource(selected.Ground).then(()=>{
      if(scene.__chapterMap!==owner||owner.disposed)return;
      ground.setTexture(selected.Ground,scene);owner.groundReady=true;
    });
    // The baked level picture is loaded on demand: only the selected level's image,
    // never all 25, is decoded (keeps scene loading fast and memory bounded).
    if(selected.Image){
      road.setOpacity(0);
      const rect=selected.ImageRect||{x:layout.Surface.left,y:layout.Surface.top,w:layout.Surface.right-layout.Surface.left,h:layout.Surface.bottom-layout.Surface.top};
      game.getImageManager().loadResource(selected.Image).then(()=>{
        if(scene.__chapterMap!==owner||owner.disposed)return;
        const s=new PIXI.Sprite(game.getImageManager().getPIXITexture(selected.Image));
        s.position.set(rect.x,rect.y);s.width=rect.w;s.height=rect.h;s.zIndex=selected.ImageZ??-1;s.interactive=false;
        scene.getLayer('').getRenderer().getRendererObject().addChild(s);owner.mapSprite=s;owner.mapReady=true;
      });
    }
    if(!gdjs.__chapterTerrainCleanup){gdjs.__chapterTerrainCleanup=true;gdjs.callbacksRuntimeSceneUnloading.push(s=>{if(s.__chapterMap){s.__chapterMap.disposed=true;s.__chapterMap.mapSprite?.destroy({texture:false,baseTexture:false});}});}
    for(const [name,point]of [['SpawnMarker',layout.Points[0]],['BaseMarker',layout.Points.at(-1)]]){
      const object=first(name);object.setPosition(point.X-object.getWidth()/2,point.Y-object.getHeight()/2);
      // A chapter spawn/bastion structure stands at this route end: the portal marker stays as the (invisible) blocker.
      if((layout.RouteEnds?.[name==='SpawnMarker'?'Spawn':'Base']||name==='BaseMarker'&&layout.Id==='1-5')&&!object.isHidden())object.hide();
    }
    const props=get('Ground_Decoration').slice();
    props.forEach((object,i)=>{const spec=layout.Decorations[i];if(!spec){object.deleteFromScene();return;}
      const [kind,x,y,scale]=spec;object.setPosition(x-32,y-32);object.getVariables().get('Kind').setString(kind);object.getVariables().get('LocalScale').setNumber(scale);object.getVariables().get('Blocking').setBoolean(kind!=='Shrub'&&!kind.startsWith('Decor'));   // Decor* (e.g. 1-2's ground-level ceremonial platform) never blocks building
    });
  }
  const surface=layout.Surface, unit=style.cliffUnit;
  ui.level={width:layout.Width, rows:layout.MainRows, points:layout.Points,
    surface, length:layout.Length, turns:layout.Turns,
    spawn:[layout.Points[0].X,layout.Points[0].Y],
    base:[layout.Points.at(-1).X,layout.Points.at(-1).Y]};
  // Keep the original cliff extent and viewport framing independent of the route.
  ui.mapBounds={left:surface.left-225*unit-12,top:surface.top-180*unit-12,
    right:surface.right+225*unit+12,bottom:surface.bottom+206*unit+12};
}
const bounds = {...ui.mapBounds};
// Fixed gameplay framing depends only on static map geometry, never on towers/ghosts.
ui.fittedBounds=bounds;
const zoom = Math.max(0.001,Math.min((mapFrame.right-mapFrame.left)/(bounds.right-bounds.left),(mapFrame.bottom-mapFrame.top)/(bounds.bottom-bounds.top)));
{
 // Story camera focus (campaign-story-runtime, Stage 1-3): scene.__cameraFocus={x,y,zoom,k} eases the fixed framing
 // toward a world point (k 0..1). Absent or k 0 leaves the framing exactly as before.

 const cf=scene.__cameraFocus,k=cf&&cf.k>0?Math.min(1,cf.k):0;
 const frameW=mapFrame.right-mapFrame.left,frameH=mapFrame.bottom-mapFrame.top;
 const midX=(mapFrame.left+mapFrame.right)/2,midY=(mapFrame.top+mapFrame.bottom)/2;
 const placed=(x,y,z)=>{map.setCameraZoom(z,0);map.setCameraX(x-(midX-width/2)/z,0);map.setCameraY(y-(midY-height/2)/z,0);};
 if(cf?.cave&&k){
  // Use the actual authored picture during the cave scenes. The gameplay
  // camera still fits the original cliff bounds with its existing margins.
  const image=scene.__chapterMap?.config.ImageRect;
  const b=image?{left:image.x,top:image.y,right:image.x+image.w,bottom:image.y+image.h}:bounds;
  const cover=Math.max(frameW/(b.right-b.left),frameH/(b.bottom-b.top));
  const subjects=cf.subjects||[];
  const xs=subjects.map(a=>a.x),ys=subjects.map(a=>a.y);
  const roomX=Math.max(1,Math.max(...xs)-Math.min(...xs)+120);
  const roomY=Math.max(1,Math.max(...ys)-Math.min(...ys)+180);
  const usableH=frameH*(cf.dialogue?.78:1);
  const target=Math.max(zoom,Math.min(zoom*(cf.reach?2.4:1.7),cover*(cf.reach||1.1),frameW/roomX,usableH/roomY));
  const z=zoom+(target-zoom)*k;
  const clamp=(value,lo,hi)=>Math.max(lo,Math.min(hi,value));
  const axis=(aim,lo,hi,span,subjects,padStart,padEnd)=>{
   const half=span/2;
   if(hi-lo<=span)return (lo+hi)/2;
   const edgeLo=lo+half,edgeHi=hi-half;
   const fitLo=Math.max(edgeLo,Math.max(...subjects)-half+padEnd);
   const fitHi=Math.min(edgeHi,Math.min(...subjects)+half-padStart);
   return fitLo<=fitHi?clamp(aim,fitLo,fitHi):clamp(aim,edgeLo,edgeHi);
  };
  const mapX=(b.left+b.right)/2,mapY=(b.top+b.bottom)/2;
  placed(axis(mapX+(cf.x-mapX)*k,b.left,b.right,frameW/z,xs,36/z,36/z)+(cf.shakeX||0)/z,
   axis(mapY+(cf.y-mapY)*k,b.top,b.bottom,frameH/z,ys,70/z,(cf.dialogue?frameH*.22:36)/z)+(cf.shakeY||0)/z,z);
 }else{
  // Preserve other mission directors and ordinary gameplay framing.
  const z=zoom*(1+((cf?.zoom||1)-1)*k),dx=midX-width/2,dy=midY-height/2;
  const fx=(bounds.left+bounds.right)/2-dx/zoom,fy=(bounds.top+bounds.bottom)/2-dy/zoom;
  const tx=k?cf.x-dx/z:fx,ty=k?cf.y-dy/z:fy;
  map.setCameraZoom(z,0);map.setCameraX(fx+(tx-fx)*k,0);map.setCameraY(fy+(ty-fy)*k,0);
 }
}
// The original grass texture tiles naturally across ALL visible gameplay pixels.
const ground = first("Ground_Map");
const min = map.convertCoords(0,0,0,[0,0]), max=map.convertCoords(gameAreaRight,height,0,[0,0]);
ground.setPosition(min[0],min[1]);ground.setWidth(max[0]-min[0]);ground.setHeight(max[1]-min[1]);
if (!ui.mapMask) {
  const container=map.getRenderer().getRendererObject();ui.mapMask=new PIXI.Graphics();container.addChild(ui.mapMask);container.mask=ui.mapMask;
}
const maskKey=[width,height,gameAreaRight,map.getCameraZoom(),map.getCameraX(),map.getCameraY()].join(",");
if(ui.mapMaskKey!==maskKey){ui.mapMask.clear().beginFill(0xffffff).drawRect(min[0],min[1],max[0]-min[0],max[1]-min[1]).endFill();ui.mapMaskKey=maskKey;}
ui.gameArea={left:0,top:0,right:gameAreaRight,bottom:height,sidebarX:sidebarScreenX,gap:mapSidebarGap,margin:sidebarMargin,frame:mapFrame};

ui.geometry = { rootX: 1152, rootY: sidebarMargin, panelHeight: uiHeight - sidebarMargin * 2, listX: 1168, listY: 72 + sidebarMargin, listWidth: 176 };
const geometry = ui.geometry;
geometry.bottom = geometry.rootY + geometry.panelHeight;
geometry.listHeight = Math.max(1, geometry.bottom - geometry.listY - 88 - 42);
geometry.playY = geometry.bottom - 72;
// Second row above Archives / Play: game speed and Auto.
geometry.optionY = geometry.playY - 42;
geometry.trackX = 1350;
const rect = (name, x, y, w, h) => { const o = first(name); o.setPosition(x, y); if (w !== undefined) o.setWidth(w); if (h !== undefined) o.setHeight(h); };
// Text setters below always re-rasterise in GDevelop, so they are only called on an actual change.
const bold = (o, v) => { if (o && o.isBold() !== v) o.setBold(v); };
// Measured single-line labels: font size steps down until the text fits, then it is placed by its real size.
const label = (o, value, size, maxWidth, cx, cy, align = "center") => {
  if (!o) return o;
  // Fit only when the text or its limits change: restyling every frame would re-rasterise the text every frame.
  const key = value + "|" + size + "|" + maxWidth + "|" + (o.__tracking || 0) + "|" + game.__i18n?.lang;
  if (o.__labelKey !== key) {
    o.setWrapping(false); if (o.getString() !== value) o.setString(value);
    const pixi = o.getRendererObject && o.getRendererObject();
    if (pixi && pixi.style && pixi.style.letterSpacing !== (o.__tracking || 0)) pixi.style.letterSpacing = o.__tracking || 0;
    game.__typography.native(o,size,{width:maxWidth,min:Math.min(size,9)});
    o.__labelKey = key; o.__labelSize = [o.getWidth(), o.getHeight()];
  }
  const [w, h] = o.__labelSize;
  o.setPosition(align === "left" ? cx : align === "right" ? cx - w : cx - w / 2, cy - h / 2);
  return o;
};
ui.label = label;
rect("TowerShopBox", 1152, geometry.rootY, 224, geometry.panelHeight);
rect("ShopHeaderPlaque", 1184, geometry.rootY + 58, 160, 6);
rect("ShopFooterFrame", 1160, geometry.optionY - 4, 208, 114);
rect("ShopIndexButton", 1168, geometry.playY, 92, 60);
if (!first("ShopIndexLabel")) { const label = scene.createObject("ShopIndexLabel"); label.setLayer("UI"); label.setZOrder(7); }

rect("ShopPlayButton", 1268, geometry.playY, 92, 60);
const autoShown = control.normal();
if (!ui.options) ui.options = ["Speed", "Auto"].map(id => {
  const button = scene.createObject("ShopIndexButton"), text = scene.createObject("ShopIndexLabel");
  button.setLayer("UI"); button.setZOrder(first("ShopIndexButton").getZOrder()); text.setLayer("UI"); text.setZOrder(7);
  return { id, button, text };
});
// Where Auto has no meaning (Prologue, the 1-4 evacuation) the speed button takes the whole row.
ui.options.forEach((o, i) => { o.rect = i && !autoShown ? null : [i ? 1268 : 1168, geometry.optionY, i || autoShown ? 92 : 192, 36]; o.button.hide(!o.rect); if (o.rect) { o.button.setPosition(o.rect[0], o.rect[1]); o.button.setWidth(o.rect[2]); o.button.setHeight(o.rect[3]); } });
rect("ShopScrollTrack", geometry.trackX, geometry.listY, 8, geometry.listHeight);

// Resource HUD: three compartments (Gold / Lives / Wave) split by thin metal dividers (gameplay-ui-runtime.js).
// On narrow windows the compartments stack. All values stay dynamic (native Money / Lives / Wave text).
const hudWidth = compactHUD ? Math.max(1, Math.min(196, gameAreaRight / uiScale - 32)) : hudFullWidth;
rect("HUDPanel", offsetX + 16, 16, hudWidth, hudHeight / uiScale);
ui.hudColumns = compactHUD ? null : survivalHUD ? [[16, 152], [152, hudFullWidth + 16], [hudFullWidth + 16, hudFullWidth + 16]] : [[16, 152], [152, 244], [244, hudFullWidth]];
const hudRowY = i => compactHUD ? 16 + 6 + 15 + i * 30 : 16 + 22;
get("HUDIcon").forEach((o, i) => { o.setWidth(26); o.setHeight(26); o.setPosition(offsetX + 16 + (compactHUD ? 12 : [14,150,242][i]), hudRowY(i) - 13); });
for (const [i,name] of ["MoneyText","LivesText","WaveText"].entries()) {
  const text = first(name); bold(text, true);
  label(text, text.getString(), compactHUD ? 16 : 18, compactHUD ? hudWidth - 56 : [90,56,76][i], offsetX + 16 + (compactHUD ? 46 : [48,184,276][i]), hudRowY(i), "left");
}
const message = first("MessageText");
message.setWidth(Math.max(1, gameAreaRight / uiScale - 32));
message.setPosition(offsetX + 16, uiHeight / 2 - 20);
// Prices have exactly one source: the existing costs migrated unchanged into TowerShopCatalog.
const catalog = variables.get("TowerShopCatalog").toJSObject();
for (const name of ["AssetCardPanel", "TileType_Button", "AssetTowerLabel", "AssetTowerPrice", "ShopCoin"]) {
  get(name).slice().forEach(object => {
    if (object.getVariables().get("ShopIndex").getAsNumber() >= catalog.length) object.deleteFromScene(scene);
  });
}
ui.cards.length = catalog.length;
for (let i = 0; i < catalog.length; i++) {
  const item = catalog[i];
  if (!ui.cards[i]) {
    const card = ui.cards[i] = { background: ui.ensure("AssetCardPanel", i), icon: ui.ensure("TileType_Button", i), name: ui.ensure("AssetTowerLabel", i), price: ui.ensure("AssetTowerPrice", i), coin: ui.ensure("ShopCoin", i) };
    
    if (card.icon.hasBehavior("Effect")) card.icon.getBehavior("Effect").enableEffect("Outline", false);
    card.icon.setAnimationName(item.IconAnimation || item.Type);
    const ratio = card.icon.getWidth() / Math.max(1, card.icon.getHeight());
    const iconSize = ["StarCannonTower","NebulaBloomTower","SolarPrismTower","GravitySpireTower"].includes(item.Type) ? 74 : 56; // base towers: square 512 px shop renders
    card.iconWidth = ratio > 1 ? iconSize : iconSize * ratio;
    card.iconHeight = ratio > 1 ? iconSize / ratio : iconSize;
  }
  const card = ui.cards[i];
  card.item = item;
  card.icon.getVariables().get("TowerType").setString(item.Type);
  card.icon.getVariables().get("Cost").setNumber(item.Cost);
  bold(card.name, true); bold(card.price, true);
}
const contentHeight = Math.ceil(catalog.length / 2) * 120 - 8;
const maxScroll = Math.max(0, contentHeight - geometry.listHeight);
let scroll = Math.max(0, Math.min(maxScroll, number("TowerShopScroll")));
const input = scene.getGame().getInputManager();
const mx = gdjs.evtTools.input.getCursorX(scene, "UI", 0);
const my = gdjs.evtTools.input.getCursorY(scene, "UI", 0);
const inside = (x,y,w,h) => mx >= x && mx < x+w && my >= y && my < y+h;
const shopVisible = !modal;
const inList = inside(geometry.listX, geometry.listY, geometry.listWidth, geometry.listHeight);
const inTrack = inside(geometry.trackX - 3, geometry.listY, 14, geometry.listHeight);
variables.get("TowerShopPointerInside").setBoolean(shopVisible && inList);
variables.get("TowerShopRequestedType").setString("");
variables.get("PlayWaveRequested").setBoolean(false);
if (shopVisible && (inList || inTrack)) scroll = Math.max(0, Math.min(maxScroll, scroll - Math.sign(input.getMouseWheelDelta()) * 48));
const hoveredIndex = () => {
  if (!shopVisible || !inList) return -1;
  const x = mx - geometry.listX, y = my - geometry.listY + (ui.view ?? scroll);
  const col = Math.floor(x / 92), row = Math.floor(y / 120), index = row * 2 + col;
  return col < 2 && x % 92 < 84 && y % 120 < 112 && index < catalog.length ? index : -1;
};
const playState = control.state(), ready = playState.enabled;
const overIndex = !modal && inside(1168, geometry.playY, 92, 60);
const overPlay = !modal && inside(1268, geometry.playY, 92, 60);
const down = input.isMouseButtonPressed(0);
const overOption = modal ? null : ui.options.find(o => o.rect && inside(...o.rect))?.id || null;
let hovered = hoveredIndex();
if (down && !ui.wasDown) {
  ui.pressedCard = hovered;
  ui.pressedControl = overIndex ? "Index" : overPlay ? "Play" : overOption || "";
  if (inTrack && maxScroll > 0 && shopVisible) { ui.dragging = true; ui.dragStartY = my; ui.dragStartScroll = scroll; ui.pressedCard = -1; }
}
const thumbHeight = maxScroll > 0 ? Math.max(22, geometry.listHeight * geometry.listHeight / contentHeight) : geometry.listHeight;
if (ui.dragging && down) scroll = Math.max(0, Math.min(maxScroll, ui.dragStartScroll + (my - ui.dragStartY) * maxScroll / Math.max(1, geometry.listHeight - thumbHeight)));
if (!down && ui.wasDown) {
  if (ui.pressedControl === "Index" && overIndex) ui.indexRequested = true;
  // One deliberate click, one request. The wave manager decides whether it starts or calls a wave.
  if (ui.pressedControl === "Play" && overPlay) {
    if (ready) { variables.get("PlayWaveRequested").setBoolean(true); ui.playPulse = 1; }
    else if (playState.id !== "ended") scene.__audio?.play("InvalidAction");
  }
  if (ui.pressedControl === "Speed" && overOption === "Speed") control.cycleSpeed();
  if (ui.pressedControl === "Auto" && overOption === "Auto") control.setAuto(!control.auto);
  if (!ui.dragging && ui.pressedCard >= 0 && ui.pressedCard === hovered) variables.get("TowerShopRequestedType").setString(catalog[hovered].Type);
  ui.pressedCard = -1; ui.pressedControl = ""; ui.dragging = false;
}
ui.wasDown = down;
variables.get("TowerShopScroll").setNumber(scroll);
// Smooth scrolling: the list eases toward the target; hit tests use the same displayed offset as the cards.
const frameSeconds = Math.min(.1, scene.getElapsedTime() / 1000 / Math.max(.001, scene.getTimeManager().getTimeScale()));
ui.view = ui.view === undefined || ui.dragging ? scroll : ui.view + (scroll - ui.view) * Math.min(1, frameSeconds * 16);
if (Math.abs(ui.view - scroll) < .25) ui.view = scroll;
hovered = hoveredIndex();
const listMaskKey=[geometry.listX,geometry.listY,geometry.listWidth,geometry.listHeight].join(':');
if(ui.listMaskKey!==listMaskKey){ui.mask.clear().beginFill(0xffffff).drawRect(geometry.listX,geometry.listY,geometry.listWidth,geometry.listHeight).endFill();ui.listMaskKey=listMaskKey;}
ui.cards.forEach((card, i) => {
  const x = geometry.listX + (i % 2) * 92, y = geometry.listY + Math.floor(i / 2) * 120 - ui.view;
  card.background.setPosition(x, y); card.background.setWidth(84); card.background.setHeight(112);
  const pressed = down && ui.pressedCard === i && hovered === i;
  const scale = pressed ? 0.94 : hovered === i ? 1.04 : 1;
  card.icon.setWidth(card.iconWidth * scale); card.icon.setHeight(card.iconHeight * scale);
  card.icon.setPosition(x + 42 - card.icon.getWidth()/2, y + (["StarCannonTower","NebulaBloomTower","SolarPrismTower","GravitySpireTower"].includes(card.item.Type) ? 57 : 51) - card.icon.getHeight()/2);
  card.name.__tracking = .6; label(card.name, card.item.Name.toUpperCase(), 9, 76, x + 42, y + 15);
  label(card.price, String(card.item.Cost), 12, 50, 0, y + 99, "left");
  const priceRow = 15 + 4 + card.price.getWidth(), priceX = x + 42 - priceRow / 2;
  card.coin.setWidth(15); card.coin.setHeight(15); card.coin.setPosition(priceX, y + 99 - 7.5);
  card.price.setX(priceX + 19);
});
rect("ShopScrollThumb", geometry.trackX, geometry.listY + (maxScroll > 0 ? ui.view / maxScroll * (geometry.listHeight - thumbHeight) : 0), 8, thumbHeight);
ui.scrollMax = maxScroll; ui.hovered = hovered; ui.ready = ready; ui.overPlay = overPlay; ui.overIndex = overIndex; ui.overOption = overOption; ui.playState = playState; ui.uiScale = uiScale;
ui.refresh = () => {
  const selectedTower = number("SelectedTower") > 0;
  const fusion = boolean('FusionActive');
  scene.getLayer("TowerShopList").show(!fusion);
  const title = first('AssetPanelTitle'); bold(title, true); title.setColor("244;232;206");
  title.__tracking = 2; label(title, fusion ? 'FUSION' : 'TOWERS', 17, 180, 1264, geometry.rootY + 25);
  const subtitle = first('AssetPanelSubtitle'); bold(subtitle, false); subtitle.setColor("168;156;190");
  subtitle.__tracking = 1.2; label(subtitle, fusion ? 'TACTICAL  /  '+scene.getTimeManager().getTimeScale()+'\u00d7' : 'BUILD YOUR DEFENSE', 9, 180, 1264, geometry.rootY + 45);
  first('ShopScrollTrack').hide(fusion);first('ShopScrollThumb').hide(fusion);
  const indicator = first("TilePlacement_Indicator");
  ui.cards.forEach((card, i) => {
    const affordable = number("Money") >= card.item.Cost;
    const selected = !indicator.isHidden() && indicator.getAnimationName() === card.item.Type;
    const pressed = ui.wasDown && ui.pressedCard === i && ui.hovered === i;
    // Neutral metal tints; hover/selected/placement/insufficient/locked highlights are drawn by gameplay-ui-runtime.js.
    card.background.setColor(pressed ? "214;206;196" : ui.hovered === i || selected ? "255;250;240" : "232;228;226");
    if (card.background.hasBehavior("Effect")) card.background.getBehavior("Effect").enableEffect("Outline", false);
    card.background.setOpacity(255);
    card.icon.setOpacity(affordable ? 255 : 150);
    card.price.setColor(affordable ? "246;226;170" : "255;118;124");
    card.name.setColor(affordable ? "238;222;186" : "150;140;158");
    for (const part of [card.background,card.icon,card.name,card.price,card.coin]) part.hide(fusion);
  });
  syncWaveControl();
  // Play: gold primary button. It starts the next wave, and calls it early while a wave is being fought.
  const play = ui.playState = control.state(), ended = play.id === "ended", usable = play.enabled || play.id === "next";
  const playPressed = ui.wasDown && ui.pressedControl === "Play" && ui.overPlay && play.enabled;
  const playText = { play: "PLAY", next: "NEXT WAVE", limit: "NEXT WAVE", boss: "NEXT WAVE", story: "NEXT WAVE", final: "FINAL WAVE", survival: "SURVIVE", ended: number("Lives") > 0 ? "COMPLETE" : "DEFEAT" }[play.id];
  first("ShopPlayButton").setOpacity(usable ? 255 : 225);
  first("ShopPlayButton").setColor(!usable ? "176;168;158" : playPressed ? "214;196;160" : ui.overPlay ? "255;250;236" : "236;228;214");
  if (first("ShopPlayButton").hasBehavior("Effect")) first("ShopPlayButton").getBehavior("Effect").enableEffect("Outline", false);
  first("ShopPlayIcon").hide(true); first("ShopSpeedBadge").hide(true);   // icons of this row are drawn by gameplay-ui-runtime.js
  const playLabel = first("ShopPlayLabel"), long = playText.length > 5, nudge = playPressed ? 1 : 0;
  bold(playLabel, true); playLabel.setColor(!usable ? "40;30;20" : playPressed ? "36;22;6" : "44;28;8");
  playLabel.__tracking = long ? .5 : 1;
  ui.playIconX = long ? 1314 : 1294; ui.playIconY = geometry.playY + (long ? 21 : 30) + nudge;
  if (long) label(playLabel, playText, 11, 82, 1314, geometry.playY + 43 + nudge); else {
    label(playLabel, playText, 13, 50, 1307, geometry.playY + 30 + nudge, "left");
    const row = 20 + playLabel.getWidth(); ui.playIconX = 1314 - row / 2 + 6; playLabel.setX(1314 - row / 2 + 20);   // icon and word centred together
  }
  const auto = control.auto;
  for (const o of ui.options) {
    const pressed = ui.wasDown && ui.pressedControl === o.id && ui.overOption === o.id, hot = ui.overOption === o.id, isAuto = o.id === "Auto";
    o.text.hide(!o.rect); o.text.setOpacity(fusion ? 100 : 255); if (!o.rect) continue;
    o.button.setColor(pressed ? "200;196;210" : hot ? "255;255;255" : isAuto && auto ? "236;222;255" : "226;224;236");
    bold(o.text, true); o.text.setColor(isAuto ? auto ? "255;236;190" : "164;156;178" : "246;232;200"); o.text.__tracking = .4;
    const value = isAuto ? auto ? "AUTO ON" : "AUTO OFF" : control.speed + "\u00d7", mid = o.rect[0] + o.rect[2] / 2;
    label(o.text, value, isAuto ? 10 : 15, isAuto ? 58 : 40, isAuto ? o.rect[0] + 27 : mid + 2, o.rect[1] + 18 + (pressed ? 1 : 0), "left");
  }
  // Galactic Archives: dark secondary button, archive emblem above its label (both centred on the button).
  const indexPressed = ui.wasDown && ui.pressedControl === "Index" && overIndex;
  first("ShopIndexButton").setColor(indexPressed ? "200;196;210" : overIndex ? "255;255;255" : "236;234;244");
  const indexIcon = first("Index_logo"), indexButton = first("ShopIndexButton");
  const iconSize = indexPressed ? 24 : overIndex ? 28 : 26;
  indexIcon.setWidth(iconSize); indexIcon.setHeight(iconSize);
  indexIcon.setPosition(indexButton.getX() + (indexButton.getWidth() - iconSize) / 2, indexButton.getY() + 23 - iconSize / 2);
  const indexLabel = first("ShopIndexLabel");
  if (indexLabel) { bold(indexLabel, true); indexLabel.setColor(overIndex ? "255;236;190" : "222;206;168"); indexLabel.__tracking = .8; label(indexLabel, "ARCHIVES", 9, 80, 1214, geometry.playY + 46); indexLabel.hide(false); indexLabel.setOpacity(fusion ? 100 : 255); }
  if (fusion) { first("ShopPlayButton").setOpacity(120); first("ShopPlayLabel").setOpacity(140); indexIcon.setOpacity(110); } else { first("ShopPlayLabel").setOpacity(255); indexIcon.setOpacity(255); }
  first("ShopScrollThumb").setOpacity(maxScroll > 0 ? 255 : 0);   // a list that fits shows only the slim track
};
