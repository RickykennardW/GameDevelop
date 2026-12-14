"""Chapter 2 Abyssal Tidelands environment library (2026-12-15): a drowned aquatic civilisation.

    blender -b --factory-startup --python tidelands_structures.py
    python ArtSource/Tools/BlenderPipeline/run_export.py --blend ArtSource/Blender/Environment/Chapter02/C02_ENV_TIDE_001.blend

Architecture: ribbed shell domes, pointed-round arches, verdigris bronze, pale tide-worn coral stone, dark wet slate,
nacre inlays and cyan bioluminescence. Ground contact z = 0, footprint centred (pivot 0.5, 0.64).
  Shared      KELP KELPBED CORAL CORALFAN LAMP CONDUIT RUBBLE URNS MOSAIC POOL
  2-1 village HOUSE_001 HOUSE_002 HOUSE_003 PIER BOAT NETS BELL          finish C02_ENV_BASE_101 harbour light
  2-2 lab     CHAMBER PIPES EXTRACTOR CONSOLE SUB TURBINE                finish C02_ENV_BASE_102 observation dome
  2-3 city    TOWER BRIDGE COLOSSUS COLONNADE AQUEDUCT ROTUNDA           finish C02_ENV_BASE_103 drowned city gate
  2-4 temple  SHRINE MONOLITHS CHANNEL ENGINE CHIME                      finish C02_ENV_BASE_104 tide altar
  2-5 palace  THRONE QUEENSTATUE CROWN FOUNTAIN PALACEWALL SPIRE         finish C02_ENV_BASE_105 royal palace
"""
import math
import random
import runpy
from pathlib import Path

globals().update({k: v for k, v in runpy.run_path(str(Path(__file__).resolve().parent / 'chapter_kit.py')).items() if not k.startswith('__')})


def materials():
    return dict(
        stone=mat_moss_stone('C02_TD_CoralStone', (.15, .155, .14), (.43, .42, .36), (.07, .13, .105), .12),
        stone_wet=mat_moss_stone('C02_TD_WetStone', (.055, .07, .072), (.2, .22, .205), (.04, .095, .08), .22),
        slate=mat_moss_stone('C02_TD_Slate', (.022, .032, .042), (.09, .115, .135), (.03, .075, .07), .15),
        roof=mat_moss_stone('C02_TD_ShellRoof', (.03, .12, .15), (.09, .27, .3), (.3, .34, .29), .25),
        roof_old=mat_moss_stone('C02_TD_ShellRoofOld', (.04, .09, .1), (.12, .2, .2), (.16, .25, .2), .5),
        bronze=mat_metal('C02_TD_Verdigris', (.24, .2, .12), .55, .85, .7, ((.09, .3, .25), .9)),
        gold=mat_metal('C02_TD_PaleGold', (.75, .58, .3), .35, .95, .45, ((.1, .24, .2), .5)),
        iron=mat_metal('C02_TD_SeaIron', (.1, .12, .13), .5, .9, .5, ((.16, .075, .035), .6)),
        plate=mat_metal('C02_TD_LabPlate', (.3, .36, .37), .4, .5, .45, ((.1, .2, .18), .6)),
        nacre=NB('C02_TD_Nacre').bsdf((.62, .7, .74), .2, .2, None, (.3, .75, .85), .12, coat=1.0),
        glass=NB('C02_TD_Glass').bsdf((.25, .6, .66), .05, 0.0, None, (.1, .7, .8), .18, coat=1.0, transmission=.65, ior=1.35),
        tankwater=NB('C02_TD_TankWater').bsdf((.01, .15, .19), .08, 0.0, None, (.03, .42, .5), .3, coat=1.0),
        water=mat_water('C02_TD_Water', (.004, .03, .042), (.03, .36, .46), .1),
        foam=NB('C02_TD_Foam').bsdf((.1, .155, .15), .6, 0.0, None),
        silt=mat_stone('C02_TD_Silt', (.035, .045, .043), (.13, .145, .125), None, 0, scale=5.0, crevice=.008, rough=.7),
        glow=NB('C02_TD_Glow').bsdf((.06, .5, .6), .3, 0.0, None, (.04, .55, .72), 1.15),
        glow_dim=NB('C02_TD_GlowDim').bsdf((.04, .25, .3), .35, 0.0, None, (.04, .5, .62), .45),
        alarm=NB('C02_TD_Alarm').bsdf((.8, .2, .06), .3, 0.0, None, (1.0, .2, .03), 1.1),
        dark=NB('C02_TD_Dark').bsdf((.006, .014, .018), .4, 0.0, None),
        coral=mat_moss_stone('C02_TD_CoralRose', (.36, .12, .13), (.68, .34, .3), (.9, .62, .5), .4),
        coral_b=mat_moss_stone('C02_TD_CoralViolet', (.16, .1, .3), (.36, .25, .55), (.5, .6, .75), .4),
        coral_glow=mat_moss_stone('C02_TD_CoralGlow', (.04, .2, .21), (.14, .45, .44), (.2, .6, .58), .5, (.05, .7, .85), .7),
        kelp=NB('C02_TD_Kelp').bsdf((.035, .13, .07), .45, 0.0, None, (.05, .5, .35), .12, sheen=.4),
        kelp_b=NB('C02_TD_KelpBrown').bsdf((.12, .13, .045), .45, 0.0, None, (.2, .5, .2), .06, sheen=.4),
        timber=mat_stone('C02_TD_DriftTimber', (.06, .055, .045), (.2, .18, .145), None, 0, scale=6.0, crevice=.02, rough=.85),
        rope=mat_cloth('C02_TD_Rope', (.28, .24, .16)), sail=mat_cloth('C02_TD_Sail', (.42, .46, .43)),
        banner=mat_cloth('C02_TD_RoyalCloth', (.03, .2, .28)),
        cyan=mat_crystal('C02_TD_Crystal', (.03, .3, .38), (.04, .6, .8), .7),
        void=mat_crystal('C02_TD_Corruption', (.1, .01, .18), (.42, .07, .85), .9),
        voidstone=mat_stone('C02_TD_VoidStone', (.012, .008, .022), (.05, .03, .08), (.45, .1, .9), 1.2, scale=3.0, crevice=.025, rough=.6),
    )


def coral_tree(prefix, c, M, rng, x, y, h, mat, r=.13, tips=True, z=0):
    out = []; limb(prefix, c, {'charred': M[mat]}, rng, (x, y, z), (rng.uniform(-.15, .15), rng.uniform(-.15, .15), 1), h, r, 2, out, 5, .35)
    if tips:
        for i, (p, rad) in enumerate(out): sphere(f'{prefix}_Tip{i}', c, rad[-1] * 1.5 + .03, M['glow_dim' if mat == 'coral_glow' else mat], p[-1], 8, 6)


def brain(prefix, c, M, rng, n, r0, r1, mats=('coral', 'coral_b', 'coral_glow'), sy=.78, size=(.08, .2), front=False):
    for k in range(n):
        a = rng.uniform(PI, TAU) if front else rng.uniform(0, TAU); d = rng.uniform(r0, r1)
        sphere(f'{prefix}_{k}', c, rng.uniform(*size), M[mats[k % len(mats)]], (math.cos(a) * d, math.sin(a) * d * sy, .03), 14, 8, .7)


def lamp(prefix, c, M, x, y, h=1.5, lit=True, lean=0.0):
    tube(prefix, c, [V(x, y, 0), V(x + lean * .4, y, h * .6), V(x + lean, y, h), V(x + lean + .18, y - .05, h + .12)], .035, M['bronze'])
    q = (x + lean + .26, y - .07, h - .02)
    sphere(prefix + '_Orb', c, .11, M['glow' if lit else 'dark'], q, 14, 10, 1.2); torus(prefix + '_Cage', c, .12, .014, M['bronze'], loc=q, rot=(PI / 2, 0, 0), seg=16, rseg=5)
    if lit: fx(c, 'glow', q, .75)


