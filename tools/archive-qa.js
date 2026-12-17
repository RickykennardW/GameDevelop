// Monster Archive by chapter, in the real game. Discoveries here are a test fixture (D.found edited inside this run only).
//   python -B tools/balance-browser.py tools/archive-qa.js validation/archive-qa.json --levels [--viewport=1280x720] [--mode=id] [--resize-sequence=1280x720,960x600,1920x1080 --minimize-check]
//   ... --mode=shot:<entry id or locked>:<chapter 0-5>   leaves the Archive open for a screenshot (add a .png path)
(async()=>{
 const G=testGame,I=G.getInputManager(),checks=[],info={},wait=ms=>new Promise(r=>setTimeout(r,ms)),mode=globalThis.BALANCE_MODE||'full';let S=G.getSceneStack().getCurrentScene();G.pause(true);
 const ok=(v,m)=>{if(!v)throw Error(m+' | '+JSON.stringify(info).slice(-1800));checks.push(m);},step=(n=1,ms=16.667)=>{for(let i=0;i<n;i++){G.getSceneStack().step(ms);I.onFrameEnded();}};
 const click=(x,y,layer)=>{I.onMouseMove(...S.getLayer(layer).convertInverseCoords(x,y,0,[0,0]));step();I.onMouseButtonPressed(0);step();I.onMouseButtonReleased(0);step(2);};
 const mid=(r,layer)=>click(r.x+r.w/2,r.y+r.h/2,layer);
 step(4);const C=G.__campaign,L=G.__i18n;C.save.PrologueDone=true;C.save.Completed=Object.fromEntries(C.config.Levels.filter(l=>l.Chapter<3).map(l=>[l.Id,true]));C.devOpen=false;C.save.SecretRevealed=false;
 if(mode==='id')L.set('id');
 if(S.getName()!=='Game Scene'){const U=S.__levelsUI;U.chooseChapter(2);U.chooseLevel('2-1');step(3);mid(U.launch.rect,'CampaignUI');
 {const old=S;for(let i=0;i<3000;i++){step();const c=G.getSceneStack().getCurrentScene();if(c&&c!==old&&c.getName()==='Game Scene')break;await wait(5);}S=G.getSceneStack().getCurrentScene();step(8);}}   // a repeat after resizing or minimizing keeps the mission
 const V=S.getVariables(),X=S.__unitIndex,D=S.__monsterDiscovery,K=S.__creatures,T=V.get('EnemyTypes').toJSObject(),NAMES=['EMBERFALL','TIDELANDS','AETHERGROVE','FROSTVOID','CELESTIAL NEXUS'];
 D.found.clear();D.queue.length=0;D.active=null;D.session.revision++;X.chapter=0;X.renderKey=null;V.get('IndexOpen').setBoolean(true);X.category='Monsters';step(4);
 const refresh=()=>{X.renderKey=null;step(3);},pick=id=>{X.select(id);step(3);},str=k=>X.objects[k]&&!X.objects[k].isHidden()?X.objects[k].getString():null;
 const reveal=ids=>{for(const id of ids)D.found.add(id);D.session.revision++;refresh();};
 // visible texts may not run into each other or out of their panel
 const overlaps=label=>{const g=X.geometry,clip=o=>o.getLayer()==='IndexList'?g.collection:o.getLayer()==='IndexDetail'?g.detail:{x:g.x,y:g.y,w:g.w,h:g.h};
  const list=X.measuredTexts.map(({key,object:o})=>{const c=clip(o),t=o.getRendererObject(),x=o.getX(),y=o.getY(),w=Math.min(o.getWidth(),t.width||1e9),h=o.getHeight();return{key,layer:o.getLayer(),c,x,y,w,h,s:o.getString()};}).filter(a=>a.s&&a.y+a.h>a.c.y+1&&a.y<a.c.y+a.c.h-1&&a.x+a.w>a.c.x+1&&a.x<a.c.x+a.c.w-1),bad=[];
  for(const a of list)if(a.x+a.w>a.c.x+a.c.w+2&&!(g.mobile&&a.layer==='IndexList'))bad.push('wide '+a.key+' "'+a.s.slice(0,30)+'"');
  for(let i=0;i<list.length;i++)for(let j=i+1;j<list.length;j++){const a=list[i],b=list[j];if(a.layer===b.layer&&a.x<b.x+b.w-2&&b.x<a.x+a.w-2&&a.y<b.y+b.h-3&&b.y<a.y+a.h-3)bad.push(a.key+' x '+b.key);}
  info.overlap=bad.slice(0,8);ok(!bad.length,label+': no text overlaps or leaves its panel');};
 if(mode.startsWith('shot')){const [,id,ch]=mode.split(':');if(Number(ch)===5||K.config.Types[id]?.Chapter===5)C.save.SecretRevealed=true;if(id!=='locked')reveal(K.roster.flatMap(s=>s.ids).filter((t,i)=>i%3!==1).concat(id));X.chapter=Number(ch)||0;refresh();if(id!=='locked')pick(id);for(let n=0;n<20;n++){step();await wait(20);}return{checks,mode,info};}

 // structure: real roster, right chapters, no strays or duplicates, secret chapter sealed
 const listed=()=>X.entries.map(e=>e.id),open=K.roster.slice(0,4).flatMap(s=>s.ids);
 ok(listed().join()===open.join()&&new Set(listed()).size===listed().length,'lists every enemy of chapters 1-4 once, in chapter order ('+listed().length+')');
 const real=new Set(C.config.Levels.flatMap(l=>l.Waves.flatMap(w=>Object.keys(w.Enemies))).concat(C.config.Chapters.map(c=>c.Boss.Type),'JackSquire'));
 ok(K.roster.flatMap(s=>s.ids).every(id=>real.has(id))&&[...real].every(id=>K.roster.some(s=>s.ids.includes(id))),'the roster is exactly what the campaign spawns ('+real.size+' enemies)');info.hidden=D.ids.filter(id=>!real.has(id));
 ok(info.hidden.join()==='VoidBrute','only the retired Void Brute is left out of the Archive');
 ok(K.roster.every((s,i)=>s.name===NAMES[i]&&s.ids.every(id=>K.is(id)?T[id].Chapter===i+1:true)),'every creature sits in its own chapter');
 ok(K.roster[0].ids[0]==='Basic'&&!K.roster.slice(1).some(s=>s.ids.includes('Basic')),'Nova Wisp is listed only under Emberfall');
 ok(listed().every(id=>X.entries.find(e=>e.id===id).locked)&&X.cards.every(c=>c.name.getString()==='???'),'undiscovered entries show no names');
 ok(!listed().includes('Joker')&&!listed().includes('AstralVotary')&&X.measuredTexts.some(t=>t.key==='chapterHeading5'&&t.object.getString()==='SEALED CHAPTER'),'Chapter 5 is sealed until it is revealed');
 for(const id of ['Thornling','CryolithOracle','AbyssalHulk']){pick(id);const p=X.detail.sprite.__archivePortrait;ok(X.detail.locked&&p.locked&&p.sprite.tint===0&&X.detail.description.getString()==='CRYPTIC HINT\n'+T[id].Hint&&X.detail.statValues.length===0&&!X.measuredTexts.some(t=>t.object.getString().includes(T[id].Name)||t.object.getString().includes(T[id].Role)),id+' locked: black silhouette and hint only');}
 overlaps('locked');
 // chapter buttons
 for(const r of X.chapterRects.slice()){mid(X.chapterRects.find(q=>q.name===r.name),'IndexUI');const want=r.chapter===5?null:r.chapter?K.roster[r.chapter-1].ids:open;if(want)ok(X.chapter===r.chapter&&listed().join()===want.join()&&X.collectionScroll===0||r.chapter===0&&listed().join()===want.join(),'chapter button '+(r.chapter||'ALL')+' filters the list');else ok(X.chapter===4,'the sealed chapter button does nothing');}
 mid(X.chapterRects[0],'IndexUI');C.save.SecretRevealed=true;refresh();ok(listed().length===K.roster.flatMap(s=>s.ids).length&&listed().includes('CelestialArbiter'),'revealing Chapter 5 opens its section ('+listed().length+' entries)');
 // native discovery still drives the Archive
 V.get('IndexOpen').setBoolean(false);step(2);if(!V.get('WaveActive').getAsBoolean()){S.__campaignRun.pendingWave=true;step(2);}const W=S.__waveManager;W.queue=['BrineSkitter'];W.index=0;W.elapsed=9;V.get('EnemiesToSpawn').setNumber(1);step(6);
 ok(D.has('BrineSkitter')&&D.found.size===1&&D.active?.id==='BrineSkitter'&&D.icon.texture===D.texture('BrineSkitter',true),'a real spawn unlocks the entry and the notice shows its icon');
 V.get('IndexOpen').setBoolean(true);step(3);ok(X.cards.filter(c=>!c.locked).map(c=>c.id).join()==='BrineSkitter','only that entry opens');
 // every entry, discovered
 reveal(K.roster.flatMap(s=>s.ids));for(let n=0;n<10;n++){step();await wait(20);}
 // Expected battle stats, worked out here straight from the campaign data (not from the Archive's own helper).
 const R1=n=>String(Math.round(n*10)/10),battleStats=id=>{const cfg=C.config,t=T[id],boss=cfg.Chapters.find(c=>c.Boss.Type===id)?.Boss,rows=[];
  if(boss)rows.push([boss.HP,boss.Speed,boss.Reward]);
  else for(const l of cfg.Levels.filter((l,_,all)=>{const here=all.find(x=>x.Id===C.active);return here.Waves.some(w=>w.Enemies[id])?l===here:true;})){const specs=l.Survival?V.get('OutpostConfig').toJSObject().Levels[l.Id].Phases.filter(p=>p.Pattern.includes(id)):l.Waves.filter(w=>w.Enemies[id]||l.Id==='1-5'&&w.Boss&&id==='VoidHound'||l.Id==='5-5'&&w.Boss&&id==='JackSquire');
   for(const w of specs)rows.push([Math.ceil(t.HP*w.HealthScale),t.Speed*w.SpeedScale,id==='JackSquire'?t.Reward:l.EnemyRewards[id]]);}
  const s=i=>{const v=rows.map(r=>r[i]),a=R1(Math.min(...v)),b=R1(Math.max(...v));return a===b?a:a+' - '+b;};return{HP:s(0),Speed:s(1),Reward:s(2),Armor:boss?boss.Armor:t.Armor};};
 for(const s of K.roster)for(const id of s.ids){pick(id);const t=T[id],real=battleStats(id),d=X.detail,p=d.sprite.__archivePortrait,stat=Object.fromEntries(d.statValues),first=str('monsterFirstWave');
  if(!(d.id===id&&!d.locked&&p.sprite.tint===0xffffff&&p.sprite.texture.valid&&stat.HP===real.HP&&stat.ARMOR===String(real.Armor)&&stat.SPEED===real.Speed+' px/s'&&stat.REWARD===real.Reward+' Gold'&&str('detailChapter')==='CHAPTER '+s.chapter+' — '+s.name&&str('monsterRole')?.startsWith('ROLE')))throw Error('bad entry '+id+JSON.stringify([stat,str('detailChapter'),str('monsterRole')]));
  if(K.is(id)){const bound=D.portraits[id];if(!(str('detailRole')===t.Role&&d.description.getString()===t.Description&&p.sprite.texture===D.texture(id)&&D.texture(id)!==D.texture(id,true)&&bound.Image!==bound.Icon&&first==='FIRST APPEARANCE  /  '+t.FirstAppearance))throw Error('bad creature entry '+id+first);}
  overlaps(id);if(X.maxScroll>0){X.scroll=X.maxScroll;X.renderKey=null;step(2);overlaps(id+' scrolled');}}
 // a live wave: the Archive's 'in this wave' line equals the enemy standing on the road
 if(mode==='full'){V.get('IndexOpen').setBoolean(false);step(2);if(!S.getObjects('Enemy').length){S.__campaignRun.pendingWave=true;for(let i=0;i<200&&!S.getObjects('Enemy').length;i++)step(1,50);}
  const e=S.getObjects('Enemy')[0],id=e?.getVariables().get('EnemyType').getAsString();V.get('IndexOpen').setBoolean(true);step(3);pick(id);const now=X.battle?.now;info.live=[id,e?.getBehavior('Health').MaxHealth(),e?.getVariables().get('MoveSpeed').getAsNumber(),e?.getVariables().get('GoldReward').getAsNumber(),now,str('monsterNow')];
  ok(now&&now.HP===info.live[1]&&Math.abs(now.Speed-info.live[2])<1e-6&&now.Reward===info.live[3]&&str('monsterNow').includes(now.HP+' HP'),'the live wave line matches the real enemy ('+info.live[5]+')');}
 ok(true,'all '+K.roster.flatMap(s=>s.ids).length+' entries show the right name, portrait, chapter, role, stats and text');
 ok(!X.objects.variantHeading&&!X.variantStrip&&!X.objects.variantNote,'the outdated five-variant strip is gone');
 const golem=(pick('VoidGolem'),str('golemSkill'));pick('CryolithOracle');ok(golem.includes('Void Fortification')&&str('golemSkill').includes('Cryolith Ward')&&golem.split('. ').slice(1).join()===str('golemSkill').split('. ').slice(1).join(),'elites show their own ability with the same numbers');
 // list scrolling and the other categories
 const max=X.collectionMaxScroll;X.collectionScroll=1e9;refresh();const last=X.cardRects.at(-1),col=X.geometry.collection;ok(max>0&&X.collectionScroll===max&&(X.geometry.mobile?last.x+last.w<=col.x+col.w+12:last.y+last.h<=col.y+col.h+12),'the list scrolls to its last card');overlaps('list end');
 mid({...last,w:Math.min(last.w,60)},'IndexList');ok(X.detail.id==='Joker','clicking the last card opens it');
 for(const c of ['Towers','Fusion','Story','Monsters']){mid(X.tabRects.find(r=>r.name===c),'IndexUI');ok(X.category===c&&(c==='Monsters')===(X.chapterRects.length>0),c+' tab works'+(c==='Monsters'?' with':' without')+' chapter buttons');overlaps(c);}
 if(mode==='id'){const miss=[...L.missing.keys()].filter(k=>K.roster.flatMap(s=>s.ids).some(id=>[T[id].Role,T[id].Description,T[id].Hint].includes(k))||/CHAPTER|ROLE|SEALED|FIRST APP|Stops to|SPECIAL/.test(k));info.missing=miss;ok(L.lang==='id'&&!miss.length,'every Archive text has an Indonesian translation');}
 mid(X.closeRect,'IndexUI');ok(!V.get('IndexOpen').getAsBoolean(),'close works');
 return{checks,mode,info};
})()
