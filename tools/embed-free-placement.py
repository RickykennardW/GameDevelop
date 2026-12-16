"""Embed maintained runtime sources directly; never create project copies."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
path=ROOT/'layouts/game-scene.json'
source=path.read_text(encoding='utf-8')
scene=json.loads(source)
mapping=json.loads((ROOT/'tools/source-mapping.json').read_text(encoding='utf-8'))
if not any(entry[2]=='pause-menu-runtime.js' for entry in mapping):
    index=len(scene['events'][0]['events'])
    scene['events'][0]['events'].append({'type':'BuiltinCommonInstructions::JsCode','parameterObjects':'','useStrict':True,'inlineCode':[]})
    mapping.append([0,[index],'pause-menu-runtime.js'])
    (ROOT/'tools/source-mapping.json').write_text(json.dumps(mapping,indent=2)+'\n',encoding='utf-8')
for name in ['PauseActive','PauseFrameBlocked']:
    if not any(v['name']==name for v in scene['variables']):scene['variables'].append({'name':name,'type':'boolean','value':False})
for indexes in [(1,0),(3,0),(5,),(7,),(9,),(10,0),(15,0)]:
    event=scene
    for index in indexes:event=event['events'][index]
    guard={'type':{'value':'BooleanVariable'},'parameters':['PauseFrameBlocked','False','']}
    if guard not in event['conditions']:event['conditions'].append(guard)
if not any(entry[2]=='fresh-start-service.js' for entry in mapping):
    # Recover a confirmed reset before any old campaign/discovery owner loads.
    scene['events'][0]['events'].insert(0,{'type':'BuiltinCommonInstructions::JsCode','parameterObjects':'','useStrict':True,'inlineCode':[]})
    for root,children,_ in mapping:
        if root==0:children[0]+=1
    mapping.append([0,[0],'fresh-start-service.js'])
    (ROOT/'tools/source-mapping.json').write_text(json.dumps(mapping,indent=2)+'\n',encoding='utf-8')
if not any(entry[2]=='localization-runtime.js' for entry in mapping):
    # EN/ID localization (game.__i18n) must exist before any other owner draws text.
    scene['events'][0]['events'].insert(0,{'type':'BuiltinCommonInstructions::JsCode','parameterObjects':'','useStrict':True,'inlineCode':[]})
    for root,children,_ in mapping:
        if root==0:children[0]+=1
    mapping.append([0,[0],'localization-runtime.js'])
    (ROOT/'tools/source-mapping.json').write_text(json.dumps(mapping,indent=2)+'\n',encoding='utf-8')
if not any(entry[2]=='jack-runtime.js' for entry in mapping):
    # Chapter 1 boss Jack: per-frame owner right after the Void Golem / gold budget owners (group 10.0.0).
    group=scene['events'][10]['events'][0]['events'][0]
    group['events'].append({'type':'BuiltinCommonInstructions::JsCode','parameterObjects':'','useStrict':True,'inlineCode':[]})
    mapping.append([10,[0,0,len(group['events'])-1],'jack-runtime.js'])
    (ROOT/'tools/source-mapping.json').write_text(json.dumps(mapping,indent=2)+chr(10),encoding='utf-8')
if not any(entry[2]=='queen-runtime.js' for entry in mapping):
    # Chapter 2 boss Queen: per-frame owner right after Jack (group 10.0.0), before combat reads her Royal Armor.
    group=scene['events'][10]['events'][0]['events'][0]
    group['events'].append({'type':'BuiltinCommonInstructions::JsCode','parameterObjects':'','useStrict':True,'inlineCode':[]})
    mapping.append([10,[0,0,len(group['events'])-1],'queen-runtime.js'])
    (ROOT/'tools/source-mapping.json').write_text(json.dumps(mapping,indent=2)+chr(10),encoding='utf-8')
if not any(entry[2]=='king-runtime.js' for entry in mapping):
    # Chapter 3 boss King: per-frame owner right after Queen (group 10.0.0); towers read his Root Binding stuns.
    group=scene['events'][10]['events'][0]['events'][0]
    group['events'].append({'type':'BuiltinCommonInstructions::JsCode','parameterObjects':'','useStrict':True,'inlineCode':[]})
    mapping.append([10,[0,0,len(group['events'])-1],'king-runtime.js'])
    (ROOT/'tools/source-mapping.json').write_text(json.dumps(mapping,indent=2)+chr(10),encoding='utf-8')
if not any(entry[2]=='ace-runtime.js' for entry in mapping):
    # Chapter 4 boss Ace: per-frame owner right after King (group 10.0.0); towers read his Hailstorm / Ice Rain statuses.
    group=scene['events'][10]['events'][0]['events'][0]
    group['events'].append({'type':'BuiltinCommonInstructions::JsCode','parameterObjects':'','useStrict':True,'inlineCode':[]})
    mapping.append([10,[0,0,len(group['events'])-1],'ace-runtime.js'])
    (ROOT/'tools/source-mapping.json').write_text(json.dumps(mapping,indent=2)+chr(10),encoding='utf-8')
if not any(entry[2]=='joker-runtime.js' for entry in mapping):
    # Chapter 5 final boss Joker: per-frame owner right after Ace (group 10.0.0); his cards run through the Jack, Queen,
    # King and Ace owners above, so it must come after them.
    group=scene['events'][10]['events'][0]['events'][0]
    group['events'].append({'type':'BuiltinCommonInstructions::JsCode','parameterObjects':'','useStrict':True,'inlineCode':[]})
    mapping.append([10,[0,0,len(group['events'])-1],'joker-runtime.js'])
    (ROOT/'tools/source-mapping.json').write_text(json.dumps(mapping,indent=2)+chr(10),encoding='utf-8')
if not any(entry[2]=='creature-runtime.js' for entry in mapping):
    # Chapter 2-5 creatures: per-frame owner after the bosses (group 10.0.0); the Void Golem owner calls it.
    group=scene['events'][10]['events'][0]['events'][0]
    group['events'].append({'type':'BuiltinCommonInstructions::JsCode','parameterObjects':'','useStrict':True,'inlineCode':[]})
    mapping.append([10,[0,0,len(group['events'])-1],'creature-runtime.js'])
    (ROOT/'tools/source-mapping.json').write_text(json.dumps(mapping,indent=2)+chr(10),encoding='utf-8')
if not any(entry[2]=='wave-control-runtime.js' for entry in mapping):
    # Auto, speed and Play state (scene.__waveControl): right before the shop that draws and clicks the buttons.
    at=next(children[0] for root,children,name in mapping if root==0 and name=='responsive-map-runtime.js')
    scene['events'][0]['events'].insert(at,{'type':'BuiltinCommonInstructions::JsCode','parameterObjects':'','useStrict':True,'inlineCode':[]})
    for root,children,_ in mapping:
        if root==0 and children[0]>=at:children[0]+=1
    mapping.append([0,[at],'wave-control-runtime.js'])
    (ROOT/'tools/source-mapping.json').write_text(json.dumps(mapping,indent=2)+chr(10),encoding='utf-8')
# Waves are resolved right after combat, before the native reward and victory events read the result.
settle=next(e for e in scene['events'][10]['events'][0]['events'] if 'WaveSpawningFinished' in ''.join(e.get('inlineCode',[])) and len(e['inlineCode'])<5)
settle['inlineCode']=['const m=runtimeScene.__waveManager;','m?.settle();','runtimeScene.getVariables().get("WaveSpawningFinished").setBoolean(!!m&&m.pending()===0);']
for filename in ['enemy-variant-runtime.js','outpost-runtime.js','rift-portal-runtime.js','jack-story-runtime.js','chapter-story-runtime.js','spawn-gate-runtime.js','map-ambience-runtime.js','boss-voice-runtime.js']:   # outpost: Ember Hollow, Stages 1-3 / 1-4
    # Chapter enemy variants: per-frame visual layer at the end of the top group (after campaign-game-runtime).
    if not any(entry[2]==filename for entry in mapping):
        index=len(scene['events'][0]['events'])
        scene['events'][0]['events'].append({'type':'BuiltinCommonInstructions::JsCode','parameterObjects':'','useStrict':True,'inlineCode':[]})
        mapping.append([0,[index],filename])
        (ROOT/'tools/source-mapping.json').write_text(json.dumps(mapping,indent=2)+chr(10),encoding='utf-8')
for root,children,filename in mapping:
    event=scene['events'][root]
    for child in children:event=event['events'][child]
    assert event['type']=='BuiltinCommonInstructions::JsCode',filename
    event['inlineCode']=(ROOT/'tools'/filename).read_text(encoding='utf-8-sig').splitlines()
decoder=json.JSONDecoder();cursor=1
while cursor<len(source):
    while source[cursor].isspace() or source[cursor]==',':cursor+=1
    key,length=decoder.raw_decode(source[cursor:]);cursor+=length
    while source[cursor].isspace() or source[cursor]==':':cursor+=1
    _,length=decoder.raw_decode(source[cursor:])
    if key=='events':
        text=json.dumps(scene['events'],ensure_ascii=False,indent=2).replace('\n','\n  ')
        result=source[:cursor]+text+source[cursor+length:]
        parsed=json.loads(result);parsed['variables']=scene['variables']
        assert parsed==scene
        result=json.dumps(parsed,ensure_ascii=False,indent=2)+'\n'
        if result!=source:path.write_text(result,encoding='utf-8')
        break
    cursor+=length
menu_path=ROOT/'layouts/main-menu.json'
if menu_path.exists():
    menu_source=menu_path.read_text(encoding='utf-8');menu=json.loads(menu_source)
    LOC='// Localization (English / Bahasa Indonesia)'
    if not (menu['events'][0].get('inlineCode') or [''])[0].startswith(LOC):
        menu['events'].insert(0,{'type':'BuiltinCommonInstructions::JsCode','parameterObjects':'','useStrict':True,'inlineCode':[]})
    menu['events'][0]['inlineCode']=(ROOT/'tools/localization-runtime.js').read_text(encoding='utf-8-sig').splitlines()
    menu['events'][1]['inlineCode']=(ROOT/'tools/main-menu-runtime.js').read_text(encoding='utf-8-sig').splitlines()
    updated=json.dumps(menu,ensure_ascii=False,indent=2)+'\n'
    if updated!=menu_source:menu_path.write_text(updated,encoding='utf-8')
levels_path=ROOT/'layouts/levels.json'
if levels_path.exists():
    levels_source=levels_path.read_text(encoding='utf-8');levels=json.loads(levels_source)
    if len(levels['events'])==2:
        levels['events'].insert(0,{'type':'BuiltinCommonInstructions::JsCode','parameterObjects':'','useStrict':True,'inlineCode':[]})
    if len(levels['events'])==3:
        levels['events'].insert(0,{'type':'BuiltinCommonInstructions::JsCode','parameterObjects':'','useStrict':True,'inlineCode':[]})
    for index,name in enumerate(['localization-runtime.js','fresh-start-service.js','campaign-service.js','levels-runtime.js']):
        levels['events'][index]['inlineCode']=(ROOT/'tools'/name).read_text(encoding='utf-8-sig').splitlines()
    updated=json.dumps(levels,ensure_ascii=False,indent=2)+'\n'
    if updated!=levels_source:levels_path.write_text(updated,encoding='utf-8')