# ============================================================================ shared
def shared(M):
    c = asset('C02_ENV_TIDE_KELP_001', 'Tidelands: tall kelp stand on a wet rock'); rng = random.Random(2001)
    rock('Rock', c, M['slate'], (0, 0, 0), (.8, .6, .3), 5, .3)
    for k in range(34):
        a = rng.uniform(0, TAU); d = rng.uniform(0, .75)
        strand(f'K{k}', c, M['kelp' if k % 3 else 'kelp_b'], math.cos(a) * d, math.sin(a) * d * .7, rng.uniform(1.3, 3.1), rng, .075, .22, 8)
    brain('B', c, M, rng, 6, .6, 1.0)
    for k in range(3): fx(c, 'bubble', (rng.uniform(-.5, .5), rng.uniform(-.3, .3), 1.0), .8)

    c = asset('C02_ENV_TIDE_KELPBED_001', 'Tidelands: low weed, anemones and starfish on wet silt (flat)', shadow=False); rng = random.Random(2011)
    sheet('Silt', c, M['silt'], 2.0, 1.4, 3, .01)
    for k in range(46):
        a = rng.uniform(0, TAU); d = 1.8 * rng.random() ** .6
        strand(f'K{k}', c, M['kelp' if k % 4 else 'kelp_b'], math.cos(a) * d, math.sin(a) * d * .7, rng.uniform(.22, .5), rng, .05, .7, 4)
    brain('B', c, M, rng, 9, .3, 1.7, size=(.05, .12)); fx(c, 'bubble', (.3, 0, .1), .7)
    for k in range(4): star(f'Star{k}', c, .15, .05, M['coral'], 5, .03, (rng.uniform(-1.4, 1.4), rng.uniform(-.9, .9), .05), (0, 0, rng.uniform(0, 2)))

    c = asset('C02_ENV_TIDE_CORAL_001', 'Tidelands: glowing branch coral colony'); rng = random.Random(2021)
    rock('Shelf', c, M['stone_wet'], (0, 0, 0), (1.5, 1.05, .35), 4, .3, 4)
    for k, (x, y, h, m) in enumerate(((-.7, .3, 1.5, 'coral'), (.25, .45, 1.9, 'coral_glow'), (.95, 0, 1.2, 'coral_b'), (-.1, -.35, .9, 'coral_glow'), (-1.1, -.25, .8, 'coral_b'))): coral_tree(f'T{k}', c, M, rng, x, y, h, m, .16, z=.2)
    brain('B', c, M, rng, 14, .6, 1.6); fx(c, 'pulse', (.25, .45, 1.6), 1.5); fx(c, 'pulse', (-.1, -.35, .8), 1.0)

    c = asset('C02_ENV_TIDE_CORALFAN_001', 'Tidelands: violet fan corals'); rng = random.Random(2031)
    rock('Shelf', c, M['slate'], (0, 0, 0), (1.2, .8, .3), 9, .3)
    for k, (x, y, r) in enumerate(((-.55, .2, .85), (.45, .35, 1.05), (.1, -.35, .6), (1.0, -.15, .55))):
        for j in range(9):
            a = PI * (.12 + .76 * j / 8)
            taper_tube(f'F{k}_{j}', c, [V(x, y, .15), V(x + math.cos(a) * r * .5, y - .04, .2 + math.sin(a) * r * .55), V(x + math.cos(a + .12) * r, y - .08, .22 + math.sin(a + .05) * r * 1.15)], [.07, .05, .02], M['coral_b' if k % 2 == 0 else 'coral'], 6, j)
        for q in (.45, .7, .92): torus(f'W{k}_{q}', c, r * q, .022, M['coral_b' if k % 2 == 0 else 'coral'], a0=PI * .12, arc=PI * .76, seg=40, rseg=5, loc=(x, y - .05, .2), rot=(PI / 2, 0, 0))
    brain('B', c, M, rng, 9, .6, 1.3)

    c = asset('C02_ENV_TIDE_LAMP_001', 'Tidelands: bronze street lamps with living light'); rng = random.Random(2041)
    block('Foot', c, (1.5, .8, .16), M['stone'], (0, 0, .08), rough=.03, seed=2)
    lamp('LA', c, M, -.35, .1, 2.0); lamp('LB', c, M, .5, -.1, 1.45, True, .25); brain('B', c, M, rng, 6, .5, 1.0, size=(.05, .1))

    c = asset('C02_ENV_TIDE_CONDUIT_001', 'Tidelands: flooded energy conduit, one pylon broken'); rng = random.Random(2051)
    for k, x in enumerate((-1.8, 0, 1.8)):
        h = 1.2 if k != 1 else .6
        lathe(f'Py{k}', c, [(0, 0), (.42, 0), (.42, .15), (.28, .25), (.2, h), (.3, h + .08), (0, h + .1)], M['stone'], seg=8, smooth=False).location = (x, 0, 0)
        torus(f'R{k}', c, .25, .045, M['gold'], loc=(x, 0, h * .7), seg=16, rseg=6); sphere(f'O{k}', c, .16, M['glow' if k != 1 else 'dark'], (x, 0, h + .2), 14, 10)
        if k != 1: fx(c, 'pulse', (x, 0, h + .2), .9)
    tube('CA', c, [V(-1.8, 0, 1.15), V(-1.0, -.1, .7), V(-.5, -.2, .1)], .07, M['bronze']); tube('CB', c, [V(1.8, 0, 1.15), V(.9, .05, .75), V(0, 0, .6)], .07, M['bronze'])
    tube('Vein', c, [V(-2.4, -.25, .04), V(-1, -.4, .04), V(.4, -.3, .04), V(2.3, -.45, .04)], .035, M['glow_dim']); fx(c, 'spark', (-.5, -.2, .15), .8); litter('L', c, [M['stone'], M['slate']], rng, 10, .5, 2.0)

    c = asset('C02_ENV_TIDE_RUBBLE_001', 'Tidelands: tide-strewn masonry and a fallen drum (flat)'); rng = random.Random(2061)
    sheet('Silt', c, M['silt'], 2.0, 1.2, 8, .01); litter('L', c, [M['stone'], M['stone_wet'], M['slate']], rng, 26, .2, 1.9, (.08, .26), .65); drum('D', c, M['stone'], (.7, .2, 0), .2, .9, 1.1); brain('B', c, M, rng, 7, .4, 1.6, size=(.04, .1))

    c = asset('C02_ENV_TIDE_URNS_001', 'Tidelands: abandoned storage urns and a split chest (flat clutter)'); rng = random.Random(2071)
    for k, (x, y, s, t) in enumerate(((-.8, .3, 1, 0), (-.35, .45, .85, 0), (-.5, -.1, .7, 0), (.5, -.3, .9, 1.45), (.9, .35, .75, 1.3))):
        o = lathe(f'U{k}', c, [(0, 0), (.14 * s, 0), (.26 * s, .25 * s), (.22 * s, .5 * s), (.1 * s, .62 * s), (.14 * s, .7 * s), (0, .68 * s)], M['coral' if k % 2 else 'stone'], seg=18); o.location = (x, y, .14 if t else 0); o.rotation_euler = (t, 0, k * 1.3)
    block('Chest', c, (.6, .4, .35), M['timber'], (.2, .5, .18), (0, 0, .3), rough=.02); block('Lid', c, (.6, .4, .07), M['timber'], (.1, .85, .3), (.9, 0, .3), rough=.01)
    for k in range(5): star(f'Pearl{k}', c, .05, .03, M['nacre'], 6, .03, (.2 + rng.uniform(-.2, .3), .1 + rng.uniform(-.15, .1), .03))

    c = asset('C02_ENV_TIDE_MOSAIC_001', 'Tidelands: cracked wave mosaic floor (flat)', shadow=False); rng = random.Random(2081)
    lathe('Disc', c, [(0, 0), (2.1, 0), (2.05, .05), (0, .05)], M['stone_wet'], seg=12, smooth=False)
    for k, r in enumerate((1.9, 1.5, 1.0)): torus(f'R{k}', c, r, .03, M['gold' if k == 0 else 'glow_dim'], a0=.4 + k, arc=TAU - .7 - k * .3, loc=(0, 0, .055), seg=60, rseg=4, flat=.3)
    for k in range(12):
        a = TAU * k / 12
        if k in (4, 9): continue
        tube(f'W{k}', c, [V(math.cos(a) * 1.05, math.sin(a) * 1.05, .055), V(math.cos(a + .25) * 1.25, math.sin(a + .25) * 1.25, .055), V(math.cos(a + .1) * 1.45, math.sin(a + .1) * 1.45, .055)], .022, M['nacre'], 5)
    star('S', c, .8, .28, M['nacre'], 8, .02, (0, 0, .06)); litter('L', c, [M['stone_wet'], M['silt']], rng, 10, 1.4, 2.2, (.05, .13), .9)

    c = asset('C02_ENV_TIDE_POOL_001', 'Tidelands: still pool with floating debris (flat)', shadow=False); rng = random.Random(2091)
    flood(c, M, 1.9, 1.2, 12, ripples=3)
    for k in range(5): block(f'Plank{k}', c, (rng.uniform(.5, .9), .12, .05), M['timber'], (rng.uniform(-1.1, 1.1), rng.uniform(-.6, .6), .06), (0, 0, rng.uniform(0, 3)), rough=.01, seed=k)
    brain('B', c, M, rng, 7, 1.6, 2.0, sy=.62); fx(c, 'bubble', (.4, .1, .05), .8)


# ============================================================================ 2-1 flooded coastal settlement
def shell_house(c, M, rng, w, d, h, roof='roof', collapsed=False, z=0.0, seed=0):
    n = 10
    for k in range(n):   # oval wall of fitted blocks
        a = TAU * (k + .5) / n
        rows = 3 if not (collapsed and k in (6, 7, 8, 9)) else 1
        for j in range(rows): block(f'W{k}_{j}', c, (TAU * w / 2 / n * 1.15, .22, h / 3 * 1.02), M['stone' if (j + k) % 3 else 'stone_wet'], (math.cos(a) * w / 2, math.sin(a) * d / 2, z + h * (j + .5) / 3), (0, 0, math.atan2(math.cos(a) * d, -math.sin(a) * w) ), rough=.02, seed=seed + k * 3 + j)
    if not collapsed:
        dm = dome('Roof', c, M[roof], w / 2 + .18, (0, 0, z + h), .95, 28); dm.scale = (1, d / w, 1)
        for k in range(12):
            a = TAU * k / 12; R = w / 2 + .2
            tube(f'Rib{k}', c, [V(math.cos(a) * R * math.cos(t), math.sin(a) * R * d / w * math.cos(t), z + h + .97 * math.sin(t)) for t in [PI / 2 * i / 6 for i in range(7)]], .04, M['bronze'], 5)
        sphere('Finial', c, .12, M['nacre'], (0, 0, z + h + 1.02), 14, 10)


