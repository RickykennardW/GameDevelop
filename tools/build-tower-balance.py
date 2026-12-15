"""Register base-tower balance (Balance V2) in the Game Scene without rebuilding any art.

    python tools/build-tower-balance.py

Sources of truth:
  tools/star-cannon-config.json   -> StarCannonConfig (VisualAnchors stay owned by tools/build-nova-spike.py)
  tools/nebula-bloom-config.json  -> NebulaBloomConfig (gameplay keys; art keys stay owned by tools/build-nebula-bloom.py)
  tools/solar-prism-config.json   -> SolarPrismConfig  (gameplay keys; art keys stay owned by tools/build-solar-prism.py)
  each config's Cost               -> TowerShopCatalog[].Cost
  star-cannon-config.json Starburst -> StarburstConfig gameplay fields (Starburst Cannon E1)
Fusion fees and Evolution tiers: python tools/build-fusion-evolution.py (it also re-registers Prismatic
Sovereign and the eight Solar Prism hybrids). Then python tools/embed-free-placement.py.
Direct edit, no backup.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
read = lambda p: json.loads((ROOT / p).read_text(encoding='utf-8-sig'))


def pack(name, x):
    if isinstance(x, dict): return dict(name=name, type='structure', children=[pack(k, v) for k, v in x.items()])
    if isinstance(x, list): return dict(name=name, type='array', children=[pack(str(i), v) for i, v in enumerate(x)])
    return dict(name=name, type='boolean' if isinstance(x, bool) else 'string' if isinstance(x, str) else 'number', value=x)


def unpack(v):
    if v['type'] == 'structure': return {c['name']: unpack(c) for c in v.get('children', [])}
    if v['type'] == 'array': return [unpack(c) for c in v.get('children', [])]
    return v.get('value')


scene = read('layouts/game-scene.json')
index = {v['name']: i for i, v in enumerate(scene['variables'])}
live = {name: unpack(scene['variables'][index[name]]) for name in ('StarCannonConfig', 'TowerShopCatalog')}
star = read('tools/star-cannon-config.json')
star_scene = {k: v for k, v in star.items() if k not in ('Name', 'Cost', 'Starburst')}
star_scene['VisualAnchors'] = live['StarCannonConfig']['VisualAnchors']
configs = {'StarCannonConfig': star_scene, 'NebulaBloomConfig': read('tools/nebula-bloom-config.json'),
           'SolarPrismConfig': read('tools/solar-prism-config.json')}
for name, value in configs.items():
    # Keys only the art builders write (States, Atlases, Effects, Bases, Pods, ...) are kept from the live scene.
    art_owned = {k: v for k, v in unpack(scene['variables'][index[name]]).items() if k not in value}
    configs[name] = value = {**value, **art_owned}
    scene['variables'][index[name]] = pack(name, value)
cost = {'StarCannonTower': star['Cost'], 'NebulaBloomTower': configs['NebulaBloomConfig']['Cost'], 'SolarPrismTower': configs['SolarPrismConfig']['Cost'],
        'GravitySpireTower': read('tools/gravity-spire-config.json')['Cost']}
catalog = live['TowerShopCatalog']
for item in catalog:
    item['Cost'] = cost[item['Type']]
scene['variables'][index['TowerShopCatalog']] = pack('TowerShopCatalog', catalog)
# Starburst Cannon E1 gameplay fields (art fields stay owned by tools/build-starburst.py).
burst = unpack(scene['variables'][index['StarburstConfig']])
burst.update({k: v for k, v in star['Starburst'].items() if k != 'Note'})
scene['variables'][index['StarburstConfig']] = pack('StarburstConfig', burst)
# Object defaults the art builders seed (price, sell value, base damage); the runtime recomputes them on placement.
nb, sp = configs['NebulaBloomConfig'], configs['SolarPrismConfig']
defaults = {'NebulaBloomTower': {'PurchasePrice': nb['Cost'], 'TotalInvestment': nb['Cost'], 'SellValue': int(nb['Cost'] * .7), 'Damage': nb['BaseDamage'],
                                 'CurrentDamage': nb['BaseDamage'], 'AttackInterval': nb['BaseInterval'], 'CurrentAttackInterval': nb['BaseInterval']},
            'SolarPrismTower': {'PurchasePrice': sp['Cost'], 'TotalInvestment': sp['Cost'], 'SellValue': int(sp['Cost'] * .7), 'BeamDPS': sp['BaseDPS']}}
for obj in scene['objects']:
    for v in obj.get('variables', []) if obj['name'] in defaults else []:
        if v['name'] in defaults[obj['name']]: v['value'] = defaults[obj['name']][v['name']]
(ROOT / 'layouts/game-scene.json').write_text(json.dumps(scene, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
for name, value in configs.items():
    print(name, [[u['Cost'] for u in p['Upgrades']] for p in value['Paths']])
print('TowerShopCatalog', cost, '- no art rebuilt, no backup created.')
