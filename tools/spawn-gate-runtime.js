// SPAWN GATE (user, 2026-12-14): the campaign spawn is a vaulted stair sunk into the island (C0N_ENV_SPAWN_001). The whole sprite lies
// under the enemies; this owner draws its vault (everything west of the model origin) a second time above them, so monsters walk out
// of the dark instead of popping up on the road. Visual only: route, spawn point, timing and targeting are untouched.
// Bosses are taller than the vault and have their own arrival scenes, so the vault steps back while one stands in it.
(()=>{
const scene=runtimeScene,gate=scene.getObjects('Ground_Decoration').find(o=>o.getVariables().get('Kind').getAsString()==='RouteSpawn');
let G=scene.__spawnGate;
if(!G)G=scene.__spawnGate={active:false,sprite:null,dispose(){if(this.sprite&&!this.sprite.destroyed)this.sprite.destroy({children:false,texture:true,baseTexture:false});this.sprite=null;this.active=false;}};
const name=gate&&scene.__chapterMap?.config.PropAnimations?.RouteSpawn||'';
if(!gate||gate.isHidden()||!/_ENV_SPAWN_/.test(name)){G.dispose();return;}
G.active=true;
const src=gate.getRendererObject(),tex=src?.texture;if(!tex?.valid)return;
if(!G.sprite||G.sprite.destroyed||G.base!==tex.baseTexture){
 const f=tex.frame;if(G.sprite&&!G.sprite.destroyed)G.sprite.destroy();
 G.base=tex.baseTexture;G.sprite=new PIXI.Sprite(new PIXI.Texture(tex.baseTexture,new PIXI.Rectangle(f.x,f.y,Math.round(f.width*.512),f.height)));
 G.sprite.interactive=false;scene.getLayer('').getRenderer().getRendererObject().addChild(G.sprite);
}
const s=G.sprite;s.scale.copyFrom(src.scale);s.anchor.set(0);
s.position.set(src.position.x-src.anchor.x*tex.width*src.scale.x,src.position.y-src.anchor.y*tex.height*src.scale.y);
const x=gate.getCenterXInScene(),y=s.position.y+tex.height*.64*src.scale.y;s.zIndex=100+Math.round(y+60);s.tint=src.tint;
const boss=scene.getObjects('Enemy').some(e=>(e.getVariables().get('CampaignBoss').getAsBoolean()||e.__devBoss)&&Math.hypot(e.getCenterXInScene()-x,e.getCenterYInScene()-y)<150);
const want=boss?0:1;G.alpha=(G.alpha??want)+Math.max(-.08,Math.min(.08,want-(G.alpha??want)));s.alpha=G.alpha*src.alpha;s.visible=src.visible&&s.alpha>.01;
})();