def village(M):
    c = asset('C02_ENV_TIDE_HOUSE_001', 'Stage 2-1: shell-domed home standing in floodwater'); rng = random.Random(2101)
    flood(c, M, 2.6, 1.75, 21, ripples=4); shell_house(c, M, rng, 2.7, 2.1, 1.15, seed=2101)
    block('Door', c, (.55, .12, .95), M['dark'], (-.1, -1.1, .5), rough=0); arch('DoorArch', c, M['stone'], .75, 1.15, (-.1, -1.13, 0), 0, .2, .15, 7)
    for x in (-.95, .8): lathe(f'Win{x}', c, [(0, 0), (.17, 0), (.17, .06), (0, .06)], M['glow_dim'], seg=16).location = (0, 0, 0)
    for k, x in enumerate((-.92, .75)):
        o = c.objects[f'Win{(-.95, .8)[k]}']; o.location = (x, -.86, .75); o.rotation_euler = (PI / 2, 0, (-.5, .45)[k]); fx(c, 'flicker', (x, -.95, .75), .5)
    for k in range(4): tube(f'Post{k}', c, [V(-1.6 + k * .2, -1.3 - k * .05, 0), V(-1.6 + k * .2, -1.3 - k * .05, .5 - k * .07)], .05, M['timber'])
    brain('B', c, M, rng, 10, 1.4, 1.7, sy=.75); lamp('L', c, M, 1.55, -.9, 1.2)

    c = asset('C02_ENV_TIDE_HOUSE_002', 'Stage 2-1: collapsed home, roof shell lying beside it, belongings adrift'); rng = random.Random(2111)
    flood(c, M, 2.75, 1.8, 22, ripples=3); shell_house(c, M, rng, 2.5, 2.0, 1.2, collapsed=True, seed=2111)
    o = dome('RoofFall', c, M['roof_old'], 1.25, (.95, -.75, .15), .8, 26, arc=TAU * .68, a0=.4); o.rotation_euler = (.5, .35, .2)
    for k in range(5): tube(f'Beam{k}', c, [V(-1.0 + k * .4, .7, 1.1), V(-.6 + k * .42, -.2, .7 - k * .1), V(-.4 + k * .45, -.9, .15)], .05, M['timber'])
    block('Bed', c, (.8, .5, .16), M['timber'], (-.5, .1, .12), (0, 0, .2), rough=.01); block('Blanket', c, (.5, .46, .06), M['banner'], (-.4, .12, .22), (0, 0, .2), rough=.02)
    litter('L', c, [M['stone'], M['stone_wet']], rng, 18, 1.2, 2.3); fx(c, 'bubble', (.2, -.3, .1), .9)
    for k in range(3): block(f'Float{k}', c, (.3, .24, .14), M['timber'], (-1.9 + k * .35, -1.0 + k * .12, .08), (0, .2, k), rough=.01)

    c = asset('C02_ENV_TIDE_HOUSE_003', 'Stage 2-1: twin storehouse on a stone quay, half sunk and tilted'); rng = random.Random(2121)
    flood(c, M, 2.7, 1.7, 23, loc=(0, -.1), ripples=3)
    for q, x, tilt in ((0, -.85, .0), (1, 1.0, .13)):
        o = block(f'Body{q}', c, (1.5, 1.6, 1.3), M['stone' if q == 0 else 'stone_wet'], (x, .1, .55 - q * .2), (0, tilt, 0), rough=.03, seed=q)
        for j in range(5):
            a = PI * j / 4; tube(f'Vault{q}_{j}', c, [V(x + math.cos(PI * i / 8) * .8 + tilt, -.75 + j * .4, 1.18 - q * .25 + math.sin(PI * i / 8) * .62) for i in range(9)], .05, M['bronze'], 5)
        v = lathe(f'Roof{q}', c, [(0, 0), (.8, 0), (.8, 1.75), (0, 1.75)], M['roof'], seg=24, arc=PI, a0=0); v.rotation_euler = (PI / 2, tilt, 0); v.location = (x + tilt, 1.0, 1.15 - q * .25); v.scale = (1, .78, 1)
        block(f'Door{q}', c, (.6, .08, .75), M['dark'], (x, -.74, .45 - q * .15), (0, tilt, 0), rough=0)
    for k in range(4): O['crate'](f'Cr{k}', c, M | {'crate': M['timber']}, (-.2 + k * .35, -1.25 + (k % 2) * .25, .04), .36, k)
    brain('B', c, M, rng, 9, 1.8, 2.3, sy=.6)

    c = asset('C02_ENV_TIDE_PIER_001', 'Stage 2-1: damaged plank walkway over shallow water (flat)'); rng = random.Random(2131)
    flood(c, M, 2.8, .95, 24, ripples=3)
    for k in range(15):
        if k in (5, 6, 11): continue
        block(f'Pl{k}', c, (.27, rng.uniform(.85, 1.05), .06), M['timber'], (-2.3 + k * .33, rng.uniform(-.04, .04), .26), (rng.uniform(-.05, .05), rng.uniform(-.06, .06), rng.uniform(-.05, .05)), rough=.01, seed=k)
    for k in range(7):
        for q in (-1, 1): tube(f'Po{k}{q}', c, [V(-2.3 + k * .75, q * .5, 0), V(-2.3 + k * .75 + rng.uniform(-.06, .06), q * .5, rng.uniform(.4, .75))], .06, M['timber'])
    block('Broken', c, (.27, .95, .06), M['timber'], (-.55, -.5, .08), (.1, .3, .7), rough=.01); tube('Rope', c, [V(-2.3, .5, .6), V(-1.9, .5, .45), V(-1.5, .5, .6)], .02, M['rope'])

    c = asset('C02_ENV_TIDE_BOAT_001', 'Stage 2-1: stranded fishing skiff, mast snapped'); rng = random.Random(2141)
    sheet('Silt', c, M['silt'], 2.3, 1.2, 31, .01); bm = bmesh.new(); rows = []
    for i in range(11):
        t = i / 10 * 2 - 1; w = .62 * (1 - abs(t) ** 2.6); lift = .28 * t * t
        rows.append([bm.verts.new((t * 1.75, w * math.cos(a), .1 + lift + .62 * (1 + math.sin(a)))) for a in [PI + PI * j / 8 for j in range(9)]])
    for A, B in zip(rows, rows[1:]):
        for j in range(8): bm.faces.new((A[j], B[j], B[j + 1], A[j + 1]))
    h = _ns['obj']('Hull', c, bm, M['timber'], True, [('SOLIDIFY', dict(thickness=.07))]); h.rotation_euler = (.28, 0, .3)
    for k in range(4): o = block(f'Th{k}', c, (.12, .95 - abs(k - 1.5) * .18, .05), M['timber'], (-.8 + k * .52, -.12 + (-.8 + k * .52) * .3, .6), (.28, 0, .3), rough=.01)
    tube('Mast', c, [V(.1, 0, .5), V(.2, .05, 1.2), V(.25, .08, 1.6)], .05, M['timber']); tube('MastF', c, [V(.3, -.9, .12), V(1.2, -1.15, .12), V(2.1, -1.2, .1)], .045, M['timber'])
    s = sheet('Sail', c, M['sail'], .75, .38, 5, .1, .4, (1.2, -1.1)); brain('B', c, M, rng, 6, 1.5, 2.0, sy=.5)

    c = asset('C02_ENV_TIDE_NETS_001', 'Stage 2-1: drying racks with torn nets and floats'); rng = random.Random(2151)
    for x in (-1.5, 0, 1.5): tube(f'P{x}', c, [V(x, .1, 0), V(x + rng.uniform(-.08, .08), .1, 1.45)], .055, M['timber'])
    tube('Bar', c, [V(-1.7, .1, 1.35), V(0, .1, 1.28), V(1.7, .1, 1.36)], .04, M['timber'])
    for k in range(15):
        x = -1.55 + k * .22
        if 8 <= k <= 9: continue
        tube(f'N{k}', c, [V(x, .07, 1.32), V(x + .05, -.05, .8), V(x + .12, -.15, rng.uniform(.15, .4))], .011, M['rope'], 4)
    for j in range(5): tube(f'M{j}', c, [V(-1.55, .04 - j * .04, 1.1 - j * .2), V(-.7, 0 - j * .04, 1.02 - j * .2), V(.1, .04 - j * .04, 1.1 - j * .2)], .011, M['rope'], 4)
    for j in range(5): tube(f'Q{j}', c, [V(.55, .04 - j * .04, 1.1 - j * .2), V(1.0, 0 - j * .04, 1.03 - j * .2), V(1.5, .04 - j * .04, 1.1 - j * .2)], .011, M['rope'], 4)
    for k in range(7): sphere(f'F{k}', c, .1, M['nacre' if k % 2 else 'coral'], (rng.uniform(-1.6, 1.6), rng.uniform(-.7, -.3), .09), 12, 8)

    c = asset('C02_ENV_TIDE_BELL_001', 'Stage 2-1: leaning tide-warning bell in a bronze frame'); rng = random.Random(2161)
    lathe('Plinth', c, [(0, 0), (1.15, 0), (1.15, .2), (.95, .26), (.9, .45), (0, .45)], M['stone'], seg=8, smooth=False)
    for q in (-1, 1): tube(f'Leg{q}', c, [V(q * .8, 0, .4), V(q * .72, 0, 1.6), V(q * .35, 0, 2.45), V(0, 0, 2.6)], .09, M['bronze'])
    o = lathe('Bell', c, [(.56, 0), (.5, .1), (.4, .45), (.34, .75), (.18, .92), (0, .95)], M['gold'], seg=28); o.location = (.06, -.02, 1.3); o.rotation_euler = (0, .16, 0)
    sphere('Clapper', c, .11, M['iron'], (-.04, -.02, 1.22), 12, 8); fx(c, 'pulse', (0, -.2, 1.5), .8); brain('B', c, M, rng, 9, .95, 1.4); litter('L', c, [M['stone']], rng, 8, 1.1, 1.7)

    c = asset('C02_ENV_BASE_101', 'Stage 2-1 finish: the harbour light, a shell-crowned beacon tower on a flooded quay'); rng = random.Random(2171)
    flood(c, M, 2.85, 2.1, 25, ripples=5); lathe('Quay', c, [(0, 0), (2.1, 0), (2.1, .25), (1.95, .32), (0, .32)], M['stone_wet'], seg=10, smooth=False)
    lathe('Tower', c, [(0, .3), (1.05, .3), (1.0, .55), (.78, .6), (.62, 2.4), (.8, 2.52), (.8, 2.68), (0, 2.68)], M['stone'], seg=12, smooth=False)
    for k in range(3): torus(f'Ring{k}', c, .75 - k * .055, .04, M['bronze'], loc=(0, 0, .9 + k * .6), seg=32, rseg=6)
    for k in range(6): a = TAU * k / 6 + .3; col(f'LC{k}', c, M['stone'], math.cos(a) * .58, math.sin(a) * .58, .75, .07, 2.68)
    sphere('Light', c, .34, M['glow'], (0, 0, 3.05), 20, 14); dome('Cap', c, M['roof'], .78, (0, 0, 3.42), .6); ribs('CR', c, M['gold'], .78, .6, (0, 0, 3.42), 10)
    fx(c, 'beacon', (0, -.1, 3.05), 1.4); block('Door', c, (.5, .1, .85), M['dark'], (0, -.86, .72), rough=0); arch('DA', c, M['stone'], .7, 1.0, (0, -.9, .3), 0, .18, .13, 7)
    for k, a in enumerate((3.6, 4.2, 5.3, 5.9)): lamp(f'QL{k}', c, M, math.cos(a) * 1.85, math.sin(a) * 1.75, .75)
    for k in range(6): tube(f'Moor{k}', c, [V(math.cos(3.3 + k * .55) * 2.15, math.sin(3.3 + k * .55) * 2.05, 0), V(math.cos(3.3 + k * .55) * 2.15, math.sin(3.3 + k * .55) * 2.05, .42)], .06, M['timber'])


