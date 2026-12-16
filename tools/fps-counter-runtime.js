// FPS counter: press F9 to show or hide it. Off by default; the choice lasts until the game is closed.
// FPS is 1 / TimeDelta() as in the GDevelop guide, but with real time: TimeDelta() is stretched by the x2/x3 game speed, stops
// while paused and is capped on slow frames. Averaged over half a second so the number can be read in a recording.
const scene=runtimeScene,game=scene.getGame(),now=performance.now(),f=scene.__fpsCounter||(scene.__fpsCounter={start:now,frames:0});
if(gdjs.evtTools.input.wasKeyJustPressed(scene,'F9')){game.__showFps=!game.__showFps;f.start=now;f.frames=0;}
let text=scene.getObjects('FpsText')[0];
if(!game.__showFps){if(text&&!text.isHidden())text.hide();return;}
if(!text){text=scene.createObject('FpsText');text.setLayer('DeveloperUI');text.setZOrder(100);text.setString('FPS --');}
text.hide(false);f.frames++;
if(now-f.start>=500){text.setString('FPS '+Math.round(f.frames*1000/(now-f.start)));f.start=now;f.frames=0;}
const layer=scene.getLayer('DeveloperUI');text.setPosition(layer.getCameraX()-layer.getCameraWidth()/2+12,layer.getCameraY()+layer.getCameraHeight()/2-text.getHeight()-10);
