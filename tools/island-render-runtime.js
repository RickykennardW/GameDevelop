// Render-only scale: object dimensions, native hitboxes and map fitting stay unchanged.
// Refresh native frame state first, then enlarge the PIXI sprite around its center anchor.
const style=runtimeScene.__worldStyle;
if(runtimeScene.__voidCommon)runtimeScene.__voidCommon.render();
for(const [name,scale] of [["SpawnMarker",style.spawn],["BaseMarker",style.base],["Ground_Decoration",1.25],["Enemy",style.enemy]]) {
  for(const [index,object] of runtimeScene.getObjects(name).entries()) {
    const drawScale=name==="Ground_Decoration"?(style.props[object.getVariables().get("Kind").getAsString()] || 1)*(object.getVariables().get("LocalScale").getAsNumber()||1):name==='Enemy'?(runtimeScene.__voidCommon?.configs[object.getVariables().get('EnemyType').getAsString()]?.RenderScale||scale)*(style.enemyVisualMultiplier||1):scale;
    object.updatePreRender(runtimeScene);
    const sprite=object.getRendererObject();
    if(!sprite||!sprite.texture)continue;
    if(name==="Ground_Decoration"&&!sprite.texture.baseTexture.__islandFiltered){const t=sprite.texture.baseTexture;t.mipmap=PIXI.MIPMAP_MODES.ON;t.scaleMode=PIXI.SCALE_MODES.LINEAR;t.update();t.__islandFiltered=true;}
    sprite.scale.set(object.getWidth()/sprite.texture.width*drawScale,object.getHeight()/sprite.texture.height*drawScale);
    if(name==='Ground_Decoration'&&runtimeScene.__chapterMap?.config.Environment&&object.getVariables().get('Blocking').getAsBoolean()){
      // Fit the entire generated silhouette inside the existing logical blocker.
      // The displayed invalid-placement circle and placement geometry are unchanged.
      const asset=runtimeScene.__chapterMap.config.Environment.Assets.find(a=>a.Resource===object.getVariables().get('EnvironmentAsset').getAsString());
      const c=runtimeScene.__freePlacement.blockedCircle(object),factor=(c.r-9)/(asset?.OpaqueRadius||Math.max(sprite.texture.width,sprite.texture.height)/Math.SQRT2);
      sprite.anchor.set(.5);sprite.position.set(c.x,c.y);sprite.scale.set(factor);
    }
  }
}
const ghost=runtimeScene.getObjects('TilePlacement_Indicator')[0];
if(ghost&&!ghost.isHidden()){
 const c=runtimeScene.__freePlacement.config(ghost.getAnimationName());ghost.updatePreRender(runtimeScene);
 const sprite=ghost.getRendererObject();sprite.scale.set(ghost.getWidth()/sprite.texture.width*c.RenderScale,ghost.getHeight()/sprite.texture.height*c.RenderScale);
}

// Depth follows planted feet, independently of collider/range dimensions.
for(const o of runtimeScene.getObjects('Ground_Decoration')){
 const k=o.getVariables().get('Kind').getAsString(),s=(style.props[k]||1)*(o.getVariables().get('LocalScale').getAsNumber()||1);
 o.setZOrder(k==='RouteSpawn'&&runtimeScene.__spawnGate?.active?40:k.startsWith('Decor')&&runtimeScene.__chapterMap?.config?.Chapter>1?45:100+Math.round(o.getCenterYInScene()+o.getHeight()*s*.30));   // the spawn stair lies in the ground: enemies climb over it
}
for(const o of runtimeScene.__freePlacement.towers())o.setZOrder(100+Math.round(runtimeScene.__freePlacement.center(o)[1]));
for(const o of runtimeScene.getObjects('Enemy')){
 o.setZOrder(100+Math.round(o.getCenterYInScene()+o.getHeight()*style.enemy/2));
 const pair=runtimeScene.__enemyHealthBars?.get(o.getUniqueId());if(pair){pair.background.setZOrder(20000);pair.fill.setZOrder(20001);}
}


if(runtimeScene.__starCannon)runtimeScene.__starCannon.render();

if(runtimeScene.__novaWisp)runtimeScene.__novaWisp.render();

if(runtimeScene.__voidHound)runtimeScene.__voidHound.render();
if(runtimeScene.__voidGolem)runtimeScene.__voidGolem.render();
if(runtimeScene.__enemyStatusIcons)runtimeScene.__enemyStatusIcons.render();