# ============================================================================ 2-2 abyssal research facility
def lab(M):
    c = asset('C02_ENV_TIDE_CHAMBER_001', 'Stage 2-2: three containment chambers, one shattered and draining'); rng = random.Random(2201)
    block('Deck', c, (4.6, 1.9, .2), M['plate'], (0, 0, .1), bevel=.04); sheet('Spill', c, M['water'], 1.2, .7, 41, .215, loc=(1.2, -.7))
    for k, x in enumerate((-1.5, 0, 1.5)):
        lathe(f'Foot{k}', c, [(0, 0), (.68, 0), (.68, .2), (.55, .32), (0, .32)], M['iron'], seg=16, smooth=False).location = (x, .1, .2)
        if k < 2:
            lathe(f'Wt{k}', c, [(0, 0), (.46, 0), (.46, 1.5), (0, 1.5)], M['tankwater'], seg=24).location = (x, .1, .5); lathe(f'Gl{k}', c, [(.52, 0), (.52, 1.65)], M['glass'], seg=24, cap=False).location = (x, .1, .5)
            lathe(f'Cap{k}', c, [(0, 0), (.64, 0), (.6, .22), (.25, .4), (0, .42)], M['iron'], seg=16, smooth=False).location = (x, .1, 2.12)
            for j in range(3): fx(c, 'tankbubble', (x + (j - 1) * .2, -.3, .8), .8)
            fx(c, 'pulse', (x, -.3, 1.3), 1.5)
            for j in range(4): strand(f'S{k}{j}', c, M['kelp'], x + rng.uniform(-.2, .2), -.15, rng.uniform(.7, 1.2), rng, .05, .1).location.z = .5
        else:
            lathe('GlB', c, [(.52, 0), (.52, .7)], M['glass'], seg=24, cap=False, arc=TAU * .6, a0=.3).location = (x, .1, .5)
            for j in range(9): plate(f'Sh{j}', c, [(0, 0), (.22, .04), (.1, .28)], .02, M['glass'], (x + rng.uniform(-.8, .6), rng.uniform(-1.2, -.5), .26), (rng.uniform(0, .4), 0, rng.uniform(0, 6)), 0)
            o = lathe('CapF', c, [(0, 0), (.64, 0), (.6, .22), (.25, .4), (0, .42)], M['iron'], seg=16, smooth=False); o.location = (2.35, -.8, .45); o.rotation_euler = (.3, 1.2, 0); fx(c, 'drip', (x, -.4, .7), 1)
        for a in (.8, 2.4, 3.9, 5.5): tube(f'Rod{k}{a}', c, [V(x + math.cos(a) * .56, .1 + math.sin(a) * .56, .45), V(x + math.cos(a) * .56, .1 + math.sin(a) * .56, 2.15 if k < 2 else rng.uniform(.8, 1.7))], .03, M['bronze'])
    sphere('Alarm', c, .1, M['alarm'], (2.0, .75, .55), 12, 8); fx(c, 'alarm', (2.0, .75, .55), 1)

    c = asset('C02_ENV_TIDE_PIPES_001', 'Stage 2-2: ruptured pipe manifold leaking into a puddle'); rng = random.Random(2211)
    sheet('Pud', c, M['foam'], 1.55, .8, 43, .02, loc=(.4, -.7)); sheet('PudW', c, M['water'], 1.5, .76, 43, .03, loc=(.4, -.7))
    for k in range(4):
        y = .7 - k * .32; z = .9 - k * .16; tube(f'Pi{k}', c, [V(-2.3, y, z), V(-.6, y, z), V(.5 + k * .3, y, z), V(.8 + k * .3, y, z - .1), V(.85 + k * .3, y, 0)], .13, M[('bronze', 'iron', 'plate', 'bronze')[k]])
        for x in (-1.9, -.8, .2): torus(f'Fl{k}{x}', c, .15, .04, M['iron'], loc=(x, y, z), rot=(0, PI / 2, 0), seg=14, rseg=6)
    for x in (-1.6, -.3): block(f'Cr{x}', c, (.14, 1.6, 1.0), M['iron'], (x, .25, .45), rough=.01)
    torus('Valve', c, .24, .035, M['alarm'], loc=(-1.2, -.5, .75), rot=(PI / 2, 0, 0), seg=20); fx(c, 'drip', (.1, -.4, .45), 1.2); fx(c, 'steam', (-.5, .2, 1.0), 1.0); fx(c, 'drip', (1.1, -.2, .5), 1)

    c = asset('C02_ENV_TIDE_EXTRACTOR_001', 'Stage 2-2: mineral extraction rig over a glowing seabed vein'); rng = random.Random(2221)
    rock('Bed', c, M['slate'], (0, 0, 0), (1.9, 1.4, .25), 51, .3, 4); cluster('Vein', c, (.1, -.3, .15), M['cyan'], rng, 9, .75, .7)
    for k in range(4):
        a = TAU * k / 4 + .78; tube(f'Leg{k}', c, [V(math.cos(a) * 1.75, math.sin(a) * 1.35, 0), V(math.cos(a) * 1.2, math.sin(a) * .9, 1.2), V(math.cos(a) * .4, math.sin(a) * .35, 2.3)], .1, M['iron']); lathe(f'Pad{k}', c, [(0, 0), (.3, 0), (.25, .1), (0, .12)], M['iron'], seg=10).location = (math.cos(a) * 1.75, math.sin(a) * 1.35, 0)
    lathe('Head', c, [(0, 0), (.55, 0), (.6, .3), (.45, .75), (.2, .85), (0, .85)], M['plate'], seg=12, smooth=False).location = (0, 0, 2.15)
    lathe('Drill', c, [(0, -1.45), (.1, -1.2), (.2, -.6), (.24, 0), (0, 0)], M['bronze'], seg=10, smooth=False).location = (0, 0, 2.15); torus('Lit', c, .62, .05, M['glow'], loc=(0, 0, 2.35), seg=30)
    fx(c, 'pulse', (0, -.3, .4), 2.0); fx(c, 'flicker', (0, -.5, 2.35), .9); fx(c, 'steam', (.3, 0, 2.9), .8); fx(c, 'spark', (0, -.2, .75), .9)

    c = asset('C02_ENV_TIDE_CONSOLE_001', 'Stage 2-2: flooded control desk with a cracked scope and emergency light'); rng = random.Random(2231)
    block('Deck', c, (2.8, 1.5, .14), M['plate'], (0, 0, .07), (0, 0, 0), bevel=.03)
    for k, (x, rz) in enumerate(((-.85, .35), (0, 0), (.85, -.35))):
        block(f'B{k}', c, (.82, .5, .75), M['plate'], (x, .2 - abs(x) * .15, .5), (0, 0, rz), bevel=.04); block(f'T{k}', c, (.78, .42, .06), M['iron'], (x, .08 - abs(x) * .15, .92), (.45, 0, rz), bevel=.01)
        block(f'S{k}', c, (.5, .03, .28), M['glow' if k != 1 else 'dark'], (x - .03 * k, -.07 - abs(x) * .15, .62), (0, 0, rz), bevel=.01); fx(c, 'flicker', (x, -.15, .7), .7 if k != 1 else .01)
    o = lathe('Scope', c, [(0, 0), (.42, 0), (.42, .08), (0, .08)], M['glass'], seg=26); o.location = (0, .5, 1.35); o.rotation_euler = (PI / 2.3, 0, 0); torus('ScR', c, .44, .05, M['bronze'], loc=(0, .47, 1.38), rot=(PI / 2.3, 0, 0)); tube('ScP', c, [V(0, .6, .7), V(0, .58, 1.2)], .07, M['iron'])
    tube('AP', c, [V(1.25, .55, 0), V(1.25, .55, 1.5)], .04, M['iron']); sphere('AL', c, .13, M['alarm'], (1.25, .55, 1.58), 14, 10); fx(c, 'alarm', (1.25, .55, 1.58), 1.4); fx(c, 'spark', (.1, -.1, .9), .8)
    for k in range(4): tube(f'Cab{k}', c, [V(-1 + k * .6, .5, .2), V(-1.3 + k * .7, .9, .04), V(-1.6 + k * .9, 1.0 - k * .5, .04)], .03, M['iron'])

    c = asset('C02_ENV_TIDE_SUB_001', 'Stage 2-2: wrecked research bathysphere'); rng = random.Random(2241)
    sheet('Silt', c, M['silt'], 2.4, 1.4, 45, .01)
    o = sphere('Hull', c, 1.05, M['bronze'], (0, .1, .8), 32, 20); o.scale = (1.35, 1, .95); o.rotation_euler = (.15, .2, .25)
    for k in range(3): o = torus(f'Band{k}', c, (.86, 1.04, .86)[k], .05, M['iron'], loc=((-.75, 0, .75)[k], .1 + (-.75, 0, .75)[k] * .22, .8 - (-.75, 0, .75)[k] * .2), rot=(0, PI / 2 + .2, .25), seg=36, rseg=7)
    o = lathe('Port', c, [(0, 0), (.42, 0), (.38, .12), (0, .2)], M['glass'], seg=24); o.location = (-.1, -.92, .95); o.rotation_euler = (PI / 2 + .15, 0, 0); torus('PortR', c, .44, .07, M['gold'], loc=(-.1, -.9, .95), rot=(PI / 2 + .15, 0, 0), seg=28)
    fx(c, 'flicker', (-.1, -1.0, .95), 1.2); lathe('Hatch', c, [(0, 0), (.35, 0), (.35, .2), (0, .25)], M['iron'], seg=16).location = (.2, .2, 1.7)
    for a in (0, 1, 2, 3): plate(f'Blade{a}', c, [(-.06, 0), (.06, 0), (.14, .5), (-.14, .5)], .04, M['iron'], (1.55, .45, .55), (PI / 2, a * PI / 2, PI / 2), .01)
    tube('Arm', c, [V(-1.0, -.6, .6), V(-1.6, -1.0, .7), V(-1.9, -1.2, .15)], .06, M['iron']); brain('B', c, M, rng, 8, 1.4, 2.0, sy=.6); fx(c, 'bubble', (.5, -.3, 1.4), 1.0)

    c = asset('C02_ENV_TIDE_TURBINE_001', 'Stage 2-2: tidal turbine still turning in its channel'); rng = random.Random(2251)
    flood(c, M, 2.3, 1.1, 46, ripples=4)
    for q in (-1, 1): block(f'Pier{q}', c, (.4, 1.2, 1.7), M['stone_wet'], (q * 1.3, .1, .85), rough=.03, seed=q + 3)
    torus('Ring', c, 1.0, .1, M['bronze'], loc=(0, 0, 1.15), rot=(PI / 2, 0, 0), seg=44)
    for k in range(8): a = TAU * k / 8; plate(f'B{k}', c, [(.12, -.08), (.95, -.2), (.95, .14), (.12, .08)], .05, M['plate'], (0, 0, 1.15), (PI / 2, -a, 0), .01)
    sphere('Hub', c, .2, M['glow'], (0, -.12, 1.15), 18, 12); fx(c, 'spin', (0, -.12, 1.15), 1.0); fx(c, 'pulse', (0, -.12, 1.15), 1.0); block('Top', c, (3.1, .7, .2), M['iron'], (0, .1, 2.2), bevel=.04)

    c = asset('C02_ENV_BASE_102', 'Stage 2-2 finish: the observation dome, panes broken, instruments still lit'); rng = random.Random(2261)
    lathe('Foot', c, [(0, 0), (2.6, 0), (2.6, .22), (2.35, .3), (2.2, .8), (0, .8)], M['plate'], seg=16, smooth=False); torus('Skirt', c, 2.35, .07, M['bronze'], loc=(0, 0, .34), seg=64)
    for k in range(16): a = TAU * k / 16; block(f'Win{k}', c, (.45, .05, .24), M['glow' if k % 5 else 'dark'], (math.cos(a) * 2.22, math.sin(a) * 2.22, .58), (0, 0, a + PI / 2), bevel=.01)
    lathe('Floor', c, [(0, .82), (2.1, .82)], M['slate'], seg=40, cap=False); dome('Glass', c, M['glass'], 2.0, (0, 0, .82), 1.75, 40, arc=TAU * .74, a0=-.2, thick=.03); ribs('R', c, M['bronze'], 2.02, 1.77, (0, 0, .82), 12, .055)
    for z, r in ((.8, 1.8), (1.35, 1.27)): torus(f'Lat{z}', c, r, .045, M['bronze'], loc=(0, 0, .82 + z), seg=56)
    lathe('Core', c, [(0, 0), (.5, 0), (.4, .4), (.22, .9), (.3, 1.0), (0, 1.02)], M['iron'], seg=12, smooth=False).location = (0, 0, .82); sphere('Orb', c, .3, M['glow'], (0, 0, 2.05), 20, 14); fx(c, 'beacon', (0, -.1, 2.05), 1.5)
    block('Lock', c, (1.1, .9, 1.0), M['iron'], (0, -2.35, .5), bevel=.06); block('LDoor', c, (.7, .06, .72), M['glow_dim'], (0, -2.82, .45), bevel=.02); fx(c, 'alarm', (.62, -2.6, 1.05), 1); sphere('LA', c, .09, M['alarm'], (.62, -2.6, 1.05), 10, 8)
    fx(c, 'drip', (1.2, -1.6, 1.2), 1.2); fx(c, 'spark', (1.0, -.9, 2.0), 1)


# ============================================================================ 2-3 sunken city
def city(M):
    c = asset('C02_ENV_TIDE_TOWER_001', 'Stage 2-3: drowned tower ruin, upper floors torn away'); rng = random.Random(2301)
    flood(c, M, 2.2, 1.7, 61, ripples=4)
    for j in range(3):
        n = 10; r = 1.25 - j * .12
        for k in range(n):
            if j == 2 and k in (5, 6, 7, 8): continue
            a = TAU * (k + .5) / n; block(f'W{j}{k}', c, (TAU * r / n * 1.08, .28, .92), M['stone' if (j + k) % 3 else 'stone_wet'], (math.cos(a) * r, math.sin(a) * r, .46 + j * .95), (0, 0, a + PI / 2), rough=.03, seed=j * 11 + k)
        torus(f'Cor{j}', c, r + .1, .07, M['stone'], loc=(0, 0, .95 * (j + 1) - .03), seg=10, rseg=6, arc=TAU if j < 1 else TAU * .62, a0=-.3)
    for a in (-1.9, -1.2): o = lathe(f'Wn{a}', c, [(0, 0), (.2, 0), (.2, .05), (0, .05)], M['dark'], seg=14); o.location = (math.cos(a) * 1.4, math.sin(a) * 1.4, .55); o.rotation_euler = (PI / 2, 0, a + PI / 2)
    for k in range(6): tube(f'K{k}', c, [V(-1.1 + k * .4, -.9 - .3 * math.sin(k), 1.9), V(-1.1 + k * .4, -1.3, 1.2), V(-1.05 + k * .4, -1.4, .5)], .03, M['kelp'])
    litter('L', c, [M['stone'], M['stone_wet']], rng, 16, 1.4, 2.2); fx(c, 'bubble', (.6, -1.2, .1), 1); fx(c, 'drip', (.7, -1.1, 1.6), 1)

    c = asset('C02_ENV_TIDE_BRIDGE_001', 'Stage 2-3: collapsed causeway bridge, middle span under water'); rng = random.Random(2311)
    flood(c, M, 2.85, 1.35, 62, ripples=5)
    for q, x in ((-1, -1.75), (1, 1.75)):
        arch(f'A{q}', c, M['stone'], 1.5, 1.25, (x, -.4, 0), 0, .28, .22, 9, seed=q + 5); arch(f'B{q}', c, M['stone'], 1.5, 1.25, (x, .45, 0), 0, .28, .22, 9, seed=q + 8)
        block(f'Deck{q}', c, (1.9, 1.25, .2), M['stone'], (x, .02, 1.36), (0, q * .05, 0), rough=.03, seed=q + 2)
        for k in range(4):
            for s in (-1, 1): block(f'Par{q}{k}{s}', c, (.36, .14, .3), M['stone_wet'], (x - .66 + k * .44, .02 + s * .56, 1.6), rough=.03, seed=k)
    o = block('Fallen', c, (1.3, 1.15, .2), M['stone_wet'], (.1, -.1, .22), (.12, -.4, .15), rough=.04, seed=44); block('Fallen2', c, (.8, .7, .2), M['stone'], (-.5, -.75, .1), (.2, .2, .8), rough=.04, seed=45); litter('L', c, [M['stone']], rng, 12, .2, 1.3); fx(c, 'bubble', (.3, 0, .1), 1.2)

    c = asset('C02_ENV_TIDE_COLOSSUS_001', 'Stage 2-3: head and raised hand of a drowned colossus'); rng = random.Random(2321)
    flood(c, M, 2.6, 1.75, 63, ripples=5); st = M['stone']
    o = sphere('Head', c, .95, st, (-.5, .1, .75), 32, 22, 1.25); o.rotation_euler = (-.35, .25, 0)
    dome('Hood', c, st, 1.12, (-.5, .32, .85), 1.2, 28).rotation_euler = (-.35, .25, 0)
    block('Nose', c, (.2, .3, .5), st, (-.42, -.82, .95), (-.3, .25, 0), rough=.03); block('Brow', c, (1.05, .22, .14), st, (-.42, -.72, 1.28), (-.3, .25, 0), rough=.03); block('Mouth', c, (.42, .1, .07), M['slate'], (-.5, -.86, .55), (-.3, .25, 0), rough=.01)
    for x in (-.75, -.08): sphere(f'Eye{x}', c, .13, M['glow_dim'], (x, -.76, 1.05), 14, 10, .6); fx(c, 'pulse', (x, -.8, 1.05), .7)
    for k in range(9): a = PI * (.05 + .9 * k / 8); crystal(f'Cr{k}', c, V(-.5 + math.cos(a) * 1.05, .42, 1.2 + math.sin(a) * .85), (math.cos(a) * .7, .1, 1), .5, .07, M['gold'], 4)
    taper_tube('Wrist', c, [V(1.6, -.2, -.1), V(1.62, -.2, .5), V(1.58, -.24, .95)], [.34, .28, .3], st, 12, 3); sphere('Palm', c, .34, st, (1.57, -.25, 1.15), 16, 12, 1.15)
    for k in range(4): x = 1.28 + k * .19; taper_tube(f'Fi{k}', c, [V(x, -.25, 1.35), V(x - .02 + k * .02, -.35, 1.75), V(x - .03 + k * .03, -.5, 1.95 - abs(k - 1.5) * .08)], [.1, .085, .06], st, 8, k)
    taper_tube('Thumb', c, [V(1.9, -.25, 1.1), V(2.1, -.35, 1.35), V(2.1, -.45, 1.55)], [.11, .09, .06], st, 8, 9); brain('B', c, M, rng, 12, 1.5, 2.3, sy=.65)

    c = asset('C02_ENV_TIDE_COLONNADE_001', 'Stage 2-3: broken street colonnade with one standing entablature'); rng = random.Random(2331)
    block('Style', c, (4.7, 1.0, .18), M['stone_wet'], (0, 0, .09), rough=.03, seed=1)
    for k, h in enumerate((2.2, 2.2, 2.2, 1.3, .8)): col(f'C{k}', c, M['stone'], -1.95 + k * .97, 0, h, .2, .18, broken=h < 2, seed=k)
    block('Ent', c, (2.35, .5, .28), M['stone'], (-.98, 0, 2.52), rough=.025, seed=7); block('Fr', c, (2.45, .58, .1), M['gold'], (-.98, 0, 2.7), bevel=.02)
    drum('D1', c, M['stone'], (1.3, -.95, 0), .2, .9, 1.2); drum('D2', c, M['stone_wet'], (2.0, -.7, 0), .2, .6, .4); litter('L', c, [M['stone']], rng, 12, 1.2, 2.4, sy=.5); brain('B', c, M, rng, 7, 1.4, 2.3, sy=.4)

    c = asset('C02_ENV_TIDE_AQUEDUCT_001', 'Stage 2-3: aqueduct still spilling water'); rng = random.Random(2341)
    flood(c, M, 1.0, .85, 64, loc=(1.95, -.55), ripples=3)
    for k, x in enumerate((-1.55, -.1)): arch(f'A{k}', c, M['stone'], 1.45, 1.85, (x, 0, 0), 0, .5, .24, 9, seed=k * 9)
    block('Trough', c, (3.5, .72, .16), M['stone'], (-.75, 0, 1.95), rough=.02, seed=3)
    for s in (-1, 1): block(f'Lip{s}', c, (3.5, .14, .24), M['stone_wet'], (-.75, s * .3, 2.12), rough=.02, seed=4 + s)
    block('Wat', c, (3.45, .44, .05), M['tankwater'], (-.72, 0, 2.1), bevel=.01); plate('Fall', c, [(-.2, 0), (.2, 0), (.26, 1.9), (-.26, 1.9)], .05, M['tankwater'], (1.25, -.1, 2.05), (PI + PI / 2 + .28, 0, PI / 2), .01)
    fx(c, 'fall', (1.2, -.05, 2.0), 1.0); fx(c, 'splash', (1.75, -.3, .1), 1.2); block('Stub', c, (.5, .6, .7), M['stone'], (.95, 0, .35), rough=.04, seed=8); brain('B', c, M, rng, 6, 1.6, 2.2, sy=.5)

    c = asset('C02_ENV_TIDE_ROTUNDA_001', 'Stage 2-3: sunken rotunda, dome split open'); rng = random.Random(2351)
    flood(c, M, 2.7, 1.95, 65, ripples=4); lathe('Pl', c, [(0, 0), (2.0, 0), (2.0, .18), (1.85, .2), (1.85, .36), (0, .36)], M['stone_wet'], seg=12, smooth=False)
    for k in range(9): a = TAU * k / 9 + .2; col(f'C{k}', c, M['stone'], math.cos(a) * 1.5, math.sin(a) * 1.5, 1.45 if k not in (7, 8) else .7, .16, .36, broken=k in (7, 8), seed=k)
    torus('Arc', c, 1.55, .15, M['stone'], a0=-.3, arc=TAU * .78, loc=(0, 0, 1.92), seg=36, rseg=8); dome('D', c, M['roof_old'], 1.6, (0, 0, 2.0), 1.15, 32, arc=TAU * .66, a0=.05); ribs('R', c, M['bronze'], 1.6, 1.15, (0, 0, 2.0), 8, .05, .05, TAU * .66)
    sphere('Orb', c, .25, M['glow'], (.35, -.35, .85), 18, 12); fx(c, 'pulse', (.35, -.4, .85), 1.6); lathe('Ped', c, [(0, 0), (.3, 0), (.2, .3), (0, .3)], M['gold'], seg=10).location = (.35, -.35, .36); litter('L', c, [M['stone'], M['roof_old']], rng, 14, 1.6, 2.4)

    c = asset('C02_ENV_BASE_103', 'Stage 2-3 finish: the drowned city gate with two guardian towers'); rng = random.Random(2361)
    flood(c, M, 2.95, 2.0, 66, ripples=5); block('Pl', c, (5.0, 2.4, .25), M['stone_wet'], (0, 0, .12), rough=.03, seed=1)
    for q in (-1, 1):
        lathe(f'T{q}', c, [(0, 0), (.95, 0), (.95, .25), (.8, .35), (.72, 2.3), (.9, 2.45), (.9, 2.7), (0, 2.7)], M['stone'], seg=8, smooth=False).location = (q * 1.75, .1, .2)
        dome(f'TD{q}', c, M['roof'], .8, (q * 1.75, .1, 2.88), .62); ribs(f'TR{q}', c, M['gold'], .8, .62, (q * 1.75, .1, 2.88), 8, .035); sphere(f'TF{q}', c, .12, M['glow'], (q * 1.75, .1, 3.6), 14, 10); fx(c, 'pulse', (q * 1.75, 0, 3.6), 1.0)
        statue(f'St{q}', c, M, q * 1.0, -1.25, 1.45, M['stone'], q + 4, staff=True); block(f'Slit{q}', c, (.14, .06, .7), M['glow_dim'], (q * 1.75, -.66, 1.6), rough=0)
    arch('Gate', c, M['stone'], 2.2, 2.3, (0, .1, .2), 0, .8, .4, 13, seed=3); block('Att', c, (2.4, .7, .5), M['stone'], (0, .15, 2.75), rough=.03, seed=9); star('Emb', c, .34, .12, M['gold'], 8, .05, (0, -.25, 2.75), (PI / 2, 0, 0)); block('Deep', c, (1.6, .1, 1.9), M['dark'], (0, .45, 1.1), rough=0)
    fx(c, 'mist', (0, -.4, .4), 1.6); fx(c, 'beacon', (0, -.3, 1.3), 1.2); litter('L', c, [M['stone']], rng, 10, 1.9, 2.6)


# ============================================================================ 2-4 tidal sanctuary
def sanctuary(M):
    c = asset('C02_ENV_TIDE_SHRINE_001', 'Stage 2-4: aquatic shrine, a nacre shell over a spring'); rng = random.Random(2401)
    for j, r in enumerate((1.9, 1.6, 1.3)): lathe(f'S{j}', c, [(0, 0), (r, 0), (r, .16), (0, .16)], M['stone_wet' if j == 0 else 'stone'], seg=8, smooth=False).location = (0, 0, j * .16)
    lathe('Basin', c, [(0, 0), (.95, 0), (.95, .22), (.82, .22), (.8, .1), (0, .1)], M['gold'], seg=32).location = (0, -.1, .48); lathe('W', c, [(0, 0), (.8, 0)], M['tankwater'], seg=32, cap=False).location = (0, -.1, .64)
    for k in range(11):   # scallop shell standing behind the basin
        a = PI * (.06 + .88 * k / 10); L = 1.35 + .25 * math.sin(a)
        taper_tube(f'Sh{k}', c, [V(0, .65, .5), V(math.cos(a) * L * .55, .75, .55 + math.sin(a) * L * .6), V(math.cos(a) * L, .55, .55 + math.sin(a) * L * 1.05)], [.1, .19, .2], M['nacre'], 8, k)
    sphere('Pearl', c, .24, M['glow'], (0, -.1, 1.0), 20, 14); fx(c, 'pulse', (0, -.15, 1.0), 1.7); fx(c, 'ripple', (0, -.15, .66), .6); fx(c, 'bubble', (.3, -.2, .7), .7)
    for q in (-1, 1): lamp(f'L{q}', c, M, q * 1.45, -.75, 1.0)

    c = asset('C02_ENV_TIDE_MONOLITHS_001', 'Stage 2-4: ring of leaning tide monoliths with glowing script'); rng = random.Random(2411)
    lathe('Fl', c, [(0, 0), (2.3, 0), (2.25, .08), (0, .08)], M['stone_wet'], seg=14, smooth=False); torus('Ch', c, 1.5, .06, M['glow_dim'], loc=(0, 0, .09), seg=64, rseg=5, flat=.4)
    for k in range(7):
        a = TAU * k / 7 + .25; h = (2.4, 1.9, 2.7, 2.1, 1.5, 1.2, 1.7)[k]; x, y = math.cos(a) * 1.85, math.sin(a) * 1.5
        block(f'M{k}', c, (.58, .34, h), M['slate' if k % 2 else 'stone'], (x, y, h / 2), (rng.uniform(-.08, .08), rng.uniform(-.1, .1), a + PI / 2 + rng.uniform(-.2, .2)), rough=.06, seed=k, sub=2)
        if y < .4:
            for j in range(4): block(f'G{k}{j}', c, (.2 - j % 2 * .08, .03, .05), M['glow'], (x, y - .25, h * .35 + j * .17), rough=0)
        fx(c, 'pulse', (x, y - .2, h * .6), .9)
    star('St', c, .75, .22, M['gold'], 8, .03, (0, 0, .1))

    c = asset('C02_ENV_TIDE_CHANNEL_001', 'Stage 2-4: ceremonial water channel set in the floor (flat)', shadow=False); rng = random.Random(2421)
    block('Bed', c, (5.0, 1.0, .1), M['stone'], (0, 0, .05), rough=.02, seed=1); block('W', c, (4.8, .52, .03), M['tankwater'], (0, 0, .105), bevel=.01)
    for s in (-1, 1): block(f'L{s}', c, (5.0, .1, .05), M['gold'], (0, s * .32, .12), bevel=.01)
    for k in range(5): lathe(f'N{k}', c, [(0, 0), (.2, 0), (.17, .06), (0, .07)], M['nacre'], seg=14).location = (-2 + k, .47 * (-1) ** k, .1)
    for k in range(3): fx(c, 'flow', (-2.2 + k * 1.5, 0, .12), 1.0)

    c = asset('C02_ENV_TIDE_ENGINE_001', 'Stage 2-4: corrupted tide engine, violet growth splitting its rings'); rng = random.Random(2431)
    flood(c, M, 2.4, 1.7, 71, ripples=2); lathe('Ft', c, [(0, 0), (1.6, 0), (1.6, .2), (1.3, .35), (0, .35)], M['stone_wet'], seg=12, smooth=False)
    torus('R1', c, 1.35, .13, M['bronze'], a0=.4, arc=TAU * .8, loc=(0, 0, 1.6), rot=(PI / 2.2, 0, .2), seg=56); torus('R2', c, 1.0, .09, M['gold'], a0=2, arc=TAU * .72, loc=(0, 0, 1.6), rot=(PI / 2.6, .7, 0), seg=48)
    sphere('Core', c, .48, M['voidstone'], (0, 0, 1.6), 22, 16); cluster('Vd', c, (.1, -.1, 1.75), M['void'], rng, 8, 1.0, .25); cluster('Vg', c, (-.9, -.5, .3), M['void'], rng, 6, .8, .5); cluster('Vh', c, (1.2, -.3, .25), M['void'], rng, 5, .7, .5)
    for k in range(3): a = TAU * k / 3 + .5; tube(f'Leg{k}', c, [V(math.cos(a) * 1.4, math.sin(a) * 1.2, .2), V(math.cos(a) * .9, math.sin(a) * .8, .9), V(math.cos(a) * .4, math.sin(a) * .35, 1.35)], .09, M['iron'])
    fx(c, 'voidpulse', (0, -.2, 1.6), 2.0); fx(c, 'voidspark', (.4, -.3, 1.9), 1.2); fx(c, 'voidpulse', (-.9, -.6, .5), 1.0)

    c = asset('C02_ENV_TIDE_CHIME_001', 'Stage 2-4: tide chimes, hollow nacre pipes hung in a stone frame'); rng = random.Random(2441)
    for q in (-1, 1): block(f'P{q}', c, (.36, .42, 2.1), M['stone'], (q * 1.35, 0, 1.05), rough=.03, seed=q + 2); sphere(f'O{q}', c, .16, M['glow'], (q * 1.35, 0, 2.5), 14, 10); fx(c, 'pulse', (q * 1.35, 0, 2.5), .9)
    block('Lt', c, (3.3, .5, .24), M['stone'], (0, 0, 2.2), rough=.025, seed=5); block('Sill', c, (3.4, .9, .16), M['stone_wet'], (0, 0, .08), rough=.02, seed=6)
    for k in range(8): L = 1.45 - abs(k - 3.5) * .16; x = -.95 + k * .27; tube(f'Ch{k}', c, [V(x, 0, 2.05), V(x, 0, 2.05 - L)], .075, M['nacre' if k % 2 else 'bronze']); tube(f'Rp{k}', c, [V(x, 0, 2.15), V(x, 0, 2.0)], .015, M['rope'])

    c = asset('C02_ENV_BASE_104', 'Stage 2-4 finish: the tide altar, a great standing ring over a stepped pool'); rng = random.Random(2451)
    for j, r in enumerate((2.75, 2.35, 1.95)): o = lathe(f'S{j}', c, [(0, 0), (r, 0), (r, .18), (0, .18)], M['stone_wet' if j == 0 else 'stone'], seg=12, smooth=False); o.location = (0, 0, j * .18); o.scale = (1, .82, 1)
    o = lathe('Pool', c, [(0, 0), (1.5, 0)], M['tankwater'], seg=48, cap=False); o.location = (0, -.05, .56); o.scale = (1, .75, 1); o = torus('Rim', c, 1.55, .09, M['gold'], loc=(0, -.05, .56), seg=64); o.scale = (1, .77, 1)
    torus('Great', c, 1.45, .2, M['stone'], loc=(0, .45, 2.0), rot=(PI / 2, 0, 0), seg=48, rseg=8); torus('GI', c, 1.24, .05, M['glow'], loc=(0, .38, 2.0), rot=(PI / 2, 0, 0), seg=56); torus('GO', c, 1.66, .05, M['gold'], loc=(0, .45, 2.0), rot=(PI / 2, 0, 0), seg=56)
    for k in range(8): a = TAU * k / 8; star(f'N{k}', c, .14, .05, M['nacre'], 4, .05, (math.cos(a) * 1.45, .22, 2.0 + math.sin(a) * 1.45), (PI / 2, 0, 0))
    sphere('Moon', c, .42, M['glow'], (0, .35, 2.0), 24, 16); fx(c, 'beacon', (0, .3, 2.0), 1.8); fx(c, 'ripple', (.5, -.4, .58), .9); fx(c, 'ripple', (-.6, -.3, .58), .8); fx(c, 'bubble', (-.3, -.4, .6), 1)
    for q in (-1, 1): statue(f'P{q}', c, M, q * 2.05, -.75, 1.6, M['stone'], q + 5); lamp(f'L{q}', c, M, q * 1.3, -1.75, .9)


# ============================================================================ 2-5 the Queen's drowned palace
def crown_ring(prefix, c, M, loc, r, h, n=9, mat='gold'):
    torus(prefix, c, r, r * .09, M[mat], loc=loc, seg=40, rseg=8); torus(prefix + 'b', c, r * .98, r * .05, M['nacre'], loc=(loc[0], loc[1], loc[2] + r * .2), seg=40, rseg=6)
    for k in range(n):
        a = TAU * k / n - PI / 2; tall = 1.0 if k % 2 == 0 else .62; b = V(loc[0] + math.cos(a) * r, loc[1] + math.sin(a) * r, loc[2])
        crystal(f'{prefix}_P{k}', c, b, (math.cos(a) * .28, math.sin(a) * .28, 1), h * tall, r * .11, M[mat], 5); sphere(f'{prefix}_G{k}', c, r * .085, M['glow' if k % 2 == 0 else 'nacre'], b + V(math.cos(a) * r * .07, math.sin(a) * r * .07, h * .16), 10, 8)


def palace(M):
    c = asset('C02_ENV_TIDE_THRONE_001', 'Stage 2-5: the empty tide throne on its dais'); rng = random.Random(2501)
    for j, (w, d) in enumerate(((3.9, 2.6), (3.2, 2.1), (2.5, 1.6))): block(f'D{j}', c, (w, d, .18), M['slate' if j % 2 else 'stone_wet'], (0, .1 + j * .1, .09 + j * .18), rough=.02, seed=j); block(f'DG{j}', c, (w + .04, d + .04, .03), M['gold'], (0, .1 + j * .1, .14 + j * .18), bevel=.005)
    block('Seat', c, (1.1, .8, .5), M['stone'], (0, .3, .8), rough=.02, seed=5); block('Cush', c, (.85, .6, .1), M['banner'], (0, .22, 1.09), rough=.02)
    for k in range(9): a = PI * (.14 + .72 * k / 8); L = 1.5 + .45 * math.sin(a); taper_tube(f'Bk{k}', c, [V(math.cos(a) * .2, .65, .9), V(math.cos(a) * L * .5, .75, .9 + math.sin(a) * L * .55), V(math.cos(a) * L * .85, .68, .95 + math.sin(a) * L)], [.12, .13, .03], M['nacre' if k % 2 == 0 else 'gold'], 8, k)
    for q in (-1, 1): block(f'Arm{q}', c, (.2, .75, .35), M['gold'], (q * .62, .2, 1.15), bevel=.04); sphere(f'AO{q}', c, .13, M['glow'], (q * .62, -.2, 1.35), 14, 10); fx(c, 'pulse', (q * .62, -.2, 1.35), .8); coral_tree(f'Co{q}', c, M, rng, q * 1.55, .35, 1.2, 'coral_glow', .12, z=.3)
    crown_ring('Cr', c, M, (0, .7, 2.65), .3, .45, 7); fx(c, 'pulse', (0, .6, 2.8), 1.2)

    c = asset('C02_ENV_TIDE_QUEENSTATUE_001', "Stage 2-5: statue of the Drowned Sovereign with trident staff"); rng = random.Random(2511)
    flood(c, M, 1.7, 1.15, 81, ripples=3); lathe('Pl', c, [(0, 0), (1.05, 0), (1.05, .25), (.85, .35), (.8, .55), (0, .55)], M['slate'], seg=8, smooth=False)
    o = len(c.objects); statue('Q', c, M, 0, 0, 2.9, M['stone'], 3, staff=True, crown=True)
    for ob in list(c.objects)[o:]: ob.location.z += .5
    for k in (-1, 0, 1): tube(f'Tr{k}', c, [V(.42, -.45, 3.45), V(.42 + k * .17, -.45, 3.6), V(.42 + k * .17, -.45, 3.95 + (k == 0) * .12)], .03, M['gold'])
    fx(c, 'pulse', (.42, -.5, 3.7), 1.1); brain('B', c, M, rng, 9, .95, 1.4); fx(c, 'drip', (-.2, -.5, 1.8), .8)

    c = asset('C02_ENV_TIDE_CROWN_001', 'Stage 2-5: the Queen\'s colossal sunken crown, tilted in its pool'); rng = random.Random(2521)
    flood(c, M, 2.5, 1.7, 82, ripples=5); o = len(c.objects); crown_ring('Cr', c, M, (0, 0, .25), 1.45, 1.5, 11)
    cluster('Cy', c, (0, 0, .05), M['cyan'], rng, 8, 1.0, .5); fx(c, 'pulse', (0, 0, .7), 2.6); fx(c, 'bubble', (.4, -.4, .2), 1.2); fx(c, 'glint', (-1.1, -.7, 1.3), 1); fx(c, 'glint', (.9, -.9, 1.0), 1); brain('B', c, M, rng, 10, 1.7, 2.2, sy=.65)

    c = asset('C02_ENV_TIDE_FOUNTAIN_001', 'Stage 2-5: royal fountain still running with luminous water'); rng = random.Random(2531)
    for j, (r, z) in enumerate(((1.7, 0), (.95, .75), (.5, 1.4))): lathe(f'B{j}', c, [(0, 0), (r * .55, 0), (r, .2), (r, .38), (r * .9, .38), (r * .85, .25), (0, .25)], M['stone' if j else 'stone_wet'], seg=24 if j else 10, smooth=bool(j)).location = (0, 0, z); lathe(f'W{j}', c, [(0, 0), (r * .88, 0)], M['tankwater'], seg=32, cap=False).location = (0, 0, z + .31); torus(f'G{j}', c, r * .97, .035, M['gold'], loc=(0, 0, z + .39), seg=48, rseg=6)
    lathe('St', c, [(0, 0), (.2, 0), (.14, 1.2), (0, 1.2)], M['stone'], seg=12).location = (0, 0, .3)
    for k in range(8): a = TAU * k / 8; tube(f'J{k}', c, [V(math.cos(a) * .46, math.sin(a) * .46, 1.75), V(math.cos(a) * .7, math.sin(a) * .7, 1.65), V(math.cos(a) * .82, math.sin(a) * .82, 1.1)], .025, M['glow_dim']); tube(f'K{k}', c, [V(math.cos(a + .4) * .92, math.sin(a + .4) * .92, 1.1), V(math.cos(a + .4) * 1.2, math.sin(a + .4) * 1.2, .95), V(math.cos(a + .4) * 1.38, math.sin(a + .4) * 1.38, .35)], .03, M['glow_dim'])
    sphere('P', c, .2, M['glow'], (0, 0, 1.95), 18, 12); fx(c, 'fountain', (0, 0, 2.0), 1.2); fx(c, 'splash', (-.9, -.8, .4), .8); fx(c, 'splash', (.95, -.7, .4), .8); fx(c, 'ripple', (0, -1.2, .33), .7)

    c = asset('C02_ENV_TIDE_PALACEWALL_001', 'Stage 2-5: coral-covered palace wall with arched niches'); rng = random.Random(2541)
    block('Ft', c, (5.2, .9, .22), M['slate'], (0, 0, .11), rough=.02, seed=1); block('Wl', c, (5.0, .5, 1.6), M['stone'], (0, .05, 1.0), rough=.03, seed=2, sub=3); block('Cp', c, (5.2, .68, .16), M['stone_wet'], (0, .05, 1.88), rough=.02, seed=3); block('Gd', c, (5.22, .7, .05), M['gold'], (0, .05, 1.78), bevel=.01)
    for k in range(4): x = -1.8 + k * 1.2; arch(f'N{k}', c, M['stone_wet'], .8, 1.25, (x, -.25, .22), 0, .16, .14, 7, seed=k); block(f'ND{k}', c, (.62, .05, 1.0), M['dark' if k != 2 else 'glow_dim'], (x, -.21, .72), rough=0)
    for k in range(6): x = -2.4 + k * .96; crystal(f'Pt{k}', c, V(x, .05, 1.94), (0, 0, 1), .5, .09, M['gold'], 4)
    for k, x in enumerate((-2.2, -.6, .65, 2.1)): coral_tree(f'C{k}', c, M, rng, x, -.42, 1.0 + k % 2 * .5, ('coral', 'coral_glow', 'coral_b', 'coral')[k], .11)
    brain('B', c, M, rng, 16, 1.0, 2.6, sy=.22, front=True); fx(c, 'pulse', (-.6, -.4, 1.0), 1.1); fx(c, 'flicker', (.6, -.3, .7), .8)

    c = asset('C02_ENV_TIDE_SPIRE_001', 'Stage 2-5: bioluminescent palace spire'); rng = random.Random(2551)
    lathe('Ft', c, [(0, 0), (1.15, 0), (1.15, .2), (.95, .3), (0, .3)], M['slate'], seg=8, smooth=False); lathe('Sh', c, [(0, .3), (.75, .3), (.62, .7), (.46, 1.9), (.58, 2.05), (.58, 2.2), (.4, 2.3), (.2, 3.3), (0, 3.9)], M['stone'], seg=10, smooth=False)
    for k in range(3):
        pts = [V(math.cos(TAU * k / 3 + t * 5) * (.78 - t * .5), math.sin(TAU * k / 3 + t * 5) * (.78 - t * .5), .35 + t * 3.2) for t in [i / 16 for i in range(17)]]
        tube(f'Sp{k}', c, pts, .045, M['glow' if k == 0 else 'gold'], 6)
    for z in (.9, 1.7, 2.8): fx(c, 'pulse', (0, -.5 + z * .1, z), 1.0)
    sphere('Tp', c, .12, M['glow'], (0, 0, 3.95), 14, 10); brain('B', c, M, rng, 10, .9, 1.3)

    c = asset('C02_ENV_BASE_105', 'Stage 2-5 finish: the Drowned Sovereign\'s palace, crown over the gate'); rng = random.Random(2561)
    flood(c, M, 3.0, 2.05, 83, ripples=5); lathe('T', c, [(0, 0), (2.5, 0), (2.5, .22), (2.3, .3), (0, .3)], M['slate'], seg=10, smooth=False).scale = (1, .8, 1); torus('TG', c, 2.42, .05, M['gold'], loc=(0, 0, .28), seg=10, rseg=5).scale = (1, .8, 1)
    lathe('Hall', c, [(0, .3), (1.35, .3), (1.35, 1.75), (1.5, 1.85), (1.5, 2.0), (0, 2.0)], M['stone'], seg=12, smooth=False); dome('HD', c, M['roof'], 1.38, (0, 0, 2.0), 1.1, 36); ribs('HR', c, M['gold'], 1.38, 1.1, (0, 0, 2.0), 14, .04); crown_ring('HC', c, M, (0, 0, 3.08), .42, .62, 9)
    for k in range(5): a = -PI / 2 + (k - 2) * .62; x, y = math.cos(a) * 1.4, math.sin(a) * 1.4; block(f'HW{k}', c, (.3, .06, .75), M['glow_dim' if k != 2 else 'dark'], (x, y, 1.15 if k != 2 else .8), (0, 0, a + PI / 2), rough=0)
    for q, (x, y, h) in enumerate(((-2.0, .3, 2.2), (2.0, .3, 2.2), (-1.45, -1.25, 1.35), (1.45, -1.25, 1.35))):
        lathe(f'Tw{q}', c, [(0, 0), (.45, 0), (.4, .2), (.34, h), (.46, h + .1), (.46, h + .22), (0, h + .22)], M['stone'], seg=10, smooth=False).location = (x, y, .25); lathe(f'TR{q}', c, [(0, 0), (.46, 0), (.3, .4), (.08, .95), (0, 1.0)], M['roof'], seg=16).location = (x, y, h + .46); sphere(f'TO{q}', c, .09, M['glow'], (x, y, h + 1.5), 12, 8); fx(c, 'pulse', (x, y - .1, h + 1.5), .8)
    arch('G', c, M['gold'], .95, 1.3, (0, -1.45, .28), 0, .22, .14, 9, seed=2); steps('St', c, M['stone_wet'], 1.2, 1, 3, -1.45, .1, .22)
    for q in (-1, 1): coral_tree(f'CT{q}', c, M, rng, q * .9, -1.5, 1.1, 'coral_glow', .12, z=.25); fx(c, 'pulse', (q * .9, -1.6, 1.0), 1.0)
    fx(c, 'beacon', (0, -.2, 3.3), 1.7); fx(c, 'ripple', (2.2, -1.2, .04), 1)


def main():
    start(); M = materials()
    shared(M); village(M); lab(M); city(M); sanctuary(M); palace(M)
    finish(2, 'TIDE', sway={'C02_ENV_TIDE_KELP_001': 1.0, 'C02_ENV_TIDE_KELPBED_001': .35, 'C02_ENV_TIDE_CHIME_001': 0})


if __name__ == '__main__': main()
